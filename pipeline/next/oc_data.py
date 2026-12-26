# -*- coding: utf-8 -*-
"""鏈上內頁原型的資料：21 張圖的完整規格（多條線、色帶、門檻、標記、K 線、籌碼柱、背離連線），build.py 會 import。
顏色對照現有網站：s1→c3、s2→ac、s3→c4、s4／warn→c5、up→up、down→dn。"""
from daily1 import D1, D1s
import datetime as dt

def build(L, N, E, dn):
    o = L['onchain']; ch = L['chips']; cyc = L['cycle']
    R = lambda v, d=2: None if v is None else round(v, d)
    yr = lambda s: s[:4]
    ser = lambda c, **k: dict(c=c, **k)
    # ── 成本與位置 ──
    sb = o['sth_bands']['rows']; KS = [2, 1, .5, -.5, -1, -2]
    sb_rows = [[r[0], r[1], r[2]] + [round(r[2] * (r[3] + k * r[4])) for k in KS] + [R((r[1] / r[2] - 1) * 100, 2) if r[2] else None] for r in sb]
    c_sth = dict(k='sthgap', zh='短期持有者已實現價格（成本帶）', en='Short-Term Holder Realized Price Bands', hz='收盤離短期持有者成本', he='Close vs short-term holder cost', one=1, f='usd0', rows=sb_rows, hero=8,
      ser=[ser(1, zh='BTC 價格', en='BTC price', col='ink', w=1.3, op=.7), ser(3, zh='+2 標準差', en='+2σ', col='c3', dash='5 4', w=1.1), ser(4, zh='+1 標準差', en='+1σ', col='c5', w=1.1), ser(5, zh='+0.5 標準差', en='+0.5σ', col='c5', dash='2 3', w=.9),
           ser(6, zh='−0.5 標準差', en='−0.5σ', col='c4', dash='2 3', w=.9), ser(7, zh='−1 標準差', en='−1σ', col='c4', w=1.1), ser(8, zh='−2 標準差', en='−2σ', col='dn', dash='5 4', w=1.1), ser(2, zh='短期持有者成本', en='STH cost', col='ac', w=2),
           ser(9, hide=1, f='pct1')],
      dz='短期持有者是持有不到 155 天的幣。橘線是他們的平均成本，上下六條線是成本乘上近 4 年「價格 ÷ 成本」的平均加減幾個標準差。', de='Short-term holders are coins held under 155 days. The orange line is their average cost; the six lines around it are that cost times the 4-year mean of price ÷ cost, plus or minus standard deviations.')
    so = o.get('sthosc')   # 2026-11-15 短期震盪（oc_extra.sthosc_viz）：同一個比值改成和最近 140 天比，放在成本帶卡片的第二個檢視
    if so:
        sgn = lambda v, nd=2: (('%+.' + str(nd) + 'f') % v).replace('-', '−'); sym = lambda d_: d_[:7].replace('-', '/'); S_ = so['stats']; sa, sbu, sbe = S_['all'], S_['bull'], S_['bear']
        smk = [dict(d=dn(x['d']), v=x['v'], col='up' if x['bull'] else 'dn', up=0, zh='%s %s' % (sym(x['d']), sgn(x['v'])), en='%s %s' % (x['d'][:7], sgn(x['v']))) for x in so['lows']]
        c_sth['modes'] = [dict(mz='成本帶', me='Cost bands'),
                          dict(mz='短期震盪', me='Short-term swing', hz='短期震盪 · 和最近 %d 天比' % so['window'], he='Short-term swing · against the last %d days' % so['window'], one=0, f='s2', rows=so['rows'], p=2, hero=0, rng=1095,
                               ser=[ser(1, zh='短期震盪', en='Short-term swing', col='c5', w=1.5)],
                               refs=[dict(v=0, col='k2', solid=1), dict(v=1, col='k2'), dict(v=-1, col='k2')], marks=smk,
                               leg=[['k2', '+1 短期過熱、−1 短期超賣', '+1 short-term overheated, −1 short-term oversold', 'dash'], ['up', '牛市段的超賣（最深那天）', 'Oversold in a bull phase (deepest day)', 'ring'], ['dn', '熊市段的超賣', 'Oversold in a bear phase', 'ring']])]
        from say_data import own   # 2026-11-15 切到「短期震盪」時，右邊的讀數換成這個檢視自己的（成本帶的讀數是和 4 年比，不適用）
        sv, lo_ = so['value'], so['now']['lo']; brk = sv <= -1
        c_sth['modes'][1]['say'] = own([
            ('短期震盪', 'Short-term swing', sgn(sv), sgn(sv), 'warn' if brk else 'neu',
             '價格 ÷ 短期持有者成本，和最近 %d 天比偏離 %s 個「%d 倍標準差」。%s，對應價位約 $%s。' % (so['window'], sgn(sv), so['k'], '已經跌破 −1（短期超賣）' if brk else ('還沒跌破 −1' if sv < 0 else '在零上方'), format(lo_, ',')),
             'Price ÷ STH cost sits %s "%d standard deviations" from its %d-day average. %s; −1 corresponds to about $%s.' % (sgn(sv), so['k'], so['window'], 'It has broken below −1 (short-term oversold)' if brk else ('It has not broken −1' if sv < 0 else 'It is above zero'), format(lo_, ','))),
            ('現在是', 'Phase now', '牛市段' if so['bull'] else '熊市段', 'Bull phase' if so['bull'] else 'Bear phase', 'neu',
             '照網站的週期頂底，現在算%s。這個分法是事後才確定的：最近的%s被突破就要改。' % ('牛市段' if so['bull'] else '熊市段', '低點' if so['bull'] else '高點'),
             "By the site's cycle tops and bottoms this is a %s phase. That split is only settled afterwards: if the latest %s breaks, it changes." % ('bull' if so['bull'] else 'bear', 'low' if so['bull'] else 'high')),
            ('跌破 −1 之後 30 天', '30 days after breaking −1', '牛 %d/%d、熊 %d/%d 上漲' % (sbu['up'], sbu['n'], sbe['up'], sbe['n']), 'Up %d/%d bull, %d/%d bear' % (sbu['up'], sbu['n'], sbe['up'], sbe['n']), 'neu',
             '牛市段中位數 %s%%，熊市段中位數 %s%%、之後 30 天內中位數再跌 %s%%。合起來和任何一天差不多。' % (sgn(sbu['med'], 1), sgn(sbe['med'], 1), '%.1f' % abs(sbe['dd'])),
             'Median %s%% in bull phases; %s%% in bear phases, with a median further fall of %s%% within those 30 days. Taken together, about the same as any day.' % (sgn(sbu['med'], 1), sgn(sbe['med'], 1), '%.1f' % abs(sbe['dd'])))],
          '短期震盪 %s，%s（約 $%s）' % (sgn(sv), '已跌破 −1' if brk else '還沒跌破 −1', format(lo_, ',')), 'Short-term swing %s, %s (about $%s)' % (sgn(sv), 'below −1' if brk else 'not yet below −1', format(lo_, ',')))
        c_sth['dz'] += ('「短期震盪」把同一個比值（價格 ÷ 成本）改成和最近 %d 天比：偏離平均幾個「%d 倍標準差」，跌破 −1 是短期超賣，升破 +1 是短期過熱；看的是最近跌得急不急，成本帶看的是四年裡的位置。'
                        '2013 年以來第一次跌破 −1 共 %d 次：牛市段 %d 次，30 天後 %d 次上漲、中位數 %s%%；熊市段 %d 次，30 天後 %d 次上漲、中位數 %s%%，之後 30 天內中位數再跌 %s%%。'
                        '合起來 %d%% 上漲，和任何一天（%d%%）差不多。牛熊用事後才知道的週期頂底來分。只作讀值。'
                        % (so['window'], so['k'], sa['n'], sbu['n'], sbu['up'], sgn(sbu['med'], 1), sbe['n'], sbe['up'], sgn(sbe['med'], 1), ('%.1f' % abs(sbe['dd'])), round(sa['up'] / (sa['n'] or 1) * 100), S_['base']['up']))
        c_sth['de'] += (' "Short-term swing" takes the same ratio (price ÷ cost) against its last %d days: how many "%d standard deviations" it sits from the average. Below −1 is short-term oversold, above +1 short-term overheated; it shows how sharp the recent move was, while the bands show the position within four years. '
                        'Since 2013 it first fell below −1 %d times: %d in bull phases, with price higher 30 days later %d times and a median of %s%%; %d in bear phases, higher %d times with a median of %s%%, and a median further fall of %s%% within those 30 days. '
                        'Taken together price was higher %d%% of the time, about the same as any day (%d%%). Bull and bear are split by cycle tops and bottoms, which are only known afterwards. A reading only.'
                        % (so['window'], so['k'], sa['n'], sbu['n'], sbu['up'], sgn(sbu['med'], 1), sbe['n'], sbe['up'], sgn(sbe['med'], 1), ('%.1f' % abs(sbe['dd'])), round(sa['up'] / (sa['n'] or 1) * 100), S_['base']['up']))
    c_profit = dict(k='profit', zh='短期持有者獲利供給佔比', en='Short-Term Holder Supply in Profit (%)', f='p1', rows=ch['viz']['profit'], kw=1, ph=.4, dom=[0, 100],
      ser=[ser(1, zh='獲利比例', en='In profit', col='c4', fill=1)], refs=[dict(v=50, col='k2'), dict(v=97.5, col='dn', zh='97.5% 賣出線', en='97.5% sell line')], zones=[dict(lo=97.5, hi=100, col='dn', zh='高於 97.5% 賣出線', en='Above the 97.5% sell line', nz='97.5% 賣出線', ne='the 97.5% sell line')],
      leg=[['up', '週 K 收漲', 'Weekly candle up', 'box'], ['dn', '週 K 收跌', 'Weekly candle down', 'box']],
      dz='短期持有者手上的幣，有多少比例現在是賺的。上格是 BTC 週 K（對數刻度）。', de='The share of short-term holder coins currently in profit. Top pane: BTC weekly candles (log scale).')
    # 2026-11-16 使用者看了一張外面的圖（價格線照短期持有者獲利比例上色）後要求加的第二個檢視。比例取近 5 天的平均（資料每 2 天一點，取 3 點），顏色用全站的熱度色階
    try:
        _pp = {r[0]: r[1] for r in ch.get('conc_hist') or []}; _pr = ch['viz']['profit']; _hr = []
        for _i, _r in enumerate(_pr):
            _d = next((_k for _k in (_r[0], _r[0] - 1, _r[0] - 2, _r[0] - 3) if _k in _pp), None); _w = [x[1] for x in _pr[max(0, _i - 2):_i + 1] if x[1] is not None]
            if _d is not None and _w and _i >= 2: _hr.append([_r[0], _pp[_d], round(sum(_w) / len(_w), 1)])
        if len(_hr) > 300 and _hr[-1][0] == _pr[-1][0]:
            c_profit['modes'] = [dict(mz='獲利比例', me='Share'),
                dict(mz='塗在價格上', me='On the price', one=1, kw=0, dom=None, f='usd0', hero=1, hz='短期持有者獲利比例（5 日平均）', he='Short-term holders in profit (5-day average)', rows=_hr, refs=[], zones=[],
                     ser=[ser(1, zh='BTC 價格', en='BTC price', t='ramp', rc=2, heat=1), ser(2, hide=1, f='p1')],
                     leg=[['c3', '幾乎都在賠', 'Almost all at a loss', 'box'], ['up', '一半在賺', 'About half in profit', 'box'], ['ac', '幾乎都在賺', 'Almost all in profit', 'box']])]
            c_profit['dz'] += '「塗在價格上」把同一個比例（近 5 天的平均）變成價格線的顏色：越暖代表越多短期持有者在賺，越冷代表越多在賠。趨勢行情裡可以連續好幾個月都是暖色，暖色不等於頂，冷色也不等於底。只作讀值。'
            c_profit['de'] += ' "On the price" turns the same share (averaged over the last 5 days) into the colour of the price line: warmer means more short-term holders in profit, cooler more at a loss. In a trending market it can stay warm for months, so warm is not a top and cool is not a bottom. A reading only.'
    except Exception as _e: print('profit heat view skipped', _e)
    av = o['aviv']; _y5 = [e['start'][:4] for e in ((av.get('deep') or [{}])[0].get('eps') or [])] or ['2015', '2018', '2022']
    _y55z = '、'.join(_y5) + ' 這 %d 輪' % len(_y5); _y55e = ', '.join(_y5[:-1]) + ' and ' + _y5[-1] if len(_y5) > 1 else _y5[0]
    c_aviv = dict(k='aviv', zh='AVIV 比率：價格是活躍投資人成本的幾倍', en='AVIV Ratio: price as a multiple of active investors\' cost', f='x2', rows=av['rows'], p=1, log=1, ser=[ser(2, zh='價格 ÷ 真實市場均價', en='Price ÷ true market mean', col='ac', w=1.8)],
      zones=[dict(lo=None, hi=1, col='c4', zh='低於 1', en='Below 1', nz='1 以下', ne='below 1')], refs=[dict(v=1, col='c4'), dict(v=0.55, col='c4')], leg=[['c4', '1 以下', 'Below 1', 'box']],   # 2026-12-08 使用者要求：0.55 虛線（過去只有三輪熊底跌破，見 reads_cycle.deep_item）
      marks=[dict(d=dn(t['date']), v=t['value'], col='c5', up=1, zh=yr(t['date']) + ' ' + ('%.2f' % t['value']), en=yr(t['date']) + ' ' + ('%.2f' % t['value'])) for t in av['tops']] +
            [dict(d=dn(t['date']), v=t['value'], col='c4', up=0, zh=yr(t['date']) + ' ' + ('%.2f' % t['value']), en=yr(t['date']) + ' ' + ('%.2f' % t['value'])) for t in av['bottoms']],
      dz='這是什麼：真實市場均價是「還在市場裡活動的投資人，平均買在多少」：先排除放了很久沒動、可能已經遺失的幣，再算剩下的人的平均成本（Cointime 的算法）。價格除以它，大於 1 是這些人整體在賺，小於 1 是整體在賠。'
         '怎麼看：線是價格是成本的幾倍（對數刻度），1 以下的底色代表整體在賠；0.55 那條虛線是過去只有 ' + _y55z + '熊底跌破過的深度；標記是歷次週期的頂和底。'
         '要保留的地方：平均成本是模型推算的，和一般說的「實現價」不同；熊市可以在 1 以下待一年以上。',
      de='What it is: the true market mean is roughly what investors still active in the market paid on average: coins that have not moved for a very long time (some likely lost) are left out, and the average cost of the rest is worked out (the Cointime method). Price divided by it is above 1 when they are in profit as a group and below 1 when they are at a loss. '
         'How to read it: the line is price as a multiple of that cost (log scale); shading below 1 means a loss overall; the dashed line at 0.55 is a depth only the ' + _y55e + ' bear bottoms ever broke; markers show past cycle tops and bottoms. '
         'Caveats: the cost is modelled and differs from the usual realized price; bear markets can stay below 1 for more than a year.')
    ru = o['rup']; fl = ru['floor']; nr = ru.get('near') or {}; nh = nr.get('hi')   # 2026-11-11 近地板區（地板以上、37.5% 以下），舊資料沒有這一欄
    c_rup = dict(k='rup', zh='相對未實現獲利', en='Relative Unrealized Profit', f='p1', rows=ru['rows'], p=1, ser=[ser(2, zh='相對未實現獲利', en='Relative Unrealized Profit', col='c3', fill=1, w=1.8)],
      zones=[dict(lo=None, hi=fl, col='c4', zh='在地板區', en='In the floor zone', nz='地板區', ne='the floor zone')] + ([dict(lo=fl, hi=nh, col='c5', op=.13, zh='在近地板區', en='In the near-floor zone', nz='近地板區', ne='the near-floor zone')] if nh else []),
      refs=[dict(v=fl, col='c4', zh='地板 %g%%' % fl, en='Floor %g%%' % fl)], leg=[['c4', '地板區（≤ %g%%）' % fl, 'Floor zone (≤ %g%%)' % fl, 'box']] + ([['c5', '近地板區（%g–%g%%）' % (fl, nh), 'Near-floor zone (%g–%g%%)' % (fl, nh), 'box']] if nh else []),
      spans=[dict(a=dn(e['start']), b=dn(e['end']), col='c5', op=.16) for e in nr.get('eps') or []] + [dict(a=dn(e['start']), b=dn(e['end']), col='c4', op=.16) for e in ru['eps']],
      marks=[dict(d=dn(e['min_date']), v=e['min'], col='c4', up=0, zh='%s %.1f%%' % (yr(e['min_date']), e['min']), en='%s %.1f%%' % (yr(e['min_date']), e['min'])) for e in ru['eps']],
      dz='這是什麼：所有還沒賣的比特幣，照現在的價格算，帳面上賺的錢佔市值多少（只算賺的，不扣賠的）。熊市裡大家的獲利被吃掉，這個比例就往下掉；歷次熊市尾聲都跌到 %g%% 左右或更低，這裡叫週期地板。' % fl +
         '怎麼看：線是這個比例；青色區塊是歷次跌破地板的期間' + ('，淺黃區塊是 %g–%g%% 的近地板區（過去只在熊市後段到復甦初期出現）' % (fl, nh) if nh else '') + '，圓圈是每一次跌破時的最低點。'
         '要保留的地方：地板和近地板區是本站照 2012 年以來的歷史訂的，只有四五輪；跌進來之後常再跌一段。',
      de='What it is: for every unsold bitcoin, the paper gain at today\'s price, as a share of market cap (gains only, losses not netted). Bear markets eat into those gains and the share falls; near the end of every past bear market it dropped to about %g%% or lower, called the cycle floor here. ' % fl +
         'How to read it: the line is the share; cyan bands mark past stays below the floor' + ('; pale-yellow bands mark the %g–%g%% near-floor zone (seen only from late bear markets into early recoveries)' % (fl, nh) if nh else '') + '; circles mark the low of each stay. '
         'Caveats: the floor and near-floor zone are set by this site from history since 2012, only four or five cycles; price often fell further after getting here.')
    c_rupl = None; rl = o.get('rupl')   # 2026-12-08 使用者看了貝格先生「RUP 正式下穿 RUL」（Glassnode）後說「加一個視角」；照規則 ㊻（自己的門檻和回測）拆成獨立的卡，緊接在 rup 後面（oc_extra.rupl_viz）
    if rl and len(rl.get('rows') or []) > 300:
        from say_data import own
        ymz = lambda s_: s_[:7].replace('-', '/'); mdz = lambda s_: '%d/%d' % (int(s_[5:7]), int(s_[8:10])); mde_ = lambda s_: '%s %d' % (['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][int(s_[5:7]) - 1], int(s_[8:10]))
        a0 = lambda v: '%d%%' % abs(round(v)); p0 = lambda v: '—' if v is None else ('%+d%%' % round(v)).replace('-', '−'); U0 = lambda v: '$' + format(int(round(v)), ',')
        EP = [e for e in rl['eps'] if e['full']]; op = rl.get('open'); r1 = [e['r365'] for e in EP]; r1m = sorted(r1)[len(r1) // 2]; dds = [e['dd'] for e in EP]
        lis = sorted(e['low_in'] for e in EP); neg = [e for e in EP if e['r365'] <= 0]; b1 = rl['base365']; rp_ = rl['rp']
        mo_ = lambda d_: round(d_ / 30.4)
        near_ = lambda d_: min(rl['rows'], key=lambda r: abs(r[0] - d_))
        mk = [dict(d=dn(e['min_date']), v=e['rul'], col='c4', up=1, **(dict(zh='%s 起 %d 天' % (ymz(e['start']), e['days']), en='%s, %d day%s' % (e['start'][:7], e['days'], '' if e['days'] == 1 else 's')) if e['days'] >= 30 else {}))   # 不到 30 天的（2020/03）只留圓圈，標籤會和 2018 撞在一起
              for e in rl['eps'] if e['start'] >= '2013-01-01' and not e['open']]
        if op: mk.append(dict(d=dn(op['min_date']), v=op['rul'], col='ac', up=1, zh='%s 起第 %d 天' % (mdz(op['start']), op['days']), en='Day %d since %s' % (op['days'], mde_(op['start']))))
        c_rupl = dict(k='rupl', zh='相對未實現獲利與虧損', en='Relative Unrealized Profit vs Loss', hz='獲利減虧損（＝NUPL）', he='Profit minus loss (= NUPL)', f='p1', rows=rl['rows'], p=1, hero=2,
          src='Bitview · ' + mdz(rl['date']), srce='Bitview · ' + mde_(rl['date']),
          ser=[ser(2, zh='相對未實現獲利（RUP）', en='Relative Unrealized Profit (RUP)', col='up', w=1.6, noext=1), ser(3, zh='相對未實現虧損（RUL）', en='Relative Unrealized Loss (RUL)', col='dn', w=1.6, noext=1), ser(4, zh='獲利減虧損', en='Profit minus loss', hide=1)],
          spans=[dict(a=dn(e['start']), b=dn(e['end']), col='c4', op=.16) for e in rl['eps'] if e['end'] >= '2013-01-01'], marks=mk,
          leg=[['c4', '虧損大過獲利的期間', 'Stretches with loss above profit', 'box']],
          dz='這是什麼：所有還沒賣的比特幣照現在的價格算，帳面賺的錢佔市值多少（綠線，RUP），帳面賠的錢佔市值多少（紅線，RUL）。兩條相減就是 NUPL，所以紅線跑到綠線上面，等於整個市場帳面在賠：MVRV 跌破 1、價格跌破已實現價格（全體平均成本%s）。'
             '怎麼看這張圖：青色區塊是紅線在上面的期間（60 天內再交叉算同一段），標記寫那一段從哪個月開始、待了幾天。2011 年那段紅線衝到市值的近 200%%，圖從 2013 年畫起，回測照樣算進去。'
             '要保留的地方：2011 年以來只有 %d 段，都在週期底部附近；但交叉那天不是最低點，之後一年內還再跌 %s 到 %s，最低點在交叉後 %d–%d 天。和「MVRV 估值帶」「減半後的 MVRV」看的是同一條成本線，差在畫法。只作讀值。'
             % ('，現在 %s' % U0(rp_) if rp_ else '', len(EP), a0(max(dds)), a0(min(dds)), lis[0], lis[-1]),
          de='What it is: for every unsold bitcoin at today\'s price, paper gains as a share of market cap (green, RUP) and paper losses as a share of market cap (red, RUL). The difference is NUPL, so red above green means the market as a whole is underwater: MVRV below 1, price below the realized price (the average cost of all holders%s). '
             'How to read it: teal bands mark stretches with red above green (a new cross within 60 days counts as the same stretch); labels give the month each began and how many days it lasted. In 2011 red reached almost 200%% of market cap, so the chart starts in 2013; the backtest still includes it. '
             'Caveats: only %d stretches since 2011, all near cycle bottoms, but the cross was not the low: price fell another %s to %s within the year, with the low %d–%d days after the cross. It measures the same cost line as "MVRV Pricing Bands" and "MVRV Since Each Halving", drawn differently. A reading only.'
             % (', now %s' % U0(rp_) if rp_ else '', len(EP), a0(max(dds)), a0(min(dds)), lis[0], lis[-1]))
        if rl['below']:
            sz = '帳面虧損 %.1f%% 大過帳面獲利 %.1f%%（佔市值）%s：整體市場在賠，過去只在週期底部附近出現；但交叉之後還常再跌一段。' % (rl['rul'], rl['rup'], '，這一段第 %d 天' % op['days'] if op else '')
            se = 'Paper losses of %.1f%% exceed paper profits of %.1f%% (of market cap)%s: the market as a whole is underwater, seen only near past cycle bottoms, though price often fell further after the cross.' % (rl['rul'], rl['rup'], ', day %d of this stretch' % op['days'] if op else '')
        else:
            sz = '帳面獲利 %.1f%% 大過帳面虧損 %.1f%%（佔市值），整體市場還在賺。' % (rl['rup'], rl['rul']); se = 'Paper profits of %.1f%% exceed paper losses of %.1f%% (of market cap); the market as a whole is still in profit.' % (rl['rup'], rl['rul'])
        c_rupl['say'] = own([
            ('虧損 vs 獲利', 'Loss vs profit', '%.1f%% / %.1f%%' % (rl['rul'], rl['rup']), '%.1f%% / %.1f%%' % (rl['rul'], rl['rup']), 'warn' if rl['below'] else 'neu',
             ('紅線 %.1f%%、綠線 %.1f%%，相差 %.1f 個百分點（NUPL %.2f）。' % (rl['rul'], rl['rup'], abs(rl['gap']), rl['gap'] / 100))
             + ('這一段從 %s 開始，%s 最深：虧損 %.1f%%、獲利 %.1f%%。' % (mdz(op['start']), mdz(op['min_date']), op['rul'], op['rup']) if op else '')
             + ('收盤 %s，已實現價格 %s。' % (U0(rl['px']), U0(rp_)) if rp_ else ''),
             ('Red %.1f%%, green %.1f%%, %.1f points apart (NUPL %.2f). ' % (rl['rul'], rl['rup'], abs(rl['gap']), rl['gap'] / 100))
             + ('This stretch began on %s and was deepest on %s: loss %.1f%%, profit %.1f%%. ' % (mde_(op['start']), mde_(op['min_date']), op['rul'], op['rup']) if op else '')
             + ('Close %s, realized price %s.' % (U0(rl['px']), U0(rp_)) if rp_ else '')),
            ('交叉之後', 'After the cross', '再跌 %s–%s' % (a0(max(dds)), a0(min(dds))), 'Another %s–%s lower' % (a0(max(dds)), a0(min(dds))), 'neu',
             '；'.join('%s 交叉，%d 天後到最低、再跌 %s' % (ymz(e['start']), e['low_in'], a0(e['dd'])) for e in EP) + '。交叉時離最低點多半還有 3 個月以上。',
             '; '.join('%s cross, low %d days later, another %s down' % (e['start'][:7], e['low_in'], a0(e['dd'])) for e in EP) + '. At the cross the low was usually still three months or more away.'),
            ('一年後', 'A year later', '%d / %d 段漲' % (sum(x > 0 for x in r1), len(r1)), 'Up in %d of %d' % (sum(x > 0 for x in r1), len(r1)), 'neu',
             '從第一天交叉算，一年後 %d 段裡 %d 段比當時高，中位數 %s；任一天是 %d%% 比較高、中位數 %s，交叉沒有比較好。%s' % (len(r1), sum(x > 0 for x in r1), p0(r1m), b1['up'], p0(b1['med']),
                 ''.join('%s 那段在下面待了 %d 天，一年後還是 %s。' % (ymz(e['start']), e['days'], p0(e['r365'])) for e in neg)),
             'Counting from the first day of each cross, price was higher a year later in %d of %d, median %s (any day: %d%%, median %s), so the cross did no better.%s' % (sum(x > 0 for x in r1), len(r1), p0(r1m), b1['up'], p0(b1['med']),
                 ''.join(' The %s stretch stayed below for %d days and was still %s a year later.' % (e['start'][:7], e['days'], p0(e['r365'])) for e in neg)))],
            sz, se)
        # 2026-12-14 使用者看了 Glassnode「減半前 500 天內都跌破已實現價格、之後都站回去」後說「加這個視圖」：每一段跌破的第一天、離下一次減半幾天、
        #   之後一年內又跌多少、最低在第幾天、多久站回（段落照這張卡的定義：60 天內再跌破算同一段，最後一天跌破的隔天算站回）。views5.py 接在「美元金額」後面
        import datetime as _dtr
        HV_ = ['2012-11-28', '2016-07-09', '2020-05-11', '2024-04-20', '2028-04-15']   # 2028 是估計（pcost.NEXT_HALV、stage_viz 同一個日子）
        dd_ = lambda a, b: (_dtr.date.fromisoformat(b) - _dtr.date.fromisoformat(a)).days
        def _eprow(e):
            h = min(x for x in HV_ if x >= e['start']); th = dd_(e['start'], h); est = h == HV_[-1]
            if e['open']:
                return dict(zh='%s 跌破（這一次）' % ymz(e['start']), en='%s break (this one)' % e['start'][:7], v=p0(e['dd']), ve=p0(e['dd']), col='ac',
                            nz='離減半%s %d 天 · 第 %d 天，還沒站回 · 到目前最低在 %s' % ('約' if est else '', th, dd_(e['start'], rl['date']) + 1, mdz(e['low_date'])),
                            ne='%s%d days before the halving · day %d, not reclaimed yet · lowest so far on %s' % ('about ' if est else '', th, dd_(e['start'], rl['date']) + 1, mde_(e['low_date'])))
            bk = dd_(e['start'], e['end']) + 1; sh = e['days'] < 30
            ry, rye = ('一年後 ' + p0(e['r365']), p0(e['r365']) + ' a year later') if e['r365'] is not None else ('還沒滿一年，漲跌未定', 'less than a year ago, outcome open')   # 2026-12-26 剛站回的這一段沒有一年後的漲跌，曾讓整站建不起來
            return dict(zh='%s 跌破' % ymz(e['start']), en='%s break' % e['start'][:7], v=p0(e['dd']) if e['dd'] else '0%', ve=p0(e['dd']) if e['dd'] else '0%', col='k2' if sh else 'dn',
                        nz='離減半 %d 天 · %s · %d 天後站回（%s）· %s' % (th, '當天就是最低' if e['low_in'] == 0 else '最低在 %d 天後（%s）' % (e['low_in'], ymz(e['low_date'])), bk, ymz(e['end']), ry),
                        ne='%d days before the halving · %s · reclaimed after %d days (%s) · %s' % (th, 'the low was that day' if e['low_in'] == 0 else 'low %d days later (%s)' % (e['low_in'], e['low_date'][:7]), bk, e['end'][:7], rye))
        big = [e for e in rl['eps'] if not e['open'] and e['days'] >= 30]
        if big:
            bks = [dd_(e['start'], e['end']) + 1 for e in big]; ths = [dd_(e['start'], min(x for x in HV_ if x >= e['start'])) for e in big]
            nowz = ('這一次從 %s 開始，離下一次減半約 %d 天，第 %d 天，到目前最多再跌 %s。' % (mdz(op['start']), dd_(op['start'], HV_[-1]), dd_(op['start'], rl['date']) + 1, a0(op['dd']))) if op else '現在沒有在已實現價格下面。'
            nowe = ('This one began on %s, about %d days before the next halving; day %d, at most %s lower so far.' % (mde_(op['start']), dd_(op['start'], HV_[-1]), dd_(op['start'], rl['date']) + 1, a0(op['dd']))) if op else 'Price is not below the realized price now.'
            c_rupl['_eps'] = dict(mz='每次跌破之後', me='After each break', **(dict(hz='這一次跌破已實現價格的第幾天', he='Days since this break below the realized price', hs=dict(v=dd_(op['start'], rl['date']) + 1, f='n0')) if op else dict(hz='跌破已實現價格之後', he='After falling below the realized price')),
              list=dict(rows=[_eprow(e) for e in rl['eps']][::-1]),
              say=own([
                ('這一次', 'This time', ('第 %d 天' % (dd_(op['start'], rl['date']) + 1)) if op else '沒有', ('Day %d' % (dd_(op['start'], rl['date']) + 1)) if op else 'None', 'neu', nowz, nowe),
                ('過去 %d 次' % len(big), 'Past %d' % len(big), '再跌 %s–%s' % (a0(max(e['dd'] for e in big)), a0(min(e['dd'] for e in big))), 'Another %s–%s' % (a0(max(e['dd'] for e in big)), a0(min(e['dd'] for e in big))), 'neu',
                 '；'.join('%s 跌破，離減半 %d 天，再跌 %s，%d 天後站回' % (ymz(e['start']), t, a0(e['dd']), b) for e, t, b in zip(big, ths, bks)) + '。都站回去了，但要 %d–%d 天。' % (min(bks), max(bks)),
                 '; '.join('%s break, %d days before the halving, another %s down, reclaimed after %d days' % (e['start'][:7], t, a0(e['dd']), b) for e, t, b in zip(big, ths, bks)) + '. All were reclaimed, but it took %d–%d days.' % (min(bks), max(bks))),
                ('離減半', 'Before the halving', '%d–%d 天' % (min(ths), max(ths)), '%d–%d days' % (min(ths), max(ths)), 'neu',
                 '過去幾次第一天跌破，離下一次減半 %d–%d 天；「減半前 500 天內都跌破過」成立，但多數是更早就跌破、500 天的框只框到後半段。2020/03 疫情那次只待 %d 天，不算一輪。' % (min(ths), max(ths), next((e['days'] for e in rl['eps'] if e['start'][:7] == '2020-03'), 6)),
                 'Past first breaks came %d–%d days before the next halving; "below at some point in the 500 days before each halving" holds, but most breaks started earlier and the 500-day box only catches their later part. The March 2020 Covid dip lasted %d days and does not count as a cycle.' % (min(ths), max(ths), next((e['days'] for e in rl['eps'] if e['start'][:7] == '2020-03'), 6)))],
                '跌破已實現價格之後，過去 %d 次都站回去了，但先再跌 %s–%s、要 %d–%d 天；這次是第 %d 天。' % (len(big), a0(max(e['dd'] for e in big)), a0(min(e['dd'] for e in big)), min(bks), max(bks), dd_(op['start'], rl['date']) + 1) if op else
                '過去 %d 次跌破已實現價格，都站回去了，但先再跌 %s–%s、要 %d–%d 天。' % (len(big), a0(max(e['dd'] for e in big)), a0(min(e['dd'] for e in big)), min(bks), max(bks)),
                'After falling below the realized price, all %d past times were reclaimed, but only after another %s–%s drop and %d–%d days%s.' % (len(big), a0(max(e['dd'] for e in big)), a0(min(e['dd'] for e in big)), min(bks), max(bks), '; this is day %d' % (dd_(op['start'], rl['date']) + 1) if op else '')),
              dz='這是什麼：每一次價格跌破已實現價格（全體平均成本，也就是 MVRV 跌破 1、紅線跑到綠線上面）的那一段，一列一段，最新的在上面。'
                 '怎麼看：大字是從跌破那天收盤算起，一年內最多又跌多少；小字是那天離下一次減半幾天、最低點在幾天後、幾天後站回（60 天內再跌破算同一段，最後一次跌破的隔天算站回）、一年後漲跌。'
                 '要保留的地方：2011 年以來只有 5 段（2020/03 只待 6 天），都在週期底部附近，但跌破那天不是最低點；Glassnode 說的「減半前 500 天內都跌破過」在這份資料也成立，不過多數是更早就跌破了。下一次減半的日子是估計的。只作讀值。',
              de='What it is: every stretch when price fell below the realized price (the average cost of all holders: MVRV below 1, red above green), one row each, newest first. '
                 'How to read it: the large figure is the most price fell further within a year, from the close on the day of the break; the small print gives how many days before the next halving it began, when the low came, how many days until it was reclaimed (a new break within 60 days counts as the same stretch; the day after the last break counts as reclaimed), and the change a year later. '
                 'Caveats: only 5 stretches since 2011 (March 2020 lasted 6 days), all near cycle bottoms, but the break was never the low. Glassnode\'s "below at some point in the 500 days before each halving" holds in this data too, though most breaks began earlier. The next halving date is an estimate. A reading only.')
    cs = ch['conc_stats']; co = ch['cohort']; pr = co['price']
    from conc_bt import bt as conc_bt   # 2026-11-26 使用者「加」（Murphy：集中度最好回落到 6% 以下）：7 日平均線、6% 線、高檔之後第一次降到 6% 以下的回測
    ch_ = ch['conc_hist']; cb = conc_bt(ch_); import datetime as _dt; cmd = lambda n: (lambda t: '%d/%d' % (t.month, t.day))(_dt.date(1970, 1, 1) + _dt.timedelta(int(n)))
    c_conc = dict(k='conc', zh='籌碼集中度', en='Supply concentration', f='p1', rng=365, rows=[[r[0], r[1], R(r[2], 2), cb['ma'][i_]] for i_, r in enumerate(ch_)], p=1, ph=.46, hero=0,
      ser=[ser(3, zh='7 日平均', en='7-day average', col='c4', fill=1, w=1.8), ser(2, zh='每日', en='Daily', col='c4', w=.8, op=.45)],
      refs=[dict(v=cb['p90'], col='c5', zh='前 10%%（%.1f%%）' % cb['p90'], en='top 10%% (%.1f%%)' % cb['p90']), dict(v=cb['lo'], col='c3', zh='6%', en='6%')],
      marks=[dict(d=e['pk_dn'], v=e['pk'], col='c5', up=1) for e in cb['ev']] + [dict(d=e['dn'], v=e['v'], col='c3', up=0) for e in cb['ev']] +
            ([dict(d=cb['cur']['pk_dn'], v=cb['cur']['pk'], col='c5', up=1, zh='%s %.1f%%' % (cmd(cb['cur']['pk_dn']), cb['cur']['pk']), en='%s %.1f%%' % (cmd(cb['cur']['pk_dn']), cb['cur']['pk']))] if cb['cur'] else []),
      zones=[dict(lo=cb['p90'], hi=None, col='c5', zh='在前 10% 高水位', en='In the top 10%', nz='前 10% 高水位', ne='the top-10% line')],
      hist=dict(w=co['width'], bins=[[r[0], round(r[1]), round(r[2])] for r in co['rows']]), pbox=[(L['chips'].get('flow', {}).get('conc5') or {}).get('lo') or round(pr * .95), (L['chips'].get('flow', {}).get('conc5') or {}).get('hi') or round(pr * 1.05)],
      leg=[['c3', '長期持有者籌碼', 'Long-term holder supply', 'box'], ['ac', '短期持有者籌碼', 'Short-term holder supply', 'box'], ['c4', '現價 ±5% 區間', '±5% of price', 'box'],
           ['c5', '前 10% 高水位，圓圈＝那一波的高點', 'Top-10% line; circles mark each wave\'s high', 'dash'], ['c3', '6%，圓圈＝高檔之後第一次降到這裡', '6%; circles mark the first drop here after a high', 'dash']],
      dz='這是什麼：最後一次移動的價格落在現價上下 5%% 內的幣，佔全部供給的比例。比例高，代表很多人的成本擠在現價附近，價格一離開這一帶，賺賠變化大的人很多，波動容易放大；比例降下來，代表籌碼已經往上下散開。'
         '怎麼看：粗線是 7 日平均（每日值很跳，細線是每日）。黃色虛線是 2018 年以來的前 10%% 高水位（%.1f%%），藍紫色虛線是 6%%；黃圈是每一波衝上高檔的高點，藍紫圈是之後第一次降到 6%% 以下。上格右邊的橫條是各價位的籌碼：紫是長期持有者、橘是短期持有者。'
         '要保留的地方：集中度只說波動會不會放大，不說往哪邊；6%% 這條線來自一位分析師的經驗值，網站拿 2018 年以來的資料回測過，只有 %d 次。' % (cb['p90'], len(cb['ev'])),
      de='What it is: coins whose last move happened within 5%% of the current price, as a share of all supply. A high share means many holders\' costs are packed around the current price, so a move out of this band changes a lot of people\'s profit or loss and swings tend to grow; a falling share means supply has spread out above and below. '
         'How to read it: the thick line is the 7-day average (the daily value is jumpy; the thin line is daily). The yellow dashed line is the top 10%% since 2018 (%.1f%%), the blue-violet dashed line is 6%%; yellow circles mark each wave\'s high, blue-violet circles the first drop below 6%% afterwards. The bars at the right of the top pane show supply by price: violet for long-term holders, orange for short-term. '
         'Caveats: concentration says whether swings grow, not which way; the 6%% line is one analyst\'s rule of thumb, which the site backtested on data since 2018: only %d cases.' % (cb['p90'], len(cb['ev'])))
    ll = o['lthloss']; pk = ll['peaks']
    c_lthloss = dict(k='lthloss', zh='長期持有者虧損供給佔比', en='Long-Term Holder Supply in Loss (%)', f='p1', rows=ll['rows'], p=2, ser=[ser(1, zh='長期持有者虧損比例', en='LTH supply in loss', col='c4', w=1.5)],
      zones=[dict(lo=42, hi=48, col='dn', zh='在歷輪底部區', en='In the past-bottoms zone', nz='歷輪底部區', ne='the past-bottoms zone')], leg=[['dn', '歷輪底部區 42–48%', 'Past bottoms 42–48%', 'box'], ['dn', '這輪高點', "This cycle's peak", 'dash']],
      marks=[dict(d=dn(p['date']), v=p['value'], col='dn', up=1, zh='%s %.1f%%' % (p['date'][:7].replace('-', '/'), p['value']), en='%s %.1f%%' % (p['date'][:7].replace('-', '/'), p['value'])) for p in pk],
      segs=[dict(a=dn(pk[-1]['date']), v=pk[-1]['value'], col='dn')] if pk else [],
      dz='這是什麼：長期持有者是手上的幣放了 155 天以上沒動的人，通常是最不容易被嚇跑的一群。這張是他們的幣裡，現在價格低於持有成本（帳面虧損）的比例。熊市底部時，連這群人也大多套牢，比例會衝到高點。'
         '怎麼看：紅底是 2019 年以來歷輪熊底的高點區（42–48%），紅點標出各輪的高點，虛線是這一輪到目前的高點。過去脫離底部之後，這個比例都沒再超過那一輪的高點；超過虛線，等於這個規律被打破。'
         '要保留的地方：不只受價格影響，幾個月前高價買幣的人放滿 155 天也會被算進來，價格不跌比例也會升；只有 3–4 輪，是事後看出的規律。',
      de='What it is: long-term holders are those whose coins have sat unmoved for 155+ days, usually the group least easily shaken out. This chart is the share of their coins now worth less than they paid (at a paper loss). At bear-market bottoms even this group is mostly underwater, and the share spikes. '
         'Reading it: the red band is where past bear bottoms peaked since 2019 (42–48%), red dots mark each cycle\'s peak, and the dashed line is this cycle\'s peak so far. After leaving past bottoms the share never went back above that cycle\'s peak; a move above the dashed line would break the pattern. '
         'Caveats: not price alone: people who bought high a few months ago become long-term holders after 155 days, lifting the share even when price stalls; only 3–4 cycles, and a pattern seen in hindsight.')
    lx_ = (o.get('bvx') or {}).get('lthx')
    if lx_ and len(lx_.get('rows') or []) > 300:   # 2026-11-25 使用者「加，附上口徑說明」：第二個檢視，扣掉放了 10 年以上的幣（bv_more 第 9 段）；扣法會墊高比例，口徑說明和固定扣法的對照一起寫
        from say_data import own
        P1 = lambda v: '%.1f%%' % v; pk_ = lx_['peaks']; pv, cur_ = pk_[:-1], pk_[-1]; rec = lx_['ex'] > max(q['ex']['v'] for q in pv)
        fx = [q for q in pv if q['fix']['d'] >= '2018-01-01']; fhi = max(fx, key=lambda q: q['fix']['v']); frec = lx_['fix'] > fhi['fix']['v']
        wan_ = lambda v: '%d 萬' % round(v / 1e4); mil_ = lambda v: '%.2fM' % (v / 1e6)
        fz = '改成每個時點都扣同一批幣（2012 年以前最後一次移動、之後沒動的），現在 %s，%s%s' % (P1(lx_['fix']), '、'.join('%s 年熊底 %s' % (q['fix']['d'][:4], P1(q['fix']['v'])) for q in fx), '，現在也是最高' if frec else '，現在就不是最高')
        fe = 'Excluding the same coins at every point instead (last moved before 2013 and still unmoved), it is %s now against %s at past bear bottoms%s' % (P1(lx_['fix']), ' and '.join('%s in %s' % (P1(q['fix']['v']), q['fix']['d'][:4]) for q in fx), ', so it is the highest that way too' if frec else ', so it is not the highest that way')
        c_lthloss['modes'] = [dict(mz='全部長期持有者', me='All long-term holders'),
          dict(mz='扣掉十年老幣', me='Excluding 10-year-old coins', hz='扣掉放了 10 年以上的幣，長期持有者虧損比例', he='Long-term holders at a loss, excluding coins unmoved for 10+ years', src='Bitview · {d}',
               f='p1', rng=0, p=1, hero=1, rows=lx_['rows'], zones=[], segs=[],
               ser=[ser(2, zh='不扣', en='All long-term holders', col='c3', w=1, op=.7), ser(3, zh='扣掉十年老幣', en='Excluding 10-year-old coins', col='c5', w=1.8)],
               marks=[dict(d=q['ex']['dn'], v=q['ex']['v'], col='c5', up=1, zh=P1(q['ex']['v']), en=P1(q['ex']['v'])) for q in pk_],
               leg=[['c5', '扣掉十年老幣：各輪熊底的高點', 'Excluding old coins: peak at each bear bottom', 'ring']],
               dz='這是什麼：同一張圖，但扣掉放了 10 年以上沒動的幣（現在 %s顆，全部在賺錢）；細線是不扣的。'
                  '怎麼看：圓圈標出各輪熊底時的高點。扣掉之後%s。'
                  '要保留的地方：這有一部分是扣法造成的。10 年以上的幣 %s 年才開始有，一輪比一輪多，又幾乎永遠在賺錢，扣得越多比例就被墊得越高；2015 年根本沒有這種幣，兩條線是同一條。%s。所以「比前幾輪都痛」要看怎麼扣。資料是 Bitview，長期持有者的算法和預設檢視（CheckOnChain）略有不同。只作讀值。' % (
                    wan_(lx_['old']), '現在比前三輪熊底都高' if rec else '現在還沒超過前幾輪熊底', lx_['old_first'][:4], fz),
               de='What it is: the same chart, leaving out coins unmoved for 10+ years (%s coins now, all in profit); the thin line leaves them in. '
                  'Reading it: circles mark each cycle\'s peak at the bear bottom. Excluded this way it is %s. '
                  'Caveats: part of that comes from the method. Coins aged 10+ years only appear from %s, grow each cycle and sit in profit almost always, so the more you take out, the higher the share is pushed; in 2015 there were none, and the two lines are the same. %s. So "more pain than past cycles" depends on what you exclude. Bitview data; its long-term holder definition differs slightly from the CheckOnChain default view. A reading only.' % (
                    mil_(lx_['old']), 'above all three past bear bottoms now' if rec else 'not yet above past bear bottoms', lx_['old_first'][:4], fe))]
        # 2026-11-25 改寫（WRITING.md）：條目併成三條；標題先講現在的位置，再講「要看怎麼扣」
        if rec and not frec:
            lsz = '扣掉十年老幣後，長期持有者有 %s 套牢，比前三輪熊底都高；但換一種扣法就不是最高，「比以前都痛」要打折看。' % P1(lx_['ex'])
            lse = 'Excluding 10-year-old coins, %s of long-term holders\' coins are underwater, above all three past bear bottoms; counted another way it is not the highest, so "more pain than ever" needs a discount.' % P1(lx_['ex'])
        elif rec:
            lsz = '扣掉十年老幣後，長期持有者有 %s 套牢，比前三輪熊底都高，換一種扣法也一樣：這一輪長期持有者比以前更痛。' % P1(lx_['ex'])
            lse = 'Excluding 10-year-old coins, %s of long-term holders\' coins are underwater, above all three past bear bottoms, and the other way of counting agrees: this cycle hurts long-term holders more.' % P1(lx_['ex'])
        else:
            lsz = '扣掉十年老幣後，長期持有者有 %s 套牢，還沒超過前幾輪熊底的高點。' % P1(lx_['ex'])
            lse = 'Excluding 10-year-old coins, %s of long-term holders\' coins are underwater, not yet above past bear-bottom peaks.' % P1(lx_['ex'])
        c_lthloss['modes'][1]['say'] = own([
            ('扣掉老幣之後', 'Excluding old coins', P1(lx_['ex']), P1(lx_['ex']), 'neu',
             '長期持有者手上約 %s顆在虧損；放了 10 年以上的 %s顆全部在賺錢，扣掉之後比例就變高。30 天前是 %s。' % (wan_(lx_['coins']), wan_(lx_['old']), P1(lx_['ex30'])),
             'About %s long-term holder coins are underwater; the %s coins aged 10+ years are all in profit, so taking them out raises the share. It was %s 30 days ago.' % (mil_(lx_['coins']), mil_(lx_['old']), P1(lx_['ex30']))),
            ('和前幾輪熊底比', 'Against past bear bottoms', '這一輪最高 ' + P1(cur_['ex']['v']), 'This cycle\'s high ' + P1(cur_['ex']['v']), 'neu',
             '同樣扣法，前 %d 輪熊底的高點在 %s–%s；這一輪的高點在 %s。不扣的話這一輪是 %s，和以前差不多。' % (len(pv), P1(min(q['ex']['v'] for q in pv)), P1(max(q['ex']['v'] for q in pv)), cur_['ex']['d'][5:].replace('-', '/'), P1(cur_['raw']['v'])),
             'Counted the same way, the past %d bear-bottom peaks were %s–%s; this cycle\'s came on %s. Left in, this cycle is %s, about the same as before.' % (len(pv), P1(min(q['ex']['v'] for q in pv)), P1(max(q['ex']['v'] for q in pv)), cur_['ex']['d'][5:].replace('-', '/'), P1(cur_['raw']['v']))),
            ('換一種扣法', 'Counted another way', '也是最高' if frec else '就不是最高', 'Still the highest' if frec else 'Not the highest', 'neu',
             '老幣一輪比一輪多，扣得越多比例被墊得越高。%s。' % fz, 'Old coins grow each cycle, and the more you take out the higher the share is pushed. %s.' % fe)],
            sz=lsz, se=lse)
    # ── 賣出的人賺還是賠 ──
    so = ch['viz']['sopr']; KD = dict(easing=('up', '賣壓遞減', 'Easing'), heavier=('dn', '賣壓加重', 'Heavier'), flat=('k2', '持平', 'Flat'))
    def dip(d):
        k = KD.get(d.get('kind'), ('k2', None, None)); return dict(d=d['x'], v=d['sopr'], col=k[0], up=0, zh=k[1], en=k[2])
    c_sopr = dict(k='sopr', zh='短期持有者 SOPR（已花費產出利潤率）', en='Short-Term Holder SOPR', f='n3', rows=so['rows'], p=2, ser=[ser(1, zh='STH-SOPR', en='STH-SOPR', col='c3', w=1.6)],
      zones=[dict(lo=None, hi=1, col='dn', zh='低於 1，賠錢賣', en='Below 1: selling at a loss', nz='1 以下', ne='below 1')], refs=[dict(v=1, col='k2', zh='1.0＝賣在成本', en='1.0 = selling at cost')], marks=[dip(d) for d in so['dips']],
      leg=[['up', '賣壓遞減', 'Easing', 'ring'], ['dn', '賣壓加重', 'Heavier', 'ring']],
      dz='短期持有者賣出的價格除以買進的價格。低於 1 是賠錢賣。圓圈是每次跌破 1 的低點，和上一次比是加重還是遞減。', de='The price short-term holders sell at, divided by the price they paid. Below 1 means selling at a loss. Circles mark each dip below 1 and whether it was heavier or lighter than the one before.')
    sp = o['sth_pnl']['rows']
    c_pnl = dict(k='pnlr', zh='短期持有者已實現獲利與已實現虧損', en='Short-Term Holder Realized Profit and Loss', hz='獲利 ÷ 虧損', he='Profit ÷ loss', f='btc0', rows=[[r[0], r[1], r[2], r[3], R(r[1] / r[2], 3) if r[2] else None] for r in sp], p=3, log=1, hero=2,
      ser=[ser(1, zh='已實現獲利', en='Realized profit', col='up', w=1.6), ser(2, zh='已實現虧損', en='Realized loss', col='dn', w=1.6), ser(4, hide=1, f='x2')],
      dz='短期持有者當天實現的獲利和虧損（顆，對數刻度）。橘線在綠線上面，就是認賠的比較多。', de='Profit and loss realized by short-term holders each day (BTC, log scale). Orange above green means more loss-taking.')
    cf = o['sthconf']; nb = cf.get('nb', .05)
    c_conf = dict(k='conf', zh='對趨勢的信心', en='Confidence in the trend', f='n3', rows=cf['rows'], p=1, ph=.38, minr=.15,
      top=[ser(2, zh='賣出的人的成本', en='Cost of coins sold', col='c3'), ser(3, zh='還在持有的人的成本', en='Cost of coins still held', col='ac')],
      ser=[ser(4, zh='信心（7 日）', en='Confidence (7-day)', t='bar', nb=nb, mid='c5')] + D1s(cf['rows'], 5, zh='每日', en='Daily'), zones=[dict(lo=-nb, hi=nb, col='c5')],
      leg=[['up', '偏有信心（≥ +%g）' % nb, 'Confident (≥ +%g)' % nb, 'box'], ['dn', '信心不足（≤ −%g）' % nb, 'Lacking confidence (≤ −%g)' % nb, 'box'], ['c5', '轉換期', 'Transition', 'box']],
      dz='短期持有者這 7 天賣出的幣的成本，和他們整體成本的差，除以收盤。上格兩條線就是這兩個成本；下格柱子是 7 天的值，灰色細線是只用當天賣出的幣算的值。', de='Cost of the coins short-term holders sold in 7 days, minus their overall cost, divided by the close. The two lines in the top pane are those two costs; the bars below are the 7-day value and the thin grey line uses only the coins sold that day.')
    npl = o['npl']; c30 = npl['cum30']
    c_npl = dict(k='npl', zh='淨已實現損益', en='Net Realized Profit/Loss', f='usdM', wide=1,   # 整排寬（2026-11-12 使用者：「這個圖需要比較寬的空間顯示」）：上格價格線上有圓圈、下格是每日柱子，半寬時 180 天擠在一起
       dz='全網每天實現的獲利減掉虧損。上格價格線上的圓圈大小是當天的金額。可以切換成 30 日累計。', de='Network-wide profit realized each day minus losses. Bubbles on the price line are sized by that day\'s amount. Switch to the 30-day total for the longer view.',
      modes=[dict(mz='每日', me='Daily', rng=180, rows=npl['rows'], p=1, sym=1, bub=dict(c=2, rank=3), ser=[ser(2, zh='每日淨已實現損益', en='Daily net realized P&L', t='bar')],
                  leg=[['up', '淨獲利', 'Net profit', 'box'], ['dn', '淨已實現虧損', 'Net loss', 'box']]),
             # 2026-12-06 使用者：「改回百分位線」。主線＝之前 4 年第 3 百分位（collect.py G1e）；−1/4 線降為灰色虛線「開始認賠」，這一輪碰到它之後還各再跌 28%–39%
             dict(mz='30 日累計', me='30-day total', rng=1460, rows=[r_ if len(r_) >= 8 else r_[:3] + [None] + r_[4:6] + [r_[3], None if r_[3] is None else round(-4 * r_[3], 3)] for r_ in c30['rows']], p=1, hero=0, f='ps2',   # rows 舊格式（12/06 之前的 latest.json，只有 −1/4 線）也轉得過來
                  ser=[ser(2, zh='30 日累計 ÷ 市值', en='30-day total ÷ market cap', t='bar'), ser(3, zh='投降線：之前 4 年第 3 百分位', en='Capitulation line: 3rd percentile of the prior 4 years', col='dn', w=1.2),
                       ser(6, zh='開始認賠：之前 4 年最大 30 日淨獲利 × −1/4', en='Loss-taking begins: −¼ × prior 4-year max 30-day net profit', col='k2', w=1, dash='4 3'),
                       ser(7, zh='獲利分界線：之前 4 年最大 30 日淨獲利', en='Profit line: prior 4-year max 30-day net profit', col='up', w=1.2), ser(4, hide=1, f='usdM')],
                  marks=[dict(d=t['x'], v=t['price'], on='p', col='ac', up=1, zh=t['date'][:7], en=t['date'][:7]) for t in c30['trig']],
                  leg=[['up', '30 日累計淨獲利', '30-day net profit', 'box'], ['dn', '30 日累計淨已實現虧損', '30-day net loss', 'box'], ['ac', '首次跌破投降線', 'First break of the capitulation line', 'ring']],
                  dz='這是什麼：全網 30 天累計的淨已實現損益，除以當天市值。橘線是投降線：之前 4 年裡最低的 3%%；灰色虛線是之前 4 年最大 30 日淨獲利的 −1/4，碰到只代表開始認賠。'
                     '怎麼看：圓圈是每次第一天跌破橘線（相隔 90 天以上才算新的一次）。2015 年以來跌破 %d 次，都在熊市大認賠，牛市回落沒碰過；2018-11、2020-03、2022-12 之後 180 天大漲，2022-06 之後又跌了 21%%。'
                     '要保留的地方：樣本只有幾次；灰線這一輪碰了三次，之後各再跌 28%%–39%%，所以不拿它當訊號。' % len(c30['trig']),
                  de='What it is: network net realized P&L summed over 30 days, divided by market cap. The orange line is the capitulation line: the lowest 3%% of the prior four years. The grey dashed line is −¼ of the largest 30-day net profit in the prior four years; touching it only means loss-taking has begun. '
                     'How to read it: circles mark the first day of each break below the orange line (a new one only after 90 days). It has broken %d times since 2015, all in bear-market capitulations and never in a bull pullback; 180 days after 2018-11, 2020-03 and 2022-12 price was far higher, while after 2022-06 it fell another 21%%. '
                     'Caveats: only a handful of cases; the grey line was touched three times this cycle and each time price fell another 28%%–39%%, so it is not used as a signal.' % len(c30['trig']))])
    n3 = o['npl365']; wan = lambda v: ('+' if v > 0 else '−') + ('%.0f' % abs(v / 10))
    c_n365 = dict(k='npl365', zh='淨已實現損益（一年累計）', en='Net Realized Profit/Loss (1-year sum)', f='kbtc', rows=n3['rows'], p=1,
      ser=[ser(2, zh='一年累計', en='One-year sum', t='sign', base=0)], leg=[['up', '賺錢賣出比較多', 'More sold at a profit', 'box'], ['dn', '賠錢賣出比較多', 'More sold at a loss', 'box']],
      marks=[dict(d=dn(t['date']), v=t['value'], col='up', up=1, zh=yr(t['date']) + ' ' + wan(t['value']) + ' 萬', en=yr(t['date']) + ' ' + ('%+.0fK' % t['value'])) for t in n3['tops']] +
            [dict(d=dn(t['date']), v=t['value'], col='dn', up=0, zh=yr(t['date']) + ' ' + wan(t['value']) + ' 萬', en=yr(t['date']) + ' ' + ('%+.0fK' % t['value'])) for t in n3['bottoms']],
      dz='這是什麼：每天有人把幣賣掉或轉走，賣價高於當初的買價算賺錢（已實現獲利），低於就是認賠。把每天的賺賠相抵、換成顆數，再加總一整年，就知道過去一年市場整體是在賺錢賣出還是賠錢賣出。熊市底部前後，通常是一年裡大量的幣被賠錢賣掉、換到新買家手上。'
         '怎麼看：綠色是一年合計在賺錢賣出、紅色是在賠錢賣出；標記是歷次頂部前後的最高和熊底前後的最深（萬顆）。這是一整年的加總，最深的時候通常落在價格見底之後幾個月。'
         '要保留的地方：交易所整理錢包也會被算進去；這一輪的負值比前幾輪淺很多，可能是持有結構變了，也可能是還沒走完。',
      de='What it is: every day some coins are sold or moved; above the price paid counts as profit (realized profit), below as a loss. Netting each day\'s profit against loss, converting to coins and summing a whole year shows whether the market has been selling at a profit or at a loss on balance. Around bear-market bottoms, typically a year of heavy loss-selling moves a lot of coins to new buyers. '
         'Reading it: green means the one-year total is net profit-taking, red net loss-taking; markers show the highs around past tops and the lows around bear bottoms. It sums a whole year, so its deepest point usually comes a few months after price bottoms. '
         'Caveats: exchange wallet reshuffles count too; this cycle\'s negative reading is far shallower than past ones, either because the holder base has changed or because it is not finished.')
    # ── 賣壓強弱與衰竭 ──
    rp = o['rpl']
    c_rpl = dict(k='rpl', zh='已實現損益比（獲利 ÷ 虧損）', en='Realized Profit/Loss Ratio', f='x2', rows=rp['rows'], p=2, log=1, ser=[ser(1, zh='獲利 ÷ 虧損', en='Profit ÷ loss', t='split', base=1, w=1.6)],
      refs=[dict(v=1, col='ink', solid=1)], spans=[dict(a=dn(e['start']), b=dn(e['end']), col='dn', op=.12, below=1) for e in rp['reds']],
      leg=[['up', '1 以上（獲利了結較多）', 'Above 1 (more profit-taking)', 'line'], ['dn', '1 以下（已實現虧損較多）', 'Below 1 (more loss-taking)', 'line']],
      dz='全網 90 天平均的已實現獲利，除以已實現虧損。橘底是歷次跌到 1 以下的期間。', de='The 90-day average of network realized profit divided by realized loss. Orange bands mark past stays below 1.')
    y1 = o.get('rpl365')
    if y1:   # 2026-11-17 使用者要求：多一個一年的檢視（oc_extra.rpl365_viz，Bitview，合計相除）
        yl = lambda d_: d_[:7].replace('-', '/')
        c_rpl['modes'] = [dict(mz='90 天', me='90 days'),
                          dict(mz='一年', me='One year', src='Bitview · {d}', rows=y1['rows'], p=2, dom=[.2, 10], ser=[ser(1, zh='一年合計獲利 ÷ 虧損', en='One-year profit ÷ loss', t='split', base=1, w=1.6)],
                               refs=[dict(v=1, col='ink', solid=1)] + ([dict(v=y1['conf_at'], a=dn(y1['since']), nt=1, col='up', zh='%.2f 回升 10%%＝底部確認' % y1['conf_at'] if not y1['confirmed'] else '%.2f 已回升 10%%' % y1['conf_at'], en='%.2f a 10%% turn up = bottom confirmed' % y1['conf_at'] if not y1['confirmed'] else '%.2f turned up 10%%' % y1['conf_at'])] if y1['below'] and y1.get('conf_at') else []),   # 2026-11-17 使用者要「回升 10%」確認線：這一段最低點 × 1.1，最低點再往下，線也跟著往下
                               spans=[dict(a=dn(e['start']), b=dn(e['end']), col='dn', op=.12, below=1) for e in y1['reds']],
                               marks=[dict(d=dn(e['low_date']), v=e['low'], col='dn', up=0, zh='%s %.2f' % (yl(e['low_date']), e['low']), en='%s %.2f' % (e['low_date'][:7], e['low'])) for e in y1['reds'] if not e.get('open')],
                               leg=[['up', '1 以上（一年獲利較多）', 'Above 1 (more profit over the year)', 'line'], ['dn', '1 以下（一年已實現虧損較多）', 'Below 1 (more loss over the year)', 'line'], ['dn', '每段的最低點', 'Low of each spell', 'ring']],
                               dz='全網一年合計的已實現獲利，除以一年合計的已實現虧損（Bitview）。橘底是歷次跌到 1 以下的期間，標記是每段比值最低的那天。' + ('綠色虛線是這一段（%s 起）的確認線：比值從這一段最低點回升 10%%；最低點再往下，線也跟著往下。' % ('%d/%d' % tuple(int(x) for x in y1['since'][5:].split('-'))) if y1['below'] else ''),
                               de='Network realized profit summed over a year, divided by realized loss summed over the same year (Bitview). Orange bands mark past stays below 1; markers show the low of each spell.' + (' The green dashed line, drawn from the start of this spell, is its confirmation level: the ratio 10% off its low; it moves down if the low does.' if y1['below'] else ''))]
        if y1.get('past_low') and y1.get('conf_gain'):   # 2026-11-17 運營回報：切到「一年」時結論句還是 90 天的，和大數字對不上；這個檢視有自己的結論和證據（同 ㉞-9 的版面）
            from say_data import own
            from reads import md as md_, mde as mde_
            v, pl, cg, r_, b_ = y1['value'], y1['past_low'], y1['conf_gain'], y1['r365'], y1['base365']
            sgp = lambda x: ('+' if x > 0 else '−') + '%.0f%%' % abs(x)
            if not y1['below']:
                vt, vz, ve, wz, we = 'neu', '不在底部區', 'Not in the bottom zone', '一年合計獲利多於認賠。', 'Over a year, profit outweighs loss.'
                cz, ce = '跌回 1 以下', 'A drop back below 1'
                sz = '一年合計 %.2f，獲利多於認賠：不在過去週期的底部區。' % v; se = 'One-year profit ÷ loss is %.2f: profit outweighs loss, so this is not the zone where past cycles bottomed.' % v
            elif y1['confirmed']:
                vt, vz, ve, wz, we = 'up', '底部確認', 'Bottom confirmed', '比值已從這段最低點回升 10%%，過去 %d/%d 次之後價格沒再破底。' % (y1['conf_ok'], y1['conf_n']), 'The ratio is 10%% off this spell\'s low; in %d of %d past cases price never made a new low afterwards.' % (y1['conf_ok'], y1['conf_n'])
                cz, ce = '價格跌破這段的最低價', "Price breaking this spell's low"
                sz = '一年合計 %.2f，比值已從最低點回升 10%%：照過去，底已經過了。' % v; se = 'One-year profit ÷ loss is %.2f and 10%% off its low: in past cycles, the bottom was already in by now.' % v
            else:
                vt, vz, ve = 'neu', '底部區、未確認', 'Bottom zone, unconfirmed'
                wz = '一整年認賠多於獲利，過去都是週期底部區；但比值還沒從低點回升，底還沒確認。'; we = 'A full year of more loss than profit has always meant a cycle bottom zone, but the ratio has not turned up from its low yet.'
                cz, ce = '比值回升到 %.2f（最低點 %.2f 的 10%% 以上）' % (y1['conf_at'], y1['cur_low']), 'The ratio rising to %.2f (10%% above its %.2f low)' % (y1['conf_at'], y1['cur_low'])
                sz = '一年合計 %.2f，%s 起低於 1：落在過去週期的底部區，但比值還在最低點、還沒回升，底還沒確認。' % (v, md_(y1['since']))
                se = 'One-year profit ÷ loss is %.2f, below 1 since %s: the zone where past cycles bottomed, but the ratio has not turned up from its low, so no bottom is confirmed yet.' % (v, mde_(y1['since']))
            my = own([('一年合計', 'One-year sum', '%.2f' % v, '%.2f' % v, 'down' if y1['below'] else 'up',
                       ('%s 跌破 1（當天 $%.1fK），已 %d 天、價格 %s；過去四段最低 %.2f–%.2f。' % (md_(y1['since']), y1['since_price'] / 1000, y1['since_days'], sgp(y1['chg']), pl[0], pl[1])) if y1['below'] else ('在 1 以上；過去四段低於 1 時最低 %.2f–%.2f。' % tuple(pl)),
                       ('Below 1 since %s (at $%.1fK), %d days, price %s; past spells bottomed at %.2f–%.2f.' % (mde_(y1['since']), y1['since_price'] / 1000, y1['since_days'], sgp(y1['chg']), pl[0], pl[1])) if y1['below'] else ('Above 1; past spells below 1 bottomed at %.2f–%.2f.' % tuple(pl))),
                     ] + ([('最近 7 天合計', 'Last 7 days', '%.2f' % y1['s7'], '%.2f' % y1['s7'], 'down' if y1['s7'] < 1 else 'up',
                        '最近 7 天合計的已實現獲利是虧損的 %.2f 倍，30 天合計 %.2f%s。' % (y1['s7'], y1['s30'], '：認賠還在加重' if y1['s7'] < y1['s30'] < 1 else ''),
                        'Over the last 7 days realized profit was %.2f times realized loss; %.2f over 30 days%s.' % (y1['s7'], y1['s30'], ': loss-taking is still building' if y1['s7'] < y1['s30'] < 1 else ''))] if y1.get('s7') and y1.get('s30') else [])
                     + ([(lambda nr, cu: ('跌破 1 和價格底', 'Cross vs price low', '前 %d～後 %d 天' % (-nr['gap'][0], nr['gap'][1]) if nr['gap'][0] < 0 else '後 %d–%d 天' % tuple(nr['gap']),
                        ('%+d to %+d days' % tuple(nr['gap'])).replace('-', '−'), 'neu',
                        '過去 %d 次週期底，價格最低點在跌破 1 前 %d 天到後 %d 天之間，從跌破當天算最多再跌 %.0f%%；比值自己的最低點又晚約 %d–%d 個月（價格都用每日收盤價）。' % (nr['n'], -min(nr['gap'][0], 0), nr['gap'][1], -nr['dd'], round(nr['rgap'][0] / 30.4), round(nr['rgap'][1] / 30.4))
                        + (('這次收盤最低的 $%.1fK 在 %s，%s；跌破後收盤最多跌 %.0f%%，%s' % (cu['near_price'] / 1000, md_(cu['near']), ('比跌破早 %d 天' % -cu['near_gap']) if cu['near_gap'] < 0 else ('跌破後 %d 天' % cu['near_gap']), -cu['dd'],
                             {(1, 1): '兩項都超出過去範圍。', (1, 0): '時間超出過去範圍。', (0, 1): '跌幅超出過去範圍。', (0, 0): '都還在過去範圍內。'}[(int(not nr['gap'][0] <= cu['near_gap'] <= nr['gap'][1]), int(cu['dd'] < nr['dd']))])) if cu else ''),
                        'At the past %d cycle bottoms, the price low came between %d days before and %d days after the ratio fell below 1, at most %.0f%% under the price on the day it crossed; the ratio\'s own low came about %d–%d months later still (daily closing prices throughout).' % (nr['n'], -min(nr['gap'][0], 0), nr['gap'][1], -nr['dd'], round(nr['rgap'][0] / 30.4), round(nr['rgap'][1] / 30.4))
                        + ((' This time the lowest close of $%.1fK was on %s, %s; since the cross the close has fallen as much as %.0f%%: %s' % (cu['near_price'] / 1000, mde_(cu['near']), ('%d days before the cross' % -cu['near_gap']) if cu['near_gap'] < 0 else ('%d days after the cross' % cu['near_gap']), -cu['dd'],
                             {(1, 1): 'both outside the past range.', (1, 0): 'the timing is outside the past range.', (0, 1): 'the drop is outside the past range.', (0, 0): 'both still inside the past range.'}[(int(not nr['gap'][0] <= cu['near_gap'] <= nr['gap'][1]), int(cu['dd'] < nr['dd']))])) if cu else '')))(
                        y1['near'], y1['reds'][-1] if y1['reds'] and y1['reds'][-1].get('open') else None)] if y1.get('near') else []) + [
                      ('回升 10% 之後', 'After a 10% turn up', '%d / %d 沒再破底' % (y1['conf_ok'], y1['conf_n']), '%d / %d no new low' % (y1['conf_ok'], y1['conf_n']), 'neu',
                       '比值從段內最低點回升 10%% 之後，過去每次價格都沒再跌破之前的最低價；但那時價格已比最低價高 %.0f–%.0f%%，確認來得晚。' % (cg[0], cg[1]),
                       'After the ratio rose 10%% off its low, price never broke its prior low in any past case; but by then price was already %.0f–%.0f%% above that low, so the confirmation comes late.' % (cg[0], cg[1])),
                      ('一年低於 1 之後', 'After a year below 1', '%d / %d 上漲' % (r_['up'], r_['n']), '%d / %d up' % (r_['up'], r_['n']), 'neu',
                       '比值最低那天之後一年，中位數 %s（任一天 %s）。只有 4 段，只作讀值。' % (sgp(r_['med']), sgp(b_['med'])),
                       'A year after the ratio\'s low: median %s (any day %s). Only four spells; a reading, not a signal.' % (sgp(r_['med']), sgp(b_['med'])))], sz, se)
            my['items'].insert(0, dict(kz='我們的看法', ke='Our view', vz=vz, ve=ve, tone=vt, dz=wz, de=we, cz=cz, ce=ce, view=1, hm='', hme=''))
            c_rpl['modes'][1]['say'] = my
        w9 = y1.get('w90')
        if w9 and y1.get('s7') and c_rpl['modes'][1].get('say'):
            # 2026-11-20 使用者（運營轉來截圖）：打開看到 90 天平均 2.28、綠色「在 1 以上 73 天」，判讀卻是偏空（最近 7 天 0.17、一年合計 1 以下），讀者會以為獲利的比認賠的多。
            #   1 打開改成「一年」（和判讀、運營長文一致）：卡片本身換成一年的資料，c._m＝1；檢視順序不動，分享連結的 m＝0／1 意思照舊
            #   2「90 天」改成 Bitview 合計相除（原本 CheckOnChain 每日比值取平均，單日極端值把它拉到 2.28，合計相除 1.32）
            #   3 兩個檢視的讀數都帶最近 7 天合計
            ym = c_rpl['modes'][1]; from say_data import own as own_
            v9, s7, s30 = w9['value'], y1['s7'], y1['s30']
            sx9 = '%d/%d' % tuple(int(x) for x in w9['since'][5:].split('-'))
            if v9 < 1: vt9, vz9, ve9, wz9, we9, cz9, ce9 = 'down', '認賠多於獲利', 'Losses outweigh profits', '90 天合計低於 1。', 'The 90-day sum is below 1.', '回到 1 以上', 'A move back above 1'
            elif s7 < 1: vt9, vz9, ve9, wz9, we9, cz9, ce9 = 'down', '短期轉弱', 'Weakening near term', '90 天合計還在 1 以上，但最近 7 天認賠多於獲利。', 'Still above 1 over 90 days, but losses led over the last 7.', '7 天合計回到 1 以上', 'The 7-day sum back above 1'
            else: vt9, vz9, ve9, wz9, we9, cz9, ce9 = 'up', '獲利多於認賠', 'Profits outweigh losses', '90 天和最近 7 天合計都在 1 以上。', 'Above 1 over both 90 days and the last 7.', '7 天合計跌回 1 以下', 'The 7-day sum falling below 1'
            sy9 = own_([('90 天合計', '90-day sum', '%.2f' % v9, '%.2f' % v9, 'up' if v9 >= 1 else 'down',
                         ('%s 起在 1 以上（%d 天）；10 天前是 %.2f。' if w9['above'] else '%s 起低於 1（%d 天）；10 天前是 %.2f。') % (sx9, w9['since_days'], w9['v10']),
                         ('Above 1 since %s (%d days); %.2f ten days ago.' if w9['above'] else 'Below 1 since %s (%d days); %.2f ten days ago.') % (mde_(w9['since']), w9['since_days'], w9['v10'])),
                        ('最近 7 天合計', 'Last 7 days', '%.2f' % s7, '%.2f' % s7, 'down' if s7 < 1 else 'up', '30 天合計 %.2f。' % s30, '%.2f over 30 days.' % s30)],
                       ('90 天合計 %.2f，%s，但最近 7 天只有 %.2f：認賠在追上獲利。' % (v9, '還在 1 以上' if v9 >= 1 else '已經低於 1', s7)) if s7 < 1 <= v9 else '90 天合計 %.2f，最近 7 天 %.2f。' % (v9, s7),
                       ('The 90-day sum is %.2f, still above 1, but only %.2f over the last 7 days: losses are catching up with profits.' % (v9, s7)) if s7 < 1 <= v9 else 'The 90-day sum is %.2f; %.2f over the last 7 days.' % (v9, s7))
            sy9['items'].insert(0, dict(kz='我們的看法', ke='Our view', vz=vz9, ve=ve9, tone=vt9, dz=wz9, de=we9, cz=cz9, ce=ce9, view=1, hm='', hme=''))
            from reads import HOW as HOW_
            for y_ in (sy9, ym['say']): y_['hz'], y_['he'] = list((HOW_.get('rpl') or {}).get('hz') or []), list((HOW_.get('rpl') or {}).get('he') or [])
            v90 = dict(mz='90 天', me='90 days', src='Bitview · {d}', rows=w9['rows'], p=2, dom=None, marks=[], ser=[ser(1, zh='90 天合計獲利 ÷ 虧損', en='90-day profit ÷ loss', t='split', base=1, w=1.6)],
                       refs=[dict(v=1, col='ink', solid=1)], spans=[dict(a=dn(e['start']), b=dn(e['end']), col='dn', op=.12, below=1) for e in w9['reds']],
                       leg=[['up', '1 以上（獲利了結較多）', 'Above 1 (more profit-taking)', 'line'], ['dn', '1 以下（已實現虧損較多）', 'Below 1 (more loss-taking)', 'line']],
                       dz='全網 90 天合計的已實現獲利，除以 90 天合計的已實現虧損（Bitview）。用合計相除：單日比值可以到 20 倍，每日比值直接平均會被少數幾天拉高。橘底是歷次跌到 1 以下的期間。',
                       de='Network realized profit summed over 90 days, divided by realized loss summed over the same 90 days (Bitview). Sums are divided rather than daily ratios averaged: a single day can reach 20x, and an average of daily ratios gets pulled up by a few days. Orange bands mark past stays below 1.',
                       say=sy9)
            E9 = w9.get('eps') or []; P9 = [e for e in E9 if e.get('low') and not e['open']]
            if P9:   # 2026-12-18 使用者（Glassnode〈Past Bear Markets Spent Longer Selling at a Loss〉）：長段標上持續天數，證據多一條「每段低於 1 有多久」（oc_extra E9_GAP／E9_MIN）
                inE = lambda x: any(e['start'] <= x['start'] and x['end'] <= e['end'] for e in E9)
                v90['spans'] = ([dict(a=dn(e['start']), b=dn(e['end']), col='dn', op=.12, below=1) for e in w9['reds'] if not inE(e)] +
                                [dict(a=dn(e['start']), b=dn(e['end']), col='dn', op=.12, below=1, zh='%d 天%s' % (e['days'], '・進行中' if e['open'] else ''), en='%d days%s' % (e['days'], ' so far' if e['open'] else '')) for e in E9])
                ymz = lambda d_: '%s/%d' % (d_[:4], int(d_[5:7])); cur9 = E9[-1]
                LS = [e for e in E9 if e['start'] >= P9[0]['start'] and not e['open']]
                dy, af = [e['low_day'] for e in P9], [e['after'] for e in P9]
                cz9_ = ('現在 %s 起又低於 1（%d 天）%s。' % (md_(cur9['start']), cur9['days'], '，這一輪目前的最低收盤 %s（%s）落在這段裡' % (md_(cur9['low']), '{:,}'.format(cur9['low_px'])) if cur9.get('low') else '')) if cur9['open'] else '現在在 1 以上。'
                ce9_ = ('Below 1 again since %s (%d days)%s.' % (mde_(cur9['start']), cur9['days'], '; this cycle\'s lowest close so far (%s, %s) falls inside it' % (mde_(cur9['low']), '{:,}'.format(cur9['low_px'])) if cur9.get('low') else '')) if cur9['open'] else 'Above 1 now.'
                sy9['items'].append(dict(kz='每段低於 1 有多久', ke='How long each spell below 1 lasted', vz='前 %d 輪 %d–%d 天' % (len(P9), min(e['days'] for e in P9), max(e['days'] for e in P9)), ve='%d–%d days in the last %d cycles' % (min(e['days'] for e in P9), max(e['days'] for e in P9), len(P9)), tone='neu',
                    dz='90 天合計低於 1 的長段（中間回到 1 以上不到 30 天的併成一段）：%s。過去 %d 次週期價格低點都落在這種長段裡（第 %s 天），低點之後還低於 1 了 %d–%d 天：比值回到 1 以上是見底幾個月後的事，不能拿來抓低點。%s' % (
                        '、'.join('%s 起 %d 天' % (ymz(e['start']), e['days']) for e in LS), len(P9), '、'.join(str(x) for x in dy), min(af), max(af), cz9_),
                    de='Long spells of the 90-day sum below 1 (gaps of under 30 days above 1 merged): %s. All %d past cycle price lows fell inside such a spell (day %s), and the ratio stayed below 1 for another %d–%d days after the low: it gets back above 1 months after the bottom, so it cannot time the low. %s' % (
                        ', '.join('%d days from %s' % (e['days'], e['start'][:7]) for e in LS), len(P9), ', '.join(str(x) for x in dy), min(af), max(af), ce9_),
                    cz='', ce='', view=0, hm='', hme=''))
                v90['dz'] += '標的天數是每段長段持續多久（中間回到 1 以上不到 30 天的併成一段）。'
                v90['de'] += ' Labels give how long each long spell lasted (gaps of under 30 days above 1 merged).'
            for k_ in ('rows', 'p', 'dom', 'ser', 'refs', 'spans', 'marks', 'leg', 'dz', 'de', 'say'): c_rpl[k_] = ym[k_]
            lw = [x for x in y1.get('lows') or [] if x.get('px')]
            if lw:   # 2026-11-20 使用者（運營轉來）：「價格低點的垂直線也按照運營配圖那樣在圖上畫出來」：灰色虛線貫穿上下兩格，價格和比值上各一顆點，比值旁寫當天的值
                lyz = lambda d_: '%s/%d' % (d_[:4], int(d_[5:7])); lye = lambda d_: d_[:7]
                def lmk(col_):
                    return ([dict(d=dn(x['d']), v=x['px'], on='p', col='k2', up=0) for x in lw] +
                            [dict(d=dn(x['d']), v=x[col_], col='k2', up=1, zh='%s 價格低點 %.2f' % (lyz(x['d']), x[col_]), en='%s price low %.2f' % (lye(x['d']), x[col_])) for x in lw if x.get(col_)])
                lvl = [dict(d=dn(x['d']), col='k2', dash='5 4', op=.75) for x in lw]
                lleg = ['k2', '週期價格低點（收盤）', 'Cycle price lows (close)', 'dash']
                c_rpl['marks'] = c_rpl['marks'] + lmk('y1'); c_rpl['vl'] = lvl; c_rpl['leg'] = c_rpl['leg'] + [lleg]
                v90.update(marks=lmk('r90'), vl=lvl, leg=v90['leg'] + [lleg])
                for m_ in v90.get('marks') or []:   # 價格低點的比值在 0.5 以上時標籤放下面，免得和長段天數擠在 1 的線上
                    if m_.get('zh') and m_.get('v') and m_['v'] > .5: m_['up'] = 0
            wh = y1.get('w180')
            if wh and wh.get('zones'):   # 2026-11-20 使用者：「加到卡片上」：半年＋30 天同時很低（oc_extra.H_LO／H_S30）。三個檢視的證據都加一條，另外多一個「半年」檢視
                zs = wh['zones']; dz_ = [z for z in zs if not z.get('open')] or zs
                ym_ = lambda d_: '%s/%d' % (d_[:4], int(d_[5:7]))
                lz = (min(z['lead'] for z in zs), max(z['lead'] for z in zs)); dd_ = (min(-z['dd'] for z in zs), max(-z['dd'] for z in zs)); cur = zs[-1]
                r1 = [z['r365'] for z in zs if z.get('r365') is not None]
                zi = dict(kz='半年＋30 天同時很低', ke='Half-year and 30-day both low', vz='%d 段都在低點前' % len(zs), ve='%d spells, all before a low' % len(zs), tone='neu',
                          dz='半年合計低於 %.1f、同時 30 天合計低於 %.1f：%s 年起每輪只亮一段（%s），價格最低點都在第一次亮起後 %d–%d 天，亮起後價格還再跌 %.0f–%.0f%%%s。現在半年 %.2f、30 天 %.2f，%s。' % (
                              wh['lo'], wh['s30_lo'], zs[0]['start'][:4], '、'.join(ym_(z['start']) for z in zs), lz[0], lz[1], dd_[0], dd_[1],
                              '；一年後 %d 次都漲（%s）' % (len(r1), '、'.join('%+.0f%%' % x for x in r1)) if r1 and all(x > 0 for x in r1) else '', wh['value'], wh['s30'], '正在區間裡' if wh['on'] else '不在區間'),
                          de='Half-year sum below %.1f while the 30-day sum is below %.1f: since %s it lit once per cycle (%s); the price low came %d–%d days after the first day, and price still fell %.0f–%.0f%% after it%s. Now the half-year sum is %.2f and the 30-day %.2f: %s.' % (
                              wh['lo'], wh['s30_lo'], zs[0]['start'][:4], ', '.join(z['start'][:7] for z in zs), lz[0], lz[1], dd_[0], dd_[1],
                              '; a year later price was up every time (%s)' % ', '.join('%+.0f%%' % x for x in r1) if r1 and all(x > 0 for x in r1) else '', wh['value'], wh['s30'], 'inside the zone' if wh['on'] else 'outside the zone'),
                          cz='', ce='', view=0, hm='', hme='')
                for y_ in (c_rpl['say'], v90['say']): y_['items'].append(dict(zi))
                if wh['on']: vth, vzh, veh, wzh, weh, czh, ceh = 'neu', '低點附近', 'Near a low', '半年和 30 天合計同時很低，過去都落在週期價格低點前後；但亮起後價格還再跌過 %.0f–%.0f%%。' % dd_, 'Both sums are low at once, which has always come around a cycle price low; but price fell another %.0f–%.0f%% after it lit in the past.' % dd_, '30 天合計回到 %.1f 以上' % wh['s30_lo'], 'The 30-day sum back above %.1f' % wh['s30_lo']
                else: vth, vzh, veh, wzh, weh, czh, ceh = 'neu', '不在低點區間', 'Not in the low zone', '半年和 30 天合計沒有同時很低；過去週期價格低點前後都會同時很低。', 'The two sums are not low at the same time; around past cycle price lows they always were.', '半年跌破 %.1f 且 30 天跌破 %.1f' % (wh['lo'], wh['s30_lo']), 'Half-year below %.1f and 30-day below %.1f' % (wh['lo'], wh['s30_lo'])
                syh = own_([('半年合計', 'Half-year sum', '%.2f' % wh['value'], '%.2f' % wh['value'], 'up' if wh['value'] >= 1 else 'down', '門檻 %.1f。' % wh['lo'], 'Threshold %.1f.' % wh['lo']),
                            ('30 天合計', '30-day sum', '%.2f' % wh['s30'], '%.2f' % wh['s30'], 'up' if wh['s30'] >= 1 else 'down', '門檻 %.1f；最近 7 天 %.2f。' % (wh['s30_lo'], s7), 'Threshold %.1f; %.2f over the last 7 days.' % (wh['s30_lo'], s7))],
                           ('半年合計 %.2f、30 天合計 %.2f，%s：過去週期的價格低點前後，兩個都會同時很低。' % (wh['value'], wh['s30'], '同時很低' if wh['on'] else '沒有同時很低')),
                           ('The half-year sum is %.2f and the 30-day %.2f, %s: around past cycle price lows both were low at once.' % (wh['value'], wh['s30'], 'both low' if wh['on'] else 'not both low')))
                syh['items'].insert(0, dict(kz='我們的看法', ke='Our view', vz=vzh, ve=veh, tone=vth, dz=wzh, de=weh, cz=czh, ce=ceh, view=1, hm='', hme=''))
                syh['items'].append(dict(zi)); syh['hz'], syh['he'] = list(c_rpl['say'].get('hz') or []), list(c_rpl['say'].get('he') or [])
                vh = dict(mz='半年', me='Half year', o=1, src='Bitview · {d}', rows=wh['rows'], p=2, dom=None, marks=lmk('r180') if lw else [], vl=lvl if lw else [],
                          ser=[ser(1, zh='半年合計獲利 ÷ 虧損', en='Half-year profit ÷ loss', t='split', base=1, w=1.6), ser(3, zh='30 天合計', en='30-day sum', col='k2', w=.9)],
                          refs=[dict(v=1, col='ink', solid=1), dict(v=wh['lo'], col='c3', zh='半年 %.1f' % wh['lo'], en='Half-year %.1f' % wh['lo']), dict(v=wh['s30_lo'], col='k2', zh='30 天 %.1f' % wh['s30_lo'], en='30-day %.1f' % wh['s30_lo'])],
                          spans=[dict(a=dn(z['start']), b=dn(z['end']), col='c3', op=.2) for z in zs],
                          leg=[['up', '1 以上', 'Above 1', 'line'], ['dn', '1 以下', 'Below 1', 'line'], ['c3', '兩個同時很低', 'Both low at once', 'box']] + ([lleg] if lw else []),
                          dz='全網半年（180 天）合計的已實現獲利，除以同期合計的已實現虧損（Bitview），細線是 30 天合計。青綠底是兩個同時很低的期間（半年 < %.1f、30 天 < %.1f），過去每輪只亮一段，都在週期價格低點前後；門檻是看過歷史才定的，只有 %d 段，只作讀值。' % (wh['lo'], wh['s30_lo'], len(zs)),
                          de='Network realized profit summed over half a year (180 days), divided by realized loss over the same period (Bitview); the thin line is the 30-day sum. Teal bands mark when both were low at once (half-year < %.1f, 30-day < %.1f): once per cycle in the past, always around a cycle price low. The thresholds were set after looking at history and there are only %d spells: a reading, not a signal.' % (wh['lo'], wh['s30_lo'], len(zs)),
                          say=syh)

            c_rpl['src'] = 'Bitview · {d}'
            c_rpl['modes'] = [v90, dict(mz='一年', me='One year', src='Bitview · {d}')]
            c_rpl['_m'] = 1
            if wh and wh.get('zones'): c_rpl['modes'][0]['o'], c_rpl['modes'][1]['o'] = 0, 2; c_rpl['modes'].append(vh)   # 檢視順序：90 天、半年、一年（m＝0／1 的意思不變，半年是 m＝2）
        else:
          c_rpl['dz'] = '全網 90 天平均的已實現獲利，除以已實現虧損（CheckOnChain，每日比值取平均）。橘底是歷次跌到 1 以下的期間。「一年」改用一年合計相除，看的是整個週期的位置。'
          c_rpl['de'] = 'The 90-day average of network realized profit divided by realized loss (CheckOnChain, daily ratios averaged). Orange bands mark past stays below 1. "One year" divides one-year sums instead and shows where the cycle stands.'
    rl = o['rloss']; LK = dict(div=('c4', '', '背離', 'Divergence'), cap=('c5', '5 4', None, None)); LK['break'] = ('dn', '5 4', '打破', 'Broken')
    def links(lst, va, vb):
        lst = [x for x in lst if x['kind'] in LK]; out = []; lab = [x for x in lst if x['kind'] != 'cap'][-3:]
        for x in lst:
            k = LK[x['kind']]; z, e = k[2], k[3]
            if x['kind'] == 'div' and x.get('step', 1) >= 2: z, e = '二次背離', '2nd divergence'
            if z and not x.get('conf', True): z, e = z + '（暫定）', e + '?'
            out.append(dict(a=dn(x['a']), b=dn(x['b']), pa=x['pa'], pb=x['pb'], va=x[va], vb=x[vb], col=k[0], dash=k[1], zh=z if x in lab else None, en=e if x in lab else None))
        return out
    c_rloss = dict(k='rloss', zh='已實現虧損（每日）', en='Realized Loss (daily)', f='usdM', dz='每天賠錢賣出的金額。連線是價格和認賠金額的關係：價格更低、認賠卻更少，叫背離。', de='The dollar amount sold at a loss each day. Lines link price lows and loss peaks: a lower price with smaller losses is a divergence.',
      modes=[dict(mz='近 150 天', me='Last 150 days', rows=rl['rows'], p=1, ser=[ser(2, zh='每日已實現虧損（百萬美元）', en='Daily realized loss ($M)', t='bar', col='dn', flag=4)], links=links(rl['chain'], 'ua', 'ub'),
                  leg=[['k2', '搬家日或疑似搬錢包日', 'Internal-transfer or likely wallet-move day', 'box'], ['c4', '背離', 'Divergence', 'line'], ['dn', '背離被打破', 'Divergence broken', 'dash'], ['c5', '已實現虧損放大', 'Loss grows', 'dash']]),
             dict(mz='全部歷史', me='Full history', rows=rl['hist'], p=1, tf='sqrt', f='bp', ser=[ser(2, zh='已實現虧損 ÷ 市值', en='Realized loss ÷ market cap', col='dn', fill=1, w=1.1)], links=links(rl['hlinks'], 'ra', 'rb'),
                  leg=[['c4', '背離', 'Divergence', 'line'], ['dn', '背離被打破', 'Divergence broken', 'dash'], ['c5', '已實現虧損放大', 'Loss grows', 'dash']])])
    cp_ = rl.get('cap')
    if cp_ and cp_.get('rows'):   # 2026-11-18 使用者要求（Glassnode 週報那張「虧損到了只有週期低點才見過的程度」，見 oc_extra._rl_cap）：第三個檢視，用一年的獲利當分母
        bk = cp_['back']; r6, r18, d18 = bk['r60'], bk['r180'], bk['dd180']; _nr = lambda d: (dt.date.fromisoformat(cp_['date']) - dt.date.fromisoformat(d)).days < 92; ymz = lambda d: ('%d/%d' % (int(d[5:7]), int(d[8:10]))) if _nr(d) else d[:7].replace('-', '/')   # 2026-12-12 近三個月寫到日（「是 2026/12 以來最高」讀起來像本月才開始算）
        sg = lambda v: ('%+.0f%%' % v).replace('-', '−')
        _yd = cp_.get('hi_since') and (dt.date.fromisoformat(cp_['date']) - dt.date.fromisoformat(cp_['hi_since'])).days < 14   # 2026-12-25 前幾天就更高時不寫
        now_z = ('現在 %.1f，超過門檻 %.1f' % (cp_['v'], cp_['q']) + ('' if _yd else '，是 %s 以來最高' % ymz(cp_['hi_since']) if cp_.get('hi_since') else '，是有資料以來最高')) if cp_['above'] else '現在 %.1f，在門檻 %.1f 以下' % (cp_['v'], cp_['q'])
        now_e = ('Now %.1f, above the %.1f line' % (cp_['v'], cp_['q']) + ('' if _yd else ', the highest since %s' % ymz(cp_['hi_since']) if cp_.get('hi_since') else ', the highest on record')) if cp_['above'] else 'Now %.1f, below the %.1f line' % (cp_['v'], cp_['q'])
        c_rloss['modes'].append(dict(mz='÷ 一年獲利', me='÷ 1-year profit', rows=[r[:4] + ([1, -round(r[2] - r[3], 1)] if r[2] > r[3] else [0, None]) + r[4:5] for r in cp_['rows']], bub=dict(c=5, rank=6, r=7), hero=len(D1s(cp_['rows'], 4)),   # 第 7 欄＝當天（D1，舊資料沒有就不畫）   # 2026-11-25 使用者「要，標紅」：第 4 欄＝當天超過門檻，上格價格線那幾段畫成紅色；第 5 欄給價格上的紅點（大小＝超過門檻多少，最大半徑 7；畫圖照正負上色，存成負值才是紅色），照 Glassnode 那張的價格標紅
          p=1, tf='sqrt', f='bp', rng=0, hz='7 日平均 ÷ 一年獲利（萬分之／天）', he='7-day average ÷ 1-year profit (bp per day)',
          ser=D1s(cp_['rows'], 4, draw=6, t='bar') + [ser(2, zh='虧損 ÷ 一年獲利（7 日平均）', en='Loss ÷ 1-year profit (7-day average)', col='dn', fill=1, w=1.1, cc=4, cols={1: 'dn'}), ser(3, zh='門檻：歷史第 95 百分位', en='Line: 95th percentile to date', col='k2', dash='4 3', w=1)],
          marks=[dict(d=dn(e['peak']), v=e['peak_v'], col='dn', up=1, zh=ymz(e['peak']), en=ymz(e['peak'])) for e in cp_['eps'] if e['peak_v'] >= 90 or e is cp_['eps'][-1] or e['peak'] >= '2022-01-01'],
          leg=[['dn', '價格上的紅點：超過門檻的日子（越大超過越多）', 'Red dots on price: days above the line (bigger = further above)', 'ring']],
          dz='7 天平均的每日已實現虧損，除以過去一年的已實現獲利合計，單位是萬分之（每天）。用一年的獲利當分母，不同年代可以放在同一把尺上比：超過虛線（到當天為止的歷史第 95 百分位）代表認賠的規模，大到只有過去幾次低點附近才見過，上格價格上的紅點就是這些日子，點越大超過門檻越多。%s。'
             '2014 年起超過 %d 次：60 天後 %d 次較高，中位數 %s；180 天後 %d 次較高，中位數 %s，但這 180 天內中途最深的回落中位數 %s，熊市裡的幾次（2018/02、2019/09、2022/05、2022/06）之後還跌了 18%% 到 39%%。資料是 Bitview，不是實體調整。只作讀值。' % (
              now_z, cp_['n'], r6['up'], sg(r6['med']), r18['up'], sg(r18['med']), sg(d18['med'])),
          de='The 7-day average of daily realized loss divided by realized profit over the past year, in basis points per day. Using a year of profit as the base puts different eras on one scale: above the dashed line (the 95th percentile of history up to that day) the losses are as large as only past lows have seen; those days are the red dots on the price above, bigger the further above the line. %s. '
             'It crossed %d times since 2014: higher 60 days later %d times, median %s; higher 180 days later %d times, median %s, though the median drawdown along the way was %s, and in bear markets (2018/02, 2019/09, 2022/05, 2022/06) price still fell 18%% to 39%% afterwards. Bitview data, not entity-adjusted. A reading, not a signal.' % (
              now_e, cp_['n'], r6['up'], sg(r6['med']), r18['up'], sg(r18['med']), sg(d18['med']))))
    cpa = rl.get('cap_paths')
    if cpa:   # 2026-12-14 讀者兩次追問「另外 14 次的完整走勢」（回覆 session 轉）：每一次投降之後 90 天的價格路徑疊在一起，事件日＝0
        fin = [e for e in cpa if e['r30'] is not None]; opn = [e for e in cpa if e['r30'] is None]; nup = sum(e['r30'] > 0 for e in fin)
        wst = min(fin, key=lambda e: e['r30']); ymd_ = lambda d: d[:7].replace('-', '/'); sgp = lambda v: ('%+.1f%%' % v).replace('-', '−')
        def qt(t, q):
            v = sorted(r[1] for e in fin for r in e['path'] if r[0] == t)
            if len(v) < len(fin) * .8: return None
            k = (len(v) - 1) * q; a = int(k); return round(v[a] + (v[min(a + 1, len(v) - 1)] - v[a]) * (k - a), 1)
        T_ = [t for t in range(0, 91, 2) if qt(t, .5) is not None]
        RX = lambda v: round(1 + v / 100, 4); RR = lambda rows: [[r[0], RX(r[1])] for r in rows]   # 畫成倍數（對數軸），刻度標成漲跌 %（FM rpc）
        md_ = [[t, qt(t, .5)] for t in T_]; fan = [[t, RX(qt(t, .25)), RX(qt(t, .75))] for t in T_]
        sers = [dict(zh=e['date'], en=e['date'], col='up' if e['r30'] > 0 else 'dn', faint=1, nor=1, rows=RR(e['path'])) for e in fin] + \
               [dict(zh='中位數', en='Median', col='ink', w=2.4, op=1, rows=RR(md_)),
                dict(zh='最差 %s' % ymd_(wst['date']), en='Worst %s' % ymd_(wst['date']), col='dn', w=1.6, op=.9, dash='4 3', rows=RR(wst['path']))] + \
               [dict(zh='%s（還沒走完）' % e['date'][5:].replace('-', '/'), en='%s (open)' % e['date'][5:].replace('-', '/'), col='c3', w=2.4, op=1, rows=RR(e['path'])) for e in opn]
        md30 = next((r[1] for r in md_ if r[0] == 30), None)
        lo_ = [e for e in fin if e['r30'] <= 0]; big = [e for e in lo_ if e['r30'] <= -10]; lo90 = sum(1 for e in lo_ if e['r90'] is not None and e['r90'] < 0)
        lmed = sorted(e['r30'] for e in lo_)[len(lo_) // 2] if lo_ else 0
        bz = '、'.join('%s %s' % (ymd_(e['date']), sgp(e['r30'])) for e in big); be = ', '.join('%s %s' % (ymd_(e['date']), sgp(e['r30'])) for e in big)
        c_rloss['modes'].append(dict(mz='投降之後', me='After capitulation', hz='過去投降之後 30 天較高', he='Higher 30 days after past capitulations', hs=dict(v=round(nup / len(fin) * 100), f='p0'), src='Bitview · {d}',
          xy=dict(xk='days', f='rpc', log=1, z0=['投降', 'Capitulation', 'capitulation'], series=sers, fans=[dict(rows=fan, col='k2', op=.16)], ref=dict(v=1, zh='投降那天的價格', en='Price on the day'),
                  marks=[dict(x=30, y=RX(wst['r30']), col='dn', zh='%s %s' % (ymd_(wst['date']), sgp(wst['r30'])), en='%s %s' % (ymd_(wst['date']), sgp(wst['r30'])))],
                  leg=[['up', '淡線：30 天後較高（%d 次）' % nup, 'Faint: higher at day 30 (%d)' % nup, 'line'], ['dn', '淡線：30 天後較低（%d 次）' % (len(fin) - nup), 'Faint: lower at day 30 (%d)' % (len(fin) - nup), 'line'],
                       ['ink', '中位數', 'Median', 'line'], ['k2', '中間一半的範圍', 'Middle half', 'box'], ['c3', '最近幾次（還沒走完）', 'Recent (still open)', 'line']]),
          dz='這是什麼：2013 年以來每一次「投降」之後 90 天的價格，全部對齊在投降那天（第 0 天，價格當作 0%%）。投降＝價格比前一個低點更低，認賠峰值又比前一個多 25%% 以上。'
             '怎麼看：綠色淡線是 30 天後比較高的 %d 次，紅色淡線是比較低的 %d 次；粗線是中位數（30 天 %s），灰色帶是中間一半落在哪裡；虛線是最差那次（%s，30 天 %s、90 天 %s）。藍線是最近還沒走完的。縱軸是對數刻度，2013 年那幾次漲了好幾倍，不壓扁其他線。'
             '要保留的地方：30 天後較低的 %d 次多半只小跌（中位數 %s），跌超過 10%% 的有 %d 次（%s）；這 %d 次裡 %d 次到 90 天還是更低。這張只看投降之後價格怎麼走，不判斷這次會像哪一種。' % (
              nup, len(fin) - nup, sgp(md30) if md30 is not None else '—', ymd_(wst['date']), sgp(wst['r30']), sgp(wst['r90']) if wst['r90'] is not None else '—', len(lo_), sgp(lmed), len(big), bz, len(lo_), lo90),
          de='What it is: price over the 90 days after every capitulation since 2013, all lined up on the day itself (day 0, price set to 0%%). A capitulation is a lower price low with a loss peak at least 25%% bigger than the previous one. '
             'How to read it: green faint lines are the %d cases higher 30 days later, red the %d lower; the thick line is the median (%s at day 30) and the grey band the middle half; the dashed line is the worst case (%s, %s at 30 days, %s at 90). Blue lines are recent cases still playing out. The y-axis is logarithmic so the multi-fold 2013 cases do not flatten the rest. '
             'Caveats: most of the %d lower cases dipped only slightly (median %s); %d fell more than 10%% (%s), and %d of the %d were still lower at day 90. This shows the paths; it does not say which kind this one will be.' % (
              nup, len(fin) - nup, sgp(md30) if md30 is not None else '—', ymd_(wst['date']), sgp(wst['r30']), sgp(wst['r90']) if wst['r90'] is not None else '—', len(lo_), sgp(lmed), len(big), be, lo90, len(lo_))))
    ss = o['ssr']; pc = lambda v: None if v is None else round(v * 100, 4)
    c_ssr = dict(k='ssr', zh='賣方風險比', en='Sell-Side Risk Ratio', f='p2', rows=[[r[0], r[1], pc(r[2]), pc(r[3]), pc(r[4]), pc(r[5])] for r in ss['rows']], p=1, log=1, hero=3,
      ser=[ser(5, zh='近 4 年最低 10%', en='4y bottom 10%', col='c4', dash='4 3', w=1), ser(4, zh='長期持有者', en='Long-term holders', col='c3', w=1, op=.65), ser(3, zh='短期持有者', en='Short-term holders', col='ac', w=1, op=.65), ser(2, zh='全網', en='Network', col='c5', w=1.8)],
      spans=[dict(a=dn(e['start']), b=dn(e['end']), col='c4', op=.16) for e in ss['eps']], leg=[['c4', '在低檔區的期間', 'Time in the low zone', 'box']],
      dz='7 天實現的獲利加虧損，佔已實現市值的比例，分成全網、短期和長期持有者三條。越低代表越少人願意在這個價位賣。', de='Seven-day realized profit plus loss as a share of realized cap, split into the network, short-term and long-term holders. Lower means fewer holders are willing to sell here.')
    se = o['sec']; sth_ = se['th']
    c_sec = dict(k='sec', zh='賣方衰竭常數', en='Seller Exhaustion Constant', f='n3', rows=se['rows'], p=2, log=1, ser=[ser(1, zh='賣方衰竭常數', en='Seller Exhaustion Constant', col='c3', w=1.5)],
      zones=[dict(lo=None, hi=sth_, col='dn', zh='在極端區', en='In the extreme zone', nz='極端區', ne='the extreme zone')], refs=[dict(v=sth_, col='dn')], leg=[['dn', '極端區（低於 %g）' % sth_, 'Extreme zone (below %g)' % sth_, 'box']],
      marks=[dict(d=dn(h['low_date']), v=h['low'], col='dn', up=0, zh=h['low_date'][:7].replace('-', '/'), en=h['low_date'][:7].replace('-', '/')) for h in se['hits']],
      dz='獲利供給比例乘上 30 天波動率。兩個都低，代表賣方快沒力了。圓圈是歷次跌進極端區的低點。', de='Supply in profit times 30-day volatility. When both are low, sellers are running out of force. Circles mark past lows inside the extreme zone.')
    mo_ = o['mom']; dv = mo_['divs']; w2 = mo_['w2']; pz = lambda v: ('%+.0f%%' % v).replace('-', '−')
    c_mom = dict(k='mom', zh='鏈上勢能', en='On-chain momentum', f='s1', rows=mo_['rows'], p=1, tf='slog', ser=[ser(2, zh='鏈上勢能', en='On-chain momentum', t='sign', base=0, w=1.3)],
      links=[dict(a=dn(x['prev']), b=dn(x['date']), pa=x['prev_price'], pb=x['price'], va=x['za'], vb=x['zb'], col='c5', dash='5 4',
                  zh=('頂背離 %s %s%%' % (x['date'][5:].replace('-', '/'), ('%+.0f' % x['dd60']).replace('-', '−'))) if x in dv[-3:] and x.get('dd60') is not None else None,
                  en=('Bear div %s %s%%' % (x['date'][5:].replace('-', '/'), ('%+.0f' % x['dd60']).replace('-', '−'))) if x in dv[-3:] and x.get('dd60') is not None else None) for x in dv],
      marks=[dict(d=dn(e['date']), v=e['v'], col='c3', up=0, zh='%s %s' % (e['date'][:7].replace('-', '/'), '—' if e['r90'] is None else ('%+.0f%%' % e['r90']).replace('-', '−')),
                  en='%s %s' % (e['date'][:7].replace('-', '/'), '—' if e['r90'] is None else ('%+.0f%%' % e['r90']).replace('-', '−'))) for e in w2['eps'] if e['date'] >= '2017-01-01'],
      leg=[['up', '獲利了結（正）', 'Profit-taking (positive)', 'box'], ['dn', '已實現虧損（負）', 'Loss-taking (negative)', 'box'], ['c5', '頂背離', 'Bearish divergence', 'dash'],
           ['c3', '第二個低谷成立，旁邊是之後 90 天的漲跌', 'Second trough confirmed, with the 90-day change after', 'ring']],
      dz='（全網 SOPR − 1）乘上每日銷毀的幣天數，取 14 日平均。虛線是頂背離：價格創新高，勢能的高點卻比較低。'
         '圓圈是「第二個低谷」：勢能先跌到自己過去一年最低 5%% 以內的深谷，回升至少 30%% 後，75 天內再出現一個比較淺的低谷，7 天後還在回升就算成立。'
         '有人把它當成值得注意的位置。2015 年起 %d 次，90 天後較高 %d 次，中位數 %s；任一天是 %d%% 較高、中位數 %s。'
         '其中深谷特別深的 %d 次（低於自己一年波動的一倍），%d 次 90 天後較高，但這種深谷多半本身就在週期底部，這一輪還沒出現過。門檻是看過歷史才定的，只作讀值。'
         % (w2['r90']['n'], w2['r90']['up'], pz(w2['r90']['med']), w2['base90']['up'], pz(w2['base90']['med']), w2['x90']['n'], w2['x90']['up']),
      de='(Network SOPR − 1) times coin-days destroyed, 14-day average. Dashed lines are bearish divergences: price makes a new high while momentum peaks lower. '
         'Circles mark a "second trough": momentum first falls into its bottom 5%% of the past year, recovers at least 30%%, then makes a shallower low within 75 days that is still rising 7 days later. '
         'Some read this as a spot worth watching. Since 2015 it happened %d times; price was higher 90 days later %d times, median %s, against %d%% higher and a median of %s for any day. '
         'The %d cases with an extra-deep first trough (below −1 standard deviation of its past year) were higher %d times, but those troughs mostly sat at cycle lows themselves, and none has appeared this cycle. The thresholds were set after looking at history; reading only.'
         % (w2['r90']['n'], w2['r90']['up'], pz(w2['r90']['med']), w2['base90']['up'], pz(w2['base90']['med']), w2['x90']['n'], w2['x90']['up']))
    # ── 長期持有者與大戶 ──
    lc = o['lth_color']
    # 2026-12-26 使用者：「我們的數據可以把搬錢包的數據排除的部分表示出來嗎？避免失真」：顏色和大數字改用扣掉搬錢包之後的淨部位（reads.lth_excl，放第 3 欄），原始數字移到第 4 欄
    from reads import lth_excl
    lx = lth_excl(o); lxr = [[r[0], r[1], round(a), r[2]] for r, a in zip(lc['rows'], lx['adjs'])] if lx and len(lx['adjs']) == len(lc['rows']) else None
    c_lth = dict(k='lthnet', zh='長期持有者 30 日淨部位變化', en='LTH 30-day net position change', f='usd0', rows=lxr or lc['rows'], one=1, hero=1,
      ser=[ser(1, zh='BTC 價格', en='BTC price', t='ramp', rc=2, clip=lc['clip']), ser(2, hide=1, f='btc', **(dict(zh='30 日淨部位，扣掉搬錢包（估計）', en='30-day net position, wallet moves removed (estimate)') if lxr else {}))] + ([ser(3, hide=1, f='btc', zh='原始', en='Raw')] if lxr else []),
      leg=[['dn', '淨減 ≥ 40 萬', 'Net cut ≥ 400K', 'box'], ['k2', '持平（±5 萬內）', 'Flat (within ±50K)', 'box'], ['up', '淨增 ≥ 40 萬', 'Net add ≥ 400K', 'box']],
      dz='價格線的顏色，是長期持有者 30 天淨增減了多少顆：橘是在減、灰是持平、綠是在增。' + ('顏色用的是扣掉搬錢包之後的數字：交易所或託管換地址時，幣會重新算持有時間、不再算長期持有者，那幾天多掉的部分先拿掉（估計，最多算到搬動的顆數）。' if lxr else ''),
      de='The price line is coloured by how many BTC long-term holders added or shed over 30 days: orange for cutting, grey for flat, green for adding.' + (' The colour uses the figure with wallet moves taken out: when an exchange or custodian changes addresses the coins restart their holding clock and stop counting as long-term held, so the extra drop on those days is removed (an estimate, capped at the amount moved).' if lxr else ''))
    ls = o['lsrchg']; tE = dn(L['meta']['bar_date'])
    c_lsr = dict(k='lsrchg', zh='長短期供給比 30 日變化', en='LTH/STH supply ratio, 30-day change', f='pct1', rows=ls['rows'], p=1, ser=[ser(2, zh='30 日變化', en='30-day change', t='sign', base=0, hi='c4', lo='ac', w=1.4)],
      spans=[dict(a=dn(t[0]) - 365, b=dn(t[0]), col='c5', op=.1) for t in cyc['tops']] + [dict(a=dn(t[0]), b=min(tE, dn(t[0]) + 365), col='c4', op=.13) for t in cyc['bottoms']],
      leg=[['ac', '為負：長期持有者的幣流向短期持有者', 'Negative: LTH coins moving to STH', 'box'], ['c4', '為正：籌碼沉澱', 'Positive: supply settling', 'box'], ['c5', '週期頂部前一年', 'Year before a cycle top', 'box'], ['c4', '週期底部後一年', 'Year after a cycle bottom', 'box']],
      dz='長期持有者的幣除以短期持有者的幣，30 天的變化。負值代表幣在往短期持有者移動。', de='Long-term holder supply divided by short-term holder supply, 30-day change. Negative means coins are moving to short-term holders.')
    sd = o['sthd']
    c_sthd = dict(k='sthd', zh='短期持有者供給 90 天變化', en='STH supply, 90-day change', f='kbtc', rows=sd['rows'], p=1, ser=[ser(2, zh='90 天變化', en='90-day change', t='sign', base=0, hi='ac', lo='c4', w=1.5)],
      marks=[dict(d=dn(t['date']), v=t['value'] / 1000, col='ac', up=1, zh='%s +%.0f 萬' % (yr(t['date']), t['value'] / 1e4), en='%s +%.0fK' % (yr(t['date']), t['value'] / 1e3)) for t in sd['tops']],
      leg=[['ac', '增加：舊幣換手', 'Rising: old coins changing hands', 'box'], ['c4', '減少：幣在沉澱', 'Falling: coins settling', 'box']],
      dz='短期持有者手上的幣，90 天增減了多少。增加代表舊幣在換手。標記是歷次週期頂部附近的高點。', de='How much short-term holder supply changed in 90 days. Rising means old coins are changing hands. Markers show the peaks near past cycle tops.')
    do = o['dorm']
    c_dorm = dict(k='dorm', zh='休眠度（Dormancy）', en='Dormancy', f='d1', rows=[[r[0], r[1], r[2], r[3]] for r in do['rows']], p=1, log=1, hero=1,
      ser=[ser(2, zh='Dormancy（7 天）', en='Dormancy (7d)', col='c3', w=.9, op=.55), ser(3, zh='30 天平均', en='30-day average', col='ac', w=1.8)],
      marks=[dict(d=dn(t['date']), v=t['value'], on=1, col='c5', up=1, zh='頂 %s %.0f 天' % (yr(t['date']), t['value']), en='Top %s %.0fd' % (yr(t['date']), t['value'])) for t in do['tops']],
      dz='每顆被花掉的幣平均沉睡了幾天。高代表老幣在動。標記是歷次週期頂部的水位。', de='The average number of days each spent coin had been dormant. High means old coins are moving. Markers show the level at past cycle tops.')
    lr = o['lthrl']
    c_lthrl = dict(k='lthrl', zh='長期持有者已實現虧損', en='Long-Term Holder Realized Loss', f='p3', rows=lr['rows'], p=2, ser=[ser(1, zh='已實現虧損 ÷ 市值', en='Realized loss ÷ market cap', col='c3', w=1.5)])
    # 2026-12-04 拆卡（使用者：「這個卡片現在合併了很多視角，而且感覺有點混亂……這麼多視角合併成一個判讀不確定合不合適」→「照方案做」）：
    #   這張只回答「長期持有者賠錢賣得多兇」（佔市值、單日金額）；歷次高峰／退潮／之後的價格 → c_lthpk；長短期並排／長期佔比 → c_lthvs。每張一個判讀
    bt_ = lr.get('bt') or {}; T5 = [e for e in bt_.get('top5') or [] if e['full']]; BD_, AN_ = bt_.get('band'), bt_.get('any')
    t5up = [e for e in T5 if e['r365'] > 0]; t5dd = [e for e in T5 if e['dd180'] <= -30]
    if T5:
        hz5 = '歷史上（2015 年起）：第一次進入最高 5%% 有 %d 次（走完一年的），%d 次一年後比當時高，但 %d 次在半年內先再跌 %d%%–%d%%。' % (len(T5), len(t5up), len(t5dd), min(-e['dd180'] for e in t5dd), max(-e['dd180'] for e in t5dd)) if t5dd else \
              '歷史上（2015 年起）：第一次進入最高 5%% 有 %d 次（走完一年的），%d 次一年後比當時高。' % (len(T5), len(t5up))
        he5 = 'History (since 2015): of %d first entries into the top 5%% with a full year after, %d were higher a year later, but %d first fell another %d%%–%d%% within six months. ' % (len(T5), len(t5up), len(t5dd), min(-e['dd180'] for e in t5dd), max(-e['dd180'] for e in t5dd)) if t5dd else \
              'History (since 2015): of %d first entries into the top 5%% with a full year after, %d were higher a year later. ' % (len(T5), len(t5up))
    else: hz5 = he5 = ''
    if BD_ and AN_: hz5 += '落在第 60–95 百分位的日子，90 天後上漲的比例 %d%%，和任一天的 %d%% 差不多。' % (BD_['up'], AN_['up']); he5 += 'Days between the 60th and 95th percentile were higher 90 days later %d%% of the time, close to %d%% for any day. ' % (BD_['up'], AN_['up'])
    c_lthrl['dz'] = ('這是什麼：長期持有者是幣放了 155 天以上沒動的人。這張是他們最近 7 天賠錢賣出的金額，佔整個比特幣市值的比例；比例越高，代表連最能撐的人都在認賠出場。'
         '怎麼看：上格是 BTC 價格，下格是這個比例；「單日金額」是每天的美元金額，可以和 Glassnode 的圖對照。歷次高峰之後怎麼走，看「長期持有者已實現虧損高峰」；長期和短期誰先賠、誰賠得多，看「長短期持有者已實現虧損對比」。' + hz5 +
         '要保留的地方：Bitview 沒有把同一個人的錢包合併，交易所搬老幣也會被算成認賠；看起來像搬錢包的單日尖峰已經排除（規則在「單日金額」檢視）。')
    c_lthrl['de'] = ('What it is: long-term holders are those whose coins sat unmoved for 155+ days. This is what they sold at a loss over the last 7 days, as a share of bitcoin\'s market cap; higher means even the most patient holders are selling at a loss. '
         'How to read it: price on top, the share below; "Daily USD" shows dollar amounts per day, comparable with Glassnode charts. For what followed past peaks, see "LTH Realized Loss Peaks"; for who sells at a loss first and more, see "STH vs LTH Realized Loss". ' + he5 +
         'Caveats: Bitview does not merge wallets that belong to the same owner, so an exchange moving old coins counts as a loss; single-day spikes that look like such moves are excluded (the rule is in the Daily USD view).')
    c_lthpk = c_lthvs = None; PKV, VSV = [], []
    lw_ = (o.get('bvx') or {}).get('lthw')
    if lw_ and lw_.get('eps'):   # 2026-11-26 長文 session 轉告使用者「整理成需求，給產品」：歷次認賠退潮對照，讀者自己追「退了沒、像哪一次」（bv_more 第 11 段）
        EP_, NW_ = lw_['eps'], lw_['now']; GC = lambda e: 'c3' if e['hi'] else 'c4'; ym_ = lambda d: '%s/%d' % (d[:4], int(d[5:7]))
        lab = lambda e: '%s %.0f%%' % (ym_(e['d']), e['ls']); nlab = ('現在 %.0f%%' % NW_['ls_pk'], 'Now %.0f%%' % NW_['ls_pk'])
        slab = lambda e: '%.0f%%' % e['ls']   # 圖上標籤只放套著比例（年份看橫軸），標籤太長會互相擠掉
        emk = [dict(d=e['dn'], v=e['rel'], col=GC(e), up=1, zh=slab(e), en=slab(e)) for e in EP_] + ([dict(d=NW_['dn'], v=NW_['rel_pk'], col='ac', up=1, zh=nlab[0], en=nlab[1])] if NW_['big'] else [])
        cat_ = lambda t: next((1 if e['hi'] else 2 for e in EP_ if e['ret_dn'] and e['ret_dn'] <= t <= e['ret_dn'] + 180), 0)   # 價格線：退潮後 180 天照分組上色
        lrows = [r + [cat_(r[0])] for r in lw_['rows']]
        GLEG = [['c3', '高峰那天套著 40% 以上', 'Peak day: 40%+ underwater', 'ring'], ['c4', '套著不到 40%', 'Under 40% underwater', 'ring'], ['ac', '現在這一波（還沒有結果）', 'This wave (no outcome yet)', 'ring']]
        nd_ = NW_['days']; pnow = NW_['al_p'][-1][1] if NW_['al_p'] else 1
        def med_(L_, key, a, b):   # 每一天取那幾次的中位數（偶數取中間兩個的平均）
            D_ = [dict((r[0], r[1]) for r in x[key]) for x in L_]; out = []
            for d in range(a, b + 1):
                v = sorted(m[d] for m in D_ if d in m)
                if len(v) == len(D_) and v: out.append([d, round((v[(len(v) - 1) // 2] + v[len(v) // 2]) / 2, 4)])
            return out
        crop = lambda rows, a, b: [r for r in rows if a <= r[0] <= b]
        sgp = lambda v: ('%+.0f%%' % ((v - 1) * 100)).replace('-', '−')
        fl = [e for e in EP_ if e['full']]; fh = [e for e in fl if e['hi']]; fo = [e for e in fl if not e['hi']]
        ml, mh, mo = med_(EP_, 'al_l', -10, 30), med_(fh, 'al_p', -20, 180), med_(fo, 'al_p', -20, 180)
        faint = lambda key, a, b: [dict(zh=lab(e), en=lab(e), col=GC(e), faint=1, rows=crop(e[key], a, b)) for e in EP_]
        ser2 = faint('al_l', -10, 30) + [dict(zh='%d 次中位數' % len(EP_), en='Median of %d' % len(EP_), col='ink', w=2.2, op=1, rows=ml),
                                         dict(zh='這一波 %d%%' % NW_['frac'], en='This wave %d%%' % NW_['frac'], col='ac', w=2.6, op=1, rows=crop(NW_['al_l'], -10, 30))]
        ser3 = faint('al_p', -20, 180) + ([dict(zh='套著 40%% 以上：中位數 %s' % sgp(mh[-1][1]), en='40%%+ median %s' % sgp(mh[-1][1]), col='c3', w=2.4, op=1, rows=mh)] if mh else []) + \
               ([dict(zh='套著不到 40%%：中位數 %s' % sgp(mo[-1][1]), en='Under 40%% median %s' % sgp(mo[-1][1]), col='c4', w=2.4, op=1, rows=mo)] if mo else []) + \
               [dict(zh='現在 %s' % sgp(pnow), en='Now %s' % sgp(pnow), col='ac', w=2.6, op=1, rows=NW_['al_p'])]
        LG2 = [['ink', '%d 次的中位數' % len(EP_), 'Median of the %d' % len(EP_), 'line'], ['ac', '這一波', 'This wave', 'line'], ['k2', '淡線：每一次', 'Faint lines: each case', 'line']]
        LG3 = [['c3', '套著 40%% 以上的中位數（走完的 %d 次）' % len(fh), 'Median, 40%%+ underwater (%d completed)' % len(fh), 'line'], ['c4', '套著不到 40%% 的中位數（%d 次）' % len(fo), 'Median, under 40%% (%d)' % len(fo), 'line'],
               ['ac', '現在這一波', 'This wave', 'line'], ['k2', '淡線：每一次', 'Faint lines: each case', 'line']]
        DEF = '認賠高峰的定義：7 天認賠 ÷ 市值到 0.15% 以上、而且是一年來最高，就算一次；前後 90 天內的併成同一次，取最高那天。退潮＝之後第一次掉到高峰的 1/3 以下。'
        DEFE = 'Loss peak: the 7-day loss ÷ market cap reaches 0.15% or more and is a one-year high; any within 90 days of each other count as one, using the highest day. Retreat: the first day afterwards below one third of that peak. '
        PKV = [dict(mz='歷次高峰', me='Past peaks', hz='長期持有者 7 天已實現虧損 ÷ 市值（2013 年起）', he='Long-term holder 7-day losses ÷ market cap (since 2013)', src='Bitview · {d}',
               f='p3', rng=0, p=2, hero=0, tf='sqrt', rows=lrows, ser=[ser(1, zh='7 天已實現虧損 ÷ 市值', en='7-day loss ÷ market cap', col='ink', w=1.1, op=.7, cc=3, cols=[None, 'c3', 'c4'], noext=1)], marks=emk,
               leg=GLEG + [['c3', '價格上色：退潮後 180 天', 'Coloured price: 180 days after the retreat', 'line']],
               dz='這是什麼：2013 年以來，長期持有者每一次大規模認賠的高峰（%d 次）。' % len(EP_) + DEF +
                  '怎麼看：圓圈是高峰，標的是高峰那天長期持有者有多少比例的幣套著（不扣老幣）；上格價格線上色的那段是退潮之後的 180 天，看價格在那段怎麼走。藍紫色是套著 40%% 以上，藍綠色是不到 40%%，橘色是現在這一波。'
                  '要保留的地方：只有 %d 次，40%% 這條線是看著這幾次分的；2014 年底那次（40.1%%）是單日一筆大額認賠撐起來的。' % len(EP_),
               de='What it is: every large loss peak among long-term holders since 2013 (%d of them). ' % len(EP_) + DEFE +
                  'How to read it: circles are the peaks, labelled with the share of long-term holder coins underwater that day (old coins included); the coloured stretches of the price line are the 180 days after each retreat. Blue-violet is 40%% or more underwater, teal under 40%%, orange this wave. '
                  'Caveats: only %d cases, and the 40%% line was drawn by looking at them; the late-2014 case (40.1%%) rests on one large single-day loss.' % len(EP_)),
          dict(mz='退潮對齊', me='Retreats aligned', hz='這一波的已實現虧損，現在是高峰的', he='This wave\'s losses, as a share of its peak', hs=dict(v=NW_['frac'], f='p0'), src='Bitview · {d}',
               xy=dict(xk='days', f='p0', z0=['高峰', 'Peak', 'peak'], series=ser2, ref=dict(v=100 / 3, col='k2', zh='高峰的 1/3（退潮）', en='1/3 of the peak (retreat)'), leg=LG2),
               dz='這是什麼：把歷次認賠高峰對齊在同一天（第 0 天），看之後認賠退得多快。縱軸是「還剩高峰的幾 %」。' + DEF +
                  '怎麼看：淡線是每一次，不帶顏色的粗線是 %d 次的中位數，橘線是現在這一波（高峰後第 %d 天）。線掉到 1/3 那條橫線以下就是退潮；以前大多在高峰後一週左右，因為最重的那幾天滾出了 7 天的計算窗口。'
                  '要保留的地方：退潮的形狀每次都差不多，光看退了沒分不出之後會怎麼走，要配「之後的價格」那個檢視一起看。' % (len(EP_), nd_),
               de='What it is: past loss peaks lined up on the same day (day 0), to see how fast the losses faded. The y-axis is the share of the peak still left. ' + DEFE +
                  'How to read it: faint lines are the individual cases, the thick uncoloured line their median of %d, the orange line this wave (day %d after its peak). Dropping below the one-third line is the retreat; in the past it usually took about a week, as the heaviest days rolled out of the 7-day window. '
                  'Caveats: the retreats look alike every time, so whether it retreated says little about what came next; read it with the "Price after the peak" view.' % (len(EP_), nd_)),
          dict(mz='之後的價格', me='Price after the peak', hz='高峰那天收盤到現在', he='From the peak-day close to now', hs=dict(v=round((pnow - 1) * 100, 1), f='pct1'), src='Bitview · {d}',
               xy=dict(xk='days', log=1, f='xpct', z0=['高峰', 'Peak', 'peak'], series=ser3, ref=dict(v=1, col='k2', zh='', en=''), leg=LG3),
               dz='這是什麼：同樣把歷次認賠高峰對齊在第 0 天，這次看價格：之後 180 天每天的收盤，比高峰那天高或低多少。'
                  '怎麼看：淡線是每一次。兩條粗線是中位數：藍紫色是高峰那天長期持有者套著 40%% 以上的幾次，藍綠色是不到 40%%；只算走完 180 天的，還沒走完的只畫淡線。橘線是現在這一波。中間的虛線是高峰那天的收盤，線尾標的是 180 天後比它高或低多少。'
                  '要保留的地方：只有 %d 次，中位數會把例外藏起來：套著 40%% 以上的 2014 年底那次之後又跌了一半（最低那條淡線）。這張是讓你對照「現在像哪一次」，不是預測。' % len(EP_),
               de='What it is: the same loss peaks lined up on day 0, this time showing price: how far each close over the next 180 days sat above or below the peak-day close. '
                  'How to read it: faint lines are the individual cases. The two thick lines are medians: blue-violet for cases with 40%%+ of long-term holder coins underwater at the peak, teal for under 40%%; only cases with a full 180 days count, others are faint lines only. The orange line is this wave. The dashed line is the peak-day close; line ends show how far above or below it the median was after 180 days. '
                  'Caveats: only %d cases, and a median hides exceptions: in the 40%%+ group, late 2014 fell by half again (the lowest faint line). This is for comparing "which case does now resemble", not a forecast.' % len(EP_))]
        sh_ = lw_.get('shr')
        if sh_ and sh_.get('eps'):   # 2026-11-27 使用者看了 Glassnode「Long-Term Holders Led the Losses」說「加成檢視」：認賠的人裡長期持有者佔多少（bv_more 第 12 段）
            MONS_ = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']; E2 = sh_['eps']; dz2 = lambda d: '%s/%d/%d' % (d[:4], int(d[5:7]), int(d[8:10])); de2 = lambda d: '%s %d, %s' % (MONS_[int(d[5:7]) - 1], int(d[8:10]), d[:4])
            dn2 = [e for e in E2 if not e['open']]; a9 = [abs(e['a90']) for e in E2 if e['a90'] is not None]; nd9 = sum(1 for e in E2 if e['a90'] is not None and e['a90'] < 0)
            bw = [e for e in dn2 if e['b365'] is not None]; L_ = E2[-1]
            if L_['open']: nzw = '這一輪 %s 進入，現在還在 50%% 以上。' % dz2(L_['a']); nwe = 'This cycle entered on %s and is still above 50%%. ' % de2(L_['a'])
            else: nzw = '最近一段是 %s 到 %s，之後掉回 50%% 以下%s。' % (dz2(L_['a']), dz2(L_['b']), '，60 天內回到 50% 以上的話會併回同一段' if L_['fresh'] else ''); nwe = 'The latest stretch ran from %s to %s%s. ' % (de2(L_['a']), de2(L_['b']), '; a return above 50% within 60 days would join it back into the same stretch' if L_['fresh'] else '')
            VSV.append(dict(mz='長期佔比', me='LTH share', hz='賠錢賣的人裡，長期持有者佔多少（14 天合計）', he="Long-term holders' share of all realized losses (14-day sum)", src='Bitview · {d}',
              f='p0', rng=0, p=2, hero=0, rows=sh_['rows'], ser=[ser(1, zh='長期持有者佔全部已實現虧損', en='LTH share of realized loss', col='c3', w=1.3, fill=1)],
              refs=[dict(v=50, col='k2', zh='一半', en='Half')], spans=[dict(a=e['adn'], b=e['bdn'], col='c3', op=.14) for e in E2],
              leg=[['c3', '50% 以上的時段', 'Stretches above 50%', 'box']],
              dz='這是什麼：每天賠錢賣出的人裡，長期持有者（幣放了 155 天以上沒動）佔多少。算法是他們 14 天的已實現虧損，除以全市場 14 天的已實現虧損。超過一半，代表認賠的主力從新進場的人換成了老手，過去多半出現在熊市後段。'
                 '怎麼看：下格是這個比例，虛線是 50%%；淡紫色是 50%% 以上的時段（掉回去不到 60 天又回來的算同一段）。上格是 BTC 價格。%s'
                 '歷史上（2013 年起 %d 段）：剛進入這個時段時，%d 次裡 %d 次 90 天後價格更低（跌 %d%%–%d%%），2015、2018、2022 年的熊市底部都在段裡面；掉回 50%% 以下之後一年，有大漲的，也有先再跌 40%% 以上的。所以它說的是熊市走到哪個階段，不指方向。'
                 '要保留的地方：只有 %d 段；Glassnode 會把同一個人的多個地址合併計算，Bitview 沒有，最近幾週我們的讀數比他低。' % (nzw, len(E2), len(a9), nd9, min(a9), max(a9), len(E2)),
              de="What it is: among everyone selling at a loss, how much comes from long-term holders (coins unmoved for 155+ days): their 14-day realized loss divided by the whole market's. Above half means the bulk of loss-selling has shifted from newer buyers to seasoned holders, which has mostly happened late in bear markets. "
                 'How to read it: the share is below, with a dashed 50%% line; shaded stretches are where it sat above 50%% (a return within 60 days counts as the same stretch). Price is on top. %s'
                 'History (%d stretches since 2013): on entering, price was lower 90 days later in %d of %d cases (down %d%%–%d%%), and the 2015, 2018 and 2022 bear-market lows all fell inside a stretch; in the year after dropping back below 50%%, some cases rallied hard and some first fell another 40%% or more. So it describes how far a bear market has gone, not which way price goes next. '
                 'Caveats: only %d stretches; Glassnode merges addresses that belong to the same owner and Bitview does not, so our recent readings run lower than theirs.' % (nwe, len(E2), nd9, len(a9), min(a9), max(a9), len(E2))))
        pr_ = lw_.get('pair')
        if pr_ and pr_.get('cyc'):   # 2026-11-27 使用者看了長短期並排的示意圖說「加，這個可以看出長短期的先後關係，和相對幅度」（bv_more 第 13 段）
            CY = pr_['cyc']; dn3 = [c for c in CY if not c['open']]; cu3 = next((c for c in CY if c['open']), None)
            pf = lambda v: ('%.1f%%' if v >= 1 else '%.2f%%') % v; mo = lambda n: round(n / 30.4)
            mk3 = [dict(d=c['sdn'], v=c['sv'], col='ac', up=1, zh='短 ' + pf(c['sv']), en='STH ' + pf(c['sv'])) for c in CY] + \
                  [dict(d=c['ldn'], v=c['lv'], col='c3', up=0, zh='長 ' + pf(c['lv']), en='LTH ' + pf(c['lv'])) for c in CY]
            lg3, pre3, rt3 = [mo(c['lag']) for c in dn3], [c['pre'] for c in dn3], [c['ratio'] for c in dn3]
            lgz = '、'.join('%s %s' % (c['ld'][:4], '同一天' if mo(c['lag']) == 0 else '晚 %d 個月' % mo(c['lag'])) for c in dn3)   # 2026-12-04 排除搬錢包之後 2022 年長短期最高點是同一天
            lge = ', '.join('%s %s' % (c['ld'][:4], 'same day' if mo(c['lag']) == 0 else '%d months later' % mo(c['lag'])) for c in dn3)
            yrs = '、'.join(c['sd'][:4] if c['sd'][:4] == c['ld'][:4] else '%s–%s' % (c['sd'][:4], c['ld'][2:4]) for c in dn3)
            cz = ('這一輪（%s 頂部之後）：短期最高是 %s 的 %s，長期到目前最高是 %s 的 %s，是短期的 %d%%。' % (cu3['top'][:7].replace('-', '/'), cu3['sd'][:7].replace('-', '/'), pf(cu3['sv']), cu3['ld'][:7].replace('-', '/'), pf(cu3['lv']), cu3['ratio'])) if cu3 else ''
            ce = ('This cycle (since the %s top): the short-term high is %s in %s; the long-term high so far is %s in %s, %d%% of the short-term one. ' % (cu3['top'][:7], pf(cu3['sv']), cu3['sd'][:7], pf(cu3['lv']), cu3['ld'][:7], cu3['ratio'])) if cu3 else ''
            VSV.insert(0, dict(mz='長短期並排', me='STH vs LTH', hz='長期持有者 7 天已實現虧損 ÷ 市值（橘線是短期）', he='Long-term holder 7-day realized loss ÷ market cap (orange: short-term)', src='Bitview · {d}',
              f='p2', rng=0, p=3, hero=1, rows=pr_['rows'], marks=mk3,
              ser=[ser(1, zh='短期持有者', en='Short-term holders', col='ac', w=1.2, op=.85), ser(2, zh='長期持有者', en='Long-term holders', col='c3', w=1.6, noext=1)],
              spans=[dict(a=c['adn'], b=c['bdn'], col='k2', op=.1) for c in CY],
              leg=[['k2', '灰底：每輪熊市（頂部到底部後 30 天）', 'Grey: each bear market (top to 30 days after the low)', 'box']],
              dz='這是什麼：把短期持有者（幣放不到 155 天）和長期持有者的已實現虧損放在一起，兩條都是 7 天賠錢賣出的金額 ÷ 比特幣市值，可以直接比誰先、誰大。'
                 '怎麼看：橘線是短期，藍紫線是長期；灰底是每輪熊市，標記是每輪兩條各自的最高點。上格是 BTC 價格。'
                 '歷史上（%s 三輪熊市）：長期的最高點都沒有早於短期（%s），落在週期底部前 %d–%d 天，大小是短期最高點的 %s%%。也就是新進場的人先認賠，老手不會更早。%s'
                 '要保留的地方：只有三輪；長期的最高點要事後才知道是不是最高，這一輪的數字隨時會被新高取代。' % (yrs, lgz, min(pre3), max(pre3), '／'.join(str(r) for r in rt3), cz),
              de='What it is: short-term holders (coins held under 155 days) and long-term holders side by side, both as 7-day realized loss ÷ bitcoin market cap, so you can compare who comes first and who is larger. '
                 'How to read it: orange is short-term, blue-violet long-term; grey shading marks each bear market, and markers show each line\'s high in each one. Price is on top. '
                 'History (%s, three bear markets): the long-term high never came before the short-term one (%s), %d–%d days before the cycle low, at %s%% of the short-term high. Newer buyers sell at a loss first; seasoned holders never lead. %s'
                 'Caveats: only three cycles, and a long-term high is only known in hindsight; this cycle\'s figures can be replaced by a new high at any time.' % (yrs, lge, min(pre3), max(pre3), '/'.join(str(r) for r in rt3), ce)))
    dl_ = lr.get('daily')
    if dl_ and dl_.get('rows'):   # 2026-12-04 使用者比對 Murphy 的 Glassnode 圖後說「好，改卡片」：單日美元金額，可以直接和那類圖對照；疑似搬錢包的尖峰已排除（lth_shuffle.py）
        from say_data import own
        SF = [s for s in lr.get('shuf') or [] if s['date'] >= dl_['from_']]; SFB = [s for s in SF if s['raw_m'] >= 1000]; sfm = max(SF, key=lambda s: s['raw_m']) if SF else None
        yz_ = lambda m: ('%.0f 億美元' if m >= 1000 else '%.1f 億美元') % (m / 100); ye_ = lambda m: '$%.1fB' % (m / 1000) if m >= 1000 else '$%.0fM' % m
        dz_ = lambda d: '%s/%d/%d' % (d[:4], int(d[5:7]), int(d[8:10])); MON_ = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']; de_ = lambda d: '%s %d, %s' % (MON_[int(d[5:7]) - 1], int(d[8:10]), d[:4])
        y0 = dl_['from_'][:4]; rk, nn = dl_['rank'], dl_['n']; d1_ = lr['date']
        mk6 = [dict(d=dn(s['date']), v=s['keep_m'], col='c5', up=1) for s in SFB]   # 排除掉的日子畫在換上去的值（原本的值會把縱軸撐大一倍）
        exz = '（%s 年起 1 億美元以上的有 %d 天，最大的是 %s，原本 %s）' % (y0, len(SF), dz_(sfm['date']), yz_(sfm['raw_m'])) if sfm else ''
        exe = ' (%d days of $100M or more since %s; the largest was %s, originally %s)' % (len(SF), y0, de_(sfm['date']), ye_(sfm['raw_m'])) if sfm else ''
        RULE = '我們把「長期持有者佔當天全部已實現虧損 90% 以上、而且是前後一週中位數 5 倍以上」的單日尖峰，換成前後一週的中位數' + exz + '。'
        RULEE = 'We replace single-day spikes where long-term holders made up 90%+ of that day\'s realized loss and the amount was 5x+ the median of the surrounding week with that median' + exe + '. '
        nowz = '%s 這一天 %s，是 %s 年以來 %s 天裡%s。' % (dz_(d1_), yz_(dl_['usd_m']), y0, format(nn, ','), '最大的一天' if rk == 1 else '第 %d 大' % rk)
        nowe = '%s came to %s, %s of %s days since %s. ' % (de_(d1_), ye_(dl_['usd_m']), 'the largest' if rk == 1 else 'number %d' % rk, format(nn, ','), y0)
        if dl_['raw_m'] > dl_['usd_m'] + 1: nowz = nowz[:-1] + '（原本 %s，被當成搬錢包排除）。' % yz_(dl_['raw_m']); nowe = nowe[:-2] + ' (originally %s, excluded as a likely wallet move). ' % ye_(dl_['raw_m'])
        # 2026-12-18 使用者「照建議做」：疑似搬錢包日（move_days.py：公鑰已曝光供給單日大跌＋長期持有者虧損集中在大額批次）圈出來；數字不扣，最新一天是的話標題和讀數講清楚
        MV_ = [m for m in (o.get('moves') or {}).get('days') or [] if m['date'] >= dl_['from_']]; mv1 = next((m for m in MV_ if m['date'] == d1_), None)
        mk6 += [dict(d=dn(m['date']), v=m['lth_m'], col='k2', up=1, zh='%d/%d' % (int(m['date'][5:7]), int(m['date'][8:10])) if m['date'] >= '2026' else None, en='%d/%d' % (int(m['date'][5:7]), int(m['date'][8:10])) if m['date'] >= '2026' else None) for m in MV_]
        if mv1:
            nowz += '其中 %d%%（%s）集中在少數大額交易，同一天公鑰已曝光的供給少 %.1f 萬顆，像交易所或託管把幣搬到新地址；扣掉這些批次是 %s，不拿去和低點那天比。' % (mv1['share'], yz_(mv1['batch_m']), -mv1['qx'] / 1e4, yz_(mv1['lth_m'] - mv1['batch_m']))
            nowe += '%d%% of it (%s) sat in a few large transactions while supply with exposed public keys fell by %s BTC the same day, which looks like an exchange or custodian moving coins to new addresses; without those batches it is %s, so do not compare it with the loss at a price low. ' % (mv1['share'], ye_(mv1['batch_m']), format(-mv1['qx'], ','), ye_(mv1['lth_m'] - mv1['batch_m']))
        m6 = dict(mz='單日金額', me='Daily USD', hz='長期持有者單日已實現虧損（美元）', he='Long-term holder realized loss per day (USD)', hs=dict(v=dl_['usd_m'], f='usdM'), src='Bitview · {d}',
          f='usdM', p=2, hero=0, tf='sqrt', rows=dl_['rows'], marks=mk6, ser=[ser(1, zh='單日已實現虧損', en='Daily realized loss', col='c3', w=1.1)],
          leg=[['c5', '圓圈：排除掉的日子（原本 10 億美元以上）', 'Circles: excluded days (originally $1B+)', 'ring']] + ([['k2', '灰圈：疑似搬錢包日（數字沒扣）', 'Grey rings: likely wallet-move days (not removed)', 'ring']] if MV_ else []),
          dz='這是什麼：長期持有者（幣放了 155 天以上沒動）每一天賠錢賣出的金額，直接用美元、不除以市值，可以和 Glassnode 那類「長期持有者已實現虧損」的圖對照。%s 年起。' % y0 +
             '怎麼看：下格是單日金額（縱軸開根號，小的日子也看得到），上格是 BTC 價格。' + nowz +
             '為什麼和 Glassnode 不一樣：Bitview 一個一個錢包算，交易所或託管機構把老幣搬到自己另一個錢包，也會被算成長期持有者賠錢賣；Glassnode 會把同一個人的地址合併，這種搬家不算。' + RULE +
             '要保留的地方：這是看形狀猜的，抓不到全部，也可能錯排真的拋售；長短期一起賠的日子不會被排除，所以我們的數字通常還是比 Glassnode 高。美元金額會跟著市值變大，跨年份比大小要看第一個檢視（÷ 市值）。',
          de='What it is: what long-term holders (coins unmoved for 155+ days) sold at a loss each day, in dollars rather than as a share of market cap, so it can be compared with Glassnode-style "LTH realized loss" charts. Since %s. ' % y0 +
             'How to read it: the daily amount is below (square-root axis so small days stay visible), BTC price on top. ' + nowe +
             'Why it differs from Glassnode: Bitview counts wallet by wallet, so an exchange or custodian moving old coins to another wallet of its own also shows up as long-term holders selling at a loss; Glassnode merges addresses that belong to the same owner, so such moves drop out. ' + RULEE +
             'Caveats: the rule guesses from the shape, misses some moves and may drop a real sell-off; days when short- and long-term holders both sell at a loss stay in, so our figures usually still run above Glassnode\'s. Dollar amounts grow with market cap; to compare across years use the first view (÷ market cap).')
        rel_pct = lr.get('pct')
        m6['say'] = own([
            ('最近一天', 'Latest day', yz_(dl_['usd_m']), ye_(dl_['usd_m']), 'neu', nowz, nowe.strip()),
            ('換成市值比例', 'As a share of market cap', '第 %.0f 百分位' % rel_pct if rel_pct is not None else '—', 'p%.0f' % rel_pct if rel_pct is not None else '—', 'neu',
             '用美元看，越近的年份市值越大、金額自然越大；7 天合計除以市值之後，現在在 2015 年以來第 %.0f 百分位（第一個檢視）。' % rel_pct if rel_pct is not None else '',
             'In dollars, recent years look bigger simply because the market is bigger; the 7-day sum divided by market cap is at the %.0fth percentile since 2015 (first view).' % rel_pct if rel_pct is not None else ''),
            ('排除的日子', 'Excluded days', '%d 天' % len(SF), '%d days' % len(SF), 'neu',
             '%s 年起長期持有者佔當天 90%% 以上、又是前後一週 5 倍以上的尖峰（1 億美元以上的）有 %d 天，最大是 %s 的 %s；換成前後一週的中位數。' % (y0, len(SF), dz_(sfm['date']), yz_(sfm['raw_m'])) if sfm else '沒有排除的日子。',
             '%d spikes of $100M+ since %s where long-term holders were 90%%+ of the day and 5x+ the surrounding week; the largest was %s on %s. Each is replaced by the week\'s median.' % (len(SF), y0, ye_(sfm['raw_m']), de_(sfm['date'])) if sfm else 'No excluded days.')],
          ('單日 %s，%d%% 是少數大額交易（疑似搬錢包）' % (yz_(dl_['usd_m']), mv1['share'])) if mv1 else '單日 %s，%s 年起%s' % (yz_(dl_['usd_m']), y0, '最大' if rk == 1 else '第 %d 大' % rk),
          ('Daily %s, %d%% in a few large transactions (likely wallet moves)' % (ye_(dl_['usd_m']), mv1['share'])) if mv1 else 'Daily %s, %s since %s' % (ye_(dl_['usd_m']), 'the largest' if rk == 1 else 'number %d' % rk, y0))
        c_lthrl['modes'] = [dict(mz='佔市值', me='Share of market cap'), m6]
    dp_ = lr.get('disp')
    if dp_ and dp_.get('rows') and c_lthrl.get('modes'):   # 2026-12-09 使用者「加分散版」（回測見 lth_blocks.py）：扣掉單一區塊的大額批次，只留很多人一起賠的部分；只作讀值、不改偏向
        from say_data import own
        pc_ = lambda v: '%.2f%%' % v; ym_ = lambda d: '%s/%d' % (d[:4], int(d[5:7])); yz_ = lambda m: '%.1f 億美元' % (m / 100); ye_ = lambda m: '$%.1fB' % (m / 1000)
        MON_ = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']; yme_ = lambda d: '%s %s' % (MON_[int(d[5:7]) - 1], d[:4])
        cu_ = dp_['cur']; PK_ = [q for q in dp_['peaks'] if q['date'] != cu_['date']]; PB_ = sorted(PK_, key=lambda q: -q['rel'])[:2]
        big_ = [q for q in dp_['peaks'] if q['rel'] >= .4]
        mk7 = [dict(d=dn(q['date']), v=q['rel'], col='ac' if q['date'] == cu_['date'] else 'c3', up=1, zh=ym_(q['date']), en=ym_(q['date'])) for q in big_]
        T5d = [e for e in dp_.get('top5') or [] if e['full']]; u5 = sum(1 for e in T5d if e['r365'] > 0); w5 = [e for e in T5d if e['dd180'] <= -30]
        rkz = '2015 年以來最高' if cu_['rank'] == 1 else '2015 年以來第 %d 高' % cu_['rank']; rke = 'the highest since 2015' if cu_['rank'] == 1 else 'number %d since 2015' % cu_['rank']
        pbz = '、'.join('%s %s' % (ym_(q['date']), pc_(q['rel'])) for q in PB_); pbe = ', '.join('%s %s' % (yme_(q['date']), pc_(q['rel'])) for q in PB_)
        # 2026-12-18 長文回報：cur 是近 30 天的高點（12/08 0.89%），rank 也是它的；現值（0.56%）不是同一天時，標題和讀數不能把 rank 接在現值後面
        now_ = cu_['date'] == lr['date']; cdz = '%d/%02d' % (int(cu_['date'][5:7]), int(cu_['date'][8:10])); cde = '%s %d' % (MON_[int(cu_['date'][5:7]) - 1], int(cu_['date'][8:10]))
        hdz = '扣掉批次 %s，%s' % (pc_(dp_['rel']), rkz) if now_ else '扣掉批次 %s，低於 %s 的高點 %s（%s）' % (pc_(dp_['rel']), cdz, pc_(cu_['rel']), rkz)
        hde = 'Ex-batches %s, %s' % (pc_(dp_['rel']), rke) if now_ else 'Ex-batches %s, below the %s high of %s (%s)' % (pc_(dp_['rel']), cde, pc_(cu_['rel']), rke)
        rdz = ('這是 %s；之前最高 %s。' % (rkz, pbz)) if now_ else ('近 30 天的高點是 %s 的 %s，%s；之前最高 %s。現在 2015 年以來的百分位 %.1f。' % (cdz, pc_(cu_['rel']), rkz, pbz, dp_['pct']))
        rde = (' This is %s; the previous highs were %s.' % (rke, pbe)) if now_ else (' The 30-day high was %s on %s, %s; the previous highs were %s. Today sits at the %.1fth percentile since 2015.' % (pc_(cu_['rel']), cde, rke, pbe, dp_['pct']))
        nz = '最近 7 天扣掉大額批次後，長期持有者認賠 %s，佔市值 %s。原始是 %s（%s），其中 %s 集中在少數區塊。' % (yz_(dp_['usd7_m']), pc_(dp_['rel']), yz_(dp_['raw7_m']), pc_(lr['rel']), yz_(dp_['batch7_m']))
        ne = 'Over the last 7 days, excluding large batches, long-term holders sold %s at a loss, %s of market cap. The raw figure is %s (%s), of which %s sat in a handful of blocks.' % (ye_(dp_['usd7_m']), pc_(dp_['rel']), ye_(dp_['raw7_m']), pc_(lr['rel']), ye_(dp_['batch7_m']))
        btz = ('第一次進入最高 5%%（走完一年的）有 %d 次，%d 次一年後比當時高，%d 次半年內先再跌 30%% 以上；和原始的差不多，扣掉批次沒有比較準。' % (len(T5d), u5, len(w5))) if T5d else ''
        bte = ('Of %d first entries into the top 5%% with a full year after, %d were higher a year later and %d first fell another 30%%+ within six months, much like the raw series: removing batches does not make it more predictive.' % (len(T5d), u5, len(w5))) if T5d else ''
        m7 = dict(mz='分散的', me='Dispersed', hz='扣掉大額批次，7 日合計 ÷ 市值', he='Excluding large batches, 7-day sum ÷ market cap', f='p3', p=2, rows=dp_['rows'], marks=mk7,
          ser=[ser(1, zh='扣掉大額批次', en='Excluding large batches', col='c3', w=1.6), ser(3, zh='原始（第一個檢視）', en='Raw (first view)', col='ink', dash='3 3', w=.8, op=.4)], tf='sqrt',
          dz='這是什麼：同樣是長期持有者 7 天的已實現虧損 ÷ 市值，但扣掉單一區塊裡特別大的批次，只留很多人一起賠的部分。'
             '怎麼扣：一個區塊的虧損超過「前後一週一般區塊」和「當天一般區塊」兩者較大的 20 倍，超出的部分算批次（資料是 Bitview 逐區塊的數字）。很多人一起賣的日子，一般區塊都會變大，門檻跟著拉高，所以不會被扣掉。'
             '怎麼看：實線是扣掉批次後，淡的虛線是原始的（縱軸開根號，小的起伏也看得到）。兩條差得越多，代表那段虧損越集中在少數大額交易，例如 2023 年交易所整理錢包、2026/12/08 託管機構把 2025 年買的幣搬到新地址。' +
             '要保留的地方：批次可能是搬家，也可能是大機構真的在賣（2022 年 6–7 月 Celsius、3AC 被迫拋售也集中在少數區塊），這裡分不出來，所以只是另一個讀法，不是排除。' + btz + '只作讀值。',
          de='What it is: the same 7-day long-term holder realized loss ÷ market cap, but with unusually large batches inside single blocks taken out, leaving only losses spread across many holders. '
             'How it is cut: when a block\'s loss exceeds 20x the larger of a typical block in the surrounding week and a typical block that day, the excess counts as a batch (Bitview per-block data). On days when many people sell, typical blocks grow too and the bar rises with them, so those losses stay in. '
             'How to read it: the solid line excludes batches, the faint dashed line is raw (square-root axis so small moves stay visible). The wider the gap, the more the loss sat in a few large transactions, such as exchanges reorganising wallets in 2023 or a custodian moving coins bought in 2025 to new addresses on Dec 8, 2026. '
             'Caveats: a batch can be a wallet move or a large institution really selling (the 2022 Celsius and 3AC forced sales were also concentrated in a few blocks), and this cannot tell them apart, so it is another reading, not an exclusion. ' + bte + ' Reading only.')
        m7['say'] = own([
            ('最近 7 天（扣掉批次）', 'Last 7 days (ex-batches)', pc_(dp_['rel']), pc_(dp_['rel']), 'neu', nz + rdz, ne + rde),
            ('扣掉的批次', 'Batches removed', yz_(dp_['batch7_m']), ye_(dp_['batch7_m']), 'neu',
             '最近 7 天有 %s 集中在少數區塊。批次可能是搬家，也可能是大機構真的在賣，分不出來。' % yz_(dp_['batch7_m']),
             '%s of the last 7 days sat in a few blocks. A batch can be a wallet move or a large institution selling; this cannot tell which.' % ye_(dp_['batch7_m'])),
            ('拿來預測', 'As a signal', '只作讀值', 'Reading only', 'neu', btz or '樣本不夠。', bte or 'Not enough samples.')],
          hdz, hde)
        c_lthrl['modes'].append(m7)
    def card_(k, zh, en, V_):   # 第一個檢視當卡片本身，其餘是檢視
        if not V_: return None
        c = dict(k=k, zh=zh, en=en, **{q: v for q, v in V_[0].items() if q not in ('mz', 'me')})
        if len(V_) > 1: c['modes'] = [dict(mz=V_[0]['mz'], me=V_[0]['me'])] + V_[1:]
        return c
    c_lthpk = card_('lthpk', '長期持有者已實現虧損高峰', 'LTH Realized Loss Peaks', PKV)
    c_lthvs = card_('lthvs', '長短期持有者已實現虧損對比', 'STH vs LTH Realized Loss', VSV)
    G = [
      dict(id='cost', zh='成本與位置', en='Cost and position', sz='價格相對各群人的成本在哪裡', se="Where price sits against each group's cost", charts=[c_sth, c_profit, c_aviv, c_rup] + ([c_rupl] if c_rupl else []) + [c_conc, c_lthloss]),
      dict(id='pnl', zh='賣出的人賺還是賠', en='Are sellers in profit or at a loss', sz='短期持有者和全市場賣出時是獲利還是認賠', se='Whether short-term holders, and the market as a whole, sell at a profit or a loss', charts=[c_sopr, c_pnl, c_conf, c_npl, c_n365]),
      dict(id='sell', zh='賣壓強弱與衰竭', en='Selling pressure and exhaustion', sz='賣壓在加大還是快耗盡', se='Is selling building up or running dry', charts=[c_rpl, c_rloss, c_ssr, c_sec, c_mom]),
      dict(id='lth', zh='長期持有者與大戶', en='Long-term holders and whales', sz='長期持有者和大戶在加碼、出貨還是認賠', se='Are long-term holders and whales adding, distributing or selling at a loss', charts=[c_lth, c_lsr, c_sthd, c_dorm, c_lthrl] + [c for c in (c_lthpk, c_lthvs) if c]),
    ]
    px = [[r[0], r[1]] for r in ch['stress']['rows']]
    mo, me = N['modules']['onchain'], (E or {}).get('modules', {}).get('onchain') or {}
    return dict(px=px, kw=ch['viz']['kw'], charts={c['k']: c for g in G for c in g['charts']}, lead_zh=mo['lead'], points_zh=mo['points'], lead_en=me.get('lead') or mo['lead'], points_en=me.get('points') or mo['points'])
