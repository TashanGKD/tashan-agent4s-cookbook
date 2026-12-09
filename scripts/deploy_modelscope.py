"""Sync this GitHub repository to ModelScope Docker Studio, trigger deploy, and verify live endpoints.

Keeps GitHub's README.md free of ModelScope Studio YAML frontmatter by
prepending Studio YAML frontmatter only on the Studio deployment branch.

Usage (GitHub Actions or local):
  MODELSCOPE_API_KEY=... MODELSCOPE_STUDIO=Tashanworld/tashan-agent4s-cookbook python scripts/deploy_modelscope.py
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
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

STUDIO_FRONTMATTER = """---
title: 他山绿皮书 · 科学智能实战手册（Tashan Agent4S Cookbook）
emoji: 🏔️
colorFrom: teal
colorTo: indigo
sdk: docker
app_port: 7860
pinned: true
license: mit
language:
- zh
tags:
- modelscope
- Agent4S
- cookbook
---

"""

EXCLUDE_TOP_LEVEL = {".github", "tests"}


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


def _api(path: str, token: str, method: str = "GET", payload: bytes | None = None) -> dict:
    url = f"https://modelscope.cn/openapi/v1{path}"
    headers = {"Authorization": f"Bearer {token}"}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, method=method, headers=headers, data=payload)
    with urllib.request.urlopen(req, context=_ssl_context(), timeout=45) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        body = json.loads(raw)
        if not body.get("success", True):
            raise RuntimeError(_redact(f"ModelScope {method} {path} failed: {raw}", token))
        return body.get("data") or body


def _verify_live(host: str, expected_commit: str) -> bool:
    base = host.rstrip("/")
    ctx = _ssl_context()
    try:
        req = urllib.request.Request(f"{base}/deployment.json", headers={"Cache-Control": "no-store"})
        with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
            if r.status != 200:
                return False
            dep = json.loads(r.read().decode("utf-8", errors="replace"))
            if dep.get("commit") != expected_commit:
                return False
        with urllib.request.urlopen(f"{base}/api/stats", context=ctx, timeout=15) as r:
            if r.status != 200:
                return False
            stats = json.loads(r.read().decode("utf-8", errors="replace"))
            if "chapters" not in stats:
                return False
        with urllib.request.urlopen(f"{base}/", context=ctx, timeout=15) as r:
            if r.status != 200:
                return False
            html = r.read().decode("utf-8", errors="replace")
            return "他山绿皮书" in html
    except Exception:
        return False


def main() -> int:
    token = os.environ.get("MODELSCOPE_API_KEY", "").strip()
    studio = os.environ.get("MODELSCOPE_STUDIO", "Tashanworld/tashan-agent4s-cookbook").strip()
    if not token:
        print("MODELSCOPE_API_KEY is not set; skipping Studio deployment.")
        return 0

    info = _api(f"/studios/{studio}", token)
    sdk_type = str(info.get("sdk_type") or "").lower()
    if sdk_type and sdk_type != "docker":
        raise RuntimeError(
            f"Target Studio {studio} is configured as sdk_type={sdk_type!r}. "
            "Switch Studio deployment settings to Docker + OAuth (openid, profile) before deploying this version."
        )

    commit = run(["git", "rev-parse", "HEAD"], cwd=ROOT)
    author_name = run(["git", "log", "-1", "--format=%an"], cwd=ROOT) or "Tashan Cookbook Bot"
    author_email = run(["git", "log", "-1", "--format=%ae"], cwd=ROOT) or "actions@users.noreply.github.com"

    push_url = f"https://oauth2:{token}@www.modelscope.cn/studios/{studio}.git"
    ssl_flags = _git_ssl_flags()

    tmp_path = Path(tempfile.mkdtemp(prefix="tashan-studio-deploy-"))
    try:
        studio_dir = tmp_path / "studio"
        archive_path = tmp_path / "site.tar"

        print(f"Exporting GitHub commit {commit[:12]} for ModelScope Docker Studio {studio}...")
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

        # Prepend ModelScope Docker Studio YAML frontmatter to README.md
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

    deploy_res = _api(f"/studios/{studio}/deploy", token, method="POST", payload=b"{}")
    print(f"Deploy triggered: {json.dumps(deploy_res, ensure_ascii=False)[:260]}")

    last_status = None
    for attempt in range(42):
        cur = _api(f"/studios/{studio}", token)
        runtime = cur.get("runtime") or {}
        status = str(runtime.get("status") or cur.get("status") or "")
        host = str(cur.get("host") or "")
        if status != last_status:
            print(f"Studio status: {status}")
            last_status = status
        if any(bad in status.lower() for bad in ("failed", "error")):
            raise RuntimeError(f"Studio deployment failed with status: {status}")
        if status.lower() == "running" and host and _verify_live(host, commit):
            print(f"Verified live Docker Studio commit {commit[:12]} at {host}")
            return 0
        time.sleep(10)

    raise RuntimeError("Timed out waiting for Docker Studio deployment to pass live /deployment.json & /api/stats verification.")


if __name__ == "__main__":
    sys.exit(main())
