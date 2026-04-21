import request from './index'

export function getIntegrations(filters = {}) {
  return request.get('/integrations/', { params: filters })
}

export function getIntegration(id) {
  return request.get(`/integrations/${id}`)
}

export function createIntegration(data) {
  return request.post('/integrations/', data)
}

export function updateIntegration(id, data) {
  return request.put(`/integrations/${id}`, data)
}

export function deleteIntegration(id) {
  return request.delete(`/integrations/${id}`)
}

export function testIntegration(id) {
  return request.post(`/integrations/${id}/test`)
}

// 指标配置
export function getIntegrationMetrics(integrationId) {
  return request.get(`/integrations/${integrationId}/metrics/`)
}

export function createIntegrationMetric(integrationId, data) {
  return request.post(`/integrations/${integrationId}/metrics/`, data)
}

export function deleteIntegrationMetric(integrationId, metricId) {
  return request.delete(`/integrations/${integrationId}/metrics/${metricId}`)
}