<template>
  <div>
    <el-card style="margin-bottom: 20px;">
      <el-descriptions :column="3" border>
        <el-descriptions-item label="任务名称">
          {{ task.name }}
        </el-descriptions-item>
        <el-descriptions-item label="任务类型">
          <el-tag size="small">{{ getTaskTypeText(task.task_type) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="task.is_active ? 'success' : 'info'" size="small">
            {{ task.is_active ? '活跃' : '禁用' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="超时时间">
          {{ task.timeout }} 秒
        </el-descriptions-item>
        <el-descriptions-item label="重试次数">
          <el-tag v-if="task.max_retries > 0" type="warning" size="small">
            最多 {{ task.max_retries }} 次
          </el-tag>
          <el-tag v-else type="info" size="small">不重试</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ formatTime(task.created_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="描述" :span="3">
          {{ task.description || '暂无描述' }}
        </el-descriptions-item>
        <template v-if="task.max_retries > 0 && task.config">
          <el-descriptions-item label="初始延迟">
            {{ task.config.retry_initial_delay || 1.0 }} 秒
          </el-descriptions-item>
          <el-descriptions-item label="最大延迟">
            {{ task.config.retry_max_delay || 60.0 }} 秒
          </el-descriptions-item>
          <el-descriptions-item label="退避因子">
            {{ task.config.retry_backoff_factor || 2.0 }}
          </el-descriptions-item>
          <el-descriptions-item label="启用抖动">
            <el-tag :type="task.config.retry_jitter !== false ? 'success' : 'info'" size="small">
              {{ task.config.retry_jitter !== false ? '是' : '否' }}
            </el-tag>
          </el-descriptions-item>
        </template>
      </el-descriptions>
      <div style="margin-top: 15px;">
        <el-button type="primary" @click="runTask">
          <el-icon><VideoPlay /></el-icon>
          执行任务
        </el-button>
        <el-button @click="editTask">
          <el-icon><Edit /></el-icon>
          编辑任务
        </el-button>
      </div>
    </el-card>

    <el-tabs v-model="activeTab">
      <el-tab-pane label="任务步骤" name="steps">
        <el-card>
          <el-table :data="task.steps || []" stripe>
            <el-table-column prop="step_order" label="步骤顺序" width="100" />
            <el-table-column prop="name" label="步骤名称" min-width="150" />
            <el-table-column prop="step_type" label="步骤类型" width="120">
              <template #default="{ row }">
                <el-tag size="small">{{ getStepTypeText(row.step_type) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="condition" label="执行条件" min-width="200" show-overflow-tooltip />
            <el-table-column prop="error_handling" label="错误处理" width="120">
              <template #default="{ row }">
                <el-tag size="small" :type="row.error_handling === 'stop' ? 'danger' : 'warning'">
                  {{ getErrorHandlingText(row.error_handling) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="180">
              <template #default="{ row }">
                {{ formatTime(row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!task.steps || task.steps.length === 0" description="暂无步骤" />
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="执行记录" name="runs">
        <el-card>
          <el-table :data="taskRuns" stripe v-loading="loadingRuns">
            <el-table-column prop="id" label="ID" width="80" />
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
            <el-table-column prop="retry_count" label="重试次数" width="100">
              <template #default="{ row }">
                <el-tag v-if="row.retry_count > 0" type="warning" size="small">
                  {{ row.retry_count }} 次
                </el-tag>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column prop="duration_seconds" label="耗时(秒)" width="100">
              <template #default="{ row }">
                {{ row.duration_seconds || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="error_message" label="错误信息" min-width="200" show-overflow-tooltip>
              <template #default="{ row }">
                <span style="color: #f56c6c;">{{ row.error_message || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="180">
              <template #default="{ row }">
                {{ formatTime(row.created_at) }}
              </template>
            </el-table-column>
            <el-table-column label="操作" width="150">
              <template #default="{ row }">
                <el-button type="primary" text size="small" @click="viewRunLogs(row)">
                  查看日志
                </el-button>
                <el-button
                  v-if="row.status === 'pending' || row.status === 'running'"
                  type="danger"
                  text
                  size="small"
                  @click="cancelRun(row)"
                >
                  取消
                </el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-pagination
            v-model:current-page="runsPagination.page"
            v-model:page-size="runsPagination.page_size"
            :page-sizes="[10, 20, 50]"
            :total="runsPagination.total"
            layout="total, sizes, prev, pager, next"
            style="margin-top: 20px; text-align: right;"
            @size-change="loadTaskRuns"
            @current-change="loadTaskRuns"
          />
        </el-card>
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="runDialogVisible" title="执行任务" width="500px">
      <el-form label-width="100px">
        <el-form-item label="输入参数">
          <el-input
            v-model="runParams"
            type="textarea"
            placeholder='{"key": "value"}'
            :rows="5"
          />
          <div style="color: #909399; font-size: 12px; margin-top: 5px;">
            请输入 JSON 格式的参数
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="runDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmRun" :loading="running">执行</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="logsDialogVisible" title="执行日志" width="800px">
      <el-table :data="runLogs" stripe max-height="500">
        <el-table-column prop="timestamp" label="时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.timestamp) }}
          </template>
        </el-table-column>
        <el-table-column prop="level" label="级别" width="80">
          <template #default="{ row }">
            <el-tag :type="getLogLevelType(row.level)" size="small">
              {{ row.level.toUpperCase() }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="step_name" label="步骤" width="120">
          <template #default="{ row }">
            {{ row.step_name || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="message" label="消息" min-width="300" show-overflow-tooltip />
      </el-table>
      <el-empty v-if="runLogs.length === 0" description="暂无日志" />
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { taskApi, logApi } from '@/api'
import dayjs from 'dayjs'

const route = useRoute()
const router = useRouter()
const taskId = computed(() => parseInt(route.params.id))

const activeTab = ref('steps')
const task = ref({})
const taskRuns = ref([])
const loadingRuns = ref(false)
const runDialogVisible = ref(false)
const logsDialogVisible = ref(false)
const running = ref(false)
const runParams = ref('')
const runLogs = ref([])
const selectedRun = ref(null)

const runsPagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const getTaskTypeText = (type) => {
  const texts = {
    script: '脚本任务',
    http_request: 'HTTP请求',
    workflow: '工作流',
    scheduled: '定时任务'
  }
  return texts[type] || type
}

const getStepTypeText = (type) => {
  const texts = {
    script: '脚本执行',
    http_request: 'HTTP请求',
    data_transform: '数据转换',
    condition: '条件判断',
    delay: '延迟等待'
  }
  return texts[type] || type
}

const getErrorHandlingText = (type) => {
  const texts = {
    stop: '停止执行',
    continue: '继续执行',
    retry: '重试'
  }
  return texts[type] || type
}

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

const loadTask = async () => {
  try {
    const res = await taskApi.get(taskId.value)
    task.value = res.data
  } catch (error) {
    ElMessage.error('加载任务详情失败')
  }
}

const loadTaskRuns = async () => {
  loadingRuns.value = true
  try {
    const res = await taskApi.getRuns(taskId.value, {
      page: runsPagination.page,
      page_size: runsPagination.page_size
    })
    taskRuns.value = res.data.items
    runsPagination.total = res.data.total
  } catch (error) {
    ElMessage.error('加载执行记录失败')
  } finally {
    loadingRuns.value = false
  }
}

const runTask = () => {
  runParams.value = ''
  runDialogVisible.value = true
}

const confirmRun = async () => {
  let params = {}
  if (runParams.value.trim()) {
    try {
      params = JSON.parse(runParams.value)
    } catch (e) {
      ElMessage.error('参数格式错误，请输入有效的 JSON')
      return
    }
  }

  running.value = true
  try {
    await taskApi.run(taskId.value, { input_params: params })
    ElMessage.success('任务已提交执行')
    runDialogVisible.value = false
    activeTab.value = 'runs'
    loadTaskRuns()
  } catch (error) {
    ElMessage.error('提交任务失败')
  } finally {
    running.value = false
  }
}

const viewRunLogs = async (row) => {
  selectedRun.value = row
  runLogs.value = []
  
  try {
    const res = await logApi.getByTaskRun(row.id)
    runLogs.value = res.data || []
  } catch (error) {
    ElMessage.error('加载日志失败')
  }
  
  logsDialogVisible.value = true
}

const cancelRun = async (row) => {
  try {
    await ElMessageBox.confirm('确定要取消该任务吗？', '提示', { type: 'warning' })
    await taskApi.cancelRun(row.id)
    ElMessage.success('任务已取消')
    loadTaskRuns()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('取消任务失败')
    }
  }
}

const editTask = () => {
  router.push('/tasks')
}

watch(activeTab, (newTab) => {
  if (newTab === 'runs' && taskRuns.value.length === 0) {
    loadTaskRuns()
  }
})

onMounted(() => {
  loadTask()
})
</script>
