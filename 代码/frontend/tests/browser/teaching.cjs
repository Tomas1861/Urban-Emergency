// Isolated database + model substitute; never writes production classroom data.
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright')
const {spawn}=require('node:child_process'),{mkdtempSync,rmSync}=require('node:fs'),{tmpdir}=require('node:os')
const path=require('node:path'),assert=require('node:assert/strict')
const password='isolated-classroom-password'
const png=Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aHfkAAAAASUVORK5CYII=','base64')
async function main(){
 const dir=mkdtempSync(path.join(tmpdir(),'fuxing-teaching-')),port=20000+Math.floor(Math.random()*1000),api='http://127.0.0.1:'+port,ui='http://127.0.0.1:5173'
 const backend=path.resolve(__dirname,'../../../backend')
 const server=spawn((process.env.BACKEND_PYTHON||path.join(backend,require('node:fs').existsSync(path.join(backend,'.venv-local/bin/python'))?'.venv-local/bin/python':'.venv/bin/python')),['-c',`import json, uvicorn
from app.services.llm_service import LLMService
LLMService.complete=lambda self,prompt: json.dumps(dict(observations=['排水条件待核实'],questions=['证据是否覆盖通道？'],suggestions=['补充证据，保留未知'],source_ids=['scenario','initial']) if '教学辅导Agent' in prompt else dict(title='模拟巡查的证据覆盖',content='先取得全景，再核查细节。',scope='仅用于课堂模拟，不代表现场结论。'))
uvicorn.run('app.main:app',host='127.0.0.1',port=${port})`],{cwd:backend,env:{...process.env,DATABASE_URL:'sqlite:///'+path.join(dir,'test.db'),STORAGE_DIR:path.join(dir,'storage')},stdio:'ignore'})
 let browser
 try{
  for(let n=0;n<100;n++){try{if((await fetch(api+'/api/health')).ok)break}catch{}await new Promise(r=>setTimeout(r,100))}
  browser=await chromium.launch({channel:'chrome',headless:true});const errors=[]
  async function context(mobile=false){const c=await browser.newContext({viewport:mobile?{width:390,height:844}:{width:1440,height:1000}})
   await c.route(/^http:\/\/127\.0\.0\.1:(8000|8001|5173)\/api\//,async route=>{try{const response=await route.fetch({url:route.request().url().replace(/^http:\/\/127\.0\.0\.1:(8000|8001|5173)/,api),timeout:180000});await route.fulfill({response})}catch{}})
   const p=await c.newPage();p.on('pageerror',e=>{if(!/WebGL context/.test(e.message))errors.push(e.message)});return {c,p}}
  async function call(x,method,url,data){const r=await x.c.request.fetch(api+url,{method,data});assert.ok(r.ok(),await r.text());return (await r.json()).data}
  async function login(name,mobile=false){const x=await context(mobile);await x.p.goto(ui+'/login');await x.p.getByLabel('账号',{exact:true}).fill(name);await x.p.getByLabel('密码',{exact:true}).fill(password);await x.p.getByRole('button',{name:'登录工作台 →'}).click();await x.p.waitForURL('**/teaching');return x}
  const admin=await context();await call(admin,'POST','/api/auth/setup',{username:'admin',password});await call(admin,'POST','/api/teaching/teachers',{username:'teacher',password})
  const t=await login('teacher');await t.p.goto(ui+'/showcase/activities?view=teaching');await t.p.getByLabel('课堂／小组名称').fill('第一组 · 多人教学浏览器验收');await t.p.getByRole('button',{name:'创建教学活动',exact:true}).click()
  await t.p.getByRole('heading',{name:'岗位与学生账号',exact:true}).waitFor();const id=new URL(t.p.url()).searchParams.get('class'),base='/api/teaching/'+id
  const seats=['dispatch','plan_review','security','cleaning','acceptance','knowledge']
  for(const [i,seat] of seats.entries()){
   await t.p.getByLabel('岗位',{exact:true}).selectOption(seat);await t.p.getByLabel('学生姓名／学号').fill('学生'+(i+1));await t.p.getByLabel('登录账号',{exact:true}).fill('student_'+seat);await t.p.getByLabel('初始密码',{exact:true}).fill(password);await t.p.getByRole('button',{name:'创建并关联学生'}).click();await t.p.getByText('学生'+(i+1)+' · student_'+seat,{exact:true}).waitFor()
  }
  await t.p.getByLabel('资料缺失',{exact:true}).check();await t.p.getByLabel('信息冲突',{exact:true}).check();
  await t.p.getByLabel('学习目标（每行一项）').fill('核查模拟证据与未知\n分析小智建议的适用边界\n说明岗位行动和修改理由');await t.p.getByRole('button',{name:'保存教学设置',exact:true}).click();await t.p.waitForTimeout(500);assert.equal((await call(t,'GET',base)).scenario.teaching.objectives.length,3);
  await t.p.getByRole('button',{name:'发布模拟情境',exact:true}).click();await t.p.locator('.class-selector .cs-state').getByText('分岗实践中',{exact:true}).waitFor()
  await t.p.getByLabel('控制原因',{exact:true}).fill('教师暂停课堂补充模拟现场信息');await t.p.getByRole('button',{name:'暂停演练',exact:true}).click();await t.p.getByText('已暂停 · 只读',{exact:true}).waitFor();
  await t.p.getByLabel('事件变化标题',{exact:true}).fill('模拟通道条件变化');await t.p.getByLabel('新的模拟信息与待判断问题',{exact:true}).fill('模拟东侧通道积水线索增加，请核查证据后确定替代路线');await t.p.getByRole('button',{name:'发布情境变化',exact:true}).click();await t.p.getByText('模拟通道条件变化',{exact:true}).waitFor();await t.p.getByRole('button',{name:'继续演练',exact:true}).click();await t.p.locator('.class-selector .cs-state').getByText('分岗实践中',{exact:true}).waitFor();
  const detail=await call(t,'GET',base),a=detail.activity_id,students={}
  await t.p.screenshot({path:'/tmp/fuxing-teaching-published.png',fullPage:true})
  for(const seat of seats){const x=await login('student_'+seat,seat==='security');students[seat]=x;await x.p.getByLabel('选择课堂',{exact:true}).selectOption(id);await x.p.getByLabel('01 独立判断',{exact:true}).fill('本岗位先区分模拟事实与未知，再核对证据，明确升级报告条件。');await x.p.getByRole('button',{name:'提交并锁定独立初稿',exact:true}).click();await x.p.getByRole('button',{name:'获取本岗位的小智建议',exact:true}).click();await x.p.getByText('模型建议，待学生核查；不代表审核、验收或教师评分。',{exact:true}).waitFor();await x.p.getByLabel('最终判断与岗位成果',{exact:true}).fill('根据模拟资料补充核查通道，形成有依据的岗位行动和交接要求。');await x.p.getByLabel('修改、采纳或否决理由',{exact:true}).fill('采纳补充证据建议，尚不能确定安全，等待独立核验。');await x.p.getByRole('button',{name:'保存修订成果与理由',exact:true}).click();await x.p.getByText('查看已提交成果 · 版本 3',{exact:true}).waitFor();await x.p.getByRole('button',{name:'进入我的岗位'}).click();await x.p.waitForURL('**/workbench/**');await x.p.getByRole('link',{name:'返回课堂'}).waitFor()}
  await students.security.p.screenshot({path:'/tmp/fuxing-learning-mobile.png',fullPage:true});assert.ok(await students.security.p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  const d=students.dispatch,r=students.plan_review,accept=students.acceptance,k=students.knowledge
  // API fixtures for material verification and draft; approvals and all task work below use UI.
  const dispatchId=(await call(d,'GET','/api/auth/me')).id,q='/api/activities/'+a+'/quality'
  for(let c of (await call(d,'GET',q)).checks){c=await call(d,'POST',q+'/checks/'+c.id,{action:'assign',revision:c.revision,owner_id:dispatchId,note:'课堂核实分工'});c=await call(d,'POST',q+'/checks/'+c.id,{action:'submit',revision:c.revision,valid_until:'2099-01-01T00:00:00Z',note:'模拟核查证据，不代表实际活动核实'});await call(r,'POST',q+'/checks/'+c.id,{action:'verify',revision:c.revision,note:'独立核对模拟材料'})}
  const draft={name:'模拟预案',personnel:[{role:'保安'}],risks:[{name:'积水待核实'}]}
  await call(d,'POST',`/api/activities/${a}/preparations`,{draft,source:JSON.stringify(draft),body:'教学风险报告：现场事实待核实',planBody:'教学预案：按岗巡查并留证'})
  await d.p.getByRole('button',{name:'刷新待办'}).click();await d.p.getByRole('button',{name:'提交审核',exact:true}).click();await d.p.getByText('方案已送至审核台。',{exact:true}).waitFor()
  await r.p.getByRole('button',{name:'刷新待办'}).click();await r.p.getByLabel('已核对事实、条件性推测、建议措施和两份文档；关键缺项已完成补证').check();await r.p.getByLabel('审核意见',{exact:true}).fill('课堂核查：模拟事实及未知项区分明确，批准教学使用。');await r.p.getByRole('button',{name:'批准当前版本',exact:true}).click();await r.p.getByText('方案审核结果已记录。',{exact:true}).waitFor()
  const approved=(await call(d,'GET',`/api/activities/${a}/preparations`))[0]
  for(const seat of ['security','cleaning']){
   const x=students[seat],uid=(await call(x,'GET','/api/auth/me')).id,title='模拟任务 '+seat
   await d.p.getByRole('button',{name:'刷新待办'}).click();await d.p.getByLabel(/依据事前方案/).selectOption(approved.id);await d.p.getByLabel('任务名称',{exact:true}).fill(title);await d.p.getByLabel('执行人员',{exact:true}).selectOption(uid);await d.p.getByLabel('SOP 操作步骤（每行一步）',{exact:true}).fill('核对模拟现场材料');await d.p.getByLabel('验收标准',{exact:true}).fill('照片及模拟结果明确');await d.p.getByRole('button',{name:'确认分派',exact:true}).click();await d.p.getByText('任务已分派，执行人员登录即可查看。',{exact:true}).waitFor()
   await x.p.getByRole('button',{name:'刷新待办'}).click();await x.p.getByRole('button',{name:new RegExp(title)}).click();await x.p.getByRole('button',{name:'开始任务',exact:true}).click();await x.p.locator('.fx-drawer .fx-status').filter({hasText:'执行中'}).waitFor();await x.p.getByLabel('核对模拟现场材料',{exact:false}).check();await x.p.locator('input[type=file]').setInputFiles({name:'课堂模拟.png',mimeType:'image/png',buffer:png});await x.p.getByAltText('现场证据照片').waitFor();await x.p.getByLabel('结果、异常或处理意见',{exact:true}).fill('完成课堂模拟检查，附件为软件测试图片。');await x.p.getByRole('button',{name:'提交完成，等待验收'}).click();await x.p.locator('.fx-drawer .fx-status').filter({hasText:'待验收'}).waitFor()
   if(seat==='security'){assert.ok(await x.p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));await x.p.screenshot({path:'/tmp/fuxing-teaching-student-mobile.png',fullPage:true})}
   await accept.p.getByRole('button',{name:'刷新待办'}).click();await accept.p.getByRole('button',{name:new RegExp(title)}).click();await accept.p.getByLabel('结果、异常或处理意见',{exact:true}).fill('已独立核对模拟照片、步骤和结果。');await accept.p.getByRole('button',{name:'验收通过',exact:true}).click();await accept.p.locator('.fx-drawer .fx-status').filter({hasText:'已验收'}).waitFor();await accept.p.getByRole('button',{name:'关闭任务详情'}).click()
  }
  await k.p.getByRole('button',{name:'刷新待办'}).click()
  for(let i=0;i<2;i++){
   const candidate=k.p.locator('article.fx-review').filter({has:k.p.getByRole('button',{name:'审核发布',exact:true})}).first();await candidate.waitFor();await candidate.getByLabel('审核 / 撤回依据',{exact:true}).fill('来源与适用边界已核对，仅用于课堂模拟。');await candidate.getByRole('button',{name:'审核发布',exact:true}).click();await k.p.locator('.fx-review .fx-status[data-status=published]').nth(i).waitFor()
  }
  await t.p.getByRole('button',{name:'刷新课堂'}).click();await t.p.getByRole('button',{name:'冻结岗位成果，进入复盘'}).click();await t.p.getByRole('heading',{name:'教师评价与课堂复盘'}).waitFor()
  for(const seat of seats){const x=students[seat];await x.p.goto(ui+'/teaching?class='+id);await x.p.getByLabel('判断依据、对小智建议的核查、交接问题及改进').fill('根据材料履职并核查小智建议；下一轮加强交接证据和结果说明。');await x.p.getByRole('button',{name:'提交个人复盘',exact:true}).click();await x.p.getByText('个人复盘 ·',{exact:false}).waitFor();assert.equal(await x.p.getByRole('heading',{name:'我的教师评价',exact:true}).count(),0)}
  await t.p.getByRole('button',{name:'刷新课堂'}).click()
  for(const student of detail.roster){await t.p.getByLabel('选择学生',{exact:true}).selectOption(student.user_id);const record=t.p.locator('details').filter({hasText:'个人复盘'}).first();await record.locator('summary').click();await record.getByLabel('作为该学生评价依据').check();for(const label of ['事实与证据','判断与岗位履职','协作与交接','反思与改进'])await t.p.getByLabel(label,{exact:true}).fill('20');await t.p.getByLabel('评价意见',{exact:true}).fill('依据个人复盘与课堂行为核对评分，建议进一步补充交接理由。');await t.p.getByRole('button',{name:'保存学生评价'}).click();await t.p.getByText(student.student_name+' · 80 / 100',{exact:true}).waitFor()}
  await t.p.getByLabel('教师课堂总结').fill('本组完成六岗协作。下一轮细化证据覆盖、人工核查和交接说明。');await t.p.getByRole('button',{name:'完成复盘并发布个人评价'}).click();await t.p.getByText('已完成 · 成绩已发布',{exact:true}).waitFor();await t.p.screenshot({path:'/tmp/fuxing-teaching-completed.png',fullPage:true})
  const student=students.security;await student.p.getByRole('button',{name:'刷新课堂'}).click();await student.p.getByRole('heading',{name:'我的教师评价',exact:true}).waitFor();assert.equal((await call(student,'GET',base)).grades.length,1);assert.deepEqual(errors,[])
  await t.p.getByText('小智实际帮助 · 教师对照评价',{exact:true}).click();await t.p.getByRole('button',{name:'刷新对照成果',exact:true}).click();await t.p.getByLabel('对照学生',{exact:true}).selectOption(detail.roster[0].user_id);
  await t.p.getByLabel('建议中的错误（未发现请明确说明）',{exact:true}).fill('未发现明确错误');await t.p.getByLabel('遗漏问题（未发现请明确说明）',{exact:true}).fill('仍缺少替代路线细节');await t.p.getByLabel('必须交由人判断的边界',{exact:true}).fill('通道是否可用仍然需要人员现场核查');await t.p.getByLabel('评价理由与具体依据',{exact:true}).fill('建议保留了未知，但仍需进一步补充现场依据');await t.p.getByRole('button',{name:'保存本次对照评价与成果快照',exact:true}).click();await t.p.getByText('已有 1 份对照评价；重新评价会追加记录。',{exact:true}).waitFor();
  await t.p.getByText('再次练习与岗位轮换',{exact:true}).click();await t.p.getByLabel('本轮策略与预期改进',{exact:true}).fill('先收集完整证据，再比较替代路线与人员安排');await t.p.getByRole('button',{name:'创建关联下一轮',exact:true}).click();await t.p.waitForFunction(old=>new URL(location.href).searchParams.get('class')!==old,id);await t.p.getByText('与上一轮对照',{exact:true}).click();await t.p.getByRole('button',{name:'加载个人决策与结果对照',exact:true}).click();await t.p.getByText('岗位、练习熟悉程度、情境变化均可能影响结果；分数变化不等于AI的因果效果。',{exact:true}).waitFor();assert.deepEqual(errors,[])
  // Regression: late class A learning and an in-flight export must never land in class B.
  const nextId=new URL(t.p.url()).searchParams.get('class'),nextBase='/api/teaching/'+nextId
  let delaying=true,pending=[],downloads=[]
  t.p.on('download',x=>downloads.push(x))
  await t.c.route(url=>url.hostname==='127.0.0.1'&&url.pathname===base+'/learning',async route=>{
   const response=await route.fetch({url:api+base+'/learning'})
   if(delaying)await new Promise(resolve=>pending.push(resolve))
   await route.fulfill({response})
  })
  async function waitPending(min){for(let i=0;i<100&&pending.length<min;i++)await new Promise(r=>setTimeout(r,30));assert.ok(pending.length>=min,'delayed learning request reached fixture')}
  async function switchClass(target){const title=(await call(t,'GET','/api/teaching/'+target)).title;await t.p.getByLabel('选择课堂',{exact:true}).selectOption(target);await t.p.locator('section.fx-panel > h2').filter({hasText:title}).first().waitFor();await t.p.getByLabel('选择学生',{exact:true}).waitFor()}
  await switchClass(id);await waitPending(1)
  await t.p.getByLabel('选择学生',{exact:true}).selectOption(detail.roster[0].user_id)
  await t.p.getByRole('button',{name:'导出课堂记录',exact:true}).click();await waitPending(3)
  await switchClass(nextId);await t.p.getByLabel('选择学生',{exact:true}).selectOption(detail.roster[0].user_id)
  delaying=false;pending.splice(0).forEach(resolve=>resolve())
  await t.p.waitForFunction(()=>!document.querySelector('button')?.textContent.includes('正在导出'))
  await t.p.getByRole('button',{name:'导出课堂记录',exact:true}).waitFor()
  const panel=t.p.locator('section.fx-panel').filter({has:t.p.getByRole('heading',{name:'该学生的初稿、建议与修订成果',exact:true})})
  assert.equal(await panel.locator('article').count(),0);assert.equal(downloads.length,0)
  const downloadPromise=t.p.waitForEvent('download');await t.p.getByRole('button',{name:'导出课堂记录',exact:true}).click();const download=await downloadPromise
  const output=JSON.parse(require('node:fs').readFileSync(await download.path(),'utf8'));assert.equal(output.id,nextId);assert.deepEqual(output.learning,[])
  // A reasoned protective decision is a normal learning outcome, with six individual submissions.
  let current=await call(t,'GET',nextBase);await call(t,'POST',nextBase+'/control',{action:'publish',revision:current.revision})
  for(const seat of seats){const x=students[seat];let learned=await call(x,'POST',nextBase+'/learning/initial',{content:'新课堂现场依据仍不足，需要保持限制并补证'});learned=await call(x,'POST',nextBase+'/learning/advice',{revision:learned.revision});await call(x,'PUT',nextBase+'/learning/final',{revision:learned.revision,content:'本轮决定维持限制并报告信息缺口，等待有权人员核查',reason:'采纳补充证据建议，缺少现场依据时不认定安全'})}
  await t.p.getByRole('button',{name:'刷新课堂',exact:true}).click();await t.p.getByLabel('本次学习结论',{exact:true}).selectOption('hold')
  await t.p.getByLabel('教师确认理由',{exact:true}).fill('依据六岗判断，维持限制并继续补证，未完成的处置保留原状态')
  await t.p.getByText('选择课堂过程依据（已选 0 条）',{exact:true}).click()
  await t.p.locator('section.fx-panel').filter({has:t.p.getByRole('heading',{name:'确认学习结论，进入复盘',exact:true})}).getByRole('checkbox').first().check()
  await t.p.getByRole('button',{name:'冻结岗位成果，进入复盘',exact:true}).click();await t.p.getByRole('heading',{name:'已确认的学习结论',exact:true}).waitFor()
  current=await call(t,'GET',nextBase);assert.equal(current.status,'debrief');assert.equal(current.scenario.debrief_outcome.outcome,'hold');assert.ok(current.progress.some(g=>!g.done));assert.deepEqual(errors,[])
  await t.p.screenshot({path:'/tmp/fuxing-five-hold-desktop.png',fullPage:true})
  await t.p.setViewportSize({width:390,height:844});assert.ok(await t.p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));await t.p.screenshot({path:'/tmp/fuxing-five-hold-mobile.png',fullPage:true})
  console.log('PASS review fixes: delayed cross-class results discarded; switched export cancelled; class B export consistent; six-student protective outcome with teacher evidence, no false operational approvals.')
  console.log('PASS teaching: pause/resume + scenario injection + AI assessment + linked rotated next round + comparison; activity-center classroom settings + immutable initial judgment + model advice snapshot + reasoned revision + teacher evidence; teacher + six independent student browser sessions, account association, scenario release, preparation approval, two mobile/photo execution roles, independent acceptance, experience publication, personal reflection, evidence-linked teacher grades and private grade release. Draft/check setup used API fixtures; model substitute; no production writes.')
 }catch(e){if(browser)for(const c of browser.contexts())for(const p of c.pages())console.error('PAGE',p.url(),(await p.locator('body').innerText()).slice(-1500));throw e}
 finally{if(browser)await browser.close();server.kill('SIGTERM');if(server.exitCode===null)await new Promise(r=>server.once('exit',r));rmSync(dir,{recursive:true,force:true})}
}
main().catch(e=>{console.error(e);process.exitCode=1})
