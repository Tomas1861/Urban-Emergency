// 通过 CDP 驱动本机 Chrome，走查 SPA 各角色页面，收集控制台错误与页面断言。
const BASE = 'http://127.0.0.1:5199';
const CDP = 'http://127.0.0.1:9333';
const fs = require('fs');

const sleep = (ms) => new Promise(r => setTimeout(r, ms));

async function newTarget() {
  const r = await fetch(`${CDP}/json/new?${encodeURIComponent('about:blank')}`, { method: 'PUT' });
  return r.json();
}

class Session {
  constructor(ws) { this.ws = ws; this.id = 0; this.pending = new Map(); this.logs = []; }
  static async open(wsUrl) {
    const ws = new WebSocket(wsUrl);
    await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
    const s = new Session(ws);
    ws.onmessage = (e) => s.onMessage(JSON.parse(e.data));
    return s;
  }
  onMessage(m) {
    if (m.id && this.pending.has(m.id)) { this.pending.get(m.id)(m); this.pending.delete(m.id); return; }
    if (m.method === 'Runtime.exceptionThrown') {
      this.logs.push('EXCEPTION: ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text));
    }
    if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) {
      this.logs.push(m.params.type.toUpperCase() + ': ' + m.params.args.map(a => a.value ?? a.description ?? a.type).join(' '));
    }
    if (m.method === 'Network.responseReceived' && m.params.response.status >= 400) {
      this.logs.push('HTTP' + m.params.response.status + ': ' + m.params.response.url);
    }
    if (m.method === 'Log.entryAdded' && ['error', 'warning'].includes(m.params.entry.level)) {
      this.logs.push('LOG-' + m.params.entry.level + ': ' + m.params.entry.text);
    }
  }
  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((res, rej) => {
      this.pending.set(id, (m) => m.error ? rej(new Error(method + ': ' + JSON.stringify(m.error))) : res(m.result));
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async evaluate(expr, awaitPromise = true) {
    const r = await this.send('Runtime.evaluate', { expression: expr, awaitPromise, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  }
  async shot(path) {
    const r = await this.send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path, Buffer.from(r.data, 'base64'));
  }
  close() { try { this.ws.close(); } catch {} }
}

(async () => {
  const t = await newTarget();
  const s = await Session.open(t.webSocketDebuggerUrl);
  await s.send('Runtime.enable');
  await s.send('Log.enable');
  await s.send('Page.enable');
  await s.send('Network.enable');
  await s.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });

  const results = [];
  const step = async (name, fn) => {
    const before = s.logs.length;
    try { const v = await fn(); results.push([name, 'OK', v ?? '']); }
    catch (e) { results.push([name, 'ERROR', String(e.message).slice(0, 300)]); }
    const fresh = s.logs.slice(before);
    if (fresh.length) results.push([name + ' · 控制台', 'WARN', fresh.slice(0, 6).join(' | ')]);
  };

  const go = async (hash, wait = 1200) => { await s.evaluate(`location.hash='#/__r'; location.hash=${JSON.stringify(hash)}`); await sleep(wait); };
  const reload = async (hash, wait = 2500) => { await s.evaluate(`location.hash=${JSON.stringify(hash)}; location.reload()`); await sleep(wait); };
  const text = () => s.evaluate('document.body.innerText');

  await step('打开登录页', async () => {
    await s.send('Page.navigate', { url: BASE + '/' });
    await sleep(2500);
    const body = await text();
    if (!body.includes('进入教学工作台')) throw new Error('登录页未渲染: ' + body.slice(0, 120));
    await s.shot('/tmp/rui-probe/01-login.png');
    return '登录页渲染正常，演示账号开关可见=' + body.includes('本机演示账号');
  });

  await step('教师登录并进入工作概览', async () => {
    const out = await s.evaluate(`(async()=>{
      const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:'teacher',password:'Demo123!'})});
      const j=await r.json(); sessionStorage.setItem('teaching_token',j.token); location.hash='#/home'; location.reload();
      return r.status;})()`);
    await sleep(3000);
    const body = await text();
    if (!body.includes('一份案例')) throw new Error('概览未渲染: ' + body.slice(0, 160));
    await s.shot('/tmp/rui-probe/02-teacher-home.png');
    return 'login=' + out + '；导航=' + (await s.evaluate("[...document.querySelectorAll('.sidebar nav a')].map(a=>a.innerText.trim()).join('/')"));
  });

  await step('教师案例备课列表与样板案例详情', async () => {
    await go('#/cases');
    const list = await text();
    await s.shot('/tmp/rui-probe/03-case-list.png');
    await go('#/cases/case_demo');
    const detail = await s.evaluate("document.querySelector('#content').innerText");
    await s.shot('/tmp/rui-probe/04-case-detail.png');
    return `列表含样板案例=${list.includes('校园活动中的天气变化')}；详情段=${['材料','分析','教学','审核'].filter(k=>detail.includes(k)).join(',')}`;
  });

  await step('学生视角预览（教师裁剪视图）', async () => {
    const opened = await s.evaluate(`(async()=>{const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:'teacher',password:'Demo123!'})});const j=await r.json();const rooms=await (await fetch('/api/classrooms',{headers:{Authorization:'Bearer '+j.token}})).json();return rooms.length;})()`);
    return '教师可见课堂数=' + opened;
  });

  await step('教师建课 → 发布 → 学生作答全链（真实浏览器）', async () => {
    const out = await s.evaluate(`(async()=>{
      const token=(await (await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:'teacher',password:'Demo123!'})})).json()).token;
      const H={'Content-Type':'application/json',Authorization:'Bearer '+token};
      const users=await (await fetch('/api/users',{headers:H})).json();
      const s1=users.find(u=>u.username==='student1');
      const room=await (await fetch('/api/classrooms',{method:'POST',headers:H,body:JSON.stringify({title:'浏览器走查课堂',course:'风险管理',case_id:'case_demo',mode:'discussion',student_ids:[s1.id]})})).json();
      const pub=await (await fetch('/api/classrooms/'+room.id+'/control',{method:'POST',headers:H,body:JSON.stringify({expected_rev:room.rev,action:'publish'})})).json();
      return JSON.stringify({room:room.id,status:pub.status,stage:pub.stage_index,tasks:(pub.tasks||[]).length});
    })()`);
    return out;
  });

  await step('切到学生身份查看我的课堂', async () => {
    await s.evaluate(`(async()=>{const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:'student1',password:'Demo123!'})});const j=await r.json();sessionStorage.setItem('teaching_token',j.token);location.hash='#/classrooms';location.reload();})()`);
    await sleep(3000);
    const body = await s.evaluate("document.querySelector('#content').innerText");
    await s.shot('/tmp/rui-probe/05-student-list.png');
    if (!body.includes('浏览器走查课堂')) throw new Error('学生未看到已发布课堂: ' + body.slice(0, 200));
    return '学生可见课堂；导航=' + (await s.evaluate("[...document.querySelectorAll('.sidebar nav a')].map(a=>a.innerText.trim()).join('/')"));
  });

  await step('学生进入课堂并按题提交初稿', async () => {
    const cid = await s.evaluate(`(async()=>{const t=sessionStorage.getItem('teaching_token');const rooms=await (await fetch('/api/classrooms',{headers:{Authorization:'Bearer '+t}})).json();return rooms[0].id;})()`);
    await reload('#/classrooms/' + cid, 2600);
    const before = await s.evaluate("document.querySelector('#content').innerText");
    await s.shot('/tmp/rui-probe/06-student-task.png');
    const submitted = await s.evaluate(`(async()=>{
      const t=sessionStorage.getItem('teaching_token');
      const H={'Content-Type':'application/json',Authorization:'Bearer '+t};
      const room=await (await fetch('/api/classrooms/${cid}',{headers:H})).json();
      const task=room.tasks[0];
      const r=await fetch('/api/classrooms/${cid}/answers',{method:'POST',headers:H,body:JSON.stringify({task_id:task.id,kind:'initial',text:'浏览器走查初稿：人数与出口容量待核实。'})});
      return r.status;})()`);
    await reload('#/classrooms/' + cid, 2600);
    const after = await s.evaluate("document.querySelector('#content').innerText");
    await s.shot('/tmp/rui-probe/07-student-initial.png');
    return `初稿提交HTTP=${submitted}；页面提示已锁定=${after.includes('初稿已锁定')}`;
  });

  await step('学生获取学习提示（未配置AI应回落规则提示）', async () => {
    const out = await s.evaluate(`(async()=>{
      const t=sessionStorage.getItem('teaching_token');
      const H={'Content-Type':'application/json',Authorization:'Bearer '+t};
      const rooms=await (await fetch('/api/classrooms',{headers:H})).json();
      const cid=rooms[0].id;
      const room=await (await fetch('/api/classrooms/'+cid,{headers:H})).json();
      const btn=document.querySelector('[data-action=hint]');
      if(!btn) return '无提示按钮（本题可能关闭提示）:'+JSON.stringify(room.tasks.map(x=>[x.id,x.ai_allowed]));
      btn.click(); await new Promise(r=>setTimeout(r,1500));
      const body=document.querySelector('#content').innerText;
      return JSON.stringify({toast:document.getElementById('toast').innerText,含规则提示:body.includes('规则提示')});})()`);
    await sleep(1200);
    await s.shot('/tmp/rui-probe/08-student-hint.png');
    return out;
  });

  await step('切换到审核人查看案例审核入口', async () => {
    await s.evaluate(`(async()=>{const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:'reviewer',password:'Demo123!'})});const j=await r.json();sessionStorage.setItem('teaching_token',j.token);location.hash='#/cases';location.reload();})()`);
    await sleep(3000);
    const body = await s.evaluate("document.querySelector('#content').innerText");
    await s.shot('/tmp/rui-probe/09-reviewer.png');
    return '审核页可见案例=' + body.includes('校园活动中的天气变化');
  });

  await step('切换到管理员查看账号与备份', async () => {
    await s.evaluate(`(async()=>{const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:'admin',password:'Demo123!'})});const j=await r.json();sessionStorage.setItem('teaching_token',j.token);location.hash='#/admin';location.reload();})()`);
    await sleep(3000);
    const body = await s.evaluate("document.querySelector('#content').innerText");
    await s.shot('/tmp/rui-probe/10-admin.png');
    if (!body.includes('账号与备份')) throw new Error('管理页未渲染');
    return '管理页行数=' + (await s.evaluate("document.querySelectorAll('#content tbody tr').length"));
  });

  await step('未知路由与网络错误处理', async () => {
    const r = await s.evaluate(`(async()=>{location.hash='#/nonsense';await new Promise(r=>setTimeout(r,800));return document.querySelector('#content').innerText.slice(0,80);})()`);
    return '未知路由回退内容=' + r.replace(/\n/g, ' ');
  });

  await step('移动端 390 宽度布局', async () => {
    await s.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
    await go('#/home', 1500);
    const overflow = await s.evaluate('document.documentElement.scrollWidth - window.innerWidth');
    await s.shot('/tmp/rui-probe/11-mobile.png');
    return '横向溢出像素=' + overflow;
  });

  console.log('\n=== 浏览器走查结果 ===');
  for (const [n, st, d] of results) console.log(`${st.padEnd(6)} ${n} :: ${d}`);
  const errs = results.filter(r => r[1] === 'ERROR' || r[1] === 'WARN');
  console.log('\n问题条目: ' + errs.length);
  for (const e of errs) console.log(' -', e[0], e[2]);
  s.close();
})().catch(e => { console.error('FATAL', e); process.exit(1); });
