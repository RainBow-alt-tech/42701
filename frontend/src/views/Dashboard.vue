<template>
  <div class="dashboard-page">
    <el-row :gutter="20" style="margin-bottom: 20px;">
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon" style="background: linear-gradient(135deg, #409eff, #66b1ff);">
            <el-icon><Document /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ stats.tasks?.total || 0 }}</div>
            <div class="stat-label">总任务数</div>
          </div>
          <div class="stat-footer">
            <span class="stat-badge" style="background: #ecf5ff; color: #409eff;">
              活跃: {{ stats.tasks?.active || 0 }}
            </span>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon" style="background: linear-gradient(135deg, #67c23a, #85ce61);">
            <el-icon><VideoPlay /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ stats.tasks?.total_runs || 0 }}</div>
            <div class="stat-label">总执行次数</div>
          </div>
          <div class="stat-footer">
            <span class="stat-badge" style="background: #f0f9eb; color: #67c23a;">
              成功: {{ stats.tasks?.success_runs || 0 }}
            </span>
            <span class="stat-badge" style="background: #fef0f0; color: #f56c6c; margin-left: 8px;">
              失败: {{ stats.tasks?.failed_runs || 0 }}
            </span>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon" style="background: linear-gradient(135deg, #e6a23c, #ebb563);">
            <el-icon><TrendCharts /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value" :style="{ color: successRateColor }">{{ stats.tasks?.success_rate || 0 }}%</div>
            <div class="stat-label">成功率</div>
          </div>
          <div class="stat-footer">
            <span class="stat-badge" style="background: #fdf6ec; color: #e6a23c;">
              今日执行: {{ stats.tasks?.today_runs || 0 }}
            </span>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon" style="background: linear-gradient(135deg, #909399, #a6a9ad);">
            <el-icon><Clock /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ stats.schedules?.total || 0 }}</div>
            <div class="stat-label">定时任务</div>
          </div>
          <div class="stat-footer">
            <span class="stat-badge" style="background: #f4f4f5; color: #909399;">
              活跃: {{ stats.schedules?.active || 0 }}
            </span>
            <span class="stat-badge" v-if="stats.alerts?.unacknowledged > 0" style="background: #fef0f0; color: #f56c6c; margin-left: 8px;">
              未处理告警: {{ stats.alerts?.unacknowledged || 0 }}
            </span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20">
      <el-col :span="16">
        <el-card class="chart-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">
                <el-icon><TrendCharts /></el-icon>
                任务执行趋势
              </span>
              <el-select v-model="trendDays" size="small" @change="loadTrendChart" style="width: 120px;">
                <el-option label="近7天" :value="7" />
                <el-option label="近14天" :value="14" />
                <el-option label="近30天" :value="30" />
              </el-select>
            </div>
          </template>
          <div ref="trendChartRef" class="chart-container" style="height: 350px;"></div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card class="chart-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">
                <el-icon><PieChart /></el-icon>
                任务状态分布
              </span>
            </div>
          </template>
          <div ref="statusChartRef" class="chart-container" style="height: 350px;"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="8">
        <el-card class="chart-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">
                <el-icon><DocumentAdd /></el-icon>
                日志级别分布
              </span>
            </div>
          </template>
          <div ref="logChartRef" class="chart-container" style="height: 300px;"></div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card class="chart-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">
                <el-icon><Warning /></el-icon>
                告警级别分布
              </span>
            </div>
          </template>
          <div ref="alertChartRef" class="chart-container" style="height: 300px;"></div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card class="chart-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">
                <el-icon><Timer /></el-icon>
                小时级执行分布
              </span>
              <el-select v-model="hourlyHours" size="small" @change="loadHourlyChart" style="width: 120px;">
                <el-option label="近24小时" :value="24" />
                <el-option label="近48小时" :value="48" />
                <el-option label="近7天" :value="168" />
              </el-select>
            </div>
          </template>
          <div ref="hourlyChartRef" class="chart-container" style="height: 300px;"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="16">
        <el-card class="list-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">
                <el-icon><Bell /></el-icon>
                最近失败任务
              </span>
              <el-button text size="small" type="primary" @click="goToTasks">查看全部</el-button>
            </div>
          </template>
          <el-table :data="recentFailedTasks" stripe v-loading="loadingFailed">
            <el-table-column prop="id" label="ID" width="80" />
            <el-table-column prop="task_name" label="任务名称" min-width="200" />
            <el-table-column prop="error_message" label="错误信息" min-width="300" show-overflow-tooltip>
              <template #default="{ row }">
                <span style="color: #f56c6c;">{{ row.error_message || '未知错误' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="duration_seconds" label="耗时(秒)" width="100">
              <template #default="{ row }">
                {{ row.duration_seconds || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="时间" width="180">
              <template #default="{ row }">
                {{ formatTime(row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="recentFailedTasks.length === 0" description="暂无失败任务" />
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card class="list-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">
                <el-icon><Trophy /></el-icon>
                高频任务排行
              </span>
            </div>
          </template>
          <div class="ranking-list">
            <div
              v-for="(task, index) in topTasks"
              :key="task.id"
              class="ranking-item"
            >
              <div class="ranking-index" :class="'rank-' + (index + 1)">
                {{ index + 1 }}
              </div>
              <div class="ranking-info">
                <div class="ranking-name">{{ task.name }}</div>
                <div class="ranking-detail">
                  执行 {{ task.usage_count }} 次 | 成功率 {{ task.success_rate }}%
                </div>
              </div>
              <div class="ranking-bar">
                <div
                  class="ranking-progress"
                  :style="{ width: (task.usage_count / maxUsageCount) * 100 + '%' }"
                ></div>
              </div>
            </div>
          </div>
          <el-empty v-if="topTasks.length === 0" description="暂无数据" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { statsApi, systemApi } from '@/api'
import {
  Document, VideoPlay, TrendCharts, Clock,
  PieChart, DocumentAdd, Warning, Timer,
  Bell, Trophy, Check
} from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import dayjs from 'dayjs'

const router = useRouter()
const loading = ref(false)
const loadingFailed = ref(false)

const stats = ref({
  tasks: {},
  schedules: {},
  alerts: {}
})
const recentFailedTasks = ref([])
const topTasks = ref([])

const trendDays = ref(7)
const hourlyHours = ref(24)

const trendChartRef = ref(null)
const statusChartRef = ref(null)
const logChartRef = ref(null)
const alertChartRef = ref(null)
const hourlyChartRef = ref(null)

let trendChart = null
let statusChart = null
let logChart = null
let alertChart = null
let hourlyChart = null

const maxUsageCount = computed(() => {
  if (topTasks.value.length === 0) return 1
  return Math.max(...topTasks.value.map(t => t.usage_count || 1))
})

const successRateColor = computed(() => {
  const rate = stats.value.tasks?.success_rate || 0
  if (rate >= 90) return '#67c23a'
  if (rate >= 70) return '#e6a23c'
  return '#f56c6c'
})

const formatTime = (time) => {
  if (!time) return '-'
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

const initCharts = async () => {
  await nextTick()
  
  if (trendChartRef.value) {
    trendChart = echarts.init(trendChartRef.value)
    window.addEventListener('resize', () => trendChart?.resize())
  }
  if (statusChartRef.value) {
    statusChart = echarts.init(statusChartRef.value)
    window.addEventListener('resize', () => statusChart?.resize())
  }
  if (logChartRef.value) {
    logChart = echarts.init(logChartRef.value)
    window.addEventListener('resize', () => logChart?.resize())
  }
  if (alertChartRef.value) {
    alertChart = echarts.init(alertChartRef.value)
    window.addEventListener('resize', () => alertChart?.resize())
  }
  if (hourlyChartRef.value) {
    hourlyChart = echarts.init(hourlyChartRef.value)
    window.addEventListener('resize', () => hourlyChart?.resize())
  }
}

const loadTrendChart = async () => {
  try {
    const res = await statsApi.getTaskRunsTrend(trendDays.value)
    const data = res.data || []
    
    const option = {
      tooltip: {
        trigger: 'axis',
        backgroundColor: 'rgba(255, 255, 255, 0.95)',
        borderColor: '#e4e7ed',
        borderWidth: 1,
        textStyle: { color: '#303133' },
        formatter: (params) => {
          let result = `<div style="font-weight: 600; margin-bottom: 8px;">${params[0].axisValue}</div>`
          params.forEach(p => {
            result += `<div style="display: flex; justify-content: space-between; margin: 4px 0;">
              <span style="color: ${p.color};"><span style="display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: ${p.color}; margin-right: 6px;"></span>${p.seriesName}</span>
              <span style="font-weight: 600; margin-left: 20px;">${p.value}</span>
            </div>`
          })
          return result
        }
      },
      legend: {
        data: ['总执行', '成功', '失败'],
        top: 0,
        right: 20
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '3%',
        top: '12%',
        containLabel: true
      },
      xAxis: {
        type: 'category',
        boundaryGap: false,
        data: data.map(d => d.date),
        axisLine: { lineStyle: { color: '#dcdfe6' } },
        axisLabel: { color: '#909399' }
      },
      yAxis: {
        type: 'value',
        axisLine: { lineStyle: { color: '#dcdfe6' } },
        axisLabel: { color: '#909399' },
        splitLine: { lineStyle: { color: '#f0f2f5' } }
      },
      series: [
        {
          name: '总执行',
          type: 'line',
          smooth: true,
          symbol: 'circle',
          symbolSize: 6,
          lineStyle: { width: 2, color: '#409eff' },
          itemStyle: { color: '#409eff' },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
              { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
            ])
          },
          data: data.map(d => d.total)
        },
        {
          name: '成功',
          type: 'line',
          smooth: true,
          symbol: 'circle',
          symbolSize: 6,
          lineStyle: { width: 2, color: '#67c23a' },
          itemStyle: { color: '#67c23a' },
          data: data.map(d => d.success)
        },
        {
          name: '失败',
          type: 'line',
          smooth: true,
          symbol: 'circle',
          symbolSize: 6,
          lineStyle: { width: 2, color: '#f56c6c' },
          itemStyle: { color: '#f56c6c' },
          data: data.map(d => d.failed)
        }
      ]
    }
    
    trendChart?.setOption(option, true)
  } catch (error) {
    console.error('加载趋势图失败:', error)
  }
}

const loadStatusChart = async () => {
  try {
    const res = await statsApi.getTaskStatusDistribution()
    const data = res.data || {}
    
    const statusMap = {
      pending: { name: '等待中', color: '#909399' },
      running: { name: '运行中', color: '#409eff' },
      success: { name: '成功', color: '#67c23a' },
      failed: { name: '失败', color: '#f56c6c' },
      cancelled: { name: '已取消', color: '#e6a23c' },
      timeout: { name: '超时', color: '#f56c6c' }
    }
    
    const pieData = Object.entries(data)
      .filter(([_, count]) => count > 0)
      .map(([status, count]) => ({
        name: statusMap[status]?.name || status,
        value: count,
        itemStyle: { color: statusMap[status]?.color || '#909399' }
      }))
    
    const option = {
      tooltip: {
        trigger: 'item',
        backgroundColor: 'rgba(255, 255, 255, 0.95)',
        borderColor: '#e4e7ed',
        formatter: '{b}: {c} ({d}%)'
      },
      legend: {
        type: 'scroll',
        orient: 'vertical',
        right: 10,
        top: 'center',
        itemWidth: 10,
        itemHeight: 10
      },
      series: [
        {
          type: 'pie',
          radius: ['40%', '70%'],
          center: ['35%', '50%'],
          avoidLabelOverlap: false,
          itemStyle: {
            borderRadius: 10,
            borderColor: '#fff',
            borderWidth: 2
          },
          label: {
            show: false
          },
          emphasis: {
            label: {
              show: true,
              fontSize: 14,
              fontWeight: 'bold'
            },
            itemStyle: {
              shadowBlur: 10,
              shadowOffsetX: 0,
              shadowColor: 'rgba(0, 0, 0, 0.3)'
            }
          },
          labelLine: {
            show: false
          },
          data: pieData
        }
      ]
    }
    
    statusChart?.setOption(option, true)
  } catch (error) {
    console.error('加载状态分布图失败:', error)
  }
}

const loadLogChart = async () => {
  try {
    const res = await statsApi.getLogLevelDistribution(24)
    const data = res.data || {}
    
    const levelMap = {
      debug: { name: '调试', color: '#909399' },
      info: { name: '信息', color: '#409eff' },
      warning: { name: '警告', color: '#e6a23c' },
      error: { name: '错误', color: '#f56c6c' },
      critical: { name: '严重', color: '#722ed1' }
    }
    
    const pieData = Object.entries(data)
      .filter(([_, count]) => count > 0)
      .map(([level, count]) => ({
        name: levelMap[level]?.name || level,
        value: count,
        itemStyle: { color: levelMap[level]?.color || '#909399' }
      }))
    
    const option = {
      tooltip: {
        trigger: 'item',
        backgroundColor: 'rgba(255, 255, 255, 0.95)',
        borderColor: '#e4e7ed',
        formatter: '{b}: {c} ({d}%)'
      },
      legend: {
        top: 'bottom',
        itemWidth: 10,
        itemHeight: 10
      },
      series: [
        {
          type: 'pie',
          radius: ['35%', '60%'],
          center: ['50%', '45%'],
          avoidLabelOverlap: false,
          itemStyle: {
            borderRadius: 8,
            borderColor: '#fff',
            borderWidth: 2
          },
          label: {
            show: true,
            position: 'outside',
            formatter: '{b}: {c}'
          },
          data: pieData
        }
      ]
    }
    
    logChart?.setOption(option, true)
  } catch (error) {
    console.error('加载日志级别图失败:', error)
  }
}

const loadAlertChart = async () => {
  try {
    const res = await statsApi.getAlertSeverityDistribution()
    const data = res.data || {}
    
    const severityMap = {
      low: { name: '低', color: '#909399' },
      medium: { name: '中', color: '#e6a23c' },
      high: { name: '高', color: '#f56c6c' },
      critical: { name: '严重', color: '#722ed1' }
    }
    
    const pieData = Object.entries(data)
      .filter(([_, count]) => count > 0)
      .map(([severity, count]) => ({
        name: severityMap[severity]?.name || severity,
        value: count,
        itemStyle: { color: severityMap[severity]?.color || '#909399' }
      }))
    
    if (pieData.length === 0) {
      pieData.push({
        name: '无告警',
        value: 1,
        itemStyle: { color: '#67c23a' }
      })
    }
    
    const option = {
      tooltip: {
        trigger: 'item',
        backgroundColor: 'rgba(255, 255, 255, 0.95)',
        borderColor: '#e4e7ed',
        formatter: '{b}: {c} ({d}%)'
      },
      legend: {
        top: 'bottom',
        itemWidth: 10,
        itemHeight: 10
      },
      series: [
        {
          type: 'pie',
          radius: ['35%', '60%'],
          center: ['50%', '45%'],
          avoidLabelOverlap: false,
          itemStyle: {
            borderRadius: 8,
            borderColor: '#fff',
            borderWidth: 2
          },
          label: {
            show: true,
            position: 'outside',
            formatter: '{b}: {c}'
          },
          data: pieData
        }
      ]
    }
    
    alertChart?.setOption(option, true)
  } catch (error) {
    console.error('加载告警级别图失败:', error)
  }
}

const loadHourlyChart = async () => {
  try {
    const res = await statsApi.getHourlyDistribution(hourlyHours.value)
    const data = res.data || []
    
    const option = {
      tooltip: {
        trigger: 'axis',
        backgroundColor: 'rgba(255, 255, 255, 0.95)',
        borderColor: '#e4e7ed'
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '15%',
        top: '10%',
        containLabel: true
      },
      xAxis: {
        type: 'category',
        data: data.map(d => d.hour.split(' ')[1]),
        axisLine: { lineStyle: { color: '#dcdfe6' } },
        axisLabel: {
          color: '#909399',
          rotate: 45,
          fontSize: 10
        }
      },
      yAxis: {
        type: 'value',
        axisLine: { lineStyle: { color: '#dcdfe6' } },
        axisLabel: { color: '#909399' },
        splitLine: { lineStyle: { color: '#f0f2f5' } }
      },
      series: [
        {
          name: '执行次数',
          type: 'bar',
          barWidth: '60%',
          itemStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: '#66b1ff' },
              { offset: 1, color: '#409eff' }
            ]),
            borderRadius: [4, 4, 0, 0]
          },
          data: data.map(d => d.total)
        }
      ]
    }
    
    hourlyChart?.setOption(option, true)
  } catch (error) {
    console.error('加载小时级分布图失败:', error)
  }
}

const loadRecentFailedTasks = async () => {
  loadingFailed.value = true
  try {
    const res = await statsApi.getRecentFailedTasks(10)
    recentFailedTasks.value = res.data || []
  } catch (error) {
    console.error('加载失败任务列表失败:', error)
  } finally {
    loadingFailed.value = false
  }
}

const loadTopTasks = async () => {
  try {
    const res = await statsApi.getTopTasks(10)
    topTasks.value = res.data || []
  } catch (error) {
    console.error('加载高频任务排行失败:', error)
  }
}

const loadDashboardStats = async () => {
  try {
    const res = await statsApi.getDashboard()
    stats.value = res.data || {}
  } catch (error) {
    console.error('加载仪表盘统计失败:', error)
  }
}

const goToTasks = () => {
  router.push('/tasks')
}

const loadAllData = async () => {
  loading.value = true
  try {
    await Promise.all([
      loadDashboardStats(),
      loadTrendChart(),
      loadStatusChart(),
      loadLogChart(),
      loadAlertChart(),
      loadHourlyChart(),
      loadRecentFailedTasks(),
      loadTopTasks()
    ])
  } catch (error) {
    console.error('加载数据失败:', error)
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  await initCharts()
  await loadAllData()
})

onUnmounted(() => {
  trendChart?.dispose()
  statusChart?.dispose()
  logChart?.dispose()
  alertChart?.dispose()
  hourlyChart?.dispose()
})
</script>

<style scoped>
.dashboard-page {
  padding: 0;
}

.stat-card {
  border: none;
  border-radius: 12px;
  overflow: hidden;
}

.stat-card :deep(.el-card__body) {
  padding: 20px;
  display: flex;
  align-items: center;
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: #fff;
}

.stat-content {
  margin-left: 16px;
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: 600;
  color: #303133;
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

.stat-footer {
  margin-top: 8px;
}

.stat-badge {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.chart-card {
  border: none;
  border-radius: 12px;
}

.chart-card :deep(.el-card__header) {
  padding: 16px 20px;
  border-bottom: 1px solid #f0f2f5;
}

.chart-card :deep(.el-card__body) {
  padding: 16px 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-weight: 600;
  font-size: 15px;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 6px;
}

.list-card {
  border: none;
  border-radius: 12px;
}

.list-card :deep(.el-card__header) {
  padding: 16px 20px;
  border-bottom: 1px solid #f0f2f5;
}

.list-card :deep(.el-card__body) {
  padding: 16px 20px;
}

.ranking-list {
  padding: 8px 0;
}

.ranking-item {
  display: flex;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid #f0f2f5;
}

.ranking-item:last-child {
  border-bottom: none;
}

.ranking-index {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  background: #f0f2f5;
  color: #909399;
  flex-shrink: 0;
}

.ranking-index.rank-1 {
  background: linear-gradient(135deg, #ffd700, #ffed4e);
  color: #8b6914;
}

.ranking-index.rank-2 {
  background: linear-gradient(135deg, #c0c0c0, #e8e8e8);
  color: #606266;
}

.ranking-index.rank-3 {
  background: linear-gradient(135deg, #cd7f32, #d4a574);
  color: #825319;
}

.ranking-info {
  flex: 1;
  margin-left: 12px;
  min-width: 0;
}

.ranking-name {
  font-weight: 500;
  color: #303133;
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ranking-detail {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.ranking-bar {
  width: 80px;
  height: 4px;
  background: #f0f2f5;
  border-radius: 2px;
  overflow: hidden;
  margin-left: 12px;
  flex-shrink: 0;
}

.ranking-progress {
  height: 100%;
  background: linear-gradient(90deg, #409eff, #66b1ff);
  border-radius: 2px;
  transition: width 0.3s;
}

.chart-container {
  width: 100%;
}
</style>
