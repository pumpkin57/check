import api from './index'

// 巡检任务
export const getTasks = (params) => api.get('/inspections/tasks/', { params })
export const getTask = (id) => api.get(`/inspections/tasks/${id}`)
export const createTask = (data) => api.post('/inspections/tasks/', data)
export const updateTask = (id, data) => api.put(`/inspections/tasks/${id}`, data)
export const patchTask = (id, data) => api.patch(`/inspections/tasks/${id}`, data)
export const deleteTask = (id) => api.delete(`/inspections/tasks/${id}`)
// 删除巡检结果
export const deleteResult = (id) => api.delete(`/inspections/results/${id}/`)

// 批量删除巡检结果
export const batchDeleteResults = (ids) => api.post('/inspections/results/batch-delete/', ids)

export const executeTask = (id) => api.post(`/inspections/execute/${id}`)

// 巡检结果
export const getResults = (params) => api.get('/inspections/results/', { params })