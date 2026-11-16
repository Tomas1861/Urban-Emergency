<script setup>
import {computed} from 'vue'
import Icon from './Icon.vue'
import {objects,relations,layers} from './businessOntology.js'
const props=defineProps({selected:String,query:{type:String,default:''}})
const emit=defineEmits(['select'])
const groups=layers.map(l=>({title:l.title,english:l.english,color:l.color,ids:objects.filter(o=>o.layer===l.id).map(o=>o.id)}))
const get=id=>objects.find(o=>o.id===id)
const edges=computed(()=>relations.filter(([a,b])=>a===props.selected||b===props.selected))
const adjacent=computed(()=>new Set(edges.value.flatMap(([a,b])=>[a,b])))
const incoming=computed(()=>edges.value.filter(([,b])=>b===props.selected))
const outgoing=computed(()=>edges.value.filter(([a])=>a===props.selected))
const matches=o=>!props.query||`${o.name}${o.type}${o.desc}`.includes(props.query)
</script>
<template>
<div class="og-canvas">
  <div class="og-caption"><span>FUXING · BUSINESS RELATIONSHIP MAP</span><span class="og-key"><i></i>当前对象 <i></i>直接关联</span></div>
  <div class="og-layers">
    <section v-for="(group,i) in groups" :key="group.title" class="og-layer" :style="{'--layer-color':group.color}">
      <header><span class="og-index">0{{i+1}}</span><div><b>{{group.title}}</b><small>{{group.english}}</small></div></header>
      <div class="og-nodes"><button v-for="id in group.ids" :key="id" class="og-node" :class="{chosen:id===selected,related:id!==selected&&adjacent.has(id),muted:!matches(get(id))}" :aria-pressed="id===selected" @click="emit('select',id)"><Icon :name="get(id).icon" :size="19"/><span><b>{{get(id).name}}</b><small>{{get(id).type}}</small></span><i></i></button></div>
    </section>
  </div>
  <div class="og-focus-title"><div><span>RELATION FOCUS</span><h3>{{get(selected).name}}<small>的直接关系</small></h3></div><b>{{edges.length}} 条关联</b></div>
  <div class="og-focus">
    <div class="og-connections og-in"><span class="og-column-label">关联来源</span><div v-if="!incoming.length" class="og-no-edge">无直接入向关系</div><button v-for="[a,b,label] in incoming" :key="a+b" @click="emit('select',a)"><b>{{get(a).name}}</b><span>{{label}} <i>→</i></span></button></div>
    <div class="og-hub"><div><Icon :name="get(selected).icon" :size="23"/></div><strong>{{get(selected).name}}</strong><span>{{get(selected).type}}</span></div>
    <div class="og-connections og-out"><span class="og-column-label">关联去向</span><div v-if="!outgoing.length" class="og-no-edge">无直接出向关系</div><button v-for="[a,b,label] in outgoing" :key="a+b" @click="emit('select',b)"><span><i>→</i> {{label}}</span><b>{{get(b).name}}</b></button></div>
  </div>
  <footer><span>点击对象，逐层追溯业务关系</span><span>分层展示 ≠ 自动执行顺序</span></footer>
