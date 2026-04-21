<template>
  <div class="dashboard-container">
    <!-- 统计卡片区域 -->
    <section class="stats-section">
      <div class="stats-grid">
        <!-- 系统总数 -->
        <div class="stat-card" style="--delay: 0ms; --accent: #667eea">
          <div class="card-header">
            <div class="card-icon">
              <el-icon :size="24"><School /></el-icon>
            </div>
            <el-button class="refresh-btn" @click="loadStats" :loading="loading" circle size="small">
              <el-icon :size="14"><Refresh /></el-icon>
            </el-button>
          </div>
          <div class="card-body">
            <div class="stat-number">{{ animatedStats.systems }}</div>
            <div class="stat-label">系统总数</div>
          </div>
          <div class="card-footer">
            <div class="progress-ring">
              <el-progress
                type="circle"
                :percentage="getHealthPercent(stats.systems)"
                :width="52"
                :stroke-width="getStrokeWidth(stats.systems)"
                :color="getProgressColor(stats.systems)"
              >
                <template #default="{ percentage }">
                  <span class="progress-text" :class="{ warning: percentage < 100 }">{{ percentage }}%</span>
                </template>
              </el-progress>
            </div>
            <div class="stat-details">
              <div class="detail-item">
                <span class="dot normal"></span>
                <span class="detail-value">{{ stats.systems.normal }}</span>
                <span class="detail-label">正常</span>
              </div>
              <div class="detail-item" :class="{ warning: stats.systems.abnormal > 0 }">
                <span class="dot abnormal"></span>
                <span class="detail-value">{{ stats.systems.abnormal }}</span>
                <span class="detail-label">异常</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 环境总数 -->
        <div class="stat-card" style="--delay: 80ms; --accent: #f093fb">
          <div class="card-header">
            <div class="card-icon">
              <el-icon :size="24"><Compass /></el-icon>
            </div>
            <el-button class="refresh-btn" @click="loadStats" :loading="loading" circle size="small">
              <el-icon :size="14"><Refresh /></el-icon>
            </el-button>
          </div>
          <div class="card-body">
            <div class="stat-number">{{ animatedStats.environments }}</div>
            <div class="stat-label">环境总数</div>
          </div>
          <div class="card-footer">
            <div class="progress-ring">
              <el-progress
                type="circle"
                :percentage="getHealthPercent(stats.environments)"
                :width="52"
                :stroke-width="getStrokeWidth(stats.environments)"
                :color="getProgressColor(stats.environments)"
              >
                <template #default="{ percentage }">
                  <span class="progress-text" :class="{ warning: percentage < 100 }">{{ percentage }}%</span>
                </template>
              </el-progress>
            </div>
            <div class="stat-details">
              <div class="detail-item">
                <span class="dot normal"></span>
                <span class="detail-value">{{ stats.environments.normal }}</span>
                <span class="detail-label">正常</span>
              </div>
              <div class="detail-item" :class="{ warning: stats.environments.abnormal > 0 }">
                <span class="dot abnormal"></span>
                <span class="detail-value">{{ stats.environments.abnormal }}</span>
                <span class="detail-label">异常</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 资源总数 -->
        <div class="stat-card" style="--delay: 160ms; --accent: #4facfe">
          <div class="card-header">
            <div class="card-icon">
              <el-icon :size="24"><Monitor /></el-icon>
            </div>
            <el-button class="refresh-btn" @click="loadStats" :loading="loading" circle size="small">
              <el-icon :size="14"><Refresh /></el-icon>
            </el-button>
          </div>
          <div class="card-body">
            <div class="stat-number">{{ animatedStats.resources }}</div>
            <div class="stat-label">资源总数</div>
          </div>
          <div class="card-footer">
            <div class="progress-ring">
              <el-progress
                type="circle"
                :percentage="getHealthPercent(stats.resources)"
                :width="52"
                :stroke-width="getStrokeWidth(stats.resources)"
                :color="getProgressColor(stats.resources)"
              >
                <template #default="{ percentage }">
                  <span class="progress-text" :class="{ warning: percentage < 100 }">{{ percentage }}%</span>
                </template>
              </el-progress>
            </div>
            <div class="stat-details">
              <div class="detail-item">
                <span class="dot normal"></span>
                <span class="detail-value">{{ stats.resources.normal }}</span>
                <span class="detail-label">正常</span>
              </div>
              <div class="detail-item" :class="{ warning: stats.resources.abnormal > 0 }">
                <span class="dot abnormal"></span>
                <span class="detail-value">{{ stats.resources.abnormal }}</span>
                <span class="detail-label">异常</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- 快捷操作区域 -->
    <section class="actions-section">
      <div class="section-title">快捷操作</div>
      <div class="actions-grid">
        <div class="action-card" @click="router.push('/inspections')" style="--accent: #667eea">
          <div class="action-icon">
            <el-icon :size="32"><Timer /></el-icon>
          </div>
          <span class="action-label">执行巡检</span>
        </div>

        <div class="action-card" @click="handleGenerateReport" style="--accent: #52c41a">
          <div class="action-icon">
            <el-icon :size="32"><Document /></el-icon>
          </div>
          <span class="action-label">生成报告</span>
        </div>

        <div class="action-card" @click="router.push('/resources')" style="--accent: #faad14">
          <div class="action-icon">
            <el-icon :size="32"><Plus /></el-icon>
          </div>
          <span class="action-label">添加资源</span>
        </div>

        <div class="action-card" @click="router.push('/alerts')" style="--accent: #f5576c">
          <div class="action-icon">
            <el-icon :size="32"><Bell /></el-icon>
          </div>
          <span class="action-label">告警规则</span>
        </div>
      </div>
    </section>

    <!-- 最近告警区域 -->
    <section class="alerts-section">
      <div class="section-title">最近告警</div>
      <div class="alerts-card">
        <div class="alerts-list" v-loading="loading">
          <div v-if="recentAlerts.length === 0" class="alerts-empty">
            <el-icon :size="40" class="empty-icon"><CircleCheck /></el-icon>
            <span class="empty-text">系统运行正常，暂无告警</span>
          </div>
          <div
            v-for="alert in recentAlerts"
            :key="alert.id"
            class="alert-item"
            :class="'level-' + alert.level"
          >
            <div class="alert-indicator"></div>
            <div class="alert-icon-box">
              <el-icon :size="16"><WarningFilled /></el-icon>
            </div>
            <div class="alert-content">
              <span class="alert-text">{{ alert.content }}</span>
              <span class="alert-time">{{ formatTime(alert.created_at) }}</span>
            </div>
            <el-tag
              :type="alert.level === 'critical' ? 'danger' : 'warning'"
              size="small"
              effect="dark"
              class="alert-tag"
            >
              {{ alert.level === 'critical' ? '严重' : '警告' }}
            </el-tag>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { School, Compass, Monitor, Timer, Document, Plus, Bell, CircleCheck, WarningFilled, Refresh } from '@element-plus/icons-vue'
