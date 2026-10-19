import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const out = path.join(root, '文档/示意图/复兴小智总体架构-汇报版-20261019');
const cache = path.join(root, '.codex-build/fuxing-executive-20261019');
fs.mkdirSync(out, { recursive: true });
fs.mkdirSync(cache, { recursive: true });
fs.writeFileSync(path.join(cache, 'fonts.conf'), `<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd"><fontconfig><dir>/System/Library/Fonts</dir><dir>/Library/Fonts</dir><cachedir>${cache}/font-cache</cachedir></fontconfig>`);
process.env.FONTCONFIG_FILE = path.join(cache, 'fonts.conf');
const require = createRequire('/Users/zhou/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json');
const sharp = require('sharp');

const C = { ink: '#152F50', text: '#304D68', muted: '#718397', teal: '#087F82', gold: '#A87E3F', line: '#C7D6E5', navy: '#174B78', pale: '#F4F8FC', tealPale: '#F0F8F7' };
const parts = [], records = [];
const esc = v => String(v).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
function rect(x, y, w, h, fill, stroke = 'none', sw = 1, radius = 0, extra = '') {
  parts.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${radius}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" ${extra}/>`);
}
function text(x, y, value, size = 28, weight = 500, color = C.ink, anchor = 'start', lh = size * 1.4, bounds = null) {
  const id = `label-${records.length}`;
  records.push({ id, text: value, bounds });
  parts.push(`<text id="${id}" x="${x}" y="${y}" font-size="${size}" font-weight="${weight}" fill="${color}" text-anchor="${anchor}">${String(value).split('\n').map((v, i) => `<tspan x="${x}" dy="${i ? lh : 0}">${esc(v)}</tspan>`).join('')}</text>`);
}
function line(d, color = C.navy, arrow = false, sw = 3, dashed = false, start = false) {
  const marker = color === C.teal ? 'teal' : color === C.gold ? 'gold' : 'blue';
  parts.push(`<path d="${d}" fill="none" stroke="${color}" stroke-width="${sw}" stroke-linejoin="round" stroke-linecap="round" ${arrow ? `marker-end="url(#${marker}-arrow)"` : ''} ${start ? `marker-start="url(#${marker}-back)"` : ''} ${dashed ? 'stroke-dasharray="6 9"' : ''}/>`);
}
function circle(x, y, r, fill, stroke = 'none', sw = 1, extra = '') {
  parts.push(`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" ${extra}/>`);
}
function section(x, y, no, title, subtitle, color) {
  text(x, y, no, 23, 750, color);
  text(x, y + 52, title, 39, 850, color);
  rect(x, y + 73, 52, 4, color);
  text(x, y + 117, subtitle, 25, 500, C.muted);
}
function source(x, y, title, detail, icon) {
  rect(x, y, 450, 109, 'white', '#D5E1ED', 1.5, 13);
  rect(x + 17, y + 19, 68, 68, '#EFF4FA', 'none', 0, 12);
  line(`M${x + 106} ${y + 26}V${y + 80}`, '#DCE6F0', false, 1.5);
  icon(x + 51, y + 53);
  text(x + 129, y + 44, title, 29, 750);
  text(x + 129, y + 81, detail, 23, 500, C.muted, 'start', 32, { x: x + 123, y: y + 54, w: 310, h: 41 });
}
function building(x, y) {
  line(`M${x - 20} ${y + 21}V${y - 17}H${x + 5}V${y + 21}M${x + 5} ${y - 7}H${x + 21}V${y + 21}M${x - 25} ${y + 21}H${x + 26}M${x - 13} ${y - 7}H${x - 3}M${x - 13} ${y + 4}H${x - 3}M${x - 13} ${y + 14}H${x - 3}M${x + 10} ${y + 5}H${x + 16}M${x + 10} ${y + 14}H${x + 16}`, C.navy, false, 2.4);
}
function pulse(x, y) {
  line(`M${x - 27} ${y + 3}H${x - 17}L${x - 9} ${y - 15}L${x + 2} ${y + 18}L${x + 11} ${y - 4}L${x + 17} ${y + 3}H${x + 27}`, C.navy, false, 2.7);
}
function processIcon(x, y) {
  [[-22, -15], [10, -15], [-6, 15]].forEach(([a, b]) => rect(x + a - 8, y + b - 6, 19, 15, 'none', C.navy, 2, 3));
  line(`M${x - 11} ${y - 14}H${x + 2}M${x - 20} ${y - 6}V${y + 15}H${x - 14}M${x + 19} ${y - 6}V${y + 15}H${x + 6}`, C.navy, false, 2);
}
function action(x, y, number, title, detail) {
  circle(x + 30, y + 36, 27, '#ECF6F5', '#B3D8D3', 1.3);
  text(x + 30, y + 45, number, 25, 750, C.teal, 'middle');
  text(x + 82, y + 34, title, 30, 800, C.teal);
  text(x + 82, y + 73, detail, 24, 500, C.muted);
}
function capability(x, y, title, subtitle, color = C.navy) {
  rect(x, y, 292, 106, 'white', '#ADC6DD', 1.8, 14, 'filter="url(#soft-shadow)"');
  rect(x + 22, y + 21, 4, 61, color, 'none', 0, 2);
  text(x + 49, y + 44, title, 31, 850, color);
  text(x + 49, y + 82, subtitle, 23, 500, C.muted, 'start', 31, { x: x + 44, y: y + 54, w: 231, h: 44 });
}

