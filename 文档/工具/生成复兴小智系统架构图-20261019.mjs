import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

// 原生 SVG 图形与文字；PNG 由同一份矢量源稿渲染。无需模型或网络。
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const out = path.join(root, '文档/示意图/复兴小智系统架构-20261019');
const cache = path.join(root, '.codex-build/fuxing-architecture-20261019');
fs.mkdirSync(out, { recursive: true });
fs.mkdirSync(cache, { recursive: true });
fs.writeFileSync(path.join(cache, 'fonts.conf'), `<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd"><fontconfig><dir>/System/Library/Fonts</dir><dir>/Library/Fonts</dir><cachedir>${cache}/font-cache</cachedir></fontconfig>`);
process.env.FONTCONFIG_FILE = path.join(cache, 'fonts.conf');
const require = createRequire('/Users/zhou/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json');
const sharp = require('sharp');

const W = 2560, H = 1440;
const C = {
  ink: '#151B23', muted: '#526070', line: '#263441', blue: '#174C93', red: '#8D171E',
  colors: ['#DDE9F7', '#E0EED7', '#FFF0C5', '#F7DDCF'],
  accents: ['#376599', '#52783E', '#92701D', '#9A5434'],
  pale: ['#F4F8FD', '#F7FAF4', '#FFFCF2', '#FDF7F3'],
};
const parts = [];
const textRecords = [];
const esc = v => String(v).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
function rect(x, y, w, h, fill = 'white', stroke = C.line, sw = 2, attrs = '') {
  parts.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" ${attrs}/>`);
}
function txt(x, y, value, size = 29, weight = 500, fill = C.ink, anchor = 'middle', lineHeight = size * 1.3, bounds = null) {
  const id = `text-${textRecords.length}`;
  textRecords.push({ id, text: value, bounds });
  const lines = String(value).split('\n');
  parts.push(`<text id="${id}" x="${x}" y="${y}" font-size="${size}" font-weight="${weight}" text-anchor="${anchor}" fill="${fill}">${lines.map((s, i) => `<tspan x="${x}" dy="${i ? lineHeight : 0}">${esc(s)}</tspan>`).join('')}</text>`);
}
function line(x1, y1, x2, y2, stroke = C.line, sw = 2.5, arrow = false, dashed = false) {
  parts.push(`<path d="M${x1} ${y1}L${x2} ${y2}" fill="none" stroke="${stroke}" stroke-width="${sw}" ${dashed ? 'stroke-dasharray="8 6"' : ''} ${arrow ? 'marker-end="url(#arrow)"' : ''}/>`);
}
function route(d, stroke = C.line, arrow = true, dashed = false, sw = 2.5) {
  parts.push(`<path d="${d}" fill="none" stroke="${stroke}" stroke-width="${sw}" stroke-linejoin="round" ${dashed ? 'stroke-dasharray="8 6"' : ''} ${arrow ? 'marker-end="url(#arrow)"' : ''}/>`);
}
function dot(x, y, r, fill, stroke = C.line) {
  parts.push(`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="2.5"/>`);
}
function node(x, y, w, h, value, col, size = 28) {
  rect(x, y, w, h, C.colors[col], C.line, 2.2);
  const lines = value.split('\n').length;
  txt(x + w / 2, y + h / 2 - (lines - 1) * size * .65 + size * .35, value, size, 650, C.ink, 'middle', size * 1.3, { x: x + 8, y: y + 5, w: w - 16, h: h - 10 });
}
function tag(x, y, w, value, col, size = 25) {
  rect(x, y, w, 45, C.pale[col], C.accents[col], 1.7);
  txt(x + w / 2, y + 31, value, size, 550, C.ink, 'middle', size * 1.3, { x: x + 7, y: y + 3, w: w - 14, h: 39 });
}
function panel(x, y, title, col) {
  rect(x + 17, y, 516, 247, 'white', C.line, 2, 'stroke-dasharray="10 7"');
  rect(x + 31, y + 11, 488, 38, 'white', 'none', 0);
  txt(x + 275, y + 39, title, 31, 750);
}
function flow3(x, y, labels, col, { height = 85, size = 28, width = 146, offset = 27, gap = 29 } = {}) {
  labels.forEach((label, i) => {
    const nx = x + offset + (width + gap) * i;
    node(nx, y, width, height, label, col, size);
    if (i < labels.length - 1) line(nx + width + 2, y + height / 2, nx + width + gap - 5, y + height / 2, C.line, 2.5, true);
  });
}
function doc(x, y, scale = 1, color = C.blue) {
  parts.push(`<g transform="translate(${x} ${y}) scale(${scale})" fill="white" stroke="${color}" stroke-width="2.6"><path d="M0 0H34L46 12V58H0Z"/><path d="M34 0V12H46M9 23H36M9 33H36M9 43H29" fill="none"/></g>`);
}
function database(x, y, col) {
  parts.push(`<g transform="translate(${x} ${y})" stroke="${C.accents[col]}" stroke-width="2.8" fill="${C.colors[col]}"><path d="M0 13V58C0 75 78 75 78 58V13Z"/><ellipse cx="39" cy="13" rx="39" ry="13"/><path d="M0 30C0 47 78 47 78 30M0 45C0 62 78 62 78 45" fill="none"/></g>`);
}
function check(x, y, col) {
  parts.push(`<g transform="translate(${x} ${y})" fill="none" stroke="${C.accents[col]}" stroke-width="4"><circle cx="0" cy="0" r="27" fill="${C.pale[col]}"/><path d="M-14 0L-4 10L16-12"/></g>`);
}

