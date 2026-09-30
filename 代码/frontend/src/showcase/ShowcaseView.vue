<script setup>
import XiaozhiMark from '../components/XiaozhiMark.vue'
import { computed, ref, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from './Icon.vue'
import {auth} from '../workbench/auth.js'
import FuxingMap from './FuxingMap.vue'
import LibraryView from './LibraryView.vue'
import PerceptionView from './PerceptionView.vue'
import ActivityCenterView from './ActivityCenterView.vue'
import OntologyView from './OntologyView.vue'
import DecisionView from './DecisionCenterView.vue'
import IncidentWorkspace from './IncidentWorkspace.vue'
import WorkflowView from './WorkflowView.vue'
import TeachingView from './practice/TeachingView.vue'
import {state,ui,selectScenario} from './store.js'
import {libraryItems,objects} from './data.js'
import {registerShowcaseTools} from './webmcp.js'
import './showcase.css'
import './workspace.css'
import './overview-cockpit.css'
const route=useRoute(), router=useRouter()
const section=computed(()=>route.meta.incident ? 'decision' : route.params.section || 'overview')
const businessSections=new Set(['overview','activities','ontology','ontology-about','perception','decision','library'])
const wsLabel=computed(()=>businessSections.has(section.value)?'业务指挥中心':'教学与实践中心')
const fullNav=[{group:'业务工作台',items:[['workbench','User','我的工作台'],['overview','Odometer','运行总览'],['activities','Flag','活动中心'],['ontology','Connection','业务本体'],['perception','View','多元感知'],['decision','MagicStick','应急决策中心'],['library','Collection','场景与知识库']]},{group:'教学实践与评价',items:[['simulation','Position','实践与推演'],['reports','DataAnalysis','学习评价与复盘'],['workflow','Share','Agent 实验室']]}]
const nav=computed(()=>auth.user?.admin?fullNav:[{group:'岗位工作台',items:fullNav[0].items.filter(item=>['workbench','activities','ontology','perception','library'].includes(item[0])||(item[0]==='decision'&&auth.user?.activities.some(a=>a.id===route.query.activity&&a.duties.some(d=>['coordinator','reviewer'].includes(d)))))}])
const decisionEntryPhase=computed(()=>auth.user?.admin||auth.user?.activities.some(a=>a.id===route.query.activity&&a.duties.includes('coordinator'))?'preparation':'experience')
const realActivity=computed(()=>!!route.meta.incident||(section.value==='decision'&&route.query.activity&&route.query.activity!=='demo'))
const current=computed(()=>nav.value.flatMap(g=>g.items).find(n=>n[0]===section.value)?.[2]||'运行总览')
const go=(page)=>router.push({path:'/showcase/'+page,query:route.query.activity?{activity:route.query.activity}:{}})
const mapSelected=ref('east'), mobileNav=ref(false), info=ref(false)
const mapNames={east:'东侧主通道',north:'北侧备用通道',stage:'船台公园主舞台',medical:'医疗保障点',west:'西侧出入口'}
function openScenario(id){selectScenario(id);go('decision')}
let cleanupTools
onMounted(()=>{cleanupTools=registerShowcaseTools(router)})
onUnmounted(()=>cleanupTools?.())
</script>
<template>
<div class="showcase" :class="{'mobile-nav':mobileNav,'overview-pro':section==='overview'}">
  <aside class="sc-sidebar">
    <a class="sc-brand" href="/workbench"><XiaozhiMark :size="44"/><span><b>复兴小智<span class="brand-dot">.</span></b><small>FUXING ISLAND</small></span></a>
    <div class="workspace-label"><span class="workspace-mark">复</span><div>{{wsLabel}}<small>复兴小智 · 共用身份与职责</small></div></div>
    <nav v-for="group in nav" :key="group.group"><div class="nav-label">{{group.group}}</div><router-link v-for="[id,icon,label] in group.items" :key="id" :to="id==='workbench'?{path:'/workbench',query:{activity:route.query.activity}}:['activities','ontology','perception','library'].includes(id)?{path:'/showcase/'+id,query:{activity:route.query.activity}}:id==='decision'?{path:'/showcase/decision',query:{phase:decisionEntryPhase,activity:route.query.activity}}:'/showcase/'+id" :class="{active:section===id}" @click="mobileNav=false"><Icon :name="icon" :size="19"/><span>{{label}}</span><span v-if="id==='decision'" class="nav-number">1</span><span v-if="id==='workflow'" class="nav-new">LAB</span></router-link></nav>
    <router-link v-if="auth.user?.admin||['teacher','student'].includes(auth.user?.role)" :to="{path:auth.user?.role==='student'?'/teaching':'/showcase/activities',query:{view:auth.user?.role==='student'?undefined:'teaching',class:auth.user?.activities.find(a=>a.id===route.query.activity)?.class_id}}" class="btn">教学活动与评价 →</router-link><div class="sidebar-bottom"><div class="ontology-status"><span class="green-dot"></span>Ontology + Agentic<small>同一业务本体 · 贯通决策与行动</small></div><button @click="info=true"><Icon name="QuestionFilled" :size="17"/>演示说明与使用指引<Icon name="ArrowRight" :size="12"/></button><div class="sidebar-user"><span class="user-avatar">智</span><div>{{auth.user?.username}}<small>{{section==='ontology-about'?'业务理念 · 设计说明':section==='ontology'?'业务本体 · 理念与事实':section==='activities'?'活动管理 · 与工作台协同':realActivity?'活动方案 · 与工作台协同':'教学示例 · 演练记录'}}</small></div><span class="user-indicator"></span></div></div>
  </aside>
  <div class="sc-body">
    <header class="sc-topbar"><div class="breadcrumb"><button class="mobile-menu" @click="mobileNav=!mobileNav" aria-label="展开导航"><Icon name="Fold"/></button><span>复兴小智 · {{wsLabel}}</span><Icon name="ArrowRight" :size="12"/><strong>{{current}}</strong></div><div class="topbar-right"><span class="demo-chip"><i></i>{{section==='overview'?'运行总览 · 演示数据':section==='ontology-about'?'设计思路':section==='ontology'?(route.query.view==='records'?'实际业务记录':'设计思路'):section==='activities'?'活动管理':realActivity?'活动业务编制':'教学演练'}}</span><button class="icon-btn" aria-label="查看演示说明" @click="info=true"><Icon name="Bell"/><span class="notification-dot"></span></button><span class="top-avatar">智</span></div></header>
    <main class="sc-content">
      <IncidentWorkspace v-if="route.meta.incident"/>
      <template v-else-if="section==='overview'">
        <div class="sc-page-heading"><div><div class="eyebrow">OPERATIONS OVERVIEW</div><h1>让每一次决策，有据可循<span class="heading-dot">。</span></h1><p>复兴岛船台公园 · 大型演艺活动全流程应急协同</p></div><div class="heading-actions"><span class="date-tag"><Icon name="Calendar" :size="16"/>2026.09.05 · 演示场次</span><button class="btn primary" @click="openScenario('east')"><Icon name="Plus" :size="17"/>创建应急事件</button></div></div>
        <div class="overview-metrics"><div v-for="m in [{title:'当前演示活动',value:'01',unit:'场',icon:'Flag',foot:'复兴岛 · 江畔音乐节',color:'blue'},{title:'场景与专业知识',value:String(libraryItems.length+state.customKnowledge.length),unit:'项',icon:'Collection',foot:'场景 / 预案 / 案例 / 岗位 SOP',color:'teal'},{title:'关联业务对象',value:String(objects.length),unit:'个',icon:'Connection',foot:'空间、资源、事件与岗位',color:'purple'},{title:'待处理应急事件',value:'01',unit:'起',icon:'Warning',foot:'东侧主通道 · 设施故障',color:'orange'}]" :key="m.title" class="metric"><div><span>{{m.title}}</span><strong>{{m.value}}<small>{{m.unit}}</small></strong><p>{{m.foot}}</p></div><span class="metric-icon" :class="m.color"><Icon :name="m.icon" :size="23"/></span></div></div>
        <div class="overview-main"><section class="panel map-panel"><div class="panel-heading"><div><h2><span class="tiny-square"></span>活动场景态势</h2><span class="muted">对象关联与现场状态</span></div><button class="text-btn" @click="go('ontology')">查看业务本体<Icon name="ArrowRight" :size="12"/></button></div><FuxingMap :selected="mapSelected" @select="mapSelected=$event"/></section><section class="panel event-panel"><div class="panel-heading"><h2>事件关注</h2><span class="tag orange">待研判</span></div><div class="event-body"><div class="event-id">INC-DEMO-001 <span>演出中 · T+30min</span></div><div class="event-symbol"><Icon name="Warning" :size="25"/></div><h3>{{mapNames[mapSelected]}}</h3><p v-if="mapSelected==='east'">临时设施故障导致通道无法通行，东侧观众持续聚集，需要研判备用路径与岗位调配。</p><p v-else>已定位到当前场景对象。查看对象的关联关系、状态来源与可用行动，纳入本次应急决策。</p><div class="event-facts"><span><Icon name="Location" :size="15"/>船台公园</span><span><Icon name="User" :size="15"/>9名保障人员</span></div><div class="related-label">本体关联</div><div class="object-tags"><span>通道 PASS-E</span><span>区域 ZONE-E</span><span>安保 S1—S4</span></div><button class="btn primary full" @click="go('decision')">进入决策工作台<Icon name="ArrowRight" :size="15"/></button></div></section></div>
        <section class="panel process-panel"><div class="panel-heading"><div><h2>从事件到行动的决策闭环</h2><span class="muted">同一对象、同一依据、同一方案版本</span></div><span class="tag teal"><Icon name="Connection" :size="13"/>本体驱动</span></div><div class="process-flow"><button v-for="(p,i) in [['ChatDotRound','事件理解','识别对象与信息缺口','decision'],['Search','知识检索','关联预案与岗位依据','library'],['MagicStick','方案生成','编排动作与资源','decision'],['DocumentChecked','人工审核','确认行动与授权','decision'],['Position','虚拟推演','验证方案与动态调整','simulation'],['DataAnalysis','复盘评价','沉淀经验与实验报告','reports']]" :key="p[1]" @click="go(p[3])"><span class="process-icon" :class="{first:i===0}"><Icon :name="p[0]" :size="22"/></span><b>{{p[1]}}</b><small>{{p[2]}}</small><Icon v-if="i<5" class="process-arrow" name="ArrowRight" :size="14"/></button></div></section>
        <div class="overview-lower"><section class="panel"><div class="panel-heading"><h2>典型应急场景</h2><button class="text-btn" @click="go('library')">全部场景<Icon name="ArrowRight" :size="12"/></button></div><div class="scenario-rows"><button v-for="(s,i) in [['Warning','通道故障与人群拥挤','通行受阻 · 人员疏导','orange'],['Lightning','舞台临建设施隐患','专业核查 · 整改复验','blue'],['Pouring','强降雨与演出调整','气象变化 · 人机决策','teal']]" :key="s[1]" @click="openScenario(['east','structure','weather'][i])"><span class="scenario-icon" :class="s[3]"><Icon :name="s[0]"/></span><span><b>{{s[1]}}</b><small>{{s[2]}}</small></span><span class="row-code">SCN-00{{i+1}}</span><Icon name="ArrowRight" :size="13"/></button></div></section><section class="teaching-banner"><div class="eyebrow">LEARN BY DECIDING</div><span class="teaching-art"><Icon name="School" :size="80"/></span><h2>把应急现场，变成实验课堂。</h2><p>设计 Agent 工作流，注入事件扰动，<br/>在同一场景中比较不同决策。</p><button class="btn" @click="go('workflow')">进入 Agent 实验室<Icon name="ArrowRight" :size="15"/></button></section></div>
      </template>
      <ActivityCenterView v-else-if="section==='activities'"/>
      <OntologyView v-else-if="section==='ontology'"/>
      <LibraryView v-else-if="section==='library'"/><PerceptionView v-else-if="section==='perception'"/>
      <DecisionView v-else-if="section==='decision'"/>
      <TeachingView v-else-if="section==='simulation'" mode="practice"/>
      <WorkflowView v-else-if="section==='workflow'"/>
      <TeachingView v-else-if="section==='reports'" mode="reports"/>
      <div v-else class="panel empty-state"><h3>没有找到这个工作台</h3><button class="btn" @click="go('overview')">返回运行总览</button></div>
      <footer class="sc-footer"><span>复兴小智 · 复兴岛大型活动应急协同与人机决策实践平台</span><span><i class="green-dot"></i>{{section==='ontology-about'?'设计思路 · 能力边界以实现为准':section==='ontology'?(route.query.view==='records'?'实际业务记录 · 按活动与权限展示':'设计说明 · 能力边界以实现为准'):section==='activities'?'活动记录 · 按职责协同':realActivity?'活动资料与方案版本 · 提交工作台独立审核':'教学示例数据 · 非现场指挥依据'}}</span></footer>
    </main>
  </div>
  <div v-if="ui.toast" class="sc-toast" :class="ui.toastType" role="status"><Icon :name="ui.toastType==='error'?'WarningFilled':'CircleCheckFilled'" :size="19"/><span>{{ui.toast}}</span><button class="icon-btn" @click="ui.toast=''" aria-label="关闭提示"><Icon name="Close" :size="14"/></button></div>
  <div v-if="info" class="modal-backdrop" @click.self="info=false"><section class="modal" role="dialog" aria-modal="true" aria-labelledby="info-title"><button class="modal-close icon-btn" @click="info=false" aria-label="关闭"><Icon name="Close"/></button><span class="tag orange">展示系统</span><h2 id="info-title">同一个复兴小智，按职责协同</h2><p>从典型场景创建事件，关联知识与业务对象，生成和修改方案，审核后开展虚拟推演，最后生成复盘报告。</p><p>复兴小智包含岗位协同工作台与教学、实践功能。选择实际活动后，预案与风险报告保存到该活动，由工作台独立审核；岗位执行和经验发布回到工作台完成。教学示例与虚拟推演保存在浏览器，不等同于实际活动的执行或批准。</p><button class="btn primary" @click="info=false;go('decision')">开始一次决策实验<Icon name="ArrowRight" :size="16"/></button></section></div>
</div>
</template>

<style scoped>
</style>
