# 复兴小智

正式名称：复兴小智。副标题：量子城市·复兴岛应急管理协同平台。统一入口是岗位协同工作台，小智是智能辅助伙伴。

## 目标
以活动为主线，完成活动资料、事前风险评估与预案、人工核对、事中处置、岗位任务执行和复盘的业务闭环。大模型从关联资料生成可编辑初稿；缺失事实不得编造。

## 使用对象与边界
当前按活动组织方的安全管理、方案编制、审核与现场岗位协作设计。杨浦区应急管理局是用户指定的风险报告接收单位；系统尚未接入其报送或审批接口，人工确认不等于行政审批。

## 技术与目录
- `代码/frontend`：Vue 3、Vite、Element Plus，含教学展示与业务页面。
- `代码/backend`：FastAPI、SQLAlchemy、SQLite、本地 `.venv-local`；大模型通过既有配置调用。
- 线上部署：`http://111.231.140.123:8080/`（腾讯云 Ubuntu，SSH 用户 ubuntu，本机密钥登录；同机还有其他项目，只动复兴小智）。代码 `/opt/fuxing/{backend,frontend/dist}`，systemd 服务 `fuxing-backend`（127.0.0.1:8000，单进程），nginx 站点 `/etc/nginx/sites-available/fuxing`，数据库与上传 `/var/lib/fuxing/`，配置 `/etc/fuxing/backend.env`，备份 `/var/backups/fuxing/`。服务器 Python 3.14；`site-packages/app` 另有一份代码副本，更新时须与 `/opt/fuxing/backend/app` 同步替换。服务器非 Git 检出，按“本地构建打包→备份→副本预演→切换”更新。
- 代码仓库：GitHub `Tomas1861/Urban-Emergency`（远程 `origin`，主分支 `main`；`archive-20260930` 为早期旧版存档）。
- DGX Spark（`ssh lixin-spark`，经线上服务器 frp 的 23022 端口中转，用户 lixin，与危化品项目共用）：`~/projects/FuXin/perception/` 运行多元感知识别服务（YOLO 检测＋姿态，容器 `fuxing-perception`，仅监听 127.0.0.1:8620）；同机 8000 端口是危化品项目的 Qwen3.8-27B（vLLM，已限到约75G）。后端通过 `PERCEPTION_URL`／`PERCEPTION_TOKEN` 调用识别服务，留空即不启用；线上经 frp 转发访问（Spark 容器 `fuxing-perception-frpc` → 服务器 127.0.0.1:28620，不对公网开放；服务器 `frps.toml` 的 allowPorts 已放行 28620，重启 frps 会让到 Spark 的 SSH 短暂断开）；本地开发需先 `ssh -N -L 8620:127.0.0.1:8620 lixin-spark`。该机 PyTorch 须关闭 cuDNN，否则检测框错误。感知页看图研判默认由后端直接调用 DeepSeek Flash（支持图片，约7秒），可切换为识别服务的 `/analyze`，它经 Docker 网桥 172.17.0.1:8000 调用同机 Qwen 读图，一次只放行1路，约30秒；Qwen 密钥与识别令牌放在 Spark 的 `~/.config/fuxing/perception.env`（容器 `--env-file` 读入）。Spark 侧改动按该项目约定记录在 `docs/agent/reports/`。
- 前端本地端口 5173，当前本机后端 8001（与 Vite 代理一致；部署模板默认 8000）。配置密钥不得写入文档或日志。
- 根目录统一使用 Git 管理前后端与项目文档；旧前端仓库元数据完整保存在本机 `.git-history/frontend.git`，不纳入新仓库。
- `应急教学实践系统`：2026-10-15 起按用户确认新建的独立教学系统（应用名“应急案例教研”），FastAPI + 独立 SQLite + 原生前端，端口 5186，数据仅存 `data/teaching.sqlite3`，独立账号与模型配置，不共用复兴小智的代码库、数据库和密钥；同时包含案例备课与课堂实践。2026-10-16 用户确认课堂实践改由该系统承担（复兴小智不再扩展课堂功能），需求说明 `文档/应急管理课程教学与特殊案例分析需求说明-20261015.md` 已按此回写；文中“课堂侧/上游”分别指其“课程实践/案例备课”模块。

## 实施原则
保留现有数据与教学演示；业务活动按活动 ID 隔离。确认记录绑定不可变版本，编辑后重新确认。执行记录不得被重新生成或重复确认覆盖。数据库变更优先增量迁移。

感知介绍视频的场景必须以复兴岛船台公园真实参考为依据，不用其他城市或公园替代。人物与风险情节可以合成演练，须与实际现场记录区分；标注样式和预设置信度不等于系统已经运行真实视觉识别。最新制作要求包括固定摄像头、PTZ、无人机、手持巡查，以及安全帽、火源、堆放、闯入和聚集五类示例。2026-11-13 用户确认：多元感知页面不逐图标注素材来源或生成方式，只保留一处页面级说明。

## 验证
后端使用 `.venv/bin/python -m pytest -q`（`.venv-local` 已失效），前端使用 `node --test tests/` 与 `npx vite build`。浏览器回归在 `代码/frontend/tests/browser/` 下五个脚本（workbench、teaching、hardening、preparation、agent-lab），各自起临时库与模型替身，需 `PLAYWRIGHT_MODULE` 指向 playwright-core 和本机 Chrome；脚本在 `.venv-local` 缺失时自动改用 `.venv`。测试数据库与实际业务数据库隔离。
多设备与并发实测只对服务器上的预演实例跑（正式库副本、单独环境文件、端口18000，测完删除）：`tests/browser/classroom-multidevice.cjs`、`代码/backend/scripts/classroom_load_test.py`。预演实例必须用自己的环境文件覆盖 `DATABASE_URL` 等；`systemd-run --setenv` 会被 `EnvironmentFile` 盖掉而连到正式库。
独立教学系统在 `应急教学实践系统/` 下使用 `../代码/backend/.venv-local/bin/python -m unittest discover -s tests -v`；复核证据与可复跑脚本见 `文档/工具/复核应急教学实践系统-20261016/`。

## 岗位协同
按活动授权现场执行、协同调度、审核批准、经验管理职责，允许一人兼任。任务提交后独立验收；方案提交人不能批准自身方案，任务执行人不能验收自身任务。经验由 Agent 在任务验收后自动提炼，普通用户不提交经验；经验审核员核对、修改并发布后才可复用，可撤回，采用快照保留。系统管理员负责账号与活动授权。

## 教学与业务的关系
业务以“事前筹备—事中处置—事后复盘”为主线，感知现实与协同合作贯穿各阶段，经验经审核后反哺后续工作。教学训练学生判断事实与未知、承担岗位职责、使用和质疑小智建议；教学记录、评分与真实业务批准必须区分。实践与推演是方法，评价应依据决策、行动及证据，不把二轮进步直接解释为因果效果。

## 需求文档
整体需求基线位于 `文档/复兴小智-整体需求与功能规格-AI详细版.md`，沟通说明位于 `文档/复兴小智-整体需求与功能说明-人读精炼版.md`。两份均区分实现现状和规划；具体实现边界与下一步查阅 PROJECT_STATUS.md。

多人教学按“教师发布情境 → 学生独立分岗登录 → 编制与审核 → 执行反馈 → 独立验收 → 经验审核 → 教师带领复盘”推进。课堂与真实业务逻辑隔离，个人行动作为教师评价依据，学生仅查看自己的已发布成绩。
