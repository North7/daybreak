# -*- coding: utf-8 -*-
"""2026-12-25 上網找的三個指標的卡（資料和取捨見 pipeline/new_1225.py）：strc 買盤頁「機構」、ibsi 同一段、loan 槓桿頁「槓桿」。"""
from say_data import own

MD = lambda s: '%d/%d' % (int(s[5:7]), int(s[8:10]))
YMD = lambda s: s.replace('-', '/')
I = lambda v: format(int(round(v)), ',')
S = lambda v: '%s%d%%' % ('+' if v > 0 else '−' if v < 0 else '', abs(v))
ser = lambda c, **k: dict(c=c, **k)


def strc(x, dn):
    w = x['weeks']; hi, mid, lo = (w.get(k) or dict(n=0, med=0, none=0) for k in ('hi', 'mid', 'lo')); gap = 100 - x['v']; low = x['v5'] < 95
    lb = x['last_buy']; act = lambda n: ('買 %s 顆' if n > 0 else '賣 %s 顆') % I(abs(n)); acte = lambda n: ('bought %s BTC' if n > 0 else 'sold %s BTC') % I(abs(n))
    items = [('現在', 'Now', '$%.2f' % x['v'], '$%.2f' % x['v'], 'down' if low else 'neu',
              '%s 收 $%.2f，%s。這 60 天最低 $%.2f（%s），歷來最低 $%.2f（%s）。' % (MD(x['date']), x['v'], '比面額低 %.1f%%' % gap if gap > .05 else '在面額以上', x['lo60'][1], MD(x['lo60'][0]), x['lo'][1], YMD(x['lo'][0])),
              'It closed at $%.2f on %s, %s. The 60-day low is $%.2f (%s); the all-time low is $%.2f (%s).' % (x['v'], x['date'], '%.1f%% under par' % gap if gap > .05 else 'at or above par', x['lo60'][1], x['lo60'][0], x['lo'][1], x['lo'][0])),
             ('最近買了多少', 'Recent buying', ('買 ' if x['buy28'] > 0 else '賣 ' if x['buy28'] < 0 else '') + I(abs(x['buy28'])) + ' 顆', ('+' if x['buy28'] > 0 else '−' if x['buy28'] < 0 else '') + I(abs(x['buy28'])) + ' BTC', 'neu',
              '近 4 週淨%s，最近一次公告 %s %s。總共持有 %s 顆。' % (act(x['buy28']), MD(lb[0]), act(lb[1]), I(x['hold'])), 'Net over four weeks it %s; the latest filing (%s) %s. It holds %s BTC.' % (acte(x['buy28']), lb[0], acte(lb[1]), I(x['hold']))),
             ('價格低的時候', 'When it trades low', '%d／%d 週沒買' % (lo['none'], lo['n']), '%d of %d weeks: no buying' % (lo['none'], lo['n']), 'neu',
              '前一週平均低於 $95 的 %d 週，有 %d 週沒買或在賣；$99 以上的 %d 週只有 %d 週沒買，中位數一週買 %s 顆；$95–$99 中位數 %s 顆。' % (lo['n'], lo['none'], hi['n'], hi['none'], I(hi['med']), I(mid['med'])),
              'In the %d weeks after it averaged under $95, Strategy bought nothing or sold in %d. Above $99, only %d of %d weeks had no buying and the median week was %s BTC; between $95 and $99 it was %s BTC.' % (lo['n'], lo['none'], hi['none'], hi['n'], I(hi['med']), I(mid['med'])))]
    hz, he = (('STRC 近 5 天平均 $%.1f，離面額還遠：最大買家靠它籌錢買幣的路不順。' % x['v5'], 'STRC averaged $%.1f over five days, well under par: the biggest buyer\'s funding route is not working well.' % x['v5']) if low else
              ('STRC 回到 $%.1f，最大買家靠它籌錢的路又通了一些，但近 4 週只買 %s 顆。' % (x['v'], I(x['buy28'])) if 0 < x['buy28'] < 5000 else 'STRC $%.1f，離面額不遠，最大買家靠它籌錢的路是通的。' % x['v'],
               'STRC is back at $%.1f, so the biggest buyer\'s funding route is reopening, but it bought only %s BTC in four weeks.' % (x['v'], I(x['buy28'])) if 0 < x['buy28'] < 5000 else 'STRC is at $%.1f, close to par: the biggest buyer\'s funding route is open.' % x['v']))
    f0 = x['rows'][0][0]
    return dict(k='strc', zh='STRC 優先股：Strategy 還籌得到錢買幣嗎', en='STRC preferred stock: can Strategy still raise money to buy?', hz='STRC 收盤價（面額 $100）', he='STRC close (par $100)',
      src='Strategy · ' + MD(x['date']), srce='Strategy · ' + x['date'], say=own(items, hz, he),
      modes=[dict(mz='價格', me='Price', f='usd2', rows=x['rows'], p=1, rng=0, npc=1, dom=[int(x['lo'][1] // 5) * 5 - 5, 102], ser=[ser(2, zh='STRC', en='STRC', col='c5', w=1.7)],
                  refs=[dict(v=100, col='k2', solid=1, zh='面額 $100', en='Par $100'), dict(v=95, col='dn', zh='$95：低於這裡多半沒買', en='$95: mostly no buying below')],
                  marks=[dict(d=dn(x['lo'][0]), v=x['lo'][1], col='dn', up=0, zh='%s $%.1f' % (MD(x['lo'][0]), x['lo'][1]), en='%s $%.1f' % (x['lo'][0][5:], x['lo'][1]))]),
             dict(mz='每次買賣多少 BTC', me='BTC bought or sold', hz='公告的買賣（顆）', he='Disclosed trades (BTC)', f='sbtc', rows=[r for r in x['rows'] if r[3] is not None], p=1, rng=0, npc=1,
                  ser=[ser(3, zh='買進（負的是賣出）', en='Bought (negative: sold)', t='bar', bw=5), ser(2, hide=1, zh='STRC', en='STRC', f='usd2')], refs=[dict(v=0, col='k2', solid=1)])],
      dz='這是什麼：STRC 是 Strategy 發行的優先股，面額 100 美元、按月付息。Strategy 是這一輪買最多 BTC 的公司，STRC 的價格在 100 附近時，它可以發新的 STRC 換錢買幣；價格掉得離 100 很遠，這條路就不好走。'
         '怎麼看：「價格」看它離 100 多遠；「每次買賣多少 BTC」是公司公告的買賣，記在公告那天。mNAV 看的是發普通股划不划算，這張看的是另一條籌錢的路。'
         '要保留的地方：STRC %s 才上市，只碰過一次熊市；它跌的時候 BTC 多半也在跌，沒買不一定是因為籌不到錢。Strategy 也可以發普通股或賣幣籌錢。只說買盤的來源，不拿來判斷底部。' % YMD(x['rows'] and _iso(f0)),
      de='What it is: STRC is a preferred stock issued by Strategy with a $100 par value and monthly dividends. Strategy bought the most bitcoin this cycle. With STRC near 100 it can sell new shares to fund purchases; far below 100, that route gets hard. '
         'How to read it: "Price" shows the distance from 100; "BTC bought or sold" shows disclosed trades on their filing dates. mNAV asks whether selling common stock pays; this covers the other funding route. '
         'Caveats: STRC has traded only since %s and through one bear market. BTC usually falls when it does, so a week without buying is not always a funding problem. Strategy can also sell common stock or coins. It describes a source of demand, not a bottom.' % _iso(f0))


def _iso(n):
    import datetime as dt
    return (dt.date(1970, 1, 1) + dt.timedelta(days=int(n))).isoformat()


def loan(x, dn):
    h, e = x['hi30'], x['ev']; fell = x['debt'] / x['debt_hi'][1] - 1; tp = h[0] == x['top'][0]
    items = [('現在', 'Now', '%.1f%%' % x['v'], '%.1f%%' % x['v'], 'neu',
              '每 100 美元的 BTC 抵押品平均借了 %.0f 美元（%s）。平均來說，BTC 要再跌約 %d%% 才會碰到 %d%% 的強平線。' % (x['v'], MD(x['date']), x['buf'], x['lltv']),
              'Borrowers owe $%.0f per $100 of bitcoin collateral on average (%s). On average BTC would have to fall about %d%% more to reach the %d%% liquidation line.' % (x['v'], x['date'], x['buf'], x['lltv'])),
             ('最近最緊的一天', 'Tightest recent day', '%.1f%%' % h[1], '%.1f%%' % h[1], 'neu',
              '%s 升到 %.1f%%%s，平均只差約 %d%% 就到強平線。' % (MD(h[0]), h[1], '，是 2025 年以來最高' if tp else '', h[2]), 'It reached %.1f%% on %s%s, about %d%% from the liquidation line on average.' % (h[1], h[0], ', the highest since 2025' if tp else '', h[2])),
             ('借款總額', 'Total borrowed', '%.1f 億美元' % (x['debt'] / 100), '$%sM' % I(x['debt']), 'neu',
              '比 %s 的 %.1f 億美元%s %d%%；還款和強平都會讓它變小，這裡分不出來。' % (MD(x['debt_hi'][0]), x['debt_hi'][1] / 100, '少' if fell < 0 else '多', abs(round(fell * 100))), '%d%% %s the $%sM of %s. Repayment and liquidation both shrink it; this data cannot separate them.' % (abs(round(fell * 100)), 'below' if fell < 0 else 'above', I(x['debt_hi'][1]), x['debt_hi'][0])),
             ('過去升到高處之後', 'After past highs', '%d／%d 次較高' % (e['up'], e['n']), '%d of %d higher' % (e['up'], e['n']), 'neu',
              '2025 年起借款成數升進最高一成（%.1f%% 以上）有 %d 次，30 天後 BTC 有 %d 次較高、最差 %s：看不出方向。' % (x['th'], e['n'], e['up'], S(e['worst'])), 'Since 2025 the ratio entered its top tenth (%.1f%% and up) %d times; BTC was higher 30 days later in %d, the worst being %s: no clear direction.' % (x['th'], e['n'], e['up'], S(e['worst'])))]
    calm = x['v'] < x['th']
    hz = ('鏈上用 BTC 借錢的人緩過來了：平均借款成數從 %s 的 %.0f%% 降到 %.0f%%，離強平還有約 %d%% 的跌幅。' % (MD(h[0]), h[1], x['v'], x['buf'])) if calm and h[1] >= x['th'] else ('平均借款成數 %.0f%%，離強平還有約 %d%% 的跌幅。' % (x['v'], x['buf'])) if calm else ('鏈上用 BTC 借錢的人偏緊：平均借款成數 %.0f%%，再跌約 %d%% 就到強平線。' % (x['v'], x['buf']))
    he = ('On-chain bitcoin borrowers have room again: the average loan-to-value fell from %.0f%% on %s to %.0f%%, about %d%% away from liquidation.' % (h[1], h[0], x['v'], x['buf'])) if calm and h[1] >= x['th'] else ('The average loan-to-value is %.0f%%, about %d%% away from liquidation.' % (x['v'], x['buf'])) if calm else ('On-chain bitcoin borrowers are stretched: the average loan-to-value is %.0f%%, about %d%% from liquidation.' % (x['v'], x['buf']))
    return dict(k='loan', zh='拿 BTC 抵押借錢的人，離強平多遠', en='Borrowers against BTC: how far from liquidation?', hz='平均借款成數（借款 ÷ 抵押品）', he='Average loan-to-value',
      src='DefiLlama（Morpho）· ' + MD(x['date']), srce='DefiLlama (Morpho) · ' + x['date'], say=own(items, hz, he),
      # dom 寫死刻度：強平線離資料遠，自動刻度不會把它畫出來
      modes=[dict(mz='借款成數', me='Loan-to-value', f='p1', rows=x['rows'], p=1, rng=0, npc=1, dom=[int(min(r[2] for r in x['rows']) // 5) * 5 - 5, 90], ser=[ser(2, zh='借款 ÷ 抵押品', en='Debt ÷ collateral', col='c5', w=1.7)],
                  refs=[dict(v=x['lltv'], col='dn', solid=1, zh='強平線 %d%%' % x['lltv'], en='Liquidation %d%%' % x['lltv']), dict(v=x['med'], col='k2', zh='2025 年起中位數 %.0f%%' % x['med'], en='Median since 2025: %.0f%%' % x['med'])],
                  marks=[dict(d=dn(x['top'][0]), v=x['top'][1], col='dn', up=1, zh='%s %.1f%%' % (MD(x['top'][0]), x['top'][1]), en='%s %.1f%%' % (x['top'][0][5:], x['top'][1]))]),
             dict(mz='借了多少錢', me='Total borrowed', hz='借款總額（百萬美元）', he='Total borrowed ($M)', f='usdM', rows=x['rows'], p=1, rng=0, npc=1, ser=[ser(3, zh='借款總額', en='Total borrowed', col='c3', w=1.7)])],
      dz='這是什麼：有人不想賣 BTC，就把它押在鏈上的借貸協議借美元穩定幣。這張看最大的兩個池（Morpho 在 Base 和以太坊上的 cbBTC 池）平均借了抵押品的幾 %。BTC 跌，抵押品變小，這個比例就升高；升到 86% 會被強制賣出抵押的 BTC。'
         '怎麼看：離 86% 那條線越近，越多人快被強平；之後比例掉下來，代表有人還錢、補抵押或已經被強平。清算地圖、未平倉量看的是期貨，這張看的是借貸。'
         '要保留的地方：這是平均，借得最多的那些人會先出事；池子裡也有少數借款的強平線不是 86%；資料從 2025 年起，沒有上一次熊底可以對照。只作讀值。',
      de='What it is: holders who do not want to sell can pledge BTC to an on-chain lender and borrow dollar stablecoins. This tracks the two largest pools (Morpho\'s cbBTC pools on Base and Ethereum) and how much is borrowed against the collateral on average. When BTC falls the collateral shrinks and the ratio rises; at 86% the pledged BTC is sold by force. '
         'How to read it: the closer to the 86% line, the more borrowers are near liquidation. A drop afterwards means people repaid, added collateral or were liquidated. The liquidation map and open interest cover futures; this covers loans. '
         'Caveats: it is an average, so the most indebted borrowers go first; a small part of the pools uses other liquidation lines; the data starts in 2025, with no earlier bear low to compare. A reading only.')


def ibsi(x, dn):
    p, u, b = x['prev'], x['up'], x['base']; ch = x['sh'] / p[1] - 1
    wan = lambda v: '%.1f 萬顆' % (v / 1e4); k = lambda v: '%.0fK BTC' % (v / 1e3)
    items = [('最新一期', 'Latest', '%s股' % ('%.0f 萬' % (x['sh'] * 100)), '%.1fM shares' % x['sh'], 'neu',
              '%s 結算有 %.0f 萬股被放空，約當 %s BTC，%s。比上一期（%s）%s %d%%。' % (MD(x['date']), x['sh'] * 100, wan(x['btc']), '2024 年上市以來最多' if x['peak'] else '%d 期裡排第 %d 多' % (x['n'], x['rank']), MD(p[0]), '多' if ch >= 0 else '少', abs(round(ch * 100))),
              '%.1fM shares were sold short at the %s settlement, worth about %s, %s. That is %d%% %s than the previous reading (%s).' % (x['sh'], x['date'], k(x['btc']), 'the most since the 2024 launch' if x['peak'] else 'rank %d of %d readings' % (x['rank'], x['n']), abs(round(ch * 100)), 'more' if ch >= 0 else 'less', p[0])),
             ('放空大增之後', 'After big increases', '%d／%d 次較高' % (u['up'], u['n']), '%d of %d higher' % (u['up'], u['n']), 'neu',
              '增加最多的四分之一，30 天後 BTC 中位數 %+.1f%%；任一期是 %+.1f%%（%d 期裡 %d 期較高）。差不多，看不出方向。' % (u['med'], b['med'], b['n'], b['up']),
              'After the quarter of readings with the biggest increases, the median 30-day BTC change was %+.1f%%, against %+.1f%% for any reading (%d of %d higher). No clear direction.' % (u['med'], b['med'], b['up'], b['n']))]
    hz = 'IBIT 被放空的股數%s，兩週%s %d%%；裡面有避險和套利，不能直接當成看空。' % ('創上市以來新高' if x['peak'] else '離最高的 %.0f 萬股還有距離' % (x['pk'][1] * 100), '多了' if ch >= 0 else '少了', abs(round(ch * 100)))
    he = 'IBIT short interest %s, %s %d%% in two weeks. It includes hedges and arbitrage, so it is not a plain bearish bet.' % ('is at a record' if x['peak'] else 'is below its %.1fM-share peak' % x['pk'][1], 'up' if ch >= 0 else 'down', abs(round(ch * 100)))
    return dict(k='ibsi', zh='IBIT 放空餘額：有多少人在放空貝萊德 ETF', en='IBIT short interest', hz='放空股數約當 BTC', he='Shares sold short, in BTC', f='btc0', rows=x['rows'], p=1, rng=0, npc=1,
      ser=[ser(2, zh='約當 BTC', en='In BTC', t='bar', bw=6, col='c5'), ser(3, hide=1, zh='百萬股', en='Million shares', f='n1')],
      src='FINRA · ' + MD(x['date']), srce='FINRA · ' + x['date'], say=own(items, hz, he),
      dz='這是什麼：IBIT 是貝萊德的比特幣現貨 ETF，也是最大的一檔。放空餘額是借來賣掉、還沒買回的股數，這裡用每股含幣量（約 0.00057 顆）換算成幾顆 BTC。'
         '怎麼看：柱子越高，放空的部位越大。增加有三種可能：看跌、替手上的部位避險、賣 ETF 同時買期貨或選擇權賺價差，這份資料分不出來。CME 持倉和「扣掉基差的 ETF 流量」可以幫忙判斷是不是套利。'
         '要保留的地方：FINRA 每月只公布兩次，而且晚約 8 個工作天，最新一根不是今天的狀況；2024 年才有資料。只作讀值。',
      de='What it is: IBIT is BlackRock\'s spot bitcoin ETF, the largest one. Short interest is the number of borrowed shares sold and not yet bought back, converted here at about 0.00057 BTC per share. '
         'How to read it: taller bars mean larger short positions. An increase can mean bearish bets, hedges on existing holdings, or arbitrage against futures or options, and this data cannot separate them. CME positioning and ETF flows net of the basis trade help judge the arbitrage part. '
         'Caveats: FINRA publishes twice a month, about eight business days late, so the latest bar is not today\'s position; data starts in 2024. A reading only.')
