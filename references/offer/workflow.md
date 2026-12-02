# 个性化求职工作流

这份指南对应当前版本。为降低招聘平台账号风险，本项目不登录 BOSS、不采集网页、不自动联系或投递。岗位由使用者从官方 App 手动整理，脚本只在本机处理导入的数据。

## 配置

1. 安装 Python 及 `requirements.txt` 中的依赖。
2. 复制 `assets/offer_profile.example.json` 为 `assets/offer_profile.json`，填写个人简历路径、招聘类型、期望城市、英语门槛、到岗时间和其他偏好。简历只保存在本机。
3. 复制 `assets/llm_config.example.json` 为 `assets/llm_config.json`。`protocol: codex` 使用已登录的 Codex CLI；`openai` 或 `anthropic` 使用单独配置的 API。两种模式不会自动互换，API 密钥不得提交到仓库。
4. 运行 `python scripts/utils/llm_check.py --no-call` 检查配置。此命令不发送模型请求。

## 导入岗位并筛选

复制 `assets/job_inbox.example.csv` 为本机忽略文件 `assets/job_inbox.csv`。每行应包含公司、职位、城市、有效岗位链接、招聘类型、完整 JD 和技能标签。招聘类型可用 `internship`、`campus_full_time`、`experienced_full_time`、`part_time` 或 `other`。类型未确认的记录应标为待复核。

```powershell
python scripts/offer/daily_workflow.py
```

每日流程按北京时间日期建立批次，依次执行简历匹配、去重与硬条件筛选、岗位簇趋势及简历改进建议、逐岗招呼草稿。空收件箱会提示补充 CSV 后退出。计划任务只读本地文件，不连接招聘网站。

也可以对单独文件执行一次导入：

```powershell
python scripts/offer/import_jobs.py --input "D:\jobs.csv" --run-dir "assets\my-run"
```

最多推荐 50 个合格的新岗位；50 是上限，不是数量保证。岗位池不足时按实际数量报告。已联系记录用于跨批排重，不用于补足数量。英语 CET-4 仅在 JD 明确列为硬性要求时淘汰；优先项或加分项只影响排序并写明原因。

## 复核岗位与简历方向

查看本批筛选结果和复核区，重点确认招聘类型、英语门槛、工作地点、到岗日期及 JD 原文。岗位簇建议需要指出多个 JD 中反复出现的要求、简历中能支持的原文依据、差距和可执行调整方向。没有简历证据的内容只能标为待补充或待核实。

本 Skill 只提供建议，不自动重写、生成或保存定向版简历。招呼语也是草稿，使用者检查后在官方 App 手动发送。

## 跟踪与历史记录

筛选与联系进度保存在本机 `assets/application_ledger.sqlite3`。历史版本的联系记录可以用以下命令迁移；已发送记录会保留，发送状态不明的记录会标记为需人工核对：

```powershell
python scripts/offer/migrate_legacy_ledger.py --source "旧版 Skill\assets\application_ledger.sqlite3"
```

查看与更新状态：

```powershell
python scripts/offer/track_jobs.py summary
python scripts/offer/track_jobs.py set --link "岗位链接" --status reply_received --note "HR 约电话沟通"
python scripts/offer/track_jobs.py show --link "岗位链接"
```

联系状态不明时，先到官方 App 核对，再手动更新台账；不要因脚本没有确认回执而重复联系。联系、投递、回复、面试、拒绝和 Offer 使用独立状态记录。

## 数据与安全边界

简历、个人档案、模型密钥、岗位收件箱、历史台账和运行报告都留在本机 `assets/` 忽略文件中。提交前运行 `python scripts/verify_public_repo.py` 检查公开文件。遇到平台验证或账号异常时，停止相关平台操作；本工作流不尝试规避验证或自动重试。
