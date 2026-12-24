# -*- coding: utf-8 -*-
"""
QR code (ISO/IEC 18004) — sirf Python stdlib, koi package nahi.  Board label (serial + MAC + IP) ke liye.
  encode(text, ecl="M") -> list[str]  (har row "0"/"1", 1 = kaala)   · version 1..10 apne aap · alphanumeric (A-Z 0-9 space $%*+-./:) ya byte (UTF-8)
  svg(rows, quiet=4) -> SVG text (ek path)
  decode(rows) -> text  (khud ki jaanch: format BCH, Reed-Solomon syndrome, data wapas)
"""
ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"
ECL_BITS = {"L": 1, "M": 0, "Q": 3, "H": 2}
# version 1..10: har block ke EC codeword, blocks ki ginti
ECC = {"L": ([7, 10, 15, 20, 26, 18, 20, 24, 30, 18], [1, 1, 1, 1, 1, 2, 2, 2, 2, 4]),
       "M": ([10, 16, 26, 18, 24, 16, 18, 22, 22, 26], [1, 1, 1, 2, 2, 4, 4, 4, 5, 5]),
       "Q": ([13, 22, 18, 26, 18, 24, 18, 22, 20, 24], [1, 1, 2, 2, 4, 4, 6, 6, 8, 8]),
       "H": ([17, 28, 22, 16, 22, 28, 26, 26, 24, 28], [1, 1, 2, 4, 4, 4, 5, 6, 8, 8])}
ALIGN = [[], [6, 18], [6, 22], [6, 26], [6, 30], [6, 34], [6, 22, 38], [6, 24, 42], [6, 26, 46], [6, 28, 50]]

def _gmul(x, y):
    z = 0
    for i in reversed(range(8)):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        z ^= ((y >> i) & 1) * x
    return z & 0xFF
def _rs_div(deg):
    r = [0] * (deg - 1) + [1]; root = 1
    for _ in range(deg):
        for j in range(deg):
            r[j] = _gmul(r[j], root)
            if j + 1 < deg: r[j] ^= r[j + 1]
        root = _gmul(root, 2)
    return r
def _rs_rem(data, div):
    r = [0] * len(div)
    for b in data:
        f = b ^ r.pop(0); r.append(0)
        for i, c in enumerate(div): r[i] ^= _gmul(c, f)
    return r
def _raw_modules(v):
    r = (16 * v + 128) * v + 64
    if v >= 2:
        na = v // 7 + 2; r -= (25 * na - 10) * na - 55
        if v >= 7: r -= 36
    return r
def _data_cw(v, ecl): return _raw_modules(v) // 8 - ECC[ecl][0][v - 1] * ECC[ecl][1][v - 1]

def _bits(text):
    """(mode, bits-ke-bina-header, char count)"""
    if text and all(c in ALNUM for c in text):
        b = []
        for i in range(0, len(text) - 1, 2):
            v = ALNUM.index(text[i]) * 45 + ALNUM.index(text[i + 1]); b += [(v >> k) & 1 for k in range(10, -1, -1)]
        if len(text) % 2:
            v = ALNUM.index(text[-1]); b += [(v >> k) & 1 for k in range(5, -1, -1)]
        return 2, b, len(text)
    data = text.encode("utf-8"); b = []
    for x in data: b += [(x >> k) & 1 for k in range(7, -1, -1)]
    return 4, b, len(data)

def _codewords(text, ecl):
    mode, body, n = _bits(text)
    for v in range(1, 11):
        ccb = (9 if mode == 2 else 8) if v <= 9 else (11 if mode == 2 else 16)
        cap = _data_cw(v, ecl) * 8
        need = 4 + ccb + len(body)
        if need <= cap and n < (1 << ccb): break
    else:
        raise ValueError("QR ke liye text bahut lamba (version 10 tak)")
    bb = [(mode >> k) & 1 for k in range(3, -1, -1)] + [(n >> k) & 1 for k in range(ccb - 1, -1, -1)] + body
    bb += [0] * min(4, cap - len(bb))
    bb += [0] * (-len(bb) % 8)
    cw = [int("".join(map(str, bb[i:i + 8])), 2) for i in range(0, len(bb), 8)]
    pad = 0xEC
    while len(cw) < cap // 8: cw.append(pad); pad ^= 0xEC ^ 0x11
    # blocks + Reed-Solomon + interleave
    eclen, nb = ECC[ecl][0][v - 1], ECC[ecl][1][v - 1]
    raw = _raw_modules(v) // 8; nshort = nb - raw % nb; slen = raw // nb
    div = _rs_div(eclen); blocks = []; k = 0
    for i in range(nb):
        dl = slen - eclen + (0 if i < nshort else 1)
        d = cw[k:k + dl]; k += dl
        e = _rs_rem(d, div)
        if i < nshort: d = d + [0]
        blocks.append(d + e)
    out = []
    for i in range(len(blocks[0])):
        for j, bl in enumerate(blocks):
            if i != slen - eclen or j >= nshort: out.append(bl[i])
    return v, out

