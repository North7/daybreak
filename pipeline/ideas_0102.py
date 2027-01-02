# -*- coding: utf-8 -*-
"""2027-01-02 運營 chart-ideas.md 01/01–01/02 那批的資料端。頁面端在 next/ideas0102.py。每個函式各自失敗不擋別的，都只作讀值、不改卡片的看法。
  efund  現貨 ETF 分成 IBIT、FBTC、其他：各自近 20 個交易日合計；流量和前一天、當天、下一天的漲跌有多同步；連續流入中斷之後怎麼走（etf 的檢視）
  sthden 短期持有者的幣有多少成本在現價 ±5% 內（Bitview sth_supply_density），7 日平均；特別集中之後 30 天的波動有多大（conc 的檢視）
  feeyr  全網手續費（美元）每年從 1/1 重新累計，和最近 365 天合計（txu 的檢視）"""
import datetime as dt, statistics as st
from ideas_0101 import dn, A, _segs, _fw

NS, NB, NR = 20, 5, 250          # 近 20 個交易日；連續流入 5 天以上才算一段；「近一年」的同步程度用 250 個交易日


def _corr(a, b):
    p, q = st.mean(a), st.mean(b); d = (sum((x - p) ** 2 for x in a) * sum((y - q) ** 2 for y in b)) ** .5
    return round(sum((x - p) * (y - q) for x, y in zip(a, b)) / d, 2) if d else None


def breaks(v, m=NB):
    """每天的流量 → 連續流入 m 天以上、第一個流出日的位置。0 不算流入也不算中斷"""
    r, o = 0, []
    for i, x in enumerate(v):
        if x > 0: r += 1
        elif x < 0:
            if r >= m: o.append(i)
            r = 0
    return o


def _run(v):   # 到最新一天連續流入（正）或流出（負）幾個交易日
    n = 0
    for x in reversed(v):
        if x == 0: continue
        if n and (x > 0) != (n > 0): break
        n += 1 if x > 0 else -1
    return n


def efund(F, px, last):
    """F：{日期: {代號: 美元}}（etf_src.fetch，IBIT 已回報的日子）"""
    T = [d for d in sorted(F) if d <= last and px.get(d)]
    if len(T) < 300: raise RuntimeError('ETF 逐檔流量只有 %d 天' % len(T))
    tot = [sum(F[d].values()) / 1e6 for d in T]; G = {k: [F[d].get(t, 0) / 1e6 for d in T] for k, t in (('i', 'IBIT'), ('f', 'FBTC'))}
    G['o'] = [t - a - b for t, a, b in zip(tot, G['i'], G['f'])]
    R = [None] + [(px[T[i]] / px[T[i - 1]] - 1) * 100 for i in range(1, len(T))]; I = range(2, len(T) - 1)
    s20 = {k: [sum(v[i - NS + 1:i + 1]) / 1e3 if i >= NS - 1 else None for i in range(len(T))] for k, v in G.items()}
    base = [A(d, 1) for d in T]   # 當天的流量隔天才知道，所以從隔天的收盤起算
    o = {}
    for k, v in G.items():
        b = breaks(v); ds = [base[i] for i in b]
        o[k] = dict(s20=round(s20[k][-1], 2), d1=round(v[-1], 1), run=_run(v), tot=round(sum(v) / 1e3, 1), c=[_corr([v[i] for i in I], [R[i + j] for i in I]) for j in (-1, 0, 1)],
                    cr=[_corr([v[i] for i in list(I)[-NR:]], [R[i + j] for i in list(I)[-NR:]]) for j in (-1, 0, 1)],
                    n=len(b), brk=T[b[-1]] if b else None, r7=_fw(px, ds, 7), r30=_fw(px, ds, 30))
    return dict(date=T[-1], n=len(T), since=T[0], ns=NS, m=NB, nf=len({k for d in T for k in F[d]}), **o, b7=_fw(px, base, 7), b30=_fw(px, base, 30),
                rows=[[dn(T[i]), round(px[T[i]])] + [round(s20[k][i], 2) for k in ('i', 'f', 'o')] for i in range(NS - 1, len(T))])


def _ser(S, k, last):
    """Bitview 一條每日數列 → {日期: 值}，到 last 為止"""
    import bv_more
    d0 = A('2009-01-01', bv_more.START); o = {A(d0, i): v for i, v in enumerate(S[k]) if v is not None and A(d0, i) <= last}
    if last not in o: raise RuntimeError('Bitview %s 還沒有 %s' % (k, last))
    return o


