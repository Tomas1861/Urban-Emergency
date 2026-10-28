import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const source = path.join(root, '应急教学实践系统/docs/应急案例教研系统介绍与最初设计需求-20261028.md');
const output = source.replace(/\.md$/, '.html');
let markedPath;
try { markedPath = createRequire(import.meta.url).resolve('marked'); }
catch { markedPath = createRequire('/Users/zhou/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json').resolve('marked'); }
const { marked } = await import(pathToFileURL(markedPath).href);
const escape = value => value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
const md = fs.readFileSync(source, 'utf8');
const title = md.match(/^# (.+)$/m)?.[1];
if (!title) throw new Error('缺少文档标题');
const pieces = md.split(/^## (.+)$/m);
const render = text => marked.parse(text, { gfm: true, breaks: false })
  .replaceAll('<table>', '<div class="table-scroll" role="region" tabindex="0" aria-label="可横向滚动的表格"><table>')
  .replaceAll('</table>', '</table></div>');
const intro = render(pieces[0].replace(/^# .+\n+/, '').replace(/^2026年10月28日[^\n]*\n+/, ''));
const sections = [];
for (let i = 1; i < pieces.length; i += 2) {
  sections.push({ id: `section-${(i + 1) / 2}`, title: pieces[i].trim(), body: render(pieces[i + 1]) });
}
const toc = sections.map((s, i) => `<a href="#${s.id}" data-section="${s.id}"><span>${String(i + 1).padStart(2, '0')}</span>${escape(s.title.replace(/^[一二三四五六七八九十]+ /, ''))}</a>`).join('');
const steps = ['案例材料', '教师备课分析', '任务设计与审核', '分阶段课堂实践', '评价与复盘'];
const html = `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="应急案例教研的最初设计需求、当前功能、师生教学流程、课堂示例、AI作用及待建设能力。">
<title>${escape(title)}</title>
<style>
:root{--ink:#19382f;--muted:#5b7068;--teal:#126a59;--line:#d8e4dd;--bg:#f3f6f3;--soft:#edf5f0}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:28px}body{margin:0;color:var(--ink);background:var(--bg);font:16px/1.95 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif}a{color:var(--teal);text-underline-offset:3px}button,input{font:inherit}button{cursor:pointer}a:focus-visible,button:focus-visible,input:focus-visible,.table-scroll:focus-visible{outline:3px solid #b47a26;outline-offset:3px}button,.button{border:1px solid #b9cdc1;border-radius:6px;padding:7px 12px;color:var(--ink);background:#fff;text-decoration:none;font-size:13px}button:hover,.button:hover{background:var(--soft)}.primary{background:var(--teal);border-color:var(--teal);color:white}.primary:hover{background:#095442}.skip{position:fixed;left:12px;top:-80px;background:white;padding:10px;z-index:5}.skip:focus{top:12px}
.sidebar{position:fixed;left:0;top:0;bottom:0;width:260px;background:#fff;border-right:1px solid var(--line);padding:30px 22px;overflow-y:auto}.brand{font-size:21px;font-weight:750;letter-spacing:.04em}.brand small{display:block;font-size:12px;font-weight:400;color:var(--muted);letter-spacing:0;margin-top:5px}.sidebar details{margin-top:34px}.sidebar summary{font-size:13px;color:var(--muted);cursor:pointer}.sidebar nav{display:flex;flex-direction:column;margin-top:14px;gap:5px}.sidebar nav a{display:flex;gap:10px;padding:10px 8px;border-radius:5px;font-size:13px;line-height:1.65;text-decoration:none}.sidebar nav a:hover{background:var(--soft)}nav a span{font-size:11px;color:#7b9388;padding-top:2px}.sidebar-note{border-top:1px solid var(--line);margin-top:26px;padding-top:18px;color:var(--muted);font-size:12px;line-height:1.9}
.layout{max-width:1390px;margin-left:260px;padding:38px 46px 34px}.hero{padding:36px 40px 30px;background:#183f33;color:#fff;border-radius:12px}.eyebrow{font-size:12px;letter-spacing:.14em;color:#c3d9cb}.hero h1{font-size:clamp(27px,3vw,37px);font-weight:650;line-height:1.45;letter-spacing:.02em;margin:12px 0 16px;max-width:760px}.hero p{margin:0;color:#dbe8df;max-width:700px;font-size:15px}.meta{display:flex;flex-wrap:wrap;gap:10px 20px;margin-top:23px;color:#c3d9cb;font-size:12px}.jump-links{display:flex;flex-wrap:wrap;gap:9px;margin:20px 0}.jump-links a{background:white;border:1px solid var(--line);border-radius:20px;padding:5px 14px;font-size:13px;text-decoration:none}.toolbar{display:flex;align-items:center;flex-wrap:wrap;gap:9px;margin:20px 0 8px}.search-wrap{display:flex;flex:1;min-width:200px;gap:8px}.search-wrap input{min-width:0;width:100%;background:white;border:1px solid #b9cdc1;border-radius:6px;padding:9px 12px;font-size:14px}.toolbar button{white-space:nowrap}.search-info{font-size:12px;color:var(--muted);margin-bottom:22px}.intro{padding:4px 4px 10px}.intro p:first-child{font-size:18px;line-height:1.95}.intro p{margin:12px 0 18px}.flow{list-style:none;padding:0;margin:12px 0 30px;display:grid;grid-template-columns:repeat(5,1fr);gap:9px}.flow li{padding:16px 10px;background:#fff;border:1px solid var(--line);border-radius:7px;font-size:13px;line-height:1.6}.flow span{display:block;font-size:11px;color:var(--muted);margin-bottom:7px}.flow li:last-child{background:#e6f1e9;border-color:#abc9b4}.section{background:white;border:1px solid var(--line);border-radius:10px;padding:29px 34px;margin-bottom:22px;scroll-margin-top:24px}.section-head{display:flex;align-items:baseline;gap:13px;border-bottom:1px solid var(--line);padding-bottom:15px;margin-bottom:22px}.section-number{font-size:13px;color:var(--teal);font-weight:650}.section h2{font-size:24px;line-height:1.5;margin:0;font-weight:650}.section h3{font-size:18px;line-height:1.6;margin:28px 0 12px;color:#245b45}.section p,.section li{overflow-wrap:anywhere}.section p{margin:12px 0 18px}.section li{padding-left:3px;margin-bottom:10px}ol,ul{padding-left:24px}strong{font-weight:650}.table-scroll{overflow-x:auto;margin:20px 0 24px;border:1px solid var(--line);border-radius:7px}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.85}th,td{text-align:left;vertical-align:top;padding:14px 15px;border-bottom:1px solid var(--line);min-width:150px}th{background:var(--soft);font-weight:650}td:first-child{font-weight:550;min-width:150px}tr:last-child td{border-bottom:0}tbody tr:nth-child(even){background:#fbfcfa}.empty{padding:25px;background:#fff;border:1px dashed #b9cdc1;border-radius:8px;margin-bottom:22px}.empty p{color:var(--muted)}footer{display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px;padding:10px 2px;color:var(--muted);font-size:12px}.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}[hidden]{display:none!important}
@media(min-width:1600px){.layout{margin-left:calc(260px + (100vw - 1600px)/2)}}
@media(max-width:1100px){.sidebar{width:225px;padding:25px 17px}.layout{margin-left:225px;padding:26px}.hero{padding:28px}.section{padding:25px}.flow{gap:6px}.flow li{padding:12px 8px}}
@media(max-width:800px){body{font-size:15px}.sidebar{position:static;width:auto;padding:18px 20px;border-right:0;border-bottom:1px solid var(--line)}.brand{font-size:18px}.brand small{display:inline;margin-left:12px}.sidebar details{margin-top:15px}.sidebar nav{display:grid;grid-template-columns:1fr 1fr;gap:3px}.sidebar nav a{font-size:12px;padding:7px 4px}.sidebar-note{display:none}.layout{margin:0;padding:20px 14px}.hero{padding:24px 22px;border-radius:8px}.hero h1{font-size:27px}.hero p{font-size:14px}.jump-links{gap:7px}.jump-links a{padding:4px 10px;font-size:12px}.section{padding:22px 18px;border-radius:8px}.section h2{font-size:21px}.section h3{font-size:17px}.section-head{gap:10px}.flow{grid-template-columns:repeat(2,1fr)}.flow li:last-child{grid-column:1/-1}.flow li{padding:12px}.flow span{display:inline;margin-right:10px}.intro p:first-child{font-size:16px}.toolbar{align-items:stretch}.search-wrap{flex-basis:100%}.table-scroll{margin-left:0;margin-right:0}table{font-size:13px}th,td{padding:12px;min-width:160px}footer{font-size:11px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{@page{size:A4;margin:16mm 14mm}body{background:white;color:#16392c;font-size:10pt;line-height:1.65}.sidebar,.toolbar,.search-info,.jump-links,.skip,.empty,footer{display:none!important}.layout{margin:0;padding:0;max-width:none}.hero{color:#16392c;background:#fff;border:0;border-bottom:2px solid #126a59;border-radius:0;padding:0 0 14px}.hero h1{font-size:24pt}.hero p,.eyebrow,.meta{color:#456b58}.meta{margin-top:10px}.intro{padding:8px 0}.intro p:first-child{font-size:11pt}.flow{display:grid;grid-template-columns:repeat(5,1fr);gap:5px;margin:8px 0 16px;break-inside:avoid}.flow li,.flow li:last-child{grid-column:auto;padding:8px;font-size:8pt;background:white}.flow span{display:block}.section,.section[hidden]{display:block!important;border:0;border-radius:0;padding:14px 0 8px;margin:0}.section-head{padding-bottom:8px;margin-bottom:12px;break-after:avoid}.section h2{font-size:16pt}.section h3{font-size:12pt;break-after:avoid;margin:18px 0 8px}.section p{margin:8px 0 12px}.table-scroll{overflow:visible;border:0;border-radius:0;margin:12px 0}table{table-layout:fixed;font-size:8.5pt;line-height:1.6}th,td,td:first-child{min-width:0;padding:7px;border:1px solid #c8d8cd;overflow-wrap:anywhere}thead{display:table-header-group}tr{break-inside:avoid}p{orphans:3;widows:3}a{color:inherit;text-decoration:none}button{display:none}*{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
</style>
</head>
<body id="top">
<a class="skip" href="#content">跳到正文</a>
<aside class="sidebar"><div class="brand">应急案例教研<small>系统介绍与设计需求</small></div><details open><summary>阅读目录</summary><nav aria-label="章节目录">${toc}</nav></details><p class="sidebar-note">面向应急管理本科课程<br>案例备课与课程实践<br><br>原始需求与当前能力分别说明<br>更新于 2026年10月28日</p></aside>
<main class="layout" id="content">
<header class="hero"><div class="eyebrow">应急管理本科课程 · 独立教学系统</div><h1>${escape(title)}</h1><p>了解系统为什么建设，教师和学生怎样使用，以及当前已经实现哪些功能。</p><div class="meta"><span>2026年10月28日</span><span>面向任课教师、课程负责人及项目交流人员</span><span>${sections.length}个章节</span></div></header>
<nav class="jump-links" aria-label="重点阅读"><a href="#section-1">最初设计需求</a><a href="#section-3">教师备课</a><a href="#section-4">课堂实践</a><a href="#section-8">当前能力与后续建设</a></nav>
<div class="toolbar"><div class="search-wrap"><label class="sr-only" for="search">搜索文档章节</label><input id="search" type="search" placeholder="搜索功能、设计需求、AI、评价……" autocomplete="off"><button id="clear" type="button" disabled>清空</button></div><a class="button" href="${encodeURI(path.basename(source))}" download>Markdown原稿</a><button id="print" class="primary" type="button">打印全文</button></div>
<p class="search-info" id="search-info" role="status" aria-live="polite">全文共${sections.length}个章节，可用目录定位或搜索。</p>
<div class="intro">${intro}</div>
<ol class="flow" aria-label="系统主要工作流程">${steps.map((step, i) => `<li><span>${String(i + 1).padStart(2, '0')}</span>${step}</li>`).join('')}</ol>
<div class="empty" id="empty" hidden><strong>没有匹配的章节</strong><p>可尝试“备课”“学生”或“评价”，也可以清空搜索恢复全文。</p><button id="reset" type="button">恢复全文</button></div>
<article>${sections.map((s, i) => `<section class="section" id="${s.id}" aria-labelledby="${s.id}-title"><div class="section-head"><span class="section-number">${String(i + 1).padStart(2, '0')}</span><h2 id="${s.id}-title">${escape(s.title.replace(/^[一二三四五六七八九十]+ /, ''))}</h2></div>${s.body}</section>`).join('\n')}</article>
<footer><span>由同名Markdown生成 · 可离线阅读 · 支持全文打印</span><a href="#top">返回顶部 ↑</a></footer>
</main>
<script>
const sections=Array.from(document.querySelectorAll('.section'));
const links=Array.from(document.querySelectorAll('[data-section]'));
const search=document.getElementById('search');
const clear=document.getElementById('clear');
const info=document.getElementById('search-info');
const texts=sections.map(s=>s.textContent.toLocaleLowerCase());
function filter(){const q=search.value.trim().toLocaleLowerCase();let count=0;sections.forEach((s,i)=>{const show=!q||texts[i].includes(q);s.hidden=!show;links[i].hidden=!show;if(show)count++;});clear.disabled=!search.value;document.getElementById('empty').hidden=count!==0;info.textContent=q?'找到 '+count+' 个相关章节。':'全文共'+sections.length+'个章节，可用目录定位或搜索。';}
function reset(){search.value='';filter();}
search.addEventListener('input',filter);clear.addEventListener('click',()=>{reset();search.focus();});document.getElementById('reset').addEventListener('click',()=>{reset();search.focus();});
function revealTarget(){const target=document.getElementById(location.hash.slice(1));if(target?.classList.contains('section')&&target.hidden){reset();target.scrollIntoView();}}
document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',()=>{if(a.hash)reset();}));
window.addEventListener('hashchange',revealTarget);revealTarget();
document.getElementById('print').addEventListener('click',()=>window.print());
</script>
</body>
</html>`;
fs.writeFileSync(output, html);
console.log(JSON.stringify({ source, output, sections: sections.length, tables: (md.match(/^\| ---/gm) || []).length }));
