# -*- coding: utf-8 -*-
"""2026-12-07 參考圖調查的「便宜的視圖」（使用者：「可以加到現有卡上的視圖 也一起做」）。
都是同一個讀數換個方式看（layout.py 的拆卡規則），沒有自己的看法，加在現有卡上：
  mvrvb   月線 Z（collect.py G1a2 onchain.mvzm，2026-12-11 加）
  cvdd    對照 Delta Price（另一條長期地板模型，bv_views.delta）；對照平衡價格（bv_views.bal，2026-12-09 加）；月線綠柱（bv_more cvdd.green，2026-12-11 加）
  agecost 1–3 個月（買家成本換一組幣齡，bv_views.c13）
  floors  常動的幣虧多少（五層地板背後的讀數，bv_views.awl）；常動的資金虧多少（bv_views.awc，_awc，2026-12-21 加）
  lqv     佔未平倉（清算量換單位：除以當天未平倉的美元價值）
  tk      Coinbase vs Binance（現貨主動買賣拆交易所，deriv.taker 的第 4、5 欄）
  rupl    美元金額（bv_ideas.ulusd，2026-12-13 加）；每次跌破之後（oc_data 的 _eps，2026-12-14 加）
  qexp    結構性和操作性（bv_ideas.qsplit，2026-12-13 加）；誰在搬（_qwho：對得到的交易所搬移 vs 其餘，2026-12-21 加）
  svol    加上 ETF（_volx：vol_etf.py，2026-12-24 加）
  rcliq   翻正時離底多遠（_bleed：rc_bleed.py，2026-12-22 加）
沒做的：月度報酬（格子卡，不能加圖）；算力價格歷史 2026-12-13 另開卡 hashp（sell_data）；價格和 DVOL 的相關（換了讀數，要自己的回測，另開卡才合規則）。"""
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

    # ── cvdd：月線綠柱（2026-12-11 有人回我們「等 CVDD 月線出綠柱」，看過回測後使用者：「做」；bv_more.py cvdd.green）──
    gq, c = ((o.get('bvx') or {}).get('cvdd') or {}).get('green'), X.get('cvdd')
    if gq and c and c.get('modes') and len(gq.get('mons') or []) > 60:
        ms = gq['mons']; cur = gq['cur']; fs = gq['firsts']; dn_ = gq['done']; W = gq['win']
        X2 = lambda v: '%.2f 倍' % v; XE = lambda v: '%.2f×' % v; MD = lambda d_: '%d/%d' % (int(d_[5:7]), int(d_[8:10]))
        thm = None
        if cur['th']:
            k_ = ms.index(cur); thm = min(ms[k_ - W:k_], key=lambda m_: m_['x'])
        rest = [m_ for m_ in dn_ if not m_['first'] and m_['y1'] is not None]
        rows = [[m_['dn'], m_['x'], m_['th'], m_['px']] for m_ in ms]
        spans = [dict(a=m_['a'], b=m_['dn'] + 1, col='up', op=.12 if m_['open'] else .3, **(dict(zh='進行中', en='In progress') if m_['open'] else {})) for m_ in ms if m_['g']]
        marks = [dict(d=m_['dn'], v=m_['x'], col='up', up=0, zh='%s 第一根' % YM(m_['m']), en='%s first' % m_['m']) for m_ in fs]
        fz = '、'.join(YM(m_['m']) for m_ in fs); fe = ', '.join(m_['m'] for m_ in fs)
        wz = '、'.join('%d%%' % abs(m_['worst']) for m_ in fs if m_['worst'] is not None); yz = '、'.join(S1(m_['y1']).replace('.0', '') for m_ in fs if m_['y1'] is not None)
        if cur['open'] and cur['g']:
            hz_ = '%d 月還沒收，照目前價格會亮這一輪第一根綠柱：月收盤離 CVDD 比過去 4 年任何一個月底都近。前 %d 輪第一根（%s）亮完之後，一年內最多再跌 %s，一年後都比當時高。' % (int(cur['m'][5:]), len(fs), fz, wz) if cur['first'] else '%d 月還沒收，照目前價格會再亮一根綠柱。' % int(cur['m'][5:])
            he_ = '%s is not closed yet, but at the current price it would light this cycle\'s first green bar: the monthly close nearer CVDD than at any month-end in four years. After the first bar of each of the past %d cycles (%s), price fell at most another %s within a year and was higher a year later every time.' % (cur['m'], len(fs), fe, wz.replace('、', ', ')) if cur['first'] else '%s is not closed yet; at the current price it would light another green bar.' % cur['m']
        elif cur['open']:
            hz_ = '%d 月還沒收；月底收在 %s 以下（照今天的 CVDD）才會亮綠柱。' % (int(cur['m'][5:]), U(gq['cut'])) if gq['cut'] else '這個月還沒收。'
            he_ = '%s is not closed yet; a month-end close below %s (on today\'s CVDD) would light a green bar.' % (cur['m'], U(gq['cut'])) if gq['cut'] else 'This month is not closed yet.'
        elif cur['g']:
            hz_, he_ = '%s 月收盤亮了綠柱：比過去 4 年任何一個月底都貼近 CVDD。' % YM(cur['m']), 'The %s close lit a green bar: nearer CVDD than any month-end in four years.' % cur['m']
        else:
            hz_ = '上個月收盤是 CVDD 的 %s，要低於過去 4 年最低的 %s 才會亮綠柱。' % (X2(cur['x']), X2(cur['th'])) if cur['th'] else '月線綠柱'
            he_ = 'Last month closed at %s CVDD; a green bar needs a close below the four-year low of %s.' % (XE(cur['x']), XE(cur['th'])) if cur['th'] else 'Monthly green bars'
        items = []
        if cur['th']:
            cv_ = ('進行中：會亮' if cur['g'] else '進行中：沒亮') if cur['open'] else ('亮了' if cur['g'] else '沒亮')
            ce_ = ('In progress: lit' if cur['g'] else 'In progress: not lit') if cur['open'] else ('Lit' if cur['g'] else 'Not lit')
            items.append(('這個月' if cur['open'] else '上個月', 'This month' if cur['open'] else 'Last month', cv_, ce_, 'neu',
                          '%s收盤 %s，是 CVDD（%s）的 %s；過去 %d 個月月底最低是 %s 的 %s。%s' % ('%s 還沒收，照 %s ' % (YM(cur['m']), MD(cur['d'])) if cur['open'] else '%s ' % YM(cur['m']), U(cur['px']), U(cur['cv']), X2(cur['x']), W, YM(thm['m']), X2(thm['x']),
                              ('照今天的 CVDD，月底收在 %s 以下就會亮。' % U(gq['cut'])) if cur['open'] and gq['cut'] else ''),
                          '%s%s is %s CVDD (%s); the lowest month-end of the past %d months was %s in %s.%s' % ('%s is not closed; the %s close of ' % (cur['m'], cur['d'][5:].replace('-', '/')) if cur['open'] else 'The %s close of ' % cur['m'], U(cur['px']), XE(cur['x']), U(cur['cv']), W, XE(thm['x']), thm['m'],
                              (' On today\'s CVDD, a month-end close below %s lights it.' % U(gq['cut'])) if cur['open'] and gq['cut'] else '')))
        if fs:
            items.append(('每一輪第一根', 'First bar of each cycle', '%d 輪' % len(fs), '%d cycles' % len(fs), 'neu',
                          '%s 各是那一輪第一根綠柱。月收盤之後一年內最多再跌 %s（收盤價），一年後 %s。%s同一輪後面又亮的 %d 根，一年後 %s 到 %s。' % (fz, wz, yz,
                              '2018/11 早了一個月，最低收盤在 12/15；' if any(m_['m'] == '2018-11' for m_ in fs) else '', len(rest), S1(min(m_['y1'] for m_ in rest)).replace('.0', ''), S1(max(m_['y1'] for m_ in rest)).replace('.0', '')) if rest else '%s 各是那一輪第一根綠柱，之後一年內最多再跌 %s，一年後 %s。' % (fz, wz, yz),
                          '%s each lit the first green bar of their cycle. After the month-end close price fell at most another %s (closes) within a year and was %s a year later.%s The %d later bars in the same cycles were %s to %s a year on.' % (fe, wz.replace('、', ', '), yz.replace('、', ', '),
                              ' November 2018 came a month early; the lowest close was on Dec 15.' if any(m_['m'] == '2018-11' for m_ in fs) else '', len(rest), S1(min(m_['y1'] for m_ in rest)).replace('.0', ''), S1(max(m_['y1'] for m_ in rest)).replace('.0', '')) if rest else '%s each lit the first green bar of their cycle.' % fe))
        c['modes'].append(dict(mz='月線綠柱', me='Monthly green bars', hz='月收盤是 CVDD 的幾倍', he='Month-end close ÷ CVDD', f='x2', log=1, rng=0, p=3, npc=1, hero=0, rows=rows,
          ser=[ser(1, zh='月收盤 ÷ CVDD', en='Month-end close ÷ CVDD', col='c5', w=1.8), ser(2, zh='之前 %d 個月的最低' % W, en='Lowest of the prior %d months' % W, col='k2', dash='4 3', w=1)],
          refs=[dict(v=1, col='dn', zh='CVDD', en='CVDD')], spans=spans, marks=marks,
          leg=[['up', '綠柱：月收盤低於之前 4 年最低', 'Green bar: month-end close below the prior four-year low', 'box']],
          say=own(items, hz_, he_),
          dz='這是什麼：每個月最後一天的收盤是 CVDD 的幾倍（實線，上面一格是價格）。虛線是之前 %d 個月（約一次減半週期）月底的最低倍數；月收盤低於它，代表價格比過去 4 年任何一個月底都更貼近 CVDD，那個月就標綠柱。只用當時以前的資料，不是看著過去的底畫的線。'
             '怎麼看：綠柱要等那個月收完才算數，不會提早告訴你底在哪，底通常已經在那個月裡。這個月還沒收時先用最新一天，綠柱畫淡、標「進行中」。'
             '要保留的地方：外面常見的畫法是固定一條下軌（例如 −0.05），月收盤跌破就標綠。照標準 CVDD，各輪底部的月收盤離它一輪比一輪近（2015/01 高出 46%%、2022/12 高出 8%%），固定線只能事後對齊，所以這裡改成跟自己過去 4 年比。'
             '48 個月也是看過結果才選的：改成 36 個月，2026/02、06、11 會多亮三次，之後又跌了 27%%–36%%。2011 年那一輪資料不夠 4 年，2020/03 單日崩跌沒有亮。只有三輪，只作讀值。' % W,
          de='What it is: each month-end close as a multiple of CVDD (solid line, with price in the panel above). The dashed line is the lowest month-end multiple of the prior %d months (about one halving cycle); a close below it means price is nearer CVDD than at any month-end in four years, and that month gets a green bar. It uses only data available at the time, not a line drawn to fit past bottoms. '
             'Reading it: a green bar counts only once the month closes, so it does not call the low in advance; the low is usually already inside that month. While the month is open the latest day is used, and the bar is drawn faint and marked "in progress". '
             'Caveats: a common version draws a fixed lower band (such as −0.05) and marks months that close below it. On standard CVDD each cycle\'s bottom month closed nearer the line than the last (46%% above in January 2015, 8%% in December 2022), so a fixed band only fits in hindsight; this version compares with its own past four years instead. '
             'The 48-month window was also chosen after seeing the results: with 36 months it would also have lit in February, June and November 2026, followed by further falls of 27%%–36%%. The 2011 cycle lacks four years of data, and the one-day crash of March 2020 did not light. Only three cycles; a reading only.' % W))
        done.append('cvdd·green')

    # ── mvrvb：月線 Z（2026-12-11 Jeffrey 更正他等的綠柱是 MVRV-Z，Ken 問「月收什麼價格會觸發」→ 使用者：「加」；collect.py G1a2 → onchain.mvzm）──
    zq, c = o.get('mvzm'), X.get('mvrvb')
    if zq and c and c.get('modes') and len(zq.get('mons') or []) > 60:
        ms = zq['mons']; cur = zq['cur']; fs = zq['firsts']; lw = zq['lows']; ZL = zq['line']
        Z2 = lambda v: ('%.2f' % v).replace('-', '−'); MD = lambda d_: '%d/%d' % (int(d_[5:7]), int(d_[8:10]))
        dn13 = [m_ for m_ in zq['done'] if m_['m'] >= '2013' and m_['y1'] is not None]
        rows = [[m_['dn'], m_['z'], m_['px']] for m_ in ms]
        spans = [dict(a=m_['a'], b=m_['dn'] + 1, col='up', op=.12 if m_['open'] else .3, **(dict(zh='進行中', en='In progress') if m_['open'] else {})) for m_ in ms if m_['g']]
        marks = [dict(d=m_['dn'], v=m_['z'], col='up', up=0, zh='%s 第一根' % YM(m_['m']), en='%s first' % m_['m']) for m_ in fs]
        fz = '、'.join(YM(m_['m']) for m_ in fs); fe = ', '.join(m_['m'] for m_ in fs)
        wz = '、'.join('%d%%' % abs(m_['worst']) for m_ in fs if m_['worst'] is not None); yz = '、'.join(S1(m_['y1']).replace('.0', '') for m_ in fs if m_['y1'] is not None)
        lz = '、'.join('%s %s' % (YM(w['m']), Z2(w['z'])) for w in lw); le = ', '.join('%s %s' % (w['m'], Z2(w['z'])) for w in lw)
        cutz = '月底收在 %s 以下才算（Z 0 就是已實現價格 %s，Z 每 0.1 約 %s）' % (U(zq['cut']), U(zq['cut0']), U(zq['per01']))
        cute = 'it counts only if the month closes below %s (Z 0 is the realized price, %s; each 0.1 of Z is about %s)' % (U(zq['cut']), U(zq['cut0']), U(zq['per01']))
        mo = int(cur['m'][5:])
        if cur['open'] and cur['g'] and cur.get('first'):
            hz_ = '%d 月還沒收，照 %s 的 Z %s，會亮這一輪第一根綠柱；%s。前 %d 輪第一根（%s）之後一年內最多再跌 %s，一年後都比當時高。' % (mo, MD(cur['d']), Z2(cur['z']), cutz, len(fs), fz, wz)
            he_ = '%s is not closed yet; at the %s Z of %s it would light this cycle\'s first green bar, but %s. After the first bar of each of the past %d cycles (%s), price fell at most another %s within a year and was higher a year later every time.' % (cur['m'], cur['d'][5:].replace('-', '/'), Z2(cur['z']), cute, len(fs), fe, wz.replace('、', ', '))
        elif cur['open'] and cur['g']:
            hz_, he_ = '%d 月還沒收，照 %s 的 Z %s 會再亮一根綠柱；%s。' % (mo, MD(cur['d']), Z2(cur['z']), cutz), '%s is not closed yet; at the %s Z of %s it would light another green bar, but %s.' % (cur['m'], cur['d'][5:].replace('-', '/'), Z2(cur['z']), cute)
        elif cur['open']:
            hz_ = '%d 月還沒收，%s 的 Z 是 %s，還在 %s 上面；月底收在 %s 以下才會亮綠柱（照今天的已實現價格和標準差）。' % (mo, MD(cur['d']), Z2(cur['z']), Z2(ZL), U(zq['cut']))
            he_ = '%s is not closed yet; Z on %s is %s, still above %s. A month-end close below %s would light a green bar (on today\'s realized price and spread).' % (cur['m'], cur['d'][5:].replace('-', '/'), Z2(cur['z']), Z2(ZL), U(zq['cut']))
        elif cur['g']:
            hz_, he_ = '%s 月底 Z %s，亮了綠柱（低於 %s）。' % (YM(cur['m']), Z2(cur['z']), Z2(ZL)), 'The %s month-end Z was %s, a green bar (below %s).' % (cur['m'], Z2(cur['z']), Z2(ZL))
        else:
            hz_, he_ = '上個月底 Z %s，低於 %s 才會亮綠柱。' % (Z2(cur['z']), Z2(ZL)), 'Last month-end Z was %s; a green bar needs a close below %s.' % (Z2(cur['z']), Z2(ZL))
        items = [('這個月' if cur['open'] else '上個月', 'This month' if cur['open'] else 'Last month',
                  (('進行中：會亮' if cur['g'] else '進行中：沒亮') if cur['open'] else ('亮了' if cur['g'] else '沒亮')), (('In progress: lit' if cur['g'] else 'In progress: not lit') if cur['open'] else ('Lit' if cur['g'] else 'Not lit')), 'neu',
                  '%sZ %s（收盤 %s）。照今天的已實現價格和標準差，月底收在 %s 以下 Z 會低於 %s，收在 %s 以下 Z 低於 0（價格跌破已實現價格）；Z 每 0.1 約 %s。月中先碰到線不算，要看月底。' % (
                      '%s 還沒收，照 %s ' % (YM(cur['m']), MD(cur['d'])) if cur['open'] else '%s 月底 ' % YM(cur['m']), Z2(cur['z']), U(cur['px']), U(zq['cut']), Z2(ZL), U(zq['cut0']), U(zq['per01'])),
                  '%sZ is %s (close %s). On today\'s realized price and spread, a month-end close below %s puts Z under %s, and below %s puts it under 0 (price below realized price); each 0.1 of Z is about %s. Touching the line mid-month does not count; only the month-end does.' % (
                      '%s is not closed; on %s ' % (cur['m'], cur['d'][5:].replace('-', '/')) if cur['open'] else 'At the end of %s ' % cur['m'], Z2(cur['z']), U(cur['px']), U(zq['cut']), Z2(ZL), U(zq['cut0']), U(zq['per01'])))]
        if fs:
            items.append(('每一輪第一根', 'First bar of each cycle', '%d 輪' % len(fs), '%d cycles' % len(fs), 'neu',
                          '%s 各是那一輪第一根綠柱，月底之後一年內最多再跌 %s（收盤價），一年後 %s。2013 年以來亮過的 %d 個月，一年後 %d 個比當時高（%s 到 %s）。' % (
                              fz, wz, yz, len(dn13), sum(1 for m_ in dn13 if m_['y1'] > 0), S1(min(m_['y1'] for m_ in dn13)).replace('.0', ''), S1(max(m_['y1'] for m_ in dn13)).replace('.0', '')),
                          '%s each lit the first green bar of their cycle; after the month-end close price fell at most another %s (closes) within a year and was %s a year later. Of the %d months lit since 2013, %d were higher a year on (%s to %s).' % (
                              fe, wz.replace('、', ', '), yz.replace('、', ', '), len(dn13), sum(1 for m_ in dn13 if m_['y1'] > 0), S1(min(m_['y1'] for m_ in dn13)).replace('.0', ''), S1(max(m_['y1'] for m_ in dn13)).replace('.0', ''))))
        items.append(('各輪月底最低', 'Lowest month-end each cycle', Z2(lw[-1]['z']), Z2(lw[-1]['z']), 'neu',
                      '%s：一輪比一輪淺。−0.05 這條線是看著過去的底畫的，這一輪如果又比上一輪淺，月底可能一直到不了線下。' % lz,
                      '%s: shallower every cycle. The −0.05 line was drawn by looking at past bottoms; if this cycle is shallower again, month-ends may never get below it.' % le))
        c['modes'].append(dict(mz='月線 Z', me='Monthly Z', hz='每個月底的 MVRV Z', he='MVRV Z at each month-end', one=0, f='n2', log=0, rng=0, p=2, npc=1, hero=0, rows=rows, dom=[-0.6, 2],   # 只看底部：頂部（最高 9.5）截掉，−0.05 和 0 兩條線才分得開
          src='CoinMetrics', srce='CoinMetrics',
          ser=[ser(1, zh='月底 MVRV Z', en='Month-end MVRV Z', col='c5', w=1.8)],
          refs=[dict(v=0, col='k2'), dict(v=ZL, col='up', zh='%s 綠柱線' % Z2(ZL), en='%s green-bar line' % Z2(ZL))],   # 兩條線只差 0.05，0 不標字免得疊在一起（圖例說明）
          spans=spans, marks=marks,
          leg=[['up', '綠柱：月底 Z 低於 %s' % Z2(ZL), 'Green bar: month-end Z below %s' % Z2(ZL), 'box'], ['k2', '0：價格等於已實現價格', '0: price at realized price', 'dash']],
          say=own(items, hz_, he_),
          dz='這是什麼：MVRV Z＝（市值 − 已實現市值）÷ 市值的標準差（用到當天為止的全部歷史），意思是「價格離全體平均成本有多遠，換算成和平常相比的倍數」。0 就是價格剛好等於已實現價格，負的代表整體在賠。這裡每個月只取最後一天（實線，上面一格是價格），月底 Z 低於 %s 的月份標綠柱。縱軸只畫到 2，牛市頂部截掉了，這個檢視看的是底部。'
             '怎麼看：綠柱要等那個月收完才算數，月中先碰到線不算。這個月還沒收時先用最新一天，綠柱畫淡、標「進行中」。'
             '要保留的地方：%s 這條線取自外面常見的 TradingView 圖，是看著過去的底畫的。各輪月底最低一輪比一輪淺（%s），所以固定線越來越難碰到。各家的 Z 算法不同（已實現市值、標準差的取法），同一天差 0.1 很常見，這裡是 CoinMetrics 的數字自己算。2020/03 單日崩跌，月底沒有亮。只作讀值。' % (Z2(ZL), Z2(ZL), lz),
          de='What it is: MVRV Z = (market cap − realized cap) ÷ the standard deviation of market cap (over all history up to that day): how far price sits from the average cost of all holders, scaled against its usual swings. 0 means price equals the realized price; below 0 holders are at a loss overall. Only the last day of each month is used (solid line, with price in the panel above), and months closing below %s get a green bar. The axis stops at 2, cutting off bull-market tops: this view is about bottoms. '
             'Reading it: a green bar counts only once the month closes; touching the line mid-month does not count. While the month is open the latest day is used, and the bar is drawn faint and marked "in progress". '
             'Caveats: the %s line comes from a widely shared TradingView chart and was drawn by looking at past bottoms. Each cycle\'s lowest month-end is shallower than the last (%s), so a fixed line gets harder to reach. Sources compute Z differently (realized cap and the spread), so a gap of 0.1 on the same day is common; these are our own numbers from CoinMetrics. The one-day crash of March 2020 did not light at month-end. A reading only.' % (Z2(ZL), Z2(ZL), le)))
        done.append('mvrvb·mz')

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
    try:
        if _awc(bv.get('awc'), X.get('floors'), dn): done.append('floors awc')
    except Exception as e: print('  views5 floors awc:', str(e)[:120])
    try:
        if _bleed(((L.get('flows') or {}).get('rc_liq') or {}).get('bleed'), X.get('rcliq'), dn): done.append('rcliq bleed')
    except Exception as e: print('  views5 rcliq bleed:', str(e)[:120])
    try:
        if _volx(d.get('vol_etf'), X.get('svol'), dn): done.append('svol etf')
    except Exception as e: print('  views5 svol etf:', str(e)[:120])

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
    if c and not (t.get('bn') and c.get('rows') and len(c['rows'][-1]) >= 6) and c.get('_dvm'):
        ms = _modes(c, '現貨與永續', 'Spot and perpetuals'); ms.append(c.pop('_dvm'))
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
        dvm = c.pop('_dvm', None)   # 2026-12-12 現貨與永續 7 天分歧（buy_data.c_tk 算好）
        if dvm: ms.append(dvm)
        done.append('tk')

    # ── 2026-12-13 回覆 session 轉來的點子（chart-ideas.md 第 1、11 則；bv_ideas.py）──
    bvi = o.get('bvi') or {}
    u, c = bvi.get('ulusd'), X.get('rupl')
    if u and c and len(u.get('rows') or []) > 500:   # rupl：未實現虧損的美元金額。顏色：全部 dn、長期 c4、短期 c5
        ms = _modes(c, '佔市值', 'Share of market cap'); pk = {p_['y']: p_ for p_ in u['peaks']}; nw, p22 = pk['now'], pk['2022']
        B = lambda v: '%s 億美元' % format(int(round(v * 10)), ','); BE = lambda v: '$%.0fB' % v
        ms.append(dict(mz='美元金額', me='In dollars', hz='帳面虧損（十億美元）', he='Unrealized loss ($B)', f='n1', rng=0, rows=u['rows'], p=1, hero=0,
          ser=[ser(2, zh='全部', en='All holders', col='dn', w=1.7), ser(3, zh='長期持有者', en='Long-term holders', col='c4', w=1.3), ser(4, zh='短期持有者', en='Short-term holders', col='c5', w=1.1)],
          marks=[dict(d=dn(p_['d']), v=p_['v'], col='dn', up=1, zh='%s 峰值 %s' % (YM(p_['d']), BE(p_['v'])), en='%s peak %s' % (p_['d'][:7], BE(p_['v']))) for p_ in u['peaks'] if p_['y'] in ('2018', '2022', 'now')],
          say=own([('現在', 'Now', B(u['v']), BE(u['v']), 'neu', '帳面虧損 %s（%s），其中長期持有者 %s、短期 %s；30 天前 %s。' % (B(u['v']), u['date'][5:].replace('-', '/'), B(u['lth']), B(u['sth']), B(u['v30'])),
                    'Unrealized loss is %s (%s): %s for long-term holders and %s for short-term; %s 30 days ago.' % (BE(u['v']), u['date'], BE(u['lth']), BE(u['sth']), BE(u['v30']))),
                   ('和上一輪比', 'Against the last cycle', '%.1f 倍' % (nw['v'] / p22['v']), '%.1fx' % (nw['v'] / p22['v']), 'neu',
                    '這一輪最高 %s（%s），2022 年最高 %s（%s）、2018 年 %s。金額是 2022 年的 %.1f 倍，但那天的價格也是 2022 年峰值那天的 %.1f 倍，市值跟著大；佔市值的比例看第一個視圖，絕對金額不能直接說「比 2022 慘幾倍」。' % (B(nw['v']), YM(nw['d']), B(p22['v']), YM(p22['d']), B(pk['2018']['v']), nw['v'] / p22['v'], nw['px'] / p22['px']),
                    'This cycle peaked at %s (%s), against %s in 2022 (%s) and %s in 2018. That is %.1f times 2022 in dollars, but price that day was also %.1f times the price on the 2022 peak day, so market cap is larger too; the first view shows it as a share of market cap, so the dollar figure alone does not say "how many times worse than 2022".' % (BE(nw['v']), nw['d'][:7], BE(p22['v']), p22['d'][:7], BE(pk['2018']['v']), nw['v'] / p22['v'], nw['px'] / p22['px']))],
                  '帳面虧損 %s，%s是長期持有者的；這一輪最高 %s，是 2022 年峰值的 %.1f 倍，但價格也是當時的 %.1f 倍，比例上沒有金額看起來那麼誇張。' % (B(u['v']), '大部分' if u['lth'] > u['v'] / 2 else '一半以下', B(nw['v']), nw['v'] / p22['v'], nw['px'] / p22['px']) if nw['v'] / p22['v'] < nw['px'] / p22['px'] * 1.3 else '帳面虧損 %s，%s是長期持有者的；這一輪最高 %s，是 2022 年峰值的 %.1f 倍，價格只是當時的 %.1f 倍，比例上也比較重。' % (B(u['v']), '大部分' if u['lth'] > u['v'] / 2 else '一半以下', B(nw['v']), nw['v'] / p22['v'], nw['px'] / p22['px']),
                  'Unrealized loss is %s, %s held by long-term holders; this cycle peaked at %s, %.1f times the 2022 peak, with price %.1f times higher than then%s.' % (BE(u['v']), 'mostly' if u['lth'] > u['v'] / 2 else 'under half', BE(nw['v']), nw['v'] / p22['v'], nw['px'] / p22['px'], ', so as a share it is less dramatic than the dollar figure' if nw['v'] / p22['v'] < nw['px'] / p22['px'] * 1.3 else ', so it is heavier as a share too')),
          dz='所有還沒賣、成本比現價高的幣，帳面一共虧了多少美元（Bitview），拆成長期持有者（持有 155 天以上）和短期持有者。大家轉貼的「浮虧幾千億」就是這個數字。市值變大了，絕對金額會跟著變大，跟過去比請看第一個視圖的「佔市值」。',
          de='How many dollars all unsold coins with a cost above today\'s price are down on paper (Bitview), split into long-term holders (155+ days) and short-term holders. This is the "hundreds of billions underwater" figure people share. As market cap grows the dollar amount grows with it, so compare with the past using the first view, the share of market cap.'))
        done.append('rupl')
    c = X.get('rupl'); ep_ = c.pop('_eps', None) if c else None
    if ep_:   # 2026-12-14 每次跌破已實現價格之後（oc_data 算好），接在「美元金額」後面
        _modes(c, '佔市值', 'Share of market cap').append(ep_); done.append('rupl eps')

    # ── sx：照賣壓進出 vs 一直持有（stage_viz._sx_trend，2026-12-15 加；Murphy 12/15 公開帖 BRS 趨勢策略的對照）──
    c = X.get('sx'); T = ((L.get('chips') or {}).get('stress') or {}).get('trend')
    if c and T and T.get('rows') and not c.get('na'):
        XM = lambda v: ('%.1f 倍' % v) if v < 100 else ('%d 倍' % round(v)); XE = lambda v: ('%.1fx' % v) if v < 100 else ('%dx' % round(v))
        PC = lambda v: ('%+d%%' % v).replace('-', '−'); MD = lambda v: ('%d%%' % round(v)).replace('-', '−')
        DZ = lambda d: '%d/%d/%d' % (int(d[:4]), int(d[5:7]), int(d[8:10]))
        h, sp, mb, ro, g = T['hold'], T['spi'], T['mab'], T['roll'], T['grid']
        bear = [q for q in T['ph'] if q['hold'] < 0]; bull = [q for q in T['ph'] if q['hold'] > 0]
        phz = '；'.join('%s：持有 %s、照賣壓 %s、均線 %s' % (q['zh'], PC(q['hold']), PC(q['spi']), PC(q['ma'])) for q in T['ph'])
        phe = '; '.join('%s: hold %s, pressure rule %s, moving average %s' % (q['en'], PC(q['hold']), PC(q['spi']), PC(q['ma'])) for q in T['ph'])
        st0 = DZ(T['start']); out = not sp['pos'] and not mb['pos']
        _modes(c, '賣壓累積', 'Sell Pressure Index').append(dict(
            mz='照賣壓進出', me='Trading the index', hz='照賣壓進出的淨值（%s 投入 1）' % st0, he='Value of trading the index (1 invested on %s)' % T['start'],
            hs=dict(v=sp['x'], f='x2'), one=1, f='x2', log=1, rng=0, p=1, hero=2, rows=T['rows'], dom=None, spans=[], marks=[], zones=[], leg=[],
            ser=[ser(2, zh='一直持有', en='Buy and hold', col='k2', w=1.3), ser(4, zh='50 日均線進出', en='50-day moving average rule', col='c4', w=1.4), ser(3, zh='照賣壓進出', en='Pressure rule', col='dn', w=1.9)],
            refs=[dict(v=1, col='k2', zh='本金', en='Starting value')],
            dz='回測：賣壓累積連兩天低於 %d 就持有、連兩天 %d 以上就空手；對照組是收盤連兩天在 %d 日均線上就持有、在下就空手。訊號隔天收盤成交，每次進出扣 %.2f%%（手續費加滑點）。從 %s 起算（Murphy 公開回測 BRS 策略的起點，離 2017 年頂三週），對數座標。規則事先定好、沒有挑最好的一組；只是回測，不是進出建議。' % (T['th'], T['th'], T['ma'], T['fee'], st0),
            de='Back-test: hold while the Sell Pressure Index has been below %d for two days, step aside after two days at %d or above; the comparison holds while the close has been above the %d-day moving average for two days. Trades fill at the next day\'s close, %.2f%% per trade for fees and slippage. Starts %s (the start of Murphy\'s public BRS strategy test, three weeks after the 2017 top), log scale. The rules were fixed in advance, not picked as the best set. A back-test only, not trading advice.' % (T['th'], T['th'], T['ma'], T['fee'], T['start']),
            say=own([
                ('照賣壓進出', 'Pressure rule', XM(sp['x']), XE(sp['x']), 'neu', '最大回撤 %s。一直持有是 %s、最大回撤 %s。' % (MD(sp['mdd']), XM(h['x']), MD(h['mdd'])),
                 'Maximum drawdown %s. Buy and hold: %s, maximum drawdown %s.' % (MD(sp['mdd']), XE(h['x']), MD(h['mdd']))),
                ('50 日均線對照', '50-day average rule', XM(mb['x']), XE(mb['x']), 'neu', '最大回撤 %s。%s：好處主要來自跟著趨勢走，不是賣壓這個指標本身。' % (MD(mb['mdd']), '比照賣壓進出還好' if mb['x'] > sp['x'] else '和照賣壓進出差不多'),
                 'Maximum drawdown %s. %s: the gain comes mostly from following the trend, not from the index itself.' % (MD(mb['mdd']), 'Better than the pressure rule' if mb['x'] > sp['x'] else 'Close to the pressure rule')),
                ('熊市少賠、牛市跑輸', 'Lose less in bears, lag in bulls', '%d/%d 熊市少賠' % (sum(q['spi'] > q['hold'] for q in bear), len(bear)), '%d of %d bears' % (sum(q['spi'] > q['hold'] for q in bear), len(bear)), 'neu',
                 phz + '。', phe + '.'),
                ('換個起點', 'Other start dates', '%d/%d 段' % (ro['s_win'], ro['n']), '%d of %d' % (ro['s_win'], ro['n']), 'neu',
                 '%s 年起每個月初起算、各抱 %d 年，共 %d 段：照賣壓進出的終值贏過一直持有 %d 段，50 日均線 %d 段；最大回撤比持有小的%s。從 %s 起算剛好是持有最難看的起點。' % (ro['first'][:4], ro['yrs'], ro['n'], ro['s_win'], ro['m_win'], ('，兩種都是每一段' if ro['s_dd'] == ro['m_dd'] == ro['n'] else '分別是 %d 段和 %d 段' % (ro['s_dd'], ro['m_dd'])), st0),
                 'Starting on the first of every month from %s and holding %d years, %d windows: the pressure rule ended above buy and hold in %d, the 50-day average in %d; %s. Starting on %s happens to be the worst start for holding.' % (ro['first'][:4], ro['yrs'], ro['n'], ro['s_win'], ro['m_win'], ('both had a smaller maximum drawdown in every window' if ro['s_dd'] == ro['m_dd'] == ro['n'] else 'smaller maximum drawdown in %d and %d' % (ro['s_dd'], ro['m_dd'])), T['start'])),
                ('規則換一下', 'Other settings', '%s–%s' % (XM(g[0]).replace(' 倍', ''), XM(g[1])), '%s–%s' % (XE(g[0]).rstrip('x'), XE(g[1])), 'neu',
                 '門檻換成 0、25、50、75，確認天數換成 0、1、3 天，從 %s 起是 %s 到 %s：結果對規則很敏感，挑最好的一組會高估。' % (st0, XM(g[0]), XM(g[1])),
                 'With thresholds of 0, 25, 50 or 75 and 0, 1 or 3 confirmation days, the result from %s ranges from %s to %s: it is sensitive to the rule, and picking the best set overstates it.' % (T['start'], XE(g[0]), XE(g[1]))),
                ('兩條規則現在', 'Both rules now', '空手' if out else '持有' if sp['pos'] and mb['pos'] else '一個持有', 'Out' if out else 'In' if sp['pos'] and mb['pos'] else 'Split', 'neu',
                 '照賣壓進出%s、50 日均線%s。這是回測規則的狀態，不是建議。' % ('持有' if sp['pos'] else '空手', '持有' if mb['pos'] else '空手'),
                 'Pressure rule %s, 50-day average rule %s. This is the state of the back-test rules, not advice.' % ('in' if sp['pos'] else 'out', 'in' if mb['pos'] else 'out'))],
                '照賣壓進出，熊市少賠很多、牛市跑輸；最簡單的 50 日均線也做得到，換個起點多半還更好。',
                'Trading the index loses far less in bear markets and lags in bull markets; a plain 50-day moving average does the same, and from most start dates does better.')))
        # 2026-12-15 使用者：「把賣壓累積的分數也畫出一條線，然後在線上標出 25 的點」：上格價格、塗出照賣壓持有的期間，下格賣壓線和 25 的進出門檻；最近一年的買賣點標在賣壓線上
        if T.get('held') and len(T['rows'][0]) > 5:
            RV = {r[0]: r[5] for r in T['rows']}; d9 = T['rows'][-1][0]; KU = lambda v: '$%.1fK' % (v / 1000)
            def at(d):   # 那天（或之前最近一筆）的賣壓，標點放在線上
                return RV.get(d, next((RV[x] for x in sorted(RV, reverse=True) if x <= d), T['th']))
            mk = []
            for h_ in T['held']:
                if h_[0] >= d9 - 365: mk.append(dict(d=h_[0], v=at(h_[0]), col='up', up=1, zh='買 ' + KU(h_[2]), en='In ' + KU(h_[2])))
                if h_[3] is not None and h_[1] >= d9 - 365: mk.append(dict(d=h_[1], v=at(h_[1]), col='dn', up=1, zh='賣 ' + KU(h_[3]), en='Out ' + KU(h_[3])))
            nowin = T['held'][-1][3] is None; rn = T['rows'][-1][5]
            _modes(c, '賣壓累積', 'Sell Pressure Index').append(dict(
                mz='進出時點', me='When it trades', hz='賣壓累積（進出門檻 %d）' % T['th'], he='Sell Pressure Index (threshold %d)' % T['th'],
                hs=dict(v=rn, f='n0'), f='n0', p=1, hero=0, rng=365, dom=[0, 100], rows=T['rows'], zones=[], leg=[['up', '照賣壓持有的期間', 'Held under the pressure rule', 'box'], ['up', '買進（最近一年）', 'Bought (past year)', 'ring'], ['dn', '賣出（最近一年）', 'Sold (past year)', 'ring']],
                ser=[ser(5, zh='賣壓累積', en='Sell Pressure Index', col='dn', w=1.8)],
                refs=[dict(v=T['th'], col='dn', zh='進出門檻 %d' % T['th'], en='Threshold %d' % T['th'])],
                spans=[dict(a=h_[0], b=h_[1], col='up', op=.13) for h_ in T['held']],
                marks=mk,
                dz='「照賣壓進出」這個回測什麼時候持有：賣壓累積（下格）連續兩天收盤低於 %d，第三天收盤買進；連續兩天在 %d 以上，第三天收盤賣出。綠底是持有的期間，最近一年的買賣點標在賣壓線上。和第一個視圖是同一條賣壓線；那邊 30 的虛線是動能品質 0.3，不是這裡的門檻。只是回測，不是進出建議。' % (T['th'], T['th']),
                de='When the "Trading the index" back-test holds: after two closes in a row with the Sell Pressure Index (lower panel) below %d it buys at the third close; after two closes at %d or above it sells at the third close. Green shading marks the holding periods; the past year\'s trades are marked on the pressure line. It is the same pressure line as the first view; the dashed line at 30 there is momentum quality 0.3, not this threshold. A back-test only, not trading advice.' % (T['th'], T['th']),
                say=own([('賣壓現在', 'Pressure now', '%d' % round(rn), '%d' % round(rn), 'neu',
                          ('低於 %d，照這條規則是持有。' if nowin else '在 %d 以上，照這條規則是空手（回測規則的狀態，不是建議）。') % T['th'],
                          ('Below %d, so the rule is holding.' if nowin else 'At %d or above, so the rule is out (the back-test rule\'s state, not advice).') % T['th']),
                         ('進出次數', 'Trades', '%d 次' % T['spi']['tr'], '%d' % T['spi']['tr'], 'neu', '從 %s 起買賣合計；每次扣 %.2f%%。' % (DZ(T['start']), T['fee']), 'Buys and sells since %s; %.2f%% per trade.' % (T['start'], T['fee']))],
                        '賣壓連兩天低於 %d 就買、連兩天 %d 以上就賣；綠底是持有的期間。' % (T['th'], T['th']), 'Buy after two days below %d, sell after two days at %d or above; green shading marks the holding periods.' % (T['th'], T['th']))))
            done.append('sx trend points')

    # ── sx：配估值看（stage_viz rupf.rv，2026-12-15 加；使用者：「把相對未實現獲利放入賣壓的圖裡一起看」）──
    c = X.get('sx'); F = ((L.get('chips') or {}).get('stress') or {}).get('rupf') or {}; V = F.get('rv')
    if c and V and V.get('rows') and F.get('lo') and F.get('hi') and not c.get('na'):
        th = F['th']; lo, hi = F['lo'], F['hi']; b9, b3 = F.get('base90') or {}, F.get('base365') or {}
        ru = V['rows'][-1][3]; rn = V['rows'][-1][2]; pd_ = V.get('pend') or []
        YMZ = lambda d: '%d/%d' % (int(d[:4]), int(d[5:7])); KU = lambda v: '$%.1fK' % (v / 1000); PC = lambda v: ('%+.0f%%' % v).replace('-', '−')
        nowz = ('賣壓在 100，相對未實現獲利 %.1f%%，%s。' % (ru, '在 %g%% 以下，屬於離地板近的那組' % th if ru <= th else '還在 %g%% 以上，屬於估值偏高的那組' % th)) if rn >= 99.5 else '賣壓 %d，還沒到 100；相對未實現獲利 %.1f%%。' % (rn, ru)
        nowe = ('Pressure is at 100 and relative unrealized profit is %.1f%%: %s.' % (ru, 'at or below %g%%, the near-the-floor group' % th if ru <= th else 'above %g%%, the higher-valuation group' % th)) if rn >= 99.5 else 'Pressure is %d, not yet 100; relative unrealized profit is %.1f%%.' % (rn, ru)
        pz = '；'.join('%s 那次（%.1f%%，%s）到現在 %s' % (YMZ(q['date']), q['rup'], KU(q['price']), PC(q['chg'])) for q in pd_)
        pe = '; '.join('%s (%.1f%%, %s): %s so far' % (q['date'][:7], q['rup'], KU(q['price']), PC(q['chg'])) for q in pd_)
        items = [('賣壓 100、估值低', 'Pressure 100, low valuation', '%d%% 一年後漲' % lo['d365']['up'], '%d%% up in a year' % lo['d365']['up'], 'neu',
                  '相對未實現獲利 %g%% 以下、賣壓在 100 的 %d 天：90 天後 %d%% 上漲，一年後 %d%% 上漲、中位數 %s（滿一年的 %d 天）。' % (th, lo['days'], lo['d90']['up'], lo['d365']['up'], PC(lo['d365']['med']), lo['d365']['n']),
                  'The %d days with pressure at 100 and relative unrealized profit at or below %g%%: %d%% higher 90 days later, %d%% a year later, median %s (the %d days with a full year).' % (lo['days'], th, lo['d90']['up'], lo['d365']['up'], PC(lo['d365']['med']), lo['d365']['n'])),
                 ('賣壓 100、估值高', 'Pressure 100, high valuation', '%d%% 一年後漲' % hi['d365']['up'], '%d%% up in a year' % hi['d365']['up'], 'neu',
                  '%g%% 以上、賣壓在 100 的 %d 天：90 天後 %d%% 上漲，一年後只有 %d%%、中位數 %s。多半是熊市剛開始。任一天是 90 天 %d%%、一年 %d%% 上漲。' % (th, hi['days'], hi['d90']['up'], hi['d365']['up'], PC(hi['d365']['med']), b9.get('up', 0), b3.get('up', 0)),
                  'The %d days at 100 with it above %g%%: %d%% higher after 90 days, only %d%% after a year, median %s; mostly early bear markets. Any day: %d%% at 90 days, %d%% at a year.' % (hi['days'], th, hi['d90']['up'], hi['d365']['up'], PC(hi['d365']['med']), b9.get('up', 0), b3.get('up', 0))),
                 ('現在', 'Now', '%.1f%%' % ru, '%.1f%%' % ru, 'neu', nowz, nowe)]
        if pd_:
            items.append(('還沒滿一年的', 'Not yet a year old', '%d 次' % len(pd_), '%d' % len(pd_), 'warn' if any(q['chg'] < 0 for q in pd_) else 'neu',
                          '「一年後 %d%% 上漲」只算已經滿一年的。這一輪估值低檔的底部組合還沒滿一年：%s。到期時如果還在低點，這個比例會破。' % (lo['d365']['up'], pz),
                          'The "%d%% higher a year later" counts only cases with a full year. This cycle\'s low-valuation bottom combinations are not a year old yet: %s. If price is still low when the year is up, that share breaks.' % (lo['d365']['up'], pe)))
        _modes(c, '賣壓累積', 'Sell Pressure Index').append(dict(
            mz='配估值看', me='With valuation', hz='相對未實現獲利（賣壓到 100 時看它）', he='Relative unrealized profit (read it when pressure hits 100)',
            hs=dict(v=ru, f='n1'), f='n1', p=1, hero=1, rng=1095, dom=[0, 100], rows=V['rows'], zones=[], marks=[],
            ser=[ser(2, zh='賣壓累積', en='Sell Pressure Index', col='dn', w=1.5, op=.85), ser(3, zh='相對未實現獲利（%）', en='Relative unrealized profit (%)', col='c5', w=1.9)],
            refs=[dict(v=th, col='c5', zh='離地板近 %g%%' % th, en='Near the floor, %g%%' % th)],
            spans=[dict(a=q[0], b=q[1] + 1, col='up' if q[2] == 'lo' else 'dn', op=.18 if q[2] == 'lo' else .09) for q in V['sp']],
            leg=[['up', '賣壓 100、估值低（%g%% 以下）' % th, 'Pressure 100, low valuation (%g%% or below)' % th, 'box'], ['dn', '賣壓 100、估值還高' , 'Pressure 100, valuation still high', 'box']],
            dz='同樣是賣壓到 100，離底部近不近要看估值。相對未實現獲利＝所有幣的未實現獲利 ÷ 市值（Bitview）：越低代表市場整體越接近成本、越接近週期地板。綠底是賣壓 100 且它在 %g%% 以下的日子，紅底是賣壓 100 但估值還高的日子（多半是熊市剛開始）。%g%% 是事先定的近地板區上緣，不是挑過的最佳值。只作讀值，不是買賣訊號。' % (th, th),
            de='Pressure at 100 means different things depending on valuation. Relative unrealized profit = unrealized profit of all coins ÷ market cap (Bitview): the lower it is, the closer the market is to its cost and to the cycle floor. Green shading marks days with pressure at 100 and this at or below %g%%; red marks pressure at 100 with valuation still high (mostly early bear markets). %g%% is the upper edge of the near-floor zone set in advance, not a tuned best value. A reading only, not a trading signal.' % (th, th),
            say=own(items, '賣壓到 100 時，估值低（%g%% 以下）的一年後 %d%% 上漲，估值高的只有 %d%%；現在是%s。' % (th, lo['d365']['up'], hi['d365']['up'], '低的那組' if (rn >= 99.5 and ru <= th) else '高的那組' if rn >= 99.5 else '賣壓還沒到 100'),
                    'With pressure at 100, %d%% of low-valuation days were higher a year later versus %d%% of high-valuation days; now: %s.' % (lo['d365']['up'], hi['d365']['up'], 'the low group' if (rn >= 99.5 and ru <= th) else 'the high group' if rn >= 99.5 else 'pressure not yet at 100'))))
        done.append('sx rup')
    q, c = bvi.get('qsplit'), X.get('qexp')
    if q and c and c.get('modes') and len(q.get('rows') or []) > 300:   # qexp：結構性／操作性。顏色：結構性 c5、操作性 c3
        W = lambda v: '%.0f 萬顆' % (v / 1e4) if abs(v) >= 1e4 else format(int(round(v)), ',') + ' 顆'; WE = lambda v: '%.2fM BTC' % (v / 1e6) if abs(v) >= 1e6 else '%sK BTC' % format(round(v / 1e3), ',')
        sw_ = lambda v: ('+' if v > 0 else '−') + W(abs(v)); swe = lambda v: ('+' if v > 0 else '−') + WE(abs(v))
        tz = '、'.join('%s %s（%d%%）' % (t['zh'], W(t['v']), round(t['v'] / q['ex'] * 100)) for t in q['tiers']); te = ', '.join('%s %s (%d%%)' % (t['en'], WE(t['v']), round(t['v'] / q['ex'] * 100)) for t in q['tiers'])
        c['modes'].append(dict(mz='結構性和操作性', me='Structural and operational', hz='公鑰已公開的幣，拆成兩種', he='Exposed coins, split two ways', f='btc0', rows=q['rows'], p=1, npc=1,
          ser=[ser(2, zh='結構性（P2PK＋Taproot）', en='Structural (P2PK + Taproot)', col='c5', w=1.7), ser(3, zh='操作性（重複使用地址等）', en='Operational (reused addresses etc.)', col='c3', w=1.7), ser(4, hide=1, zh='其中 P2PK', en='of which P2PK', f='btc0'), ser(5, hide=1, zh='其中 Taproot', en='of which Taproot', f='btc0')],
          say=own([('結構性', 'Structural', W(q['st']), WE(q['st']), 'neu', 'P2PK %s、Taproot %s：格式本身就把公鑰寫在鏈上，只能把幣搬到別的格式才不再曝險；P2PK 大多是 2009–2010 年從沒動過的挖礦獎勵（含中本聰的幣），搬不搬要看持有人還在不在。30 天 %s。' % (W(q['p2pk']), W(q['p2tr']), sw_(q['st30'])),
                    'P2PK %s and Taproot %s: the format itself writes the public key on-chain, so the only fix is moving to another format; most P2PK coins are untouched 2009–2010 mining rewards (Satoshi\'s included), so whether they move depends on whether the owners are still around. %s over 30 days.' % (WE(q['p2pk']), WE(q['p2tr']), swe(q['st30']))),
                   ('操作性', 'Operational', W(q['op']), WE(q['op']), 'neu', '其他公鑰已公開的幣，多半是重複使用的地址：換一個沒用過的新地址就解決，交易所和託管這兩週在搬的就是這種。30 天 %s。' % sw_(q['op30']),
                    'The rest, mostly reused addresses: moving to a fresh address fixes it, which is what exchanges and custodians have been doing these two weeks. %s over 30 days.' % swe(q['op30'])),
                   ('依地址持有量', 'By address balance', '%d 級' % len(q['tiers']), '%d tiers' % len(q['tiers']), 'neu', '%s。10–100 顆這一級最多，多半是 P2PK 時代每個 50 顆的挖礦獎勵；大地址多半是交易所和託管，好搬。' % tz,
                    '%s. The 10–100 BTC tier is largest, mostly 50-BTC mining rewards from the P2PK era; large addresses are mostly exchanges and custodians, which can move easily.' % te)],
                  '公鑰已公開的 %s 裡，結構性 %s（只能換格式）、操作性 %s（換地址就解決）；能靠搬家解的佔 %d%%。' % (W(q['ex']), W(q['st']), W(q['op']), round(q['op'] / q['ex'] * 100)),
                  'Of %s with exposed keys, %s are structural (only a format change helps) and %s operational (a new address fixes it); %d%% can be solved by moving.' % (WE(q['ex']), WE(q['st']), WE(q['op']), round(q['op'] / q['ex'] * 100))),
          dz='把公鑰已公開的幣拆成兩種：結構性是 P2PK 和 Taproot 這兩種格式，公鑰本來就寫在鏈上，只能把幣搬到別的格式；操作性是其他的（多半是同一個地址收過又花過、公鑰因此露出），換一個新地址就好。下面的讀數另外照地址持有量分級。資料是地址層級（Bitview），一個交易所可能有很多地址。',
          de='Coins with exposed public keys split two ways: structural is the P2PK and Taproot formats, where the public key is on-chain by design and the only fix is moving to another format; operational is the rest (mostly addresses that received and then spent, exposing the key), fixed by moving to a fresh address. The readings below also split by address balance. Address-level data (Bitview); one exchange may use many addresses.'))
        done.append('qexp')
    try:
        if _qwho(o, X.get('qexp'), dn): done.append('qexp who')
    except Exception as e: print('  views5 qexp who:', str(e)[:120])
    return done


