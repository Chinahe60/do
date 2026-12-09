<template>
  <div class="reader">
    <div class="rhead">
      <span class="back" @click="exit">‹</span>
      <div class="rhead-main">
        <div class="rtitle">{{ title }}</div>
        <div class="rsub">第 {{ idx + 1 }} / {{ pages.length || 0 }} 页</div>
      </div>
      <div class="font">
        <span @click="changeFont(-1)">A-</span>
        <span @click="changeFont(1)">A+</span>
      </div>
    </div>

    <div class="progress"><div class="progress-inner" :style="{ width: percent + '%' }"></div></div>

    <div class="paper" @touchstart="onTouchStart" @touchend="onTouchEnd">
      <div v-if="loading" class="loading">正在载入电子书…</div>
      <div v-else class="page" :style="{ fontSize: fontSize + 'px' }">
        <p v-for="(para, i) in paragraphs" :key="i">{{ para }}</p>
      </div>
    </div>

    <div class="pager">
      <button :disabled="idx === 0" @click="turn(-1)">上一页</button>
      <div class="dots">
        <span v-for="n in pages.length" :key="n" :class="{ on: n - 1 === idx }"></span>
      </div>
      <button :disabled="idx >= pages.length - 1" @click="turn(1)">下一页</button>
    </div>

    <div class="tip">阅读进度自动保存 · 电子书仅供在线阅读</div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import http, { errorText, toast } from '../api'

const route = useRoute()
const router = useRouter()
const pages = ref([])
const title = ref('电子书')
const idx = ref(0)
const fontSize = ref(17)
const loading = ref(true)
const pendingSeconds = ref(0)
let timer = null
let saveTimer = null
let touchX = 0

const paragraphs = computed(() => {
  const text = pages.value[idx.value] || ''
  return text.split(/\n+/).filter((p) => p.trim())
})
const percent = computed(() => (pages.value.length ? Math.round(((idx.value + 1) / pages.value.length) * 100) : 0))

async function load() {
  loading.value = true
  try {
    const data = await http.get(`/books/${route.params.id}/ebook`)
    pages.value = data.pages
    title.value = data.title
    const progress = await http.get(`/reading/${route.params.id}`)
    idx.value = Math.min(Math.max(progress.last_page || 0, 0), Math.max(pages.value.length - 1, 0))
  } catch (err) {
    toast(errorText(err))
    router.replace(`/book/${route.params.id}`)
  } finally {
    loading.value = false
  }
}

async function save() {
  if (!pages.value.length) return
  const seconds = pendingSeconds.value
  pendingSeconds.value = 0
  try {
    await http.put(`/reading/${route.params.id}`, {
      last_page: idx.value,
      total_pages: pages.value.length,
      seconds
    })
  } catch (e) {
    pendingSeconds.value += seconds
  }
}

function scheduleSave() {
  clearTimeout(saveTimer)
  saveTimer = setTimeout(save, 1200)
}

function turn(step) {
  const next = idx.value + step
  if (next < 0 || next >= pages.value.length) return
  idx.value = next
  scheduleSave()
}

function onTouchStart(e) { touchX = e.changedTouches[0].clientX }
function onTouchEnd(e) {
  const dx = e.changedTouches[0].clientX - touchX
  if (Math.abs(dx) > 60) turn(dx < 0 ? 1 : -1)
}

function changeFont(step) {
  fontSize.value = Math.min(22, Math.max(14, fontSize.value + step))
}

function exit() {
  save().finally(() => router.push(`/book/${route.params.id}`))
}

onMounted(() => {
  load()
  timer = setInterval(() => {
    pendingSeconds.value += 10
    if (pendingSeconds.value >= 60) save()
  }, 10000)
  document.addEventListener('visibilitychange', onHide)
})

function onHide() {
  if (document.visibilityState === 'hidden') save()
}

onBeforeUnmount(() => {
  clearInterval(timer)
  clearTimeout(saveTimer)
  document.removeEventListener('visibilitychange', onHide)
  save()
})
</script>

<style scoped>
.reader { min-height: 100vh; background: #f4efe2; display: flex; flex-direction: column; }

.rhead {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 18px 10px;
}
.back { font-size: 24px; color: var(--ink); }
.rhead-main { flex: 1; min-width: 0; }
.rtitle { font-size: 13.5px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.rsub { font-size: 11px; color: var(--muted); margin-top: 3px; }
.font { display: flex; gap: 10px; font-size: 12px; color: var(--muted); }

.progress { height: 2px; background: #e3dccb; margin: 0 18px; }
.progress-inner { height: 100%; background: var(--green); transition: width 0.3s; }

.paper {
  flex: 1;
  margin: 16px 18px 0;
  padding: 26px 22px 60px;
  background: #fffdf7;
  border-radius: 6px 6px 14px 14px;
  box-shadow: 0 10px 30px rgba(60, 50, 30, 0.08), inset 0 0 0 1px #efe8d6;
  overflow-y: auto;
  position: relative;
}

.page { color: #3a342b; }
.page p {
  margin: 0 0 16px;
  line-height: 2.05;
  text-indent: 2em;
  letter-spacing: 0.4px;
}
.page p:first-child { text-indent: 0; font-weight: 600; font-size: 1.1em; margin-bottom: 22px; }
.page p:nth-child(2) { text-indent: 0; color: #7b7262; font-size: 0.86em; margin-bottom: 24px; }

.loading { text-align: center; color: var(--muted); font-size: 13px; padding: 60px 0; }

.pager {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 16px 18px 8px;
}
.pager button {
  border: 1px solid var(--line);
  background: var(--card);
  color: #5f5849;
  padding: 9px 16px;
  border-radius: 10px;
  font-size: 12.5px;
}
.pager button:disabled { color: #c4bcaa; }
.dots { display: flex; gap: 5px; flex: 1; justify-content: center; flex-wrap: wrap; }
.dots span { width: 5px; height: 5px; border-radius: 50%; background: #d8d0bd; }
.dots span.on { background: var(--green); }

.tip { text-align: center; font-size: 10px; color: #aaa290; padding: 0 0 22px; }

@media (min-width: 960px) {
  .reader { min-height: 100vh; }
  .rhead { max-width: 820px; margin: 0 auto; width: 100%; padding: 22px 0 12px; }
  .progress { max-width: 820px; margin: 0 auto; width: 100%; }
  .paper { max-width: 780px; margin: 20px auto 0; padding: 40px 56px 70px; }
  .page p { font-size: 15px; line-height: 2.15; }
  .pager { max-width: 820px; margin: 0 auto; width: 100%; padding: 18px 0 8px; }
  .tip { padding-bottom: 26px; }
}
</style>
