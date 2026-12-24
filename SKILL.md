---
name: pdf-to-word-transcript
description: 图片型 PDF / 扫描件 / 在线翻页书（Flip PDF 电子刊）复原为可检索 PDF、校对文字稿与图文对照 Word。适用于只能翻不能搜的电子刊物、扫描教材、年报、会议手册；不适用于本身带文字层的 PDF（直接抽取即可）。
version: 1.0.0
license: MIT
author: AI鱼塘社
---

# 图文复原术：图片型 PDF / 翻页书 → 可检索 PDF + 图文 Word

把「只能翻着看」的资料，变成「能搜索、能编辑、能引用」的资产。

本技能覆盖五段流水线；每段都有独立脚本，可单独调用，也可串起来跑：

```
采集 → 识别 → 校对 → 排版 → 交付
带文字层/无文字层判断
```

## 何时使用

- 用户给的是一个翻页书网页（Flip PDF / 电子刊 / 在线杂志），想抓下来保存或转文字。
- 用户给的是扫描版 PDF、拍照书页、图片型年报/手册，需要 OCR 文字稿或 Word。
- 用户说「把这份 PDF/杂志/电子刊转成 Word/文字稿」「让扫描件能复制」「图文对照排进 Word」。

不适用 / 先说明：

- PDF 本身有文字层（先用 `python -c "import pymupdf; print(len(pymupdf.open('x.pdf')[0].get_text()))"` 验证大于 50 字/页即属此类）：直接抽文字，不要 OCR。
- 涉密、未获授权的资料：只处理用户有权处理的材料；公开传播前必须脱敏。
- 扫描严重模糊、手写为主：先告知准确率上限，不要承诺全文无误。

## 必备依赖

```bash
python -m pip install pymupdf pillow img2pdf python-docx lxml
# 本地 OCR（开源、离线；中文模型已随包分发）
python -m pip install rapidocr_onnxruntime
```

- OCR 引擎可插拔：`rapidocr`（默认本地）/ `mediakit`（若环境有 `mediakit-cli` 则自动优先）/ `none`（仅出图，人工或视觉模型转录）。
- 本技能不依赖任何云端服务；所有路径均为本地文件。

## 五段流水线

### 1 采集：拿到整页图片

**翻页书**（网页形态）：

```bash
python scripts/probe_flipbook.py "https://example.com/book/demo/index.html" -o work/flipbook.json
# 输出：总页数、图片目录、图片 URL 模板、是否有检索文本层
python scripts/fetch_pages.py --manifest work/flipbook.json --out work/pages
```

也支持本地镜像目录（离线也能测）：`probe_flipbook.py ./mirror_dir`。

**本地扫描 PDF**：

```bash
python scripts/fetch_pages.py --pdf scan.pdf --out work/pages --dpi 150
```

拿完立刻做两件事：

```bash
python scripts/make_contact_sheet.py work/pages work/contact_sheet.jpg --cols 8
python scripts/build_pdf.py work/pages work/原版合并.pdf --title "资料标题"
```

看一眼联系表：页数是否与配置一致、页面是否完整、有无空白/错序。**没看过联系表不要进入下一步。**

### 2 识别：OCR 出草稿

```bash
python scripts/ocr_pages.py work/pages work/ocr            # auto: mediakit > rapidocr
python scripts/ocr_pages.py work/pages work/ocr --engine rapidocr
python scripts/dump_blocks.py work/ocr work/dumps         # 每页一个按坐标排序的文本块清单
```

产物是统一格式：`{"engine": "...", "blocks": [{"top_left_x", "top_left_y", "bottom_right_x", "bottom_right_y", "content", "confidence"}]}`。

### 3 校对：以页为单位做文字稿

这是决定质量的一段，**不要跳**：

1. 每页建一个文件：`text/p01.md ... pNN.md`（`pXX` 对应 PDF 第 XX 页）。
2. 先用 `dumps/pageXX.txt` 搭骨架（分栏顺序：同一栏内自上而下，栏与栏自左向右）。
3. **打开原页图逐页核对**（多模态看图），改错字、人名、英文缩写、数字、图注。
4. 统一约定：
   - `#` 文章/栏目大标题；`##` 一级小标题；`###` 二级小标题；整行 `**……**` 视为小标题。
   - 图表/示意图文字以 `〔配图说明〕` 起头的独立段落摘录在对应位置；微缩在图内无法辨认的字，只写结构与主题，不臆造。
   - 页脚版式信息（`（页脚：…）`、页码）丢弃；封面/版权页/目录照录。
   - 跨页断句（上页末尾半个词、下页开头接上）在排版前合并成完整句，不保留断口。
