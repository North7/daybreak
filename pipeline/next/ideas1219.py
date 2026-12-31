# -*- coding: utf-8 -*-
"""2026-12-19 運營 chart-ideas.md 12/14–12/19 那批（使用者：「全部處理」）的頁面端。資料在 flows.i19（pipeline/ideas_1219.py）。
都是加在現有卡上的視圖或讀數（規則 ㊻），只有美元回落一張新卡（dxy_card，buy_data 大環境段）。每一項各自 try，缺資料就跳過。
  etf     換成顆數、急跌之後
  lsa     OKX 大戶部位 vs 帳戶
  oih     各交易所 7 天
  sopr    Z 分數（Bitview）
  dd      熊底之後多久站回前高；急跌後的區間（flows.i19.crash，2026-12-23 加）
  stk     以黃金計價的回撤
  levels  主要買家的成本
  pcr     25Δ 蝶式（清單多一列，12/19 起累積）
  miners  減半後的關機價（清單多一列）
  cvdd    扣掉疑似搬錢包日（讀數）
  rloss   回到前低附近時的虧損（讀數）
  oi      前三大到期日的最大痛點（讀數）
  book    掛單牆同時標顆數、寬範圍沒算 Binance／OKX（讀數）
"""
import datetime as dt
from say_data import own

ser = lambda c, **k: dict(c=c, **k)
U = lambda v: '$' + format(int(round(v)), ',')
UK = lambda v: '$%.1fK' % (v / 1e3)
S1 = lambda v: ('%+.1f%%' % v).replace('-', '−')
S0 = lambda v: ('%+.0f%%' % v).replace('-', '−')
W1 = lambda v: (('%+.1f 萬顆' % (v / 1e4)) if abs(v) >= 1e4 else ('%s 顆' % format(int(round(v)), '+,'))).replace('-', '−')
WE = lambda v: (('%+.1fK BTC' % (v / 1e3)) if abs(v) >= 1e3 else ('%+d BTC' % round(v))).replace('-', '−')
N0 = lambda v: format(int(round(v)), ',')
MD = lambda d: '%d/%d' % (int(d[5:7]), int(d[8:10]))
YMD = lambda d: d[:4] + '/' + MD(d)
YM = lambda d: d[:7].replace('-', '/')
Y = lambda d: d[:4]


def _modes(c, mz, me):
    if not c.get('modes'): c['modes'] = [dict(mz=mz, me=me)]
    return c['modes']


def _item(c, it, pos=0, keep=3, late_=False):
    """把一條讀數放進卡片（第一個視圖）的 say，最多留 keep 條（第一條是「我們的看法」時排在它後面）。
    say 還沒掛上（讀數在 say_data.attach 才掛的卡）就先記在 c['_i19']，build.py 在 attach 之後呼叫 late() 補進去"""
    if not late_: c.setdefault('_i19', []).append((it, pos, keep)); return
    sy = c.get('say') or (c.get('modes') or [{}])[0].get('say')
    if not sy: return
    if callable(it): it(sy); return
    its = sy['items']; base = 1 if its and its[0].get('kz') == '我們的看法' else 0
    its.insert(base + pos, own([it])['items'][0]); del its[base + keep:]


def late(chapters):
    n = 0
    for ch in chapters:
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []:
                for it, pos, keep in c.pop('_i19', []):
                    if c.get('say') or (c.get('modes') or [{}])[0].get('say'): _item(c, it, pos, keep, True); n += 1
    return n


def apply(L, dn, X):
    I = (L.get('flows') or {}).get('i19') or {}; done = []
    for name, f in (('etf', _etf), ('lsa', _lsa), ('oih', _oih), ('sopr', _sopr), ('dd', _dd), ('dd', _crash), ('stk', _stk), ('levels', _levels),
                    ('pcr', _pcr), ('miners', _miners), ('cvdd', _cvdd), ('rloss', _rloss), ('oi', _oi), ('book', _book)):
        try:
            if X.get(name) and f(L, I, dn, X[name]) is not False: done.append(name)
        except Exception as e: print('ideas1219 %s: %s' % (name, e))
    return done


