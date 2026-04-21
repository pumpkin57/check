<template>
  <div class="integrations-container">
    <!-- 筛选栏 -->
    <div class="filter-card">
      <div class="filter-body">
        <div class="filter-item">
          <label class="filter-label">名称</label>
          <el-input
            v-model="filters.name"
            placeholder="搜索..."
            clearable
            class="filter-input"
            @keyup.enter="loadIntegrations"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </div>
        <div class="filter-actions">
          <el-button type="primary" class="query-btn" @click="loadIntegrations">查询</el-button>
        </div>
      </div>
    </div>

    <!-- 接口表格 -->
    <div class="table-wrapper">
      <el-table
        ref="tableRef"
        :data="paginatedIntegrations"
        v-loading="loading"
       
        class="integrations-table"
        
        @selection-change="onSelectionChange"
      >
        <el-table-column type="selection" width="52" align="center" />
        <el-table-column prop="name" label="接口名称" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="name-text">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="base_url" label="接口地址" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="url-text">{{ row.base_url }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="auth_type" label="认证方式" width="100" align="center">
          <template #default="{ row }">
            <span class="auth-badge" :class="'auth-' + row.auth_type">
              {{ getAuthTypeLabel(row.auth_type) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="timeout" label="超时" width="80" align="center">
          <template #default="{ row }">
            <span class="timeout-badge">{{ row.timeout }}s</span>
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="更新时间" width="155">
          <template #default="{ row }">
            <span class="cell-time">{{ formatTime(row.updated_at || row.created_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="enabled" label="状态" width="80" align="center">
          <template #default="{ row }">
            <span class="status-dot" :class="row.enabled ? 'active' : 'inactive'"></span>
            <span class="status-text" :class="row.enabled ? 'active' : 'inactive'">
              {{ row.enabled ? '启用' : '禁用' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" fixed="right" align="center">
          <template #default="{ row }">
            <div class="action-buttons">
              <button class="action-btn execute" @click="handleTest(row)" title="测试连接">
                <el-icon :size="14"><Connection /></el-icon>
              </button>
              <button class="action-btn edit" @click="showDialog(row)" title="编辑">
                <el-icon :size="14"><Edit /></el-icon>
              </button>
              <button class="action-btn delete" @click="handleDelete(row)" title="删除">
                <el-icon :size="14"><Delete /></el-icon>
              </button>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrapper">
        <div class="batch-actions">
          <el-button
            type="danger"
            plain
            class="batch-delete-btn"
            :disabled="selectedIntegrations.length === 0"
            @click="handleBatchDelete"
          >
            <el-icon :size="16"><Delete /></el-icon>
            <span>批量删除</span>
            <span v-if="selectedIntegrations.length > 0">({{ selectedIntegrations.length }})</span>
          </el-button>
        </div>
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="integrations.length"
          layout="total, sizes, prev, pager, next, jumper"
          class="pagination"
        />
      </div>
    </div>

    <!-- 测试结果弹窗 -->
    <el-dialog v-model="testResultVisible" title="连接测试结果" width="400px" class="test-dialog">
      <div class="test-result" :class="testResult?.success ? 'success' : 'failed'">
        <div class="result-icon">
          <el-icon :size="48">
            <CircleCheck v-if="testResult?.success" />
            <CircleClose v-else />
          </el-icon>
        </div>
        <h3 class="result-title">{{ testResult?.success ? '连接成功' : '连接失败' }}</h3>
        <p class="result-message">{{ testResult?.message }}</p>
        <div v-if="testResult?.response_time" class="result-meta">
          <span class="meta-item">
            <el-icon><Timer /></el-icon>
            {{ testResult.response_time.toFixed(2) }}ms
          </span>
        </div>
      </div>
    </el-dialog>

    <!-- 编辑弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="editingIntegration ? '编辑接口' : '添加接口'"
      width="560px"
      class="integration-dialog"
      :close-on-click-modal="false"
    >
      <el-form :model="form" label-position="top" class="integration-form">
        <div class="form-section">
          <div class="section-title">基础配置</div>
          <el-form-item label="接口名称" required>
            <el-input v-model="form.name" placeholder="如：Prometheus监控" />
          </el-form-item>
          <el-form-item label="接口地址" required>
            <el-input v-model="form.base_url" placeholder="https://monitor.example.com/api" />
          </el-form-item>
        </div>

        <div class="form-section">
          <div class="section-title">认证配置</div>
          <el-form-item label="认证方式">
            <el-select v-model="form.auth_type" class="full-select" @change="resetAuthConfig">
              <el-option label="无认证" value="none" />
              <el-option label="Basic Auth" value="basic" />
              <el-option label="Bearer Token" value="token" />
              <el-option label="API Key" value="api_key" />
              <el-option label="AKSK" value="aksk" />
            </el-select>
          </el-form-item>

          <!-- Basic Auth -->
          <template v-if="form.auth_type === 'basic'">
            <el-row :gutter="16">
              <el-col :span="12">
                <el-form-item label="用户名" required>
                  <el-input v-model="form.auth_config.username" placeholder="用户名" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="密码" required>
                  <el-input v-model="form.auth_config.password" type="password" placeholder="密码" show-password />
                </el-form-item>
              </el-col>
            </el-row>
          </template>

          <!-- Bearer Token -->
          <template v-if="form.auth_type === 'token'">
            <el-form-item label="Token" required>
              <el-input v-model="form.auth_config.token" type="password" placeholder="Bearer Token" show-password />
            </el-form-item>
          </template>

          <!-- API Key -->
          <template v-if="form.auth_type === 'api_key'">
            <el-row :gutter="16">
              <el-col :span="10">
                <el-form-item label="Key名称" required>
                  <el-input v-model="form.auth_config.key_name" placeholder="X-API-Key" />
                </el-form-item>
              </el-col>
              <el-col :span="14">
                <el-form-item label="Key值" required>
                  <el-input v-model="form.auth_config.key_value" type="password" placeholder="API Key值" show-password />
                </el-form-item>
              </el-col>
            </el-row>
          </template>

          <!-- AKSK -->
          <template v-if="form.auth_type === 'aksk'">
            <el-row :gutter="16">
              <el-col :span="12">
                <el-form-item label="Access Key" required>
                  <el-input v-model="form.auth_config.access_key" placeholder="Access Key ID" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="Secret Key" required>
                  <el-input v-model="form.auth_config.secret_key" type="password" placeholder="Access Key Secret" show-password />
                </el-form-item>
              </el-col>
            </el-row>
          </template>
        </div>

        <div class="form-section">
          <div class="section-title">其他配置</div>
          <el-row :gutter="16">
            <el-col :span="8">
              <el-form-item label="超时时间">
                <el-input-number v-model="form.timeout" :min="5" :max="120" class="full-number" />
              </el-form-item>
            </el-col>
            <el-col :span="16">
              <el-form-item label="启用状态">
                <el-switch v-model="form.enabled" active-text="启用" inactive-text="禁用" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="描述说明">
            <el-input v-model="form.description" type="textarea" :rows="2" placeholder="接口用途说明" />
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="dialogVisible = false" class="cancel-btn">取消</el-button>
          <el-button type="primary" @click="handleSave" :loading="saving" class="save-btn">
            <el-icon v-if="!saving"><Check /></el-icon>
            保存
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Link, Connection, Edit, Delete, Check, CircleCheck, CircleClose, Timer } from '@element-plus/icons-vue'
import { getIntegrations, createIntegration, updateIntegration, deleteIntegration, testIntegration } from '@/api/integrations'
import { usePageActionsStore } from '@/stores/pageActions'

const pageActionsStore = usePageActionsStore()

const loading = ref(false)
const saving = ref(false)
const integrations = ref([])
const dialogVisible = ref(false)
const testResultVisible = ref(false)
const editingIntegration = ref(null)
const testResult = ref(null)
const tableRef = ref(null)
const selectedIntegrations = ref([])


const filters = reactive({
  name: null
})

const pagination = reactive({
  page: 1,
  pageSize: 10
})

const paginatedIntegrations = computed(() => {
  const start = (pagination.page - 1) * pagination.pageSize
  const end = start + pagination.pageSize
  return integrations.value.slice(start, end)
})

const form = reactive({
  name: '',
  type: 'monitor',
  base_url: '',
  auth_type: 'none',
  auth_config: {},
  timeout: 30,
  description: '',
  enabled: true
})

const authTypeLabels = {
  none: '无',
  basic: 'Basic',
  token: 'Token',
  api_key: 'Key',
  aksk: 'AKSK'
}

function getAuthTypeLabel(authType) {
  return authTypeLabels[authType] || authType
}

function formatTime(time) {
  if (!time) return '-'
  return new Date(time).toLocaleString()
}

function resetAuthConfig() {
  const authType = form.auth_type
  if (authType === 'basic') {
    form.auth_config = { username: '', password: '' }
  } else if (authType === 'token') {
    form.auth_config = { token: '' }
  } else if (authType === 'api_key') {
    form.auth_config = { key_name: 'X-API-Key', key_value: '' }
  } else if (authType === 'aksk') {
    form.auth_config = { access_key: '', secret_key: '' }
  } else {
    form.auth_config = {}
  }
}

async function loadIntegrations() {
  loading.value = true
  try {
    const filterObj = {}
    if (filters.name) filterObj.name = filters.name
    integrations.value = await getIntegrations(filterObj)
  } finally {
    loading.value = false
  }
}

async function handleTest(integration) {
  try {
    testResult.value = await testIntegration(integration.id)
    testResultVisible.value = true
  } catch (e) {
    ElMessage.error('测试请求失败')
  }
}

function showDialog(integration = null) {
  editingIntegration.value = integration
  if (integration) {
    Object.assign(form, {
      name: integration.name,
      type: integration.type || 'monitor',
      base_url: integration.base_url || '',
      auth_type: integration.auth_type || 'none',
      auth_config: integration.auth_config || {},
      timeout: integration.timeout || 30,
      description: integration.description || '',
      enabled: integration.enabled
    })
  } else {
    Object.assign(form, {
      name: '',
      type: 'monitor',
      base_url: '',
      auth_type: 'none',
      auth_config: {},
      timeout: 30,
      description: '',
      enabled: true
    })
  }
  dialogVisible.value = true
}

async function handleSave() {
  if (!form.name || !form.base_url) {
    ElMessage.warning('请填写必要信息')
    return
  }

  saving.value = true
  try {
    if (editingIntegration.value) {
      await updateIntegration(editingIntegration.value.id, form)
      ElMessage.success('更新成功')
    } else {
      await createIntegration(form)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    await loadIntegrations()
  } finally {
    saving.value = false
  }
}

async function handleDelete(integration) {
  await ElMessageBox.confirm(`确定删除接口 "${integration.name}" 吗？`, '提示', { type: 'warning' })
  await deleteIntegration(integration.id)
  ElMessage.success('删除成功')
  await loadIntegrations()
}

function onSelectionChange(selection) {
  selectedIntegrations.value = selection
}

async function handleBatchDelete() {
  if (selectedIntegrations.value.length === 0) return
  await ElMessageBox.confirm(`确定删除选中的 ${selectedIntegrations.value.length} 个接口吗？`, '提示', { type: 'warning' })
  for (const integration of selectedIntegrations.value) {
    await deleteIntegration(integration.id)
  }
  ElMessage.success('批量删除成功')
  tableRef.value?.clearSelection()
  await loadIntegrations()
}

onMounted(() => {
  loadIntegrations()
  pageActionsStore.setActions([
    {
      label: '添加接口',
      type: 'primary',
      icon: 'Plus',
      handler: () => showDialog()
    }
  ])
})

onUnmounted(() => {
  pageActionsStore.clearActions()
})
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

.integrations-container {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 筛选栏 */
.filter-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.filter-label {
  font-family: 'DM Sans', sans-serif;
  font-size: 13.5px;
  font-weight: 500;
  color: #636e72;
  white-space: nowrap;
}

.filter-input {
  width: 220px;
}

/* 表格容器 */
.table-wrapper {
  background: var(--color-bg-card);
  border-radius: 12px;
  border: 1px solid var(--color-border-light);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.integrations-table {
  flex: 1;
  width: 100%;
}

.integrations-table :deep(th.el-table__cell) {
  padding: 12px 0;
  background: #f5f3ff;
  text-align: left;
}

.integrations-table :deep(td.el-table__cell) {
  padding: 12px 0;
  text-align: left;
}

.integrations-table :deep(.cell) {
  text-align: left;
}

/* 操作列内容居中 */
.integrations-table :deep(.el-table__fixed-right .cell) {
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
}

/* 名称单元格 */
.name-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.name-icon {
  color: var(--color-primary);
}

.name-text {
  font-family: 'DM Sans', sans-serif;
  font-weight: 600;
  color: var(--color-text-primary);
}

.url-text {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--color-text-secondary);
}

/* 认证徽章 */
.auth-badge {
  display: inline-flex;
  padding: 4px 10px;
  border-radius: 6px;
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  font-weight: 500;
}

.auth-badge.auth-none {
  background: var(--color-info-bg);
  color: var(--color-info);
}

.auth-badge.auth-basic {
  background: var(--color-primary-light);
  color: var(--color-primary);
}

.auth-badge.auth-token {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.auth-badge.auth-api_key {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.auth-badge.auth-aksk {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

.timeout-badge {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 6px;
  background: var(--color-bg-primary);
  color: var(--color-text-muted);
}

.cell-time {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--color-text-muted);
}

/* 状态显示 */
.status-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 6px;
}

.status-dot.active {
  background: var(--color-success);
  box-shadow: 0 0 6px rgba(52, 211, 153, 0.4);
}

.status-dot.inactive {
  background: var(--color-text-muted);
}

.status-text {
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
}

.status-text.active {
  color: var(--color-success);
}

.status-text.inactive {
  color: var(--color-text-muted);
}

/* 操作按钮 */
.action-buttons {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: center;
}

.action-btn {
  width: 32px;
  height: 32px;
  border-radius: 6px;
  border: none;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: all 0.22s cubic-bezier(0.4, 0, 0.2, 1);
}

.action-btn.execute {
  background: #e6f8f4;
  color: #00b894;
}

.action-btn.execute:hover {
  background: #00b894;
  color: #fff;
}

.action-btn.edit {
  background: #f0eeff;
  color: #6C5CE7;
}

.action-btn.edit:hover {
  background: #6C5CE7;
  color: #fff;
}

.action-btn.delete {
  background: #fdf0ec;
  color: #e17055;
}

.action-btn.delete:hover {
  background: #e17055;
  color: #fff;
}

/* 分页 */
.pagination-wrapper {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 20px;
  border-top: 1px solid #edf0f7;
  background: #fafbff;
}

.batch-actions {
  display: flex;
  gap: 12px;
  align-items: center;
}

.batch-delete-btn {
  height: 32px;
  padding: 0 14px;
  background: #fdf0ec;
  color: #e17055;
  border: 1px solid rgba(225, 112, 85, 0.3);
  border-radius: 6px;
  font-size: 13px;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  transition: all 0.22s cubic-bezier(0.4, 0, 0.2, 1);
  margin: 0;
}

.batch-delete-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.batch-delete-btn:not(:disabled):hover {
  background: #e17055;
  color: #fff;
}

.pagination {
  font-family: 'DM Sans', sans-serif;
  display: flex;
  align-items: center;
  margin: 0;
  line-height: 1;
}

.pagination :deep(.el-pagination) {
  align-items: center;
  line-height: 1;
}

.pagination :deep(.el-pagination .el-pager li),
.pagination :deep(.el-pagination button),
.pagination :deep(.el-pagination .el-select) {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
}

/* 测试结果弹窗 */
.test-dialog :deep(.el-dialog) {
  border-radius: 16px;
}

.test-result {
  text-align: center;
  padding: 24px;
}

.result-icon {
  margin-bottom: 16px;
}

.test-result.success .result-icon {
  color: var(--color-success);
}

.test-result.failed .result-icon {
  color: var(--color-danger);
}

.result-title {
  font-family: 'DM Sans', sans-serif;
  font-size: 18px;
  font-weight: 700;
  margin: 0 0 8px;
  color: var(--color-text-primary);
}

.result-message {
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  color: var(--color-text-muted);
  margin: 0;
}

.result-meta {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--color-border-light);
}

.meta-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  color: var(--color-text-secondary);
}

/* 弹窗样式 */
.integration-dialog :deep(.el-dialog) {
  border-radius: 16px;
}

.integration-dialog :deep(.el-dialog__header) {
  padding: 20px 24px;
  border-bottom: 1px solid var(--color-border-light);
}

.integration-dialog :deep(.el-dialog__title) {
  font-family: 'DM Sans', sans-serif;
  font-size: 18px;
  font-weight: 700;
  color: var(--color-text-primary);
}

.integration-dialog :deep(.el-dialog__body) {
  padding: 0;
}

.integration-form {
  padding: 20px 24px;
}

.form-section {
  margin-bottom: 20px;
  padding: 16px;
  border: 1px solid var(--color-border);
  border-radius: 10px;
  background: var(--color-bg-primary);
}

.form-section:last-child {
  margin-bottom: 0;
}

.section-title {
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  font-weight: 700;
  color: var(--color-text-primary);
  margin-bottom: 16px;
  padding-bottom: 8px;
  border-bottom: 2px solid var(--color-primary);
  letter-spacing: 0.5px;
}

.full-select {
  width: 100%;
}

.full-number {
  width: 100%;
}

.integration-form :deep(.el-form-item__label) {
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  font-weight: 500;
  color: var(--color-text-secondary);
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 16px 24px;
  border-top: 1px solid var(--color-border-light);
}

.cancel-btn {
  font-family: 'DM Sans', sans-serif;
}

.save-btn {
  font-family: 'DM Sans', sans-serif;
  font-weight: 600;
}

/* Element Plus 暗色适配 */
.dark .el-table {
  background: var(--color-bg-card);
}

.dark .el-table th.el-table__cell {
  background: rgba(157, 141, 247, 0.1);
}

.dark .el-table td.el-table__cell {
  background: var(--color-bg-card);
}

.dark .el-table--striped .el-table__body tr.el-table__row--striped td.el-table__cell {
  background: var(--color-bg-header);
}

.dark .el-table__body tr:hover > td.el-table__cell {
  background: var(--color-bg-hover);
}

.dark .pagination-wrapper {
  background: var(--color-bg-header);
  border-color: var(--color-border);
}

.dark .action-btn.execute {
  background: rgba(0, 184, 148, 0.15);
  color: #00b894;
}

.dark .action-btn.execute:hover {
  background: #00b894;
  color: #fff;
}

.dark .action-btn.edit {
  background: rgba(157, 141, 247, 0.15);
  color: #9d8df7;
}

.dark .action-btn.edit:hover {
  background: #9d8df7;
  color: #fff;
}

.dark .action-btn.delete {
  background: rgba(248, 113, 113, 0.15);
  color: #f87171;
}

.dark .action-btn.delete:hover {
  background: #f87171;
  color: #fff;
}

.dark .batch-delete-btn {
  background: rgba(248, 113, 113, 0.15);
  color: #f87171;
  border-color: rgba(248, 113, 113, 0.3);
}

.dark .batch-delete-btn:not(:disabled):hover {
  background: #f87171;
  color: #fff;
}

.dark .timeout-badge {
  background: var(--color-bg-secondary);
}

.dark .form-section {
  background: var(--color-bg-secondary);
  border-color: var(--color-border);
}
</style>