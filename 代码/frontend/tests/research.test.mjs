import test from 'node:test'
import assert from 'node:assert/strict'
import {validateResearch,comparison,saveConclusion,researchMarkdown} from '../src/showcase/practice/research.js'
import {createExercise,roles,decide,advance,nextRound,scenarios} from '../src/showcase/practice/engine.js'
const make=()=>createExercise({title:'研究',scenarioId:'rain',roster:Object.fromEntries(roles.map(r=>[r.id,r.id]))},'test')
const finish=e=>{for(const s of scenarios[0].stages){decide(e,s.choices[0].id,'理由');advance(e)}}
test('research protocol requires explicit question, expected change and controls',()=>{assert.throws(()=>validateResearch({question:'x'}),/预期/);assert.equal(validateResearch({question:'q',hypothesis:'h',change:'c',controls:'s'}).question,'q')})
test('no comparison before both runs complete; missing reviews remain null',()=>{const e=make();assert.equal(comparison(e),null);finish(e);nextRound(e,'改进');assert.equal(comparison(e),null);finish(e);assert.equal(comparison(e).improvement,0);assert.equal(comparison(e).teamBefore,null)})
test('conclusion requires actual record references, explanation and limitations',()=>{const e=make();const input={finding:'mixed',evidence:'R1-D1、R2-D1',explanation:'解释',limitations:'熟悉效应',next:'后续验证'};assert.throws(()=>saveConclusion(e,input),/两轮/);finish(e);nextRound(e,'改进');finish(e);assert.throws(()=>saveConclusion(e,{...input,evidence:'R1-A999'}),/实际记录/);saveConclusion(e,input);assert.match(researchMarkdown(e),/熟悉效应/);assert.match(researchMarkdown(e),/历史演练未预先登记/)})
