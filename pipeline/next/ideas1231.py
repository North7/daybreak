# -*- coding: utf-8 -*-
"""2026-12-31 運營 chart-ideas.md 12/20–12/31 那批（使用者：「處理」）的頁面端。資料在 flows.i31（pipeline/ideas_1231.py）。
照規則 ㊻ 和 README「加卡門檻」：能加在現有卡的就加檢視或讀數，只有一張新卡 wkbuy（近四年每週買一次有多少在賠）。每一項各自 try，缺資料就跳過。
檢視一律加在最後，舊的 m= 連結不會跑掉。apply(L, dn, chapters) 在各頁都排好之後呼叫（site_data.build 最後）。"""
from say_data import own
from ideas1219 import _modes, _item, ser, U, S1, S0, N0, MD, YMD, YM, Y

CG = ['k2', 'c5', 'c4', 'ink', 'c3']   # 歷輪的顏色，和 levels、stkg 那幾張一樣（最後一個是這一輪）
WAN = lambda v: ('%.1f 萬' % (v / 1e4)).replace('.0 ', ' ') if abs(v) >= 1e4 else N0(v) + ' '   # 後面直接接「顆」「筆」
KB = lambda v: '%.2fM' % (v / 1e6) if abs(v) >= 1e6 else '%.1fK' % (v / 1e3) if abs(v) >= 1e3 else N0(v)
D1 = lambda v: ('−' if v < 0 else '+') + U(abs(v))
YI = lambda b: ('%s 億美元' % N0(b * 10))
YS = lambda b: (('+' if b > 0 else '−' if b < 0 else '') + YI(abs(b)))
BS = lambda b, n=1: ('+' if b > 0 else '−' if b < 0 else '') + '$%.*fB' % (n, abs(b))
row = lambda zh, en, v, **k: dict(zh=zh, en=en, v=v, **k)


def _cyc(cy, zh='高點', en='peak', key='top'):
    """歷輪對齊的線：這一輪粗、其他細"""
    return [dict(zh='%s %s%s' % (YM(y[key]), zh, '（這一輪）' if y['now'] else ''), en='%s %s%s' % (y[key][:7], en, ' (now)' if y['now'] else ''), col=CG[(i + 5 - len(cy)) % 5],
                 w=2.4 if y['now'] else 1.3, op=1 if y['now'] else .8, rows=y['rows']) for i, y in enumerate(cy)]


def apply(L, dn, chapters):
    I = (L.get('flows') or {}).get('i31') or {}; X, G = {}, {}; done = []
    for ch in chapters:
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []: X.setdefault(c['k'], c); G.setdefault(c['k'], g)
    for name, key, f in (('sthgap', 'costgap', _costgap), ('sthgap', 'sthz', _sthz), ('rloss', 'cumloss', _cumloss), ('etf', 'etfyear', _etfyear), ('etfcost', 'etfyear', _etffund), ('fedx', 'fedten', _fedten),
                         ('tiercost', 'tierdeep', _tier), ('oieth', 'ethbtc', _ethbtc), ('oieth', 'ethbtc', _dom), ('txu', 'runes', _runes), ('stk', 'worst', _worst), ('mon', 'season', _season), ('mnav', 'sats', _sats),
                         ('pcr', 'opt', _rr), ('oi', 'opt', _oi), ('bookimb', None, _depth), ('pcost', None, _pcost), ('treasury', None, _who)):
        try:
            c = X.get(name)
            if c and not c.get('na') and (key is None or I.get(key)) and f(L, I.get(key), dn, c) is not False: done.append(name)
        except Exception as e: print('ideas1231 %s: %r' % (name, e))
    try:
        g = G.get('blist') or G.get('cvdd')
        if I.get('wkbuy') and g and 'wkbuy' not in X:
            i = next((n for n, c in enumerate(g['charts']) if c['k'] in ('blist', 'cvdd')), -1); g['charts'].insert(i + 1, wkbuy(I['wkbuy'], dn)); done.append('wkbuy')
    except Exception as e: print('ideas1231 wkbuy: %r' % e)
    return done


# ── 新卡：每週買一次的人，現在有多少筆在賠 ──
def wkbuy(x, dn):
    s, b, s1, b1 = x['r90'], x['b90'], x['r365'], x['b365']; y = x['y21']; pk, pv = x['peak'], x['prev']; nseg = len(x['segs']); on = x['on']
    old = [e for e in x['segs'] if e['r365'] is not None]
    mk = [dict(d=dn(pk[1]), v=pk[0], col='up', up=1, zh='%s %.0f%%' % (YM(pk[1]), pk[0]), en='%s %.0f%%' % (pk[1][:7], pk[0]))] + ([dict(d=dn(pv[1]), v=pv[0], col='up', up=1, zh='%s %.0f%%' % (YM(pv[1]), pv[0]), en='%s %.0f%%' % (pv[1][:7], pv[0]))] if pv[1] != pk[1] else [])
    rec = x['v'] > pv[0]
    items = [('現在', 'Now', '%.0f%%' % x['v'], '%.0f%%' % x['v'], 'neu',
              '過去四年每週買一次、每次一樣多錢，%d 筆裡有 %.0f%% 現在是賠的；平均成本 %s，收盤比它%s %s。%s' % (x['win'], x['v'], U(x['cost']), '低' if x['gap'] < 0 else '高', S1(abs(x['gap'])).lstrip('+'),
               '2015 到 2025 年最高只到 %.0f%%（%s），現在比那時都高。' % (pv[0], YM(pv[1])) if rec else '最高到過 %.0f%%（%s）。' % (pk[0], YM(pk[1]))),
              'Of %d equal weekly buys over the past four years, %.0f%% are now at a loss; their average cost is %s and the close sits %s %s it. %s' % (x['win'], x['v'], U(x['cost']), S1(abs(x['gap'])).lstrip('+'), 'below' if x['gap'] < 0 else 'above',
               'From 2015 to 2025 the highest was %.0f%% (%s), so today is above all of that.' % (pv[0], pv[1][:7]) if rec else 'The record is %.0f%% (%s).' % (pk[0], pk[1][:7])))]
    if s and b: items.append(('超過 %d%% 之後' % x['line'], 'After readings above %d%%' % x['line'], '90 天 %d%% 上漲' % s['up'], '%d%% up at 90 days' % s['up'], 'neu',
              '連這次 %d 段在 %d%% 以上的日子，走完的 90 天後 %d%% 上漲（任何一天是 %d%%），一年後 %d%%（任何一天是 %d%%）；最差的一次 90 天後是 %s。日子都擠在這幾段裡，樣本少。' % (nseg, x['line'], s['up'], b['up'], s1['up'], b1['up'], S0(s['lo'])),
              'Across %d stretches above %d%% (this one included), price was higher 90 days later %d%% of the time (any day: %d%%) and a year later %d%% (any day: %d%%); the worst 90 days was %s. The days cluster in those few stretches, so the sample is small.' % (nseg, x['line'], s['up'], b['up'], s1['up'], b1['up'], S0(s['lo']))))
    items.append(('從 2021 年開始買', 'Buying since 2021', '%d%% 在賠' % y['sh'], '%d%% at a loss' % y['sh'], 'neu',
              '2021 年 1 月起每週日買一次，%d 筆裡 %d%% 在賠，平均成本 %s；起算點不同，答案差很多，所以圖上固定只看近四年。' % (y['n'], y['sh'], U(y['cost'])),
              'Buying every Sunday since January 2021 gives %d buys, %d%% at a loss, at an average of %s. The answer depends heavily on the start date, so the chart always uses the last four years.' % (y['n'], y['sh'], U(y['cost']))))
    return dict(k='wkbuy', zh='每週買一次：近四年有多少筆在賠', en='Weekly buys: share of the last four years at a loss', hz='近四年每週買進，現在賠錢的比例', he='Weekly buys of the past four years now at a loss', f='p1', p=1, rng=0, hero=0, rows=x['rows'],
      ser=[ser(2, zh='賠錢的比例', en='Share at a loss', col='up', fill=1, w=1.5)], top=[dict(c=3, zh='每週買的平均成本', en='Average cost of the weekly buys', col='c4')], refs=[dict(v=x['line'], col='k2', zh='%d%%' % x['line'], en='%d%%' % x['line'])], marks=mk,
      src='Kraken · CoinMetrics', srce='Kraken · CoinMetrics',
      say=own(items, '近四年每週買一次，現在 %.0f%% 的買進在賠，平均成本 %s。' % (x['v'], U(x['cost'])), 'Of weekly buys over the past four years, %.0f%% are at a loss; average cost %s.' % (x['v'], U(x['cost']))),
      dz='這是什麼：假設過去四年每週買一次、每次花一樣多錢，看這 %d 筆裡有多少筆的買價比現在的收盤高。怎麼看：下格越高，代表最近四年不管什麼時候買，多半都在賠，也就是價格相對近四年很低；上格的線是這些買進的平均成本。'
         '要保留的地方：超過 %d%% 的日子只有 %d 段，都在大跌之後；這個比例可以在高處停好幾個月，中間還可能再跌。這是價格位置，不是建議這樣買。' % (x['win'], x['line'], nseg),
      de='What it is: suppose you had bought the same dollar amount once a week for the past four years; this shows how many of those %d buys were made above today\'s close. How to read it: the higher the lower panel, the more of the past four years was a worse entry than now, meaning price is low against that period. The line in the top panel is the average cost of those buys. '
         'Caveats: readings above %d%% come from only %d stretches, all after large falls; it can stay high for months and price can fall further meanwhile. It describes where price is, not a plan to follow.' % (x['win'], x['line'], nseg))


