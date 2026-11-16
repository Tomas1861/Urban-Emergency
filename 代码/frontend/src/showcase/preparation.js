import {buildRiskReport} from './riskReport.js'
import {uuid} from '../uuid.js'

export function buildPreparationPlan(draft,{generation=null}={}){
  // 两份成果从相同结构化方案编制，事实、人员及措施只维护一次。
  buildRiskReport(draft,{generation})
  const show=v=>v===null||v===undefined||String(v).trim()===''?'待核实':v
  return [`# ${draft.name}活动应急预案`,
    '文件状态：草稿 · 待人工审核',
    '## 一、活动与适用范围',`${draft.name}；地点：${show(draft.location)}；时间：${show(draft.start)} 至 ${show(draft.end)}；预计观众：${show(draft.audience)}。`,draft.description,
    '## 二、组织指挥与岗位职责',`现场负责人：${show(draft.commander)}；联系方式：${show(draft.contact)}。`,
    ...draft.personnel.map(p=>`- ${p.role}：${show(p.count)} 人；负责人 ${show(p.leader)}；联络 ${show(p.contact)}；${show(p.duty)}`),
    '## 三、预防与活动前检查',...draft.risks.map(r=>`- ${r.name}（${r.area}）：${r.prevention}；责任：${r.owner}；时限：${r.deadline}。`),
    '## 四、启动与信息报送',draft.response||'响应启动、指挥关系和信息报送安排待核实。',
    '## 五、分情景应急处置',...draft.risks.flatMap((r,i)=>[`### ${i+1}. ${r.name}`,`情景与影响：${r.cause}`,`处置措施：${r.response}`,`责任岗位：${r.owner}；适用区域：${r.area}`,`参考与核验：${r.evidence||'待补充'}`]),
    '## 六、资源保障与恢复',draft.resources||'保障资源待核实。','现场条件变化时重新研判，恢复使用或恢复活动须经责任人员核实与确认。',
    '## 七、编审与引用',`编制人：${show(draft.compiler)}；拟审核人：${show(draft.reviewer)}。`,draft.attachments,
    ...(generation?[`初稿来源：${generation.model} · ${generation.generated_at}；${generation.mode==='demo'?'教学示例资料':'关联活动资料'}。`]:[]),
    '本预案与风险评估报告基于同一方案资料生成，人工修订后需核对两份成果及结构化措施的一致性。',
  ].filter(Boolean).join('\n\n')
}
export function preparationSignature(workspace){return JSON.stringify([workspace.source,workspace.body,workspace.planBody||''])}
export function preparationIsApproved(workspace){return Boolean(workspace.approval&&workspace.approval.signature===preparationSignature(workspace)&&workspace.source===JSON.stringify(workspace.draft))}
export function savePreparation(workspace){
  if(!workspace.body?.trim()||!workspace.source)throw new Error('请先生成方案成果。')
  const version={id:uuid(),number:(workspace.versions[0]?.number||0)+1,title:JSON.parse(workspace.source).name,date:new Date().toISOString(),
    body:workspace.body,planBody:workspace.planBody||'',source:workspace.source,workingDraft:workspace.draft,generation:workspace.generation||null,contextKey:workspace.contextKey||'legacy',
    approval:preparationIsApproved(workspace)?workspace.approval:null}
  const snapshot=JSON.parse(JSON.stringify(version))
  workspace.versions.unshift(snapshot);workspace.versions=workspace.versions.slice(0,30);workspace.selectedId=snapshot.id
  return snapshot
}
export function approvePreparation(workspace,name,comment,checked){
  if(!name.trim())throw new Error('请填写审核人。')
  if(!checked)throw new Error('请确认两份文档与结构化风险、人员和措施一致。')
  if(!workspace.body?.trim()||!workspace.planBody?.trim())throw new Error('请先生成风险报告与活动预案两份成果。')
  if(workspace.source!==JSON.stringify(workspace.draft))throw new Error('资料已修改，请先同步更新两份成果。')
  workspace.approval={name:name.trim(),comment:comment.trim(),date:new Date().toISOString(),signature:preparationSignature(workspace)}
  return savePreparation(workspace)
}
export function preparationKnowledge(workspace,activityId='demo'){
  const version=workspace?.versions?.find(v=>v.contextKey===activityId&&v.approval&&v.planBody&&v.approval.signature===preparationSignature(v))
  if(!version)return []
  const source=JSON.parse(version.source)
  return [{id:'preparation-'+version.id,type:'plan',scenario:'all',title:`${version.title} · 事前预案 V${version.number}`,version:String(version.number),
    source:`应急决策中心 · 事前筹备 · ${version.approval.name}确认（本地记录）`,icon:'DocumentChecked',color:'teal',
    summary:'同一活动已确认的事前预案，现场条件与资源仍须重新核实。',body:[['事前预案',version.planBody]],
    preparation:{id:version.id,number:version.number,activityId,title:version.title,approval:version.approval,risks:source.risks,personnel:source.personnel,planBody:version.planBody}}]
}
