<template>
  <div class="settings-container">
    <!-- 标签页 -->
    <div class="tabs-wrapper">
      <div class="tabs-header">
        <div
          class="tab-item"
          :class="{ active: activeTab === 'systems' }"
          @click="activeTab = 'systems'"
        >
          <el-icon :size="18"><OfficeBuilding /></el-icon>
          <span>系统管理</span>
        </div>
        <div
          class="tab-item"
          :class="{ active: activeTab === 'environments' }"
          @click="activeTab = 'environments'"
        >
          <el-icon :size="18"><Compass /></el-icon>
          <span>环境管理</span>
        </div>
      </div>

      <!-- 系统管理 -->
      <div v-show="activeTab === 'systems'" class="tab-content">
        <div class="table-wrapper">
          <el-table
            ref="systemTableRef"
            :data="paginatedSystems"
            v-loading="loading"
           
            class="settings-table"
            @selection-change="onSystemSelectionChange"
          >
            <el-table-column type="selection" width="52" align="center" />
            <el-table-column prop="name" label="系统名称" min-width="160" show-overflow-tooltip>
              <template #default="{ row }">
                <span class="name-text">{{ row.name }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="description" label="描述" min-width="180" show-overflow-tooltip>
              <template #default="{ row }">
                <span class="cell-desc">{{ row.description || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" min-width="160">
              <template #default="{ row }">
                <span class="cell-time">{{ formatTime(row.created_at) }}</span>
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
            <el-table-column label="操作" width="120" fixed="right" align="center">
              <template #default="{ row }">
                <div class="action-buttons">
                  <button class="action-btn edit" @click="showSystemDialog(row)" title="编辑">
                    <el-icon :size="14"><Edit /></el-icon>
                  </button>
                  <button class="action-btn delete" @click="handleDeleteSystem(row)" title="删除">
                    <el-icon :size="14"><Delete /></el-icon>
                  </button>
                </div>
              </template>
            </el-table-column>
          </el-table>
          <div class="pagination-wrapper">
            <div class="batch-actions">
              <el-button
                type="danger"
                plain
                class="batch-delete-btn"
                :disabled="selectedSystems.length === 0"
                @click="handleBatchDeleteSystems"
              >
                <el-icon :size="16"><Delete /></el-icon>
                <span>批量删除</span>
                <span v-if="selectedSystems.length > 0">({{ selectedSystems.length }})</span>
              </el-button>
            </div>
            <el-pagination
              v-model:current-page="systemPagination.page"
              v-model:page-size="systemPagination.pageSize"
              :page-sizes="[10, 20, 50, 100]"
              :total="systems.length"
              layout="total, sizes, prev, pager, next"
              class="pagination"
            />
          </div>
        </div>
      </div>

      <!-- 环境管理 -->
      <div v-show="activeTab === 'environments'" class="tab-content">
        <div class="table-wrapper">
          <el-table
            ref="environmentTableRef"
            :data="paginatedEnvironments"
            v-loading="loading"
           
            class="settings-table"
            @selection-change="onEnvironmentSelectionChange"
          >
            <el-table-column type="selection" width="52" align="center" />
            <el-table-column prop="name" label="环境名称" min-width="130" show-overflow-tooltip>
              <template #default="{ row }">
                <span class="name-text">{{ row.name }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="system_name" label="所属系统" min-width="140" show-overflow-tooltip>
              <template #default="{ row }">
                <span class="system-badge">{{ row.system_name || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="description" label="描述" min-width="160" show-overflow-tooltip>
              <template #default="{ row }">
                <span class="cell-desc">{{ row.description || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" min-width="150">
              <template #default="{ row }">
                <span class="cell-time">{{ formatTime(row.created_at) }}</span>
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
            <el-table-column label="操作" width="120" fixed="right" align="center">
              <template #default="{ row }">
                <div class="action-buttons">
                  <button class="action-btn edit" @click="showEnvironmentDialog(row)" title="编辑">
                    <el-icon :size="14"><Edit /></el-icon>
                  </button>
                  <button class="action-btn delete" @click="handleDeleteEnvironment(row)" title="删除">
                    <el-icon :size="14"><Delete /></el-icon>
                  </button>
                </div>
              </template>
            </el-table-column>
          </el-table>
          <div class="pagination-wrapper">
            <div class="batch-actions">
              <el-button
                type="danger"
                plain
                class="batch-delete-btn"
                :disabled="selectedEnvironments.length === 0"
                @click="handleBatchDeleteEnvironments"
              >
                <el-icon :size="16"><Delete /></el-icon>
                <span>批量删除</span>
                <span v-if="selectedEnvironments.length > 0">({{ selectedEnvironments.length }})</span>
              </el-button>
            </div>
            <el-pagination
              v-model:current-page="environmentPagination.page"
              v-model:page-size="environmentPagination.pageSize"
              :page-sizes="[10, 20, 50, 100]"
              :total="environments.length"
              layout="total, sizes, prev, pager, next"
              class="pagination"
            />
          </div>
        </div>
      </div>
    </div>

    <!-- 系统编辑弹窗 -->
    <el-dialog
      v-model="systemDialogVisible"
      :title="editingSystem ? '编辑系统' : '添加系统'"
      width="460px"
      class="settings-dialog"
      :close-on-click-modal="false"
    >
      <el-form :model="systemForm" label-position="top" class="settings-form">
        <el-form-item label="系统名称" required>
          <el-input v-model="systemForm.name" placeholder="如：生产系统" />
        </el-form-item>
        <el-form-item label="描述说明">
          <el-input v-model="systemForm.description" type="textarea" :rows="2" placeholder="系统用途说明" />
        </el-form-item>
        <el-form-item label="启用状态">
          <el-switch v-model="systemForm.enabled" active-text="启用" inactive-text="禁用" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="systemDialogVisible = false" class="cancel-btn">取消</el-button>
          <el-button type="primary" @click="handleSaveSystem" :loading="saving" class="save-btn">
            <el-icon v-if="!saving"><Check /></el-icon>
            保存
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 环境编辑弹窗 -->
    <el-dialog
      v-model="environmentDialogVisible"
      :title="editingEnvironment ? '编辑环境' : '添加环境'"
      width="460px"
      class="settings-dialog"
      :close-on-click-modal="false"
    >
      <el-form :model="environmentForm" label-position="top" class="settings-form">
        <el-form-item label="环境名称" required>
          <el-input v-model="environmentForm.name" placeholder="如：生产环境、测试环境" />
        </el-form-item>
        <el-form-item label="所属系统" required>
          <el-select v-model="environmentForm.system_id" placeholder="选择系统" class="full-select">
            <el-option v-for="sys in systems" :key="sys.id" :label="sys.name" :value="sys.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述说明">
          <el-input v-model="environmentForm.description" type="textarea" :rows="2" placeholder="环境用途说明" />
        </el-form-item>
        <el-form-item label="启用状态">
          <el-switch v-model="environmentForm.enabled" active-text="启用" inactive-text="禁用" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="environmentDialogVisible = false" class="cancel-btn">取消</el-button>
          <el-button type="primary" @click="handleSaveEnvironment" :loading="saving" class="save-btn">
            <el-icon v-if="!saving"><Check /></el-icon>
            保存
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { OfficeBuilding, Compass, Edit, Delete, Check, Plus } from '@element-plus/icons-vue'
import {
  getSystems, createSystem, updateSystem, deleteSystem,
  getEnvironments, createEnvironment, updateEnvironment, deleteEnvironment
} from '@/api/systems'
import { usePageActionsStore } from '@/stores/pageActions'

const pageActionsStore = usePageActionsStore()

const activeTab = ref('systems')
const loading = ref(false)
const saving = ref(false)
const systems = ref([])
const environments = ref([])
const systemDialogVisible = ref(false)
const environmentDialogVisible = ref(false)
const editingSystem = ref(null)
const editingEnvironment = ref(null)

const systemTableRef = ref(null)
const environmentTableRef = ref(null)
const selectedSystems = ref([])
const selectedEnvironments = ref([])

const systemPagination = reactive({
  page: 1,
  pageSize: 10
})

const environmentPagination = reactive({
  page: 1,
  pageSize: 10
})

const paginatedSystems = computed(() => {
  const start = (systemPagination.page - 1) * systemPagination.pageSize
  const end = start + systemPagination.pageSize
  return systems.value.slice(start, end)
})

const paginatedEnvironments = computed(() => {
  const start = (environmentPagination.page - 1) * environmentPagination.pageSize
  const end = start + environmentPagination.pageSize
  return environments.value.slice(start, end)
})

const systemForm = reactive({
  name: '',
  description: '',
  enabled: true
})

const environmentForm = reactive({
  name: '',
  system_id: null,
  description: '',
  enabled: true
})

async function loadSystems() {
  loading.value = true
  try {
    systems.value = await getSystems()
  } finally {
    loading.value = false
  }
}

async function loadEnvironments() {
  loading.value = true
  try {
    environments.value = await getEnvironments()
  } finally {
    loading.value = false
  }
}

function onSystemSelectionChange(selection) {
  selectedSystems.value = selection
}

function onEnvironmentSelectionChange(selection) {
  selectedEnvironments.value = selection
}

function showSystemDialog(system = null) {
  editingSystem.value = system
  if (system) {
    Object.assign(systemForm, {
      name: system.name,
      description: system.description || '',
      enabled: system.enabled
    })
  } else {
    Object.assign(systemForm, {
      name: '',
      description: '',
      enabled: true
    })
  }
  systemDialogVisible.value = true
}

function showEnvironmentDialog(environment = null) {
  editingEnvironment.value = environment
  if (environment) {
    Object.assign(environmentForm, {
      name: environment.name,
      system_id: environment.system_id,
      description: environment.description || '',
      enabled: environment.enabled
    })
  } else {
    Object.assign(environmentForm, {
      name: '',
      system_id: null,
      description: '',
      enabled: true
    })
  }
  environmentDialogVisible.value = true
}

async function handleSaveSystem() {
  if (!systemForm.name) {
    ElMessage.warning('请填写系统名称')
    return
  }
  saving.value = true
  try {
    if (editingSystem.value) {
      await updateSystem(editingSystem.value.id, systemForm)
      ElMessage.success('更新成功')
    } else {
      await createSystem(systemForm)
      ElMessage.success('创建成功')
    }
    systemDialogVisible.value = false
    await loadSystems()
  } finally {
    saving.value = false
  }
}

async function handleSaveEnvironment() {
  if (!environmentForm.name || !environmentForm.system_id) {
    ElMessage.warning('请填写必要信息')
    return
  }
  saving.value = true
  try {
    if (editingEnvironment.value) {
      await updateEnvironment(editingEnvironment.value.id, environmentForm)
      ElMessage.success('更新成功')
    } else {
      await createEnvironment(environmentForm)
      ElMessage.success('创建成功')
    }
    environmentDialogVisible.value = false
    await loadEnvironments()
  } finally {
    saving.value = false
  }
}

async function handleDeleteSystem(system) {
  await ElMessageBox.confirm(`确定删除系统 "${system.name}" 吗？`, '提示', { type: 'warning' })
  await deleteSystem(system.id)
  ElMessage.success('删除成功')
  await loadSystems()
}

async function handleDeleteEnvironment(environment) {
  await ElMessageBox.confirm(`确定删除环境 "${environment.name}" 吗？`, '提示', { type: 'warning' })
  await deleteEnvironment(environment.id)
  ElMessage.success('删除成功')
  await loadEnvironments()
}

async function handleBatchDeleteSystems() {
  if (selectedSystems.value.length === 0) return
  await ElMessageBox.confirm(`确定删除选中的 ${selectedSystems.value.length} 个系统吗？`, '提示', { type: 'warning' })
  for (const system of selectedSystems.value) {
    await deleteSystem(system.id)
  }
  ElMessage.success('批量删除成功')
  systemTableRef.value?.clearSelection()
  await loadSystems()
}

async function handleBatchDeleteEnvironments() {
  if (selectedEnvironments.value.length === 0) return
  await ElMessageBox.confirm(`确定删除选中的 ${selectedEnvironments.value.length} 个环境吗？`, '提示', { type: 'warning' })
  for (const environment of selectedEnvironments.value) {
    await deleteEnvironment(environment.id)
  }
  ElMessage.success('批量删除成功')
  environmentTableRef.value?.clearSelection()
  await loadEnvironments()
}

function formatTime(time) {
  if (!time) return '-'
  return new Date(time).toLocaleString()
}

// 设置页面操作按钮
function setPageActions() {
  if (activeTab.value === 'systems') {
    pageActionsStore.setActions([
      {
        label: '添加系统',
        type: 'primary',
        icon: 'Plus',
        handler: () => showSystemDialog()
      }
    ])
  } else {
    pageActionsStore.setActions([
      {
        label: '添加环境',
        type: 'primary',
        icon: 'Plus',
        handler: () => showEnvironmentDialog()
      }
    ])
  }
}

// 标签页切换时更新按钮
watch(activeTab, () => {
  setPageActions()
})

onMounted(() => {
  loadSystems()
  loadEnvironments()
  // 确保页面加载时设置按钮
  setPageActions()
})

onUnmounted(() => {
  pageActionsStore.clearActions()
})
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

.settings-container {
  display: flex;
  flex-direction: column;
}

/* 标签页容器 */
.tabs-wrapper {
  background: var(--color-bg-card);
  border-radius: 12px;
  border: 1px solid var(--color-border-light);
  overflow: hidden;
}

.tabs-header {
  display: flex;
  padding: 12px 16px 0;
  background: linear-gradient(180deg, #f5f3ff 0%, transparent 100%);
  border-bottom: none;
  gap: 8px;
}

.tab-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 20px;
  border-radius: 10px 10px 0 0;
  cursor: pointer;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  font-weight: 500;
  color: var(--color-text-secondary);
  background: transparent;
  border-bottom: 2px solid transparent;
  margin-bottom: -1px;
}

.tab-item:hover {
  background: rgba(108, 92, 231, 0.08);
  color: var(--color-primary);
}

.tab-item.active {
  background: var(--color-bg-card);
  color: var(--color-primary);
  border-bottom: 2px solid var(--color-primary);
  font-weight: 600;
}

.tab-content {
  padding: 0;
}

.table-wrapper {
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.settings-table {
  flex: 1;
  width: 100%;
}

.settings-table :deep(th.el-table__cell) {
  padding: 12px 16px;
  background: #f5f3ff;
  text-align: left;
}

.settings-table :deep(td.el-table__cell) {
  padding: 14px 16px;
  text-align: left;
}

.settings-table :deep(.cell) {
  text-align: left;
}

/* 操作列内容居中 */
.settings-table :deep(.el-table__fixed-right .cell) {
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

.system-badge {
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  padding: 4px 10px;
  border-radius: 6px;
  background: var(--color-primary-light);
  color: var(--color-primary);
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

/* 分页栏 */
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
.settings-dialog :deep(.el-dialog) {
  border-radius: 16px;
}

.settings-dialog :deep(.el-dialog__header) {
  padding: 20px 24px;
  border-bottom: 1px solid var(--color-border-light);
}

.settings-dialog :deep(.el-dialog__title) {
  font-family: 'DM Sans', sans-serif;
  font-size: 18px;
  font-weight: 700;
  color: var(--color-text-primary);
}

.settings-dialog :deep(.el-dialog__body) {
  padding: 0;
}

.settings-form {
  padding: 20px 24px;
}

.settings-form :deep(.el-form-item__label) {
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  font-weight: 500;
  color: var(--color-text-secondary);
}

.full-select {
  width: 100%;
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
.dark .tabs-wrapper {
  background: var(--color-bg-card);
  border-color: var(--color-border);
}

.dark .tabs-header {
  background: linear-gradient(180deg, rgba(157, 141, 247, 0.08) 0%, transparent 100%);
}

.dark .tab-item:hover {
  background: rgba(157, 141, 247, 0.12);
}

.dark .tab-item.active {
  background: var(--color-bg-card);
  border-bottom-color: #9d8df7;
}

.dark .el-table {
  background: var(--color-bg-card);
}

.dark .settings-table :deep(th.el-table__cell) {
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
}

.dark .batch-delete-btn:not(:disabled):hover {
  background: #f87171;
  color: #fff;
}
</style>