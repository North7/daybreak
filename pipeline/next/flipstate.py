# -*- coding: utf-8 -*-
"""看法翻轉的紀錄（data/leans.json）怎麼更新：build._lean_flip 用，tests/test_pipeline.py 測。
2026-12-12 Codex 檢視 01：hist 存最近 14 個資料日各自最後一次的方向；「昨天」＝hist 裡比今天早的最近一天；同一天重跑只覆蓋那一天。
舊格式（只有 date／today／prev_date／prev）讀進來先併進 hist。"""
KEEP = 14


def flips(H, k, bd):
    """卡 k 在 hist（最近 KEEP 個資料日，到 bd 為止）裡換過幾次方向。2026-12-25：清算地圖 13 天換 7 次，和一個月才換一次的放在一起看不出差別"""
    s = [H[d].get(k) for d in sorted(H) if d <= bd]; s = [x for x in s if x]
    return sum(a != b for a, b in zip(s, s[1:]))


def update(S, bd, td, lv=None, cnt=None, raw=None):
    """S＝舊的 leans.json 內容，bd＝這次的資料日，td＝{卡: 方向}。回傳新的內容（prev_date／prev＝比 bd 早的最近一天）。cnt＝當天各期限的張數（cnt.py），留 400 天給每日簡報頁用。"""
    S = S or {}; H = dict(S.get('hist') or {})
    if S.get('date') and S.get('today') and S['date'] not in H: H[S['date']] = S['today']
    if S.get('prev_date') and S.get('prev') and S['prev_date'] not in H: H[S['prev_date']] = S['prev']
    H[bd] = td; H = {d: H[d] for d in sorted(H)[-KEEP:]}
    pdt = max((d for d in H if d < bd), default=None)
    C = dict(S.get('cnt') or {})
    if cnt: C[bd] = cnt
    W = dict(S.get('raw') or {})   # 2026-12-28 raw＝規則函式原本的方向（還沒照機率調整），和 hist 一樣留 14 天：自我改良試驗的張數、規則調整那天的翻轉都用它
    if raw: W[bd] = raw
    return dict(raw={d: W[d] for d in sorted(W)[-KEEP:]}, date=bd, today=td, prev_date=pdt, prev=H.get(pdt) or {}, hist=H, lv=lv or {}, cnt={d: C[d] for d in sorted(C)[-400:]})
