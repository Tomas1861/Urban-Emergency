import {defaultWorkflow} from './data.js'
import {validateWorkflow} from './engine.js'
export const cloneConfig=value=>JSON.parse(JSON.stringify(value))
export function configuration(workflow,knowledgeTypes){return cloneConfig({workflow,knowledgeTypes})}
export function validateConfiguration(config){
  const ids=config.workflow.map(n=>n.id)
  if(new Set(ids).size!==ids.length)throw Error('节点重复，请恢复默认后重新调整。')
  if(config.workflow.some(n=>!defaultWorkflow.some(d=>d.id===n.id)))throw Error('仅支持配置已接入的内置节点。')
  if(config.workflow.some(n=>!n.title?.trim()||!n.prompt?.trim()))throw Error('请填写每个节点的名称和角色目标。')
  validateWorkflow(config.workflow)
  if(!config.knowledgeTypes.length)throw Error('至少启用一类知识库。')
  return true
}
export function removeNode(config,id){
  if(id==='human')throw Error('人工审核是必要交接，不能删除或停用。')
  return {...cloneConfig(config),workflow:cloneConfig(config.workflow.filter(n=>n.id!==id))}
}
export function restoreNode(config,node,index){
  const restored=cloneConfig(config)
  if(restored.workflow.some(n=>n.id===node.id))return restored
  restored.workflow.splice(Math.max(0,Math.min(index,restored.workflow.length)),0,cloneConfig(node))
  return restored
}
