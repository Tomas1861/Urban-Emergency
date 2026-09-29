<script setup>
import {computed,ref,onUnmounted} from 'vue'
import {weatherAlerts} from './weatherAlerts.js'
const props=defineProps({weather:Object,activityId:String})
const clock=ref(Date.now()),timer=setInterval(()=>clock.value=Date.now(),30000)
onUnmounted(()=>clearInterval(timer))
const alerts=computed(()=>weatherAlerts(props.weather,clock.value))
</script>
<template>
<section class="priority-alerts"><header><div><small>PRIORITY ATTENTION</small><h3>优先关注与行动建议</h3></div><span>系统辅助 · 非官方预警</span></header><div class="alert-grid"><article v-for="alert in alerts" :key="alert.title"><b>{{alert.title}}</b><p>{{alert.body}}</p></article><article class="image-alert"><b>影像线索：疑似积水 · 模拟案例</b><p>建议补拍通道全景与排水口，安排现场核查；现有示例不足以判断通行安全。</p></article></div><footer>气象提示来自当前快照；影像为独立模拟案例，不合并为真实事件结论。<router-link v-if="activityId" :to="{path:'/showcase/library',query:{activity:activityId}}">查看相关依据 →</router-link></footer></section>
</template>
<style scoped>
.priority-alerts{margin:18px 20px 0;padding:20px;border:1px solid #af915666;border-top:3px solid #e6ba71;border-radius:9px;background:#213d49;color:#e2eef4}.priority-alerts header{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:16px}.priority-alerts small{font-size:10px;letter-spacing:2px;color:#e4c18b}.priority-alerts h3{font-size:19px;margin:4px 0 0}.priority-alerts header>span{font-size:11px;color:#edc888}.alert-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.alert-grid article{background:#102b3a;padding:14px 16px;border-radius:7px}.alert-grid b{font-size:14px;color:#f0d39e}.alert-grid p{font-size:12px;line-height:1.8;color:#bed0da;margin:8px 0 0}.image-alert{border-left:2px solid #65adba}.priority-alerts footer{font-size:11px;color:#9eb6c4;margin-top:14px;display:flex;justify-content:space-between;gap:12px}.priority-alerts a{white-space:nowrap;color:#91d5cd}@media(max-width:650px){.priority-alerts{margin:12px 12px 0;padding:15px}.alert-grid{grid-template-columns:1fr}.priority-alerts header,.priority-alerts footer{align-items:flex-start;flex-direction:column}}
</style>
