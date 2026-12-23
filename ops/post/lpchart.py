# -*- coding: utf-8 -*-
"""長文自己畫的圖：共用畫布、配色、版頭版尾和自檢（2026-12-07 起，使用者：「以後長文圖都要提高視覺效果」）。

從 12/07 融合版 bounce 兩張圖整理出來（私人 ops/research/2026-12-07-bounce/figs_v2.py）。
規則寫在私人 ops/research/GEMINI.md 4.4「自己畫的圖」；這支只放畫法，不放資料。

用法（公開倉庫根目錄跑，研究腳本放私人倉庫）：

    import sys; sys.path.insert(0, 'ops/post')
    import lpchart as L
    c = L.Chart(1600, 1180)
    c.head('12/6 反彈 ＋7.8%', '一句結論當標題', '副標寫口徑：誰、多久、怎麼算')
    c.legend([(L.AM, '2026 年 2 月'), (L.CY, '這次')], y=196)
    ...  c.line(pts, L.CY, now=True) / c.area(...) / c.dot(...) / c.hero(x, y, '48.7', '萬顆', L.CY)
    c.foot('資料：Bitview；Daybreak 整理')
    c.save('out/1.png')        # 存檔＋自檢（字疊字、出界）＋輸出手機尺寸預覽 out/1.m.png

自檢會印出「⚠ 字疊在一起」「⚠ 字壓在線上」「⚠ 超出畫布」「⚠ 指標名第一次出現沒有英文」（對照表 GLOSS），有就改位置再出圖；預覽 .m.png 要打開看（X 手機上約 390px 寬）。

    python3 ops/post/lpchart.py --demo /tmp/x.png   # 畫一張範例，確認字型和自檢正常
    python3 ops/post/lpchart.py --stamp a.png [b.png …]   # 現成的圖（截圖）補淡水印，覆寫原檔

每張圖預設帶淡水印 Daybreak＋@aronlabX（Chart(W, H, wm=False) 關掉；12/07 使用者要的）。
"""
import os, sys, math
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'pipeline'))
import share_card as SC  # noqa: E402

FONTS = os.path.expanduser('~/.claude/daybreak-fonts')
K, SS = 4, 2            # 4 倍畫、存成 2 倍（LANCZOS 縮），線和字邊緣才乾淨
PD = 64                 # 左右留白

# 底、字、格線
# 2026-12-23 使用者：底色 #060607 → #131312，和網站截圖（#412 起的暖石墨）一致；舊圖不重畫。
# 底變亮，格線和灰線跟著提亮一階，和底的對比維持原來的程度（LINE 原 #232220、GRY 原 #5B5852）。
BG, INK, INK2, INK3, LINE = '#131312', '#F2F0EA', '#C9C5BC', '#8E897F', '#2C2B29'
# 強調色：主角用 CY（這次／現在），對照用 AM（過去那次）；RD／GR 只給有方向的東西（跌漲、流出流入）
CY, AM, RD, GR, GRY = '#3FD8E0', '#FFB23D', '#FF5A4E', '#3FBF7F', '#625F58'

# 指標名 → 圖上第一次出現時要跟著的英文（任一個就算；2026-12-07 使用者：「鏈上籌碼分佈這種名詞都要加入英文名稱，或者英文縮寫，特別是圖上」）
# 用 Glassnode／CryptoQuant／Coinalyze 的叫法，讓人對得上其他平台。新的指標上圖就加一行。
GLOSS = {
    r'籌碼分[布佈]': ('URPD',),
    r'未平倉': ('Open Interest', 'OI'),
    r'長期持有者': ('LTH', 'Long-Term Holder'),
    r'短期持有者': ('STH', 'Short-Term Holder'),
    r'強平|爆倉|清算': ('Liquidation',),
    r'資金費率': ('Funding',),
    r'淨已實現損益': ('Net Realized',),
    r'(?<!淨)已實現虧損': ('Realized Loss',),
    r'(?<!淨)已實現獲利': ('Realized Profit',),
    r'已實現價格|實現價格': ('Realized Price',),
    r'未實現(獲利|損益|盈虧)': ('NUPL', 'Unrealized'),
    r'花費產出利潤率': ('SOPR',),
    r'主動(淨)?買|主動(淨)?賣|主動買賣': ('Taker', 'CVD'),
    r'基差': ('Basis',),
    r'溢價': ('Premium',),
    r'冪律': ('Power Law',),
    r'交易所(淨)?流[入出]|交易所淨流': ('Netflow', 'Inflow', 'Outflow'),
    r'交易所餘額|交易所存量': ('Exchange Balance', 'Reserve'),
    r'槓桿率': ('Leverage',),
    r'多空比': ('Long/Short',),
    r'恐懼貪婪': ('Fear', 'Greed'),
    r'雜湊率': ('Hashrate',),
    r'公鑰已公開|量子曝險': ('Exposed', 'Quantum'),                 # 網站 qexp（12/07）
    r'虧損中的轉移量|虧本花出': ('in Loss',),                         # 網站 spl（12/07）
    r'現貨成交量': ('Spot Volume',),                                  # 網站 svol（12/07）
    r'市值實現值比|MVRV': ('MVRV',),
}

