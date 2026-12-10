<script setup>
import { computed, onMounted, ref } from 'vue'
import { speak, askAbout, stopSpeak } from '../store'
import FigureView from '../components/FigureView.vue'

/* 看图学：把知识库里的配图集中陈列，再补两组静态教学卡，
   一个页面能翻完所有图，也能一键打印成学习卡带去测试现场。 */

const entries = ref([])
const loading = ref(true)
const errorText = ref('')
const keyword = ref('')
const activeKind = ref('全部')

const KINDS = [
  { value: '全部', label: '全部' },
  { value: 'staff', label: '五线谱' },
  { value: 'keyboard', label: '钢琴键盘' },
  { value: 'rhythm', label: '节奏点阵' },
  { value: 'jianpu', label: '简谱' },
]

/* 常用和弦指法卡：键盘高亮 + 右手手指编号，肢体障碍用户也能照着按 */
const CHORDS = [
  {
    name: 'C 大三和弦',
    fingers: '右手：1 指（拇指）弹 C，3 指弹 E，5 指弹 G',
    fig: {
      type: 'keyboard',
      title: 'C：C—E—G',
      start: 'C4',
      octaves: 1,
      highlight: ['C4', 'E4', 'G4'],
      labels: { C4: '根音，1 指', E4: '三音，3 指', G4: '五音，5 指' },
      caption: '最稳定的和弦之一，明亮、开阔',
    },
  },
  {
    name: 'G 大三和弦',
    fingers: '右手：1 指弹 G，2 指弹 B，5 指弹 D',
    fig: {
      type: 'keyboard',
      title: 'G：G—B—D',
      start: 'G4',
      octaves: 1,
      highlight: ['G4', 'B4', 'D5'],
      labels: { G4: '根音，1 指', B4: '三音，2 指', D5: '五音，5 指' },
      caption: '属和弦，紧张、想回到 C',
    },
  },
  {
    name: 'a 小三和弦',
    fingers: '右手：1 指弹 A，3 指弹 C，5 指弹 E',
    fig: {
      type: 'keyboard',
      title: 'Am：A—C—E',
      start: 'A4',
      octaves: 1,
      highlight: ['A4', 'C5', 'E5'],
      labels: { A4: '根音，1 指', C5: '三音，3 指', E5: '五音，5 指' },
      caption: '小三和弦，柔和、偏暗',
    },
  },
  {
    name: 'F 大三和弦',
    fingers: '右手：1 指弹 F，3 指弹 A，5 指弹 C',
    fig: {
      type: 'keyboard',
      title: 'F：F—A—C',
      start: 'F4',
      octaves: 1,
      highlight: ['F4', 'A4', 'C5'],
      labels: { F4: '根音，1 指', A4: '三音，3 指', C5: '五音，5 指' },
      caption: '下属和弦，把音乐推开一步',
    },
  },
]

/* 《小星星》简谱：最熟的旋律，用来对照五线谱和简谱 */
const STAR_LINES = [
  {
    type: 'jianpu',
    title: '《小星星》第一句',
    key: '1 = C',
    meter: '4/4',
    notes: [
      { deg: 1 },
      { deg: 1 },
      { deg: 5 },
      { deg: 5 },
      { deg: 6 },
      { deg: 6 },
      { deg: 5, dur: 2 },
    ],
    caption: '一闪一闪亮晶晶：1 1 5 5 6 6 5—，最后那个 5 唱两拍',
  },
  {
    type: 'jianpu',
    title: '《小星星》第二句',
    key: '1 = C',
    meter: '4/4',
    notes: [
      { deg: 4 },
      { deg: 4 },
      { deg: 3 },
      { deg: 3 },
      { deg: 2 },
      { deg: 2 },
      { deg: 1, dur: 2 },
    ],
    caption: '满天都是小星星：4 4 3 3 2 2 1—，落回主音 1，曲子安稳地停住',
  },
]

const withFigure = computed(() =>
  entries.value
    .filter((e) => e.figure)
    .map((e) => ({
      ...e,
      hasJianpu: !!(e.figure.jianpu || e.figure.type === 'jianpu'),
    }))
)

const filtered = computed(() => {
  const k = keyword.value.trim()
  return withFigure.value.filter((e) => {
    const t = e.figure.type
    const kindOk =
      activeKind.value === '全部' ||
      t === activeKind.value ||
      (activeKind.value === 'jianpu' && e.hasJianpu)
    if (!kindOk) return false
    if (!k) return true
    return e.topic.includes(k) || e.figure.title.includes(k) || e.category.includes(k)
  })
})

const total = computed(() => withFigure.value.length)

onMounted(async () => {
  try {
    const resp = await fetch('/api/kb')
    const data = await resp.json()
    entries.value = data.entries || []
  } catch (e) {
    errorText.value = '配图加载失败，请刷新重试。'
  } finally {
    loading.value = false
  }
})

function pickKind(k) {
  activeKind.value = k
  stopSpeak()
}

function printCards() {
  stopSpeak()
  window.print()
}

function readAll() {
  const text = filtered.value.map((e) => `${e.topic}。${e.figure.caption || ''}`).join('。')
  speak(text)
}
</script>

