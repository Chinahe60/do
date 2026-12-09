<template>
  <div class="dash">
    <div class="hero">
      <div>
        <div class="hero-title">馆藏运营总览</div>
        <div class="hero-sub">今天已办理 {{ overview.borrow_today }} 次借阅，{{ overview.overdue_count }} 本图书处于逾期状态</div>
      </div>
      <div class="hero-date">{{ today }}</div>
    </div>

    <div class="cards">
      <div class="stat">
        <div class="stat-label">馆藏总册数</div>
        <div class="stat-value">{{ overview.book_total }}</div>
        <div class="stat-foot">{{ overview.book_titles }} 种图书 · {{ overview.category_total }} 个分类</div>
      </div>
      <div class="stat">
        <div class="stat-label">当前在借</div>
        <div class="stat-value">{{ overview.borrow_active }}</div>
        <div class="stat-foot">本月累计借阅 {{ overview.borrow_month }} 次</div>
      </div>
      <div class="stat warning">
        <div class="stat-label">逾期未还</div>
        <div class="stat-value">{{ overview.overdue_count }}</div>
        <div class="stat-foot">需提醒读者尽快归还</div>
      </div>
      <div class="stat">
        <div class="stat-label">电子书 / 收藏</div>
        <div class="stat-value">{{ overview.ebook_total }}<span class="unit">本</span></div>
        <div class="stat-foot">读者收藏 {{ overview.favorite_total }} 次 · 注册读者 {{ overview.user_total }} 人</div>
      </div>
    </div>

    <div class="grid">
      <div class="page-card chart-card">
        <div class="card-head">
          <div>
            <div class="card-title">近 7 日借阅趋势</div>
            <div class="card-sub">每日新生成借阅记录数量</div>
          </div>
          <span class="tag">借阅量</span>
        </div>
        <div ref="trendRef" class="chart"></div>
      </div>

      <div class="page-card chart-card">
        <div class="card-head">
          <div>
            <div class="card-title">馆藏分类分布</div>
            <div class="card-sub">按一级分类汇总册数</div>
          </div>
        </div>
        <div ref="pieRef" class="chart"></div>
      </div>
    </div>

    <div class="grid second">
      <div class="page-card">
        <div class="card-head">
          <div>
            <div class="card-title">热门借阅榜</div>
            <div class="card-sub">按累计借阅次数排序</div>
          </div>
        </div>
        <div class="rank">
          <div v-for="(book, i) in topBooks" :key="book.id" class="rank-row">
            <span class="no" :class="{ top: i < 3 }">{{ i + 1 }}</span>
            <div class="rank-main">
              <div class="rank-title">{{ book.title }}</div>
              <div class="rank-author">{{ book.author }}</div>
            </div>
            <div class="rank-count">{{ book.count }} 次</div>
          </div>
        </div>
      </div>

      <div class="page-card">
        <div class="card-head">
          <div>
            <div class="card-title">最近操作</div>
            <div class="card-sub">关键管理动作可追溯</div>
          </div>
        </div>
        <div class="logs">
          <div v-for="log in logs" :key="log.id" class="log-row">
            <div class="log-dot"></div>
            <div class="log-main">
              <div class="log-action">{{ log.action }} · {{ log.target }}</div>
              <div class="log-meta">{{ log.operator }}　{{ log.create_time?.replace('T', ' ').slice(0, 16) }}</div>
            </div>
          </div>
          <div v-if="!logs.length" class="empty">暂无操作记录</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import * as echarts from 'echarts'
import http from '../api'

const overview = reactive({
  book_total: 0, book_titles: 0, category_total: 0, user_total: 0,
  borrow_active: 0, borrow_today: 0, borrow_month: 0, overdue_count: 0,
  ebook_total: 0, favorite_total: 0
})
const topBooks = ref([])
const logs = ref([])
const trendRef = ref(null)
const pieRef = ref(null)
const today = new Date().toLocaleDateString('zh-CN', { year: 'numeric', month: 'long', day: 'numeric', weekday: 'long' })
let trendChart = null
let pieChart = null

function drawTrend(points) {
  if (!trendRef.value) return
  trendChart = trendChart || echarts.init(trendRef.value)
  trendChart.setOption({
    grid: { left: 12, right: 18, top: 24, bottom: 8, containLabel: true },
    tooltip: { trigger: 'axis' },
    xAxis: {
      type: 'category',
      data: points.map((p) => p.date),
      axisLine: { lineStyle: { color: '#d9d6cc' } },
      axisLabel: { color: '#8b918a' }
    },
    yAxis: {
      type: 'value',
      splitLine: { lineStyle: { color: '#eeece5' } },
      axisLabel: { color: '#8b918a' }
    },
    series: [
      {
        type: 'line',
        smooth: true,
        symbolSize: 7,
        data: points.map((p) => p.count),
        lineStyle: { width: 3, color: '#2f6b55' },
        itemStyle: { color: '#2f6b55' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(47,107,85,0.24)' },
            { offset: 1, color: 'rgba(47,107,85,0.02)' }
          ])
        }
      }
    ]
  })
}

