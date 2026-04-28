<template>
  <div>
    <el-card style="margin-bottom: 20px;">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="关键词">
          <el-input v-model="searchForm.keyword" placeholder="搜索任务名称/描述" clearable style="width: 200px;" />
        </el-form-item>
        <el-form-item label="任务类型">
          <el-select v-model="searchForm.task_type" placeholder="全部" clearable style="width: 150px;">
            <el-option label="脚本任务" value="script" />
            <el-option label="HTTP请求" value="http_request" />
            <el-option label="工作流" value="workflow" />
            <el-option label="定时任务" value="scheduled" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.is_active" placeholder="全部" clearable style="width: 120px;">
            <el-option label="活跃" :value="true" />
            <el-option label="禁用" :value="false" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
        <el-form-item style="float: right;">
          <el-button type="primary" @click="showCreateDialog">
            <el-icon><Plus /></el-icon>
            新建任务
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card>
      <el-table :data="tasks" stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="任务名称" min-width="200">
          <template #default="{ row }">
            <router-link :to="'/tasks/' + row.id" style="text-decoration: none; color: #409eff;">
              {{ row.name }}
            </router-link>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="task_type" label="类型" width="120">
          <template #default="{ row }">
            <el-tag size="small">{{ getTaskTypeText(row.task_type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="is_active" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
              {{ row.is_active ? '活跃' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="timeout" label="超时时间" width="100">
          <template #default="{ row }">
            {{ row.timeout }}秒
          </template>
        </el-table-column>
        <el-table-column prop="max_retries" label="重试次数" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.max_retries > 0" type="warning" size="small">
              最多 {{ row.max_retries }} 次
            </el-tag>
            <el-tag v-else type="info" size="small">不重试</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text size="small" @click="runTask(row)">
              执行
            </el-button>
            <el-button type="primary" text size="small" @click="editTask(row)">
              编辑
            </el-button>
            <el-button type="danger" text size="small" @click="deleteTask(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :page-sizes="[10, 20, 50, 100]"
        :total="pagination.total"
        layout="total, sizes, prev, pager, next, jumper"
        style="margin-top: 20px; text-align: right;"
        @size-change="loadTasks"
        @current-change="loadTasks"
      />
    </el-card>

    <el-dialog v-model="createDialogVisible" :title="isEdit ? '编辑任务' : '新建任务'" width="650px">
      <el-form :model="taskForm" :rules="taskRules" ref="taskFormRef" label-width="120px">
        <el-divider content-position="left">基本信息</el-divider>
        <el-form-item label="任务名称" prop="name">
          <el-input v-model="taskForm.name" placeholder="请输入任务名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="taskForm.description" type="textarea" placeholder="请输入任务描述" :rows="2" />
        </el-form-item>
        <el-form-item label="任务类型" prop="task_type">
          <el-select v-model="taskForm.task_type" placeholder="请选择任务类型" style="width: 100%;">
            <el-option label="脚本任务" value="script" />
            <el-option label="HTTP请求" value="http_request" />
            <el-option label="工作流" value="workflow" />
            <el-option label="定时任务" value="scheduled" />
          </el-select>
        </el-form-item>
        <el-form-item label="超时时间">
          <el-input-number v-model="taskForm.timeout" :min="1" :max="86400" style="width: 100%;" />
          <span style="color: #909399; font-size: 12px;">单位：秒</span>
        </el-form-item>

        <el-divider content-position="left">失败重试策略</el-divider>
        <el-form-item label="最大重试次数">
          <el-input-number v-model="taskForm.max_retries" :min="0" :max="10" style="width: 100%;" />
          <span style="color: #909399; font-size: 12px;">设置为 0 表示不重试</span>
        </el-form-item>
        <el-form-item label="初始延迟(秒)" v-if="taskForm.max_retries > 0">
          <el-input-number
            v-model="taskForm.retry_config.retry_initial_delay"
            :min="0.1"
            :max="60"
            :step="0.5"
            style="width: 100%;"
          />
          <span style="color: #909399; font-size: 12px;">第一次重试前等待的时间</span>
        </el-form-item>
        <el-form-item label="最大延迟(秒)" v-if="taskForm.max_retries > 0">
          <el-input-number
            v-model="taskForm.retry_config.retry_max_delay"
            :min="1"
            :max="3600"
            style="width: 100%;"
          />
          <span style="color: #909399; font-size: 12px;">重试等待时间的上限</span>
        </el-form-item>
        <el-form-item label="退避因子" v-if="taskForm.max_retries > 0">
          <el-input-number
            v-model="taskForm.retry_config.retry_backoff_factor"
            :min="1.1"
            :max="10"
            :step="0.1"
            style="width: 100%;"
          />
          <span style="color: #909399; font-size: 12px;">每次重试延迟的倍数（建议 2.0）</span>
        </el-form-item>
        <el-form-item label="启用抖动" v-if="taskForm.max_retries > 0">
          <el-switch v-model="taskForm.retry_config.retry_jitter" />
          <span style="color: #909399; font-size: 12px; margin-left: 8px;">
            为延迟添加随机值，避免惊群效应
          </span>
        </el-form-item>

        <el-divider content-position="left">其他设置</el-divider>
        <el-form-item label="是否启用">
          <el-switch v-model="taskForm.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveTask" :loading="saving">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="runDialogVisible" title="执行任务" width="500px">
      <el-form label-width="100px">
        <el-form-item label="任务名称">
          <el-input :value="selectedTask?.name" disabled />
        </el-form-item>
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
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { taskApi } from '@/api'
import dayjs from 'dayjs'

const router = useRouter()
const loading = ref(false)
const saving = ref(false)
const running = ref(false)
const tasks = ref([])
const createDialogVisible = ref(false)
const runDialogVisible = ref(false)
const isEdit = ref(false)
const selectedTask = ref(null)
const runParams = ref('')
const taskFormRef = ref(null)

const searchForm = reactive({
  keyword: '',
  task_type: '',
  is_active: null
})

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const taskForm = reactive({
  name: '',
  description: '',
  task_type: 'script',
  is_active: true,
  timeout: 3600,
  max_retries: 3,
  retry_config: {
    retry_initial_delay: 1.0,
    retry_max_delay: 60.0,
    retry_backoff_factor: 2.0,
    retry_jitter: true
  },
  config: null
})

const taskRules = {
  name: [{ required: true, message: '请输入任务名称', trigger: 'blur' }],
  task_type: [{ required: true, message: '请选择任务类型', trigger: 'change' }]
}

const getTaskTypeText = (type) => {
  const texts = {
    script: '脚本任务',
    http_request: 'HTTP请求',
    workflow: '工作流',
    scheduled: '定时任务'
  }
  return texts[type] || type
}

const formatTime = (time) => {
  if (!time) return '-'
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

const loadTasks = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size,
      ...searchForm
    }
    if (params.is_active === null) delete params.is_active
    if (!params.keyword) delete params.keyword
    if (!params.task_type) delete params.task_type

    const res = await taskApi.list(params)
    tasks.value = res.data.items
    pagination.total = res.data.total
  } catch (error) {
    ElMessage.error('加载任务列表失败')
  } finally {
    loading.value = false
  }
}

const search = () => {
  pagination.page = 1
  loadTasks()
}

const resetSearch = () => {
  searchForm.keyword = ''
  searchForm.task_type = ''
  searchForm.is_active = null
  pagination.page = 1
  loadTasks()
}

const showCreateDialog = () => {
  isEdit.value = false
  Object.assign(taskForm, {
    name: '',
    description: '',
    task_type: 'script',
    is_active: true,
    timeout: 3600,
    max_retries: 3,
    retry_config: {
      retry_initial_delay: 1.0,
      retry_max_delay: 60.0,
      retry_backoff_factor: 2.0,
      retry_jitter: true
    },
    config: null
  })
  createDialogVisible.value = true
}

const editTask = (row) => {
  isEdit.value = true
  selectedTask.value = row
  
  const existingConfig = row.config || {}
  
  Object.assign(taskForm, {
    name: row.name,
    description: row.description || '',
    task_type: row.task_type,
    is_active: row.is_active,
    timeout: row.timeout,
    max_retries: row.max_retries,
    retry_config: {
      retry_initial_delay: existingConfig.retry_initial_delay || 1.0,
      retry_max_delay: existingConfig.retry_max_delay || 60.0,
      retry_backoff_factor: existingConfig.retry_backoff_factor || 2.0,
      retry_jitter: existingConfig.retry_jitter !== false
    },
    config: existingConfig
  })
  createDialogVisible.value = true
}

const saveTask = async () => {
  if (!taskFormRef.value) return
  
  await taskFormRef.value.validate(async (valid) => {
    if (valid) {
      saving.value = true
      try {
        const existingConfig = taskForm.config || {}
        const submitData = {
          name: taskForm.name,
          description: taskForm.description,
          task_type: taskForm.task_type,
          is_active: taskForm.is_active,
          timeout: taskForm.timeout,
          max_retries: taskForm.max_retries,
          config: {
            ...existingConfig,
            retry_initial_delay: taskForm.retry_config.retry_initial_delay,
            retry_max_delay: taskForm.retry_config.retry_max_delay,
            retry_backoff_factor: taskForm.retry_config.retry_backoff_factor,
            retry_jitter: taskForm.retry_config.retry_jitter
          }
        }
        
        if (isEdit.value) {
          await taskApi.update(selectedTask.value.id, submitData)
          ElMessage.success('更新成功')
        } else {
          await taskApi.create(submitData)
          ElMessage.success('创建成功')
        }
        createDialogVisible.value = false
        loadTasks()
      } catch (error) {
        ElMessage.error(isEdit.value ? '更新失败' : '创建失败')
      } finally {
        saving.value = false
      }
    }
  })
}

const deleteTask = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除任务 "${row.name}" 吗？`,
      '提示',
      { type: 'warning' }
    )
    await taskApi.delete(row.id)
    ElMessage.success('删除成功')
    loadTasks()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const runTask = (row) => {
  selectedTask.value = row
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
    await taskApi.run(selectedTask.value.id, { input_params: params })
    ElMessage.success('任务已提交执行')
    runDialogVisible.value = false
  } catch (error) {
    ElMessage.error('提交任务失败')
  } finally {
    running.value = false
  }
}

onMounted(() => {
  loadTasks()
})
</script>
