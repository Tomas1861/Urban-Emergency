// UI integration test with an isolated API fixture. No business records or model calls.
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright')
const assert=require('node:assert/strict')
async function main(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const context=await browser.newContext()
  const page=await context.newPage(),errors=[],versions=[]
  page.on('pageerror',error=>errors.push(error.message))
  const draft={name:'浏览器验收活动',recipient:'杨浦区应急管理局',location:'测试公园',organizer:'测试组织方',start:'2026-10-01T18:00',end:'2026-10-01T21:00',audience:100,description:'测试活动',commander:'待核实',contact:'',compiler:'',reviewer:'',resources:'广播',response:'现场核查后响应',attachments:'测试来源',personnel:[{role:'安保',count:2,leader:'',contact:'',duty:'疏导'}],risks:[{id:'R1',name:'拥挤',area:'入口',cause:'集中入场',prevention:'分流',response:'停止入场',owner:'安保',level:'待评估',residual:'待复核',deadline:'活动前',evidence:'测试来源'}]}
  await context.route(/^http:\/\/127\.0\.0\.1:(8000|5173)\/api\//,async route=>{
    const req=route.request(),path=new URL(req.url()).pathname
    let data
    if(path==='/api/auth/me')data={id:'TEST-USER',username:'tester',admin:true,activities:[{id:'TEST-A',name:draft.name,duties:['coordinator'],job_titles:[]}]}
    else if(path.endsWith('/submit'))data={id:'REVIEW-TEST'}
    else if(path==='/api/activities')data=[{id:'TEST-A',name:draft.name,location:draft.location}]
    else if(path==='/api/activities/TEST-A')data={id:'TEST-A',name:draft.name,location:draft.location}
    else if(path==='/api/events')data=[]
    else if(path.endsWith('/context'))data={facts:draft,sources:[{id:'TEST-A',title:'活动资料',content:'测试',kind:'activity'}],notice:'测试资料'}
    else if(path.endsWith('/generate'))data={draft,generation:{model:'ui-test-fixture',generated_at:new Date().toISOString(),mode:'activity',sources:[],missing_information:[]}}
    else if(path.endsWith('/preparations')){
      if(req.method()==='POST'){
        const p=req.postDataJSON()
        assert.equal(p.base_version_id,versions[0]?.id||null)
        data={id:'V'+(versions.length+1),number:versions.length+1,date:new Date().toISOString(),contextKey:'TEST-A',title:p.draft.name,workingDraft:p.draft,body:p.body,planBody:p.planBody,source:p.source,generation:p.generation,
          approval:p.confirmed?{name:p.reviewer,comment:p.comment,date:new Date().toISOString(),signature:JSON.stringify([p.source,p.body,p.planBody])}:null}
        versions.unshift(data)
      }else data=versions
    }else return route.fulfill({status:404,contentType:'application/json',body:JSON.stringify({message:'Unexpected test endpoint '+path})})
    await route.fulfill({contentType:'application/json',body:JSON.stringify({success:true,data})})
  })
  try{
    await page.goto('http://127.0.0.1:5173/showcase/decision?phase=preparation&activity=TEST-A')
    await page.getByRole('button',{name:'Agent 编制初稿',exact:true}).click()
    await page.getByRole('button',{name:'保存新版本',exact:true}).click()
    await page.waitForFunction(()=>document.body.textContent.includes('到服务器'))
    assert.equal(versions.length,1)
    await page.getByLabel('已核对活动预案、风险报告与结构化人员及措施一致，待核实项已明确记录').check()
    await page.getByRole('button',{name:'提交当前版本审核',exact:true}).click()
    await page.getByText('已提交审核台，请由另一位审核人员核对批准。',{exact:true}).waitFor()
    // Simulate an independent reviewer response; the authenticated workflow is tested against the real backend separately.
    versions[0].approval={name:'independent-reviewer',date:new Date().toISOString(),signature:JSON.stringify([versions[0].source,versions[0].body,versions[0].planBody])}
    assert.equal(versions.length,1)
    // Clearing only this isolated context proves recovery does not rely on local cache.
    await page.evaluate(()=>localStorage.clear())
    await page.reload()
    await page.getByText('当前方案已确认',{exact:true}).waitFor()
    await page.getByRole('button',{name:/事中处置/}).click()
    await page.getByText(/可引用事前方案 V1/).waitFor()
    await page.getByRole('button',{name:/事前筹备/}).click()
    await page.getByRole('button',{name:/资料与 Agent/}).click()
    await page.getByLabel('选择活动').selectOption('demo')
    await page.getByText('教学示例保存在本浏览器',{exact:false}).waitFor()
    await page.getByLabel('选择活动').selectOption('TEST-A')
    await page.getByText('当前方案已确认',{exact:true}).waitFor()
    assert.deepEqual(errors,[])
    console.log('PASS: generation, server save, review submission, fresh-browser recovery, activity isolation, incident handoff; no page errors')
  }catch(error){console.error('Page errors:',errors);console.error((await page.locator('body').innerText()).slice(0,5000));throw error}
  finally{await browser.close()}
}
main().catch(error=>{console.error(error);process.exitCode=1})