# ── etf：換成顆數、急跌之後 ──
def _etf(L, I, dn, c):
    x = I.get('etf_x')
    if not x: return False
    bd = x['btc_day']; rows = [r for r in x['rows'] if r[0] >= dn('2025-01-01')]
    md = _modes(c, '每天（美元）', 'Daily (USD)')
    md.append(dict(mz='換成顆數', me='In BTC', hz='近 30 個交易日合計', he='Last 30 sessions, total', f='btc0', rows=[[r[0], r[1], r[2]] for r in rows], hero=1, marks=[], zones=[], src='CoinMarketCap · 美元 ÷ 收盤換成顆', srce='CoinMarketCap · USD ÷ close, in BTC',
      leg=[['k2', '灰線：礦工一天新挖的量（正負各一條）', 'Grey lines: one day of new mining (either side)', 'line']],
      ser=[ser(1, zh='每天淨流量（顆）', en='Daily net flow (BTC)', t='bar'), ser(2, zh='近 30 個交易日合計', en='Last 30 sessions, total', hide=1, t='bar', f='sbw')],
      refs=[dict(v=0, col='k2', solid=1), dict(v=bd, col='k2', zh='礦工一天新挖 %d 顆' % bd, en='%d BTC mined a day' % bd), dict(v=-bd, col='k2')],
      say=own([('近 30 個交易日', 'Last 30 sessions', W1(x['s30']), WE(x['s30']), 'down' if x['s30'] < 0 else 'up',
                '美國現貨 ETF 近 30 個交易日淨%s約 %s 顆，約等於礦工 %d 天的新產出（每天約 %d 顆）。' % ('流出' if x['s30'] < 0 else '流入', N0(abs(x['s30'])), round(abs(x['s30']) / bd), bd),
                'US spot ETFs net %s about %s BTC over the last 30 sessions, roughly %d days of new mining (about %d BTC a day).' % ('sold' if x['s30'] < 0 else 'bought', N0(abs(x['s30'])), round(abs(x['s30']) / bd), bd)),
               ('近 5 個交易日', 'Last 5 sessions', W1(x['s5']), WE(x['s5']), 'down' if x['s5'] < 0 else 'up',
                '近 5 個交易日合計 %s 顆；%s 單日 %s 顆。' % (W1(x['s5']).replace(' 萬顆', ' 萬').replace(' 顆', ''), MD(x['date']), W1(x['d1btc']).replace(' 萬顆', ' 萬').replace(' 顆', '')),
                '%s BTC over the last 5 sessions; %s BTC on %s.' % (WE(x['s5']).replace(' BTC', ''), WE(x['d1btc']).replace(' BTC', ''), x['date']))],
              'ETF 近 30 個交易日淨%s約 %s 顆，約等於礦工 %d 天的新產出。' % ('流出' if x['s30'] < 0 else '流入', N0(abs(x['s30'])), round(abs(x['s30']) / bd)),
              'ETFs net %s about %s BTC over 30 sessions, about %d days of mining.' % ('sold' if x['s30'] < 0 else 'bought', N0(abs(x['s30'])), round(abs(x['s30']) / bd))),
      dz='這是什麼：同一份每日淨流量，美元除以當天收盤，換成約當顆數。價格跌一半時，同樣的美元流出代表賣掉的幣多一倍，用顆數才看得出對供給的實際影響。'
         '怎麼看：柱子是每天淨流量（顆），兩條灰線是礦工一天新挖的量（約 %d 顆）；超出這兩條，等於 ETF 一天吃掉（或吐出）比全網一天產出還多的幣。'
         '要保留的地方：發行商申購贖回用的是自己的淨值和時間點，這裡用收盤換算，只是估計；含 GBTC。只作讀值。' % bd,
      de='What it is: the same daily net flow, divided by that day\'s close to give an approximate BTC amount. When price halves, the same dollar outflow means twice as many coins sold, so BTC shows the real effect on supply. '
         'How to read it: bars are daily net flow in BTC; the two grey lines are one day of new mining (about %d BTC). Beyond them, ETFs took in (or let out) more coins in a day than the network produced. '
         'Caveats: issuers create and redeem at their own NAV and times; converting at the close is an estimate. Includes GBTC. A reading only.' % bd))
    g = x['grp']; a, b, o = g['a'], g['b'], g['c']
    rowf = lambda zh, en, s, col: dict(zh=zh, en=en, v=s['n5'], f='usdM', col=col, bar=max(0, min(100, 50 + s['n5'] / 4)), mk=50,
                                       nz='%d 次；之後 5 天有 %d%% 是淨流出，10 天平均 %s。' % (s['n'], s['out5'], ('−$%dM' % abs(s['n10'])) if s['n10'] < 0 else '$%dM' % s['n10']),
                                       ne='%d cases; %d%% saw net outflows over the next 5 days; 10-day average %s.' % (s['n'], s['out5'], ('−$%dM' % abs(s['n10'])) if s['n10'] < 0 else '$%dM' % s['n10']))
    md.append(dict(mz='急跌之後', me='After sharp drops', hz='5 天跌 10% 以上之後，每天平均', he='After a 10%+ five-day drop, daily average', hs=dict(v=a['n5'], f='usdM'),
      list=dict(rows=[rowf('之前 5 天跌 10% 以上', 'Down 10%+ over the prior 5 days', a, 'dn'), rowf('之前 5 天跌 5–10%', 'Down 5–10% over the prior 5 days', b, 'c5'),
                      rowf('其他日子', 'All other days', o, 'k2')]),
      say=own([('跌 10% 以上之後', 'After 10%+ drops', '%s／天' % ('−$%dM' % abs(a['n5'])), '%s/day' % ('−$%dM' % abs(a['n5'])), 'down',
                '%s 起 BTC 5 個交易日跌 10%% 以上的 %d 天，之後 5 天 ETF 平均每天淨流出 $%dM，%d%% 的時候是淨流出；其他日子平均每天淨流入 $%dM。' % (YMD(x['since']), a['n'], abs(a['n5']), a['out5'], o['n5']),
                'On the %d days since %s when BTC had fallen 10%%+ over 5 sessions, ETFs averaged $%dM a day of net outflows over the next 5, and were net sellers %d%% of the time; other days averaged $%dM of inflows.' % (a['n'], x['since'], abs(a['n5']), a['out5'], o['n5'])),
               ('現在', 'Now', S1(x['r5_now']) if x['r5_now'] is not None else '—', S1(x['r5_now']) if x['r5_now'] is not None else '—', 'neu',
                '最近 5 個交易日 BTC %s，%s。' % (S1(x['r5_now']), '落在「跌 10%% 以上」那一組' if x['r5_now'] <= -10 else '落在「跌 5–10%%」那一組' if x['r5_now'] <= -5 else '不在急跌的兩組裡'),
                'BTC is %s over the last 5 sessions, %s.' % (S1(x['r5_now']), 'in the 10%+ group' if x['r5_now'] <= -10 else 'in the 5–10% group' if x['r5_now'] <= -5 else 'outside both drop groups'))],
              '急跌之後 ETF 多半跟著流出：5 天跌 10%% 以上之後，接下來 5 天平均每天 −$%dM，平常是 +$%dM。' % (abs(a['n5']), o['n5']),
              'ETFs tend to follow sharp drops with outflows: after a 10%%+ five-day fall, the next 5 days averaged −$%dM a day, against +$%dM normally.' % (abs(a['n5']), o['n5'])),
      dz='這是什麼：把 %s 以來每個交易日，按「之前 5 個交易日 BTC 跌了多少」分三組，看之後 5 個交易日 ETF 平均每天淨流量。回答「跌深了機構會不會跟著砍」。'
         '怎麼看：每一列是一組，數字是之後 5 天的平均每日淨流量（百萬美元）；長條中間的刻度是 0，沒到刻度是流出、超過是流入；小字有次數、之後 5 天淨流出的比例和 10 天平均。'
         '要保留的地方：ETF 只有兩年多，跌 10%% 以上的日子很多是連在一起的同幾段（2024/08、2025/11、2026/02、2026/06、2026/11），算起來不到十段；流量和價格同一週高度同步，這張說的是「跟著走」，不是「之後會怎樣」。只作讀值。' % YMD(x['since']),
      de='What it is: every trading day since %s, grouped by how far BTC fell over the prior 5 sessions, with the average daily ETF net flow over the next 5. It answers "do institutions cut after a deep fall". '
         'How to read it: one row per group; the number is the average daily net flow over the next 5 days ($M); the tick in the middle of each bar is zero, short of it is outflow and past it inflow; the small text gives the count, the share of net-outflow cases and the 10-day average. '
         'Caveats: ETFs are just over two years old and the 10%%+ days bunch into fewer than ten episodes (2024-08, 2025-11, 2026-02, 2026-06, 2026-11); flows move with price in the same week, so this shows them moving together, not what comes next. A reading only.' % x['since']))


# ── lsa：OKX 大戶部位 vs 帳戶 ──
def _lsa(L, I, dn, c):
    x = I.get('okx_ls')
    if not x: return False
    md = _modes(c, '帳戶比（Binance、Bybit）', 'Accounts (Binance, Bybit)')
    md.append(dict(mz='OKX 大戶部位', me='OKX top-trader positions', hz='OKX 大戶多單部位佔比', he='OKX top traders\' long share of positions', f='p1', rows=x['rows'], p=1, hero=1, rng=365, marks=[], zones=[], leg=[],
      ser=[ser(3, zh='全部帳戶：持多單的帳戶 %', en='All accounts: % long', col='c5', w=1.2), ser(2, zh='大戶：多單部位 %', en='Top traders: % of positions long', col='c3', w=1.6)],
      refs=[dict(v=50, col='k2', zh='50%', en='50%')],
      say=own([('大戶部位', 'Top-trader positions', '%.1f%%' % x['pos'], '%.1f%%' % x['pos'], 'neu',
                '%s OKX 大戶的多空部位裡 %.1f%% 是多單（7 天前 %.1f%%）；同一天全部帳戶有 %.1f%% 持多單（7 天前 %.1f%%）。' % (MD(x['date']), x['pos'], x['pos7'], x['acc'], x['acc7']),
                'On %s OKX top traders held %.1f%% of their positions long (%.1f%% a week ago); %.1f%% of all accounts were long (%.1f%% a week ago).' % (x['date'], x['pos'], x['pos7'], x['acc'], x['acc7'])),
               ('差距', 'Gap', '%.1f 點' % x['gap'], '%.1f pts' % x['gap'], 'neu',
                '帳戶比大戶部位多 %.1f 個百分點，在 %s 以來排第 %d 百分位；最大是 %s 的 %.1f 點。' % (x['gap'], YM(x['since']), x['gap_pct'], MD(x['gap_max']['d']), x['gap_max']['v']),
                'Accounts are %.1f points more long than top-trader positions, the %dth percentile since %s; the widest was %.1f on %s.' % (x['gap'], x['gap_pct'], x['since'][:7], x['gap_max']['v'], x['gap_max']['d']))],
              '人頭多數押多（%.1f%%），大戶的部位只有 %.1f%% 是多單：小帳戶和大部位站在不同邊。' % (x['acc'], x['pos']),
              'Most accounts are long (%.1f%%) while only %.1f%% of top-trader positions are: small accounts and big positions sit on different sides.' % (x['acc'], x['pos'])),
      dz='這是什麼：同一家交易所（OKX，BTC-USDT 永續）兩種多空比放在一起。藍線是大戶（持倉前 5%% 的帳戶）的多單部位佔他們多空部位合計的比例，看錢；橘線是全部帳戶裡持多單的帳戶比例，看人頭。'
         '怎麼看：橘線比藍線高很多，代表很多小帳戶押多、但大部位偏空或中性，「散戶和巨鯨站對面」說的就是這個差距。'
         '要保留的地方：大戶的空單有一部分是對沖現貨，不等於看空；只有一家交易所，%s 起才有資料。只作讀值。' % YM(x['since']),
      de='What it is: two long/short ratios from the same exchange (OKX, BTC-USDT perpetual). Blue is top traders (the top 5%% of accounts by position): the long share of their positions, so money. Orange is the share of all accounts holding a long, so headcount. '
         'How to read it: orange far above blue means many small accounts are long while big positions lean short or flat; that gap is what "retail vs whales" posts are about. '
         'Caveats: some top-trader shorts hedge spot holdings and are not bearish bets; one exchange only, data from %s. A reading only.' % x['since'][:7]))


