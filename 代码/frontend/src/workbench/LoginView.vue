<script setup>
import {ref,onMounted} from 'vue'
import http from '../api/client.js'
import './workbench.css'
import BrainIdentity from './BrainIdentity.vue'
const setup=ref(false),ready=ref(false),busy=ref(false),error=ref(''),username=ref(''),password=ref('')
async function checkBackend(){ready.value=false;error.value='';try{setup.value=(await http.get('/api/auth/setup-status',{silent:true,timeout:8000})).needs_setup;ready.value=true}catch{error.value='暂时无法连接服务，请点击重新连接。'}}
onMounted(checkBackend)
async function submit(){
  busy.value=true;error.value=''
  try{
    const user=await http.post('/api/auth/'+(setup.value?'setup':'login'),{username:username.value,password:password.value},{silent:true})
    sessionStorage.setItem('fuxing-user',user.id)
    // A full navigation clears the previous account's in-memory draft state.
    window.location.assign('/workbench')
  }catch(e){error.value=e.response?.data?.message||e.response?.data?.detail?.[0]?.msg||'登录失败，请重试'}
  finally{busy.value=false}
}
</script>
<template>
<div class="fx-login fx">
  <BrainIdentity />
  <section class="fx-login-panel"><div class="fx-login-form"><span class="fx-pill">统一身份 · 按职责协同</span><h2>{{setup?'开启复兴小智':'欢迎回到工作台'}}</h2><p>{{setup?'首次使用，请创建管理员账号。随后可添加人员并分配活动职责。':'使用管理员分配的账号登录，小智会带你进入对应岗位。'}}</p><form @submit.prevent="submit"><label>账号<input v-model="username" autocomplete="username" required minlength="2" maxlength="64" placeholder="输入账号"/></label><label>密码<input v-model="password" type="password" :autocomplete="setup?'new-password':'current-password'" required minlength="5" maxlength="128" placeholder="至少 5 位"/></label><p v-if="error" class="fx-error" role="alert">{{error}}</p><button v-if="!ready&&error" type="button" @click="checkBackend">重新连接</button><button class="fx-primary" :disabled="busy||!ready">{{busy?'正在验证…':setup?'创建管理员并进入':'登录工作台 →'}}</button></form><small>任务与操作由活动职责授权。方案批准、现场验收和经验发布均保留责任人记录。</small></div></section>
</div>
</template>
