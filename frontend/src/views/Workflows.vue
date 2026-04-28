<template>
  <div class="workflows-page">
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
            <span class="workflow-name" @click="openDesigner(row)">
              <el-icon><Share /></el-icon>
              {{ row.name }}
            </span>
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
            <el-tag type="primary" size="small">{{ (row.steps || []).length }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text size="small" @click="openDesigner(row)">
              <el-icon><EditPen /></el-icon>
              编排
            </el-button>
            <el-button type="success" text size="small" @click="runWorkflow(row)">
              <el-icon><VideoPlay /></el-icon>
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
        <el-form-item label="最大重试次数">
          <el-input-number v-model="workflowForm.max_retries" :min="0" :max="10" style="width: 200px;" />
          <span style="color: #909399; font-size: 12px; margin-left: 10px;">工作流失败时的重试次数</span>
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

    <el-dialog v-model="stepsDialogVisible" title="工作流步骤" width="900px">
      <el-steps :active="currentStep" finish-status="success" align-center style="margin-bottom: 20px;">
        <el-step
          v-for="(step, index) in currentSteps"
          :key="step.id || index"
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
            <el-tag size="small" :type="getStepTypeTag(row.step_type)">
              {{ getStepTypeText(row.step_type) }}
            </el-tag>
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
        <el-table-column prop="timeout" label="超时" width="80">
          <template #default="{ row }">
            {{ row.timeout ? row.timeout + '秒' : '-' }}
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!currentSteps || currentSteps.length === 0" description="暂无步骤，请点击编排按钮添加步骤" />
    </el-dialog>

    <el-dialog v-model="designerVisible" title="工作流编排" width="100%" :fullscreen="true">
      <div class="workflow-designer">
        <div class="designer-header">
          <div class="header-left">
            <el-tag type="primary" size="large">
              <el-icon><Share /></el-icon>
              {{ currentWorkflow?.name }}
            </el-tag>
            <span style="color: #909399; margin-left: 10px;">
              {{ currentWorkflow?.description || '' }}
            </span>
          </div>
          <div class="header-right">
            <el-button @click="designerVisible = false">关闭</el-button>
            <el-button type="primary" @click="saveSteps" :loading="savingSteps">
              <el-icon><Check /></el-icon>
              保存编排
            </el-button>
            <el-button type="success" @click="runCurrentWorkflow" :loading="runningWorkflow">
              <el-icon><VideoPlay /></el-icon>
              立即执行
            </el-button>
          </div>
        </div>

        <div class="designer-body">
          <div class="node-panel">
            <div class="panel-title">
              <el-icon><Grid /></el-icon>
              可用节点
            </div>
            <div class="node-group">
              <div class="group-title">基础节点</div>
              <div
                v-for="node in nodeTypes.basic"
                :key="node.type"
                class="draggable-node"
                :draggable="true"
                @dragstart="handleDragStart($event, node)"
              >
                <div class="node-icon" :style="{ background: node.color }">
                  <el-icon><component :is="node.icon" /></el-icon>
                </div>
                <div class="node-info">
                  <div class="node-name">{{ node.name }}</div>
                  <div class="node-desc">{{ node.description }}</div>
                </div>
              </div>
            </div>

            <div class="node-group">
              <div class="group-title">控制流程</div>
              <div
                v-for="node in nodeTypes.control"
                :key="node.type"
                class="draggable-node"
                :draggable="true"
                @dragstart="handleDragStart($event, node)"
              >
                <div class="node-icon" :style="{ background: node.color }">
                  <el-icon><component :is="node.icon" /></el-icon>
                </div>
                <div class="node-info">
                  <div class="node-name">{{ node.name }}</div>
                  <div class="node-desc">{{ node.description }}</div>
                </div>
              </div>
            </div>

            <div class="node-group">
              <div class="group-title">高级节点</div>
              <div
                v-for="node in nodeTypes.advanced"
                :key="node.type"
                class="draggable-node"
                :draggable="true"
                @dragstart="handleDragStart($event, node)"
              >
                <div class="node-icon" :style="{ background: node.color }">
                  <el-icon><component :is="node.icon" /></el-icon>
                </div>
                <div class="node-info">
                  <div class="node-name">{{ node.name }}</div>
                  <div class="node-desc">{{ node.description }}</div>
                </div>
              </div>
            </div>
          </div>

          <div
            class="canvas-area"
            @dragover="handleDragOver"
            @drop="handleDrop"
            @click="clearSelection"
          >
            <div class="canvas-flow">
              <div
                v-for="(step, index) in designerSteps"
                :key="step.id || index"
                class="flow-step"
                :class="{ 'selected': selectedStepIndex === index }"
                @click.stop="selectStep(index)"
              >
                <div class="step-header" :style="{ background: getStepNodeColor(step.step_type) }">
                  <el-icon><component :is="getStepNodeIcon(step.step_type)" /></el-icon>
                  <span class="step-type-text">{{ getStepTypeText(step.step_type) }}</span>
                  <el-icon class="step-delete" @click.stop="deleteStep(index)"><Close /></el-icon>
                </div>
                <div class="step-body">
                  <div class="step-name">{{ step.name }}</div>
                  <div class="step-details" v-if="step.target_task_id">
                    任务ID: {{ step.target_task_id }}
                  </div>
                  <div class="step-config" v-if="step.config">
                    <el-tag size="small" type="info">有配置</el-tag>
                  </div>
                </div>
                <div class="step-order">#{{ step.step_order }}</div>
              </div>

              <div
                v-if="designerSteps.length === 0"
                class="empty-canvas"
                @dragover="handleDragOver"
                @drop="handleDrop"
              >
                <el-icon><Upload /></el-icon>
                <p>从左侧拖拽节点到此处开始编排</p>
              </div>
            </div>
          </div>

          <div class="property-panel">
            <div class="panel-title">
              <el-icon><Setting /></el-icon>
              步骤配置
            </div>

            <div v-if="selectedStepIndex !== null && designerSteps[selectedStepIndex]" class="property-content">
              <el-form :model="selectedStepForm" label-width="100px" size="small">
                <el-form-item label="步骤名称">
                  <el-input v-model="selectedStepForm.name" placeholder="步骤名称" />
                </el-form-item>

                <el-form-item label="步骤类型">
                  <el-input :value="getStepTypeText(selectedStepForm.step_type)" disabled />
                </el-form-item>

                <el-form-item label="关联任务" v-if="selectedStepForm.step_type === 'task'">
                  <el-select
                    v-model="selectedStepForm.target_task_id"
                    placeholder="选择关联任务"
                    style="width: 100%;"
                    filterable
                    clearable
                  >
                    <el-option
                      v-for="task in taskList"
                      :key="task.id"
                      :label="`${task.name} (#${task.id})`"
                      :value="task.id"
                    />
                  </el-select>
                </el-form-item>

                <el-form-item label="关联工作流" v-if="selectedStepForm.step_type === 'workflow'">
                  <el-select
                    v-model="selectedStepForm.target_workflow_id"
                    placeholder="选择关联工作流"
                    style="width: 100%;"
                    filterable
                    clearable
                  >
                    <el-option
                      v-for="wf in workflowList"
                      :key="wf.id"
                      :label="`${wf.name} (#${wf.id})`"
                      :value="wf.id"
                    />
                  </el-select>
                </el-form-item>

                <el-form-item label="执行条件">
                  <el-input
                    v-model="selectedStepForm.condition"
                    type="textarea"
                    placeholder="可选，JavaScript 条件表达式，如: params.status === 'success'"
                    :rows="2"
                  />
                  <div class="form-tip">例如：result.status === 'success'</div>
                </el-form-item>

                <el-form-item label="错误处理">
                  <el-radio-group v-model="selectedStepForm.error_handling">
                    <el-radio value="stop">停止执行</el-radio>
                    <el-radio value="continue">继续执行</el-radio>
                    <el-radio value="retry">重试</el-radio>
                  </el-radio-group>
                </el-form-item>

                <el-form-item label="超时时间(秒)">
                  <el-input-number
                    v-model="selectedStepForm.timeout"
                    :min="1"
                    :max="86400"
                    :clearable="true"
                    style="width: 100%;"
                  />
                </el-form-item>

                <template v-if="selectedStepForm.step_type === 'delay'">
                  <el-form-item label="延迟秒数">
                    <el-input-number
                      v-model="selectedStepForm.config.delay_seconds"
                      :min="1"
                      :max="86400"
                      style="width: 100%;"
                    />
                  </el-form-item>
                </template>

                <template v-if="selectedStepForm.step_type === 'condition'">
                  <el-form-item label="条件表达式">
                    <el-input
                      v-model="selectedStepForm.config.condition_expr"
                      type="textarea"
                      placeholder="条件表达式，如: result.value > 10"
                      :rows="2"
                    />
                  </el-form-item>
                  <el-form-item label="满足条件跳转">
                    <el-input-number
                      v-model="selectedStepForm.config.true_jump"
                      :min="1"
                      :clearable="true"
                      style="width: 100%;"
                    />
                  </el-form-item>
                  <el-form-item label="不满足跳转">
                    <el-input-number
                      v-model="selectedStepForm.config.false_jump"
                      :min="1"
                      :clearable="true"
                      style="width: 100%;"
                    />
                  </el-form-item>
                </template>

                <template v-if="selectedStepForm.step_type === 'loop'">
                  <el-form-item label="循环类型">
                    <el-select v-model="selectedStepForm.config.loop_type" style="width: 100%;">
                      <el-option label="按次数循环" value="count" />
                      <el-option label="按条件循环" value="condition" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="循环次数" v-if="selectedStepForm.config.loop_type === 'count'">
                    <el-input-number
                      v-model="selectedStepForm.config.loop_count"
                      :min="1"
                      style="width: 100%;"
                    />
                  </el-form-item>
                  <el-form-item label="循环条件" v-if="selectedStepForm.config.loop_type === 'condition'">
                    <el-input
                      v-model="selectedStepForm.config.loop_condition"
                      type="textarea"
                      placeholder="循环继续的条件表达式"
                      :rows="2"
                    />
                  </el-form-item>
                  <el-form-item label="最大循环次数">
                    <el-input-number
                      v-model="selectedStepForm.config.max_loops"
                      :min="1"
                      :max="10000"
                      :clearable="true"
                      style="width: 100%;"
                    />
                  </el-form-item>
                </template>

                <template v-if="selectedStepForm.step_type === 'parallel'">
                  <el-form-item label="并行子任务数">
                    <el-input-number
                      v-model="selectedStepForm.config.parallel_count"
                      :min="2"
                      :max="10"
                      style="width: 100%;"
                    />
                  </el-form-item>
                </template>

                <el-divider>输入/输出映射</el-divider>

                <el-form-item label="输入映射(JSON)">
                  <el-input
                    v-model="selectedStepForm.input_mapping_str"
                    type="textarea"
                    placeholder='{"param1": "context.value1"}'
                    :rows="3"
                    @blur="validateStepJson"
                  />
                </el-form-item>

                <el-form-item label="输出映射(JSON)">
                  <el-input
                    v-model="selectedStepForm.output_mapping_str"
                    type="textarea"
                    placeholder='{"result": "step_output.value"}'
                    :rows="3"
                    @blur="validateStepJson"
                  />
                </el-form-item>
              </el-form>
            </div>

            <div v-else class="property-empty">
              <el-icon><Pointer /></el-icon>
              <p>点击画布中的步骤进行配置</p>
            </div>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { workflowApi, taskApi } from '@/api'
import {
  Search, Plus, Share, EditPen, VideoPlay, Close,
  Grid, Check, Upload, Setting, Pointer,
  Document, Connection, Timer, VideoPause,
  Refresh, ArrowRight, MoreFilled, InfoFilled
} from '@element-plus/icons-vue'
import dayjs from 'dayjs'

const loading = ref(false)
const saving = ref(false)
const savingSteps = ref(false)
const runningWorkflow = ref(false)
const workflows = ref([])
const createDialogVisible = ref(false)
const stepsDialogVisible = ref(false)
const designerVisible = ref(false)
const currentWorkflow = ref(null)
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
  timeout: 7200,
  max_retries: 0
})