# ── oih：各交易所 7 天 ──
def _oih(L, I, dn, c):
    oh = (L.get('deriv') or {}).get('oi_hist') or {}; bx = oh.get('by_ex')
    if not bx: return False
    mx = max(abs(e['ch7'] or 0) for e in bx) or 1; tot7 = oh.get('ch7_btc')
    rows = [dict(zh=e['ex'], en=e['ex'], v=e['ch7'], f='sbw', col='up' if (e['ch7'] or 0) > 0 else 'dn', bar=50 + (e['ch7'] or 0) / mx * 50, mk=50,
                 nz='現在 %s 顆（佔 %.0f%%）；30 天 %s。' % (N0(e['btc']), e['share'], W1(e['ch30']) if e['ch30'] is not None else '—'),
                 ne='%s BTC now (%.0f%% of the total); 30 days %s.' % (N0(e['btc']), e['share'], WE(e['ch30']) if e['ch30'] is not None else '—')) for e in bx if e['ch7'] is not None]
    up = [e for e in bx if (e['ch7'] or 0) > 0]; dnn = [e for e in bx if (e['ch7'] or 0) < 0]; big = max(bx, key=lambda e: abs(e['ch7'] or 0))
    md = _modes(c, '全市場', 'All venues')
    md.append(dict(mz='各交易所 7 天', me='By exchange, 7 days', hz='全市場 7 天', he='All venues, 7 days', hs=dict(v=tot7, f='sbw'), list=dict(rows=rows),
      say=own([('變最多的', 'Biggest mover', big['ex'], big['ex'], 'neu',
                '7 天裡 %s %s，是全市場 %s 裡變最多的一家。' % (big['ex'], W1(big['ch7']), W1(tot7) if tot7 is not None else '—'),
                '%s moved %s over 7 days, the largest of the %s market-wide change.' % (big['ex'], WE(big['ch7']), WE(tot7) if tot7 is not None else '—')),
               ('增加／減少', 'Up / down', '%d／%d 家' % (len(up), len(dnn)), '%d / %d' % (len(up), len(dnn)), 'neu',
                '增加：%s；減少：%s。' % ('、'.join(e['ex'] for e in up) or '—', '、'.join(e['ex'] for e in dnn) or '—'),
                'Up: %s; down: %s.' % (', '.join(e['ex'] for e in up) or '—', ', '.join(e['ex'] for e in dnn) or '—'))],
              '7 天全市場未平倉 %s，主要是 %s（%s）。' % (W1(tot7) if tot7 is not None else '—', big['ex'], W1(big['ch7'])),
              'Open interest is %s over 7 days, led by %s (%s).' % (WE(tot7) if tot7 is not None else '—', big['ex'], WE(big['ch7']))),
      dz='這是什麼：同一份全市場未平倉量，按交易所拆開，看 7 天裡每一家增加或減少了幾顆。別人常貼單一交易所的持倉截圖下結論，這裡看是不是只有那一家在動。'
         '怎麼看：長條中間的刻度是 0，超過刻度是增加、沒到是減少，按變化最大的那家縮放；小字是現在的顆數、佔全市場多少和 30 天的變化。'
         '要保留的地方：幣本位合約（Binance、Bybit、OKX 的 USD 合約、Deribit）是美元，用 Binance 永續收盤換成顆，價格大跌時顆數會被墊高；Bitget、Gate 沒有收錄。只作讀值。',
      de='What it is: the same total open interest split by exchange, with each venue\'s change in BTC over 7 days. People often post one exchange\'s chart and draw conclusions; this shows whether only that venue moved. '
         'How to read it: the tick in the middle of each bar is zero; past it is an increase, short of it a decrease, scaled to the biggest mover; the small text gives current BTC, share of the total and the 30-day change. '
         'Caveats: coin-margined contracts (Binance, Bybit and OKX USD contracts, Deribit) are in dollars and converted at the Binance perpetual close, so a sharp price drop inflates their BTC count; Bitget and Gate are not covered. A reading only.'))


# ── sopr：Z 分數 ──
def _sopr(L, I, dn, c):
    x = I.get('sopr_z')
    if not x: return False
    lows = x['lows']; big = sorted(lows, key=lambda l: l['z'])[:4]; fin = [l for l in lows if l['r90'] is not None]
    up = sum(1 for l in fin if l['r90'] > 0); rk = sorted(lows, key=lambda l: l['z']); last = lows[-1] if lows else None
    lrk = 1 + sum(1 for l in lows if last and l['z'] < last['z']) if last else None
    md = _modes(c, 'SOPR（CheckOnChain）', 'SOPR (CheckOnChain)')
    md.append(dict(mz='Z 分數', me='Z-score', hz='對自己過去一年的 Z 分數', he='Z-score against its own past year', src='Bitview · 2012 年起', srce='Bitview · since 2012', f='n2', rows=x['rows'], p=1, hero=0, rng=1500, zones=[],
      ser=[ser(2, zh='Z 分數（Bitview STH-SOPR）', en='Z-score (Bitview STH-SOPR)', col='c3', w=1.3)],
      refs=[dict(v=0, col='k2', solid=1), dict(v=x['th'], col='dn', zh='−3', en='−3')],
      marks=[dict(d=dn(l['d']), v=l['z'], col='dn', up=0, **(dict(zh='%s %.1f' % (YM(l['d']), l['z']), en='%s %.1f' % (l['d'][:7], l['z'])) if l in big or l is last else {})) for l in lows if l['d'] >= '2016-01-01' or l in big],
      leg=[['dn', '低於 −3 的每一段裡最低那天（隔 30 天以上算新的一段）', 'Lowest day of each stretch below −3 (30+ days apart counts as new)', 'ring']],
      say=own([('現在', 'Now', '%.2f' % x['z'], '%.2f' % x['z'], 'neu',
                '%s 是 %.2f（SOPR %.3f），在 2012 年以來 %s 天裡排第 %s 低。' % (MD(x['date']), x['z'], x['sopr'], N0(x['n']), N0(x['rank'])),
                '%.2f on %s (SOPR %.3f), the %s-lowest of %s days since 2012.' % (x['z'], x['date'], x['sopr'], N0(x['rank']), N0(x['n']))),
               ('最近一段', 'Latest stretch', '%.1f' % last['z'] if last else '—', '%.1f' % last['z'] if last else '—', 'down' if last and last['z'] <= -6 else 'neu',
                ('%s 最低 %.1f，在 %d 段裡排第 %d 低（最低是 %s）。' % (MD(last['d']), last['z'], len(lows), lrk, '、'.join('%s %.1f' % (YM(l['d']), l['z']) for l in rk[:3]))) if last else '—',
                ('%s low of %.1f, ranked %d of %d stretches (lowest: %s).' % (last['d'], last['z'], lrk, len(lows), ', '.join('%s %.1f' % (l['d'][:7], l['z']) for l in rk[:3]))) if last else '—'),
               ('之後 90 天', 'Next 90 days', '%d／%d 次較高' % (up, len(fin)), '%d of %d higher' % (up, len(fin)), 'neu',
                '低於 −3 的 %d 段，90 天後價格較高 %d 次；極低不等於見底，2018/02（−10.4）之後 90 天還跌、2026/01（−7.0）之後 90 天 %s。' % (len(fin), up, S0(next((l['r90'] for l in lows if l['d'].startswith('2026-01')), 0))),
                'Of %d stretches below −3, price was higher 90 days later %d times; extreme lows are not bottoms in themselves.' % (len(fin), up))],
              '短期持有者賠錢賣的程度拉到歷史裡比：現在 %.2f，%s 那段低到 %.1f。' % (x['z'], MD(last['d']), last['z']) if last else '',
              'How hard short-term holders sell at a loss, against history: %.2f now; the %s stretch reached %.1f.' % (x['z'], last['d'], last['z']) if last else ''),
      dz='這是什麼：短期持有者 SOPR（賣出時的價格 ÷ 買進成本）換成 Z 分數：今天的值減掉過去 365 天的平均，再除以過去 365 天的標準差。0 是跟過去一年一樣，−3 以下是比過去一年的常態低很多，也就是賠錢賣得特別兇。讀者拿「Z 分數創新低」講歷史極值，這張讓它和歷史放在一起比。'
         '怎麼看：藍線是 Z 分數，紅線是 −3，紅圈是每一段低於 −3 的最低那天，標了數字的是最低的幾次和最近一次。'
         '要保留的地方：這裡用 Bitview 的 STH-SOPR，和上一個檢視的 CheckOnChain 數值不完全一樣；Z 分數會隨過去一年波動大小變，平靜很久之後小跌也會變得很負；搬錢包和交易所換地址的日子會讓 SOPR 失真。只作讀值。',
      de='What it is: short-term holder SOPR (sale price ÷ purchase cost) turned into a Z-score: today\'s value minus its past-365-day mean, divided by the past-365-day standard deviation. 0 is in line with the past year; below −3 is far below normal, i.e. unusually heavy loss-selling. People quote "record-low Z-scores"; this puts the number against history. '
         'How to read it: the blue line is the Z-score, the red line is −3, and red circles mark the lowest day of each stretch below −3, with the deepest few and the latest labelled. '
         'Caveats: this uses Bitview\'s STH-SOPR, which differs somewhat from the CheckOnChain values in the first view; the Z-score depends on how volatile the past year was, so after a calm spell even a small dip scores very low; wallet moves and exchange address changes can distort SOPR. A reading only.'))


