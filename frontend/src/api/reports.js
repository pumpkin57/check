import api from './index'

export const getReports = (params) => api.get('/reports/', { params })
export const getReport = (id) => api.get(`/reports/${id}`)
export const generateReport = (data) => api.post('/reports/generate', data)
export const deleteReport = (id) => api.delete(`/reports/${id}`)