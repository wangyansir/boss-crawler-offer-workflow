# BOSS 求职工作流 Skill

这是我开发并维护的一套个性化求职工作流 Skill。我想把筛岗位、对 JD、看简历差距、整理招呼草稿和跟踪后续进展，放到一条能连续使用的本地流程里。设计时我参考了 [boss-crawler-skill](https://github.com/zhansan379/boss-crawler-skill) 的分阶段处理、岗位 CSV 和匹配框架，并按自己的求职需求重新整理了使用流程。

我想把这些步骤放进同一条能接着跑的工作流里，而不是每次重新翻职位、再凭记忆找上次做到哪。账号出现短封后，我把日常流程改为手动整理岗位、本地筛选匹配和人工联系，减少自动化操作账号的风险。

我在本机记录中查到曾有 49 条招呼标记为已发送，后来账号提示异常。记录不能证明平台具体按什么规则限制账号，但足以说明继续让脚本登录、采集和联系会带来不必要的账号风险。因此公共版本会保留原有 CSV 与匹配能力，账号操作由使用者在官方 App 完成。

招呼岗位也不能只看数量。我现在先用筛选清单圈定本次联系范围；发送状态不清楚时先核对，不会自动重试。代码经过本地测试和模拟流程检查；当前工作流不对真实 BOSS 账号执行操作。

## 能做什么

- 导入人工整理的岗位 CSV，筛选实习、校招全职、社招全职、兼职等类别。
- 按本机简历和求职档案匹配岗位，保留 JD、链接、英语要求和筛选证据。
- 每批最多输出 50 个去重且符合硬条件的新岗位；供应不足时报告实际数量。
- 聚合不同岗位簇的要求，给出有简历证据的修改建议。只给建议，不生成或编辑简历文件。
- 准备招呼草稿，并跟踪已筛选、已联系、已投递、回复、面试和 Offer。
- 使用 ChatGPT/Codex 登录模式或用户配置的 API 模式。

## 安装

克隆仓库到 Codex 技能目录并安装 Python 依赖：

```powershell
$skillDir = Join-Path $env:USERPROFILE '.codex\skills\boss-crawler-offer-workflow'
git clone https://github.com/wangyansir/boss-crawler-offer-workflow.git $skillDir
python -m pip install -r (Join-Path $skillDir 'requirements.txt')
```

复制 `assets/offer_profile.example.json` 为 `assets/offer_profile.json`，填写自己的简历路径和偏好。复制 `assets/llm_config.example.json` 为 `assets/llm_config.json`。

默认 `protocol` 是 `codex`，需要本机安装 Codex CLI 并通过 ChatGPT 登录。API 模式需自行配置 `protocol`、`base_url`、`model` 和 API 密钥；API 费用由供应商单独计费。两种模式不会静默互换。密钥、简历、浏览器登录档案和求职数据均保存在本地忽略文件中。

安装后重启或刷新 Codex，再运行：

```powershell
python scripts/utils/llm_check.py --no-call
```

把 [assets/job_inbox.example.csv](assets/job_inbox.example.csv) 复制为本机 `assets/job_inbox.csv`，手动整理职位后运行 `python scripts/offer/daily_workflow.py`。它会在北京时间日期批次中运行简历匹配、最多 50 个岗位筛选、岗位方向建议和招呼草稿。可用 `python scripts/offer/import_jobs.py --input <岗位.csv> --run-dir <本批目录>` 单独导入并检查 CSV。

## 快速使用

完整配置、搜索、阶段恢复和状态跟踪步骤见 [`references/offer/workflow.md`](references/offer/workflow.md)。Skill 入口是仓库根目录的 `SKILL.md`。求职档案模板位于 [`assets/offer_profile.example.json`](assets/offer_profile.example.json)。

数量参数说明：配置中的 `daily_target` 是筛选后最多推荐数，上限为 50；它不保证每天能找到这么多合格岗位。

## 使用边界

登录验证、验证码或风控出现时暂停并交由用户处理。联系人消息或申请操作需要明确授权；状态不明时先核对，不自动重试。使用者应遵守 BOSS 直聘服务条款及适用法律法规，不得把本项目用于商业转售或给平台造成不合理负载。

## 上游与许可证

作者与维护者：**Wang Yan（[@wangyansir](https://github.com/wangyansir)）**。这是我开发的独立求职 Skill 仓库；其中沿用或改编的上游代码，继续按 MIT 许可保留原作者版权和来源说明。框架参考：[zhansan379/boss-crawler-skill](https://github.com/zhansan379/boss-crawler-skill)。
