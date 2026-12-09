<script setup>
import { computed, ref } from 'vue'
import { speak } from '../store'

const props = defineProps({
  questions: { type: Array, required: true },
  title: { type: String, default: '练一练' },
})
const emit = defineEmits(['finished'])

const index = ref(0)
const selected = ref(null)
const submitted = ref(false)
const score = ref(0)
const finished = ref(false)

const q = computed(() => props.questions[index.value] || null)
const total = computed(() => props.questions.length)
const isRight = computed(() => submitted.value && selected.value === q.value?.answer)

function choose(i) {
  if (submitted.value) return
  selected.value = i
}

function submit() {
  if (selected.value === null || submitted.value) return
  submitted.value = true
  if (selected.value === q.value.answer) score.value += 1
  speak(isRight.value ? '回答正确' : '回答不正确，请看解析')
}

function next() {
  if (index.value + 1 >= total.value) {
    finished.value = true
    emit('finished', { score: score.value, total: total.value })
    return
  }
  index.value += 1
  selected.value = null
  submitted.value = false
}

function restart() {
  index.value = 0
  selected.value = null
  submitted.value = false
  score.value = 0
  finished.value = false
}
</script>

<template>
  <div class="quiz">
    <h3 class="quiz-title">{{ title }}</h3>

    <div v-if="finished" class="done">
      <p role="status" class="done-text">
        练习结束，答对 {{ score }} / {{ total }} 题。
        {{ score === total ? '全部正确，这一周可以打勾了。' : '错了没关系，回到讲解再看一遍就好。' }}
      </p>
      <button type="button" class="btn" @click="restart">再做一次</button>
    </div>

    <form v-else-if="q" @submit.prevent="submitted ? next() : submit()">
      <p class="progress">第 {{ index + 1 }} 题，共 {{ total }} 题</p>

      <fieldset class="q-block">
        <legend class="q-text">{{ q.q }}</legend>
        <label v-for="(opt, i) in q.options" :key="i" class="opt" :class="{
          picked: selected === i,
          right: submitted && i === q.answer,
          wrong: submitted && selected === i && i !== q.answer,
        }">
          <input
            type="radio"
            :name="'opt-' + q.id"
            :value="i"
            :checked="selected === i"
            :disabled="submitted"
            @change="choose(i)"
          />
          <span>{{ opt }}</span>
        </label>
      </fieldset>

      <p v-if="submitted" class="feedback" :class="isRight ? 'ok' : 'no'" role="alert">
        {{ isRight ? '答对了。' : '答错了，正确答案是：' + q.options[q.answer] }} {{ q.explain }}
      </p>

      <div class="acts">
        <button type="submit" class="btn primary" :disabled="selected === null">
          {{ submitted ? (index + 1 >= total ? '看结果' : '下一题') : '提交答案' }}
        </button>
        <button type="button" class="btn" @click="speak(q.q + '。选项：' + q.options.join('，'))">
          朗读题目
        </button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.quiz {
  border: 2px solid var(--border);
  border-radius: 10px;
  padding: 16px;
  margin-top: 12px;
  background: var(--bg);
}

.quiz-title {
  margin: 0 0 10px;
  font-size: 1rem;
}

.progress {
  margin: 0 0 10px;
  color: var(--text-weak);
  font-size: 0.88rem;
}

.q-block {
  border: none;
  margin: 0;
  padding: 0;
}

.q-text {
  font-weight: 700;
  margin-bottom: 10px;
  padding: 0;
  font-size: 1.02rem;
}

.opt {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 11px 13px;
  border: 2px solid var(--border);
  border-radius: 8px;
  margin-bottom: 8px;
  background: var(--panel);
  cursor: pointer;
  min-height: 48px;
}

.opt input {
  margin-top: 6px;
  width: 20px;
  height: 20px;
  flex: 0 0 auto;
}

.opt.picked {
  border-color: var(--brand);
}

.opt.right {
  border-color: #1b7f3a;
  background: #e8f7ee;
}

.opt.wrong {
  border-color: var(--danger);
  background: #fdecea;
}

body.hc .opt.right,
body.hc .opt.wrong {
  background: #0a0a0a;
}

.feedback {
  margin: 12px 0 0;
  padding: 12px;
  border-radius: 8px;
  line-height: 1.7;
}

.feedback.ok {
  border: 2px solid #1b7f3a;
}

.feedback.no {
  border: 2px solid var(--danger);
}

.acts {
  display: flex;
  gap: 10px;
  margin-top: 14px;
  flex-wrap: wrap;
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

.btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.done-text {
  margin: 0 0 12px;
  font-weight: 700;
}
</style>
