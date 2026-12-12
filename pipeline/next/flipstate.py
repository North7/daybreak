# -*- coding: utf-8 -*-
"""看法翻轉的紀錄（data/leans.json）怎麼更新：build._lean_flip 用，tests/test_pipeline.py 測。
2026-12-12 Codex 檢視 01：hist 存最近 14 個資料日各自最後一次的方向；「昨天」＝hist 裡比今天早的最近一天；同一天重跑只覆蓋那一天。
舊格式（只有 date／today／prev_date／prev）讀進來先併進 hist。"""
KEEP = 14


def update(S, bd, td, lv=None):
    """S＝舊的 leans.json 內容，bd＝這次的資料日，td＝{卡: 方向}。回傳新的內容（prev_date／prev＝比 bd 早的最近一天）。"""
    S = S or {}; H = dict(S.get('hist') or {})
    if S.get('date') and S.get('today') and S['date'] not in H: H[S['date']] = S['today']
    if S.get('prev_date') and S.get('prev') and S['prev_date'] not in H: H[S['prev_date']] = S['prev']
    H[bd] = td; H = {d: H[d] for d in sorted(H)[-KEEP:]}
    pdt = max((d for d in H if d < bd), default=None)
    return dict(date=bd, today=td, prev_date=pdt, prev=H.get(pdt) or {}, hist=H, lv=lv or {})
