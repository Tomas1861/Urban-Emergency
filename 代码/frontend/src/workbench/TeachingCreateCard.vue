<script setup>
import {computed, ref, watch, nextTick} from 'vue'
import {Reading, ArrowDown, Plus, CircleCheck, Pouring, Lightning, Warning, UserFilled, WindPower, Aim, FirstAidKit, Ship} from '@element-plus/icons-vue'
import http from '../api/client.js'
import {uuid} from '../uuid.js'
import TeachingChoiceField from './TeachingChoiceField.vue'
import TeachingValuePanel from './TeachingValuePanel.vue'

const props = defineProps({scenarios: {type: Object, default: () => ({})}, options: {type: Object, default: () => ({})}, disabled: Boolean})
const emit = defineEmits(['created'])
const icons = {rain: Pouring, power: Lightning, fire: Warning, crowd: UserFilled, typhoon: WindPower, hazmat: Aim, health: FirstAidKit, pollution: Ship}
const open = ref(true), saving = ref(false), error = ref(''), createdClasses = ref([]), formElement = ref(null)
const form = ref({title: '', scenario: 'rain', courses: [], class_names: ['应急管理实践班'], group_names: ['第一组'], duration_minutes: 90, independent_first: true, conditions: []})
const goals = ref(''), recommended = ref({title: '', courses: [], goals: '', duration_minutes: 90})
const selected = computed(() => props.scenarios[form.value.scenario])
const count = computed(() => Object.keys(props.scenarios).length)
const goalList = computed(() => goals.value.split('\n').map(x => x.trim()).filter(Boolean))
const conditions = [['missing', '资料缺失', '追问与补证'], ['conflict', '信息冲突', '核对来源'], ['limited', '资源不足', '解释取舍']]
const same = (a,b) => JSON.stringify(a) === JSON.stringify(b)
const customGoals = computed(() => !same(form.value.courses,recommended.value.courses) || goals.value !== recommended.value.goals)
const courseOptions = computed(() => [...new Set([...(selected.value?.courses || []),...(props.options.courses || []),...Object.values(props.scenarios).flatMap(s => s.courses || [])])])
const classOptions = computed(() => [...new Set([...(props.options.classes || []),'应急管理实践班','应急管理实践一班','应急管理实践二班'])])
const groupOptions = computed(() => [...new Set([...(props.options.groups || []),...['一','二','三','四','五','六'].map(n => '第'+n+'组')])])
const combinations = computed(() => form.value.class_names.flatMap(c => form.value.group_names.map(g => ({class_name:c,group_name:g,title:form.value.class_names.length*form.value.group_names.length === 1 ? form.value.title.trim() : `${form.value.title.trim()} · ${c} · ${g}`}))))
let lastPayload = '', requestId = ''

watch([() => props.scenarios, () => form.value.scenario], () => {
  const sc = selected.value
  if (!sc) return
  const next = {title: sc.title + ' · 课堂实践', courses: [sc.courses?.[0] || '应急管理实践'], goals: sc.objectives.join('\n'), duration_minutes: sc.duration_minutes || 90}
  for (const key of ['title', 'duration_minutes']) {
    if (!form.value[key] || form.value[key] === recommended.value[key]) form.value[key] = next[key]
  }
  if (!form.value.courses.length || same(form.value.courses,recommended.value.courses)) form.value.courses = [...next.courses]
  if (!goals.value || goals.value === recommended.value.goals) goals.value = next.goals
  recommended.value = next
}, {immediate: true})

