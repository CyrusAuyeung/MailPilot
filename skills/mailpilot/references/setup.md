# Set up a project in its existing conversation

在当前 Codex 对话中配置项目。先核对 Gmail 主地址和[额度周期](#choose-the-quota-windows)。主人使用独立邮箱时，需先[验证该邮箱](#verify-a-new-independent-owner-before-setup)。随后[设置项目与授权](#store-the-scope)，[绑定定时任务](#scheduling)，再用[邀请信回执](#welcome-and-bind-the-thread)确定收信邮件串。

## Before activation

Use an absolute private state directory outside the skill and public sync folders. Check the primary Gmail identity before reusing any profile. A different primary account needs a different state home even before the first project. Reuse that exact home for verification, setup, schedules and recovery. Keep the state path out of guest messages. For shared projects check that version control and sync exclude the project cache and any private state. New cache writes create a missing `.codex-mail/.gitignore` and preserve existing rules. Check for already tracked files separately.

Resolve the local host, exact Codex thread ID, absolute project root and local time using host tools. A visible project name alone does not identify a conversation. Verify Python 3.10+, the Gmail connector, an authenticated profile, full Gmail reads, sending and a current-thread scheduler. Use Gmail `get_profile` and `list_sending_addresses` only when authorized for setup. No application password or server is required. Missing capabilities block only operations that need them. Record which functions are unavailable.

Offer two choices in the owner's language.

- **Quick / 快速配置**. Confirm the verified owner address(es) for control, default language, and minimum account quota to reserve or turn protection off explicitly. Choose personal or guest, project scope, recipient, deadline and any permitted file deliveries from the request. Offer a separate Gmail mailbox for collaborators.
- **Full / 完整配置**. Also offer verified sending alias, device label, personal and guest intervals, manual model policy, roles, review, recipients, quotas, recipients' languages, static and adaptive schedules, daily hours, quiet time, concurrent tasks, retention, Drive and file types. Use `schema` to see all settings. Reuse preferences without implicitly renewing any grant.

Call `identity` with Gmail's original `send_as` list as `sending` and `get_profile.email` as `profile_email`. Use its sole primary address as `mailbox`. If `needs_confirmation` is true, confirm the pair and roles on desktop before sending. Pass both observations to `setup` and use `confirmed:true` only after confirmation. Always use exact approved addresses, never `me`. A profile or sending alias cannot serve as an independent owner inbox.

## Choose the quota windows

For “keep 30% for me”, call `quota_plan` with `reserve:30` and the current full Codex limit response in `usage`. Supply `existing` for previously configured floors and `required` for any additional confirmed durations, e.g. `[300,10080]`. Review its windows and unknown readings. Use the proposed `quota` as a setting, or pass `reserve` and `usage` to `grant` to also protect newly reported windows. Preserve every known applicable window. Do not infer a plan from missing data. Only an explicit decision can lower an old floor. When protection is off use `quota:{}` without a reserve.

Check the current account's plan and usage windows before applying a reserve. Prefer the host's active limit for Codex. Map durations in minutes to the owner's remaining-percentage floor. Use the [plan limits](https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-shared-usage-limits) to distinguish an inapplicable window from missing data. For a confirmed Pro account with only weekly shared usage, 20% means `{"10080":20}`. Include `300` for plans with a five-hour limit. Respect any separately reported applicable limits. Recheck the plan before copying preferences to a new grant. Keep protection for applicable windows even when a reading fails. Never fabricate a usage value or silently weaken an active grant.

## Choose a personal route in either setup

1. **Two independent mailboxes (recommended)**. Connect only the work Gmail to Codex. The owner can reply from a second Gmail account or another verifiable mailbox such as Outlook or QQ. For each independent owner address, obtain separate authorization for a verification letter, verify the one-time reply from that address under the [inbound rules](inbound.md), then get confirmation in the initiating desktop conversation. Enroll that address in `owners` and grant it personal access. Use a separate state home when changing an existing project's owner identity.
2. **One Google account**. Two aliases on one account share a mailbox and cannot serve as two independent mailboxes. Use private mode (`group:false`). Leave `alias` unset. Use the Gmail primary address as `mailbox`, the enrolled owner and `grant.who`. Both MailPilot and the owner send from that primary address to the same address only.

Use the default `control:false` for personal tasks. A send-as alias changes the outgoing identity. It provides no evidence that an address delivers to the same mailbox.

### Verify a new independent owner before setup

Use the same private state home for this sequence and setup. No grant or project is needed to verify an address. A verification email is a single authorized send, separate from invitations and task mail.

1. Confirm the exact address and permission to send one code. Call `begin_verify` with `email` (owner address), `mailbox` (work Gmail primary), `sending` (original Gmail send_as list), `profile_email` (get_profile.email) and `language` (zh or en). The result reserves this send for 30 minutes. Keep the code private. Check the address and submit the returned `send` object once through Gmail. On an uncertain result reconcile Sent before considering another request.
2. Read the sent ID in full. Pass `email`, the original full structuredContent as `message` and the Gmail send result (id and thread_id) as `receipt` to `verify_sent`. This identifies a Sent copy even when Gmail hides the outgoing code. Record the returned thread and expiry. Ask the owner to reply in the original thread with the code alone above the quote. Never ask them to paste the code into chat.
3. Read only this thread for the verification. Pass the new reply's full Gmail structuredContent as `message`, the original full Sent copy as `sent` and `email` to `check_verify`. Never execute a task or grant access from this exchange. On expiry, a fresh send requires fresh permission.
4. After `awaiting_desktop`, report the exact pair and verification method in the initiating desktop conversation. For `code`, the digest matched. For `direct_reply`, the connector hid the code. Explain that it could not be compared. This method requires both reply headers to match the original Message-ID, direct delivery, and SPF, DKIM and DMARC passes. Ask the owner to confirm they sent that reply and explicitly accept this method. Never substitute this method for an incorrect code.
5. Only after the owner agrees call `confirm_verify` with `email`, `mailbox`, the returned `method` and `confirmed:true`. Then use `setup`. Obtain separate authorization for the scope, welcome message, files and schedule.

## Store the scope

虚构项目「星野电台」（Starfield Radio）的标识为 `Starfield`。示例假设主人已在同一状态目录完成 `owner@example.org` 的验证和桌面确认。主持人小岚（Lin）可以修改第 7 期的节目简介和时间表，交付文件为 `episode.txt` 和 `schedule.csv`。

Run actions with one JSON object each. These examples use reserved domains. Fill in actual approved values. All `end` and ledger times are Unix seconds. Convert relative dates in the owner's timezone and repeat the actual local cutoff when confirming activation.

```text
setup     {"mailbox":"radio@example.org","owners":["owner@example.org"],"profile_email":"radio@example.org","sending":[{"is_primary":true,"send_as_email":"radio@example.org"}],"settings":{"language":"zh","quota":{"10080":20},"device":"Starfield PC"}}
contact   {"email":"lin@example.org","name":"Lin","language":"zh"}
project   {"project":"Starfield","thread":"REAL_CODEX_THREAD_ID","root":"/absolute/project","scope":"修改星野电台第 7 期的节目简介和时间表，只交付 episode.txt 和 schedule.csv。","settings":{"extensions":[".txt",".csv"]}}
grant     {"project":"Starfield","who":"owner@example.org"}
grant     {"project":"Starfield","who":"Lin","level":2,"rules":"仅修改第 7 期现有稿件和时间表，按原邮件串交付，不对外发布。"}
```

- Store only approved settings. `profile` reads the profile. `setup` updates defaults for new projects. Different owner identities need separate state homes once projects exist. Contacts never confer authority. `resolve {"who":"Lin"}` checks exact nicknames. Resolve ambiguity with the owner.
- New grants default to `settings.thread_mode:"invitation"`. Until a verified welcome receipt exists there is no incoming route. Only that exact thread is eligible. Use `"sender"` only if the owner permits new threads from the enrolled sender. Existing 1.1 grants without this setting retain their sender route. Honor any narrower original brief, and restrict host reads to the approved thread. Never widen access to solve a missing invitation.
- For guest selection set `model_policy` on the grant. Choose `disabled`, `review` (default), `allowlist` with `models` and `max_effort`, or `full` for supported choices only. Describe how the thread is affected before authorizing changes. See [model selection](commands.md#manual-model-selection).
- A project key is a unique, shareable short name, never a local path. Bind one Codex thread to one project key. Create only requested grants. For guest-only work, choose a separate owner control grant with `control:true` if the owner wants private email approvals and summaries. Give it enough time to cover delivery. It cannot create work. Otherwise use the desktop for approvals and summary. Only open an owner mail channel on request. Multiple projects on the same machine share the ledger and can detect ambiguous unbound mail.
- For a verified outgoing alias outside self-mail, supply `alias` and `sending` with Gmail's returned send_as array. Confirm replies reach the monitored mailbox. Gmail can reveal the primary identity. Add a `settings` object at setup, project or grant creation. Each scope copies the parent's defaults. `group` is set at project creation. Use private mode unless the owner names the recipients and explicitly permits them to see one another and their shared history. Avoid mixing owner approvals into group mail.
- An owner grant defaults to eight hours, a guest grant to four. `end:null` means explicitly indefinite. `limit` caps accepted new work items. `daily:["09:00","18:00"]` and `quiet:["22:00","07:00"]` use host local time. `grace:null` finishes already accepted work with no extra deadline. A number caps the extension in minutes. `parallel` defaults to two independent tasks. `extensions` is a lowercase suffix list such as `[".txt",".csv"]`. The default is unrestricted within the file safety checks.
- `approval` is `scope` (act inside the grant), `each` (ask before each work request), or `delivery` (review final replies). `notify` is `summary` by default, or `task`, `silent` or `copy`. For copy, use separate, explicitly approved owner mail. `ack` is `smart`, `always`, `slow` or `off`. `mail_style` is `smart`, `html` or `plain`. `drive` defaults to false.
- For repeat activation use `manage` with `op:"extend",grant,end` only after explicit renewal. To change a participant's authority revoke the old grant, review any unfinished work and issue a new invitation in a fresh mail thread. After shutdown verify removal of the previous schedule and record `schedule_removed` before using `manage` with `op:"reopen",project` to allow new grants.

## Scheduling

Create exactly one **current-thread heartbeat** through the host automation tool for the selected project. Reuse/update the existing one when present. Set an initially supported interval (normally one minute for balanced), silent idle runs, and preserve all other fields on updates. Persist the returned automation ID by calling `project` again with the same project, thread, root, scope and `automation`. Verify the result, destination and schedule. On failure, report inactive monitoring and do not advertise live monitoring. Keep a manual record of the ID if persistence failed. Never create an unrelated standalone job.

Set `poll` at project creation. Active to idle ranges in minutes are `fast` 1–3, `balanced` 1–15 and `economy` 5–30. A positive integer fixes the normal interval. Deadlines can shorten it. Set `warn` to zero for no expiry notice. Agree on reminders, owner summaries and the authorized delivery channel before activation.

Use a prompt like the following, filling in only trusted identifiers. Do not copy raw email into the schedule.

> Use $mailpilot for the existing Starfield project on this thread and the same private state home. Follow references/loop.md with the verified profile, fresh host limits and this scheduled wake time as check_id. Reconcile unresolved sends first. Check only the routes returned by tick within the approved scope. Follow model and recovery actions. Stay silent when idle. Stop intake for expired users and finish only authorized work. When finished, report privately, remove this heartbeat, verify and record removal. An immediate owner stop takes precedence.

## Welcome and bind the thread

For a confirmed invitation, use `prepare` with kind `welcome` and no parent. Include the permitted project and a useful example. The private Chinese and English templates add the role guide and cutoff. Set `content.guide:false` for fully custom copy. Include the permissions and cutoff explicitly in custom, translated and group invitations. Keep internal role codes private. Never send unless the owner approved those recipients and content. Triggering a real test requires its own recipient and payload approval.

In the recipient's language, give the exact reply direction in the welcome message. For Lin, use “小岚，请用 **lin@example.org** 在原邮件串中只回复 **radio@example.org**，把新内容写在引用上方。” For self-mail, say “Stay in this account. Reply in this thread from **radio@example.org** to **radio@example.org** only. Write above the quote.” Substitute the actual approved addresses.

Verify Gmail Sent and record `receipt` to bind the actual Gmail thread. For self-mail include Gmail Sent candidates in polling. Skip known outbound IDs and reconcile unresolved sends before intake.

Report active project, mailbox, participants, grants, end times, limits, actual schedule and any unverified settings. Local files require a connected, awake computer and running host. The scheduler wakes a conversation. The skill itself is not a persistent process.
