# 收到 MailPilot 邀请后怎么用

[English](#english)

**直接回复邀请邮件就能开始。** MailPilot 会把你的请求交给项目主人的 Codex 处理，再用邮件发回结果。你只需要邮箱。

## 第一次回复

1. 看看邀请里写明的任务范围和截止时间。不确定能做什么，就单独回复 `/permissions`。
2. 用收到邀请的地址，在原邮件串里点「回复」。按邀请指定的地址发送。私人邀请只发给指定邮箱，不加抄送或密送。
3. 把要求写在引用上方，说清要改哪里、保留什么、希望收到什么文件。需要时附上相关材料。

## 小岚怎么改首播时间

虚构播客「星野电台」邀请主持人小岚以 L2 协作者身份修改第 7 期的现有稿件。她每次收到回信后再发下一条。

| 小岚的回复 | 收到的结果 |
|---|---|
| 先把现有的节目简介和时间表发给我看看。简介用 TXT，时间表用 CSV。 | v1 的[节目简介](../examples/starfield/episode.txt)和[时间表](../examples/starfield/schedule.csv)，首播时间为周六 20:00 |
| 首播改到周日 19:30。请把简介和时间表一起更新，其他内容照旧。 | v2 的两份附件，首播时间都已更新 |
| `/files` | 已发给她的版本和任务编号 |
| `/resend v1` | 重新收到 v1，可以和 v2 对照 |

## 谁能看到这些内容

你可以查看自己的任务进度和获准分享给你的文件。项目主人能看到你的来信和附件，也能查看任务记录、审批请求和交付结果。群组邮件的收件人能看到彼此的邮箱地址和共享内容。

## 没收到回复怎么办

MailPilot 定时查信。先核对发件地址、邮件串和截止时间。授权期内可单独回复 `/status` 查进度。仍没收到回信，请联系邀请你的人。若已到期，请等对方续期后重新提出请求。

## English

**Reply to the invitation to get started.** MailPilot passes your request to the project owner's Codex and emails the result back to you. All you need is email.

### Your first reply

1. Check the invitation for the scope and deadline. To see what you can do, reply with `/permissions` on its own.
2. Use the address that received the invitation. Reply in the same thread and follow the recipient instructions. For a private invitation, send only to the designated address, without CC or BCC.
3. Write above the quoted text. Say what to change, what to keep and which files you want back. Attach relevant materials if needed.

### How Lin changes a premiere time

Starfield Radio, a fictional podcast, invites its host Lin to revise the existing files for episode 7 as an L2 collaborator. Lin waits for each reply before sending the next message.

| Lin's reply | What comes back |
|---|---|
| Please send the current episode description as a TXT file and the schedule as a CSV. | The original [description](../examples/starfield/episode.txt) and [schedule](../examples/starfield/schedule.csv) in Chinese, both showing Saturday at 20:00 (v1) |
| Move the premiere to Sunday at 19:30. Update both files and keep everything else as it is. | Both files with the new time (v2) |
| `/files` | The versions shared with Lin and their task IDs |
| `/resend v1` | A fresh copy of v1 to compare with v2 |

### Who can see what

You can check your own tasks and access files shared with you. The project owner can see your messages, attachments, task history, approval requests and results. In a group thread, recipients can see each other's email addresses and the content shared with the group.

### Waiting for a reply?

MailPilot checks for mail periodically. Check your sending address, the invitation thread and the deadline. While your invitation is active, send `/status` on its own to check progress. If you still get no reply, contact the person who invited you. If access has expired, send your request again after renewal.