def _mv(px, ds, h=30):
    """之後 h 天的收盤，離當天最遠差多少（不分漲跌）→ 超過 10%、20% 的比例"""
    v = []
    for d in ds:
        w = [px.get(A(d, i)) for i in range(1, h + 1)]
        if px.get(d) and all(w): v.append(max(abs(x / px[d] - 1) for x in w) * 100)
    return dict(n=len(v), med=round(st.median(v), 1), g10=round(100 * sum(x > 10 for x in v) / len(v)), g20=round(100 * sum(x > 20 for x in v) / len(v))) if v else None


def sthden(s, al, sup, px, last, frm='2018-01-01'):
    """s、al：短期持有者、全部的幣在現價 ±5% 內的佔比；sup：短期持有者一共幾顆"""
    m7 = lambda q, d: (lambda w: sum(w) / 7 if None not in w else None)([q.get(A(d, -i)) for i in range(7)])
    D = [d for d in sorted(s) if frm <= d <= last and px.get(d)]; M = {d: m7(s, d) for d in D}; N = {d: m7(al, d) for d in D}; D = [d for d in D if M[d] is not None and N[d] is not None]
    if len(D) < 700 or D[-1] != last: raise RuntimeError('短期持有者集中度湊不齊（%d 天）' % len(D))
    q = sorted(M[d] for d in D); p90 = q[len(q) * 9 // 10]; hi = [d for d in D if M[d] >= p90]; w = D[-60:]; lo = min(w, key=lambda d: M[d])
    return dict(date=last, v=round(M[last], 1), d1=round(s[last], 1), btc=round(s[last] / 100 * sup[last]), sup=round(sup[last]), all=round(N[last], 1), pct=round(100 * sum(x < M[last] for x in q) / len(q)), med=round(st.median(q), 1), p90=round(p90, 1),
                on=M[last] >= p90, lo=[lo, round(M[lo], 1)], since=D[0], seg=_segs(hi), hi=_mv(px, hi), base=_mv(px, D), u30=_fw(px, hi, 30), ub=_fw(px, D, 30),
                rows=[[dn(d), round(px[d]), round(s[d], 1), round(M[d], 1), round(N[d], 1)] for i, d in enumerate(D) if (len(D) - 1 - i) % 3 == 0 or len(D) - i <= 400])


def feeyr(fe, last, ny=6):
    """fe：{日期: 當天手續費，美元}。只收每天都有的年份；rows＝[一年的第幾天, 累計百萬美元]"""
    Y = {}
    for d in sorted(fe):
        if d <= last: Y.setdefault(d[:4], []).append((d, fe[d] / 1e6))
    cur = last[:4]; out = []
    for y, v in Y.items():
        full = (dt.date(int(y), 12, 31) - dt.date(int(y), 1, 1)).days + 1; want = full if y != cur else dt.date.fromisoformat(last).timetuple().tm_yday
        if len(v) < want: continue
        c, r = 0, []
        for i, (d, x) in enumerate(v):
            c += x
            if i % 3 == 0 or i == len(v) - 1: r.append([i + 1, round(c, 2)])
        out.append(dict(y=y, v=round(c, 1), n=len(v), rows=r))
    fy = [o for o in out if o['y'] != cur]
    if not out or out[-1]['y'] != cur or len(fy) < 5: raise RuntimeError('手續費每年累計湊不齊（%s）' % [o['y'] for o in out])
    low = next((o['y'] for o in reversed(fy[:-1]) if o['v'] <= fy[-1]['v']), None)   # 上一個完整年度比哪一年還低
    k = out[-1]['n']; same = [[o['y'], round(sum(x for _, x in Y[o['y']][:k]), 2)] for o in out[-ny:]]
    s365 = lambda e: sum(fe[A(e, -i)] for i in range(365))
    return dict(date=last, r365=round(s365(last) / 1e6, 1), p365=round(s365(A(last, -365)) / 1e6, 1), years=out[-ny:], low=low, top=max(([o['y'], o['v']] for o in fy), key=lambda t: t[1]), same=same)


def run(px, last, errors):
    import bv_more, etf_src
    o = {}; S = {}
    try: S = bv_more.fetch(['sth_supply_density', 'supply_density', 'sth_supply', 'fees_sum_24h_usd'])
    except Exception as e: errors.append('i02 bitview %s' % e)
    for k, f in (('efund', lambda: efund(etf_src.fetch()[0], px, last)),
                 ('sthden', lambda: sthden(_ser(S, 'sth_supply_density', last), _ser(S, 'supply_density', last), _ser(S, 'sth_supply', last), px, last) if S else None),
                 ('feeyr', lambda: feeyr(_ser(S, 'fees_sum_24h_usd', last), last) if S else None)):
        try: o[k] = f()
        except Exception as e: errors.append('i02 %s %s' % (k, e))
    return o
