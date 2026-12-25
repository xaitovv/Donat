import os, sys, tempfile
os.environ.setdefault("BOT_TOKEN", "123:TEST")
os.environ["TENANT_DIR"] = tempfile.mkdtemp()
os.environ["DATA_DIR"] = os.environ["TENANT_DIR"]
os.environ["AUTH_SECRET"] = "test-secret"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import database as D


def test_secret_roundtrip_and_legacy():
    e = D.sec_enc("Login: a\nParol: b")
    assert e.startswith("enc1:") and "Parol" not in e
    assert D.sec_dec(e) == "Login: a\nParol: b"
    assert D.sec_dec("Login: old") == "Login: old"      # eski ochiq yozuv
    assert D.sec_enc(e) == e                              # ikki marta shifrlanmaydi


def test_secret_key_fallback(monkeypatch):
    e = D.sec_enc("x")
    monkeypatch.setenv("AUTH_SECRET", "")
    monkeypatch.setenv("BOT_TOKEN", "123:TEST")
    monkeypatch.setenv("TENANT_KEY", "")
    assert D.sec_dec(e) == ""                             # boshqa kalit: ochilmaydi, xato bermaydi


def test_market_secret_encrypted_at_rest_and_buy_atomic():
    D.user(1, "seller"); D.user(2, "buyer")
    D.q("UPDATE users SET balance=100 WHERE id=2")
    mid = D.mk_add(1, "T", "src", "", 50.0, "", "Login: l\nParol: p", [])
    assert D.mk_get(mid)["secret"].startswith("enc1:")
    D.mk_set(mid, ("pending",), "active")
    res, m, get = D.mk_buy(mid, 2, 10)
    assert res == "ok" and D.sec_dec(m["secret"]) == "Login: l\nParol: p"
    assert D.q("SELECT balance FROM users WHERE id=2").fetchone()["balance"] == 50.0
    assert D.mk_buy(mid, 2, 10)[0] == "gone"              # ikkinchi marta sotib bo'lmaydi
    assert D.q("SELECT balance FROM users WHERE id=2").fetchone()["balance"] == 50.0


def test_promo_single_use_per_user_and_limit():
    D.user(3, "a"); D.user(4, "b")
    D.promo_create("CODE1234", 10, 1, 0)
    assert D.promo_redeem(3, "CODE1234")[0] == "ok"
    assert D.promo_redeem(3, "CODE1234")[0] in ("already", "used_up")
    assert D.promo_redeem(4, "CODE1234")[0] == "used_up"
    assert D.promo_redeem(4, "NOPE0000")[0] == "notfound"
    assert D.q("SELECT balance FROM users WHERE id=3").fetchone()["balance"] == 10


def test_email_code_lockout():
    import webauth as W
    code, why = W.issue_code("t@example.com")
    assert code and why is None
    for _ in range(W.MAX_TRIES): assert W.check_code("t@example.com", "000000") is False
    assert W.check_code("t@example.com", code) is False    # urinishlar tugagach to'g'ri kod ham o'tmaydi


def test_heal_rolls_back_stale_transaction():
    D._begin()
    assert D.db.in_transaction
    D.q("SELECT 1")                      # q() stale tranzaksiyani tuzatishi kerak
    assert not D.db.in_transaction
    D._begin(); D.db.execute("COMMIT")   # keyingi BEGIN buzilmaydi


def _bal(uid):
    return D.q("SELECT balance FROM users WHERE id=?", (uid,)).fetchone()["balance"]


def test_order_debit_and_single_refund():
    D.user(10, "c"); D.q("UPDATE users SET balance=50 WHERE id=10")
    assert D.buy(10, "UC", "1", 80) is None and _bal(10) == 50      # mablag' yetmaydi
    oid = D.buy(10, "UC", "1", 30)
    assert oid > 0 and _bal(10) == 20
    assert D.buy(10, "UC", "1", 30) == -2 and _bal(10) == 20        # ikki marta bosish
    assert D.cancel_order(oid) and _bal(10) == 50
    assert D.cancel_order(oid) is None and _bal(10) == 50           # ikki marta qaytmaydi


def test_topup_approved_only_once():
    D.user(11, "d")
    tid = D.add_topup(11, 25, "dc")
    assert D.approve_topup(tid, 2) and _bal(11) == 25
    assert D.approve_topup(tid, 2) is None and _bal(11) == 25
