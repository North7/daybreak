#!/usr/bin/env python3
"""每日分享圖（2026-10-13 建立）：號外風格 16:9 圖卡，給 X 貼文附圖用。
讀 data/latest.json 與 data/notes.json（英文版讀 data/notes.en.json），輸出 data/share.png、data/share-en.png。
頭條取自當期日報；標題裡的數字標號外紅（規則與網站相同）；底部三格固定為市場階段、ETF 7 個完整交易日（標明截至哪天）、短期持有者成本（STH 已實現價格）與收盤在它上方或下方多少。
2026-11-08：第三格原為「離出場第一階」，X 貼文只放資訊、不放出場框架，改成短期持有者成本；網站本身的出場框架不變。
字型與網站相同（Noto Sans TC 900、Archivo 窄體、JetBrains Mono），由 --fonts 指定的資料夾讀取。
2026-12-02 改成三層（使用者：「主次不明…現在牛市，但是正在走退回熊市的進度，這個要在圖片體現出來」）：頭條大字（結論）→ 市場階段進度條（往下一個階段走了幾天，
  數字來自 post_facts.py，和網站階段卡同一套規則）→ 底部一列 ETF 7 個交易日、短期持有者成本。畫完順便用同一份數字覆寫 x_post.json 的「位置」兩行。
2026-12-27 改成「地平線」（使用者：「每天日報的配圖重新設計一下，需要更有設計感」，三個樣稿選 A）：
  地平線＝全市場平均成本（已實現價格），太陽＝今天收盤，左邊的山稜＝近 90 天每日收盤對「當天」平均成本的高低。價格在成本上面太陽升起，跌到下面就沉進水面。
  頭條在冒號切開：前半（結論）放大，後半（依據）縮小放在水面；最下面一列短線／中線／長線的方向（calls_log.sides，和網站同一套）。
  市場階段進度條、ETF 7 個交易日、短期持有者成本不再畫在圖上，貼文「位置」兩行照舊。底色跟網站一樣是暖石墨灰。1600×900。
用法（在倉庫根目錄）：python3 pipeline/share_card.py --fonts <字型資料夾>"""
import json, math, os, re, sys, argparse, datetime as dt
from PIL import Image, ImageChops, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from post_facts import facts
from calls_log import sides

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
W, H, M = 1200, 675, 64   # 舊版尺寸與下面的配色仍給 picks.py、og_card.py、ops 的出圖工具用；日報分享圖自己的在 card() 上面
# 2026-11-12：改成深色。純黑太刺眼，改用「破曉漸層」：上方深藍灰往下轉暖（從夜到天亮），文字略帶暖米色、紅色稍柔；
# 底紋同網站的網點。PAPER 是漸層上端，PAPER_BOTTOM 是下端
PAPER, PAPER_BOTTOM, INK, INK3, RED, LINE = '#15171F', '#2B1F22', '#ECE8E0', '#8E8C92', '#FF6A45', '#33343E'
DOT, DOT_STEP = '#22242D', 22
UP = '#C6FF3D'
NUM = re.compile(r'(\d{1,2}/\d{1,2}(?!\d)|[+\-−$]?\d[\d,.]*(?:\s?(?:%|億|萬|千|兆|倍|個基點|基點|bp|K|M|B)(?![A-Za-z]))?)')
def fonts(d):
    f = lambda name, size, axes: (lambda ft: (ft.set_variation_by_axes(axes), ft)[1])(ImageFont.truetype(os.path.join(d, name), size))
    return dict(dir=d, head=lambda s: f('NotoSansTC[wght].ttf', s, [900]), cjk=lambda s, w=700: f('NotoSansTC[wght].ttf', s, [w]),
                num=lambda s: f('Archivo[wdth,wght].ttf', s, [900, 62]), mono=lambda s, w=500: f('JetBrainsMono[wght].ttf', s, [w]))

