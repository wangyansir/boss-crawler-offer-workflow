# 个性化求职工作流

## 一次性安装

1. 安装 Python 和仓库 `requirements.txt` 中依赖；Skill 目录就是仓库根目录。
2. 复制 `assets/offer_profile.example.json` 为 `assets/offer_profile.json`，填写自己的简历路径、招聘类型和求职偏好。简历文件留在本机。
3. 默认模型模式是 Codex：安装 Codex CLI 并确认 `codex login status` 显示已通过 ChatGPT 登录。该模式复用 ChatGPT 登录，不使用 API key。若选 API 模式，在 `assets/llm_config.json` 配置供应商、端点和模型；密钥只保存在该被忽略文件或环境变量中。
4. 复制 `assets/llm_config.example.json` 为 `assets/llm_config.json`。选择 API 时显式设置 `protocol` 为 `openai` 或 `anthropic`；选择 ChatGPT/Codex 时保持 `codex`。不自动切换，也不在没有用户要求时发送连通性请求。
5. 首次运行执行 `python scripts/utils/llm_check.py --no-call`，然后执行 `python scripts/stages/boss_post_interactive.py --ensure-login`。在采集器实际打开的浏览器窗口登录 BOSS；登录档案会保存在本地。普通浏览器的登录态不会自动复制过来。

## 浏览器配置

默认固定使用端口 9222 和 `assets/chrome_user_data` 持久档案。`BOSS_BROWSER_PATH` 可指定 Chrome/Edge 可执行文件，`BOSS_CDP_PORT` 可更改调试端口，`BOSS_BROWSER_DATA_DIR` 可更改档案位置。不要每次随机更换端口或档案；否则登录态无法稳定复用。浏览器窗口/配置目录已存在时不要启动第二个使用相同档案的浏览器进程。

## 搜索批次

1. 先确定本批招聘类型、渠道、城市和关键词。可选类型：`internship`、`campus_full_time`、`experienced_full_time`、`part_time`、`other`。多个类型分开运行，避免把校招全职和实习混在同一批。渠道 `campus`/`experienced` 是独立维度。
2. 使用流水线解析简历并推断搜索参数。确认参数时检查城市、岗位簇、经验/学历、到岗时间以及 BOSS 的实习/全职筛选值；不要只依据模型猜测。
3. 每次只运行当前阶段。`where_am_i.py` 是运行目录状态入口；先读它指向阶段的参考文件，再使用 `pipeline.py --from <stage>`。禁止将整个过程压成一条命令越过复核闸门。
4. `daily_target=50` 表示最终最多输出 50 个去重、匹配且满足硬条件的新岗位。`per_query_limit` 才是每个城市×关键词的原始采集条数；它乘以城市数和关键词数，不能直接改成 50。`minimum_pool_size` 只是岗位池稀少提示。没有足够合格新岗位时如实报告数量。
5. 核对职位原文和硬条件后，按匹配分数排序并截取目标数量。无链接、JD 不完整、岗位类型不明、已关闭或关键资格不明的岗位放在复核区，不计入合格数量。跨批去重时历史数据只用于排重/状态，不用于补足本批数量。

## 岗位簇和简历建议

按职责聚合相似 JD，比较各岗位簇反复出现的技能、学历/经验门槛、英语要求和到岗条件。每条建议提供 JD 引文、简历原文依据、差距和可执行调整方向，并分成：已有简历事实可突出、需要用户补充或核实、当前没有证据。Skill 不生成或编辑定向简历；不得把 JD 的技能要求写成候选人技能。

生成方向建议：

```powershell
python scripts/offer/resume_advice.py --run-dir "assets/你的运行目录"
```

脚本只在多个岗位重复出现同一技能要求时列为趋势，并引用岗位 JD 与本机结构化简历中的原文。未找到简历依据的要求标为待核实。

英语要求区分硬性、优先/加分、未注明、不要求。用户没有 CET-4 时，仅在 JD 明确要求通过 CET-4 且为硬性条件时标为不满足；优先/加分要求降低排序并说明，不能误当作硬性淘汰。

## 仅生成招呼语并联系

