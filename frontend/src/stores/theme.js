import { defineStore } from 'pinia'
import { ref, watch } from 'vue'

export const useThemeStore = defineStore('theme', () => {
  const theme = ref(localStorage.getItem('theme') || 'light')

  // 监听主题变化，更新 localStorage 和 html class
  watch(theme, (newTheme) => {
    localStorage.setItem('theme', newTheme)
    updateHtmlClass(newTheme)
  })

  // 初始化时设置 html class
  function init() {
    updateHtmlClass(theme.value)
  }

  // 更新 html 标签的 class
  function updateHtmlClass(themeValue) {
    const html = document.documentElement
    if (themeValue === 'dark') {
      html.classList.add('dark')
    } else {
      html.classList.remove('dark')
    }
  }

  // 切换主题
  function toggleTheme() {
    theme.value = theme.value === 'light' ? 'dark' : 'light'
  }

  // 设置特定主题
  function setTheme(newTheme) {
    theme.value = newTheme
  }

  return {
    theme,
    init,
    toggleTheme,
    setTheme
  }
})