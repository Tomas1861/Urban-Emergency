// 多设备课堂实测：一名教师 + 六名学生同时在不同设备上课，测并发、同步延迟与真实模型响应。
// 只对独立的预演实例运行（例如服务器上的生产库副本），不要指向正式站点。
// 环境变量：
//   MD_UI             前端地址，建议用局域网 IP（非 localhost，才能复现 HTTP 非安全上下文）
//   MD_TEACHER        预先建好的教师账号
//   MD_PASSWORD_FILE  教师密码文件（学生账号也用这个密码创建）
//   MD_OUT            结果目录（截图与 result.json）
const {chromium,devices}=require(process.env.PLAYWRIGHT_MODULE||'playwright')
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const ui=process.env.MD_UI,teacher=process.env.MD_TEACHER,password=fs.readFileSync(process.env.MD_PASSWORD_FILE,'utf8').trim()
const out=process.env.MD_OUT||fs.mkdtempSync('/tmp/fuxing-md-');fs.mkdirSync(out,{recursive:true})
const stamp=new Date().toISOString().slice(5,16).replace(/[-T:]/g,'')
const seats=[
 ['dispatch','iPhone 13'],['plan_review','Pixel 7'],['security','Galaxy S9+'],
 ['cleaning','iPad (gen 7)'],['acceptance',null],['knowledge','iPhone SE']]
