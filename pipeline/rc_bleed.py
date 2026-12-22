#!/usr/bin/env python3
"""已實現市值 30 日變化：歷次大幅流出、翻正時價格離底多遠（2026-12-22，運營轉來的建議，chart-ideas.md 同日第一則）。
規則：30 日變化轉負開一段，段內曾經 ≤ TH，第一次回到 ≥ 0 結束。離底多遠＝翻正當天收盤 ÷ 段內最低收盤 − 1（段內＝轉負那天到翻正那天）。
TH＝−4% 是看過歷史才定的，所以同時算 −3.5% 會多出哪幾段、其中幾段翻正後一年內又跌破段內低點（假翻正），一起寫在卡上。
adj()＝把疑似搬錢包日（move_days.py）換掉再算一次：交易所把舊幣搬到新地址，會照當天價格重新計價，不是真的有人撤資。兩種估法給一個範圍：
  med＝那幾天的變化換成同一個 30 天裡其他日子的中位數；batch＝只把長期持有者大額批次的已實現虧損加回去。只作讀值。"""
import bisect, datetime as dt, statistics

TH, ALT = -4.0, -3.5
_e0 = dt.date(1970, 1, 1)
_dn = lambda d: (dt.date.fromisoformat(d) - _e0).days


def chg30(d, rc, since='2011-01-01'):
    """每天的 30 日變化（%），以日期回推；since 之前太早、基數太小，不算"""
    out = []
    for i, x in enumerate(d):
        b = bisect.bisect_right(d, (dt.date.fromisoformat(x) - dt.timedelta(days=30)).isoformat()) - 1
        out.append(None if b < 0 or x < since else (rc[i] / rc[b] - 1) * 100)
    return out


def episodes(d, p, ch, th):
    """歷次大幅流出；最後一筆可能還沒翻正（open）"""
    out, neg, hit = [], None, None
    def ep(end, open_):
        lo = min(range(neg, end + 1), key=lambda q: p[q]); mn = min(range(neg, end + 1), key=lambda q: ch[q]); fl = min(range(hit, end + 1), key=lambda q: p[q])
        r = dict(start=d[neg], hit=d[hit], px_hit=round(p[hit], 2), min=round(ch[mn], 2), min_d=d[mn], low=d[lo], px_low=round(p[lo], 2), after_hit=round((p[fl] / p[hit] - 1) * 100, 1), low_first=lo <= hit)
        if open_: return dict(r, open=True)
        w = [q for q in range(end + 1, len(d)) if _dn(d[q]) <= _dn(d[end]) + 365]
        return dict(r, turn=d[end], px_turn=round(p[end], 2), up=round((p[end] / p[lo] - 1) * 100, 1), late=_dn(d[end]) - _dn(d[lo]), broke=bool(w) and min(p[q] for q in w) < p[lo])
    for i, c in enumerate(ch):
        if c is None: continue
        if c < 0 and neg is None: neg, hit = i, None
        if neg is None: continue
        if c <= th and hit is None: hit = i
        if c >= 0:
            if hit is not None: out.append(ep(i, False))
            neg = None
    if neg is not None and hit is not None: out.append(ep(len(d) - 1, True))
    return out


def build(d, p, rc):
    """d＝日期、p＝收盤、rc＝已實現市值（美元），逐日、由舊到新。回傳 flows.rc_liq.bleed"""
    ch = chg30(d, rc); E = episodes(d, p, ch, TH); A = episodes(d, p, ch, ALT); starts = {e['start'] for e in E}
    extra = [e for e in A if e['start'] not in starts and not e.get('open')]
    k = len(d) - 1; keep = {_dn(e[x]) for e in E for x in ('hit', 'min_d', 'low', 'turn') if e.get(x)}
    rows = [[_dn(d[i]), round(ch[i], 2), round(p[i], 2)] for i in range(len(d)) if ch[i] is not None and (k - i < 400 or (k - i) % 3 == 0 or _dn(d[i]) in keep)]
    return dict(date=d[k], th=TH, alt=ALT, eps=E, extra=[dict(start=e['start'], turn=e['turn'], min=e['min'], broke=e['broke']) for e in extra], rows=rows,
                note='30 日變化轉負開一段、曾 ≤ %g%%、第一次回到 ≥ 0 結束；up＝翻正當天收盤離段內最低收盤（%%），late＝晚幾天；門檻看過歷史才定、只有幾次，只作讀值' % TH)


def adj(d, rc, moves):
    """扣掉疑似搬錢包日之後，最近一天的 30 日變化（%）。30 天內沒有這種日子回傳 None"""
    mv = {m['date']: m for m in moves or []}; k = len(d) - 1
    b = bisect.bisect_right(d, (dt.date.fromisoformat(d[k]) - dt.timedelta(days=30)).isoformat()) - 1
    if b < 0: return None
    dv = [(d[j], rc[j] - rc[j - 1]) for j in range(b + 1, k + 1)]; hit = [x for x, _ in dv if x in mv]; oth = [v for x, v in dv if x not in mv]
    if not hit or len(oth) < 15: return None
    tot = sum(v for _, v in dv); mid = statistics.median(oth)
    med = tot - sum(v for x, v in dv if x in mv) + mid * len(hit); bat = tot + sum((mv[x].get('batch_m') or 0) * 1e6 for x in hit)
    return dict(date=d[k], raw=round(tot / rc[b] * 100, 2), med=round(med / rc[b] * 100, 2), batch=round(bat / rc[b] * 100, 2), days=hit)
