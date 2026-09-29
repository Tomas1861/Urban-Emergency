<script setup>
import XiaozhiMark from '../components/XiaozhiMark.vue'
import {ref, computed, onMounted, onUnmounted} from 'vue'
// Capability illustration; animation is not live operational telemetry.
const angle=ref(0), paused=ref(false), reduced=ref(false)
const points=Array.from({length:110},(_,i)=>{
  const y=1-2*(i+.5)/110, r=Math.sqrt(1-y*y), a=i*2.399963
  return {x:Math.cos(a)*r,y,z:Math.sin(a)*r}
})
const links=points.flatMap((a,i)=>points.slice(i+1).flatMap((b,j)=>
  Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z)<.38?[{from:i,to:i+j+1,key:i+'-'+j}]:[]))
const nodes=computed(()=>points.map(p=>{
  const x=p.x*Math.cos(angle.value)+p.z*Math.sin(angle.value)
  const z=-p.x*Math.sin(angle.value)+p.z*Math.cos(angle.value)
  return {x:300+x*142,y:230+p.y*142,z}
}))
const edges=computed(()=>links.map(l=>({...l,a:nodes.value[l.from],b:nodes.value[l.to]})))
let frame=0,last=0,media
function tick(time){
  if(time-last>32){
    if(last&&!paused.value&&!reduced.value&&!document.hidden)angle.value+=Math.min(time-last,65)*.00022
    last=time
  }
  frame=requestAnimationFrame(tick)
}
function preference(){reduced.value=media.matches}
onMounted(()=>{media=matchMedia('(prefers-reduced-motion: reduce)');preference();media.addEventListener('change',preference);frame=requestAnimationFrame(tick)})
onUnmounted(()=>{cancelAnimationFrame(frame);media?.removeEventListener('change',preference)})
</script>
<template>
<section class="fx-login-story fx-brain-story" :class="{'brain-paused':paused||reduced}">
  <div class="brain-brand"><div class="fx-wordmark"><XiaozhiMark :size="40"/><b>复兴小智<small>FUXING ISLAND INTELLIGENCE</small></b></div><span class="brain-brand-tag">量子城市 · 复兴岛</span></div>
  <div class="brain-heading"><div class="brain-kicker"><span></span> FUXING ISLAND · EMERGENCY INTELLIGENCE</div><h1>汇聚一座岛的智慧<br/><em>守护每一刻的从容</em></h1><p>以复兴小智连接感知、研判与行动。<br/>让人机协同，从一份依据到每一个岗位。</p></div>
  <div class="brain-scene">
    <div class="brain-horizon" aria-hidden="true"></div>
    <div class="brain-aura" aria-hidden="true"></div>
    <svg class="brain-network" viewBox="0 0 600 470" role="img" aria-label="复兴小智智能核心，连接现场感知、风险研判、岗位协同和经验学习">
      <defs><radialGradient id="brain-fill"><stop stop-color="#173f79" stop-opacity=".35"/><stop offset=".75" stop-color="#168aae" stop-opacity=".09"/><stop offset="1" stop-color="#66ece9" stop-opacity=".32"/></radialGradient><linearGradient id="brain-ring"><stop stop-color="#36dddf" stop-opacity=".1"/><stop offset=".5" stop-color="#83f5ef"/><stop offset="1" stop-color="#5379ff" stop-opacity=".2"/></linearGradient><filter id="brain-glow"><feGaussianBlur stdDeviation="3"/></filter></defs>
      <g class="brain-orbit-rings" fill="none" stroke="url(#brain-ring)"><ellipse cx="300" cy="230" rx="242" ry="87" transform="rotate(-20 300 230)"/><ellipse cx="300" cy="230" rx="205" ry="112" transform="rotate(34 300 230)" opacity=".45"/><circle cx="300" cy="230" r="169" stroke-dasharray="2 12" opacity=".5"/></g>
      <path d="M90 165 L165 165 M435 149 L510 149 M80 327 L170 290 M430 290 L518 325" fill="none" stroke="#5de0df" opacity=".3"/>
      <g transform="translate(300 230) scale(1.16) translate(-300 -230)"><circle cx="300" cy="230" r="144" fill="url(#brain-fill)" stroke="#8be9ef" stroke-opacity=".35"/>
      <g class="brain-mesh"><line v-for="edge in edges" :key="edge.key" :x1="edge.a.x" :y1="edge.a.y" :x2="edge.b.x" :y2="edge.b.y" stroke="#75dfea" :opacity=".09+(edge.a.z+1)*.13"/><circle v-for="(node,i) in nodes" :key="i" :cx="node.x" :cy="node.y" :r="node.z>0?2.2:1.1" fill="#adffff" :opacity=".25+(node.z+1)*.3"/></g>
      </g>
      <g class="brain-energy-rings" fill="none" stroke-linecap="round"><circle cx="300" cy="230" r="177" stroke="#88f6e3" stroke-width="2" stroke-dasharray="180 110 35 140 80 567"/><circle cx="300" cy="230" r="189" stroke="#8ca5ff" stroke-width="1.3" stroke-dasharray="60 240 130 757" opacity=".7"/></g>
      <ellipse cx="300" cy="416" rx="153" ry="15" fill="#3b9ec6" opacity=".14" filter="url(#brain-glow)"/>
      <g fill="none" stroke="#58d6ec" opacity=".25"><ellipse cx="300" cy="411" rx="138" ry="15"/><ellipse cx="300" cy="411" rx="113" ry="10"/><path d="M300 374 V401" stroke-dasharray="2 5"/></g>
      <circle v-if="!paused&&!reduced" class="brain-traveller" r="4" fill="#bcfff7"><animateMotion dur="12s" repeatCount="indefinite" path="M72 310 C-4 206 448 52 528 150 C604 254 152 408 72 310"/></circle>
      <g v-if="!paused&&!reduced" class="brain-signals" fill="none" stroke="#7dffe8" stroke-width="2" stroke-linecap="round">
        <path d="M90 165 L178 165 L235 206" pathLength="100"/>
        <path d="M355 205 L429 149 L510 149" pathLength="100"/>
        <path d="M80 327 L170 290 L240 267" pathLength="100"/>
        <path d="M360 270 L430 290 L518 325" pathLength="100"/>
      </g>
      <g v-if="!paused&&!reduced" fill="none" stroke="#68e5e7" class="brain-waves"><circle cx="300" cy="230" r="146"/><circle cx="300" cy="230" r="146"/></g>
    </svg>
    <div class="brain-core-halo" aria-hidden="true"></div>
    <div class="brain-core"><span>FUXING INTELLIGENCE</span><XiaozhiMark :size="96"/><strong>复兴小智</strong><small>感知 · 思考 · 协同</small></div>
    <div class="brain-node brain-node-one"><span>01 / PERCEPTION</span><b>现场感知</b><small>汇集信息 · 保留依据</small></div>
    <div class="brain-node brain-node-two"><span>02 / REASONING</span><b>风险研判</b><small>辅助编制 · 人工核对</small></div>
    <div class="brain-node brain-node-three"><span>03 / ACTION</span><b>岗位协同</b><small>按责接力 · 执行留痕</small></div>
    <div class="brain-node brain-node-four"><span>04 / LEARNING</span><b>经验学习</b><small>审核沉淀 · 按需复用</small></div>
  </div>
  <button class="brain-motion-control" type="button" :disabled="reduced" :aria-pressed="paused" @click="paused=!paused">{{reduced?'已跟随系统减少动态':paused?'▷ 播放智能核心动效':'Ⅱ 暂停动效'}}</button>
  <footer class="brain-footer"><div><span>01 / PREPARE</span><b>事前筹备</b></div><div><span>02 / RESPOND</span><b>事中处置</b></div><div><span>03 / REFLECT</span><b>事后复盘</b></div><small>智能协同示意</small></footer>