def _format_bits(ecl, mask):
    d = ECL_BITS[ecl] << 3 | mask; r = d
    for _ in range(10): r = (r << 1) ^ ((r >> 9) * 0x537)
    return (d << 10 | r) ^ 0x5412
def _version_bits(v):
    r = v
    for _ in range(12): r = (r << 1) ^ ((r >> 11) * 0x1F25)
    return v << 12 | r

MASKS = [lambda x, y: (x + y) % 2 == 0, lambda x, y: y % 2 == 0, lambda x, y: x % 3 == 0, lambda x, y: (x + y) % 3 == 0,
         lambda x, y: (x // 3 + y // 2) % 2 == 0, lambda x, y: x * y % 2 + x * y % 3 == 0,
         lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0, lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0]

class _M:
    def __init__(s, v):
        s.v = v; s.n = v * 4 + 17
        s.m = [[False] * s.n for _ in range(s.n)]; s.f = [[False] * s.n for _ in range(s.n)]
    def fn(s, x, y, dark): s.m[y][x] = dark; s.f[y][x] = True
    def functions(s):
        n = s.n
        for i in range(n): s.fn(6, i, i % 2 == 0); s.fn(i, 6, i % 2 == 0)
        for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    x, y = cx + dx, cy + dy
                    if 0 <= x < n and 0 <= y < n: s.fn(x, y, max(abs(dx), abs(dy)) not in (2, 4))
        al = ALIGN[s.v - 1]; last = len(al) - 1
        for i, ax in enumerate(al):
            for j, ay in enumerate(al):
                if (i == 0 and j == 0) or (i == 0 and j == last) or (i == last and j == 0): continue
                for dy in range(-2, 3):
                    for dx in range(-2, 3): s.fn(ax + dx, ay + dy, max(abs(dx), abs(dy)) != 1)
        s.format(0, "M")
        if s.v >= 7:
            b = _version_bits(s.v)
            for i in range(18):
                bit = (b >> i) & 1 == 1; a, c = n - 11 + i % 3, i // 3
                s.fn(a, c, bit); s.fn(c, a, bit)
    def format(s, mask, ecl):
        b = _format_bits(ecl, mask); g = lambda i: (b >> i) & 1 == 1; n = s.n
        for i in range(6): s.fn(8, i, g(i))
        s.fn(8, 7, g(6)); s.fn(8, 8, g(7)); s.fn(7, 8, g(8))
        for i in range(9, 15): s.fn(14 - i, 8, g(i))
        for i in range(8): s.fn(n - 1 - i, 8, g(i))
        for i in range(8, 15): s.fn(8, n - 15 + i, g(i))
        s.fn(8, n - 8, True)
    def cells(s):
        """data modules ka zigzag kram (x, y)"""
        n = s.n; out = []; right = n - 1
        while right >= 1:
            if right == 6: right = 5
            for vert in range(n):
                for j in range(2):
                    x = right - j; up = ((right + 1) & 2) == 0; y = n - 1 - vert if up else vert
                    if not s.f[y][x]: out.append((x, y))
            right -= 2
        return out
    def place(s, cw):
        bits = [(b >> k) & 1 for b in cw for k in range(7, -1, -1)]
        for i, (x, y) in enumerate(s.cells()): s.m[y][x] = i < len(bits) and bits[i] == 1
    def apply(s, mask):
        fm = MASKS[mask]
        for y in range(s.n):
            for x in range(s.n):
                if not s.f[y][x] and fm(x, y): s.m[y][x] = not s.m[y][x]
    def penalty(s):
        n, m, p = s.n, s.m, 0
        lines = [m[y] for y in range(n)] + [[m[y][x] for y in range(n)] for x in range(n)]
        for ln in lines:
            run = 1
            for i in range(1, n + 1):
                if i < n and ln[i] == ln[i - 1]: run += 1
                else:
                    if run >= 5: p += 3 + run - 5
                    run = 1
            t = "".join("1" if c else "0" for c in ln)
            p += 40 * sum(1 for pat in ("10111010000", "00001011101") for k in range(len(t) - 10) if t[k:k + 11] == pat)
        for y in range(n - 1):
            for x in range(n - 1):
                if m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]: p += 3
        dark = sum(sum(r) for r in m); tot = n * n
        p += 10 * max(0, -(-abs(dark * 20 - tot * 10) // tot) - 1)
        return p

def encode(text, ecl="M", mask=None):
    v, cw = _codewords(text, ecl)
    best = None
    for k in (range(8) if mask is None else [mask]):
        q = _M(v); q.functions(); q.place(cw); q.apply(k); q.format(k, ecl)
        sc = q.penalty() if mask is None else 0
        if best is None or sc < best[0]: best = (sc, q)
    return ["".join("1" if c else "0" for c in r) for r in best[1].m]

def svg(rows, quiet=4, px=None):
    n = len(rows); w = n + 2 * quiet
    d = "".join(f"M{x + quiet},{y + quiet}h1v1h-1z" for y, r in enumerate(rows) for x, c in enumerate(r) if c == "1")
    sz = f' width="{px}" height="{px}"' if px else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {w}"{sz} shape-rendering="crispEdges"><rect width="{w}" height="{w}" fill="#fff"/><path d="{d}" fill="#000"/></svg>'

# ---------------- khud ki jaanch (tests): QR ko wapas padho ----------------
def decode(rows):
    n = len(rows); v = (n - 17) // 4
    assert n == 4 * v + 17 and 1 <= v <= 10, "size galat"
    g = lambda x, y: rows[y][x] == "1"
    b1 = sum(g(8, i) << i for i in range(6)) | g(8, 7) << 6 | g(8, 8) << 7 | g(7, 8) << 8 | sum(g(14 - i, 8) << i for i in range(9, 15))
    b2 = sum(g(n - 1 - i, 8) << i for i in range(8)) | sum(g(8, n - 15 + i) << i for i in range(8, 15))
    assert b1 == b2, "dono format copy alag"
    fmt = None
    for e in ECL_BITS:
        for k in range(8):
            if _format_bits(e, k) == b1: fmt = (e, k)
    assert fmt, "format BCH galat"
    ecl, mask = fmt
    if v >= 7:
        vb = sum(g(n - 11 + i % 3, i // 3) << i for i in range(18))
        assert vb == _version_bits(v), "version info galat"
    q = _M(v); q.functions()
    fm = MASKS[mask]; bits = []
    for x, y in q.cells(): bits.append(g(x, y) ^ fm(x, y))
    raw = _raw_modules(v) // 8
    cw = [int("".join("1" if b else "0" for b in bits[i * 8:i * 8 + 8]), 2) for i in range(raw)]
    eclen, nb = ECC[ecl][0][v - 1], ECC[ecl][1][v - 1]; nshort = nb - raw % nb; slen = raw // nb
    blocks = [[] for _ in range(nb)]; k = 0
    for i in range(slen + 1):
        for j in range(nb):
            if i == slen - eclen and j < nshort: continue          # chhote block me ye jagah khaali (encode ka dummy)
            blocks[j].append(cw[k]); k += 1
    assert k == raw, "codeword ginti galat"
    data = []
    for bl in blocks:
        assert _rs_rem(bl, _rs_div(eclen)) == [0] * eclen and _syn_ok(bl, eclen), "Reed-Solomon galat"
        data += bl[:len(bl) - eclen]
    bs = [(b >> k2) & 1 for b in data for k2 in range(7, -1, -1)]
    rd = lambda i, c: (int("".join(map(str, bs[i:i + c])), 2), i + c)
    mode, i = rd(0, 4)
    if mode == 2:
        cnt, i = rd(i, 9 if v <= 9 else 11); out = ""
        for _ in range(cnt // 2): val, i = rd(i, 11); out += ALNUM[val // 45] + ALNUM[val % 45]
        if cnt % 2: val, i = rd(i, 6); out += ALNUM[val]
        return out
    assert mode == 4, "mode samajh nahi aaya"
    cnt, i = rd(i, 8 if v <= 9 else 16); by = []
    for _ in range(cnt): val, i = rd(i, 8); by.append(val)
    return bytes(by).decode("utf-8")
def _syn_ok(bl, eclen):
    """syndrome: codeword polynomial ki alpha^0..alpha^(e-1) par value 0"""
    for p in range(eclen):
        a = 1
        for _ in range(p): a = _gmul(a, 2)
        s = 0
        for c in bl: s = _gmul(s, a) ^ c
        if s: return False
    return True
