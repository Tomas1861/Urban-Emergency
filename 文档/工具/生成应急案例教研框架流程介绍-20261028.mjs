import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// 所有图均为原生 SVG；HTML 单文件离线可读，不请求 CDN 或图形服务。
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const target = path.join(root, '应急教学实践系统/docs/应急案例教研系统介绍-框架与流程版-20261028.html');
const qaIndex = process.argv.indexOf('--qa-dir');
const qaDir = qaIndex >= 0 ? path.resolve(process.argv[qaIndex + 1]) : null;
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const palette = {
  ink: '#17334a', muted: '#536b7a', line: '#8199a8', border: '#b8cad4',
  blue: '#185d88', blueBg: '#edf5fa', teal: '#146e65', tealBg: '#edf7f4',
  amber: '#986127', amberBg: '#fff5e7', white: '#ffffff', bg: '#f6f9fb',
};
const diagrams = [];
function diagram(id, title, desc, width, height, draw) {
  const elements = [], labels = [];
  const p = palette;
  function rect(x,y,w,h,{fill=p.white,stroke=p.border,r=8,dash}={}) {
    elements.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke="${stroke}" stroke-width="1.5"${dash?' stroke-dasharray="7 5"':''}/>`);
  }
  function text(x,y,value,{size=19,color=p.ink,weight=400,anchor='start',maxWidth=width-40,box}={}) {
    elements.push(`<text x="${x}" y="${y}" font-size="${size}" font-weight="${weight}" fill="${color}" text-anchor="${anchor}">${esc(value)}</text>`);
    labels.push({x,y,value,size,color,weight,anchor,maxWidth,box});
  }
  function lines(x,y,values,opts={}) { values.forEach((v,i)=>text(x,y+i*(opts.gap||27),v,opts)); }
  function box(x,y,w,h,title,body=[],{tone='blue',size=22,bodySize=18,center=false,...options}={}) {
    const color = p[tone] || p.blue;
    rect(x,y,w,h,{fill:p[`${tone}Bg`]||p.blueBg,stroke:color,...options});
    const tx = center ? x+w/2 : x+18, anchor=center?'middle':'start';
    text(tx,y+32,title,{size,color,weight:650,anchor,maxWidth:w-34,box:[x,y,w,h]});
    lines(tx,y+62,body,{size:bodySize,color:p.muted,anchor,maxWidth:w-34,box:[x,y,w,h]});
  }
  function arrow(d,{color=p.blue,dash=false,both=false}={}) {
    elements.push(`<path d="${d}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"${dash?' stroke-dasharray="7 6"':''} marker-end="url(#${id}-arrow-${color===p.amber?'amber':'blue'})"${both?` marker-start="url(#${id}-start)"`:''}/>`);
  }
  function tag(x,y,value,{color=p.muted,size=16,maxWidth=300}={}) {
    text(x,y,value,{color,size,anchor:'middle',maxWidth});
  }
  function diamond(cx,cy,w,h,title,body) {
    elements.push(`<path d="M${cx},${cy-h/2} L${cx+w/2},${cy} L${cx},${cy+h/2} L${cx-w/2},${cy} Z" fill="${p.tealBg}" stroke="${p.teal}" stroke-width="1.8"/>`);
    text(cx,cy-6,title,{size:22,color:p.teal,weight:650,anchor:'middle',maxWidth:w*.73});
    text(cx,cy+22,body,{size:17,color:p.muted,anchor:'middle',maxWidth:w*.7});
  }
  draw({rect,text,lines,box,arrow,tag,diamond,p});
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="${id}-title ${id}-desc">
<title id="${id}-title">${esc(title)}</title><desc id="${id}-desc">${esc(desc)}</desc>
<defs>
<marker id="${id}-arrow-blue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M1 1 L9 5 L1 9 Z" fill="${p.blue}"/></marker>
<marker id="${id}-arrow-amber" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1 L9 5 L1 9 Z" fill="${p.amber}"/></marker>
<marker id="${id}-start" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M9 1 L1 5 L9 9 Z" fill="${p.blue}"/></marker>
</defs>
<style>text{font-family:'PingFang SC','Noto Sans CJK SC','Microsoft YaHei',sans-serif}text,path,rect{vector-effect:non-scaling-stroke}</style>
<rect width="${width}" height="${height}" fill="white"/>
${elements.join('\n')}</svg>`;
  const result={id,title,desc,width,height,svg,labels}; diagrams.push(result); return result;
}

const architecture = diagram('architecture','系统功能与数据框架',
  '四类用户经身份与权限控制访问同一独立应用。案例备课产生已审核教学包，课程实践接收教学包并形成学习记录。两模块共用独立 SQLite 持久化，模型接口为可选辅助。',1320,950,
({rect,text,lines,box,arrow,tag,p})=>{
  const roles=[['授课教师','备课 · 建课 · 评价'],['独立审核人','事实层 · 教学层审核'],['学生','作答 · 协作 · 反思'],['系统管理员','账号维护 · 数据备份']];
  roles.forEach(([a,b],i)=>box(24+i*324,20,300,88,a,[b],{center:true,tone:i===2?'teal':'blue'}));
  [174,498,822,1146].forEach(x=>arrow(`M${x} 108 V150`));
  rect(24,150,1272,62,{fill:p.bg});
  text(660,188,'统一登录与权限控制：教师所有权 / 被分派审核 / 课堂成员 / 阶段与小组可见范围',{anchor:'middle',size:21,maxWidth:1230});
  arrow('M530 212 V254');
  rect(24,254,1036,426,{fill:p.bg,stroke:p.blue});
  text(48,286,'独立应用：应急案例教研',{size:22,weight:650,color:p.blue,maxWidth:950});
  box(48,310,438,278,'案例备课',[],{tone:'blue'});
  lines(68,384,['① 来源登记与解析确认','② 事实、时间线、未知与冲突','③ 备课分析与教学任务设计','④ 事实层 + 教学层独立审核'],{size:20,gap:36,maxWidth:400,box:[48,310,438,278]});
  text(68,563,'输出：教师分析 + 学生任务包 + 指导量规',{size:18,color:p.blue,maxWidth:400,box:[48,310,438,278]});
  box(590,310,438,278,'课程实践',[],{tone:'teal'});
  lines(610,384,['① 选学生、分组、预览与发布','② 教师逐阶段开放材料','③ 初稿、提示、修订与协作','④ 按量规反馈、反思与结课'],{size:20,gap:36,maxWidth:400,box:[590,310,438,278]});
  text(610,563,'输出：教学档案 + 个人学习档案',{size:18,color:p.teal,maxWidth:400,box:[590,310,438,278]});
  arrow('M486 448 H590'); tag(538,423,'已审核',{maxWidth:94});tag(538,479,'教学包',{maxWidth:94});
  rect(48,614,980,46,{fill:p.white});
  text(538,644,'贯穿两模块：版本检查 / 课堂快照 / 显式更正 / 审计记录',{size:20,anchor:'middle',maxWidth:940});
  box(1092,330,204,220,'可选模型接口',['教师分析候选','学生学习提示','仅使用授权材料','当前未配置模型'],{tone:'amber',size:22,bodySize:18});
  arrow('M266 310 V234 H1194 V330',{dash:true,both:true});
  tag(906,227,'可选分析请求 / 返回候选',{size:16,maxWidth:280});
  arrow('M1028 505 H1092',{dash:true,both:true});
  text(1194,586,'虚线：可选模型通信',{size:16,color:p.muted,anchor:'middle',maxWidth:204});
  arrow('M542 680 V740',{both:true});tag(679,719,'读取 / 保存',{maxWidth:190});
  rect(24,740,1036,152,{fill:p.blueBg,stroke:p.blue});
  text(48,777,'独立持久化：SQLite · teaching.sqlite3',{size:22,weight:650,color:p.blue,maxWidth:970});
  text(48,818,'案例与来源版本',{size:20,weight:600,maxWidth:290});
  text(48,852,'分析、教学包、审核历史',{size:18,color:p.muted,maxWidth:290});
  text(390,818,'课堂与学习记录',{size:20,weight:600,maxWidth:290});
  text(390,852,'材料快照、作答、反馈、反思',{size:18,color:p.muted,maxWidth:300});
  text(748,818,'账号与运行记录',{size:20,weight:600,maxWidth:285});
  text(748,852,'身份、审计、请求记录',{size:18,color:p.muted,maxWidth:285});
  text(24,928,'部署结构：浏览器原生前端 → FastAPI → 独立 SQLite；与复兴小智分别维护账号、数据库和模型配置。',{size:19,color:p.muted,maxWidth:1270});
});

const preparation = diagram('preparation','案例备课与审核流程',
  '教师确认来源解析，整理并确认分析；可只保存分析，或继续编制教学包。独立审核人分别审查事实与教学，两层通过方可建课或导出，退回后修改重审。',1320,930,
({rect,text,box,arrow,tag,diamond,p})=>{
  rect(24,20,1272,105,{fill:p.bg});
  text(48,55,'输入材料',{size:22,weight:650,color:p.blue,maxWidth:250});
  text(48,92,'教师粘贴正文 / TXT / 文字层 PDF / DOCX；登记来源、事件日期、材料发布日期与核实状态。',{size:20,maxWidth:1210});
  arrow('M210 125 V174');
  box(44,174,340,140,'1 解析预览与教师确认',['核对原文、页段和表格位置','保留解析警告、缺失与未知']);
  box(470,174,360,140,'2 整理并确认备课分析',['规则或模型仅产生候选','教师核对事实、引用与教学设定']);
  arrow('M384 244 H470');
  box(940,174,336,140,'仅保存教师备课资料',['不必转换为课堂任务','可继续补充与修订'],{tone:'teal'});
  arrow('M830 244 H940');tag(885,222,'可到此结束',{size:16,maxWidth:100});
  arrow('M650 314 V378');tag(760,355,'需要开展课堂时',{maxWidth:210});
  box(470,378,360,162,'3 编制教学任务包',['设定目标、阶段、题目和产物','核对量规、AI规则、教师参考','当前转换草稿仍需教师改写']);
  arrow('M650 540 V558');
  box(44,600,340,136,'事实层审核',['来源与表述是否有依据','未知、冲突与教学设定是否标明'],{tone:'teal'});
  box(944,600,332,136,'教学层审核',['目标、材料、产物、量规是否对应','阶段材料是否过早披露答案'],{tone:'teal',bodySize:17});
  arrow('M650 558 H214 V600'); arrow('M650 558 H1110 V600');
  tag(650,582,'指定独立审核人 · 同一轮次分别审核',{size:17,maxWidth:500});
  diamond(650,668,340,150,'两层均通过？','同一审核轮次');
  arrow('M384 668 H480');arrow('M944 668 H820');
  arrow('M650 743 V802');tag(690,779,'是',{maxWidth:45});
  box(470,802,360,104,'已审核教学包',['建立课堂 / 导出 JSON 案例包'],{tone:'teal',center:true});
  arrow('M530 690 V770 H20 V350 H430 V285 H470',{color:p.amber});
  tag(212,411,'任一层退回：修改并重新确认',{color:p.amber,size:17,maxWidth:335});
  tag(212,438,'再次送审，两层意见重新记录',{color:p.amber,size:17,maxWidth:335});
  tag(216,758,'否：退回编制者',{color:p.amber,size:16,maxWidth:280});
  text(930,834,'修改已审核案例 → 另建版本',{size:19,color:p.blue,maxWidth:350});
  text(930,867,'跨教师导入 → 重新进行本地审核',{size:18,color:p.muted,maxWidth:350});
});

const classroom = diagram('classroom','师生课堂泳道流程',
  '教师建课预览并发布，系统冻结教学包并按阶段呈现材料。学生先交不可覆盖的初稿，再按题讨论或获取可选提示，修订时说明理由。新阶段可重复该循环，教师按成果版本反馈，学生反思，检查条件后结课并显式发布成绩。',1320,1300,
({rect,text,lines,box,arrow,tag,diamond,p})=>{
  const starts=[24,464,904], heads=['教师：组织与评价','系统：控制与留痕','学生：判断与修订'];
  starts.forEach((x,i)=>{rect(x,20,416,1250,{fill:i===1?p.bg:p.white});rect(x,20,416,62,{fill:i===2?p.tealBg:p.blueBg});text(x+208,59,heads[i],{size:24,weight:650,anchor:'middle',maxWidth:390,color:i===2?p.teal:p.blue});});
  box(46,114,372,116,'选择案例并准备课堂',['配置学生、小组、任务与量规','逐阶段预览后发布']);
  box(486,114,372,116,'冻结课堂选用版本',['按身份、成员与阶段控制资料','保存发布与后续控制记录']);
  box(926,114,348,116,'阅读已开放材料',['只看本课堂当前有权查看内容','教师资料与未来阶段不开放'],{tone:'teal',bodySize:17});
  arrow('M418 172 H486');arrow('M858 172 H926');
  arrow('M1100 230 V288');
  box(926,288,348,112,'逐题提交独立初稿',['注明事实依据和待核实问题','先形成个人判断'],{tone:'teal'});
  box(486,288,372,112,'锁定初稿与材料快照',['保留当时阶段、已开放材料','后续修订不能覆盖初稿']);
  arrow('M926 344 H858');
  arrow('M1100 400 V460');
  box(926,460,348,148,'讨论、提示与修订',['小组协作按任务要求开展','AI提示：初稿后、按题允许','提交修订成果并说明理由'],{tone:'teal'});
  box(486,460,372,148,'保存过程证据',['提示记录、历次修订及理由','小组共同成果与个人贡献','每次提交关联实际可见材料']);
  arrow('M926 534 H858');
  box(46,470,372,128,'控制节奏与新信息',['开放下一阶段 / 暂停与恢复','材料或题目更正显式记录']);
  arrow('M418 534 H486');
  arrow('M1274 534 H1290 V258 H1100 V288');
  tag(1104,251,'下一道任务：重复初稿与修订',{size:16,maxWidth:370});
  arrow('M672 608 V670 H418');
  box(46,634,372,112,'按量规评价具体成果版本',['查看依据、修订与个人贡献','逐题给分并提供反馈']);
  box(486,670,372,112,'反馈绑定最终修订版本',['成果再更新，评价须重新核对','成绩由教师显式发布']);
  arrow('M418 718 H486');
  box(926,670,348,112,'提交个人反思',['说明一次判断变化与依据','提出下一次改进办法'],{tone:'teal'});
  arrow('M1100 608 V670');
  diamond(672,930,356,174,'满足结课条件？','系统列出缺项');
  arrow('M672 782 V843');arrow('M1100 782 V930 H850');
  box(46,866,372,128,'进入复盘并检查完成情况',['必要时重新开放课堂补交','缺项补齐后再次检查']);
  arrow('M418 930 H494');
  arrow('M672 1017 V1090');tag(714,1057,'是',{maxWidth:50});
  box(486,1090,372,120,'结课归档 / 显式发布成绩',['保留课堂和个人学习档案','学生查看自己的已发布评价'],{tone:'teal'});
  arrow('M583 974 H452 V1036 H232 V994',{color:p.amber});
  tag(232,1071,'否：教师组织补齐缺项',{color:p.amber,maxWidth:330});
  lines(930,1100,['结课检查包括：','全部阶段已开放；必做题修订、','对应版本反馈与个人反思齐备；','小组贡献 / 六岗交接按模式完成。'],{size:17,gap:27,color:p.muted,maxWidth:346});
  text(24,1290,'说明：成绩可在复盘或结课状态显式发布；补交须由教师重新开放课堂。新任务先交初稿，已有任务仅增加修订。',{size:18,color:p.muted,maxWidth:1275});
});

const evidence = diagram('evidence','学习证据与版本关系图',
  '来源版本支持分析与教学包，已审核教学包复制为课堂快照。课堂学生作答记录关联当时材料，初稿后保留提示及修订。教师反馈绑定最终修订版本，小组成果与个人贡献分开。来源更新另建案例版本，不自动覆盖旧课堂。',1320,940,
({rect,text,lines,box,arrow,tag,p})=>{
  box(24,24,280,116,'来源版本 S1',['原文 / 定位 / 核对状态','事件日期 ≠ 材料发布日期']);
  box(368,24,280,116,'备课分析 A1',['事实 / 未知 / 决策问题','引用来源与版本']);
  box(712,24,280,116,'已审核教学包 P1',['阶段材料 / 任务 / 量规','教师指导 / 双层审核']);
  arrow('M304 82 H368');arrow('M648 82 H712');
  arrow('M852 140 V224 H672 V268');tag(974,211,'建课时复制选用版本',{maxWidth:290});
  rect(24,268,1272,560,{fill:p.bg,stroke:p.blue});
  text(48,306,'课堂证据边界：同一课堂 / 同一学生 / 同一道任务',{size:23,weight:650,color:p.blue,maxWidth:1210});
  box(48,340,326,132,'课堂快照 C1',['发布后保留选用内容','后续更正记录原因与时间','学生仅见已开放材料']);
  box(476,340,326,132,'个人初稿 D0',['不可覆盖','提交阶段与材料快照','保存个人最初判断'],{tone:'teal'});
  box(904,340,368,132,'修订成果 D1 … Dn',['保留历次修订及理由','关联实际可见的新材料','以最终修订供教师评价'],{tone:'teal'});
  arrow('M374 406 H476');tag(425,388,'提供材料',{size:16,maxWidth:98});
  arrow('M802 406 H904');tag(853,388,'继续修订',{size:16,maxWidth:98});
  box(476,530,326,112,'可选学习提示',['先有初稿、任务允许才可用','提示与采纳 / 否决理由可检查']);
  arrow('M638 472 V530');arrow('M802 586 H862 V438 H904');
  box(48,678,326,116,'小组共同成果',['与每位学生的个人作答分开','另存个人贡献与确认记录']);
  box(476,678,326,116,'个人反思',['说明判断变化及改进办法','关联本次课堂学习过程'],{tone:'teal'});
  box(904,678,368,116,'教师逐题反馈',['绑定最终修订的具体版本','成绩显式发布后本人可见'],{tone:'teal'});
  arrow('M1088 472 V678');
  tag(1170,569,'按版本评价',{size:17,maxWidth:180});
  arrow('M1088 794 V858 H638 V794',{dash:true});tag(882,851,'反馈支持反思与后续学习',{size:16,maxWidth:340});
  box(24,868,432,64,'后续更新：S2 → A2 → P2',[],{tone:'amber',size:21});
  lines(492,890,['新版本经审核用于后续课堂；C1及其学习记录保留。','当前教研资料与学习证据保存在同一独立数据库中，按身份与课堂授权访问。'],{size:18,gap:28,color:p.muted,maxWidth:800});
  arrow('M164 140 V236 H12 V900 H24',{dash:true,color:p.amber});
  tag(174,226,'来源更正 / 新版本',{size:17,color:p.amber,maxWidth:290});
});

const figure = (d,num,caption) => `<figure id="fig-${d.id}" class="diagram">
<div class="figure-head"><span>图 ${num} · ${d.title}</span><button type="button" class="text-button svg-download" data-svg="${d.id}" aria-label="下载${d.title}SVG">下载 SVG <span aria-hidden="true">↗</span></button></div>
<div class="diagram-scroll" tabindex="0" role="region" aria-label="${d.title}，窄屏可横向滚动">${d.svg}</div>
<figcaption>${caption}</figcaption></figure>`;

const cases=[
  ['C01','2024.01.24','新余佳乐苑临街店铺火灾','场所风险 · 施工与经营协同','风险与依据表、疏散核查清单','调查报告入口已核对','https://www.mem.gov.cn/xw/bndt/202409/t20240921_501982.shtml'],
  ['C02','2024.05.01','梅大高速茶阳路段塌方','持续降雨 · 监测与交通管控','风险时间线、信息交接表','调查报告入口已核对','https://www.yantian.gov.cn/cn/zwgk/zdlyxxgk/aqsc/dcbg/content/post_12137019.html'],
  ['C03','2024.09.16','台风“贝碧嘉”登陆上海及应对','城市防台 · 转移安置与恢复','防台任务表、恢复条件清单','现有资料为官方应对记录','https://www.gzw.sh.gov.cn/shgzw_zxzx_gqdt/20240918/b7c2b5864a8e4fe2a954ab94206816bc.html'],
  ['C04','2025.01.07','西藏定日6.8级地震','灾害救助 · 物资与安置保障','需求依据表、资源优先级说明','现有资料为官方救助通报','https://www.mem.gov.cn/xw/yjglbgzdt/202501/t20250107_516014.shtml'],
  ['C05','2025.07.28','密云养老照料中心暴雨洪水灾害','预警行动 · 特殊群体转移','转移方案比较、机构交接表','调查评估报告入口已核对','https://www.mem.gov.cn/xw/bndt/202606/t20260618_608213.shtml'],
  ['C06','2026.01.18','包钢稀土钢板材公司容器爆炸','企业应急 · 险情报告与风险升级','险情上报单、职责交接表','备选：尚缺政府调查报告原文','https://static.cninfo.com.cn/finalpage/2026-08-03/1225452816.PDF'],
];
const toc=[['position','系统定位'],['needs','最初设计需求'],['framework','功能与数据框架'],['preparation','案例如何变成课堂'],['practice','课堂如何运行'],['evidence','如何评价与留证'],['case-plan','首批案例建设'],['scope','现状与后续工作'],['sources','编制依据']];

const html=`<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="description" content="应急案例教研系统介绍：原始教学需求、功能架构、备课审核、课堂泳道、学习证据与近三年案例建设。"><title>应急案例教研｜系统介绍与框架流程</title>
<style>
:root{--ink:#17334a;--muted:#607482;--blue:#185d88;--teal:#146e65;--amber:#986127;--line:#d7e1e7;--paper:#fff;--ground:#f3f6f8;--nav:244px}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:32px}body{margin:0;background:var(--ground);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;font-size:16px;line-height:1.85}a{color:var(--blue);text-underline-offset:4px}a:hover{color:var(--teal)}button{font:inherit;cursor:pointer}button:focus-visible,a:focus-visible,.diagram-scroll:focus-visible{outline:3px solid #b8803d;outline-offset:4px}.skip{position:fixed;top:-100px;left:20px;padding:8px 16px;background:white;z-index:20}.skip:focus{top:10px}
.sidebar{width:var(--nav);position:fixed;inset:0 auto 0 0;background:#eaf0f4;border-right:1px solid var(--line);padding:34px 24px;overflow:auto}.brand{font-size:20px;font-weight:750;letter-spacing:.08em;color:var(--blue)}.brand-sub{font-size:12px;line-height:1.7;color:var(--muted);margin-top:8px}.nav-label{font-size:11px;letter-spacing:.15em;color:var(--muted);margin:40px 0 14px}.sidebar nav a{display:flex;gap:13px;font-size:14px;padding:8px 0;text-decoration:none;color:#4e6676;border-bottom:1px solid transparent}.sidebar nav a span{font-size:11px;color:#7d939f;min-width:18px;padding-top:3px}.sidebar nav a[aria-current="location"]{color:var(--blue);border-bottom-color:#b7cddc;font-weight:650}.nav-foot{margin-top:38px;font-size:12px;line-height:1.85;color:var(--muted)}.nav-foot strong{font-weight:600;color:var(--ink)}.print-button{margin-top:17px;width:100%;background:transparent;border:1px solid #b1c4d0;border-radius:4px;padding:7px 12px;color:var(--blue);font-size:13px}
main{margin-left:var(--nav);max-width:1540px;padding:46px 58px 32px}.document{background:var(--paper);border:1px solid var(--line);padding:48px 52px 24px;box-shadow:0 12px 34px #17334a05}header{padding-bottom:34px;border-bottom:2px solid var(--ink)}.eyebrow{font-size:12px;font-weight:650;letter-spacing:.16em;color:var(--blue)}h1{font-size:44px;letter-spacing:.02em;line-height:1.4;margin:16px 0 10px}header .subtitle{font-size:23px;line-height:1.6;margin:0 0 22px;font-weight:450}.lead{max-width:900px;font-size:18px;line-height:1.9;color:#415f72;margin:18px 0 24px}.meta{display:flex;gap:18px;flex-wrap:wrap;font-size:12px;color:var(--muted)}.header-rule{display:inline-block;background:#eaf3f7;color:var(--blue);padding:3px 9px;font-size:12px;font-weight:600;border:1px solid #d2e3ed}.facts{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin:28px 0 6px;padding:15px 0}.fact{padding:0 20px;border-right:1px solid var(--line)}.fact:first-child{padding-left:0}.fact:last-child{border:0}.fact strong{font-size:25px;line-height:1.4;color:var(--blue);font-weight:650}.fact p{margin:3px 0;font-size:12px;color:var(--muted)}
section{padding:40px 0 34px;border-bottom:1px solid var(--line);scroll-margin-top:28px}section:last-child{border:0}h2{font-size:26px;line-height:1.5;margin:0 0 18px;display:flex;align-items:baseline;gap:14px}h2 .num{font-size:14px;font-weight:500;letter-spacing:.08em;color:#8499a7}h3{font-size:18px;margin:24px 0 10px;line-height:1.6}p{margin:12px 0}strong{font-weight:650}.section-intro{color:#456174;max-width:920px}.callout{border-left:3px solid var(--blue);padding:13px 20px;background:#f2f7fa;margin:23px 0;line-height:1.85}.callout p{margin:0}.callout small{display:block;color:var(--muted);margin-top:7px;font-size:13px}.callout.amber{border-color:#bd8d55;background:#fff8ee}.dual{display:grid;grid-template-columns:1fr 1fr;gap:28px;margin-top:22px}.dual>div{border-top:2px solid #9eb9c9;padding-top:10px}.dual h3{margin:0 0 8px}.dual p{font-size:14px;color:#4e6777}.table-wrap{overflow-x:auto;margin:22px 0}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.8}th{text-align:left;background:#edf3f6;border-top:2px solid #97b3c4;font-size:13px;font-weight:650;color:var(--blue)}th,td{padding:13px 15px;border-bottom:1px solid var(--line);vertical-align:top}tbody tr:nth-child(even){background:#fafcfd}td small{font-size:12px;color:var(--muted)}.requirement td:first-child{width:65px;color:var(--blue);font-size:12px;font-weight:650}.requirement td:nth-child(2){width:24%}.note{font-size:13px;color:var(--muted);line-height:1.85}.mode-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;margin:24px 0}.mode{padding:17px 0;border-top:3px solid var(--blue);border-bottom:1px solid var(--line)}.mode:nth-child(2){border-top-color:var(--teal)}.mode:nth-child(3){border-top-color:#ad793d}.mode h3{margin:0 0 5px}.mode p{font-size:14px;color:#526d7e;margin:5px 0}.mode .tag{font-size:11px;color:var(--muted);letter-spacing:.05em}
.diagram{margin:28px 0 24px;border:1px solid #c6d6e0;background:white;break-inside:avoid}.figure-head{display:flex;justify-content:space-between;align-items:center;gap:14px;padding:12px 17px;background:#edf4f8;border-bottom:1px solid #d5e1e8;font-size:14px;font-weight:650;color:var(--blue)}.text-button{border:0;background:transparent;color:var(--blue);font-size:12px;white-space:nowrap;padding:4px}.diagram-scroll{overflow-x:auto;padding:16px 14px 0}.diagram svg{display:block;width:100%;height:auto;min-width:760px}.diagram figcaption{font-size:12px;color:var(--muted);padding:14px 18px 17px;border-top:1px solid #eef2f5;line-height:1.8}.legend{font-size:12px;color:var(--muted);display:flex;gap:22px;flex-wrap:wrap;margin-top:18px}.legend span{display:inline-flex;gap:8px;align-items:center}.legend i{width:26px;border-top:2px solid var(--blue)}.legend i.dash{border-top-style:dashed}.legend i.amber{border-color:#b38753}.workflow-steps{display:grid;grid-template-columns:repeat(6,1fr);gap:0;margin:22px 0;border:1px solid var(--line)}.workflow-steps>div{position:relative;padding:14px 9px;background:#f4f8fa;border-right:1px solid var(--line);text-align:center;font-size:13px}.workflow-steps>div:last-child{border:0}.workflow-steps b{display:block;font-size:12px;color:var(--muted);font-weight:450}.workflow-steps strong{font-size:14px;color:var(--blue)}.case-table{min-width:850px}.case-table td:first-child{width:70px;font-size:12px;color:var(--blue)}.case-table td:nth-child(2){width:31%}.case-table a{font-size:12px}.pill{display:inline-block;border-radius:3px;padding:1px 6px;background:#eaf4ee;color:#386d54;font-size:11px;white-space:nowrap}.pill.wait{background:#fff0dc;color:#986127}.source-list{font-size:13px;color:#526b7c;padding-left:22px}.source-list li{padding:4px 0}.source-list code{font-family:ui-monospace,monospace;font-size:11px;word-break:break-all}.footer{padding:25px 0 8px;font-size:11px;color:#7a8f9c;display:flex;justify-content:space-between;gap:18px}.figure-note{padding:0 14px;color:var(--muted);font-size:12px}.print-note{display:none}
@media(min-width:1800px){main{margin-right:auto;margin-left:calc(var(--nav) + (100vw - var(--nav) - 1540px)/2)}}
@media(max-width:1250px){:root{--nav:210px}main{padding:28px}.document{padding:36px 30px 22px}h1{font-size:38px}.sidebar{padding:28px 18px}.fact{padding:0 13px}}
@media(max-width:900px){.sidebar{position:relative;width:auto;height:auto;padding:20px 24px}.brand-sub,.nav-label,.nav-foot{display:none}.sidebar nav{display:flex;gap:18px;overflow-x:auto;margin-top:10px}.sidebar nav a{white-space:nowrap;padding:5px 0;font-size:12px}.sidebar nav a span{display:none}main{margin:0;padding:18px}.document{padding:30px 24px}.meta{gap:8px 18px}.mode-grid{gap:15px}}
@media(max-width:620px){body{font-size:15px}main{padding:10px}.document{padding:28px 18px 15px}h1{font-size:33px}header .subtitle{font-size:20px}.lead{font-size:16px}.facts{grid-template-columns:repeat(2,1fr);gap:16px 0}.fact:nth-child(odd){padding-left:0}.fact:nth-child(2){border:0}.fact strong{font-size:22px}section{padding:30px 0}h2{font-size:23px;gap:9px}.dual,.mode-grid{grid-template-columns:1fr;gap:16px}.mode{padding:13px 0}.workflow-steps{grid-template-columns:repeat(3,1fr)}.workflow-steps>div:nth-child(-n+3){border-bottom:1px solid var(--line)}.workflow-steps>div:nth-child(3){border-right:0}.figure-head{font-size:12px;padding:10px 12px}.diagram-scroll{padding:10px 4px 0}.diagram figcaption{padding:12px}.figure-note{display:block}.footer{display:block}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{@page{size:A4;margin:15mm 13mm}body{background:white;color:#17334a;font-size:10pt;line-height:1.7}.sidebar,.skip,.text-button,.figure-note{display:none!important}main{max-width:none;margin:0!important;padding:0}.document{padding:0;border:0;box-shadow:none}header{padding-bottom:17px}h1{font-size:29pt}header .subtitle{font-size:16pt}.lead{font-size:11pt;margin-bottom:14px}.meta{font-size:8pt}.facts{padding:10px 0;margin:16px 0 0}.fact strong{font-size:18pt}.fact p{font-size:8pt}section{padding:22px 0 20px}h2{font-size:16pt;break-after:avoid}h3{font-size:11pt;break-after:avoid}p{orphans:3;widows:3}.callout{padding:9px 13px;margin:14px 0}.dual{gap:18px}.dual p,.mode p{font-size:9pt}.mode-grid{gap:15px}.diagram{margin:18px 0 15px;break-inside:avoid}.figure-head{padding:7px 10px;font-size:9pt}.diagram-scroll{overflow:visible;padding:9px 6px 0}.diagram svg{min-width:0;width:100%;height:auto;max-height:218mm}.diagram figcaption{font-size:8pt;padding:9px 10px}.table-wrap{overflow:visible;margin:14px 0}table,.case-table{min-width:0;font-size:8.5pt}th,td{padding:8px 9px}thead{display:table-header-group}tr{break-inside:avoid}.case-table td:nth-child(2){width:29%}.note,.source-list{font-size:8pt}.workflow-steps{break-inside:avoid}.workflow-steps>div{font-size:8pt;padding:10px 4px}.workflow-steps strong{font-size:9pt}.workflow-steps b{font-size:7.5pt}.print-note{display:inline}.footer{font-size:7pt}a{color:inherit;text-decoration:none}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
</style></head><body>
<a class="skip" href="#document">跳到正文</a>
<aside class="sidebar" aria-label="文档目录"><div class="brand">应急案例教研</div><div class="brand-sub">课程实践教学系统<br>功能框架与业务流程说明</div><div class="nav-label">CONTENTS / 目录</div><nav>${toc.map(([id,label],i)=>`<a href="#${id}"><span>${String(i+1).padStart(2,'0')}</span>${label}</a>`).join('')}</nav><div class="nav-foot"><strong>2026 / 10 / 28</strong><br>面向任课教师、课程负责人<br>及项目交流人员<br><button type="button" class="print-button" id="print">打印 / 保存为 PDF</button></div></aside>
<main id="document"><article class="document"><header><div class="eyebrow">系统介绍 · FRAMEWORK & WORKFLOW</div><h1>应急案例教研</h1><p class="subtitle">把案例材料转为可开展、可评价、可复用的课堂实践</p><p class="lead">面向应急管理本科课程，连接教师备课、案例审核、学生实践与成果评价。教师设计分阶段任务，学生留下独立判断和修订过程，教师依据材料、作品与过程证据开展反馈。</p><div class="meta"><span class="header-rule">独立教学系统</span><span>编制日期：2026年10月28日</span><span>依据：原始需求 + 当前实现</span><span>四张原生矢量框架 / 流程图</span></div></header>

<section id="position"><h2><span class="num">01</span>系统定位</h2><p class="section-intro">系统围绕一条教学主线组织工作：<strong>案例材料 → 教师备课分析 → 教学任务包与审核 → 课堂实践 → 评价与复盘。</strong>教师可只保留案例分析，也可继续形成学生任务包并用于课堂。</p><div class="facts"><div class="fact"><strong>2 个模块</strong><p>案例备课 · 课程实践</p></div><div class="fact"><strong>3 种模式</strong><p>研讨 · 专项 · 综合分岗</p></div><div class="fact"><strong>2 层审核</strong><p>事实层 · 教学层</p></div><div class="fact"><strong>4 类用户</strong><p>教师 · 审核人 · 学生 · 管理员</p></div></div><div class="dual"><div><h3>服务于课程教学</h3><p>围绕风险辨识、应急决策、预案编制、资源管理、组织协同与危机沟通，把一篇事件材料转成有目标、有产物、有量规的课堂活动。</p></div><div><h3>在独立应用中完成教研</h3><p>应用名“应急案例教研”，项目目录为“应急教学实践系统”。与“复兴小智”分别维护代码、账号、数据库和模型配置，课堂里的批准、验收属于教学记录。</p></div></div></section>

<section id="needs"><h2><span class="num">02</span>最初设计需求</h2><p>2026年10月15日的需求把起点确定为：<strong>特殊案例首先用于教师备课，生成案例分析，并可转成学生实践任务。</strong>10月16日进一步明确，由同一独立应用承担案例备课与课程实践。</p><div class="table-wrap"><table class="requirement"><thead><tr><th>目标</th><th>最初要解决的问题</th><th>对应设计要求</th></tr></thead><tbody>
<tr><td>G01</td><td>案例、题目与课堂操作脱节</td><td>教师能选目标、编排任务、预览、发布并完整组织一堂案例课。</td></tr>
<tr><td>G02</td><td>学生只读材料，实践产物不明确</td><td>每题说明依据、提交内容与格式，要求形成判断、作品及修订理由。</td></tr>
<tr><td>G03</td><td>最终报告遮蔽个人思考过程</td><td>保留个人初稿、材料依据、小组贡献、修订与反馈，支持教师评价。</td></tr>
<tr><td>G04</td><td>新案例难以套入预设情境</td><td>支持教师自带材料，核对事实与未知，再按课程目标设计任务。</td></tr>
<tr><td>G05</td><td>重复备课成本高，更新易改写历史</td><td>案例可跨课复用；既有课堂保留发布时选用的版本和学生记录。</td></tr>
<tr><td>G06</td><td>AI建议与学生判断混在一起</td><td>先独立初稿，再按题提供可选提示，保留使用过程与修订理由。</td></tr>
</tbody></table></div><div class="callout"><p><strong>最初的验收单位是一堂完整的课。</strong>先用人工审定案例走通发布、作答、反馈与结课，再扩展教师自带案例的分析和教学转换。评价关注学生的依据、判断和行动过程。</p><small>原需求中P0优先跑通课堂，P1优先补充特殊案例备课与转换；OCR、复杂仿真及教务对接安排在后续扩展。</small></div></section>

<section id="framework"><h2><span class="num">03</span>系统功能与数据框架</h2><p class="section-intro">“案例备课”负责把资料变成经核对的教学内容；“课程实践”负责组织师生使用这些内容。两者通过<strong>已审核教学包</strong>衔接，共用身份、版本、审计和独立数据存储。</p><div class="legend"><span><i></i>业务流 / 数据读写</span><span><i class="dash"></i>可选模型通信</span><span><i class="amber"></i>候选辅助与更新分支</span></div>${figure(architecture,'1','框内按实际功能模块与持久化对象分组；数据对象主要以案例、课堂等文档结构保存，并非图中每一项都对应独立数据库表。模型返回候选，审核、课堂发布与评分仍由人操作。')}<div class="table-wrap"><table><thead><tr><th>使用者</th><th>可完成的工作</th><th>主要成果</th></tr></thead><tbody><tr><td>授课教师</td><td>整理材料、确认分析、设计任务、建课、开放阶段、反馈和结课</td><td>备课分析、教学任务包、课堂档案</td></tr><tr><td>独立审核人</td><td>在被分派案例中核对事实层与教学层，批准或退回</td><td>两层审核意见及版本记录</td></tr><tr><td>学生</td><td>阅读已开放材料、初稿、修订、协作、贡献登记和反思</td><td>个人学习证据与小组成果</td></tr><tr><td>系统管理员</td><td>建立或停用账号、重置密码、下载备份</td><td>账号维护与数据备份</td></tr></tbody></table></div></section>

<section id="preparation"><h2><span class="num">04</span>案例如何变成课堂</h2><p class="section-intro">教师从材料而非结论出发，确认来源解析，分清事实、未知、推断与教学设定；再把课程目标落实为学生任务和教师指导。<strong>教师分析与学生材料分别编排，调查结论和参考答案按教学需要控制披露。</strong></p>${figure(preparation,'2','事实层与教学层是两个审核维度，没有预设先后顺序；同一审核轮次两层均批准才成为已审核包。编制者不能审核自己的案例。任一层退回后，编制者修改、重新确认并送审。')}<h3>一个任务包需要说明什么</h3><p>每道题都包含<strong>课程目标、所属阶段、可用材料、题干、成果要求、个人或小组方式、AI规则、时限、评分量规和教师指导</strong>。学生任务包与教师指导共同构成一次可检查的教学设计。</p><div class="callout amber"><p><strong>当前任务转换产生可编辑草稿。</strong>系统主要按预设任务结构和材料摘录进行转换，教师还需检查问题是否适合该案例、材料是否足够、量规能否支持不同合理方案，以及阶段材料是否提前泄露结局。</p></div></section>

<section id="practice"><h2><span class="num">05</span>课堂如何运行</h2><div class="mode-grid"><div class="mode"><div class="tag">讨论与判断</div><h3>案例研讨</h3><p>围绕事实核查、风险排序、方案比较或危机沟通展开。可用个人或小组任务。</p><p><strong>无需六岗。</strong></p></div><div class="mode"><div class="tag">单项能力训练</div><h3>专项实践</h3><p>完成风险评估、预案片段、资源分配等明确作品，由教师设定量规。</p><p><strong>无需六岗。</strong></p></div><div class="mode"><div class="tag">责任与交接训练</div><h3>综合分岗</h3><p>六个独立学生账号按固定岗位，完成编制、审核、执行、验收和经验复盘。</p><p><strong>采用固定六岗与交接顺序。</strong></p></div></div>${figure(classroom,'3','泳道区分教师操作、系统控制和学生行动。材料开放、初稿锁定、修订、反馈与反思形成可追溯课堂过程；小组成果不能替代每人的独立作答。是否能结课以完成条件为准。')}<h3>综合分岗增加一条固定交接链</h3><div class="workflow-steps" aria-label="综合分岗交接顺序"><div><strong>编制者</strong><b>提交方案</b></div><div><strong>审核者</strong><b>审核方案 →</b></div><div><strong>执行者</strong><b>提交执行反馈 →</b></div><div><strong>观察者</strong><b>独立验收 →</b></div><div><strong>协调者</strong><b>整理经验 →</b></div><div><strong>分析者</strong><b>审核经验</b></div></div><p class="note">对应固定岗位为planner、reviewer、executor、observer、coordinator、analyst，按图示顺序交接。每步需保存证据与意见；轮岗从已结课课堂创建新轮次，原记录保留。上方中文职责用于解释当前岗位动作。</p><h3>内置90分钟样板</h3><p>“校园活动中的天气变化”为<strong>合成教学案例</strong>，以两个阶段、三道题练习：①列出事实与未知；②比较继续、调整和暂停的方案；③面对新增积水与通信不畅等教学设定修订判断并形成通报。可按“导入10分钟—实践55分钟—比较反馈15分钟—反思10分钟”组织，教师根据完成情况调整。</p></section>

<section id="evidence"><h2><span class="num">06</span>如何评价与保留证据</h2><p class="section-intro">系统把<strong>当时看到了什么、最初怎样判断、后来因何修改、个人做了什么、教师评价哪个版本</strong>关联起来。评价由教师按量规完成，可接受有条件、有依据的不同方案。</p>${figure(evidence,'4','S、A、P、C、D是本文用于解释关系的版本符号。实线表示引用、提交或评价关系；虚线表示后续更新或教学反馈。当前版本留痕提供复核依据，学习效果仍需真实试课验证。')}<div class="dual"><div><h3>逐题反馈与整体评价</h3><p>逐题分数对应教师设定的量规。另有可选的证据、判断、协作、反思四维总评，每项25分；两者不自动叠加。教师显式发布后，学生查看自己的评价。</p></div><div><h3>AI使用可检查</h3><p>学生先提交初稿，在允许的任务中再取提示，也可不用AI。提示仅使用本人初稿及已开放材料。系统保留记录，教师判断采纳、修改或拒绝建议是否有依据。</p></div></div><p class="note">当前档案导出以JSON为主，包含课堂或个人学习记录；自动排版的Word教案、PDF学习报告与正式教务成绩单仍需扩展。</p></section>

<section id="case-plan"><h2><span class="num">07</span>首批案例建设：最近三年，5—6个</h2><p class="section-intro">首批按<strong>2024年至2026年</strong>的事件发生日期整理，建议5个主选＋1个备选。下表用于说明系统接下来可以承载的内容，<strong>目前属于选题与材料入口整理，尚未完成全文逐页核查、正式教学包制作及系统导入。</strong></p><div class="table-wrap"><table class="case-table"><thead><tr><th>编号</th><th>案例及日期</th><th>课程切入与学生产物</th><th>资料与建设状态</th></tr></thead><tbody>${cases.map(([id,date,title,use,output,status,url],i)=>`<tr><td>${id}<br><span class="pill ${i===5?'wait':''}">${i===5?'第6个备选':'主选'}</span></td><td><strong>${title}</strong><br><small>${date}</small></td><td>${use}<br><small>产物：${output}</small></td><td>${status}<br><a href="${url}" target="_blank" rel="noopener noreferrer">${i===5?'企业披露公告':'官方资料入口'} ↗</a></td></tr>`).join('')}</tbody></table></div><p class="note">资料入口沿用2026年10月28日选题文档的核对结果。密云事件发生于2025年，报告于2026年公布；包钢目前取得的是企业公告，正式开发前需补齐政府调查报告原文。官方应对记录不能直接视为完整效果评估。</p><div class="callout"><p><strong>每案至少形成五项成果：</strong>教师案例分析、学生分阶段材料、逐题实践任务、教师指导与评分量规、版本与双层审核记录。建议先做贝碧嘉、新余、密云三个样板，再补梅大与定日；若只做5个，暂缓包钢。</p></div></section>

<section id="scope"><h2><span class="num">08</span>现状与后续工作</h2><div class="table-wrap"><table><thead><tr><th>能力</th><th>当前实现</th><th>后续仍需建设或验证</th></tr></thead><tbody><tr><td>案例资料与备课</td><td>正文、TXT、文字层PDF、DOCX；解析预览、来源定位、规则整理和可选模型候选</td><td>OCR、自动网页获取、复杂图表识别；真实模型质量验证</td></tr><tr><td>案例与任务管理</td><td>教学草稿、双层独立审核、版本、JSON导入导出、更新影响核对</td><td>更丰富的课程模板、协作共建及独立课程单元</td></tr><tr><td>课堂组织与评价</td><td>三种模式、阶段材料、逐题证据、小组贡献、反馈、反思、结课与成绩发布</td><td>名册批量导入、可配置计分、校园网多设备及真实班级试课</td></tr><tr><td>数据与运行</td><td>独立账号、SQLite持久化、权限控制、审计与备份恢复工具</td><td>统一认证、教务接口、规模化部署及实际教学效果评估</td></tr><tr><td>真实案例库</td><td>已有合成操作样板与真实案例选题文档</td><td>逐案采集、核查、编制、审定，形成可直接开课的完整包</td></tr></tbody></table></div><p>截至2026年10月28日本机启动检查，独立模型未配置，系统使用规则整理与规则提示。教师可手工完成备课、审核、建课与评价。既有<strong>51项自动化回归</strong>在临时库通过；校园网络、多设备、真实模型和学习效果需分别验证。</p><p>首次体验可先用已审核合成样板走通一堂课，再制作自己的真实案例。正式开课前，重点检查每题是否有足够材料、量规是否清楚，以及教师能否看出每个人的判断与修订过程。</p><p class="note">本机系统入口：<a href="http://127.0.0.1:5186/" target="_blank" rel="noopener noreferrer">http://127.0.0.1:5186/</a>。本文是静态系统介绍，打开文件不会启动应用。</p></section>

<section id="sources"><h2><span class="num">09</span>编制依据</h2><p class="note">框架与流程依据需求文档、系统说明及实际代码整理，描述核对截至2026年10月28日。教学案例的课程映射与学生产物为设计建议。</p><ol class="source-list"><li><a href="../../应急事件系统需求分析/应急管理课程教学与特殊案例分析需求说明-20261015.md">应急管理课程教学与特殊案例分析需求说明</a>：G01—G06、三种模式、材料分阶段、师生流程及验收要求，含10月16日系统关系修订。</li><li><a href="../README.md">应急案例教研系统README</a>、<a href="API约定.md">API约定</a>：当前身份、操作流程、版本与导入规则。</li><li>功能与数据框架对应 <code>app/main.py</code>、<code>core.py</code>；备课与审核对应 <code>cases.py</code>、<code>analysis.py</code>、<code>packages.py</code>；课堂、证据与岗位交接对应 <code>classrooms.py</code>。</li><li><a href="应急案例教研系统介绍与最初设计需求-20261028.md">系统介绍与最初设计需求原稿</a>：详细功能解释与实现边界。</li><li><a href="../../文档/素材库/近三年应急教学案例首批选题-2024-2026.md">近三年应急教学案例首批选题</a>：事件时间、官方材料入口、课程设计建议与来源限制。</li><li><a href="../../文档/应急教学实践系统复核-20261016.md">系统复核报告</a>、<a href="验收记录.md">验收记录</a>：历史验证与修复；51项回归结果记录于项目2026年10月28日工作日志。</li></ol><p class="note">使用说明：HTML的正文与四张SVG图均已内嵌，可离线阅读；目录可直接定位；SVG下载与打印按钮需启用JavaScript，也可使用浏览器自带打印命令。本地依据文档链接随项目目录一同使用。</p></section>
<footer class="footer"><span>应急案例教研 · 功能框架与业务流程说明</span><span>2026.10.28 / FRAMEWORK & WORKFLOW</span></footer></article></main>
<script>
document.getElementById('print').addEventListener('click',()=>window.print());
document.querySelectorAll('.svg-download').forEach(button=>button.addEventListener('click',()=>{
 const figure=button.closest('figure');
 const svg=figure.querySelector('svg');
 const xml='<?xml version="1.0" encoding="UTF-8"?>\\n'+new XMLSerializer().serializeToString(svg);
 const url=URL.createObjectURL(new Blob([xml],{type:'image/svg+xml;charset=utf-8'}));
 const a=document.createElement('a'); a.href=url; a.download=button.dataset.svg+'-20261028.svg';
 document.body.append(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(url),1000);
}));
if('IntersectionObserver' in window){
 const links=Array.from(document.querySelectorAll('.sidebar nav a'));
 const observer=new IntersectionObserver(entries=>{
  for(const entry of entries){if(entry.isIntersecting){for(const link of links){if(link.hash==='#'+entry.target.id)link.setAttribute('aria-current','location');else link.removeAttribute('aria-current');}}}
 },{rootMargin:'-10% 0px -65% 0px',threshold:0});
 document.querySelectorAll('article section').forEach(section=>observer.observe(section));
}
</script></body></html>`;

fs.writeFileSync(target,html);
if(qaDir){
  fs.mkdirSync(qaDir,{recursive:true});
  for(const d of diagrams) fs.writeFileSync(path.join(qaDir,`${d.id}.svg`),d.svg);
  fs.writeFileSync(path.join(qaDir,'manifest.json'),JSON.stringify(diagrams.map(({svg,...d})=>d),null,2));
}
console.log(JSON.stringify({output:target,bytes:Buffer.byteLength(html),diagrams:diagrams.map(d=>({id:d.id,labels:d.labels.length,width:d.width,height:d.height})),qaDir},null,2));
