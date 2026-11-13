const {chromium}=require('playwright-core');const path=require('path');
const OUT=process.argv[2],B='http://127.0.0.1:5173';
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const c=await browser.newContext({viewport:{width:1600,height:900},deviceScaleFactor:1.2});
 const p=await c.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
 await p.goto(B+'/login');await p.getByPlaceholder('输入账号').fill('admin');await p.getByPlaceholder('输入登录密码').fill(process.env.LOCAL_PW);await p.keyboard.press('Enter');
 await p.waitForURL(/showcase\/overview/);
 const pages=[['overview','/showcase/overview'],['activities','/showcase/activities'],['ontology','/showcase/ontology'],['perception','/showcase/perception'],['decision-prep','/showcase/decision?phase=preparation'],['decision-incident','/showcase/decision?phase=incident'],['decision-review','/showcase/decision?phase=review'],['library','/showcase/library'],['workflow','/showcase/workflow'],['teaching','/teaching'],['workbench','/workbench/tasks']];
 for(const [n,u] of pages){await p.goto(B+u);await p.waitForLoadState('networkidle').catch(()=>{});await p.waitForTimeout(1500);
  await p.screenshot({path:path.join(OUT,n+'.png')});await p.screenshot({path:path.join(OUT,n+'-full.png'),fullPage:true});console.log(n,p.url());}
 console.log('errors',JSON.stringify(errs));await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
