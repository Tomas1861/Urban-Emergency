<script setup>
import {useRoute,useRouter} from 'vue-router'
const route=useRoute(),router=useRouter()
function retry(){const target=String(route.query.returnTo||'/workbench');router.replace(target.startsWith('/')&&!target.startsWith('//')&&!target.startsWith('/connection-error')?target:'/workbench')}
</script>
<template><main style="max-width:600px;margin:12vh auto;padding:28px"><h1>暂时无法连接服务</h1><p>尚不能确认登录状态，请检查服务或网络后重试。不会把连接故障当作退出登录。</p><button @click="retry">重新连接并返回原页面</button><router-link to="/login" style="margin-left:20px">返回登录页</router-link></main></template>
