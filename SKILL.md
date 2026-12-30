---
name: markdown-file-generator
description: 生成 Markdown 文件，以及把 Word(docx)、纯文本批量转成 Markdown。当用户说「生成技术文档模板的 md 文件」「把 docx 转成 md」「写个 README / API 文档 / 技术方案 / 测试报告 / 会议纪要 / 变更日志 的 md」「把这段文字整理成 md」「给 md 加目录」时使用。
---

# Markdown 文件生成器

一站式产出 Markdown 文件：按模板起草技术文档，或把已有的 docx / txt 转成干净的 md。
依赖为零 —— 所有脚本只用 Python 3 标准库，不需要 pip 安装任何包。

## 什么时候用

- 「生成技术文档模板的 md 文件」「写个技术方案 / 接口文档 / 测试报告的 md」
- 「把 docx 转成 md」「把这个 Word 转成 markdown，表格别丢」
- 「写个 README」「给这个 md 加目录」「把这段文字排版成 md」
- 需要交付 `.md` 文件、而不是在聊天里贴一段 markdown 源码

不负责：md 转 docx/pdf（用 pandoc 或 word skill）、在线文档协作（用 lark-doc）。

## 能力清单

| 需求 | 做法 | 产物 |
| --- | --- | --- |
| 从模板起草文档 | `scripts/make_md.py` | 填好占位符的 `.md` |
| docx → md | `scripts/docx2md.py` | 保留标题层级、粗斜体、列表、表格、图片 |
| 纯文本/口述 → md | 直接按结构重写 | 结构化 `.md` |
| 加目录 | `scripts/make_md.py --toc` 或手工 anchors | 带锚点跳转的目录 |
| 交付前自检 | `scripts/check_md.py` | 错误清单（标题跳级、表格错列、代码块未闭合、残留占位符） |

## 工作流程

1. **确认三件事**：文档类型（技术方案 / 接口文档 / README / 测试报告 / ADR）、受众、要不要落盘成文件。用户没说就按「技术文档 + 落盘 md」默认走。
2. **拿素材**：用户给了 docx/txt 先转换，拿到原文再重组；没素材就按模板填，业务细节留 `{{待补充}}` 占位，不编造数据。
3. **生成**：模板类用 `python scripts/make_md.py <模板名> --title "标题"`，转换类用 `python scripts/docx2md.py 文件.docx`。
4. **自检**：跑一遍下面的检查清单，确认能渲染、层级不跳级、表格列数对齐。
5. **交付**：`present_files` 交付绝对路径，回复里给一句内容摘要，不要重复贴整篇。

## 脚本用法

### 一、通用脚本（需 Python 3.9+）

```bash
# 列出内置模板
python scripts/make_md.py --list

# 用模板生成文档（默认输出到当前目录，文件名=标题.md）
python scripts/make_md.py design --title "支付网关技术方案" --author "后端组" --dir ./docs

# 生成并附带目录
python scripts/make_md.py api --title "订单服务接口文档" --toc
```

占位符自动替换：`{{title}}` `{{date}}` `{{author}}` `{{project}}`，其余 `{{xxx}}` 原样保留供人工填写。

### 二、docx 转 md

```bash
python scripts/docx2md.py 需求说明.docx                 # 同目录生成 需求说明.md
python scripts/docx2md.py a.docx b.docx --outdir ./docs  # 批量
python scripts/docx2md.py 简历.docx --extract-media media # 图片导出到 media/ 并写入引用
python scripts/docx2md.py 长文.docx --toc                # 顶部自动生成目录
python scripts/docx2md.py 制度汇编.docx --h-offset 1     # 强制整体降一级
```

`--h-offset` 默认自动判断：正文以 Word 的「Title / 标题」样式开头时，把它当作全文唯一的一级标题，其余标题整体降一级，避免出现多个 `#`。传 `0` 则完全照搬 Word 的级别。

转换规则：