_F = None


def fonts():
    global _F
    if _F is None:
        _F = SC.fonts(FONTS)
    return _F


def cj(s, w=500): return fonts()['cjk'](s * K, w)      # 中文和帶中文的字
def mo(s, w=500): return fonts()['mono'](s * K, w)     # 刻度、純數字小字
def nu(s): return fonts()['num'](s * K)                # 大數字（沒有中文字形，單位要用 cj，見 hero）


def rgba(h, a): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (int(255 * a),)


# 淡水印（2026-12-07 使用者：「給我發出的圖上都加淡淡的水印」→ 選 Daybreak＋@aronlabX；7% 時說「看不清」→ 調深）
# 放圖中間偏下（裁不掉），先畫在最底層，線和字蓋在上面。截圖、回覆配圖這類不是 lpchart 畫的，用 stamp() 補。
WM_A, WM_A2 = 0.16, 0.26     # Daybreak 大字、@aronlabX 小字的不透明度（小字要深一點才讀得到）


def _wm_fonts(W):
    from PIL import ImageFont
    a = ImageFont.truetype(os.path.join(FONTS, 'Archivo[wdth,wght].ttf'), max(12, int(W * 0.075)))
    a.set_variation_by_axes([900, 100])   # 這支字型的軸順序是 [字重, 字寬]；12/07 第一版寫反成 [100, 800]＝最細字重，使用者問「字體是不是可以粗一點」
    b = ImageFont.truetype(os.path.join(FONTS, 'JetBrainsMono[wght].ttf'), max(10, int(W * 0.026)))
    b.set_variation_by_axes([800])
    return a, b


