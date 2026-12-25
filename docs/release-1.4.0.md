# MailPilot v1.4.0 发布说明

[下载 v1.4.0](https://github.com/CyrusAuyeung/MailPilot/releases/tag/v1.4.0) · [安装与升级](installation.md) · [使用指南](usage.md) · [English](#english)

v1.4.0 增加离线安装诊断，分开保存不同 Gmail 账号的记录，并明确了授权到期时哪些任务可以继续。

## 升级后有什么变化

| 场景 | v1.4.0 的处理方式 |
| --- | --- |
| 检查安装 | `doctor` 核对文件清单和版本，在临时目录运行已安装的命令行程序，用空数据库检查任务面板。整个过程可离线完成。 |
| 更换 Gmail 主账号 | 从首次验证起，每个主账号使用独立的绝对路径。原账号的联系人、设备名、群组和收信规则保留在原目录。 |
| 保存和交付附件 | 写入附件或交付快照时，补建缺失的 `.codex-mail/.gitignore`，保留已有规则。直接选作附件的 SQLite 数据库即使改名也会被拦截。 |
| 授权到期 | 未分类和仍待批准的来信请求失效，续期后需重新提交。已接收的任务默认继续完成，包括交付前的审核。主人要求立即停止时，尽快停止工作。 |
| 核验下载 | 发布包附有独立的 SHA-256 校验文件。维护者可以从同一版本标签[重建并逐字节比对](../CONTRIBUTING.md#本机构建与复核--release-checks)。 |

## 安装与升级

准备 Python 3.10 或更高版本。[校验并解压发布包](installation.md#校验发布包)，在包含 `install.py` 的目录中运行对应命令。

| 场景 | 安装或更新 | 核对结果 |
| --- | --- | --- |
| 首次使用本地安装器 | `python -B install.py install` | `python -B install.py doctor` |
| 已用该安装器安装旧版 | `python -B install.py update` | `python -B install.py doctor` |

升级前先停止值守，核对待确认的发件、模型恢复和定时任务，备份私人状态与项目文件。若原来使用相对路径，改用指向同一状态目录的绝对路径。安装器保留上一个程序版本，可按[维护指南](installation.md#更新回滚与卸载)回滚。

重启 Codex 后，在已有项目对话中输入 `$mailpilot`。按[星野电台示例](usage.md#首次试用)试一次节目改期和版本重发。值守需要已连接的 Gmail、当前对话的定时任务，以及保持唤醒、联网并运行 Codex 的电脑。

## English

Version 1.4.0 adds offline installation checks, keeps Gmail accounts in separate profiles and clarifies which work continues after access expires.

| Situation | Behavior in 1.4.0 |
| --- | --- |
| Checking an installation | `doctor` verifies the manifest and version, runs the installed CLI and checks the dashboard against a temporary empty database. |
| Switching primary Gmail accounts | Use a separate absolute state path for each account from the first verification. Contacts, device names, group preferences and routing rules stay in the original profile. |
| Handling files | Attachment and snapshot writes create a missing `.codex-mail/.gitignore` and preserve existing rules. Direct attachment checks reject renamed SQLite databases. |
| Access expiring | Unclassified mail and incoming requests awaiting approval expire. Submit these again after renewal. Accepted tasks and delivery reviews can finish by default. An immediate owner stop ends work at the earliest safe point. |
| Checking the release | A SHA-256 checksum accompanies the ZIP. Maintainers can [rebuild and compare the archive](../CONTRIBUTING.md#build-and-verify) from the release tag. |

### Install or upgrade

Use Python 3.10 or later. [Verify and extract the ZIP](installation.md#verify-the-zip). In the directory containing `install.py`, run `python -B install.py install` for a new installation or `python -B install.py update` for a managed upgrade. Then run `python -B install.py doctor`.

Before upgrading, stop monitoring, reconcile outstanding sends, check model restoration and schedule removal, and back up private state and project files. Replace relative state paths with absolute paths pointing to the same data. The installer retains the previous program version for [rollback](installation.md#maintenance).

Restart Codex and invoke `$mailpilot` in the existing project conversation. Try the [Starfield Radio walkthrough](usage.md#first-session). Scheduled monitoring needs connected Gmail, scheduling in the current conversation and an awake, connected computer running Codex.

[MIT](../LICENSE) · © 2026 Cyrus Auyeung
