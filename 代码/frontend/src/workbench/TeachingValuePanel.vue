<script setup>
import {ref} from 'vue'
import {Reading,Connection,ChatDotRound,DocumentChecked,ArrowDown} from '@element-plus/icons-vue'
import XiaozhiMark from '../components/XiaozhiMark.vue'
const active=ref(null)
const values=[
  {key:'course',icon:Reading,title:'课程知识进入情境',summary:'围绕具体事件运用课程知识',tag:'多课程 · 多情境',
   learn:'围绕风险、预案、指挥等课程目标，判断情境中的事实、缺口与行动优先级。',
   evidence:'保存本次情境资料、课程目标、难度条件和岗位任务书。多班多组分别形成课堂记录。',
   review:'按课程调整学习目标与成果要求；同一情境可从不同课程角度开展实践。'},
  {key:'roles',icon:Connection,title:'六个岗位责任接力',summary:'在审核、执行与交接中协作',tag:'独立账号 · 按岗履职',
   learn:'承担调度、方案审核、保安、保洁、独立验收或经验审核职责，说明行动与交接依据。',
   evidence:'关联编制成果、审核理由、SOP执行、照片反馈与验收记录，保留操作人和时间。',
   review:'查看各岗位进展，结合个人行动与交接记录，辨别每位学生的贡献和待改进环节。'},
  {key:'ai',icon:ChatDotRound,title:'独立判断与小智辅助',summary:'学会使用建议，也学会核查',tag:'初稿 · 建议 · 修订理由',
   learn:'先表达自己的判断，再核查小智建议，说明采纳、否决或修改的具体理由。',
   evidence:'保留独立初稿、小智建议及输入依据、修订成果与修改理由，供教师回看。',
   review:'对照学生的前后判断，评价依据是否充分、是否识别了建议中的问题；小智建议质量另行评价。'},
  {key:'review',icon:DocumentChecked,title:'个人评价有据可查',summary:'回看判断与行动，再练习改进',tag:'四维评价 · 轮岗再练',
   learn:'复盘自己的决策、行动和协作问题，提出下一轮策略；完成本轮后可轮岗再次练习。',
   evidence:'汇集个人行动、提交成果、审核意见、反思及教师评价，保留前后轮次记录。',
   review:'从事实与证据、判断与岗位履职、协作与交接、反思与改进四方面评价学生。事件复盘和个人评价各有侧重。'},
]
</script>
<template>
<section class="teaching-value" aria-label="教学活动的优势">
  <div class="tv-intro"><XiaozhiMark :size="32"/><div><span>复兴小智 · 支持应急管理课程实践</span><h3>让判断、协作与改进，都留下学习依据</h3></div><small>点击查看教学价值</small></div>
  <div class="tv-cards">
    <button v-for="(item,index) in values" :key="item.key" type="button" :class="{active:active===index}" :aria-expanded="active===index" :aria-controls="'teaching-value-'+item.key" @click="active=active===index?null:index">
      <span class="tv-card-top"><component :is="item.icon" aria-hidden="true"/><strong>{{item.title}}</strong><ArrowDown :class="{up:active===index}" aria-hidden="true"/></span>
      <span class="tv-summary">{{item.summary}}</span><span class="tv-tag">{{item.tag}}</span>
    </button>
  </div>
  <template v-for="(item,index) in values" :key="item.key">
    <div v-show="active===index" class="tv-detail" :id="'teaching-value-'+item.key" role="region" :aria-label="item.title+'说明'">
      <div><span>学生练什么</span><p>{{item.learn}}</p></div><div><span>系统留下什么</span><p>{{item.evidence}}</p></div><div><span>教师怎么看</span><p>{{item.review}}</p></div>
    </div>
  </template>
  <div class="tv-path" aria-label="教学设计主线"><span>课程目标</span><i aria-hidden="true">→</i><span>岗位判断与行动</span><i aria-hidden="true">→</i><span>个人评价</span><i aria-hidden="true">→</i><span>复盘与再次练习</span></div>
