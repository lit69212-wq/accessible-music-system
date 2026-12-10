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
  { name: 'cmp', label: '双版本', tip: '同一知识点，听障版和视障版并排对照' },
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

  <div class="app">
    <header class="site-header">
      <div class="brand">
        <h1>无障碍音乐学习助手</h1>
        <p class="sub">面向听障、视障与肢体障碍学习者的音乐学习支持系统</p>
      </div>
    </header>

    <!-- 无障碍设置：放最上面，一进来就能调 -->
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
          @click="pickMode(m)"
        >
          <span class="mode-name">{{ m.label }}</span>
          <span class="mode-desc">{{ m.desc }}</span>
        </button>
      </div>

      <div class="toggles" role="group" aria-label="显示与朗读开关">
        <button
          type="button"
          class="tg"
          :aria-pressed="settings.lg"
          @click="settings.lg = !settings.lg"
        >
          大字号：{{ settings.lg ? '开' : '关' }}
        </button>
        <button
          type="button"
          class="tg"
          :aria-pressed="settings.hc"
          @click="settings.hc = !settings.hc"
        >
          高对比度：{{ settings.hc ? '开' : '关' }}
        </button>
        <button
          type="button"
          class="tg"
          :aria-pressed="settings.autoSpeak"
          :disabled="!speechSupported"
          @click="settings.autoSpeak = !settings.autoSpeak"
        >
          自动朗读：{{ settings.autoSpeak ? '开' : '关' }}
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
.app {
  max-width: 980px;
  margin: 0 auto;
  padding: 22px 18px 64px;
}

.site-header {
  margin-bottom: 18px;
}

.brand h1 {
  font-size: 1.6rem;
  margin: 0 0 6px;
  line-height: 1.3;
}

.sub {
  margin: 0;
  color: var(--text-weak);
  font-size: 0.95rem;
}

.bar {
  background: var(--panel);
  border: 2px solid var(--border);
  border-radius: 12px;
  padding: 14px 16px;
  margin-bottom: 14px;
}

.bar-title {
  margin: 0 0 10px;
  font-size: 0.95rem;
  letter-spacing: 0.04em;
  color: var(--text-weak);
}

.modes {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
}

@media (max-width: 720px) {
  .modes {
    grid-template-columns: repeat(2, 1fr);
  }
}

.mode-btn {
  display: flex;
  flex-direction: column;
  gap: 4px;
  text-align: left;
  padding: 10px 12px;
  background: var(--brand-weak);
  border: 2px solid var(--border);
  border-radius: 10px;
  color: var(--text);
  min-height: 56px;
}

.mode-btn.on {
  background: var(--brand);
  border-color: var(--brand);
  color: #fff;
}

body.hc .mode-btn.on {
  color: #000;
}

.mode-name {
  font-weight: 700;
}

.mode-desc {
  font-size: 0.8rem;
  line-height: 1.45;
  opacity: 0.85;
}

.toggles {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 12px;
}

.tg {
  padding: 8px 14px;
  background: var(--panel);
  color: var(--text);
  border: 2px solid var(--border);
  border-radius: 8px;
  min-height: 44px;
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

.warn {
  margin: 10px 0 0;
  color: var(--danger);
  font-weight: 700;
  font-size: 0.9rem;
}

.tabs {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 16px;
  border-bottom: 2px solid var(--border);
  padding-bottom: 0;
}

.tab {
  padding: 11px 20px;
  background: transparent;
  color: var(--text);
  border: 2px solid transparent;
  border-bottom: none;
  border-radius: 10px 10px 0 0;
  font-size: 1.02rem;
  min-height: 46px;
}

.tab.on {
  background: var(--panel);
  border-color: var(--border);
  font-weight: 700;
  color: var(--brand);
}

body.hc .tab.on {
  color: var(--text);
  border-color: var(--border);
}

.site-footer {
  margin-top: 30px;
  text-align: center;
  color: var(--text-weak);
  font-size: 0.85rem;
}

.site-footer p {
  margin: 0;
}
</style>
