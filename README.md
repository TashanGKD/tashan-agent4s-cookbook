---
title: 他山科学智能实战手册
emoji: 🏔️
colorFrom: teal
colorTo: indigo
sdk: static
pinned: true
license: mit
---

<p align="center">
  <img src="assets/brand/cookbook-banner-16x9.png" alt="他山科学智能实战手册 · Tashan Agent4S Cookbook" width="100%" />
</p>

<h1 align="center">他山科学智能实战手册 · Tashan Agent4S Cookbook</h1>

<p align="center">
  面向科研与工程的开源 <strong>AI for Science</strong> 实战指南：从科学基座模型、第一性原理评测，到 Agentic RL 自主科学发现，配套魔搭灵感流一键复现，持续共建。
</p>

<p align="center">
  <a href="https://www.modelscope.cn/studios/Tashanworld/tashan-ai4s-cookbook?mode=full"><strong>在线全屏阅读（魔搭创空间）</strong></a> ·
  <a href="https://modelscope.cn/organization/Tashanworld"><strong>他山魔搭组织</strong></a> ·
  <a href="CONTRIBUTING.md"><strong>参与 PR 共建</strong></a> ·
  <a href="https://tashan.ac.cn/homepage/"><strong>他山官网</strong></a>
</p>

---

## 整体架构：GitHub 单源共建 × 魔搭生态分发

```text
GitHub 单一真源（TashanGKD/tashan-agent4s-cookbook）
  ├── 自动 CI 同步 ──► 魔搭创空间书站（全屏三栏连读、全文搜索、KaTeX 公式、代码高亮）
  ├── 按章发布 ──────► 魔搭灵感流 Gallery（单章可交互 .ipynb，免费 CPU/GPU 一键复现）
  └── 大文件解耦 ────► 魔搭模型库 / 数据集（模型权重与科学数据国内高速下载）
```

---

## 实战章节目录（持续更新）

| 章节 | 主题与标题 | 作者 | GitHub 原文 | 在线交互 |
| :--- | :--- | :--- | :--- | :--- |
| **第 01 章** | 科学数据也是一种语言：从 Sci-nanoGPT 到 AI Scientist 的开源实操 | **李瑀旸**（他山科学智能社区） | [阅读 Markdown](chapters/01-sci-nanogpt/content.md) | [魔搭灵感流](https://modelscope.cn/gallery/Tashanworld/Sci-nanoGPT) · [开源模型库](https://www.modelscope.cn/models/AstroYuYang/Sci-nanoGPT) |
| **第 02 章** | 创建自己的科学评测任务：从“造个彩虹”到 Harbor 纯本地闭环 | **欧仕刚**（他山科学智能社区） | [阅读 Markdown](chapters/02-harbor-eval/content.md) | [魔搭灵感流](https://www.modelscope.cn/gallery/Oscope/tashan-ai4r-course) |
| **第 03 章** | MolOpt-RL：一杯瑞幸，用 Agentic RL 训练一个药物分子优化 Agent | **林泽毅**（SwanLab） | [阅读 Markdown](chapters/03-molopt-rl/content.md) | [魔搭灵感流](https://modelscope.cn/gallery/Tashanworld/MolOpt-RL) · [原仓库](https://github.com/Zeyi-Lin/Agentic-RL-RDKit-PyTRIO) |
| **More** | 更多 AI for Science 实战专题持续收录中 | **欢迎提交 PR 共建** | [章节模板 `_template`](chapters/_template/) | [提交选题 Issue](https://github.com/TashanGKD/tashan-agent4s-cookbook/issues/new/choose) |

> **特邀作者署名声明**：第 03 章《MolOpt-RL》由 **林泽毅（SwanLab）** 原创撰写并开源发布，由他山科学智能社区整理合辑至本手册以便一站式连读，全部学术贡献与版权归原作者及 SwanLab 团队所有。

---

## 核心作者与贡献者

| 作者 | 所属机构 / 团队 | 贡献章节 | 主页 |
| :--- | :--- | :--- | :--- |
| **李瑀旸** | 他山科学智能社区 | 第 01 章 · Sci-nanoGPT | [GitHub](https://github.com/Yu-Yang-Li) · [魔搭](https://modelscope.cn/profile/AstroYuYang) |
| **欧仕刚** | 他山科学智能社区 | 第 02 章 · Harbor 科学评测 | [魔搭](https://modelscope.cn/profile/Oscope) |
| **林泽毅** | SwanLab | 第 03 章 · MolOpt-RL | [GitHub](https://github.com/Zeyi-Lin) · [SwanLab](https://swanlab.cn/@ZeyiLin) |

完整贡献者墙与 PR 参与方式见线上书站「**社区共建**」页及 [`CONTRIBUTING.md`](CONTRIBUTING.md)。

---

## 仓库目录与本地预览

```text
tashan-agent4s-cookbook/
├── chapters/
│   ├── _template/             # 新作者复制即用的 PR 模板
│   ├── 01-sci-nanogpt/        # 第 01 章源稿与 meta.json
│   ├── 02-harbor-eval/        # 第 02 章源稿、Markdown 与 meta.json
│   └── 03-molopt-rl/          # 第 03 章源稿与 meta.json
├── contributors/
│   ├── authors.json           # 核心作者与共建者卡片数据
│   ├── github.json            # GitHub PR 贡献者记录
│   └── avatars/               # 本地托管头像
├── scripts/
│   ├── build_site.py          # 从 chapters/*/ 自动构建书站、目录、索引与防缓存 hash
│   ├── check_site.py          # PR 质量门禁（Schema、断图、公式、密钥扫描）
│   └── deploy_modelscope.py   # GitHub Actions 自动同步部署至魔搭创空间
├── assets/                    # 静态书站前端（零构建依赖、内置离线 KaTeX）
├── content/                   # 构建产物（manifest.json、search-index.json、rendered/）
└── index.html                 # 静态书站入口
```

本地构建与预览（仅需 Python 3.10+，无需 Node.js 或第三方包）：

```bash
python scripts/build_site.py
python scripts/check_site.py
python -m http.server 8000 --bind 127.0.0.1
```

在仓库 Settings → Secrets 中配置 `MODELSCOPE_API_KEY` 后，每次向 `main` 合入 PR 都会自动校验并部署更新至 [魔搭创空间](https://www.modelscope.cn/studios/Tashanworld/tashan-ai4s-cookbook?mode=full)。
