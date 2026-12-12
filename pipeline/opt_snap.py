# -*- coding: utf-8 -*-
"""選擇權推算價格區間的每日快照（2026-12-12 Codex 檢視第三批，使用者「做新功能」）。

「選擇權推算的價格區間」那張卡每天只看得到當下的定價。要回答「當時定價的範圍，到期時有多少次真的落在裡面」，
得先把每天的區間存下來，等合約到期再對結算價（Deribit 的 delivery price，不能拿日收盤代替）。現在只存，不上卡；
累積到每個期限（到期前約 7 天、30 天）有足夠的到期合約再做涵蓋率（25–75、15–85 分開算，列上下越界和樣本數）。
注意：這是風險中性定價，不等於實際發生的頻率。

data/orng_snap.json：{快照日: {spot, exps: [[到期日, 剩幾天, q5, q15, q25, q50, q75, q85, q95], ...]}}；同一天重跑覆蓋那一天。"""
import json, os

F = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'orng_snap.json')


def save(og):
    if not og or not og.get('qs') or not og.get('date'): return 0
    ix = [og['qs'].index(p) for p in (5, 15, 25, 50, 75, 85, 95) if p in og['qs']]
    ex = [[e['d'], e['dte']] + [round(e['dist']['q'][i]) for i in ix] for e in og.get('exps') or [] if e.get('dist') and e['dist'].get('q')]
    if not ex: return 0
    try: S = json.load(open(F, encoding='utf-8'))
    except Exception: S = {}
    S[og['date']] = dict(spot=og.get('spot'), exps=ex)
    json.dump(dict(sorted(S.items())), open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return len(ex)
