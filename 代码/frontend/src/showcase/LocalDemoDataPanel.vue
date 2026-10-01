<script setup>
import {ref,computed} from 'vue'
import {state,download,archiveCurrentRun} from './store.js'
import {cleanDemoGroup} from './demoGroups.js'
import {practice} from './practice/store.js'
const name=ref(state.cohort||'默认演示组'),exported=ref(false)
const group=computed(()=>state.cohort||'默认演示组')
function select(){if(!name.value.trim())return;archiveCurrentRun();state.cohort=name.value.trim();state.activeVersionId=null;state.run=null;practice.selectedId=null;exported.value=false}
function backup(){download('本机演示数据备份.json',JSON.stringify({versions:state.versions,exercises:practice.exercises,reports:state.reports,runHistory:state.runHistory},null,2),'application/json');exported.value=true}
function clean(){if(!exported.value||!window.confirm('请确认备份已下载。清理当前演示组的本机方案与演练，服务器课堂数据不受影响。'))return;const result=cleanDemoGroup(state,practice,group.value);for(const k of ['versions','activeVersionId','run','runHistory'])state[k]=result[k];practice.exercises=result.exercises;practice.selectedId=null;exported.value=false}
</script>
<template><details class="local-data"><summary>本机演示分组与数据管理（不用于多人课堂成绩）</summary><p>当前演示组：{{group}}。旧未标记版本归入“默认演示组”；分组用于同账号筛选，不是访问权限隔离。</p><label>演示组名称<input v-model="name" maxlength="100"/></label><button @click="select">切换演示组</button><p>本机方案 {{state.versions.length}} / 100；本机演练 {{practice.exercises.length}} / 100。</p><button @click="backup">导出全部本机方案与演练</button><button :disabled="!exported" @click="clean">清理当前演示组</button></details></template>
<style scoped>.local-data{padding:16px;margin:16px 0;border:1px solid #cadbd8;border-radius:8px;background:#f4f8f8;color:#254650}.local-data button,.local-data input{padding:8px;margin:6px;border:1px solid #bfd2d0;border-radius:6px}.local-data p{font-size:13px;line-height:1.8}</style>
