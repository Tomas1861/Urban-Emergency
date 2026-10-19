import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const out = path.join(root, '文档/示意图/复兴小智系统大脑-20261019');
const cache = path.join(root, '.codex-build/fuxing-brain-20261019');
fs.mkdirSync(out, { recursive: true });
fs.mkdirSync(cache, { recursive: true });
fs.writeFileSync(path.join(cache, 'fonts.conf'), `<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd"><fontconfig><dir>/System/Library/Fonts</dir><dir>/Library/Fonts</dir><cachedir>${cache}/font-cache</cachedir></fontconfig>`);
process.env.FONTCONFIG_FILE = path.join(cache, 'fonts.conf');
const require = createRequire('/Users/zhou/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json');
const sharp = require('sharp');

const C = { ink: '#162A3F', muted: '#5B6B7A', navy: '#153F6B', blue: '#2C669C', blueLine: '#7C9DBE', teal: '#167A77', tealLine: '#77B2AB', gold: '#986B21', goldLine: '#C9AD7B', paper: '#F4F8FC', pale: '#EFF7F5', warm: '#FCF6EC', line: '#C0CBD6' };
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
function line(d, color = C.blue, arrow = false, sw = 3, dash = false) {
  parts.push(`<path d="${d}" fill="none" stroke="${color}" stroke-width="${sw}" stroke-linejoin="round" stroke-linecap="round" ${arrow ? `marker-end="url(#${color === C.teal ? 'teal' : color === C.gold ? 'gold' : 'blue'}-arrow)"` : ''} ${dash ? 'stroke-dasharray="9 7"' : ''}/>`);
}
function circle(x, y, r, fill, stroke = 'none', sw = 1) {
  parts.push(`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}"/>`);
}
function inputCard(x, y, title, detail, color = C.blue, fill = 'white') {
  rect(x, y, 398, 139, fill, C.line, 1.7, 10);
  rect(x, y + 14, 5, 109, color, 'none', 0, 2);
  text(x + 24, y + 43, title, 30, 750, color);
  text(x + 24, y + 84, detail, 25, 450, C.muted, 'start', 34, { x: x + 21, y: y + 57, w: 356, h: 76 });
}
function ability(x, y, number, title, description) {
  rect(x, y, 330, 150, 'white', '#91AFCB', 2, 12);
  circle(x + 33, y + 36, 18, C.navy);
  text(x + 33, y + 44, number, 22, 750, 'white', 'middle');
  text(x + 65, y + 46, title, 31, 800, C.navy);
  text(x + 24, y + 93, description, 25, 500, C.muted, 'start', 35, { x: x + 20, y: y + 65, w: 290, h: 76 });
}
function arrowLabel(x, y, label, color = C.blue, size = 25) {
  const lines = label.split('\n').length;
  rect(x - 57, y - 27, 114, lines * 32 + 8, 'white');
  text(x, y, label, size, 650, color, 'middle', 32);
}

