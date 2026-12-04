#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""減半後的 MVRV：四輪對齊（2026-12-04 使用者看了 Murphy 的「減半後 MVRV 重疊曲線（三線合一）」後說「做，加成新卡」）。

每一輪從減半那天（第 0 天）起算，畫每天的 MVRV（市值 ÷ 已實現市值，CoinMetrics CapMVRVCur，最新一天由 Bitview 接上，見 collect.py G1），
這樣就能拿這一輪和前幾輪「減半後同一天」比。減半日在 data/model.json 的 halvings。
- at：前幾輪在今天這個天數的 MVRV；low：那一輪（減半後四年內）MVRV 最低的一天；below：在 1 以下的天數；back1：最低之後第一次回到 1 以上
- after：前幾輪從今天這個天數起，一年後的漲跌、之間最深再跌多少（價格用 CoinMetrics PriceUSD，和 MVRV 同一份）
- rp：今天的已實現價格（收盤 ÷ MVRV），拿來把前幾輪的 MVRV 換算成價格；已實現價格會跟著價格變，換算只是量級
只有三輪可以比，只作讀值。"""
import datetime as dt

DAYS, STEP = 1460, 3   # 一輪畫四年（到下一次減半前後），每 3 天一點


def _d(s): return dt.date.fromisoformat(s)


def build(cm, halvings, last):
    """cm＝collect.py 的 [(日期, 價格, MVRV, …)]；halvings＝['2012-11-28', …]；回傳 dict 或 None"""
    M = {r[0]: (r[1], r[2]) for r in cm if r[2] and r[0] <= last}
    if len(M) < 3000 or len(halvings) < 3: return None
    h_now = max(h for h in halvings if h <= last); n_now = (_d(last) - _d(h_now)).days
    p_now, m_now = M[last] if last in M else M[max(M)]
    rp = p_now / m_now
    out = []
    for h in halvings:
        if h > last: continue
        pts = []
        for k in range(DAYS + 1):
            day = (_d(h) + dt.timedelta(days=k)).isoformat()
            if day > last: break
            if day in M: pts.append((k, day) + M[day])
        if len(pts) < 60: continue
        now = h == h_now
        lo = min(pts, key=lambda p: p[3])
        below = sum(1 for p in pts if p[3] < 1)
        back1 = next((p[0] for p in pts if p[0] > lo[0] and p[3] >= 1), None)
        at = next((p for p in reversed(pts) if p[0] <= n_now), None)
        aft = None
        if not now and at:
            fut = [p for p in pts if at[0] < p[0] <= at[0] + 365]
            if fut and fut[-1][0] >= at[0] + 360:
                w = min(fut, key=lambda p: p[2])
                aft = dict(r365=round((fut[-1][2] / at[2] - 1) * 100, 1), worst=round(min(0, (w[2] / at[2] - 1) * 100), 1), worst_date=w[1])
        rows = [[p[0], round(p[3], 3)] for p in pts if p[0] % STEP == 0 or p is pts[-1]]
        out.append(dict(halving=h, now=now, rows=rows, at=round(at[3], 3) if at else None,
                        low=dict(day=lo[0], v=round(lo[3], 3), date=lo[1]), below=below, back1=back1, after=aft))
    past = [c for c in out if not c['now']]
    if len(past) < 2 or not any(c['now'] for c in out): return None
    return dict(date=last, halving=h_now, day_now=n_now, month_now=round(n_now / 30.44, 1), mvrv=round(m_now, 3), rp=round(rp), cycles=out, days=DAYS,
                note='每一輪減半後每天的 MVRV（CoinMetrics CapMVRVCur）；at＝今天這個天數時的值；low＝減半後四年內最低；after＝從今天這個天數起一年後的漲跌；只有三輪可以比，只作讀值')


if __name__ == '__main__':
    import json, sys, urllib.request
    js = json.load(urllib.request.urlopen('https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=PriceUSD,CapMVRVCur&frequency=1d&start_time=2010-07-18&page_size=10000', timeout=60))['data']
    cm = [(x['time'][:10], float(x['PriceUSD']), float(x['CapMVRVCur'])) for x in js if x.get('CapMVRVCur')]
    hv = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'data/model.json'))['halvings']
    r = build(cm, hv, cm[-1][0])
    print({k: v for k, v in r.items() if k != 'cycles'})
    for c in r['cycles']: print({k: v for k, v in c.items() if k != 'rows'}, len(c['rows']))
