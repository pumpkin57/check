import api from './index'

// 系统管理
export const getSystems = () => api.get('/systems/')
export const getSystem = (id) => api.get(`/systems/${id}`)
export const createSystem = (data) => api.post('/systems/', data)
export const updateSystem = (id, data) => api.put(`/systems/${id}`, data)
export const deleteSystem = (id) => api.delete(`/systems/${id}`)

// 环境管理
export const getEnvironments = (systemId) => {
  const params = systemId ? { system_id: systemId } : {}
  return api.get('/systems/environments/', { params })
}
export const createEnvironment = (data) => api.post('/systems/environments/', data)
export const updateEnvironment = (id, data) => api.put(`/systems/environments/${id}`, data)
export const deleteEnvironment = (id) => api.delete(`/systems/environments/${id}`)