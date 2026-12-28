# -*- coding: utf-8 -*-
"""聯準會在收錢還是放錢（2026-12-28 使用者傳 AiCoin「聯準會總資產 50／100 週金叉，上次比特幣漲 919%」那則貼文，問底層邏輯是什麼，看完說「做新圖」）。

使用者同時定了看法的標準：「漲跌就是個概率性問題，任何可以提高判斷概率的數據指標都是有意義的」「只是要了解前提，和影響的強弱」。
所以不問「能不能確定會漲」，問兩件事：前提（聯準會資產在收縮還是增加、增加多久了）和強弱（增加多少，之後一年 BTC 的上漲比例差多少）。

資料：FRED WALCL（每週三，百萬美元）。50／100 週均線的差＝最近 50 週平均減再前面 50 週平均的一半，站上去就是「從收錢轉成放錢」。
tiers  照一年增減分四種狀態，每週看一次，之後 365 天 BTC 漲跌，對照 2013 年起任何一週：
       shrink 比一年前少；small 多 0–10%；early 多 10% 以上、連續不到 26 週；late 多 10% 以上、連續 26 週以上。
       same＝同一時期（前後一年內）任何一天的中位數；cool＝這一段是從大增降下來的（不是從收縮轉過來）。seg＝把相隔 26 週內的併成一段（相鄰幾週的一年報酬幾乎一樣，真正的樣本數是段數，不是週數）。
grid   放寬均線長度（短 20–60 週、長 50–130 週）找金叉，同一年的收成一段，一年後的中位數對照同期（前後一年內任何一天）；
       peak＝金叉後一年內資產年增率最高到多少（力道）。只收 10 組以上的年份。
失敗只是沒有這張卡。"""
import bisect, datetime as dt, statistics as st

