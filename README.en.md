# MailPilot for Codex

[![Tests](https://github.com/CyrusAuyeung/MailPilot/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/CyrusAuyeung/MailPilot/actions/workflows/tests.yml)
[简体中文](README.md) · [Installation](docs/installation.md#english) · [User guide](docs/usage.md#english) · [Contributing](CONTRIBUTING.md#development) · [Changelog](CHANGELOG.md#english)

**MailPilot is a Codex skill that lets you continue a project by email.** Check progress, send corrections and receive files from your phone. You can also invite someone you trust for a limited time. They only need an email account. You choose their permissions in the Codex desktop app.

## Rescheduling a podcast

Lin hosts the fictional podcast Starfield Radio. The [episode description](examples/starfield/episode.txt) and [schedule](examples/starfield/schedule.csv) for episode 7 both say Saturday at 20:00. Here’s how Lin changes the premiere and retrieves the original files.

| Lin replies in the invitation thread | What comes back |
| --- | --- |
| Move the premiere to Sunday at 19:30. Update both files and keep everything else. | A new `episode.txt` and `schedule.csv` with the same new time |
| `/files` | Versions v1 and v2 with their task IDs |
| `/resend v1` | The originals showing Saturday at 20:00. Version v2 remains available. |

To see the emails offline, [download the source](https://github.com/CyrusAuyeung/MailPilot/archive/refs/heads/main.zip), extract it and open [examples/preview.html](examples/preview.html) in a browser. The three fictional threads cover personal birding notes, the podcast revision and a group game night.

## Install v1.4.0

Use **Python 3.10 or later**. For scheduled mail checks, connect Gmail to the Codex desktop app and confirm that scheduling is available in your project conversation. Keep the computer awake, online and running Codex during the session.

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

## Start a session

Restart Codex, open the existing project conversation and enter `$mailpilot`. **Quick setup** covers addresses, timing, scope and quota reserves. Choose **Full setup** to customize reviews, models and working hours.

### Work from your phone

[Two independent mailboxes](docs/usage.md#personal-email) work best. Connect Gmail to Codex and reply from a second verified mailbox. Two aliases on the same Google account share a mailbox.

> $mailpilot Start a 30-minute personal session. Send a welcome message without attachments to my verified address. Reply only in that thread. Return the description as TXT and the schedule as CSV for this episode. Summarize here when done.

**Reply above the quoted text in the welcome thread.** The [first session walkthrough](docs/usage.md#first-session) starts with an empty project, creates the two files, moves the premiere and retrieves the originals.

### Invite a collaborator

Copy the two podcast files into a new project. Replace the example address with the one your guest will use to reply. In that project conversation, send this request.

> $mailpilot Invite Lin at lin@example.org as an L2 collaborator for 30 minutes. Send one invitation without attachments. Allow revisions, delivery and resends of episode.txt and schedule.csv for this episode only. Keep all replies in the invitation thread. Ask me on the desktop before accepting new work or changing models.

| Role | Example at Starfield Radio |
| --- | --- |
| L1 participant | Supply guest details, flag a scheduling error or check progress |
| L2 collaborator | Revise the current episode, request exports and manage their own tasks |
| L3 project lead | Start related work within scope, such as outlining the next episode |
| Owner | Set access, reviews, quota reserves and deadlines, or end the session |

Use `$mailpilot /dashboard` privately on the desktop to see participants, pending reviews and time remaining. At expiry, MailPilot stops accepting new requests and finishes accepted work by default. To revoke access and stop work early, say “Stop MailPilot for this project immediately.”

## Runtime and privacy

Codex checks Gmail on a schedule, interprets replies and works on the project. Local Python helpers validate access, preserve file versions and record deliveries. Response times depend on check intervals and task progress. Google Drive delivery for large files requires separate permission.

Contacts, mail and tasks are stored in plaintext under `$CODEX_HOME/mailpilot/` or `~/.codex/mailpilot/`. Each project’s `.codex-mail/` holds attachment caches and delivery snapshots. Exclude these directories from Git and public sharing.

[Commands](docs/usage.md#commands) · [Troubleshooting](docs/usage.md#troubleshooting) · [Security](SECURITY.md#security-guidance) · [Architecture](docs/architecture.md#architecture)

## Contribute

Help test different mail clients, improve translations or fix a bug. Use fictional data when reporting steps and expected behavior in [Issues](https://github.com/CyrusAuyeung/MailPilot/issues). Please [report security problems privately](SECURITY.md#incident-response-and-reporting).

Run the offline test suite from the repository root with the Python standard library.

```sh
python -B -m unittest discover -s tests
```

[Contributing](CONTRIBUTING.md#development) · [Release notes](docs/release-1.4.0.md#english) · [MIT license](LICENSE) · © 2026 Cyrus Auyeung
