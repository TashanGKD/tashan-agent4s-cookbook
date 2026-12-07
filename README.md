---
domain:
- scientific-computing
tags:
- AI4Science
- Cookbook
- nanoGPT
- Harbor
- Agentic-RL
- SwanLab
- Tashanworld
license: MIT
deployspec:
  entry_file: index.html
---

# 他山科学智能实战手册（Tashan AI4S Cookbook）

由 **[他山科学智能社区（Tashanworld）](https://modelscope.cn/organization/Tashanworld)** 组织整理与托管的开源 AI for Science 实战电子书创空间，对标魔搭紫皮书三栏沉浸阅读体验，将三篇核心实操按「**建科学基座 → 造科学评测 → 训 Agentic RL 智能体**」串联成册。

## 章节目录与作者署名

| 章节 | 篇目与标题 | 原创作者 / 机构 | 原始交互入口 |
|---|---|---|---|
| **第 01 章** | 科学数据也是一种语言：从 Sci-nanoGPT 到 AI Scientist 的开源实操 | **AstroYuYang**（他山科学智能社区） | [魔搭灵感流](https://modelscope.cn/gallery/Tashanworld/Sci-nanoGPT) · [魔搭仓库](https://www.modelscope.cn/models/AstroYuYang/Sci-nanoGPT) |
| **第 02 章** | 创建自己的科学评测任务：从“造个彩虹”到 Harbor 纯本地闭环 | **Oscope**（他山 × 魔搭 AI for Research） | [魔搭灵感流](https://www.modelscope.cn/gallery/Oscope/tashan-ai4r-course) |
| **第 03 章** | MolOpt-RL：一杯瑞幸，用 Agentic RL 训练一个药物分子优化 Agent | **林泽毅（SwanLab）** | [飞书原文](https://rcnpx636fedp.feishu.cn/wiki/KuJmwYYogipSqxki7tqcS8NHnff) · [GitHub](https://github.com/Zeyi-Lin/Agentic-RL-RDKit-PyTRIO) · [SwanLab 曲线](https://swanlab.cn/@ZeyiLin/pytrio-molopt-agent/runs/7sdd2nl8) |

> **署名声明**：第 3 章《MolOpt-RL》由 **林泽毅（SwanLab）** 原创撰写并开源发布，由他山科学智能社区管理员账号整理合辑至本创空间以方便连读，全部版权与学术贡献归原作者及 SwanLab 团队所有。

## 后续新增章节

1. 将新章 HTML 放入 `chapters/chapter-0X.html`、配图放入 `media/chX/`；
2. 在 `content/manifest.json` 的 `chapters` 数组中追加一条配置（含作者、所属机构与原版灵感流链接），同步更新 `content/search-index.json`；
3. 推送到 `master` 分支并触发静态创空间部署即可生效。
