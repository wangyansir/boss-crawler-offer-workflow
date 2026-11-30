# BOSS 求职工作流 Skill

这是我从 [boss-crawler-skill](https://github.com/zhansan379/boss-crawler-skill) 接着做的个人项目。原来的采集流程是一个不错的起点，但职位抓下来之后，求职里真正花时间的事还在后面：岗位是不是实习、地点和到岗时间合不合适、英语要求是不是硬门槛，以及联系过之后有没有回复。

我想把这些步骤放进同一条能接着跑的工作流里，而不是每次重新翻一堆职位、再凭记忆找上次做到哪。项目因此保留原有的 DrissionPage 登录与采集路径，逐步补上个人筛选条件、岗位状态记录和按岗位方向整理简历建议。

联调时有个很具体的卡点：我在 Edge 登录了 BOSS，采集器却仍然显示未登录。后来查下来，原因是采集器用的是另一份浏览器档案，两个窗口的登录状态不会互通。这让我把“用采集器自己的档案登录，并用同一份档案继续运行”当成必须走通的流程；遇到验证码或风控就停下来交给使用者处理。

招呼岗位也不能只看采集数量。我现在先用筛选清单圈定本次联系范围；发送状态不清楚时先核对，不会自动重试。代码经过本地测试和模拟流程检查；真实 BOSS 账号下的完整采集与联系流程还没有做完端到端验证。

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
