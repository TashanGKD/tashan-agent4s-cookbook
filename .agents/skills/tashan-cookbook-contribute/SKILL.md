---
name: tashan-cookbook-contribute
description: >-
  将本地 Markdown 笔记、Jupyter Notebook（.ipynb）、论文复现仓库或飞书文档整理为
  《他山绿皮书》（科学智能实战手册，TashanGKD/tashan-agent4s-cookbook）的新章节并提交 PR。
  在用户说“投稿他山绿皮书”“投稿他山手册”“把这篇笔记加到 cookbook”“新增一章并提 PR”或维护章节勘误时使用。
---

# 他山绿皮书（科学智能实战手册）· 投稿 Skill

把一篇跑通了代码和实验的科学智能笔记，整理为 `TashanGKD/tashan-agent4s-cookbook` 的标准章节目录，完成本地构建、门禁校验、视觉核查与 PR 提交。

## 适用输入

- Markdown 正文（`.md`）及本地配图目录
- Jupyter Notebook（`.ipynb`，含代码单元格与实测输出）
- 开源仓库说明或经授权整理的外部开源教程（须明确标注原作者与出处）

## 工作流程

### 1. 先确认基础信息（不猜测、不编造）

开始改文件前，先向作者核对缺失项：
- **章节标题**与**简短标题**（用于首页列表与侧边栏）
- **作者署名**（优先使用真实中文名）与**所属社区/机构**（社区成员填 `他山科学智能社区`；外部或特邀原作者填原团队名，例如 `SwanLab`）
- **头像与主页链接**（GitHub / 魔搭主页 / 个人站）
- **魔搭灵感流链接**（`galleryUrl`）以及托管在魔搭模型库/数据集的大文件链接（如有）
- **原创或外部作者署名**：在 `author`、`affiliation`、`contributors/authors.json` 及 `links` 中如实写明作者署名、机构与原始仓库链接，无需在正文顶部添加额外版权声明框

### 2. 确定章节编号并创建目录

查看仓库 `chapters/` 下已有目录（跳过 `_template`），取下一个两位序号，例如 `chapters/04-protein-folding/`：

```text
chapters/04-protein-folding/
├── meta.json        # 章节元数据
├── content.md       # 或 notebook.ipynb（见下方 sourceType）
└── ...
media/
├── covers/ch04.webp # 16:9 封面（推荐 960×540 WebP，≤ 200 KB）
└── ch4/             # 本章正文配图（单图建议 ≤ 1 MB，优先 WebP/SVG）
```

不要删除或挪动其他章节已有图片（例如 `media/ch3/` 被线上魔搭灵感流直接引用）。

### 3. 编写 `meta.json`

参考 `chapters/_template/meta.json` 填写完整字段：
- `id`: `"chapter-04"` 或 `"chapter-4"`（保持全仓唯一，如 `chapter-4`）
- `num`: `"04"`，`order`: `4`
- `group`: 所属大章分组（目前为 `"模型"`、`"评测"`、`"训练"`，也可按需新增大章名）
- `part`: 领域短标（如 `"蛋白质设计 · 结构预测"`）
- `title` / `shortTitle` / `cardTitle` / `cardSummary` / `subtitle`
- `authorId`: 必须与 `contributors/authors.json` 中的 `id` 一致
- `author` / `affiliation`
- `cover`: `"media/covers/ch04.webp"`
- `galleryUrl`: 对应魔搭灵感流地址
- `sourceType`: `"markdown"`（对应 `content.md`）或 `"notebook"`（对应 `notebook.ipynb`）
- `sourceFile`: `"content.md"` 或 `"notebook.ipynb"`
- `signalLabel` / `signalMetric`: 首页物理曲线区显示的短标签（1 句说明实验曲线 + 关键实测口径）
- `links`: 章节页头外部入口按钮数组（至少保留 `魔搭灵感流` 为 `primary: true`）

### 4. 处理正文、图片与大文件

- **图片路径**：正文中的相对路径指向 `../../media/ch4/<图名>`，确保在 GitHub 直接浏览 Markdown 与静态书站渲染下都能正常显示。
- **数学公式**：行内用 `$...$`，独立公式用成对 `$$...$$`；超过一行的多项目公式使用 `\begin{aligned}...\end{aligned}` 换行，避免窄屏横向溢出。
- **严禁提交大文件与密钥**：
  - 模型权重（`.pt` / `.safetensors` / `.bin`）和大型科学数据集（`.fits` / `.h5` / `.parquet`）不要进 GitHub，上传到魔搭模型库或数据集，在正文留 `modelscope download` 命令。
  - 严禁出现 API Key、Access Token、密码或私有路径。
- **文字润色原则**：保留科学术语、真实数据和作者原本口吻；删掉空洞开场、营销套话和机械排比，不编造未运行的实验结果。

### 5. 登记作者信息

在 `contributors/authors.json` 末尾追加作者条目（若作者已在列表中，只把新章节 `id` 追加进 `chapters` 数组），并把正方形头像（建议 ≥ 200×200）放到 `contributors/avatars/`。

### 6. 本地构建、门禁校验与页面核对

在仓库根目录执行（仅需 Python 3.10+）：

```bash
python scripts/build_site.py
python scripts/check_site.py
```

必须看到 `[PASS]`（0 断图、0 失衡公式、0 密钥泄漏）才能进入下一步。然后启动本地静态预览并检查页面渲染：

```bash
python -m http.server 8000 --bind 127.0.0.1
```

在浏览器核对：
1. 首页首屏目录、封面图切换与章节目录卡片无裁切、无错字；
2. 新章节阅读页的标题、作者署名、公式、表格、代码高亮和配图全部正常；
3. 「作者与投稿」页中的作者条目和链接正确。

### 7. 提交分支并发起 Pull Request

```bash
git checkout -b feat/ch04-your-topic
git add chapters/04-your-topic media/ contributors/ content/ index.html assets/app.js
git commit -m "feat(ch04): add <章节简短主题>"
git push -u origin feat/ch04-your-topic
```

向 `TashanGKD/tashan-agent4s-cookbook` 的 `main` 分支发起 PR，按 `.github/PULL_REQUEST_TEMPLATE.md` 勾选核对项。合入 `main` 后，GitHub Actions 会自动校验并同步更新魔搭创空间。
