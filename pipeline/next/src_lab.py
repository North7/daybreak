# -*- coding: utf-8 -*-
"""卡片右上那一行的資料來源標籤（例：Coinalyze · 11/15）。
2026-11-17 舊版網站刪除前，這些標籤是從舊版面板抽出來的；這裡凍結了當時的寫法（src.json），{d} 每天換成資料日（meta.bar_date）。
快照時間、持倉日這類不是資料日的，在 dyn() 裡從 latest.json 算。卡片自己已經有 src 的（各頁 *_data.py 設的）不動。"""
import json, os, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = json.load(open(os.path.join(HERE, 'src.json'), encoding='utf-8'))
def _md(d): return '%d/%d' % (int(d[5:7]), int(d[8:10]))
def _mdd(d): return d[5:10]   # '11-16'
def dyn(L):
    out = {}
    def put(k, f):
        try: out[k] = f()
        except Exception: pass
    fl, dv = L.get('flows') or {}, L.get('deriv') or {}
    put('stk', lambda: ('FRED · Kraken · %s' % _md(fl['btc_vs_stocks']['date']),) * 2)
    put('cot', lambda: ('CFTC · 每週兩次 · %s 持倉' % _md(fl['cot']['date']), 'CFTC · twice weekly · positions as of %s' % _md(fl['cot']['date'])))
    put('ivt', lambda: ('Deribit 標記隱含波動 · 價平 · 快照 %s UTC' % dv['ivterm']['ts'], 'Deribit mark IV · at the money · snapshot %s UTC' % dv['ivterm']['ts']))
    put('liq', lambda: ('Coinalyze · %d 家交易所永續 · 快照 %s %s UTC' % (len(dv['liq_heat']['model']['exch']), _md(dv['liq_heat']['asof']), dv['liq_heat']['asof'][11:16]),
                        'Coinalyze · perpetuals on %d exchanges · snapshot %s %s UTC' % (len(dv['liq_heat']['model']['exch']), _md(dv['liq_heat']['asof']), dv['liq_heat']['asof'][11:16])))
    put('gex', lambda: ('Deribit · %s %s UTC' % (_mdd(dv['gex']['ts']), dv['gex']['ts'][11:16]),) * 2)
    put('bookimb', lambda: ('7 個交易所 · 每天 00:05 UTC 快照 · %s 起' % _mdd(L['orderbook']['hist'][0][0] + 'T'), '7 venues · daily 00:05 UTC snapshot · since %s' % L['orderbook']['hist'][0][0]))
    put('book', lambda: ('%d 個交易所 · ±15%% · 快照 %s %s UTC' % (len(L['orderbook']['meta']) - 1, _mdd(L['orderbook']['ts']), L['orderbook']['ts'][11:16]),
                         '%d exchanges · ±15%% · snapshot %s %s UTC' % (len(L['orderbook']['meta']) - 1, _mdd(L['orderbook']['ts']), L['orderbook']['ts'][11:16])))
    def strike():
        s = dv['viz']['options']['strikes']; pc = dv['pcr']; px = L['price']['bar']['c']; mp = s['maxpain']
        c, p = pc['oi_call'] * px / 1e9, pc['oi_put'] * px / 1e9
        return ('%s · Max Pain %dK · 全部到期：買權 %.1fB／賣權 %.1fB 美元' % (_md(s['expiry']), round(mp / 1000), c, p), '%s · Max Pain %dK · all expiries: calls $%.1fB / puts $%.1fB' % (_md(s['expiry']), round(mp / 1000), c, p))
    put('strike', strike)
    put('path', lambda: ('每月底重估 · 下次 %s' % L['cycle']['model']['next_review'], 'Re-estimated at each month-end · next %s' % L['cycle']['model']['next_review']))
    return out
def _last(o):
    """這張卡（或這個檢視）自己資料的最後一天（列的第一欄是 1970 起的日數）；找不到回 None"""
    r = o.get('rows')
    if isinstance(r, list) and r and isinstance(r[-1], list) and r[-1] and isinstance(r[-1][0], (int, float)) and 10000 < r[-1][0] < 30000: return int(r[-1][0])
def _iso(n): return (dt.date(1970, 1, 1) + dt.timedelta(days=n)).isoformat()
def apply(X, L):
    """X＝{圖代號: 卡片}；回傳補上的張數。
    2026-12-04 使用者（「感覺很多指標的數據都是錯的」）：{d} 原本一律換成網站收盤日，鏈上卡資料晚一天時標籤卻寫今天。
    改成每張卡（檢視）自己資料的最後一天，比收盤日晚的才用它；最新一天是 Bitview 接上的（meta.bitview_fill），來源名稱後面加「＋Bitview」"""
    bar = L['meta']['bar_date']; D = dyn(L); n = 0
    bf = L['meta'].get('bitview_fill') or {}
    fill = {'CoinMetrics': set(bf.get('cm') or []), 'bitcoin-data': set(x for k_, v in bf.items() if k_ != 'cm' for x in v)}
    def lab(o, c, t):
        n_ = _last(o) or _last(c) or max([_last(m) or 0 for m in c.get('modes') or []] or [0]) or None
        own = _iso(n_) if n_ else bar
        d = own if own < bar else bar
        for nm, ds in fill.items():
            if d in ds and 'Bitview' not in t[0]: t = tuple(x.replace(nm, nm + '＋Bitview', 1) for x in t)
        return tuple(x.replace('{d}', _md(d)) for x in t)
    for k, c in X.items():
        for m in c.get('modes') or []:   # 2026-11-17 檢視自己的來源（例：已實現獲利 ÷ 虧損的「一年」是 Bitview）
            if m.get('src'): m['src'], m['srce'] = lab(m, c, (m['src'], m.get('srce') or m['src']))
        if c.get('src'):   # 2026-11-20 卡片自己帶的來源（例：已實現獲利 ÷ 虧損整張改 Bitview）也換日期
            if '{d}' in c['src']: c['src'], c['srce'] = lab(c, c, (c['src'], c.get('srce') or c['src']))
            continue
        t = D.get(k) or SRC.get(k)
        if not t: continue
        c['src'], c['srce'] = lab(c, c, t) if '{d}' in t[0] else t; n += 1
    return n
