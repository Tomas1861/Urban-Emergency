const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const manifest=JSON.parse(fs.readFileSync(path.join(__dirname,'视频清单.json'),'utf8'));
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
   assert.ok(Math.abs(metadata[0].duration-manifest.introduction.duration_s)<.1);assert.equal(metadata[1].duration,20);assert.equal(metadata[2].duration,20);
   const perceptionChecks=[];
   if(manifest.perception_version==='real-motion-v3'){
    for(const i of [1,2]){
     const video=page.locator('video').nth(i);
     assert.ok((await video.locator('source').getAttribute('src')).includes('real-motion-v3'));
     await video.evaluate(async v=>{v.muted=true;v.currentTime=5;await v.play()});
     await page.waitForFunction(index=>{const v=document.querySelectorAll('video')[index];return v.currentTime>5.25&&!v.seeking&&!v.paused&&v.readyState>=2},i);
     perceptionChecks.push(await video.evaluate(v=>({source:v.currentSrc,time:v.currentTime,width:v.videoWidth,height:v.videoHeight,frames:v.getVideoPlaybackQuality().totalVideoFrames,error:v.error?.code||null})));
     await video.evaluate(v=>v.pause());
    }
    await page.locator('.clips').screenshot({path:path.join(__dirname,`实拍短片预览-${name}.png`)});
   }
   assert.ok(await page.locator('#intro source').getAttribute('src').then(src=>src.includes('broadcast-v2')));
   const chapterChecks=[];
   for(const scene of manifest.scenes){
    const chapterButton=page.locator('[data-time]').nth(scene.index-1);
    assert.equal(Number(await chapterButton.getAttribute('data-time')),scene.start_s);
    await chapterButton.click();
    await page.waitForFunction(target=>{const v=document.getElementById('intro');return v.currentTime>=target+.15&&v.readyState>=2&&!v.seeking&&!v.paused},scene.start_s);
    const state=await page.locator('#intro').evaluate(v=>({time:v.currentTime,muted:v.muted,volume:v.volume,decodedFrames:v.getVideoPlaybackQuality().totalVideoFrames}));
    assert.equal(state.muted,false);assert.ok(state.volume>0);assert.ok(state.time<scene.start_s+scene.duration_s);
    chapterChecks.push({chapter:scene.index,...state});
    await page.locator('#intro').evaluate(v=>v.pause());
   }
   await page.evaluate(()=>window.scrollTo(0,0));
   assert.equal(await page.getByRole('button').count(),9);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   assert.deepEqual(errors,[]);
   await page.screenshot({path:path.join(__dirname,`视频预览-${name}.png`),fullPage:false});
   results.push({viewport:name,metadata,voice_version:manifest.introduction.voice_version,perception_version:manifest.perception_version,perception_checks:perceptionChecks,chapter_seek:true,chapter_count:9,chapter_checks:chapterChecks,horizontal_overflow:false,page_errors:errors});
   await context.close();
  }
  fs.writeFileSync(path.join(__dirname,'预览页面检查.json'),JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
