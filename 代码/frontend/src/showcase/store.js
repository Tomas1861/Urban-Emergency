import { reactive, watch } from 'vue'
import {uuid} from '../uuid.js'
import {safeShowcaseSnapshot,cleanLegacyCaches} from './cachePolicy.js'
cleanLegacyCaches(localStorage)
import { scenarios, defaultWorkflow } from './data.js'
import { interpretEvent, retrieve, buildPlan, compileReport,resourceIssues } from './engine.js'
import {preparationKnowledge} from './preparation.js'
const KEY='fuxing-showcase-v1'+(globalThis.sessionStorage?.getItem('fuxing-user')?':'+globalThis.sessionStorage.getItem('fuxing-user'):'')
const fresh=()=>({cohort:'默认演示组',scenarioId:'east',eventText:scenarios[0].description,analysis:null,knowledgeIds:[],knowledgeTypes:['scenario','plan','case','sop'],versions:[],activeVersionId:null,customKnowledge:[],objectEvidence:{},workflow:JSON.parse(JSON.stringify(defaultWorkflow)),workflowDraft:null,workflowHistory:[],workflowRevision:0,run:null,runHistory:[],reports:[],activityLog:[]})
let saved
try{saved=safeShowcaseSnapshot(JSON.parse(localStorage.getItem(KEY)||'null')||{})}catch{}
export const state=reactive({...fresh(),...(saved&&Array.isArray(saved.versions)&&Array.isArray(saved.workflow)?saved:{})})
if(state.run?.status==='running')state.run.status='paused'
export const ui=reactive({toast:'',toastType:'success'})
let toastTimer
export function notify(text,type='success'){ui.toast=text;ui.toastType=type;clearTimeout(toastTimer);toastTimer=setTimeout(()=>ui.toast='',4200)}
watch(state,()=>{try{localStorage.setItem(KEY,JSON.stringify(safeShowcaseSnapshot(state)))}catch{notify('本地存储空间不足，请导出报告后清理实验。','error')}},{deep:true})
watch(()=>state.eventText,(text)=>{if(state.analysis&&state.analysis.description!==text){archiveCurrentRun();state.analysis=null;state.knowledgeIds=[];state.activeVersionId=null;state.run=null}},{flush:'sync'})
export function archiveCurrentRun(){if(!state.run)return;if(!state.runHistory.some(r=>r.startedAt===state.run.startedAt&&r.planId===state.run.planId)){state.runHistory.unshift(JSON.parse(JSON.stringify(state.run)));state.runHistory=state.runHistory.slice(0,20)}}
export function activeVersion(){return state.versions.find(v=>v.id===state.activeVersionId)||null}
function log(message){state.activityLog.unshift({time:new Date().toISOString(),message});state.activityLog=state.activityLog.slice(0,40)}
export function selectScenario(id){archiveCurrentRun();const s=scenarios.find(s=>s.id===id);if(!s)return;state.scenarioId=id;state.eventText=s.description;state.analysis=null;state.knowledgeIds=[];state.activeVersionId=null;state.run=null;log('载入教学场景：'+s.title)}
export function analyze(){archiveCurrentRun();state.analysis=interpretEvent(state.eventText);state.scenarioId=state.analysis.scenarioId;state.knowledgeIds=[];state.activeVersionId=null;state.run=null;log('事件理解完成，关联 '+state.analysis.object);return state.analysis}
export function decisionKnowledge(){return [...state.customKnowledge,...preparationKnowledge(state.preActivity,'demo')]}
export function searchKnowledge(){if(!state.analysis)throw new Error('请先完成事件理解。');const results=retrieve(state.analysis,state.knowledgeTypes,decisionKnowledge());state.knowledgeIds=results.map(k=>k.id);log('检索到 '+results.length+' 条适用教学依据');return results}
export function generateVersion(){if(state.versions.length>=100)throw Error('本机方案已达100份，请先导出并清理不用的演示组');archiveCurrentRun();const found=retrieve(state.analysis,state.knowledgeTypes,decisionKnowledge()).filter(k=>state.knowledgeIds.includes(k.id));const plan=buildPlan(state.analysis,found,state.workflow);const preparation=found.find(k=>k.preparation)?.preparation;const v={...plan,preparation:preparation?JSON.parse(JSON.stringify(preparation)):null,id:'V-'+uuid(),number:Math.max(0,...state.versions.map(v=>v.number||0))+1,createdAt:new Date().toISOString(),reason:'教学模板编译',cohort:state.cohort||'默认演示组',approval:null,eventText:state.eventText};if(preparation)v.body+='\n\n## 八、引用的事前准备方案\n事前方案 V'+preparation.number+' · '+preparation.title+'。以下为确认版本的资料快照，须结合现场状态重新核实，未自动转为已批准任务。\n\n'+preparation.risks.map(r=>`- ${r.name}：事前管控 ${r.prevention}；应对 ${r.response}；责任 ${r.owner}。`).join('\n');state.versions.unshift(v);state.activeVersionId=v.id;state.run=null;log('生成方案 V'+v.number+(preparation?'，引用事前方案 V'+preparation.number:''));return v}
export function reviseVersion(body,reason){if(state.versions.length>=100)throw Error('本机方案已达100份，请先导出并清理不用的演示组');archiveCurrentRun();const old=activeVersion();if(!old)throw new Error('尚无可修改的方案。');if(!body.trim())throw new Error('方案内容不能为空。');if(body===old.body)throw new Error('方案没有变化，无需创建新版本。');const v={...JSON.parse(JSON.stringify(old)),id:'V-'+uuid(),number:Math.max(0,...state.versions.map(v=>v.number||0))+1,body,createdAt:new Date().toISOString(),reason:reason||'人工修订',approval:null,needsTaskReview:true};state.versions.unshift(v);state.activeVersionId=v.id;state.run=null;log('保存人工修订 V'+v.number+'，等待任务核对和审核');return v}
export function approveVersion(name,comment){const v=activeVersion();if(!v)throw new Error('尚无待审方案。');if(v.needsTaskReview)throw new Error('正文发生修改，请先核对岗位任务并确认一致。');if(!name.trim())throw new Error('请填写演示审核人。');const issues=resourceIssues(v.analysis,v.tasks);if(issues.length)throw new Error(issues.join(' '));v.approval={name:name.trim(),comment:comment||'已核对示例任务与授权边界',date:new Date().toISOString(),versionId:v.id};log('方案 V'+v.number+' 已由 '+name+' 确认（演示）');notify('当前版本已审核，可进入虚拟推演。')}
export function rejectVersion(reason){const v=activeVersion();if(v){v.approval=null;v.rejection=reason||'需要补充核查与方案修改';log('方案退回：'+v.rejection);notify('方案已退回，修改后可重新送审。')}}
export function saveReport(){const v=activeVersion();if(!v)throw new Error('请先生成一份方案。');if(!state.workflow.find(w=>w.id==='report')?.enabled)throw new Error('请先在Agent实验室启用复盘评价节点。');const report=compileReport(v,state.run?.planId===v.id?state.run:null);state.reports.unshift(report);state.reports=state.reports.slice(0,30);log('已生成复盘报告');return report}
export function download(filename,content,type='text/markdown;charset=utf-8'){const blob=new Blob([content],{type});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=filename;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)}
