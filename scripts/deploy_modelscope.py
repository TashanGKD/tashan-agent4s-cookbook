"""Sync this GitHub repository to ModelScope static Studio and trigger deploy.

Keeps GitHub's README.md free of ModelScope Studio YAML frontmatter by
prepending the static Studio frontmatter only on the Studio deployment branch
(mirroring modelscope/ms-cookbook's deploy pattern).

Usage (GitHub Actions or local):
  MODELSCOPE_API_KEY=... MODELSCOPE_STUDIO=Tashanworld/tashan-ai4s-cookbook python scripts/deploy_modelscope.py
"""
from __future__ import annotations

import json
import os
import shutil
import ssl
import stat
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

STUDIO_FRONTMATTER = """---
title: 他山绿皮书 · 科学智能实战手册
emoji: 🏔️
colorFrom: teal
colorTo: indigo
sdk: static
pinned: true
license: mit
---

"""

EXCLUDE_TOP_LEVEL = {".github"}


def _redact(text: str, secret: str) -> str:
    return text.replace(secret, "***") if secret else text


def _git_ssl_flags() -> list[str]:
    flags = ["-c", "http.version=HTTP/1.1"]
    ca = os.environ.get("MODELSCOPE_CA_BUNDLE", "").strip()
    if not ca:
        try:
            import certifi  # type: ignore

            ca = certifi.where()
        except Exception:
            ca = ""
    if ca and Path(ca).exists():
        flags.extend(["-c", "http.sslBackend=openssl", "-c", f"http.sslCAInfo={ca}"])
    return flags


def run(args: list[str], cwd: Path = ROOT, secret: str = "") -> str:
    p = subprocess.run(
        args,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = ((p.stdout or "") + "\n" + (p.stderr or "")).strip()
    out = _redact(out, secret)
    if p.returncode != 0:
        raise RuntimeError(f"Command failed ({p.returncode}): {out}")
    return out


def _ssl_context() -> ssl.SSLContext:
    for env_key in ("MODELSCOPE_CA_BUNDLE", "SSL_CERT_FILE"):
        ca = os.environ.get(env_key, "").strip()
        if ca and Path(ca).exists():
            return ssl.create_default_context(cafile=ca)
    try:
        import certifi  # type: ignore

        ca = certifi.where()
        if ca and Path(ca).exists():
            return ssl.create_default_context(cafile=ca)
    except Exception:
        pass
    return ssl.create_default_context()


def _rmtree_force(path: Path) -> None:
    def _on_error(func, p, _exc_info):
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass

    if path.exists():
        shutil.rmtree(path, onerror=_on_error)


def main() -> int:
    token = os.environ.get("MODELSCOPE_API_KEY", "").strip()
    studio = os.environ.get("MODELSCOPE_STUDIO", "Tashanworld/tashan-ai4s-cookbook").strip()
    if not token:
        print("MODELSCOPE_API_KEY is not set; skipping Studio deployment.")
        return 0

    commit = run(["git", "rev-parse", "HEAD"], cwd=ROOT)
    author_name = run(["git", "log", "-1", "--format=%an"], cwd=ROOT) or "Tashan Cookbook Bot"
    author_email = run(["git", "log", "-1", "--format=%ae"], cwd=ROOT) or "actions@users.noreply.github.com"

    push_url = f"https://oauth2:{token}@www.modelscope.cn/studios/{studio}.git"
    ssl_flags = _git_ssl_flags()

    tmp_path = Path(tempfile.mkdtemp(prefix="tashan-studio-deploy-"))
    try:
        studio_dir = tmp_path / "studio"
        archive_path = tmp_path / "site.tar"

        print(f"Exporting GitHub commit {commit[:12]} for ModelScope Studio {studio}...")
        run(["git", "archive", "--format=tar", f"--output={archive_path}", "HEAD"], cwd=ROOT)

        print(f"Cloning Studio {studio} (master, shallow)...")
        run(
            [
                "git",
                *ssl_flags,
                "clone",
                "--depth",
                "1",
                "--single-branch",
                "--branch",
                "master",
                push_url,
                str(studio_dir),
            ],
            cwd=tmp_path,
            secret=token,
        )

        # Clean existing working tree (keeping .git) so deleted files don't linger
        for item in list(studio_dir.iterdir()):
            if item.name == ".git":
                continue
            if item.is_dir():
                _rmtree_force(item)
            else:
                item.unlink()

        with tarfile.open(archive_path, "r") as tf:
            members = [
                m
                for m in tf.getmembers()
                if m.name.split("/", 1)[0] not in EXCLUDE_TOP_LEVEL
            ]
            if hasattr(tarfile, "data_filter"):
                tf.extractall(studio_dir, members=members, filter="data")
            else:
                tf.extractall(studio_dir, members=members)

        # Prepend ModelScope static Studio YAML frontmatter to README.md
        readme_path = studio_dir / "README.md"
        if readme_path.exists():
            readme_text = readme_path.read_text(encoding="utf-8")
            if not readme_text.startswith("---\n"):
                readme_path.write_text(STUDIO_FRONTMATTER + readme_text, encoding="utf-8")

        # Write deployment marker so live verification can confirm exact commit SHA
        (studio_dir / "deployment.json").write_text(
            json.dumps(
                {
                    "repository": "https://github.com/TashanGKD/tashan-agent4s-cookbook",
                    "commit": commit,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        run(["git", "config", "user.name", author_name], cwd=studio_dir)
        run(["git", "config", "user.email", author_email], cwd=studio_dir)
        run(["git", "add", "-A"], cwd=studio_dir)
        changed = run(["git", "diff", "--cached", "--name-only"], cwd=studio_dir)
        if changed:
            run(
                ["git", "commit", "-m", f"Sync GitHub tashan-agent4s-cookbook {commit[:12]}"],
                cwd=studio_dir,
            )
            print(f"Pushing Studio commit to {studio} (master)...")
            print(
                run(
                    ["git", *ssl_flags, "push", "origin", "HEAD:refs/heads/master"],
                    cwd=studio_dir,
                    secret=token,
                )
                or "Push OK"
            )
        else:
            print("Studio repository already matches this commit.")
    finally:
        _rmtree_force(tmp_path)

    deploy_url = f"https://modelscope.cn/openapi/v1/studios/{studio}/deploy"
    req = urllib.request.Request(
        deploy_url,
        method="POST",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        data=b"{}",
    )
    with urllib.request.urlopen(req, context=_ssl_context(), timeout=30) as resp:
        body = resp.read().decode("utf-8", errors="replace")
        print(f"Deploy API HTTP {resp.status}: {body[:260]}")
        data = json.loads(body)
        if not data.get("success", True):
            raise RuntimeError(f"Studio deploy failed: {body}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
