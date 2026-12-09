import { createRouter, createWebHashHistory } from 'vue-router'

const routes = [
  { path: '/', component: () => import('./views/Home.vue') },
  { path: '/search', component: () => import('./views/Search.vue') },
  { path: '/book/:id', component: () => import('./views/BookDetail.vue') },
  { path: '/read/:id', component: () => import('./views/Reader.vue') },
  { path: '/assistant', component: () => import('./views/Assistant.vue') },
  { path: '/mine', component: () => import('./views/Mine.vue') },
  { path: '/login', component: () => import('./views/Login.vue') }
]

export default createRouter({ history: createWebHashHistory(), routes })