const result={ui,started:new Date().toISOString(),devices:{},timings:{},advice:{},sync:{},overflow:{},errors:[]}
const t0=()=>performance.now(),ms=a=>Math.round(performance.now()-a)
async function timed(name,fn){const a=t0();try{return await fn()}finally{result.timings[name]=ms(a)}}
async function main(){
 const browser=await chromium.launch({channel:'chrome',headless:true})
 async function open(device,label){
  const opt=device?{...devices[device]}:{viewport:{width:1366,height:768}};delete opt.defaultBrowserType
  const c=await browser.newContext(opt),p=await c.newPage()
  p.on('pageerror',e=>{if(!/WebGL context/.test(e.message))result.errors.push(label+': '+e.message)})
  result.devices[label]=device||'笔记本 1366×768';return {c,p,label}
 }
 async function login(x,name){await x.p.goto(ui+'/login');await x.p.getByLabel('账号',{exact:true}).fill(name);await x.p.getByLabel('密码',{exact:true}).fill(password);await x.p.getByRole('button',{name:'登录工作台 →'}).click();await x.p.waitForURL('**/teaching',{timeout:60000})}
 async function api(x,method,url,data){const r=await x.c.request.fetch(ui+url,{method,data});assert.ok(r.ok(),url+' '+r.status()+' '+(await r.text()).slice(0,200));return (await r.json()).data}
 const shot=(x,name)=>x.p.screenshot({path:path.join(out,name+'.png'),fullPage:true})
 const tc=await browser.newContext({viewport:{width:1440,height:900}}),tp=await tc.newPage();tp.on('pageerror',e=>{if(!/WebGL context/.test(e.message))result.errors.push('教师: '+e.message)})
 const T={c:tc,p:tp,label:'教师'};result.devices['教师']='台式机 1440×900'
 try{
  await timed('教师登录',()=>login(T,teacher))
  await T.p.goto(ui+'/showcase/activities?view=teaching');await T.p.getByLabel('课堂／小组名称').fill('多设备实测 '+stamp)
  await timed('创建课堂',async()=>{await T.p.getByRole('button',{name:'创建教学活动',exact:true}).click();await T.p.getByRole('heading',{name:'岗位与学生账号',exact:true}).waitFor()})
  const id=new URL(T.p.url()).searchParams.get('class'),base='/api/teaching/'+id;result.class_id=id
  await timed('创建六个学生账号',async()=>{for(const [i,[seat]] of seats.entries()){
   await T.p.getByLabel('岗位',{exact:true}).selectOption(seat);await T.p.getByLabel('学生姓名／学号').fill('实测学生'+(i+1));await T.p.getByLabel('登录账号',{exact:true}).fill(`md_${stamp}_${seat}`);await T.p.getByLabel('初始密码',{exact:true}).fill(password);await T.p.getByRole('button',{name:'创建并关联学生'}).click();await T.p.getByText(`实测学生${i+1} · md_${stamp}_${seat}`,{exact:true}).waitFor()}})
  await T.p.getByRole('button',{name:'保存教学设置',exact:true}).click();await T.p.waitForTimeout(500)
  await timed('发布情境',async()=>{await T.p.getByRole('button',{name:'发布模拟情境',exact:true}).click();await T.p.locator('.class-selector .cs-state').getByText('分岗实践中',{exact:true}).waitFor()})
  const S={};for(const [seat,device] of seats)S[seat]=await open(device,seat)
  await timed('六人同时登录并进入课堂',()=>Promise.all(seats.map(async([seat])=>{const x=S[seat];await login(x,`md_${stamp}_${seat}`);await x.p.getByLabel('选择课堂',{exact:true}).selectOption(id);await x.p.getByLabel('01 独立判断',{exact:true}).waitFor()})))
  await timed('六人同时提交独立初稿',()=>Promise.all(seats.map(async([seat])=>{const x=S[seat];await x.p.getByLabel('01 独立判断',{exact:true}).fill(`${seat}：现场排水与通行条件尚未核实，先区分已知事实和待核实信息，再确定本岗位行动和升级条件。`);await x.p.getByRole('button',{name:'提交并锁定独立初稿',exact:true}).click();await x.p.getByRole('button',{name:'获取本岗位的小智建议',exact:true}).waitFor()})))
  await timed('六人同时请求小智建议',()=>Promise.all(seats.map(async([seat])=>{const x=S[seat],a=t0()
   await x.p.getByRole('button',{name:'获取本岗位的小智建议',exact:true}).click()
   const okText=x.p.getByText('模型建议，待学生核查；不代表审核、验收或教师评分。',{exact:true}),failText=x.p.getByText('小智暂时不可用，已记录',{exact:false})
   await Promise.race([okText.waitFor({timeout:240000}),failText.waitFor({timeout:240000})]).catch(()=>{})
   result.advice[seat]={ms:ms(a),ok:await okText.isVisible(),unavailable:await failText.isVisible()}})))
  for(const [seat] of seats)await shot(S[seat],'学生-'+seat+'-建议')
  const learning=await api(T,'GET',base+'/learning');result.teacher_sees={records:learning.length,with_advice:learning.filter(r=>r.advice?.content).length,advice_unavailable:learning.filter(r=>r.advice_unavailable).length}
  await T.p.getByRole('button',{name:'刷新课堂'}).click().catch(()=>{});await shot(T,'教师-学生提交后')
  // 教师暂停 + 发布情境变化，测学生端不刷新时多久看到
  await T.p.getByLabel('控制原因',{exact:true}).fill('多设备实测：发布情境变化');await T.p.getByRole('button',{name:'暂停演练',exact:true}).click();await T.p.getByText('已暂停 · 只读',{exact:true}).waitFor()
  const title='实测情境变化 '+stamp
  await T.p.getByLabel('事件变化标题',{exact:true}).fill(title);await T.p.getByLabel('新的模拟信息与待判断问题',{exact:true}).fill('东侧通道新增积水线索，请核查后调整本岗位行动。')
  const published=t0();await T.p.getByRole('button',{name:'发布情境变化',exact:true}).click();await T.p.getByText(title,{exact:true}).waitFor()
  await Promise.all(seats.map(async([seat])=>{const x=S[seat];try{await x.p.getByText('新增情境：'+title,{exact:true}).waitFor({timeout:90000});result.sync[seat]=ms(published)}catch{result.sync[seat]='90 秒内未自动出现'}}))
  await T.p.getByRole('button',{name:'继续演练',exact:true}).click();await T.p.locator('.class-selector .cs-state').getByText('分岗实践中',{exact:true}).waitFor()
  await Promise.all(seats.map(async([seat])=>{const x=S[seat];await x.p.getByLabel('最终判断与岗位成果',{exact:true}).waitFor({timeout:60000}).catch(async()=>{await x.p.getByRole('button',{name:'刷新学习记录'}).click();await x.p.getByLabel('最终判断与岗位成果',{exact:true}).waitFor()})}))
  await timed('六人同时提交修订成果',()=>Promise.all(seats.map(async([seat])=>{const x=S[seat]
   await x.p.getByLabel('最终判断与岗位成果',{exact:true}).fill('结合新增积水线索，东侧通道改为待核实，安排替代路线并明确交接。')
   await x.p.getByLabel('修改、采纳或否决理由',{exact:true}).fill('采纳补证建议；现场条件尚未核实，不直接下安全结论。')
   await x.p.getByRole('button',{name:'保存修订成果与理由',exact:true}).click();await x.p.getByText(/查看已提交成果 · 版本/).waitFor()})))
  for(const [seat] of seats){const x=S[seat];result.overflow[seat]=await x.p.evaluate(()=>document.documentElement.scrollWidth-innerWidth);await shot(x,'学生-'+seat+'-完成')}
  const final=await api(T,'GET',base+'/learning');result.teacher_sees_final={records:final.length,with_final:final.filter(r=>r.final).length}
  await T.p.getByRole('button',{name:'刷新课堂'}).click().catch(()=>{});await shot(T,'教师-修订后')
  assert.equal(final.filter(r=>r.final).length,6)
  result.passed=result.errors.length===0&&Object.values(result.overflow).every(v=>v<=2)
 }catch(e){result.failure=e.message.slice(0,800);result.passed=false;for(const c of browser.contexts())for(const pg of c.pages())await pg.screenshot({path:path.join(out,'失败-'+Math.random().toString(36).slice(2,6)+'.png'),fullPage:true}).catch(()=>{});result.failure_page=(await T.p.locator('body').innerText().catch(()=>'')).slice(0,1500);throw e}
 finally{result.finished=new Date().toISOString();fs.writeFileSync(path.join(out,'result.json'),JSON.stringify(result,null,2));await browser.close();console.log(JSON.stringify(result,null,2))}
}
main().catch(e=>{console.error(e.message);process.exitCode=1})