const workflowRules = {
  name: [{ required: true, message: '请输入工作流名称', trigger: 'blur' }]
}

const currentStep = ref(0)

const designerSteps = ref([])
const selectedStepIndex = ref(null)
const taskList = ref([])
const workflowList = ref([])

const selectedStepForm = reactive({
  name: '',
  step_type: '',
  target_task_id: null,
  target_workflow_id: null,
  condition: '',
  error_handling: 'stop',
  timeout: null,
  config: {},
  input_mapping: {},
  output_mapping: {},
  input_mapping_str: '',
  output_mapping_str: ''
})

const nodeTypes = {
  basic: [
    { type: 'task', name: '执行任务', description: '执行一个已定义的任务', icon: 'Document', color: '#409eff' },
    { type: 'workflow', name: '子工作流', description: '调用另一个工作流', icon: 'Connection', color: '#67c23a' }
  ],
  control: [
    { type: 'condition', name: '条件判断', description: '根据条件决定执行分支', icon: 'ArrowRight', color: '#e6a23c' },
    { type: 'delay', name: '延迟等待', description: '等待一段时间后继续', icon: 'Timer', color: '#909399' },
    { type: 'loop', name: '循环执行', description: '循环执行子步骤', icon: 'Refresh', color: '#722ed1' }
  ],
  advanced: [
    { type: 'parallel', name: '并行执行', description: '同时执行多个子步骤', icon: 'MoreFilled', color: '#13c2c2' },
    { type: 'start', name: '开始节点', description: '工作流的开始', icon: 'VideoPlay', color: '#52c41a' },
    { type: 'end', name: '结束节点', description: '工作流的结束', icon: 'VideoPause', color: '#ff4d4f' }
  ]
}

