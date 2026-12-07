# 参与共建《他山科学智能实战手册》

欢迎每一位科研工作者、算法工程师与开源社区开发者，把跑通的 AI for Science 实战经验沉淀到本手册中！

本仓库采用 **「GitHub 单源共建 → 魔搭创空间连读 + 魔搭灵感流交互 + 魔搭模型/数据集托管大文件」** 架构，你只需要提交标准 Pull Request，无需修改任何前端页面代码。

---

## 一、贡献方式一览

| 贡献类型 | 你需要做什么 | 适用场景 |
| --- | --- | --- |
| **新增完整实战章节** | 复制 `chapters/_template/` → 撰写教程 → 登记 `contributors/authors.json` → 提 PR | 分享一篇真实可复现的 AI4S 实操（模型、评测、Agent、物理/生物/化学/天文等） |
| **勘误与内容改进** | 直接修改 `chapters/<章节目录>/content.md` → 本地运行构建校验 → 提 PR | 修正公式、代码 Bug、补充对照实验或澄清文字 |
| **前端与工具链优化** | 修改 `index.html`、`assets/` 或 `scripts/` → 本地真机预览 → 提 PR | 排版优化、交互增强、构建脚本改进 |

---

## 二、5 分钟新增一章（标准 PR 流程）

### Step 1：Fork 并新建分支

```bash
git clone https://github.com/<你的用户名>/tashan-agent4s-cookbook.git
cd tashan-agent4s-cookbook
git checkout -b feat/ch04-your-topic
```

### Step 2：复制章节模板

将 `chapters/_template/` 复制一份，按两位数字序号命名，例如：

```text
chapters/04-protein-agent/
├── meta.json        # 章节元信息（标题、作者、魔搭灵感流链接、标签）
├── content.md       # 正文（支持 Markdown / LaTeX 公式 / 代码块 / 表格）
└── media/           # 本章配图与 16:9 封面（建议 WebP 或压缩 PNG，单图 ≤ 1 MB）
```

> **支持直接提交 Jupyter Notebook**：如果你习惯写 `.ipynb`，可以把 `notebook.ipynb` 放进章节目录，并在 `meta.json` 中设置 `"sourceType": "notebook"`、`"sourceFile": "notebook.ipynb"`，构建器会自动转换正文、代码单元、输出与图片。

### Step 3：登记作者卡片（上贡献者墙）

打开 [`contributors/authors.json`](contributors/authors.json)，追加你的信息并把头像放到 `contributors/avatars/`（正方形 ≥ 200×200px，JPG/PNG/SVG 均可）：

```json
{
  "id": "your-github-id",
  "name": "你的名字",
  "handle": "your-github-id",
  "role": "第 04 章作者",
  "affiliation": "他山科学智能社区（或你的机构/团队）",
  "bio": "一句话介绍你的研究方向或开源项目。",
  "avatar": "contributors/avatars/your-id.jpg",
  "chapters": ["chapter-4"],
  "links": [
    { "type": "github", "label": "GitHub", "url": "https://github.com/your-github-id" },
    { "type": "modelscope", "label": "魔搭主页", "url": "https://modelscope.cn/profile/your-ms-id" }
  ]
}
```

### Step 4：配套魔搭灵感流与大文件托管

1. **禁止将大文件提交到 GitHub**：模型权重（`.pt` / `.safetensors`）、大型数据集（`.fits` / `.h5` / `.parquet`）请统一托管至**魔搭模型库 / 数据集**，正文和代码中用 `modelscope download` 命令一键拉取。
2. **配套魔搭灵感流（Gallery）**：建议同步把本章可交互 `.ipynb` 发布到魔搭灵感流（如 `Tashanworld/<项目名>` 或个人账号灵感流），并把链接填进 `meta.json` 的 `galleryUrl`，这样读者既能在创空间书站沉浸连读，也能一键打开魔搭免费算力复现。

### Step 5：本地构建、校验并提交 PR

仅需 Python 3.10+（零第三方依赖）：

```bash
python scripts/build_site.py
python scripts/check_site.py
python -m http.server 8000 --bind 127.0.0.1
```

在浏览器打开 `http://127.0.0.1:8000` 核对：
- 首页卡片、作者署名与 16:9 封面清晰无裁切；
- 章节正文公式、表格、代码高亮、配图均可正常加载；
- 「贡献者与共建」页中你的作者卡片与链接正确。

确认无误后提交包含源稿与构建产物的 Commit 并发起 Pull Request。PR 触发 GitHub Actions 自动验收，合并 `main` 后将自动同步部署至魔搭创空间。

---

## 三、内容质量与合规底线

- **真实可复现**：代码、运行结果与图表必须来自实际运行，标清硬件环境、数据口径与局限性。
- **尊重原创与开源协议**：引用或整理第三方开源作品须明确署名与出处，严禁提交未授权材料。
- **严禁泄露凭证**：任何文件均不得包含 API Key、Access Token、密码或私有数据（`check_site.py` 会自动扫描拦截）。
