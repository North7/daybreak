#!/usr/bin/env python3
"""現貨成交量加上 ETF（2026-12-24，使用者：「交易量這次底部沒有放量，是不是 ETF 分走了」→「放」；現貨成交量 svol 卡的第二個檢視）。
三家美元交易所（Coinbase、Bitstamp、Bitfinex）每天成交顆數，加上美國現貨 ETF 的成交額 ÷ 當天 BTC 均價。
不放幣安：2022/07 到 2023/03 零手續費，BTCUSDT 日均量活動一結束就從 37.8 萬顆掉到 6.2 萬顆，2022 年底沒辦法拿來比。
GBTC 2024-01-11 以前是場外信託，不算 ETF。
低點前後＝低點前 45 天到後 30 天裡最大的 7 日平均；倍數＝除以這段時間之前一年的平均。只作讀值，不指方向。"""
import datetime as dt, json, subprocess, time
from concurrent.futures import ThreadPoolExecutor

FROM, ETF_FROM = '2017-08-01', '2024-01-11'   # 圖從 2018-01 畫，前面留給一年平均（2018/12 的窗口往前一年）
SHOW = '2018-01-01'
BEF, AFT, N = 45, 30, 7
A = lambda d, k: (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()
_ts = lambda d: int(dt.datetime.fromisoformat(d + 'T00:00:00+00:00').timestamp())
_ymd = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat()
dn = lambda d: (dt.date.fromisoformat(d) - dt.date(1970, 1, 1)).days


def _get(u):
    for k in range(4):
        r = subprocess.run(['curl', '-sS', '--max-time', '40', '-A', 'daybreak-reader', u], capture_output=True, text=True).stdout
        try:
            j = json.loads(r)
            if not (isinstance(j, dict) and 'message' in j): return j   # Coinbase 限流時回 {"message": …}
        except ValueError: pass
        time.sleep(2 * (k + 1))
    raise RuntimeError('沒有回應：%s' % u.split('?')[0])


def coinbase(last):   # {日期: (顆, 均價)}；一次最多 300 根
    o, b = {}, last
    while b >= FROM:
        a = max(A(b, -299), FROM)
        for k in _get(f'https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=86400&start={a}&end={b}'): o[_ymd(k[0])] = (k[5], (k[1] + k[2] + k[4]) / 3)
        b = A(a, -1); time.sleep(.15)
    return o


def bitstamp(last):
    o, t = {}, _ts(FROM)
    while t <= _ts(last):
        for k in _get(f'https://www.bitstamp.net/api/v2/ohlc/btcusd/?step=86400&limit=1000&start={t}')['data']['ohlc']: o[_ymd(int(k['timestamp']))] = float(k['volume'])
        t += 1000 * 86400
    return o


def bitfinex(last):
    return {_ymd(k[0] // 1000): k[5] for k in _get(f'https://api-pub.bitfinex.com/v2/candles/trade:1D:tBTCUSD/hist?limit=5000&sort=1&start={_ts(FROM) * 1000}')}


def fetch(last):
    """→（{日期: 三家合計顆數}、{日期: 均價}）；三家都有的日子才算"""
    with ThreadPoolExecutor(3) as p: c, s, f = [x.result() for x in [p.submit(g, last) for g in (coinbase, bitstamp, bitfinex)]]
    D = [d for d in sorted(c) if d in s and d in f and d <= last]
    if len(D) < 2500 or (dt.date.fromisoformat(D[-1]) - dt.date.fromisoformat(D[0])).days - len(D) > 10: raise RuntimeError(f'三家現貨成交量缺太多天（{len(D)} 天）')
    return {d: c[d][0] + s[d] + f[d] for d in D}, {d: c[d][1] for d in D}


def _end(last, E):
    """ETF 最新一個交易日還沒出來時，算到前一天為止；週末和假日沒有成交是正常的"""
    m = max(E); d = last
    while d > m and dt.date.fromisoformat(d).weekday() < 5: d = A(d, -1)
    return d if (dt.date.fromisoformat(d) - dt.date.fromisoformat(m)).days <= 3 else m


def peak(V, low, end):
    """低點前後最大的 7 日平均、是前一年平均的幾倍"""
    a = lambda d, n: sum(V.get(A(d, -k), 0) for k in range(n)) / n
    W = [A(low, k) for k in range(-BEF, AFT + 1) if A(low, k) <= end]
    m = max(W, key=lambda d: a(d, N)); base = [V[x] for x in (A(W[0], -k) for k in range(1, 366)) if x in V]
    return dict(d=m, v=round(a(m, N)), x=round(a(m, N) / (sum(base) / len(base)), 1))


def build(S, P, E, px, bottoms, last):
    """S 三家顆數、P 當天均價、E {日期: ETF 成交額美元}、bottoms [[日期, 價格]]（最後一個是這一輪目前的最低收盤）"""
    E = {d: v for d, v in E.items() if ETF_FROM <= d <= last}
    end = min(_end(last, E), max(S)); S = {d: v for d, v in S.items() if d <= end}
    B = {d: E[d] / P[d] if d in E else 0 for d in S}; T = {d: S[d] + B[d] for d in S}
    U = {d: S[d] * P[d] + E.get(d, 0) for d in S}
    lows = []
    for d, p in bottoms:
        if not SHOW <= d <= end: continue
        lows.append(dict(low=d, px=round(p), ex=peak(S, d, end), all=peak(T, d, end), usd=round(peak(U, d, end)['v'] / 1e9, 1), done=A(d, AFT) <= end))
    if len(lows) < 3: raise RuntimeError('低點不到 3 個')
    D = sorted(S); a = lambda V, d: sum(V.get(A(d, -k), 0) for k in range(N)) / N; keep = {l['ex']['d'] for l in lows} | {l['all']['d'] for l in lows}
    K = [d for i, d in enumerate(D) if d >= SHOW and d in px and ((len(D) - 1 - i) % 3 == 0 or d >= D[-120] or d in keep)]
    rows = [[dn(d), round(px[d]), round(a(S, d)), round(a(T, d)) if d >= A(ETF_FROM, N - 1) else None] for d in K]   # ETF 上市滿一週才畫合計
    s, t = rows[-1][2], rows[-1][3]
    return dict(date=end, lows=lows, now=dict(ex=s, all=t, etf=round((t - s) / t * 100)), n=N, bef=BEF, aft=AFT, rows=rows, venues=['Coinbase', 'Bitstamp', 'Bitfinex'],
                note='三家美元現貨交易所成交顆數，加上美國現貨 ETF 成交額 ÷ 當天 BTC 均價；只作讀值')


def run(last, px, bottoms):
    import etf_src
    with ThreadPoolExecutor(2) as p: a, b = p.submit(fetch, last), p.submit(lambda: etf_src.fetch_vol(etf_src.fetch()[1])); (S, P), E = a.result(), b.result()
    return build(S, P, E, px or P, bottoms, last)


if __name__ == '__main__':
    import os
    R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data'); last = A(dt.datetime.now(dt.timezone.utc).date().isoformat(), -1)
    x = run(last, None, json.load(open(os.path.join(R, 'model.json')))['cycle_bottoms'])
    print({k: v for k, v in x.items() if k != 'rows'}, len(x['rows']), x['rows'][-1])