def _awc(a, c, dn):
    """2026-12-21 floors 視圖「常動的資金虧多少」（bv_views._awc）：和「常動的幣虧多少」同一套加權，每顆幣再乘上買進成本。
    兩條線是外面流傳的門檻（虧損 > 92.5%、獲利 > 98%，事先給定）。回測照段算：每一輪第一次超過之後都還再跌一段，所以這張只說「痛的區間」，不指時間點，
    和 floors 卡本身的寫法一致（規則 ㊻：同一個讀數換加權，不另外表態）。"""
    if not (a and c and a.get('rows') and a.get('green') and c.get('modes')): return False
    G, R = a['green'], a.get('red') or []; thl, thp = a['thl'], a['thp']
    S0 = lambda v: ('%+.0f%%' % v).replace('-', '−'); P1_ = lambda v: '%.1f%%' % v; ymd = lambda d: '%d/%d' % (int(d[5:7]), int(d[8:10]))
    B = lambda v: '%s 億美元' % format(round(v / 1e8), ','); BE = lambda v: '$%.0fB' % (v / 1e9)
    f365 = [g for g in G if g['r365'] is not None]; f90 = [g for g in G if g['r90'] is not None]
    u365 = sum(1 for g in f365 if g['r365'] > 0); u90 = sum(1 for g in f90 if g['r90'] > 0)
    fs = [g for g in G if g.get('first')]; fd = [g for g in fs if g['r365'] is not None]   # 每一輪第一次；走完一年的才拿來講範圍
    cur = G[-1]; on = a['v'] > thl
    r90 = [r for r in R if r['r90'] is not None]; ru = sum(1 for r in r90 if r['r90'] > 0); rd = [r for r in r90 if r['r90'] <= 0]
    its = [('現在', 'Now', P1_(a['v']), P1_(a['v']), 'neu',
            '常動的資金有 %s 在虧損（%s 裡的 %s），%s 年以來第 %.0f 百分位；30 天內最高 %s。最近 7 天在 %s–%s 之間來回：全體成本擠在一起，價格動幾個百分點，這個比例就跳一大段，所以會在 %g%% 線上下反覆。' % (
                P1_(a['v']), B(a['cap']), B(a['loss']), a['since'][:4], a['pct'], P1_(a['hi30']), P1_(a['lo7']), P1_(a['hi7']), thl),
            '%s of awake capital is at a loss (%s of %s), the %.0f percentile since %s; 30-day high %s. Over the past 7 days it ranged %s–%s: cost bases are bunched together, so a few percent in price moves this share a lot and it keeps crossing the %g%% line.' % (
                P1_(a['v']), BE(a['loss']), BE(a['cap']), a['pct'], a['since'][:4], P1_(a['hi30']), P1_(a['lo7']), P1_(a['hi7']), thl)),
           ('超過 %g%% 之後' % thl, 'After crossing %g%%' % thl, '%d / %d' % (u365, len(f365)), '%d / %d' % (u365, len(f365)), 'neu',
            '%s 年起超過 %g%% 有 %d 段（隔 30 天以上算新的一段）。從每段第一天算，一年後較高 %d/%d 次（任一天 %d%%），90 天後較高 %d/%d 次（任一天 %d%%），沒有比較好。每一輪第一次超過之後，一年內最深再跌：%s。' % (
                a['since'][:4], thl, len(G), u365, len(f365), a['base365'], u90, len(f90), a['base90'], '、'.join('%s %s%s' % (YM(g['d']), S0(g['worst']), '' if g['r365'] is not None else '（到目前）') for g in fs)),
            '%d stretches above %g%% since %s (30+ days apart counts as new). From the first day of each, price was higher a year later %d of %d times (any day: %d%%) and 90 days later %d of %d (any day: %d%%): no better. After each cycle\'s first crossing, the deepest further fall within a year: %s.' % (
                len(G), thl, a['since'][:4], u365, len(f365), a['base365'], u90, len(f90), a['base90'], ', '.join('%s %s%s' % (g['d'][:7], S0(g['worst']), '' if g['r365'] is not None else ' (so far)') for g in fs)))]
    if a.get('alld') and a['alld'].get('up') is not None and fd:
        its.append(('為什麼有人當成買點', 'Why some call it a buy zone', '%d%%' % a['alld']['up'], '%d%%' % a['alld']['up'], 'neu',
            '把超過 %g%% 的 %d 天全部一起算，一年後 %d%% 上漲、中位數 %s：這個數字被靠近底部的那些日子撐高。從第一次超過到之後一年內的最低點，過去 %d 輪還差 %s，隔了 %d–%d 天。它標的是痛的區間，不是時間點。' % (
                thl, a['alld']['n'], a['alld']['up'], S0(a['alld']['med']), len(fd), '%d%%–%d%%' % (round(-max(g['worst'] for g in fd)), round(-min(g['worst'] for g in fd))), min(g['wdays'] for g in fd), max(g['wdays'] for g in fd)),
            'Pooling all %d days above %g%%, %d%% were higher a year later (median %s): the figure is lifted by the days nearest the bottom. From the first crossing to the lowest point of the following year, the past %d cycles still had %s to fall over %d–%d days. It marks a zone of pain, not a moment.' % (
                a['alld']['n'], thl, a['alld']['up'], S0(a['alld']['med']), len(fd), '%d%%–%d%%' % (round(-max(g['worst'] for g in fd)), round(-min(g['worst'] for g in fd))), min(g['wdays'] for g in fd), max(g['wdays'] for g in fd))))
    if r90:
        its.append(('獲利超過 %g%% 之後' % thp, 'After profit share tops %g%%' % thp, '%d / %d' % (ru, len(r90)), '%d / %d' % (ru, len(r90)), 'neu',
            '另一頭（常動資金 %g%% 以上在獲利，也就是虧損不到 %g%%）有 %d 段，90 天後 %d 次較高：多半出現在牛市中段，不是頂部訊號%s。' % (thp, 100 - thp, len(R), ru, ('；之後下跌的是 %s' % '、'.join(YM(r['d']) for r in rd)) if rd else ''),
            'The other extreme (%g%%+ of awake capital in profit, i.e. under %g%% at a loss) has %d stretches; price was higher 90 days later %d times: mostly mid-bull, not a top signal%s.' % (thp, 100 - thp, len(R), ru, ('; the ones followed by falls were %s' % ', '.join(r['d'][:7] for r in rd)) if rd else '')))
    mk = [dict(d=g['dn'], v=g['px'], on='p', col='up', up=0, **(dict(zh='%s 再跌 %s' % (YM(g['d']), S0(g['worst']).lstrip('−')), en='%s then %s' % (g['d'][:7], S0(g['worst']))) if g.get('first') else {})) for g in G] + \
         [dict(d=r['dn'], v=r['px'], on='p', col='dn', up=1) for r in R]
    c['modes'].append(dict(mz='常動的資金虧多少', me='Awake capital at a loss', hz='常動的資金在虧損的比例', he='Awake capital at a loss', f='p1', p=1, npc=1, hero=0, rows=a['rows'], bands=[], one=0, marks=mk,
      ser=[ser(2, zh='常動的資金在虧損的比例', en='Awake capital at a loss', col='c3', w=1.5)],
      refs=[dict(v=thl, col='up', zh='虧損 > %g%%' % thl, en='Loss > %g%%' % thl), dict(v=100 - thp, col='dn', zh='獲利 > %g%%' % thp, en='Profit > %g%%' % thp)],
      zones=[dict(lo=thl, hi=None, col='up', zh='%g%% 以上在虧損' % thl, en='%g%%+ at a loss' % thl, nz='%g%% 線' % thl, ne='the %g%% line' % thl), dict(lo=None, hi=100 - thp, col='dn', zh='%g%% 以上在獲利' % thp, en='%g%%+ in profit' % thp, nz='獲利 %g%% 線' % thp, ne='the %g%% profit line' % thp)],
      leg=[['up', '每段第一次超過 %g%%（字：之後一年內最深再跌）' % thl, 'First day above %g%% (label: deepest fall within a year)' % thl, 'ring'], ['dn', '每段第一次獲利超過 %g%%' % thp, 'First day with profit above %g%%' % thp, 'ring']],
      say=own(its, '常動的資金 %s 在虧損%s，是痛的區間；過去每一輪第一次超過 %g%% 之後還再跌 %s，不指時間點。' % (P1_(a['v']), ('，在 %g%% 線上' % thl) if on else ('，30 天內最高 %s' % P1_(a['hi30'])), thl, ('%d%%–%d%%' % (round(-max(g['worst'] for g in fd)), round(-min(g['worst'] for g in fd)))) if fd else '一段'),
              '%s of awake capital is at a loss%s: a zone of pain. After each cycle\'s first crossing of %g%%, price still fell %s more; it does not time the low.' % (P1_(a['v']), (', above the %g%% line' % thl) if on else (', 30-day high %s' % P1_(a['hi30'])), thl, ('%d%%–%d%%' % (round(-max(g['worst'] for g in fd)), round(-min(g['worst'] for g in fd)))) if fd else 'further')),
      dz='這是什麼：和「常動的幣虧多少」同一套加權（還常移動的幣算得重，久放不動的幾乎不算），但每顆幣再乘上買進成本，看的是「還會動的錢」有多少比例在虧損；另一頭就是在獲利的比例（兩個加起來 100%%）。怎麼看這張圖：線是在虧損的比例；綠底是 %g%% 以上在虧損，紅底是 %g%% 以上在獲利，這兩條線是外面常用的門檻，不是我們挑的。價格上的綠圈是每一段第一次超過 %g%% 的那天，紅圈是每一段第一次獲利超過 %g%% 的那天。要保留的地方：綠圈之後多半還有一段跌，紅圈之後多半還在漲，兩個都不是進出場的時間點；樣本只有幾輪。只作讀值。' % (thl, thp, thl, thp),
      de='What it is: the same weighting as "Awake supply at a loss" (coins that still move count more, long-dormant coins hardly at all), but each coin is multiplied by its cost basis, so it shows what share of money that still moves is underwater; the other side is the share in profit (the two sum to 100%%). How to read it: the line is the share at a loss; green shading is %g%%+ at a loss and red is %g%%+ in profit, two commonly used thresholds, not ones we tuned. Green rings on price mark the first day of each stretch above %g%%; red rings mark the first day of each stretch with profit above %g%%. Caveats: price usually fell further after green rings and kept rising after red ones, so neither times an entry or exit; only a few cycles of data. A reading only.' % (thl, thp, thl, thp)))
    return True


