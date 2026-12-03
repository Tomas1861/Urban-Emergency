<script setup>
import {computed, onMounted, onUnmounted, ref, watch} from 'vue'
import Icon from './Icon.vue'
import {circuits, gateIndex, mapPaths, maps, positionAt} from './patrolRoutes.js'

const images = import.meta.glob('../assets/patrol/*', {eager:true, import:'default', query:'?url'})
const asset = name => images['../assets/patrol/' + name]
const circuit = ref('yard')
const legIndex = ref(0)
const elapsed = ref(0)
const playing = ref(false)
const complete = ref(false)
const zoom = ref(false)
const speed = ref(1)
let animation = 0, lastTime = null
const legs = computed(()=>circuits[circuit.value])
const segment = computed(()=>legs.value[legIndex.value])
const mapId = computed(()=>segment.value.map)
const map = computed(()=>maps[mapId.value])
const outdoor = computed(()=>mapId.value==='yard')
const currentIndex = computed(()=>complete.value ? segment.value.to : segment.value.from)
const stop = computed(()=>map.value.stops[currentIndex.value])
const position = computed(()=>positionAt(segment.value, elapsed.value))
const pct = computed(()=>{
  const total = legs.value.reduce((sum,s)=>sum+s.duration,0)
  const prior = legs.value.slice(0,legIndex.value).reduce((sum,s)=>sum+s.duration,0)
  return (prior+elapsed.value)/total*100
})
const viewBox = computed(()=>{
  const {width,height}=map.value
  if(!zoom.value)return '0 0 '+width+' '+height
  const w=width/1.8,h=height/1.8
  const x=Math.max(0,Math.min(width-w,position.value[0]-w/2))
  const y=Math.max(0,Math.min(height-h,position.value[1]-h/2))
  return [x,y,w,h].join(' ')
})
const lineWidth = computed(()=>outdoor.value?4:7)
const markerRadius = computed(()=>outdoor.value?10:20)
const nextStation = computed(()=>{
  if(complete.value)return '本圈完成'
  if(segment.value.from===segment.value.to) {
    const next=legs.value[legIndex.value+1]
    return maps[next.map].name+' · '+maps[next.map].stops[next.from].name
  }
  return map.value.stops[segment.value.to].name
})
const title = computed(()=>outdoor.value?'复兴岛厂区巡航图':'场馆室内自动巡航图')
const status = computed(()=>complete.value?'已回到起点':playing.value?'正在预演':elapsed.value||legIndex.value?'已暂停':'待预演')
const localDetailBox = computed(()=>{
  const [x,y]=stop.value.point
  return [x-82,y-40,164,80].join(' ')
})
function pause() {
  cancelAnimationFrame(animation)
  playing.value=false
  lastTime=null
}
function choose(layer, index=0) {
  pause()
  zoom.value=false
  circuit.value=layer
  legIndex.value=circuits[layer].findIndex(s=>s.map===layer && s.from===index)
  elapsed.value=0
  complete.value=false
}
function tick(now) {
  if(!playing.value)return
  let next=elapsed.value+(lastTime===null?0:now-lastTime)*speed.value
  lastTime=now
  while(next>=segment.value.duration){
    if(legIndex.value===legs.value.length-1){
      elapsed.value=segment.value.duration
      complete.value=true
      pause()
      return
    }
    next-=segment.value.duration
    legIndex.value++
  }
  elapsed.value=next
  animation=requestAnimationFrame(tick)
}
function togglePlay() {
  if(playing.value){pause();return}
  if(complete.value)choose(circuit.value)
  playing.value=true
  animation=requestAnimationFrame(tick)
}
function selectStop(index) {
  // Keep the through-route when inspecting an indoor stop during a full tour.
  const sameTour = circuit.value
  pause()
  legIndex.value=circuits[sameTour].findIndex(s=>s.map===mapId.value&&s.from===index)
  elapsed.value=0
  complete.value=false
}
function onVisibility(){if(document.hidden)pause()}
watch(mapId,()=>{zoom.value=false})
onMounted(()=>document.addEventListener('visibilitychange',onVisibility))
onUnmounted(()=>{pause();document.removeEventListener('visibilitychange',onVisibility)})
const num = i=>String(i+1).padStart(2,'0')
</script>

