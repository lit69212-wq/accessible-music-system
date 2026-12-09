<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { speak } from '../store'

const bpm = ref(80)
const beats = ref(4)
const running = ref(false)
const current = ref(-1)

const soundOn = ref(true)
const vibrateOn = ref(true)

const vibrateSupported = typeof navigator !== 'undefined' && 'vibrate' in navigator

/* 每拍的强弱标记：二拍子 强弱、三拍子 强弱弱、四拍子 强弱次强弱 */
const beatPattern = computed(() => {
  if (beats.value === 2) return ['强', '弱']
  if (beats.value === 3) return ['强', '弱', '弱']
  return ['强', '弱', '次强', '弱']
})

let ctx = null
let timer = null
let nextTime = 0
let beatIdx = 0

function initAudio() {
  if (!ctx) {
    const AC = window.AudioContext || window.webkitAudioContext
    ctx = new AC()
  }
  if (ctx.state === 'suspended') ctx.resume()
}

/* 用 AudioContext 定时，比 setInterval 准，节拍不会越拖越慢 */
function clickAt(time, strong) {
  if (!soundOn.value || !ctx) return
  const osc = ctx.createOscillator()
  const gain = ctx.createGain()
  osc.frequency.value = strong ? 980 : 620
  gain.gain.setValueAtTime(0.0001, time)
  gain.gain.exponentialRampToValueAtTime(0.4, time + 0.004)
  gain.gain.exponentialRampToValueAtTime(0.0001, time + 0.07)
  osc.connect(gain)
  gain.connect(ctx.destination)
  osc.start(time)
  osc.stop(time + 0.09)
}

function fireFeedback(time, index, strong) {
  const delay = Math.max(0, (time - (ctx ? ctx.currentTime : 0)) * 1000)
  setTimeout(() => {
    current.value = index
    if (vibrateOn.value && vibrateSupported) {
      navigator.vibrate(strong ? 120 : 45)
    }
  }, delay)
}

function tick() {
  const secPerBeat = 60 / bpm.value
  while (nextTime < ctx.currentTime + 0.12) {
    const strong = beatIdx === 0
    clickAt(nextTime, strong)
    fireFeedback(nextTime, beatIdx, strong)
    nextTime += secPerBeat
    beatIdx = (beatIdx + 1) % beats.value
  }
}

function start() {
  initAudio()
  running.value = true
  beatIdx = 0
  nextTime = ctx.currentTime + 0.15
  timer = setInterval(tick, 25)
  tick()
}

function stop() {
  running.value = false
  current.value = -1
  if (timer) clearInterval(timer)
  timer = null
  if (vibrateSupported) navigator.vibrate(0)
}

function toggle() {
  running.value ? stop() : start()
}

function setBeat(n) {
  const wasRunning = running.value
  if (wasRunning) stop()
  beats.value = n
  if (wasRunning) start()
}

function bumpBpm(delta) {
  bpm.value = Math.min(180, Math.max(40, bpm.value + delta))
}

function patternText() {
  return beatPattern.value.join('、')
}

onBeforeUnmount(() => {
  stop()
  if (ctx) ctx.close()
})
</script>

<template>
  <section class="panel" aria-labelledby="rhythm-title">
    <h2 id="rhythm-title">节奏训练</h2>

    <p class="lead">
      节拍器同时走三条通道：屏幕上每一拍亮一次、耳机里响一声、手机上震一下。
      听不清声音的人可以关掉声音，只看和摸；看不见屏幕的人可以只留声音。
    </p>

    <!-- 可视节拍条 -->
    <div class="beat-row" role="img" :aria-label="`当前 ${beats} 拍，每分钟 ${bpm} 拍，强弱规律 ${patternText()}`">
      <div
        v-for="i in beats"
        :key="i"
        class="beat"
        :class="{ on: current === i - 1, strong: i === 1 }"
      >
        <span class="beat-num">{{ i }}</span>
        <span class="beat-word">{{ beatPattern[i - 1] }}</span>
      </div>
    </div>

    <p class="status" role="status">
      {{ running ? `正在进行：每小节 ${beats} 拍，每分钟 ${bpm} 拍` : '已停止' }}
    </p>

    <div class="control">
      <button type="button" class="big" :aria-pressed="running" @click="toggle">
        {{ running ? '停止' : '开始' }}
      </button>

      <div class="ctrl-group" role="group" aria-label="拍号">
        <span class="ctrl-label">每小节</span>
        <button
          v-for="n in [2, 3, 4]"
          :key="n"
          type="button"
          class="chip"
          :aria-pressed="beats === n"
          @click="setBeat(n)"
        >
          {{ n }} 拍
        </button>
      </div>
    </div>

    <div class="field">
      <label for="bpm">速度：{{ bpm }} BPM（每分钟 {{ bpm }} 拍）</label>
      <input id="bpm" v-model.number="bpm" type="range" min="40" max="180" step="1" />
      <p class="hint">
        60 BPM 大约等于平静时的心跳，最适合初学；熟练后再往 80、100 加。
      </p>
      <div class="presets">
        <button type="button" class="mini" @click="bpm = 60">60 BPM</button>
        <button type="button" class="mini" @click="bpm = 80">80 BPM</button>
        <button type="button" class="mini" @click="bpm = 100">100 BPM</button>
        <button type="button" class="mini" @click="bumpBpm(-5)">慢一点</button>
        <button type="button" class="mini" @click="bumpBpm(5)">快一点</button>
      </div>
    </div>

    <div class="toggles" role="group" aria-label="输出通道">
      <button type="button" class="tg" :aria-pressed="soundOn" @click="soundOn = !soundOn">
        声音：{{ soundOn ? '开' : '关' }}
      </button>
      <button
        type="button"
        class="tg"
        :aria-pressed="vibrateOn"
        :disabled="!vibrateSupported"
        @click="vibrateOn = !vibrateOn"
      >
        振动：{{ vibrateOn ? '开' : '关' }}
      </button>
      <button type="button" class="tg" @click="speak(`现在是${beats}拍子，强弱规律是${patternText()}`)">
        朗读拍号
      </button>
    </div>

    <p v-if="!vibrateSupported" class="hint">
      这个浏览器不支持振动。手机上请用安卓 Chrome，iPhone 的 Safari 不开放振动接口。
    </p>

    <!-- 三种用法，对应三类用户 -->
    <div class="tips">
      <h3>怎么用</h3>
      <ul>
        <li><strong>听障</strong>：关掉声音，把手机贴在掌心或放在腿上，跟着「第一下更长更重」的振动数拍子。</li>
        <li><strong>视障</strong>：只留声音，先听强弱规律再跟着拍手，二拍、三拍、四拍各听一轮就能听出差别。</li>
        <li><strong>肢体障碍</strong>：只用「开始」「停止」两个大按钮，速度用「快一点」「慢一点」微调，不需要拖滑块。</li>
      </ul>
    </div>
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
  margin: 0 0 18px;
  line-height: 1.8;
}

