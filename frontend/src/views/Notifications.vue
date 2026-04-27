<template>
  <div>
    <el-card style="margin-bottom: 20px;">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="通知类型">
          <el-select v-model="searchForm.notification_type" placeholder="全部" clearable style="width: 150px;">
            <el-option label="邮件" value="email" />
            <el-option label="钉钉" value="dingtalk" />
            <el-option label="企业微信" value="wechat" />
          </el-select>
        </el-form-item>
        <el-form-item label="发送状态">
          <el-select v-model="searchForm.status" placeholder="全部" clearable style="width: 120px;">
            <el-option label="等待发送" value="pending" />
            <el-option label="已发送" value="sent" />
            <el-option label="发送失败" value="failed" />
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
          <el-button type="primary" @click="showTestDialog">
            <el-icon><ChatDotRound /></el-icon>
            测试通知
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card>
      <el-table :data="notifications" stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="notification_type" label="类型" width="120">
          <template #default="{ row }">
            <el-tag :type="getNotificationTypeTag(row.notification_type)" size="small">
              {{ getNotificationTypeText(row.notification_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusTag(row.status)" size="small">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="subject" label="主题" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.subject || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="recipient" label="接收方" min-width="200" show-overflow-tooltip />
        <el-table-column prop="task_name" label="关联任务" min-width="150" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.task_name || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="retry_count" label="重试次数" width="100">
          <template #default="{ row }">
            {{ row.retry_count }} / {{ row.max_retries }}
          </template>
        </el-table-column>
        <el-table-column prop="sent_at" label="发送时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.sent_at) }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text size="small" @click="viewDetails(row)">
              详情
            </el-button>
            <el-button type="danger" text size="small" @click="deleteNotification(row)">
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
        @size-change="loadNotifications"
        @current-change="loadNotifications"
      />
    </el-card>

    <el-dialog v-model="testDialogVisible" title="测试通知" width="500px">
      <el-form :model="testForm" :rules="testRules" ref="testFormRef" label-width="100px">
        <el-form-item label="通知类型" prop="notification_type">
          <el-radio-group v-model="testForm.notification_type">
            <el-radio value="email">邮件</el-radio>
            <el-radio value="dingtalk">钉钉</el-radio>
            <el-radio value="wechat">企业微信</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="接收地址" prop="recipient">
          <el-input v-model="testForm.recipient" :placeholder="getRecipientPlaceholder()" />
          <div style="color: #909399; font-size: 12px; margin-top: 5px;">
            <template v-if="testForm.notification_type === 'email'">
              例如: test@example.com
            </template>
            <template v-else>
              Webhook 地址
            </template>
          </div>
        </el-form-item>
        <el-form-item label="测试消息">
          <el-input v-model="testForm.test_message" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="testDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="sendTestNotification" :loading="testing">发送测试</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailDialogVisible" title="通知详情" width="600px">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="ID">{{ selectedNotification?.id }}</el-descriptions-item>
        <el-descriptions-item label="类型">
          <el-tag :type="getNotificationTypeTag(selectedNotification?.notification_type)" size="small">
            {{ getNotificationTypeText(selectedNotification?.notification_type) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusTag(selectedNotification?.status)" size="small">
            {{ getStatusText(selectedNotification?.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="接收方">{{ selectedNotification?.recipient }}</el-descriptions-item>
        <el-descriptions-item label="主题" :span="2">{{ selectedNotification?.subject || '-' }}</el-descriptions-item>
        <el-descriptions-item label="重试次数">{{ selectedNotification?.retry_count }} / {{ selectedNotification?.max_retries }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ formatTime(selectedNotification?.created_at) }}</el-descriptions-item>
        <el-descriptions-item label="发送时间">{{ formatTime(selectedNotification?.sent_at) }}</el-descriptions-item>
        <el-descriptions-item label="内容" :span="2">
          <div style="white-space: pre-wrap; word-break: break-all; max-height: 300px; overflow-y: auto;">
            {{ selectedNotification?.content || '-' }}
          </div>
        </el-descriptions-item>
        <el-descriptions-item v-if="selectedNotification?.error_message" label="错误信息" :span="2">
          <div style="color: #f56c6c;">
            {{ selectedNotification?.error_message }}
          </div>
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { notificationApi } from '@/api'
import dayjs from 'dayjs'

const loading = ref(false)
const testing = ref(false)
const notifications = ref([])
const testDialogVisible = ref(false)
const detailDialogVisible = ref(false)
const selectedNotification = ref(null)
const testFormRef = ref(null)

const searchForm = reactive({
  notification_type: '',
  status: ''
})

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const testForm = reactive({
  notification_type: 'email',
  recipient: '',
  test_message: '这是一条来自 PyFlow 的测试通知消息。'
})

const testRules = {
  notification_type: [{ required: true, message: '请选择通知类型', trigger: 'change' }],
  recipient: [{ required: true, message: '请输入接收地址', trigger: 'blur' }]
}

const getNotificationTypeText = (type) => {
  const texts = {
    email: '邮件',
    dingtalk: '钉钉',
    wechat: '企业微信'
  }
  return texts[type] || type
}

const getNotificationTypeTag = (type) => {
  const types = {
    email: 'primary',
    dingtalk: 'success',
    wechat: 'warning'
  }
  return types[type] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    pending: '等待发送',
    sent: '已发送',
    failed: '发送失败'
  }
  return texts[status] || status
}

const getStatusTag = (status) => {
  const types = {
    pending: 'info',
    sent: 'success',
    failed: 'danger'
  }
  return types[status] || 'info'
}

const getRecipientPlaceholder = computed(() => {
  if (testForm.notification_type === 'email') {
    return '请输入邮箱地址'
  }
  return '请输入 Webhook 地址'
})

const formatTime = (time) => {
  if (!time) return '-'
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

const loadNotifications = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size,
      ...searchForm
    }
    
    if (!params.notification_type) delete params.notification_type
    if (!params.status) delete params.status

    const res = await notificationApi.list(params)
    notifications.value = res.data.items
    pagination.total = res.data.total
  } catch (error) {
    ElMessage.error('加载通知列表失败')
  } finally {
    loading.value = false
  }
}

const search = () => {
  pagination.page = 1
  loadNotifications()
}

const resetSearch = () => {
  searchForm.notification_type = ''
  searchForm.status = ''
  pagination.page = 1
  loadNotifications()
}

const showTestDialog = () => {
  testForm.notification_type = 'email'
  testForm.recipient = ''
  testForm.test_message = '这是一条来自 PyFlow 的测试通知消息。'
  testDialogVisible.value = true
}

const sendTestNotification = async () => {
  if (!testFormRef.value) return
  
  await testFormRef.value.validate(async (valid) => {
    if (valid) {
      testing.value = true
      try {
        await notificationApi.test(testForm)
        ElMessage.success('测试通知发送成功')
        testDialogVisible.value = false
      } catch (error) {
        ElMessage.error('测试通知发送失败')
      } finally {
        testing.value = false
      }
    }
  })
}

const viewDetails = (row) => {
  selectedNotification.value = row
  detailDialogVisible.value = true
}

const deleteNotification = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除这条通知记录吗？`,
      '提示',
      { type: 'warning' }
    )
    await notificationApi.delete(row.id)
    ElMessage.success('删除成功')
    loadNotifications()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

onMounted(() => {
  loadNotifications()
})
</script>
