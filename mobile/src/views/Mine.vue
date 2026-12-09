<template>
  <div class="mine">
    <div class="profile">
      <div class="avatar">{{ initial }}</div>
      <div class="who">
        <div class="name">{{ store.user ? (store.user.real_name || store.user.username) : '未登录' }}</div>
        <div class="sub">{{ store.user ? '读者证号 R' + String(store.user.id).padStart(6, '0') : '登录后可借阅、收藏与阅读电子书' }}</div>
      </div>
      <div v-if="store.user" class="edit" @click="openEdit">编辑资料</div>
      <div v-else class="edit" @click="go('/login')">去登录</div>
    </div>

    <div class="stats sheet">
      <div class="stat"><b>{{ summary.active }}</b><span>在借</span></div>
      <div class="stat"><b>{{ summary.favorites }}</b><span>收藏</span></div>
      <div class="stat"><b>{{ summary.overdue }}</b><span>逾期</span></div>
      <div class="stat"><b>{{ summary.read_minutes }}</b><span>阅读分钟</span></div>
    </div>

    <div class="tabs">
      <span v-for="t in tabs" :key="t.key" :class="{ on: tab === t.key }" @click="tab = t.key">{{ t.label }}</span>
    </div>

    <div v-if="tab !== 'fav'" class="list">
      <div v-for="item in borrowList" :key="item.id" class="borrow sheet">
        <div class="b-head">
          <div class="b-title" @click="go('/book/' + item.book_id)">{{ item.book_title }}</div>
          <span class="status" :class="item.status">{{ statusText(item.status) }}</span>
        </div>
        <div class="b-meta">{{ item.book_author }}　·　{{ item.category_name }}</div>
        <div class="b-dates">
          <span>借出 {{ item.borrow_date?.slice(0, 10) }}</span>
          <span v-if="item.return_date">归还 {{ item.return_date.slice(0, 10) }}</span>
          <span v-else :class="{ danger: item.status === 'overdue' }">应还 {{ item.due_date?.slice(0, 10) }}</span>
        </div>
        <div class="b-foot">
          <span v-if="item.status === 'overdue'" class="danger-text">已逾期 {{ item.overdue_days }} 天</span>
          <span v-else-if="item.remaining_days" class="muted">剩余 {{ item.remaining_days }} 天</span>
          <span v-else class="muted">{{ item.borrow_date?.slice(0, 10) }}</span>
          <button
            v-if="['borrowed', 'overdue'].includes(item.status)"
            class="return"
            @click="returnBook(item)"
          >归还</button>
        </div>
      </div>
      <div v-if="!borrowList.length && !loading" class="empty">暂无记录，去首页挑一本喜欢的书吧</div>
    </div>

    <div v-else class="fav-grid">
      <div v-for="item in favorites" :key="item.id" class="fav" @click="go('/book/' + item.id)">
        <BookCover :title="item.title" :cover="item.cover" :category-id="item.category_id" :width="100" :height="140" />
        <div class="fav-title">{{ item.title }}</div>
        <span class="unfav" @click.stop="unfavorite(item)">取消收藏</span>
      </div>
      <div v-if="!favorites.length" class="empty">还没有收藏，收藏后方便下次快速找到</div>
    </div>

    <div v-if="editVisible" class="mask" @click.self="editVisible = false">
      <div class="modal">
        <div class="modal-title">编辑资料</div>
        <label>姓名<input v-model="form.real_name" placeholder="真实姓名" /></label>
        <label>邮箱<input v-model="form.email" placeholder="邮箱" /></label>
        <label>手机号<input v-model="form.phone" placeholder="手机号" /></label>
        <div class="modal-actions">
          <button class="ghost" @click="editVisible = false">取消</button>
          <button class="primary" @click="saveProfile">保存</button>
        </div>
      </div>
    </div>

    <div v-if="store.user" class="logout" @click="logoutUser">退出登录</div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import http, { clearSession, errorText, store, toast } from '../api'
import BookCover from '../components/BookCover.vue'

const router = useRouter()
const tab = ref('active')
const summary = reactive({ active: 0, overdue: 0, favorites: 0, read_minutes: 0 })
const borrows = ref([])
const favorites = ref([])
const loading = ref(false)
const editVisible = ref(false)
const form = reactive({ real_name: '', email: '', phone: '' })

const tabs = [
  { key: 'active', label: '在借' },
  { key: 'history', label: '历史' },
  { key: 'fav', label: '收藏' }
]

const initial = computed(() => (store.user?.real_name || store.user?.username || '读').slice(0, 1))
const borrowList = computed(() => borrows.value)

const STATUS = { pending: '待确认', borrowed: '在借', returning: '待归还', returned: '已归还', overdue: '逾期', rejected: '已驳回' }
function statusText(s) { return STATUS[s] || s }

function go(path) { router.push(path) }

async function loadSummary() {
  if (!store.user) return
  Object.assign(summary, await http.get('/auth/summary'))
}

async function loadBorrows() {
  if (!store.user || tab.value === 'fav') return
  loading.value = true
  try {
    borrows.value = await http.get('/borrows/my', { params: { scope: tab.value === 'active' ? 'active' : 'history', page_size: 30 } })
  } finally {
    loading.value = false
  }
}

async function loadFavorites() {
  if (!store.user) return
  favorites.value = await http.get('/favorites')
}

async function returnBook(item) {
  try {
    await http.post(`/borrows/${item.id}/return`)
    toast('归还成功，库存已回补')
    loadSummary()
    loadBorrows()
  } catch (err) {
    toast(errorText(err))
  }
}

