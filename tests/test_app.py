"""Automated tests for Tashan Agent4S Cookbook FastAPI backend (views, comments, OAuth, security)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

_APP_PATH = Path(__file__).resolve().parent.parent / "app.py"
_SPEC = importlib.util.spec_from_file_location("greenbook_app", _APP_PATH)
assert _SPEC and _SPEC.loader
cookbook_app = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(cookbook_app)

ORIGIN = "http://127.0.0.1:7860"


def _make_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **env) -> tuple[TestClient, object]:
    for key in ("OAUTH_CLIENT_ID", "OAUTH_CLIENT_SECRET", "STUDIO_HOST", "MODERATOR_SUBS", "SESSION_SECRET"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("APP_BASE_URL", ORIGIN)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    instance = cookbook_app.create_app(data_dir=tmp_path / "persist", runtime_dir=tmp_path / "runtime")
    return TestClient(instance, base_url=ORIGIN), instance


def _login_user(client: TestClient, instance, sub: str, name: str, username: str) -> str:
    """Create a real verified server session in SQLite and attach it to TestClient via mocked OAuth callback."""
    async def fake_authorize_access_token(_request):
        return {
            "userinfo": {"sub": sub, "name": name, "preferred_username": username},
            "access_token": "fake-access-token",
        }

    # Ensure OAuth object has a stub modelscope client
    class _StubProvider:
        authorize_access_token = staticmethod(fake_authorize_access_token)

    instance.state.oauth._clients["modelscope"] = _StubProvider()
    res = client.get("/auth/callback", follow_redirects=False)
    assert res.status_code == 303
    sess = client.get("/api/session").json()
    assert sess["user"]["name"] == name
    assert sess["user"]["profileUrl"] == f"https://modelscope.cn/profile/{username}"
    return sess["csrf"]


def test_views_increment_dedup_uv_and_persist_across_restart(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch)

    # Missing Origin is rejected
    bad = client.post("/api/views", json={"page": "chapter-1", "visitor": "a" * 24})
    assert bad.status_code == 403

    # Same visitor views chapter-1 twice -> pv=2, uv=1
    r1 = client.post("/api/views", json={"page": "chapter-1", "visitor": "a" * 24}, headers={"Origin": ORIGIN})
    assert r1.status_code == 200
    assert r1.json() == {"page": "chapter-1", "views": 1, "uv": 1}

    r2 = client.post("/api/views", json={"page": "chapter-1", "visitor": "a" * 24}, headers={"Origin": ORIGIN})
    assert r2.json() == {"page": "chapter-1", "views": 2, "uv": 1}

    # Different visitor -> pv=3, uv=2
    r3 = client.post("/api/views", json={"page": "chapter-1", "visitor": "b" * 24}, headers={"Origin": ORIGIN})
    assert r3.json() == {"page": "chapter-1", "views": 3, "uv": 2}

    stats = client.get("/api/stats").json()
    assert stats["chapters"]["chapter-1"]["views"] == 3
    assert stats["chapters"]["chapter-1"]["uv"] == 2
    assert stats["site"]["uv"] == 2

    # Force snapshot & simulate container restart with empty local runtime dir
    client.app.state.analytics.snapshot(force=True)
    restarted = cookbook_app.create_app(data_dir=tmp_path / "persist", runtime_dir=tmp_path / "runtime-fresh")
    client2 = TestClient(restarted, base_url=ORIGIN)
    stats2 = client2.get("/api/stats").json()
    assert stats2["chapters"]["chapter-1"]["views"] == 3
    assert stats2["chapters"]["chapter-1"]["uv"] == 2


def test_corrupted_primary_snapshot_recovers_from_previous(tmp_path, monkeypatch):
    client, instance = _make_client(tmp_path, monkeypatch)
    r1 = client.post("/api/views", json={"page": "chapter-2", "visitor": "c" * 24}, headers={"Origin": ORIGIN})
    assert r1.status_code == 200
    instance.state.analytics.snapshot(force=True)
    r2 = client.post("/api/views", json={"page": "chapter-2", "visitor": "d" * 24}, headers={"Origin": ORIGIN})
    assert r2.status_code == 200
    instance.state.analytics.snapshot(force=True)

    # Corrupt primary persistent snapshot; previous snapshot should recover chapter-2 data
    (tmp_path / "persist" / "analytics.sqlite3").write_bytes(b"corrupted-not-a-db")
    restarted = cookbook_app.create_app(data_dir=tmp_path / "persist", runtime_dir=tmp_path / "runtime-recover")
    client2 = TestClient(restarted, base_url=ORIGIN)
    assert client2.get("/api/stats").json()["chapters"]["chapter-2"]["views"] >= 1


def test_guest_readonly_and_oauth_disabled_when_unconfigured(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch)
    sess = client.get("/api/session").json()
    assert sess["user"] is None
    assert sess["loginEnabled"] is False

    # Guest can read empty comments list
    res = client.get("/api/chapters/chapter-1/comments")
    assert res.status_code == 200
    assert res.json()["items"] == []

    # Guest cannot post comment
    post = client.post(
        "/api/chapters/chapter-1/comments",
        json={"text": "hello"},
        headers={"Origin": ORIGIN, "X-CSRF-Token": sess["csrf"]},
    )
    assert post.status_code == 401

    # Login returns 503 when OAuth unconfigured
    assert client.get("/auth/login").status_code == 503


def test_comments_replies_csrf_ownership_moderation_and_logout(tmp_path, monkeypatch):
    client_a, instance = _make_client(
        tmp_path,
        monkeypatch,
        OAUTH_CLIENT_ID="cid",
        OAUTH_CLIENT_SECRET="csec",
        MODERATOR_SUBS="sub-mod",
    )
    csrf_a = _login_user(client_a, instance, "sub-alice", "Alice", "alice_ms")

    # Missing CSRF or wrong Origin rejected
    assert (
        client_a.post(
            "/api/chapters/chapter-1/comments",
            json={"text": "no csrf"},
            headers={"Origin": ORIGIN},
        ).status_code
        == 403
    )
    assert (
        client_a.post(
            "/api/chapters/chapter-1/comments",
            json={"text": "bad origin"},
            headers={"Origin": "https://evil.example", "X-CSRF-Token": csrf_a},
        ).status_code
        == 403
    )

    # Create parent comment
    c1 = client_a.post(
        "/api/chapters/chapter-1/comments",
        json={"text": "第一条实测评论 <script>alert(1)</script>"},
        headers={"Origin": ORIGIN, "X-CSRF-Token": csrf_a},
    )
    assert c1.status_code == 201
    parent_id = c1.json()["id"]

    # Second user replies to parent comment
    client_b = TestClient(instance, base_url=ORIGIN)
    csrf_b = _login_user(client_b, instance, "sub-bob", "Bob", "bob_ms")

    # Bob cannot delete Alice's comment
    assert (
        client_b.delete(
            f"/api/comments/{parent_id}",
            headers={"Origin": ORIGIN, "X-CSRF-Token": csrf_b},
        ).status_code
        == 403
    )

    c2 = client_b.post(
        "/api/chapters/chapter-1/comments",
        json={"text": "复现通过！", "parentId": parent_id},
        headers={"Origin": ORIGIN, "X-CSRF-Token": csrf_b},
    )
    assert c2.status_code == 201
    reply_id = c2.json()["id"]
    assert c2.json()["item"]["replyTo"]["id"] == parent_id

    # Alice deletes her own parent comment -> Bob's reply remains with deleted-parent marker
    assert (
        client_a.delete(
            f"/api/comments/{parent_id}",
            headers={"Origin": ORIGIN, "X-CSRF-Token": csrf_a},
        ).status_code
        == 200
    )
    listed = client_b.get("/api/chapters/chapter-1/comments").json()
    assert listed["total"] == 1
    assert listed["items"][0]["id"] == reply_id
    assert listed["items"][0]["replyTo"]["deleted"] is True

    # Moderator can delete Bob's comment
    client_mod = TestClient(instance, base_url=ORIGIN)
    csrf_mod = _login_user(client_mod, instance, "sub-mod", "Mod", "mod_ms")
    assert (
        client_mod.delete(
            f"/api/comments/{reply_id}",
            headers={"Origin": ORIGIN, "X-CSRF-Token": csrf_mod},
        ).status_code
        == 200
    )
    assert client_mod.get("/api/chapters/chapter-1/comments").json()["total"] == 0

    # Logout revokes session
    assert (
        client_a.post("/api/logout", headers={"Origin": ORIGIN, "X-CSRF-Token": csrf_a}).status_code
        == 200
    )
    assert client_a.get("/api/session").json()["user"] is None


def test_rate_limit_and_static_isolation(tmp_path, monkeypatch):
    client, instance = _make_client(
        tmp_path,
        monkeypatch,
        OAUTH_CLIENT_ID="cid",
        OAUTH_CLIENT_SECRET="csec",
    )
    csrf = _login_user(client, instance, "sub-rate", "Rater", "rater_ms")
    for i in range(10):
        res = client.post(
            "/api/chapters/chapter-3/comments",
            json={"text": f"msg {i}"},
            headers={"Origin": ORIGIN, "X-CSRF-Token": csrf},
        )
        assert res.status_code == 201
    limited = client.post(
        "/api/chapters/chapter-3/comments",
        json={"text": "msg 10"},
        headers={"Origin": ORIGIN, "X-CSRF-Token": csrf},
    )
    assert limited.status_code == 429

    # Sensitive source/data files must NEVER be served over HTTP
    for blocked in ("/app.py", "/Dockerfile", "/.data/session.key", "/scripts/deploy_modelscope.py", "/tests/test_app.py"):
        assert client.get(blocked).status_code == 404

    # Public static site files load cleanly
    assert client.get("/").status_code == 200
    assert client.get("/content/manifest.json").status_code == 200
