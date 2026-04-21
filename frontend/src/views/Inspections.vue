<template>
  <div class="inspections-container">
    <!-- 筛选栏 -->
    <div class="filter-card">
      <div class="filter-body">
        <div class="filter-item">
          <label class="filter-label">所属系统</label>
          <el-select
            v-model="filters.system_id"
            placeholder="全部系统"
            clearable
            class="filter-select"
            @change="loadTasks"
          >
            <el-option v-for="sys in systems" :key="sys.id" :label="sys.name" :value="sys.id" />
          </el-select>
        </div>
        <div class="filter-divider"></div>
        <div class="filter-item">
          <label class="filter-label">任务状态</label>
          <el-select
            v-model="filters.status"
            placeholder="全部状态"
            clearable
            class="filter-select narrow"
            @change="loadTasks"
          >
            <el-option label="运行中" value="running" />
            <el-option label="空闲" value="idle" />
          </el-select>
        </div>
        <div class="filter-actions">
          <el-button type="primary" class="query-btn" @click="loadTasks">查询</el-button>
        </div>
      </div>
    </div>

    <!-- 任务表格 -->
    <div class="table-wrapper">
      <el-table
        ref="tableRef"
        :data="paginatedTasks"
        v-loading="loading"
       
        class="task-table"
        
        @selection-change="onSelectionChange"
      >
        <el-table-column type="selection" width="52" align="center" />
        <el-table-column prop="name" label="任务名称" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">
            <div class="task-name-cell">
              <span class="task-name">{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="system_name" label="所属系统" min-width="110" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="cell-normal">{{ row.system_name || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="environment_name" label="所属环境" width="100" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="cell-normal">{{ row.environment_name || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="schedule" label="调度" width="100" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="cell-schedule">{{ row.schedule || '手动' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="任务状态" width="95" align="center">
          <template #default="{ row }">
            <span class="task-status" :class="'status-' + row.status">
              <span class="status-icon">
                <el-icon v-if="row.status === 'running'" class="rotating"><Loading /></el-icon>
                <el-icon v-else><Clock /></el-icon>
              </span>
              <span class="status-label">{{ row.status === 'running' ? '运行中' : '空闲' }}</span>
            </span>
          </template>
        </el-table-column>
        <el-table-column label="上次运行" min-width="175">
          <template #default="{ row }">
            <div v-if="row.last_run_at" class="last-run-cell">
              <span class="run-time">{{ formatTime(row.last_run_at) }}</span>
              <span class="run-result" :class="'result-' + row.last_run_status">
                {{ getLastRunStatusLabel(row.last_run_status) }}
              </span>
            </div>
            <span v-else class="cell-empty">从未执行</span>
          </template>
        </el-table-column>
        <el-table-column prop="enabled" label="启用" width="70" align="center">
          <template #default="{ row }">
            <el-switch v-model="row.enabled" size="small" @change="handleToggle(row)" />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" fixed="right" align="center">
          <template #default="{ row }">
            <div class="action-buttons">
              <button
                class="action-btn execute"
                @click="handleExecute(row)"
                :disabled="row.status === 'running'"
                title="执行"
              >
                <el-icon v-if="row.status !== 'running'" :size="14"><VideoPlay /></el-icon>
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
            :disabled="selectedTasks.length === 0"
            @click="handleBatchDelete"
          >
            <el-icon :size="16"><Delete /></el-icon>
            <span>批量删除</span>
            <span v-if="selectedTasks.length > 0">({{ selectedTasks.length }})</span>
          </el-button>
        </div>
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="tasks.length"
          layout="total, sizes, prev, pager, next, jumper"
          class="pagination"
        />
      </div>
    </div>

    <!-- 编辑弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="editingTask ? '编辑任务' : '创建任务'"
      width="680px"
      class="task-dialog"
      :close-on-click-modal="false"
    >
      <el-form :model="form" label-position="top" class="task-form">
        <!-- 基础信息 -->
        <div class="form-section">
          <div class="section-title">基础配置</div>
          <el-row :gutter="16">
            <el-col :span="24">
              <el-form-item label="任务名称" required>
                <el-input v-model="form.name" placeholder="如：生产环境日常巡检" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item label="所属系统" required>
                <el-select v-model="form.system_id" placeholder="选择系统" class="full-select" @change="onSystemChange">
                  <el-option v-for="sys in systems" :key="sys.id" :label="sys.name" :value="sys.id" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="所属环境" required>
                <el-select
                  v-model="form.environment_id"
                  placeholder="选择环境"
                  class="full-select"
                  @change="loadAvailableResources"
                >
                  <el-option v-for="env in environments" :key="env.id" :label="env.name" :value="env.id" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
        </div>

        <!-- 资源选择 -->
        <div class="form-section">
          <div class="section-title">巡检资源</div>
          <div class="resource-selector">
            <!-- 可选资源 -->
            <div class="selector-panel available">
              <div class="panel-header">
                <span class="panel-title">可选资源</span>
                <span class="panel-count">{{ availableResources.length }}</span>
              </div>
              <div class="panel-search">
                <el-input v-model="resourceSearch" placeholder="搜索资源..." clearable size="small">
                  <template #prefix>
                    <el-icon><Search /></el-icon>
                  </template>
                </el-input>
              </div>
              <div class="panel-body">
                <div
                  v-for="resource in filteredAvailableResources"
                  :key="resource.id"
                  class="resource-item"
                  :class="{ 'in-selected': form.resource_ids.includes(resource.id) }"
                  @click="toggleResource(resource.id)"
                >
                  <span class="resource-info">
                    <span class="resource-name">{{ resource.name }}</span>
                    <span class="resource-type-tag">{{ resource.type }}</span>
                  </span>
                  <el-icon v-if="!form.resource_ids.includes(resource.id)" class="add-icon"><Plus /></el-icon>
                </div>
                <div v-if="filteredAvailableResources.length === 0" class="panel-empty">
                  暂无可选资源
                </div>
              </div>
            </div>

            <!-- 操作按钮 -->
            <div class="selector-actions">
              <el-button size="small" class="action-btn-select" @click="selectAllResources" :disabled="availableResources.length === 0">
                <el-icon><ArrowDown /></el-icon>
                全选
              </el-button>
              <el-button size="small" class="action-btn-clear" @click="clearAllResources" :disabled="form.resource_ids.length === 0">
                <el-icon><ArrowUp /></el-icon>
                清空
              </el-button>
            </div>

            <!-- 已选资源 -->
            <div class="selector-panel selected">
              <div class="panel-header">
                <span class="panel-title">已选资源</span>
                <span class="panel-count selected">{{ form.resource_ids.length }}</span>
              </div>
              <div class="panel-body">
                <div
                  v-for="resource in selectedResourcesList"
                  :key="resource.id"
                  class="resource-item selected"
                  @click="toggleResource(resource.id)"
                >
                  <span class="resource-info">
                    <span class="resource-name">{{ resource.name }}</span>
                    <span class="resource-type-tag">{{ resource.type }}</span>
                  </span>
                  <el-icon class="remove-icon"><Close /></el-icon>
                </div>
                <div v-if="form.resource_ids.length === 0" class="panel-empty hint">
                  未选择时将巡检该环境全部资源
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 调度配置 -->
        <div class="form-section">
          <div class="section-title">调度配置</div>
          <el-row :gutter="16">
            <el-col :span="16">
              <el-form-item label="Cron 表达式">
                <el-input v-model="form.schedule" placeholder="如：0 2 * * *（每日凌晨2点）" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="启用状态">
                <el-switch v-model="form.enabled" active-text="启用" inactive-text="禁用" />
              </el-form-item>
            </el-col>
          </el-row>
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
import { Edit, Delete, Check, VideoPlay, Search, Plus, Close, Loading, Clock, ArrowDown, ArrowUp } from '@element-plus/icons-vue'
import { getTasks, createTask, updateTask, patchTask, deleteTask, executeTask } from '@/api/inspections'
import { getSystems, getEnvironments } from '@/api/systems'
import { getResources } from '@/api/resources'
import { usePageActionsStore } from '@/stores/pageActions'

const pageActionsStore = usePageActionsStore()

const loading = ref(false)
const saving = ref(false)
const tasks = ref([])
const systems = ref([])
const environments = ref([])
const availableResources = ref([])
const dialogVisible = ref(false)
const editingTask = ref(null)
const tableRef = ref(null)
const selectedTasks = ref([])


const typeMap = {
  host: '主机',
  database: '数据库',
  middleware: '中间件'
}

const filters = reactive({
  system_id: null,
  status: null
})

const pagination = reactive({
  page: 1,
  pageSize: 10
})

const paginatedTasks = computed(() => {
  const start = (pagination.page - 1) * pagination.pageSize
  const end = start + pagination.pageSize
  return tasks.value.slice(start, end)
})

const form = reactive({
  name: '',
  system_id: null,
  environment_id: null,
  resource_ids: [],
  schedule: '',
  enabled: true
})

const resourceSearch = ref('')

const filteredAvailableResources = computed(() => {
  if (!resourceSearch.value) return availableResources.value
  const search = resourceSearch.value.toLowerCase()
  return availableResources.value.filter(r =>
    r.name.toLowerCase().includes(search) ||
    r.type.toLowerCase().includes(search)
  )
})

const selectedResourcesList = computed(() => {
  return availableResources.value.filter(r => form.resource_ids.includes(r.id))
})

function toggleResource(id) {
  const index = form.resource_ids.indexOf(id)
  if (index > -1) {
    form.resource_ids.splice(index, 1)
  } else {
    form.resource_ids.push(id)
  }
}

function selectAllResources() {
  form.resource_ids = availableResources.value.map(r => r.id)
}

function clearAllResources() {
  form.resource_ids = []
}

function formatTime(time) {
  if (!time) return '-'
  return new Date(time).toLocaleString()
}

function getLastRunStatusLabel(status) {
  const labels = {
    success: '成功',
    partial: '部分成功',
    failed: '失败'
  }
  return labels[status] || status
}

async function loadTasks() {
  loading.value = true
  try {
    const filterObj = {}
    if (filters.system_id) filterObj.system_id = filters.system_id
    if (filters.status) filterObj.status = filters.status
    tasks.value = await getTasks(filterObj)
  } finally {
    loading.value = false
  }
}

async function loadSystems() {
  systems.value = await getSystems()
}

async function onSystemChange(systemId) {
  form.environment_id = null
  form.resource_ids = []
  availableResources.value = []
  if (systemId) {
    environments.value = await getEnvironments(systemId)
  } else {
    environments.value = []
  }
}

async function loadAvailableResources() {
  form.resource_ids = []
  if (form.system_id && form.environment_id) {
    const resources = await getResources({
      system_id: form.system_id,
      environment_id: form.environment_id
    })
    availableResources.value = resources.map(r => ({
      id: r.id,
      name: r.name,
      type: typeMap[r.type] || r.type
    }))
  } else {
    availableResources.value = []
  }
}

async function showDialog(task = null) {
  editingTask.value = task
  if (task) {
    const savedEnvironmentId = task.environment_id
    const savedResourceIds = task.resource_ids || []

    Object.assign(form, {
      name: task.name,
      system_id: task.system_id,
      environment_id: null,
      resource_ids: [],
      schedule: task.schedule || '',
      enabled: task.enabled
    })

    if (task.system_id) {
      await onSystemChange(task.system_id)
      form.environment_id = savedEnvironmentId
      await loadAvailableResources()
      form.resource_ids = savedResourceIds
    }
  } else {
    Object.assign(form, {
      name: '',
      system_id: null,
      environment_id: null,
      resource_ids: [],
      schedule: '',
      enabled: true
    })
    environments.value = []
    availableResources.value = []
  }
  dialogVisible.value = true
}

async function handleSave() {
  if (!form.name || !form.system_id || !form.environment_id) {
    ElMessage.warning('请填写必要信息')
    return
  }

  saving.value = true
  try {
    if (editingTask.value) {
      await updateTask(editingTask.value.id, form)
      ElMessage.success('更新成功')
    } else {
      await createTask(form)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    await loadTasks()
  } finally {
    saving.value = false
  }
}

async function handleToggle(task) {
  try {
    await patchTask(task.id, { enabled: task.enabled })
    ElMessage.success(task.enabled ? '已启用' : '已禁用')
  } catch {
    task.enabled = !task.enabled
  }
}

async function handleExecute(task) {
  task.status = 'running'
  try {
    const result = await executeTask(task.id)
    ElMessage.success(result.message || '巡检完成')
    if (result.task) {
      task.status = result.task.status
      task.last_run_at = result.task.last_run_at
      task.last_run_status = result.task.last_run_status
    } else {
      await loadTasks()
    }
  } catch (e) {
    task.status = 'idle'
  }
}

async function handleDelete(task) {
  await ElMessageBox.confirm(`确定删除任务 "${task.name}" 吗？`, '提示', { type: 'warning' })
  await deleteTask(task.id)
  ElMessage.success('删除成功')
  await loadTasks()
}

function onSelectionChange(selection) {
  selectedTasks.value = selection
}

async function handleBatchDelete() {
  if (selectedTasks.value.length === 0) return
  await ElMessageBox.confirm(`确定删除选中的 ${selectedTasks.value.length} 个任务吗？`, '提示', { type: 'warning' })
  for (const task of selectedTasks.value) {
    await deleteTask(task.id)
  }
  ElMessage.success('批量删除成功')
  tableRef.value?.clearSelection()
  await loadTasks()
}

onMounted(() => {
  loadTasks()
  loadSystems()
  pageActionsStore.setActions([
    {
      label: '创建任务',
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

.inspections-container {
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

.filter-select {
  width: 160px;
}

.filter-select.narrow {
  width: 120px;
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

.task-table {
  flex: 1;
  width: 100%;
}

.task-table :deep(th.el-table__cell) {
  padding: 12px 0;
  background: #f5f3ff;
  text-align: left;
}

.task-table :deep(td.el-table__cell) {
  padding: 12px 0;
  text-align: left;
}

.task-table :deep(.cell) {
  text-align: left;
}

/* 操作列内容居中 */
.task-table :deep(.el-table__fixed-right .cell) {
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
}

/* 表格单元格 */
.task-name-cell {
  display: flex;
  align-items: center;
}

.task-name {
  font-family: 'DM Sans', sans-serif;
  font-weight: 600;
  color: var(--color-text-primary);
}

.cell-normal {
  font-family: 'DM Sans', sans-serif;
  color: var(--color-text-secondary);
}

.cell-empty {
  font-family: 'DM Sans', sans-serif;
  color: var(--color-text-muted);
  font-size: 12px;
}

.count-badge {
  display: inline-flex;
  padding: 2px 8px;
  border-radius: 10px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  font-weight: 500;
  background: var(--color-info-bg);
  color: var(--color-info);
}

/* 任务状态 */
.task-status {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 8px;
}

.task-status.status-running {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.task-status.status-idle {
  background: var(--color-info-bg);
  color: var(--color-info);
}

.status-icon {
  display: flex;
}

.rotating {
  animation: rotate 1s linear infinite;
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.status-label {
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  font-weight: 500;
}

/* 上次运行 */
.last-run-cell {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.run-time {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--color-text-muted);
}

.run-result {
  font-family: 'DM Sans', sans-serif;
  font-size: 11px;
  padding: 2px 6px;
  border-radius: 4px;
  display: inline-block;
  width: fit-content;
}

.run-result.result-success {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.run-result.result-partial {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.run-result.result-failed {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

.cell-schedule {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--color-text-secondary);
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

.action-btn.view {
  background: #f0eeff;
  color: #6C5CE7;
}

.action-btn.view:hover {
  background: #6C5CE7;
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

.action-btn.execute {
  background: #e6f8f4;
  color: #00b894;
}

.action-btn.execute:hover {
  background: #00b894;
  color: #fff;
}

.action-btn.execute:disabled {
  opacity: 0.4;
  cursor: not-allowed;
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
.task-dialog :deep(.el-dialog) {
  border-radius: 16px;
}

.task-dialog :deep(.el-dialog__header) {
  padding: 20px 24px;
  border-bottom: 1px solid var(--color-border-light);
}

.task-dialog :deep(.el-dialog__title) {
  font-family: 'DM Sans', sans-serif;
  font-size: 18px;
  font-weight: 700;
  color: var(--color-text-primary);
}

.task-dialog :deep(.el-dialog__body) {
  padding: 0;
}

.task-form {
  padding: 20px 24px;
}

.form-section {
  margin-bottom: 24px;
}

.form-section:last-child {
  margin-bottom: 0;
}

.section-title {
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  font-weight: 600;
  color: var(--color-text-muted);
  margin-bottom: 16px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--color-border-light);
  letter-spacing: 0.5px;
}

.full-select {
  width: 100%;
}

/* 资源选择器 */
.resource-selector {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.selector-actions {
  display: flex;
  flex-direction: row;
  justify-content: center;
  gap: 12px;
}

.selector-panel {
  background: var(--color-bg-primary);
  border: 1px solid var(--color-border);
  border-radius: 10px;
  overflow: hidden;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 14px;
  background: var(--color-bg-secondary);
  border-bottom: 1px solid var(--color-border);
}

.panel-title {
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  font-weight: 600;
  color: var(--color-text-primary);
}

.panel-count {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 10px;
  background: var(--color-info-bg);
  color: var(--color-info);
}

.panel-count.selected {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.panel-search {
  padding: 10px 12px;
  border-bottom: 1px solid var(--color-border-light);
}

.panel-body {
  height: 200px;
  overflow-y: auto;
  padding: 8px;
}

.resource-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  margin-bottom: 4px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s ease;
  background: var(--color-bg-card);
  border: 1px solid transparent;
}

.resource-item:hover {
  border-color: var(--color-primary);
}

.resource-item.in-selected {
  opacity: 0.5;
  pointer-events: none;
}

.resource-item.selected {
  background: var(--color-primary-light);
  border-color: var(--color-primary);
}

.resource-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.resource-name {
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  font-weight: 500;
  color: var(--color-text-primary);
}

.resource-type-tag {
  font-family: 'DM Sans', sans-serif;
  font-size: 11px;
  color: var(--color-text-muted);
}

.add-icon {
  color: var(--color-primary);
  font-size: 14px;
}

.remove-icon {
  color: var(--color-danger);
  font-size: 14px;
}

.action-btn-select,
.action-btn-clear {
  min-width: 80px;
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
}

.panel-empty {
  text-align: center;
  padding: 30px 12px;
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  color: var(--color-text-muted);
}

.panel-empty.hint {
  font-size: 12px;
  line-height: 1.5;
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

.dark .action-btn.view {
  background: rgba(157, 141, 247, 0.15);
  color: #9d8df7;
}

.dark .action-btn.view:hover {
  background: #9d8df7;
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

.dark .action-btn.execute {
  background: rgba(0, 184, 148, 0.15);
  color: #00b894;
}

.dark .action-btn.execute:hover {
  background: #00b894;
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
</style>