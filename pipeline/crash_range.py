#!/usr/bin/env python3
"""急跌後的區間（2026-12-23，使用者看 Glassnode 週報「Holiday Range」後：「加」；加在離高點的回撤 dd 卡的檢視）。
規則（全部用收盤價，2014 年起）：
  急跌＝7 天跌 20% 以上；低點＝之後第一個「再過 16 天都沒有更低收盤」的那天，還沒滿 16 天就先用目前最低。
  區間＝低點那天起 16 天的最高和最低收盤；突破＝之後第一次收盤到區間外（最多看 90 天）。
  又跌破區間底＝向上突破後 90 天內收盤低於區間底；再創新低＝低點之後 90 天內收盤低於那個低點。
週報說向上突破有一半失敗（12 次裡 6 次），用我們的規則是 16 次裡 4 次：他們自己挑事件，我們照規則抓。
alt＝換幾種急跌定義再算一次，讓卡上能寫出範圍，不是只挑一種。只作讀值，不指方向。"""
import datetime as dt, statistics as st

WIN, DROP, W, H, SPAN, CAP = 7, -.20, 16, 90, 90, 2.0   # SPAN 圖畫到第幾天；CAP 淡線漲到低點的兩倍就停筆（2017 那幾次漲四倍，會把其他線壓扁），統計照算
ALT = [(5, -.20), (7, -.25), (14, -.25)]
SINCE = '2014-01-01'


def lows(d, p, win=WIN, drop=DROP, since=SINCE):
    """每次急跌的低點；最後一個可能還沒滿 W 天"""
    out, i, n = [], win, len(p)
    while i < n:
        if d[i] < since or p[i] / p[i - win] - 1 > drop: i += 1; continue
        j = i
        while True:
            k = min(range(j, min(n, j + W + 1)), key=lambda q: p[q])
            if k == j: break
            j = k
        out.append(j); i = j + W + 1
    return out


def after(p, i):
    """低點 i 之後：區間、哪天往哪邊突破、之後 90 天怎麼走。full＝看得到完整結果"""
    n = len(p); seg = p[i:i + W + 1]; hi, lo = max(seg), min(seg)
    b = next((j for j in range(i + W + 1, min(n, i + W + 1 + H)) if p[j] > hi or p[j] < lo), None)
    r = dict(hi=hi, lo=lo, day=n - 1 - i, b=None if b is None else b - i, up=None if b is None else p[b] > hi, full=b is not None and b + H < n)
    if b is not None:
        w = p[b:b + H + 1]
        r.update(fail=bool(r['up'] and min(w) < lo), r90=p[b + H] / p[b] - 1 if r['full'] else None)
    r['newlow'] = min(p[i + 1:i + H + 1], default=p[i]) < p[i]
    return r


def _line(p, i):
    out = []
    for k in range(0, min(SPAN, len(p) - 1 - i) + 1, 2):
        out.append([k, round(p[i + k] / p[i], 4)])
        if out[-1][1] > CAP: break
    return out


def summ(rs):
    f = [r for r in rs if r['full']]; u = [r for r in f if r['up']]
    return dict(n=len(f), up=len(u), fail=sum(r['fail'] for r in u), down=len(f) - len(u), newlow=sum(r['newlow'] for r in f),
                r90=round(st.median(r['r90'] for r in u) * 100, 1) if u else None, brk=round(st.median(r['b'] for r in f), 1) if f else None)


def build(px, since=SINCE):
    d = sorted(px); p = [px[x] for x in d]; n = len(p); I = lows(d, p, since=since); A = [(i, after(p, i)) for i in I]
    eps = [dict(low=d[i], px=round(p[i]), hi=round(a['hi']), b=a['b'], up=a['up'], fail=a.get('fail'), newlow=a['newlow'], r90=None if a.get('r90') is None else round(a['r90'] * 100, 1),
                rows=_line(p, i)) for i, a in A if a['full']]
    F = [i for i, a in A if a['full']]; md = [[k, round(st.median(p[i + k] / p[i] for i in F), 4)] for k in range(0, SPAN + 1, 2) if F and F[-1] + k < n]
    now = None
    if A and not A[-1][1]['full']:   # 最近一次還沒看完結果
        i, a = A[-1]
        now = dict(low=d[i], day=a['day'], lo=round(a['lo']), hi=round(a['hi']), v=round(p[-1]), b=a['b'], up=a['up'], fail=a.get('fail'), forming=a['day'] < W,
                   st='forming' if a['day'] < W else 'in' if a['b'] is None else 'back' if a.get('fail') else 'up' if a['up'] else 'down',
                   rows=[[k, round(p[i + k] / p[i], 4)] for k in range(0, min(SPAN, a['day']) + 1)])
    base = summ([after(p, i) for i in range(n - W) if d[i] >= since])   # 任一天起算的 16 天區間，拿來對照
    q90 = [p[i + H] / p[i] - 1 for i in range(n - H) if d[i] >= since]; base['any90'] = round(st.median(q90) * 100, 1) if q90 else None   # 隨便挑一天，90 天後的漲跌中位數
    alt = [dict(win=w, drop=round(q * 100), **summ([after(p, i) for i in lows(d, p, w, q, since)])) for w, q in ALT]
    return dict(date=d[-1], since=since[:4], win=WIN, drop=round(DROP * 100), w=W, h=H, sum=summ([a for _, a in A]), base=base, alt=alt, eps=eps, med=md, now=now,
                note='急跌＝7 天跌 20% 以上；區間＝低點起 16 天的收盤高低；全部用收盤價；只作讀值')
