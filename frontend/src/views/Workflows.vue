<template>
  <div>
    <el-card style="margin-bottom: 20px;">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="关键词">
          <el-input v-model="searchForm.keyword" placeholder="搜索工作流名称/描述" clearable style="width: 200px;" />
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
            新建工作流
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card>
      <el-table :data="workflows" stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="工作流名称" min-width="200">
          <template #default="{ row }">
            <span style="color: #409eff; font-weight: 500;">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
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
        <el-table-column prop="steps" label="步骤数" width="80">
          <template #default="{ row }">
            {{ (row.steps || []).length }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text size="small" @click="runWorkflow(row)">
              执行
            </el-button>
            <el-button type="primary" text size="small" @click="viewSteps(row)">
              查看步骤
            </el-button>
            <el-button type="danger" text size="small" @click="deleteWorkflow(row)">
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
        @size-change="loadWorkflows"
        @current-change="loadWorkflows"
      />
    </el-card>

    <el-dialog v-model="createDialogVisible" title="新建工作流" width="600px">
      <el-form :model="workflowForm" :rules="workflowRules" ref="workflowFormRef" label-width="100px">
        <el-form-item label="工作流名称" prop="name">
          <el-input v-model="workflowForm.name" placeholder="请输入工作流名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="workflowForm.description" type="textarea" placeholder="请输入工作流描述" :rows="3" />
        </el-form-item>
        <el-form-item label="超时时间">
          <el-input-number v-model="workflowForm.timeout" :min="1" :max="86400" style="width: 100%;" />
          <span style="color: #909399; font-size: 12px;">单位：秒</span>
        </el-form-item>
        <el-form-item label="是否启用">
          <el-switch v-model="workflowForm.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveWorkflow" :loading="saving">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="stepsDialogVisible" title="工作流步骤" width="800px">
      <el-steps :active="currentStep" finish-status="success" align-center>
        <el-step
          v-for="(step, index) in currentSteps"
          :key="step.id"
          :title="step.name"
          :description="getStepTypeText(step.step_type)"
        />
      </el-steps>
      <el-divider />
      <el-table :data="currentSteps" stripe>
        <el-table-column prop="step_order" label="顺序" width="80" />
        <el-table-column prop="name" label="步骤名称" min-width="150" />
        <el-table-column prop="step_type" label="类型" width="120">
          <template #default="{ row }">
            <el-tag size="small">{{ getStepTypeText(row.step_type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="condition" label="执行条件" min-width="150" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.condition || '无条件' }}
          </template>
        </el-table-column>
        <el-table-column prop="error_handling" label="错误处理" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="row.error_handling === 'stop' ? 'danger' : 'warning'">
              {{ getErrorHandlingText(row.error_handling) }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!currentSteps || currentSteps.length === 0" description="暂无步骤" />
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { workflowApi } from '@/api'
import dayjs from 'dayjs'

const loading = ref(false)
const saving = ref(false)
const workflows = ref([])
const createDialogVisible = ref(false)
const stepsDialogVisible = ref(false)
const currentSteps = ref([])
const workflowFormRef = ref(null)

const searchForm = reactive({
  keyword: '',
  is_active: null
})

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const workflowForm = reactive({
  name: '',
  description: '',
  is_active: true,
  timeout: 7200
})

const workflowRules = {
  name: [{ required: true, message: '请输入工作流名称', trigger: 'blur' }]
}

const currentStep = ref(0)

const getStepTypeText = (type) => {
  const texts = {
    task: '任务',
    workflow: '子工作流',
    condition: '条件判断',
    delay: '延迟等待',
    parallel: '并行执行',
    loop: '循环执行'
  }
  return texts[type] || type
}

const getErrorHandlingText = (type) => {
  const texts = {
    stop: '停止',
    continue: '继续',
    retry: '重试'
  }
  return texts[type] || type
}

const formatTime = (time) => {
  if (!time) return '-'
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

const loadWorkflows = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size,
      ...searchForm
    }
    if (params.is_active === null) delete params.is_active
    if (!params.keyword) delete params.keyword

    const res = await workflowApi.list(params)
    workflows.value = res.data.items
    pagination.total = res.data.total
  } catch (error) {
    ElMessage.error('加载工作流列表失败')
  } finally {
    loading.value = false
  }
}

const search = () => {
  pagination.page = 1
  loadWorkflows()
}

const resetSearch = () => {
  searchForm.keyword = ''
  searchForm.is_active = null
  pagination.page = 1
  loadWorkflows()
}

const showCreateDialog = () => {
  Object.assign(workflowForm, {
    name: '',
    description: '',
    is_active: true,
    timeout: 7200
  })
  createDialogVisible.value = true
}

const saveWorkflow = async () => {
  if (!workflowFormRef.value) return
  
  await workflowFormRef.value.validate(async (valid) => {
    if (valid) {
      saving.value = true
      try {
        await workflowApi.create(workflowForm)
        ElMessage.success('创建成功')
        createDialogVisible.value = false
        loadWorkflows()
      } catch (error) {
        ElMessage.error('创建失败')
      } finally {
        saving.value = false
      }
    }
  })
}

const deleteWorkflow = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除工作流 "${row.name}" 吗？`,
      '提示',
      { type: 'warning' }
    )
    await workflowApi.delete(row.id)
    ElMessage.success('删除成功')
    loadWorkflows()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const runWorkflow = async (row) => {
  try {
    await workflowApi.run(row.id)
    ElMessage.success('工作流已提交执行')
  } catch (error) {
    ElMessage.error('提交工作流失败')
  }
}

const viewSteps = (row) => {
  currentSteps.value = row.steps || []
  currentStep.value = 0
  stepsDialogVisible.value = true
}

onMounted(() => {
  loadWorkflows()
})
</script>
