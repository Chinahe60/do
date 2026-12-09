<template>
  <div class="login">
    <div class="nav"><span @click="back">‹</span><span class="nav-title">{{ mode === 'login' ? '登录' : '注册' }}</span><span></span></div>

    <div class="hero">
      <div class="seal">阅</div>
      <div class="brand">校园个人图书阅览室</div>
      <div class="tagline">纸质借阅 · 电子阅读 · 智能推荐</div>
    </div>

    <div class="tabs">
      <span :class="{ on: mode === 'login' }" @click="mode = 'login'">登录</span>
      <span :class="{ on: mode === 'register' }" @click="mode = 'register'">注册</span>
    </div>

    <div class="form sheet">
      <label v-if="mode === 'register'">用户名<input v-model="form.username" placeholder="3-30 位，注册后不可修改" /></label>
      <label v-if="mode === 'register'">姓名<input v-model="form.real_name" placeholder="真实姓名（选填）" /></label>
      <label>{{ mode === 'login' ? '账号' : '邮箱' }}<input v-model="form.account" :placeholder="mode === 'login' ? '用户名或邮箱' : '用于注册的邮箱'" /></label>
      <label v-if="mode === 'register'">手机号<input v-model="form.phone" placeholder="手机号（选填）" /></label>
      <label>密码<input v-model="form.password" type="password" :placeholder="mode === 'register' ? '不少于 8 位' : '请输入密码'" @keyup.enter="submit" /></label>

      <button class="primary" :disabled="busy" @click="submit">{{ busy ? '处理中…' : mode === 'login' ? '登录' : '注册并登录' }}</button>
      <div class="hint">演示账号：zhangwei　密码：12345678</div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import http, { errorText, setSession, toast } from '../api'

const router = useRouter()
const mode = ref('login')
const busy = ref(false)
const form = reactive({ username: '', real_name: '', account: '', phone: '', password: '' })

function back() { router.back() }

async function submit() {
  if (!form.account || !form.password) return toast('请填写账号与密码')
  busy.value = true
  try {
    if (mode.value === 'login') {
      const data = await http.post('/auth/login', { account: form.account.trim(), password: form.password })
      setSession(data)
      toast('登录成功')
      router.replace('/')
    } else {
      if (!form.username || form.username.length < 3) return toast('用户名至少 3 位')
      if (form.password.length < 8) return toast('密码至少 8 位')
      const data = await http.post('/auth/register', {
        username: form.username.trim(),
        password: form.password,
        email: form.account.trim(),
        phone: form.phone,
        real_name: form.real_name
      })
      setSession(data)
      toast('注册成功，欢迎来到阅览室')
      router.replace('/')
    }
  } catch (err) {
    toast(errorText(err))
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.login { padding: 14px 18px 40px; min-height: 100vh; background: linear-gradient(180deg, #eef2e8, #f7f2e7 40%); }

.nav { display: flex; justify-content: space-between; align-items: center; font-size: 24px; color: var(--ink); }
.nav-title { font-size: 15px; font-weight: 600; }

.hero { text-align: center; padding: 34px 0 26px; }
.seal {
  width: 56px; height: 56px; margin: 0 auto 14px; border-radius: 14px;
  background: var(--green); color: #f2dca9; display: grid; place-items: center;
  font-size: 24px; letter-spacing: 2px; box-shadow: 0 10px 24px rgba(47, 107, 85, 0.25);
}
.brand { font-size: 19px; font-weight: 700; letter-spacing: 2px; }
.tagline { font-size: 11.5px; color: var(--muted); margin-top: 8px; letter-spacing: 1px; }

.tabs { display: flex; justify-content: center; gap: 30px; font-size: 14px; color: #8d8677; margin-bottom: 14px; }
.tabs span.on { color: var(--ink); font-weight: 700; }
.tabs span.on::after { content: ''; display: block; width: 20px; height: 2px; background: var(--gold); margin: 4px auto 0; }

.form { padding: 20px 18px; }
label { display: block; font-size: 12px; color: #6b6456; margin-bottom: 12px; }
input {
  width: 100%; margin-top: 6px; height: 42px; border-radius: 10px; border: 1px solid var(--line);
  background: #fffdf8; padding: 0 12px; font-size: 13.5px; outline: none;
}
input:focus { border-color: rgba(47, 107, 85, 0.45); }
.primary {
  width: 100%; height: 46px; border: none; border-radius: 12px; background: var(--green);
  color: #fdf8ec; font-size: 14px; margin-top: 6px; letter-spacing: 2px;
}
.primary:disabled { opacity: 0.7; }
.hint { text-align: center; font-size: 11px; color: #a79f8e; margin-top: 14px; }

@media (min-width: 960px) {
  .login { min-height: 100vh; padding: 0 18px 40px; }
  .nav { max-width: 420px; margin: 0 auto; padding-top: 18px; }
  .hero { padding: 56px 0 30px; }
  .seal { width: 66px; height: 66px; font-size: 28px; }
  .brand { font-size: 22px; }
  .tabs, .form, .hint { max-width: 420px; margin-left: auto; margin-right: auto; }
  .form { padding: 24px 22px; }
}
</style>