const getStepTypeText = (type) => {
  const texts = {
    task: '执行任务',
    workflow: '子工作流',
    condition: '条件判断',
    delay: '延迟等待',
    parallel: '并行执行',
    loop: '循环执行',
    start: '开始节点',
    end: '结束节点'
  }
  return texts[type] || type
}

const getStepTypeTag = (type) => {
  const tags = {
    task: 'primary',
    workflow: 'success',
    condition: 'warning',
    delay: 'info',
    parallel: 'info',
    loop: '',
    start: 'success',
    end: 'danger'
  }
  return tags[type] || 'info'
}

const getStepNodeColor = (type) => {
  const colors = {
    task: '#409eff',
    workflow: '#67c23a',
    condition: '#e6a23c',
    delay: '#909399',
    parallel: '#13c2c2',
    loop: '#722ed1',
    start: '#52c41a',
    end: '#ff4d4f'
  }
  return colors[type] || '#409eff'
}

const getStepNodeIcon = (type) => {
  const icons = {
    task: 'Document',
    workflow: 'Connection',
    condition: 'ArrowRight',
    delay: 'Timer',
    parallel: 'MoreFilled',
    loop: 'Refresh',
    start: 'VideoPlay',
    end: 'VideoPause'
  }
  return icons[type] || 'Document'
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
    timeout: 7200,
    max_retries: 0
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

const loadTaskList = async () => {
  try {
    const res = await taskApi.list({ page_size: 1000 })
    taskList.value = res.data.items || []
  } catch (error) {
    console.error('加载任务列表失败:', error)
  }
}

const loadWorkflowList = async () => {
  try {
    const res = await workflowApi.list({ page_size: 1000 })
    workflowList.value = res.data.items || []
  } catch (error) {
    console.error('加载工作流列表失败:', error)
  }
}

const openDesigner = async (row) => {
  currentWorkflow.value = row
  designerVisible.value = true
  
  try {
    const res = await workflowApi.get(row.id)
    currentSteps.value = res.data.steps || []
    designerSteps.value = (res.data.steps || []).map(s => ({
      ...s,
      config: s.config || {},
      input_mapping: s.input_mapping || {},
      output_mapping: s.output_mapping || {},
      input_mapping_str: s.input_mapping ? JSON.stringify(s.input_mapping, null, 2) : '',
      output_mapping_str: s.output_mapping ? JSON.stringify(s.output_mapping, null, 2) : ''
    }))
    selectedStepIndex.value = null
  } catch (error) {
    ElMessage.error('加载工作流详情失败')
  }

  await Promise.all([loadTaskList(), loadWorkflowList()])
}

const handleDragStart = (event, node) => {
  event.dataTransfer.setData('nodeType', JSON.stringify(node))
}

const handleDragOver = (event) => {
  event.preventDefault()
}

const handleDrop = (event) => {
  event.preventDefault()
  const nodeData = event.dataTransfer.getData('nodeType')
  if (!nodeData) return
  
  try {
    const node = JSON.parse(nodeData)
    addStep(node)
  } catch (e) {
    console.error('解析节点数据失败:', e)
  }
}

const addStep = (node) => {
  const newIndex = designerSteps.value.length + 1
  const newStep = {
    id: null,
    name: node.name + (newIndex > 1 ? ` ${newIndex}` : ''),
    step_order: newIndex,
    step_type: node.type,
    target_task_id: null,
    target_workflow_id: null,
    condition: '',
    error_handling: 'stop',
    timeout: null,
    config: node.type === 'loop' ? { loop_type: 'count', loop_count: 3 } : {},
    input_mapping: {},
    output_mapping: {},
    input_mapping_str: '',
    output_mapping_str: ''
  }
  designerSteps.value.push(newStep)
  selectedStepIndex.value = designerSteps.value.length - 1
  updateSelectedStepForm()
}

const selectStep = (index) => {
  selectedStepIndex.value = index
  updateSelectedStepForm()
}

const updateSelectedStepForm = () => {
  if (selectedStepIndex.value !== null && designerSteps.value[selectedStepIndex.value]) {
    const step = designerSteps.value[selectedStepIndex.value]
    Object.assign(selectedStepForm, {
      name: step.name,
      step_type: step.step_type,
      target_task_id: step.target_task_id,
      target_workflow_id: step.target_workflow_id,
      condition: step.condition || '',
      error_handling: step.error_handling || 'stop',
      timeout: step.timeout,
      config: step.config ? { ...step.config } : {},
      input_mapping: step.input_mapping ? { ...step.input_mapping } : {},
      output_mapping: step.output_mapping ? { ...step.output_mapping } : {},
      input_mapping_str: step.input_mapping_str || '',
      output_mapping_str: step.output_mapping_str || ''
    })
  }
}

const clearSelection = () => {
  selectedStepIndex.value = null
}

const deleteStep = (index) => {
  designerSteps.value.splice(index, 1)
  designerSteps.value.forEach((s, i) => {
    s.step_order = i + 1
  })
  if (selectedStepIndex.value >= designerSteps.value.length) {
    selectedStepIndex.value = null
  }
}

const validateStepJson = () => {
  if (selectedStepForm.input_mapping_str && selectedStepForm.input_mapping_str.trim()) {
    try {
      selectedStepForm.input_mapping = JSON.parse(selectedStepForm.input_mapping_str)
    } catch (e) {
      ElMessage.warning('输入映射 JSON 格式错误')
      return
    }
  }
  if (selectedStepForm.output_mapping_str && selectedStepForm.output_mapping_str.trim()) {
    try {
      selectedStepForm.output_mapping = JSON.parse(selectedStepForm.output_mapping_str)
    } catch (e) {
      ElMessage.warning('输出映射 JSON 格式错误')
      return
    }
  }
}

watch(
  () => selectedStepForm,
  () => {
    if (selectedStepIndex.value !== null && designerSteps.value[selectedStepIndex.value]) {
      const step = designerSteps.value[selectedStepIndex.value]
      step.name = selectedStepForm.name
      step.target_task_id = selectedStepForm.target_task_id
      step.target_workflow_id = selectedStepForm.target_workflow_id
      step.condition = selectedStepForm.condition
      step.error_handling = selectedStepForm.error_handling
      step.timeout = selectedStepForm.timeout
      step.config = { ...selectedStepForm.config }
      step.input_mapping = { ...selectedStepForm.input_mapping }
      step.output_mapping = { ...selectedStepForm.output_mapping }
      step.input_mapping_str = selectedStepForm.input_mapping_str
      step.output_mapping_str = selectedStepForm.output_mapping_str
    }
  },
  { deep: true }
)

const saveSteps = async () => {
  if (!currentWorkflow.value) return
  
  savingSteps.value = true
  try {
    const steps = designerSteps.value.map((s, i) => ({
      name: s.name,
      step_order: i + 1,
      step_type: s.step_type,
      target_task_id: s.target_task_id,
      target_workflow_id: s.target_workflow_id,
      config: Object.keys(s.config || {}).length > 0 ? s.config : null,
      input_mapping: Object.keys(s.input_mapping || {}).length > 0 ? s.input_mapping : null,
      output_mapping: Object.keys(s.output_mapping || {}).length > 0 ? s.output_mapping : null,
      condition: s.condition || null,
      loop_config: s.step_type === 'loop' ? (s.config || null) : null,
      error_handling: s.error_handling || 'stop',
      timeout: s.timeout
    }))
    
    await workflowApi.updateSteps(currentWorkflow.value.id, steps)
    ElMessage.success('保存成功')
    loadWorkflows()
  } catch (error) {
    ElMessage.error('保存失败')
  } finally {
    savingSteps.value = false
  }
}

const runCurrentWorkflow = async () => {
  if (!currentWorkflow.value) return
  
  runningWorkflow.value = true
  try {
    await workflowApi.run(currentWorkflow.value.id)
    ElMessage.success('工作流已提交执行')
  } catch (error) {
    ElMessage.error('提交工作流失败')
  } finally {
    runningWorkflow.value = false
  }
}

onMounted(() => {
  loadWorkflows()
})
</script>

<style scoped>
.workflows-page {
  padding: 0;
}

.workflow-name {
  color: #409eff;
  font-weight: 500;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
}

.workflow-name:hover {
  color: #66b1ff;
}

.workflow-designer {
  height: calc(100vh - 120px);
  display: flex;
  flex-direction: column;
}

.designer-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 20px;
  border-bottom: 1px solid #ebeef5;
  background: #fafafa;
}

