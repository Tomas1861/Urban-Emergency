<script setup>
import {nextTick, ref} from 'vue'
import {User, ArrowDown, View, Hide, Plus, Check, Reading} from '@element-plus/icons-vue'
import http from '../api/client.js'

const props = defineProps({disabled: Boolean})
const open = ref(false), saving = ref(false), visible = ref(false)
const username = ref(''), password = ref(''), created = ref(''), error = ref('')
const fields = ref({}), usernameInput = ref(null), passwordInput = ref(null)

function toggle() {
  open.value = !open.value
  if (!open.value) visible.value = false
}
async function clear() {
  username.value = ''; password.value = ''; visible.value = false
  fields.value = {}; error.value = ''; created.value = ''
  await nextTick()
  usernameInput.value?.focus()
}
async function createTeacher() {
  if (saving.value || props.disabled) return
  error.value = ''; created.value = ''; fields.value = {}
  const name = username.value.trim()
  if (name.length < 2 || name.length > 64 || !/^[\p{L}\p{N}_.@-]+$/u.test(name)) {
    fields.value.username = '请输入 2–64 位文字、字母、数字或 _ . @ -，不含空格。'
  }
  if (password.value.length < 5 || password.value.length > 128) {
    fields.value.password = '初始密码需为 5–128 位。'
  }
  if (Object.keys(fields.value).length) {
    await nextTick()
    ;(fields.value.username ? usernameInput.value : passwordInput.value)?.focus()
    return
  }
  saving.value = true
  try {
    const result = await http.post('/api/teaching/teachers', {username: name, password: password.value}, {silent: true})
    created.value = result.username
    username.value = ''; password.value = ''; visible.value = false
  } catch (e) {
    error.value = e.response?.data?.message || e.response?.data?.detail?.[0]?.msg || '创建未完成，请检查连接后重试。'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section class="teacher-account" :class="{'is-open': open}" aria-label="教师账号设置">
    <button type="button" class="ta-toggle" :aria-expanded="open" aria-controls="teacher-account-form" @click="toggle">
      <span class="ta-icon"><User aria-hidden="true"/></span>
      <span class="ta-heading">
        <span class="ta-title">创建独立教师账号 <span class="ta-badge">管理员配置</span></span>
        <span class="ta-subtitle">为授课教师开通独立入口，组织课堂与评价学生</span>
      </span>
      <span class="ta-expand">{{open ? '收起' : '展开设置'}}<ArrowDown aria-hidden="true"/></span>
    </button>

    <div v-show="open" id="teacher-account-form" class="ta-body">
      <aside class="ta-purpose">
        <span class="ta-purpose-label"><Reading aria-hidden="true"/> 教师工作空间</span>
        <h3>一位教师，一个独立教学入口</h3>
        <p>教师从统一登录页进入，管理自己的课堂，持续跟踪学生的判断、行动与改进。</p>
        <ul>
          <li><Check aria-hidden="true"/>组织分组与岗位实践</li>
          <li><Check aria-hidden="true"/>发布情境与控制演练进程</li>
          <li><Check aria-hidden="true"/>查看个人成果、评价与复盘</li>
        </ul>
        <span class="ta-scope">账号角色固定为教师</span>
      </aside>

      <form class="ta-form" novalidate :aria-busy="saving" @submit.prevent="createTeacher">
        <fieldset :disabled="saving || disabled">
          <legend>登录信息</legend>
          <div class="ta-fields">
            <div class="ta-field">
              <label for="teacher-username">教师账号 <span>必填</span></label>
              <input id="teacher-username" ref="usernameInput" v-model="username" name="teacher-username"
                autocomplete="off" autocapitalize="none" :spellcheck="false" maxlength="64" required
                placeholder="例如 teacher_zhang" :aria-invalid="!!fields.username"
                :aria-describedby="fields.username ? 'teacher-username-error' : 'teacher-username-help'"
                @input="fields.username = ''; error = ''; created = ''"/>
              <p v-if="fields.username" id="teacher-username-error" class="ta-field-error">{{fields.username}}</p>
              <p v-else id="teacher-username-help" class="ta-help">2–64 位，支持文字、字母、数字及 _ . @ -</p>
            </div>
            <div class="ta-field">
              <label for="teacher-password">教师初始密码 <span>必填</span></label>
              <div class="ta-password">
                <input id="teacher-password" ref="passwordInput" v-model="password" name="teacher-password"
                  :type="visible ? 'text' : 'password'" autocomplete="new-password" maxlength="128" required
                  placeholder="设置至少 5 位密码" :aria-invalid="!!fields.password"
                  :aria-describedby="fields.password ? 'teacher-password-error' : 'teacher-password-help'"
                  @input="fields.password = ''; error = ''; created = ''"/>
                <button type="button" class="ta-visibility" :aria-label="visible ? '隐藏密码' : '显示密码'"
                  :aria-pressed="visible" @click="visible = !visible"><component :is="visible ? Hide : View" aria-hidden="true"/></button>
              </div>
              <p v-if="fields.password" id="teacher-password-error" class="ta-field-error">{{fields.password}}</p>
              <p v-else id="teacher-password-help" class="ta-help">创建后，将账号和初始密码交给授课教师。</p>
            </div>
          </div>
          <p v-if="error" class="ta-error" role="alert">{{error}}</p>
          <div class="ta-footer">
            <span>通过复兴小智统一登录页进入课堂</span>
            <div class="ta-actions">
              <button type="button" class="ta-reset" @click="clear">清空</button>
              <button type="submit" class="ta-submit"><Plus v-if="!saving" aria-hidden="true"/><span>{{saving ? '正在创建…' : '创建教师账号'}}</span></button>
            </div>
          </div>
        </fieldset>
        <div v-if="created" class="ta-success" role="status">
          <Check aria-hidden="true"/>
          <div><strong>教师账号已创建：{{created}}</strong><p>教师可使用该账号和刚设置的密码登录，开始创建教学活动。</p></div>
        </div>
      </form>
    </div>
  </section>
</template>

<style scoped>
.teacher-account { margin: 18px 0; border: 1px solid #d9e6e9; border-radius: 14px; background: #fff; box-shadow: 0 4px 18px #153d4e04; overflow: hidden; }
.teacher-account .ta-toggle { display: flex; align-items: center; gap: 14px; width: 100%; padding: 20px 24px; border: 0; border-radius: 0; background: #fff; text-align: left; color: #203b4c; }
.teacher-account .ta-toggle:hover { background: #f7fbfb; }
.teacher-account .ta-icon { flex: 0 0 44px; height: 44px; display: grid; place-items: center; border-radius: 12px; background: #e8f4f3; color: #087e83; }
.teacher-account svg { width: 18px; height: 18px; flex-shrink: 0; }
.teacher-account .ta-icon svg { width: 22px; height: 22px; }
.teacher-account .ta-heading { flex: 1; min-width: 0; }
.teacher-account .ta-title { display: flex; align-items: center; flex-wrap: wrap; gap: 10px; font-size: 16px; font-weight: 650; line-height: 1.6; }
.teacher-account .ta-badge { font-size: 10px; font-weight: 500; border: 1px solid #dce6ec; background: #f5f8fa; color: #637989; padding: 1px 7px; border-radius: 5px; }
.teacher-account .ta-subtitle { display: block; margin-top: 4px; font-size: 12px; font-weight: 400; line-height: 1.7; color: #6a7f8c; }
.teacher-account .ta-expand { display: flex; align-items: center; gap: 8px; white-space: nowrap; font-size: 12px; color: #337b80; }
.teacher-account .ta-expand svg { width: 14px; height: 14px; transition: transform .2s; }
.teacher-account.is-open .ta-expand svg { transform: rotate(180deg); }
.teacher-account .ta-body { display: grid; grid-template-columns: minmax(230px, .8fr) minmax(0, 1.5fr); border-top: 1px solid #e5edef; }
.teacher-account .ta-purpose { padding: 26px; background: linear-gradient(145deg, #eff7f6, #f7fafb); border-right: 1px solid #e2edec; }
.teacher-account .ta-purpose-label { display: flex; align-items: center; gap: 8px; color: #35878a; font-size: 11px; font-weight: 600; letter-spacing: .5px; }
.teacher-account .ta-purpose h3 { margin: 14px 0 10px; font-size: 16px; color: #294d59; line-height: 1.7; }
.teacher-account .ta-purpose p { margin: 0; color: #647f86; font-size: 12px; line-height: 1.9; }
.teacher-account .ta-purpose ul { margin: 18px 0; padding: 0; list-style: none; }
.teacher-account .ta-purpose li { display: flex; align-items: center; gap: 9px; padding: 4px 0; color: #486873; font-size: 12px; }
.teacher-account .ta-purpose li svg { color: #178a7d; width: 15px; height: 15px; }
.teacher-account .ta-scope { font-size: 11px; color: #6b8589; }
.teacher-account .ta-form { min-width: 0; padding: 26px; align-self: center; }
.teacher-account .ta-form fieldset { border: 0; padding: 0; margin: 0; min-width: 0; }
.teacher-account .ta-form legend { padding: 0; margin-bottom: 18px; font-size: 13px; font-weight: 600; color: #354f60; }
.teacher-account .ta-fields { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.teacher-account .ta-field { min-width: 0; }
.teacher-account .ta-field label { display: flex; flex-direction: row; align-items: center; gap: 8px; margin: 0 0 8px; color: #395262; font-size: 12px; }
.teacher-account .ta-field label span { color: #8b9ca6; font-size: 10px; }
.teacher-account .ta-field input { display: block; width: 100%; height: 44px; min-height: 44px; margin: 0; padding: 10px 12px; border: 1px solid #cfdde3; border-radius: 8px; background: #fff; color: #254650; font-size: 13px; }
.teacher-account .ta-field input::placeholder { color: #96a5ae; }
.teacher-account .ta-field input[aria-invalid=true] { border-color: #c1604c; }
.teacher-account .ta-field .ta-help, .teacher-account .ta-field .ta-field-error { margin: 8px 0 0; font-size: 11px; line-height: 1.7; color: #7c909d; }
.teacher-account .ta-field .ta-field-error { color: #b94c3d; }
.teacher-account .ta-password { position: relative; }
.teacher-account .ta-password input { padding-right: 46px; }
.teacher-account .ta-visibility { position: absolute; right: 2px; top: 2px; width: 40px; height: 40px; padding: 0; border: 0; background: transparent; color: #64808e; }
.teacher-account .ta-visibility:hover { background: #f0f6f6; color: #087e83; }
.teacher-account .ta-footer { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 14px; margin-top: 26px; padding-top: 20px; border-top: 1px solid #edf1f4; }
.teacher-account .ta-footer > span { font-size: 11px; color: #83949f; }
.teacher-account .ta-actions { display: flex; gap: 10px; margin-left: auto; }
.teacher-account .ta-reset { background: #fff; color: #617886; border: 1px solid #d7e2e8; }
.teacher-account .ta-submit { min-height: 40px; color: #fff; background: #087e83; border: 1px solid #087e83; border-radius: 8px; padding: 9px 16px; box-shadow: 0 3px 8px #087e8318; }
.teacher-account .ta-submit:hover { background: #09636b; border-color: #09636b; }
.teacher-account .ta-error { padding: 10px 12px; margin: 16px 0 0; border-radius: 8px; background: #fff3ef; color: #b3493c; font-size: 12px; }
.teacher-account .ta-success { display: flex; align-items: flex-start; gap: 10px; margin-top: 18px; padding: 14px; border: 1px solid #d4e9de; border-radius: 9px; background: #f0faf5; color: #23765e; overflow-wrap: anywhere; }
.teacher-account .ta-success strong { font-size: 13px; font-weight: 600; }
.teacher-account .ta-success p { margin: 4px 0 0; font-size: 12px; color: #577c6e; line-height: 1.7; }
.teacher-account :is(button,input):focus-visible { outline: 2px solid #168f93; outline-offset: 3px; }
.teacher-account .ta-toggle:focus-visible { outline-offset: -4px; }
.teacher-account button:disabled { cursor: not-allowed; opacity: .5; }
@media(max-width: 1150px) { .teacher-account .ta-fields { grid-template-columns: 1fr; gap: 16px; } }
@media(max-width: 760px) {
  .teacher-account .ta-toggle { padding: 16px; gap: 12px; align-items: flex-start; }
  .teacher-account .ta-title { font-size: 14px; gap: 5px; }
  .teacher-account .ta-subtitle { font-size: 11px; }
  .teacher-account .ta-expand { font-size: 0; gap: 0; margin-top: 14px; }
  .teacher-account .ta-body { grid-template-columns: 1fr; }
  .teacher-account .ta-purpose { padding: 20px; border-right: 0; border-bottom: 1px solid #e2edec; }
  .teacher-account .ta-purpose ul { margin: 12px 0; }
  .teacher-account .ta-form { padding: 20px; }
  .teacher-account .ta-footer { margin-top: 20px; }
  .teacher-account .ta-actions { width: 100%; }
  .teacher-account .ta-submit { flex: 1; }
}
@media(prefers-reduced-motion: reduce) { .teacher-account .ta-expand svg { transition: none; } }
</style>