parts.push(`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-labelledby="diagram-title diagram-desc">
<title id="diagram-title">复兴小智：面向大型活动应急管理的人机协同决策系统</title>
<desc id="diagram-desc">四栏系统架构图：情境感知与知识组织、风险研判与方案编制、岗位协同与闭环执行、复盘提炼与经验复用。每栏由底层输入向上形成成果，主业务由左向右推进，已审核经验反馈后续研判与任务。小智提供初稿和候选，人工负责核实、独立审核与验收。图按现有活动业务能力归纳。</desc>
<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="10" markerHeight="10" orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0L10 5L0 10Z" fill="${C.line}"/></marker><marker id="blue-arrow" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="14" markerHeight="14" orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0L12 6L0 12Z" fill="${C.blue}"/></marker></defs>
<g font-family="Hiragino Sans GB, PingFang SC, Microsoft YaHei, sans-serif">
<rect width="2560" height="1440" fill="white"/>`);

txt(74, 92, '面向大型活动应急管理的人机协同决策系统', 59, 900, C.ink, 'start', 76, { x: 74, y: 23, w: 2160, h: 90 });
txt(2480, 86, '复兴小智', 35, 750, C.blue, 'end');
parts.push(`<path d="M65 126H535L552 135H2490" stroke="${C.blue}" stroke-width="7" fill="none"/>`);
txt(74, 198, '四个模块协同衔接，形成从“情境感知”到“行动落实与经验复用”的闭环', 38, 800, C.red, 'start');
txt(78, 245, '业务主线：事前筹备 → 事中处置 → 事后复盘', 27, 550, C.muted, 'start');
txt(2478, 245, '小智辅助生成 · 人员负责核实与决策', 27, 550, C.muted, 'end');

const cols = [80, 690, 1300, 1910];
const heads = ['情境感知与知识组织', '风险研判与方案编制', '岗位协同与闭环执行', '复盘提炼与经验复用'];
const foots = ['知识与情境模块', '决策生成模块', '协同执行模块', '经验反馈模块'];
cols.forEach((x, i) => {
  rect(x, 280, 550, 937, 'white', C.line, 2.5);
  rect(x + 2, 282, 546, 58, C.pale[i], 'none', 0);
  txt(x + 275, 322, heads[i], 34, 800);
  rect(x + 2, 1160, 546, 55, C.colors[i], 'none', 0);
  line(x, 1160, x + 550, 1160, C.line, 2);
  txt(x + 275, 1197, `${String(i + 1).padStart(2, '0')}  ${foots[i]}`, 31, 800);
  // 每栏内部由下到上；跨模块主线从左向右。
  line(x + 275, 888, x + 275, 870, C.line, 2.4, true);
  line(x + 275, 618, x + 275, 600, C.line, 2.4, true);
});
// 模块间使用空心粗箭头，沿用参考图的科研汇报版式。
for (const x of [640, 1250, 1860]) {
  parts.push(`<path d="M${x} 743H${x + 18}V733L${x + 40} 757L${x + 18} 781V771H${x}Z" fill="#F6F8FA" stroke="${C.line}" stroke-width="2.5" stroke-linejoin="miter"/>`);
}

