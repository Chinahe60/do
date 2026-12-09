<template>
  <div v-if="isPublic" class="public-shell">
    <router-view />
  </div>

  <div v-else class="layout">
    <aside class="sidebar">
      <div class="brand">
        <div class="seal">阅</div>
        <div>
          <div class="brand-name">图书阅览室</div>
          <div class="brand-sub">管理后台</div>
        </div>
      </div>

      <nav class="nav">
        <router-link v-for="item in navs" :key="item.path" :to="item.path" class="nav-item" active-class="active">
          <span class="glyph">{{ item.glyph }}</span>
          <span>{{ item.label }}</span>
        </router-link>
      </nav>

      <div class="side-foot">
        <p>纸质借阅 · 电子阅读</p>
        <p>协同过滤推荐 · AI 检索</p>
      </div>
    </aside>

    <main class="main">
      <header class="topbar">
        <div>
          <div class="crumb">管理后台 / {{ route.meta.title || '首页' }}</div>
          <div class="hello">{{ greeting }}，{{ user.real_name || user.username }}</div>
        </div>
        <div class="account">
          <div class="who">
            <span class="avatar">{{ (user.real_name || user.username || 'A').slice(0, 1) }}</span>
            <span class="role">管理员</span>
          </div>
          <el-button text @click="logout">退出</el-button>
        </div>
      </header>

      <section class="content">
        <router-view />
      </section>
    </main>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('admin_user') || '{}'))

watch(
  () => route.fullPath,
  () => {
    user.value = JSON.parse(localStorage.getItem('admin_user') || '{}')
  }
)

const navs = [
  { path: '/', label: '数据看板', glyph: '◈' },
  { path: '/books', label: '图书管理', glyph: '▤' },
  { path: '/categories', label: '分类管理', glyph: '⌸' },
  { path: '/borrows', label: '借还办理', glyph: '⇄' },
  { path: '/users', label: '用户管理', glyph: '◍' },
  { path: '/logs', label: '操作日志', glyph: '⌛' }
]

const isPublic = computed(() => route.meta.public)
const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 6) return '夜深了'
  if (h < 11) return '早上好'
  if (h < 14) return '中午好'
  if (h < 18) return '下午好'
  return '晚上好'
})

function logout() {
  localStorage.removeItem('admin_token')
  localStorage.removeItem('admin_user')
  router.push('/login')
}
</script>

<style scoped>
.public-shell { height: 100%; }

.layout {
  display: flex;
  height: 100%;
  background: var(--paper);
}

.sidebar {
  width: 232px;
  flex-shrink: 0;
  background: linear-gradient(180deg, #1d2b26 0%, #243a30 100%);
  color: #e9efe9;
  padding: 26px 18px;
  display: flex;
  flex-direction: column;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 8px 22px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.seal {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: #c19a4b;
  color: #1d2b26;
  display: grid;
  place-items: center;
  font-weight: 700;
  font-size: 18px;
  letter-spacing: 2px;
}

.brand-name { font-size: 15px; font-weight: 600; letter-spacing: 1px; }
.brand-sub { font-size: 11px; color: rgba(233, 239, 233, 0.5); margin-top: 2px; letter-spacing: 2px; }

.nav { margin-top: 18px; display: flex; flex-direction: column; gap: 4px; }

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 11px 12px;
  border-radius: 10px;
  color: rgba(233, 239, 233, 0.72);
  text-decoration: none;
  font-size: 14px;
  transition: all 0.18s ease;
}

.nav-item:hover { background: rgba(255, 255, 255, 0.06); color: #fff; }
.nav-item.active { background: rgba(193, 154, 75, 0.16); color: #f2dca9; }
.nav-item.active .glyph { color: #d9b768; }

.glyph {
  width: 20px;
  text-align: center;
  font-size: 15px;
  color: rgba(233, 239, 233, 0.5);
}

.side-foot {
  margin-top: auto;
  padding: 14px 10px 0;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  font-size: 11px;
  line-height: 1.9;
  color: rgba(233, 239, 233, 0.38);
}

.main { flex: 1; display: flex; flex-direction: column; min-width: 0; }

.topbar {
  height: 88px;
  padding: 0 32px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: rgba(255, 255, 255, 0.75);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--line);
}

.crumb { font-size: 12px; color: #8b918a; letter-spacing: 0.5px; }
.hello { font-size: 19px; font-weight: 700; margin-top: 6px; letter-spacing: 0.5px; }

.account { display: flex; align-items: center; gap: 14px; }
.who { display: flex; align-items: center; gap: 8px; }

.avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: var(--green);
  color: #fff;
  display: grid;
  place-items: center;
  font-size: 14px;
}

.role { font-size: 12px; color: #6f756e; }

.content { flex: 1; padding: 24px 32px 36px; overflow: auto; }

@media (max-width: 1180px) {
  .sidebar { width: 76px; padding: 22px 12px; }
  .brand { justify-content: center; padding: 0 0 18px; }
  .brand > div:last-child { display: none; }
  .nav-item { justify-content: center; padding: 11px 6px; }
  .nav-item span:last-child { display: none; }
  .glyph { font-size: 17px; }
  .side-foot { display: none; }
  .topbar { padding: 0 20px; }
  .content { padding: 18px 20px 28px; }
}
</style>
