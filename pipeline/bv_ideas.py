# -*- coding: utf-8 -*-
"""鏈上四項（2026-12-13 回覆 session 轉來的點子，chart-ideas.md 第 10、16＋21、1、11 則；使用者：「開始做」）。全部用 Bitview（免費、晚 1 天）。

hashp  hashprice 歷史：每 PH/s 算力一天賺多少美元＝（區塊獎勵 + 手續費，美元，7 天合計 ÷ 7）÷ 7 天平均算力。標 2018、2022 熊底的最低和歷史最低，
       拆成「價格、每天新發的幣、算力」三個倍數，回答「價格是 2022 年的兩倍，礦工為什麼更慘」。
txu    鏈上用量：每天交易筆數（7 日平均）、每筆平均手續費（美元）、手續費佔礦工收入；轉帳量（美元，7 日平均）和扣掉已公布的交易所搬家
       （exch_moves：data/exch_moves.json 裡已核對的每日數字，加上 PEND 裡待核對的）。Bitview 的轉帳量是地址層級、含找零以外的所有移動，
       不是 CoinMetrics 的「調整後轉帳量」（那個要付費）。
ulusd  全網未實現虧損的美元金額（全部、長期、短期持有者）：給 rupl 卡的「美元金額」視圖，標 2018、2022 熊市和這一輪的最高。市值變大了，絕對值不能直接比。
qsplit 公鑰已公開的供給拆開：結構性（P2PK＋Taproot，格式本身就露出公鑰）和操作性（其他：重複使用地址等，換地址就解決）；依地址持有量分六級。
失敗只是沒有那幾張卡／視圖。"""
import datetime as dt, json, os
import bv_more

E0 = dt.date(2009, 1, 1); EP = dt.date(1970, 1, 1); START = bv_more.START
TIERS = [('1_to_10_btc', '1–10 顆', '1–10 BTC'), ('10_to_100_btc', '10–100 顆', '10–100 BTC'), ('100_to_1k_btc', '100–1,000 顆', '100–1K BTC'),
         ('1k_to_10k_btc', '1,000–1 萬顆', '1K–10K BTC'), ('10k_to_100k_btc', '1 萬–10 萬顆', '10K–100K BTC'), ('over_100k_btc', '10 萬顆以上', '100K+ BTC')]
NAMES = ['price_close', 'hashrate', 'subsidy_sum_24h_usd', 'fees_sum_24h_usd', 'tx_count_sum_24h', 'transfer_volume_sum_24h', 'transfer_volume_sum_24h_usd',
         'unrealized_loss', 'sth_unrealized_loss', 'lth_unrealized_loss', 'exposed_address_supply', 'p2pk_supply', 'p2tr_supply'] + ['balance_%s_exposed_address_supply' % t for t, _, _ in TIERS]
BEARS = [('2018', '2018-11-01', '2019-03-31'), ('2022', '2022-06-01', '2023-01-31')]


def _moves():
    """已公布的交易所內部搬移：{日期: 顆數}"""
    out = {}
    try:
        C = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'exch_moves.json')))
        for k, v in C.items():
            if isinstance(v, dict):
                for d, b in (v.get('days') or {}).items(): out[d] = out.get(d, 0) + abs(b)
    except Exception: pass
    try:
        import exch_moves
        for p in exch_moves.PEND: out[p['date']] = out.get(p['date'], 0) + abs(p['btc'])
    except Exception: pass
    return out


