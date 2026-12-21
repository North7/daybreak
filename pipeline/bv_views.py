# -*- coding: utf-8 -*-
"""2026-12-07 參考圖調查「便宜的視圖」（使用者：「可以加到現有卡上的視圖 也一起做」），三個 Bitview 讀數，各自加在現有卡上：
1 delta：Delta Price（已實現價格 − 平均價格，Willy Woo／David Puell 的長期地板模型），加在 cvdd 卡「對照 Delta Price」。
2 c13：1–3 個月前買進的幣的平均成本（1–2、2–3 個月兩段已實現市值合計 ÷ 供給合計），加在 sthgap 卡。
3 awl：常動的幣（Bitview awake 加權）在虧損的比例，就是損失地板（floors）背後的讀數，加在 floors 卡。
4 bal：平衡價格（Balanced Price，已實現價格 − 轉移價格，David Puell），加在 cvdd 卡「對照平衡價格」（2026-12-09 使用者看 Glassnode 週報後：「兩個都加」）。
5 awc：常動的資金（awake capital）在虧損的比例和兩個門檻的回測，加在 floors 卡（2026-12-21）。抓不到只少這一項。
都是地址層級的 Bitview 公開序列；只作讀值。"""
import datetime as dt
import bv_more

NAMES = ['price_close', 'delta_price', 'age_1m_to_2m_realized_cap', 'age_2m_to_3m_realized_cap', 'age_1m_to_2m_supply', 'age_2m_to_3m_supply', 'awake_supply_in_loss_share', 'balanced_price']
E0 = dt.date(2009, 1, 1); EP = dt.date(1970, 1, 1); START = bv_more.START
LOWS = ['2011-11-18', '2015-01-14', '2018-12-15', '2020-03-12', '2022-11-21']   # 各輪週期低點（收盤）


AWC_L, AWC_P = 92.5, 98.0   # 外面流傳的兩個門檻：常動資金虧損 > 92.5%、獲利 > 98%（事先給定，不是我們挑的）