# ── sthgap：短期比長期持有者的成本高多少 ──
def _costgap(L, x, dn, c):
    cy = x['cycles']; now = cy[-1]; past = cy[:-1]; hit = [y for y in past if y['neg']]; d = x.get('d30')
    lo = min(y['neg']['day'] for y in hit); hi = max(y['neg']['day'] for y in hit)
    _modes(c, '成本帶', 'Cost bands').append(dict(mz='和長期持有者比', me='Against long-term holders', hz='短期持有者成本比長期持有者高多少', he='Short-term holder cost above long-term holder cost', hs=dict(v=now['v'], f='pct1'),
      src='Bitview · ' + MD(x['date']), srce='Bitview · ' + x['date'],
      xy=dict(xk='days', f='pct1', z0=['高點', 'Peak', 'peak'], series=_cyc([dict(y, rows=[r for r in y['rows'] if r[1] <= 220]) for y in cy]), ref=dict(v=0, col='k2', zh='兩邊成本一樣', en='Equal cost'),
              vl=[dict(x=now['day'], col='k2', zh='今天', en='Today')], marks=[dict(x=y['neg']['day'], y=0, col=CG[i + 5 - len(cy)], zh='', en='') for i, y in enumerate(cy) if y['neg']], leg=[['k2', '圓圈：那一輪第一次翻到 0 以下', 'Circle: first drop below zero in that cycle', 'ring']]),
      say=own([('現在', 'Now', S1(now['v']), S1(now['v']), 'neu',
                '短期持有者平均成本 %s，長期持有者 %s，差 %s。%s' % (U(x['sth']), U(x['lth']), U(x['usd']), '30 天來短期那條%s %s，長期那條%s %s。' % ('降' if d[0] < 0 else '升', U(abs(d[0])), '降' if d[1] < 0 else '升', U(abs(d[1]))) if d else ''),
                'Short-term holders\' average cost is %s against %s for long-term holders, a gap of %s.%s' % (U(x['sth']), U(x['lth']), U(x['usd']), ' Over 30 days the first moved %s and the second %s.' % (D1(d[0]), D1(d[1])) if d else '')),
               ('過去什麼時候翻負', 'When it turned negative', '第 %d–%d 天' % (lo, hi), 'day %d–%d' % (lo, hi), 'neu',
                '過去 %d 輪都翻到 0 以下，在高點之後第 %s 天；那幾次都在最低收盤附近到之後幾個月，是落後的確認，不是提前的訊號。' % (len(hit), '、'.join(str(y['neg']['day']) for y in hit)),
                'It fell below zero in all %d past cycles, on day %s after the peak, somewhere from around the low to a few months after it: a late confirmation, not an early sign.' % (len(hit), ', '.join(str(y['neg']['day']) for y in hit)))],
              '短期持有者的成本比長期持有者高 %s；過去熊市末段這個差都縮到 0 以下。' % S1(now['v']).lstrip('+') if now['v'] > 0 else '短期持有者的成本已經比長期持有者低 %s。' % S1(-now['v']).lstrip('+'),
              'Short-term holders\' cost is %s above long-term holders\'; late in past bear markets the gap closed to below zero.' % S1(now['v']).lstrip('+') if now['v'] > 0 else 'Short-term holders\' cost is now %s below long-term holders\'.' % S1(-now['v']).lstrip('+')),
      dz='這是什麼：短期持有者（155 天內買的）平均成本除以長期持有者平均成本，減 1；每一輪對齊價格高點那天。怎麼看：高處代表最近買的人成本比老手高很多；熊市裡高價買的幣慢慢變成長期持有，低價換手又把短期成本拉低，兩邊就靠近，翻到 0 以下代表最近買的人反而買得更便宜。'
         '要保留的地方：只有四輪；交易所換錢包已經扣掉。2011 年早期超過 220% 的部分沒畫。只作讀值。',
      de='What it is: short-term holders\' average cost (bought within 155 days) divided by long-term holders\', minus 1, aligned at each cycle\'s peak. How to read it: high means recent buyers paid far more than veterans. In a bear market coins bought high age into the long-term group while cheap turnover pulls the short-term cost down, so the two converge; below zero means recent buyers paid less. '
         'Caveats: four past cycles only; exchange wallet moves are taken out. Values above 220% in 2011 are not drawn. A reading only.'))


def _sthz(L, x, dn, c):
    a, o = x['lo'], x['old']; near = x['v'] <= -1.5
    _item(c, ('MVRV 的 Z 分數（四年）', 'MVRV Z-score (4-year)', '%.2f' % x['v'] if x['v'] >= 0 else '−%.2f' % -x['v'], ('%.2f' % x['v']).replace('-', '−'), 'neu',
      '收盤 ÷ 短期持有者成本，和自己近四年比，現在是 %s 個標準差；%s 到過 %s，是 2015 年以來最低（2015 到 2025 年最低 %s，%s）。過去跌破 −1.5 之後，漲的比例沒有比平常高。' % (('%.2f' % x['v']).replace('-', '−'), YMD(a[0]), ('%.2f' % a[1]).replace('-', '−'), ('%.2f' % o[1]).replace('-', '−'), YM(o[0])),
      'Close ÷ short-term holder cost sits %s standard deviations from its own four-year average; it reached %s on %s, the lowest since 2015 (2015 to 2025: %s in %s). After past drops below −1.5, price rose no more often than usual.' % (('%.2f' % x['v']).replace('-', '−'), ('%.2f' % a[1]).replace('-', '−'), a[0], ('%.2f' % o[1]).replace('-', '−'), o[0][:7])), 1 if not near else 0, 4)


