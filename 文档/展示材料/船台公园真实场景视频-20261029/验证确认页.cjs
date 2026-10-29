const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
async function main(){
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const results=[];
 try{
  for(const [name,viewport] of [['desktop',{width:1440,height:1000}],['mobile',{width:390,height:844}]]){
   const context=await browser.newContext({viewport});const page=await context.newPage();const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.goto('http://127.0.0.1:5173/videos/slipway-review/index.html');
   await page.getByRole('heading',{name:/真实场景先固定/}).waitFor();
   assert.equal(await page.locator('article').count(),5);
   assert.equal(await page.locator('table tbody tr').count(),6);
   assert.ok((await page.locator('.status').innerText()).includes('动态视频尚未生成'));
   await page.waitForFunction(()=>Array.from(document.images).every(i=>i.complete&&i.naturalWidth>0));
   const bounds=await page.locator('.frame svg text').evaluateAll(texts=>texts.map(t=>{const b=t.getBBox(),v=t.ownerSVGElement.viewBox.baseVal;return {label:t.textContent,x:b.x,y:b.y,width:b.width,height:b.height,canvasWidth:v.width,canvasHeight:v.height,inside:b.x>=0&&b.y>=0&&b.x+b.width<=v.width&&b.y+b.height<=v.height}}));
   assert.ok(bounds.every(x=>x.inside),JSON.stringify(bounds.filter(x=>!x.inside)));
   await page.getByRole('button',{name:'隐藏预设标注',exact:true}).click();
   assert.ok(await page.locator('body').evaluate(b=>b.classList.contains('hide-overlays')));
   await page.getByRole('button',{name:'显示预设标注',exact:true}).click();
   assert.ok(!(await page.locator('body').evaluate(b=>b.classList.contains('hide-overlays'))));
   await page.getByRole('link',{name:'人员闯入',exact:true}).click();
   assert.ok(page.url().endsWith('#intrusion'));
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   assert.deepEqual(errors,[]);
   if(name==='desktop')await page.locator('#helmet .frame').screenshot({path:path.join(__dirname,'安全帽首帧-标注样张.png')});
   await page.evaluate(()=>window.scrollTo(0,0));
   await page.screenshot({path:path.join(__dirname,`镜头确认-${name}.png`)});
   results.push({viewport:name,cases:5,shots:6,loadedImages:await page.locator('img').count(),bounds,toggleWorks:true,navigationWorks:true,horizontalOverflow:false,videosGenerated:0,pageErrors:errors});
   await context.close();
  }
  fs.writeFileSync(path.join(__dirname,'确认页验证.json'),JSON.stringify(results,null,2));console.log(JSON.stringify(results.map(({bounds,...r})=>r),null,2));
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