.beat-row {
  display: flex;
  gap: 12px;
  justify-content: center;
  margin: 10px 0 6px;
}

.beat {
  flex: 1 1 0;
  max-width: 120px;
  border: 3px solid var(--border);
  border-radius: 14px;
  padding: 16px 8px;
  text-align: center;
  background: var(--bg);
  transition: transform 0.08s, background 0.08s;
}

.beat.strong {
  border-width: 4px;
}

.beat.on {
  background: var(--brand);
  border-color: var(--brand);
  transform: scale(1.08);
}

.beat.on .beat-num,
.beat.on .beat-word {
  color: #fff;
}

body.hc .beat.on .beat-num,
body.hc .beat.on .beat-word {
  color: #000;
}

.beat-num {
  display: block;
  font-size: 1.9rem;
  font-weight: 700;
  line-height: 1.1;
}

.beat-word {
  display: block;
  font-size: 0.82rem;
  color: var(--text-weak);
  margin-top: 4px;
}

body.hc .beat-word {
  color: var(--text);
}

.status {
  margin: 6px 0 16px;
  text-align: center;
  color: var(--text-weak);
  font-size: 0.9rem;
}

.control {
  display: flex;
  gap: 14px;
  align-items: center;
  flex-wrap: wrap;
  margin-bottom: 18px;
}

.big {
  background: var(--brand);
  border: 2px solid var(--brand);
  color: #fff;
  border-radius: 12px;
  font-weight: 700;
  font-size: 1.15rem;
  padding: 16px 42px;
  min-height: 60px;
  min-width: 160px;
}

body.hc .big {
  color: #000;
}

.ctrl-group {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}

.ctrl-label {
  font-size: 0.9rem;
  color: var(--text-weak);
}

.chip {
  border: 2px solid var(--border);
  background: var(--panel);
  color: var(--text);
  border-radius: 999px;
  padding: 8px 16px;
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

.field {
  margin-bottom: 16px;
}

label {
  display: block;
  font-weight: 700;
  margin-bottom: 8px;
}

input[type='range'] {
  width: 100%;
  height: 32px;
}

.hint {
  margin: 6px 0 0;
  font-size: 0.88rem;
  color: var(--text-weak);
}

.presets {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 10px;
}

.mini {
  background: var(--panel);
  color: var(--text);
  border: 2px solid var(--border);
  border-radius: 6px;
  padding: 7px 12px;
  font-size: 0.88rem;
  min-height: 40px;
}

.toggles {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}

.tg {
  border: 2px solid var(--border);
  background: var(--panel);
  color: var(--text);
  border-radius: 8px;
  padding: 10px 16px;
  min-height: 46px;
}

.tg[aria-pressed='true'] {
  background: var(--brand);
  border-color: var(--brand);
  color: #fff;
  font-weight: 700;
}

body.hc .tg[aria-pressed='true'] {
  color: #000;
}

.tg:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.tips {
  margin-top: 22px;
  border-top: 2px solid var(--border);
  padding-top: 14px;
}

.tips h3 {
  margin: 0 0 10px;
  font-size: 1rem;
}

.tips ul {
  margin: 0;
  padding-left: 22px;
  line-height: 1.9;
}

.tips li {
  margin-bottom: 6px;
}
</style>
