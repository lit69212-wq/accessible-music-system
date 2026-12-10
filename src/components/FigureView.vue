<script setup>
import { computed, ref } from 'vue'
import { speak } from '../store'

/* 三种图全部用 SVG 按坐标绘制：
   staff    五线谱（按音名算出线和间的精确位置，不依赖音乐字体）
   keyboard 钢琴键盘（按白键顺序与黑键位置绘制，标注根音/三音/五音）
   rhythm   节奏点阵（大小表示强弱，等距表示拍子均匀）
   这样音位和和弦构成由代码保证，不会被画错。 */

const props = defineProps({
  figure: { type: Object, required: true },
  compact: { type: Boolean, default: false },
  /* 聊天里正文优先：图默认折叠，点一下再看 */
  foldable: { type: Boolean, default: false },
})

const LETTER = { C: 0, D: 1, E: 2, F: 3, G: 4, A: 5, B: 6 }
const open = ref(false)
const WHITE_SEQ = ['C', 'D', 'E', 'F', 'G', 'A', 'B']

function parseNote(name) {
  const m = /^([A-G])([#b]?)(-?\d+)$/.exec(String(name || '').trim())
  if (!m) return null
  return { letter: m[1], acc: m[2], oct: parseInt(m[3], 10) }
}

/* ---------- 五线谱 ---------- */
/* 线间距 20，半个音级 10：放大了整张谱，手机上也能看清线和间 */
const STAFF = { left: 108, right: 512, lines: [60, 80, 100, 120, 140], gap: 20 }

const staffNotes = computed(() => {
  const notes = props.figure.notes || []
  if (!notes.length) return []
  const clef = props.figure.clef === 'bass' ? 'bass' : 'treble'
  // 高音谱号：第一线是 E4；低音谱号：第一线是 G2
  const base = clef === 'bass' ? 2 * 7 + LETTER.G : 4 * 7 + LETTER.E
  const usable = STAFF.right - STAFF.left - 80
  const step = notes.length > 1 ? Math.min(76, usable / (notes.length - 1)) : 0
  const startX = STAFF.left + (props.figure.meter ? 96 : 70)

  return notes.map((n, i) => {
    const p = parseNote(n.name)
    if (!p) return null
    const idx = p.oct * 7 + LETTER[p.letter]
    const y = 140 - 10 * (idx - base)
    const below = y > 140 && (y - 140) % 20 === 0
    const above = y < 60 && (60 - y) % 20 === 0
    return {
      x: startX + step * i,
      y,
      label: n.label || n.name,
      ledger: below || above,
      stemUp: y > 100,
      acc: p.acc,
    }
  }).filter(Boolean)
})

const staffAlt = computed(() => {
  const f = props.figure
  if (!f.notes || !f.notes.length) return `五线谱示意图：${f.title}。从下往上五条线，线与线之间四个间。`
  const seq = f.notes.map((n) => `${n.name}${n.label ? '（' + n.label + '）' : ''}`).join('、')
  return `${f.title}。谱面上的音依次是：${seq}。`
})

/* ---------- 钢琴键盘 ---------- */
const KEYBOARD = { keyW: 46, whiteH: 132, blackW: 25, blackH: 76 }

const keyboardModel = computed(() => {
  const f = props.figure
  const start = parseNote(f.start || 'C4')
  const octaves = f.octaves || 1
  const total = octaves * 7
  const highlights = new Set(f.highlight || [])

  const whites = []
  let letterIdx = WHITE_SEQ.indexOf(start.letter)
  let oct = start.oct
  for (let i = 0; i < total; i += 1) {
    const letter = WHITE_SEQ[letterIdx]
    whites.push({
      name: `${letter}${oct}`,
      letter,
      oct,
      x: i * KEYBOARD.keyW,
      w: KEYBOARD.keyW,
      on: highlights.has(`${letter}${oct}`),
    })
    if (letter === 'B') oct += 1
    letterIdx = (letterIdx + 1) % 7
  }

  const blacks = []
  for (let i = 0; i < whites.length - 1; i += 1) {
    const a = whites[i]
    const b = whites[i + 1]
    const noBlack = (a.letter === 'E' && b.letter === 'F') || (a.letter === 'B' && b.letter === 'C')
    if (noBlack) continue
    const sharp = `${a.letter}#${a.oct}`
    const flat = `${b.letter}b${b.oct}`
    blacks.push({
      name: sharp,
      x: (i + 1) * KEYBOARD.keyW - KEYBOARD.blackW / 2,
      w: KEYBOARD.blackW,
      on: highlights.has(sharp) || highlights.has(flat),
      alias: flat,
    })
  }

  const width = total * KEYBOARD.keyW
  const legend = (f.highlight || []).map((n) => ({
    note: n,
    text: (f.labels && f.labels[n]) || '',
  }))

  return { whites, blacks, width, legend }
})

const keyboardAlt = computed(() => {
  const f = props.figure
  const items = (f.highlight || []).map((n) => `${n}${f.labels && f.labels[n] ? '（' + f.labels[n] + '）' : ''}`)
  return `${f.title}。键盘上标出的键是：${items.join('、')}。`
})

/* ---------- 节奏点阵 ---------- */
function weightOf(label) {
  const s = String(label || '')
  if (s.includes('次强') || s.includes('次重')) return 'mid'
  if (s.includes('强') || s.includes('重') || s === '大') return 'strong'
  return 'weak'
}

const rhythmModel = computed(() => {
  const f = props.figure
  const beats = f.beats || 4
  const groups = Math.min(f.groups || 2, props.compact ? 2 : 6)
  const pattern = f.pattern || []
  const cell = 92
  const rows = []
  for (let g = 0; g < groups; g += 1) {
    const cells = []
    for (let b = 0; b < beats; b += 1) {
      const label = pattern[b] || ''
      const w = weightOf(label)
      const size = w === 'strong' ? 54 : w === 'mid' ? 44 : 34
      cells.push({
        x: b * cell + (cell - size) / 2,
        y: 20 + (54 - size) / 2,
        size,
        label,
        weight: w,
        num: b + 1,
      })
    }
    rows.push({ y: 20 + g * 96, cells })
  }
  return { rows, width: beats * cell, height: 20 + groups * 96 }
})

const rhythmAlt = computed(() => {
  const f = props.figure
  return `${f.title}。每小节 ${f.beats} 拍，强弱依次是：${(f.pattern || []).join('、')}。`
})

const alt = computed(() => {
  if (props.figure.type === 'staff') return staffAlt.value
  if (props.figure.type === 'keyboard') return keyboardAlt.value
  if (props.figure.type === 'jianpu') return jianpuAlt.value
  return rhythmAlt.value
})

/* ---------- 简谱 ---------- */
/* 数字表示级数，上方一点高八度、下方一点低八度；短时值在数字下加横线，
   长时值在数字右侧加短横。纯文字 + 线条，读屏和打印都友好。 */
const jianpuModel = computed(() => {
  const src = props.figure.type === 'jianpu' ? props.figure : props.figure.jianpu
  if (!src || !src.notes || !src.notes.length) return null
  const cell = 64
  const notes = src.notes.map((n, i) => {
    const oct = n.oct || 0
    const dur = n.dur == null ? 1 : n.dur
    return {
      x: 56 + i * cell,
      deg: n.deg,
      dots: oct > 0 ? oct : 0,
      lowDots: oct < 0 ? -oct : 0,
      under: dur <= 0.25 ? 2 : dur <= 0.5 ? 1 : 0,
      dashes: dur >= 2 ? Math.min(Math.floor(dur) - 1, 3) : 0,
      label: n.label || '',
    }
  })
  return {
    notes,
    width: 56 + notes.length * cell,
    key: src.key || '1 = C',
    meter: src.meter || '',
  }
})

const jianpuAlt = computed(() => {
  const f = props.figure
  const src = f.type === 'jianpu' ? f : f.jianpu
  const seq = (src.notes || [])
    .map((n) => {
      const o = n.oct || 0
      const mark = o > 0 ? '（高八度）' : o < 0 ? '（低八度）' : ''
      return `${n.deg}${mark}`
    })
    .join('、')
  return `${f.title}的简谱：${src.key || '1 = C'}，音依次是 ${seq}。数字是级数，上面加点表示高八度，下面加点表示低八度。`
})
</script>

<template>
  <div class="fig-wrap" :class="{ foldable }">
    <button
      v-if="foldable"
      type="button"
      class="fold-btn"
      :aria-expanded="open ? 'true' : 'false'"
      @click="open = !open"
    >
      {{ open ? '收起配图' : `看配图：${figure.title}` }}
    </button>

    <figure v-show="!foldable || open" class="fig" :class="{ compact }">
      <figcaption class="fig-cap">
        <span class="fig-title">{{ figure.title }}</span>
        <button type="button" class="mini" @click="speak(alt)">朗读图意</button>
      </figcaption>

    <!-- 五线谱 -->
    <svg
      v-if="figure.type === 'staff'"
      class="svg"
      viewBox="0 0 600 246"
      role="img"
      :aria-label="alt"
      preserveAspectRatio="xMidYMid meet"
    >
      <!-- 谱表五条线 -->
      <line
        v-for="y in STAFF.lines"
        :key="'l' + y"
        :x1="STAFF.left"
        :y1="y"
        :x2="STAFF.right"
        :y2="y"
        class="staff-line"
      />
      <!-- 起线 -->
      <line :x1="STAFF.left" y1="60" :x2="STAFF.left" y2="140" class="staff-bar" />

      <!-- 谱号用文字说明，避免依赖音乐字体 -->
      <text :x="STAFF.left - 12" y="26" class="staff-hint" text-anchor="end">
        {{ figure.clef === 'bass' ? '低音谱号' : '高音谱号' }}
      </text>
      <text :x="STAFF.left - 12" y="48" class="staff-hint" text-anchor="end">
        {{ figure.clef === 'bass' ? 'F 谱号' : 'G 谱号' }}
      </text>

      <template v-if="figure.meter">
        <text :x="STAFF.left + 58" y="96" class="staff-meter">{{ figure.meter.split('/')[0] }}</text>
        <text :x="STAFF.left + 58" y="126" class="staff-meter">{{ figure.meter.split('/')[1] }}</text>
      </template>

      <!-- 线的编号：左侧标线，右侧标间，两侧分开避免挤压 -->
      <template v-if="figure.showLadder">
        <text
          v-for="(y, i) in STAFF.lines"
          :key="'n' + i"
          :x="STAFF.left - 12"
          :y="y + 6"
          class="staff-hint"
          text-anchor="end"
        >
          第{{ ['一', '二', '三', '四', '五'][i] }}线
        </text>
        <text
          v-for="i in 4"
          :key="'s' + i"
          :x="STAFF.right + 12"
          :y="STAFF.lines[i - 1] + 16"
          class="staff-hint"
          text-anchor="start"
        >
          第{{ ['一', '二', '三', '四'][i - 1] }}间
        </text>
      </template>

      <!-- 音符 -->
      <g v-for="(n, i) in staffNotes" :key="'note' + i">
        <line
          v-if="n.ledger"
          :x1="n.x - 18"
          :y1="n.y"
          :x2="n.x + 18"
          :y2="n.y"
          class="staff-line"
        />
        <ellipse :cx="n.x" :cy="n.y" rx="8" ry="5.8" class="note-head" />
        <line
          :x1="n.x + (n.stemUp ? 7.4 : -7.4)"
          :y1="n.y"
          :x2="n.x + (n.stemUp ? 7.4 : -7.4)"
          :y2="n.stemUp ? n.y - 40 : n.y + 40"
          class="note-stem"
        />
        <text :x="n.x" :y="n.y + (n.stemUp ? 36 : -30)" class="note-label" text-anchor="middle">
          {{ n.label }}
        </text>
        <text v-if="n.acc" :x="n.x - 18" :y="n.y + 6" class="note-acc">{{ n.acc }}</text>
      </g>

      <text x="10" y="234" class="staff-hint">越靠上，音越高；音符画在线上或间里</text>
    </svg>

    <!-- 简谱（独立图型，或作为五线谱的对照） -->
    <template v-if="jianpuModel">
      <p class="jp-head">
        简谱{{ figure.type === 'staff' ? '对照' : '' }}
        <span class="jp-key">{{ jianpuModel.key }}</span>
        <span v-if="jianpuModel.meter" class="jp-key">{{ jianpuModel.meter }}</span>
      </p>
      <svg
        class="svg"
        :viewBox="`0 0 ${jianpuModel.width} 170`"
        role="img"
        :aria-label="jianpuAlt"
        preserveAspectRatio="xMidYMid meet"
      >
        <g v-for="(n, i) in jianpuModel.notes" :key="'jp' + i">
          <text :x="n.x" y="86" class="jp-num" text-anchor="middle">{{ n.deg }}</text>
          <!-- 高八度：数字上方的点 -->
          <circle
            v-for="d in n.dots"
            :key="'up' + d"
            :cx="n.x"
            :cy="52 - (d - 1) * 12"
            r="5.5"
            class="jp-dot"
          />
          <!-- 低八度：数字下方的点 -->
          <circle
            v-for="d in n.lowDots"
            :key="'dn' + d"
            :cx="n.x"
            :cy="106 + (d - 1) * 12"
            r="5.5"
            class="jp-dot"
          />
          <!-- 八分、十六分音符的减时线 -->
          <line
            v-for="d in n.under"
            :key="'un' + d"
            :x1="n.x - 13"
            :y1="98 + (d - 1) * 8"
            :x2="n.x + 13"
            :y2="98 + (d - 1) * 8"
            class="jp-under"
          />
          <!-- 二分、全音符的增时线 -->
          <text
            v-for="d in n.dashes"
            :key="'da' + d"
            :x="n.x + 22 + (d - 1) * 20"
            y="86"
            class="jp-dash"
          >
            —
          </text>
        </g>
      </svg>
      <p class="jp-note">数字 1—7 是级数，上面加点高八度，下面加点低八度</p>
    </template>

    <!-- 钢琴键盘 -->
    <svg
      v-if="figure.type === 'keyboard'"
      class="svg"
      :viewBox="`0 0 ${keyboardModel.width} 170`"
      role="img"
      :aria-label="alt"
      preserveAspectRatio="xMidYMid meet"
    >
      <g v-for="k in keyboardModel.whites" :key="k.name">
        <rect
          :x="k.x + 1"
          y="0"
          :width="k.w - 2"
          :height="132"
          rx="4"
          class="white-key"
          :class="{ on: k.on }"
        />
        <text :x="k.x + k.w / 2" y="122" class="key-label" :class="{ on: k.on }" text-anchor="middle">
          {{ k.letter }}
        </text>
      </g>
      <g v-for="k in keyboardModel.blacks" :key="k.name">
        <rect
          :x="k.x"
          y="0"
          :width="k.w"
          :height="82"
          rx="3"
          class="black-key"
          :class="{ on: k.on }"
        />
      </g>
    </svg>

    <!-- 节奏点阵 -->
    <svg
      v-if="figure.type !== 'staff' && figure.type !== 'keyboard' && figure.type !== 'jianpu'"
      class="svg"
      :viewBox="`0 0 ${rhythmModel.width} ${rhythmModel.height}`"
      role="img"
      :aria-label="alt"
      preserveAspectRatio="xMidYMid meet"
    >
      <g v-for="(row, ri) in rhythmModel.rows" :key="'row' + ri">
        <g v-for="(c, ci) in row.cells" :key="'c' + ri + ci">
          <rect
            :x="c.x"
            :y="row.y + c.y"
            :width="c.size"
            :height="c.size"
            rx="8"
            class="beat-box"
            :class="c.weight"
          />
          <text
            :x="c.x + c.size / 2"
            :y="row.y + c.y + c.size / 2 + 6"
            class="beat-num"
            text-anchor="middle"
          >
            {{ c.num }}
          </text>
          <text
            :x="c.x + c.size / 2"
            :y="row.y + c.y + c.size + 18"
            class="beat-word"
            text-anchor="middle"
          >
            {{ c.label }}
          </text>
        </g>
      </g>
    </svg>

    <!-- 键盘图例：把每个标注键的含义写清楚，读屏也能读 -->
    <ul v-if="figure.type === 'keyboard' && keyboardModel.legend.length" class="legend">
      <li v-for="l in keyboardModel.legend" :key="l.note">
        <span class="dot"></span>{{ l.note }}<template v-if="l.text">：{{ l.text }}</template>
      </li>
    </ul>

    <p v-if="figure.caption" class="cap">{{ figure.caption }}</p>
  </figure>
  </div>
</template>

<style scoped>
.fig {
  margin: 14px 0 0;
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 12px 14px 10px;
  background: var(--panel-soft);
}

.fold-btn {
  width: 100%;
  margin-top: 10px;
  min-height: 44px;
  padding: 0 14px;
  text-align: left;
  border: 1px dashed var(--border);
  border-radius: 10px;
  background: var(--panel-soft);
  color: var(--brand);
  font-weight: 700;
  font-size: 0.92rem;
}

.fold-btn:hover {
  background: var(--brand-weak);
}

.fig.compact {
  margin-top: 10px;
  padding: 10px 12px 8px;
}

/* 聊天与清单里的配图不抢正文，限制高度；点开知识库可看大图 */
.fig.compact .svg {
  max-height: 190px;
}

.fig-cap {
  display: flex;
  gap: 10px;
  align-items: baseline;
  justify-content: space-between;
  flex-wrap: wrap;
  margin-bottom: 8px;
}

.fig-title {
  font-weight: 700;
  font-size: 0.98rem;
}

.svg {
  width: 100%;
  height: auto;
  display: block;
  max-height: 300px;
}

/* 简谱 */
.jp-head {
  margin: 12px 0 2px;
  font-weight: 700;
  font-size: 0.92rem;
  color: var(--text-weak);
  display: flex;
  gap: 10px;
  align-items: baseline;
}

.jp-key {
  font-weight: 600;
  color: var(--text);
}

.jp-num {
  fill: var(--text);
  font-size: 34px;
  font-weight: 700;
}

.jp-dot {
  fill: var(--text);
}

.jp-under {
  stroke: var(--text);
  stroke-width: 3;
  stroke-linecap: round;
}

.jp-dash {
  fill: var(--text);
  font-size: 30px;
}

.jp-hint {
  font-size: 16px;
}

.jp-note {
  margin: 6px 0 0;
  font-size: 0.88rem;
  color: var(--text-weak);
  line-height: 1.6;
}

.fig.compact .jp-note {
  display: none;
}

/* 五线谱 */
.staff-line {
  stroke: var(--text);
  stroke-width: 1.4;
}

.staff-bar {
  stroke: var(--text);
  stroke-width: 2;
}

.staff-hint {
  fill: var(--text-weak);
  font-size: 18px;
}

.staff-meter {
  fill: var(--text);
  font-size: 34px;
  font-weight: 700;
}

.note-head {
  fill: var(--text);
}

.note-stem {
  stroke: var(--text);
  stroke-width: 1.8;
}

.note-label {
  fill: var(--brand);
  font-size: 19px;
  font-weight: 700;
}

body.hc .note-label {
  fill: var(--text);
}

.note-acc {
  fill: var(--text);
  font-size: 15px;
  font-weight: 700;
}

/* 键盘 */
.white-key {
  fill: var(--panel);
  stroke: var(--text);
  stroke-width: 1.6;
}

.white-key.on {
  fill: var(--brand);
}

.black-key {
  fill: #2b2b2b;
  stroke: var(--text);
  stroke-width: 1;
}

.black-key.on {
  fill: var(--brand);
}

.key-label {
  fill: var(--text);
  font-size: 17px;
  font-weight: 700;
}

.key-label.on {
  fill: #fff;
}

body.hc .key-label.on {
  fill: #000;
}

/* 节奏 */
.beat-box {
  fill: var(--brand-weak);
  stroke: var(--brand);
  stroke-width: 2;
}

.beat-box.strong {
  fill: var(--brand);
}

.beat-box.mid {
  fill: var(--brand);
  opacity: 0.65;
}

.beat-num {
  fill: var(--text);
  font-size: 20px;
  font-weight: 700;
}

.beat-box.strong + .beat-num,
.beat-box.mid + .beat-num {
  fill: #fff;
}

body.hc .beat-box.strong + .beat-num,
body.hc .beat-box.mid + .beat-num {
  fill: #000;
}

.beat-word {
  fill: var(--text-weak);
  font-size: 14px;
}

.legend {
  list-style: none;
  padding: 0;
  margin: 10px 0 0;
  display: flex;
  flex-wrap: wrap;
  gap: 6px 18px;
  font-size: 0.88rem;
  color: var(--text-weak);
}

.legend li {
  display: flex;
  align-items: center;
  gap: 6px;
}

.dot {
  width: 10px;
  height: 10px;
  border-radius: 2px;
  background: var(--brand);
  flex: 0 0 auto;
}

.cap {
  margin: 8px 0 0;
  font-size: 0.86rem;
  color: var(--text-weak);
  line-height: 1.7;
}

.mini {
  background: var(--brand-weak);
  color: var(--text);
  border: 2px solid var(--border);
  border-radius: 6px;
  padding: 4px 10px;
  font-size: 0.82rem;
  flex: 0 0 auto;
}
</style>
