import { defineStore } from 'pinia'
import { ref } from 'vue'

export const usePageActionsStore = defineStore('pageActions', () => {
  const actions = ref([])

  // 设置当前页面的操作按钮
  function setActions(newActions) {
    actions.value = newActions
  }

  // 清空操作按钮
  function clearActions() {
    actions.value = []
  }

  return {
    actions,
    setActions,
    clearActions
  }
})