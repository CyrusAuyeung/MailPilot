# MailPilot for Codex · 架构与数据流

[English](#architecture)

MailPilot v1.4.0 在已打开的 Codex 项目对话里工作。Codex 解读用户意图，调用 Gmail、定时任务及项目工具。Python 脚本只处理本地文件、规则和状态。邮件的收发和云端共享都由已连接的工具完成。

```mermaid
flowchart TD
    Owner[Owner] -->|Scope and grants| Codex[Existing Codex conversation]
    Timer[Desktop schedule] --> Codex
    Gmail[Gmail connector] -->|Full message| Check[Verify sender and project]
    Codex -->|Search and read| Gmail
    Check -->|Admitted message| Work[Classify and schedule work]
    Work -->|Review when needed| Owner
    Work -->|Authorized task| Codex
    Codex -->|Selected project files| Files[Versioned delivery]
    Files -->|Approved large files| Drive[Restricted Drive share]
    Files --> Out[Outbox]
    Drive -->|Verified link| Out
    Out -->|Checked arguments| Codex
    Codex -->|Send and check Sent| Gmail
    Codex -->|Record Gmail IDs| DB[(Local SQLite)]
    Check <--> DB
    Work <--> DB
    Out <--> DB
```

## 一封邮件如何变成任务

1. **建立授权**。在桌面确认连接的主邮箱、主人地址和发件身份。绑定 Codex 对话、项目根目录和工作范围。每个参与者有独立的有效期、等级与限制。通讯录只保存昵称和偏好。
2. **检查来信**。`tick` 返回已核实的邀请串 `threads`、明确允许的发件人查询 `query`、待办动作和下次检查间隔。相同 `check_id` 的定时检查只计一次。Codex 取回完整邮件，`ingest` 校验身份、邮件时间、当前授权和邮件串。已有消息 ID 跳过，项目归属不明确时请主人判断。
3. **判断权限**。Codex 结合授权范围理解新增正文，`classify` 校验操作和任务归属。L1 可答疑和反馈，L2 可修改授权成果并控制自己的任务，L3 可发起项目内新工作。越权事项由主人决定，任何等级都不能绕过宿主审批。
4. **执行与修正**。同一个工作目录下，只有资源互不重叠的任务才可并行。新要求更新修订号，执行方在检查点重新读取最新版本。运行记录超时后先核对进程和已有结果，再决定是否继续。自然到期默认停止接收新请求并完成已接工作。主动撤销会取消相应待办，运行中的外部程序需要 Codex 在安全节点停止。
5. **交付与核对**。只冻结已选文件，记录文件摘要与分封计划。发件箱固定收件人、正文、修订号与文件版本。取得发送参数后，由 Codex 调用 Gmail，核对“已发送”并记录每封回执。发送结果不明确时先查证。所有交付批次核实后再完成任务。

## 数据位置与信任边界

| 位置 | 内容与用途 |
| --- | --- |
| `$CODEX_HOME/mailpilot/state.sqlite3` | 联系人、偏好、授权、邮件正文、任务、发件箱和回执。未设置 `CODEX_HOME` 时使用 `~/.codex`。可用 `--home` 指定独立的私有状态目录 |
| 项目下的 `.codex-mail/inbox/` | 通过授权的来信附件缓存，按消息 ID、序号和内容摘要命名 |
| 项目下的 `.codex-mail/deliveries/` | 交付版本、分卷与清单，供核对和恢复使用 |
| Gmail 与可选的 Google Drive | 服务商保管的邮件、已发送副本、上传文件与共享权限，需分别管理 |

每个 Gmail 主账号使用独立状态目录。未分类与待批准的入站请求在到期后失效。默认清理周期为 30 天。`prune` 清理符合条件的旧正文、事件与未改动的来信缓存。历史交付快照、邮箱副本和云端文件各有独立生命周期。项目目录的访问者也可能读到其中的缓存。请参阅[安全说明](../SECURITY.md)。

## 宿主能力

- [桌面定时任务](https://learn.chatgpt.com/docs/automations?surface=app)需要设备保持唤醒、联网并运行桌面应用。检查间隔和进度提醒是调度目标。机器恢复后要重新核对状态。
- 模型和推理强度由用户明确选择。脚本核对策略及宿主提供的组合，切换前保存原设置，后续轮次回读后才标记生效。任务或授权结束时恢复并核对原值，主人另行修改时暂停恢复并提示。
- 额度按账户实际报告的时间窗口判断。`quota_plan` 生成保留比例，`tick` 保留已确认的保护窗口。已配置窗口的数据缺失时暂停访客工作，个人模式提示主人。`dashboard` 仅向主人显示账户余量、待审批事项与任务状态。
- 主人负责定义允许的成果、收件人和共享范围。脚本检查结构化规则，Codex 负责理解自然语言限制并复核内容。文件访问权限由宿主和操作系统控制。

## Architecture

MailPilot v1.4.0 runs in an existing Codex project conversation. Codex interprets requests, invokes Gmail, schedules follow-ups and uses project tools. The Python helpers handle local data and policy decisions. Sending mail and sharing files require the connected services and owner authorization.

### Following a request

1. **Enrollment**. Confirm the connected mailbox, owner addresses and sending identity on the desktop. Bind the Codex conversation, root directory and scope. Each participant gets an individual grant. Saving a nickname grants no access.
2. **Intake**. `tick` returns verified invitation IDs in `threads`, authorized sender searches in `query`, due actions and a polling interval. Scheduled checks with the same `check_id` count once. Codex retrieves full messages. `ingest` checks identity, receipt time, current eligibility, message IDs and thread membership. Ambiguous routing requires the owner.
3. **Decision**. Codex interprets the new text in context. `classify` checks the operation and task ownership. L1 can answer and give feedback. L2 can revise authorized outputs and control their own tasks. L3 can start new work in scope. An owner decision can authorize an exception, subject to host controls.
4. **Execution**. Separate resource keys allow parallel work in one project root. Corrections advance the revision. Workers check for changes and reconcile expired execution leases before resuming. By default, expiry ends intake while accepted work can finish. Revocation cancels affected pending work. Codex must stop any running external process at a safe checkpoint.
5. **Delivery**. Snapshot selected files and record hashes and batches. Freeze recipients, message body, revision and file version in the outbox. Codex obtains checked send arguments, submits through Gmail, verifies Sent and records each receipt. Resolve uncertain submissions before retrying. All delivery batches need verified receipts before completion.

### Storage and controls

- `$CODEX_HOME/mailpilot/state.sqlite3` stores contacts, preferences, grants, mail text, tasks, outbound records and receipts. The fallback base is `~/.codex`. Use `--home` for an isolated state directory.
- Use one state directory per primary Gmail account. Incoming requests awaiting classification or approval expire at cutoff. The project holds cached attachments in `.codex-mail/inbox/` and delivery snapshots in `.codex-mail/deliveries/`. Anyone with access to the directory may see those files. The default retention setting is 30 days. `prune` handles eligible old bodies, events and unmodified inbound cache entries. Manage snapshots, Gmail copies and Drive permissions separately.
- [Desktop scheduling](https://learn.chatgpt.com/docs/automations?surface=app) depends on an awake, connected computer with the app running. Reconcile pending actions after downtime. Poll and progress intervals are targets.
- Only an explicit selection requests a model or reasoning change. Check the host's available pairs and guest limits, then verify the actual configuration on a subsequent turn. Quota windows cover the account. If a configured window is unavailable, pause guest work and warn the owner in personal mode. Task counts are tracked per grant.
- Codex must interpret free-text restrictions and review content. The helpers enforce structured decisions. The operating system and host control access to files and tools. See [Security](../SECURITY.md).

### Code map · 代码索引

| Module | Responsibility |
| --- | --- |
| [mailpilot.py](../skills/mailpilot/scripts/mailpilot.py) | JSON command interface and transaction boundary |
| [storage.py](../skills/mailpilot/scripts/storage.py) | Private state paths and cache exclusions |
| [catalog.py](../skills/mailpilot/scripts/catalog.py) | Optional local CLI skill and model discovery |
| [inbound.py](../skills/mailpilot/scripts/inbound.py) | Gmail metadata, reply extraction and attachment cache |
| [enrollment.py](../skills/mailpilot/scripts/enrollment.py) | Independent owner mailbox verification and desktop confirmation |
| [account.py](../skills/mailpilot/scripts/account.py) | Sending addresses, reported quota windows and reserves |
| [models.py](../skills/mailpilot/scripts/models.py) | Task and grant model changes, verification and restoration |
| [reporting.py](../skills/mailpilot/scripts/reporting.py) | Private owner dashboard and participant delivery records |
| [receipts.py](../skills/mailpilot/scripts/receipts.py) | Reconciliation with the original parent and verified Sent copy |
| [policy.py](../skills/mailpilot/scripts/policy.py) | Settings, roles, timing, quotas and model choices |
| [ledger.py](../skills/mailpilot/scripts/ledger.py) | SQLite records, project binding and due actions |
| [work.py](../skills/mailpilot/scripts/work.py) | Task state, revisions and approvals |
| [outbox.py](../skills/mailpilot/scripts/outbox.py) | Recipient checks, send claims and reconciliation |
| [delivery.py](../skills/mailpilot/scripts/delivery.py) | Message rendering and versioned files |
