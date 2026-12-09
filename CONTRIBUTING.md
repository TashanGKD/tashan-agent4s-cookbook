# 投稿说明

如果你有一篇跑通了代码和实验的科学智能笔记（Markdown 或 Jupyter `.ipynb`），可以直接用本仓库内置的 **Agent Skill** 让 AI 助手整理并提 PR，也可以手动按模板提交。正文、构建脚本和静态页面都在同一个仓库里，投稿不需要改前端代码。

---

## 方式一：用 Agent Skill 投稿（推荐）

仓库内置了标准 Skill 文件：[`.agents/skills/tashan-cookbook-contribute/SKILL.md`](.agents/skills/tashan-cookbook-contribute/SKILL.md)。

- **克隆本仓库后**：Antigravity、Codex、Cursor、Claude Code 等支持 `.agents/skills/` 的工具会自动发现 `tashan-cookbook-contribute`。
- **全局安装**：
  ```bash
  npx skills add TashanGKD/tashan-agent4s-cookbook
  ```
- **任意 AI 助手直接读取**：直接把下面这句话发给你的助手即可：
  ```text
  请先阅读 https://raw.githubusercontent.com/TashanGKD/tashan-agent4s-cookbook/main/.agents/skills/tashan-cookbook-contribute/SKILL.md ，按步骤把我本地的 Markdown / Notebook 整理成他山绿皮书的新章节，跑完构建校验后帮我提 PR。
  ```

---

## 方式二：手动提交 PR

### 1. Fork 并切分支

```bash
git clone https://github.com/<你的用户名>/tashan-agent4s-cookbook.git
cd tashan-agent4s-cookbook
git checkout -b feat/ch04-your-topic
```

### 2. 复制章节模板

把 `chapters/_template/` 复制成下一个序号目录，例如 `chapters/04-protein-agent/`：

```text
chapters/04-protein-agent/
├── meta.json        # 所属大章（模型 / 评测 / 训练）、标题、作者、魔搭灵感流链接、标签
└── content.md       # 正文（支持 Markdown / LaTeX / 代码块 / 表格）
```

如果正文是 Jupyter `.ipynb`，直接把 `notebook.ipynb` 放进章节目录，并在 `meta.json` 里设置 `"sourceType": "notebook"`、`"sourceFile": "notebook.ipynb"`。正文配图放 `media/ch4/`，16:9 封面放到 `media/covers/ch04.webp`（建议单图 ≤ 1 MB）。

### 3. 登记作者信息

打开 [`contributors/authors.json`](contributors/authors.json)，补上你的姓名、简介、头像路径（头像放 `contributors/avatars/`，正方形 ≥ 200×200）和主页链接。

### 4. 大文件与魔搭灵感流

- 模型权重（`.pt` / `.safetensors`）和大型科学数据集（`.fits` / `.h5` / `.parquet`）不要提交到 GitHub，上传到魔搭模型库或数据集，正文里留一行 `modelscope download` 命令。
- 课程优先发布到魔搭灵感流的[开发者实践](https://modelscope.cn/spotlight)，以课程页作为主要分享入口。已有创空间可继续提供完整阅读体验。
- 可交互 `.ipynb` 发布到魔搭灵感流后，把链接填进 `meta.json` 的 `galleryUrl`。

### 5. 本地构建、校验与预览

仅需 Python 3.10+：

```bash
python scripts/build_site.py
python scripts/check_site.py
python -m http.server 8000 --bind 127.0.0.1
```

在浏览器打开 `http://127.0.0.1:8000`，检查首页卡片、新章节公式/表格/配图以及「作者与投稿」页无异常后，提交 Commit 并发起 Pull Request。

---

## 内容约定

- **真实可复现**：代码、运行输出和图表需来自实际运行，标清硬件条件与数据口径。
- **标明出处**：整理或引用第三方开源内容须注明原作者与原始链接，不提交未授权材料。
- **不留凭证**：任何文件均不得包含 API Key、Token、密码或私有路径（`check_site.py` 会自动扫描拦截）。
