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
  <div class="brain-brand"><div class="fx-wordmark"><XiaozhiMark :size="40"/><b>复兴小智<small>FUXING ISLAND INTELLIGENCE</small></b></div><span class="brain-brand-tag">复兴岛 · 智能协同</span></div>
  <div class="brain-heading"><div class="brain-kicker"><span></span> 城市有感知 · 行动有智慧</div><h1>一座岛的智慧，<br/><em>每一个岗位的力量。</em></h1><p>以智能连接现场、决策与行动，<br/>让每一份守护，有据可循、协同有序。</p></div>
  <div class="brain-scene">
    <div class="brain-horizon" aria-hidden="true"></div>
    <div class="brain-aura" aria-hidden="true"></div>
    <svg class="brain-network" viewBox="0 0 600 470" role="img" aria-label="复兴小智智能核心，连接现场感知、风险研判、岗位协同和经验学习">
      <defs><radialGradient id="brain-fill"><stop stop-color="#173f79" stop-opacity=".35"/><stop offset=".75" stop-color="#168aae" stop-opacity=".09"/><stop offset="1" stop-color="#66ece9" stop-opacity=".32"/></radialGradient><linearGradient id="brain-ring"><stop stop-color="#36dddf" stop-opacity=".1"/><stop offset=".5" stop-color="#83f5ef"/><stop offset="1" stop-color="#5379ff" stop-opacity=".2"/></linearGradient><filter id="brain-glow"><feGaussianBlur stdDeviation="3"/></filter></defs>
      <g class="brain-orbit-rings" fill="none" stroke="url(#brain-ring)"><ellipse cx="300" cy="230" rx="242" ry="87" transform="rotate(-20 300 230)"/><ellipse cx="300" cy="230" rx="205" ry="112" transform="rotate(34 300 230)" opacity=".45"/><circle cx="300" cy="230" r="169" stroke-dasharray="2 12" opacity=".5"/></g>
      <path d="M90 165 L165 165 M435 149 L510 149 M80 327 L170 290 M430 290 L518 325" fill="none" stroke="#5de0df" opacity=".3"/>
      <circle cx="300" cy="230" r="144" fill="url(#brain-fill)" stroke="#8be9ef" stroke-opacity=".35"/>
      <g class="brain-mesh"><line v-for="edge in edges" :key="edge.key" :x1="edge.a.x" :y1="edge.a.y" :x2="edge.b.x" :y2="edge.b.y" stroke="#75dfea" :opacity=".09+(edge.a.z+1)*.13"/><circle v-for="(node,i) in nodes" :key="i" :cx="node.x" :cy="node.y" :r="node.z>0?2.2:1.1" fill="#adffff" :opacity=".25+(node.z+1)*.3"/></g>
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
    <div class="brain-core"><span>FUXING</span><strong>小智</strong><small>智能协同核心</small></div>
    <div class="brain-node brain-node-one"><span>01 / PERCEPTION</span><b>现场感知</b><small>汇集信息 · 保留依据</small></div>
    <div class="brain-node brain-node-two"><span>02 / REASONING</span><b>风险研判</b><small>辅助编制 · 人工核对</small></div>
    <div class="brain-node brain-node-three"><span>03 / ACTION</span><b>岗位协同</b><small>按责接力 · 执行留痕</small></div>
    <div class="brain-node brain-node-four"><span>04 / LEARNING</span><b>经验学习</b><small>审核沉淀 · 按需复用</small></div>
  </div>
  <button class="brain-motion-control" type="button" :disabled="reduced" :aria-pressed="paused" @click="paused=!paused">{{reduced?'已跟随系统减少动态':paused?'▷ 播放智能核心动效':'Ⅱ 暂停动效'}}</button>
  <footer class="brain-footer"><span>量子城市 · 复兴岛应急管理协同平台</span><span>人机协同 · 人工负责</span></footer>
