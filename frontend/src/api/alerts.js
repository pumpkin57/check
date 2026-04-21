import api from './index'

// 告警规则
export const getAlertRules = (params) => api.get('/alerts/rules/', { params })
export const getAlertRule = (id) => api.get(`/alerts/rules/${id}`)
export const createAlertRule = (data) => api.post('/alerts/rules/', data)
export const updateAlertRule = (id, data) => api.put(`/alerts/rules/${id}`, data)
export const patchAlertRule = (id, data) => api.patch(`/alerts/rules/${id}`, data)
export const deleteAlertRule = (id) => api.delete(`/alerts/rules/${id}`)

// 告警记录
export const getAlerts = (params) => api.get('/alerts/', { params })
export const getAlert = (id) => api.get(`/alerts/${id}`)