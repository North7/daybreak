# -*- coding: utf-8 -*-
"""資料停在哪一天（2026-12-20 產品檢視）。

collect.py 今天沒抓到某個來源時會沿用上一版的讀數，並在那個欄位上標 stale（最多 7 天）。但新版網站原本不顯示這件事：
12/19–12/20 FRED 擋了兩天，「BTC 對美股」幾張停在 12/16 的數字，看起來和今天的一樣。

這裡在建站時把 latest.json 裡標了 stale 的欄位找出來，對到用它的卡，在卡上記 stl（資料實際的日期）。
page.html 在卡片的標籤列和清單列顯示「資料停在 12/16」。對不到卡的欄位只記在 SITE['stale']（建站時印出來）。

欄位 → 卡：名字一樣的直接對；不一樣的寫在 CARDS。新加的卡如果資料欄位和卡名不同、來源又可能斷，在這裡補一筆。"""

CARDS = {
    'btc_vs_stocks': ['stk'], 'ndx_cap': ['stkc'], 'ndx_dd': ['ndd'], 'macro_cycle': ['netliq', 'pmi'], 'fred': ['macro'], 'dfii10': ['macro'],
    'tbill': ['staby'], 'cot': ['cot', 'etfb'], 'mining': ['miners', 'pcost', 'hashp'], 'hash_ribbons': ['hashr'], 'rates2y': ['r2y'],
    'fed_mkt': ['fedmkt'], 'fng_hist': ['fng'], 'liq_vol': ['lqv'], 'dxy_ev': ['dxyev'], 'gold_dd': ['stkg'], 'okx_ls': ['lsa'], 'bfx_margin': ['bfx'],
    'cvd_size': ['cvdsz'], 'urpd_chg': ['urpdchg'], 'sthconf': ['conf'], 'sthosc': ['sthsig'], 'usdc': ['pr-us'], 'kp': ['kp'], 'rc_liquidity': ['rlc'],
}


def find(L):
    """latest.json 裡標了 stale 的欄位 → {欄位名: 資料日期}。看到第三層（flows.fred.NASDAQCOM、flows.i19.dxy_ev）。"""
    out = {}
    def day(o): return str(o.get('date') or o.get('last_date') or o.get('stale_since') or '')[:10]
    for sec, sv in L.items():
        if sec in ('meta', 'price') or not isinstance(sv, dict): continue
        for k, o in sv.items():
            if not isinstance(o, dict): continue
            if o.get('stale'): out[k] = day(o); continue
            for k2, o2 in o.items():
                if isinstance(o2, dict) and o2.get('stale'):
                    kk = k if k == 'fred' else k2; d = day(o2)
                    if d and (kk not in out or d < out[kk]): out[kk] = d
    return out


def apply(chapters, L):
    bar = str((L.get('meta') or {}).get('bar_date') or '9999')
    st = {k: d for k, d in find(L).items() if d and d < bar}; by = {}   # 資料日期就是今天收盤那天的（每週、每月才更新的來源）不用標
    for k, d in st.items():
        for c in CARDS.get(k, [k]):
            if d and (c not in by or d < by[c]): by[c] = d
    hit = []
    for ch in chapters:
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []:
                d = by.get(c.get('k'))
                if d and not c.get('na'): c['stl'] = d; hit.append(c['k'])
    return dict(fields=st, cards=hit, unmapped=sorted(k for k in st if not any(c in hit for c in CARDS.get(k, [k]))))
