<script setup>
import {ref,watch,computed,onUnmounted} from 'vue'
import http from '../api/client.js'
import {auth} from './auth.js'
const props=defineProps({classId:String})
const lesson=ref(null),records=ref([]),initial=ref(''),final=ref(''),reason=ref(''),error=ref(''),busy=ref(false)
const seat=computed(()=>lesson.value?.roster.find(x=>x.user_id===auth.user.id))
const brief=computed(()=>lesson.value?.briefs?.[seat.value?.seat])
const record=computed(()=>records.value.find(x=>x.user_id===auth.user.id))
const editable=computed(()=>lesson.value?.status==='published'&&seat.value)
let seq=0
async function load(){const n=++seq;if(!props.classId)return;try{const [l,r]=await Promise.all([http.get('/api/teaching/'+props.classId),http.get(`/api/teaching/${props.classId}/learning`)]);if(n===seq){lesson.value=l;records.value=r}}catch(e){error.value=e.response?.data?.message||e.message}}
watch(()=>props.classId,()=>{lesson.value=null;records.value=[];initial.value='';final.value='';reason.value='';load()},{immediate:true})
async function submit(stage){busy.value=true;error.value='';try{const url=`/api/teaching/${props.classId}/learning/${stage}`;const payload=stage==='initial'?{content:initial.value}:stage==='advice'?{revision:record.value.revision}:{revision:record.value.revision,content:final.value,reason:reason.value};await http[stage==='final'?'put':'post'](url,payload);await load();if(stage==='final'){final.value='';reason.value=''}}catch(e){error.value=e.response?.data?.message||e.message;if(stage==='advice')await load()}finally{busy.value=false}}
const timer=setInterval(()=>{if(!busy.value&&!document.hidden)load()},15000)
onUnmounted(()=>{clearInterval(timer);seq++})
const steps=computed(()=>[['01','独立判断','先写下自己的判断并锁定',Boolean(record.value)],['02','小智辅助分析','核对建议的依据，不照单全收',Boolean(record.value?.advice?.content||(record.value?.final&&record.value?.advice_unavailable))],['03','修订成果与理由','说明采纳、修改或否决的理由',Boolean(record.value?.final)]])
const currentStep=computed(()=>{const i=steps.value.findIndex(x=>!x[3]);return i<0?3:i})
const sourceNames={initial:'你的初稿',scenario:'情境材料',brief:'岗位任务书'}
function plain(text){return String(text??'').replace(/\b(initial|scenario|brief)\b/g,m=>'「'+sourceNames[m]+'」')}
</script>
<template>
<section v-if="lesson&&lesson.status!=='draft'&&brief" class="learning-panel">
<div class="learning-head"><div><small>课程任务 · {{lesson.scenario.teaching?.courses?.join('、')||lesson.scenario.teaching?.course||'应急协同实践'}}</small><h2>我的岗位学习任务</h2></div><button :disabled="busy" @click="load">刷新学习记录</button></div>
<p v-if="lesson.status==='paused'" class="learning-note paused">教师已暂停演练，暂时只能查看成果。</p>
<article v-for="c in lesson.scenario.changes||[]" :key="c.id" class="change-card"><b>新增情境：{{c.title}}</b><p>{{c.content}}</p></article>
<div class="brief-grid"><div class="brief-main"><span>本次任务</span><p><b>本次任务：</b>{{brief.task}}</p></div><div><span>需要判断</span><p>{{brief.questions}}</p></div><div><span>提交成果</span><p>{{brief.deliverable}}</p></div><div><span>评价要求</span><p>{{brief.criteria}}</p></div></div>
<details class="materials"><summary>已知资料与需要判断的问题</summary><p>{{lesson.scenario.materials}}</p><p><b>需要判断：</b>{{brief.questions}}</p><p><b>提交成果：</b>{{brief.deliverable}}</p><p><b>评价要求：</b>{{brief.criteria}}</p></details>
<p class="learning-note">{{lesson.scenario.teaching?.independent_first?'本课要求先独立判断，再查看小智建议并提交修订成果。':'先留存个人初稿，可选择小智辅助，再提交修订成果。'}}学习成果与岗位业务操作分别留痕，教师依据两者评价。</p>
<ol class="step-track" aria-label="学习步骤"><li v-for="(x,i) in steps" :key="x[0]" :class="{done:x[3],current:i===currentStep}"><i>{{x[3]?'✓':x[0]}}</i><div><strong>{{x[1]}}</strong><em>{{x[2]}}</em></div></li></ol>
<p v-if="error" role="alert" class="learning-error">{{error}}</p>
<template v-if="!record"><div class="step-block current"><label>01 独立判断<textarea v-model="initial" :disabled="!editable||busy" rows="5" placeholder="说明已知事实、未知信息、拟采取的行动及依据；执行岗说明何时升级，审核岗说明审核条件。"/></label><div class="step-actions"><button class="primary" :disabled="!editable||busy||initial.trim().length<10" @click="submit('initial')">提交并锁定独立初稿</button><span class="count">已写 {{initial.trim().length}} 字，至少 10 字；提交后不能修改</span></div></div></template>
<template v-else>
<div class="step-block done"><details><summary>01 已留存的独立初稿</summary><p class="preserve quote">{{record.initial}}</p></details></div>
<div class="step-block" :class="{done:record.advice?.content,current:currentStep===1}"><h3>02 小智辅助分析</h3><div v-if="!record.advice?.content" class="step-actions"><button class="primary" :disabled="!editable||busy" @click="submit('advice')">{{busy?'小智正在分析…':'获取本岗位的小智建议'}}</button><span class="count">小智会读取情境材料、岗位任务书和你的初稿</span></div><p v-if="!record.advice?.content&&record.advice_unavailable" class="learning-note paused">小智暂时不可用，已记录。可以稍后重试，也可以直接在下方提交修订成果，并在理由中写明自我检查后的修改。</p>
<template v-if="record.advice?.content"><p class="learning-note advice-note">模型建议，待学生核查；不代表审核、验收或教师评分。</p><div class="advice-grid"><div v-for="[key,label] in [['observations','观察与缺口'],['questions','需要追问'],['suggestions','改进建议']]" :key="key" :data-kind="key"><b>{{label}}</b><ul><li v-for="(text,i) in record.advice.content[key]" :key="i">{{plain(text)}}</li></ul></div></div><details><summary>查看建议的输入依据与调用记录</summary><p>模型：{{record.advice.model}} · {{record.advice.at}}</p><p>调用记录：{{record.advice.run_ids.join('、')}}</p><p>引用：{{record.advice.content.source_ids.join('、')}}（scenario：模拟情境；brief：岗位任务；initial：未经核实的个人初稿）</p><pre>{{JSON.stringify(record.advice.sources,null,2)}}</pre></details></template></div>
<div class="step-block" :class="{done:record.final,current:currentStep===2}"><h3>03 修订成果与理由</h3><details v-if="record.final" open><summary>查看已提交成果 · 版本 {{record.revision}}</summary><div class="result-pair"><div><span>修订成果</span><p class="preserve">{{record.final}}</p></div><div><span>采纳、修改或否决的理由</span><p class="preserve">{{record.reason}}</p></div></div></details>
<template v-if="editable"><label>最终判断与岗位成果<textarea v-model="final" rows="4" placeholder="说明修订后的判断、行动、依据和需要他人处理的事项。"/></label><label>修改、采纳或否决理由<textarea v-model="reason" rows="3" placeholder="具体说明哪些建议有依据、哪些尚不能采用；未使用小智时说明自我检查的修改。"/></label><div class="step-actions"><button class="primary" :disabled="busy||final.trim().length<10||reason.trim().length<10||(lesson.scenario.teaching?.independent_first&&!record.advice?.content&&!record.advice_unavailable)" @click="submit('final')">保存修订成果与理由</button><span class="count">两项各至少 10 字；可多次保存，每次生成新版本</span></div></template></div>
</template>
</section>
</template>
<style scoped>
.learning-panel{background:#fff;border:1px solid #dce7e6;border-top:4px solid #2b5fa8;border-radius:14px;padding:22px 24px;margin:16px 0;color:#1f3a44;font-size:14px}
.learning-head{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
.learning-head small{display:block;font-size:12px;font-weight:600;letter-spacing:.06em;color:#2b5fa8}
.learning-panel h2{font-size:19px;margin:2px 0 0;color:#12303f}.learning-panel h3{font-size:16px;margin:0 0 10px;color:#12303f}
.learning-panel p,.learning-panel li{line-height:1.75;overflow-wrap:anywhere}
.change-card{margin:14px 0 0;padding:12px 16px;background:#fbefd9;border-left:4px solid #c98a2b;border-radius:0 10px 10px 0;color:#6b4410}.change-card p{margin:2px 0 0}
.brief-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:14px 0 6px}
.brief-grid>div{background:#f6f9f9;border:1px solid #e3ecea;border-radius:10px;padding:10px 14px}.brief-grid .brief-main{grid-column:1/-1;background:#eef4fc;border-color:#d5e2f5}
.brief-grid span{display:block;font-size:12px;font-weight:600;color:#17806f}.brief-main span{color:#2b5fa8}.brief-grid p{margin:2px 0 0;font-size:14px}
.materials{margin:6px 0}.materials p:not(:first-of-type){display:none}
.learning-note{padding:10px 14px;background:#eef4f6;border-radius:9px;font-size:13px;color:#3d545d;margin:10px 0}.learning-note.paused{background:#fbefd9;color:#8a5410}.advice-note{background:#fbefd9;color:#8a5410}
.step-track{list-style:none;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));margin:16px 0;padding:0;border:1px solid #dce7e6;border-radius:12px;overflow:hidden}
.step-track li{display:flex;gap:10px;align-items:center;padding:12px 14px;border-right:1px solid #e6eeed;color:#7a8d94}.step-track li:last-child{border-right:0}
.step-track i{flex:none;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;font-style:normal;font-weight:700;font-size:12px;background:#eef3f4}
.step-track strong{display:block;font-size:14px}.step-track em{display:block;font-style:normal;font-size:12px;line-height:1.4}
.step-track li.done{color:#2f6f66}.step-track li.done i{background:#dff1ec;color:#17806f}
.step-track li.current{background:#eef4fc;color:#12303f;box-shadow:inset 0 -3px 0 #2b5fa8}.step-track li.current i{background:#2b5fa8;color:#fff}
.step-block{border:1px solid #e3ecea;border-left:4px solid #cfdcdb;border-radius:0 12px 12px 0;padding:14px 18px;margin:12px 0;background:#fafcfc}
.step-block.done{border-left-color:#17806f}.step-block.current{border-left-color:#2b5fa8;background:#fff;box-shadow:0 2px 10px rgba(18,48,63,.06)}
.step-actions{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-top:10px}.count{font-size:12px;color:#6b7f87}
.advice-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:10px 0}
.advice-grid>div{border:1px solid #e3ecea;border-radius:10px;padding:10px 14px;background:#fff;border-top:3px solid #17806f}
.advice-grid>div[data-kind=questions]{border-top-color:#2b5fa8}.advice-grid>div[data-kind=suggestions]{border-top-color:#c98a2b}
.advice-grid b{font-size:13px;color:#12303f}.advice-grid ul{margin:6px 0 0;padding-left:18px}.advice-grid li{font-size:13px;margin-bottom:4px}
.result-pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin-top:8px}.result-pair>div{background:#f3f7f7;border-radius:9px;padding:10px 14px}.result-pair span{display:block;font-size:12px;font-weight:600;color:#17806f}.result-pair p{margin:2px 0 0}
.quote{background:#f3f7f7;border-radius:9px;padding:10px 14px;margin:8px 0 0}
.learning-panel label{display:block;margin:12px 0 0;font-size:13px;font-weight:600;color:#3d545d}
.learning-panel textarea{display:block;width:100%;box-sizing:border-box;border:1px solid #c4d6db;border-radius:8px;background:#fff;color:#1f3a44;padding:10px 12px;margin-top:7px;font:inherit;font-weight:400;line-height:1.7}
.learning-panel textarea:focus-visible{outline:2px solid #2b5fa8;outline-offset:1px}
.learning-panel button{padding:9px 16px;background:#ecf5f3;border:1px solid #bfd2d0;border-radius:8px;color:#1c5458;cursor:pointer;font-size:13px}
.learning-panel button.primary{background:#2b5fa8;border-color:#2b5fa8;color:#fff;font-weight:600}.learning-panel button:disabled{opacity:.45;cursor:not-allowed}
.learning-panel details{margin:0}.learning-panel details+*{margin-top:10px}.learning-panel summary{cursor:pointer;font-size:13px;color:#1c5458;font-weight:600}
.learning-error{color:#b13e36;background:#fdecea;border-radius:9px;padding:10px 14px}.preserve{white-space:pre-wrap;overflow-wrap:anywhere}
pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:300px;overflow:auto;background:#f3f7f7;border-radius:8px;padding:10px 12px;font-size:12px}
@media(max-width:860px){.brief-grid,.advice-grid,.result-pair,.step-track{grid-template-columns:1fr}.step-track li{border-right:0;border-bottom:1px solid #e6eeed}.learning-panel{padding:16px}}
</style>
