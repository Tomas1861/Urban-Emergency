const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
async function main(){
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const results=[];
 try{
  for(const [name,viewport] of [['desktop',{width:1440,height:1000}],['mobile',{width:390,height:844}]]){
   const context=await browser.newContext({viewport});const page=await context.newPage();const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.goto('http://127.0.0.1:5173/videos/index.html');
   await page.getByRole('heading',{name:'系统介绍片',exact:true}).waitFor();
   assert.equal(await page.locator('video').count(),3);
   await page.waitForFunction(()=>Array.from(document.querySelectorAll('video')).every(v=>v.readyState>=1));
   const metadata=await page.locator('video').evaluateAll(vs=>vs.map(v=>({duration:v.duration,width:v.videoWidth,height:v.videoHeight,error:v.error?.code||null})));
   assert.deepEqual(metadata.map(x=>x.error),[null,null,null]);
   assert.ok(Math.abs(metadata[0].duration-100.12)<.1);assert.equal(metadata[1].duration,20);assert.equal(metadata[2].duration,20);
   await page.getByRole('button',{name:/03 · 多元线索/}).click();
   await page.waitForFunction(()=>{const v=document.getElementById('intro');return v.currentTime>22&&v.readyState>=2&&!v.seeking&&!v.paused});
   await page.locator('#intro').evaluate(v=>v.pause());
   await page.evaluate(()=>window.scrollTo(0,0));
   assert.equal(await page.getByRole('button').count(),9);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   assert.deepEqual(errors,[]);
   await page.screenshot({path:path.join(__dirname,`视频预览-${name}.png`),fullPage:false});
   results.push({viewport:name,metadata,chapter_seek:true,chapter_count:9,horizontal_overflow:false,page_errors:errors});
   await context.close();
  }
  fs.writeFileSync(path.join(__dirname,'预览页面检查.json'),JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
