<template>
  <div class="assistant">
    <div class="head">
      <div>
        <h2>智能助手</h2>
        <div class="sub">借阅规则、馆藏咨询与操作引导</div>
      </div>
      <div class="bot">AI</div>
    </div>

    <div class="quick-chips">
      <span v-for="q in quick" :key="q" @click="send(q)">{{ q }}</span>
    </div>

    <div class="chat" ref="chatRef">
      <div v-for="(msg, i) in messages" :key="i" class="msg" :class="msg.role === 'assistant' ? 'is-bot' : 'is-user'">
        <div v-if="msg.role === 'assistant'" class="bubble bot-bubble">
          <div class="bubble-text" v-html="format(msg.content)"></div>
          <div v-if="msg.mode" class="mode">{{ msg.mode === 'llm' ? '大模型回答' : '规则库回答' }}</div>
        </div>
        <div v-else class="bubble user-bubble">{{ msg.content }}</div>
      </div>
      <div v-if="thinking" class="msg is-bot">
        <div class="bubble bot-bubble thinking">正在检索借阅规则与馆藏…</div>
      </div>
    </div>

    <div class="input-bar">
      <input v-model="draft" placeholder="问我借阅期限、逾期规则、推荐依据…" @keyup.enter="send()" />
      <button :disabled="thinking" @click="send()">发送</button>
    </div>
  </div>
</template>

<script setup>
import { nextTick, onMounted, ref, watch } from 'vue'
import http, { errorText, store, toast } from '../api'

const messages = ref([
  {
    role: 'assistant',
    content: '你好，我是阅览室智能助手。可以问我借阅期限、可借数量、逾期与续借规则，也可以让我推荐馆藏图书。',
    mode: 'rule'
  }
])
const draft = ref('')
const thinking = ref(false)
const chatRef = ref(null)

const quick = ['借阅期限是多久', '我最多能借几本', '逾期会怎样', '电子书怎么读']

function format(text) {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/\n/g, '<br/>')
}

function scrollBottom() {
  nextTick(() => {
    if (chatRef.value) window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' })
  })
}

async function send(preset) {
  const content = (preset ?? draft.value).trim()
  if (!content || thinking.value) return
  if (!store.user) {
    toast('请先登录后使用智能助手')
    return
  }
  messages.value.push({ role: 'user', content })
  draft.value = ''
  thinking.value = true
  scrollBottom()
  try {
    const history = messages.value.slice(-7, -1).map((m) => ({ role: m.role, content: m.content }))
    const res = await http.post('/ai/assistant', { message: content, history })
    messages.value.push({ role: 'assistant', content: res.answer, mode: res.mode })
  } catch (err) {
    toast(errorText(err))
  } finally {
    thinking.value = false
    scrollBottom()
  }
}

const STORAGE_KEY = 'reader_assistant_history'

onMounted(() => {
  if (store.user) {
    messages.value[0].content = `${store.user.real_name || store.user.username}，你好。可以问我借阅期限、可借数量、逾期与续借规则，也可以让我推荐馆藏图书。`
  }
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]')
    if (Array.isArray(saved) && saved.length) messages.value = saved
  } catch (e) {}
  scrollBottom()
})

watch(
  messages,
  (val) => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(val.slice(-20)))
    } catch (e) {}
  },
  { deep: true }
)
</script>

<style scoped>
.assistant { padding: 20px 18px 160px; }

.head { display: flex; justify-content: space-between; align-items: center; }
h2 { font-size: 22px; margin: 0; letter-spacing: 2px; }
.sub { font-size: 11.5px; color: var(--muted); margin-top: 6px; }
.bot {
  width: 40px; height: 40px; border-radius: 12px; background: var(--green-deep); color: #f2dca9;
  display: grid; place-items: center; font-size: 13px; letter-spacing: 1px;
}

.quick-chips { display: flex; gap: 8px; overflow-x: auto; padding: 16px 0 4px; scrollbar-width: none; }
.quick-chips::-webkit-scrollbar { display: none; }
.quick-chips span {
  flex-shrink: 0; font-size: 11px; color: #7a7263; background: #efe9dc;
  padding: 7px 12px; border-radius: 999px;
}

.chat { margin-top: 10px; }

.msg { display: flex; margin-bottom: 12px; }
.msg.is-user { justify-content: flex-end; }
.bubble { max-width: 82%; padding: 12px 14px; border-radius: 14px; font-size: 13px; line-height: 1.75; }
.bot-bubble { background: var(--card); border: 1px solid var(--line); border-top-left-radius: 4px; }
.user-bubble { background: var(--green); color: #fdf8ec; border-top-right-radius: 4px; }
.mode { font-size: 10px; color: #a79f8e; margin-top: 8px; }
.thinking { color: #a79f8e; font-size: 12px; }

.input-bar {
  position: fixed;
  bottom: 64px;
  left: 50%;
  transform: translateX(-50%);
  width: 100%;
  max-width: 480px;
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 10px 18px;
  background: rgba(247, 242, 231, 0.96);
  backdrop-filter: blur(8px);
  border-top: 1px solid var(--line);
  z-index: 30;
}
input {
  flex: 1; height: 42px; border-radius: 999px; border: 1px solid var(--line);
  background: var(--card); padding: 0 16px; font-size: 13px; outline: none;
}
button {
  height: 42px; padding: 0 18px; border-radius: 999px; border: none;
  background: var(--green); color: #fdf8ec; font-size: 13px;
}
button:disabled { opacity: 0.6; }

@media (min-width: 960px) {
  .assistant {
    max-width: 780px;
    margin: 0 auto;
    padding: 34px 32px 40px;
    min-height: calc(100vh - 61px);
    display: flex;
    flex-direction: column;
  }
  h2 { font-size: 26px; }
  .quick-chips { flex-wrap: wrap; }
  .bubble { max-width: 78%; font-size: 13.5px; }
  .input-bar {
    position: static;
    transform: none;
    max-width: none;
    margin-top: auto;
    padding: 10px 12px;
    border: 1px solid var(--line);
    border-radius: 14px;
    background: var(--card);
    backdrop-filter: none;
  }
}
</style>

