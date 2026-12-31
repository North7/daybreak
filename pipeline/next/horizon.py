# -*- coding: utf-8 -*-
"""每張圖的看法管多久（2026-12-06 使用者：「指標可以分出決定的是短期還是長期嗎？」→「照這個做」）。

s＝短線（幾天到幾週）：槓桿、選擇權、成交、掛單、溢價；回測看 7–30 天。
m＝中線（1–3 個月）：資金流、持有者換手、認賠；回測多看 90 天。
l＝長線（週期，半年以上）：估值、週期位置；回測看一年。
有回測的照回測看的天數分；沒有回測的照指標本身的時間窗。跨兩個尺度的，歸到看法真正依據的那一個。
有爭議就改這張表，畫面不用動。新圖要在這裡加一筆，不然看法膠囊不會標時間長度（apply 回傳 missing）。"""

HR = {}
for _h, _ks in (
    ('s', 'fh basis oih oieth lsa bfx hlw lqv vol ivt orng oi prem pcr fng wiki '
          'svd cvdsz tk pr-us pr-neg pr-perp kp pr-asia usdt-usd exflow etf '
          'sthgap liq book bookimb gex strike k20 legs urpdchg sthsig pnlr conf fedmkt jpy dvix move loan'),
    ('m', 'etf20 etfb cot stab ssro ad dmd rcliq whale whalet whstrip whcorr lthnet lsrchg sthd exch capflow grad supliq dorm '
          'sopr soprf rpl rloss npl lthrl lthpk lthvs agepl ssr sec mom oldc pullback sx profit '
          'regime regc stage ma50 wkst r2y crd mnav strc ibsi hashp txu gliq macro stk netliq miners hashr agecost cohort levels urpd conc tiercost etfcost dd '
          'stkc ndd staby rlossr volspk oldpl '
          'qexp spl svol basis3m oiq dxyev'),   # 2026-12-07 拆出來的卡（layout.py）
    ('l', 'dawn dawnc avgd avgdc hnupl rup rupl aviv rrisk pl p6 p6v p20 radar radarv pi tm tmh lthloss npl365 psx cvdd vddm mvrvh mvrvb '
          'cyccmp path long mon pcost quant floors pnlb rlc pmi treasury agex simd capeff mrsi wma yrs blist stkg mbars awloss fedx wkbuy'),   # capeff 2026-12-08 補（每輪資金效率：比的是整輪）
):
    for _k in _ks.split(): HR[_k] = _h


def apply(chapters):
    """每張卡（含其他頁的複本）加 hr，「我們的看法」那一項也加，給看法膠囊和找圖用"""
    n, miss = 0, set()
    for ch in chapters:
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []:
                k = c.get('k'); h = HR.get(k)
                y = c.get('say') or {}; v = next((q for q in y.get('items') or [] if q.get('view')), None)
                if not h:
                    if v and not c.get('na'): miss.add(k)
                    continue
                c['hr'] = h; n += 1
                if v: v['hr'] = h
    return dict(tagged=n, missing=sorted(miss))
