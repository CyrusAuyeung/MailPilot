"""Rebuild the offline gallery from synthetic correspondence using live templates."""

import json
import re
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skills/mailpilot/scripts"))
from delivery import render

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#edf2f5;color:#183846;font:16px/1.55 'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif}
header{background:#112e3d;color:#fff}header>div,main{margin:auto;width:min(100% - 32px,1010px)}
header>div{padding:26px 0;display:flex;align-items:center;justify-content:space-between;gap:24px}
h1{margin:0;font-size:30px;letter-spacing:-1px}h1 span{color:#7be2c5}header p{font-size:13px;color:#d6e7ee;margin:0}
main{padding:22px 0 50px}.tabs{display:flex;gap:9px;margin-bottom:26px}label{flex:1;background:#fff;padding:13px 18px;
border-radius:10px;cursor:pointer;box-shadow:0 2px 4px #0f324709;font-weight:600}label small{font-weight:400;display:block}
label:hover{color:#006348}input{position:absolute;opacity:0;width:1px;height:1px}.scene{display:none}
:checked#personal~.tabs label[for=personal],:checked#guest~.tabs label[for=guest],:checked#group~.tabs label[for=group]{
background:#0b6758;color:#fff}input:focus-visible~.tabs{outline:3px solid #3393c8}
#personal:checked~.personal,#guest:checked~.guest,#group:checked~.group{
display:grid;grid-template-columns:280px minmax(0,1fr);gap:28px;align-items:start}
aside{position:sticky;top:16px}aside p{margin:10px 0;color:#38596b}aside h2{font-size:26px;margin:2px 0 16px;line-height:1.3}
aside b{font-size:13px;color:#06624e;letter-spacing:1px}aside small{color:#516c7c}article{margin:0 0 24px;scroll-margin-top:16px}
article:target .bubble{outline:2px solid #0b6758;outline-offset:3px}.thread{min-width:0}
.steps{display:flex;flex-wrap:wrap;gap:6px;margin:16px 0 0}
a{color:#075a4a;text-underline-offset:3px}.steps a{padding:8px 10px;font-size:14px;line-height:1.5;background:#fff;
border:1px solid #c4d8d4;border-radius:8px;text-decoration:none}.steps a:hover,.steps a:focus-visible{background:#dbefe8}
.private{display:inline-block;color:#075a4a;font-weight:600;border-top:1px solid #bad2d0;
padding:16px 0 6px;margin:4px 0;width:100%;font-size:14px}
.route{font-size:13px;color:#466479;overflow-wrap:anywhere;padding:0 0 8px}.route b{color:#142d40;margin-right:6px}
.incoming{background:#dbefe8;border-radius:16px 16px 4px 16px;padding:16px 21px;margin-left:9%;overflow-wrap:anywhere}
.bubble{overflow:hidden;border-radius:14px;background:white;border:1px solid #d8e1e5}
.bubble table{max-width:none!important}.bubble>table>tbody>tr>td{padding:0!important}.bubble>div{max-width:none!important}
@media(max-width:730px){#personal:checked~.personal,#guest:checked~.guest,#group:checked~.group{grid-template-columns:minmax(0,1fr);gap:18px}
aside{position:static}header>div{display:block;padding:12px 0}label{font-size:13px;padding:10px 5px;text-align:center}
label small{font-size:11px;margin-top:5px}.tabs{gap:5px}h1{font-size:25px}aside h2{font-size:22px;margin-bottom:8px}
aside p{margin:3px 0}header p{font-size:12px}}
@media(max-width:480px){.mp-panel{padding:15px!important}.mp-panel h1{font-size:21px!important}
header>div,main{width:calc(100% - 24px)}label{min-width:0;overflow-wrap:anywhere;font-size:15px}
.steps{margin-top:10px}.steps a{padding:10px 7px}.incoming{margin-left:4%;padding:12px 15px}
.tabs{margin-bottom:16px}.route{font-size:14px}main{padding:14px 0 32px}}
"""


def bubble(scene, message, anchor):
    lang = escape(message.get("lang", scene["lang"]))
    if "sender" in message:
        route = escape(message["sender"]) + " → MailPilot"
        content = f'<div class="incoming" lang="{lang}">{escape(message["body"])}</div>'
    else:
        route = "MailPilot → " + escape(message.get("to", scene["account"]))
        meta = {k: scene[k] for k in ("project", "task", "subject", "lang")}
        msg = render({**meta, "model": "Demo", "effort": "high", **message})
        body = re.search(r"<body[^>]*>(.*)</body>", msg["html"], re.S)[1]
        content = f'<div class="bubble" lang="{lang}">{body}</div>'
    private = '<div class="private">单独发给主人</div>' if message.get("kind") == "summary" else ""
    return (f'<article id="{anchor}">{private}<div class="route">'
            f'<b>{escape(message["time"])}</b> {route}</div>{content}</article>\n')


def build():
    scenes = json.loads((HERE / "conversations.json").read_text(encoding="utf-8"))
    selectors, tabs, main = [], [], []
    for scene in scenes:
        key = escape(scene["id"])
        selectors.append(f'<input type="radio" name="scene" id="{key}"'
                         + (" checked" if key == "guest" else "") + ">")
        tabs.append(f'<label for="{key}">{escape(scene["name"])}'
                    f'<small lang="en">{escape(scene["caption"])}</small></label>')
        steps, messages = [], []
        for index, message in enumerate(scene["messages"], 1):
            anchor = f"{key}-{index}"
            if "jump" in message:
                steps.append(f'<a href="#{anchor}">{escape(message["jump"])}</a>')
            messages.append(bubble(scene, message, anchor))
        main.append(f'<section class="scene {key}"><aside><b>{escape(scene["task"])}</b>'
                    f'<h2>{escape(scene["project"])}</h2><p>{escape(scene["scope"])}</p>'
                    f'<small lang="en">{escape(scene["note"])}</small>'
                    f'<nav class="steps" aria-label="跳到邮件">{"".join(steps)}</nav></aside>'
                    f'<div class="thread">{"".join(messages)}<a href="#scenes">返回示例列表 ↑</a></div></section>')
    page = (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>MailPilot · 邮件示例</title><style>' + CSS + '</style></head>'
        '<body><header><div><h1>Mail<span>Pilot</span></h1>'
        '<p>邮件示例 · 人物、附件与模型均为虚构<br><span lang="en">Fictional email exchanges, files and models</span></p>'
        '</div></header><main id="scenes">' + "".join(selectors) + '<nav class="tabs" aria-label="选择示例">' + "".join(tabs)
        + '</nav>' + "".join(main) + '</main></body></html>\n'
    )
    return "\n".join(line.rstrip() for line in page.splitlines()) + "\n"


if __name__ == "__main__":
    (HERE / "preview.html").write_text(build(), encoding="utf-8", newline="\n")