# ── rloss：高點以來累計的已實現虧損 ÷ 高點市值 ──
def _cumloss(L, x, dn, c):
    cy = x['cycles']; now = cy[-1]; past = cy[:-1]; rg = '%.1f%%–%.1f%%' % (min(y['low_v'] for y in past), max(y['low_v'] for y in past)); ex = now['raw'] - now['usd']   # 第一則的最後一句會放成大字，結論寫在最後（_ethbtc、_depth 也是）
    lo, hi = min(y['low_v'] for y in past), max(y['low_v'] for y in past); w = 0 if now['v'] < lo else 2 if now['v'] > hi else 1
    end = ('比過去%s輪走到最低點時都少' % '零一二三四五六七八'[len(past)], '落在過去走到最低點時的範圍裡', '已經超過過去每一輪走到最低點時')[w]; ende = ('That is less than any past cycle had reached by its low.', 'That is within the range past cycles had reached by their lows.', 'That is more than any past cycle had reached by its low.')[w]
    _modes(c, '每日', 'Daily').append(dict(mz='高點以來累計', me='Cumulative since the peak', hz='高點以來的已實現虧損，佔高點市值', he='Realized loss since the peak, as a share of peak market cap', hs=dict(v=now['v'], f='p1'), src='Bitview · ' + MD(x['date']), srce='Bitview · ' + x['date'],
      xy=dict(xk='days', f='p1', z0=['高點', 'Peak', 'peak'], series=_cyc(cy), vl=[dict(x=now['day'], col='k2', zh='今天', en='Today')],
              marks=[dict(x=y['low_day'], y=y['low_v'], col=CG[i + 5 - len(cy)], zh='', en='') for i, y in enumerate(cy)], leg=[['k2', '圓圈：那一輪最低收盤那天', 'Circle: the day of that cycle\'s lowest close', 'ring']]),
      say=own([('這一輪', 'This cycle', '%.1f%%' % now['v'], '%.1f%%' % now['v'], 'neu',
                '%s 高點以來 %d 天，累計賣出虧掉 %s%s，等於高點市值的 %.1f%%。%s。' % (YM(now['top']), now['day'], YI(now['usd']), '（已扣掉疑似搬錢包的 %s）' % YI(ex) if ex >= 1 else '', now['v'], end),
                'In %d days since the %s peak, sellers have realized $%.0fB of losses%s, %.1f%% of the peak market cap. %s' % (now['day'], now['top'][:7], now['usd'], ' (suspected wallet moves of $%.0fB taken out)' % ex if ex >= 1 else '', now['v'], ende)),
               ('過去到最低點時', 'At past cycle lows', rg, rg, 'neu',
                '過去 %d 輪走到最低收盤那天，累計是 %s；這一輪到 %s 的最低收盤（目前）是 %.1f%%。美元金額是 %s，上一輪 %s；除以市值才能跨輪比。' % (len(past), '、'.join('%.1f%%' % y['low_v'] for y in past), MD(now['low']), now['low_v'], YI(now['low_usd']), YI(past[-1]['low_usd'])),
                'By the day of the lowest close, the past %d cycles had reached %s; this one was at %.1f%% on %s, its lowest close so far. In dollars that is $%.0fB against $%.0fB last time; only the share of market cap compares across cycles.' % (len(past), ', '.join('%.1f%%' % y['low_v'] for y in past), now['low_v'], now['low'], now['low_usd'], past[-1]['low_usd']))],
              '這一輪累計的已實現虧損是高點市值的 %.1f%%；過去四輪到最低點時是 %s。' % (now['v'], rg), 'Realized losses since the peak add up to %.1f%% of peak market cap; past cycles had reached %s by their lows.' % (now['v'], rg)),
      dz='這是什麼：從每一輪最高收盤那天起，把每天的已實現虧損加起來，除以那天的市值。怎麼看：每條線是一輪，越高代表賠錢賣掉的規模越大；圓圈是那一輪最低收盤那天的位置。除以市值才能跨輪比，不然美元金額一定是最近這輪最大。'
         '要保留的地方：只有四輪，數字接近可能是巧合，沒到過去的範圍不等於一定還要再跌；疑似搬錢包的日子只算扣掉之後的部分。只作讀值。',
      de='What it is: daily realized losses added up from the day of each cycle\'s highest close, divided by market cap on that day. How to read it: each line is a cycle; higher means more value was sold at a loss; circles mark each cycle\'s lowest close. Dividing by market cap is what makes cycles comparable, since the latest one is always largest in dollars. '
         'Caveats: only four past cycles, whose similar totals may be coincidence; being below that range does not mean price must fall further. Days with suspected wallet moves count only the remainder. A reading only.'))


# ── etf：每年從頭累計 ──
def _etfyear(L, x, dn, c):
    ys = x['years']; cur = ys[-1]; col = {0: 'c3', 1: 'c4', 2: 'c5'}; n = len(ys)
    sers = [dict(zh='%s 年' % y['y'], en=y['y'], col=col.get(n - 1 - i, 'k2'), w=2.4 if i == n - 1 else 1.4, op=1 if i == n - 1 else .85, rows=y['rows']) for i, y in enumerate(ys)]
    p = x.get('part'); tot = sum(y['v'] for y in ys); b = x['best']
    if p: _item(c, ('%s 還沒報齊' % MD(p['d']), '%s is incomplete' % p['d'], '%d / %d 檔' % (p['n'], x['nf']), '%d of %d' % (p['n'], x['nf']), 'neu',
        '%s 目前只有 %d 檔回報（合計 %s 百萬美元），還沒等到最大的 IBIT；這張圖要等 IBIT 出來才收那一天，免得把沒報完的數字當成當天結果。' % (MD(p['d']), p['n'], ('%+.0f' % p['usd']).replace('-', '−')),
        'Only %d funds have reported for %s (%sM so far) and the largest, IBIT, is still missing; the chart waits for IBIT rather than show a partial total.' % (p['n'], p['d'], D1(p['usd']))), 1, 4)
    _modes(c, '每天（美元）', 'Daily (USD)').append(dict(mz='每年累計', me='By year', hz='%s 年到現在的淨流量' % cur['y'], he='Net flow in %s so far' % cur['y'], hs=dict(v=cur['v'], f='usdB'), src='CoinMarketCap · ' + MD(x['date']), srce='CoinMarketCap · ' + x['date'],
      xy=dict(xk='days', f='usdB', z0=['1/1', '1 Jan', '1 Jan'], series=sers, ref=dict(v=0, col='k2', zh='', en='')),
      say=own([('%s 年' % cur['y'], cur['y'], YS(cur['v']), BS(cur['v']), 'up' if cur['v'] > 0 else 'down',
                '%s。成立以來合計 %s。' % ('，'.join('%s 年%s %s' % (y['y'], '淨流入' if y['v'] > 0 else '淨流出', YI(abs(y['v']))) for y in ys), YS(tot)), '%s. Since launch: %s.' % ('; '.join('%s: %s' % (y['y'], BS(y['v'])) for y in ys), BS(tot))),
               ('單日最大流入', 'Largest single day', YS(b[1]), BS(b[1], 2), 'neu', '%s，淨流入 %s。' % (YMD(b[0]), YI(b[1])), '%s, %s.' % (b[0], BS(b[1], 2)))],
              '美國現貨 ETF %s 年到現在淨%s %s，前一年是 %s。' % (cur['y'], '流入' if cur['v'] > 0 else '流出', YI(abs(cur['v'])), YS(ys[-2]['v'])), 'US spot ETFs have net %s %s in %s so far, against %s the year before.' % ('taken in' if cur['v'] > 0 else 'lost', BS(abs(cur['v'])).lstrip('+'), cur['y'], BS(ys[-2]['v']))),
      dz='這是什麼：美國現貨 ETF 每天的淨流量，每年 1 月 1 日從 0 重新累計。怎麼看：線往上是錢在進、往下是在出，不同年份同一天可以直接比。要保留的地方：2024 年從 1 月 11 日上市才開始，含 GBTC 轉換後的流出；美元金額會跟著價格變大變小。只作讀值。',
      de='What it is: daily net flow into US spot ETFs, restarted from zero each 1 January. How to read it: rising means money coming in, falling means leaving; the same day can be compared across years. Caveats: 2024 starts on 11 January at launch and includes GBTC\'s outflows after conversion; dollar amounts scale with price. A reading only.'))


