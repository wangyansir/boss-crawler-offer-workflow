---
name: boss-crawler-offer-workflow
description: 基于 BOSS 直聘搜索和筛选实习、校招、社招等岗位，匹配简历并给出按岗位方向分类的改进建议，跟踪联系、投递、回复和 Offer。用户想进行求职检索、岗位比较、简历建议或进度跟踪时使用。
metadata:
  short-description: BOSS 求职检索与 Offer 跟踪
---

# BOSS 求职工作流

本 Skill 以原 `boss-crawler` 的 DrissionPage 采集与分阶段流水线为核心。所有用户可见内容用简体中文。详细安装、配置、恢复步骤见 [references/offer/workflow.md](references/offer/workflow.md)；只在本次需要时读取。

## 适用流程

求职目标与本地档案 → 简历解析 → 参数确认 → BOSS 登录检查 → 分阶段采集 → 简历匹配与岗位复核 → 最多 50 个新岗位 → 岗位簇趋势和简历改进建议 → 联系/投递进度 → 回复、面试和 Offer 跟踪。

招聘类型支持实习、校招全职、社招全职、兼职及其他；招聘渠道另行标记。用户选择的招聘类型必须用于 BOSS 查询，并按 JD 再核验，不能仅凭“应届”“可转正”推断。类型或硬性条件不清的岗位进入复核，不计入推荐数。

## 模型与隐私

- `protocol: codex` 使用本机已登录 ChatGPT 账号的 Codex CLI，不需要 API key；订阅不等于 API 额度。
- `protocol: openai` 或 `anthropic` 使用用户配置的 API 地址、模型和密钥，可能产生独立费用。没有配置就停下说明；禁止静默切换模式或真实发送探测请求。
- API 密钥、简历、偏好、浏览器档案、岗位数据、台账和运行报告都留在本机忽略文件/目录中，不得放进公共仓库或对话。
- 个人偏好读取 `assets/offer_profile.json`；模型设置读取 `assets/llm_config.json` 或已配置的环境变量。模板只用于复制，不包含个人数据。

## 运行规则

1. 先读本次用户指定的招聘类型和渠道；未指定时沿用本机档案。用户要求跨类型时分类型搜索和报告，避免实习与全职混在一批。
2. 使用 `scripts/utils/llm_check.py --no-call` 做配置/登录预检。该选项不发送模型请求。
3. 使用 `scripts/stages/boss_post_interactive.py --ensure-login` 检查采集器自己的持久浏览器档案。若需要登录，用户必须在采集器打开的浏览器窗口登录；不要把普通浏览器已登录当成采集器已登录。每次使用同一浏览器档案和固定配置端口，不启用会换临时档案的自动端口。
4. 按 `scripts/utils/where_am_i.py` 指示一次运行一个流水线阶段。阶段执行前先读 [对应阶段说明](references/stages/04-crawl.md) 或该阶段表格中的参考文件；不要用一条命令越过岗位复核等停点。只需招呼语时，材料阶段使用 `--resume-mode skip`，发送时使用 `--no-image`。
5. “每日目标 50”是去重、匹配和硬条件筛选后的新岗位上限，不是原始爬取量保证。爬虫 `count` 是每个关键词×城市的条数上限，`min_count` 是池子不足提示；两者不能当作最终岗位目标。岗位不足就报告实际数，不拿历史岗位补数。
   match 完成后运行 `python scripts/offer/screen_jobs.py --run-dir <run_dir> --profile assets/offer_profile.json`，以脚本输出作为本批最多 50 个岗位的清单；用 `python scripts/offer/track_jobs.py` 查看或更新求职状态。
   筛选后运行 `python scripts/offer/resume_advice.py --run-dir <run_dir>`，根据本批岗位和结构化简历生成有 JD 与简历原文依据的岗位簇建议。
6. 推荐岗位必须保留公司、职位、城市、岗位类型、英语要求、JD 原文证据、匹配理由、链接和核验时间。历史链接去重；关闭状态、资格或 JD 不清楚的岗位单独列出。
7. 按显著不同的岗位簇汇总反复出现的要求，对照简历已有事实提出建议。明确区分可由简历支持、需要用户补充/核实、当前无证据。Skill 只给建议，不能改写、生成或保存定向简历。
8. 使用筛选名单联系时，`apply.py` 必须传入 `--offer-list <run_dir>/deliver/offer_screen.json --no-image`。脚本会限定推荐名单，并检查本机联系动作、数量和附件设置。演练后由用户确认再加 `--yes`。发送状态不明时先核对，不能自动重试。将筛选、联系、投递、回复、面试和 Offer 分开记录。

## 运行入口

- 完整阶段、参数模板与故障恢复：[references/offer/workflow.md](references/offer/workflow.md)
- 官方阶段细节：`references/stages/`，只读当前要执行阶段的文件
- 运行目录定位：`python scripts/utils/where_am_i.py [run_dir]`
- 模型预检：`python scripts/utils/llm_check.py --no-call`
- 求职档案模板：`assets/offer_profile.example.json`