<template>
  <section class="panel" aria-labelledby="figs-title">
    <h2 id="figs-title">看图学</h2>

    <p class="lead">
      所有配图都在这一页：五线谱、钢琴键盘、节奏点阵、简谱。图是程序按音名算坐标画出来的，音位不会错。
      每张图都能朗读图意，也能打印成纸质学习卡。
    </p>

    <div class="acts-top">
      <button type="button" class="btn" @click="printCards">打印学习卡</button>
      <button type="button" class="btn ghost" @click="readAll">朗读本页图意</button>
    </div>

    <!-- 名词提示 -->
    <div class="chips" role="group" aria-label="按图型筛选">
      <button
        v-for="k in KINDS"
        :key="k.value"
        type="button"
        class="chip"
        :class="{ on: activeKind === k.value }"
        :aria-pressed="activeKind === k.value"
        @click="pickKind(k.value)"
      >
        {{ k.label }}
      </button>
    </div>

    <label for="fig-kw" class="sr-only">搜索配图</label>
    <input
      id="fig-kw"
      v-model="keyword"
      type="search"
      class="search-input"
      placeholder="搜索配图，例如：音阶、三拍子、和弦"
    />

    <p v-if="errorText" class="warn">{{ errorText }}</p>
    <p v-else-if="loading" class="meta">正在加载配图…</p>
    <p v-else class="meta">共 {{ filtered.length }} 张配图（知识库 {{ total }} 条带图）</p>

    <!-- 和弦指法卡 -->
    <template v-if="activeKind === '全部' && !keyword.trim()">
      <h3 class="sub">常用和弦指法卡</h3>
      <ul class="chord-list">
        <li v-for="c in CHORDS" :key="c.name" class="chord">
          <h4 class="chord-name">{{ c.name }}</h4>
          <FigureView :figure="c.fig" compact />
          <p class="chord-finger">{{ c.fingers }}</p>
        </li>
      </ul>

      <h3 class="sub">简谱示例：一首你一定会唱的歌</h3>
      <div class="card">
        <FigureView v-for="l in STAR_LINES" :key="l.title" :figure="l" />
        <p class="tip">
          唱的时候看数字就行：1 是 do，2 是 re，依次到 7 是 si。数字右边的短横表示把这个音延长一拍。
        </p>
      </div>
    </template>

    <!-- 知识库配图 -->
    <h3 class="sub">知识点配图</h3>
    <ul class="fig-list">
      <li v-for="e in filtered" :key="e.id" class="card">
        <p class="card-head">
          <span class="topic">{{ e.topic }}</span>
          <span class="cat">{{ e.category }}</span>
        </p>
        <FigureView :figure="e.figure" />
        <div class="acts">
          <button type="button" class="mini" @click="speak(e.topic + '。' + (e.figure.caption || e.text))">
            朗读这条
          </button>
          <button type="button" class="mini" @click="askAbout(`请讲讲${e.topic}，用我能理解的方式。`)">
            问助手
          </button>
        </div>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.lead {
  margin: 0 0 14px;
  line-height: 1.7;
}

.acts-top {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}

.btn {
  min-height: 44px;
  padding: 0 18px;
  border-radius: 8px;
  border: 2px solid var(--brand);
  background: var(--brand);
  color: #fff;
  font-weight: 700;
  font-size: 1rem;
  cursor: pointer;
}

.btn.ghost {
  background: transparent;
  color: var(--brand);
}

.chips {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}

.chip {
  min-height: 40px;
  padding: 0 14px;
  border-radius: 999px;
  border: 2px solid var(--border);
  background: var(--panel);
  color: var(--text);
  font-size: 0.95rem;
  cursor: pointer;
}

.chip.on {
  background: var(--brand);
  border-color: var(--brand);
  color: #fff;
  font-weight: 700;
}

.search-input {
  width: 100%;
  min-height: 48px;
  padding: 10px 14px;
  border: 2px solid var(--border);
  border-radius: 8px;
  font-size: 1rem;
  background: var(--panel);
  color: var(--text);
  margin-bottom: 10px;
}

.meta {
  color: var(--text-weak);
  font-size: 0.92rem;
  margin: 0 0 12px;
}

.warn {
  color: #b3261e;
  font-weight: 600;
}

.sub {
  font-size: 1.05rem;
  margin: 22px 0 10px;
}

.fig-list,
.chord-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 14px;
}

.chord-list {
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
}

.card {
  border: 2px solid var(--border);
  border-radius: 12px;
  padding: 14px 16px 12px;
  background: var(--panel);
}

.card-head {
  display: flex;
  gap: 10px;
  align-items: baseline;
  flex-wrap: wrap;
  margin: 0 0 6px;
}

.topic {
  font-weight: 700;
}

.cat {
  font-size: 0.8rem;
  color: var(--text-weak);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 1px 9px;
}

.chord-name {
  margin: 0 0 4px;
  font-size: 1rem;
}

.chord-finger {
  margin: 10px 0 0;
  font-size: 0.92rem;
  line-height: 1.6;
  color: var(--text);
}

.tip {
  margin: 12px 0 0;
  font-size: 0.92rem;
  color: var(--text-weak);
  line-height: 1.7;
}

.acts {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 10px;
}

.mini {
  min-height: 40px;
  padding: 0 14px;
  border: 2px solid var(--border);
  border-radius: 8px;
  background: transparent;
  color: var(--text);
  font-size: 0.92rem;
  cursor: pointer;
}

/* 打印：一页两张卡，去掉按钮和导航 */
@media print {
  .acts-top,
  .chips,
  .search-input,
  .acts,
  .meta,
  .lead {
    display: none !important;
  }

  .card {
    break-inside: avoid;
    page-break-inside: avoid;
    border: 1px solid #444;
    margin-bottom: 10mm;
  }

  .chord-list {
    grid-template-columns: 1fr 1fr;
  }
}
</style>
