<template>
  <div class="login-shell">
    <div class="visual">
      <div class="brand">校园个人图书阅览室</div>
      <h1>把一本书<br />交到需要它的人手里</h1>
      <p class="lead">纸质借阅与电子阅读一体化管理，协同过滤推荐与 AI 语义检索共同支撑馆藏服务。</p>
      <div class="chips">
        <span>馆藏与库存</span>
        <span>借还办理</span>
        <span>阅读统计</span>
        <span>智能推荐</span>
      </div>
      <div class="quote">“立身以立学为先，立学以读书为本。”</div>
    </div>

    <div class="form-side">
      <div class="form-box">
        <div class="title">管理员登录</div>
        <div class="sub">仅图书管理员与系统管理员可进入后台</div>

        <el-form :model="form" @submit.prevent="submit" label-position="top" size="large">
          <el-form-item label="账号">
            <el-input v-model="form.account" placeholder="用户名或邮箱" autocomplete="username" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input v-model="form.password" type="password" show-password placeholder="请输入密码" autocomplete="current-password" @keyup.enter="submit" />
          </el-form-item>
          <el-button type="primary" class="submit" :loading="loading" @click="submit">进入后台</el-button>
        </el-form>

        <div class="hint">演示账号：admin　密码：admin123456</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../api'

const router = useRouter()
const loading = ref(false)
const form = reactive({ account: '', password: '' })

async function submit() {
  if (!form.account || !form.password) return ElMessage.warning('请输入账号和密码')
  loading.value = true
  try {
    const data = await http.post('/auth/login', { account: form.account, password: form.password })
    if (data.user.role !== 'admin') {
      ElMessage.error('该账号不是管理员，无法进入后台')
      return
    }
    localStorage.setItem('admin_token', data.access_token)
    localStorage.setItem('admin_user', JSON.stringify(data.user))
    ElMessage.success('登录成功')
    router.push('/')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-shell { height: 100%; display: flex; background: #f6f4ee; }

.visual {
  flex: 1.15;
  background: linear-gradient(160deg, #1c2a24 0%, #2c4a3b 55%, #3f6a54 100%);
  color: #f3f0e6;
  padding: 64px 68px;
  display: flex;
  flex-direction: column;
  position: relative;
  overflow: hidden;
}

.visual::after {
  content: '';
  position: absolute;
  right: -120px;
  bottom: -160px;
  width: 480px;
  height: 480px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(193, 154, 75, 0.35), transparent 68%);
}

.brand { font-size: 14px; letter-spacing: 4px; color: rgba(243, 240, 230, 0.65); }

h1 {
  margin: 56px 0 20px;
  font-size: 40px;
  line-height: 1.35;
  font-weight: 700;
  letter-spacing: 2px;
}

.lead { max-width: 420px; line-height: 1.9; color: rgba(243, 240, 230, 0.72); font-size: 14px; }

.chips { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 30px; }

.chips span {
  padding: 7px 14px;
  border-radius: 999px;
  border: 1px solid rgba(243, 240, 230, 0.22);
  font-size: 12px;
  color: rgba(243, 240, 230, 0.8);
}

.quote { margin-top: auto; font-size: 13px; color: rgba(243, 240, 230, 0.5); letter-spacing: 2px; }

.form-side { flex: 1; display: grid; place-items: center; padding: 40px; }

.form-box { width: 360px; }

.title { font-size: 26px; font-weight: 700; letter-spacing: 1px; }
.sub { color: #888e86; font-size: 13px; margin: 10px 0 28px; }

.submit { width: 100%; margin-top: 6px; height: 46px; letter-spacing: 2px; }

.hint {
  margin-top: 18px;
  padding: 12px 14px;
  border-radius: 10px;
  background: #efede3;
  color: #7c7f75;
  font-size: 12px;
}
</style>
