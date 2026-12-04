# -*- coding: utf-8 -*-
"""只有快照的資料每天存一筆、記在前一個收盤日：Deribit 選擇權看跌／看漲比與風險逆轉（opt_daily）、隱含波動率期限結構（iv_term）、
Hyperliquid 大戶部位（hl_whales_hist）、掛單簿買賣比（ob_hist）、場外 USDT 溢價（history/index.json）。

2026-12-04 使用者（「全站再檢查一遍所有數據」）：每天 00:05 UTC 那輪的快照才代表收盤；當天稍晚重跑（補資料、臨時加跑）會把收盤日那筆
換成盤中的數字（12/03 10:11 重跑把 12/02 的 25 delta 風險逆轉從 −8.5 改成 −19.6、Hyperliquid 多單 7,758 改成 9,053）。
規則：收盤後 LATE_H 小時以後的重跑，已經有的那筆不覆寫；還沒有的照寫（通常是早上那輪失敗、補跑）。"""
import datetime as dt

LATE_H = 3


def late(last, now=None):
    """這輪是不是收盤（last 的隔天 00:00 UTC）後 LATE_H 小時以後才跑"""
    now = now or dt.datetime.now(dt.timezone.utc)
    return now > dt.datetime.fromisoformat(last).replace(tzinfo=dt.timezone.utc) + dt.timedelta(days=1, hours=LATE_H)


def keep(exists, last, now=None):
    """True＝收盤日那筆已經有了、而且這輪是晚到的重跑：保留原本那筆，不要覆寫"""
    return bool(exists) and late(last, now)
