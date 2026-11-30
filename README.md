# BOSS 求职工作流 Skill

这是一个基于 [zhansan379/boss-crawler-skill](https://github.com/zhansan379/boss-crawler-skill) 的整合版 Skill。保留 DrissionPage 的 BOSS 登录、岗位采集和分阶段流水线，增加可配置的招聘类别、最多 50 个新岗位筛选、简历建议、跨批状态跟踪和 Codex/ChatGPT 模型模式。

## 能做什么

- 搜索实习、校招全职、社招全职、兼职等类别，并把招聘渠道独立标注。
- 按本机简历和求职档案匹配岗位，保留 JD、链接、英语要求和筛选证据。
- 每批最多输出 50 个去重且符合硬条件的新岗位；供应不足时报告实际数量。
- 聚合不同岗位簇的要求，给出有简历证据的修改建议。只给建议，不生成或编辑简历文件。
- 跟踪已筛选、已联系、已投递、回复、面试和 Offer；默认先展示联系预览并等待确认。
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
python scripts/stages/boss_post_interactive.py --ensure-login
```

请在采集器打开的浏览器窗口登录 BOSS。采集器会持久复用自己的浏览器档案；在普通 Edge/Chrome 登录不会自动同步。

## 快速使用

完整配置、搜索、阶段恢复和状态跟踪步骤见 [`references/offer/workflow.md`](references/offer/workflow.md)。Skill 入口是仓库根目录的 `SKILL.md`。求职档案模板位于 [`assets/offer_profile.example.json`](assets/offer_profile.example.json)。

数量参数说明：配置中的 `daily_target` 是筛选后最多推荐数；BOSS 的 `count` 是每个关键词×城市采集数，`min_count` 是稀少岗位提醒阈值。它们不是同一个数。

## 使用边界

登录验证、验证码或风控出现时暂停并交由用户处理。联系人消息或申请操作需要明确授权；状态不明时先核对，不自动重试。使用者应遵守 BOSS 直聘服务条款及适用法律法规，不得把本项目用于商业转售或给平台造成不合理负载。

## 上游与许可证

本仓库保留上游项目的来源说明，并继续按其 README 声明的 MIT 许可分发。原始项目为 [zhansan379/boss-crawler-skill](https://github.com/zhansan379/boss-crawler-skill)。本仓库增加了 Codex/ChatGPT 模式、跨平台浏览器配置、求职档案、招聘类型筛选和岗位进度工作流。
