import { scenarios, libraryItems } from './data.js'
export function interpretEvent(text){
 if(!text?.trim()) throw new Error('请先输入事件描述。')
 const scores=scenarios.map(s=>({s,score:s.keywords.reduce((n,k)=>n+(text.includes(k)?k.length:0),0)})).sort((a,b)=>b.score-a.score)
 if(!scores[0].score) throw new Error('当前演示尚未覆盖此事件，请选择一个典型场景，或补充通道、设施、气象等具体情况。')
 const s=scores[0].s
 const count=(role)=>{const m=text.match(new RegExp('(\\d+)\\s*名?'+role));return m?Number(m[1]):null}
 return {scenarioId:s.id,title:s.title,object:s.object,zone:s.zone,risk:s.risk,gaps:[...s.gaps],description:text,phase:s.phase,resources:{S:count('保安'),G:count('引导员'),E:count('设备保障')},recognizedAt:new Date().toISOString()}
}
export function resourceIssues(analysis,tasks){
 const result=[]
 for(const [prefix,label] of [['S','保安'],['G','引导员'],['E','设备保障']]){
 const ids=new Set(tasks.flatMap(t=>t.role.match(new RegExp(prefix+'\\d+','g'))||[]))
 const available=analysis?.resources?.[prefix]
 if(available!==null&&available!==undefined&&ids.size>available)result.push(`${label}需要${ids.size}人，报告中仅${available}人，请调整岗位任务或补充资源。`)
 }
 return result
}
export function retrieve(analysis, types, custom=[]){
 return [...libraryItems,...custom].filter(k=>types.includes(k.type)&&(k.scenario===analysis.scenarioId||k.scenario==='all'))
}
export function validateWorkflow(workflow){
 const enabled=workflow.filter(w=>w.enabled)
 for(const id of ['understand','retrieve','generate','human'])if(!enabled.some(w=>w.id===id))throw new Error('请启用事件理解、知识检索、方案编排和人工审核节点。')
 const index=id=>enabled.findIndex(w=>w.id===id)
 if(!(index('understand')<index('retrieve')&&index('retrieve')<index('generate')&&index('generate')<index('human')))throw new Error('节点顺序应满足：事件理解 → 知识检索 → 方案编排 → 人工审核。')
 if(index('review')>=0&&!(index('generate')<index('review')&&index('review')<index('human')))throw new Error('独立审查应位于方案编排之后、人工审核之前。')
 if(index('report')>=0&&index('report')<index('human'))throw new Error('复盘评价应位于人工审核之后。')
 return true
}
export function buildPlan(analysis,knowledge,workflow){
 if(!analysis)throw new Error('请先完成事件理解。')
 if(!knowledge.length)throw new Error('至少选择一条适用知识依据。')
 validateWorkflow(workflow)
 const s=scenarios.find(x=>x.id===analysis.scenarioId)
 const tasks=s.actions.map((a,i)=>({id:`T${i+1}`,title:a[0],role:a[1],object:a[2],minutes:a[3],dependency:i===3?'T1、T3':i===5?'前序任务与现场复核':'人工批准',evidence:'岗位回执、对象状态和验收记录',status:'pending'}))
 const citations=knowledge.map(k=>k.id)
 const body=`# ${s.title}应急处置方案\n\n## 一、事件概况\n${analysis.description}\n\n## 二、处置目标\n核实${s.zone}当前状态，协调相关岗位，处理${s.risk}，持续检查执行效果。\n\n## 三、待核实信息\n${analysis.gaps.map(x=>'- '+x).join('\n')}\n\n## 四、岗位行动\n${tasks.map(t=>`- ${t.id} ${t.title}：${t.role}；目标对象 ${t.object}；示例时限 ${t.minutes} 分钟；前置条件：${t.dependency}。`).join('\n')}\n\n## 五、信息报告与动态调整\n岗位分别记录开始、受阻、调整及完成情况。执行与效果分开验证；出现条件变化时暂停相关未执行动作并请求重新研判。\n\n## 六、授权与恢复\n通行安排、活动调整和恢复使用由相应职责人员确认。批准只绑定当前版本，修改后重新审核。现场即时救助遵循既有应急机制。\n\n## 七、引用依据\n${knowledge.map((k,i)=>`[${i+1}] ${k.title} · v${k.version} · ${k.source}`).join('\n')}\n\n> 教学演示：由场景模板与所选知识编译，未调用真实大模型。时限、人数和布局为模拟参数，不作现场指挥依据。`
 return {body,tasks,citations,analysis:JSON.parse(JSON.stringify(analysis)),scenarioId:s.id,reviewedByAgent:workflow.some(w=>w.id==='review'&&w.enabled),workflow:JSON.parse(JSON.stringify(workflow))}
}
export function estimateEvacuation({people=1480,compliance=80,north=true,west=true,optimized=true,disturbed=false}){
 const count=Math.max(100,Math.min(10000,Number(people)||1480));const cooperation=Math.max(.2,Math.min(1,(Number(compliance)||80)/100))
 const n=(north?(disturbed?35:95):0)*cooperation,w=(west?70:0)*cooperation
 const share=n&&w?(optimized?Math.max(0,Math.min(1,(count/w+2-3)/(1/n+1/w)/count)):.5):(n?1:0)
 const duration=n||w?Math.max(n?count*share/n+3:0,w?count*(1-share)/w+2:0):null
 return {people:count,capacity:Math.round((n+w)*10)/10,minutes:duration===null?null:Math.ceil(duration),northShare:Math.round(share*100),westShare:n||w?100-Math.round(share*100):0,northCapacity:n,westCapacity:w,share}
}
export function simulationPoint(config,minute){
 const r=estimateEvacuation(config)
 const outNorth=Math.min(r.people*r.share,Math.max(0,minute-3)*r.northCapacity)
 const outWest=Math.min(r.people*(1-r.share),Math.max(0,minute-2)*r.westCapacity)
 const remaining=Math.max(0,Math.round(r.people-outNorth-outWest))
 return {minute,remaining,evacuated:r.people-remaining,density:Number((remaining/620).toFixed(2)),capacity:r.capacity}
}
export function compileReport(version,run){
 const duration=run?.history?.at(-1)?.minute||0
 const last=run?.history?.at(-1)
 return {id:'R-'+Date.now(),title:(scenarios.find(s=>s.id===version.scenarioId)?.title||'应急事件')+' · 复盘报告',date:new Date().toISOString(),version:version.number,planId:version.id,scenarioId:version.scenarioId,preparation:version.preparation?JSON.parse(JSON.stringify(version.preparation)):null,tasks:JSON.parse(JSON.stringify(version.tasks)),approved:!!version.approval,generic:!!run?.generic,history:JSON.parse(JSON.stringify(run?.history||[])),config:run?.config?JSON.parse(JSON.stringify(run.config)):null,disturbances:JSON.parse(JSON.stringify(run?.disturbances||[])),duration,remaining:run?.generic?null:last?.remaining??null,evacuated:run?.generic?0:last?.evacuated??0,initial:run?.generic?0:run?.config?.people??0,ended:run?.status==='completed',notes:'模拟指标来自简化流量模型，未进行现场校准。任务完成需要单独登记，不能从人数减少推断任务已完成。'}
}
export function reportMarkdown(report){return `# ${report.title}\n\n生成时间：${new Date(report.date).toLocaleString('zh-CN')}\n方案版本：V${report.version}\n审批状态：${report.approved?'已确认':'未确认'}\n\n## 推演记录\n模拟时长：${report.duration} 分钟\n模拟初始人数：${report.initial}\n模拟已离开：${report.evacuated}\n模拟剩余：${report.remaining??'未运行'}\n运行状态：${report.ended?'已完成':'阶段性记录'}\n\n## 岗位任务\n${report.tasks.map(t=>`- ${t.title} / ${t.role} / ${t.status==='completed'?'已登记完成':'待记录'}`).join('\n')}\n\n## 扰动与反馈\n${report.disturbances.length?report.disturbances.map(d=>`- T+${d.minute}分钟：${d.text}`).join('\n'):'本次未注入扰动。'}\n\n## 改进方向\n核实过期信息；复查备用通道条件；检查岗位时间冲突；观察执行后的现场变化。\n\n## 评价边界\n${report.notes}\n`}
