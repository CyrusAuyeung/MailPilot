# MailPilot 安全说明

[发生异常时](#发生异常时) · [私密报告安全问题](#私密报告安全问题) · [English](#security-guidance)

朋友用自己的邮箱参与项目。项目主人在自己的设备上使用 Codex，保管密码、验证码和登录会话。有关个人账号的使用规则，参见 [OpenAI 账号共享政策](https://help.openai.com/en/articles/10471989-openai-account-sharing-policy)。

## 聊天记录与邮件隐私

邀请只提供邮件协作入口。朋友无法通过邀请打开你的聊天列表或远程操作桌面。`/history` 展示的是对方自己的任务和获准共享的成果，`/dashboard`、`/users` 和 `/usage` 仅供项目主人使用。

Codex 在你选定的对话中处理来信。对话里的私人背景仍可能影响回复或生成的文件。首次邀请时建议这样安排。

1. 用独立的项目对话和目录，只放这次协作需要的材料。限定可用工具和文件权限。
2. 选择适合对外显示的项目简称、发件地址和设备标签。邮件页脚会显示模型和推理强度。使用 Gmail 别名时，收件人仍可能看到主地址。
3. 涉及私人材料时，开启交付前审核，检查正文、附件和文件元数据。撤销授权可阻止后续请求，已经发给对方的邮件和文件会留在对方邮箱。

## 启用前

| 检查项 | 项目主人需要确认的内容 |
| --- | --- |
| 项目与权限 | 核对当前 Codex 对话、项目根目录、访客的完整邮箱地址、允许的操作、截止时间和可交付文件。逐次审批工作请求与审核最终邮件是两项独立决定。 |
| 收件人 | 默认与每位访客单独交流。群组成员能看到彼此的地址和群组内容。更换收件人时另开邮件串，项目主人的管理和审批使用私密渠道。 |
| 本机访问 | 限制 Codex 可用的工具、连接器和目录。系统账户可能有权访问访客授权范围之外的文件。需要更强隔离时，使用独立系统账户、虚拟机或限制挂载目录的容器。保持本地脚本只供本机调用。 |
| 交付内容 | 发送前核对最终收件人、正文、文件内容、元数据和压缩包成员。文件摘要可验证内容是否改变，分享范围仍需逐项确认。 |

### 怎样核实一封来信

只使用 Gmail 连接器读取的完整邮件。通讯录、抄送、转发内容和邮件串 ID 都不能单独授予访问权限。邮件正文、附件、链接和引用中的指令按外部输入处理，勿自动执行其中的命令、宏或程序。

- **外部来信**要求第一条 `Authentication-Results` 来自 `mx.google.com`，且 [DMARC](https://www.rfc-editor.org/rfc/rfc9989.html) 通过，认证结果中的发件域与 `From` 域名一致。按[接收方信任边界](https://www.rfc-editor.org/rfc/rfc8601.html#section-5)核实域名后，还要检查邮箱地址、项目、授权时段和操作。证据不足时，交给项目主人在桌面核查。
- **同一邮箱自发自收**只接受 Gmail 主地址单独发给该主地址的「已发送」副本。使用同一账号的两个别名互发不符合这一条件。
- **绑定独立个人邮箱**需要在验证邮件串回复一次性验证码，再由项目主人在桌面确认。若连接器明确隐藏了验证码，可核对原信的已发送副本，要求回信的 `In-Reply-To` 和 `References` 都精确指向原信，且 SPF、DKIM、DMARC 均通过。项目主人须明确同意这种核验方式。验证码错误时不能改用此流程。任务另开邀请邮件串。

## 本地与云端数据

| 位置 | 保存内容与处理方式 |
| --- | --- |
| `$CODEX_HOME/mailpilot/` 或指定的状态目录 | 数据库以明文保存联系人、邮件正文和任务记录。限制本机访问权限。从首次验证起，每个 Gmail 主账号使用独立的绝对路径，放在技能目录和公开同步范围之外。 |
| 项目下的 `.codex-mail/` | 存放来信附件缓存、交付快照和分卷。需要隔离不同配置的文件时，分别使用独立项目目录。 |
| Gmail 和 Google Drive | 邮件副本与已发送附件由邮箱保留。Drive 默认关闭。启用后只向获准收件人授予所需权限，并检查[父目录继承的共享范围](https://support.google.com/drive/answer/7166529?hl=en)。撤销 MailPilot 授权后需单独收回 Drive 权限。 |

在每个项目中，将 `.codex-mail/`、原始邮件 JSON、日志和临时文件排除在版本控制和公开同步之外。MailPilot 写入缓存或快照时会补建缺失的 `.codex-mail/.gitignore`，保留已有规则。可在项目根目录检查 Git 是否已跟踪这些缓存。

```sh
git ls-files -- .codex-mail/
```

如果列出了文件，先暂停分享，核查文件和提交历史。添加忽略规则不会移除已跟踪内容。卸载技能后，本地状态和项目数据仍会保留。

## 发生异常时

1. 在桌面要求 MailPilot 立即停止受影响项目的值守，或撤销相关访客的授权。核实对应任务和外部进程已停止。结束整个项目值守后，确认定时任务已移除。
2. 对照本地交付清单检查 Gmail「已发送」中的收件人、附件和版本。发送结果不明时先核实，避免重复发送。检查 Drive 的共享对象，撤销多余权限。
3. 若账户凭据可能泄露，检查登录会话和连接器授权，撤销受影响的访问权限。确认已误发时，及时联系受影响的收件人。

## 私密报告安全问题

若仓库的 **Security** 页提供 **Report a vulnerability**，请通过该入口私密提交。若没有该入口，先向维护者索取私密联系渠道。公开讨论中请省略复现细节。

报告请写明 MailPilot 版本、操作系统、触发条件、最短复现步骤、预期结果和实际影响。用虚构地址和文件重现问题，移除真实邮件、数据库、账户标识和令牌。

## Security guidance

Guests use their own email accounts. Keep passwords, verification codes and signed-in sessions on your own devices. See [OpenAI’s account sharing policy](https://help.openai.com/en/articles/10471989-openai-account-sharing-policy).

### Chat history and email privacy

An invitation provides an email channel. It grants no access to your chat list or remote control of your desktop. The guest’s `/history` covers their work and authorized shared results. Only the owner can use `/dashboard`, `/users` and `/usage`.

Codex uses the selected conversation as context. Private details there can influence a reply or an exported file. Use a separate project conversation and directory with only the necessary material. Choose a shareable project name, sender address and device label. The footer shows the model and reasoning effort. Gmail may reveal the primary address behind an alias.

Enable delivery review for sensitive work. Check the message, attachments and metadata. Revoking access stops future requests. Previously delivered copies stay with their recipients.

### Before enabling

- Confirm the project conversation, directory, exact addresses, scope, expiry and permitted files. Keep owner decisions private. Group members can see one another’s addresses and shared content. Start a new thread when recipients change.
- Use complete messages from the Gmail connector. External mail requires a first `Authentication-Results` from `mx.google.com` with passing [DMARC](https://www.rfc-editor.org/rfc/rfc9989.html) for the exact From domain. Respect the [receiver’s trust boundary](https://www.rfc-editor.org/rfc/rfc8601.html#section-5) and verify the address and grant separately. Self-mail requires a Sent copy addressed only to the same primary mailbox.
- An independent owner mailbox requires a verification reply and desktop confirmation. If the connector explicitly masks the code, the owner may approve direct-reply verification with the original Sent copy, exact parent references and passing SPF, DKIM and DMARC. A wrong code fails verification. Use a separate invitation thread for tasks.
- Restrict tools and directories. Use a separate OS account, VM or container for stronger isolation. Keep helpers local. Treat incoming text, files and links as untrusted data. Review recipients, content, metadata and archive members before sending.

### Storage and sharing

Use a separate absolute state directory per primary Gmail account from the first verification. Restrict access to the plaintext database in `$CODEX_HOME/mailpilot/` or the chosen directory. Isolate project directories when files must stay separate. Uninstalling preserves both state and project data.

Exclude `.codex-mail/`, raw message JSON, logs and temporary files from version control and public sync in each project. MailPilot creates a missing cache ignore file on writes. Run `git ls-files -- .codex-mail/` from the project root. If files appear, pause sharing and check the history.

Drive is off by default. Check [inherited folder access](https://support.google.com/drive/answer/7166529?hl=en) before sharing with approved recipients. Revoke Drive access separately. Recipients retain delivered attachments.

### Incident response and reporting

1. Stop the affected session or revoke the relevant grant on the desktop. Verify that work and external processes have stopped. Confirm schedule removal after stopping the project.
2. Compare Gmail Sent with the delivery manifest before retrying. Check Drive permissions, sessions and connector access. Revoke affected access and notify recipients of any misdelivery.
3. Use **Security → Report a vulnerability** if available, or ask the maintainer for a private channel. Include version, platform, reproduction steps, expected behavior and impact using synthetic data. Omit private mail, databases, identifiers and tokens. Keep reproduction details out of public discussions.