<template>
<section class="patrol" aria-label="智能小车巡航地图">
  <header class="patrol-head">
    <div><h2>智能小车巡航</h2><p>复兴岛厂区与场馆 · 路线预演</p></div>
    <div class="layer-switch" role="group" aria-label="地图图层">
      <button v-for="(layer,id) in maps" :key="id" :aria-pressed="mapId===id" @click="choose(id)">
        <Icon :name="id==='yard'?'Location':'Grid'" :size="16"/>{{layer.name}}
      </button>
    </div>
  </header>
  <div class="patrol-layout">
    <div class="map-card">
      <div class="map-title"><h3>{{title}}</h3><button :aria-pressed="zoom" @click="zoom=!zoom"><Icon :name="zoom?'ZoomOut':'ZoomIn'" :size="15"/>{{zoom?'显示全图':'放大跟随'}}</button></div>
      <div class="atlas" :class="{indoor:!outdoor}">
        <svg class="map-svg" :viewBox="viewBox" role="group" :aria-label="title+'，可选择编号点位'">
          <image v-if="outdoor" :href="asset(map.image)" width="502" height="630" transform="translate(0 502) rotate(-90)"/>
          <image v-else :href="asset(map.image)" :width="map.width" :height="map.height" class="occupancy"/>
          <g v-for="(s,i) in mapPaths[mapId]" :key="mapId+i" fill="none" stroke-linecap="round" stroke-linejoin="round">
            <polyline :points="s.path.join(' ')" stroke="#fff" :stroke-width="lineWidth+2.5"/>
            <polyline :points="s.path.join(' ')" :stroke="outdoor?'#176d8a':'#167358'" :stroke-width="lineWidth" :stroke-dasharray="outdoor?'7 4':undefined"/>
          </g>
          <g v-for="(item,i) in map.stops" :key="mapId+item.name" :transform="'translate('+item.point.join(' ')+')'"
             class="stop-pin" role="button" tabindex="0" :aria-pressed="currentIndex===i" :aria-label="'点位 '+num(i)+' '+item.name"
             @click="selectStop(i)" @keydown.enter.prevent="selectStop(i)" @keydown.space.prevent="selectStop(i)">
            <circle :r="markerRadius*1.65" fill="transparent"/>
            <circle :r="markerRadius" :fill="currentIndex===i?'#143c42':'#fff'" stroke="#23545e" :stroke-dasharray="outdoor&&!item.photo?'3 2':undefined" :stroke-width="outdoor?1.8:3"/>
            <text text-anchor="middle" dominant-baseline="central" :font-size="markerRadius*1.12" :fill="currentIndex===i?'white':'#153f47'">{{i+1}}</text>
            <text class="stop-label" :class="{chosen:currentIndex===i}" text-anchor="middle" :y="markerRadius*(i===currentIndex||i===2||i===3||i===7?2.8:-1.7)" :font-size="markerRadius*1.24" :stroke-width="outdoor?3.5:6">{{item.name}}{{i===0?' · 起终点':''}}</text>
          </g>
          <g class="vehicle" :transform="'translate('+position.join(' ')+') scale('+(outdoor?1:2)+')'" aria-hidden="true">
            <circle r="13.5" fill="none" stroke="#c2571b" stroke-width="2.5"/>
            <path d="M 8 -11 L 13 -20" stroke="#934518" stroke-width="2"/>
            <g transform="translate(14 -24)"><rect x="-10" y="-7" width="20" height="14" rx="4" fill="#faab46" stroke="#713d1e" stroke-width="1.5"/><path d="M-6 -8h4m4 0h4m-12 16h4m4 0h4" stroke="#50392d" stroke-width="3"/><rect x="1" y="-4" width="5" height="8" rx="1" fill="#623b26"/></g>
          </g>
        </svg>
      </div>
      <div class="map-legend"><span><i class="route-key" :class="{solid:!outdoor}"/>{{outdoor?'厂区建议线路':'室内规划线路'}}</span><span><i class="car-key"/>小车预演位置</span><span v-if="outdoor"><i class="planned-key"/>拟设点位</span><span v-else><i class="wall-key"/>占用格</span></div>
      <div class="playback">
        <button class="play" @click="togglePlay"><Icon :name="playing?'VideoPause':'VideoPlay'" :size="19"/>{{playing?'暂停':complete?'重新预演':pct>0?'继续预演':outdoor?'全程预演':'室内预演'}}</button>
        <button @click="choose(circuit)" aria-label="回到本次预演起点"><Icon name="RefreshLeft" :size="16"/>复位</button>
        <label class="speed">速度 <select v-model.number="speed" aria-label="预演速度"><option :value="1">1×</option><option :value="2">2×</option><option :value="4">4×</option></select></label>
        <span class="state">{{status}}</span>
      </div>
      <div class="progress" :aria-label="'预演进度 '+Math.round(pct)+'%'" role="progressbar" :aria-valuenow="Math.round(pct)" aria-valuemin="0" aria-valuemax="100"><i :style="{width:pct+'%'}"/></div>
    </div>
    <aside class="stop-detail">
      <img v-if="stop.photo" :src="asset(stop.photo+'.webp')" :alt="stop.caption"/>
      <svg v-else class="detail-crop" :viewBox="localDetailBox" role="img" :aria-label="stop.name+'底图局部'"><image :href="asset('yard.webp')" width="502" height="630" transform="translate(0 502) rotate(-90)"/><circle :cx="stop.point[0]" :cy="stop.point[1]" r="5" fill="#d0772c" stroke="white" stroke-width="2"/></svg>
      <div class="detail-content">
        <p class="photo-source">{{stop.photo?(outdoor?'室外点位实拍':'场馆参考实拍'):'拟设点 · 底图局部'}}</p>
        <h3><span>{{num(currentIndex)}}</span>{{stop.name}}</h3>
        <p class="inspection">{{stop.note}}</p>
        <dl><div><dt>地图依据</dt><dd>{{outdoor?'复兴岛场景底图':'小车激光栅格图'}}</dd></div><div><dt>{{outdoor?'巡线范围':'图上圈长'}}</dt><dd>{{outdoor?'厂区道路与滨水路段':'123 米 · 5 厘米 / 格'}}</dd></div><div><dt>下一站</dt><dd>{{nextStation}}</dd></div></dl>
        <button class="portal" @click="outdoor?choose('venue'):choose('yard',gateIndex)">{{outdoor?'进入场馆室内图':'返回厂区入口'}} <Icon name="Right" :size="15"/></button>
      </div>
    </aside>
  </div>
  <section class="stop-list"><h3>巡检点位 <small>{{map.stops.length}} 处</small></h3>
    <div><button v-for="(item,i) in map.stops" :key="item.name" :aria-pressed="currentIndex===i" @click="selectStop(i)"><span>{{num(i)}}</span>{{item.name}}</button></div>
  </section>
  <p class="provenance">{{outdoor?'厂区路线按实地图库和参考图编排，含 5 个实拍点和 3 个拟设点。':'室内底图来自小车实测，路线沿可通行栅格规划。照片用于说明场馆环境。'}} 小车位置为预演，尚未接入实时定位。</p>
