<p align="right">English · <a href="README.md">简体中文</a></p>

<div align="center">
  <img src="assets/brand/cookbook-banner-16x9.png" alt="Tashan Agent4S Cookbook — 他山绿皮书 · 科学智能实战手册" width="100%" />
  <h1>他山绿皮书 · 科学智能实战手册</h1>
  <h3>Tashan Agent4S Cookbook</h3>
  <p><strong>与科学探索者同行</strong></p>
  <p>Written by the Tashan AI for Science community — hands-on code, experiment logs, and runnable ModelScope Notebooks across scientific domains.</p>
  <p>
    <a href="https://modelscope.cn/gallery/Tashanworld/tashan-agent4s-cookbook"><img src="https://img.shields.io/badge/Read_Online-ModelScope-0D696D?style=flat-square" alt="Read online on ModelScope"></a>
    <a href="https://github.com/TashanGKD/tashan-agent4s-cookbook/stargazers"><img src="https://img.shields.io/github/stars/TashanGKD/tashan-agent4s-cookbook?style=flat-square&amp;color=0D696D" alt="GitHub stars"></a>
    <a href="https://github.com/TashanGKD/tashan-agent4s-cookbook/network/members"><img src="https://img.shields.io/github/forks/TashanGKD/tashan-agent4s-cookbook?style=flat-square&amp;color=0D696D" alt="GitHub forks"></a>
    <a href="https://github.com/TashanGKD/tashan-agent4s-cookbook/actions/workflows/ci-deploy.yml"><img src="https://img.shields.io/github/actions/workflow/status/TashanGKD/tashan-agent4s-cookbook/ci-deploy.yml?branch=main&amp;style=flat-square&amp;label=CI" alt="CI Status"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-MITNC--1.0-0D696D?style=flat-square" alt="MITNC-1.0"></a>
  </p>
  <p>
    <a href="#start">Read Online</a> ·
    <a href="#contents">Contents</a> ·
    <a href="#contribute">Contribute</a> ·
    <a href="#authors">Authors</a> ·
    <a href="#license">License</a> ·
    <a href="https://tashan.ac.cn/homepage/">Tashan Website</a>
  </p>
</div>

---

<a id="start"></a>

## Read Online & Local Preview

### Read Online