import { getSystems, getEnvironments } from '@/api/systems'
import { getResources } from '@/api/resources'
import { getAlerts } from '@/api/alerts'
import { generateReport } from '@/api/reports'
import { useSystemStore } from '@/stores/system'

const router = useRouter()
const systemStore = useSystemStore()
const loading = ref(false)

const stats = reactive({
  systems: { total: 0, normal: 0, abnormal: 0 },
  environments: { total: 0, normal: 0, abnormal: 0 },
  resources: { total: 0, normal: 0, abnormal: 0 }
})

const animatedStats = reactive({
  systems: 0,
  environments: 0,
  resources: 0
})

const recentAlerts = ref([])

// Animated counter
function animateValue(target, key, duration = 800) {
  const start = 0
  const end = target
  const startTime = performance.now()

  function update(currentTime) {
    const elapsed = currentTime - startTime
    const progress = Math.min(elapsed / duration, 1)
    const easeProgress = 1 - Math.pow(1 - progress, 3)
    animatedStats[key] = Math.floor(start + (end - start) * easeProgress)

    if (progress < 1) {
      requestAnimationFrame(update)
    }
  }

  requestAnimationFrame(update)
}

async function loadStats() {
  loading.value = true
  try {
    const currentSystemId = systemStore.currentSystem

    // 系统统计
    const systems = await getSystems()
    stats.systems.total = systems.length
    stats.systems.normal = systems.filter(s => s.enabled).length
    stats.systems.abnormal = systems.filter(s => !s.enabled).length

    // 环境统计（跟随系统筛选）
    const environments = await getEnvironments(currentSystemId)
    stats.environments.total = environments.length
    stats.environments.normal = environments.filter(e => e.enabled).length
    stats.environments.abnormal = environments.filter(e => !e.enabled).length

    // 资源统计（使用 enabled 字段）
    const resourceFilters = currentSystemId ? { system_id: currentSystemId } : {}
    const resources = await getResources(resourceFilters)
    stats.resources.total = resources.length
    stats.resources.normal = resources.filter(r => r.enabled).length
    stats.resources.abnormal = resources.filter(r => !r.enabled).length

    // 动画计数
    animateValue(stats.systems.total, 'systems')
    setTimeout(() => animateValue(stats.environments.total, 'environments'), 100)
    setTimeout(() => animateValue(stats.resources.total, 'resources'), 200)

    recentAlerts.value = await getAlerts({ limit: 10 })
  } finally {
    loading.value = false
  }
}

