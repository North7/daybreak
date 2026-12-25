#!/usr/bin/env python3
"""2026-12-25 上網找的三個指標（使用者：「查查網上有沒有有價值可以加入的圖表指標」）。各自失敗只是少那張卡，build.py 沿用上一份。

strc  Strategy 的優先股 STRC 對 100 美元面額，加上它每週買賣多少 BTC：最大買家的錢還進不進得來。
      價格和持幣都是 api.strategy.com（2025-07-30 起；持幣 mstr_nav.fetch，變化記在公告那天）。
      它在 100 附近才好發新股換錢；只有一年多、一輪熊市，價格低和 BTC 跌常一起發生，不是因果。
loan  鏈上用 BTC 借錢：Morpho 兩個 cbBTC 池（Base、Ethereum）的借款 ÷ 抵押品，DefiLlama 每天一筆。
      兩個池只有一種抵押品、主要市場的強平線都是 86%，所以平均借款成數和強平距離算得準；Aave 的借款對不到單一抵押品，不用。
      平均會蓋掉最危險的那些；抵押品變少也可能是自己拿回去。
ibsi  IBIT 放空餘額：FINRA 每月兩次（月中、月底結算，約 8 個工作天後公布）。股數 × 每股含幣量（PER）＝約當顆數。
      裡面有基差套利和造市的避險，不等於看空。回測（70 期）：增加最多的四分之一之後 30 天和任一期差不多。
只作讀值：strc 低於 95 偏空（低於 95 的週多半沒買），其他中性。"""
import datetime as dt, json, statistics as st, subprocess

