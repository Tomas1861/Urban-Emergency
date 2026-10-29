// User-requested local code testing: isolated SQLite + shipped frontend build.
// No real model calls, live credentials, or writes to the deployed server.
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const {spawn}=require('node:child_process');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const out=__dirname,root=path.resolve(out,'../../..'),backend=path.join(root,'代码/backend');
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'fx-http-teaching-'));
const port=23100+Math.floor(Math.random()*700),api='http://127.0.0.1:'+port;
const insecure='http://classroom-test.invalid:'+port;
const password='synthetic-classroom-only';
const code=`import uvicorn
from pathlib import Path
from app.main import app
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
root=Path(${JSON.stringify(root)})/'代码'/'frontend'/'dist'
app.mount('/assets',StaticFiles(directory=root/'assets'),name='assets')
@app.get('/{rest:path}')
def frontend(rest:str):return FileResponse(root/'index.html')
uvicorn.run(app,host='127.0.0.1',port=${port})`;
const server=spawn(path.join(backend,'.venv-local/bin/python'),['-c',code],{cwd:backend,
 env:{...process.env,DATABASE_URL:'sqlite:///'+path.join(temp,'qa.db'),STORAGE_DIR:path.join(temp,'storage'),
  SETUP_ENABLED:'true',DEEPSEEK_API_KEY:'',KIMI_API_KEY:'',CLASSROOM_ORIGINS:api+','+insecure},stdio:['ignore','ignore','pipe']});
