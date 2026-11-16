<script setup>
import { ref, onMounted, computed } from 'vue'
import http from '../api/client.js'
import Icon from './Icon.vue'

// 小智成效：全部来自 /api/insights/summary（本地库真实记录），没有估算值。
const data = ref(null), failed = ref(false)
onMounted(async () => {
  try { data.value = await http.get('/api/insights/summary') } catch { failed.value = true }
})
const g = computed(() => data.value?.grounding || {})
const exp = computed(() => data.value?.evolution?.experiences || {})
const fromExp = computed(() => (data.value?.evolution?.retrievals || []).reduce((n, r) => n + r.from_experience, 0))
const cards = computed(() => !data.value ? [] : [
  { title: '已处理事件', value: data.value.chain.events, unit: '起', foot: `其中 ${data.value.chain.events_closed} 起已结束`, icon: 'Warning', color: 'orange' },
  { title: '处置任务', value: data.value.chain.tasks, unit: '项', foot: `验收通过 ${data.value.chain.work_status.accepted || 0} 项`, icon: 'Flag', color: 'blue' },
  { title: '已发布经验', value: exp.value.published || 0, unit: '条', foot: `待审候选 ${exp.value.candidate || 0} 条，检索引用 ${fromExp.value} 次`, icon: 'Collection', color: 'teal' },
  { title: '依据校验记录', value: g.value.total_findings || 0, unit: '条', foot: `有核查记录 ${g.value.checked_runs || 0} 次（含失败 ${g.value.checked_failed_runs || 0} 次）；纠正 ${g.value.actions?.repaired || 0}，删除 ${g.value.actions?.dropped || 0}，阻断提示 ${g.value.severities?.block || 0}`, icon: 'Connection', color: 'purple' },
])
</script>

<template>
  <section class="insights" aria-label="小智成效">
    <p v-if="failed" class="muted">成效统计暂时读取失败，请稍后刷新。</p>
    <template v-else-if="data">
      <div class="overview-metrics">
        <div v-for="m in cards" :key="m.title" class="metric">
          <div><span>{{ m.title }}</span><strong>{{ m.value }}<small>{{ m.unit }}</small></strong><p>{{ m.foot }}</p></div>
          <span class="metric-icon" :class="m.color"><Icon :name="m.icon" :size="23" /></span>
        </div>
      </div>
    </template>
  </section>
</template>

<style scoped>
.insights{display:flex;flex-direction:column;gap:16px}
</style>