def _awc(N, px, day, dnum, S=None):
    """2026-12-21 常動的資金（awake capital）在虧損的比例：和 awl 同一套 awake 加權，但每顆幣乘上買進成本（使用者貼了一張用這兩個門檻標買賣區的圖：「加」）。
    回測照「段」算（超過門檻、隔 30 天以上算新的一段），從每段第一天起看 90 天、一年後和一年內最深再跌：
    把所有超過門檻的日子一起算會被靠近底部的日子撐高，所以兩種都給（alld）。first＝和上一段隔 500 天以上（每一輪第一次）。"""
    S = S or bv_more.fetch(['awake_capital_in_loss_share', 'awake_capital_in_profit_share', 'awake_capital', 'awake_capital_in_loss'])
    L, P = S['awake_capital_in_loss_share'], S['awake_capital_in_profit_share']
    if len(L) < N or L[N - 1] is None: raise RuntimeError('Bitview awake_capital_in_loss_share 最新一天缺值')
    K = [i for i in range(N) if L[i] is not None and px[i]]
    fwd = lambda i, n: round((px[i + n] / px[i] - 1) * 100, 1) if i + n < N and px[i + n] else None
    def worst(i):
        j = min(range(i, min(N, i + 366)), key=lambda k: px[k] or 9e18); return round((px[j] / px[i] - 1) * 100, 1), j - i
    def eps(cond):
        out, prev = [], None
        for i in K:
            if not cond(i): continue
            if prev is None or i - prev > 30: out.append([i, i, 0])
            out[-1][1] = i; out[-1][2] += 1; prev = i
        return out
    G = []
    for a, z, n in eps(lambda i: L[i] > AWC_L):
        w, wd = worst(a)
        G.append(dict(d=day(a), dn=dnum(a), end=day(z), days=n, max=round(max(L[a:z + 1]), 1), px=round(px[a], 2 if px[a] < 100 else 0), r90=fwd(a, 90), r365=fwd(a, 365), worst=w, wdays=wd,
                      first=not G or a - G[-1]['_i'] > 500, _i=a))
    for g in G: g.pop('_i')
    R = [dict(d=day(a), dn=dnum(a), days=n, px=round(px[a], 2 if px[a] < 100 else 0), r90=fwd(a, 90), r365=fwd(a, 365)) for a, z, n in eps(lambda i: P[i] is not None and P[i] > AWC_P)]
    b = lambda n: [fwd(i, n) for i in K if i + n < N and px[i + n]]
    up = lambda r: round(sum(1 for x in r if x > 0) / len(r) * 100) if r else None
    ad = [fwd(i, 365) for i in K if L[i] > AWC_L and i + 365 < N and px[i + 365]]; ad.sort()
    cur = L[N - 1]; w7 = [L[i] for i in range(N - 7, N) if L[i] is not None]
    rows = [[dnum(i), round(px[i]), round(L[i], 1)] for i in sorted(set(range(N - 1, K[0] - 1, -3)) | set(range(N - 120, N))) if L[i] is not None and px[i]]
    return dict(v=round(cur, 1), pv=round(P[N - 1], 1) if P[N - 1] is not None else None, cap=S['awake_capital'][N - 1], loss=S['awake_capital_in_loss'][N - 1],
                pct=round(sum(1 for i in K if L[i] < cur) / len(K) * 100, 1), hi30=round(max(L[i] for i in range(N - 30, N) if L[i] is not None), 1), lo7=round(min(w7), 1), hi7=round(max(w7), 1),
                thl=AWC_L, thp=AWC_P, green=G, red=R, base90=up(b(90)), base365=up(b(365)),
                alld=dict(n=sum(1 for i in K if L[i] > AWC_L), up=up(ad), med=round(ad[len(ad) // 2]) if ad else None), since=day(K[0]), rows=rows)


def build(last, S=None, pxc=None):
    S = S or bv_more.fetch(NAMES); N = (dt.date.fromisoformat(last) - E0).days - START + 1
    if min(len(v) for v in S.values()) < N: raise RuntimeError(f'Bitview 還沒有 {last} 的資料')
    day = lambda i: (E0 + dt.timedelta(days=START + i)).isoformat(); dnum = lambda i: (E0 - EP).days + START + i; ix = lambda d: (dt.date.fromisoformat(d) - E0).days - START
    px = [(pxc or {}).get(day(i), v) for i, v in enumerate(S['price_close'][:N])]
    near = lambda d, k=10: [i for i in range(max(0, ix(d) - k), min(N, ix(d) + k + 1))]

    # ── 1 Delta Price ──
    de = S['delta_price']
    if not de[N - 1]: raise RuntimeError('Bitview delta_price 最新一天缺值')
    a14 = ix('2014-01-01')
    lows = []
    for d in LOWS[1:]:
        i = ix(d)
        if de[i]: lows.append(dict(d=d, px=round(px[i]), v=round(de[i]), r=round(px[i] / de[i], 2), mn=round(min(px[j] / de[j] for j in near(d, 30) if de[j]), 2)))
    delta = dict(v=round(de[N - 1]), r=round(px[N - 1] / de[N - 1], 2), v30=round(de[N - 31]), v365=round(de[N - 366]), lows=lows,
                 rows=[[dnum(i), round(de[i])] for i in range(a14, N) if de[i]])

    # ── 1b 平衡價格 ──
    ba = S['balanced_price']
    if not ba[N - 1]: raise RuntimeError('Bitview balanced_price 最新一天缺值')
    blows = []
    for d in LOWS[1:]:
        i = ix(d)
        if ba[i]: blows.append(dict(d=d, px=round(px[i]), v=round(ba[i]), r=round(px[i] / ba[i], 2), mn=round(min(px[j] / ba[j] for j in near(d, 30) if ba[j]), 2)))
    bal = dict(v=round(ba[N - 1]), r=round(px[N - 1] / ba[N - 1], 2), v30=round(ba[N - 31]), v365=round(ba[N - 366]), lows=blows,
               rows=[[dnum(i), round(ba[i])] for i in range(a14, N) if ba[i]])

    # ── 2 1–3 個月的成本 ──
    rc = lambda i: (S['age_1m_to_2m_realized_cap'][i] or 0) + (S['age_2m_to_3m_realized_cap'][i] or 0)
    sp = lambda i: (S['age_1m_to_2m_supply'][i] or 0) + (S['age_2m_to_3m_supply'][i] or 0)
    c = {i: rc(i) / sp(i) for i in range(ix('2012-01-01'), N) if sp(i) > 0 and rc(i) > 0}
    if N - 1 not in c: raise RuntimeError('Bitview 1–3 個月成本最新一天缺值')
    run = 0
    for i in range(N - 1, 0, -1):
        if i not in c or (px[i] >= c[i]) != (px[N - 1] >= c[N - 1]): break
        run += 1
    c13 = dict(v=round(c[N - 1]), gap=round((px[N - 1] / c[N - 1] - 1) * 100, 1), above=px[N - 1] >= c[N - 1], run=run, v30=round(c[N - 31]) if N - 31 in c else None,
               rows=[[dnum(i), round(v)] for i, v in sorted(c.items())])

    # ── 3 常動的幣在虧損的比例 ──
    aw = S['awake_supply_in_loss_share']
    if aw[N - 1] is None: raise RuntimeError('Bitview awake_supply_in_loss_share 最新一天缺值')
    a12 = ix('2012-01-01'); K = [i for i in range(a12, N) if aw[i] is not None]
    lw = [dict(d=d, v=round(max(aw[j] for j in near(d) if aw[j] is not None), 1)) for d in LOWS[1:]]
    cur = aw[N - 1]; mx30 = max(aw[i] for i in range(N - 30, N) if aw[i] is not None)
    awl = dict(v=round(cur, 1), hi30=round(mx30, 1), v30=round(aw[N - 31], 1), pct=round(sum(1 for i in K if aw[i] < cur) / len(K) * 100, 1),
               hi=dict(d=day(max(K, key=lambda i: aw[i])), v=round(max(aw[i] for i in K), 1)), lows=lw,
               rows=[[dnum(i), round(px[i]), round(aw[i], 1)] for i in sorted(set(range(N - 1, a12 - 1, -3)) | set(range(N - 120, N))) if aw[i] is not None and px[i]])
    # ── 5 常動的資金在虧損的比例（2026-12-21）──
    awc = None
    try: awc = _awc(N, px, day, dnum)
    except Exception as e: print('  bv_views awc 失敗:', str(e)[:120])
    return dict(date=day(N - 1), delta=delta, bal=bal, c13=c13, awl=awl, awc=awc, src='Bitview', link='https://bitview.space',
                note='Delta Price＝已實現價格 − 平均價格；平衡價格＝已實現價格 − 轉移價格；1–3 個月成本＝1–2、2–3 個月已實現市值合計 ÷ 供給合計；常動的幣虧損比例＝Bitview awake 加權；只作讀值')
