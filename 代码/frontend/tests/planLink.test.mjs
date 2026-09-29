import test from 'node:test'
import assert from 'node:assert/strict'
import {snapshotPlan} from '../src/showcase/practice/planLink.js'
const plan=()=>({id:'V-1',number:1,scenarioId:'weather',body:'原方案',tasks:[{id:'t1',title:'核查'}],citations:['来源1'],approval:{versionId:'V-1',name:'教师'}})
test('practice requires approved matching scenario and version',()=>{assert.throws(()=>snapshotPlan(null,'rain'),/选择/);assert.throws(()=>snapshotPlan(plan(),'power'),/不匹配/);assert.throws(()=>snapshotPlan({...plan(),approval:null},'rain'),/审核/);assert.throws(()=>snapshotPlan({...plan(),needsTaskReview:true},'rain'),/审核/);assert.throws(()=>snapshotPlan({...plan(),approval:{versionId:'V-2'}},'rain'),/不一致/)})
test('round snapshots preserve plan tasks and approval after later edits',()=>{const p=plan(),s=snapshotPlan(p,'rain');p.body='修订';p.tasks[0].title='改动';p.approval.name='其他';assert.equal(s.body,'原方案');assert.equal(s.tasks[0].title,'核查');assert.equal(s.approval.name,'教师');assert.equal(s.source,'local-teaching-decision')})