def _bleed(b, c, dn):
    """2026-12-22 rcliq 視圖「翻正時離底多遠」（運營轉來的建議；pipeline/rc_bleed.py）：同一條 30 日變化拉到 2011 年，標出歷次縮超過 4% 的期間，
    和之後第一次翻正那天價格離低點多遠。讀數、傾向照原本的卡（規則 ㊻：同一個讀數看長歷史），不拿來推這一次會到哪個價位。"""
    if not (b and c and b.get('rows') and c.get('rows')): return False
    P = [e for e in b['eps'] if not e.get('open')]; cur = next((e for e in b['eps'] if e.get('open')), None); now = b['rows'][-1]; th = b['th']; aj = b.get('adj') or {}
    if len(P) < 3: return False
    md = lambda d: '%d/%d' % (int(d[5:7]), int(d[8:10])); S2 = lambda v: ('%+.2f%%' % v).replace('-', '−'); T = '%g%%' % abs(th); ln = '−' + T
    I = lambda v: '%d%%' % round(v); u0, u1 = min(e['up'] for e in P), max(e['up'] for e in P); l0, l1 = min(e['late'] for e in P), max(e['late'] for e in P)
    done_ = [e for e in P if e['after_hit'] > -10]; more = [e for e in P if e['after_hit'] <= -10]; X_ = b.get('extra') or []; bad = [e for e in X_ if e['broke']]
    ref = lambda: dict(v=th, col='dn')
    ms = _modes(c, '30 日變化', '30-day change'); c['refs'] = (c.get('refs') or []) + [ref()]
    c['dz'] += '虛線是 30 天縮 %s 的位置，過去到過那裡的幾次，看「翻正時離底多遠」這個檢視。' % T; c['de'] += ' The dashed line marks a 30-day drop of %s; see the "How late the turn is" view for the past cases.' % T
    v = now[1]
    if cur:
        nz = '30 天 %s，%s 起縮超過 %s，還沒翻正。' % (S2(v), md(cur['hit']), T); ne = '%s over 30 days; the drop passed %s on %s and has not turned positive yet.' % (S2(v), T, cur['hit'])
        if aj:
            lo, hi = sorted((aj['med'], aj['batch']))
            nz += '其中有交易所搬錢包：舊幣換地址會照當天價格重新計價，看起來像有人撤資。扣掉 %s 這幾天，大約是 %s 到 %s，%s。' % ('、'.join(md(x) for x in aj['days']), S1(hi), S1(lo), '還是超過 %s' % T if hi <= th else '就不一定超過 %s' % T)
            ne += ' Part of it is exchanges moving wallets: old coins sent to a new address are repriced that day and look like money leaving. Without %s it is roughly %s to %s, %s.' % (', '.join(x[5:] for x in aj['days']), S1(hi), S1(lo), 'still past %s' % T if hi <= th else 'not clearly past %s' % T)
    else:
        nz = '30 天 %s，現在不在縮超過 %s 的期間裡。' % (S2(v), T); ne = '%s over 30 days; not in a stretch that passed %s.' % (S2(v), T)
    its = [('現在', 'Now', S2(v), S2(v), 'neu', nz, ne),   # 中性：大標會挑第一條有方向的，這個檢視要講翻正晚多少
           ('翻正那天，價格離低點', 'Price above the low when it turned', '+%s 到 +%s' % (I(u0), I(u1)), '+%s to +%s' % (I(u0), I(u1)), 'neu',
            '2011 年起縮超過 %s 的有 %d 次：%s。比最低收盤晚了 %d 到 %d 天，之後一年%s。' % (T, len(P), '、'.join('%s 年 +%s' % (e['turn'][:4], I(e['up'])) for e in P), l0, l1, '都沒有再跌破那個低點' if not any(e['broke'] for e in P) else '有 %d 次再跌破那個低點' % sum(e['broke'] for e in P)),
            'Since 2011 it has passed %s %d times: %s. That was %d to %d days after the lowest close, and %s within the following year.' % (T, len(P), ', '.join('+%s in %s' % (I(e['up']), e['turn'][:4]) for e in P), l0, l1, 'price never broke that low' if not any(e['broke'] for e in P) else 'price broke that low %d times' % sum(e['broke'] for e in P)))]
    its.append(('剛縮超過 %s 的時候' % T, 'When it first passed %s' % T, '%d / %d' % (len(more), len(P)), '%d / %d' % (len(more), len(P)), 'neu',
                '%d 次裡有 %d 次之後還再跌一大段（%s），另外 %d 次低點就在附近（%s）。所以縮得兇不代表已經見底。' % (len(P), len(more), '、'.join('%s 年 −%s' % (e['hit'][:4], I(-e['after_hit'])) for e in more), len(done_), '、'.join(e['hit'][:4] + ' 年' for e in done_)),
                '%d of %d times price still had a long way to fall (%s); the other %d were close to the low (%s). A sharp drop does not mean the bottom is in.' % (len(more), len(P), ', '.join('−%s in %s' % (I(-e['after_hit']), e['hit'][:4]) for e in more), len(done_), ', '.join(e['hit'][:4] for e in done_))))
    its = [its[1], its[0], its[2]]   # 第一條是這個檢視的大標
    capz = '%s 這條線是看過歷史才畫的，次數也只有 %d 次。' % (ln, len(P)); cape = 'The %s line was drawn after seeing the history, and there are only %d cases.' % (ln, len(P))
    if X_:
        capz += '改成 −%g%% 會多出 %d 次（%s），其中 %d 次翻正之後價格又跌破低點。' % (abs(b['alt']), len(X_), '、'.join(YM(e['turn']) for e in X_), len(bad))
        cape += ' At −%g%% there would be %d more (%s), and in %d of them price broke the low after the turn.' % (abs(b['alt']), len(X_), ', '.join(e['turn'][:7] for e in X_), len(bad))
    end = lambda e: dn(e['turn']) if e.get('turn') else b['rows'][-1][0] + 1
    ms.append(dict(mz='翻正時離底多遠', me='How late the turn is', hz='30 日變化', he='30-day change', f='ps2', p=2, npc=1, rng=0, hero=0, rows=b['rows'], dom=[-12, 20], zones=[], bands=[],
      ser=[ser(1, zh='30 日變化', en='30-day change', t='sign', base=0, w=1.3)], refs=[ref()],
      spans=[dict(a=dn(e['start']), b=end(e), col='dn', op=.14) for e in b['eps']],
      marks=[dict(d=dn(e['turn']), v=e['px_turn'], on='p', col='up', up=1, zh='+' + I(e['up']), en='+' + I(e['up'])) for e in P],
      leg=[['up', '30 天變化翻正那天（字：價格比低點高多少）', 'The day the 30-day change turned positive (label: how far price was above the low)', 'ring'], ['dn', '從轉負到翻正，中間縮超過 %s 的期間' % T, 'From turning negative to turning positive, where it passed %s' % T, 'box']],
      src='CoinMetrics · {d} · 2011 起', srce='CoinMetrics · {d} · since 2011',
      say=own(its, '資金翻正都比價格低點晚：過去 %d 次翻正時，價格已經比低點高 %s 到 %s。' % (len(P), I(u0), I(u1)),
              'Money has always turned later than price: in the past %d cases price was already %s to %s above its low.' % (len(P), I(u0), I(u1))),
      dz='這是什麼：和前一個檢視同一個數字（已實現市值，也就是所有幣照最後一次移動的價格加起來，30 天變了多少），拉長到 2011 年。怎麼看這張圖：虛線是縮 %s 的位置；紅底是錢流出、而且曾經碰到這條線的期間，價格上的綠圈是之後第一次翻正的那天，旁邊的字是當時價格比那段最低收盤高多少。漲幅超過 20%% 的部分截掉，早年的數字很大。要保留的地方：%s換一家資料，翻正那天多半差一兩天，2015 年差了三個多月；用 Bitview 的資料算，離低點是 44%% 到 74%%。這張回答的是「等資金回來會晚多少」，不是這一次價格會走到哪裡。只作讀值。' % (T, capz),
      de='What it is: the same number as the previous view (realized cap, all coins valued at the price they last moved, and how much it changed in 30 days), extended back to 2011. How to read it: the dashed line is a %s drop, and red shading marks stretches where money was leaving and that line was reached; green rings on price mark the first day it turned positive again, labelled with how far price was above the lowest close of that stretch. Readings above 20%% are cut off, as the early years were very large. Caveats: %s On another data provider the turning day usually shifts by a day or two, but by more than three months in 2015; on Bitview data the gap is 44%% to 74%%. This answers how late you are if you wait for money to return, not where price goes this time. A reading only.' % (T, cape)))
    return True


