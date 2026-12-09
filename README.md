<p align="right"><a href="README_EN.md">English</a> · 简体中文</p>

<div align="center">
  <img src="assets/brand/cookbook-banner-16x9.png" alt="他山绿皮书 · 科学智能实战手册（Tashan Agent4S Cookbook）" width="100%" />
  <h1>他山绿皮书 · 科学智能实战手册</h1>
  <h3>Tashan Agent4S Cookbook</h3>
  <p><strong>与科学探索者同行</strong></p>
  <p>由他山科学智能社区编写，整合不同科研领域的实操源码、实验记录和魔搭 Notebook。</p>
  <p>
    <a href="https://modelscope.cn/gallery/Tashanworld/tashan-agent4s-cookbook"><img src="https://img.shields.io/badge/在线阅读-ModelScope-0D696D?style=flat-square" alt="在线阅读"></a>
    <a href="https://github.com/TashanGKD/tashan-agent4s-cookbook/stargazers"><img src="https://img.shields.io/github/stars/TashanGKD/tashan-agent4s-cookbook?style=flat-square&amp;color=0D696D" alt="GitHub stars"></a>
    <a href="https://github.com/TashanGKD/tashan-agent4s-cookbook/network/members"><img src="https://img.shields.io/github/forks/TashanGKD/tashan-agent4s-cookbook?style=flat-square&amp;color=0D696D" alt="GitHub forks"></a>
    <a href="https://github.com/TashanGKD/tashan-agent4s-cookbook/actions/workflows/ci-deploy.yml"><img src="https://img.shields.io/github/actions/workflow/status/TashanGKD/tashan-agent4s-cookbook/ci-deploy.yml?branch=main&amp;style=flat-square&amp;label=CI" alt="CI Status"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-0D696D?style=flat-square" alt="MIT License"></a>
  </p>
  <p>
    <a href="#start">在线阅读</a> ·
    <a href="#contents">章节目录</a> ·
    <a href="#contribute">参与投稿</a> ·
    <a href="#authors">作者与贡献者</a> ·
    <a href="#license">开源协议</a> ·
    <a href="https://tashan.ac.cn/homepage/">他山官网</a>
  </p>
</div>

---

<a id="start"></a>

## 在线阅读与本地预览

### 在线阅读