# ── dd：熊底之後多久站回前高 ──
CC = ['c5', 'c4', 'ink', 'c3']   # 2026-12-31 2021 那輪原本寫 c2，頁面沒有這個顏色、畫成黑線看不見


def _dd(L, I, dn, c):
    x = I.get('reclaim')
    if not x: return False
    cy = x['cycles']; past = [y for y in cy if not y['now']]; now = next((y for y in cy if y['now']), None)
    sers = [dict(zh='%s 熊底' % Y(y['low']) + ('（這一輪）' if y['now'] else ''), en='%s low' % Y(y['low']) + (' (now)' if y['now'] else ''), col=CC[(i + 4 - len(cy)) % 4],
                 w=2.4 if y['now'] else 1.4, op=1 if y['now'] else .8, rows=[r for r in y['rows'] if y['back'] is None or r[0] <= y['back'] + 60]) for i, y in enumerate(cy)]
    md = _modes(c, '和歷史高點比', 'Against the all-time high')
    md.append(dict(mz='熊底之後多久站回前高', me='From bear low back to the old high', hz='過去站回上一輪高點', he='Days to regain the prior high', hs=dict(v='%s 天' % '／'.join(str(y['back']) for y in past), f='txt', ve='%s days' % ' / '.join(str(y['back']) for y in past)),
      xy=dict(xk='days', log=1, f='rpc', z0=['熊底', 'Bear low', 'bear low'], series=sers, ref=dict(v=1, col='k2', zh='上一輪的最高收盤', en='Prior cycle\'s highest close'),
              marks=[dict(x=y['back'], y=1, col=CC[(i + 4 - len(cy)) % 4], zh='%s：%d 天' % (Y(y['low']), y['back']), en='%s: %d d' % (Y(y['low']), y['back'])) for i, y in enumerate(cy) if y['back'] is not None],
              vl=[dict(x=now['day'], col='k2', zh='今天', en='Today')] if now else []),
      say=own([('站回前高', 'Back to the old high', '%s 天' % '／'.join(str(y['back']) for y in past), ' / '.join(str(y['back']) for y in past) + ' d', 'neu',
                '、'.join('%s 熊底到站回上一輪高點 %d 天' % (YM(y['low']), y['back']) for y in past) + '；一輪比一輪短。',
                '; '.join('%s low to the prior high: %d days' % (y['low'][:7], y['back']) for y in past) + '; each shorter than the last.'),
               ('在低點附近磨', 'Grinding near the low', '%s 天' % '／'.join(str(y['side']) for y in past), ' / '.join(str(y['side']) for y in past) + ' d', 'neu',
                '站回之前，收盤在低點上方 50%% 以內的天數：%s。' % '、'.join('%s %d 天' % (Y(y['low']), y['side']) for y in past),
                'Days spent within 50%% above the low before getting back: %s.' % ', '.join('%s %d' % (Y(y['low']), y['side']) for y in past))] +
              ([('這一輪', 'This cycle', '第 %d 天' % now['day'], 'Day %d' % now['day'], 'neu',
                 '從 %s 的 %s 算起第 %d 天，價格是上一輪高點 %s 的 %.0f%%；這個低點還沒確認。' % (MD(now['low']), U(now['low_px']), now['day'], U(now['top_px']), now['cur'] * 100),
                 'Day %d from the %s low of %s; price is %.0f%% of the prior high %s. This low is not confirmed.' % (now['day'], now['low'], U(now['low_px']), now['cur'] * 100, U(now['top_px'])))] if now else []),
              '歷輪熊底到站回上一輪高點：%s 天。' % '、'.join('%s %d' % (Y(y['low']), y['back']) for y in past),
              'From bear low back to the prior high: %s days.' % ', '.join('%s %d' % (Y(y['low']), y['back']) for y in past)),
      dz='這是什麼：歷輪熊底那天對齊成第 0 天，價格除以低點之前的最高收盤（上一輪的頂），看要多久才站回去。回答「抄到底之後要熬多久」。'
         '怎麼看：橫軸是熊底之後第幾天，縱軸是離上一輪高點還差多少（對數刻度，0%% 就是站回）；標了天數的點是第一次站回。粗線是這一輪，從 %s 的低點起算。'
         '要保留的地方：只有三輪；熊底是事後才知道的，這一輪的低點還沒確認，之後再破低就會重新起算；一輪比一輪快不代表下一輪也會更快。只作讀值。' % (MD(now['low']) if now else '—'),
      de='What it is: past bear lows lined up as day 0, with price divided by the highest close before the low (the prior top), to show how long getting back took. It answers "how long is the wait after the bottom". '
         'How to read it: the x-axis is days after the low, the y-axis how far below the prior high price was (log scale; 0%% means back); labelled points are the first close back above it. The thick line is this cycle, counted from the %s low. '
         'Caveats: only three cycles; bear lows are known only afterwards, this cycle\'s low is not confirmed and a lower low would restart the count; each cycle being faster does not mean the next will be. A reading only.' % (now['low'] if now else '—')))