**[Read the cookbook on ModelScope Gallery →](https://modelscope.cn/gallery/Tashanworld/tashan-agent4s-cookbook)** · [Full course on Developer Practice](https://modelscope.cn/posts/440084) · [Studio reader](https://www.modelscope.cn/studios/Tashanworld/tashan-agent4s-cookbook?mode=full) · [Tashanworld on ModelScope](https://modelscope.cn/organization/Tashanworld)

Gallery and Studio share one reader. Deploying a new Studio version updates the homepage, contents, and chapter text at both entry points. Readers can search the book, adjust the font size, copy code, and open each chapter's runnable ModelScope Notebook. [Gallery entry file](gallery/index.html)

### Local Preview

Static preview (Python 3.10+ only):

```bash
git clone https://github.com/TashanGKD/tashan-agent4s-cookbook.git
cd tashan-agent4s-cookbook
python -m http.server 8000 --bind 127.0.0.1
```

With local views & comments backend (`http://127.0.0.1:7860`):

```bash
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 7860 --no-access-log
```

Open [http://127.0.0.1:7860](http://127.0.0.1:7860) in your browser (`http://127.0.0.1:8000` for static preview), and press `Ctrl+C` to stop the server.

<a id="contents"></a>

## Contents

Chapters are organized into three parts: **Models**, **Evaluation**, and **Training**. Chapter text is currently in Chinese; click any chapter to read on GitHub or launch its runnable Notebook on ModelScope.

| Chapter | Focus | Author | Notebook & Code |
| :--- | :--- | :--- | :--- |
| **Part 1 · Models (模型)** | | | |
| [01 · 科学数据也是一种语言：从 Sci-nanoGPT 到 AI Scientist 的开源实操](chapters/01-sci-nanogpt/content.md) | A 2-layer nanoGPT across 10 scientific domains, NASA TESS light curves, AutoResearch, and physics inversion | Li Yuyang (Tashan AI for Science) | [ModelScope Notebook](https://modelscope.cn/gallery/Tashanworld/Sci-nanoGPT) · [ModelScope repository](https://www.modelscope.cn/models/Tashanworld/Sci-nanoGPT-Cookbook) |
| **Part 2 · Evaluation (评测)** | | | |
| [02 · 创建自己的科学评测任务：从第一性原理验证到实验闭环](chapters/02-harbor-eval/content.md) | Three scientific tasks (rainbow ray tracing, chemistry figure reading, single-cell denoising), 20k+ trajectory audits, and local Harbor runs | osgood (Tashan AI for Science) | [ModelScope Notebook](https://modelscope.cn/gallery/Tashanworld/Harbor-Eval) |
| **Part 3 · Training (训练)** | | | |
| [03 · MolOpt-RL：一杯瑞幸，用 Agentic RL 训练一个药物分子优化 Agent](chapters/03-molopt-rl/content.md) | Zero local GPU, 20 PPO steps (¥13.52 total cost), combining PyTRIO and local RDKit to train a multi-turn lead-optimization agent | Lin Zeyi (情感机器) | [ModelScope Notebook](https://modelscope.cn/gallery/Tashanworld/MolOpt-RL) · [Companion Repo](https://github.com/TashanGKD/MolOpt-Agentic-RL) |

<a id="contribute"></a>

## Contribute

Contributions of reproducible AI-for-Science chapters (Markdown or `.ipynb`), errata, and topic proposals are welcome.

### Contribute with the Agent Skill (Recommended)

This repository ships a cross-agent contribution skill at [`.agents/skills/tashan-cookbook-contribute/SKILL.md`](.agents/skills/tashan-cookbook-contribute/SKILL.md). Agents that support `.agents/skills/` (Antigravity, Codex, Claude Code, Cursor) detect it automatically after cloning, or you can install it via:

```bash
npx skills add TashanGKD/tashan-agent4s-cookbook
```

### Manual Pull Request

Copy [`chapters/_template/`](chapters/_template/) to the next numbered directory, add your profile to [`contributors/authors.json`](contributors/authors.json), run `python scripts/build_site.py && python scripts/check_site.py`, and open a PR to `main`. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for details. Host large weights and scientific datasets on ModelScope and reference them via `modelscope download` rather than committing large binaries to GitHub.

<a id="authors"></a>

## Authors & Contributors

- **Li Yuyang (李瑀旸)**, Tashan AI for Science — PhD Candidate in Astrophysics, UCAS \| President, UCAS Tashan Association \| Co-founder, Tashan AI for Science \| CAS President's Scholarship · [GitHub](https://github.com/Yu-Yang-Li) · [ModelScope](https://modelscope.cn/profile/AstroYuYang)
- **osgood**, Tashan AI for Science — PhD Candidate in Theoretical Physics, Institute of Physics, Chinese Academy of Sciences \| IOP Director's Award \| DP Technology "Zhuiguang" Fellow \| Co-founder, Annealing Tech · [GitHub](https://github.com/Osgood001) · [ModelScope](https://modelscope.cn/profile/Oscope)
- **Lin Zeyi (林泽毅)**, 情感机器 — PhD Candidate in AI, Xidian University \| Recipient of the Xidian University President’s Award \| Product Lead, PyTRIO & SwanLab \| Co-founder, Emotion Machine · [GitHub](https://github.com/Zeyi-Lin) · [ModelScope](https://modelscope.cn/profile/testUser)

[View all contributors →](https://github.com/TashanGKD/tashan-agent4s-cookbook/graphs/contributors)

<details>
<summary><strong>Maintainer Notes: Build, Verification & Studio Sync</strong></summary>

After updating chapter content or metadata, rebuild and verify locally (Python 3.10+):

```bash
python scripts/build_site.py
python scripts/check_site.py
pytest tests -q
```

Pushes to `main` trigger [`.github/workflows/ci-deploy.yml`](.github/workflows/ci-deploy.yml), which verifies the build and backend API tests, then deploys to [ModelScope Docker Studio](https://www.modelscope.cn/studios/Tashanworld/tashan-agent4s-cookbook?mode=full) via [`scripts/deploy_modelscope.py`](scripts/deploy_modelscope.py) (prepending Docker Studio YAML metadata during deployment so the GitHub `README.md` stays clean). SQLite snapshots persist under `/mnt/workspace/greenbook`.

</details>

<a id="license"></a>

## License

Released under the [MITNC-1.0](LICENSE). External models, datasets, and tools referenced in the chapters remain under their respective licenses. Bundled static components keep their original licenses (KaTeX · MIT; Noto Serif SC and Newsreader · SIL OFL 1.1).
