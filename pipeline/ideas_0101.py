# -*- coding: utf-8 -*-
"""2027-01-01 運營 chart-ideas.md 12/31–01/01 那批的資料端。頁面端在 next/ideas0101.py。每個函式各自失敗不擋別的，都只作讀值、不改卡片的看法。
  volx   六家現貨交易所的成交量，各自和自己前 20 天的平均比；Kraken 一家說放量時，六家合計有沒有放量（svol 的檢視）
  imb    主動買賣失衡率＝（主動買 − 主動賣）÷ 成交量，現貨和永續各一條（7 天）；當天淨買賣有多少集中在最大的一小時（tk 的檢視）
  ma100  100 個月均線：月收盤的簡單平均和指數平均（兩種差很多），歷史上各跌破過幾次（wma 的讀數）
來源和 cz_viz.taker 同一組：Binance 現貨直接讀，其他現貨和永續走 Coinalyze（交易所自己的 API 有的會擋美國的伺服器）。"""
import datetime as dt, json, statistics as st, subprocess, time

D0 = dt.date(1970, 1, 1)
dn = lambda d: (dt.date.fromisoformat(d) - D0).days
A = lambda d, k: (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()
ymd = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat()
HI, NB = 1.5, 20          # 放量：前 20 天平均的 1.5 倍


def _json(u):
    for k in range(3):
        r = subprocess.run(['curl', '-sS', '--compressed', '--max-time', '40', '-A', 'daybreak-reader', u], capture_output=True, text=True).stdout
        try: return json.loads(r)
        except ValueError: time.sleep(2 * (k + 1))
    raise RuntimeError('沒有回應：%s' % u.split('?')[0])


def _fw(px, ds, h):
    v = [(px[A(d, h)] / px[d] - 1) * 100 for d in ds if px.get(d) and px.get(A(d, h))]
    return dict(n=len(v), up=round(100 * sum(x > 0 for x in v) / len(v)), med=round(st.median(v), 1), lo=round(min(v), 1)) if v else None


def _segs(ds, gap=30):   # 日子 → 幾段（中間隔 gap 天以內算同一段）
    n, p = 0, None
    for d in sorted(ds): n += p is None or dn(d) - dn(p) > gap; p = d
    return n


# ── 1. 各家成交量 ──
def venues(last, frm):
    """{交易所: {日期: 顆數}}；少數幾家抓不到就少那幾家"""
    import vol_etf as ve, cz_viz, coinalyze as cz
    t1 = (dn(last) + 1) * 86400; t0 = dn(frm) * 86400

    def coinbase():
        o, b = {}, last
        while b >= frm:
            a = max(A(b, -299), frm); o.update({ymd(k[0]): k[5] for k in ve._get(f'https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=86400&start={a}&end={b}')}); b = A(a, -1); time.sleep(.15)
        return o
    J = dict(Binance=lambda: cz_viz._bn_spot_long(t1, frm), Coinbase=coinbase,
             Kraken=lambda: (lambda r: {ymd(x[0]): float(x[6]) for x in next(v for k, v in r.items() if k != 'last')})(_json('https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=1440')['result']),
             Bybit=lambda: {ymd(t): r['v'] for t, r in (cz.daily('ohlcv-history', tuple(cz_viz.TK_SPOT.values()), t1).get('sBTCUSDT.6') or {}).items()},
             Bitstamp=lambda: {ymd(int(k['timestamp'])): float(k['volume']) for k in _json(f'https://www.bitstamp.net/api/v2/ohlc/btcusd/?step=86400&limit=1000&start={t0}')['data']['ohlc']},
             Bitfinex=lambda: {ymd(k[0] // 1000): k[5] for k in _json(f'https://api-pub.bitfinex.com/v2/candles/trade:1D:tBTCUSD/hist?limit=1000&sort=1&start={t0 * 1000}')})
    V = {}
    for k, f in J.items():
        try: v = {d: x for d, x in f().items() if frm <= d <= last and x}
        except Exception as e: print('volx', k, str(e)[:80]); continue
        if v.get(last) and len(v) > 400: V[k] = v
    return V


def volx(V, px, last):
    """V：{交易所: {日期: 顆數}}。合計只用每一家都有的日子；比的是前 20 天的平均（不含當天）"""
    if 'Kraken' not in V or 'Binance' not in V or len(V) < 4: raise RuntimeError('成交量只有 %s' % list(V))
    D = [d for d in sorted(V['Kraken']) if all(d in v for v in V.values())]; T = {d: sum(v[d] for v in V.values()) for d in D}
    r = lambda s, d: s[d] / (sum(s[A(d, -i)] for i in range(1, NB + 1)) / NB)
    K = [d for d in D if d in px and all(A(d, -i) in T for i in range(1, NB + 1))]
    if len(K) < 300 or K[-1] != last: raise RuntimeError('六家成交量湊不齊（%d 天，到 %s）' % (len(K), K[-1] if K else '—'))
    a, k = {d: r(T, d) for d in K}, {d: r(V['Kraken'], d) for d in K}; hk = [d for d in K if k[d] >= HI]; ht = [d for d in K if a[d] >= HI]
    ex = sorted([dict(k=n, v=round(s[last]), prev=round(s[last] / s[A(last, -1)], 2), x=round(r(s, last), 2)) for n, s in V.items()], key=lambda e: -e['v'])
    return dict(date=last, x=round(a[last], 2), prev=round(T[last] / T[A(last, -1)], 2), btc=round(T[last]), kx=round(k[last], 2), kprev=round(V['Kraken'][last] / V['Kraken'][A(last, -1)], 2), ksh=round(100 * V['Kraken'][last] / T[last], 1),
                ex=ex, hi=HI, n=len(K), since=K[0], nk=len(hk), nt=len(ht), miss=sum(a[d] < HI for d in hk), segs=_segs(ht), r30=_fw(px, ht, 30), b30=_fw(px, K, 30),
                rows=[[dn(d), round(px[d]), round(a[d], 2), round(k[d], 2)] for d in K])


# ── 2. 主動買賣失衡率 ──
def _sum(src, extra=None):
    """→ 每個時間點的（成交量、主動買 − 主動賣）合計"""
    V, N = {}, {}
    for s in src:
        for t, (v, b) in s.items(): V[t] = V.get(t, 0) + v; N[t] = N.get(t, 0) + 2 * b - v
    return V, N


def _conc(V, N):
    """一天的 24 小時：淨買賣、失衡率、拿掉同方向最大的一小時之後剩多少。剩不到一半（或反過來）＝集中在一小時"""
    n, v = sum(N.values()), sum(V.values()); s = 1 if n >= 0 else -1; t = max(N, key=lambda q: s * N[q]); left = n - N[t]
    return dict(net=round(n), r=round(100 * n / v, 2), hour=dt.datetime.fromtimestamp(t, dt.timezone.utc).hour, top=round(N[t]), left=round(left), one=s * left < .5 * s * n)


def imb(sp, pp, px, last, hs=None, hp=None, n=7, frm='2021-08-04'):
    """sp、pp：現貨、永續各合約的 {日期: (成交量, 主動買)}；hs、hp：當天每小時的同一組（鍵是秒）"""
    (SV, SN), (PV, PN) = _sum(sp), _sum(pp); D = [d for d in sorted(SV) if frm <= d <= last and all(d in s for s in sp + pp) and d in px]
    if len(D) < 400 or D[-1] != last: raise RuntimeError('主動買賣湊不齊（%d 天）' % len(D))
    f = lambda N, V: {D[i]: 100 * sum(N[x] for x in D[i - n + 1:i + 1]) / sum(V[x] for x in D[i - n + 1:i + 1]) for i in range(n - 1, len(D))}
    s, p = f(SN, SV), f(PN, PV); K = list(s)

    def side(x, N, V, h):
        q = sorted(x.values()); lo, hi = q[len(q) // 10], q[len(q) * 9 // 10]; g = {k: [d for d in K if c(x[d])] for k, c in (('hi', lambda v: v >= hi), ('lo', lambda v: v <= lo))}
        o = dict(r7=round(x[last], 2), d1=round(100 * N[last] / V[last], 2), med=round(st.median(q), 2), pct=round(100 * sum(v <= x[last] for v in q) / len(q)), th=[round(lo, 2), round(hi, 2)],
                 **{k: dict(seg=_segs(v), r30=_fw(px, v, 30)) for k, v in g.items()})
        if h and len(h[0]) == 24: o['day'] = _conc(*h)
        return o
    hs = _sum(hs) if hs else None; hp = _sum(hp) if hp else None
    return dict(date=last, n=n, since=K[0], spot=side(s, SN, SV, hs), perp=side(p, PN, PV, hp), b30=_fw(px, K, 30),
                rows=[[dn(d), round(px[d]), round(s[d], 2), round(p[d], 2)] for i, d in enumerate(K) if (len(K) - 1 - i) % 2 == 0 or len(K) - i < 400])


def imb_fetch(px, last):
    import cz_viz, coinalyze as cz
    t1 = (dn(last) + 1) * 86400; S, P = tuple(cz_viz.TK_SPOT.values()), tuple(cz_viz.TK_PERP.values()); g = lambda r: (r.get('v') or 0, r.get('bv') or 0)
    a, b = cz.daily('ohlcv-history', S, t1), cz.daily('ohlcv-history', P, t1); day = lambda h: {ymd(t): g(r) for t, r in h.items()}
    hs = hp = None
    try:
        H = cz.hist('ohlcv-history', '1hour', t1 - 86400, t1, S + P); q = lambda s: {t: g(r) for t, r in H[s].items() if t1 - 86400 <= t < t1}
        bn = {k[0] // 1000: (float(k[5]), float(k[9])) for k in _json(f'https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=24&startTime={(t1 - 86400) * 1000}&endTime={t1 * 1000 - 1}')}
        hs, hp = [bn] + [q(s) for s in S], [q(s) for s in P]
        if any(len(h) != 24 for h in hs + hp): hs = hp = None
    except Exception as e: print('imb 小時線', str(e)[:80])
    return imb([cz_viz._bn_spot(t1)] + [day(a[s]) for s in S], [day(b[s]) for s in P], px, last, hs, hp)


# ── 3. 100 個月均線 ──
def ma100(px, last, n=100):
    me = {}
    for d in sorted(px):
        if d <= last and px[d]: me[d[:7]] = (d, px[d])
    if A(last, 1)[:7] == last[:7]: me.pop(last[:7])   # 這個月還沒收
    M = sorted(me); C = [me[m][1] for m in M]; G = [(M[i], C[i], sum(C[i - n + 1:i + 1]) / n) for i in range(n - 1, len(M))]
    if len(G) < 60: raise RuntimeError('100 個月均線只有 %d 個月' % len(G))
    e = sum(C[:n]) / n; E = [(M[n - 1], C[n - 1], e)]   # 指數平均：從第一個簡單平均開始遞推；X 上講的「5 萬附近」是這一種
    for i in range(n, len(M)): e += (C[i] - e) * 2 / (n + 1); E.append((M[i], C[i], e))
    m, c, a = G[-1]; gap = lambda g: (g[1] / g[2] - 1) * 100; old = min(G[:-1], key=gap)
    return dict(date=me[m][0], month=m, px=round(c), ma=round(a), gap=round(gap(G[-1]), 1), n=len(G), since=G[0][0], under=[g[0] for g in G if g[1] < g[2]], low=[old[0], round(gap(old), 1)], now=round((px[last] / a - 1) * 100, 1),
                ema=round(e), egap=round(gap(E[-1]), 1), eunder=[g[0] for g in E if g[1] < g[2]])


def run(px, last, errors):
    o = {}
    for k, f in (('volx', lambda: volx(venues(last, A(last, -719)), px, last)), ('imb', lambda: imb_fetch(px, last)), ('ma100', lambda: ma100(px, last))):
        try: o[k] = f()
        except Exception as e: errors.append('i01 %s %s' % (k, e))
    return o
