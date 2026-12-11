#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MVRV 估值帶（2026-12-08 使用者看了 wander 的「MVRV Pricing Bands −1 SD 只待 2 天」後說「做」）。

資料直接用 CheckOnChain 的 MVRV Pricing Bands（和外面引用的數字一致）：
  每條帶子＝已實現價格 × （MVRV 從 2010-09 起逐日累積的平均 ± k 個標準差），k＝−1、−0.5、0、+0.5、+1、+2。
  平均和標準差只用到當天為止的歷史（逐日累積），不是回頭用整段歷史算的；早年 MVRV 很高，所以帶子一路往下移。
- rows：價格檢視 [日, 價格, −1, −0.5, 平均, +0.5, +1, +2, 已實現價格]（2014 起每 3 天一點）
- mrows：MVRV 檢視 [日, 價格, MVRV, MVRV −1, −0.5, 平均, +0.5, +1, +2]
- eps：2012 起收盤跌破 −1 SD 的各段（60 天內再跌破算同一段）：各次連續待幾天（runs）、第一次跌破後一年內最多再跌多少、90／365 天後漲跌
  bounce：第一次站回之後、下一次收回線下之前，最高離線多少（max）、哪天（max_d）、哪天跌回（back，None＝還沒）、隔幾天（days，日曆天）
