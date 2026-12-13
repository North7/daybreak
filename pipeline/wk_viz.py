# -*- coding: utf-8 -*-
"""週線三張（2026-12-13 回覆 session 轉來的點子，chart-ideas.md 第 5＋19、12、25 則；使用者：「開始做」）。只用統一收盤 PXC，不打新的 API。

週線收盤＝每週日（UTC）的日收盤；週一到週日一根。這一週還沒收時，用最新一天當「目前」，不算進連漲連跌。
wkst  週 K 連漲連跌：收盤比上週低算一週收黑（週 K 開盤就是上週收盤）。目前連幾週、本週要收在哪才斷（上週收盤）、
      2011 年起連跌 6 週以上那幾段斷掉之後 4 週、12 週的漲跌和 12 週內最深再跌（固定規則、全部列出）。
wma   週線 50／200 均線：兩條的距離（%）、歷次交叉、照現價不動要幾週交叉。200 週要 4 年資料，2014 年起才有。
yrs   逐年表：每年漲跌（上一年最後一天收盤到今年最後一天）、年內最深回撤（從年初以來的最高收盤往下）、減半後第幾年（減半那年算第 0 年）。"""
import datetime as dt

HALV = ['2012-11-28', '2016-07-09', '2020-05-11', '2024-04-20']
dn = lambda d: (dt.date.fromisoformat(d) - dt.date(1970, 1, 1)).days
R1 = lambda v: round(v, 1) if v is not None else None


def _weeks(pxc, last):
    D = sorted(d for d in pxc if d <= last and pxc[d])
    W = [(d, pxc[d]) for d in D if dt.date.fromisoformat(d).weekday() == 6]
    return D, W


def streak(pxc, last, MIN=6):
    D, W = _weeks(pxc, last)
    if len(W) < 300: raise RuntimeError('週線只有 %d 根' % len(W))
    c = [w[1] for w in W]
    sg = [0] + [1 if c[i] > c[i - 1] else -1 if c[i] < c[i - 1] else 0 for i in range(1, len(c))]
    run = [0] * len(c)
    for i in range(1, len(c)): run[i] = (run[i - 1] + sg[i]) if sg[i] and (run[i - 1] * sg[i] > 0) else sg[i]
    eps = []   # 連跌 ≥ MIN 週的那幾段
    i = 1
    while i < len(c):
        if run[i] == -1:
            j = i
            while j + 1 < len(c) and run[j + 1] < 0: j += 1
            n = -run[j]
            if n >= MIN and W[i][0] >= '2011-01-01':
                b = j + 1; e = dict(a=W[i][0], z=W[j][0], n=n, dd=R1((c[j] / c[i - 1] - 1) * 100), brk=W[b][0] if b < len(c) else None)
                if b < len(c):
                    e['brk_px'] = round(c[b]); e['f4'] = R1((c[b + 4] / c[b] - 1) * 100) if b + 4 < len(c) else None
                    e['f12'] = R1((c[b + 12] / c[b] - 1) * 100) if b + 12 < len(c) else None
                    e['lo12'] = R1((min(c[b:b + 13]) / c[b] - 1) * 100) if b + 12 < len(c) else None
                eps.append(e)
            i = j + 1
        else: i += 1
    cur = run[-1]; lastw = W[-1][0]; now_d = D[-1]
    open_ = now_d > lastw   # 這一週還沒收
    longest = max((e['n'] for e in eps), default=0)
    rows = [[dn(W[k][0]), round(c[k]), run[k]] for k in range(len(c)) if W[k][0] >= '2012-01-01']
    if open_: rows.append([dn(now_d), round(pxc[now_d]), None])
    f12 = [e['f12'] for e in eps if e.get('f12') is not None]
    return dict(date=now_d, week=lastw, run=cur, open=open_, now=round(pxc[now_d]), brk=round(c[-1]), wk_chg=R1((pxc[now_d] / c[-1] - 1) * 100) if open_ else None,
                eps=eps, longest=longest, n_long=sum(1 for e in eps if e['n'] == longest), lower12=sum(1 for v in f12 if v < 0), n12=len(f12), rows=rows, min=MIN,
                note='週線收盤＝週日（UTC）的日收盤；收盤比上週低＝收黑；連跌 %d 週以上那幾段斷掉（第一根收紅）之後 4、12 週的漲跌、12 週內最深再跌；只作讀值' % MIN)