parts.push(`<svg xmlns="http://www.w3.org/2000/svg" width="2560" height="1440" viewBox="0 0 2560 1440" role="img" aria-labelledby="brain-title brain-desc">
<title id="brain-title">复兴小智：大型活动应急管理的系统大脑</title>
<desc id="brain-desc">复兴小智位于架构中央，统一活动业务上下文，连接情境理解、知识调用、方案构建、任务分解、过程辅助和复盘提炼。左侧是活动与现场信息输入，右侧是人工决策和岗位行动，下方是可追溯的业务记忆与知识底座。执行反馈回到小智，候选经验经人工审核后供后续使用。人类承担核实、审核、派发、验收与发布责任。</desc>
<defs>${[['blue', C.blue], ['teal', C.teal], ['gold', C.gold]].map(([id, color]) => `<marker id="${id}-arrow" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="13" markerHeight="13" orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0L12 6L0 12Z" fill="${color}"/></marker>`).join('')}</defs>
<g font-family="Hiragino Sans GB, PingFang SC, Microsoft YaHei, sans-serif"><rect width="2560" height="1440" fill="white"/>`);

// 第一阅读层：系统身份与核心作用。
text(80, 92, '复兴小智：大型活动应急管理的系统大脑', 62, 900, C.ink);
text(82, 151, '贯通“理解情境—形成方案—组织行动—积累经验”的人机协同闭环', 34, 600, C.muted);
line('M80 177H2480', C.navy, false, 5);

// 人类责任贯穿全链条，避免将“系统大脑”误解为自动作出业务决定。
rect(80, 210, 2400, 73, '#F8F4EC', '#D5C5A8', 1.6, 10);
rect(80, 210, 310, 73, '#EEE4D0', 'none', 0, 10);
text(235, 257, '人类决策与责任', 31, 800, C.gold, 'middle');
text(1435, 257, '事实核实  ·  方案改写  ·  独立审核  ·  调度派发  ·  独立验收  ·  经验发布', 30, 650, '#72552D', 'middle');

// 左侧：输入不局限于原始资料，也包含当前任务状态与信息缺口。
rect(80, 335, 460, 735, C.paper, '#9DB6CC', 2, 14);
text(112, 386, '感知入口', 37, 850, C.navy);
text(112, 426, '把活动与现场组织为可用信息', 26, 500, C.muted);
inputCard(111, 457, '活动与场地', '活动档案 · 场地资源\n岗位目录 · 人员职责');
inputCard(111, 617, '现场与环境', '事件原文 · 人工记录\n现场照片 · 气象参考');
inputCard(111, 777, '当前业务状态', '核实缺口 · 方案版本\n任务进度 · 已提交结果');
text(310, 975, '形成活动范围内的上下文', 27, 750, C.navy, 'middle');
text(310, 1021, '保留信息来源与未知事项', 25, 500, C.muted, 'middle');

// 中央：六类已有能力共同构成系统层面的“大脑”。
rect(660, 335, 1240, 735, '#EEF4FB', '#4C79A5', 2.8, 18);
rect(660, 335, 1240, 103, C.navy, 'none', 0, 18);
rect(660, 400, 1240, 38, C.navy);
text(1280, 386, '复兴小智 · 系统大脑', 43, 850, 'white', 'middle');
text(1280, 422, '统一业务上下文，连接知识、方案、任务与证据', 26, 500, '#E1EBF6', 'middle');

// 连线在能力卡片下方绘制，进入中心上下文枢纽。
line('M875 617L1185 700', C.blueLine, false, 2.5);
line('M1280 617V625', C.blueLine, false, 2.5);
line('M1685 617L1375 700', C.blueLine, false, 2.5);
line('M875 855L1185 766', C.blueLine, false, 2.5);
line('M1280 855V841', C.blueLine, false, 2.5);
line('M1685 855L1375 766', C.blueLine, false, 2.5);

ability(710, 467, '1', '情境理解', '提取事件、影响与风险\n整理事实、推断和未知');
ability(1115, 467, '2', '知识调用', '检索预案与参考资料\n调用适用的已审核经验');
ability(1520, 467, '3', '方案构建', '辅助研判风险与措施\n生成预案、报告和方案');
ability(1520, 855, '4', '任务分解', '将方案措施拆为岗位任务\n明确 SOP 与完成标准');
ability(1115, 855, '5', '过程辅助', '按职责整理缺口与待办\n关联版本、证据与提示');
ability(710, 855, '6', '复盘提炼', '依据执行记录整理复盘\n提炼经验候选与适用边界');

circle(1280, 733, 119, 'none', '#ADC6DF', 1.6);
circle(1280, 733, 108, C.navy);
// 中心小型关联图形表示对象与过程的共同上下文。
line('M1248 680L1280 664L1312 680L1302 704L1258 704Z', '#AFCDE8', false, 2);
[[1248, 680], [1280, 664], [1312, 680], [1302, 704], [1258, 704]].forEach(([x, y]) => circle(x, y, 5, '#BEE6DE'));
text(1280, 751, '复兴小智', 35, 850, 'white', 'middle');
text(1280, 791, '统一业务上下文', 25, 500, '#DCEBFA', 'middle');

text(1280, 1047, '专业 Agent  ·  知识检索  ·  业务规则  ·  输出与依据对应检查', 25, 600, C.blue, 'middle');

// 右侧：小智提出成果，人员承担决定、派发、执行与验收。
rect(2020, 335, 460, 735, C.pale, '#91B8B1', 2, 14);
text(2052, 386, '协同出口', 37, 850, C.teal);
text(2052, 426, '让建议衔接到人的决策与行动', 26, 500, C.muted);
inputCard(2051, 457, '形成方案成果', '应急预案 · 风险报告\n处置方案 · 岗位任务', C.teal);
inputCard(2051, 617, '进入岗位协作', '人员核对与独立审核\n调度派发 · 岗位执行', C.teal);
inputCard(2051, 777, '完成执行与核验', '提交结果 · 补充证据\n独立验收 · 退回补做', C.teal);
text(2250, 975, '决定与行动由有权人员完成', 27, 750, C.teal, 'middle');
text(2250, 1021, '保留责任人、执行证据与结果', 25, 500, C.muted, 'middle');

// 主业务连接及真实执行反馈。两条方向分开，避免暗示自动闭环决策。
line('M540 701H658', C.blue, true, 3.6);
arrowLabel(600, 648, '情境\n输入');
line('M1900 701H2018', C.teal, true, 3.6);
arrowLabel(1960, 648, '方案\n任务', C.teal);
line('M2250 1072V1118H1685V1073', C.teal, true, 3.3);
rect(1777, 1091, 390, 45, 'white');
text(1972, 1124, '执行反馈：结果 · 异常 · 新证据', 26, 750, C.teal, 'middle');

// 下方：大脑调用与沉淀的记忆层。所有来源与经验均保留信任边界。
rect(80, 1184, 2400, 172, C.warm, C.goldLine, 2, 14);
text(112, 1229, '业务记忆与知识底座', 33, 800, C.gold);
text(2450, 1226, '积累可追溯、可审核、可复用的活动知识', 26, 550, '#80683E', 'end');
const memoryCards = [
  ['资料与预案库', '来源、版本与适用活动'],
  ['对象与过程记录', '活动—方案—任务—证据'],
  ['审核经验库', '候选 → 审核 → 发布 / 撤回'],
  ['采用与追溯', '引用定位与采用版本快照'],
];
memoryCards.forEach(([title, desc], i) => {
  const x = 112 + i * 591;
  if (i) line(`M${x - 25} 1254V1331`, '#DAC9A9', false, 1.5);
  text(x + 265, 1276, title, 29, 800, '#6F5226', 'middle');
  text(x + 265, 1320, desc, 26, 500, '#80683E', 'middle');
});
// 记忆读取向上，候选沉淀向下；审核后复用在底座中明确。
line('M950 1182V1073', C.gold, true, 3.3);
rect(824, 1110, 252, 43, 'white');
text(950, 1141, '资料与经验调用', 27, 700, C.gold, 'middle');
line('M1450 1072V1182', C.gold, true, 3.3);
rect(1284, 1110, 332, 43, 'white');
text(1450, 1141, '记录留存与候选沉淀', 27, 700, C.gold, 'middle');

text(1280, 1410, '核心价值：把分散信息组织成依据，把方案衔接到行动，把验收结果沉淀为经验', 31, 750, C.navy, 'middle');
parts.push('</g></svg>');

const svg = parts.join('\n');
const name = '复兴小智-系统大脑架构图';
fs.writeFileSync(path.join(out, name + '.svg'), svg);
await sharp(Buffer.from(svg), { density: 144 }).png().toFile(path.join(out, name + '.png'));
await sharp(Buffer.from(svg)).resize(1920).png().toFile(path.join(cache, 'preview.png'));
fs.writeFileSync(path.join(cache, 'text-layout.json'), JSON.stringify(records, null, 2));

fs.writeFileSync(path.join(out, '图稿说明.txt'), `复兴小智 · 系统大脑架构图（自主设计版）
日期：2026-10-19

用户要求：突出“复兴小智（系统大脑）”的作用，重新整理架构图，不沿用上一版四模块平铺作为主结构。

设计逻辑：
1. 中央“大脑”占据最大面积，以六项作用解释它怎样连接信息、知识、方案与行动。
2. 左侧是感知入口；右侧是协同出口；执行结果、异常与新证据返回中央。
3. 下方知识底座连接资料调用、过程留存与候选经验沉淀，审核后才成为可用经验。
4. 上方明确人工责任：事实核实、改写、独立审核、派发、独立验收和经验发布。
5. 底部一句话说明价值：把分散信息组织成依据，把方案衔接到行动，把验收结果沉淀为经验。

六项作用与当前实现的对应：
- 情境理解：事件分析 Agent，以及活动资料、影响与信息缺口整理。
- 知识调用：rag_service.py / vector_index.py 检索启用文档、本活动已批准预案与已发布经验；当前为 TF-IDF 文本相关度，不称通用语义推理。
- 方案构建：risk_report_generator.py、plan_generator.py 等起草风险评估、预案和处置方案，保留人工改写与独立版本审核。
- 任务分解：task_generator.py 将已批准方案分解为带岗位、步骤和完成标准的任务；调度人员核对并派发。
- 过程辅助：assistance.py 等按职责整理缺口、待办、版本和证据；grounding.py 提供确定性对应检查与核查提示，不能自动验真。
- 复盘提炼：report_generator.py 与 experience_service.py 根据执行记录形成报告或候选经验；验收后触发候选，经验审核人员核对并发布。

依据：PROJECT.md、PROJECT_STATUS.md，代码/frontend/src/showcase/businessOntology.js，以及上列当前后端文件。

表述边界：
“系统大脑”是系统层面的功能定位，不表示已经实现统一自治调度器、动态 Agent 组装、自主决定、模型在线训练或自动优化。
“统一业务上下文”指按活动 ID、来源、版本和对象关联组织输入；当前不同 Agent 仍由各业务步骤触发。
“情境理解”中的照片是供人工核验的附件；未声称模型自动识图、实时设备接入或自动判断现场安全。
“过程辅助”包含规则与检索等服务，六项作用不是六个已经自治协商的智能体。
本图展示的是现有活动业务能力的产品架构归纳，不包含独立“应急案例教研”系统。

文件：SVG 2560×1440，可编辑文字、形状与连线；PNG 5120×2880，同源渲染。
可重建脚本：文档/工具/生成复兴小智系统大脑架构图-20261019.mjs。
本轮只调整表达与图稿，没有修改业务程序、运行配置或实际业务数据。
`);
// 使用与最终 PNG 相同的 SVG 渲染器检查文字边界与相互重叠。
const measured = [];
for (const match of svg.matchAll(/<text id="(label-\d+)"[\s\S]*?<\/text>/g)) {
  const layer = `<svg xmlns="http://www.w3.org/2000/svg" width="2560" height="1440"><g font-family="Hiragino Sans GB, PingFang SC, Microsoft YaHei, sans-serif">${match[0]}</g></svg>`;
  const { info } = await sharp(Buffer.from(layer)).trim().png().toBuffer({ resolveWithObject: true });
  const spec = records.find(r => r.id === match[1]);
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
const report = { texts: measured.length, png: { width: metadata.width, height: metadata.height }, errors, overlaps };
fs.writeFileSync(path.join(cache, 'layout-check.json'), JSON.stringify(report, null, 2));
if (errors.length || overlaps.length || metadata.width !== 5120 || metadata.height !== 2880) throw new Error(JSON.stringify(report));
console.log(JSON.stringify({ out, ...report }));