def _etffund(L, x, dn, c):
    fu = x['funds'][:8]; m = max(f['held'] for f in fu); lo, hi = min(f['cost'] for f in fu), max(f['cost'] for f in fu); below = sum(f['gap'] < 0 for f in fu); nm = lambda k: '灰度迷你 BTC' if k == 'BTC' else k; ne = lambda k: 'Grayscale Mini (BTC)' if k == 'BTC' else k
    rows = [row(nm(f['k']), ne(f['k']), f['cost'], f='usd0', bar=round(f['held'] / m * 100, 1), bc='ink', col='up' if f['gap'] > 0 else 'dn', nz='收盤比它%s %s · 流量推算持有 %s顆' % ('高' if f['gap'] > 0 else '低', S1(abs(f['gap'])).lstrip('+'), WAN(f['held'])),
                ne='Close is %s %s · about %s BTC held, from flows' % (S1(abs(f['gap'])).lstrip('+'), 'above' if f['gap'] > 0 else 'below', KB(f['held']))) for f in fu]
    _modes(c, '合計', 'All funds').append(dict(mz='各檔成本', me='By fund', hz='IBIT 買家的平均成本（推算）', he='Average cost of IBIT buyers (estimated)', hs=dict(v=next(f['cost'] for f in x['funds'] if f['k'] == 'IBIT'), f='usd0'), list=dict(rows=rows), src='CoinMarketCap · ' + MD(x['date']), srce='CoinMarketCap · ' + x['date'],
      say=own([('各檔比較', 'Across funds', '%s–%s' % (U(lo), format(hi, ',')), '%s–%s' % (U(lo), format(hi, ',')), 'neu',
                '最大的 %d 檔%s買家平均%s在賠。成本差在什麼時候吸到錢：高點附近流入多的，成本就高。GBTC 轉換前就持有約 62 萬顆，算不出來，不列。' % (len(fu), '，' if below == len(fu) else '裡有 %d 檔的' % below, '都' if below == len(fu) else ''),
                'Buyers of %d of the %d largest funds are at a loss on average. The gap comes from when money arrived: more inflow near the top means a higher cost. GBTC held about 620K BTC before converting, so its cost cannot be derived and it is left out.' % (below, len(fu)))],
              '各檔 ETF 買家的平均成本在 %s–%s 之間，收盤 %s，%d 檔裡 %d 檔在賠。' % (U(lo), format(hi, ','), U(x['px']), len(fu), below), 'Average costs by fund range from %s to %s against a close of %s; %d of %d are at a loss.' % (U(lo), format(hi, ','), U(x['px']), below, len(fu))),
      dz='這是什麼：和「合計」同一種算法，每一檔分開算：每天淨流入照當天收盤買進，流出照當時的平均成本移出。怎麼看：橫條是推算的持有量，數字是平均成本，紅色代表收盤比成本低。要保留的地方：這是用流量和收盤推算的，不是發行商公布的成本；持有量也會和公布的有小差距。只作讀值。',
      de='What it is: the same method as All funds, done fund by fund: inflows bought at that day\'s close, outflows removed at the running average cost. How to read it: bars show estimated holdings, figures show average cost, red means the close is below it. Caveats: estimated from flows and closes, not published by issuers; holdings differ slightly from the official figures. A reading only.'))


# ── fedx：買的是短債還是長債 ──
def _fedten(L, x, dn, c):
    a, b, a1, b1 = x['r180'], x['b180'], x['r365'], x['b365']; ln = x['notes'] + x['mbs']; on = x['on']; h = x['hold']; ns = len(x['segs'])
    c['modes'].append(dict(mz='買的是哪種債', me='What it buys', hz='短債持有量一年增減', he='Bills held, 1-year change', hs=dict(v=x['bills'], f='usdB'), f='usdB', p=1, rng=0, hero=0, rows=x['rows'],
      ser=[ser(2, zh='短債（一年內到期）', en='Bills (under a year)', col='c4', w=2), ser(3, zh='中長債', en='Notes and bonds', col='c5', w=1.5), ser(4, zh='房貸債券', en='Mortgage bonds', col='k2', w=1.3)], refs=[dict(v=0, col='k2', solid=1)],
      spans=[dict(a=dn(s[0]), b=dn(s[1]), col='c4', op=.12) for s in x['segs']], leg=[['c4', '塗色：短債增加、但中長債加房貸債券沒增加', 'Shaded: bills up while longer debt is not', 'box']], src='FRED（H.4.1）· ' + MD(x['date']), srce='FRED (H.4.1) · ' + x['date'],
      say=own([('一年增減', '1-year change', '短債 %s' % YS(x['bills']), 'Bills %s' % BS(x['bills'], 0), 'neu',
                '短債 %s，中長債 %s，房貸債券 %s。買短債是把銀行準備金補回來，不會壓低長天期利率，和 2020 年那種大買長債不一樣。' % (YS(x['bills']), YS(x['notes']), YS(x['mbs'])),
                'Bills %s, notes and bonds %s, mortgage bonds %s. Buying bills tops up bank reserves without pushing long rates down, unlike the 2020 purchases of long debt.' % (BS(x['bills'], 0), BS(x['notes'], 0), BS(x['mbs'], 0))),
               ('只增加短債的時候', 'When only bills grow', '一年後 %d%% 上漲' % a1['up'], '%d%% up a year later' % a1['up'], 'neu',
                '過去這種時候，BTC 180 天後 %d%% 上漲（任何一週 %d%%），一年後 %d%%（任何一週 %d%%）。連這次只有 %d 段，前兩段（2018 年底、2019–2020 年初）剛好都碰到大跌，樣本太少，不拿來給方向。' % (a['up'], b['up'], a1['up'], b1['up'], ns),
                'In past weeks like this, BTC was higher 180 days later %d%% of the time (any week: %d%%) and a year later %d%% (any week: %d%%). There are only %d stretches including this one, and the first two (late 2018, 2019 to early 2020) ran into sharp falls, so no direction is drawn from it.' % (a['up'], b['up'], a1['up'], b1['up'], ns))],
              '聯準會這一年增加的主要是短債（%s），中長債加房貸債券合計 %s。' % (YS(x['bills']), YS(ln)) if on else '聯準會短債一年 %s，中長債加房貸債券合計 %s。' % (YS(x['bills']), YS(ln)),
              'What the Fed added over the year is mostly bills (%s); longer debt and mortgage bonds together changed %s.' % (BS(x['bills'], 0), BS(ln, 0)) if on else 'Bills changed %s over the year; longer debt and mortgage bonds together %s.' % (BS(x['bills'], 0), BS(ln, 0))),
      dz='這是什麼：聯準會持有的三種債券，各自和一年前比增減多少（現在持有短債 %s、中長債 %s、房貸債券 %s）。怎麼看：同樣是資產變多，買短債主要是維持銀行體系的現金，買中長債和房貸債券才會直接壓低長天期利率。要保留的地方：財政部也會調整發多少短債，光看聯準會買什麼不是全貌；過去的段數很少。只作讀值。' % tuple(YI(v) for v in h),
      de='What it is: the three kinds of debt the Fed holds, each against a year earlier (now $%dB of bills, $%dB of notes and bonds, $%dB of mortgage bonds). How to read it: the balance sheet can grow in different ways. Buying bills mainly keeps cash in the banking system; buying longer debt and mortgage bonds pushes long rates down directly. Caveats: the Treasury also chooses how many bills to issue, so this is not the whole picture; past stretches are few. A reading only.' % tuple(h)))


# ── tiercost：跌破最低那層之後多久、多深 ──
def _tier(L, x, dn, c):
    ep = x['eps']; past = [e for e in ep if not e['now']]; now = next((e for e in ep if e['now']), None); cols = ['c5', 'c4', 'ink', 'k2']; big = [e for e in past if e['days'] >= 60]
    sers = [dict(zh='%s 起' % YM(e['a']), en='from ' + e['a'][:7], col=cols[i % 4], w=1.4, op=.85, rows=e['rows']) for i, e in enumerate(past)] + ([dict(zh='%s 起（這次）' % YM(now['a']), en='from %s (now)' % now['a'][:7], col='c3', w=2.4, op=1, rows=now['rows'])] if now else [])
    _modes(c, '三層成本', 'Three tiers').append(dict(mz='跌破之後', me='After breaking below', hz='收盤離三層大戶平均成本', he='Close against the three-tier average cost', hs=dict(v=x['v'], f='pct1'), src='Bitview · ' + MD(x['date']), srce='Bitview · ' + x['date'],
      xy=dict(xk='days', f='pct1', z0=['跌破', 'Break', 'break'], series=sers, ref=dict(v=0, col='k2', zh='三層的平均成本', en='Average cost of the three tiers')),
      say=own([('這次' if now else '現在', 'This time' if now else 'Now', S1(x['v']), S1(x['v']), 'neu',
                ('%s 跌破成本最低的那一層（現在 %s），到 %s 共 %d 天，最深比三層平均低 %s（%s）；最新收盤%s那一層。' % (YMD(now['a']), U(x['low']), MD(now['b']), now['days'], S1(-now['deep']).lstrip('+'), MD(now['deep_d']), '還在' if x['under'] else '已經回到') if now else '收盤在三層裡成本最低的那一層（%s）%s。' % (U(x['low']), '下面' if x['under'] else '上面')),
                ('Price broke below the cheapest tier (now %s) on %s and stayed there %d days to %s, at worst %s under the three-tier average (%s); the latest close is %s it.' % (U(x['low']), now['a'], now['days'], now['b'], S1(-now['deep']).lstrip('+'), now['deep_d'], 'still below' if x['under'] else 'back above') if now else 'The close is %s the cheapest of the three tiers (%s).' % ('below' if x['under'] else 'above', U(x['low'])))),
               ('過去幾次', 'Past cases', '%s 天' % '、'.join(str(e['days']) for e in past), '%s days' % ', '.join(str(e['days']) for e in past), 'neu',
                '%s。長的那兩次都待了四個月以上才回去，中間還會再探低。' % '；'.join('%s 起 %d 天、最深 %s' % (YM(e['a']), e['days'], S0(e['deep'])) for e in past) if len(big) >= 2 else '；'.join('%s 起 %d 天、最深 %s' % (YM(e['a']), e['days'], S0(e['deep'])) for e in past) + '。',
                '%s.' % '; '.join('from %s: %d days, %s at worst' % (e['a'][:7], e['days'], S0(e['deep'])) for e in past) + (' The two long ones lasted over four months, with further lows along the way.' if len(big) >= 2 else ''))],
              '2017 年以來收盤跌破三層大戶成本有 %d 次；%s' % (len(ep), '這次從 %s 起 %d 天。' % (MD(now['a']), now['days']) if now else '現在不在下面。'), 'Price has closed below all three tiers %d times since 2017; %s' % (len(ep), 'this one began on %s and has run %d days.' % (now['a'], now['days']) if now else 'it is not there now.')),
      dz='這是什麼：收盤跌破三層大戶裡成本最低的那一層之後，離三層平均成本有多遠，每一次對齊跌破那天，畫到回去之後 60 天。怎麼看：線在 0 以下越深，代表這些大戶平均賠得越多。中間站回來 21 天以內又跌破，算同一次。要保留的地方：2017 年以來次數很少，不能拿來推這次會待多久。只作讀值。',
      de='What it is: how far the close sits from the average cost of the three tiers after falling below the cheapest of them, aligned at the day of the break and drawn until 60 days after recovery. How to read it: further below zero means these holders are deeper underwater on average. Gaps of up to 21 days back above count as the same case. Caveats: very few cases since 2017, so they do not say how long this one lasts. A reading only.'))


