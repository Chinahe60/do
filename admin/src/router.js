import { createRouter, createWebHashHistory } from 'vue-router'

const routes = [
  { path: '/login', component: () => import('./views/Login.vue'), meta: { public: true } },
  { path: '/', component: () => import('./views/Dashboard.vue'), meta: { title: '数据看板' } },
  { path: '/books', component: () => import('./views/Books.vue'), meta: { title: '图书管理' } },
  { path: '/categories', component: () => import('./views/Categories.vue'), meta: { title: '分类管理' } },
  { path: '/borrows', component: () => import('./views/Borrows.vue'), meta: { title: '借还办理' } },
  { path: '/users', component: () => import('./views/Users.vue'), meta: { title: '用户管理' } },
  { path: '/logs', component: () => import('./views/Logs.vue'), meta: { title: '操作日志' } }
]

const router = createRouter({ history: createWebHashHistory(), routes })

router.beforeEach((to) => {
  const token = localStorage.getItem('admin_token')
  if (!to.meta.public && !token) return '/login'
  if (to.path === '/login' && token) return '/'
})

export default router
