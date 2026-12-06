import axios from 'axios'

const instance = axios.create({
  baseURL: '/api',
  timeout: 10000
})

instance.interceptors.response.use(
  response => response.data,
  error => {
    console.error('API Error:', error)
    return Promise.reject(error)
  }
)

export const supplierApi = {
  getAll: () => instance.get('/suppliers'),
  getById: id => instance.get(`/suppliers/${id}`),
  create: data => instance.post('/suppliers', data),
  update: (id, data) => instance.put(`/suppliers/${id}`, data),
  delete: id => instance.delete(`/suppliers/${id}`)
}

export const partApi = {
  getAll: () => instance.get('/parts'),
  getById: id => instance.get(`/parts/${id}`),
  create: data => instance.post('/parts', data),
  update: (id, data) => instance.put(`/parts/${id}`, data),
  delete: id => instance.delete(`/parts/${id}`)
}

export const inquiryApi = {
  getAll: () => instance.get('/inquiries'),
  getById: id => instance.get(`/inquiries/${id}`),
  create: data => instance.post('/inquiries', data),
  update: (id, data) => instance.put(`/inquiries/${id}`, data),
  delete: id => instance.delete(`/inquiries/${id}`),
  getByStatus: status => instance.get(`/inquiries/status/${status}`)
}

export const quotationApi = {
  getAll: () => instance.get('/quotations'),
  getById: id => instance.get(`/quotations/${id}`),
  create: data => instance.post('/quotations', data),
  update: (id, data) => instance.put(`/quotations/${id}`, data),
  delete: id => instance.delete(`/quotations/${id}`),
  getByInquiryId: inquiryId => instance.get(`/quotations/inquiry/${inquiryId}`),
  getBySupplierId: supplierId => instance.get(`/quotations/supplier/${supplierId}`)
}

export const searchApi = {
  searchSuppliers: (query, limit = 10) => instance.get(`/search/suppliers?query=${encodeURIComponent(query)}&limit=${limit}`),
  searchParts: (query, limit = 10) => instance.get(`/search/parts?query=${encodeURIComponent(query)}&limit=${limit}`),
  intelligentSearch: (query) => instance.post('/search/intelligent', { query })
}