# ── oieth：ETH／BTC、BTC 市值占比（研究庫） ──
def _ethbtc(L, x, dn, c):
    a, b = x['up90'], x['dn90']; cx = x['cx'][-1]; up = x['above']; lead = (x['eth30'] or 0) > (x['btc30'] or 0); g = abs(x['wk'][1] / x['ma'] - 1) * 100; gs = S1(g).lstrip('+')
    end = '只%s長期均線 %s，下週就可能換邊' % ('高於' if up else '低於', gs) if g < 3 else 'ETH 比長期平均%s，差 %s' % ('強' if up else '弱', gs)
    ende = 'Only %s %s its long-run average, so it can flip next week.' % (gs, 'above' if up else 'below') if g < 3 else 'ETH is %s than its long-run average by %s.' % ('stronger' if up else 'weaker', gs)
    _modes(c, '未平倉占比', 'Share of open interest').append(dict(mz='ETH／BTC', me='ETH/BTC', hz='1 顆 ETH 換多少 BTC', he='BTC per ETH', hs=dict(v=x['v'], f='n5'), f='n5', p=1, rng=0, hero=0, rows=x['rows'], src='Kraken（週線）· ' + MD(x['date']), srce='Kraken (weekly) · ' + x['date'],
      ser=[ser(2, zh='ETH／BTC', en='ETH/BTC', col='c4', w=1.7), ser(3, zh='128 週均線', en='128-week average', col='c5', w=1.4)],
      say=own([('離 128 週均線', 'Against the 128-week average', '在%s' % ('上面' if up else '下面'), 'Above' if up else 'Below', 'neu',
                '最近走完的一週 %.5f，128 週均線 %.5f，%s 那週%s。%s。' % (x['wk'][1], x['ma'], YMD(cx['d']), '站上' if cx['up'] else '跌破', end),
                'The last full week closed at %.5f against a 128-week average of %.5f; it moved %s in the week of %s. %s' % (x['wk'][1], x['ma'], 'above' if cx['up'] else 'below', cx['d'], ende)),
               ('對 BTC 的意思', 'What it says about BTC', '沒有幫助', 'Not much', 'neu',
                'ETH 比較強的時候，BTC 90 天後 %d%% 上漲；比較弱的時候 %d%%。差別主要來自 2020–2023 那一段，看不出領先關係。' % (a['up'], b['up']), 'With ETH/BTC above the line, BTC was higher 90 days later %d%% of the time; below it, %d%%. Most of that comes from one stretch in 2020–2023; there is no lead to speak of.' % (a['up'], b['up']))]
              + ([('近 30 天', 'Last 30 days', 'BTC %s · ETH %s' % (S0(x['btc30']), S0(x['eth30'])), 'BTC %s · ETH %s' % (S0(x['btc30']), S0(x['eth30'])), 'neu', 'ETH %s BTC。' % ('跌得比較少或漲得比較多，贏過' if lead else '輸給'), 'ETH did %s than BTC.' % ('better' if lead else 'worse'))] if x.get('eth30') is not None and x.get('btc30') is not None else []),
              'ETH／BTC %.5f，在 128 週均線%s；對 BTC 接下來的漲跌沒有參考價值。' % (x['v'], '上面' if up else '下面'), 'ETH/BTC is %.5f, %s its 128-week average; it has said little about where BTC goes next.' % (x['v'], 'above' if up else 'below')),
      dz='這是什麼：1 顆 ETH 可以換多少 BTC，和它自己 128 週（約兩年半）的平均。怎麼看：往上是 ETH 比 BTC 強，往下是比較弱。要保留的地方：128 週是別人常用的長度，沒有特別道理；資料從 Kraken 2017 年起的週線。只作讀值。',
      de='What it is: how much BTC one ETH buys, with its own 128-week average (about two and a half years). How to read it: rising means ETH is stronger than BTC. Caveats: 128 weeks is a popular length with no special reason behind it; weekly data from Kraken since 2017. A reading only.'))


def _dom(L, x, dn, c):
    d = x['dom']; lz = '、'.join('%s %.1f%%' % (YM(a), v) for a, v in d['lows']); le = ', '.join('%s %.1f%%' % (a[:7], v) for a, v in d['lows']); ch = d['v'] - d['d30']
    c['modes'].append(dict(mz='BTC 市值占比', me='BTC dominance', hz='BTC 佔全部加密貨幣市值', he='BTC share of total crypto market cap', hs=dict(v=d['v'], f='p1'), f='p1', p=1, rng=0, hero=0, rows=d['rows'], ser=[ser(2, zh='BTC 市值占比', en='BTC dominance', col='c4', w=1.7)],
      marks=[dict(d=dn(a), v=v, col='c5', up=1, zh='%s 熊底 %.0f%%' % (Y(a), v), en='%s low %.0f%%' % (Y(a), v)) for a, v in d['lows']], src='CoinMarketCap · ' + MD(d['date']), srce='CoinMarketCap · ' + d['date'],
      say=own([('現在', 'Now', '%.1f%%' % d['v'], '%.1f%%' % d['v'], 'neu', '30 天前 %.1f%%。%s' % (d['d30'], '大跌時占比下降，代表這個月其他幣跌得比 BTC 少。' if ch < -1 else '這個月 BTC 比其他幣強。' if ch > 1 else '這個月變化不大。'), '%.1f%% 30 days ago. %s' % (d['d30'], 'It fell, so other coins held up better than BTC this month.' if ch < -1 else 'BTC beat the rest this month.' if ch > 1 else 'Little changed this month.')),
               ('過去熊市最低那天', 'At past bear-market lows', '、'.join('%.0f%%' % v for _, v in d['lows']), ', '.join('%.0f%%' % v for _, v in d['lows']), 'neu', '%s。每次都不一樣，占比高低不能拿來判斷見底。' % lz, '%s. Different every time, so the level does not mark a bottom.' % le)],
              'BTC 佔全部加密貨幣市值 %.1f%%；過去三次熊市最低那天是 %s，沒有固定的位置。' % (d['v'], '、'.join('%.0f%%' % v for _, v in d['lows'])), 'BTC is %.1f%% of total crypto market cap; at the last three bear lows it was %s, no fixed level.' % (d['v'], ', '.join('%.0f%%' % v for _, v in d['lows']))),
      dz='這是什麼：BTC 市值除以全部加密貨幣（含穩定幣）的市值。怎麼看：往上是錢往 BTC 集中，往下是流向其他幣或穩定幣。要保留的地方：早年其他幣很少，占比本來就高；穩定幣變多也會把占比壓低，和 BTC 強弱無關。只作讀值。',
      de='What it is: BTC market cap divided by the market cap of all crypto, stablecoins included. How to read it: rising means money concentrating in BTC, falling means moving to other coins or stablecoins. Caveats: it was high in early years simply because few others existed, and growing stablecoins push it down regardless of BTC\'s strength. A reading only.'))


