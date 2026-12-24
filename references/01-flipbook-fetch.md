# 01 翻页书识别与抓取

## 先判断：它是不是 Flip PDF 翻页书

打开任意一个「在线电子刊 / 翻页杂志」网址，通常有三种形态：

| 形态 | 判断依据 | 处理方式 |
|---|---|---|
| Flip PDF Professional（最常见） | 页面只有翻页 UI；源码含 `mobile/javascript/config.js`、`flipbook` 字样 | 本流程，按页图直取 |
| 纯 HTML 阅读器（带文字层） | 正文在 HTML 或 JSON 里，可直接选中复制 | 直接抓接口，无需 OCR |
| 老式 Flash / 图片列表 | 直接列 `<img src=".../1.jpg">` | 按 URL 规律下载 |

判断技巧：浏览器打开后按 `F12 → Network → Img`，翻一页看新加载的图片地址，形如：

```
http://host/book/<id>/files/mobile/12.jpg
```

## config.js 才是「目录」

`/book/<id>/mobile/javascript/config.js` 里有全书配置，关键字段：

- `totalPageCount`：总页数（数字或字符串）。
- `largePath` / `normalPath` / `thumbPath`：图片目录。很多站点把两者都覆盖成 `files/mobile/`（本项目即如此），所以别想当然去下 `files/large/`。
- `searchTextJS` / `searchPositionJS`：若存在，说明站方做了检索文本层，可以顺手抓来省掉 OCR。
- `bookTitle`：书名。

`probe_flipbook.py` 会读 `index.html` 与 `config.js`，按 `largePath → normalPath → files/page → files/large → files/mobile → files/normal` 的顺序探测第 1 页与最后一页是否存在，命中即定。

## 直取页图，而不是模拟翻页

- 不要用 Selenium/Playwright 一页页点：慢、易被前端渲染卡住、还会漏掉未加载页。
- 按 `.../files/mobile/{n}.jpg` 并发下载即可；`fetch_pages.py` 默认 6 并发、3 次重试，并校验 JPEG/PNG 文件头与最小体积，防止把 404 页面存成 `.jpg`。
- 探测个别页 404 时，先试相邻扩展名（jpg/jpeg/png/webp），再考虑该页是否本身缺失或为跨页空白图。

## 本地镜像目录也能跑

`probe_flipbook.py` 支持传入本地文件夹（或 `index.html`）。适合：

- 站点已关但存了整站；
- 离网演示 / 测试脚本（演示包 `assets/demo/flipbook_mirror/` 就是这样构造的）。

本地模式的清单里 `image_url_pattern` 会是 `file:///.../{n}.jpg`，`fetch_pages.py` 直接可读。

## 抓完先过三关

1. **页数关**：`pages/` 文件数 == `total_pages`；`contact_sheet.jpg` 看一眼整体。
2. **顺序关**：联系表里每页下方有页码标签（1..N），发现错序 / 重复立刻重抓。
3. **完整关**：抽看第一页、中间、最后一页是否半张图、灰屏、空白（常见于懒加载截图）。

## 兜底

- 若 `index.html` 不是 Flip PDF：把浏览器 Network 里的图片 URL 模板抄下来：
  `fetch_pages.py --url-pattern "https://.../files/mobile/{n}.jpg" --count 31 --out pages`
- 若只有单页图片流接口（返回 JSON 数组）：把接口返回的 URL 列成 `{n}` 模板或先下载后走 `--pdf` 路径。
- 若站点加了 Referer 校验：`fetch_pages.py` 已带常见浏览器 UA；仍 403 时用浏览器手工另存，再走本地镜像。
