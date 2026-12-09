<script setup>
import { computed, nextTick, onBeforeUnmount, ref } from 'vue'

/* ========== 用户画像设置 ========== */
const profile = ref('hearing')      // hearing 听障 / vision 视障 / motor 肢体障碍 / none 一般
const level = ref('零基础')
const highContrast = ref(false)     // 高对比度模式
const largeFont = ref(false)        // 大字号模式
const autoSpeak = ref(false)        // 回答后自动朗读

/* ========== 对话状态 ========== */
const messages = ref([])            // { role: 'user' | 'assistant', content: string }
const question = ref('')
const loading = ref(false)
const errorText = ref('')
const chatBox = ref(null)
const inputBox = ref(null)

const profileOptions = [
  { value: 'hearing', label: '听障学习者' },
  { value: 'vision', label: '视障学习者' },
  { value: 'motor', label: '肢体障碍学习者' },
  { value: 'none', label: '一般学习者' },
]

const levelOptions = ['零基础', '入门', '有一定基础']

/* 高对比度 / 大字号：切换 body 上的类，样式表里统一定义 */
function toggleContrast() {
  highContrast.value = !highContrast.value
  document.body.classList.toggle('hc', highContrast.value)
}

function toggleLargeFont() {
  largeFont.value = !largeFont.value
  document.body.classList.toggle('lg', largeFont.value)
}

/* ========== 语音朗读（浏览器自带 Web Speech API，零成本、无需后端） ========== */
const speechSupported = computed(
  () => typeof window !== 'undefined' && 'speechSynthesis' in window
)
let currentUtterance = null

