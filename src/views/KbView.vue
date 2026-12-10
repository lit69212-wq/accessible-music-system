<script setup>
import { computed, onMounted, ref } from 'vue'
import { speak, askAbout, stopSpeak } from '../store'
import FigureView from '../components/FigureView.vue'

const entries = ref([])
const loading = ref(true)
const errorText = ref('')
const keyword = ref('')
const activeCat = ref('全部')
/* 支持直达某一条：?view=kb&open=kb006，答辩时可直接演示某张配图 */
const openId = ref(new URLSearchParams(location.search).get('open') || '')

const CATEGORIES = [
  '音与音高',
  '记谱法',
  '节奏与节拍',
  '音程',
  '音阶与调式',
  '和弦',
  '曲式与力度',
  '无障碍学习策略',
  '音乐常识',
]

const counts = computed(() => {
  const m = {}
  entries.value.forEach((e) => {
    m[e.category] = (m[e.category] || 0) + 1
  })
  return m
})

const filtered = computed(() => {
  const k = keyword.value.trim()
  return entries.value.filter((e) => {
    const catOk = activeCat.value === '全部' || e.category === activeCat.value
    if (!catOk) return false
    if (!k) return true
    return (
      e.topic.includes(k) ||
      e.text.includes(k) ||
      e.category.includes(k) ||
      e.tags.some((t) => t.includes(k))
    )
  })
})

onMounted(async () => {
  try {
    const resp = await fetch('/api/kb')
    const data = await resp.json()
    entries.value = data.entries || []
  } catch (e) {
    errorText.value = '知识库加载失败，请刷新重试。'
  } finally {
    loading.value = false
    if (openId.value) {
      setTimeout(() => {
        const el = document.querySelector('.entry details[open]')
        if (el) el.scrollIntoView({ block: 'center' })
      }, 300)
    }
  }
})

function pickCat(c) {
  activeCat.value = c
  stopSpeak()
}
</script>

<template>
  <section class="panel" aria-labelledby="kb-title">
    <h2 id="kb-title">知识库（{{ entries.length }} 条）</h2>

    <p class="lead">
      系统回答问题时，会先在这里检索最相关的三条，再据此作答。下面就是全部条目，可以自己翻。
    </p>

    <div class="search">
      <label for="kw">搜索知识点</label>
      <input
        id="kw"
        v-model="keyword"
        type="search"
        placeholder="例如：三拍子、附点、和弦、触觉"
      />
    </div>

    <div class="cats" role="group" aria-label="按分类筛选">
      <button
        type="button"
        class="chip"
        :aria-pressed="activeCat === '全部'"
        @click="pickCat('全部')"
      >
        全部 {{ entries.length }}
      </button>
      <button
        v-for="c in CATEGORIES"
        :key="c"
        type="button"
        class="chip"
        :aria-pressed="activeCat === c"
        @click="pickCat(c)"
      >
        {{ c }} {{ counts[c] || 0 }}
      </button>
    </div>

    <p v-if="errorText" class="error" role="alert">{{ errorText }}</p>
    <p v-if="loading" class="hint" role="status">正在加载知识库……</p>

    <p class="result-count" role="status">
      {{ keyword || activeCat !== '全部' ? `找到 ${filtered.length} 条` : `共 ${filtered.length} 条` }}
    </p>

    <ul class="list">
      <li v-for="e in filtered" :key="e.id" class="entry">
        <details :open="e.id === openId">
          <summary>
            <span class="topic">{{ e.topic }}</span>
            <span class="cat">{{ e.category }}</span>
          </summary>

          <p class="text">{{ e.text }}</p>

          <FigureView v-if="e.figure" :figure="e.figure" compact />

          <p class="tags">
            <span v-for="t in e.tags" :key="t" class="tag">{{ t }}</span>
          </p>

          <div class="acts">
            <button type="button" class="mini" @click="speak(e.topic + '。' + e.text)">朗读这条</button>
            <button type="button" class="mini" @click="askAbout(`请讲讲${e.topic}，用我能理解的方式。`)">
              问助手
            </button>
          </div>
        </details>
      </li>
    </ul>

    <p v-if="!loading && filtered.length === 0" class="hint">没有匹配的条目，换个词试试。</p>
  </section>
</template>

<style scoped>
.panel {
  background: var(--panel);
  border: 2px solid var(--border);
  border-radius: 12px;
  padding: 20px;
}

h2 {
  font-size: 1.15rem;
  margin: 0 0 14px;
  padding-bottom: 8px;
  border-bottom: 2px solid var(--border);
}

.lead {
  margin: 0 0 16px;
  line-height: 1.8;
}

.search {
  margin-bottom: 14px;
}

label {
  display: block;
  font-weight: 700;
  margin-bottom: 6px;
}

input[type='search'] {
  width: 100%;
}

.cats {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 14px;
}

.chip {
  border: 2px solid var(--border);
  background: var(--panel);
  color: var(--text);
  border-radius: 999px;
  padding: 8px 14px;
  font-size: 0.88rem;
  min-height: 42px;
}

.chip[aria-pressed='true'] {
  background: var(--brand);
  border-color: var(--brand);
  color: #fff;
  font-weight: 700;
}

body.hc .chip[aria-pressed='true'] {
  color: #000;
}

.result-count {
  margin: 0 0 10px;
  font-size: 0.88rem;
  color: var(--text-weak);
}

.list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.entry {
  border: 2px solid var(--border);
  border-radius: 10px;
  margin-bottom: 10px;
  padding: 12px 14px;
}

.entry summary {
  cursor: pointer;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: baseline;
  min-height: 32px;
}

.topic {
  font-weight: 700;
  font-size: 1rem;
}

.cat {
  font-size: 0.8rem;
  color: var(--text-weak);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 1px 8px;
}

.text {
  margin: 12px 0;
  line-height: 1.9;
}

.tags {
  margin: 0 0 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.tag {
  font-size: 0.78rem;
  color: var(--text-weak);
  background: var(--bg);
  border-radius: 4px;
  padding: 1px 7px;
}

.acts {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.mini {
  background: var(--brand-weak);
  color: var(--text);
  border: 2px solid var(--border);
  border-radius: 6px;
  padding: 7px 12px;
  font-size: 0.88rem;
  min-height: 40px;
}

.hint {
  color: var(--text-weak);
  font-size: 0.9rem;
}

.error {
  padding: 10px 12px;
  border: 2px solid var(--danger);
  border-radius: 8px;
  color: var(--danger);
  font-weight: 700;
}
</style>
