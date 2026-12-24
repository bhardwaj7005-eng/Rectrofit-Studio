# -*- coding: utf-8 -*-
"""RECTROFIT firmware signature — ECDSA P-256 + SHA-256, sirf Python stdlib (koi pip nahi).
Board (U2.7+) mbedtls_ecdsa_verify se wahi check karta hai: sig = r||s (64 byte) on SHA-256(poori .bin).
Private key sirf super admin ke PC par (portal / VPS par kabhi nahi). Portal ke paas sirf public key (fw_pubkey.txt)."""
import hashlib, hmac, json, re, secrets

P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
A = P - 3
B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296, 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)
INF = (0, 1, 0)
TAG_RE = re.compile(rb"RFFW:([UF]\d{1,2}\.\d{1,2}[A-Za-z0-9._-]{0,8}):RFFW")   # firmware me: "RFFW:" FW_VERSION ":RFFW" (U = universal, F = factory)

def _dbl(p):
    X, Y, Z = p
    if not Z or not Y: return INF
    YY = Y * Y % P; S = 4 * X * YY % P; ZZ = Z * Z % P
    M = 3 * (X - ZZ) * (X + ZZ) % P                       # a = -3
    X3 = (M * M - 2 * S) % P
    return (X3, (M * (S - X3) - 8 * YY * YY) % P, 2 * Y * Z % P)
def _add(p, q):
    if not p[2]: return q
    if not q[2]: return p
    X1, Y1, Z1 = p; X2, Y2, Z2 = q
    Z1Z1 = Z1 * Z1 % P; Z2Z2 = Z2 * Z2 % P
    U1 = X1 * Z2Z2 % P; U2 = X2 * Z1Z1 % P
    S1 = Y1 * Z2 * Z2Z2 % P; S2 = Y2 * Z1 * Z1Z1 % P
    if U1 == U2: return _dbl(p) if S1 == S2 else INF
    H = (U2 - U1) % P; R = (S2 - S1) % P
    HH = H * H % P; HHH = H * HH % P; V = U1 * HH % P
    X3 = (R * R - HHH - 2 * V) % P
    return (X3, (R * (V - X3) - S1 * HHH) % P, H * Z1 * Z2 % P)
def _mul(k, pt):
    R = INF; Q = (pt[0], pt[1], 1)
    for bit in bin(k)[2:]:
        R = _dbl(R)
        if bit == "1": R = _add(R, Q)
    return R
def _aff(p):
    if not p[2]: return None
    zi = pow(p[2], -1, P); zi2 = zi * zi % P
    return (p[0] * zi2 % P, p[1] * zi2 * zi % P)
def on_curve(pt): x, y = pt; return 0 <= x < P and 0 <= y < P and (y * y - (x * x * x + A * x + B)) % P == 0

def keygen():
    d = secrets.randbelow(N - 1) + 1
    return d, _aff(_mul(d, G))
def pub_bytes(Q): return b"\x04" + Q[0].to_bytes(32, "big") + Q[1].to_bytes(32, "big")
def pub_from_hex(h):
    b = bytes.fromhex(re.sub(r"\s", "", h))
    if len(b) != 65 or b[0] != 4: raise ValueError("public key must be 65 bytes (04 X Y)")
    Q = (int.from_bytes(b[1:33], "big"), int.from_bytes(b[33:], "big"))
    if not on_curve(Q): raise ValueError("public key is not on the curve")
    return Q
def pub_id(Q): return hashlib.sha256(pub_bytes(Q)).hexdigest()[:16]

def _k6979(d, h):
    x = d.to_bytes(32, "big"); hh = (int.from_bytes(h, "big") % N).to_bytes(32, "big")
    V = b"\x01" * 32; K = b"\x00" * 32
    K = hmac.new(K, V + b"\x00" + x + hh, hashlib.sha256).digest(); V = hmac.new(K, V, hashlib.sha256).digest()
    K = hmac.new(K, V + b"\x01" + x + hh, hashlib.sha256).digest(); V = hmac.new(K, V, hashlib.sha256).digest()
    while True:
        V = hmac.new(K, V, hashlib.sha256).digest(); k = int.from_bytes(V, "big")
        if 1 <= k < N: yield k
        K = hmac.new(K, V + b"\x00", hashlib.sha256).digest(); V = hmac.new(K, V, hashlib.sha256).digest()
def sign_hash(d, h):
    """h = 32 byte SHA-256 -> 64 byte r||s (RFC 6979, k random nahi)"""
    z = int.from_bytes(h, "big")
    for k in _k6979(d, h):
        r = _aff(_mul(k, G))[0] % N
        if not r: continue
        s = pow(k, -1, N) * (z + r * d) % N
        if s: return r.to_bytes(32, "big") + s.to_bytes(32, "big")
def verify_hash(Q, h, sig):
    if len(sig) != 64 or len(h) != 32: return False
    r = int.from_bytes(sig[:32], "big"); s = int.from_bytes(sig[32:], "big")
    if not (1 <= r < N and 1 <= s < N): return False
    w = pow(s, -1, N); z = int.from_bytes(h, "big")
    X = _aff(_add(_mul(z * w % N, G), _mul(r * w % N, Q)))
    return bool(X) and X[0] % N == r

def fw_ver(binb):
    """ESP32 app .bin (0xE9) + RECTROFIT tag -> version (jaise U2.7); warna ValueError"""
    if len(binb) < 1024 or binb[0] != 0xE9: raise ValueError("Not an ESP32 app .bin (merged.bin / wrong file?) — the *.ino.bin is required")
    m = TAG_RE.findall(binb)
    if not m: raise ValueError("This .bin has no RECTROFIT version tag (not Universal U2.7+ / Factory F1.0+, or different code) — cloud OTA is not possible")
    return m[0].decode()
def make_sig(binb, d, Q):
    h = hashlib.sha256(binb).digest()
    sig = sign_hash(d, h)
    assert verify_hash(Q, h, sig)
    return {"v": 1, "ver": fw_ver(binb), "size": len(binb), "sha256": h.hex(), "sig": sig.hex(), "key": pub_id(Q)}
def check_sig(binb, sj, Q=None):
    """portal / test: .bin + .rfsig sahi? -> (ok, kaaran, ver)"""
    try:
        s = sj if isinstance(sj, dict) else json.loads(sj)
        ver = fw_ver(binb)
    except ValueError as e: return False, str(e), ""
    h = hashlib.sha256(binb).digest()
    if s.get("size") != len(binb) or str(s.get("sha256", "")).lower() != h.hex(): return False, ".rfsig does not belong to this .bin (size / SHA-256 mismatch) — choose the matching pair", ver
    if s.get("ver") != ver: return False, f".rfsig is for version {s.get('ver')} but the .bin is {ver}", ver
    try: sig = bytes.fromhex(str(s.get("sig", "")))
    except ValueError: return False, "Invalid signature", ver
    if len(sig) != 64: return False, "Invalid signature", ver
    if Q is not None and not verify_hash(Q, h, sig): return False, "Signature does not match this portal's public key (signed with a different key?)", ver
    return True, "", ver
