<template>
  <div class="search-page">
    <div class="head">
      <h2>找一本书</h2>
      <div class="mode">
        <span :class="{ on: mode === 'keyword' }" @click="switchMode('keyword')">关键词</span>
        <span :class="{ on: mode === 'ai' }" @click="switchMode('ai')">AI 语义</span>
      </div>
    </div>

    <div class="bar">
      <span class="lens">⌕</span>
      <input
        v-model="keyword"
        :placeholder="mode === 'ai' ? '用一句话描述你想读的书' : '书名 / 作者 / ISBN'"
        @keyup.enter="run"
      />
      <button class="go" @click="run">搜索</button>
    </div>

    <div class="chips">
      <span class="chip" :class="{ active: !categoryId }" @click="pickCategory(null)">全部</span>
      <span v-for="c in categories" :key="c.id" class="chip" :class="{ active: categoryId === c.id }" @click="pickCategory(c.id)">
        {{ c.name }}
      </span>
    </div>

    <div v-if="mode === 'keyword'" class="sort-row">
      <span v-for="s in sorts" :key="s.value" :class="{ on: sort === s.value }" @click="pickSort(s.value)">{{ s.label }}</span>
    </div>

    <div v-if="mode === 'ai' && intentText" class="intent">
      <div class="intent-tag">AI 理解</div>
      <div class="intent-text">{{ intentText }}</div>
    </div>

    <div v-if="notice" class="notice">{{ notice }}</div>

    <div v-if="mode === 'ai' && !searched" class="ai-guide">
      <div class="guide-title">用一句话找书</div>
      <div class="guide-sub">AI 会解析你的意图，再从馆藏中按语义匹配</div>
      <div class="examples">
        <span v-for="ex in examples" :key="ex" @click="useExample(ex)">{{ ex }}</span>
      </div>
    </div>

    <div v-if="loading" class="loading">正在检索馆藏…</div>

    <div v-else class="results">
      <div v-if="searched && !items.length" class="empty">
        <div class="empty-icon">◍</div>
        <div>没有找到匹配的图书</div>
        <div class="empty-hint">换个说法，或试试 AI 语义检索</div>
      </div>

      <div v-for="item in items" :key="item.book.id" class="result sheet" @click="go('/book/' + item.book.id)">
        <BookCover :title="item.book.title" :cover="item.book.cover" :category-id="item.book.category_id" :width="66" :height="92" />
        <div class="result-main">
          <div class="result-title">{{ item.book.title }}</div>
          <div class="result-meta">{{ item.book.author }}　·　{{ item.book.category_name }}</div>
          <div v-if="mode === 'ai'" class="result-reason">{{ item.reason }}</div>
          <div v-else class="result-meta2">{{ item.book.publisher }}　·　借阅 {{ item.book.borrow_count }} 次</div>
        </div>
        <div class="state">
          <span class="stock" :class="{ none: item.book.stock === 0 }">
            {{ item.book.stock === 0 ? '暂无可借' : '可借 ' + item.book.stock }}
          </span>
          <span class="arrow">›</span>
        </div>
      </div>
    </div>

    <div v-if="mode === 'keyword' && total > items.length" class="more">已展示前 {{ items.length }} 条，共 {{ total }} 种馆藏</div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import http, { errorText, toast } from '../api'
import BookCover from '../components/BookCover.vue'

const route = useRoute()
const router = useRouter()

const keyword = ref('')
const mode = ref('keyword')
const categories = ref([])
const categoryId = ref(null)
const sort = ref('relevance')
const items = ref([])
const total = ref(0)
const loading = ref(false)
const intent = ref(null)
const fallback = ref(false)
const searched = ref(false)

const examples = ['适合大一读的编程入门书', '想提升沟通能力的心理书', '中国历史通史类', '考研数学怎么准备']

const sorts = [
  { value: 'relevance', label: '相关度' },
  { value: 'hot', label: '借阅最多' },
  { value: 'publish', label: '最新出版' },
  { value: 'stock', label: '可借最多' }
]

const intentText = computed(() => {
  if (!intent.value) return ''
  const kw = (intent.value.keywords || []).join('、')
  const cat = intent.value.category
  return `${intent.value.intent || '检索意图'}${kw ? '　关键词：' + kw : ''}${cat ? '　分类：' + cat : ''}`
})
const notice = computed(() =>
  mode.value === 'ai' && fallback.value ? '大模型暂不可用，已自动降级为本地语义 + 关键词匹配' : ''
)

async function loadCategories() {
  categories.value = await http.get('/categories')
}

async function run(quiet = false) {
  if (mode.value === 'ai' && !keyword.value.trim()) {
    if (!quiet) toast('请先描述你想读的书')
    return
  }
  loading.value = true
  intent.value = null
  fallback.value = false
  try {
    if (mode.value === 'ai') {
      const res = await http.post('/ai/search', { query: keyword.value.trim(), limit: 10 })
      items.value = res.items
      intent.value = res.intent
      fallback.value = res.fallback
      total.value = res.items.length
    } else {
      const res = await http.get('/books', {
        params: { q: keyword.value.trim(), category_id: categoryId.value, sort: sort.value, page_size: 30 }
      })
      items.value = res.items.map((book) => ({ book, reason: '' }))
      total.value = res.total
    }
    searched.value = true
  } catch (err) {
    toast(errorText(err))
  } finally {
    loading.value = false
  }
}

