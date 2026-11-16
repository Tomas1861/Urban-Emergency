import test from 'node:test'
import assert from 'node:assert/strict'
import {defaultWorkflow} from '../src/showcase/data.js'
import {configuration,validateConfiguration,removeNode,restoreNode} from '../src/showcase/workflowConfig.js'
const fresh=()=>configuration(defaultWorkflow,['plan','sop'])
test('node removal edits an independent draft and preserves the applied snapshot',()=>{
  const applied=fresh(),draft=removeNode(applied,'review')
  assert.equal(applied.workflow.length,6)
  assert.equal(draft.workflow.length,5)
  assert.equal(validateConfiguration(draft),true)
  draft.workflow[0].prompt='changed'
  assert.notEqual(applied.workflow[0].prompt,'changed')
})
test('human approval stays mandatory and removing an essential node blocks application',()=>{
  assert.throws(()=>removeNode(fresh(),'human'),/不能删除/)
  assert.throws(()=>validateConfiguration(removeNode(fresh(),'retrieve')),/启用/)
  const disabled=fresh();disabled.workflow.find(n=>n.id==='human').enabled=false
  assert.throws(()=>validateConfiguration(disabled),/启用/)
})
test('restoring a removed node retains edited content, order and has no duplicates',()=>{
  const original=fresh();original.workflow[3].prompt='保留自定义的现场核查目标'
  const removed=removeNode(original,'review'),restored=restoreNode(removed,original.workflow[3],3)
  assert.equal(restored.workflow[3].prompt,original.workflow[3].prompt)
  assert.equal(validateConfiguration(restored),true)
  assert.deepEqual(restoreNode(restored,original.workflow[3],3),restored)
})
test('invalid role text, empty sources, duplicate nodes and broken order are rejected',()=>{
  const text=fresh();text.workflow[0].title=' ';assert.throws(()=>validateConfiguration(text),/填写/)
  const sources=fresh();sources.knowledgeTypes=[];assert.throws(()=>validateConfiguration(sources),/知识库/)
  const repeated=fresh();repeated.workflow.push(repeated.workflow[0]);assert.throws(()=>validateConfiguration(repeated),/重复/)
  const order=fresh();order.workflow.reverse();assert.throws(()=>validateConfiguration(order),/顺序/)
})
