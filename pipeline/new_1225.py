#!/usr/bin/env python3
"""2026-12-25 上網找的三個指標（使用者：「查查網上有沒有有價值可以加入的圖表指標」）。各自失敗只是少那張卡，build.py 沿用上一份。

strc  Strategy 的優先股 STRC 對 100 美元面額，加上它每週買賣多少 BTC：最大買家的錢還進不進得來。
      價格和持幣都是 api.strategy.com（2025-07-30 起；持幣 mstr_nav.fetch，變化記在公告那天）。
      它在 100 附近才好發新股換錢；只有一年多、一輪熊市，價格低和 BTC 跌常一起發生，不是因果。
loan  鏈上用 BTC 借錢：Morpho 兩個 cbBTC 池（Base、Ethereum）的借款 ÷ 抵押品。
      2026-12-26 起直接讀 Morpho 的 Read API（api.morpho.org/v0，免金鑰）：DefiLlama 的 chartLendBorrow 那天改成付費（402）。
      Morpho 的歷史只有近 90 天是每天一筆（00:00 UTC 的快照，算前一天收盤），更早的是每週、每月一筆，
      所以每天的值存在 pipeline/coc_cache/loan_hist.json（12/24 以前是 DefiLlama 那時的數字，之後每天補 Morpho 的；已經有的日子不改）。
      借款是 USDC，抵押品是 cbBTC 顆數 × 本站收盤價。舊的 GraphQL 介面 2027-01-31 關閉，不要用。
      兩個池只有一種抵押品、主要市場的強平線都是 86%，所以平均借款成數和強平距離算得準；Aave 的借款對不到單一抵押品，不用。
      平均會蓋掉最危險的那些；抵押品變少也可能是自己拿回去。
ibsi  IBIT 放空餘額：FINRA 每月兩次（月中、月底結算，約 8 個工作天後公布）。股數 × 每股含幣量（PER）＝約當顆數。
      裡面有基差套利和造市的避險，不等於看空。回測（70 期）：增加最多的四分之一之後 30 天和任一期差不多。
只作讀值：strc 低於 95 偏空（低於 95 的週多半沒買），其他中性。"""
import datetime as dt, json, os, statistics as st, subprocess

A = lambda d, k: (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()
dn = lambda d: (dt.date.fromisoformat(d) - dt.date(1970, 1, 1)).days
UA = 'daybreak-reader'
MKTS = ('8453:0x9103c3b4e834476c9a62ea009ba2c884ee42e94e6e314a26f04d312434191836', '1:0x64d65c9a2d91c36d56fbc42d69e979335320169b3df63bf92789e2c8883fcc64')   # Morpho cbBTC／USDC 86%：Base、Ethereum
LOAN_HIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coc_cache', 'loan_hist.json')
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


def loan_days(raw, last):
    """Morpho 兩個市場的 state/history → {收盤日: [借款美元, 抵押品顆數]}。00:00 UTC 的快照算前一天；
    最後一筆是抓的當下，只有在 last 的隔天凌晨 3 點前、而且那天的 00:00 快照還沒出來時才拿來當 last 那天。兩個市場都有的日子才算。"""
    P = []
    for r in raw:
        q = {}; live = None
        for x in sorted(r, key=lambda x: x['timestamp']):
            if x.get('total_collateral_assets') is None or x.get('total_borrow_assets') is None: continue
            t = int(x['timestamp']); v = [int(x['total_borrow_assets']) / 1e6, int(x['total_collateral_assets']) / 1e8]
            if t % 86400 == 0: q[A(dt.datetime.utcfromtimestamp(t).date().isoformat(), -1)] = v
            else: live = (t, v)
        if live and last not in q:
            t0 = (dt.date.fromisoformat(last) - dt.date(1970, 1, 1)).days * 86400 + 86400
            if t0 <= live[0] < t0 + 3 * 3600: q[last] = live[1]
        P.append(q)
    return {d: [round(sum(p[d][0] for p in P)), round(sum(p[d][1] for p in P), 2)] for d in sorted(set.intersection(*map(set, P))) if d <= last}


def loan_fetch(last, path=None):
    """存檔 + Morpho 近 90 天：已經有的日子不改，新的日子補進去再存回（daily.yml 會連同 coc_cache 一起提交）"""
    path = path or LOAN_HIST; H = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    try: new = loan_days([_curl('https://api.morpho.org/v0/blue/markets/%s/state/history?lookback=ninety_days' % m, '-H', 'accept: application/json')['data'] for m in MKTS], last)
    except Exception as e:   # 抓不到就用存檔；存檔太舊 loan() 會報「借貸停在」
        if not H: raise
        print('loan: Morpho 沒抓到，用存檔（到 %s）：%s' % (max(H), e)); return H
    add = {d: v for d, v in new.items() if d not in H}
    if H and add and min(add) > A(max(H), 1): raise RuntimeError('借貸存檔停在 %s，Morpho 最早只到 %s，中間有缺' % (max(H), min(add)))
    if add:
        H.update(add)
        with open(path, 'w', encoding='utf-8') as f: json.dump(dict(sorted(H.items())), f, separators=(',', ':'))
    return H


def loan(H, pxc, last, since='2025-01-01'):
    ds = [d for d in sorted(H) if since <= d <= last and pxc.get(d) and H[d][1] > 0]
    if len(ds) < 400: raise RuntimeError('借貸只有 %d 天' % len(ds))
    if ds[-1] < A(last, -4): raise RuntimeError('借貸停在 %s' % ds[-1])
    B = {d: H[d][0] for d in ds}; C = {d: H[d][1] * pxc[d] for d in ds}; V = {d: B[d] / C[d] * 100 for d in ds}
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
    for k, f in (('strc', lambda: strc(mstr_nav.fetch(), strc_fetch(), pxc, last)), ('loan', lambda: loan(loan_fetch(last), pxc, last)), ('ibsi', lambda: ibsi(ibsi_fetch(), pxc, last))):
        try: out[k] = f()
        except Exception as e: errors.append(f'{k} {e}')
    return out
