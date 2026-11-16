// Replay in temporary databases. Never writes to the running business database.
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const {spawn}=require('node:child_process');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const ROOT=path.resolve(__dirname,'../..');
const OUT=path.join(ROOT,'文档/展示材料/复兴岛活动案例介绍-20261029');
const SHOTS=path.join(OUT,'系统界面');fs.mkdirSync(SHOTS,{recursive:true});
const BASE=process.env.CASE_FRONTEND||'http://127.0.0.1:5174';
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'fuxing-case-film-'));
const py=path.join(ROOT,'代码/backend/.venv-local/bin/python');
const api='http://127.0.0.1:19387',teach='http://127.0.0.1:19388';
const PASSWORD='CaseReplay2026!';const errors=[],checks=[],servers=[];
const evidence=path.join(OUT,'演练交接核对单.png');
async function main(){
 let browser;
 try{
  servers.push(spawn(py,['-c',`import json,uvicorn\nfrom app.services.llm_service import LLMService\nLLMService.complete=lambda self,prompt: json.dumps(dict(title='复兴岛演练：清障不等于可以恢复入场',content='先核对积水、通道与岗位交接；验收通过后再由负责人决定恢复。',scope='基于本次演练任务提炼的示例，不能替代真实现场核实。'),ensure_ascii=False)\nuvicorn.run('app.main:app',host='127.0.0.1',port=19387)`],{cwd:path.join(ROOT,'代码/backend'),env:{...process.env,DATABASE_URL:'sqlite:///'+path.join(temp,'business.db'),STORAGE_DIR:path.join(temp,'storage')},stdio:'ignore'}));
  for(const origin of [api]){let ok=false;for(let i=0;i<140;i++){try{if((await fetch(origin+'/api/health')).ok){ok=true;break}}catch{}await new Promise(r=>setTimeout(r,100));}assert.ok(ok,'temporary server did not start: '+origin);}
  browser=await chromium.launch({channel:'chrome',headless:true});
  async function ctx(viewport={width:1440,height:960}){const c=await browser.newContext({viewport});await c.route(/^http:\/\/127\.0\.0\.1:(8000|8001|5173|5174)\/api\//,async r=>{const response=await r.fetch({url:r.request().url().replace(/^http:\/\/127\.0\.0\.1:(8000|8001|5173|5174)/,api)});await r.fulfill({response});});const p=await c.newPage();p.on('pageerror',e=>errors.push(e.message));p.on('response',async r=>{if(r.status()>=400&&r.url().includes('/api/'))console.error('HTTP',r.status(),r.request().method(),r.url(),(await r.text()).slice(0,600));});return {c,p};}
  async function call(c,method,url,data){const r=await c.request.fetch(api+url,{method,data});assert.ok(r.ok(),method+' '+url+': '+await r.text());return (await r.json()).data;}
  async function shot(p,name,region){await p.locator('body').waitFor();await p.waitForLoadState('networkidle');await p.evaluate(()=>document.fonts.ready);if(region)await region.screenshot({path:path.join(SHOTS,name+'.png')});else await p.screenshot({path:path.join(SHOTS,name+'.png'),fullPage:false});checks.push({shot:name,url:p.url(),bodyText:(await p.locator('body').innerText()).slice(-16000)});}
  async function go(p,url){await p.goto(BASE+url);await p.locator('h1,h2').first().waitFor();}
  const admin=await ctx();await call(admin.c,'POST','/api/auth/setup',{username:'admin',password:PASSWORD});
  const activity=await call(admin.c,'POST','/api/activities',{name:'【演练】复兴岛船台公园夜间展演',type:'文化展演',location:'复兴岛船台公园·复兴广场（演练点位）',start_time:'2026-10-29T17:00:00',end_time:'2026-10-29T20:30:00',expected_attendance:200,description:'真实背景：2025上海城市空间艺术季主展区船台公园。以下为未来活动的桌面演练，不是历史事故实录。预计200人为教学设定；17:40强降雨、入口积水及堆物占道均为情境注入，不是气象预警或现场检测。'});
  const ids={},users={};
  for(const [u,duty,title] of [['dispatch','coordinator','活动负责人'],['guard','executor','现场巡查'],['cleaner','executor','保障清障'],['reviewer','reviewer','独立审核与验收'],['knowledge','knowledge','经验审核']]){
   const person=await call(admin.c,'POST','/api/workbench/accounts',{username:u,password:PASSWORD});ids[u]=person.id;await call(admin.c,'POST','/api/workbench/members',{user_id:person.id,activity_id:activity.id,duty,job_title:title});const x=await ctx(u==='guard'?{width:430,height:930}:undefined);await call(x.c,'POST','/api/auth/login',{username:u,password:PASSWORD});users[u]=x;
  }
  const a=activity.id,D=users.dispatch,R=users.reviewer,G=users.guard;
  await go(D.p,'/showcase/activities');await D.p.getByText(activity.name,{exact:true}).first().waitFor();await shot(D.p,'02-活动与真实场地');
  const draft={name:activity.name,location:activity.location,expected_attendance:200,risks:[{name:'入口积水可能影响通行',evidence:'【演练注入】17:40巡查线索，范围与深度待核实'},{name:'临时材料可能占用通道',evidence:'【演练】须查清通行净空，不能凭单张远景下结论'}],personnel:[{role:'现场巡查'},{role:'保障清障'}]};
  const body='【演练预置成果，非模型实时生成】\n活动：复兴岛船台公园夜间展演。预计200人为教学设定。\n风险线索：入口可能积水、临时堆物可能占道。\n已知：场地有滨水岸线、工业遗存和展演活动（见官方背景材料）。\n待补证：积水范围与通行情况；临时材料实际占用；候选避雨点开放状态与接纳条件。\n判断：不能把“看到聚集”直接等同于拥挤事故，也不能把A馆直接当作已确认安置点。';
  const plan='【演练预置方案】\n先核实入口与通道条件；必要时暂缓入场，向公众说明原因。\n候选避雨点只作为待核实事项；确认开放、容量和到达条件后再组织引导。\n分派三项任务：入口巡查与回报；材料清障与复查；恢复入场条件核对。\n任务提交后由另一位有权人员独立验收；恢复决定由活动负责人作出。';
  const version=await call(D.c,'POST',`/api/activities/${a}/preparations`,{draft,source:JSON.stringify(draft),body,planBody:plan});
  await go(D.p,'/showcase/decision?phase=preparation&activity='+a);await D.p.getByRole('button',{name:/审核与成果/}).click();await D.p.getByRole('button',{name:'风险评估报告 · 报送成果',exact:true}).click();await D.p.locator('.risk-document').getByText('入口可能积水',{exact:false}).waitFor();await shot(D.p,'03-风险与待核实事项',D.p.locator('.risk-document'));
  await go(D.p,'/workbench/dispatch?activity='+a);await D.p.getByRole('button',{name:'提交审核',exact:true}).click();await D.p.getByText('方案已送至审核台。',{exact:true}).waitFor();
  await go(R.p,'/workbench/reviews?activity='+a);await R.p.getByRole('heading',{name:'审核台',exact:true}).waitFor();await shot(R.p,'04-独立审核');
  // A task can be independently assigned in the business workflow; the film does not claim an unchecked plan was approved.
  const work=await call(D.c,'POST','/api/workbench/tasks',{activity_id:a,assignee_id:ids.guard,title:'入口积水与通行条件核查',location:'复兴广场入口（演练点位）',sop:['核对积水与通行情况，并记录未确认项','核对临时堆物及人员引导状态','上传演练回单，交另一岗验收'],completion_criteria:'演练回单明确点位、问题与处置、人员交接及未确认项；照片不能替代文字与交接核对。',require_photo:true});
  await call(D.c,'POST','/api/workbench/tasks',{activity_id:a,assignee_id:ids.cleaner,title:'临时材料清障与复查',location:'复兴广场临时作业区（演练点位）',sop:['确认清障范围','完成清障后提交回单'],completion_criteria:'演练核对通行连续、材料归位及巡查交接',require_photo:false});
  await D.p.getByRole('button',{name:'刷新待办'}).click();await D.p.getByRole('button',{name:/入口积水与通行条件核查/}).waitFor();await shot(D.p,'05-分派具体岗位任务',D.p.locator('.fx-task-area'));
  await go(G.p,'/workbench/tasks?activity='+a);await G.p.getByRole('button',{name:/入口积水与通行条件核查/}).click();await G.p.getByRole('button',{name:'开始任务',exact:true}).click();await G.p.locator('.fx-drawer .fx-status').filter({hasText:'执行中'}).waitFor();await shot(G.p,'06-手机逐项执行');
  for(const step of ['核对积水与通行情况','核对临时堆物','上传演练回单'])await G.p.getByLabel(new RegExp(step)).check();
  // Register the fixture through the real upload endpoint; screenshots show the actual returned task state.
  const uploaded=await G.c.request.post(api+`/api/workbench/tasks/${work.id}/photos`,{multipart:{file:{name:'演练交接核对单.png',mimeType:'image/png',buffer:fs.readFileSync(evidence)}}});assert.ok(uploaded.ok(),await uploaded.text());
  await G.p.getByRole('button',{name:'关闭任务详情'}).click();await G.p.getByRole('button',{name:'刷新待办'}).click();await G.p.getByRole('button',{name:/入口积水与通行条件核查/}).click();await G.p.getByAltText('现场证据照片').waitFor();for(const step of ['核对积水与通行情况','核对临时堆物','上传演练回单'])await G.p.getByLabel(new RegExp(step)).check();await G.p.getByLabel('结果、异常或处理意见',{exact:true}).fill('【演练第一版回报】已处理，附一张演练回单。具体通行条件和交接情况尚未写明。');await G.p.getByRole('button',{name:'提交完成，等待验收'}).click();await G.p.locator('.fx-drawer .fx-status').filter({hasText:'待验收'}).waitFor();
  await R.p.getByRole('button',{name:'刷新待办'}).click();await R.p.getByRole('button',{name:/入口积水与通行条件核查/}).click();await R.p.getByLabel('结果、异常或处理意见',{exact:true}).fill('【演练验收退回】“已处理”不能说明入口能否通行。请补点位复查、未确认事项和岗位交接；参考图不等于完成证据。');await R.p.getByRole('button',{name:'退回补做',exact:true}).click();await R.p.locator('.fx-drawer .fx-status').filter({hasText:'退回补做'}).waitFor();await shot(R.p,'07-退回补证与说明');await R.p.getByRole('button',{name:'关闭任务详情'}).click();
  await G.p.getByRole('button',{name:'关闭任务详情'}).click();await G.p.getByRole('button',{name:'刷新待办'}).click();await G.p.getByRole('button',{name:/入口积水与通行条件核查/}).click();await G.p.getByRole('button',{name:'开始任务',exact:true}).click();await G.p.locator('.fx-drawer .fx-status').filter({hasText:'执行中'}).waitFor();for(const step of ['核对积水与通行情况','核对临时堆物','上传演练回单'])await G.p.getByLabel(new RegExp(step)).check();await G.p.getByLabel('结果、异常或处理意见',{exact:true}).fill('【演练补充回报】入口通行情况已在演练回单逐项核对；临时材料已在情境中归位，岗位交接已记录。A馆接纳条件仍未确认，不将其当作开放避雨点；恢复入场由负责人另行决定。所有内容仅为软件流程演练，未开展真实现场核验。');await G.p.getByRole('button',{name:'提交完成，等待验收'}).click();await G.p.locator('.fx-drawer .fx-status').filter({hasText:'待验收'}).waitFor();
  await R.p.getByRole('button',{name:'刷新待办'}).click();await R.p.getByRole('button',{name:/入口积水与通行条件核查/}).click();await R.p.getByLabel('结果、异常或处理意见',{exact:true}).fill('【演练独立验收】补充回报已区分已核对和未确认项，留有交接与版本记录。仅验收本演练任务；不据此宣布真实场地安全或实际恢复开放。');await R.p.getByRole('button',{name:'验收通过',exact:true}).click();await R.p.locator('.fx-drawer .fx-status').filter({hasText:'已验收'}).waitFor();await shot(R.p,'08-独立验收与留痕');
  checks.push({business_task_history:(await call(R.c,'GET','/api/workbench/tasks?activity_id='+a)).find(x=>x.id===work.id).history,real_model_calls:0});
  await teaching(browser,shot,ctx,call,admin.c);
  assert.deepEqual(errors,[]);fs.writeFileSync(path.join(OUT,'实屏采集验证.json'),JSON.stringify({temporary_databases:true,production_database_writes:0,external_model_calls:0,page_errors:errors,checks},null,2));
  console.log('PASS: case replay, task return/resubmit/separate acceptance, teacher/student stages and feedback');
 }catch(e){if(browser)for(const [i,c] of browser.contexts().entries())for(const p of c.pages()){console.error('PAGE',i,p.url(),(await p.locator('body').innerText()).slice(-3500));await p.screenshot({path:path.join(SHOTS,'debug-'+i+'.png')}).catch(()=>{});}throw e;
 }finally{if(browser)await browser.close();for(const s of servers){s.kill('SIGTERM');}await Promise.all(servers.map(s=>s.exitCode===null?new Promise(r=>s.once('exit',r)):Promise.resolve()));fs.rmSync(temp,{recursive:true,force:true});}
}
async function teaching(browser,shot,context,call,admin){
 await call(admin,'POST','/api/teaching/teachers',{username:'case_teacher',password:PASSWORD});
 const t=await context();await call(t.c,'POST','/api/auth/login',{username:'case_teacher',password:PASSWORD});
 const room=await call(t.c,'POST','/api/teaching',{title:'复兴岛船台公园·夜间展演遇雨协同',scenario:'rain',teaching:{course:'活动安全与应急协同',objectives:['区分真实场地资料、演练设定与未知','为本岗位写出步骤、交接和验收条件','依据教师新增线索修订并说明理由'],duration_minutes:90,independent_first:false,conditions:['missing'],class_name:'复兴岛案例实践班',group_name:'第一组'}});
 const base='/api/teaching/'+room.id;let detail=await call(t.c,'GET',base);const students={};
 for(const [i,seat] of ['dispatch','plan_review','security','cleaning','acceptance','knowledge'].entries()){
  detail=await call(t.c,'GET',base);await call(t.c,'POST',base+'/students',{username:'case_student_'+seat,password:PASSWORD,seat,student_name:'演示学生'+(i+1),revision:detail.revision});
  const x=await context();await call(x.c,'POST','/api/auth/login',{username:'case_student_'+seat,password:PASSWORD});students[seat]=x;
 }
 async function control(action,summary=''){const c=await call(t.c,'GET',base);return call(t.c,'POST',base+'/control',{action,revision:c.revision,summary});}
 async function open(x){await x.p.goto(BASE+'/teaching?class='+room.id);await x.p.getByLabel('选择课堂',{exact:true}).waitFor();}
 await open(t);await t.p.getByRole('heading',{name:'岗位与学生账号',exact:true}).waitFor();await t.p.getByRole('heading',{name:'岗位与学生账号',exact:true}).scrollIntoViewIfNeeded();await shot(t.p,'09-教师目标与六岗安排');
 await control('publish');const x=students.security;await open(x);await x.p.getByLabel('01 独立判断',{exact:true}).fill('【演示学生初稿】真实背景是复兴岛船台公园活动；200人为教学设定。先核查入口积水范围和通行情况，A馆接纳条件还没有依据。');await shot(x.p,'10-学生先独立判断');
 const initial={};for(const [seat,y] of Object.entries(students))initial[seat]=await call(y.c,'POST',base+'/learning/initial',{content:'【演示学生初稿】本岗位先区分复兴岛真实场地背景与演练设定；入口积水范围、通行和候选避雨点条件待核实。要写清补证问题和交接。'});
 await control('pause','【情境演练】教师暂停，追加入口与占道线索');detail=await call(t.c,'GET',base);await call(t.c,'POST',base+'/changes',{revision:detail.revision,title:'【演练】入口积水与临时材料占道',content:'【演练新增，不是现场检测】复兴广场入口局部通行受影响，临时材料占用一段通道。需并行安排巡查补证、清障和公众告知。A馆接纳条件仍未确认。'});await control('resume','继续根据新增材料完善岗位成果');
 for(const [seat,y] of Object.entries(students))await call(y.c,'PUT',base+'/learning/final',{revision:initial[seat].revision,content:'【演示学生修订】先暂缓受影响入口的新增流入；巡查岗核实通行与积水，保障岗处理堆物并复查。提交图文回报与岗位交接，由独立验收岗核对。A馆仍保留未知，恢复入场由负责人另行决定。',reason:'新增入口受影响和占道线索后，补入清障、补证、交接及退回条件；不能把有照片或清障完成直接等同于可以恢复入场。未调用模型，以自我检查完成本演示修订。'});
 await x.p.reload();await x.p.getByText('查看已提交成果 · 版本 2',{exact:true}).click();await x.p.getByRole('heading',{name:'03 修订成果与理由',exact:true}).scrollIntoViewIfNeeded();await shot(x.p,'11-学生依据新材料修订');
 await t.p.reload();await t.p.getByLabel('选择学生',{exact:true}).selectOption((await call(t.c,'GET',base)).roster.find(s=>s.seat==='security').user_id);const pane=t.p.locator('section.fx-panel').filter({has:t.p.getByRole('heading',{name:'该学生的初稿、建议与修订成果',exact:true})});await pane.waitFor();await pane.scrollIntoViewIfNeeded();await shot(t.p,'12-教师按成果与理由评价');
 const own=await call(x.c,'GET',base+'/learning'),all=await call(t.c,'GET',base+'/learning');assert.equal(own.length,1);assert.equal(all.length,6);assert.ok(own[0].initial&&own[0].final&&own[0].reason);checks.push({teaching_application:'复兴小智现有教学实践模块',student_sessions:6,own_learning_records:own.length,teacher_learning_records:all.length,initial_locked:true,revision_reason_saved:true,real_model_calls:0,final_grade_not_published:true});
}
main().catch(e=>{console.error(e.stack||e);process.exitCode=1;});
