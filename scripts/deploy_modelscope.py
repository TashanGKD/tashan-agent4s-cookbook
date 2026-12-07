"""Sync this GitHub repository to ModelScope static Studio and trigger deploy.

Usage (GitHub Actions):
  MODELSCOPE_API_KEY=... MODELSCOPE_STUDIO=Tashanworld/tashan-ai4s-cookbook python scripts/deploy_modelscope.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import urllib.request
import json


def run(args: list[str], secret: str = "") -> str:
    p = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = ((p.stdout or "") + "\n" + (p.stderr or "")).strip()
    if secret:
        out = out.replace(secret, "***")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed ({p.returncode}): {out}")
    return out


def main() -> int:
    token = os.environ.get("MODELSCOPE_API_KEY", "").strip()
    studio = os.environ.get("MODELSCOPE_STUDIO", "Tashanworld/tashan-ai4s-cookbook").strip()
    if not token:
        print("MODELSCOPE_API_KEY is not set; skipping Studio deployment.")
        return 0

    push_url = f"https://oauth2:{token}@www.modelscope.cn/studios/{studio}.git"
    print(f"Pushing HEAD to ModelScope Studio {studio} (master)...")
    print(run(["git", "push", push_url, "HEAD:refs/heads/master"], secret=token) or "Push OK")

    deploy_url = f"https://modelscope.cn/openapi/v1/studios/{studio}/deploy"
    req = urllib.request.Request(
        deploy_url,
        method="POST",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        data=b"{}",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8", errors="replace")
        print(f"Deploy API HTTP {resp.status}: {body[:260]}")
        data = json.loads(body)
        if not data.get("success", True):
            raise RuntimeError(f"Studio deploy failed: {body}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
