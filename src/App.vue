<script setup>
import { computed, onMounted, watch } from 'vue'
import {
  settings,
  view,
  go,
  setMode,
  MODES,
  speechSupported,
  stopSpeak,
} from './store'
import ChatView from './views/ChatView.vue'
import PathView from './views/PathView.vue'
import RhythmView from './views/RhythmView.vue'
import KbView from './views/KbView.vue'
import FiguresView from './views/FiguresView.vue'
import CompareView from './views/CompareView.vue'

const TABS = [
  { name: 'chat', label: '问答', tip: '向助手提音乐问题' },
  { name: 'path', label: '学习路径', tip: '生成计划、记录进度、做练习' },
  { name: 'rhythm', label: '节奏训练', tip: '节拍器，可看、可听、可摸' },
  { name: 'kb', label: '知识库', tip: '查看 48 条音乐知识点原文' },
  { name: 'figs', label: '看图学', tip: '按图浏览知识点，可打印学习卡' },
  { name: 'cmp', label: '对照', tip: '同一知识点，听障版和视障版并排对照' },
]

const modeLabel = computed(
  () => MODES.find((m) => m.value === settings.profile)?.label || '通用模式'
)

function pickMode(m) {
  setMode(m.value)
}

function onTab(name) {
  stopSpeak()
  go(name)
}

/* 支持 ?view=path 这样的直达链接，方便演示时一键打开某一页 */
onMounted(() => {
  const v = new URLSearchParams(location.search).get('view')
  if (v && TABS.some((t) => t.name === v)) view.name = v
})

watch(
  () => view.name,
  (n) => {
    const url = new URL(location.href)
    url.searchParams.set('view', n)
    history.replaceState({}, '', url)
  }
)
</script>

<template>
  <a class="skip-link" href="#main">跳到主要内容</a>

  <header class="hero">
    <div class="hero-inner">
      <div class="brand">
        <p class="eyebrow">微专业毕业设计 · 无障碍学习</p>
        <h1>无障碍音乐学习助手</h1>
        <p class="sub">看得见节奏，听得到谱面，摸得着拍子 —— 面向听障、视障与肢体障碍学习者</p>
      </div>
      <div class="hero-badges" aria-hidden="true">
        <span>48 条知识库</span>
        <span>21 张配图</span>
        <span>四种使用模式</span>
      </div>
    </div>
  </header>

  <div class="app">
    <!-- 无障碍设置：一进来就能调，但不再占满整屏 -->
    <section class="bar" aria-labelledby="mode-title">
      <h2 id="mode-title" class="bar-title">使用模式</h2>
      <div class="modes" role="group" aria-labelledby="mode-title">
        <button
          v-for="m in MODES"
          :key="m.value"
          type="button"
          class="mode-btn"
          :class="{ on: settings.profile === m.value }"
          :aria-pressed="settings.profile === m.value"
          :aria-label="`${m.label}：${m.desc}`"
          @click="pickMode(m)"
        >
          <span class="mode-name">{{ m.label }}</span>
        </button>
      </div>

      <div class="toggles" role="group" aria-label="显示与朗读开关">
        <button
          type="button"
          class="tg"
          :aria-pressed="settings.lg"
          @click="settings.lg = !settings.lg"
        >
          大字号 · {{ settings.lg ? '开' : '关' }}
        </button>
        <button
          type="button"
          class="tg"
          :aria-pressed="settings.hc"
          @click="settings.hc = !settings.hc"
        >
          高对比度 · {{ settings.hc ? '开' : '关' }}
        </button>
        <button
          type="button"
          class="tg"
          :aria-pressed="settings.autoSpeak"
          :disabled="!speechSupported"
          @click="settings.autoSpeak = !settings.autoSpeak"
        >
          自动朗读 · {{ settings.autoSpeak ? '开' : '关' }}
        </button>
      </div>

      <p class="sr-only" role="status">当前模式：{{ modeLabel }}</p>
      <p v-if="!speechSupported" class="warn">
        这个浏览器不支持语音朗读，建议用 Edge 或 Chrome。
      </p>
    </section>

    <!-- 主导航 -->
    <nav class="tabs" aria-label="功能导航">
      <button
        v-for="t in TABS"
        :key="t.name"
        type="button"
        class="tab"
        :class="{ on: view.name === t.name }"
        :aria-current="view.name === t.name ? 'page' : null"
        @click="onTab(t.name)"
      >
        {{ t.label }}
      </button>
    </nav>

    <p class="sr-only" role="status">已切换到{{ TABS.find((t) => t.name === view.name)?.label }}</p>

    <main id="main" tabindex="-1">
      <!-- 问答页用 v-show 保住对话记录，切回来还在 -->
      <ChatView v-show="view.name === 'chat'" />
      <PathView v-if="view.name === 'path'" />
      <RhythmView v-if="view.name === 'rhythm'" />
      <KbView v-if="view.name === 'kb'" />
      <FiguresView v-if="view.name === 'figs'" />
      <CompareView v-if="view.name === 'cmp'" />
    </main>

    <footer class="site-footer">
      <p>微专业毕业设计作品 · 回答由大模型结合内置知识库生成，仅供参考，专业问题请以教材和教师讲解为准。</p>
    </footer>
  </div>
