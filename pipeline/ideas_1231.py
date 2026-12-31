# -*- coding: utf-8 -*-
"""2026-12-31 運營 chart-ideas.md 12/20–12/31 那批（使用者：「處理」）的資料端。頁面端在 next/ideas1231.py。
每個函式各自失敗不擋別的（collect.py 逐一 try；build.py 沿用上一份最多 4 天）。除了 wkbuy 照機率給看法，其他只作讀值。
  cumloss   每一輪從最高收盤起累計的已實現虧損 ÷ 那天的市值（Bitview），扣掉疑似搬錢包的批次
  etfyear   現貨 ETF 每個曆年從 1/1 起的累計淨流量；ETF 各檔的平均成本；最新一天有幾檔已經回報
  fedten    聯準會持有的短債、中長債、房貸債券，各自一年變化（FRED WSHOBL、WSHONBNL、WSHOMCB），只買短債的期間之後 BTC 怎麼走
  wkbuy     近四年每週買一次，現在有多少比例在賠；賠的比例高的時候，之後漲的比例
  costgap   短期持有者成本比長期持有者成本高多少，對齊歷次最高收盤
  tierdeep  收盤低於三層大戶成本裡最低的那層：歷次多久、多深
  ethbtc    ETH／BTC 匯率和 128 週均線（Kraken 週線）、BTC 市值占比（CoinMarketCap）
  runes     每天交易筆數裡有多少是符文（Bitview）
  worst     BTC 跌最慘的 10% 週，其他資產同一週怎麼走（Yahoo）
  season    每個月的平均、中位數、拿掉最好兩年後的平均；耶誕到元旦、開年第一週
  sats      Strategy 每股含幣量（稀釋後，Strategy 自己公布）
  sthz      短期持有者 MVRV 對自己近四年的 Z 分數
  opt       選擇權：四個期限的 25Δ 風險逆轉、各到期日名目和價內金額、IBIT 選擇權未平倉（OCC）
"""
import datetime as dt, json, math, os, re, statistics as st, subprocess, time