// 第一栏：资料 → 对象关联 → 可追溯知识。
{
  const x = cols[0], c = 0;
  panel(x, 350, '知识维护与依据追溯', c);
  flow3(x, 421, ['解析\n切片', '版本\n维护', '来源\n定位'], c, { height: 104 });
  txt(x + 275, 565, '有效资料入库 · 检索保留命中位置', 26, 550, C.muted);

  panel(x, 620, '业务对象关联组织', c);
  const center = { x: x + 275, y: 751 };
  const sats = [[x + 100, 704, '场地'], [x + 450, 704, '岗位'], [x + 100, 786, '方案'], [x + 450, 786, '任务']];
  sats.forEach(([sx, sy, label]) => {
    line(center.x, center.y, sx, sy, C.accents[c], 2.6);
    rect(sx - 48, sy - 24, 96, 48, C.pale[c], C.accents[c], 2);
    txt(sx, sy + 10, label, 27, 600);
  });
  dot(center.x, center.y, 43, C.colors[c], C.accents[c]);
  txt(center.x, center.y + 10, '活动', 28, 750);
  txt(x + 275, 848, '按对象 ID 关联 · 证据与经验可回溯', 25, 500, C.muted);

  panel(x, 890, '活动情境与多源资料', c);
  const docXs = [x + 65, x + 185, x + 305, x + 425];
  const labels = ['活动档案', '场地岗位', '知识文档', '现场记录'];
  docXs.forEach((dx, i) => {
    doc(dx, 956, 1.05, C.accents[c]);
    txt(dx + 24, 1051, labels[i], 25, 600);
  });
  tag(x + 50, 1074, 450, '气象参考 · 现场照片 · 资料核实', c, 25);
}

// 第二栏：人核对事实，检索依据，AI起草后独立审核。
{
  const x = cols[1], c = 1;
  panel(x, 350, '方案编制与独立审核', c);
  flow3(x, 422, ['小智\n起草', '人工\n改写', '独立\n审核'], c, { height: 91 });
  tag(x + 36, 542, 478, '应急预案 · 风险报告 · 处置方案', c, 25);

  panel(x, 620, '关联检索与生成辅助', c);
  flow3(x, 691, ['文档\n检索', '预案\n参考', '经验\n匹配'], c, { height: 91 });
  txt(x + 275, 825, '引用选定依据 · 输出保留待核实事项', 25, 550, C.muted);

  panel(x, 890, '事件结构化与风险识别', c);
  flow3(x, 960, ['事件\n录入', '信息\n核对', '影响\n研判'], c, { height: 93 });
  txt(x + 275, 1102, '发生什么 · 何时何地 · 影响与未知', 26, 550, C.muted);
}

// 第三栏：派工 → 现场行动 → 独立验收；退回与异常保留分支。
{
  const x = cols[2], c = 2;
  panel(x, 350, '独立验收与异常处理', c);
  node(x + 37, 421, 133, 87, '核对\n证据', c, 28);
  node(x + 208, 421, 133, 87, '独立\n验收', c, 28);
  node(x + 380, 421, 133, 87, '通过\n归档', c, 28);
  line(x + 173, 464, x + 202, 464, C.line, 2.5, true);
  line(x + 344, 464, x + 375, 464, C.line, 2.5, true);
  route(`M${x + 275} 509V539H${x + 106}V511`, C.line, true);
  txt(x + 287, 579, '退回补做 / 异常协调', 25, 650);

  panel(x, 620, '岗位执行与现场反馈', c);
  flow3(x, 689, ['接收\n任务', '按步骤\n执行', '提交\n结果'], c, { height: 88 });
  tag(x + 36, 804, 230, '照片与完成记录', c, 25);
  tag(x + 284, 804, 230, '问题与异常反馈', c, 25);

  panel(x, 890, '任务拆解与岗位派发', c);
  flow3(x, 960, ['方案\n措施', 'SOP\n任务', '责任\n到人'], c, { height: 93 });
  txt(x + 275, 1102, '明确责任人 · 操作步骤 · 完成标准', 26, 550, C.muted);
}

// 第四栏：已验收记录才触发候选提炼，专人审核后方可复用。
{
  const x = cols[3], c = 3;
  panel(x, 350, '发布管理与经验复用', c);
  node(x + 37, 420, 133, 91, '审核\n发布', c, 28);
  database(x + 234, 429, c);
  node(x + 380, 420, 133, 91, '按范围\n复用', c, 27);
  line(x + 173, 465, x + 226, 465, C.line, 2.5, true);
  line(x + 317, 465, x + 374, 465, C.line, 2.5, true);
  txt(x + 275, 563, '支持撤回 · 历史采用保留快照', 26, 550, C.muted);

  panel(x, 620, '候选提炼与人工核对', c);
  flow3(x, 691, ['小智\n提炼', '核对\n来源', '明确\n边界'], c, { height: 91 });
  txt(x + 275, 825, '事实 · 措施 · 结果 · 适用条件', 26, 550, C.muted);

  panel(x, 890, '处置记录与事件复盘', c);
  const miniXs = [x + 39, x + 213, x + 387];
  ['已验收\n任务', '执行\n证据', '事件\n记录'].forEach((label, i) => node(miniXs[i], 959, 126, 86, label, c, 27));
  [x + 102, x + 276, x + 450].forEach(nx => route(`M${nx} 1046V1062H${x + 276}`, C.line, false));
  line(x + 276, 1062, x + 276, 1074, C.line, 2.2, true);
  tag(x + 72, 1080, 406, '回看时间线 · 执行结果与问题', c, 25);
}

