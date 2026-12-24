# Changelog

## 1.4.0

- Added offline checks of the installed CLI, receipt version and temporary SQLite dashboard. Installation verifies a fixed set of skill files.
- Isolated primary Gmail accounts from initial verification, required absolute state directories and protected project caches with local Git ignore rules.
- Expired unaccepted mail at the grant deadline. Renewing a lapsed grant leaves old requests closed. Accepted work retains its delivery policy.
- Added a reproducible ZIP, SHA-256 file, privacy checks, extracted-package tests, bilingual onboarding and troubleshooting. See the [release notes](docs/release-1.4.0.md).

## 1.3.0

- Added four model policies. Limit a verified change to one task or one grant and track restoration of the previous model and effort.
- Added a private owner dashboard with active tasks, participants, pending decisions, checks and quota margins.
- Added role-specific bilingual mail guides, mobile layouts, numbered versions, scoped resends, expiry reminders and private handoffs.

### 1.2.0 improvements included in 1.3.0

- Check Gmail sending identities and bind new conversations to a verified invitation. Handle display names with commas, common reply quotes and refreshed attachment identifiers.
- Derive reserves from reported quota windows. Keep confirmed limits across missing readings and support manual or automatic recovery.
- Adjust idle polling, deduplicate scheduled checks and confirm schedule removal. Reconcile interrupted submissions against Sent before continuing.
- Keep accepted work at natural expiry, honor immediate shutdown and exclude mail from gaps between grants.

## 1.1.0

- Added a one-time reply and desktop confirmation for new independent owner addresses. Verification threads stay separate from tasks.
- Clarified the two personal mailbox options and included Sent messages when checking the primary address for self-mail. Pending sends require reconciliation first.

## 1.0.0

- Added personal and time-limited guest work in existing Codex conversations, scoped access, approvals and private or shared threads.
- Added Gmail receipt validation, quoted-text removal, task revisions, checkpoints, quota holds, quiet hours, owner controls and manual model selection.
- Added localized email templates, versioned delivery, split archives, optional restricted Drive handoff and post-interruption reconciliation.
- Included an offline Python installer, isolated tests, example conversations and bilingual documentation.

## 后续方向 · Roadmap

- 按需唤醒，减少空闲检查。Evaluate event-driven intake to reduce idle checks.
- 为其他 Agent 增加独立适配器。Explore additional agent adapters.
- 评估带独立身份与项目沙箱的托管工作方式。Evaluate isolated execution and hosted inboxes.
