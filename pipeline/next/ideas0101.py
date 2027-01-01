# -*- coding: utf-8 -*-
"""2027-01-01 運營 chart-ideas.md 12/31–01/01 那批的頁面端。資料在 flows.i01（pipeline/ideas_0101.py）。
svol 加「各家分開看」、tk 加「失衡率」、wma 加一則 100 個月均線的讀數。都加在最後（舊的 m= 不變），卡片的看法不動。缺資料就跳過。"""
from say_data import own
from ideas1219 import _modes, _item, U, S1, N0, MD, YM

X1 = lambda v: '%.1f 倍' % v
XE = lambda v: '%.1f×' % v
P2 = lambda v: '0.0%' if abs(v) < .05 else ('%+.1f%%' % v).replace('-', '−')
GZ = lambda n: N0(abs(n)) + ' 顆'
GE = lambda n: N0(abs(n)) + ' BTC'


def apply(L, dn, chapters):
    I = (L.get('flows') or {}).get('i01') or {}; X = {}; done = []
    for ch in chapters:
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []: X.setdefault(c['k'], c)
    for name, key, f in (('svol', 'volx', _volx), ('tk', 'imb', _imb), ('wma', 'ma100', _ma100)):
        try:
            c = X.get(name)
            if c and not c.get('na') and I.get(key) and f(I[key], dn, c) is not False: done.append(name)
        except Exception as e: print('ideas0101 %s: %r' % (name, e))
    return done


