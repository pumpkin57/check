<template>
  <div class="tools-container">
    <!-- 页面标题区 -->
    <header class="tools-header">
      <div class="header-icon">
        <el-icon :size="24"><Key /></el-icon>
      </div>
      <div class="header-info">
        <h1>SSH 密钥分发工具</h1>
        <p class="subtitle">自动化公钥分发，快速配置服务器免密登录</p>
      </div>
    </header>

    <!-- 主内容区 -->
    <div class="tools-grid">
      <!-- 左侧：密钥状态 + 单次分发 -->
      <div class="left-panel">
        <!-- 密钥状态卡片 -->
        <section class="panel-section key-status-section">
          <div class="section-header">
            <span class="section-label">密钥状态</span>
            <span class="status-indicator" :class="keyStatus.exists ? 'active' : 'inactive'">
              <span class="status-dot"></span>
              {{ keyStatus.exists ? '已就绪' : '未生成' }}
            </span>
          </div>

          <div v-if="keyStatus.exists" class="key-info">
            <div class="info-row">
              <span class="info-label">密钥路径</span>
              <code class="info-value">{{ keyStatus.key_path }}</code>
            </div>
            <div class="info-row">
              <span class="info-label">公钥内容</span>
              <div class="pubkey-wrapper">
                <pre class="pubkey-content">{{ keyStatus.public_key }}</pre>
                <el-button type="primary" size="small" @click="copyPublicKey" class="copy-btn">
                  <el-icon><DocumentCopy /></el-icon>
                  复制
                </el-button>
              </div>
            </div>
          </div>

          <div v-else class="empty-state">
            <el-icon :size="48" class="empty-icon"><Unlock /></el-icon>
            <p>尚未生成 SSH 密钥对</p>
            <el-button type="primary" @click="handleGenerateKey" :loading="generating">
              <el-icon><Plus /></el-icon>
              生成密钥对
            </el-button>
          </div>
        </section>

        <!-- 单次分发卡片 -->
        <section v-if="keyStatus.exists" class="panel-section distribute-section">
          <div class="section-header">
            <span class="section-label">单次分发</span>
          </div>

          <el-form :model="distributeForm" label-position="top" class="distribute-form">
            <div class="form-grid">
              <el-form-item label="目标主机" required class="form-item-host">
                <el-input v-model="distributeForm.host" placeholder="192.168.1.100">
                  <template #prefix>
                    <el-icon><Monitor /></el-icon>
                  </template>
                </el-input>
              </el-form-item>
              <el-form-item label="端口" class="form-item-port">
                <el-input-number v-model="distributeForm.port" :min="1" :max="65535" controls-position="right" />
              </el-form-item>
            </div>
            <div class="form-grid">
              <el-form-item label="用户名" required>
                <el-input v-model="distributeForm.username" placeholder="root">
                  <template #prefix>
                    <el-icon><User /></el-icon>
                  </template>
                </el-input>
              </el-form-item>
              <el-form-item label="密码" required>
                <el-input v-model="distributeForm.password" type="password" placeholder="••••••••" show-password>
                  <template #prefix>
                    <el-icon><Lock /></el-icon>
                  </template>
                </el-input>
              </el-form-item>
            </div>
            <el-form-item>
              <el-button type="primary" @click="handleDistribute" :loading="distributing" class="distribute-btn">
                <el-icon><Promotion /></el-icon>
                分发公钥
              </el-button>
            </el-form-item>
          </el-form>
        </section>
      </div>

      <!-- 右侧：批量分发 -->
      <div class="right-panel" v-if="keyStatus.exists">
        <section class="panel-section batch-section">
          <div class="section-header">
            <span class="section-label">批量分发</span>
            <el-tag size="small" type="info">支持 CSV 文件</el-tag>
          </div>

          <!-- 上传区域 -->
          <div class="upload-area">
            <el-upload
              ref="uploadRef"
              drag
              :auto-upload="false"
              :limit="1"
              accept=".csv,.txt"
              :on-change="handleFileChange"
              :on-exceed="handleExceed"
              :file-list="fileList"
              class="upload-dragger"
            >
              <div class="upload-content">
                <el-icon class="upload-icon"><Upload /></el-icon>
                <div class="upload-text">
                  <span>将 CSV 文件拖到此处，或</span>
                  <em>点击选择</em>
                </div>
                <div class="upload-hint">
                  格式：IP,端口,用户名,密码（每行一条）
                </div>
              </div>
            </el-upload>

            <div class="batch-actions">
              <el-button type="success" @click="handleBatchDistribute" :loading="batchDistributing" :disabled="!selectedFile">
                <el-icon><Promotion /></el-icon>
                开始批量分发
              </el-button>
              <el-button @click="downloadTemplate">
                <el-icon><Download /></el-icon>
                下载模板
              </el-button>
            </div>
          </div>

          <!-- 结果统计 -->
          <div v-if="batchResults.length > 0" class="result-stats">
            <div class="stat-item success">
              <span class="stat-value">{{ successCount }}</span>
              <span class="stat-label">成功</span>
            </div>
            <div class="stat-item failed">
              <span class="stat-value">{{ batchResults.length - successCount }}</span>
              <span class="stat-label">失败</span>
            </div>
            <div class="stat-item total">
              <span class="stat-value">{{ batchResults.length }}</span>
              <span class="stat-label">总计</span>
            </div>
          </div>

          <!-- 结果表格 -->
          <div v-if="batchResults.length > 0" class="result-table-wrapper">
            <el-table :data="batchResults" size="small" max-height="320" class="result-table">
              <el-table-column prop="host" label="主机" width="140" show-overflow-tooltip>
                <template #default="{ row }">
                  <div class="host-cell">
                    <el-icon><Monitor /></el-icon>
                    <span>{{ row.host }}</span>
                  </div>
                </template>
              </el-table-column>
              <el-table-column prop="port" label="端口" width="70" />
              <el-table-column prop="username" label="用户" width="80" />
              <el-table-column label="状态" width="80">
                <template #default="{ row }">
                  <el-tag :type="row.success ? 'success' : 'danger'" size="small" effect="dark">
                    {{ row.success ? '成功' : '失败' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="message" label="消息" show-overflow-tooltip>
                <template #default="{ row }">
                  <span :class="row.success ? 'msg-success' : 'msg-error'">{{ row.message }}</span>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </section>
      </div>
    </div>

    <!-- 结果弹窗 -->
    <el-dialog v-model="resultVisible" title="分发结果" width="400px" class="result-dialog">
      <div class="dialog-result">
        <div class="result-icon" :class="result?.success ? 'success' : 'error'">
          <el-icon :size="48">
            <SuccessFilled v-if="result?.success" />
            <CircleCloseFilled v-else />
          </el-icon>
        </div>
        <h3>{{ result?.success ? '分发成功' : '分发失败' }}</h3>
        <p class="result-message">{{ result?.message }}</p>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Key, DocumentCopy, Unlock, Plus, Monitor, User, Lock,
  Promotion, Upload, Download, SuccessFilled, CircleCloseFilled
} from '@element-plus/icons-vue'
import { getSSHKeyStatus, generateSSHKey, distributeSSHKey, batchDistributeSSHKey } from '@/api/tools'

const keyStatus = ref({
  exists: false,
  key_path: null,
  public_key: null
})

const generating = ref(false)
const distributing = ref(false)
const batchDistributing = ref(false)
const resultVisible = ref(false)
const result = ref(null)
const selectedFile = ref(null)
const fileList = ref([])
const batchResults = ref([])
const uploadRef = ref(null)

const distributeForm = ref({
  host: '',
  port: 22,
  username: '',
  password: ''
})

const successCount = computed(() => batchResults.value.filter(r => r.success).length)

async function loadKeyStatus() {
  try {
    keyStatus.value = await getSSHKeyStatus()
  } catch (e) {
    console.error('获取密钥状态失败', e)
  }
}

async function handleGenerateKey() {
  generating.value = true
  try {
    const res = await generateSSHKey()
    ElMessage.success(res.message)
    await loadKeyStatus()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '生成失败')
  } finally {
    generating.value = false
  }
}

