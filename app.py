"""Tashan Agent4S Cookbook — Reading API (chapter views + ModelScope OAuth comments) & static site."""
from __future__ import annotations

from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import threading
import time
from urllib.parse import quote, urlparse

from authlib.integrations.starlette_client import OAuth, OAuthError
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, RedirectResponse
import httpx
from pydantic import BaseModel, Field
from starlette.middleware.sessions import SessionMiddleware
from starlette.staticfiles import StaticFiles

try:
    from zoneinfo import ZoneInfo

    SHANGHAI_TZ = ZoneInfo("Asia/Shanghai")
except Exception:  # pragma: no cover - fallback if system tzdata unavailable
    SHANGHAI_TZ = timezone(timedelta(hours=8))

ROOT = Path(__file__).resolve().parent
LOGGER = logging.getLogger("greenbook")

COMMUNITY_SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id TEXT PRIMARY KEY,
  sub TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  username TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS sessions(
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_expires_idx ON sessions(expires);
CREATE TABLE IF NOT EXISTS comments(
  id TEXT PRIMARY KEY,
  chapter TEXT NOT NULL,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  parent_id TEXT REFERENCES comments(id) ON DELETE SET NULL,
  had_parent INTEGER NOT NULL DEFAULT 0,
  parent_author TEXT NOT NULL DEFAULT '',
  parent_excerpt TEXT NOT NULL DEFAULT '',
  text TEXT NOT NULL,
  created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS comments_chapter_idx ON comments(chapter, created);
CREATE INDEX IF NOT EXISTS comments_user_time_idx ON comments(user_id, created);
"""

ANALYTICS_SCHEMA = """
CREATE TABLE IF NOT EXISTS page_daily(
  day TEXT NOT NULL,
  page TEXT NOT NULL,
  pv INTEGER NOT NULL DEFAULT 0 CHECK(pv >= 0),
  PRIMARY KEY(day, page)
);
CREATE TABLE IF NOT EXISTS visitor_daily(
  day TEXT NOT NULL,
  page TEXT NOT NULL,
  visitor_hash TEXT NOT NULL,
  PRIMARY KEY(day, page, visitor_hash)
);
CREATE INDEX IF NOT EXISTS visitor_daily_page_day ON visitor_daily(page, day);
CREATE TABLE IF NOT EXISTS visitor_all_time(
  page TEXT NOT NULL,
  visitor_hash TEXT NOT NULL,
  first_day TEXT NOT NULL,
  PRIMARY KEY(page, visitor_hash)
);
"""


class ViewPayload(BaseModel):
    page: str = Field(min_length=1, max_length=64)
    visitor: str = Field(min_length=16, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")


class CommentPayload(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    parentId: str | None = Field(default=None, max_length=64)


def _is_sqlite_corruption(error: Exception) -> bool:
    msg = str(error).lower()
    return any(m in msg for m in ("malformed", "file is not a database", "database disk image"))


class SnapshotSQLite:
    """Runs SQLite WAL on fast local disk and persists consistent backups to DATA_DIR (ossfs-safe)."""

    def __init__(
        self,
        name: str,
        persist_dir: Path,
        runtime_dir: Path,
        schema: str,
        min_interval: float = 15.0,
    ) -> None:
        self.name = name
        self.persist_dir = persist_dir
        self.runtime_dir = runtime_dir
        self.schema = schema
        self.min_interval = min_interval

        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.runtime_dir.mkdir(parents=True, exist_ok=True)

        self.persistent_path = self.persist_dir / f"{name}.sqlite3"
        self.previous_path = self.persist_dir / f"{name}.previous.sqlite3"
        self.runtime_path = self.runtime_dir / f"{name}.sqlite3"
        self.last_snap_path = self.runtime_dir / f"{name}.last-snapshot.sqlite3"

        self._snap_lock = threading.Lock()
        self._repair_lock = threading.Lock()
        self._gen = 0
        self._persisted = 0
        self._last_ts = 0.0

        self._startup()

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.runtime_path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout=5000")
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _quick_check(self, path: Path) -> None:
        conn = sqlite3.connect(path, timeout=5)
        try:
            res = conn.execute("PRAGMA quick_check").fetchone()[0]
        finally:
            conn.close()
        if res != "ok":
            raise sqlite3.DatabaseError(res)

    def _remove_runtime(self) -> None:
        for sidecar in ("", "-wal", "-shm", "-journal"):
            p = Path(str(self.runtime_path) + sidecar)
            if p.exists():
                p.unlink()

    def _quarantine(self, src: Path, err: Exception) -> None:
        suffix = f"{int(time.time())}-{secrets.token_hex(4)}"
        dest = self.persist_dir / f"{self.name}.corrupt-{suffix}.sqlite3"
        if src.exists():
            tmp = self.persist_dir / f".{dest.name}-{secrets.token_hex(4)}.tmp"
            shutil.copyfile(src, tmp)
            tmp.replace(dest)
        LOGGER.error("Quarantined corrupted %s db to %s: %s", self.name, dest, err)

    def _copy_db(self, src: Path, dst: Path) -> None:
        tmp = self.runtime_dir / f".restore-{self.name}-{secrets.token_hex(6)}.sqlite3"
        try:
            src_conn = sqlite3.connect(f"{src.resolve().as_uri()}?mode=ro", uri=True, timeout=10)
            dst_conn = sqlite3.connect(tmp)
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
                src_conn.close()
            self._quick_check(tmp)
            dst.parent.mkdir(parents=True, exist_ok=True)
            tmp.replace(dst)
        finally:
            if tmp.exists():
                tmp.unlink()

    def _restore_from_persist(self) -> bool:
        self._remove_runtime()
        for src in (self.persistent_path, self.previous_path):
            if not src.exists():
                continue
            try:
                self._copy_db(src, self.runtime_path)
                return True
            except sqlite3.DatabaseError as err:
                if not _is_sqlite_corruption(err):
                    raise
                self._quarantine(src, err)
                src.unlink(missing_ok=True)
        return False

    def _init_schema(self) -> None:
        with self.connect() as conn:
            res = conn.execute("PRAGMA quick_check").fetchone()[0]
            if res != "ok":
                raise sqlite3.DatabaseError(res)
            conn.execute("PRAGMA journal_mode=WAL").fetchone()
            conn.execute("PRAGMA synchronous=FULL")
            conn.executescript(self.schema)

    def _durable_copy(self, src: Path, dst: Path) -> None:
        tmp = self.persist_dir / f".{dst.name}-{secrets.token_hex(6)}.tmp"
        try:
            with src.open("rb") as fin, tmp.open("wb") as fout:
                shutil.copyfileobj(fin, fout, 1024 * 1024)
                fout.flush()
                os.fsync(fout.fileno())
            tmp.replace(dst)
        finally:
            if tmp.exists():
                tmp.unlink()

    def _startup(self) -> None:
        self._restore_from_persist()
        try:
            self._init_schema()
        except sqlite3.DatabaseError as err:
            if not _is_sqlite_corruption(err):
                raise
            self._quarantine(self.runtime_path, err)
            if not self._restore_from_persist():
                self._remove_runtime()
            self._init_schema()
        self._gen = 1
        try:
            self.snapshot(force=True)
            self._last_ts = 0.0  # persist first real write immediately
        except (OSError, sqlite3.DatabaseError):
            LOGGER.exception("Could not persist initial %s snapshot", self.name)

    def snapshot(self, force: bool = False) -> bool:
        with self._snap_lock:
            gen = self._gen
            if gen == self._persisted and self.persistent_path.exists():
                return False
            if not force and (time.monotonic() - self._last_ts) < self.min_interval:
                return False
            snap = self.runtime_dir / f".snap-{self.name}-{secrets.token_hex(6)}.sqlite3"
            try:
                src_conn = sqlite3.connect(self.runtime_path, timeout=5)
                dst_conn = sqlite3.connect(snap)
                try:
                    src_conn.backup(dst_conn)
                finally:
                    dst_conn.close()
                    src_conn.close()
                self._quick_check(snap)
                if self.last_snap_path.exists():
                    self._durable_copy(self.last_snap_path, self.previous_path)
                self._durable_copy(snap, self.persistent_path)
                snap.replace(self.last_snap_path)
                self._persisted = gen
                self._last_ts = time.monotonic()
                return True
            finally:
                if snap.exists():
                    snap.unlink()

    def mark_dirty(self, immediate: bool = False) -> None:
        with self._snap_lock:
            self._gen += 1
        try:
            self.snapshot(force=immediate)
        except (OSError, sqlite3.DatabaseError):
            LOGGER.exception("Failed to persist %s snapshot; will retry on next write", self.name)

    def run(self, op):
        try:
            return op()
        except sqlite3.DatabaseError as err:
            if not _is_sqlite_corruption(err):
                raise HTTPException(503, "数据服务暂时不可用，请稍后重试") from err
            with self._repair_lock:
                self._quarantine(self.runtime_path, err)
                if not self._restore_from_persist():
                    self._remove_runtime()
                self._init_schema()
                with self._snap_lock:
                    self._gen += 1
                self.snapshot(force=True)
            return op()


def _profile_url(username: str) -> str | None:
    clean = (username or "").strip()
    return f"https://modelscope.cn/profile/{quote(clean, safe='')}" if clean else None


def _load_manifest() -> dict:
    manifest_path = ROOT / "content" / "manifest.json"
    if not manifest_path.exists():
        return {"chapters": []}
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def create_app(data_dir: str | Path | None = None, runtime_dir: str | Path | None = None) -> FastAPI:
    persist_dir = Path(data_dir or os.getenv("DATA_DIR") or (ROOT / ".data"))
    persist_dir.mkdir(parents=True, exist_ok=True)
    if runtime_dir:
        rt_dir = Path(runtime_dir)
    elif data_dir is not None:
        rt_dir = persist_dir / ".runtime"
    else:
        rt_dir = Path(os.getenv("RUNTIME_DIR") or (persist_dir / ".runtime"))
    rt_dir.mkdir(parents=True, exist_ok=True)

    community = SnapshotSQLite("community", persist_dir, rt_dir, COMMUNITY_SCHEMA, min_interval=0.0)
    analytics = SnapshotSQLite("analytics", persist_dir, rt_dir, ANALYTICS_SCHEMA, min_interval=15.0)

    key_path = persist_dir / "session.key"
    if not key_path.exists():
        try:
            with key_path.open("x", encoding="utf-8") as fh:
                fh.write(secrets.token_hex(32))
            try:
                key_path.chmod(0o600)
            except OSError:
                pass
        except FileExistsError:
            pass
    session_secret = os.getenv("SESSION_SECRET") or key_path.read_text(encoding="utf-8").strip()

    studio_host = os.getenv("STUDIO_HOST", "").strip().rstrip("/")
    app_base_env = os.getenv("APP_BASE_URL", "").strip().rstrip("/")
    if app_base_env:
        base = app_base_env
    elif studio_host:
        base = studio_host if studio_host.startswith(("http://", "https://")) else f"https://{studio_host}"
    else:
        base = "http://127.0.0.1:7860"
    parsed = urlparse(base)
    if parsed.scheme not in ("https", "http") or not parsed.netloc or parsed.path not in ("", "/"):
        raise RuntimeError("APP_BASE_URL must be an origin without a path")
    if parsed.scheme != "https" and parsed.hostname not in ("127.0.0.1", "localhost"):
        raise RuntimeError("Public OAuth deployments require HTTPS")
    base = base.rstrip("/")

    manifest = _load_manifest()
    chapters = {c["id"]: c for c in manifest.get("chapters", []) if c.get("id")}
    valid_pages = {"home", "contents", "contribute"} | set(chapters.keys())
    page_titles = {"home": "首页", "contents": "全书目录", "contribute": "作者与投稿"}
    page_titles.update({cid: c.get("title", cid) for cid, c in chapters.items()})

    admins = {s.strip() for s in os.getenv("MODERATOR_SUBS", "").split(",") if s.strip()}

    oauth = OAuth()
    oauth_enabled = bool(os.getenv("OAUTH_CLIENT_ID") and os.getenv("OAUTH_CLIENT_SECRET"))
    if oauth_enabled:
        # Always use public ModelScope discovery URL so browser redirects never hit internal Studio aliases.
        oauth.register(
            name="modelscope",
            client_id=os.environ["OAUTH_CLIENT_ID"],
            client_secret=os.environ["OAUTH_CLIENT_SECRET"],
            server_metadata_url="https://www.modelscope.cn/.well-known/openid-configuration",
            client_kwargs={"scope": "openid profile"},
        )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        for store in (community, analytics):
            try:
                store.snapshot(force=True)
            except (OSError, sqlite3.DatabaseError):
                LOGGER.exception("Could not persist %s snapshot during shutdown", store.name)

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.add_middleware(
        SessionMiddleware,
        secret_key=session_secret,
        session_cookie="greenbook_session",
        max_age=7 * 86400,
        same_site="lax",
        https_only=(parsed.scheme == "https"),
    )

    cleanup_lock = threading.Lock()
    cleanup_day = {"value": ""}

    def _current_user(request: Request) -> dict | None:
        sid = request.session.get("sid")
        if not sid:
            return None
        now = int(time.time())

        def query():
            with community.connect() as conn:
                row = conn.execute(
                    "SELECT users.* FROM sessions JOIN users ON users.id = sessions.user_id "
                    "WHERE sessions.id = ? AND sessions.expires > ?",
                    (sid, now),
                ).fetchone()
            return dict(row) if row else None

        return community.run(query)

    def _public_user(u: dict | None) -> dict | None:
        if not u:
            return None
        return {
            "id": u["id"],
            "name": u["name"],
            "username": u.get("username", ""),
            "moderator": u["sub"] in admins,
            "profileUrl": _profile_url(u.get("username", "")),
        }

    def _require_same_origin(request: Request) -> None:
        origin = request.headers.get("origin", "")
        if origin != base:
            raise HTTPException(403, "请求来源无效")

    def _require_user(request: Request) -> dict:
        u = _current_user(request)
        if not u:
            raise HTTPException(401, "请先使用魔搭账号登录")
        csrf = request.headers.get("x-csrf-token", "")
        expected = request.session.get("csrf", "")
        if request.headers.get("origin", "") != base or not csrf or not expected or not secrets.compare_digest(csrf, expected):
            raise HTTPException(403, "页面已过期，请刷新后重试")
        return u

    def _check_chapter(chapter: str) -> str:
        if chapter not in chapters:
            raise HTTPException(404, "章节不存在")
        return chapter

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if request.url.path.startswith(("/api/", "/auth/")):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/session")
    def get_session(request: Request):
        if "csrf" not in request.session:
            request.session["csrf"] = secrets.token_urlsafe(32)
        return {
            "user": _public_user(_current_user(request)),
            "csrf": request.session["csrf"],
            "loginEnabled": oauth_enabled,
            "origin": base,
        }

    @app.get("/auth/login")
    async def auth_login(request: Request, return_to: str = "#home"):
        if not oauth_enabled:
            raise HTTPException(503, "魔搭登录尚未开启")
        safe_hash = return_to if re.fullmatch(r"#[a-zA-Z0-9_/?=&%-]{1,160}", return_to) else "#home"
        request.session["return_to"] = safe_hash
        return await oauth.modelscope.authorize_redirect(request, f"{base}/auth/callback")

    @app.get("/auth/callback")
    async def auth_callback(request: Request):
        if not oauth_enabled:
            raise HTTPException(503, "魔搭登录尚未开启")
        try:
            token = await oauth.modelscope.authorize_access_token(request)
            info = token.get("userinfo")
            if not info or not info.get("sub"):
                raise ValueError("Missing validated OIDC subject")
            info = dict(info)
            if not info.get("preferred_username") and isinstance(info.get("username"), str):
                info["preferred_username"] = info["username"]
            if not info.get("preferred_username") and token.get("access_token"):
                profile = await oauth.modelscope.userinfo(token=token)
                if str(profile.get("sub")) != str(info["sub"]):
                    raise ValueError("OIDC subject mismatch")
                info = {**info, **profile}
            if not info.get("preferred_username") and token.get("access_token"):
                try:
                    resp = await oauth.modelscope.get("https://modelscope.cn/openapi/v1/users/me", token=token)
                    resp.raise_for_status()
                    body = resp.json()
                    acct = body.get("data") or body.get("Data") or {}
                    info["preferred_username"] = acct.get("username") or acct.get("UserName") or ""
                except (OAuthError, ValueError, httpx.HTTPError):
                    pass
        except (OAuthError, ValueError, httpx.HTTPError):
            return RedirectResponse("/?login=failed#home", status_code=303)

        sub = str(info["sub"])
        username = str(info.get("preferred_username") or "").strip()[:100]
        name = str(info.get("name") or username or "魔搭读者").strip()[:100]
        now = int(time.time())
        sid = secrets.token_urlsafe(32)
        old_sid = request.session.get("sid", "")

        def save_login():
            with community.connect() as conn:
                conn.execute(
                    "INSERT INTO users(id, sub, name, username) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(sub) DO UPDATE SET name = excluded.name, "
                    "username = CASE WHEN excluded.username != '' THEN excluded.username ELSE users.username END",
                    (secrets.token_hex(16), sub, name, username),
                )
                uid = conn.execute("SELECT id FROM users WHERE sub = ?", (sub,)).fetchone()["id"]
                conn.execute("DELETE FROM sessions WHERE expires <= ? OR id = ?", (now, old_sid))
                conn.execute("INSERT INTO sessions(id, user_id, expires) VALUES (?, ?, ?)", (sid, uid, now + 7 * 86400))

        community.run(save_login)
        community.mark_dirty(immediate=True)

        target = request.session.get("return_to", "#home")
        request.session.clear()
        request.session["sid"] = sid
        request.session["csrf"] = secrets.token_urlsafe(32)
        return RedirectResponse(f"/{target}", status_code=303)

    @app.post("/api/logout")
    def api_logout(request: Request):
        _require_user(request)
        sid = request.session.get("sid", "")

        def clear_session():
            with community.connect() as conn:
                conn.execute("DELETE FROM sessions WHERE id = ?", (sid,))

        community.run(clear_session)
        community.mark_dirty(immediate=True)
        request.session.clear()
        return {"ok": True}

    @app.post("/api/views")
    def record_view(payload: ViewPayload, request: Request):
        _require_same_origin(request)
        if payload.page not in valid_pages:
            raise HTTPException(422, "页面标识无效")
        now = datetime.now(SHANGHAI_TZ)
        today = now.date()
        day = today.isoformat()
        vhash = hmac.new(session_secret.encode("utf-8"), payload.visitor.encode("utf-8"), hashlib.sha256).hexdigest()

        def write_and_read():
            with analytics.connect() as conn:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    "INSERT INTO page_daily(day, page, pv) VALUES (?, ?, 1) "
                    "ON CONFLICT(day, page) DO UPDATE SET pv = pv + 1",
                    (day, payload.page),
                )
                conn.execute(
                    "INSERT OR IGNORE INTO visitor_daily(day, page, visitor_hash) VALUES (?, ?, ?)",
                    (day, payload.page, vhash),
                )
                conn.execute(
                    "INSERT OR IGNORE INTO visitor_daily(day, page, visitor_hash) VALUES (?, '__site__', ?)",
                    (day, vhash),
                )
                conn.execute(
                    "INSERT OR IGNORE INTO visitor_all_time(page, visitor_hash, first_day) VALUES (?, ?, ?)",
                    (payload.page, vhash, day),
                )
                conn.execute(
                    "INSERT OR IGNORE INTO visitor_all_time(page, visitor_hash, first_day) VALUES ('__site__', ?, ?)",
                    (vhash, day),
                )
                with cleanup_lock:
                    should_clean = cleanup_day["value"] != day
                    if should_clean:
                        cleanup_day["value"] = day
                if should_clean:
                    cutoff = (today - timedelta(days=180)).isoformat()
                    conn.execute("DELETE FROM visitor_daily WHERE day < ?", (cutoff,))
                pv = conn.execute(
                    "SELECT COALESCE(SUM(pv), 0) total FROM page_daily WHERE page = ?", (payload.page,)
                ).fetchone()["total"]
                uv = conn.execute(
                    "SELECT COUNT(*) total FROM visitor_all_time WHERE page = ?", (payload.page,)
                ).fetchone()["total"]
                return pv, uv

        pv, uv = analytics.run(write_and_read)
        analytics.mark_dirty(immediate=False)
        return {"page": payload.page, "views": pv, "uv": uv}

    @app.get("/api/stats")
    def get_stats():
        def read_analytics():
            with analytics.connect() as conn:
                pv_map = {
                    row["page"]: row["total"]
                    for row in conn.execute("SELECT page, COALESCE(SUM(pv), 0) total FROM page_daily GROUP BY page")
                }
                uv_map = {
                    row["page"]: row["total"]
                    for row in conn.execute("SELECT page, COUNT(*) total FROM visitor_all_time GROUP BY page")
                }
            return pv_map, uv_map

        def read_comments():
            with community.connect() as conn:
                return {
                    row["chapter"]: row["total"]
                    for row in conn.execute("SELECT chapter, COUNT(*) total FROM comments GROUP BY chapter")
                }

        pv_map, uv_map = analytics.run(read_analytics)
        comment_map = community.run(read_comments)

        chapter_stats = {}
        for cid in chapters:
            chapter_stats[cid] = {
                "views": pv_map.get(cid, 0),
                "uv": uv_map.get(cid, 0),
                "comments": comment_map.get(cid, 0),
            }
        site_views = sum(pv_map.values())
        return {
            "site": {
                "views": site_views,
                "uv": uv_map.get("__site__", 0),
                "comments": sum(comment_map.values()),
            },
            "chapters": chapter_stats,
        }

    @app.get("/api/analytics/summary")
    def analytics_summary(days: int = Query(30, ge=1, le=90)):
        today = datetime.now(SHANGHAI_TZ).date()
        first = today - timedelta(days=days - 1)
        first_s, last_s = first.isoformat(), today.isoformat()

        def read_summary():
            with analytics.connect() as conn:
                daily_pv = {
                    r["day"]: r["total"]
                    for r in conn.execute(
                        "SELECT day, SUM(pv) total FROM page_daily WHERE day BETWEEN ? AND ? GROUP BY day",
                        (first_s, last_s),
                    )
                }
                daily_uv = {
                    r["day"]: r["total"]
                    for r in conn.execute(
                        "SELECT day, COUNT(DISTINCT visitor_hash) total FROM visitor_daily "
                        "WHERE page = '__site__' AND day BETWEEN ? AND ? GROUP BY day",
                        (first_s, last_s),
                    )
                }
                page_pv = {
                    r["page"]: r["total"]
                    for r in conn.execute(
                        "SELECT page, SUM(pv) total FROM page_daily GROUP BY page ORDER BY total DESC"
                    )
                }
                page_uv = {
                    r["page"]: r["total"]
                    for r in conn.execute(
                        "SELECT page, COUNT(*) total FROM visitor_all_time WHERE page != '__site__' GROUP BY page"
                    )
                }
                lifetime_pv = conn.execute("SELECT COALESCE(SUM(pv), 0) total FROM page_daily").fetchone()["total"]
                lifetime_uv = conn.execute(
                    "SELECT COUNT(*) total FROM visitor_all_time WHERE page = '__site__'"
                ).fetchone()["total"]
            return daily_pv, daily_uv, page_pv, page_uv, lifetime_pv, lifetime_uv

        daily_pv, daily_uv, page_pv, page_uv, lifetime_pv, lifetime_uv = analytics.run(read_summary)
        daily = []
        cursor = first
        while cursor <= today:
            d = cursor.isoformat()
            daily.append({"day": d, "pv": daily_pv.get(d, 0), "uv": daily_uv.get(d, 0)})
            cursor += timedelta(days=1)
        pages = [
            {"page": p, "title": page_titles.get(p, p), "pv": pv, "uv": page_uv.get(p, 0)}
            for p, pv in page_pv.items()
        ]
        return {
            "timezone": "Asia/Shanghai",
            "lifetime": {"pv": lifetime_pv, "uv": lifetime_uv},
            "daily": daily,
            "pages": pages,
        }

    def _serialize_comment(row: sqlite3.Row, viewer: dict | None) -> dict:
        uid = viewer["id"] if viewer else ""
        is_mod = bool(viewer and viewer["sub"] in admins)
        reply_to = None
        if row["had_parent"]:
            if row["parent_id"]:
                reply_to = {
                    "id": row["parent_id"],
                    "name": row["live_parent_name"] or row["parent_author"],
                    "text": row["live_parent_text"] or row["parent_excerpt"],
                    "deleted": False,
                }
            else:
                reply_to = {
                    "id": None,
                    "name": row["parent_author"],
                    "text": "",
                    "deleted": True,
                }
        return {
            "id": row["id"],
            "chapter": row["chapter"],
            "name": row["author_name"],
            "username": row["author_username"],
            "profileUrl": _profile_url(row["author_username"]),
            "text": row["text"],
            "created": row["created"],
            "mine": row["user_id"] == uid,
            "canDelete": (row["user_id"] == uid) or is_mod,
            "replyTo": reply_to,
        }

    @app.get("/api/chapters/{chapter}/comments")
    def list_comments(chapter: str, request: Request, before: int = 0):
        _check_chapter(chapter)
        viewer = _current_user(request)

        def query():
            with community.connect() as conn:
                total = conn.execute("SELECT COUNT(*) c FROM comments WHERE chapter = ?", (chapter,)).fetchone()["c"]
                rows = conn.execute(
                    """
                    SELECT c.rowid AS cursor, c.id, c.chapter, c.user_id, c.parent_id,
                           c.had_parent, c.parent_author, c.parent_excerpt, c.text, c.created,
                           u.name AS author_name, u.username AS author_username,
                           p.text AS live_parent_text, pu.name AS live_parent_name
                    FROM comments c
                    JOIN users u ON u.id = c.user_id
                    LEFT JOIN comments p ON p.id = c.parent_id
                    LEFT JOIN users pu ON pu.id = p.user_id
                    WHERE c.chapter = ? AND (? = 0 OR c.rowid < ?)
                    ORDER BY c.rowid DESC
                    LIMIT 51
                    """,
                    (chapter, before, before),
                ).fetchall()
            return total, rows

        total, rows = community.run(query)
        items = [_serialize_comment(r, viewer) for r in rows[:50]]
        next_cursor = rows[49]["cursor"] if len(rows) > 50 else None
        return {"items": items, "total": total, "next": next_cursor}

    @app.post("/api/chapters/{chapter}/comments", status_code=201)
    def add_comment(chapter: str, payload: CommentPayload, request: Request):
        u = _require_user(request)
        _check_chapter(chapter)
        text = payload.text.strip()
        if not text:
            raise HTTPException(422, "请填写评论内容")
        now = int(time.time())
        cid = secrets.token_hex(16)

        def insert():
            with community.connect() as conn:
                conn.execute("BEGIN IMMEDIATE")
                recent = conn.execute(
                    "SELECT COUNT(*) c FROM comments WHERE user_id = ? AND created > ?",
                    (u["id"], now - 60),
                ).fetchone()["c"]
                if recent >= 10:
                    raise HTTPException(429, "发表评论太频繁，请稍后再试")

                parent_id = None
                had_parent = 0
                parent_author = ""
                parent_excerpt = ""
                if payload.parentId:
                    parent = conn.execute(
                        "SELECT c.id, c.chapter, c.text, u.name AS author_name "
                        "FROM comments c JOIN users u ON u.id = c.user_id WHERE c.id = ?",
                        (payload.parentId,),
                    ).fetchone()
                    if not parent or parent["chapter"] != chapter:
                        raise HTTPException(422, "回复的评论不存在或已删除")
                    parent_id = parent["id"]
                    had_parent = 1
                    parent_author = parent["author_name"]
                    parent_excerpt = parent["text"][:140]

                conn.execute(
                    "INSERT INTO comments(id, chapter, user_id, parent_id, had_parent, parent_author, parent_excerpt, text, created) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (cid, chapter, u["id"], parent_id, had_parent, parent_author, parent_excerpt, text, now),
                )
                row = conn.execute(
                    """
                    SELECT c.rowid AS cursor, c.id, c.chapter, c.user_id, c.parent_id,
                           c.had_parent, c.parent_author, c.parent_excerpt, c.text, c.created,
                           u.name AS author_name, u.username AS author_username,
                           p.text AS live_parent_text, pu.name AS live_parent_name
                    FROM comments c
                    JOIN users u ON u.id = c.user_id
                    LEFT JOIN comments p ON p.id = c.parent_id
                    LEFT JOIN users pu ON pu.id = p.user_id
                    WHERE c.id = ?
                    """,
                    (cid,),
                ).fetchone()
            return row

        row = community.run(insert)
        community.mark_dirty(immediate=True)
        return {"id": cid, "item": _serialize_comment(row, u)}

    @app.delete("/api/comments/{comment_id}")
    def delete_comment(comment_id: str, request: Request):
        u = _require_user(request)

        def remove():
            with community.connect() as conn:
                row = conn.execute("SELECT user_id FROM comments WHERE id = ?", (comment_id,)).fetchone()
                if not row:
                    raise HTTPException(404, "评论不存在或已删除")
                if row["user_id"] != u["id"] and u["sub"] not in admins:
                    raise HTTPException(403, "只能删除自己发表的评论")
                conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))

        community.run(remove)
        community.mark_dirty(immediate=True)
        return {"ok": True}

    # Explicit static asset allowlist — never expose app.py, .data, session.key, tests, or scripts
    @app.get("/")
    def serve_index():
        return FileResponse(ROOT / "index.html", headers={"Cache-Control": "no-cache"})

    @app.get("/deployment.json")
    def serve_deployment():
        path = ROOT / "deployment.json"
        if not path.exists():
            raise HTTPException(404)
        return FileResponse(path, headers={"Cache-Control": "no-store"})

    for directory in ("assets", "content", "media", "contributors", "chapters"):
        dir_path = ROOT / directory
        if dir_path.exists():
            app.mount(f"/{directory}", StaticFiles(directory=dir_path), name=directory)

    for doc_name in ("README.md", "README_EN.md", "CONTRIBUTING.md", "LICENSE"):
        doc_path = ROOT / doc_name
        if doc_path.exists():
            def _make_doc(p: Path):
                def _serve():
                    return FileResponse(p)
                return _serve

            app.add_api_route(f"/{doc_name}", _make_doc(doc_path), methods=["GET"])

    # Expose handles for testing & observability
    app.state.community = community
    app.state.analytics = analytics
    app.state.oauth = oauth
    app.state.base_url = base
    return app


app = create_app()
