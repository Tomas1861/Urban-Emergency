import test from 'node:test'
import assert from 'node:assert/strict'
import {cleanDemoGroup,demoGroup} from '../src/showcase/demoGroups.js'
test('group cleanup retains other groups and does not mutate exported source',()=>{
 const state={versions:[{id:'old'},{id:'A',cohort:'一班'},{id:'B',cohort:'二班'}],activeVersionId:'A',run:{planId:'A'},runHistory:[{planId:'A'},{planId:'B'}]}
 const practice={exercises:[{id:'x',cohort:'一班',rounds:[{sourcePlan:{id:'A'}}]},{id:'y',cohort:'二班'}]}
 const saved=JSON.stringify({state,practice}),r=cleanDemoGroup(state,practice,'一班')
 assert.deepEqual(r.versions.map(v=>v.id),['old','B']);assert.deepEqual(r.exercises.map(e=>e.id),['y']);assert.equal(r.activeVersionId,null);assert.equal(r.run,null);assert.deepEqual(r.runHistory,[{planId:'B'}]);assert.equal(JSON.stringify({state,practice}),saved);assert.equal(demoGroup({}), '默认演示组')
})
