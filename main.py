"""
Vaulta - personal cloud storage on top of Telegram.
FastAPI + Telethon (MTProto). Files up to 2GB (4GB with Premium).

No database: every file is a Telegram message, its caption holds a small JSON
({"n": name, "f": folder}). Folders are virtual (+ optional "#folder /path" marker messages).
"""
import asyncio
import hashlib
import hmac
import json
import mimetypes
import os
import re
import shutil
import tempfile
import time
from contextlib import asynccontextmanager
from typing import List, Optional
from urllib.parse import quote

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse
from pydantic import BaseModel
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl.types import DocumentAttributeFilename

# ───────────────────────── config ─────────────────────────
API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION_STRING = os.environ["SESSION_STRING"]
APP_PASSWORD = os.environ["APP_PASSWORD"]
STORAGE_CHAT = os.environ.get("STORAGE_CHAT", "me").strip()  # "me" = Saved Messages, or channel id / @username
TOKEN_SECRET = os.environ.get("TOKEN_SECRET") or hashlib.sha256(
    (SESSION_STRING + APP_PASSWORD).encode()
).hexdigest()
TOKEN_TTL = 60 * 60 * 24 * 30  # 30 days
MEDIA_TTL = 60 * 60 * 2  # short-lived token for <img>/<video> URLs
CHUNK = 512 * 1024  # must divide 1MB and be divisible by 4096
HERE = os.path.dirname(os.path.abspath(__file__))

client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)
entity = None
MAX_FILE = 2000 * 1024 * 1024

IDX = {"t": 0.0, "files": [], "markers": {}}  # markers: path -> [message ids]
idx_lock = asyncio.Lock()
INDEX_TTL = 90


@asynccontextmanager
async def lifespan(app: FastAPI):
    global entity, MAX_FILE
    await client.connect()
    if not await client.is_user_authorized():
        raise RuntimeError("SESSION_STRING غير صالح - أعد توليده بـ gen_session.py")
    me = await client.get_me()
    MAX_FILE = (4000 if getattr(me, "premium", False) else 2000) * 1024 * 1024
    if STORAGE_CHAT.lower() == "me":
        entity = "me"
    else:
        await client.get_dialogs()
        key = int(STORAGE_CHAT) if re.fullmatch(r"-?\d+", STORAGE_CHAT) else STORAGE_CHAT
        entity = await client.get_entity(key)
    yield
    await client.disconnect()


