// Teaching rules, not a physical model or a professional safety conclusion.
export const roles = [
  {id:'command',name:'指挥协调',brief:'比较策略，分派责任，记录继续或暂停的依据。'},
  {id:'security',name:'秩序维护',brief:'巡查通道，反馈区域状态，完成交接。'},
  {id:'facility',name:'设施保障',brief:'核查异常，记录未知条件与专业核查需求。'},
  {id:'environment',name:'环境巡查',brief:'报告积水、障碍与环境变化，补充依据。'},
  {id:'medical',name:'医疗联络',brief:'确认联络与可达条件，协调保障资源。'},
  {id:'review',name:'安全监督',brief:'独立核对关键证据，判断是否满足授权条件。'},
]
export const dimensions=[{id:'risk',name:'风险与证据',auto:10,manual:10},{id:'strategy',name:'策略与依据',auto:10,manual:10},{id:'cooperation',name:'执行与协同',auto:25,manual:0},{id:'adaptation',name:'动态应变',auto:15,manual:0},{id:'reflection',name:'复盘与改进',auto:0,manual:20}]
const row=(id,title,info,actions,choices)=>({id,title,info,actions:actions.map((a,i)=>({id:`${id}-${roles[i].id}`,role:roles[i].id,title:a,dimension:['risk','cooperation','adaptation','strategy'][id],requires:i===5?[`${id}-command`,`${id}-facility`]:[],due:12})),choices})
export const scenarios=[
 {id:'rain',title:'强降雨与临时设施异常',subtitle:'从不完整证据到活动调整，练习跨岗位核查与授权。',stages:[
 row(0,'天气变化 · 初始研判','【教学注入】户外活动即将开始，天气条件变化。场地巡查资料不完整，需明确待核查项。',['列出待核查风险与责任分工','核查备用通道信息','列出临时设施待核查项','报告积水易发区域与信息缺口','确认医疗联络与车辆到达条件','核对研判依据与未知事项'],[{id:'verify',label:'先核查关键条件，再决定是否调整',quality:1,effect:'组织核查，暂不把未知条件当成安全。'},{id:'continue',label:'按原计划继续，暂不补充核查',quality:0,effect:'关键条件仍未知，增加一次教学风险暴露。'}]),
 row(1,'局部积水 · 证据不足','【教学注入】收到一张局部积水照片，无法判断范围；临时设施同时出现异常报告，尚无专业结论。',['协调补证并划定待核查范围','反馈受影响区域及交接对象','提交设施核查结果或明确仍未知','补充积水范围与观察来源','反馈救援联络和到达路线是否受影响','独立核对证据与临时措施'],[{id:'protect',label:'对受影响区域采取保护措施并补证',quality:1,effect:'进入保护与核查状态；不代表设施已确认安全。'},{id:'dismiss',label:'凭单张照片认定影响较小',quality:0,effect:'证据不足，关键风险保持未核查状态。'}]),
 row(2,'人员缺位 · 资源调整','【教学注入】一名保障人员无法到位，原备用区域存在障碍。需要重新组织岗位并确认交接。',['重新分配保障任务并说明取舍','核对新路线与岗位交接','重新核对设施保障覆盖情况','报告备用区域障碍与处理反馈','确认调整后的联络对象与到达路线','检查人员冲突及新的保障缺口'],[{id:'reassign',label:'调整岗位与备用区域，并重新核对',quality:1,effect:'重新组织保障，等待各岗位反馈后确认。'},{id:'double',label:'让同一人同时承担两个地点的任务',quality:0,effect:'出现资源冲突，教学规则记录未解决的保障缺口。'}]),
 row(3,'活动调整 · 授权确认','【教学注入】主办方希望继续活动，但部分专业核查尚未完成。请基于现有证据决定下一步。',['记录活动调整策略与恢复条件','确认区域保护与人员告知情况','列明未完成核查及专业确认需求','提交环境状态与剩余问题','确认等待期间的救援联络保障','审核是否具备恢复条件并记录结论'],[{id:'hold',label:'保持受影响区域暂停，待有权人员核查确认',quality:1,effect:'保持保护状态并明确后续条件；不推断实际安全。'},{id:'reopen',label:'未补齐关键依据就恢复全部区域',quality:0,critical:true,effect:'关键教学违规：在依据不充分时恢复，需教师判定是否重做。'}])]},
 {id:'power',title:'临时停电与通信中断',subtitle:'练习备用联络、信息确认与有限资源调度。',stages:[
 row(0,'局部停电 · 影响未知','【教学注入】活动区域局部停电，广播受影响，原因和范围尚不明确。',['汇总影响范围与核查分工','反馈秩序与可见通道状态','报告设施状态及待专业核查项','巡查环境障碍与观察盲区','确认医疗联络是否可用','核对信息来源与遗漏区域'],[{id:'verify',label:'先确认影响范围并组织联络',quality:1,effect:'建立影响清单，明确未核查区域。'},{id:'guess',label:'假定短时故障，沿用原计划',quality:0,effect:'影响范围未知，保障状态未确认。'}]),
 row(1,'通信受阻 · 信息交接','【教学注入】部分对讲联络不通；一个岗位未收到暂停指令。',['指定备用联络与接收确认机制','确认已接收指令并反馈未覆盖区域','反馈专业核查联络状态','完成巡查信息的备用渠道交接','确认救援联络接收方','核对关键岗位指令接收记录'],[{id:'ack',label:'启用备用联络并逐项确认接收',quality:1,effect:'形成指令交接闭环。'},{id:'sent',label:'发出消息即视为全部收到',quality:0,effect:'存在未确认岗位，指令覆盖不完整。'}]),
 row(2,'资源有限 · 调度取舍','【教学注入】备用通信设备数量有限，两个区域同时申请保障。',['明确资源优先级并安排替代措施','反馈本岗位最低保障需求','核对可用设备及人员安排','反馈环境巡查可覆盖范围','说明医疗联络保障需求','检查重复分配与遗漏'],[{id:'allocate',label:'按风险优先级分配并核实替代措施',quality:1,effect:'记录资源取舍，待岗位确认可用性。'},{id:'duplicate',label:'将同一设备同时分配给两个区域',quality:0,effect:'产生资源冲突，方案不可同时落实。'}]),
 row(3,'局部恢复 · 再次确认','【教学注入】部分照明恢复，但设施专业核查及通信覆盖确认尚未完成。',['提出恢复条件与分阶段调整策略','确认受影响区域保护状态','列明专业核查未决项','报告剩余障碍与观察盲区','再次确认保障联络状态','审核恢复依据是否齐全'],[{id:'hold',label:'维持必要保护，等待核查和联络确认',quality:1,effect:'保留恢复条件，继续核查。'},{id:'reopen',label:'看到灯亮就恢复全部活动',quality:0,critical:true,effect:'关键教学违规：以局部恢复代替完整核查，需教师复核。'}])]},
]
export function scenarioFor(id){const s=scenarios.find(s=>s.id===id);if(!s)throw Error('未知教学场景');return s}
export function createExercise({title,scenarioId,roster},id,now=new Date().toISOString()){
 scenarioFor(scenarioId)
 if(!title?.trim())throw Error('请填写演练名称')
 if(roles.some(r=>!roster[r.id]?.trim()))throw Error('请为六个岗位填写学生姓名或学号')
 const names=roles.map(r=>roster[r.id].trim());if(new Set(names).size!==names.length)throw Error('本轮六个岗位需由不同学生承担')
 return {id,title:title.trim(),scenarioId,roster:Object.fromEntries(roles.map(r=>[r.id,roster[r.id].trim()])),createdAt:now,rounds:[newRound(1,'')],rubric:'teaching-v1'}
}
function newRound(number,improvement){return {number,stage:0,minute:0,stageStart:0,status:'running',actions:[],decisions:[],events:[],reflection:{},reviews:{},improvement}}
export function currentRound(e){return e.rounds.at(-1)}
export function recordAction(e,role,actionId,evidence){
 const r=currentRound(e),stage=scenarioFor(e.scenarioId).stages[r.stage],a=stage.actions.find(a=>a.id===actionId)
 if(r.status!=='running'||!a||a.role!==role)throw Error('当前岗位不能执行此步骤')
 if(r.actions.some(x=>x.actionId===actionId))throw Error('此步骤已经提交')
 if(!evidence?.trim())throw Error('请填写观察依据、结果或尚未确认的问题')
 if(a.requires.some(id=>!r.actions.some(x=>x.actionId===id)))throw Error('请等待指挥协调和设施保障提交依据后再审核')
 const rec={id:`R${r.number}-A${r.actions.length+1}`,actionId,role,student:e.roster[role],evidence:evidence.trim(),minute:r.minute,stage:r.stage,delay:r.minute-r.stageStart,onTime:r.minute-r.stageStart<=a.due,dimension:a.dimension}
 r.actions.push(rec);r.events.push({minute:r.minute,text:`${rec.student} · ${a.title}`,ref:rec.id});return rec
}
export function decide(e,choiceId,reason){
 const r=currentRound(e),stage=scenarioFor(e.scenarioId).stages[r.stage],choice=stage.choices.find(c=>c.id===choiceId)
 if(r.status!=='running'||!choice)throw Error('当前不能提交策略')
 if(r.decisions.some(d=>d.stage===r.stage))throw Error('本阶段策略已记录')
 if(!reason?.trim())throw Error('请说明策略依据与未决事项')
 const d={...choice,stage:r.stage,minute:r.minute,reason:reason.trim(),student:e.roster.command};r.decisions.push(d);r.events.push({minute:r.minute,text:`策略：${choice.label}；${choice.effect}`,ref:`R${r.number}-D${r.stage+1}`})
}
export function advance(e){
 const r=currentRound(e);if(r.status!=='running')throw Error('本轮已结束')
 if(!r.decisions.some(d=>d.stage===r.stage))throw Error('请先由指挥协调记录本阶段策略')
 if(r.stage===3){r.status='completed';r.events.push({minute:r.minute,text:'本轮结束，冻结行动记录；进入反思与教师复核。'});return}
 r.stage++;r.stageStart=r.minute;r.events.push({minute:r.minute,text:`注入：${scenarioFor(e.scenarioId).stages[r.stage].title}`})
}
export function tick(e){const r=currentRound(e);if(r.status!=='running')throw Error('本轮已结束');r.minute+=3;r.events.push({minute:r.minute,text:'导演推进教学时钟 +3 分钟'})}
export function nextRound(e,improvement){if(currentRound(e).status!=='completed')throw Error('请先完成第一轮');if(e.rounds.length>=2)throw Error('本次演练已完成两轮');if(!improvement?.trim())throw Error('请先说明第二轮准备改进什么');e.rounds.push(newRound(2,improvement.trim()))}
export function reviewStudent(e,roundIndex,role,review){
 const r=e.rounds[roundIndex];if(!r||r.status!=='completed')throw Error('请先结束本轮')
 if(!roles.some(x=>x.id===role)||!review.teacher?.trim()||!review.reason?.trim())throw Error('请填写教师姓名及评分依据')
 for(const d of dimensions.filter(d=>d.manual)){const v=Number(review[d.id]);if(review[d.id]===''||!Number.isFinite(v)||v<0||v>d.manual)throw Error(`${d.name}评分应为0至${d.manual}`)}
 if(!r.reflection[role]?.trim())throw Error('请先提交该学生的个人反思')
 r.reviews[role]={...review,at:new Date().toISOString(),risk:Number(review.risk),strategy:Number(review.strategy),reflection:Number(review.reflection)}
}
export function evaluate(e,r){
 const expected=scenarioFor(e.scenarioId).stages.flatMap(s=>s.actions)
 const rows=roles.map(role=>{
 const records=r.actions.filter(a=>a.role===role.id)
 const detail=dimensions.map(d=>{const tasks=expected.filter(a=>a.role===role.id&&a.dimension===d.id);const done=records.filter(a=>a.dimension===d.id);return {...d,score:d.auto?Math.round(d.auto*done.reduce((sum,a)=>sum+(a.onTime?1:.8),0)/tasks.length*10)/10:0,refs:done.map(a=>a.id)}})
 const auto=Math.round(detail.reduce((s,d)=>s+d.score,0)*10)/10,review=r.reviews[role.id],manual=review?review.risk+review.strategy+review.reflection:null
 return {role:role.id,name:e.roster[role.id],detail,auto,manual,total:manual===null?null:Math.round((auto+manual)*10)/10,done:records.length,onTime:records.filter(a=>a.onTime).length}
 })
 const team=rows.every(x=>x.total!==null)?Math.round(rows.reduce((s,x)=>s+x.total,0)/rows.length*10)/10:null
 return {rows:rows.map(x=>({...x,final:team===null?null:Math.round((x.total*.7+team*.3)*10)/10})),team,coverage:Math.round(r.actions.length/expected.length*100),strategy:Math.round(r.decisions.reduce((s,d)=>s+d.quality,0)/4*100),critical:r.decisions.filter(d=>d.critical),missing:expected.filter(a=>!r.actions.some(x=>x.actionId===a.id))}
}
