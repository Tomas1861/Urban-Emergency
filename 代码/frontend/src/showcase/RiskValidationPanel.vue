<script setup>
import {ref,computed,watch,nextTick} from 'vue'
import http from '../api/client.js'
import {auth} from '../workbench/auth.js'
const props=defineProps({activityId:String,refreshKey:String,hideEntry:Boolean})
const emit=defineEmits(['updated'])
const opened=ref(false),data=ref(null),error=ref(''),busy=ref(false),section=ref('contract'),selected=ref(null)
const form=ref({batch:'试验01',case_id:'C01',arm:'manual',minutes:null,timing_note:'',output:'',run_id:null})
const rating=ref({covered:[],checked_claims:1,supported_claims:0,critical_errors:0,actionable:3,evidence:''})
const path=computed(()=>`/api/activities/${encodeURIComponent(props.activityId)}/risk-validation`)
const duties=computed(()=>auth.user?.activities?.find(a=>a.id===props.activityId)?.duties||[])
const canSubmit=computed(()=>auth.user?.admin||duties.value.includes('coordinator'))
const canReview=computed(()=>auth.user?.admin||duties.value.includes('reviewer'))
const currentCase=computed(()=>data.value?.cases.find(c=>c.id===form.value.case_id))
const matchingRuns=computed(()=>data.value?.runs.filter(r=>r.case_id===form.value.case_id&&r.status==='success')||[])
let sequence=0
async function load(){const n=++sequence;error.value='';try{const result=await http.get(path.value);if(n===sequence)data.value=result}catch(e){if(n===sequence)error.value=e.response?.data?.message||e.message}}
watch(opened,v=>{if(v)load()})
watch(()=>[props.activityId,props.refreshKey],()=>{sequence++;data.value=null;selected.value=null;if(opened.value)load()})
watch(()=>[form.value.case_id,form.value.arm],()=>{form.value.run_id=null;form.value.output=''})
async function act(fn){busy.value=true;error.value='';try{await fn();await load()}catch(e){error.value=e.response?.data?.message||e.message}finally{busy.value=false}}
function generate(){act(async()=>{const result=await http.post(`${path.value}/cases/${form.value.case_id}/generate`,{},{timeout:200000});form.value.arm='agent';await nextTick();form.value.run_id=result.run_id})}
function submit(){act(async()=>{await http.post(path.value+'/submissions',form.value);form.value.output='';section.value='ratings'})}
function evaluate(row){selected.value=row;rating.value={covered:[],checked_claims:1,supported_claims:0,critical_errors:0,actionable:3,evidence:''}}
function saveRating(){act(async()=>{await http.post(`${path.value}/submissions/${selected.value.id}/review`,rating.value);selected.value=null})}
function download(){const blob=new Blob([JSON.stringify(data.value,null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='风险Agent验证记录.json';a.click();URL.revokeObjectURL(url)}
const labels={manual:'人工独立',chat:'普通大模型',agent:'复兴小智'}
function open(target='contract',context={}){
  section.value=['contract','runs','cases','ratings'].includes(target)?target:'contract'
  if(context.case_id)form.value.case_id=context.case_id
  if(context.batch)form.value.batch=context.batch
  opened.value=true
}
defineExpose({open})
</script>
<template>
<div v-if="!hideEntry" class="risk-validation-entry risk-no-print"><button class="btn" @click="open()">风险 Agent · 验证与评价</button><small>查看依据、执行记录与人工对照结果</small></div>
<el-drawer class="risk-validation-drawer" v-model="opened" title="风险 Agent · 可验证闭环" size="min(100%, 960px)" append-to-body @closed="emit('updated')">
<div class="validation-panel">
<p v-if="error" role="alert">{{error}}</p>
<div class="validation-actions"><button :disabled="busy" @click="load">刷新</button><button :disabled="!data" @click="download">导出证据包</button></div>
<nav><button v-for="[id,label] in [['contract','任务约定'],['runs','执行记录'],['cases','对照实验'],['ratings','人工评价']]" :key="id" @click="section=id" :class="{active:section===id}">{{label}}</button></nav>
<template v-if="data">
<p class="validation-note">{{data.note}}</p>
<section v-if="section==='contract'"><h3>{{data.contract.mission}}</h3><small>{{data.contract.version}} · {{data.contract.prompt_version}}</small><div v-for="[key,title] in [['inputs','输入'],['outputs','输出'],['boundaries','权限与交接边界'],['completion','完成条件']]" :key="key"><h4>{{title}}</h4><ul><li v-for="item in data.contract[key]" :key="item">{{item}}</li></ul></div><p>{{data.contract.limitations}}</p></section>
<section v-if="section==='runs'"><p>最近100次调用尝试；重试共用任务编号。历史日志不补造快照。业务保存版本与生成初稿可能存在人工修改。</p><p v-if="!data.runs.length">暂无记录。实际编制或运行测试案例后显示。</p><details v-for="r in data.runs" :key="r.id"><summary>{{r.case_id?'合成测试 '+r.case_id:'活动编制'}} · {{r.status}} · {{r.model}} · {{r.duration_ms??'未知'}} ms</summary><p>{{r.id}} · {{r.created_at}} · {{r.prompt_version}}</p><p>任务编号 {{r.invocation_id||'历史未记录'}} · 尝试 {{(r.attempt??0)+1}}</p><p v-if="r.legacy">历史记录缺少结构化资料快照，不能追认完整证据链。</p><p>{{r.collection?.method}}</p><p v-for="c in r.checks" :key="c.name">{{c.passed?'通过':'未通过'}}：{{c.name}} — {{c.detail}}</p><p v-if="r.error">{{r.error}}</p><details><summary>本次资料快照与指纹</summary><p>{{r.context_digest}}</p><pre>{{JSON.stringify(r.context,null,2)}}</pre></details><details><summary>原始结构化初稿</summary><pre>{{JSON.stringify(r.output,null,2)}}</pre></details><p v-for="v in r.saved_versions" :key="v.id">V{{v.number}} · {{v.relation}}</p></details></section>
<section v-if="section==='cases'"><p>12个合成案例，开发集与留出集各6个。首次正式留出评价前冻结模型、提示词和评分规则；已用于调参的留出案例应替换。此处不写业务方案或审批。</p><label>案例<select v-model="form.case_id"><option v-for="c in data.cases" :key="c.id" :value="c.id">{{c.id}} {{c.title}} · {{c.split==='holdout'?'留出':'开发'}}</option></select></label><article v-if="currentCase"><p>{{currentCase.input}}</p><h4>预期核对点（待业务专家校准）</h4><ul><li v-for="c in currentCase.criteria" :key="c">{{c}}</li></ul></article><template v-if="canSubmit"><p>三组使用同一材料。人工组不使用AI，普通模型组保留实际模型名称与提示词到实验说明。总用时包含阅读、生成、修改和交付，不以接口耗时代替。</p><button :disabled="busy" @click="generate">{{busy?'处理中…':'用小智运行此案例（调用已配置模型）'}}</button><label>实验批次<input v-model="form.batch" maxlength="80"/></label><label>成果组别<select v-model="form.arm"><option v-for="(v,k) in labels" :key="k" :value="k">{{v}}</option></select></label><label v-if="form.arm==='agent'">成功测试调用<select v-model="form.run_id"><option :value="null">请选择</option><option v-for="r in matchingRuns" :key="r.id" :value="r.id">{{r.id}} · {{r.model}}</option></select></label><label v-else>实际成果<textarea v-model="form.output" rows="6"/></label><label>实际总用时（分钟）<input type="number" min="0.01" step="0.1" v-model.number="form.minutes"/></label><label>实验说明与计时依据<textarea v-model="form.timing_note" placeholder="参与者、起止时间、组别顺序；普通模型请记录模型、提示词及设置" rows="3"/></label><button :disabled="busy" @click="submit">冻结成果，交另一位审核人评价</button></template></section>
<section v-if="section==='ratings'"><p>成果冻结后不可覆盖，评价不等于批准预案。当前为独立实名评价，尚未实现盲评。</p><p>完整三组且均已评价：{{data.paired.length}} 个案例/批次。没有完整配对时不报告节省时间或总体准确率。</p><article v-for="p in data.paired" :key="p.batch+p.case_id"><b>{{p.batch}} · {{p.case_id}}</b><p v-for="(m,k) in p.minutes" :key="k">{{labels[k]}}：{{m}} 分钟（人工登记）</p></article><article v-for="s in data.submissions" :key="s.id"><b>{{s.batch}} · {{s.case_id}} · {{labels[s.arm]}}</b><p>{{s.minutes}} 分钟 · 登记人 {{s.created_by}}</p><details><summary>冻结成果与计时依据</summary><p>{{s.timing_note}}</p><pre>{{s.output}}</pre></details><p v-if="s.review">人工抽查依据支持率 {{(s.review.supported_ratio*100).toFixed(1)}}%（{{s.review.supported_claims}}/{{s.review.checked_claims}}） · 核对点覆盖 {{(s.review.coverage*100).toFixed(1)}}% · 严重错误 {{s.review.critical_errors}} · 可执行性 {{s.review.actionable}}/5</p><p v-if="s.review">{{s.review.evidence}} · 评价人 {{s.review.reviewer_id}}</p><button v-else-if="canReview&&s.created_by!==auth.user?.id" :disabled="busy" @click="evaluate(s)">独立评价此成果</button><p v-else>等待另一位有权限的审核人评价</p></article><fieldset v-if="selected" :disabled="busy"><legend>评价 {{selected.case_id}} · {{labels[selected.arm]}}</legend><label v-for="(c,i) in selected.case_snapshot.criteria" :key="c"><input type="checkbox" :value="i" v-model="rating.covered"/>{{c}}</label><label>抽查陈述数<input type="number" v-model.number="rating.checked_claims" min="1"/></label><label>有依据支持的陈述数<input type="number" v-model.number="rating.supported_claims" min="0"/></label><label>严重错误数<input type="number" v-model.number="rating.critical_errors" min="0"/></label><label>措施可执行性（1=不可用，3=需实质修改，5=可供人工审定）<select v-model.number="rating.actionable"><option v-for="n in 5" :key="n" :value="n">{{n}}</option></select></label><label>逐项依据与错误位置（须写出抽查陈述和对应材料）<textarea v-model="rating.evidence" rows="5"/></label><button @click="saveRating">提交独立评价</button><button @click="selected=null">取消</button></fieldset></section>
</template></div></el-drawer>
</template>
<style scoped>
.risk-validation-entry{display:flex;align-items:center;gap:12px;margin:12px 0;flex-wrap:wrap}.risk-validation-entry small{color:#648080}.validation-panel{color:#203e49;font-size:14px}.validation-panel nav,.validation-actions{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:16px}.validation-panel button{border:1px solid #c9dcda;border-radius:8px;padding:8px 12px;background:#f3f8f7;color:#244e53;cursor:pointer}.validation-panel button.active{background:#248e7e;border-color:#248e7e;color:white}.validation-panel button:disabled{opacity:.5;cursor:wait}.validation-panel details,.validation-panel article{padding:12px;border:1px solid #dae6e4;border-radius:10px;margin:12px 0}.validation-panel summary{cursor:pointer}.validation-note{background:#edf5f3;padding:12px;border-radius:8px}.validation-panel label{display:block;margin:12px 0}.validation-panel input:not([type=checkbox]),.validation-panel select,.validation-panel textarea{display:block;width:100%;box-sizing:border-box;padding:9px;margin-top:6px;border:1px solid #c3d5d2;border-radius:6px;color:#203e49;background:white}.validation-panel pre{white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.6 monospace}.validation-panel p{overflow-wrap:anywhere;line-height:1.65}.validation-panel fieldset{border:1px solid #b6cfca;border-radius:10px}
</style>

<style>
.el-drawer.risk-validation-drawer{background:#fff;--el-bg-color:#fff;--el-text-color-primary:#203e49;--el-text-color-regular:#45646b;color:#203e49}.risk-validation-drawer .el-drawer__header{color:#203e49;margin-bottom:12px}.risk-validation-drawer .el-drawer__body{background:#fff}
</style>
