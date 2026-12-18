# -*- coding: utf-8 -*-
"""2026-12-07 參考圖調查第一批（使用者：「先做第一批 5 張」）裡的兩張鏈上圖，都用 Bitview（免費、地址層級，不是實體歸併）：

1 qexp 公鑰已公開的供給（Exposed Supply）：放在公鑰已經在鏈上公開的地址裡的幣（P2PK、重複使用的地址、Taproot 等），
  量子電腦如果能從公鑰推回私鑰，這些幣最先受影響。2026-12 初「量子破解」的恐慌是一波下跌的理由之一（Glassnode、Capriole、Checkonchain 都在講）。
  這張回答：老幣（尤其 P2PK＝中本聰時代的付款格式）是在賣，還是搬到新地址。
  量會因為交易所、託管搬錢包大幅變動（2026-12-06 一天少 30 萬顆，幾乎全部是一個持有 10 萬顆以上的地址搬走），只說明搬動，不指方向。
2 spl 花出去的幣：獲利 vs 虧損（顆）：每天被花出去的幣裡，以低於買入成本花出的佔多少（7 天合計）。
  Glassnode 的 Spent Output Price Distribution 的算法；和「已實現損益比」（金額）不同，這張算的是顆數，看虧本賣的人有多普遍。
  交易所和託管自己搬幣也會算進去，2025 年以後整體偏高。回測：高讀數不是底部訊號（見 build 裡的事件統計），只作讀值。"""
import datetime as dt, statistics as st
import bv_more

NAMES = ['price_close', 'exposed_address_supply', 'exposed_address_supply_share', 'p2pk_supply', 'balance_over_100k_btc_exposed_address_supply',
         'transfer_volume_in_profit_sum_24h', 'transfer_volume_in_loss_sum_24h']
E0 = dt.date(2009, 1, 1); EP = dt.date(1970, 1, 1); START = bv_more.START
SPL_TH = 52   # 7 天虧損佔比的事件門檻（%）：回落到門檻 6 個百分點以下才算新的一次


