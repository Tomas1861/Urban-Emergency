<script setup>
import {computed} from 'vue'
import {useRoute,useRouter} from 'vue-router'
import PracticeView from './PracticeView.vue'
import SimulationView from '../SimulationView.vue'
import ReportsView from '../ReportsView.vue'
const props=defineProps({mode:String}),route=useRoute(),router=useRouter()
const legacy=computed(()=>route.query.view==='legacy')
function select(old){router.replace({path:route.path,query:old?{view:'legacy'}:{}})}
</script>
<template>
<div class="teaching-tabs"><button class="btn" :class="{primary:!legacy}" @click="select(false)">{{mode==='reports'?'岗位实践评价':'岗位情境推演'}}</button><button class="btn" :class="{primary:legacy}" @click="select(true)">{{mode==='reports'?'旧版决策实验报告':'疏散与旧版方案推演'}}</button></div>
<PracticeView v-if="!legacy" :mode="mode"/>
<template v-else><div class="note-strip">旧版教学实验独立保留：使用决策中心的教学方案，与新的六岗课堂演练分别存储。{{mode==='reports'?'旧报告不作为本次岗位实践成绩。':'疏散采用简化流量模型，参数为教学假设。'}}</div><ReportsView v-if="mode==='reports'"/><SimulationView v-else/></template>
</template>
<style scoped>.teaching-tabs{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:24px}</style>
