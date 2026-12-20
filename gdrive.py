"""Google Drive zaxirasi (qo'shimcha, Telegram zaxirasi bilan birga ishlaydi). Yangi kutubxona kerak emas.
Render -> Environment: GDRIVE_CLIENT_ID, GDRIVE_CLIENT_SECRET, GDRIVE_REFRESH_TOKEN.
Scope: drive.file (faqat shu ilova yaratgan fayllarni ko'radi, Drive'ingizdagi boshqa fayllarga tegmaydi)."""
import json, os, time, uuid, urllib.error, urllib.request, urllib.parse

CID = os.getenv("GDRIVE_CLIENT_ID", "").strip()
SEC = os.getenv("GDRIVE_CLIENT_SECRET", "").strip()
RT = os.getenv("GDRIVE_REFRESH_TOKEN", "").strip()
def enabled(): return bool(CID and SEC and RT)

_tok = {"v": "", "exp": 0.0}
def _token():
    if _tok["v"] and time.time() < _tok["exp"] - 60: return _tok["v"]
    data = urllib.parse.urlencode({"client_id": CID, "client_secret": SEC, "refresh_token": RT, "grant_type": "refresh_token"}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=data), timeout=20) as r: j = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError("token olinmadi: " + e.read().decode("utf-8", "ignore")[:300].replace("\n", " ")) from None
    _tok.update(v=j["access_token"], exp=time.time() + int(j.get("expires_in", 3000)))
    return _tok["v"]
def _req(url, method="GET", data=None, headers=None, timeout=60):
    h = {"Authorization": "Bearer " + _token(), **(headers or {})}
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h, method=method), timeout=timeout) as r: return r.read()
def _find(name):
    q = "name='%s' and trashed=false" % name.replace("\\", "\\\\").replace("'", "\\'")
    j = json.loads(_req("https://www.googleapis.com/drive/v3/files?" + urllib.parse.urlencode({"q": q, "fields": "files(id)", "orderBy": "modifiedTime desc", "pageSize": 1})).decode())
    f = j.get("files") or []
    return f[0]["id"] if f else None

def upload(name, path):
    """Bitta fayl nomi bilan saqlaydi: bor bo'lsa ustiga yozadi (Drive eski versiyalarni o'zi saqlaydi), yo'q bo'lsa yaratadi."""
    with open(path, "rb") as f: data = f.read()
    fid = _find(name)
    if fid:
        _req(f"https://www.googleapis.com/upload/drive/v3/files/{fid}?uploadType=media", "PATCH", data, {"Content-Type": "application/octet-stream"}, 120)
    else:
        b = uuid.uuid4().hex
        body = (f"--{b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n" + json.dumps({"name": name}) + f"\r\n--{b}\r\nContent-Type: application/octet-stream\r\n\r\n").encode() + data + f"\r\n--{b}--".encode()
        _req("https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart", "POST", body, {"Content-Type": f"multipart/related; boundary={b}"}, 120)
    return len(data)

def download(name):
    """Bytes yoki None (fayl yo'q)."""
    fid = _find(name)
    return _req(f"https://www.googleapis.com/drive/v3/files/{fid}?alt=media", timeout=120) if fid else None
