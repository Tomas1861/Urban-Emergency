<script setup>
import {computed,onMounted,ref,watch} from 'vue'
import {useRoute,useRouter} from 'vue-router'
import http from '../api/client.js'
import {auth} from '../workbench/auth.js'
import PerceptionDemo from './PerceptionDemo.vue'
import WeatherMap from '../workbench/WeatherMap.vue'
const route=useRoute(),router=useRouter(),activities=ref([]),error=ref('')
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
const photos=ref([])
let photosRequest=0
async function loadPhotos(){const id=activityId.value,n=++photosRequest;if(!id){photos.value=[];return}try{const tasks=await http.get('/api/workbench/tasks',{params:{activity_id:id}});if(n!==photosRequest)return;photos.value=tasks.flatMap(t=>t.evidence.map(e=>({...e,workTitle:t.title,workLocation:t.location,workId:t.id}))).sort((a,b)=>new Date(b.created_at)-new Date(a.created_at)).slice(0,30)}catch(e){if(n===photosRequest)photos.value=[]}}
watch(activityId,loadPhotos,{immediate:true})
const realPhotosForDemo=computed(()=>photos.value.map(p=>({...p,url:photoUrl(p.url)})))
</script>
<template>
<div><div class="sc-page-heading"><div><div class="eyebrow">PERCEPTION & EVIDENCE</div><h1>多元感知</h1><p>现场影像发现、环境气象与风险提示，为活动决策提供可追溯线索。</p></div><router-link v-if="activityId&&canDecide" class="btn primary" :to="{path:'/showcase/decision',query:{activity:activityId,phase:decisionPhase}}">进入应急决策中心 →</router-link></div><label class="activity-picker">感知关联活动 <select :value="activityId" @change="select"><option value="" disabled>选择已授权活动</option><option v-for="a in activities" :key="a.id" :value="a.id">{{a.name}}</option></select></label><p v-if="error" role="alert">{{error}}</p>
<PerceptionDemo phase="perception" :real-photos="realPhotosForDemo" :activity-id="activityId" :can-decide="canDecide"><section class="environment"><h2>环境与气象 · 判断依据</h2><p>气象数据与下方现场影像共同作为研判参考；GIS 按需展开。</p><p v-if="weatherError" role="alert">{{weatherError}}</p><WeatherMap v-if="activityId" :key="activityId" :weather="weather" :busy="weatherBusy" hide-library @refresh="loadWeather(true)"/><p v-else class="empty-weather">选择活动后显示气象态势。</p></section></PerceptionDemo></div>
</template>
<style scoped>.environment{padding:18px 0 4px}.environment h2{font-size:17px;color:#d7e8ef}.environment>p{font-size:12px;color:#a5c0cf;margin-top:8px}.activity-picker{display:flex;align-items:center;gap:12px;color:#395565;font-size:13px;margin:20px 0}.activity-picker select{padding:10px 14px;border:1px solid #c7d7df;border-radius:8px;max-width:75%;background:white;color:#264756}.empty-weather{padding:20px}</style>
