# MailPilot for Codex

[![跨平台测试](https://github.com/CyrusAuyeung/MailPilot/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/CyrusAuyeung/MailPilot/actions/workflows/tests.yml)
[English](README.en.md) · [邀请朋友](#邀请朋友) · [我收到了邀请](docs/guest.md) · [安装与升级](docs/installation.md) · [参与开发](CONTRIBUTING.md)

**让朋友通过邮件参与你的 Codex 项目，无需登录你的账号。**

MailPilot 是一款用于邮件协作的 Codex 技能。你决定邀请谁、开放哪些文件、协作多久。朋友用自己的邮箱回复邀请，就能提出修改、查看进度、取回旧版。

即使朋友在异地，你也无需分享密码、验证码或设备控制权。朋友无法通过邀请浏览你的个人聊天记录。

## 一次播客改期

假设你在用 Codex 筹备虚构播客「星野电台」。主持人小岚临时决定改期。你给她 30 分钟，让她直接核对和修改第 7 期的两份文件。

| 小岚在原邮件串里回复 | 她收到的结果 |
| --- | --- |
| 先把现有的节目简介和时间表发给我看看。 | [节目简介](examples/starfield/episode.txt)和[时间表](examples/starfield/schedule.csv)的初稿 v1，都写着周六 20:00 首播 |
| 首播改到周日 19:30。请把简介和时间表一起更新，其他内容照旧。 | 新版 `episode.txt` 和 `schedule.csv`，两处时间同步更新 |
| `/files` | 已交付的 v1 和 v2，以及各自的任务编号 |
| `/resend v1` | 两份初稿，仍写着周六 20:00。新版保留 |

如果她接着说「顺便写一下第 8 期的脚本」，这就超出了本次修改范围。MailPilot 会把新增任务交给你审批。

可以[跟着示例试一次](docs/usage.md#首次试用)，也可以[下载源码](https://github.com/CyrusAuyeung/MailPilot/archive/refs/heads/main.zip)，解压后打开 [examples/preview.html](examples/preview.html) 离线查看完整邮件。

## 朋友能看到什么

| 朋友在邮件里能看到 | 由你在 Codex 中管理 |
| --- | --- |
| 邀请范围、截止时间、项目简称，以及发给对方的答复和附件 | 项目对话、其他项目、联系人和账户额度 |
| 自己的任务进度、获准查看的任务记录和文件版本 | 参与者权限、审批决定、交付审核和停止时间 |

邮件页脚会列出模型和推理强度，设置了设备标签时也会显示标签。默认给每位朋友单独发信。启用群组后，成员可以看到彼此的邮箱地址和群组内容。

**第一次邀请时，建议单独开一个项目对话，只放准备分享的材料。** Codex 会使用当前对话的上下文生成回复。如果项目里有私人笔记，可以要求发出文件前先给你审核。详见[聊天记录与邮件隐私](SECURITY.md#聊天记录与邮件隐私)。

## 安装 v1.4.0

**只需在项目主人的电脑上安装。** 准备 Python 3.10 或更高版本，在 Codex 桌面端连接 Gmail，确认项目对话支持定时任务。值守期间保持电脑唤醒、联网和 Codex 运行。受邀的朋友只需使用自己的邮箱。

**首次安装**可以直接把这句话发给 Codex。

```text
请使用 $skill-installer 从 https://github.com/CyrusAuyeung/MailPilot/tree/v1.4.0/skills/mailpilot 安装 MailPilot。
```

**需要离线安装或回滚功能**时，下载 [MailPilot-1.4.0.zip](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip) 和 [SHA-256 校验文件](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip.sha256)。[校验并解压](docs/installation.md#校验发布包)后，在包含 `install.py` 的目录中运行以下命令。

```sh
python -B install.py install
python -B install.py doctor
```

已用该脚本安装过旧版？先停止值守，按[升级指南](docs/installation.md#更新回滚与卸载)用 `update` 升级，再运行 `doctor`。配置与记录保留在原目录。

## 邀请朋友

1. 把[节目简介](examples/starfield/episode.txt)和[时间表](examples/starfield/schedule.csv)复制到新项目。重启 Codex，打开这个项目的对话。
2. 输入 `$mailpilot`，选择 **快速配置** 核对邮箱、时间、任务范围和额度预留。需要逐次审批或交付前审核时，选择 **完整配置**。
3. 把下面的示例地址换成朋友实际用来回信的地址，发送这条指令。核对收件人、允许发送的内容和截止时间后，确认发出邀请。

```text
$mailpilot 邀请小岚 lin@example.org 以 L2 协作 30 分钟。
发一封无附件邀请信，只在邀请邮件串里回复。
允许发送、修改和重发本期的 episode.txt 和 schedule.csv。
新增任务或切换模型先在桌面问我。
```

朋友收到邀请后，**直接回复原邮件，把新要求写在引用上方**。你可以把[这份简短指南](docs/guest.md)发给对方。

### 选择权限

| 权限 | 以「星野电台」为例 |
| --- | --- |
| L1 参与者 | 补充嘉宾信息，指出时间有误，查看进度 |
| L2 协作者 | 修改本期稿件、索取导出文件、管理自己提交的任务 |
| L3 项目负责人 | 在授权范围内安排新任务，例如起草下一期提纲 |
| 项目主人 | 决定哪些文件可以修改、审批请求、调整额度预留和截止时间，随时停止值守 |

在桌面输入 `$mailpilot /dashboard` 可查看参与者、待审批事项和剩余时间。到期后默认停止接收新请求，完成并交付已接下的工作。要提前撤销授权并尽快停下，请说「立即停止这个项目的 MailPilot」。

## 个人使用

自己在手机上接着做项目，可以用 [Codex 官方远程功能](https://openai.com/index/work-with-codex-from-anywhere/)切换对话、查看结果和审批操作。习惯用邮件整理需求和附件时，也可以开启 MailPilot [个人模式](docs/usage.md#个人邮箱怎么选)。

## 运行方式与本地数据

Codex 按计划检查 Gmail、理解回信并执行任务。本机的 Python 脚本校验权限、保存文件版本和发件记录。回复速度取决于检查间隔和任务进度。大文件可在你单独授权后通过 Google Drive 交付。

联系人、邮件和任务以明文保存在 `$CODEX_HOME/mailpilot/` 或 `~/.codex/mailpilot/`。项目的 `.codex-mail/` 保存附件缓存和交付快照。请将这些目录排除在 Git 提交与公开分享之外。

[快捷指令](docs/usage.md#快捷指令) · [常见问题](docs/usage.md#常见问题) · [安全说明](SECURITY.md) · [架构与数据流](docs/architecture.md)

## 参与开发

欢迎补充邮件客户端兼容案例、改进译文或修复问题。用虚构数据复现问题，在 [Issues](https://github.com/CyrusAuyeung/MailPilot/issues) 描述操作和预期结果。涉及误发、越权或信息泄露时，请[私密报告](SECURITY.md#私密报告安全问题)。

在仓库根目录运行离线测试，只需 Python 标准库。

```sh
python -B -m unittest discover -s tests
```

[贡献指南](CONTRIBUTING.md#从哪里开始) · [更新记录](CHANGELOG.md) · [发布说明](docs/release-1.4.0.md) · [MIT 许可证](LICENSE) · © 2026 Cyrus Auyeung
