# MailPilot for Codex

[English](README.md) · [安装](docs/installation.md) · [使用指南](docs/usage.md) · [邮件预览](examples/preview.html) · [安全说明](SECURITY.md) · [v1.4.0 发布说明](docs/release-1.4.0.md)

**离开电脑后，通过邮件继续当前 Codex 项目。** 也可以邀请朋友在约定时间内通过邮件补材料、提修改、收文件。对方只需要一个邮箱。

例如，建筑模型的切割图即将发出时，朋友回信说「木板改用 2 mm」。MailPilot 接受更正后会取消未发出的旧稿。Codex 按新尺寸更新图纸，核对文件后在原邮件串发回新版。

## 安装 v1.4.0

准备 **Python 3.10 或更高版本**。开启值守还需要 Codex 桌面端、已连接的 Gmail 和当前对话中的定时任务功能。值守期间请保持电脑唤醒、联网并运行 Codex。

**[下载 MailPilot-1.4.0.zip](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip)** · [SHA-256 校验文件](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip.sha256) · [发布页](https://github.com/CyrusAuyeung/MailPilot/releases/tag/v1.4.0)

[校验并解压](docs/installation.md#校验发布包)后，在解压出的 `MailPilot-1.4.0/` 目录或源码根目录中找到 `install.py`，在这里打开终端。

```sh
python -B install.py install
python -B install.py doctor
```

两条命令都可离线运行。诊断通过后会显示 `MailPilot 1.4.0`。如果旧版由该脚本安装，先[停止值守并升级](docs/installation.md#更新回滚与卸载)，执行 `python -B install.py update` 后再运行 `doctor`。

## 在项目对话中启动

在目标项目的已有 Codex 对话中输入 `$mailpilot`。如果技能列表未刷新，重启 Codex 后再试。**快速配置**会核对邮箱、语言、工作范围和额度预留。**完整配置**还可调整审批规则、工作时段、提醒和文件交付方式。启动前确认本轮收件人、允许发送的内容和文件，以及截止时间。

**个人模式**

推荐用[两个独立邮箱](docs/usage.md#个人邮箱怎么选)。Codex 只连接一个 Gmail，你用另一个已验证的邮箱回复。同一 Google 账号下的两个别名共用一个邮箱。单账号请用 Gmail 主地址发给主地址，收件人只填自己。

> $mailpilot 我接下来离开电脑 3 小时。邮件发到我已经验证的邮箱，遇到问题直接问我。每 30 分钟汇报进度，完成后把本轮 PDF 发给我。

**朋友模式**

> $mailpilot 邀请 lin@example.org 以 L2 协作 4 小时，只能修改本项目的建筑模型和图纸。允许通过邮件发送本轮 PDF 和模型压缩包。用均衡频率检查，账户额度预留 20%。新增任务和切换模型先问我。结束后在这里给我一份总结。

请替换示例地址。收到邀请后，**在原邮件串内回复，把新内容写在引用上方**。用 `/status` 查进度、`/files` 查看已交付版本、`/resend v1` 索取第一版。也可以跟着[首次试用示例](docs/usage.md#首次试用)走一遍。

主人在私密项目对话中输入 `$mailpilot /dashboard` 可查看参与者、剩余时间、待审批事项和额度余量。自然到期后，默认停止接收新要求，完成并交付已接下的工作。要取消工作并撤销授权，在原对话说「立即停止当前项目的 MailPilot 值守」。

| 身份 | 授权范围 |
|---|---|
| L1 参与者 | 提供资料、回答问题、查看获准的进展 |
| L2 协作者 | 修改当前成果、要求导出、管理本人提出的工作 |
| L3 项目负责人 | 在项目范围内新增任务、安排工作和调整方向 |
| 主人 | 配置权限、时间、模型、额度和交付规则，随时接管 |

## 运行条件与数据

- Codex 负责理解邮件、安排定时检查和调用 Gmail。Python 标准库脚本在本机校验权限、保存附件副本、记录版本与发件回执。收信速度取决于检查间隔和当前工作能否中断。Google Drive 仅用于主人明确授权的大文件交付。
- 模型及推理强度只按明确要求更改。可用选项随宿主变化，回读确认后再报告。账户剩余额度由所有项目共享。
- 联系人、邮件和任务记录以明文保存在 `$CODEX_HOME/mailpilot/` 或 `~/.codex/mailpilot/`。每个项目的 `.codex-mail/` 保存附件缓存与交付快照。将这些目录排除在版本控制和对外分享之外。邀请可信协作者前，请先阅读[安全说明](SECURITY.md)。
- 分享时可直接转发[公开发布页](https://github.com/CyrusAuyeung/MailPilot/releases/latest)。安装包已排除私人配置、邮件记录和实测数据。

## 了解更多

[中英文使用手册](docs/usage.md) · [工作流与数据结构](docs/architecture.md) · [对话样本](examples/conversations.json) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

下载仓库后可在浏览器中打开 `examples/preview.html`，查看手机宽度的个人、朋友与群组邮件。示例均为虚构数据。

[MIT](LICENSE) · Copyright © 2026 Cyrus Auyeung
