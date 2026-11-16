<script setup>
import {cleanLegacyCaches} from "../showcase/cachePolicy.js"
cleanLegacyCaches(localStorage)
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
    window.location.assign(user.admin?'/showcase/overview':'/workbench')
  }catch(e){error.value=e.response?.data?.message||e.response?.data?.detail?.[0]?.msg||'登录失败，请重试'}
  finally{busy.value=false}
}
</script>
<template>
<main class="lg fx">
  <div class="lg-left"><BrainIdentity /></div>
  <section class="lg-right" aria-label="登录复兴小智">
    <div class="lg-wrap">
      <div class="lg-tag"><span>统一身份 · 按职责协同</span></div>
      <h2>{{setup?'开启复兴小智':'进入智能协同空间'}}</h2>
      <p class="lg-sub">{{setup?'首次使用，请创建管理员账号。随后可添加人员并分配活动职责。':'从这里连接你的岗位、任务与团队。'}}</p>
      <form @submit.prevent="submit">
        <label>账号<input v-model="username" autocomplete="username" required minlength="2" maxlength="64" placeholder="输入账号"/></label>
        <label>密码<input v-model="password" type="password" :autocomplete="setup?'new-password':'current-password'" required minlength="5" maxlength="128" placeholder="输入登录密码"/></label>
        <p v-if="error" class="lg-error" role="alert">{{error}}</p>
        <button v-if="!ready&&error" type="button" class="lg-ghost" @click="checkBackend">重新连接</button>
        <button class="lg-primary" :disabled="busy||!ready">{{busy?'正在验证…':setup?'创建管理员并进入':'登录工作台 →'}}</button>
      </form>
      <div class="lg-assure"><i></i><small>身份有授权 · 行动有依据 · 过程可追溯</small></div>
      <div class="lg-dest"><span>岗位协同</span><i></i><span>教学实践</span><i></i><span>学习评价</span></div>
    </div>
    <footer>量子城市 · 复兴岛应急管理协同平台</footer>
  </section>
</main>
</template>

<style scoped>
.lg{min-height:100svh;display:grid;grid-template-columns:minmax(0,1.38fr) minmax(400px,1fr);background:#fff}
.lg-left{position:relative;isolation:isolate;min-width:0;background:radial-gradient(ellipse at 24% 65%,#0e304a 0,transparent 53%),radial-gradient(ellipse at 86% 22%,#173540 0,transparent 44%),#060f1d}
.lg-left:before{content:'';position:absolute;inset:0;z-index:-1;pointer-events:none;background-image:radial-gradient(#9dc9cf26 .6px,transparent .8px);background-size:30px 30px;mask-image:linear-gradient(transparent,#0009,transparent)}
.lg-right{position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:56px clamp(28px,5vw,88px) 64px;background:#fff;color:#24343d;min-width:0}
.lg-wrap{width:100%;max-width:380px}
.lg-tag span{display:inline-block;font-size:11px;letter-spacing:.06em;color:#2d7f77;background:#eef6f4;border:1px solid #d4e7e2;border-radius:5px;padding:4px 10px}
.lg-right h2{font-size:28px;font-weight:600;letter-spacing:.5px;margin:26px 0 8px;line-height:1.3}
.lg-sub{margin:0 0 30px;font-size:13px;line-height:1.8;color:#7d8993}
.lg-right form{display:grid;gap:20px}.lg-right label{display:grid;gap:8px;font-size:12px;color:#66777f;font-weight:500}
.lg-right input{height:44px;padding:0 14px;border:1px solid #d9e1e5;border-radius:8px;background:#fff;color:#24343d;font:inherit;font-size:14px;transition:border-color .15s,box-shadow .15s}
.lg-right input::placeholder{color:#b3bec5}.lg-right input:focus{outline:none;border-color:#16857f;box-shadow:0 0 0 3px #16857f1f}
.lg-error{margin:0;padding:9px 12px;border-radius:8px;background:#fdecea;color:#b3261e;font-size:12.5px}
.lg-primary,.lg-ghost{height:46px;border-radius:8px;font:inherit;font-size:14px;font-weight:600;letter-spacing:.5px;cursor:pointer;transition:background .15s,opacity .15s}
.lg-primary{border:0;background:#0f6f6c;color:#fff;box-shadow:0 6px 16px #0f6f6c26}.lg-primary:hover:not(:disabled){background:#0b5f5c}.lg-primary:disabled{opacity:.55;cursor:default;box-shadow:none}
.lg-ghost{border:1px solid #d9e1e5;background:#fff;color:#4e616d}
.lg-assure{display:flex;align-items:center;gap:9px;margin-top:26px;padding-top:20px;border-top:1px solid #edf1f3}.lg-assure i{width:6px;height:6px;border-radius:50%;background:#16857f}.lg-assure small{font-size:12px;color:#7d8993}
.lg-dest{display:flex;align-items:center;gap:12px;margin-top:18px;font-size:11px;color:#9aa6ae;letter-spacing:.08em}.lg-dest i{width:3px;height:3px;border-radius:50%;background:#c9d3d8}
.lg-right footer{position:absolute;left:0;right:0;bottom:24px;text-align:center;font-size:11px;color:#b0bbc2;letter-spacing:.04em}
.lg button:focus-visible{outline:2px solid #16857f;outline-offset:2px}
@media(max-width:1100px) and (min-width:761px){.lg{grid-template-columns:minmax(0,1.1fr) minmax(340px,1fr)}.lg-right{padding:40px 28px 64px}.lg-right h2{font-size:24px}}
@media(max-width:760px){.lg{grid-template-columns:1fr}.lg-right{padding:34px 24px 72px;align-items:flex-start}.lg-wrap{max-width:460px;margin:0 auto}.lg-right h2{font-size:25px}}
@media(prefers-reduced-motion:reduce){.lg-right input,.lg-primary,.lg-ghost{transition:none}}
</style>
