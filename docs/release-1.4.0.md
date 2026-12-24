# MailPilot for Codex v1.4.0

[English](#english) · [安装与更新](installation.md) · [使用指南](usage.md) · [安全说明](../SECURITY.md)

在电脑上为已有 Codex 项目开启限时邮件协作。你可以在手机上续接工作，也可以让可信朋友按授权范围提交资料、修改成果或发起任务。参与者只需回复邀请邮件。

## 本版变化

- **离线自检。** `doctor` 校验安装清单和版本，运行已安装的命令行接口，在临时 SQLite 数据库中检查空面板。安装、更新和诊断均不连接邮箱。
- **账号隔离。** 从首次验证或配置开始，不同 Gmail 主账号需使用独立的绝对状态路径。联系人、设备名、群组和收信规则留在原目录。
- **私人文件保护。** 保存附件或交付快照时，在 `.codex-mail/` 中补建缺失的 `.gitignore`，保留用户已有规则。直接选择改名后的 SQLite 数据库作为附件也会被拒绝。
- **到期处理。** 未分类和待审批的来信到期后失效，续期不会重新激活它们。默认继续处理已接收的工作，包括交付前的审核。主人要求立即停止时尽快停下。
- **发布包校验。** 构建时按清单选取公开文件，检查隐私标记、文档链接和示例邮件，解压后运行测试及安装流程，生成 ZIP 和独立的 SHA-256 校验文件。

## 安装或升级

需要 Python 3.10 或以上版本。从可信来源取得 `MailPilot-1.4.0.zip` 和 `MailPilot-1.4.0.zip.sha256`。[核对摘要并解压](installation.md#校验发布包)后，在包含 `install.py` 的目录中选择对应命令。

| 场景 | 先执行 | 再执行 |
| --- | --- | --- |
| 首次安装 | `python -B install.py install` | `python -B install.py doctor` |
| 原安装器管理的旧版 | `python -B install.py update` | `python -B install.py doctor` |

升级前先停止值守，处理待核对发件、模型恢复和定时任务。若原来用相对路径，改用指向原状态目录的绝对路径。升级保留私人数据。通过 `rollback` 可回到上一个程序版本，操作前请阅读[维护说明](installation.md#更新回滚与卸载)。

重启 Codex，在已有项目对话中输入 `$mailpilot`，选择快速或完整配置。首次实测可按[纸飞机示例](usage.md#首次试用)走一遍。真实值守需要已连接的 Gmail、当前对话的定时任务以及保持唤醒和联网的电脑。模型选择取决于当前宿主能力。使用 Google Drive 交付需单独授权。

## English

Continue a Codex project from your phone, or invite a trusted collaborator for a limited time. Participants can reply by email to supply material, revise a deliverable or request work within the scope you choose.

### Changes in 1.4.0

- **Offline installation checks.** `doctor` verifies the manifest and version, runs the installed CLI and checks the dashboard against an empty, temporary SQLite database.
- **Separate profiles.** Each primary Gmail account needs its own absolute state path from the first verification or setup. Contacts, device names, group preferences and routing rules stay in the original profile.
- **Private files.** Attachment and snapshot writes create `.codex-mail/.gitignore` when missing and preserve existing rules. The file check rejects a directly attached SQLite database even if renamed.
- **Expired requests.** Unclassified mail and pending incoming requests lapse at cutoff and stay closed on renewal. Already accepted work and delivery approvals can finish by default. An immediate owner stop cancels work at the earliest safe point.
- **Verifiable distribution.** The build selects reviewed files, checks privacy markers, local links and email previews, then runs the test suite and installer from the extracted ZIP. A separate SHA-256 checksum accompanies the archive.

### Install or upgrade

Use Python 3.10+. Obtain `MailPilot-1.4.0.zip` and `MailPilot-1.4.0.zip.sha256` from a trusted source. [Verify and extract the ZIP](installation.md#verify-the-zip). In the directory containing `install.py`, run `python -B install.py install` for a first installation or `python -B install.py update` for a managed upgrade. Follow with `python -B install.py doctor`.

Before upgrading, stop monitoring, reconcile sends and check model restoration and schedule removal. Replace relative state paths with absolute paths pointing to the original data. Updates preserve private state. Review [maintenance](installation.md#maintenance) before restoring a previous program version.

Restart Codex and invoke `$mailpilot` in your existing project conversation. Choose Quick or Full setup and follow the [first session](usage.md#first-session). Monitoring requires connected Gmail, in-chat scheduling and an awake, connected host. Model changes require host support. Drive delivery needs separate permission.

[MIT](../LICENSE) · Copyright © 2026 Cyrus Auyeung
