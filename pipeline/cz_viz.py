"""Coinalyze 的四張圖（2026-11-08 使用者要求「四項都做」）：資金費率歷史、多交易所主動買賣、全市場未平倉量、多空帳戶比。
都是日線（Coinalyze 日線全部保留），價格用 Binance USDT 永續日收盤。只作讀值；統計只是歷史描述，不是買賣訊號。
共用 coinalyze.daily()：同一次執行裡同樣的請求只抓一次。"""
import datetime as dt
import json, subprocess
import coinalyze as cz

EP = dt.date(1970, 1, 1)
dn = lambda s: (dt.date.fromisoformat(s) - EP).days
ymd = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat()


def _px(to):
    return {ymd(t): r['c'] for t, r in (cz.daily('ohlcv-history', (cz.PX,), to).get(cz.PX) or {}).items()}


def _pct(vals, v):
    s = sorted(x for x in vals if x is not None)
    return round(sum(x <= v for x in s) / len(s) * 100) if s and v is not None else None


def _fwd(D, px, i, n=90):
    return round((px[D[i + n]] / px[D[i]] - 1) * 100, 1) if i + n < len(D) else None


def _stat(ev):
    r = sorted(e['r90'] for e in ev if e.get('r90') is not None); n = len(r)
    if not n: return dict(n=0)
    return dict(n=n, up=sum(x > 0 for x in r), med=r[n // 2] if n % 2 else round((r[n // 2 - 1] + r[n // 2]) / 2, 1))


def _base(D, px, d0):
    br = sorted(x for x in (_fwd(D, px, i) for i, d in enumerate(D) if d >= d0) if x is not None)
    return dict(up=round(sum(x > 0 for x in br) / len(br) * 100), med=br[len(br) // 2]) if br else None


def _events(D, val, px, cond, d0, gap=30):
    """cond(前一天, 今天) 為真的那天算一次（距上次至少 gap 天）；附 90 天後報酬"""
    out, last = [], None
    for i in range(1, len(D)):
        d = D[i]
        if d < d0 or val.get(D[i - 1]) is None or val.get(d) is None or not cond(val[D[i - 1]], val[d]): continue
        if last and (dt.date.fromisoformat(d) - dt.date.fromisoformat(last)).days < gap: continue
        last = d; out.append(dict(date=d, v=round(val[d], 1), price=round(px[d]), r90=_fwd(D, px, i)))
    return out


# ---------- 1. 資金費率歷史 ----------
FS = {'Binance': 'BTCUSDT_PERP.A', 'Bybit': 'BTCUSDT.6', 'OKX': 'BTCUSDT_PERP.3', 'Hyperliquid': 'BTC.H'}
PER = {'BTC.H': 24}          # 每天結算幾次（其他 3 次）
FH_FROM, FH_HOT = '2021-01-01', 30


def _fund_split(F, px, last):
    """各家資金費率分歧（2026-12-12 Codex 檢視「加權平均在零附近，是普遍平靜，還是不同交易所互相抵銷？」，使用者「接著做」）。
    各家 7 日平均（年化 %），有正有負＝分歧。回測 2021 起 Binance、Bybit、OKX：分歧開始（7 天內連續只算一次）42 次，
    之後 30 天中位數 +0.3%、上漲 54%，一般日子 +0.6%、52%；按天數算會得到 +4%，那是重疊造成的假象。沒有優勢，只作讀值"""
    import statistics as st
    V = {}
    for nm, s_ in FS.items():
        for t, r in (F.get(s_) or {}).items(): V.setdefault(ymd(t), {})[nm] = (r['o'] + r['h'] + r['l'] + r['c']) / 4 * PER.get(s_, 3) * 365
    B3 = ('Binance', 'Bybit', 'OKX')
    D = [d for d in sorted(V) if d in px and d >= FH_FROM and d <= last and all(k in V[d] for k in B3)]; ix = {d: i for i, d in enumerate(D)}
    def m7(d, k):
        xs = [V[x][k] for x in D[max(0, ix[d] - 6):ix[d] + 1] if k in V[x]]
        return sum(xs) / len(xs) if len(xs) >= 5 else None
    A = {d: {k: v for k in FS if (v := m7(d, k)) is not None} for d in D[6:]}; K = sorted(A)
    mix = lambda d, ks=B3: 0 < sum(A[d][k] > 0 for k in ks if k in A[d]) < sum(1 for k in ks if k in A[d])
    fw = lambda d, n: (px[D[ix[d] + n]] / px[d] - 1) * 100 if ix[d] + n < len(D) else None
    ev, la = [], None
    for d in K:
        if mix(d):
            if la is None or ix[d] - ix[la] > 7: ev.append(d)
            la = d
    def stat(L_, n):
        r = [x for x in (fw(d, n) for d in L_) if x is not None]
        return dict(n=len(r), med=round(st.median(r), 1), up=round(sum(x > 0 for x in r) / len(r) * 100), worst=round(min(r), 1)) if r else None
    d1 = K[-1]; run = d1; allk = tuple(k for k in FS if k in A[d1])
    for d in reversed(K):
        if mix(d, allk) != mix(d1, allk): break
        run = d
    R = K[-730:]
    return dict(date=d1, now={k: round(v, 1) for k, v in A[d1].items()}, mixed=mix(d1, allk), since=run, npos=sum(v > 0 for v in A[d1].values()), n=len(A[d1]),
                spread=round(max(A[d1].values()) - min(A[d1].values()), 1), names=list(FS),
                bt=dict(ev=dict(d7=stat(ev, 7), d30=stat(ev, 30)), base=dict(d7=stat(K, 7), d30=stat(K, 30)), from_=K[0]),
                rows=[[dn(d), round(px[d])] + [round(A[d][k], 1) if k in A[d] else None for k in FS] for d in R])


def fund_hist(last, to=None):
    """各家 USDT 永續（Hyperliquid 是 USDC）每日資金費率年化 %，以當天未平倉美元加權；每日值＝當天（開＋高＋低＋收）÷ 4（和逐小時平均比誤差約 9%，只用收盤約 26%）。
    畫 7 日平均。統計：7 日平均轉負、升到 30% 以上之後 90 天"""
    F = cz.daily('funding-rate-history', tuple(FS.values()), to)
    O = cz.daily('open-interest-history', tuple(FS.values()), to)   # 原始單位（顆）：要求換成美元的日線只從 2022-09 開始
    px = _px(to); w = {}
    for s in FS.values():
        for t, r in (F.get(s) or {}).items():
            oi = ((O.get(s) or {}).get(t) or {}).get('c')
            if not oi: continue
            d = ymd(t); a = (r['o'] + r['h'] + r['l'] + r['c']) / 4 * PER.get(s, 3) * 365   # 同一天各家用顆數加權＝用美元加權
            x = w.setdefault(d, [0.0, 0.0, 0]); x[0] += a * oi; x[1] += oi; x[2] += 1
    D = [d for d in sorted(w) if d in px and d <= last and w[d][1] > 0]
    day = {d: w[d][0] / w[d][1] for d in D}
    m7 = {D[i]: sum(day[x] for x in D[i - 6:i + 1]) / 7 for i in range(6, len(D))}
    D7 = [d for d in D if d in m7]; d1 = D7[-1]
    neg = _events(D7, m7, px, lambda a, b: a >= 0 > b, FH_FROM)
    hot = _events(D7, m7, px, lambda a, b: a < FH_HOT <= b, FH_FROM)
    run = 0
    for d in reversed(D7):
        if (m7[d] >= 0) != (m7[d1] >= 0): break
        run += 1
    hi = max((d for d in D7 if d >= FH_FROM), key=lambda d: m7[d])
    split = None
    try: split = _fund_split(F, px, last)
    except Exception as e: print('資金費率各家分歧失敗：', e)
    from stage_viz import thin_recent
    rows = thin_recent([[dn(d), round(px[d]), round(m7[d], 2), round(day[d], 2)] for d in D7 if d >= FH_FROM], 2)   # 第 4 欄＝當天（D1）；最近 400 天每天都留
    return dict(date=d1, value=round(m7[d1], 2), day=round(day[d1], 2), v30=round(m7[D7[-31]], 2) if len(D7) > 30 else None,
                pct=_pct([m7[d] for d in D7 if d >= FH_FROM], m7[d1]), run=run, hi=dict(date=hi, value=round(m7[hi], 1)),
                neg=dict(ev=neg[-6:], st=_stat(neg)), hot=dict(th=FH_HOT, ev=hot[-6:], st=_stat(hot)), base=_base(D7, px, FH_FROM),
                venues=[k for k, s in FS.items() if F.get(s)], n_last=w[d1][2], rows=rows, split=split, from_=FH_FROM, src='Coinalyze', link=cz.LINK,
                note='年化 %；每日值＝當天（開＋高＋低＋收）÷ 4，以未平倉美元加權，畫 7 日平均；Hyperliquid 2024-10 起才有；只作讀值')


# ---------- 2. 多交易所主動買賣 ----------
TK_SPOT = {'Coinbase': 'BTCUSD.C', 'Bybit 現貨': 'sBTCUSDT.6'}           # Coinalyze 沒有 Binance 現貨 BTCUSDT、OKX 現貨 → Binance 現貨直接讀
TK_PERP = {'Binance': 'BTCUSDT_PERP.A', 'Bybit': 'BTCUSDT.6', 'OKX': 'BTCUSDT_PERP.3'}   # 都以顆計
TK_FROM = '2021-08-04'       # Bybit 現貨 2021-07-05 起；30 天加總要湊滿


def _bn_spot(to):
    """Binance 現貨 BTCUSDT 日線（data-api.binance.vision；從本站伺服器讀得到）：{日期: (成交量, 主動買)}"""
    out, end = {}, int(to) * 1000 - 1
    for _ in range(4):
        u = f'https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1d&limit=1000&endTime={end}'
        r = json.loads(subprocess.run(['curl', '-sS', '--max-time', '40', u], capture_output=True, text=True).stdout or '[]')
        if not isinstance(r, list) or not r: break
        for k in r:
            if k[6] < int(to) * 1000: out[ymd(k[0] // 1000)] = (float(k[5]), float(k[9]))
        end = r[0][0] - 1
        if ymd(r[0][0] // 1000) < TK_FROM: break
    return out


def _tk_div(D, S, P, px):
    """現貨與永續分歧（2026-12-12 Codex 檢視第三批，使用者「做新功能」）：同一批交易所的 7 天主動買賣，各和自己過去一年比（百分位，50＝中位數）。
    一條在常態以上、一條在常態以下＝分歧。回測：分歧開始的第一天（7 個交易日內連續的只算一次），之後 7／30 天漲跌對照所有日子。
    2021-08 起：永續買、現貨賣 49 次，7 天中位數 −0.7%（一般日 0.0%）、上漲 43%（50%）；30 天 −0.4%（+0.9%）。差距小、樣本少，只作讀值"""
    import statistics as st
    s7 = {D[i]: sum(S.get(x, 0) for x in D[i - 6:i + 1]) for i in range(6, len(D))}; p7 = {D[i]: sum(P.get(x, 0) for x in D[i - 6:i + 1]) for i in range(6, len(D))}
    K = [d for d in D if d >= TK_FROM and d in s7]; ms, mp, qs, qp = {}, {}, {}, {}
    for i, d in enumerate(K):
        if i >= 180:
            ws = [s7[x] for x in K[max(0, i - 365):i]]; wp = [p7[x] for x in K[max(0, i - 365):i]]
            ms[d] = st.median(ws); mp[d] = st.median(wp); qs[d] = sum(v < s7[d] for v in ws) / len(ws) * 100; qp[d] = sum(v < p7[d] for v in wp) / len(wp) * 100
    M = [d for d in K if d in ms]; ix = {d: i for i, d in enumerate(D)}
    fw = lambda d, n: (px[D[ix[d] + n]] / px[d] - 1) * 100 if ix[d] + n < len(D) else None
    def side(d): a, b = s7[d] > ms[d], p7[d] > mp[d]; return 'ps' if b and not a else 'sp' if a and not b else 'bs' if not a and not b else 'bb'
    ev = {k: [] for k in ('ps', 'sp', 'bs', 'bb')}; last = {}
    for d in M:
        k = side(d)
        if last.get(k) is None or ix[d] - ix[last[k]] > 7: ev[k].append(d)
        last[k] = d
    def stat(L_, n):
        r = [x for x in (fw(d, n) for d in L_) if x is not None]
        return dict(n=len(r), med=round(st.median(r), 1), up=round(sum(x > 0 for x in r) / len(r) * 100), worst=round(min(r), 1)) if r else None
    bt = {k: dict(d7=stat(v, 7), d30=stat(v, 30)) for k, v in ev.items()}; bt['base'] = dict(d7=stat(M, 7), d30=stat(M, 30))
    d1 = M[-1]; run = d1
    for d in reversed(M):
        if side(d) != side(d1): break
        run = d
    R = M[-730:]
    return dict(date=d1, side=side(d1), since=run, s7=round(s7[d1]), p7=round(p7[d1]), ms=round(ms[d1]), mp=round(mp[d1]), bt=bt,
                ev=sorted([e, k] for k in ('ps', 'sp') for e in ev[k] if e >= R[0]),
                qs=round(qs[d1]), qp=round(qp[d1]), rows=[[dn(d), round(px[d]), round(qs[d] - qp[d]), round(qs[d]), round(qp[d])] for d in R])   # 畫現貨百分位減永續百分位（各和自己過去一年比）：永續的量比現貨大很多，直接畫顆數現貨會被壓平；兩條百分位疊起來太亂


def taker(last, to=None):
    """每天主動買 − 主動賣（顆）＝ 2 × 主動買 − 成交量。現貨：Binance＋Coinbase＋Bybit；永續：Binance、Bybit、OKX 的 USDT 永續。畫 30 天加總"""
    to = int(to or __import__('time').time()) // 86400 * 86400
    px = _px(to); bn = _bn_spot(to)
    sp = cz.daily('ohlcv-history', tuple(TK_SPOT.values()), to); pp = cz.daily('ohlcv-history', tuple(TK_PERP.values()), to)
    net = lambda r: 2 * (r.get('bv') or 0) - (r.get('v') or 0)
    S, P, CB, BN = {}, {}, {}, {}
    for d, (v, b) in bn.items(): S[d] = S.get(d, 0) + 2 * b - v; BN[d] = 2 * b - v   # 2026-12-07 分交易所（Coinbase vs Binance 視圖）
    for k, s in TK_SPOT.items():
        for t, r in (sp.get(s) or {}).items():
            d = ymd(t); S[d] = S.get(d, 0) + net(r)
            if k == 'Coinbase': CB[d] = net(r)
    for s in TK_PERP.values():
        for t, r in (pp.get(s) or {}).items(): d = ymd(t); P[d] = P.get(d, 0) + net(r)
    D = [d for d in sorted(set(S) & set(P)) if d in px and d <= last]
    if len(D) < 400: raise RuntimeError(f'主動買賣資料不足（{len(D)} 天）')
    sm = lambda X, n, i: sum(X.get(x, 0) for x in D[max(0, i - n + 1):i + 1])
    s30 = {D[i]: sm(S, 30, i) for i in range(29, len(D))}; p30 = {D[i]: sm(P, 30, i) for i in range(29, len(D))}
    c30 = {D[i]: sm(CB, 30, i) for i in range(29, len(D))}; b30 = {D[i]: sm(BN, 30, i) for i in range(29, len(D))}
    K = [d for d in D if d >= TK_FROM and d in s30]; d1 = K[-1]; i1 = len(D) - 1
    rows = [[dn(d), round(px[d]), round(s30[d] / 1e3, 1), round(p30[d] / 1e3, 1), round(c30[d] / 1e3, 1), round(b30[d] / 1e3, 1)] for d in K][::-1][::2][::-1]
    md = lambda X: round(sorted(X[d] for d in K)[len(K) // 2])   # 中位數：永續的主動賣長期偏多（30 天加總常態是負的），要和自己的常態比，不能只看正負
    div = None
    try: div = _tk_div(D, S, P, px)
    except Exception as e: print('現貨永續分歧失敗：', e)
    return dict(date=d1, spot=dict(d1=round(S[d1]), d7=round(sm(S, 7, i1)), d30=round(s30[d1]), pct=_pct([s30[d] for d in K], s30[d1]), med=md(s30)),
                perp=dict(d1=round(P[d1]), d7=round(sm(P, 7, i1)), d30=round(p30[d1]), pct=_pct([p30[d] for d in K], p30[d1]), med=md(p30)),
                cb=dict(d7=round(sm(CB, 7, i1)), d30=round(c30[d1]), pct=_pct([c30[d] for d in K], c30[d1]), med=md(c30)),
                bn=dict(d7=round(sm(BN, 7, i1)), d30=round(b30[d1]), pct=_pct([b30[d] for d in K], b30[d1]), med=md(b30)),
                spot_venues=['Binance'] + [k.replace(' 現貨', '') for k in TK_SPOT], perp_venues=list(TK_PERP),
                rows=rows, div=div, from_=TK_FROM, src='Coinalyze＋Binance', link=cz.LINK,
                note='顆；主動買 − 主動賣（吃單方向，不含掛單）；現貨 Binance BTCUSDT（Binance 公開資料）＋Coinbase＋Bybit，永續 Binance、Bybit、OKX 的 USDT 永續；畫 30 天加總；只作讀值')


# ---------- 3. 全市場未平倉量 ----------
OH_FROM = '2021-01-01'


def oi_hist(last, to=None):
    """11 個 BTC 永續（見 coinalyze.SYM）每日收盤未平倉量（顆）；幣本位合約是美元，÷ Binance 永續收盤換成顆，另計占比。
    用原始單位（要求換成美元的日線只從 2022-09 開始）。合約陸續上線（Binance USDC 2024-01、Hyperliquid 2024），長期走勢含新合約的貢獻"""
    O = cz.daily('open-interest-history', cz.SYM, to); px = _px(to)
    tot, coin, n, ex = {}, {}, {}, {}
    for s, h in O.items():
        nm = cz.NAME.get(s.rsplit('.', 1)[-1], s)
        for t, r in (h or {}).items():
            d = ymd(t)
            if d not in px: continue
            b = r['c'] / px[d] if s in cz.USD else r['c']; tot[d] = tot.get(d, 0) + b; n[d] = n.get(d, 0) + 1
            if s in cz.USD: coin[d] = coin.get(d, 0) + b
            ex.setdefault(nm, {}); ex[nm][d] = ex[nm].get(d, 0) + b
    D = [d for d in sorted(tot) if d <= last]; d1 = D[-1]
    K = [d for d in D if d >= OH_FROM]
    ch = lambda k: round((tot[d1] / tot[D[-1 - k]] - 1) * 100, 1) if len(D) > k else None
    pc = lambda k: round((px[d1] / px[D[-1 - k]] - 1) * 100, 1) if len(D) > k else None
    hi = max(K, key=lambda d: tot[d])
    rows = [[dn(d), round(px[d]), round(tot[d] / 1e3, 1)] for d in K][::-1][::2][::-1]
    return dict(date=d1, btc=round(tot[d1]), usd_b=round(tot[d1] * px[d1] / 1e9, 1), coin_share=round(coin.get(d1, 0) / tot[d1] * 100, 1),
                coin_share_1y=round(coin.get(D[-366], 0) / tot[D[-366]] * 100, 1) if len(D) > 365 else None,
                chg7=ch(7), chg30=ch(30), chg90=ch(90), px30=pc(30), px90=pc(90), pct=_pct([tot[d] for d in K], tot[d1]),
                hi=dict(date=hi, btc=round(tot[hi])), n=n[d1], rows=rows, from_=OH_FROM, src='Coinalyze', link=cz.LINK,
                exch=cz.exch([s for s, h in O.items() if h]),
                # 2026-12-19 chart-ideas（別人貼單一交易所的持倉截圖下結論）：各交易所今天的顆數和 7／30 天增減（顆）；當天或 7 天前缺資料的交易所不列
                by_ex=sorted([dict(ex=e_, btc=round(v_[d1]), share=round(v_[d1] / tot[d1] * 100, 1), ch7=round(v_[d1] - v_[D[-8]]) if D[-8] in v_ else None,
                                   ch30=round(v_[d1] - v_[D[-31]]) if len(D) > 30 and D[-31] in v_ else None) for e_, v_ in ex.items() if d1 in v_], key=lambda x: -x['btc']),
                ch7_btc=round(tot[d1] - tot[D[-8]]) if len(D) > 7 else None,
                note='顆；各合約每日收盤未平倉（幣本位的美元 ÷ Binance 永續收盤）；合約陸續上線，長期增加有一部分是新合約；只作讀值')


# ---------- 4. 多空帳戶比 ----------
LS = {'Binance': 'BTCUSDT_PERP.A', 'Bybit': 'BTCUSDT.6'}
LS_FROM = '2021-01-01'


def ls_acct(last, to=None):
    """持多單的帳戶占比（%，帳戶數，不是部位大小）：Binance、Bybit 的 BTCUSDT 永續（OKX 在 Coinalyze 沒有）。
    統計：Binance 升到 2021 年起的前 10%、降到後 10% 之後 90 天"""
    # 2026-12-04：多空帳戶比是快照，標在 D 的那根等於 D 當天 00:00 的值（＝D−1 收盤；Binance 1d 標 12/03 的 76.51% 和 1h 標 12/03 00:00 的值相同，
    #   12/03 23:00 是 80.88%、12/04 00:00 是 80.80%）。日期往前一天，並收今天這根（00:05 跑時它就是昨天收盤的值）
    #   今天這根還沒收完，cz.daily 不收，另外要一次（失敗就少最新一天，日期照樣是對的）
    import time
    L = {s: dict(h) for s, h in cz.daily('long-short-ratio-history', tuple(LS.values()), to).items()}; px = _px(to)
    try:
        now = int(to or time.time()); t0 = now // 86400 * 86400
        for x in cz.get('long-short-ratio-history', n=len(LS), symbols=','.join(LS.values()), interval='daily', **{'from': t0, 'to': now}) or []:
            for r in x.get('history') or []:
                if r['t'] == t0: L.setdefault(x['symbol'], {})[t0] = r
    except Exception: pass
    v = {k: {ymd(t - 86400): r['l'] for t, r in (L.get(s) or {}).items()} for k, s in LS.items()}
    B = v['Binance']; D = [d for d in sorted(B) if d in px and d <= last]; d1 = D[-1]
    K = [d for d in D if d >= LS_FROM]; sv = sorted(B[d] for d in K)
    p90, p10 = sv[int(len(sv) * 0.9)], sv[int(len(sv) * 0.1)]
    hi = _events(D, B, px, lambda a, b: a < p90 <= b, LS_FROM); lo = _events(D, B, px, lambda a, b: a > p10 >= b, LS_FROM)
    rows = [[dn(d), round(px[d]), round(B[d], 1), round(v['Bybit'][d], 1) if v['Bybit'].get(d) is not None else None] for d in K][::-1][::2][::-1]
    k30 = D[-31] if len(D) > 30 else None
    return dict(date=d1, binance=round(B[d1], 1), bybit=round(v['Bybit'].get(d1), 1) if v['Bybit'].get(d1) is not None else None,
                b30=round(B[k30], 1) if k30 else None, pct=_pct(sv, B[d1]), p90=round(p90, 1), p10=round(p10, 1),
                med=round(sv[len(sv) // 2], 1), hi=dict(ev=hi[-6:], st=_stat(hi)), lo=dict(ev=lo[-6:], st=_stat(lo)), base=_base(D, px, LS_FROM),
                rows=rows, from_=LS_FROM, src='Coinalyze', link=cz.LINK,
                note='持多單的帳戶占比（帳戶數，不是部位大小）；Binance、Bybit 的 BTCUSDT 永續；只作讀值')


ESYM = tuple(s_.replace('BTC', 'ETH') for s_ in cz.SYM)   # 同樣 11 個合約的 ETH 版


def oi_eth(last, to=None):
    """槓桿在 ETH 還是 BTC（2026-11-12 使用者要求）：同樣 7 家交易所、11 個永續合約，ETH 和 BTC 各自的未平倉合計（都換成美元），
    以及 ETH 占兩者合計的比例。比例上升＝新開的槓桿比較多押在 ETH 上，通常是市場願意冒更多風險；下降＝槓桿退回 BTC。
    換成美元的日線只從 2022-09 開始。價格漲跌本身會改變比例（ETH 漲得比 BTC 多，比例就會上升），所以要和 ETH/BTC 匯率一起看。只作讀值。"""
    B = cz.daily('open-interest-history', cz.SYM, to, convert_to_usd='true'); E = cz.daily('open-interest-history', ESYM, to, convert_to_usd='true'); px = _px(to)
    tb, te = {}, {}
    for O, T in ((B, tb), (E, te)):
        for s_, h in O.items():
            for t, r in (h or {}).items(): T[ymd(t)] = T.get(ymd(t), 0) + (r['c'] or 0)
    D = [d for d in sorted(tb) if d <= last and d in te and d in px and tb[d] > 0 and te[d] > 0]
    if len(D) < 120: raise RuntimeError(f'ETH／BTC 未平倉日線太少（{len(D)} 天）')
    sh = [te[d] / (tb[d] + te[d]) * 100 for d in D]; n = len(D)
    ago = lambda v, k: v[-1 - k] if n > k else None
    pc = lambda T, k: round((T[D[-1]] / T[D[-1 - k]] - 1) * 100, 1) if n > k else None
    hi = max(range(n), key=lambda i: sh[i]); lo = min(range(n), key=lambda i: sh[i])
    return dict(date=D[-1], share=round(sh[-1], 1), chg7=round(sh[-1] - ago(sh, 7), 1), chg30=round(sh[-1] - ago(sh, 30), 1), chg90=round(sh[-1] - ago(sh, 90), 1) if n > 90 else None,
                pct=_pct(sh, sh[-1]), btc_usd_b=round(tb[D[-1]] / 1e9, 1), eth_usd_b=round(te[D[-1]] / 1e9, 1), btc30=pc(tb, 30), eth30=pc(te, 30),
                hi=dict(date=D[hi], share=round(sh[hi], 1)), lo=dict(date=D[lo], share=round(sh[lo], 1)), since=D[0], n=n,
                rows=[[dn(d), round(px[d]), round(sh[i], 2), round(tb[d] / 1e9, 2), round(te[d] / 1e9, 2)] for i, d in enumerate(D)][::-1][::2][::-1],
                src='Coinalyze', link=cz.LINK, exch=cz.exch([s_ for s_, h in E.items() if h]),
                note='ETH 永續未平倉 ÷（BTC＋ETH 永續未平倉），都換成美元；7 家交易所各 11 個合約；合約陸續上線；只作讀值')


# ---------- 2026-12-07 參考圖調查第一批（使用者：「先做第一批 5 張」）----------
def _bn_spot_long(to, frm='2018-12-01'):
    """Binance 現貨 BTCUSDT 日線成交量（顆），從 frm 起（_bn_spot 只抓到 TK_FROM）"""
    out, end = {}, int(to) * 1000 - 1
    for _ in range(6):
        u = f'https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1d&limit=1000&endTime={end}'
        r = json.loads(subprocess.run(['curl', '-sS', '--max-time', '40', u], capture_output=True, text=True).stdout or '[]')
        if not isinstance(r, list) or not r: break
        for k in r:
            if k[6] < int(to) * 1000: out[ymd(k[0] // 1000)] = float(k[5])
        end = r[0][0] - 1
        if ymd(r[0][0] // 1000) < frm: break
    return out


SV_TH, SV_DD, SV_FROM = 3, -15, '2020-01-01'   # 爆量：成交量 ≥ 一年中位數 3 倍，而且 30 天跌 15% 以上；隔 45 天才算新的一次


def spot_vol(last, to=None):
    """現貨成交量 ÷ 自己過去一年的中位數（Binance BTCUSDT＋Coinbase BTC-USD，顆）。Glassnode、CryptoQuant、K33 都用成交量看投降和枯竭。
    Binance 2022-07 到 2023-03 零手續費，那段量偏大；一年中位數會跟著墊高，影響有限。回測只算跌勢裡的爆量（30 天跌 15% 以上）"""
    import statistics as st
    to = int(to or __import__('time').time()) // 86400 * 86400
    px = _px(to); bn = _bn_spot_long(to)
    cb = {ymd(t): r['v'] for t, r in (cz.daily('ohlcv-history', ('BTCUSD.C',), to).get('BTCUSD.C') or {}).items()}
    V = {d: bn[d] + cb[d] for d in bn if d in cb and d <= last}
    D = sorted(V)
    if len(D) < 800: raise RuntimeError(f'現貨成交量資料不足（{len(D)} 天）')
    med = {D[i]: st.median(V[x] for x in D[i - 365:i]) for i in range(365, len(D))}
    K = [d for d in D if d in med and d >= SV_FROM and d in px]; r = {d: V[d] / med[d] for d in K}
    A = lambda d, k: (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()
    fw = lambda d, k: round((px[A(d, k)] / px[d] - 1) * 100, 1) if A(d, k) in px else None
    lo = lambda d, k: (lambda v: round((min(v) / px[d] - 1) * 100, 1) if len(v) > k * .9 and A(d, k) in px else None)([px[A(d, j)] for j in range(k + 1) if A(d, j) in px])
    p30 = lambda d: fw(A(d, -30), 30) if A(d, -30) in px else None
    ev, lastd = [], None
    for d in K:
        hit = r[d] >= SV_TH and (p30(d) or 0) <= SV_DD
        if hit and (lastd is None or (dt.date.fromisoformat(d) - dt.date.fromisoformat(lastd)).days > 45): ev.append(d)
        if hit: lastd = d
    E = [dict(d=d, dn=dn(d), v=round(r[d], 1), px=round(px[d]), p30=p30(d), r90=fw(d, 90), low90=lo(d, 90)) for d in ev]
    done = [e for e in E if e['r90'] is not None]
    d1 = K[-1]; top = sorted(K, key=lambda d: -r[d])[:10]
    rec = [d for d in K if dn(d) > dn(d1) - 14]; pk = max(rec, key=lambda d: r[d])
    keep = set(top) | set(ev) | set(K[-120:])
    rows = [[dn(d), round(px[d]), round(r[d], 2)] for k, d in enumerate(K) if k % 2 == 0 or d in keep]
    return dict(date=d1, v=round(r[d1], 2), vol=round(V[d1]), med=round(med[d1]), pct=_pct(list(r.values()), r[d1]), peak=dict(d=pk, v=round(r[pk], 1), px=round(px[pk])),
                top=[dict(d=d, dn=dn(d), v=round(r[d], 1)) for d in sorted(top)], low30=round(min(r[d] for d in K[-30:]), 2), ev=E,
                st=dict(n=len(done), up=sum(1 for e in done if e['r90'] > 0), med=round(st.median(e['r90'] for e in done), 1) if done else None),
                bad=[e for e in done if e['low90'] is not None and e['low90'] <= -20], base=_base(K, px, SV_FROM), th=SV_TH, dd=SV_DD, rows=rows, from_=SV_FROM,
                venues=['Binance', 'Coinbase'], src='Binance · Coinalyze', link=cz.LINK,
                note='Binance BTCUSDT＋Coinbase BTC-USD 現貨日成交量（顆）÷ 過去 365 天中位數；只作讀值')


OQ_FROM, OQ_FLUSH = '2021-02-01', -8   # 全面去槓桿：未平倉一天少 8% 以上，而且當天資金費率不是正的；隔 30 天才算新的一次
OQ = ['新多單進場', '空單回補', '多單被清', '新空單進場']; OQE = ['New longs', 'Short covering', 'Long liquidation', 'New shorts']


def oi_quad(last, to=None):
    """未平倉量（顆，oi_hist 同一組 11 個合約）和價格的 30 天變化放進四格：價漲倉增＝新多單進場、價漲倉減＝空單回補、
    價跌倉減＝多單被清、價跌倉增＝新空單進場（Coinalyze 自訂指標、CryptoQuant BaykusCharts 的讀法）。
    另外標出「全面去槓桿」的日子：未平倉一天少 8% 以上、當天資金費率（未平倉加權）不是正的。統計看各格 90 天後"""
    import statistics as st
    to = int(to or __import__('time').time()) // 86400 * 86400
    O = cz.daily('open-interest-history', cz.SYM, to); px = _px(to); tot = {}
    for s, h in O.items():
        for t, r in (h or {}).items():
            d = ymd(t)
            if d in px: tot[d] = tot.get(d, 0) + (r['c'] / px[d] if s in cz.USD else r['c'])
    F = cz.daily('funding-rate-history', tuple(FS.values()), to); FO = cz.daily('open-interest-history', tuple(FS.values()), to); w = {}
    for s in FS.values():
        for t, r in (F.get(s) or {}).items():
            oi = ((FO.get(s) or {}).get(t) or {}).get('c')
            if oi: x = w.setdefault(ymd(t), [0.0, 0.0]); x[0] += r['c'] * PER.get(s, 3) * 365 * oi; x[1] += oi
    fund = {d: v[0] / v[1] for d, v in w.items() if v[1]}
    D = [d for d in sorted(tot) if d <= last]; I = {d: i for i, d in enumerate(D)}
    ch = lambda X, d, k: (X[d] / X[D[I[d] - k]] - 1) * 100 if I[d] >= k else None
    K = [d for d in D if d >= OQ_FROM]
    Q = {d: (0 if ch(px, d, 30) >= 0 and ch(tot, d, 30) >= 0 else 1 if ch(px, d, 30) >= 0 else 2 if ch(tot, d, 30) < 0 else 3) for d in K}
    base = [_fwd(D, px, I[d]) for d in K]; bs = [x for x in base if x is not None]
    qs = []
    for q in range(4):
        v = [_fwd(D, px, I[d]) for d in K if Q[d] == q]; v = [x for x in v if x is not None]
        qs.append(dict(n=len(v), upp=round(sum(x > 0 for x in v) / len(v) * 100) if v else None, med=round(st.median(v), 1) if v else None))
    fl, lastd = [], None
    for d in K:
        hit = ch(tot, d, 1) <= OQ_FLUSH and fund.get(d, 1) <= 0
        if hit and (lastd is None or (dt.date.fromisoformat(d) - dt.date.fromisoformat(lastd)).days > 30):
            lo = [px[D[j]] for j in range(I[d], min(len(D), I[d] + 61))]
            fl.append(dict(d=d, dn=dn(d), oi1=round(ch(tot, d, 1), 1), px=round(px[d]), r90=_fwd(D, px, I[d]), low60=round((min(lo) / px[d] - 1) * 100, 1) if len(lo) > 55 else None))
        if hit: lastd = d
    d1 = K[-1]; run = 0
    for d in reversed(K):
        if Q[d] != Q[d1]: break
        run += 1
    c1 = {d: ch(tot, d, 1) for d in K}; big = min(K[-30:], key=lambda d: c1[d]); bigu = max(K[-30:], key=lambda d: c1[d])
    keep = set(K[-120:]) | {e['d'] for e in fl}
    rows = [[dn(d), round(px[d]), Q[d], round(ch(tot, d, 30), 1), round(ch(px, d, 30), 1)] for k, d in enumerate(K) if k % 2 == 0 or d in keep]
    done = [e for e in fl if e['r90'] is not None]
    return dict(date=d1, q=Q[d1], run=run, oi30=round(ch(tot, d1, 30), 1), px30=round(ch(px, d1, 30), 1), oi1=round(c1[d1], 1), fund=round(fund.get(d1, 0), 1),
                drop30=dict(d=big, v=round(c1[big], 1), f=round(fund.get(big, 0), 1)), jump30=dict(d=bigu, v=round(c1[bigu], 1)),
                quads=qs, base=dict(upp=round(sum(x > 0 for x in bs) / len(bs) * 100), med=round(st.median(bs), 1)), names=OQ, names_en=OQE,
                flush=fl, fst=dict(n=len(done), up=sum(1 for e in done if e['r90'] > 0), med=round(st.median(e['r90'] for e in done), 1) if done else None),
                th=OQ_FLUSH, rows=rows, from_=OQ_FROM, src='Coinalyze', link=cz.LINK,
                note='未平倉量（顆）和價格（Binance 永續收盤）的 30 天變化分四格；全面去槓桿＝未平倉一天少 8% 以上且資金費率不是正的；只作讀值')
