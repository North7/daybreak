# -*- coding: utf-8 -*-
"""長期持有者已實現虧損：排除疑似「同一個人搬錢包」的單日尖峰（2026-12-04 使用者比對 Murphy 的 Glassnode 圖後說「好，改卡片」）。

Bitview 的已實現虧損是一個一個 UTXO 算的，沒有實體調整：交易所、託管機構把老幣搬到自己的另一個錢包，也會被算成「長期持有者賠錢賣」。
Glassnode 的實體調整版會把同一個人的地址合併，這種搬家不算。對照 12/03：Bitview 單日 30 億美元，Glassnode 約 5.8 億。
規則（只看 Bitview 自己的資料）：那一天長期持有者的已實現虧損
- 佔全市場當天已實現虧損 ≥ SHARE（真的拋售短期持有者也會一起賠；搬家幾乎全是老幣），而且
- ≥ 前後 W 天中位數的 MULT 倍（單日孤立的尖峰）。
符合就把那天換成前後 W 天的中位數；全市場的已實現虧損扣掉同樣的金額（短期持有者的部分不變）。
2013 年起抓到的大額日子：2022-11-18（42 億）、2023-03-30（61 億，Glassnode 那個月幾乎沒動靜）、2023-07-28（13 億）、2022-11-07、2022-12-05、2023-03-07……
2026-08-01 硬體錢包事件（長期持有者佔 88%）不排除：Glassnode 也有那一筆，是真的賣。
這是用形狀猜的，抓不到全部（例：2018-12-05 的 8.3 億佔 86%，Glassnode 看起來也很小），也可能錯排真的拋售；只作讀值。"""

SHARE, MULT, W = 0.9, 5, 7


def flags(l, t):
    """l、t：同樣長度的每日長期持有者／全市場已實現虧損（美元，可以是 None）。回傳 {索引: 換上去的值（前後 W 天中位數）}"""
    n = len(l); out = {}
    for i in range(n):
        a, b = l[i], t[i]
        if not a or not b or a < SHARE * b: continue
        nb = sorted((l[k] or 0) for k in range(max(0, i - W), min(n, i + W + 1)) if k != i)
        if not nb: continue
        m = (nb[(len(nb) - 1) // 2] + nb[len(nb) // 2]) / 2
        if a >= MULT * max(m, 1.0): out[i] = m
    return out


def clean(l, t):
    """回傳（長期持有者、全市場、旗標）：旗標那幾天換成中位數，全市場扣掉同樣的差額"""
    F = flags(l, t); l2, t2 = list(l), list(t)
    for i, m in F.items():
        d = l[i] - m; l2[i] = m; t2[i] = max(0, (t[i] or 0) - d)
    return l2, t2, F
