import test from 'node:test'
import assert from 'node:assert/strict'
import {eventStage,eventEntry,canReviewEvent} from '../src/showcase/incidentWorkflow.js'
test('incident next step follows the full business lifecycle',()=>{
 for(const [states,target] of [
 [['EVENT_CREATED','EVENT_ANALYZING'],'event-editor'],
 [['EVENT_CONFIRMED','KNOWLEDGE_RETRIEVING'],'knowledge-selection'],
 [['KNOWLEDGE_SELECTED','PLAN_GENERATING','PLAN_DRAFTED'],'plan-editor'],
 [['PLAN_CONFIRMED','TASKS_GENERATING','TASKS_DRAFTED'],'task-board'],
 [['TASKS_CONFIRMED','TASKS_EXECUTING'],'execution-panel'],
 [['EVENT_CLOSED','REPORT_GENERATING','REPORT_DRAFTED','REPORT_CONFIRMED'],'report-editor'],
 ])for(const state of states)assert.equal(eventStage(state),target)
 assert.equal(eventStage('unknown'),'event-editor')
})
test('event navigation preserves identity and report entry requires closure',()=>{
 assert.deepEqual(eventEntry({id:'E1',activity_id:'A1',status:'TASKS_EXECUTING'}),{name:'execution-panel',params:{id:'E1'},query:{activity:'A1'}})
 assert.equal(canReviewEvent('TASKS_EXECUTING'),false)
 assert.equal(canReviewEvent('EVENT_CLOSED'),true)
 assert.equal(canReviewEvent('REPORT_DRAFTED'),true)
})
