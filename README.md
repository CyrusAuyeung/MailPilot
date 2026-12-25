# MailPilot for Codex

[![跨平台测试](https://github.com/CyrusAuyeung/MailPilot/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/CyrusAuyeung/MailPilot/actions/workflows/tests.yml)
[English](README.en.md) · [安装与升级](docs/installation.md) · [使用指南](docs/usage.md) · [参与开发](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

**MailPilot 是一款让你通过邮件继续项目的 Codex 技能。** 离开电脑后，你可以在手机上补充要求、查看进度、接收文件。也可以邀请信任的朋友一起修改稿件。对方只需要邮箱，你在 Codex 桌面端决定谁能改什么、何时结束。

## 一次播客改期

虚构播客「星野电台」准备发布第 7 期《风从耳边过》。主持人小岚收到了[节目简介](examples/starfield/episode.txt)和[时间表](examples/starfield/schedule.csv)，两份初稿都写着周六 20:00 首播。

| 小岚在原邮件串里回复 | 她收到的结果 |
| --- | --- |
| 首播改到周日 19:30。请把简介和时间表一起更新，其他内容照旧。 | 新版 `episode.txt` 和 `schedule.csv`，两处时间同步更新 |
| `/files` | 已交付的 v1 和 v2，以及各自的任务编号 |
| `/resend v1` | 两份初稿，仍写着周六 20:00。新版保留 |

想先看看邮件长什么样？下载[仓库源码](https://github.com/CyrusAuyeung/MailPilot/archive/refs/heads/main.zip)，解压后用浏览器打开 [examples/preview.html](examples/preview.html)。里面有个人整理观鸟笔记、朋友修改播客稿、群组安排桌游夜三组虚构往来，可离线查看。

## 安装 v1.4.0

需要 **Python 3.10 或更高版本**。要让 Codex 定时收信，请在桌面端连接 Gmail，确认项目对话支持定时任务，并在值守期间保持电脑唤醒、联网和 Codex 运行。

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

## 第一次使用

重启 Codex，打开要继续的项目对话，输入 `$mailpilot`。选择 **快速配置** 核对邮箱、时间、任务范围和额度预留。需要逐次审批、指定模型或设置工作时段时，选择 **完整配置**。

### 自己用

推荐用[两个独立邮箱](docs/usage.md#个人邮箱怎么选)。Codex 连接 Gmail，你用另一个已验证的邮箱回信。同一 Google 账号的两个别名共用一个邮箱。

> $mailpilot 开启 30 分钟个人模式。给我的已验证邮箱发一封无附件欢迎信，只在原串回复。允许交付本期节目简介 TXT 和时间表 CSV。结束后在这里汇总。

收到欢迎信后，**直接回复，把新要求写在引用上方**。跟着[首次试用](docs/usage.md#首次试用)可以从空白项目开始，生成初稿、修改时间，再取回旧版。

### 邀请朋友

将[节目简介](examples/starfield/episode.txt)和[时间表](examples/starfield/schedule.csv)复制到新项目，把示例地址换成朋友实际用来回复的邮箱。在该项目对话中输入以下邀请。

> $mailpilot 邀请小岚 lin@example.org 以 L2 协作 30 分钟。发一封无附件邀请信。只允许修改、交付和重发本期的 episode.txt 和 schedule.csv，所有回复都留在邀请串里。新增任务或切换模型先在桌面问我。

| 权限 | 以「星野电台」为例 |
| --- | --- |
| L1 参与者 | 补充嘉宾信息，指出时间有误，查看进度 |
| L2 协作者 | 修改本期稿件、索取导出文件、管理自己提交的任务 |
| L3 项目负责人 | 在授权范围内安排新任务，例如起草下一期提纲 |
| 项目主人 | 决定哪些文件可以修改、审批请求、调整额度预留和截止时间，随时停止值守 |

在桌面输入 `$mailpilot /dashboard` 可查看参与者、待审批事项和剩余时间。到期后默认停止接收新请求，完成并交付已接下的工作。要提前撤销授权并尽快停下，请说「立即停止这个项目的 MailPilot」。

## 运行方式与隐私

Codex 按计划检查 Gmail、理解回信并执行任务。本机的 Python 脚本校验权限、保存文件版本和发件记录。回复速度取决于检查间隔和任务进度。大文件可在你单独授权后通过 Google Drive 交付。

联系人、邮件和任务以明文保存在 `$CODEX_HOME/mailpilot/` 或 `~/.codex/mailpilot/`。项目的 `.codex-mail/` 保存附件缓存和交付快照。请将这些目录排除在 Git 提交与公开分享之外。

[快捷指令](docs/usage.md#快捷指令) · [常见问题](docs/usage.md#常见问题) · [安全说明](SECURITY.md) · [架构与数据流](docs/architecture.md)

## 参与开发

欢迎补充邮件客户端兼容案例、改进译文或修复问题。用虚构数据复现问题，在 [Issues](https://github.com/CyrusAuyeung/MailPilot/issues) 描述操作和预期结果。涉及误发、越权或信息泄露时，请[私密报告](SECURITY.md#私密报告安全问题)。

在仓库根目录运行离线测试，只需 Python 标准库。

```sh
python -B -m unittest discover -s tests
```

[贡献指南](CONTRIBUTING.md#从哪里开始) · [发布说明](docs/release-1.4.0.md) · [MIT 许可证](LICENSE) · © 2026 Cyrus Auyeung
