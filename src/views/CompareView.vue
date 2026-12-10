<script setup>
import { computed, onMounted, ref } from 'vue'
import { speak, askAbout, stopSpeak } from '../store'
import FigureView from '../components/FigureView.vue'

/* 双版本对照：同一个知识点，左边给听障学习者（图 + 短句 + 关键词），
   右边给视障学习者（完整原文 + 绝对位置描述 + 可朗读）。
   用来直观展示"同一内容、按障碍类型改写"的设计思路。 */

const entries = ref([])
const loading = ref(true)
const errorText = ref('')
const currentId = ref(new URLSearchParams(location.search).get('id') || '')
const activeCat = ref('全部')

const CATEGORIES = ['音与音高', '记谱法', '节奏与节拍', '音程', '音阶与调式', '和弦', '曲式与力度', '无障碍学习策略', '音乐常识']

const list = computed(() =>
  entries.value.filter((e) => activeCat.value === '全部' || e.category === activeCat.value)
)

const current = computed(
  () => entries.value.find((e) => e.id === currentId.value) || entries.value[0] || null
)

/* 听障版：把原文压成尽量短的三句要点，只取原文里的句子，不改写内容 */
const shortLines = computed(() => {
  if (!current.value) return []
  const text = current.value.text.replace(/\s+/g, '')
  const parts = text.split(/[。；]/).filter((s) => s.length > 3)
  return parts.slice(0, 3).map((s) => {
    if (s.length <= 30) return s
    // 太长就在最后一个逗号处断开，避免切在半句话中间
    const head = s.slice(0, 30)
    const cut = Math.max(head.lastIndexOf('，'), head.lastIndexOf('、'))
    return (cut > 12 ? head.slice(0, cut) : head) + '…'
  })
})

const keywordList = computed(() => (current.value ? current.value.tags || [] : []))

const visualAlt = computed(() => {
  if (!current.value || !current.value.figure) return ''
  const f = current.value.figure
  return `${f.title}。${f.caption || ''}`
})

onMounted(async () => {
  try {
    const resp = await fetch('/api/kb')
    const data = await resp.json()
    entries.value = data.entries || []
  } catch (e) {
    errorText.value = '知识点加载失败，请刷新重试。'
  } finally {
    loading.value = false
  }
})

function pick(e) {
  currentId.value = e.id
  stopSpeak()
}

function pickCat(c) {
  activeCat.value = c
  stopSpeak()
}

function readVisual() {
  speak(`看这张图：${visualAlt.value}。关键词是${keywordList.value.join('、')}。`)
}

function readText() {
  speak(`${current.value.topic}。${current.value.text}`)
}
</script>

<template>
  <section class="panel" aria-labelledby="cmp-title">
    <h2 id="cmp-title">双版本对照</h2>

    <p class="lead">
      同一个知识点，左边是给听障学习者的视觉版，右边是给视障学习者的文字版。内容一样，表达方式按需要改写，
      这就是系统里「按障碍类型适配」的具体做法。
    </p>

    <p v-if="errorText" class="error" role="alert">{{ errorText }}</p>
    <p v-if="loading" class="hint" role="status">正在加载知识点……</p>

    <template v-if="current">
      <h3 class="pick-title">先选一个知识点</h3>
      <div class="cats" role="group" aria-label="按分类筛选">
        <button
          v-for="c in ['全部', ...CATEGORIES]"
          :key="c"
          type="button"
          class="chip"
          :aria-pressed="activeCat === c"
          @click="pickCat(c)"
        >
          {{ c }}
        </button>
      </div>

      <ul class="picker">
        <li v-for="e in list" :key="e.id">
          <button
            type="button"
            class="pick"
            :class="{ on: current && current.id === e.id }"
            :aria-pressed="current && current.id === e.id"
            @click="pick(e)"
          >
            {{ e.topic }}
            <span v-if="e.figure" class="pick-dot" aria-hidden="true">图</span>
          </button>
        </li>
      </ul>

      <div class="cols">
        <!-- 听障版 -->
        <article class="col col-hearing" aria-labelledby="h-title">
          <h3 id="h-title" class="col-title">听障版：看图 + 短句</h3>

          <FigureView v-if="current.figure" :figure="current.figure" />

          <p v-else class="no-fig">这一条暂时没有配图，可以先看右边的文字。</p>

          <ul class="lines">
            <li v-for="(s, i) in shortLines" :key="i">{{ s }}</li>
          </ul>

          <p class="kw" v-if="keywordList.length">
            <span v-for="t in keywordList" :key="t" class="tag">{{ t }}</span>
          </p>

          <div class="acts">
            <button type="button" class="mini" @click="readVisual">朗读图意</button>
            <button type="button" class="mini" @click="askAbout(`请把${current.topic}讲得更简单一点，三句话以内。`)">
              问助手要更简单的说法
            </button>
          </div>
        </article>

        <!-- 视障版 -->
        <article class="col col-blind" aria-labelledby="b-title">
          <h3 id="b-title" class="col-title">视障版：完整文字 + 可朗读</h3>

          <p class="fulltext">{{ current.text }}</p>

          <p class="kw" v-if="keywordList.length">
            <span v-for="t in keywordList" :key="t" class="tag">{{ t }}</span>
          </p>

          <div class="acts">
            <button type="button" class="mini" @click="readText">朗读全文</button>
            <button type="button" class="mini" @click="stopSpeak">停止朗读</button>
            <button type="button" class="mini" @click="askAbout(`请讲讲${current.topic}，用我能理解的方式。`)">
              问助手
            </button>
          </div>
        </article>
      </div>

      <p class="note">
        说明：左栏的三句要点都是从右栏原文里直接摘的句子，没有改写内容，只做长度压缩，避免出现和知识库不一致的说法。
      </p>
    </template>
  </section>
