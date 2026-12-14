"""2026-12-14 chart-ideas（回覆 session 轉：中文圈在轉 Glassnode「九大底部指標亮五盞」）：底部清單，和頂部雷達對稱。

八項常見的熊市底部讀數，每一項用公開、免費、本站已經在用的資料，每天判斷「到了／還沒」：
  價格低於 200 週均線、MVRV < 1、賺錢的幣不到 50%、短期持有者 MVRV < 0.8、長期持有者帳面轉賠（LTH-NUPL < 0）、
  週線 RSI < 30、礦工收入偏低（Puell < 0.5）、極度恐懼（恐懼貪婪 < 20，2018/02 起才有）。
每一項另外記 2015、2018、2022 三次週期低點前後 30 天內有沒有到過，和每天到了幾項（歷史圖）。
門檻是業界常用的整數，不是看著這幾次低點調的；只作讀值，不是買點。
資料：Bitview（價格、已實現價格、短期持有者成本、獲利供給、LTH-NUPL、每日區塊補貼美元）、alternative.me（恐懼貪婪）。"""
import datetime as dt, json, urllib.request

LOWS = [('2015', '2015-01-14'), ('2018', '2018-12-15'), ('2022', '2022-11-21')]
WIN = 30   # 低點前後幾天內到過就算
EP = dt.date(1970, 1, 1)
dn = lambda d: (dt.date.fromisoformat(d) - EP).days


def _fng():
    j = json.load(urllib.request.urlopen(urllib.request.Request('https://api.alternative.me/fng/?limit=0&format=json', headers={'User-Agent': 'daybreak-pipeline'}), timeout=40))
    # alternative.me 標的是發布日（00:00 UTC），反映前一天（和 sentiment.fng_viz 一樣往前一天對齊）
    return {(dt.datetime.fromtimestamp(int(x['timestamp']), dt.timezone.utc).date() - dt.timedelta(days=1)).isoformat(): int(x['value']) for x in j['data']}


def _subsidy():
    import bv_more
    S = bv_more.fetch(['subsidy_sum_24h_usd'])['subsidy_sum_24h_usd']
    return {(bv_more.E0 + dt.timedelta(days=bv_more.START + i)).isoformat(): v for i, v in enumerate(S) if v}


def _rsi_weekly(D, px, n=14):
    """每一天的週線 RSI（Wilder）：收完的週用週日收盤，最後一根用當天收盤（進行中那週；週日當天就是收完的值）"""
    out = {}; closes = []; ag = al = None
    for d in D:
        c = px[d]
        if ag is not None:
            ch = c - closes[-1]; g2 = (ag * (n - 1) + max(ch, 0)) / n; l2 = (al * (n - 1) + max(-ch, 0)) / n
            out[d] = 100.0 if l2 == 0 else 100 - 100 / (1 + g2 / l2)
        if dt.date.fromisoformat(d).weekday() == 6:   # 週日：這週收完
            closes.append(c)
            if ag is not None:
                ch = closes[-1] - closes[-2]; ag = (ag * (n - 1) + max(ch, 0)) / n; al = (al * (n - 1) + max(-ch, 0)) / n
            elif len(closes) == n + 1:
                ch = [closes[i] - closes[i - 1] for i in range(1, n + 1)]; ag = sum(max(x, 0) for x in ch) / n; al = sum(max(-x, 0) for x in ch) / n
    return out


ITEMS = [   # k, 中文, 英文, 數值格式, 門檻說明（中、英）。頁面會吃掉「<」，一律寫成文字
    ('wma200', '價格低於 200 週均線', 'Price below the 200-week average', 'x2', '價格 ÷ 200 週均線低於 1', 'price ÷ 200-week average below 1'),
    ('mvrv', '價格低於全網平均成本（MVRV 低於 1）', 'Price below the average cost (MVRV below 1)', 'x2', '低於 1', 'below 1'),
    ('sip', '賺錢的幣不到一半', 'Under half of supply in profit', 'p1', '低於 50%', 'below 50%'),
    ('sthm', '短期持有者套 20% 以上（STH-MVRV 低於 0.8）', 'Short-term holders 20%+ underwater (STH-MVRV below 0.8)', 'x2', '低於 0.8', 'below 0.8'),
    ('lnupl', '長期持有者帳面轉賠（LTH-NUPL 低於 0）', 'Long-term holders at a paper loss (LTH-NUPL below 0)', 'n3', '低於 0', 'below 0'),
    ('rsiw', '週線 RSI 低於 30', 'Weekly RSI below 30', 'n1', '低於 30', 'below 30'),
    ('puell', '礦工收入偏低（Puell 低於 0.5）', 'Low miner revenue (Puell below 0.5)', 'n2', '低於 0.5', 'below 0.5'),
    ('fng', '極度恐懼（恐懼貪婪低於 20）', 'Extreme fear (Fear & Greed below 20)', 'n0', '低於 20', 'below 20'),
]
TH = dict(wma200=(1, '<'), mvrv=(1, '<'), sip=(50, '<'), sthm=(0.8, '<'), lnupl=(0, '<'), rsiw=(30, '<'), puell=(0.5, '<'), fng=(20, '<'))


