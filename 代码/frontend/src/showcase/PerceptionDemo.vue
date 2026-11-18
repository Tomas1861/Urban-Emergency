<script setup>
import {computed,ref,watch,onMounted,onUnmounted} from 'vue'
import http from '../api/client.js'
const props=defineProps({phase:String,realPhotos:{type:Array,default:()=>[]},activityId:String,canDecide:Boolean})
const open=ref(true),selected=ref(0),step=ref(0),overlay=ref(true),showRealPhotos=ref(false)
const feeds=[
 {name:'无人机巡查',id:'UAV-DEMO-01',video:'/videos/slipway-scenes/uav-patrol.mp4?v=1',poster:'/images/slipway-scenes/uav-patrol.jpg',photo:'/images/slipway-scenes/uav-patrol.jpg',time:'演练 T+00:00',position:'0% 50%',tag:'雨中巡航',role:'保安',finding:'雨中滨江步道与船台全景',observation:'无人机沿滨江步道巡航：路面湿滑反光，游客撑伞通行，可同时看到船台、塔吊与江岸的位置关系，便于确定重点巡查路段。',unknown:'航拍看不出水深、排水是否通畅和地面防滑情况；需岗位人员到低洼处和台阶处实地核查。'},
 {name:'固定摄像头',id:'CAM-DEMO-02',video:'/videos/slipway-review/固定摄像头-功能展示-模拟标注.mp4?v=slipway-v2',poster:'/videos/slipway-review/参考/船台公园-官方照片02.jpg',time:'演练 T+00:30',position:'50% 50%',tag:'作业区观察',role:'保安',finding:'作业人员防护与通道占用线索',observation:'以船台公园实景为参考合成的固定视角演练画面，演示安全帽佩戴与临时堆放占道两类线索；标注框和数值为预设示例。',unknown:'画面人物与标注均为合成演练，不是视觉模型的实时识别结果；实际防护与通道情况需现场人员核查。'},
 {name:'岗位拍照',id:'PHOTO-DEMO-03',photo:'/images/slipway-scenes/post-photo.jpg',time:'演练 T+03:00',position:'100% 50%',tag:'现场近景',role:'保安',finding:'补充地面与排水口细节',observation:'模拟岗位补拍排水口和湿滑地面近景，作为人工核查材料。',unknown:'照片仍不能证明排水畅通；需人员检查并说明结论。'},
 {name:'高位摄像头 · 雨中引导',id:'CAM-DEMO-18',video:'/videos/slipway-scenes/cam-guidance.mp4?v=1',poster:'/images/slipway-scenes/cam-guidance.jpg',photo:'/images/slipway-scenes/cam-guidance.jpg',time:'演练 T+03:30',position:'50% 50%',tag:'客流引导',role:'保安',finding:'步道人流与引导人员位置',observation:'高位视角下，几名穿反光背心的工作人员分散在滨江步道和船台边，引导撑伞游客沿步道单向通行。',unknown:'画面看不出引导口令是否清楚、游客是否按引导绕开湿滑区域；需结合对讲记录和现场反馈确认。'},
 {name:'入口摄像头 · 排队聚集',id:'CAM-DEMO-19',video:'/videos/slipway-scenes/cam-entrance.mp4?v=1',poster:'/images/slipway-scenes/cam-entrance.jpg',photo:'/images/slipway-scenes/cam-entrance.jpg',time:'演练 T+04:30',position:'50% 50%',tag:'入口客流',role:'保安',finding:'入口闸机前排队聚集',observation:'入口闸机前排起二三十人的队伍并向步道延伸，两名工作人员在闸机两侧引导分流，队伍持续缓慢前移。',unknown:'画面看不出排队时长、后续到达人数和闸机通过速度；需结合检票数据和现场反馈判断是否要增开通道或限流。'},
 {name:'无人机 · 船台低洼积水',id:'UAV-DEMO-20',video:'/videos/slipway-scenes/uav-lowwater.mp4?v=1',poster:'/images/slipway-scenes/uav-lowwater.jpg',photo:'/images/slipway-scenes/uav-lowwater.jpg',time:'演练 T+05:30',position:'50% 50%',tag:'积水巡查',role:'保洁',finding:'船台铁轨槽与步道低洼处积水',observation:'低空航拍可见船台铁轨槽和滨江步道低洼处连片积水，有游客撑伞经过，一名工作人员在积水边缘查看。',unknown:'航拍无法测量水深，也看不出排水口是否堵塞；需保洁和设施人员到现场测量、疏通，并决定是否设置绕行。'},
 {name:'岗位拍摄 · 临时用电',id:'PHOTO-DEMO-21',video:'/videos/slipway-scenes/post-power-walk.mp4?v=1',poster:'/images/slipway-scenes/post-power-walk.jpg',photo:'/images/slipway-scenes/post-power-walk.jpg',time:'演练 T+06:30',position:'50% 50%',tag:'用电隐患',role:'设施保障',finding:'配电箱置于湿地，电缆横过步道',observation:'巡查人员边走边拍：摊位旁的临时配电箱直接放在潮湿地面上，拖线盘和多根电缆横过步道，旁边有积水，行人从电缆上跨过。',unknown:'画面不能确认是否带电、有无漏电保护和防水等级；需电工到场断电检查、架高配电箱并加线槽盖板。'},
 {name:'无人机 · 雨后积水',id:'IMG-DEMO-04',photo:'/images/slipway-scenes/uav-afterrain.jpg',time:'演练 T+04:00',position:'0% 14.2857%',thumb:'0% 0%',asset:'/images/perception-examples-six.png',tag:'航拍补充',role:'保安',finding:'路面疑似积水区域',observation:'预设画面展示路面反光与积水线索，可辅助选择现场核查位置。',unknown:'无水深和排水测量，不能判断通行安全。'},
 {name:'摄像头 · 通道障碍',id:'IMG-DEMO-05',photo:'/images/slipway-scenes/cam-blocked.jpg',time:'演练 T+05:00',position:'50% 14.2857%',thumb:'50% 0%',asset:'/images/perception-examples-six.png',tag:'通道检查',role:'保安',finding:'通道内存在疑似障碍物',observation:'预设示例中纸箱与推车占用部分行走空间，需要人员确认并清理。',unknown:'不能从单帧准确测量净宽或认定出口失效。'},
 {name:'摄像头 · 入口聚集',id:'IMG-DEMO-06',photo:'/images/slipway-scenes/cam-crowd.jpg',time:'演练 T+06:00',position:'100% 14.2857%',thumb:'100% 0%',asset:'/images/perception-examples-six.png',tag:'客流观察',role:'保安',finding:'入口附近人员聚集线索',observation:'预设示例展示入口附近人员停留，建议结合连续视频和现场反馈核查。',unknown:'没有真实密度测量或速度数据，不能认定拥挤踩踏风险等级。'},
 {name:'岗位照片 · 临时用电',id:'IMG-DEMO-07',photo:'/images/slipway-scenes/post-power.jpg',time:'演练 T+07:00',position:'0% 85.7143%',thumb:'0% 100%',asset:'/images/perception-examples-six.png',tag:'设备核查',role:'设施保障',finding:'湿地附近的临时用电设施',observation:'预设画面展示配电设施、线缆和地面条件，建议交专业人员核查防护。',unknown:'画面无法确认绝缘、接地、漏电或是否带电。'},
 {name:'岗位照片 · 设施检查',id:'IMG-DEMO-08',photo:'/images/slipway-scenes/post-facility.jpg',time:'演练 T+08:00',position:'50% 85.7143%',thumb:'50% 100%',asset:'/images/perception-examples-six.png',tag:'临建检查',role:'设施保障',finding:'临建设施连接部位检查',observation:'预设岗位拍照展示设施检查过程，可关联专业检查记录。',unknown:'照片不代表结构检测通过，承载能力需专业依据。'},
 {name:'岗位照片 · 排水补拍',id:'IMG-DEMO-09',photo:'/images/slipway-scenes/post-drain.jpg',time:'演练 T+09:00',position:'100% 85.7143%',thumb:'100% 100%',asset:'/images/perception-examples-six.png',tag:'补证近景',role:'保洁',finding:'排水口与相邻行走区域',observation:'预设近景补充排水口周边情况，供核对积水范围和通道条件。',unknown:'需检查堵塞与排水能力，不能只凭一张照片确认恢复。'},
 {"name": "临时商亭 · 疑似烟雾", "id": "IMG-DEMO-10", "photo": "/images/slipway-scenes/inc-smoke.jpg", "time": "演练 T+10:00", "position": "0% 14.2857%", "thumb": "0% 0%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "烟雾线索", "role": "保安", "finding": "商亭附近出现疑似烟雾", "observation": "模拟画面展示商亭屋顶附近的灰白色烟雾，需要核查来源与周边人员情况。", "unknown": "无法仅凭画面区分烟气、水汽或确认火情。", "nextStep": "由保安岗核查烟雾来源，上报协同调度并按已批准预案处理。"},
 {"name": "临建设施 · 倾倒受损", "id": "IMG-DEMO-11", "photo": "/images/slipway-scenes/inc-collapsed.jpg", "time": "演练 T+11:00", "position": "33.3333% 14.2857%", "thumb": "33.3333% 0%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "设施异常", "role": "设施保障", "finding": "标牌倒伏与棚架倾斜", "observation": "模拟画面展示倒伏标牌及倾斜棚架，需要核查受影响范围。", "unknown": "照片无法判断结构稳定性、风速或倒伏原因。", "nextStep": "通知设施保障岗现场检查，核实隔离范围并安排专业复核。"},
 {"name": "活动入口 · 通行拥堵", "id": "IMG-DEMO-12", "photo": "/images/slipway-scenes/inc-congestion.jpg", "time": "演练 T+12:00", "position": "66.6667% 14.2857%", "thumb": "66.6667% 0%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "客流异常", "role": "保安", "finding": "入口人员密集排队", "observation": "模拟画面展示入口通道两侧密集排队，需要结合连续视频观察通行情况。", "unknown": "单帧不能确认人数、密度变化、拥堵持续时间或踩踏事件。", "nextStep": "交保安岗核查人流与通道状况，依据现场情况和预案组织引导。"},
 {"name": "湿滑路面 · 人员跌倒", "id": "IMG-DEMO-13", "photo": "/images/slipway-scenes/inc-fall.jpg", "time": "演练 T+13:00", "position": "100% 14.2857%", "thumb": "100% 0%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "人员求助", "role": "医疗保障", "finding": "有人坐于湿滑路面并接受帮助", "observation": "模拟跌倒场景中，一人坐地、另一人伸手协助，应核查是否需要医疗帮助。", "unknown": "无法从照片判断受伤程度或确定跌倒原因。", "nextStep": "由保安岗确认人员状况，联系医疗保障岗评估并检查周边路面。"},
 {"name": "夜间活动 · 照明异常", "id": "IMG-DEMO-14", "photo": "/images/slipway-scenes/inc-lighting.jpg", "time": "演练 T+14:00", "position": "0% 85.7143%", "thumb": "0% 100%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "照明异常", "role": "设施保障", "finding": "部分活动区域照明不足", "observation": "模拟局部停电场景展示较暗步道和手电照明，需要核对供电与应急照明状态。", "unknown": "画面偏暗不等于已经停电，也不能判断电气故障位置。", "nextStep": "联系设施保障岗核查供电与应急照明，反馈通行区域照明情况。"},
 {"name": "园区步道 · 树枝坠落", "id": "IMG-DEMO-15", "photo": "/images/slipway-scenes/inc-branch.jpg", "time": "演练 T+15:00", "position": "33.3333% 85.7143%", "thumb": "33.3333% 100%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "通道受阻", "role": "保洁", "finding": "断枝占用步道", "observation": "模拟画面展示较大断枝横在步道上，需要核查通行影响及树木状况。", "unknown": "不能仅凭画面确认剩余树体安全或排除继续坠落风险。", "nextStep": "由保洁岗报告并清理步道，联系设施保障岗检查树体是否需要专业处置。"},
 {"name": "施工边界 · 围挡受损", "id": "IMG-DEMO-16", "photo": "/images/slipway-scenes/inc-fence.jpg", "time": "演练 T+16:00", "position": "66.6667% 85.7143%", "thumb": "66.6667% 100%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "边界异常", "role": "设施保障", "finding": "临时隔离设施倒伏", "observation": "模拟画面展示施工区域旁部分隔离设施倾倒，需要确认边界防护是否完整。", "unknown": "无法确认施工状态、现场危险范围或围挡失效原因。", "nextStep": "通知设施保障岗核查隔离边界与人员通行情况，安排修复和复核。"},
 {"name": "滨水岸线 · 防护缺口", "id": "IMG-DEMO-17", "photo": "/images/slipway-scenes/inc-waterfront.jpg", "time": "演练 T+17:00", "position": "100% 85.7143%", "thumb": "100% 100%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "临水隐患", "role": "保安", "finding": "临水栏杆缺口附近有遗留物", "observation": "模拟画面展示临水防护缺口与遗留背包，现场人员正在接近核查。", "unknown": "遗留物不能证明有人落水；人员情况与防护有效性仍需现场确认。", "nextStep": "交保安岗核对人员及防护情况，发现实际险情后按预案联络救援。"},
]
const feed=computed(()=>feeds[selected.value])
const videoError=ref(false)
const activeVideo=computed(()=>Boolean(feed.value?.video)&&!videoError.value)
watch(selected,()=>{videoError.value=false;clearDetection();clearAnalysis()})
const stages=['多源发现','辅助识别','岗位补证','人工核查']
const ROLE_OPTIONS=['保安','保洁','设施保障','医疗保障']
const roleSelections=ref({})
const customRoleInput=ref('')
function selectedRolesFor(f){if(!roleSelections.value[f.id])roleSelections.value[f.id]=[f.role];return roleSelections.value[f.id]}
function toggleRole(f,role){const list=selectedRolesFor(f);const i=list.indexOf(role);if(i>=0)list.splice(i,1);else list.push(role)}
function removeRole(f,role){const list=selectedRolesFor(f);const i=list.indexOf(role);if(i>=0)list.splice(i,1)}
function addCustomRole(f){const name=customRoleInput.value.trim();if(!name)return;const list=selectedRolesFor(f);if(!list.includes(name))list.push(name);customRoleInput.value=''}
const purpose=computed(()=>props.phase==='perception'?'气象与多源影像汇集，为事前筹备、事中处置与事后复盘提供线索。':props.phase==='preparation'?'事前勘查：检查通道与设施，为资料核实补充依据。':props.phase==='experience'?'事后复盘：回看发现、影像与岗位接力过程。':'事中处置：汇集不同视角，定位需现场核查的问题。')
watch(()=>props.phase,()=>{step.value=0;selected.value=0})
function advance(){if(selected.value>=3){selected.value=0;step.value=0;return}step.value=Math.min(3,step.value+1);if(step.value===2)selected.value=2}

// —— 真实识别：把当前画面或上传的照片交给内网识别服务（YOLO），结果只是模型观察 ——
const detectReady=ref(false),detecting=ref(false),detection=ref(null),detectError=ref(''),videoEl=ref(null),fileInput=ref(null)
const CLASS_COLORS={'人员':'#57e0c8','雨伞':'#9bb8ff','小汽车':'#ffc46b','货车':'#ffc46b','客车':'#ffc46b','摩托车/电动车':'#ffc46b','自行车':'#ffc46b'}
function boxColor(name){return CLASS_COLORS[name]||'#d6dde2'}
function clearDetection(){if(detection.value?.url)URL.revokeObjectURL(detection.value.url);detection.value=null;detectError.value=''}
const analyzers=ref([]),ANALYZERS={deepseek:{label:'DeepSeek Flash',hint:'约7秒',wait:'通常 10 秒内'},qwen:{label:'Qwen 本地',hint:'约30秒',wait:'通常需要半分钟左右'}}
const analyzeModel=ref((()=>{try{return localStorage.getItem('fuxing-analyze-model')||'deepseek'}catch{return 'deepseek'}})())
watch(analyzeModel,v=>{try{localStorage.setItem('fuxing-analyze-model',v)}catch{}})
onMounted(async()=>{try{const st=await http.get('/api/perception/status',{silent:true});detectReady.value=Boolean(st.available);analyzers.value=st.analyzers||[];if(analyzers.value.length&&!analyzers.value.includes(analyzeModel.value))analyzeModel.value=analyzers.value[0]}catch{detectReady.value=false;analyzers.value=[]}})
onUnmounted(()=>{clearDetection();clearAnalysis()})
function canvasBlob(source,w,h){
  const scale=Math.min(1,1600/Math.max(w,h)),c=document.createElement('canvas')
  c.width=Math.round(w*scale);c.height=Math.round(h*scale);c.getContext('2d').drawImage(source,0,0,c.width,c.height)
  return new Promise((resolve,reject)=>c.toBlob(b=>b?resolve(b):reject(new Error('画面截取失败')),'image/jpeg',0.9))
}
function loadImage(src){return new Promise((resolve,reject)=>{const i=new Image();i.onload=()=>resolve(i);i.onerror=()=>reject(new Error('画面加载失败'));i.src=src})}
async function currentFrame(){
  if(activeVideo.value){const v=videoEl.value;if(!v||!v.videoWidth)throw new Error('视频尚未加载出画面');return canvasBlob(v,v.videoWidth,v.videoHeight)}
  if(!feed.value.photo)throw new Error('该示例没有可识别的独立画面')
  const img=await loadImage(feed.value.photo);return canvasBlob(img,img.naturalWidth,img.naturalHeight)
}
async function runDetection(getBlob,source){
  if(detecting.value)return
  detecting.value=true;detectError.value=''
  try{
    const blob=await getBlob()
    const data=await http.post('/api/perception/detect',blob,{headers:{'Content-Type':blob.type||'image/jpeg'},silent:true,timeout:30000})
    clearDetection();detection.value={...data,url:URL.createObjectURL(blob),blob,source}
  }catch(e){detectError.value=e.response?.data?.message||e.message||'识别失败'}
  finally{detecting.value=false}
}
function detectCurrent(){runDetection(currentFrame,feed.value.name)}
// 小智看图研判：同一帧先做 YOLO 框选（秒级），再请 Qwen 读图（约半分钟）；切换来源后丢弃旧结果
const analyzing=ref(false),analysis=ref(null),analysisError=ref(''),analysisElapsed=ref(0)
let analysisSeq=0,analysisTimer=null
function clearAnalysis(){analysisSeq++;analysis.value=null;analysisError.value='';analyzing.value=false;clearInterval(analysisTimer)}
async function analyzeCurrent(){
  if(analyzing.value)return
  const seq=++analysisSeq,target=feed.value,source=detection.value?.source||target.name
  analyzing.value=true;analysisError.value='';analysis.value=null;analysisElapsed.value=0
  const started=Date.now();clearInterval(analysisTimer);analysisTimer=setInterval(()=>{analysisElapsed.value=Math.round((Date.now()-started)/1000)},1000)
  try{
    const blob=detection.value?.blob||await currentFrame()
    if(!detection.value&&detectReady.value)runDetection(async()=>blob,source)
    const data=await http.post('/api/perception/analyze?model='+analyzeModel.value,blob,{headers:{'Content-Type':blob.type||'image/jpeg'},silent:true,timeout:170000})
    if(seq===analysisSeq)analysis.value={...data,source,feedId:target.id}
  }catch(e){if(seq===analysisSeq)analysisError.value=e.response?.data?.message||e.message||'研判失败'}
  finally{if(seq===analysisSeq){analyzing.value=false;clearInterval(analysisTimer)}}
}
function adoptRoles(){const a=analysis.value;if(!a)return;const list=selectedRolesFor(feed.value);for(const r of a.roles)if(!list.includes(r))list.push(r)}
function detectUpload(event){
  const file=event.target.files?.[0];event.target.value=''
  if(!file)return
  if(!file.type.startsWith('image/')){detectError.value='请选择图片文件';return}
  runDetection(async()=>{const url=URL.createObjectURL(file);try{const img=await loadImage(url);return await canvasBlob(img,img.naturalWidth,img.naturalHeight)}finally{URL.revokeObjectURL(url)}},'上传的照片')
}
const detectionSummary=computed(()=>{const d=detection.value;if(!d)return '';const parts=Object.entries(d.counts||{}).sort((a,b)=>b[1]-a[1]).map(([k,v])=>`${k} ${v}`);return parts.length?parts.join('、'):'未识别到已知目标'})
</script>
<template>
<section class="perception">
<header>
 <div><small>MULTI-SOURCE PERCEPTION</small><h2>多元感知 · 复兴小智</h2><p>{{purpose}}</p></div>
 <div class="top-actions"><a href="/videos/index.html" target="_blank" rel="noopener noreferrer">系统介绍片 ↗</a><button @click="open=!open" :aria-expanded="open">{{open?'收起':'展开演示'}}</button></div>
</header>
<div v-show="open">
<slot name="priority"/>
<div class="weather-slot"><slot/></div>

<div class="sensing-layout">
 <!-- 左：来源 + 画面 + 识别结果 -->
 <div class="stage-col">
  <div class="source-tabs" role="group" aria-label="画面来源">
   <button v-for="(f,i) in feeds.slice(0,3)" :key="f.id" :aria-pressed="selected===i" :class="{active:selected===i}" @click="selected=i">
    <span class="source-icon">{{['◎','▣','▧'][i]}}</span>
    <span class="source-text"><b>{{f.name}}</b><small>{{f.tag}} · {{f.id}}</small></span>
    <span class="role-badge">{{f.role}}</span>
   </button>
  </div>

  <div class="viewer">
   <div class="viewer-bar"><b>{{feed.name}}</b><span>{{feed.time}}</span></div>
   <div class="frame" :class="{'has-video':activeVideo}" :style="activeVideo?undefined:feed.photo?{backgroundImage:`url(${feed.photo})`,backgroundSize:'cover',backgroundPosition:'center'}:{backgroundPosition:feed.position,backgroundSize:`${(feed.columns||3)*100}% auto`,backgroundImage:`url(${feed.asset||'/images/perception-demo-triptych.png'})`}">
    <video v-if="activeVideo" ref="videoEl" :key="feed.id" :src="feed.video" :poster="feed.poster" :aria-label="feed.name+'演示视频'" controls autoplay muted loop playsinline preload="metadata" @error="videoError=true"/>
    <div v-if="!activeVideo&&overlay&&step>=1&&!detection" class="recognition-box"><span>{{feed.finding}}</span></div>
    <div v-if="detection" class="detect-layer">
     <img :src="detection.url" alt="送去识别的画面"/>
     <svg :viewBox="`0 0 ${detection.width} ${detection.height}`" preserveAspectRatio="xMidYMid meet" role="img" :aria-label="'识别结果：'+detectionSummary">
      <g v-for="(d,i) in detection.detections" :key="'d'+i"><rect :x="d.box[0]*detection.width" :y="d.box[1]*detection.height" :width="(d.box[2]-d.box[0])*detection.width" :height="(d.box[3]-d.box[1])*detection.height" fill="none" :stroke="boxColor(d.name)" :stroke-width="detection.width/420" vector-effect="non-scaling-stroke"/></g>
      <g v-for="(f,i) in detection.suspected_falls" :key="'f'+i"><rect :x="f.box[0]*detection.width" :y="f.box[1]*detection.height" :width="(f.box[2]-f.box[0])*detection.width" :height="(f.box[3]-f.box[1])*detection.height" fill="#ff5a4d22" stroke="#ff5a4d" :stroke-width="detection.width/260" vector-effect="non-scaling-stroke"/><text :x="f.box[0]*detection.width" :y="Math.max(detection.height*0.035,f.box[1]*detection.height-detection.height*0.012)" fill="#ff8a80" :font-size="detection.height*0.034" font-weight="700" paint-order="stroke" stroke="#081720" :stroke-width="detection.height*0.006">疑似跌倒</text></g>
     </svg>
    </div>
   </div>
   <div class="viewer-bottom">
    <input ref="fileInput" type="file" accept="image/*" hidden @change="detectUpload"/>
    <div class="tool-group">
     <template v-if="detectReady">
      <button class="detect-btn" :disabled="detecting" @click="detectCurrent">{{detecting?'识别中…':'识别当前画面'}}</button>
      <button :disabled="detecting" @click="fileInput.click()">上传照片识别</button>
      <button v-if="detection" @click="clearDetection">返回原画面</button>
     </template>
     <button v-if="!activeVideo&&!detection" @click="overlay=!overlay">{{overlay?'隐藏标注':'显示标注'}}</button>
     <button v-if="feed.id==='PHOTO-DEMO-03'" @click="showRealPhotos=true">查看真实岗位照片（{{realPhotos.length}}）</button>
    </div>
    <div v-if="analyzers.length" class="tool-group analyze-group">
     <span class="analyze-switch" role="radiogroup" aria-label="研判模型"><button v-for="m in analyzers" :key="m" type="button" role="radio" :aria-checked="analyzeModel===m" :class="{on:analyzeModel===m}" :disabled="analyzing" @click="analyzeModel=m">{{ANALYZERS[m].label}}<small>{{ANALYZERS[m].hint}}</small></button></span>
     <button class="analyze-btn" :disabled="analyzing" @click="analyzeCurrent">{{analyzing?`小智看图中… ${analysisElapsed} 秒`:'小智看图研判'}}</button>
    </div>
   </div>
   <p v-if="videoError" class="viewer-note">视频加载失败，已显示静态示例</p>
  </div>

  <div v-if="detection||detectError" class="detect-result" role="status">
   <template v-if="detection"><b>模型识别 · {{detection.source}}</b><span>{{detectionSummary}}</span><span v-if="detection.suspected_falls.length" class="detect-alert">疑似跌倒 {{detection.suspected_falls.length}} 处</span><small>YOLO 检测与姿态估计，用时 {{detection.ms}} 毫秒。这是模型观察，可能漏检或误判，须由人员核查。</small></template>
   <span v-else class="detect-alert">{{detectError}}</span>
  </div>
 </div>

 <!-- 右：小智看图研判（真实） + 核查流程（预设演示） -->
 <div class="side-col">
  <div v-if="analyzers.length" class="analysis-result" :class="{idle:!analyzing&&!analysis&&!analysisError}" role="status" aria-live="polite">
   <div class="analysis-head"><b>小智看图研判<template v-if="analysis"> · {{analysis.source}}</template></b><small v-if="analysis">{{ANALYZERS[analysis.provider]?.label||analysis.model}} · {{Math.round(analysis.ms/1000)}} 秒</small></div>
   <template v-if="analysis">
    <p class="analysis-summary">{{analysis.summary}}</p>
    <div class="analysis-cols">
     <div><span>看得见的事实</span><ul><li v-for="(x,i) in analysis.observations" :key="'o'+i">{{x}}</li></ul></div>
     <div><span>可能的风险</span><ul><li v-for="(x,i) in analysis.risks" :key="'r'+i">{{x}}</li></ul></div>
     <div><span>须到现场核实</span><ul><li v-for="(x,i) in analysis.verify" :key="'v'+i">{{x}}</li></ul></div>
    </div>
    <div class="analysis-foot">
     <span v-if="analysis.roles.length" class="analysis-roles">建议岗位：<b v-for="r in analysis.roles" :key="r" class="analysis-role">{{r}}</b><button @click="adoptRoles">加入关联岗位</button></span>
     <small>模型读图判断，可能看错或遗漏，须由岗位人员现场核查后再处置。</small>
    </div>
   </template>
   <p v-else-if="analyzing" class="analysis-wait">正在用 {{ANALYZERS[analyzeModel].label}} 看这帧画面，{{ANALYZERS[analyzeModel].wait}}（已用 {{analysisElapsed}} 秒）。</p>
   <p v-else-if="analysisError" class="detect-alert">{{analysisError}}</p>
   <p v-else class="analysis-wait">点视频下方的“小智看图研判”，小智会读当前这一帧，列出看得见的事实、可能的风险和须到现场核实的事项。</p>
  </div>

  <div class="analysis">
   <small>预设案例 · 核查流程演示</small>
   <ol class="stages"><li v-for="(s,i) in stages" :key="s" :class="{done:i<=step}"><b>{{i+1}}</b>{{s}}</li></ol>
   <h3>{{step===0?'从视频与照片收集线索':feed.finding}}</h3>
   <p>{{step===0?'在画面上方切换来源查看不同视角，点击下方按钮逐步展开识别与核查流程。':feed.observation}}</p>
   <div class="unknown"><b>仍需核实</b><p>{{feed.unknown}}</p></div>
   <div v-if="step>=1" class="responsible">
    <b>建议关联岗位 <small>可多选，也可手动加入其他岗位</small></b>
    <div class="role-chips"><span v-for="r in selectedRolesFor(feed)" :key="r" class="role-chip">{{r}}<button type="button" @click="removeRole(feed,r)" :aria-label="'移除'+r">×</button></span><span v-if="!selectedRolesFor(feed).length" class="role-empty">尚未关联岗位</span></div>
    <div class="role-options"><label v-for="r in ROLE_OPTIONS" :key="r"><input type="checkbox" :checked="selectedRolesFor(feed).includes(r)" @change="toggleRole(feed,r)"/>{{r}}</label></div>
    <div class="role-add"><input v-model="customRoleInput" placeholder="手动添加其他岗位" @keyup.enter="addCustomRole(feed)"/><button type="button" @click="addCustomRole(feed)">添加</button></div>
   </div>
   <div v-if="step>=2" class="relay"><b>岗位接力 · 模拟保安岗</b><p>补拍通道全景与排水口近景，检查现场通行条件并反馈。</p></div>
   <div v-if="step===3" class="outcome"><b>人工核查：继续补证</b><p>已有近景材料，但缺排水测试与现场通行确认；保留待核查状态，不自动判定安全。</p></div>
   <button class="primary" v-if="step<3" @click="advance">{{selected>=3?'返回积水协同演示':['展示预设识别结果','演示岗位补拍','查看人工核查结果'][step]}} →</button>
   <button v-else @click="step=0;selected=0">重新演示</button>
  </div>
 </div>
</div>

<section class="example-gallery">
 <h3>更多现场示例 <small>点任一张切换到上方画面，可识别或看图研判</small></h3>
 <div class="example-grid"><button v-for="(example,i) in feeds.slice(3)" :key="example.id" :class="{active:selected===i+3}" @click="selected=i+3;step=1"><span class="example-thumb" :style="example.photo?{backgroundImage:`url(${example.photo})`,backgroundSize:'cover',backgroundPosition:'center'}:{backgroundImage:`url(${example.asset})`,backgroundPosition:example.thumb,backgroundSize:`${(example.columns||3)*100}% auto`}"/><b>{{example.name}}</b><small>{{example.tag}}</small><span class="role-badge">{{example.role}}</span></button></div>
</section>

<footer class="perception-foot">
 <details class="warning-process"><summary>图片 / 视频如何形成预警线索</summary><p>{{detectReady?'本页的预设案例与文字研判是演示内容；点击“识别当前画面”或“上传照片识别”得到的方框和计数来自真实的识别服务。':'当前展示流程说明与预设案例，尚未接入真实影像识别服务。'}}</p><div class="warning-steps"><article><b>01 · 采集与质量检查</b><p>保留设备、位置、采集时间和原始画面。视频按时间抽帧，模糊或遮挡画面提示补采。</p></article><article><b>02 · 识别可见现象</b><p>视觉模型识别疑似积水、烟雾、通道障碍等，返回画面区域、时间点和不确定项。</p></article><article><b>03 · 规则与连续性判断</b><p>视频核对连续多帧是否持续出现，再结合区域用途和业务规则形成提示；单张照片不判断趋势。</p></article><article><b>04 · 人工核查与处置</b><p>候选提示携带原始证据，交给责任岗位确认、补拍或排除误报，之后按权限安排处置。</p></article></div><div class="warning-example"><b>本例候选提示 · {{step>=1?feed.finding+'，待现场核查':'等待展开预设识别结果'}}</b><p>依据：{{feed.id}} · {{feed.time}} · {{feed.tag}}。{{feed.unknown}}</p><p>下一步：{{feed.nextStep||(selected>=3?'交对应责任岗位补充现场材料并核查。':'补拍全景和排水口、现场核查。')}}系统关注提示不等于官方预警，不自动发布撤离或恢复指令。</p></div></details>
 <p class="perception-note">本页影像为演练示例，不是实时采集画面。</p>
</footer>
</div>
<div v-if="showRealPhotos" class="modal-backdrop" @click.self="showRealPhotos=false"><div class="real-photos-modal" role="dialog" aria-modal="true" aria-label="真实岗位照片"><header><h3>真实岗位照片 <small>真实数据 · 非模拟</small></h3><button class="icon-close" @click="showRealPhotos=false" aria-label="关闭">×</button></header><p v-if="!realPhotos.length" class="photos-empty">当前活动暂无岗位上传的现场照片；执行人员在"我的当班"提交任务时可以拍照上传，上传后会出现在这里。</p><div v-else class="real-photos-grid"><router-link v-for="p in realPhotos" :key="p.id" class="real-photo-card" :to="{path:'/workbench/'+(canDecide?'dispatch':'tasks'),query:{activity:activityId}}" @click="showRealPhotos=false"><img :src="p.url" :alt="p.workTitle"/><div class="real-photo-meta"><b>{{p.workTitle}}</b><span>{{p.workLocation||'地点待补充'}}</span><span>{{p.uploader}} · {{new Date(p.created_at).toLocaleString('zh-CN')}}</span></div></router-link></div></div></div>
</section>
</template>
<style scoped>
.role-badge{display:inline-block;margin-top:6px;font-size:10px;letter-spacing:.03em;color:#1f6e5c;background:#dff3ec;border-radius:4px;padding:2px 7px}
.example-grid button{position:relative}.example-grid .role-badge{position:absolute;top:6px;right:6px;margin-top:0;background:#ffffffee;box-shadow:0 1px 3px #0001}
.analysis .responsible{padding:12px;margin:14px 0;background:#eef8f4;border-left:2px solid #3b9279}.analysis .responsible b{color:#1f6e5c;display:flex;align-items:center;gap:8px;flex-wrap:wrap}.analysis .responsible b small{font-weight:400;font-size:10px;color:#5c8b7a}
.role-chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}.role-chip{display:inline-flex;align-items:center;gap:5px;font-size:11px;color:#1f6e5c;background:#dff3ec;border-radius:4px;padding:3px 4px 3px 8px}.role-chip button{border:0;background:none;color:#1f6e5c;cursor:pointer;padding:0 3px;font-size:13px;line-height:1}.role-empty{font-size:11px;color:#8b97a1}
.role-options{display:flex;flex-wrap:wrap;gap:10px;margin-top:10px;font-size:12px;color:#425a54}.role-options label{display:flex;align-items:center;gap:5px;cursor:pointer}
.role-add{display:flex;gap:8px;margin-top:10px}.role-add input{flex:1;border:1px solid #cfe0da;border-radius:6px;padding:6px 9px;font-size:12px;color:#24343d}.role-add button{border:1px solid #3b9279;background:#fff;color:#1f6e5c;border-radius:6px;padding:6px 12px;font-size:12px;cursor:pointer}.role-add button:hover{background:#eef8f4}
.frame.has-video{aspect-ratio:16/9;background:#081720}.frame video{display:block;position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#081720}.top-actions a{color:#23756e;border:1px solid #dce2e7;border-radius:6px;padding:8px 12px;font-size:12px;white-space:nowrap}
.modal-backdrop{position:fixed;inset:0;background:#11263466;z-index:100;display:grid;place-items:center;padding:20px}
.real-photos-modal{position:relative;width:min(760px,100%);max-height:85vh;overflow:auto;background:#fff;border-radius:12px;padding:24px;box-shadow:0 20px 80px #122c4222}
.real-photos-modal header{display:flex;align-items:center;justify-content:space-between;padding:0;border:0;margin-bottom:16px}
.real-photos-modal h3{font-size:18px;color:#1f3a33;display:flex;align-items:center;gap:10px}
.real-photos-modal h3 small{font-size:11px;font-weight:400;color:#2d7a5f;background:#eaf6f0;border:1px solid #bfe3d2;border-radius:4px;padding:3px 8px}
.icon-close{border:0;background:none;font-size:22px;line-height:1;color:#8b97a1;cursor:pointer;padding:0 6px}
.real-photos-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:14px}
.real-photo-card{display:block;border:1px solid #e3eae8;border-radius:8px;overflow:hidden;background:#f8faf9}
.real-photo-card img{width:100%;aspect-ratio:4/3;object-fit:cover;display:block}
.real-photo-meta{padding:8px 10px}
.real-photo-meta b{display:block;font-size:12px;color:#2a3f3a;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.real-photo-meta span{display:block;font-size:10px;color:#8b9ba6;margin-top:2px}
.photos-empty{font-size:13px;color:#8b9ba6;padding:14px 0}
.analysis .relay{padding:12px;margin:14px 0;background:#f3f7f7;border-left:2px solid #8aa6a0}.analysis .relay b{color:#425a54}
.example-gallery{padding:0 20px 20px}.example-gallery h3{font-size:16px;margin-bottom:12px;color:#24343d}.example-gallery h3 small{font-size:11px;font-weight:400;color:#8b97a1;margin-left:10px}.example-grid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px}@media(max-width:1100px){.example-grid{grid-template-columns:repeat(4,minmax(0,1fr))}}.example-grid button{min-width:0;text-align:left;padding:6px;background:#f6f9f8;border:1px solid #e3eae8;border-radius:6px}.example-grid button.active{border-color:#3b9279}.example-thumb{display:block;aspect-ratio:4/3;background-size:300% auto;background-repeat:no-repeat;border-radius:4px;margin-bottom:9px}.example-grid b,.example-grid small{display:block;font-size:11px;line-height:1.7}.example-grid b{color:#24343d}.example-grid small{color:#8b97a1}@media(max-width:650px){.example-gallery{padding:0 12px 16px}.example-grid{grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}.example-grid button{padding:4px}.example-thumb{margin-bottom:5px}.example-grid b{font-size:10px;line-height:1.4}.example-grid small{display:none}.example-grid .role-badge{font-size:9px;padding:1px 4px;top:4px;right:4px}.example-gallery h3 small{display:block;margin:4px 0 0}}.warning-process{margin:0;padding:12px 16px;border:1px solid #e3eae8;border-radius:10px;background:#f8faf9}.warning-process summary{font-size:13px;cursor:pointer;color:#24343d}.warning-steps{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:16px}.warning-steps article{padding:16px;background:#fff;border:1px solid #e3eae8;border-radius:8px}.warning-steps b{font-size:13px;color:#248e7e}.warning-example{margin-top:16px;padding:16px;border-left:3px solid #df763b;background:#fff8f1}.warning-example b{font-size:14px;color:#a85a28}@media(max-width:650px){.warning-steps{grid-template-columns:1fr}.perception-foot{padding:0 12px 16px}.warning-process{padding:16px}.viewer-bar,.viewer-bottom{flex-wrap:wrap;gap:8px}}.weather-slot{padding:0 20px}.perception{margin:22px 0;border:1px solid #e3eae8;background:#fff;border-radius:14px;overflow:hidden;color:#24343d}.perception header{display:flex;align-items:center;justify-content:space-between;padding:22px 26px;gap:16px;border-bottom:1px solid #eef1f3}.perception h2{margin:7px 0;font-size:22px;color:#1f3a33}.perception header small{font-size:10px;letter-spacing:2.5px;color:#248e7e}.perception p{font-size:12px;line-height:1.8;color:#748590;margin:8px 0}.top-actions{display:flex;align-items:center;gap:12px}.demo-tag{font-size:11px;color:#b17a40;background:#fff9f1;padding:7px 10px;border:1px solid #efd6be;border-radius:5px}.perception button{cursor:pointer;color:#4e616d;border:1px solid #dce2e7;background:#fff;border-radius:6px;padding:8px 12px;font:inherit;font-size:12px}.perception button:hover{background:#f1f4f6}.disclaimer{padding:10px 26px;font-size:11px;background:#f6f9f8;color:#8b97a1;line-height:1.7;border-bottom:1px solid #eef1f3}.sensing-layout{display:grid;grid-template-columns:minmax(0,1fr) 340px;align-items:start;gap:18px;padding:20px}.stage-col{min-width:0}.side-col{min-width:0;display:flex;flex-direction:column;gap:14px}.source-tabs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-bottom:12px}.source-tabs>button{display:flex;align-items:center;gap:10px;text-align:left;min-width:0;background:#f6f9f8;border:1px solid #e3eae8;padding:10px 12px;border-radius:8px}.source-tabs>button.active{border-color:#3b9279;background:#edf7f2;box-shadow:inset 0 -2px 0 #3b9279}.source-text{flex:1;min-width:0}.source-text b{display:block;font-size:13px;color:#24343d}.source-text small{display:block;font-size:10px;color:#8b97a1;margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.source-tabs .role-badge{margin-top:0;flex:none}.source-icon{font-size:22px;color:#3b9279;flex:none}.viewer{min-width:0;border:1px solid #e3eae8;border-radius:8px;overflow:hidden}.viewer-bar,.viewer-bottom{display:flex;justify-content:space-between;align-items:center;font-size:11px;padding:10px 12px;background:#f6f9f8}.viewer-bottom{flex-wrap:wrap;gap:8px}.tool-group{display:flex;flex-wrap:wrap;align-items:center;gap:8px}.tool-group button{white-space:nowrap}.viewer-note{margin:0!important;padding:0 12px 10px;background:#f6f9f8;color:#b13e36!important}.viewer-bar b{color:#24343d}.viewer-bar span,.viewer-bottom span{color:#8b97a1}.frame{height:auto;aspect-ratio:5 / 3;width:100%;max-width:100%;margin:0;background-image:url('/images/perception-demo-triptych.png');background-size:300% auto;background-repeat:no-repeat;position:relative;background-color:#e7ebec}.watermark{position:absolute;top:15px;left:15px;font-size:10px;color:#fff;background:#00000080;padding:6px;letter-spacing:1px;border-radius:3px}.frame-caption{position:absolute;bottom:14px;left:14px;background:#000000a0;padding:5px 8px;color:#fff;font-size:10px;border-radius:3px}.recognition-box{position:absolute;left:37%;top:42%;width:32%;height:30%;border:2px solid #df763b;box-shadow:0 0 0 1px #ffffffaa}.recognition-box span{position:absolute;bottom:100%;left:-2px;white-space:nowrap;background:#df763b;color:#fff;font-size:10px;padding:5px;border-radius:3px}.analysis{padding:16px;background:#f6f9f8;border-radius:8px;border:1px solid #e3eae8}.analysis>small{color:#248e7e;font-size:11px}.analysis h3{font-size:18px;line-height:1.6;color:#1f3a33}.analysis b{font-size:12px}.unknown,.outcome{padding:12px;margin:14px 0;background:#fff8ec;border-left:2px solid #d8a13b}.unknown b,.outcome b{color:#a07427}.analysis .primary{background:#248e7e;border:0;color:#fff;width:100%;margin-top:12px}.analysis .primary:hover{background:#1d7568}.analysis>button:not(.primary){width:100%;margin-top:12px}.stages{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px;list-style:none;margin:10px 0 12px;padding:0;font-size:11px;color:#8b97a1}.stages li{display:flex;flex-direction:column;align-items:center;gap:4px;text-align:center;padding-top:6px;border-top:2px solid #e3eae8}.stages b{border:1px solid;border-radius:50%;width:20px;height:20px;display:grid;place-items:center;font-size:11px}.stages .done{color:#248e7e;border-top-color:#3b9279}@media(max-width:1200px){.sensing-layout{grid-template-columns:minmax(0,1fr)}.side-col{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));align-items:start}}@media(max-width:860px){.side-col{display:flex}}@media(max-width:650px){.perception header{align-items:flex-start;flex-direction:column}.sensing-layout{padding:12px;gap:12px}.source-tabs{gap:6px}.source-tabs>button{flex-direction:column;align-items:flex-start;gap:4px;padding:8px}.source-icon,.source-text small{display:none}.frame{height:auto;aspect-ratio:5 / 3;width:100%;max-width:100%}.recognition-box span{white-space:normal;width:140px}}
.perception-foot{padding:0 20px 18px}.perception-foot .perception-note{margin:10px 2px 0;font-size:12px;color:#7d8993}
.detect-layer{position:absolute;inset:0;background:#081720;z-index:2}.detect-layer img,.detect-layer svg{position:absolute;inset:0;width:100%;height:100%}.detect-layer img{object-fit:contain}
.detect-result{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px;margin:10px 0 0;padding:10px 14px;background:#eef6f5;border:1px solid #cfe3df;border-radius:8px;font-size:13px;color:#24343d}.detect-result b{color:#1c5458}.detect-result small{flex-basis:100%;color:#6b7f87;font-size:12px}.detect-alert{color:#b13e36;font-weight:600}
.tool-group .detect-btn{background:#23756e;border-color:#23756e;color:#fff}.tool-group button:disabled{opacity:.55;cursor:wait}
.perception .analyze-btn{background:#1c5458;border-color:#1c5458;color:#fff;font-weight:600}.perception .analyze-btn:hover{background:#174650}
.analysis-result{margin:0;padding:14px 16px;background:#f7fbfa;border:1px solid #cfe3df;border-left:4px solid #23756e;border-radius:8px;font-size:13px;color:#24343d}
.analysis-result .analysis-head{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 12px;align-items:baseline}.analysis-result .analysis-head b{color:#1c5458;font-size:14px}.analysis-result .analysis-head small,.analysis-result .analysis-foot small{color:#7d8b94;font-size:12px}
.analysis-summary{margin:8px 0 10px;padding:0;background:none;border:0;font-size:15px;font-weight:600;color:#17323b}
.analysis-result.idle{border-left-width:1px;border-style:dashed;background:#fbfdfc}.analysis-cols{display:grid;grid-template-columns:1fr;gap:8px}.analysis-cols>div{background:#fff;border:1px solid #e2ebe9;border-radius:6px;padding:8px 10px}.analysis-cols span{display:block;font-size:12px;color:#5f7380;margin-bottom:4px}.analysis-cols ul{margin:0;padding-left:16px}.analysis-cols li{line-height:1.6}
.analysis-cols>div:nth-child(3){background:#fffaf0;border-color:#f0e0bf}
.analysis-result .analysis-foot{display:flex;flex-direction:column;gap:8px;margin-top:10px}.analysis-roles{display:flex;flex-wrap:wrap;align-items:center;gap:4px}.analysis-role{display:inline-block;margin:0 4px;padding:1px 8px;border-radius:10px;background:#e3f1ee;color:#1c5458;font-weight:600}.analysis-result .analysis-foot button{margin-left:auto;font-size:12px;padding:3px 10px;border:1px solid #23756e;border-radius:6px;background:#fff;color:#1c5458;cursor:pointer}
.analysis-wait{margin:0;color:#45606b}

.analyze-switch{display:inline-flex;border:1px solid #cfdcd9;border-radius:6px;overflow:hidden;vertical-align:middle}.analyze-switch button{border:0;border-radius:0;background:#fff;color:#4c616b;padding:5px 10px;font-size:12px;cursor:pointer}.analyze-switch button+button{border-left:1px solid #cfdcd9}.analyze-switch button.on{background:#e3f1ee;color:#1c5458;font-weight:600}.analyze-switch small{margin-left:4px;font-size:11px;color:#7d8b94;font-weight:400}
@media(max-width:860px){.tool-group{width:100%}.tool-group>button{flex:1 1 auto}.analyze-switch{flex:1 1 100%}.analyze-switch button{flex:1}.analyze-group .analyze-btn{flex:1 1 100%}}
</style>
