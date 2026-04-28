<template>
  <div>
    <el-card style="margin-bottom: 20px;">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="任务">
          <el-select
            v-model="searchForm.task_id"
            placeholder="全部任务"
            clearable
            style="width: 200px;"
            filterable
          >
            <el-option
              v-for="task in taskList"
              :key="task.id"
              :label="`${task.name} (#${task.id})`"
              :value="task.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.is_active" placeholder="全部" clearable style="width: 120px;">
            <el-option label="启用" :value="true" />
            <el-option label="禁用" :value="false" />
          </el-select>
        </el-form-item>
        <el-form-item label="调度类型">
          <el-select v-model="searchForm.schedule_type" placeholder="全部" clearable style="width: 150px;">
            <el-option label="Cron" value="cron" />
            <el-option label="间隔" value="interval" />
            <el-option label="一次性" value="once" />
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
            新建定时任务
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card>
      <el-table :data="schedules" stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="定时任务名称" min-width="200" />
        <el-table-column prop="task_name" label="关联任务" min-width="150">
          <template #default="{ row }">
            <el-tag size="small">{{ row.task_name || `任务 #${row.task_id}` }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="schedule_type" label="调度类型" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="getScheduleTypeTag(row.schedule_type)">
              {{ getScheduleTypeText(row.schedule_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="schedule_info" label="调度规则" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            {{ getScheduleInfo(row) }}
          </template>
        </el-table-column>
        <el-table-column prop="is_active" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
              {{ row.is_active ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="current_run_count" label="执行次数" width="100">
          <template #default="{ row }">
            {{ row.current_run_count }}{{ row.max_runs ? `/${row.max_runs}` : '' }}
          </template>
        </el-table-column>
        <el-table-column prop="next_run_at" label="下次执行" width="180">
          <template #default="{ row }">
            {{ formatTime(row.next_run_at) }}
          </template>
        </el-table-column>
        <el-table-column prop="last_run_at" label="上次执行" width="180">
          <template #default="{ row }">
            {{ formatTime(row.last_run_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="!row.is_active"
              type="success"
              text
              size="small"
              @click="toggleSchedule(row, true)"
            >
              启用
            </el-button>
            <el-button
              v-else
              type="warning"
              text
              size="small"
              @click="toggleSchedule(row, false)"
            >
              禁用
            </el-button>
            <el-button type="primary" text size="small" @click="editSchedule(row)">
              编辑
            </el-button>
            <el-button type="danger" text size="small" @click="deleteSchedule(row)">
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
        @size-change="loadSchedules"
        @current-change="loadSchedules"
      />
    </el-card>

    <el-dialog
      v-model="createDialogVisible"
      :title="isEdit ? '编辑定时任务' : '新建定时任务'"
      width="650px"
      :close-on-click-modal="false"
    >
      <el-form
        :model="scheduleForm"
        :rules="scheduleRules"
        ref="scheduleFormRef"
        label-width="120px"
        :validate-on-rule-change="false"
      >
        <el-form-item label="定时任务名称" prop="name">
          <el-input v-model="scheduleForm.name" placeholder="请输入定时任务名称" clearable />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="scheduleForm.description" type="textarea" placeholder="请输入描述" :rows="2" />
        </el-form-item>
        <el-form-item label="关联任务" prop="task_id">
          <el-select
            v-model="scheduleForm.task_id"
            placeholder="请选择要定时执行的任务"
            style="width: 100%;"
            filterable
          >
            <el-option
              v-for="task in activeTaskList"
              :key="task.id"
              :label="`${task.name} (#${task.id})`"
              :value="task.id"
            />
          </el-select>
          <div v-if="scheduleForm.task_id" style="margin-top: 8px; color: #909399; font-size: 12px;">
            <el-icon><InfoFilled /></el-icon>
            已选择: {{ getSelectedTaskName() }}
          </div>
        </el-form-item>
        <el-form-item label="调度类型" prop="schedule_type">
          <el-radio-group v-model="scheduleForm.schedule_type" @change="handleScheduleTypeChange">
            <el-radio value="cron">
              <el-icon><Clock /></el-icon>
              Cron 表达式
            </el-radio>
            <el-radio value="interval">
              <el-icon><RefreshRight /></el-icon>
              固定间隔
            </el-radio>
            <el-radio value="once">
              <el-icon><Timer /></el-icon>
              一次性
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <div v-if="scheduleForm.schedule_type === 'cron'">
          <el-divider content-position="left">
            <el-icon><Setting /></el-icon>
            Cron 配置
          </el-divider>
          <el-form-item label="Cron表达式" prop="cron_expression" :rules="cronRules">
            <el-input
              v-model="scheduleForm.cron_expression"
              placeholder="例如: 0 0 * * * *"
              clearable
            >
              <template #append>
                <el-button @click="showCronHelp = true">
                  <el-icon><QuestionFilled /></el-icon>
                  帮助
                </el-button>
              </template>
            </el-input>
            <div style="color: #909399; font-size: 12px; margin-top: 5px;">
              格式: 秒(0-59) 分(0-59) 时(0-23) 日(1-31) 月(1-12) 周(0-7)
            </div>
            <el-alert
              v-if="cronValidationError"
              :title="cronValidationError"
              type="error"
              :closable="false"
              style="margin-top: 8px;"
            />
            <div v-if="quickCronExpressions.length > 0" style="margin-top: 10px;">
              <span style="color: #909399; font-size: 12px; margin-right: 8px;">常用表达式:</span>
              <el-tag
                v-for="(expr, index) in quickCronExpressions"
                :key="index"
                class="cron-tag"
                @click="selectQuickCron(expr.value)"
                :effect="scheduleForm.cron_expression === expr.value ? 'dark' : 'plain'"
              >
                {{ expr.label }}
              </el-tag>
            </div>
          </el-form-item>
        </div>

        <div v-if="scheduleForm.schedule_type === 'interval'">
          <el-divider content-position="left">
            <el-icon><Setting /></el-icon>
            间隔配置
          </el-divider>
          <el-form-item label="间隔时间" prop="interval_seconds" :rules="intervalRules">
            <el-input-number
              v-model="scheduleForm.interval_seconds"
              :min="1"
              :max="86400"
              style="width: 200px;"
            />
            <span style="margin-left: 10px; color: #909399;">秒</span>
            <div style="margin-top: 8px;">
              <el-tag
                v-for="item in quickIntervals"
                :key="item.value"
                class="interval-tag"
                @click="scheduleForm.interval_seconds = item.value"
                :effect="scheduleForm.interval_seconds === item.value ? 'dark' : 'plain'"
              >
                {{ item.label }}
              </el-tag>
            </div>
            <div v-if="scheduleForm.interval_seconds" style="margin-top: 8px; color: #67c23a; font-size: 12px;">
              <el-icon><CircleCheckFilled /></el-icon>
              每 {{ formatInterval(scheduleForm.interval_seconds) }} 执行一次
            </div>
          </el-form-item>
        </div>

        <div v-if="scheduleForm.schedule_type === 'once'">
          <el-divider content-position="left">
            <el-icon><Setting /></el-icon>
            执行时间配置
          </el-divider>
          <el-form-item label="执行时间" prop="specific_time" :rules="onceRules">
            <el-date-picker
              v-model="scheduleForm.specific_time"
              type="datetime"
              placeholder="选择执行时间"
              style="width: 100%;"
              :disabled-date="disabledDate"
              :shortcuts="dateShortcuts"
              value-format="YYYY-MM-DD HH:mm:ss"
            />
            <div v-if="scheduleForm.specific_time" style="margin-top: 8px; color: #67c23a; font-size: 12px;">
              <el-icon><CircleCheckFilled /></el-icon>
              将在 {{ scheduleForm.specific_time }} 执行
            </div>
            <div v-else style="margin-top: 8px; color: #e6a23c; font-size: 12px;">
              <el-icon><Warning /></el-icon>
              请选择一个未来的时间点
            </div>
          </el-form-item>
        </div>

        <el-divider content-position="left">
          <el-icon><MoreFilled /></el-icon>
          其他配置
        </el-divider>

        <el-form-item label="最大执行次数">
          <el-input-number
            v-model="scheduleForm.max_runs"
            :min="1"
            :clearable="true"
            style="width: 200px;"
          />
          <span style="margin-left: 10px; color: #909399;">不填则无限执行</span>
        </el-form-item>

        <el-form-item label="输入参数">
          <el-input
            v-model="scheduleForm.input_params_str"
            type="textarea"
            placeholder='{"key": "value"}'
            :rows="3"
            @blur="validateJsonInput"
          />
          <div style="margin-top: 5px;">
            <span v-if="jsonValid === null" style="color: #909399; font-size: 12px;">
              JSON 格式的参数，将传递给任务
            </span>
            <span v-else-if="jsonValid" style="color: #67c23a; font-size: 12px;">
              <el-icon><CircleCheckFilled /></el-icon>
              JSON 格式正确
            </span>
            <span v-else style="color: #f56c6c; font-size: 12px;">
              <el-icon><CircleCloseFilled /></el-icon>
              JSON 格式错误
            </span>
          </div>
        </el-form-item>

        <el-form-item label="是否启用">
          <el-switch v-model="scheduleForm.is_active" active-text="启用" inactive-text="禁用" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveSchedule" :loading="saving">
          {{ isEdit ? '保存修改' : '创建定时任务' }}
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showCronHelp" title="Cron 表达式帮助" width="600px">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="字段顺序">
          秒、分、时、日、月、周
        </el-descriptions-item>
        <el-descriptions-item label="允许值">
          <div>秒: 0-59 | 分: 0-59 | 时: 0-23</div>
          <div>日: 1-31 | 月: 1-12 | 周: 0-7 (0/7=周日)</div>
        </el-descriptions-item>
      </el-descriptions>

      <el-table :data="cronExamples" style="margin-top: 20px;" stripe>
        <el-table-column prop="expression" label="表达式" width="200" />
        <el-table-column prop="description" label="含义" />
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button
              type="primary"
              text
              size="small"
              @click="useCronExample(row.expression)"
            >
              使用
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <template #footer>
        <el-button @click="showCronHelp = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { scheduleApi, taskApi } from '@/api'
import dayjs from 'dayjs'

const loading = ref(false)
const saving = ref(false)
const schedules = ref([])
const createDialogVisible = ref(false)
const showCronHelp = ref(false)
const isEdit = ref(false)
const selectedSchedule = ref(null)
const scheduleFormRef = ref(null)

const taskList = ref([])
const jsonValid = ref(null)
const cronValidationError = ref('')

const searchForm = reactive({
  task_id: null,
  is_active: null,
  schedule_type: ''
})

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const scheduleForm = reactive({
  name: '',
  description: '',
  task_id: null,
  schedule_type: 'cron',
  cron_expression: '',
  interval_seconds: null,
  specific_time: null,
  max_runs: null,
  input_params_str: '',
  is_active: true
})

const cronExamples = [
  { expression: '0 * * * * *', description: '每分钟执行一次' },
  { expression: '0 0 * * * *', description: '每小时执行一次' },
  { expression: '0 0 0 * * *', description: '每天凌晨执行' },
  { expression: '0 0 12 * * *', description: '每天中午12点执行' },
  { expression: '0 0 0 * * 1', description: '每周一凌晨执行' },
  { expression: '0 0 0 1 * *', description: '每月1号凌晨执行' },
  { expression: '0 */5 * * * *', description: '每5分钟执行一次' },
  { expression: '0 30 9 * * 1-5', description: '工作日早上9:30执行' },
]

const quickCronExpressions = [
  { label: '每分钟', value: '0 * * * * *' },
  { label: '每小时', value: '0 0 * * * *' },
  { label: '每天凌晨', value: '0 0 0 * * *' },
  { label: '每周一', value: '0 0 0 * * 1' },
]

const quickIntervals = [
  { label: '1分钟', value: 60 },
  { label: '5分钟', value: 300 },
  { label: '15分钟', value: 900 },
  { label: '30分钟', value: 1800 },
  { label: '1小时', value: 3600 },
  { label: '6小时', value: 21600 },
  { label: '12小时', value: 43200 },
  { label: '1天', value: 86400 },
]

const dateShortcuts = [
  {
    text: '10分钟后',
    value: () => dayjs().add(10, 'minute').toDate()
  },
  {
    text: '1小时后',
    value: () => dayjs().add(1, 'hour').toDate()
  },
  {
    text: '明天凌晨',
    value: () => dayjs().add(1, 'day').startOf('day').add(8, 'hour').toDate()
  },
]

const activeTaskList = computed(() => {
  return taskList.value.filter(t => t.is_active)
})

const scheduleRules = {
  name: [
    { required: true, message: '请输入定时任务名称', trigger: 'blur' },
    { min: 1, max: 255, message: '长度在 1 到 255 个字符', trigger: 'blur' }
  ],
  task_id: [
    { required: true, message: '请选择要定时执行的任务', trigger: 'change' }
  ],
  schedule_type: [
    { required: true, message: '请选择调度类型', trigger: 'change' }
  ]
}

const cronRules = [
  { required: true, message: '请输入 Cron 表达式', trigger: 'blur' },
  { validator: validateCronExpression, trigger: ['blur', 'change'] }
]

const intervalRules = [
  { required: true, message: '请输入间隔时间', trigger: 'blur' },
  { type: 'number', min: 1, message: '间隔时间必须大于 0', trigger: 'blur' }
]

const onceRules = [
  { required: true, message: '请选择执行时间', trigger: 'change' },
  { validator: validateFutureTime, trigger: 'change' }
]

const getScheduleTypeText = (type) => {
  const texts = {
    cron: 'Cron',
    interval: '间隔',
    once: '一次性'
  }
  return texts[type] || type
}

const getScheduleTypeTag = (type) => {
  const types = {
    cron: 'primary',
    interval: 'success',
    once: 'warning'
  }
  return types[type] || 'info'
}

const getScheduleInfo = (row) => {
  if (row.schedule_type === 'cron') {
    return row.cron_expression || '未配置'
  } else if (row.schedule_type === 'interval') {
    return `每 ${row.interval_seconds} 秒 (${formatInterval(row.interval_seconds)})`
  } else if (row.schedule_type === 'once') {
    return formatTime(row.specific_time)
  }
  return '-'
}

const formatTime = (time) => {
  if (!time) return '-'
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

const formatInterval = (seconds) => {
  if (!seconds) return ''
  if (seconds < 60) return `${seconds}秒`
  if (seconds < 3600) return `${Math.floor(seconds / 60)}分钟`
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}小时`
  return `${Math.floor(seconds / 86400)}天`
}

const disabledDate = (time) => {
  return time.getTime() < Date.now() - 8.64e7
}

const getSelectedTaskName = () => {
  const task = taskList.value.find(t => t.id === scheduleForm.task_id)
  return task ? task.name : ''
}

const validateCronExpression = (rule, value, callback) => {
  if (!value) {
    cronValidationError.value = ''
    callback()
    return
  }

  const trimmed = value.trim()
  const parts = trimmed.split(/\s+/)

  if (parts.length !== 6) {
    cronValidationError.value = 'Cron 表达式必须包含 6 个字段（秒 分 时 日 月 周）'
    callback(new Error(cronValidationError.value))
    return
  }

  const [sec, min, hour, day, month, week] = parts

  const fieldRules = [
    { name: '秒', value: sec, min: 0, max: 59 },
    { name: '分', value: min, min: 0, max: 59 },
    { name: '时', value: hour, min: 0, max: 23 },
    { name: '日', value: day, min: 1, max: 31 },
    { name: '月', value: month, min: 1, max: 12 },
    { name: '周', value: week, min: 0, max: 7 }
  ]

  for (const field of fieldRules) {
    const error = validateCronField(field.name, field.value, field.min, field.max)
    if (error) {
      cronValidationError.value = error
      callback(new Error(error))
      return
    }
  }

  cronValidationError.value = ''
  callback()
}

const validateCronField = (name, value, min, max) => {
  if (value === '*') return null

  const values = value.split(',')

  for (const v of values) {
    if (v.includes('/')) {
      const [range, step] = v.split('/')
      if (!step || isNaN(parseInt(step)) || parseInt(step) <= 0) {
        return `${name}字段步长无效: ${v}`
      }
      if (range !== '*') {
        if (range.includes('-')) {
          const [start, end] = range.split('-').map(Number)
          if (isNaN(start) || isNaN(end) || start < min || end > max || start > end) {
            return `${name}字段范围无效: ${v}`
          }
        } else {
          const num = parseInt(range)
          if (isNaN(num) || num < min || num > max) {
            return `${name}字段值无效: ${v}`
          }
        }
      }
    } else if (v.includes('-')) {
      const [start, end] = v.split('-').map(Number)
      if (isNaN(start) || isNaN(end) || start < min || end > max || start > end) {
        return `${name}字段范围无效: ${v}`
      }
    } else {
      const num = parseInt(v)
      if (isNaN(num) || num < min || num > max) {
        return `${name}字段值无效: ${v} (有效范围: ${min}-${max})`
      }
    }
  }

  return null
}

const validateFutureTime = (rule, value, callback) => {
  if (!value) {
    callback(new Error('请选择执行时间'))
    return
  }

  const selectedTime = dayjs(value)
  const now = dayjs()

  if (selectedTime.isBefore(now)) {
    callback(new Error('执行时间不能早于当前时间'))
    return
  }

  callback()
}

const validateJsonInput = () => {
  if (!scheduleForm.input_params_str || scheduleForm.input_params_str.trim() === '') {
    jsonValid.value = null
    return
  }

  try {
    JSON.parse(scheduleForm.input_params_str)
    jsonValid.value = true
  } catch (e) {
    jsonValid.value = false
  }
}

const handleScheduleTypeChange = (newType) => {
  if (newType === 'cron') {
    scheduleForm.interval_seconds = null
    scheduleForm.specific_time = null
  } else if (newType === 'interval') {
    scheduleForm.cron_expression = ''
    scheduleForm.specific_time = null
  } else if (newType === 'once') {
    scheduleForm.cron_expression = ''
    scheduleForm.interval_seconds = null
  }

  cronValidationError.value = ''

  if (scheduleFormRef.value) {
    scheduleFormRef.value.clearValidate()
  }
}

const selectQuickCron = (value) => {
  scheduleForm.cron_expression = value
  cronValidationError.value = ''
}

const useCronExample = (expression) => {
  scheduleForm.cron_expression = expression
  showCronHelp.value = false
  cronValidationError.value = ''
}

const loadTaskList = async () => {
  try {
    const res = await taskApi.list({ page_size: 1000 })
    taskList.value = res.data.items || []
  } catch (error) {
    console.error('加载任务列表失败:', error)
  }
}

const loadSchedules = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size,
      ...searchForm
    }
    if (params.is_active === null) delete params.is_active
    if (!params.schedule_type) delete params.schedule_type
    if (!params.task_id) delete params.task_id

    const res = await scheduleApi.list(params)
    schedules.value = res.data.items
    pagination.total = res.data.total
  } catch (error) {
    ElMessage.error('加载定时任务列表失败')
  } finally {
    loading.value = false
  }
}

const search = () => {
  pagination.page = 1
  loadSchedules()
}

const resetSearch = () => {
  searchForm.task_id = null
  searchForm.is_active = null
  searchForm.schedule_type = ''
  pagination.page = 1
  loadSchedules()
}

const showCreateDialog = () => {
  isEdit.value = false
  jsonValid.value = null
  cronValidationError.value = ''
  Object.assign(scheduleForm, {
    name: '',
    description: '',
    task_id: null,
    schedule_type: 'cron',
    cron_expression: '',
    interval_seconds: null,
    specific_time: null,
    max_runs: null,
    input_params_str: '',
    is_active: true
  })
  createDialogVisible.value = true
}

const editSchedule = (row) => {
  isEdit.value = true
  selectedSchedule.value = row
  jsonValid.value = null
  cronValidationError.value = ''

  Object.assign(scheduleForm, {
    name: row.name,
    description: row.description || '',
    task_id: row.task_id,
    schedule_type: row.schedule_type,
    cron_expression: row.cron_expression || '',
    interval_seconds: row.interval_seconds,
    max_runs: row.max_runs,
    input_params_str: row.input_params ? JSON.stringify(row.input_params, null, 2) : '',
    is_active: row.is_active
  })

  if (row.schedule_type === 'once' && row.specific_time) {
    scheduleForm.specific_time = dayjs(row.specific_time).format('YYYY-MM-DD HH:mm:ss')
  } else {
    scheduleForm.specific_time = null
  }

  createDialogVisible.value = true
}

const extractErrorDetails = (error) => {
  if (error.response?.data?.message) {
    return error.response.data.message
  }
  if (error.message) {
    if (error.message.includes('Network Error')) {
      return '网络错误，请检查后端服务是否启动'
    }
    if (error.message.includes('timeout')) {
      return '请求超时，请稍后重试'
    }
    if (error.message.includes('400')) {
      return '请求参数错误'
    }
    if (error.message.includes('404')) {
      return '请求的资源不存在'
    }
    if (error.message.includes('500')) {
      return '服务器内部错误'
    }
    return error.message
  }
  return isEdit.value ? '更新失败' : '创建失败'
}

const saveSchedule = async () => {
  if (!scheduleFormRef.value) return

  await scheduleFormRef.value.validate(async (valid) => {
    if (!valid) return

    if (scheduleForm.input_params_str && scheduleForm.input_params_str.trim()) {
      try {
        JSON.parse(scheduleForm.input_params_str)
      } catch (e) {
        ElMessage.error('输入参数格式错误，请输入有效的 JSON')
        return
      }
    }

    saving.value = true
    try {
      const data = { ...scheduleForm }

      if (data.input_params_str && data.input_params_str.trim()) {
        data.input_params = JSON.parse(data.input_params_str)
      }
      delete data.input_params_str

      if (data.specific_time) {
        if (dayjs.isDayjs(data.specific_time)) {
          data.specific_time = data.specific_time.toISOString()
        } else if (typeof data.specific_time === 'string') {
        } else if (data.specific_time instanceof Date) {
          data.specific_time = dayjs(data.specific_time).toISOString()
        }
      }

      if (isEdit.value) {
        await scheduleApi.update(selectedSchedule.value.id, data)
        ElMessage.success({
          message: '定时任务更新成功',
          duration: 3000,
          showClose: true
        })
      } else {
        await scheduleApi.create(data)
        ElMessage.success({
          message: '定时任务创建成功',
          duration: 3000,
          showClose: true
        })
      }

      createDialogVisible.value = false
      loadSchedules()
    } catch (error) {
      const errorMsg = extractErrorDetails(error)
      ElMessage.error({
        message: errorMsg,
        duration: 5000,
        showClose: true
      })
    } finally {
      saving.value = false
    }
  })
}

const deleteSchedule = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除定时任务 "${row.name}" 吗？<br><br>此操作不可恢复！`,
      '确认删除',
      {
        type: 'warning',
        dangerouslyUseHTMLString: true,
        confirmButtonText: '确定删除',
        cancelButtonText: '取消'
      }
    )

    loading.value = true
    await scheduleApi.delete(row.id)

    ElMessage.success({
      message: `定时任务 "${row.name}" 已删除`,
      duration: 3000
    })

    loadSchedules()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败，请重试')
    }
  } finally {
    loading.value = false
  }
}

const toggleSchedule = async (row, enable) => {
  try {
    const actionText = enable ? '启用' : '禁用'

    if (enable) {
      await scheduleApi.enable(row.id)
    } else {
      await scheduleApi.disable(row.id)
    }

    ElMessage.success({
      message: `定时任务已${actionText}`,
      duration: 2000
    })

    loadSchedules()
  } catch (error) {
    const errorMsg = extractErrorDetails(error)
    ElMessage.error({
      message: errorMsg,
      duration: 3000
    })
  }
}

watch(() => scheduleForm.cron_expression, () => {
  if (scheduleForm.schedule_type === 'cron' && scheduleForm.cron_expression) {
    if (scheduleFormRef.value) {
      scheduleFormRef.value.validateField('cron_expression')
    }
  }
})

onMounted(() => {
  loadTaskList()
  loadSchedules()
})
</script>

<style scoped>
.cron-tag {
  cursor: pointer;
  margin-right: 8px;
  margin-bottom: 8px;
  transition: all 0.2s;
}

.cron-tag:hover {
  opacity: 0.8;
  transform: scale(1.05);
}

.interval-tag {
  cursor: pointer;
  margin-right: 8px;
  margin-bottom: 8px;
  transition: all 0.2s;
}

.interval-tag:hover {
  opacity: 0.8;
  transform: scale(1.05);
}

:deep(.el-divider__text) {
  font-weight: 500;
  color: #606266;
}

:deep(.el-form-item__content) {
  line-height: 40px;
}
</style>
