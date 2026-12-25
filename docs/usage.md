# MailPilot 使用指南

[English](#english) · [我收到了邀请](guest.md) · [安装与升级](installation.md) · [首次试用](#首次试用) · [快捷指令](#快捷指令) · [个人模式](#个人邮箱怎么选) · [常见问题](#常见问题)

**朋友用自己的邮箱就能参与项目。** 你在 Codex 桌面端发出邀请，朋友回复邮件就能提出修改、查进度、收文件。即使身处异地，对方也无需登录你的 ChatGPT 或 Gmail 账号。

## 第一次使用

朋友能看到邀请信、发给自己的回复和文件。发送 `/history` 可查看本人参与的任务和获准共享的成果。朋友无法通过邀请浏览你的 Codex 聊天记录或打开项目目录。

Codex 会沿用项目对话中的上下文。如果原对话里有私人信息，建议新建一个只放协作材料的项目，在单独的对话中开启 MailPilot。需要把关时，可以要求交付前先在桌面审核文件。

### 配置项目

打开项目对话，输入 `$mailpilot`。核对工作用 Gmail 的发件主地址、收发权限和当前对话的定时任务功能。若 Google 个人资料地址与发件主地址不同，在桌面确认各自用途。

- **快速配置**选择朋友模式，确认朋友的邮箱、语言、权限、任务范围、交付内容、截止时间和额度预留。
- **完整配置**还可设置审批方式、工作时段、提醒、并发任务数、模型选择、文件类型和历史保留时间。

每个项目独立授权。你可以跨项目复用联系人偏好，例如「记住 lin@example.org 是小岚（Lin）。给她的邮件用英文，给我的汇总用中文。」

## 首次试用

邀请虚构播客「星野电台」的主持人小岚协作 30 分钟。她先收到第 7 期《风从耳边过》的两份原稿，再把首播时间从周六 20:00 改到周日 19:30。两处时间都按北京时间计算。

### 1. 准备两份原稿

把[节目简介](../examples/starfield/episode.txt)和[时间表](../examples/starfield/schedule.csv)复制到新项目，打开这个项目的 Codex 对话。试用会实际发送邮件，值守期间请保持电脑唤醒、联网和 Codex 运行。

**想先自己试？** 用一个未登记为项目主人的独立邮箱扮演小岚，仍选朋友模式。已登记的主人邮箱会自动获得主人权限。若只想体验收发文件，可直接用[个人模式](#个人邮箱怎么选)。

<a name="3-邀请朋友修改已有稿件"></a>

### 2. 在桌面邀请朋友

将 `lin@example.org` 换成朋友实际用来回信的地址。L2 协作者可以导出和修改现有稿件。

> $mailpilot 邀请小岚 lin@example.org 以 L2 协作 30 分钟。请发一封无附件邀请信，说明回复方式和截止时间。她可以索取和修改「星野电台」第 7 期的 episode.txt 和 schedule.csv。只在这封邀请的邮件串里答复，按需交付这两个文件的原稿、修订版和重发版本。新增任务或切换模型前请在桌面问我。

发送前核对地址、文件范围、截止时间和定时检查安排。邀请发出后，等小岚用受邀邮箱回复。

<a name="2-在邮件里索取文件和修改版本"></a>

### 3. 朋友直接回复邀请信

小岚在原邮件串里点「回复」，把新内容写在引用上方。下表每行单独发一封，收到结果后再继续。

| 小岚发出的内容 | 她会收到什么 |
| --- | --- |
| 请把本期现有的节目简介和时间表按原样发给我。 | 第一版 `v1`，两份文件都写着周六 20:00 |
| 首播改到周日 19:30。请把简介和时间表一起更新，其他内容照旧，发回两个文件。 | 第二版 `v2`，两处首播时间同步更新 |
| `/files` | 已交付的 v1、v2 和对应任务编号 |
| `/resend v1` | 重新收到周六 20:00 的原稿，保留新版 |

若有多项任务，重发时附上 `/files` 列出的任务编号。工作期间，小岚可以单独回复 `/status` 查进度。

### 4. 主人处理审批和结束值守

如果小岚要求撰写下一期脚本，MailPilot 会暂停这项新请求，等你在桌面决定。你可以在原项目对话中输入 `$mailpilot /dashboard` 查看进度和待审批事项。

30 分钟到期后，MailPilot 停止接收新请求，默认完成已接收的任务。要提前结束，可以说「立即停止本项目的 MailPilot，确认定时任务已移除」。

## 开启、调整和关闭

| 权限 | 适合交给对方的工作 |
| --- | --- |
| L1 参与者 | 补充嘉宾资料、回答问题、反馈简介中的错误 |
| L2 协作者 | 修改或导出已有稿件，暂停、继续或取消自己的任务 |
| L3 项目负责人 | 在约定范围内安排新任务，调整工作优先级 |
| 项目主人 | 决定参与者、授权时间、审批方式、模型范围、额度和交付规则 |

**多人协作**默认使用独立邮件串。要让小岚和制作人一起讨论节目，可明确允许他们在群组里看到彼此的地址和共享内容。新授权默认只接收对应邀请串里的回复。主人也可以单独允许指定发件人另起主题。

**审批**默认在桌面进行。你可以要求「每项工作开始前问我」或「发出最终文件前给我审核」。如需邮件审批，请单独授权私密的主人控制邮箱并设定有效期。回复审批信时只写一行 `approve ID` 或 `deny ID`，把 `ID` 换成审批编号。多处同时答复时，以首个核实并记录的有效决定为准。

**取消任务或停止值守**时，L2 和 L3 访客可用 `/stop` 取消自己的任务。主人说「立即停止这个项目的 MailPilot」，即可撤销授权、尽快停止当前工作并移除对应的定时任务，立即停止不使用宽限期。

## 日常使用

### 修改和交付文件

- 直接回复具体改动，例如「保留第二版的开头，结尾加一句下期预告」。MailPilot 接受更正后会取消尚未发出的旧稿。若部分文件已经发出，先核对发件记录再继续。
- 约定收件人、文件类型和交付方式。默认优先使用邮件，每封附件原始大小合计上限为 18 MiB。多个附件可以分封，单个超大文件可以分卷。
- 收齐分卷后放入同一目录，用支持分卷 ZIP 的工具打开首卷，或按[分卷校验与恢复](../skills/mailpilot/references/delivery.md#recover-or-resend)合并。使用 Google Drive 交付时，需主人单独授权，并核实共享权限。

### 检查频率和截止时间

| 设置 | 默认行为 |
| --- | --- |
| 授权时长 | 朋友 4 小时，个人 8 小时，到期前 15 分钟提醒 |
| 收信检查 | 均衡模式每 1–15 分钟一次。可选快速 1–3 分钟、节省 5–30 分钟或固定间隔 |
| 进度汇报 | 持续工作时，朋友约每 15 分钟一次，个人约每 30 分钟一次 |
| 等待答复 | 暂停进度汇报，30 分钟后最多提醒一次 |

空闲时检查频率会降低，临近截止时间时会提前检查。静默时段会延后普通通知。可按需设置每日工作时段、任务数上限、最长宽限期或长期授权。

**请给下一次收信检查留出时间。** 如果授权在 18:00 结束，17:59 发出、18:01 才被检查到的邮件会跳过。到期仍未分类或未获准开始的来信会失效。续期后，请重新提出仍需处理的请求。默认继续完成已接收的任务，包括交付前的审核。

### 额度和进度

在私密的项目对话中输入 `$mailpilot /dashboard`，可查看参与者、剩余时间、任务状态、待审批事项、检查次数和额度。例如每周剩余 65%，预留 20%，还可使用 45 个百分点。

按账户实际报告的额度周期设置预留比例。如果账户只报告每周额度，就只设置每周预留。达到预留线后暂停工作，额度恢复后可按授权自动或手动继续。若某个已启用的周期暂时没有读数，个人模式会提示主人，受额度保护的访客工作会暂停。

## 模型和推理强度

在邮件中单独回复 `/models` 查看可用组合。用 `/model 模型名` 或 `/effort high` 申请切换，也可以说「仅在修改本期节目简介时使用高推理强度」。

| 主人设置 | 访客申请切换时 |
| --- | --- |
| 禁止切换 `disabled` | 拒绝申请 |
| 逐次审批 `review` | 每次由主人决定，访客默认使用此项 |
| 指定范围 `allowlist` | 指定模型且推理强度未超上限时允许，超出时请主人审批 |
| 全部可选 `full` | 允许当前宿主支持的组合 |

切换会影响整个目标对话。要保持开发对话的设置，可在独立对话中授权。MailPilot 记录原设置，核实实际模型和推理强度后在邮件中显示。切换可限于一次任务或本轮授权，到期恢复原设置。若宿主无法切换，或主人已自行调整，MailPilot 会在桌面提示你处理。

## 快捷指令

每封邮件只写一条指令。也可以用自然语言说明需求。主人管理指令需通过已验证的私密渠道发送，敏感变更需另行确认。

| 指令 | 最低身份 | 用途 |
| --- | --- | --- |
| `/help` · `/permissions` | L1 | 查看帮助和权限 |
| `/status` · `/tasks` · `/history` · `/summary` | L1 | 查看获准访问的进度、任务、历史和总结 |
| `/files` · `/resend` | L1 | 查询或重发已分享给自己的版本 |
| `/models` · `/model` · `/effort` | L1 | 查看模型，申请切换模型或推理强度 |
| `/pause` · `/resume` · `/stop` | L2 | 暂停、继续或取消自己的任务 |
| `/users` · `/invite` · `/extend` · `/revoke` | 主人 | 查看参与者、邀请、续期或撤销授权 |
| `/dashboard` · `/usage` · `/shutdown` | 主人 | 查看面板、查询账户额度或关闭项目值守 |

<a name="1-在桌面开启个人模式"></a>

## 个人邮箱怎么选

如果你想在离开电脑后继续自己的工作，可以开启个人模式。推荐用两个独立邮箱。Codex 连接工作用 Gmail，你用另一个 Gmail、163、QQ 或 Outlook 邮箱回复。两个别名若属于同一 Google 账号，请按单账号方式操作。

| 方式 | 回复时的发件地址 | 收件人只填 |
| --- | --- | --- |
| 两个独立邮箱 | 已验证的个人邮箱 | 工作用 Gmail 主地址 |
| 单账号自发自收 | Gmail 主地址 | 同一个 Gmail 主地址 |

**使用独立邮箱**时，先授权 MailPilot 发送一封验证信。请在 30 分钟内回复，在引用上方只写验证码，再回到桌面对话确认绑定。若 Gmail 隐藏了验证码，MailPilot 会核对原信引用、收发地址和邮件认证结果，请你确认是本人回信并同意采用这些证据。

**使用单账号**时，关闭群组模式，邀请和回复都使用主地址。

在桌面开启个人模式后，直接回复欢迎信。你可以用[同一组原稿](#首次试用)练习修改和重发。

> $mailpilot 开启 30 分钟个人模式。给我已验证的邮箱发一封无附件欢迎信，只在原串回复。允许交付本期节目简介 TXT 和时间表 CSV。结束后在这里汇总。

## 常见问题

| 现象 | 处理方法 |
| --- | --- |
| 回信后没有动静 | 在桌面查看 `$mailpilot /dashboard`，核对定时任务、额度和截止时间。确认使用获准的地址回复了最新邀请。私人邮件只发给指定 Gmail 地址，不要抄送或转发。 |
| 电脑休眠、断网或发件结果不明 | 恢复后请 Codex 先核对原任务、运行中的程序和 Gmail 已发送记录，再处理未交付部分。 |
| 朋友需要更高权限 | 撤销旧授权，核对未完成工作后重新邀请。请朋友回复新邀请。 |
| 更换 Gmail 主账号 | 为新账号选用独立的[私人状态目录](installation.md#安装位置与私人状态)。 |

联系人、邮件和任务以明文保存在 `$CODEX_HOME/mailpilot/` 或 `~/.codex/mailpilot/`。默认在 30 天后清理符合条件的邮件正文、事件与缓存。项目下的 `.codex-mail/` 保存附件缓存和交付快照，快照需另行管理。MailPilot 仅在该目录缺少 `.gitignore` 时创建忽略规则。请检查已跟踪的文件、同步工具和云盘共享，详见[安全说明](../SECURITY.md)。

## English

[中文](#第一次使用) · [I received an invitation](guest.md#english) · [Installation](installation.md#english) · [First session](#first-session) · [Commands](#commands) · [Personal use](#personal-email) · [Troubleshooting](#troubleshooting)

**Friends can work with you from their own inbox.** Send an invitation from Codex desktop. Your friend can request edits, check progress and receive files from anywhere without signing in to your ChatGPT or Gmail account.

### Start a session

Friends see their invitation, replies and files sent to them. The `/history` command covers work they participated in and results shared with them. An invitation gives them no direct access to your Codex chat history or project directory.

Codex still works with the context of the project conversation. If it contains personal information, start a separate conversation in a new project containing only the materials you want to share. You can also review files on the desktop before delivery.

Enter `$mailpilot` in the project conversation. Check the work Gmail account's primary sending address, permission to read and send mail, and access to scheduling in this conversation. If the Google profile lists a different address, confirm which address to use on the desktop.

- **Quick setup** lets you choose guest mode and confirm the guest's address, language, role, scope, deliverables, cutoff and quota reserve.
- **Full setup** adds approvals, daily hours, reminders, parallel work, model selection, file types and retention.

Authorize access separately for each project. You can reuse contact preferences across projects. For example, “Remember lin@example.org as Lin. Email Lin in English and send me summaries in Chinese.”

### First session

In this 30-minute walkthrough, Lin hosts episode 7 of the fictional podcast Starfield Radio. She requests two files and moves the premiere from Saturday at 20:00 to Sunday at 19:30, Beijing time.

**1. Prepare the project**

Copy the [episode description](../examples/starfield/episode.txt) and [schedule](../examples/starfield/schedule.csv) into a new project. Open that project in Codex. This walkthrough sends real email. Keep Codex running and your computer awake and online.

To try both sides yourself, invite a second independent mailbox as a guest. Pick one that isn't registered as an owner. Registered owner addresses automatically receive owner permissions. For delivery practice alone, [personal mode](#personal-email) works too.

**2. Invite your friend from the desktop**

Replace `lin@example.org` with the address your friend will reply from. An L2 collaborator can export and edit existing material.

> $mailpilot Invite Lin at lin@example.org as an L2 collaborator for 30 minutes. Send one invitation without attachments explaining how to reply and when access expires. Let her request and revise episode.txt and schedule.csv for episode 7 of Starfield Radio. Reply only in the invitation thread. Deliver the originals, revisions and requested copies of those two files. Ask me on the desktop before starting new tasks or changing models.

Confirm the address, files, cutoff and scheduled checks before sending.

**3. Have your friend reply in the invitation thread**

Lin uses the invited address and writes above the quote. She sends each request separately and waits for the result before continuing.

| Lin's reply | What she receives |
| --- | --- |
| Please send me the current episode description and schedule as they are. | Version `v1` with Saturday at 20:00 in both files |
| Move the premiere to Sunday at 19:30. Update both files, keep everything else and send them back. | Version `v2` with the new time in both files |
| `/files` | The two delivered versions and their task IDs |
| `/resend v1` | Another copy of both Saturday originals. The revision stays available. |

If several tasks match, include the task ID from `/files` in the resend request. Lin can check progress at any time during the session with `/status`.

**4. Review requests and end the session**

If Lin asks for a script for the next episode, MailPilot holds the new request for your decision. Use `$mailpilot /dashboard` in the private project conversation to review progress and pending approvals.

After 30 minutes, MailPilot stops accepting new requests and finishes accepted work by default. To end early, say “Stop MailPilot for this project now and confirm schedule removal.”

#### Example requests

| Role | What the person can do |
| --- | --- |
| L1 participant | Supply guest details, answer questions and flag errors |
| L2 collaborator | Edit or export existing work, pause, resume or cancel their own tasks |
| L3 project lead | Start new work within scope and set priorities |
| Owner | Choose who has access and set deadlines, reviews, model policies, quota reserves and delivery rules |

### Reply and deliver

- **Threads.** Each guest gets a private invitation thread by default. A group discussion needs permission to share addresses and messages. The owner can explicitly allow a sender to start a new subject. MailPilot asks the owner to resolve ambiguous matches.
- **Approvals.** Review requests on the desktop. You can require approval before each task or before final delivery. To approve by email, authorize a private owner channel and set its expiry. Reply with a single line, `approve ID` or `deny ID`, replacing `ID` with the approval number. The first verified, recorded decision stands.
- **Corrections.** An accepted correction cancels drafts that have yet to go out. If some files have already gone out, check Gmail Sent before continuing.
- **Files.** Agree on recipients, formats and delivery method. Email is the default with an 18 MiB budget per message before encoding. MailPilot can send files in separate messages or split an oversized ZIP into volumes. Save all parts in one folder and open the first with a compatible utility, or follow the [recovery instructions](../skills/mailpilot/references/delivery.md#recover-or-resend). Google Drive delivery requires explicit owner permission and verifiable sharing settings.

### Timing and limits

| Setting | Default |
| --- | --- |
| Access | 4 hours for guests, 8 hours for personal use. A reminder goes out 15 minutes before expiry. |
| Mail checks | Balanced checks every 1–15 minutes. Options include fast (1–3), economy (5–30) and fixed intervals. |
| Progress | Every 15 minutes for guest work and every 30 minutes for personal work |
| Waiting for a reply | Progress reports pause. MailPilot sends at most one reminder after 30 minutes. |

MailPilot checks less often when idle and more often near deadlines. Quiet hours delay routine notices. You can set daily hours, a task limit, a grace period or ongoing access.

**Allow time for the next check.** With an 18:00 cutoff, a message sent at 17:59 but first checked at 18:01 is too late. Unclassified messages and incoming requests awaiting approval expire at the cutoff. Submit them again after renewal. By default MailPilot finishes accepted work, including any delivery review. An immediate owner stop revokes access, stops work as soon as possible and removes the schedule without a grace period.

For a private summary of participants, time left, tasks, approvals, checks and quota, use `$mailpilot /dashboard`. A weekly balance of 65% with a 20% reserve leaves 45 percentage points before work pauses. If your account reports only a weekly limit, set just a weekly reserve. Missing readings for a configured limit alert the owner and pause protected guest work. While access remains active, work can resume automatically or manually once the balance recovers.

### Commands

Use plain language or one command per message. Use a verified private channel for owner commands. Sensitive changes require a separate confirmation.

| Commands | Minimum role | Purpose |
| --- | --- | --- |
| `/help` · `/permissions` | L1 | Check allowed actions |
| `/status` · `/tasks` · `/history` · `/summary` | L1 | Check authorized work and progress |
| `/files` · `/resend` | L1 | List or request previously shared versions |
| `/models` · `/model` · `/effort` | L1 | List available options or request a change |
| `/pause` · `/resume` · `/stop` | L2 | Pause, resume or cancel your own work |
| `/users` · `/invite` · `/extend` · `/revoke` | Owner | List guests, invite them, extend or revoke access |
| `/dashboard` · `/usage` · `/shutdown` | Owner | Check the dashboard or account limits, or stop monitoring |

### Models and reasoning effort

Send `/models`, then request `/model MODEL_ID` or `/effort high` for one task or the rest of the session.

| Policy | Guest requests |
| --- | --- |
| `disabled` | MailPilot declines changes |
| `review` | The owner decides each request, the default for guests |
| `allowlist` | Listed models up to the effort ceiling are preapproved. Other supported choices require approval. |
| `full` | Guests can choose any combination the host supports |

Changes affect the whole target Codex conversation. Use a separate conversation to keep development settings intact. MailPilot records the original settings, verifies active values before showing them in mail and restores the originals at the end. If the host cannot switch or the owner has changed settings, MailPilot asks the owner to review them on the desktop.

### Personal email

When you're away from your computer, personal mode lets you continue your own work by email.

**Two independent mailboxes** work best. Connect your work Gmail to Codex. Authorize a verification email to your personal mailbox, such as a second Gmail, Outlook, 163 or QQ account. Reply within 30 minutes with just the code above the quote. Confirm the binding on the desktop. If Gmail hides the code, MailPilot checks the addresses, original message reference and email authentication. Confirm that you sent the reply and agree to use that evidence.

**Two aliases on the same Google account** share a mailbox. Use the primary Gmail address as both sender and sole recipient and keep group mode off.

Start a personal session from the desktop and reply to the welcome message. You can use the [same two files](#first-session) to practice editing and requesting earlier versions.

> $mailpilot Start a 30-minute personal session with my verified mailbox. Send one welcome email without attachments. Reply only in that thread. Deliver the episode description as TXT and the schedule as CSV. Summarize here when done.

### Troubleshooting

| Symptom | What to check |
| --- | --- |
| No reply | Check `$mailpilot /dashboard` for scheduling, quota and expiry. Reply to the latest invitation from the approved address, with the designated Gmail as the sole recipient in private mode. |
| Computer asleep, offline or delivery uncertain | Ask Codex to check the task, running processes and Gmail Sent before completing missing deliveries. |
| A guest needs different permissions | Revoke prior access, review unfinished work and send a new invitation. Ask the guest to use the new thread. |
| Changing primary Gmail account | Use a separate [private state directory](installation.md#installation-and-private-state) for each account. |

The plaintext database under `$CODEX_HOME/mailpilot/` or `~/.codex/mailpilot/` stores contacts, mail and tasks. The default 30-day cleanup applies to eligible mail content, events and caches. Manage delivery snapshots separately. Each project's `.codex-mail/` holds attachment caches and delivery snapshots. MailPilot adds a `.gitignore` there if one is missing. Check tracked files, sync tools and Drive sharing in the [security guide](../SECURITY.md#security-guidance).