# API docs are disabled: they only advertise your server to scanners
app = FastAPI(title="Vaulta", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
# Optional: restrict which sites may call your server, e.g.
#   ALLOWED_ORIGINS=https://vaulta.example.workers.dev,https://my.site
_origins = [o.strip().rstrip("/") for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()]
if len(APP_PASSWORD) < 8:
    print("WARNING: APP_PASSWORD is shorter than 8 characters, use a longer one.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins or ["*"],  # auth is a Bearer token, no cookies
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Range", "Content-Length", "Accept-Ranges"],
)

# ───────────────────────── auth ─────────────────────────
def _sign(ts: int, kind: str = "") -> str:
    return hmac.new(TOKEN_SECRET.encode(), (kind + str(ts)).encode(), hashlib.sha256).hexdigest()


def make_token() -> str:
    ts = int(time.time())
    return f"{ts}.{_sign(ts)}"


def make_media_token() -> str:
    ts = int(time.time())
    return f"m{ts}.{_sign(ts, 'm')}"


def token_valid(tok: str, media: bool = False) -> bool:
    try:
        ts_s, sig = tok.split(".", 1)
        kind = "m" if ts_s.startswith("m") else ""
        if media != bool(kind):
            return False
        ts = int(ts_s[1:] if kind else ts_s)
    except Exception:
        return False
    ttl = MEDIA_TTL if kind else TOKEN_TTL
    return hmac.compare_digest(sig, _sign(ts, kind)) and 0 <= time.time() - ts < ttl


def auth(request: Request, t: Optional[str] = None, media: bool = False):
    """Bearer = session token. The ?t= query is accepted only on media routes
    and only with a short-lived media token (or a session token for old UIs)."""
    h = request.headers.get("authorization", "")
    if h.lower().startswith("bearer "):
        tok, m = h[7:].strip(), False
        ok = token_valid(tok)
    else:
        tok = t or ""
        ok = media and (token_valid(tok, True) or token_valid(tok))
    if not ok:
        raise HTTPException(401, "unauthorized")


_fails = {}


def client_ip(request: Request) -> str:
    xf = request.headers.get("x-forwarded-for")
    return (xf.split(",")[0].strip() if xf else (request.client.host if request.client else "?"))


# ───────────────────────── helpers ─────────────────────────
def norm(p: str) -> str:
    parts = [s.strip() for s in (p or "").replace("\\", "/").split("/")]
    parts = [s for s in parts if s and s not in (".", "..")]
    return ("/" + "/".join(parts))[:300]


def parse_caption(text: Optional[str]) -> dict:
    if text and text.startswith("{"):
        try:
            d = json.loads(text)
            if isinstance(d, dict):
                return d
        except Exception:
            pass
    return {}


def caption_of(name: str, folder: str) -> str:
    return json.dumps({"n": name[:200], "f": norm(folder)}, ensure_ascii=False)


def item_from(m) -> dict:
    d = parse_caption(m.message)
    f = m.file
    name = d.get("n") or (f.name if f else None) or f"file_{m.id}{(f.ext or '') if f else ''}"
    return {
        "id": m.id,
        "name": name,
        "folder": norm(d.get("f", "/")),
        "size": int(f.size or 0) if f else 0,
        "mime": (f.mime_type or "") if f else "",
        "date": int(m.date.timestamp()),
        "thumb": bool(m.photo or (m.document and getattr(m.document, "thumbs", None))),
    }


async def get_index(force: bool = False) -> dict:
    if not force and IDX["t"] and time.time() - IDX["t"] < INDEX_TTL:
        return IDX
    async with idx_lock:
        if not force and IDX["t"] and time.time() - IDX["t"] < INDEX_TTL:
            return IDX
        files, markers = [], {}
        async for m in client.iter_messages(entity, limit=None):
            if m.file:
                files.append(item_from(m))
            elif m.message and m.message.startswith("#folder "):
                markers.setdefault(norm(m.message[8:]), []).append(m.id)
        IDX["files"], IDX["markers"], IDX["t"] = files, markers, time.time()
        return IDX


def find_file(mid: int) -> Optional[dict]:
    return next((x for x in IDX["files"] if x["id"] == mid), None)


# ───────────────────────── routes ─────────────────────────
class LoginIn(BaseModel):
    password: str


class RenameIn(BaseModel):
    id: int
    name: str


class MoveIn(BaseModel):
    ids: List[int]
    folder: str


class DeleteIn(BaseModel):
    ids: List[int]


class FolderIn(BaseModel):
    path: str


@app.api_route("/api/health", methods=["GET", "HEAD"])
async def health():
    return {"ok": True, "app": "vaulta"}


@app.get("/")
async def root():
    p = os.path.join(HERE, "index.html")
    if os.path.exists(p):
        return FileResponse(p, media_type="text/html")
    return {"ok": True, "app": "Vaulta"}


@app.post("/api/login")
async def login(body: LoginIn, request: Request):
    ip = client_ip(request)
    now = time.time()
    recent = [x for x in _fails.get(ip, []) if now - x < 600]
    _fails[ip] = recent
    if len(recent) >= 8:
        raise HTTPException(429, "محاولات كثيرة، انتظر 10 دقائق")
    if not hmac.compare_digest(body.password.encode(), APP_PASSWORD.encode()):
        recent.append(now)
        await asyncio.sleep(1)
        raise HTTPException(401, "كلمة السر غير صحيحة")
    _fails.pop(ip, None)
    return {"token": make_token()}


@app.post("/api/media-token")
async def media_token(request: Request):
    auth(request)
    return {"token": make_media_token(), "ttl": MEDIA_TTL}


@app.get("/api/list")
async def api_list(request: Request, refresh: int = 0, t: Optional[str] = Query(None)):
    auth(request, t)
    idx = await get_index(bool(refresh))
    return {
        "files": idx["files"],
        "folders": sorted(idx["markers"].keys()),
        "total_size": sum(f["size"] for f in idx["files"]),
        "max_file": MAX_FILE,
    }


@app.post("/api/upload")
async def api_upload(
    request: Request,
    file: UploadFile = File(...),
    folder: str = Form("/"),
    t: Optional[str] = Query(None),
):
    auth(request, t)
    name = os.path.basename((file.filename or "file").replace("\\", "/")) or "file"
    ext = os.path.splitext(name)[1][:12]
    fd, tmp = tempfile.mkstemp(suffix=ext)
    os.close(fd)
    try:
        def _copy():
            with open(tmp, "wb") as out:
                shutil.copyfileobj(file.file, out, 1024 * 1024)

        await run_in_threadpool(_copy)
        size = os.path.getsize(tmp)
        if size == 0:
            raise HTTPException(400, "الملف فارغ")
        if size > MAX_FILE:
            raise HTTPException(413, f"الملف أكبر من الحد المسموح ({MAX_FILE // (1024 * 1024)}MB)")
        folder = norm(folder)
        msg = await client.send_file(
            entity,
            tmp,
            caption=caption_of(name, folder),
            force_document=True,
            attributes=[DocumentAttributeFilename(name)],
            part_size_kb=512,
        )
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass
        await file.close()
    await get_index()
    item = item_from(msg)
    item["name"], item["folder"] = name, folder
    IDX["files"].insert(0, item)
    return item


def _range(header: Optional[str], size: int):
    start, end, partial = 0, size - 1, False
    if header:
        mt = re.match(r"bytes=(\d*)-(\d*)", header)
        if mt:
            a, b = mt.groups()
            if a == "" and b != "":
                start = max(0, size - int(b))
            else:
                start = int(a or 0)
                if b:
                    end = min(int(b), size - 1)
            partial = True
    return start, end, partial


@app.get("/api/file/{mid}")
async def api_file(mid: int, request: Request, t: Optional[str] = Query(None), dl: int = 0):
    auth(request, t, media=True)
    m = await client.get_messages(entity, ids=mid)
    if not m or not m.file:
        raise HTTPException(404, "الملف غير موجود")
    size = int(m.file.size or 0)
    name = parse_caption(m.message).get("n") or m.file.name or f"file_{mid}{m.file.ext or ''}"
    mime = m.file.mime_type or mimetypes.guess_type(name)[0] or "application/octet-stream"
    # active content (html/svg/xml) is never rendered inline from the server's origin
    active = mime.split(";")[0].strip().lower() in ("text/html", "image/svg+xml", "application/xhtml+xml", "text/xml", "application/xml")
    disp = "attachment" if (dl or active) else "inline"
    headers = {
        "X-Content-Type-Options": "nosniff",
        "Accept-Ranges": "bytes",
        "Content-Disposition": f"{disp}; filename*=UTF-8''{quote(name)}",
        "Cache-Control": "private, max-age=3600",
    }
    if size == 0:
        return Response(b"", media_type=mime, headers=headers)
    start, end, partial = _range(request.headers.get("range"), size)
    if start > end or start >= size:
        return Response(status_code=416, headers={"Content-Range": f"bytes */{size}"})
    length = end - start + 1
    headers["Content-Length"] = str(length)
    if partial:
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"

    async def gen():
        aligned = start - (start % CHUNK)
        skip = start - aligned
        remaining = length
        async for chunk in client.iter_download(m.media, offset=aligned, request_size=CHUNK):
            if skip:
                chunk = chunk[skip:]
                skip = 0
            if len(chunk) > remaining:
                chunk = chunk[:remaining]
            remaining -= len(chunk)
            if chunk:
                yield bytes(chunk)
            if remaining <= 0:
                break

    return StreamingResponse(gen(), status_code=206 if partial else 200, media_type=mime, headers=headers)


@app.get("/api/thumb/{mid}")
async def api_thumb(mid: int, request: Request, t: Optional[str] = Query(None)):
    auth(request, t, media=True)
    m = await client.get_messages(entity, ids=mid)
    if not m or not m.file:
        raise HTTPException(404)
    data = await client.download_media(m, file=bytes, thumb=-1)
    if not data:
        raise HTTPException(404)
    return Response(bytes(data), media_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})


