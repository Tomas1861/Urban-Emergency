import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';

const workspaceDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const SKILL_DIR = '/Users/zhou/.codex/plugins/cache/openai-primary-runtime/presentations/26.1013.11914/skills/presentations';
const RUNTIME_PYTHON = '/Users/zhou/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3';
process.env.RUNTIME_NODE_MODULES ||= '/Users/zhou/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
const runtimeRequire = createRequire('/Users/zhou/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json');
const { Presentation, PresentationFile } = await import(pathToFileURL(runtimeRequire.resolve('@oai/artifact-tool')).href);
const { finalizePresentation } = await import(pathToFileURL(path.join(SKILL_DIR, 'container_tools/artifact_tool_utils.mjs')).href);

const buildDir = path.join(workspaceDir, '.codex-build/teaching-development-20261015');
const outputDir = path.join(workspaceDir, '文档/展示材料');
const revision = process.argv[2] || 'v1';
const finalPath = path.join(outputDir, `复兴小智-课程教学需求与开发方案-20261015-${revision}.pptx`);
await fs.mkdir(buildDir, { recursive: true });
await fs.mkdir(outputDir, { recursive: true });
const presentation = Presentation.create({slideSize:{width:1280,height:720}});
const FONT='Hiragino Sans GB';
const C={ink:'#173947',teal:'#087F82',muted:'#617780',paper:'#F7F9F8',white:'#FFFFFF',line:'#D5E1E3'};
const source='依据：文档/应急管理课程教学与特殊案例分析需求说明-20261015.md。';
const tableOwners=[];

function text(s, value, x,y,w,h, size=26, color=C.ink, bold=false){
  const sh=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
  sh.text=value; sh.text.style={fontSize:size,typeface:FONT,color,bold,wrap:'square',autoFit:'none',verticalAlignment:'top',insets:0};
  return sh;
}
function page(title, notes='', dark=false){
  const s=presentation.slides.add(); s.background.fill=dark?C.ink:C.paper;
  const n=presentation.slides.items.length;
  if(title) text(s,title,70,48,1130,72,44,dark?C.white:C.ink,true);
  text(s,String(n).padStart(2,'0'),1165,666,48,25,16,dark?'#AEC8CF':C.muted);
  s.speakerNotes.text=source+'\n'+notes;
  return s;
}
function table(s, values, widths, {top=165,height=380,fontSize=24}={}){
  const t=s.tables.add({rows:values.length,columns:values[0].length,left:70,top,width:1140,height,columnWidths:widths,values});
  t.styleOptions={headerRow:true,bandedRows:false};
  t.borders.assign({style:'solid',fill:C.line,width:1});
  const rr=t.cells.block({row:0,column:0,rowCount:values.length,columnCount:values[0].length});
  rr.assign({textStyle:{fontSize,typeface:FONT,color:C.ink},margins:{left:16,right:16,top:14,bottom:12},anchor:'center'});
  for(let r=0;r<values.length;r++){
    t.rows[r].height=height/values.length;
    for(let c=0;c<values[0].length;c++){
      t.getCell(r,c).fill=r===0?C.ink:(r%2===0?'#EDF4F3':C.white);
      t.getCell(r,c).text.style={fontSize:r===0?22:fontSize,typeface:FONT,color:r===0?C.white:C.ink,bold:r===0};
    }
  }
  tableOwners.push(presentation.slides.items.length);
  return t;
}