async function handleDistribute() {
  if (!distributeForm.value.host || !distributeForm.value.username || !distributeForm.value.password) {
    ElMessage.warning('请填写完整信息')
    return
  }

  distributing.value = true
  try {
    const res = await distributeSSHKey(distributeForm.value)
    result.value = { success: true, message: res.message }
    resultVisible.value = true
    distributeForm.value.password = ''
  } catch (e) {
    result.value = { success: false, message: e.response?.data?.detail || '分发失败' }
    resultVisible.value = true
  } finally {
    distributing.value = false
  }
}

function handleFileChange(file) {
  selectedFile.value = file.raw
  fileList.value = [file]
}

function handleExceed() {
  ElMessage.warning('只能上传一个文件')
}

async function handleBatchDistribute() {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择文件')
    return
  }

  batchDistributing.value = true
  batchResults.value = []

  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    const results = await batchDistributeSSHKey(formData)
    batchResults.value = results

    const success = results.filter(r => r.success).length
    ElMessage.success(`批量分发完成：成功 ${success} 台，失败 ${results.length - success} 台`)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '批量分发失败')
  } finally {
    batchDistributing.value = false
    uploadRef.value?.clearFiles()
    fileList.value = []
    selectedFile.value = null
  }
}

function downloadTemplate() {
  const content = `# SSH公钥批量分发模板
# 格式：IP,端口,用户名,密码
192.168.1.100,22,root,your_password
192.168.1.101,22,root,your_password
`
  const blob = new Blob([content], { type: 'text/csv' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'ssh_batch_template.csv'
  a.click()
  URL.revokeObjectURL(url)
}

function copyPublicKey() {
  if (keyStatus.value.public_key) {
    navigator.clipboard.writeText(keyStatus.value.public_key)
    ElMessage.success('公钥已复制到剪贴板')
  }
}

onMounted(() => {
  loadKeyStatus()
})
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

.tools-container {
  padding: 0;
  min-height: calc(100vh - 96px);
  color: var(--color-text-primary);
  background: var(--color-bg-primary);
}

/* 页面标题 */
.tools-header {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 24px 32px;
  background: var(--color-bg-card);
  border-bottom: 1px solid var(--color-border-light);
}

.header-icon {
  width: 48px;
  height: 48px;
  background: var(--color-primary-gradient);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.header-info h1 {
  margin: 0;
  font-family: 'DM Sans', sans-serif;
  font-size: 22px;
  font-weight: 700;
  color: var(--color-text-primary);
}

.subtitle {
  margin: 4px 0 0;
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  color: var(--color-text-muted);
}

/* 主布局 */
.tools-grid {
  display: grid;
  grid-template-columns: 400px 1fr;
  gap: 24px;
  padding: 24px 32px;
}

@media (max-width: 1200px) {
  .tools-grid {
    grid-template-columns: 1fr;
  }
}

/* 面板区块 */
.panel-section {
  background: var(--color-bg-card);
  border-radius: 16px;
  border: 1px solid var(--color-border-light);
  overflow: hidden;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  background: var(--color-bg-primary);
  border-bottom: 1px solid var(--color-border-light);
}

.section-label {
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  font-weight: 600;
  color: var(--color-primary);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

/* 状态指示器 */
.status-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 12px;
  border-radius: 20px;
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  font-weight: 500;
}

.status-indicator.active {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.status-indicator.inactive {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

/* 密钥信息 */
.key-info {
  padding: 20px;
}

.info-row {
  margin-bottom: 16px;
}

.info-row:last-child {
  margin-bottom: 0;
}

.info-label {
  display: block;
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  color: var(--color-text-muted);
  margin-bottom: 6px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.info-value {
  display: block;
  padding: 10px 14px;
  background: var(--color-bg-primary);
  border-radius: 8px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  color: var(--color-primary);
  border: 1px solid var(--color-border);
}

.pubkey-wrapper {
  position: relative;
}

.pubkey-content {
  margin: 0;
  padding: 14px;
  background: var(--color-bg-primary);
  border-radius: 8px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--color-text-secondary);
  border: 1px solid var(--color-border);
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 120px;
  overflow-y: auto;
}

.copy-btn {
  position: absolute;
  top: 8px;
  right: 8px;
}

/* 空状态 */
.empty-state {
  padding: 40px 20px;
  text-align: center;
}

.empty-icon {
  color: var(--color-text-muted);
  margin-bottom: 16px;
}

.empty-state p {
  font-family: 'DM Sans', sans-serif;
  color: var(--color-text-muted);
  margin-bottom: 20px;
}

/* 分发表单 */
.distribute-section {
  margin-top: 24px;
}

.distribute-form {
  padding: 20px;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.form-item-host {
  grid-column: 1;
}

.form-item-port {
  grid-column: 2;
}

.distribute-form :deep(.el-form-item__label) {
  font-family: 'DM Sans', sans-serif;
  color: var(--color-text-secondary);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.distribute-form :deep(.el-input__wrapper) {
  background: var(--color-bg-primary);
  border: 1px solid var(--color-border);
  box-shadow: none;
}

.distribute-form :deep(.el-input__wrapper:hover),
.distribute-form :deep(.el-input__wrapper.is-focus) {
  border-color: var(--color-primary);
}

.distribute-form :deep(.el-input__inner) {
  color: var(--color-text-primary);
}

.distribute-form :deep(.el-input-number) {
  width: 100%;
}

.distribute-btn {
  width: 100%;
  height: 44px;
  background: var(--color-primary-gradient);
  border: none;
  color: white;
  font-family: 'DM Sans', sans-serif;
  font-weight: 600;
}

.distribute-btn:hover {
  opacity: 0.9;
}

/* 批量分发区域 */
.batch-section {
  min-height: 100%;
}

.upload-area {
  padding: 20px;
}

.upload-dragger :deep(.el-upload-dragger) {
  background: var(--color-bg-primary);
  border: 2px dashed var(--color-border);
  border-radius: 12px;
  transition: all 0.3s;
}

.upload-dragger :deep(.el-upload-dragger:hover) {
  border-color: var(--color-primary);
  background: var(--color-bg-hover);
}

.upload-content {
  padding: 30px;
  text-align: center;
}

.upload-icon {
  font-size: 48px;
  color: var(--color-primary);
  margin-bottom: 12px;
}

.upload-text {
  font-family: 'DM Sans', sans-serif;
  color: var(--color-text-secondary);
  font-size: 14px;
}

.upload-text em {
  color: var(--color-primary);
  font-style: normal;
}

.upload-hint {
  margin-top: 8px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--color-text-muted);
}

.batch-actions {
  display: flex;
  gap: 12px;
  margin-top: 16px;
}

.batch-actions .el-button {
  flex: 1;
}

/* 结果统计 */
.result-stats {
  display: flex;
  gap: 16px;
  padding: 0 20px 16px;
}

.stat-item {
  flex: 1;
  text-align: center;
  padding: 12px;
  background: var(--color-bg-primary);
  border-radius: 8px;
}

.stat-value {
  display: block;
  font-family: 'JetBrains Mono', monospace;
  font-size: 28px;
  font-weight: 700;
}

.stat-label {
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  color: var(--color-text-muted);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.stat-item.success .stat-value {
  color: var(--color-success);
}

.stat-item.failed .stat-value {
  color: var(--color-danger);
}

.stat-item.total .stat-value {
  color: var(--color-primary);
}

/* 结果表格 */
.result-table-wrapper {
  padding: 0 20px 20px;
}

.host-cell {
  display: flex;
  align-items: center;
  gap: 8px;
  font-family: 'JetBrains Mono', monospace;
}

.result-table {
  background: transparent;
}

.result-table :deep(.el-table__header-wrapper th) {
  background: #f5f3ff;
  color: var(--color-text-muted);
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.result-table :deep(.el-table__body-wrapper) {
  background: transparent;
}

.result-table :deep(.el-table__row) {
  background: transparent;
}

.result-table :deep(.el-table__row--striped) {
  background: var(--color-bg-primary);
}

.result-table :deep(td) {
  border-bottom: 1px solid var(--color-border-light);
  color: var(--color-text-secondary);
}

.msg-success {
  color: var(--color-success);
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
}

.msg-error {
  color: var(--color-danger);
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
}

/* 结果弹窗 */
.result-dialog :deep(.el-dialog) {
  background: var(--color-bg-card);
  border: 1px solid var(--color-border);
}

.result-dialog :deep(.el-dialog__title) {
  color: var(--color-text-primary);
}

.dialog-result {
  text-align: center;
  padding: 20px 0;
}

.result-icon {
  margin-bottom: 16px;
}

.result-icon.success {
  color: var(--color-success);
}

.result-icon.error {
  color: var(--color-danger);
}

.dialog-result h3 {
  margin: 0 0 8px;
  font-family: 'DM Sans', sans-serif;
  color: var(--color-text-primary);
}

.result-message {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  color: var(--color-text-muted);
}

/* 深色模式适配 */
.dark .panel-section {
  background: var(--color-bg-card);
  border-color: var(--color-border);
}

.dark .section-header {
  background: var(--color-bg-header);
  border-color: var(--color-border);
}

.dark .info-value {
  background: var(--color-bg-secondary);
  border-color: var(--color-border);
}

.dark .pubkey-content {
  background: var(--color-bg-secondary);
  border-color: var(--color-border);
}

.dark .result-table :deep(.el-table__header-wrapper th) {
  background: rgba(157, 141, 247, 0.1);
}

.dark .result-table :deep(td) {
  border-color: var(--color-border);
}

.dark .stat-item {
  background: var(--color-bg-secondary);
}

.dark .upload-dragger :deep(.el-upload-dragger) {
  background: var(--color-bg-secondary);
  border-color: var(--color-border);
}
</style>