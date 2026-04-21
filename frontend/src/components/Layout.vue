<template>
  <el-container class="layout-container">
    <el-aside width="240px" class="sidebar">
      <div class="logo">
        <div class="logo-icon">
          <el-icon :size="28"><Monitor /></el-icon>
        </div>
        <span class="logo-text">资源巡检</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        router
        class="sidebar-menu"
      >
        <el-menu-item index="/">
          <el-icon><Odometer /></el-icon>
          <span>首页概览</span>
        </el-menu-item>
        <el-menu-item index="/reports">
          <el-icon><DataAnalysis /></el-icon>
          <span>报告中心</span>
        </el-menu-item>
        <el-menu-item index="/settings">
          <el-icon><Setting /></el-icon>
          <span>系统管理</span>
        </el-menu-item>
        <el-menu-item index="/resources">
          <el-icon><Grid /></el-icon>
          <span>资源管理</span>
        </el-menu-item>
        <el-menu-item index="/inspections">
          <el-icon><Timer /></el-icon>
          <span>巡检管理</span>
        </el-menu-item>
        <el-menu-item index="/results">
          <el-icon><Document /></el-icon>
          <span>巡检记录</span>
        </el-menu-item>
        <el-menu-item index="/alerts">
          <el-icon><Bell /></el-icon>
          <span>告警规则</span>
        </el-menu-item>
        <el-menu-item index="/dictionaries">
          <el-icon><Collection /></el-icon>
          <span>全局配置</span>
        </el-menu-item>
        <el-menu-item index="/integrations">
          <el-icon><Connection /></el-icon>
          <span>伙伴接口</span>
        </el-menu-item>
        <el-menu-item index="/tools">
          <el-icon><Key /></el-icon>
          <span>运维工具</span>
        </el-menu-item>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="header">
        <div class="header-left">
          <h1 class="page-title">{{ pageTitle }}</h1>
        </div>
        <div class="header-right">
          <!-- 页面操作按钮 -->
          <div v-if="pageActionsStore.actions.length > 0" class="page-actions">
            <template v-for="(action, index) in pageActionsStore.actions" :key="index">
              <el-button
                :type="action.type || 'primary'"
                :danger="action.danger"
                :disabled="action.disabled"
                :loading="action.loading"
                @click="action.handler"
              >
                <el-icon v-if="action.icon"><component :is="action.icon" /></el-icon>
                {{ action.label }}
              </el-button>
            </template>
          </div>
          <!-- 主题切换按钮 -->
          <el-button class="theme-toggle-btn" @click="themeStore.toggleTheme()">
            <el-icon v-if="themeStore.theme === 'light'"><Moon /></el-icon>
            <el-icon v-else><Sunny /></el-icon>
          </el-button>
          <!-- 首页系统筛选 -->
          <el-select
            v-if="route.path === '/'"
            v-model="selectedSystem"
            placeholder="筛选系统"
            clearable
            class="system-select"
            @change="onSystemChange"
          >
            <el-option
              v-for="sys in systemStore.systems"
              :key="sys.id"
              :label="sys.name"
              :value="sys.id"
            />
          </el-select>
        </div>
      </el-header>
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useSystemStore } from '@/stores/system'
import { usePageActionsStore } from '@/stores/pageActions'
import { useThemeStore } from '@/stores/theme'

const route = useRoute()
const systemStore = useSystemStore()
const pageActionsStore = usePageActionsStore()
const themeStore = useThemeStore()

const activeMenu = computed(() => route.path)
const pageTitle = computed(() => route.meta?.title || '资源巡检系统')

const selectedSystem = ref(null)

function onSystemChange(val) {
  systemStore.setCurrentSystem(val)
}

// 路由变化时清空操作按钮
watch(() => route.path, () => {
  pageActionsStore.clearActions()
})

onMounted(() => {
  systemStore.loadSystems()
})
</script>

<style scoped>
.layout-container {
  height: 100vh;
  background: var(--color-bg-primary);
}

.sidebar {
  background: var(--color-sidebar-bg);
  overflow: hidden;
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.15);
}

.logo {
  height: 72px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 0 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.logo-icon {
  width: 44px;
  height: 44px;
  background: var(--color-primary-gradient);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}

.logo-text {
  color: #fff;
  font-size: 20px;
  font-weight: 700;
  letter-spacing: 1px;
}

.sidebar-menu {
  border-right: none;
  background: transparent;
  padding: 12px;
}

.sidebar-menu .el-menu-item {
  height: 48px;
  border-radius: 10px;
  margin-bottom: 4px;
  color: var(--color-sidebar-text);
  transition: all 0.3s ease;
  display: flex;
  align-items: center;
}

.sidebar-menu .el-menu-item .el-icon {
  margin-right: 12px;
}

.sidebar-menu .el-menu-item:hover {
  background: var(--color-sidebar-item-hover);
  color: var(--color-sidebar-text-active);
}

.sidebar-menu .el-menu-item.is-active {
  background: var(--color-sidebar-item-active);
  color: var(--color-sidebar-text-active);
  font-weight: 600;
  box-shadow: var(--shadow-sidebar-active);
}

.header {
  background: var(--color-bg-secondary);
  border-bottom: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 32px;
  box-shadow: var(--shadow-sm);
  height: 72px;
}

.header-left {
  display: flex;
  align-items: center;
}

.page-title {
  font-size: 22px;
  font-weight: 700;
  color: var(--color-text-primary);
  margin: 0;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.page-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.theme-toggle-btn {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: var(--color-bg-primary);
  border: 1px solid var(--color-border);
  color: var(--color-text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.3s ease;
}

.theme-toggle-btn:hover {
  background: var(--color-bg-hover);
  border-color: var(--color-border-hover);
  color: var(--color-primary);
}

.system-select {
  width: 180px;
}

.system-select :deep(.el-input__wrapper) {
  border-radius: 10px;
  background: var(--color-bg-primary);
  box-shadow: none;
  border: 1px solid var(--color-border);
}

.system-select :deep(.el-input__wrapper:hover) {
  border-color: var(--color-primary);
}

.system-select :deep(.el-input__inner) {
  color: var(--color-text-primary);
}

.system-select :deep(.el-input__inner::placeholder) {
  color: var(--color-text-muted);
}

.main-content {
  background: var(--color-bg-primary);
  padding: 24px;
  min-height: calc(100vh - 72px);
}
</style>