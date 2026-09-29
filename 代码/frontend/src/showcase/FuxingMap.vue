<script setup>
import { ref } from 'vue'
defineProps({ selected: { type: String, default: 'east' }, people: { type: Number, default: 4280 }, mode: { type: String, default: 'overview' }, progress: { type: Number, default: 0 } })
const emit = defineEmits(['select'])
const zoom = ref(1)
const heat = ref(true)
const nodes = [ { id: 'stage', x: 460, y: 146, name: '主舞台', sub: 'FAC-01 · 演出区域', color: '#5266a1' }, { id: 'east', x: 581, y: 262, name: '东侧主通道', sub: 'PASS-E · 待研判', color: '#e27438' }, { id: 'north', x: 432, y: 67, name: '北侧备用通道', sub: 'PASS-N · 可核查', color: '#279788' }, { id: 'medical', x: 295, y: 259, name: '医疗保障点', sub: 'RES-M · 2组人员', color: '#279788' }, { id: 'west', x: 243, y: 171, name: '西侧出入口', sub: 'PASS-W · 正常', color: '#279788' } ]
const dots = Array.from({ length: 74 }, (_, i) => ({ x: 337 + ((i * 47) % 194), y: 151 + ((i * 31) % 102), r: 1.7 + i % 3 * .4 }))
</script>
<template>
  <div class="island-map">
    <div class="map-caption"><span class="map-live"></span>船台公园 · 场景孪生<span class="map-sample">教学空间示意</span></div>
    <svg viewBox="0 0 850 390" role="img" aria-label="复兴岛船台公园教学场景示意图，可选择通道、舞台和医疗点">
      <defs>
        <pattern id="map-grid" width="34" height="34" patternUnits="userSpaceOnUse"><path d="M 34 0 L 0 0 0 34" fill="none" stroke="#abc7c8" stroke-width=".5" opacity=".35" /></pattern>
        <linearGradient id="island-fill" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#f3f6ed"/><stop offset="1" stop-color="#e5ebdd"/></linearGradient>
        <radialGradient id="heat-fill"><stop stop-color="#ec9853" stop-opacity=".5"/><stop offset="1" stop-color="#ec9853" stop-opacity="0"/></radialGradient>
        <filter id="map-shadow"><feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#57878a" flood-opacity=".16"/></filter>
      </defs>
      <rect width="850" height="390" fill="#dcebee"/><rect width="850" height="390" fill="url(#map-grid)"/>
      <g :transform="`translate(${425*(1-zoom)} ${195*(1-zoom)}) scale(${zoom})`">
        <path d="M-10 24L174 0 192 59 172 100 149 180 112 216 107 295 72 343 63 400H-10Z" fill="#e9eeea" stroke="#c6d8d2"/>
        <path d="M695-20 850-20 870 420 684 420 724 312 703 243 734 153 702 73Z" fill="#e9eeea" stroke="#c6d8d2"/>
        <g fill="none" stroke="#d2ddda" stroke-width="12"><path d="M45 5L101 52 69 137 44 241 5 282"/><path d="M783-15 763 87 795 184 763 281 814 405"/></g>
        <path d="M422 31C468 24 509 63 542 103L609 205Q658 270 607 309L462 358Q377 378 302 337L235 282Q194 237 232 180L297 111 363 68Z" fill="url(#island-fill)" stroke="#b3c6b4" stroke-width="2" filter="url(#map-shadow)"/>
        <path d="M422 48L480 103 548 207 589 274 459 334 324 313 259 257 265 206 319 134 382 91Z" fill="none" stroke="#fff" stroke-width="17"/>
        <path d="M422 48L480 103 548 207 589 274 459 334 324 313 259 257 265 206 319 134 382 91Z" fill="none" stroke="#cfd6c9" stroke-width="1" stroke-dasharray="5 4"/>
        <path d="M269 217L535 225M335 118L422 310M451 110L326 308" fill="none" stroke="#fbfcf8" stroke-width="12"/>
        <g fill="#d0dec9" opacity=".9"><path d="M307 149L347 126 369 163 335 188Z"/><path d="M297 278L344 257 374 299 332 303Z"/><path d="M441 272L514 250 539 287 457 318Z"/><path d="M503 141L535 185 502 199 479 159Z"/></g>
        <g fill="#b8cdb0"><circle v-for="i in 15" :key="i" :cx="297+(i*51)%252" :cy="285+(i*7)%33" :r="4+i%3"/></g>
        <path d="M382 144L461 112 493 153 410 185Z" fill="#c2cddd" stroke="#a0afc4"/><path d="M401 153L462 127 480 150 419 175Z" fill="#6d7f99"/>
        <path d="M349 180L413 157 495 210 431 259 354 235Z" fill="#e8e4d6" stroke="#d8d2bf"/>
        <ellipse v-if="heat" cx="493" cy="233" rx="92" ry="63" fill="url(#heat-fill)"/>
        <g fill="#c87638" :opacity=".72 - progress*.005"><circle v-for="(d,i) in dots" :key="i" :cx="d.x" :cy="d.y" :r="d.r"/></g>
        <path d="M535 233L575 260" fill="none" stroke="#e67736" stroke-width="7" stroke-linecap="round" stroke-dasharray="2 10"/>
        <path d="M417 212L347 190 326 155 378 98 432 67" fill="none" stroke="#39998b" stroke-width="3" stroke-dasharray="7 6" :class="{ 'route-running': mode === 'simulation' }"/>
        <text x="453" y="298" font-size="13" fill="#7b8e7f" text-anchor="middle" letter-spacing="3">船 台 公 园</text>
        <text x="167" y="268" transform="rotate(-63 167 268)" font-size="14" letter-spacing="7" fill="#8baeb7">复 兴 岛 运 河</text>
        <text x="679" y="174" transform="rotate(72 679 174)" font-size="18" letter-spacing="8" fill="#8baeb7">黄 浦 江</text>
        <g v-for="node in nodes" :key="node.id" role="button" tabindex="0" :aria-label="`查看${node.name}`" @click="emit('select',node.id)" @keydown.enter="emit('select',node.id)" @keydown.space.prevent="emit('select',node.id)" style="cursor:pointer">
          <circle v-if="selected===node.id" :cx="node.x" :cy="node.y" r="21" :fill="node.color" opacity=".12"/>
          <circle :cx="node.x" :cy="node.y" r="9" :fill="node.color" stroke="white" stroke-width="3"/>
          <rect :x="node.x+15" :y="node.y-20" width="130" height="45" rx="5" fill="white" stroke="#dce2de"/>
          <text :x="node.x+26" :y="node.y-2" font-size="12.5" fill="#273e49" font-weight="600">{{node.name}}</text>
          <text :x="node.x+26" :y="node.y+15" font-size="10" fill="#79868b">{{node.sub}}</text>
        </g>
      </g>
      <g transform="translate(790 324)"><path d="M0 20V-13L-5-4M0-13 5-4" fill="none" stroke="#65838b" stroke-width="1.5"/><text x="0" y="-20" text-anchor="middle" font-size="11" fill="#65838b">N</text></g>
    </svg>
    <div class="map-controls"><button @click="zoom=Math.min(1.4,zoom+.1)" aria-label="放大地图">＋</button><button @click="zoom=Math.max(.8,zoom-.1)" aria-label="缩小地图">−</button><button @click="zoom=1" aria-label="复位地图">⌖</button></div>
    <div class="map-legend"><span><i style="background:#279788"></i>正常对象</span><span><i style="background:#e27438"></i>待处置事件</span><button @click="heat=!heat" :class="{on:heat}">{{heat?'◉':'○'}} 人群分布</button><span class="scale">└────┘ 100m · 示意</span></div>
  </div>
