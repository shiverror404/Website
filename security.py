"""JARVIS admin security helpers. Sirf Python standard library: koi extra install nahi.

- Strong-password check
- Short-lived signed session tokens (admin password kabhi browser me store nahi hota)
- Optional TOTP 2FA (Google Authenticator / Authy), replay-safe
- Sliding-window brute-force limiter
- Proxy ke peeche sahi client IP
"""
import base64
import hashlib
import hmac
import secrets
import struct
import threading
import time

MIN_PASSWORD_LEN = 12
TOKEN_TTL = 1800  # 30 minute, uske baad dubara login
_WEAK = {"password", "admin", "jarvis", "qwerty", "123456", "letmein", "welcome", "iloveyou"}


def password_ok(pw: str) -> bool:
    """Kam se kam 12 characters, aur kamzor/ek-jaisa password nahi."""
    if not isinstance(pw, str) or len(pw) < MIN_PASSWORD_LEN or len(set(pw)) < 5:
        return False
    low = pw.lower()
    return not any(w in low for w in _WEAK) or len(pw) >= 20


def same(a: str, b: str) -> bool:
    """Constant-time compare; length bhi leak nahi hoti (dono ka hash compare hota hai)."""
    ha = hashlib.sha256((a or "").encode("utf-8", "ignore")).digest()
    hb = hashlib.sha256((b or "").encode("utf-8", "ignore")).digest()
    return hmac.compare_digest(ha, hb)


def derive_key(password: str, extra: str = "") -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), ("jarvis-admin-v2|" + extra).encode(), 120_000)


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _ua(ua: str) -> str:
    return hashlib.sha256((ua or "").encode("utf-8", "ignore")).hexdigest()[:16]


def issue_token(key: bytes, ua: str = "", ttl: int = TOKEN_TTL, now: float = None) -> str:
    now = time.time() if now is None else now
    payload = f"{int(now + ttl)}.{secrets.token_hex(8)}.{_ua(ua)}"
    sig = hmac.new(key, payload.encode(), hashlib.sha256).digest()
    return _b64(payload.encode()) + "." + _b64(sig)


def verify_token(key: bytes, token: str, ua: str = "", revoked=None, now: float = None):
    """Valid ho to token ka id (jti) lautata hai, warna None."""
    try:
        now = time.time() if now is None else now
        if not token or len(token) > 400 or token.count(".") != 1:
            return None
        p, s = token.split(".")
        payload = _unb64(p).decode()
        if not hmac.compare_digest(_unb64(s), hmac.new(key, payload.encode(), hashlib.sha256).digest()):
            return None
        exp, jti, uah = payload.split(".")
        if int(exp) < now or not hmac.compare_digest(uah, _ua(ua)):
            return None
        if revoked is not None and jti in revoked:
            return None
        return jti
    except Exception:
        return None


def totp_counter(secret_b32: str, code: str, now: float = None, window: int = 1):
    """Sahi code ho to uska time-step counter lautata hai (replay rokne ke liye), warna None."""
    try:
        code = (code or "").strip().replace(" ", "")
        if not (code.isdigit() and len(code) == 6):
            return None
        key = base64.b32decode(secret_b32.strip().replace(" ", "").upper() + "=" * (-len(secret_b32.strip().replace(" ", "")) % 8))
        now = time.time() if now is None else now
        base = int(now // 30)
        hit = None
        for c in range(base - window, base + window + 1):
            h = hmac.new(key, struct.pack(">Q", c), hashlib.sha1).digest()
            o = h[-1] & 15
            val = (struct.unpack(">I", h[o:o + 4])[0] & 0x7FFFFFFF) % 1_000_000
            if hmac.compare_digest(f"{val:06d}", code):
                hit = c
        return hit
    except Exception:
        return None


def new_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


class Limiter:
    """Sliding window: `limit` galtiyan `window` second me ho gayin to us key ko block."""

    def __init__(self, limit: int, window: int, max_keys: int = 5000):
        self.limit, self.window, self.max_keys = limit, window, max_keys
        self._d, self._lock = {}, threading.Lock()

    def _recent(self, key, now):
        r = [t for t in self._d.get(key, ()) if now - t < self.window]
        if r:
            self._d[key] = r
        else:
            self._d.pop(key, None)
        return r

    def wait(self, key, now: float = None) -> int:
        """Kitne second ruke rehna hai (0 = ok)."""
        now = time.time() if now is None else now
        with self._lock:
            r = self._recent(key, now)
            return int(r[0] + self.window - now) + 1 if len(r) >= self.limit else 0

    def fail(self, key, now: float = None):
        now = time.time() if now is None else now
        with self._lock:
            if len(self._d) >= self.max_keys:  # memory bharne se bachao
                for k in list(self._d)[: self.max_keys // 2]:
                    self._d.pop(k, None)
            self._d.setdefault(key, []).append(now)

    def reset(self, key):
        with self._lock:
            self._d.pop(key, None)


def client_ip(headers, peer: str, hops: int = 1) -> str:
    """X-Forwarded-For ka LEFT wala hissa user fake kar sakta hai, isliye right se `hops` wala lete hain
    (hops = tumhare aur internet ke beech kitne trusted proxy hain; Render ke liye 1)."""
    if hops > 0:
        parts = [p.strip() for p in (headers.get("x-forwarded-for", "") or "").split(",") if p.strip()]
        if len(parts) >= hops:
            return parts[-hops][:64]
    return (peer or "?")[:64]