function drawPie(rows) {
  if (!pieRef.value) return
  pieChart = pieChart || echarts.init(pieRef.value)
  pieChart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}<br/>{c} 册（{d}%）' },
    legend: { orient: 'vertical', right: 2, top: 'middle', textStyle: { color: '#6f756e', fontSize: 11 }, itemWidth: 7, itemHeight: 7, itemGap: 8 },
    color: ['#2f6b55', '#6d9583', '#c19a4b', '#8aa39a', '#a8b8a3', '#d8c9a3', '#4f7a68', '#b7c9be', '#9c8a66', '#7f8f7d'],
    series: [
      {
        type: 'pie',
        radius: ['34%', '55%'],
        center: ['31%', '52%'],
        itemStyle: { borderColor: '#fff', borderWidth: 3, borderRadius: 6 },
        label: { show: false },
        data: rows.map((r) => ({ name: r.name, value: r.value }))
      }
    ]
  })
}

async function load() {
  const [ov, trend, cats, tops, ops] = await Promise.all([
    http.get('/admin/stats/overview'),
    http.get('/admin/stats/trend', { params: { days: 7 } }),
    http.get('/admin/stats/categories'),
    http.get('/admin/stats/top-books', { params: { limit: 8 } }),
    http.get('/admin/logs', { params: { limit: 8 } })
  ])
  Object.assign(overview, ov)
  topBooks.value = tops
  logs.value = ops
  drawTrend(trend)
  drawPie(cats)
}

function resize() {
  trendChart?.resize()
  pieChart?.resize()
}

onMounted(() => {
  load()
  window.addEventListener('resize', resize)
})

onBeforeUnmount(() => window.removeEventListener('resize', resize))
</script>

<style scoped>
.hero { display: flex; justify-content: space-between; align-items: flex-end; margin-bottom: 20px; }
.hero-title { font-size: 24px; font-weight: 700; letter-spacing: 1px; }
.hero-sub { color: #8b918a; font-size: 13px; margin-top: 8px; }
.hero-date { color: #9aa098; font-size: 12px; letter-spacing: 1px; }

.cards { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 16px; }

.stat {
  background: #fff;
  border: 1px solid var(--line);
  border-radius: 18px;
  padding: 20px 22px;
  position: relative;
  overflow: hidden;
}

.stat::after {
  content: '';
  position: absolute;
  right: -40px;
  top: -40px;
  width: 110px;
  height: 110px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(47, 107, 85, 0.08), transparent 70%);
}

.stat.warning::after { background: radial-gradient(circle, rgba(193, 87, 55, 0.1), transparent 70%); }

.stat-label { font-size: 12px; color: #8b918a; letter-spacing: 1px; }
.stat-value { font-size: 34px; font-weight: 700; margin: 10px 0 6px; letter-spacing: 1px; }
.stat-value .unit { font-size: 14px; font-weight: 400; margin-left: 4px; color: #8b918a; }
.stat-foot { font-size: 12px; color: #a3a89f; }

.grid { display: grid; grid-template-columns: 1.5fr 1fr; gap: 16px; }
.grid.second { grid-template-columns: 1fr 1fr; margin-top: 16px; }

.card-head { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 8px; }
.card-title { font-size: 16px; font-weight: 600; }
.card-sub { font-size: 12px; color: #9aa098; margin-top: 4px; }
.tag {
  font-size: 11px;
  color: var(--green);
  background: var(--green-soft);
  padding: 4px 10px;
  border-radius: 999px;
}

.chart { height: 268px; width: 100%; }

.rank { display: flex; flex-direction: column; gap: 2px; margin-top: 6px; }
.rank-row { display: flex; align-items: center; gap: 12px; padding: 9px 2px; border-bottom: 1px dashed #eeece5; }
.no {
  width: 22px; height: 22px; border-radius: 6px; display: grid; place-items: center;
  font-size: 12px; color: #a3a89f; background: #f4f2ec;
}
.no.top { background: #f4ead3; color: #9b7a31; font-weight: 700; }
.rank-main { flex: 1; min-width: 0; }
.rank-title { font-size: 13.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.rank-author { font-size: 11px; color: #a3a89f; margin-top: 2px; }
.rank-count { font-size: 12px; color: #6f756e; }

.logs { display: flex; flex-direction: column; gap: 10px; margin-top: 8px; }
.log-row { display: flex; gap: 10px; align-items: flex-start; }
.log-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--green); margin-top: 6px; flex-shrink: 0; }
.log-action { font-size: 13px; }
.log-meta { font-size: 11px; color: #a3a89f; margin-top: 3px; }
.empty { color: #a3a89f; font-size: 13px; padding: 20px 0; text-align: center; }
</style>