</template>
<style scoped>
.island-map{position:relative;overflow:hidden;border-radius:0 0 10px 10px;background:#dcebee;min-height:340px}.island-map svg{display:block;width:100%;height:100%;min-height:360px;max-height:480px}.map-caption{position:absolute;top:18px;left:20px;display:flex;align-items:center;gap:8px;z-index:1;background:#ffffffeb;padding:9px 12px;border:1px solid #dce4e5;border-radius:6px;font-size:13px;font-weight:600;color:#304d59}.map-live{width:6px;height:6px;background:#299788;border-radius:50%}.map-sample{font-size:11px;font-weight:400;color:#75878e;border-left:1px solid #dce4e5;padding-left:10px;margin-left:3px}.map-controls{position:absolute;right:16px;top:18px;display:flex;flex-direction:column;border:1px solid #d3dede;border-radius:6px;overflow:hidden;box-shadow:0 2px 8px #274e5410}.map-controls button{border:0;border-bottom:1px solid #edf0ef;background:white;width:32px;height:31px;cursor:pointer;font-size:19px;color:#526b74}.map-legend{display:flex;align-items:center;gap:18px;padding:10px 18px;background:#f8fcfcdd;font-size:12px;color:#668087;position:absolute;bottom:0;width:100%;border-top:1px solid #d8e4e5}.map-legend span{display:flex;align-items:center;gap:6px}.map-legend i{width:6px;height:6px;border-radius:50%}.map-legend button{border:0;background:transparent;color:#668087;font:inherit;cursor:pointer}.map-legend .on{color:#a6632d}.scale{margin-left:auto}.route-running{animation:flow 2s linear infinite}@keyframes flow{to{stroke-dashoffset:-26}}@media(max-width:600px){.map-sample,.scale{display:none}.island-map svg{min-height:290px}}
</style>
