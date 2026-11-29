#!/usr/bin/env python3
"""各層地址：跟著漲，還是逢低買？（2026-11-29 回覆 session 轉來的點子，參考 Murphy 11/29 的鯨魚分群圖；使用者說「鯨魚圖要加」）

資料是 Bitview 依地址餘額分層的持幣量（和「大戶 30 日淨變化」「各層地址的持幣變化」同一份），一律用週（週日到週日）：
- 每一層的週變化（顆）和同一週的價格漲跌（%）算相關係數。正的＝價格漲的那幾週這層在加、跌的那幾週在減（跟著漲）；
  負的＝跌的那幾週在加（逢低買）。
- 三個看法：① 一年（52 週）滾動相關的走勢，三組：100 顆以下合計、100–1K、1 萬顆以上；② 各層每一年的相關（2022 起）；
  ③ 上漲週、下跌週分開，各層週變化的中位數，加上 ETF 週淨流量（顆，美國現貨 ETF，etf_src）和 1 萬顆以上那層的相關。
小於 1 顆＝長短期持有者供給合計 − 1 顆以上各層；1 萬顆以上＝10K–100K＋100K 以上。
都是同一週的相關，不是預測：沒有回測說相關翻正或翻負之後價格怎麼走。地址不等於實體，1 萬顆以上多半是交易所和託管。只作讀值。"""
import datetime as dt, statistics as st

KEYS = ('b1', 'b10', 'b100', 'b1k', 'b10k', 'b100k')
TIERS = [('lt1', [0]), ('1_10', [1]), ('10_100', [2]), ('100_1k', [3]), ('1k_10k', [4]), ('ge10k', [5, 6])]
GROUPS = [('small', [0, 1, 2]), ('mid', [3]), ('big', [5, 6])]   # 滾動相關畫的三組：100 顆以下、100–1K、1 萬顆以上
YEAR0, ROLL0, WIN = 2022, '2015-01-04', 52
_EP = dt.date(1970, 1, 1)
dn = lambda s: (dt.date.fromisoformat(s) - _EP).days


def _corr(x, y):
    if len(x) < 8: return None
    mx, my = st.mean(x), st.mean(y); sx = sum((a - mx) ** 2 for a in x); sy = sum((b - my) ** 2 for b in y)
    return None if not sx or not sy else sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy) ** .5


def build(BV, last, px=None, etf_usd=None):
    """BV＝bitview.cols(rows)（{欄: {日期: 值}}）；px＝全站統一收盤 {日期: 美元}；etf_usd＝{日期: 美國現貨 ETF 當天淨流量（美元）} 或 None。
    回傳 onchain.whales.corr；資料不夠回傳 None。"""
    if not BV or not BV.get('b1'): return None
    P = lambda d: (px or {}).get(d) or (BV.get('px') or {}).get(d)
    D = [d for d in sorted(BV['b1']) if d <= last and all(d in BV[k] for k in KEYS + ('sths', 'lths')) and P(d)]
    W = [d for d in D if dt.date.fromisoformat(d).weekday() == 6]   # 週日收盤
    if len(W) < WIN + 60: return None
    def tiers(d):
        b = [BV[k][d] for k in KEYS]; return [BV['sths'][d] + BV['lths'][d] - sum(b)] + b
    V = {d: tiers(d) for d in W}
    wk = []   # (週末日期, 價格週漲跌 %, 7 個欄位的週變化)
    for a, b in zip(W, W[1:]):
        if dn(b) - dn(a) != 7: continue
        wk.append((b, (P(b) / P(a) - 1) * 100, [V[b][q] - V[a][q] for q in range(7)]))
    ch = lambda w, ix: sum(w[2][q] for q in ix)
    # ① 52 週滾動相關
    rows = []
    for j in range(WIN - 1, len(wk)):
        if wk[j][0] < ROLL0: continue
        seg = wk[j - WIN + 1:j + 1]; r = [dn(wk[j][0]), round(P(wk[j][0]))]
        for _, ix in GROUPS:
            c = _corr([w[1] for w in seg], [ch(w, ix) for w in seg]); r.append(None if c is None else round(c, 3))
        rows.append(r)
    # ② 各層每一年的相關
    y1 = int(wk[-1][0][:4]); yrs = list(range(YEAR0, y1 + 1)); yearly = []
    for key, ix in TIERS:
        cs = []
        for y in yrs:
            seg = [w for w in wk if w[0][:4] == str(y)]
            c = _corr([w[1] for w in seg], [ch(w, ix) for w in seg]); cs.append(None if c is None else round(c, 2))
        yearly.append(dict(key=key, c=cs))
    nwk_cur = sum(1 for w in wk if w[0][:4] == str(y1))
    # ③ 上漲週、下跌週分開的中位數（今年、2022 起）
    def split(seg):
        up = [w for w in seg if w[1] > 0]; dw = [w for w in seg if w[1] < 0]
        return dict(n_up=len(up), n_dn=len(dw), tiers=[dict(key=key, up=round(st.median([ch(w, ix) for w in up])) if up else None,
                                                             dn=round(st.median([ch(w, ix) for w in dw])) if dw else None) for key, ix in TIERS])
    ud = dict(cur=split([w for w in wk if w[0][:4] == str(y1)]), all=split([w for w in wk if w[0][:4] >= str(YEAR0)]))
    # ETF：週淨流量換成顆（當天收盤），和 1 萬顆以上那層的週變化比
    etf = None
    if etf_usd:
        E = sorted(d for d in etf_usd if d <= last); e0 = E[0] if E else None
        fw = {}
        for a, b in zip(W, W[1:]):
            if e0 and a >= e0: fw[b] = sum(etf_usd[d] / P(d) for d in E if a < d <= b and P(d))
        seg = [w for w in wk if w[0] in fw]
        if len(seg) >= 20:
            big = [ch(w, [5, 6]) for w in seg]; fl = [fw[w[0]] for w in seg]
            by = []
            for y in sorted({w[0][:4] for w in seg}):
                s2 = [k for k, w in enumerate(seg) if w[0][:4] == y]
                c = _corr([fl[k] for k in s2], [big[k] for k in s2]); by.append(dict(y=int(y), c=None if c is None else round(c, 2), n=len(s2)))
            cur = [w for w in seg if w[0][:4] == str(y1)]
            up = [fw[w[0]] for w in cur if w[1] > 0]; dw = [fw[w[0]] for w in cur if w[1] < 0]
            etf = dict(since=e0, n=len(seg), corr=round(_corr(fl, big), 2), years=by, up=round(st.median(up)) if up else None, dn=round(st.median(dw)) if dw else None,
                       last=[dict(d=w[0], etf=round(fw[w[0]]), big=round(ch(w, [5, 6]))) for w in seg[-4:]])
    return dict(date=wk[-1][0], weeks=len(wk), years=yrs, nwk_cur=nwk_cur, yearly=yearly, ud=ud, etf=etf,
                now=dict(zip([g for g, _ in GROUPS], rows[-1][2:])), prev13=dict(zip([g for g, _ in GROUPS], rows[-14][2:])) if len(rows) > 14 else None,
                rows=rows, win=WIN, src='Bitview · CoinMarketCap',
                note='週日到週日；各層週變化（顆）和價格週漲跌（%）的相關係數；同一週的相關，不是預測；地址不等於實體，≥1 萬顆多為交易所與託管；只作讀值')
