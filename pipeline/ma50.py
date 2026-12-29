# -*- coding: utf-8 -*-
"""50 日均線策略（2026-12-29 使用者：「把50日均線策略單獨拉個圖，包含均線，當前倉位，歷史資金回測」）。

規則和「賣壓累積」卡裡的均線對照組同一條（stage_viz._sx_trend 的 mab，常數直接拿 SXT_*），倍數要一樣（tests 會比）：
收盤連兩天在 50 日均線上面就持有、連兩天在下面就空手；訊號隔天收盤成交，每次進出扣 0.15%；起點空手。
只用統一收盤 PXC。規則沒有挑過參數；天數（LENS）和起點（每年 1 月 1 日）換掉的結果照實列出來。

輸出 price.ma50：
rows  [日, 收盤, 均線, 規則淨值, 一直持有淨值, 規則回撤 %, 持有回撤 %, 離均線 %, 那天收盤後規則持有＝1]；最近 400 天逐日、更早每 3 天一筆（規則 ㊾）
trades [進場日, 出場日或 None, 進場價, 出場價或 None, 報酬 %（扣成本；還在持有＝到最新一天）]
state 規則現在持有還是空手：on、since（成交那天）、days、px（成交價）、chg（那天到現在價格漲跌 %）、run（收盤連幾天在均線同一邊）、pend（隔天收盤會不會成交）
odds  2012 年起規則持有／空手的每一天，之後 60 天上漲的比例，對照任何一天；seg＝段數（空手或持有的連續期間）
"""
import datetime as dt
from stage_viz import SXT_MA, SXT_CF, SXT_FEE, SXT_FROM, SXT_PH, SXT_ROLL

LENS = (20, 30, 40, 50, 60, 80, 100, 150, 200)
YR0, H = 2012, 60
R1 = lambda v: round(v, 1)
dn = lambda d: (dt.date.fromisoformat(d) - dt.date(1970, 1, 1)).days


def sma(P, k):
    out, s = [None] * len(P), 0.0
    for i, p in enumerate(P):
        s += p - (P[i - k] if i >= k else 0)
        if i >= k - 1: out[i] = s / k
    return out


def run(P, ma, a, b, cf=SXT_CF):
    """第 a 天收盤起算、一開始空手（ma＝None：一直持有，隔天收盤買進、扣一次成本，和 _sx_trend 的 hold 相同）。回傳 (每天淨值, 換手 [(第幾天, 變成持有嗎)], 每天收盤後是否持有)"""
    pos, want, cnt, eq, E, sw, H_ = False, None, 0, 1.0, [1.0], [], [False]
    for i in range(a + 1, b + 1):
        if pos: eq *= P[i] / P[i - 1]
        if ma is None:
            if not pos: pos = True; eq *= 1 - SXT_FEE; sw.append((i, True))
        elif ma[i - 1] is not None:
            s = P[i - 1] > ma[i - 1]; cnt = cnt + 1 if s == want else 1; want = s
            if want != pos and cnt > cf: pos = want; eq *= 1 - SXT_FEE; sw.append((i, pos))
        E.append(eq); H_.append(pos)
    return E, sw, H_


def ddown(E):
    pk, out = E[0], []
    for v in E: pk = max(pk, v); out.append((v / pk - 1) * 100)
    return out


