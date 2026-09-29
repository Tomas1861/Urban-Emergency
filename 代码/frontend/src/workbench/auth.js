import {reactive} from 'vue'
import http from '../api/client.js'
export const auth=reactive({user:null})
export async function loadIdentity(){
  try{auth.user=await http.get('/api/auth/me',{silent:true});sessionStorage.setItem('fuxing-user',auth.user.id)}
  catch(error){if(error.response?.status===401){auth.user=null;sessionStorage.removeItem('fuxing-user')}else throw error}
  return auth.user
}
export const dutyNames={executor:'我的当班',coordinator:'协同调度',reviewer:'审核台',knowledge:'应急经验库'}
export function defaultSection(user){
  if(user.admin)return 'dispatch'
  const ds=new Set(user.activities.flatMap(a=>a.duties))
  return ds.has('executor')?'tasks':ds.has('coordinator')?'dispatch':ds.has('reviewer')?'reviews':ds.has('knowledge')?'experience':'tasks'
}