# ── txu：扣掉符文 ──
def _runes(L, x, dn, c):
    t, o = x['top'], x['otop']; y = x.get('oth7y'); ch = (x['oth7'] / y - 1) * 100 if y else None
    c['modes'].append(dict(mz='扣掉符文', me='Without Runes', hz='7 日平均每天筆數，不含符文', he='Daily transactions excluding Runes, 7-day average', hs=dict(v=x['oth7'], f='n0'), f='n0', p=1, rng=0, hero=1, rows=x['rows'], src='Bitview · ' + MD(x['date']), srce='Bitview · ' + x['date'],
      ser=[ser(2, zh='全部', en='All', col='k2', w=1.3), ser(3, zh='不含符文', en='Excluding Runes', col='c4', w=2), ser(4, zh='符文', en='Runes', col='c5', w=1.2, op=.85)],
      say=own([('符文佔多少', 'Share from Runes', '%d%%' % x['sh'], '%d%%' % x['sh'], 'neu', '%s 全網 %s筆交易，%s筆是符文（在 BTC 鏈上發代幣的一種做法），佔 %d%%。單日最多是 %s 的 %s筆，其中 %s筆是符文。' % (MD(x['date']), WAN(x['tx']), WAN(x['ru']), x['sh'], YMD(t[0]), WAN(t[1]), WAN(t[2])),
                '%s transactions on %s, of which %s were Runes (a way of issuing tokens on Bitcoin), %d%%. The busiest day was %s with %s, %s of them Runes.' % (N0(x['tx']), x['date'], N0(x['ru']), x['sh'], t[0], N0(t[1]), N0(t[2]))),
               ('扣掉之後', 'Without them', '每天 %s筆' % WAN(x['oth7']), '%s a day' % N0(x['oth7']), 'neu', '不含符文，7 日平均每天 %s筆%s；總筆數創高不代表用 BTC 付款或轉帳的人變多。' % (WAN(x['oth7']), '，比一年前%s %s' % ('多' if ch > 0 else '少', S0(abs(ch)).lstrip('+')) if ch is not None else ''),
                'Excluding Runes the 7-day average is %s a day%s; record transaction counts do not mean more people are paying or moving BTC.' % (N0(x['oth7']), ', %s %s than a year ago' % (S0(abs(ch)).lstrip('+'), 'more' if ch > 0 else 'fewer') if ch is not None else ''))],
              '交易筆數裡 %d%% 是符文；扣掉之後每天約 %s筆%s。' % (x['sh'], WAN(x['oth7']), '，比一年前%s %s' % ('多' if ch > 0 else '少', S0(abs(ch)).lstrip('+')) if ch is not None else ''), '%d%% of transactions are Runes; without them there are about %s a day.' % (x['sh'], N0(x['oth7']))),
      dz='這是什麼：每天的交易筆數，把符文（Runes）分開算，都是 7 日平均。怎麼看：灰線是全部，粗線是扣掉符文之後。要保留的地方：銘文等其他用途還留在粗線裡，沒有完全等於真的轉帳。只作讀值。',
      de='What it is: daily transactions with Runes counted separately, as 7-day averages. How to read it: grey is everything, the thick line leaves Runes out. Caveats: inscriptions and other uses are still in the thick line, so it is not purely payments. A reading only.'))


# ── stk：BTC 跌最慘的週，其他資產同一週 ──
def _worst(L, x, dn, c):
    NM = dict(ndx=('那斯達克 100', 'Nasdaq 100'), spx=('標普 500', 'S&P 500'), gold=('黃金', 'Gold'), dxy=('美元指數', 'US dollar index'), eth=('ETH', 'ETH')); P2 = lambda v: ('%+.1f%%' % v).replace('-', '−')
    R = [r for r in x['rows'] if r['w'] and r['a']]; g = {r['k']: r for r in R}; q = g['ndx']; go = g.get('gold')
    rows = [row(NM[r['k']][0], NM[r['k']][1], P2(r['w']['med']), ve=P2(r['w']['med']), col='up' if r['w']['med'] > 0 else 'dn', bar=r['w']['down'], bc='k2',
                nz='同一週下跌 %d%%（平常 %d%%）%s%s' % (r['w']['down'], r['a']['down'], '；2020 年以後 %d%%' % r['r']['down'] if r['r'] else '', '；2017 年底起' if r['k'] == 'eth' else ''),
                ne='Down in %d%% of those weeks (usually %d%%)%s%s' % (r['w']['down'], r['a']['down'], '; %d%% since 2020' % r['r']['down'] if r['r'] else '', '; since late 2017' if r['k'] == 'eth' else '')) for r in R]
    _modes(c, '', '').append(dict(mz='BTC 大跌的週', me='BTC\'s worst weeks', hz='那斯達克 100 同一週的中位數', he='Nasdaq 100 in the same week, median', hs=dict(v=q['w']['med'], f='pct1'), list=dict(rows=rows), src='Yahoo Finance · ' + MD(x['date']), srce='Yahoo Finance · ' + x['date'],
      say=own([('美股', 'US stocks', '%d%% 跟著跌' % q['w']['down'], 'Down %d%% of the time' % q['w']['down'], 'neu',
                'BTC 一週跌超過 %.1f%% 的 %d 週裡，那斯達克 100 有 %d%% 也下跌，平常任何一週是 %d%%；2020 年以後變成 %d%%，越來越常一起跌。' % (abs(x['th']), x['n'], q['w']['down'], q['a']['down'], q['r']['down']),
                'In the %d weeks when BTC fell more than %.1f%%, the Nasdaq 100 also fell %d%% of the time, against %d%% in any week; since 2020 it is %d%%, so they fall together more often.' % (x['n'], abs(x['th']), q['w']['down'], q['a']['down'], q['r']['down']))]
              + ([('黃金', 'Gold', '%d%% 跟著跌' % go['w']['down'], 'Down %d%% of the time' % go['w']['down'], 'neu', '黃金同一週的中位數 %s，%d%% 下跌（平常 %d%%），BTC 大跌時黃金沒有固定往上。' % (P2(go['w']['med']), go['w']['down'], go['a']['down']), 'Gold\'s median in those weeks is %s, down %d%% of the time (usually %d%%): it does not reliably rise when BTC falls hard.' % (P2(go['w']['med']), go['w']['down'], go['a']['down']))] if go else [])
              + [('最近一次', 'Most recent', YMD(x['lastw']), x['lastw'], 'neu', '%s 那一週；近一年有 %d 週跌到這個門檻。' % (MD(x['lastw']), x['y']), 'The week ending %s; %d weeks in the past year reached the threshold.' % (x['lastw'], x['y']))],
              'BTC 跌最慘的 10%% 週裡，那斯達克 100 有 %d%% 也跌（平常 %d%%），黃金沒有固定避險。' % (q['w']['down'], q['a']['down']), 'In BTC\'s worst 10%% of weeks the Nasdaq 100 fell %d%% of the time (usually %d%%); gold was no reliable hedge.' % (q['w']['down'], q['a']['down'])),
      dz='這是什麼：2014 年以來把 BTC 每週（週五到週五）的漲跌排序，取跌最慘的 10%%（%d 週，跌超過 %.1f%%），看其他資產同一週怎麼走。怎麼看：右邊是同一週漲跌的中位數，橫條是下跌的比例。要保留的地方：這是同一週的對照，不能拿來預測下一週；2020 年以後的 %d 週比較像現在的市場。只作讀值。' % (x['n'], abs(x['th']), q['r']['n']),
      de='What it is: BTC\'s weekly moves (Friday to Friday) since 2014, taking the worst 10%% (%d weeks, falls of more than %.1f%%) and showing what other assets did in the same week. How to read it: the figure is the median move that week and the bar the share of weeks that fell. Caveats: this compares the same week and predicts nothing about the next; the %d weeks since 2020 are closer to today\'s market. A reading only.' % (x['n'], abs(x['th']), q['r']['n'])))


