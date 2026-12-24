# 图文复原术 · pdf-to-word-transcript

把「只能翻着看」的图片型资料，变成「能搜索、能编辑、能引用」的资产。

一个可复用的 Agent Skill：**翻页书 / 扫描 PDF / 图片型电子刊 → 原版合并 PDF + 校对文字稿 + 图文对照 Word（原文 + 原页版面图）**。

## 它解决什么问题

- 在线电子刊（Flip PDF 翻页书）只能翻、不能复制，想引用一句话只能手敲；
- 扫描版教材、年报、会议手册没有文字层，搜索不到、改不了；
- 交出去的文字稿要能看、能改、还得对得上原版——不是把 OCR 结果往外一丢了事。

## 五段流水线

```
采集 → 识别 → 校对 → 排版 → 交付
 │      │      │      │      │
页图    文本块  逐页看图  Word    PDF+DOCX
+联系表  +坐标  以图为准  模板    图文对照
```

| 阶段 | 脚本 | 产物 |
|---|---|---|
| 采集 | `probe_flipbook.py` `fetch_pages.py` `make_contact_sheet.py` `build_pdf.py` | `pages/`、`contact_sheet.jpg`、`原版合并.pdf` |
| 识别 | `ocr_pages.py` `dump_blocks.py` | `ocr/pageN.json`、`dumps/pageN.txt` |
| 校对 | 你或你的 Agent（多模态看图） | `text/pNN.md` |
| 排版 | `md_to_docx.py` | `文字稿.docx` |
| 回填 | `attach_page_gallery.py` | `图文版.docx`（含原页整版图） |

## 安装

**方式一：下载 zip**（v1.0.0 发布包）解压到你的 Agent Skills 目录：

```bash
# 常见位置（按你的客户端为准）
#   ~/.claude/skills/  |  ~/.agents/skills/  |  <工作区>/.skills/
unzip pdf-to-word-transcript-v1.0.0.zip -d ~/.claude/skills/
```

**方式二：克隆本仓库** 到同名 skills 目录。

> 仓库内为源码与文档；演示样刊的页图 / PDF / DOCX 等二进制产物，以及公众号文章 HTML 与配图，随 v1.0.0 发布包（zip）提供。

**依赖：**

```bash
python -m pip install pymupdf pillow img2pdf python-docx lxml rapidocr_onnxruntime
# 可选：环境里已有 mediakit-cli 时自动优先使用其云端 OCR
```

## 30 秒上手

```bash
# 1 采集：翻页书链接（或本地镜像目录）
python scripts/probe_flipbook.py "https://example.com/book/demo/index.html" -o work/flipbook.json
python scripts/fetch_pages.py --manifest work/flipbook.json --out work/pages
python scripts/make_contact_sheet.py work/pages work/contact_sheet.jpg
python scripts/build_pdf.py work/pages work/原版合并.pdf --title "资料标题"

# 2 识别
python scripts/ocr_pages.py work/pages work/ocr
python scripts/dump_blocks.py work/ocr work/dumps

# 3 校对：逐页看图把 dumps 改成 work/text/p01.md ... pNN.md（约定见 references/02）

# 4 排版 + 回填
python scripts/md_to_docx.py work/text work/文字稿.docx --cover-title "资料标题" --header "资料标题 · 全文文字稿"
python scripts/attach_page_gallery.py work/文字稿.docx work/pages work/gallery.json
```

本地扫描 PDF 直接走：`python scripts/fetch_pages.py --pdf scan.pdf --out work/pages --dpi 150`。

## 目录

```
.
├── SKILL.md                 skill 主入口（触发条件、流程、质量门槛）
├── references/
│   ├── 01-flipbook-fetch.md 翻页书 config.js / 抓取 / 兜底
│   ├── 02-ocr-proofread.md  OCR 引擎、分栏、视觉校对规则
│   ├── 03-docx-layout.md    Word 样式规范与 gallery.json
│   ├── 04-canvas-submit.md  已打开的 Word 的 OOXML 取回—提交（可选）
│   └── 05-pitfalls.md       15 个实战坑
├── scripts/                 8 个独立可调用脚本
├── assets/demo/             自造 6 页样刊（生成脚本 + 文本输入 + 二进制产物见发布包）
└── docs/                    公众号文章与配图（随发布包提供）
```

## 演示样刊

`assets/demo/` 是一本自造的 6 页双栏样刊《鱼塘月报 第01期》，不涉及任何真实项目资料。

- `make_demo_magazine.py` 可重新生成 6 页页图、Markdown 与本地翻页书镜像；
- 完整产物（`原版合并.pdf`、`文字稿.docx`、`图文版.docx`）随 v1.0.0 发布包提供；
- 它同时是翻页书抓取适配器的测试夹具：`probe_flipbook.py assets/demo/input/flipbook_mirror` 会识别 `config.js` 中的 6 页、`files/mobile/` 目录并生成清单。

## 重要说明

- **OCR 只是草稿**：交付级文字稿靠逐页看原图校对；形近字、英文缩写、数字、人名都要回查。
- **不处理有文字层的 PDF**：直接抽文字更快更准。
- **版权**：只处理你有权使用的资料；公开传播前须获授权并脱敏。

## License

- 代码与脚本：MIT
- 文档与文章：CC BY 4.0
- 署名：AI鱼塘社
