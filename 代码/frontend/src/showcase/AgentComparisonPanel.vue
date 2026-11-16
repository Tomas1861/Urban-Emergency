<script setup>
import {computed,ref,watch} from 'vue'
import {comparisonArms,comparisonGroups} from './labComparison.js'
const props=defineProps({data:Object})
const emit=defineEmits(['open'])
const selected=ref('')
const groups=computed(()=>comparisonGroups(props.data.submissions))
const current=computed(()=>groups.value.find(g=>g.key===selected.value)||null)
watch(groups,list=>{if(!list.some(g=>g.key===selected.value))selected.value=list[0]?.key||''},{immediate:true})
const percent=value=>typeof value==='number'?`${(value*100).toFixed(1)}%`:'未记录'
</script>
<template>
<section class="panel al-comparison">
  <div class="panel-heading"><div><span class="al-kicker">01 / AGENT 成果对照</span><h2>同一个案例，三种辅助条件</h2><p>固定材料 → 各组留存成果 → 另一位审核人评价 → 按批次比较</p></div><button class="btn primary" @click="emit('open','cases',current||{})">登记对照成果</button></div>
  <div class="al-arm-intro"><article v-for="(arm,i) in comparisonArms" :key="arm.id"><small>0{{i+1}}</small><b>{{arm.label}}</b><p>{{arm.description}}</p></article></div>
  <div class="al-comparison-body">
    <p class="al-small">当前检验风险预案 Agent。测试使用合成案例，结果供人员判断，不会直接批准活动或下发任务。</p>
    <div v-if="!groups.length" class="al-empty"><h3>尚未登记三组对照成果</h3><p>选择一个固定案例与批次，分别登记三种条件下的成果及实际总用时，再交另一位审核人评价。</p></div>
    <template v-else>
      <div class="al-context"><label>实验批次与案例<select v-model="selected" aria-label="实验批次与案例"><option v-for="group in groups" :key="group.key" :value="group.key">{{group.batch}} · {{group.case_id}} · {{group.complete?'可对照':`${group.submitted}/3成果 · ${group.reviewed}/3评价`}}</option></select></label><button class="btn" @click="emit('open','ratings')">人工评价与证据包</button></div>
      <template v-if="current">
        <div class="al-pair-status"><b>{{current.batch}} · {{current.case_id}}</b><span class="tag" :class="current.complete?'teal':'orange'">{{current.complete?'三组已独立评价':'等待补齐对照'}}</span><span>{{current.submitted}}/3 成果 · {{current.reviewed}}/3 评价</span></div>
        <p v-if="!current.sameMaterials||current.duplicate" class="al-warning">材料版本缺失、不一致或组别重复，不能视为有效配对；请核对来源并新建实验批次。</p>
        <details class="al-case-material"><summary>查看本批次固定材料与评价要点</summary><article v-for="row in current.rows" :key="row.id"><b>{{comparisonArms.find(a=>a.id===row.arm).label}} · {{row.case_snapshot?.title||row.case_id}}</b><p>{{row.case_snapshot?.input||'材料快照未保存'}}</p><ul><li v-for="criterion in row.case_snapshot?.criteria||[]" :key="criterion">{{criterion}}</li></ul><small>材料指纹 {{row.case_snapshot?.digest||'未记录'}}</small></article></details>
        <div class="al-table-wrap"><table class="al-comparison-table"><caption>本批次已保存的人工评价结果</caption><thead><tr><th scope="col">对照维度</th><th v-for="arm in comparisonArms" :key="arm.id" scope="col">{{arm.label}}</th></tr></thead><tbody>
          <tr><th scope="row">成果状态</th><td v-for="arm in comparisonArms" :key="arm.id">{{!current.arms[arm.id]?'待提交':current.arms[arm.id].review?'已独立评价':'待另一人评价'}}</td></tr>
          <tr><th scope="row">核对点覆盖</th><td v-for="arm in comparisonArms" :key="arm.id">{{percent(current.arms[arm.id]?.review?.coverage)}}</td></tr>
          <tr><th scope="row">抽查依据支持</th><td v-for="arm in comparisonArms" :key="arm.id">{{percent(current.arms[arm.id]?.review?.supported_ratio)}}<small v-if="current.arms[arm.id]?.review">{{current.arms[arm.id].review.supported_claims}}/{{current.arms[arm.id].review.checked_claims}} 条抽查陈述</small></td></tr>
          <tr><th scope="row">严重错误数</th><td v-for="arm in comparisonArms" :key="arm.id">{{current.arms[arm.id]?.review?.critical_errors??'未评价'}}</td></tr>
          <tr><th scope="row">措施可执行性</th><td v-for="arm in comparisonArms" :key="arm.id">{{current.arms[arm.id]?.review?`${current.arms[arm.id].review.actionable}/5`:'未评价'}}</td></tr>
          <tr><th scope="row">登记总用时</th><td v-for="arm in comparisonArms" :key="arm.id">{{current.arms[arm.id]?`${current.arms[arm.id].minutes} 分钟`:'未登记'}}</td></tr>
        </tbody></table></div>
        <div class="al-output-grid"><article v-for="arm in comparisonArms" :key="arm.id"><b>{{arm.label}} · 成果与理由</b><template v-if="current.arms[arm.id]"><details><summary>查看冻结成果</summary><pre>{{current.arms[arm.id].output}}</pre><small>成果指纹 {{current.arms[arm.id].output_digest||'未记录'}}</small></details><details><summary>查看评价依据与计时说明</summary><p>{{current.arms[arm.id].review?.evidence||'尚未评价'}}</p><p>{{current.arms[arm.id].timing_note}}</p><small>登记人 {{current.arms[arm.id].created_by}} · 评价人 {{current.arms[arm.id].review?.reviewer_id||'待分配'}}</small></details></template><p v-else>此组尚未提交。</p></article></div>
        <p class="al-small">{{current.complete?'这是同材料的描述性对照，尚未排除参与者水平、顺序与练习熟悉度的影响。':'三组成果和独立评价齐备后再讨论差异；缺失项不按零分处理。'}}支持率来自人工抽查，不能直接称为模型准确率。用时由人员登记，包含阅读、生成、修改与交付。</p>
      </template>
    </template>
  </div>
</section>
</template>
<style scoped src="./agent-lab.css"></style>
