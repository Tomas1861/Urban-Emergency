// 活动前报告独立于事中事件和事后复盘；未知信息始终保留为待核实。
const templates = [
  ['人群聚集与通道受阻','出入口、观演区及散场通道','集中入场、散场或通道不可用导致拥堵','核实场地容量与分区人数；检查通道，明确入场、散场组织与岗位布点。','出现持续聚集、逆向人流或通道受阻时，报告现场负责人，按已核实路径和批准措施组织分流。','安保与观众引导组'],
  ['舞台及临建设施异常','舞台、临时支撑与搭建设施','搭建缺陷、松动及作业交叉影响人员安全','活动前完成专业检查、问题整改和复验，留存验收记录。','发现异常时隔离影响区域，报告负责人并组织专业核查；复验通过后再确认使用。','设施保障组'],
  ['恶劣天气影响','室外场地及出入口','降雨、大风等影响通行、设施和活动组织','核实气象信息、避险场所与转移路径；由负责人明确暂停、延期及恢复条件。','收到相关预警或现场条件变化时重新研判，按负责人决定调整活动并发布引导信息。','现场指挥与信息联络组'],
  ['供电与照明异常','临时用电区域、舞台及疏散照明','电气故障影响照明、设备运行和人员通行','安排专业人员检查供电及应急照明，核对备用保障与检修责任人。','发现异常后报告并由专业人员处置，维护周边秩序，核查应急照明与恢复条件。','设备保障组'],
  ['消防与异常烟雾','临建设施、设备及人员密集区域','异常烟雾、起火或消防通路受阻','核查消防设施、通路和现场联络机制，明确岗位巡查与异常报告职责。','发现烟雾或火情立即按现场应急机制报告、报警并组织人员避险，由专业力量处置。','消防安全保障组'],
  ['人员不适与医疗协同','观演区及医疗保障点','人员突发不适、医疗联络或救助通路受阻','确认医疗保障人员、点位、联络方式与救助通路，开展岗位联络核对。','报告准确位置并联络专业医疗人员，维护救助通路和现场秩序，按专业反馈协同。','医疗保障组'],
]

