# Changelog

## v1.0.0 — 2026-12-25

首个公开版本。

- 五段流水线：采集 → 识别 → 校对 → 排版 → 交付
- 8 个独立脚本：`probe_flipbook` / `fetch_pages` / `make_contact_sheet` / `build_pdf` / `ocr_pages` / `dump_blocks` / `md_to_docx` / `attach_page_gallery`
- 翻页书适配器：读取 `config.js` 的页数与图片目录，支持在线地址与本地镜像；也支持扫描 PDF 经 PyMuPDF 栅格化
- OCR 双引擎：本地 RapidOCR（离线默认）/ mediakit-cli（可选），统一文本块 schema 与阅读顺序 dump
- Word 排版：封面、页眉、目录、编者按、H1–H3、图注、提示框、封面署名/版本号自动补全
- 原文图回填：把每页原版整页图作为「原文证据」插在对应文章之后，带页码注记
- 自造 6 页双栏演示样刊（`assets/demo/`，含生成脚本与翻页书镜像夹具）

### 后续计划

- 在 GitHub Releases 提供包含演示样刊二进制产物（页图 / PDF / DOCX）与公众号文章的发布包
