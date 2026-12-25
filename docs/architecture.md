# MailPilot 架构与数据流

[使用指南](usage.md) · [代码索引](#code-map--代码索引) · [安全说明](../SECURITY.md) · [English](#architecture)

MailPilot 在项目主人选定的 Codex 对话中运行。Codex 理解邮件、调用项目工具，通过 Gmail 收发邮件。Python 脚本在本机核对权限、管理任务和准备交付。每轮值守结束时，Codex 根据本地记录决定下一次检查时间。

```mermaid
flowchart TD
    Owner["项目主人"] <-->|授权与审批| Host["Codex 项目对话"]
    Timer["桌面定时任务"] -->|唤醒| Host
    Host <-->|读取、发送与核对邮件| Gmail["Gmail 连接器"]
    Host <-->|核对权限、准备交付、记录回执| Local["本地 Python 脚本"]
    Local <-->|授权、任务、发件箱、回执| DB[("SQLite")]
    Local <-->|保存文件、核对摘要与分封清单| Files["项目交付快照"]
    Host -->|获准的大文件共享| Drive["可选的 Google Drive"]
```

## 一封邮件如何变成任务

以虚构播客「星野电台」为例。项目主人已在桌面核对 Gmail 主账号和发件地址，将项目目录绑定到当前对话，邀请主持人小岚以 L2 协作者身份修改现有节目单。小岚在邀请邮件串中回复。

> 请把第 7 期《风从耳边过》的首播时间从周六 20:00 改到周日 19:30。更新节目简介和时间表，把 TXT 和 CSV 发给我。

| 步骤 | 处理过程 |
| --- | --- |
| 1. 查找来信 | `tick` 返回已核实的邀请邮件串 `threads`、获准按发件人搜索的条件 `query`、待办事项和下次检查间隔。使用相同 `check_id` 的定时检查只计一次。 |
| 2. 核实来信 | Codex 读取 Gmail 完整邮件。`ingest` 核对发件人、收件人、收信时间、邮件串和当前授权，跳过已记录的消息 ID。若无法确定所属项目，由项目主人判断。 |
| 3. 判断权限 | Codex 从引用上方的新正文识别修改请求，调用 `classify`，将意图设为 `revise`。`classify` 核对角色和任务归属。若项目要求逐次审批，等项目主人通过 `review` 批准后再执行。 |
| 4. 修改文件 | Codex 用 `transition` 启动任务，更新 `episode.txt` 和 `schedule.csv`。在检查点和结束前核对任务修订号，确认两份文件的首播时间都是周日 19:30。 |
| 5. 准备交付 | `transition` 的 `finish` 操作将任务转入交付阶段。`delivery.py snapshot` 保存选定文件、摘要和分封清单。`prepare` 固定收件人、正文、任务修订号和文件版本。项目要求审核交付时，项目主人还需确认这份发件预览。 |
| 6. 核对结果 | `claim` 返回发送参数。Codex 通过 Gmail 发送，核对「已发送」副本，再用 `receipt` 记录邮件 ID 和邮件串 ID。当前修订的同一版本收齐各批次回执后，`transition` 的 `complete` 操作才能将任务标记为完成。 |

同一封来信的处理结果取决于授权。L1 参与者可答疑和反馈，L2 协作者可修改获准成果、控制自己的任务，L3 项目负责人还可在授权范围内发起新任务。如果小岚要求为下一期从头制作节目单，L2 的新建请求会进入审批。通讯录只保存联系人和偏好，实际权限来自授权记录。

### 修改、中断与到期

| 发生的情况 | 如何继续 |
| --- | --- |
| 已有任务收到更正 | 执行方读取最新修订号。若更正获准时任务正在交付，旧版尚未发送的批次会取消。如果某批正在发送，先核实这一批的结果。 |
| 任务并行或中断 | 同一项目根目录下默认串行执行。只有分配不同资源标识的独立任务才可在并发上限内并行。执行记录超时后，检查原进程与已产生的结果，再决定是否恢复。 |
| 已调用 Gmail，但缺少回执 | 保留 `sending` 状态。用 `reconcile` 核查唯一匹配的已发送副本。回信还需核对原信。找不到唯一匹配时交给项目主人核查，避免超时重发。 |
| 授权自然到期 | 停止接收新请求。未分类和待审批的来信失效。默认继续完成已接受任务，保留必要的交付审核。 |
| 项目主人要求立即停止 | 撤销相应授权，取消待办和待发邮件。Codex 尽快在安全节点停止外部进程，核查尚未确认的发送和模型恢复事项。结束整个项目值守后，移除定时任务并确认结果。 |

## 数据位置与信任边界

| 位置 | 数据与用途 |
| --- | --- |
| `$CODEX_HOME/mailpilot/state.sqlite3` | 本地数据库。保存联系人、偏好、授权、邮件正文、任务、发件记录和回执。未设置 `CODEX_HOME` 时，基目录为 `~/.codex`。用 `--home` 指定其他状态目录时需提供绝对路径。 |
| 项目下的 `.codex-mail/inbox/` | 获准读取的来信附件缓存，按消息 ID、附件序号和内容摘要区分。 |
| 项目下的 `.codex-mail/deliveries/` | 文件快照、分卷与交付清单，供版本核查、重发和恢复使用。 |
| Gmail 与可选的 Google Drive | 邮件副本、上传文件和共享权限，分别由对应服务管理。 |

每个 Gmail 主账号使用独立状态目录。可访问项目目录的人也可能看到其中的缓存和快照。默认保留期为 30 天，执行 `prune` 时会清理符合条件的旧正文、事件和未改动的来信缓存。历史交付快照、邮箱副本和云端文件需单独管理。详见[安全说明](../SECURITY.md#本地与云端数据)。

## 宿主能力

- [桌面定时任务](https://learn.chatgpt.com/docs/automations?surface=app)依赖设备保持唤醒、联网并运行桌面应用。检查和进度提醒按计划调度，设备恢复后先核对待办。
- 模型与推理强度由使用者明确选择。脚本根据授权策略和宿主提供的组合判断是否可切换，先保存原设置，在后续轮次读取实际值后确认生效。任务或授权结束时恢复并核对原值。如果项目主人另行修改了设置，先暂停恢复并提示。
- `quota_plan` 根据账户实际报告的额度窗口生成预留方案。`tick` 保留已确认的保护规则。已配置窗口缺少读数时，访客工作暂停，个人模式提示项目主人。账户余量和待审批事项通过私人面板 `dashboard` 提供给项目主人。
- Python 脚本校验结构化规则，Codex 负责解释自然语言约束、审阅文件和核对收件人。文件与工具的实际访问权限由宿主和操作系统控制。

## Architecture

MailPilot runs in an existing Codex project conversation. Codex interprets requests, invokes tools and handles external actions through the connected services. The local Python helpers validate evidence, enforce structured rules and keep the SQLite ledger. The owner sets the scope, recipients and delivery policy.

### Following a request

1. Bind the conversation and project root to a verified mailbox. Issue a separate grant to each participant. `tick` returns eligible threads, authorized sender searches, due actions and the next check interval.
2. Pass the full Gmail message to `ingest` for identity, time, authorization and duplicate checks. Use `classify` on the new text. L1 guests can give feedback, L2 guests can revise authorized work and control their own tasks, and L3 guests can start new work in scope. `review` records a decision for one request or one outgoing message.
3. Use `transition` to start and checkpoint work against the latest revision. Only independent tasks with distinct resource keys can run concurrently under one root. Inspect the previous process and its effects before recovering an expired worker.
4. Run `delivery.py snapshot` on reviewed files. `prepare` binds the audience, message, revision, version and batch. After any required delivery review, use `claim` to obtain send arguments. Check Gmail Sent and record each `receipt`. Completion requires verified receipts for every batch of the same version.
5. For uncertain sends, use `reconcile` with a unique Sent copy and the original parent for replies. Resolve conflicting evidence privately before retrying. At expiry, incoming requests awaiting classification or approval lapse. Accepted work can finish by default. An explicit stop cancels affected pending work and requires Codex to halt running processes at the earliest safe point.

### Storage and controls

Use one absolute state directory per primary Gmail account. The default database is `$CODEX_HOME/mailpilot/state.sqlite3`, with `~/.codex` as the fallback base. The project stores incoming files in `.codex-mail/inbox/` and snapshots in `.codex-mail/deliveries/`. With the default 30-day retention setting, `prune` removes eligible older message bodies, events and unchanged incoming cache entries. Manage snapshots, Gmail copies and Drive permissions separately. See [Security](../SECURITY.md#security-guidance).

[Desktop scheduling](https://learn.chatgpt.com/docs/automations?surface=app) requires an awake, connected computer with the app running. Reconcile pending work after downtime. Model and reasoning changes require an explicit selection and verification of both the change and the restoration. Missing readings for a protected quota window pause guest work and warn the owner in personal mode.

### Code map · 代码索引

| 模块 | 职责 | Responsibility |
| --- | --- | --- |
| [mailpilot.py](../skills/mailpilot/scripts/mailpilot.py) | JSON 命令入口与事务边界 | CLI and transactions |
| [storage.py](../skills/mailpilot/scripts/storage.py) | 私有状态路径和缓存忽略规则 | State paths and cache exclusions |
| [catalog.py](../skills/mailpilot/scripts/catalog.py) | 按需查询本机 CLI 可用的技能与模型 | Local skill and model discovery |
| [account.py](../skills/mailpilot/scripts/account.py) | 发件身份、额度窗口和预留比例 | Sending identity and quota reserves |
| [enrollment.py](../skills/mailpilot/scripts/enrollment.py) | 独立个人邮箱验证与桌面确认 | Owner mailbox verification |
| [inbound.py](../skills/mailpilot/scripts/inbound.py) | 邮件头核验、新正文提取和附件缓存 | Gmail intake and attachment cache |
| [policy.py](../skills/mailpilot/scripts/policy.py) | 配置、角色、时段、额度和模型策略 | Settings, roles, timing and limits |
| [ledger.py](../skills/mailpilot/scripts/ledger.py) | SQLite 记录、项目绑定与待办事项 | Records, project binding and due actions |
| [work.py](../skills/mailpilot/scripts/work.py) | 任务状态、修订与审批 | Task state, revisions and approvals |
| [models.py](../skills/mailpilot/scripts/models.py) | 模型切换、验证与恢复 | Model changes and restoration |
| [delivery.py](../skills/mailpilot/scripts/delivery.py) | 邮件渲染、文件快照和分卷 | Message rendering and versioned files |
| [outbox.py](../skills/mailpilot/scripts/outbox.py) | 收件人核对、发件状态和回执登记 | Recipient checks, send claims and receipts |
| [receipts.py](../skills/mailpilot/scripts/receipts.py) | 比对原信与已发送副本 | Sent copy and parent reconciliation |
| [reporting.py](../skills/mailpilot/scripts/reporting.py) | 主人私人面板和参与者交付记录 | Owner dashboard and participant records |
