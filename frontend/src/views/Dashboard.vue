<template>
  <div>
    <el-row :gutter="20" style="margin-bottom: 20px;">
      <el-col :span="6">
        <el-card class="dashboard-card">
          <div class="label">总任务数</div>
          <div class="count" style="color: #409eff;">{{ stats.tasks?.total || 0 }}</div>
          <div style="color: #67c23a; font-size: 12px;">
            活跃: {{ stats.tasks?.active || 0 }}
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="dashboard-card">
          <div class="label">总执行次数</div>
          <div class="count" style="color: #67c23a;">{{ stats.tasks?.total_runs || 0 }}</div>
          <div style="font-size: 12px;">
            <span style="color: #67c23a;">成功: {{ stats.tasks?.success_runs || 0 }}</span>
            <span style="color: #f56c6c; margin-left: 10px;">失败: {{ stats.tasks?.failed_runs || 0 }}</span>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="dashboard-card">
          <div class="label">成功率</div>
          <div class="count" :style="{ color: successRateColor }">{{ stats.tasks?.success_rate || 0 }}%</div>
          <div style="color: #409eff; font-size: 12px;">
            今日执行: {{ stats.tasks?.today_runs || 0 }}
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="dashboard-card">
          <div class="label">定时任务</div>
          <div class="count" style="color: #e6a23c;">{{ stats.schedules?.total || 0 }}</div>
          <div style="color: #67c23a; font-size: 12px;">
            活跃: {{ stats.schedules?.active || 0 }}
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20">
      <el-col :span="16">
        <el-card>
          <template #header>
            <span style="font-weight: bold; font-size: 16px;">最近执行记录</span>
            <el-button text size="small" style="float: right;" @click="goToTasks">
              查看全部
            </el-button>
          </template>
          <el-table :data="recentRuns" stripe style="width: 100%">
            <el-table-column prop="id" label="ID" width="80" />
            <el-table-column prop="task_name" label="任务名称" min-width="150" />
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)" size="small">
                  {{ getStatusText(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="trigger_type" label="触发方式" width="100">
              <template #default="{ row }">
                {{ getTriggerTypeText(row.trigger_type) }}
              </template>
            </el-table-column>
            <el-table-column prop="duration_seconds" label="耗时(秒)" width="100">
              <template #default="{ row }">
                {{ row.duration_seconds || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="180">
              <template #default="{ row }">
                {{ formatTime(row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card>
          <template #header>
            <span style="font-weight: bold; font-size: 16px;">系统状态</span>
          </template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="应用名称">
              {{ systemInfo.app_name }}
            </el-descriptions-item>
            <el-descriptions-item label="版本">
              <el-tag type="primary">{{ systemInfo.version }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="调试模式">
              <el-tag :type="systemInfo.debug ? 'warning' : 'success'">
                {{ systemInfo.debug ? '开启' : '关闭' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="脚本总数">
              {{ stats.scripts?.total || 0 }}
            </el-descriptions-item>
            <el-descriptions-item label="工作流总数">
              {{ stats.workflows?.total || 0 }}
            </el-descriptions-item>
            <el-descriptions-item label="日志总数">
              {{ stats.logs?.total || 0 }}
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { systemApi } from '@/api'
import dayjs from 'dayjs'

const router = useRouter()
const stats = ref({})
const recentRuns = ref([])
const systemInfo = ref({
  app_name: 'PyFlow',
  version: '1.0.0',
  debug: true
})

const successRateColor = computed(() => {
  const rate = stats.value.tasks?.success_rate || 0
  if (rate >= 90) return '#67c23a'
  if (rate >= 70) return '#e6a23c'
  return '#f56c6c'
})

const getStatusType = (status) => {
  const types = {
    pending: 'info',
    running: 'primary',
    success: 'success',
    failed: 'danger',
    cancelled: 'warning',
    timeout: 'danger'
  }
  return types[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    pending: '等待中',
    running: '运行中',
    success: '成功',
    failed: '失败',
    cancelled: '已取消',
    timeout: '超时'
  }
  return texts[status] || status
}

const getTriggerTypeText = (type) => {
  const texts = {
    manual: '手动',
    scheduled: '定时',
    workflow: '工作流',
    api: 'API'
  }
  return texts[type] || type
}

const formatTime = (time) => {
  if (!time) return '-'
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

const loadData = async () => {
  try {
    const [statsRes, runsRes] = await Promise.all([
      systemApi.getStats(),
      systemApi.getRecentRuns(10)
    ])
    stats.value = statsRes.data
    recentRuns.value = runsRes.data
  } catch (error) {
    ElMessage.error('加载数据失败')
  }
}

const goToTasks = () => {
  router.push('/tasks')
}

onMounted(() => {
  loadData()
})
</script>
