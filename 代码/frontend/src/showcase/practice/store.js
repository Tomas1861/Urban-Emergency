import {reactive,watch} from 'vue'
import {auth} from '../../workbench/auth.js'
export const practice=reactive({exercises:[],selectedId:null,error:''})
let key='',loading=false
watch(()=>auth.user?.id,id=>{
 loading=true
 key=id?`fuxing-practice-v1:${id}`:''
 practice.exercises=[];practice.selectedId=null;practice.error=''
 if(!key){loading=false;return}
 try{const data=JSON.parse(localStorage.getItem(key)||'null');if(data?.version===1&&Array.isArray(data.exercises)){practice.exercises=data.exercises;practice.selectedId=data.selectedId}}
 catch{practice.error='本机演练数据读取失败，请保留浏览器数据并联系维护人员。'}
 loading=false
},{immediate:true})
watch(()=>[practice.exercises,practice.selectedId],()=>{
 if(!key||loading)return
 try{localStorage.setItem(key,JSON.stringify({version:1,exercises:practice.exercises,selectedId:practice.selectedId}));practice.error=''}catch{practice.error='本机存储失败，请立即导出记录；刷新可能丢失本轮修改。'}
},{deep:true,flush:'sync'})