# ── mon：平均會被一兩年帶歪 ──
def _season(L, x, dn, c):
    M = x['months']; W = {w['k']: w for w in x['wins']}; f = lambda v: S1(v if abs(v) >= .05 else 0).lstrip('+') if abs(v) < .05 else S1(v); EN = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
    def rw(z, e, m): return row(z, e, f(m['med']), ve=f(m['med']), col='up' if m['med'] > 0 else 'dn', bar=round(m['up'] / m['n'] * 100), bc='k2', nz='平均 %s；拿掉最好兩年 %s · %d/%d 年上漲' % (f(m['mean']), f(m['ex2']), m['up'], m['n']), ne='Mean %s; without the best two years %s · up %d of %d years' % (f(m['mean']), f(m['ex2']), m['up'], m['n']))
    rows = [rw('12/24 到 1/2', '24 Dec to 2 Jan', W['xmas']), rw('1 月第一週', 'First week of January', W['week1'])] + [rw('%d 月' % m['m'], EN[m['m'] - 1], m) for m in M]
    a, b = W['xmas'], W['week1']; big = max(M, key=lambda m: m['mean'] - m['med']); flip = [m for m in M if m['mean'] > 0 >= m['ex2']]
    _modes(c, '每年每月', 'By year').append(dict(mz='平均還是中位數', me='Mean or median', hz='%d 月的中位數' % int(x['date'][5:7]), he='%s, median' % EN[int(x['date'][5:7]) - 1], hs=dict(v=M[int(x['date'][5:7]) - 1]['med'], f='pct1'), list=dict(rows=rows), src='Kraken · CoinMetrics', srce='Kraken · CoinMetrics',
      say=own([('平均常被一兩年拉高', 'Means are pulled by a year or two', '%d 個月' % len(flip), '%d months' % len(flip), 'neu',
                '%d 月平均 %s 最誇張，中位數只有 %s，差別幾乎來自 %s 年一年。12 個月裡有 %d 個月的平均是漲的，拿掉最好兩年就不漲了。' % (big['m'], f(big['mean']), f(big['med']), big['best'][0][0], len(flip)),
                '%s stands out: a mean of %s but a median of %s, almost all from %s alone. In %d of 12 months the mean is positive but disappears once the best two years are removed.' % (EN[big['m'] - 1], f(big['mean']), f(big['med']), big['best'][0][0], len(flip))),
               ('耶誕行情', 'The holiday rally', '%d/%d 年上漲' % (a['up'], a['n']), 'up %d of %d' % (a['up'], a['n']), 'neu', '12/24 到 1/2 平均 %s，中位數 %s：常被提到的耶誕行情主要靠 %s 年那一次。' % (f(a['mean']), f(a['med']), a['best'][0][0]), '24 Dec to 2 Jan averages %s but the median is %s: the often-quoted holiday rally rests mostly on %s.' % (f(a['mean']), f(a['med']), a['best'][0][0])),
               ('開年第一週', 'First week of the year', '%d/%d 年上漲' % (b['up'], b['n']), 'up %d of %d' % (b['up'], b['n']), 'neu', '平均 %s、中位數 %s，拿掉最好兩年還有 %s，比耶誕行情站得住，但也只有 %d 年。' % (f(b['mean']), f(b['med']), f(b['ex2']), b['n']), 'Mean %s, median %s and still %s without the best two years, sturdier than the holiday rally, though it is only %d years.' % (f(b['mean']), f(b['med']), f(b['ex2']), b['n']))],
              '月份的平均報酬常被一兩個大漲的年份拉高；看中位數和拿掉最好兩年之後，多數月份沒有固定規律。', 'Monthly averages are often pulled up by one or two huge years; medians, and means without the best two, show no steady pattern in most months.'),
      dz='這是什麼：%s 年以來每個月（和兩個常被提到的年底時段）的漲跌，用三種算法對照。怎麼看：右邊大字是中位數，小字是平均、拿掉最好兩年後的平均；三個都同方向才比較可信。橫條是上漲的年數比例。要保留的地方：每個月只有 %d 年左右，日曆本身沒有理由讓價格漲跌。只作讀值。' % (x['since'], M[0]['n']),
      de='What it is: returns by month since %s, plus two often-quoted year-end windows, measured three ways. How to read it: the large figure is the median; the small print gives the mean and the mean without the best two years. Only when all three agree is it worth much. Bars show the share of years that rose. Caveats: about %d years per month, and the calendar itself gives price no reason to move. A reading only.' % (x['since'], M[0]['n'])))


# ── mnav：每股含幣量 ──
def _sats(L, x, dn, c):
    y = x['y0']; up = x['ytd'] > 0
    _modes(c, 'mNAV', 'mNAV').append(dict(mz='每股含幣量', me='Bitcoin per share', hz='稀釋後每股含多少聰（1 億聰＝1 顆）', he='Sats per diluted share', hs=dict(v=x['v'], f='n0'), f='n0', p=1, rng=0, hero=0, rows=x['rows'], ser=[ser(2, zh='每股含幣量（聰）', en='Sats per share', col='c4', w=1.8), ser(3, zh='持有量（千顆）', en='Holdings (thousand BTC)', hide=1, f='n0')],
      spans=[], marks=[dict(d=dn(x['pk'][0]), v=x['pk'][1], col='c5', up=1, zh='%s 最高' % YM(x['pk'][0]), en='Peak %s' % x['pk'][0][:7])], leg=[], refs=[], src='Strategy · ' + MD(x['date']), srce='Strategy · ' + x['date'],
      say=own([('近一年', 'Past year', S1(x['ytd']), S1(x['ytd']), 'up' if up else 'down', '持有量%s %s 到 %s顆，但稀釋後股數%s %s 到 %.2f 億股，每股含幣量%s %s。%s' % ('多了' if x['hytd'] > 0 else '少了', S1(abs(x['hytd'])).lstrip('+'), WAN(x['btc']), '多了' if x['shytd'] > 0 else '少了', S1(abs(x['shytd'])).lstrip('+'), x['sh'] / 100, '增加' if up else '減少', S1(abs(x['ytd'])).lstrip('+'), '公司買的幣變多，股東每股分到的卻變少。' if x['hytd'] > 0 and not up else ''),
                'Holdings %s to %s BTC, while diluted shares %s to %.0fM, so bitcoin per share is %s.%s' % (S1(x['hytd']), N0(x['btc']), S1(x['shytd']), x['sh'], S1(x['ytd']), ' The company holds more, but each share holds less.' if x['hytd'] > 0 and not up else '')),
               ('離最高', 'From the peak', S1(x['off']), S1(x['off']), 'neu', '最高是 %s 的每股 %s 聰，現在 %s 聰。' % (YMD(x['pk'][0]), N0(x['pk'][1]), N0(x['v'])), 'The peak was %s sats on %s; now %s.' % (N0(x['pk'][1]), x['pk'][0], N0(x['v'])))],
              'Strategy 近一年持有量 %s，但稀釋後每股含幣量 %s。' % (S1(x['hytd']), S1(x['ytd'])), 'Strategy\'s holdings are %s over the past year, but bitcoin per diluted share is %s.' % (S1(x['hytd']), S1(x['ytd']))),
      dz='這是什麼：Strategy 持有的 BTC 除以稀釋後股數，它自己公布的數字，單位是聰（1 顆 BTC＝1 億聰）。怎麼看：發新股買幣時，mNAV 高於 1 會讓每股含幣量上升，低於 1 就會下降，所以這條線是「這樣買對股東划不划算」的結果。要保留的地方：可轉債是否轉股會改變稀釋後股數；這是公司的狀況，不是 BTC 的訊號。只作讀值。',
      de='What it is: Strategy\'s BTC divided by diluted shares, as the company reports it, in sats (100 million sats = 1 BTC). How to read it: selling new shares to buy bitcoin raises bitcoin per share when mNAV is above 1 and lowers it when below, so this line shows whether the buying has paid off for shareholders. Caveats: whether convertibles turn into shares changes the diluted count; it describes the company, not BTC. A reading only.'))


