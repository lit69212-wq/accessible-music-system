import { reactive, watch } from 'vue'

/* ===== 全局状态：设置、学习进度、当前页面 =====
   全部持久化到 localStorage，刷新或换页面都不丢。
   无障碍要点：设置一改就立刻重设 body 上的类，样式表统一定义，避免各处重复判断。 */

const LS_KEY = 'ams.state.v1'
let saved = {}
try {
  saved = JSON.parse(localStorage.getItem(LS_KEY) || '{}')
} catch (e) {
  saved = {}
}

export const settings = reactive({
  profile: saved.profile || 'none', // hearing / vision / motor / none
  level: saved.level || '零基础',
  goal: saved.goal || '乐理基础',
  hc: saved.hc ?? false, // 高对比度
  lg: saved.lg ?? false, // 大字号
  autoSpeak: saved.autoSpeak ?? false,
  rate: saved.rate ?? 0.95,
})

export const progress = reactive({
  done: Array.isArray(saved.done) ? saved.done : [],
  plan: saved.plan || null,
  answers: saved.answers || {}, // { 题目id: 是否正确 }
})

export const view = reactive({ name: 'chat' })
export const draft = reactive({ question: '' })

export const MODES = [
  { value: 'hearing', label: '听障模式', desc: '大字号、关闭自动朗读、突出视觉节奏' },
  { value: 'vision', label: '视障模式', desc: '自动朗读、完整文字描述' },
  { value: 'motor', label: '肢体障碍模式', desc: '超大按钮、语音输入' },
  { value: 'none', label: '通用模式', desc: '标准设置' },
]

/* ===== body 类名：hc 高对比、lg 大字号、mode-xxx 交互预设 ===== */
const MODE_CLASSES = ['mode-hearing', 'mode-vision', 'mode-motor', 'mode-none']

export function applyBody() {
  const b = document.body
  b.classList.toggle('hc', settings.hc)
  b.classList.toggle('lg', settings.lg)
  MODE_CLASSES.forEach((c) => b.classList.remove(c))
  b.classList.add('mode-' + settings.profile)
}

function persist() {
  try {
    localStorage.setItem(
      LS_KEY,
      JSON.stringify({
        profile: settings.profile,
        level: settings.level,
        goal: settings.goal,
        hc: settings.hc,
        lg: settings.lg,
        autoSpeak: settings.autoSpeak,
        rate: settings.rate,
        done: progress.done,
        plan: progress.plan,
        answers: progress.answers,
      })
    )
  } catch (e) {
    /* 浏览器禁用了本地存储也不影响使用，只是记不住 */
  }
}

watch(settings, () => {
  applyBody()
  persist()
}, { deep: true })

watch(progress, persist, { deep: true })

applyBody()

/* ===== 模式预设：一键把整套设置切到位 ===== */
export function setMode(mode) {
  settings.profile = mode
  if (mode === 'vision') {
    settings.autoSpeak = true
    settings.lg = true
    settings.hc = false
  } else if (mode === 'hearing') {
    settings.autoSpeak = false
    settings.lg = true
    settings.hc = false
  } else if (mode === 'motor') {
    settings.autoSpeak = true
    settings.lg = true
  } else {
    settings.autoSpeak = false
    settings.lg = false
    settings.hc = false
  }
}

export function go(name) {
  stopSpeak()
  view.name = name
}

/* ===== 学习进度 ===== */
export function isDone(id) {
  return progress.done.includes(id)
}

export function toggleDone(id) {
  const i = progress.done.indexOf(id)
  if (i >= 0) progress.done.splice(i, 1)
  else progress.done.push(id)
}

export function resetProgress() {
  progress.done = []
  progress.plan = null
  progress.answers = {}
}

/* ===== 语音朗读（浏览器自带，零成本） ===== */
export const speechSupported =
  typeof window !== 'undefined' && 'speechSynthesis' in window

export function speak(text, rate) {
  if (!speechSupported || !text) return
  window.speechSynthesis.cancel()
  const u = new SpeechSynthesisUtterance(String(text).replace(/[#*`>]/g, ''))
  u.lang = 'zh-CN'
  u.rate = rate || settings.rate
  window.speechSynthesis.speak(u)
}

export function stopSpeak() {
  if (speechSupported) window.speechSynthesis.cancel()
}

/* ===== 跨页面：把问题带进问答页 ===== */
export function askAbout(question) {
  draft.question = question
  view.name = 'chat'
}

/* 去掉模型可能残留的 Markdown 符号，读屏软件会把这些符号念出来 */
export function cleanText(text) {
  return String(text || '')
    .replace(/\*\*/g, '')
    .replace(/^#{1,6}\s*/gm, '')
    .replace(/`/g, '')
    .replace(/^\s*[-*]\s+/gm, '· ')
    .trim()
}
