<template>
  <div class="page-card">
    <div class="head">
      <div>
        <div class="page-title">图书管理</div>
        <div class="page-sub">共 {{ total }} 种馆藏，支持新增、编辑、上下架与库存维护</div>
      </div>
      <el-button type="primary" @click="openCreate">新增图书</el-button>
    </div>

    <div class="toolbar">
      <el-input v-model="query.q" placeholder="书名 / 作者 / ISBN" clearable style="width: 200px" @keyup.enter="reload" />
      <el-select v-model="query.category_id" placeholder="全部分类" clearable style="width: 150px" @change="reload">
        <el-option v-for="c in flatCategories" :key="c.id" :label="c.name" :value="c.id" />
      </el-select>
      <el-select v-model="query.status" placeholder="上架状态" clearable style="width: 120px" @change="reload">
        <el-option label="已上架" :value="true" />
        <el-option label="已下架" :value="false" />
      </el-select>
      <el-button @click="reload">查询</el-button>
      <el-button text @click="reset">重置</el-button>
      <div class="spacer"></div>
      <span class="tip">库存为 0 时读者端显示“暂无可借”</span>
    </div>

    <el-table :data="rows" v-loading="loading" style="width: 100%" row-key="id">
      <el-table-column label="图书" min-width="190">
        <template #default="{ row }">
          <div class="book-cell">
            <img v-if="row.cover" :src="row.cover" class="thumb" />
            <div v-else class="cover-fallback">{{ row.title.slice(0, 4) }}</div>
            <div class="book-main">
              <div class="book-title">{{ row.title }}</div>
              <div class="book-meta">{{ row.author }}　·　{{ row.publisher || '未填写出版社' }}</div>
            </div>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="category_name" label="分类" width="96" />
      <el-table-column label="可借 / 馆藏" width="96">
        <template #default="{ row }">
          <span :class="{ zero: row.stock === 0 }">{{ row.stock }}</span>
          <span class="muted"> / {{ row.total }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="borrow_count" label="借阅" width="68" />
      <el-table-column label="状态" width="72">
        <template #default="{ row }">
          <el-switch :model-value="row.status" @change="() => toggle(row)" />
        </template>
      </el-table-column>
      <el-table-column label="操作" width="84">
        <template #default="{ row }">
          <el-button text type="primary" @click="openEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pager">
      <el-pagination
        background
        layout="prev, pager, next, total"
        :total="total"
        :page-size="query.page_size"
        :current-page="query.page"
        @current-change="(p) => { query.page = p; load() }"
      />
    </div>

    <el-dialog v-model="dialog" :title="editing ? '编辑图书' : '新增图书'" width="680px" destroy-on-close>
      <el-form :model="form" label-width="92px" label-position="left">
        <div class="form-grid">
          <el-form-item label="书名" required>
            <el-input v-model="form.title" placeholder="请输入书名" />
          </el-form-item>
          <el-form-item label="作者">
            <el-input v-model="form.author" placeholder="作者" />
          </el-form-item>
          <el-form-item label="ISBN">
            <el-input v-model="form.isbn" placeholder="不填则自动生成" />
          </el-form-item>
          <el-form-item label="分类">
            <el-select v-model="form.category_id" placeholder="选择分类" style="width: 100%">
              <el-option v-for="c in flatCategories" :key="c.id" :label="c.name" :value="c.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="出版社">
            <el-input v-model="form.publisher" />
          </el-form-item>
          <el-form-item label="出版日期">
            <el-date-picker v-model="form.publish_date" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
          </el-form-item>
          <el-form-item label="馆藏总量">
            <el-input-number v-model="form.total" :min="1" :max="999" style="width: 100%" />
          </el-form-item>
          <el-form-item label="可借数量">
            <el-input-number v-model="form.stock" :min="0" :max="999" style="width: 100%" />
          </el-form-item>
          <el-form-item label="评分">
            <el-input-number v-model="form.rating" :min="0" :max="5" :step="0.1" style="width: 100%" />
          </el-form-item>
          <el-form-item label="状态">
            <el-switch v-model="form.status" active-text="上架" inactive-text="下架" />
          </el-form-item>
        </div>

        <el-form-item label="封面">
          <div class="upload-row">
            <input type="file" accept="image/*" @change="uploadCover" class="file" />
            <span class="hint">{{ form.cover || '未上传封面，读者端显示纯色书封' }}</span>
          </div>
        </el-form-item>

        <el-form-item label="电子书">
          <div class="upload-row">
            <input type="file" accept=".txt,.md" @change="uploadEbook" class="file" />
            <span class="hint">{{ ebookHint }}</span>
          </div>
        </el-form-item>

        <el-form-item label="简介">
          <el-input v-model="form.description" type="textarea" :rows="4" placeholder="用于列表推荐、语义检索匹配" />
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
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../api'

const rows = ref([])
const total = ref(0)
const loading = ref(false)
const saving = ref(false)
const dialog = ref(false)
const editing = ref(null)
const categories = ref([])
const flatCategories = ref([])
const ebookHint = ref('未上传电子版，读者端不可在线阅读')

const query = reactive({ q: '', category_id: null, status: null, page: 1, page_size: 10 })
const form = reactive(emptyForm())

function emptyForm() {
  return {
    title: '', author: '', isbn: '', category_id: null, publisher: '',
    publish_date: null, stock: 1, total: 2, cover: '', description: '',
    ebook_path: '', status: true, rating: 4.5
  }
}

function flatten(nodes, depth = 0) {
  return nodes.flatMap((n) => [
    { id: n.id, name: `${'　'.repeat(depth)}${depth ? '└ ' : ''}${n.name}`, rawName: n.name },
    ...flatten(n.children || [], depth + 1)
  ])
}

async function loadCategories() {
  categories.value = await http.get('/admin/categories')
  flatCategories.value = flatten(categories.value)
}

async function load() {
  loading.value = true
  try {
    const data = await http.get('/admin/books', { params: { ...query, q: query.q || '' } })
    rows.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function reload() {
  query.page = 1
  load()
}

function reset() {
  Object.assign(query, { q: '', category_id: null, status: null, page: 1 })
  load()
}

function openCreate() {
  editing.value = null
  Object.assign(form, emptyForm())
  ebookHint.value = '未上传电子版，读者端不可在线阅读'
  dialog.value = true
}

function openEdit(row) {
  editing.value = row
  ebookHint.value = row.has_ebook ? '已有电子版，重新选择文件可替换' : '未上传电子版，读者端不可在线阅读'
  Object.assign(form, {
    title: row.title, author: row.author, isbn: row.isbn, category_id: row.category_id,
    publisher: row.publisher, publish_date: row.publish_date, stock: row.stock, total: row.total,
    cover: row.cover, description: row.description, ebook_path: '', status: row.status, rating: row.rating
  })
  dialog.value = true
}

async function save() {
  if (!form.title.trim()) return ElMessage.warning('请填写书名')
  if (form.stock > form.total) return ElMessage.warning('可借数量不能大于馆藏总量')
  saving.value = true
  try {
    const payload = { ...form, publish_date: form.publish_date || null }
    if (editing.value) {
      await http.put(`/admin/books/${editing.value.id}`, payload)
      ElMessage.success('已保存')
    } else {
      await http.post('/admin/books', payload)
      ElMessage.success('新增成功')
    }
    dialog.value = false
    load()
    loadCategories()
  } finally {
    saving.value = false
  }
}

async function toggle(row) {
  await http.post(`/admin/books/${row.id}/toggle`)
  ElMessage.success(row.status ? '已下架（历史借阅记录保留）' : '已上架')
  load()
}

async function uploadCover(e) {
  const file = e.target.files?.[0]
  if (!file) return
  const data = new FormData()
  data.append('file', file)
  const res = await http.post('/admin/upload/image', data, { headers: { 'Content-Type': 'multipart/form-data' } })
  form.cover = res.url
  ElMessage.success('封面已上传')
}

async function uploadEbook(e) {
  const file = e.target.files?.[0]
  if (!file) return
  const data = new FormData()
  data.append('file', file)
  const res = await http.post('/admin/upload/ebook', data, { headers: { 'Content-Type': 'multipart/form-data' } })
  form.ebook_path = res.path
  ebookHint.value = '已上传：' + res.path
  ElMessage.success('电子书已上传')
}

onMounted(() => {
  loadCategories()
  load()
})
</script>

<style scoped>
.head { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 18px; }
.toolbar { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; flex-wrap: wrap; }
.spacer { flex: 1; }
.tip { font-size: 12px; color: #a3a89f; }

.book-cell { display: flex; align-items: center; gap: 12px; }
.thumb { width: 42px; height: 56px; object-fit: cover; border-radius: 6px; }
.book-title { font-size: 14px; font-weight: 500; }
.book-meta { font-size: 12px; color: #a3a89f; margin-top: 4px; }
.zero { color: #c05737; font-weight: 600; }
.muted { color: #a3a89f; }
.pager { display: flex; justify-content: flex-end; margin-top: 16px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0 22px; }
.upload-row { display: flex; align-items: center; gap: 12px; }
.file { font-size: 12px; }
.hint { font-size: 12px; color: #a3a89f; word-break: break-all; }
</style>



