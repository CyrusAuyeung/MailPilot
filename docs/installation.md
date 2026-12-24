# 安装 MailPilot · Install MailPilot

[English](#english) · [首次试用](usage.md#首次试用) · [v1.4.0 发布说明](release-1.4.0.md)

## 中文

安装和本机诊断只需 Python 3.10 或以上版本，均可离线完成。运行 `python --version` 检查版本。若终端找不到 `python`，在 Windows 上试用 `py -3`，在 macOS 或 Linux 上试用 `python3`，后续命令沿用同一解释器。

### 校验发布包

已有源码的用户可以直接进入[本地脚本安装](#本地脚本安装)。下载 [MailPilot-1.4.0.zip](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip) 和 [MailPilot-1.4.0.zip.sha256](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip.sha256)，放进同一空目录并在此打开终端。

```sh
python -B -c "import hashlib, pathlib; print(hashlib.sha256(pathlib.Path('MailPilot-1.4.0.zip').read_bytes()).hexdigest())"
```

将输出与校验文件开头的 64 个十六进制字符逐字比较。若不同，停止安装并重新获取文件。校验通过后解压，进入包含 `install.py` 的目录。

```sh
python -B -m zipfile -e MailPilot-1.4.0.zip .
cd MailPilot-1.4.0
```

### 本地脚本安装

首次安装请执行下列两条命令。已有脚本管理的安装请转到[更新、回滚与卸载](#更新回滚与卸载)。

```bash
python -B install.py install
python -B install.py doctor
```

本安装器默认写入 `$CODEX_HOME/skills/mailpilot`。未设置 `CODEX_HOME` 时使用 `~/.codex/skills/mailpilot`。若要使用 [Codex 技能文档](https://learn.chatgpt.com/docs/build-skills)列出的用户目录 `~/.agents/skills/`，请改用下方命令。选择一个位置即可，后续管理命令请沿用同一个 `--dest`。目标目录名必须为 `mailpilot`，并与源码、私人状态目录和项目缓存分开。

```bash
python -B install.py install --dest "~/.agents/skills/mailpilot"
python -B install.py doctor --dest "~/.agents/skills/mailpilot"
```

`doctor` 校验安装清单、技能入口和 Python 源码，再用独立的临时目录运行已安装的 `schema` 和空状态库 `dashboard`。确认版本为 `1.4.0`，路径为所选位置。诊断不会读取你的邮件记录、连接邮箱或启动值守。

### 安装位置与私人状态

- `--dest` 只指定技能安装位置。设置 `CODEX_HOME` 时使用绝对路径，默认安装目录和私人状态目录分别为其下的 `skills/mailpilot/` 和 `mailpilot/`。
- 运行技能时，可为另一个身份指定独立的私人状态目录。将其绝对路径作为 `mailpilot.py` 的 `--home` 参数放在操作名前，每次沿用相同路径。请勿将状态保存在技能目录中。
- 更换 Gmail 主账号时，即使还没有项目，也要使用新的状态目录。同一 Gmail 尚未建立项目时，可以核验并绑定新的个人邮箱。已有项目要更换主人时，需使用独立状态目录。

### 在 Codex 中确认

1. 在目标项目的已有 Codex 桌面对话中输入 `$mailpilot`，选择快速或完整配置。按[使用指南](usage.md)核实 Gmail 主地址、读写权限和当前对话的定时任务权限。仅在需要且获准通过云盘交付时连接 Google Drive。
2. 若找不到技能，重启 Codex 并核对 `doctor` 显示的路径。若已安装 Codex CLI，可从解压目录运行 `python -B skills/mailpilot/scripts/catalog.py discovery` 查看 CLI 发现的路径与启用状态。将 `discovery` 换成 `models` 可查看 CLI 的模型和推理强度。桌面端以实际会话为准。
3. 需要验证真实收发时，按[首次试用](usage.md#首次试用)明确授权收件人和测试内容。保持电脑唤醒、联网并运行 Codex。

### 更新、回滚与卸载

先完成或取消在途工作，停止值守，核对发件记录，确认临时模型已恢复、定时任务已移除。备份重要状态和项目文件。更新请在新版本根目录执行 `update`，然后运行 `python -B install.py doctor` 并重启 Codex。以下操作按需选择。

**回滚至 1.1 前请撤销新版授权。** 在桌面要求 MailPilot 立即停止相关项目，确认授权已撤销、模型已恢复、定时任务已移除。旧版只按发件人筛选，无法执行新版的邀请串限制。回滚后请按旧版能力重新授权。

| 命令 | 行为 |
| --- | --- |
| `python -B install.py update` | 校验新文件后替换已安装版本，保留上一个版本的快照 |
| `python -B install.py rollback` | 有快照时恢复上一版程序文件。用 `doctor` 核对恢复后的版本 |
| `python -B install.py uninstall` | 卸载脚本管理的技能及版本快照 |

这三项操作均保留用户偏好、任务记录和项目文件。回滚仅恢复技能文件。若安装脚本报告本地改动，请先另存改动并恢复原文件。若报告来源不明的同名目录、符号链接或 Windows 联接点，请检查安装位置和原安装方式。若提示源文件缺失或多余，请重新解压已校验的发行包。勿将个人文件加入 `skills/mailpilot/`。

### 其他安装方式

任选一种方式，使用对应工具管理后续更新和卸载。手动或第三方安装的副本没有本地脚本的校验清单。

- **手动安装时**，复制整个 `skills/mailpilot/` 到所选技能目录，确保最终结构为 `mailpilot/SKILL.md`，保留脚本、模板、参考文档与许可证。
- 已安装 Node.js 时，可参考 [Skills CLI 文档](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)从当前源码目录安装。首次使用 npx 时可能需要联网。

  ```bash
  npx skills add . --skill mailpilot -a codex -g --copy
  ```

- **从 GitHub 安装**。可在 Codex 中使用[内置安装器](https://github.com/openai/skills/blob/main/skills/.system/skill-installer/SKILL.md)指定版本，也可以用下面的 Skills CLI 命令安装默认分支的版本。

  > 请使用 $skill-installer 从 https://github.com/CyrusAuyeung/MailPilot/tree/v1.4.0/skills/mailpilot 安装 MailPilot。

  ```bash
  npx skills add CyrusAuyeung/MailPilot --skill mailpilot -a codex -g --copy
  ```

## English

[中文](#中文) · [First session](usage.md#first-session) · [v1.4.0 release notes](release-1.4.0.md)

Installation and local diagnostics work offline with Python 3.10+. Check `python --version`. Substitute `python3` on macOS or Linux, or `py -3` on Windows, as needed. Use the same interpreter throughout.

### Verify the ZIP

With a source checkout skip to [offline installation](#offline-installation). Otherwise download [MailPilot-1.4.0.zip](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip) and [MailPilot-1.4.0.zip.sha256](https://github.com/CyrusAuyeung/MailPilot/releases/download/v1.4.0/MailPilot-1.4.0.zip.sha256). Place both in an empty directory and open a terminal there.

```sh
python -B -c "import hashlib, pathlib; print(hashlib.sha256(pathlib.Path('MailPilot-1.4.0.zip').read_bytes()).hexdigest())"
```

Compare the output with the first 64 characters of the checksum file. If they differ, stop and obtain fresh copies. Once they match, extract the archive and enter the directory containing `install.py`.

```sh
python -B -m zipfile -e MailPilot-1.4.0.zip .
cd MailPilot-1.4.0
```

### Offline installation

For a first installation, run the following commands. For an existing managed copy, see [maintenance](#maintenance).

```sh
python -B install.py install
python -B install.py doctor
```

The installer targets `$CODEX_HOME/skills/mailpilot`, falling back to `~/.codex/skills/mailpilot`. To use the user directory `~/.agents/skills/` listed in the [Codex skills guide](https://learn.chatgpt.com/docs/build-skills), use the commands below. Choose one location and keep the same `--dest` for every command. It must be named `mailpilot` and separate from the source package, private state and project caches.

```sh
python -B install.py install --dest "~/.agents/skills/mailpilot"
python -B install.py doctor --dest "~/.agents/skills/mailpilot"
```

`doctor` checks the installation receipt, skill entry point and Python source, then exercises the installed `schema` and `dashboard` in a temporary directory with an empty database. Check that it reports version `1.4.0` and the intended location. It leaves your mail history, Gmail and schedules untouched.

### Installation and private state

- `--dest` selects only the skill location. If set, `CODEX_HOME` must be an absolute path. The default installation and private state locations under it are `skills/mailpilot/` and `mailpilot/`, respectively.
- For another identity, choose a separate private state directory. Supply its absolute path with `--home` before the action in each `mailpilot.py` call. Store state outside the skill.
- A different primary Gmail account needs a new state directory even before any projects exist. With the same Gmail account, you can verify and enroll a new personal address before creating projects. Once projects exist, changing owners requires a separate state directory.

### Confirm in Codex

1. In the existing project conversation on Codex desktop, invoke `$mailpilot`. Choose quick or full setup. Follow the [user guide](usage.md#english) to verify the primary Gmail identity, read and send access, and scheduling in this conversation. Google Drive is optional for approved link delivery.
2. If the skill is missing, restart Codex and check the installation path printed by `doctor`. With Codex CLI installed, optionally run `python -B skills/mailpilot/scripts/catalog.py discovery` from the extracted directory to see the CLI's discovered path and enabled state. Replace `discovery` with `models` for the CLI model catalog. Desktop options can differ.
3. To test live email, authorize the specific recipient and content in a [first session](usage.md#first-session). Keep the computer awake, online and running Codex.

### Maintenance

Finish or cancel active work, stop monitoring, reconcile uncertain sends and confirm that temporary model changes were restored and schedules removed. Back up important state and project files. For an upgrade run `update` from the new package, then `python -B install.py doctor` and restart Codex. Choose each command as needed.

**Before returning to 1.1, revoke newer grants.** Stop each affected project on the desktop. Verify revocation, model restoration and schedule removal. Version 1.1 uses sender-based routing and cannot enforce invitation-only access. Reauthorize participants under the older rules after rollback.

| Command | Effect |
| --- | --- |
| `python -B install.py update` | Verify the replacement and retain one snapshot of the previous package. |
| `python -B install.py rollback` | Restore program files from the snapshot if available. Check the restored version with `doctor`. |
| `python -B install.py uninstall` | Remove the managed package and its rollback snapshot. |

All three commands preserve preferences, task records and project files. Rollback restores only program files. Save local changes separately and restore the original installation before updating. If the installer reports an unmanaged folder, symlink or Windows junction, check the target and original install method. For missing or extra source files, extract a fresh copy from the verified ZIP. Keep personal files outside `skills/mailpilot/`.

### Alternative methods

Choose one method and use the same tool for removal and updates. External installers and manual copies have their own lifecycle and lack the local installer's checksum receipt.

- For **manual installation**, copy the complete `skills/mailpilot/` folder into your skill directory so that the entry point is `mailpilot/SKILL.md`. Include scripts, templates, references and the license.
- To use the [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) with Node.js, run `npx skills add . --skill mailpilot -a codex -g --copy` from this checkout. The initial npx download may require internet access.
- **Install from GitHub**. Use `npx skills add CyrusAuyeung/MailPilot --skill mailpilot -a codex -g --copy` for the default branch. To select the tagged release, ask the [Codex installer](https://github.com/openai/skills/blob/main/skills/.system/skill-installer/SKILL.md) in chat.

  > Use $skill-installer to install MailPilot from https://github.com/CyrusAuyeung/MailPilot/tree/v1.4.0/skills/mailpilot
