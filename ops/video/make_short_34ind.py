"""34 個週期指標長文（2026-12-01）→ 直式短影片，YouTube Shorts／X 共用：1080×1920、30fps、深色，Pillow 逐格畫、ffmpeg 編碼。
照 make_short_spi.py 的做法；數字讀私人倉庫研究資料夾匯出的 video.json（ops/research/2026-12-01-34ind/video_data.py），旁白和字幕在 lines_34ind.json。
用法：python make_short_34ind.py <video.json> <fonts> <out.mp4> [--audio <make_audio.py 的輸出資料夾>] [--frames 秒,秒,...]"""
import json, math, os, subprocess, sys, datetime as D
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

DATA, FONTS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, FPS, M = 1080, 1920, 30, 72
BG, PANEL, INK, INK2, INK3, LINE = '#0A0A0A', '#151517', '#F2F0EA', '#C9C5BC', '#8E897F', '#2A2927'
RED, UP, DOWN, GOLD, WARN = '#FF4D2E', '#2FD08A', '#FF4A2E', '#FFC43D', '#E8B54A'   # 配色和長文配圖一致（figs2.py）
CAP_Y = 1430          # 字幕基準線；Shorts 下方約 1/5 會被標題和按鈕蓋住
RIGHT = W - 150       # 右側留給 Shorts 的按鈕


@lru_cache(None)
def _font(name, size, axes):
    f = ImageFont.truetype(os.path.join(FONTS, name), size); f.set_variation_by_axes(list(axes)); return f
cjk = lambda s, w=700: _font('NotoSansTC[wght].ttf', int(s), (w,))
num = lambda s, w=900, wd=62: _font('Archivo[wdth,wght].ttf', int(s), (w, wd))
mono = lambda s, w=500: _font('JetBrainsMono[wght].ttf', int(s), (w,))
en = lambda s, w=600: _font('Archivo[wdth,wght].ttf', int(s), (w, 100))   # 英文副標、字幕（12/01 使用者：「想兼顧一下英文觀眾」）

def rgb(c): c = c.lstrip('#'); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
def mix(c, a, bg=BG):
    a = max(0.0, min(1.0, a)); c1, c0 = rgb(c), rgb(bg); return tuple(round(c0[i] + (c1[i] - c0[i]) * a) for i in range(3))
