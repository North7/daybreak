# -*- coding: utf-8 -*-
"""2026-12-07 參考圖調查的「便宜的視圖」（使用者：「可以加到現有卡上的視圖 也一起做」）。
都是同一個讀數換個方式看（layout.py 的拆卡規則），沒有自己的看法，加在現有卡上：
  cvdd    對照 Delta Price（另一條長期地板模型，bv_views.delta）；對照平衡價格（bv_views.bal，2026-12-09 加）
  agecost 1–3 個月（買家成本換一組幣齡，bv_views.c13）
  floors  常動的幣虧多少（五層地板背後的讀數，bv_views.awl）
  lqv     佔未平倉（清算量換單位：除以當天未平倉的美元價值）
  tk      Coinbase vs Binance（現貨主動買賣拆交易所，deriv.taker 的第 4、5 欄）
沒做的：月度報酬（格子卡，不能加圖）、礦工（清單卡）的算力價格歷史；價格和 DVOL 的相關（換了讀數，要自己的回測，另開卡才合規則）。"""
from say_data import own

ser = lambda c, **k: dict(c=c, **k)
U = lambda v: '$' + format(int(round(v)), ',')
P1 = lambda v: '%.1f%%' % v
S1 = lambda v: ('%+.1f%%' % v).replace('-', '−')
K1 = lambda v: ('%+.1f 萬顆' % (v / 10)).replace('-', '−')
KE = lambda v: ('%+.1fK BTC' % v).replace('-', '−')
YM = lambda d: d[:7].replace('-', '/')


def _modes(c, mz, me):   # 沒有視圖的卡：把卡片本身變成第一個視圖
    if not c.get('modes'): c['modes'] = [dict(mz=mz, me=me)]
    return c['modes']


