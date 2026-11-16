// Isolated browser checks for cached data and session transport errors.
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright')
const {spawn}=require('node:child_process'),{mkdtempSync,rmSync}=require('node:fs')
const path=require('node:path'),assert=require('node:assert/strict'),{tmpdir}=require('node:os')
async function main(){
 const dir=mkdtempSync(path.join(tmpdir(),'fuxing-hardening-')),port=22000+Math.floor(Math.random()*900),api='http://127.0.0.1:'+port,ui='http://127.0.0.1:5173',backend=path.resolve(__dirname,'../../../backend')
 const server=spawn((process.env.BACKEND_PYTHON||path.join(backend,require('node:fs').existsSync(path.join(backend,'.venv-local/bin/python'))?'.venv-local/bin/python':'.venv/bin/python')),['-m','uvicorn','app.main:app','--port',String(port)],{cwd:backend,env:{...process.env,DATABASE_URL:'sqlite:///'+path.join(dir,'db.sqlite'),STORAGE_DIR:path.join(dir,'storage')},stdio:'ignore'})
 let browser
 try{
  for(let i=0;i<100;i++){try{if((await fetch(api+'/api/health')).ok)break}catch{}await new Promise(r=>setTimeout(r,100))}
  browser=await chromium.launch({channel:'chrome',headless:true});const c=await browser.newContext(),p=await c.newPage(),errors=[];p.on('pageerror',e=>{if(!/WebGL context/.test(e.message))errors.push(e.message)})
  let failMe=false,failLogout=false
  await c.route(/^http:\/\/127\.0\.0\.1:(8000|5173)\/api\//,async route=>{
   const url=route.request().url()
   if(failMe&&url.endsWith('/api/auth/me'))return route.fulfill({status:503,contentType:'application/json',body:'{"message":"test outage"}'})
   if(failLogout&&url.endsWith('/api/auth/logout'))return route.abort('failed')
   const response=await route.fetch({url:url.replace(/^http:\/\/127\.0\.0\.1:(8000|5173)/,api)});await route.fulfill({response})
  })
  const setup=await c.request.post(api+'/api/auth/setup',{data:{username:'admin',password:'isolated-hardening-test'}});assert.ok(setup.ok())
  await p.goto(ui+'/showcase/overview');await p.waitForURL('**/showcase/overview')
  await p.evaluate(async()=>{const {state}=await import('/src/showcase/store.js');state.preActivity={contextKey:'REAL',draft:{phone:'PRIVATE-CACHE-MARKER'}};state.preparationDrafts={REAL:{body:'PRIVATE-CACHE-MARKER'}};await new Promise(r=>setTimeout(r,100))})
  assert.equal(await p.evaluate(()=>Object.keys(localStorage).some(k=>k.startsWith('fuxing-showcase-v1')&&localStorage[k].includes('PRIVATE-CACHE-MARKER'))),false)
  await p.evaluate(()=>localStorage.setItem('fuxing-showcase-v1:other-user',JSON.stringify({preActivity:{body:'OLD-PRIVATE-MARKER'},versions:[]})))
  await p.goto(ui+'/login');await p.getByLabel('账号',{exact:true}).waitFor()
  assert.equal(await p.evaluate(()=>JSON.stringify(localStorage).includes('OLD-PRIVATE-MARKER')),false)
  await p.goto(ui+'/showcase/overview');failMe=true
  await p.getByRole('link',{name:'活动中心',exact:false}).first().click()
  await p.getByText('服务暂不可用，登录状态未判定失效；请稍后重试',{exact:true}).waitFor()
  assert.equal(new URL(p.url()).pathname,'/showcase/overview')
  await p.reload();await p.waitForURL(/\/connection-error\?/);failMe=false
  await p.getByRole('button',{name:'重新连接并返回原页面'}).click();await p.waitForURL('**/showcase/overview')
  await p.goto(ui+'/teaching');failLogout=true;await p.getByRole('button',{name:'退出',exact:true}).click()
  await p.getByText('退出未完成：暂时无法连接服务器，请恢复连接后重试。当前会话尚未确认撤销。',{exact:true}).waitFor()
  assert.equal(new URL(p.url()).pathname,'/teaching')
  failLogout=false;await p.getByRole('button',{name:'退出',exact:true}).click();await p.waitForURL('**/login')
  assert.deepEqual(errors,[])
  console.log('PASS isolated hardening: private draft caching excluded; historical account cache cleaned; 503 preserves route; offline reload retry; failed logout remains explicit; successful logout returns login.')
 }finally{if(browser)await browser.close();server.kill();if(server.exitCode===null)await new Promise(r=>server.once('exit',r));rmSync(dir,{recursive:true,force:true})}
}
main().catch(e=>{console.error(e);process.exitCode=1})
