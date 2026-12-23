# -*- coding: utf-8 -*-
"""「賣壓：賣壓出清了沒」這一頁的資料：五個小問題。十一張圖沿用 oc_data.py 已經做好的（X 裡），這裡補五張：
回調壓力清單、賣壓累積與動能品質、依持有時間的已實現獲利／虧損、SOPR 三個視角、礦工讀數。
顏色照現有網站 assets/app.js：
  回調壓力清單 pbPanel ＋ app.css .light.on：成立＝--up→up，沒成立＝--ink-3→k2
  賣壓累積 drawSx：賣壓＝--down→dn、動能＝--s3→c4、動能 0.3 線和底部組合的底色＝--s3→c4、標記依之後 90 天漲跌 up／dn
  持有時間 drawAge 的 AGE_COL：stg4, stg3, stg2, s3, stg1, stg0 → ac, c5, up, c4, c4, c3（s3 和 stg1 在這套色盤是同一個青色，2–5 年改用虛線分開）
  SOPR drawOc：線＝ocCol 預設 --s1→c3，參考線＝--down→dn
  礦工 ocInterp／hashRibRead：只有 warn／neu 兩種語氣，warn→c5，其餘不上色"""
from daily1 import D1, D1s

AGE_COL = ['ac', 'c5', 'up', 'c4', 'color-mix(in srgb, var(--c4) 45%, var(--c3))', 'c3']   # 2–5 年在現有網站是另一個藍青色，這裡用青和藍紫的中間色分開
AGE_NM = [('1 個月內', '< 1 month'), ('1–6 個月', '1–6 months'), ('6–12 個月', '6–12 months'), ('1–2 年', '1–2 years'), ('2–5 年', '2–5 years'), ('5 年以上', '5+ years')]
def _ord(n): n = int(round(n)); return '%d%s' % (n, 'th' if 10 < n % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th'))
PB_LAB = dict(sth=('① 價格回到短期持有者成本', '① Price back at short-term holder cost'), psip=('② 獲利供給 ≤ 65%', '② Supply in profit ≤ 65%'), sthl=('③ 短期持有者虧損 ≥ 50%', '③ Short-term holders in loss ≥ 50%'),
              sec=('④ 賣方衰竭進極端區', '④ Seller exhaustion in the extreme zone'), rloss=('⑤ 已實現虧損峰值背離', '⑤ Realized-loss peak divergence'))
RL_KIND = dict(div=('背離', 'divergence'), cap=('投降', 'capitulation'), flat=('差不多', 'similar'))
# 沿用的十一張圖，萬一 X 裡沒有，用這裡的名字出一張「沒有資料」
REUSE = dict(profit=('短期持有者獲利供給佔比', 'Short-Term Holder Supply in Profit (%)'), sopr=('短期持有者 SOPR（已花費產出利潤率）', 'Short-Term Holder SOPR'), pnlr=('短期持有者已實現獲利與已實現虧損', 'Short-Term Holder Realized Profit and Loss'), conf=('對趨勢的信心', 'Confidence in the trend'),
             npl=('淨已實現損益', 'Net Realized Profit/Loss'), rpl=('已實現損益比（獲利 ÷ 虧損）', 'Realized Profit/Loss Ratio'), rloss=('已實現虧損（每日）', 'Realized Loss (daily)'), ssr=('賣方風險比', 'Sell-Side Risk Ratio'),
             sec=('賣方衰竭常數', 'Seller Exhaustion Constant'), mom=('鏈上勢能', 'On-chain momentum'), lthrl=('長期持有者已實現虧損', 'Long-Term Holder Realized Loss'),
             lthpk=('長期持有者已實現虧損高峰', 'LTH Realized Loss Peaks'), lthvs=('長短期持有者已實現虧損對比', 'STH vs LTH Realized Loss'))   # 2026-12-04 lthrl 拆成三張

def build(L, N, E, dn, X):
    o = L.get('onchain') or {}; ch = L.get('chips') or {}
    ser = lambda c, **k: dict(c=c, **k)
    row = lambda zh, en, v, **k: dict(zh=zh, en=en, v=v, **k)
    sg = lambda v, d=1: ('%+.*f%%' % (d, v)).replace('-', '−')          # +1.2%／−0.4%
    usd = lambda v: '$' + format(int(round(v)), ',')
    sl = lambda s: s.replace('-', '/')
    md = lambda s: s[5:].replace('-', '/')
    nodata = lambda k, zh, en, wz, we: dict(k=k, zh=zh, en=en, na=dict(zh=wz, en=we))
    close = ((L.get('price') or {}).get('bar') or {}).get('c')

    # ── 1. 回調壓力清單（onchain.pullback）：五盞燈，一列一盞 ──
    def pullback():
        x = o.get('pullback')
        if not x or not x.get('items'): return nodata('pullback', '回調壓力清單', 'Pullback pressure checklist', '今天沒有這份資料。這張清單看五個條件有幾個成立：價格回到短期持有者成本、獲利供給 65% 以下、短期持有者虧損 50% 以上、賣方衰竭進極端區、已實現虧損峰值背離。',
                                                  'No data today. The checklist counts how many of five conditions hold: price back at short-term holder cost, supply in profit at or below 65%, short-term holders in loss at or above 50%, seller exhaustion in its extreme zone, and a realized-loss divergence.')
        def cond(it):
            i = it['id']
            if i == 'sth': return ('收盤在成本 %s 的 3%% 以內或以下' % usd(it['ref']), 'Close within 3%% of, or below, the %s cost' % usd(it['ref'])) if it.get('ref') else ('收盤在成本的 3% 以內或以下', 'Close within 3% of, or below, the cost')
            if i == 'psip': return ('全體供給有多少在獲利，65% 以下算成立', 'Share of all coins in profit; 65% or less counts')
            if i == 'sthl': return ('短期持有者的幣有多少在虧損，50% 以上算成立', 'Share of short-term holder coins at a loss; 50% or more counts')
            if i == 'sec': return ('賣方衰竭常數低於 %g（輔助，只看現在）' % it.get('ref', .13), 'Seller exhaustion constant below %g (auxiliary, current only)' % it.get('ref', .13))
            return ('近 30 天內出現一對價格更低、認賠卻更少的低點（輔助，只看現在）', 'A pair of lows within 30 days with a lower price but smaller losses (auxiliary, current only)')
        def light(it):
            i = it['id']; ok = bool(it.get('ok')); cz, ce = cond(it); lab = PB_LAB.get(i, (i, i)); v = it.get('v')
            r = row(lab[0], lab[1], v, col='up' if ok else 'k2', nz=('成立：' if ok else '未成立：') + cz, ne=('Lit: ' if ok else 'Not lit: ') + ce[0].lower() + ce[1:])
            if i == 'sth': r['f'] = 'pct1'
            elif i == 'sec': r['f'] = 'n3'
            elif i == 'rloss':
                k = RL_KIND.get(v) if isinstance(v, str) else None
                r['v'] = k[0] if k else None
                if k: r['ve'] = k[1]
            else:
                r['f'] = 'p1'
                if v is not None: r['bar'] = v; r['mk'] = 65 if i == 'psip' else 50
            return r
        rows = [light(it) for it in x['items']]
        def stat(lbz, lbe, s, base):
            if not s or not s.get('n'): return row(lbz, lbe, '樣本不足', ve='Too few cases')
            return row(lbz, lbe, '%d / %d 次上漲' % (s['up'], s['n']), ve='%d of %d rose' % (s['up'], s['n']),
                       nz='中位數 %s' % sg(s['med']) + ('；同期任一天買進是 %d%% 上漲、中位數 %s' % (base['up'], sg(base['med'])) if base else ''),
                       ne='Median %s' % sg(s['med']) + ('; any day in the same period: %d%% rose, median %s' % (base['up'], sg(base['med'])) if base else ''))
        if x.get('r30'): rows.append(stat('①–③ 同時成立之後 30 天', '30 days after ①–③ all held', x.get('r30'), x.get('base30')))
        if x.get('r90'): rows.append(stat('①–③ 同時成立之後 90 天', '90 days after ①–③ all held', x.get('r90'), x.get('base90')))
        if x.get('n_eps'):
            rows.append(row('2015 年起三項同時成立', 'Stretches with ①–③ all lit since 2015', '%d 段' % x['n_eps'], ve='%d stretches' % x['n_eps'],
                            nz='共 %s 天，隔 30 天以上算新的一段。熊市中段（2018、2022 年）也常三項同時成立。' % format(x.get('days') or 0, ','), ne='%s days in all; a gap of 30+ days starts a new stretch. All three also line up in the middle of bear markets (2018, 2022).' % format(x.get('days') or 0, ',')))
        eps = x.get('eps') or []
        if eps and eps[-1].get('end') == x.get('date') and all(it.get('ok') for it in x['items'][:3]):
            e = eps[-1]; rows.append(row('這一段從 %s 開始' % sl(e['start']), 'Current stretch began %s' % e['start'], '%d 天' % e['days'], ve='%d days' % e['days'], col='up', nz='開始那天收盤 %s' % usd(e['price']), ne='Close on the first day: %s' % usd(e['price'])))
        n_ok = x.get('n_ok', sum(1 for it in x['items'] if it.get('ok'))); n = x.get('n', len(x['items']))
        return dict(k='pullback', zh='回調壓力清單', en='Pullback pressure checklist', hz='五盞燈亮了幾盞', he='Lights lit, out of five', hs=dict(v='%d / %d' % (n_ok, n), f='txt', ve='%d of %d' % (n_ok, n)), list=dict(rows=rows),
                    dz='過去熊市轉牛市的轉換期，回調走到後段時常同時出現這五個條件。前三項每天可以回測，後兩項只看現在。這張清單說的是回調的壓力釋放到哪裡，不是買點。',
                    de='Five conditions that have tended to show up together late in pullbacks during past bear-to-bull transitions. The first three can be back-tested daily; the last two are current readings only. The list shows how far pullback pressure has been released, not a buy signal.')

    # ── 2. 賣壓累積與動能品質（chips.stress）：照 drawSx，動能乘 100 和賣壓畫在同一個 0–100 的高度 ──
    def sx():
        x = ch.get('stress')
        if not x or not x.get('rows') or x.get('r') is None: return nodata('sx', '賣壓累積與動能品質', 'Sell Pressure Index and momentum quality', '今天沒有這份資料。這張圖只用每日收盤，算弱勢拖了多久（賣壓累積 0–100）和近 21 天漲跌得多快多穩（動能品質 0–1）。',
                                                                            'No data today. Built from daily closes only, this chart tracks how long weakness has dragged on (pressure, 0–100) and how fast and steady the last 21 days were (momentum quality, 0–1).')
        prm = x.get('prm') or {}; th = prm.get('th', .45); rs = prm.get('reset', .7)
        F = x.get('rupf') or {}; fz = fe = ''   # 2026-11-11 賣壓到 100 時依相對未實現獲利分兩組（舊資料沒有這一欄）
        if (F.get('lo') or {}).get('d365') and (F.get('hi') or {}).get('d365'):
            fz = '賣壓到 100 只說明短線跌得夠久；離週期底部近不近，再看相對未實現獲利：2012 年起賣壓在 100 的日子，相對未實現獲利在 %g%% 以下的一年後 %d%% 上漲，%g%% 以上的只有 %d%%（熊市前半段也常到 100）。' % (F['th'], F['lo']['d365']['up'], F['th'], F['hi']['d365']['up'])
            fe = ' Pressure at 100 only says the short-term drop has run long; for how close the cycle floor is, also read relative unrealized profit: since 2012, of the days with pressure at 100, %d%% were higher a year later when it was at or below %g%%, and only %d%% when above (pressure also reaches 100 early in bear markets).' % (F['lo']['d365']['up'], F['th'], F['hi']['d365']['up'])
        rows = [[r[0], r[1], r[2], None if r[3] is None else round(r[3] * 100, 1)] for r in x['rows']]; last = rows[-1][0]
        ev = x.get('ev') or []
        def mk(e):
            f = e.get('f90')
            return dict(d=dn(e['date']), v=100, up=0, col='c4' if f is None else 'up' if f >= 0 else 'dn', zh='底部組合' if f is None else '90 天 ' + sg(f, 0), en='combo' if f is None else '90d ' + sg(f, 0))
        return dict(k='sx', zh='賣壓累積與動能品質', en='Sell Pressure Index and momentum quality', hz='賣壓累積（0–100）', he='Sell Pressure Index (0–100)', f='n0', rng=365, rows=rows, p=1, dom=[0, 100], hero=1,
          ser=[ser(3, zh='動能品質 × 100', en='Momentum quality × 100', col='c4', w=1.4), ser(2, zh='賣壓累積', en='Sell Pressure Index', col='dn', w=1.9)],
          refs=[dict(v=30, col='c4', zh='動能 0.3', en='Momentum 0.3')],
          zones=[dict(lo=100, hi=None, col='dn', zh='賣壓累積到 100', en='Pressure at 100', nz='100', ne='100')],
          spans=[dict(a=dn(e['date']), b=dn(e['exit']) if e.get('exit') else last, col='c4', op=.12) for e in ev],
          marks=[mk(e) for e in ev],
          leg=[['c4', '底部組合出現到賣壓歸零', 'Bottom combination until pressure resets', 'box'], ['up', '組合之後 90 天上漲', 'Higher 90 days after the combination', 'ring'], ['dn', '組合之後 90 天下跌', 'Lower 90 days after the combination', 'ring']],
          dz='本站自製，只用每日收盤。動能品質＝近 21 天日報酬的平均 ÷ 標準差 × √21，用常態分布換成 0–1（圖上乘以 100）：漲得又快又穩接近 1、跌得又快又穩接近 0。賣壓累積是兩條線各佔一半。慢線用另一個比較短的動能來加減：日報酬的指數加權平均 ÷ 指數加權標準差（跨度 10 天，越近的日子權重越大），同樣換成 0–1；低於 %g 時每天往上加（離得越遠加越多）、高於 %g 時以同樣速度往下減。快線看「當天漲跌 ÷ 近 30 天波動」的 5 天平均：平均為負就往上加、為正就往下減，大跌當天就會加很多。兩條都夾在 0–100，反彈當天就會回落；要兩條都到 100，賣壓累積才是 100，所以急跌一兩天不會馬上到 100。賣壓到 100 而且動能品質低於 0.3 叫底部組合，青色底是從組合出現到賣壓歸零的期間。' % (th, th) + fz + '回測只有二十次左右，換一個收盤價來源或參數稍微調一下，次數和勝率就會變幾次。2026-11-11 起賣壓累積改成這個算法，歷史讀數一併重算。只作讀值，不是買賣訊號。',
          de='Home-made, from daily closes only. Momentum quality is the mean ÷ standard deviation of the last 21 daily returns × √21, mapped to 0–1 with the normal distribution (drawn × 100): near 1 for a fast, steady rise, near 0 for a fast, steady fall. The Sell Pressure Index is half a slow line and half a fast one. The slow line runs on a second, shorter momentum: the exponentially weighted mean ÷ standard deviation of daily returns (span 10 days, recent days weigh more), mapped to 0–1 the same way. It adds up each day that sits below %g (more the further below) and drains at the same rate when above. The fast line uses the 5-day average of each day’s move ÷ the 30-day volatility: it adds when that average is negative and drains when positive, so a big down day moves it at once. Both are capped at 0–100 and a bounce pulls them back the same day; pressure reads 100 only when both lines are there, so a one- or two-day drop does not take it to 100. Pressure at 100 with momentum quality under 0.3 is the bottom combination; cyan bands run from each one until pressure resets.' % th + fe + ' The backtest has only about twenty cases; a different close source or a small parameter change shifts the counts by a few. Since 2026-11-11 the index is calculated this way, and the history was recalculated. Reading only, not a trade signal.')

    # ── 3. 依持有時間的已實現獲利／虧損（onchain.agepl）：網站是堆疊面積，這裡的規格沒有堆疊，改成一組一條線，再加一條 6 個月以上合計 ──
    def agepl():
        x = o.get('agepl')
        if not x or not x.get('rows'): return nodata('agepl', '各幣齡已實現獲利／虧損', 'Realized Profit/Loss by Coin Age', '今天沒有這份資料。這張圖把每天賣出的幣依持有多久分成六組，看 30 天的已實現獲利和已實現虧損各是哪幾組貢獻的。',
                                                      'No data today. This chart groups coins sold each day by how long they were held, showing which groups account for the 30-day realized profit and realized loss.')
        def mode(k, mz, me, hz, he, th, zz, ze):
            rows = []
            for r in x['rows']:
                if not r[k] or len(r[k]) < 6: continue
                v = [r[k][g] or 0 for g in range(6)]; cum = [round(sum(v[g:]), 2) for g in range(6)]   # 堆疊：最老的在最下面，第 g 組的頂＝它和比它老的加起來
                rows.append([r[0], r[1]] + v + [round(sum(v[2:6]), 1)] + cum + [0])
            return dict(mz=mz, me=me, hz=hz, he=he, rows=rows, notag=1,
                        ser=[ser(9 + g, vc=2 + g, zh='持有 ' + AGE_NM[g][0], en='Held ' + AGE_NM[g][1], col=AGE_COL[g], w=1, op=.9) for g in range(6)] + [ser(8, hide=1, zh='6 個月以上合計', en='6+ months, total')],
                        bands=[dict(a=9 + g, b=(10 + g) if g < 5 else 15, col=AGE_COL[g], op=.62) for g in range(6)])
        def old_mode():   # 2026-11-13 老幣每日金額：2 年以上一根柱子，5 年以上疊在前面（同一個 0 起點，看起來就是堆疊）
            od = x.get('old')
            if not od or not od.get('rows'): return []
            md_ = lambda n: '%d/%02d' % ((lambda t: (t.month, t.day))(__import__('datetime').date(1970, 1, 1) + __import__('datetime').timedelta(n)))
            return [dict(mz='老幣每日金額', me='Old coins, daily', hz='持有 5 年以上，當天已實現獲利', he='Coins held 5+ years, profit realized that day', f='usdM', dom=None, tf='sqrt', hero=1, rng=365, rows=od['rows'], notag=0,   # 開根號刻度：偶爾有一天幾十億（多半是託管換錢包），線性刻度會把其他日子壓成一條線
                         ser=[ser(3, zh='持有 2 年以上', en='Held 2+ years', t='bar', base=0, col=AGE_COL[4]), ser(2, zh='其中 5 年以上', en='Of which 5+ years', t='bar', base=0, col=AGE_COL[5])],
                         marks=[dict(d=t[0], v=t[1], col='c3', up=1, zh='%s $%s' % (md_(t[0]), format(int(round(t[1])), ',')) + 'M', en='%s $%s' % (md_(t[0]), format(int(round(t[1])), ',')) + 'M') for t in (od.get('top5') or []) + ([od['m30']] if od.get('m30') and od['m30'][0] not in [q[0] for q in od.get('top5') or []] else [])],
                         leg=[['c3', '5 年以上：近一年最大的五天和近 30 天最大的一天', '5+ years: five largest days of the past year and the largest of the past 30 days', 'ring']])]
        return dict(k='agepl', zh='各幣齡已實現獲利／虧損', en='Realized Profit/Loss by Coin Age', f='p1', p=1, dom=[0, 100], hero=6,
          dz='每天賣出的幣依持有多久分成六組，色塊是各組在 30 天合計裡的佔比，疊起來是 100%，最老的在最下面；可以切換看已實現獲利或已實現虧損。大數字是持有 6 個月以上四組的合計：它在已實現虧損裡升高，代表放了半年以上的人也開始認賠。資料是逐筆計算，交易所內部搬幣也會被算成一筆賣出。每天的金額另外在「老幣每日已實現獲利」那張。這是依幣齡分，不是依錢包大小，分不出是不是大戶；只作讀值。',
          de='Coins sold each day are grouped by holding time; each layer is that group\'s share of the 30-day total, stacked to 100% with the oldest at the bottom. Switch between realized profit and realized loss. The headline figure is the four groups held 6+ months combined: when it rises in realized loss, holders of more than half a year are selling at a loss too. The data is per transaction output, so an exchange moving coins internally counts as a sale. Daily dollar amounts are on the separate "Old-coin realized profit, daily" chart. It sorts by coin age, not wallet size, so it cannot tell whether the seller is a whale. A reading only.',
          modes=[mode(2, '已實現獲利', 'Realized profit', '6 個月以上佔已實現獲利', '6+ months\' share of realized profit', 50, '獲利了結有一半以上來自持有 6 個月以上的人', 'Over half of profit-taking comes from coins held 6+ months'),
                 mode(3, '已實現虧損', 'Realized loss', '6 個月以上佔已實現虧損', '6+ months\' share of realized loss', 40, '持有 6 個月以上的人也在認賠（佔 40% 以上）', 'Holders of 6+ months are selling at a loss too (40% or more)')] + old_mode())

    # ── 4. SOPR 三個視角（onchain.viz）：照 drawOc，線 c3、參考線 dn ──
    def soprf():
        vz = o.get('viz') or {}
        SP = [('asopr', '全網', 'Network', 'aSOPR（7 日均）', 'aSOPR (7-day avg)'), ('lth-sopr', '長期持有者', 'Long-term holders', 'LTH-SOPR（7 日均）', 'LTH-SOPR (7-day avg)'), ('sth-sopr', '短期持有者', 'Short-term holders', 'STH-SOPR（7 日均）', 'STH-SOPR (7-day avg)')]
        ms = []
        for key, mz, me, zh, en in SP:
            v = vz.get(key); rows = [r for r in (v or {}).get('rows') or [] if r[1] is not None and r[1] > 0]
            if not rows: continue
            ry = (v.get('ref') or {}).get('y')
            ms.append(dict(mz=mz, me=me, hz=zh, he=en, rows=rows, hero=len(D1s(rows, 2)), ser=D1s(rows, 2) + [ser(1, zh=zh, en=en, col='c3', w=1.7)],
                           refs=[dict(v=ry, col='dn', zh='%.1f＝賣在成本' % ry, en='%.1f = selling at cost' % ry)] if ry is not None else [],
                           zones=[dict(lo=None, hi=ry, col='dn', zh='低於 %g，賠錢賣' % ry, en='Below %g: selling at a loss' % ry, nz='%g 以下' % ry, ne='below %g' % ry)] if ry is not None else []))
        if not ms: return nodata('soprf', 'SOPR：全網、長期、短期', 'SOPR: network, long-term, short-term', '今天沒有這份資料。SOPR 是賣出的價格除以買進的價格，高於 1 是賺錢賣、低於 1 是賠錢賣。', 'No data today. SOPR is the price coins are sold at divided by the price they were bought at: above 1 is selling at a profit, below 1 at a loss.')
        return dict(k='soprf', zh='SOPR：全網、長期、短期', en='SOPR: network, long-term, short-term', f='n3', modes=ms,
          dz='SOPR 是賣出的價格除以買進的價格，粗線是 7 日平均、灰色細線是每天的值：高於 1 是賺錢賣，低於 1 是賠錢賣。三個視角是全網（排除一小時內轉手的幣）、長期持有者和短期持有者。長期持有者跌破 1 很少見，過去多半出現在深熊。',
          de='SOPR is the price coins are sold at divided by the price they were bought at, the thick line a 7-day average and the thin grey line each day\'s value: above 1 is selling at a profit, below 1 at a loss. The three views are the whole network (excluding coins moved within an hour), long-term holders and short-term holders. Long-term holders dropping below 1 is rare and has mostly come deep in bear markets.')

    # ── 5. 礦工讀數（onchain.mining、onchain.hash_ribbons）：網站沒有圖，只有讀數 ──
    def miners():
        mi = o.get('mining') or {}; hr = o.get('hash_ribbons') or {}
        if mi.get('hash7') is None and hr.get('ratio') is None: return nodata('miners', '礦工：算力、收入與難度', 'Miners: hashrate, revenue and difficulty', '今天沒有這份資料。這張卡看礦工有沒有被迫關機：算力、每單位算力的收入、下次難度調整，和算力 30 日均對 60 日均的比值。',
                                                                              'No data today. This card checks whether miners are being forced offline: hashrate, revenue per unit of hashrate, the next difficulty adjustment, and the 30-day versus 60-day hashrate average.')
        rows = []; eh = lambda v: format(int(round(v)), ',') + ' EH/s'
        if mi.get('hash7') is not None:
            w = mi.get('wk_chg_pct')
            wz = '' if w is None else '一週 %s' % sg(w) + ('，礦工持續投入，沒有投降跡象' if w >= 0 else '，明顯下降，留意礦工投降（過去常出現在底部附近）' if w < -5 else '，小幅下降')
            we = '' if w is None else '%s on the week' % sg(w) + ('; miners keep adding machines, no sign of capitulation' if w >= 0 else '; a clear drop, watch for miner capitulation (often seen near past bottoms)' if w < -5 else '; a small drop')
            if mi.get('hash7_prev') is not None: wz += '。前一週 ' + eh(mi['hash7_prev']) + '。'; we += '. Previous week: ' + eh(mi['hash7_prev']) + '.'
            rows.append(row('算力 7 日平均', 'Hashrate, 7-day average', eh(mi['hash7']), ve=eh(mi['hash7']), nz=wz, ne=we, **(dict(col='c5') if w is not None and w < -5 else {})))
        if hr.get('ratio') is not None:
            cap = bool(hr.get('capitulation')); r = hr['ratio']; d = hr.get('state_days') or 0
            if cap: nz_ = '30 日均算力低於 60 日均（已 %d 天）：礦工投降期，過去多出現在底部附近；回到 1 以上才是傳統上的恢復訊號。' % d; ne_ = 'The 30-day hashrate average is below the 60-day (%d days): miner capitulation, common near past bottoms; the classic signal comes when it recovers above 1.' % d
            else:
                nz_ = '30 日均算力高於 60 日均 %s（已 %d 天）：礦工狀態健康。' % (sg((r - 1) * 100), d) + ('上次由投降期恢復在 %s。' % sl(hr['last_cross']) if hr.get('last_cross') else '')
                ne_ = 'The 30-day hashrate average is %s above the 60-day (%d days): miners are healthy.' % (sg((r - 1) * 100), d) + (' The last recovery from capitulation was on %s.' % hr['last_cross'] if hr.get('last_cross') else '')
            rows.append(row('Hash Ribbons：算力 30 日均 ÷ 60 日均', 'Hash Ribbons: 30-day ÷ 60-day hashrate', r, f='n3', nz=nz_, ne=ne_, **(dict(col='c5') if cap else {})))
            if hr.get('min_ratio_90d') is not None:
                m = hr['min_ratio_90d']; rows.append(row('近 90 天最低比值', 'Lowest ratio in 90 days', m, f='n3', nz='低於 1，代表這 90 天內出現過礦工投降。' if m < 1 else '這 90 天沒有跌到 1 以下。', ne='Below 1: miners capitulated at some point in these 90 days.' if m < 1 else 'It has not dropped below 1 in these 90 days.'))
        if mi.get('hashprice') is not None:
            nz_ = '每 1 PH/s 算力一天的收入（144 個區塊的獎勵 × 收盤 ÷ 全網算力）。'; ne_ = 'Daily revenue per 1 PH/s of hashrate (the reward of 144 blocks × close ÷ network hashrate).'
            if mi.get('btc_day') is not None: nz_ += '每天新挖約 %s 顆' % format(int(round(mi['btc_day'])), ','); ne_ += ' About %s BTC mined a day' % format(int(round(mi['btc_day'])), ',')
            if mi.get('btc_day') is not None and mi.get('fee_share_pct') is not None: nz_ += '，手續費佔收入 %.1f%%。' % mi['fee_share_pct']; ne_ += ', with fees at %.1f%% of revenue.' % mi['fee_share_pct']
            rows.append(row('Hashprice', 'Hashprice', '$%.2f' % mi['hashprice'], ve='$%.2f' % mi['hashprice'], nz=nz_, ne=ne_))
        if mi.get('models'):   # 2026-12-13 關機價改用型號標（chart-ideas.md 第 4 則），電價都用 $0.05
            for m_ in mi['models']:
                under = close is not None and close < m_['be']
                rows.append(row('關機價：%s（%.1f J/TH）' % (m_['name'], m_['j']), 'Shutdown price: %s (%.1f J/TH)' % (m_['name'], m_['j']), m_['be'], f='usd0', **(dict(col='dn') if under else {}),
                                nz='電價 $0.05：收盤低於這個價，這一代機器付不起電費。' if under else '電價 $0.05：收盤高於這個價，這一代機器付完電費還有賺。', ne='At $0.05 power: the close is below it, so this generation cannot cover power.' if under else 'At $0.05 power: the close is above it, so this generation still covers power.'))
        for k, be in ({} if mi.get('models') else (mi.get('breakeven') or {})).items():
            j, _, e = k.partition('J@'); under = close is not None and close < be
            rows.append(row('電費損益兩平價：%s J/TH 礦機、電價 $%s' % (j, e), 'Power breakeven: %s J/TH machines at $%s per kWh' % (j, e), be, f='usd0',
                            nz='收盤低於這個價：這類礦機在虧電費。' if under else '收盤高於這個價：這類礦機付完電費還有賺。', ne='Close is below it: these machines lose money on power.' if under else 'Close is above it: these machines still earn after power.', **(dict(col='c5') if under else {})))
        if mi.get('diff_next_pct') is not None:
            dv = mi['diff_next_pct']; nz_ = ''; ne_ = ''
            if mi.get('retarget'): nz_ += '預計 %s 調整' % md(mi['retarget']); ne_ += 'Expected on %s' % mi['retarget']
            if mi.get('diff_progress') is not None: nz_ += '，進度 %.0f%%' % mi['diff_progress']; ne_ += ', %.0f%% of the way there' % mi['diff_progress']
            if mi.get('blocks_left') is not None: nz_ += '，還剩 %s 個區塊' % format(mi['blocks_left'], ','); ne_ += ', %s blocks left' % format(mi['blocks_left'], ',')
            if mi.get('block_time_s') is not None: nz_ += '。目前平均 %.1f 分鐘出一個塊（目標 10 分鐘）' % (mi['block_time_s'] / 60); ne_ += '. Blocks now take %.1f minutes on average (target 10)' % (mi['block_time_s'] / 60)
            nz_ += ('。上調：礦工競爭加劇、成本上升。' if dv >= 0 else '。下調：礦工壓力減輕。'); ne_ += ('. An increase: more competition and higher costs for miners.' if dv >= 0 else '. A cut: less pressure on miners.')
            rows.append(row('下次難度調整', 'Next difficulty adjustment', dv, f='pct1', nz=nz_.lstrip('，。'), ne=ne_.lstrip(',. '), **(dict(bar=mi['diff_progress'], bc='ac') if mi.get('diff_progress') is not None else {})))
        c = dict(k='miners', zh='礦工：算力、收入與難度', en='Miners: hashrate, revenue and difficulty', list=dict(rows=rows),
          dz='礦工的收入不夠付電費時會關機、賣幣，是另一種賣壓來源。算力的 30 日平均跌到 60 日平均下面叫礦工投降，過去常出現在底部附近。現有網站這幾項只有讀數、沒有走勢圖，這裡照樣只放讀數。',
          de='When revenue no longer covers power, miners switch off and sell coins, which is another source of selling. The 30-day hashrate average falling below the 60-day is called miner capitulation and has often come near bottoms. The live site has readings only for these, no chart, and so does this card.')
        if mi.get('hash7') is not None: c.update(hz='算力 7 日平均', he='Hashrate, 7-day average', hs=dict(v=eh(mi['hash7']), f='txt', ve=eh(mi['hash7'])))
        else: c.update(hz='算力 30 日均 ÷ 60 日均', he='Hashrate 30-day ÷ 60-day average', hs=dict(v=hr['ratio'], f='n3'))
        return c

    # ── 短期持有者集中止盈與認賠（onchain.sthsig）：照線上站 drawSthSig，已實現獲利強度往上（up）、已實現虧損強度畫成負值往下（dn），超過門檻的期間鋪底色 ──
    def sthsig():
        x = o.get('sthsig')
        if not x or not x.get('rows'): return nodata('sthsig', '短期持有者已實現獲利／虧損尖峰', 'Short-Term Holder Realized Profit/Loss Spikes', '今天沒有這份資料。這張圖看持有未滿 6 個月的幣，是不是正在集中獲利了結或集中認賠。', 'No data today. This chart shows whether coins held under 6 months are being sold in a burst of profit-taking or of loss-taking.')
        th = (x.get('prm') or {}).get('th', 2.0); rows = x['rows']; last = rows[-1][0]; runs = x.get('runs') or []
        def mk(r):
            return dict(d=r[3], v=(r[4] if r[2] else -r[4]), up=1 if r[2] else 0, col='up' if r[2] else 'dn', zh=('獲利尖峰 ' if r[2] else '虧損尖峰 ') + ('%.1f' % r[4]), en=('Profit-taking ' if r[2] else 'Capitulation ') + ('%.1f' % r[4]))
        return dict(k='sthsig', zh='短期持有者已實現獲利／虧損尖峰', en='Short-Term Holder Realized Profit/Loss Spikes', hz='已實現虧損強度（畫成負值，−%g 以下＝虧損尖峰）' % th, he='Capitulation strength (drawn negative; below −%g = spike)' % th, f='n1', rng=365, rows=rows, p=1, hero=1,
          ser=[ser(2, zh='已實現獲利強度', en='Profit-taking strength', col='up', w=1.6), ser(3, zh='已實現虧損強度（負值）', en='Capitulation strength (negative)', col='dn', w=1.6)],
          refs=[dict(v=th, col='up', zh='獲利門檻 +%g' % th, en='Profit-taking threshold +%g' % th), dict(v=-th, col='dn', zh='虧損門檻 −%g' % th, en='Capitulation threshold −%g' % th), dict(v=0, col='k2')],
          spans=[dict(a=r[0], b=max(r[1], r[0] + 1), col='up' if r[2] else 'dn', op=.16) for r in runs],
          marks=[mk(r) for r in runs if r[0] >= last - 400],
          leg=[['up', '獲利尖峰（已實現獲利強度超過 %g）' % th, 'Profit-taking spike (strength above %g)' % th, 'box'], ['dn', '虧損尖峰（已實現虧損強度超過 %g）' % th, 'Capitulation spike (strength above %g)' % th, 'box']],
          dz='本站自製，資料 Bitview（逐筆 UTXO、不是實體調整）。取持有未滿 6 個月的幣每天的已實現獲利和已實現虧損（美元），各自除以短期持有者的已實現市值，5 日指數平均後和自己近 105 天比（z 分數）。綠線是已實現獲利強度，往上；紅線是已實現虧損強度，畫成負值、往下；超過 ±%g 的期間鋪底色。集中止盈常出現在反彈的後段，集中認賠常出現在急跌的後段，但兩者都可以連續出現很多天。只作讀值，不是買賣訊號。' % th,
          de='Home-made, from Bitview data (per UTXO, not entity-adjusted). It takes the profit and the loss realized each day on coins held under 6 months (USD), divides each by the short-term holder realized cap, smooths with a 5-day exponential average and compares it with its own last 105 days (z-score). Green is profit-taking strength, upward; red is capitulation strength, drawn negative, downward; periods beyond ±%g are shaded. Profit-taking spikes tend to come late in a bounce and capitulation spikes late in a sharp fall, but either can persist for many days. Reading only, not a trade signal.' % th)

    for fn in (pullback, sx, agepl, soprf, miners, sthsig):
        c = fn(); X[c['k']] = c
    # ── 2026-11-16 老幣移動（Bitview，pipeline/bv_more.py；使用者看過目錄盤點後決定做）──
    od = ((L.get('onchain') or {}).get('bvx') or {}).get('old')
    if od and len(od.get('rows') or []) > 200:
        from say_data import own
        bxd = L['onchain']['bvx']['date']; mdd = '%d/%d' % (int(bxd[5:7]), int(bxd[8:10])); n0 = lambda v: format(int(round(v)), ','); y1, y5 = od['y1'], od['y5']; yr0 = int(od['since'][:4])
        omr = lambda a, b: [[r[0], r[1], r[a], r[b]] + r[6 + (a - 2) // 2:7 + (a - 2) // 2] for r in od['rows']]   # 第 5 欄＝當天（D1，舊資料沒有就不畫）
        om = lambda mz, me, a, b, hz, he: dict(mz=mz, me=me, hz=hz, he=he, f='btc0', p=1, log=1, hero=1 + len(D1s(omr(a, b), 4)), rows=omr(a, b),
                                               ser=D1s(omr(a, b), 4, t='bar') + [ser(2, zh='7 日平均', en='7-day average', col='c3', w=.9, op=.55), ser(3, zh='30 日平均', en='30-day average', col='ac', w=1.8)])   # 和 Dormancy 同一組顏色：細的藍紫是短平均，粗的橘是 30 日
        X['oldc'] = dict(k='oldc', zh='老幣移動', en='Old coins on the move', pr=dict(ud=['跌時老幣在動', 'Old coins moving in the drop', '價格跌、放了很久的幣反而動得更多：可能是長期持有者認賠或換手；但交易所和託管機構整理冷錢包也會算進來，不一定是賣出。', 'Price fell while long-dormant coins moved more: possibly long-term holders selling at a loss or handing over, but exchanges and custodians reshuffling cold wallets count too, so it is not necessarily selling.'], du=['漲時老幣不動', 'Old coins still on the rise', '價格漲、老幣反而動得更少：長期持有者沒有趁漲出貨。', 'Price rose while old coins moved less: long-term holders are not selling into the rise.']), modes=[om('1 年以上', 'Over 1 year', 2, 3, '放了 1 年以上的幣，每天移動', 'Coins held over 1 year, moved per day'), om('5 年以上', 'Over 5 years', 4, 5, '放了 5 年以上的幣，每天移動', 'Coins held over 5 years, moved per day')],
          src='Bitview · ' + mdd, srce='Bitview · ' + mdd,
          dz='放了 1 年以上、5 年以上沒動的幣，每天有多少顆在鏈上移動（7 日和 30 日平均，灰色柱子是每天的值）。Dormancy 是所有被花掉的幣的平均年紀，這張直接數老幣的顆數。老幣大量移動通常出現在漲勢後段，是長期持有者在出貨；但換錢包、交易所和託管機構整理冷錢包也會算進來，不等於賣出，單日的尖峰尤其要小心。逐筆 UTXO、沒有做實體調整。只作讀值。',
          de='How many coins that had sat unmoved for over 1 year, and over 5 years, move on-chain each day (7-day and 30-day averages; the grey bars are each day). Dormancy is the average age of all spent coins; this counts the old coins directly. Heavy movement of old coins has tended to come late in a rally, as long-term holders distribute; but wallet migrations and cold-wallet reshuffles by exchanges and custodians count too, so it is not the same as selling, and single-day spikes need particular care. Per UTXO, not entity-adjusted. A reading only.')
        X['oldc']['say'] = own([
            ('1 年以上', 'Over 1 year', n0(y1['a30']) + ' 顆／日', n0(y1['a30']) + ' BTC/day', 'warn' if y1['pct'] >= 85 else 'neu',
             '放了 1 年以上的幣，近 30 天平均每天移動 %s 顆，在 %d 年以來的 %d 分位（中位數 %s 顆）；30 天前是 %s 顆。' % (n0(y1['a30']), yr0, y1['pct'], n0(y1['med']), n0(y1['a30_prev'])),
             'Coins held over 1 year moved %s BTC a day on average over the last 30 days, the %s percentile since %d (median %s); it was %s thirty days ago.' % (n0(y1['a30']), _ord(y1['pct']), yr0, n0(y1['med']), n0(y1['a30_prev']))),
            ('5 年以上', 'Over 5 years', n0(y5['a30']) + ' 顆／日', n0(y5['a30']) + ' BTC/day', 'warn' if y5['pct'] >= 85 else 'neu',
             '放了 5 年以上的幣，近 30 天平均每天移動 %s 顆，在 %d 年以來的 %d 分位（中位數 %s 顆）；30 天前是 %s 顆。歷史最高是 %s 的 %s 顆。' % (n0(y5['a30']), yr0, y5['pct'], n0(y5['med']), n0(y5['a30_prev']), y5['max_d'][:7].replace('-', '/'), n0(y5['max'])),
             'Coins held over 5 years moved %s BTC a day on average over the last 30 days, the %s percentile since %d (median %s); it was %s thirty days ago. The record is %s a day in %s.' % (n0(y5['a30']), _ord(y5['pct']), yr0, n0(y5['med']), n0(y5['a30_prev']), n0(y5['max']), y5['max_d'][:7]))],
            '1 年以上的老幣每天移動 %s 顆（%d 分位），5 年以上的 %s 顆（%d 分位）。' % (n0(y1['a30']), y1['pct'], n0(y5['a30']), y5['pct']),
            'Coins over 1 year old are moving at %s BTC a day (%s percentile), coins over 5 years at %s (%s percentile).' % (n0(y1['a30']), _ord(y1['pct']), n0(y5['a30']), _ord(y5['pct'])))
    # ── 2026-11-17 生產成本（pipeline/pcost.py；使用者看過社群的「生產成本」回測後說「做」）：價格和估計的每顆生產成本，跌破的期間鋪底、減半畫虛線 ──
    # ── 2026-12-13 hashprice 歷史（pipeline/bv_ideas.py；chart-ideas.md 第 10 則）。顏色：hashprice c5、熊底的最低 c4、歷史最低 dn ──
    hpx = (o.get('bvi') or {}).get('hashp')
    if hpx and len(hpx.get('rows') or []) > 500:
        from say_data import own as _own3
        dc = hpx['dec']; l22 = hpx['lows'][-1]; usd2 = lambda v: '$%.2f' % v
        mk_ = [dict(d=dn(w['d']), v=w['v'], col='c4', up=1, zh='%s 熊底 %s' % (w['y'], usd2(w['v'])), en='%s bear low %s' % (w['y'], usd2(w['v']))) for w in hpx['lows']] \
              + [dict(d=dn(hpx['atl'][0]), v=hpx['atl'][1], col='dn', up=0, zh='歷史最低 %s' % usd2(hpx['atl'][1]), en='Record low %s' % usd2(hpx['atl'][1]))]
        rec = hpx['atl'][0] >= hpx['date'][:4] + '-01-01' and abs(hpx['v'] - hpx['atl'][1]) / hpx['atl'][1] < .05
        items = [('現在', 'Now', usd2(hpx['v']), usd2(hpx['v']), 'neu', '每 1 PH/s 算力一天收入 %s（含手續費，手續費佔 %.1f%%）；30 天前 %s、一年前 %s。歷史最低 %s（%s）%s。' % (usd2(hpx['v']), hpx['fee'], usd2(hpx['v30']), usd2(hpx['v365']), usd2(hpx['atl'][1]), sl(hpx['atl'][0]), '，現在就在最低附近' if rec else ''),
                  'Each PH/s of hashrate earns %s a day (fees included, %.1f%% of it); %s 30 days ago and %s a year ago. The record low is %s (%s)%s.' % (usd2(hpx['v']), hpx['fee'], usd2(hpx['v30']), usd2(hpx['v365']), usd2(hpx['atl'][1]), hpx['atl'][0], ', and it is near that now' if rec else '')),
                 ('為什麼比 2022 慘', 'Why worse than 2022', '×%.2f' % dc['hp'], '×%.2f' % dc['hp'], 'neu',
                  '和 %s 熊底（%s）比：價格是當時的 %.2f 倍，但每天新挖的幣只剩 %.2f 倍（2024 年減半），全網算力是 %.2f 倍；%.2f × %.2f ÷ %.2f ≈ %.2f，所以 hashprice 只有當時的 %d%%。' % (sl(l22['d']), usd2(l22['v']), dc['px'], dc['iss'], dc['hr'], dc['px'], dc['iss'], dc['hr'], dc['hp'], round(dc['hp'] * 100)),
                  'Against the %s bear low (%s): price is %.2f times higher, but coins mined a day are %.2f times as many (the 2024 halving) and hashrate is %.2f times larger; %.2f × %.2f ÷ %.2f ≈ %.2f, so hashprice is %d%% of then.' % (l22['d'], usd2(l22['v']), dc['px'], dc['iss'], dc['hr'], dc['px'], dc['iss'], dc['hr'], dc['hp'], round(dc['hp'] * 100)))]
        hz_ = 'hashprice %s%s：價格是 2022 年熊底的 %.1f 倍，但算力漲了 %.1f 倍、每天新挖的幣少一半，礦工每單位算力的收入只有當時的 %d%%。' % (usd2(hpx['v']), '，在歷史最低附近' if rec else '', dc['px'], dc['hr'], round(dc['hp'] * 100))
        he_ = 'Hashprice is %s%s: price is %.1f times the 2022 bear low, but hashrate is %.1f times larger and daily issuance halved, so revenue per unit of hashrate is %d%% of then.' % (usd2(hpx['v']), ', near its record low' if rec else '', dc['px'], dc['hr'], round(dc['hp'] * 100))
        X['hashp'] = dict(k='hashp', zh='Hashprice：每單位算力的收入', en='Hashprice: revenue per unit of hashrate', hz='每 PH/s 一天的收入（美元）', he='Daily revenue per PH/s (USD)', f='usd2', log=1, rows=hpx['rows'], p=1, rng=0,
          ser=[ser(2, zh='Hashprice', en='Hashprice', col='c5', w=1.7), ser(3, hide=1, zh='算力（EH/s，7 日平均）', en='Hashrate (EH/s, 7-day)', f='n1')], marks=mk_,
          leg=[['c4', '2018、2022 熊底期間的最低', 'Lowest in the 2018 and 2022 bears', 'ring'], ['dn', '歷史最低', 'Record low', 'ring']],
          src='Bitview · ' + md(hpx['date']), srce='Bitview · ' + hpx['date'], say=_own3(items, hz_, he_),
          dz='這是什麼：每 1 PH/s 的算力一天能賺多少美元（區塊獎勵加手續費，7 天平均），礦工圈叫 hashprice。它同時受價格、每天新挖的幣（每四年減半）和全網算力（競爭者多少）影響。'
             '怎麼看：縱軸是對數。圈出 2018、2022 熊市期間的最低和歷史最低。hashprice 越低，越多舊礦機付不起電費、得關機或賣幣。'
             '要保留的地方：每次減半 hashprice 就往下一階，和過去比要記得這一點；低不代表價格到底，礦工壓力另看「Hash Ribbons」和「生產成本」。',
          de='What it is: how many dollars one PH/s of hashrate earns a day (block reward plus fees, 7-day average), known among miners as hashprice. It moves with price, with the coins mined each day (halved every four years) and with network hashrate (how much competition there is). '
             'How to read it: the scale is logarithmic. Circles mark the lows of the 2018 and 2022 bears and the record low. The lower it goes, the more older machines cannot cover power and must switch off or sell. '
             'Caveats: every halving drops hashprice a step, so keep that in mind against the past; a low hashprice is not a price bottom; for miner stress see "Hash Ribbons" and "Production cost".')
    pk = o.get('pcost')
    if pk and len(pk.get('rows') or []) > 500:
        from say_data import own as _own2
        ym = lambda d_: d_[:7].replace('-', '/'); mdp = lambda d_: '%d/%d' % (int(d_[5:7]), int(d_[8:10])); pdd = mdp(pk['date']); s90, b90 = pk['s90'], pk['b90']
        runs, a_ = [], None
        for r in pk['rows']:
            if r[1] < r[2] and a_ is None: a_ = r[0]
            if r[1] >= r[2] and a_ is not None: runs.append((a_, r[0])); a_ = None
        if a_ is not None: runs.append((a_, pk['rows'][-1][0]))
        hv = [h for h in pk['halv'] if dn(h) >= pk['rows'][0][0]]
        post = sorted({ym(e['d']) for e in pk['events'] if any(0 < dn(e['d']) - dn(h) <= 150 for h in pk['halv'])})
        miss = [q for q in pk['lows'] if q['gap'] > 0]; wst = pk['worst']; gap = pk['gap']
        X['pcost'] = dict(k='pcost', zh='生產成本', en='Production cost', hz='每顆的估計生產成本', he='Estimated cost per coin', one=1, f='usd0', hero=1, log=1, rows=pk['rows'],
          ser=[ser(1, zh='BTC 價格', en='BTC price', col='ink', w=1.4), ser(2, zh='生產成本', en='Production cost', col='c5', w=2)],
          spans=[dict(a=a_, b=max(b_, a_ + 2), col='c5', op=.16) for a_, b_ in runs],
          vl=[dict(d=dn(h), col='k2', dash='4 3', zh='減半', en='Halving') for h in hv],
          marks=[dict(d=dn(e['d']), v=e['px'], col='c5', up=0, **(dict(zh=ym(e['d']), en=e['d'][:7]) if i_ == 0 or ym(pk['events'][i_ - 1]['d']) != ym(e['d']) else {})) for i_, e in enumerate(pk['events'])] +   # 同一個月的第二次只畫圈不寫字（運營：2026/06 的字壓在價格線上）
                [dict(d=dn(q['d']), v=q['px'], col='k2', up=1, zh='%s 底：高於成本 %.1f%%' % (q['d'][:4], q['gap']), en='%s low: %.1f%% above cost' % (q['d'][:4], q['gap'])) for q in miss],
          leg=[['c5', '收盤低於成本的期間', 'Closes below cost', 'box'], ['c5', '跌破成本（%d 天內再跌破算同一次）' % 14, 'Break below cost (repeats within 14 days merged)', 'ring'], ['k2', '減半', 'Halving', 'dash']],
          src='Bitview · ' + pdd, srce='Bitview · ' + pdd,
          dz='用挖礦難度和每天新發行的幣（區塊獎勵加手續費）估算挖一顆比特幣的成本：%g × 難度^%g ÷ 每天發行量，取 %d 天平均，模型和參數來自社群公開的指標。'
             '橘底是收盤低於成本的期間，虛線是減半：發行量減半，成本在之後 %d 天內漲到約 2 倍。參數是拿同一段價格歷史擬合的，曲線本來就會貼在過去的低點下面，回測會偏好看；只作讀值。' % (pk['alpha'], pk['k'], pk['n'], pk['n']),
          de='The estimated cost of mining one bitcoin from difficulty and daily issuance (block subsidy plus fees): %g × difficulty^%g ÷ daily issuance, averaged over %d days; the model and its parameters come from a public community indicator. '
             'Orange bands mark closes below cost; dashed lines are halvings, after which cost roughly doubles over %d days. The parameters were fitted on the same price history, so the line naturally hugs past lows and the backtest flatters it; a reading, not a signal.' % (pk['alpha'], pk['k'], pk['n'], pk['n']))
        X['pcost']['say'] = _own2([
            ('生產成本', 'Production cost', usd(pk['cost']), usd(pk['cost']), 'warn' if pk['below'] else 'neu',
             '收盤 %s，在成本%s %.1f%%；%s 起在成本%s，已 %d 天。30 天前成本是 %s。' % (usd(pk['price']), '下方' if pk['below'] else '上方', abs(gap), mdp(pk['since']), '下方' if pk['below'] else '上方', pk['run'], usd(pk['c30'])),
             'The close of %s is %.1f%% %s cost, %s it since %s (%d days). Cost was %s thirty days ago.' % (usd(pk['price']), abs(gap), 'below' if pk['below'] else 'above', 'below' if pk['below'] else 'above', mdp(pk['since']), pk['run'], usd(pk['c30']))),
            ('跌破之後 90 天', 'Ninety days after a break', '%d / %d 上漲' % (s90['up'], s90['n']), '%d / %d up' % (s90['up'], s90['n']), 'neu',
             '%s 年起收盤跌破成本 %d 次，%d 天內再跌破算同一次，合成 %d 次：90 天後 %d/%d 上漲、中位數 %s；任一天是 %d%% 上漲、中位數 %s。用收盤價、跌破當天收盤進場算。' % (pk['events'][0]['d'][:4], pk['crosses'], 14, len(pk['events']), s90['up'], s90['n'], sg(s90['med']), b90['up'], sg(b90['med'])),
             'Since %s the close fell below cost %d times; merging repeats within %d days gives %d: %d of %d were higher 90 days later, median %s, against %d%% and %s for any day. Closing prices, entering at the close of the break.' % (pk['events'][0]['d'][:4], pk['crosses'], 14, len(pk['events']), s90['up'], s90['n'], sg(s90['med']), b90['up'], sg(b90['med']))),
            ('抓不到的', 'What it misses', ('%s 年沒跌破' % '、'.join(q['d'][:4] for q in miss)) if miss else '%d 天內再跌 %.0f%%' % (90, -wst['dd90']), ('No break in %s' % ', '.join(q['d'][:4] for q in miss)) if miss else 'Another %.0f%% within 90 days' % -wst['dd90'], 'neu',
             ''.join('%s 年的週期底，收盤最低時還在成本上方 %.1f%%，那次沒有訊號。' % (q['d'][:4], q['gap']) for q in miss) + ('跌破之後也可能再跌：%s 跌破後 90 天內又跌了 %.0f%%。' % (ym(wst['d']), -wst['dd90']) if wst and wst['dd90'] < 0 else ''),
             ''.join('At the %s cycle low the close stayed %.1f%% above cost, so there was no signal. ' % (q['d'][:4], q['gap']) for q in miss) + ('A break can still go lower: after the %s break price fell another %.0f%% within 90 days.' % (wst['d'][:7], -wst['dd90']) if wst and wst['dd90'] < 0 else '')),
            ('減半', 'Halvings', '下次約 %s' % pk['next_halv'].replace('-', '/'), 'Next around %s' % pk['next_halv'], 'neu',
             '每次減半，發行量少一半，成本在之後 %d 天內漲到約 2 倍；%s 那幾次跌破主要是這個原因，不是價格大跌。%s 年以來收盤低於成本的日子只有 %.1f%%。' % (pk['n'], '、'.join(post) if post else '過去', pk['events'][0]['d'][:4], pk['share']),
             'Each halving cuts issuance in half, so cost roughly doubles over the next %d days; the breaks in %s came mostly from that, not from a sell-off. Since %s only %.1f%% of days closed below cost.' % (pk['n'], ', '.join(post) if post else 'the past', pk['events'][0]['d'][:4], pk['share']))],
            ('收盤在估計生產成本下方 %.1f%%：過去跌破之後 90 天 %d/%d 上漲，但這條線是用同一段歷史擬合的，跌破後也可能再跌。' % (-gap, s90['up'], s90['n'])) if pk['below'] else
            ('收盤比估計生產成本 %s 高 %.1f%%；過去跌破成本之後 90 天 %d/%d 上漲，但這條線是用同一段歷史擬合的。' % (usd(pk['cost']), gap, s90['up'], s90['n'])),
            ('The close is %.1f%% below the estimated production cost: in the past %d of %d breaks were higher 90 days later, but the line was fitted on the same history and a break can go lower.' % (-gap, s90['up'], s90['n'])) if pk['below'] else
            ('The close is %.1f%% above the estimated production cost of %s; past breaks below it were higher 90 days later in %d of %d cases, but the line was fitted on the same history.' % (gap, usd(pk['cost']), s90['up'], s90['n'])))
    def old(k):   # 沿用的圖；萬一沒有，出一張「沒有資料」，不要整張消失
        return X[k] if X.get(k) else nodata(k, REUSE[k][0], REUSE[k][1], '今天沒有這張圖的資料。', 'No data for this chart today.')
    grp = lambda id_, zh, en, sz, se, keys: dict(id=id_, zh=zh, en=en, sz=sz, se=se, charts=[old(k) if k in REUSE else X[k] for k in keys])
    return [
        grp('sum', '總表', 'Summary', '五盞燈亮了幾盞，弱勢拖了多久', 'How many of the five lights are lit, and how long weakness has dragged on', ['pullback', 'sx']),
        grp('who', '誰套牢', 'Who is underwater', '最近買進的人有多少還在賺', 'How many recent buyers are still in profit', ['profit']),
        grp('pnl', '賣的人賺還是賠', 'Are sellers in profit or at a loss', '賣出的人是獲利了結還是認賠，是哪一群人在賣', 'Whether sellers are taking profit or cutting losses, and which holders are selling', [k_ for k_ in ['sopr', 'pnlr', 'spl', 'sthsig', 'conf', 'npl', 'agepl', 'lthvs', 'oldc', 'qexp', 'soprf'] if k_ != 'oldc' or 'oldc' in X]),
        grp('exh', '衰竭', 'Exhaustion', '賣壓在加大還是快耗盡', 'Is selling building up or running dry', ['rpl', 'rloss', 'svol', 'ssr', 'sec', 'mom', 'lthrl', 'lthpk']),
        grp('miners', '礦工', 'Miners', '礦工有沒有被迫關機、賣幣', 'Are miners being forced to switch off and sell', [k_ for k_ in ['miners', 'hashp', 'pcost'] if k_ in X]),
    ]
