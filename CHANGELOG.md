# 更新记录 · Changelog

[最新发布](https://github.com/CyrusAuyeung/MailPilot/releases/latest) · [升级与回滚](docs/installation.md#更新回滚与卸载) · [English](#english)

## 1.4.0

- 安装器按清单核对技能文件。`doctor` 在临时目录运行已安装的命令行工具，检查版本、接口和空数据库中的任务面板。
- 从首次验证开始，每个 Gmail 主账号使用独立的状态目录。状态路径须为绝对路径。保存项目缓存时，MailPilot 会补建缺失的 `.codex-mail/.gitignore`。直接附加的 SQLite 数据库即使改名也会被拦截。
- 授权到期时，未分类和待审批的来信失效。到期后续期需重新发起这些请求。已接收的任务仍按原约定完成交付和审核。
- 发布包支持从对应标签复现，附带 SHA-256 校验文件。构建时检查隐私信息、文档链接和示例预览，并从解压后的目录测试安装流程。
- 补充中英文首次使用步骤和常见问题。详见 [1.4.0 发布说明](docs/release-1.4.0.md)。

## 1.3.0

- 项目主人可设置四种访客模型策略。临时切换可限定在一项任务或一次授权内，结束后核对并恢复原模型和推理强度。
- 私人面板汇总参与者、任务、待审批事项、检查次数和账户额度余量。
- 邀请邮件按角色提供中英文指引。支持手机阅读、文件版本编号、按收件人重发、到期提醒和给项目主人的私密总结。

### 随 1.3.0 提供的 1.2.0 改进

- 核对 Gmail 发件身份。新授权默认在已验证的邀请邮件串收信。支持含逗号的显示名、常见引用格式和更新后的附件标识。
- 按账户实际报告的额度窗口设置预留比例。读数暂时缺失时保留已确认的保护规则。额度恢复后可自动或手动继续。
- 降低空闲时的检查频率，合并重复的定时检查，核实定时任务移除结果。发送中断后先核对 Gmail 的已发送记录。
- 自然到期后默认完成已接收任务。项目主人主动停止时立即撤销授权。两次授权之间的来信不会在续期后补收。

## 1.1.0

- 绑定独立个人邮箱时，先在验证邮件串回信，再由项目主人在桌面确认。任务通过单独的邀请邮件串处理。
- 单账号自发自收时检查 Gmail 主地址发给自己的已发送副本。先核对结果不明的发件，再处理新来信。

## 1.0.0

- 在已有 Codex 对话中提供个人模式和限时访客协作，支持分级授权、审批、独立邮件串和群组邮件串。
- 支持 Gmail 回执校验、引用内容过滤、任务修订与检查点、额度暂停、静默时段、主人管理指令和手动选择模型。
- 提供本地化邮件模板、版本交付、压缩分卷、可选的 Google Drive 受限共享和中断恢复。
- 提供离线 Python 安装器、隔离测试、邮件示例和双语文档。

## 后续方向 · Roadmap

- 按需唤醒，减少空闲时的邮箱检查。
- 适配其他智能体。
- 为托管场景提供独立身份和项目沙箱。

## English

See the [release notes](docs/release-1.4.0.md#english) and [upgrade instructions](docs/installation.md#maintenance).

| Version | Changes |
| --- | --- |
| 1.4.0 | Offline installation checks, separate state paths per Gmail account, Git exclusions for project caches, direct SQLite attachment checks and expiry of unaccepted requests. Releases include a reproducible ZIP, SHA-256 checksum, privacy checks and tests of the extracted package. |
| 1.3.0 | Four model policies, verified restoration after a task or grant, a private owner dashboard, mobile email guides, versioned resends, expiry reminders and owner summaries. |
| 1.1.0 | Independent owner mailbox verification with desktop confirmation. Self-mail checks use the primary Gmail address and reconcile uncertain sends first. |
| 1.0.0 | Personal and guest sessions, scoped approvals, Gmail receipts, task revisions, quota controls, model selection, versioned delivery, split archives, restricted Drive sharing, offline installation, tests and bilingual guides. |

### 1.2.0 improvements included in 1.3.0

New grants default to verified invitation threads. Intake handles more display names, quoted replies and refreshed attachment IDs. Quota protection follows reported windows and preserves confirmed limits during gaps. Idle checks slow down, repeated checks count once and schedule removal is verified. Interrupted sends require reconciliation. By default, accepted work can finish after expiry. An owner stop revokes access immediately. Renewals exclude messages that arrived between grants.

The roadmap explores event-driven intake, additional agent adapters and hosted execution with separate identities and project sandboxes.