本 Skill 不生成定向简历。若用户授权了联系，可在 `materials` 阶段显式使用 `--resume-mode skip`，确保只生成招呼语；公共默认使用 `--greeting-mode default`，按模板生成，不产生模型调用。需要 AI 个性化文案时再切换 `--greeting-mode ai`，先说明会调用当前模型。只发送招呼时 `apply.py` 必须带 `--offer-list <run_dir>/deliver/offer_screen.json --no-image`，不上传简历附件。

`contact_policy` 允许 `review_then_confirm`（默认）或由用户在本机明确配置的有限持续授权。持续授权必须限定岗位类型、动作、批次数和附件策略。例如，明确只为筛选出的实习岗位发送招呼，不能据此自动投正式岗位或上传附件。使用者可以随时撤回本地授权。

## 联系、进度与异常

公开默认仅生成逐岗招呼预览。用户确认具体岗位及动作后才使用 `apply` 发送或投递。发送/申请状态不明、浏览器中断或验证码出现时暂停核验，严禁直接重试。联系、申请、回复、面试、拒绝、撤回、Offer 状态分开统计。回复检查只读；替用户发送回复、上传附件、提交申请都需要明确授权。

登录失效时重跑 `--ensure-login`，不要换到普通 Edge/Chrome 档案。阶段部分成功退出码 `3` 时先读取已生成产物，只补失败条目，避免整批重跑。

## 筛选最多 50 个新岗位

完成 `match` 后先检查 `state/qualified_jobs.json`，然后运行：

```powershell
python scripts/offer/screen_jobs.py --run-dir "assets/你的运行目录" --profile assets/offer_profile.json
```

脚本按输入岗位匹配排序去重，检查链接、失效状态、岗位类型和 CET-4 硬性要求，输出 `deliver/offer_screen.json` 与 `.csv`。未知类型或缺完整 JD 的记录进入复核区，不计入推荐数。`daily_target` 最大 50；`--target` 可临时调小，不能超过 50。只有推荐列表和复核列表会进入本地台账；排除和超限记录不会误写为已联系。

BOSS 的 `--count` 是每个关键词×城市的条数上限。如果 4 个关键词搜 8 个城市且每组 `count=10`，原始采集上限约 320 条，再由匹配与筛选得到最多 50 条推荐。若不足 50，报告缺口和过滤原因；不自动扩大到不可控范围。

招聘类型映射：`internship`→BOSS“实习”，校招/社招全职→BOSS“全职”，`part_time`→BOSS“兼职”。校招与社招是渠道维度；全职岗位只有 JD 能支持渠道判断时才自动标记，否则复核。多个类型需分开运行，档案 `recruitment_types` 应设为当前这一批的类型。

## 求职状态

筛选结果写入同一份本地 `assets/application_ledger.sqlite3` 数据库。历史链接用于去重；投递模块继续使用其中的发送保护记录。状态查询和更新示例：

```powershell
python scripts/offer/track_jobs.py summary
python scripts/offer/track_jobs.py set --link "https://www.zhipin.com/job/职位ID" --status reply_received --note "HR 约电话沟通"
python scripts/offer/track_jobs.py show --link "https://www.zhipin.com/job/职位ID"
```

支持 `screened`、`needs_review`、`shortlisted`、`contact_pending`、`contact_sent`、`applied`、`reply_received`、`interview`、`rejected`、`withdrawn`、`offer`、`closed`、`send_status_unknown` 和 `not_selected`。状态变更保留时间和说明。发送状态不明时禁止自动重试。

日程由使用者自己的 Codex 自动化配置管理，不写入公共仓库。个人用户可沿用本机 18:00 的筛选计划；公共模板不预设某人的时间、城市或简历。

公共档案模板使用 `contact_policy: "review_then_confirm"`。`--offer-list` 模式会运行时读取本机档案，检查 `contact_actions`、`contact_max_per_run` 和 `send_attachments`，并只接受筛选报告中的推荐岗位。任一岗位状态不明、重复或缺少有效 JD 时都不能发送。消息发送与申请、附件上传是不同授权范围。
