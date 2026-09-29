<script setup>
import XiaozhiMark from '../components/XiaozhiMark.vue'
import {computed,ref,watch} from 'vue'
import {useRoute,useRouter} from 'vue-router'
import DecisionView from './DecisionView.vue'
import AssistantPanel from '../workbench/AssistantPanel.vue'
import RiskReportView from './RiskReportView.vue'
import ActivityIncidentView from './ActivityIncidentView.vue'
import Icon from './Icon.vue'
import DecisionLoop from './DecisionLoop.vue'
import ExperiencePhaseView from './ExperiencePhaseView.vue'
import {auth} from '../workbench/auth.js'
import './riskReport.css'
const route=useRoute(),router=useRouter(),generating=ref(false),assistanceOpen=ref(false)
watch(()=>route.fullPath,()=>{assistanceOpen.value=false})
// 无参数的旧决策链接仍进入事中处置；导航入口显式选择事前筹备。
const phase=computed(()=>['preparation','experience'].includes(route.query.phase)?route.query.phase:'incident')
function switchPhase(value){if(!auth.user?.admin&&!auth.user?.activities.some(a=>a.id===route.query.activity&&a.duties.includes('coordinator'))&&value!=='experience'){router.push({path:'/workbench/reviews',query:{activity:route.query.activity}});return}if(value==='incident'&&!auth.user?.admin){router.push({path:'/workbench/dispatch',query:{activity:route.query.activity}});return}router.push({path:'/showcase/decision',query:{...route.query,phase:value}})}
</script>
<template>
  <div class="sc-page-heading decision-center-heading"><div><div class="eyebrow">EMERGENCY DECISION CENTER</div><h1>应急决策中心</h1><p>感知现实、按职责协同，让经审核的经验回到下一次任务</p></div><button class="btn assistance-entry" :aria-expanded="assistanceOpen" aria-haspopup="dialog" @click="assistanceOpen=true"><XiaozhiMark :size="26"/>小智协助 <span class="entry-hint">查看待办 →</span></button></div>
  <nav class="decision-phases" aria-label="决策阶段">
    <button :class="{active:phase==='preparation'}" :disabled="generating" @click="switchPhase('preparation')"><Icon name="DocumentChecked" :size="23"/><span><b>事前筹备</b><small>核实现场与资料 · 引用经验 · 编制审核预案</small></span></button>
    <button :class="{active:phase==='incident'}" :disabled="generating" @click="switchPhase('incident')"><Icon name="Warning" :size="23"/><span><b>事中处置</b><small>核查事件 · 岗位接力 · 验收与经验回流</small></span></button>
    <button :class="{active:phase==='experience'}" :disabled="generating" @click="switchPhase('experience')"><Icon name="Collection" :size="23"/><span><b>事后复盘</b><small>回看结果与依据 · 审核经验 · 反馈改进</small></span></button>
  </nav>
  <router-link v-if="route.query.activity" class="btn" :to="{path:'/showcase/perception',query:{activity:route.query.activity}}">查看现场感知与气象 →</router-link>
  <el-drawer v-model="assistanceOpen" title="小智协助 · 待办与记录" size="min(620px, 95vw)" append-to-body destroy-on-close>
    <AssistantPanel v-if="assistanceOpen&&route.query.activity&&route.query.activity!=='demo'" :activity-id="String(route.query.activity)" :refresh-key="phase"/>
    <p v-else>请先选择一场实际活动，查看小智协助事项。</p>
  </el-drawer>
  <KeepAlive><component :is="phase==='experience'?ExperiencePhaseView:phase==='preparation'?RiskReportView:(route.query.activity&&route.query.activity!=='demo'?ActivityIncidentView:DecisionView)" @busy-change="generating=$event"/></KeepAlive>
  <DecisionLoop v-if="['preparation','incident'].includes(phase)" :busy="generating" :phase="phase"/>
</template>

<style scoped>.assistance-entry{background:#edf7f4;border-color:#c6dfd8;color:#25675f;white-space:nowrap}.assistance-entry .entry-hint{font-size:11px;color:#678b85;margin-left:8px}.decision-phases{grid-template-columns:repeat(3,minmax(0,1fr))}@media(max-width:850px){.decision-phases{grid-template-columns:1fr}}</style>
