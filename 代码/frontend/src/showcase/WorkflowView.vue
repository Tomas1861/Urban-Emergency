<script setup>
import {computed, ref} from 'vue'
import {useRoute, useRouter} from 'vue-router'
import Icon from './Icon.vue'
import XiaozhiMark from '../components/XiaozhiMark.vue'
import LegacyWorkflowEditor from './LegacyWorkflowEditor.vue'
import AgentEvidencePanel from './AgentEvidencePanel.vue'
import {labCapabilities, evidenceExamples} from './agentLab.js'
const route=useRoute(), router=useRouter()
const tab=computed(()=>route.query.view==='template'?'template':['compare','evidence'].includes(route.query.view)?'compare':'guide')
const selected=ref('plan'), example=ref('missing')
const capability=computed(()=>labCapabilities.find(n=>n.id===selected.value))
const sample=computed(()=>evidenceExamples[example.value])
function changeTab(view){router.replace({query:{...route.query,view}})}
function destination(path,phase){
  const activity=typeof route.query.activity==='string'&&route.query.activity!=='demo'?route.query.activity:undefined
  return {path,query:{...(activity?{activity}:{}),...(phase?{phase}:{}),...(path==='/showcase/decision'&&!activity?{activity:'demo'}:{})}}
}
const relationships=[
  {title:'应急决策中心',text:'分析问题，编制与审核方案',icon:'MagicStick',path:'/showcase/decision',phase:'preparation'},
  {title:'岗位协同工作台',text:'按责任执行，反馈与独立验收',icon:'User',path:'/workbench/dispatch'},
  {title:'教学实践与推演',text:'训练岗位判断，教师据实评价',icon:'School',path:'/showcase/activities',teaching:true},
]
</script>
<template>
<div class="agent-lab">
  <header class="al-hero">
    <div class="al-hero-copy"><div class="eyebrow">FUXING XIAOZHI · AGENT LAB</div><h1>小智协同实验室<span>让智能协作，看得见、可验证。</span></h1><p>从一份现场材料，到有依据的方案，再到岗位行动与经验复用。<br/>在这里看清小智做什么、依据从哪来、谁来作最后判断。</p><div class="al-hero-tags"><span>同一业务对象</span><span>可追溯依据</span><span>按职责接力</span></div></div>
    <div class="al-emblem" aria-hidden="true"><div class="al-orbit"></div><XiaozhiMark :size="88"/><span>复兴小智</span><small>辅助有据 · 行动有责</small></div>
  </header>
  <nav class="al-tabs" aria-label="实验室内容"><button v-for="[id,label,icon] in [['guide','协同机制','Connection'],['template','模板配置与优化','SetUp'],['compare','辅助效果对照','DocumentChecked']]" :key="id" :class="{active:tab===id}" :aria-current="tab===id?'page':undefined" @click="changeTab(id)"><Icon :name="icon" :size="17"/>{{label}}</button></nav>
  <template v-if="tab==='guide'">
    <section class="al-relationship" aria-label="与其他模块的关系">
      <div class="al-purpose"><small>本实验室的定位</small><b>解释机制 · 检查依据 · 对照评价</b><p>与业务流程共用成果和记录，实际办理仍回到对应工作台。</p></div>
      <router-link v-for="item in relationships" :key="item.title" :to="item.teaching?{path:item.path,query:{view:'teaching'}}:destination(item.path,item.phase)"><Icon :name="item.icon" :size="20"/><b>{{item.title}}</b><span>{{item.text}}</span><Icon name="ArrowRight" :size="13"/></router-link>
    </section>
    <section class="panel al-mechanism">
      <div class="panel-heading"><div><h2>一条协作链，各自承担什么</h2><p>点击环节，查看输入、输出与人工交接。</p></div><span class="tag teal">能力说明</span></div>
      <div class="al-steps" aria-label="协作环节"><button v-for="(item,i) in labCapabilities" :key="item.id" :class="{active:selected===item.id}" :aria-pressed="selected===item.id" @click="selected=item.id"><small>0{{i+1}}</small><Icon :name="item.icon" :size="24"/><b>{{item.title}}</b><span>{{item.mode.split(' + ')[0]}}</span></button></div>
      <div class="al-capability" :key="capability.id">
        <div class="al-capability-title"><div><span class="al-kicker">{{capability.mode}}</span><h3>{{capability.actor}}</h3><p>{{capability.intro}}</p></div><router-link class="btn" :to="destination(capability.path,capability.phase)">{{capability.destination}}<Icon name="TopRight" :size="15"/></router-link></div>
        <div class="al-io"><article><small>INPUT / 输入</small><ul><li v-for="item in capability.input" :key="item">{{item}}</li></ul></article><div class="al-transform"><XiaozhiMark :size="44"/><Icon name="Right" :size="20"/></div><article><small>OUTPUT / 输出</small><ul><li v-for="item in capability.output" :key="item">{{item}}</li></ul></article><article class="al-human"><small>HUMAN / 人工交接</small><p>{{capability.handoff}}</p></article></div>
        <div class="al-example"><span>合成示例</span><p>{{capability.example}}</p></div><p class="al-boundary"><Icon name="InfoFilled" :size="15"/>{{capability.boundary}}</p>
      </div>
    </section>
    <div class="al-lower">
      <section class="panel al-experiment"><div class="panel-heading"><div><h2>证据变了，交接如何改变</h2><p>教学机制示例 · 固定文案，不调用模型或写入业务记录</p></div></div><div class="al-example-switch"><button v-for="(item,id) in evidenceExamples" :key="id" :class="{active:example===id}" :aria-pressed="example===id" @click="example=id">{{item.label}}</button></div><div class="al-example-result" aria-live="polite"><span class="tag orange">{{sample.status}}</span><dl><dt>现场材料</dt><dd>{{sample.source}}</dd><dt>小智整理</dt><dd>{{sample.output}}</dd><dt>人来接手</dt><dd>{{sample.human}}</dd></dl></div></section>
      <section class="al-proof-callout"><span class="al-kicker">从展示走向验证</span><h2>用实际成果，检验辅助效果。</h2><p>以风险预案 Agent 为首个验证对象，查看资料快照、模型初稿、检查结果与独立评价。</p><div><span>同一材料</span><Icon name="Right" :size="14"/><span>人工 / 普通模型 / 小智</span></div><p class="al-small">完整配对并经人工评价后，再讨论质量与用时。已有记录按所选活动读取。</p><button class="btn primary" @click="changeTab('compare')">开展辅助效果对照<Icon name="ArrowRight" :size="16"/></button></section>
    </div>
    <section class="al-foundation" aria-label="共同底座"><Icon name="Connection" :size="22"/><div><b>Ontology：同一套对象与关系，贯通决策和行动。</b><p>活动 → 事件 → 方案版本 → 岗位任务 → 执行证据 → 候选经验。责任、状态与来源沿同一业务链关联，避免一份报告与现场行动各自为政。</p></div><router-link :to="destination('/showcase/ontology')">查看业务本体 →</router-link></section>
  </template>
  <LegacyWorkflowEditor v-else-if="tab==='template'"/>
  <AgentEvidencePanel v-else/>
</div>
</template>
<style scoped src="./agent-lab.css"></style>