def build(last, S=None, pxc=None):
    S = S or bv_more.fetch(NAMES); N = (dt.date.fromisoformat(last) - E0).days - START + 1
    if min(len(v) for v in S.values()) < N: raise RuntimeError(f'Bitview 還沒有 {last} 的資料')
    day = lambda i: (E0 + dt.timedelta(days=START + i)).isoformat(); dnum = lambda i: (E0 - EP).days + START + i; ix = lambda d: (dt.date.fromisoformat(d) - E0).days - START
    px = [(pxc or {}).get(day(i), v) for i, v in enumerate(S['price_close'][:N])]
    g = lambda k, i: S[k][i] if i < len(S[k]) and S[k][i] is not None else None
    a12 = ix('2012-01-01'); out = dict(date=last)
    keep = lambda a: sorted(set(range(N - 1, a - 1, -3)) | set(range(max(a, N - 400), N)))   # 近 400 天每天都留，更早每 3 天一點

    # ── hashprice ──
    hp = [None] * N; hr7 = [None] * N
    for i in range(a12, N):
        w = [(g('subsidy_sum_24h_usd', j) or 0) + (g('fees_sum_24h_usd', j) or 0) for j in range(i - 6, i + 1)]; h = [g('hashrate', j) for j in range(i - 6, i + 1)]
        if None in h or not all(h): continue
        hr7[i] = sum(h) / 7; hp[i] = sum(w) / 7 / (hr7[i] / 1e15)
    if hp[N - 1] is None: raise RuntimeError('hashprice 最新一天缺值')
    lows = []
    for nm, a, b in BEARS:
        r = [i for i in range(ix(a), ix(b) + 1) if hp[i]]; m = min(r, key=lambda i: hp[i])
        lows.append(dict(y=nm, d=day(m), v=round(hp[m], 2), px=round(px[m]), eh=round(hr7[m] / 1e18, 1), iss=round(g('subsidy_sum_24h_usd', m) / px[m])))
    atl = min((i for i in range(a12, N) if hp[i]), key=lambda i: hp[i]); c = N - 1
    iss_now = sum(g('subsidy_sum_24h_usd', j) / px[j] for j in range(c - 6, c + 1)) / 7
    l22 = lows[-1]; l22i = ix(l22['d']); iss22 = sum(g('subsidy_sum_24h_usd', j) / px[j] for j in range(l22i - 6, l22i + 1)) / 7
    out['hashp'] = dict(date=last, v=round(hp[c], 2), v30=round(hp[c - 30], 2), v365=round(hp[c - 365], 2), eh=round(hr7[c] / 1e18, 1), atl=[day(atl), round(hp[atl], 2)], lows=lows,
                        dec=dict(px=round(px[c] / l22['px'], 2), iss=round(iss_now / iss22, 2), hr=round(hr7[c] / hr7[l22i], 2), hp=round(hp[c] / l22['v'], 2)),
                        fee=round(sum(g('fees_sum_24h_usd', j) or 0 for j in range(c - 6, c + 1)) / sum((g('subsidy_sum_24h_usd', j) or 0) + (g('fees_sum_24h_usd', j) or 0) for j in range(c - 6, c + 1)) * 100, 2),
                        rows=[[dnum(i), round(px[i]), round(hp[i], 2), round(hr7[i] / 1e18, 1)] for i in keep(ix('2017-01-01')) if hp[i]],   # 2012–2016 每 PH 幾千到幾百萬美元，對數軸也會壓扁
                        note='hashprice＝（區塊獎勵 + 手續費，美元）7 天平均 ÷ 7 天平均算力（PH/s），每 PH/s 一天的收入；Bitview；只作讀值')

    # ── 鏈上用量 ──
    mv = _moves(); rows = []; rk = []
    for i in range(a12 + 7, N):
        t = [g('tx_count_sum_24h', j) for j in range(i - 6, i + 1)]; f = [g('fees_sum_24h_usd', j) for j in range(i - 6, i + 1)]; s = [g('subsidy_sum_24h_usd', j) for j in range(i - 6, i + 1)]
        v = [g('transfer_volume_sum_24h', j) for j in range(i - 6, i + 1)]
        if None in t or None in f or None in s or None in v: continue
        tx7 = sum(t) / 7; fpt = sum(f) / sum(t); fsh = sum(f) / (sum(f) + sum(s)) * 100
        tv = sum(v) / 7; tvx = sum(max(v[k] - mv.get(day(i - 6 + k), 0), 0) for k in range(7)) / 7
        rk.append((i, tx7, fpt, fsh, tv * px[i], tvx * px[i]))
    rows = [[dnum(i), round(px[i]), round(a), round(b, 2), round(f_, 2), round(u / 1e9, 2), round(x / 1e9, 2)] for i, a, b, f_, u, x in rk]
    kk = set(keep(a12)); rows = [r for r, q in zip(rows, rk) if q[0] in kk]
    pr = lambda col, v: round(sum(1 for q in rk if q[col] < v) / len(rk) * 100)
    i_, tx7, fpt, fsh, tvu, tvx = rk[-1]
    mxt = max(rk, key=lambda q: q[1])
    out['txu'] = dict(date=last, tx7=round(tx7), tx_pct=pr(1, tx7), tx_max=[day(mxt[0]), round(mxt[1])], fpt=round(fpt, 2), fpt_pct=pr(2, fpt), fsh=round(fsh, 2), fsh_pct=pr(3, fsh),
                      tv=round(tvu / 1e9, 2), tvx=round(tvx / 1e9, 2), tv_pct=pr(4, tvu), tvx_pct=pr(5, tvx), mv=[[d, round(b)] for d, b in sorted(mv.items()) if d <= last],
                      tx365=round(rk[-366][1]) if len(rk) > 366 else None, fpt365=round(rk[-366][2], 2) if len(rk) > 366 else None, rows=rows,
                      note='交易筆數、手續費、區塊獎勵、轉帳量都是 Bitview 每日合計的 7 日平均；每筆手續費＝7 天手續費 ÷ 7 天筆數；轉帳量是地址層級（不是實體歸併）；'
                           '扣掉搬家＝減去 data/exch_moves.json 和待核對清單裡已公布的交易所內部搬移（當天顆數）；百分位從 2012 年起')

    # ── 未實現虧損（美元）──
    ul = lambda k, i: g(k, i)
    a13 = ix('2013-01-01'); peaks = []
    for nm, a, b in (('2015', '2014-06-01', '2015-12-31'), ('2018', '2018-06-01', '2019-06-30'), ('2022', '2022-01-01', '2023-06-30'), ('now', '2024-01-01', last)):
        r = [i for i in range(ix(a), min(ix(b), N - 1) + 1) if ul('unrealized_loss', i)]
        m = max(r, key=lambda i: ul('unrealized_loss', i)); peaks.append(dict(y=nm, d=day(m), v=round(ul('unrealized_loss', m) / 1e9, 1), lth=round((ul('lth_unrealized_loss', m) or 0) / 1e9, 1), px=round(px[m])))
    c = N - 1; u0, ul0, us0 = ul('unrealized_loss', c), ul('lth_unrealized_loss', c), ul('sth_unrealized_loss', c)
    out['ulusd'] = dict(date=last, v=round(u0 / 1e9, 1), lth=round(ul0 / 1e9, 1), sth=round(us0 / 1e9, 1), v30=round(ul('unrealized_loss', c - 30) / 1e9, 1), peaks=peaks,
                        rows=[[dnum(i), round(px[i]), round(ul('unrealized_loss', i) / 1e9, 2), round((ul('lth_unrealized_loss', i) or 0) / 1e9, 2), round((ul('sth_unrealized_loss', i) or 0) / 1e9, 2)] for i in keep(a13) if ul('unrealized_loss', i) is not None],
                        note='全部還沒賣的幣照當天價格算、買入成本高於現價的那些，帳面虧了多少美元（Bitview unrealized_loss，長期／短期持有者以 155 天分）；十億美元')

    # ── 公鑰已公開的供給拆開 ──
    ex, pk, tr = g('exposed_address_supply', c), g('p2pk_supply', c), g('p2tr_supply', c)
    tiers = [dict(k=t, zh=z, en=e, v=round(g('balance_%s_exposed_address_supply' % t, c) or 0)) for t, z, e in TIERS]
    sub1 = ex - sum(t['v'] for t in tiers)
    qrows = []
    for i in keep(ix('2018-01-01')):
        e_, p_, t_ = g('exposed_address_supply', i), g('p2pk_supply', i), g('p2tr_supply', i) or 0
        if e_ and p_: qrows.append([dnum(i), round(px[i]), round(p_ + t_), round(e_ - p_ - t_), round(p_), round(t_)])
    c30 = c - 30
    st30 = (g('p2pk_supply', c) + g('p2tr_supply', c)) - (g('p2pk_supply', c30) + g('p2tr_supply', c30))
    op30 = (ex - g('p2pk_supply', c) - g('p2tr_supply', c)) - (g('exposed_address_supply', c30) - g('p2pk_supply', c30) - g('p2tr_supply', c30))
    out['qsplit'] = dict(date=last, ex=round(ex), st=round(pk + tr), p2pk=round(pk), p2tr=round(tr), op=round(ex - pk - tr), st30=round(st30), op30=round(op30),
                         tiers=[dict(k='lt1', zh='1 顆以下', en='Under 1 BTC', v=round(sub1))] + tiers, rows=qrows,
                         note='結構性＝P2PK＋P2TR（Taproot）：格式本身就把公鑰寫在鏈上，只能把幣搬到別的格式才解；操作性＝其他公鑰已公開的（多半是重複使用的地址），換新地址就解；'
                              '持有量分級是 Bitview 依地址餘額分的（地址層級，不是實體）')
    return out
