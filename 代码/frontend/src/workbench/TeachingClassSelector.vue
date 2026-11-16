<script setup>
import {computed, ref} from 'vue'
import {Collection, Search, ArrowDown, CircleCheck, Reading, User, Clock, Flag} from '@element-plus/icons-vue'

const props = defineProps({modelValue: String, sessions: {type: Array, default: () => []}, lesson: Object, creator: Boolean, disabled: Boolean, loading: Boolean})
const emit = defineEmits(['update:modelValue'])
const search = ref(''), status = ref('all')
const labels = {draft: '待发布', published: '分岗实践中', paused: '已暂停', debrief: '课堂复盘中', completed: '已完成'}
const phases = ['筹备与发布', '分岗实践', '课堂复盘', '评价发布']
const phaseIndex = {draft: 0, published: 1, paused: 1, debrief: 2, completed: 3}
const filtered = computed(() => props.sessions.filter(s =>
  (status.value === 'all' || s.status === status.value) &&
  s.title.toLocaleLowerCase().includes(search.value.trim().toLocaleLowerCase())))
const selectedSummary = computed(() => props.sessions.find(s => s.id === props.modelValue))
const outsideFilter = computed(() => props.modelValue && !filtered.value.some(s => s.id === props.modelValue))
const current = computed(() => props.lesson?.id === props.modelValue ? props.lesson : null)
const currentStatus = computed(() => current.value?.status || selectedSummary.value?.status)
const activePhase = computed(() => phaseIndex[currentStatus.value] ?? -1)
const settings = computed(() => current.value?.scenario?.teaching || {})
const notPublished = computed(() => current.value?.status === 'draft' && !current.value?.teacher)
const missing = computed(() => notPublished.value ? '等待教师发布' : '尚未设置')
const groups = computed(() => [settings.value.class_name, settings.value.group_name].filter(Boolean).join(' / ') || missing.value)
const filterActive = computed(() => search.value.trim() || status.value !== 'all')
const nextStep = computed(() => ({
  draft: props.creator ? '下一步：核对课程要求、关联六岗学生，再发布模拟情境。' : '教师发布后，可查看情境资料并开始岗位实践。',
  published: props.creator ? '当前可跟踪岗位进度、查看学习成果，并按教学需要发布情境变化。' : '先阅读岗位任务书，再完成独立判断、建议核查与岗位行动。',
  paused: '课堂已暂停，成果保持只读；教师继续演练后恢复岗位操作。',
  debrief: props.creator ? '组织学生提交反思，并引用个人行动与成果完成评价。' : '回看本人的判断与行动，提交个人复盘，等待教师评价。',
  completed: props.creator ? '本轮评价已发布，可查看成果，或在下方创建关联下一轮。' : '查看本人的已发布评价与改进建议，为再次练习做准备。',
}[currentStatus.value] || ''))
function clearFilters() {search.value = ''; status.value = 'all'}
</script>

