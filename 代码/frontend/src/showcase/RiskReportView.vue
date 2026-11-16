<script setup>
import TeachingLearningPanel from "../workbench/TeachingLearningPanel.vue"
import RiskValidationPanel from './RiskValidationPanel.vue'
import ActivityQuality from '../workbench/ActivityQuality.vue'
import {computed,ref,onMounted,watch} from 'vue'
import {useRoute,useRouter} from 'vue-router'
import http from '../api/client.js'
import {auth} from '../workbench/auth.js'
import Icon from './Icon.vue'
import {uuid} from '../uuid.js'
import DecisionDocument from './DecisionDocument.vue'
import {state,notify,download} from './store.js'
import {newRiskDraft,buildRiskReport,riskGaps} from './riskReport.js'
import {riskSourceRequest,fetchRiskActivities,fetchRiskContext,generateRiskWithAgent,fetchPreparationVersions,persistPreparationVersion} from './riskAgent.js'
import {buildPreparationPlan,savePreparation,approvePreparation,preparationIsApproved} from './preparation.js'
import './riskReport.css'

if(!state.preActivity) state.preActivity={draft:newRiskDraft(),body:'',source:'',versions:[],selectedId:null}
const workspace=state.preActivity
const draft=workspace.draft
const route=useRoute(),router=useRouter(),emit=defineEmits(['busy-change'])
state.preparationDrafts??={}
const serverSaving=ref(false),serverError=ref(''),serverHead=ref(null)
const realActivity=computed(()=>Boolean(workspace.contextKey&&workspace.contextKey!=='demo'&&workspace.contextKey!=='legacy'))
workspace.planBody??='';workspace.approval??=null
const output=ref('plan'),reviewName=ref(''),reviewComment=ref(''),reviewChecked=ref(false)
const currentBody=computed({get:()=>output.value==='plan'?workspace.planBody:workspace.body,set:value=>{if(output.value==='plan')workspace.planBody=value;else workspace.body=value}})
const approved=computed(()=>preparationIsApproved(workspace))
const tab=ref(workspace.body?'report':'sources')
const tabs=[['sources','01','资料与经验'],['activity','02','核实活动与现场'],['personnel','03','岗位协同安排'],['risks','04','风险研判与措施'],['report','05','审核与成果']]
const stepGuides={
 sources:{mechanism:'感知现实 × 经验复用',title:'先把已有事实与可用经验放到同一次筹备中。',text:'读取活动、场地、岗位资料和已审核经验；补充现场调查与编制要求。小智据此生成候选内容，缺失资料保持待核实。'},
 activity:{mechanism:'感知现实 × 人工核实',title:'核对初稿中的活动事实，而不是直接接受模型推测。',text:'核实时间、地点、规模和现场条件。资料发生变化后更新方案，不把旧版本结论自动视为仍然有效。'},
 personnel:{mechanism:'协同合作 × 职责落实',title:'把准备措施对应到岗位与责任。',text:'核对人数、职责和联系人；此处为预案中的岗位安排，实际任务仍由有权调度人员在工作台分派。'},
 risks:{mechanism:'感知现实 × 协同研判',title:'每项风险都要对应依据、措施与承担岗位。',text:'结合当前资料和适用经验，改写 Agent 建议。未核实的条件继续补证，不用建议替代现场确认。'},
 report:{mechanism:'协同审核 × 后续反馈',title:'预案与风险报告同源编制，独立审核后衔接岗位行动。',text:'保存版本并提交审核；实际执行结果和证据回到任务。任务验收后再由 Agent 提炼候选经验，批准预案本身不等于形成有效经验。'}
}
const activities=ref([]),activityId=ref(String(route.query.activity||workspace.contextKey||'demo')),instructions=ref(workspace.instructions||'')
const context=ref(null),contextLoading=ref(false),busy=ref(false),agentError=ref(''),listError=ref('')
watch(()=>busy.value||serverSaving.value||contextLoading.value,value=>emit('busy-change',value))
watch(()=>[workspace.body,workspace.planBody,JSON.stringify(draft)],()=>{reviewChecked.value=false;if(workspace.approval&&!preparationIsApproved(workspace))workspace.approval=null})
watch(()=>route.query.activity,value=>{if(value&&value!==activityId.value&&!busy.value){activityId.value=String(value);tab.value='sources';refreshContext()}})
let contextSequence=0
async function refreshContext(){
  const sequence=++contextSequence;context.value=null;contextLoading.value=true;agentError.value=''
  const target=activityId.value
  state.preparationDrafts[workspace.contextKey||'demo']=JSON.parse(JSON.stringify(workspace))
  try{
    const [result,versions]=await Promise.all([fetchRiskContext(riskSourceRequest(target)),target==='demo'?Promise.resolve(null):fetchPreparationVersions(target)])
    if(sequence===contextSequence){
      const cached=state.preparationDrafts[target]
      const restored=cached|| (versions?.[0]?{draft:versions[0].workingDraft,...versions[0],selectedId:versions[0].id}:null)
      if(workspace.contextKey!==target){
        Object.assign(draft,newRiskDraft(),restored?.draft||{})
        Object.assign(workspace,{body:'',planBody:'',source:'',versions:[],selectedId:null,approval:null,generation:null,instructions:'',serverHead:null},restored||{},{draft,contextKey:target})
        instructions.value=workspace.instructions||'';tab.value=workspace.body?'report':'sources'
      }
      if(versions)workspace.versions=versions
      serverHead.value=cached?.serverHead||cached?.versions?.[0]?.id||versions?.[0]?.id||null
      workspace.serverHead=serverHead.value
      serverError.value=versions?.[0]?.id&&serverHead.value!==versions[0].id?'服务器已有更新版本。当前编辑已保留；请在版本列表载入最新版本后核对合并。':''
      context.value=result
      router.replace({path:route.path,query:{...route.query,activity:target}})
    }
  }
  catch(error){if(sequence===contextSequence)agentError.value=error.response?.data?.message||error.message||'资料读取失败，请重试。'}
  finally{if(sequence===contextSequence)contextLoading.value=false}
}
async function loadActivities(){
  listError.value=''
  try{activities.value=await fetchRiskActivities()}catch{listError.value='活动列表暂时无法读取，请检查后端连接后重试。'}
  await refreshContext()
}
onMounted(loadActivities)
async function archiveCurrent(){
  if(workspace.body.trim()&&workspace.planBody?.trim()&&unsaved.value)await save(true)
}
async function generateAI(){
  if(busy.value||!context.value||contextLoading.value)return
  busy.value=true;agentError.value='';workspace.instructions=instructions.value
  const request={...riskSourceRequest(activityId.value),instructions:instructions.value,
    current_draft:workspace.contextKey===activityId.value?JSON.parse(JSON.stringify(draft)):null}
  try{
    const result=await generateRiskWithAgent(request)
    const compiled=buildRiskReport(result.draft,{generation:result.generation})
    const plan=buildPreparationPlan(result.draft,{generation:result.generation})
    await archiveCurrent()
    Object.assign(draft,result.draft)
    workspace.body=compiled.body;workspace.planBody=plan;workspace.approval=null;workspace.source=JSON.stringify(draft);workspace.selectedId=null
    workspace.generation=result.generation;workspace.contextKey=activityId.value;tab.value='report'
    notify('Agent 已整理事前方案，并生成活动预案与风险报告两份成果。')
  }catch(error){agentError.value=error.response?.data?.message||error.message||'生成失败，请重试。';notify('生成失败，原有内容已保留。','error')}
  finally{busy.value=false}
}
const gaps=computed(()=>riskGaps(draft))
const stale=computed(()=>Boolean(workspace.body)&&workspace.source!==JSON.stringify(draft))
const selected=computed(()=>workspace.versions.find(v=>v.id===workspace.selectedId))
const unsaved=computed(()=>Boolean(workspace.body)&&(workspace.body!==selected.value?.body||workspace.planBody!==(selected.value?.planBody||'')||JSON.stringify(draft)!==JSON.stringify(selected.value?.workingDraft||JSON.parse(selected.value?.source||'null'))))
const askRegenerate=ref(false)
async function generate(force=false){
  if(unsaved.value&&!force){askRegenerate.value=true;tab.value='report';return}
  try{const result=buildRiskReport(draft,{generation:workspace.generation});const plan=buildPreparationPlan(draft,{generation:workspace.generation});await archiveCurrent();workspace.body=result.body;workspace.planBody=plan;workspace.approval=null;workspace.source=JSON.stringify(draft);workspace.selectedId=null;askRegenerate.value=false;tab.value='report';notify('已同步更新活动预案与风险报告，请核对并审核。')}catch(e){notify(e.message,'error')}
}
async function save(throwOnError=false){
  try{
    const version=realActivity.value?await saveRemote(false):savePreparation(workspace)
    notify('已保存方案 V'+version.number+(realActivity.value?' 到服务器。':'（教学本地记录）。'))
    return version
  }catch(error){notify(error.response?.data?.message||error.message,'error');if(throwOnError===true)throw error}
}
async function saveRemote(confirmed){
  if(serverSaving.value)throw new Error('正在保存，请稍候。')
  serverSaving.value=true;serverError.value=''
  try{
    const version=await persistPreparationVersion(workspace.contextKey,{base_version_id:serverHead.value,
      draft:JSON.parse(JSON.stringify(draft)),source:workspace.source,body:workspace.body,planBody:workspace.planBody,
      generation:workspace.generation||null,confirmed,reviewer:reviewName.value,comment:reviewComment.value})
    workspace.versions.unshift(version);workspace.selectedId=version.id;workspace.approval=version.approval
    serverHead.value=version.id;workspace.serverHead=version.id
    return version
  }catch(error){serverError.value=error.response?.data?.message||error.message;throw error}
  finally{serverSaving.value=false}
}
async function approve(){try{
  if(realActivity.value){
    if(!reviewChecked.value)throw new Error('请先核对两份成果与结构化措施一致')
    const version=unsaved.value?await save(true):selected.value
    if(!version)throw new Error('请先保存当前方案版本')
    await http.post(`/api/workbench/preparations/${version.id}/submit`)
    notify('已提交审核台，请由另一位审核人员核对批准。');return
  }
  if(!reviewChecked.value)throw new Error('请先核对两份成果与结构化措施一致。')
  const version=realActivity.value?await saveRemote(true):approvePreparation(workspace,reviewName.value,reviewComment.value,reviewChecked.value)
  notify('方案 V'+version.number+' 已确认，两份成果绑定同一记录。')
}catch(error){notify(error.response?.data?.message||error.message,'error')}}
const pendingVersion=ref(null)
function load(version,force=false){
  if(unsaved.value&&!force){pendingVersion.value=version;return}
  workspace.body=version.body;workspace.source=version.source;workspace.selectedId=version.id;pendingVersion.value=null
  Object.assign(draft,version.workingDraft||JSON.parse(version.source));workspace.planBody=version.planBody||'';workspace.approval=version.approval||null
  workspace.contextKey=version.contextKey||null
  workspace.generation=version.generation||null
  workspace.serverHead=workspace.versions[0]?.id||null
  activityId.value=workspace.contextKey||'demo';refreshContext();notify('已载入该版本的方案资料、成果及审核记录。')
}
function exportReport(){const number=selected.value?.number;download(`${draft.name||'活动'}-${output.value==='plan'?'活动应急预案':'风险评估报告'}${number?'-V'+number:'-草稿'}.md`,`${currentBody.value}\n\n---\n方案版本：${number&&!unsaved.value?'V'+number:'工作草稿'}；审核记录：${approved.value?workspace.approval.name+(realActivity.value?'已确认（服务器记录）':'已确认（本地记录）'):'待审核'}。`)}
function printReport(){window.print()}
function addRisk(){draft.risks.push({id:uuid(),name:'新增风险',area:'',cause:'',prevention:'',response:'',owner:'',level:'待评估',residual:'待复核',deadline:'活动开始前',evidence:''})}
const activityFields=[['name','活动名称 *','text'],['recipient','报送单位 *','text'],['organizer','主办／承办单位','text'],['location','活动地点','text'],['start','开始时间','datetime-local'],['end','结束时间','datetime-local'],['audience','预计观众人数','number'],['commander','现场负责人','text'],['contact','负责人联系方式','text'],['compiler','编制人','text'],['reviewer','拟审核人','text']]
</script>

