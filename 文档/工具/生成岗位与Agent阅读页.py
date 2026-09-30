"""Convert the checked Word document to a standalone, offline HTML reading page."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as E
from html import escape

root = Path(__file__).resolve().parents[1]
name = '复兴小智应急决策岗位与Agent职责说明'
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
def text(el):
    return ''.join('\n' if x.tag.endswith('}br') else (x.text or '') for x in el.iter() if x.tag.endswith('}t') or x.tag.endswith('}br'))
def safe(t): return escape(t).replace('\n','<br>')
with ZipFile(root / (name+'.docx')) as z:
    body = E.fromstring(z.read('word/document.xml')).find('w:body',ns)
sections = [{'title':'流程总览', 'blocks':[]}]
for el in body:
    if el.tag.endswith('}p'):
        t=text(el).strip()
        if not t or t.startswith('阅读顺序：'): continue
        st=el.find('w:pPr/w:pStyle',ns)
        style=st.get('{'+ns['w']+'}val','') if st is not None else ''
        if style=='Heading1': sections.append({'title':t, 'blocks':[]})
        elif style=='Heading2': sections[-1]['blocks'].append(('h',t))
        elif style not in ('Title','Subtitle') and not t.startswith(('适用对象','依据版本')): sections[-1]['blocks'].append(('p',t))
    elif el.tag.endswith('}tbl'):
        rows=[[text(c) for c in r.findall('w:tc',ns)] for r in el.findall('w:tr',ns)]
        sections[-1]['blocks'].append(('table',rows))
labels=['流程总览','核心岗位','支撑与审核','事前与核查 Agent','处置与复盘 Agent','规则工具与 MCP','协同交接案例','教学与实现边界']
parts=[]
for i,sec in enumerate(sections):
    out=[f'<section id="s{i}" aria-labelledby="h{i}"><div class="section-heading"><span>{i+1:02}</span><h2 id="h{i}">{safe(sec["title"])}</h2></div>']
    agent_open=False
    for kind,data in sec['blocks']:
        if kind=='h':
            if agent_open: out.append('</article>');agent_open=False
            if data.startswith(tuple('A'+str(n) for n in range(1,8))):
                out.append('<article class="agent-card">');agent_open=True
            out.append('<h3>'+safe(data)+'</h3>')
        elif kind=='p':
            if i in (3,4) and '：' in data:
                a,b=data.split('：',1)
                if len(a)<10:data='<strong>'+safe(a)+'：</strong>'+safe(b)
                else:data=safe(data)
            else:data=safe(data)
            out.append('<p>'+data+'</p>')
        else:
            headers=data[0]
            if i==1:
                out.append('<div class="role-grid">')
                for n,row in enumerate(data[1:],1):
                    title,*code=row[0].split('\n')
                    out.append(f'<article class="role-card"><div class="role-top"><span class="role-no">{n:02}</span><h3>{safe(title)}</h3></div><span class="badge">{safe(" / ".join(code))}</span><dl>')
                    for k,v in zip(headers[1:],row[1:]):out.append(f'<dt>{safe(k)}</dt><dd>{safe(v)}</dd>')
                    out.append('</dl></article>')
                out.append('</div>')
            else:
                out.append('<div class="table-wrap"><table><thead><tr>'+''.join('<th scope="col">'+safe(h)+'</th>' for h in headers)+'</tr></thead><tbody>')
                for row in data[1:]:out.append('<tr>'+''.join(f'<td data-label="{escape(h,quote=True)}">{safe(v)}</td>' for h,v in zip(headers,row))+'</tr>')
                out.append('</tbody></table></div>')
    if agent_open:out.append('</article>')
    out.append('</section>');parts.append(''.join(out))
nav=''.join(f'<a href="#s{i}"><span>{i+1:02}</span>{safe(label)}</a>' for i,label in enumerate(labels))
css='''
:root{--ink:#183044;--muted:#61758a;--accent:#087f8c;--line:#dce6ed;--paper:#fff;--bg:#f3f6fa;--nav:#102c3d}*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:28px}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.85 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}a{color:var(--accent)}a:focus-visible,button:focus-visible{outline:3px solid #e9aa3d;outline-offset:4px}.skip{position:fixed;top:-100px;left:20px;z-index:5;background:white;padding:12px}.skip:focus{top:10px}.sidebar{width:254px;position:fixed;inset:0 auto 0 0;background:var(--nav);padding:38px 22px;color:#e8f5fb;overflow:auto}.brand{font-size:25px;font-weight:750;letter-spacing:2px}.brand small{display:block;font-size:11px;letter-spacing:2px;color:#83c3ce;margin:6px 0 30px}.sidebar nav a{display:flex;gap:12px;text-decoration:none;color:#bccedb;font-size:13px;line-height:1.55;padding:13px 10px;border-radius:8px;margin:3px 0}.sidebar nav a span{font:12px/1.8 monospace;color:#74a2b5}.sidebar nav a:hover,.sidebar nav a.active{background:#20485a;color:white}.side-note{border-top:1px solid #365060;margin-top:28px;padding:18px 10px;font-size:12px;color:#9eb6c5}.layout{margin-left:254px;max-width:1400px;padding:40px 52px 70px}.hero{background:linear-gradient(125deg,#153b50,#145967);color:white;padding:38px 42px;border-radius:18px;margin-bottom:26px}.eyebrow{font-size:12px;letter-spacing:2px;color:#a3dedc}.hero h1{font-size:34px;line-height:1.35;margin:12px 0}.hero p{color:#c6dce5;max-width:700px;margin:10px 0}.meta{font-size:12px;margin-top:22px;color:#afd0dc}.hero-bottom{display:flex;align-items:center;justify-content:space-between;gap:18px;flex-wrap:wrap}.print-btn{border:1px solid #77a9b4;background:transparent;color:white;padding:8px 18px;font:inherit;font-size:13px;border-radius:7px;cursor:pointer}.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-bottom:28px}.metric{background:white;padding:20px 24px;border:1px solid var(--line);border-radius:12px}.metric strong{font-size:28px;color:var(--accent);margin-right:10px}.metric span{font-size:14px}.metric small{display:block;color:var(--muted);font-size:12px}.phase-line{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:0 0 22px;font-size:14px;color:var(--muted)}.phase-line b{color:var(--ink);background:#e4edf2;padding:6px 18px;border-radius:30px}section{background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:30px 34px;margin:0 0 24px;scroll-margin-top:24px;overflow-wrap:anywhere}.section-heading{display:flex;align-items:baseline;gap:14px;border-bottom:1px solid var(--line);padding-bottom:16px;margin-bottom:22px}.section-heading>span{font:14px monospace;color:var(--accent)}h2{margin:0;font-size:23px;line-height:1.5}h3{font-size:18px;line-height:1.6;margin:24px 0 12px;color:#17445a}p{margin:12px 0}strong{color:#123d50}.table-wrap{margin:20px 0;overflow-x:auto;border:1px solid var(--line);border-radius:9px}table{width:100%;border-collapse:collapse;font-size:14px;line-height:1.8}th{background:#edf4f7;text-align:left;font-size:13px;color:#335469;font-weight:650}td,th{padding:15px 16px;border-bottom:1px solid var(--line);vertical-align:top}td:first-child{font-weight:600;color:#24576a;min-width:110px}tr:last-child td{border-bottom:0}tbody tr:nth-child(even){background:#fafcfd}.role-grid{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:24px}.role-card{padding:23px;border:1px solid var(--line);border-top:3px solid var(--accent);border-radius:10px;background:#fbfdfe}.role-top{display:flex;align-items:center;gap:13px}.role-top h3{margin:0}.role-no{color:#80a6b2;font:16px monospace}.badge{display:inline-block;margin:10px 0 0;background:#e5f2f3;color:#256c76;font:12px monospace;padding:5px 9px;border-radius:5px}dl{margin:16px 0 0}dt{font-size:12px;font-weight:700;color:#49798a;margin-top:14px;letter-spacing:1px}dd{margin:5px 0;font-size:14px;line-height:1.9}.agent-card{border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:9px;margin:20px 0;padding:20px 24px;background:#fbfdfe}.agent-card h3{margin-top:0}.agent-card p{font-size:15px}footer{color:var(--muted);font-size:12px;text-align:center;padding:14px}.toplink{display:block;margin-top:12px}#s7{border-top:3px solid #cf9842}#s7 h3{color:#735c32}
@media(min-width:1600px){.layout{margin-right:auto;margin-left:calc(254px + (100vw - 1654px)/2)}}
@media(max-width:1100px){.sidebar{width:214px;padding:30px 16px}.layout{margin-left:214px;padding:26px}.hero{padding:28px}.hero h1{font-size:29px}.role-grid{grid-template-columns:1fr}section{padding:25px}.metric{padding:16px}.metric strong{display:block}}
@media(max-width:760px){.sidebar{position:relative;width:100%;padding:20px}.brand{font-size:21px}.brand small,.side-note{display:none}.sidebar nav{display:flex;overflow:auto;gap:6px;margin-top:15px}.sidebar nav a{white-space:nowrap;padding:9px 12px;flex-shrink:0}.sidebar nav a span{display:none}.layout{margin:0;padding:16px}.hero{padding:24px}.hero h1{font-size:26px}.metrics{gap:8px}.metric{padding:12px}.metric strong{font-size:23px}.metric span{font-size:12px}.metric small{font-size:11px}section{padding:22px 18px}.section-heading{gap:9px}h2{font-size:20px}.role-card{padding:18px}.agent-card{padding:18px}.table-wrap{border:0;overflow:visible}table,tbody,tr,td{display:block;width:100%}thead{display:none}tr{border:1px solid var(--line);border-radius:8px;overflow:hidden;margin-bottom:14px;padding:6px 0}td{padding:10px 14px;border:0}td:before{content:attr(data-label);display:block;color:var(--muted);font-size:11px;font-weight:500;margin-bottom:3px}td:first-child{background:#eef4f7}body{font-size:15px}.phase-line{font-size:12px;gap:5px}.phase-line b{padding:5px 12px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{body{background:white;font-size:10pt}.sidebar,.metrics,.print-btn,.toplink,.skip{display:none}.layout{margin:0;padding:0;max-width:none}.hero{color:black;background:white;padding:0;border-radius:0}.hero p,.meta,.eyebrow{color:#444}.hero h1{font-size:24pt}section{border:0;border-top:1px solid #bbb;padding:16px 0;break-before:page;border-radius:0}section:first-of-type{break-before:auto}.role-card,.agent-card,tr{break-inside:avoid}.role-grid{display:block}.role-card{margin-bottom:15px}.agent-card{background:white}table{font-size:9pt}thead{display:table-header-group}h2,h3{break-after:avoid}a{color:inherit;text-decoration:none}@page{size:A4;margin:17mm}}
'''
js='''const links=[...document.querySelectorAll('nav a')];const sections=[...document.querySelectorAll('main section')];function mark(){let current=sections[0];for(const s of sections){if(s.getBoundingClientRect().top<160)current=s;}for(const a of links){const active=a.hash==='#'+current.id;a.classList.toggle('active',active);if(active)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');}}window.addEventListener('scroll',mark,{passive:true});mark();document.querySelector('.print-btn').addEventListener('click',()=>window.print());'''
html='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="复兴小智应急决策岗位与Agent职责、输入输出和人工交接说明"><title>复兴小智 · 岗位与 Agent 职责说明</title><style>'''+css+'''</style></head><body><a class="skip" href="#main">跳转到正文</a><aside class="sidebar"><div class="brand">复兴小智<small>岗位与 AGENT 协同手册</small></div><nav aria-label="文档目录">'''+nav+'''</nav><div class="side-note">事前筹备 · 事中处置 · 事后复盘<br>人承担责任，小智提供辅助。<br>依据、版本与交接可追溯。</div></aside><main id="main" class="layout"><header class="hero" id="top"><div class="eyebrow">应急决策流程 / 阅读版</div><h1>谁负责，谁辅助，<br>成果交给谁。</h1><p>岗位与 Agent 职责及输入输出说明。以当前系统代码为依据，串起资料核实、方案编制、岗位执行、独立验收与经验复用。</p><div class="hero-bottom"><div class="meta">整理日期 2026.09.30 · 代码依据 9d712d8 · 支持离线阅读</div><button class="print-btn" type="button">打印 / 保存 PDF</button></div></header><div class="metrics"><div class="metric"><strong>6</strong><span>核心协同岗位</span><small>业务分工与权限分别说明</small></div><div class="metric"><strong>7</strong><span>Agent / 检索能力</span><small>模型生成与规则工具有区别</small></div><div class="metric"><strong>3</strong><span>业务阶段</span><small>感知与协作贯穿全过程</small></div></div><div class="phase-line"><b>事前筹备</b><span>→</span><b>事中处置</b><span>→</span><b>事后复盘</b><span>→ 审核后复用</span></div>'''+''.join(parts)+'''<footer>复兴小智 · 应急决策岗位与 Agent 职责说明<br>本文区分当前实现与规划能力，不代表现场批准或模型效果认证。<a class="toplink" href="#top">返回顶部 ↑</a></footer></main><script>'''+js+'''</script></body></html>'''
(root / (name+'.html')).write_text(html,encoding='utf-8')
print(f'Created {len(sections)} sections, {len(html)} characters')
