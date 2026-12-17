"""每天的日報短片（2026-12-17 使用者：「以後每天的日報文，要配影片，而不是圖」）→ 直式 1080×1920、30fps。
一支影片＝當天日報 data/x_post.json 的主軸（標題 → 摘要三行 → 今天的變化），畫面由 scenes.json 的圖塊組成，旁白在 lines.json。
怎麼寫 scenes.json／lines.json、怎麼檢查和上架：ops/video/DAILY.md。資料：daily_data.py。背景：網站 #412 的暖石墨 #131312，沒有網點。
用法：python make_daily.py <資料夾（data.json、lines.json、scenes.json）> <fonts> <out.mp4> [--audio <make_audio.py 的輸出>] [--frames 秒,秒,...]"""
import json, math, os, random, subprocess, sys, datetime as D
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

DIR, FONTS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, FPS, M = 1080, 1920, 30, 72
INK, INK2, INK3 = '#F2F0EA', '#C9C5BC', '#8E897F'
RED, UP, GOLD = '#FF4D2E', '#2FD08A', '#FFC43D'
CAP_Y = 1460
TOP = 250


@lru_cache(None)
def _font(name, size, axes):
    f = ImageFont.truetype(os.path.join(FONTS, name), size); f.set_variation_by_axes(list(axes)); return f
cjk = lambda s, w=700: _font('NotoSansTC[wght].ttf', int(s), (w,))
num = lambda s, w=900, wd=62: _font('Archivo[wdth,wght].ttf', int(s), (w, wd))
mono = lambda s, w=500: _font('JetBrainsMono[wght].ttf', int(s), (w,))
en = lambda s, w=600: _font('Archivo[wdth,wght].ttf', int(s), (w, 100))

