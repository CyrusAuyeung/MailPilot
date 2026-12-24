# Contributing to MailPilot · 参与开发

[English](#development)

## 本地开发

使用 Python 3.10 或以上版本，在仓库根目录运行下方命令。核心脚本和测试只使用标准库。查看接口和运行离线测试无需连接 Gmail 或开启值守。

```bash
python -B skills/mailpilot/scripts/mailpilot.py schema
python -B -m unittest discover -s tests -v
```

修改安装器时，可用 `python -B -m unittest discover -s tests -p "test_install.py" -v` 单独验证。手动测试命令时，把 `--home` 放在操作名前并指定独立临时目录。使用测试项目和 `example.org` 等虚构地址。

### 提交变更

- 在[架构说明](docs/architecture.md)中找到相应模块。修改权限、收发或任务状态时，覆盖成功、拒绝和中断恢复路径。对外发送失败或结果不明时要保留核对依据。
- 给修复添加能复现问题的测试。测试使用隔离的状态目录、可控时间和合成邮件。不要在自动化测试中联系真实用户、开启定时任务或修改全局安装。
- 命令、默认值和权限发生变化时，同步更新相关 Skill 说明、示例和中英文文档。提交前检查变更清单，排除本地配置、联系人、项目附件、数据库与日志。
- 在 PR 中写明使用场景、行为变化和验证结果。涉及信息泄露或越权时请使用[私密报告流程](SECURITY.md)。

本项目采用 [MIT 许可证](LICENSE)。请仅提交你有权按此许可证提供的代码、文档和样例。

## Development

Use Python 3.10+ from the checkout root. The commands above inspect the local JSON interface and run the offline standard-library tests. To focus on the installer, run `python -B -m unittest discover -s tests -p "test_install.py" -v`. For manual checks, put `--home` before the action and point it at a private temporary directory. Use a disposable project and synthetic addresses such as `example.org`.

### Preparing a change

- Find the relevant module in the [architecture guide](docs/architecture.md). For authorization, mail or task state changes, test success, denial and interruption. Keep uncertain sends available for reconciliation.
- Add a reproducible regression test for fixes. Isolate state, control time and use synthetic messages. Keep tests independent of real users, schedules and globally installed skills.
- Update the relevant skill instructions, examples and both language guides when commands, defaults or permissions change. Exclude local settings, contacts, attachments, databases and logs from the diff.
- Explain the use case, changed behavior and test results in your pull request. For data exposure or authorization issues, follow the [private reporting process](SECURITY.md).

Contribute only code, documentation and examples you may provide under the project's [MIT license](LICENSE).

## 本机构建与复核 · Release checks

在干净的源码目录运行第一条命令生成发布包。第二条命令从源码重建预期字节，复核已有的 ZIP 和校验文件，重跑解压后的测试和安装检查。复核[已发布的 v1.4.0](https://github.com/CyrusAuyeung/MailPilot/releases/tag/v1.4.0) 时，请在独立目录检出 `v1.4.0` 标签，把下载的两个文件放入 `dist/`，直接运行第二条命令。文档和工作流也参与摘要计算。

```sh
python -B tools/package.py
python -B tools/package.py --verify
```

1. 核对 `install.py` 和 `skills/mailpilot/scripts/mailpilot.py` 的版本、更新记录、许可证及双语发布说明。若修改了模板或样例，先运行 `python -B examples/build_previews.py`。
2. 检查 `install.SKILL_FILES` 和 `tools/package.py` 中的 `PUBLIC_FILES`。新增源码、测试或文档时逐个审阅并更新相应清单。清单外文件不会进入 ZIP。发布仓库前另行核对 Git 将提交的文件和历史记录。
3. 构建会筛查邮箱、标识符、个人路径与常见凭据特征。人工复核示例、截图、补丁和其他可识别内容。只发布同一次构建的 `dist/MailPilot-1.4.0.zip` 与 `dist/MailPilot-1.4.0.zip.sha256`。在可信渠道提供校验值。

Run the first command above from a clean checkout to build. The second compares both existing artifacts against the checkout, then repeats the extracted tests and installation checks. To verify the [published v1.4.0 assets](https://github.com/CyrusAuyeung/MailPilot/releases/tag/v1.4.0), check out tag `v1.4.0` in a separate directory, place both downloads in `dist/` and run only the second command. Documentation and workflow changes also affect the digest.

1. Align the installer and CLI versions, changelog, licenses and bilingual release notes. Regenerate the example gallery with `python -B examples/build_previews.py` after template or example changes.
2. Review each new file before including it in `install.SKILL_FILES` or `tools/package.py`'s `PUBLIC_FILES`. Review the Git file list and history separately before publishing a repository.
3. Check examples, screenshots and diffs manually in addition to the automated checks for addresses, identifiers, local paths and credential patterns. Distribute the ZIP and matching SHA-256 file from the same build. Provide the digest over a trusted channel.
