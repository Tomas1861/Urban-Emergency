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
async function submit(stage){busy.value=true;error.value='';try{const url=`/api/teaching/${props.classId}/learning/${stage}`;const payload=stage==='initial'?{content:initial.value}:stage==='advice'?{revision:record.value.revision}:{revision:record.value.revision,content:final.value,reason:reason.value};await http[stage==='final'?'put':'post'](url,payload);await load();if(stage==='final'){final.value='';reason.value=''}}catch(e){error.value=e.response?.data?.message||e.message}finally{busy.value=false}}
const timer=setInterval(()=>{if(!busy.value&&!document.hidden)load()},15000)
onUnmounted(()=>{clearInterval(timer);seq++})
</script>
<template>
<section v-if="lesson&&lesson.status!=='draft'&&brief" class="learning-panel">
<div class="learning-head"><div><small>课程任务 · {{lesson.scenario.teaching?.course||'应急协同实践'}}</small><h2>我的岗位学习任务</h2></div><button :disabled="busy" @click="load">刷新学习记录</button></div>
<p v-if="lesson.status==='paused'" class="learning-note">教师已暂停演练，暂时只能查看成果。</p><article v-for="c in lesson.scenario.changes||[]" :key="c.id"><b>新增情境：{{c.title}}</b><p>{{c.content}}</p></article><p><b>本次任务：</b>{{brief.task}}</p><details><summary>已知资料与需要判断的问题</summary><p>{{lesson.scenario.materials}}</p><p><b>需要判断：</b>{{brief.questions}}</p><p><b>提交成果：</b>{{brief.deliverable}}</p><p><b>评价要求：</b>{{brief.criteria}}</p></details>
<p class="learning-note">{{lesson.scenario.teaching?.independent_first?'本课要求先独立判断，再查看小智建议并提交修订成果。':'先留存个人初稿，可选择小智辅助，再提交修订成果。'}}学习成果与岗位业务操作分别留痕，教师依据两者评价。</p>
<p v-if="error" role="alert" class="learning-error">{{error}}</p>
<template v-if="!record"><label>01 独立判断<textarea v-model="initial" :disabled="!editable||busy" rows="4" placeholder="说明已知事实、未知信息、拟采取的行动及依据；执行岗说明何时升级，审核岗说明审核条件。"/></label><button :disabled="!editable||busy||initial.trim().length<10" @click="submit('initial')">提交并锁定独立初稿</button></template>
<template v-else>
<details><summary>01 已留存的独立初稿</summary><p class="preserve">{{record.initial}}</p></details>
<h3>02 小智辅助分析</h3><button v-if="!record.advice?.content" :disabled="!editable||busy" @click="submit('advice')">{{busy?'小智正在分析…':'获取本岗位的小智建议'}}</button>
<template v-else><p class="learning-note">模型建议，待学生核查；不代表审核、验收或教师评分。</p><div v-for="[key,label] in [['observations','观察与缺口'],['questions','需要追问'],['suggestions','改进建议']]" :key="key"><b>{{label}}</b><ul><li v-for="(text,i) in record.advice.content[key]" :key="i">{{text}}</li></ul></div><details><summary>查看建议的输入依据与调用记录</summary><p>模型：{{record.advice.model}} · {{record.advice.at}}</p><p>调用记录：{{record.advice.run_ids.join('、')}}</p><p>引用：{{record.advice.content.source_ids.join('、')}}（scenario：模拟情境；brief：岗位任务；initial：未经核实的个人初稿）</p><pre>{{JSON.stringify(record.advice.sources,null,2)}}</pre></details></template>
<h3>03 修订成果与理由</h3><details v-if="record.final"><summary>查看已提交成果 · 版本 {{record.revision}}</summary><p class="preserve">{{record.final}}</p><p class="preserve">{{record.reason}}</p></details>
<template v-if="editable"><label>最终判断与岗位成果<textarea v-model="final" rows="4" placeholder="说明修订后的判断、行动、依据和需要他人处理的事项。"/></label><label>修改、采纳或否决理由<textarea v-model="reason" rows="3" placeholder="具体说明哪些建议有依据、哪些尚不能采用；未使用小智时说明自我检查的修改。"/></label><button :disabled="busy||final.trim().length<10||reason.trim().length<10||(lesson.scenario.teaching?.independent_first&&!record.advice?.content)" @click="submit('final')">保存修订成果与理由</button></template>
</template>
</section>
</template>
<style scoped>
.learning-panel{background:#f6fafb;border:1px solid #cadfe3;border-radius:12px;padding:22px;margin:20px 0;color:#254650;font-size:14px}.learning-panel h2{font-size:20px;margin:6px 0}.learning-panel h3{font-size:16px;margin-top:22px}.learning-head{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}.learning-panel p,.learning-panel li{line-height:1.8}.learning-panel label{display:block;margin:14px 0}.learning-panel textarea{display:block;width:100%;box-sizing:border-box;border:1px solid #c4d6db;border-radius:7px;background:white;color:#254650;padding:10px;margin-top:7px;font:inherit}.learning-panel button{padding:9px 13px;background:#e2f1ed;border:1px solid #bbd6cc;border-radius:7px;color:#205347;cursor:pointer}.learning-panel button:disabled{opacity:.5;cursor:default}.learning-panel details{margin:12px 0}.learning-panel summary{cursor:pointer}.learning-note{padding:12px;background:#eaf2f6;border-radius:7px}.learning-error{color:#b13e36}.preserve{white-space:pre-wrap;overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:300px;overflow:auto}
</style>
