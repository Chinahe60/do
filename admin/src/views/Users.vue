<template>
  <div class="page-card">
    <div class="head">
      <div>
        <div class="page-title">用户管理</div>
        <div class="page-sub">读者与管理员账号统一管理，禁用后立即失去访问权限</div>
      </div>
      <el-input v-model="q" placeholder="用户名 / 姓名 / 邮箱" clearable style="width: 240px" @keyup.enter="load" @clear="load" />
    </div>

    <el-table :data="rows" v-loading="loading" style="width: 100%">
      <el-table-column label="读者" min-width="160">
        <template #default="{ row }">
          <div class="user-cell">
            <span class="ava">{{ (row.real_name || row.username).slice(0, 1) }}</span>
            <div>
              <div class="name">{{ row.real_name || row.username }}</div>
              <div class="meta">{{ row.username }}</div>
            </div>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="email" label="邮箱" min-width="170" />
      <el-table-column label="角色" width="110">
        <template #default="{ row }">
          <el-select :model-value="row.role" size="small" @change="(v) => changeRole(row, v)">
            <el-option label="读者" value="user" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </template>
      </el-table-column>
      <el-table-column label="在借 / 累计" width="100">
        <template #default="{ row }">
          <span>{{ row.borrow_active }}</span><span class="muted"> / {{ row.borrow_total }}</span>
        </template>
      </el-table-column>
      <el-table-column label="账号状态" width="96">
        <template #default="{ row }">
          <el-switch :model-value="row.status" @change="(v) => changeStatus(row, v)" />
        </template>
      </el-table-column>
    </el-table>

    <div class="pager">
      <el-pagination background layout="prev, pager, next" :total="60" :page-size="20" :current-page="page" @current-change="(p) => { page = p; load() }" />
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../api'

const rows = ref([])
const loading = ref(false)
const q = ref('')
const page = ref(1)

async function load() {
  loading.value = true
  try {
    rows.value = await http.get('/admin/users', { params: { q: q.value, page: page.value, page_size: 20 } })
  } finally {
    loading.value = false
  }
}

async function changeRole(row, role) {
  await http.patch(`/admin/users/${row.id}`, null, { params: { role } })
  row.role = role
  ElMessage.success('角色已更新')
}

async function changeStatus(row, status) {
  await http.patch(`/admin/users/${row.id}`, null, { params: { status } })
  row.status = status
  ElMessage.success(status ? '账号已启用' : '账号已禁用')
}

onMounted(load)
</script>

<style scoped>
.head { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 18px; gap: 20px; }
.user-cell { display: flex; align-items: center; gap: 10px; }
.ava {
  width: 32px; height: 32px; border-radius: 50%; background: var(--green-soft); color: var(--green);
  display: grid; place-items: center; font-size: 13px;
}
.name { font-size: 13.5px; }
.meta { font-size: 11px; color: #a3a89f; margin-top: 2px; }
.muted { color: #a3a89f; }
.pager { display: flex; justify-content: flex-end; margin-top: 16px; }
</style>