parts.push(`<svg xmlns="http://www.w3.org/2000/svg" width="2560" height="1440" viewBox="0 0 2560 1440" role="img" aria-labelledby="title desc">
<title id="title">复兴小智：面向复杂应急情境的智能协同决策中枢</title>
<desc id="desc">汇报版总体架构：以复兴小智为中央认知中枢，通过情境建模、知识增强、策略生成和行动编排四项能力，连接左侧活动、现场和业务进程信息与右侧研判决策、组织调度、岗位协作、独立验收。下方业务本体、知识经验、专业智能体及证据版本共同支撑，执行反馈和审核后的经验积累形成闭环。人工承担决定、执行、审核和验收责任。</desc>
<defs>
<linearGradient id="background" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".7" stop-color="#FAFCFF"/><stop offset="1" stop-color="#F4F9FB"/></linearGradient>
<radialGradient id="halo"><stop offset="0" stop-color="#E0EDF8" stop-opacity=".9"/><stop offset=".64" stop-color="#E8F1FA" stop-opacity=".6"/><stop offset="1" stop-color="#F4F8FC" stop-opacity="0"/></radialGradient>
<linearGradient id="brain" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#214E79"/><stop offset=".55" stop-color="#163C63"/><stop offset="1" stop-color="#0C6870"/></linearGradient>
<linearGradient id="memory" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#EBF2FA"/><stop offset=".55" stop-color="#F6F9FC"/><stop offset="1" stop-color="#EBF5F3"/></linearGradient>
<filter id="soft-shadow" x="-20%" y="-30%" width="140%" height="170%"><feDropShadow dx="0" dy="5" stdDeviation="8" flood-color="#294B6C" flood-opacity=".08"/></filter>
${[['blue', C.navy], ['teal', C.teal], ['gold', C.gold]].map(([id, color]) => `<marker id="${id}-arrow" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="12" markerHeight="12" orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0L12 6L0 12Z" fill="${color}"/></marker><marker id="${id}-back" viewBox="0 0 12 12" refX="1" refY="6" markerWidth="12" markerHeight="12" orient="auto" markerUnits="userSpaceOnUse"><path d="M12 0L0 6L12 12Z" fill="${color}"/></marker>`).join('')}
</defs><g font-family="Hiragino Sans GB, PingFang SC, Microsoft YaHei, sans-serif"><rect width="2560" height="1440" fill="url(#background)"/>`);

// 以产品身份和总体命题作为第一视觉层级。
text(88, 68, 'FUXING XIAOZHI   /   EMERGENCY INTELLIGENCE', 21, 650, C.muted);
text(84, 164, '复兴小智', 86, 900);
rect(483, 99, 3, 69, '#CAD7E4');
text(527, 127, '面向复杂应急情境的', 36, 600, C.text);
text(527, 178, '智能协同决策中枢', 43, 850);
text(2468, 114, '人智协同', 29, 800, C.teal, 'end');
text(2468, 157, '证据驱动  /  经验积累', 24, 500, C.muted, 'end');
line('M88 211H2472', '#D6E1EC', false, 1.8);
text(88, 267, '以业务本体组织情境，以知识增强支撑决策，以协同行动贯通处置，以经验积累反哺后续任务', 30, 600, C.text);

// 中央认知环；连接先绘制，避免穿过文字。
circle(1280, 728, 475, 'url(#halo)');
circle(1280, 728, 353, 'none', '#CCDBE9', 1.6);
circle(1280, 728, 298, 'none', '#D0DEEB', 1.5, 'stroke-dasharray="4 10"');
circle(1280, 728, 237, 'none', '#C4D8E8', 1.3);
line('M1056 455A353 353 0 0 1 1527 475', C.navy, true, 3.1);
line('M1558 948A353 353 0 0 1 1032 978', C.teal, true, 3.1);
line('M1280 479V517', C.navy, true, 2.5);
line('M1066 728H1050', C.navy, true, 2.5, false, true);
line('M1494 728H1510', C.teal, true, 2.5, false, true);
line('M1280 939V978', C.teal, true, 2.5);

// 左侧：信息域，采用留白和简洁线性图标。
section(88, 368, '01   SITUATIONAL AWARENESS', '多源情境感知', '建立可追溯的活动与现场上下文', C.navy);
source(88, 525, '活动情境', '活动 · 场地 · 资源 · 职责', building);
source(88, 656, '现场态势', '事件 · 记录 · 照片 · 气象', pulse);
source(88, 787, '业务进程', '核实 · 方案 · 任务 · 结果', processIcon);
text(88, 954, '让事实、状态与信息缺口进入同一业务视野', 25, 600, C.text);
line('M551 725H768', C.navy, true, 3.1);
text(648, 687, '情境汇聚', 25, 750, C.navy, 'middle');

// 四项上层能力，形成围绕中枢的认知与行动回路。
capability(1134, 373, '情境建模', '事件结构 · 对象关联');
capability(774, 675, '知识增强', '依据检索 · 经验调用');
capability(1494, 675, '策略生成', '风险研判 · 方案构建', C.teal);
capability(1134, 978, '行动编排', '岗位任务 · 执行约束', C.teal);

// 核心采用神经网络式矢量标识，原生形状可编辑。
circle(1280, 728, 211, '#FFFFFF', '#D2E3EE', 2);
circle(1280, 728, 199, 'url(#brain)', 'none', 0, 'filter="url(#soft-shadow)"');
circle(1280, 728, 188, 'none', '#8CBABF', 1, 'stroke-opacity=".32"');
parts.push(`<g transform="translate(1280 645) scale(1.12)">
<path d="M-3-45C-15-65-45-60-49-42C-72-44-88-23-76-3C-92 15-78 39-57 38C-48 59-19 60-3 43M3-45C15-65 45-60 49-42C72-44 88-23 76-3C92 15 78 39 57 38C48 59 19 60 3 43" fill="none" stroke="#A9D7DB" stroke-width="2.8" stroke-linecap="round"/>
<path d="M0-43V43M-49-40L-29-20L-51 3L-27 24L-4 7M-74-3L-51 3M-57 37L-27 24M-29-20L-4-9M49-40L29-20L51 3L27 24L4 7M74-3L51 3M57 37L27 24M29-20L4-9M-27 24L-10 44M27 24L10 44" fill="none" stroke="#8FCDD1" stroke-width="2" stroke-linecap="round"/>
${[[-49,-40],[-29,-20],[-51,3],[-27,24],[-4,7],[49,-40],[29,-20],[51,3],[27,24],[4,7],[0,-43],[0,43]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="4" fill="#C6F0E8"/>`).join('')}</g>`);
text(1280, 765, '复兴小智', 51, 850, 'white', 'middle');
text(1280, 811, '认知与协同决策中枢', 29, 650, '#D7ECEF', 'middle');

// 右侧：组织与行动域，强调人智协同关系。
section(1940, 368, '02   HUMAN–AI COLLABORATION', '人智协同处置', '将智能建议转化为有责任的组织行动', C.teal);
line('M1970 582V918', '#C2DDDA', false, 2);
action(1940, 531, '1', '研判决策', '核实与改写 · 独立审核');
action(1940, 641, '2', '组织调度', '任务确认 · 责任到人');
action(1940, 751, '3', '岗位协作', '按步骤执行 · 现场反馈');
action(1940, 861, '4', '独立验收', '证据核验 · 补证与退回');
line('M1799 725H1926', C.teal, true, 3.1);
text(1863, 673, '决策支持', 25, 750, C.teal, 'middle');

// 执行反馈与经验积累：两条回路分别明确修订与记忆。
line('M2180 974V1133H1555L1460 1064', C.teal, true, 2.9);
rect(1702, 1109, 412, 44, '#FBFDFE');
text(1908, 1140, '执行反馈 → 情境更新与方案修订', 25, 750, C.teal, 'middle');
line('M405 1010V1133H1050L1103 1064', C.gold, false, 2.5, false, true);
rect(472, 1109, 526, 44, '#FBFDFE');
text(735, 1140, '经验积累 → 审核、发布与条件复用', 25, 750, C.gold, 'middle');

// 技术与业务底座，四个稳定支撑要素。
rect(88, 1201, 2384, 133, 'url(#memory)', '#D2E0EB', 1.6, 14);
const foundation = [
  ['业务本体', 'ONTOLOGY', '统一活动、任务与证据关系'],
  ['知识与经验', 'KNOWLEDGE', '来源明确 · 版本可溯 · 按条件复用'],
  ['专业智能体', 'AGENTS', '分析 · 生成 · 分解 · 复盘提炼'],
  ['证据与版本', 'EVIDENCE', '引用定位 · 操作留痕 · 历史快照'],
];
foundation.forEach(([title, english, detail], i) => {
  const x = 110 + i * 596;
  if (i) line(`M${x-10} 1226V1308`, '#CEDCE8', false, 1.4);
  text(x + 280, 1240, english, 17, 700, C.muted, 'middle');
  text(x + 280, 1278, title, 30, 800, C.navy, 'middle');
  text(x + 280, 1314, detail, 23, 500, C.text, 'middle');
});

text(90, 1390, '人智分工', 25, 800, C.navy);
text(239, 1390, '小智形成认知与建议  ｜  人员承担决策、执行、审核与验收责任', 26, 550, C.text);
text(2470, 1390, '总体能力架构  /  2026.10', 21, 500, C.muted, 'end');
parts.push('</g></svg>');

const name = '复兴小智-智能协同决策中枢-总体架构';
const svg = parts.join('\n');
fs.writeFileSync(path.join(out, name + '.svg'), svg);
await sharp(Buffer.from(svg), { density: 144 }).png().toFile(path.join(out, name + '.png'));
await sharp(Buffer.from(svg)).resize(1920).png().toFile(path.join(cache, 'preview.png'));
fs.writeFileSync(path.join(cache, 'text-layout.json'), JSON.stringify(records, null, 2));

// 同一套可编辑矢量结构，另提供深色路演配色。
const darkPalette = new Map([
  ['#FFFFFF', '#071827'], ['#FAFCFF', '#071B2C'], ['#F4F9FB', '#0A2432'],
  [C.ink, '#EDF4FC'], [C.text, '#B9CDE1'], [C.muted, '#8FA7BD'],
  [C.navy, '#A8D8FF'], [C.teal, '#5BE1CC'], [C.gold, '#D8B77D'],
  ['#E0EDF8', '#0E4555'], ['#E8F1FA', '#164451'], ['#F4F8FC', '#091D30'],
  ['#D6E1EC', '#29465F'], ['#CAD7E4', '#29465F'],
  ['#CCDBE9', '#23455E'], ['#D0DEEB', '#20455E'], ['#C4D8E8', '#2B526A'],
  ['#D5E1ED', '#274960'], ['#EFF4FA', '#153C55'], ['#DCE6F0', '#284C66'],
  ['#ADC6DD', '#416B88'], ['#D2E3EE', '#4D7B96'], ['#8CBABF', '#7ECAC8'],
  ['#ECF6F5', '#123D42'], ['#B3D8D3', '#2B6F6D'], ['#C2DDDA', '#31595C'],
  ['#FBFDFE', '#091D2F'], ['#EBF2FA', '#10283F'], ['#F6F9FC', '#102D42'],
  ['#EBF5F3', '#113B40'], ['#D2E0EB', '#315468'], ['#CEDCE8', '#2D5069'],
]);
let darkSvg = svg.replace(/#[0-9A-Fa-f]{6}/g, c => darkPalette.get(c) ?? c);
darkSvg = darkSvg.replace(/<(rect|circle)([^>]*?)fill="white"/g, '<$1$2fill="#0D263C"');
fs.writeFileSync(path.join(out, name + '-深色版.svg'), darkSvg);
await sharp(Buffer.from(darkSvg), { density: 144 }).png().toFile(path.join(out, name + '-深色版.png'));
await sharp(Buffer.from(darkSvg)).resize(1920).png().toFile(path.join(cache, 'preview-dark.png'));

fs.writeFileSync(path.join(out, '图稿说明.txt'), `复兴小智 · 智能协同决策中枢（总体架构汇报版）
日期：2026-10-19

表达目标：用于项目申报、研究交流与领导汇报，突出复兴小智作为系统大脑的作用。
本版在产品定位、概念层级和视觉结构上重组前两版，采用中央认知环、两侧信息与行动域、下方支撑底座。

总体命题：面向复杂应急情境的智能协同决策中枢。
四项核心能力：情境建模、知识增强、策略生成、行动编排。
两大连接域：多源情境感知、人智协同处置。
两条反馈回路：执行反馈支撑修订；经验经审核发布后按条件复用。
四项支撑底座：业务本体、知识与经验、专业智能体、证据与版本。

概念与当前实现的对应：
- 情境建模：按活动 ID、事件结构、业务对象和来源版本组织事实、状态及信息缺口；不表示已实现实时数字孪生或物理仿真。
- 知识增强：检索可用文档、本活动已批准预案及已发布经验；排序采用现有 TF-IDF 文本相关度，不表示神经语义向量服务。
- 策略生成：辅助风险研判，起草风险报告、预案和处置方案；独立人工审核后使用。
- 行动编排：岗位任务分解、SOP、完成标准、任务依赖与人工调度；不表示自动派单或自治调度器。
- 多源情境：活动、场地、岗位、事件、人工记录、照片附件与气象参考；不表示真实设备、自动识图或全域实时监控已经接入。
- 反馈更新：人员基于新证据修订业务资料、判断和方案；不表示系统持续在线训练、自我进化或自主安全判断。
- 经验积累：已验收记录触发候选提炼，专人核对后发布，保留来源和采用快照；不表示候选自动获得业务信任。

依据：PROJECT.md、PROJECT_STATUS.md、代码/frontend/src/showcase/businessOntology.js，以及当前事件分析、知识检索、方案与任务生成、经验服务及依据对应检查。

本版术语是对现有业务能力的总体归纳，不是新增功能清单。尚未实现的能力没有因换用汇报表述而变成已实现。
只覆盖复兴小智活动应急业务，不包含独立应急案例教研系统。
只更新图稿与生成器，不修改业务代码、权限、运行服务或真实数据。

交付：白底汇报版与深色路演版各含可编辑 SVG 2560×1440、同源高清 PNG 5120×2880；两版结构及文案一致。
生成器：文档/工具/生成复兴小智总体架构汇报版-20261019.mjs。
`);

// 同源检查文字是否越界或相互重叠。
const measured = [];
for (const m of svg.matchAll(/<text id="(label-\d+)"[\s\S]*?<\/text>/g)) {
  const layer = `<svg xmlns="http://www.w3.org/2000/svg" width="2560" height="1440"><g font-family="Hiragino Sans GB, PingFang SC, Microsoft YaHei, sans-serif">${m[0]}</g></svg>`;
  const { info } = await sharp(Buffer.from(layer)).trim().png().toBuffer({ resolveWithObject: true });
  const spec = records.find(r => r.id === m[1]);
  measured.push({ id: spec.id, text: spec.text, bounds: spec.bounds, x: -info.trimOffsetLeft, y: -info.trimOffsetTop, w: info.width, h: info.height });
}
const errors = [], overlaps = [];
for (const m of measured) {
  if (m.x < 0 || m.y < 0 || m.x + m.w > 2560 || m.y + m.h > 1440) errors.push({ kind: 'canvas', ...m });
  const b = m.bounds;
  if (b && (m.x < b.x - 2 || m.y < b.y - 2 || m.x + m.w > b.x + b.w + 2 || m.y + m.h > b.y + b.h + 2)) errors.push({ kind: 'node', ...m });
}
for (let i = 0; i < measured.length; i++) for (let j = i + 1; j < measured.length; j++) {
  const a = measured[i], b = measured[j];
  if (Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) > 1 && Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) > 1) overlaps.push([a.text, b.text]);
}
const metadata = await sharp(path.join(out, name + '.png')).metadata();
const darkMetadata = await sharp(path.join(out, name + '-深色版.png')).metadata();
const report = { texts: measured.length, png: { width: metadata.width, height: metadata.height }, darkPng: { width: darkMetadata.width, height: darkMetadata.height }, errors, overlaps };
fs.writeFileSync(path.join(cache, 'layout-check.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify({ out, ...report }));
if (errors.length || overlaps.length || metadata.width !== 5120 || metadata.height !== 2880 || darkMetadata.width !== 5120 || darkMetadata.height !== 2880) process.exitCode = 1;
