<template>
  <div class="reports-container">
    <!-- 筛选栏 -->
    <div class="filter-card">
      <div class="filter-body">
        <div class="filter-item">
          <label class="filter-label">生成时间</label>
          <el-date-picker
            v-model="filters.date_range"
            type="daterange"
            range-separator="—"
            start-placeholder="开始"
            end-placeholder="结束"
            class="filter-date"
            @change="applyFilters"
          />
        </div>
        <div class="filter-divider"></div>
        <div class="filter-item">
          <label class="filter-label">健康度</label>
          <el-select
            v-model="filters.health"
            placeholder="全部"
            clearable
            class="filter-select narrow"
            @change="applyFilters"
          >
            <el-option label="正常 (≥80%)" value="normal" />
            <el-option label="警告 (50-80%)" value="warning" />
            <el-option label="严重 (<50%)" value="critical" />
          </el-select>
        </div>
        <div class="filter-divider"></div>
        <div class="filter-item">
          <label class="filter-label">所属系统</label>
          <el-select
            v-model="filters.system_id"
            placeholder="全部系统"
            clearable
            class="filter-select"
            @change="applyFilters"
          >
            <el-option v-for="sys in systems" :key="sys.id" :label="sys.name" :value="sys.id" />
          </el-select>
        </div>
        <div class="filter-actions">
          <el-button type="primary" class="query-btn" @click="applyFilters">查询</el-button>
        </div>
      </div>
    </div>

    <!-- 报告表格 -->
    <div class="table-wrapper">
      <el-table
        ref="tableRef"
        :data="paginatedReports"
        v-loading="loading"
       
        class="reports-table"
        
        @selection-change="onSelectionChange"
        @sort-change="handleSortChange"
      >
        <el-table-column type="selection" width="52" align="center" />
        <!-- 报告标题 -->
        <el-table-column
          prop="title"
          label="报告标题"
          min-width="150"
          show-overflow-tooltip
          sortable="custom"
        >
          <template #default="{ row }">
            <span class="title-text">{{ row.title }}</span>
          </template>
        </el-table-column>

        <!-- 健康度 -->
        <el-table-column
          label="健康度"
          width="130"
          sortable="custom"
          prop="health_score"
        >
          <template #default="{ row }">
            <span class="health-badge" :class="getHealthClass(row.summary?.health_score)">
              <span class="badge-dot"></span>
              <span class="badge-value">{{ row.summary?.health_score ?? 0 }}%</span>
            </span>
          </template>
        </el-table-column>

        <!-- 资源统计 -->
        <el-table-column label="资源统计" min-width="200">
          <template #default="{ row }">
            <div class="stats-chips">
              <span class="chip normal">{{ row.summary?.normal || 0 }} 正常</span>
              <span class="chip warning">{{ row.summary?.warning || 0 }} 警告</span>
              <span class="chip critical">{{ row.summary?.critical || 0 }} 严重</span>
            </div>
          </template>
        </el-table-column>

        <!-- 生成时间 -->
        <el-table-column
          prop="created_at"
          label="生成时间"
          min-width="100"
          sortable="custom"
        >
          <template #default="{ row }">
            <span class="time-text">{{ formatTime(row.created_at) }}</span>
          </template>
        </el-table-column>

        <!-- 操作 -->
        <el-table-column label="操作" width="120" fixed="right" align="center">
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
            :disabled="selectedReports.length === 0"
            @click="handleBatchDelete"
          >
            <el-icon :size="16"><Delete /></el-icon>
            <span>批量删除</span>
            <span v-if="selectedReports.length > 0">({{ selectedReports.length }})</span>
          </el-button>
        </div>
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="filteredReports.length"
          layout="total, sizes, prev, pager, next, jumper"
          class="pagination"
        />
      </div>

      <!-- 空状态 -->
      <div v-if="!loading && filteredReports.length === 0" class="empty-state">
        <div class="empty-icon">
          <el-icon :size="40"><Document /></el-icon>
        </div>
        <h3 class="empty-title">暂无巡检报告</h3>
        <p class="empty-desc">点击右上角「生成报告」创建第一份巡检日报</p>
      </div>
    </div>

    <!-- 生成报告弹窗 -->
    <el-dialog
      v-model="generateVisible"
      title="生成报告"
      width="420px"
      class="report-dialog"
      :close-on-click-modal="false"
    >
      <el-form :model="generateForm" label-position="top" class="report-form">
        <div class="form-section">
          <div class="section-title">报告配置</div>
          <el-form-item label="报告日期">
            <el-date-picker
              v-model="generateForm.date"
              type="date"
              placeholder="选择日期"
              style="width: 100%"
              format="YYYY-MM-DD"
            />
          </el-form-item>
          <el-form-item label="筛选系统">
            <el-select v-model="generateForm.system_id" placeholder="全部系统" clearable style="width: 100%">
              <el-option v-for="sys in systems" :key="sys.id" :label="sys.name" :value="sys.id" />
            </el-select>
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="generateVisible = false" class="cancel-btn">取消</el-button>
          <el-button type="primary" @click="handleGenerate" :loading="generating" class="save-btn">
            <el-icon v-if="!generating"><Document /></el-icon>
            生成报告
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 详情弹窗 -->
    <el-dialog
      v-model="detailVisible"
      :title="detail?.title"
      width="800px"
      class="report-dialog"
    >
      <div v-if="detail" class="detail-content">
        <!-- 摘要统计 -->
        <div class="summary-section">
          <div class="section-title">统计摘要</div>
          <div class="summary-grid">
            <div class="summary-item">
              <span class="summary-label">总资源数</span>
              <span class="summary-value">{{ detail.summary?.total_resources || 0 }}</span>
            </div>
            <div class="summary-item success">
              <span class="summary-label">正常</span>
              <span class="summary-value">{{ detail.summary?.normal || 0 }}</span>
            </div>
            <div class="summary-item warning">
              <span class="summary-label">警告</span>
              <span class="summary-value">{{ detail.summary?.warning || 0 }}</span>
            </div>
            <div class="summary-item danger">
              <span class="summary-label">严重</span>
              <span class="summary-value">{{ detail.summary?.critical || 0 }}</span>
            </div>
          </div>
        </div>

        <!-- 主机资源 -->
        <div class="resource-section" v-if="detail.content?.hosts?.length">
          <div class="section-title">
            <el-icon :size="14"><Monitor /></el-icon>
            <span>主机资源</span>
            <span class="section-count">{{ detail.content.hosts.length }} 个</span>
          </div>
          <el-table :data="detail.content.hosts" size="small">
            <el-table-column prop="resource_name" label="资源名称" min-width="140" show-overflow-tooltip />
            <el-table-column prop="status" label="状态" width="80" align="center">
              <template #default="{ row }">
                <span class="status-badge" :class="'status-' + row.status">
                  {{ statusMap[row.status] || row.status }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="message" label="消息" min-width="200" show-overflow-tooltip />
          </el-table>
        </div>

        <!-- 数据库资源 -->
        <div class="resource-section" v-if="detail.content?.databases?.length">
          <div class="section-title">
            <el-icon :size="14"><Coin /></el-icon>
            <span>数据库资源</span>
            <span class="section-count">{{ detail.content.databases.length }} 个</span>
          </div>
          <el-table :data="detail.content.databases" size="small">
            <el-table-column prop="resource_name" label="资源名称" min-width="140" show-overflow-tooltip />
            <el-table-column prop="status" label="状态" width="80" align="center">
              <template #default="{ row }">
                <span class="status-badge" :class="'status-' + row.status">
                  {{ statusMap[row.status] || row.status }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="message" label="消息" min-width="200" show-overflow-tooltip />
          </el-table>
        </div>

        <!-- 中间件资源 -->
        <div class="resource-section" v-if="detail.content?.middlewares?.length">
          <div class="section-title">
            <el-icon :size="14"><Connection /></el-icon>
            <span>中间件资源</span>
            <span class="section-count">{{ detail.content.middlewares.length }} 个</span>
          </div>
          <el-table :data="detail.content.middlewares" size="small">
            <el-table-column prop="resource_name" label="资源名称" min-width="140" show-overflow-tooltip />
            <el-table-column prop="status" label="状态" width="80" align="center">
              <template #default="{ row }">
                <span class="status-badge" :class="'status-' + row.status">
                  {{ statusMap[row.status] || row.status }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="message" label="消息" min-width="200" show-overflow-tooltip />
          </el-table>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Document, View, Delete, Monitor, Coin, Connection, CircleCheck, Warning, WarningFilled, Search } from '@element-plus/icons-vue'
import { getReports, generateReport, deleteReport } from '@/api/reports'
import { getSystems } from '@/api/systems'
import { usePageActionsStore } from '@/stores/pageActions'

const pageActionsStore = usePageActionsStore()

const loading = ref(false)
const generating = ref(false)
const reports = ref([])
const systems = ref([])
const generateVisible = ref(false)
const detailVisible = ref(false)
const detail = ref(null)
const tableRef = ref(null)
const selectedReports = ref([])


const statusMap = {
  normal: '正常',
  warning: '警告',
  critical: '严重'
}

const filters = reactive({
  date_range: null,
  health: null,
  system_id: null
})

const pagination = reactive({
  page: 1,
  pageSize: 10
})

const filteredReports = computed(() => {
  let result = reports.value

  // 时间范围筛选
  if (filters.date_range && filters.date_range.length === 2) {
    const startDate = new Date(filters.date_range[0]).setHours(0, 0, 0, 0)
    const endDate = new Date(filters.date_range[1]).setHours(23, 59, 59, 999)
    result = result.filter(r => {
      const created = new Date(r.created_at).getTime()
      return created >= startDate && created <= endDate
    })
  }

  // 健康度筛选
  if (filters.health) {
    result = result.filter(r => {
      const score = r.summary?.health_score ?? 0
      if (filters.health === 'normal') return score >= 80
      if (filters.health === 'warning') return score >= 50 && score < 80
      if (filters.health === 'critical') return score < 50
      return true
    })
  }

  // 系统筛选
  if (filters.system_id) {
    result = result.filter(r => r.system_id === filters.system_id)
  }

  return result
})

const paginatedReports = computed(() => {
  const start = (pagination.page - 1) * pagination.pageSize
  const end = start + pagination.pageSize
  return filteredReports.value.slice(start, end)
})

const generateForm = reactive({
  date: null,
  system_id: null
})

async function loadReports() {
  loading.value = true
  try {
    reports.value = await getReports()
  } finally {
    loading.value = false
  }
}

async function loadSystems() {
  systems.value = await getSystems()
}

function applyFilters() {
  pagination.page = 1
}

function resetFilters() {
  filters.date_range = null
  filters.health = null
  filters.system_id = null
  pagination.page = 1
}

function onSelectionChange(selection) {
  selectedReports.value = selection
}

function showGenerateDialog() {
  generateForm.date = null
  generateForm.system_id = null
  generateVisible.value = true
}

async function handleGenerate() {
  generating.value = true
  try {
    const data = {
      date: generateForm.date ? new Date(generateForm.date).toISOString().split('T')[0] : null,
      system_id: generateForm.system_id
    }
    await generateReport(data)
    ElMessage.success('报告生成成功')
    generateVisible.value = false
    await loadReports()
  } finally {
    generating.value = false
  }
}

function showDetail(row) {
  detail.value = row
  detailVisible.value = true
}

async function handleDelete(report) {
  await ElMessageBox.confirm(`确定删除报告 "${report.title}" 吗？`, '提示', { type: 'warning' })
  await deleteReport(report.id)
  ElMessage.success('删除成功')
  await loadReports()
}

async function handleBatchDelete() {
  if (selectedReports.value.length === 0) return
  await ElMessageBox.confirm(`确定删除选中的 ${selectedReports.value.length} 个报告吗？`, '提示', { type: 'warning' })
  for (const report of selectedReports.value) {
    await deleteReport(report.id)
  }
  ElMessage.success('批量删除成功')
  tableRef.value?.clearSelection()
  await loadReports()
}

// 健康度样式类
function getHealthClass(score) {
  if (score >= 80) return 'success'
  if (score >= 50) return 'warning'
  return 'danger'
}

// 排序处理
function handleSortChange({ prop, order }) {
  if (!order) return
  const direction = order === 'ascending' ? 1 : -1
  reports.value.sort((a, b) => {
    let valA, valB
    if (prop === 'health_score') {
      valA = a.summary?.health_score ?? 0
      valB = b.summary?.health_score ?? 0
    } else if (prop === 'created_at') {
      valA = new Date(a.created_at).getTime()
      valB = new Date(b.created_at).getTime()
    } else {
      valA = a[prop] || ''
      valB = b[prop] || ''
    }
    if (valA < valB) return -1 * direction
    if (valA > valB) return 1 * direction
    return 0
  })
}

function formatTime(time) {
  if (!time) return '-'
  return new Date(time).toLocaleString()
}

onMounted(() => {
  loadReports()
  loadSystems()
  pageActionsStore.setActions([
    {
      label: '生成报告',
      type: 'primary',
      icon: 'Plus',
      handler: () => showGenerateDialog()
    }
  ])
})

onUnmounted(() => {
  pageActionsStore.clearActions()
})
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

.reports-container {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 筛选栏卡片 */
.filter-card {
  background: var(--color-bg-card);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border-color, #edf0f7);
  box-shadow: var(--shadow-card);
  overflow: hidden;
}

.filter-body {
  padding: 16px 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.filter-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.filter-label {
  font-family: 'DM Sans', sans-serif;
  font-size: 13.5px;
  font-weight: 500;
  color: var(--text-secondary, #636e72);
  white-space: nowrap;
}

.filter-divider {
  width: 1px;
  height: 22px;
  background: var(--border-color, #edf0f7);
}

.filter-date {
  width: 240px;
}

.filter-select {
  width: 150px;
}

.filter-select.narrow {
  width: 130px;
}

.filter-actions {
  margin-left: auto;
}

.query-btn {
  height: 34px;
  padding: 0 16px;
  background: var(--color-primary-bg, #f0eeff);
  color: var(--color-primary);
  border: 1px solid rgba(108, 92, 231, 0.2);
  border-radius: 6px;
  font-size: 13px;
  font-weight: 500;
}

.query-btn:hover {
  background: var(--color-primary);
  color: #fff;
  border-color: var(--color-primary);
}

/* 输入框焦点效果 */
.filter-card :deep(.el-input__wrapper:focus-within),
.filter-card :deep(.el-select__wrapper:focus-within) {
  box-shadow: var(--input-focus-shadow);
}

/* 表格容器 */
.table-wrapper {
  background: var(--color-bg-card);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border-color, #edf0f7);
  box-shadow: var(--shadow-card);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

/* 表格工具栏 */
.table-toolbar {
  padding: 14px 20px;
  border-bottom: 1px solid var(--border-color, #edf0f7);
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.toolbar-title {
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary, #2d3436);
}

.toolbar-count {
  background: var(--color-primary-bg, #f0eeff);
  color: var(--color-primary);
  border-radius: 20px;
  padding: 2px 10px;
  font-size: 12px;
  font-weight: 500;
}

.reports-table {
  flex: 1;
  width: 100%;
}

.reports-table :deep(th.el-table__cell) {
  padding: var(--table-header-padding);
  background: #faf8ff;
  text-align: left;
}

.reports-table :deep(td.el-table__cell) {
  padding: var(--table-cell-padding);
  text-align: left;
}

.reports-table :deep(.cell) {
  text-align: left;
}

/* 操作列内容居中 */
.reports-table :deep(.el-table__fixed-right .cell) {
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
}

/* 表格单元格 */
.title-text {
  font-family: 'DM Sans', sans-serif;
  font-weight: 600;
  color: var(--color-text-primary);
}

/* 健康度状态标签 - pill 样式 */
.health-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 12px;
  border-radius: var(--radius-pill);
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  font-weight: 600;
}

.health-badge .badge-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.health-badge.success {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.health-badge.success .badge-dot {
  background: var(--color-success);
  box-shadow: 0 0 6px rgba(0, 184, 148, 0.4);
}

.health-badge.warning {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.health-badge.warning .badge-dot {
  background: var(--color-warning);
  box-shadow: 0 0 6px rgba(243, 156, 18, 0.4);
}

.health-badge.danger {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

.health-badge.danger .badge-dot {
  background: var(--color-danger);
  box-shadow: 0 0 6px rgba(225, 112, 85, 0.4);
}

/* 资源统计 chip 样式 */
.stats-chips {
  display: inline-flex;
  gap: 8px;
}

.chip {
  display: inline-flex;
  align-items: center;
  padding: 3px 10px;
  border-radius: var(--radius-md);
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  font-weight: 500;
}

.chip.normal {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.chip.warning {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.chip.critical {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

/* 时间单元格 */
.time-text {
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
  border-radius: var(--radius-md);
  border: none;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
}

.action-btn.view {
  background: var(--color-primary-light);
  color: var(--color-primary);
}

.action-btn.view:hover {
  background: var(--color-primary);
  color: #fff;
}

.action-btn.delete {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

.action-btn.delete:hover {
  background: var(--color-danger);
  color: #fff;
}

/* 分页栏 */
.pagination-wrapper {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 20px;
  border-top: 1px solid var(--border-color, #edf0f7);
  background: var(--bg-table-header, #fafbff);
}

.batch-actions {
  display: flex;
  gap: 12px;
  align-items: center;
}

.batch-delete-btn {
  height: 32px;
  padding: 0 14px;
  background: var(--color-danger-bg, #fdf0ec);
  color: var(--color-danger, #e17055);
  border: 1px solid rgba(225, 112, 85, 0.3);
  border-radius: 6px;
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  transition: var(--transition-base);
  margin: 0;
}

.batch-delete-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.batch-delete-btn:not(:disabled):hover {
  background: var(--color-danger);
  color: #fff;
}

.record-count {
  font-size: 13px;
  color: var(--text-secondary, #636e72);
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

/* 空状态 */
.empty-state {
  padding: 60px 24px;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
}

.empty-icon {
  width: 64px;
  height: 64px;
  border-radius: 16px;
  background: var(--color-bg-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--color-text-muted);
}

.empty-title {
  font-family: 'DM Sans', sans-serif;
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text-primary);
  margin: 0;
}

.empty-desc {
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  color: var(--color-text-muted);
  margin: 0;
}

/* 弹窗样式 */
.report-dialog :deep(.el-dialog) {
  border-radius: 16px;
}

.report-dialog :deep(.el-dialog__header) {
  padding: 20px 24px;
  border-bottom: 1px solid var(--color-border-light);
}

.report-dialog :deep(.el-dialog__title) {
  font-family: 'DM Sans', sans-serif;
  font-size: 18px;
  font-weight: 700;
  color: var(--color-text-primary);
}

.report-dialog :deep(.el-dialog__body) {
  padding: 0;
}

/* 详情内容 */
.detail-content {
  padding: 20px 24px;
}

.form-section,
.summary-section,
.resource-section {
  margin-bottom: 24px;
}

.form-section:last-child,
.summary-section:last-child,
.resource-section:last-child {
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
  display: flex;
  align-items: center;
  gap: 8px;
}

.section-count {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 10px;
  background: var(--color-info-bg);
  color: var(--color-info);
  margin-left: auto;
}

.report-form {
  padding: 20px 24px;
}

/* 摘要网格 */
.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.summary-item {
  padding: 16px;
  background: var(--color-bg-primary);
  border-radius: 10px;
  text-align: center;
  border-left: 3px solid var(--color-border);
}

.summary-item.success {
  border-left-color: var(--color-success);
}

.summary-item.warning {
  border-left-color: var(--color-warning);
}

.summary-item.danger {
  border-left-color: var(--color-danger);
}

.summary-label {
  display: block;
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  color: var(--color-text-muted);
  margin-bottom: 8px;
}

.summary-value {
  font-family: 'JetBrains Mono', monospace;
  font-size: 22px;
  font-weight: 700;
  color: var(--color-text-primary);
}

.summary-item.success .summary-value {
  color: var(--color-success);
}

.summary-item.warning .summary-value {
  color: var(--color-warning);
}

.summary-item.danger .summary-value {
  color: var(--color-danger);
}

/* 状态徽章 */
.status-badge {
  display: inline-flex;
  padding: 2px 8px;
  border-radius: 6px;
  font-family: 'DM Sans', sans-serif;
  font-size: 11px;
  font-weight: 500;
}

.status-badge.status-normal {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.status-badge.status-warning {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.status-badge.status-critical {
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
  background: var(--color-bg-header);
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

/* 复选框颜色 */
.reports-table :deep(.el-checkbox__input.is-checked .el-checkbox__inner) {
  background-color: var(--color-primary);
  border-color: var(--color-primary);
}

.reports-table :deep(.el-checkbox__input.is-indeterminate .el-checkbox__inner) {
  background-color: var(--color-primary);
  border-color: var(--color-primary);
}

/* 自定义滚动条 */
.table-wrapper::-webkit-scrollbar {
  width: 5px;
  height: 5px;
}

.table-wrapper::-webkit-scrollbar-thumb {
  background: #d1d5db;
  border-radius: 3px;
}

.table-wrapper::-webkit-scrollbar-thumb:hover {
  background: #a0aec0;
}

.table-wrapper::-webkit-scrollbar-track {
  background: transparent;
}

/* 时间列等宽数字 */
.time-text {
  font-variant-numeric: tabular-nums;
}
</style>