</div>
</template>
<style>
.og-canvas{--ink:#24343d;--muted:#7d8993;--soft:#9aa6ae;--hair:#e4e9ec;--teal:#248e7e;background:#fff;color:var(--ink);padding:22px 22px 16px;isolation:isolate}
.og-caption{display:flex;align-items:center;justify-content:space-between;gap:15px;font-size:10px;color:var(--soft);letter-spacing:1.6px;padding-bottom:18px}
.og-key{display:flex;gap:7px;align-items:center;letter-spacing:0;white-space:nowrap;color:var(--muted);font-size:11px}
.og-key i{width:8px;height:8px;border-radius:50%;background:var(--ink)}
.og-key i:nth-of-type(2){background:transparent;border:1.5px solid var(--soft);margin-left:10px}
.og-layers{display:grid;gap:10px}
.og-layer{display:grid;grid-template-columns:118px minmax(0,1fr);align-items:center;gap:14px;border:1px solid var(--hair);border-left:3px solid var(--layer-color);border-radius:10px;padding:12px 14px;background:#fbfcfc}
.og-layer header{display:flex;gap:9px;align-items:center}
.og-index{color:var(--layer-color);font-size:11px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-weight:700}
.og-layer header b{font-size:13px;color:var(--ink);font-weight:600;display:block}
.og-layer header small{font-size:9px;color:var(--soft);letter-spacing:1.4px;display:block;margin-top:4px}
.og-nodes{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px}
.showcase .og-node{position:relative;background:#fff;border:1px solid var(--hair);color:var(--muted);border-radius:8px;text-align:left;display:flex;align-items:center;gap:10px;padding:11px 12px;min-height:62px;cursor:pointer;transition:background .18s,border-color .18s,box-shadow .18s,opacity .18s;min-width:0}
.og-node>svg{color:var(--layer-color);flex-shrink:0}
.og-node span{min-width:0}
.og-node b{font-size:12.5px;color:var(--ink);display:block;font-weight:600;line-height:1.5}
.og-node small{display:block;font-size:10px;color:var(--soft);margin-top:3px}
.showcase .og-node:hover{border-color:var(--layer-color);box-shadow:0 3px 12px #24343d10}
.showcase .og-node.related{border-color:var(--layer-color);background:color-mix(in srgb,var(--layer-color) 8%,#fff)}
.showcase .og-node.chosen{background:var(--ink);border-color:var(--ink);box-shadow:0 8px 20px #24343d29}
.og-node.chosen b{color:#fff}.og-node.chosen small{color:#b7c2c8}.og-node.chosen>svg{color:#fff}
.og-node.chosen i{position:absolute;right:9px;top:9px;width:6px;height:6px;border-radius:50%;background:var(--layer-color)}
.og-node.muted{opacity:.28}
.og-focus-title{display:flex;align-items:center;justify-content:space-between;border-top:1px solid var(--hair);margin-top:22px;padding-top:20px}
.og-focus-title>div>span{font-size:10px;color:var(--teal);letter-spacing:2px;font-weight:600}
.og-focus-title h3{font-size:17px!important;margin-top:6px!important;color:var(--ink)}
.og-focus-title h3 small{font-size:12px;color:var(--muted);margin-left:8px;font-weight:400}
.og-focus-title>b{font-size:11px;color:var(--muted);font-weight:400}
.og-focus{display:grid;grid-template-columns:1fr 150px 1fr;gap:22px;margin:20px 0;align-items:center}
.og-column-label{display:block;font-size:10px;color:var(--soft);margin-bottom:8px;letter-spacing:1px}
.og-connections button{position:relative;width:100%;display:flex;flex-direction:column;align-items:flex-start;gap:5px;background:#fff;border:1px solid var(--hair);border-radius:8px;color:var(--muted);padding:10px 12px;text-align:left;margin:8px 0;cursor:pointer;transition:border-color .18s,background .18s}
.og-connections button:hover{border-color:var(--teal);background:#f4faf8}
.og-connections button b{font-size:12px;font-weight:600;color:var(--ink)}
.og-connections button span{font-size:10px;color:var(--teal)}
.og-connections i{font-style:normal}
.og-in button:after,.og-out button:before{content:'';position:absolute;top:50%;width:22px;border-top:1px solid #c9d5d9}
.og-in button:after{right:-23px}.og-out button:before{left:-23px}
.og-hub{border:1px solid var(--hair);background:#f4f7f7;min-height:150px;border-radius:14px;text-align:center;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:14px 8px}
.og-hub>div{color:var(--teal);margin-bottom:11px}
.og-hub strong{font-size:13px;font-weight:600;color:var(--ink)}
.og-hub>span{font-size:10px;color:var(--muted);margin-top:7px}
.og-no-edge{font-size:11px;color:var(--soft);padding:14px 0}
.og-canvas footer{display:flex;justify-content:space-between;gap:14px;border-top:1px solid var(--hair);padding-top:14px;color:var(--soft);font-size:10px}
@media(max-width:1150px){.og-layer{grid-template-columns:1fr}.og-layer header{margin-bottom:3px}.og-layer header>div{display:flex;gap:10px;align-items:center}.og-layer header small{margin:0}.og-focus{grid-template-columns:1fr 130px 1fr;gap:14px}.og-in button:after{width:14px;right:-15px}.og-out button:before{width:14px;left:-15px}}
@media(max-width:720px){.og-canvas{padding:18px 13px}.og-caption{flex-direction:column;align-items:flex-start;gap:10px}.og-nodes{gap:6px}.showcase .og-node{padding:10px 6px;display:block;min-height:94px}.og-node b{font-size:10px;margin-top:5px}.og-node small{font-size:8px}.og-focus{grid-template-columns:1fr;gap:12px}.og-in button:after,.og-out button:before{display:none}.og-hub{min-height:105px}.og-connections{display:grid;grid-template-columns:1fr 1fr;gap:7px}.og-column-label{grid-column:1/-1}.og-connections button{margin:0}.og-canvas footer{flex-direction:column;gap:4px}}
</style>
