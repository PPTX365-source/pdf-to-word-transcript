# 演示样刊：鱼塘月报 第01期

这是一本为演示而**自造**的 6 页双栏样刊，全部文字、图形、数据均为示例素材，不含任何真实项目或机构资料。

## 仓库内提供（文本）

| 文件 | 说明 |
|---|---|
| `input/text_md/p02.md..p06.md` | 校对后的逐页 markdown（p01 为封面，无正文） |
| `input/gallery.json` | 原文图回填配置（width_cm / front / galleries / caption） |
| `input/flipbook_mirror/` | 本地翻页书镜像（`index.html` + `mobile/javascript/config.js`），用作抓取适配器夹具 |

## 随 v1.0.0 发布包（zip）提供

| 文件 | 说明 |
|---|---|
| `make_demo_magazine.py` | 样刊生成脚本（封面、目录、2 篇双栏文章、2 幅图、提示框，并导出 markdown 与镜像） |
| `input/pages/1..6.jpg` | 6 页页图（1320×1800） |
| `input/contact_sheet.jpg` | 6 页联系表（校对用速览） |
| `output/鱼塘月报_第01期_原版合并.pdf` | 页图合并的原版 PDF |
| `output/鱼塘月报_第01期_文字稿.docx` | 纯文字稿（封面 + 目录 + 正文） |
| `output/鱼塘月报_第01期_图文版.docx` | 图文版（文字稿 + 6 张原页整版图与页码注记） |

## 复现（解压发布包后）

```bash
# 生成样刊（输出到本目录 input/）
python make_demo_magazine.py .

# 跑流水线
python ../scripts/probe_flipbook.py input/flipbook_mirror -o work/flipbook.json
python ../scripts/fetch_pages.py --manifest work/flipbook.json --out work/pages
python ../scripts/ocr_pages.py work/pages work/ocr
python ../scripts/dump_blocks.py work/ocr work/dumps
python ../scripts/md_to_docx.py input/text_md work/文字稿.docx --cover-title "鱼塘月报 · 第01期"
python ../scripts/attach_page_gallery.py work/文字稿.docx work/pages input/gallery.json
```

生成脚本里有一个可借鉴的细节：OCR 把「渲染」认成了「染器」（缺字），恰好说明**机器识别只是草稿，校对必须看图**。
