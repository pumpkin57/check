<template>
  <el-tag :type="tagType" :effect="effect" size="small">
    {{ statusText }}
  </el-tag>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  status: {
    type: String,
    default: 'normal'
  },
  effect: {
    type: String,
    default: 'light'
  }
})

const statusMap = {
  normal: { text: '正常', type: 'success' },
  warning: { text: '警告', type: 'warning' },
  critical: { text: '严重', type: 'danger' }
}

const tagType = computed(() => statusMap[props.status]?.type || 'info')
const statusText = computed(() => statusMap[props.status]?.text || props.status)
</script>