</section>
</template>
<style>
.fx-login{grid-template-columns:minmax(0,1.35fr) minmax(380px,1fr)}
.fx-brain-story{padding:34px 7% 25px;min-height:100svh;display:flex;flex-direction:column;background:radial-gradient(ellipse at 50% 58%,#123951 0,transparent 53%),radial-gradient(ellipse at 95% 5%,#162548 0,transparent 45%),#061320;isolation:isolate}
.fx-brain-story:before{content:'';position:absolute;inset:0;z-index:-1;background-image:radial-gradient(#85d9e044 .7px,transparent .8px);background-size:32px 32px;mask-image:linear-gradient(transparent,#0008,transparent)}
.fx-brain-story:after{content:'';position:absolute;bottom:-90px;left:-40%;width:180%;height:330px;z-index:-1;transform:perspective(300px) rotateX(60deg);background-image:linear-gradient(#3998b01c 1px,transparent 1px),linear-gradient(90deg,#3998b01c 1px,transparent 1px);background-size:45px 45px;mask-image:linear-gradient(transparent,#000)}
.brain-brand{display:flex;align-items:center;justify-content:space-between;gap:20px}.brain-brand .fx-wordmark{font-size:23px}.brain-brand .fx-mark{background:linear-gradient(145deg,#68f3e7,#1366a0);border:1px solid #82ebf488;border-radius:13px}.brain-brand .fx-wordmark small{font-size:8px;letter-spacing:2px;color:#81a9bd}.brain-brand-tag{font-size:10px;color:#8fbbca;border:1px solid #40718366;padding:5px 10px;border-radius:30px;white-space:nowrap}
.brain-heading{margin-top:clamp(32px,6vh,72px);position:relative;z-index:2}.brain-kicker{font-size:10px;letter-spacing:3px;color:#8edbdc;margin-bottom:19px;display:flex;align-items:center;gap:9px}.brain-kicker span{height:5px;width:5px;background:#83f4e4;box-shadow:0 0 13px #49dfda}.fx-brain-story h1{font-size:clamp(28px,3.1vw,47px);font-weight:600;line-height:1.45;letter-spacing:1px;margin-bottom:16px}.fx-brain-story h1 em{font-style:normal;background:linear-gradient(100deg,#aefff1,#63b9f0);background-clip:text;-webkit-text-fill-color:transparent}.brain-heading p{font-size:13px;line-height:1.9;color:#91afbf;letter-spacing:.8px;margin-bottom:0}
.brain-scene{position:relative;width:calc(100% + 55px);max-width:650px;aspect-ratio:600/470;align-self:center;margin:-8px -28px -4px}.brain-network{position:absolute;inset:0;width:100%;height:100%;overflow:visible}.brain-aura{position:absolute;inset:18% 24% 20%;border-radius:50%;background:#31afd8;filter:blur(65px);opacity:.12;animation:brain-breathe 6s ease-in-out infinite}.brain-core{position:absolute;left:50%;top:49%;transform:translate(-50%,-50%);text-align:center;display:flex;flex-direction:column;align-items:center;text-shadow:0 2px 18px #001c36;background:radial-gradient(ellipse,#0a253de8 20%,#0a253d00 70%);padding:24px 32px;white-space:nowrap}.brain-core>span{font-size:8px;letter-spacing:5px;color:#98e0ed}.brain-core strong{font-size:37px;letter-spacing:7px;font-weight:500;margin:4px 0 0 7px;color:#eeffff}.brain-core small{font-size:9px;letter-spacing:3px;color:#8fc3d4}.brain-node{position:absolute;padding:10px 12px;background:linear-gradient(120deg,#102b40e8,#0b2538b8);border:1px solid #41849b66;border-radius:5px;box-shadow:0 10px 30px #0002;backdrop-filter:blur(12px);min-width:118px}.brain-node>span{display:block;font-size:7px;letter-spacing:1px;color:#60b9cc;margin-bottom:3px}.brain-node b{font-size:13px;font-weight:500;letter-spacing:2px;display:block;color:#d6f8ff}.brain-node small{font-size:9px;color:#86aabb;display:block;margin-top:4px}.brain-node-one{left:0;top:26%}.brain-node-two{right:0;top:21%}.brain-node-three{left:1%;top:65%}.brain-node-four{right:0;top:65%}.brain-footer{display:flex;justify-content:space-between;gap:12px;border-top:1px solid #36647755;padding-top:18px;margin-top:auto;color:#789cac;font-size:9px;letter-spacing:.6px}.brain-footer span:last-child{color:#7dbcbf}.brain-mesh{animation:brain-breathe 7s ease-in-out infinite}.fx-login-panel{background:radial-gradient(ellipse at 0 0,#e3f0f2,transparent 55%),#f7f9fb}
@keyframes brain-breathe{0%,100%{opacity:.65}50%{opacity:1}}
@media(min-width:761px) and (max-height:820px){.fx-brain-story{padding-top:25px;padding-bottom:18px}.brain-heading{margin-top:28px}.fx-brain-story h1{font-size:34px;line-height:1.35;margin-bottom:12px}.brain-kicker{margin-bottom:12px}.brain-scene{width:min(100%,480px);margin:-3px auto -12px}.brain-heading p{font-size:12px}.brain-footer{padding-top:12px}}
@media(min-width:1500px){.brain-scene{max-width:690px}.brain-heading{margin-top:65px}}
@media(max-width:1050px) and (min-width:761px){.fx-login{grid-template-columns:minmax(0,1.1fr) minmax(340px,1fr)}.fx-brain-story{padding:30px 30px 22px}.brain-brand-tag{display:none}.brain-node{min-width:100px;padding:7px}.brain-node small{font-size:8px}.brain-heading p{font-size:12px}}
@media(max-width:760px){.fx-login{grid-template-columns:1fr}.fx-brain-story{min-height:auto;padding:25px 26px 20px}.brain-brand-tag{font-size:8px}.brain-heading{margin-top:30px}.fx-brain-story h1{font-size:30px;margin:0 0 12px}.fx-brain-story h1 br{display:initial}.brain-heading p{font-size:12px}.brain-scene{max-width:400px;margin:-10px 0 -10px;width:100%}.brain-node{padding:7px;min-width:100px}.brain-node small{font-size:8px}.brain-core strong{font-size:29px}.brain-core small{font-size:8px}.brain-footer{font-size:8px}.fx-login-panel{padding:35px 26px}}
@media(prefers-reduced-motion:reduce){.brain-aura,.brain-mesh{animation:none}.brain-traveller{display:none}}

.brain-orbit-rings{transform-origin:300px 230px;animation:brain-orbit-turn 36s linear infinite}
.brain-signals path{stroke-dasharray:10 90;animation:brain-flow 3.8s linear infinite;filter:drop-shadow(0 0 4px #70fff2)}
.brain-signals path:nth-child(2){animation-delay:-.95s}.brain-signals path:nth-child(3){animation-delay:-1.9s}.brain-signals path:nth-child(4){animation-delay:-2.85s}
.brain-waves circle{transform-origin:300px 230px;animation:brain-wave 5s ease-out infinite}.brain-waves circle:nth-child(2){animation-delay:-2.5s}
.brain-node{animation:brain-node-light 8s ease-in-out infinite}.brain-node-two{animation-delay:-6s}.brain-node-three{animation-delay:-4s}.brain-node-four{animation-delay:-2s}
.fx .brain-motion-control{align-self:flex-end;background:transparent;border:0;color:#89b4c7;font-size:9px;padding:2px 0 9px;min-height:28px;letter-spacing:.6px}.fx .brain-motion-control:hover{background:transparent;color:#c4ffff}.fx .brain-motion-control:focus-visible{outline:2px solid #70eee0;outline-offset:3px}
.brain-paused *{animation-play-state:paused!important}
@keyframes brain-orbit-turn{to{transform:rotate(360deg)}}
@keyframes brain-flow{from{stroke-dashoffset:100;opacity:0}20%,80%{opacity:1}to{stroke-dashoffset:0;opacity:0}}
@keyframes brain-wave{from{transform:scale(.97);opacity:0}20%{opacity:.35}to{transform:scale(1.33);opacity:0}}
@keyframes brain-node-light{0%,35%,100%{border-color:#41849b66;box-shadow:0 10px 30px #0002}15%{border-color:#81f4e9bb;box-shadow:0 0 22px #36dcd82b,inset 0 0 18px #36dcd812}}
/* Expansive hero composition; compact orbit annotations stay secondary. */
.fx-brain-story{background:radial-gradient(ellipse at 52% 61%,#143b68 0,#0b2037 34%,transparent 67%),radial-gradient(ellipse at 95% 0,#202849 0,transparent 50%),#050e1b}
.brain-scene{max-width:760px;width:calc(100% + 100px);margin:-35px -50px -35px}
.brain-aura{inset:21% 16% 16%;background:radial-gradient(ellipse,#38c9e4,#2766d8 55%,transparent 75%);filter:blur(48px)}
.brain-horizon{position:absolute;left:9%;right:9%;bottom:12%;height:1px;background:linear-gradient(90deg,transparent,#64b8ec,#aafff2,#64b8ec,transparent);box-shadow:0 0 25px 2px #36bcdd66;opacity:.5}
.brain-network{filter:drop-shadow(0 0 18px #2b9ac529)}
.brain-node{min-width:0;padding:9px 0 9px 13px;border:0;border-left:1px solid #7feade66;border-radius:0;background:linear-gradient(90deg,#081c3290,transparent);backdrop-filter:none;box-shadow:none!important}
.brain-node b{font-size:13px;letter-spacing:3px}.brain-node small{color:#8dacbd;font-size:9px}.brain-node>span{font-size:7px;letter-spacing:1.5px}
.brain-node-one{left:8%;top:25%}.brain-node-two{right:6%;top:23%}.brain-node-three{left:7%;top:66%}.brain-node-four{right:6%;top:66%}
.brain-core strong{font-size:46px;letter-spacing:9px}.brain-core small{letter-spacing:4px}
.brain-heading{z-index:3}.brain-heading p{color:#9eb7c8}.brain-brand-tag{border:0;letter-spacing:2px;padding-right:0}
@media(min-width:761px) and (max-height:820px){.brain-heading{margin-top:27px}.brain-scene{width:calc(100% + 64px);max-width:600px;margin:-48px -32px -58px}.brain-node-one{left:5%;top:30%}.brain-node-two{right:4%;top:27%}.brain-node-three{left:5%;top:68%}.brain-node-four{right:4%;top:68%}.brain-core strong{font-size:42px}.brain-motion-control{position:relative;z-index:3}}
@media(max-width:1050px) and (min-width:761px){.brain-scene{width:calc(100% + 42px);margin:-12px -21px -15px}.brain-node small{display:none}.brain-node-one,.brain-node-three{left:2%}.brain-node-two,.brain-node-four{right:2%}.brain-core strong{font-size:36px}}
@media(max-width:760px){.brain-scene{width:calc(100% + 42px);max-width:480px;margin:-14px -21px -10px}.brain-node{padding:7px}.brain-node-one,.brain-node-three{left:2%}.brain-node-two,.brain-node-four{right:2%}.brain-node small{display:none}.brain-node b{font-size:11px}.brain-core strong{font-size:35px}.brain-core small{font-size:8px;letter-spacing:2px}}
@media(prefers-reduced-motion:reduce){.brain-orbit-rings,.brain-node{animation:none}.brain-waves,.brain-signals{display:none}}
</style>
