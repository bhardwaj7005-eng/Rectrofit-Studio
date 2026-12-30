# -*- coding: utf-8 -*-
"""RECTROFIT Cloud — software licence (activation code) for the PC programs, e.g. the Itsybizz Hardness Tester.
Sirf Python stdlib. Activation code = Ed25519 signature on (PRODUCT + PC ka request code).
PC program ke paas sirf PUBLIC key hoti hai (jaanch sakta hai, bana nahi sakta). Gupt key sirf portal par:
env RF_LIC_KEY (64 hex) — Render dashboard me secret; GitHub / log / API me kabhi nahi."""
import base64
import hashlib

PUBLIC_KEY = "a24a367910826c9ffe00d6294b481adde6b56918bf89fd2a6de3dcfebb92104c"       # hardness-app/licensing.py me yahi public key hai
PRODUCT = b"ITSYBIZZ-HARDNESS-1|"
REQ_LEN = 16            # request code: 16 base32 akshar (ABCD-EFGH-IJKL-MNOP)

# ---------------------------------------------------------------- Ed25519 (RFC 8032)
_P = 2 ** 255 - 19
_Q = 2 ** 252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, _P - 2, _P) % _P
_SQRT_M1 = pow(2, (_P - 1) // 4, _P)


def _add(a, b):
    A = (a[1] - a[0]) * (b[1] - b[0]) % _P
    B = (a[1] + a[0]) * (b[1] + b[0]) % _P
    C = 2 * a[3] * b[3] * _D % _P
    D = 2 * a[2] * b[2] % _P
    E, F, G, H = B - A, D - C, D + C, B + A
    return E * F % _P, G * H % _P, F * G % _P, E * H % _P


def _mul(scalar, point):
    result = (0, 1, 1, 0)
    while scalar > 0:
        if scalar & 1:
            result = _add(result, point)
        point = _add(point, point)
        scalar >>= 1
    return result


def _same(a, b):
    return (a[0] * b[2] - b[0] * a[2]) % _P == 0 and (a[1] * b[2] - b[1] * a[2]) % _P == 0


def _recover_x(y, sign):
    if y >= _P:
        return None
    x2 = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P) % _P
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (_P + 3) // 8, _P)
    if (x * x - x2) % _P != 0:
        x = x * _SQRT_M1 % _P
    if (x * x - x2) % _P != 0:
        return None
    return _P - x if (x & 1) != sign else x


_GY = 4 * pow(5, _P - 2, _P) % _P
_GX = _recover_x(_GY, 0)
_G = (_GX, _GY, 1, _GX * _GY % _P)


def _compress(point):
    z = pow(point[2], _P - 2, _P)
    x, y = point[0] * z % _P, point[1] * z % _P
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _decompress(data):
    if len(data) != 32:
        return None
    y = int.from_bytes(data, "little")
    sign, y = y >> 255, y & ((1 << 255) - 1)
    x = _recover_x(y, sign)
    return None if x is None else (x, y, 1, x * y % _P)


def _hash_q(data):
    return int.from_bytes(hashlib.sha512(data).digest(), "little") % _Q


def _expand(secret):
    digest = hashlib.sha512(secret).digest()
    a = int.from_bytes(digest[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, digest[32:]


def public_from_secret(secret):
    return _compress(_mul(_expand(secret)[0], _G))


def sign(secret, message):
    """Needs the private key. The program itself never calls this."""
    a, prefix = _expand(secret)
    public = _compress(_mul(a, _G))
    r = _hash_q(prefix + message)
    r_point = _compress(_mul(r, _G))
    s = (r + _hash_q(r_point + public + message) * a) % _Q
    return r_point + int.to_bytes(s, 32, "little")


def verify(public, message, signature):
    if len(public) != 32 or len(signature) != 64:
        return False
    a_point, r_point = _decompress(public), _decompress(signature[:32])
    s = int.from_bytes(signature[32:], "little")
    if a_point is None or r_point is None or s >= _Q:
        return False
    h = _hash_q(signature[:32] + public + message)
    return _same(_mul(s, _G), _add(r_point, _mul(h, a_point)))



# ---------------------------------------------------------------- codes
def _group(text, size):
    return "-".join(text[i:i + size] for i in range(0, len(text), size))


def clean(code):
    return "".join(ch for ch in str(code or "").upper() if ch.isalnum())


def req_ok(req):
    r = clean(req)
    return len(r) == REQ_LEN and all(ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567" for ch in r)


def req_show(req):
    return _group(clean(req), 4)


def secret_from_hex(text):
    """Gupt key (64 hex) -> bytes, ya None. Public key se mel na khaye to bhi None (PC use mana kar dete)."""
    try:
        secret = bytes.fromhex(str(text or "").strip())
    except ValueError:
        return None
    if len(secret) != 32 or public_from_secret(secret).hex() != PUBLIC_KEY:
        return None
    return secret


def make_code(secret, req):
    signature = sign(secret, PRODUCT + clean(req).encode("ascii"))
    return _group(base64.b32encode(signature).decode("ascii").rstrip("="), 5)


def code_ok(code, req):
    text = clean(code)
    try:
        signature = base64.b32decode(text + "=" * (-len(text) % 8))
    except (ValueError, TypeError):
        return False
    return verify(bytes.fromhex(PUBLIC_KEY), PRODUCT + clean(req).encode("ascii"), signature)