</template>

<style scoped>
/* ===== 顶部横幅 ===== */
.hero {
  background: var(--bg-hero);
  border-bottom: 1px solid var(--line);
  padding: 34px 18px 30px;
}

.hero-inner {
  max-width: 1080px;
  margin: 0 auto;
  display: flex;
  gap: 18px;
  align-items: flex-end;
  justify-content: space-between;
  flex-wrap: wrap;
}

.eyebrow {
  margin: 0 0 8px;
  font-size: 0.8rem;
  letter-spacing: 0.12em;
  color: var(--brand);
  font-weight: 700;
}

.brand h1 {
  font-size: 2rem;
  margin: 0 0 8px;
  line-height: 1.2;
  letter-spacing: -0.02em;
}

.sub {
  margin: 0;
  color: var(--text-weak);
  font-size: 0.98rem;
  max-width: 46ch;
}

.hero-badges {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.hero-badges span {
  font-size: 0.82rem;
  color: var(--brand-deep);
  background: #ffffffcc;
  border: 1px solid #d7e3ff;
  border-radius: 999px;
  padding: 4px 12px;
}

body.hc .hero-badges span {
  background: transparent;
  border-color: var(--border);
  color: var(--text);
}

@media (max-width: 640px) {
  .hero {
    padding: 24px 16px 20px;
  }

  .brand h1 {
    font-size: 1.55rem;
  }

  .hero-badges {
    display: none;
  }
}

.app {
  max-width: 1080px;
  margin: 0 auto;
  padding: 18px 18px 72px;
}

@media (max-width: 640px) {
  .app {
    padding: 14px 14px 56px;
  }
}

/* ===== 模式条：一行放完，不再占满首屏 ===== */
.bar {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  box-shadow: var(--shadow-sm);
  padding: 12px 14px;
  margin-bottom: 12px;
  display: flex;
  gap: 14px;
  align-items: center;
  flex-wrap: wrap;
}

.bar-title {
  margin: 0;
  font-size: 0.78rem;
  letter-spacing: 0.1em;
  color: var(--text-weak);
  font-weight: 700;
}

.modes {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.mode-btn {
  padding: 0 14px;
  min-height: 40px;
  background: var(--panel-soft);
  border: 1px solid var(--border);
  border-radius: 999px;
  color: var(--text);
  font-size: 0.94rem;
  transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
}

.mode-btn:hover {
  border-color: var(--brand);
}

.mode-btn.on {
  background: var(--brand);
  border-color: var(--brand);
  color: #fff;
  font-weight: 700;
}

body.hc .mode-btn.on {
  color: #000;
}

.mode-name {
  font-weight: inherit;
}

.toggles {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-left: auto;
}

.tg {
  padding: 0 12px;
  background: var(--panel);
  color: var(--text);
  border: 1px solid var(--border);
  border-radius: 999px;
  min-height: 36px;
  font-size: 0.88rem;
}

.tg[aria-pressed='true'] {
  background: var(--brand-weak);
  border-color: var(--brand);
  color: var(--brand-deep);
  font-weight: 700;
}

body.hc .tg[aria-pressed='true'] {
  background: transparent;
  color: var(--text);
}

.tg:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.warn {
  width: 100%;
  margin: 6px 0 0;
  color: var(--danger);
  font-weight: 700;
  font-size: 0.88rem;
}

@media (max-width: 780px) {
  .toggles {
    margin-left: 0;
  }
}

/* ===== 导航：胶囊式，窄屏可横向滚动 ===== */
.tabs {
  display: flex;
  gap: 6px;
  flex-wrap: nowrap;
  overflow-x: auto;
  scrollbar-width: none;
  margin: 16px 0 16px;
  padding: 6px;
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 999px;
  box-shadow: var(--shadow-sm);
}

.tabs::-webkit-scrollbar {
  display: none;
}

@media (max-width: 820px) {
  .tab {
    padding: 0 13px;
    font-size: 0.92rem;
    min-height: 40px;
  }
}

.tab {
  padding: 0 18px;
  min-height: 42px;
  background: transparent;
  color: var(--text-weak);
  border: none;
  border-radius: 999px;
  font-size: 0.98rem;
  white-space: nowrap;
  flex: 0 0 auto;
  transition: background 0.15s ease, color 0.15s ease;
}

.tab:hover {
  color: var(--text);
  background: var(--panel-soft);
}

.tab.on {
  background: var(--brand);
  color: #fff;
  font-weight: 700;
}

body.hc .tab.on {
  color: #000;
}

.site-footer {
  margin-top: 34px;
  text-align: center;
  color: var(--text-weak);
  font-size: 0.82rem;
  line-height: 1.7;
}

.site-footer p {
  margin: 0 auto;
  max-width: 60ch;
}
</style>
