import http from '../api/client.js'
import {objects,libraryItems} from './data.js'

export function riskSourceRequest(activityId) {
  if(activityId!=='demo') return {activity_id:activityId}
  return {
    demo_activity:{name:'复兴岛 · 江畔音乐节（教学示例）',location:'复兴岛船台公园（教学场地）',description:'江畔音乐节教学活动，依据已有场地、通道、设施、岗位与知识资料开展活动前风险研判。'},
    demo_sources:[
      ...objects.filter(o=>['ACT-01','ZONE-S','ZONE-E','PASS-E','PASS-N','PASS-W','TEAM-S','TEAM-G','FAC-01','RES-M'].includes(o.id)).map(o=>({id:o.id,title:o.name,kind:'demo-object',content:JSON.stringify({type:o.type,description:o.desc,facts:o.facts,nature:'教学模拟，演出中状态不能视为活动前已发生事实'})})),
      ...libraryItems.filter(k=>['plan','sop'].includes(k.type)).map(k=>({id:k.id,title:k.title,kind:'demo-knowledge',content:JSON.stringify({source:k.source,summary:k.summary,body:k.body})})),
    ],
  }
}
export const fetchRiskActivities=()=>http.get('/api/activities')
export const fetchRiskContext=payload=>http.post('/api/risk-reports/context',payload)
export const generateRiskWithAgent=payload=>http.post('/api/risk-reports/generate',payload,{timeout:200000})
export const fetchPreparationVersions=activityId=>http.get(`/api/activities/${encodeURIComponent(activityId)}/preparations`)
export const persistPreparationVersion=(activityId,payload)=>http.post(`/api/activities/${encodeURIComponent(activityId)}/preparations`,payload)