</section>
</template>

<style scoped>
.patrol{--ink:#173b43;--muted:#566c72;--line:#d7e3e4;color:var(--ink);border:1px solid var(--line);border-radius:16px;background:#fff;overflow:hidden;box-shadow:0 4px 20px #16343c08}
.patrol h2,.patrol h3,.patrol p,.patrol dl,.patrol dd{margin:0}.patrol button,.patrol select{font:inherit;cursor:pointer}.patrol button:focus-visible,.patrol select:focus-visible,.stop-pin:focus-visible{outline:3px solid #e78534;outline-offset:2px}
.patrol-head{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:18px 22px;background:#123d46;color:white}
.patrol-head h2{font-size:23px;color:white;line-height:1.3}.patrol-head p{color:#c2d9dc;font-size:13px;margin-top:4px}
.layer-switch{display:flex;gap:4px;border:1px solid #56818a;border-radius:9px;padding:4px}.layer-switch button,.playback button,.map-title button,.portal{display:inline-flex;gap:6px;align-items:center;justify-content:center}
.layer-switch button{transition:none;background:transparent;color:#e1eff0;border:0;border-radius:6px;padding:8px 13px}.layer-switch button[aria-pressed=true]{color:#123d46;background:#f2f9f8;font-weight:700}
.patrol-layout{display:grid;grid-template-columns:minmax(0,2.25fr) minmax(220px,1fr);gap:15px;padding:16px 18px 0}
.map-card,.stop-detail{border:1px solid var(--line);border-radius:10px;overflow:hidden;min-width:0}
.map-title,.playback,.map-legend{display:flex;align-items:center;gap:12px;padding:9px 12px}.map-title{justify-content:space-between}.map-title h3,.stop-list h3{font-size:16px;font-weight:700}.map-title button,.playback button,.speed select{background:#fff;border:1px solid #c2d2d4;color:#294c52;border-radius:6px;min-height:32px;padding:5px 9px;font-size:12px}
.atlas{background-color:#eaf1f0;background-image:linear-gradient(#55747710 1px,transparent 1px),linear-gradient(90deg,#55747710 1px,transparent 1px);background-size:19px 19px;border-block:1px solid var(--line);height:clamp(310px,33vw,460px);overflow:hidden}
.map-svg{width:100%;height:100%;display:block}.occupancy{image-rendering:pixelated}.stop-pin{cursor:pointer}.stop-pin text{font-family:inherit;font-weight:700;user-select:none;pointer-events:none}.stop-label{fill:#193e44;stroke:#fff;paint-order:stroke;stroke-linejoin:round}.vehicle{pointer-events:none}
.map-legend{flex-wrap:wrap;gap:7px 17px;color:var(--muted);font-size:12px}.map-legend span{display:flex;align-items:center;gap:6px}.route-key{width:23px;border-top:3px dashed #176d8a}.route-key.solid{border-top:3px solid #167358}.planned-key{width:11px;height:11px;border-radius:50%;border:2px dashed #23545e}.car-key,.wall-key{width:10px;height:10px;background:#faab46;border:1px solid #895520;border-radius:3px}.wall-key{background:#3f5759;border-color:#3f5759}
.playback{border-top:1px solid #e4ebeb;flex-wrap:wrap;gap:8px}.playback button.play{color:#fff;background:#17665e;border-color:#17665e;font-weight:700;padding-inline:14px}.speed{font-size:12px;color:var(--muted)}.speed select{min-height:30px;padding:3px}.state{margin-left:auto;font-size:12px;color:#46676a}.progress{height:3px;background:#e2ecea}.progress i{display:block;height:100%;background:#238e7a}
.stop-detail{display:flex;flex-direction:column;background:#f6f9f8}.stop-detail>img,.detail-crop{width:100%;height:auto;aspect-ratio:1.8;object-fit:cover;display:block;background:#e2e9e6}.detail-content{padding:16px;display:flex;flex-direction:column;flex:1}.photo-source,.provenance,.stop-list h3 small{font-size:12px;color:var(--muted)}.detail-content h3{display:flex;align-items:baseline;gap:10px;font-size:22px;margin:6px 0 8px}.detail-content h3 span,.stop-list button span{font-variant-numeric:tabular-nums;color:#20756a}.detail-content h3 span{font-size:14px}.inspection{font-size:14px;line-height:1.65}.detail-content dl{border-top:1px solid var(--line);margin:16px 0;padding-top:8px}.detail-content dl div{display:flex;gap:10px;justify-content:space-between;font-size:12px;line-height:1.6;margin:5px 0}.detail-content dt{color:var(--muted)}.detail-content dd{text-align:right}.portal{margin-top:auto;align-self:flex-start;background:#fff;border:1px solid #a6c7c1;color:#1c6359;border-radius:6px;padding:7px 12px}
.stop-list{padding:16px 18px 0}.stop-list h3 small{margin-left:4px;font-weight:400}.stop-list>div{display:flex;flex-wrap:wrap;gap:6px;margin-top:9px}.stop-list button{background:#fff;border:1px solid var(--line);color:#274950;border-radius:6px;padding:7px 10px;font-size:13px}.stop-list button span{margin-right:5px;font-size:11px}.stop-list button[aria-pressed=true]{border-color:#397d70;background:#e7f3ef;font-weight:700}.patrol .provenance{padding:12px 18px 17px;line-height:1.6}
@media(max-width:900px){.patrol-layout{grid-template-columns:minmax(0,1.8fr) minmax(190px,1fr);gap:10px;padding:12px 12px 0}.detail-content{padding:12px}}
@media(max-width:700px){.patrol-head{align-items:flex-start;flex-direction:column;padding:14px}.patrol-head h2{font-size:20px}.layer-switch{align-self:stretch}.layer-switch button{flex:1;font-size:13px;padding:6px}.patrol-layout{display:flex;flex-direction:column;padding:10px 9px 0}.atlas{height:auto;aspect-ratio:1.3}.stop-detail{display:grid;grid-template-columns:100px minmax(0,1fr)}.stop-detail>img,.detail-crop{height:100%;width:100%;min-height:116px;aspect-ratio:auto}.detail-content{padding:9px 11px}.detail-content h3{font-size:17px;margin:2px 0}.inspection{font-size:12px}.detail-content dl{display:none}.portal{font-size:12px;padding:4px 7px;margin-top:6px}.map-title h3,.stop-list h3{font-size:14px}.map-title,.map-legend,.playback{padding:7px 8px}.stop-list,.patrol .provenance{padding-inline:10px}.stop-label:not(.chosen){display:none}.stop-list button{padding:6px 8px}.map-legend{font-size:11px}.playback{gap:6px}}
</style>
