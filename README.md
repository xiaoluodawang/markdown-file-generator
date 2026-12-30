# markdown-file-generator

一个给 AI Agent 用的 Markdown 文件生成 Skill：按模板起草技术文档，或把 Word(docx) 批量转成干净的 Markdown。

零依赖 —— 所有脚本只用 Python 3 标准库，不需要 `pip install` 任何包。

## 能做什么

| 需求 | 手段 | 产物 |
| --- | --- | --- |
| 起草技术文档 | 六个内置模板 + 占位符替换 | 结构完整的 `.md` |
| docx → md | `scripts/docx2md.py` | 保留标题层级、粗斜体、列表、表格、图片 |
| 需要目录 | `--toc` | 带显式锚点的可跳转目录 |
| 交付前自检 | `scripts/check_md.py` | 标题跳级、表格错列、代码块未闭合、残留占位符 |

内置模板：`readme`、`design`（技术方案）、`api`（接口文档）、`test-report`（测试报告）、`adr`（架构决策记录）、`meeting`（会议纪要）。

## 目录结构

```text
markdown-file-generator/
├── SKILL.md                        # Skill 入口，Agent 读这个
├── README.md
├── scripts/
│   ├── make_md.py                  # 模板生成
│   ├── docx2md.py                  # docx 转 md
│   └── check_md.py                 # 交付前自检
├── templates/                      # 六个文档模板
└── references/
    └── markdown-syntax.md          # 语法与中文排版速查
```

## 用法

```bash
# 列出模板
python scripts/make_md.py --list

# 生成技术方案
python scripts/make_md.py design --title "支付网关技术方案" --author "后端组" --dir ./docs

# 生成接口文档并带目录
python scripts/make_md.py api --title "订单服务接口文档" --toc

# docx 转 md（批量 + 导出图片）
python scripts/docx2md.py a.docx b.docx --outdir ./docs --extract-media media

# 交付前自检
python scripts/check_md.py docs/*.md --strict

# 打印到屏幕而不落盘
python scripts/docx2md.py 需求.docx --stdout
```

占位符：`{{title}}` `{{date}}` `{{author}}` `{{project}}` 自动替换，其余 `{{待补充}}` 留给你填，不会被悄悄编造。

## docx 转换的两个坑，已经处理

- Word 里 Heading 1 是「章」，直接照搬会出现多个 `#`。默认检测正文首段的 `Title` 样式，把它当唯一一级标题，其余标题整体降一级；要照搬原级别传 `--h-offset 0`。
- 相邻列表项之间留空行会让嵌套失效、编号断裂。同类型列表项之间只保留单个换行，切换编号类型时才空行。

## 转换能力边界

支持：标题（样式或大纲级别）、粗体／斜体／删除线、有序与无序列表（含嵌套）、表格（含单元格内换行）、内嵌图片、超链接。

不支持：`.doc` 老格式、文本框与 SmartArt 中的文字、Word 公式（会退化为纯文本）、批注与修订痕迹。

## 在豆包中使用

把整个文件夹放到豆包的 Skill 目录，或在客户端「导入本地 Skill」选择该文件夹。之后对话里直接说：

- 「生成技术文档模板的 md 文件」
- 「把 docx 转成 md」
- 「写个测试报告的 md」

## 环境要求

Python 3.9+。Windows / macOS / Linux 均可。

## 许可证

MIT