clamp = lambda x: max(0.0, min(1.0, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def inout(x): x = clamp(x); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def back(x): x = clamp(x); c = 1.6; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def ph(t, s, dur=0.45): return ease((t - s) / dur)

def runs(d, x, y, parts, a=1.0, bg=BG, anchor='ls'):
    if a <= 0.01: return x
    if anchor[0] in 'mr':
        tw = sum(f.getlength(s) for s, f, _ in parts); x -= tw / 2 if anchor[0] == 'm' else tw
    for s, f, c in parts:
        d.text((x, y), s, font=f, fill=mix(c, a, bg), anchor='ls'); x += f.getlength(s)
    return x

class Layer:
    """2 倍大的透明圖層畫線和半透明面積，縮回來疊上去（線才平滑）。"""
    S = 2
    def __init__(self): self.im = Image.new('RGBA', (W * 2, H * 2), (0, 0, 0, 0)); self.g = ImageDraw.Draw(self.im)
    def line(self, pts, col, w, a=1.0):
        if len(pts) > 1: self.g.line([(x * 2, y * 2) for x, y in pts], fill=rgb(col) + (int(255 * a),), width=int(w * 2), joint='curve')
    def poly(self, pts, col, a):
        if len(pts) > 2: self.g.polygon([(x * 2, y * 2) for x, y in pts], fill=rgb(col) + (int(255 * a),))
    def dot(self, x, y, r, col, a=1.0, ring=0):
        if r <= 0: return
        if ring: self.g.ellipse([(x - r) * 2, (y - r) * 2, (x + r) * 2, (y + r) * 2], outline=rgb(col) + (int(255 * a),), width=int(ring * 2))
        else: self.g.ellipse([(x - r) * 2, (y - r) * 2, (x + r) * 2, (y + r) * 2], fill=rgb(col) + (int(255 * a),))
    def put(self, img): img.alpha_composite(self.im.resize((W, H), Image.LANCZOS))

def dashed(d, x0, x1, y, col, a, seg=16, gap=10, w=3):
    x = x0
    while x < x1: d.line([(x, y), (min(x + seg, x1), y)], fill=mix(col, a), width=w); x += seg + gap


# ---------- data ----------
V = json.load(open(DATA))
s2d = lambda s: (D.date.fromisoformat(s) - D.date(1970, 1, 1)).days
CHEAP = [(s2d(a), p, c) for a, p, c in V['cheap']]
METH = [(s2d(a), p, r, m) for a, p, r, m in V['method']]
REC = [(s2d(a), c) for a, c in V['recent'][-50:]]   # 10/12 起，11 月那段才拉得開
EV = [s2d(e) for e in V['ev']]
DOTS = V['dots']; EPS = V['eps']
med = lambda xs: (lambda s: s[len(s) // 2] if len(s) % 2 else (s[len(s) // 2 - 1] + s[len(s) // 2]) / 2)(sorted(xs))
M6, M12 = med([r[1] for r in DOTS]), med([r[2] for r in DOTS])
UPN = sum(e['y1'] > 0 for e in EPS); DIPN = sum(e['lo6'] < -0.10 for e in EPS)
rc = {n: c for n, c in REC}
# 旁白把數字寫死了，數據變了要先改稿
assert V['now_c'] == 13 and len(DOTS) == 34 and round(M12) == 83 and round(M6) == 67 and (UPN, DIPN, len(EPS)) == (5, 2, 6), (V['now_c'], len(DOTS), M12, M6, UPN, DIPN)
assert (rc[s2d('2026-11-01')], rc[s2d('2026-11-15')], rc[s2d('2026-11-20')]) == (0, 7, 13)
L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lines_34ind.json')))


# ---------- chrome ----------
def logo(d, cx, cy, s=1.0, a=1.0, rise=1.0):
    r = 26 * s; lw = max(4, round(8 * s)); off = (1 - rise) * r * 1.3
    d.arc([cx - r, cy - r + off, cx + r, cy + r + off], 180, 360, fill=mix(RED, a), width=lw)
    if off: d.rectangle([cx - r - lw, cy + lw / 2, cx + r + lw, cy + 2 * r + lw * 2], fill=rgb(BG))
    d.line([(cx - r - 8 * s, cy), (cx + r + 8 * s, cy)], fill=mix(INK, a), width=lw)

def chrome(d, T, total):
    d.rectangle([0, 0, W * T / total, 8], fill=rgb(RED))
    logo(d, M + 26, 118, 0.85)
    d.text((M + 76, 118), 'DAYBREAK', font=cjk(36, 900), fill=rgb(INK), anchor='lm')
    d.text((W - M, 118), '34 個週期指標', font=cjk(30, 700), fill=rgb(INK3), anchor='rm')
    d.line([(M, 168), (W - M, 168)], fill=rgb(LINE), width=2)

def kicker(d, t, y, text, color=RED):
    a = ph(t, 0.05, 0.35); f = cjk(34, 900); tw = f.getlength(text)
    if a > 0: d.rectangle([M, y, M + (tw + 36) * a, y + 56], fill=rgb(color))
    if a > 0.6: d.text((M + 18, y + 28), text, font=f, fill=mix('#0A0A0A', (a - .6) / .4, color), anchor='lm')

def headline(d, t, y, text, start=0.12, size=76, color=INK):
    a = ph(t, start); runs(d, M, y + (1 - a) * 36, [(text, cjk(size, 900), color)], a)

def sub(d, t, y, text, start=0.35, size=32, x=M, color=INK3):
    """中文標題下面的英文一行。"""
    a = ph(t, start); runs(d, x, y + (1 - a) * 20, [(text, en(size), color)], a)

LOGP = lambda lo, hi, y0, y1: (lambda p: y1 - (math.log10(max(p, lo)) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * (y1 - y0))


# ---------- scenes（t 是場景內秒數，以 base 長度設計） ----------
def s_hook(d, t, img):
    """第一格就是封面（播放器和 X 拿第一格當縮圖，12/01 使用者：「封面是黑的」）：題目、價格、現在的位置、三個數字一開始就在，
    動態只是一道亮線沿著價格掃到今天、現在那一點在呼吸。"""
    kicker(d, 9, 230, '34 個週期指標回測')
    runs(d, M, 370, [('以前在這裡上車的人', cjk(76, 900), INK)])
    runs(d, M, 462, [('一年後怎樣了', cjk(76, 900), GOLD)])
    runs(d, M, 516, [('Bought at this level before? A year later, here’s how it went', en(30), INK3)])
    x0, x1, y0, y1 = M, RIGHT, 580, 1000
    py = LOGP(150, 150000, y0, y1); n0, n1 = CHEAP[0][0], CHEAP[-1][0]
    px = lambda n: x0 + (n - n0) / (n1 - n0) * (x1 - x0)
    for p, lab in ((1000, '$1K'), (10000, '$10K'), (100000, '$100K')):
        y = py(p); d.line([(x0, y), (x1, y)], fill=rgb(LINE), width=2); d.text((x1 + 10, y), lab, font=mono(22), fill=rgb(INK3), anchor='lm')
    for yr in (2015, 2018, 2021, 2024):
        d.text((px(s2d(f'{yr}-01-01')), y1 + 34), str(yr), font=mono(24), fill=rgb(INK3), anchor='mm')
    k = inout((t - 0.2) / 2.0); end = n0 + (n1 - n0) * k
    ly = Layer(); ly.line([(px(n), py(p)) for n, p, _ in CHEAP], INK3, 4)
    ly.line([(px(n), py(p)) for n, p, _ in CHEAP if n <= end], INK, 4)
    x, y = px(n1), py(CHEAP[-1][1]); pul = 1 + 0.18 * math.sin(t * 5)
    ly.dot(x, y, 9, GOLD); ly.dot(x, y, 20 * pul, GOLD, 0.9, ring=3)
    ly.put(img)
    bx, by = x - 250, y + 46
    d.rounded_rectangle([bx, by, x - 20, by + 74], 14, fill=rgb(GOLD))
    d.text((bx + 115, by + 37), '現在 $59K', font=cjk(34, 900), fill=rgb('#0A0A0A'), anchor='mm')
    for i, (big, unit, lab, le) in enumerate((('−23', '%', '11 月月線', 'Nov monthly'), ('8', ' 根', '週線連續陰線', 'red weeks in a row'),
                                              ('<20', '', '恐懼指數兩週多', 'Fear & Greed, 2+ wks'))):
        a = 1.0; x = M + i * 296; y = 1160
        runs(d, x, y, [(big, num(96), DOWN if i < 2 else WARN), (unit, num(56, 700), INK3) if unit.strip() == '%' else (unit, cjk(40, 800), INK3)], a)
        runs(d, x, y + 54, [(lab, cjk(30, 700), INK3)], a)
        runs(d, x, y + 92, [(le, en(24), INK3)], a)


def s_method(d, t, img):
    kicker(d, t, 230, '怎麼算')
    headline(d, t, 370, '找出讀數跟現在', size=72); headline(d, t, 458, '差不多的日子', size=72, color=UP)
    sub(d, t, 512, 'Find the days with readings like today')
    x0, x1 = M, RIGHT; n0, n1 = METH[0][0], METH[-1][0]
    px = lambda n: x0 + (n - n0) / (n1 - n0) * (x1 - x0)
    py = LOGP(150, 150000, 600, 780); r0, r1 = 860, 1140; ry = lambda r: r1 - r / 100 * (r1 - r0)
    now = V['mvrv_now']; ga = ph(t, 0.2)
    runs(d, x0, 578, [('BTC 價格 ', cjk(26, 700), INK3), ('Price', en(24), INK3)], ga)
    runs(d, x0, r0 - 18, [('MVRV 近 4 年排名 ', cjk(26, 700), INK3), ('4-yr rank, 0–100', en(24), INK3)], ga)
    for r in (0, 50, 100):
        d.line([(x0, ry(r)), (x1, ry(r))], fill=mix(LINE, ga), width=2); d.text((x1 + 10, ry(r)), str(r), font=mono(22), fill=mix(INK3, ga), anchor='lm')
    for yr in (2015, 2018, 2021, 2024):
        d.text((px(s2d(f'{yr}-01-01')), r1 + 34), str(yr), font=mono(24), fill=mix(INK3, ga), anchor='mm')
    k = inout((t - 0.3) / 2.4); end = n0 + (n1 - n0) * k
    ly = Layer()
    ba = ph(t, 2.6, 0.5)                       # 「跟現在差不多」的帶子，線畫完才出現
    ly.poly([(x0, ry(min(100, now + 7.5))), (x1, ry(min(100, now + 7.5))), (x1, ry(max(0, now - 7.5))), (x0, ry(max(0, now - 7.5)))], UP, 0.18 * ba)
    ly.line([(px(n), py(p)) for n, p, _, _ in METH if n <= end], INK3, 3)
    ly.line([(px(n), ry(r)) for n, _, r, _ in METH if n <= end], INK2, 3)
    for n, p, r, m in METH:
        if not m or n > end or n == n1: continue
        a = ph(t, 2.8 + 1.4 * (n - n0) / (n1 - n0), 0.3)   # 帶子出現後，從左到右一個個亮
        if a > 0: ly.dot(px(n), ry(r), 6, UP, a); ly.dot(px(n), py(p), 5, UP, a)
    if k >= 1: ly.dot(px(n1), ry(METH[-1][2]), 10, GOLD); ly.dot(px(n1), py(METH[-1][1]), 8, GOLD)
    ly.put(img)
    if ba > 0:   # 圖例放右上，不壓在線和點上
        f = cjk(26, 900); tw = f.getlength('像現在 ') + en(24, 800).getlength('Like now')
        d.rounded_rectangle([x1 - tw - 34, r0 - 40, x1 - tw - 14, r0 - 20], 4, fill=mix(UP, ba * 0.7))
        runs(d, x1, r0 - 18, [('像現在 ', f, UP), ('Like now', en(24, 800), UP)], ba, anchor='rs')
    a = ph(t, 4.4)
    runs(d, M, 1256, [('34 個指標各做一次，看之後半年、一年', cjk(32, 700), INK2)], a)
    runs(d, M, 1300, [('Repeated for all 34, looking 6 and 12 months out', en(26), INK3)], a)


def s_count(d, t, img):
    kicker(d, t, 230, '估值類 16 個')
    k = ease((t - 0.3) / 1.6); c = round(13 * k)
    a = ph(t, 0.2)
    xe = runs(d, M - 4, 560, [(str(c), num(240), GOLD), ('/16', num(110, 700), INK3)], a)
    runs(d, max(xe, M + 380) + 30, 462, [('掉進自己近 4 年', cjk(40, 800), INK)], ph(t, 0.6))
    runs(d, max(xe, M + 380) + 30, 518, [('最便宜的 10%', cjk(40, 800), GOLD)], ph(t, 0.6))
    sub(d, t, 624, '13 of 16 valuation metrics sit in their cheapest 10% of 4 years', 0.6, 27)
    x0, x1, y0, y1 = M, RIGHT, 700, 1060; n0, n1 = REC[0][0], REC[-1][0]
    px = lambda n: x0 + (n - n0) / (n1 - n0) * (x1 - x0); py = lambda v: y1 - v / 16 * (y1 - y0)
    ga = ph(t, 0.4)
    for v in (0, 8, 16):
        d.line([(x0, py(v)), (x1, py(v))], fill=mix(LINE, ga), width=2); d.text((x1 + 10, py(v)), str(v), font=mono(22), fill=mix(INK3, ga), anchor='lm')
    for lab, s in (('10/15', '2026-10-15'), ('11/01', '2026-11-01'), ('11/30', '2026-11-30')):
        if s2d(s) >= n0: d.text((px(s2d(s)), y1 + 34), lab, font=mono(24), fill=mix(INK3, ga), anchor='mm')
    kk = inout((t - 0.8) / 2.6); end = n0 + (n1 - n0) * kk
    ly = Layer(); pts = [(px(n), py(v)) for n, v in REC if n <= end]
    if len(pts) > 1:
        ly.poly([(pts[0][0], y1)] + pts + [(pts[-1][0], y1)], GOLD, 0.22); ly.line(pts, GOLD, 4)
    for s, v in (('2026-11-01', 0), ('2026-11-15', 7), ('2026-11-20', 13)):
        n = s2d(s)
        if n <= end: ly.dot(px(n), py(v), 9, GOLD)
    ly.put(img)
    for s, v in (('2026-11-01', 0), ('2026-11-15', 7), ('2026-11-20', 13)):
        n = s2d(s); a = ph(t, 0.8 + 2.6 * (n - n0) / (n1 - n0), 0.3) if n <= end else 0
        if a > 0:
            lab = f'{s[5:7].lstrip("0")}/{s[8:].lstrip("0")}　{v} 個'
            if v == 7: d.text((px(n) + 14, py(v) + 14), lab, font=cjk(28, 900), fill=mix(INK, a), anchor='la')   # 右下是空的
            else: d.text((px(n) - 14, py(v) - 18), lab, font=cjk(28, 900), fill=mix(INK if v else INK3, a), anchor='rs')
    a = ph(t, 5.2, 0.5); y = 1130 + (1 - a) * 24
    if a > 0:
        d.rounded_rectangle([M, y, RIGHT, y + 200], 18, fill=mix(PANEL, a))
        runs(d, M + 32, y + 62, [('多半是價格 ÷ 某種成本，一跌就一起往下', cjk(32, 700), INK2)], a, bg=PANEL)
        runs(d, M + 32, y + 114, [('別當成 13 份獨立證據', cjk(36, 900), WARN)], a, bg=PANEL)
        runs(d, M + 32, y + 162, [('Mostly price ÷ cost: they move together', en(26), INK3)], a, bg=PANEL)


def s_history(d, t, img):
    kicker(d, t, 230, '2015 年以來')
    headline(d, t, 370, '12 個以上同時便宜', size=72); headline(d, t, 458, '只出現過 4 次', size=72, color=GOLD)
    sub(d, t, 512, '12+ cheap at once: only 4 times since 2015')
    x0, x1 = M, RIGHT; n0, n1 = CHEAP[0][0], CHEAP[-1][0]
    px = lambda n: x0 + (n - n0) / (n1 - n0) * (x1 - x0)
    py = LOGP(150, 150000, 600, 760); c0, c1 = 840, 1120; cy = lambda v: c1 - v / 16 * (c1 - c0)
    ga = ph(t, 0.2)
    runs(d, x0, 578, [('BTC 價格 ', cjk(26, 700), INK3), ('Price', en(24), INK3)], ga)
    for v in (0, 8, 16):
        d.line([(x0, cy(v)), (x1, cy(v))], fill=mix(LINE, ga), width=2); d.text((x1 + 10, cy(v)), str(v), font=mono(22), fill=mix(INK3, ga), anchor='lm')
    for yr in (2015, 2018, 2021, 2024):
        d.text((px(s2d(f'{yr}-01-01')), c1 + 34), str(yr), font=mono(24), fill=mix(INK3, ga), anchor='mm')
    dashed(d, x0, x1, cy(12), WARN, ga)
    d.text((px(s2d('2016-09-01')), cy(12) - 10), '12 個以上', font=cjk(26, 900), fill=mix(WARN, ga), anchor='ls')
    k = inout((t - 0.3) / 3.0); end = n0 + (n1 - n0) * k
    ly = Layer(); seen = [(px(n), py(p), cy(c)) for n, p, c in CHEAP if n <= end]
    ly.line([(x, yp) for x, yp, _ in seen], INK3, 3)
    if len(seen) > 1:
        ly.poly([(seen[0][0], c1)] + [(x, yc) for x, _, yc in seen] + [(seen[-1][0], c1)], GOLD, 0.22); ly.line([(x, yc) for x, _, yc in seen], GOLD, 3.5)
    byn = {n: (p, c) for n, p, c in CHEAP}
    labs = []
    for e in EV:
        if e > end: continue
        p, c = byn[e]; a = back((t - (0.3 + 3.0 * inout_inv((e - n0) / (n1 - n0)))) / 0.35)
        a = max(0.0, min(a, 1.2)); x = px(e)
        ly.line([(x, py(p)), (x, cy(max(c, 12)))], DOWN, 2, 0.4 * clamp(a))
        ly.dot(x, py(p), 8 * a, DOWN); ly.dot(x, cy(max(c, 12)), 9 * a, DOWN); labs.append((x, clamp(a), e))
    if k >= 1:
        x, y = px(n1), cy(CHEAP[-1][2]); pul = 1 + 0.18 * math.sin(t * 5)
        ly.dot(x, y, 9, GOLD); ly.dot(x, y, 20 * pul, GOLD, 0.9, ring=3)
    ly.put(img)
    for x, a, e in labs:
        dt = D.date(1970, 1, 1) + D.timedelta(e); left = dt.year == 2018   # 2018/12 和 2020/3 太近，前一個標在線左邊
        d.text((x + (-8 if left else 8), cy(15.3)), f'{dt.year}/{dt.month}', font=cjk(24, 900), fill=mix(DOWN, a), anchor='rm' if left else 'lm')
    if k >= 1: d.text((px(n1) - 26, cy(15.3)), '現在', font=cjk(28, 900), fill=rgb(GOLD), anchor='rm')
    a = ph(t, 3.8, 0.5)
    xe = runs(d, M, 1320, [('4', num(150), UP), ('/4', num(80, 700), INK3)], a)
    runs(d, xe + 30, 1254, [('一年後全部收漲', cjk(42, 900), UP)], a)
    runs(d, xe + 30, 1304, [('All 4 higher a year later', en(30), INK3)], ph(t, 4.1))

def inout_inv(y):
    """inout 的反函數：線畫到第 y 比例的位置是哪個時間比例（事件點在線經過時才冒出來）。"""
    lo, hi = 0.0, 1.0
    for _ in range(30):
        m = (lo + hi) / 2
        if inout(m) < y: lo = m
        else: hi = m
    return lo


def s_dots(d, t, img):
    kicker(d, t, 230, '34 個指標各自回測')
    k = ease((t - 0.3) / 1.4); a = ph(t, 0.2)
    xe = runs(d, M - 4, 520, [(f'{round(M12 * k)}%', num(200), UP)], a)
    runs(d, xe + 30, 438, [('一年後收漲', cjk(40, 900), INK)], ph(t, 0.5))
    runs(d, xe + 30, 494, [('34 個的中位數', cjk(32, 700), INK3)], ph(t, 0.5))
    sub(d, t, 536, 'Higher after 1 yr, median of 34', 0.5, 26, x=xe + 30)
    runs(d, M, 590, [('半年後只剩 ', cjk(36, 800), INK2), (f'{round(M6)}%', num(48), INK2), ('   After 6 months', en(28), INK3)], ph(t, 1.2))
    LX, X0, X1, Y0, RH = M, M + 250, RIGHT - 10, 670, 18
    sx = lambda p: X0 + (X1 - X0) * p / 100
    ga = ph(t, 1.0)
    for p in (0, 50, 100):
        d.line([(sx(p), Y0 - 8), (sx(p), Y0 + len(DOTS) * RH)], fill=mix(INK3 if p == 50 else LINE, ga), width=2)
        d.text((sx(p), Y0 - 16), f'{p}%', font=mono(20), fill=mix(INK3, ga), anchor='ms')
    hl = ph(t, 5.4, 0.5)                      # 後段：其他列變淡，短期持有者那組亮起來
    ly = Layer(); labs = []
    for i, (name, h6, y1, cold) in enumerate(DOTS):
        y = Y0 + RH * (i + 0.5); st = 1.2 + i * 0.05
        a0 = ph(t, st, 0.25); a1 = ease((t - st - 0.2) / 0.5)
        if a0 <= 0: continue
        dim = 1 - 0.6 * hl * (not cold)
        ly.line([(sx(h6), y), (sx(h6 + (y1 - h6) * a1), y)], INK3, 2, 0.6 * a0 * dim)
        ly.dot(sx(h6), y, 4.5, INK3, a0 * dim)
        if a1 > 0: ly.dot(sx(h6 + (y1 - h6) * a1), y, 6.5, DOWN if y1 < 50 else UP, a1 * dim)
        labs.append((y, name, cold, a0, dim))
    ly.put(img)
    # 34 個名字手機上讀不完，只點名幾個：最貴的兩個估值指標，和最冷的短期持有者那組（一個括號）
    for y, name, cold, a0, dim in labs:
        if name in ('MVRV', '冪律（Power Law）'):
            d.text((X0 - 24, y), name, font=cjk(26, 700), fill=mix(INK2, a0 * dim), anchor='rm')
    cy_ = [y for y, name, cold, a0, dim in labs if cold]
    if len(cy_) == 3:
        a = min(l[3] for l in labs if l[2]); bx = X0 - 16
        d.line([(bx, cy_[0] - 6), (bx, cy_[-1] + 6)], fill=mix(DOWN, a), width=3)
        d.text((bx - 10, cy_[1] - 16), '短期持有者', font=cjk(26, 900), fill=mix(DOWN, a), anchor='rm')
        d.text((bx - 10, cy_[1] + 18), 'Short-Term Holders', font=en(21, 700), fill=mix(DOWN, a), anchor='rm')
    runs(d, LX, Y0 - 16, [('每一列一個指標', cjk(24, 700), INK3)], ga)
    runs(d, M, 1330, [('短期持有者那組最冷：', cjk(32, 900), DOWN), ('現價比成本低 17%', cjk(32, 700), INK)], hl)


def s_paths(d, t, img):
    kicker(d, t, 230, '29 個指標一起比')
    headline(d, t, 370, '歷史上最像現在的 6 段', size=66)
    sub(d, t, 420, 'The 6 past stretches most like now')
    a = ph(t, 0.5)
    runs(d, M - 4, 590, [(str(UPN), num(150), UP), ('/6', num(76, 700), INK3)], a)
    runs(d, M, 640, [('一年後收漲', cjk(34, 900), UP)], a)
    runs(d, M, 676, [('Higher a year later', en(24), INK3)], a)
    a = ph(t, 3.2)
    runs(d, M + 400, 590, [(str(DIPN), num(150), DOWN), ('/6', num(76, 700), INK3)], a)
    runs(d, M + 400, 640, [('先再跌 10% 以上才見底', cjk(34, 900), DOWN)], a)
    runs(d, M + 400, 676, [('Fell 10%+ more before bottoming', en(24), INK3)], a)
    X0, X1, Y0, Y1 = M + 70, RIGHT - 175, 730, 1290
    sx = lambda k: X0 + (X1 - X0) * k / 365; sy = LOGP(45, 1000, Y0, Y1)
    syv = lambda v: sy(min(max(v, 46), 990))
    ga = ph(t, 0.8)
    for v in (50, 100, 200, 500):
        d.line([(X0, syv(v)), (X1, syv(v))], fill=mix(INK3 if v == 100 else LINE, ga), width=2)
        d.text((X0 - 10, syv(v)), str(v), font=mono(22), fill=mix(INK3, ga), anchor='rm')
    d.text((X0 - 10, syv(100) - 26), '那天＝100', font=cjk(20, 800), fill=mix(INK3, ga), anchor='rs')
    for kk, lab in ((0, '那天 Day 0'), (182, '半年 6 mo'), (365, '1 年 1 yr')):
        d.text((sx(kk), Y1 + 34), lab, font=cjk(24, 700), fill=mix(INK3, ga), anchor='mm')
    kd = int(365 * inout((t - 1.0) / 3.6))
    Lm = min(len(e['path']) for e in EPS); medp = [med([e['path'][j] for e in EPS]) * 100 for j in range(Lm)]
    ly = Layer()
    for e in EPS:
        dip = e['lo6'] < -0.10
        ly.line([(sx(j), syv(v * 100)) for j, v in enumerate(e['path'][:kd + 1])], DOWN if dip else UP, 3 if dip else 2, 0.95 if dip else 0.4)
        if dip:
            jm = min(range(183), key=lambda j: e['path'][j])
            if kd >= jm: ly.dot(sx(jm), syv(e['path'][jm] * 100), 8, DOWN)
    ly.line([(sx(j), syv(v)) for j, v in enumerate(medp[:kd + 1])], INK, 5)
    ly.put(img)
    a = ph(t, 4.7, 0.5)
    if a > 0:
        lab = []
        for e in EPS:
            dip = e['lo6'] < -0.10
            lab.append([syv(e['path'][-1] * 100), f"{e['anchor'][:7].replace('-', '/')}  {round(e['y1'] * 100):+d}%", DOWN if (dip or e['y1'] < 0) else UP])
        lab.append([syv(medp[-1]), f'中位數 Median {round(medp[-1] - 100):+d}%', INK]); lab.sort()
        for i in range(1, len(lab)):
            if lab[i][0] - lab[i - 1][0] < 30: lab[i][0] = lab[i - 1][0] + 30
        for yy, s, c in lab:
            d.text((X1 + 12, yy), s, font=cjk(22 if c == INK else 20, 900 if c == INK else 700), fill=mix(c, a), anchor='lm')


def s_take(d, t, img):
    kicker(d, t, 230, '要先知道的', INK3)
    headline(d, t, 370, '只量位置，給不了時機', size=72)
    sub(d, t, 422, 'They measure position, not timing')
    def tag(y, text, col, a):
        f = cjk(32, 900); tw = f.getlength(text)
        d.rounded_rectangle([M, y, M + tw + 40, y + 54], 27, fill=mix(col, a))
        d.text((M + 20 + tw / 2, y + 27), text, font=f, fill=mix('#0A0A0A', a, col), anchor='mm')
    a = ph(t, 1.0); y = 500 + (1 - a) * 24
    if a > 0:
        tag(y, '看 1 年以上 · 1 yr+', UP, a)
        runs(d, M, y + 130, [('這種讀數過去多落在', cjk(46, 900), INK)], a)
        runs(d, M, y + 192, [('大底前後半年內', cjk(46, 900), UP)], a)
        runs(d, M, y + 240, [('Readings like this came within 6 months of a major bottom', en(26), INK3)], a)
        runs(d, M, y + 286, [('也出現過先再跌近一半才見底', cjk(30, 700), INK3)], ph(t, 1.6))
    d.line([(M, 840), (RIGHT, 840)], fill=mix(LINE, ph(t, 3.6)), width=2)
    a = ph(t, 3.8); y = 880 + (1 - a) * 24
    if a > 0:
        tag(y, '看 1 到 3 個月 · 1–3 mo', GOLD, a)
        runs(d, M, y + 382, [('Watch the Nov 20 closing low and 30-day stablecoin supply', en(26), INK3)], ph(t, 6.6))
        runs(d, M, y + 130, [('估值幫不上忙，看這兩件', cjk(46, 900), INK)], a)
        for i, parts in enumerate(([('11/20', num(52), GOLD), ('  收盤低點守不守得住', cjk(38, 800), INK2)],
                                   [('穩定幣 ', cjk(38, 800), INK2), ('30', num(52), GOLD), (' 天何時轉增', cjk(38, 800), INK2)])):
            b = ph(t, 5.2 + i * 1.4); yy = y + 210 + i * 76
            runs(d, M, yy, parts, b)


def s_outro(d, t, img):
    a = ph(t, 0.0, 0.5)
    logo(d, W / 2, 700, 3.2, a=a, rise=ease((t - 0.1) / 1.0))
    runs(d, W / 2, 880, [('DAYBREAK', cjk(120, 900), INK)], ph(t, 0.4), anchor='ms')
    runs(d, W / 2, 970, [('每天一分鐘，看 BTC 走到哪', cjk(46, 700), INK2)], ph(t, 0.6), anchor='ms')
    runs(d, W / 2, 1018, [('One minute a day on where BTC stands', en(30), INK3)], ph(t, 0.7), anchor='ms')
    a = ph(t, 0.9)
    d.rounded_rectangle([M + 80, 1064, W - M - 80, 1164], 18, fill=mix(RED, a))
    runs(d, W / 2, 1130, [('daybreak.aronlab.dev', mono(46, 700), '#FFFFFF')], a, bg=RED, anchor='ms')
    runs(d, W / 2, 1230, [('X @songpu717', mono(38, 600), INK2)], ph(t, 1.1), anchor='ms')
    runs(d, W / 2, 1300, [(f'Bitview、alternative.me 每日資料，到 {V["last"][5:7].lstrip("0")}/{V["last"][8:]}', cjk(26, 500), INK3)], ph(t, 1.3), anchor='ms')


FNS = [s_hook, s_method, s_count, s_history, s_dots, s_paths, s_take, s_outro]
BASE = L['base']; assert len(BASE) == len(FNS) == len(L['caps']) == len(L['lines'])
AUDIO = sys.argv[sys.argv.index('--audio') + 1] if '--audio' in sys.argv else None
DURS = json.load(open(os.path.join(AUDIO, 'timing.json')))['durs'] if AUDIO else BASE
TOTAL = sum(DURS); XF = 0.3; LEAD, TAIL = 0.25, 0.55

# 字幕時間：每場景內依旁白字數平均分配
CAPS = []
st0 = 0
for i, (caps, caps_en) in enumerate(zip(L['caps'], L['caps_en'])):
    span = max(0.5, DURS[i] - LEAD - TAIL); w = [len(c) for c in caps]; acc = st0 + LEAD
    for c, ce, n in zip(caps, caps_en, w):
        dt = span * n / sum(w); CAPS.append((acc, acc + dt, c, ce, i)); acc += dt
    st0 += DURS[i]

def caption(d, T):
    """中文一行（大）＋英文一行（小），同一個底。"""
    for a0, a1, text, te, i in CAPS:
        if a0 - 0.05 <= T < a1 + (0.25 if i < len(FNS) - 1 else 9):
            f = cjk(46, 900); fe = en(30, 600); s = 30
            while fe.getlength(te) > W - 2 * M - 40 and s > 22: s -= 1; fe = en(s, 600)
            tw = max(f.getlength(text), fe.getlength(te)); x = (W - tw) / 2
            k = ph(T, a0 - 0.05, 0.15)
            d.rounded_rectangle([x - 28, CAP_Y - 72, x + tw + 28, CAP_Y + 58], 16, fill=mix('#000000', 0.9 * k, BG))
            d.text((W / 2, CAP_Y - 14), text, font=f, fill=mix('#FFFFFF', k), anchor='ms')
            d.text((W / 2, CAP_Y + 34), te, font=fe, fill=mix('#C9C5BC', k), anchor='ms'); return

def scene_img(i, t):
    if i: t *= BASE[i] / DURS[i]   # 跟著旁白拉長，畫面上的事和講到的時間對齊；開頭不放慢，3 秒內要看得懂
    img = Image.new('RGBA', (W, H), rgb(BG) + (255,)); FNS[i](ImageDraw.Draw(img), t, img); return img

def frame(T):
    s = 0
    for i, dur in enumerate(DURS):
        if T < s + dur or i == len(DURS) - 1: break
        s += dur
    t = T - s; img = scene_img(i, t)
    if i + 1 < len(DURS) and t > DURS[i] - XF:
        img = Image.blend(img, scene_img(i + 1, t - DURS[i]), ease((t - (DURS[i] - XF)) / XF))
    d = ImageDraw.Draw(img); chrome(d, T, TOTAL); caption(d, T)
    return img.convert('RGB')


if __name__ == '__main__':
    if '--frames' in sys.argv:
        for x in sys.argv[sys.argv.index('--frames') + 1].split(','): frame(float(x)).save(f'{OUT}_{x}.png')
        sys.exit()
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe(); n = int(TOTAL * FPS)
    p = subprocess.Popen([ff, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          *(['-i', os.path.join(AUDIO, 'mix.wav'), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '44100', '-ac', '2']
                            if AUDIO else ['-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100']),
                          '-shortest', '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p',
                          '-profile:v', 'high', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    for f in range(n):
        p.stdin.write(frame(f / FPS).tobytes())
        if f % 300 == 0: print(f'{f}/{n}', flush=True)
    p.stdin.close(); p.wait()
    frame(0).save(OUT.replace('.mp4', '-cover.png'))   # 封面＝第一格，和播放器顯示的一樣
    print('done', OUT, f'{TOTAL:.1f}s')
