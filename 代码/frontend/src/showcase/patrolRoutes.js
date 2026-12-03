// Outdoor anchor points share the 502 × 630 display grid of the site atlas.
// Rotate both the basemap and its geometry a quarter-turn for the landscape display.
const yardPoint = ([x, y]) => [y, 502 - x]
const yardStops = [
  {name:'进门大道', point:[367.46,371.07], photo:'p53', note:'观察人车交汇、路缘和前方通行空间。', caption:'进门大道上的智能小车'},
  {name:'南侧通道', point:[183,478], note:'检查转弯处和通道口是否有临时堆放。', via:[[363,431],[354,469],[343,477]]},
  {name:'厂区干道', point:[170,300], note:'沿厂房间道路巡查，留意路口、占道和通行净宽。', via:[[180,439],[176,361]]},
  {name:'花坛旁', point:[258.03,195.3], photo:'p09', note:'观察花坛边缘、砾石路面和步行空间。', caption:'砾石路与花坛边缘', via:[[163,207],[169,201]]},
  {name:'船台巡查段', point:[230,67], note:'沿北段巡查船台周边通道与人员通行情况。', via:[[169,201],[161,197],[154,82],[160,72]]},
  {name:'机器人标识', point:[397.58,158.76], photo:'p08', note:'以路边巡检标识为参照，观察小车停靠空间。', caption:'砾石路上的应急巡检点', via:[[289,63],[299,71],[300,99],[309,108],[369,108],[395,117]]},
  {name:'住宅旁道路', point:[389.05,236.25], photo:'p32', note:'查看临街路缘与行人活动，复核小车让行空间。', caption:'沿临街道路驶向门架的小车'},
  {name:'场馆入口', point:[301.7,321.3], photo:'p23', note:'查看门架和场馆入口；全程预演从这里切换到室内栅格图。', caption:'场馆入口区域的吊车地标', via:[[376,238],[367,264],[354,277],[278,284],[279,306]]},
]
const venueStops = [
  {name:'出发位', point:[900,680], photo:'p14', note:'从规划起点出发，沿栅格路线进入第一段巡查。', caption:'小车与舞台白墙'},
  {name:'侧通道', point:[900,520], photo:'p57', note:'检查通道净空与两侧障碍，关注临时堆放。', caption:'白墙内侧通道'},
  {name:'转向位', point:[900,120], photo:'p12', note:'到转向位置，观察拐角视野及通行空间。', caption:'场馆白墙转角与音响设备'},
  {name:'横向通道', point:[520,120], photo:'p11', note:'沿横向路段巡查，留意舞台周边设备与线缆。', caption:'场馆舞台全景'},
  {name:'对侧巡检位', point:[230,520], photo:'p18', note:'查看厂房柱列周边，留意行人和临时作业。', caption:'厂房侧窗与柱列', via:[[230,120]]},
  {name:'返程复核位', point:[520,680], photo:'p15', note:'复核返回通道，随后回到本圈出发位。', caption:'舞台前的小车', via:[[230,680]]},
]
export const maps = {
  yard: {name:'厂区总览', width:630, height:502, image:'yard.webp', stops:yardStops.map(s=>({...s,point:yardPoint(s.point),via:(s.via||[]).map(yardPoint)}))},
  venue: {name:'室内场馆', width:1375, height:800, image:'venue.png', stops:venueStops},
}
export const gateIndex = yardStops.length - 1

function leg(map, from, to, via = []) {
  const stops = maps[map].stops
  const path = [stops[from].point, ...via, stops[to].point]
  const lengths = path.slice(1).map(([x,y],i)=>Math.hypot(x-path[i][0], y-path[i][1]))
  const length = lengths.reduce((a,b)=>a+b,0)
  const dwell = 850
  // Playback timing is chosen for presentation; no vehicle speed is inferred.
  const duration = dwell + (length ? Math.max(1600, length / maps[map].width * 6200) : 0)
  return {map, from, to, path, lengths, length, dwell, duration}
}
function legs(map) {
  return maps[map].stops.slice(1).map((stop,i)=>leg(map,i,i+1,stop.via))
}
const indoor = [...legs('venue'), leg('venue',venueStops.length-1,0)]
const outdoor = [...legs('yard'), leg('yard',gateIndex,0,[[279,306],[278,284],[354,277],[367,264],[376,238],[389.05,236.25]].map(yardPoint))]
export const mapPaths = {yard:outdoor, venue:indoor}
export const circuits = {
  yard: [...outdoor.slice(0,-1), leg('yard',gateIndex,gateIndex), ...indoor, leg('venue',0,0), outdoor.at(-1)],
  venue: indoor,
}
export function positionAt(segment, elapsed) {
  let remaining = Math.max(0,Math.min(1,(elapsed-segment.dwell)/(segment.duration-segment.dwell || 1))) * segment.length
  for (let i=0;i<segment.lengths.length;i++) {
    const distance=segment.lengths[i]
    if (distance && remaining<=distance) {
      const [x,y]=segment.path[i], [nextX,nextY]=segment.path[i+1]
      return [x+(nextX-x)*remaining/distance, y+(nextY-y)*remaining/distance]
    }
    remaining-=distance
  }
  return segment.path.at(-1)
}
