# 04 已打开的 Word：整份 DOCX 取回—修改—提交（可选）

适用：Word 文档正在客户端的 Canvas 中打开（有 `token` 与本地 `path`，状态 `file_status=open`），需要批量改结构或插入大量图片。这一套是豆包 / Lark 环境的能力；纯本地文件跳过本页，直接用 `python-docx` 改 `path` 即可。

## 顺序

1. **确认文档模式**（先读再写）：
   ```
   lark-cli docs +local-fetch --doc "<token>" --scope revisions
   ```
   看 `data.command_result.document_mode`：`editing` 可改；`revising` 需写修订；`reading` 只读，停手并告知用户。

2. **取回整份 DOCX**：
   ```
   lark-cli docs +ooxml-fetch --doc "<token>"
   ```
   取 `data.document.content` 的绝对路径。**另复制一份作工作副本**，原件留作只读基线。

3. **在隔离副本上原地修改**（不要新建空白 `Document()` 重拼全文；保留 styles / theme / header / footer / sectPr / 关系）：
   - 文字稿排版：先按本技能的 md 规范生成（本地新建文档）→ 若要替换 Canvas 文档，只在其副本上按段落替换，或整份提交为新正文；
   - 插图：`attach_page_gallery.py` 直接对副本原位插入（`doc.add_paragraph()` 创建后 `anchor._p.addprevious(...)` 搬到位；`run.add_picture(width=Cm(15))` 等比写入；python-docx 自动分配唯一 `wp:docPr/@id`）。
   - 若需读 Canvas 结构：`+local-fetch --scope outline/full --detail with-ids`。

4. **提交**：
   ```
   lark-cli docs +ooxml-update --doc "<token>" --file-path "<工作副本.docx>"
   ```
   返回 `"result":"success"` 视为已受理并应用。关闭不明确时按恢复流程跟进原请求，不重复提交。

5. **交付**：调用 `present_files`，`source` 用客户端给的当前文档 `path`，`name` 带 `.docx` 后缀；回复「已修改 / 已保存」。

## 实践要点

- **大文件**：31 张整页图 ≈ 25MB 的 docx 可以正常提交；若上传失败再降低图片质量重来，不要删图。
- **不要回读校验**：提交成功后不做 PDF 渲染或回读改稿；需要统计只在写入前打印数量。
- **并写冲突**：取回后不要穿插其他 Canvas 写入；提交前如有并发改动需重新取回。
- **只改正文**：含域段落（页眉页脚页码 `fldChar/instrText`）不要重建 run，避免页码域损坏。
