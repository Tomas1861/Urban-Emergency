<script setup>
import {ref} from 'vue'
import http from '../api/client.js'
import {uuid} from '../uuid.js'

const props = defineProps({activityId:String, photo:Object, analysis:Object})
const open = ref(false), busy = ref(false), loading = ref(false), error = ref('')
const executors = ref([]), assignee = ref(''), note = ref(''), observation = ref(''), created = ref(null)
const requestId = uuid()

async function prepare() {
  open.value = true
  error.value = ''
  const a = props.analysis
  observation.value = a ? [
    a.model || a.provider, a.summary,
    ...(a.observations || []).map(v => '观察：' + v),
    ...(a.risks || []).map(v => '可能风险：' + v),
    ...(a.verify || []).map(v => '待核实：' + v),
    ...(a.roles?.length ? ['建议岗位：' + a.roles.join('、')] : []),
  ].join('\n').slice(0,5000) : ''
  loading.value = true
  try {
    const people = await http.get('/api/workbench/members', {params:{activity_id:props.activityId},silent:true})
    executors.value = people.filter(p => p.duty === 'executor')
  } catch (e) { error.value = e.response?.data?.message || '执行人员读取失败' }
  finally { loading.value = false }
}
async function submit() {
  if (busy.value || !assignee.value || !note.value.trim()) return
  busy.value = true
  error.value = ''
  try {
    created.value = await http.post('/api/workbench/tasks', {
      activity_id: props.activityId, assignee_id: assignee.value,
      title: ('现场核查 · ' + props.photo.workTitle).slice(0,300),
      location: props.photo.workLocation || '', sop:[note.value.trim()],
      completion_criteria:'提交现场核查结论和复核照片，由另一人验收。', require_photo:true,
      perception_photo:{photo_id:props.photo.id,request_id:requestId,model_observation:observation.value},
    }, {silent:true})
  } catch (e) { error.value = e.response?.data?.message || '分派未确认，请重试' }
  finally { busy.value = false }
}
</script>
<template>
  <div class="verify-task">
    <router-link v-if="created" :to="{path:'/workbench/dispatch',query:{activity:activityId,task:created.id}}">查看已分派的核查任务 →</router-link>
    <button v-else-if="!open" type="button" class="primary" @click="prepare">发起现场核查</button>
    <form v-else @submit.prevent="submit">
      <label>执行人员<select aria-label="执行人员" required v-model="assignee" :disabled="busy||loading"><option value="">{{loading?'正在读取…':'选择执行人员'}}</option><option v-for="p in executors" :key="p.id" :value="p.user_id">{{p.username}} {{p.job_title}}</option></select></label>
      <p v-if="!loading&&!error&&!executors.length">本活动尚未分配现场执行人员。</p>
      <label>核查要求<textarea aria-label="核查要求" v-model="note" required maxlength="3000" :disabled="busy" rows="3" placeholder="请写明现场要核实什么，以及需要补拍的内容。"/></label>
      <details v-if="observation"><summary>随任务保存的模型判断</summary><p class="snapshot">{{observation}}</p></details>
      <p v-if="error" role="alert">{{error}}</p>
      <div class="actions"><button type="button" :disabled="busy" @click="open=false">取消</button><button class="primary" :disabled="busy||!assignee||!note.trim()">{{busy?'正在分派…':'确认分派'}}</button></div>
    </form>
  </div>
</template>
<style scoped>
.verify-task{margin-top:14px}.verify-task form,.verify-task label{display:grid;gap:7px}.verify-task form{gap:12px}.verify-task select,.verify-task textarea{font:inherit;min-width:0;width:100%;box-sizing:border-box;padding:8px;border:1px solid #b8cdca;border-radius:6px;color:#1c353b;background:#fff}.actions{display:flex;gap:8px}.snapshot{white-space:pre-line}a{color:#185d50}
</style>
