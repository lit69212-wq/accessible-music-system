<script setup>
import { computed, reactive, ref } from 'vue'
import {
  settings,
  progress,
  isDone,
  toggleDone,
  resetProgress,
  speak,
  askAbout,
} from '../store'
import QuizCard from '../components/QuizCard.vue'
import FigureView from '../components/FigureView.vue'

const goals = ['乐理基础', '节奏与律动', '乐器入门', '音乐欣赏']
const levels = ['零基础', '入门', '有一定基础']
const hourOptions = [
  { value: '2', label: '每周 2 小时左右' },
  { value: '4', label: '每周 4 小时左右' },
  { value: '6', label: '每周 6 小时以上' },
]

const form = reactive({
  level: settings.level || '零基础',
  goal: settings.goal || '乐理基础',
  hours: '4',
  device: 'both',
})

const loading = ref(false)
const errorText = ref('')

const plan = computed(() => progress.plan)
const weeklyHours = computed(() => Number(plan.value?.weeklyHours || 4))
const perWeekLimit = computed(() => (weeklyHours.value <= 2 ? 4 : 6))

const totalItems = computed(() => {
  if (!plan.value) return 0
  return plan.value.weeks.reduce((n, w) => n + w.items.length, 0)
})

const doneCount = computed(() => {
  if (!plan.value) return 0
  return plan.value.weeks.reduce(
    (n, w) => n + w.items.filter((it) => isDone(it.id)).length,
    0
  )
})

const donePercent = computed(() =>
  totalItems.value ? Math.round((doneCount.value / totalItems.value) * 100) : 0
)

async function generate() {
  loading.value = true
  errorText.value = ''
  try {
    const qs = new URLSearchParams({
      profile: settings.profile,
      level: form.level,
      goal: form.goal,
    })
    const resp = await fetch('/api/plan?' + qs.toString())
    const data = await resp.json()
    if (!resp.ok) throw new Error(data.error || '生成失败')
    settings.level = form.level
    settings.goal = form.goal
    progress.plan = { ...data, weeklyHours: form.hours, createdAt: Date.now() }
    progress.done = []
    progress.answers = {}
    speak('学习计划已生成，可以开始第一条了。')
  } catch (e) {
    errorText.value = '计划生成失败，请检查网络后重试。'
  } finally {
    loading.value = false
  }
}

function regenerate() {
  resetProgress()
  errorText.value = ''
}

/* ===== 每周练习：按本周知识点的 id 拉题目 ===== */
const quizState = reactive({}) // { [week]: { questions, open, loading } }

async function toggleQuiz(week) {
  const key = week.week
  if (!quizState[key]) quizState[key] = { questions: [], open: false, loading: false }
  const st = quizState[key]

  if (st.open) {
    st.open = false
    return
  }
  if (!st.questions.length) {
    st.loading = true
    try {
      const ids = week.items.map((i) => i.id).join(',')
      const resp = await fetch('/api/quiz?ids=' + encodeURIComponent(ids))
      const data = await resp.json()
      st.questions = data.questions || []
    } catch (e) {
      st.questions = []
    } finally {
      st.loading = false
    }
  }
  st.open = true
  if (!st.questions.length) st.open = false
}

function quizCount(week) {
  const st = quizState[week.week]
  return st && st.questions.length ? st.questions.length : null
}
</script>