// 01 封面
{
const s=page('', '建议以15分钟汇报：目标与教学流程约5分钟，开发方案约8分钟，近期行动约2分钟。后续开发内容为建议方案，尚未实施。',true);
text(s,'复兴小智',72,70,700,40,28,'#B9E5DB',true);
text(s,'应急管理课程教学\n需求与开发方案',72,211,1138,190,64,C.white,true);
text(s,'课程实践为主线 · 特殊案例服务教师备课',76,449,1120,55,30,'#D2E4E7');
text(s,'2026.10.15  /  建设建议 · 待实施',76,615,1000,35,21,'#AEC8CF');
}
// 02 建设目标
{
const s=page('建设目标', '对应G01至G06。首轮先用教师手工审定案例完成课堂主线，再验证一个教师自带特殊案例。学生需要训练信息核查、风险判断、方案比较、协作与复盘；不以生成字数或模型响应速度宣称学习效果。');
const rows=[['教师能组织一堂课','选目标、编任务、控材料、给反馈'],['学生能完成具体实践','交判断与作品，说明依据与修订理由'],['教学过程有可查证据','保留初稿、协作贡献、反馈和反思']];
rows.forEach((r,i)=>{text(s,r[0],70,170+i*132,520,52,34,C.teal,true);text(s,r[1],70,222+i*132,1100,46,27);});
text(s,'首个成果：一个已审定案例，完整跑通一次课程实践',70,615,1130,35,24,C.muted);
}
// 03 服务对象
{
const s=page('服务对象与分工', '授课教师、学生是核心用户。案例编制与审核保持职责分离；管理员维护账号、服务和备份，不代替专业审核或教师评分。课程负责人按授权参与目标确认和试课评价，专门跨课管理入口后续建设。');
table(s,[['对象','在系统中做什么','留下什么成果'],['授课教师','审定案例、发布任务\n控制阶段、评价学生','教案与任务包\n评价和反馈'],['本科学生','独立分析、小组协作\n提交作品、解释修订','个人初稿与修订\n小组成果与反思'],['审核与运行支持','核对案例及教学改写\n管理账号、权限和备份','审核记录\n运行与恢复记录']],[210,530,400],{height:375,fontSize:25});
text(s,'AI提出草稿和提示；案例表述、课堂发布与学生评价由相应人员确认',70,580,1130,70,25,C.teal,true);
}
// 04 教学流程
{
const s=page('一堂案例课的教学主线', '支持案例研讨、专项实践和现有综合六岗三种模式。教师可关闭AI，学生仍能交作业；新阶段作答不覆盖前一阶段初稿。短课依任务与反思结课，不要求伪造业务批准、验收或经验发布。');
const rows=[['01','课前备课','选目标和案例，审定题目、材料与评价标准'],['02','独立判断','学生先交初稿，再按教师规则获取提示'],['03','讨论与修订','小组协作；新材料发布后说明判断怎样变化'],['04','评价与复盘','教师按证据反馈，学生反思，导出学习成果']];
rows.forEach((r,i)=>{const y=168+i*112;text(s,r[0],70,y,70,52,36,C.teal,true);text(s,r[1],165,y,250,50,32,C.ink,true);text(s,r[2],430,y+3,770,78,27);});
text(s,'每题都明确：练什么能力、依据哪些材料、交什么、怎样评价',70,625,1130,40,24,C.muted);
}
// 05 实践示例
{
const s=page('实践题示例：强降雨与通信不畅', '本页为合成教学示例，不是实际现场指令。90分钟可安排阅读10分钟、事实核查15分钟、风险与方案比较20分钟、动态任务20分钟、成果讨论15分钟、反思10分钟。两份报告、场地图、资源表均由教师审定，新增条件标注教学设定。');
table(s,[['学生要解决的问题','提交成果','教师观察重点'],['哪些已知，哪些仍需核查？','事实与未知表','依据、冲突与补证对象'],['风险怎样排序，方案怎样选？','风险清单与方案比较表','条件、资源约束和权衡'],['新信息改变了哪些判断？','任务交接表与修订方案','责任、交接、修订理由'],['哪次判断最值得复盘？','个人反思与改进建议','证据、贡献和下一步']],[445,335,360],{height:380,fontSize:24});
text(s,'可取少量题用于短课，也可衔接六岗综合实训',70,583,1130,42,26,C.teal,true);
text(s,'教学合成案例；具体目标、难度和课时由任课教师确定',70,628,1130,30,21,C.muted);
}
// 06 现有与待建
{
const s=page('现有基础与下一步缺口', '现状以当前工作区代码为准：八类合成情境、师生账号、六岗、每人每课学习记录、四维评价已存在。缺口为题级结构、阶段材料访问、普通参加者与业务岗位分离等。技术沿用Vue 3/Vite及FastAPI/SQLAlchemy，数据库变更优先增量兼容。');
text(s,'现有基础',70,175,530,55,34,C.teal,true);
text(s,'八类合成情境与岗位任务书\n师生账号与六岗协作\n独立初稿、小智辅导和修订\n教师四维评价与课堂复盘',70,250,535,265,28);
text(s,'需要补齐',675,175,530,55,34,C.teal,true);
text(s,'教师可编辑的分题任务包\n按阶段开放的材料与作答\n个人任务及普通小组课堂\n逐题量规、反馈和成果导出',675,250,535,265,28);
text(s,'课堂侧沿用现有技术与数据，新增结构逐步接入；旧六岗课堂继续兼容',70,587,1130,70,25,C.muted);
}
// 07 系统边界
{
const s=page('开发分工：案例备课与课堂实践', '保留已确认独立上游边界，两系统不共用代码库和数据库，也不默认共享账号凭证。首版可由教师手动导出、导入结构化案例包，无需先做统一登录或实时同步。课堂侧收到完整教学包后保存教师专用内容，向学生提供经权限过滤的版本。');
table(s,[['部分','负责的能力','保存的数据'],['独立案例备课系统','材料解析、事实核对\n分析生成、任务设计、审核','来源、事实、分析版本\n教学包与改写说明'],['复兴小智课堂侧','发布任务、阶段控制\n学生实践、评价和导出','课堂、作答、协作贡献\n反馈与成绩'],['两系统交换','版本化案例包\n导入校验与重复请求处理','目标、阶段、任务、材料\n量规、审核及版本信息']],[265,445,430],{height:375,fontSize:24});
text(s,'先固定交换格式，再并行开发；已发布课堂保留当时版本',70,580,1130,70,28,C.teal,true);
}
// 08 P0
{
const s=page('P0开发顺序：先让一堂课完整运行', '对应P0-01至P0-07。第一步以一个手工审定样例固化格式；先拆普通参加者与六岗席位、发布与结课条件，完成服务端材料视图，再接学生任务与AI。初稿提交锁定之后才可开放该题提示，使用提示不作为交作业的必要条件。现有整课final_learning部分条件依赖已有advice，新题级流程需解开此耦合并明确旧流程兼容。测试覆盖AI关闭或失败时继续完成课程。各步由教师参与走查。代码核对：代码/backend/app/api/teaching.py。');
table(s,[['顺序','开发内容','完成标志'],['1  约定结构','课程、案例包、任务与量规','样例包可校验、可导入'],['2  编排课堂','个人／小组模式、任务编辑、预览','教师能发布一组实践题'],['3  控制材料','阶段开放、教师资料与学生范围隔离','接口、AI和导出不泄露答案'],['4  作答评价','逐题初稿、辅导、修订、反馈与导出','个人与小组证据可追溯'],['5  兼容试课','旧六岗回归、多设备、备份恢复','一堂课走完，阻断问题解决']],[235,505,400],{top:155,height:420,fontSize:23});
text(s,'用手工审定案例验收P0，不等待特殊案例生成全部完成',70,608,1130,44,26,C.teal,true);
}
// 09 P1
{
const s=page('P1开发顺序：特殊案例生成备课分析', 'P1-01教师资料入口需保留原文版本和页段定位，解析不全时提示教师补充。P1-02分析区分事实、推断、未知，冲突不强行合并，教师可局部修订，生成失败不覆盖草稿。P1-03按课程目标、课时与学生基础转换任务，编制人与正式发布审核分离。更正来源时标识受影响分析与任务，已发布课堂不被自动覆盖。');
const rows=[['1  材料与事实','上传资料 → 解析预览 → 标明来源、冲突和未知'],['2  教师分析','生成有引用的草稿 → 教师修订 → 确认分析版本'],['3  转为教学','选课程目标 → 生成任务与量规 → 审核并导入课堂']];
rows.forEach((r,i)=>{const y=170+i*136;text(s,r[0],70,y,1130,50,32,C.teal,true);text(s,r[1],70,y+57,1130,64,27);});
text(s,'教师可只保留分析；确认分析不会自动向学生发布任务',70,617,1130,42,25,C.muted);
}
// 10 数据权限
{
const s=page('开发底线：版本、权限和学习证据', '当前scenario整体返回学生，不适合直接添加教师分析和未来材料。建议新增课程任务、材料授权、个人作答版本、小组成果、评价等结构；具体命名在数据设计阶段确定。所有角色限制需覆盖接口、附件、检索、AI上下文和导出。旧课堂不拆造题级历史；AI提示基于当前已开放材料。');
table(s,[['对象','需要保存什么','必须防止什么'],['案例与任务','案例包、题目、量规的版本','新包覆盖已经开课的内容'],['阶段材料','开放范围与当时材料快照','学生提前看到答案或后续结局'],['个人作答','初稿、辅导、修订及其理由','用新材料倒改旧判断'],['小组与评价','成员贡献、证据、教师发布记录','组长作业代替全员独立作答']],[230,485,425],{height:385,fontSize:24});
text(s,'资料过滤在服务端完成，并覆盖AI上下文、附件和导出',70,590,1130,55,28,C.teal,true);
}
// 11 阶段责任
{
const s=page('阶段交付与验收', 'M1交换约定稳定后，M2与M3可以并行。M2完成即可进行课程主线试课，M3完成后追加特殊案例流程验证，避免等待上游拖慢试课。正式开课需按实际班级人数、网络与设备条件验证。开发工期取决于人员投入、课程材料与部署条件，当前不承诺固定日历日期。');
table(s,[['阶段','牵头与交付','通过条件'],['M1 样板课','教师＋开发：教案、样例包与量规','每题的能力、产物、评价对应'],['M2 课堂主线','课堂开发：发布、作答、反馈、导出','手工审定案例完整走通'],['M3 特殊案例','上游开发＋教师／审核：分析与教学包','事实可查、分析可改、任务可用'],['M4 试课修正','任课教师＋技术支持：问题与复核记录','阻断问题解决，教师可再次开课']],[240,535,365],{height:390,fontSize:23});
text(s,'M2通过即可试课；M3随后补测。工期在人员与教学材料明确后估算',70,598,1130,65,25,C.muted);
}
// 12 下一步
{
const s=page('下一步工作安排', '建议按职责落实，具体人员尚未确定。先选首门课程、学生基础、课时与班级规模，并准备一个已审定案例。开发负责人完成字段与接口约定、变更清单、旧数据兼容和回退设计，再估算工期。之后做课堂最短可用流程。特殊案例资源具备时可并行；试课后再做名册、课程模板及规模复用，OCR、复杂仿真及教务对接按需求扩展。');
text(s,'立即开展',70,167,520,55,34,C.teal,true);
text(s,'任课教师：选一堂样板课\n共同整理：案例、任务与量规\n开发人员：字段、接口、迁移方案\n共同走查：发布—作答—反馈',70,247,535,260,27);
text(s,'随后推进',675,167,530,55,34,C.teal,true);
text(s,'特殊案例分析与教学转换\n目标班级真实试课与修正\n名册复用、课程模板、案例共建\n依需求扩展课件与专业仿真',675,247,535,260,27);
text(s,'近期交付：一份可开发的样板课任务包 + 一条可试用的课堂流程',70,585,1130,70,28,C.ink,true);
}

const candidatePath=path.join(buildDir,`candidate-${revision}.pptx`);
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);
const result=await finalizePresentation({workspaceDir,candidatePath,finalPath,
 pythonExecutable:RUNTIME_PYTHON,
 integrityValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_package_integrity.py'),
 layoutValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-heading-fit',...tableOwners.flatMap(n=>['--require-native-table-slide',String(n)])],
 requiredNativeTableOwnerSlides:tableOwners,requiredNativeChartOwnerSlides:[],
 fontPolicy:{basis:'design',families:[FONT]},verifyArtifactToolImport:true,
 receiptPath:path.join(buildDir,`validation-${revision}.json`)
});
console.log(JSON.stringify({finalPath,slides:presentation.slides.items.length,result}));
const renderDir=path.join(buildDir,`render-${revision}`); await fs.mkdir(renderDir,{recursive:true});
for(let i=0;i<presentation.slides.items.length;i++){
  const blob=await presentation.export({slide:presentation.slides.items[i],format:'png',scale:1});
  await fs.writeFile(path.join(renderDir,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await blob.arrayBuffer()));
}
console.log(JSON.stringify({renderDir}));
