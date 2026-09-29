export const incidentStages=[
 {name:'event-editor',label:'事件核查',hint:'记录现场事实、来源与待核问题'},
 {name:'knowledge-selection',label:'依据检索',hint:'选择适用预案与已审核经验'},
 {name:'plan-editor',label:'方案编制',hint:'小智生成初稿，人工修改后进入独立审核'},
 {name:'task-board',label:'任务编排',hint:'依据已审核方案编排任务，再由调度分配到人'},
 {name:'execution-panel',label:'执行与验收',hint:'查看进度，岗位执行与验收统一在工作台完成'},
 {name:'report-editor',label:'事件复盘',hint:'汇总事件结果，报告审核与经验发布分别留痕'},
]
export function eventStage(status){
 if(status==='EVENT_CLOSED'||status?.startsWith('REPORT_'))return 'report-editor'
 if(['TASKS_CONFIRMED','TASKS_EXECUTING'].includes(status))return 'execution-panel'
 if(['PLAN_CONFIRMED','TASKS_GENERATING','TASKS_DRAFTED'].includes(status))return 'task-board'
 if(['KNOWLEDGE_SELECTED','PLAN_GENERATING','PLAN_DRAFTED'].includes(status))return 'plan-editor'
 if(['EVENT_CONFIRMED','KNOWLEDGE_RETRIEVING'].includes(status))return 'knowledge-selection'
 return 'event-editor'
}
export function eventEntry(event){const name=eventStage(event.status);return {name,params:{id:event.id},query:{activity:event.activity_id}}}
export function canReviewEvent(status){return status==='EVENT_CLOSED'||status?.startsWith('REPORT_')}
