<template>
  <div class="detail" v-if="book">
    <div class="nav">
      <span class="back" @click="back">‹</span>
      <span class="nav-title">图书详情</span>
      <span class="share" @click="share">···</span>
    </div>

    <div class="hero">
      <BookCover :title="book.title" :cover="book.cover" :category-id="book.category_id" :width="112" :height="156" />
      <div class="hero-info">
        <h2>{{ book.title }}</h2>
        <div class="author">{{ book.author }}</div>
        <div class="badges">
          <span class="chip">{{ book.category_name || '未分类' }}</span>
          <span class="chip gold">★ {{ book.rating.toFixed(1) }}</span>
        </div>
        <div class="stock-line">
          <span :class="{ none: book.stock === 0 }">{{ book.stock === 0 ? '暂无可借' : '可借 ' + book.stock + ' 册' }}</span>
          <span class="muted">馆藏 {{ book.total }} 册</span>
        </div>
      </div>
    </div>

    <div class="actions">
      <button class="primary" :disabled="book.stock === 0 || borrowed" @click="borrow">
        {{ borrowed ? '已借阅' : book.stock === 0 ? '暂无可借' : '立即借阅' }}
      </button>
      <button class="ghost" @click="toggleFavorite">{{ favorited ? '已收藏' : '收藏' }}</button>
      <button v-if="book.has_ebook" class="ghost ebook" @click="read">在线阅读</button>
    </div>

    <div class="info sheet">
      <div class="info-row"><span>出版社</span><b>{{ book.publisher || '未填写' }}</b></div>
      <div class="info-row"><span>出版日期</span><b>{{ book.publish_date || '—' }}</b></div>
      <div class="info-row"><span>ISBN</span><b>{{ book.isbn }}</b></div>
      <div class="info-row"><span>累计借阅</span><b>{{ book.borrow_count }} 次</b></div>
    </div>

    <div class="section-head"><div class="section-title">内容简介</div></div>
    <div class="desc">{{ book.description || '暂无简介' }}</div>

    <div v-if="similar.length" class="section-head">
      <div class="section-title">读过这本书的人也在读</div>
      <div class="section-more" @click="go('/search?category=' + book.category_id)">同类馆藏 →</div>
    </div>
    <div class="similar">
      <div v-for="item in similar" :key="item.book.id" class="sim-card" @click="go('/book/' + item.book.id)">
        <BookCover :title="item.book.title" :cover="item.book.cover" :category-id="item.book.category_id" :width="88" :height="122" />
        <div class="sim-title">{{ item.book.title }}</div>
        <div class="sim-reason">{{ item.reason }}</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import http, { clearSession, errorText, store, toast } from '../api'
import BookCover from '../components/BookCover.vue'

const route = useRoute()
const router = useRouter()
const book = ref(null)
const favorited = ref(false)
const similar = ref([])
const busy = ref(false)
const borrowed = ref(false)

function go(path) { router.push(path) }
function back() { router.back() }

async function load() {
  book.value = await http.get(`/books/${route.params.id}`)
  try {
    const state = await http.get(`/books/${route.params.id}/favorite`)
    favorited.value = state.favorited
  } catch (e) {
    favorited.value = false
  }
  similar.value = (await http.get(`/recommend/similar/${route.params.id}`, { params: { limit: 6 } })).slice(0, 6)
  if (store.user) {
    try {
      const mine = await http.get('/borrows/my', { params: { scope: 'active', page_size: 50 } })
      borrowed.value = mine.some((r) => r.book_id === Number(route.params.id))
    } catch (e) {
      borrowed.value = false
    }
  }
}

async function borrow() {
  if (!store.user) {
    toast('请先登录再借阅')
    router.push('/login')
    return
  }
  if (busy.value) return
  busy.value = true
  try {
    const res = await http.post('/borrows', { book_id: book.value.id })
    borrowed.value = true
    toast(res.status === 'pending' ? '借阅申请已提交，等待管理员确认' : '借阅成功，请在 30 天内归还')
    load()
  } catch (err) {
    toast(errorText(err))
  } finally {
    busy.value = false
  }
}

