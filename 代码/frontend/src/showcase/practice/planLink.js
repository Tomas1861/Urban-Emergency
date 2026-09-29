export const planScenario={rain:'weather',power:'power'}
export function snapshotPlan(plan,scenarioId){
 if(!plan)throw Error('请先选择决策中心的教学方案')
 if(plan.scenarioId!==planScenario[scenarioId])throw Error('方案场景与演练场景不匹配')
 if(!plan.approval||plan.needsTaskReview)throw Error('请先核对岗位任务并完成教学方案审核')
 if(plan.approval.versionId!==plan.id)throw Error('审核记录与方案版本不一致')
 return JSON.parse(JSON.stringify({id:plan.id,number:plan.number,scenarioId:plan.scenarioId,body:plan.body,tasks:plan.tasks,citations:plan.citations,approval:plan.approval,workflow:plan.workflow,preparation:plan.preparation,createdAt:plan.createdAt,linkedAt:new Date().toISOString(),source:'local-teaching-decision'}))
}
