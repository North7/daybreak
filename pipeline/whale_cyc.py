#!/usr/bin/env python3
"""各層地址：歷次牛頂、熊底前後在做什麼（2026-12-16 長文 session 轉使用者的問題「散戶買、大戶賣不是頂部才有嗎」，網站原本只畫近一年答不了）。

資料和「大戶 30 日淨變化」同一份：Bitview 依地址餘額分層的每日持幣量（day1，2011 起）。給 whale 卡加三個檢視：
- full：2012 起每一層的 30 天淨變化（100–1K、1–10、1K 以上合計），近 400 天每天一點、更早每 7 天一點；歷次頂、底標在價格上。
- align：把每一輪頂部對齊在第 0 天，從頂前 180 天起算累計增減（100–1K、1–10 兩層各一組）。第 0 天的值＝頂前 180 天買了多少，
  之後往下走＝吐回，穿過 0＝頂前買的全部吐完。
- cycles：每一輪的頂前 180 天、頂到底（這一輪是頂到今天）、熊市裡最差的 30 天。
錢包搬家（地址不等於人）：
- 1K–10K、10K–100K、100K 以上三層之間常一天互換幾十萬顆（2018-12 1K–10K +88 萬、10K–100K −88 萬；2026-12-06 10K–100K +25.7 萬、100K+ −24.7 萬），
  所以畫「1K 以上合計」，三層之間的搬動會互相抵掉；swaps 列出單日互換 10 萬顆以上的日子（互換量＝(各層變化絕對值合計 − 合計變化的絕對值) ÷ 2）。
- 100–1K 和 1K–10K 之間也有一天互換 4 萬顆以上、方向相反、差不到 30% 的日子（swap100），這會直接扭曲 100–1K 那條線，標在線上。
只作讀值：沒有回測說哪一層加減之後價格怎麼走。"""
import datetime as dt

_EP = dt.date(1970, 1, 1)
dn = lambda s: (dt.date.fromisoformat(s) - _EP).days
TIER = dict(t100=lambda r: r['b100'], t1=lambda r: r['b1'], g1k=lambda r: r['b1k'] + r['b10k'] + r['b100k'])
PRE, POST, FULL0 = 180, 440, '2012-01-01'


