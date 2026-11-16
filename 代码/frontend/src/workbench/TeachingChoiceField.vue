<script setup>
import {computed} from 'vue'
const props=defineProps({modelValue:{type:Array,default:()=>[]},options:{type:Array,default:()=>[]},id:String,label:String,hint:String,limit:{type:Number,default:6},disabled:Boolean})
const emit=defineEmits(['update:modelValue'])
const choices=computed(()=>[...new Set([...props.modelValue,...props.options].filter(Boolean))])
function update(values){emit('update:modelValue',[...new Set(values.map(v=>v.trim()).filter(Boolean))])}
</script>
<template>
<div class="teaching-choice">
  <div class="choice-label"><label :for="id">{{label}}</label><span>可多选 · {{modelValue.length}} / {{limit}}</span></div>
  <el-select :id="id" :aria-label="label" :model-value="modelValue" @update:model-value="update" multiple filterable allow-create default-first-option :reserve-keyword="false" :multiple-limit="limit" :disabled="disabled" placeholder="选择或输入名称，回车新增" collapse-tags collapse-tags-tooltip :max-collapse-tags="2">
    <el-option v-for="item in choices" :key="item" :label="item" :value="item"/>
  </el-select>
  <p v-if="hint" class="choice-hint">{{hint}}</p>
</div>
</template>
<style scoped>
.teaching-choice{min-width:0;--el-color-primary:#168680;--el-border-color:#d1dfe6;--el-border-radius-base:8px}
.choice-label{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:7px}
.choice-label label{margin:0;font-size:12px;color:#4d6a79}.choice-label span{font-size:10px;color:#8497a3;white-space:nowrap}
.teaching-choice :deep(.el-select){width:100%;display:block}
.teaching-choice :deep(.el-select__wrapper){min-height:44px;padding:8px 10px;background:#fff;box-shadow:0 0 0 1px #d1dfe6 inset}
.teaching-choice :deep(.el-select__wrapper.is-focused){box-shadow:0 0 0 1px #168680 inset}
.teaching-choice :deep(.el-select__input){border:0;border-radius:0;padding:0;margin:0;min-height:0;height:24px;line-height:24px;background:transparent;box-shadow:none;outline:none;font-size:12px;color:#335464}
.teaching-choice :deep(.el-select__placeholder){font-size:12px;color:#8497a3}
.teaching-choice :deep(.el-tag){background:#edf7f4;border-color:#deece7;color:#327b70;font-size:11px}
.teaching-choice :deep(.el-tag svg){height:12px;width:12px}
.choice-hint{font-size:10px;color:#8a9ca7;line-height:1.7;margin:7px 0 0}
</style>
