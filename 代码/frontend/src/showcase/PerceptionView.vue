<script setup>
import {computed,onMounted,ref,watch} from 'vue'
import {useRoute,useRouter} from 'vue-router'
import http from '../api/client.js'
import {auth} from '../workbench/auth.js'
import PerceptionDemo from './PerceptionDemo.vue'
import WeatherMap from '../workbench/WeatherMap.vue'
import PatrolMap from './PatrolMap.vue'
const route=useRoute(),router=useRouter(),activities=ref([]),error=ref('')
const isPatrol = computed(()=>route.query.view==='patrol')
const decisionPhase=computed(()=>auth.user?.admin||auth.user?.activities.some(a=>a.id===activityId.value&&a.duties.includes('coordinator'))?'preparation':'experience')
const canDecide=computed(()=>auth.user?.admin||auth.user?.activities.some(a=>a.id===activityId.value&&a.duties.some(d=>['coordinator','reviewer'].includes(d))))
const activityId=computed(()=>activities.value.some(a=>a.id===route.query.activity)?route.query.activity:'')
onMounted(async()=>{try{activities.value=await http.get('/api/activities');if(!route.query.activity&&activities.value.length)router.replace({query:{...route.query,activity:activities.value[0].id}})}catch(e){error.value=e.message}})
const weather=ref(null),weatherBusy=ref(false),weatherError=ref('')
let weatherRequest=0
async function loadWeather(refresh=false){const id=activityId.value,n=++weatherRequest;weatherError.value='';if(!id){weather.value=null;weatherBusy.value=false;return}weatherBusy.value=true;try{const result=await http.get(`/api/activities/${id}/external/weather`,{params:{refresh}});if(n===weatherRequest)weather.value=result}catch(e){if(n===weatherRequest){weather.value=null;weatherError.value=e.message}}finally{if(n===weatherRequest)weatherBusy.value=false}}
watch(activityId,()=>{weather.value=null;loadWeather()},{immediate:true})
function select(event){router.replace({query:{...route.query,activity:event.target.value}})}
function photoUrl(url){return (http.defaults.baseURL||'').replace(/\/$/,'')+url}
const photos = ref([])
const photosBusy = ref(false)
const photosError = ref('')
const membership = computed(() => auth.user?.activities.find(a => a.id === activityId.value))
const canDispatch = computed(() => membership.value?.mode !== 'teaching' &&
  (auth.user?.admin || membership.value?.duties.includes('coordinator')))
const taskSection = computed(() => {
  if (auth.user?.admin || membership.value?.duties.includes('coordinator')) return 'dispatch'
  if (membership.value?.duties.includes('reviewer')) return 'reviews'
  return 'tasks'
})
let photosRequest = 0
async function loadPhotos() {
  const id = activityId.value
  const request = ++photosRequest
  photos.value = []
  photosError.value = ''
  photosBusy.value = Boolean(id)
  if (!id) return
  try {
    const tasks = await http.get('/api/workbench/tasks', {params: {activity_id: id}, silent: true})
    if (request !== photosRequest) return
    photos.value = tasks.flatMap(task => task.evidence.map(photo => ({
      ...photo, url: photoUrl(photo.url), workTitle: task.title, workLocation: task.location, workId: task.id,
    }))).sort((a,b) => new Date(b.created_at) - new Date(a.created_at)).slice(0,30)
  } catch (e) {
    if (request === photosRequest) photosError.value = e.response?.data?.message || '活动照片读取失败'
  } finally {
    if (request === photosRequest) photosBusy.value = false
  }
}
watch(activityId, loadPhotos, {immediate:true, flush:'sync'})
</script>
<template>
  <div class="perception-page">
    <div class="sc-page-heading">
      <div><h1>多元感知</h1><p>{{isPatrol?'查看智能小车在厂区与场馆之间的巡检路线。':'查看活动现场照片、研判线索，安排岗位核查。'}}</p></div>
      <router-link v-if="activityId && canDecide" class="btn primary" :to="{path:'/showcase/decision',query:{activity:activityId,phase:decisionPhase}}">进入应急决策中心 →</router-link>
    </div>
    <nav class="perception-nav" aria-label="多元感知视图">
      <router-link :to="{path:route.path,query:{...route.query,view:undefined}}" custom v-slot="{href,navigate}"><a :href="href" @click="navigate" :aria-current="!isPatrol?'page':undefined">影像与核查</a></router-link>
      <router-link :to="{path:route.path,query:{...route.query,view:'patrol'}}" custom v-slot="{href,navigate}"><a :href="href" @click="navigate" :aria-current="isPatrol?'page':undefined">小车巡航地图</a></router-link>
    </nav>
    <PatrolMap v-if="isPatrol"/>
    <template v-else>
    <label class="activity-picker">当前活动
      <select :value="activityId" @change="select"><option value="" disabled>选择已授权活动</option><option v-for="a in activities" :key="a.id" :value="a.id">{{a.name}}</option></select>
    </label>
    <p v-if="error" role="alert">{{error}}</p>
    <PerceptionDemo :key="activityId" :real-photos="photos" :activity-id="activityId" :can-dispatch="canDispatch"
      :task-section="taskSection" :photos-busy="photosBusy" :photos-error="photosError" @reload-photos="loadPhotos">
      <details class="environment">
        <summary>环境与气象 <span>{{ weather?.site?.label || '活动参考点' }} · 天气与 GIS</span></summary>
        <p v-if="weatherError" role="alert">{{weatherError}}</p>
        <WeatherMap v-if="activityId" :weather="weather" :busy="weatherBusy" hide-library @refresh="loadWeather(true)"/>
        <p v-else>选择活动后显示气象态势。</p>
      </details>
    </PerceptionDemo>
    </template>
  </div>
</template>
<style scoped>
.perception-nav{display:flex;gap:18px;border-bottom:1px solid #cddadb;margin:0 0 15px}.perception-nav a{display:block;border-bottom:3px solid transparent;color:#49656c;padding:7px 2px;font-size:14px;font-weight:600;text-decoration:none}.perception-nav a[aria-current=page]{border-bottom-color:#1e7165;color:#164f47}

.activity-picker{display:flex;align-items:center;gap:12px;color:#37545d;font-weight:600;margin:16px 0}
.activity-picker select{min-width:0;max-width:75%;padding:9px 14px;border:1px solid #c7d7df;border-radius:8px;background:white;color:#264756}
.environment{border:1px solid #d7e3e1;border-radius:8px;padding:11px 14px;background:#f6faf9;color:#294b48}
.environment summary{cursor:pointer;font-size:14px;font-weight:600}.environment summary span{font-weight:400;font-size:12px;margin-left:8px;color:#4f6866}
@media(max-width:650px){
  .perception-page .sc-page-heading{display:grid;grid-template-columns:1fr auto;align-items:start;gap:7px}
  .perception-page .sc-page-heading .btn{font-size:12px;padding:7px 9px;min-height:32px}
  .perception-page .sc-page-heading p{font-size:12px;line-height:1.5;margin-top:5px}
  .activity-picker{margin:9px 0 12px;font-size:13px}
}
</style>
