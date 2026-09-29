import test from 'node:test'
import assert from 'node:assert/strict'
import {newRiskDraft,buildRiskReport} from '../src/showcase/riskReport.js'
import {buildPreparationPlan,savePreparation,approvePreparation,preparationIsApproved,preparationKnowledge} from '../src/showcase/preparation.js'

function workspace(){const draft=newRiskDraft();draft.name='教学音乐节';return {draft,source:JSON.stringify(draft),body:buildRiskReport(draft).body,planBody:buildPreparationPlan(draft),contextKey:'demo',versions:[],selectedId:null,approval:null}}
test('preparation outputs share facts and safeguards',()=>{
 const w=workspace();assert.match(w.body,/教学音乐节/);assert.match(w.planBody,/教学音乐节活动应急预案/)
 for(const risk of w.draft.risks){assert.ok(w.body.includes(risk.response));assert.ok(w.planBody.includes(risk.response))}
 assert.match(w.planBody,/待核实/)
})
test('approval binds both documents and the structured source; changes do not rewrite history',()=>{
 const w=workspace();assert.throws(()=>approvePreparation(w,'','',true),/审核人/)
 assert.throws(()=>approvePreparation(w,'负责人','',false),/一致/)
 const v=approvePreparation(w,'负责人','核对完毕',true)
 assert.ok(preparationIsApproved(w));assert.ok(v.approval)
 w.planBody+='\n人工修订';assert.equal(preparationIsApproved(w),false)
 assert.notEqual(v.planBody,w.planBody);assert.ok(v.approval)
 const v2=savePreparation(w);assert.equal(v2.approval,null)
 w.draft.personnel[0].count=10
 assert.throws(()=>approvePreparation(w,'负责人','',true),/同步更新/)
})
test('incident knowledge only includes confirmed versions for the same activity',()=>{
 const w=workspace();savePreparation(w);assert.equal(preparationKnowledge(w).length,0)
 const v=approvePreparation(w,'负责人','',true)
 assert.equal(preparationKnowledge(w)[0].preparation.id,v.id)
 assert.equal(preparationKnowledge(w,'other-activity').length,0)
 w.body+='\n修改草稿';assert.equal(preparationKnowledge(w)[0].preparation.id,v.id)
 w.versions[0].planBody+='\n篡改历史正文';assert.equal(preparationKnowledge(w).length,0)
})
test('incident generation and review report retain an immutable preparation snapshot',async()=>{
 const memory=new Map();globalThis.localStorage={getItem:k=>memory.get(k)||null,setItem:(k,v)=>memory.set(k,v)}
 const store=await import('../src/showcase/store.js')
 const w=workspace();approvePreparation(w,'负责人','',true);store.state.preActivity=w
 store.selectScenario('east');store.analyze();store.searchKnowledge();const plan=store.generateVersion()
 assert.ok(plan.preparation);assert.match(plan.body,/引用的事前准备方案/)
 store.state.preActivity.versions[0].body='改动'
 const report=store.saveReport();assert.equal(report.preparation.id,plan.preparation.id)
 plan.preparation.risks[0].name='changed';assert.notEqual(report.preparation.risks[0].name,'changed')
})
