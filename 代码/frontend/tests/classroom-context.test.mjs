import test from 'node:test'
import assert from 'node:assert/strict'
import {createRequestGuard, classroomExport} from '../src/workbench/requestGuard.js'
const deferred=()=>{let resolve;const promise=new Promise(r=>resolve=r);return {promise,resolve}}

test('late A response cannot overwrite B, including returning to A',async()=>{
  let context='teacher:A',visible=[]
  const guard=createRequestGuard(()=>context),a=deferred(),b=deferred()
  async function load(wait){const current=guard.begin();const rows=await wait;if(current())visible=rows}
  const first=load(a.promise)
  context='teacher:B';guard.invalidate();const second=load(b.promise)
  b.resolve(['B']);await second
  context='teacher:A';guard.invalidate();a.resolve(['old A']);await first
  assert.deepEqual(visible,['B'])
})
test('newer same-class request, logout, and unmount invalidate older responses',()=>{
  let context='teacher:A';const guard=createRequestGuard(()=>context)
  const old=guard.begin(),latest=guard.begin();assert.equal(old(),false);assert.equal(latest(),true)
  context='student:A';assert.equal(latest(),false)
  const afterLogin=guard.begin();guard.dispose();assert.equal(afterLogin(),false)
})
test('export is cancelled on context change instead of combining class B with A learning',async()=>{
  let context='A';const guard=createRequestGuard(()=>context),pending=deferred()
  const snapshot={id:'A',roster:[{name:'A student'}]}
  const result=classroomExport(snapshot,id=>{assert.equal(id,'A');return pending.promise},guard.begin())
  context='B';guard.invalidate();snapshot.id='B';pending.resolve([{session_id:'A'}])
  assert.equal(await result,null)
})
test('valid export uses a deep frozen copy of class metadata',async()=>{
  const guard=createRequestGuard(()=>'A'),pending=deferred(),snapshot={id:'A',roster:[{name:'original'}]}
  const result=classroomExport(snapshot,()=>pending.promise,guard.begin())
  snapshot.roster[0].name='later';pending.resolve([{session_id:'A'}])
  assert.deepEqual(await result,{id:'A',roster:[{name:'original'}],learning:[{session_id:'A'}]})
})