# ── dd：急跌後的區間（2026-12-23，crash_range.py）──
def _crash(L, I, dn, c):
    """低點對齊成第 0 天。看法管整張卡（剛創新低／回撤多深），這個檢視只給位置和過去怎麼走，不另外表態"""
    x = I.get('crash')
    if not x or not x.get('eps'): return False
    s, b, n, w = x['sum'], x['base'], x.get('now'), x['w']; P0 = lambda v: '0%' if abs(v) < .5 else S0(v); bd = int(s['brk'] + .5)
    pc = lambda a, q: round(100 * a / q); hold = s['up'] - s['fail']
    fr = [pc(q['fail'], q['up']) for q in x['alt'] if q['up']] + [pc(s['fail'], s['up'])]; fz = '%d%%–%d%%' % (min(fr), max(fr))
    EP = x['eps']; bad = [e for e in EP if e['up'] and e['fail']]; badz = '、'.join(YM(e['low']) for e in bad); bade = ', '.join(e['low'][:7] for e in bad)
    sers = [dict(zh=e['low'], en=e['low'], col='up' if e['up'] and not e['fail'] else 'dn', faint=1, nor=1, rows=e['rows']) for e in EP] + \
           [dict(zh='中位數', en='Median', col='ink', w=2, op=1, rows=x['med'])]
    its, band = [], None
    if n:
        sers.append(dict(zh='現在', en='Now', col='c3', w=2.8, op=1, rows=n['rows']))
        band = [1, round(n['hi'] / n['lo'], 4), 'c3']   # 這次的區間畫成色帶；「現在」用藍色，不和結局的紅綠同色系
        ST = dict(forming=('區間還在成形', 'the range is still forming'), up=('第 %s 天向上突破' % n['b'], 'broke up on day %s' % n['b']), down=('第 %s 天跌破區間底' % n['b'], 'broke down on day %s' % n['b']),
                  back=('向上突破後又跌破區間底', 'broke up, then fell below the range'))
        ST['in'] = ('還沒突破', 'no break yet'); z, e = ST[n['st']]; rg = '%s–%s' % (U(n['lo']), format(n['hi'], ','))
        its.append(('這次的區間', 'This range', rg, rg, 'neu',
                    '%s 收盤見到 %s，今天是第 %d 天，%s。最新收盤 %s，離區間頂 %s、離區間底 %s。' % (YMD(n['low']), U(n['lo']), n['day'], z, U(n['v']), S1((n['hi'] / n['v'] - 1) * 100), S1((n['lo'] / n['v'] - 1) * 100)),
                    'The low close was %s on %s; today is day %d and %s. The latest close is %s: %s to the top of the range, %s to the bottom.' % (U(n['lo']), n['low'], n['day'], e, U(n['v']), S1((n['hi'] / n['v'] - 1) * 100), S1((n['lo'] / n['v'] - 1) * 100))))
        hz, he, hs = '急跌低點後第幾天', 'Days since the crash low', dict(v='第 %d 天' % n['day'], ve='Day %d' % n['day'], f='txt')
        sz = '急跌後的區間是 %s，第 %d 天，%s；過去向上突破有 %d/%d 次在 90 天內又跌破區間底，不是買賣訊號。' % (rg, n['day'], z, s['fail'], s['up'])
        se = 'The post-crash range is %s, day %d, %s. Past upward breaks fell back below the range within 90 days %d of %d times: not a trading signal.' % (rg, n['day'], e, s['fail'], s['up'])
    else:
        hz, he, hs = '向上突破後守住的次數', 'Upward breaks that held', dict(v='%d / %d' % (hold, s['up']), f='txt')
        sz = '現在不在急跌後的區間裡；過去 %d 次向上突破，%d 次在 90 天內又跌破區間底。' % (s['up'], s['fail']); se = 'Not in a post-crash range now. Of %d past upward breaks, %d fell back below the range within 90 days.' % (s['up'], s['fail'])
    its += [('向上突破之後', 'After an upward break', '%d / %d' % (s['fail'], s['up']), '%d / %d' % (s['fail'], s['up']), 'neu',
             '%s 年以來 %d 次急跌，%d 次先向上突破，其中 %d 次在 90 天內又跌破區間底（%s）。突破後 90 天的漲跌中位數是 %s，隨便挑一天是 %s：%s。' % (x['since'], s['n'], s['up'], s['fail'], badz, P0(s['r90']), P0(b['any90']), '突破本身沒有比較好' if s['r90'] <= b['any90'] + 3 else '比隨便挑一天好，但次數很少'),
             'Of %d crashes since %s, %d broke upward first and %d of those fell back below the range within 90 days (%s). The median move 90 days after the break was %s, against %s from any day: %s.' % (s['n'], x['since'], s['up'], s['fail'], bade, P0(s['r90']), P0(b['any90']), 'a break is no edge by itself' if s['r90'] <= b['any90'] + 3 else 'better than any day, but on few cases')),
            ('低點守不守得住', 'Did the low hold', '%d / %d' % (s['newlow'], s['n']), '%d / %d' % (s['newlow'], s['n']), 'neu',
             '%d 次裡有 %d 次，90 天內收盤跌破了那個低點。突破的日子中位數是低點後第 %d 天（區間要先走滿 %d 天，所以最早是第 %d 天）。' % (s['n'], s['newlow'], bd, w, w + 1),
             'In %d of %d cases price closed below that low within 90 days. The median break came on day %d after the low (the range needs %d days to form, so day %d is the earliest possible).' % (s['newlow'], s['n'], bd, w, w + 1))]
    _modes(c, '和歷史高點比', 'Against the all-time high').append(dict(mz='急跌後的區間', me='Range after a crash', hz=hz, he=he, hs=hs,
      xy=dict(xk='days', log=1, f='rpc', z0=['低點', 'Low', 'low'], series=sers, **(dict(band=band) if band else {}),
              leg=([['c3', '現在這次', 'This time', 'line'], ['c3', '這次的區間 %s' % rg, 'This range %s' % rg, 'box']] if n else []) + [['ink', '%d 次的中位數' % s['n'], 'Median of %d' % s['n'], 'line'], ['up', '淡線：向上突破後守住（%d 次）' % hold, 'Faint: broke up and held (%d)' % hold, 'line'],
                   ['dn', '淡線：突破後又跌破，或先往下（%d 次）' % (s['n'] - hold), 'Faint: fell back, or broke down first (%d)' % (s['n'] - hold), 'line']]),
      say=own(its, sz, se),
      dz='這是什麼：%d 天內跌 %d%% 以上算一次急跌。把每次急跌的最低收盤對齊成第 0 天，看價格之後在多寬的區間裡盤整、往哪邊突破。區間是低點起 %d 天的最高和最低收盤。'
         '怎麼看這張圖：橫軸是低點後第幾天，縱軸是比低點高或低多少（對數刻度，0%% 就是低點收盤）。藍線是現在這次，藍色的帶是這次的區間；沒有顏色的粗線是中位數。綠色淡線是向上突破後 90 天都沒跌破區間底，紅色淡線是突破後又跌破，或一開始就往下；漲到低點兩倍以上的部分不畫，統計照算。'
         '要保留的地方：低點要過 %d 天才確認，區間成形時價格常已離開最低點；只有 %d 次。急跌換幾種定義，向上突破後又跌破的比例在 %s 之間。這張只看位置，不指方向。只作讀值。' % (x['win'], -x['drop'], w, w, s['n'], fz),
      de='What it is: a fall of %d%% or more within %d days counts as a crash. Each crash\'s lowest close is lined up as day 0, to show how wide a range price then moved in and which way it broke. The range is the highest and lowest close over the %d days from the low. '
         'How to read it: the x-axis is days after the low, the y-axis how far above or below the low (log scale; 0%% is the low close). The blue line is this time and the blue band its range; the uncoloured thick line is the median. Faint green lines broke up and stayed above the range for 90 days; faint red ones fell back below it, or broke down first; lines stop once price doubles from the low, but the counts use the full data. '
         'Caveats: a low takes %d days to confirm, by which time price has often moved away from it; only %d cases. Under other definitions of a crash, the share of upward breaks that failed ranges over %s. It shows position, not direction. A reading only.' % (-x['drop'], x['win'], w, w, s['n'], fz)))


# ── stk：以黃金計價的回撤 ──
def _cut(y, n=1100):   # 過去幾輪畫到站回高點後 30 天為止（2011 那輪之後漲十幾倍，會把其他線壓扁）
    back = next((r[0] for r in y['rows'] if r[0] > y['low_day'] and r[1] >= 1), None)
    return [r for r in y['rows'] if r[0] <= min(n, back + 30 if back is not None else n)]


