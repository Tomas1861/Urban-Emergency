<script setup>
import {computed,ref} from 'vue'
const props=defineProps({weather:Object,busy:Boolean,hideLibrary:Boolean})
defineEmits(['refresh','library'])
const expanded=ref(false)
const point=computed(()=>props.weather?.site)
const current=computed(()=>props.weather?.snapshot?.data?.current)
const mapUrl=computed(()=>{const lat=point.value?.latitude??31.286389,lon=point.value?.longitude??121.563056;return `https://www.openstreetmap.org/export/embed.html?bbox=${lon-.013},${lat-.008},${lon+.013},${lat+.008}&layer=mapnik&marker=${lat},${lon}`})
const states={fresh:'已更新',stale:'数据已过期 / 刷新失败',missing:'待获取天气',unavailable:'天气暂不可用',unconfigured:'尚未配置活动点位'}
const hours=computed(()=>{const h=props.weather?.snapshot?.data?.hourly;if(!h)return [];const now=props.weather?.snapshot?.data?.current?.time||'';return h.time.map((t,i)=>({t,rain:h.precipitation?.[i],wind:h.wind_gusts_10m?.[i]})).filter(x=>x.t>=now).slice(0,12)})
</script>
<template>
<section class="weather-map">
<header><div><small>FUXING ISLAND · WEATHER</small><h3>复兴岛气象态势 <span>{{states[weather?.status]||'加载中'}}</span></h3></div><nav><button v-if="!hideLibrary" @click="$emit('library')">▤ 知识库</button><button :disabled="busy||!point" @click="$emit('refresh')">{{busy?'更新中…':'更新气象'}}</button><button @click="expanded=!expanded">{{expanded?'收起地图':'展开 GIS'}}</button></nav></header>
<div class="map-content" :class="{expanded}"><iframe v-if="expanded" :src="mapUrl" title="复兴岛地理位置与气象参考点" loading="lazy"/><div class="weather-readings"><p class="location">⌖ {{point?.label||'复兴岛区域 · 参考位置'}}</p><div class="metrics"><div><b>{{current?.temperature_2m??'—'}}<em>°C</em></b><small>气温</small></div><div><b>{{current?.precipitation??'—'}}<em>mm</em></b><small>降水</small></div><div><b>{{current?.wind_speed_10m??'—'}}<em>m/s</em></b><small>风速</small></div><div><b>{{current?.wind_gusts_10m??'—'}}<em>m/s</em></b><small>阵风</small></div></div><p>{{current?.time?`数据时间 ${current.time} · 上海时间`:'尚无气象数据，请更新获取。'}}</p><p v-if="weather?.error" role="alert">{{weather.error}}</p></div></div>
<details v-if="hours.length"><summary>未来 12 小时 · 降水与阵风</summary><div class="hourly"><div v-for="h in hours" :key="h.t"><small>{{h.t.slice(5).replace('T',' ')}}</small><b>{{h.rain??'—'}} mm</b><small>{{h.wind??'—'}} m/s</small></div></div></details>
<footer>Open-Meteo 数值预报 · 非现场观测 / 非官方预警。地图仅标注参考点，不表示全岛天气分布。<span v-if="expanded">底图 © OpenStreetMap contributors，需联网加载。</span></footer>
</section>
</template>
<style scoped>
.weather-map{margin:20px 0;border:1px solid #e3eae8;border-radius:14px;overflow:hidden;background:#fff;color:#24343d}header{padding:18px 22px;display:flex;justify-content:space-between;gap:14px;align-items:center;background:#f6f9f8;border-bottom:1px solid #eef1f3}header small{letter-spacing:2px;font-size:10px;color:#248e7e}h3{margin:7px 0 0;font-size:18px;color:#1f3a33}h3 span{font-weight:400;font-size:11px;color:#8b97a1;margin-left:10px}nav{display:flex;gap:8px;flex-wrap:wrap}button{background:#fff;color:#4e616d;border:1px solid #dce2e7;border-radius:7px;padding:8px 12px;cursor:pointer}button:hover{background:#f1f4f6}button:disabled{opacity:.5}.map-content{position:relative}.map-content.expanded{min-height:350px}.map-content iframe{width:100%;height:350px;border:0;display:block}.weather-readings{padding:14px 22px}.expanded .weather-readings{position:absolute;top:14px;left:14px;background:#ffffffed;border-radius:10px;width:min(350px,75%);box-shadow:0 5px 24px #173d5320;pointer-events:none}.location{font-weight:600}.metrics{display:flex;gap:30px}.metrics>div{display:flex;flex-direction:column;gap:7px}.metrics b{font-size:27px;font-weight:600}.metrics em{font-style:normal;font-size:11px;margin-left:5px}.metrics small,p,footer{font-size:11px}p{line-height:1.6}footer{padding:12px 22px;border-top:1px solid #dce5ec;color:#6b8592;line-height:1.7}details{padding:12px 22px;font-size:12px}.hourly{display:flex;overflow:auto;gap:20px;margin-top:12px}.hourly>div{display:grid;gap:8px;min-width:85px}summary{cursor:pointer}@media(max-width:650px){header{align-items:flex-start;flex-direction:column}.metrics{gap:17px}.metrics b{font-size:22px}}
</style>