async function unfavorite(item) {
  await http.delete(`/favorites/${item.id}`)
  favorites.value = favorites.value.filter((b) => b.id !== item.id)
  toast('已取消收藏')
  loadSummary()
}

function openEdit() {
  if (!store.user) return go('/login')
  Object.assign(form, { real_name: store.user.real_name, email: store.user.email, phone: store.user.phone })
  editVisible.value = true
}

async function saveProfile() {
  try {
    const user = await http.put('/auth/me', form)
    store.user = user
    localStorage.setItem('reader_user', JSON.stringify(user))
    editVisible.value = false
    toast('资料已更新')
  } catch (err) {
    toast(errorText(err))
  }
}

function logoutUser() {
  clearSession()
  toast('已退出登录')
  router.push('/')
}

watch(tab, () => {
  if (tab.value === 'fav') loadFavorites()
  else loadBorrows()
})

onMounted(() => {
  loadSummary()
  loadBorrows()
})
</script>

<style scoped>
.mine { padding: 20px 18px 96px; }

.profile { display: flex; align-items: center; gap: 14px; }
.avatar {
  width: 52px; height: 52px; border-radius: 50%;
  background: linear-gradient(150deg, #2f6b55, #6d9583);
  color: #fdf8ec; display: grid; place-items: center; font-size: 20px;
}
.who { flex: 1; }
.name { font-size: 18px; font-weight: 700; }
.sub { font-size: 11.5px; color: var(--muted); margin-top: 5px; }
.edit { font-size: 11px; color: var(--green); border: 1px solid rgba(47, 107, 85, 0.3); padding: 6px 10px; border-radius: 999px; }

.stats { display: flex; margin-top: 18px; padding: 16px 8px; }
.stat { flex: 1; text-align: center; border-right: 1px solid var(--line); }
.stat:last-child { border-right: none; }
.stat b { display: block; font-size: 20px; }
.stat span { font-size: 11px; color: var(--muted); }

.tabs { display: flex; gap: 20px; margin: 22px 0 12px; font-size: 14px; color: #8d8677; }
.tabs span.on { color: var(--ink); font-weight: 700; }
.tabs span.on::after { content: ''; display: block; width: 18px; height: 2px; background: var(--gold); margin-top: 4px; }

.list { display: flex; flex-direction: column; gap: 12px; }
.borrow { padding: 14px 16px; }
.b-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; }
.b-title { font-size: 14px; font-weight: 600; flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.status { font-size: 10px; padding: 3px 8px; border-radius: 999px; white-space: nowrap; }
.status.pending { color: #96712a; background: #f6edd8; }
.status.borrowed { color: var(--green); background: #e8f1ec; }
.status.returning { color: #4a6b7a; background: #e6eff3; }
.status.overdue { color: #b94b35; background: #f8e6e1; }
.status.returned, .status.rejected { color: #8d8677; background: #f0ece1; }
.b-meta { font-size: 11px; color: var(--muted); margin-top: 5px; }
.b-dates { display: flex; gap: 14px; font-size: 11px; color: #6b6456; margin-top: 10px; }
.b-dates .danger { color: var(--danger); }
.b-foot { display: flex; justify-content: space-between; align-items: center; margin-top: 10px; }
.danger-text { font-size: 11px; color: var(--danger); }
.muted { font-size: 11px; color: var(--muted); }
.return { border: 1px solid rgba(47, 107, 85, 0.35); background: transparent; color: var(--green); font-size: 12px; padding: 6px 14px; border-radius: 999px; }

.fav-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.fav-title { font-size: 12.5px; font-weight: 600; margin-top: 8px; line-height: 1.35; height: 34px; overflow: hidden; }
.unfav { font-size: 10px; color: #8d8677; }

.empty { text-align: center; color: #a79f8e; font-size: 12.5px; padding: 44px 0; }

.mask { position: fixed; inset: 0; background: rgba(38, 34, 28, 0.35); display: grid; place-items: center; z-index: 50; }
.modal { width: 300px; background: var(--card); border-radius: 16px; padding: 20px; }
.modal-title { font-size: 16px; font-weight: 700; margin-bottom: 14px; }
label { display: block; font-size: 12px; color: #6b6456; margin-bottom: 10px; }
input { width: 100%; margin-top: 6px; height: 38px; border-radius: 8px; border: 1px solid var(--line); background: #fffdf8; padding: 0 10px; font-size: 13px; outline: none; }
.modal-actions { display: flex; gap: 10px; margin-top: 16px; }
.modal-actions button { flex: 1; height: 40px; border-radius: 10px; font-size: 13px; }
.ghost { border: 1px solid var(--line); background: transparent; color: #6b6456; }
.primary { border: none; background: var(--green); color: #fdf8ec; }

.logout { text-align: center; font-size: 12.5px; color: #8d8677; margin-top: 30px; }

@media (min-width: 960px) {
  .mine { max-width: 1000px; margin: 0 auto; padding: 30px 32px 56px; }
  .profile { gap: 18px; }
  .avatar { width: 62px; height: 62px; font-size: 24px; }
  .name { font-size: 21px; }
  .sub { font-size: 12.5px; }
  .stats { margin-top: 20px; padding: 18px 10px; }
  .stat b { font-size: 24px; }
  .list { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
  .fav-grid { grid-template-columns: repeat(4, 1fr); gap: 20px; }
  .modal { width: 380px; }
}
</style>