</section>
</template>
<style scoped>
.teaching-value{margin:0;padding:22px 26px 18px;background:linear-gradient(120deg,#edf7f4,#f5f9fc);border-bottom:1px solid #dceae8;color:#355969}
.teaching-value .tv-intro{display:flex;align-items:center;gap:11px;margin-bottom:17px}
.teaching-value .tv-intro>div{min-width:0;flex:1}
.teaching-value .tv-intro>div>span{display:block;font-size:10px;letter-spacing:.6px;color:#6e928b;margin-bottom:4px}
.teaching-value .tv-intro h3{font-size:16px;line-height:1.7;margin:0;color:#2a5859;font-weight:600}
.teaching-value .tv-intro>small{font-size:10px;color:#809a9b;white-space:nowrap}
.teaching-value .tv-cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.teaching-value .tv-cards>button{display:flex;flex-direction:column;align-items:stretch;justify-content:flex-start;gap:0;text-align:left;padding:14px 13px;border:1px solid #dce9e8;border-radius:9px;background:#ffffffc9;color:#4b6a76;cursor:pointer;min-width:0;box-shadow:0 2px 4px #284c4203;font:inherit}
.teaching-value .tv-cards>button:hover,.teaching-value .tv-cards>button.active{background:#fff;border-color:#7eb7aa}
.teaching-value .tv-card-top{display:flex;align-items:center;gap:7px}
.teaching-value .tv-card-top>svg{width:17px;height:17px;color:#4b9186;flex-shrink:0}
.teaching-value .tv-card-top strong{font-size:12px;font-weight:600;color:#355e65;line-height:1.7;flex:1}
.teaching-value .tv-card-top>svg:last-child{width:10px;height:10px;color:#93aaa9;transition:transform .15s}
.teaching-value .tv-card-top>svg.up{transform:rotate(180deg)}
.teaching-value .tv-summary{display:block;font-size:11px;color:#75908f;line-height:1.8;margin-top:7px}
.teaching-value .tv-tag{display:block;width:fit-content;font-size:9px;color:#5b9083;background:#f0f7f3;border-radius:4px;padding:2px 6px;margin-top:9px}
.teaching-value .tv-detail{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px;margin-top:12px;padding:18px 20px;border:1px solid #d5e5e1;border-radius:9px;background:#fff}
.teaching-value .tv-detail>div{min-width:0;border-left:1px solid #e3eeea;padding-left:20px}
.teaching-value .tv-detail>div:first-child{border:0;padding-left:0}
.teaching-value .tv-detail span{display:block;font-size:11px;color:#398473;font-weight:600}
.teaching-value .tv-detail p{font-size:12px;line-height:1.9;color:#69818b;margin:7px 0 0;overflow-wrap:anywhere}
.teaching-value .tv-path{display:flex;align-items:center;justify-content:center;gap:13px;margin-top:14px;color:#7a9691;font-size:10px;flex-wrap:wrap}
.teaching-value .tv-path i{font-style:normal;color:#afc5bc}
.teaching-value button:focus-visible{outline:2px solid #168f93;outline-offset:3px}
@media(max-width:1200px){.teaching-value .tv-cards{grid-template-columns:repeat(2,minmax(0,1fr))}.teaching-value .tv-detail{gap:14px}.teaching-value .tv-detail>div{padding-left:14px}}
@media(max-width:760px){.teaching-value{padding:18px 16px 15px}.teaching-value .tv-intro{align-items:flex-start}.teaching-value .tv-intro h3{font-size:14px}.teaching-value .tv-intro>small{display:none}.teaching-value .tv-cards{gap:8px}.teaching-value .tv-cards>button{padding:11px 10px}.teaching-value .tv-card-top{gap:5px;align-items:flex-start}.teaching-value .tv-card-top>svg:first-child{width:15px;height:15px;margin-top:3px}.teaching-value .tv-card-top strong{font-size:11px}.teaching-value .tv-card-top>svg:last-child{margin-top:5px}.teaching-value .tv-summary{font-size:10px}.teaching-value .tv-tag{font-size:9px;padding:2px 4px}.teaching-value .tv-detail{grid-template-columns:1fr;gap:12px;padding:15px}.teaching-value .tv-detail>div{border:0;padding-left:0}.teaching-value .tv-detail p{font-size:11px}.teaching-value .tv-path{gap:5px;font-size:9px}}
@media(prefers-reduced-motion:reduce){.teaching-value .tv-card-top>svg{transition:none}}
</style>
