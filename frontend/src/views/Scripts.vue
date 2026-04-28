<template>
  <div class="scripts-page">
    <el-card style="margin-bottom: 20px;">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="关键词">
          <el-input v-model="searchForm.keyword" placeholder="搜索脚本名称/文件名" clearable style="width: 200px;" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.is_active" placeholder="全部" clearable style="width: 120px;">
            <el-option label="活跃" :value="true" />
            <el-option label="禁用" :value="false" />
          </el-select>
        </el-form-item>
        <el-form-item label="可见性">
          <el-select v-model="searchForm.is_public" placeholder="全部" clearable style="width: 120px;">
            <el-option label="公开" :value="true" />
            <el-option label="私有" :value="false" />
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
          <el-button type="primary" @click="showUploadDialog">
            <el-icon><Upload /></el-icon>
            上传脚本
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card>
      <el-table :data="scripts" stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="脚本名称" min-width="200">
          <template #default="{ row }">
            <span class="script-name" @click="viewDetail(row)">
              <el-icon><Document /></el-icon>
              {{ row.name }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="filename" label="文件名" min-width="180" />
        <el-table-column prop="entry_point" label="入口函数" width="120">
          <template #default="{ row }">
            <el-tag size="small">{{ row.entry_point }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="version" label="版本" width="120">
          <template #default="{ row }">
            <el-tag type="primary" size="small" effect="dark">v{{ row.version }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="file_size" label="文件大小" width="100">
          <template #default="{ row }">
            {{ formatFileSize(row.file_size) }}
          </template>
        </el-table-column>
        <el-table-column prop="usage_count" label="使用次数" width="100">
          <template #default="{ row }">
            <el-tag type="info" size="small">{{ row.usage_count }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="is_active" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
              {{ row.is_active ? '活跃' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="320" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text size="small" @click="viewVersions(row)">
              <el-icon><Clock /></el-icon>
              版本历史
            </el-button>
            <el-button type="primary" text size="small" @click="showUploadVersionDialog(row)">
              <el-icon><Upload /></el-icon>
              上传版本
            </el-button>
            <el-button type="primary" text size="small" @click="editScript(row)">
              编辑
            </el-button>
            <el-button type="danger" text size="small" @click="deleteScript(row)">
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
        @size-change="loadScripts"
        @current-change="loadScripts"
      />
    </el-card>

    <el-dialog v-model="uploadDialogVisible" title="上传脚本" width="600px">
      <el-form :model="uploadForm" :rules="uploadRules" ref="uploadFormRef" label-width="100px">
        <el-form-item label="脚本名称" prop="name">
          <el-input v-model="uploadForm.name" placeholder="请输入脚本名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="uploadForm.description" type="textarea" placeholder="请输入脚本描述" :rows="2" />
        </el-form-item>
        <el-form-item label="入口函数">
          <el-input v-model="uploadForm.entry_point" placeholder="main" />
          <span style="color: #909399; font-size: 12px;">脚本中的入口函数名</span>
        </el-form-item>
        <el-form-item label="版本">
          <el-input v-model="uploadForm.version" placeholder="1.0.0" />
        </el-form-item>
        <el-form-item label="是否公开">
          <el-switch v-model="uploadForm.is_public" />
        </el-form-item>
        <el-form-item label="选择文件" prop="file">
          <el-upload
            v-model:file-list="fileList"
            :auto-upload="false"
            :limit="1"
            accept=".py"
            :on-change="handleFileChange"
          >
            <el-button type="primary">
              <el-icon><Upload /></el-icon>
              选择文件
            </el-button>
            <template #tip>
              <div class="el-upload__tip">只能上传 .py 格式的 Python 脚本文件</div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="uploadDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="uploadScript" :loading="uploading">上传</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="uploadVersionDialogVisible" title="上传新版本" width="600px">
      <el-form :model="versionForm" label-width="100px">
        <el-form-item label="当前版本">
          <el-tag type="primary">{{ selectedScript?.version }}</el-tag>
        </el-form-item>
        <el-form-item label="新版本号">
          <el-input v-model="versionForm.version" placeholder="1.0.1" />
        </el-form-item>
        <el-form-item label="变更日志">
          <el-input
            v-model="versionForm.change_log"
            type="textarea"
            placeholder="描述本次修改的内容..."
            :rows="3"
          />
        </el-form-item>
        <el-form-item label="入口函数">
          <el-input v-model="versionForm.entry_point" placeholder="main" />
        </el-form-item>
        <el-form-item label="选择文件">
          <el-upload
            v-model:file-list="versionFileList"
            :auto-upload="false"
            :limit="1"
            accept=".py"
            :on-change="handleVersionFileChange"
          >
            <el-button type="primary">
              <el-icon><Upload /></el-icon>
              选择文件
            </el-button>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="uploadVersionDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="uploadNewVersion" :loading="uploading">上传新版本</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="editDialogVisible" title="编辑脚本" width="550px">
      <el-form :model="editForm" label-width="100px">
        <el-form-item label="脚本名称">
          <el-input v-model="editForm.name" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="editForm.description" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="入口函数">
          <el-input v-model="editForm.entry_point" />
        </el-form-item>
        <el-form-item label="版本">
          <el-input v-model="editForm.version" />
        </el-form-item>
        <el-form-item label="是否公开">
          <el-switch v-model="editForm.is_public" />
        </el-form-item>
        <el-form-item label="是否启用">
          <el-switch v-model="editForm.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveEdit" :loading="saving">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="versionHistoryVisible" title="版本历史" width="900px">
      <template #header>
        <div class="dialog-header">
          <span>版本历史 - {{ selectedScript?.name }}</span>
          <el-button
            v-if="selectedVersions.length === 2"
            type="primary"
            size="small"
            @click="showCompareDialog"
          >
            <el-icon><RefreshRight /></el-icon>
            对比选中版本
          </el-button>
        </div>
      </template>

      <el-table :data="scriptVersions" stripe v-loading="loadingVersions" style="width: 100%">
        <el-table-column width="50" align="center">
          <template #default="{ row }">
            <el-checkbox
              v-model="row.checked"
              :disabled="selectedVersions.length >= 2 && !row.checked"
              @change="(val) => toggleVersionSelect(row, val)"
            />
          </template>
        </el-table-column>
        <el-table-column prop="version" label="版本" width="120">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'primary' : 'info'" size="small" effect="dark">
              v{{ row.version }}
            </el-tag>
            <el-tag v-if="row.is_active" type="success" size="small" style="margin-left: 8px;">
              当前
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="filename" label="文件名" min-width="180" />
        <el-table-column prop="file_size" label="文件大小" width="100">
          <template #default="{ row }">
            {{ formatFileSize(row.file_size) }}
          </template>
        </el-table-column>
        <el-table-column prop="entry_point" label="入口函数" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ row.entry_point }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="change_log" label="变更日志" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.change_log || '无描述' }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button
              type="warning"
              text
              size="small"
              :disabled="row.is_active"
              @click="rollbackVersion(row)"
            >
              <el-icon><Refresh /></el-icon>
              回滚
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="scriptVersions.length === 0" description="暂无版本历史" />
    </el-dialog>

    <el-dialog v-model="compareDialogVisible" title="版本对比" width="90%" :fullscreen="true">
      <template #header>
        <div class="compare-header">
          <span class="version-badge">
            <el-tag type="primary">版本 {{ compareVersion1?.version }}</el-tag>
          </span>
          <span class="vs-text">VS</span>
          <span class="version-badge">
            <el-tag type="success">版本 {{ compareVersion2?.version }}</el-tag>
          </span>
        </div>
      </template>

      <div class="compare-summary" v-if="compareResult">
        <el-descriptions :column="3" border size="small">
          <el-descriptions-item label="文件差异">
            <el-tag v-if="compareResult.differences?.lines_added > 0" type="success" size="small">
              +{{ compareResult.differences?.lines_added }} 行新增
            </el-tag>
            <el-tag v-if="compareResult.differences?.lines_removed > 0" type="danger" size="small" style="margin-left: 8px;">
              -{{ compareResult.differences?.lines_removed }} 行删除
            </el-tag>
            <el-tag v-if="compareResult.differences?.lines_added === 0 && compareResult.differences?.lines_removed === 0" type="info" size="small">
              无差异
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="版本1创建时间">
            {{ formatTime(compareResult.version1?.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="版本2创建时间">
            {{ formatTime(compareResult.version2?.created_at) }}
          </el-descriptions-item>
        </el-descriptions>
      </div>

      <div class="compare-content">
        <div class="diff-viewer" v-if="compareResult?.diff && compareResult.diff.length > 0">
          <div v-for="(line, index) in compareResult.diff" :key="index" class="diff-line" :class="getDiffLineClass(line)">
            <span class="diff-line-num">{{ index + 1 }}</span>
            <span class="diff-line-content">{{ line }}</span>
          </div>
        </div>
        <el-empty v-else description="两个版本无差异" />
      </div>
    </el-dialog>

    <el-dialog v-model="detailDialogVisible" title="脚本详情" width="700px">
      <el-descriptions :column="2" border v-if="currentScript">
        <el-descriptions-item label="脚本名称">{{ currentScript.name }}</el-descriptions-item>
        <el-descriptions-item label="当前版本">
          <el-tag type="primary" size="small" effect="dark">v{{ currentScript.version }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="文件名">{{ currentScript.filename }}</el-descriptions-item>
        <el-descriptions-item label="入口函数">{{ currentScript.entry_point }}</el-descriptions-item>
        <el-descriptions-item label="文件大小">{{ formatFileSize(currentScript.file_size) }}</el-descriptions-item>
        <el-descriptions-item label="使用次数">{{ currentScript.usage_count }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="currentScript.is_active ? 'success' : 'info'" size="small">
            {{ currentScript.is_active ? '活跃' : '禁用' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="可见性">
          <el-tag :type="currentScript.is_public ? 'primary' : 'info'" size="small">
            {{ currentScript.is_public ? '公开' : '私有' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="描述" :span="2">{{ currentScript.description || '无描述' }}</el-descriptions-item>
        <el-descriptions-item label="创建时间" :span="2">{{ formatTime(currentScript.created_at) }}</el-descriptions-item>
        <el-descriptions-item label="更新时间" :span="2">{{ formatTime(currentScript.updated_at) }}</el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="viewVersions(currentScript); detailDialogVisible = false">
          查看版本历史
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { scriptApi } from '@/api'
import {
  Search, Upload, Document, Clock, Refresh, RefreshRight,
  Edit, Delete
} from '@element-plus/icons-vue'
import dayjs from 'dayjs'

const loading = ref(false)
const uploading = ref(false)
const saving = ref(false)
const loadingVersions = ref(false)

const scripts = ref([])
const uploadDialogVisible = ref(false)
const uploadVersionDialogVisible = ref(false)
const editDialogVisible = ref(false)
const versionHistoryVisible = ref(false)
const compareDialogVisible = ref(false)
const detailDialogVisible = ref(false)

const selectedScript = ref(null)
const currentScript = ref(null)
const scriptVersions = ref([])
const selectedVersions = ref([])
const compareResult = ref(null)
const compareVersion1 = ref(null)
const compareVersion2 = ref(null)

const uploadFormRef = ref(null)
const fileList = ref([])
const versionFileList = ref([])

const searchForm = reactive({
  keyword: '',
  is_active: null,
  is_public: null
})

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const uploadForm = reactive({
  name: '',
  description: '',
  entry_point: 'main',
  version: '1.0.0',
  is_public: false,
  file: null
})

const versionForm = reactive({
  version: '',
  change_log: '',
  entry_point: 'main',
  file: null
})

const editForm = reactive({
  name: '',
  description: '',
  entry_point: '',
  version: '',
  is_public: false,
  is_active: true
})

const uploadRules = {
  name: [{ required: true, message: '请输入脚本名称', trigger: 'blur' }]
}

const formatFileSize = (bytes) => {
  if (bytes === 0 || !bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

const formatTime = (time) => {
  if (!time) return '-'
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

const getDiffLineClass = (line) => {
  if (line.startsWith('+')) return 'diff-added'
  if (line.startsWith('-')) return 'diff-removed'
  if (line.startsWith('@')) return 'diff-header'
  return ''
}

const loadScripts = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size,
      ...searchForm
    }
    if (params.is_active === null) delete params.is_active
    if (params.is_public === null) delete params.is_public
    if (!params.keyword) delete params.keyword

    const res = await scriptApi.list(params)
    scripts.value = res.data.items
    pagination.total = res.data.total
  } catch (error) {
    ElMessage.error('加载脚本列表失败')
  } finally {
    loading.value = false
  }
}

const search = () => {
  pagination.page = 1
  loadScripts()
}

const resetSearch = () => {
  searchForm.keyword = ''
  searchForm.is_active = null
  searchForm.is_public = null
  pagination.page = 1
  loadScripts()
}

const showUploadDialog = () => {
  Object.assign(uploadForm, {
    name: '',
    description: '',
    entry_point: 'main',
    version: '1.0.0',
    is_public: false
  })
  fileList.value = []
  uploadDialogVisible.value = true
}

const handleFileChange = (file) => {
  uploadForm.file = file.raw
}

const handleVersionFileChange = (file) => {
  versionForm.file = file.raw
}

const uploadScript = async () => {
  if (!uploadFormRef.value) return
  
  await uploadFormRef.value.validate(async (valid) => {
    if (valid) {
      if (!uploadForm.file) {
        ElMessage.error('请选择要上传的脚本文件')
        return
      }
      
      uploading.value = true
      try {
        const formData = new FormData()
        formData.append('name', uploadForm.name)
        formData.append('description', uploadForm.description || '')
        formData.append('version', uploadForm.version)
        formData.append('entry_point', uploadForm.entry_point)
        formData.append('is_public', uploadForm.is_public)
        formData.append('file', uploadForm.file)
        
        await fetch('/api/scripts', {
          method: 'POST',
          body: formData
        })
        
        ElMessage.success('上传成功')
        uploadDialogVisible.value = false
        loadScripts()
      } catch (error) {
        ElMessage.error('上传失败')
      } finally {
        uploading.value = false
      }
    }
  })
}

const showUploadVersionDialog = (row) => {
  selectedScript.value = row
  versionForm.version = row.version
  versionForm.entry_point = row.entry_point || 'main'
  versionForm.change_log = ''
  versionFileList.value = []
  versionForm.file = null
  uploadVersionDialogVisible.value = true
}

const uploadNewVersion = async () => {
  if (!versionForm.file) {
    ElMessage.error('请选择要上传的脚本文件')
    return
  }
  
  uploading.value = true
  try {
    const formData = new FormData()
    formData.append('version', versionForm.version)
    formData.append('file', versionForm.file)
    
    const response = await fetch(`/api/scripts/${selectedScript.value.id}/upload`, {
      method: 'POST',
      body: formData
    })
    
    if (response.ok) {
      ElMessage.success('版本上传成功')
      uploadVersionDialogVisible.value = false
      loadScripts()
    } else {
      const data = await response.json()
      ElMessage.error(data.message || '上传失败')
    }
  } catch (error) {
    ElMessage.error('上传失败')
  } finally {
    uploading.value = false
  }
}

const viewDetail = (row) => {
  currentScript.value = row
  detailDialogVisible.value = true
}

const editScript = (row) => {
  selectedScript.value = row
  Object.assign(editForm, {
    name: row.name,
    description: row.description || '',
    entry_point: row.entry_point,
    version: row.version,
    is_public: row.is_public,
    is_active: row.is_active
  })
  editDialogVisible.value = true
}

const saveEdit = async () => {
  saving.value = true
  try {
    await scriptApi.update(selectedScript.value.id, editForm)
    ElMessage.success('保存成功')
    editDialogVisible.value = false
    loadScripts()
  } catch (error) {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

const deleteScript = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除脚本 "${row.name}" 吗？`,
      '提示',
      { type: 'warning' }
    )
    await scriptApi.delete(row.id)
    ElMessage.success('删除成功')
    loadScripts()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const viewVersions = async (row) => {
  selectedScript.value = row
  scriptVersions.value = []
  selectedVersions.value = []
  versionHistoryVisible.value = true
  
  loadingVersions.value = true
  try {
    const res = await scriptApi.getVersions(row.id)
    scriptVersions.value = (res.data || []).map(v => ({ ...v, checked: false }))
  } catch (error) {
    ElMessage.error('加载版本历史失败')
  } finally {
    loadingVersions.value = false
  }
}

const toggleVersionSelect = (version, checked) => {
  if (checked) {
    if (selectedVersions.value.length < 2) {
      selectedVersions.value.push(version)
      version.checked = true
    }
  } else {
    const index = selectedVersions.value.findIndex(v => v.id === version.id)
    if (index > -1) {
      selectedVersions.value.splice(index, 1)
    }
    version.checked = false
  }
}

const showCompareDialog = async () => {
  if (selectedVersions.value.length !== 2) {
    ElMessage.warning('请选择两个版本进行对比')
    return
  }
  
  compareVersion1.value = selectedVersions.value[0]
  compareVersion2.value = selectedVersions.value[1]
  
  try {
    const res = await scriptApi.compareVersions(
      selectedScript.value.id,
      selectedVersions.value[0].id,
      selectedVersions.value[1].id
    )
    compareResult.value = res.data
    compareDialogVisible.value = true
  } catch (error) {
    ElMessage.error('加载对比数据失败')
  }
}

const rollbackVersion = async (version) => {
  try {
    await ElMessageBox.confirm(
      `确定要回滚到版本 v${version.version} 吗？\n当前版本的内容将被保存到版本历史中。`,
      '确认回滚',
      { type: 'warning' }
    )
    
    const res = await scriptApi.rollbackVersion(selectedScript.value.id, version.id)
    if (res.data.success) {
      ElMessage.success(res.data.message || '回滚成功')
      versionHistoryVisible.value = false
      loadScripts()
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('回滚失败')
    }
  }
}

onMounted(() => {
  loadScripts()
})
</script>

<style scoped>
.scripts-page {
  padding: 0;
}

.script-name {
  color: #409eff;
  font-weight: 500;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
}

.script-name:hover {
  color: #66b1ff;
}

.dialog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.compare-header {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
}

.compare-header .vs-text {
  font-size: 18px;
  font-weight: 600;
  color: #909399;
}

.compare-header .version-badge {
  display: flex;
  align-items: center;
}

.compare-summary {
  margin-bottom: 16px;
}

.compare-content {
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  overflow: hidden;
  background: #fafafa;
}

.diff-viewer {
  max-height: 500px;
  overflow-y: auto;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 13px;
}

.diff-line {
  display: flex;
  padding: 2px 12px;
  line-height: 1.6;
}

.diff-line:hover {
  background: #f5f7fa;
}

.diff-line-num {
  width: 40px;
  flex-shrink: 0;
  color: #c0c4cc;
  text-align: right;
  padding-right: 16px;
  border-right: 1px solid #e4e7ed;
  user-select: none;
}

.diff-line-content {
  flex: 1;
  padding-left: 16px;
  white-space: pre-wrap;
  word-break: break-all;
}

.diff-added {
  background: #e6ffed;
}

.diff-added .diff-line-content {
  color: #2da44e;
}

.diff-removed {
  background: #ffeef0;
}

.diff-removed .diff-line-content {
  color: #cf222e;
}

.diff-header {
  background: #f0f6ff;
}

.diff-header .diff-line-content {
  color: #656d76;
  font-weight: 600;
}
</style>
