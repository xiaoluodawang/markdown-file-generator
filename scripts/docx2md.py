#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""docx -> markdown 转换器（仅用 Python 标准库，无需 pip 安装任何依赖）。

用法:
    python docx2md.py 文件.docx
    python docx2md.py a.docx b.docx --outdir ./docs
    python docx2md.py 文件.docx --extract-media media --toc
    python docx2md.py 文件.docx --stdout
"""

import argparse
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

IMG_TOKEN = "\u0000IMG:%s\u0000"


def flag(el):
    """w:b / w:i 这类开关属性：存在且 val 不是 0/false/off 即为真。"""
    if el is None:
        return False
    val = el.get(W + "val")
    return val is None or val.lower() not in ("0", "false", "off")


def wrap(text, left, right):
    """只包裹非空白核心，避免把行首空格卷进强调里。"""
    m = re.match(r"^(\s*)(.*?)(\s*)$", text, re.S)
    core = m.group(2)
    if not core:
        return text
    return m.group(1) + left + core + right + m.group(3)


class Docx:
    def __init__(self, path):
        self.path = path
        self.zip = zipfile.ZipFile(path)
        self.doc = ET.fromstring(self.zip.read("word/document.xml"))
        self.styles = self._read_styles()
        self.numfmt = self._read_numbering()
        self.rels = self._read_rels()
        self.images = []
        self.counters = {}
        self.sec = 0
        self.toc = []

    # ---------- 元数据 ----------
    def _read_styles(self):
        out = {}
        try:
            root = ET.fromstring(self.zip.read("word/styles.xml"))
        except KeyError:
            return out
        for st in root.findall(W + "style"):
            sid = st.get(W + "styleId")
            name_el = st.find(W + "name")
            name = (name_el.get(W + "val") if name_el is not None else "") or ""
            lvl = None
            ppr = st.find(W + "pPr")
            if ppr is not None:
                o = ppr.find(W + "outlineLvl")
                if o is not None and o.get(W + "val") is not None:
                    lvl = int(o.get(W + "val"))
            out[sid] = (name.strip(), lvl)
        return out

    def _read_numbering(self):
        res = {}
        try:
            root = ET.fromstring(self.zip.read("word/numbering.xml"))
        except KeyError:
            return res
        absmap = {}
        for an in root.findall(W + "abstractNum"):
            aid = an.get(W + "abstractNumId")
            level = {}
            for lvl in an.findall(W + "lvl"):
                il = int(lvl.get(W + "ilvl") or 0)
                f = lvl.find(W + "numFmt")
                level[il] = (f.get(W + "val") if f is not None else "decimal") or "decimal"
            absmap[aid] = level
        for num in root.findall(W + "num"):
            nid = num.get(W + "numId")
            a = num.find(W + "abstractNumId")
            if a is not None and a.get(W + "val") in absmap:
                for il, f in absmap[a.get(W + "val")].items():
                    res[(nid, il)] = f
        return res

    def _read_rels(self):
        out = {}
        try:
            root = ET.fromstring(self.zip.read("word/_rels/document.xml.rels"))
        except KeyError:
            return out
        for rel in root:
            out[rel.get("Id")] = rel.get("Target")
        return out

    # ---------- 结构判断 ----------
    def style_name(self, p):
        ppr = p.find(W + "pPr")
        if ppr is None:
            return ""
        ps = ppr.find(W + "pStyle")
        if ps is None:
            return ""
        sid = ps.get(W + "val")
        return self.styles.get(sid, ("", None))[0] or sid or ""

    def heading_level(self, p):
        ppr = p.find(W + "pPr")
        style_id = None
        outline = None
        if ppr is not None:
            ps = ppr.find(W + "pStyle")
            if ps is not None:
                style_id = ps.get(W + "val")
            o = ppr.find(W + "outlineLvl")
            if o is not None and o.get(W + "val") is not None:
                outline = int(o.get(W + "val"))

        name, slvl = self.styles.get(style_id, ("", None))
        if name:
            m = re.match(r"^(?:heading|标题)\s*([1-9])$", name, re.I)
            if m:
                return min(int(m.group(1)), 6)
            if name.lower() in ("title", "标题"):
                return 1
        if style_id:
            m = re.match(r"^Heading([1-9])$", style_id)
            if m:
                return min(int(m.group(1)), 6)
        if outline is None:
            outline = slvl
        if outline is not None:
            return min(outline + 1, 6)
        return 0

    def list_info(self, p):
        ppr = p.find(W + "pPr")
        if ppr is None:
            return None
        npr = ppr.find(W + "numPr")
        if npr is None:
            return None
        il_el = npr.find(W + "ilvl")
        nid_el = npr.find(W + "numId")
        ilvl = int(il_el.get(W + "val") or 0) if il_el is not None else 0
        nid = nid_el.get(W + "val") if nid_el is not None else ""
        fmt = self.numfmt.get((nid, ilvl), "decimal")
        return ilvl, fmt, nid

    # ---------- 行内内容 ----------
    def _run(self, r):
        rpr = r.find(W + "rPr")
        bold = ital = strike = code = False
        if rpr is not None:
            bold = flag(rpr.find(W + "b"))
            ital = flag(rpr.find(W + "i"))
            strike = flag(rpr.find(W + "strike"))
            rs = rpr.find(W + "rStyle")
            if rs is not None:
                sname = self.styles.get(rs.get(W + "val"), ("", None))[0].lower()
                code = sname in ("code", "代码", "html preformatted", "htmlpreformatted", "verbatim")
        buf = []
        for child in r:
            tag = child.tag
            if tag == W + "t":
                buf.append(child.text or "")
            elif tag == W + "tab":
                buf.append("    ")
            elif tag in (W + "br", W + "cr"):
                buf.append("  \n")
            elif tag == W + "noBreakHyphen":
                buf.append("-")
            elif tag == W + "drawing":
                buf.append(self._drawing(child))
            elif tag == W + "pict":
                buf.append("")
        text = "".join(buf)
        if not text:
            return ""
        if code:
            return "`" + text.strip() + "`" if text.strip() else text
        if strike:
            text = wrap(text, "~~", "~~")
        if ital and bold:
            text = wrap(text, "***", "***")
        elif bold:
            text = wrap(text, "**", "**")
        elif ital:
            text = wrap(text, "*", "*")
        return text

    def _drawing(self, drawing):
        blip = drawing.find(".//" + A + "blip")
        if blip is None:
            return ""
        rid = blip.get(R + "embed")
        target = self.rels.get(rid or "")
        if not target:
            return ""
        name = os.path.basename(target)
        if name not in self.images:
            self.images.append(name)
        return IMG_TOKEN % name

    def inline(self, node):
        parts = []
        for child in node:
            tag = child.tag
            if tag == W + "r":
                parts.append(self._run(child))
            elif tag == W + "hyperlink":
                txt = self.inline(child)
                target = self.rels.get(child.get(R + "id") or "")
                if target and txt.strip():
                    parts.append("[%s](%s)" % (txt.strip(), target))
                else:
                    parts.append(txt)
            elif tag in (W + "smartTag", W + "ins", W + "sdt", W + "sdtContent", W + "fldSimple"):
                parts.append(self.inline(child))
            elif tag == W + "del":
                continue
        return "".join(parts)

    # ---------- 块级内容 ----------
    def paragraph(self, p):
        text = self.inline(p)
        lvl = self.heading_level(p)
        plain = text.strip()
        if lvl:
            sname = self.style_name(p).lower()
            is_doc_title = sname in ("title", "标题")
            if self.h_offset and is_doc_title:
                lvl = 1
            elif self.h_offset:
                lvl = min(lvl + self.h_offset, 6)
            if not plain:
                return ("block", "")
            if self.toc_enabled:
                self.sec += 1
                self.toc.append((lvl, plain, "sec-%d" % self.sec))
                return ("block", '<a id="sec-%d"></a>\n\n%s %s' % (self.sec, "#" * lvl, plain))
            return ("block", "%s %s" % ("#" * lvl, plain))
        li = self.list_info(p)
        if li:
            ilvl, fmt, nid = li
            indent = "  " * ilvl
            if fmt in ("bullet", "none"):
                mark = indent + "- "
            else:
                key = (nid, ilvl)
                self.counters[key] = self.counters.get(key, 0) + 1
                mark = indent + "%d. " % self.counters[key]
            # 列表项内软换行改成一个空格，避免破坏列表结构
            kind = "li-b" if fmt in ("bullet", "none") else "li-o"
            return (kind, mark + plain.replace("\n", " "))
        return ("block", plain)

    def cell_text(self, tc):
        chunks = []
        for p in tc.findall(W + "p"):
            t = self.inline(p).strip()
            t = t.replace("\n", "<br>").replace("|", "\\|")
            chunks.append(t)
        for tbl in tc.findall(W + "tbl"):
            chunks.append("[内嵌表格]")
        return "<br>".join([c for c in chunks if c])

    def table(self, tbl):
        rows = []
        for tr in tbl.findall(W + "tr"):
            cells = [self.cell_text(tc) for tc in tr.findall(W + "tc")]
            rows.append(cells)
        rows = [r for r in rows if any(c.strip() for c in r)]
        if not rows:
            return ""
        width = max(len(r) for r in rows)
        rows = [r + [""] * (width - len(r)) for r in rows]
        out = ["| " + " | ".join(rows[0]) + " |", "|" + "|".join([" --- "] * width) + "|"]
        for r in rows[1:]:
            out.append("| " + " | ".join(r) + " |")
        return "\n".join(out)

    # ---------- 主流程 ----------
    def to_markdown(self, base_dir, extract_media, toc, h_offset=None):
        self.toc_enabled = bool(toc)
        body = self.doc.find(W + "body")

        # 文档正文若以 Title 样式开头，则把它当唯一的一级标题，其余标题整体降一级
        if h_offset is None:
            auto = 0
            for el in list(body):
                if el.tag != W + "p":
                    continue
                if not self.inline(el).strip():
                    continue
                if self.style_name(el).lower() in ("title", "标题"):
                    auto = 1
                break
            self.h_offset = auto
        else:
            self.h_offset = max(0, int(h_offset))

        blocks = []
        for el in list(body):
            if el.tag == W + "p":
                item = self.paragraph(el)
            elif el.tag == W + "tbl":
                item = ("block", self.table(el))
            else:
                item = ("block", "")
            if item[1].strip():
                blocks.append(item)

        # 相邻同类型列表项用单个换行，保证嵌套与编号连续
        parts = []
        prev = None
        for kind, text in blocks:
            if parts:
                same_list = kind == prev and kind.startswith("li")
                parts.append("\n" if same_list else "\n\n")
            parts.append(text)
            prev = kind
        md = "".join(parts)
        md = re.sub(r"[ \t]+\n", "\n", md)
        md = re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"

        # 图片占位符落地
        if self.images:
            media_dir = os.path.join(base_dir, extract_media) if extract_media else None
            if media_dir:
                os.makedirs(media_dir, exist_ok=True)
            for name in self.images:
                token = IMG_TOKEN % name
                if not media_dir:
                    md = md.replace(token, "<!-- 图片: %s -->" % name)
                    continue
                src = "word/media/" + name
                dst = os.path.join(media_dir, name)
                try:
                    data = self.zip.read(src)
                except KeyError:
                    md = md.replace(token, "<!-- 图片缺失: %s -->" % name)
                    continue
                with open(dst, "wb") as f:
                    f.write(data)
                rel = os.path.relpath(dst, base_dir).replace("\\", "/")
                md = md.replace(token, "![](%s)" % rel)

        # 目录
        if self.toc and self.toc_enabled:
            lines = ["## 目录", ""]
            for lvl, title, anchor in self.toc:
                lines.append("%s- [%s](#%s)" % ("  " * (lvl - 1), title, anchor))
            md = "\n".join(lines) + "\n\n" + md
        return md


def convert_one(path, out_path, media_dir, toc, h_offset=None):
    if not path.lower().endswith(".docx"):
        if path.lower().endswith(".doc"):
            raise SystemExit("不支持 .doc 老格式：%s\n请先用 Word 另存为 .docx 再转换。" % path)
        raise SystemExit("只支持 .docx：%s" % path)
    d = Docx(path)
    base_dir = os.path.dirname(os.path.abspath(out_path))
    md = d.to_markdown(base_dir, media_dir, toc, h_offset)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    return md


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="docx 转 markdown（纯标准库，无第三方依赖）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例:\n  python docx2md.py 需求说明.docx --toc\n"
               "  python docx2md.py a.docx b.docx --outdir ./docs --extract-media media",
    )
    ap.add_argument("inputs", nargs="+", help="一个或多个 .docx 文件")
    ap.add_argument("-o", "--output", help="输出文件名（仅单个输入时有效）")
    ap.add_argument("--outdir", help="输出目录，默认与源文件同目录")
    ap.add_argument("--extract-media", metavar="DIR",
                    help="导出内嵌图片到该目录（相对输出文件所在目录），不指定则只留注释占位")
    ap.add_argument("--toc", action="store_true", help="在文首生成带锚点的目录")
    ap.add_argument("--h-offset", type=int, metavar="N",
                    help="标题整体降 N 级。默认自动：正文以 Title 样式开头时降 1 级，"
                         "保证全文只有一个一级标题；传 0 则完全照搬 Word 的标题级别")
    ap.add_argument("--stdout", action="store_true", help="打印到标准输出，不写文件")
    args = ap.parse_args(argv)

    if args.output and len(args.inputs) > 1:
        ap.error("-o 只能配合单个输入文件使用，批量请用 --outdir")

    for src in args.inputs:
        if args.output:
            out = args.output
        elif args.outdir:
            os.makedirs(args.outdir, exist_ok=True)
            out = os.path.join(args.outdir, os.path.splitext(os.path.basename(src))[0] + ".md")
        else:
            out = os.path.splitext(os.path.abspath(src))[0] + ".md"

        md = convert_one(src, out, args.extract_media, args.toc, args.h_offset)
        if args.stdout:
            sys.stdout.write(md)
        else:
            print("OK  %s  ->  %s  (%d 字符)" % (src, out, len(md)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
