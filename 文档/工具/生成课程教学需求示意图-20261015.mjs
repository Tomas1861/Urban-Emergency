import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const out=path.join(root,'文档/示意图/课程教学需求-20261015');
const build=path.join(root,'.codex-build/teaching-diagrams-20261015');
fs.mkdirSync(out,{recursive:true});fs.mkdirSync(build,{recursive:true});
fs.writeFileSync(path.join(build,'fonts.conf'),`<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd"><fontconfig><dir>/System/Library/Fonts</dir><dir>/Library/Fonts</dir><cachedir>${build}/font-cache</cachedir></fontconfig>`);
process.env.FONTCONFIG_FILE=path.join(build,'fonts.conf');
const require=createRequire('/Users/zhou/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json');
const sharp=require('sharp');
const C={ink:'#183C4A',teal:'#147D7D',blue:'#376D9A',muted:'#5F7580',line:'#90A9AF',light:'#EAF5F2',pale:'#EDF3F9',paper:'#F8FAFB',white:'#FFFFFF',amber:'#956413',warm:'#FFF5DF'};
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
function txt(x,y,lines,{size=22,color=C.ink,bold=false,anchor='start',lh=30}={}){
 return `<text x="${x}" y="${y}" font-size="${size}" font-weight="${bold?700:400}" fill="${color}" text-anchor="${anchor}">${String(lines).split('\n').map((s,i)=>`<tspan x="${x}" dy="${i?lh:0}">${esc(s)}</tspan>`).join('')}</text>`;
}
function box(x,y,w,h,title,detail='',kind='teal'){
 const fill=kind==='blue'?C.pale:kind==='gray'?C.paper:kind==='amber'?C.warm:C.light;
 const stroke=kind==='blue'?C.blue:kind==='gray'?C.line:kind==='amber'?C.amber:C.teal;
 return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="12" fill="${fill}" stroke="${stroke}" stroke-width="1.6"/>`+txt(x+w/2,y+35,title,{size:24,bold:true,anchor:'middle'})+(detail?txt(x+w/2,y+69,detail,{size:20,anchor:'middle',color:C.muted,lh:28}):'');
}
function arrow(d,id,{dashed=false,color=C.teal,head=true,width=2.8}={}){
 return `<path d="${d}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" ${dashed?'stroke-dasharray="8 7"':''} ${head?`marker-end="url(#${id}-${dashed?'optional':'arrow'})"`:''}/>`;
}
function band(x,y,w,h,label){return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="12" fill="${C.paper}"/>`+txt(x+20,y+31,label,{size:20,color:C.muted,bold:true});}
function svg(id,title,desc,height,content){
return `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="${height}" viewBox="0 0 1200 ${height}" role="img" aria-labelledby="${id}-title ${id}-desc">
<title id="${id}-title">${esc(title)}</title><desc id="${id}-desc">${esc(desc)}</desc>
<defs><marker id="${id}-arrow" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L9,4.5 L0,9 Z" fill="${C.teal}"/></marker><marker id="${id}-optional" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L9,4.5 L0,9 Z" fill="${C.amber}"/></marker></defs>
<g font-family="Hiragino Sans GB, PingFang SC, Microsoft YaHei, sans-serif"><rect width="1200" height="${height}" rx="18" fill="white"/>
${txt(40,53,title,{size:32,bold:true})}
${txt(40,88,'拟建设方案 · 具体功能现状与规则以正文为准',{size:18,color:C.muted})}
${content}
${txt(40,height-22,'依据：应急管理课程教学与特殊案例分析需求说明（2026.10.15）',{size:16,color:C.muted})}</g></svg>`;
}
const diagrams=[];
function add(file,title,desc,h,content){const id='teaching-'+file.slice(0,2);diagrams.push({id,file,title,desc,svg:svg(id,title,desc,h,content(id))});}

add('01-建设目标与服务对象','建设目标与服务对象','以本科案例实践教学为中心，教师备课组织评价，学生判断协作反思；课程负责人、案例审核与管理员提供支撑。AI属于辅助能力，教师保留专业和评价责任。',770,id=>{
 let s=box(300,125,600,88,'应急管理本科案例实践教学','案例研讨 · 专项实践 · 综合分岗');
 s+=arrow('M600 213V248M220 248H980M220 248V280M600 248V280M980 248V280',id,{head:false,color:C.line});
 s+=box(50,280,340,156,'授课教师','备课与编排实践题\n控制材料开放、评价成果','teal');
 s+=box(430,280,340,156,'本科学生','独立判断与小组协作\n提交作品、解释修订与反思','blue');
 s+=box(810,280,340,156,'支撑与管理','课程负责人、案例审核\n管理员与技术支持','gray');
 s+=txt(50,487,'建设目标',{size:23,bold:true});
 const goals=[['能开课','教师独立组织案例课'],['能实践','每题形成具体产物'],['能评价','依据个人过程证据'],['能拓展','特殊案例进入备课'],['能复用','版本留存、跨课使用'],['能检查','初稿、提示与修订可查']];
 goals.forEach((g,i)=>{let x=50+(i%3)*380,y=510+Math.floor(i/3)*91;s+=txt(x,y+24,g[0],{size:25,bold:true,color:C.teal});s+=txt(x+100,y+24,g[1],{size:20});});
 s+=txt(50,710,'AI辅助分析、出题与提示；专业内容、课堂发布和评价由相应人员确认',{size:21,color:C.amber});return s;
});

