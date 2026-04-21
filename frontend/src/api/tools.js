import api from './index'

/**
 * 获取SSH密钥状态
 */
export function getSSHKeyStatus() {
  return api.get('/tools/ssh-key/status')
}

/**
 * 生成SSH密钥对
 */
export function generateSSHKey() {
  return api.post('/tools/ssh-key/generate')
}

/**
 * 分发SSH公钥到目标机器
 */
export function distributeSSHKey(data) {
  return api.post('/tools/ssh-key/distribute', data)
}

/**
 * 批量分发SSH公钥
 * @param {FormData} formData - 包含CSV文件的FormData
 */
export function batchDistributeSSHKey(formData) {
  return api.post('/tools/ssh-key/batch-distribute', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}