def apply(L, dn, X):
    o = L.get('onchain') or {}; d = L.get('deriv') or {}; bv = o.get('bvv') or {}; done = []

    # ── cvdd：對照 Delta Price ──
    de, c = bv.get('delta'), X.get('cvdd')
    if de and c and c.get('modes') and de.get('rows'):
        dm = {r[0]: r[1] for r in de['rows']}; cr = (o.get('bvx') or {}).get('cvdd', {}).get('rows') or []
        rows = [[r[0], r[3], r[1], dm.get(r[0])] for r in cr if dm.get(r[0])]
        lo = de['lows']; mn, mx = min(w['mn'] for w in lo), max(w['mn'] for w in lo)
        c['modes'].append(dict(mz='對照 Delta Price', me='Against Delta Price', hz='Delta Price', he='Delta Price', one=1, f='usd0', log=1, rng=0, hero=2, rows=rows,
          ser=[ser(1, zh='BTC 價格', en='BTC price', col='ink', w=1.3, op=.7), ser(2, zh='CVDD', en='CVDD', col='c5', w=1.6), ser(3, zh='Delta Price', en='Delta Price', col='c3', w=1.8)],
          marks=[dict(d=dn(w['d']), v=w['px'], on=0, col='c3', up=0, zh='%s %.2f 倍' % (YM(w['d']), w['mn']), en='%s %.2f×' % (w['d'][:7], w['mn'])) for w in lo],
          leg=[['c3', '歷次熊底前後 30 天，價格最接近 Delta Price 時是它的幾倍', 'Closest price ÷ Delta Price within 30 days of each bear low', 'ring']],
          say=own([('Delta Price', 'Delta Price', U(de['v']), U(de['v']), 'neu',
                    'Delta Price %s，價格是它的 %.2f 倍；一年前 %s。歷次熊底前後 30 天最接近時是它的 %.2f–%.2f 倍（%s）。' % (U(de['v']), de['r'], U(de['v365']), mn, mx, '、'.join('%s %.2f' % (YM(w['d']), w['mn']) for w in lo)),
                    'Delta Price is %s and price is %.2f times it; a year ago it was %s. Within 30 days of past bear lows the closest was %.2f–%.2f times (%s).' % (U(de['v']), de['r'], U(de['v365']), mn, mx, ', '.join('%s %.2f' % (w['d'][:7], w['mn']) for w in lo)))],
                  'Delta Price %s：比 CVDD 低的另一條長期地板，價格還在它的 %.2f 倍，歷次熊底最接近時 %.2f–%.2f 倍。' % (U(de['v']), de['r'], mn, mx),
                  'Delta Price %s, another long-run floor below CVDD: price is %.2f times it, against %.2f–%.2f times at the closest point of past bear lows.' % (U(de['v']), de['r'], mn, mx)),
          dz='Delta Price＝已實現價格減平均價格（市值從 2009 年起的平均），Willy Woo 和 David Puell 2019 年提出的長期地板模型。和 CVDD 一樣是事後找出來、讓過去低點落在附近的線，但算法不同，可以互相對照：兩條都在價格下面時，看價格離哪一條近。2020/03 那次是單日崩跌，最接近時還在 1.47 倍。只作讀值。',
          de='Delta Price is realized price minus average price (the average market cap since 2009), a long-run floor model proposed by Willy Woo and David Puell in 2019. Like CVDD it was found after the fact so past lows sit near it, but it is computed differently, so the two can be compared: with both below price, see which one price is nearer. The March 2020 low was a one-day crash and only got to 1.47 times. A reading only.'))
        done.append('cvdd')

    # ── cvdd：對照平衡價格（2026-12-09 Glassnode 週報「Balanced 是更深的地板」→ 使用者：「兩個都加」）──
    ba, c = bv.get('bal'), X.get('cvdd')
    if ba and c and c.get('modes') and ba.get('rows'):
        bm = {r[0]: r[1] for r in ba['rows']}; cr = (o.get('bvx') or {}).get('cvdd', {}).get('rows') or []
        rows = [[r[0], r[3], r[1], bm.get(r[0])] for r in cr if bm.get(r[0])]
        lo = ba['lows']; mn, mx = min(w['mn'] for w in lo), max(w['mn'] for w in lo); und = [w for w in lo if w['mn'] < 1]
        c['modes'].append(dict(mz='對照平衡價格', me='Against Balanced Price', hz='平衡價格', he='Balanced Price', one=1, f='usd0', log=1, rng=0, hero=2, rows=rows,
          ser=[ser(1, zh='BTC 價格', en='BTC price', col='ink', w=1.3, op=.7), ser(2, zh='CVDD', en='CVDD', col='c5', w=1.6), ser(3, zh='平衡價格', en='Balanced Price', col='c4', w=1.8)],
          marks=[dict(d=dn(w['d']), v=w['px'], on=0, col='c4', up=0, **({} if w['d'][:4] == '2020' else dict(zh='%s %.2f 倍' % (YM(w['d']), w['mn']), en='%s %.2f×' % (w['d'][:7], w['mn'])))) for w in lo],   # 2020/03 只畫圈：標籤和 2018/12 撞在一起（倍數寫在說明裡）
          leg=[['c4', '歷次熊底前後 30 天，價格最接近平衡價格時是它的幾倍', 'Closest price ÷ Balanced Price within 30 days of each bear low', 'ring']],
          say=own([('平衡價格', 'Balanced Price', U(ba['v']), U(ba['v']), 'neu',
                    '平衡價格 %s，價格是它的 %.2f 倍；30 天前 %s、一年前 %s。歷次熊底前後 30 天最接近時是它的 %.2f–%.2f 倍（%s），%d 次跌到它下面。' % (U(ba['v']), ba['r'], U(ba['v30']), U(ba['v365']), mn, mx, '、'.join('%s %.2f' % (YM(w['d']), w['mn']) for w in lo), len(und)),
                    'Balanced Price is %s and price is %.2f times it; it was %s thirty days ago and %s a year ago. Within 30 days of past bear lows the closest was %.2f–%.2f times (%s); %d of them went below it.' % (U(ba['v']), ba['r'], U(ba['v30']), U(ba['v365']), mn, mx, ', '.join('%s %.2f' % (w['d'][:7], w['mn']) for w in lo), len(und)))],
                  '平衡價格 %s：比 CVDD 低的另一條熊底線，價格還在它的 %.2f 倍，歷次熊底最接近時 %.2f–%.2f 倍。' % (U(ba['v']), ba['r'], mn, mx),
                  'Balanced Price %s, another bear-low line below CVDD: price is %.2f times it, against %.2f–%.2f times at the closest point of past bear lows.' % (U(ba['v']), ba['r'], mn, mx)),
          dz='平衡價格（Balanced Price）＝已實現價格減「轉移價格」，David Puell 2019 年提出。轉移價格是每顆幣被移動時的「放了幾天 × 當時價格」累計起來，平均到整段歷史，和 CVDD 用的是同一份原料。'
             '過去幾次熊底，價格跌到這條線附近：2015/01、2018/12、2022/11 都碰到或跌破，2020/03 單日崩跌只到 1.19 倍。它和 CVDD 一樣是事後找出來的線，只作讀值。',
          de='Balanced Price is realized price minus "transferred price", proposed by David Puell in 2019. Transferred price adds up "days held × price at the time" for every coin as it moves, averaged over the whole history: the same ingredient as CVDD. '
             'At past bear lows price came to this line: January 2015, December 2018 and November 2022 reached or broke it, while the one-day crash of March 2020 only got to 1.19 times. Like CVDD it was found after the fact. A reading only.'))
        done.append('cvdd·bal')

    # ── agecost：1–3 個月 ──
    cc, c = bv.get('c13'), X.get('agecost')
    if cc and c and c.get('modes') and cc.get('rows'):
        cm = {r[0]: r[1] for r in cc['rows']}; m0 = c['modes'][0]; rows = [list(r[:2]) + [cm.get(r[0])] for r in m0['rows']]
        c['modes'].append(dict(   # 放最後：前面的視圖編號（舊網址、運營截圖的 m）不動
mz='1–3 個月', me='1–3 months', hz='1–3 個月前買家的成本', he='Cost of buyers from 1–3 months ago', hero=1, one=1, f='usd0', rows=[r for r in rows if r[2]],
          ser=[ser(1, zh='BTC 價格', en='BTC price', col='ink', w=1.3, op=.7), ser(2, zh='持有 1–3 個月的成本', en='Cost of coins held 1–3 months', col='ac', w=2)],
          say=own([('1–3 個月的成本', 'Cost, 1–3 months', U(cc['v']), U(cc['v']), 'neu',
                    '1–3 個月前買的人平均成本 %s，價格%s %s，已經 %d 天%s。反彈到這條線附近，這批人會想解套。' % (U(cc['v']), '高出' if cc['above'] else '低了', P1(abs(cc['gap'])), cc['run'], '在上面' if cc['above'] else '在下面'),
                    'Buyers from 1–3 months ago paid %s on average; price is %s %s, for %d days. A rebound toward this line is where they may sell to break even.' % (U(cc['v']), P1(abs(cc['gap'])), 'above' if cc['above'] else 'below', cc['run']))],
                  '1–3 個月前買的人成本 %s，價格%s %s。' % (U(cc['v']), '高出' if cc['above'] else '低了', P1(abs(cc['gap']))),
                  'Buyers from 1–3 months ago paid %s; price is %s %s.' % (U(cc['v']), P1(abs(cc['gap'])), 'above' if cc['above'] else 'below'))))
        done.append('agecost')

    # ── floors：常動的幣虧多少 ──
    aw, c = bv.get('awl'), X.get('floors')
    if aw and c and aw.get('rows'):
        ms = _modes(c, '每顆幣一樣', 'Unweighted'); lw = aw['lows']
        ms.append(dict(mz='常動的幣虧多少', me='Awake supply at a loss', hz='常動的幣在虧損的比例', he='Awake-weighted supply at a loss', f='p1', p=1, npc=1, hero=0, rows=aw['rows'], bands=[], one=0,
          ser=[ser(2, zh='常動的幣在虧損的比例', en='Awake supply at a loss', col='dn', w=1.6)],
          refs=[dict(v=min(w['v'] for w in lw), col='k2', zh='歷次熊底最低 %s' % P1(min(w['v'] for w in lw)), en='Lowest at past bear lows: %s' % P1(min(w['v'] for w in lw)))],
          marks=[dict(d=dn(w['d']), v=w['v'], col='c5', up=1, zh='%s %s' % (YM(w['d']), P1(w['v'])), en='%s %s' % (w['d'][:7], P1(w['v']))) for w in lw],
          leg=[['c5', '歷次熊底前後 10 天的最高', 'Highest within 10 days of each bear low', 'ring']],
          say=own([('現在', 'Now', P1(aw['v']), P1(aw['v']), 'neu',
                    '常動的幣有 %s 在虧損（30 天內最高 %s，30 天前 %s），2012 年以來第 %.0f 百分位。歷次熊底：%s；最高紀錄 %s 的 %s。' % (P1(aw['v']), P1(aw['hi30']), P1(aw['v30']), aw['pct'], '、'.join('%s %s' % (YM(w['d']), P1(w['v'])) for w in lw), YM(aw['hi']['d']), P1(aw['hi']['v'])),
                    '%s of awake-weighted supply is at a loss (30-day high %s, %s thirty days ago), the %.0f percentile since 2012. Past bear lows: %s; the record was %s in %s.' % (P1(aw['v']), P1(aw['hi30']), P1(aw['v30']), aw['pct'], ', '.join('%s %s' % (w['d'][:7], P1(w['v'])) for w in lw), P1(aw['hi']['v']), aw['hi']['d'][:7]))],
                  '常動的幣 30 天內最多 %s 在虧損，和歷次熊底（%s–%s）同一級。' % (P1(aw['hi30']), P1(min(w['v'] for w in lw)), P1(max(w['v'] for w in lw))),
                  'Up to %s of awake-weighted supply was at a loss in the past 30 days, on a par with past bear lows (%s–%s).' % (P1(aw['hi30']), P1(min(w['v'] for w in lw)), P1(max(w['v'] for w in lw)))),
          dz='五層地板背後的讀數：用 Bitview 的 awake 加權（還常移動的幣算得重，久放不動的幾乎不算），現在有多少比例的幣在虧損。地板就是這個比例到自己歷史最糟 5%–0.1% 時的價格。圓圈是歷次熊底前後 10 天的最高。'
             '要保留的地方：高讀數代表痛，不代表已經到底；2015 年 8 月的最高紀錄在 1 月低點之後半年。只作讀值。',
          de='The reading behind the five floors: the share of supply at a loss under Bitview\'s awake weighting (coins that still move weigh more, long-idle coins barely count). The floors are the prices at which this share would hit its worst 5%–0.1% in history. Circles mark the highest within 10 days of each bear low. '
             'Caveats: a high reading means pain, not that the bottom is in; the August 2015 record came half a year after the January low. A reading only.'))
        done.append('floors')

    # ── lqv：佔未平倉 ──
    c = X.get('lqv'); oh = (d.get('oi_hist') or {}).get('rows') or []
    if c and c.get('modes') and oh:
        om = {r[0]: (r[1], r[2]) for r in oh if r[1] and r[2]}; src = c.get('rows') or c['modes'][0].get('rows') or []
        rows = []
        for r in src:
            q = om.get(r[0])
            if q and r[2] is not None and r[3] is not None: rows.append([r[0], r[1], round((abs(r[2]) + abs(r[3])) * 1e6 / (q[1] * 1e3 * q[0]) * 100, 3)])
        if len(rows) > 200:
            vs = sorted(x[2] for x in rows); n = len(vs); last = rows[-1]; top = sorted(rows, key=lambda x: -x[2])[:5]; m30 = max(rows[-30:], key=lambda x: x[2])
            pct = lambda v: round(sum(1 for x in vs if x < v) / n * 100)
            c['modes'].append(dict(mz='佔未平倉', me='Share of open interest', hz='當天清算 ÷ 未平倉', he='Liquidations ÷ open interest, daily', f='p2', hero=0, rows=rows, p=1, tf='sqrt', zones=[], refs=[],
              ser=[ser(2, zh='多空清算合計 ÷ 未平倉', en='Long + short liquidations ÷ open interest', t='bar', col='c5')],
              marks=[dict(d=x[0], v=x[2], col='c5', up=1, zh='%s %.2f%%' % (YM(_iso(x[0])), x[2]), en='%s %.2f%%' % (_iso(x[0])[:7], x[2])) for x in top],
              leg=[['c5', '圓圈：比例最高的五天', 'Circles: the five highest days', 'ring']],
              say=own([('近 30 天最大', 'Largest in 30 days', '%.2f%%' % m30[2], '%.2f%%' % m30[2], 'neu',
                        '%s 清算掉的部位是當天未平倉的 %.2f%%，有資料以來第 %d 百分位；今天 %.2f%%。比金額更能和過去比：未平倉越來越大，同樣的金額現在只算小洗。' % (_iso(m30[0]).replace('-', '/'), m30[2], pct(m30[2]), last[2]),
                        'On %s liquidations were %.2f%% of that day\'s open interest, the %d percentile on record; today %.2f%%. This compares better with the past than dollar totals, since open interest keeps growing.' % (_iso(m30[0]), m30[2], pct(m30[2]), last[2]))],
                      '近 30 天最大一天的清算是未平倉的 %.2f%%（第 %d 百分位）。' % (m30[2], pct(m30[2])), 'The largest day in 30 days liquidated %.2f%% of open interest (the %d percentile).' % (m30[2], pct(m30[2])))))
            done.append('lqv')

    # ── tk：Coinbase vs Binance ──
    c = X.get('tk'); t = d.get('taker') or {}
    if c and t.get('bn') and c.get('rows') and len(c['rows'][-1]) >= 6:
        ms = _modes(c, '現貨與永續', 'Spot and perpetuals'); cb, bn = t['cb'], t['bn']
        ms.append(dict(mz='Coinbase vs Binance', me='Coinbase vs Binance', hz='Coinbase 30 天合計', he='Coinbase, 30-day sum', f='kbtc', hero=0, zones=[], leg=[],
          ser=[ser(4, zh='Coinbase（美國）30 天', en='Coinbase (US), 30 days', col='c3', w=1.6), ser(5, zh='Binance 30 天', en='Binance, 30 days', col='c5', w=1.5)],
          refs=[dict(v=0, col='k2', solid=1), dict(v=cb['med'] / 1e3, col='c3', zh='Coinbase 的常態', en='Coinbase, typical'), dict(v=bn['med'] / 1e3, col='c5', zh='Binance 的常態', en='Binance, typical')],
          say=own([('Coinbase', 'Coinbase', K1(cb['d30'] / 1e3), KE(cb['d30'] / 1e3), 'neu',
                    'Coinbase 現貨 30 天主動買減主動賣 %s 顆，2021 年以來%s（常態 %s 顆）；Binance %s 顆，第 %d 百分位（常態 %s 顆）。' % (format(cb['d30'], '+,').replace('-', '−'), '最低' if cb['pct'] == 0 else '第 %d 百分位' % cb['pct'], format(cb['med'], '+,').replace('-', '−'), format(bn['d30'], '+,').replace('-', '−'), bn['pct'], format(bn['med'], '+,').replace('-', '−')),
                    'Coinbase spot taker buys minus sells over 30 days: %s BTC, %s since 2021 (typical %s); Binance %s BTC, the %d percentile (typical %s).' % (format(cb['d30'], '+,'), 'the lowest' if cb['pct'] == 0 else 'the %d percentile' % cb['pct'], format(cb['med'], '+,'), format(bn['d30'], '+,'), bn['pct'], format(bn['med'], '+,')))],
                  '現貨的主動賣%s：Coinbase 30 天第 %d 百分位、Binance 第 %d 百分位。' % ('主要在美國這一側' if cb['pct'] < bn['pct'] - 20 else '在 Binance 這一側' if bn['pct'] < cb['pct'] - 20 else '兩邊差不多', cb['pct'], bn['pct']),
                  'Spot taker selling is %s: Coinbase at the %d percentile over 30 days, Binance at the %d.' % ('mostly on the US side' if cb['pct'] < bn['pct'] - 20 else 'mostly on Binance' if bn['pct'] < cb['pct'] - 20 else 'similar on both', cb['pct'], bn['pct'])),
          dz='把現貨拆成兩家：Coinbase 是美國的買賣（機構、ETF 發行商的經紀商也在這裡），Binance 是全球散戶和亞洲的。兩家各自和自己的常態（虛線，中位數）比。Coinbase 只有 BTC/USD 一個交易對。只作讀值。',
          de='Spot split into two venues: Coinbase is US trading (where institutions and ETF issuers\' brokers trade too), Binance is global retail and Asia. Compare each with its own typical level (dashed, the median). Coinbase covers the BTC/USD pair only. A reading only.'))
        done.append('tk')
    return done


def _iso(n):
    import datetime as dt
    return (dt.date(1970, 1, 1) + dt.timedelta(days=n)).isoformat()
