#!/usr/bin/env python3
"""每日分享圖（2026-10-13 建立）：號外風格 16:9 圖卡，給 X 貼文附圖用。
讀 data/latest.json 與 data/notes.json（英文版讀 data/notes.en.json），輸出 data/share.png、data/share-en.png。
頭條取自當期日報；標題裡的數字標號外紅（規則與網站相同）；底部三格固定為市場階段、ETF 7 個完整交易日（標明截至哪天）、短期持有者成本（STH 已實現價格）與收盤在它上方或下方多少。
2026-11-08：第三格原為「離出場第一階」，X 貼文只放資訊、不放出場框架，改成短期持有者成本；網站本身的出場框架不變。
字型與網站相同（Noto Sans TC 900、Archivo 窄體、JetBrains Mono），由 --fonts 指定的資料夾讀取。
2026-12-02 改成三層（使用者：「主次不明…現在牛市，但是正在走退回熊市的進度，這個要在圖片體現出來」）：頭條大字（結論）→ 市場階段進度條（往下一個階段走了幾天，
  數字來自 post_facts.py，和網站階段卡同一套規則）→ 底部一列 ETF 7 個交易日、短期持有者成本。畫完順便用同一份數字覆寫 x_post.json 的「位置」兩行。
用法（在倉庫根目錄）：python3 pipeline/share_card.py --fonts <字型資料夾>"""
import json, os, re, sys, argparse, datetime as dt
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from post_facts import stage_progress, etf7, facts
from watermark import watermark, pnginfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
W, H, M = 1200, 675, 64
# 2026-11-12：改成深色。純黑太刺眼，改用「破曉漸層」：上方深藍灰往下轉暖（從夜到天亮），文字略帶暖米色、紅色稍柔；
# 底紋同網站的網點。PAPER 是漸層上端，PAPER_BOTTOM 是下端
PAPER, PAPER_BOTTOM, INK, INK3, RED, LINE = '#15171F', '#2B1F22', '#ECE8E0', '#8E8C92', '#FF6A45', '#33343E'
DOT, DOT_STEP = '#22242D', 22
UP, EMPTY = '#C6FF3D', '#3A3B47'   # 2026-12-02 進度條：往牛的方向色（綠）、還沒走的格子
NUM = re.compile(r'(\d{1,2}/\d{1,2}(?!\d)|[+\-−$]?\d[\d,.]*(?:\s?(?:%|億|萬|千|兆|倍|個基點|基點|bp|K|M|B)(?![A-Za-z]))?)')
TXT = {
    'zh': dict(tag='號外', stage='市場階段', etf='ETF 7 個交易日（至 {}）', sth='短期持有者成本', above='收盤在上方', below='收盤在下方', day='第 {} 天',
               names={'熊市': '熊市', '轉換期': '熊牛轉換期', '牛市': '牛市'}, wd='一二三四五六日', close='收盤版'),
    'en': dict(tag='EXTRA', stage='MARKET STAGE', etf='ETF · 7 DAYS TO {}', sth='STH COST BASIS', above='CLOSE ABOVE', below='CLOSE BELOW', day='day {}',
               names={'熊市': 'Bear', '轉換期': 'Transition', '牛市': 'Bull'}, wd=['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'], close='close'),
}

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