# ── svol：各家分開看 ──
def _volx(x, dn, c):
    h = x['hi']; a, k = x['x'], x['kx']; n = len(x['ex']); nz = '零一二三四五六七八'[n]; hit = a >= h; odd = (k >= h) != hit
    ez = '、'.join('%s %s' % (e['k'], X1(e['x'])) for e in x['ex']); ee = ', '.join('%s %s' % (e['k'], XE(e['x'])) for e in x['ex']); names = '、'.join(e['k'] for e in x['ex']); namee = ', '.join(e['k'] for e in x['ex'])
    endz = ('合計算放量' if hit else '合計還不算放量') + ('，Kraken 一家%s' % ('卻有放量' if k >= h else '卻沒有') if odd else '，Kraken 一家也是一樣')
    ende = ('The total counts as heavy volume' if hit else 'The total is not heavy volume') + (', though Kraken alone %s' % ('is' if k >= h else 'is not') if odd else ', and Kraken alone says the same')
    its = [('今天', 'Today', X1(a), XE(a), 'neu',
            '%s家合計成交 %s，是前 20 天平均的 %s、前一天的 %s。%s。' % (nz, GZ(x['btc']), X1(a), X1(x['prev']), endz),
            'The %d exchanges traded %s, %s their prior 20-day average and %s the day before. %s.' % (n, GE(x['btc']), XE(a), XE(x['prev']), ende)),
           ('各家是自己的幾倍', 'Each against itself', 'Kraken %s' % X1(k), 'Kraken %s' % XE(k), 'neu',
            '和自己前 20 天的平均比：%s。Kraken 只佔%s家合計的 %.0f%%。' % (ez, nz, x['ksh']), 'Against its own prior 20-day average: %s. Kraken is only %.0f%% of the total.' % (ee, x['ksh'])),
           ('只看 Kraken 會看錯幾次', 'How often Kraken misleads', '%d / %d 天' % (x['miss'], x['nk']), '%d of %d days' % (x['miss'], x['nk']), 'neu',
            '近 %d 天裡，Kraken 到 %s以上有 %d 天，其中 %d 天合計沒到。' % (x['n'], X1(h), x['nk'], x['miss']), 'Over the last %d days Kraken reached %s on %d days; on %d of them the total did not.' % (x['n'], XE(h), x['nk'], x['miss']))]
    s, b = x.get('r30'), x.get('b30')
    if s and b: its.append(('放量之後', 'After heavy volume', '30 天 %d%% 上漲' % s['up'], '%d%% up at 30 days' % s['up'], 'neu',
            '合計到 %s以上的日子，30 天後 %d%% 上漲，任何一天是 %d%%。這些日子只集中在 %d 段，不能當訊號。' % (X1(h), s['up'], b['up'], x['segs']),
            'After days with the total at %s or more, price was higher 30 days later %d%% of the time, against %d%% on any day. Those days sit in only %d stretches, so it is not a signal.' % (XE(h), s['up'], b['up'], x['segs'])))
    _modes(c, '平常的幾倍', 'Versus normal').append(dict(mz='各家分開看', me='By exchange', hz='%s家現貨交易所合計，是前 20 天平均的幾倍' % nz, he='%d spot exchanges combined, versus the prior 20-day average' % n, f='x2', rows=x['rows'], p=1, npc=1, hero=1, rng=365, zones=[], bands=[], marks=[], leg=[],
      ser=[ser_(3, 'Kraken 一家', 'Kraken alone', 'c5', 1.2), ser_(2, '%s家合計' % nz, 'All %d combined' % n, 'c3', 1.9)],
      refs=[dict(v=1, col='k2', solid=1), dict(v=h, col='k2', zh='%s：放量' % X1(h), en='%s: heavy volume' % XE(h))],
      src='%s · %s' % (' · '.join(e['k'] for e in x['ex']), MD(x['date'])), srce='%s · %s' % (' · '.join(e['k'] for e in x['ex']), x['date']),
      say=own(its, '%s家合計是前 20 天平均的 %s，Kraken 一家是 %s；%s。' % (nz, X1(a), X1(k), endz), 'The %d exchanges combined are at %s their prior 20-day average and Kraken alone at %s. %s.' % (n, XE(a), XE(k), ende)),
      dz='這是什麼：%s%s家現貨交易所每天成交幾顆，除以前 20 天的平均。有人只看一家就說「今天放量」，這張把合計和 Kraken 一家放在一起。怎麼看：1 倍是和最近一樣，到 %s以上才算放量；兩條線分開的日子，代表只有一家比較熱，不是整個市場。'
         '要保留的地方：不含 ETF 和永續合約；Binance、Bybit 是對 USDT 的交易，其他是對美元；週末的量本來就比較小。成交量只說明熱不熱鬧，不說方向。只作讀值。' % (names, nz, X1(h)),
      de='What it is: BTC traded each day on %d spot exchanges (%s), divided by the prior 20-day average. People often call a day heavy from one exchange; this puts the total next to Kraken alone. How to read it: 1× is the same as lately and %s or more counts as heavy; when the two lines part, one venue was busy rather than the whole market. '
         'Caveats: no ETFs or perpetuals; Binance and Bybit trade against USDT, the others against dollars; weekends are naturally quieter. Volume shows activity, not direction. A reading only.' % (n, namee, XE(h))))


def ser_(i, zh, en, col, w): return dict(c=i, zh=zh, en=en, col=col, w=w)


# ── tk：主動買賣失衡率 ──
def _day(q, zh, en):
    """一天的淨買賣是分散的，還是靠一小時"""
    w, we = ('買', 'bought') if q['net'] >= 0 else ('賣', 'sold')
    if abs(q['r']) < .5: return '%s買賣幾乎打平（%s）' % (zh, P2(q['r'])), '%s was close to even (%s)' % (en, P2(q['r']))
    if not q['one']: return '%s淨%s %s，不是靠一個小時，拿掉最大的一小時還有 %s' % (zh, w, GZ(q['net']), GZ(q['left'])), '%s net %s %s, spread over the day: %s remains without the largest hour' % (en, we, GE(q['net']), GE(q['left']))
    flip = q['left'] * q['net'] < 0; o = '買' if q['left'] > 0 else '賣'; oe = 'bought' if q['left'] > 0 else 'sold'
    return ('%s淨%s %s，主要靠 %02d:00（UTC）那一小時，拿掉它%s %s' % (zh, w, GZ(q['net']), q['hour'], '就變成淨' + o if flip else '只剩', GZ(q['left'])),
            '%s net %s %s, mostly in the %02d:00 UTC hour; without it the day is %s %s' % (en, we, GE(q['net']), q['hour'], 'net ' + oe if flip else 'down to', GE(q['left'])))


