<script setup>
import {ref,computed,watch} from 'vue'
import {useRouter,useRoute} from 'vue-router'
import Icon from './Icon.vue'
import {uuid} from '../uuid.js'
import {defaultWorkflow,libraryTypes} from './data.js'
import {state,notify,download} from './store.js'
import {configuration,cloneConfig,validateConfiguration,removeNode,restoreNode} from './workflowConfig.js'
const router=useRouter(),route=useRoute(),selected=ref('understand'),dragged=ref(null),testResult=ref(null),reason=ref(''),undo=ref(null)
if(!state.workflowDraft||!Array.isArray(state.workflowDraft.workflow)||!Array.isArray(state.workflowDraft.knowledgeTypes))state.workflowDraft={...configuration(state.workflow,state.knowledgeTypes),removed:[]}
if(!Array.isArray(state.workflowHistory))state.workflowHistory=[]
const draft=computed(()=>state.workflowDraft)
const node=computed(()=>draft.value.workflow.find(n=>n.id===selected.value))
const snapshot=()=>configuration(draft.value.workflow,draft.value.knowledgeTypes)
const changed=computed(()=>JSON.stringify(snapshot())!==JSON.stringify(configuration(state.workflow,state.knowledgeTypes)))
const enabled=computed(()=>draft.value.workflow.filter(n=>n.enabled).length)
const restorable=computed(()=>defaultWorkflow.filter(n=>!draft.value.workflow.some(d=>d.id===n.id)).map(n=>(draft.value.removed||[]).find(r=>r.node.id===n.id)||{node:n,index:defaultWorkflow.findIndex(d=>d.id===n.id)}))
watch(()=>draft.value.workflow.map(n=>n.id),ids=>{if(!ids.includes(selected.value))selected.value=ids[0]||''},{immediate:true})
watch(draft,()=>{testResult.value=null;undo.value=null},{deep:true,flush:'sync'})
function move(index,delta){const target=index+delta;if(target<0||target>=draft.value.workflow.length)return;const list=[...draft.value.workflow];[list[index],list[target]]=[list[target],list[index]];draft.value.workflow=list}
function drop(index){if(dragged.value===null)return;const list=[...draft.value.workflow];const [item]=list.splice(dragged.value,1);if(item)list.splice(index,0,item);draft.value.workflow=list;dragged.value=null}
function test(){try{validateConfiguration(snapshot());testResult.value={ok:true,text:'顺序、必需节点与知识范围校验通过。可进入一次完整决策实验。'};return true}catch(e){testResult.value={ok:false,text:e.message};return false}}
function remove(id){
  const index=draft.value.workflow.findIndex(n=>n.id===id),removed=draft.value.workflow[index]
  if(!removed)return
  try{
    const next=removeNode(draft.value,id),before=cloneConfig(draft.value)
    next.removed=[...(draft.value.removed||[]).filter(r=>r.node.id!==id),{node:cloneConfig(removed),index}]
    state.workflowDraft=next;undo.value=before;notify('节点已从草稿移除，可撤销或恢复；保存前不会影响已应用配置。')
  }catch(e){notify(e.message,'error')}
}
function restore(item){const next=restoreNode(draft.value,item.node,item.index);next.removed=(next.removed||[]).filter(r=>r.node.id!==item.node.id);state.workflowDraft=next;selected.value=item.node.id;undo.value=null}
function reset(){const before=cloneConfig(draft.value);state.workflowDraft={...configuration(defaultWorkflow,['scenario','plan','case','sop']),removed:[]};undo.value=before;selected.value='understand';notify('默认配置已载入草稿，保存后应用；历史版本保留。')}
function undoChange(){if(!undo.value)return;state.workflowDraft=cloneConfig(undo.value);undo.value=null}
function save(){
  if(!test()){notify(testResult.value.text,'error');return false}
  if(!changed.value&&state.workflowHistory.length){notify('配置没有变化，当前版本已保存。');return true}
  const before=configuration(state.workflow,state.knowledgeTypes),next=snapshot(),now=new Date().toISOString()
  const number=Math.max(Number(state.workflowRevision)||0,...state.workflowHistory.map(v=>Number(v.number)||0))+1
  const baseline=state.workflowHistory.length?state.workflowHistory:[{id:uuid(),number:0,createdAt:now,reason:'首次版本保存前的配置快照',config:before}]
  state.workflowHistory=[{id:uuid(),number,createdAt:now,reason:reason.value.trim()||'更新教学模板配置',config:next},...baseline].slice(0,20)
  state.workflow=cloneConfig(next.workflow);state.knowledgeTypes=[...next.knowledgeTypes];state.workflowRevision=number
  reason.value='';undo.value=null;notify('已保存本地配置 V'+number+'，用于下一次教学模板生成。');return true
}
function loadVersion(version){const before=cloneConfig(draft.value);state.workflowDraft={...cloneConfig(version.config),removed:[]};undo.value=before;reason.value='基于 V'+version.number+' 调整';notify('历史配置已载入草稿，核对并保存后应用。')}
function begin(){if(save())router.push({path:'/showcase/decision',query:{activity:'demo'}})}
function exportWorkflow(){download('复兴岛-Agent教学配置.json',JSON.stringify({version:2,scope:'local-teaching-template',appliedRevision:state.workflowRevision||0,draft:snapshot(),applied:configuration(state.workflow,state.knowledgeTypes),history:state.workflowHistory},null,2),'application/json')}
function compare(){router.push({path:'/showcase/workflow',query:{...route.query,view:'compare'}})}
const date=value=>new Date(value).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false})
</script>
<template>
<div class="wc-editor">
  <section class="wc-intro panel"><div><span class="al-kicker">CONFIGURE · VALIDATE · IMPROVE</span><h2>模板配置与优化</h2><p>调整角色目标与协作节点，校验后保存版本，再用实际成果判断优化是否有效。</p></div><button class="btn" @click="compare">查看辅助效果对照 <Icon name="ArrowRight" :size="15"/></button></section>
  <div class="wc-scope"><Icon name="InfoFilled" :size="18"/><p><b>当前生效范围：本浏览器的教学模板。</b> 节点启停、顺序与知识范围用于教学编译；角色目标与提示词作为版本配置留存，尚未驱动后端模型执行。实际业务 Agent 及其审核权限按后台规则运行。</p></div>
  <div class="wc-toolbar"><div><b>大型活动应急预案生成</b><span>{{draft.workflow.length}} 个节点 · {{enabled}} 个启用</span><span class="tag" :class="changed?'orange':'teal'">{{changed?'草稿有变更，尚未应用':`已应用配置 V${state.workflowRevision||0}`}}</span></div><div class="button-group"><button class="btn" @click="exportWorkflow"><Icon name="Download" :size="15"/>导出配置</button><button class="btn" @click="test"><Icon name="VideoPlay" :size="16"/>校验工作流</button></div></div>
  <div class="wc-layout">
    <section class="panel wc-canvas"><div class="panel-heading"><h2>Agent 协作节点</h2><button class="text-btn" @click="reset"><Icon name="Refresh" :size="15"/>恢复默认</button></div><p class="wc-instructions">选择节点编辑；拖动或用箭头调整顺序。删除后可在下方恢复。</p>
      <div class="wc-nodes"><article v-for="(n,i) in draft.workflow" :key="n.id" class="wc-node" :class="{selected:selected===n.id,disabled:!n.enabled}" draggable="true" @dragstart="dragged=i" @dragend="dragged=null" @dragover.prevent @drop.prevent="drop(i)">
        <button class="wc-select" :aria-label="`配置${n.title}`" :aria-pressed="selected===n.id" @click="selected=n.id"><small>{{String(i+1).padStart(2,'0')}}</small><Icon :name="n.icon" :size="22"/><span><b>{{n.title}}</b><small>{{n.tools.join(' · ')}}</small></span><em>{{n.id==='human'?'必需保留':n.enabled?'已启用':'已停用'}}</em></button>
        <div class="wc-node-actions"><button :disabled="i===0" @click="move(i,-1)" :aria-label="`上移${n.title}`"><Icon name="ArrowUp" :size="13"/></button><button :disabled="i===draft.workflow.length-1" @click="move(i,1)" :aria-label="`下移${n.title}`"><Icon name="ArrowDown" :size="13"/></button><button :disabled="n.id==='human'" :aria-label="`删除${n.title}`" :title="n.id==='human'?'人工审核不能删除':'从草稿删除节点'" @click="remove(n.id)"><Icon name="Delete" :size="14"/></button></div>
      </article></div>
      <p v-if="!draft.workflow.length" class="wc-instructions">草稿暂无节点，请恢复默认配置。</p>
      <div v-if="undo" class="wc-undo"><span>已调整草稿，尚可撤销最近一次删除、恢复默认或版本载入。</span><button class="btn" @click="undoChange">撤销操作</button></div>
      <div v-if="restorable.length" class="wc-restore"><h3>恢复已移除的节点</h3><button v-for="item in restorable" :key="item.node.id" class="btn" @click="restore(item)"><Icon name="RefreshLeft" :size="14"/>恢复 {{item.node.title}}</button></div>
      <div v-if="testResult" class="wc-test" :class="{failed:!testResult.ok}" role="status"><Icon :name="testResult.ok?'CircleCheck':'Warning'" :size="18"/><p>{{testResult.text}}</p><button v-if="testResult.ok" class="btn" @click="begin">保存并开始教学实验</button></div>
    </section>
    <aside class="panel wc-config"><div class="panel-heading"><h2>节点配置</h2><span v-if="node" class="tag teal">{{node.id==='human'?'人工交接':'角色与工具'}}</span></div>
      <div v-if="node" class="wc-fields"><label>角色名称<input class="input" v-model="node.title" aria-label="角色名称" maxlength="80"/></label><div class="wc-toggle"><div><b>启用节点</b><small>{{node.id==='human'?'人工审核不能关闭':'停用后仍保留配置，可随时启用'}}</small></div><button role="switch" :aria-checked="node.enabled" :disabled="node.id==='human'" @click="node.enabled=!node.enabled" :class="['switch',{on:node.enabled}]" aria-label="启用当前节点"><span></span></button></div>
        <label for="role-prompt">角色目标与提示词</label><textarea id="role-prompt" v-model="node.prompt" rows="4" maxlength="6000"/><p class="wc-hint">内容随配置版本保存；当前教学编译不会执行自定义提示词。</p>
        <label>已接入的工具</label><div class="object-tags"><span v-for="tool in node.tools" :key="tool">{{tool}}</span></div>
        <button class="btn wc-delete" :disabled="node.id==='human'" @click="remove(node.id)"><Icon name="Delete" :size="15"/>删除当前节点</button><p v-if="node.id==='human'" class="wc-hint">人工审核属于必要交接，保留启用且不可删除。</p>
      </div><p v-else class="wc-instructions">从左侧选择节点，或恢复默认配置。</p>
      <div class="wc-fields wc-shared"><h3>共享知识范围</h3><label v-for="t in libraryTypes" :key="t.id" class="wc-knowledge"><input type="checkbox" :value="t.id" v-model="draft.knowledgeTypes"/><Icon :name="t.icon" :size="16"/><span>{{t.label}}</span></label><label>本次调整说明<input class="input" v-model="reason" maxlength="300" placeholder="例如：对照后补充事实核查要求"/></label><button class="btn primary full" @click="save"><Icon name="Check" :size="16"/>保存配置版本</button><p class="wc-hint">编辑自动保留为本地草稿；校验通过并保存后应用。已生成方案保留原配置快照。</p></div>
    </aside>
  </div>
  <section class="panel wc-history"><div class="panel-heading"><h2>配置版本与回退</h2><span class="tag teal">本浏览器 · 最近20份</span></div><p v-if="!state.workflowHistory.length" class="wc-instructions">尚无配置版本。首次保存会同时保留修改前的配置，便于回退。</p><details v-for="version in state.workflowHistory" :key="version.id"><summary>V{{version.number}} · {{version.reason}} <small>{{date(version.createdAt)}}</small></summary><p>{{version.config.workflow.length}} 个节点 · {{version.config.workflow.filter(n=>n.enabled).length}} 个启用 · {{version.config.knowledgeTypes.length}} 类知识</p><ul><li v-for="n in version.config.workflow" :key="n.id">{{n.title}} · {{n.enabled?'启用':'停用'}}<p>{{n.prompt}}</p></li></ul><button class="btn" @click="loadVersion(version)">载入 V{{version.number}} 为草稿</button></details></section>
</div>
</template>
<style scoped src="./workflow-config.css"></style>