def build(BV, last, tops, bottoms, px=None):
    """BV＝bitview.cols(rows)；tops／bottoms＝model.json 的 cycle_tops／cycle_bottoms（[[日期, 價格], …]）；px＝全站統一收盤 {日期: 美元}。"""
    K = ('b1', 'b100', 'b1k', 'b10k', 'b100k')
    if not BV or not all(BV.get(k) for k in K): return None
    P = lambda d: (px or {}).get(d) or (BV.get('px') or {}).get(d)
    D = [d for d in sorted(BV['b100']) if FULL0 <= d <= last and all(d in BV[k] for k in K)]
    if len(D) < 2000: return None
    R = {d: {k: BV[k][d] for k in K} for d in D}; ix = {d: i for i, d in enumerate(D)}
    back = lambda d, n: (dt.date.fromisoformat(d) - dt.timedelta(days=n)).isoformat()
    T = lambda d, t: TIER[t](R[d]) if d in R else None
    def ch(d, n, t):
        a = back(d, n); return None if a not in R else T(d, t) - T(a, t)
    end = D[-1]; d400 = back(end, 400)
    # ① 全歷史 30 天淨變化：[日, 收盤, 100–1K, 1–10, 1K 以上合計]
    full = []
    for i, d in enumerate(D):
        if d < d400 and (dn(d) - dn(D[0])) % 7: continue
        c = [ch(d, 30, t) for t in ('t100', 't1', 'g1k')]
        if c[0] is None: continue
        full.append([dn(d), round(P(d)) if P(d) else None] + [round(v) for v in c])
    # ② 搬家日：1K 以上三層之間單日互換 5 萬顆以上的日子，相隔 3 天內的併成一段；整段 20 萬顆以上的標在圖上（eps）
    sw_d, swap100 = [], []
    for a, d in zip(D, D[1:]):
        if dn(d) - dn(a) != 1: continue
        c3 = [R[d][k] - R[a][k] for k in ('b1k', 'b10k', 'b100k')]; sw = (sum(abs(x) for x in c3) - abs(sum(c3))) / 2
        if sw >= 5e4: sw_d.append((d, sw))
        x, y = R[d]['b100'] - R[a]['b100'], R[d]['b1k'] - R[a]['b1k']
        if abs(x) >= 4e4 and x * y < 0 and abs(x + y) < .3 * abs(x): swap100.append(dict(d=d, v=round(x), o=round(y), v30=round(ch(d, 30, 't100') or 0)))
    grp = []
    for d, sw in sw_d:
        if grp and dn(d) - dn(grp[-1][-1][0]) <= 3: grp[-1].append((d, sw))
        else: grp.append([(d, sw)])
    eps = [dict(a=g[0][0], b=g[-1][0], sw=round(sum(x for _, x in g)), v30=round(ch(g[-1][0], 30, 'g1k') or 0)) for g in grp if sum(x for _, x in g) >= 2e5]
    n_swap = sum(1 for _, x in sw_d if x >= 1e5)
    # ③ 每一輪
    bots = sorted(b[0] for b in bottoms); cyc = []
    for t, tp in sorted(tops):
        if t not in R or back(t, PRE) not in R: continue
        b = next((x for x in bots if x > t), None); now = t == max(x[0] for x in tops)   # 最後一個頂＝這一輪，底是暫定的（cycle_low.py 跟著最低收盤移動）
        e = end if now or b not in R else b; c = dict(top=t, top_px=tp, bot=b if b and b <= end else None, bot_px=next((p for x, p in bottoms if x == b), None), end=e, now=now, day_now=dn(end) - dn(t))
        for tk in ('t100', 't1', 'g1k'):
            base = T(back(t, PRE), tk); seg = [d for d in D if t <= d <= e]
            w = [(ch(d, 30, tk), d) for d in seg if ch(d, 30, tk) is not None]; wv, wd = min(w) if w else (None, None)
            rows = []
            for d in D:
                k = dn(d) - dn(t)
                if k < -PRE or k > POST: continue
                if d > end: break
                if k % 2 == 0 or d == end: rows.append([k, round(T(d, tk) - base)])
            c[tk] = dict(pre=round(T(t, tk) - base), after=round(T(e, tk) - T(t, tk)), w30=None if wv is None else round(wv), w30d=wd, rows=rows,
                         bot_k=dn(b) - dn(t) if b and b <= end and b in R else None, bot_v=round(T(b, tk) - base) if b and b <= end and b in R else None)
        cyc.append(c)
    return dict(date=end, full=full, swap_eps=eps, n_swap=n_swap, swap100=swap100, cycles=cyc,
                tops=[[t, p] for t, p in tops], bottoms=[[b, p] for b, p in bottoms],
                note='Bitview 依地址餘額分層；1K 以上合計抵掉三層之間的搬家；地址不等於人；只作讀值，沒有回測')


if __name__ == '__main__':
    import json, os, sys
    H = os.path.dirname(os.path.abspath(__file__)); B = json.load(open(os.path.join(H, 'coc_cache', 'bitview.json'))); C = B['cols']
    BV = {k: {r[0]: r[1 + i] for r in B['rows'] if r[1 + i] is not None} for i, k in enumerate(C)}
    M = json.load(open(os.path.join(H, '..', 'data', 'model.json')))
    x = build(BV, B['rows'][-1][0], M['cycle_tops'], M['cycle_bottoms'])
    for c in x['cycles']:
        print(c['top'], c['end'], 'now' if c['now'] else '', {k: (c[k]['pre'], c[k]['after'], c[k]['w30'], c[k]['w30d']) for k in ('t100', 't1', 'g1k')})
    print(len(x['full']), 'rows;', x['n_swap'], 'swap days;', x['swap_eps'], len(x['swap100']), 'swap100')
