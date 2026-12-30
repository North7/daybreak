"""BTC 對那斯達克 100：跟漲少、跟跌多（2026-11-25 使用者要求，Glassnode 週報〈The Canary in the Coal Mine〉那張 Bitcoin Falls More Than Stocks and Rises Less）。

近 60 個美股交易日：
  跟漲＝那斯達克 100 上漲的日子，BTC 平均漲幅 ÷ 那斯達克平均漲幅（< 1 代表漲得比它少）
  跟跌＝那斯達克 100 下跌的日子，BTC 平均跌幅 ÷ 那斯達克平均跌幅（> 1 代表跌得比它多）
兩個同時成立就是「跟漲少、跟跌多」。進入這個狀態的日子（離上一次進入 45 天內的不另算一段）之後 60 天的 BTC 漲跌做回測，
和任意一天之後 60 天對照。BTC 用網站的日收盤（UTC），美股用紐約收盤，兩者差約 3 小時。只作讀值。
"""
import datetime as dt
import statistics as st

W, FWD, GAP, FROM = 60, 60, 45, '2013-01-01'
dn = lambda d: (dt.date.fromisoformat(d) - dt.date(1970, 1, 1)).days


def build(pxc, ndx, last, step=4):
    days = sorted(pxc); P = lambda d: pxc[d]
    D = sorted(d for d in ndx if d in pxc and d <= last)
    R = [(D[i], pxc[D[i]] / pxc[D[i - 1]] - 1, ndx[D[i]] / ndx[D[i - 1]] - 1) for i in range(1, len(D))]
    cap = []
    for i in range(W - 1, len(R)):
        w = R[i - W + 1:i + 1]; up = [x for x in w if x[2] > 0]; dw = [x for x in w if x[2] < 0]
        if not up or not dw: continue
        uc = st.mean(x[1] for x in up) / st.mean(x[2] for x in up); dc = st.mean(x[1] for x in dw) / st.mean(x[2] for x in dw)
        cap.append((R[i][0], uc, dc, uc < 1 and dc > 1))
    cap = [c for c in cap if c[0] >= FROM]
    if len(cap) < 500: return None
    ix = {d: i for i, d in enumerate(days)}

    def fwd(d):   # 之後 60 個日曆天的 BTC 漲跌（%）；還沒走完回 None
        t = (dt.date.fromisoformat(d) + dt.timedelta(FWD)).isoformat()
        return round((pxc[t] / pxc[d] - 1) * 100, 1) if t in pxc and t <= last else None

    eps, spans, prev, cur = [], [], False, None
    for d, uc, dc, on in cap:
        if on and not prev:
            if not eps or dn(d) - dn(eps[-1]['start']) > GAP: eps.append(dict(start=d, px=round(P(d)), r60=fwd(d)))
            if cur and dn(d) - dn(cur[1]) <= 15: cur[1] = d   # 中間只斷幾天的接成同一段塗色
            else:
                if cur: spans.append(cur)
                cur = [d, d]
        elif on: cur[1] = d
        prev = on
    if cur: spans.append(cur)
    done = [e['r60'] for e in eps if e['r60'] is not None]
    base = [(pxc[(dt.date.fromisoformat(d) + dt.timedelta(FWD)).isoformat()] / pxc[d] - 1) * 100 for d in days
            if cap[0][0] <= d and (dt.date.fromisoformat(d) + dt.timedelta(FWD)).isoformat() in pxc]
    start = {e['start']: e['r60'] for e in eps}; rows = []
    for k, (d, uc, dc, on) in enumerate(cap):
        if k % step and d not in start and k != len(cap) - 1: continue
        rows.append([dn(d), round(P(d)), round(uc * 100, 1), round(dc * 100, 1), start.get(d)])
    d1, uc, dc, on = cap[-1]
    since = None
    if on:
        for c in reversed(cap):
            if not c[3]: break
            since = c[0]
    return dict(date=d1, uc=round(uc * 100, 1), dc=round(dc * 100, 1), on=on, since=since, eps=eps,
                spans=[[dn(a), dn(b)] for a, b in spans], rows=rows,
                back=dict(n=len(done), lower=sum(v < 0 for v in done), med=round(st.median(done), 1) if done else None),
                base=dict(n=len(base), lower=round(sum(v < 0 for v in base) / len(base) * 100), med=round(st.median(base), 1)),
                note='近 60 個美股交易日：那斯達克 100 漲的日子 BTC 平均漲幅 ÷ 那斯達克平均漲幅（跟漲）、跌的日子同樣算（跟跌）；跟漲 < 100% 且跟跌 > 100% 為「跟漲少、跟跌多」；'
                     '相隔 45 天內再進入不另算一段；之後 60 個日曆天的 BTC 漲跌；BTC 用 UTC 日收盤、美股紐約收盤；那斯達克 100 來自 FRED（常晚幾天）；只作讀值')


