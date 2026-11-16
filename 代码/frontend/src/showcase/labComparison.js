export const comparisonArms=[
  {id:'manual',label:'人工独立',description:'仅依据给定材料形成成果，保留独立判断。'},
  {id:'chat',label:'普通大模型',description:'记录所用模型、提示词及人工修改过程。'},
  {id:'agent',label:'复兴小智',description:'关联同案例调用，保留来源、成果和规则检查。'},
]

// Pair only frozen results from the same batch, case and material snapshot.
export function comparisonGroups(submissions=[]){
  const groups=new Map()
  for(const row of submissions){
    if(!comparisonArms.some(a=>a.id===row.arm))continue
    const key=JSON.stringify([row.batch,row.case_id])
    if(!groups.has(key))groups.set(key,{key,batch:row.batch,case_id:row.case_id,rows:[]})
    groups.get(key).rows.push(row)
  }
  return [...groups.values()].map(group=>{
    const arms=Object.fromEntries(comparisonArms.map(a=>[a.id,group.rows.find(r=>r.arm===a.id)||null]))
    const snapshots=group.rows.map(r=>r.case_snapshot?.digest)
    const sameMaterials=snapshots.length>0&&snapshots.every(d=>d&&d===snapshots[0])
    const submitted=Object.values(arms).filter(Boolean).length
    const reviewed=Object.values(arms).filter(r=>r?.review).length
    const duplicate=group.rows.length!==submitted
    return {...group,arms,submitted,reviewed,sameMaterials,duplicate,complete:submitted===3&&reviewed===3&&sameMaterials&&!duplicate}
  })
}

export function latestLearningEvaluation(evaluations,userId,revision){
  return [...evaluations].filter(e=>e.student_id===userId&&e.content?.learning_revision===revision)
    .sort((a,b)=>String(b.at).localeCompare(String(a.at)))[0]||null
}