<template>
  <section class="panel" aria-labelledby="path-title">
    <h2 id="path-title">我的学习路径</h2>

    <!-- ===== 首次使用：四步引导评估 ===== -->
    <form v-if="!plan" class="intro" @submit.prevent="generate">
      <p class="lead">
        先回答四个问题，系统会按你的情况生成一份四周学习计划。计划里的知识点全部来自内置知识库，可以随时改。
      </p>

      <p class="hint-block">
        现在的使用模式：<strong>{{ settings.profile === 'none' ? '通用' : settings.profile === 'hearing' ? '听障' : settings.profile === 'vision' ? '视障' : '肢体障碍' }}</strong>。
        如果想改，到页面顶部切换。
      </p>

      <div class="field">
        <label for="p-level">1. 你的音乐基础</label>
        <select id="p-level" v-model="form.level">
          <option v-for="l in levels" :key="l" :value="l">{{ l }}</option>
        </select>
      </div>

      <div class="field">
        <label for="p-goal">2. 你最想学什么</label>
        <select id="p-goal" v-model="form.goal">
          <option v-for="g in goals" :key="g" :value="g">{{ g }}</option>
        </select>
      </div>

      <div class="field">
        <label for="p-hours">3. 每周能投入多少时间</label>
        <select id="p-hours" v-model="form.hours">
          <option v-for="o in hourOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
        </select>
        <p class="hint">时间少的时候，系统会把靠后的知识点标成选做，不让计划压垮你。</p>
      </div>

      <div class="field">
        <label for="p-device">4. 你主要用什么设备</label>
        <select id="p-device" v-model="form.device">
          <option value="phone">手机（可以用振动）</option>
          <option value="pc">电脑（键盘操作）</option>
          <option value="both">两个都用</option>
        </select>
      </div>

      <p v-if="errorText" class="error" role="alert">{{ errorText }}</p>

      <button type="submit" class="btn primary" :disabled="loading">
        {{ loading ? '正在生成……' : '生成我的学习计划' }}
      </button>
    </form>

    <!-- ===== 已生成：计划与进度 ===== -->
    <div v-else class="plan">
      <div class="summary">
        <p class="sum-line">
          <strong>{{ plan.goal }}</strong> · {{ plan.level }} ·
          共 {{ totalItems }} 个知识点 · 预计 {{ plan.totalMinutes }} 分钟
        </p>

        <div
          class="bar-wrap"
          role="progressbar"
          :aria-valuemin="0"
          :aria-valuemax="totalItems"
          :aria-valuenow="doneCount"
          :aria-valuetext="`已完成 ${doneCount} 个，共 ${totalItems} 个知识点`"
        >
          <div class="bar-fill" :style="{ width: donePercent + '%' }"></div>
        </div>
        <p class="sum-progress">已完成 {{ doneCount }} / {{ totalItems }} 个知识点（{{ donePercent }}%）</p>
      </div>

      <section v-for="week in plan.weeks" :key="week.week" class="week">
        <h3 class="week-title">第 {{ week.week }} 周 · {{ week.title }}</h3>
        <p class="week-goal">本周目标：{{ week.goal }}</p>
        <p class="week-meta">
          建议用时 {{ week.totalMinutes }} 分钟 · {{ week.items.length }} 个知识点
        </p>

        <details class="strategy">
          <summary>本周无障碍学习策略：{{ week.strategy.topic }}</summary>
          <p>{{ week.strategy.text }}</p>
          <button type="button" class="mini" @click="speak(week.strategy.text)">朗读策略</button>
        </details>

        <ol class="items">
          <li
            v-for="(item, idx) in week.items"
            :key="item.id"
            class="item"
            :class="{ done: isDone(item.id) }"
          >
            <div class="item-head">
              <button
                type="button"
                class="check"
                :aria-pressed="isDone(item.id)"
                :aria-label="(isDone(item.id) ? '取消完成：' : '标记学完：') + item.topic"
                @click="toggleDone(item.id)"
              >
                {{ isDone(item.id) ? '✓' : '○' }}
              </button>

              <div class="item-main">
                <p class="item-topic">
                  {{ item.topic }}
                  <span v-if="item.review" class="tag">复习</span>
                  <span v-if="idx >= perWeekLimit" class="tag soft">选做</span>
                </p>
                <p class="item-meta">{{ item.category }} · {{ item.minutes }} 分钟</p>
              </div>
            </div>

            <details class="item-text">
              <summary>看讲解</summary>
              <p>{{ item.text }}</p>
              <FigureView v-if="item.figure" :figure="item.figure" compact />
              <div class="item-acts">
                <button type="button" class="mini" @click="speak(item.text)">朗读</button>
                <button type="button" class="mini" @click="askAbout(item.topic + '是什么？请结合我的情况讲清楚。')">
                  问助手
                </button>
              </div>
            </details>
          </li>
        </ol>

        <button type="button" class="quiz-btn" @click="toggleQuiz(week)">
          {{ quizState[week.week]?.open ? '收起练习' : '做本周练习' + (quizCount(week) ? `（${quizCount(week)} 题）` : '') }}
        </button>

        <p v-if="quizState[week.week]?.loading" class="hint" role="status">正在准备题目……</p>

        <QuizCard
          v-if="quizState[week.week]?.open && quizState[week.week]?.questions.length"
          :key="week.week"
          :questions="quizState[week.week].questions"
          :title="`第 ${week.week} 周练习`"
        />
      </section>

      <div class="plan-foot">
        <button type="button" class="btn" @click="speak('你的计划共四周，现在已完成 ' + doneCount + ' 个知识点。')">
          朗读进度
        </button>
        <button type="button" class="btn danger" @click="regenerate">
          重新生成计划（清空进度）
        </button>
      </div>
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
  margin: 0 0 16px;
  padding-bottom: 8px;
  border-bottom: 2px solid var(--border);
}

