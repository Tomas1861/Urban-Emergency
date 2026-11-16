<script setup>
import {ref,watch,nextTick,onUnmounted} from 'vue'
import {useRoute} from 'vue-router'
const route=useRoute()
const assessmentPanel=ref(null)
import http from '../api/client.js'
import {auth} from './auth.js'
import {createRequestGuard} from './requestGuard.js'
const props=defineProps({lesson:Object,catalog:Object})
const emit=defineEmits(['changed','open'])
const busy=ref(false),error=ref(''),reason=ref(''),change=ref({title:'',content:''}),next=ref({title:'第二轮岗位实践',rotation:1,strategy:''}),compare=ref(null)
const student=ref(''),learning=ref([]),evaluations=ref([])
const context=()=>[auth.user?.id,props.lesson.id].join(':')
const loadGuard=createRequestGuard(context),compareGuard=createRequestGuard(context)
onUnmounted(()=>{loadGuard.dispose();compareGuard.dispose()})
const blankAssessment=()=>({initial_quality:0,final_quality:0,suggestion_quality:0,errors:'',missed:'',human_boundary:'',rationale:'',independent_minutes:null,assisted_minutes:null})
const assessment=ref(blankAssessment())
watch(student,()=>{assessment.value=blankAssessment()})
async function run(fn){busy.value=true;error.value='';try{await fn();emit('changed')}catch(e){error.value=e.response?.data?.message||e.message}finally{busy.value=false}}
const base=()=>'/api/teaching/'+props.lesson.id
function control(action){run(()=>http.post(base()+'/control',{revision:props.lesson.revision,action,summary:reason.value}))}
function inject(){run(async()=>{await http.post(base()+'/changes',{...change.value,revision:props.lesson.revision});change.value={title:'',content:''}})}
function nextRound(){run(async()=>{const result=await http.post(base()+'/next-round',{...next.value,revision:props.lesson.revision});emit('open',result.id)})}
async function load(){const current=loadGuard.begin();if(!props.lesson.teacher)return;try{const result=await Promise.all([http.get(base()+'/learning'),http.get(base()+'/ai-evaluations')]);if(current())[learning.value,evaluations.value]=result}catch(e){if(current())throw e}}
async function loadComparison(){const current=compareGuard.begin();try{const result=await http.get(base()+'/comparison');if(current())compare.value=result}catch(e){if(current())throw e}}
watch([()=>props.lesson.id,()=>auth.user?.id],()=>{loadGuard.invalidate();compareGuard.invalidate();student.value=props.lesson.roster.some(r=>r.user_id===route.query.student)?route.query.student:'';compare.value=null;learning.value=[];evaluations.value=[];reason.value='';error.value='';assessment.value=blankAssessment();load().catch(e=>{error.value=e.message})},{immediate:true,flush:'sync'})
watch(()=>[props.lesson.id,route.hash,route.query.student],async()=>{
 if(route.hash!=='#ai-assessment')return
 if(props.lesson.roster.some(r=>r.user_id===route.query.student))student.value=route.query.student
 await nextTick();assessmentPanel.value?.scrollIntoView({block:'start'})
},{immediate:true})
function save(){run(async()=>{const r=learning.value.find(x=>x.user_id===student.value);if(!r)throw Error('请先刷新并选择有学习成果的学生');await http.post(base()+'/ai-evaluations/'+student.value,{...assessment.value,independent_minutes:assessment.value.independent_minutes===''?null:assessment.value.independent_minutes,assisted_minutes:assessment.value.assisted_minutes===''?null:assessment.value.assisted_minutes,learning_revision:r.revision});await load()})}
function download(){const blob=new Blob([JSON.stringify({class_id:props.lesson.id,evaluations:evaluations.value,comparison:compare.value},null,2)],{type:'application/json'});const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='小智对照与轮次记录.json';a.click();URL.revokeObjectURL(url)}
</script>
<template>
<section class="extensions">
<p v-if="error" role="alert">{{error}}</p>
<p v-if="lesson.status==='paused'" class="notice">教师已暂停课堂，岗位操作和学习成果暂时只读；仍可查看资料。</p>
<div v-if="lesson.scenario.changes?.length"><h2>教师发布的情境变化</h2><article v-for="x in lesson.scenario.changes" :key="x.id"><b>{{x.title}}</b><p>{{x.content}}</p><small>{{x.at?new Date(x.at).toLocaleString("zh-CN"):""}} · 模拟材料，须结合来源判断</small></article></div>
<template v-if="lesson.teacher">
<details><summary>各组进度</summary><article v-for="s in catalog.sessions" :key="s.id"><button @click="emit('open',s.id)">{{s.title}}</button><p>{{s.status}} · {{s.progress?.filter(x=>x.done).length||0}} / {{s.progress?.length||0}} 项完成条件</p></article></details>
<div v-if="['published','paused'].includes(lesson.status)"><h2>课堂控制与事件变化</h2><label>控制原因<textarea v-model="reason" placeholder="暂停、继续或提前结束的原因；提前结束至少10字"/></label><button v-if="lesson.status==='published'" :disabled="busy||!reason.trim()" @click="control('pause')">暂停演练</button><button v-else :disabled="busy||!reason.trim()" @click="control('resume')">继续演练</button><button :disabled="busy||reason.trim().length<10" @click="control('stop')">提前结束实践并进入复盘</button><p>提前结束保留未完成项，不会把未完成任务记为通过；学生成绩仍需教师单独评价。</p><label>事件变化标题<input v-model="change.title"/></label><label>新的模拟信息与待判断问题<textarea v-model="change.content"/></label><button :disabled="busy||change.content.trim().length<10||change.title.trim().length<2" @click="inject">发布情境变化</button></div>
<details id="ai-assessment" ref="assessmentPanel" :open="route.hash==='#ai-assessment'"><summary>小智实际帮助 · 教师对照评价</summary><p v-if="!['debrief','completed'].includes(lesson.status)" class="notice">可先核对学习成果；进入课堂复盘阶段后再保存教师评价。</p><p>独立评价初稿、修订稿和建议质量：0 无有效依据，1 明显缺失，2 部分可用，3 基本完整，4 依据充分且边界清楚。不是自动成绩，也不能据此直接宣称模型准确率或节省时间。</p><button :disabled="busy" @click="run(load)">刷新对照成果</button><label>对照学生<select aria-label="对照学生" v-model="student"><option value="">请选择</option><option v-for="x in lesson.roster" :key="x.user_id" :value="x.user_id">{{x.student_name}}</option></select></label><article v-for="r in learning.filter(x=>x.user_id===student)" :key="r.id"><h3>独立初稿</h3><pre>{{r.initial}}</pre><h3>小智建议</h3><pre>{{r.advice?.content?JSON.stringify(r.advice.content,null,2):'尚未获取小智建议'}}</pre><h3>修订成果与理由</h3><pre>{{r.final}}\n{{r.reason}}</pre></article><div class="grid"><label v-for="[key,title] in [['initial_quality','初稿质量'],['final_quality','修订稿质量'],['suggestion_quality','建议质量']]" :key="key">{{title}}（0—4）<input type="number" min="0" max="4" v-model.number="assessment[key]"/></label></div><label>建议中的错误（未发现请明确说明）<textarea v-model="assessment.errors"/></label><label>遗漏问题（未发现请明确说明）<textarea v-model="assessment.missed"/></label><label>必须交由人判断的边界<textarea v-model="assessment.human_boundary"/></label><label>评价理由与具体依据<textarea v-model="assessment.rationale"/></label><div class="grid"><label>独立阶段实测分钟（可留空）<input type="number" min="0" max="480" v-model.number="assessment.independent_minutes"/></label><label>辅助阶段实测分钟（可留空）<input type="number" min="0" max="480" v-model.number="assessment.assisted_minutes"/></label></div><p>两阶段任务不同，耗时仅作记录，不能直接相减当作节时效果。</p><button :disabled="busy||!student||!['debrief','completed'].includes(lesson.status)" @click="save">保存本次对照评价与成果快照</button><p>已有 {{evaluations.length}} 份对照评价；重新评价会追加记录。</p><button @click="download">导出评价与已加载轮次对照</button></details>
<details v-if="lesson.status==='completed'"><summary>再次练习与岗位轮换</summary><p>复用六个学生账号，新建独立活动；原轮次成果不变，下一轮仍需教师发布。</p><button v-if="lesson.scenario.next_round" @click="emit('open',lesson.scenario.next_round)">打开已建立的下一轮</button><template v-else><label>下一轮名称<input v-model="next.title"/></label><label>轮换岗位数（0为保持岗位）<input type="number" min="0" max="5" v-model.number="next.rotation"/></label><label>本轮策略与预期改进<textarea v-model="next.strategy"/></label><button :disabled="busy||next.strategy.trim().length<10" @click="nextRound">创建关联下一轮</button></template></details>
<details v-if="lesson.scenario.previous_round"><summary>与上一轮对照</summary><button :disabled="busy" @click="run(loadComparison)">加载个人决策与结果对照</button><p>{{compare?.notice}}</p><article v-for="r in compare?.rows||[]" :key="r.student_id"><h3>{{r.name}}</h3><div class="grid"><div v-for="side in ['before','after']" :key="side"><b>{{r[side].title}} · {{catalog.seats[r[side].seat]?.name}}</b><p>策略：{{r[side].strategy||'未单独登记'}}</p><pre>{{r[side].final||'尚无修订成果'}}</pre><p>{{r[side].reason}}</p><p>四维评价：{{r[side].scores||'尚未评价'}}</p><p>{{r[side].feedback}}</p><p>过程记录 {{r[side].actions.length}} 条（不等于能力得分）</p></div></div></article></details>
</template></section>
</template>
<style scoped>
.extensions{background:white;border:1px solid #dce7e6;border-radius:12px;padding:20px;margin:18px 0;color:#254650}.extensions:empty{display:none}.extensions h2{font-size:19px}.extensions details{margin:16px 0}.extensions article{padding:14px;background:#f4f8f8;border-radius:8px;margin:12px 0}.extensions label{display:block;margin:12px 0}.extensions input,.extensions select,.extensions textarea{box-sizing:border-box;display:block;width:100%;padding:10px;border:1px solid #cadbd8;border-radius:6px}.extensions textarea{min-height:70px}.extensions button{padding:9px 14px;margin:6px;border:1px solid #bfd2d0;border-radius:7px;background:#ecf5f3;color:#1c5458}.extensions button:disabled{opacity:.45}.extensions pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:280px;overflow:auto}.extensions p{line-height:1.7}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}.notice{padding:12px;background:#fff1cf}
</style>
