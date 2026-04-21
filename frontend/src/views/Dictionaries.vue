<template>
  <div class="dictionaries-container">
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
            @keyup.enter="loadDictionaries"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </div>
        <div class="filter-actions">
          <el-button type="primary" class="query-btn" @click="loadDictionaries">查询</el-button>
        </div>
      </div>
    </div>

    <!-- 配置表格 -->
    <div class="table-wrapper">
      <el-table
        ref="tableRef"
        :data="paginatedDictionaries"
        v-loading="loading"
       
        class="dict-table"
        
        @selection-change="onSelectionChange"
      >
        <el-table-column type="selection" width="52" align="center" />
        <el-table-column prop="name" label="配置名称" min-width="150" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="name-text">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="key" label="键" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="key-badge">{{ row.key }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="value" label="值" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="value-text">{{ row.value }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" min-width="180" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="cell-desc">{{ row.description || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="更新时间" min-width="160">
          <template #default="{ row }">
            <span class="cell-time">{{ formatTime(row.updated_at || row.created_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="enabled" label="状态" min-width="90" align="center">
          <template #default="{ row }">
            <span class="status-dot" :class="row.enabled ? 'active' : 'inactive'"></span>
            <span class="status-text" :class="row.enabled ? 'active' : 'inactive'">
              {{ row.enabled ? '启用' : '禁用' }}
            </span>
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
            :disabled="selectedDictionaries.length === 0"
            @click="handleBatchDelete"
          >
            <el-icon :size="16"><Delete /></el-icon>
            <span>批量删除</span>
            <span v-if="selectedDictionaries.length > 0">({{ selectedDictionaries.length }})</span>
          </el-button>
        </div>
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="dictionaries.length"
          layout="total, sizes, prev, pager, next, jumper"
          class="pagination"
        />
      </div>
    </div>

    <!-- 编辑弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="editingDict ? '编辑配置' : '添加配置'"
      width="480px"
      class="dict-dialog"
      :close-on-click-modal="false"
    >
      <el-form :model="form" label-position="top" class="dict-form">
        <el-form-item label="配置名称" required>
          <el-input v-model="form.name" placeholder="如：SSH私钥路径" />
        </el-form-item>
        <el-form-item label="键名" required>
          <el-input v-model="form.key" placeholder="如：ssh_key_path" />
        </el-form-item>
        <el-form-item label="值" required>
          <el-input v-model="form.value" placeholder="配置值" />
        </el-form-item>
        <el-form-item label="描述说明">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="配置用途说明" />
        </el-form-item>
        <el-form-item label="启用状态">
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
import { Search, Setting, Edit, Delete, Check } from '@element-plus/icons-vue'
import { getDictionaries, createDictionary, updateDictionary, deleteDictionary } from '@/api/dictionaries'
import { usePageActionsStore } from '@/stores/pageActions'

const pageActionsStore = usePageActionsStore()

const loading = ref(false)
const saving = ref(false)
const dictionaries = ref([])
const dialogVisible = ref(false)
const editingDict = ref(null)
const tableRef = ref(null)
const selectedDictionaries = ref([])


const filters = reactive({
  name: null
})

const pagination = reactive({
  page: 1,
  pageSize: 10
})

const paginatedDictionaries = computed(() => {
  const start = (pagination.page - 1) * pagination.pageSize
  const end = start + pagination.pageSize
  return dictionaries.value.slice(start, end)
})

const form = reactive({
  name: '',
  key: '',
  value: '',
  description: '',
  enabled: true
})

async function loadDictionaries() {
  loading.value = true
  try {
    const filterObj = {}
    if (filters.name) filterObj.name = filters.name
    dictionaries.value = await getDictionaries(filterObj)
  } finally {
    loading.value = false
  }
}

function showDialog(dict = null) {
  editingDict.value = dict
  if (dict) {
    Object.assign(form, {
      name: dict.name || '',
      key: dict.key,
      value: dict.value,
      description: dict.description || '',
      enabled: dict.enabled
    })
  } else {
    Object.assign(form, {
      name: '',
      key: '',
      value: '',
      description: '',
      enabled: true
    })
  }
  dialogVisible.value = true
}

async function handleSave() {
  if (!form.name || !form.key || !form.value) {
    ElMessage.warning('请填写必要信息')
    return
  }

  saving.value = true
  try {
    if (editingDict.value) {
      await updateDictionary(editingDict.value.id, form)
      ElMessage.success('更新成功')
    } else {
      await createDictionary(form)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    await loadDictionaries()
  } finally {
    saving.value = false
  }
}

async function handleDelete(dict) {
  await ElMessageBox.confirm(`确定删除配置 "${dict.name}" 吗？`, '提示', { type: 'warning' })
  await deleteDictionary(dict.id)
  ElMessage.success('删除成功')
  await loadDictionaries()
}

function onSelectionChange(selection) {
  selectedDictionaries.value = selection
}

async function handleBatchDelete() {
  if (selectedDictionaries.value.length === 0) return
  await ElMessageBox.confirm(`确定删除选中的 ${selectedDictionaries.value.length} 个配置吗？`, '提示', { type: 'warning' })
  for (const dict of selectedDictionaries.value) {
    await deleteDictionary(dict.id)
  }
  ElMessage.success('批量删除成功')
  tableRef.value?.clearSelection()
  await loadDictionaries()
}

function formatTime(time) {
  if (!time) return '-'
  return new Date(time).toLocaleString()
}

onMounted(() => {
  loadDictionaries()
  pageActionsStore.setActions([
    {
      label: '添加配置',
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

.dictionaries-container {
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

.dict-table {
  flex: 1;
  width: 100%;
}

.dict-table :deep(th.el-table__cell) {
  padding: 12px 0;
  background: #f5f3ff;
  text-align: left;
}

.dict-table :deep(td.el-table__cell) {
  padding: 12px 0;
  text-align: left;
}

.dict-table :deep(.cell) {
  text-align: left;
}

/* 操作列内容居中 */
.dict-table :deep(.el-table__fixed-right .cell) {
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

/* 键名徽章 */
.key-badge {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  padding: 4px 10px;
  border-radius: 6px;
  background: var(--color-bg-primary);
  color: var(--color-primary);
}

.value-text {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  color: var(--color-text-secondary);
}

.cell-desc {
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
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
.dict-dialog :deep(.el-dialog) {
  border-radius: 16px;
}

.dict-dialog :deep(.el-dialog__header) {
  padding: 20px 24px;
  border-bottom: 1px solid var(--color-border-light);
}

.dict-dialog :deep(.el-dialog__title) {
  font-family: 'DM Sans', sans-serif;
  font-size: 18px;
  font-weight: 700;
  color: var(--color-text-primary);
}

.dict-dialog :deep(.el-dialog__body) {
  padding: 0;
}

.dict-form {
  padding: 20px 24px;
}

.dict-form :deep(.el-form-item__label) {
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

.dark .key-badge {
  background: var(--color-bg-secondary);
}
</style>