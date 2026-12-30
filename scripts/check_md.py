#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Markdown 交付前自检（仅用 Python 标准库）。

检查项：
  1. 一级标题是否只有一个
  2. 标题层级是否跳级（## 直接跳到 ####）
  3. 代码块是否闭合、是否写了语言名
  4. 表格列数与表头是否一致
  5. 是否有残留占位符 {{...}}
  6. 文件编码是否为 UTF-8

用法:
    python check_md.py 文件.md
    python check_md.py docs/*.md          # 批量
    python check_md.py 文件.md --strict   # 把警告也当失败
"""

import argparse
import os
import re
import sys

PLACEHOLDER = re.compile(r"\{\{[^}\n]{0,40}\}\}")


def count_cols(line):
    """数表格一行有几列，转义的竖线 \\| 不算分隔符。"""
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    return len(body.replace("\\|", "\x00").split("|"))


def check(path):
    problems = []   # (级别, 行号, 说明)
    with open(path, "rb") as f:
        raw = f.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return [("ERROR", 0, "不是 UTF-8 编码，请另存为 UTF-8")], 0

    lines = text.split("\n")
    h1 = []
    prev_level = 0
    fence_open = False
    fence_lang_missing = 0
    in_code = False
    table_head = None

    for no, line in enumerate(lines, 1):
        stripped = line.strip()

        # 代码块
        if stripped.startswith("```"):
            if not in_code:
                lang = stripped[3:].strip()
                if not lang:
                    fence_lang_missing += 1
                    problems.append(("WARN", no, "代码块没有语言标签，渲染不会高亮"))
                in_code = True
            else:
                in_code = False
            table_head = None
            continue
        if in_code:
            continue

        # 标题
        m = re.match(r"^(#{1,6})\s+(\S.*)$", line)
        if m:
            level = len(m.group(1))
            if level == 1:
                h1.append((no, m.group(2)))
            if prev_level and level > prev_level + 1:
                problems.append(("ERROR", no, "标题从 H%d 跳到 H%d" % (prev_level, level)))
            prev_level = level
            table_head = None
            continue

        # 表格
        if stripped.startswith("|") and stripped.endswith("|"):
            cols = count_cols(stripped)
            if table_head is None:
                table_head = cols
            else:
                if re.match(r"^\|[\s:|-]+\|$", stripped):
                    if cols != table_head:
                        problems.append(("ERROR", no, "分隔行列数 %d 与表头 %d 不一致" % (cols, table_head)))
                elif cols != table_head:
                    problems.append(("ERROR", no, "表格行列数 %d 与表头 %d 不一致" % (cols, table_head)))
            continue
        table_head = None

        # 占位符
        for hit in PLACEHOLDER.findall(line):
            problems.append(("WARN", no, "残留占位符 %s" % hit))

    if in_code:
        problems.append(("ERROR", len(lines), "代码块没有闭合（反引号数为奇数）"))
    if len(h1) == 0:
        problems.append(("WARN", 0, "没有一级标题，文档缺少标题"))
    elif len(h1) > 1:
        for no, title in h1[1:]:
            problems.append(("ERROR", no, "多出一级标题「%s」，全文只应有一个 H1" % title))

    return problems, len(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Markdown 交付前自检")
    ap.add_argument("files", nargs="+", help="一个或多个 .md 文件")
    ap.add_argument("--strict", action="store_true", help="把 WARN 也视为失败")
    args = ap.parse_args(argv)

    failed = 0
    for path in args.files:
        if not os.path.isfile(path):
            print("SKIP  %s（文件不存在）" % path)
            failed += 1
            continue
        problems, nlines = check(path)
        errors = [p for p in problems if p[0] == "ERROR"]
        warns = [p for p in problems if p[0] == "WARN"]
        bad = bool(errors) or (args.strict and bool(warns))
        print("%s  %s（%d 行，%d 错误，%d 警告）" % ("FAIL" if bad else "PASS", path, nlines, len(errors), len(warns)))
        for level, no, msg in problems:
            loc = ("第 %d 行" % no) if no else "全文"
            print("  %-5s %s：%s" % (level, loc, msg))
        if bad:
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
