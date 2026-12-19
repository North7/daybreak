# -*- coding: utf-8 -*-
"""ETF 流量扣掉基差交易（2026-12-03 使用者：「產品能不能加一個排除基差交易平倉後的對價格有影響的賣壓圖」，運營長文 session 轉來）。

基差交易＝買現貨 ETF、同時在 CME 放空同樣多的期貨，賺期貨比現貨貴的那段價差，不賭漲跌。
平倉時賣 ETF、買回期貨，兩邊一起拆，對價格的影響小。所以：
- 每週（週三到週二，對齊 CFTC 週二的持倉）ETF 淨流量換成顆數，含 GBTC：GBTC 換到其他 ETF 在合計裡互相抵掉，GBTC 的淨贖回是真的有人賣。
- 同一週 CME 槓桿基金淨部位的變化（CFTC，flows.cot 已經換算成顆，每口 5 顆，不要再乘 5）。
- 流出週：槓桿基金淨空減少（買回期貨）的部分，最多到流出量為止，當成基差平倉扣掉；剩下的是「扣掉基差後」的賣。
- 流入週對稱處理：槓桿基金淨空增加的部分當成新開的基差交易扣掉。
限制：槓桿基金的空單不全是基差交易（直接看空的人回補也算進去，扣得可能偏多）；基差也可能用其他期貨或交易所做；
ETF 顆數是每天淨流量 ÷ 當天收盤推算的；COT 2026-12-16 前每週二持倉、週五公布，之後一週兩次（週一、週三持倉）；最新幾天還沒有。只作讀值。"""
import datetime as dt

EP = dt.date(1970, 1, 1)
DIM, DIMP = .15, .4   # 原始流量的灰柱：有 COT 的週調淡；還沒有 COT 的週深一點（只有它）


def _match(fl, lev):
    """回傳 (扣掉的基差, 扣掉後)。流出週 lev>0（淨空減少）才扣；流入週 lev<0（淨空增加）才扣；都不超過流量本身。"""
    if fl < 0: b = min(-fl, max(lev, 0)); return b, fl + b
    if fl > 0: b = min(fl, max(-lev, 0)); return -b, fl - b
    return 0, 0


def weeks(L):
    """[dict(d＝週二日數, fl＝ETF 顆數, lev＝槓桿基金淨部位週變化或 None, bs＝扣掉的基差, adj＝扣掉後, n＝交易日數, part＝這週還沒過完)]"""
    f = L.get('flows') or {}; wk = (f.get('etfcost') or {}).get('wk') or []; cot = (f.get('cot') or {}).get('rows') or []
    if len(wk) < 60 or len(cot) < 60: return None
    C = sorted((r[0], r[2]) for r in cot if r[2] is not None)
    at = {}
    for t, v in C:   # CFTC 的持倉日偶爾因假日挪一兩天：落在週二前後 3 天內都算那一週
        for k in range(-3, 4):   # 2026-12-16 起一週兩筆（週一、週三）：同一週取最接近週二的那筆（一樣近取較早的週一）
            if t + k not in at or abs(k) < abs(at[t + k][0] - (t + k)): at[t + k] = (t, v)
    last = (f.get('etfcost') or {}).get('date'); lastn = (dt.date.fromisoformat(last) - EP).days if last else None
    out = []; prev = None
    for d, fl, _, n in wk:
        c = at.get(d); lev = None
        if c and prev and prev[0] < c[0]: lev = c[1] - prev[1]
        if c: prev = c
        bs, adj = _match(fl, lev) if lev is not None else (None, None)
        out.append(dict(d=d, fl=fl, lev=lev, bs=bs, adj=adj, n=n, part=bool(lastn is not None and d > lastn)))
    while out and out[0]['adj'] is None: out.pop(0)
    return out


def summary(W):
    """卡片、看法、讀數共用的數字"""
    K = [w for w in W if w['adj'] is not None]; P = [w for w in W if w['adj'] is None]
    s4 = lambda i, k: sum(K[j][k] for j in range(i - 3, i + 1))
    A4 = [s4(i, 'adj') for i in range(3, len(K))]; cur4 = A4[-1]; raw4 = s4(len(K) - 1, 'fl')
    pct = 100.0 * (sum(1 for a in A4 if a < cur4) + .5 * sum(1 for a in A4 if a == cur4)) / len(A4)
    rk = 1 + sum(1 for a in A4[:-1] if a < cur4)
    o = [w for w in K if w['fl'] < 0]; oi = [w for w in K if w['fl'] > 0]
    mx = sum(w['fl'] for w in K); my = sum(w['lev'] for w in K) / len(K); mx /= len(K)
    cv = sum((w['fl'] - mx) * (w['lev'] - my) for w in K); vx = sum((w['fl'] - mx) ** 2 for w in K); vy = sum((w['lev'] - my) ** 2 for w in K)
    return dict(last=K[-1], four=K[-4:], cur4=cur4, raw4=raw4, pct4=pct, rk4=rk, n4=len(A4), worst4=rk == 1 and cur4 < 0,
                out=sum(w['fl'] for w in o), out_adj=sum(w['adj'] for w in o), inn=sum(w['fl'] for w in oi), inn_adj=sum(w['adj'] for w in oi),
                corr=cv / (vx * vy) ** .5 if vx and vy else None, since=K[0]['d'], pend=P, pend_fl=sum(w['fl'] for w in P))