dn = lambda d: (dt.date.fromisoformat(d) - dt.date(1970, 1, 1)).days
add = lambda d, k: (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()
T0 = '2013-01-01'; BIG, EARLY = 10.0, 26
FAST, SLOW = range(20, 61, 5), range(50, 131, 10)


def _ma(cum, n): return [None if i < n - 1 else (cum[i + 1] - cum[i + 1 - n]) / n for i in range(len(cum) - 1)]


def _stat(r):
    r = [x for x in r if x is not None]
    return dict(n=len(r), up=round(sum(x > 0 for x in r) / len(r) * 100), med=round(st.median(r), 1), worst=round(min(r), 1)) if r else None


def build(walcl, px, last):
    """walcl＝[(日期, 百萬美元)]；px＝{日期: BTC 收盤}"""
    W = [(d, v / 1e6) for d, v in sorted(walcl) if d <= last]
    if len(W) < 600: raise RuntimeError('WALCL 只有 %d 筆' % len(W))
    D = [d for d, _ in W]; v = [x for _, x in W]; cum = [0.0]
    for x in v: cum.append(cum[-1] + x)
    a, b = _ma(cum, 50), _ma(cum, 100); N = len(v)
    yoy = [None if i < 52 else (v[i] / v[i - 52] - 1) * 100 for i in range(N)]
    fw = lambda d, n=365: (px[add(d, n)] / px[d] - 1) * 100 if px.get(d) and px.get(add(d, n)) else None

    AD = sorted(d for d in px if d >= '2011-06-01'); R = {d: fw(d) for d in AD}
    near = {}
    def same(d):   # 前後一年內任何一天的中位數
        if d not in near:
            lo, hi = bisect.bisect_left(AD, add(d, -365)), bisect.bisect_right(AD, add(d, 365))
            r = [R[k] for k in AD[lo:hi] if R[k] is not None]; near[d] = st.median(r) if r else None
        return near[d]

    # 四種狀態
    run, st_ = 0, []
    for y in yoy:
        run = run + 1 if y is not None and y > BIG else 0
        st_.append(None if y is None else 'shrink' if y <= 0 else 'small' if y <= BIG else 'early' if run < EARLY else 'late')
    idx = [i for i in range(N) if D[i] >= T0 and D[i] in px]
    base = _stat([fw(D[i]) for i in idx]); tiers = {}
    for k in ('shrink', 'small', 'early', 'late'):
        ii = [i for i in idx if st_[i] == k and fw(D[i]) is not None]; seg = []
        for i in ii:
            if seg and i - seg[-1][-1] <= 26: seg[-1].append(i)
            else: seg.append([i])
        s = _stat([fw(D[i]) for i in ii])
        if s: tiers[k] = dict(s, seg=[dict(a=D[g[0]], b=D[g[-1]], same=round(same(D[g[len(g) // 2]]), 1), cool=int(k == 'small' and g[0] > 0 and st_[g[0] - 1] in ('early', 'late')), **{q: w for q, w in _stat([fw(D[i]) for i in g]).items() if q != 'worst'}) for g in seg])
    now = st_[-1]; j = N - 1
    while j > 0 and st_[j - 1] == now: j -= 1

    # 50／100 週交叉
    cr = [dict(d=D[i], up=int(a[i] > b[i]), px=px.get(D[i]), r365=None if fw(D[i]) is None else round(fw(D[i]), 1), yoy=round(yoy[i], 1))
          for i in range(100, N) if (a[i] > b[i]) != (a[i - 1] > b[i - 1])]
    lc = cr[-1]; lp = px.get(last) or px[max(d for d in px if d <= last)]
    after = [px[d] for d in px if lc['d'] <= d <= last]
    lc = dict(lc, chg=round((lp / lc['px'] - 1) * 100, 1), low=round((min(after) / lc['px'] - 1) * 100, 1), days=dn(last) - dn(lc['d'])) if lc['px'] else lc

    # 放寬均線長度的金叉
    ev = {}; MA = {n: _ma(cum, n) for n in set(FAST) | set(SLOW)}
    for f in FAST:
        for s in SLOW:
            if s < f * 1.5: continue
            for i in range(s, N):
                if MA[f][i] > MA[s][i] and MA[f][i - 1] <= MA[s][i - 1] and D[i] >= T0: ev.setdefault(D[i][:4], []).append(i)
    grid = []
    for y, ii in sorted(ev.items()):
        if len(ii) < 10: continue
        r = [fw(D[i]) for i in ii]; ok = [(x, same(D[i])) for x, i in zip(r, ii) if x is not None]; full = len(ok) == len(ii)
        m = sorted(ii)[len(ii) // 2]; pk = [q for q in yoy[m:m + 53] if q is not None]
        grid.append(dict(y=y, n=len(ii), a=D[min(ii)], b=D[max(ii)], after=round(st.median(x for x, _ in ok), 1) if full else None,
                         worst=round(min(x for x, _ in ok), 1) if full else None, same=round(st.median(z for _, z in ok), 1) if full else None, peak=round(max(pk), 1)))
    rows = [[dn(D[i]), round(px[D[i]], 2 if px[D[i]] < 100 else 0) if D[i] in px else None, round(v[i], 3), round(a[i], 4), round(b[i], 4), round(yoy[i], 2)] for i in range(N) if D[i] >= '2012-01-01']
    return dict(date=D[-1], v=round(v[-1], 3), yoy=round(yoy[-1], 2), chg=round(v[-1] - v[-53], 3), h26=round((v[-1] - v[-27]) * 1000, 1), ma50=round(a[-1], 3), ma100=round(b[-1], 3),
                on=int(a[-1] > b[-1]), last=lc, crosses=cr, tier=now, tier_since=D[j], base=base, tiers=tiers, grid=grid, rows=rows,
                note='FRED WALCL（每週三，兆美元）；tiers＝照一年增減分四種狀態之後 365 天 BTC 漲跌（seg 是併出來的段數），base＝%s 起任何一週；grid＝放寬均線長度的金叉；一年報酬每週重疊，樣本要看段數' % T0)


if __name__ == '__main__':
    import json, subprocess, macro_more as M
    get = lambda u: subprocess.run(['curl', '-sS', '--max-time', '60', u], capture_output=True, text=True).stdout
    cm = json.loads(get('https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=PriceUSD&frequency=1d&start_time=2010-07-18&page_size=10000'))['data']
    px = {x['time'][:10]: float(x['PriceUSD']) for x in cm}
    o = build(M.fred(get, 'WALCL'), px, max(px)); o['rows'] = o['rows'][-2:]; print(json.dumps(o, ensure_ascii=False, indent=1))