def _imb(x, dn, c):
    s, p, b = x['spot'], x['perp'], x['b30']; its = []
    w = lambda v: ('主動買比較多', 'more buying') if v > .05 else ('主動賣比較多', 'more selling') if v < -.05 else ('買賣打平', 'even')
    ds, dp = s['pct'], p['pct']; endz = '現貨買得比較急' if ds - dp >= 20 else '永續買得比較急' if dp - ds >= 20 else '兩邊的急迫程度差不多'; ende = 'Spot buyers are the more eager' if ds - dp >= 20 else 'Perpetual buyers are the more eager' if dp - ds >= 20 else 'Both sides are about equally eager'
    its.append(('近 7 天', 'Last 7 days', '現貨 %s' % P2(s['r7']), 'Spot %s' % P2(s['r7']), 'neu',
      '現貨 %s（%s），在 2021 年 8 月以來排第 %d 百分位；永續 %s（%s），第 %d 百分位。和各自的過去比，%s。' % (P2(s['r7']), w(s['r7'])[0], ds, P2(p['r7']), w(p['r7'])[0], dp, endz),
      'Spot is %s (%s), the %s percentile since August 2021; perpetuals are %s (%s), the %s percentile. Each against its own past: %s.' % (P2(s['r7']), w(s['r7'])[1], _th(ds), P2(p['r7']), w(p['r7'])[1], _th(dp), ende[0].lower() + ende[1:])))
    if s.get('day') and p.get('day'):
        a, d = _day(s['day'], '現貨', 'Spot'), _day(p['day'], '永續', 'Perpetuals'); k = (s['day']['one'] and abs(s['day']['r']) >= .5) or (p['day']['one'] and abs(p['day']['r']) >= .5)
        its.append(('這一天是分散還是集中', 'Spread out or one burst', '靠一小時' if k else '分散', 'One hour' if k else 'Spread out', 'neu', '%s。%s。' % (a[0], d[0]), '%s. %s.' % (a[1], d[1])))
    h, l = p['hi']['r30'], p['lo']['r30']
    sh, sl = s['hi']['r30'], s['lo']['r30']; less = bool(h and l and sh and sl and abs(sh['up'] - sl['up']) < abs(h['up'] - l['up']))
    if h and l and b: its.append(('永續特別偏一邊之後', 'After perps lean hard', '30 天 %d%% 對 %d%%' % (h['up'], l['up']), '%d%% vs %d%% at 30 days' % (h['up'], l['up']), 'neu',
      '永續 7 天失衡率在最高 10%%（%s 以上）時，30 天後 %d%% 上漲；在最低 10%%（%s 以下）時 %d%%；任何一天是 %d%%。各 %d 段和 %d 段，最差也跌過 %s。%s' % (P2(p['th'][1]), h['up'], P2(p['th'][0]), l['up'], b['up'], p['hi']['seg'], p['lo']['seg'], S1(h['lo']), '現貨的差距比較小（%d%% 對 %d%%）。' % (sh['up'], sl['up']) if less else ''),
      'With the 7-day perpetual imbalance in its top 10%% (%s or more), price was higher 30 days later %d%% of the time; in its bottom 10%% (%s or less), %d%%; on any day, %d%%. That is %d and %d stretches, and the worst case after a high reading was still %s.%s' % (P2(p['th'][1]), h['up'], P2(p['th'][0]), l['up'], b['up'], p['hi']['seg'], p['lo']['seg'], S1(h['lo']), ' The gap is smaller for spot (%d%% vs %d%%).' % (sh['up'], sl['up']) if less else '')))
    _modes(c, '現貨與永續', 'Spot and perpetuals').append(dict(mz='失衡率', me='Imbalance', hz='現貨 7 天失衡率', he='Spot 7-day imbalance', f='ps2', rows=x['rows'], p=1, hero=0, rng=365, zones=[], bands=[], marks=[], leg=[],
      ser=[ser_(2, '現貨', 'Spot', 'c3', 1.8), ser_(3, '永續', 'Perpetuals', 'ac', 1.4)], refs=[dict(v=0, col='k2', solid=1)],
      src='Binance · Coinalyze · ' + MD(x['date']), srce='Binance · Coinalyze · ' + x['date'],
      say=own(its, '近 7 天現貨失衡率 %s、永續 %s；和各自的過去比，%s。' % (P2(s['r7']), P2(p['r7']), endz), 'The 7-day imbalance is %s for spot and %s for perpetuals. Against their own past, %s.' % (P2(s['r7']), P2(p['r7']), ende[0].lower() + ende[1:])),
      dz='這是什麼：主動買減主動賣，再除以總成交量，7 天合計。永續的成交量比現貨大很多，只比顆數永遠是永續比較大；換成比率才看得出哪一邊比較急。怎麼看：0 以上是主動買比較多，以下是主動賣比較多；兩條線平常都略低於 0，所以也要和自己的過去比。「靠一小時」是把當天同方向最大的一小時拿掉，剩不到一半就算。'
         '要保留的地方：現貨是 Binance、Coinbase、Bybit，永續是 Binance、Bybit、OKX 的 USDT 合約，不是全市場；每一筆成交都有買方和賣方，這裡只看是誰主動。「之後漲跌」的最高、最低 10% 是用整段歷史切的，日子也會重疊，只作讀值。',
      de='What it is: taker buys minus taker sells divided by total volume, over 7 days. Perpetuals trade far more than spot, so raw BTC always makes them look bigger; a ratio shows which side is more eager. How to read it: above 0 takers bought more, below 0 they sold more; both lines usually sit slightly below 0, so compare each with its own past. "One hour" means that removing the largest hour in the day\'s direction leaves less than half. '
         'Caveats: spot is Binance, Coinbase and Bybit; perpetuals are the USDT contracts on Binance, Bybit and OKX, not the whole market. Every trade has a buyer and a seller; this only shows who crossed the spread. The top and bottom 10% are cut from the full history and the days overlap, so it is a reading only.'))


