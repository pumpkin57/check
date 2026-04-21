import request from './index'

export function getDictionaries(filters = {}) {
  return request.get('/dictionaries/', { params: filters })
}

export function getDictionary(id) {
  return request.get(`/dictionaries/${id}`)
}

export function getDictionaryByKey(key) {
  return request.get(`/dictionaries/by-key/${key}`)
}

export function createDictionary(data) {
  return request.post('/dictionaries/', data)
}

export function updateDictionary(id, data) {
  return request.put(`/dictionaries/${id}`, data)
}

export function deleteDictionary(id) {
  return request.delete(`/dictionaries/${id}`)
}