# ── stk：以黃金計價的回撤 ──
def _stk(L, I, dn, c):
    x = I.get('gold_dd')
    if not x: return False
    cy = x['cycles']; past = [y for y in cy if not y['now']]; now = next((y for y in cy if y['now']), None)
    CG = ['k2', 'c5', 'c4', 'ink', 'c3']
    sers = [dict(zh='%s 高點' % YM(y['top']) + ('（這一輪）' if y['now'] else ''), en='%s peak' % y['top'][:7] + (' (now)' if y['now'] else ''), col=CG[(i + 5 - len(cy)) % 5],
                 w=2.4 if y['now'] else 1.3, op=1 if y['now'] else .8, rows=_cut(y)) for i, y in enumerate(cy)]
    md = c['modes'] if c.get('modes') else _modes(c, '近兩個月漲跌', 'Last two months')
    md.append(dict(mz='以黃金計價的回撤', me='Drawdown priced in gold', hz='這一輪 BTC÷黃金離高點', he='This cycle, BTC ÷ gold from its peak', hs=dict(v=now['cur'] if now else None, f='pct1'),
      src='Yahoo（COMEX 黃金期貨）· ' + MD(x['date']), srce='Yahoo (COMEX gold futures) · ' + x['date'],
      xy=dict(xk='days', log=1, f='rpc', z0=['高點', 'Peak', 'peak'], series=sers, ref=dict(v=1, col='k2', zh='每輪 BTC÷黃金的高點', en='Each cycle\'s BTC ÷ gold peak'),
              marks=[dict(x=y['low_day'], y=1 + y['dd'] / 100, col=CG[(i + 5 - len(cy)) % 5], zh='%s %s' % (Y(y['low']), S0(y['dd'])), en='%s %s' % (Y(y['low']), S0(y['dd']))) for i, y in enumerate(cy)],
              vl=[dict(x=now['day'], col='k2', zh='今天', en='Today')] if now else []),
      say=own([('歷輪最深', 'Deepest by cycle', '%s' % '／'.join(S0(y['dd']) for y in past), ' / '.join(S0(y['dd']) for y in past), 'neu',
                '以黃金計價，BTC 從每輪高點最深跌了：%s；一輪比一輪淺。' % '、'.join('%s %s' % (Y(y['low']), S0(y['dd'])) for y in past),
                'Priced in gold, BTC\'s deepest fall from each cycle peak: %s; each shallower than the last.' % ', '.join('%s %s' % (Y(y['low']), S0(y['dd'])) for y in past))] +
              ([('這一輪', 'This cycle', S0(now['cur']), S0(now['cur']), 'down' if now['cur'] < -50 else 'neu',
                 '從 %s 的高點算起，現在 %s，最深 %s（%s）；1 顆 BTC 約換 %.1f 盎司黃金。' % (YM(now['top']), S0(now['cur']), S0(now['dd']), MD(now['low']), x['ratio']),
                 'From the %s peak, now %s, deepest %s (%s); 1 BTC buys about %.1f oz of gold.' % (now['top'][:7], S0(now['cur']), S0(now['dd']), now['low'], x['ratio']))] if now else []),
              '以黃金計價，這一輪最深跌了 %.0f%%；過去四輪最深 %s。' % (abs(now['dd']), '、'.join('%.0f%%' % abs(y['dd']) for y in past)) if now else '',
              'Priced in gold this cycle has fallen as much as %.0f%%; the past four bottomed %s down.' % (abs(now['dd']), ', '.join('%.0f%%' % abs(y['dd']) for y in past)) if now else ''),
      dz='這是什麼：BTC 收盤除以黃金期貨收盤，每輪從 BTC÷黃金最高那天對齊成第 0 天，看以黃金計價跌了多深、跌了多久。美元會貶值，用黃金當尺可以扣掉一部分通膨。'
         '怎麼看：每條線是一輪，縱軸是離那一輪高點還差多少（對數刻度），標了數字的點是那一輪最低；粗線是這一輪。'
         '要保留的地方：只有五輪，一輪比一輪淺是過去的樣子，不能拿來推這一輪的底；這裡不換算成美元價位。2011 那輪的高點用 BTC 頂前後的資料，樣本很早期。只作讀值。',
      de='What it is: BTC\'s close divided by gold futures, each cycle lined up from its BTC ÷ gold peak as day 0, to show how deep and how long the fall was in gold terms. The dollar loses value; gold as the yardstick removes some of that. '
         'How to read it: one line per cycle; the y-axis is how far below that cycle\'s peak (log scale), labelled points are each cycle\'s low; the thick line is this cycle. '
         'Caveats: only five cycles, and each being shallower is what happened before, not a guide to this low; nothing here is converted to a dollar price. The 2011 cycle is very early data. A reading only.'))


# ── levels：主要買家的成本 ──
def _levels(L, I, dn, c):
    px = L['price']['bar']['c']; f = L.get('flows') or {}; lv = {x['key']: x['value'] for x in (L['cycle'].get('levels') or {}).get('levels') or []}
    R = []
    tr = (f.get('treasury') or {}).get('mstr') or {}
    if tr.get('cost'): R.append(('Strategy（MSTR）', 'Strategy (MSTR)', tr['cost'], '上市公司最大的持有者，%s 顆。' % N0(tr['btc']), 'The largest listed holder, %s BTC.' % N0(tr['btc'])))
    ec = f.get('etfcost') or {}
    if ec.get('cost'): R.append(('現貨 ETF（不含 GBTC）', 'Spot ETFs (ex GBTC)', ec['cost'], '每天淨流量 ÷ 收盤累計的平均成本，約 %s 萬顆。' % ('%.0f' % (ec['held'] / 1e4)), 'Average cost from daily flows ÷ close, about %sK BTC.' % N0(ec['held'] / 1e3)))
    for k, zh, en, nz, ne in (('act', '活躍投資人', 'Active investors', '扣掉長期不動的幣之後的平均成本。', 'Average cost excluding long-dormant coins.'),
                              ('tmm', '真實市場均值', 'True market mean', '活躍投資人成本的另一種算法。', 'Another take on active-investor cost.'),
                              ('sth', '短期持有者', 'Short-term holders', '持有未滿 155 天的幣的平均成本。', 'Average cost of coins held under 155 days.'),
                              ('rp', '全部持有者（已實現價格）', 'All holders (realized price)', '每顆幣上次移動時的價格平均。', 'Average price at which every coin last moved.'),
                              ('lth', '長期持有者', 'Long-term holders', '持有 155 天以上的幣的平均成本。', 'Average cost of coins held 155+ days.')):
        if lv.get(k): R.append((zh, en, lv[k], nz, ne))
    for m in ((L['onchain'].get('mining') or {}).get('models') or []):
        if m['name'] in ('S19 XP', 'S21'): R.append(('礦工 %s 關機價' % m['name'], 'Miners: %s shutdown' % m['name'], m['be'], '電價 $0.05 時付不起電費的價格。', 'The price below which it cannot cover $0.05 power.'))
    if len(R) < 5: return False
    R.sort(key=lambda r: -r[2]); under = [r for r in R if px < r[2]]
    rows = [dict(zh=zh, en=en, v=v, f='usd0', col='dn' if px < v else 'up', bar=max(2, min(100, px / v * 50)), mk=50,
                 nz=('現價比這個成本低 %.0f%%。' % ((1 - px / v) * 100) if px < v else '現價比這個成本高 %.0f%%。' % ((px / v - 1) * 100)) + nz,
                 ne=('Price is %.0f%% below this cost. ' % ((1 - px / v) * 100) if px < v else 'Price is %.0f%% above this cost. ' % ((px / v - 1) * 100)) + ne) for zh, en, v, nz, ne in R]
    md = _modes(c, '成本線與均線', 'Cost lines and averages')
    md.append(dict(mz='主要買家的成本', me='Main buyers\' costs', hz='成本高於現價的', he='Costs above price', hs=dict(v='%d／%d' % (len(under), len(R)), f='txt', ve='%d of %d' % (len(under), len(R))), list=dict(rows=rows),
      say=own([('在水下', 'Underwater', '%d／%d' % (len(under), len(R)), '%d of %d' % (len(under), len(R)), 'down' if len(under) > len(R) / 2 else 'neu',
                '收盤 %s，%s的成本都比現價高。' % (U(px), '、'.join(r[0] for r in under) or '沒有一群'),
                'At %s, %s all have costs above price.' % (U(px), ', '.join(r[1] for r in under) or 'no group')),
               ('最接近的', 'Closest', min(R, key=lambda r: abs(px / r[2] - 1))[0], min(R, key=lambda r: abs(px / r[2] - 1))[1], 'neu',
                '離現價最近的是%s（%s，%s）。' % (min(R, key=lambda r: abs(px / r[2] - 1))[0], U(min(R, key=lambda r: abs(px / r[2] - 1))[2]), S0((px / min(R, key=lambda r: abs(px / r[2] - 1))[2] - 1) * 100)),
                'Nearest to price: %s (%s, %s).' % (min(R, key=lambda r: abs(px / r[2] - 1))[1], U(min(R, key=lambda r: abs(px / r[2] - 1))[2]), S0((px / min(R, key=lambda r: abs(px / r[2] - 1))[2] - 1) * 100)))],
              '%d 群主要買家裡 %d 群在水下。' % (len(R), len(under)), '%d of %d main buyer groups are underwater.' % (len(under), len(R))),
      dz='這是什麼：幾群主要買家的平均成本放在同一張表：Strategy、現貨 ETF、活躍投資人、短期和長期持有者、全部持有者，還有兩代礦機的關機價。回答「誰在水下、誰快解套」。'
         '怎麼看：由高到低排，紅色是成本比現價高（在水下），綠色是比現價低；長條的中線是成本，長條短於中線代表現價低於成本，越短套得越深。'
         '要保留的地方：各家算法不同：Strategy 是公司公布的買進總成本，ETF 是用每天淨流量和收盤推算的，鏈上幾群是逐筆幣上次移動的價格；短期持有者成本這幾天被疑似搬錢包拉低（成本線卡第一條有扣掉後的數字）。只作讀值。',
      de='What it is: the average costs of the main buyer groups side by side: Strategy, spot ETFs, active investors, short- and long-term holders, all holders, plus the shutdown prices of two miner generations. It answers "who is underwater, who is close to break-even". '
         'How to read it: sorted from highest to lowest; red means the cost is above price (underwater), green below. The middle tick of each bar is the cost; a bar shorter than that means price is below it, and the shorter, the deeper the loss. '
         'Caveats: methods differ: Strategy reports its own purchase cost, the ETF figure is estimated from daily flows and closes, and the on-chain groups use the price each coin last moved at; the short-term holder cost has been pulled down by suspected wallet moves lately (the first line of the cost-lines card gives the adjusted figure). A reading only.'))


