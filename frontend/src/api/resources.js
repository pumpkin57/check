import api from './index'

export const getResources = (params) => api.get('/resources/', { params })
export const getResource = (id) => api.get(`/resources/${id}`)
export const createResource = (data) => api.post('/resources/', data)
export const updateResource = (id, data) => api.put(`/resources/${id}`, data)
export const deleteResource = (id) => api.delete(`/resources/${id}`)

// 资源监控指标配置
export const getResourceMetrics = (resourceId) => api.get(`/resources/${resourceId}/metrics`)
export const createResourceMetric = (resourceId, data) => api.post(`/resources/${resourceId}/metrics`, data)
export const deleteResourceMetric = (resourceId, configId) => api.delete(`/resources/${resourceId}/metrics/${configId}`)