def _volx(x, c, dn):
    """2026-12-24 svol 視圖「加上 ETF」（使用者問：這次底部沒放量，是不是 ETF 分走了；pipeline/vol_etf.py）。同一件事（低點有沒有放量）換一組量：
    三家美元現貨所，加上美國現貨 ETF 換成顆數。句子全部跟著數字走，低點往下移也不用改。看法照原本的卡（中性）。"""
    if not (x and c and c.get('rows') and x.get('rows') and len(x.get('lows') or []) >= 3): return False
    W = lambda v: '%.1f 萬顆' % (v / 1e4); WE = lambda v: '%.0fK BTC' % (v / 1e3); X1 = lambda v: '%.1f 倍' % v; XE = lambda v: '%.1f×' % v
    y = lambda q: '%s 年%s' % (q['low'][:4], '底' if q['low'][5:7] in ('11', '12') else '初' if q['low'][5:7] in ('01', '02') else ''); ye = lambda q: 'late %s' % q['low'][:4] if q['low'][5:7] in ('11', '12') else q['low'][:4]
    md = lambda d: '%d/%d' % (int(d[5:7]), int(d[8:10])); cur, P = x['lows'][-1], x['lows'][:-1]; a, e, now = cur['all'], cur['ex'], x['now']; n = len(P); N2 = '兩' if n == 2 else str(n)
    def rk(v, vs): return '多' if v > max(vs) else '少' if v < min(vs) else ''   # 比過去每一次都多／都少；其他＝介於之間
    ra, re_, rx = rk(a['v'], [q['ex']['v'] for q in P]), rk(e['v'], [q['ex']['v'] for q in P]), rk(e['x'], [q['ex']['x'] for q in P])
    CZ = {'多': '比前%s次低點都多' % N2, '少': '比前%s次低點都少' % N2, '': '介於前%s次低點之間' % N2}; CE = {'多': 'more than at either past low' if n == 2 else 'more than at all %d past lows' % n, '少': 'less than at either past low' if n == 2 else 'less than at all %d past lows' % n, '': 'between the past lows'}
    MZ = {'多': '比前%s次都大' % N2, '少': '比前%s次都小' % N2, '': '介於前%s次之間' % N2}; ME = {'多': 'larger than in the past %d cases' % n, '少': 'smaller than in the past %d cases' % n, '': 'between the past cases'}
    pz = '、'.join('%s %s' % (y(q), W(q['ex']['v'])) for q in P); pe = ', '.join('%s in %s' % (WE(q['ex']['v']), ye(q)) for q in P)
    qz = '、'.join('%s %s' % (y(q), X1(q['ex']['x'])) for q in P); qe = ', '.join('%s in %s' % (XE(q['ex']['x']), ye(q)) for q in P)
    its = [('加上 ETF，低點前後', 'With ETFs, around the low', W(a['v']), WE(a['v']), 'neu',
            '這一輪到目前的最低收盤是 %s。前後最熱的一週，三家交易所加 ETF 平均每天成交 %s，%s（%s，那時還沒有美國現貨 ETF）。' % (md(cur['low']), W(a['v']), CZ[ra], pz),
            'The lowest close of this cycle so far was on %s. In the busiest week around it, the three exchanges plus the ETFs traded %s a day, %s (%s, before US spot ETFs existed).' % (cur['low'], WE(a['v']), CE[ra], pe)),
           ('只看交易所', 'Exchanges only', X1(e['x']), XE(e['x']), 'neu',
            '三家交易所最熱的一週平均每天 %s，%s。和自己前一年的平均比是 %s，放大的幅度%s（%s）。' % (W(e['v']), CZ[re_], X1(e['x']), MZ[rx], qz) + ('加上 ETF 反而只有 %s，因為 ETF 平常的量就大。' % X1(a['x']) if a['x'] < e['x'] else '加上 ETF 是 %s。' % X1(a['x'])),
            'The busiest week on the three exchanges averaged %s a day, %s. Against their own average of the year before that is %s, a jump %s (%s). ' % (WE(e['v']), CE[re_], XE(e['x']), ME[rx], qe) + ('With ETFs it is only %s, because ETF volume is high to begin with.' % XE(a['x']) if a['x'] < e['x'] else 'With ETFs it is %s.' % XE(a['x']))),
           ('最近一週', 'Latest week', W(now['all']), WE(now['all']), 'neu',
            '到 %s 為止的 7 天，平均每天 %s，其中 ETF 佔 %d%%。' % (md(x['date']), W(now['all']), now['etf']), 'Over the 7 days to %s the total averaged %s a day, %d%% of it in ETFs.' % (x['date'], WE(now['all']), now['etf']))]
    sz = '三家交易所加上 ETF，這次低點前後的成交顆數%s；' % CZ[ra] + ('只看交易所，放大的幅度也比前%s次大。' % N2 if rx == '多' else '只看交易所，放大的幅度%s。' % MZ[rx]) + '放量不代表已經見底。'
    se = 'On three exchanges plus the ETFs, BTC traded around this low was %s; on the exchanges alone the jump was %s. Heavy volume does not mean the bottom is in.' % (CE[ra], ME[rx])
    _modes(c, '平常的幾倍', 'Versus normal').append(dict(mz='加上 ETF', me='With ETFs', hz='三家現貨交易所＋美國現貨 ETF，每天成交顆數（7 日平均）', he='Three spot exchanges plus US spot ETFs, BTC traded a day (7-day average)',
      f='cbtc', rows=x['rows'], p=1, npc=1, hero=1, rng=0, refs=[], zones=[], bands=[],
      ser=[ser(2, zh='三家交易所', en='Three exchanges', col='c3', w=1.2, fill=1), ser(3, zh='三家交易所＋ETF', en='Exchanges + ETFs', col='c5', w=1.6)],
      marks=[dict(d=dn(q['all']['d']), v=q['all']['v'], col='k2', up=1, zh='%.1f 萬' % (q['all']['v'] / 1e4), en='%.0fK' % (q['all']['v'] / 1e3)) for q in x['lows']],
      leg=[['k2', '每次低點前後最熱的一週（字：平均每天幾顆）', 'The busiest week around each low (label: BTC a day)', 'ring']],
      src='Coinbase · Bitstamp · Bitfinex · Yahoo · %s' % md(x['date']), srce='Coinbase · Bitstamp · Bitfinex · Yahoo · %s' % md(x['date']), say=own(its, sz, se),
      dz='這是什麼：有人說這次低點沒有放量，是因為 ETF 分走了交易量。這個畫面把兩邊加起來看：Coinbase、Bitstamp、Bitfinex 三家現貨交易所每天成交幾顆，加上美國現貨 ETF 的成交額換算成幾顆。'
         '怎麼看這張圖：藍色是三家交易所，另一條線是再加上 ETF（2024 年 1 月上市後才有），都是 7 日平均；圓圈是每次低點前 %d 天到後 %d 天裡最熱的一週。倍數是拿那一週除以更早一年的平均。'
         '要保留的地方：沒有放幣安，因為它 2022/07 到 2023/03 零手續費，成交量被撐大好幾倍，2022 年底拿來比會失真。ETF 成交多半是份額換手，不等於真的買賣比特幣，造市商避險時還會在現貨再算一次。比特幣越貴，同樣的錢成交的顆數越少，所以顆數和倍數要一起看。低點只有 %d 次，這一次也還不能確定是底。只作讀值。' % (x['bef'], x['aft'], len(x['lows'])),
      de='What it is: some say volume did not spike at this low because ETFs took the trading away. This view adds the two together: BTC traded a day on three spot exchanges (Coinbase, Bitstamp, Bitfinex), plus US spot ETF turnover converted into BTC. '
         'How to read it: blue is the three exchanges and the other line adds the ETFs (from their January 2024 launch), both as 7-day averages; circles mark the busiest week from %d days before to %d days after each low. The multiples divide that week by the average of the year before. '
         'Caveats: Binance is left out because it charged no fees from July 2022 to March 2023, which inflated its volume several times over and would distort the late-2022 comparison. Most ETF turnover is shares changing hands, not BTC being bought or sold, and market makers hedging it are counted again on spot. The pricier BTC gets, the fewer coins the same money trades, so read the BTC count and the multiple together. There are only %d lows, and this one is not confirmed. A reading only.' % (x['bef'], x['aft'], len(x['lows']))))
    c['dz'] += '把 ETF 的成交算進來，看「加上 ETF」這個檢視。'; c['de'] += ' For volume including ETFs, see the "With ETFs" view.'
    return True