<template>
  <section class="class-selector" aria-label="课堂选择与切换" :aria-busy="loading">
    <header class="cs-header">
      <span class="cs-icon"><Collection aria-hidden="true"/></span>
      <div class="cs-heading"><h2>选择课堂 <span>{{sessions.length}} 间可访问</span></h2><p>{{creator ? '找到本次课堂，继续组织实践与复盘。' : '选择教师为你安排的课堂，进入自己的岗位实践。'}}</p></div>
      <span v-if="loading" class="cs-sync" role="status">正在更新…</span>
    </header>

    <div v-if="sessions.length || modelValue" class="cs-body">
      <div class="cs-tools">
        <div class="cs-search"><Search aria-hidden="true"/><label class="cs-sr-only" for="class-search">搜索课堂名称</label><input id="class-search" v-model="search" type="search" placeholder="搜索课堂名称…" :disabled="disabled"/></div>
        <div class="cs-filter"><label for="class-status">课堂状态</label><select id="class-status" v-model="status" :disabled="disabled"><option value="all">全部状态</option><option v-for="(label,key) in labels" :value="key" :key="key">{{label}}</option></select></div>
      </div>

      <div class="cs-select-wrap"><label class="cs-sr-only" for="class-switcher">选择课堂</label><select id="class-switcher" :value="modelValue" :disabled="disabled || !sessions.length" @change="emit('update:modelValue', $event.target.value)">
        <option value="">请选择要进入的课堂</option>
        <optgroup v-if="outsideFilter" label="当前课堂（保留选择）"><option :value="modelValue">{{selectedSummary ? selectedSummary.title + ' · ' + (labels[selectedSummary.status] || '状态待核实') : '当前课堂暂不可用，请重新选择'}}</option></optgroup>
        <option v-for="s in filtered" :value="s.id" :key="s.id">{{s.title}} · {{labels[s.status] || '状态待核实'}}</option>
      </select><ArrowDown aria-hidden="true"/></div>
      <div class="cs-results" aria-live="polite"><span>{{filtered.length ? '可选 ' + filtered.length + ' 间课堂' : '没有匹配的课堂，请调整搜索或状态。'}}<template v-if="outsideFilter && selectedSummary"> · 当前课堂仍保留选择</template></span><button v-if="filterActive" type="button" :disabled="disabled" @click="clearFilters">清除筛选</button></div>

      <div v-if="current" class="cs-current">
        <div class="cs-current-head"><div><span class="cs-current-label">当前课堂</span><h3>{{current.title}}</h3></div><span class="cs-state" :data-state="currentStatus">{{labels[currentStatus] || '状态待核实'}}</span></div>
        <div class="cs-facts">
          <div><span><Reading aria-hidden="true"/>关联课程</span><strong>{{settings.courses?.join('、') || settings.course || missing}}</strong></div>
          <div><span><User aria-hidden="true"/>班级 / 小组</span><strong>{{groups}}</strong></div>
          <div><span><Flag aria-hidden="true"/>模拟情境</span><strong>{{current.scenario?.title || missing}}</strong></div>
          <div><span><Clock aria-hidden="true"/>实训时长</span><strong>{{settings.duration_minutes ? settings.duration_minutes + ' 分钟' : missing}}</strong></div>
        </div>
        <ol class="cs-phases" aria-label="当前课堂阶段"><li v-for="(phase,index) in phases" :key="phase" :class="{past: index < activePhase, current: index === activePhase}" :aria-current="index === activePhase ? 'step' : undefined"><span class="cs-phase-dot"><CircleCheck v-if="index < activePhase" aria-hidden="true"/><template v-else>{{index + 1}}</template></span><span>{{phase}}<small v-if="index === activePhase && currentStatus === 'paused'"> · 已暂停</small></span></li></ol>
        <p class="cs-next">{{nextStep}}</p>
      </div>
      <div v-else-if="modelValue" class="cs-await"><span class="cs-await-dot"></span>{{loading ? '正在读取所选课堂…' : '课堂详情暂未读取，请刷新课堂或重新选择。'}}</div>
      <p v-else class="cs-hint">{{creator ? '选择后，下方将显示课程设置、学生岗位和教学进度。' : '选择后，下方将显示你的课堂任务与学习记录。'}}</p>
    </div>
    <div v-else class="cs-empty"><Collection aria-hidden="true"/><div><strong>{{loading ? '正在读取课堂列表' : creator ? '还没有可管理的课堂' : '暂未分配课堂'}}</strong><p>{{loading ? '请稍候，正在获取你可访问的课堂。' : creator ? '在上方创建教学活动，再为六个岗位关联学生账号。' : '请等待教师关联你的学生账号，完成后刷新课堂。'}}</p></div></div>
  </section>
</template>