// 经验反馈为跨模块的真实业务关系，不暗示自动优化或自动决策。
parts.push(`<path d="M2185 1220V1275H355V1224" fill="none" stroke="${C.blue}" stroke-width="3.5" marker-end="url(#blue-arrow)"/>`);
rect(653, 1252, 1275, 44, 'white', 'none', 0);
txt(1290, 1284, '经验反馈：已审核经验按适用范围供后续筹备、研判和岗位任务引用', 29, 750, C.blue);

rect(80, 1325, 2380, 64, '#F3F6F9', '#9AA9B8', 1.4);
txt(1270, 1367, '贯穿机制：人机分工  ｜  活动隔离  ｜  来源与版本追溯  ｜  权限审核  ｜  操作留痕', 30, 700, '#33475A');
txt(80, 1422, '复兴小智 · 量子城市·复兴岛应急管理协同平台', 23, 550, C.muted, 'start');
txt(2460, 1422, '按现有活动业务能力归纳  ·  2026.10', 23, 500, C.muted, 'end');
parts.push('</g></svg>');

const svg = parts.join('\n');
const name = '复兴小智-人机协同决策系统架构图';
fs.writeFileSync(path.join(out, name + '.svg'), svg);
await sharp(Buffer.from(svg), { density: 144 }).png().toFile(path.join(out, name + '.png'));
await sharp(Buffer.from(svg)).resize(1920).png().toFile(path.join(cache, 'preview.png'));
fs.writeFileSync(path.join(cache, 'text-layout.json'), JSON.stringify(textRecords, null, 2));

const notes = `复兴小智 · 人机协同决策系统架构图
日期：2026-10-19

交付：
- SVG：2560 × 1440 原生矢量源稿，文字、形状和连线可编辑。
- PNG：5120 × 2880 高清图；与 SVG 同源，适合汇报和文档插图。
- 生成脚本：文档/工具/生成复兴小智系统架构图-20261019.mjs。

图的读法：
四个模块由左向右构成业务链；每栏由下向上呈现输入、处理与结果。
底部蓝色回路表示经验反馈，灰色横条表示贯穿各模块的共同约束。
四栏是对现有能力的汇报归纳，不是新增的产品菜单或四个独立微服务。

关键表述依据（相对项目根目录）：
1. PROJECT.md、PROJECT_STATUS.md：产品定位、三阶段业务主线与实现边界。
2. 代码/frontend/src/showcase/businessOntology.js：真实对象与流程关系；事前及处置方案的独立审核、任务派工、证据、验收、报告与经验采用快照。
3. 代码/backend/app/services/rag_service.py、vector_index.py：检索启用文档、本活动已批准预案与已发布经验，并保留版本与命中片段。当前按 TF-IDF 文本相关度排序，图中只称“检索”。
4. 代码/backend/app/api/plans.py：旧确认入口停用，当前方案转岗位工作台由另一位审核人审核。
5. 代码/backend/app/services/experience_service.py：任务验收后才触发候选提炼，记录来源与适用边界，不能自动发布。
6. 代码/backend/app/services/grounding.py：确定性输出与依据对应检查仅作为人工核查提示，不等于自动验真。

范围说明：
本图仅整理“复兴小智”的活动业务，未纳入独立“应急案例教研”系统。
“情境感知”指活动资料、现场记录、气象参考与人工核实；不表示实时设备接入或照片自动识别。
业务本体指数据库对象与明确 ID 关系，不表示通用语义推理引擎。
“事件复盘”指现有事件报告、执行记录和经验回溯，不表示完整的活动级自动整改系统。
审核和验收由有权人员承担；不表示行政审批、自动宣布安全或效果已获验证。

本轮只生成说明图，未修改业务代码、服务配置或真实业务数据。
`;
fs.writeFileSync(path.join(out, '图稿说明.txt'), notes);
console.log(JSON.stringify({ out, svg: name + '.svg', png: name + '.png', pixels: '5120×2880', textItems: textRecords.length }));