QW_BASE, QW_FROM = '2026-11-30', '2026-11-20'   # 這一波搬移從 12 月初開始，基準取 11/30；圖從 11/20 畫起


def _qwho(o, c, dn):
    """2026-12-21 qexp 視圖「誰在搬」（使用者看了一張把這波減少拆成交易所和其他持有者的圖：「加這個拆分」）。
    我們沒有地址標籤，只能拿「對得到的交易所搬移」當下限：pipeline/exch_moves.py 的 SETS（公告或鏈上對得到的新地址，每天的餘額變化在 data/exch_moves.json）
    和 PEND（只有第三方說法、地址沒公布）。其餘＝全部減少 − 對得到的，是上限（沒公告的交易所、託管、基金、個人都在裡面）。
    新地址只要再花過一次公鑰就露出，剩下的幣又算曝險：exch_moves 的 bal.reexp 從對得到的那一層扣掉。
    兩邊的切日可能差一天，對得到的那一層不畫超過全部減少。同一個讀數拆組成（規則 ㊻），不另外表態。"""
    import json, os, sys, datetime as dt
    x = o.get('qexp')
    if not (x and x.get('rows') and c and c.get('modes')): return False
    here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..')); import exch_moves as em
    try: C = json.load(open(os.path.join(here, '..', '..', 'data', 'exch_moves.json'), encoding='utf-8'))
    except Exception: C = {}
    iso = lambda n: (dt.date(1970, 1, 1) + dt.timedelta(days=n)).isoformat()
    R = [(iso(r[0]), r[0], r[1], r[2] * 1e6) for r in x['rows'] if r[2] is not None]
    b0 = next((v for d, _, _, v in R if d == QW_BASE), None); R = [r for r in R if r[0] >= QW_FROM]
    if b0 is None or len(R) < 10 or R[-1][0] <= QW_BASE: return False
    sets = [(st_, C.get(st_['id']) or {}) for st_ in em.SETS]; sets = [(st_, c_) for st_, c_ in sets if c_.get('days')]
    pend = [p_ for p_ in em.PEND if p_.get('btc') and p_['date'] > QW_BASE]
    if not sets and not pend: return False
    reexp = sum((c_.get('bal') or {}).get('reexp') or 0 for _, c_ in sets)
    chk = bool(sets) and all(c_.get('bal') for _, c_ in sets)   # 每一組都查過有沒有再花過，才寫「到現在都沒再花過」
    def known(d):   # 到 d 那天為止，對得到的：(SETS 合計, PEND 合計)
        a = sum(v for _, c_ in sets for k, v in c_['days'].items() if QW_BASE < k <= d)
        return max(0, a - reexp), sum(p_['btc'] for p_ in pend if p_['date'] <= d)
    rows = []
    for d, n, px, v in R:
        tot = min(0, v - b0) if d > QW_BASE else 0; a, b = known(d) if d > QW_BASE else (0, 0)
        la = max(tot, -a); lb = max(tot, -(a + b))   # 不畫超過全部減少（切日差一天時）
        rows.append([n, px, 0, round(la), round(lb), round(tot), round(-la), round(la - lb), round(lb - tot)])
    last = rows[-1]; tot, A, B_, rest = -last[5], last[6], last[7], last[8]
    if tot < 100000: return False
    W = lambda v: '%.1f 萬顆' % (v / 1e4) if abs(v) >= 1e4 else format(int(round(v)), ',') + ' 顆'; WE = lambda v: '%.2fM BTC' % (v / 1e6) if abs(v) >= 1e6 else '%sK BTC' % format(round(v / 1e3), ',')
    md = lambda d: '%d/%d' % (int(d[5:7]), int(d[8:10])); pc = lambda v: round(v / tot * 100)
    whoz = '、'.join(sorted(set(st_['who'] for st_, _ in sets))); nd = R[-1][0]
    held = sum((c_.get('bal') or {}).get('held') or 0 for _, c_ in sets)
    # 其餘那一層單日增加最多的兩天（對不到公告的大搬移）
    dr = sorted(((rows[i][8] - rows[i - 1][8], R[i][0]) for i in range(1, len(rows))), reverse=True)[:2]; dr = [q for q in dr if q[0] >= 100000]
    its = [('%s 以來' % md(QW_BASE), 'Since %s' % QW_BASE[5:], '−' + W(tot), '−' + WE(tot), 'neu',
            '公鑰已公開的幣從 %s 的 %s 降到 %s 的 %s，少了 %s。' % (md(QW_BASE), W(b0), md(nd), W(b0 - tot), W(tot)),
            'Coins with exposed public keys fell from %s on %s to %s on %s, down %s.' % (WE(b0), QW_BASE, WE(b0 - tot), nd, WE(tot)))]
    kz = []; ke = []
    if A: kz.append('%s %s：%s，新地址在鏈上對得到%s' % (whoz, W(A), '、'.join('%s %s' % (md(st_['since']), '公告換冷錢包' if 'x.com' in st_['url'] else '第二批') for st_, _ in sets), ('，到現在都沒再花過，所以不再曝險' if chk else '') if not reexp else '；其中 %s 所在的地址後來又花過、公鑰露出，已經扣掉' % W(reexp)))
    if A: ke.append('%s %s: moves on %s into new addresses traceable on-chain%s' % (whoz, WE(A), ', '.join(st_['since'][5:] for st_, _ in sets), (', none of which has spent since, so they are no longer exposed' if chk else '') if not reexp else '; %s sitting in addresses that spent again is excluded' % WE(reexp)))
    for p_ in pend:
        if B_: kz.append('%s 約 %s：%s，交易所沒公布地址，是第三方研究的說法（%s），待核對' % (p_['who'], W(p_['btc']), md(p_['date']), p_['src'])); ke.append('%s about %s on %s: addresses not published, a third-party estimate (%s), unverified' % (p_['who'], WE(p_['btc']), p_['date'][5:], p_['src']))
    its.append(('對得到的交易所搬移', 'Traced exchange moves', '%s（%d%%）' % (W(A + B_), pc(A + B_)), '%s (%d%%)' % (WE(A + B_), pc(A + B_)), 'neu', '。'.join(kz) + '。這是下限：只算有公告或鏈上對得到的。', '. '.join(ke) + '. A lower bound: only announced or traceable moves count.'))
    its.append(('其餘', 'The rest', '%s（%d%%）' % (W(rest), pc(rest)), '%s (%d%%)' % (WE(rest), pc(rest)), 'neu',
                '對不到任何公告：可能是沒公告的交易所、託管機構、基金或個人，鏈上分不出來，所以這是上限。%s之後有交易所補公告，會從這一層移到上面那一層。搬到新地址不等於賣出。' % (('最大的是 %s，共 %s。' % ('、'.join(md(q[1]) for q in sorted(dr, key=lambda q: q[1])), W(sum(q[0] for q in dr)))) if dr else ''),
                'Matched to no announcement: unannounced exchanges, custodians, funds or individuals, which the chain cannot tell apart, so this is an upper bound.%s If an exchange announces later, coins move from this layer to the one above. Moving to a new address is not selling.' % ((' The largest days were %s, %s in all.' % (', '.join(q[1][5:] for q in sorted(dr, key=lambda q: q[1])), WE(sum(q[0] for q in dr)))) if dr else '')))
    c['modes'].append(dict(mz='誰在搬', me='Who moved', hz='%s 以來的累計變化' % md(QW_BASE), he='Cumulative change since %s' % QW_BASE[5:], f='sbw', rows=rows, p=1, npc=1, hero=0, rng=0, marks=[], zones=[], refs=[dict(v=0, col='k2', solid=1)],
      ser=[ser(5, zh='全部', en='Total', col='ink', w=1.6), ser(6, hide=1, zh='對得到：%s' % whoz, en='Traced: %s' % whoz, f='btc0'), ser(7, hide=1, zh='待核對：%s' % '、'.join(p_['who'] for p_ in pend), en='Unverified: %s' % ', '.join(p_['who'] for p_ in pend), f='btc0'), ser(8, hide=1, zh='其餘', en='The rest', f='btc0')],
      bands=[dict(a=2, b=3, col='c5', op=.55), dict(a=3, b=4, col='c4', op=.55), dict(a=4, b=5, col='c3', op=.4)],
      leg=[['c5', '%s（公告或鏈上對得到）' % whoz, '%s (announced or traceable)' % whoz, 'box']] + ([['c4', '%s（第三方說法，待核對）' % '、'.join(p_['who'] for p_ in pend), '%s (third-party estimate, unverified)' % ', '.join(p_['who'] for p_ in pend), 'box']] if pend else []) + [['c3', '其餘（對不到公告）', 'The rest (no announcement)', 'box']],
      say=own(its, '%s 以來少的 %s 裡，對得到交易所搬移的有 %s（%d%%），其餘 %s 對不到公告。' % (md(QW_BASE), W(tot), W(A + B_), pc(A + B_), W(rest)),
              'Of the %s drop since %s, %s (%d%%) matches traced exchange moves; the other %s matches no announcement.' % (WE(tot), QW_BASE[5:], WE(A + B_), pc(A + B_), WE(rest))),
      dz='這是什麼：公鑰已公開的幣這一波少了多少，拆成「對得到的交易所搬移」和「其餘」。怎麼看這張圖：白線是 %s 以來的累計變化，往下是減少；色塊由上到下是對得到公告的交易所、只有第三方說法的交易所、其餘。要保留的地方：我們沒有地址標籤，交易所那一層只算有公告或鏈上對得到的，是下限；其餘是上限，裡面可能還有沒公告的交易所。兩邊資料的切日可能差一天，單日的分法只是近似，看累計。搬到新地址不等於賣出。只作讀值。' % md(QW_BASE),
      de='What it is: how far coins with exposed public keys have fallen in this wave, split into traced exchange moves and the rest. How to read it: the white line is the cumulative change since %s (down is a decrease); the shaded layers, top to bottom, are exchanges with announced moves, exchanges known only from a third-party estimate, and the rest. Caveats: without address labels, the exchange layer counts only announced or traceable moves and is a lower bound; the rest is an upper bound and may still contain unannounced exchanges. The two data sources may cut days differently, so single-day splits are approximate; read the cumulative. Moving to a new address is not selling. A reading only.' % QW_BASE[5:]))
    return True


def _iso(n):
    import datetime as dt
    return (dt.date(1970, 1, 1) + dt.timedelta(days=n)).isoformat()