def _th(n): return '%d%s' % (n, 'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th'))


# ── wma：100 個月均線 ──
def _ma100(x, dn, c):
    u, v = x['under'], x['eunder']; mz = YM(x['month'])
    f = lambda q: '從沒跌破過' if not q else '跌破過 %d 個月（%s）' % (len(q), '、'.join(YM(m) for m in q[-3:])) if len(q) > 1 or q[0] != x['month'] else '第一次跌破'
    fe = lambda q: 'never broken' if not q else 'below it in %d months (%s)' % (len(q), ', '.join(q[-3:])) if len(q) > 1 or q[0] != x['month'] else 'broken for the first time'
    sd = lambda g: '高' if g >= 0 else '低'; se = lambda g: 'above' if g >= 0 else 'below'; ab = lambda g: '%.1f%%' % abs(g)
    _item(c, ('100 個月均線', '100-month average', U(x['ma']), U(x['ma']), 'neu',
      '%s 月收盤 %s。簡單平均在 %s，收盤比它%s %s，%s 有這條線以來%s。指數平均（最近的月份比重大）在 %s，收盤比它%s %s，%s。有人說跌破、有人說沒有，是算法不同。' % (mz, U(x['px']), U(x['ma']), sd(x['gap']), ab(x['gap']), YM(x['since']), f(u), U(x['ema']), sd(x['egap']), ab(x['egap']), f(v)),
      'The %s monthly close was %s. The simple average is %s, with the close %s %s it: %s since the line began in %s. The exponential average, which weights recent months more, is %s, with the close %s %s it: %s. Whether it "broke" depends on which one is used.' % (x['month'], U(x['px']), U(x['ma']), ab(x['gap']), se(x['gap']), fe(u), x['since'], U(x['ema']), ab(x['egap']), se(x['egap']), fe(v))), 2, 4)