def wma(pxc, last):
    D, W = _weeks(pxc, last)
    c = [w[1] for w in W]
    sm = lambda n, i: sum(c[i - n + 1:i + 1]) / n if i >= n - 1 else None
    S = [(W[i][0], c[i], sm(50, i), sm(200, i), i) for i in range(len(c)) if i >= 199]
    if len(S) < 200: raise RuntimeError('200 週均線只有 %d 點' % len(S))
    cx, prev = [], None
    for d, p, a, b, i in S:
        s = a > b
        if prev is not None and s != prev:
            lo = min(c[i:i + 53]) if i + 52 < len(c) else None
            cx.append(dict(d=d, kind='gold' if s else 'death', px=round(p), f13=R1((c[i + 13] / c[i] - 1) * 100) if i + 13 < len(c) else None,
                           f52=R1((c[i + 52] / c[i] - 1) * 100) if i + 52 < len(c) else None, lo52=R1((lo / c[i] - 1) * 100) if lo else None))
        prev = s
    d, p, a, b, _ = S[-1]; gap = (a / b - 1) * 100
    cc = c[:]; wk = None   # 照最新週收盤不動，再過幾週交叉
    for k in range(1, 105):
        cc.append(c[-1]); a2 = sum(cc[-50:]) / 50; b2 = sum(cc[-200:]) / 200
        if (a2 > b2) != (a > b): wk = k; break
    rows = [[dn(x[0]), round(x[1]), round(x[2]), round(x[3]), R1((x[2] / x[3] - 1) * 100)] for x in S]
    return dict(date=d, px=round(p), ma50=round(a), ma200=round(b), gap=R1(gap), above=a > b, wk=wk, cx=cx, since=S[0][0], gap4=R1((S[-5][2] / S[-5][3] - 1) * 100), rows=rows,
                note='週線收盤（週日 UTC）的 50 週、200 週簡單平均；距離＝50 週 ÷ 200 週 − 1；「幾週交叉」假設之後每週都收在最新週收盤；只作讀值')


def years(pxc, last):
    D = sorted(d for d in pxc if d <= last and pxc[d]); out = []
    for y in range(2011, int(last[:4]) + 1):
        ds = [d for d in D if d[:4] == str(y)]; pv = [d for d in D if d[:4] == str(y - 1)]
        if not ds: continue
        st = pxc[pv[-1]] if pv else pxc[ds[0]]; hi = st; mdd = 0; hd = ld = ds[0]; pk = ds[0]
        for d in ds:
            if pxc[d] > hi: hi, pk = pxc[d], d
            if pxc[d] / hi - 1 < mdd: mdd, hd, ld = pxc[d] / hi - 1, pk, d
        hy = max((int(h[:4]) for h in HALV if int(h[:4]) <= y), default=None)
        out.append(dict(y=y, ret=R1((pxc[ds[-1]] / st - 1) * 100), dd=R1(mdd * 100), hi=hd, lo=ld, n=(y - hy) if hy else None, open=ds[-1] < '%d-12-31' % y))
    if len(out) < 10: raise RuntimeError('只有 %d 年' % len(out))
    return dict(date=D[-1], years=out, note='每年漲跌＝上一年最後一天收盤到今年最後一天；年內最深回撤＝年初以來最高收盤往下跌最多的一段；減半那年算第 0 年；只是日曆切法，只作讀值')
