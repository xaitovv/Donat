"""Render bepul rejasida fayllar har deploy va uyquda tozalanadi. Shuning uchun baza nusxasi admin chatida (qadalgan xabar sifatida)
saqlanadi va server yangidan ishga tushganda shu yerdan tiklanadi."""
import json, os, sqlite3, urllib.request
import config as C, tenant as T, gdrive as GD

API = "https://api.telegram.org"

def _call(method, params):
    req = urllib.request.Request(f"{API}/bot{C.BOT_TOKEN}/{method}", data=json.dumps(params).encode(),
                                 headers={"content-type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r: return json.loads(r.read().decode())

STATUS = ""; STATUSES = {}   # STATUSES: mijoz ID -> oxirgi tiklash natijasi
def restore(path):
    global STATUS
    STATUS = _restore(path); STATUSES[T.current().id] = STATUS; return STATUS

def _tg_data():
    """Telegramdagi qadalgan zaxira baytlari yoki (None, sabab)."""
    if not (C.BOT_TOKEN and C.ADMIN_ID): return None, "BOT_TOKEN/ADMIN_ID yo'q"
    pm = ((_call("getChat", {"chat_id": C.ADMIN_ID}).get("result") or {}).get("pinned_message")) or {}
    doc = pm.get("document") or {}
    if not str(doc.get("file_name", "")).startswith("diavex-backup"): return None, "zaxira topilmadi (hali yaratilmagan)"
    fp = _call("getFile", {"file_id": doc["file_id"]})["result"]["file_path"]
    with urllib.request.urlopen(f"{API}/file/bot{C.BOT_TOKEN}/{fp}", timeout=60) as r: return r.read(), ""
def _gd_data():
    if not GD.enabled(): return None, ""
    d = GD.download(f"diavex-backup-t{T.current().id}.db")
    return d, ("" if d else "Drive'da zaxira yo'q")

def _restore(path):
    """Baza fayli yo'q bo'lsa (yangi deploy), zaxiradan tiklaydi: avval Telegram, bo'lmasa Google Drive. Qaytaradi: log uchun matn."""
    try:
        if os.path.exists(path) and os.path.getsize(path) > 4096: return "baza fayli bor, tiklash kerak emas"
        data, why, src = None, "", ""
        try: data, why = _tg_data(); src = "Telegram"
        except Exception as e: why = f"Telegram: {e!r}"
        if not data:
            try:
                data, w2 = _gd_data(); src = "Google Drive"
                if w2: why += " | " + w2
            except Exception as e: why += f" | Drive: {e!r}"
        if not data: return why or "zaxira topilmadi"
        tmp = path + ".restore"
        with open(tmp, "wb") as f: f.write(data)
        c = sqlite3.connect(tmp)
        try: ok = c.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        finally: c.close()
        if not ok or not data.startswith(b"SQLite format 3"):
            os.remove(tmp); return f"zaxira buzilgan ({src}), tiklanmadi"
        os.replace(tmp, path)
        return f"TIKLANDI ({len(data) // 1024} KB, {src})"
    except Exception as e:
        return f"tiklab bo'lmadi: {e!r}"
