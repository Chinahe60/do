<template>
  <div class="home">
    <div class="topbar">
      <div>
        <div class="date">{{ today }}</div>
        <h1>校园阅览室</h1>
      </div>
      <div class="avatar" @click="go('/mine')">{{ initial }}</div>
    </div>

    <div class="search-pill" @click="go('/search')">
      <span class="lens">⌕</span>
      <span class="placeholder">试试「适合大一读的编程入门书」</span>
    <span class="ai-dot">AI</span>
    </div>

    <div class="quick">
      <div class="quick-card dark" @click="go('/search?mode=ai')">
        <div class="q-title">AI 语义检索</div>
        <div class="q-sub">用一句话描述你想读的书</div>
        <div class="q-arrow">→</div>
      </div>
      <div class="quick-col">
        <div class="quick-card" @click="go('/assistant')">
          <div class="q-title">智能助手</div>
          <div class="q-sub">借阅规则一问就答</div>
        </div>
        <div class="quick-card" @click="go('/mine')">
          <div class="q-title">在借 {{ summary.active }} 本</div>
          <div class="q-sub">{{ summary.overdue ? summary.overdue + ' 本已逾期' : '暂无逾期' }}</div>
        </div>
      </div>
    </div>

    <div class="section-head">
      <div class="section-title">为你推荐</div>
      <div class="section-more">{{ store.user ? '基于借阅与阅读行为' : '登录后更懂你' }}</div>
    </div>

    <div class="rec-scroll">
      <div v-for="item in recommends" :key="item.book.id" class="rec-card" @click="go('/book/' + item.book.id)">
        <BookCover :title="item.book.title" :cover="resolve(item.book.cover)" :category-id="item.book.category_id" :width="104" :height="146" />
        <div class="rec-title">{{ item.book.title }}</div>
        <div class="rec-author">{{ item.book.author }}</div>
        <div class="rec-reason">{{ item.reason }}</div>
      </div>
      <div v-if="!recommends.length" class="skeleton-card"></div>
    </div>

    <div class="section-head">
      <div class="section-title">馆藏分类</div>
      <div class="section-more" @click="go('/search')">全部馆藏 →</div>
    </div>

    <div class="cat-grid">
      <div v-for="cat in categories.slice(0, 6)" :key="cat.id" class="cat-card" @click="go('/search?category=' + cat.id)">
        <div class="cat-glyph" :style="{ background: catColor(cat.id) }">{{ cat.name.slice(0, 1) }}</div>
        <div class="cat-main">
          <div class="cat-name">{{ cat.name }}</div>
          <div class="cat-count">{{ cat.book_count }} 种</div>
        </div>
      </div>
    </div>

    <div class="section-head">
      <div class="section-title">热门借阅</div>
      <div class="section-more" @click="go('/search?sort=hot')">借阅榜 →</div>
    </div>

    <div class="hot-list sheet">
      <div v-for="(book, i) in hotBooks" :key="book.id" class="hot-row" @click="go('/book/' + book.id)">
        <span class="rank" :class="{ top: i < 3 }">{{ i + 1 }}</span>
        <div class="hot-main">
          <div class="hot-title">{{ book.title }}</div>
          <div class="hot-meta">{{ book.author }}　·　{{ book.category_name }}</div>
        </div>
        <span class="hot-count">{{ book.borrow_count }} 次</span>
      </div>
    </div>

    <div class="footer-note">纸质借阅 · 电子阅读 · 协同过滤推荐 · AI 语义检索</div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import http, { store } from '../api'
import BookCover from '../components/BookCover.vue'

const router = useRouter()
const recommends = ref([])
const categories = ref([])
const hotBooks = ref([])
const summary = reactive({ active: 0, overdue: 0, favorites: 0, read_minutes: 0 })

const today = new Date().toLocaleDateString('zh-CN', { month: 'long', day: 'numeric', weekday: 'short' })
const initial = computed(() => (store.user?.real_name || store.user?.username || '读').slice(0, 1))
const colors = ['#2f6b55', '#3f5d74', '#7a5230', '#59436f', '#7d4a44', '#5b5f38', '#42566b', '#7c5a2d']

function catColor(id) { return colors[id % colors.length] }
function resolve(cover) { return cover && cover.startsWith('/') ? cover : cover }
function go(path) { router.push(path) }

async function load() {
  const [recs, cats, hot] = await Promise.all([
    http.get('/recommend/home', { params: { limit: 8 } }),
    http.get('/categories'),
    http.get('/books', { params: { sort: 'hot', page_size: 6 } })
  ])
  recommends.value = recs
  categories.value = cats
  hotBooks.value = hot.items
  if (store.user) {
    const s = await http.get('/auth/summary')
    Object.assign(summary, s)
  }
}

onMounted(load)
</script>

<style scoped>
.home { padding: 18px 18px 96px; }