**[在魔搭灵感流阅读《他山绿皮书》 →](https://modelscope.cn/gallery/Tashanworld/tashan-agent4s-cookbook)** · [开发者实践课程全文](https://modelscope.cn/posts/440084) · [创空间阅读版](https://www.modelscope.cn/studios/Tashanworld/tashan-agent4s-cookbook?mode=full) · [他山魔搭组织](https://modelscope.cn/organization/Tashanworld)

灵感流和创空间共用同一个阅读器。创空间部署新版本后，灵感流会直接显示更新后的首页、目录和正文。读者可以搜索全书、调整字号、复制代码，也可以从各章打开配套的魔搭 Notebook。[灵感流入口文件](gallery/index.html)

### 本地预览

快速预览正文（纯静态，仅需 Python 3.10+）：

```bash
git clone https://github.com/TashanGKD/tashan-agent4s-cookbook.git
cd tashan-agent4s-cookbook
python -m http.server 8000 --bind 127.0.0.1
```

若需要本地同时启用浏览量统计与评论接口（端口 `7860`）：

```bash
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 7860 --no-access-log
```

在浏览器打开 [http://127.0.0.1:7860](http://127.0.0.1:7860)（静态模式打开 `http://127.0.0.1:8000`），按 `Ctrl+C` 停止服务。若需运行各章实验，按章节说明准备环境、数据或模型文件即可。

<a id="contents"></a>

## 章节目录

全书按 **模型、评测、训练** 三个大章组织。点击章节标题可在 GitHub 直接看原文，也可以打开对应的魔搭灵感流 Notebook 在线运行。

| 章节 | 关键内容 | 作者 | 魔搭与源码 |
| :--- | :--- | :--- | :--- |
| **第一篇　模型** | | | |
| [01 · 科学数据也是一种语言：从 Sci-nanoGPT 到 AI Scientist 的开源实操](chapters/01-sci-nanogpt/content.md) | 2 层 nanoGPT 跑通 10 个科学领域，接入 NASA TESS 实测光变、AutoResearch 自动调参与物理反演 | 李瑀旸（他山科学智能社区） | [魔搭灵感流 Notebook](https://modelscope.cn/gallery/Tashanworld/Sci-nanoGPT) · [代码与数据下载](https://github.com/TashanGKD/tashan-agent4s-cookbook/blob/main/chapters/01-sci-nanogpt/content.md#下载与运行) |
| **第二篇　评测** | | | |
| [02 · 创建自己的科学评测任务：从第一性原理验证到实验闭环](chapters/02-harbor-eval/content.md) | 拆解物理彩虹模拟、化学读图与生物单细胞去噪三道真题，结合 2 万余次轨迹审计与本地 Harbor 实操 | osgood（他山科学智能社区） | [魔搭灵感流 Notebook](https://modelscope.cn/gallery/Tashanworld/Harbor-Eval) |
| **第三篇　训练** | | | |
| [03 · MolOpt-RL：一杯瑞幸，用 Agentic RL 训练一个药物分子优化 Agent](chapters/03-molopt-rl/content.md) | 不用本地显卡，20 步 PPO、总花费 ¥13.52，结合 PyTRIO 与本地 RDKit 训出多轮药物分子优化智能体 | 林泽毅（情感机器） | [魔搭灵感流 Notebook](https://modelscope.cn/gallery/Tashanworld/MolOpt-RL) · [配套仓库](https://github.com/TashanGKD/MolOpt-Agentic-RL) |

<a id="contribute"></a>

## 参与投稿

如果你有一篇跑通了代码和实验的科学智能笔记（Markdown 或 Jupyter `.ipynb`），或者在阅读中发现了代码、公式、链接问题，都可以通过 PR 或 Issue 参与维护。

| 贡献方式 | 建议提供的内容 |
| :--- | :--- |
| **新增实战章节** | 跑通实验的 Markdown / `.ipynb` 正文、配图、复现条件与魔搭灵感流 Notebook 链接 |
| **内容勘误与补充** | 所在章节、具体问题、报错信息或新的复现记录（[提交勘误](https://github.com/TashanGKD/tashan-agent4s-cookbook/issues/new?template=errata-feedback.yml)） |
| **选题建议** | 希望补充的科研领域、工具或评测基准（[提选题](https://github.com/TashanGKD/tashan-agent4s-cookbook/issues/new?template=new-chapter.yml)） |

### 用 Agent Skill 投稿（推荐）

本仓库内置跨平台投稿 Skill：[`.agents/skills/tashan-cookbook-contribute/SKILL.md`](.agents/skills/tashan-cookbook-contribute/SKILL.md)。克隆仓库后，Antigravity、Codex、Claude Code、Cursor 等助手会自动识别；也可以直接安装或把 Raw 链接交给任意 AI 助手：

```bash
npx skills add TashanGKD/tashan-agent4s-cookbook
```

### 手动提 PR 与大文件约定

- 复制 [`chapters/_template/`](chapters/_template/) 为下一个章节目录，在 [`contributors/authors.json`](contributors/authors.json) 补充署名与头像，跑完本地校验后向 `main` 提 PR；完整步骤见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。
- 模型权重和大型科学数据集统一托管在魔搭社区，正文里留 `modelscope download` 命令即可，不要把大文件提交到 GitHub。

<a id="authors"></a>

## 作者与贡献者

- **李瑀旸**（他山科学智能社区）— 中国科学院大学天体物理学博士生 \| 国科大他山协会会长 \| 他山科学智能社区联合创始人 \| 中科院院长奖获得者 · [GitHub](https://github.com/Yu-Yang-Li) · [魔搭](https://modelscope.cn/profile/AstroYuYang)
- **osgood**（他山科学智能社区）— 中国科学院物理研究所理论物理博士生 \| 物理所所长奖获得者 \| 深势科技“追光计划”成员 \| 退火科技联合创始人 · [GitHub](https://github.com/osgood001) · [魔搭](https://modelscope.cn/profile/Oscope)
- **林泽毅**（情感机器）— 西安电子科技大学人工智能博士生 \| 西电校长奖获得者 \| PyTRIO、SwanLab 产品负责人 \| 情感机器联合创始人 · [GitHub](https://github.com/Zeyi-Lin) · [魔搭](https://modelscope.cn/profile/testUser)

[查看全部贡献记录 →](https://github.com/TashanGKD/tashan-agent4s-cookbook/graphs/contributors)

<details>
<summary><strong>维护者说明：目录结构、构建校验与创空间同步</strong></summary>

```text
tashan-agent4s-cookbook/
├── .agents/skills/tashan-cookbook-contribute/  # AI 助手投稿 Skill
├── chapters/
│   ├── _template/             # 新章节模板
│   ├── 01-sci-nanogpt/        # 第一篇 · 模型
│   ├── 02-harbor-eval/        # 第二篇 · 评测
│   └── 03-molopt-rl/          # 第三篇 · 训练
├── contributors/              # authors.json、github.json、avatars/
├── media/                     # 封面图与各章配图（注意：media/ch3/ 被线上灵感流引用，勿删改路径）
├── scripts/                   # build_site.py、check_site.py、deploy_modelscope.py
├── assets/                    # 静态书站前端、本地字体与 KaTeX
├── content/                   # 构建产物（manifest.json、search-index.json、rendered/）
└── index.html
```

修改章节正文、元数据或作者信息后，先运行构建与门禁校验（仅需 Python 3.10+）：

```bash
python scripts/build_site.py
python scripts/check_site.py
pytest tests -q
```

`main` 分支合入后，[GitHub Actions 工作流](.github/workflows/ci-deploy.yml)会自动运行构建、静态校验与后端 API 测试；仓库配置 `MODELSCOPE_API_KEY` Secret 后，[`scripts/deploy_modelscope.py`](scripts/deploy_modelscope.py) 会校验目标创空间已开启 Docker 与 OAuth（`openid profile`），自动补上 Docker 创空间 `README.md` YAML 头信息并同步部署至 [Tashanworld/tashan-agent4s-cookbook](https://www.modelscope.cn/studios/Tashanworld/tashan-agent4s-cookbook?mode=full)。持久化 SQLite 快照默认保存在容器 `/mnt/workspace/greenbook` 目录。

</details>

<a id="license"></a>

## 开源协议

本仓库采用 [MIT License](LICENSE)。书中引用的外部模型、数据集与工具适用各自的开源协议；静态阅读站内置的第三方组件保留各自许可证（KaTeX · MIT，Noto Serif SC / Newsreader · SIL OFL 1.1）。
