#!/usr/bin/env python3
"""掛單簿買賣比的每日歷史（2026-12-01 使用者看了 Glassnode「深度掛單簿偏買方」後問「可以加圖嗎」「感覺對短期想操作的人有幫助」）。

掛單簿每天 00:05 UTC 只拍一張快照（collect.py G5，orderbook_viz），網站原本只放當天那張；這裡每天把三個比例存成一列，累積成走勢：
- 現貨 ±15%：Coinbase、Bitstamp、Gemini、Bitfinex 四家現貨，現價上下 15% 內（買方 − 賣方）÷（買方＋賣方），%。
- 全部 ±15%：再加 Deribit、Kraken 期貨、Hyperliquid 三家永續。
- 全部 ±5%：近價那一段。
快取在 pipeline/coc_cache/ob_hist.json（daily.yml 會一起 commit）。2026-10-07 到 12-01 是從 git 裡每天的 data/latest.json 回補的（同一套七家、同一個算法）。
掛單可以隨時撤，離價格越遠越容易撤；一天一張快照，盤中變化看不到。只作讀值。"""
import json, os

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coc_cache', 'ob_hist.json')


def row(ob):
    """orderbook_viz（或 latest.json 的 orderbook）→ [日期, 中價, 現貨±15%, 全部±15%, 全部±5%, 買±15%, 賣±15%, 現貨買±15%, 現貨賣±15%]；金額是百萬美元"""
    w = ob.get('wide') or {}; mid = ob.get('mid'); V = w.get('venues') or []; meta = ob.get('meta') or {}
    if not w.get('rows') or not mid or not V: return None
    spot = [i for i, v in enumerate(V) if (meta.get(v) or {}).get('kind') == 'spot']
    def side(sd, pct, idx):
        lo, hi = mid * (1 - pct / 100), mid * (1 + pct / 100)
        return sum(sum(r[2][i] for i in idx) for r in w['rows'] if r[1] == sd and (r[0] >= lo if sd == 'b' else r[0] < hi))
    def imb(b, a): return round((b - a) / (b + a) * 100, 1) if b + a else None
    al = range(len(V))
    b15, a15, sb, sa, b5, a5 = side('b', 15, al), side('a', 15, al), side('b', 15, spot), side('a', 15, spot), side('b', 5, al), side('a', 5, al)
    return [ob['ts'][:10], round(mid), imb(sb, sa), imb(b15, a15), imb(b5, a5), round(b15, 1), round(a15, 1), round(sb, 1), round(sa, 1)]


def load():
    try: return json.load(open(PATH))
    except Exception: return dict(rows=[])


def update(ob, last=None):
    """把今天的快照寫進快取，回傳全部列。
    2026-12-04：日期改記收盤日 last（原本記快照當天＝收盤日隔天，整張圖比價格和其他圖晚一天；舊列第一次跑時整批往前挪一天，見 day_end 旗標）；
    收盤後 3 小時以後的重跑不覆寫已有的那筆（見 snapday.py）"""
    import snapday, datetime as dt
    r = row(ob); H = load(); dirty = False
    if not H.get('day_end'):
        H['rows'] = [[(dt.date.fromisoformat(x[0]) - dt.timedelta(days=1)).isoformat()] + x[1:] for x in H.get('rows') or []]; H['day_end'] = 1; dirty = True
    if r and last: r[0] = last
    if r and snapday.keep(any(x[0] == r[0] for x in H['rows']), r[0]): r = None
    if r:
        H['rows'] = [x for x in H['rows'] if x[0] != r[0]] + [r]; H['rows'].sort(key=lambda x: x[0]); dirty = True
    if dirty:
        H['cols'] = ['date', 'mid', 'spot15', 'all15', 'all5', 'bid15', 'ask15', 'spot_bid15', 'spot_ask15']
        json.dump(H, open(PATH, 'w'), separators=(',', ':'))
    return H['rows']
