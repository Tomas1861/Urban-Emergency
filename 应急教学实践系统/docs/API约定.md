# 应急案例教研 · 首版接口约定

独立应用，端口5186，同源静态页面和FastAPI，独立SQLite。旧复兴小智不修改。API前缀`/api`；鉴权`Authorization: Bearer token`。JSON错误`detail`。状态冲突409，权限403，参数422。各对象有id、rev；编辑带expected_rev防覆盖。所有写请求可带Idempotency-Key，服务端实现关键创建/生成/提交/导入的幂等。

## 公共
- POST /auth/login {username,password} → {token,user:{id,name,role,username}}
- GET /auth/me；POST /auth/logout；GET /health
- GET /users：教师可取学生名册及审核人；管理员全部；学生仅自身。
- GET/POST /admin/users，POST /admin/backup 管理账号/下载备份。

## 案例（cases.py负责）
- GET/POST /cases；POST {title,kind:'synthetic'|'real',purpose?} → case
- GET/PUT /cases/{id}；PUT {expected_rev,title?,purpose?,analysis?,package?}；只有编制者编辑。case包含sources[],analysis{...},candidates[],package{},reviewers[],reviews[],status,draft/confirmed/review/approved,rev。
- POST /cases/{id}/sources {title,text,category,verification,published_at?,event_at?,expected_rev?}；POST /cases/{id}/upload multipart file，返回解析预览source(segments[{locator,text}],warnings,confirmed:false)。POST /cases/{id}/sources/{sid}/confirm；PUT /cases/{id}/sources/{sid} {text,expected_rev} 创建新来源版本，标记影响，旧版本保留。
- POST /cases/{id}/analyze {expected_rev,section?} → case；生成仅为candidate，never覆盖；POST /cases/{id}/candidates/{cid}/adopt {expected_rev}，POST /cases/{id}/confirm-analysis {expected_rev}。
- POST /cases/{id}/convert {expected_rev,course,objectives,minutes,mode,task_count?} → case含可编辑package，默认2阶段3题。
- POST /cases/{id}/submit-review {expected_rev,reviewer_ids:[id]}；POST /cases/{id}/review {expected_rev,layer:'facts'|'teaching',decision:'approve'|'reject',comment}；不得自审，双层通过后approved。
- GET /cases/{id}/export → approved package JSON；POST /packages/preview {package} → {valid,errors,summary}；POST /packages/import {package} → case，仅教师，事务性幂等；交换包仅校验结构不能信任外部审核身份，导入后需本地独立复核。
- 已批准不可原地编辑；POST /cases/{id}/fork → 新版本case，可编辑，旧课堂快照不变。

## 案例包结构（共享契约）
{schema_version:1,package_id,version,title,kind,course,objectives:[string],minutes:90,mode:'discussion'|'focused'|'roles',stages:[{id:'s1',title,order:1}],materials:[{id,title,text,stage_id,visibility:'student'|'teacher',source_refs:[],synthetic:true}],tasks:[{id,title,prompt,goal,stage_id,material_ids:[],deliverable,rubric:[{label,max_score:25}],teacher_guide,work_type:'individual'|'group',required:true,ai_allowed:true,minutes:20,source_refs:[]}],teacher_guide,analysis,source_versions:[],reviews:[]}

## 课堂（classrooms.py负责）
- GET/POST /classrooms；POST {title,course,case_id,mode,student_ids:[],groups:[{id,name,member_ids:[]}],seats:{'coordinator':id,'analyst':id,'planner':id,'reviewer':id,'executor':id,'observer':id}} → classroom。
- GET /classrooms/{id}：教师全量，学生仅已发布的当前及历史阶段任务/材料、自己的作答、自己小组成果及已发布评价，永不返回完整package或来源全文。classroom字段id,title,course,mode,status:'draft'|'active'|'paused'|'review'|'completed',stage_index,stages,tasks,materials,students,groups,answers,group_work,feedback,reflections,corrections,events,rev。
- PUT /classrooms/{id} {expected_rev,title?,course?,package?,student_ids?,groups?,seats?} 仅draft编辑，package结构验证。
- GET /classrooms/{id}/preview?stage=0 返回该阶段学生裁剪视图。
- POST /classrooms/{id}/control {expected_rev,action:'publish'|'pause'|'resume'|'next_stage'|'review'|'reopen'|'complete'|'publish_grades'}，结课要求每人每必做题final、有逐题反馈、个人反思；roles另要求独立业务审核验收经验复盘完成。
- POST /classrooms/{id}/answers {task_id,kind:'initial'|'revision',text,reason?}；先锁定初稿后允许修订，重复相同请求不追加，不依赖AI。记录revision列表和材料快照。
- POST /classrooms/{id}/hints {task_id} 仅本人初稿之后、任务AI允许、课堂active；返回{hint,provider,context_material_ids}，未配置AI则启发式提示并明确标识。
- POST /classrooms/{id}/groups/{gid}/work {task_id,text,contribution}；个人贡献另记录，不能代替初稿。GET视图仅本组。
- POST /classrooms/{id}/feedback {student_id,task_id,scores:[number],comment}，按rubric范围校验，绑定answer版本。POST /classrooms/{id}/assessment {student_id,scores:[number x4],comment}可选各25分。
- POST /classrooms/{id}/reflection {text}；POST /classrooms/{id}/corrections {title,text,stage_id}教师显式更正。
- GET /classrooms/{id}/export 返回权限过滤的JSON学习档案；GET /classrooms/{id}/materials/{mid} 同权限；GET /classrooms/{id}/search?q= 仅可见材料检索。
- POST /classrooms/{id}/workflow {action:'submit_plan'|'approve_plan'|'submit_execution'|'accept_execution'|'submit_experience'|'approve_experience',text}仅roles模式对应席位，独立审核，返回课堂。
- POST /classrooms/{id}/rotate {title?}结课后创建新轮次draft，轮换岗位，无继承作答/成绩。