def build(bv, last, pxc=None, fng=None, sub=None):
    pxc = pxc or {}; P = lambda d: pxc.get(d, bv['px'].get(d))
    D = [d for d in sorted(bv['px']) if d <= last and P(d)]
    px = {d: P(d) for d in D}; errs = []
    if fng is None:
        try: fng = _fng()
        except Exception as e: fng = {}; errs.append('fng %s' % e)
    if sub is None:
        try: sub = _subsidy()
        except Exception as e: sub = {}; errs.append('subsidy %s' % e)
    V = {k: {} for k, *_ in ITEMS}
    cs = [0]
    for d in D: cs.append(cs[-1] + px[d])
    for i, d in enumerate(D):
        if i >= 1399: V['wma200'][d] = px[d] / ((cs[i + 1] - cs[i - 1399]) / 1400)
        rp, st, sp, ln = bv['rp'].get(d), bv['sth'].get(d), bv['psip'].get(d), bv['lnupl'].get(d)
        if rp: V['mvrv'][d] = px[d] / rp
        if sp is not None: V['sip'][d] = sp
        if st: V['sthm'][d] = px[d] / st
        if ln is not None: V['lnupl'][d] = ln
        if d in fng: V['fng'][d] = fng[d]
    V['rsiw'] = _rsi_weekly(D, px)
    SD = sorted(sub)
    for i in range(365, len(SD)):
        d = SD[i]; w = [sub[x] for x in SD[i - 364:i + 1]]
        if d <= last: V['puell'][d] = sub[d] / (sum(w) / len(w))
    on = lambda k, d: None if d not in V[k] else (V[k][d] < TH[k][0])
    items = []
    for k, zh, en, f, tz, te in ITEMS:
        if not V[k]: continue
        dl = max(V[k]); cur = on(k, dl)
        since = None
        if cur:
            ks = sorted(x for x in V[k] if x <= dl); j = len(ks) - 1
            while j > 0 and on(k, ks[j - 1]): j -= 1
            since = ks[j]
        at = {}
        for y, ld in LOWS:
            w = [x for x in V[k] if abs(dn(x) - dn(ld)) <= WIN]
            at[y] = None if not w else any(on(k, x) for x in w)
        items.append(dict(k=k, zh=zh, en=en, f=f, tz=tz, te=te, v=round(V[k][dl], 4), date=dl, on=cur, since=since, at=at))
    # 每天到了幾項（只算當天有資料的項目；2018/02 以前沒有恐懼貪婪）
    cnt = {}
    for d in D:
        if d < '2014-11-01': continue
        a = [on(k, d) for k, *_ in ITEMS]; a = [x for x in a if x is not None]
        if len(a) >= 6: cnt[d] = (sum(a), len(a))
    CD = sorted(cnt); n_now = sum(1 for x in items if x['on']); N = len(items)
    at_n = {y: sum(1 for x in items if x['at'][y]) for y, _ in LOWS}
    at_day = {y: (max((cnt[x][0] for x in CD if abs(dn(x) - dn(ld)) <= WIN), default=None)) for y, ld in LOWS}   # 低點前後 30 天內同一天最多到幾項
    # 過去哪些時候「同一天到了 ≥ 現在的項數」：以 90 天為間隔分段，列每段的起訖和最高
    eps = []
    if n_now:
        for d in CD:
            if cnt[d][0] < n_now: continue
            if eps and dn(d) - dn(eps[-1]['end']) <= 90: eps[-1]['end'] = d; eps[-1]['mx'] = max(eps[-1]['mx'], cnt[d][0])
            else: eps.append(dict(start=d, end=d, mx=cnt[d][0]))
    for e in eps:   # 那一段開始那天的價格、之後一年內最低收盤離它多遠（看到了這麼多項之後還跌多少）
        w = [x for x in D if dn(e['start']) <= dn(x) <= dn(e['start']) + 365]; lo = min(w, key=lambda x: px[x])
        e.update(px=round(px[e['start']]), low=lo, low_px=round(px[lo]), dd=round((px[lo] / px[e['start']] - 1) * 100, 1), done=dn(last) - dn(e['start']) >= 365)
    keep = set(CD[-400:]) | set(CD[::3])
    rows = [[dn(d), round(px[d]), cnt[d][0]] for d in CD if d in keep]
    return dict(date=last, n=n_now, of=N, items=items, at_n=at_n, at_day=at_day, eps=eps, rows=rows, win=WIN, lows=[ld for _, ld in LOWS], errs=errs,
                src='Bitview、alternative.me', note='八項常見的熊市底部讀數，門檻用業界常用的整數；低點前後 30 天內到過就算；只作讀值')


if __name__ == '__main__':
    import pickle, sys
    bv = pickle.load(open(sys.argv[1], 'rb')); x = build(bv, max(bv['px']))
    print(x['n'], x['of'], x['at_n'], x['at_day'], x['errs'])
    for it in x['items']: print(it['k'], it['v'], it['on'], it['since'], it['at'])
    print(x['eps'])