def build(last, S=None, pxc=None):
    S = S or bv_more.fetch(NAMES); N = (dt.date.fromisoformat(last) - E0).days - START + 1
    if min(len(v) for v in S.values()) < N: raise RuntimeError(f'Bitview 還沒有 {last} 的資料')
    day = lambda i: (E0 + dt.timedelta(days=START + i)).isoformat(); dnum = lambda i: (E0 - EP).days + START + i; ix = lambda d: (dt.date.fromisoformat(d) - E0).days - START
    px = [(pxc or {}).get(day(i), v) for i, v in enumerate(S['price_close'][:N])]
    a12 = ix('2012-01-01'); a17 = ix('2017-01-01')
    samp = lambda a, keep=(): sorted(set(range(N - 1, a - 1, -4)) | set(range(max(a, N - 120), N)) | {i for i in keep if a <= i < N})
    fw = lambda i, k: round((px[i + k] / px[i] - 1) * 100, 1) if i + k < N and px[i + k] and px[i] else None
    low = lambda i, k: round((min(p for p in px[i:i + k + 1] if p) / px[i] - 1) * 100, 1) if i + k < N else None
    stat = lambda v: (lambda w: dict(n=len(w), up=sum(1 for x in w if x > 0), med=round(st.median(w), 1) if w else None))([x for x in v if x is not None])

    # ── 1 公鑰已公開的供給 ──
    ex, sh, pk, big = S['exposed_address_supply'], S['exposed_address_supply_share'], S['p2pk_supply'], S['balance_over_100k_btc_exposed_address_supply']
    if not ex[N - 1] or not pk[N - 1]: raise RuntimeError('Bitview 公鑰已公開的供給最新一天缺值')
    ok = [i for i in range(a12, N) if ex[i] and ex[i - 7]]
    c7 = {i: ex[i] - ex[i - 7] for i in ok}
    d1 = sorted(((ex[i] - ex[i - 1], i) for i in range(a12, N) if ex[i] and ex[i - 1]))[:8]   # 一天少最多的幾次
    pk7 = {i: pk[i] - pk[i - 7] for i in range(a12, N) if pk[i] and pk[i - 7]}
    pkw = sorted(pk7.values()); cur7 = c7[N - 1]; cpk7 = pk7[N - 1]
    big7 = (big[N - 1] - big[N - 8]) if big[N - 1] is not None and big[N - 8] is not None else None
    jump = min(range(N - 7, N), key=lambda i: ex[i] - ex[i - 1])
    qexp = dict(date=day(N - 1), supply=round(ex[N - 1]), share=round(sh[N - 1], 2), share_1y=round(sh[N - 366], 2), p2pk=round(pk[N - 1]),
                chg7=round(cur7), chg30=round(ex[N - 1] - ex[N - 31]), chg365=round(ex[N - 1] - ex[N - 366]), pct7=round(sum(1 for v in c7.values() if v < cur7) / len(c7) * 100, 1),
                p2pk_chg7=round(cpk7), p2pk_rank=sum(1 for v in pkw if v < cpk7) + 1, p2pk_n=len(pkw),
                big_chg7=None if big7 is None else round(big7), jump=dict(d=day(jump), v=round(ex[jump] - ex[jump - 1])),
                drops=[dict(d=day(i), dn=dnum(i), v=round(v), px=round(px[i])) for v, i in d1],
                rows=[[dnum(i), round(px[i]), round(ex[i] / 1e6, 3), round(sh[i], 2), round(pk[i] / 1e6, 3)] for i in samp(a12, [i for _, i in d1]) if ex[i] and pk[i] and px[i]],
                src='Bitview', note='公鑰已在鏈上公開的地址裡的幣（P2PK、重複使用的地址、Taproot 等），地址層級；交易所和託管搬錢包會讓它大幅變動；只作讀值')
    # 每週變化（2026-12-09 使用者看 Glassnode「曝險供給一週少 34.1 萬，2011 年以來最多」後：「兩個都加」）：從最新一天往回每 7 天一根，不重疊
    wi = [i for i in range(N - 1, a12 + 7, -7) if ex[i] and ex[i - 7]][::-1]
    wk = {i: ex[i] - ex[i - 7] for i in wi}
    wtop = sorted(wi[:-1], key=lambda i: wk[i])[:4]   # 這週以外少最多的幾週
    qexp['wk'] = dict(rows=[[dnum(i), round(px[i]), round(wk[i])] for i in wi if px[i]], cur=round(wk[N - 1]) if N - 1 in wk else None,
                      rank=sum(1 for i in wi if wk[i] < wk[wi[-1]]) + 1, n=len(wi), top=[dict(d=day(i), dn=dnum(i), v=round(wk[i])) for i in wtop],
                      n_big=sum(1 for i in wi[:-1] if wk[i] <= -100000))
    # P2PK 一週減少的排名：比這次少得更多的上一次在哪天
    prev = [i for i in pk7 if pk7[i] <= cpk7 and i < N - 30]
    qexp['p2pk_prev'] = day(max(prev)) if prev else None
    # 2026-12-18 單日少 5 萬顆以上的每一天（move_days.py 拿它配長期持有者虧損的大額批次，標疑似搬錢包日）
    qexp['big1d'] = [[day(i), round(ex[i] - ex[i - 1])] for i in range(a12, N) if ex[i] and ex[i - 1] and ex[i] - ex[i - 1] <= -50000]

    # ── 2 花出去的幣：獲利 vs 虧損 ──
    P, L = S['transfer_volume_in_profit_sum_24h'], S['transfer_volume_in_loss_sum_24h']
    def share(i):
        a = sum(L[j] or 0 for j in range(i - 6, i + 1)); b = sum(P[j] or 0 for j in range(i - 6, i + 1))
        return a / (a + b) * 100 if a + b > 0 else None
    K = [i for i in range(a12, N) if px[i]]; s7 = {i: share(i) for i in K}; K = [i for i in K if s7[i] is not None]
    cur = s7[N - 1]; vals = [s7[i] for i in K]
    yr = {}
    for i in K: y = day(i)[:4]; yr[y] = max(yr.get(y, i), i, key=lambda q: s7[q])
    ev, arm = [], True
    for i in K:
        if arm and s7[i] >= SPL_TH: ev.append(i); arm = False
        if s7[i] < SPL_TH - 6: arm = True
    evs = [dict(d=day(i), dn=dnum(i), v=round(s7[i], 1), px=round(px[i]), r90=fw(i, 90), low90=low(i, 90)) for i in ev]
    e25 = [e for e in evs if e['d'] >= '2025-01-01']
    lp = sum(L[j] or 0 for j in range(N - 7, N)) / max(1, sum(P[j] or 0 for j in range(N - 7, N)))
    spl = dict(date=day(N - 1), v=round(cur, 1), v30=round(s7[N - 31], 1), ratio=round(lp, 2), pct=round(sum(1 for v in vals if v < cur) / len(vals) * 100, 1),
               hi=dict(d=day(max(K, key=lambda i: s7[i])), v=round(max(vals), 1)), years=[dict(y=y, d=day(i), v=round(s7[i], 1)) for y, i in sorted(yr.items())],
               th=SPL_TH, ev=evs, st=stat([e['r90'] for e in evs]), st25=stat([e['r90'] for e in e25]), worst=stat([e['low90'] for e in evs]),
               base=stat([fw(i, 90) for i in K]), med_all=round(st.median(vals), 1), med_pre25=round(st.median(s7[i] for i in K if day(i) < '2025-01-01'), 1), med_25=round(st.median(s7[i] for i in K if day(i) >= '2025-01-01'), 1),
               rows=[[dnum(i), round(px[i]), round(s7[i], 1), (lambda a, b: round(a / (a + b) * 100, 1) if a + b > 0 else None)(L[i] or 0, P[i] or 0)]   # 第 4 欄＝當天（D1）；最近 400 天每天都留
                     for i in sorted(set(samp(a12, ev + list(yr.values()))) | set(range(max(a12, N - 400), N)))],
               src='Bitview', note='每天花出去的幣（顆）裡，花出時價格低於它上次移動時價格的佔比，7 天合計；包含交易所和託管自己搬幣；只作讀值')
    for k in ('base', 'st', 'st25', 'worst'):
        if spl[k]['n']: spl[k]['upp'] = round(spl[k]['up'] / spl[k]['n'] * 100)
    return dict(qexp=qexp, spl=spl)
