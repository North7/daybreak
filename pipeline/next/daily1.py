# -*- coding: utf-8 -*-
"""每日值的淡線（2026-12-12 使用者：「網站很多曲線是 7 天均值……把能加入 1 天的數據也都加上」）。

規則（D1）：
- 畫 7 日平均（或 7 天合計）的線，只要底下有每天的值，就把每天的值也畫上：灰色細線、45% 不透明，墊在 7 日線下面。
- 7 日線照舊是主線：大數字、看法、門檻、回測都不變，還是看 7 日（每日雜訊大，拿來判斷容易翻來翻去）。
- 圖例和滑鼠讀值會同時列出當天和 7 日的數字，所以每天的變化看得到。
- 「7 天」本身就是問題的（近 7 天籌碼搬家、7 天持幣變化、7 天清算地圖）不加。
"""
D1 = lambda c, **k: dict(dict(c=c, zh='每日', en='Daily', col='k2', w=1, op=.45, nox=1), **k)   # nox：不拿來撐開縱軸太多（page.html ㊾），尖峰裁在框裡


def D1s(rows, c, draw=None, **k):
    """rows 的最後一列有第 c 欄才畫（舊的 latest.json 沒有這一欄時不畫、不出錯）；畫的是第 draw 欄（卡片自己重排過欄位時用，預設＝c）。
    回傳 list，主線的 hero 用 len(這個 list)"""
    return [D1(c if draw is None else draw, **k)] if rows and len(rows[-1]) > c and rows[-1][c] is not None else []