.lead {
  margin: 0 0 12px;
  line-height: 1.8;
}

.hint-block {
  margin: 0 0 18px;
  padding: 10px 12px;
  background: var(--brand-weak);
  border-radius: 8px;
  font-size: 0.92rem;
}

.field {
  margin-bottom: 16px;
}

label {
  display: block;
  font-weight: 700;
  margin-bottom: 6px;
}

select {
  width: 100%;
  max-width: 420px;
}

.hint {
  margin: 6px 0 0;
  font-size: 0.88rem;
  color: var(--text-weak);
}

.summary {
  margin-bottom: 20px;
}

.sum-line {
  margin: 0 0 10px;
}

.bar-wrap {
  height: 16px;
  background: var(--bg);
  border: 2px solid var(--border);
  border-radius: 999px;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  background: var(--brand);
  transition: width 0.3s;
}

.sum-progress {
  margin: 8px 0 0;
  font-size: 0.9rem;
  color: var(--text-weak);
}

.week {
  border-top: 2px solid var(--border);
  padding-top: 18px;
  margin-top: 18px;
}

.week-title {
  margin: 0 0 6px;
  font-size: 1.05rem;
}

.week-goal {
  margin: 0 0 4px;
}

.week-meta {
  margin: 0 0 12px;
  font-size: 0.88rem;
  color: var(--text-weak);
}

.strategy {
  background: var(--brand-weak);
  border-radius: 8px;
  padding: 10px 12px;
  margin-bottom: 14px;
}

.strategy summary {
  cursor: pointer;
  font-weight: 700;
}

.strategy p {
  margin: 10px 0;
  line-height: 1.8;
}

.items {
  list-style: none;
  padding: 0;
  margin: 0 0 12px;
}

.item {
  border: 2px solid var(--border);
  border-radius: 10px;
  padding: 12px 14px;
  margin-bottom: 10px;
}

.item.done {
  border-color: var(--brand);
  background: var(--brand-weak);
}

.item-head {
  display: flex;
  gap: 12px;
  align-items: flex-start;
}

.check {
  flex: 0 0 auto;
  width: 44px;
  height: 44px;
  border-radius: 50%;
  border: 2px solid var(--border);
  background: var(--panel);
  color: var(--text);
  font-size: 1.1rem;
  line-height: 1;
}

.check[aria-pressed='true'] {
  background: var(--brand);
  border-color: var(--brand);
  color: #fff;
  font-weight: 700;
}

body.hc .check[aria-pressed='true'] {
  color: #000;
}

.item-topic {
  margin: 0;
  font-weight: 700;
}

.item-meta {
  margin: 4px 0 0;
  font-size: 0.86rem;
  color: var(--text-weak);
}

.tag {
  display: inline-block;
  margin-left: 8px;
  padding: 1px 8px;
  font-size: 0.75rem;
  font-weight: 400;
  border: 1px solid var(--brand);
  border-radius: 999px;
  color: var(--brand);
  vertical-align: middle;
}

body.hc .tag {
  color: var(--text);
  border-color: var(--border);
}

.tag.soft {
  border-color: var(--text-weak);
  color: var(--text-weak);
}

.item-text {
  margin-top: 8px;
}

.item-text summary {
  cursor: pointer;
  font-size: 0.9rem;
  color: var(--brand);
  font-weight: 700;
}

body.hc .item-text summary {
  color: var(--text);
}

.item-text p {
  margin: 10px 0;
  line-height: 1.85;
}

.item-acts {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.mini {
  background: var(--panel);
  color: var(--text);
  border: 2px solid var(--border);
  border-radius: 6px;
  padding: 6px 12px;
  font-size: 0.88rem;
}

.quiz-btn {
  background: var(--panel);
  color: var(--text);
  border: 2px dashed var(--border);
  border-radius: 8px;
  padding: 10px 16px;
  min-height: 46px;
}

.plan-foot {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  margin-top: 24px;
  padding-top: 16px;
  border-top: 2px solid var(--border);
}

.btn {
  padding: 11px 18px;
  border: 2px solid var(--border);
  border-radius: 8px;
  background: var(--panel);
  color: var(--text);
  min-height: 46px;
}

.btn.primary {
  background: var(--brand);
  border-color: var(--brand);
  color: #fff;
  font-weight: 700;
}

body.hc .btn.primary {
  color: #000;
}

.btn.danger {
  border-color: var(--danger);
  color: var(--danger);
}

.btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.error {
  padding: 10px 12px;
  border: 2px solid var(--danger);
  border-radius: 8px;
  color: var(--danger);
  font-weight: 700;
}
</style>
