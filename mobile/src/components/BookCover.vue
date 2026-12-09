<template>
  <div class="book-cover" :style="style">
    <img v-if="cover" :src="cover" alt="" />
    <template v-else>
      <span class="cover-title" :style="{ fontSize: fontSize + 'px' }">{{ title }}</span>
      <span class="cover-seal">阅</span>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  title: { type: String, default: '' },
  cover: { type: String, default: '' },
  categoryId: { type: Number, default: 1 },
  width: { type: Number, default: 96 },
  height: { type: Number, default: 136 }
})

const palettes = [
  ['#2f6b55', '#4c8a70'],
  ['#3f5d74', '#67849a'],
  ['#7a5230', '#a97a4e'],
  ['#59436f', '#7d6493'],
  ['#7d4a44', '#a9726a'],
  ['#3f6353', '#6e8f7c'],
  ['#5b5f38', '#8b8f5f'],
  ['#7c5a2d', '#b08c53'],
  ['#42566b', '#71869b'],
  ['#58604a', '#828a70']
]

const style = computed(() => ({
  width: props.width + 'px',
  height: props.height + 'px',
  background: `linear-gradient(155deg, ${palettes[(props.categoryId || 1) % palettes.length][0]}, ${
    palettes[(props.categoryId || 1) % palettes.length][1]
  })`
}))

const fontSize = computed(() => Math.max(10, Math.round(props.width / 8)))
</script>

<style scoped>
.book-cover {
  position: relative;
  border-radius: 8px 12px 12px 8px;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 18px rgba(38, 34, 28, 0.18);
  flex-shrink: 0;
}

.book-cover img { width: 100%; height: 100%; object-fit: cover; }

.cover-title {
  color: #fdf8ec;
  letter-spacing: 1px;
  line-height: 1.4;
  padding: 0 8px;
  text-align: center;
  font-weight: 600;
  display: -webkit-box;
  -webkit-line-clamp: 4;
  -webkit-box-orient: vertical;
  overflow: hidden;
  position: relative;
  z-index: 1;
}

.cover-seal {
  position: absolute;
  right: 7px;
  bottom: 7px;
  width: 15px;
  height: 15px;
  border-radius: 3px;
  border: 1px solid rgba(253, 248, 236, 0.6);
  color: rgba(253, 248, 236, 0.9);
  font-size: 9px;
  display: grid;
  place-items: center;
}
</style>