5. 质量门槛：每页 `md` 非空；术语表逐条对照；数字/编号/英文专名抽样回查原文。

> 详细规则、分栏算法、常见 OCR 错误类型见 `references/02-ocr-proofread.md`。

### 4 排版：md → Word

```bash
python scripts/md_to_docx.py work/text work/全文文字稿.docx \
  --cover-kicker "YUTANG MONTHLY" \
  --cover-title "资料标题" \
  --cover-subtitle "副标题" \
  --cover-meta "2027.01" \
  --header "资料标题 · 全文文字稿" \
  --note "转录说明：本稿依据原文件逐页转录……"
```

回到原刊版面（把整页原图按篇排进去）：

```bash
python scripts/attach_page_gallery.py work/全文文字稿.docx work/pages work/gallery.json
```

`gallery.json` 写法见 `references/03-docx-layout.md`：给「每篇对应的 PDF 页范围」与页码偏移，脚本会自动在每篇末尾插入原页图（宽 15cm，等比）和页码注记，前置页插到正文最前。

**已有打开的 Word（豆包 / Lark Canvas）**：走整份 DOCX 取回—改—提交，见 `references/04-canvas-submit.md`，不要新建空白文档重拼。

### 5 交付

- 至少交付：`原版合并.pdf`、`全文文字稿.docx`、`图文版.docx`（含原页图）。
- 交付前口述检查：页数、字数、图片数；说明哪些图内小字未逐字转录。
- 交付用 `present_files`（或宿主提供的文件交付工具）；在聊天里复述关键数字与局限。
- 公开分享前脱敏：不含源文件里的内部名称、路径、未授权原文与截图。

## 质量门槛（Checklist）

| 项 | 标准 |
|---|---|
| 页数 | 下载/渲染页数 == 源配置或源 PDF 页数，联系表逐页可见 |
| 图片完整性 | 每页图片可解码、尺寸一致或合理、无 404 占位 |
| 文本完整性 | 每页 md 非空；标题、作者、正文、图注、脚注齐全；页码/页脚已剔除 |
| 关键信息 | 人名、机构、英文缩写、数字、文号逐条回看原图 |
| 断句 | 无跨页断词断句；无重复段、漏段 |
| 版面 | 字体字号统一：正文宋体 10.5pt，标题黑体；A4；页脚页码连续 |
| 原页图 | 图数 == 页数；插入位置与所属文章对应；图注写明原页码 |
| 版权 | 只处理有权使用的资料；公开演示用自造/授权素材 |

## 目录结构

```
pdf-to-word-transcript/
├── SKILL.md
├── references/
│   ├── 01-flipbook-fetch.md     翻页书结构、探测与抓取
│   ├── 02-ocr-proofread.md      OCR 引擎、分栏与视觉校对规程
│   ├── 03-docx-layout.md        Word 排版规范与图库 JSON
│   ├── 04-canvas-submit.md      打开的 Word 的整份 DOCX 提交流程（可选）
│   └── 05-pitfalls.md           实战坑位清单（照着躲）
├── scripts/
│   ├── probe_flipbook.py
│   ├── fetch_pages.py
│   ├── make_contact_sheet.py
│   ├── build_pdf.py
│   ├── ocr_pages.py
│   ├── dump_blocks.py
│   ├── md_to_docx.py
│   └── attach_page_gallery.py
├── assets/demo/                 自造 6 页样刊（输入+输出）
├── docs/                        公众号文章（HTML + Markdown）与配图
├── README.md
├── LICENSE
└── CHANGELOG.md
```

## 边界与诚实声明

- OCR 只能给草稿；交付级文字稿 = OCR 骨架 + 逐页看图校对，时间主要花在校对。
- 整页扫描里的微缩装饰字、三维效果字、手写签批无法保证识全，须在交付说明中写明。
- 不篡改原文观点与数据；拿不准的字用「□」占位并在说明中列出待核点，不猜。
- 只做资料形态转换，不改变原件版权归属；转载/公开发布请先取得授权。
