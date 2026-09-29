import test from 'node:test'
import assert from 'node:assert/strict'
import {newRiskDraft,buildRiskReport,validateRiskDraft,riskGaps} from '../src/showcase/riskReport.js'

test('report preserves unknown information instead of inventing staffing or approval',()=>{
  const draft=newRiskDraft();draft.name='测试音乐节'
  const report=buildRiskReport(draft)
  assert.match(report.body,/上海市杨浦区应急管理局/)
  assert.match(report.body,/预计观众人数：待补充/)
  assert.match(report.body,/配置合计：待补充/)
  assert.match(report.body,/仍待评估的 6 项/)
  assert.match(report.body,/未报送/)
  assert.ok(report.gaps.includes('主办／承办单位'))
})
test('edited responsibilities, mitigation, contacts and risk assessments reach the report',()=>{
  const draft=newRiskDraft();draft.name='校验活动';draft.audience=0
  draft.personnel=[{role:'现场指挥',count:2,leader:'张老师',contact:'内部对讲频道 A',duty:'现场指挥点值守'}]
  Object.assign(draft.risks[0],{level:'高',residual:'中',prevention:'分时入场，西门设置核验岗',evidence:'现场核验记录 R01'})
  const report=buildRiskReport(draft)
  assert.match(report.body,/预计观众人数：0 人/)
  assert.match(report.body,/合计：2 人次/)
  assert.match(report.body,/张老师/)
  assert.match(report.body,/分时入场，西门设置核验岗/)
  assert.match(report.body,/现场核验记录 R01/)
  assert.match(report.body,/初始等级为“高”的 1 项/)
  assert.equal(report.gaps.some(g=>g.startsWith('人群聚集')),false)
  draft.personnel[0].count=9
  assert.match(report.body,/合计：2 人次/)
})
test('invalid dates, counts, empty names and missing risks are rejected',()=>{
  const draft=newRiskDraft()
  assert.throws(()=>validateRiskDraft(draft),/活动名称/)
  draft.name='测试';draft.start='2026-10-01T19:00';draft.end='2026-10-01T18:00'
  assert.throws(()=>validateRiskDraft(draft),/结束时间/)
  draft.end='2026-10-01T21:00';draft.audience=-1
  assert.throws(()=>validateRiskDraft(draft),/非负整数/)
  draft.audience=1.5;assert.throws(()=>validateRiskDraft(draft),/非负整数/)
  draft.audience=null;draft.risks=[]
  assert.throws(()=>validateRiskDraft(draft),/至少保留/)
})
test('separate drafts do not share mutable risk templates; removed staffing remains a gap',()=>{
  const first=newRiskDraft(),second=newRiskDraft()
  first.risks[0].name='自定义风险';first.personnel=[]
  assert.notEqual(first.risks[0].name,second.risks[0].name)
  assert.ok(riskGaps(first).includes('人员保障安排'))
})
