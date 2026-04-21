import { createRouter, createWebHistory } from 'vue-router'
import Layout from '@/components/Layout.vue'

const routes = [
  {
    path: '/',
    component: Layout,
    children: [
      {
        path: '',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '首页概览' }
      },
      {
        path: 'resources',
        name: 'Resources',
        component: () => import('@/views/Resources.vue'),
        meta: { title: '资源管理' }
      },
      {
        path: 'inspections',
        name: 'Inspections',
        component: () => import('@/views/Inspections.vue'),
        meta: { title: '巡检管理' }
      },
      {
        path: 'results',
        name: 'Results',
        component: () => import('@/views/Results.vue'),
        meta: { title: '巡检记录' }
      },
      {
        path: 'reports',
        name: 'Reports',
        component: () => import('@/views/Reports.vue'),
        meta: { title: '报告中心' }
      },
      {
        path: 'alerts',
        name: 'AlertRules',
        component: () => import('@/views/AlertRules.vue'),
        meta: { title: '告警规则' }
      },
      {
        path: 'dictionaries',
        name: 'Dictionaries',
        component: () => import('@/views/Dictionaries.vue'),
        meta: { title: '全局配置' }
      },
      {
        path: 'integrations',
        name: 'Integrations',
        component: () => import('@/views/Integrations.vue'),
        meta: { title: '伙伴接口' }
      },
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('@/views/Settings.vue'),
        meta: { title: '系统管理' }
      },
      {
        path: 'tools',
        name: 'Tools',
        component: () => import('@/views/Tools.vue'),
        meta: { title: '运维工具' }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router