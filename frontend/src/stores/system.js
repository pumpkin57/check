import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getSystems, getEnvironments } from '@/api/systems'

export const useSystemStore = defineStore('system', () => {
  const systems = ref([])
  const environments = ref([])
  const currentSystem = ref(null)
  const currentEnvironment = ref(null)
  const loading = ref(false)

  // 加载系统列表
  async function loadSystems() {
    loading.value = true
    try {
      systems.value = await getSystems()
    } finally {
      loading.value = false
    }
  }

  // 加载环境列表
  async function loadEnvironments(systemId = null) {
    loading.value = true
    try {
      environments.value = await getEnvironments(systemId)
    } finally {
      loading.value = false
    }
  }

  // 设置当前系统
  function setCurrentSystem(systemId) {
    currentSystem.value = systemId
    currentEnvironment.value = null
  }

  // 设置当前环境
  function setCurrentEnvironment(environmentId) {
    currentEnvironment.value = environmentId
  }

  return {
    systems,
    environments,
    currentSystem,
    currentEnvironment,
    loading,
    loadSystems,
    loadEnvironments,
    setCurrentSystem,
    setCurrentEnvironment
  }
})