</template>

<style scoped>
.lead {
  margin: 0 0 16px;
  line-height: 1.75;
}

.pick-title {
  font-size: 1rem;
  margin: 18px 0 8px;
}

.cats {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}

.chip {
  min-height: 38px;
  padding: 0 12px;
  border-radius: 999px;
  border: 2px solid var(--border);
  background: var(--panel);
  color: var(--text);
  font-size: 0.9rem;
  cursor: pointer;
}

.chip[aria-pressed='true'] {
  background: var(--brand);
  border-color: var(--brand);
  color: #fff;
  font-weight: 700;
}

.picker {
  list-style: none;
  padding: 0;
  margin: 0 0 18px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  max-height: 168px;
  overflow: auto;
}

.pick {
  min-height: 38px;
  padding: 0 12px;
  border: 2px solid var(--border);
  border-radius: 8px;
  background: var(--panel);
  color: var(--text);
  font-size: 0.9rem;
  cursor: pointer;
  display: inline-flex;
  gap: 6px;
  align-items: center;
}

.pick.on {
  border-color: var(--brand);
  box-shadow: inset 0 0 0 2px var(--brand);
  font-weight: 700;
}

.pick-dot {
  font-size: 0.7rem;
  background: var(--brand);
  color: #fff;
  border-radius: 4px;
  padding: 1px 4px;
}

.cols {
  display: grid;
  gap: 16px;
  grid-template-columns: 1fr;
}

@media (min-width: 780px) {
  .cols {
    grid-template-columns: 1fr 1fr;
    align-items: start;
  }
}

.col {
  border: 2px solid var(--border);
  border-radius: 12px;
  padding: 14px 16px 12px;
  background: var(--panel);
}

.col-hearing {
  border-top: 6px solid var(--brand);
}

.col-blind {
  border-top: 6px solid #6b4fbb;
}

.col-title {
  font-size: 1rem;
  margin: 0 0 10px;
}

.lines {
  margin: 12px 0 0;
  padding-left: 22px;
  line-height: 1.9;
}

.lines li {
  margin-bottom: 6px;
}

.fulltext {
  margin: 0;
  line-height: 2;
  font-size: 1.05rem;
}

.kw {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin: 12px 0 0;
}

.tag {
  font-size: 0.8rem;
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 2px 10px;
  color: var(--text-weak);
}

.acts {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 12px;
}

.mini {
  min-height: 42px;
  padding: 0 14px;
  border: 2px solid var(--border);
  border-radius: 8px;
  background: transparent;
  color: var(--text);
  font-size: 0.92rem;
  cursor: pointer;
}

.no-fig {
  margin: 10px 0;
  color: var(--text-weak);
  line-height: 1.7;
}

.note {
  margin: 16px 0 0;
  font-size: 0.86rem;
  color: var(--text-weak);
  line-height: 1.7;
}

.hint {
  color: var(--text-weak);
}

.error {
  color: #b3261e;
  font-weight: 600;
}
</style>