</section>
</template>
<style scoped>
.fx-brain-story{position:relative;min-height:100svh;padding:40px 6vw 30px;display:flex;flex-direction:column;overflow:hidden;background:transparent;color:#eaf9ff;isolation:isolate}
.brain-brand{display:flex;justify-content:space-between;align-items:center;gap:20px}.brain-brand .fx-wordmark{font-size:25px;letter-spacing:3px}.brain-brand .fx-wordmark small{font-size:8px;letter-spacing:2.5px;color:#88b9c7}.brain-brand-tag{color:#99c2cb;font-size:11px;letter-spacing:2px;white-space:nowrap}
.brain-heading{margin-top:clamp(35px,6vh,74px);position:relative;z-index:2}.brain-kicker{font-size:9px;letter-spacing:2px;color:#8acbcd;display:flex;align-items:center;gap:12px;margin-bottom:22px}.brain-kicker span{width:20px;height:1px;background:#8be9d8}.fx-brain-story h1{font-size:clamp(32px,3.25vw,58px);font-weight:500;letter-spacing:2px;line-height:1.42;margin:0 0 19px;white-space:nowrap}.fx-brain-story h1 em{font-style:normal;background:linear-gradient(100deg,#b9f7dc,#75dacf 55%,#8ebfeb);background-clip:text;-webkit-text-fill-color:transparent}.brain-heading p{font-size:13px;letter-spacing:1px;line-height:1.9;color:#91b3c2;margin:0}
.brain-scene{position:relative;align-self:center;width:calc(100% + 80px);max-width:760px;aspect-ratio:600/470;margin:-38px -40px -44px}.brain-network{position:absolute;inset:0;width:100%;height:100%;overflow:visible;filter:drop-shadow(0 0 14px #32b4ba35)}.brain-aura{position:absolute;inset:17% 12% 13%;border-radius:50%;background:radial-gradient(ellipse,#216d8666,transparent 70%);filter:blur(25px);animation:brain-breathe 8s ease-in-out infinite}.brain-horizon{position:absolute;bottom:12%;left:7%;right:7%;height:1px;background:linear-gradient(90deg,transparent,#77d3d970,transparent)}
.brain-core{position:absolute;top:49%;left:50%;transform:translate(-50%,-50%);display:flex;flex-direction:column;align-items:center;padding:26px;background:radial-gradient(ellipse,#082a3ff0 15%,#082a3f00 70%);white-space:nowrap;text-shadow:0 3px 18px #00121f}.brain-core>span{font-size:8px;color:#8dc7d5;letter-spacing:2px;margin-bottom:13px}.brain-core strong{font-weight:500;font-size:33px;letter-spacing:5px;margin:12px 0 6px 5px}.brain-core small{font-size:9px;letter-spacing:3px;color:#99cfda}.brain-core :deep(.xiaozhi-mark){background:linear-gradient(145deg,#33817e99,#103b5080);box-shadow:inset 0 0 0 1px #a2f5df70,0 0 32px #5af9d533;color:#b2f4db}
.brain-node{position:absolute;padding:8px 0 8px 12px;border-left:1px solid #6ecfc467;background:linear-gradient(90deg,#062239d9,transparent)}.brain-node span{display:block;font-size:7px;letter-spacing:1.3px;color:#80bcca;margin-bottom:5px}.brain-node b{display:block;font-size:13px;letter-spacing:3px;font-weight:500}.brain-node small{display:block;font-size:9px;color:#8dabbc;margin-top:5px}.brain-node-one{left:4%;top:25%}.brain-node-two{right:3%;top:23%}.brain-node-three{left:3%;top:66%}.brain-node-four{right:3%;top:65%}
.brain-footer{margin-top:auto;display:flex;align-items:end;gap:40px;border-top:1px solid #6fb4bb26;padding-top:20px;position:relative}.brain-footer div{display:flex;flex-direction:column;gap:7px}.brain-footer span{font-size:8px;color:#7296a7;letter-spacing:1.6px}.brain-footer b{font-size:12px;font-weight:500;letter-spacing:2px;color:#bad5df}.brain-footer small{font-size:9px;color:#789eae;margin-left:auto;white-space:nowrap}.fx .brain-motion-control{align-self:flex-end;position:relative;z-index:3;background:transparent;border:0;border-radius:3px;padding:9px 0;color:#9bbbbf;font-size:10px;min-height:34px}.fx .brain-motion-control:hover{background:transparent;color:#dcfff4}.fx .brain-motion-control:focus-visible{outline:2px solid #a7f1dd;outline-offset:4px}
.brain-orbit-rings{transform-origin:300px 230px;animation:orbit 42s linear infinite}.brain-signals path{stroke-dasharray:10 90;animation:signal 4s linear infinite;filter:drop-shadow(0 0 4px #81ffeb)}.brain-signals path:nth-child(2){animation-delay:-1s}.brain-signals path:nth-child(3){animation-delay:-2s}.brain-signals path:nth-child(4){animation-delay:-3s}.brain-waves circle{transform-origin:300px 230px;animation:wave 6s ease-out infinite}.brain-waves circle:nth-child(2){animation-delay:-3s}.brain-paused *{animation-play-state:paused!important}
@keyframes orbit{to{transform:rotate(360deg)}}@keyframes signal{from{stroke-dashoffset:100;opacity:0}20%,80%{opacity:1}to{stroke-dashoffset:0;opacity:0}}@keyframes wave{from{transform:scale(.97);opacity:0}20%{opacity:.3}to{transform:scale(1.3);opacity:0}}@keyframes brain-breathe{50%{opacity:.5}}
@media(min-width:1101px) and (min-height:801px) and (max-height:1000px){.brain-heading{margin-top:40px}.brain-scene{max-width:660px;margin:-48px auto -65px}}
@media(min-width:1101px) and (max-height:800px){.fx-brain-story{padding-top:28px;padding-bottom:22px}.brain-heading{margin-top:30px}.fx-brain-story h1{font-size:38px}.brain-scene{max-width:580px;margin:-48px auto -75px}.brain-core strong{font-size:25px}.brain-core :deep(.xiaozhi-mark){width:76px!important;height:76px!important}.brain-footer{padding-top:14px}}
@media(max-width:1100px) and (min-width:761px){.fx-brain-story{padding:32px 30px;min-height:100svh}.brain-brand-tag{display:none}.brain-heading{margin-top:65px}.fx-brain-story h1{font-size:30px}.brain-kicker{font-size:7px;letter-spacing:1px}.brain-scene{width:calc(100% + 40px);margin:0 -20px}.brain-node small{display:none}.brain-node{padding:7px}.brain-node b{font-size:11px}.brain-core strong{font-size:23px}.brain-footer{gap:20px}.brain-footer small{display:none}}
@media(max-width:760px){.fx-brain-story{padding:26px 26px 0;min-height:auto}.brain-brand .fx-wordmark{font-size:21px}.brain-brand-tag{font-size:9px;letter-spacing:0}.brain-heading{margin-top:34px}.brain-kicker{font-size:7px;letter-spacing:1.3px;margin-bottom:15px}.fx-brain-story h1{font-size:29px;letter-spacing:1px;line-height:1.4;margin-bottom:12px}.fx-brain-story h1 br{display:initial}.brain-heading p{font-size:11px}.brain-scene{max-width:360px;width:100%;margin:-14px auto -30px}.brain-node{display:none}.brain-core strong{font-size:24px}.brain-core>span{font-size:6px;margin-bottom:8px}.brain-core :deep(.xiaozhi-mark){width:60px!important;height:60px!important}.brain-core small{font-size:8px}.brain-footer{display:none}.fx .brain-motion-control{font-size:9px;padding:3px 0;min-height:24px}}
@media(prefers-reduced-motion:reduce){.brain-orbit-rings,.brain-aura{animation:none}.brain-signals,.brain-waves,.brain-traveller{display:none}}
/* Luminous shell emphasizes the existing system mark, without changing its identity. */
.brain-core-halo{position:absolute;left:50%;top:49%;width:55%;aspect-ratio:1;border-radius:50%;transform:translate(-50%,-50%);background:conic-gradient(from 30deg,transparent 5%,#69efd930 22%,transparent 42%,#8a89ff38 64%,transparent 82%);filter:blur(12px);box-shadow:0 0 38px #51d4d121,inset 0 0 35px #7bdde322;pointer-events:none;animation:core-light 8s ease-in-out infinite}
.brain-core :deep(.xiaozhi-mark){border-radius:30%;background:linear-gradient(140deg,#63ceb447,#236f7e55 50%,#7474de35);box-shadow:inset 0 0 0 1px #b7ffe4a0,inset 0 0 22px #9be6ee20,0 0 35px #5af9d542,0 12px 40px #0003}.brain-core :deep(.xiaozhi-mark svg){width:66%;height:66%;filter:drop-shadow(0 0 7px #a6ffe866)}
.brain-energy-rings{transform-origin:300px 230px;animation:orbit 24s linear infinite reverse;filter:drop-shadow(0 0 5px #79eddb70)}
@keyframes core-light{50%{opacity:.55;filter:blur(18px)}}
@media(max-width:1100px) and (min-width:761px){.brain-core :deep(.xiaozhi-mark){width:68px!important;height:68px!important}}
@media(prefers-reduced-motion:reduce){.brain-energy-rings,.brain-core-halo{animation:none}}
</style>
