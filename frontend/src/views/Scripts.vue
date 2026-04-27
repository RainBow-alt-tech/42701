<template>
  <div>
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
        <el-table-column prop="name" label="脚本名称" min-width="200" />
        <el-table-column prop="filename" label="文件名" min-width="200" />
        <el-table-column prop="module_name" label="模块名" min-width="150" show-overflow-tooltip />
        <el-table-column prop="entry_point" label="入口函数" width="120">
          <template #default="{ row }">
            <el-tag size="small">{{ row.entry_point }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="version" label="版本" width="100">
          <template #default="{ row }">
            <el-tag type="info" size="small">v{{ row.version }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="file_size" label="文件大小" width="100">
          <template #default="{ row }">
            {{ formatFileSize(row.file_size) }}
          </template>
        </el-table-column>
        <el-table-column prop="usage_count" label="使用次数" width="100" />
        <el-table-column prop="is_active" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
              {{ row.is_active ? '活跃' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="is_public" label="可见性" width="80">
          <template #default="{ row }">
            <el-tag :type="row.is_public ? 'primary' : 'info'" size="small">
              {{ row.is_public ? '公开' : '私有' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text size="small" @click="showUploadVersionDialog(row)">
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

    <el-dialog v-model="uploadVersionDialogVisible" title="上传新版本" width="500px">
      <el-form :model="versionForm" label-width="100px">
        <el-form-item label="当前版本">
          <el-tag>{{ selectedScript?.version }}</el-tag>
        </el-form-item>
        <el-form-item label="新版本">
          <el-input v-model="versionForm.version" placeholder="1.0.1" />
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
        <el-button type="primary" @click="uploadNewVersion" :loading="uploading">上传</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="editDialogVisible" title="编辑脚本" width="500px">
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
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { scriptApi } from '@/api'
import dayjs from 'dayjs'

const loading = ref(false)
const uploading = ref(false)
const saving = ref(false)
const scripts = ref([])
const uploadDialogVisible = ref(false)
const uploadVersionDialogVisible = ref(false)
const editDialogVisible = ref(false)
const selectedScript = ref(null)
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
  version: ''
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
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

const formatTime = (time) => {
  if (!time) return '-'
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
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
    
    await fetch(`/api/scripts/${selectedScript.value.id}/upload`, {
      method: 'POST',
      body: formData
    })
    
    ElMessage.success('版本上传成功')
    uploadVersionDialogVisible.value = false
    loadScripts()
  } catch (error) {
    ElMessage.error('上传失败')
  } finally {
    uploading.value = false
  }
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

onMounted(() => {
  loadScripts()
})
</script>
