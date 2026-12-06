<template>
  <div class="supplier-container">
    <el-card>
      <div class="search-bar">
        <el-input v-model="searchText" placeholder="搜索供应商名称" style="width: 200px;" @keyup.enter="loadSuppliers">
          <template #prefix><el-icon><Search /></el-icon></template>
          <template #append>
            <el-button @click="semanticSearch">语义搜索</el-button>
          </template>
        </el-input>
        <div>
          <el-button @click="downloadTemplate">下载模板</el-button>
          <el-upload
            class="upload-demo"
            :auto-upload="false"
            :show-file-list="false"
            :on-change="handleFileChange"
            accept=".csv"
          >
            <el-button type="warning">
              <el-icon><Upload /></el-icon>
              导入CSV
            </el-button>
          </el-upload>
          <el-button type="primary" @click="showForm()">
            <el-icon><Plus /></el-icon>
            新增供应商
          </el-button>
        </div>
      </div>

      <el-table :data="tableData" border style="width: 100%;">
        <el-table-column prop="supplierCode" label="供应商编码" />
        <el-table-column prop="supplierName" label="供应商名称" />
        <el-table-column prop="contactPerson" label="联系人" />
        <el-table-column prop="phone" label="电话" />
        <el-table-column prop="email" label="邮箱" />
        <el-table-column prop="address" label="地址" />
        <el-table-column prop="status" label="状态">
          <template #default="scope">
            <el-tag :type="scope.row.status === 1 ? 'success' : 'danger'">
              {{ scope.row.status === 1 ? '正常' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作">
          <template #default="scope">
            <el-button size="small" @click="editSupplier(scope.row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteSupplier(scope.row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog :title="isEdit ? '编辑供应商' : '新增供应商'" v-model="showDialog" width="500px">
      <el-form :model="formData" label-width="100px">
        <el-form-item label="供应商名称" required>
          <el-input v-model="formData.supplierName" />
        </el-form-item>
        <el-form-item label="联系人">
          <el-input v-model="formData.contactPerson" />
        </el-form-item>
        <el-form-item label="电话">
          <el-input v-model="formData.phone" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="formData.email" />
        </el-form-item>
        <el-form-item label="地址">
          <el-input v-model="formData.address" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="formData.remark" type="textarea" />
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="formData.status" :active-value="1" :inactive-value="0" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" @click="saveSupplier">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Plus, Upload } from '@element-plus/icons-vue'
import { supplierApi, searchApi } from '../api'

const tableData = ref([])
const searchText = ref('')
const showDialog = ref(false)
const isEdit = ref(false)

const formData = ref({
  id: null,
  supplierCode: '',
  supplierName: '',
  contactPerson: '',
  phone: '',
  email: '',
  address: '',
  remark: '',
  status: 1
})

const loadSuppliers = async () => {
  try {
    const data = await supplierApi.getAll()
    if (searchText.value) {
      tableData.value = data.filter(item => 
        item.supplierName.includes(searchText.value)
      )
    } else {
      tableData.value = data
    }
  } catch (error) {
    ElMessage.error('加载失败')
  }
}

const showForm = (data = null) => {
  isEdit.value = !!data
  if (data) {
    formData.value = { ...data }
  } else {
    formData.value = {
      id: null,
      supplierCode: '',
      supplierName: '',
      contactPerson: '',
      phone: '',
      email: '',
      address: '',
      remark: '',
      status: 1
    }
  }
  showDialog.value = true
}

const editSupplier = (row) => {
  showForm(row)
}

const semanticSearch = async () => {
  if (!searchText.value) {
    ElMessage.warning('请输入搜索关键词')
    return
  }
  try {
    const data = await searchApi.searchSuppliers(searchText.value)
    tableData.value = data
    ElMessage.success(`找到 ${data.length} 个匹配结果`)
  } catch (error) {
    ElMessage.error('语义搜索失败')
  }
}

const saveSupplier = async () => {
  try {
    if (!formData.value.supplierName) {
      ElMessage.warning('请输入供应商名称')
      return
    }
    if (isEdit.value) {
      await supplierApi.update(formData.value.id, formData.value)
      ElMessage.success('更新成功')
    } else {
      await supplierApi.create(formData.value)
      ElMessage.success('创建成功')
    }
    showDialog.value = false
    loadSuppliers()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const deleteSupplier = async (row) => {
  try {
    await supplierApi.delete(row.id)
    ElMessage.success('删除成功')
    loadSuppliers()
  } catch (error) {
    ElMessage.error('删除失败')
  }
}

const downloadTemplate = async () => {
  try {
    const response = await fetch('/api/suppliers/import/template')
    const text = await response.text()
    const blob = new Blob([text], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'supplier_template.csv'
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
    ElMessage.success('模板下载成功')
  } catch (error) {
    ElMessage.error('下载失败')
  }
}

const handleFileChange = async (file) => {
  if (!file.name.endsWith('.csv')) {
    ElMessage.warning('请选择CSV文件')
    return
  }
  
  const formData = new FormData()
  formData.append('file', file.raw)
  
  try {
    const response = await fetch('/api/suppliers/import', {
      method: 'POST',
      body: formData
    })
    const result = await response.json()
    
    if (result.success) {
      ElMessage.success(`导入成功: ${result.successCount} 条成功, ${result.errorCount} 条失败`)
      if (result.errors && result.errors.length > 0) {
        console.log('导入错误:', result.errors)
      }
      loadSuppliers()
    } else {
      ElMessage.error(result.message || '导入失败')
    }
  } catch (error) {
    ElMessage.error('导入失败')
  }
}

onMounted(loadSuppliers)
</script>

<style scoped>
.supplier-container {
  padding: 20px;
}

.search-bar {
  display: flex;
  justify-content: space-between;
  margin-bottom: 20px;
}
</style>