.topbar { display: flex; justify-content: space-between; align-items: flex-start; }
.date { font-size: 12px; color: var(--muted); letter-spacing: 1px; }
h1 { font-size: 26px; margin: 6px 0 0; letter-spacing: 3px; font-weight: 700; }

.avatar {
  width: 42px; height: 42px; border-radius: 50%;
  background: var(--green); color: #fdf8ec; display: grid; place-items: center;
  font-size: 16px; box-shadow: 0 6px 14px rgba(47, 107, 85, 0.28);
}

.search-pill {
  margin-top: 18px;
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 999px;
  height: 46px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 14px;
  box-shadow: 0 8px 20px rgba(38, 34, 28, 0.06);
}
.lens { font-size: 17px; color: var(--green); }
.placeholder { flex: 1; font-size: 13px; color: #a79f8e; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
.ai-dot {
  font-size: 10px; color: var(--gold); border: 1px solid rgba(201, 162, 39, 0.5);
  padding: 2px 6px; border-radius: 6px; letter-spacing: 1px;
}

.quick { display: flex; gap: 12px; margin-top: 16px; }
.quick-card {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 14px 16px;
  position: relative;
}
.quick-card.dark {
  flex: 1.1;
  background: linear-gradient(145deg, #24392f, #33584553);
  background-color: var(--green-deep);
  color: #f7f1e2;
  border: none;
}
.quick-card.dark .q-sub { color: rgba(247, 241, 226, 0.62); }
.quick-col { flex: 1; display: flex; flex-direction: column; gap: 10px; }
.quick-col .quick-card { padding: 11px 14px; }
.q-title { font-size: 14px; font-weight: 600; }
.q-sub { font-size: 11px; color: var(--muted); margin-top: 5px; }
.q-arrow { position: absolute; right: 16px; bottom: 14px; font-size: 16px; opacity: 0.7; }

.rec-scroll {
  display: flex;
  gap: 14px;
  overflow-x: auto;
  padding: 4px 2px 10px;
  scrollbar-width: none;
}
.rec-scroll::-webkit-scrollbar { display: none; }

.rec-card { width: 104px; flex-shrink: 0; }
.rec-title {
  font-size: 12.5px; font-weight: 600; margin-top: 8px; line-height: 1.35;
  height: 34px; overflow: hidden;
}
.rec-author { font-size: 11px; color: var(--muted); margin-top: 3px; }
.rec-reason {
  font-size: 10px; color: #8a7a4f; background: #f4ecd8; border-radius: 6px;
  padding: 4px 6px; margin-top: 6px; line-height: 1.4; max-height: 46px; overflow: hidden;
}
.skeleton-card { width: 104px; height: 200px; border-radius: 10px; background: #efe9db; }

.cat-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.cat-card {
  background: var(--card); border: 1px solid var(--line); border-radius: 14px;
  padding: 12px; display: flex; align-items: center; gap: 10px;
}
.cat-glyph {
  width: 34px; height: 34px; border-radius: 10px; color: #fdf8ec;
  display: grid; place-items: center; font-size: 14px;
}
.cat-name { font-size: 13.5px; font-weight: 600; }
.cat-count { font-size: 11px; color: var(--muted); margin-top: 3px; }

.hot-list { padding: 6px 16px; }
.hot-row { display: flex; align-items: center; gap: 12px; padding: 12px 0; border-bottom: 1px dashed var(--line); }
.hot-row:last-child { border-bottom: none; }
.rank {
  width: 22px; height: 22px; border-radius: 6px; display: grid; place-items: center;
  font-size: 12px; color: #a79f8e; background: #f2ecdf;
}
.rank.top { background: #f4e4bc; color: #96712a; font-weight: 700; }
.hot-main { flex: 1; min-width: 0; }
.hot-title { font-size: 13.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hot-meta { font-size: 11px; color: var(--muted); margin-top: 3px; }
.hot-count { font-size: 11px; color: var(--muted); }

.footer-note { text-align: center; font-size: 11px; color: #b2aa98; margin-top: 30px; letter-spacing: 1px; }

@media (min-width: 960px) {
  .home { max-width: 1120px; margin: 0 auto; padding: 30px 32px 56px; }
  h1 { font-size: 30px; }
  .quick { gap: 16px; margin-top: 22px; }
  .quick-card.dark { padding: 18px 22px; }
  .rec-scroll {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 18px;
    overflow: visible;
    padding: 6px 2px 14px;
  }
  .rec-card { width: auto; display: flex; flex-direction: column; align-items: center; text-align: center; }
  .rec-reason { align-self: stretch; }
  .rec-title { font-size: 13.5px; height: auto; }
  .skeleton-card { width: 150px; }
  .cat-grid { grid-template-columns: repeat(6, 1fr); gap: 14px; }
  .cat-card { padding: 14px; }
  .hot-list { padding: 8px 22px; }
}
</style>