def atoms(text):
    """切成可換行的最小單位（中文逐字、英數整詞），各帶是否為數字（紅色）。"""
    out, pos = [], 0
    for m in list(NUM.finditer(text)) + [None]:
        seg = text[pos:m.start()] if m else text[pos:]
        for a in re.findall(r'[A-Za-z][\w\'’.-]*\s*|\s+|.', seg): out.append((a, False))
        if m: out.append((m.group(0) + (' ' if text[m.end():m.end() + 1] == ' ' else ''), True)); pos = m.end() + (1 if text[m.end():m.end() + 1] == ' ' else 0)
    return out

def wrap(text, font, width):
    lines, cur, cw = [], [], 0
    for a, red in atoms(text):
        w = font.getlength(a)
        if cur and cw + w > width and a.strip() and a not in '，。、；：）」』！？,.;:!?)':
            lines.append(cur); cur, cw = [], 0
            if not a.strip(): continue
        cur.append((a, red)); cw += w
    if cur: lines.append(cur)
    return lines

# ── 日報分享圖：地平線 ──
CW, CH, CM, SS = 1600, 900, 80, 2          # SS：放大兩倍畫再縮回來，弧線和折線才不會有鋸齒
BG, WATER, LAND, TXT1, TXT2 = '#131312', '#1A1A18', '#262522', '#EDEDE8', '#A3A199'   # 跟網站深色版同一組暖石墨灰
HY, SX, SR, DAYS = 664, 1085, 172, 90      # 地平線高度、太陽的橫向位置與半徑、山稜畫幾天
EV_W = 780                                  # 依據那兩行的寬度，不能碰到太陽的倒影
WORD = {'zh': dict(up='偏多', down='偏空', neu='中性'), 'en': dict(up='Bullish', down='Bearish', neu='Neutral')}
LAB = {'zh': dict(st='短線', mt='中線', lt='長線', close='今天收盤', cost='全市場平均成本', days='近 %d 天收盤'),
       'en': dict(st='Short', mt='Mid', lt='Long', close='Close', cost='Avg. cost, all holders', days='Last %d daily closes')}


def split_head(h):
    """頭條切成（結論, 依據）：第一個冒號前後。沒有冒號就整句當結論。"""
    q = re.split(r'：|:\s+', (h or '').strip(), maxsplit=1)
    return q[0].strip().rstrip('。.'), (q[1].strip().rstrip('。.') if len(q) > 1 else '')


def flow(text, meas, width):
    """斷行：先在逗號、分號處斷，一段放不下才在字（英文整詞）之間斷。回傳 (各行, 有沒有拆到句子中間)。行尾的逗號不算寬度。"""
    if re.search(r'[一-鿿]', text): parts = [p for p in re.split(r'(?<=[，；])', text) if p]
    else: parts = [text]
    out, cur, broken = [], '', False
    bare = lambda t: t.rstrip().rstrip('，；')
    for p in parts:
        if meas(bare(cur + p)) <= width: cur += p; continue
        if cur: out.append(cur); cur = ''
        if meas(bare(p)) <= width: cur = p; continue
        broken = True
        for a, _ in atoms(p):
            if cur and meas(bare(cur + a)) > width and a.strip() and a not in '，。、；：）」』！？,.;:!?)': out.append(cur); cur = ''
            cur += a
    if cur.strip(): out.append(cur)
    return [t.strip().rstrip('；') for t in out], broken


def even(text, meas, width, lines):
    """英文：行數不變，把寬度收窄到各行差不多長，最後一行不會只剩一個字。"""
    for w in range(int(width * .5), int(width), 12):
        out, _ = flow(text, meas, w)
        if len(out) <= len(lines) and max(map(meas, out)) <= width: return out
    return lines


