# -*- coding: utf-8 -*-
"""每張圖的看法照機率給（2026-12-28 使用者：「任何可以提高判斷概率的數據指標都是有意義的」「只是要了解前提，和影響的強弱」→ 檢視後「五項都改」）。

問的是：過去讀數像現在這樣的時候，之後漲的比例，比平常任何一週高還是低？
- 讀數：lean_str.SP 指定的那個數列（真正決定偏向的讀數）。之後幾天（MAIN）：短線 30、中線 60、長線 365。每週取一點。
- 「像現在」有三種算法，三種都算，避免押中一組參數就下結論：
  A 在當時近 4 年排名差不多、B 在當時全部歷史排名差不多、C 讀數本身差不多（最接近的那一段）。
  短線、中線多半是金額或顆數，規模一直變，以 A 為主；長線是比值，以 C 為主。頁面寫的數字就是主要那一種。
  差不多＝排名上下 10；現在在最兩端 10% 就取那一端。
- 連續幾週算同一段（SEG）。給方向要同時成立：主要算法差 GAP 以上、至少 MINSEG 段、其他算法沒有反過來、和前後一年內任何一週比也同方向、鄰近期間平均同方向。
- 規則函式（leans.py）先說這是什麼狀態，這裡再決定給不給方向（settle）：機率支持就照規則、分強弱；差不多就中性，只描述現況；
  反過來也是中性，只有 MECH 裡講得出為什麼會反過來的、而且過了更高的門檻，才改成反方向。
- 測不了的（快照、歷史太短）照指標定義給方向，不分強弱，頁面寫明測不出機率。段數不夠的不拿來支持，但方向明顯相反時先不表態。
- 卡片自己有更貼切的回測（固定門檻、事件）就用它的數字（own），免得同一張卡出現兩套機率。
強弱（lv）從這天起是「把機率推高或壓低多少」：1 略偏＝5 到 15 個百分點、2 明顯＝15 以上、3 強烈＝25 以上而且至少 5 段、三種算法都有 15 以上。
START 起才套用：前一天的日報已經照舊規則寫了張數。改規則那天和前一天不同的看法標成「規則調整」，不算翻轉（build._lean_flip）。"""
import bisect, datetime as dt, math, os, statistics as st
import lean_str
from horizon import HR

START = os.environ.get('DAYBREAK_ODDS_START') or '2026-12-28'
MAIN = {'s': (30, (7, 14)), 'm': (60, (30, 90)), 'l': (365, (180, 270))}
GAP, KEEP, MINSEG = 5, 3, 3          # 昨天就是這個方向的，差距縮到 KEEP 才拿掉（免得在門檻上來回跳）
HGAP, HKEEP, HSEG = 10, 7, 5         # MECH 反方向的門檻
REF = {'levels': 'aviv'}             # 自己的數列太短，換成同一個量的長歷史（收盤 ÷ 真實市場均價）
SKIP = {'exch', 'exflow', 'dorm', 'oldc'}   # 搬錢包還沒扣掉時不拿來算（leans._pend）
MECH = {   # 為什麼會反過來：(方向, 立場, 英, 理由, 英)
    'npl': ('up', '賠錢賣到極端，之後較常回升', 'Loss-taking at an extreme, usually followed by a rebound', '想賣的人多半已經賣掉，剩下的賣壓變少', 'most of those who wanted to sell have already sold, so less selling is left'),
    'rcliq': ('up', '資金撤到極端，之後較常回升', 'Money has left at an extreme pace, usually followed by a rebound', '賠錢離場的人多半已經走了，剩下的賣壓變少', 'most of those leaving at a loss are already out, so less selling is left'),
    'rpl': ('up', '賠錢賣的比重到極端，之後較常回升', 'Loss-taking dominates at an extreme, usually followed by a rebound', '想賣的人多半已經賣掉，剩下的賣壓變少', 'most of those who wanted to sell have already sold, so less selling is left'),
    'etf': ('down', 'ETF 買盤偏弱', 'ETF buying is thin', '機構買得少，賣壓就少一個大買家來接', 'with institutions buying little, selling has one fewer large buyer to meet it'),
}
NOTE = {'cvdd': ('這次已經跌破，沒有前例可比', 'price is now below the line, which has no precedent')}   # 中性但機率差很多的卡，為什麼還是不給方向
D0 = dt.date(1970, 1, 1)
sg = lambda v: (v > 0) - (v < 0)


