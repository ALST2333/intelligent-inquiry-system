<template>
  <div class="part-container">
    <el-card>
      <div class="search-bar">
        <el-input v-model="searchText" placeholder="搜索零件名称（支持语义搜索）" style="width: 300px;" @keyup.enter="loadParts">
          <template #prefix><el-icon><Search /></el-icon></template>
          <template #append>
            <el-button @click="loadParts">普通搜索</el-button>
            <el-button type="primary" @click="semanticSearch">智能搜索</el-button>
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
            新增零件
          </el-button>
        </div>
      </div>

      <div v-if="parsedQuery" class="search-info">
        <el-tag type="info">解析结果: 名称={{parsedQuery.Name}} 规格={{parsedQuery.Specification}} 描述={{parsedQuery.Description}}</el-tag>
        <el-tag type="success">标准化名称: {{normalizedName}}</el-tag>
      </div>

      <el-table :data="tableData" border style="width: 100%;">
        <el-table-column prop="partCode" label="零件编码" />
        <el-table-column prop="code" label="物料编码" />
        <el-table-column prop="partName" label="零件名称" />
        <el-table-column prop="specification" label="规格型号" />
        <el-table-column prop="description" label="描述/材质" />
        <el-table-column prop="unit" label="单位" />
        <el-table-column prop="unitText" label="单位文本" />
        <el-table-column prop="unitPrice" label="单价" />
        <el-table-column prop="factory" label="厂家" />
        <el-table-column prop="supplier" label="供应商" />
        <el-table-column prop="classification" label="分类" />
        <el-table-column prop="score" label="匹配度" v-if="isSemanticSearch">
          <template #default="scope">
            <span>{{ (scope.row.score * 100).toFixed(2) }}%</span>
          </template>
        </el-table-column>
        <el-table-column label="操作">
          <template #default="scope">
            <el-button size="small" @click="editPart(scope.row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deletePart(scope.row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog :title="isEdit ? '编辑零件' : '新增零件'" v-model="showDialog" width="600px">
      <el-form :model="formData" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="零件编码" required>
              <el-input v-model="formData.partCode" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物料编码">
              <el-input v-model="formData.code" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="零件名称" required>
          <el-input v-model="formData.partName" />
        </el-form-item>
        <el-form-item label="规格型号">
          <el-input v-model="formData.specification" />
        </el-form-item>
        <el-form-item label="描述/材质">
          <el-input v-model="formData.description" type="textarea" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="单位">
              <el-input v-model="formData.unit" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="单位文本">
              <el-input v-model="formData.unitText" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="单价">
              <el-input v-model="formData.unitPrice" type="number" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="厂家">
              <el-input v-model="formData.factory" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="供应商">
              <el-input v-model="formData.supplier" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="订单号">
              <el-input v-model="formData.orderNo" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="合同号">
              <el-input v-model="formData.contract" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="分类">
              <el-input v-model="formData.classification" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" @click="savePart">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Plus, Upload } from '@element-plus/icons-vue'
import { partApi, searchApi } from '../api'

const tableData = ref([])
const searchText = ref('')
const showDialog = ref(false)
const isEdit = ref(false)
const parsedQuery = ref(null)
const normalizedName = ref('')
const isSemanticSearch = ref(false)

const formData = ref({
  id: null,
  partCode: '',
  code: '',
  source: '',
  partName: '',
  specification: '',
  description: '',
  unit: '',
  unitText: '',
  unitPrice: null,
  factory: '',
  supplier: '',
  orderNo: '',
  contract: '',
  contractDate: '',
  classification: ''
})

const loadParts = async () => {
  isSemanticSearch.value = false
  parsedQuery.value = null
  normalizedName.value = ''
  try {
    const data = await partApi.getAll()
    if (searchText.value) {
      tableData.value = data.filter(item => 
        item.partName.includes(searchText.value) ||
        item.specification?.includes(searchText.value) ||
        item.code?.includes(searchText.value)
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
      partCode: '',
      code: '',
      source: '',
      partName: '',
      specification: '',
      description: '',
      unit: '',
      unitText: '',
      unitPrice: null,
      factory: '',
      supplier: '',
      orderNo: '',
      contract: '',
      contractDate: '',
      classification: ''
    }
  }
  showDialog.value = true
}

const editPart = (row) => {
  showForm(row)
}

const semanticSearch = async () => {
  if (!searchText.value) {
    ElMessage.warning('请输入搜索关键词')
    return
  }
  try {
    const result = await searchApi.intelligentSearch(searchText.value)
    tableData.value = result.results
    parsedQuery.value = result.parsedQuery
    normalizedName.value = result.normalizedName
    isSemanticSearch.value = true
    ElMessage.success(`智能搜索完成，找到 ${result.results.length} 个匹配结果`)
  } catch (error) {
    ElMessage.error('智能搜索失败')
  }
}

const savePart = async () => {
  try {
    if (!formData.value.partName) {
      ElMessage.warning('请输入零件名称')
      return
    }
    if (isEdit.value) {
      await partApi.update(formData.value.id, formData.value)
      ElMessage.success('更新成功')
    } else {
      await partApi.create(formData.value)
      ElMessage.success('创建成功')
    }
    showDialog.value = false
    loadParts()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const deletePart = async (row) => {
  try {
    await partApi.delete(row.id)
    ElMessage.success('删除成功')
    loadParts()
  } catch (error) {
    ElMessage.error('删除失败')
  }
}

const downloadTemplate = async () => {
  try {
    const response = await fetch('/api/parts/import/template')
    const text = await response.text()
    const blob = new Blob([text], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'part_template.csv'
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
    const response = await fetch('/api/parts/import', {
      method: 'POST',
      body: formData
    })
    const result = await response.json()
    
    if (result.success) {
      ElMessage.success(`导入成功: ${result.successCount} 条成功, ${result.errorCount} 条失败, 索引 ${result.indexedCount || 0} 条`)
      if (result.errors && result.errors.length > 0) {
        console.log('导入错误:', result.errors)
      }
      loadParts()
    } else {
      ElMessage.error(result.message || '导入失败')
    }
  } catch (error) {
    ElMessage.error('导入失败')
  }
}

onMounted(loadParts)
</script>

<style scoped>
.part-container {
  padding: 20px;
}

.search-bar {
  display: flex;
  justify-content: space-between;
  margin-bottom: 20px;
}

.search-info {
  margin-bottom: 15px;
  display: flex;
  gap: 10px;
}
</style>