// 计算健康度百分比
function getHealthPercent(stat) {
  if (stat.total === 0) return 100
  return Math.round((stat.normal / stat.total) * 100)
}

// 根据健康度返回进度条颜色
function getProgressColor(stat) {
  const percent = getHealthPercent(stat)
  if (percent >= 80) return 'var(--color-success)'
  if (percent >= 50) return 'var(--color-warning)'
  return 'var(--color-danger)'
}

// 根据健康度返回进度条宽度
function getStrokeWidth(stat) {
  const percent = getHealthPercent(stat)
  return percent === 100 ? 3 : 4
}

async function handleGenerateReport() {
  try {
    await generateReport({})
    ElMessage.success('报告生成成功')
    router.push('/reports')
  } catch (e) {
    // 错误已在拦截器处理
  }
}

function formatTime(time) {
  if (!time) return '-'
  return new Date(time).toLocaleString()
}

watch(() => systemStore.currentSystem, () => {
  loadStats()
})

onMounted(() => {
  loadStats()
})
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&display=swap');

.dashboard-container {
  display: flex;
  flex-direction: column;
  gap: 28px;
}

/* 统计卡片区域 */
.stats-section {
  margin-bottom: 4px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
}

@media (max-width: 900px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
}

.stat-card {
  background: var(--color-bg-card);
  border-radius: 16px;
  padding: 20px 24px;
  border: 1px solid var(--color-border-light);
  display: flex;
  flex-direction: column;
  gap: 16px;
  transition: all 0.3s ease;
  animation: fadeIn 0.5s ease forwards;
  animation-delay: var(--delay);
  opacity: 0;
  transform: translateY(10px);
  position: relative;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.stat-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 8px;
  right: 8px;
  height: 2px;
  border-radius: 0 0 2px 2px;
  background: linear-gradient(90deg, var(--accent), color-mix(in srgb, var(--accent) 50%, white));
}

@keyframes fadeIn {
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.stat-card:hover {
  border-color: color-mix(in srgb, var(--accent) 50%, transparent);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
  transform: translateY(-2px);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  background: linear-gradient(135deg, var(--accent), color-mix(in srgb, var(--accent) 60%, white));
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.refresh-btn {
  background: var(--color-bg-primary);
  border: 1px solid var(--color-border);
  color: var(--color-text-muted);
  opacity: 0;
  transition: all 0.2s ease;
}

.stat-card:hover .refresh-btn {
  opacity: 1;
}

.refresh-btn:hover {
  background: var(--color-bg-hover);
  color: var(--color-primary);
  border-color: var(--color-primary);
}

.card-body {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  text-align: center;
  padding: 8px 0;
}

.stat-number {
  font-family: 'JetBrains Mono', monospace;
  font-size: 56px;
  font-weight: 700;
  color: var(--accent);
  line-height: 1;
  letter-spacing: -2px;
}

.stat-label {
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  font-weight: 500;
  color: var(--color-text-muted);
  letter-spacing: 0.5px;
}

.card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--color-border-light);
}

