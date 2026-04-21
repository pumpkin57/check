<template>
  <div class="alerts-container">
    <!-- 规则表格 -->
    <div class="table-wrapper">
      <el-table
        ref="tableRef"
        :data="paginatedRules"
        v-loading="loading"
       
        class="rules-table"
        
        @selection-change="onSelectionChange"
      >
        <el-table-column type="selection" width="52" align="center" />
        <el-table-column prop="name" label="规则名称" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="rule-name">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="resource_type" label="资源类型" min-width="100">
          <template #default="{ row }">
            <span class="type-badge" :class="'type-' + (row.resource_type || 'all')">
              {{ resourceTypeMap[row.resource_type] || '全部' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="metric_name" label="监控指标" min-width="130" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="metric-name">{{ row.metric_name }}</span>
          </template>
        </el-table-column>
        <el-table-column label="阈值配置" min-width="180">
          <template #default="{ row }">
            <div class="threshold-display" v-if="row.thresholds && row.thresholds.length > 0">
              <span
                v-for="t in row.thresholds"
                :key="t.id"
                class="threshold-chip"
                :class="'level-' + t.level"
              >
                <span class="threshold-value">{{ t.min_value }}%</span>
                <span class="threshold-label">{{ t.level === 'critical' ? '严重' : '警告' }}</span>
              </span>
            </div>
            <span v-else class="simple-threshold">{{ row.operator }} {{ row.threshold }}%</span>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" min-width="160">
          <template #default="{ row }">
            <span class="cell-time">{{ formatTime(row.created_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="enabled" label="状态" min-width="90" align="center">
          <template #default="{ row }">
            <el-switch v-model="row.enabled" size="small" @change="handleToggle(row)" />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right" align="center">
          <template #default="{ row }">
            <div class="action-buttons">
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
            :disabled="selectedRules.length === 0"
            @click="handleBatchDelete"
          >
            <el-icon :size="16"><Delete /></el-icon>
            <span>批量删除</span>
            <span v-if="selectedRules.length > 0">({{ selectedRules.length }})</span>
          </el-button>
        </div>
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="rules.length"
          layout="total, sizes, prev, pager, next, jumper"
          class="pagination"
        />
      </div>
    </div>

    <!-- 编辑弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="editingRule ? '编辑规则' : '添加规则'"
      width="560px"
      class="rule-dialog"
      :close-on-click-modal="false"
    >
      <el-form :model="form" label-position="top" class="rule-form">
        <!-- 基础配置 -->
        <div class="form-section">
          <div class="section-title">基础配置</div>
          <el-form-item label="规则名称" required>
            <el-input v-model="form.name" placeholder="如：CPU使用率告警" />
          </el-form-item>
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item label="资源类型">
                <el-select v-model="form.resource_type" placeholder="全部类型" clearable class="full-select">
                  <el-option label="主机" value="host" />
                  <el-option label="数据库" value="database" />
                  <el-option label="中间件" value="middleware" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="比较运算符" required>
                <el-select v-model="form.operator" class="full-select">
                  <el-option label="大于 (>)" value=">" />
                  <el-option label="小于 (<)" value="<" />
                  <el-option label="大于等于 (>=)" value=">=" />
                  <el-option label="小于等于 (<=)" value="<=" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="监控指标" required>
            <el-input v-model="form.metric_name" placeholder="如: cpu_usage, memory_usage" />
          </el-form-item>
        </div>

        <!-- 阈值配置 -->
        <div class="form-section">
          <div class="section-title">阈值级别配置</div>

          <!-- 警告级别 -->
          <div class="threshold-config warning">
            <div class="threshold-header">
              <div class="threshold-toggle">
                <el-switch v-model="form.warning_enabled" size="small" />
                <span class="threshold-title">
                  <el-icon :size="14"><Warning /></el-icon>
                  警告级别
                </span>
              </div>
            </div>
            <div class="threshold-body" v-if="form.warning_enabled">
              <div class="threshold-input-group">
                <span class="input-label">当值</span>
                <el-input-number
                  v-model="form.warning_threshold"
                  :min="0"
                  :max="100"
                  :precision="1"
                  class="threshold-input"
                />
                <span class="input-unit">%</span>
                <span class="input-desc">时触发警告</span>
              </div>
            </div>
          </div>

          <!-- 严重级别 -->
          <div class="threshold-config critical">
            <div class="threshold-header">
              <div class="threshold-toggle">
                <el-switch v-model="form.critical_enabled" size="small" />
                <span class="threshold-title">
                  <el-icon :size="14"><CircleClose /></el-icon>
                  严重级别
                </span>
              </div>
            </div>
            <div class="threshold-body" v-if="form.critical_enabled">
              <div class="threshold-input-group">
                <span class="input-label">当值</span>
                <el-input-number
                  v-model="form.critical_threshold"
                  :min="0"
                  :max="100"
                  :precision="1"
                  class="threshold-input"
                />
                <span class="input-unit">%</span>
                <span class="input-desc">时触发严重告警</span>
              </div>
            </div>
          </div>

          <div class="threshold-preview" v-if="form.warning_enabled || form.critical_enabled">
            <span class="preview-label">预览:</span>
            <div class="preview-rules">
              <span v-if="form.warning_enabled" class="preview-item warning">
                {{ form.warning_threshold }}% → 警告
              </span>
              <span v-if="form.critical_enabled" class="preview-item critical">
                {{ form.critical_threshold }}% → 严重
              </span>
            </div>
          </div>
        </div>

        <el-form-item label="启用状态" style="margin-top: 8px">
          <el-switch v-model="form.enabled" active-text="启用" inactive-text="禁用" />
        </el-form-item>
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
import { Bell, Edit, Delete, Check, Warning, CircleClose } from '@element-plus/icons-vue'
import { getAlertRules, createAlertRule, updateAlertRule, patchAlertRule, deleteAlertRule } from '@/api/alerts'
import { usePageActionsStore } from '@/stores/pageActions'

const pageActionsStore = usePageActionsStore()

const loading = ref(false)
const saving = ref(false)
const rules = ref([])
const dialogVisible = ref(false)
const editingRule = ref(null)
const tableRef = ref(null)
const selectedRules = ref([])


const resourceTypeMap = {
  host: '主机',
  database: '数据库',
  middleware: '中间件'
}

const pagination = reactive({
  page: 1,
  pageSize: 10
})

const paginatedRules = computed(() => {
  const start = (pagination.page - 1) * pagination.pageSize
  const end = start + pagination.pageSize
  return rules.value.slice(start, end)
})

const form = reactive({
  name: '',
  resource_type: null,
  metric_name: '',
  operator: '>',
  warning_enabled: true,
  warning_threshold: 70,
  critical_enabled: true,
  critical_threshold: 90,
  enabled: true
})

async function loadRules() {
  loading.value = true
  try {
    rules.value = await getAlertRules()
  } finally {
    loading.value = false
  }
}

function showDialog(rule = null) {
  editingRule.value = rule
  if (rule) {
    let warningEnabled = false, warningThreshold = 70
    let criticalEnabled = false, criticalThreshold = 90

    if (rule.thresholds && rule.thresholds.length > 0) {
      for (const t of rule.thresholds) {
        if (t.level === 'warning') {
          warningEnabled = true
          warningThreshold = t.min_value
        } else if (t.level === 'critical') {
          criticalEnabled = true
          criticalThreshold = t.min_value
        }
      }
    }

    Object.assign(form, {
      name: rule.name,
      resource_type: rule.resource_type,
      metric_name: rule.metric_name,
      operator: rule.operator,
      warning_enabled: warningEnabled,
      warning_threshold: warningThreshold,
      critical_enabled: criticalEnabled,
      critical_threshold: criticalThreshold,
      enabled: rule.enabled
    })
  } else {
    Object.assign(form, {
      name: '',
      resource_type: null,
      metric_name: '',
      operator: '>',
      warning_enabled: true,
      warning_threshold: 70,
      critical_enabled: true,
      critical_threshold: 90,
      enabled: true
    })
  }
  dialogVisible.value = true
}

async function handleSave() {
  if (!form.name || !form.metric_name) {
    ElMessage.warning('请填写必要信息')
    return
  }

  if (!form.warning_enabled && !form.critical_enabled) {
    ElMessage.warning('请至少启用一个告警级别')
    return
  }

  const thresholds = []
  if (form.warning_enabled) {
    thresholds.push({
      min_value: form.warning_threshold,
      max_value: form.critical_enabled ? form.critical_threshold : null,
      level: 'warning'
    })
  }
  if (form.critical_enabled) {
    thresholds.push({
      min_value: form.critical_threshold,
      max_value: null,
      level: 'critical'
    })
  }

  const payload = {
    name: form.name,
    resource_type: form.resource_type,
    metric_name: form.metric_name,
    operator: form.operator,
    thresholds: thresholds,
    enabled: form.enabled
  }

  saving.value = true
  try {
    if (editingRule.value) {
      await updateAlertRule(editingRule.value.id, payload)
      ElMessage.success('更新成功')
    } else {
      await createAlertRule(payload)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    await loadRules()
  } finally {
    saving.value = false
  }
}

async function handleToggle(rule) {
  try {
    await patchAlertRule(rule.id, { enabled: rule.enabled })
    ElMessage.success(rule.enabled ? '已启用' : '已禁用')
  } catch {
    rule.enabled = !rule.enabled
  }
}

async function handleDelete(rule) {
  await ElMessageBox.confirm(`确定删除规则 "${rule.name}" 吗？`, '提示', { type: 'warning' })
  await deleteAlertRule(rule.id)
  ElMessage.success('删除成功')
  await loadRules()
}

function onSelectionChange(selection) {
  selectedRules.value = selection
}

async function handleBatchDelete() {
  if (selectedRules.value.length === 0) return
  await ElMessageBox.confirm(`确定删除选中的 ${selectedRules.value.length} 个规则吗？`, '提示', { type: 'warning' })
  for (const rule of selectedRules.value) {
    await deleteAlertRule(rule.id)
  }
  ElMessage.success('批量删除成功')
  tableRef.value?.clearSelection()
  await loadRules()
}

function formatTime(time) {
  if (!time) return '-'
  return new Date(time).toLocaleString()
}

onMounted(() => {
  loadRules()
  pageActionsStore.setActions([
    {
      label: '添加规则',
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

.alerts-container {
  display: flex;
  flex-direction: column;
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

.rules-table {
  flex: 1;
  width: 100%;
}

.rules-table :deep(th.el-table__cell) {
  padding: 12px 0;
  background: #f5f3ff;
  text-align: left;
}

.rules-table :deep(td.el-table__cell) {
  padding: 12px 0;
  text-align: left;
}

.rules-table :deep(.cell) {
  text-align: left;
}

/* 操作列内容居中 */
.rules-table :deep(.el-table__fixed-right .cell) {
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
}

/* 规则名称单元格 */
.rule-name-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.rule-icon {
  color: var(--color-warning);
}

.rule-name {
  font-family: 'DM Sans', sans-serif;
  font-weight: 600;
  color: var(--color-text-primary);
}

/* 类型徽章 */
.type-badge {
  display: inline-flex;
  padding: 4px 10px;
  border-radius: 6px;
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  font-weight: 500;
}

.type-badge.type-host {
  background: var(--color-primary-light);
  color: var(--color-primary);
}

.type-badge.type-database {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.type-badge.type-middleware {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.type-badge.type-all {
  background: var(--color-info-bg);
  color: var(--color-info);
}

.metric-name {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  color: var(--color-text-secondary);
}

/* 阈值显示 */
.threshold-display {
  display: flex;
  gap: 8px;
}

.threshold-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 6px;
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
}

.threshold-chip.level-warning {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.threshold-chip.level-critical {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

.threshold-value {
  font-family: 'JetBrains Mono', monospace;
  font-weight: 500;
}

.threshold-label {
  font-size: 11px;
}

.simple-threshold {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  color: var(--color-text-muted);
}

.cell-time {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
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

/* 弹窗样式 */
.rule-dialog :deep(.el-dialog) {
  border-radius: 16px;
}

.rule-dialog :deep(.el-dialog__header) {
  padding: 20px 24px;
  border-bottom: 1px solid var(--color-border-light);
}

.rule-dialog :deep(.el-dialog__title) {
  font-family: 'DM Sans', sans-serif;
  font-size: 18px;
  font-weight: 700;
  color: var(--color-text-primary);
}

.rule-dialog :deep(.el-dialog__body) {
  padding: 0;
}

.rule-form {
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

/* 阈值配置 */
.threshold-config {
  border-radius: 10px;
  margin-bottom: 12px;
  overflow: hidden;
  border: 1px solid var(--color-border);
}

.threshold-config.warning {
  background: var(--color-warning-bg);
  border-color: var(--color-warning);
}

.threshold-config.critical {
  background: var(--color-danger-bg);
  border-color: var(--color-danger);
}

.threshold-header {
  padding: 12px 16px;
}

.threshold-toggle {
  display: flex;
  align-items: center;
  gap: 12px;
}

.threshold-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  font-weight: 600;
  color: var(--color-text-primary);
}

.threshold-config.warning .threshold-title {
  color: var(--color-warning);
}

.threshold-config.critical .threshold-title {
  color: var(--color-danger);
}

.threshold-body {
  padding: 16px;
  padding-top: 0;
}

.threshold-input-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.input-label {
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  color: var(--color-text-secondary);
}

.threshold-input {
  width: 120px;
}

.input-unit {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  color: var(--color-text-muted);
}

.input-desc {
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  color: var(--color-text-secondary);
}

/* 预览 */
.threshold-preview {
  padding: 12px 16px;
  background: var(--color-bg-primary);
  border-radius: 8px;
  display: flex;
  align-items: center;
  gap: 12px;
}

.preview-label {
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  color: var(--color-text-muted);
}

.preview-rules {
  display: flex;
  gap: 12px;
}

.preview-item {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 4px;
}

.preview-item.warning {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.preview-item.critical {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

/* 弹窗底部 */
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

.dark .form-section {
  background: var(--color-bg-secondary);
  border-color: var(--color-border);
}

.dark .threshold-config {
  border-color: var(--color-border);
}

.dark .threshold-preview {
  background: var(--color-bg-secondary);
}
</style>