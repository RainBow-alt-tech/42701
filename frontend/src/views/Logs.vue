<template>
  <div>
    <el-card style="margin-bottom: 20px;">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="任务执行ID">
          <el-input-number v-model="searchForm.task_run_id" :min="1" :clearable="true" style="width: 150px;" />
        </el-form-item>
        <el-form-item label="工作流执行ID">
          <el-input-number v-model="searchForm.workflow_run_id" :min="1" :clearable="true" style="width: 180px;" />
        </el-form-item>
        <el-form-item label="日志级别">
          <el-select v-model="searchForm.level" placeholder="全部" clearable style="width: 120px;">
            <el-option label="DEBUG" value="debug" />
            <el-option label="INFO" value="info" />
            <el-option label="WARNING" value="warning" />
            <el-option label="ERROR" value="error" />
            <el-option label="CRITICAL" value="critical" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="searchForm.keyword" placeholder="搜索消息内容" clearable style="width: 200px;" />
        </el-form-item>
        <el-form-item label="时间范围">
          <el-date-picker
            v-model="searchForm.timeRange"
            type="datetimerange"
            range-separator="至"
            start-placeholder="开始时间"
            end-placeholder="结束时间"
            style="width: 380px;"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
        <el-form-item style="float: right;">
          <el-button type="danger" @click="showCleanDialog">
            <el-icon><Delete /></el-icon>
            清理旧日志
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card>
      <el-table :data="logs" stripe v-loading="loading" max-height="600">
        <el-table-column prop="timestamp" label="时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.timestamp) }}
          </template>
        </el-table-column>
        <el-table-column prop="level" label="级别" width="100">
          <template #default="{ row }">
            <el-tag :type="getLogLevelType(row.level)" size="small">
              {{ row.level.toUpperCase() }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="task_run_id" label="任务执行ID" width="120">
          <template #default="{ row }">
            {{ row.task_run_id || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="workflow_run_id" label="工作流执行ID" width="140">
          <template #default="{ row }">
            {{ row.workflow_run_id || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="step_name" label="步骤名称" width="150">
          <template #default="{ row }">
            {{ row.step_name || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="message" label="消息" min-width="300" show-overflow-tooltip />
        <el-table-column prop="details" label="详情" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.details" style="color: #909399;">{{ row.details }}</span>
            <span v-else>-</span>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :page-sizes="[20, 50, 100, 200]"
        :total="pagination.total"
        layout="total, sizes, prev, pager, next, jumper"
        style="margin-top: 20px; text-align: right;"
        @size-change="loadLogs"
        @current-change="loadLogs"
      />
    </el-card>

    <el-dialog v-model="cleanDialogVisible" title="清理旧日志" width="400px">
      <el-form label-width="120px">
        <el-form-item label="保留天数">
          <el-input-number v-model="cleanDays" :min="1" :max="365" />
          <span style="color: #909399; font-size: 12px; margin-left: 10px;">天</span>
        </el-form-item>
        <el-form-item>
          <div style="color: #f56c6c; font-size: 13px;">
            <el-icon><Warning /></el-icon>
            此操作将删除指定天数之前的所有日志，删除后不可恢复！
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="cleanDialogVisible = false">取消</el-button>
        <el-button type="danger" @click="confirmClean" :loading="cleaning">确认删除</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { logApi } from '@/api'
import dayjs from 'dayjs'

const loading = ref(false)
const cleaning = ref(false)
const logs = ref([])
const cleanDialogVisible = ref(false)
const cleanDays = ref(30)

const searchForm = reactive({
  task_run_id: null,
  workflow_run_id: null,
  level: '',
  keyword: '',
  timeRange: null
})

const pagination = reactive({
  page: 1,
  page_size: 50,
  total: 0
})

const getLogLevelType = (level) => {
  const types = {
    debug: 'info',
    info: 'primary',
    warning: 'warning',
    error: 'danger',
    critical: 'danger'
  }
  return types[level] || 'info'
}

const formatTime = (time) => {
  if (!time) return '-'
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

const loadLogs = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size,
      ...searchForm
    }
    
    if (params.task_run_id === null) delete params.task_run_id
    if (params.workflow_run_id === null) delete params.workflow_run_id
    if (!params.level) delete params.level
    if (!params.keyword) delete params.keyword
    
    if (params.timeRange && params.timeRange.length === 2) {
      params.start_time = params.timeRange[0].toISOString()
      params.end_time = params.timeRange[1].toISOString()
    }
    delete params.timeRange

    const res = await logApi.list(params)
    logs.value = res.data.items
    pagination.total = res.data.total
  } catch (error) {
    ElMessage.error('加载日志列表失败')
  } finally {
    loading.value = false
  }
}

const search = () => {
  pagination.page = 1
  loadLogs()
}

const resetSearch = () => {
  searchForm.task_run_id = null
  searchForm.workflow_run_id = null
  searchForm.level = ''
  searchForm.keyword = ''
  searchForm.timeRange = null
  pagination.page = 1
  loadLogs()
}

const showCleanDialog = () => {
  cleanDays.value = 30
  cleanDialogVisible.value = true
}

const confirmClean = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要删除 ${cleanDays.value} 天前的所有日志吗？`,
      '提示',
      { type: 'warning' }
    )
    
    cleaning.value = true
    const res = await logApi.clean(cleanDays.value)
    ElMessage.success(`已删除 ${res.data} 条日志`)
    cleanDialogVisible.value = false
    loadLogs()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('清理失败')
    }
  } finally {
    cleaning.value = false
  }
}

onMounted(() => {
  loadLogs()
})
</script>