async function toggleFavorite() {
  if (!store.user) {
    toast('请先登录')
    return router.push('/login')
  }
  if (favorited.value) {
    await http.delete(`/favorites/${book.value.id}`)
    favorited.value = false
    toast('已取消收藏')
  } else {
    await http.post(`/favorites/${book.value.id}`)
    favorited.value = true
    toast('已加入收藏')
  }
}

async function read() {
  if (!store.user) {
    toast('请先登录后阅读电子书')
    return router.push('/login')
  }
  try {
    await http.get(`/books/${book.value.id}/ebook`)
    router.push(`/read/${book.value.id}`)
  } catch (err) {
    toast(errorText(err))
  }
}

function share() {
  const text = `《${book.value.title}》${book.value.author}｜馆藏 ${book.value.stock} 册可借`
  if (navigator.clipboard) {
    navigator.clipboard.writeText(text)
    toast('图书信息已复制')
  }
}

onMounted(load)
</script>

<style scoped>
.detail { padding: 14px 18px 110px; }

.nav { display: flex; align-items: center; justify-content: space-between; }
.back { font-size: 24px; color: var(--ink); width: 30px; }
.nav-title { font-size: 15px; font-weight: 600; letter-spacing: 1px; }
.share { color: var(--muted); font-size: 14px; }

.hero {
  margin-top: 18px;
  display: flex;
  gap: 18px;
  align-items: flex-start;
  padding: 20px 18px;
  border-radius: 18px;
  background: linear-gradient(160deg, #eef1e8, #f7f2e7 65%);
  border: 1px solid var(--line);
}
.hero-info h2 { font-size: 20px; margin: 2px 0 8px; line-height: 1.4; }
.author { font-size: 13px; color: #6b6456; }
.badges { display: flex; gap: 8px; margin: 12px 0; }
.chip.gold { background: #f4e8c8; color: #8a6a22; }
.stock-line { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: var(--green); }
.stock-line .none { color: #a4937a; }
.muted { color: var(--muted); font-size: 11px; }

.actions { display: flex; gap: 10px; margin-top: 18px; }
.actions button {
  flex: 1; height: 46px; border-radius: 12px; font-size: 14px; border: 1px solid transparent;
}
.primary { background: var(--green); color: #fdf8ec; box-shadow: 0 10px 22px rgba(47, 107, 85, 0.24); }
.primary:disabled { background: #cfc7b5; box-shadow: none; color: #faf6ee; }
.ghost { background: var(--card); border-color: var(--line) !important; color: #6b6456; }
.ghost.ebook { color: var(--green); border-color: rgba(47, 107, 85, 0.4) !important; }

.info { margin-top: 18px; padding: 6px 16px; }
.info-row { display: flex; justify-content: space-between; padding: 11px 0; border-bottom: 1px dashed var(--line); font-size: 12.5px; }
.info-row:last-child { border-bottom: none; }
.info-row span { color: var(--muted); }
.info-row b { font-weight: 500; }

.desc { font-size: 13px; line-height: 1.9; color: #4a453c; background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 16px; }

.similar { display: flex; gap: 14px; overflow-x: auto; padding-bottom: 6px; scrollbar-width: none; }
.similar::-webkit-scrollbar { display: none; }
.sim-card { width: 88px; flex-shrink: 0; }
.sim-title { font-size: 12px; font-weight: 600; margin-top: 8px; line-height: 1.35; height: 32px; overflow: hidden; }
.sim-reason { font-size: 10px; color: #8a7a4f; margin-top: 4px; }

@media (min-width: 960px) {
  .detail { max-width: 900px; margin: 0 auto; padding: 26px 32px 60px; }
  .nav-title { font-size: 16px; }
  .hero { margin-top: 24px; padding: 26px 24px; gap: 26px; }
  .hero-info h2 { font-size: 26px; }
  .author { font-size: 14px; }
  .actions { max-width: 520px; }
  .actions button { height: 48px; }
  .info { margin-top: 22px; padding: 10px 22px; }
  .info-row { font-size: 13px; padding: 13px 0; }
  .desc { margin-top: 12px; padding: 22px 24px; line-height: 2; }
  .similar { display: grid; grid-template-columns: repeat(5, 1fr); gap: 18px; overflow: visible; }
  .sim-card { width: auto; }
}
</style>