# ── pcr：25Δ 蝶式 ──
def _pcr(L, I, dn, c):
    p = (L.get('deriv') or {}).get('pcr') or {}; r = (L.get('deriv') or {}).get('rr25') or {}
    fl = r.get('fly') if r.get('fly') is not None else p.get('fly')
    if fl is None or not c.get('list'): return False
    H = [x[4] for x in (p.get('rows') or []) if len(x) > 4 and x[4] is not None]
    nz = '30 天期 25Δ 買權和賣權的隱含波動平均，比價平的高 %.1f 個百分點：數字越大，市場越怕往任一邊大動（不分漲跌）；和風險逆轉一起看，風險逆轉說怕哪一邊。' % fl
    ne = '30-day 25-delta call and put implied vol averaged, %.1f points above at-the-money: the bigger, the more the market fears a large move either way; read with the risk reversal, which says which way.' % fl
    if len(H) >= 20: nz += '2026/12/19 起累積，%d 天裡排第 %d 高。' % (len(H), 1 + sum(1 for h in H if h > fl)); ne += ' Collected since 2026-12-19; ranked %d of %d days.' % (1 + sum(1 for h in H if h > fl), len(H))
    else: nz += '2026/12/19 起每天累積，還沒有歷史可比。'; ne += ' Collected daily since 2026-12-19, no history to compare yet.'
    c['list']['rows'].append(dict(zh='25Δ 蝶式（怕大動的溢價）', en='25Δ butterfly (premium for big moves)', v=fl, f='n1', col='ink', nz=nz, ne=ne))


# ── miners：減半後的關機價 ──
def _miners(L, I, dn, c):
    mi = (L['onchain'].get('mining') or {}); ms = mi.get('models'); fs = (mi.get('fee_share_pct') or 1) / 100
    if not ms or not c.get('list'): return False
    k = 1 / ((1 - fs) / 2 + fs); nh = L['cycle'].get('next_halving_est') or '2028-04'
    pick = [m for m in ms if m['name'] in ('S21', 'S21 Pro', 'S23 Hydro')]
    c['list']['rows'].append(dict(zh='下次減半後的關機價（%s 前後）' % YM(nh), en='Shutdown prices after the next halving (around %s)' % nh[:7],
        v='／'.join(UK(m['be'] * k) for m in pick), f='txt', ve=' / '.join(UK(m['be'] * k) for m in pick),
        nz='%s：區塊獎勵減半、手續費照現在 %.1f%%、算力和難度不變時，同一批機器的關機價會變成現在的 %.2f 倍。算力會先掉、難度跟著降，實際不會整倍上去；全成本（折舊、人事）比只算電費高。' % ('／'.join(m['name'] for m in pick), fs * 100, k),
        ne='%s: with the block reward halved, fees at today\'s %.1f%% of revenue and hashrate and difficulty unchanged, the same machines\' shutdown prices become %.2f times today\'s. Hashrate would drop first and difficulty with it, so the real rise is smaller; all-in cost (depreciation, staff) is higher than power alone.' % (', '.join(m['name'] for m in pick), fs * 100, k)))


# ── cvdd：扣掉疑似搬錢包日 ──
def _cvdd(L, I, dn, c):
    x = I.get('cvdd_ex')
    if not x or not x.get('adj'): return False
    rec = [d for d in x['days'] if d['d'] >= '2026-01-01']
    _item(c, ('扣掉搬錢包', 'Ex wallet moves', U(x['adj']), U(x['adj']), 'neu',
              '%s 這幾天的幣天銷毀是平常的好幾倍，扣掉多出來的部分，CVDD 是 %s（原本 %s，差 %s），推高的幅度不大：CVDD 是從 2009 年起累計的，幾天的異常只佔 %.1f%%。' % (
                  '、'.join(MD(d['d']) for d in rec), U(x['adj']), U(x['cvdd']), U(x['cvdd'] - x['adj']), x['share']),
              'Coin-days destroyed on %s ran several times normal. Removing the excess gives CVDD %s (vs %s, %s lower); the lift is small because CVDD accumulates since 2009 and these days are %.1f%% of it.' % (
                  ', '.join(d['d'] for d in rec), U(x['adj']), U(x['cvdd']), U(x['cvdd'] - x['adj']), x['share'])), pos=1)


# ── rloss：回到前低附近 ──
def _rloss(L, I, dn, c):
    r = L['onchain'].get('rloss') or {}; lo = L['cycle'].get('low') or {}
    rows = r.get('rows') or []
    if not rows or not lo.get('price'): return False
    d0 = dn(lo['date']); low = next((x for x in rows if x[0] == d0), None)
    near = [x for x in rows if x[0] > d0 + 2 and x[1] <= lo['price'] * 1.03]
    if not low or not near: return False
    nm = [x for x in near if not (len(x) > 4 and x[4] == 2)]; mv = [x for x in near if len(x) > 4 and x[4] == 2]
    ed = lambda n: (dt.date(1970, 1, 1) + dt.timedelta(days=n)).isoformat()
    if nm:
        b = max(nm, key=lambda x: x[2])
        tz = '%s 之後收盤回到低點 3%% 以內 %d 天；扣掉疑似搬錢包日，最多的是 %s 的 %.1f 億美元，低點那天（%s）是 %.1f 億：%s。' % (MD(lo['date']), len(near), MD(ed(b[0])), b[2] / 100, MD(lo['date']), low[2] / 100, '認賠比低點那天少' if b[2] < low[2] else '認賠沒有比低點那天少')
        te = 'Since %s, price closed within 3%% of the low on %d days; excluding suspected wallet moves, the largest loss was $%.2fB on %s against $%.2fB on the low (%s): %s.' % (lo['date'], len(near), b[2] / 1e3, ed(b[0]), low[2] / 1e3, lo['date'], 'less than on the low' if b[2] < low[2] else 'not less than on the low')
    else:
        tz = '%s 之後收盤回到低點 3%% 以內 %d 天，都是疑似搬錢包日（%s），那幾天的虧損不拿來和低點那天比。' % (MD(lo['date']), len(near), '、'.join(MD(ed(x[0])) for x in mv))
        te = 'Since %s, price closed within 3%% of the low on %d days, all suspected wallet-move days (%s), so their losses are not compared with the low.' % (lo['date'], len(near), ', '.join(ed(x[0]) for x in mv))
    _item(c, ('回到前低附近', 'Back near the low', '%d 天' % len(near), '%d d' % len(near), 'neu', tz, te), pos=2)


# ── oi：前三大到期日的最大痛點 ──
def _oi(L, I, dn, c):
    ex = [e for e in (((L.get('deriv') or {}).get('options') or {}).get('expiries') or []) if isinstance(e, dict) and e.get('maxpain')]
    px = L['price']['bar']['c']
    if not ex: return False
    top = sorted(ex, key=lambda e: -e['oi'])[:3]; top.sort(key=lambda e: e['expiry'])
    _item(c, ('各到期的最大痛點', 'Max pain by expiry', '%d 個' % len(top), '%d' % len(top), 'neu',
              '未平倉最大的三個到期：' + '、'.join('%s %s（%s，佔 %.0f%%）' % (MD(e['expiry']), UK(e['maxpain']), S0((e['maxpain'] / px - 1) * 100), e['share']) for e in top) + '。最大痛點離現價很遠時參考價值低，不是價格目標。',
              'The three largest expiries: ' + '; '.join('%s %s (%s, %.0f%% of open interest)' % (e['expiry'], UK(e['maxpain']), S0((e['maxpain'] / px - 1) * 100), e['share']) for e in top) + '. Far from price, max pain means little; it is not a target.'), pos=2)