- 離線比例（gap1）、在不在線下（below）都用 CheckOnChain 自己的價格（pxo），和 eps 同口徑；px 是全站收盤，只拿來顯示
- zone：依區間的一年後漲跌（逐日），和任一天比
MVRV＝Price ÷ Realised Price 自己算（CheckOnChain 的 MVRV Ratio 欄位有幾百天對不上，2026-12-11 改）。
快取 coc_cache/mvrv_bands.json（整段歷史；超過 4 天沒抓到就不再沿用，見 coc._cache）。"""
import json, os, statistics as st
import coc

URL = 'https://charts-cdn.checkonchain.com/btconchain/pricing/pricing_mvrv_bands/pricing_mvrv_bands_light.html'
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coc_cache', 'mvrv_bands.json')
P_KEYS = ['Price', '-1.0sd', '-0.5sd', 'Mean', '+0.5sd', '+1.0sd', '+2.0sd', 'Realised Price']
M_KEYS = ['MVRV Ratio', 'MVRV -1.0sd', 'MVRV -0.5sd', 'MVRV Mean', 'MVRV +0.5sd', 'MVRV +1.0sd', 'MVRV +2.0sd']
COLS = P_KEYS + M_KEYS
FROM, DRAW, STEP, GAP = '2012-01-01', '2014-01-01', 5, 60
BOUNCE = 5   # 2026-12-11 第一次站回後最高離線 5% 以上才算「彈開」；2018/12、2022/11 只 +0.5%、+1.2%、隔天掉回，是貼線晃


def fetch():
    """[[日期, 15 欄]]；抓不到用快取（4 天內）"""
    try:
        T = coc._traces(URL); S = {k: coc._trace(T, k) for k in COLS}
        days = sorted(d for d in S['Price'] if all(d in S[k] for k in COLS))
        if len(days) < 4000: raise RuntimeError('CheckOnChain MVRV 估值帶只有 %d 天，格式可能改了' % len(days))
        rows = [[d] + [round(S[k][d], 4 if k.startswith('MVRV') else 2) for k in COLS] for d in days]
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        coc._save(CACHE, URL, [COLS] + rows, keep=10 ** 6)
        return rows, 'live'
    except Exception as e:
        cj = coc._cache(CACHE)
        return [r for r in cj['rows'] if r and str(r[0])[:2] == '20'], 'cache %s（%s）' % (cj['fetched_utc'], e)


def _st(v):
    v = [x for x in v if x is not None]
    return dict(n=len(v), up=round(sum(x > 0 for x in v) * 100.0 / len(v)) if v else None, med=round(st.median(v), 1) if v else None)


def _bounce(D, i, below, g):
    """第一次站回（第 i 天）之後、下一次收回線下之前：最高離線、跌回日"""
    if i >= len(D): return None
    import datetime as dt
    j = i
    while j < len(D) and not below[j]: j += 1
    gp = lambda r: (g(r, 'Price') / g(r, '-1.0sd') - 1) * 100
    mx = max(D[i:j], key=gp)
    back = D[j][0] if j < len(D) else None
    return dict(max=round(gp(mx), 1), max_d=mx[0], back=back, days=(dt.date.fromisoformat(back) - dt.date.fromisoformat(D[i][0])).days if back else None)


def build(rows, last, pxc=None):
    """rows＝fetch() 的結果；last＝收盤日；pxc＝全站統一收盤（{日期: 價}，有就用來寫今天的讀數）"""
    from stage_viz import dn
    R = [r for r in rows if isinstance(r[0], str) and r[0][:2] == '20' and r[0] <= last]
    if len(R) < 4000: return None
    I = {k: 1 + COLS.index(k) for k in COLS}
    # 2026-12-11 長文 session 抽查：CheckOnChain 的「MVRV Ratio」欄位有 586 天和 Price ÷ Realised Price 差超過 0.03（2015-01-14 給 0.386，實際 0.554），
    # 多半在 2010–2013、2017；估值帶本身（價格帶、MVRV ±k SD 欄）和 Price ÷ Realised Price 一致。所以 MVRV 一律自己算＝價格 ÷ 已實現價格。
    g = lambda r, k: r[I['Price']] / r[I['Realised Price']] if k == 'MVRV Ratio' else r[I[k]]
    D = [r for r in R if r[0] >= FROM]; ix = {r[0]: i for i, r in enumerate(D)}
    fwd = lambda i, n: round((g(D[i + n], 'Price') / g(D[i], 'Price') - 1) * 100, 1) if i + n < len(D) else None
    below = [g(r, 'Price') < g(r, '-1.0sd') for r in D]
    runs, i = [], 0
    while i < len(D):
        if below[i]:
            j = i
            while j + 1 < len(D) and below[j + 1]: j += 1
            runs.append((i, j)); i = j + 1
        else: i += 1
    G = []
    for a, b in runs:
        if G and a - G[-1][-1][1] <= GAP: G[-1].append((a, b))
        else: G.append([(a, b)])
    eps = []
    for gr in G:
        f, l = gr[0][0], gr[-1][1]; W = D[f:f + 366]
        mn = min(D[f:l + 1], key=lambda r: g(r, 'MVRV Ratio'))
        eps.append(dict(start=D[f][0], end=D[l][0], runs=[b - a + 1 for a, b in gr], days=sum(b - a + 1 for a, b in gr), refell=len(gr) > 1,
                        first_out=D[gr[0][1] + 1][0] if gr[0][1] + 1 < len(D) else None, px=round(g(D[f], 'Price')),
                        dd=round((min(g(r, 'Price') for r in W) / g(D[f], 'Price') - 1) * 100), mvrv=round(g(mn, 'MVRV Ratio'), 2), mvrv_d=mn[0],
                        r90=fwd(f, 90), r365=fwd(f, 365), full=f + 365 < len(D), bounce=_bounce(D, gr[0][1] + 1, below, g)))
    z = lambda c: _st([fwd(i, 365) for i, r in enumerate(D) if c(r)])
    zone = dict(any=z(lambda r: True), m1=z(lambda r: g(r, 'Price') < g(r, '-1.0sd')),
                m05=z(lambda r: g(r, '-1.0sd') <= g(r, 'Price') < g(r, '-0.5sd')), p1=z(lambda r: g(r, 'Price') >= g(r, '+1.0sd')))
    c = R[-1]; d1 = c[0]; pxo = g(c, 'Price'); px = (pxc or {}).get(d1) or pxo
    band = {k: round(g(c, k)) for k in P_KEYS[1:]}
    lv = [('-1.0sd', -1), ('-0.5sd', -0.5), ('Mean', 0), ('+0.5sd', 0.5), ('+1.0sd', 1), ('+2.0sd', 2)]
    pos = max([k for n, k in lv if pxo >= g(c, n)], default=None)   # 收盤在哪一條之上（None＝−1 以下）
    last_ep = eps[-1] if eps else None
    open_ep = last_ep if last_ep and not last_ep['full'] and (ix.get(d1, len(D) - 1) - ix[last_ep['end']]) <= GAP else None
    since_out = None
    if open_ep and not below[-1]:
        since_out = len(D) - 1 - ix[open_ep['end']]
    dr = [r for r in R if r[0] >= DRAW]
    pick = lambda xs: [r for k, r in enumerate(xs) if k % STEP == 0 or k == len(xs) - 1]
    rows_p = [[dn(r[0])] + [round(g(r, k)) for k in P_KEYS] for r in pick(dr)]
    rows_m = [[dn(r[0]), round(g(r, 'Price'))] + [round(g(r, k), 2) for k in M_KEYS] for r in pick(dr)]
    return dict(date=d1, px=round(px), pxo=round(pxo), bounce=BOUNCE, mvrv=round(g(c, 'MVRV Ratio'), 3), band=band, mband={k: round(g(c, k), 3) for k in M_KEYS[1:]}, pos=pos,
                gap1=round((pxo / g(c, '-1.0sd') - 1) * 100, 1), below=pxo < g(c, '-1.0sd'), eps=eps, open=open_ep, since_out=since_out, zone=zone,
                rows=rows_p, mrows=rows_m, src='CheckOnChain',
                note='CheckOnChain MVRV Pricing Bands：已實現價格 × MVRV 逐日累積平均 ± k 個標準差；eps＝2012 起收盤跌破 −1 SD 的各段（60 天內算同一段）')


if __name__ == '__main__':
    import sys
    rows, how = fetch(); out = build(rows, sys.argv[1] if len(sys.argv) > 1 else rows[-1][0])
    print(how); print(json.dumps({k: v for k, v in out.items() if k not in ('rows', 'mrows')}, ensure_ascii=False, indent=1))