def rgb(c): c = c.lstrip('#'); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
def col(c, a=1.0): return rgb(c) + (int(255 * max(0.0, min(1.0, a))),)
clamp = lambda x: max(0.0, min(1.0, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def inout(x): x = clamp(x); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def back(x): x = clamp(x); c = 1.6; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def ph(t, s, dur=0.45): return ease((t - s) / dur)
fmt = lambda v: f'{v:,.0f}'


BLUE, PANEL, BG = '#7FB2FF', '#1B1B1A', '#131312'
GREY, PURP = '#4A4945', '#C9A2FF'
BOT = 1370   # 圖最低到這裡，下面是字幕


def _bg():
    """暖石墨純色（網站 #412 的 --bg），沒有網點；字幕下方留一點很淡的暖光（Shorts 介面蓋住的區域，不放內容）。"""
    im = Image.new('RGBA', (W, H), col(BG))
    g = Image.new('L', (W // 4, H // 4), 0); gd = ImageDraw.Draw(g)
    gd.ellipse([-W // 8, (H - 260) // 4, W // 4 + W // 8, (H + 420) // 4], fill=30)
    g = g.filter(ImageFilter.GaussianBlur(40)).resize((W, H), Image.BICUBIC)
    glow = Image.new('RGBA', (W, H), col('#FF7A45')); glow.putalpha(g); im.alpha_composite(glow)
    return im
BGIM = _bg()

def _grain(n=8):
    out = []
    for _ in range(n):
        g = Image.effect_noise((W // 2, H // 2), 40).resize((W, H), Image.NEAREST)
        a = g.point(lambda v: int(abs(v - 128) * 0.08)); out.append(Image.merge('RGBA', (g, g, g, a)))
    return out
GRAIN = _grain()


class Ov:
    """字和線畫在透明圖層上（照片上沒有固定底色，不能用混色）。"""
    def __init__(self): self.im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)
    def text(self, xy, s, f, c, a=1.0, anchor='ls', stroke=0):
        if a <= 0.01: return
        self.d.text(xy, s, font=f, fill=col(c, a), anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0, int(150 * a)) if stroke else None)
    def runs(self, x, y, parts, a=1.0, anchor='ls', stroke=0):
        if a <= 0.01: return x
        if anchor[0] in 'mr':
            tw = sum(f.getlength(s) for s, f, _ in parts); x -= tw / 2 if anchor[0] == 'm' else tw
        for s, f, c in parts: self.text((x, y), s, f, c, a, 'ls', stroke); x += f.getlength(s)
        return x
    def rect(self, box, c, a=1.0, r=0):
        if a > 0.01 and box[2] - box[0] >= 1 and box[3] - box[1] >= 1: (self.d.rounded_rectangle if r else self.d.rectangle)(box, **({'radius': r} if r else {}), fill=col(c, a))

class Hi:
    """線和點畫在 2 倍圖層再縮回來（平滑）。"""
    def __init__(self): self.im = Image.new('RGBA', (W * 2, H * 2), (0, 0, 0, 0)); self.g = ImageDraw.Draw(self.im)
    def line(self, pts, c, w, a=1.0):
        if len(pts) > 1 and a > 0.01: self.g.line([(x * 2, y * 2) for x, y in pts], fill=col(c, a), width=int(w * 2), joint='curve')
    def poly(self, pts, c, a):
        if len(pts) > 2 and a > 0.01: self.g.polygon([(x * 2, y * 2) for x, y in pts], fill=col(c, a))
    def dot(self, x, y, r, c, a=1.0, ring=0):
        if r <= 0 or a <= 0.01: return
        bb = [(x - r) * 2, (y - r) * 2, (x + r) * 2, (y + r) * 2]
        if ring: self.g.ellipse(bb, outline=col(c, a), width=int(ring * 2))
        else: self.g.ellipse(bb, fill=col(c, a))
    def rect(self, box, c, a=1.0):
        if a > 0.01: self.g.rectangle([v * 2 for v in box], fill=col(c, a))
    def out(self): return self.im.resize((W, H), Image.LANCZOS)

def dashed(o, x0, y0, x1, y1, c, a, seg=14, gap=10, w=3):
    L = math.hypot(x1 - x0, y1 - y0); n = 0.0
    while n < L:
        e = min(n + seg, L); o.d.line([(x0 + (x1 - x0) * n / L, y0 + (y1 - y0) * n / L), (x0 + (x1 - x0) * e / L, y0 + (y1 - y0) * e / L)], fill=col(c, a), width=w); n += seg + gap

def kicker(o, t, y, text, color=RED, start=0.05):
    a = ph(t, start, 0.35); f = cjk(32, 900); tw = f.getlength(text)
    if a > 0: o.rect([M, y, M + (tw + 34) * a, y + 54], color, 1.0)
    if a > 0.6: o.text((M + 17, y + 27), text, f, '#0A0A0A', (a - .6) / .4, 'lm')

def headline(o, t, y, text, start=0.12, size=74, c=INK, x=M):
    a = ph(t, start); o.runs(x, y + (1 - a) * 34, [(text, cjk(size, 900), c)], a, stroke=2)

def sub(o, t, y, text, start=0.3, size=30, c=INK2, x=M):
    a = ph(t, start); o.runs(x, y + (1 - a) * 18, [(text, en(size), c)], a, stroke=1)

def panel(o, box, a=1.0, edge=None, r=28):
    """純色背景上的面板：比背景深一點的半透明底＋很淡的亮邊（重點面板用彩色邊）。"""
    if a <= 0.01: return
    x0, y0, x1, y1 = [int(v) for v in box]
    o.d.rounded_rectangle([x0, y0, x1 - 1, y1 - 1], r, fill=col(PANEL, 0.62 * a), outline=col(edge, 0.75 * a) if edge else col('#FFFFFF', 0.10 * a), width=2)

def fitf(s, mk, size, maxw, w=900):
    f = mk(size, w)
    while f.getlength(s) > maxw and size > 14: size -= 1; f = mk(size, w)
    return f


def panel(o, box, a=1.0, edge=None, r=28):
    """暖石墨上的面板：網站 --sheet 色＋很淡的亮邊（重點面板用彩色邊）。"""
    if a <= 0.01: return
    x0, y0, x1, y1 = [int(v) for v in box]
    o.d.rounded_rectangle([x0, y0, x1 - 1, y1 - 1], r, fill=col(PANEL, 0.92 * a), outline=col(edge, 0.75 * a) if edge else col('#FFFFFF', 0.08 * a), width=2)


def candles(o, box, k, show=1.0, a=1.0, lo=None, hi=None, hl=None):
    x0, y0, x1, y1 = box; n = len(k); bw = (x1 - x0) / n
    lo = lo or min(x[3] for x in k) * 0.98; hi = hi or max(x[2] for x in k) * 1.01
    Y = lambda p: y1 - (p - lo) / (hi - lo) * (y1 - y0); X = lambda i: x0 + (i + 0.5) * bw
    h = Hi()
    for i, (dd, op, hp, lp, cp) in enumerate(k):
        a2 = clamp(show * n - i) * a
        if a2 <= 0: break
        cc = UP if cp >= op else RED; x = X(i); w_ = 0.34 if i != hl else 0.42
        h.line([(x, Y(hp)), (x, Y(lp))], cc, 2.4 if i != hl else 3.4, a2)
        h.rect([x - bw * w_, min(Y(op), Y(cp)), x + bw * w_, max(Y(op), Y(cp)) + 1], cc, a2 * (0.75 if i != hl else 1))
    o.im.alpha_composite(h.out()); return X, Y


# ---------- 每天的資料、稿子、分鏡 ----------
V = json.load(open(os.path.join(DIR, 'data.json')))
L = json.load(open(os.path.join(DIR, 'lines.json')))
SP = json.load(open(os.path.join(DIR, 'scenes.json')))
CN = {'red': RED, 'up': UP, 'green': UP, 'gold': GOLD, 'blue': BLUE, 'ink': INK, 'ink2': INK2, 'ink3': INK3, 'purp': PURP, 'grey': GREY}
def C(c, d=INK): return CN.get(c, c) if c else d
d0 = lambda s: (D.date.fromisoformat(s) - D.date(1970, 1, 1)).days
def fv(v, f=None):
    if isinstance(v, str): return v
    if f == 'pct': return f'{v:+.1f}%'.replace('-', '−')
    return fmt(v) if abs(v) >= 100 else f'{v:g}'


# ---------- chrome ----------
def logo(o, cx, cy, s=1.0, a=1.0):
    r = 26 * s; lw = max(4, round(8 * s))
    o.d.arc([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=col(RED, a), width=lw)
    o.d.line([(cx - r - 8 * s, cy), (cx + r + 8 * s, cy)], fill=col(INK, a), width=lw)

def chrome(o, T, total):
    o.rect([0, 0, W * T / total, 8], RED)
    logo(o, M + 26, 118, 0.85)
    o.text((M + 76, 118), 'DAYBREAK', cjk(36, 900), INK, 1, 'lm')
    o.text((W - M, 118), SP.get('chrome', f'{V["date"][5:].replace("-", "/")} 收盤 · 數據整理'), cjk(28, 700), INK2, 1, 'rm')   # 2026-12-17 使用者：畫面上不寫「長文」「日報」這類運營內部的詞

def tile(o, t, s0, box, z, e, big, unit, c, note=None, edge=None):
    b = ph(t, s0, 0.4); x0, y0, x1, y1 = box; dy = (1 - b) * 30; hh = y1 - y0
    panel(o, (x0, y0 + dy, x1, y1 + dy), b, edge=(edge or c) if b > 0.99 and edge is not False else None)
    o.text((x0 + 28, y0 + dy + 58), z, fitf(z, cjk, 32, x1 - x0 - 50), INK, b)
    if e: o.text((x0 + 28, y0 + dy + 92), e, fitf(e, en, 21, x1 - x0 - 50, 600), INK3, b)
    bs = 76 if hh >= 220 else 60
    parts = [(big, (num if all(ch in '0123456789,.%+−-–/×$KMB ' for ch in big) else cjk)(bs if all(ch in '0123456789,.%+−-–/×$KMB ' for ch in big) else bs * 0.7, 900), c), (unit or '', cjk(28, 700), INK2)]
    tw = sum(f.getlength(s) for s, f, _ in parts)
    if tw > x1 - x0 - 56: parts[0] = (big, fitf(big, num, bs, x1 - x0 - 56 - parts[1][1].getlength(parts[1][0])), c)
    o.runs(x0 + 28, y1 + dy - (70 if note else 34), parts, b)
    if note: o.text((x0 + 28, y1 + dy - 28), note, fitf(note, cjk, 26, x1 - x0 - 50, 700), INK2, b)

def ttl(o, a, box, s):
    if s: o.text((box[0] + 32, box[1] + 54), s, fitf(s, cjk, 26, box[2] - box[0] - 64, 700), INK2, a)


# ---------- 圖塊（每場的圖都由 scenes.json 的 blocks 組成，由上往下排滿到字幕上方） ----------
def b_candles(o, t, box, B):
    x0, y0, x1, y1 = box; a = ph(t, B.get('at', 0.3), 0.4); panel(o, box, a); ttl(o, a, box, B.get('title'))
    k = [x for x in V['k1'] if x[0] >= B.get('from', V['k1'][-30][0])]
    lv = B.get('levels', [])
    vals = [x[2] for x in k] + [x[3] for x in k] + [l['v'] for l in lv]
    lo, hi = min(vals) * 0.985, max(vals) * 1.012
    p = 1.0 if B.get('static') else clamp((t - B.get('at', 0.3) - 0.2) / 1.6)
    X, Y = candles(o, (x0 + 32, y0 + 90, x1 - 210, y1 - 50), k, show=p, a=a, lo=lo, hi=hi, hl=len(k) - 1)
    for j, l in enumerate(lv):
        b = ph(t, l.get('at', B.get('at', 0.3) + 0.6 + 0.5 * j), 0.4) * a; y = Y(l['v']); c = C(l.get('color'), BLUE)
        dashed(o, x0 + 32, y, x1 - 32, y, c, 0.9 * b, 16, 10, 3)
        o.runs(x0 + 40, y - 14, [(l.get('label', '') + ' ', cjk(26, 900), c), (fv(l['v']), num(34, 900), c)], b)
    xr = X(len(k) - 1); last = k[-1]
    if B.get('show_close', True):
        o.runs(xr + 24, Y(last[4]) + 12, [('收 ', cjk(26, 900), UP if last[4] >= last[1] else RED), (fmt(last[4]), num(36, 900), UP if last[4] >= last[1] else RED)], ph(t, B.get('at', 0.3) + 1.6) if not B.get('static') else 1)
    d_a, d_b = k[0][0], k[-1][0]
    o.text((x0 + 32, y1 - 18), d_a[5:].replace('-', '/'), num(24, 700), INK3, a); o.text((xr, y1 - 18), d_b[5:].replace('-', '/'), num(24, 700), INK3, a, 'ms')

def b_tiles(o, t, box, B):
    it = B['items']; n = len(it); cols = 2 if n >= 2 else 1; rows = (n + 1) // 2 if n > 1 else 1
    x0, y0, x1, y1 = box; cw = (x1 - x0 - 24 * (cols - 1)) / cols; rh = (y1 - y0 - 24 * (rows - 1)) / rows
    for j, q in enumerate(it):
        r_, c_ = (j // cols, j % cols) if not (n == 3 and j == 2) else (1, 0)
        w_ = cw if not (n == 3 and j == 2) else x1 - x0
        bx = (x0 + c_ * (cw + 24), y0 + r_ * (rh + 24), x0 + c_ * (cw + 24) + w_, y0 + r_ * (rh + 24) + rh)
        tile(o, t, q.get('at', B.get('at', 0.5) + 0.8 * j), bx, q['z'], q.get('e', ''), fv(q['big']), q.get('unit', ''), C(q.get('color'), GOLD), q.get('note'))

def b_bars(o, t, box, B):
    x0, y0, x1, y1 = box; a = ph(t, B.get('at', 0.3), 0.4); panel(o, box, a, edge=C(B['edge']) if B.get('edge') and a > 0.99 else None); ttl(o, a, box, B.get('title'))
    rows = B['rows']; n = len(rows); top = y0 + 100; rh = (y1 - 40 - top) / n
    mx = B.get('max') or max(abs(r['v']) for r in rows) * 1.08
    neg = any(r['v'] < 0 for r in rows) and any(r['v'] > 0 for r in rows)
    lw = max(cjk(32, 900).getlength(r['label']) for r in rows) + 60
    bx0 = x0 + 32 + lw; bx1 = x1 - 170
    zx = (bx0 + bx1) / 2 if neg else bx0; sc = ((bx1 - bx0) / 2 if neg else bx1 - bx0) / mx
    if neg: o.d.line([(zx, top), (zx, y1 - 40)], fill=col('#FFFFFF', 0.3 * a), width=2)
    for j, r in enumerate(rows):
        s0 = r.get('at', B.get('at', 0.3) + 0.4 + 0.5 * j); b = ph(t, s0, 0.4); p = ease((t - s0) / 0.7); cy = top + (j + 0.5) * rh
        bh = min(34, rh * 0.32); c = C(r.get('color'), UP if r['v'] >= 0 else RED)
        o.text((x0 + 36, cy + 4), r['label'], fitf(r['label'], cjk, 32, lw - 20), INK, b)
        if r.get('e'): o.text((x0 + 36, cy + 36), r['e'], en(20), INK3, b)
        v = r['v'] * p; x_a, x_b = (zx, zx + v * sc) if v >= 0 else (zx + v * sc, zx)
        o.rect([x_a, cy - bh, x_b, cy + bh], c, 0.9 * b, 6)
        s = r.get('text', fv(r['v'], B.get('fmt')))
        o.text((max(x_a, x_b) + 14, cy + 14), s, fitf(s, num, 40, 160), c, b if p > 0.6 else 0, 'ls')

def b_levels(o, t, box, B):
    x0, y0, x1, y1 = box; a = ph(t, B.get('at', 0.3), 0.4); panel(o, box, a); ttl(o, a, box, B.get('title'))
    lv = B['levels']; cur = B.get('cur'); vs = [l['v'] for l in lv] + [l['band'] for l in lv if l.get('band')] + ([cur['v']] if cur else [])   # 區間的另一端也要畫得到
    lo, hi = min(vs), max(vs); pad = (hi - lo) * 0.12 or hi * 0.02; lo -= pad; hi += pad
    py0, py1 = y0 + 100, y1 - 50; Y = lambda v: py1 - (v - lo) / (hi - lo) * (py1 - py0)
    for j, l in enumerate(sorted(lv, key=lambda l: -l['v'])):
        s0 = l.get('at', B.get('at', 0.3) + 0.6 + 0.9 * j); b = ph(t, s0, 0.4); y = Y(l['v']); p = ease((t - s0) / 0.8); c = C(l.get('color'), BLUE)
        if l.get('band'):   # 區間：上下兩端排好再畫，另一端標價位
            yb = Y(l['band']); o.rect([x0 + 30, min(y, yb), x1 - 30, max(y, yb)], c, 0.16 * b)
            o.text((x0 + 40, yb + (40 if yb > y else -16)), fv(l['band']), num(34, 800), c, 0.8 * b)
        o.d.line([(x0 + 30, y), (x0 + 30 + (x1 - x0 - 60) * p, y)], fill=col(c, 0.95 * b), width=4)
        o.text((x0 + 40, y - 16), fv(l['v']), num(52, 900), c, b)
        o.text((x1 - 46, y - 18), l.get('label', ''), fitf(l.get('label', ''), cjk, 28, x1 - x0 - 320), c, b, 'rs')
    if cur:
        b = ph(t, B.get('at', 0.3) + 0.3, 0.4); y = Y(cur['v']); cx = x0 + 330
        h = Hi(); h.dot(cx, y, 13, INK, b); h.dot(cx, y, 24 + 5 * math.sin(t * 4), INK, 0.45 * b, ring=3); o.im.alpha_composite(h.out())
        o.text((cx + 34, y + 12), cur.get('label', '收') + ' ' + fv(cur['v']), cjk(30, 900), INK, b, 'ls')

def b_rows(o, t, box, B):
    it = B['items']; n = len(it); x0, y0, x1, y1 = box; rh = (y1 - y0 - 18 * (n - 1)) / n
    for j, q in enumerate(it):
        s0 = q.get('at', B.get('at', 0.4) + 0.9 * j); b = ph(t, s0, 0.4); y = y0 + j * (rh + 18) + (1 - b) * 24; c = C(q.get('color'), GOLD)
        panel(o, (x0, y, x1, y + rh), b, edge=c if q.get('edge') and b > 0.99 else None)
        tx = x0 + 32
        if q.get('tag'):
            f = cjk(30, 900); tw = f.getlength(q['tag']) + 36
            o.rect([tx, y + 30, tx + tw, y + 80], c, b, 12); o.text((tx + tw / 2, y + 55), q['tag'], f, '#0A0A0A', b, 'mm'); tx += tw + 20
        big = rh >= 200
        o.text((tx, y + 70), q['title'], fitf(q['title'], cjk, 44 if big else 36, x1 - tx - 32), INK, b)
        if q.get('note'):
            o.text((x0 + 32, y + rh - 34), q['note'], fitf(q['note'], cjk, 28, x1 - x0 - 64, 700), q.get('note_color') and C(q['note_color']) or INK2, b)
        if q.get('e'): o.text((x0 + 32, y + 116 if big else y + 106), q['e'], fitf(q['e'], en, 22, x1 - x0 - 64, 600), INK3, b)

def b_line(o, t, box, B):
    x0, y0, x1, y1 = box; a = ph(t, B.get('at', 0.3), 0.4); panel(o, box, a); ttl(o, a, box, B.get('title'))
    P = B['points']; refs = B.get('refs', []); vs = [p[1] for p in P] + [r['v'] for r in refs]
    lo, hi = B.get('lo', min(vs)), B.get('hi', max(vs)); pad = (hi - lo) * 0.08 or 1; lo -= pad; hi += pad
    px0, px1, py0, py1 = x0 + 100, x1 - 130, y0 + 110, y1 - 60
    X = lambda i: px0 + i / (len(P) - 1) * (px1 - px0); Y = lambda v: py1 - (v - lo) / (hi - lo) * (py1 - py0)
    for r in refs:
        c = C(r.get('color'), INK3); dashed(o, px0, Y(r['v']), px1, Y(r['v']), c, 0.8 * a, 12, 8, 2); o.text((px1 + 12, Y(r['v']) + 8), r.get('label', fv(r['v'])), fitf(r.get('label', fv(r['v'])), cjk, 22, 118, 700), c, a, 'ls')
    lab = [0, len(P) // 2, len(P) - 1]
    for i in lab: o.text((X(i), py1 + 40), str(P[i][0])[-5:].replace('-', '/'), num(24, 700), INK3, a, 'ms')
    for v in (lo + pad, hi - pad): o.text((px0 - 14, Y(v) + 9), fv(round(v, 2 if abs(v) < 10 else 0)), num(24, 700), INK3, a, 'rs')
    p = clamp((t - B.get('at', 0.3) - 0.3) / 2.2); m = max(2, int(len(P) * p)); c = C(B.get('color'), GOLD)
    h = Hi(); h.line([(X(i), Y(P[i][1])) for i in range(m)], c, 4.5, a)
    if m >= len(P): h.dot(X(len(P) - 1), Y(P[-1][1]), 11, c, a); h.dot(X(len(P) - 1), Y(P[-1][1]), 22 + 4 * math.sin(t * 4), c, 0.5 * a, ring=3)
    o.im.alpha_composite(h.out())
    if m >= len(P): o.text((X(len(P) - 1) - 6, Y(P[-1][1]) - 24), B.get('last', fv(P[-1][1])), num(40, 900), c, ph(t, B.get('at', 0.3) + 2.6), 'rs')

def b_quote(o, t, box, B):
    x0, y0, x1, y1 = box; b = ph(t, B.get('at', 0.5), 0.45); c = C(B.get('color'), GOLD)
    panel(o, box, b, edge=c if b > 0.99 else None)
    lines = B['text'] if isinstance(B['text'], list) else [B['text']]; n = len(lines); lh = min(90, (y1 - y0 - 60) / max(1, n))
    for j, s in enumerate(lines):
        o.text((x0 + 40, y0 + 40 + lh * (j + 0.75)), s, fitf(s, cjk, min(56, lh * 0.7), x1 - x0 - 80), c if j == 0 else INK, b)
    if B.get('e'): o.text((x0 + 40, y1 - 30), B['e'], fitf(B['e'], en, 22, x1 - x0 - 80, 600), INK3, b)

BLK = {'candles': b_candles, 'tiles': b_tiles, 'bars': b_bars, 'levels': b_levels, 'rows': b_rows, 'line': b_line, 'quote': b_quote}

def layout(o, t, blocks, y0, y1=BOT):
    hs = [b.get('h', 1.0) for b in blocks]; gap = 24; tot = y1 - y0 - gap * (len(blocks) - 1); y = y0
    for b, w in zip(blocks, hs):
        hh = tot * w / sum(hs); BLK[b['type']](o, t, (M, y, W - M, y + hh), b); y += hh + gap


def mk_scene(S):
    def cover(o, t):
        """第一格就是封面：字和圖在 t=0 全部畫好，動的只有亮光掃過和外框呼吸。"""
        kicker(o, 9, TOP, S.get('kicker', f'{V["date"][5:].replace("-", "/")} 收盤'), C(S.get('kc'), RED))
        y = 420
        for ln in S['title']:
            parts = [(g[0], cjk(g[2] if len(g) > 2 else 84, 900), C(g[1] if len(g) > 1 else None)) for g in ln]
            o.runs(M, y, parts, stroke=2); y += 108
        if S.get('box'):
            f = fitf(S['box'], cjk, 96, W - 2 * M - 40); tw = f.getlength(S['box'])
            o.rect([M - 6, y - 72, M + tw + 26, y + 52], RED, 1.0); o.text((M + 10, y + 26), S['box'], f, '#FFFFFF'); y += 90
        if S.get('en'): o.text((M, y + 6), S['en'], fitf(S['en'], en, 26, W - 2 * M, 600), INK2); y += 40
        sw = (t - 0.4) / 1.4
        if 0 < sw < 1:
            h = Hi(); x = -200 + sw * (W + 400)
            h.poly([(x, 340), (x + 70, 340), (x - 50, y), (x - 120, y)], '#FFFFFF', 0.08); o.im.alpha_composite(h.out())
        top = max(y + 20, 780)
        layout(o, 99, [dict(b, static=True) for b in S.get('blocks', [])], top)
        br = 0.5 + 0.5 * math.sin(t * 2.6)
        o.d.rounded_rectangle([M, top, W - M - 1, BOT - 1], 28, outline=col(C(S.get('glow'), GOLD), 0.15 + 0.35 * br), width=3)
    def scene(o, t):
        kicker(o, t, TOP, S['kicker'], C(S.get('kc'), RED))
        headline(o, t, 400, S['headline'], 0.15, S.get('hsize', 70))
        if S.get('sub'): sub(o, t, 452, S['sub'], 0.3, 25)
        layout(o, t, S.get('blocks', []), 500)
    def outro(o, t):
        y = 260
        if S.get('question'):
            q = ph(t, S.get('q_at', 0.5), 0.5); dy = (1 - q) * 30
            panel(o, (M, y + dy, W - M, y + 300 + dy), q, edge=GOLD if q > 0.99 else None)
            o.text((M + 40, y + 90 + dy), S['question'][0], fitf(S['question'][0], cjk, 56, W - 2 * M - 80), GOLD, q)
            if len(S['question']) > 1: o.text((M + 40, y + 180 + dy), S['question'][1], fitf(S['question'][1], cjk, 50, W - 2 * M - 80), INK, q)
            if len(S['question']) > 2: o.text((M + 40, y + 254 + dy), S['question'][2], fitf(S['question'][2], cjk, 28, W - 2 * M - 80, 700), INK2, q)
            y += 360
        a = ph(t, 0.0, 0.5); cy = max(y + 120, 640)
        logo(o, W / 2, cy, 2.6, a)
        o.runs(W / 2, cy + 150, [('DAYBREAK', cjk(110, 900), INK)], ph(t, 0.3), 'ms', 3)
        o.runs(W / 2, cy + 230, [('每天一分鐘，看 BTC 走到哪', cjk(44, 700), INK)], ph(t, 0.5), 'ms', 2)
        o.runs(W / 2, cy + 276, [('純看數據，不是買賣建議 · Data only, not advice', cjk(26, 700), INK2)], ph(t, 0.6), 'ms', 1)
        b = ph(t, 0.8)
        o.rect([M + 80, cy + 320, W - M - 80, cy + 412], RED, b, 18)
        o.text((W / 2, cy + 384), 'daybreak.aronlab.dev', mono(44, 700), '#FFFFFF', b, 'ms')
        o.text((W / 2, cy + 470), 'X @aronlabX', mono(36, 600), INK, ph(t, 1.0), 'ms', stroke=1)
        src = '資料：' + '、'.join(S.get('sources') or ['Kraken', 'Bitview', 'CoinMetrics', 'Coinalyze', 'Deribit'])
        o.text((W / 2, cy + 530), src, fitf(src, cjk, 20, W - 2 * M, 500), INK2, ph(t, 1.2), 'ms')
    return cover if S.get('cover') else outro if S.get('outro') else scene

SC = [mk_scene(S) for S in SP['scenes']]
FLASH = set(range(1, len(SC) - 1, 2))


BASE = L['base']; assert len(BASE) == len(SC) == len(L['caps']) == len(L['lines'])
AUDIO = sys.argv[sys.argv.index('--audio') + 1] if '--audio' in sys.argv else None
DURS = json.load(open(os.path.join(AUDIO, 'timing.json')))['durs'] if AUDIO else BASE
TOTAL = sum(DURS); XF = 0.35; LEAD, TAIL = 0.25, 0.55

CAPS = []; st0 = 0
for i, (caps, caps_en) in enumerate(zip(L['caps'], L['caps_en'])):
    span = max(0.5, DURS[i] - LEAD - TAIL); w = [len(c) for c in caps]; acc = st0 + LEAD
    for c, ce, n in zip(caps, caps_en, w):
        dt = span * n / sum(w); CAPS.append((acc, acc + dt, c, ce, i)); acc += dt
    st0 += DURS[i]

def caption(o, T):
    for k, (a0, a1, text, te, i) in enumerate(CAPS):
        if a0 - 0.05 <= T < a1 + (0.25 if k < len(CAPS) - 1 else 9):
            f = cjk(46, 900); s = 30; fe = en(s, 600)
            while f.getlength(text) > W - 2 * M - 40: f = cjk(f.size - 2, 900)
            while fe.getlength(te) > W - 2 * M - 40 and s > 22: s -= 1; fe = en(s, 600)
            tw = max(f.getlength(text), fe.getlength(te)); x = (W - tw) / 2; k = ph(T, a0 - 0.05, 0.15)
            o.rect([x - 28, CAP_Y - 72, x + tw + 28, CAP_Y + 58], '#000000', 0.72 * k, 16)
            o.text((W / 2, CAP_Y - 14), text, f, '#FFFFFF', k, 'ms'); o.text((W / 2, CAP_Y + 34), te, fe, '#C9C5BC', k, 'ms'); return

def scene_img(i, t):
    tb = t * BASE[i] / DURS[i] if i else t   # 畫面跟著旁白拉長；開頭不放慢
    img = BGIM.copy(); o = Ov(); SC[i](o, tb)
    img.alpha_composite(o.im); return img

def frame(T):
    s = 0
    for i, dur in enumerate(DURS):
        if T < s + dur or i == len(DURS) - 1: break
        s += dur
    t = T - s; img = scene_img(i, t)
    if i + 1 < len(DURS) and t > DURS[i] - XF:
        k = ease((t - (DURS[i] - XF)) / XF); img = Image.blend(img, scene_img(i + 1, t - DURS[i]), k)
        if i + 1 in FLASH: img = Image.blend(img, Image.new('RGBA', (W, H), (255, 244, 230, 255)), 0.25 * math.sin(math.pi * k))
    o = Ov(); chrome(o, T, TOTAL); caption(o, T); img.alpha_composite(o.im)
    img.alpha_composite(GRAIN[int(T * FPS) % len(GRAIN)])
    return img.convert('RGB')
if __name__ == '__main__':
    if '--frames' in sys.argv:
        for x in sys.argv[sys.argv.index('--frames') + 1].split(','): frame(float(x)).save(f'{OUT}_{x}.jpg', quality=88)
        sys.exit()
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe(); n = int(TOTAL * FPS)
    p = subprocess.Popen([ff, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          *(['-i', os.path.join(AUDIO, 'mix.wav'), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '44100', '-ac', '2']
                            if AUDIO else ['-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100']),
                          '-shortest', '-c:v', 'libx264', '-preset', 'slow', '-crf', '23', '-pix_fmt', 'yuv420p',
                          '-profile:v', 'high', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    for f in range(n):
        p.stdin.write(frame(f / FPS).tobytes())
        if f % 300 == 0: print(f'{f}/{n}', flush=True)
    p.stdin.close(); p.wait()
    frame(0).save(OUT.replace('.mp4', '-cover.png'))
    print('done', OUT, f'{TOTAL:.1f}s')