@app.post("/api/rename")
async def api_rename(body: RenameIn, request: Request, t: Optional[str] = Query(None)):
    auth(request, t)
    await get_index()
    f = find_file(body.id)
    if not f:
        raise HTTPException(404, "الملف غير موجود")
    name = body.name.strip().replace("/", "_")[:200]
    if not name:
        raise HTTPException(400, "اسم غير صالح")
    await client.edit_message(entity, body.id, caption_of(name, f["folder"]))
    f["name"] = name
    return {"ok": True}


@app.post("/api/move")
async def api_move(body: MoveIn, request: Request, t: Optional[str] = Query(None)):
    auth(request, t)
    await get_index()
    folder = norm(body.folder)
    for mid in body.ids:
        f = find_file(mid)
        if not f:
            continue
        await client.edit_message(entity, mid, caption_of(f["name"], folder))
        f["folder"] = folder
    return {"ok": True}


@app.post("/api/delete")
async def api_delete(body: DeleteIn, request: Request, t: Optional[str] = Query(None)):
    auth(request, t)
    await get_index()
    if body.ids:
        await client.delete_messages(entity, body.ids)
        gone = set(body.ids)
        IDX["files"] = [f for f in IDX["files"] if f["id"] not in gone]
    return {"ok": True}


@app.post("/api/folder")
async def api_folder(body: FolderIn, request: Request, t: Optional[str] = Query(None)):
    auth(request, t)
    await get_index()
    path = norm(body.path)
    if path == "/":
        raise HTTPException(400, "مسار غير صالح")
    if path not in IDX["markers"]:
        msg = await client.send_message(entity, "#folder " + path)
        IDX["markers"][path] = [msg.id]
    return {"ok": True, "path": path}


@app.post("/api/folder/delete")
async def api_folder_delete(body: FolderIn, request: Request, t: Optional[str] = Query(None)):
    auth(request, t)
    await get_index()
    path = norm(body.path)
    if path == "/":
        raise HTTPException(400, "مسار غير صالح")
    inside = lambda p: p == path or p.startswith(path + "/")
    ids = [f["id"] for f in IDX["files"] if inside(f["folder"])]
    for p in [p for p in IDX["markers"] if inside(p)]:
        ids += IDX["markers"].pop(p)
    if ids:
        await client.delete_messages(entity, ids)
    IDX["files"] = [f for f in IDX["files"] if not inside(f["folder"])]
    return {"ok": True}