## 运行与测试
用现有Python解释器作为安装缓存；新代码不import旧应用、不读取旧数据库/密钥。教学演示账户仅本机seed，教师teacher、审核reviewer、学生student1..6、管理员admin，初始密码Demo123!，页面标明演示。生产运行必须通过环境关闭DEMO_SEED并创建管理员。AI默认未配置，规则整理不冒称模型生成；可通过本应用独立环境AI_BASE_URL/AI_MODEL/AI_API_KEY启用兼容chat/completions接口。

## 2026-10-16 复核修复新增接口
- `PUT /api/admin/users/{id}`：管理员改姓名、停用/启用（`active`）、重置密码（`password`）；停用或改密立即撤销该账号会话；不能停用自己或最后一个可用管理员。
- `POST /api/auth/password`：本人改密（`old_password`、`new_password`），保留当前会话、撤销其余会话。
- `POST /api/cases/{id}/archive`、`POST /api/classrooms/{id}/archive`：`{archived:true|false}` 归档/取消归档；列表默认不含归档，`?archived=true` 包含；进行中课堂和审核中案例不可归档；不删除数据。
- `POST /api/classrooms/{id}/task-corrections`：课堂开放后更正已开放任务的 `prompt/goal/deliverable/teacher_guide/minutes`，或仅改量规说明文字（不可改项数和分值）；需 `expected_rev` 与 `reason`；记录更正前后值，学生既有作答与材料快照不变，学生视图不含 `teacher_guide`。
- `GET /api/cases/{id}/sources/{sid}/download?current=true`：来源被修订后下载当前修订正文；默认仍下载上传的原件，响应头 `X-Source-Version` 标明对应版本，来源上 `original_file.superseded_by_version` 标记原件已被取代。
- 分析引用校验覆盖分析中所有 `source_refs`（不只 facts），教学包校验同样检查 `analysis` 内引用；教学包 2MB 限制按 UTF-8 字节计。
- 幂等缓存 `requests` 新增 `at` 列，保留 2 小时、最多 2000 行，写入时清理。
- `POST /api/cases/{id}/facts/{fact_id}/status`：设置事实级核对状态 `material_record|cross_checked|conflicting|unverified`，与来源类别、来源核实、版本状态分别保存；已核对须填 `check_note`，存在冲突须关联已有 `conflict_ids` 或用说明新建冲突条目（`analysis.conflicts[].fact_ids` 双向关联）；保存后分析需重新确认。确认分析时校验这些字段。
- `POST /api/cases/{id}/impacts/acknowledge`：`{scope:'analysis'|'tasks'}`，教师手工确认已核对来源更正影响；`tasks` 同时清除 `package_needs_review`。影响记录 `impacts[]` 新增 `analysis_items`（事实以外章节中引用该来源的条目）。
- 小组贡献：同一成员再次保存只更新自己的那条贡献（`version` 递增，旧版入 `history`，确认清零），共同成果文字有变化才递增 `rev` 并入历史；`POST /classrooms/{id}/groups/{gid}/contributions/{uid}/confirm`（`task_id`、`version`）由非作者的组员或教师确认某一版本，作者不能自确认；`/groups/{gid}/work` 可带 `expected_work_rev`，不一致返回409。确认不是结课必要条件，仅留痕并在教师页与学生页显示。
- `POST /api/cases/{id}/analyze`：同一案例刚生成且尚无任何修改时再次请求（120 秒内、同部分、同来源版本）返回已有候选，不重复创建；传 `force_new:true` 可有意重新生成。
- `POST /api/cases/{id}/annotations`、`DELETE /api/cases/{id}/annotations/{aid}`：编制者私有批注（`target` 如 `section:facts`、`fact:fact_1`），不使确认失效，不出现在审核人视图和导出包。
- `GET /favicon.ico` 返回 204；新建课堂不再默认勾选前6名学生；来源解析确认可填核对备注。
