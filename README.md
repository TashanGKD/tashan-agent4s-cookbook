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
  由他山科学智能社区与合作作者编写，整理天文、物理评测、药物分子优化等方向的源码、实验记录和魔搭 Notebook。
</p>

<p align="center">
  <a href="https://www.modelscope.cn/studios/Tashanworld/tashan-ai4s-cookbook?mode=full"><strong>在线阅读（魔搭创空间）</strong></a> ·
  <a href="https://modelscope.cn/organization/Tashanworld"><strong>他山魔搭组织</strong></a> ·
  <a href=".agents/skills/tashan-cookbook-contribute/SKILL.md"><strong>投稿 Skill</strong></a> ·
  <a href="CONTRIBUTING.md"><strong>投稿说明</strong></a> ·
  <a href="https://tashan.ac.cn/homepage/"><strong>他山官网</strong></a>
</p>

---

## 章节目录

| 章节 | 标题 | 作者 | 原文 | 魔搭与源码 |
| :--- | :--- | :--- | :--- | :--- |
| **第 01 章** | 科学数据也是一种语言：从 Sci-nanoGPT 到 AI Scientist 的开源实操 | **李瑀旸**（他山科学智能社区） | [content.md](chapters/01-sci-nanogpt/content.md) | [魔搭灵感流](https://modelscope.cn/gallery/Tashanworld/Sci-nanoGPT) · [开源模型库](https://www.modelscope.cn/models/AstroYuYang/Sci-nanoGPT) |
| **第 02 章** | 创建自己的科学评测任务：从“造个彩虹”到 Harbor 纯本地闭环 | **欧仕刚**（他山科学智能社区） | [content.md](chapters/02-harbor-eval/content.md) | [魔搭灵感流](https://modelscope.cn/gallery/Oscope/tashan-ai4r-course) |
| **第 03 章** | MolOpt-RL：一杯瑞幸，用 Agentic RL 训练一个药物分子优化 Agent | **林泽毅**（SwanLab） | [content.md](chapters/03-molopt-rl/content.md) | [魔搭灵感流](https://modelscope.cn/gallery/Tashanworld/MolOpt-RL) · [原仓库](https://github.com/Zeyi-Lin/Agentic-RL-RDKit-PyTRIO) |

> 第 03 章《MolOpt-RL》由 **林泽毅（SwanLab）** 原创撰写并开源发布，由他山科学智能社区整理收入本手册，内容与成果归原作者及 SwanLab 团队所有。

---

## 投稿与使用投稿 Skill

本仓库内置跨平台 Agent Skill：[`.agents/skills/tashan-cookbook-contribute/SKILL.md`](.agents/skills/tashan-cookbook-contribute/SKILL.md)。克隆仓库后，Antigravity、Codex、Claude Code、Cursor 等助手会自动识别；也可以直接安装或把 Raw 链接交给任意 AI 助手：

```bash
npx skills add TashanGKD/tashan-agent4s-cookbook
```

详细步骤和手动提 PR 说明见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。模型权重和大型科学数据集统一托管在魔搭社区，正文里留 `modelscope download` 命令即可，不要传大文件到 GitHub。

---

## 仓库结构与本地预览

```text
tashan-agent4s-cookbook/
├── .agents/skills/tashan-cookbook-contribute/  # AI 助手投稿 Skill
├── chapters/
│   ├── _template/             # 新章节模板
│   ├── 01-sci-nanogpt/
│   ├── 02-harbor-eval/
│   └── 03-molopt-rl/
├── contributors/              # authors.json、github.json、avatars/
├── scripts/                   # build_site.py、check_site.py、deploy_modelscope.py
├── assets/                    # 静态书站前端与本地字体、KaTeX
├── content/                   # 构建产物（manifest.json、search-index.json、rendered/）
└── index.html
```

本地构建与预览（仅需 Python 3.10+）：

```bash
python scripts/build_site.py
python scripts/check_site.py
python -m http.server 8000 --bind 127.0.0.1
```

在仓库 Settings → Secrets 中配置 `MODELSCOPE_API_KEY` 后，合入 `main` 的 PR 会自动通过 GitHub Actions 校验并同步至 [魔搭创空间](https://www.modelscope.cn/studios/Tashanworld/tashan-ai4s-cookbook?mode=full)。
