# 安装与升级 MailPilot

[English](#english) · [更新、回滚与卸载](#更新回滚与卸载) · [首次试用](usage.md#首次试用) · [v1.4.0 发布说明](release-1.4.0.md)

## 中文

**只有项目主人需要安装 MailPilot。** 如果你收到了朋友的邀请，请直接查看[如何回复邀请](guest.md)。

安装脚本和本机诊断需要 **Python 3.10 或更高版本**。拿到发布包或源码后，两项操作都可以离线完成。用 `python --version` 检查版本。若系统找不到 `python`，Windows 可用 `py -3`，macOS 和 Linux 可用 `python3`。后续命令沿用同一解释器。

| 当前情况 | 从哪里开始 |
| --- | --- |
| 首次安装，准备下载 v1.4.0 | [校验发布包](#校验发布包) |
| 首次安装，已有源码 | [本地脚本安装](#本地脚本安装) |
| 之前通过 `install.py` 安装 | [更新、回滚与卸载](#更新回滚与卸载) |
| 通过复制、Skills CLI 或 Codex 内置安装器安装 | [其他安装方式](#其他安装方式) |

### 校验发布包

将 [MailPilot-1.4.0.zip](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip) 和 [MailPilot-1.4.0.zip.sha256](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip.sha256) 下载到同一空目录，在该目录打开终端，运行校验命令。

```sh
python -B -c "import hashlib, pathlib; p=pathlib.Path('MailPilot-1.4.0.zip'); print('OK' if hashlib.sha256(p.read_bytes()).hexdigest() == p.with_suffix('.zip.sha256').read_text().split()[0] else 'MISMATCH')"
```

看到 `MISMATCH` 时，重新下载两个文件并校验。看到 `OK` 后再解压，进入包含 `install.py` 的目录。

```sh
python -B -m zipfile -e MailPilot-1.4.0.zip .
cd MailPilot-1.4.0
```

### 本地脚本安装

在源码或解压目录中，首次安装使用以下命令。

```sh
python -B install.py install
python -B install.py doctor
```

检查诊断输出中的 `MailPilot 1.4.0 verified at` 和安装路径。`doctor` 会校验安装清单、技能入口和 Python 源码，在临时目录中运行 `schema` 并用空数据库测试 `dashboard`。诊断不读取私人记录，也不连接 Gmail。

默认安装到 `$CODEX_HOME/skills/mailpilot/`。如果需要使用 [Codex 技能指南](https://learn.chatgpt.com/docs/build-skills)中的 `~/.agents/skills/`，首次安装时改用下面两条命令。**选择一个位置，之后每次管理该副本都沿用相同的 `--dest`。**

```sh
python -B install.py install --dest "~/.agents/skills/mailpilot"
python -B install.py doctor --dest "~/.agents/skills/mailpilot"
```

目标目录必须名为 `mailpilot`，并与源码、私人状态和项目缓存分开。诊断通过后，[在 Codex 中确认](#在-codex-中确认)。

### 安装位置与私人状态

`--dest` 只决定技能装在哪里。`CODEX_HOME` 默认是 `~/.codex`，自定义时请使用绝对路径。

| 内容 | 默认位置 |
| --- | --- |
| 技能和版本快照 | `$CODEX_HOME/skills/mailpilot/` |
| 联系人、偏好、邮件和任务记录 | `$CODEX_HOME/mailpilot/` |
| 附件缓存和交付快照 | 项目根目录下的 `.codex-mail/` |

**升级时保持原有路径。** 若旧配置使用相对路径，请改成指向同一目录的绝对路径。有自定义私人状态目录时，每次调用 `mailpilot.py` 都在操作名前传入 `--home` 和该目录的绝对路径。

**更换账号时分开保存记录。** 更换 Gmail 主账号后，无论是否已有项目，都要使用新的私人状态目录。沿用同一 Gmail 且还未创建项目时，可以重新验证并绑定个人邮箱。已有项目要更换主人，请为新主人使用独立的状态目录。

### 在 Codex 中确认

1. 在目标项目的已有 Codex 桌面对话中输入 `$mailpilot`，选择快速或完整配置。按[使用指南](usage.md)核实 Gmail 主地址、收发权限和当前对话的定时任务权限。需要通过 Google Drive 交付时，再单独授权。
2. 如果找不到技能，重启 Codex 并检查 `doctor` 显示的路径。已安装 Codex CLI 的用户可在源码根目录执行 `python -B skills/mailpilot/scripts/catalog.py discovery`，查看 CLI 找到的路径和启用状态。将 `discovery` 换为 `models` 可查看 CLI 的模型和推理强度，桌面端选项以当前对话为准。
3. 要验证收发邮件，可按[首次试用](usage.md#首次试用)授权收件人、交付内容和截止时间。值守期间保持电脑唤醒、联网和 Codex 运行。

### 更新、回滚与卸载

三项操作均保留偏好、任务记录和项目文件。先完成或取消在途任务，停止值守，核对尚未确认的发件记录，确认临时模型设置已恢复、定时任务已移除。备份重要的私人状态和项目文件。

**升级到 v1.4.0** 时，先[校验并解压发布包](#校验发布包)，或打开新版本的源码目录。在包含新版 `install.py` 的目录中执行以下命令。若原来使用了 `--dest`，两条命令都要加上原参数。

```sh
python -B install.py update
python -B install.py doctor
```

安装器校验文件后替换技能，保留上一个版本的快照。核对版本和安装路径，重启 Codex，在原项目对话中输入 `$mailpilot /dashboard` 查看记录。

**回滚前**先检查目标版本的授权规则。若要回到 1.1，先在桌面要求 MailPilot 立即停止相关项目，核实新版授权已撤销。1.1 仅按发件人识别来信，无法限制为只接收邀请串内的回复。回滚后请按旧版规则重新授权。

| 操作 | 命令 | 结果 |
| --- | --- | --- |
| 回滚 | `python -B install.py rollback` | 从上一个版本的快照恢复程序文件。用 `python -B install.py doctor` 核对版本，然后重启 Codex。 |
| 卸载 | `python -B install.py uninstall` | 删除脚本管理的技能及其回滚快照。 |

若安装器报告本地改动，请另存改动并恢复原文件。遇到未受脚本管理的目录、符号链接或 Windows 联接点，请检查目标路径和原安装方式。若源码文件缺失或多出文件，请将已校验的发布包重新解压到空目录。

### 其他安装方式

手动复制和第三方安装的副本没有 `install.py` 的校验清单。更新和卸载请沿用原安装方式。

- **手动安装**时，复制完整的 `skills/mailpilot/` 到所选技能目录，确认入口为 `mailpilot/SKILL.md`，保留脚本、模板、参考文档和许可证。
- **用 Codex 安装指定版本**时，在对话中请[内置安装器](https://github.com/openai/skills/blob/main/skills/.system/skill-installer/SKILL.md)从标签地址安装。

  > 请使用 $skill-installer 从 https://github.com/CyrusAuyeung/MailPilot/tree/v1.4.0/skills/mailpilot 安装 MailPilot。

- **用 [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) 安装**需要 Node.js。首次运行 `npx` 可能需要联网。根据来源任选一条命令。

  | 来源 | 命令 |
  | --- | --- |
  | 当前源码根目录 | `npx skills add . --skill mailpilot -a codex -g --copy` |
  | GitHub 默认分支 | `npx skills add CyrusAuyeung/MailPilot --skill mailpilot -a codex -g --copy` |

## English

**Only the project owner installs MailPilot.** If a friend invited you, see [how to reply](guest.md#english).

[中文](#中文) · [Maintenance](#maintenance) · [First session](usage.md#first-session) · [v1.4.0 release notes](release-1.4.0.md)

Installation and local diagnostics work offline with **Python 3.10 or later**. Check `python --version`. If needed, replace `python` with `py -3` on Windows or `python3` on macOS and Linux. Use the same interpreter throughout.

| Starting point | Next step |
| --- | --- |
| First installation from a release | [Verify the ZIP](#verify-the-zip) |
| First installation from source | [Offline installation](#offline-installation) |
| Existing copy installed with `install.py` | [Maintenance](#maintenance) |
| Manual copy, Skills CLI or Codex installer | [Alternative methods](#alternative-methods) |

### Verify the ZIP

Download [MailPilot-1.4.0.zip](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip) and [MailPilot-1.4.0.zip.sha256](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip.sha256) into an empty directory. Open a terminal there and verify the archive.

```sh
python -B -c "import hashlib, pathlib; p=pathlib.Path('MailPilot-1.4.0.zip'); print('OK' if hashlib.sha256(p.read_bytes()).hexdigest() == p.with_suffix('.zip.sha256').read_text().split()[0] else 'MISMATCH')"
```

If you see `MISMATCH`, download both files again and retry. Once you see `OK`, extract the archive and enter the directory containing `install.py`.

```sh
python -B -m zipfile -e MailPilot-1.4.0.zip .
cd MailPilot-1.4.0
```

### Offline installation

For a first install, run these commands in the source checkout or the extracted directory.

```sh
python -B install.py install
python -B install.py doctor
```

Look for `MailPilot 1.4.0 verified at` and the expected path. The `doctor` command checks the installation receipt, skill entry point and Python source. It runs `schema` and tests `dashboard` against an empty temporary database without reading private records or connecting to Gmail.

The default target is `$CODEX_HOME/skills/mailpilot/`. To use `~/.agents/skills/` from the [Codex skills guide](https://learn.chatgpt.com/docs/build-skills), use the following commands instead. **Choose one location and keep the same `--dest` for all management commands.**

```sh
python -B install.py install --dest "~/.agents/skills/mailpilot"
python -B install.py doctor --dest "~/.agents/skills/mailpilot"
```

The target directory must be named `mailpilot` and kept separate from the source, private state and project caches. Once diagnostics pass, [confirm in Codex](#confirm-in-codex).

### Installation and private state

`--dest` selects the skill directory. `CODEX_HOME` defaults to `~/.codex`. Supply an absolute path if you set it yourself.

| Contents | Default location |
| --- | --- |
| Skill and rollback snapshot | `$CODEX_HOME/skills/mailpilot/` |
| Contacts, preferences, mail and task records | `$CODEX_HOME/mailpilot/` |
| Attachment caches and delivery snapshots | `.codex-mail/` under each project root |

**Keep your paths when upgrading.** Replace any relative state path with an absolute path to the same directory. For a custom state directory, pass `--home` and its absolute path before the action in every `mailpilot.py` call.

**Changing your primary Gmail account** requires a new state directory even before creating projects. With the same Gmail account, you can verify a new personal address before creating projects. Once projects exist, use a separate state directory for a new owner.

### Confirm in Codex

1. Enter `$mailpilot` in the existing project conversation on Codex desktop. Choose quick or full setup. Follow the [user guide](usage.md#english) to check the Gmail primary address, read and send access, and scheduling in this conversation. Authorize Google Drive separately if you need link delivery.
2. If the skill is missing, restart Codex and check the path reported by `doctor`. With Codex CLI installed, run `python -B skills/mailpilot/scripts/catalog.py discovery` from the source directory to see the path and enabled state in the CLI. Replace `discovery` with `models` to list CLI models and reasoning levels. Desktop choices can differ.
3. To test live mail, authorize the recipient, deliverables and cutoff in a [first session](usage.md#first-session). Keep Codex running and the computer awake and online.

### Maintenance

Updates, rollback and removal preserve preferences, task records and project files. Finish or cancel active work, stop monitoring and check any uncertain sends. Confirm model restoration and schedule removal. Back up important state and project files.

**Upgrade to v1.4.0** from the [verified, extracted release](#verify-the-zip) or the new source directory. Run both commands alongside the new `install.py`. If you used `--dest`, append the original option to both commands.

```sh
python -B install.py update
python -B install.py doctor
```

The installer verifies the replacement and saves one snapshot of the previous version. Check the version and path, restart Codex and use `$mailpilot /dashboard` in the original conversation to review your records.

**Before rolling back**, check how the older version handles access. To return to 1.1, first request an immediate stop for each affected project on the desktop and confirm revocation of newer permissions. Version 1.1 routes by sender and cannot enforce invitation-only threads. Reauthorize participants under the older rules after rollback.

| Action | Command | Result |
| --- | --- | --- |
| Roll back | `python -B install.py rollback` | Restore program files from the previous snapshot. Verify the version with `python -B install.py doctor` and restart Codex. |
| Remove | `python -B install.py uninstall` | Remove the managed skill and rollback snapshot. |

If the installer reports local changes, save them separately and restore the original files. For an unmanaged folder, symlink or Windows junction, check the destination and original installation method. For missing or extra source files, extract the verified archive into a fresh directory.

### Alternative methods

Manual copies and third-party tools lack the receipt used by `install.py`. Keep using the original method for updates and removal.

- **Manual copy.** Copy the complete `skills/mailpilot/` folder into your skills directory. Keep the entry point at `mailpilot/SKILL.md` and include scripts, templates, references and the license.
- **Codex installer.** Ask the [built-in installer](https://github.com/openai/skills/blob/main/skills/.system/skill-installer/SKILL.md) to install the tagged release.

  > Use $skill-installer to install MailPilot from https://github.com/CyrusAuyeung/MailPilot/tree/v1.4.0/skills/mailpilot

- **[Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)** requires Node.js. The first `npx` download may require internet access. Choose one source.

  | Source | Command |
  | --- | --- |
  | Current checkout | `npx skills add . --skill mailpilot -a codex -g --copy` |
  | GitHub default branch | `npx skills add CyrusAuyeung/MailPilot --skill mailpilot -a codex -g --copy` |
