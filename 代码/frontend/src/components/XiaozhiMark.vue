<script setup>
import Icon from '../showcase/Icon.vue'
defineProps({size:{type:Number,default:32}})
</script>
<template><span class="xiaozhi-mark" :style="{width:size+'px',height:size+'px'}" aria-hidden="true"><Icon name="Connection" :size="Math.round(size*.66)"/></span></template>
<style scoped>
.xiaozhi-mark{display:inline-flex;align-items:center;justify-content:center;flex:none;vertical-align:middle;border-radius:28%;background:#143d48;color:#9ce4d1;box-shadow:inset 0 0 0 1px #8cdcc329;line-height:1}
</style>