def card(lang, latest, notes, F, out):
    T = TXT[lang]; img = Image.new('RGB', (W, H), PAPER); d = ImageDraw.Draw(img)
    t, b = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (PAPER, PAPER_BOTTOM))
    for y in range(H):   # 破曉漸層：由上往下
        f = y / (H - 1); d.line([(0, y), (W, y)], fill=tuple(round(t[j] + (b[j] - t[j]) * f) for j in range(3)))
    for gy in range(DOT_STEP // 2, H, DOT_STEP):   # 網點底紋
        for gx in range(DOT_STEP // 2, W, DOT_STEP): d.ellipse([gx - 1, gy - 1, gx + 1, gy + 1], fill=DOT)
    watermark(img, F['dir'], behind=True)   # 2026-12-07 淡水印 Daybreak＋@aronlabX 墊在底紋上、字的下面（規格見 watermark.py）
    d.rectangle([M, 52, W - M, 58], fill=INK)   # 號外粗頂線
    tag = F['cjk'](26, 900) if lang == 'zh' else F['mono'](22, 800)
    tw = d.textlength(T['tag'], font=tag); d.rectangle([M, 76, M + tw + 28, 116], fill=RED); d.text((M + 14, 96), T['tag'], font=tag, fill='#FFFFFF', anchor='lm')
    bd = dt.date.fromisoformat(latest['meta']['bar_date'])
    meta = f"DAYBREAK No.{notes.get('edition', 0):03d}   {bd:%Y.%m.%d}（{T['wd'][bd.weekday()]}）{T['close']}" if lang == 'zh' else \
           f"DAYBREAK No.{notes.get('edition', 0):03d}   {T['wd'][bd.weekday()]} {bd:%b %d, %Y} {T['close']}"
    d.text((M + tw + 52, 96), meta, font=F['mono'](20) if lang == 'en' else F['cjk'](20, 500), fill=INK3, anchor='lm')
    # 2026-12-02 使用者：「主次不明…現在牛市，但是正在走退回熊市的進度，這個要在圖片體現出來」。版面分三層（規則見 docs/CLAUDE_DAILY.md「日報三層」）：
    #   ① 頭條大字＝結論（主角）② 市場階段進度條＝第二主角：起點到終點 N 格，已走的格子用方向色，大數字 n/N，下面一行灰字講規則和最快哪天
    #   ③ 底部兩格小數字（ETF、短期持有者成本）＝細節。進度數字來自 post_facts.stage_progress（和網站階段卡第一列同一套規則）
    for size in range(72, 36, -2):   # 頭條區 136 到 362（226px），放得下才停
        hf = F['head'](size); lines = wrap(notes['headline'], hf, W - 2 * M)
        if len(lines) <= 4 and len(lines) * int(size * 1.26) <= 226: break
    y, lh = 136, int(size * 1.26)
    for ln in lines[:4]:
        x = M
        for a, red in ln:
            d.text((x, y), a, font=hf, fill=RED if red else INK); x += hf.getlength(a)
        y += lh
    # ② 市場階段進度
    zh = lang == 'zh'; pg = stage_progress(latest); top = 386
    d.rectangle([M, top, W - M, top + 2], fill=INK)
    if pg:
        col = RED if pg['dir'] == 'bear' else UP
        cap = F['cjk'](18, 500) if zh else F['mono'](16)
        k = ('市場階段　' + pg['name'][0] + (f"・第 {pg['day']} 天" if pg['stage'] == '牛市' and pg['day'] else '') + '　→　' + pg['lz']) if zh else \
            ('MARKET STAGE  ' + pg['name'][1].upper() + (f" · DAY {pg['day']}" if pg['stage'] == '牛市' and pg['day'] else '') + '  →  ' + pg['le'].upper())
        d.text((M, top + 20), k, font=cap, fill=INK3)
        bn = F['num'](104); nb = str(pg['n']); d.text((M - 4, top + 46), nb, font=bn, fill=col if pg['n'] else INK)
        nx = M - 4 + d.textlength(nb, font=bn) + 8; sf = F['num'](40)
        d.text((nx, top + 98), f"/{pg['N']}", font=sf, fill=INK3)
        if zh and pg['N'] > 2: d.text((nx + d.textlength(f"/{pg['N']}", font=sf) + 6, top + 106), '天', font=F['cjk'](26, 700), fill=INK3)
        bx0, bx1, by0, by1 = M + 300, W - M, top + 76, top + 112; gap = 5 if pg['N'] > 10 else 10
        sw = (bx1 - bx0 - gap * (pg['N'] - 1)) / pg['N']
        for i in range(pg['N']):
            x0 = bx0 + i * (sw + gap); d.rectangle([round(x0), by0, round(x0 + sw), by1], fill=col if i < pg['n'] else EMPTY)
        ef = F['cjk'](20, 900) if zh else F['mono'](17, 800)
        d.text((bx0, by0 - 12), pg['frm'][0 if zh else 1], font=ef, fill=INK, anchor='ls')
        d.text((bx1, by0 - 12), pg['to'][0 if zh else 1], font=ef, fill=col, anchor='rs')
        d.text((bx0, by1 + 12), pg['cz'] if zh else pg['ce'], font=F['cjk'](17, 500) if zh else F['mono'](15), fill=INK3)
    # ③ 細節：ETF、短期持有者成本（一列兩格）
    s7, d7 = etf7(latest)
    etf = '—' if s7 is None else (f"{'+' if s7 >= 0 else '−'}{abs(s7) / 100:.2f} 億" if zh else f"{'+' if s7 >= 0 else '−'}${abs(s7):,.0f}M")
    sth = (((latest.get('onchain') or {}).get('metrics') or {}).get('sth-realized-price') or {}).get('value')
    close = ((latest.get('price') or {}).get('bar') or {}).get('c')
    sth_v = '—' if not sth else f"{sth:,.0f}"
    sth_side = None if not (sth and close) else f"{T['above'] if close >= sth else T['below']} {abs(close / sth - 1) * 100:.1f}%"
    # 2026-10-21：標上最後一個完整交易日。The Block 通常晚一到兩個交易日，頭條若寫更新的暫定值，「近 7 日」看起來會和頭條矛盾
    etf_k = T['etf'].format((f"{d7.month}/{d7.day}" if zh else f"{d7:%b} {d7.day}".upper()) if d7 else '—')
    by = 574; d.line([M, by - 20, W - M, by - 20], fill=LINE, width=1); half = (W - 2 * M) / 2
    for i, (k, v, side) in enumerate(((etf_k, etf, None), (T['sth'], sth_v, sth_side))):
        x = M + i * half + (0 if i == 0 else 24)
        if i: d.line([M + half, by - 2, M + half, by + 32], fill=LINE, width=1)
        kf = F['mono'](15) if not zh else F['cjk'](17, 500); d.text((x, by + 15), k, font=kf, fill=INK3, anchor='lm')
        vx = x + d.textlength(k, font=kf) + 18; vf = F['num'](40) if not re.search(r'[一-鿿]', v) else F['cjk'](32, 900)
        if zh and v.endswith(' 億'):
            d.text((vx, by + 15), v[:-2], font=F['num'](40), fill=RED if v.startswith('−') else INK, anchor='lm')
            d.text((vx + d.textlength(v[:-2], font=F['num'](40)) + 6, by + 17), '億', font=F['cjk'](24, 900), fill=RED if v.startswith('−') else INK, anchor='lm')
        else:
            d.text((vx, by + 15), v, font=vf, fill=RED if v.startswith('−') else INK, anchor='lm')
        if side: d.text((vx + d.textlength(v, font=vf) + 14, by + 17), side, font=kf, fill=INK3, anchor='lm')
    # 頁尾：日出 logo、網址、X 帳號
    fy = H - 34; d.line([M, fy - 20, W - M, fy - 20], fill=LINE, width=1)
    d.arc([M, fy - 14, M + 28, fy + 14], 180, 360, fill=RED, width=4); d.line([M - 4, fy, M + 32, fy], fill=INK, width=4)
    d.text((M + 44, fy), 'DAYBREAK', font=F['cjk'](20, 900) if lang == 'zh' else F['mono'](20, 800), fill=INK, anchor='lm')
    d.text((W - M, fy), 'X @aronlabX', font=F['mono'](19), fill=INK3, anchor='rm')
    img.save(out, optimize=True, pnginfo=pnginfo())
    print('wrote', out, 'headline lines', len(lines), 'size', size)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--fonts', required=True); a = ap.parse_args()
    F = fonts(a.fonts); latest = json.load(open(P('data', 'latest.json')))
    for lang, nf, out in (('zh', 'notes.json', 'share.png'), ('en', 'notes.en.json', 'share-en.png')):
        try: notes = json.load(open(P('data', nf)))
        except FileNotFoundError: print('skip', nf); continue
        if notes.get('date') != latest['meta']['bar_date']: print('skip', nf, '日期與資料不同', notes.get('date')); continue
        card(lang, latest, notes, F, P('data', out))
    # 2026-12-02：X 日報的「位置」兩行（市場階段＋進度、ETF 7 個交易日）用畫圖這一刻的資料覆寫，貼文和圖上的數字一定一致
    #   （之前日報任務先寫貼文、ETF 晚到一天，圖寫「至 12/1 −25.16 億」、貼文寫「至 11/30 −28.28 億」）
    try:
        xf = P('data', 'x_post.json'); xp = json.load(open(xf))
        if xp.get('date') == latest['meta']['bar_date'] and xp.get('zh'):
            a, b = facts(latest, 'zh')
            z = '\n'.join(a if ln.startswith('・市場階段') else b if ln.startswith('・ETF') else ln for ln in xp['zh'].split('\n'))
            if z != xp['zh']: xp['zh'] = z; json.dump(xp, open(xf, 'w'), ensure_ascii=False, indent=1); print('x_post.json 位置兩行已更新')
    except (FileNotFoundError, ValueError) as e: print('x_post.json 略過：', e)