- Word 的「标题 1/2/3」或大纲级别 → `#`/`##`/`###`，层级取自样式与 outlineLvl，不跳级
- 粗体 → `**`，斜体 → `*`，删除线 → `~~`，等宽字体/代码样式 → 反引号
- 项目符号 / 自动编号 → `-` / `1.`，按缩进还原嵌套
- Word 表格 → 标准 md 表格，管道符自动转义，单元格内换行写 `<br>`
- 内嵌图片 → 默认写 HTML 注释占位，加 `--extract-media` 则真正导出
- 超链接 → `[文字](URL)`

不支持的：.doc 老格式（先用 Word 另存为 .docx）、文本框与智能图形里的文字、公式（`OMML` 会退化成纯文本）、批注与修订痕迹。

### 三、模板清单

| 模板名 | 用途 | 关键章节 |
| --- | --- | --- |
| `readme` | 开源/内部项目说明 | 简介、安装、快速开始、配置、目录结构、FAQ |
| `design` | 技术方案 / 详细设计 | 背景、目标与非目标、方案对比、架构、数据模型、接口、风险、排期 |
| `api` | HTTP 接口文档 | 通用约定、鉴权、错误码、按资源分组的接口、示例、变更记录 |
| `test-report` | 测试报告 | 范围、环境、用例统计、缺陷清单、结论与建议 |
| `adr` | 架构决策记录 | 状态、背景、决策、备选方案、后果 |
| `meeting` | 会议纪要 | 时间地点、参会人、议题、结论、待办（人/事项/期限） |

### 四、交付前自检

```bash
python scripts/check_md.py 文档.md            # 单文件
python scripts/check_md.py docs/*.md --strict  # 批量，警告也算失败
```

检查：一级标题是否唯一、标题是否跳级、代码块是否闭合与带语言标签、表格列数是否对齐（`\|` 转义已正确识别）、是否残留 `{{...}}` 占位符、是否 UTF-8。返回码非 0 表示有问题，先修再交付。

## 写作规范（生成时必须遵守）

- **层级不跳级**：`#` 只出现一次作为文档标题，往下逐级递增。
- **一屏一个结论**：每节开头先用一句话说清结论，再展开论据。
- **表格优先于长列表**：三个以上同构字段（参数、错误码、对比项）一律用表格。
- **代码块必须带语言标签**：` ```json ` ` ```bash ` ` ```java `，否则不少渲染器不高亮。
- **占位符统一写 `{{待补充}}`**，别写「暂无」「N/A」冒充已确认。
- **链接用相对路径**，仓库内部引用写成 `./docs/xxx.md`，保证 clone 后可用。
- 中文排版：中英文之间留空格，全角标点，不使用「」以外的花哨符号做强调。

## 交付前自检清单

- [ ] 只有一个 `#` 一级标题
- [ ] 标题层级连续，没有从 `##` 直接跳到 `####`
- [ ] 所有表格分隔行是 `| --- |`，每行列数与表头一致
- [ ] 代码块都闭合、都带语言标签
- [ ] 没有占位符残留成 `{{}}`、没有编造的数据或链接
- [ ] 文件用 UTF-8 编码保存，换行 LF
- [ ] 目录锚点与实际标题一致（中文锚点用 `#标题` 形式，或改用显式 `<a id=""></a>`）

## 常见问题

- **中文标题的锚点跳不动**：GitHub 会把中文标题锚点转为百分号编码，稳妥做法是在标题上方加 `<a id="sec-1"></a>`，目录里链到 `#sec-1`。
- **docx 转换后段落粘连**：原文多半用软回车（Shift+Enter）分行，`docx2md.py` 会转成 `  \n`（md 硬换行），渲染即分行。
- **表格里有竖线导致错列**：转换脚本已转义 `\|`；手工写表格时记得转义。
- **需要 md 转回 docx/pdf**：本 skill 不做，改用 pandoc：`pandoc x.md -o x.docx`。

## 参考

- `references/markdown-syntax.md`：语法速查与中文排版约定
- `templates/`：六个可直接套用的模板
- `scripts/`：三个零依赖脚本（生成、转换、自检）
