<script setup>
import XiaozhiMark from '../components/XiaozhiMark.vue'
import {computed,onBeforeUnmount,onMounted,ref,watch} from 'vue'
import http from '../api/client.js'
const props=defineProps({activityId:String,eventId:String,refreshKey:[String,Number]})
const data=ref(null),error=ref(''),loading=ref(false),tab=ref('action'),expanded=ref(false)
const scope=ref('event')
let sequence=0,timer
const groups=[{id:'ready',label:'已为你整理'},{id:'action',label:'需要你处理'},{id:'history',label:'协助记录'}]
const rows=computed(()=>data.value?.items.filter(x=>x.bucket===tab.value)||[])
const counts=computed(()=>Object.fromEntries(groups.map(g=>[g.id,data.value?.items.filter(x=>x.bucket===g.id).length||0])))
const states={done:'已整理',pending:'待处理',submitted:'待核实审核',expired:'已过期',returned:'待补充',exception:'异常待处理',queued:'待生成',generating:'生成中',generation_failed:'生成失败',candidate:'候选待审核',published:'已人工发布',rejected:'已退回',revoked:'已撤回'}
const labels={name:'名称',type:'类型',location:'地点',start_time:'开始时间',end_time:'结束时间',description:'说明',expected_attendance:'预计人数',metadata:'场地设施资料',status:'状态'}
function value(v){return v==null?'未填写':typeof v==='object'?JSON.stringify(v):String(v)}
async function load(reset=false){
 const n=++sequence,id=props.activityId
 if(reset)data.value=null
 if(!id||id==='demo'){data.value=null;return}
 loading.value=true;error.value=''
 try{const r=await http.get(`/api/activities/${encodeURIComponent(id)}/assistance`,{silent:true,params:props.eventId&&scope.value==='event'?{event_id:props.eventId}:{}});if(n===sequence)data.value=r}
 catch(e){if(n===sequence)error.value=e.response?.data?.message||e.message}
 finally{if(n===sequence)loading.value=false}
}
watch([()=>props.activityId,()=>props.eventId],()=>{scope.value='event';load(true)},{immediate:true})
watch(scope,()=>load(true))
watch(()=>props.refreshKey,()=>load())
onMounted(()=>{timer=setInterval(()=>{if(document.visibilityState==='visible'&&!loading.value)load()},30000)})
onBeforeUnmount(()=>{++sequence;clearInterval(timer)})
</script>
<template>
<section v-if="activityId&&activityId!=='demo'" class="assistant-panel" aria-label="小智协助">
 <header><div><small>FUXING · ASSISTANCE</small><h2><XiaozhiMark :size="28"/> 小智协助 <span class="authorization-badge">按职责授权</span></h2><p>自动整理资料与依据，把审核和现场判断交给有权人员。</p></div><button :disabled="loading" @click="load()">{{loading?'检查中…':'更新记录'}}</button></header>
 <p v-if="error" class="assistant-error" role="alert">协助记录暂不可用：{{error}}。可继续使用下方业务功能。</p>
 <div v-if="eventId" class="scope-switch"><span>查看范围</span><button :class="{selected:scope==='event'}" @click="scope='event'">当前事件</button><button :class="{selected:scope==='activity'}" @click="scope='activity'">整个活动</button></div>
 <template v-if="data"><p class="scope-note">{{data.event_name?'当前事件：'+data.event_name:'当前活动的协助事项'}} · 仅“需要你处理”计入本人待办</p><nav aria-label="协助类型"><button v-for="g in groups" :key="g.id" :class="{active:tab===g.id}" @click="tab=g.id;expanded=false">{{g.label}} <b>{{counts[g.id]}}</b></button></nav>
 <p v-if="!rows.length" class="empty">当前没有此类事项。等待其他岗位处理的内容可在“协助记录”查看。</p>
 <article v-for="item in (expanded?rows:rows.slice(0,3))" :key="item.id"><div class="item-head"><h3>{{item.title}}</h3><span :class="{failed:item.state==='generation_failed'}">{{states[item.state]||item.state}}</span></div><p>{{item.summary}}</p><div class="item-scope">{{item.event_name?'所属事件：'+item.event_name:'活动级事项'}}</div><div class="item-meta">{{item.can_handle?'由你按职责处理 · ':item.bucket==='history'&&['pending','submitted','candidate','exception'].includes(item.state)?'等待':'责任 / 承担者：'}}{{item.owner}} · 依据 {{item.source}}</div>
 <details v-if="Object.keys(item.details).length"><summary>查看依据与整理结果</summary>
 <div v-for="(change,i) in item.details.changes||[]" :key="i" class="change"><b>{{labels[change.field]||change.field}}</b><p>修改前：{{value(change.before)}}</p><p>修改后：{{value(change.after)}}</p></div>
 <p v-if="item.details.result">执行人提交结果：{{item.details.result}}</p><p v-if="item.details.completion_criteria">验收条件：{{item.details.completion_criteria}}</p>
 <ul v-if="item.details.sop"><li v-for="(s,i) in item.details.sop" :key="i">{{item.details.checked_steps?.includes(i)?'已勾选':'未勾选'}} · {{s}}</li></ul>
 <p v-if="Array.isArray(item.details.evidence)">已关联 {{item.details.evidence.length}} 张照片，进入任务查看原图；摘要未识别图片内容。</p><p v-else-if="item.details.evidence">{{item.details.evidence}}</p>
 <p v-if="item.details.valid_until">有效期：{{item.details.valid_until}}</p><p v-if="item.details.source">来源：{{item.details.source}}</p><p v-if="item.details.note">{{item.details.note}}</p>
 <p v-for="(h,i) in item.details.history||[]" :key="i">{{h.at}} · {{h.by}} · {{h.note||({agent_queued:'自动提炼排队',agent_generated:'候选生成完成',agent_failed:'生成失败',agent_retry:'人工发起重试'})[h.action]||'操作已记录'}}</p>
 </details><router-link :to="item.next">{{item.can_handle?(item.mode==='review'?'进入人工审核':item.state==='generation_failed'?'查看并重试':'查看并处理'):'查看来源记录'}} →</router-link></article>
 <button v-if="rows.length>3" @click="expanded=!expanded">{{expanded?'收起记录':`展开其余 ${rows.length-3} 条`}}</button>
 <footer>{{data.boundary}}<small>{{data.coverage}} · 检查于 {{new Date(data.checked_at).toLocaleTimeString('zh-CN')}}；页面可见时每30秒更新。</small></footer>
 </template>