function stripForSpeech(text) {
  // 去掉 markdown 符号，避免读屏把 # 星号也读出来
  return text.replace(/[#*`>]/g, '').replace(/\n{2,}/g, '\n')
}

function speak(text) {
  if (!speechSupported.value || !text) return
  window.speechSynthesis.cancel()
  const u = new SpeechSynthesisUtterance(stripForSpeech(text))
  u.lang = 'zh-CN'
  u.rate = 0.95
  currentUtterance = u
  window.speechSynthesis.speak(u)
}

function stopSpeak() {
  if (speechSupported.value) window.speechSynthesis.cancel()
}

onBeforeUnmount(stopSpeak)

/* ========== 发送问题 ========== */
async function scrollToBottom() {
  await nextTick()
  if (chatBox.value) chatBox.value.scrollTop = chatBox.value.scrollHeight
}

/* 去掉模型可能残留的 Markdown 符号，读屏软件会把这些符号念出来 */
function cleanText(text) {
  return text
    .replace(/\*\*/g, '')
    .replace(/^#{1,6}\s*/gm, '')
    .replace(/`/g, '')
    .replace(/^\s*[-*]\s+/gm, '· ')
    .trim()
}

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
        profile: profile.value,
        level: level.value,
        // 只回传对话历史，不带当前这句（后端会自己拼最后一句）
        history: messages.value.slice(0, -1).slice(-10),
      }),
    })

    const data = await resp.json().catch(() => ({}))

    if (!resp.ok) {
      errorText.value = data.error || `请求失败（HTTP ${resp.status}）`
      messages.value.pop() // 失败就把这条用户消息撤回，避免对话错位
      if (data.error) question.value = q
      return
    }

    const answer = cleanText(data.answer || '')
    // 记录响应耗时，答辩时可以直接当“响应延迟”指标展示
    const cost = ((Date.now() - startedAt) / 1000).toFixed(1)
    messages.value.push({
      role: 'assistant',
      content: answer,
      cost,
      sources: data.sources || [],
      retrieval: data.retrieval || '',
    })
    if (autoSpeak.value) speak(answer)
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

/* Ctrl+Enter 发送，Enter 换行——方便肢体障碍用户少按一次键 */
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
</script>

<template>
  <!-- 键盘用户按第一下 Tab 就能跳过导航直达主内容 -->
  <a class="skip-link" href="#main">跳到主要内容</a>

  <div class="wrap">
    <header class="site-header">
      <h1>无障碍音乐学习助手</h1>
      <p class="sub">面向听障、视障与肢体障碍学习者的音乐学习支持系统</p>
    </header>

    <main id="main" tabindex="-1">
      <!-- ============ 无障碍设置 ============ -->
      <section class="panel" aria-labelledby="settings-title">
        <h2 id="settings-title">学习设置</h2>

        <div class="field">
          <label for="profile">我的情况</label>
          <select id="profile" v-model="profile">
            <option v-for="opt in profileOptions" :key="opt.value" :value="opt.value">
              {{ opt.label }}
            </option>
          </select>
          <p class="hint">系统会按你选的感知方式调整讲解方式。</p>
        </div>

        <div class="field">
          <label for="level">音乐基础</label>
          <select id="level" v-model="level">
            <option v-for="lv in levelOptions" :key="lv" :value="lv">{{ lv }}</option>
          </select>
        </div>

        <div class="switches">
          <button
            type="button"
            class="switch"
            :aria-pressed="highContrast"
            @click="toggleContrast"
          >
            高对比度：{{ highContrast ? '开' : '关' }}
          </button>

          <button
            type="button"
            class="switch"
            :aria-pressed="largeFont"
            @click="toggleLargeFont"
          >
            大字号：{{ largeFont ? '开' : '关' }}
          </button>

          <button
            type="button"
            class="switch"
            :aria-pressed="autoSpeak"
            :disabled="!speechSupported"
            @click="autoSpeak = !autoSpeak"
          >
            自动朗读：{{ autoSpeak ? '开' : '关' }}
          </button>
        </div>

        <p v-if="!speechSupported" class="hint warn">
          当前浏览器不支持语音朗读，建议使用 Edge 或 Chrome。
        </p>
      </section>

      <!-- ============ 对话区 ============ -->
      <section class="panel" aria-labelledby="chat-title">
        <h2 id="chat-title">提问</h2>

        <!-- 朗读结果区域：role=log + aria-live 让读屏软件自动播报新内容 -->
        <div
          ref="chatBox"
          class="chat-box"
          role="log"
          aria-live="polite"
          aria-relevant="additions"
        >
          <p v-if="messages.length === 0" class="empty">
            还没有对话。可以试着问：什么是四分音符？大调和小调听起来有什么不同？怎样练习打拍子？
          </p>

          <article
            v-for="(msg, i) in messages"
            :key="i"
            class="msg"
            :class="msg.role"
          >
            <h3 class="msg-who">{{ msg.role === 'user' ? '我的问题' : '助手的回答' }}</h3>
            <p class="msg-body">{{ msg.content }}</p>

            <p v-if="msg.cost" class="cost">本次回答用时 {{ msg.cost }} 秒</p>

            <div v-if="msg.sources && msg.sources.length" class="sources">
              <span class="sources-label">依据知识库条目：</span>
              <span v-for="(s, si) in msg.sources" :key="s.id" class="chip">
                {{ s.topic }}<template v-if="si < msg.sources.length - 1">、</template>
              </span>
            </div>

            <div v-if="msg.role === 'assistant'" class="msg-actions">
              <button type="button" class="mini" @click="speak(msg.content)">朗读这段</button>
              <button type="button" class="mini" @click="stopSpeak">停止朗读</button>
            </div>
          </article>

          <p v-if="loading" class="loading" role="status">助手正在思考，请稍候……</p>
        </div>

        <!-- 错误提示：role=alert 让读屏软件立刻播报 -->
        <p v-if="errorText" class="error" role="alert">{{ errorText }}</p>

        <div class="field">
          <label for="question">你的问题</label>
          <textarea
            id="question"
            ref="inputBox"
            v-model="question"
            rows="3"
            placeholder="例如：音程是什么？我怎么用视觉的方式理解三拍子的节奏？"
            @keydown="onKeydown"
          ></textarea>
          <p class="hint">按 Ctrl + Enter 快速发送，单独按 Enter 是换行。</p>
        </div>

        <div class="actions">
          <button type="button" class="primary" :disabled="loading || !question.trim()" @click="send">
            {{ loading ? '发送中……' : '发送问题' }}
          </button>
          <button type="button" class="switch" :disabled="loading" @click="clearChat">
            清空对话
          </button>
        </div>
      </section>
    </main>

    <footer class="site-footer">
      <p>微专业毕业设计作品 · 内容由大模型生成，仅供参考，专业问题请以教材和教师讲解为准。</p>
    </footer>
  </div>
</template>

<style scoped>
.wrap {
  max-width: 860px;
  margin: 0 auto;
  padding: 24px 18px 60px;
}

.site-header {
  margin-bottom: 22px;
}

h1 {
  font-size: 1.6rem;
  margin: 0 0 6px;
  line-height: 1.3;
}

.sub {
  margin: 0;
  color: var(--text-weak);
  font-size: 0.95rem;
}

.panel {
  background: var(--panel);
  border: 2px solid var(--border);
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 20px;
}

h2 {
  font-size: 1.15rem;
  margin: 0 0 16px;
  padding-bottom: 8px;
  border-bottom: 2px solid var(--border);
}

.field {
  margin-bottom: 16px;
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

.hint.warn {
  color: var(--danger);
  font-weight: 700;
}

.switches {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 8px;
}

.switch {
  background: var(--panel);
  color: var(--text);
  border: 2px solid var(--border);
  border-radius: 8px;
  padding: 9px 14px;
}

.switch[aria-pressed='true'] {
  background: var(--brand);
  color: #fff;
  font-weight: 700;
}

body.hc .switch[aria-pressed='true'] {
  color: #000;
}

.switch:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.chat-box {
  max-height: 460px;
  overflow-y: auto;
  border: 2px dashed var(--border);
  border-radius: 10px;
  padding: 14px;
  margin-bottom: 16px;
  background: var(--bg);
}

.empty {
  color: var(--text-weak);
  margin: 0;
}

.msg {
  margin-bottom: 18px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
}

.msg:last-child {
  border-bottom: none;
  margin-bottom: 0;
  padding-bottom: 0;
}

.msg-who {
  font-size: 0.82rem;
  margin: 0 0 6px;
  letter-spacing: 0.05em;
  color: var(--text-weak);
  text-transform: none;
}

.msg.user .msg-who {
  color: var(--brand);
}

.msg-body {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
}

.msg-actions {
  margin-top: 10px;
  display: flex;
  gap: 8px;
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

.chip {
  display: inline;
}

.mini {
  background: var(--brand-weak);
  color: var(--text);
  border: 2px solid var(--border);
  border-radius: 6px;
  padding: 5px 12px;
  font-size: 0.88rem;
}

.loading {
  margin: 0;
  color: var(--text-weak);
  font-style: normal;
}

.error {
  margin: 0 0 16px;
  padding: 12px 14px;
  border: 2px solid var(--danger);
  border-radius: 8px;
  color: var(--danger);
  font-weight: 700;
  background: var(--panel);
}

.actions {
  display: flex;
  gap: 12px;
  align-items: center;
}

.primary {
  background: var(--brand);
  color: #fff;
  border: 2px solid var(--brand);
  border-radius: 8px;
  padding: 11px 26px;
  font-weight: 700;
}

body.hc .primary {
  color: #000;
}

.primary:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.site-footer {
  margin-top: 28px;
  text-align: center;
  color: var(--text-weak);
  font-size: 0.85rem;
}

.site-footer p {
  margin: 0;
}
</style>