D0 = dt.date(1970, 1, 1)
dn = lambda d: (dt.date.fromisoformat(d) - D0).days
A = lambda d, k: (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()
rd = lambda v, n=0: None if v is None else round(v, n) if n else round(v)


def _curl(url):
    r = subprocess.run(['curl', '-sS', '--compressed', '--max-time', '60', '-A', 'daybreak-reader', url], capture_output=True, text=True)
    if r.returncode or not r.stdout: raise RuntimeError('%s：%s' % (url.split('?')[0], (r.stderr or '沒有內容').strip()[:80]))
    return r.stdout


def _json(url):
    s = _curl(url)
    try: return json.loads(s)
    except ValueError: raise RuntimeError('%s 沒有回 JSON：%s' % (url.split('?')[0], s[:60]))


def _fw(px, d, h):
    a, b = px.get(d), px.get(A(d, h)); return (b / a - 1) * 100 if a and b else None


def _stat(px, ds, h):
    v = [x for x in (_fw(px, d, h) for d in ds) if x is not None]
    return dict(n=len(v), up=round(100 * sum(x > 0 for x in v) / len(v)), med=round(st.median(v), 1), lo=round(min(v), 1)) if v else None


def _runs(ds, gap):   # 日期清單 → 連續段（中間隔 gap 天以內算同一段）
    o = []
    for d in sorted(ds):
        if o and dn(d) - dn(o[-1][-1]) <= gap: o[-1].append(d)
        else: o.append([d])
    return o


def cumloss(BV, px, last, tops, moves=None, span=520):
    ex = {m['date']: m['ex_m'] * 1e6 for m in moves or [] if m.get('ex_m') is not None}
    C = {}
    for t, _ in tops:
        i = next((k for k in range(-3, 4) if BV['rloss'].get(A(t, k)) is not None and BV['sths'].get(A(t, k))), None)
        if i is None or t not in px: continue
        mc = px[t] * (BV['sths'][A(t, i)] + BV['lths'][A(t, i)]); s = raw = 0; rows = []
        nxt = next((u for u, _ in tops if u > t), None); end = min(A(t, span), last, nxt or last)
        d = t
        while d <= end:
            v = BV['rloss'].get(d) or 0; raw += v; s += min(v, ex.get(d, v)); rows.append([dn(d) - dn(t), round(s / mc * 100, 2)]); d = A(d, 1)
        seg = [q for q in px if t < q <= (end if nxt is None else A(t, span))]; low = min(seg, key=px.get)
        k = dn(low) - dn(t)
        C[t] = dict(top=t, now=nxt is None, mcap=round(mc / 1e9, 1), usd=round(s / 1e9, 1), raw=round(raw / 1e9, 1), low=low, low_day=k, low_v=rows[k][1] if k < len(rows) else None,
                    low_usd=round(rows[k][1] / 100 * mc / 1e9, 1) if k < len(rows) else None, v=rows[-1][1], day=rows[-1][0], rows=[r for r in rows if r[0] % 5 == 0 or r is rows[-1]])
    c = list(C.values())
    if len(c) < 4 or not c[-1]['now']: raise RuntimeError('歷輪只有 %d 段' % len(c))
    return dict(date=last, cycles=c, ex_n=sum(1 for d in ex if d >= c[-1]['top']))


def etfyear(px, last):
    import etf_src
    F, S = etf_src.fetch(); Y = {}
    for d in sorted(F):
        if d > last: continue
        y = Y.setdefault(d[:4], [[], 0]); y[1] += sum(F[d].values()); y[0].append([dt.date.fromisoformat(d).timetuple().tm_yday, round(y[1] / 1e9, 2)])
    d1 = max(d for d in F if d <= last); day = {d: sum(f.values()) for d, f in F.items() if d <= last}; top = max(day, key=day.get)
    fu = []
    for k in S:
        if 'GBTC' in k.upper(): continue
        cu = cb = 0
        for d in sorted(F):
            p = px.get(d); v = F[d].get(k)
            if d > last or not p or not v: continue
            if v >= 0: cu += v; cb += v / p
            elif cb > 0: a = cu / cb; q = min(cb, -v / p); cb -= q; cu -= q * a
        if cb > 500: fu.append(dict(k=k, cost=round(cu / cb), held=round(cb), gap=round((px[last] / (cu / cb) - 1) * 100, 1)))
    fu.sort(key=lambda f: -f['held'])
    pt = getattr(etf_src, 'PART', {}); pd_ = max((d for d in pt if d1 < d <= last), default=None)
    return dict(date=d1, years=[dict(y=y, v=round(v[1] / 1e9, 2), n=len(v[0]), rows=v[0]) for y, v in sorted(Y.items())], best=[top, round(day[top] / 1e9, 2)], funds=fu, px=round(px[last]),
                part=dict(d=pd_, **pt[pd_]) if pd_ else None, nf=len(S))


def fedten(px, last, fred):
    """fred(序列代號) → [(日期, 百萬美元)]，走管線共用的抓法（fredsrc.py）"""
    B, N, M = ({d: v / 1e3 for d, v in fred(s)} for s in ('WSHOBL', 'WSHONBNL', 'WSHOMCB'))
    D = [d for d in sorted(N) if '2011-01-01' <= d <= last and all(A(d, -364) in s and d in s for s in (B, N, M))]
    y = {d: [s[d] - s[A(d, -364)] for s in (B, N, M)] for d in D}; P = lambda d: px.get(d)
    only = [d for d in D if d >= '2013-01-01' and y[d][0] > 0 and y[d][1] + y[d][2] <= 0]; al = [d for d in D if d >= '2013-01-01']
    d1 = D[-1]; q = y[d1]
    return dict(date=d1, bills=round(q[0]), notes=round(q[1]), mbs=round(q[2]), hold=[round(s[d1]) for s in (B, N, M)], on=d1 in only,
                segs=[[r[0], r[-1]] for r in _runs(only, 28)], n=len(only), r180=_stat(px, only, 180), b180=_stat(px, al, 180), r365=_stat(px, only, 365), b365=_stat(px, al, 365),
                rows=[[dn(d), rd(P(d)), round(y[d][0]), round(y[d][1]), round(y[d][2])] for d in D if P(d) and d >= '2012-01-01'])


def wkbuy(px, last, win=208, line=45):
    D = [d for d in sorted(px) if '2011-01-01' <= d <= last]; V = [px[d] for d in D]; n = len(D); sh, ct = {}, {}
    for i in range(n):
        if D[i] < '2015-01-01': continue
        s = [V[j] for j in range(i - 7, max(i - 7 * win - 1, -1), -7)]
        sh[D[i]] = 100 * sum(x > V[i] for x in s) / len(s); ct[D[i]] = len(s) / sum(1 / x for x in s)
    hi = [d for d in sh if sh[d] >= line]; R = _runs(hi, 30); al = list(sh)
    yr = {}
    for d in sh: yr[d[:4]] = max(yr.get(d[:4], (0, d)), (round(sh[d], 1), d))
    f21 = [px[d] for d in D if d >= '2021-01-01' and dt.date.fromisoformat(d).weekday() == 6]
    keep = {R_[0] for R_ in R} | {v[1] for v in yr.values()} | {last}
    return dict(date=last, v=round(sh[last], 1), cost=round(ct[last]), gap=round((px[last] / ct[last] - 1) * 100, 1), line=line, on=sh[last] >= line, win=win,
                segs=[dict(a=r[0], b=r[-1], hi=round(max(sh[q] for q in r)), r90=rd(_fw(px, r[0], 90), 1), r365=rd(_fw(px, r[0], 365), 1)) for r in R],
                r90=_stat(px, hi, 90), b90=_stat(px, al, 90), r365=_stat(px, hi, 365), b365=_stat(px, al, 365), peak=max(yr.values()), prev=max(v for y, v in yr.items() if y < '2026'),
                y21=dict(n=len(f21), sh=round(100 * sum(x > px[last] for x in f21) / len(f21)), cost=round(len(f21) / sum(1 / x for x in f21))),
                rows=[[dn(d), rd(px[d], 0 if px[d] > 1000 else 1), round(sh[d], 1), round(ct[d])] for i, d in enumerate(sorted(sh)) if (dn(last) - dn(d)) % 4 == 0 or d in keep or dn(last) - dn(d) < 120])


def costgap(BV, px, last, tops, span=520):
    g = {d: (BV['sth'][d] / BV['lth'][d] - 1) * 100 for d in BV['sth'] if BV['sth'].get(d) and BV['lth'].get(d) and d <= last}; C = []
    for i, (t, _) in enumerate(tops):
        nxt = tops[i + 1][0] if i + 1 < len(tops) else None; end = min(A(t, span), last, nxt or last)
        ds = [d for d in sorted(g) if t <= d <= end]
        if len(ds) < 100: continue
        low = min((d for d in ds if d in px), key=px.get)
        fst = lambda f: next((dict(d=d, day=dn(d) - dn(t), px=round(px[d]) if d in px else None) for d in ds if f(g[d])), None)
        C.append(dict(top=t, now=nxt is None, day=dn(ds[-1]) - dn(t), v=round(g[ds[-1]], 1), low=low, low_day=dn(low) - dn(t), low_v=round(g[low], 1), u20=fst(lambda v: v < 20), neg=fst(lambda v: v < 0),
                      rows=[[dn(d) - dn(t), round(g[d], 1)] for d in ds if (dn(d) - dn(t)) % 4 == 0 or d == ds[-1]]))
    if len(C) < 3 or not C[-1]['now']: raise RuntimeError('成本差只有 %d 輪' % len(C))
    b30 = A(last, -30)
    return dict(date=last, cycles=C, sth=round(BV['sth'][last]), lth=round(BV['lth'][last]), usd=round(BV['sth'][last] - BV['lth'][last]), d30=[round(BV['sth'][last] - BV['sth'][b30]), round(BV['lth'][last] - BV['lth'][b30])] if BV['sth'].get(b30) and BV['lth'].get(b30) else None)


def tierdeep(rows, last, gap=21):
    R = [r for r in rows if None not in r[1:5] and r[1]]; E = []
    for r in R:
        if r[1] >= min(r[2:5]): continue
        if E and r[0] - E[-1][-1][0] <= gap: E[-1].append(r)
        else: E.append([r])
    av = lambda r: (r[1] / (sum(r[2:5]) / 3) - 1) * 100; ymd = lambda n: (D0 + dt.timedelta(days=n)).isoformat(); o = []
    for e in E:
        a = e[0][0]; z = [r for r in R if a <= r[0] <= e[-1][0]]; w = min(z, key=av)
        o.append(dict(a=ymd(a), b=ymd(e[-1][0]), days=e[-1][0] - a + 1, deep=round(av(w), 1), deep_d=ymd(w[0]), deep_day=w[0] - a, now=dn(last) - e[-1][0] <= gap,
                      rows=[[r[0] - a, round(av(r), 1)] for r in R if a <= r[0] <= e[-1][0] + 60]))
    o = [e for e in o if e['days'] >= 10]
    if not o: raise RuntimeError('沒有低於最低那層的期間')
    cur = R[-1]
    return dict(date=ymd(cur[0]), eps=o, v=round(av(cur), 1), low=round(min(cur[2:5])), under=cur[1] < min(cur[2:5]))


def ethbtc(px, last):
    r = _json('https://api.kraken.com/0/public/OHLC?pair=ETHXBT&interval=10080')['result']; k = next(x for x in r if x != 'last')
    W = [(A('1970-01-01', int(x[0]) // 86400 + 6), float(x[4])) for x in r[k]]; W = [w for w in W if w[0] <= last]
    if len(W) < 400: raise RuntimeError('ETH／BTC 週線只有 %d 筆' % len(W))
    M = {W[i][0]: sum(x[1] for x in W[i - 127:i + 1]) / 128 for i in range(127, len(W))}; v = dict(W)
    up = [d for d in M if v[d] > M[d]]; dnw = [d for d in M if v[d] <= M[d]]; ds = sorted(M)
    cx = [dict(d=b, up=v[b] > M[b]) for a, b in zip(ds, ds[1:]) if (v[a] > M[a]) != (v[b] > M[b])]
    day = {A('1970-01-01', int(x[0]) // 86400): float(x[4]) for x in (lambda q: q[next(z for z in q if z != 'last')])(_json('https://api.kraken.com/0/public/OHLC?pair=ETHXBT&interval=1440')['result'])}
    now, b30 = day.get(last), day.get(A(last, -30)); btc30 = _fw(px, A(last, -30), 30)
    out = dict(date=last, v=round(now or W[-1][1], 5), wk=[W[-1][0], round(W[-1][1], 5)], ma=round(M[W[-1][0]], 5), above=v[ds[-1]] > M[ds[-1]], cx=cx, btc30=rd(btc30, 1), eth30=rd(((1 + btc30 / 100) * now / b30 - 1) * 100, 1) if now and b30 and btc30 is not None else None,
               up90=_stat(px, up, 90), dn90=_stat(px, dnw, 90), rows=[[dn(d), rd(px.get(d)), round(x, 5), round(M[d], 5) if d in M else None] for d, x in W if d in px])
    Q = {}
    for a, b in ((1420070400, 1577836800), (1577836800, 1735689600), (1735689600, int(time.time()))):   # 一次最多 2,200 筆
        for q in _json('https://api.coinmarketcap.com/data-api/v3/global-metrics/quotes/historical?format=chart&interval=1d&timeStart=%d&timeEnd=%d' % (a, b))['data']['quotes']: Q.update({q['timestamp'][:10]: q['btcDominance']} if q['btcDominance'] > 20 else {})   # 來源偶爾有一天是 0
        time.sleep(.5)
    ds = [d for d in sorted(Q) if d <= last]; near = lambda d: Q[min(ds, key=lambda x: abs(dn(x) - dn(d)))]
    out['dom'] = dict(date=ds[-1], v=round(Q[ds[-1]], 1), d30=round(near(A(ds[-1], -30)), 1), lows=[[d, round(near(d), 1)] for d in ('2015-01-14', '2018-12-15', '2022-11-21')], rows=[[dn(d), rd(px.get(d)), round(Q[d], 1)] for d in ds if (dn(ds[-1]) - dn(d)) % 4 == 0 and d in px])
    return out


def _bv(s, a):
    j = _json('https://bitview.space/api/series/%s/day1?start=%d' % (s, dn(a) - dn('2009-01-01'))); return {A('2009-01-01', j['start'] + i): v for i, v in enumerate(j['data'])}


def runes(px, last):
    T, U = _bv('tx_count_sum_24h', '2024-01-01'), _bv('op_return_runes_tx_count', '2024-01-01')
    ds = [d for d in sorted(T) if d <= last and T[d] and U.get(d) is not None and d in px]
    if len(ds) < 300: raise RuntimeError('交易筆數只有 %d 天' % len(ds))
    m7 = lambda s, i: sum(s[d] for d in ds[max(0, i - 6):i + 1]) / len(ds[max(0, i - 6):i + 1]); top = max(ds, key=T.get); o = {d: T[d] - U[d] for d in ds}; otop = max(ds, key=o.get); i = len(ds) - 1
    return dict(date=ds[-1], tx=T[ds[-1]], ru=U[ds[-1]], sh=round(100 * U[ds[-1]] / T[ds[-1]]), tx7=round(m7(T, i)), oth7=round(m7(o, i)), oth7y=round(m7(o, i - 365)) if i >= 372 else None, top=[top, T[top], U[top]], otop=[otop, o[otop]],
                rows=[[dn(d), round(px[d]), round(m7(T, k)), round(m7(o, k)), round(m7(U, k))] for k, d in enumerate(ds) if k >= 6 and (i - k) % 2 == 0])


def worst(px, last, frac=.10):
    from ideas_1219 import yahoo
    N = [('ndx', '^NDX'), ('spx', '^GSPC'), ('gold', 'GC=F'), ('dxy', 'DX-Y.NYB'), ('eth', 'ETH-USD')]; S = {}
    for k, s in N:
        try: S[k] = yahoo(s, '2013-12-01')
        except Exception as e: print('worst', k, e)
    if 'ndx' not in S or len(S) < 3: raise RuntimeError('資產只抓到 %s' % list(S))
    def at(s, d): return next((s[A(d, -k)] for k in range(5) if s.get(A(d, -k))), None)
    fr = [d for d in sorted(px) if '2014-01-03' <= d <= last and dt.date.fromisoformat(d).weekday() == 4]; R = []
    for a, b in zip(fr, fr[1:]): R.append((b, (px[b] / px[a] - 1) * 100, {k: (at(s, b) / at(s, a) - 1) * 100 for k, s in S.items() if at(s, a) and at(s, b)}))
    Z = sorted(R, key=lambda r: r[1]); W = Z[:round(len(Z) * frac)]
    def g(rs, k):
        v = [r[2][k] for r in rs if k in r[2]]; return dict(n=len(v), med=round(st.median(v), 2), down=round(100 * sum(x < 0 for x in v) / len(v))) if len(v) >= 10 else None
    return dict(date=R[-1][0], n=len(W), all=len(R), th=round(W[-1][1], 1), med=round(st.median(r[1] for r in W), 1), since=R[0][0], this=round(R[-1][1], 1), hit=R[-1][1] <= W[-1][1], lastw=max(r[0] for r in W),
                y=sum(r[0] >= A(last, -365) for r in W), rows=[dict(k=k, w=g(W, k), a=g(R, k), r=g([r for r in W if r[0] >= '2020-01-01'], k)) for k in S])


def season(px, last):
    from collections import defaultdict
    ends = {}
    for d in sorted(px):
        if d <= last: ends[d[:7]] = px[d]
    M = defaultdict(list); ks = sorted(ends); y1 = last[:7]
    for a, b in zip(ks, ks[1:]):
        if b >= '2013-01' and (b < y1 or A(last, 1)[:7] != y1): M[int(b[5:])].append((b[:4], (ends[b] / ends[a] - 1) * 100))
    def s(v):
        w = sorted(x for _, x in v); b2 = sorted(v, key=lambda z: -z[1])[:2]
        return dict(n=len(w), mean=round(st.fmean(w), 1), med=round(st.median(w), 1), ex2=round(st.fmean(w[:-2]), 1), up=sum(x > 0 for x in w), best=[[y, round(x)] for y, x in b2])
    W = []
    for k, a, b, dy in (('xmas', '12-24', '01-02', 1), ('week1', '12-31', '01-07', 1)):
        v = [(str(y + dy), (px['%d-%s' % (y + dy, b)] / px['%d-%s' % (y, a)] - 1) * 100) for y in range(2012, 2060) if px.get('%d-%s' % (y, a)) and px.get('%d-%s' % (y + dy, b)) and '%d-%s' % (y + dy, b) <= last]
        W.append(dict(k=k, **s(v)))
    return dict(date=last, since='2013', months=[dict(m=m, **s(M[m])) for m in range(1, 13)], wins=W)


def sats(vals, px, last):   # ytd、hytd、shytd 是近一年（用「今年以來」一到一月就只剩幾天）
    R = [(v['date'][:10], v['satsPerShare'], v.get('btcHoldings')) for v in sorted(vals, key=lambda v: v['date']) if v.get('satsPerShare') and v['date'][:10] <= last]
    if len(R) < 500: raise RuntimeError('每股含幣量只有 %d 天' % len(R))
    d1, s1, h1 = R[-1]; y0 = [r for r in R if r[0] <= A(d1, -365)]; b = y0[-1] if y0 else R[0]; pk = max(R, key=lambda r: r[1])
    return dict(date=d1, v=round(s1), btc=round(h1), y0=[b[0], round(b[1]), round(b[2])], ytd=round((s1 / b[1] - 1) * 100, 1), hytd=round((h1 / b[2] - 1) * 100, 1), sh=round(h1 * 1e8 / s1 / 1e6, 1), shytd=round((h1 / s1) / (b[2] / b[1]) * 100 - 100, 1),
                pk=[pk[0], round(pk[1])], off=round((s1 / pk[1] - 1) * 100, 1), rows=[[dn(d), rd(px.get(d)), round(s), round((h or 0) / 1e3, 1)] for i, (d, s, h) in enumerate(R) if (len(R) - 1 - i) % 2 == 0])


def sthz(BV, px, last):
    D = [d for d in sorted(BV['sth']) if BV['sth'][d] and px.get(d) and d <= last]; m = [px[d] / BV['sth'][d] for d in D]; o = {}
    for w in (730, 1460): o[w] = {D[i]: (m[i] - st.fmean(m[i - w + 1:i + 1])) / st.pstdev(m[i - w + 1:i + 1]) for i in range(w, len(D)) if D[i] >= '2015-01-01' and ((len(D) - i) < 400 or i % 2 == 0)}
    z = o[1460]; lo = min(z, key=z.get); old = min((d for d in z if d < '2026-01-01'), key=z.get); l2 = min(o[730], key=o[730].get)
    return dict(date=last, v=round(z[last], 2), lo=[lo, round(z[lo], 2)], old=[old, round(z[old], 2)], lo2=[l2, round(o[730][l2], 2)])


# ── 選擇權 ──
MON = dict(zip('JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split(), range(1, 13)))
N = lambda x: .5 * (1 + math.erf(x / math.sqrt(2)))
TEN = (7, 30, 90, 180)


def _chain(res):
    E = {}
    for o in res:
        m = re.match(r'BTC-(\d+)([A-Z]{3})(\d+)-(\d+)-([CP])$', o['instrument_name'])
        if m: E.setdefault(dt.date(2000 + int(m[3]), MON[m[2]], int(m[1])).isoformat(), []).append((int(m[4]), m[5], (o.get('mark_iv') or 0) / 100, o.get('open_interest') or 0, o.get('underlying_price') or 0))
    return E


def rr_ten(res, now):
    """四個期限的 25Δ 風險逆轉（買權 − 賣權的隱含波動，百分點）：每個到期用自己的遠期價求 25Δ，再以總變異數內插到固定天數"""
    P = []
    for ex, q in sorted(_chain(res).items()):
        T = (dt.datetime.fromisoformat(ex + 'T08:00:00+00:00') - now).total_seconds() / 86400 / 365
        F = st.median([x[4] for x in q if x[4]] or [0])
        if T * 365 < 1 or not F or sum(x[3] for x in q) < 100: continue
        def at(cp, tgt):
            a = sorted((N((math.log(F / K) + .5 * s * s * T) / (s * math.sqrt(T))) - (cp == 'P'), s) for K, c, s, _, _ in q if c == cp and s > 0)
            for (d0, s0), (d1, s1) in zip(a, a[1:]):
                if (d0 - tgt) * (d1 - tgt) <= 0 and d1 != d0: return s0 + (s1 - s0) * (tgt - d0) / (d1 - d0)
        c, p = at('C', .25), at('P', -.25)
        if c and p: P.append((T * 365, c, p))
    o = {}
    for t in TEN:
        a = [x for x in P if x[0] <= t]; b = [x for x in P if x[0] >= t]
        if not a or not b: o[t] = None; continue
        x, y = a[-1], b[0]; w = 0 if y[0] == x[0] else (t - x[0]) / (y[0] - x[0])
        iv = lambda i: math.sqrt(max((x[i] ** 2 * x[0] + (y[i] ** 2 * y[0] - x[i] ** 2 * x[0]) * w) / t, 0)); o[t] = round((iv(1) - iv(2)) * 100, 2)
    return o


def itm(res, spot, last):
    """每個到期日：名目（未平倉顆數 × 現價）和照現價有價值的金額（價內金額）"""
    o = []
    for ex, q in sorted(_chain(res).items()):
        n = sum(x[3] for x in q); v = sum(x[3] * max(0, (spot - x[0]) if x[1] == 'C' else (x[0] - spot)) for x in q); z = sum(x[3] for x in q if (x[0] >= spot if x[1] == 'C' else x[0] <= spot))
        pv = sum(x[3] * max(0, x[0] - spot) for x in q if x[1] == 'P')
        if n >= 1000 and ex > last: o.append(dict(d=ex, usd=round(n * spot / 1e6), itm=round(v / 1e6), zero=round(100 * z / n), put=round(100 * pv / v) if v else None))
    return sorted(o, key=lambda e: -e['usd'])[:3]


def ibit_oi(last):
    """IBIT 選擇權未平倉（OCC 公開報表，全部交易所合計；一張 100 股 × 每股含幣量＝約當顆數）"""
    from new_1225 import PER
    c = p = n = 0
    for ln in _curl('https://marketdata.theocc.com/series-search?symbolType=U&symbol=IBIT').splitlines():
        f = [x.strip() for x in ln.split('\t') if x.strip()]
        if len(f) >= 9 and f[0] == 'IBIT' and f[7].isdigit() and f[8].isdigit(): c += int(f[7]); p += int(f[8]); n += 1
    if n < 200: raise RuntimeError('OCC 只有 %d 列' % n)
    k = 100 * PER(last); return dict(call=round(c * k), put=round(p * k), btc=round((c + p) * k))


def opt(res, now, spot, last, cache=None):
    F = cache or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coc_cache', 'opt_ten.json')
    try: H = json.load(open(F, encoding='utf-8'))
    except Exception: H = {}
    r = rr_ten(res, now); der = round(sum(o.get('open_interest') or 0 for o in res)); ib = err = None
    try: ib = ibit_oi(last)
    except Exception as e: err = str(e)
    import snapday
    if not snapday.keep(last in H, last): H[last] = dict(rr=[r[t] for t in TEN], der=der, ib=(ib or {}).get('btc'))   # 收盤後 3 小時以後的重跑不蓋掉收盤那筆
    json.dump(dict(sorted(H.items())), open(F, 'w', encoding='utf-8'), separators=(',', ':'))
    h = H[last]; ds = sorted(H)
    return dict(date=last, ten=list(TEN), rr=h['rr'], der=h['der'], ib=h.get('ib'), ibc=ib, itm=itm(res, spot, last), since=ds[0], hist=[[dn(d)] + H[d]['rr'] + [H[d]['der'], H[d].get('ib')] for d in ds], err=err)


def run(BV, px, last, tops, moves, tiers, errors, fred, opt_res=None, now=None, spot=None):
    t11 = [['2011-06-08', 29.6]] + tops; out = {}
    J = [('cumloss', lambda: cumloss(BV, px, last, t11, moves)), ('etfyear', lambda: etfyear(px, last)), ('fedten', lambda: fedten(px, last, fred)), ('wkbuy', lambda: wkbuy(px, last)),
         ('costgap', lambda: costgap(BV, px, last, t11)), ('tierdeep', lambda: tierdeep(tiers, last)), ('ethbtc', lambda: ethbtc(px, last)), ('runes', lambda: runes(px, last)), ('worst', lambda: worst(px, last)),
         ('season', lambda: season(px, last)), ('sats', lambda: sats(__import__('mstr_nav').fetch(), px, last)), ('sthz', lambda: sthz(BV, px, last))]
    if opt_res: J.append(('opt', lambda: opt(opt_res, now, spot, last)))
    for k, f in J:
        try: out[k] = f()
        except Exception as e: errors.append('i31 %s %s' % (k, e))
    return out
