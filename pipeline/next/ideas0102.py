# -*- coding: utf-8 -*-
"""2027-01-02 運營 chart-ideas.md 01/01–01/02 那批的頁面端。資料在 flows.i02（pipeline/ideas_0102.py）。
etf 加「各檔分開看」、conc 加「只看短期持有者」、txu 加「每年累計手續費」。都加在最後（舊的 m= 不變），卡片的看法不動。缺資料就跳過。"""
from say_data import own
from ideas1219 import _modes, N0, S1, MD
from ideas0101 import ser_

YI = lambda b: '%.1f 億美元' % (abs(b) * 10)          # b：十億美元
BN = lambda b: '$%.2fB' % abs(b)
MZ = lambda m: '%.2f 億美元' % (m / 100) if m >= 100 else '%s 萬美元' % N0(m * 100)          # m：百萬美元
ME = lambda m: '$%sM' % (N0(m) if m >= 100 else '%.1f' % m)
C2 = lambda v: ('%.2f' % v).replace('-', '−')


def apply(L, dn, chapters):
    I = (L.get('flows') or {}).get('i02') or {}; X = {}; done = []
    for ch in chapters:
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []: X.setdefault(c['k'], c)
    for name, key, f in (('etf', 'efund', _efund), ('conc', 'sthden', _sthden), ('txu', 'feeyr', _feeyr)):
        try:
            c = X.get(name)
            if c and not c.get('na') and I.get(key) and f(I[key], dn, c) is not False: done.append(name)
        except Exception as e: print('ideas0102 %s: %r' % (name, e))
    return done


