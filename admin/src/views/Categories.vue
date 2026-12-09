<template>
  <div class="page-card">
    <div class="head">
      <div>
        <div class="page-title">分类管理</div>
        <div class="page-sub">分类树由管理员维护，读者端只读；删除分类前需先清空图书与子分类</div>
      </div>
      <el-button type="primary" @click="openCreate(null)">新增一级分类</el-button>
    </div>

    <el-table :data="tree" row-key="id" default-expand-all v-loading="loading" :tree-props="{ children: 'children' }">
      <el-table-column prop="name" label="分类名称" min-width="140" />
      <el-table-column prop="description" label="说明" min-width="170" />
      <el-table-column prop="book_count" label="图书数" width="76" />
      <el-table-column prop="sort" label="排序" width="60" />
      <el-table-column label="操作" width="215">
        <template #default="{ row }">
          <el-button v-if="!row.parent_id" text type="primary" @click="openCreate(row)">加子类</el-button>
          <el-button text @click="openEdit(row)">编辑</el-button>
          <el-button text type="danger" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialog" :title="form.id ? '编辑分类' : '新增分类'" width="460px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="名称" required>
          <el-input v-model="form.name" placeholder="如：程序设计" />
        </el-form-item>
        <el-form-item label="上级分类">
          <el-select v-model="form.parent_id" clearable placeholder="不选则为一级分类" style="width: 100%">
            <el-option v-for="c in roots" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="form.description" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="form.sort" :min="0" :max="99" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../api'

const tree = ref([])
const loading = ref(false)
const saving = ref(false)
const dialog = ref(false)
const form = reactive({ id: null, name: '', description: '', parent_id: null, sort: 0 })

const roots = computed(() => tree.value)

async function load() {
  loading.value = true
  try {
    tree.value = await http.get('/admin/categories')
  } finally {
    loading.value = false
  }
}

function openCreate(parent) {
  Object.assign(form, { id: null, name: '', description: '', parent_id: parent ? parent.id : null, sort: 0 })
  dialog.value = true
}

function openEdit(row) {
  Object.assign(form, { id: row.id, name: row.name, description: row.description, parent_id: row.parent_id, sort: row.sort })
  dialog.value = true
}

async function save() {
  if (!form.name.trim()) return ElMessage.warning('请填写分类名称')
  saving.value = true
  try {
    const payload = { name: form.name.trim(), description: form.description, parent_id: form.parent_id, sort: form.sort }
    if (form.id) {
      await http.put(`/admin/categories/${form.id}`, payload)
    } else {
      await http.post('/admin/categories', payload)
    }
    ElMessage.success('已保存')
    dialog.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(`确认删除分类「${row.name}」？`, '删除确认', { type: 'warning' })
  await http.delete(`/admin/categories/${row.id}`)
  ElMessage.success('已删除')
  load()
}

onMounted(load)
</script>

<style scoped>
.head { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 18px; }
:deep(.el-table .el-button + .el-button) { margin-left: 2px; }
:deep(.el-table .el-button) { padding: 4px 4px; font-size: 12.5px; }
</style>


