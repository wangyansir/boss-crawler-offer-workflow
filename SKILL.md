---
name: boss-crawler-offer-workflow
description: 基于使用者手动导入的 BOSS 职位数据，筛选实习、校招、社招等岗位，匹配简历并给出按岗位方向分类的改进建议，跟踪联系、投递、回复和 Offer。用户想进行求职筛选、岗位比较、简历建议或进度跟踪时使用。
metadata:
  short-description: BOSS 求职检索与 Offer 跟踪
  author: Wang Yan (@wangyansir)
---

# BOSS 求职工作流

本 Skill 复用原 `boss-crawler` 的岗位 CSV、简历匹配与分阶段分析。所有用户可见内容用简体中文。BOSS 网页采集、登录、数据更新、自动联系与投递入口已停用。岗位由使用者从官方 App 手动整理后导入本机。

## 适用流程

求职目标与本地档案 → 人工导入岗位 CSV → 简历匹配与岗位复核 → 最多 50 个新岗位 → 岗位簇趋势和简历改进建议 → 招呼草稿 → 官方 App 人工联系与进度登记。

招聘类型支持实习、校招全职、社招全职、兼职及其他；招聘渠道另行标记。用户选择的招聘类型必须用于本批 CSV 筛选，并按 JD 再核验，不能仅凭“应届”“可转正”推断。类型或硬性条件不清的岗位进入复核，不计入推荐数。

## 模型与隐私

- `protocol: codex` 使用本机已登录 ChatGPT 账号的 Codex CLI，不需要 API key；订阅不等于 API 额度。
- `protocol: openai` 或 `anthropic` 使用用户配置的 API 地址、模型和密钥，可能产生独立费用。没有配置就停下说明；禁止静默切换模式或真实发送探测请求。
- API 密钥、简历、偏好、浏览器档案、岗位数据、台账和运行报告都留在本机忽略文件/目录中，不得放进公共仓库或对话。
- 个人偏好读取 `assets/offer_profile.json`；模型设置读取 `assets/llm_config.json` 或已配置的环境变量。模板只用于复制，不包含个人数据。

## 运行规则

1. 先读本次用户指定的招聘类型和渠道；未指定时沿用本机档案。用户要求跨类型时分类型搜索和报告，避免实习与全职混在一批。
2. 使用 `scripts/utils/llm_check.py --no-call` 做模型配置预检。该选项不发送模型请求。
3. 将人工整理且包含完整 JD 的岗位 CSV 导入本批：`python scripts/offer/import_jobs.py --input <岗位.csv> --run-dir <本批目录>`。
4. 每日流程可运行 `python scripts/offer/daily_workflow.py`。默认从 `assets/job_inbox.csv` 读取人工整理的新岗位，按北京时间日期创建独立批次，依次完成匹配、筛选、建议和招呼草稿；空收件箱时提示补充数据后退出。该模式只读本批文件，不访问 BOSS。
5. “每日目标 50”是去重、匹配和硬条件筛选后的新岗位上限。岗位不足就报告实际数，不拿历史岗位补数。
   每日脚本调用 `python scripts/offer/screen_jobs.py`，以脚本输出作为本批最多 50 个岗位的清单；用 `python scripts/offer/track_jobs.py` 查看或更新求职状态。
   筛选后运行 `python scripts/offer/resume_advice.py --run-dir <run_dir>`，根据本批岗位和结构化简历生成有 JD 与简历原文依据的岗位簇建议。
6. 推荐岗位必须保留公司、职位、城市、岗位类型、英语要求、JD 原文证据、匹配理由、链接和核验时间。历史链接去重；关闭状态、资格或 JD 不清楚的岗位单独列出。
7. 按显著不同的岗位簇汇总反复出现的要求，对照简历已有事实提出建议。明确区分可由简历支持、需要用户补充/核实、当前无证据。Skill 只给建议，不能改写、生成或保存定向简历。
8. 为入选岗位生成招呼草稿，由使用者在官方 App 手动联系并查看回复，再用 `scripts/offer/track_jobs.py` 登记结果。状态不明时先核对，避免重复联系。联系、投递、回复、面试和 Offer 分开记录。

## 运行入口

- 完整阶段、参数模板与故障恢复：[references/offer/workflow.md](references/offer/workflow.md)
- `references/stages/` 与 `references/cli.md` 是旧版自动化流程的历史资料，不属于当前受支持入口；不要按其中的采集、登录或投递命令操作。
- 运行目录定位：`python scripts/utils/where_am_i.py [run_dir]`
- 模型预检：`python scripts/utils/llm_check.py --no-call`
- 求职档案模板：`assets/offer_profile.example.json`
