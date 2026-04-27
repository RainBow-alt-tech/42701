<template>
  <div>
    <el-card style="margin-bottom: 20px;">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="任务ID">
          <el-input-number v-model="searchForm.task_id" :min="1" placeholder="任务ID" style="width: 150px;" />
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

    <el-dialog v-model="createDialogVisible" :title="isEdit ? '编辑定时任务' : '新建定时任务'" width="600px">
      <el-form :model="scheduleForm" :rules="scheduleRules" ref="scheduleFormRef" label-width="120px">
        <el-form-item label="定时任务名称" prop="name">
          <el-input v-model="scheduleForm.name" placeholder="请输入定时任务名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="scheduleForm.description" type="textarea" placeholder="请输入描述" :rows="2" />
        </el-form-item>
        <el-form-item label="关联任务ID" prop="task_id">
          <el-input-number v-model="scheduleForm.task_id" :min="1" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="调度类型" prop="schedule_type">
          <el-radio-group v-model="scheduleForm.schedule_type">
            <el-radio value="cron">Cron 表达式</el-radio>
            <el-radio value="interval">固定间隔</el-radio>
            <el-radio value="once">一次性</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="scheduleForm.schedule_type === 'cron'" label="Cron表达式" prop="cron_expression">
          <el-input v-model="scheduleForm.cron_expression" placeholder="例如: 0 0 * * * *" />
          <div style="color: #909399; font-size: 12px; margin-top: 5px;">
            Cron 表达式格式: 秒 分 时 日 月 周
          </div>
        </el-form-item>
        <el-form-item v-if="scheduleForm.schedule_type === 'interval'" label="间隔时间(秒)" prop="interval_seconds">
          <el-input-number v-model="scheduleForm.interval_seconds" :min="1" style="width: 100%;" />
        </el-form-item>
        <el-form-item v-if="scheduleForm.schedule_type === 'once'" label="执行时间" prop="specific_time">
          <el-date-picker
            v-model="scheduleForm.specific_time"
            type="datetime"
            placeholder="选择执行时间"
            style="width: 100%;"
            :disabled-date="disabledDate"
          />
        </el-form-item>
        <el-form-item label="最大执行次数">
          <el-input-number v-model="scheduleForm.max_runs" :min="1" :clearable="true" style="width: 100%;" />
          <span style="color: #909399; font-size: 12px;">不填则无限执行</span>
        </el-form-item>
        <el-form-item label="输入参数">
          <el-input
            v-model="scheduleForm.input_params_str"
            type="textarea"
            placeholder='{"key": "value"}'
            :rows="3"
          />
          <div style="color: #909399; font-size: 12px; margin-top: 5px;">
            JSON 格式的参数，将传递给任务
          </div>
        </el-form-item>
        <el-form-item label="是否启用">
          <el-switch v-model="scheduleForm.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveSchedule" :loading="saving">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { scheduleApi } from '@/api'
import dayjs from 'dayjs'

const loading = ref(false)
const saving = ref(false)
const schedules = ref([])
const createDialogVisible = ref(false)
const isEdit = ref(false)
const selectedSchedule = ref(null)
const scheduleFormRef = ref(null)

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

const scheduleRules = {
  name: [{ required: true, message: '请输入定时任务名称', trigger: 'blur' }],
  task_id: [{ required: true, message: '请输入关联任务ID', trigger: 'blur' }]
}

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
    return `每 ${row.interval_seconds} 秒`
  } else if (row.schedule_type === 'once') {
    return formatTime(row.specific_time)
  }
  return '-'
}

const formatTime = (time) => {
  if (!time) return '-'
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

const disabledDate = (time) => {
  return time.getTime() < Date.now() - 8.64e7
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
  Object.assign(scheduleForm, {
    name: row.name,
    description: row.description || '',
    task_id: row.task_id,
    schedule_type: row.schedule_type,
    cron_expression: row.cron_expression || '',
    interval_seconds: row.interval_seconds,
    specific_time: row.specific_time ? dayjs(row.specific_time).toDate() : null,
    max_runs: row.max_runs,
    input_params_str: row.input_params ? JSON.stringify(row.input_params, null, 2) : '',
    is_active: row.is_active
  })
  createDialogVisible.value = true
}

const saveSchedule = async () => {
  if (!scheduleFormRef.value) return
  
  await scheduleFormRef.value.validate(async (valid) => {
    if (valid) {
      saving.value = true
      try {
        const data = { ...scheduleForm }
        
        if (data.input_params_str) {
          try {
            data.input_params = JSON.parse(data.input_params_str)
          } catch (e) {
            ElMessage.error('输入参数格式错误，请输入有效的 JSON')
            saving.value = false
            return
          }
        }
        delete data.input_params_str
        
        if (isEdit.value) {
          await scheduleApi.update(selectedSchedule.value.id, data)
          ElMessage.success('更新成功')
        } else {
          await scheduleApi.create(data)
          ElMessage.success('创建成功')
        }
        createDialogVisible.value = false
        loadSchedules()
      } catch (error) {
        ElMessage.error(isEdit.value ? '更新失败' : '创建失败')
      } finally {
        saving.value = false
      }
    }
  })
}

const deleteSchedule = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除定时任务 "${row.name}" 吗？`,
      '提示',
      { type: 'warning' }
    )
    await scheduleApi.delete(row.id)
    ElMessage.success('删除成功')
    loadSchedules()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const toggleSchedule = async (row, enable) => {
  try {
    if (enable) {
      await scheduleApi.enable(row.id)
      ElMessage.success('已启用')
    } else {
      await scheduleApi.disable(row.id)
      ElMessage.success('已禁用')
    }
    loadSchedules()
  } catch (error) {
    ElMessage.error(enable ? '启用失败' : '禁用失败')
  }
}

onMounted(() => {
  loadSchedules()
})
</script>
