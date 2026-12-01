#!/usr/bin/env python3
"""穩定幣供應比率（Stablecoin Supply Ratio，SSR）震盪指標（2026-12-01 使用者看了貝格先生引用的 Glassnode「SSR Oscillator」後說「加這個指標」）。

SSR ＝ BTC 市值 ÷ 美元穩定幣總市值（CoinMetrics 市值；DefiLlama 全部美元穩定幣流通量，和「穩定幣總供給」卡同一份）。
SSR 低＝穩定幣相對 BTC 多，場邊的錢能買的比較多；SSR 高＝相反。
震盪指標＝（今天的 SSR − 近 200 天 SSR 平均）÷ 近 200 天 SSR 標準差，也就是 SSR 在自己 200 天布林通道（200, 2）裡的位置；
±2 就是通道的上下緣。小於 0（藍）＝比近 200 天便宜，大於 0（紅）＝比近 200 天貴。和 Glassnode 的圖逐段對過形狀（2025-11 約 −3、2026-10 初轉正、11 月掉回 −1 附近）。
Glassnode 的穩定幣名單不同，數值不會完全一樣。這是中期的相對位置，不是週期底部指標。

回測（2019-11 起，CoinMetrics 收盤；DefiLlama 的穩定幣在那之前不到 10 億美元，前 200 天拿來算第一個平均）：
- 小於 0 的日子 90 天後上漲 57%、中位數 +9.9%；任一天 58%、+7.3%：上漲機率一樣，只是中位數高一點。
- 由上往下穿過 0（回到門檻上方 0.5 以上才算新的一次）10 次：90 天後 7 次上漲、中位數 +13.5%；2021-04、2021-11、2025-08 三次 90 天跌 19–42%。
- 短期：指標和之後 7／14／30／90 天漲跌的排序相關 0.01–0.03；+2 以上 30 天後上漲 68%（任一天 55%），−1～0 只有 48%，沒有「越便宜越漲」。
- 穿過 −1：9 次裡 5 次上漲、中位數 +18%（2021-04 −45%、2025-09／10 兩次 −20%）；穿過 −2：8 次裡 4 次上漲、+5.5%。越深不代表越好。只作讀值。"""
import bisect, datetime as dt, statistics as st

WIN = 200
_EP = dt.date(1970, 1, 1)
dn = lambda s: (dt.date.fromisoformat(s) - _EP).days


def build(sc, cm, last, px=None, step=2):
    """sc：[(日期, 穩定幣美元)]（collect.py G9a）；cm：CoinMetrics [(日期, 價格, MVRV, 市值, 流通量, 交易所)]；px：全站統一收盤"""
    MC = {r[0]: r[3] for r in cm if r[3]}; P0 = {r[0]: r[1] for r in cm}
    P = lambda d: (px or {}).get(d) or P0.get(d)
    S = dict(sc)
    D = [d for d in sorted(S) if d <= last and d in MC and S[d] and S[d] > 1e9 and P(d)]
    if len(D) < WIN + 400: return None
    ssr = [MC[d] / S[d] for d in D]; osc = {}
    for i in range(WIN - 1, len(D)):
        w = ssr[i - WIN + 1:i + 1]; m = sum(w) / WIN; sd = (sum((x - m) ** 2 for x in w) / WIN) ** .5
        if sd: osc[D[i]] = (ssr[i] - m) / sd
    O = [d for d in D if d in osc]; d1 = O[-1]
    def fw(d, k):
        t = (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat(); j = bisect.bisect_left(O, t)
        return (P(O[j]) / P(d) - 1) * 100 if j < len(O) and dn(O[j]) - dn(t) <= 3 else None
    def stat(v):
        v = [x for x in v if x is not None]
        return dict(n=len(v), up=sum(1 for x in v if x > 0), upp=round(sum(1 for x in v if x > 0) / len(v) * 100) if v else None, med=round(st.median(v), 1) if v else None)
    def cross(th):
        ev, arm = [], osc[O[0]] >= th   # 資料第一天就在線下的不算一次「穿過」
        for d in O:
            if arm and osc[d] < th: ev.append(d); arm = False
            if osc[d] >= th + .5: arm = True   # 回升到門檻上方 0.5 以上，才算新的一次
        return [dict(d=d, x=dn(d), v=round(osc[d], 2), px=round(P(d)), r90=None if fw(d, 90) is None else round(fw(d, 90)), r180=None if fw(d, 180) is None else round(fw(d, 180))) for d in ev]
    run = 0
    for d in reversed(O):
        if (osc[d] < 0) == (osc[d1] < 0): run += 1
        else: break
    keep = {O[-1]} | set(O[-120:])
    rows = [[dn(d), round(P(d)), round(osc[d], 2), round(ssr[D.index(d)], 2)] for k, d in enumerate(O) if k % step == 0 or d in keep]
    c0, c1, c2 = cross(0), cross(-1), cross(-2)
    return dict(date=d1, v=round(osc[d1], 2), ssr=round(ssr[-1], 2), v30=round(osc[O[-31]], 2), run=run, blue=osc[d1] < 0, since=O[0],
                lo365=round(min(osc[d] for d in O[-365:]), 2), hi365=round(max(osc[d] for d in O[-365:]), 2),
                base90=stat([fw(d, 90) for d in O]), blue90=stat([fw(d, 90) for d in O if osc[d] < 0]), red90=stat([fw(d, 90) for d in O if osc[d] >= 0]),
                x0=c0, x1=c1, x2=c2, s0=stat([e['r90'] for e in c0]), s1=stat([e['r90'] for e in c1]), s2=stat([e['r90'] for e in c2]),
                rows=rows, src='CoinMetrics · DefiLlama',
                note='SSR＝BTC 市值 ÷ 美元穩定幣總市值；震盪＝（SSR − 200 天平均）÷ 200 天標準差；小於 0 比近 200 天便宜；同一週期內的相對位置，不是底部指標；只作讀值')
