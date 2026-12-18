# -*- coding: utf-8 -*-
"""疑似搬錢包日（2026-12-18 使用者「照建議做」；長文 session 回報 12/16、12/17 長期持有者已實現虧損被交易所搬冷錢包灌大）。

起因：12/16、12/17 長期持有者單日已實現虧損 42.4 億、53.6 億美元（2017 年以來第 2、第 1），全網 12/17 是 101 億。
逐區塊拆開，80%、85% 集中在少數區塊的大額批次（lth_blocks.py），一般區塊和平常一樣；
同一天「公鑰已曝光的供給」少 19.6 萬、37.8 萬顆（有紀錄以來單日最多），鏈上是一個舊地址把整包 800–2,000 顆轉到全新地址。
原本的兩個排除都沒抓到：lth_shuffle 要長期持有者佔全網虧損 ≥ 90%（12/17 短期持有者同一天真的在認賠，只佔 53%）；
cohort_urpd.transfers 要遠離現價的格子大量流出（這批幣的成本離現價不遠）。

規則（兩個條件都要，都只用 Bitview 自己的資料）：
- 公鑰已曝光的供給單日少 ≥ QX 顆（換地址的動作：從公鑰已公開的地址搬到新地址）；
- 那天長期持有者已實現虧損 ≥ MIN 美元，而且 ≥ SHARE 集中在單一區塊的大額批次（lth_blocks.py 的門檻）。
2015 年起符合的：2020-01-14、2022-11-28，和 2026-12 的 12/10（Upbit）、12/12、12/16、12/17（12/05 暴跌那天批次只佔 5%，不算；12/06 Binance 公告的搬移 exch_moves 已經扣掉，不再標）。
這是用形狀猜的：2022-11-28（FTX 之後）可能有真的被迫賣出。所以只標出來、另給一個扣掉大額批次的讀數，不從原始數列裡拿掉，看法也不因此改。"""

QX, SHARE, MIN = 100000, 0.6, 1e8


def flags(big1d, lblk, rloss=None, known=None, px=None, kbtc=None):
    """big1d：[[日期, 公鑰已曝光供給單日變化（顆）]]（只要大跌的那幾天）；lblk：{日期: (長期持有者當天合計, 大額批次)}（美元）；
    rloss：{日期: 全網已實現虧損（美元）}，給了就算扣掉批次之後的全網數字。
    known：{日期: 已經由 exch_moves.fix_bv 從 Bitview 數列扣掉的長期持有者虧損（美元）}：交易所公告的搬移已經扣過，先從逐區塊的合計和批次裡拿掉再判斷（12/06 Binance 就不會再標一次）。px：{日期: 收盤}；kbtc：{日期: 交易所公告、已經扣掉的顆數}。
    回傳 [dict(date, qx, lth_m, batch_m, share, rl_m, ex_m, px, btc, cost)]，照日期排；btc＝公鑰已曝光供給少掉的顆數扣掉已知搬移，cost＝推算的原本成本（收盤＋大額批次虧損 ÷ btc）。
    2026-12-18 使用者「都是1」：籌碼分布、籌碼搬家、成本線、長短期持有者也標出來，要用 px／btc 推算扣掉之後的讀數"""
    out = []
    for d, q in big1d or []:
        if q > -QX or d not in (lblk or {}): continue
        k = (known or {}).get(d) or 0; t, b = max(0, (lblk[d][0] or 0) - k), max(0, (lblk[d][1] or 0) - k)
        if t < MIN or b < SHARE * t: continue
        x = dict(date=d, qx=round(q), lth_m=round(t / 1e6), batch_m=round(b / 1e6), share=round(b / t * 100))
        r = (rloss or {}).get(d)
        if r: x.update(rl_m=round(r / 1e6), ex_m=round(max(0, r - b) / 1e6))
        p = (px or {}).get(d); n = max(0, -q - ((kbtc or {}).get(d) or 0))
        if p: x.update(px=round(p), btc=round(n), cost=round(p + b / n) if n >= 5e4 else None)
        out.append(x)
    return sorted(out, key=lambda x: x['date'])


NOTE = ('疑似搬錢包日：公鑰已曝光的供給單日少 %d 萬顆以上，而且長期持有者已實現虧損有 %d%% 以上集中在少數區塊的大額批次（pipeline/move_days.py）。'
        'qx＝公鑰已曝光供給當天變化（顆）、lth_m／batch_m＝長期持有者當天已實現虧損／其中大額批次（百萬美元）、rl_m／ex_m＝全網已實現虧損／扣掉這些批次之後。'
        '用形狀猜的，大額批次也可能是大機構真的在賣；只標出來，原始數列不改，只作讀值') % (QX // 10000, round(SHARE * 100))
