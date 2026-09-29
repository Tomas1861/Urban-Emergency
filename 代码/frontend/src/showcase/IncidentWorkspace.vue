<script setup>
import {computed,ref,watch} from 'vue'
import {useRoute,useRouter} from 'vue-router'
import {getEvent} from '../api/events.js'
import EventEditor from '../views/EventEditorView.vue'
import KnowledgeSelection from '../views/KnowledgeSelectionView.vue'
import PlanEditor from '../views/PlanEditorView.vue'
import TaskBoard from '../views/TaskBoardView.vue'
import ExecutionPanel from '../views/ExecutionPanelView.vue'
import ReportEditor from '../views/ReportEditorView.vue'
import EventStepper from '../components/EventStepper.vue'
import AssistantPanel from '../workbench/AssistantPanel.vue'
import XiaozhiMark from '../components/XiaozhiMark.vue'
import {incidentStages} from './incidentWorkflow.js'
import './incidentWorkspace.css'
const route=useRoute(),router=useRouter(),event=ref(null),loading=ref(false),error=ref(''),assistance=ref(false)
const isNew=computed(()=>route.name==='event-new')
const id=computed(()=>isNew.value?'new':String(route.params.id||''))
const activityId=computed(()=>event.value?.activity_id||String(route.query.activityId||route.query.activity||''))
const stage=computed(()=>incidentStages.find(s=>s.name===route.name)||incidentStages[0])
const views={'event-new':EventEditor,'event-editor':EventEditor,'knowledge-selection':KnowledgeSelection,'plan-editor':PlanEditor,'task-board':TaskBoard,'execution-panel':ExecutionPanel,'report-editor':ReportEditor}
let sequence=0
watch(()=>route.fullPath,()=>{assistance.value=false})
watch([()=>route.name,id,()=>isNew.value?route.query.activityId:null],async()=>{
 const n=++sequence;assistance.value=false;event.value=null;error.value='';loading.value=true
 try{if(!isNew.value){const e=await getEvent(id.value);if(n===sequence){event.value=e;if(route.query.activity!==e.activity_id)router.replace({path:route.path,query:{...route.query,activity:e.activity_id}})}}}
 catch(e){if(n===sequence)error.value=e.response?.data?.message||e.message}
 finally{if(n===sequence)loading.value=false}
},{immediate:true})
</script>
<template>
<div class="incident-workspace">
 <header class="sc-page-heading"><div><div class="eyebrow">EMERGENCY DECISION · INCIDENT</div><h1>{{isNew?'记录突发事件':event?.event_name||'事件处置'}}</h1><p>应急决策中心 / 事中处置 / {{isNew?'现场信息登记':stage.label}}</p></div><button class="btn" @click="assistance=true"><XiaozhiMark :size="26"/>小智协助</button></header>
 <div class="incident-context"><router-link :to="{path:'/showcase/decision',query:{activity:activityId,phase:'incident'}}">← 返回活动事中处置</router-link><span>{{isNew?'先记录现场，再核实信息':stage.hint}}</span></div>
 <p v-if="loading" class="incident-notice">正在读取事件资料…</p><p v-else-if="error" class="incident-notice" role="alert">{{error}}</p>
 <template v-else><EventStepper v-if="!isNew" :event-id="id" :activity-id="activityId"/>
 <div class="incident-content"><component :is="views[route.name]" :key="route.name+id" :id="id" :activity-id="activityId" :scene-id="route.query.sceneId"/></div>
 <footer class="incident-boundary">事件核查与方案编制 → 独立审核 → 调度到人 → 岗位执行与照片反馈 → 独立验收 → 事件复盘。候选经验由小智提炼，专人审核发布。</footer></template>
 <el-drawer v-model="assistance" title="小智协助 · 待办与记录" size="min(620px, 95vw)" append-to-body destroy-on-close><AssistantPanel v-if="assistance&&activityId" :activity-id="activityId" :event-id="isNew?undefined:id"/></el-drawer>
</div>
</template>
