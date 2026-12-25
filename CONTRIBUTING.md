# 参与 MailPilot 开发

[项目首页](README.md) · [架构与数据流](docs/architecture.md) · [安全问题报告](SECURITY.md#私密报告安全问题) · [English](#development)

## 从哪里开始

| 你想做的事 | 推荐入口 |
| --- | --- |
| 反馈安装问题 | 说明操作系统、Python 版本、MailPilot 版本、安装方式和出错步骤。附上去掉个人路径的错误信息。 |
| 改进使用体验 | 对照[使用指南](docs/usage.md)和[邮件示例](examples/conversations.json)，指出哪一步让你犹豫，给出更清楚的写法。 |
| 修改收信、权限或交付逻辑 | 先看[一封邮件如何变成任务](docs/architecture.md#一封邮件如何变成任务)，再从下表选择测试。 |
| 修复缺陷 | 用虚构数据写一个能重现问题的测试，再修改代码并确认测试通过。 |

普通问题可以提交到 [Issues](https://github.com/CyrusAuyeung/MailPilot/issues)。涉及越权、误发或私人信息泄露时，请按[私密报告流程](SECURITY.md#私密报告安全问题)联系维护者。

## 本地开发

使用 Python 3.10 或更高版本，在仓库根目录运行以下命令。脚本和测试使用 Python 标准库，离线即可完成。

```sh
python -B skills/mailpilot/scripts/mailpilot.py schema
python -B -m unittest discover -s tests -v
```

第一条命令列出可用操作、参数和默认设置。第二条运行全部测试。只检查一个模块时，可替换下面的文件名。

```sh
python -B -m unittest discover -s tests -p "test_install.py" -v
```

| 改动范围 | 优先运行的测试 |
| --- | --- |
| 安装、回滚、状态目录隔离 | `test_install.py`、`test_isolation.py` |
| 邮箱验证、来信解析、附件 | `test_personal.py`、`test_inbound.py` |
| 任务、权限、到期、额度与恢复 | `test_pilot.py`、`test_operations.py` |
| 模型切换、恢复与本机可用模型 | `test_models.py`、`test_catalog.py` |
| 交付、邮件模板和发布包 | `test_delivery.py`、`test_render_v13.py`、`test_package.py` |

### 设计测试

用独立临时目录、可控时钟和 `example.org` 等示例域名构造测试。手动调用会读写状态的命令时，在操作名前传入 `--home` 和独立目录的绝对路径。自动化测试应与真实邮箱、定时任务和日常技能安装隔离。

以虚构播客「星野电台」为例，L2 协作者小岚要求将第 7 期《风从耳边过》的首播时间从周六 20:00 改到周日 19:30。可以围绕这份已有的节目单设计三项测试。

1. 修改获准后，取消旧版尚未发送的批次。新版 `episode.txt` 和 `schedule.csv` 都应显示周日 19:30。
2. 小岚要求为下一期新建任务时，先等待项目主人审批。
3. 如果发送后、登记回执前进程中断，重启后应先核对已发送副本，并且只登记一次交付。

### 提交变更

在拉取请求中写清使用场景、原有行为、修改后的结果和验证步骤。调整命令、默认值或权限时，同步更新[技能说明](skills/mailpilot/SKILL.md)、示例和中英文文档。修改模板或示例后运行 `python -B examples/build_previews.py`，在浏览器中打开 `examples/preview.html` 核对效果。

提交前用 `git status --short` 和 `git diff --cached` 检查文件，排除个人配置、联系人、邮件、附件、数据库和日志。请只提交你有权按 [MIT 许可证](LICENSE)提供的内容。

## 本机构建与复核 · Release checks

**构建当前源码**时，先核对安装器和命令行程序的版本、更新记录、发布说明和两份许可证。新增文件时，检查 [install.py](install.py) 的 `SKILL_FILES` 和 [tools/package.py](tools/package.py) 的 `PUBLIC_FILES`，将需要分发的文件加入对应清单。

```sh
python -B tools/package.py
```

构建过程检查隐私标记、文档链接和邮件预览，在临时目录解压并运行测试、安装和卸载。通过后，脚本在 `dist/` 生成 ZIP 和同名的 `.sha256` 文件。发布前还需审阅样例、截图、补丁及 Git 历史，确认没有私人资料。将同一次构建的两个文件一起发布。

**复核已发布版本**时，在单独目录检出对应标签，从[发布页](https://github.com/CyrusAuyeung/MailPilot/releases/tag/v1.4.0)下载 ZIP 和校验文件，放入该目录下的 `dist/`。例如，复核 1.4.0 要检出 `v1.4.0`。文档和工作流也会改变 ZIP 摘要。

```sh
python -B tools/package.py --verify
```

`--verify` 将已有文件与当前源码重建的内容逐字节比对，再次运行解压后的测试和安装检查。直接执行这条命令即可保留下载的原始文件。

## Development

Use Python 3.10+ from the repository root. The CLI and offline tests use the standard library.

```sh
python -B skills/mailpilot/scripts/mailpilot.py schema
python -B -m unittest discover -s tests -v
```

The first command lists actions, arguments and defaults. To run one suite, add `-p "test_install.py"` to the test command. For manual checks that access state, put `--home` and an absolute temporary path before the action. Use a disposable project, controlled time and synthetic messages from reserved domains such as `example.org`.

### Preparing a change

- Use the [architecture guide](docs/architecture.md#architecture) to locate the responsible module. Reproduce a defect with a failing test. Cover successful operations, denied requests and recovery from interruption. Keep automated tests isolated from real mail, schedules and installed skills.
- Update skill instructions, examples and both language guides when changing commands, permissions or defaults. Run `python -B examples/build_previews.py` after changing templates or examples and inspect the output locally.
- Review the staged diff for private data. Explain the use case, observable change and test results in your pull request. Use [Issues](https://github.com/CyrusAuyeung/MailPilot/issues) for ordinary bugs and the [private reporting process](SECURITY.md#incident-response-and-reporting) for security issues. Contribute only material you may provide under the [MIT license](LICENSE).

### Build and verify

Check the installer and CLI versions, release notes, changelog and licenses. Review new files before adding them to `SKILL_FILES` in [install.py](install.py) or `PUBLIC_FILES` in [tools/package.py](tools/package.py). Run `python -B tools/package.py` to build. Review the examples, screenshots, diff and Git history for personal information. Publish the ZIP and SHA-256 file together.

To verify existing downloads, check out the matching tag in a separate directory, place both release assets in `dist/` and run `python -B tools/package.py --verify` directly. It compares the files against the checkout and repeats the tests and installation checks from the extracted ZIP. Documentation and workflow files also affect the digest.