def ridge(latest, hist):
    """山稜：近 DAYS 天每日收盤對「當天」全市場平均成本的對數差。用當天的成本而不是今天的，線穿過地平線那天才真的是站上／跌破成本的那天。
    成本序列五天一點（cycle.mvrvb.rows 第 9 欄），中間照直線補；今天用 onchain.rupl.rp。回傳 ([(離今天幾天, 差)], 收盤, 成本)。"""
    bd = dt.date.fromisoformat(latest['meta']['bar_date']); day = lambda d: (d - dt.date(1970, 1, 1)).days; t0 = day(bd)
    close = latest['price']['bar']['c']
    rows = [(r[0], r[8]) for r in (((latest.get('cycle') or {}).get('mvrvb') or {}).get('rows') or []) if len(r) > 8 and r[8] and r[0] < t0]
    rp = ((latest.get('onchain') or {}).get('rupl') or {}).get('rp') or (rows[-1][1] if rows else None)
    if not rp: raise ValueError('拿不到全市場平均成本（onchain.rupl.rp、cycle.mvrvb.rows）')
    rows.append((t0, rp))
    def cost(t):
        for (a, u), (b, v) in zip(rows, rows[1:]):
            if a <= t <= b: return u + (v - u) * (t - a) / (b - a)
        return rows[0][1] if t < rows[0][0] else rp
    px = {day(dt.date.fromisoformat(h['date'])): h['close'] for h in hist or [] if h.get('close')}
    px = {t: v for t, v in px.items() if t0 - DAYS < t < t0}; px[t0] = close
    return [(t0 - t, math.log(px[t] / cost(t))) for t in sorted(px)], close, rp


