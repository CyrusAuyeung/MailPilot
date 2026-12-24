# MailPilot 使用指南 · User guide

[English](#english) · [安装与卸载](installation.md) · [首次试用](#首次试用) · [常见问题](#常见问题) · [安全](../SECURITY.md)

## 第一次使用

在要处理的项目对话中输入 `$mailpilot`。每个项目绑定一个已有的 Codex 对话。切换项目时，请在对应对话中单独授权。

**快速配置**会核对已连接的 Gmail 发件主地址，询问控制邮箱、语言和账户额度预留。若个人资料地址和发件主地址不同，先在桌面确认两个地址的用途。

**完整配置**可进一步选择授权等级、项目范围、审批、每日时段、提醒、并发、历史保留、附件类型、模型范围和交付方式。以后可以在桌面用自然语言更改。联系人偏好跨项目复用，每次邀请都需要独立授权。

> 记住 lin@example.org 叫小林，他用英文和你沟通。给我的汇总用中文，报告本身保留双语。

### 个人邮箱怎么选

**推荐使用两个独立邮箱。** Codex 只连接工作用 Gmail。你可以用另一个 Gmail、163、QQ 或 Outlook 邮箱收欢迎信、回复和收成果。首次使用这个地址时，先授权发送一封验证信，从该邮箱回复并通过来信验证，再回到桌面对话确认。更换已有项目的主人身份时，需另选私人状态目录。

在 30 分钟内直接回复验证信，在引用上方只写验证码。如果 Gmail 隐藏验证码，MailPilot 会核对发件地址、收件人、原信引用和邮件认证结果，再请你在桌面确认是本人回复并同意采用这项验证。请在之后的欢迎信里发任务。

**同一 Google 账号的别名共用一个邮箱。** 单账号请关闭群组模式，使用 Gmail 主地址自发自收。在欢迎信原串回复时，把新内容写在引用上方，收件人只填主地址。

| 使用方式 | 你的发件人 | 你的收件人 |
|---|---|---|
| 两个独立邮箱 | 已验证的个人邮箱 | Codex 连接的 Gmail 主地址 |
| 同一账号，主地址自发自收 | Gmail 主地址 | 同一个主地址 |

## 首次试用

下面的操作会真实收发邮件。先选一个只含可分享材料的项目，完成个人邮箱验证。在桌面对话中提出本轮授权。

> $mailpilot 用已验证的个人邮箱开启 30 分钟个人模式。允许发一封无附件欢迎信，只在原串答复，回传本轮纸飞机测试的 TXT 文件。结束时在这里汇总。

1. 核对 Codex 报告的项目、邮箱、截止时间和定时检查安排。收到**欢迎信**后，在引用上方回复「请写一份三行的纸飞机试飞清单，以 TXT 附件发给我」。
2. 收到第一版后回复「第二行改成『检查机头折痕』，其他不变，发新版」。收到新版后，单独回复 `/files` 查看版本，再回复 `/resend v1` 索取原版。若有多项任务，请附上目标任务编号。
3. 在桌面对话输入 `$mailpilot /dashboard` 查看任务和待审批项。完成后说「立即停止本项目的 MailPilot，检查定时任务是否已移除」。

**邀请朋友时另开邀请串。** 将下方示例地址换成对方实际回复的邮箱。选择 L1 可收反馈和材料，L2 可修改现有任务，L3 可在项目范围内安排新任务。超出权限的要求需由主人决定。

> $mailpilot 邀请 lin@example.org 以 L2 协作 30 分钟。允许发一封无附件邀请信，朋友只能修改本项目现有的试飞清单。只在原串回复和交付修订后的 TXT。新增任务、切换模型都在桌面问我。

## 开启、调整和关闭

| 需求 | 可以这样说 |
|---|---|
| 自用 | 给当前任务开启个人邮件模式，用已验证的个人邮箱。只发给我，晚上 9 点结束。 |
| 收集材料 | 邀请小林回答材料和尺寸问题，不让他创建任务。 |
| 朋友协作 | 请小林修改本轮模型，允许发送模型和 PDF，其他类型文件先问我。 |
| 负责项目 | 今天 18 点前允许小林安排这个展览项目的工作，新版文件另存。 |
| 群组 | 让小林和 alex@example.org 共同讨论这个展览。两人可以看到彼此的邮箱和共享内容。 |
| 主人审核 | 每个新要求都先问我，或只在发送成果前让我看一遍。 |
| 状态 | 显示 MailPilot 状态，列出谁在执行、谁在等回复，还有哪些待审批的任务。 |
| 暂停 | 先暂停小林的模型任务，保留进度。 |
| 紧急停止 | 立即停止当前项目的 MailPilot，撤销授权并删除本次定时任务。 |

**多人默认独立收信。** 只有明确同意群组才使用共同收件人。审批默认在桌面对话中处理。如需邮件审批，另行授权主人的私密控制邮箱和有效期。新授权默认只接受邀请邮件串里的回复。主人可以单独允许指定发件人使用新主题。若项目不明确，先等待主人确认。

**提前约定交付范围。** 写明谁接收哪些文件，能否分卷、能否发送受限云盘链接。默认先发邮件，每封附件原始大小合计上限为 18 MiB。多个附件可拆成多封，超大单个文件可以分卷。收到分卷后放到同一目录，用支持分卷 ZIP 的工具打开首卷，或见[分卷校验与恢复](../skills/mailpilot/references/delivery.md#recover-or-resend)。只在主人明确同意且连接器可以验证访问范围时使用 Google Drive。

## 日常使用

到期仍未分类或待主人批准的来信会失效。到期后续期，请重新提出仍需处理的请求。已接任务的交付审核仍然有效。

- 回信时把新内容写在引用上方。可以直接说「刚才发错了」「保留第二版外形，按 2 mm 重新出图」。未发送的过期稿件会被取消。若已有部分发出，先核对实际送达记录。
- 手机可以直接回复选项编号或补充说明。等待重要信息时暂停进度汇报，30 分钟后最多提醒一次。同一问题在电脑和邮箱都得到回答时，采用第一个核实并记录的有效决定。审批邮件中的 `approve ID` 或 `deny ID` 必须单独一行，并包含原审批编号。
- 在桌面对话输入 `$mailpilot /dashboard`，可查看参与者、权限、剩余时间、未完成任务、待审批项、检查次数和额度。如果每周剩余 65%，保留 20%，面板会显示距离保护线还有 45 个百分点。主人面板只在私密渠道使用。
- 检查频率可选极速（1–3 分钟）、均衡（默认，1–15 分钟）、节省（5–30 分钟）或固定间隔。空闲时逐步降低频率，临近截止时间时提前检查。空检查保持安静。持续执行期间约每 30 分钟向个人汇报、每 15 分钟向朋友汇报。静默时段延后普通通知。
- 自用默认 8 小时，朋友 4 小时。默认提前 15 分钟提醒，并在自然到期后完成已接收的任务。可设置最长宽限期、任务数、每日窗口或长期授权。**以 MailPilot 在有效期内接收为准。** 若截止时间为 18:00，17:59 发出的请求在 18:01 才首次检查到，将不再受理。请留出检查时间。主人要求立即停止时撤销授权，尽快停止当前工作，不使用宽限期。
- 额度保护按账户实际报告的窗口设置。例如首次只报告每周额度时，可以只保留每周的 20%。已启用的窗口临时缺失时保留原规则，个人模式提示，访客模式暂停。达到保留线后暂停，额度恢复后按授权自动或手动继续。断线后先核对未完成任务、已发送记录和外部程序状态。

## 模型和推理强度

先发 `/models` 查看可用组合，再回复 `/model 模型名` 或 `/effort high`。也可以说「只在修改这份报告时使用高推理强度」或「本次授权结束前都用这个模型」。

| 主人设置 | 访客发来切换要求时 |
|---|---|
| 禁止切换 `disabled` | 拒绝本次切换 |
| 逐次审批 `review` | 每次请主人决定，普通访客默认使用此项 |
| 指定范围 `allowlist` | 指定模型且未超过推理强度上限时直接允许，超出时请主人决定 |
| 全部可选 `full` | 允许宿主支持的组合，其他任务权限保持原样 |

临时切换会影响目标 Codex 对话。若需保持开发对话设置，请先在独立测试对话中授权。切换前记录原设置，后续轮次核实实际模型和强度后才显示生效。任务或授权结束时核对并恢复原设置。若宿主不能切换，或主人已自行调整，MailPilot 会在桌面提示主人处理。邮件中无法核实的字段会标明。

## 快捷指令

| 指令 | 最低身份 | 用途 |
|---|---|---|
| `/help` · `/permissions` | L1 | 使用方式与授权范围 |
| `/status` · `/tasks` · `/history` · `/summary` | L1 | 获准查看的进度、任务、历史与总结 |
| `/files` · `/resend` | L1 | 查询或重新获取已分享给自己的版本 |
| `/models` · `/model` · `/effort` | L1 | 查看可选项或按主人设置申请切换 |
| `/pause` · `/resume` · `/stop` | L2 | 暂停、继续或取消自己的任务 |
| `/users` · `/invite` · `/extend` · `/revoke` | 主人 | 管理访客 |
| `/dashboard` · `/usage` · `/shutdown` | 主人 | 查看面板、查询账户额度或关闭值守 |

建议每封邮件只写一条快捷指令。主人管理指令需要通过已验证的私人渠道，敏感变更需要额外确认。邮件不能替代操作系统和 Codex 的权限审批。

## 常见问题

| 现象 | 处理方法 |
|---|---|
| 回复后没有动静 | 在桌面查看 `$mailpilot /dashboard`，确认值守、额度和截止时间。检查是否回复了最新欢迎信、发件地址是否与授权一致。私人邮件只发给指定 Gmail 地址，避免抄送、转发或另起主题。 |
| 电脑休眠、断网或发件结果不明 | 恢复后在原对话要求先核对运行中的程序和 Gmail 已发送记录，再处理未交付部分，避免重复发件。 |
| 改了朋友的权限 | 撤销旧授权，核实未完成工作后重新邀请。请朋友回复新邀请，旧邮件串保留历史记录。 |
| 想隔离另一个主人的配置 | 为新身份指定独立的绝对路径，后续所有操作沿用该状态目录。安装位置和状态位置可分别配置，详见[安装说明](installation.md)。 |

**保护本机资料。** 联系人、邮件和任务记录以明文存储在 `$CODEX_HOME/mailpilot/` 或 `~/.codex/mailpilot/`。每个项目的 `.codex-mail/` 中保留附件缓存和版本快照。默认 30 天的历史清理策略适用于符合条件的邮件内容、事件与缓存，交付快照需另行管理。

首次写入缓存或快照时，若 `.codex-mail/` 中没有 `.gitignore`，MailPilot 会在该目录内创建它，忽略目录内容。已有规则会原样保留。请检查已有规则、Git 已跟踪的文件和其他同步工具，避免上传私人目录。撤销授权后仍需单独检查已有的云盘共享。

## English

[中文](#第一次使用) · [Installation](installation.md#english) · [First session](#first-session) · [Troubleshooting](#troubleshooting) · [Security](../SECURITY.md#security-guidance)

### Start a session

Run `$mailpilot` in the existing project conversation. Quick setup verifies the Gmail primary sending address, controller addresses, language and quota reserve. Confirm any profile mismatch and always use explicit email addresses. Full setup adds role rules, daily windows, review modes, concurrent jobs, output formats, quiet hours, model permissions, retention and delivery settings. A contact entry never grants access on its own.

> Remember lin@example.org as Lin. Email Lin in English, send me summaries in Chinese and keep the report bilingual.

#### Personal email

**Two independent mailboxes work best.** Connect only the work Gmail account to Codex. Use a separate mailbox such as another Gmail, 163, Outlook or QQ account to receive results and reply to the work Gmail address. Authorize a verification message, reply from that mailbox and confirm in the desktop conversation after sender verification. A new owner identity needs separate settings and records for existing projects.

Reply with only the code above the quote within 30 minutes. If Gmail hides it, MailPilot checks the sender, recipient, references to the original letter and mail authentication. Confirm on the desktop that you sent the reply and accept this verification method. Send tasks in the subsequent welcome thread.

**Aliases on one Google account share a mailbox.** Keep group mode off. Reply in the welcome thread from the primary Gmail address to that same address only.

### First session

This walkthrough sends real email. Choose a workspace containing only shareable material and complete the mailbox check. In the desktop conversation, authorize the session.

> $mailpilot Start a 30-minute personal session with my verified mailbox. Send one welcome email without attachments. Reply only in that thread and return the paper airplane test as TXT files. Summarize here when done.

1. Confirm the reported project, mailbox, cutoff and scheduled checks. Reply above the quote in the **welcome email** with “Write a three-line paper airplane flight checklist and send it as a TXT attachment.”
2. After the first delivery, reply “Change the second line to ‘Check the nose crease’. Leave the rest as is and send a new version.” Once it arrives, send `/files`, then `/resend v1` in a separate reply. Include the task ID if several tasks match.
3. Check `$mailpilot /dashboard` privately on the desktop. When finished, say “Stop MailPilot for this project now and verify schedule removal.”

**Invite each guest in a fresh thread.** Use L1 for material and feedback, L2 for edits to the brief, or L3 for new work inside the project. Replace the example address with the one the guest will use to reply.

> $mailpilot Invite lin@example.org as an L2 collaborator for 30 minutes. Send one invitation without attachments. Limit work to edits of the existing flight checklist. Reply and return revised TXT files only in that thread. Ask me on the desktop before accepting new tasks or changing models.

#### Example requests

| Goal | Example request |
|---|---|
| Personal work | Continue this task by email for three hours. Send only the final PDF to my verified personal address. |
| Collect material | Ask Lin for the material dimensions. Accept reference files and answers. |
| Revise a model | Let Lin revise this model and receive the drawing and PDF. Ask me about any new task. |
| Lead a project | Let Lin organize the exhibition project until 6 pm. Save new revisions separately. |
| Group thread | Lin and Alex may see each other's addresses and shared project messages. Keep approvals private. |
| Owner review | Ask me before each new request, or let me review the final delivery before sending. |
| Dashboard | Show me MailPilot status and pending approvals. |
| Pause | Pause Lin’s model edits and save the work so far. |
| Immediate stop | Stop MailPilot for this project now, revoke access and remove its schedule. |

### Reply and deliver

Write above quoted text in the invitation thread. Conversations are private by default. A shared thread requires explicit permission to share participants' addresses and messages. Only start a new subject if the owner enabled sender-based routing. Ambiguous routing waits for owner resolution.

Use the desktop for approvals unless a private owner control channel has been separately authorized. Reply to a private approval with exactly `approve ID` or `deny ID`. The first verified decision wins. An accepted correction invalidates unsent drafts.

The owner authorizes specific recipients and categories of artifacts. MailPilot uses email first with an 18 MiB raw file budget. Multiple files can use separate messages. For oversized individual files, keep all ZIP volumes together and open the first with a compatible archive tool, or follow [recovery instructions](../skills/mailpilot/references/delivery.md#recover-or-resend). Restricted Drive sharing requires explicit consent and verifiable access controls.

### Timing and limits

Unclassified messages and unapproved incoming requests expire at cutoff. Submit a fresh request after renewing a lapsed grant. Delivery approvals for accepted work remain in effect.

Personal sessions default to eight hours with 30-minute progress updates. Guest sessions default to four hours with 15-minute updates. There is one question reminder after 30 minutes and a 15-minute expiration warning. By default MailPilot finishes work accepted before cutoff. **Requests must be admitted during the grant.** For a 6 pm cutoff, a message sent at 5:59 pm and first checked at 6:01 pm is too late. Allow time for the next check. Owners can set a grace period, daily hours and work count. An immediate owner stop revokes access and cancels work at the earliest safe point without a grace period.

Choose fast (1–3 minutes), balanced (default, 1–15), economy (5–30) or fixed polling. Deadlines may shorten the interval. Empty checks stay silent. Quiet hours defer ordinary notices. Sleep, offline time, long commands and host schedules affect delivery times. Resume by reconciling processes and Gmail Sent first.

Set reserves on the reported account windows. A weekly-only reading can use a weekly reserve. Keep confirmed windows during data gaps. Missing readings warn the owner and pause protected guest work. Work held at a reserve can resume automatically or manually during the grant once quota recovers.

### Commands

Use plain language or one command per message. Keep owner commands private. Sensitive changes need a second confirmation.

| Commands | Minimum role | Purpose |
|---|---|---|
| `/help` · `/permissions` | L1 | Explain allowed actions |
| `/status` · `/tasks` · `/history` · `/summary` | L1 | Check authorized work and progress |
| `/files` · `/resend` | L1 | List or request previously shared versions |
| `/models` · `/model` · `/effort` | L1 | List choices or request a change under the owner's policy |
| `/pause` · `/resume` · `/stop` | L2 | Pause, resume or cancel your own work |
| `/users` · `/invite` · `/extend` · `/revoke` | Owner | Manage guests |
| `/dashboard` · `/usage` · `/shutdown` | Owner | Inspect the dashboard, check account limits or stop monitoring |

Owners can use `$mailpilot /dashboard` in the desktop conversation to see participants, time left, tasks, pending reviews, check counts and quota margins. Keep this view private.

### Models and reasoning effort

Query `/models`, then request `/model MODEL_ID` or `/effort high` for one task or the rest of a grant. Choose `disabled` to block changes, `review` to decide each request (guest default), `allowlist` to preapprove specific models up to an effort ceiling, or `full` to allow supported combinations.

Changes affect the target Codex conversation. To keep your development conversation unchanged, authorize the test in a separate conversation. MailPilot records the previous settings, checks the next turn and verifies restoration at the end. If the host cannot apply the change or the owner intervenes, complete the change on the desktop. Only verified values appear as active.

### Troubleshooting

| Symptom | What to check |
|---|---|
| No response | Check `$mailpilot /dashboard` for timing, quota holds and expiry. Reply from the authorized address to the latest welcome email. In private mode keep the designated Gmail address as the sole recipient. Avoid CC, forwarding and new subjects. |
| A sleeping computer, disconnection or uncertain send | Ask Codex in the original conversation to check running processes and Gmail Sent before completing missing deliveries. |
| A guest needs different permissions | Revoke the prior grant, review unfinished work and send a new invitation. Ask the guest to reply in the new thread. |
| Another owner needs separate settings | Choose a distinct absolute state path for that identity and reuse it across turns. See [installation](installation.md#english) for the difference between skill and state paths. |

**Keep local data private.** The plaintext database under `$CODEX_HOME/mailpilot/` or `~/.codex/mailpilot/` stores contacts, mail and tasks. Each project's `.codex-mail/` stores attachment caches and delivery snapshots. The default 30-day cleanup policy applies to eligible mail content, events and caches. Manage delivery snapshots separately.

On the first cache or snapshot write, MailPilot creates a `.gitignore` inside `.codex-mail/` if one is missing. It ignores the contents of that directory and leaves existing rules untouched. Review existing rules, tracked files and other sync tools to keep private directories out of uploads. Check existing Drive shares after revocation.
