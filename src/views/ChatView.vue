<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import {
  settings,
  draft,
  speak,
  stopSpeak,
  speechSupported,
  cleanText,
} from '../store'
import FigureView from '../components/FigureView.vue'

const messages = ref([])
const question = ref('')
const loading = ref(false)
const errorText = ref('')
const chatBox = ref(null)
const inputBox = ref(null)

const suggestions = [
  '什么是四分音符？',
  '三拍子的强弱规律是怎样的？',
  '我是听障学生，怎么用视觉和触觉感受节奏？',
  'C 大调的大三和弦怎么找？',
  '怎样分辨大调和小调？',
]

async function scrollToBottom() {
  await nextTick()
  if (chatBox.value) chatBox.value.scrollTop = chatBox.value.scrollHeight
}

/* 从别的页面点“问助手”带过来的问题 */
watch(
  () => draft.question,
  (q) => {
    if (!q) return
    question.value = q
    draft.question = ''
    nextTick(() => inputBox.value?.focus())
  }
)

function fill(q) {
  question.value = q
  inputBox.value?.focus()
}

/* 一条回答最多展示一张配图：优先选与问题最贴合的条目，否则取第一条带图的 */
function figureOf(msg) {
  if (!msg.sources) return null
  const withFig = msg.sources.filter((s) => s.figure)
  if (!withFig.length) return null
  const q = String(msg.q || '')
  let best = withFig[0]
  let bestScore = -1
  withFig.forEach((s) => {
    let score = 0
    if (q.includes(s.topic)) score += 20
    for (let i = 0; i < s.topic.length - 1; i += 1) {
      if (q.includes(s.topic.slice(i, i + 2))) score += 1
    }
    if (score > bestScore) {
      bestScore = score
      best = s
    }
  })
  return best.figure
}

/* ===== 语音输入：一句一句说，适合肢体障碍用户 ===== */
const recognizing = ref(false)
const voiceSupported = computed(() => {
  if (typeof window === 'undefined') return false
  return 'webkitSpeechRecognition' in window || 'SpeechRecognition' in window
})
let recognition = null

function startVoice() {
  if (!voiceSupported.value || recognizing.value) return
  const R = window.SpeechRecognition || window.webkitSpeechRecognition
  recognition = new R()
  recognition.lang = 'zh-CN'
  recognition.interimResults = false
  recognition.maxAlternatives = 1
  recognizing.value = true
  errorText.value = ''

  recognition.onresult = (e) => {
    const text = e.results[0][0].transcript
    question.value = (question.value ? question.value + ' ' : '') + text
  }
  recognition.onerror = (e) => {
    recognizing.value = false
    errorText.value =
      e.error === 'not-allowed'
        ? '没有麦克风权限，请在浏览器地址栏允许使用麦克风后重试。'
        : '语音识别没有成功，可以直接打字提问。'
  }
  recognition.onend = () => {
    recognizing.value = false
  }
  try {
    recognition.start()
  } catch (e) {
    recognizing.value = false
  }
}

function stopVoice() {
  if (recognition) recognition.stop()
  recognizing.value = false
}

/* ===== 发送 ===== */
async function send() {
  const q = question.value.trim()
  if (!q || loading.value) return

  errorText.value = ''
  messages.value.push({ role: 'user', content: q })
  question.value = ''
  loading.value = true
  const startedAt = Date.now()
  scrollToBottom()

  try {
    const resp = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question: q,
        profile: settings.profile,
        level: settings.level,
        history: messages.value.slice(0, -1).slice(-10),
      }),
    })

    const data = await resp.json().catch(() => ({}))

    if (!resp.ok) {
      errorText.value = data.error || `请求失败（HTTP ${resp.status}）`
      messages.value.pop()
      question.value = q
      return
    }

    const answer = cleanText(data.answer || '')
    const cost = ((Date.now() - startedAt) / 1000).toFixed(1)
    messages.value.push({
      role: 'assistant',
      content: answer,
      cost,
      q,
      sources: data.sources || [],
      retrieval: data.retrieval || '',
    })
    if (settings.autoSpeak) speak(answer)
  } catch (e) {
    errorText.value = '网络异常，请检查网络后重试。'
    messages.value.pop()
    question.value = q
  } finally {
    loading.value = false
    scrollToBottom()
    inputBox.value?.focus()
  }
}

/* Ctrl+Enter 发送，单手也能完成 */
function onKeydown(e) {
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
    e.preventDefault()
    send()
  }
}

function clearChat() {
  messages.value = []
  errorText.value = ''
  stopSpeak()
  inputBox.value?.focus()
}

onBeforeUnmount(() => {
  stopVoice()
  stopSpeak()
})
</script>

