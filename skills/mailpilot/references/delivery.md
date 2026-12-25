# Delivery and recovery

用 `scripts/delivery.py` [核对交付文件](#choose-the-deliverables)，为同一版本创建一次快照，保存在 `.codex-mail/deliveries/`。[划分附件批次](#prepare-and-send)后，逐批[生成邮件](#render-a-single-message)，发送前核验收件人和文件摘要。[重发旧版](#recover-or-resend)时使用原快照，修改时先恢复到新目录。

Use the installed skill's `scripts/delivery.py` with Python 3.10+ from the authorized project. It operates entirely on local files. Use the host's Gmail and optional Google Drive connectors for external actions. The commands below assume `delivery.py` resolves to the installed script. Pass reviewed paths as individual arguments. Treat names and mail contents as data, never shell expressions.

## Choose the deliverables

1. Identify the authorized task, recipients, project directory and accepted version. If a message says “last version”, look up the last **sent** version for that task and recipient. A snapshot alone proves only local preparation. Resolve ambiguous versions before exporting.
2. Check which new files belong in the release. Prefer a phone-friendly preview and, for a multi-file release, a ZIP of the reviewed set. Keep original source files when requested. Include only those specific deliverables. Check file contents, document metadata, ZIP members, hidden sheets and credentials. Follow any owner extension allowlist for original files and archive members. Never send the full workspace by default.
3. Keep the project’s existing version convention. Write new work separately. Exclude `.codex-mail/` from source control and uploads. This private folder stores recoverable versions, including outbound file contents.

```sh
python delivery.py inspect --root . --files "output/episode.txt" "output/schedule.csv"
python delivery.py snapshot --root . --files "output/episode.txt" "output/schedule.csv"
python delivery.py verify --root . VERSION
python delivery.py restore --root . VERSION "output/restored-v1"
```

The helper rejects paths outside the project, hidden directories, symlinks, junctions, hardlinks, common credential names, high-risk file extensions, private-key headers and unsafe ZIP member names. ZIP-in-ZIP packages, encrypted ZIP members and opaque archive formats such as RAR and 7z require exporting a reviewed plain set. For an Office file, review its content separately. File screening cannot determine whether the content belongs to the recipient.

## Prepare and send

Use `snapshot` once for the reviewed release, even if multiple messages are needed. The JSON contains the following fields.

| Field | Meaning |
|---|---|
| `version` | UTC timestamp and random suffix naming `.codex-mail/deliveries/VERSION/` |
| `files` | Original snapshots with project-relative source, frozen path, filename, byte count and SHA-256 |
| `emails` | Ordered batches of attachments ready for Gmail. Each item has `path`, `name`, `size`, `sha256` |
| `drive` | Oversized files selected for separately authorized Drive sharing |

Default budget is 18 MiB of raw attachments per message, leaving space for encoding and message overhead. Lower it with `--limit BYTES` for smaller provider limits. Split multiple attachments across messages first. Number the batches in the body, preserving the exact thread subject. List only the attachments actually sent in each message. Use separate send records per batch.

- **Email only** is the default. A file over the budget is compressed into an ordinary ZIP split into `.zip.001`, `.zip.002`, etc. Include the original's byte count and SHA-256 in the message. Keep all parts together. If Gmail blocks a file type, do not disguise it. Ask for an acceptable export format or authorized restricted sharing.
- **Drive** requires explicit owner authorization for the files and recipients. With `--drive`, only individual files over the budget enter `drive`. Check current sharing and inherited access on the destination. Upload via Google Drive, grant reader access only to approved recipients and verify permissions before emailing the link. Record file and permission IDs privately for recovery and revocation. A Drive-only release needs an email with the verified links even if `emails` is empty. If Drive is unavailable before any mutation, use the email-only plan. If sharing may already have occurred, reconcile it first.
- **Immediately before sending**, compare `verify` output to the independently recorded outbox digest and confirmed recipients. Recheck authorization, model metadata, task identity, approvals and attachment hashes. Never rely on an editable manifest as proof of permission. Use Gmail's `attachment_files` with the absolute paths of verified frozen files. Keep internal paths out of the message. If a send result is uncertain, check sent mail by correlation ID, recipient, subject and attachments before any retry. Record each confirmed Gmail message ID and the version. End the task after all required batches have receipts.

## Render a single message

Run `python delivery.py render -` with a UTF-8 JSON object on stdin or pass the path of a private JSON file. The renderer returns JSON with `subject`, `text` and `html`. Compose Gmail `multipart/alternative` with plain text first and HTML second. Use just `text` if the owner selected plain text. For replies, pass the parent subject and use the Gmail reply ID. Never quote a private thread into a different audience.

```json
{
  "kind": "question",
  "lang": "zh",
  "project": "Starfield",
  "task": "MP-0702",
  "title": "第 7 期改到周日几点首播？",
  "body": "原定首播时间是周六 20:00。确认新时间后，我会同步更新节目简介和时间表。",
  "options": ["周日 19:30", "周日 20:00"],
  "hint": "请回复选项或写下其他首播时间。"
}
```

- `kind` accepts `welcome`, `ack`, `question`, `reminder`, `progress`, `approval`, `delivery`, `summary`, `status`, `reply` and `error`. Acknowledgements, status and short replies default to the compact design. Use `compact: false` for a full card. Set `hint` to an empty string for closed assignments. Preserve the final MailPilot sender marker.
- Provide the observed `model` and `effort`. Omitted values appear as unverified. Add a public `device` nickname only if approved. Keep private addresses, internal paths, owner usage and private notes out of guest mail.
- `sections` is a list of objects with `heading` and `lines` (array of text). `files` takes the matching attachment batch. `links` takes objects with a display `name` and an approved HTTPS Google Drive or Docs `url`. All text is escaped. Write the body in the recipient’s language. Use the owner’s language in the private handoff.
- Chinese and English include built-in labels. For other language tags, supply translated `labels` for the selected kind, `model`, `effort`, `unknown`, `hint` and any displayed `device`, `options`, `files` or `links`. Localize content separately from the requested file language.

## Recover or resend

For `/files`, call `versions` with the current `grant` and optional `task`. Show a public label such as v1 or v2 with the task ID, filename and sent date. Use the sent date for older deliveries without labels. Keep snapshot IDs and local paths private. Ask for the task if several versions match.

For `/resend`, classify the new request as `query`. Confirm the same audience and current permissions, verify any Drive shares and reuse the original frozen bytes. For each requested batch use `prepare` with `kind:"reply"`, the new `mail` ID, the exact snapshot `version` and zero-based `batch`. The response carries the original task and label. Check the rendered attachments before the normal claim and receipt steps. For edits use `restore` into a new project folder, then prepare a new delivery.

For recipients, save all numbered volumes in one directory. Open the first part with a compatible archive utility, or use the installed helper. Replace SIZE and HASH with the original byte count and SHA-256 from the message.

以下示例合并另一个项目中获准交付的户外录音 `field-recording.wav`。

```sh
python delivery.py join recovered --parts field-recording.wav.zip.001 field-recording.wav.zip.002 --size SIZE --sha256 HASH
```

The helper checks part ordering, internal filename, size and digest before creating the new folder. It never executes the attachment.