add('02-师生教学流程','师生教学流程与AI辅助位置','教师审定并发布后，学生每题每阶段先交锁定初稿，再讨论修订。AI提示为可选旁路，关闭或失败不阻断作答。教师开放新阶段后学生重新独立作答，最后教师反馈、学生反思并按模式结课。',810,id=>{
 let s=band(30,130,1140,160,'教师')+band(30,330,1140,154,'学生')+band(30,525,1140,145,'AI辅助');
 s+=box(145,165,215,102,'目标与任务','材料、题目、量规');
 s+=box(410,165,215,102,'审定并发布','学生预览、版本冻结');
 s+=box(675,165,215,102,'开放新阶段','保留原材料快照');
 s+=box(940,165,205,102,'评价与反馈','确认并发布给学生');
 s+=arrow('M360 216H410',id);
 s+=arrow('M517 267V355',id);
 s+=arrow('M782 267V306H560V355',id);
 s+=txt(640,300,'新阶段重新独立作答',{size:18,color:C.muted});
 s+=box(410,355,215,104,'锁定独立初稿','每题、每阶段','blue');
 s+=box(675,355,215,104,'讨论与修订','说明理由、个人贡献','blue');
 s+=box(940,355,205,104,'成果与反思','按教学模式结课','blue');
 s+=arrow('M625 406H675',id);s+=arrow('M890 406H940',id);
 s+=arrow('M1020 355V267',id);s+=txt(965,317,'成果',{size:18,color:C.muted});
 s+=arrow('M1110 267V355',id);s+=txt(1118,317,'反馈',{size:18,color:C.muted});
 s+=box(145,550,215,96,'备课草稿','教师核对后采用','amber');
 s+=box(675,550,215,96,'可选学习提示','仅用当前开放材料','amber');
 s+=arrow('M252 550V267',id,{dashed:true,color:C.amber});
 s+=arrow('M517 459V506H782V550',id,{dashed:true,color:C.amber});
 s+=txt(480,500,'初稿锁定后，按规则开放',{size:18,color:C.amber});
 s+=arrow('M890 598H920V446H890',id,{dashed:true,color:C.amber});
 s+=txt(48,709,'实线：教学主线       虚线：可选AI辅助',{size:20,color:C.muted});
 s+=txt(48,750,'AI关闭或失败仍可作答；新阶段不覆盖旧初稿；普通研讨不强制完成六岗流程',{size:21,color:C.ink});return s;
});

add('03-特殊案例转实践任务','特殊案例如何转成课堂实践任务','分析流程包括导入资料、解析预览、事实核对、引用分析和教师确认。确认后可以只保存备课分析，也可以选择教学目标形成学生任务与教师指导，经事实和教学双层审核形成正式包，再导入并由教师另行发布课堂。',870,id=>{
 let s=txt(60,133,'教师备课分析',{size:24,bold:true,color:C.teal})+txt(710,133,'按课程转成实践任务',{size:24,bold:true,color:C.blue});
 const l=[['1  导入与解析预览','材料版本、页段定位、缺漏提示'],['2  核对事实与来源','并列冲突，保留未知'],['3  生成分析草稿','事实、推断、教学设定分开'],['4  教师修订并确认','形成教师私有分析版本']];
 l.forEach((d,i)=>{const y=160+i*140;s+=box(60,y,470,106,d[0],d[1]);if(i<3)s+=arrow(`M295 ${y+106}V${y+140}`,id);});
 const r=[['5  选择教学目标','教学用途、课时、难度与阶段'],['6  形成两份关联输出','学生任务包 ＋ 教师指导包'],['7  正式教学包审核','事实层／教学层；编制人不自审'],['8  导入后另行发布课堂','预览校验、冻结选用版本']];
 r.forEach((d,i)=>{const y=160+i*140;s+=box(710,y,430,106,d[0],d[1],'blue');if(i<3)s+=arrow(`M925 ${y+106}V${y+140}`,id);});
 s+=arrow('M530 633H620V213H710',id);
 s+=txt(642,382,'选择',{size:19,color:C.teal});s+=txt(642,410,'转换',{size:19,color:C.teal});
 s+=arrow('M295 686V720',id,{dashed:true,color:C.amber});
 s+=box(60,720,470,86,'也可只保存备课分析','无需生成任务或开课','amber');
 s+=txt(710,743,'分析确认 ≠ 教学包审核 ≠ 课堂发布',{size:22,color:C.ink,bold:true});
 s+=txt(710,785,'审核后的正式包保存为不可变版本',{size:20,color:C.muted});return s;
});