</section>
</template>
<style scoped>
.scope-switch{display:flex;align-items:center;gap:8px;margin:12px 0;font-size:12px}.scope-switch .selected{border-color:#347f72;color:#347f72;background:#edf7f3}.item-scope,.scope-note{font-size:11px;color:#648b82;margin-top:8px}

.assistant-panel{margin:20px 0;padding:22px;border:1px solid #d5e6e4;border-radius:14px;background:linear-gradient(115deg,#eef8f5,#f8fbff);color:#183c48}.assistant-panel header,.item-head{display:flex;justify-content:space-between;gap:16px;align-items:center}.assistant-panel header small{letter-spacing:2px;font-size:10px;color:#418b82}.assistant-panel h2{font-size:20px;margin:7px 0}.assistant-panel .authorization-badge{font-size:11px;font-weight:400;background:#d9eeea;padding:4px 8px;border-radius:12px}.assistant-panel p{font-size:13px;line-height:1.7;margin:7px 0}.assistant-panel button{cursor:pointer;border:1px solid #c0d9d5;border-radius:7px;padding:8px 12px;background:#fff;color:#234d55}.assistant-panel button:disabled{opacity:.5}.assistant-panel nav{display:flex;gap:8px;flex-wrap:wrap;margin:15px 0}.assistant-panel nav .active{background:#1c6867;color:white;border-color:#1c6867}.assistant-panel article{padding:16px;background:white;border:1px solid #e0eae9;border-radius:9px;margin:10px 0}.assistant-panel h3{font-size:14px;margin:0}.item-head span{font-size:11px;white-space:nowrap;color:#56847d}.item-head .failed{color:#ba5335}.item-meta{font-size:11px;color:#6f838e;overflow-wrap:anywhere}.assistant-panel details{margin:12px 0;font-size:12px}.assistant-panel summary{cursor:pointer}.assistant-panel a{display:inline-block;margin-top:10px;font-size:12px;color:#167376}.change{padding:10px;background:#f4f8f8;margin:8px 0;overflow-wrap:anywhere}.assistant-panel footer{font-size:11px;color:#647f86;border-top:1px solid #d8e6e4;padding-top:14px;margin-top:15px}.assistant-panel footer small{display:block;margin-top:5px}.assistant-error{color:#a34836}.empty{padding:12px 0}@media(max-width:600px){.assistant-panel{padding:14px}.assistant-panel header{align-items:flex-start}.assistant-panel .authorization-badge{display:none}.item-head{align-items:flex-start}}
</style>
