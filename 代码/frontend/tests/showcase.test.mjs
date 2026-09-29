import test from 'node:test'
import assert from 'node:assert/strict'
import {scenarios,libraryItems,defaultWorkflow,objects,relations} from '../src/showcase/data.js'
import {interpretEvent,retrieve,buildPlan,validateWorkflow,estimateEvacuation,simulationPoint,resourceIssues,compileReport} from '../src/showcase/engine.js'

test('six scene fixtures are recognized, including smoke near temporary structures',()=>{
 for(const s of scenarios)assert.equal(interpretEvent(s.description).scenarioId,s.id)
 assert.throws(()=>interpretEvent(''),/输入/)
 assert.throws(()=>interpretEvent('没有具体情况的描述'),/尚未覆盖/)
})
test('every plan target and relation references an existing ontology object',()=>{
 const ids=new Set(objects.map(o=>o.id))
 for(const s of scenarios)for(const a of s.actions)assert.ok(ids.has(a[2]),a[2])
 for(const [a,b] of relations){assert.ok(ids.has(a));assert.ok(ids.has(b))}
})
test('knowledge retrieval respects scenario and enabled library scope',()=>{
 const a=interpretEvent(scenarios[0].description)
 assert.equal(retrieve(a,['scenario','plan','case','sop']).length,4)
 assert.equal(retrieve(a,['sop'])[0].id,'sop-east')
 assert.equal(retrieve(a,[]).length,0)
 assert.equal(libraryItems.length,24)
})
test('required human checkpoint and dependency ordering cannot be bypassed',()=>{
 assert.equal(validateWorkflow(defaultWorkflow),true)
 assert.throws(()=>validateWorkflow(defaultWorkflow.map(w=>({...w,enabled:w.id!=='human'}))),/启用/)
 const invalid=structuredClone(defaultWorkflow);[invalid[0],invalid[2]]=[invalid[2],invalid[0]]
 assert.throws(()=>validateWorkflow(invalid),/顺序/)
})
test('generated plan preserves the selected knowledge and workflow snapshot',()=>{
 const a=interpretEvent(scenarios[0].description),workflow=structuredClone(defaultWorkflow)
 const plan=buildPlan(a,retrieve(a,['sop','plan']),workflow)
 assert.equal(plan.tasks.length,6);assert.equal(plan.citations.length,2)
 assert.ok(plan.body.includes('sop')===false);assert.ok(plan.body.includes('SOP'))
 workflow[0].prompt='mutated';assert.notEqual(plan.workflow[0].prompt,'mutated')
 assert.throws(()=>buildPlan(a,[],workflow),/知识依据/)
})
test('resource shortfall is detected from the edited event rather than silently accepted',()=>{
 const a=interpretEvent(scenarios[0].description.replace('4名保安','2名保安'))
 const p=buildPlan(a,retrieve(a,['plan']),defaultWorkflow)
 assert.equal(a.resources.S,2)
 assert.match(resourceIssues(a,p.tasks)[0],/需要4人.*仅2人/)
})
test('route allocation improves or equals the baseline across parameter ranges',()=>{
 for(const people of [500,1480,5000])for(const compliance of [30,80,100])for(const disturbed of [false,true]){
 const params={people,compliance,north:true,west:true,disturbed}
 const baseline=estimateEvacuation({...params,optimized:false}),best=estimateEvacuation({...params,optimized:true})
 assert.ok(best.minutes<=baseline.minutes)
 assert.equal(best.northShare+best.westShare,100)
 let last=people
 for(let minute=0;minute<=best.minutes;minute++){const p=simulationPoint({...params,optimized:true},minute);assert.ok(p.remaining<=last);assert.ok(p.remaining>=0);assert.equal(p.evacuated+p.remaining,people);last=p.remaining}
 assert.equal(last,0)
 }
})
test('closed routes cannot produce a feasible clearance estimate',()=>{
 const result=estimateEvacuation({people:1480,north:false,west:false})
 assert.equal(result.minutes,null);assert.equal(result.capacity,0)
 assert.equal(simulationPoint({people:1480,north:false,west:false},30).remaining,1480)
})
test('reports snapshot evidence and do not infer task completion from simulated clearance',()=>{
 const a=interpretEvent(scenarios[0].description),p={...buildPlan(a,retrieve(a,['sop']),defaultWorkflow),id:'v-test',number:1,approval:{name:'Teacher'}}
 const run={history:[{minute:20,remaining:0,evacuated:1480}],config:{people:1480},disturbances:[],status:'completed'}
 const report=compileReport(p,run)
 assert.equal(report.tasks.filter(t=>t.status==='completed').length,0)
 assert.equal(report.evacuated,1480)
 run.history[0].remaining=100;p.tasks[0].status='completed'
 assert.equal(report.history[0].remaining,0);assert.equal(report.tasks[0].status,'pending')
})
test('local decision lifecycle preserves old approvals and invalidates edited input',async()=>{
 const memory=new Map();globalThis.localStorage={getItem:k=>memory.get(k)||null,setItem:(k,v)=>memory.set(k,v)}
 const store=await import('../src/showcase/store.js')
 store.selectScenario('east');store.analyze();store.searchKnowledge()
 const v1=store.generateVersion();store.approveVersion('教师','已核对')
 const v2=store.reviseVersion(v1.body+'\n补充现场观察要求。','增加观察')
 assert.notEqual(v1.id,v2.id);assert.ok(v1.approval);assert.equal(v2.approval,null)
 assert.throws(()=>store.approveVersion('教师',''),/核对岗位任务/)
 v2.needsTaskReview=false;store.approveVersion('教师','任务已核对')
 store.state.eventText='新的局部供电异常事件'
 assert.equal(store.state.analysis,null);assert.equal(store.activeVersion(),null)
})