<template>
<TeachingLearningPanel v-if="auth.user.role==='student'&&auth.user.activities.find(a=>a.id===route.query.activity)?.class_id" :key="String(route.query.activity)" :class-id="auth.user.activities.find(a=>a.id===route.query.activity)?.class_id"/>
<div v-if="auth.user?.activities.find(a=>a.id===activityId)?.mode==='teaching'" class="note-strip">教学模拟预案 · 不代表真实业务批准 <router-link :to="{path:'/teaching',query:{class:auth.user.activities.find(a=>a.id===activityId)?.class_id}}">返回教学课堂</router-link></div>
<router-link class="btn" :to="{path:'/showcase/library',query:{activity:workspace.contextKey}}">查看活动资料与知识库 →</router-link>
<RiskValidationPanel v-if="realActivity" :activity-id="workspace.contextKey" :refresh-key="workspace.generation?.generated_at"/>
<ActivityQuality v-if="realActivity" :activity-id="workspace.contextKey"/>
<div class="preparation-heading risk-no-print"><div><h2>事前方案编制</h2><p>Agent 整理资料与风险措施，人工确认后输出活动预案和风险报告</p><p class="muted">实际活动草稿仅在当前页面暂存，请保存版本后再刷新或退出；已保存的服务器版本保留。</p></div><button class="btn primary" :disabled="busy||serverSaving||!context||contextLoading" @click="generateAI"><Icon name="MagicStick" :size="17"/>{{busy?'Agent 正在整理…':workspace.body?'Agent 重新编制':'Agent 编制初稿'}}</button></div>
<div class="risk-workspace">
  <div class="risk-intro"><span class="tag teal">活动前 · 风险评估</span><span>资料与历史经验 → 核实现实 → 人机编制 → 独立审核</span><small>{{realActivity?'工作草稿缓存在本浏览器 · 保存版本与确认记录存入服务器':'教学示例保存在本浏览器'}} · 未报送</small></div>
  <div v-if="busy" class="note-strip risk-no-print" role="status">已关联 {{context?.sources.length}} 份资料，正在调用大模型整理岗位、识别风险并编制措施。通常需要几十秒，请稍候。</div>
  <div v-if="agentError" class="note-strip warning risk-no-print" role="alert">{{agentError}} 原有草稿保留，可重试。<button class="btn small" :disabled="busy" @click="refreshContext">重新读取资料</button></div>
  <div v-if="serverError" class="note-strip warning" role="alert">{{serverError}} 当前编辑内容已保留。<button class="btn small" @click="refreshContext">刷新服务器版本</button></div>
  <fieldset class="risk-edit-scope" :disabled="busy||serverSaving||contextLoading">
  <nav class="risk-tabs" aria-label="报告编制步骤"><button v-for="[id,num,label] in tabs" :key="id" :class="{active:tab===id}" :aria-current="tab===id?'step':undefined" @click="tab=id"><span>{{num}}</span>{{label}}</button></nav>
  <div class="preparation-step-guide"><span>{{stepGuides[tab].mechanism}}</span><h3>{{stepGuides[tab].title}}</h3><p>{{stepGuides[tab].text}}</p></div>
  <section v-show="tab==='sources'" class="panel risk-form risk-source-panel">
    <div class="panel-heading"><h2>从已有资料开始</h2><button class="btn small" :disabled="contextLoading" @click="loadActivities">刷新活动与资料</button></div>
    <div class="risk-fields"><label class="wide">选择活动<select v-model="activityId" @change="refreshContext"><option v-if="auth.user?.admin" value="demo">复兴岛 · 江畔音乐节（当前教学示例）</option><option v-for="activity in activities" :key="activity.id" :value="activity.id">{{activity.name}} · {{activity.location}}</option></select></label>
    <p v-if="listError" class="wide risk-hint">{{listError}}</p>
    <label class="wide">补充资料或编制要求（可选）<textarea v-model="instructions" rows="3" placeholder="可粘贴活动安排、现场调查材料，或说明“重点关注散场拥堵和强降雨”。无需逐项填表。"/></label></div>
    <div v-if="contextLoading" class="risk-hint" role="status">正在读取活动、场地、岗位和知识资料…</div>
    <div v-else-if="context" class="risk-source-summary"><h3>{{context.facts.name}}</h3><p>{{context.notice}}</p><p>{{context.facts.location||'地点待补充'}} · 已关联 {{context.sources.length}} 份资料</p>
      <div class="risk-source-list"><details v-for="source in context.sources" :key="source.id"><summary>{{source.title}} <small>{{source.id}}</small></summary><p>{{source.content}}</p></details></div>
    </div>
    <div class="form-actions padded"><span class="muted">Agent 先出初稿，缺失事实留待核实；重新生成前自动保存当前正文。</span><button class="btn primary" :disabled="!context||contextLoading" @click="generateAI">Agent 生成初稿</button></div>
  </section>
  <section v-show="tab==='activity'" class="panel risk-form">
    <div class="panel-heading"><h2>核对活动信息</h2><span class="muted">从关联资料带入，按需补充或改写</span></div>
    <div class="risk-fields"><label v-for="[key,label,type] in activityFields" :key="key">{{label}}<input v-model="draft[key]" class="input" :type="type" :min="type==='number'?0:undefined" :step="type==='number'?1:undefined" :placeholder="type==='text'?'请填写'+label.replace(' *',''):undefined"/></label>
    <label class="wide">活动内容与组织方式<textarea v-model="draft.description" rows="3" placeholder="活动类型、流程、场地分区、入退场安排及主要参与人群"/></label>
    <label class="wide">物资与场地保障<textarea v-model="draft.resources" rows="3" placeholder="医疗及消防保障点、应急照明、广播通信、疏散通道、物资数量和位置"/></label>
    <label class="wide">响应与信息报送安排<textarea v-model="draft.response" rows="3" placeholder="启动条件、现场指挥关系、信息报送联系人与渠道、暂停及恢复活动的决定程序"/></label>
    <label class="wide">附件清单及核验材料<textarea v-model="draft.attachments" rows="2" placeholder="场地平面图、人员通讯录、设施检查记录、保障协议等材料名称与来源"/></label></div>
    <div class="form-actions padded"><span class="muted">修改后可直接更新报告，无需重新调用 Agent</span><button class="btn" @click="generate()">按当前修订更新报告</button><button class="btn" @click="tab='personnel'">核对人员保障</button></div>
  </section>
  <section v-show="tab==='personnel'" class="panel risk-form"><div class="panel-heading"><h2>人员组织与责任安排</h2><button class="btn small" @click="draft.personnel.push({role:'',count:null,leader:'',contact:'',duty:''})">添加岗位</button></div>
    <p class="risk-hint">已有配置取自关联活动，Agent 整理岗位职责。建议新增的岗位会明确标注；未知人数和联系人由用户核对补充。</p>
    <div v-for="(person,i) in draft.personnel" :key="i" class="risk-card"><div class="risk-card-heading"><h3>保障岗位 {{i+1}}</h3><button class="text-btn" :aria-label="'移除保障岗位 '+(i+1)" @click="draft.personnel.splice(i,1)">移除岗位</button></div><div class="risk-fields">
      <label>岗位／小组<input v-model="person.role" class="input"/></label><label>计划人数<input v-model.number="person.count" class="input" type="number" min="0" step="1"/></label><label>负责人<input v-model="person.leader" class="input"/></label><label>联系方式<input v-model="person.contact" class="input"/></label><label class="wide">职责及布点<textarea v-model="person.duty" rows="2"/></label>
    </div></div><div v-if="!draft.personnel.length" class="empty-state">尚未配置保障岗位，请添加岗位。</div><div class="form-actions padded"><span class="muted">负责人及联系方式将写入报告</span><button class="btn" @click="tab='risks'">下一步：风险与措施</button></div>
  </section>
  <section v-show="tab==='risks'" class="panel risk-form"><div class="panel-heading"><h2>风险清单 <span class="count">{{draft.risks.length}} 项</span></h2><button class="btn small" @click="addRisk">添加风险</button></div><p class="risk-hint">{{workspace.generation?'Agent 根据关联资料生成的风险及应对建议，可逐项改写。':'可先在“资料与经验”生成初稿，再核对风险和措施。'}}风险等级和措施落实情况仍需人工核实。</p>
    <div v-for="(risk,i) in draft.risks" :key="risk.id" class="risk-card"><div class="risk-card-heading"><h3>{{String(i+1).padStart(2,'0')}} · {{risk.name}}</h3><button class="text-btn" :aria-label="'移除风险 '+risk.name" @click="draft.risks.splice(i,1)">移除风险</button></div><div class="risk-fields">
      <label>风险名称<input v-model="risk.name" class="input"/></label><label>涉及区域<input v-model="risk.area" class="input"/></label>
      <label>初始风险等级<select v-model="risk.level"><option v-for="level in ['待评估','低','中','高']" :key="level">{{level}}</option></select></label><label>采取措施后的风险<select v-model="risk.residual"><option v-for="level in ['待复核','低','中','高']" :key="level">{{level}}</option></select></label>
      <label class="wide">风险情景与影响<textarea v-model="risk.cause" rows="2"/></label><label class="wide">预防与管控措施<textarea v-model="risk.prevention" rows="2"/></label><label class="wide">响应条件与处置措施<textarea v-model="risk.response" rows="2"/></label>
      <label>责任岗位／人员<input v-model="risk.owner" class="input"/></label><label>完成时限<input v-model="risk.deadline" class="input"/></label><label class="wide">核验依据及落实情况<textarea v-model="risk.evidence" rows="2" placeholder="填写检查记录、现场核验结果、评估依据和未完成整改事项"/></label>
    </div></div><div class="form-actions padded"><span class="muted">等级填写不代表风险已解除</span><button class="btn primary" @click="generate()">按当前修订更新报告</button></div>
  </section>
  <section v-show="tab==='report'" class="risk-report-workbench">
    <div v-if="workspace.generation" class="panel risk-agent-result risk-no-print"><div><span class="tag teal">Agent 初稿 · 可改写</span><span class="muted">{{workspace.generation.model}} · {{new Date(workspace.generation.generated_at).toLocaleString('zh-CN')}} · {{workspace.generation.sources.length}} 份资料</span></div><p>核对活动事实和建议措施，或展开下方“编辑报告正文”直接改写。</p><details v-if="workspace.generation.missing_information?.length"><summary>Agent 提醒补充的 {{workspace.generation.missing_information.length}} 项信息</summary><ul><li v-for="item in workspace.generation.missing_information" :key="item">{{item}}</li></ul></details></div>
    <div v-if="askRegenerate" class="note-strip warning risk-no-print">重新生成会替换尚未保存的正文。<button class="btn small" @click="save();askRegenerate=false">先保存</button><button class="btn small" @click="generate(true)">替换正文</button><button class="btn small" @click="askRegenerate=false">取消</button></div>
    <div v-if="pendingVersion" class="note-strip warning risk-no-print">载入历史版本会替换尚未保存的正文。<button class="btn small" @click="load(pendingVersion,true)">载入版本</button><button class="btn small" @click="pendingVersion=null">取消</button></div>
    <div v-if="stale" class="note-strip warning risk-no-print">方案资料已变化，请同步更新两份成果后审核或导出。<button class="btn small" @click="generate()">同步成果</button></div>
    <div v-if="workspace.body&&!workspace.planBody" class="note-strip risk-no-print">原风险报告已保留，点击“补齐活动预案”生成配套成果。<button class="btn small" @click="workspace.planBody=buildPreparationPlan(draft,{generation:workspace.generation})">补齐活动预案</button></div>
    <div v-if="workspace.body" class="risk-output-tabs risk-no-print"><button class="btn" :class="{primary:output==='plan'}" @click="output='plan'">活动应急预案</button><button class="btn" :class="{primary:output==='report'}" @click="output='report'">风险评估报告 · 报送成果</button><span class="tag" :class="approved?'teal':'orange'">{{approved?'当前方案已确认':'当前方案待审核'}}</span></div>
    <div class="risk-report-tools risk-no-print"><label>已保存版本<select :value="workspace.selectedId||''" @change="load(workspace.versions.find(v=>v.id===$event.target.value))"><option value="" disabled>当前工作草稿</option><option v-for="v in workspace.versions" :key="v.id" :value="v.id">V{{v.number}} · {{v.title}} · {{new Date(v.date).toLocaleString('zh-CN')}}</option></select></label><span class="tag orange">{{unsaved?'正文有未保存修改':'草稿 · 待人工审核'}}</span></div>
    <div v-if="!workspace.body" class="panel empty-state"><Icon name="MagicStick" :size="40"/><h3>让 Agent 先整理一份初稿</h3><p>选择活动即可使用已有资料生成，无需从头填写所有字段。</p><button class="btn primary" @click="tab='sources'">选择资料并生成</button></div>
    <template v-else><div class="risk-report-actions risk-no-print"><span class="muted">{{gaps.length}} 项信息待完善 · 两份成果共用方案版本</span><div class="button-group"><button class="btn" :disabled="!unsaved||!workspace.body.trim()" @click="save">保存新版本</button><button class="btn" :disabled="stale||!currentBody.trim()" @click="exportReport">导出当前文档</button><button class="btn primary" :disabled="stale||!currentBody.trim()" @click="printReport">打印 / PDF</button></div></div>
    <details class="panel risk-editor risk-no-print"><summary>修订当前文档</summary><span class="muted">正文变化后需重新核对两份成果和结构化措施，并确认新版本。</span><DecisionDocument v-model="currentBody" editing :label="output==='plan'?'活动预案正文':'风险报告正文'"/></details>
    <article class="panel risk-document print-report"><div class="risk-document-meta">{{output==='plan'?'活动应急预案':'风险评估报告'}} · {{selected&&!unsaved?'方案 V'+selected.number:'工作草稿'}} · {{approved?(realActivity?'已确认（服务器记录）':'已确认（本地记录）'):'待审核'}}</div><DecisionDocument :model-value="currentBody"/></article>
    <section class="panel risk-agent-result risk-no-print"><h3>方案审核</h3><p>审核对象包含活动资料、人员与风险措施，以及两份成果正文。{{realActivity?'方案提交审核台，由已授权的另一位审核人员批准并绑定登录身份。':'此处为教学本地确认记录。'}}</p><div v-if="approved" class="note-strip">{{workspace.approval.name}} · {{new Date(workspace.approval.date).toLocaleString('zh-CN')}} · {{workspace.approval.comment||'已核对当前方案'}}</div><template v-else><div v-if="!realActivity" class="risk-fields"><label>审核人<input class="input" v-model="reviewName"/></label><label>审核意见<input class="input" v-model="reviewComment"/></label></div><label class="check-label"><input type="checkbox" v-model="reviewChecked"/>已核对活动预案、风险报告与结构化人员及措施一致，待核实项已明确记录</label><button class="btn primary" :disabled="stale" @click="approve">{{realActivity?'提交当前版本审核':'确认当前方案版本'}}</button></template></section>
    </template>
  </section>
  </fieldset>
</div>
</template>

<style scoped>
.preparation-step-guide{padding:18px 22px;margin:0 0 20px;border-left:3px solid #3a9184;background:#eef6f3;border-radius:0 10px 10px 0}.preparation-step-guide span{font-size:12px;color:#347f71}.preparation-step-guide h3{font-size:17px;margin:8px 0}.preparation-step-guide p{font-size:13px;line-height:1.8;color:#59716b;margin:0}
</style>
