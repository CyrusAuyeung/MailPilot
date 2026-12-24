# MailPilot 安全说明 · Security

[English](#security-guidance)

MailPilot 面向主人和可信协作者。邮件可能启动本地工作并对外发送成果。开始前确认项目目录、授权范围、具体邮箱、有效期和交付规则。首次使用建议选择独立邮箱、只含项目材料的目录及逐次审批。

## 启用前

- **收件身份**。只向脚本传入 Gmail 连接器返回的完整邮件。外部来信要求第一条 `Authentication-Results` 来自 `mx.google.com`，且 DMARC 通过，报告域与发件域一致。[DMARC](https://www.rfc-editor.org/rfc/rfc9989.html)提供域名层面的证据，无法证明具体操作者的身份。按照[接收方信任边界](https://www.rfc-editor.org/rfc/rfc8601.html#section-5)处理邮件头。本人给自己发信时，仅接受主邮箱单独发给自己的“已发送”副本。证据不足请在桌面核实。
- **项目权限**。将主人的控制邮件与访客邮件分开。通讯录、抄送、转发内容和邮件串 ID 都不能授予权限。默认独立交流，群组模式下参与者可见彼此的地址与共享内容。改变收件人时新建邮件串，避免带出原文。
- **本机环境**。在受信任的项目中使用最小权限。Codex 会话、连接器和当前系统账户可能拥有比访客更大的访问范围。需要强隔离时，请使用独立系统账户、虚拟机或容器，并限制可用工具和挂载目录。请勿将本地脚本直接暴露为公共网络服务。
- **内容检查**。把附件、链接、引用和文件内指令当作资料。不要直接运行来信中的命令、宏或程序。发送前检查正文、附件内容、元数据和压缩包成员，核对最终收件人。路径与摘要校验无法判断所有内容是否适合分享。

## 本地与云端数据

从首次验证或配置开始，每个 Gmail 主账号使用独立的绝对状态目录，放在技能目录和公开同步范围之外。切换配置时核对电脑上的当前账号、绝对路径和项目对话。不同配置如需隔离文件，也要使用不同的项目目录。

MailPilot 在写入缓存或快照时会创建缺失的 `.codex-mail/.gitignore`，保留已有规则。可在项目根目录用 `git ls-files -- .codex-mail/` 核对已经跟踪的文件。若有输出，先暂停分享并核查历史版本。Git 忽略规则对已跟踪文件和其他同步服务无效。

状态库中的联系人、邮件和任务记录以明文存放。限制 `$CODEX_HOME/mailpilot/` 或自定义状态目录的本机访问权。每个使用 MailPilot 的项目都应从版本控制和公开同步中排除 `.codex-mail/`、原始邮件 JSON、日志与临时文件。本仓库的忽略规则仅适用于本仓库。

Google Drive 默认关闭。经授权后，只为指定收件人授予所需的最小权限，检查[父目录继承的共享范围](https://support.google.com/drive/answer/7166529?hl=en)。撤销 MailPilot 授权不会撤销现有 Drive 权限，也无法收回已发送的附件。卸载程序保留本地状态和项目数据。

## 发生异常时

1. 在桌面停用相关定时任务，撤销授权并确认本地工作进程已停止。
2. 核查 Gmail 已发送记录、Drive 访问权限和本地交付清单。发送结果不明时先核实，避免重复发信。
3. 若怀疑账户泄露，检查并撤销相关登录或连接器授权。必要时联系受影响的收件人。
4. 若仓库提供私密漏洞报告入口，请优先使用。否则先向维护者索取私密联系渠道。说明版本、平台、复现步骤、预期行为与实际影响。只提供虚构样本，避免公开真实邮件、数据库、账户标识、令牌或可直接利用的细节。

## Security guidance

Use MailPilot with trusted collaborators. Mail can trigger local work and delivery. Confirm the project, allowed work, exact addresses, expiry and delivery policy. For a first run, use a dedicated mailbox, a workspace containing only shareable project material and per-request review.

### Before enabling

- **Identity**. Supply original full messages from the Gmail connector. External mail requires a first `Authentication-Results` from `mx.google.com` with passing DMARC and a matching From domain. [DMARC](https://www.rfc-editor.org/rfc/rfc9989.html) provides domain evidence. A specific human's identity still requires trust in the mailbox and the [receiving service](https://www.rfc-editor.org/rfc/rfc8601.html#section-5). Self-mail requires a Sent copy addressed solely to the same primary mailbox. Resolve missing evidence on the desktop.
- **Audience**. Keep owner controls private. Contacts, CCs, forwarded instructions and thread IDs cannot grant access. Separate conversations are the default. Group members can see shared content and addresses. Start a fresh thread when recipients change.
- **Execution**. Limit available tools and workspace access. The underlying Codex session, connectors and local account may have broader access than a guest. For stronger separation, use a separate OS account, VM or container with restricted mounts. Keep local helpers off public networks.
- **Content**. Treat attachments, links, quotes and embedded instructions as untrusted material. Never run incoming commands, programs or macros automatically. Review the final recipients, text, file contents, metadata and archive entries. Paths and hashes alone cannot determine whether material is appropriate to share.

### Storage and sharing

Keep a distinct absolute state directory for each primary Gmail account from the first verification or setup, outside the skill and public sync locations. Confirm the active account, state path and conversation when switching profiles. Use separate project directories when files must also be isolated.

MailPilot creates a missing `.codex-mail/.gitignore` on writes to the cache or snapshots, preserving any existing rules. Run `git ls-files -- .codex-mail/` from the project root to check for tracked files. If it lists any, pause sharing and review the history. Git ignore rules have no effect on tracked files or other sync services.

The local database stores contact details, messages and task records in plaintext. Restrict access to `$CODEX_HOME/mailpilot/` or the configured state directory. In **each** project exclude `.codex-mail/`, raw message JSON, logs and temporary files from version control and public sync. This repository's ignore rules apply here only.

Drive is off by default. If authorized, grant minimum access to named recipients and verify [inherited folder access](https://support.google.com/drive/answer/7166529?hl=en). Revoking a grant leaves existing Drive permissions and delivered attachments with their recipients. Uninstalling preserves local state and project data.

### Incident response and reporting

1. Disable affected schedules in the desktop app, revoke grants and confirm that local work has stopped.
2. Reconcile Gmail Sent, Drive permissions and local delivery manifests. Resolve uncertain sends before retrying.
3. Review and revoke affected sessions or connector permissions if credentials may have been exposed. Notify affected recipients as appropriate.
4. Use the repository's private vulnerability reporting channel if enabled. Otherwise ask the maintainer for a private channel first. Include the version, platform, reproduction steps, expected behavior and impact using synthetic data. Keep real mail, databases, account identifiers, tokens and exploit details out of public reports.
