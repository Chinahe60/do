import axios from 'axios'
import { reactive } from 'vue'

const http = axios.create({ baseURL: '/api', timeout: 40000 })

http.interceptors.request.use((config) => {
  const token = localStorage.getItem('reader_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

http.interceptors.response.use(
  (res) => res.data,
  (err) => {
    if (err.response?.status === 401) {
      store.user = null
      localStorage.removeItem('reader_token')
      localStorage.removeItem('reader_user')
    }
    return Promise.reject(err)
  }
)

export const store = reactive({
  user: JSON.parse(localStorage.getItem('reader_user') || 'null'),
  toast: '',
  toastTimer: 0
})

export function toast(message) {
  store.toast = message
  clearTimeout(store.toastTimer)
  store.toastTimer = window.setTimeout(() => (store.toast = ''), 2200)
}

export function errorText(err) {
  const detail = err?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map((d) => d.msg).join('；')
  return '网络异常，请稍后重试'
}

export function setSession(data) {
  store.user = data.user
  localStorage.setItem('reader_token', data.access_token)
  localStorage.setItem('reader_user', JSON.stringify(data.user))
}

export function clearSession() {
  store.user = null
  localStorage.removeItem('reader_token')
  localStorage.removeItem('reader_user')
}

export default http
