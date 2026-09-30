import test from 'node:test'
import assert from 'node:assert/strict'
import {safeShowcaseSnapshot,cleanLegacyCaches} from '../src/showcase/cachePolicy.js'
test('business drafts and historically unscoped linked snapshots never persist',()=>{
 const state={preActivity:{personnel:'private'},preparationDrafts:{A:{phone:'private'}},versions:[{id:'demo'},{id:'legacy',preparation:{body:'private'}}],workflow:[],eventText:'教学示例'}
 const safe=safeShowcaseSnapshot(state)
 assert.equal(JSON.stringify(safe).includes('private'),false)
 assert.equal(state.preActivity.personnel,'private')
 assert.equal(safe.versions.length,1)
})
test('all account keys are cleaned while unrelated storage is retained',()=>{
 const storage={'fuxing-showcase-v1:user1':JSON.stringify({preActivity:{phone:'private'},versions:[]}),other:'keep',getItem(k){return this[k]},setItem(k,v){this[k]=v},removeItem(k){delete this[k]}}
 cleanLegacyCaches(storage)
 assert.equal(storage.other,'keep');assert.equal(storage['fuxing-showcase-v1:user1'].includes('private'),false)
})