# ── etf：IBIT、FBTC、其他分開 ──
def _efund(x, dn, c):
    i, f, o, b7, b30 = x['i'], x['f'], x['o'], x['b7'], x['b30']; n = x['nf'] - 2
    w = lambda v: '淨流入 %s' % YI(v) if v > 0 else '淨流出 %s' % YI(v); we = lambda v: 'took in %s' % BN(v) if v > 0 else 'lost %s' % BN(v)
    rz = lambda r: '連續流入 %d 天' % r if r > 0 else '連續流出 %d 天' % -r; re_ = lambda r: '%d straight %s' % (abs(r), ('inflow' if r > 0 else 'outflow') + ('' if abs(r) == 1 else 's'))
    lag = i['c'][0] > i['c'][1]; nx = max(abs(q['c'][2]) for q in (i, f)); nxr = max(abs(q['cr'][2]) for q in (i, f))
    its = [('近 %d 個交易日' % x['ns'], 'Last %d trading days' % x['ns'], 'IBIT %s、FBTC %s' % tuple('流入' if q['s20'] > 0 else '流出' for q in (i, f)), 'IBIT %s, FBTC %s' % tuple('in' if q['s20'] > 0 else 'out' for q in (i, f)), 'neu',
            'IBIT %s，FBTC %s，其他 %d 檔合計%s。到 %s 為止，IBIT %s，FBTC %s。' % (w(i['s20']), w(f['s20']), n, w(o['s20']), MD(x['date']), rz(i['run']), rz(f['run'])),
            'IBIT %s, FBTC %s and the other %d funds together %s. As of %s: IBIT %s, FBTC %s.' % (we(i['s20']), we(f['s20']), n, we(o['s20']), x['date'], re_(i['run']), re_(f['run']))),
           ('誰比較早反映', 'Which reacts first', '都不領先價格' if max(nx, nxr) < .2 else '和隔天有一點關係', 'Neither leads price' if max(nx, nxr) < .2 else 'Some next-day link', 'neu',
            '上市以來，FBTC 的流量和當天漲跌最同步（相關 %s），IBIT 和%s最同步（%s）。近 %d 個交易日，IBIT 和當天是 %s、和前一天是 %s。兩檔和隔天漲跌的相關只有 %s、%s。' % (C2(f['c'][1]), '前一天' if lag else '當天', C2(max(i['c'][:2])), 250, C2(i['cr'][1]), C2(i['cr'][0]), C2(f['c'][2]), C2(i['c'][2])),
            'Since launch FBTC flows have moved most with the same day\'s price (correlation %s) and IBIT with %s (%s). Over the last %d trading days IBIT is at %s with the same day and %s with the day before. Against the next day\'s price, both are only %s and %s.' % (C2(f['c'][1]), 'the day before' if lag else 'the same day', C2(max(i['c'][:2])), 250, C2(i['cr'][1]), C2(i['cr'][0]), C2(f['c'][2]), C2(i['c'][2])))]
    if all((f['r7'], f['r30'], i['r7'], i['r30'], b7, b30)):
        its.append(('連續流入中斷之後', 'After a streak ends', '7 天 %d%% 上漲' % f['r7']['up'], '%d%% up at 7 days' % f['r7']['up'], 'neu',
            'FBTC 連續流入 %d 天以上才中斷的有 %d 次，7 天後 %d%% 上漲、30 天後 %d%%；IBIT 有 %d 次，是 %d%% 和 %d%%；任何一天是 %d%% 和 %d%%。看不出 FBTC 中斷特別準，次數也少。' % (x['m'], f['n'], f['r7']['up'], f['r30']['up'], i['n'], i['r7']['up'], i['r30']['up'], b7['up'], b30['up']) if abs(f['r7']['up'] - b7['up']) < 15 else
            'FBTC 連續流入 %d 天以上才中斷的有 %d 次，7 天後 %d%% 上漲、30 天後 %d%%；IBIT 有 %d 次，是 %d%% 和 %d%%；任何一天是 %d%% 和 %d%%。次數少，只能參考。' % (x['m'], f['n'], f['r7']['up'], f['r30']['up'], i['n'], i['r7']['up'], i['r30']['up'], b7['up'], b30['up']),
            'FBTC has ended a run of %d or more inflow days %d times; price was higher %d%% of the time 7 days later and %d%% at 30 days. For IBIT it is %d times, %d%% and %d%%; any day, %d%% and %d%%. The sample is small%s.' % (x['m'], f['n'], f['r7']['up'], f['r30']['up'], i['n'], i['r7']['up'], i['r30']['up'], b7['up'], b30['up'], ' and FBTC shows no special edge' if abs(f['r7']['up'] - b7['up']) < 15 else '')))
    _modes(c, '每天（美元）', 'Daily (USD)').append(dict(mz='各檔分開看', me='By fund', hz='IBIT 近 %d 個交易日合計' % x['ns'], he='IBIT, %d-trading-day total' % x['ns'], f='usdB1', rows=x['rows'], p=1, npc=1, hero=0, rng=365, zones=[], bands=[], marks=[],
      leg=[], ser=[ser_(2, 'IBIT', 'IBIT', 'c3', 2), ser_(3, 'FBTC', 'FBTC', 'c5', 1.7), ser_(4, '其他 %d 檔' % n, 'Other %d' % n, 'k2', 1.3)], refs=[dict(v=0, col='k2', solid=1)],
      src='CoinMarketCap · ' + MD(x['date']), srce='CoinMarketCap · ' + x['date'],
      say=own(its, '近 %d 個交易日 IBIT %s、FBTC %s；過去兩檔都沒有比價格早。' % (x['ns'], w(i['s20']), w(f['s20'])) if max(nx, nxr) < .2 else '近 %d 個交易日 IBIT %s、FBTC %s。' % (x['ns'], w(i['s20']), w(f['s20'])),
              'Over the last %d trading days IBIT %s and FBTC %s%s.' % (x['ns'], we(i['s20']), we(f['s20']), '; neither has led price in the past' if max(nx, nxr) < .2 else '')),
      dz='這是什麼：美國現貨 ETF 分成 IBIT（貝萊德）、FBTC（富達）和其他 %d 檔，各自把近 %d 個交易日的淨流量加起來，三條相加就是全部。怎麼看：0 以上是這段時間錢在進，以下是在出；幾條線方向相反，代表只有某一家的客戶在買或賣。'
         '「相關」從 −1 到 1，越接近 1 越同步，0 是沒關係。要保留的地方：其他那條含 GBTC，2024 年的大流出主要是它；流量當天晚上或隔天才公布，所以之後的漲跌從隔天收盤算起；資料從 2024 年 1 月才有。只作讀值。' % (n, x['ns']),
      de='What it is: US spot ETFs split into IBIT (BlackRock), FBTC (Fidelity) and the other %d funds, each as a rolling %d-trading-day net flow; the three add up to the total. How to read it: above 0 money came in over the period, below 0 it left; lines pointing opposite ways mean only one issuer\'s clients are buying or selling. '
         'Correlation runs from −1 to 1: near 1 is in step, 0 is unrelated. Caveats: the other funds include GBTC, which drove the large 2024 outflows; flows are published that night or the next day, so later moves are measured from the next day\'s close; data starts in January 2024. A reading only.' % (n, x['ns'])))


