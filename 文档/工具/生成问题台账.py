from pathlib import Path
from collections import Counter
import html

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'文档'
# IDs preserve the original document's five numbered module sections (35 entries).
rows=[]
def add(id,title,status,priority,current,action,evidence):
 rows.append(dict(id=id,title=title,status=status,priority=priority,current=current,action=action,evidence=evidence))
add('A01','非管理员不能驱动事件业务','已修复','已关闭','真实活动事件、方案、任务、报告按活动和职责开放；课堂沿用独立六岗路径。','保留跨活动越权、自审及旧入口拒绝回归；不能重新开放旧confirm绕过独立审核。','代码/backend/app/core/auth.py')
add('A02','事件重新分析倒退已确认或关闭状态','已修复','已关闭','分析限初始/分析中状态；事件修订号阻止迟到模型结果覆盖并发关闭。','保留关闭状态及并发返回测试。','代码/backend/app/api/events.py')
add('A03','文档解析错误泄露内部异常','已修复','已关闭','客户端收到通用解析失败信息，具体异常留服务器日志。','以后新增上传入口沿用该规则。','代码/backend/app/api/knowledge.py')
add('A04','活动修改静默覆盖','已修复','已关闭','Activity.revision和更新校验已加入；旧窗口返回409。','保留双窗口修改测试。','代码/backend/app/api/activities.py')
add('A05','旧直接任务执行接口不可达死代码','已修复','已关闭','废弃执行代码已清理；旧路由明确拒绝，实际执行走WorkItem和独立验收。','关闭状态、权限及旧执行接口继续拒绝，不把恢复旧入口当成修复。','代码/backend/app/api/executions.py')
add('A06','代理后首次初始化与登录IP限流','待部署验收','P1·部署前','增加初始化关闭开关和Secure Cookie；模板仅信任回环代理，覆盖转发头；限流已有账号与来源双桶。','目标服务器验证公网setup拒绝、真实客户端IP、伪造代理头和共享网络登录；若增负载均衡须重定信任链。','部署/服务器部署与多设备验收.md')
add('A07','审核岗读取活动的权限口径不一致','未完成','P1·近期','活动中心允许审核岗读取，旧GET活动详情仍与PUT共用coordinator门槛。','分开GET和PUT权限：审核岗可读所属活动，不能因此获得修改权限；测试跨活动拒绝。','代码/backend/app/core/auth.py')
add('A08','外部文档全量正文内存过滤分页','已修复','已关闭','过滤、排序、分页下推数据库；有效性预筛只读元数据；保留Unicode匹配。','大量文档下仍需量测延迟；有效期元数据预筛仍随文档数增长，不宣称已完成容量验证。','代码/backend/app/api/external_data.py')
add('A09','协助列表重复扫描文档版本','已修复','已关闭','一次遍历计算各资料系列最高版本，去除O(n²)重复扫描。','规模数据性能在部署验收后按实际使用量评估。','代码/backend/app/api/assistance.py')
add('A10','任务生成缺并发保护','已修复','已关闭','任务生成/确认参与方案和事件修订号校验，模型等待期间父记录变化触发冲突。','保留重复生成、父版本变化及旧窗口确认回归。','代码/backend/app/api/tasks.py')
add('A11','无Origin写请求直接放行','未完成','P1·部署前','现有中间件仍只拒绝明确不在白名单的Origin；有SameSite Cookie，但没有完整缺头策略。','为浏览器Cookie写请求设计CSRF/同源校验，并明确合法非浏览器客户端路径；验证跨站、缺头、合法同源。缺头放行本身不是已证实攻击。','代码/backend/app/main.py')
add('B01','Agent提交调用方整个事务','已修复','已关闭','Agent仅暂存审计；业务提交由调用方控制，请求收尾独立保留审计。','保留失败回滚测试；请求进程崩溃或数据库不可用时不承诺审计绝对送达。','代码/backend/app/agents/base.py')
add('B02','方案/报告版本号缺唯一约束','已修复','已关闭','模型约束和增量唯一索引已补齐，旧版本保存检查预期当前版本。','迁移遇历史重复记录阻断并人工核对，禁止为通过迁移直接删记录。','代码/backend/app/core/hardening_migration.py')
add('B03','文档有效期异常导致上下文崩溃','已修复','已关闭','无效或无时区日期视为无效材料，不再直接抛出比较异常。','保留非法日期、无时区和过期测试。','代码/backend/app/services/external_data.py')
add('B04','模型可虚构报告岗位统计','已修复','已关闭','原生成API已有系统覆盖；本轮补Agent输出和人工保存路径的任务/岗位统计覆盖。','保留虚构数字被覆盖测试；不得把统计正确外推为报告结论真实。','代码/backend/app/api/reports.py')
add('B05','各Agent引用和依据校验不统一','部分完成','P1·近期','风险来源、方案引用ID/标题和当前允许集合已有校验；任务来源章节及报告时间线/结论缺少完整语义对应校验。','分输出类型定义证据合同：任务关联有效方案章节；时间线关联真实行动；事实与推测区分；用编造、错引、遗漏样例测试。并非每个Agent都有document_id字段。','代码/backend/app/services/citations.py')
add('B06','资料小改动使全部核实重置且条件不退场','已修复','已关闭','v2按分项依赖重开；自动条件退出不阻塞审批，保留历史，再次触发重新核验；人工要求保留。','自由文本仍保守影响通道/天气/临建；扩展到所有外部资料和现场证据变化另列需求。','代码/backend/app/services/activity_checks.py')
add('B07','天气时间字符串比较时区不一致','已修复','已关闭','按统一时间点比较；新活动UTC存储、上海展示；历史时间标legacy。','历史活动由负责人核对时间后保存，不猜测时区；验证活动时间跨日。','代码/backend/app/services/external_data.py')
add('B08','工作单/核实/经验/整改状态常量分散','未完成','P2·整理','状态字面量仍分散，没有共同枚举或统一转换定义。','汇总状态及合法转换，保持既有数据值；逐项补非法转换测试，不只机械替换字符串。','代码/backend/app/models/workspace.py')
add('B09','旧TASK_TRANSITIONS缺pending_confirm','未完成','P2·整理','旧状态表缺该出边，但目前未发现调用方，实际确认接口自行控制转换。','决定废弃旧表还是统一接入实际转换；不能单纯补出边而开放未审核任务执行。','代码/backend/app/models/task.py')
add('B10','向量索引和PDF导出占位','未完成','P2·功能','知识分块已实现；向量化/索引回写未接入；PDF函数仍抛NotImplementedError，现有Word可用。','拆两项验收：PDF中文排版/图片/长表；检索用标准问答集比较词法与混合检索。按效果决定向量方案。','代码/backend/app/services/export_service.py')
add('B11','经验任务重启恢复不适配多worker','部分完成','P3·扩容前','单进程中断显式标失败并保留来源，有权人员可重试；部署模板固定单worker，已有恢复测试。','扩容前引入持久队列、任务归属/租约、幂等和重复执行保护；不能直接增worker数。','代码/backend/app/services/experience_service.py')
add('C01','网络异常被当作登录失效','已修复','已关闭','仅401清理身份；其它异常保留页面，首次加载显示重连页。','保留503/断网恢复浏览器测试。','代码/frontend/src/router/index.js')
add('C02','退出失败缺错误处理','已修复','已关闭','失败明确提示会话尚未确认撤销，成功才清身份和跳转；空身份渲染已保护。','服务器不可达时不能向用户宣称已安全退出。','代码/frontend/src/workbench/auth.js')
add('C03','未使用Pinia store遗留','未完成','P2·整理','src/stores/app.js仍存在，未发现useAppStore调用。','确认无动态引用后清理，保留实际使用的roles API；构建回归。','代码/frontend/src/stores/app.js')
add('D01','真实筹备数据持久缓存到演示localStorage','已修复','已关闭','排除真实草稿和不可靠归属的旧准备快照；登录/初始化清理历史敏感缓存。','未保存稿仍仅在内存，离开前需保存；上下文隔离仍须服务端权限支撑，不把前端筛选当安全边界。','代码/frontend/src/showcase/cachePolicy.js')
add('D02','活动中心向demo伪活动请求真实接口','已修复','已关闭','已过滤demo活动。','保留演示/真实入口测试。','代码/frontend/src/showcase/ActivityCenterView.vue')
add('D03','对象关系页向demo伪活动请求真实接口','已修复','已关闭','已过滤demo活动。','保留演示/真实入口测试。','代码/frontend/src/showcase/OntologyView.vue')
add('D04','真实活动下教学资料按钮修改共享演示状态','未完成','P2·近期','LibraryView.useItem仍先selectScenario，再携带当前activity跳转。','明确切到demo并告知用户，或在真实上下文禁止教学动作；测试真实活动与演示状态均不被误改。','代码/frontend/src/showcase/LibraryView.vue')
add('D05','补齐预案按钮采用旧草稿快照','已修复','已关闭','已改用当前编辑稿生成。','保留修改未保存字段后生成的一致性检查。','代码/frontend/src/showcase/RiskReportView.vue')
add('E01','教学只能共用同一管理员身份','原结论过时','不再作为缺陷','新多人课堂已有教师与学生独立账号、活动隔离；旧practice仍是明确标注的同机演示。','实际多设备验收留到服务器部署后，不应把旧演示限制套到新课堂。','代码/backend/app/services/teaching.py')
add('E02','过程评价不持久化且不能跨轮汇总','部分完成','P2·教学管理','新课堂个人行动、反思、教师成绩及小智对照评价已持久化；关联前后轮可比较。','学期/跨班成绩看板、正式成绩单和教务系统对接仍未做；须按学校管理需求确定。','代码/backend/app/models/teaching.py')
add('E03','没有教师/班组/轮岗/课堂控制','部分完成','P2·教学管理','教师账号、班组标签、六岗、暂停/继续、情境注入及关联下一轮轮岗已实现。','通用班级名册、批量导入、任意跨课复用仍未做；现有复用限关联下一轮。','代码/backend/app/api/teaching.py')
add('E04','教学方案池未按班组区分','部分完成','P2·使用边界','旧演示新增cohort筛选；新多人课堂按服务器活动隔离。旧演示标签不是访问权限。','正式课堂使用新教学活动；如保留复杂同机跨班演示，继续验证深链接与历史版本选择的分组一致性。','代码/frontend/src/showcase/demoGroups.js')
add('E05','本机版本无限增长且无清理入口','已修复','已关闭','方案/演练各100份上限，已有导出与分组手工清理；不自动删除历史。','数量上限不保证永不超浏览器字节配额；保留存储失败提示，长期正式记录使用服务器。','代码/frontend/src/showcase/LocalDemoDataPanel.vue')
assert len(rows)==35
capabilities=[
 ('F01','多人同步教学','已实现，待部署验收','独立账号、服务端记录与轮询已有；不是必须使用WebSocket才算多人。真实网络/多设备按部署验收表执行。'),
 ('F02','AI事件到任务报告的职责链','原“仅admin可用”结论过时','权限已修复且接口/业务链有测试；仍需B05依据校验和F07多场景验证，不用原结论否定已实现能力。'),
 ('F03','教学经验进入知识库','教学范围已实现，真实转用需另设计','教学验收后Agent候选及专人审核已实现；不得自动写成真实业务已验证经验。跨域复用需来源标识、核实与独立审核。'),
 ('F04','教学验收环节','已实现','有独立验收岗，执行人不能验收自己；已含照片/SOP与退回补做测试。'),
 ('F05','教师与轮岗体系','部分完成','同E03：核心课堂流程已有；通用名册、批量导入与学期管理仍待需求确认。'),
 ('F06','向量RAG与PDF','未完成','同B10，不重复计算；分块检索不是未做RAG，当前缺的是向量语义检索和PDF实现。'),
 ('F07','第二场景的完整验证','P1·近期','已有强降雨和停电教学情境，但不能据已有强降雨全链推断停电已同等验证。补停电/通信中断的业务与教学链，含专业操作边界、审核与升级。'),
]
extras=[
 ('X01','真实小智效果','待教师/学生评价','工具已有，仍需真实初稿—建议—修订稿与独立评价；无数据前不报准确率/节时率。风险Agent专家、盲评及留出集评价仍未完成。'),
 ('X02','服务器和多设备课堂','按用户要求延期','部署模板、13项验收表已准备；HTTPS、代理、并发、断网、上传、成绩隐私和恢复待服务器部署后实测。'),
 ('X03','真实感知和自动识别','能力未实现','摄像头/无人机接入、真实图像识别尚未实现；目前为模拟图片与预设线索，不可当作实时监测成果。'),
 ('X04','动态Agent组装及本体推理','能力未实现','当前具有业务对象关联、规则及固定Agent流程；不等于自动组装通用Agent或通用ontology推理。'),
 ('X05','正式行政报送','未接入','可编制面向应急局的材料，但没有正式报送/行政审批接口；内部审核不代表行政批准。'),
 ('X06','活动级综合复盘报告','仍有缺口','事件报告、任务时间线、活动问题及整改存在；跨事件的综合活动复盘尚需统一口径和生成入口。'),
 ('X07','外部证据变化自动失效','部分覆盖','核实已按项跟踪活动/场地/岗位目录；所有外部材料更新、现场照片和实际到岗变化尚未完整联动。'),
 ('X08','教学课程实证','待任课教师确认','已提供课程方向映射及六岗要求；需与学校实际大纲、课时、评分量规及学生反馈核对，不宣称已完成课程认证。'),
 ('X09','Git远程备份','缺远程地址','本地已提交版本；尚未配置远程，git push未执行。需仓库地址及可用授权；数据库、上传附件和环境另行备份。'),
]
counts=Counter(r['status'] for r in rows)
priority=[
 ('第一批：现在可做','A07 → B05 → F07','统一审核岗读取权限；完善Agent依据校验；补停电场景全链验证。'),
 ('第二批：上线前','A11；A06与X02留到部署','完成浏览器写请求策略；实际服务器验证代理、初始化、Cookie、多设备与备份恢复。'),
 ('第三批：文档与代码整理','D04 → B10的PDF → B08/B09/C03','修复教学按钮上下文；完善可交付报告；统一状态与清理死代码。'),
 ('第四批：按课堂反馈','E02/E03；B10的检索；X06/X07','决定学期管理、混合检索和综合复盘范围；补全外部证据失效联动。'),
 ('扩容与新能力','B11、X03、X04、X05','先定义接入/扩容验收，再开发持久队列、真实感知、通用推理或正式报送。'),
]
md=['# 复兴小智 · 全量问题与剩余任务台账','', '**核对日期：2026-10-01｜代码基线：a5a3945**','',
'依据原《系统全量问题核对.md》逐项对照当前源码与已有验收记录。本轮是状态复核和文档整理，没有修改业务代码，也未重新运行全套测试。覆盖原第二节35项、第四节7项能力及当前9项补充边界；不是证明系统不存在其它未发现缺陷。原第一节和第三节为重复汇总，不重复计数。','',
'## 如何理解状态','',
'“已修复”针对原问题的触发条件，不保证相关模块所有问题都已解决；“部分完成”同时保留已实现和缺口；“待部署验收”表示代码/模板准备与实际环境验证分开。P1近期可继续开发，P1部署前须在上线前处理，P2为后续完善，P3为扩容前置条件。','',
'原35项当前状态：'+ '；'.join(f'{k} {v}项' for k,v in counts.items())+'。这些计数按原编号统计，存在重复风险主题，不能当作独立漏洞数量。','',
'## 推荐执行顺序','', '| 批次 | 对应编号 | 工作内容 |','| --- | --- | --- |']
for r in priority:md.append('| '+' | '.join(r)+' |')
md+=['','## 原35项逐项核对','', '| 编号 | 原问题 | 当前状态 / 优先级 | 当前事实 | 剩余工作与验收标准 | 依据 |','| --- | --- | --- | --- | --- | --- |']
for r in rows:
 md.append('| '+' | '.join([r['id'],r['title'],r['status']+' / '+r['priority'],r['current'],r['action'],f"[{Path(r['evidence']).name}](../{r['evidence']})"] )+' |')