<style scoped>
.class-selector { margin: 22px 0; background: #fff; border: 1px solid #d9e6ea; border-radius: 14px; overflow: hidden; box-shadow: 0 5px 20px #163c4b04; color: #294959; }
.class-selector svg { width: 17px; height: 17px; flex-shrink: 0; }
.class-selector .cs-header { display: flex; align-items: center; gap: 13px; padding: 22px 25px; border-bottom: 1px solid #e6edef; }
.class-selector .cs-icon { width: 43px; height: 43px; display: grid; place-items: center; border-radius: 11px; background: #edf3f9; color: #547f9b; flex-shrink: 0; }
.class-selector .cs-icon svg { width: 22px; height: 22px; }
.class-selector .cs-heading { flex: 1; min-width: 0; }
.class-selector .cs-heading h2 { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 0; color: #294859; font-size: 18px; line-height: 1.6; }
.class-selector .cs-heading h2 > span { font-size: 10px; font-weight: 500; color: #7b909e; padding: 2px 8px; border: 1px solid #e0e9ee; border-radius: 5px; background: #f7fafb; }
.class-selector .cs-heading p { font-size: 12px; margin: 4px 0 0; color: #7b909d; }
.class-selector .cs-sync { font-size: 11px; color: #5d9095; white-space: nowrap; }
.class-selector .cs-body { padding: 22px 25px 24px; }
.class-selector .cs-tools { display: grid; grid-template-columns: minmax(0,1fr) auto; gap: 16px; align-items: center; margin-bottom: 13px; }
.class-selector .cs-search { position: relative; }
.class-selector .cs-search > svg { position: absolute; left: 13px; top: 13px; color: #8ca2ac; pointer-events: none; }
.class-selector .cs-sr-only { position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; border: 0; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
.class-selector .cs-search input { display: block; width: 100%; height: 43px; min-height: 43px; padding: 10px 14px 10px 39px; margin: 0; border: 1px solid #dce6eb; border-radius: 8px; background: #fbfcfd; font-size: 12px; color: #385b6c; }
.class-selector .cs-search input::placeholder { color: #95a6af; }
.class-selector .cs-filter { display: flex; align-items: center; flex-direction: row; gap: 10px; margin: 0; font-size: 11px; color: #728996; white-space: nowrap; }
.class-selector .cs-filter label { margin: 0; }
.class-selector .cs-filter select { width: 142px; min-height: 43px; height: 43px; padding: 8px 12px; margin: 0; border: 1px solid #dce6eb; border-radius: 8px; background: #fff; color: #496b7b; font-size: 12px; }
.class-selector .cs-select-wrap { position: relative; }
.class-selector .cs-select-wrap select { appearance: none; display: block; width: 100%; height: 50px; min-height: 50px; margin: 0; padding: 12px 43px 12px 16px; border: 1px solid #b9d6d7; border-radius: 9px; color: #285e65; font-size: 14px; font-weight: 500; background: #f9fcfc; text-overflow: ellipsis; cursor: pointer; }
.class-selector .cs-select-wrap > svg { position: absolute; right: 17px; top: 18px; width: 14px; height: 14px; color: #5a8d91; pointer-events: none; }
.class-selector .cs-select-wrap select:disabled { cursor: not-allowed; opacity: .6; }
.class-selector .cs-results { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin: 8px 0 0; min-height: 22px; color: #8a9da6; font-size: 10px; }
.class-selector .cs-results button { padding: 0; border: 0; background: transparent; color: #35878a; font-size: 11px; white-space: nowrap; }
.class-selector .cs-current { border: 1px solid #dce9e8; border-radius: 10px; padding: 20px; margin-top: 17px; background: linear-gradient(115deg,#f2f9f7,#fafcfd); }
.class-selector .cs-current-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; }
.class-selector .cs-current-label { display: block; font-size: 10px; color: #53928a; letter-spacing: 1px; }
.class-selector .cs-current-head h3 { font-size: 17px; color: #274f5c; line-height: 1.7; margin: 5px 0 0; overflow-wrap: anywhere; }
.class-selector .cs-state { display: inline-flex; align-items: center; gap: 6px; font-size: 10px; border-radius: 20px; padding: 4px 10px; color: #6f8797; background: #eaf0f5; white-space: nowrap; margin-top: 3px; }
.class-selector .cs-state:before { content: ''; width: 5px; height: 5px; border-radius: 50%; background: currentColor; }
.class-selector .cs-state[data-state=published] { color: #268671; background: #e0f1e9; }
.class-selector .cs-state[data-state=paused] { color: #9e762f; background: #fcf1d9; }
.class-selector .cs-state[data-state=debrief] { color: #7e70a2; background: #eeebf7; }
.class-selector .cs-state[data-state=completed] { color: #4b7e96; background: #e3eff7; }
.class-selector .cs-facts { display: grid; grid-template-columns: 1.15fr 1fr 1.15fr .65fr; gap: 16px; margin: 22px 0; }
.class-selector .cs-facts > div { min-width: 0; border-left: 1px solid #dce7e7; padding-left: 16px; }
.class-selector .cs-facts > div:first-child { padding-left: 0; border-left: 0; }
.class-selector .cs-facts span { display: flex; align-items: center; gap: 6px; color: #8a9da6; font-size: 10px; margin-bottom: 7px; }
.class-selector .cs-facts svg { width: 13px; height: 13px; }
.class-selector .cs-facts strong { font-size: 12px; font-weight: 500; color: #4d7180; line-height: 1.7; overflow-wrap: anywhere; }
.class-selector .cs-phases { display: grid; grid-template-columns: repeat(4,minmax(0,1fr)); list-style: none; gap: 12px; padding: 17px 0 0; margin: 0; border-top: 1px solid #dce8e7; }
.class-selector .cs-phases li { display: flex; align-items: center; position: relative; gap: 8px; padding: 0; min-width: 0; font-size: 11px; color: #99aab0; }
.class-selector .cs-phase-dot { display: grid; place-items: center; flex: 0 0 22px; height: 22px; border: 1px solid #d9e3e6; background: #f9fbfc; border-radius: 50%; font-size: 10px; color: #8ea3ad; }
.class-selector .cs-phase-dot svg { width: 17px; height: 17px; }
.class-selector .cs-phases .past { color: #6e958d; }
.class-selector .past .cs-phase-dot { border-color: #b6d5ca; color: #499981; background: #edf7f0; }
.class-selector .cs-phases .current { color: #227f75; font-weight: 600; }
.class-selector .current .cs-phase-dot { color: #fff; background: #2b9186; border-color: #2b9186; box-shadow: 0 0 0 3px #2b91860b; }
.class-selector .cs-phases small { font-size: 10px; color: #a38040; white-space: nowrap; }
.class-selector .cs-next { color: #809994; font-size: 11px; margin: 13px 0 0; line-height: 1.8; }
.class-selector .cs-hint { padding: 10px 0 0; font-size: 12px; color: #8da0a8; margin: 0; }
.class-selector .cs-await { display: flex; align-items: center; gap: 8px; padding: 15px 0 0; font-size: 12px; color: #7c969f; }
.class-selector .cs-await-dot { width: 6px; height: 6px; background: #6fa9aa; border-radius: 50%; }
.class-selector .cs-empty { display: flex; align-items: center; justify-content: center; gap: 15px; padding: 35px 24px; background: #fbfdfd; }
.class-selector .cs-empty > svg { width: 30px; height: 30px; color: #a5bfc7; }
.class-selector .cs-empty strong { font-size: 14px; font-weight: 500; color: #6e8895; }
.class-selector .cs-empty p { font-size: 12px; color: #94a5ad; margin: 5px 0 0; }
.class-selector :is(button,input,select):focus-visible { outline: 2px solid #168f93; outline-offset: 3px; }
@media(max-width: 1100px) { .class-selector .cs-facts { grid-template-columns: 1fr 1fr; gap: 17px; }.class-selector .cs-facts > div:nth-child(3) { border-left: 0; padding-left: 0; } }
@media(max-width: 760px) {
  .class-selector .cs-header { padding: 18px; gap: 11px; align-items: flex-start; }
  .class-selector .cs-heading h2 { font-size: 16px; gap: 8px; }
  .class-selector .cs-heading p { font-size: 11px; }
  .class-selector .cs-sync { font-size: 10px; }
  .class-selector .cs-body { padding: 18px 16px; }
  .class-selector .cs-tools { grid-template-columns: 1fr; gap: 10px; }
  .class-selector .cs-filter { justify-content: space-between; }
  .class-selector .cs-filter select { flex: 1; max-width: 200px; }
  .class-selector .cs-select-wrap select { font-size: 12px; padding-left: 12px; }
  .class-selector .cs-current { padding: 16px; }
  .class-selector .cs-current-head { gap: 10px; flex-wrap: wrap; }
  .class-selector .cs-current-head h3 { font-size: 15px; }
  .class-selector .cs-facts { gap: 17px 10px; margin: 18px 0; }
  .class-selector .cs-facts > div { padding-left: 10px; }
  .class-selector .cs-phases { grid-template-columns: 1fr 1fr; gap: 14px; }
  .class-selector .cs-empty { padding: 25px 18px; justify-content: flex-start; align-items: flex-start; }
}
</style>