A = lambda d, k: (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()
dn = lambda d: (dt.date.fromisoformat(d) - dt.date(1970, 1, 1)).days
UA = 'daybreak-reader'
POOLS = ('7d33d57d-36dc-414b-9538-22a223250468', 'd70d42b1-4ba3-4572-bf76-0ac12781bde4')   # Morpho cbBTC：Base、Ethereum
LLTV = 86
PER = lambda d: 5.702e-4 * (1 - .0025) ** ((dt.date.fromisoformat(d) - dt.date(2024, 1, 11)).days / 365.25)   # IBIT 每股含幾顆 BTC：742 天 IBIT 收盤 ÷ 同一小時 BTC 價的中位數（四分位差不到 0.2%），每年扣 0.25% 管理費


def _curl(*a):
    r = subprocess.run(['curl', '-sS', '--compressed', '--max-time', '45', '-A', UA, *a], capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except ValueError: raise RuntimeError('%s 沒有回 JSON：%s' % (next(q for q in a if q.startswith('http')).split('?')[0], (r.stdout or r.stderr).strip()[:80]))   # 錯誤訊息要看得出是哪個來源


def strc_fetch():   # STRC 收盤價：Strategy 自己的介面就有（和 Yahoo 同一份日線），GitHub Actions 上 Yahoo 沒有回應
    j = _curl('https://api.strategy.com/btc/timeSeries?tickers=STRC'); v = next(t for t in j if t.get('ticker') == 'STRC')['values']
    return {x['date'][:10]: x['price'] for x in v if x.get('price')}


def strc(vals, px, pxc, last):
    ds = sorted(d for d in px if d <= last)
    if len(ds) < 200: raise RuntimeError('STRC 只有 %d 天' % len(ds))
    H = sorted((v['date'][:10], v['btcHoldings']) for v in vals if v.get('btcHoldings') and v['date'][:10] <= last); buy = {}
    for (_, a), (d, b) in zip(H, H[1:]):
        if abs(b - a) >= 1: buy[d] = round(b - a)
    mon = lambda d: A(d, -dt.date.fromisoformat(d).weekday()); wk = {}
    for d, n in buy.items(): wk[mon(d)] = wk.get(mon(d), 0) + n
    bk = {k: [] for k in ('hi', 'mid', 'lo')}; m = A(mon(ds[0]), 7)
    while m <= mon(last):
        if A(m, 4) <= last or m in wk:   # 這一週還沒過完、也還沒公告就先不算
            p = [px[A(m, -i)] for i in range(1, 8) if A(m, -i) in px]
            if p: a = sum(p) / len(p); bk['hi' if a >= 99 else 'mid' if a >= 95 else 'lo'].append(wk.get(m, 0))
        m = A(m, 7)
    v5 = sum(px[d] for d in ds[-5:]) / 5; lo = min(ds, key=px.get); l90 = min((d for d in ds if d >= A(last, -60)), key=px.get)
    w4 = [d for d in buy if d > A(last, -28)]
    D = sorted(set(ds) | {d for d in buy if d >= ds[0]})
    rows = [[dn(d), round(pxc[d]) if pxc.get(d) else None, round(px[d], 2) if d in px else None, buy.get(d)] for d in D]
    lb = max(buy)
    return dict(date=ds[-1], v=round(px[ds[-1]], 2), v5=round(v5, 2), lo=[lo, round(px[lo], 2)], lo60=[l90, round(px[l90], 2)], last_buy=[lb, buy[lb]], buy28=sum(buy[d] for d in w4), hold=round(H[-1][1]),
                weeks={k: dict(n=len(q), med=round(st.median(q)), none=sum(x <= 0 for x in q)) for k, q in bk.items() if q}, rows=rows)


def loan_fetch(): return [_curl('https://yields.llama.fi/chartLendBorrow/' + p)['data'] for p in POOLS]


def loan(raw, pxc, last, since='2025-01-01'):
    P = [{x['timestamp'][:10]: (x['totalSupplyUsd'], x['totalBorrowUsd']) for x in r if x.get('totalSupplyUsd') and x.get('totalBorrowUsd') is not None} for r in raw]
    ds = [d for d in sorted(set.intersection(*map(set, P))) if since <= d <= last and pxc.get(d)]
    if len(ds) < 400: raise RuntimeError('借貸只有 %d 天' % len(ds))
    if ds[-1] < A(last, -4): raise RuntimeError('借貸停在 %s' % ds[-1])
    C = {d: sum(p[d][0] for p in P) for d in ds}; B = {d: sum(p[d][1] for p in P) for d in ds}; V = {d: B[d] / C[d] * 100 for d in ds}
    s = sorted(V.values()); th = s[int(len(s) * .9)]; ev = []
    for d in ds:
        if V[d] >= th:
            if ev and (dt.date.fromisoformat(d) - dt.date.fromisoformat(ev[-1][1])).days <= 14: ev[-1][1] = d
            else: ev.append([d, d])
    f30 = [round((pxc[A(a, 30)] / pxc[a] - 1) * 100) for a, _ in ev if pxc.get(A(a, 30))]
    n = ds[-1]; m30 = [d for d in ds if d >= A(n, -30)]; hi = max(m30, key=V.get); top = max(ds, key=V.get); dh = max(m30, key=B.get)
    buf = lambda v: round((1 - v / LLTV) * 100)
    return dict(date=n, v=round(V[n], 1), buf=buf(V[n]), hi30=[hi, round(V[hi], 1), buf(V[hi])], top=[top, round(V[top], 1)], med=round(s[len(s) // 2], 1), pct=round(sum(x <= V[n] for x in s) / len(s) * 100),
                debt=round(B[n] / 1e6), debt_hi=[dh, round(B[dh] / 1e6)], coll=round(C[n] / pxc[n]), lltv=LLTV, th=round(th, 1), ev=dict(n=len(f30), up=sum(x > 0 for x in f30), worst=min(f30) if f30 else None),
                rows=[[dn(d), round(pxc[d]), round(V[d], 2), round(B[d] / 1e6)] for d in ds])


def ibsi_fetch():
    q = dict(limit=500, compareFilters=[dict(compareType='EQUAL', fieldName='symbolCode', fieldValue='IBIT'), dict(compareType='GTE', fieldName='settlementDate', fieldValue='2024-01-15')])   # 之前是另一檔用過同代號的基金
    return _curl('-X', 'POST', 'https://api.finra.org/data/group/otcMarket/name/consolidatedShortInterest', '-H', 'Content-Type: application/json', '-H', 'Accept: application/json', '-d', json.dumps(q))


def ibsi(raw, pxc, last):
    R = []
    for r in sorted(raw, key=lambda r: r['settlementDate']):
        d = r['settlementDate']; n = r['currentShortPositionQuantity']
        if d <= last and n: R.append((d, n / 1e6, n * PER(d)))
    if len(R) < 40: raise RuntimeError('IBIT 放空只有 %d 期' % len(R))
    n = R[-1]; pk = max(R, key=lambda r: r[1]); pv = max((r for r in R[:-1]), key=lambda r: r[1])
    ch = sorted((R[i][1] / R[i - 1][1] - 1, R[i][0]) for i in range(1, len(R)))
    f = lambda q: [round((pxc[A(d, 30)] / pxc[d] - 1) * 100, 1) for d in q if pxc.get(d) and pxc.get(A(d, 30))]
    t, b = f([d for _, d in ch[-(len(ch) // 4):]]), f([r[0] for r in R]); S = lambda q: dict(n=len(q), med=round(st.median(q), 1), up=sum(x > 0 for x in q))
    return dict(date=n[0], sh=round(n[1], 1), btc=round(n[2]), prev=[R[-2][0], round(R[-2][1], 1), round(R[-2][2])], peak=pk[0] == n[0], pk=[pk[0], round(pk[1], 1)], pv=[pv[0], round(pv[1], 1)], rank=sum(r[1] > n[1] for r in R) + 1, n=len(R),
                up=S(t), base=S(b), rows=[[dn(d), round(pxc[d]) if pxc.get(d) else None, round(c), round(m, 1)] for d, m, c in R])


def run(pxc, last, errors):
    import mstr_nav
    out = {}
    for k, f in (('strc', lambda: strc(mstr_nav.fetch(), strc_fetch(), pxc, last)), ('loan', lambda: loan(loan_fetch(), pxc, last)), ('ibsi', lambda: ibsi(ibsi_fetch(), pxc, last))):
        try: out[k] = f()
        except Exception as e: errors.append(f'{k} {e}')
    return out