# ── book：掛單牆同時標顆數（改原本「最大賣牆／最大買牆」兩條，不另加）──
def _book(L, I, dn, c):
    import re
    ob = L.get('orderbook') or {}; w = ob.get('walls') or {}
    if not w.get('ask') or not w.get('bid'): return False
    NM = dict(binance='Binance', okx='OKX', okxswap='OKX 永續', kraken='Kraken', gate='Gate', mexc='MEXC', bybit='Bybit', coinbase='Coinbase')
    ex = [NM.get(k, k) for k, v in (ob.get('excluded_wide') or {}).items() if all(abs(float(n)) < 15 for n in re.findall(r'[\d.]+', str(v)))]
    co = lambda x: N0(x[1] * 1e6 / x[0])
    def fix(sy):
        for it in sy['items']:
            x = w['ask'][0] if it['kz'] == '最大賣牆' else w['bid'][0] if it['kz'] == '最大買牆' else None
            if not x: continue
            it['dz'] = it['dz'].replace('合計 $%dM' % round(x[1]), '合計 $%dM（約 %s 顆）' % (round(x[1]), co(x)), 1)
            it['de'] = it['de'] + ' About %s BTC.' % co(x)
            if it['kz'] == '最大買牆' and ex:
                it['dz'] += '寬範圍沒算 %s（API 只給近價那一段）。' % '、'.join(ex); it['de'] += ' The wide range leaves out %s (their APIs only return levels near price).' % ', '.join(ex)
    _item(c, fix)


# ── 新卡 dxyev：美元從 52 週高點回落 5% ──
def dxy_card(x, dn, thin):
    s90, b90, s30 = x['s90'], x['b90'], x['s30']; E = x['events']; drop = x['drop']
    act = [e for e in E if (dt.date.fromisoformat(x['date']) - dt.date.fromisoformat(e['d'])).days <= 90]
    items = [('現在', 'Now', '%.2f' % x['dxy'], '%.2f' % x['dxy'], 'neu',
              '%s 美元指數 %.2f，比 52 週高點 %.2f %s。' % (MD(x['date']), x['dxy'], x['hi52'], ('低 %.1f%%' % abs(x['dd'])) if x['dd'] < 0 else '持平'),
              'The dollar index is %.2f on %s, %s its 52-week high of %.2f.' % (x['dxy'], x['date'], ('%.1f%% below' % abs(x['dd'])) if x['dd'] < 0 else 'at', x['hi52'])),
             ('回落 %d%% 之後' % drop, 'After a %d%% fall' % drop, '%d／%d 次較高' % (round(s90['up'] * s90['n'] / 100), s90['n']), '%d of %d higher' % (round(s90['up'] * s90['n'] / 100), s90['n']), 'neu',
              '2011 年起美元從 52 週高點回落 %d%% 有 %d 次：BTC 之後 90 天較高 %d%%，中位數 %s、最差 %s；任一天是 %d%%、%s。30 天後較高只有 %d%%（最差 %s）。' % (
                  drop, s90['n'], s90['up'], S0(s90['med']), S0(s90['worst']), b90['up'], S0(b90['med']), s30['up'], S0(s30['worst'])),
              'Since 2011 the dollar fell %d%% from its 52-week high %d times: BTC was higher 90 days later %d%% of the time, median %s, worst %s; any day: %d%%, %s. After 30 days only %d%% (worst %s).' % (
                  drop, s90['n'], s90['up'], S0(s90['med']), S0(s90['worst']), b90['up'], S0(b90['med']), s30['up'], S0(s30['worst']))),
             ('最近一次', 'Latest', YM(E[-1]['d']), E[-1]['d'][:7], 'neu',
              '%s（美元 %.2f），之後 30 天 BTC %s、90 天 %s。' % (YMD(E[-1]['d']), E[-1]['dxy'], S0(E[-1]['r30']) if E[-1]['r30'] is not None else '—', S0(E[-1]['r90']) if E[-1]['r90'] is not None else '—'),
              '%s (dollar %.2f): BTC %s after 30 days, %s after 90.' % (E[-1]['d'], E[-1]['dxy'], S0(E[-1]['r30']) if E[-1]['r30'] is not None else '—', S0(E[-1]['r90']) if E[-1]['r90'] is not None else '—'))]
    if act: hz, he = '美元 %s 從高點回落 %d%%，90 天還沒走完：過去 %d 次之後 90 天都較高，但只有 %d 次。' % (MD(act[-1]['d']), drop, s90['n'], s90['n']), 'The dollar fell %d%% from its high on %s and the 90 days are still running; all %d past cases were higher 90 days on, but there are only %d.' % (drop, act[-1]['d'], s90['n'], s90['n'])
    else: hz, he = '美元離 52 週高點只差 %.1f%%，沒有回落 %d%% 的訊號。過去回落之後 90 天 BTC 都較高，但只有 %d 次。' % (abs(x['dd']), drop, s90['n']), 'The dollar is only %.1f%% below its 52-week high, no %d%% fall. Past falls were followed by higher BTC 90 days on, but there are only %d.' % (abs(x['dd']), drop, s90['n'])
    return dict(k='dxyev', sgn='美元指數', sgne='The dollar index', zh='美元從高點回落之後', en='After the dollar falls from its high', hz='美元指數離 52 週高點', he='Dollar index vs its 52-week high', hs=dict(v=x['dd'], f='pct1'), f='n2', rows=thin(x['rows'], 2), p=1, rng=1500,
      ser=[ser(2, zh='美元指數（DXY）', en='Dollar index (DXY)', col='c4', w=1.5)],
      marks=[dict(d=dn(e['d']), v=e['dxy'], col='up', up=0, zh='%s %s' % (YM(e['d']), S0(e['r90'])) if e['r90'] is not None else YM(e['d']), en='%s %s' % (e['d'][:7], S0(e['r90'])) if e['r90'] is not None else e['d'][:7]) for e in E if e['d'] >= '2014-01-01'],
      leg=[['up', '美元從 52 週高點回落 %d%% 的第一天（數字是 BTC 之後 90 天）' % drop, 'First day the dollar was %d%% below its 52-week high (BTC over the next 90 days)' % drop, 'ring']],
      src='ICE 美元指數（Yahoo）· ' + MD(x['date']), srce='ICE dollar index (Yahoo) · ' + x['date'], say=own(items, hz, he),
      dz='這是什麼：美元指數（DXY，美元對歐元、日圓等六種貨幣）從過去 52 週最高點回落 %d%% 的日子，和 BTC 之後 30、90 天的漲跌。讀者常把美元當成 BTC 的開關，這張看「美元明顯轉弱之後」過去發生了什麼。'
         '怎麼看：上格是 BTC，下格是美元指數，綠圈是每一次回落 %d%% 的第一天，旁邊數字是 BTC 之後 90 天；之後要美元再創 52 週新高，才算下一次。'
         '要保留的地方：2011 年起只有 %d 次，其中三次碰上 BTC 本來就在大漲（2011、2013、2017）；30 天後較高只有 %d%%，最差 %s；美元轉弱多半和降息、流動性一起來，不是單獨的原因。只作讀值。' % (drop, drop, s90['n'], s30['up'], S0(s30['worst'])),
      de='What it is: days when the dollar index (DXY, the dollar against six currencies incl. the euro and yen) fell %d%% below its 52-week high, and BTC over the next 30 and 90 days. People treat the dollar as BTC\'s switch; this shows what followed clear dollar weakness. '
         'How to read it: BTC above, the dollar index below; green circles mark the first day of each %d%% fall, labelled with BTC 90 days later. The dollar must make a new 52-week high before the next one counts. '
         'Caveats: only %d cases since 2011, three during BTC bull runs anyway (2011, 2013, 2017); only %d%% were higher after 30 days (worst %s); dollar weakness usually comes with rate cuts and liquidity, not on its own. A reading only.' % (drop, drop, s90['n'], s30['up'], S0(s30['worst'])))
