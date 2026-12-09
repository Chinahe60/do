<template>
  <div class="app-shell">
    <nav v-if="showTab" class="tabbar">
      <router-link v-for="tab in tabs" :key="tab.path" :to="tab.path" class="tab" active-class="on">
        <span class="icon" v-html="tab.icon"></span>
        <span class="label">{{ tab.label }}</span>
      </router-link>
    </nav>

    <router-view />

    <transition name="fade">
      <div v-if="toast" class="toast">{{ toast }}</div>
    </transition>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { store } from './api'

const route = useRoute()

const tabs = [
  {
    path: '/',
    label: '首页',
    icon: '<svg viewBox="0 0 24 24"><path d="M4 10.5 12 4l8 6.5V20a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z"/></svg>'
  },
  {
    path: '/search',
    label: '检索',
    icon: '<svg viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg>'
  },
  {
    path: '/assistant',
    label: '助手',
    icon: '<svg viewBox="0 0 24 24"><rect x="4" y="5" width="16" height="12" rx="3"/><path d="M9 20h6M12 17v3"/></svg>'
  },
  {
    path: '/mine',
    label: '我的',
    icon: '<svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="3.6"/><path d="M5 20c1.2-3.6 4-5 7-5s5.8 1.4 7 5"/></svg>'
  }
]

const toast = computed(() => store.toast)
const showTab = computed(() => !route.path.startsWith('/read') && !route.path.startsWith('/login'))
</script>

<style scoped>
.app-shell { min-height: 100%; position: relative; }

.tabbar {
  position: fixed;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 100%;
  max-width: 480px;
  height: 64px;
  display: flex;
  background: rgba(255, 253, 248, 0.94);
  backdrop-filter: blur(14px);
  border-top: 1px solid var(--line);
  z-index: 20;
  padding-bottom: env(safe-area-inset-bottom);
}

.tab {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 3px;
  color: #9c9584;
  text-decoration: none;
  font-size: 11px;
}

.tab.on { color: var(--green); font-weight: 600; }

.icon { width: 22px; height: 22px; display: block; }
.icon :deep(svg) {
  width: 22px;
  height: 22px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.6;
  stroke-linejoin: round;
  stroke-linecap: round;
}

.toast {
  position: fixed;
  bottom: 92px;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(38, 34, 28, 0.9);
  color: #fff9ec;
  padding: 10px 18px;
  border-radius: 999px;
  font-size: 13px;
  z-index: 60;
  max-width: 78%;
  text-align: center;
}

.fade-enter-active, .fade-leave-active { transition: opacity 0.2s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

/* ---- 桌面端（电脑）导航：顶部横向栏 ---- */
@media (min-width: 960px) {
  .tabbar {
    position: sticky;
    top: 0;
    bottom: auto;
    left: auto;
    transform: none;
    max-width: none;
    height: 60px;
    justify-content: center;
    gap: 4px;
    border-top: none;
    border-bottom: 1px solid var(--line);
    background: rgba(255, 253, 248, 0.92);
    padding: 0 24px;
  }
  .tab {
    flex: 0 0 auto;
    flex-direction: row;
    gap: 7px;
    padding: 0 20px;
    font-size: 13.5px;
    border-radius: 10px;
  }
  .tab:hover { background: #f2ecdf; }
  .tab.on { background: #eaf0e9; }
  .icon, .icon :deep(svg) { width: 18px; height: 18px; }
  .toast { bottom: 32px; }
}
</style>
