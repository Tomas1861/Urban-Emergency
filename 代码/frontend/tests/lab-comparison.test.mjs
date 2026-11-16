import test from 'node:test'
import assert from 'node:assert/strict'
import {comparisonGroups,latestLearningEvaluation} from '../src/showcase/labComparison.js'
const row=(arm,patch={})=>({arm,batch:'第一批',case_id:'C01',case_snapshot:{digest:'materials-v1'},review:{coverage:1},...patch})
test('incomplete or unreviewed arms are not reported as a complete comparison',()=>{
  assert.equal(comparisonGroups([row('manual')])[0].complete,false)
  const result=comparisonGroups([row('manual'),row('chat'),row('agent',{review:null})])[0]
  assert.equal(result.complete,false);assert.equal(result.reviewed,2)
  assert.equal(comparisonGroups([row('manual'),row('chat'),row('agent')])[0].complete,true)
})
test('matching case ids with different or missing material snapshots cannot be paired',()=>{
  for(const snapshot of [{digest:'materials-v2'},{}]){
    const result=comparisonGroups([row('manual'),row('chat'),row('agent',{case_snapshot:snapshot})])[0]
    assert.equal(result.sameMaterials,false);assert.equal(result.complete,false)
  }
})
test('batches stay separate and duplicate arm records do not count as complete',()=>{
  assert.equal(comparisonGroups([row('manual'),row('chat',{batch:'另一批'})]).length,2)
  assert.equal(comparisonGroups([row('manual'),row('chat'),row('agent'),row('agent')])[0].complete,false)
})
test('teacher assessment must match the student and the current learning revision',()=>{
  const records=[
    {id:'old',student_id:'A',at:'2026-10-07T09:00:00',content:{learning_revision:2}},
    {id:'current',student_id:'A',at:'2026-10-07T08:00:00',content:{learning_revision:3}},
    {id:'other-student',student_id:'B',at:'2026-10-07T10:00:00',content:{learning_revision:3}},
  ]
  assert.equal(latestLearningEvaluation(records,'A',3).id,'current')
  assert.equal(latestLearningEvaluation(records,'A',4),null)
  assert.equal(latestLearningEvaluation(records,'B',2),null)
})