md+=['','## 原7项业务能力重新判断','', '| 编号 | 能力 | 当前判断 | 剩余工作与边界 |','| --- | --- | --- | --- |']
for r in capabilities:md.append('| '+' | '.join(r)+' |')
md+=['','## 当前补充事项','', '| 编号 | 事项 | 状态 | 待完成内容 |','| --- | --- | --- | --- |']
for r in extras:md.append('| '+' | '.join(r)+' |')
md+=['','## 需要纠正的旧结论','',
'- 旧同机practice与新多人课堂是两套不同用途的入口；不能用旧模块没有登录/服务器存储，推断整个系统没有多人教学。',
'- 不存在v-html不能证明“没有XSS向量”；原文这句属于过度结论，本次不作完整安全认证。',
'- 旧执行入口被关闭是审核治理要求；不能为消除报错而恢复绕过审核的直接执行接口。',
'- 教学经验不自动进入真实业务知识库是隔离要求，不能简单标成缺陷。',
'- 同一数据库内按活动隔离，不等于每堂课使用物理独立数据库；测试时使用临时库，两者概念要区分。',
'- 不要求“所有Agent都校验document_id”：应按各自输出结构核对任务、事实、引用和统计的来源。',
'- 本机100份上限与清理入口缓解增长问题，但浏览器字节配额仍可能先耗尽；没有自动云同步保证。','',
'## 验证证据与限制','',
'基线已有71项后端、36项前端、构建及扩展教学/原业务Chrome回归记录；这些是历史验收证据，本次未重新运行。浏览器测试采用临时数据库、模型替身和部分资料夹具，不等于真实模型准确性、真实学生教学效果、Linux服务器或多设备性能验证。','',
'相关材料：[教学优先任务交付与待验收](教学优先任务交付与待验收.md)、[高优先级问题修复与验收](高优先级问题修复与验收.md)、[服务器部署与多设备验收](../部署/服务器部署与多设备验收.md)。','',
'原始清单保持不动，最新状态以本台账及对应代码为准。后续每项修复更新其编号状态、测试证据与提交版本；未实测项目不写“已验收”。','']
(OUT/'系统全量问题台账-20261001.md').write_text('\n'.join(md))
e=html.escape
cards=''.join(f'<div class="metric"><b>{v}</b><span>{e(k)}</span></div>' for k,v in counts.items())
options=''.join(f'<option>{e(k)}</option>' for k in counts)
trs=''
for r in rows:
 trs+=f'<tr data-status="{e(r["status"])}"><td><b>{r["id"]}</b></td><td><strong>{e(r["title"])}</strong><br><span class="badge">{e(r["status"])}</span><small>{e(r["priority"])}</small></td><td>{e(r["current"])}</td><td>{e(r["action"])}</td><td><a href="../{e(r["evidence"],quote=True)}">{e(Path(r["evidence"]).name)}</a></td></tr>'
