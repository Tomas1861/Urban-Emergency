<script setup>
import {computed,ref,watch,onUnmounted} from 'vue'
import http from '../api/client.js'
import {latestLearningEvaluation} from './labComparison.js'
const props=defineProps({classId:String})
const data=ref(null),loading=ref(false),error=ref('')
let sequence=0
async function load(){
  const n=++sequence,id=props.classId;data.value=null;error.value='';loading.value=false
  if(!id)return
  loading.value=true
  try{
    const [lesson,learning,evaluations]=await Promise.all([http.get(`/api/teaching/${id}`),http.get(`/api/teaching/${id}/learning`),http.get(`/api/teaching/${id}/ai-evaluations`)])
    if(n===sequence)data.value={lesson,learning,evaluations}
  }catch(e){if(n===sequence)error.value=e.response?.data?.message||e.message}
  finally{if(n===sequence)loading.value=false}
}
watch(()=>props.classId,load,{immediate:true})
onUnmounted(()=>sequence++)
const rows=computed(()=>(data.value?.lesson.roster||[]).map(seat=>{
  const record=data.value.learning.find(r=>r.user_id===seat.user_id)
  return {...seat,record,evaluation:record?latestLearningEvaluation(data.value.evaluations,seat.user_id,record.revision):null,history:data.value.evaluations.filter(e=>e.student_id===seat.user_id)}
}))
const seats={dispatch:'统筹编制',plan_review:'预案审核',security:'安全执行',cleaning:'环境保障',acceptance:'独立验收',knowledge:'经验审核'}
function destination(userId){return {path:'/showcase/activities',query:{view:'teaching',class:props.classId,...(userId?{student:userId}:{})},hash:'#ai-assessment'}}
</script>
<template>
<section class="panel al-teaching-effect">
  <div class="panel-heading"><div><span class="al-kicker">02 / 学生学习对照</span><h2>同一名学生，判断如何改进</h2><p>独立初稿 → 小智建议 → 修订成果与理由 → 教师逐人评价</p></div><button class="btn" :disabled="loading" @click="load">刷新学习成果</button></div>
  <div class="al-comparison-body">
    <p v-if="loading" role="status">正在读取本课堂的学习成果…</p>
    <p v-if="error" class="al-error" role="alert">学习记录读取失败，不能判定完成情况：{{error}}</p>
    <template v-if="data">
      <div class="al-pair-status"><b>{{data.lesson.title}}</b><span>{{rows.filter(r=>r.evaluation).length}}/{{rows.length}} 人已评价当前成果</span><router-link class="btn" :to="destination()">进入本课堂教师评价</router-link></div>
      <p class="al-small">教师在课堂复盘阶段填写评价。这里查看学生个人前后成果；上方三组实验比较 Agent 产出，两类记录分别保留，学生成绩由教师另行评定。</p>
      <p v-if="!rows.length" class="al-empty">本课堂尚未分配学生岗位，请先在活动管理中完成教学设置。</p>
      <div class="al-student-grid"><article v-for="row in rows" :key="row.user_id" class="al-student-card">
        <header><b>{{row.student_name}}</b><span class="tag teal">{{seats[row.seat]||row.seat}}</span></header>
        <ol class="al-learning-progress"><li :class="{done:row.record?.initial}">独立初稿 <span>{{row.record?.initial?'已保存':'待提交'}}</span></li><li :class="{done:row.record?.advice?.content}">小智建议 <span>{{row.record?.advice?.content?'已留存':'未获取'}}</span></li><li :class="{done:row.record?.final&&row.record?.reason}">修订与理由 <span>{{row.record?.final&&row.record?.reason?'已保存':'待提交'}}</span></li><li :class="{done:row.evaluation}">教师评价 <span>{{row.evaluation?'对应当前版本':row.history.length?'已有历史评价':'待评价'}}</span></li></ol>
        <details v-if="row.record"><summary>核对初稿、建议和修订成果</summary><h4>独立初稿</h4><pre>{{row.record.initial||'未提交'}}</pre><h4>小智建议</h4><pre>{{row.record.advice?.content?JSON.stringify(row.record.advice.content,null,2):'未获取'}}</pre><h4>修订成果</h4><pre>{{row.record.final||'未提交'}}</pre><h4>采纳、改写或否决理由</h4><p>{{row.record.reason||'未提交'}}</p></details>
        <details v-if="row.evaluation"><summary>查看教师评价及依据</summary><p>初稿 {{row.evaluation.content.initial_quality}}/4 · 修订稿 {{row.evaluation.content.final_quality}}/4 · 建议质量 {{row.evaluation.content.suggestion_quality}}/4</p><p><b>评价依据：</b>{{row.evaluation.content.rationale}}</p><p><b>错误与遗漏：</b>{{row.evaluation.content.errors}}；{{row.evaluation.content.missed}}</p><p><b>人工判断边界：</b>{{row.evaluation.content.human_boundary}}</p><small>评价人 {{row.evaluation.teacher_id}} · 成果版本 {{row.evaluation.content.learning_revision}}</small></details>
        <router-link :to="destination(row.user_id)">到教师页面评价该学生 →</router-link>
      </article></div>
      <p class="al-small">这是教师实名、非盲的前后评价，初稿与修订稿承担不同阶段任务；不能直接把分差、时间差解释为 AI 的准确率或节时效果。</p>
    </template>
  </div>
</section>
</template>
<style scoped src="./agent-lab.css"></style>
