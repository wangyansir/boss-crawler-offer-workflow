"""Guard account-facing BOSS automation in the public workflow."""


def block_account_automation(action):
    raise SystemExit(
        '已停用 BOSS %s。请在官方 App 手动查看职位或联系；本 Skill 仅处理本地岗位资料。'
        % action
    )
