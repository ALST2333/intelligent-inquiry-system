<template>
  <div class="quotation-container">
    <el-card>
      <div class="search-bar">
        <el-select v-model="statusFilter" placeholder="状态筛选" style="width: 150px;">
          <el-option label="全部" value="" />
          <el-option label="待处理" value="submitted" />
          <el-option label="已采纳" value="accepted" />
        </el-select>
        <el-button type="primary" @click="showDialog = true">
          <el-icon><Plus /></el-icon>
          新建报价单
        </el-button>
      </div>

      <el-table :data="tableData" border style="width: 100%;">
        <el-table-column prop="quotationCode" label="报价单编码" />
        <el-table-column prop="inquiryCode" label="关联询价单" />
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
        <el-table-column label="操作">
          <template #default="scope">
            <el-button size="small" @click="editQuotation(scope.row)">编辑</el-button>
            <el-button size="small" type="success" v-if="scope.row.status !== 'accepted'" @click="acceptQuotation(scope.row)">采纳</el-button>
            <el-button size="small" type="danger" @click="deleteQuotation(scope.row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog :title="isEdit ? '编辑报价单' : '新建报价单'" v-model="showDialog" width="500px">
      <el-form :model="formData" label-width="100px">
        <el-form-item label="选择询价单" required>
          <el-select v-model="formData.inquiryId" placeholder="请选择询价单">
            <el-option v-for="inq in inquiries" :key="inq.id" :label="inq.inquiryCode + ' - ' + inq.partName" :value="inq.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="选择供应商" required>
          <el-select v-model="formData.supplierId" placeholder="请选择供应商">
            <el-option v-for="sup in suppliers" :key="sup.id" :label="sup.supplierName" :value="sup.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="单价" required>
          <el-input v-model="formData.unitPrice" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="formData.remark" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" @click="saveQuotation">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { quotationApi, inquiryApi, supplierApi } from '../api'

const tableData = ref([])
const inquiries = ref([])
const suppliers = ref([])
const statusFilter = ref('')
const showDialog = ref(false)
const isEdit = ref(false)

const formData = ref({
  id: null,
  quotationCode: '',
  inquiryId: null,
  inquiryCode: '',
  supplierId: null,
  supplierCode: '',
  supplierName: '',
  unitPrice: null,
  totalPrice: null,
  remark: '',
  status: 'submitted'
})

const loadQuotations = async () => {
  try {
    let data = await quotationApi.getAll()
    if (statusFilter.value) {
      data = data.filter(item => item.status === statusFilter.value)
    }
    tableData.value = data
  } catch (error) {
    ElMessage.error('加载失败')
  }
}

const loadInquiries = async () => {
  try {
    inquiries.value = await inquiryApi.getByStatus('pending')
  } catch (error) {
    ElMessage.error('加载询价单失败')
  }
}

const loadSuppliers = async () => {
  try {
    suppliers.value = await supplierApi.getAll()
  } catch (error) {
    ElMessage.error('加载供应商失败')
  }
}

const showForm = (data = null) => {
  isEdit.value = !!data
  if (data) {
    formData.value = { ...data }
  } else {
    formData.value = {
      id: null,
      quotationCode: '',
      inquiryId: null,
      inquiryCode: '',
      supplierId: null,
      supplierCode: '',
      supplierName: '',
      unitPrice: null,
      totalPrice: null,
      remark: '',
      status: 'submitted'
    }
  }
  showDialog.value = true
}

const editQuotation = (row) => {
  showForm(row)
}

const saveQuotation = async () => {
  try {
    if (!formData.value.inquiryId) {
      ElMessage.warning('请选择询价单')
      return
    }
    if (!formData.value.supplierId) {
      ElMessage.warning('请选择供应商')
      return
    }
    if (!formData.value.unitPrice) {
      ElMessage.warning('请输入单价')
      return
    }
    if (isEdit.value) {
      await quotationApi.update(formData.value.id, formData.value)
      ElMessage.success('更新成功')
    } else {
      await quotationApi.create(formData.value)
      ElMessage.success('创建成功')
    }
    showDialog.value = false
    loadQuotations()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const deleteQuotation = async (row) => {
  try {
    await quotationApi.delete(row.id)
    ElMessage.success('删除成功')
    loadQuotations()
  } catch (error) {
    ElMessage.error('删除失败')
  }
}

const acceptQuotation = async (row) => {
  try {
    await quotationApi.update(row.id, { ...row, status: 'accepted' })
    ElMessage.success('已采纳报价')
    loadQuotations()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

watch(statusFilter, loadQuotations)

onMounted(() => {
  loadQuotations()
  loadInquiries()
  loadSuppliers()
})
</script>

<style scoped>
.quotation-container {
  padding: 20px;
}

.search-bar {
  display: flex;
  justify-content: space-between;
  margin-bottom: 20px;
}
</style>
