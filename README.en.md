# MailPilot for Codex

[![Tests](https://github.com/CyrusAuyeung/MailPilot/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/CyrusAuyeung/MailPilot/actions/workflows/tests.yml)
[简体中文](README.md) · [Invite a friend](#invite-a-friend) · [I received an invitation](docs/guest.md#english) · [Installation](docs/installation.md#english) · [Contributing](CONTRIBUTING.md#development)

**Invite a friend to collaborate on a Codex project by email, without signing in to your account.**

MailPilot is a Codex skill for working with people you trust. You choose who to invite, which files they can revise and when access ends. Friends reply from their own inbox to request edits, check progress and retrieve previous versions.

You keep control of your account and devices. The invitation gives your friend no access to browse your personal chat history.

## Rescheduling a podcast

Imagine you produce a podcast called Starfield Radio. Lin, the host, needs to move the premiere. You give her 30 minutes to review and update two files for episode 7.

| Lin replies in the invitation thread | What comes back |
| --- | --- |
| Send me the current episode description and schedule. | The original [description](examples/starfield/episode.txt) and [schedule](examples/starfield/schedule.csv), both showing Saturday at 20:00 (v1) |
| Move the premiere to Sunday at 19:30. Update both files and keep everything else. | A new `episode.txt` and `schedule.csv` with the same new time |
| `/files` | Versions v1 and v2 with their task IDs |
| `/resend v1` | The originals showing Saturday at 20:00. Version v2 remains available. |

If Lin adds “Please write the script for episode 8,” MailPilot asks for your approval because the new task goes beyond the invitation.

Try the [first session walkthrough](docs/usage.md#first-session). To see the full exchange offline, [download the source](https://github.com/CyrusAuyeung/MailPilot/archive/refs/heads/main.zip), extract it and open [examples/preview.html](examples/preview.html) in a browser.

## What your friend can see

| In your friend’s inbox | Under your control in Codex |
| --- | --- |
| Project name, scope, deadline, replies and attachments sent to them | Project conversations, other projects, contacts and account usage |
| Their task progress, authorized work history and file versions | Access, approvals, delivery reviews and when to stop |

Email footers show the model, reasoning effort and any device label you set. Guests get separate threads by default. In a group thread, participants see one another’s addresses and shared content.

**Start with a separate conversation and only the files you want to share.** Codex uses the selected conversation as context. If it contains private notes, ask to review deliveries before they go out. See [chat history and email privacy](SECURITY.md#chat-history-and-email-privacy).

## Install v1.4.0

**Only the project owner installs MailPilot.** Use Python 3.10 or later, connect Gmail to the Codex desktop app and confirm that scheduling is available in your project conversation. Keep the computer awake, online and running Codex during the session. Your friend only needs email.

**For a first installation**, send this request to Codex.

```text
Use $skill-installer to install MailPilot from https://github.com/CyrusAuyeung/MailPilot/tree/v1.4.0/skills/mailpilot
```

**For offline installation and rollback**, download [MailPilot-1.4.0.zip](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip) and its [SHA-256 checksum](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip.sha256). [Verify and extract the ZIP](docs/installation.md#verify-the-zip), then run these commands in the directory containing `install.py`.

```sh
python -B install.py install
python -B install.py doctor
```

If you installed an earlier version with this script, stop monitoring, follow the [upgrade guide](docs/installation.md#maintenance) to run `update`, then run `doctor`. Your settings and history stay in their original directory.

## Invite a friend

1. Copy the [description](examples/starfield/episode.txt) and [schedule](examples/starfield/schedule.csv) into a new project. Restart Codex and open the project conversation.
2. Enter `$mailpilot`. **Quick setup** covers addresses, timing, scope and quota reserves. Choose **Full setup** for per-request approvals or delivery reviews.
3. Replace the example address below with the one your friend will use. Send the prompt to Codex and check the recipient, permitted content and deadline before confirming.

```text
$mailpilot Invite Lin at lin@example.org as an L2 collaborator for 30 minutes.
Send one invitation without attachments. Reply only in that thread.
Allow delivery, revision and resending of episode.txt and schedule.csv for this episode.
Ask me on the desktop before accepting new tasks or changing models.
```

Ask your friend to **reply to the invitation above the quoted text**. You can share this [short guide for guests](docs/guest.md#english).

### Choose a role

| Role | Example at Starfield Radio |
| --- | --- |
| L1 participant | Supply guest details, flag a scheduling error or check progress |
| L2 collaborator | Revise the current episode, request exports and manage their own tasks |
| L3 project lead | Start related work within scope, such as outlining the next episode |
| Owner | Set access, reviews, quota reserves and deadlines, or end the session |

Use `$mailpilot /dashboard` privately on the desktop to see participants, pending reviews and time remaining. At expiry, MailPilot stops accepting new requests and finishes accepted work by default. To revoke access and stop work early, say “Stop MailPilot for this project immediately.”

## Personal use

To switch threads, inspect results and approve work from your phone, use [Codex remote access](https://openai.com/index/work-with-codex-from-anywhere/). If you prefer to keep requests and files in your inbox, try [MailPilot’s personal mode](docs/usage.md#personal-email).

## Runtime and local data

Codex checks Gmail on a schedule, interprets replies and works on the project. Local Python helpers validate access, preserve file versions and record deliveries. Response times depend on check intervals and task progress. Google Drive delivery for large files requires separate permission.

Contacts, mail and tasks are stored in plaintext under `$CODEX_HOME/mailpilot/` or `~/.codex/mailpilot/`. Each project’s `.codex-mail/` holds attachment caches and delivery snapshots. Exclude these directories from Git and public sharing.

[Commands](docs/usage.md#commands) · [Troubleshooting](docs/usage.md#troubleshooting) · [Security](SECURITY.md#security-guidance) · [Architecture](docs/architecture.md#architecture)

## Contribute

Help test different mail clients, improve translations or fix a bug. Use fictional data when reporting steps and expected behavior in [Issues](https://github.com/CyrusAuyeung/MailPilot/issues). Please [report security problems privately](SECURITY.md#incident-response-and-reporting).

Run the offline test suite from the repository root with the Python standard library.

```sh
python -B -m unittest discover -s tests
```

[Contributing](CONTRIBUTING.md#development) · [Changelog](CHANGELOG.md#english) · [Release notes](docs/release-1.4.0.md#english) · [MIT license](LICENSE) · © 2026 Cyrus Auyeung