.progress-ring {
  flex-shrink: 0;
}

.progress-text {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  font-weight: 600;
  color: var(--color-success);
}

.progress-text.warning {
  color: var(--color-warning);
}

.stat-details {
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 1;
}

.detail-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.detail-item.warning {
  background: var(--color-danger-bg);
  padding: 4px 10px;
  border-radius: 6px;
  margin: -4px -10px;
  padding: 4px 10px;
}

.detail-item.warning .detail-value {
  color: var(--color-danger);
  font-weight: 700;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.dot.normal {
  background: var(--color-success);
  box-shadow: 0 0 6px rgba(52, 211, 153, 0.4);
}

.dot.abnormal {
  background: var(--color-danger);
  box-shadow: 0 0 6px rgba(248, 113, 113, 0.4);
}

.detail-value {
  font-family: 'JetBrains Mono', monospace;
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text-primary);
}

.detail-label {
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  color: var(--color-text-secondary);
}

/* 快捷操作区域 */
.actions-section {
  margin-bottom: 4px;
}

.section-title {
  font-family: 'DM Sans', sans-serif;
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text-primary);
  margin-bottom: 16px;
}

.actions-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

@media (max-width: 900px) {
  .actions-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 500px) {
  .actions-grid {
    grid-template-columns: 1fr;
  }
}

.action-card {
  background: var(--color-bg-card);
  border-radius: 16px;
  padding: 28px 20px;
  border: 1px solid var(--color-border);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.action-card:hover {
  border-color: var(--accent);
  transform: translateY(-6px);
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.12);
}

.action-card:active {
  transform: translateY(-4px);
}

.action-icon {
  width: 64px;
  height: 64px;
  border-radius: 16px;
  background: linear-gradient(135deg, var(--accent) 0%, color-mix(in srgb, var(--accent) 70%, white) 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.action-label {
  font-family: 'DM Sans', sans-serif;
  font-size: 15px;
  font-weight: 600;
  color: var(--color-text-primary);
  text-align: center;
}

/* 告警区域 */
.alerts-section {
  margin-bottom: 4px;
}

.alerts-card {
  background: var(--color-bg-card);
  border-radius: 16px;
  border: 1px solid var(--color-border-light);
  overflow: hidden;
}

.alerts-list {
  max-height: 280px;
  overflow-y: auto;
}

.alerts-empty {
  padding: 40px 24px;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.empty-icon {
  color: var(--color-success);
}

.empty-text {
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  color: var(--color-text-muted);
}

.alert-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 14px 20px;
  border-bottom: 1px solid var(--color-border-light);
  transition: background 0.2s ease;
}

.alert-item:last-child {
  border-bottom: none;
}

.alert-item:hover {
  background: var(--color-bg-hover);
}

.alert-item.level-warning .alert-indicator {
  background: var(--color-warning);
}

.alert-item.level-critical .alert-indicator {
  background: var(--color-danger);
}

.alert-indicator {
  width: 4px;
  height: 32px;
  border-radius: 2px;
  background: var(--color-border);
}

.alert-icon-box {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.alert-item.level-critical .alert-icon-box {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

.alert-content {
  flex: 1;
  min-width: 0;
}

.alert-text {
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  font-weight: 500;
  color: var(--color-text-primary);
  display: block;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.alert-time {
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  color: var(--color-text-muted);
  display: block;
  margin-top: 2px;
}

.alert-tag {
  font-family: 'DM Sans', sans-serif;
  font-size: 11px;
  border-radius: 6px;
}
</style>