function useExample(text) {
  keyword.value = text
  run()
}

function switchMode(next) {
  mode.value = next
  searched.value = false
  items.value = []
  if (next === 'keyword' || keyword.value.trim()) run(true)
}

function pickCategory(id) {
  categoryId.value = id
  run()
}

function pickSort(value) {
  sort.value = value
  if (mode.value === 'keyword') run()
}

function go(path) { router.push(path) }

onMounted(async () => {
  await loadCategories()
  keyword.value = route.query.q || ''
  if (route.query.mode === 'ai') mode.value = 'ai'
  if (route.query.category) categoryId.value = Number(route.query.category)
  if (route.query.sort) sort.value = route.query.sort
  run(true)
})
</script>

<style scoped>
.search-page { padding: 22px 18px 96px; }

.head { display: flex; justify-content: space-between; align-items: center; }
h2 { font-size: 22px; margin: 0; letter-spacing: 2px; }

.mode { display: flex; background: #efe9dc; border-radius: 999px; padding: 3px; }
.mode span {
  font-size: 12px; padding: 6px 12px; border-radius: 999px; color: #8d8677;
}
.mode span.on { background: var(--green); color: #fdf8ec; }

.bar {
  margin-top: 16px;
  display: flex; align-items: center; gap: 8px;
  background: var(--card); border: 1px solid var(--line);
  border-radius: 999px; padding: 6px 6px 6px 14px;
  box-shadow: 0 8px 20px rgba(38, 34, 28, 0.05);
}
.lens { color: var(--green); font-size: 17px; }
input { flex: 1; border: none; outline: none; background: transparent; font-size: 13px; color: var(--ink); padding: 8px 0; }
input::placeholder { color: #b2aa98; }
.go {
  border: none; background: var(--green); color: #fdf8ec; font-size: 13px;
  padding: 9px 16px; border-radius: 999px;
}

.chips { display: flex; gap: 8px; overflow-x: auto; margin-top: 14px; padding-bottom: 4px; scrollbar-width: none; }
.chips::-webkit-scrollbar { display: none; }
.chip { flex-shrink: 0; background: #efe9dc; color: #7a7263; }
.chip.active { background: var(--green); color: #fdf8ec; }

.sort-row { display: flex; gap: 16px; margin-top: 14px; font-size: 12px; color: #8d8677; }
.sort-row span.on { color: var(--green); font-weight: 600; }

.intent {
  margin-top: 14px; background: #eef3ec; border: 1px solid #d7e3d8;
  border-radius: 12px; padding: 12px 14px;
}
.intent-tag { font-size: 10px; color: var(--green); letter-spacing: 1px; }
.intent-text { font-size: 12px; color: #4d6b5a; margin-top: 5px; line-height: 1.6; }

.notice { margin-top: 10px; font-size: 11px; color: #9a7a33; background: #f6efdc; padding: 8px 12px; border-radius: 8px; }

.ai-guide { margin-top: 20px; padding: 20px 18px; border-radius: 16px; background: linear-gradient(150deg, #26392f, #355442); color: #f7f1e2; }
.guide-title { font-size: 16px; font-weight: 700; letter-spacing: 1px; }
.guide-sub { font-size: 11.5px; color: rgba(247, 241, 226, 0.65); margin-top: 6px; line-height: 1.7; }
.examples { display: flex; flex-direction: column; gap: 9px; margin-top: 16px; }
.examples span {
  font-size: 12px; color: #f2dca9; border: 1px dashed rgba(242, 220, 169, 0.35);
  padding: 9px 12px; border-radius: 10px;
}

.loading { text-align: center; color: var(--muted); font-size: 13px; padding: 48px 0; }

.results { display: flex; flex-direction: column; gap: 12px; margin-top: 16px; }

.result { display: flex; gap: 12px; padding: 12px; align-items: center; }
.result-main { flex: 1; min-width: 0; }
.result-title { font-size: 14px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.result-meta { font-size: 11px; color: var(--muted); margin-top: 4px; }
.result-meta2 { font-size: 11px; color: #a79f8e; margin-top: 6px; }
.result-reason {
  display: inline-block;
  font-size: 11px; color: #7a6530; background: #f6eed9; border-radius: 6px;
  padding: 4px 8px; margin-top: 7px; line-height: 1.45;
}
.state { display: flex; flex-direction: column; align-items: flex-end; gap: 6px; }
.stock { font-size: 10px; color: var(--green); background: #e8f1ec; padding: 3px 8px; border-radius: 999px; white-space: nowrap; }
.stock.none { color: #a4937a; background: #f0ece1; }
.arrow { color: #b2aa98; font-size: 16px; }

.empty { text-align: center; padding: 60px 0; color: var(--muted); font-size: 13px; }
.empty-icon { font-size: 30px; color: #cdc4b0; margin-bottom: 10px; }
.empty-hint { font-size: 11px; color: #b2aa98; margin-top: 6px; }

.more { text-align: center; font-size: 11px; color: #b2aa98; margin-top: 18px; }

@media (min-width: 960px) {
  .search-page { max-width: 1120px; margin: 0 auto; padding: 28px 32px 56px; }
  h2 { font-size: 26px; }
  .bar { max-width: 720px; }
  .chips { flex-wrap: wrap; }
  .results { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 20px; }
  .result { padding: 14px; }
  .ai-guide { max-width: 760px; }
}
</style>