def watermark(im, behind=False, cy=0.55):
    """在 im（RGB）中間畫 Daybreak＋@aronlabX。behind=True：畫在空白畫布上（之後的線和字會蓋過去）。
    底色亮的圖（淺色截圖）自動改用深色字。"""
    W, H = im.size
    x, y = W // 2, int(H * cy)
    box = im.crop((x - W // 6, y - H // 10, x + W // 6, y + H // 10)).convert('L').resize((1, 1)).getpixel((0, 0))
    ink = (11, 11, 12) if box > 140 else (242, 240, 234)
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(lay)
    f = 1 if behind else 0.8   # 蓋在截圖上面（不是墊在底下）看起來比較重，淡一點才跟自畫的圖一樣
    fa, fb = _wm_fonts(W)
    g.text((x, y), 'Daybreak', font=fa, fill=ink + (int(255 * WM_A * f),), anchor='ms')
    g.text((x, y + int(W * 0.042)), '@aronlabX', font=fb, fill=ink + (int(255 * WM_A2 * f),), anchor='mm')
    im.paste(Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB'))
    return im


def stamp(src, dst=None, cy=0.55):
    """給現成的圖（截圖、回覆配圖）補水印；dst 省略就覆寫。"""
    im = Image.open(src).convert('RGB')
    watermark(im, cy=cy)
    im.save(dst or src)
    return dst or src


class Chart:
    def __init__(self, W, H, wm=True):
        self.W, self.H = W, H
        self.im = Image.new('RGB', (W * K, H * K), BG)
        self.g = ImageDraw.Draw(self.im, 'RGBA')
        self.boxes = []      # (x0, y0, x1, y1, 字) 自檢用
        self.lines = []      # line() 畫的折線，自檢「字壓在線上」用
        self.bgtxt = set()   # label(bg=True) 墊了底的字，壓線沒關係
        self.wm = wm
        if wm:
            watermark(self.im, behind=True)

    # ---------- 字 ----------
    def T(self, xy, t, fo, c, a='la', check=True):
        X, Y = xy[0] * K, xy[1] * K
        self.g.text((X, Y), t, font=fo, fill=c, anchor=a)
        if check and t.strip():
            b = self.g.textbbox((X, Y), t, font=fo, anchor=a)
            self.boxes.append((b[0] / K, b[1] / K, b[2] / K, b[3] / K, t))
        return self.g.textlength(t, font=fo) / K

    def head(self, kicker, title, sub):
        """版頭三行：小字 kicker（哪天、什麼事）、一句結論標題、副標寫口徑。"""
        self.T((PD, 44), kicker, cj(15, 700), INK3)
        self.T((PD, 74), title, cj(34, 900), INK)
        if sub:
            self.T((PD, 130), sub, cj(18, 500), INK2)

    def foot(self, src, date=None):
        s = src + ('　到 %s' % date if date else '')
        self.T((PD, self.H - 46), s, cj(13.5), INK3)
        self.T((self.W - PD, self.H - 46), 'Daybreak　daybreak.aronlab.dev', cj(14, 700), INK3, 'ra')

    def legend(self, items, y, x=PD, gap=280):
        for c, s in items:
            self.g.line([x * K, y * K, (x + 34) * K, y * K], fill=c, width=5 * K)
            self.T((x + 46, y), s, cj(16, 800), INK, 'lm')
            x += gap

    def hero(self, x, y, num, unit, c, ns=40, us=16, c2=None):
        """主角大數字＋單位（數字用 num 字型、單位用中文字型，基線對齊）。回傳右緣 x。"""
        w = self.T((x, y), num, nu(ns), c, 'ls')
        return x + w + 6 + self.T((x + w + 6, y), unit, cj(us, 800), c2 or c, 'ls')

    def label(self, x, y, title, note=None, c=INK, a='la', bg=False):
        """直接標在線旁邊的兩行字：粗的結論＋細的補充。bg=True：底下墊一層半透明底色（字落在一束淡線上時用）。"""
        if bg:
            w = max(self.g.textlength(title, font=cj(16, 900)), self.g.textlength(note or '', font=cj(14))) / K
            x0 = x - w if a.startswith('r') else (x - w / 2 if a.startswith('m') else x)
            self.g.rounded_rectangle([(x0 - 8) * K, (y - 6) * K, (x0 + w + 8) * K, (y + (46 if note else 24)) * K], radius=6 * K, fill=rgba(BG, .82))
            self.bgtxt.update([title, note or ''])
        self.T((x, y), title, cj(16, 900), c, a)
        if note:
            self.T((x, y + 24), note, cj(14), INK2, a)

    # ---------- 線和面 ----------
    def line(self, pts, c, w=3.4, now=False):
        """now=True：這次那條加粗、終點畫大點。"""
        w = 4.2 if now else w
        self.lines.append(list(pts))
        self.g.line([(x * K, y * K) for x, y in pts], fill=c, width=int(w * K), joint='curve')
        if now and pts:
            self.dot(*pts[-1], c, 7)

    def area(self, pts, y0, c, a=.14):
        self.g.polygon([(pts[0][0] * K, y0 * K)] + [(x * K, y * K) for x, y in pts] + [(pts[-1][0] * K, y0 * K)], fill=rgba(c, a))

    def dot(self, x, y, c, r=6, ring=False):
        bx = [(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K]
        self.g.ellipse(bx, fill=BG if ring else c, outline=c if ring else None, width=int(2.5 * K) if ring else 0)

    def dash(self, x0, y0, x1, y1, c, w=1.5, on=7, off=6):
        L = math.hypot(x1 - x0, y1 - y0) or 1
        for i in range(int(L // (on + off)) + 1):
            a = i * (on + off) / L
            b = min(1, (i * (on + off) + on) / L)
            self.g.line([((x0 + (x1 - x0) * a) * K, (y0 + (y1 - y0) * a) * K),
                         ((x0 + (x1 - x0) * b) * K, (y0 + (y1 - y0) * b) * K)], fill=c, width=int(w * K))

    def bar(self, x0, y0, x1, y1, c, a=1.0, outline=None):
        """細柱（籌碼分布這類沒有時間順序的分類）。outline=顏色：只畫框（「消失的」那一塊）。"""
        y0, y1 = min(y0, y1), max(y0, y1)
        if outline:
            self.g.rectangle([x0 * K, y0 * K, x1 * K, y1 * K], outline=outline, width=int(1.5 * K))
        else:
            self.g.rectangle([x0 * K, y0 * K, x1 * K, y1 * K], fill=rgba(c, a) if a < 1 else c)

    def grid(self, X0, X1, ys, fmt, zero=None):
        """橫格線＋左側刻度。ys=[(y, 值)]；zero=零線的 y（畫亮一點）。"""
        for y, v in ys:
            self.g.line([X0 * K, y * K, X1 * K, y * K], fill=LINE, width=K)
            self.T((X0 - 12, y), fmt(v), mo(13), INK3, 'rm', check=False)
        if zero is not None:
            self.g.line([X0 * K, zero * K, X1 * K, zero * K], fill=rgba(INK3, .6), width=K)

    # ---------- 存檔＋自檢 ----------
    def check(self):
        bad = []
        for i, a in enumerate(self.boxes):
            if a[0] < 0 or a[1] < 0 or a[2] > self.W or a[3] > self.H:
                bad.append('⚠ 超出畫布：「%s」' % a[4])
            for b in self.boxes[i + 1:]:
                ox = min(a[2], b[2]) - max(a[0], b[0]); oy = min(a[3], b[3]) - max(a[1], b[1])
                if ox > 2 and oy > 2:
                    bad.append('⚠ 字疊在一起：「%s」×「%s」' % (a[4], b[4]))
        import re
        for pat, en in GLOSS.items():
            first = next((a for a in self.boxes if re.search(pat, a[4])), None)
            if first and not any(e.lower() in first[4].lower() for e in en):
                bad.append('⚠ 指標名第一次出現沒有英文：「%s」→ 加（%s）' % (first[4], ' / '.join(en)))
        for a in self.boxes:
            if a[4] in self.bgtxt: continue
            hit = False
            for pts in self.lines:
                for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                    n = max(2, int(math.hypot(x1 - x0, y1 - y0) // 3))
                    if any(a[0] + 2 < x0 + (x1 - x0) * i / n < a[2] - 2 and a[1] + 2 < y0 + (y1 - y0) * i / n < a[3] - 2
                           for i in range(n + 1)):
                        hit = True; break
                if hit: break
            if hit:
                bad.append('⚠ 字壓在線上：「%s」' % a[4])
        return bad

    def save(self, path, mobile=True):
        out = self.im.resize((self.W * SS, self.H * SS), Image.LANCZOS)
        from PIL.PngImagePlugin import PngInfo
        meta = PngInfo(); meta.add_text('wm', '1' if self.wm else '0')   # longpost_img.py 看這個，已有水印就不再蓋一次
        out.save(path, pnginfo=meta)
        if mobile:   # X 手機上大約 390px 寬（3 倍螢幕＝1170 像素）
            m = self.im.resize((1170, round(self.H * 1170 / self.W)), Image.LANCZOS)
            m.save(os.path.splitext(path)[0] + '.m.png')
        bad = self.check()
        for s in bad:
            print(s)
        print('%s　%dx%d　自檢 %s' % (path, out.width, out.height, '有 %d 處要改' % len(bad) if bad else '通過'))
        return bad


def demo(path):
    c = Chart(1600, 900)
    c.head('範例', '標題是一句結論，不是「XX 走勢圖」', '副標寫口徑：誰、多久、怎麼算')
    c.legend([(AM, '過去那次'), (CY, '這次')], y=196)
    X0, X1, y0, y1 = PD + 64, 1600 - PD - 250, 250, 760
    fy = lambda v: y1 - (y1 - y0) * (v + 10) / 40
    c.grid(X0, X1, [(fy(v), v) for v in range(-10, 31, 10)], lambda v: ('%+d%%' % v) if v else '0', zero=fy(0))
    past = [(X0 + i * 40, fy(10 * math.sin(i / 4) + i * .3)) for i in range(25)]
    now = [(X0 + i * 40, fy(8 * math.sin(i / 3))) for i in range(10)]
    c.area(now, fy(0), CY); c.line(past, AM); c.line(now, CY, now=True)
    c.label(now[-1][0] + 14, now[-1][1] - 40, '這次走到這裡', '直接標在線旁邊', CY)
    c.hero(X1 + 30, 300, '48.7', '萬顆', CY)
    c.foot('資料：範例；Daybreak 整理', '2026-12-07')
    return c.save(path)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--demo':
        demo(sys.argv[2])
    elif len(sys.argv) >= 3 and sys.argv[1] == '--stamp':
        for f in sys.argv[2:]:
            print(stamp(f))
    else:
        print(__doc__)