function useRecommendations() {
  form.value.courses = [...recommended.value.courses]
  goals.value = recommended.value.goals
}
async function create() {
  if (saving.value || props.disabled) return
  error.value = ''; createdClasses.value = []
  if (!selected.value) {error.value = '请先选择一个模拟情境。'; return}
  if (form.value.title.trim().length < 2 || !form.value.courses.length || form.value.courses.some(c => c.length < 2 || c.length > 120) || !combinations.value.length) {
    error.value = '请填写课堂名称，并至少选择一门课程、一个班级和一个小组；课程名称需 2–120 字。'
    return
  }
  if (combinations.value.length > 20 || combinations.value.some(c => c.title.length > 180 || c.class_name.length > 100 || c.group_name.length > 80)) {error.value = '单次最多创建 20 间课堂；请缩短过长名称或减少选择。'; return}
  if (!goalList.value.length || goalList.value.length > 10 || goalList.value.some(x => x.length > 500)) {
    error.value = '请填写 1–10 项学习目标，每行一项，每项不超过 500 字。'
    await nextTick(); formElement.value?.querySelector('textarea')?.focus()
    return
  }
  saving.value = true
  try {
    const {title, scenario, courses, class_names, group_names, ...teaching} = form.value
    const payload = {title:title.trim(), scenario, class_names, group_names, teaching:{...teaching,course:courses[0],courses,objectives:goalList.value}}
    const fingerprint = JSON.stringify(payload)
    if (fingerprint !== lastPayload) {requestId=uuid(); lastPayload=fingerprint}
    const result = await http.post('/api/teaching/batch', {...payload,request_id:requestId}, {silent:true})
    createdClasses.value = result.sessions
    open.value = false
    lastPayload = ''; requestId = ''
    emit('created', result.sessions[0])
  } catch (e) {
    error.value = e.response?.data?.message || e.response?.data?.detail?.[0]?.msg || '创建未完成，请检查连接后重试。'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section class="teaching-create" aria-label="创建教学活动设置">
    <header class="tc-head">
      <span class="tc-heading-icon"><Reading aria-hidden="true"/></span>
      <div class="tc-heading"><h2>创建教学活动 <span>{{count}} 类模拟情境</span></h2><p>把课程目标、六岗实践与个人评价组织在同一堂课里。</p></div>
      <button type="button" class="tc-collapse" :aria-expanded="open" aria-controls="teaching-create-form" @click="open = !open">{{open ? '收起' : '展开创建'}}<ArrowDown :class="{up: open}" aria-hidden="true"/></button>
    </header>
    <TeachingValuePanel/>
    <div v-if="createdClasses.length" class="tc-success" role="status"><CircleCheck aria-hidden="true"/><div><strong>已创建 {{createdClasses.length}} 间课堂 · 等待教师发布</strong><p>每间课堂分别关联六岗学生。选择下列课堂可继续配置。</p><div class="tc-created-links"><button v-for="c in createdClasses" :key="c.id" type="button" :disabled="disabled" @click="emit('created',c)">{{c.title}} →</button></div></div></div>
    <form v-show="open" id="teaching-create-form" ref="formElement" :aria-busy="saving" @submit.prevent="create">
      <fieldset :disabled="saving || disabled" class="tc-main-fieldset">
        <legend class="tc-sr-only">教学活动设置</legend>
        <div class="tc-block">
          <div class="tc-step-title"><span>01</span><div><h3>选择模拟情境</h3><p>情境自带模拟资料、学习目标与六岗任务书。</p></div><span class="tc-simulation-label">教学模拟</span></div>
          <div v-if="!count" class="tc-empty">暂未读取到情境，请使用上方“刷新课堂”重试。</div>
          <div v-else class="tc-scenarios" role="radiogroup" aria-label="模拟情境">
            <label v-for="(sc,key) in scenarios" :key="key" class="tc-scenario" :class="{active: form.scenario === key}">
              <input v-model="form.scenario" type="radio" name="teaching-scenario" :value="key" :aria-label="sc.title"/>
              <span class="tc-scenario-top"><span class="tc-sc-icon" :data-kind="key"><component :is="icons[key] || Reading" aria-hidden="true"/></span><span class="tc-category">{{sc.category || '应急协同'}}</span><span class="tc-radio-dot" aria-hidden="true"></span></span>
              <strong>{{sc.title}}</strong><span class="tc-sc-summary">{{sc.summary || sc.brief}}</span>
            </label>
          </div>
          <div v-if="selected" class="tc-preview">
            <div class="tc-preview-intro"><span class="tc-selected-tag">已选情境</span><strong>{{selected.title}}</strong><span>{{selected.level}} · 建议 {{selected.duration_minutes || 90}} 分钟</span></div>
            <p class="tc-question">{{selected.decision || selected.brief}}</p>
            <div class="tc-course-tags"><span v-for="course in selected.courses || []" :key="course">{{course}}</span></div>
            <details class="tc-materials" :key="form.scenario"><summary>查看模拟资料与提交成果</summary><p>{{selected.brief}}</p><p>{{selected.materials}}</p><div class="tc-deliverables"><span v-for="item in selected.deliverables || []" :key="item"><CircleCheck aria-hidden="true"/>{{item}}</span></div></details>
          </div>
        </div>

        <div class="tc-block tc-settings">
          <div class="tc-step-title"><span>02</span><div><h3>设置课程与学习要求</h3><p>课程支持多选；每个“班级 × 小组”组合生成一间独立课堂。</p></div></div>
          <div class="tc-settings-grid">
            <div class="tc-fields">
              <label class="tc-wide" for="class-create-title">课堂／小组名称<input id="class-create-title" v-model="form.title" required minlength="2" maxlength="180" placeholder="填写本次课堂名称"/></label>
              <TeachingChoiceField class="tc-wide" id="class-create-course" label="关联课程" v-model="form.courses" :options="courseOptions" :limit="6" :disabled="saving || disabled" hint="可跨课程联合实践，已选课程共同关联到每间课堂。"/>
              <TeachingChoiceField class="tc-wide" id="class-create-class" label="班级" v-model="form.class_names" :options="classOptions" :limit="10" :disabled="saving || disabled" hint="可选历史班级或新增名称；预置名称可替换为实际班级。"/>
              <TeachingChoiceField class="tc-wide" id="class-create-group" label="小组" v-model="form.group_names" :options="groupOptions" :limit="10" :disabled="saving || disabled" hint="所选小组应用于每个班级；各组独立分配六岗学生。"/>
              <label for="class-create-duration">实训时长（分钟）<input id="class-create-duration" v-model.number="form.duration_minutes" type="number" min="30" max="480" step="1" required/></label>
              <div class="tc-roster-note"><span>岗位配置</span><strong>每间 6 岗 · 分别配置</strong><small>编制、审核、执行、验收与经验审核</small></div>
            </div>
            <div class="tc-learning">
              <div class="tc-goals-head"><label for="class-create-goals">本次学习目标</label><button type="button" @click="useRecommendations" :disabled="!selected || !customGoals">采用情境建议</button></div>
              <textarea id="class-create-goals" v-model="goals" rows="5" required aria-describedby="class-create-goals-help"/>
              <p id="class-create-goals-help" class="tc-help">每行一项，可改写。切换情境时保留您已修改的课程与目标。</p>
              <label class="tc-independent"><input v-model="form.independent_first" type="checkbox"/><span><strong>先独立判断，再查看小智建议</strong><small>保留初稿、辅助建议、修订成果与理由，作为教师评价依据。</small></span></label>
              <fieldset class="tc-conditions"><legend>附加难度 <span>可多选</span></legend><div><label v-for="[key,title,hint] in conditions" :key="key"><input v-model="form.conditions" type="checkbox" :value="key"/><span>{{title}}<small>{{hint}}</small></span></label></div></fieldset>
            </div>
          </div>
        </div>
        <div class="tc-batch-preview" aria-label="待创建课堂预览">
          <div class="tc-batch-head"><div><span>创建预览</span><strong>{{form.class_names.length}} 个班级 × {{form.group_names.length}} 个小组 <b>＝ {{combinations.length}} 间课堂</b></strong></div><span>共需配置 {{combinations.length * 6}} 个岗位席位</span></div>
          <p>所有课堂沿用当前情境、已选课程及学习要求。任务、资料反馈与个人评价按组独立保存。</p>
          <ul v-if="combinations.length"><li v-for="c in combinations.slice(0,20)" :key="JSON.stringify([c.class_name,c.group_name])"><CircleCheck aria-hidden="true"/><span>{{c.class_name}}<small>{{c.group_name}}</small></span></li></ul>
          <p v-else>请选择至少一个班级和一个小组。</p><p v-if="combinations.length>20" class="tc-limit">单次最多 20 间，请减少班级或小组。</p>
        </div>
        <p v-if="error" class="tc-error" role="alert">{{error}}</p>
        <footer class="tc-footer"><div><strong>创建草稿 → 关联六岗学生 → 教师发布</strong><p>可在发布前继续调整课程设置。所有材料与成果仅用于教学模拟。</p></div><button type="submit" class="tc-submit" :disabled="!selected || !combinations.length || combinations.length>20 || !form.courses.length || saving || disabled"><Plus v-if="!saving" aria-hidden="true"/>{{saving ? '正在创建…' : combinations.length > 1 ? '创建 ' + combinations.length + ' 间课堂' : '创建教学活动'}}</button></footer>
      </fieldset>
    </form>
  </section>
</template>

<style scoped>
.teaching-create { margin: 20px 0; border: 1px solid #d8e5ea; border-radius: 15px; background: #fff; color: #254650; overflow: hidden; box-shadow: 0 5px 22px #163d4b05; }
.teaching-create svg { width: 18px; height: 18px; flex-shrink: 0; }
.teaching-create .tc-head { display: flex; align-items: center; gap: 14px; padding: 23px 26px; border-bottom: 1px solid #e3ecef; background: linear-gradient(100deg,#f4faf9,#fff 65%); }
.teaching-create .tc-heading-icon { width: 46px; height: 46px; flex-shrink: 0; display: grid; place-items: center; color: #187e83; background: #e2f1ee; border: 1px solid #d4e9e6; border-radius: 12px; }
.teaching-create .tc-heading-icon svg { width: 23px; height: 23px; }
.teaching-create .tc-heading { flex: 1; min-width: 0; }
.teaching-create .tc-heading h2 { display: flex; align-items: center; flex-wrap: wrap; gap: 12px; font-size: 19px; margin: 0; line-height: 1.6; color: #233f50; }
.teaching-create .tc-heading h2 span { font-size: 10px; font-weight: 500; padding: 2px 8px; color: #528089; background: #edf5f6; border: 1px solid #dcebed; border-radius: 5px; }
.teaching-create .tc-heading p { margin: 4px 0 0; font-size: 12px; color: #728996; }
.teaching-create .tc-collapse { flex-shrink: 0; padding: 7px 10px; border: 0; background: transparent; color: #507c83; font-size: 12px; }
.teaching-create .tc-collapse svg { width: 13px; height: 13px; transition: transform .2s; }
.teaching-create .tc-collapse svg.up { transform: rotate(180deg); }
.teaching-create .tc-main-fieldset { margin: 0; padding: 0; border: 0; min-width: 0; }
.teaching-create .tc-sr-only { position: absolute; width: 1px; height: 1px; padding: 0; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
.teaching-create .tc-block { padding: 25px 26px; }
.teaching-create .tc-step-title { display: flex; align-items: center; gap: 12px; margin-bottom: 18px; }
.teaching-create .tc-step-title > span:first-child { display: grid; place-items: center; width: 29px; height: 29px; color: #28858a; background: #edf7f6; border-radius: 8px; font-size: 11px; font-weight: 650; }
.teaching-create .tc-step-title h3 { margin: 0; font-size: 15px; color: #294b5b; }
.teaching-create .tc-step-title p { margin: 3px 0 0; font-size: 11px; color: #81939f; }
.teaching-create .tc-simulation-label { margin-left: auto; color: #8699a3; font-size: 10px; white-space: nowrap; }
.teaching-create .tc-scenarios { display: grid; grid-template-columns: repeat(4,minmax(0,1fr)); gap: 12px; }
.teaching-create .tc-scenario { position: relative; display: flex; flex-direction: column; gap: 0; min-width: 0; margin: 0; padding: 16px; border: 1px solid #dce6eb; border-radius: 10px; background: #fff; cursor: pointer; transition: border-color .15s,background .15s; }
.teaching-create .tc-scenario:hover { border-color: #8cbdbb; background: #fafdfc; }
.teaching-create .tc-scenario.active { border-color: #3f9b96; background: #f2faf8; box-shadow: inset 0 0 0 1px #3f9b9625; }
.teaching-create .tc-scenario input[type=radio] { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer; }
.teaching-create .tc-scenario:has(input:focus-visible) { outline: 3px solid #199397; outline-offset: 3px; }
.teaching-create .tc-scenario-top { display: flex; align-items: center; gap: 8px; margin-bottom: 13px; }
.teaching-create .tc-sc-icon { width: 32px; height: 32px; display: grid; place-items: center; border-radius: 9px; background: #edf4f9; color: #4384aa; }
.teaching-create .tc-sc-icon[data-kind=fire], .teaching-create .tc-sc-icon[data-kind=hazmat] { color: #b58142; background: #fbf3e8; }
.teaching-create .tc-sc-icon[data-kind=crowd], .teaching-create .tc-sc-icon[data-kind=health] { color: #8270aa; background: #f2eff8; }
.teaching-create .tc-sc-icon[data-kind=typhoon], .teaching-create .tc-sc-icon[data-kind=pollution] { color: #409387; background: #edf7f3; }
.teaching-create .tc-category { color: #82939e; font-size: 9px; flex: 1; }
.teaching-create .tc-radio-dot { flex: 0 0 12px; height: 12px; border: 1px solid #c6d7da; border-radius: 50%; }
.teaching-create .active .tc-radio-dot { border: 3px solid #238e87; background: white; }
.teaching-create .tc-scenario strong { font-size: 13px; font-weight: 600; color: #365a6a; line-height: 1.7; }
.teaching-create .tc-sc-summary { margin-top: 6px; font-size: 11px; color: #8799a2; line-height: 1.8; }
.teaching-create .tc-preview { margin-top: 18px; padding: 16px 19px; background: #f5f9fb; border: 1px solid #e1ebef; border-radius: 9px; }
.teaching-create .tc-preview-intro { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.teaching-create .tc-preview-intro strong { font-size: 13px; color: #32596a; }
.teaching-create .tc-preview-intro > span:last-child { margin-left: auto; font-size: 11px; color: #82949d; }
.teaching-create .tc-selected-tag { color: #288078; background: #e4f2ef; font-size: 10px; padding: 2px 7px; border-radius: 4px; }
.teaching-create .tc-question { margin: 9px 0; font-size: 12px; color: #597685; line-height: 1.8; }
.teaching-create .tc-course-tags { display: flex; flex-wrap: wrap; gap: 8px; }
.teaching-create .tc-course-tags span { padding: 2px 8px; background: #fff; color: #6c8894; border: 1px solid #dfe9ed; border-radius: 4px; font-size: 10px; }
.teaching-create .tc-materials { margin: 11px 0 0; padding: 0; border: 0; }
.teaching-create .tc-materials summary { font-size: 11px; color: #327d85; padding: 3px 0; }
.teaching-create .tc-materials p { font-size: 12px; color: #647c89; line-height: 1.9; margin: 10px 0; }
.teaching-create .tc-deliverables { display: flex; flex-wrap: wrap; gap: 10px; }
.teaching-create .tc-deliverables span { display: inline-flex; align-items: center; gap: 5px; font-size: 11px; color: #42877e; }
.teaching-create .tc-deliverables svg { width: 13px; height: 13px; }
.teaching-create .tc-settings { border-top: 1px solid #ebf0f2; padding-top: 24px; }
.teaching-create .tc-settings-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 32px; }
.teaching-create .tc-fields { display: grid; grid-template-columns: 1fr 1fr; align-content: start; gap: 16px; }
.teaching-create .tc-fields label { display: block; margin: 0; font-size: 12px; color: #4d6a79; }
.teaching-create .tc-wide { grid-column: 1/-1; }
.teaching-create .tc-fields input { display: block; width: 100%; height: 42px; min-height: 42px; margin-top: 7px; padding: 10px 12px; border: 1px solid #d1dfe6; border-radius: 8px; color: #335464; font-size: 13px; background: #fff; }
.teaching-create .tc-roster-note { align-self: end; padding: 0 0 2px 8px; }
.teaching-create .tc-roster-note > span { display: block; color: #8397a2; font-size: 10px; }
.teaching-create .tc-roster-note strong { display: block; color: #5e7b86; font-size: 12px; font-weight: 500; margin: 3px 0; }
.teaching-create .tc-roster-note small { font-size: 10px; color: #8d9fa7; }
.teaching-create .tc-learning { min-width: 0; }
.teaching-create .tc-goals-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 7px; }
.teaching-create .tc-goals-head label { margin: 0; font-size: 12px; color: #4d6a79; }
.teaching-create .tc-goals-head button { padding: 0; border: 0; border-radius: 0; background: transparent; color: #338981; font-size: 10px; }
.teaching-create .tc-learning textarea { margin: 0; padding: 12px 14px; background: #fbfdfd; color: #456373; border: 1px solid #d1dfe6; border-radius: 8px; font-size: 12px; line-height: 2; width: 100%; min-height: 140px; }
.teaching-create .tc-help { color: #8b9ba5; font-size: 10px; margin: 7px 0 13px; }
.teaching-create .tc-independent { display: flex; flex-direction: row; align-items: flex-start; gap: 10px; padding: 13px; margin: 0; border: 1px solid #dcece7; border-radius: 8px; background: #f5faf8; }
.teaching-create input[type=checkbox] { width: 16px; height: 16px; margin: 3px 0 0; flex-shrink: 0; accent-color: #138780; }
.teaching-create .tc-independent strong { display: block; font-size: 12px; color: #357366; font-weight: 600; }
.teaching-create .tc-independent small { display: block; font-size: 10px; color: #81988e; margin-top: 4px; line-height: 1.7; }
.teaching-create .tc-conditions { border: 0; margin: 16px 0 0; padding: 0; min-width: 0; }
.teaching-create .tc-conditions legend { padding: 0; font-size: 12px; color: #5a7583; }
.teaching-create .tc-conditions legend span { margin-left: 8px; font-size: 10px; color: #91a0a8; }
.teaching-create .tc-conditions > div { display: flex; gap: 10px; margin-top: 9px; }
.teaching-create .tc-conditions label { display: flex; flex-direction: row; gap: 7px; flex: 1; margin: 0; padding: 8px; border: 1px solid #e2eaef; border-radius: 7px; background: #fff; font-size: 11px; color: #5d7a88; }
.teaching-create .tc-conditions label:has(input:checked) { border-color: #abd3ca; background: #f3faf7; }
.teaching-create .tc-conditions small { display: block; font-size: 9px; margin-top: 3px; color: #96a6ad; }
.teaching-create .tc-footer { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 18px; padding: 20px 26px; background: #fafcfd; border-top: 1px solid #e3ecef; }
.teaching-create .tc-footer strong { font-weight: 500; font-size: 12px; color: #527281; }
.teaching-create .tc-footer p { color: #8a9ca6; font-size: 10px; margin: 4px 0 0; }
.teaching-create .tc-submit { color: #fff; background: #087e83; border: 1px solid #087e83; padding: 11px 20px; border-radius: 8px; font-size: 13px; box-shadow: 0 3px 10px #087e831b; }
.teaching-create .tc-submit:hover { background: #09636b; border-color: #09636b; }
.teaching-create .tc-error { background: #fff2ef; color: #b65343; border-radius: 8px; padding: 12px 15px; margin: 0 26px 20px; font-size: 12px; }
.teaching-create .tc-success { display: flex; align-items: flex-start; gap: 10px; margin: 18px 24px; padding: 14px 16px; background: #edf8f2; border: 1px solid #d3eade; border-radius: 9px; color: #287c60; }
.teaching-create .tc-success strong { font-size: 13px; }
.teaching-create .tc-success p { font-size: 12px; margin: 4px 0 0; color: #5b8573; }
.teaching-create .tc-empty { color: #8297a1; text-align: center; padding: 30px; background: #f5f9fa; border-radius: 8px; font-size: 12px; }
.teaching-create button:disabled { opacity: .45; cursor: not-allowed; }
.teaching-create :is(button,input,textarea,summary):focus-visible { outline: 2px solid #168f93; outline-offset: 3px; }
@media(max-width: 1200px) { .teaching-create .tc-scenarios { grid-template-columns: repeat(2,minmax(0,1fr)); }.teaching-create .tc-settings-grid { gap: 22px; }.teaching-create .tc-conditions > div { flex-wrap: wrap; }.teaching-create .tc-conditions label { min-width: 92px; } }
@media(max-width: 760px) {
  .teaching-create .tc-head { padding: 18px; gap: 10px; align-items: flex-start; }
  .teaching-create .tc-heading h2 { font-size: 16px; gap: 6px; }
  .teaching-create .tc-heading h2 span { font-size: 9px; }
  .teaching-create .tc-heading p { font-size: 11px; }
  .teaching-create .tc-collapse { padding: 4px; font-size: 0; margin-top: 9px; }
  .teaching-create .tc-block { padding: 20px 16px; }
  .teaching-create .tc-step-title { align-items: flex-start; gap: 10px; }
  .teaching-create .tc-step-title > span:first-child { flex-shrink: 0; }
  .teaching-create .tc-step-title h3 { font-size: 14px; }
  .teaching-create .tc-simulation-label { display: none; }
  .teaching-create .tc-scenarios { gap: 9px; }
  .teaching-create .tc-scenario { padding: 12px; }
  .teaching-create .tc-category { font-size: 8px; }
  .teaching-create .tc-scenario-top { gap: 5px; }
  .teaching-create .tc-scenario strong { font-size: 12px; }
  .teaching-create .tc-sc-summary { font-size: 10px; }
  .teaching-create .tc-sc-icon { width: 26px; height: 26px; flex-shrink: 0; }
  .teaching-create .tc-sc-icon svg { width: 16px; height: 16px; }
  .teaching-create .tc-preview { padding: 14px; }
  .teaching-create .tc-preview-intro { gap: 6px; }
  .teaching-create .tc-preview-intro > span:last-child { width: 100%; margin-left: 0; }
  .teaching-create .tc-settings-grid { grid-template-columns: 1fr; gap: 24px; }
  .teaching-create .tc-fields { gap: 14px; }
  .teaching-create .tc-conditions > div { flex-wrap: wrap; }
  .teaching-create .tc-conditions label { min-width: 80px; }
  .teaching-create .tc-footer { padding: 18px; gap: 14px; }
  .teaching-create .tc-submit { width: 100%; }
  .teaching-create .tc-error { margin: 0 16px 16px; }
  .teaching-create .tc-success { margin: 16px; }
}
@media(prefers-reduced-motion: reduce) { .teaching-create :is(.tc-collapse svg,.tc-scenario) { transition: none; } }

.teaching-create .tc-batch-preview { margin: 0 26px 24px; padding: 18px 20px; border: 1px solid #d9e9e6; border-radius: 10px; background: #f5faf8; }
.teaching-create .tc-batch-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.teaching-create .tc-batch-head div > span { display: block; color: #71948a; font-size: 10px; margin-bottom: 6px; }
.teaching-create .tc-batch-head strong { font-size: 13px; font-weight: 500; color: #456e69; }
.teaching-create .tc-batch-head b { color: #218176; font-weight: 600; }
.teaching-create .tc-batch-head > span { font-size: 11px; color: #839b94; }
.teaching-create .tc-batch-preview p { font-size: 11px; color: #82978f; line-height: 1.8; margin: 10px 0 0; }
.teaching-create .tc-batch-preview ul { display: grid; grid-template-columns: repeat(4,minmax(0,1fr)); gap: 9px; padding: 0; margin: 14px 0 0; list-style: none; }
.teaching-create .tc-batch-preview li { display: flex; align-items: center; gap: 8px; padding: 10px; border-radius: 7px; background: #fff; border: 1px solid #dfebe6; color: #51857a; font-size: 11px; }
.teaching-create .tc-batch-preview li span { overflow-wrap: anywhere; min-width: 0; }
.teaching-create .tc-batch-preview li small { display: block; color: #8b9e96; margin-top: 3px; }
.teaching-create .tc-batch-preview .tc-limit { color: #b16e41; }
.teaching-create .tc-created-links { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
.teaching-create .tc-created-links button { padding: 7px 10px; background: #fff; color: #418575; border: 1px solid #cde6db; font-size: 11px; text-align: left; overflow-wrap: anywhere; }
@media(max-width: 1100px) { .teaching-create .tc-batch-preview ul { grid-template-columns: 1fr 1fr; } }
@media(max-width: 760px) { .teaching-create .tc-batch-preview { margin: 0 16px 20px; padding: 16px; } }
</style>
