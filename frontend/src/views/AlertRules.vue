<template>
  <div class="alert-rules-page">
    <el-tabs v-model="activeTab" type="card">
      <el-tab-pane label="告警规则" name="rules">
        <el-card style="margin-bottom: 20px;">
          <el-form :inline="true" :model="searchForm">
            <el-form-item label="状态">
              <el-select v-model="searchForm.is_enabled" placeholder="全部" clearable style="width: 120px;">
                <el-option label="启用" :value="true" />
                <el-option label="禁用" :value="false" />
              </el-select>
            </el-form-item>
            <el-form-item label="告警级别">
              <el-select v-model="searchForm.severity" placeholder="全部" clearable style="width: 120px;">
                <el-option label="低级" value="low" />
                <el-option label="中级" value="medium" />
                <el-option label="高级" value="high" />
                <el-option label="紧急" value="critical" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="searchRules">
                <el-icon><Search /></el-icon>
                搜索
              </el-button>
              <el-button @click="resetSearch">重置</el-button>
            </el-form-item>
            <el-form-item style="float: right;">
              <el-button type="primary" @click="showCreateDialog">
                <el-icon><Plus /></el-icon>
                新建规则
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <el-card>
          <el-table :data="alertRules" stripe v-loading="loadingRules">
            <el-table-column prop="name" label="规则名称" min-width="180">
              <template #default="{ row }">
                <span class="rule-name" @click="viewRuleDetail(row)">
                  <el-icon><Bell /></el-icon>
                  {{ row.name }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="severity" label="告警级别" width="100">
              <template #default="{ row }">
                <el-tag :type="getSeverityTag(row.severity)" size="small" effect="dark">
                  {{ getSeverityText(row.severity) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="condition_type" label="触发条件" width="150">
              <template #default="{ row }">
                <el-tag size="small">{{ getConditionTypeText(row.condition_type) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="condition" label="条件配置" min-width="200" show-overflow-tooltip>
              <template #default="{ row }">
                <span class="condition-text">{{ formatCondition(row) }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="consecutive_failures" label="连续失败" width="100">
              <template #default="{ row }">
                {{ row.consecutive_failures || 1 }} 次
              </template>
            </el-table-column>
            <el-table-column prop="cooldown_minutes" label="静默期" width="100">
              <template #default="{ row }">
                {{ row.cooldown_minutes || 0 }} 分钟
              </template>
            </el-table-column>
            <el-table-column prop="is_enabled" label="状态" width="80">
              <template #default="{ row }">
                <el-switch
                  v-model="row.is_enabled"
                  @change="(val) => toggleRule(row, val)"
                  active-text="启用"
                  inactive-text="禁用"
                />
              </template>
            </el-table-column>
            <el-table-column prop="triggered_count" label="触发次数" width="100">
              <template #default="{ row }">
                <el-tag type="info" size="small">{{ row.triggered_count || 0 }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="last_triggered_at" label="最后触发" width="180">
              <template #default="{ row }">
                {{ formatTime(row.last_triggered_at) }}
              </template>
            </el-table-column>
            <el-table-column label="操作" width="200" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" text size="small" @click="editRule(row)">编辑</el-button>
                <el-button type="warning" text size="small" @click="viewHistory(row)">告警历史</el-button>
                <el-button type="danger" text size="small" @click="deleteRule(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-pagination
            v-model:current-page="paginationRules.page"
            v-model:page-size="paginationRules.page_size"
            :page-sizes="[10, 20, 50, 100]"
            :total="paginationRules.total"
            layout="total, sizes, prev, pager, next, jumper"
            style="margin-top: 20px; text-align: right;"
            @size-change="loadAlertRules"
            @current-change="loadAlertRules"
          />
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="告警历史" name="history">
        <el-card style="margin-bottom: 20px;">
          <el-form :inline="true" :model="historySearchForm">
            <el-form-item label="状态">
              <el-select v-model="historySearchForm.status" placeholder="全部" clearable style="width: 120px;">
                <el-option label="待处理" value="new" />
                <el-option label="已确认" value="acknowledged" />
                <el-option label="已关闭" value="resolved" />
              </el-select>
            </el-form-item>
            <el-form-item label="告警级别">
              <el-select v-model="historySearchForm.severity" placeholder="全部" clearable style="width: 120px;">
                <el-option label="低级" value="low" />
                <el-option label="中级" value="medium" />
                <el-option label="高级" value="high" />
                <el-option label="紧急" value="critical" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="searchHistory">
                <el-icon><Search /></el-icon>
                搜索
              </el-button>
              <el-button @click="resetHistorySearch">重置</el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <el-card>
          <el-table :data="alertHistory" stripe v-loading="loadingHistory">
            <el-table-column prop="rule_name" label="告警规则" min-width="150">
              <template #default="{ row }">
                <el-tag size="small">{{ row.rule_name || '系统' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="severity" label="告警级别" width="100">
              <template #default="{ row }">
                <el-tag :type="getSeverityTag(row.severity)" size="small" effect="dark">
                  {{ getSeverityText(row.severity) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip>
              <template #default="{ row }">
                <span class="alert-title" @click="viewHistoryDetail(row)">
                  {{ row.title }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="message" label="告警信息" min-width="250" show-overflow-tooltip>
              <template #default="{ row }">
                <span class="alert-message">{{ row.message }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getHistoryStatusTag(row.status)" size="small">
                  {{ getHistoryStatusText(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="triggered_at" label="触发时间" width="180">
              <template #default="{ row }">
                {{ formatTime(row.triggered_at) }}
              </template>
            </el-table-column>
            <el-table-column prop="acknowledged_at" label="确认时间" width="180">
              <template #default="{ row }">
                {{ formatTime(row.acknowledged_at) }}
              </template>
            </el-table-column>
            <el-table-column label="操作" width="150" fixed="right">
              <template #default="{ row }">
                <el-button
                  type="primary"
                  text
                  size="small"
                  v-if="row.status === 'new'"
                  @click="acknowledgeAlert(row)"
                >
                  确认
                </el-button>
                <el-button type="info" text size="small" @click="viewHistoryDetail(row)">
                  详情
                </el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-pagination
            v-model:current-page="paginationHistory.page"
            v-model:page-size="paginationHistory.page_size"
            :page-sizes="[10, 20, 50, 100]"
            :total="paginationHistory.total"
            layout="total, sizes, prev, pager, next, jumper"
            style="margin-top: 20px; text-align: right;"
            @size-change="loadAlertHistory"
            @current-change="loadAlertHistory"
          />
        </el-card>
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="ruleDialogVisible" :title="isEditRule ? '编辑告警规则' : '新建告警规则'" width="700px">
      <el-form :model="ruleForm" :rules="ruleRules" ref="ruleFormRef" label-width="130px">
        <el-divider content-position="left">基本信息</el-divider>
        <el-form-item label="规则名称" prop="name">
          <el-input v-model="ruleForm.name" placeholder="请输入规则名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="ruleForm.description" type="textarea" placeholder="请输入规则描述" :rows="2" />
        </el-form-item>
        <el-form-item label="告警级别" prop="severity">
          <el-select v-model="ruleForm.severity" placeholder="请选择告警级别" style="width: 100%;">
            <el-option label="低级 (low)" value="low" />
            <el-option label="中级 (medium)" value="medium" />
            <el-option label="高级 (high)" value="high" />
            <el-option label="紧急 (critical)" value="critical" />
          </el-select>
        </el-form-item>

        <el-divider content-position="left">触发条件</el-divider>
        <el-form-item label="条件类型" prop="condition_type">
          <el-select v-model="ruleForm.condition_type" placeholder="请选择条件类型" style="width: 100%;">
            <el-option label="任务执行失败" value="task_failure" />
            <el-option label="任务执行超时" value="task_timeout" />
            <el-option label="错误日志数量" value="error_count" />
            <el-option label="任务积压" value="task_queue_backlog" />
            <el-option label="脚本执行失败" value="script_failure" />
          </el-select>
        </el-form-item>

        <el-form-item label="目标任务" v-if="ruleForm.condition_type === 'task_failure' || ruleForm.condition_type === 'task_timeout'">
          <el-input v-model="ruleForm.condition_task_name" placeholder="任务名称（留空则匹配所有任务）" />
          <span style="color: #909399; font-size: 12px;">支持通配符，例如: daily_*</span>
        </el-form-item>

        <el-form-item label="连续失败次数" v-if="ruleForm.condition_type === 'task_failure'">
          <el-input-number v-model="ruleForm.consecutive_failures" :min="1" :max="100" />
          <span style="color: #909399; font-size: 12px; margin-left: 8px;">连续失败多少次后触发告警</span>
        </el-form-item>

        <el-form-item label="超时阈值（秒）" v-if="ruleForm.condition_type === 'task_timeout'">
          <el-input-number v-model="ruleForm.condition_timeout" :min="1" :max="86400" />
        </el-form-item>

        <el-form-item label="错误日志阈值" v-if="ruleForm.condition_type === 'error_count'">
          <el-input-number v-model="ruleForm.condition_error_count" :min="1" :max="10000" />
          <span style="color: #909399; font-size: 12px; margin-left: 8px;">统计窗口内错误日志数量</span>
        </el-form-item>

        <el-form-item label="统计窗口（分钟）" v-if="ruleForm.condition_type === 'error_count'">
          <el-input-number v-model="ruleForm.condition_window_minutes" :min="1" :max="1440" />
        </el-form-item>

        <el-form-item label="积压阈值" v-if="ruleForm.condition_type === 'task_queue_backlog'">
          <el-input-number v-model="ruleForm.condition_backlog" :min="1" :max="10000" />
          <span style="color: #909399; font-size: 12px; margin-left: 8px;">待处理任务数量阈值</span>
        </el-form-item>

        <el-form-item label="目标脚本" v-if="ruleForm.condition_type === 'script_failure'">
          <el-input v-model="ruleForm.condition_script_name" placeholder="脚本名称（留空则匹配所有脚本）" />
        </el-form-item>

        <el-divider content-position="left">告警配置</el-divider>
        <el-form-item label="告警标题">
          <el-input v-model="ruleForm.alert_title" placeholder="告警标题（留空则使用默认）" />
        </el-form-item>
        <el-form-item label="告警消息模板">
          <el-input v-model="ruleForm.alert_message" type="textarea" placeholder="告警消息模板" :rows="3" />
          <span style="color: #909399; font-size: 12px;">支持变量: {task_name}, {error_message}, {timestamp}</span>
        </el-form-item>
        <el-form-item label="静默期（分钟）">
          <el-input-number v-model="ruleForm.cooldown_minutes" :min="0" :max="1440" />
          <span style="color: #909399; font-size: 12px; margin-left: 8px;">同一规则触发后，多久内不再重复告警</span>
        </el-form-item>
        <el-form-item label="通知方式">
          <el-checkbox-group v-model="ruleForm.notification_methods">
            <el-checkbox label="email">邮件</el-checkbox>
            <el-checkbox label="dingtalk">钉钉</el-checkbox>
            <el-checkbox label="wechat">企业微信</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-form-item label="是否启用">
          <el-switch v-model="ruleForm.is_enabled" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="ruleDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveRule" :loading="savingRule">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="historyDetailVisible" title="告警详情" width="600px">
      <el-descriptions :column="2" border v-if="selectedHistory">
        <el-descriptions-item label="告警规则">
          <el-tag size="small">{{ selectedHistory.rule_name || '系统' }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="告警级别">
          <el-tag :type="getSeverityTag(selectedHistory.severity)" size="small" effect="dark">
            {{ getSeverityText(selectedHistory.severity) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getHistoryStatusTag(selectedHistory.status)" size="small">
            {{ getHistoryStatusText(selectedHistory.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="触发时间">
          {{ formatTime(selectedHistory.triggered_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="确认时间" v-if="selectedHistory.acknowledged_at">
          {{ formatTime(selectedHistory.acknowledged_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="确认人" v-if="selectedHistory.acknowledged_by">
          {{ selectedHistory.acknowledged_by }}
        </el-descriptions-item>
        <el-descriptions-item label="标题" :span="2">
          {{ selectedHistory.title }}
        </el-descriptions-item>
        <el-descriptions-item label="告警消息" :span="2">
          <div style="white-space: pre-wrap; word-break: break-all; max-height: 200px; overflow-y: auto;">
            {{ selectedHistory.message }}
          </div>
        </el-descriptions-item>
        <el-descriptions-item label="原始数据" :span="2" v-if="selectedHistory.raw_data">
          <div style="background: #f5f7fa; padding: 12px; border-radius: 4px; max-height: 300px; overflow-y: auto;">
            <pre style="margin: 0; white-space: pre-wrap; word-break: break-all; font-size: 12px;">
{{ JSON.stringify(selectedHistory.raw_data, null, 2) }}
            </pre>
          </div>
        </el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="historyDetailVisible = false">关闭</el-button>
        <el-button
          v-if="selectedHistory?.status === 'new'"
          type="primary"
          @click="acknowledgeAlert(selectedHistory)"
        >
          确认告警
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { alertRuleApi } from '@/api'
import {
  Search, Plus, Bell, Edit, Delete, Clock
} from '@element-plus/icons-vue'
import dayjs from 'dayjs'

const activeTab = ref('rules')

const loadingRules = ref(false)
const loadingHistory = ref(false)
const savingRule = ref(false)

const alertRules = ref([])
const alertHistory = ref([])

const searchForm = reactive({
  is_enabled: null,
  severity: ''
})

const historySearchForm = reactive({
  status: '',
  severity: ''
})

const paginationRules = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const paginationHistory = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const ruleDialogVisible = ref(false)
const isEditRule = ref(false)
const selectedRuleId = ref(null)
const ruleFormRef = ref(null)

const historyDetailVisible = ref(false)
const selectedHistory = ref(null)

const ruleForm = reactive({
  name: '',
  description: '',
  severity: 'medium',
  condition_type: 'task_failure',
  condition_task_name: '',
  condition_timeout: 300,
  condition_error_count: 10,
  condition_window_minutes: 60,
  condition_backlog: 100,
  condition_script_name: '',
  consecutive_failures: 3,
  alert_title: '',
  alert_message: '',
  cooldown_minutes: 60,
  notification_methods: ['email'],
  is_enabled: true
})

const ruleRules = {
  name: [{ required: true, message: '请输入规则名称', trigger: 'blur' }],
  severity: [{ required: true, message: '请选择告警级别', trigger: 'change' }],
  condition_type: [{ required: true, message: '请选择条件类型', trigger: 'change' }]
}

const getSeverityText = (severity) => {
  const texts = {
    low: '低级',
    medium: '中级',
    high: '高级',
    critical: '紧急'
  }
  return texts[severity] || severity
}

const getSeverityTag = (severity) => {
  const types = {
    low: 'info',
    medium: 'warning',
    high: 'danger',
    critical: 'danger'
  }
  return types[severity] || 'info'
}

const getConditionTypeText = (type) => {
  const texts = {
    task_failure: '任务执行失败',
    task_timeout: '任务执行超时',
    error_count: '错误日志数量',
    task_queue_backlog: '任务积压',
    script_failure: '脚本执行失败'
  }
  return texts[type] || type
}

const getHistoryStatusText = (status) => {
  const texts = {
    new: '待处理',
    acknowledged: '已确认',
    resolved: '已关闭'
  }
  return texts[status] || status
}

const getHistoryStatusTag = (status) => {
  const types = {
    new: 'danger',
    acknowledged: 'warning',
    resolved: 'success'
  }
  return types[status] || 'info'
}

const formatTime = (time) => {
  if (!time) return '-'
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

const formatCondition = (row) => {
  const type = row.condition_type
  const cond = typeof row.condition === 'string' ? JSON.parse(row.condition || '{}') : (row.condition || {})
  
  switch (type) {
    case 'task_failure':
      const taskName = cond.task_name || '所有任务'
      const failures = row.consecutive_failures || cond.consecutive_failures || 1
      return `${taskName} 连续失败 ${failures} 次`
    case 'task_timeout':
      const taskNameTimeout = cond.task_name || '所有任务'
      const timeout = cond.timeout_seconds || 300
      return `${taskNameTimeout} 执行超过 ${timeout} 秒`
    case 'error_count':
      const errorCount = cond.error_count || 10
      const window = cond.window_minutes || 60
      return `${window} 分钟内错误日志达到 ${errorCount} 条`
    case 'task_queue_backlog':
      const backlog = cond.backlog_threshold || 100
      return `待处理任务达到 ${backlog} 个`
    case 'script_failure':
      const scriptName = cond.script_name || '所有脚本'
      return `${scriptName} 执行失败`
    default:
      return type
  }
}

const loadAlertRules = async () => {
  loadingRules.value = true
  try {
    const params = {
      page: paginationRules.page,
      page_size: paginationRules.page_size,
      ...searchForm
    }
    if (params.is_enabled === null) delete params.is_enabled
    if (!params.severity) delete params.severity

    const res = await alertRuleApi.list(params)
    alertRules.value = res.data.items
    paginationRules.total = res.data.total
  } catch (error) {
    ElMessage.error('加载告警规则列表失败')
  } finally {
    loadingRules.value = false
  }
}

const loadAlertHistory = async () => {
  loadingHistory.value = true
  try {
    const params = {
      page: paginationHistory.page,
      page_size: paginationHistory.page_size,
      ...historySearchForm
    }
    if (!params.status) delete params.status
    if (!params.severity) delete params.severity

    const res = await alertRuleApi.getHistory(params)
    alertHistory.value = res.data.items
    paginationHistory.total = res.data.total
  } catch (error) {
    ElMessage.error('加载告警历史失败')
  } finally {
    loadingHistory.value = false
  }
}

const searchRules = () => {
  paginationRules.page = 1
  loadAlertRules()
}

const resetSearch = () => {
  searchForm.is_enabled = null
  searchForm.severity = ''
  paginationRules.page = 1
  loadAlertRules()
}

const searchHistory = () => {
  paginationHistory.page = 1
  loadAlertHistory()
}

const resetHistorySearch = () => {
  historySearchForm.status = ''
  historySearchForm.severity = ''
  paginationHistory.page = 1
  loadAlertHistory()
}

const showCreateDialog = () => {
  isEditRule.value = false
  selectedRuleId.value = null
  Object.assign(ruleForm, {
    name: '',
    description: '',
    severity: 'medium',
    condition_type: 'task_failure',
    condition_task_name: '',
    condition_timeout: 300,
    condition_error_count: 10,
    condition_window_minutes: 60,
    condition_backlog: 100,
    condition_script_name: '',
    consecutive_failures: 3,
    alert_title: '',
    alert_message: '',
    cooldown_minutes: 60,
    notification_methods: ['email'],
    is_enabled: true
  })
  ruleDialogVisible.value = true
}

const viewRuleDetail = (row) => {
  editRule(row)
}

const editRule = (row) => {
  isEditRule.value = true
  selectedRuleId.value = row.id
  
  const cond = typeof row.condition === 'string' ? JSON.parse(row.condition || '{}') : (row.condition || {})
  
  Object.assign(ruleForm, {
    name: row.name,
    description: row.description || '',
    severity: row.severity,
    condition_type: row.condition_type,
    condition_task_name: cond.task_name || '',
    condition_timeout: cond.timeout_seconds || 300,
    condition_error_count: cond.error_count || 10,
    condition_window_minutes: cond.window_minutes || 60,
    condition_backlog: cond.backlog_threshold || 100,
    condition_script_name: cond.script_name || '',
    consecutive_failures: row.consecutive_failures || cond.consecutive_failures || 1,
    alert_title: row.alert_title || '',
    alert_message: row.alert_message || '',
    cooldown_minutes: row.cooldown_minutes || 0,
    notification_methods: row.notification_methods || ['email'],
    is_enabled: row.is_enabled
  })
  ruleDialogVisible.value = true
}

const saveRule = async () => {
  if (!ruleFormRef.value) return
  
  await ruleFormRef.value.validate(async (valid) => {
    if (valid) {
      savingRule.value = true
      try {
        const condition = {}
        
        switch (ruleForm.condition_type) {
          case 'task_failure':
            condition.task_name = ruleForm.condition_task_name || null
            condition.consecutive_failures = ruleForm.consecutive_failures
            break
          case 'task_timeout':
            condition.task_name = ruleForm.condition_task_name || null
            condition.timeout_seconds = ruleForm.condition_timeout
            break
          case 'error_count':
            condition.error_count = ruleForm.condition_error_count
            condition.window_minutes = ruleForm.condition_window_minutes
            break
          case 'task_queue_backlog':
            condition.backlog_threshold = ruleForm.condition_backlog
            break
          case 'script_failure':
            condition.script_name = ruleForm.condition_script_name || null
            break
        }
        
        const data = {
          name: ruleForm.name,
          description: ruleForm.description,
          severity: ruleForm.severity,
          condition_type: ruleForm.condition_type,
          condition: condition,
          consecutive_failures: ruleForm.condition_type === 'task_failure' ? ruleForm.consecutive_failures : 1,
          alert_title: ruleForm.alert_title,
          alert_message: ruleForm.alert_message,
          cooldown_minutes: ruleForm.cooldown_minutes,
          notification_methods: ruleForm.notification_methods,
          is_enabled: ruleForm.is_enabled
        }
        
        if (isEditRule.value) {
          await alertRuleApi.update(selectedRuleId.value, data)
          ElMessage.success('更新成功')
        } else {
          await alertRuleApi.create(data)
          ElMessage.success('创建成功')
        }
        
        ruleDialogVisible.value = false
        loadAlertRules()
      } catch (error) {
        ElMessage.error(isEditRule.value ? '更新失败' : '创建失败')
      } finally {
        savingRule.value = false
      }
    }
  })
}

const toggleRule = async (row, enabled) => {
  try {
    if (enabled) {
      await alertRuleApi.enable(row.id)
    } else {
      await alertRuleApi.disable(row.id)
    }
    ElMessage.success(enabled ? '已启用' : '已禁用')
  } catch (error) {
    row.is_enabled = !enabled
    ElMessage.error('操作失败')
  }
}

const deleteRule = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除告警规则 "${row.name}" 吗？`,
      '提示',
      { type: 'warning' }
    )
    await alertRuleApi.delete(row.id)
    ElMessage.success('删除成功')
    loadAlertRules()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const viewHistory = (row) => {
  historySearchForm.status = ''
  historySearchForm.severity = ''
  activeTab.value = 'history'
  loadAlertHistory()
}

const viewHistoryDetail = (row) => {
  selectedHistory.value = row
  historyDetailVisible.value = true
}

const acknowledgeAlert = async (row) => {
  try {
    await alertRuleApi.acknowledge(row.id)
    ElMessage.success('已确认')
    if (selectedHistory.value?.id === row.id) {
      selectedHistory.value.status = 'acknowledged'
      selectedHistory.value.acknowledged_at = new Date().toISOString()
    }
    loadAlertHistory()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

onMounted(() => {
  loadAlertRules()
  loadAlertHistory()
})
</script>

<style scoped>
.alert-rules-page {
  padding: 0;
}

.rule-name,
.alert-title,
.alert-message,
.condition-text {
  cursor: pointer;
}

.rule-name {
  color: #409eff;
  font-weight: 500;
  display: flex;
  align-items: center;
  gap: 4px;
}

.rule-name:hover {
  color: #66b1ff;
}

.alert-title {
  color: #303133;
  font-weight: 500;
}

.alert-title:hover {
  color: #409eff;
}

.condition-text {
  color: #606266;
  font-size: 13px;
}

:deep(.el-tabs__item) {
  font-size: 14px;
}
</style>