export function newRiskDraft() {
  return {
    name:'',recipient:'上海市杨浦区应急管理局',organizer:'',location:'',start:'',end:'',audience:null,
    description:'',commander:'',contact:'',compiler:'',reviewer:'',resources:'',response:'',attachments:'',
    personnel:['现场指挥','安保与引导','医疗保障','设备与设施保障','信息联络'].map(role=>({role,count:null,leader:'',contact:'',duty:''})),
    risks:templates.map(([name,area,cause,prevention,response,owner],i)=>({id:'risk-'+i,name,area,cause,prevention,response,owner,level:'待评估',residual:'待复核',deadline:'活动开始前',evidence:''})),
  }
}
const shown = value => value === null || value === undefined || String(value).trim()==='' ? '待补充' : String(value)
export function validateRiskDraft(draft) {
  if(!draft.name?.trim()) throw new Error('请填写活动名称。')
  if(!draft.recipient?.trim()) throw new Error('请填写报送单位。')
  for(const key of ['start','end']) if(draft[key]&&!Number.isFinite(Date.parse(draft[key]))) throw new Error('活动时间无效。')
  if(draft.start&&draft.end&&Date.parse(draft.end)<=Date.parse(draft.start)) throw new Error('结束时间必须晚于开始时间。')
  for(const n of [draft.audience,...draft.personnel.map(p=>p.count)]) {
    if(n!==null&&n!==''&&(!Number.isSafeInteger(Number(n))||Number(n)<0)) throw new Error('人数须为非负整数，未知人数请留空。')
  }
  if(!draft.risks.length) throw new Error('请至少保留一项风险评估。')
  if(draft.risks.some(r=>!r.name.trim())) throw new Error('请填写每项风险的名称。')
}
export function riskGaps(draft) {
  const fields={organizer:'主办／承办单位',location:'活动地点',start:'开始时间',end:'结束时间',audience:'预计观众人数',description:'活动内容',commander:'现场负责人',contact:'负责人联系方式',compiler:'编制人',reviewer:'审核人',resources:'物资与场地保障',response:'响应与信息报送安排',attachments:'附件与核验材料'}
  const gaps=Object.entries(fields).filter(([k])=>shown(draft[k])==='待补充').map(([,label])=>label)
  if(!draft.personnel.length) gaps.push('人员保障安排')
  draft.personnel.forEach((p,i)=>{if([p.role,p.count,p.leader,p.contact,p.duty].some(v=>shown(v)==='待补充'))gaps.push(`人员岗位 ${i+1}（${p.role||'未命名'}）信息不完整`)})
  draft.risks.forEach(r=>{
    if(r.level==='待评估'||r.residual==='待复核'||[r.area,r.cause,r.prevention,r.response,r.owner,r.deadline,r.evidence].some(v=>shown(v)==='待补充')) gaps.push(`${r.name}：评估、措施、责任或核验资料待完善`)
  })
  return gaps
}
export function buildRiskReport(draft, {generation=null}={}) {
  validateRiskDraft(draft)
  const gaps=riskGaps(draft)
  const staffing=draft.personnel.every(p=>p.count!==null&&p.count!=='')&&draft.personnel.length ? draft.personnel.reduce((sum,p)=>sum+Number(p.count),0) : null
  const lines=[`# ${draft.name}活动前风险评估与应对措施报告`,
    `报送单位：${draft.recipient}`,`文件状态：草稿 · 待人工审核 · 未报送`,
    '## 一、活动基本信息',`活动名称：${draft.name}`,`主办／承办单位：${shown(draft.organizer)}`,`举办地点：${shown(draft.location)}`,
    `活动时间：${shown(draft.start).replace('T',' ')} 至 ${shown(draft.end).replace('T',' ')}`,`预计观众人数：${shown(draft.audience)}${draft.audience===null||draft.audience===''?'':' 人'}`,
    `活动内容及组织方式：${shown(draft.description)}`,
    '## 二、组织与人员保障',`现场负责人：${shown(draft.commander)}；联系方式：${shown(draft.contact)}`,
    `保障岗位配置合计：${staffing===null?'待补充（存在未填写人数）':staffing+' 人次（按岗位相加，须核对兼职与重复配置）'}`,
    ...draft.personnel.map((p,i)=>`${i+1}. ${shown(p.role)}：${shown(p.count)} 人；负责人：${shown(p.leader)}；联系方式：${shown(p.contact)}；职责及布点：${shown(p.duty)}`),
    '## 三、风险识别与应对措施',generation?'以下风险条目由大模型依据关联资料整理，后续可由用户改写；风险等级和措施落实情况由编制、审核人员结合现场核验确定。':'以下风险条目由模板辅助整理，风险等级和措施落实情况由编制、审核人员结合现场核验确定。',
    ...draft.risks.flatMap((r,i)=>[`### ${i+1}. ${r.name}`,`涉及区域：${shown(r.area)}`,`风险情景与影响：${shown(r.cause)}`,`初始风险：${r.level}；采取措施后的风险：${r.residual}`,`预防与管控措施：${shown(r.prevention)}`,`响应条件与处置措施：${shown(r.response)}`,`责任岗位／人员：${shown(r.owner)}；完成时限：${shown(r.deadline)}`,`核验依据及落实情况：${shown(r.evidence)}`]),
    '## 四、应急资源与响应安排',`物资、点位、通道及保障资源：${shown(draft.resources)}`,`启动、指挥、信息报送与恢复安排：${shown(draft.response)}`,
    '## 五、评估结论与活动前核验',
    `本报告共识别 ${draft.risks.length} 项风险，初始等级为“高”的 ${draft.risks.filter(r=>r.level==='高').length} 项，仍待评估的 ${draft.risks.filter(r=>r.level==='待评估').length} 项。`,
    '活动举办条件和整改结论由责任单位结合现场核验、专业意见及人工审核确定。本草稿不自动作出“可以举办”或审批通过的结论。',
    ...(gaps.length?['待补充与核验事项：',...gaps.map(g=>'- '+g)]:['表单信息已填写，仍须审核材料真实性、措施有效性及现场落实情况。']),
    '## 六、附件与编审信息',`附件清单及来源：${shown(draft.attachments)}`,`编制人：${shown(draft.compiler)}；审核人：${shown(draft.reviewer)}`,
    '审核意见与签章：待线下审核。',
    ...(generation?[`初稿生成记录：${generation.model}；${generation.generated_at}；${generation.mode==='demo'?'教学示例资料':'关联活动资料'}。`,...generation.sources.map(s=>`参考资料：${s.title} [${s.id}]`),...(generation.missing_information?.length?['Agent 提示待补充：',...generation.missing_information.map(item=>'- '+item)]:[])]:[]),
    `编制说明：${generation?'初稿由 Agent 根据关联资料整理，正文可经人工修订':'依据本次填写的信息和活动风险模板生成'}；适用范围及报送格式由报送方核实。本系统未向外部部门发送报告。`,
  ]
  return {body:lines.join('\n\n'),gaps}
}
