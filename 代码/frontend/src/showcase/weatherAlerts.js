// Internal attention thresholds; these are not official meteorological warnings.
export function weatherAlerts(weather,now=Date.now()) {
 const snapshot=weather?.snapshot
 if(weather?.status!=='fresh'||!snapshot||!Number.isFinite(Date.parse(snapshot.expires_at))||Date.parse(snapshot.expires_at)<=now) return [{title:'气象数据待更新',body:'缺少有效天气快照，暂不生成天气风险结论。',kind:'data'}]
 const c=snapshot.data?.current||{},items=[]
 for(const [key,threshold,title,unit,action] of [
  ['precipitation',10,'降水关注','mm','核查排水与通道，关注官方预警。'],
  ['wind_gusts_10m',10,'阵风关注','m/s','安排专业人员核查临建设施与高处作业条件。'],
  ['temperature_2m',35,'高温关注','°C','核查防暑、饮水和医疗保障安排。'],
 ]) {
  if(typeof c[key]==='number'&&Number.isFinite(c[key])&&c[key]>=threshold) items.push({title,body:`${c.time||'时间缺失'}：${c[key]} ${unit}，达到系统内部关注阈值 ${threshold} ${unit}。${action}`,kind:'attention'})
 }
 if(!items.length)items.push({title:'未触发当前关注规则',body:'仅检查降水、阵风和气温；不代表现场安全，也不代表没有官方预警。',kind:'info'})
 if(['precipitation','wind_gusts_10m','temperature_2m'].some(k=>typeof c[k]!=='number'))items.push({title:'部分气象指标缺失',body:'缺失指标不参与判断，请补充数据。',kind:'data'})
 return items
}
