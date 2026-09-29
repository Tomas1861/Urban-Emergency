import {nextTick} from 'vue'
import {state,selectScenario,analyze,searchKnowledge,generateVersion,activeVersion} from './store.js'
import {scenarios} from './data.js'
export function registerShowcaseTools(router){
 const context=typeof document==='undefined'?undefined:document.modelContext
 if(!context?.registerTool)return ()=>{}
 const lifecycle=new AbortController()
 const tools=[
  {name:'get_emergency_experiment',title:'读取应急实验',description:'读取当前本地教学事件、方案和审批摘要，不改变状态。',inputSchema:{type:'object',properties:{},additionalProperties:false},annotations:{readOnlyHint:true,untrustedContentHint:true},execute:()=>({scenario:state.scenarioId,event:state.eventText,analyzed:!!state.analysis,knowledgeCount:state.knowledgeIds.length,version:activeVersion()?.number||null,approved:!!activeVersion()?.approval})},
  {name:'stage_emergency_scenario',title:'载入教学场景',description:'在本浏览器开始一个指定场景的决策流程，清除当前未完成分析和推演，保留已保存方案与报告。',inputSchema:{type:'object',properties:{scenarioId:{type:'string',enum:scenarios.map(s=>s.id)}},required:['scenarioId'],additionalProperties:false},annotations:{readOnlyHint:false},async execute(input){if(!input||!scenarios.some(s=>s.id===input.scenarioId))throw new Error('Unknown scenario');selectScenario(input.scenarioId);await router.push('/showcase/decision');await nextTick();return {scenarioId:state.scenarioId,event:state.eventText,status:'staged'}}},
  {name:'generate_emergency_draft',title:'生成教学预案草稿',description:'基于当前事件和启用的教学知识生成草稿及任务。与页面使用相同校验，不执行人工审批，不派发真实任务。',inputSchema:{type:'object',properties:{},additionalProperties:false},annotations:{readOnlyHint:false,untrustedContentHint:true},async execute(){analyze();searchKnowledge();const v=generateVersion();await router.push('/showcase/decision');await nextTick();return {version:v.number,taskCount:v.tasks.length,knowledgeCount:v.citations.length,status:'awaiting_human_review'}}}
 ]
 for(const tool of tools){try{Promise.resolve(context.registerTool(tool,{signal:lifecycle.signal})).catch(()=>{})}catch{}}
 return ()=>lifecycle.abort()
}
