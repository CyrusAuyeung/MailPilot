# MailPilot for Codex

[简体中文](README.zh-CN.md) · [Install](docs/installation.md#english) · [User guide](docs/usage.md#english) · [Email previews](examples/preview.html) · [Security](SECURITY.md#security-guidance) · [v1.4.0](docs/release-1.4.0.md)

**Continue an existing Codex project from your inbox.** Invite a trusted collaborator to provide material, revise a deliverable or manage a project for a defined period. They only need email.

Suppose a collaborator replies “Use 2 mm plywood” just before you send a cutting plan. Once MailPilot accepts the correction, it cancels the unsent draft. Codex can revise the plan, verify the files and return the new version in the same email thread.

## Install v1.4.0

Use **Python 3.10+**. For live monitoring you also need the Codex desktop app, a connected Gmail account and scheduling in the project conversation. Keep the computer awake, online and running Codex.

**[Download MailPilot-1.4.0.zip](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip)** · [SHA-256](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip.sha256) · [Release notes](https://github.com/CyrusAuyeung/MailPilot/releases/tag/v1.4.0)

[Verify and extract the ZIP](docs/installation.md#verify-the-zip). Open a terminal in `MailPilot-1.4.0/` or the source checkout, alongside `install.py`.

```sh
python -B install.py install
python -B install.py doctor
```

Both commands work offline. Look for `MailPilot 1.4.0` in the diagnostic output. For an existing managed installation, [stop monitoring and upgrade](docs/installation.md#maintenance) with `python -B install.py update` before running `doctor`.

## Start from the project conversation

Invoke `$mailpilot` in the existing Codex conversation. Restart Codex if the skill list hasn't refreshed. Choose **Quick setup** for mailbox verification, language, scope and quota reserves. Choose **Full setup** to customize approvals, hours, notifications and file delivery. Confirm the recipients, permitted messages and files, and cutoff before starting.

**Personal use**

We recommend [two independent mailboxes](docs/usage.md#personal-email). Connect one Gmail account to Codex and verify a separate mailbox for your replies. Two aliases on one account share a mailbox. For self-mail use the Gmail primary address as both sender and sole recipient.

> $mailpilot Continue this project by email for three hours. Ask questions by email, update me every 30 minutes while working, and send me the final PDF.

**Guest collaboration**

> $mailpilot Invite lin@example.org as an L2 collaborator for four hours to revise this model. Return the PDF and reviewed model ZIP. Use balanced polling and reserve 20% of my quota. Ask me before accepting new work or changing models. Summarize the session here when it closes.

Replace the example address. Reply **above the quote in the invitation thread**. Try `/status` to check progress, `/files` to list delivered versions or `/resend v1` for the first version. See the [first-session walkthrough](docs/usage.md#first-session) for a small end-to-end example.

Owners can enter `$mailpilot /dashboard` privately in the project conversation to see participants, time remaining, pending reviews and quota margins. At expiry MailPilot stops accepting new requests and finishes accepted work by default. To cancel work and revoke access, say “Stop MailPilot for this project immediately.”

| Role | Scope |
|---|---|
| L1 participant | Supply material, answer questions and see authorized progress |
| L2 collaborator | Revise the active brief, request exports and manage their own jobs |
| L3 project lead | Start related work and prioritize project deliverables |
| Owner | Set access, deadlines, models, quota thresholds and delivery rules |

## Runtime and privacy

Codex interprets requests, schedules checks and calls Gmail. Python standard-library helpers validate grants, persist tasks, stage files and track receipts locally. Replies depend on polling intervals and task checkpoints. Google Drive is optional for explicitly approved large files. Model and effort changes require an explicit request and host support. Quotas are shared across the account.

The local database stores contacts, messages and task records in plaintext under `$CODEX_HOME/mailpilot/` or `~/.codex/mailpilot/`. Keep that directory and each project's `.codex-mail/` attachment caches and delivery snapshots out of version control and public sharing. Review the [security guide](SECURITY.md#security-guidance) before inviting collaborators.

Share the [public release page](https://github.com/CyrusAuyeung/MailPilot/releases/latest). The ZIP excludes private state and live test data.

## Explore

[User guide](docs/usage.md#english) · [Architecture](docs/architecture.md) · [Example conversations](examples/conversations.json) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

Open `examples/preview.html` locally to see mobile-sized personal, guest and group messages with fictional data.

[MIT](LICENSE) · Copyright © 2026 Cyrus Auyeung
