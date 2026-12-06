<template>
  <div class="inquiry-container">
    <el-card>
      <div class="search-bar">
        <el-select v-model="statusFilter" placeholder="状态筛选" style="width: 150px;">
          <el-option label="全部" value="" />
          <el-option label="待报价" value="pending" />
          <el-option label="已完成" value="completed" />
        </el-select>
        <el-button type="primary" @click="showDialog = true">
          <el-icon><Plus /></el-icon>
          新建询价单
        </el-button>
      </div>

      <el-table :data="tableData" border style="width: 100%;">
        <el-table-column prop="inquiryCode" label="询价单编码" />
        <el-table-column prop="partCode" label="零件编码" />
        <el-table-column prop="partName" label="零件名称" />
        <el-table-column prop="quantity" label="数量" />
        <el-table-column prop="requirement" label="需求描述" />
        <el-table-column prop="targetPrice" label="目标价格">
          <template #default="scope">
            ¥{{ scope.row.targetPrice || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态">
          <template #default="scope">
            <el-tag :type="scope.row.status === 'pending' ? 'warning' : 'success'">
              {{ scope.row.status === 'pending' ? '待报价' : '已完成' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作">
          <template #default="scope">
            <el-button size="small" @click="editInquiry(scope.row)">编辑</el-button>
            <el-button size="small" @click="viewQuotations(scope.row)">查看报价</el-button>
            <el-button size="small" type="danger" @click="deleteInquiry(scope.row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog :title="isEdit ? '编辑询价单' : '新建询价单'" v-model="showDialog" width="500px">
      <el-form :model="formData" label-width="100px">
        <el-form-item label="选择零件" required>
          <el-select v-model="formData.partId" placeholder="请选择零件">
            <el-option v-for="part in parts" :key="part.id" :label="part.partName" :value="part.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="数量" required>
          <el-input-number v-model="formData.quantity" :min="1" />
        </el-form-item>
        <el-form-item label="需求描述">
          <el-input v-model="formData.requirement" type="textarea" />
        </el-form-item>
        <el-form-item label="目标价格">
          <el-input v-model="formData.targetPrice" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" @click="saveInquiry">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog title="报价列表" v-model="showQuotationDialog" width="700px">
      <el-table :data="quotationList" border style="width: 100%;">
        <el-table-column prop="quotationCode" label="报价单编码" />
        <el-table-column prop="supplierName" label="供应商" />
        <el-table-column prop="unitPrice" label="单价">
          <template #default="scope">¥{{ scope.row.unitPrice }}</template>
        </el-table-column>
        <el-table-column prop="totalPrice" label="总价">
          <template #default="scope">¥{{ scope.row.totalPrice }}</template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" />
        <el-table-column prop="status" label="状态">
          <template #default="scope">
            <el-tag :type="scope.row.status === 'accepted' ? 'success' : 'info'">
              {{ scope.row.status === 'accepted' ? '已采纳' : '待处理' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { inquiryApi, partApi, quotationApi } from '../api'

const tableData = ref([])
const parts = ref([])
const statusFilter = ref('')
const showDialog = ref(false)
const showQuotationDialog = ref(false)
const quotationList = ref([])
const isEdit = ref(false)

const formData = ref({
  id: null,
  inquiryCode: '',
  partId: null,
  partCode: '',
  partName: '',
  quantity: 1,
  requirement: '',
  targetPrice: null,
  status: 'pending'
})

const loadInquiries = async () => {
  try {
    let data = await inquiryApi.getAll()
    if (statusFilter.value) {
      data = data.filter(item => item.status === statusFilter.value)
    }
    tableData.value = data
  } catch (error) {
    ElMessage.error('加载失败')
  }
}

const loadParts = async () => {
  try {
    parts.value = await partApi.getAll()
  } catch (error) {
    ElMessage.error('加载零件失败')
  }
}

const showForm = (data = null) => {
  isEdit.value = !!data
  if (data) {
    formData.value = { ...data }
  } else {
    formData.value = {
      id: null,
      inquiryCode: '',
      partId: null,
      partCode: '',
      partName: '',
      quantity: 1,
      requirement: '',
      targetPrice: null,
      status: 'pending'
    }
  }
  showDialog.value = true
}

const editInquiry = (row) => {
  showForm(row)
}

const saveInquiry = async () => {
  try {
    if (!formData.value.partId) {
      ElMessage.warning('请选择零件')
      return
    }
    if (!formData.value.quantity) {
      ElMessage.warning('请输入数量')
      return
    }
    if (isEdit.value) {
      await inquiryApi.update(formData.value.id, formData.value)
      ElMessage.success('更新成功')
    } else {
      await inquiryApi.create(formData.value)
      ElMessage.success('创建成功')
    }
    showDialog.value = false
    loadInquiries()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const deleteInquiry = async (row) => {
  try {
    await inquiryApi.delete(row.id)
    ElMessage.success('删除成功')
    loadInquiries()
  } catch (error) {
    ElMessage.error('删除失败')
  }
}

const viewQuotations = async (row) => {
  try {
    quotationList.value = await quotationApi.getByInquiryId(row.id)
    showQuotationDialog.value = true
  } catch (error) {
    ElMessage.error('加载报价失败')
  }
}

watch(statusFilter, loadInquiries)

onMounted(() => {
  loadInquiries()
  loadParts()
})
</script>

<style scoped>
.inquiry-container {
  padding: 20px;
}

.search-bar {
  display: flex;
  justify-content: space-between;
  margin-bottom: 20px;
}
</style>