# ── conc：只看短期持有者 ──
def _sthden(x, dn, c):
    h, b, u, ub = x['hi'], x['base'], x['u30'], x['ub']; v = '%.1f%%' % x['v']; up = h['g10'] - b['g10']; flat = abs(u['up'] - ub['up']) < 5; lo = x['lo']; jump = abs(x['d1'] - x['v']) >= 8
    rose = x['v'] - lo[1] >= 8
    its = [('今天', 'Today', '特別集中' if x['on'] else '還沒到特別集中', 'Very concentrated' if x['on'] else 'Not very concentrated yet', 'neu',
            '短期持有者的幣有 %s 成本在現價上下 5%% 內（7 日平均），比 2018 年以來 %d%% 的日子高；全部的幣是 %.1f%%。%s%s' % (v, x['pct'], x['all'], '%s 的低點是 %.1f%%。' % (MD(lo[0]), lo[1]) if rose else '', '單看當天是 %.1f%%，約 %s 萬顆。' % (x['d1'], N0(x['btc'] / 1e4))),
            '%s of short-term holders\' coins cost within 5%% of the current price (7-day average), higher than %d%% of days since 2018; for all coins it is %.1f%%. %s%s' % (v, x['pct'], x['all'], 'The low was %.1f%% on %s. ' % (lo[1], lo[0]) if rose else '', 'The single-day figure is %.1f%%, about %.2fM BTC.' % (x['d1'], x['btc'] / 1e6))),
           ('特別集中之後', 'After very high readings', '30 天內動超過 10%%：%d%%' % h['g10'], 'Over 10%% in 30 days: %d%%' % h['g10'], 'neu',
            '最高 10%%（%.1f%% 以上）的日子，之後 30 天內收盤離當天超過 10%% 的有 %d%%，超過 20%% 的有 %d%%；任何一天本來就有 %d%% 和 %d%%。一共 %d 段。%s' % (x['p90'], h['g10'], h['g20'], b['g10'], b['g20'], x['seg'], '波動比平常大一些，不是集中了才會動。' if up >= 5 else '和平常差不多。'),
            'After days in the top 10%% (%.1f%% or more), a close more than 10%% away came within 30 days %d%% of the time and more than 20%% away %d%%; on any day it is already %d%% and %d%%. That is %d stretches. %s' % (x['p90'], h['g10'], h['g20'], b['g10'], b['g20'], x['seg'], 'Swings are somewhat larger than usual, but large moves happen without it too.' if up >= 5 else 'That is about the same as usual.')),
           ('往哪邊', 'Which way', '看不出方向' if flat else '30 天 %d%% 上漲' % u['up'], 'No direction' if flat else '%d%% up at 30 days' % u['up'], 'neu',
            '同一批日子 30 天後 %d%% 上漲，任何一天是 %d%%；最差跌過 %.1f%%。' % (u['up'], ub['up'], abs(u['lo'])), 'From the same days price was higher after 30 days %d%% of the time, against %d%% on any day; the worst case was %s.' % (u['up'], ub['up'], S1(u['lo'])))]
    _modes(c, '全部的幣', 'All coins').append(dict(mz='只看短期持有者', me='Short-term holders', hz='短期持有者成本在現價 ±5% 內的比例', he='Short-term holder coins within ±5% of price', hs=dict(v=x['v'], f='p1'), f='p1', rows=x['rows'], p=1, hero=0, rng=365, zones=[], bands=[], marks=[],
      ser=[ser_(3, '短期持有者 7 日平均', 'Short-term, 7-day average', 'ac', 2), dict(c=2, zh='每日', en='Daily', col='k2', w=.8, op=.5), ser_(4, '全部的幣', 'All coins', 'c4', 1.4)],
      refs=[dict(v=x['p90'], col='c5', nt=1, zh='前 10%%（%.1f%%）' % x['p90'], en='top 10%% (%.1f%%)' % x['p90'])],
      leg=[['c3', '長期持有者籌碼', 'Long-term holder supply', 'box'], ['ac', '短期持有者籌碼', 'Short-term holder supply', 'box'], ['c5', '2018 年以來的前 10%', 'Top 10% since 2018', 'dash']],
      src='Bitview · ' + MD(x['date']), srce='Bitview · ' + x['date'],
      say=own(its, '短期持有者的幣有 %s 擠在現價上下 5%% 內，%s；這只說波動大小，不說方向。' % (v, '在最高 10% 裡' if x['on'] else '還沒到最高 10%% 的 %.1f%%' % x['p90']),
              '%s of short-term holders\' coins sit within 5%% of price, %s. It speaks to the size of swings, not direction.' % (v, 'in the top 10% of readings' if x['on'] else 'below the top-10%% line of %.1f%%' % x['p90'])),
      dz='這是什麼：短期持有者是買進不到 155 天的人。這張看他們的幣有多少成本在現價上下 5% 內，分母只有他們的幣，所以比「全部的幣」高很多。怎麼看：比例越高，越多新買家的成本擠在現價附近，價格一動，他們很快就從賺變賠或從賠變賺。粗線是 7 日平均，細線是每日。'
         '要保留的地方：每日值會跟著價格跳，價格一離開那一帶就掉下來，所以看 7 日平均；回測的日子彼此重疊，30 天內動 10% 對 BTC 本來就常見，要和任何一天比才有意義。只作讀值。',
      de='What it is: short-term holders are people who bought less than 155 days ago. This shows how much of their supply cost within 5% of the current price; only their coins are in the denominator, so it runs far above the all-coins line. How to read it: the higher it is, the more recent buyers sit close to break-even, and a small move flips them between profit and loss. The thick line is the 7-day average, the thin one daily. '
         'Caveats: the daily value jumps with price and falls as soon as price leaves the area, hence the average. The tested days overlap, and a 10% move within 30 days is common for BTC anyway, so the comparison with any day is what matters. A reading only.'))


