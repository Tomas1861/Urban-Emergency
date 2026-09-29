<script setup>
import * as icons from '@element-plus/icons-vue'
defineProps({ name: { type: String, default: 'Grid' }, size: { type: [Number, String], default: 20 } })
</script>
<template><component :is="icons[name] || icons.Grid" class="ui-icon" :style="{ width: size + 'px', height: size + 'px' }" aria-hidden="true" /></template>
<style scoped>.ui-icon{display:inline-block;flex-shrink:0;vertical-align:middle}</style>