def active(L): return str(L['meta']['bar_date']) >= START


class Px:
    """每日收盤（「價格長期走勢」那張卡，2012 年起；早年約 3 天一點，中間用對數內插）"""
    def __init__(s, rows):
        s.r = sorted((r[0], math.log(float(r[1]))) for r in rows if isinstance(r, list) and len(r) > 1 and lean_str._num(r[1]) and r[1] > 0); s.x = [d for d, _ in s.r]; s.c = {}
    def at(s, d):
        j = bisect.bisect_left(s.x, d)
        if j < len(s.x) and s.x[j] == d: return s.r[j][1]
        if j == 0 or j >= len(s.x) or s.x[j] - s.x[j - 1] > 7: return None
        (a, p), (b, q) = s.r[j - 1], s.r[j]; return p + (q - p) * (d - a) / (b - a)
    def fw(s, d, h):
        if (d, h) not in s.c: a, b = s.at(d), s.at(d + h); s.c[d, h] = None if a is None or b is None else (math.exp(b - a) - 1) * 100
        return s.c[d, h]


def pct(z): return 100.0 * sum(r > 0 for r in z) / len(z)


def segs(ds, h):
    n = 0; last = None
    for d in ds:
        if last is None or d - last > max(28, h // 4): n += 1
        last = d
    return n


def spans(ds, h):
    """那些週連成的段落 [[起, 迄], …]，連法和 segs 一樣；每週取一點，前後各補 3 天。圖上亮起來的就是這些（page.html 52）"""
    out = []
    for d in sorted(ds):
        if out and d - (out[-1][1] - 3) <= max(28, h // 4): out[-1][1] = d + 3
        else: out.append([d - 3, d + 3])
    return out


def measure(pts, P, hz):
    """pts：[(日, 讀數)]。回傳 {main: 主要算法, A/B/C: {h: 結果}}；讀數不夠、過期就回 None"""
    if len(pts) < 90 or pts[-1][0] - pts[0][0] < 365 * 1.5: return None
    xs, vs = [a for a, _ in pts], [b for _, b in pts]; srt = sorted(vs); H, near = MAIN[hz]
    T = list(range(max(xs[0] + 365, P.x[0]), xs[-1] + 1, 7))
    if len(set(round(v, 9) for v in vs)) < 20 or not T: return None
    def rank(d, m):
        j = bisect.bisect_right(xs, d) - 1
        if j < 0 or d - xs[j] > 21: return None
        v = vs[j]
        if m == 'C': return 50.0 * (bisect.bisect_left(srt, v) + bisect.bisect_right(srt, v)) / len(srt)
        w = vs[(bisect.bisect_left(xs, d - 1461) if m == 'A' else 0):j + 1]
        return lean_str._rank(w, v) if len(w) >= 40 else None
    out = dict(main='C' if hz == 'l' else 'A', y=(D0 + dt.timedelta(days=T[0])).year)
    base = {h: [(d, r) for d in T for r in [P.fw(d, h)] if r is not None] for h in (H,) + near}
    for m in 'ABC':
        n0 = rank(xs[-1], m)
        if n0 is None: return None
        lo, hi = (0, max(10, n0 + 5)) if n0 <= 10 else (min(90, n0 - 5), 100) if n0 >= 90 else (n0 - 10, n0 + 10)
        R = {d for d in T for q in [rank(d, m)] if q is not None and lo <= q <= hi}; out[m] = {}
        if m == out['main']: out['lit'] = spans(R, H)
        for h, B in base.items():
            hit = [(d, r) for d, r in B if d in R]
            if len(B) < 40 or len(hit) < 4: continue
            bd = [d for d, _ in B]; same = [pct([r for _, r in B[bisect.bisect_left(bd, d - 365):bisect.bisect_right(bd, d + 365)]]) for d, _ in hit]
            out[m][h] = dict(p=round(n0, 1), up=pct([r for _, r in hit]), b=pct([r for _, r in B]), same=st.mean(same), n=len(hit), s=segs([d for d, _ in hit], h))
    return out


def judge(M, hz, prev=None):
    """measure 的結果 → {st: ok／few, dir: up／down／flat, d: 差幾個百分點, lv, …}"""
    H, near = MAIN[hz]; m = M['main']; q = M[m].get(H)
    if not q: return None
    d = q['up'] - q['b']; o = [M[x][H]['up'] - M[x][H]['b'] for x in 'ABC' if x != m and H in M[x]]
    e = dict(h=H, up=round(q['up']), b=round(q['b']), s=q['s'], u='段', y=M['y'], d=round(d, 1), st='ok' if q['s'] >= MINSEG else 'few', dir='flat', lit=M.get('lit') or [])
    e['against'] = abs(d) >= GAP and all(sg(x) == sg(d) for x in o)   # 段數不夠時，只用來擋掉方向相反的規則
    nb = [M[m][h]['up'] - M[m][h]['b'] for h in near if h in M[m]]; nb = st.mean(nb) if nb else 0
    side = 'up' if d > 0 else 'down'; lim = KEEP if prev == side else GAP; s = sg(d)
    # 其他算法：短、中線要同方向；長線 C 為主，A、B 在熊市前段就會算成「最低」，只要沒有明顯相反
    oth = all(x * s > (0 if hz != 'l' else -GAP - 5) for x in o)
    if abs(d) >= lim and oth and (q['up'] - q['same']) * s > 0 and nb * s >= (0 if hz != 'l' else -10): e['dir'] = side
    hg = HKEEP if prev == side else HGAP
    e['hard'] = e['dir'] == side and abs(d) >= hg and q['s'] >= HSEG and len(o) == 2 and all(x * s >= hg for x in o) and nb * s >= GAP and (q['up'] - q['same']) * s >= GAP
    e['lv'] = 3 if abs(d) >= 25 and q['s'] >= HSEG and len(o) == 2 and all(x * s >= 15 for x in o) else 2 if abs(d) >= 15 else 1
    return e


def own(k, L, tone, P):
    """卡片自己的回測：回傳 (幾天後, 上漲 %, 平常 %, 幾次或幾段, 單位)；現在不在那個狀態就 None"""
    O, F, C, D = L['onchain'], L['flows'], L['cycle'], L['deriv']
    anyw = lambda h: pct([r for d in range(P.x[0], P.x[-1] - h + 1, 7) for r in [P.fw(d, h)] if r is not None])
    if k == 'dawn': q = C['dawn']; s = next(x for x in q['stats'] if x['stage'] == q['stage']); return (365, s['y1']['up'], q['base']['up'], None, '段') if s['y1']['n'] >= 20 else None
    if k == 'avgd': q = O['avgd'].get('bk') or {}; return (365, q['lo']['up'], q['all']['up'], None, '段') if O['avgd']['value'] <= 15 and q.get('lo') and q.get('all') else None
    if k == 'mvrvb':
        m = C['mvrvb']; b = m['band']; px = m.get('pxo', m['px'])
        z = None if m['below'] else 'm05' if px < b['-0.5sd'] else 'p1' if px >= b['+1.0sd'] else None
        return (365, m['zone'][z]['up'], m['zone']['any']['up'], None, '段') if z else None
    if k == 'pl' and tone == 'up': import pl_bt; q = pl_bt.bt(L); return (365, 100.0 * q['up'] / q['n'], anyw(365), q['eps'], '次') if q else None
    if k == 'rup' and tone == 'up': w = [x for x in O['rup']['near']['waves'] if x.get('r365') is not None]; return (365, 100.0 * sum(x['r365'] > 0 for x in w) / len(w), anyw(365), len(w), '次') if w else None
    if k == 'psx' and tone == 'up': w = [c for c in O['bvx']['psx']['cross45'] if c['y1'] is not None]; return (365, 100.0 * sum(c['y1'] > 0 for c in w) / len(w), anyw(365), len(w), '次') if w else None
    if k == 'pcost' and O['pcost']['below']: s = O['pcost']['s90']; return (90, 100.0 * s['up'] / s['n'], anyw(90), s['n'], '次')
    if k == 'fedx' and F.get('fedx'): x = F['fedx']; t = x['tiers'][x['tier']]; return (365, t['up'], x['base']['up'], len(t['seg']), '段')
    if k == 'wkbuy' and tone == 'up': x = F['i31']['wkbuy']; return (365, x['r365']['up'], x['b365']['up'], sum(q['r365'] is not None for q in x['segs']), '段')
    if k == 'ma50' and L['price'].get('ma50'): x = L['price']['ma50']; q = x['odds']; t = q['on' if x['state']['on'] else 'off']; return (q['h'], t['up'], q['any']['up'], t['seg'], '段')
    if k == 'stkc' and (F.get('ndx_cap') or {}).get('on'): b, s = F['ndx_cap']['back'], F['ndx_cap']['base']; return (60, 100.0 * (b['n'] - b['lower']) / b['n'], 100 - s['lower'], b['n'], '次')
    if k == 'oiq' and D.get('oiq'): q = D['oiq']['quads'][D['oiq']['q']]; return (90, q['upp'], D['oiq']['base']['upp'], None, '段')
    if k == 'sthsig' and tone != 'neu':
        x = O['sthsig']; sd = 'up' if x['above200'] else 'dn'; g = x['cap'] if x['cap']['on'] else x['tp'] if x['tp']['on'] else min((x['cap'], x['tp']), key=lambda q: q['ago'] if q.get('ago') is not None else 9999)
        s = g[sd]['f30']; return (30, 100.0 * s['up'] / s['n'], x['base'][sd]['f30']['up'], s['n'], '次') if s['n'] else None
    if k == 'dxyev' and tone == 'up': s = F['i19']['dxy_ev']['s90']; return (90, 100.0, anyw(90), s['n'], '次')
    if k == 'crd' and tone == 'up': s = F['crd']['s30']; return (30, s['up'], s['base']['up'], s.get('n'), '次')
    return None


def evidence(k, c, X, L, P, tone, prev=None):
    hz = HR.get(k)
    if not hz: return None
    e = None; r = REF.get(k); sp = lean_str.SP.get(r or k); o = X.get(r) if r else c
    if isinstance(sp, dict): sp = sp.get(tone) or sp.get('down') or next(iter(sp.values()))
    for _ in range(3):
        if sp and sp[0] == 'ref': o = X.get(sp[1]); sp = lean_str.SP.get(sp[1])
        if isinstance(sp, dict): sp = sp.get(tone) or next(iter(sp.values()))
    if sp and sp[0] not in ('ref', 'pct') and o:
        M = measure(lean_str._tf(lean_str._pts(o, sp[0], sp[1], L, X), sp[2]), P, hz)
        if M: e = judge(M, hz, prev)
    w = own(k, L, tone, P)
    if w:
        # lit：段數用自己那套算的，圖上就不亮段落（對不起來）；段數沿用 measure 的才亮
        h, up, b, n, u = w; d = up - b; lit = [] if n else (e or {}).get('lit') or []; n = n or (e or {}).get('s') or 0; side = 'up' if d > 0 else 'down'
        e = dict(h=h, up=round(up), b=round(b), s=n, u=u, d=round(d, 1), st='ok' if n >= MINSEG else 'few', dir=side if abs(d) >= (KEEP if prev == side else GAP) else 'flat', against=abs(d) >= GAP, hard=False, lv=2 if abs(d) >= 15 else 1, own=1, lit=lit)
    return e


HZ = lambda h: '一年後' if h == 365 else '%d 天後' % h
HE = lambda h: 'a year later' if h == 365 else '%d days later' % h
Z = lambda e: '過去讀數像現在這樣，%s %d%% 上漲，平常是 %d%%' % (HZ(e['h']), e['up'], e['b'])
E = lambda e: 'When the reading was like this before, price was higher %s %d%% of the time, against %d%% for any week' % (HE(e['h']), e['up'], e['b'])
SEE = {'fng': ('上面算的是第一次掉進去那天，這裡算的是已經待在裡面的每一週。', ' The figure above counts the day it first dropped in; this one counts every week spent there.')}   # 同一張卡有兩種算法時講清楚差在哪


def settle(k, v, e):
    """v＝規則給的看法（就地改），e＝evidence。把規則原本的方向記在 rt；od＝頁面那一行機率（wz／we＝沒拿來給方向的原因）"""
    r = v['tone']; v['rt'] = r
    if not e:
        if r != 'neu': v['od'] = dict(st='none')
        return v
    u = {'段': ('段', 'stretches'), '次': ('次', 'cases')}[e['u']]; od = {q: e[q] for q in ('h', 'up', 'b', 's', 'st')}; od.update(uz=u[0], ue=u[1]); od.update({'y': e['y']} if e.get('y') else {'own': 1}); od.update({'lit': e['lit']} if e.get('lit') else {}); v['od'] = od; n = r; lo = lambda t: t[0].lower() + t[1:]
    add = lambda z, x: v.update(dz=v['dz'].rstrip('。') + '。' + z, de=v['de'].rstrip('.') + '. ' + x)
    m = MECH.get(k); wrong = e['dir'] not in ('flat', r)   # 機率明確指向規則以外的方向
    if e['st'] == 'few':
        w = ('例子太少', 'too few to go on')
        if r != 'neu' and e['against'] and (e['d'] > 0) != (r == 'up'):
            n = 'neu'; w = ('例子太少，而且和一般說法相反', 'too few to go on, and they point the other way'); add('但%s；例子只有 %d %s，方向又相反，先不表態。' % (Z(e), e['s'], u[0]), 'But %s. With only %d %s, and those pointing the other way, no direction is given.' % (lo(E(e)), e['s'], u[1]))
    elif e['dir'] == r and r != 'neu': v['lv'] = e['lv']; w = None
    elif m and e['hard'] and e['dir'] == m[0]:
        n = m[0]; v['lv'] = e['lv']; v['vz'], v['ve'] = m[1], m[2]; w = None
        add('%s%s：%s。只有 %d %s，%s。' % ('讀數本身不好看，但' if r == 'down' else '', Z(e), m[3], e['s'], u[0], '中途也可能再跌，不等於已經到底' if n == 'up' else '樣本少'),
            '%s: %s. That is only %d %s%s.' % ('The reading itself looks bad, yet ' + lo(E(e)) if r == 'down' else E(e), m[4], e['s'], u[1], ', and price can still fall along the way; it does not mark a bottom' if n == 'up' else ', a small sample'))
        v['cz'], v['ce'] = '讀數離開極端，或之後上漲的比例回到平常', 'The reading leaving its extreme, or those odds returning to normal'
    else:
        w = ('差不多', 'about the same') if abs(e['d']) < GAP else ('換個算法就不一樣', 'it changes with how you measure it') if e['dir'] == 'flat' else ('段數還不夠多', 'too few stretches') if e['s'] < HSEG else ('差距還不夠穩', 'the gap is not steady enough')
        if r != 'neu':
            n = 'neu'
            add('不過%s，%s，所以不給方向。' % (Z(e), ('反而%s，但' % ('較高' if e['d'] > 0 else '較低') if wrong else '') + w[0]), 'However, %s; %s, so no direction is given.' % (lo(E(e)), w[1]))
            if k in SEE: v['dz'] += SEE[k][0]; v['de'] += SEE[k][1]
            v['cz'] = v['ce'] = ''   # 原本的條件是「怎樣才不偏空」，已經中性就用不到；頁面那一行機率就是條件
    if n == 'neu' and k in NOTE and abs(e['d']) >= GAP: w = NOTE[k]
    if n == 'neu' or e['st'] == 'few': od['wz'], od['we'] = w
    v['tone'] = n
    if n == 'neu': v.pop('lv', None)
    return v


def apply(X, L, prev=None):
    """X＝{卡: 卡片}（讀數、規則看法都掛好之後）。prev＝前一個資料日的方向。回傳統計"""
    if not active(L): return 'off until %s' % START
    P = Px((X.get('long') or {}).get('rows') or [])
    if len(P.x) < 1500: return 'no price history'
    n, ch, bad = dict(ok=0, few=0, none=0), [], []
    for k, c in X.items():
        y = c.get('say') or {}; v = next((q for q in y.get('items') or [] if q.get('view')), None)
        if not v or y.get('copy') or k not in HR: continue
        try: e = None if k in SKIP and pending(L, k) else evidence(k, c, X, L, P, v['tone'], (prev or {}).get(k))
        except Exception as x: bad.append('%s: %r' % (k, x)); e = None
        settle(k, v, e); n[(v.get('od') or {}).get('st') or 'none'] += 1
        if v['tone'] not in ('neu', v['rt']) and k in MECH and y.get('sz'):   # 方向和原規則相反的，主句先講結論，不然膠囊寫偏多、句子只有壞消息
            y['sz'] = MECH[k][1] + '：' + y['sz']; y['se'] = MECH[k][2] + ': ' + (y.get('se') or '')
        if v['tone'] != v['rt']: ch.append('%s %s→%s' % (k, v['rt'], v['tone']))
    return dict(n=n, changed=ch, bad=bad)


def pending(L, k):
    import leans
    return leans._pend(L['meta']['bar_date'], k)