# ── txu：每年累計手續費 ──
def _feeyr(x, dn, c):
    ys = x['years']; cur, fy = ys[-1], ys[:-1]; p = fy[-1]; n = cur['n']; col = {0: 'ac', 1: 'c3', 2: 'c5', 3: 'c4'}; m = len(ys)
    sers = [dict(zh=y['y'], en=y['y'], col=col.get(m - 1 - i, 'k2'), w=2.4 if i >= m - 2 else 1.5, op=1 if i >= m - 2 else .85, rows=y['rows']) for i, y in enumerate(ys)]
    ch = (x['r365'] / x['p365'] - 1) * 100; t = x['top']
    lowz = '，是 %d 年以來最低的一年' % (int(x['low']) + 1) if x.get('low') and int(p['y']) - int(x['low']) >= 3 else ''; lowe = ', the lowest since %d' % (int(x['low']) + 1) if lowz else ''
    its = [('最近 365 天', 'Last 365 days', '比前一年%s %.0f%%' % ('多' if ch > 0 else '少', abs(ch)), '%.0f%% %s than a year earlier' % (abs(ch), 'more' if ch > 0 else 'less'), 'neu', '全網手續費合計 %s，前一個 365 天是 %s，%s %.0f%%。搶著轉帳的人%s。' % (MZ(x['r365']), MZ(x['p365']), '多了' if ch > 0 else '少了', abs(ch), '比前一年少' if ch < -20 else '比前一年多' if ch > 20 else '和前一年差不多'),
            'Fees across the network total %s, against %s in the 365 days before, %.0f%% %s. Competition to get transactions through is %s.' % (ME(x['r365']), ME(x['p365']), abs(ch), 'more' if ch > 0 else 'less', 'lower than a year earlier' if ch < -20 else 'higher than a year earlier' if ch > 20 else 'about the same')),
           ('各年整年', 'Full years', '%s 年 %s' % (p['y'], MZ(p['v'])), '%s: %s' % (p['y'], ME(p['v'])), 'neu', '%s 年 %s%s。再往前：%s。最高是 %s 年的 %s。' % (p['y'], MZ(p['v']), lowz, '、'.join('%s 年 %s' % (y['y'], MZ(y['v'])) for y in fy[:-1][::-1]), t[0], MZ(t[1])),
            '%s came to %s%s. Before that: %s. The highest was %s with %s.' % (p['y'], ME(p['v']), lowe, ', '.join('%s %s' % (y['y'], ME(y['v'])) for y in fy[:-1][::-1]), t[0], ME(t[1])))]
    if n >= 30:
        s = x['same']
        its.append(('同一段天數', 'Same stretch of days', '%s 年 %s' % (cur['y'], MZ(cur['v'])), '%s: %s' % (cur['y'], ME(cur['v'])), 'neu', '%s 年前 %d 天累計 %s；往年同一段：%s。' % (cur['y'], n, MZ(cur['v']), '、'.join('%s 年 %s' % (y, MZ(v)) for y, v in s[:-1][::-1])),
            'The first %d days of %s total %s; the same stretch in earlier years: %s.' % (n, cur['y'], ME(cur['v']), ', '.join('%s %s' % (y, ME(v)) for y, v in s[:-1][::-1]))))
    _modes(c, '交易筆數', 'Transactions').append(dict(mz='每年累計手續費', me='Fees by year', hz='最近 365 天的全網手續費', he='Network fees, last 365 days', hs=dict(v=x['r365'], f='usdM'), src='Bitview · ' + MD(x['date']), srce='Bitview · ' + x['date'],
      xy=dict(xk='days', f='usdM', z0=['1/1', '1 Jan', '1 Jan'], series=sers), say=own(its, '最近 365 天全網手續費 %s，比前一個 365 天%s %.0f%%。' % (MZ(x['r365']), '多' if ch > 0 else '少', abs(ch)), 'Network fees over the last 365 days are %s, %.0f%% %s than the 365 days before.' % (ME(x['r365']), abs(ch), 'more' if ch > 0 else 'less')),
      dz='這是什麼：所有人轉帳付給礦工的手續費，換成美元，每年 1 月 1 日從 0 重新累計。怎麼看：線越陡，那段時間搶著轉帳的人越多；不同年份同一天可以直接比。要保留的地方：用美元算，幣價高的年份本來就比較多；2023、2024 年的大跳升主要來自銘文和符文，不是付款變多；年初幾週線還很短。這張沒有拿來測漲跌。只作讀值。',
      de='What it is: every fee paid to miners for transactions, in dollars, restarted from zero each 1 January. How to read it: the steeper the line, the more people were competing to transact; the same day can be compared across years. Caveats: in dollars, years with a higher BTC price naturally run higher; the big jumps in 2023 and 2024 came mainly from inscriptions and Runes, not payments; the line is very short early in a year. It has not been tested against price. A reading only.'))
