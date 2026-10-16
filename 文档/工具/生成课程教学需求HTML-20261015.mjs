import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';

const here = path.dirname(fileURLToPath(import.meta.url));
const source = path.resolve(here, '../应急管理课程教学与特殊案例分析需求说明-20261015.md');
const output = source.replace(/\.md$/, '.html');
let markedPath;
try { markedPath = createRequire(import.meta.url).resolve('marked'); }
catch { markedPath = createRequire('/Users/zhou/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json').resolve('marked'); }
const { marked } = await import(pathToFileURL(markedPath).href);
const md = fs.readFileSync(source, 'utf8');
const escape = s => s.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
const title = md.match(/^# (.+)$/m)[1];
const pieces = md.split(/^## (.+)$/m);
const intro = pieces[0].replace(/^# .+\n+/, '');
const sections = [];
const diagrams = [];
function renderDiagram(match, src, alt) {
  src = decodeURI(src);
  if (!src.startsWith('./示意图/课程教学需求-20261015/')) return match;
  const file = path.resolve(path.dirname(source), src).replace(/\.png$/, '.svg');
  const svg = fs.readFileSync(file, 'utf8');
  const png = fs.readFileSync(file.replace(/\.svg$/, '.png'));
  const id = 'diagram-' + path.basename(file).slice(0, 2);
  const svgUri = 'data:image/svg+xml;base64,' + Buffer.from(svg).toString('base64');
  const pngUri = 'data:image/png;base64,' + png.toString('base64');
  diagrams.push({ id, title: alt });
  return '<figure class="diagram" id="' + id + '"><figcaption><strong>' + alt + '</strong><span class="diagram-tools"><button class="tool" type="button" data-enlarge="' + id + '" aria-label="放大查看' + alt + '">放大查看</button><a class="tool" data-format="svg" href="' + svgUri + '" download="' + escape(path.basename(file)) + '">保存SVG</a><a class="tool" href="' + pngUri + '" download="' + escape(path.basename(file, '.svg')) + '.png">保存PNG</a></span></figcaption><div class="diagram-canvas">' + svg + '</div></figure>';
}
const render = s => marked.parse(s, { gfm: true, breaks: false })
  .replace(/<p><img src="([^"]+)" alt="([^"]*)"\s*\/?><\/p>/g, renderDiagram)
  .replace(/<table>/g, '<div class="table-scroll" role="region" tabindex="0" aria-label="可横向滚动的数据表"><table>')
  .replace(/<\/table>/g, '</table></div>')
  .replace(/<td>(<strong>)?(P[012](?:-\d{2})?)(?=[ <])/g,
    (_, strong, value) => '<td>' + (strong || '') + '<span class="priority ' + value.slice(0, 2).toLowerCase() + '">' + value + '</span>')
  .replace(/<a href="(https?:[^\"]+)"/g, '<a target="_blank" rel="noopener noreferrer" href="$1"');
for (let i = 1; i < pieces.length; i += 2) {
  const index = (i + 1) / 2;
  let sub = 0;
  sections.push({ id: 'section-' + index, index, title: pieces[i], body: render(pieces[i + 1]).replace(/<h3>/g, () => '<h3 id="section-' + index + '-sub-' + (++sub) + '">') });
}
const diagramReferenceCount = (md.match(/!\[[^\]]+\]\(\.\/示意图\/课程教学需求-20261015\//g) || []).length;
if (diagrams.length !== diagramReferenceCount) throw new Error('示意图未完整嵌入HTML');
const acceptanceCount = (md.match(/^\| A\d{2} \|/gm) || []).length;
const p0Count = (md.match(/^\| P0-\d{2} \|/gm) || []).length;
const toc = sections.map(s => '<a href="#' + s.id + '" data-section="' + s.id + '"><span>' + String(s.index).padStart(2, '0') + '</span>' + escape(s.title.replace(/^[一二三四五六七八九十]+ /, '')) + '</a>').join('\n');
const diagramNav = diagrams.map(d => '<a href="#' + d.id + '">' + d.title + '</a>').join('');
const html = `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="应急管理本科课程教学与特殊案例分析的建设目标、服务对象、功能需求、优先级、实施步骤与验收要求。">
<title>${escape(title)} · 复兴小智</title>
<style>
.diagram-nav{display:flex;align-items:center;flex-wrap:wrap;gap:8px 18px;padding:15px 2px;font-size:12px}.diagram-nav strong{color:var(--navy);font-size:13px}.diagram-nav a{text-decoration:none}.diagram{margin:25px 0;border:1px solid var(--line);border-radius:10px;background:#fff;overflow:hidden;scroll-margin-top:90px}.diagram figcaption{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;background:#f4f8f8;padding:12px 15px;font-size:13px}.diagram-tools{display:flex;gap:7px;flex-wrap:wrap}.diagram-tools .tool{font-size:11px;padding:5px 9px}.diagram-canvas svg{width:100%;height:auto;display:block}.diagram-modal{width:min(96vw,1400px);max-width:96vw;max-height:94vh;padding:0;border:1px solid #bfd2d5;border-radius:12px;background:#fff;color:#183443}.diagram-modal::backdrop{background:#102c3bba}.diagram-modal header{display:flex;justify-content:space-between;align-items:center;gap:20px;padding:16px 20px;border-bottom:1px solid #dce7e9;position:sticky;top:0;background:white}.diagram-modal h2{font-size:20px}.diagram-modal-body{overflow:auto;max-height:78vh;padding:12px}.diagram-modal img{display:block;width:100%;min-width:850px;height:auto}.diagram-modal p{font-size:12px;color:#647b86;margin:8px 20px 16px}@media(max-width:850px){.diagram{scroll-margin-top:150px}.diagram figcaption{font-size:12px}.diagram-nav{gap:10px}.diagram-modal h2{font-size:16px}.diagram-modal img{min-width:850px}.diagram-modal header{padding:12px;gap:8px}}@media print{.diagram-nav,.diagram-tools,.diagram-modal{display:none!important}.diagram{break-inside:avoid;border:1px solid #ccdadd;border-radius:0;margin:12px 0}.diagram figcaption{background:white;padding:6px;font-size:10pt}.diagram-canvas svg{max-height:230mm}}
:root{--ink:#183443;--muted:#647b86;--teal:#087f82;--navy:#153c4d;--line:#dce7e9;--paper:#fff;--bg:#f4f7f8;--accent:#b9e5db}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:100px}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.85 -apple-system,BlinkMacSystemFont,"Hiragino Sans GB","PingFang SC","Microsoft YaHei",sans-serif}button,input{font:inherit}button,a,input,summary{ -webkit-tap-highlight-color:transparent}a{color:var(--teal);text-underline-offset:4px}a:focus-visible,button:focus-visible,input:focus-visible,summary:focus-visible,.table-scroll:focus-visible{outline:3px solid #d8a645;outline-offset:4px}button{cursor:pointer}button:disabled{cursor:default;opacity:.45}.skip{position:fixed;top:-80px;left:16px;z-index:10;background:white;padding:12px}.skip:focus{top:10px}
.sidebar{position:fixed;inset:0 auto 0 0;width:250px;background:#fff;border-right:1px solid var(--line);padding:28px 20px;overflow:auto;z-index:3}.brand{font-size:24px;font-weight:800;letter-spacing:2px;color:var(--navy)}.brand small{display:block;margin-top:3px;font-size:11px;font-weight:500;letter-spacing:.5px;color:var(--muted)}.sidebar summary{display:none}.toc-label{font-size:10px;letter-spacing:2px;color:#82969d;margin:30px 12px 12px}.sidebar nav a{display:flex;gap:11px;padding:9px 12px;margin:3px 0;border-radius:7px;text-decoration:none;color:#55717d;font-size:13px;line-height:1.55}.sidebar nav a span{font-size:10px;min-width:17px;line-height:2.1;color:#8ba0a7}.sidebar nav a:hover,.sidebar nav a[aria-current="location"]{background:#e9f5f1;color:#076e70}.sidebar nav a[aria-current="location"] span{color:#087f82}.sidebar-note{border-top:1px solid var(--line);margin-top:24px;padding:18px 12px;color:var(--muted);font-size:11px;line-height:1.9}
.layout{margin-left:250px;padding:32px 42px 70px;max-width:1530px}.hero{background:var(--navy);color:#fff;padding:38px 42px;border-radius:15px;position:relative;overflow:hidden}.hero:after{content:"";position:absolute;inset:0 0 0 auto;width:8px;background:var(--accent)}.eyebrow{font-size:11px;letter-spacing:2px;color:#b5dacf}.hero h1{font-size:clamp(28px,3vw,39px);line-height:1.45;max-width:850px;letter-spacing:1px;margin:13px 0 16px}.hero p{color:#c8dde3;max-width:800px;margin:0;font-size:14px}.hero-meta{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-top:24px;color:#b2ccd3;font-size:11px}.status{border:1px solid #6d9b9e;border-radius:4px;padding:2px 8px;color:#d2ece5}
.overview{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:20px 0}.overview a{background:white;border:1px solid var(--line);border-radius:10px;padding:17px 20px;text-decoration:none;color:var(--ink)}.overview a:hover{border-color:#80bbb4}.overview small{display:block;color:var(--muted);font-size:11px}.overview strong{display:block;margin:3px 0;font-size:18px;color:var(--teal)}.overview p{margin:0;font-size:12px;color:var(--muted)}
.toolbar{position:sticky;top:0;z-index:2;background:#f4f7f8f5;backdrop-filter:blur(12px);padding:13px 0;display:flex;gap:10px;align-items:center;border-bottom:1px solid var(--line);margin-bottom:22px}.search-wrap{position:relative;flex:1;min-width:0}.search-wrap input{width:100%;padding:10px 70px 10px 14px;border:1px solid #cadadd;border-radius:7px;background:white;color:var(--ink);font-size:13px}.search-wrap button{position:absolute;right:8px;top:7px;border:0;background:#eef4f4;color:#526f79;border-radius:4px;font-size:11px;padding:4px 8px}.tool{display:inline-flex;align-items:center;justify-content:center;padding:9px 13px;background:#fff;border:1px solid #cadadd;border-radius:7px;white-space:nowrap;font-size:12px;color:var(--ink);text-decoration:none}.tool.primary{background:var(--teal);border-color:var(--teal);color:white}.search-info{font-size:11px;color:var(--muted);margin:-10px 0 20px}.intro{background:#edf5f3;border-left:3px solid #72b8a9;padding:20px 24px;border-radius:0 8px 8px 0;margin:0 0 24px}.intro p{font-size:13px;margin:8px 0}.intro p:first-child{font-size:11px;color:var(--muted);margin-top:0}
.section{background:white;border:1px solid var(--line);border-radius:12px;padding:30px 32px;margin:0 0 22px;scroll-margin-top:90px}.section-head{display:flex;gap:15px;align-items:flex-start;border-bottom:1px solid var(--line);padding-bottom:19px;margin-bottom:22px}.section-number{font:12px/2.8 ui-monospace,SFMono-Regular,monospace;color:var(--teal)}h2{font-size:25px;line-height:1.45;margin:0;font-weight:750;color:var(--navy)}h3{font-size:18px;margin:30px 0 12px;line-height:1.6;scroll-margin-top:95px}p{margin:13px 0}strong{font-weight:700}ul,ol{padding-left:1.6em}li{margin:7px 0}li p{margin:5px 0}.section-body>p:last-child{margin-bottom:0}code{font-family:ui-monospace,SFMono-Regular,monospace;font-size:.88em;background:#eef3f5;border-radius:4px;padding:2px 5px;overflow-wrap:anywhere}.table-scroll{overflow-x:auto;margin:18px 0;border:1px solid var(--line);border-radius:8px;max-width:100%}table{width:100%;border-collapse:collapse;font-size:13px;line-height:1.8;table-layout:auto}th{text-align:left;background:#edf4f5;color:#365864;font-size:12px;font-weight:650;padding:12px 14px;border-bottom:1px solid #d2e1e4;vertical-align:top}td{padding:13px 14px;border-bottom:1px solid #e7eef0;vertical-align:top;min-width:120px;overflow-wrap:anywhere}td:first-child{font-weight:600;color:#284d5b}tbody tr:last-child td{border-bottom:0}tbody tr:nth-child(even){background:#fafcfc}.priority{display:inline-block;border-radius:4px;padding:1px 6px;font:600 11px/1.8 ui-monospace,SFMono-Regular,monospace;white-space:nowrap;margin-right:3px}.p0{background:#fff0d8;color:#8c5c14}.p1{background:#e3f0fb;color:#2c6588}.p2{background:#eef0f4;color:#647084}.empty{background:white;border:1px dashed #b9cdd1;border-radius:12px;padding:50px 25px;text-align:center}.empty strong{display:block;font-size:20px;margin-bottom:12px}.empty p{font-size:13px;color:var(--muted)}footer{font-size:12px;color:var(--muted);display:flex;justify-content:space-between;gap:20px;padding:8px 0}footer a{text-decoration:none}[hidden]{display:none!important}
@media(min-width:1550px){.layout{margin-right:auto}}@media(max-width:1100px){.layout{padding:25px}.sidebar{width:220px}.layout{margin-left:220px}.section{padding:25px}.hero{padding:30px}.overview a{padding:14px}}
@media(max-width:850px){.sidebar{position:relative;width:auto;padding:17px 20px;border-right:0;border-bottom:1px solid var(--line)}.brand{font-size:20px}.brand small{display:inline;margin-left:10px;font-size:10px}.sidebar details{margin-top:12px}.sidebar summary{display:block;cursor:pointer;font-size:13px;color:var(--teal)}.toc-label,.sidebar-note{display:none}.sidebar nav{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));margin-top:10px}.sidebar nav a{font-size:12px;padding:7px}.layout{margin-left:0;padding:20px}.hero{padding:26px}.hero h1{font-size:29px}.section{padding:24px}.overview strong{font-size:16px}.toolbar{flex-wrap:wrap}.search-wrap{flex-basis:100%}.toolbar .tool{flex:1}.section{scroll-margin-top:145px}h3{scroll-margin-top:145px}html{scroll-padding-top:145px}}
@media(max-width:500px){body{font-size:14px}.layout{padding:14px}.hero{padding:25px 23px}.hero h1{font-size:26px}.hero p{font-size:13px}.overview{gap:8px}.overview a{padding:12px 10px}.overview strong{font-size:14px}.overview p{font-size:10px}.overview small{font-size:10px}.section{padding:22px 18px}.section-head{gap:10px}h2{font-size:22px}h3{font-size:17px}.intro{padding:15px 18px}td,th{padding:11px;min-width:135px}.section-body>p,.section-body li{overflow-wrap:anywhere}.sidebar nav{grid-template-columns:1fr 1fr}footer{flex-direction:column;gap:5px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{@page{size:A4;margin:16mm 14mm}html{scroll-behavior:auto}body{background:white;color:#142d39;font-size:10pt;line-height:1.65}.sidebar,.toolbar,.overview,.search-info,.empty,footer,.skip{display:none!important}.layout{margin:0;padding:0;max-width:none}.hero{background:white;color:#142d39;border:0;border-bottom:2px solid #087f82;padding:0 0 16px;border-radius:0}.hero:after{display:none}.hero h1{font-size:23pt;margin:8px 0}.hero p,.hero-meta,.eyebrow{color:#365964}.hero-meta{margin-top:12px}.status{color:#365964;border-color:#a6c5c2}.intro{background:white;border:0;padding:8px 0;margin-bottom:15px}.intro p{font-size:9pt}.section,.section[hidden]{display:block!important;background:white;border:0;border-radius:0;padding:16px 0;margin:0;break-inside:auto;scroll-margin:0}.section-head{padding-bottom:7px;margin-bottom:10px;break-after:avoid}h2{font-size:17pt}h3{font-size:12pt;break-after:avoid;margin:17px 0 7px}.section-number{font-size:10pt}.table-scroll{overflow:visible;border:0;margin:10px 0;outline:none}table{font-size:9pt;line-height:1.55;table-layout:fixed}th,td{min-width:0!important;padding:7px 6px;overflow-wrap:anywhere;border:1px solid #ccdadd}thead{display:table-header-group}tr{break-inside:avoid}th{background:#edf4f5}p{orphans:3;widows:3}.priority{font-size:8pt;padding:0 3px}a{color:inherit;text-decoration:none}a[href^="http"]{text-decoration:underline}button{display:none}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
</style>
</head>
<body id="top">
<a class="skip" href="#content">跳到正文</a>
<aside class="sidebar"><div class="brand">复兴小智<small>课程教学 · 需求说明</small></div><details id="toc-panel" open><summary>展开或收起阅读目录</summary><div class="toc-label">CONTENTS / 阅读目录</div><nav aria-label="章节目录">${toc}</nav></details><div class="sidebar-note">课程教学为主线<br>特殊案例服务教师备课<br><br>本文为需求与实施规划。<br>具体功能以文中现状说明为准。</div></aside>
<main class="layout" id="content">
<header class="hero"><div class="eyebrow">复兴小智 / 教学建设</div><h1>${escape(title)}</h1><p>明确建设目标、服务对象与实施顺序，让教师能够备课、学生能够实践、学习成果能够评价。</p><div class="hero-meta"><span>2026.10.15</span><span class="status">需求规划 · 待实施</span><span>${sections.length}个章节 · ${p0Count}项P0任务 · ${acceptanceCount}项验收情境</span></div></header>
<div class="overview" aria-label="阅读重点"><a href="#section-1"><small>建设目标</small><strong>课程实践先行</strong><p>先完整开展一堂案例课</p></a><a href="#section-6"><small>特殊案例</small><strong>分析转成任务</strong><p>教师审定后用于课堂</p></a><a href="#section-11"><small>实施顺序</small><strong>P0 → P1 → P2</strong><p>课堂、案例、课程扩展</p></a></div>
<nav class="diagram-nav" aria-label="示意图导航"><strong>五张图看懂方案</strong>${diagramNav}</nav>
<div class="toolbar"><div class="search-wrap"><label for="search" class="sr-only" style="position:absolute;clip:rect(0,0,0,0);width:1px;height:1px;overflow:hidden">搜索文档章节</label><input type="search" id="search" placeholder="搜索目标、角色、P0任务、验收…" autocomplete="off"><button type="button" id="clear" disabled>清空</button></div><a class="tool" href="${encodeURI(path.basename(source))}" download>下载 Markdown</a><button class="tool primary" type="button" id="print">打印全文 / 存为 PDF</button></div>
<div class="search-info" id="search-info" role="status" aria-live="polite">全文共${sections.length}个章节，可使用左侧目录定位。</div>
<div class="intro" id="intro">${render(intro)}</div>
<div class="empty" id="empty" hidden><strong>没有找到匹配章节</strong><p>试试“课程”“P0”“AI”或“验收”，也可以清空搜索恢复全文。</p><button class="tool" id="reset-empty" type="button">恢复全文</button></div>
<article id="document">${sections.map(s => `<section class="section" id="${s.id}" aria-labelledby="${s.id}-title"><div class="section-head"><span class="section-number">${String(s.index).padStart(2, '0')}</span><h2 id="${s.id}-title">${escape(s.title.replace(/^[一二三四五六七八九十]+ /, ''))}</h2></div><div class="section-body">${s.body}</div></section>`).join('\n')}</article>
<footer><span>正文由同名 Markdown 生成 · 本地阅读版</span><a href="#top">返回顶部 ↑</a></footer>
</main>
<dialog class="diagram-modal" id="diagram-modal" aria-labelledby="diagram-modal-title"><header><h2 id="diagram-modal-title">示意图</h2><button class="tool" id="close-diagram" type="button">关闭</button></header><div class="diagram-modal-body"><img id="diagram-modal-image" alt=""></div><p>窄屏可横向滚动查看；按 Esc 或点击“关闭”返回正文。</p></dialog>
<script>
const sections=Array.from(document.querySelectorAll('.section'));
const links=Array.from(document.querySelectorAll('nav a[data-section]'));
const search=document.getElementById('search');
const info=document.getElementById('search-info');
const clear=document.getElementById('clear');
const originalInfo=info.textContent;
const sourceTexts=sections.map(s=>s.textContent.toLocaleLowerCase());
function filter(){
 const query=search.value.trim().toLocaleLowerCase();
 let count=0;
 sections.forEach((s,i)=>{const show=!query||sourceTexts[i].includes(query);s.hidden=!show;links[i].hidden=!show;if(show)count++;});
 clear.disabled=!search.value;
 document.getElementById('empty').hidden=count!==0;
 document.getElementById('intro').hidden=!!query;
 info.textContent=query?'匹配 '+count+' / '+sections.length+' 个章节。打印将包含完整正文。':originalInfo;
}
function reset(){search.value='';filter();}
search.addEventListener('input',filter);
search.addEventListener('keydown',e=>{if(e.key==='Escape'){reset();search.focus();}});
clear.addEventListener('click',()=>{reset();search.focus();});
document.getElementById('reset-empty').addEventListener('click',()=>{reset();search.focus();});
document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',()=>{const target=document.getElementById(a.hash.slice(1));if(target?.hidden||target?.closest('.section[hidden]'))reset();if(matchMedia('(max-width:850px)').matches)document.getElementById('toc-panel').open=false;}));
const diagramModal=document.getElementById('diagram-modal');
document.querySelectorAll('[data-enlarge]').forEach(button=>button.addEventListener('click',()=>{const figure=document.getElementById(button.dataset.enlarge);const label=figure.querySelector('figcaption strong').textContent;document.getElementById('diagram-modal-title').textContent=label;const img=document.getElementById('diagram-modal-image');img.src=figure.querySelector('[data-format="svg"]').href;img.alt=label;diagramModal.showModal();}));
document.getElementById('close-diagram').addEventListener('click',()=>diagramModal.close());
const observer=new IntersectionObserver(entries=>{for(const entry of entries){if(entry.isIntersecting){links.forEach(a=>{if(a.dataset.section===entry.target.id)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');});}}},{rootMargin:'-90px 0px -65% 0px'});
sections.forEach(s=>observer.observe(s));
if(matchMedia('(max-width:850px)').matches)document.getElementById('toc-panel').open=false;
let printQuery=null;
window.addEventListener('beforeprint',()=>{printQuery=search.value;reset();});
window.addEventListener('afterprint',()=>{if(printQuery!==null){search.value=printQuery;printQuery=null;filter();}});
document.getElementById('print').addEventListener('click',()=>window.print());
</script>
</body>
</html>`;
fs.writeFileSync(output, html, 'utf8');
console.log(JSON.stringify({ output, sections: sections.length, acceptanceCount, p0Count, bytes: Buffer.byteLength(html) }));