def card(lang, latest, notes, F, out, hist=None, stance=None):
    zh = lang == 'zh'; B = LAB[lang]; img = Image.new('RGB', (CW * SS, CH * SS), BG); d = ImageDraw.Draw(img)
    S = lambda *v: [x * SS for x in v]
    archivo = lambda s, w, wd: (lambda ft: (ft.set_variation_by_axes([w, wd]), ft)[1])(ImageFont.truetype(os.path.join(F['dir'], 'Archivo[wdth,wght].ttf'), round(s * SS)))
    num = lambda s: F['num'](round(s * SS))
    big = (lambda s: F['cjk'](round(s * SS), 900)) if zh else (lambda s: archivo(s, 850, 88))
    txt = (lambda s, w=500: F['cjk'](round(s * SS), w)) if zh else (lambda s, w=500: archivo(s, w, 92))
    ln = lambda f: (lambda t: f.getlength(t) / SS)
    def put(x, y, t, f, c, a='ls'): d.text((x * SS, y * SS), t, font=f, fill=c, anchor=a); return f.getlength(t) / SS
    rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    mix = lambda a, b, t: tuple(round(p + (q - p) * t) for p, q in zip(rgb(a), rgb(b)))
    # 畫面：水面、太陽、倒影、山稜、價格線
    R, close, rp = ridge(latest, hist); n = max(R[0][0], 1); X = lambda ago: SX - (SX + 20) * ago / n
    hi = max(max(v for _, v in R), .06); now = R[-1][1]
    # 依據（水面那幾行）和山稜一起決定：水下的線不能壓到字，但也不要為了閃字把整條山稜壓扁。
    # 三種擺法照順序試（照常、收窄、字小一點往下放），用第一個起伏夠大的（至少是三種裡最好的 80%）
    a, b = split_head(notes['headline']); b = b if zh or not b else b[0].upper() + b[1:]
    def place(width, top, biggest):
        E, es = [], 0
        if b:
            for es, most in ((40, 2), (38, 2), (36, 2), (34, 2), (32, 2), (32, 3), (30, 3), (28, 3)):
                if es > biggest: continue
                E, broken = flow(b, ln(txt(es, 700)), width)
                if len(E) <= most and not (zh and broken and es > 34): break
            if not zh: E = even(b, ln(txt(es, 700)), width, E)
        ey = [HY + (top if len(E) < 3 else 60) + i * es * 1.28 for i in range(len(E))]
        ends = [CM + ln(txt(es, 900))(t) + 14 for t in E]
        room = lambda x: min([y - es - 6 - HY for e, y in zip(ends, ey) if x < e] or [140])   # 這個位置水下能畫多深
        # 山稜不頂到大字、太陽升到最高也不碰到大字、水下的線不壓到字
        k = min([215 / hi] + ([85 / now] if now > 0 else []) + [max(room(X(a_)), 12) / -v for a_, v in R if v < 0])
        return k, E, es, ey
    tries = [place(EV_W, 76, 40), place(EV_W - 130, 76, 40), place(EV_W, 100, 34)]
    k, E, es, ey = next(t for t in tries if t[0] >= .8 * max(q[0] for q in tries))
    Y = lambda v: HY - v * k; sy = Y(now)
    d.rectangle(S(0, HY, CW, CH), fill=WATER)
    sun = Image.new('L', img.size, 0); q = ImageDraw.Draw(sun); q.ellipse(S(SX - SR, sy - SR, SX + SR, sy + SR), fill=255); q.rectangle(S(0, HY, CW, CH), fill=0)
    pts = [(X(a), Y(v)) for a, v in R]
    land = Image.new('L', img.size, 0); ImageDraw.Draw(land).polygon([tuple(S(x, min(y, HY))) for x, y in pts] + [tuple(S(SX, HY)), tuple(S(pts[0][0], HY))], fill=255)
    img.paste(Image.new('RGB', img.size, LAND), (0, 0), ImageChops.subtract(land, sun)); img.paste(Image.new('RGB', img.size, RED), (0, 0), sun)
    y, i, end = HY + 12, 0, CH - 92
    while y < end:   # 倒影：越往下越細、越淡的橫條
        t = (y - HY) / (end - HY); h = 11 * (1 - t) + 2; half = math.sqrt(max(0, SR ** 2 - min(SR * .98, y - HY) ** 2)) * (1 + .12 * math.sin(i * 2.1))
        if half > 8: d.rounded_rectangle(S(SX - half, y, SX + half, y + h), h / 2 * SS, fill=mix(RED, WATER, .25 + .6 * t))
        y += h + 9; i += 1
    d.line(S(0, HY, CW, HY), fill=TXT1, width=3 * SS)
    d.line([tuple(S(x, y)) for x, y in pts], fill=TXT1, width=5 * SS, joint='curve')
    for r, c in ((13, TXT1), (6, BG)): d.ellipse(S(SX - r, sy - r, SX + r, sy + r), fill=c)
    # 頁首
    d.arc(S(CM, 70, CM + 36, 106), 180, 360, fill=RED, width=5 * SS); d.line(S(CM - 6, 88, CM + 42, 88), fill=TXT1, width=5 * SS)
    x = CM + 58; x += put(x, 96, 'DAYBREAK', archivo(34, 900, 100), TXT1) + 22; put(x, 96, f"No.{notes.get('edition', 0):03d}", F['mono'](26 * SS), TXT2)
    bd = dt.date.fromisoformat(latest['meta']['bar_date'])
    put(CW - CM, 96, f"{bd.month}/{bd.day}（{'一二三四五六日'[bd.weekday()]}）收盤" if zh else f"{bd:%a, %b} {bd.day} close", txt(28), TXT2, 'rs')
    # 結論：放得下的最大字，最多三行；字縮到 84 以下才准拆到句子中間
    for size in range(132, 40, -2):
        hf = big(size); L, broken = flow(a, ln(hf), CW - 2 * CM)
        lh = size * (1.2 if zh else 1.1)
        if len(L) <= 3 and size <= (132 if len(L) == 1 else 112) and size + (len(L) - 1) * lh <= 256 and not (zh and broken and size > 84): break
    if not zh: L = even(a, ln(hf), CW - 2 * CM, L)
    y = 128 + size
    for t in L: put(CM - 4, y, t, hf, TXT1); y += lh
    for t, y in zip(E, ey):   # 依據：數字用亮字
        x, pos = CM, 0
        for m in list(NUM.finditer(t)) + [None]:
            x += put(x, y, t[pos:m.start()] if m else t[pos:], txt(es, 700), TXT2)
            if m: x += put(x, y, m.group(0), txt(es, 900), TXT1); pos = m.end()
    # 右邊：今天收盤在地平線上，平均成本在地平線下
    c_ = f'{close:,.0f}'; cs = next((s for s in range(96, 50, -4) if ln(num(s))(c_) <= CW - CM - SX - SR - 20), 50)
    put(CW - CM, HY - 72, c_, num(cs), TXT1, 'rs'); put(CW - CM, HY - 26, B['close'], txt(30), TXT2, 'rs')
    ks = next((s for s in range(30, 18, -1) if ln(txt(s))(B['cost']) <= CW - CM - SX - SR - 30), 18)
    put(CW - CM, HY + 50, B['cost'], txt(ks), TXT2, 'rs'); put(CW - CM, HY + 106, f'{rp:,.0f}', num(52), TXT2, 'rs')
    lb = B['days'] % (n + 1); near = [y for x, y in pts if CM - 20 < x < CM + ln(txt(26))(lb) + 20]   # 線剛好經過標籤的位置就把標籤放到線上面
    put(CM, HY - 20 if not any(HY - 56 < y < HY - 4 for y in near) else min(near) - 18, lb, txt(26), TXT2)
    # 最下面：三個時間長度的方向（沒寫的不畫）
    x = CM; col = dict(up=UP, down=RED, neu=TXT1)
    for key, v in zip(('st', 'mt', 'lt'), stance or ()):
        if v: x += put(x, CH - 40, B[key], txt(32), TXT2) + 12; x += put(x, CH - 40, WORD[lang][v], txt(36, 900), col[v]) + 44
    put(CW - CM, CH - 40, '@aronlabX', F['mono'](26 * SS), TXT2, 'rs')
    img.resize((CW, CH), Image.LANCZOS).save(out, optimize=True)
    print('wrote', out, 'headline', size, L, 'evidence', es if E else '-', E)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--fonts', required=True); a = ap.parse_args()
    F = fonts(a.fonts); latest = json.load(open(P('data', 'latest.json')))
    try: hist = json.load(open(P('data', 'history', 'index.json')))
    except (FileNotFoundError, ValueError): hist = []
    z = json.load(open(P('data', 'notes.json'))); st = z.get('stance') or {}; stance = sides(st.get('short'), st.get('label'), z.get('summary'))   # 英文圖也用中文版的立場，兩張一定一致
    for lang, nf, out in (('zh', 'notes.json', 'share.png'), ('en', 'notes.en.json', 'share-en.png')):
        try: notes = json.load(open(P('data', nf)))
        except FileNotFoundError: print('skip', nf); continue
        if notes.get('date') != latest['meta']['bar_date']: print('skip', nf, '日期與資料不同', notes.get('date')); continue
        try: card(lang, latest, notes, F, P('data', out), hist, stance)
        except Exception as e: print(f'::error title=分享圖沒畫出來::{out} 還是上一期的圖：{e!r}')   # 圖畫不出來不能擋住後面的建站和部署
    # 2026-12-02：X 日報的「位置」兩行（市場階段＋進度、ETF 7 個交易日）用畫圖這一刻的資料覆寫，貼文和圖上的數字一定一致
    #   （之前日報任務先寫貼文、ETF 晚到一天，圖寫「至 12/1 −25.16 億」、貼文寫「至 11/30 −28.28 億」）
    try:
        xf = P('data', 'x_post.json'); xp = json.load(open(xf))
        if xp.get('date') == latest['meta']['bar_date'] and xp.get('zh'):
            a, b = facts(latest, 'zh')
            z = '\n'.join(a if ln.startswith('・市場階段') else b if ln.startswith('・ETF') else ln for ln in xp['zh'].split('\n'))
            if z != xp['zh']: xp['zh'] = z; json.dump(xp, open(xf, 'w'), ensure_ascii=False, indent=1); print('x_post.json 位置兩行已更新')
    except (FileNotFoundError, ValueError) as e: print('x_post.json 略過：', e)
