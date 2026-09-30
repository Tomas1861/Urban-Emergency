// Only demonstration state may survive page reloads. Business drafts stay in memory/server.
export function safeShowcaseSnapshot(value){
 const result={...value}
 delete result.preActivity
 delete result.preparationDrafts
 // Historical linked snapshots have no reliable scope marker: do not cache them.
 if(Array.isArray(result.versions))result.versions=result.versions.filter(v=>!v.preparation)
 return result
}
export function cleanLegacyCaches(storage){
 for(const key of Object.keys(storage)){
  if(!key.startsWith('fuxing-showcase-v1'))continue
  try{const raw=JSON.parse(storage.getItem(key));storage.setItem(key,JSON.stringify(safeShowcaseSnapshot(raw||{})))}catch{storage.removeItem(key)}
 }
}