def build(px, last, step=3):
    D = [d for d in sorted(px) if '2011-06-01' <= d <= last and px[d]]; P = [px[d] for d in D]; n = len(D); b = n - 1
    if n < 3000: raise RuntimeError('只有 %d 天' % n)
    ix = lambda d: next(i for i, x in enumerate(D) if x >= d)
    a = ix(SXT_FROM); ma = sma(P, SXT_MA)
    E, sw, on = run(P, ma, a, b); B = run(P, None, a, b)[0]; de, db = ddown(E), ddown(B)
    st = lambda e, d: dict(x=round(e[-1], 2), mdd=R1(min(d)), dd=R1(d[-1]))
    rows = [[dn(D[a + j]), round(P[a + j]), round(ma[a + j]), round(E[j], 3), round(B[j], 3), R1(de[j]), R1(db[j]), round((P[a + j] / ma[a + j] - 1) * 100, 2), int(on[j])]
            for j in range(b - a + 1) if j % step == 0 or j >= b - a - 400]
    tr, t0 = [], None
    for i, up in sw:
        if up: t0 = i
        else: tr.append([D[t0], D[i], round(P[t0]), round(P[i]), R1((P[i] / P[t0] * (1 - SXT_FEE) ** 2 - 1) * 100)]); t0 = None
    if t0 is not None: tr.append([D[t0], None, round(P[t0]), None, R1((P[b] / P[t0] * (1 - SXT_FEE) - 1) * 100)])
    i0, pos = sw[-1]; side = P[b] > ma[b]; rn = 0
    while P[b - rn] > ma[b - rn] if side else P[b - rn] <= ma[b - rn]: rn += 1
    done = [t for t in tr if t[1]]; win = [t[4] for t in done if t[4] > 0]; los = sorted(t[4] for t in done if t[4] <= 0)
    # 換起點：每年 1 月 1 日空手起算到現在；換天數：同一個起點，只換均線長度
    ys = []
    for y in range(YR0, int(last[:4]) + 1):
        i = ix('%d-01-01' % y)
        if b - i < 180: break
        e = run(P, ma, i, b)[0]; h = run(P, None, i, b)[0]
        ys.append(dict(y=y, x=round(e[-1], 2), hold=round(h[-1], 2), mdd=R1(min(ddown(e))), hmdd=R1(min(ddown(h)))))
    ls = []
    for k in LENS:
        e, s_, _ = run(P, sma(P, k), a, b); ls.append(dict(k=k, x=round(e[-1], 2), mdd=R1(min(ddown(e))), tr=len(s_)))
    ph = []
    for zh, en, d0, d1 in SXT_PH:
        i, j = ix(d0), ix(d1) if d1 else b
        if j > i: ph.append(dict(zh=zh, en=en, a=D[i], b=D[j], hold=round((run(P, None, i, j)[0][-1] - 1) * 100), x=round((run(P, ma, i, j)[0][-1] - 1) * 100)))
    W = SXT_ROLL * 365; ro = dict(n=0, win=0, dd=0, yrs=SXT_ROLL, late=[])
    for i in [k for k, d in enumerate(D) if d[8:] == '01' and d >= '2012-06-01' and k + W <= b]:
        e = run(P, ma, i, i + W)[0]; h = run(P, None, i, i + W)[0]; w = round(e[-1], 2) > round(h[-1], 2)   # 先四捨五入再比，和 _sx_trend 相同（幾乎平手時才不會差一段）
        ro['n'] += 1; ro['win'] += w; ro['dd'] += R1(min(ddown(e))) > R1(min(ddown(h))); ro['late'].append([D[i], int(w)])
    ro['late'] = ro['late'][-6:]
    # 之後 60 天：規則持有／空手的每一天
    y0 = ix('%d-01-01' % YR0); h_ = run(P, ma, y0, b)[2]; g = {True: [], False: []}; sg = {True: 0, False: 0}
    for j, v in enumerate(h_):
        i = y0 + j
        if i + H <= b:
            g[v].append((P[i + H] / P[i] - 1) * 100)
            if j == 0 or h_[j - 1] != v: sg[v] += 1
    f = lambda z: dict(n=len(z), up=round(100 * sum(r > 0 for r in z) / len(z)), med=R1(sorted(z)[len(z) // 2]))
    return dict(date=D[b], start=D[a], k=SXT_MA, cf=SXT_CF + 1, fee=round(SXT_FEE * 100, 2), px=round(P[b]), ma=round(ma[b]), gap=round((P[b] / ma[b] - 1) * 100, 2),
                state=dict(on=pos, since=D[i0], days=dn(D[b]) - dn(D[i0]), px=round(P[i0]), chg=R1((P[b] / P[i0] - 1) * 100), run=rn, pend=bool(side != pos and rn > SXT_CF)),
                rule=st(E, de), hold=st(B, db), inpct=round(100 * sum(on) / len(on)), ntr=len(sw), nt=len(done), win=len(win), avgw=R1(sum(win) / len(win)), avgl=R1(sum(los) / len(los)), worst=los[0], best=max(win),
                trades=tr, years=ys, lens=ls, ph=ph, roll=ro, odds=dict(h=H, on=dict(f(g[True]), seg=sg[True]), off=dict(f(g[False]), seg=sg[False]), any=f(g[True] + g[False]), since=YR0), rows=rows)