<template>
  <section class="panel" aria-labelledby="chat-title">
    <h2 id="chat-title">向助手提问</h2>

    <div class="suggest" role="group" aria-label="可以这样问">
      <button v-for="s in suggestions" :key="s" type="button" class="chip" @click="fill(s)">
        {{ s }}
      </button>
    </div>

    <!-- role=log + aria-live：读屏软件会自动播报新增的回答 -->
    <div ref="chatBox" class="chat-box" role="log" aria-live="polite" aria-relevant="additions">
      <p v-if="messages.length === 0" class="empty">
        还没有对话。点上面的示例问题，或者自己输入一个音乐问题。
      </p>

      <article v-for="(msg, i) in messages" :key="i" class="msg" :class="msg.role">
        <h3 class="msg-who">{{ msg.role === 'user' ? '我的问题' : '助手的回答' }}</h3>
        <p class="msg-body">{{ msg.content }}</p>

        <p v-if="msg.cost" class="cost">本次回答用时 {{ msg.cost }} 秒</p>

        <div v-if="msg.sources && msg.sources.length" class="sources">
          <span class="sources-label">依据知识库条目：</span>
          <span v-for="(s, si) in msg.sources" :key="s.id">
            {{ s.topic }}<template v-if="si < msg.sources.length - 1">、</template>
          </span>
        </div>

        <FigureView
          v-if="figureOf(msg)"
          :figure="figureOf(msg)"
          compact
          foldable
        />

        <div v-if="msg.role === 'assistant'" class="msg-actions">
          <button type="button" class="mini" @click="speak(msg.content)">朗读这段</button>
          <button type="button" class="mini" @click="stopSpeak">停止朗读</button>
        </div>
      </article>

      <p v-if="loading" class="loading" role="status">助手正在思考，请稍候……</p>
    </div>

    <p v-if="errorText" class="error" role="alert">{{ errorText }}</p>

    <div class="field">
      <label for="question">你的问题</label>
      <textarea
        id="question"
        ref="inputBox"
        v-model="question"
        rows="3"
        placeholder="例如：音程是什么？三拍子怎么用视觉的方式理解？"
        @keydown="onKeydown"
      ></textarea>
      <p class="hint">按 Ctrl + Enter 快速发送，单独按 Enter 是换行。</p>
    </div>

    <div class="actions">
      <button type="button" class="primary" :disabled="loading || !question.trim()" @click="send">
        {{ loading ? '发送中……' : '发送问题' }}
      </button>

      <button
        v-if="voiceSupported"
        type="button"
        class="switch"
        :aria-pressed="recognizing"
        :disabled="loading"
        @click="recognizing ? stopVoice() : startVoice()"
      >
        {{ recognizing ? '正在听，点一下停止' : '语音输入' }}
      </button>

      <button type="button" class="switch" :disabled="loading" @click="clearChat">
        清空对话
      </button>
    </div>

    <p v-if="!voiceSupported" class="hint">
      当前浏览器不支持语音输入，可以改用 Chrome 或 Edge。
    </p>
  </section>
</template>

<style scoped>
/* 面板外观统一在 style.css 里定义 */

h2 {
  font-size: 1.25rem;
  margin: 0 0 16px;
  padding-bottom: 0;
  border-bottom: none;
}

.suggest {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
}

.chip {
  background: var(--panel);
  color: var(--text);
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 8px 14px;
  font-size: 0.9rem;
  text-align: left;
  box-shadow: var(--shadow-sm);
  transition: border-color 0.15s ease, background 0.15s ease;
}

.chip:hover {
  border-color: var(--brand);
  background: var(--brand-weak);
}

.chat-box {
  max-height: 480px;
  overflow-y: auto;
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 16px;
  background: var(--panel-soft);
}

.empty {
  color: var(--text-weak);
  margin: 0;
  padding: 18px 6px;
  text-align: center;
}

.msg {
  margin-bottom: 16px;
  padding-bottom: 0;
  border-bottom: none;
}

.msg-who {
  font-size: 0.8rem;
  margin: 0 0 6px;
  color: var(--text-weak);
  letter-spacing: 0.04em;
}

.msg.user .msg-who {
  color: var(--brand);
}

.msg-body {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
}

.msg.user .msg-body {
  background: var(--brand-weak);
  border-radius: 12px;
  padding: 10px 14px;
}

.msg-actions {
  margin-top: 10px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.cost {
  margin: 8px 0 0;
  font-size: 0.82rem;
  color: var(--text-weak);
}

.sources {
  margin-top: 8px;
  font-size: 0.85rem;
  color: var(--text-weak);
  line-height: 1.9;
}

.sources-label {
  font-weight: 700;
}

.mini {
  background: var(--brand-weak);
  color: var(--text);
  border: 2px solid var(--border);
  border-radius: 6px;
  padding: 6px 12px;
  font-size: 0.88rem;
}

.loading {
  margin: 0;
  color: var(--text-weak);
}

.error {
  margin: 0 0 16px;
  padding: 12px 14px;
  border: 2px solid var(--danger);
  border-radius: 8px;
  color: var(--danger);
  font-weight: 700;
}

.field {
  margin-bottom: 14px;
}

label {
  display: block;
  font-weight: 700;
  margin-bottom: 6px;
}

select,
textarea {
  width: 100%;
}

.hint {
  margin: 6px 0 0;
  font-size: 0.88rem;
  color: var(--text-weak);
}

.actions {
  display: flex;
  gap: 12px;
  align-items: center;
  flex-wrap: wrap;
}

.primary {
  background: var(--brand);
  color: #fff;
  border: 2px solid var(--brand);
  border-radius: 8px;
  padding: 12px 26px;
  font-weight: 700;
  min-height: 48px;
}

body.hc .primary {
  color: #000;
}

.primary:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.switch {
  background: var(--panel);
  color: var(--text);
  border: 2px solid var(--border);
  border-radius: 8px;
  padding: 10px 16px;
  min-height: 46px;
}

.switch[aria-pressed='true'] {
  background: var(--brand);
  border-color: var(--brand);
  color: #fff;
  font-weight: 700;
}

body.hc .switch[aria-pressed='true'] {
  color: #000;
}
</style>