# ── 漲跌 Beta 差（2026-12-30 使用者看了一則貼文後說「加這個檢視」）──
# 近 120 個美股交易日，那斯達克 100 上漲的日子和下跌的日子各做一次過原點的迴歸：Beta＝Σ(BTC 漲跌 × 那斯達克漲跌) ÷ Σ(那斯達克漲跌²)。
# 差＝上漲 Beta − 下跌 Beta：低於 0 是跌的時候跟得比較多（紅），高於 0 是漲的時候跟得比較多（綠）。貼文用「下跌 − 上漲」、紅柱朝上；
# 網站一律低於 0 是弱的那邊，所以正負號相反。和上面的「跟漲少、跟跌多」問同一件事，不另外給看法、不多算一票。
# 回測「由紅翻綠」：之前連續 40 個交易日以上是紅的，翻綠後連 5 個交易日沒有回去才算，從第 5 天的收盤起算。
BW, BFROM, BRUN, BHOLD = 120, '2014-05-01', 40, 5   # 2014 年 5 月前的視窗還含 2013 年底那段暴漲，差到 +6，會把後面全部壓扁


def beta(pxc, ndx, last, step=2):
    D = sorted(d for d in ndx if d in pxc and d <= last)
    R = [(D[i], pxc[D[i]] / pxc[D[i - 1]] - 1, ndx[D[i]] / ndx[D[i - 1]] - 1) for i in range(1, len(D))]
    S = []; a = [0.0, 0.0]; b = [0.0, 0.0]   # [下跌, 上漲] 的 Σxy、Σx²，視窗往前滾
    for i, (d, y, x) in enumerate(R):
        if x: a[x > 0] += x * y; b[x > 0] += x * x
        if i >= BW:
            _, y0, x0 = R[i - BW]
            if x0: a[x0 > 0] -= x0 * y0; b[x0 > 0] -= x0 * x0
        if i >= BW - 1 and d >= BFROM and min(b) > 1e-9:
            u, w = a[1] / b[1], a[0] / b[0]; S.append((d, u, w, u - w, pxc[d] / pxc[R[i - BW + 1][0]] - 1))
    if len(S) < 500: return None

    def fwd(d, h):
        t = (dt.date.fromisoformat(d) + dt.timedelta(h)).isoformat()
        return (pxc[t] / pxc[d] - 1) * 100 if t in pxc and t <= last else None

    turns, run = [], 0
    for i, s in enumerate(S):
        if s[3] < 0: run += 1; continue
        if i + BHOLD > len(S): break   # 還沒站滿 5 天，先不算
        if all(q[3] >= 0 for q in S[i:i + BHOLD]):
            if run >= BRUN:
                d = S[i + BHOLD - 1][0]; turns.append(dict(d=d, px=round(pxc[d]), r90=fwd(d, 90), r180=fwd(d, 180)))
            run = 0
    def tally(v): return dict(n=len(v), up=sum(x > 0 for x in v), med=round(st.median(v), 1)) if v else None
    bt = {}
    for h, k in ((90, 'r90'), (180, 'r180')):
        w = [x for x in (fwd(s[0], h) for s in S) if x is not None]
        bt[k] = dict(tally([t[k] for t in turns if t[k] is not None]) or dict(n=0, up=0, med=None), any=round(100 * sum(x > 0 for x in w) / len(w)))
    for t in turns:
        for k in ('r90', 'r180'): t[k] = None if t[k] is None else round(t[k], 1)
    g, m = [s[3] for s in S], [s[4] for s in S]; mg, mm = st.mean(g), st.mean(m)
    r = sum((x - mg) * (y - mm) for x, y in zip(g, m)) / (sum((x - mg) ** 2 for x in g) * sum((y - mm) ** 2 for y in m)) ** .5
    s1 = S[-1]; since = s1[0]
    for s in reversed(S):
        if (s[3] < 0) != (s1[3] < 0): break
        since = s[0]
    rows = [[dn(s[0]), round(pxc[s[0]]), round(s[1], 3), round(s[2], 3), round(s[3], 3)] for s in S[::-1][::step][::-1]]
    return dict(date=s1[0], up=round(s1[1], 2), dn=round(s1[2], 2), gap=round(s1[3], 2), gap20=round(S[-21][3], 2), since=since, own=round(s1[4] * 100, 1),
                corr=round(r, 2), turns=turns, bt=bt, y0=S[0][0][:4], rows=rows,
                note='近 120 個美股交易日，那斯達克 100 漲、跌的日子各做過原點迴歸的 Beta；差＝上漲 − 下跌；corr＝和 BTC 自己近 120 個交易日漲跌的相關；只作讀值')
