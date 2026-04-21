<template>
  <div class="results-container">
    <!-- 结果表格 -->
    <div class="table-wrapper">
      <el-table
        ref="tableRef"
        :data="paginatedResults"
        v-loading="loading"
        class="results-table"
        
        @selection-change="onSelectionChange"
      >
        <el-table-column type="selection" width="52" align="center" />
        <el-table-column prop="task_name" label="任务名称" min-width="120" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="task-name">{{ row.task_name || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="system_name" label="所属系统" min-width="110" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="cell-normal">{{ row.system_name || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="environment_name" label="所属环境" min-width="100" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="cell-normal">{{ row.environment_name || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="task_status" label="任务状态" min-width="100" align="center">
          <template #default="{ row }">
            <span class="task-status" :class="'status-' + row.task_status">
              <el-icon v-if="row.task_status === 'success'" :size="14"><CircleCheck /></el-icon>
              <el-icon v-else :size="14"><CircleClose /></el-icon>
              <span>{{ row.task_status === 'success' ? '成功' : '失败' }}</span>
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="executed_at" label="开始时间" min-width="160">
          <template #default="{ row }">
            <span class="cell-time">{{ formatTime(row.executed_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="finished_at" label="结束时间" min-width="160">
          <template #default="{ row }">
            <span class="cell-time">{{ formatTime(row.finished_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="duration" label="耗时" min-width="100" align="center">
          <template #default="{ row }">
            <span class="duration-badge">{{ formatDuration(row.duration) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right" align="center">
          <template #default="{ row }">
            <div class="action-buttons">
              <button class="action-btn view" @click="showDetail(row)" title="查看">
                <el-icon :size="14"><View /></el-icon>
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
            :disabled="selectedResults.length === 0"
            @click="handleBatchDelete"
          >
            <el-icon :size="16"><Delete /></el-icon>
            <span>批量删除</span>
            <span v-if="selectedResults.length > 0">({{ selectedResults.length }})</span>
          </el-button>
        </div>
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="results.length"
          layout="total, sizes, prev, pager, next, jumper"
          class="pagination"
        />
      </div>
    </div>

    <!-- 筛选弹窗 -->
    <el-dialog v-model="filterVisible" title="筛选条件" width="400px" class="filter-dialog">
      <el-form label-position="top" class="filter-form">
        <el-form-item label="任务名称">
          <el-input v-model="tempFilters.task_name" placeholder="搜索任务名称" clearable />
        </el-form-item>
        <el-form-item label="所属系统">
          <el-select v-model="tempFilters.system_id" placeholder="全部系统" clearable class="full-select">
            <el-option v-for="sys in systems" :key="sys.id" :label="sys.name" :value="sys.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="所属环境">
          <el-select v-model="tempFilters.environment_id" placeholder="全部环境" clearable class="full-select">
            <el-option v-for="env in environments" :key="env.id" :label="env.name" :value="env.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="任务状态">
          <el-select v-model="tempFilters.task_status" placeholder="全部状态" clearable class="full-select">
            <el-option label="成功" value="success" />
            <el-option label="失败" value="failed" />
          </el-select>
        </el-form-item>
        <el-form-item label="开始时间">
          <el-date-picker
            v-model="tempFilters.start_time"
            type="daterange"
            range-separator="至"
            start-placeholder="开始"
            end-placeholder="结束"
            class="full-date"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="filterVisible = false">取消</el-button>
          <el-button @click="resetFilters">重置</el-button>
          <el-button type="primary" @click="applyFilters">应用</el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="巡检详情" width="640px" class="detail-dialog">
      <div v-if="detail" class="detail-content">
        <!-- 执行概览 -->
        <div class="detail-header">
          <div class="detail-title">{{ detail.task_name }}</div>
          <div class="detail-meta">
            <span class="meta-item">
              <el-icon :size="14"><OfficeBuilding /></el-icon>
              {{ detail.system_name }} / {{ detail.environment_name }}
            </span>
          </div>
        </div>

        <div class="detail-stats">
          <div class="stat-item">
            <span class="stat-label">任务状态</span>
            <span class="stat-value" :class="'status-' + detail.task_status">
              {{ detail.task_status === 'success' ? '成功' : '失败' }}
            </span>
          </div>
          <div class="stat-item">
            <span class="stat-label">执行耗时</span>
            <span class="stat-value">{{ formatDuration(detail.duration) }}</span>
          </div>
          <div class="stat-item">
            <span class="stat-label">开始时间</span>
            <span class="stat-value time">{{ formatTime(detail.executed_at) }}</span>
          </div>
          <div class="stat-item">
            <span class="stat-label">结束时间</span>
            <span class="stat-value time">{{ formatTime(detail.finished_at) }}</span>
          </div>
        </div>

        <!-- 资源巡检结果 -->
        <div class="detail-section" v-if="detail.resource_results && detail.resource_results.length">
          <div class="section-header">
            <span class="section-title">资源巡检结果</span>
            <span class="section-count">{{ detail.resource_results.length }} 个资源</span>
          </div>
          <div class="resource-list">
            <div
              v-for="(result, index) in detail.resource_results"
              :key="index"
              class="resource-item"
              :class="'status-' + result.status"
            >
              <div class="resource-icon">
                <el-icon v-if="result.status === 'normal'" :size="16"><CircleCheck /></el-icon>
                <el-icon v-else-if="result.status === 'warning'" :size="16"><Warning /></el-icon>
                <el-icon v-else :size="16"><CircleClose /></el-icon>
              </div>
              <div class="resource-info">
                <span class="resource-name">{{ result.resource_name }}</span>
                <span class="resource-type">{{ result.resource_type }}</span>
              </div>
              <span class="resource-status">{{ statusMap[result.status] || result.status }}</span>
            </div>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { View, CircleCheck, CircleClose, Warning, OfficeBuilding, Delete, Filter } from '@element-plus/icons-vue'
import { getResults, deleteResult, batchDeleteResults } from '@/api/inspections'
import { getSystems, getEnvironments } from '@/api/systems'
import { usePageActionsStore } from '@/stores/pageActions'

const pageActionsStore = usePageActionsStore()

const loading = ref(false)
const results = ref([])
const systems = ref([])
const environments = ref([])
const detailVisible = ref(false)
const detail = ref(null)
const filterVisible = ref(false)
const tableRef = ref(null)
const selectedResults = ref([])


const statusMap = {
  normal: '正常',
  warning: '警告',
  critical: '严重'
}

const filters = reactive({
  task_name: null,
  system_id: null,
  environment_id: null,
  task_status: null,
  start_time: null
})

const tempFilters = reactive({
  task_name: null,
  system_id: null,
  environment_id: null,
  task_status: null,
  start_time: null
})

const pagination = reactive({
  page: 1,
  pageSize: 10
})

const paginatedResults = computed(() => {
  const start = (pagination.page - 1) * pagination.pageSize
  const end = start + pagination.pageSize
  return results.value.slice(start, end)
})

async function loadResults() {
  loading.value = true
  try {
    const filterObj = {}
    if (filters.task_name) filterObj.task_name = filters.task_name
    if (filters.system_id) filterObj.system_id = filters.system_id
    if (filters.environment_id) filterObj.environment_id = filters.environment_id
    if (filters.task_status) filterObj.task_status = filters.task_status
    if (filters.start_time && filters.start_time.length === 2) {
      filterObj.start_time_start = filters.start_time[0]
      filterObj.start_time_end = filters.start_time[1]
    }
    results.value = await getResults(filterObj)
    pagination.page = 1
  } finally {
    loading.value = false
  }
}

async function loadSystems() {
  systems.value = await getSystems()
}

async function loadEnvironments() {
  if (filters.system_id) {
    environments.value = await getEnvironments(filters.system_id)
  } else {
    environments.value = []
  }
}

function showDetail(row) {
  detail.value = row
  detailVisible.value = true
}

function onSelectionChange(selection) {
  selectedResults.value = selection
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确定删除该巡检记录吗？`, '提示', { type: 'warning' })
  await deleteResult(row.id)
  ElMessage.success('删除成功')
  await loadResults()
}

async function handleBatchDelete() {
  if (selectedResults.value.length === 0) return
  await ElMessageBox.confirm(`确定删除选中的 ${selectedResults.value.length} 条记录吗？`, '提示', { type: 'warning' })
  const ids = selectedResults.value.map(r => r.id)
  await batchDeleteResults(ids)
  ElMessage.success('批量删除成功')
  tableRef.value?.clearSelection()
  await loadResults()
}

function openFilterDialog() {
  Object.assign(tempFilters, filters)
  filterVisible.value = true
}

function applyFilters() {
  Object.assign(filters, tempFilters)
  filterVisible.value = false
  loadResults()
}

function resetFilters() {
  Object.assign(tempFilters, {
    task_name: null,
    system_id: null,
    environment_id: null,
    task_status: null,
    start_time: null
  })
}

function formatTime(time) {
  if (!time) return '-'
  return new Date(time).toLocaleString()
}

function formatDuration(duration) {
  if (!duration) return '-'
  const minutes = Math.floor(duration / 60000)
  const seconds = Math.floor((duration % 60000) / 1000)
  if (minutes > 0) {
    return `${minutes}分${seconds}秒`
  }
  return `${seconds}秒`
}

watch(() => filters.system_id, () => {
  filters.environment_id = null
  loadEnvironments()
})

onMounted(() => {
  loadResults()
  loadSystems()
  pageActionsStore.setActions([
    {
      label: '筛选',
      type: 'default',
      icon: 'Filter',
      handler: () => openFilterDialog()
    }
  ])
})

onUnmounted(() => {
  pageActionsStore.clearActions()
})
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

.results-container {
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

.results-table {
  flex: 1;
  width: 100%;
}

.results-table :deep(th.el-table__cell) {
  padding: 12px 0;
  background: #f5f3ff;
  text-align: left;
}

.results-table :deep(td.el-table__cell) {
  padding: 12px 0;
  text-align: left;
}

.results-table :deep(.cell) {
  text-align: left;
}

/* 操作列内容居中 */
.results-table :deep(.el-table__fixed-right .cell) {
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
}

/* 表格单元格 */
.task-name {
  font-family: 'DM Sans', sans-serif;
  font-weight: 600;
  color: var(--color-text-primary);
}

.cell-normal {
  font-family: 'DM Sans', sans-serif;
  color: var(--color-text-secondary);
}

.cell-time {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--color-text-muted);
}

/* 任务状态 */
.task-status {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border-radius: 8px;
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  font-weight: 500;
}

.task-status.status-success {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.task-status.status-failed {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

/* 耗时 */
.duration-badge {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--color-text-secondary);
  background: var(--color-bg-primary);
  padding: 4px 8px;
  border-radius: 6px;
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

/* 筛选弹窗 */
.filter-dialog :deep(.el-dialog) {
  border-radius: 16px;
}

.filter-form {
  padding: 20px;
}

.full-select {
  width: 100%;
}

.full-date {
  width: 100%;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

/* 详情弹窗 */
.detail-dialog :deep(.el-dialog) {
  border-radius: 16px;
}

.detail-dialog :deep(.el-dialog__header) {
  padding: 20px 24px;
  border-bottom: 1px solid var(--color-border-light);
}

.detail-dialog :deep(.el-dialog__title) {
  font-family: 'DM Sans', sans-serif;
  font-size: 18px;
  font-weight: 700;
  color: var(--color-text-primary);
}

.detail-dialog :deep(.el-dialog__body) {
  padding: 0;
}

.detail-content {
  padding: 24px;
}

.detail-header {
  margin-bottom: 20px;
}

.detail-title {
  font-family: 'DM Sans', sans-serif;
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text-primary);
  margin-bottom: 8px;
}

.detail-meta {
  display: flex;
  gap: 16px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  color: var(--color-text-muted);
}

.detail-stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  padding: 20px;
  background: var(--color-bg-primary);
  border-radius: 12px;
  margin-bottom: 24px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.stat-label {
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  color: var(--color-text-muted);
}

.stat-value {
  font-family: 'DM Sans', sans-serif;
  font-size: 15px;
  font-weight: 600;
  color: var(--color-text-primary);
}

.stat-value.time {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  font-weight: 400;
}

.stat-value.status-success {
  color: var(--color-success);
}

.stat-value.status-failed {
  color: var(--color-danger);
}

/* 资源结果列表 */
.detail-section {
  margin-top: 24px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.section-title {
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  font-weight: 600;
  color: var(--color-text-primary);
}

.section-count {
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  color: var(--color-text-muted);
}

.resource-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.resource-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: var(--color-bg-primary);
  border-radius: 10px;
  border-left: 3px solid var(--color-border);
}

.resource-item.status-normal {
  border-left-color: var(--color-success);
}

.resource-item.status-warning {
  border-left-color: var(--color-warning);
}

.resource-item.status-critical {
  border-left-color: var(--color-danger);
}

.resource-icon {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.resource-item.status-normal .resource-icon {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.resource-item.status-warning .resource-icon {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.resource-item.status-critical .resource-icon {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

.resource-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.resource-name {
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  font-weight: 500;
  color: var(--color-text-primary);
}

.resource-type {
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  color: var(--color-text-muted);
}

.resource-status {
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  font-weight: 500;
  padding: 4px 10px;
  border-radius: 6px;
}

.resource-item.status-normal .resource-status {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.resource-item.status-warning .resource-status {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.resource-item.status-critical .resource-status {
  background: var(--color-danger-bg);
  color: var(--color-danger);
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
</style>