def table(headers,items):return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in items)+'</tbody></table></div>'
html_doc='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>复兴小智｜全量问题台账</title>
<style>*{box-sizing:border-box}body{margin:0;background:#f1f5f8;color:#203445;font:15px/1.85 system-ui,-apple-system,"PingFang SC",sans-serif}header{background:#112b42;color:white;padding:48px max(24px,calc((100% - 1300px)/2))}header p{color:#bed3df;max-width:1050px}h1{font-size:34px;line-height:1.4;margin:10px 0}main{max-width:1350px;margin:auto;padding:28px 22px}section{background:white;padding:24px;border:1px solid #dce6ed;border-radius:12px;margin-bottom:24px}h2{font-size:23px;margin-top:0}a{color:#187b87}nav{display:flex;gap:20px;flex-wrap:wrap;margin:0 0 24px}.metrics{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:24px}.metric{padding:15px 25px;background:#fff;border:1px solid #dce6ed;border-radius:10px}.metric b{font-size:28px;display:block}.metric span{color:#597383}small{display:block;color:#647b89}.badge{display:inline-block;background:#e8f3f2;color:#236c63;padding:1px 9px;border-radius:5px;margin:6px 0}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;min-width:780px}th{background:#eef4f7;text-align:left;white-space:nowrap}td,th{padding:13px 12px;border-bottom:1px solid #e0e8ed;vertical-align:top}td:nth-child(2){min-width:185px}td:nth-child(3),td:nth-child(4){min-width:240px}td:last-child{overflow-wrap:anywhere}.tools{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:15px}input,select,button{font:inherit;border:1px solid #b6cbd7;border-radius:7px;padding:8px 12px;background:white}input{min-width:250px}.note{background:#edf7f6;border-left:4px solid #34887c;padding:14px 18px}li{margin:8px 0}@media(max-width:650px){header{padding:28px 20px}h1{font-size:27px}main{padding:18px 10px}section{padding:18px 14px}}@media print{body{background:white;font-size:10pt}.tools,nav,button{display:none}.scroll{overflow:visible}table{min-width:0}td,td:nth-child(2),td:nth-child(3),td:nth-child(4){min-width:0}header{padding:18px;color:#203445;background:white}header p{color:#203445}section{break-inside:auto}tr{break-inside:avoid}.metric b{font-size:18px}}</style>
<header><small style="color:#8de0d0">FUXING XIAOZHI · ISSUE REGISTER</small><h1>全量问题与剩余任务台账</h1><p>2026-10-01 · 代码基线 a5a3945<br>原35项逐条保留，区分代码缺陷、能力缺口与待实测事项。原7项业务能力及9项补充边界单列，不重复计算。</p></header><main>
'''+f'<div class="metrics">{cards}</div>'+'''<nav><a href="#priorities">执行顺序</a><a href="#issues">原35项</a><a href="#capabilities">业务能力</a><a href="#extras">补充事项</a><a href="#limits">证据与纠正</a></nav><p class="note">本次为源码状态复核与文档整理，未修改业务代码、未重新运行全套测试。服务器部署和多设备验收按用户要求暂缓；真实模型效果仍需实测。</p>'''
html_doc+='<section id="priorities"><h2>推荐执行顺序</h2>'+table(['批次','编号','工作'],priority)+'</section>'
html_doc+=f'<section id="issues"><h2>原35项逐项核对</h2><p>编号A/B/C/D/E分别对应原清单二.1至二.5。已修复针对原触发条件；本台账不保证没有其它未发现缺陷。</p><div class="tools"><input id="query" aria-label="搜索问题" placeholder="搜索编号、问题或关键词"><select id="status" aria-label="筛选状态"><option value="">全部状态</option>{options}</select><button onclick="window.print()">打印／保存PDF</button><span id="count" aria-live="polite">35项</span></div><div class="scroll"><table id="issues-table"><thead><tr><th>编号</th><th>原问题与状态</th><th>当前事实</th><th>剩余工作及验收标准</th><th>依据文件</th></tr></thead><tbody>{trs}</tbody></table></div></section>'
html_doc+='<section id="capabilities"><h2>原7项业务能力重新判断</h2>'+table(['编号','能力','判断','边界与工作'],capabilities)+'</section>'
html_doc+='<section id="extras"><h2>当前补充事项</h2>'+table(['编号','事项','状态','待完成内容'],extras)+'</section>'
html_doc+='''<section id="limits"><h2>证据与需要纠正的结论</h2><ul><li>旧同机演示不能代表新多人课堂；当前有教师、学生独立身份与服务端记录。</li><li>没有v-html不能证明不存在XSS；本次不是全面安全认证。</li><li>旧直接执行入口关闭是审核治理要求，不应重新开放。</li><li>教学经验不能未经核实自动进入真实业务知识库。</li><li>活动逻辑隔离、每课物理独立数据库、测试临时库是不同概念。</li><li>引用存在不等于结论正确；教师对照分数不等于模型准确率或因果效果。</li><li>基线历史验收：71后端、36前端、构建及两组隔离Chrome；本次没有重跑。测试模型与临时库不替代真实课堂、真实模型和服务器验收。</li></ul><p>原始清单保持不动。<a href="系统全量问题台账-20261001.md">打开同内容Markdown台账</a>；后续修复须记录编号、提交版本与实际测试证据。</p></section></main><script>const q=document.getElementById('query'),s=document.getElementById('status');function filter(){let n=0;document.querySelectorAll('#issues-table tbody tr').forEach(r=>{r.hidden=!(r.textContent.toLowerCase().includes(q.value.trim().toLowerCase())&&(!s.value||r.dataset.status===s.value));if(!r.hidden)n++});document.getElementById('count').textContent=n+' / 35项'}q.addEventListener('input',filter);s.addEventListener('change',filter)</script></html>'''
(OUT/'系统全量问题台账-20261001.html').write_text(html_doc)
print(dict(counts));print('Generated 35 original issues, 7 capability mappings, 9 additional boundaries.')
