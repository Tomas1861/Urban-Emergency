export const demoGroup=item=>item?.cohort||'默认演示组'
export function cleanDemoGroup(state,practice,group){
 const ids=new Set(state.versions.filter(v=>demoGroup(v)===group).map(v=>v.id))
 return {versions:state.versions.filter(v=>demoGroup(v)!==group),exercises:practice.exercises.filter(v=>demoGroup(v)!==group),activeVersionId:ids.has(state.activeVersionId)?null:state.activeVersionId,run:ids.has(state.run?.planId)?null:state.run,runHistory:state.runHistory.filter(r=>!ids.has(r.planId))}
}
