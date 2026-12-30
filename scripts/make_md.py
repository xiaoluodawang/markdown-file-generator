#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按内置模板生成 Markdown 文档（仅用 Python 标准库）。

用法:
    python make_md.py --list
    python make_md.py design --title "支付网关技术方案" --author "后端组" --dir ./docs
    python make_md.py api --title "订单服务接口文档" --toc
"""

import argparse
import datetime
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TPL_DIR = os.path.join(os.path.dirname(HERE), "templates")

META = {
    "readme": ("README", "项目说明：简介、安装、快速开始、配置、目录结构、FAQ"),
    "design": ("技术方案", "背景、目标与非目标、方案对比、架构、数据模型、风险、排期"),
    "api": ("接口文档", "通用约定、鉴权、错误码、接口分组、示例、变更记录"),
    "test-report": ("测试报告", "范围、环境、用例统计、缺陷清单、结论与建议"),
    "adr": ("架构决策记录", "状态、背景、决策、备选方案、后果"),
    "meeting": ("会议纪要", "时间地点、参会人、议题、结论、待办"),
}

ILLEGAL = re.compile(r'[\\/:*?"<>|\r\n\t]')


def list_templates():
    names = sorted(f[:-3] for f in os.listdir(TPL_DIR) if f.endswith(".md"))
    width = max(len(n) for n in names) if names else 0
    print("可用模板：\n")
    for n in names:
        cn, desc = META.get(n, ("", ""))
        print("  %-*s  %s  %s" % (width, n, cn, desc))
    print("\n用法：python make_md.py <模板名> --title \"文档标题\"")


def build_toc(md):
    """在首个一级标题后插入目录，锚点用显式 id，中文标题也能跳。"""
    entries = []
    sec = 0
    new_lines = []
    for line in md.split("\n"):
        m = re.match(r"^(#{2,4})\s+(.*\S)\s*$", line)
        if m:
            lvl = len(m.group(1))
            sec += 1
            entries.append("%s- [%s](#sec-%d)" % ("  " * (lvl - 2), m.group(2), sec))
            new_lines.append('<a id="sec-%d"></a>' % sec)
        new_lines.append(line)
    if not entries:
        return md
    toc = "## 目录\n\n" + "\n".join(entries)
    body = "\n".join(new_lines)
    if body.startswith("# "):
        idx = body.find("\n")
        rest = body[idx + 1 :].lstrip("\n")
        return body[: idx + 1] + "\n" + toc + "\n\n" + rest
    return toc + "\n\n" + body


def render(name, title, author, project, today):
    path = os.path.join(TPL_DIR, name + ".md")
    if not os.path.isfile(path):
        raise SystemExit("没有这个模板：%s（用 --list 看可用模板）" % name)
    with open(path, "r", encoding="utf-8") as f:
        md = f.read()
    md = md.replace("{{title}}", title)
    md = md.replace("{{author}}", author)
    md = md.replace("{{project}}", project)
    md = md.replace("{{date}}", today)
    return md


def main(argv=None):
    ap = argparse.ArgumentParser(description="按模板生成 Markdown 文档")
    ap.add_argument("template", nargs="?", help="模板名，见 --list")
    ap.add_argument("--list", action="store_true", help="列出内置模板")
    ap.add_argument("--title", default="未命名文档", help="文档标题")
    ap.add_argument("--author", default="", help="作者/团队")
    ap.add_argument("--project", default="", help="所属项目")
    ap.add_argument("--date", default="", help="日期，默认今天")
    ap.add_argument("--dir", default=".", help="输出目录，默认当前目录")
    ap.add_argument("-o", "--output", help="输出文件路径（覆盖 --dir 与自动命名）")
    ap.add_argument("--toc", action="store_true", help="生成带锚点的目录")
    ap.add_argument("--stdout", action="store_true", help="打印到标准输出，不写文件")
    args = ap.parse_args(argv)

    if args.list or not args.template:
        list_templates()
        return 0

    today = args.date or datetime.date.today().strftime("%Y-%m-%d")
    md = render(args.template, args.title, args.author, args.project, today)
    if args.toc:
        md = build_toc(md)

    if args.stdout:
        sys.stdout.write(md)
        return 0

    if args.output:
        out = args.output
    else:
        os.makedirs(args.dir, exist_ok=True)
        safe = ILLEGAL.sub("_", args.title).strip() or args.template
        out = os.path.join(args.dir, safe + ".md")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    print("OK  %s -> %s  (%d 字符)" % (args.template, out, len(md)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