# ── pcr、oi：選擇權 ──
def _rr(L, x, dn, c):
    v = x['rr']; s = lambda q: '—' if q is None else ('%+.1f' % q).replace('-', '−'); nm = ('1 週', '1 個月', '3 個月', '6 個月'); ne = ('1w', '1m', '3m', '6m'); ok = [q for q in v if q is not None]
    if not c.get('list') or len(ok) < 3: return False
    allp = all(q < 0 for q in ok); near = v[0] is not None and v[3] is not None and v[0] < v[3] - 1; far = v[0] is not None and v[3] is not None and v[0] > v[3] + 1
    c['list']['rows'].append(row('25Δ 風險逆轉，四個期限', '25-delta risk reversal by tenor', '／'.join(s(q) for q in v), ve=' / '.join(s(q) for q in v), f='txt', nz='%s，單位是百分點；負的代表看跌的保險比看漲的貴。%s每天存一筆，%s 起累積。' % ('／'.join(nm), '現在四個期限都是負的，' * allp + ('近期比遠期更怕跌，擔心集中在眼前。' if near else '近期反而沒那麼怕，保險主要買在一個月以後。' if far else '各期限差不多。'), YMD(x['since'])),
        ne='%s, in vol points; negative means downside protection costs more than upside. %s Saved daily since %s.' % (' / '.join(ne), 'The near end is more worried than the far end.' if near else 'The near end is calmer; protection is mostly being bought a month or more out.' if far else 'Similar at every tenor.', x['since'])))


def _oi(L, x, dn, c):
    T = x.get('itm') or []; ib = x.get('ib'); f1 = lambda m: '%.1f 億' % (m / 100)
    if ib and x.get('der'):
        q = ib / x['der']; big = q > 1
        _item(c, ('IBIT 選擇權', 'IBIT options', '%s顆' % WAN(ib), '%s BTC' % KB(ib), 'neu', 'IBIT 選擇權未平倉約當 %s顆，Deribit 是 %s顆，%s。這張圖只列 Deribit 的到期日，看不到美股那邊的部位。' % (WAN(ib), WAN(x['der']), '已經是 Deribit 的 %.1f 倍' % q if big else '是 Deribit 的 %d%%' % round(q * 100)),
                  'Open interest in IBIT options equals about %s BTC against %s on Deribit, %.1f times as much. The bars here cover Deribit only and miss the US-listed side.' % (KB(ib), KB(x['der']), q)), 1, 4)
    if T:
        z = '；'.join('%s 名目 %s 美元、有價值的只有 %s' % (YMD(t['d']), f1(t['usd']), f1(t['itm'])) for t in T[:2]); t = T[0]
        _item(c, ('照現價真正有價值的', 'Actually in the money', '%s／%s' % (f1(t['itm']), f1(t['usd'])), '$%.2fB of $%.1fB' % (t['itm'] / 1e3, t['usd'] / 1e3), 'neu', '%s。新聞講的到期金額是名目；最大的 %s 那批，照現價有 %d%% 的合約會變成廢紙。' % (z, MD(t['d']), t['zero']),
                  'For %s, the headline notional is $%.1fB but only $%.2fB would be paid out at the current price; %d%% of the contracts would expire worthless.' % (t['d'], t['usd'] / 1e3, t['itm'] / 1e3, t['zero'])), 2, 4)


# ── bookimb：掛單有多厚（研究庫） ──
def _depth(L, x, dn, c):
    import json, os
    F = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'coc_cache', 'ob_hist.json'); H = json.load(open(F, encoding='utf-8')); C = H['cols']; i, j, m = C.index('spot_bid15'), C.index('spot_ask15'), C.index('mid')
    R = [r for r in H['rows'] if r[0] <= L['meta']['bar_date'] and r[i] and r[j] and r[m]]
    if len(R) < 30: return False
    k = lambda r: (r[i] + r[j]) * 1e6 / r[m]; S = [k(r) for r in R]; a7 = lambda n: sum(S[max(0, n - 6):n + 1]) / len(S[max(0, n - 6):n + 1]); n = len(R) - 1; now, first = a7(n), a7(6); ch = (now / first - 1) * 100; lo = min(range(6, n + 1), key=a7); w = 0 if ch < -10 else 2 if ch > 10 else 1
    end = ('掛單變薄，大單更容易推動價格', '掛單厚度和 2026 年 10 月初差不多', '掛單變厚，大單比較推不動價格')[w]; ende = ('The book has thinned, so large orders move price more.', 'Depth is about the same as in early October 2026.', 'The book has thickened, so large orders move price less.')[w]
    c['modes'].append(dict(mz='掛單有多厚', me='Depth', hz='四家現貨 ±15% 掛單合計（7 日平均）', he='Spot orders within ±15%, four venues (7-day average)', hs=dict(v=round(now), f='btc0'), f='btc0', p=1, rng=0, hero=1, kw=None, dom=None, zones=[], marks=[], refs=[], leg=[],
      rows=[[dn(r[0]), r[m], round(S[q]), round(a7(q)) if q >= 6 else None] for q, r in enumerate(R)], ser=[ser(2, zh='當天', en='That day', col='k2', w=1), ser(3, zh='7 日平均', en='7-day average', col='c4', w=2)],
      say=own([('比 2026/10 初', 'Against early Oct 2026', S0(ch), S0(ch), 'neu', '四家現貨掛在現價上下 15%% 內的單合計約 %s顆，%s 時是 %s顆；最薄是 %s 前後的 %s顆。%s。' % (WAN(now), MD(R[6][0]), WAN(first), MD(R[lo][0]), WAN(a7(lo)), end),
                'Resting orders within 15%% of price on four spot venues total about %s BTC, against %s around %s; the thinnest was %s near %s. %s' % (KB(now), KB(first), R[6][0], KB(a7(lo)), R[lo][0], ende))],
              '現貨掛單（±15%%）合計約 %s顆，比 %s 時%s %s。' % (WAN(now), MD(R[6][0]), '多' if ch > 0 else '少', S0(abs(ch)).lstrip('+')), 'Spot orders within ±15%% total about %s BTC, %s %s than around %s.' % (KB(now), S0(abs(ch)).lstrip('+'), 'more' if ch > 0 else 'fewer', R[6][0])),
      dz='這是什麼：Coinbase、Bitstamp、Gemini、Bitfinex 四家現貨，掛在現價上下 15% 內的買單加賣單，換成顆數。怎麼看：線往下代表掛單變薄，大單比較容易推動價格，漲跌都一樣。要保留的地方：每天只拍一次（00:05 UTC），看不到哪個時段最薄；沒有 Binance；資料從 2026 年 10 月開始。只作讀值。',
      de='What it is: bids plus asks within 15% of price on four spot venues (Coinbase, Bitstamp, Gemini, Bitfinex), in BTC. How to read it: a falling line means a thinner book, so large orders move price more, up or down. Caveats: one snapshot a day (00:05 UTC), so it cannot show which hours are thinnest; Binance is not included; data starts in October 2026. A reading only.'))


# ── pcost：為什麼別人的生產成本不一樣 ──
def _pcost(L, x, dn, c):
    _item(c, ('別的平台寫 7 萬多', 'Why others quote $70K+', '算法不同', 'Different method', 'neu', '有一種常見的「挖礦成本」是拿歷史的難度和價格畫迴歸線推出來的，不是電費。用同一種方法，從 2011 年開始擬合得到約 4.6 萬、從 2014 年約 6.4 萬、從 2018 年約 7.8 萬美元（2026/12 試算），起點一換就差 70%，所以這裡只用電費和機器效率算。',
        'A commonly quoted "mining cost" comes from fitting past prices to difficulty, not from power bills. Fitting that way from 2011 gives about $46K, from 2014 $64K and from 2018 $78K (tested in December 2026): the start date alone changes it by 70%, so this card uses power cost and machine efficiency instead.'), 9, 5)


# ── treasury：ETF 加上市公司 ──
def _who(L, x, dn, c):
    f = L.get('flows') or {}; t = f.get('treasury') or {}; h = (f.get('etfcost') or {}).get('held')
    if not t.get('total') or not h: return False
    tot = t['total']; sp = 21e6
    _item(c, ('加上 ETF', 'With the ETFs', '%s顆' % WAN(tot + h), '%s BTC' % KB(tot + h), 'neu', '上市公司 %s顆，加上 GBTC 以外的美國現貨 ETF 約 %s顆（用流量推算），合計 %s顆，約佔 2,100 萬顆上限的 %.0f%%。' % (WAN(tot), WAN(h), WAN(tot + h), (tot + h) / sp * 100),
        'Public companies hold %s BTC and US spot ETFs other than GBTC about %s (from flows): %s together, around %.0f%% of the 21 million cap.' % (KB(tot), KB(h), KB(tot + h), (tot + h) / sp * 100)), 9, 4)
