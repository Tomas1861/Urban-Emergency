<script setup>
import {computed,ref,watch,onMounted,onUnmounted} from 'vue'
import http from '../api/client.js'
import {auth} from '../workbench/auth.js'
import PhotoVerificationTask from './PhotoVerificationTask.vue'
const props=defineProps({realPhotos:{type:Array,default:()=>[]},activityId:String,canDispatch:Boolean,taskSection:String,photosBusy:Boolean,photosError:String})
defineEmits(['reload-photos'])
const open=ref(true),selected=ref(0),step=ref(0),overlay=ref(true),showRealPhotos=ref(false)
const FIRST_EXAMPLE=4 // 前四项是画面上方的来源按钮，其余是示例
const feeds=[
 {name:'无人机巡查',id:'UAV-DEMO-01',video:'/videos/slipway-scenes/uav-patrol.mp4?v=1',poster:'/images/slipway-scenes/uav-patrol.jpg',photo:'/images/slipway-scenes/uav-patrol.jpg',time:'T+00:00',position:'0% 50%',tag:'雨中巡航',role:'保安',finding:'雨中滨江步道与船台全景',observation:'无人机沿滨江步道巡航：路面湿滑反光，游客撑伞通行，可同时看到船台、塔吊与江岸的位置关系，便于确定重点巡查路段。',unknown:'航拍看不出水深、排水是否通畅和地面防滑情况；需岗位人员到低洼处和台阶处实地核查。'},
 {name:'固定摄像头',id:'CAM-DEMO-02',video:'/videos/slipway-review/固定摄像头-功能展示-模拟标注.mp4?v=slipway-v2',poster:'/videos/slipway-review/参考/船台公园-官方照片02.jpg',time:'T+00:30',position:'50% 50%',tag:'作业区观察',role:'保安',finding:'作业人员防护与通道占用线索',observation:'以船台公园实景为参考合成的固定视角演练画面，演示安全帽佩戴与临时堆放占道两类线索；标注框和数值为预设示例。',unknown:'画面人物与标注均为合成演练，不是视觉模型的实时识别结果；实际防护与通道情况需现场人员核查。'},
 {name:'岗位拍照',id:'PHOTO-DEMO-03',photo:'/images/slipway-scenes/post-photo.jpg',time:'T+03:00',position:'100% 50%',tag:'现场近景',role:'保安',finding:'补充地面与排水口细节',observation:'模拟岗位补拍排水口和湿滑地面近景，作为人工核查材料。',unknown:'照片仍不能证明排水畅通；需人员检查并说明结论。'},
 {name:'巡检小车',id:'UGV-DEMO-04',video:'/videos/fuxing-car/car-patrol.mp4?v=1',poster:'/images/fuxing-car/car-patrol.jpg',photo:'/images/fuxing-car/car-patrol.jpg',time:'实地巡检',position:'50% 50%',tag:'移动巡检',role:'保安',finding:'小车到点停靠，近距查看路面与通道',observation:'巡检小车在复兴岛园区道路和场馆内按路线巡航：到巡检点停靠，近距离查看路面碎片、护栏和侧通道占用；进入室内换位查看消防器材取用空间，异常画面连同点位和时间回传小智。',unknown:'小车只看得到它到过的点位和角度；护栏是否松动、器材能否取用、通道净宽是否够，仍需岗位人员到场确认。',nextStep:'把小车回传的点位和画面交对应岗位到场核查，处置后让小车回到同一点位复拍。'},
 {name:'高位摄像头 · 雨中引导',id:'CAM-DEMO-18',video:'/videos/slipway-scenes/cam-guidance.mp4?v=1',poster:'/images/slipway-scenes/cam-guidance.jpg',photo:'/images/slipway-scenes/cam-guidance.jpg',time:'T+03:30',position:'50% 50%',tag:'客流引导',role:'保安',finding:'步道人流与引导人员位置',observation:'高位视角下，几名穿反光背心的工作人员分散在滨江步道和船台边，引导撑伞游客沿步道单向通行。',unknown:'画面看不出引导口令是否清楚、游客是否按引导绕开湿滑区域；需结合对讲记录和现场反馈确认。'},
 {name:'入口摄像头 · 排队聚集',id:'CAM-DEMO-19',video:'/videos/slipway-scenes/cam-entrance.mp4?v=1',poster:'/images/slipway-scenes/cam-entrance.jpg',photo:'/images/slipway-scenes/cam-entrance.jpg',time:'T+04:30',position:'50% 50%',tag:'入口客流',role:'保安',finding:'入口闸机前排队聚集',observation:'入口闸机前排起二三十人的队伍并向步道延伸，两名工作人员在闸机两侧引导分流，队伍持续缓慢前移。',unknown:'画面看不出排队时长、后续到达人数和闸机通过速度；需结合检票数据和现场反馈判断是否要增开通道或限流。'},
 {name:'无人机 · 船台低洼积水',id:'UAV-DEMO-20',video:'/videos/slipway-scenes/uav-lowwater.mp4?v=1',poster:'/images/slipway-scenes/uav-lowwater.jpg',photo:'/images/slipway-scenes/uav-lowwater.jpg',time:'T+05:30',position:'50% 50%',tag:'积水巡查',role:'保洁',finding:'船台铁轨槽与步道低洼处积水',observation:'低空航拍可见船台铁轨槽和滨江步道低洼处连片积水，有游客撑伞经过，一名工作人员在积水边缘查看。',unknown:'航拍无法测量水深，也看不出排水口是否堵塞；需保洁和设施人员到现场测量、疏通，并决定是否设置绕行。'},
 {name:'岗位拍摄 · 临时用电',id:'PHOTO-DEMO-21',video:'/videos/slipway-scenes/post-power-walk.mp4?v=1',poster:'/images/slipway-scenes/post-power-walk.jpg',photo:'/images/slipway-scenes/post-power-walk.jpg',time:'T+06:30',position:'50% 50%',tag:'用电隐患',role:'设施保障',finding:'配电箱置于湿地，电缆横过步道',observation:'巡查人员边走边拍：摊位旁的临时配电箱直接放在潮湿地面上，拖线盘和多根电缆横过步道，旁边有积水，行人从电缆上跨过。',unknown:'画面不能确认是否带电、有无漏电保护和防水等级；需电工到场断电检查、架高配电箱并加线槽盖板。'},
 {name:'无人机 · 雨后积水',id:'IMG-DEMO-04',photo:'/images/slipway-scenes/uav-water.jpg',time:'T+04:00',position:'0% 14.2857%',thumb:'0% 0%',asset:'/images/perception-examples-six.png',tag:'航拍补充',role:'保安',finding:'路面疑似积水区域',observation:'预设画面展示路面反光与积水线索，可辅助选择现场核查位置。',unknown:'无水深和排水测量，不能判断通行安全。'},
 {name:'摄像头 · 通道障碍',id:'IMG-DEMO-05',photo:'/images/slipway-scenes/cam-blocked.jpg',time:'T+05:00',position:'50% 14.2857%',thumb:'50% 0%',asset:'/images/perception-examples-six.png',tag:'通道检查',role:'保安',finding:'通道内存在疑似障碍物',observation:'预设示例中纸箱与推车占用部分行走空间，需要人员确认并清理。',unknown:'不能从单帧准确测量净宽或认定出口失效。'},
 {name:'摄像头 · 入口聚集',id:'IMG-DEMO-06',photo:'/images/slipway-scenes/cam-crowd.jpg',time:'T+06:00',position:'100% 14.2857%',thumb:'100% 0%',asset:'/images/perception-examples-six.png',tag:'客流观察',role:'保安',finding:'入口附近人员聚集线索',observation:'预设示例展示入口附近人员停留，建议结合连续视频和现场反馈核查。',unknown:'没有真实密度测量或速度数据，不能认定拥挤踩踏风险等级。'},
 {name:'岗位照片 · 临时用电',id:'IMG-DEMO-07',photo:'/images/slipway-scenes/post-power.jpg',time:'T+07:00',position:'0% 85.7143%',thumb:'0% 100%',asset:'/images/perception-examples-six.png',tag:'设备核查',role:'设施保障',finding:'湿地附近的临时用电设施',observation:'预设画面展示配电设施、线缆和地面条件，建议交专业人员核查防护。',unknown:'画面无法确认绝缘、接地、漏电或是否带电。'},
 {name:'岗位照片 · 设施检查',id:'IMG-DEMO-08',photo:'/images/slipway-scenes/post-facility.jpg',time:'T+08:00',position:'50% 85.7143%',thumb:'50% 100%',asset:'/images/perception-examples-six.png',tag:'临建检查',role:'设施保障',finding:'临建设施连接部位检查',observation:'预设岗位拍照展示设施检查过程，可关联专业检查记录。',unknown:'照片不代表结构检测通过，承载能力需专业依据。'},
 {name:'岗位照片 · 排水补拍',id:'IMG-DEMO-09',photo:'/images/slipway-scenes/post-drain.jpg',time:'T+09:00',position:'100% 85.7143%',thumb:'100% 100%',asset:'/images/perception-examples-six.png',tag:'补证近景',role:'保洁',finding:'排水口与相邻行走区域',observation:'预设近景补充排水口周边情况，供核对积水范围和通道条件。',unknown:'需检查堵塞与排水能力，不能只凭一张照片确认恢复。'},
 {"name": "临时商亭 · 疑似烟雾", "id": "IMG-DEMO-10", "photo": "/images/slipway-scenes/inc-smoke.jpg", "time": "演练 T+10:00", "position": "0% 14.2857%", "thumb": "0% 0%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "烟雾线索", "role": "保安", "finding": "商亭附近出现疑似烟雾", "observation": "模拟画面展示商亭屋顶附近的灰白色烟雾，需要核查来源与周边人员情况。", "unknown": "无法仅凭画面区分烟气、水汽或确认火情。", "nextStep": "由保安岗核查烟雾来源，上报协同调度并按已批准预案处理。"},
 {"name": "临建设施 · 倾倒受损", "id": "IMG-DEMO-11", "photo": "/images/slipway-scenes/inc-collapsed.jpg", "time": "演练 T+11:00", "position": "33.3333% 14.2857%", "thumb": "33.3333% 0%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "设施异常", "role": "设施保障", "finding": "标牌倒伏与棚架倾斜", "observation": "模拟画面展示倒伏标牌及倾斜棚架，需要核查受影响范围。", "unknown": "照片无法判断结构稳定性、风速或倒伏原因。", "nextStep": "通知设施保障岗现场检查，核实隔离范围并安排专业复核。"},
 {"name": "活动入口 · 通行拥堵", "id": "IMG-DEMO-12", "photo": "/images/slipway-scenes/inc-congestion.jpg", "time": "演练 T+12:00", "position": "66.6667% 14.2857%", "thumb": "66.6667% 0%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "客流异常", "role": "保安", "finding": "入口人员密集排队", "observation": "模拟画面展示入口通道两侧密集排队，需要结合连续视频观察通行情况。", "unknown": "单帧不能确认人数、密度变化、拥堵持续时间或踩踏事件。", "nextStep": "交保安岗核查人流与通道状况，依据现场情况和预案组织引导。"},
 {"name": "湿滑路面 · 人员跌倒", "id": "IMG-DEMO-13", "photo": "/images/slipway-scenes/inc-fall.jpg", "time": "演练 T+13:00", "position": "100% 14.2857%", "thumb": "100% 0%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "人员求助", "role": "医疗保障", "finding": "有人坐于湿滑路面并接受帮助", "observation": "模拟跌倒场景中，一人坐地、另一人伸手协助，应核查是否需要医疗帮助。", "unknown": "无法从照片判断受伤程度或确定跌倒原因。", "nextStep": "由保安岗确认人员状况，联系医疗保障岗评估并检查周边路面。"},
 {"name": "夜间活动 · 照明异常", "id": "IMG-DEMO-14", "photo": "/images/slipway-scenes/inc-lighting.jpg", "time": "演练 T+14:00", "position": "0% 85.7143%", "thumb": "0% 100%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "照明异常", "role": "设施保障", "finding": "部分活动区域照明不足", "observation": "模拟局部停电场景展示较暗步道和手电照明，需要核对供电与应急照明状态。", "unknown": "画面偏暗不等于已经停电，也不能判断电气故障位置。", "nextStep": "联系设施保障岗核查供电与应急照明，反馈通行区域照明情况。"},
 {"name": "园区步道 · 树枝坠落", "id": "IMG-DEMO-15", "photo": "/images/slipway-scenes/inc-branch.jpg", "time": "演练 T+15:00", "position": "33.3333% 85.7143%", "thumb": "33.3333% 100%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "通道受阻", "role": "保洁", "finding": "断枝占用步道", "observation": "模拟画面展示较大断枝横在步道上，需要核查通行影响及树木状况。", "unknown": "不能仅凭画面确认剩余树体安全或排除继续坠落风险。", "nextStep": "由保洁岗报告并清理步道，联系设施保障岗检查树体是否需要专业处置。"},
 {"name": "施工边界 · 围挡受损", "id": "IMG-DEMO-16", "photo": "/images/slipway-scenes/inc-fence.jpg", "time": "演练 T+16:00", "position": "66.6667% 85.7143%", "thumb": "66.6667% 100%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "边界异常", "role": "设施保障", "finding": "临时隔离设施倒伏", "observation": "模拟画面展示施工区域旁部分隔离设施倾倒，需要确认边界防护是否完整。", "unknown": "无法确认施工状态、现场危险范围或围挡失效原因。", "nextStep": "通知设施保障岗核查隔离边界与人员通行情况，安排修复和复核。"},
 {"name": "滨水岸线 · 防护缺口", "id": "IMG-DEMO-17", "photo": "/images/slipway-scenes/inc-waterfront.jpg", "time": "演练 T+17:00", "position": "100% 85.7143%", "thumb": "100% 100%", "columns": 4, "asset": "/images/perception-incidents-eight.png", "tag": "临水隐患", "role": "保安", "finding": "临水栏杆缺口附近有遗留物", "observation": "模拟画面展示临水防护缺口与遗留背包，现场人员正在接近核查。", "unknown": "遗留物不能证明有人落水；人员情况与防护有效性仍需现场确认。", "nextStep": "交保安岗核对人员及防护情况，发现实际险情后按预案联络救援。"},
 // 巡检小车在复兴岛园区与场馆内发现的应急场景
 {group:'car',name:'园区入口 · 人群聚集',id:'UGV-HZ-01',photo:'/images/fuxing-car/hz-crowd.jpg',time:'小车巡检 · 入口道路',tag:'客流聚集',role:'保安',finding:'入口道路沿护栏排起长队',observation:'小车低位视角：入口道路一侧沿护栏排起长队，队尾延伸到车行道边，后方可见船坞吊车。',unknown:'低位画面看不到队首和闸机通过速度；排队人数和是否需要分流须现场确认。',nextStep:'交保安岗到入口核实排队长度，按预案增开通道或分段放行，小车靠边让行。'},
 {group:'car',name:'场馆舞台侧 · 电线绝缘破损',id:'UGV-HZ-02',photo:'/images/fuxing-car/hz-cable.jpg',fit:'contain',time:'小车巡检 · 场馆内部',tag:'用电隐患',role:'设施保障',finding:'舞台侧地面电缆外皮破损',observation:'场馆舞台侧墙边，一段电缆直接铺在地面上，外皮有破损处，周边是人员走动区域。',unknown:'画面不能确认是否带电、破损深度和是否已断电；须电工到场检查。',nextStep:'通知设施保障岗断电检查、更换或包扎电缆并加线槽盖板，期间在周边设置提示。'},
 {group:'car',name:'场馆内 · 地面积水',id:'UGV-HZ-03',photo:'/images/fuxing-car/hz-water.jpg',time:'小车巡检 · 场馆内部',tag:'湿滑地面',role:'保洁',finding:'场馆通道地面一片积水',observation:'小车在场馆内巡航时停在一片积水旁，水面反光，位于人员通行的主通道上。',unknown:'看不出水的来源（漏水、清洁还是外部渗入）和是否仍在扩大。',nextStep:'交保洁岗清理并摆放防滑提示，同时请设施保障岗查找水源。'},
 {group:'car',name:'场馆内 · 展架倾斜',id:'UGV-HZ-04',photo:'/images/fuxing-car/hz-rack.jpg',time:'小车巡检 · 场馆内部',tag:'设施异常',role:'设施保障',finding:'展板支架向一侧倾斜',observation:'场馆柱列旁一块白色展板明显向一侧倾斜，靠近通行区域。',unknown:'无法判断底座是否松脱、是否会继续倾倒。',nextStep:'通知设施保障岗扶正加固，未处理前在周边隔出安全距离。'},
 {group:'car',name:'舞台侧 · 疑似烟雾',id:'UGV-HZ-05',photo:'/images/fuxing-car/hz-smoke.jpg',fit:'contain',time:'小车巡检 · 场馆内部',tag:'烟雾线索',role:'保安',finding:'舞台侧通道出现灰白色烟雾',observation:'舞台侧墙通道里有一团灰白色烟雾，附近有设备箱。',unknown:'画面分不清是设备烟雾、舞台烟机还是起火，也看不到烟源。',nextStep:'保安岗立即到场核查烟源，确认火情后按预案报警、疏散并取用灭火器材。'},
 {group:'car',name:'消防柜前 · 取用受阻',id:'UGV-HZ-06',photo:'/images/fuxing-car/hz-extinguisher.jpg',time:'小车巡检 · 场馆内部',tag:'消防器材',role:'保安',finding:'纸箱和器材堆在消防柜前',observation:'红色消防柜（门上标 119）前堆放了纸箱和设备箱，柜门开启空间被占用。',unknown:'看不出柜内器材是否齐全、是否在有效期内。',nextStep:'通知现场人员搬离堆放物，保持消防柜前通道净空，并请设施保障岗检查器材。'},
 {group:'car',name:'园区道路 · 盖板翘起',id:'UGV-HZ-07',photo:'/images/fuxing-car/hz-cover.jpg',time:'小车巡检 · 园区道路',tag:'绊倒隐患',role:'设施保障',finding:'路面检修盖板一角翘起',observation:'园区道路上一块检修盖板翘起，一名穿反光背心的工作人员正在查看，小车停在旁边回传画面。',unknown:'无法判断盖板下方是否有空洞，也看不出是否松动。',nextStep:'设施保障岗复位固定盖板，未处理前设置围挡和提示。'},
 {group:'car',name:'园区道路 · 人车动线交叉',id:'UGV-HZ-08',photo:'/images/fuxing-car/hz-crossing.jpg',time:'小车巡检 · 园区道路',tag:'人车混行',role:'保安',finding:'小车行进路线与行人横穿路线交叉',observation:'园区道路上几名行人横穿，小车在同一路段行进，两条动线交叉。',unknown:'单帧看不出双方速度和避让是否及时。',nextStep:'小车先降速靠边，保安岗在交叉点引导，必要时调整小车巡检路线或时段。'},
 {group:'car',name:'园区道路 · 玻璃碎片',id:'UGV-HZ-09',photo:'/images/fuxing-car/hz-glass.jpg',time:'小车巡检 · 园区道路',tag:'路面碎片',role:'保洁',finding:'路面散落碎玻璃瓶',observation:'小车近距停靠，路面上有破碎的玻璃瓶和碎片，旁边是人员通行的道路。',unknown:'画面看不出碎片散落的完整范围。',nextStep:'交保洁岗清扫并检查周边，清理完成后让小车回到同一点位复拍。'},
 {group:'car',name:'场馆侧门 · 门扇开启受阻',id:'UGV-HZ-10',photo:'/images/fuxing-car/hz-door.jpg',time:'小车巡检 · 场馆内部',tag:'疏散通道',role:'保安',finding:'推车挡在侧门开启范围内',observation:'场馆白墙侧门半开，一辆推车停在门扇开启范围内，影响通行和疏散。',unknown:'无法确认这扇门是否为指定疏散出口。',nextStep:'通知现场人员移开推车，保持门扇可完全开启，核对该门在疏散预案中的用途。'},
 {group:'car',name:'入口护栏 · 倒伏破损',id:'UGV-HZ-11',photo:'/images/fuxing-car/hz-fence.jpg',time:'小车巡检 · 入口道路',tag:'绊倒隐患',role:'设施保障',finding:'入口一段护栏倒伏在路面上',observation:'入口道路旁的一段铁马护栏倒在路面，形成绊倒点，附近有行人经过。小车在远处停住，不跨过、不搬动。',unknown:'看不出护栏连接件是否损坏、能否原样复位。',nextStep:'现场岗先划警戒区引导绕行，设施保障岗扶正并固定护栏，复核后恢复通行。'},
 {group:'car',name:'舞台走道 · 设备箱占道',id:'UGV-HZ-12',photo:'/images/fuxing-car/hz-aisle.jpg',fit:'contain',time:'小车巡检 · 场馆内部',tag:'通道占用',role:'保安',finding:'设备箱和电缆占用舞台侧走道',observation:'舞台白墙侧走道里放着两个设备箱，地面有盘绕的电缆，通道明显变窄。',unknown:'单帧不能准确测量剩余净宽。',nextStep:'先清障再放行：通知舞台人员移走设备箱、收好电缆，保安岗复核走道净空。'},
]
const galleryGroups=computed(()=>{const items=feeds.map((f,i)=>({f,i})).filter(x=>x.i>=FIRST_EXAMPLE);return [{key:'car',title:'小车巡检 · 风险演练',hint:'复兴岛实拍底图，图中的隐患为合成演练。',items:items.filter(x=>x.f.group==='car')},{key:'other',title:'更多演练场景',hint:'点任一张切换到上方画面，可识别或看图研判',items:items.filter(x=>x.f.group!=='car')}]})
// 小车实地视频：介绍片与七段场馆应急演练，点播放后才加载视频
const carClips=[
 {id:'explainer',title:'巡检小车能做什么',meta:'1 分 42 秒',video:'/videos/fuxing-car/car-explainer.mp4?v=1',poster:'/images/fuxing-car/car-explainer.jpg',desc:'用复兴岛实地照片、小车实测的场馆地图和姿态识别录屏，讲小车在应急管理、多元感知、智能巡航中的作用：移动查看、按点巡航、识别摔倒、回传小智、复拍确认。'},
 {id:'intro',title:'复兴小智介绍片',meta:'3 分钟',video:'/videos/fuxing-car/fuxing-intro.mp4?v=2',poster:'/images/fuxing-car/fuxing-intro.jpg',desc:'复兴小智的两条主线：活动应急决策（事前筹备、事中处置、事后复盘）和教学仿真；中段是小车在复兴岛的实地巡检。'},
 {id:'drill-01',title:'入口通道与人流',meta:'01 · 12 秒',video:'/videos/fuxing-car/drill-01.mp4?v=2',poster:'/images/fuxing-car/drill-01.jpg',desc:'先看人流走向再定小车路线；小车靠边降速、人员优先通过，现场岗引导和广播提示，保持主通道。'},
 {id:'drill-02',title:'护栏破损绊倒隐患',meta:'02 · 17 秒',video:'/videos/fuxing-car/drill-02.mp4?v=1',poster:'/images/fuxing-car/drill-02.jpg',desc:'倒伏护栏形成绊倒点；小车先停步，不跨过、不搬动，通知现场岗划警戒区、报告、引导改道，保持疏散通道。'},
 {id:'drill-03',title:'安全巡视两种视角',meta:'03 · 18 秒',video:'/videos/fuxing-car/drill-03.mp4?v=1',poster:'/images/fuxing-car/drill-03.jpg',desc:'机器人相机先看到走近的人，第三人称画面确认车的位置和周边间距；进入场馆仍保持人车距离，一远一近互相校验。'},
 {id:'drill-04',title:'舞台走道净空',meta:'04 · 8 秒',video:'/videos/fuxing-car/drill-04.mp4?v=2',poster:'/images/fuxing-car/drill-04.jpg',desc:'舞台侧走道里的设备箱和电缆让通道变窄；按清障、引导、复核的顺序处理，先清障再放行。'},
 {id:'drill-05',title:'派单处置',meta:'05 · 17 秒',video:'/videos/fuxing-car/drill-05.mp4?v=1',poster:'/images/fuxing-car/drill-05.jpg',desc:'发现人车混行先降速，经广播交现场岗接手地面管控；小车留在安全位置回传画面，处置过程留下记录。'},
 {id:'drill-06',title:'复核恢复',meta:'06 · 17 秒',video:'/videos/fuxing-car/drill-06.mp4?v=1',poster:'/images/fuxing-car/drill-06.jpg',desc:'小车回到点位，先看现场再下结论，确认标识、通道和人员状态；复查合格后再恢复通行。'},
]
const carSelected=ref(0),carPlaying=ref(false)
const carClip=computed(()=>carClips[carSelected.value])
function pickCarClip(i){carSelected.value=i;carPlaying.value=true}
const viewer = ref(null)
function selectExample(index) {
  selectFeed(index)
  step.value=1
  viewer.value?.scrollIntoView({block:'start'})
}
const personalPhoto = ref(null)
const feed = computed(() => personalPhoto.value || feeds[selected.value])
const sourceKind = computed(() => personalPhoto.value?.kind || (selected.value===3?'巡检记录片 · 含演练画面':'演练示例'))
function leavePersonalPhoto() {
  if (personalPhoto.value?.uploaded) URL.revokeObjectURL(personalPhoto.value.photo)
  personalPhoto.value = null
}
function selectFeed(index) {
  leavePersonalPhoto()
  selected.value = index
}
function useWorkPhoto(photo) {
  leavePersonalPhoto()
  personalPhoto.value = {id:photo.id, name:photo.workTitle, photo:photo.url, fit:'contain', kind:'活动岗位照片',
    time:new Date(photo.created_at).toLocaleString('zh-CN'), evidence:photo}
  showRealPhotos.value=false
}
const videoError=ref(false)
const activeVideo=computed(()=>Boolean(feed.value?.video)&&!videoError.value)

const stages=['多源发现','辅助识别','岗位补证','人工核查']
const ROLE_OPTIONS=['保安','保洁','设施保障','医疗保障']
const roleSelections=ref({})
const customRoleInput=ref('')
function selectedRolesFor(f){if(!roleSelections.value[f.id])roleSelections.value[f.id]=[f.role];return roleSelections.value[f.id]}
function toggleRole(f,role){const list=selectedRolesFor(f);const i=list.indexOf(role);if(i>=0)list.splice(i,1);else list.push(role)}
function removeRole(f,role){const list=selectedRolesFor(f);const i=list.indexOf(role);if(i>=0)list.splice(i,1)}
function addCustomRole(f){const name=customRoleInput.value.trim();if(!name)return;const list=selectedRolesFor(f);if(!list.includes(name))list.push(name);customRoleInput.value=''}
function advance(){if(selected.value>=FIRST_EXAMPLE){selected.value=0;step.value=0;return}step.value=Math.min(3,step.value+1);if(step.value===2)selected.value=2}

// —— 真实识别：把当前画面或上传的照片交给内网识别服务（YOLO），结果只是模型观察 ——
const serviceLoading=ref(true), serviceReason=ref(''), frame=ref(null)
let frameVersion=0, pendingFrame=null
const detectReady=ref(false),detecting=ref(false),detection=ref(null),detectError=ref(''),videoEl=ref(null),fileInput=ref(null)
const CLASS_COLORS={'人员':'#57e0c8','雨伞':'#9bb8ff','小汽车':'#ffc46b','货车':'#ffc46b','客车':'#ffc46b','摩托车/电动车':'#ffc46b','自行车':'#ffc46b'}
function boxColor(name){return CLASS_COLORS[name]||'#d6dde2'}
const analyzers=ref([]),ANALYZERS={deepseek:{label:'DeepSeek Flash',hint:'约7秒',wait:'通常 10 秒内'},qwen:{label:'Qwen 本地',hint:'约30秒',wait:'通常需要半分钟左右'}}
const analyzeModel=ref((()=>{try{return localStorage.getItem('fuxing-analyze-model')||'deepseek'}catch{return 'deepseek'}})())
watch(analyzeModel,v=>{try{localStorage.setItem('fuxing-analyze-model',v)}catch{}})
async function loadService() {
  serviceLoading.value=true
  try {
    const status=await http.get('/api/perception/status',{silent:true})
    detectReady.value=Boolean(status.available)
    serviceReason.value=status.reason || ''
    analyzers.value=auth.user?.role==='student'?[]:(status.analyzers||[]).filter(id=>ANALYZERS[id])
    if(analyzers.value.length&&!analyzers.value.includes(analyzeModel.value))analyzeModel.value=analyzers.value[0]
  } catch {
    detectReady.value=false
    analyzers.value=[]
    serviceReason.value='服务状态读取失败'
  } finally {serviceLoading.value=false}
}
onMounted(loadService)
onUnmounted(()=>{leavePersonalPhoto();resetFrame()})
function canvasBlob(source,w,h){
  const scale=Math.min(1,1600/Math.max(w,h)),c=document.createElement('canvas')
  c.width=Math.round(w*scale);c.height=Math.round(h*scale);c.getContext('2d').drawImage(source,0,0,c.width,c.height)
  return new Promise((resolve,reject)=>c.toBlob(b=>b?resolve(b):reject(new Error('画面截取失败')),'image/jpeg',0.9))
}
function loadImage(src){return new Promise((resolve,reject)=>{const i=new Image();i.onload=()=>resolve(i);i.onerror=()=>reject(new Error('画面加载失败'));i.src=src})}
async function currentFrame(){
  if(activeVideo.value){const v=videoEl.value;if(!v||!v.videoWidth)throw new Error('视频尚未加载出画面');return canvasBlob(v,v.videoWidth,v.videoHeight)}
  if(!feed.value.photo&&!feed.value.poster)throw new Error('该示例没有可识别的独立画面')
  const img=await loadImage(feed.value.photo||feed.value.poster);return canvasBlob(img,img.naturalWidth,img.naturalHeight)
}
const analyzing=ref(false),analysis=ref(null),analysisError=ref(''),analysisElapsed=ref(0)
let analysisTimer=null
function resetFrame() {
  frameVersion++
  pendingFrame=null
  if(frame.value)URL.revokeObjectURL(frame.value.url)
  frame.value=null
  detection.value=null
  detecting.value=false
  detectError.value=''
  analysis.value=null
  analysisError.value=''
  analyzing.value=false
  clearInterval(analysisTimer)
}
watch(feed,()=>{videoError.value=false;resetFrame()},{flush:'sync'})
function captureFrame() {
  if(frame.value)return Promise.resolve(frame.value)
  if(pendingFrame)return pendingFrame
  const version=frameVersion, source=feed.value.name
  pendingFrame=currentFrame().then(blob=>{
    if(version!==frameVersion)return null
    videoEl.value?.pause()
    frame.value={blob,url:URL.createObjectURL(blob),source}
    return frame.value
  }).finally(()=>{if(version===frameVersion)pendingFrame=null})
  return pendingFrame
}
async function detectCurrent() {
  if(detecting.value)return
  const version=frameVersion
  detecting.value=true
  detectError.value=''
  try {
    const shot=await captureFrame()
    if(!shot||version!==frameVersion)return
    const data=await http.post('/api/perception/detect',shot.blob,{headers:{'Content-Type':'image/jpeg'},silent:true,timeout:30000})
    if(version===frameVersion)detection.value={...data,source:shot.source}
  } catch(e) {
    if(version===frameVersion)detectError.value=e.response?.data?.message||e.message||'识别失败'
  } finally {if(version===frameVersion)detecting.value=false}
}
async function analyzeCurrent() {
  if(analyzing.value)return
  const version=frameVersion, model=analyzeModel.value
  analyzing.value=true
  analysisError.value=''
  analysis.value=null
  analysisElapsed.value=0
  const started=Date.now()
  analysisTimer=setInterval(()=>{analysisElapsed.value=Math.round((Date.now()-started)/1000)},1000)
  try {
    const shot=await captureFrame()
    if(!shot||version!==frameVersion)return
    if(detectReady.value&&!detection.value&&!detecting.value)detectCurrent()
    const data=await http.post('/api/perception/analyze?model='+model,shot.blob,{headers:{'Content-Type':'image/jpeg'},silent:true,timeout:170000})
    if(version===frameVersion)analysis.value={...data,source:shot.source}
  } catch(e) {
    if(version===frameVersion)analysisError.value=e.response?.data?.message||e.message||'研判失败'
  } finally {if(version===frameVersion){analyzing.value=false;clearInterval(analysisTimer)}}
}
function adoptRoles(){const a=analysis.value;if(!a)return;const list=selectedRolesFor(feed.value);for(const r of a.roles)if(!list.includes(r))list.push(r)}
function detectUpload(event){
  const file=event.target.files?.[0];event.target.value=''
  if(!file)return
  if(!file.type.startsWith('image/')){detectError.value='请选择图片文件';return}
  leavePersonalPhoto()
  personalPhoto.value={id:'uploaded',name:file.name,photo:URL.createObjectURL(file),fit:'contain',kind:'本次上传',uploaded:true,time:''}
  if(detectReady.value)detectCurrent()
}
const detectionSummary=computed(()=>{const d=detection.value;if(!d)return '';const parts=Object.entries(d.counts||{}).sort((a,b)=>b[1]-a[1]).map(([k,v])=>`${k} ${v}`);return parts.length?parts.join('、'):'未识别到已知目标'})
</script>
<template>
<section class="perception">
<header>
 <div><h2>影像与核查</h2></div>
 <div class="top-actions"><a href="/videos/fuxing-car/fuxing-intro.mp4?v=2" target="_blank" rel="noopener noreferrer">系统介绍片 ↗</a><button @click="open=!open" :aria-expanded="open">{{open?'收起':'展开演示'}}</button></div>
</header>
<div v-show="open">
<slot name="priority"/>
<div class="weather-slot"><slot/></div>

<div class="evidence-tools">
 <button v-if="activityId" class="evidence-entry" @click="showRealPhotos=true">查看活动岗位照片<span v-if="!photosBusy&&!photosError">（{{realPhotos.length}}）</span></button>
 <span role="status">{{serviceLoading?'正在读取识别服务…':detectReady?'目标识别已连接':(serviceReason||'目标识别暂不可用')}} · {{analyzers.length?'可选研判模型：'+analyzers.map(a=>ANALYZERS[a].label).join('、'):'看图研判暂不可用'}}</span>
 <button v-if="!serviceLoading&&!detectReady" class="refresh-services" @click="loadService">刷新服务状态</button>
</div>
<div class="sensing-layout">
 <!-- 左：来源 + 画面 + 识别结果 -->
 <div class="stage-col">
  <div class="source-tabs" role="group" aria-label="画面来源">
   <button v-for="(f,i) in feeds.slice(0,FIRST_EXAMPLE)" :key="f.id" :aria-pressed="!personalPhoto&&selected===i" :class="{active:!personalPhoto&&selected===i}" @click="selectFeed(i)">
    <span class="source-icon">{{['◎','▣','▧','◈'][i]}}</span>
    <span class="source-text"><b>{{f.name}}</b><small>{{f.tag}}</small></span>

   </button>
  </div>

  <div class="viewer" ref="viewer">
   <div class="viewer-bar"><b>{{feed.name}}</b><span>{{sourceKind}}<template v-if="feed.time"> · {{feed.time}}</template></span></div>
   <div class="frame" :class="{'has-video':activeVideo}" :style="activeVideo?undefined:(feed.photo||feed.poster)?{backgroundImage:`url(${feed.photo||feed.poster})`,backgroundSize:feed.fit||'cover',backgroundPosition:'center',backgroundRepeat:'no-repeat',backgroundColor:feed.fit?'#081720':undefined}:{backgroundPosition:feed.position,backgroundSize:`${(feed.columns||3)*100}% auto`,backgroundImage:`url(${feed.asset||'/images/perception-demo-triptych.png'})`}">
    <video v-if="activeVideo" ref="videoEl" :key="feed.id" :src="feed.video" :poster="feed.poster" :aria-label="feed.name+'演示视频'" controls autoplay muted loop playsinline preload="metadata" @error="videoError=true"/>
    <div v-if="!personalPhoto&&!activeVideo&&overlay&&step>=1&&!frame" class="recognition-box"><span>{{feed.finding}}</span></div>
    <div v-if="frame" class="detect-layer">
     <img :src="frame.url" alt="本次识别与研判使用的画面"/>
     <svg v-if="detection" :viewBox="`0 0 ${detection.width} ${detection.height}`" preserveAspectRatio="xMidYMid meet" role="img" :aria-label="'识别结果：'+detectionSummary">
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
     </template>
     <button v-if="detectReady||analyzers.length" @click="fileInput.click()">选择本地照片</button>
     <button v-if="frame" @click="resetFrame">返回原画面</button>
     <button v-if="!personalPhoto&&!activeVideo&&!frame" @click="overlay=!overlay">{{overlay?'隐藏标注':'显示标注'}}</button>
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
   <span v-if="detectError" class="detect-alert">{{detectError}}</span>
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
     <span v-if="analysis.roles.length" class="analysis-roles">建议岗位：<b v-for="r in analysis.roles" :key="r" class="analysis-role">{{r}}</b><button v-if="!personalPhoto" @click="adoptRoles">加入演练岗位</button></span>
     <small>模型读图判断，可能看错或遗漏，须由岗位人员现场核查后再处置。</small>
    </div>
   </template>
   <p v-else-if="analyzing" class="analysis-wait">正在用 {{ANALYZERS[analyzeModel].label}} 看这帧画面，{{ANALYZERS[analyzeModel].wait}}（已用 {{analysisElapsed}} 秒）。</p>
   <p v-else-if="analysisError" class="detect-alert">{{analysisError}}</p>
   <p v-else class="analysis-wait">点视频下方的“小智看图研判”，小智会读当前这一帧，列出看得见的事实、可能的风险和须到现场核实的事项。</p>
  </div>

  <div v-if="personalPhoto" class="analysis evidence-detail">
    <small>{{sourceKind}}</small><h3>{{feed.name}}</h3>
    <template v-if="personalPhoto.evidence">
      <p>{{personalPhoto.evidence.workLocation||'未登记地点'}} · {{personalPhoto.evidence.uploader}}</p>
      <router-link :to="{path:'/workbench/'+taskSection,query:{activity:activityId,task:personalPhoto.evidence.workId}}">查看来源任务 →</router-link>
      <PhotoVerificationTask v-if="canDispatch" :key="feed.id" :activity-id="activityId" :photo="personalPhoto.evidence" :analysis="analysis"/>
    </template>
    <p v-else>此图片仅用于本次查看。需要派单时，请选择本活动已登记的岗位照片。</p>
   </div>
   <div v-else class="analysis">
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
   <button class="primary" v-if="step<3" @click="advance">{{selected>=FIRST_EXAMPLE?'返回积水协同演示':['展示预设识别结果','演示岗位补拍','查看人工核查结果'][step]}} →</button>
   <button v-else @click="step=0;selected=0">重新演示</button>
  </div>
 </div>
</div>

<section class="car-section" aria-labelledby="car-title">
 <h3 id="car-title">巡检小车 · 复兴岛实地 <small>2 部介绍片 · 6 段场馆演练</small></h3>
 <div class="car-layout">
  <div class="car-player">
   <video v-if="carPlaying" :key="carClip.id" :src="carClip.video" :poster="carClip.poster" :aria-label="carClip.title+'视频'" controls autoplay playsinline preload="metadata"/>
   <button v-else type="button" class="car-poster" :style="{backgroundImage:`url(${carClip.poster})`}" :aria-label="'播放'+carClip.title" @click="carPlaying=true"><span class="car-play">▶</span></button>
  </div>
  <div class="car-list">
   <template v-for="(c,i) in carClips" :key="c.id">
    <b v-if="i===0" class="car-list-head">介绍</b>
    <b v-if="i===2" class="car-list-head">场馆应急演练 · 6 段</b>
    <button type="button" :class="{active:carSelected===i}" :aria-pressed="carSelected===i" @click="pickCarClip(i)"><span class="car-thumb" :style="{backgroundImage:`url(${c.poster})`}"/><span><b>{{c.title}}</b><small>{{c.meta}}</small></span></button>
   </template>
  </div>
 </div>
 <p class="car-desc"><b>{{carClip.title}}</b>{{carClip.desc}}</p>
</section>

<section v-for="g in galleryGroups" :key="g.key" class="example-gallery" :class="'gallery-'+g.key">
 <h3>{{g.title}} <small>{{g.hint}}</small></h3>
 <div class="example-grid"><button v-for="{f:example,i} in g.items" :key="example.id" :class="{active:!personalPhoto&&selected===i}" @click="selectExample(i)"><span class="example-thumb" :style="example.photo?{backgroundImage:`url(${example.photo})`,backgroundSize:'cover',backgroundPosition:'center'}:{backgroundImage:`url(${example.asset})`,backgroundPosition:example.thumb,backgroundSize:`${(example.columns||3)*100}% auto`}"/><b>{{example.name}}</b><small>{{example.tag}}</small><span class="role-badge">{{example.role}}</span></button></div>
</section>

<footer class="perception-foot">
 <p class="perception-note">来源切换区展示复兴岛巡检资料与演练素材。活动岗位照片由执行人员在任务中上传。</p>
</footer>
</div>
<el-dialog v-model="showRealPhotos" title="活动岗位照片" width="min(760px, 94vw)" destroy-on-close>
  <p v-if="photosBusy" role="status">正在读取当前活动的照片…</p>
  <div v-else-if="photosError" role="alert">{{photosError}} <button @click="$emit('reload-photos')">重试读取</button></div>
  <p v-else-if="!realPhotos.length" class="photos-empty">当前活动暂无岗位上传的现场照片。</p>
  <div v-else class="real-photos-grid">
    <button v-for="p in realPhotos" :key="p.id" class="real-photo-card" @click="useWorkPhoto(p)">
      <img :src="p.url" :alt="p.workTitle"/><span class="real-photo-meta"><b>{{p.workTitle}}</b><span>{{p.workLocation||'未登记地点'}}</span><span>{{p.uploader}} · {{new Date(p.created_at).toLocaleString('zh-CN')}}</span></span>
    </button>
  </div>
</el-dialog>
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
.example-gallery{padding:0 20px 20px}.example-gallery h3{font-size:16px;margin-bottom:12px;color:#24343d}.example-gallery h3 small{font-size:11px;font-weight:400;color:#8b97a1;margin-left:10px}.example-grid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px}@media(max-width:1100px){.example-grid{grid-template-columns:repeat(4,minmax(0,1fr))}}.example-grid button{min-width:0;text-align:left;padding:6px;background:#f6f9f8;border:1px solid #e3eae8;border-radius:6px}.example-grid button.active{border-color:#3b9279}.example-thumb{display:block;aspect-ratio:4/3;background-size:300% auto;background-repeat:no-repeat;border-radius:4px;margin-bottom:9px}.example-grid b,.example-grid small{display:block;font-size:11px;line-height:1.7}.example-grid b{color:#24343d}.example-grid small{color:#8b97a1}@media(max-width:650px){.example-gallery{padding:0 12px 16px}.example-grid{grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}.example-grid button{padding:4px}.example-thumb{margin-bottom:5px}.example-grid b{font-size:10px;line-height:1.4}.example-grid small{display:none}.example-grid .role-badge{font-size:9px;padding:1px 4px;top:4px;right:4px}.example-gallery h3 small{display:block;margin:4px 0 0}}.warning-process{margin:0;padding:12px 16px;border:1px solid #e3eae8;border-radius:10px;background:#f8faf9}.warning-process summary{font-size:13px;cursor:pointer;color:#24343d}.warning-steps{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:16px}.warning-steps article{padding:16px;background:#fff;border:1px solid #e3eae8;border-radius:8px}.warning-steps b{font-size:13px;color:#248e7e}.warning-example{margin-top:16px;padding:16px;border-left:3px solid #df763b;background:#fff8f1}.warning-example b{font-size:14px;color:#a85a28}@media(max-width:650px){.warning-steps{grid-template-columns:1fr}.perception-foot{padding:0 12px 16px}.warning-process{padding:16px}.viewer-bar,.viewer-bottom{flex-wrap:wrap;gap:8px}}.weather-slot{padding:0 20px}.perception{margin:22px 0;border:1px solid #e3eae8;background:#fff;border-radius:14px;overflow:hidden;color:#24343d}.perception header{display:flex;align-items:center;justify-content:space-between;padding:22px 26px;gap:16px;border-bottom:1px solid #eef1f3}.perception h2{margin:7px 0;font-size:22px;color:#1f3a33}.perception header small{font-size:10px;letter-spacing:2.5px;color:#248e7e}.perception p{font-size:12px;line-height:1.8;color:#748590;margin:8px 0}.top-actions{display:flex;align-items:center;gap:12px}.demo-tag{font-size:11px;color:#b17a40;background:#fff9f1;padding:7px 10px;border:1px solid #efd6be;border-radius:5px}.perception button{cursor:pointer;color:#4e616d;border:1px solid #dce2e7;background:#fff;border-radius:6px;padding:8px 12px;font:inherit;font-size:12px}.perception button:hover{background:#f1f4f6}.disclaimer{padding:10px 26px;font-size:11px;background:#f6f9f8;color:#8b97a1;line-height:1.7;border-bottom:1px solid #eef1f3}.sensing-layout{display:grid;grid-template-columns:minmax(0,1fr) 340px;align-items:start;gap:18px;padding:20px}.stage-col{min-width:0}.side-col{min-width:0;display:flex;flex-direction:column;gap:14px}.source-tabs{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-bottom:12px}.source-tabs>button{display:flex;align-items:center;gap:10px;text-align:left;min-width:0;background:#f6f9f8;border:1px solid #e3eae8;padding:10px 12px;border-radius:8px}.source-tabs>button.active{border-color:#3b9279;background:#edf7f2;box-shadow:inset 0 -2px 0 #3b9279}.source-text{flex:1;min-width:0}.source-text b{display:block;font-size:13px;color:#24343d}.source-text small{display:block;font-size:10px;color:#8b97a1;margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.source-tabs .role-badge{margin-top:0;flex:none}.source-icon{font-size:22px;color:#3b9279;flex:none}.viewer{min-width:0;border:1px solid #e3eae8;border-radius:8px;overflow:hidden}.viewer-bar,.viewer-bottom{display:flex;justify-content:space-between;align-items:center;font-size:11px;padding:10px 12px;background:#f6f9f8}.viewer-bottom{flex-wrap:wrap;gap:8px}.tool-group{display:flex;flex-wrap:wrap;align-items:center;gap:8px}.tool-group button{white-space:nowrap}.viewer-note{margin:0!important;padding:0 12px 10px;background:#f6f9f8;color:#b13e36!important}.viewer-bar b{color:#24343d}.viewer-bar span,.viewer-bottom span{color:#8b97a1}.frame{height:auto;aspect-ratio:5 / 3;width:100%;max-width:100%;margin:0;background-image:url('/images/perception-demo-triptych.png');background-size:300% auto;background-repeat:no-repeat;position:relative;background-color:#e7ebec}.watermark{position:absolute;top:15px;left:15px;font-size:10px;color:#fff;background:#00000080;padding:6px;letter-spacing:1px;border-radius:3px}.frame-caption{position:absolute;bottom:14px;left:14px;background:#000000a0;padding:5px 8px;color:#fff;font-size:10px;border-radius:3px}.recognition-box{position:absolute;left:37%;top:42%;width:32%;height:30%;border:2px solid #df763b;box-shadow:0 0 0 1px #ffffffaa}.recognition-box span{position:absolute;bottom:100%;left:-2px;white-space:nowrap;background:#df763b;color:#fff;font-size:10px;padding:5px;border-radius:3px}.analysis{padding:16px;background:#f6f9f8;border-radius:8px;border:1px solid #e3eae8}.analysis>small{color:#248e7e;font-size:11px}.analysis h3{font-size:18px;line-height:1.6;color:#1f3a33}.analysis b{font-size:12px}.unknown,.outcome{padding:12px;margin:14px 0;background:#fff8ec;border-left:2px solid #d8a13b}.unknown b,.outcome b{color:#a07427}.analysis .primary{background:#248e7e;border:0;color:#fff;width:100%;margin-top:12px}.analysis .primary:hover{background:#1d7568}.analysis>button:not(.primary){width:100%;margin-top:12px}.stages{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px;list-style:none;margin:10px 0 12px;padding:0;font-size:11px;color:#8b97a1}.stages li{display:flex;flex-direction:column;align-items:center;gap:4px;text-align:center;padding-top:6px;border-top:2px solid #e3eae8}.stages b{border:1px solid;border-radius:50%;width:20px;height:20px;display:grid;place-items:center;font-size:11px}.stages .done{color:#248e7e;border-top-color:#3b9279}@media(max-width:1200px){.sensing-layout{grid-template-columns:minmax(0,1fr)}.side-col{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));align-items:start}}@media(max-width:860px){.side-col{display:flex}}@media(max-width:650px){.perception header{align-items:flex-start;flex-direction:column}.sensing-layout{padding:12px;gap:12px}.source-tabs{gap:6px}.source-tabs>button{flex-direction:column;align-items:flex-start;gap:4px;padding:8px}.source-icon,.source-text small{display:none}.frame{height:auto;aspect-ratio:5 / 3;width:100%;max-width:100%}.recognition-box span{white-space:normal;width:140px}}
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
.car-section{margin:0 20px 20px;padding:16px;border:1px solid #e3eae8;border-radius:10px;background:#f8faf9}.car-section h3{font-size:16px;margin:0 0 12px;color:#24343d}.car-section h3 small{font-size:11px;font-weight:400;color:#8b97a1;margin-left:10px}
.car-layout{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:14px;align-items:start}.car-player{position:relative;aspect-ratio:16/9;background:#081720;border-radius:8px;overflow:hidden}.car-player video{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#081720}
.perception .car-poster{position:absolute;inset:0;width:100%;height:100%;padding:0;border:0;border-radius:0;background-size:cover;background-position:center;display:grid;place-items:center}.car-play{width:64px;height:64px;border-radius:50%;background:#081720b0;color:#fff;font-size:24px;display:grid;place-items:center;padding-left:4px;box-shadow:0 0 0 2px #ffffffcc}.perception .car-poster:hover .car-play{background:#23756e}
.car-list{display:flex;flex-direction:column;gap:6px;max-height:440px;overflow:auto}.car-list-head{font-size:11px;color:#248e7e;margin:4px 0 0}.perception .car-list button{display:flex;align-items:center;gap:10px;text-align:left;padding:5px;background:#fff;border:1px solid #e3eae8;border-radius:6px}.perception .car-list button.active{border-color:#3b9279;background:#edf7f2}.car-thumb{flex:none;width:84px;aspect-ratio:16/9;border-radius:4px;background-size:cover;background-position:center}.car-list button b{display:block;font-size:12px;color:#24343d}.car-list button small{display:block;font-size:11px;color:#8b97a1}
.car-desc{margin:10px 0 0!important;font-size:13px!important;color:#45606b!important}.car-desc b{color:#1c5458;margin-right:8px}
.gallery-car .example-grid button{background:#f1f7f5}
@media(max-width:860px){.car-layout{grid-template-columns:1fr}.car-list{max-height:none;display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.car-list-head{grid-column:1/-1}}
@media(max-width:650px){.car-section{margin:0 12px 16px;padding:12px}.car-section h3 small{display:block;margin:4px 0 0}.car-thumb{width:56px}.source-tabs{grid-template-columns:repeat(2,minmax(0,1fr))}}
.evidence-tools{margin:14px 20px;display:flex;align-items:center;flex-wrap:wrap;gap:8px 14px}.evidence-tools>span{font-size:12px;color:#49615f}.perception .evidence-entry{padding:9px 14px;background:#185c51;color:white;font-weight:600}.perception .refresh-services{font-size:12px}.viewer-bar{gap:10px;flex-wrap:wrap}.evidence-detail a{color:#1b6459}.evidence-detail{overflow-wrap:anywhere}.real-photo-card{font:inherit;text-align:left;cursor:pointer;padding:0;background:white}.real-photo-meta{display:grid;text-align:left}.real-photos-grid{max-height:60vh;overflow:auto}
@media(max-width:650px){.evidence-tools{margin:12px}.evidence-tools>span{flex:1 1 55%}}
.viewer{scroll-margin-top:80px}.perception .refresh-services{padding:4px 7px;background:transparent;border-color:transparent;text-decoration:underline;color:#25655b}
@media(max-width:650px){
  .perception>header{display:flex;flex-direction:row;align-items:center;justify-content:space-between;padding:12px}
  .perception>header h2{font-size:16px;margin:0}.perception .top-actions{margin:0;gap:5px}
  .perception .top-actions :is(a,button){padding:6px}
  .perception .evidence-tools{gap:4px 8px;margin:8px 12px}.evidence-tools>span{flex:1 1 auto}
  .perception .source-tabs{grid-template-columns:repeat(4,minmax(0,1fr));gap:4px}
  .perception .source-tabs button{min-height:40px;justify-content:center;align-items:center;padding:6px 1px}
  .perception .source-text b{font-size:12px}.perception .source-tabs small{display:none}
}
</style>
