# 新章节 PR 模板（`_template`）

1. 复制本目录并按序号重命名，例如 `chapters/04-protein-agent/`（下划线开头的 `_template` 不会进入正式构建）。
2. 修改 `meta.json`，把配图与 16:9 封面放入本目录的 `media/`（建议 WebP / PNG，单图 ≤ 1 MB）。
3. 撰写 `content.md`（或直接放入 Jupyter `.ipynb` 并在 `meta.json` 中设置 `"sourceType": "notebook"`）。
4. 在根目录 `contributors/authors.json` 追加你的作者卡片信息（含头像与主页链接）。
5. 本地运行校验命令并提交 Pull Request：

```bash
python scripts/build_site.py
python scripts/check_site.py
```