let browser,serverErrors='';server.stderr.on('data',d=>serverErrors+=d);
async function main(){
 try{
  let ready=false;
  for(let n=0;n<80;n++){try{if((await fetch(api+'/api/health')).ok){ready=true;break}}catch{}await new Promise(r=>setTimeout(r,100));}
  assert.ok(ready,serverErrors);
  browser=await chromium.launch({channel:'chrome',headless:true});
  const setup=await browser.newContext();
  let r=await setup.request.post(api+'/api/auth/setup',{data:{username:'qa_admin',password}});assert.equal(r.status(),200,await r.text());
  r=await setup.request.post(api+'/api/teaching/teachers',{data:{username:'qa_teacher',password}});assert.equal(r.status(),200,await r.text());
  const results=[];
  for(const [label,origin] of [['insecure_http',insecure],['trusted_loopback',api]]){
   const c=await browser.newContext({viewport:{width:1440,height:1000}});
   let posts=0;
   if(origin===insecure)await c.route(url=>url.hostname==='classroom-test.invalid',async route=>{
    const url=route.request().url().replace(insecure,api);
    const response=await route.fetch({url});await route.fulfill({response});
   });
   c.on('request',req=>{if(req.method()==='POST'&&req.url().endsWith('/api/teaching/batch'))posts++});
   const p=await c.newPage();
   await p.goto(origin+'/login');
   await p.getByLabel('账号',{exact:true}).fill('qa_teacher');
   await p.getByLabel('密码',{exact:true}).fill(password);
   await p.getByRole('button',{name:'登录工作台 →'}).click();
   await p.waitForURL('**/teaching');
   const security=await p.evaluate(()=>({secureContext:window.isSecureContext,randomUUID:typeof window.crypto?.randomUUID}));
   await p.getByLabel('课堂／小组名称').fill('【测试】'+label+'建课');
   await p.getByRole('button',{name:'创建教学活动',exact:true}).click();
   if(label==='insecure_http'){
    await p.getByRole('alert').filter({hasText:'创建未完成'}).waitFor();
    assert.equal(posts,0);assert.equal(security.secureContext,false);assert.equal(security.randomUUID,'undefined');
   }else{
    await p.getByRole('heading',{name:'岗位与学生账号',exact:true}).waitFor();
    assert.equal(posts,1);assert.equal(security.randomUUID,'function');
   }
   const message=label==='insecure_http'?await p.getByRole('alert').innerText():'已创建课堂，显示岗位与学生账号';
   const screenshot=path.join(out,label+'.png');
   await p.screenshot({path:screenshot,fullPage:true});
   results.push({label,security,create_requests:posts,message,screenshot:path.basename(screenshot)});
   await c.close();
  }
  // Six independent login sessions submit concurrently against the real temporary HTTP server.
  const teacher=await browser.newContext();
  let auth=await teacher.request.post(api+'/api/auth/login',{data:{username:'qa_teacher',password}});
  assert.equal(auth.status(),200,await auth.text());
  async function call(context,method,url,data){
   const response=await context.request.fetch(api+url,{method,data});
   return {status:response.status(),body:await response.json()};
  }
  const catalog=await call(teacher,'GET','/api/teaching');
  const id=catalog.body.data.sessions[0].id,base='/api/teaching/'+id;
  let detail=(await call(teacher,'GET',base)).body.data;
  let changed=await call(teacher,'PUT',base+'/configuration',{...detail.scenario.teaching,revision:detail.revision,independent_first:false});
  assert.equal(changed.status,200);
  const seats=['dispatch','plan_review','security','cleaning','acceptance','knowledge'],users=[];
  for(const [i,seat] of seats.entries()){
   detail=(await call(teacher,'GET',base)).body.data;
   const username='qa_'+seat;
   const added=await call(teacher,'POST',base+'/students',{username,password,seat,student_name:'测试学生'+(i+1),revision:detail.revision});
   assert.equal(added.status,200,JSON.stringify(added.body));
   users.push({seat,username,context:await browser.newContext()});
  }
  const logins=await Promise.all(users.map(u=>call(u.context,'POST','/api/auth/login',{username:u.username,password})));
  assert.deepEqual(logins.map(x=>x.status),[200,200,200,200,200,200]);
  detail=(await call(teacher,'GET',base)).body.data;
  assert.equal((await call(teacher,'POST',base+'/control',{action:'publish',revision:detail.revision})).status,200);
  const initial=await Promise.all(users.map((u,i)=>call(u.context,'POST',base+'/learning/initial',{content:'【并发测试】学生'+(i+1)+'独立核查情境、证据与岗位职责，列出待核实事项。'})));
  assert.deepEqual(initial.map(x=>x.status),[200,200,200,200,200,200]);
  const repeated=await call(users[0].context,'POST',base+'/learning/initial',{content:'【并发测试】尝试覆盖已经提交的独立初稿，应当被系统拒绝。'});
  assert.equal(repeated.status,409);
  const finals=await Promise.all(users.map((u,i)=>call(u.context,'PUT',base+'/learning/final',{revision:initial[i].body.data.revision,content:'【并发测试】学生'+(i+1)+'依据材料修订岗位行动并保留未知，等待独立核查。',reason:'【并发测试】未使用模型，自我检查后补充来源依据和交接要求。'})));
  assert.deepEqual(finals.map(x=>x.status),[200,200,200,200,200,200]);
  const visible=await Promise.all(users.map(u=>call(u.context,'GET',base+'/learning')));
  assert.ok(visible.every((x,i)=>x.status===200&&x.body.data.length===1&&x.body.data[0].id===initial[i].body.data.id));
  assert.ok(visible[0].body.data[0].initial.includes('学生1'));
  detail=(await call(teacher,'GET',base)).body.data;
  assert.equal((await call(teacher,'POST',base+'/control',{action:'pause',revision:detail.revision,summary:'【并发测试】教师暂停补充材料'})).status,200);
  const paused=await Promise.all(users.map(u=>call(u.context,'GET',base)));
  assert.ok(paused.every(x=>x.status===200&&x.body.data.status==='paused'));
  const denied=await Promise.all(users.map((u,i)=>call(u.context,'PUT',base+'/learning/final',{revision:finals[i].body.data.revision,content:'【并发测试】暂停期间再次尝试提交课堂成果，应当统一拒绝。',reason:'【并发测试】用于验证教师暂停控制在每一个学生会话生效。'})));
  assert.deepEqual(denied.map(x=>x.status),[403,403,403,403,403,403]);
  const teacherView=(await call(teacher,'GET',base+'/learning')).body.data;
  assert.equal(teacherView.length,6);
  const concurrent={student_sessions:6,parallel_login_status:logins.map(x=>x.status),parallel_initial_status:initial.map(x=>x.status),parallel_revision_status:finals.map(x=>x.status),duplicate_initial_status:repeated.status,personal_records_each:visible.map(x=>x.body.data.length),teacher_record_count:teacherView.length,all_students_saw_paused:paused.every(x=>x.body.data.status==='paused'),parallel_paused_revision_status:denied.map(x=>x.status),real_model_calls:0};
  fs.writeFileSync(path.join(out,'六学生并发结果.json'),JSON.stringify(concurrent,null,2));
  fs.writeFileSync(path.join(out,'公网HTTP建课复现结果.json'),JSON.stringify({date:'2026-10-29',scope:'local isolated browser reproduction using shipped frontend',live_server_writes:0,results},null,2));
  console.log(JSON.stringify({browser_reproduction:results,concurrent},null,2));
 }finally{
  if(browser)await browser.close();
  server.kill('SIGTERM');if(server.exitCode===null)await new Promise(r=>server.once('exit',r));
  fs.rmSync(temp,{recursive:true,force:true});
 }
}
main().catch(e=>{console.error(e);process.exitCode=1});
