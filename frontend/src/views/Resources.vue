<template>
  <div class="resources-container">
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
            @change="loadResources"
          >
            <el-option v-for="sys in systems" :key="sys.id" :label="sys.name" :value="sys.id" />
          </el-select>
        </div>
        <div class="filter-divider"></div>
        <div class="filter-item">
          <label class="filter-label">资源类型</label>
          <el-select
            v-model="filters.type"
            placeholder="全部类型"
            clearable
            class="filter-select"
            @change="loadResources"
          >
            <el-option label="主机" value="host" />
            <el-option label="数据库" value="database" />
            <el-option label="中间件" value="middleware" />
          </el-select>
        </div>
        <div class="filter-divider"></div>
        <div class="filter-item">
          <label class="filter-label">状态</label>
          <el-select
            v-model="filters.enabled"
            placeholder="全部状态"
            clearable
            class="filter-select narrow"
            @change="loadResources"
          >
            <el-option label="启用" :value="true" />
            <el-option label="禁用" :value="false" />
          </el-select>
        </div>
        <div class="filter-actions">
          <el-button type="primary" class="query-btn" @click="loadResources">查询</el-button>
        </div>
      </div>
    </div>

    <!-- 资源表格 -->
    <div class="table-wrapper">
      <el-table
        ref="tableRef"
        :data="paginatedResources"
        v-loading="loading"
       
        class="resource-table"
        @selection-change="onSelectionChange"
        
      >
        <el-table-column type="selection" width="52" align="center" />
        <el-table-column prop="business_use" label="业务用途" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="cell-primary">{{ row.business_use || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="display_name" label="展示名称" min-width="130" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="cell-name">{{ row.display_name || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="type" label="类型" width="90" align="center">
          <template #default="{ row }">
            <span class="type-badge" :class="'type-' + row.type">
              {{ typeMap[row.type] || row.type }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="连接地址" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.host" class="cell-address">{{ row.host }}{{ row.port ? ':' + row.port : '' }}</span>
            <span v-else class="cell-empty">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="system_name" label="所属系统" min-width="120" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="cell-normal">{{ row.system_name || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="environment_name" label="所属环境" width="100" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="cell-normal">{{ row.environment_name || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="操作时间" width="155" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="cell-time">{{ formatTime(row.updated_at || row.created_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="enabled" label="状态" width="75" align="center">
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
            :disabled="selectedResources.length === 0"
            @click="handleBatchDelete"
          >
            <el-icon :size="16"><Delete /></el-icon>
            <span>批量删除</span>
            <span v-if="selectedResources.length > 0">({{ selectedResources.length }})</span>
          </el-button>
        </div>
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="resources.length"
          layout="total, sizes, prev, pager, next, jumper"
          class="pagination"
        />
      </div>
    </div>

    <!-- 编辑弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="editingResource ? '编辑资源' : '添加资源'"
      width="560px"
      class="resource-dialog"
      :close-on-click-modal="false"
    >
      <el-form :model="form" label-position="top" class="resource-form">
        <!-- 基础信息 -->
        <div class="form-section">
          <div class="section-title">基础信息</div>
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item label="业务用途" required>
                <el-input v-model="form.business_use" placeholder="如：应用服务器、核心数据库" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="展示名称">
                <el-input v-model="form.display_name" placeholder="如：主机名、实例名等" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item label="资源类型" required>
                <el-select v-model="form.type" class="full-select">
                  <el-option label="主机" value="host" />
                  <el-option label="数据库" value="database" />
                  <el-option label="中间件" value="middleware" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
        </div>

        <!-- 连接信息 -->
        <div class="form-section" v-if="form.type">
          <div class="section-title">连接信息</div>
          <el-row :gutter="16">
            <el-col :span="form.type === 'host' ? 16 : 12">
              <el-form-item :label="form.type === 'host' ? 'IP地址' : '服务地址'" :required="form.type !== 'middleware'">
                <el-input v-model="form.host" :placeholder="form.type === 'host' ? '192.168.1.100' : '数据库或中间件地址'" />
              </el-form-item>
            </el-col>
            <el-col :span="form.type === 'host' ? 8 : 12">
              <el-form-item label="端口">
                <el-input-number v-model="form.port" :min="1" :max="65535" class="full-number" />
              </el-form-item>
            </el-col>
          </el-row>
          <!-- 数据库额外字段 -->
          <el-row :gutter="16" v-if="form.type === 'database'">
            <el-col :span="12">
              <el-form-item label="数据库引擎" required>
                <el-select v-model="form.db_type" class="full-select">
                  <el-option label="MySQL" value="mysql" />
                  <el-option label="PostgreSQL" value="postgresql" />
                  <el-option label="MongoDB" value="mongodb" />
                  <el-option label="Oracle" value="oracle" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
          <!-- 中间件额外字段 -->
          <el-row :gutter="16" v-if="form.type === 'middleware'">
            <el-col :span="12">
              <el-form-item label="中间件类型">
                <el-select v-model="form.middleware_type" class="full-select">
                  <el-option label="Redis" value="redis" />
                  <el-option label="Nginx" value="nginx" />
                  <el-option label="RabbitMQ" value="rabbitmq" />
                  <el-option label="Kafka" value="kafka" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
        </div>

        <!-- 认证信息 -->
        <div class="form-section" v-if="form.type">
          <div class="section-title">认证信息</div>
          <!-- 主机认证 -->
          <template v-if="form.type === 'host'">
            <div class="auth-note">
              <el-icon :size="14"><InfoFilled /></el-icon>
              SSH密钥认证，私钥路径从全局配置读取
            </div>
            <el-form-item label="SSH用户名" required>
              <el-input v-model="form.credentials.username" placeholder="如: root" />
            </el-form-item>
          </template>
          <!-- 数据库认证 -->
          <template v-if="form.type === 'database'">
            <el-row :gutter="16">
              <el-col :span="12">
                <el-form-item label="用户名" required>
                  <el-input v-model="form.credentials.username" placeholder="数据库用户名" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item :label="editingResource ? '新密码' : '密码'" :required="!editingResource">
                  <el-input v-model="form.credentials.password" type="password" :placeholder="editingResource ? '不修改请留空' : '数据库密码'" show-password />
                </el-form-item>
              </el-col>
            </el-row>
          </template>
          <!-- 中间件认证 -->
          <template v-if="form.type === 'middleware'">
            <!-- Redis -->
            <template v-if="form.middleware_type === 'redis'">
              <el-form-item label="密码">
                <el-input v-model="form.credentials.password" type="password" placeholder="Redis密码（如有）" show-password />
              </el-form-item>
            </template>
            <!-- RabbitMQ -->
            <template v-if="form.middleware_type === 'rabbitmq'">
              <el-row :gutter="16">
                <el-col :span="12">
                  <el-form-item label="用户名" required>
                    <el-input v-model="form.credentials.username" placeholder="RabbitMQ用户名" />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="密码" required>
                    <el-input v-model="form.credentials.password" type="password" placeholder="RabbitMQ密码" show-password />
                  </el-form-item>
                </el-col>
              </el-row>
            </template>
            <!-- Nginx -->
            <template v-if="form.middleware_type === 'nginx'">
              <el-form-item label="状态页面URL">
                <el-input v-model="form.credentials.status_url" placeholder="http://localhost/nginx_status" />
              </el-form-item>
            </template>
            <!-- Kafka -->
            <template v-if="form.middleware_type === 'kafka'">
              <el-form-item label="SASL机制">
                <el-select v-model="form.credentials.sasl_mechanism" class="full-select" clearable>
                  <el-option label="PLAIN" value="PLAIN" />
                  <el-option label="SCRAM-SHA-256" value="SCRAM-SHA-256" />
                  <el-option label="SCRAM-SHA-512" value="SCRAM-SHA-512" />
                </el-select>
              </el-form-item>
              <el-row :gutter="16" v-if="form.credentials.sasl_mechanism">
                <el-col :span="12">
                  <el-form-item label="SASL用户名">
                    <el-input v-model="form.credentials.sasl_username" placeholder="SASL用户名" />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="SASL密码">
                    <el-input v-model="form.credentials.sasl_password" type="password" placeholder="SASL密码" show-password />
                  </el-form-item>
                </el-col>
              </el-row>
            </template>
          </template>
        </div>

        <!-- 归属信息 -->
        <div class="form-section">
          <div class="section-title">归属信息</div>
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
                <el-select v-model="form.environment_id" placeholder="选择环境" class="full-select">
                  <el-option v-for="env in environments" :key="env.id" :label="env.name" :value="env.id" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="启用状态">
            <el-switch v-model="form.enabled" active-text="启用" inactive-text="禁用" />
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
import { ref, reactive, onMounted, onUnmounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Edit, Delete, Check, InfoFilled } from '@element-plus/icons-vue'
import { getResources, createResource, updateResource, deleteResource } from '@/api/resources'
import { getSystems, getEnvironments } from '@/api/systems'
import { usePageActionsStore } from '@/stores/pageActions'

const pageActionsStore = usePageActionsStore()

const loading = ref(false)
const saving = ref(false)
const resources = ref([])
const systems = ref([])
const environments = ref([])
const dialogVisible = ref(false)
const editingResource = ref(null)
const tableRef = ref(null)
const selectedResources = ref([])

// 动态计算表格最大高度

const typeMap = {
  host: '主机',
  database: '数据库',
  middleware: '中间件'
}

const filters = reactive({
  system_id: null,
  type: null,
  enabled: null
})

const pagination = reactive({
  page: 1,
  pageSize: 10
})

const paginatedResources = computed(() => {
  const start = (pagination.page - 1) * pagination.pageSize
  const end = start + pagination.pageSize
  return resources.value.slice(start, end)
})

const form = reactive({
  business_use: '',
  display_name: '',
  type: 'host',
  host: '',
  port: 22,
  database_name: '',
  middleware_type: '',
  db_type: 'mysql',
  credentials: {
    username: '',
    password: '',
    status_url: '',
    sasl_mechanism: '',
    sasl_username: '',
    sasl_password: ''
  },
  system_id: null,
  environment_id: null,
  enabled: true
})

async function loadResources() {
  loading.value = true
  try {
    const filterObj = {}
    if (filters.system_id) filterObj.system_id = filters.system_id
    if (filters.type) filterObj.type = filters.type
    if (filters.enabled !== null) filterObj.enabled = filters.enabled
    resources.value = await getResources(filterObj)
  } finally {
    loading.value = false
  }
}

async function loadSystems() {
  systems.value = await getSystems()
}

async function onSystemChange(systemId) {
  form.environment_id = null
  if (systemId) {
    environments.value = await getEnvironments(systemId)
  } else {
    environments.value = []
  }
}

function onSelectionChange(selection) {
  selectedResources.value = selection
}

async function showDialog(resource = null) {
  editingResource.value = resource
  if (resource) {
    const creds = resource.credentials || {}
    Object.assign(form, {
      business_use: resource.business_use || '',
      display_name: resource.display_name || '',
      type: resource.type,
      host: resource.host || '',
      port: resource.port || 22,
      database_name: resource.database_name || '',
      middleware_type: resource.middleware_type || '',
      db_type: creds.db_type || 'mysql',
      credentials: {
        username: creds.username || '',
        password: '',
        status_url: creds.status_url || '',
        sasl_mechanism: creds.sasl_mechanism || '',
        sasl_username: creds.sasl_username || '',
        sasl_password: ''
      },
      system_id: resource.system_id,
      environment_id: null,
      enabled: resource.enabled
    })
    if (resource.system_id) {
      await onSystemChange(resource.system_id)
      form.environment_id = resource.environment_id
    } else {
      environments.value = []
    }
  } else {
    Object.assign(form, {
      business_use: '',
      display_name: '',
      type: 'host',
      host: '',
      port: 22,
      database_name: '',
      middleware_type: '',
      db_type: 'mysql',
      credentials: {
        username: '',
        password: '',
        status_url: '',
        sasl_mechanism: '',
        sasl_username: '',
        sasl_password: ''
      },
      system_id: null,
      environment_id: null,
      enabled: true
    })
    environments.value = []
  }
  dialogVisible.value = true
}

async function handleSave() {
  if (!form.business_use || !form.system_id || !form.environment_id) {
    ElMessage.warning('请填写必要信息')
    return
  }

  if (form.type === 'database') {
    if (!form.credentials.username) {
      ElMessage.warning('请填写数据库用户名')
      return
    }
    if (!editingResource.value && !form.credentials.password) {
      ElMessage.warning('请填写数据库密码')
      return
    }
  }

  saving.value = true
  try {
    let credentials = {}

    if (form.type === 'host') {
      credentials = { username: form.credentials.username }
    } else if (form.type === 'database') {
      credentials = {
        username: form.credentials.username,
        password: form.credentials.password,
        db_type: form.db_type
      }
    } else if (form.type === 'middleware') {
      if (form.middleware_type === 'redis') {
        credentials = { password: form.credentials.password }
      } else if (form.middleware_type === 'rabbitmq') {
        credentials = {
          username: form.credentials.username,
          password: form.credentials.password
        }
      } else if (form.middleware_type === 'nginx') {
        credentials = { status_url: form.credentials.status_url }
      } else if (form.middleware_type === 'kafka') {
        if (form.credentials.sasl_mechanism) {
          credentials = {
            sasl_mechanism: form.credentials.sasl_mechanism,
            sasl_username: form.credentials.sasl_username,
            sasl_password: form.credentials.sasl_password
          }
        }
      }
    }

    const payload = {
      business_use: form.business_use,
      display_name: form.display_name,
      name: form.business_use,
      type: form.type,
      system_id: form.system_id,
      environment_id: form.environment_id,
      enabled: form.enabled,
      credentials: credentials
    }

    if (form.type === 'host') {
      payload.host = form.host
      payload.port = form.port
    } else if (form.type === 'database') {
      payload.host = form.host
      payload.port = form.port
    } else if (form.type === 'middleware') {
      payload.host = form.host
      payload.port = form.port
      payload.tags = { middleware_type: form.middleware_type }
    }

    if (editingResource.value) {
      await updateResource(editingResource.value.id, payload)
      ElMessage.success('更新成功')
    } else {
      await createResource(payload)
      ElMessage.success('创建成功')
    }
    await loadResources()
    dialogVisible.value = false
  } finally {
    saving.value = false
  }
}

async function handleDelete(resource) {
  await ElMessageBox.confirm(`确定删除资源 "${resource.name}" 吗？`, '提示', { type: 'warning' })
  await deleteResource(resource.id)
  ElMessage.success('删除成功')
  await loadResources()
}

async function handleBatchDelete() {
  if (selectedResources.value.length === 0) return
  await ElMessageBox.confirm(`确定删除选中的 ${selectedResources.value.length} 个资源吗？`, '提示', { type: 'warning' })
  for (const resource of selectedResources.value) {
    await deleteResource(resource.id)
  }
  ElMessage.success('批量删除成功')
  tableRef.value?.clearSelection()
  await loadResources()
}

function formatTime(time) {
  if (!time) return '-'
  return new Date(time).toLocaleString()
}

onMounted(() => {
  loadResources()
  loadSystems()
  pageActionsStore.setActions([
    {
      label: '添加资源',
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

.resources-container {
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

.resource-table {
  flex: 1;
  width: 100%;
}

.resource-table :deep(th.el-table__cell) {
  padding: 12px 16px;
  background: #f5f3ff;
  text-align: left;
}

.resource-table :deep(td.el-table__cell) {
  padding: 14px 16px;
  text-align: left;
}

.resource-table :deep(.cell) {
  text-align: left;
}

/* 操作列内容居中 */
.resource-table :deep(.el-table__fixed-right .cell) {
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
}

/* 表格单元格样式 */
.cell-primary {
  font-family: 'DM Sans', sans-serif;
  font-weight: 600;
  color: var(--color-text-primary);
}

.cell-name {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  color: var(--color-text-secondary);
}

.cell-address {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  color: var(--color-primary);
}

.cell-normal {
  font-family: 'DM Sans', sans-serif;
  color: var(--color-text-secondary);
}

.cell-empty {
  font-family: 'DM Sans', sans-serif;
  color: var(--color-text-muted);
}

.cell-time {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--color-text-muted);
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
.resource-dialog :deep(.el-dialog) {
  border-radius: 16px;
}

.resource-dialog :deep(.el-dialog__header) {
  padding: 20px 24px;
  border-bottom: 1px solid var(--color-border-light);
}

.resource-dialog :deep(.el-dialog__title) {
  font-family: 'DM Sans', sans-serif;
  font-size: 18px;
  font-weight: 700;
  color: var(--color-text-primary);
}

.resource-dialog :deep(.el-dialog__body) {
  padding: 0;
}

.resource-form {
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

.auth-note {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 12px 16px;
  background: var(--color-info-bg);
  border-radius: 8px;
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  color: var(--color-text-secondary);
  margin-bottom: 16px;
}

.full-select {
  width: 100%;
}

.full-number {
  width: 100%;
}

.resource-form :deep(.el-form-item__label) {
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

/* Element Plus 表格暗色适配 */
.dark .el-table {
  background: var(--color-bg-card);
}

.dark .resource-table :deep(th.el-table__cell) {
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