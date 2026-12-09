<template>
  <div class="logs-page">
    <div class="page-card">
      <div class="page-title">管理操作日志</div>
      <div class="page-sub">图书、分类、借还与账号的关键变更均记录操作人与时间</div>
      <el-table :data="ops" v-loading="loading" style="width: 100%; margin-top: 16px">
        <el-table-column prop="action" label="操作" width="130" />
        <el-table-column prop="target" label="对象" min-width="180" />
        <el-table-column prop="detail" label="说明" min-width="220" />
        <el-table-column prop="operator" label="操作人" width="120" />
        <el-table-column label="时间" width="170">
          <template #default="{ row }">{{ row.create_time?.replace('T', ' ').slice(0, 16) }}</template>
        </el-table-column>
      </el-table>
    </div>

    <div class="page-card">
      <div class="page-title">检索记录</div>
      <div class="page-sub">读者检索提问与结果数量，可用于观察馆藏缺口</div>
      <el-table :data="searches" style="width: 100%; margin-top: 16px">
        <el-table-column prop="query" label="检索内容" min-width="240" />
        <el-table-column label="方式" width="110">
          <template #default="{ row }">
            <el-tag :type="row.mode === 'llm' ? 'success' : 'info'" effect="plain" round>
              {{ row.mode === 'llm' ? 'AI 语义' : '关键词' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="result_count" label="结果数" width="90" />
        <el-table-column label="时间" width="170">
          <template #default="{ row }">{{ row.create_time?.replace('T', ' ').slice(0, 16) }}</template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import http from '../api'

const ops = ref([])
const searches = ref([])
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    const [a, b] = await Promise.all([
      http.get('/admin/logs', { params: { limit: 40 } }),
      http.get('/admin/search-logs', { params: { limit: 20 } })
    ])
    ops.value = a
    searches.value = b
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.logs-page { display: flex; flex-direction: column; gap: 16px; }
</style>