.designer-body {
  flex: 1;
  display: flex;
  overflow: hidden;
}

.node-panel {
  width: 280px;
  border-right: 1px solid #ebeef5;
  background: #fafafa;
  overflow-y: auto;
}

.panel-title {
  padding: 12px 16px;
  font-weight: 600;
  color: #303133;
  border-bottom: 1px solid #ebeef5;
  display: flex;
  align-items: center;
  gap: 8px;
}

.node-group {
  padding: 10px;
}

.group-title {
  font-size: 12px;
  color: #909399;
  margin-bottom: 8px;
  padding: 0 8px;
}

.draggable-node {
  display: flex;
  align-items: center;
  padding: 10px 12px;
  margin-bottom: 8px;
  background: #fff;
  border: 1px solid #dcdfe6;
  border-radius: 6px;
  cursor: grab;
  transition: all 0.2s;
}

.draggable-node:hover {
  border-color: #409eff;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.2);
}

.draggable-node:active {
  cursor: grabbing;
}

.node-icon {
  width: 36px;
  height: 36px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 18px;
}

.node-info {
  margin-left: 12px;
  flex: 1;
}

.node-name {
  font-weight: 500;
  color: #303133;
  font-size: 14px;
}

.node-desc {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.canvas-area {
  flex: 1;
  background: #f5f7fa;
  overflow-y: auto;
  padding: 20px;
  position: relative;
}

.canvas-flow {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-height: 100%;
}

.flow-step {
  width: 280px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  margin-bottom: 20px;
  position: relative;
  border: 2px solid transparent;
  transition: all 0.2s;
}

.flow-step:hover {
  box-shadow: 0 4px 16px rgba(64, 158, 255, 0.2);
}

.flow-step.selected {
  border-color: #409eff;
  box-shadow: 0 4px 20px rgba(64, 158, 255, 0.3);
}

.step-header {
  padding: 10px 16px;
  border-radius: 6px 6px 0 0;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.step-header .el-icon {
  font-size: 16px;
}

.step-type-text {
  margin-left: 8px;
  font-weight: 500;
}

.step-delete {
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
}

.step-delete:hover {
  background: rgba(255, 255, 255, 0.2);
}

.step-body {
  padding: 14px 16px;
}

.step-name {
  font-weight: 500;
  color: #303133;
  font-size: 14px;
  margin-bottom: 6px;
}

.step-details {
  font-size: 12px;
  color: #909399;
}

.step-order {
  position: absolute;
  top: 50%;
  left: -30px;
  transform: translateY(-50%);
  width: 24px;
  height: 24px;
  background: #409eff;
  color: #fff;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 500;
}

.empty-canvas {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 80px 40px;
  color: #909399;
  border: 2px dashed #dcdfe6;
  border-radius: 12px;
  background: #fff;
}

.empty-canvas .el-icon {
  font-size: 48px;
  margin-bottom: 16px;
  color: #c0c4cc;
}

.property-panel {
  width: 320px;
  border-left: 1px solid #ebeef5;
  background: #fff;
  display: flex;
  flex-direction: column;
}

.property-content {
  flex: 1;
  padding: 16px;
  overflow-y: auto;
}

.property-empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #909399;
}

.property-empty .el-icon {
  font-size: 48px;
  margin-bottom: 12px;
  color: #c0c4cc;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

:deep(.el-divider__text) {
  font-weight: 500;
  color: #606266;
  font-size: 12px;
}
</style>
