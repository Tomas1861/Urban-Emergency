import {evaluate} from './engine.js'
export function validateResearch(input){
 const labels={question:'研究问题',hypothesis:'预期变化',change:'准备改变的协作策略',controls:'保持不变的条件'}
 const result={}
 for(const [key,label] of Object.entries(labels)){if(!input[key]?.trim())throw Error(`请填写${label}`);result[key]=input[key].trim()}
 return {...result,metric:'岗位步骤遗漏数（24项必需步骤中未提交的数量）',createdAt:new Date().toISOString()}
}
export function comparison(exercise){
 if(exercise.rounds.length<2||exercise.rounds.some(r=>r.status!=='completed'))return null
 const [a,b]=exercise.rounds.map(r=>evaluate(exercise,r))
 return {before:a.missing.length,after:b.missing.length,improvement:a.missing.length-b.missing.length,criticalBefore:a.critical.length,criticalAfter:b.critical.length,teamBefore:a.team,teamAfter:b.team}
}
export function saveConclusion(exercise,input){
 if(!comparison(exercise))throw Error('两轮均结束后才能提交研究结论')
 if(!['supported','mixed','unsupported'].includes(input.finding))throw Error('请选择本次观察结果')
 for(const [key,label] of Object.entries({evidence:'依据记录',explanation:'结果解释',limitations:'局限与其他解释',next:'下一步验证'})){if(!input[key]?.trim())throw Error(`请填写${label}`)}
 const ids=new Set(exercise.rounds.flatMap(r=>[...r.actions.map(a=>a.id),...r.decisions.map(d=>`R${r.number}-D${d.stage+1}`)]))
 const refs=input.evidence.split(/[\s,，、;；]+/).filter(Boolean)
 if(!refs.length||refs.some(id=>!ids.has(id)))throw Error('依据请填写实际记录编号，例如 R1-A1、R2-D1')
 exercise.researchConclusion={...input,evidence:refs.join('、'),at:new Date().toISOString()}
}
export function researchMarkdown(exercise){
 const p=exercise.research,c=comparison(exercise),con=exercise.researchConclusion
 return `# ${exercise.title} · 实践研究记录\n\n研究问题：${p?.question||'历史演练未预先登记'}\n预期变化：${p?.hypothesis||'未登记'}\n策略变化：${p?.change||'未登记'}\n控制条件：${p?.controls||'未登记'}\n\n## 研究方法\n同组两轮改进实践，非随机对照试验；可能受熟悉效应、人工计时和评价差异影响，不推断因果。\n\n## 方案依据\n${exercise.rounds.map(r=>`第${r.number}轮：${r.sourcePlan?'V'+r.sourcePlan.number+' / '+r.sourcePlan.id:'未绑定教学方案'}`).join('\n')}\n\n## 观察结果\n${c?`步骤遗漏：${c.before} → ${c.after}，减少 ${c.improvement} 项。\n关键违规：${c.criticalBefore} → ${c.criticalAfter}。\n团队参考分：${c.teamBefore??'待复核'} → ${c.teamAfter??'待复核'}。`:'两轮尚未全部结束，不形成比较结论。'}\n\n## 小组结论\n${con?`观察判断：${{supported:'与预期一致',mixed:'部分一致或结果混合',unsupported:'未支持预期'}[con.finding]}\n记录依据：${con.evidence}\n解释：${con.explanation}\n局限：${con.limitations}\n下一步：${con.next}`:'尚未提交。'}\n\n本机教学记录，非正式成绩或实际应急效果证明。\n`
}