add('04-系统分工与资料隔离','两系统分工与资料隔离','独立案例备课系统通过版本化教学包手工导出导入复兴小智课堂。课堂完整资料仅教师可见，经服务端统一过滤后向学生及学生AI提供当前开放材料。两系统不共用代码库、数据库或账号凭证。',810,id=>{
 let s=txt(40,129,'两套代码库、数据库和登录授权；首版通过手动导出／导入衔接',{size:22,color:C.muted});
 s+=`<rect x="35" y="170" width="355" height="445" rx="16" fill="${C.paper}" stroke="${C.line}"/><rect x="805" y="170" width="360" height="445" rx="16" fill="${C.paper}" stroke="${C.line}"/>`;
 s+=txt(62,209,'独立案例备课系统',{size:27,bold:true});s+=txt(830,209,'复兴小智课堂侧',{size:27,bold:true});
 s+=box(60,238,305,94,'资料与分析','来源、事实、分析版本');
 s+=box(60,365,305,94,'教学设计与审核','任务、量规、改写说明');
 s+=box(60,492,305,94,'正式教学包','审核通过、版本不可变');
 s+=arrow('M212 332V365',id);s+=arrow('M212 459V492',id);
 s+=box(442,370,310,145,'版本化案例包','目标、阶段、任务、材料\n教师指导、量规及审核记录','gray');
 s+=arrow('M365 538H415V442H442',id);s+=txt(416,570,'导出',{size:19,color:C.muted});
 s+=arrow('M752 442H780V286H835',id);s+=txt(745,264,'导入校验',{size:18,color:C.muted});
 s+=box(835,238,300,94,'教师完整资料','分析、答案、全部阶段');
 s+=box(835,365,300,94,'服务端统一过滤','身份、课堂、小组、阶段','amber');
 s+=box(835,492,300,94,'学生当前可见内容','页面、附件、检索、AI、导出','blue');
 s+=arrow('M985 332V365',id);s+=arrow('M985 459V492',id);
 s+=txt(60,651,'上游保存：来源、分析与教学包',{size:21,color:C.muted});
 s+=txt(805,651,'课堂保存：作答、贡献与评价',{size:21,color:C.muted});
 s+=txt(60,708,'导入不等于课堂发布；教师资料和未来材料不进入学生视图或学生AI上下文',{size:22,bold:true,color:C.teal});
 s+=txt(60,753,'包更新不自动覆盖已发布课堂；访问范围不能只靠页面隐藏实现',{size:21,color:C.muted});return s;
});

add('05-开发路线与阶段验收','开发路线：课堂先试课，特殊案例可并行','样板课和交换约定稳定后分两线。P0使用手工审定案例完成成员模式任务、阶段材料作答评价、隔离验收与真实试课。P1独立实现资料事实、分析修订、教学任务审核并接入已经验收的课堂，补充特殊案例验收。P0不等待P1。',810,id=>{
 let s=box(35,265,235,158,'M1  样板课与约定','教案、任务、量规\n交换字段与版本\n手工审定案例','gray');
 s+=txt(330,145,'P0  课堂主线 · 优先交付',{size:25,bold:true,color:C.teal});
 s+=txt(330,427,'P1  特殊案例 · 可并行建设',{size:25,bold:true,color:C.blue});
 s+=arrow('M270 330H300V228H330',id);s+=arrow('M300 330V512H330',id);
 s+=box(330,175,245,118,'成员、模式与任务','普通参加者与六岗分开\n任务编辑、发布冻结');
 s+=box(620,175,245,118,'材料、作答与评价','阶段权限、逐题证据\n教师反馈与导出');
 s+=box(910,175,245,118,'验收与真实试课','隔离验证、迁移恢复\n旧课堂和业务回归');
 s+=arrow('M575 234H620',id);s+=arrow('M865 234H910',id);
 s+=box(330,460,245,118,'资料与事实','教师私有材料\n解析、定位、缺漏提示','blue');
 s+=box(620,460,245,118,'分析与修订','带来源的草稿\n教师确认版本','blue');
 s+=box(910,460,245,118,'任务转换与衔接','教学包审核、导入\n补充特殊案例验收','blue');
 s+=arrow('M575 519H620',id);s+=arrow('M865 519H910',id);
 s+=arrow('M1032 293V460',id,{dashed:true,color:C.amber});
 s+=txt(1048,351,'复用已验收',{size:18,color:C.amber});s+=txt(1048,379,'的课堂入口',{size:18,color:C.amber});
 s+=box(330,625,825,80,'P0通过即可试课，不等待P1','', 'amber');
 s+=txt(40,750,'权限、版本、来源从第一步建设；试课后再扩展名册、模板、课程分析与仿真',{size:21,color:C.muted});return s;
});

for(const d of diagrams){
 fs.writeFileSync(path.join(out,d.file+'.svg'),d.svg);
 await sharp(Buffer.from(d.svg),{density:144}).png().toFile(path.join(out,d.file+'.png'));
}
fs.writeFileSync(path.join(out,'示意图索引.json'),JSON.stringify(diagrams.map(({svg,...d})=>d),null,2));
console.log(JSON.stringify({directory:out,count:diagrams.length,files:diagrams.map(d=>d.file)}));
