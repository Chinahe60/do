<template>
  <div class="page-card">
    <div class="head">
      <div>
        <div class="page-title">借还办理</div>
        <div class="page-sub">读者发起借阅后由管理员确认，归还同步回补库存</div>
      </div>
      <div class="actions">
        <el-button @click="openManual">代办借阅</el-button>
        <el-button type="primary" @click="load">刷新</el-button>
      </div>
    </div>

    <div class="toolbar">
      <el-radio-group v-model="tab" @change="load">
        <el-radio-button value="pending">待确认</el-radio-button>
        <el-radio-button value="borrowed">在借</el-radio-button>
        <el-radio-button value="overdue">逾期</el-radio-button>
        <el-radio-button value="returning">待归还</el-radio-button>
        <el-radio-button value="all">全部</el-radio-button>
      </el-radio-group>
      <el-input v-model="q" placeholder="读者 / 图书关键词" clearable style="width: 220px" @keyup.enter="load" />
      <el-button @click="load">查询</el-button>
    </div>

    <el-table :data="rows" v-loading="loading" style="width: 100%">
      <el-table-column label="读者" width="90">
        <template #default="{ row }">
          <div class="user-cell">
            <span class="ava">{{ row.user_name.slice(0, 1) }}</span>
            <span>{{ row.user_name }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="图书" min-width="150">
        <template #default="{ row }">
          <div class="book-title">{{ row.book_title }}</div>
          <div class="book-meta">{{ row.book_author }}　·　{{ row.category_name }}</div>
        </template>
      </el-table-column>
      <el-table-column label="应还" width="108">
        <template #default="{ row }">
          <span :class="{ danger: row.status === 'overdue' }">{{ row.due_date?.slice(0, 10) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="86">
        <template #default="{ row }">
          <span class="status-pill" :class="row.status">{{ statusText(row.status) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="时限" width="92">
        <template #default="{ row }">
          <span v-if="row.status === 'overdue'" class="danger">逾期 {{ row.overdue_days }} 天</span>
          <span v-else-if="row.remaining_days" class="muted">剩余 {{ row.remaining_days }} 天</span>
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="130">
        <template #default="{ row }">
          <template v-if="row.status === 'pending'">
            <el-button text type="primary" @click="approve(row)">确认借出</el-button>
            <el-button text type="danger" @click="reject(row)">驳回</el-button>
          </template>
          <el-button v-else-if="['returning', 'borrowed', 'overdue'].includes(row.status)" text type="primary" @click="confirmReturn(row)">
            确认归还
          </el-button>
          <span v-else class="muted">已完成</span>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="manual" title="代办借阅" width="460px">
      <el-form label-width="80px">
        <el-form-item label="读者">
          <el-select v-model="manualForm.user_id" filterable placeholder="选择读者" style="width: 100%">
            <el-option v-for="u in users" :key="u.id" :label="`${u.real_name || u.username}（${u.username}）`" :value="u.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="图书">
          <el-select v-model="manualForm.book_id" filterable remote :remote-method="searchBooks" placeholder="输入书名搜索" style="width: 100%">
            <el-option v-for="b in bookOptions" :key="b.id" :label="`${b.title}（可借 ${b.stock}）`" :value="b.id" :disabled="b.stock === 0" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="manual = false">取消</el-button>
        <el-button type="primary" @click="submitManual">办理借出</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../api'

const rows = ref([])
const loading = ref(false)
const tab = ref('pending')
const q = ref('')
const manual = ref(false)
const users = ref([])
const bookOptions = ref([])
const manualForm = reactive({ user_id: null, book_id: null })

const STATUS = { pending: '待确认', borrowed: '在借', returning: '待归还', returned: '已归还', overdue: '逾期', rejected: '已驳回' }

function statusText(s) { return STATUS[s] || s }
function tagType(s) {
  return { pending: 'warning', borrowed: 'success', returning: 'info', returned: 'info', overdue: 'danger', rejected: 'info' }[s] || 'info'
}

async function load() {
  loading.value = true
  try {
    rows.value = await http.get('/admin/borrows', { params: { status: tab.value, q: q.value, page_size: 50 } })
  } finally {
    loading.value = false
  }
}

async function approve(row) {
  await http.post(`/admin/borrows/${row.id}/approve`)
  ElMessage.success('已确认借出')
  load()
}

async function reject(row) {
  await ElMessageBox.confirm(`确认驳回 ${row.user_name} 对《${row.book_title}》的借阅申请？`, '驳回申请', { type: 'warning' })
  await http.post(`/admin/borrows/${row.id}/reject`, null, { params: { reason: '管理员驳回' } })
  ElMessage.success('已驳回')
  load()
}

async function confirmReturn(row) {
  await http.post(`/admin/borrows/${row.id}/return`)
  ElMessage.success('已确认归还，库存已回补')
  load()
}

async function openManual() {
  manual.value = true
  manualForm.user_id = null
  manualForm.book_id = null
  bookOptions.value = (await http.get('/books', { params: { page_size: 20, sort: 'hot' } })).items
  users.value = await http.get('/admin/users', { params: { page_size: 100 } })
}

async function searchBooks(keyword) {
  const data = await http.get('/books', { params: { q: keyword, page_size: 20 } })
  bookOptions.value = data.items
}

async function submitManual() {
  if (!manualForm.user_id || !manualForm.book_id) return ElMessage.warning('请选择读者与图书')
  await http.post('/admin/borrows/manual', null, { params: manualForm })
  ElMessage.success('代办借阅完成')
  manual.value = false
  tab.value = 'borrowed'
  load()
}

onMounted(load)
</script>

<style scoped>
.head { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 16px; }
.actions { display: flex; gap: 10px; }
.toolbar { display: flex; gap: 12px; align-items: center; margin-bottom: 14px; flex-wrap: wrap; }
.user-cell { display: flex; align-items: center; gap: 8px; }
.ava {
  width: 26px; height: 26px; border-radius: 50%; background: var(--green-soft);
  color: var(--green); display: grid; place-items: center; font-size: 12px;
}
.book-title { font-size: 13.5px; }
.book-meta { font-size: 11px; color: #a3a89f; margin-top: 3px; }
.danger { color: #c05737; font-weight: 600; }
.muted { color: #a3a89f; }
.status-pill {
  display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 11.5px; line-height: 18px;
}
.status-pill.borrowed { background: #e6f0e4; color: #3f7a4c; }
.status-pill.overdue { background: #fbe6df; color: #b8492e; }
.status-pill.pending { background: #fbf0d9; color: #a97a1f; }
.status-pill.returning { background: #e8eceF; color: #62706c; }
.status-pill.returned { background: #ececE7; color: #8a8f83; }
.status-pill.rejected { background: #f1e6e6; color: #9b5b5b; }
</style>


