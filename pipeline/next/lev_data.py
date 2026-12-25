# -*- coding: utf-8 -*-
"""「槓桿」這一頁的資料：槓桿和情緒擠不擠。四組：槓桿、波動、選擇權、情緒。
顏色照現有網站 assets/app.js 每張圖自己的畫法（drawFh、drawOih、drawLsa、drawLqv、drawIvt、drawPr、drawFng、drawWiki，
以及 V.deriv.after 裡的 c-vol、c-basis、c-oi）：s1→c3、s4／warn→c5、up→up、down→dn、ink-2→ink、ink-3→k2。
履約價分布、Gamma、清算價位、掛單簿在「價位」那一頁，這裡不重複。"""
from daily1 import D1, D1s


def build(L, N, E, dn, X):
    d = L.get('deriv') or {}; fw = L.get('flows') or {}; vz = d.get('viz') or {}
    ser = lambda c, **k: dict(c=c, **k)
    row = lambda zh, en, v, **k: dict(zh=zh, en=en, v=v, **k)
    R = lambda v, n=2: None if v is None else round(v, n)
    sg = lambda v, n=1: ('%+.*f' % (n, v)).replace('-', '−')
    ymd = lambda s: s.replace('-', '/'); ym = lambda s: s[:7].replace('-', '/'); n0 = lambda v: format(int(round(v)), ',')
    has = lambda x, key='rows': bool(x and x.get(key))
    clip = lambda v: round(max(0, min(100, v)), 1)

    def na(k, zh, en, path, src, wz, we):   # 資料沒來：說清楚缺的是哪一份、這張圖本來要畫什麼
        X[k] = dict(k=k, zh=zh, en=en, na=dict(zh='今天沒有資料：%s（來源 %s）是空的。%s' % (path, src, wz), en='No data today: %s (source: %s) is empty. %s' % (path, src, we)))

    def near(zs, v):   # 狀態列在區間外時只報「離第一個區間還差多少」，所以把離現在比較近的那個區間排前面
        edge = lambda z: min(abs(v - e) for e in (z['lo'], z['hi']) if e is not None)
        return sorted(zs, key=edge) if v is not None else zs

    # ══ 槓桿 ══
    # 資金費率歷史（drawFh）：一條線，零以上綠、零以下橘紅；30% 虛線是 warn 色
    x = d.get('fund_hist')
    if has(x):
        th = (x.get('hot') or {}).get('th') or 30; hs_ = (x.get('hot') or {}).get('st') or {}
        X['fh'] = dict(k='fh', zh='資金費率歷史', en='Funding rate history', hz='7 日平均，年化', he='7-day average, annualized', f='pct1', rng=365, rows=x['rows'], p=1, hero=len(D1s(x['rows'], 3)),
          ser=D1s(x['rows'], 3) + [ser(2, zh='資金費率 7 日平均', en='Funding, 7-day average', t='sign', base=0, w=1.4)],
          refs=[dict(v=th, col='c5', zh='%d%%：做多的槓桿很擠' % th, en='%d%%: leveraged longs are crowded' % th)],
          leg=[['up', '正值：多方付費給空方', 'Positive: longs pay shorts', 'line'], ['dn', '負值：空方付費給多方', 'Negative: shorts pay longs', 'line']],
          dz='%d 家交易所永續合約的資金費率，用未平倉量加權、換成年化，再取 7 日平均（灰色細線是每天的值）。正值是多方付費給空方，越高代表做多的槓桿越擠；轉負代表槓桿偏空。現在高於 %s 以來 %d%% 的日子，虛線是 %d%%%s。' % (
              len(x.get('venues') or []), ym(x['from_']), x['pct'], th, ('，過去升到這裡 %d 次，90 天後有 %d 次上漲' % (hs_['n'], hs_['up'])) if hs_.get('n') else ''),
          de='Funding on perpetuals across %d venues, weighted by open interest, annualized and averaged over 7 days (the thin grey line is each day). Positive means longs pay shorts, and the higher it is, the more crowded leveraged longs are; negative means leverage leans short. It is now higher than on %d%% of days since %s; the dashed line is %d%%%s.' % (
              len(x.get('venues') or []), x['pct'], ym(x['from_']), th, (', reached %d times before, with price higher 90 days later in %d of them' % (hs_['n'], hs_['up'])) if hs_.get('n') else ''))
        sp_ = x.get('split') or {}
        if has(sp_, 'rows') and len(sp_['rows']) >= 60:   # 2026-12-12 Codex 檢視「接下來值得驗證」第一項：各家分歧（cz_viz._fund_split）。回測沒有優勢，只作讀值
            from say_data import own as _own
            _FNM = sp_['names']; _FCOL = dict(Binance='c5', Bybit='c3', OKX='ink', Hyperliquid='c4'); _fbt = sp_['bt']; _fe30, _fb30, _fe7 = _fbt['ev']['d30'], _fbt['base']['d30'], _fbt['ev']['d7']
            _fsg = lambda v: '0.0%' if round(v, 1) == 0 else ('%+.1f%%' % v).replace('-', '−')
            _fnz = '、'.join('%s %s' % (k, _fsg(v)) for k, v in sp_['now'].items()); _fne = ', '.join('%s %s' % (k, _fsg(v)) for k, v in sp_['now'].items())
            _fvz = '%d 家有 %d 家為正' % (sp_['n'], sp_['npos']); _fve = '%d of %d positive' % (sp_['npos'], sp_['n'])
            _fsz = '各家 7 日平均（年化）：%s，最高最低差 %.1f 個百分點。%s' % (_fnz, sp_['spread'], ('有正有負，加權平均接近零是互相抵銷，不是大家都平靜。' if abs(x['value']) < 3 else '有正有負，各家不一致。') if sp_['mixed'] else '方向一致。')
            _fse = 'Each venue, 7-day average (annualized): %s; top-to-bottom gap %.1f points. %s' % (_fne, sp_['spread'], ('Signs are mixed, so a near-zero average comes from venues offsetting each other, not from calm everywhere.' if abs(x['value']) < 3 else 'Signs are mixed across venues.') if sp_['mixed'] else 'All on the same side.')
            if _fe30 and _fb30:
                _fsz += '%s 起，Binance、Bybit、OKX 開始有正有負 %d 次，之後 30 天中位數 %s、上漲 %d%%、最差 %s；一般日子 %s、%d%%。沒有優勢，只說明槓桿在不同交易所不一致。' % (ym(_fbt['from_']), _fe30['n'], _fsg(_fe30['med']), _fe30['up'], _fsg(_fe30['worst']), _fsg(_fb30['med']), _fb30['up'])
                _fse += ' Since %s, Binance, Bybit and OKX split signs %d times; 30 days later the median was %s, up %d%% of the time, worst %s, against %s and %d%% on any day. No edge; it only shows leverage disagreeing across venues.' % (ym(_fbt['from_']), _fe30['n'], _fsg(_fe30['med']), _fe30['up'], _fsg(_fe30['worst']), _fsg(_fb30['med']), _fb30['up'])
            X['fh']['modes'] = [dict(mz='加權平均', me='Weighted'), dict(mz='各家分歧', me='By venue', hz='7 日平均，年化', he='7-day average, annualized', f='pct1', rows=sp_['rows'], p=1, rng=365, hero=0,
                ser=[ser(2 + i, zh=k, en=k, col=_FCOL.get(k, 'k2'), w=1.4) for i, k in enumerate(_FNM)], refs=[dict(v=0, col='k2', solid=1)], zones=[], marks=[],
                leg=[['k2', 'Hyperliquid 2024-10 起才有；Deribit 沒有歷史', 'Hyperliquid starts 2024-10; Deribit has no history', 'dash']],
                say=_own([('各家分歧', 'By venue', _fvz, _fve, 'neu', _fsz, _fse)], _fsz, _fse),
                dz='把加權平均拆回各家交易所，每家各畫 7 日平均（年化）。加權平均接近零有兩種情況：大家都接近零（真的平靜），或有正有負互相抵銷（槓桿在不同交易所站不同邊）。這張圖分得出是哪一種。回測沒有優勢，只作讀值。',
                de='The weighted average split back into each venue, each a 7-day average (annualized). A near-zero average can mean every venue is near zero (genuinely calm) or that positive and negative venues cancel out (leverage taking different sides on different venues). This view shows which. No edge in the backtest; a reading only.')]
    else:
        na('fh', '資金費率歷史', 'Funding rate history', 'deriv.fund_hist', 'Coinalyze', '這張圖畫多家永續合約以未平倉加權的資金費率，7 日平均、年化。', 'This chart shows open-interest-weighted perpetual funding, 7-day average, annualized.')

    # 期貨基差曲線（V.deriv.after 的 c-basis）：一條 s4 色的線。橫軸是離到期的天數，不是日期
    bs = vz.get('basis') or {}; cv = bs.get('curve') or (d.get('deriv') or {}).get('basis_curve'); dd = d.get('deriv') or {}
    if cv:
        ys = [q[1] for q in cv]; med = bs.get('median', dd.get('basis_median')); fa = bs.get('funding', dd.get('funding_ann'))
        lvl = ('水準偏高，槓桿偏熱', 'which is high: leverage is running hot') if max(ys) > 15 else ('水準很低，做多的需求冷淡', 'which is very low: little demand to be long') if min(ys) < 3 else ('在常態範圍內', 'inside the normal range')
        X['basis'] = dict(k='basis', zh='期貨基差曲線', en='Futures basis curve', hz='各到期日年化基差的中位數', he='Median annualized basis across expiries', hs=dict(v=med if med is not None else sorted(ys)[len(ys) // 2], f='p2'),
          xy=dict(xk='dte', f='p2', series=[dict(zh='年化基差', en='Basis', col='c5', w=2.2, rows=cv)], ref=dict(v=15, zh='15%：槓桿偏熱', en='15%: leverage running hot')),
          dz='期貨比現貨貴多少，換成年化；橫軸是離到期還有幾天（不含 7 天內到期的）。基差高代表大家願意多付錢用期貨做多：3–15%% 算常態，超過 15%% 是槓桿偏熱，低於 3%% 是做多的需求冷淡。現在各到期日在 %.1f–%.1f%%，%s%s。' % (
              min(ys), max(ys), lvl[0], ('；永續資金費率年化 %s%%' % sg(fa)) if fa is not None else ''),
          de='How much futures trade above spot, annualized; the horizontal axis is days to expiry (expiries within 7 days are left out). A high basis means traders pay up to be long through futures: 3–15%% is normal, above 15%% is hot, below 3%% is cold. Expiries now sit at %.1f–%.1f%%, %s%s.' % (
              min(ys), max(ys), lvl[1], ('; perpetual funding is %s%% annualized' % sg(fa)) if fa is not None else ''))
    else:
        na('basis', '期貨基差曲線', 'Futures basis curve', 'deriv.viz.basis.curve', 'Deribit', '這張圖畫各到期日期貨相對現貨的年化溢價。', 'This chart shows the annualized premium of futures over spot for each expiry.')

    # 全市場未平倉量（drawOih）：一條 s4 色的線加面積
    x = d.get('oi_hist')
    if has(x):
        pu = (x.get('px30') or 0) >= 0; ou = (x.get('chg30') or 0) >= 0
        K = {(False, True): ('價格跌、未平倉增加，代表有人逆勢開新倉，槓桿在堆，之後容易有一邊被清算', 'Price down with open interest up means new positions against the move: leverage is building, and one side tends to get liquidated later'),
             (True, True): ('價格漲、未平倉也增加，代表新資金用槓桿在追，漲勢有一部分靠槓桿撐', 'Price up with open interest up means new money is chasing with leverage, so part of the rally rests on it'),
             (False, False): ('價格跌、未平倉減少，代表多單在平倉或被清算，槓桿在退', 'Price down with open interest down means longs are closing or being liquidated: leverage is unwinding'),
             (True, False): ('價格漲、未平倉減少，代表是空單回補在推，槓桿在退', 'Price up with open interest down means short covering is driving it: leverage is unwinding')}[(pu, ou)]
        X['oih'] = dict(k='oih', zh='全市場未平倉量', en='Total open interest', pr=dict(ud=['逆勢加槓桿', 'Leverage added into the drop', '價格跌、未平倉的顆數反而增加：有人在下跌中開新的槓桿部位（接跌的多單或追空的空單）。槓桿越堆越多，之後越容易有一邊被大量清算。', 'Price fell while open interest in BTC rose: new leveraged positions were opened into the drop, longs catching it or shorts chasing it. The more leverage piles up, the more likely one side gets flushed later.'], du=['漲時槓桿退場', 'Leverage left on the rise', '價格漲、未平倉的顆數反而減少：上漲不是借錢推上去的，多半是現貨買盤或空單回補。', 'Price rose while open interest fell: the rise was not driven by leverage, more likely spot buying or shorts covering.']), hz='永續合約未平倉合計', he='Perpetual open interest, total', f='btc0', rng=365, rows=[[r[0], r[1], None if r[2] is None else int(round(r[2] * 1000))] for r in x['rows']], p=1,
          ser=[ser(2, zh='永續未平倉', en='Perpetual open interest', col='c5', fill=1, w=1.5)],
          dz='%d 家交易所共 %d 個 BTC 永續合約還沒平倉的部位，換算成顆，現在高於 %s 以來 %d%% 的日子。要和價格一起看：近 30 天價格 %s%%、未平倉 %s%%，%s。' % (
              len(x.get('exch') or []), x.get('n') or 0, ym(x['from_']), x['pct'], sg(x['px30']), sg(x['chg30']), K[0]),
          de='Open positions in %d BTC perpetual contracts on %d venues, in BTC, now higher than on %d%% of days since %s. Read it against price: over 30 days price is %s%% and open interest %s%%. %s.' % (
              x.get('n') or 0, len(x.get('exch') or []), x['pct'], ym(x['from_']), sg(x['px30']), sg(x['chg30']), K[1]))
    else:
        na('oih', '全市場未平倉量', 'Total open interest', 'deriv.oi_hist', 'Coinalyze', '這張圖畫各交易所 BTC 永續合約未平倉量的合計（顆）。', 'This chart shows total open interest in BTC perpetual contracts across venues, in BTC.')

    # 多空帳戶比（drawLsa）：Binance s1、Bybit s4；Binance 前 10% 是紅帶、後 10% 是綠帶；50% 灰線
    x = d.get('ls_acct')
    if has(x):
        p90, p10 = x['p90'], x['p10']
        zs = near([dict(lo=p90, hi=None, col='dn', zh='在最高的 10%：做多的帳戶很擠', en='In the top 10%: long accounts are crowded', nz='最高 10% 的門檻', ne='the top-10% line'),
                   dict(lo=None, hi=p10, col='up', zh='在最低的 10%：做多的帳戶很少', en='In the bottom 10%: few accounts are long', nz='最低 10% 的門檻', ne='the bottom-10% line')], x.get('binance'))
        X['lsa'] = dict(k='lsa', zh='多空帳戶比', en='Long/short account ratio', hz='Binance 持多單的帳戶占比', he='Share of Binance accounts that are long', f='p1', rng=365, rows=x['rows'], p=1, hero=1,
          ser=[ser(3, zh='Bybit', en='Bybit', col='c5', w=1.2), ser(2, zh='Binance', en='Binance', col='c3', w=1.5)],
          refs=[dict(v=50, col='k2', zh='50%', en='50%')], zones=zs,
          leg=[['dn', 'Binance 最高的 10%%（≥ %.1f%%）' % p90, 'Binance top 10%% (≥ %.1f%%)' % p90, 'box'], ['up', 'Binance 最低的 10%%（≤ %.1f%%）' % p10, 'Binance bottom 10%% (≤ %.1f%%)' % p10, 'box']],
          dz='BTCUSDT 永續合約上，持多單的帳戶佔全部有部位帳戶的比例。算的是帳戶數、不是部位大小，比較像散戶的情緒，常當反向參考：大家都做多的時候，容易往下洗。紅色帶和綠色帶是 Binance 在 %s 以來最高和最低的 10%%。' % ym(x['from_']),
          de='The share of accounts holding longs among all accounts with a BTCUSDT perpetual position. It counts accounts, not position size, so it reads like retail sentiment and is used as a contrarian gauge: when everyone is long, price tends to flush them. The red and green bands are the top and bottom tenth of Binance readings since %s.' % ym(x['from_']))
    else:
        na('lsa', '多空帳戶比', 'Long/short account ratio', 'deriv.ls_acct', 'Coinalyze', '這張圖畫 Binance 和 Bybit 上持多單的帳戶占比。', 'This chart shows the share of accounts that are long on Binance and Bybit.')

    # 每日多空清算量（drawLqv）：空單被清算往上、綠；多單被清算往下、橘紅；平方根刻度；圓圈是清算最多的幾天
    x = d.get('liq_vol')
    if has(x):
        rw = x['rows']; out = []; j = 0; sl = ss = 0.0
        for i, r in enumerate(rw):   # 近 30 天多單佔清算的比例（網站只給最新一個數字 d30.share，這裡照同樣的算法往回算成一條線）
            ss += r[2] or 0; sl += -(r[3] or 0)
            while rw[j][0] <= r[0] - 30: ss -= rw[j][2] or 0; sl -= -(rw[j][3] or 0); j += 1
            out.append([r[0], r[1], r[2], r[3], R(sl / (sl + ss) * 100, 1) if i >= 29 and sl + ss > 0 else None])
        tl = (x.get('hi_long') or {}).get('th') or 70; ts = (x.get('hi_short') or {}).get('th') or 30; d30 = x.get('d30') or {}
        usdm = lambda v: ('$%.2fB' % (v / 1000)) if v >= 1000 else '$%dM' % round(v)
        mk = []
        for t in x.get('top') or []:
            lg = t['long'] >= t['short']; v = t['long'] if lg else t['short']
            mk.append(dict(d=dn(t['date']), v=-v if lg else v, col='dn' if lg else 'up', up=0 if lg else 1, zh=t['date'][2:].replace('-', '/') + ' ' + usdm(v), en=t['date'][2:].replace('-', '/') + ' ' + usdm(v)))
        zs = near([dict(lo=tl, hi=None, col='dn', zh='多單佔 %d%% 以上：被迫賣出的多' % tl, en='Longs at %d%% or more: mostly forced selling' % tl, nz='多單佔 %d%% 的門檻' % tl, ne='the %d%% long-share line' % tl),
                   dict(lo=None, hi=ts, col='up', zh='多單佔 %d%% 以下：被迫買回的多' % ts, en='Longs at %d%% or less: mostly forced buying' % ts, nz='多單佔 %d%% 的門檻' % ts, ne='the %d%% long-share line' % ts)], out[-1][4])
        X['lqv'] = dict(k='lqv', zh='每日多空清算量', en='Daily long and short liquidations', hz='近 30 天的清算裡，多單佔的比例', he='Longs as a share of the last 30 days of liquidations', rng=365, rows=out, p=1,
          dz='每天被交易所強制平倉的 BTC 永續多單和空單（百萬美元），是實際紀錄、不是推算。多單被清算多，是下跌時被迫賣出的多；空單多，是上漲時被迫買回的多。交易所公開的清算資料會少報，所以看多空的比例，不要看總額%s。' % (
              ('；近 30 天多單 %s、空單 %s' % (usdm(d30['long']), usdm(d30['short']))) if d30.get('long') is not None else ''),
          de='BTC perpetual longs and shorts force-closed by exchanges each day ($M), from actual records, not an estimate. More long liquidations mean forced selling on the way down; more short liquidations mean forced buying on the way up. Public liquidation feeds under-report, so compare longs with shorts rather than reading the totals%s.' % (
              ('; over 30 days, longs %s and shorts %s' % (usdm(d30['long']), usdm(d30['short']))) if d30.get('long') is not None else ''),
          modes=[dict(mz='每日', me='Daily', f='usdM', tf='sqrt', hero=2, marks=mk,
                      ser=[ser(2, zh='空單被清算（往上）', en='Shorts liquidated (up)', t='bar', col='up'), ser(3, zh='多單被清算（往下）', en='Longs liquidated (down)', t='bar', col='dn'), ser(4, hide=1, f='p1')],
                      leg=[['k2', '圓圈：清算最多的幾天', 'Circles: the largest days', 'ring']]),
                 dict(mz='30 日多單占比', me='30-day long share', f='p1', hero=0, dom=[0, 100],
                      ser=[ser(4, zh='近 30 天清算裡多單佔的比例', en='Longs as a share of 30-day liquidations', col='c5', w=1.6)], refs=[dict(v=50, col='k2', zh='50%', en='50%')], zones=zs,
                      leg=[['dn', '多單佔 %d%% 以上' % tl, 'Longs at %d%% or more' % tl, 'box'], ['up', '多單佔 %d%% 以下' % ts, 'Longs at %d%% or less' % ts, 'box']])])
    else:
        na('lqv', '每日多空清算量', 'Daily long and short liquidations', 'deriv.liq_vol', 'Coinalyze', '這張圖畫每天被強制平倉的多單和空單，以及近 30 天多單佔的比例。', 'This chart shows daily long and short liquidations and the 30-day share of longs.')

    # ══ 波動 ══
    # 隱含 vs 實際波動（V.deriv.after 的 c-vol）：DVOL s4、RV30 s1；兩線之間隱含高塗綠、實際高塗橘紅。
    # 規格沒有「兩線之間上色」，所以差距另外做成一條正負上色的線，放在第二個檢視
    v = vz.get('vol'); dv = d.get('dvol') or {}
    if has(v):
        rows = [[r[0], r[1], r[2], R(r[1] - r[2], 2) if r[1] is not None and r[2] is not None else None] for r in v['rows']]
        pc = dv.get('pct_1y', v.get('dvol_pct_1y'))
        X['vol'] = dict(k='vol', zh='隱含波動 vs 實際波動', en='Implied vs realized volatility', hz='隱含 − 實際（點）', he='Implied − realized (points)', f='p1', rows=rows,
          dz='隱含波動（DVOL）是選擇權價格反推出來、市場預期未來 30 天會動多大；實際波動（RV30）是過去 30 天真的動了多大，兩個都是年化。隱含比實際高，代表市場在為之後的波動多付錢；實際比隱含高，代表選擇權低估了波動。%s' % (
              ('DVOL 現在 %.1f%%，在近一年第 %d 百分位%s。' % (dv['value'], round(pc), ('，IV Rank %d（一年最低到最高之間的位置，0＝最低、100＝最高）' % round((d.get('dvol_spk') or {})['rank'])) if (d.get('dvol_spk') or {}).get('rank') is not None and (d.get('dvol_spk') or {}).get('date') == dv.get('date') else '')) if dv.get('value') is not None and pc is not None else ''),
          de='Implied volatility (DVOL) is the 30-day move the options market is pricing; realized volatility (RV30) is how much price actually moved over the last 30 days. Both are annualized. Implied above realized means the market is paying up for future movement; realized above implied means options underpriced it. %s' % (
              ('DVOL is now %.1f%%, at the %s percentile of the past year%s.' % (dv['value'], ordinal(round(pc)), (', with an IV Rank of %d (where it sits between the year\'s low and high, 0 = low, 100 = high)' % round((d.get('dvol_spk') or {})['rank'])) if (d.get('dvol_spk') or {}).get('rank') is not None and (d.get('dvol_spk') or {}).get('date') == dv.get('date') else '')) if dv.get('value') is not None and pc is not None else ''),
          modes=[dict(mz='兩條線', me='Both lines', hero=2, ser=[ser(1, zh='隱含波動 DVOL', en='Implied (DVOL)', col='c5', w=1.7), ser(2, zh='實際波動 RV30', en='Realized (RV30)', col='c3', w=1.7), ser(3, hide=1, t='sign', base=0, f='s1')], bands=[dict(a=1, b=2, col='up', col2='dn', op=.2)],
                      leg=[['up', '隱含比實際高', 'Implied above realized', 'box'], ['dn', '實際比隱含高', 'Realized above implied', 'box']]),
                 dict(mz='差距', me='Gap', hero=0, f='s1', ser=[ser(3, zh='隱含 − 實際', en='Implied − realized', t='sign', base=0, w=1.5)],
                      leg=[['up', '隱含比實際高', 'Implied above realized', 'box'], ['dn', '實際比隱含高', 'Realized above implied', 'box']])])
        # 2026-12-05 使用者傳 Deribit DVOL 截圖（12/04 衝到 139）後說「加進網站」：第三個檢視「暴衝之後」，DVOL 全歷史＋價格，
        # 標出每次跌出來的波動暴衝（pipeline/dvol_spk.py：當天最高 ≥ 90 且 BTC 比 30 天最高收盤低 20% 以上），寫之後 90 天再跌多少
        k_ = d.get('dvol_spk')
        if has(k_) and k_.get('ev'):
            ru = k_['rule']; mk = []
            for e in k_['ev']:
                dz_ = ymd(e['d'])[2:]
                if e['pending']:
                    zh_ = '%s 最高 %.0f · 結果還沒出來' % (dz_, e['hi']); en_ = '%s high %.0f · outcome pending' % (dz_, e['hi']); col = 'c5'
                else:
                    bot = e['low'] >= -5
                    zh_ = '%s · %s' % (dz_, '%d 天後見低' % e['low_n'] if bot else '之後再跌 %d%%' % round(-e['low']))
                    en_ = '%s · %s' % (dz_, 'low %d days on' % e['low_n'] if bot else 'fell %d%% more' % round(-e['low']))
                    col = 'up' if bot else 'dn'
                mk.append(dict(d=dn(e['d']), v=e['cl'], col=col, up=1, zh=zh_, en=en_))
            done = [e for e in k_['ev'] if not e['pending']]; nb = k_['bottom']; worse = [e for e in done if e['low'] < -5]
            X['vol']['modes'].append(dict(mz='暴衝之後', me='After spikes', hz='DVOL 日收盤（全歷史）', he='DVOL daily close (full history)', f='p1', rows=[[dn(r[0]), r[1], r[2], r[3]] for r in k_['rows']], p=3, hero=0, rng=0, noext=1,
              ser=[ser(1, zh='DVOL 日收盤', en='DVOL daily close', col='c5', w=1.4), ser(2, hide=1, zh='DVOL 當天最高', en='DVOL intraday high')],
              refs=[dict(v=ru['hi'], col='k2', zh='暴衝門檻 %d' % ru['hi'], en='Spike line %d' % ru['hi'])], marks=mk,
              leg=[['up', '之後 %d 天內再跌不到 5%%' % ru['fwd'], 'Fell less than 5%% more within %d days' % ru['fwd'], 'ring'], ['dn', '之後又跌超過 5%', 'Fell more than 5% afterwards', 'ring']],
              src='Deribit DVOL · ' + ymd(k_['date']), srce='Deribit DVOL · ' + k_['date'],
              dz='這是什麼：DVOL 從 2021 年 3 月有資料以來的每日收盤，上格是 BTC 價格。暴衝的定義是那一天 DVOL 最高到 %d 以上、而且 BTC 比近 30 天最高的收盤低 %d%% 以上，也就是跌出來的恐慌；%d 天內又碰到算同一次。'
                 '怎麼看：圈是每次暴衝的第一天，綠圈是之後 %d 天內再跌不到 5%%（%d 次，見低在 %d–%d 天後），紅圈是之後又跌了 %s（%d 次）。'
                 '要保留的地方：只有 %d 次，一半一半，不能拿來說這次是底；DVOL 量的是預期波動多大，不是方向。' % (
                     ru['hi'], ru['dd'], ru['gap'], ru['fwd'], nb, min(e['low_n'] for e in done if e['low'] >= -5), max(e['low_n'] for e in done if e['low'] >= -5),
                     '%d%%–%d%%' % (round(-max(e['low'] for e in worse)), round(-min(e['low'] for e in worse))) if worse else '', len(worse), len(done)),
              de='What it is: every daily DVOL close since data began in March 2021, with BTC price on top. A spike means DVOL hit %d or more intraday while BTC sat %d%% or more below its highest close of the past 30 days: fear from a fall. Hits within %d days count as one. '
                 'How to read it: circles mark the first day of each spike; green means BTC fell less than 5%% further within %d days (%d times, the low %d–%d days later), red means it fell %s further (%d times). '
                 'Caveats: only %d cases, split about evenly, so this does not call a bottom; DVOL measures how big moves may be, not their direction.' % (
                     ru['hi'], ru['dd'], ru['gap'], ru['fwd'], nb, min(e['low_n'] for e in done if e['low'] >= -5), max(e['low_n'] for e in done if e['low'] >= -5),
                     '%d%%–%d%%' % (round(-max(e['low'] for e in worse)), round(-min(e['low'] for e in worse))) if worse else '', len(worse), len(done))))
    else:
        na('vol', '隱含波動 vs 實際波動', 'Implied vs realized volatility', 'deriv.viz.vol', 'Deribit DVOL、Kraken RV30', '這張圖比較選擇權預期的波動和過去 30 天實際的波動。', 'This chart compares the volatility options are pricing with what was realized over the last 30 days.')

    # 隱含波動率期限結構（drawIvt）：今天 s4 實線、7 天前 ink-2 虛線、30 天前 ink-3 細虛線。橫軸是離到期的天數
    x = d.get('ivterm')
    if has(x, 'curve') and x.get('t'):
        t = x['t']; tv = lambda k: t.get(str(k), t.get(k)); p7 = x.get('prev7') or {}; p30 = x.get('prev30') or {}
        S = []
        if p30.get('curve'): S.append(dict(zh='一個月前', en='30d ago', col='k2', w=1.3, dash='2 3', rows=p30['curve']))
        if p7.get('curve'): S.append(dict(zh='一週前', en='7d ago', col='ink', w=1.4, dash='5 4', rows=p7['curve']))
        S.append(dict(zh='今天', en='Today', col='c5', w=2.2, rows=x['curve']))
        ST = dict(inv=('近月比較貴，是倒掛', 'near-dated is pricier: inverted'), flat=('兩邊相差不到 1 點，大致持平', 'less than a point apart: roughly flat'), norm=('遠月比較貴，是正常的形狀', 'longer-dated is pricier: the normal shape'))[x.get('state') if x.get('state') in ('inv', 'flat', 'norm') else 'flat']
        X['ivt'] = dict(k='ivt', zh='隱含波動率期限結構', en='Implied volatility term structure', hz='7 天 − 90 天（點）；正的是倒掛', he='7 days − 90 days (points); positive = inverted', hs=dict(v=x.get('slope'), f='s2'),
          xy=dict(xk='dte', f='p1', series=S, ref=None, marks=[dict(x=k_, y=tv(k_), col='c5', zh='%d 天 %.1f%%' % (k_, tv(k_)), en='%dd %.1f%%' % (k_, tv(k_))) for k_ in (7, 90) if tv(k_) is not None]),
          dz='每個到期日價平選擇權的隱含波動，橫軸是離到期還有幾天。遠月比近月高是平靜時的正常形狀；近月比遠月高叫倒掛，代表市場覺得眼前幾天的風險比較大。現在 7 天 %.1f%%、90 天 %.1f%%，%s%s' % (
              tv(7), tv(90), ST[0], '。' if S[:-1] else '；曲線從 %s 起每天存一張，滿 7 天、30 天後會疊上當時的曲線來比。' % ymd(x.get('since') or '')),
          de='At-the-money implied volatility for each expiry, against days to expiry. Longer-dated above near-dated is the calm-market shape; near-dated above longer-dated is an inversion, meaning the market sees more risk in the next few days. Now 7 days is %.1f%% and 90 days %.1f%%, %s%s' % (
              tv(7), tv(90), ST[1], '.' if S[:-1] else '; the curve has been saved daily since %s, and the curves from 7 and 30 days ago will be overlaid once they exist.' % (x.get('since') or '')))
        if X['ivt']['xy']['ref'] is None: del X['ivt']['xy']['ref']
        og = (d.get('options') or {}).get('grid'); oe = [e for e in (og or {}).get('exps') or [] if e['dte'] >= 7 and sum(v is not None for v in e['iv']) >= 8]
        if og and len(oe) >= 3:   # 曲面（2026-11-16，規則見 page.html ㉛）：同一張卡多一個檢視；到期不到 7 天的不畫，兩端會爆高、把其他的壓扁
            X['ivt']['modes'] = [dict(mz='期限結構', me='Term structure'), dict(mz='曲面', me='Surface')]
            X['ivt']['d3'] = dict(kind='iv', spot=og['spot'], ivx=og['ivx'], exps=[{k: e[k] for k in ('d', 'dte', 'f', 'iv', 'atm', 'tc', 'tp')} for e in oe],
                                  srcz='曲面用每個履約價價外那一邊的標記隱含波動率，只畫 $%dk 到 $%dk、到期 7 天以上的到期日。沿著到期日的那條粗線是平值，就是「期限結構」那條線換個角度看；平面是其中一個到期日的微笑曲線。' % (og['ivx']['k0'] // 1000, (og['ivx']['k0'] + og['ivx']['n'] * og['ivx']['kw']) // 1000),
                                  srce='The surface uses the out-of-the-money mark implied volatility at each strike, from $%dk to $%dk, for expiries at least 7 days out. The bold line running across expiries is at the money: the term-structure line seen from another angle. The flat view is one expiry\'s smile.' % (og['ivx']['k0'] // 1000, (og['ivx']['k0'] + og['ivx']['n'] * og['ivx']['kw']) // 1000))
    else:
        na('ivt', '隱含波動率期限結構', 'Implied volatility term structure', 'deriv.ivterm', 'Deribit', '這張圖畫各到期日價平選擇權的隱含波動：今天、7 天前、30 天前各一條。', 'This chart shows at-the-money implied volatility by expiry: today, 7 days ago and 30 days ago.')

    # ══ 選擇權 ══
    # 各到期未平倉（V.deriv.after 的 c-oi）：網站是每個到期日一根柱子，買權綠、賣權橘紅疊起來。
    # 橫軸是未來的到期日，不是時間序列，所以做成清單：橫條長度是那個到期日的未平倉量
    # 選擇權推算的價格區間（2026-11-18 使用者要求，Glassnode 週報那張扇形圖；規則見 page.html ㊲）：每個到期日的風險中性分布（opt_grid._dist），
    #   深色是 25–75 百分位、淺色是 15–85，中間的線是中位數；參考線是已實現價格、短期持有者成本、真實市場均價。這是選擇權的定價，不是預測
    og = (d.get('options') or {}).get('grid') or {}; oe = [e for e in og.get('exps') or [] if e.get('dist')]
    if len(oe) >= 4 and og.get('qk'):
        t0 = dn(og['date']); sp = og['spot']; QK = og['qk']; iq = {p: i for i, p in enumerate(og['qs'])}
        lv = {x['key']: x['value'] for x in ((L.get('cycle') or {}).get('levels') or {}).get('levels') or [] if x.get('value')}
        def pb(e, k):   # 到期時在 k 以下的機率（qk 之間線性內插）
            c = e['dist']['cdf']
            if k <= QK[0]: return c[0]
            if k >= QK[-1]: return c[-1]
            j = next(i for i in range(1, len(QK)) if QK[i] >= k); return c[j - 1] + (c[j] - c[j - 1]) * (k - QK[j - 1]) / (QK[j] - QK[j - 1])
        q = lambda e, p: e['dist']['q'][iq[p]]
        fan = lambda a_, b_: [[t0, sp, sp]] + [[dn(e['d']), q(e, a_), q(e, b_)] for e in oe]
        far = oe[-1]; mid = min(oe, key=lambda e: abs(e['dte'] - 90)); rp, sth, tmm = lv.get('rp'), lv.get('sth'), lv.get('tmm')
        kf = lambda v: '$%sK' % ('%.1f' % (v / 1000)).rstrip('0').rstrip('.')
        md_ = lambda s_: '%d/%d/%d' % (int(s_[:4]), int(s_[5:7]), int(s_[8:]))
        refs = [dict(v=v, col=c_, zh='%s %s' % (z, kf(v)), en='%s %s' % (e_, kf(v))) for v, c_, z, e_ in ((rp, 'k2', '已實現價格', 'Realized price'), (sth, 'ac', '短期持有者成本', 'STH cost'), (tmm, 'c4', '真實市場均價', 'True market mean')) if v]
        p_rp = pb(far, rp) * 100 if rp else None; p_sth = (1 - pb(far, sth)) * 100 if sth else None
        X['orng'] = dict(k='orng', zh='選擇權推算的價格區間', en='Options-implied price range', hz='%s 到期，在已實現價格（%s）以下的機率' % (md_(far['d']), kf(rp)) if rp else '%s 到期的中位數' % md_(far['d']),
          he='Chance of settling below the realized price (%s) at the %s expiry' % (kf(rp), far['d'].replace('-', '/')) if rp else 'Median at the %s expiry' % far['d'].replace('-', '/'),
          hs=dict(v=round(p_rp, 1), f='p0') if rp else dict(v=q(far, 50), f='usd0'),
          xy=dict(xk='dt', f='usd0', pxd=120, fans=[dict(rows=fan(15, 85), col='c3', op=.16), dict(rows=fan(25, 75), col='c3', op=.3)], refs=refs,
                  series=[dict(zh='中位數', en='Median', col='c3', w=2, rows=[[t0, sp]] + [[dn(e['d']), q(e, 50)] for e in oe])] +
                         [dict(zh=z, en=e_, col='c3', hide=1, rows=[[t0, sp]] + [[dn(e['d']), q(e, p)] for e in oe]) for p, z, e_ in ((85, '85分位', 'P85'), (75, '75分位', 'P75'), (25, '25分位', 'P25'), (15, '15分位', 'P15'))],
                  vl=[dict(x=t0, zh='今天', en='Today', col='k2')],
                  leg=[['c3', '25–75 百分位（一半的機率落在這裡）', '25th–75th percentile (half the odds)', 'box'], ['c3', '15–85 百分位', '15th–85th percentile', 'box'], ['c3', '中位數', 'Median', 'line'], ['ink', 'BTC 價格（近 120 天）', 'BTC price (last 120 days)', 'line']]),
          dz='把 Deribit 每個到期日的選擇權價格，換算成「到期時價格落在哪裡」的機率：深色是 25–75 百分位（一半的機率在這裡面），淺色是 15–85。'
             '%s 到期（約 %d 天後）25–75 是 %s 到 %s；%s 到期中位數 %s，%s%s。'
             '這是選擇權的定價（風險中性），包含避險的成本，不是預測；最外圍的履約價以外用最後一檔的隱含波動率外推。' % (
              md_(mid['d']), mid['dte'], kf(q(mid, 25)), kf(q(mid, 75)), md_(far['d']), kf(q(far, 50)),
              ('收在已實現價格 %s 以下的機率 %.0f%%' % (kf(rp), p_rp)) if rp else '', ('、站回短期持有者成本 %s 以上的機率 %.0f%%' % (kf(sth), p_sth)) if sth else ''),
          de='Deribit option prices for each expiry, turned into odds of where price settles: the dark band is the 25th–75th percentile (half the odds), the light band the 15th–85th. '
             'At the %s expiry (about %d days out) the 25–75 range is %s to %s; at the %s expiry the median is %s%s%s. '
             'This is what options price (risk-neutral, including the cost of hedging), not a forecast; beyond the outermost strikes the last implied volatility is carried out.' % (
              mid['d'].replace('-', '/'), mid['dte'], kf(q(mid, 25)), kf(q(mid, 75)), far['d'].replace('-', '/'), kf(q(far, 50)),
              (', with a %.0f%% chance of settling below the realized price %s' % (p_rp, kf(rp))) if rp else '', (' and %.0f%% of settling above the STH cost %s' % (p_sth, kf(sth))) if sth else ''))
        from say_data import own   # 2026-12-03 這張原本沒有讀數（全站唯一沒表態的卡）；看法在 leans.orng：選擇權定價，不指方向
        fe = lambda s_: s_.replace('-', '/'); med = q(far, 50); mchg = (med / sp - 1) * 100
        it = [('約 %d 天後' % mid['dte'], 'About %d days out' % mid['dte'], '%s–%s' % (kf(q(mid, 25)), kf(q(mid, 75))), '%s–%s' % (kf(q(mid, 25)), kf(q(mid, 75))), 'neu',
               '%s 到期，一半的機率落在這個區間；15–85 百分位是 %s 到 %s。' % (md_(mid['d']), kf(q(mid, 15)), kf(q(mid, 85))), 'Half the odds for the %s expiry fall in this range; the 15th–85th percentile runs %s to %s.' % (fe(mid['d']), kf(q(mid, 15)), kf(q(mid, 85)))),
              ('最遠到期的中位數', 'Median, furthest expiry', kf(med), kf(med), 'neu',
               '%s 到期（約 %d 天後），比現在的 %s %s %.0f%%。選擇權價格含避險成本，中位數不是目標價。' % (md_(far['d']), far['dte'], kf(sp), '高' if mchg >= 0 else '低', abs(mchg)),
               'At the %s expiry (about %d days out), %.0f%% %s than today\'s %s. Option prices include hedging costs, so the median is not a price target.' % (fe(far['d']), far['dte'], abs(mchg), 'higher' if mchg >= 0 else 'lower', kf(sp)))]
        if rp: it.append(('跌破已實現價格的機率', 'Odds below the realized price', '%.0f%%' % p_rp, '%.0f%%' % p_rp, 'neu',
               '%s 到期收在 %s 以下的機率%s。' % (md_(far['d']), kf(rp), ('；站回短期持有者成本 %s 以上 %.0f%%' % (kf(sth), p_sth)) if sth else ''),
               'Chance of settling below %s at the %s expiry%s.' % (kf(rp), fe(far['d']), ('; %.0f%% of settling above the STH cost %s' % (p_sth, kf(sth))) if sth else '')))
        X['orng']['say'] = own(it, '選擇權定價：%s 到期一半的機率落在 %s–%s%s。' % (md_(mid['d']), kf(q(mid, 25)), kf(q(mid, 75)), ('，跌破已實現價格的機率 %.0f%%' % p_rp) if rp else ''),
                               'Options price half the odds for %s between %s and %s%s.' % (fe(mid['d']), kf(q(mid, 25)), kf(q(mid, 75)), (', with a %.0f%% chance of settling below the realized price' % p_rp) if rp else ''))
    op = vz.get('options') or {}; ex = op.get('expiries')
    if ex:
        tt = op.get('totals') or {}; ca = tt.get('call_btc') or sum(e[2] for e in ex); pa = tt.get('put_btc') or sum(e[3] for e in ex); al = (ca + pa) or 1; mx = max(e[2] + e[3] for e in ex) or 1
        ub = lambda b: ('約 %s 億美元' % n0(b * 10), 'about $%.1fB' % b) if b is not None else (None, None)
        rows = [row('買權合計', 'Calls, all expiries', ca, f='btc0', bar=clip(ca / al * 100), col='up', nz=ub(tt.get('call_usd_b'))[0], ne=ub(tt.get('call_usd_b'))[1]),
                row('賣權合計', 'Puts, all expiries', pa, f='btc0', bar=clip(pa / al * 100), col='dn', nz=ub(tt.get('put_usd_b'))[0], ne=ub(tt.get('put_usd_b'))[1])]
        for e in ex:
            tot = e[2] + e[3]
            if tot / al < .01: continue
            pcr_ = e[3] / e[2] if e[2] else None; col = 'k2' if pcr_ is None else 'up' if pcr_ < .7 else 'dn' if pcr_ > 1 else 'k2'   # 照網站 dvInterp：賣權／買權 < 0.7 偏多、> 1 偏避險、中間算平衡
            rows.append(row('%s 到期（%d 天後）' % (ymd(e[0]), e[1]), '%s (%dd)' % (e[0], e[1]), '買 %s · 賣 %s' % (n0(e[2]), n0(e[3])), ve='C %s · P %s' % (n0(e[2]), n0(e[3])), seg=[[clip(e[2] / mx * 100), 'up'], [clip(e[3] / mx * 100), 'dn']], col=col if tot >= mx else None,
                            nz='佔全部 %d%% · 賣權 ÷ 買權 %s · 最大痛點 $%s' % (round(tot / al * 100), '—' if pcr_ is None else '%.2f' % pcr_, n0(e[4])), ne='%d%% of all · put ÷ call %s · max pain $%s' % (round(tot / al * 100), '—' if pcr_ is None else '%.2f' % pcr_, n0(e[4]))))
        X['oi'] = dict(k='oi', zh='各到期未平倉', en='Open interest by expiry', hz='選擇權未平倉合計', he='Options open interest, total', hs=dict(v=op.get('total') or (ca + pa), f='btc0'), list=dict(rows=rows),
          dz='每個到期日還沒平倉的買權和賣權（顆），橫條綠色那段是買權、橘紅色那段是賣權，總長是那個到期日的未平倉量，量越大、到期前對價格的牽動越大。量最大的那個到期日，數字會依賣權 ÷ 買權上色：不到 0.7 是綠色（偏押上漲），超過 1 是橘紅色（偏避險）。佔全部不到 1% 的到期日不列。',
          de='Open calls and puts for each expiry (BTC); in each bar the green part is calls and the orange-red part puts; total length is that expiry\'s open interest, and the bigger it is, the more it can pull on price into expiry. For the largest expiry the figure is coloured by put ÷ call: green under 0.7 (leaning to upside bets), orange-red above 1 (leaning to hedges). Expiries under 1% of the total are left out.')
    else:
        na('oi', '各到期未平倉', 'Open interest by expiry', 'deriv.viz.options.expiries', 'Deribit', '這張卡列出每個到期日的買權和賣權未平倉量。', 'This card lists call and put open interest for each expiry.')

    # 選擇權買方權利金差（drawPr）：每日柱子正綠負橘紅；7 日平均是 s4 色的線。大數字的顏色照網站數字卡：7 日平均的正負
    x = d.get('prem')
    if has(x):
        rows = [[r[0], r[1], r[2], r[3]] for r in x['rows'] if r[1]]
        X['prem'] = dict(k='prem', zh='選擇權買方權利金差', en='Options buyer premium: calls − puts', hz='7 日平均，百萬美元', he='7-day average, $M', f='s1', rows=rows, p=1, hero=2,
          ser=[ser(2, zh='每日：買權 − 賣權', en='Daily: calls − puts', t='bar', base=0), ser(3, zh='7 日平均', en='7-day average', col='c5', w=2), ser(3, hide=1, t='sign', base=0)],
          leg=[['up', '買權花得多：錢押在上漲', 'Calls lead: betting on upside', 'box'], ['dn', '賣權花得多：在買下跌保護', 'Puts lead: buying downside protection', 'box']],
          dz='每天主動買進買權付出的權利金，減掉主動買進賣權付出的權利金（百萬美元）：正值是錢押在上漲，負值是在買下跌保護。同一筆大宗或組合單有買有賣時先互抵，再只算價外合約（價格還沒走到的履約價）。沙金色的線是 7 日平均%s。' % (
              ('，最近一天買權 %.1f、賣權 %.1f' % (x['call'], x['put'])) if x.get('call') is not None and x.get('put') is not None else ''),
          de='Premium paid each day by takers buying calls, minus premium paid by takers buying puts ($M): positive means money is betting on upside, negative means it is buying downside protection. Buys and sells inside one block or combo trade are netted first, and only out-of-the-money contracts count. The sand line is the 7-day average%s.' % (
              ('; on the latest day, calls %.1f and puts %.1f' % (x['call'], x['put'])) if x.get('call') is not None and x.get('put') is not None else ''))
    else:
        na('prem', '選擇權買方權利金差', 'Options buyer premium: calls − puts', 'deriv.prem', 'Deribit', '這張圖畫每天主動買進買權和賣權的權利金差，以及 7 日平均。', 'This chart shows the daily gap between premium paid for calls and for puts, with its 7-day average.')

    # 看跌／看漲比、25Δ 風險逆轉：網站只有讀數（dvInterp），歷史才累積幾天，還不能畫圖
    pc = d.get('pcr') or {}; rr = d.get('rr25') or {}
    if pc.get('oi_pcr') is not None or rr.get('rr') is not None:
        rows = []
        if pc.get('oi_pcr') is not None:
            o = pc['oi_pcr']
            rows.append(row('賣權 ÷ 買權（未平倉）', 'Put ÷ call (open interest)', o, f='x2', bar=clip(o * 50), mk=50, col='c5' if o >= 1 else 'ink',
                            nz='賣權比買權多，偏防守' if o >= 1 else '買權明顯比較多' if o <= .6 else '買權比較多，但不極端', ne='More puts than calls: defensive' if o >= 1 else 'Calls clearly dominate' if o <= .6 else 'Calls lead, but not to an extreme'))
        if pc.get('vol_pcr') is not None:
            o = pc['vol_pcr']
            rows.append(row('賣權 ÷ 買權（24 小時成交）', 'Put ÷ call (24h volume)', o, f='x2', bar=clip(o * 50), mk=50, col='c5' if o >= 1 else 'ink', nz='今天成交的賣權比買權多' if o >= 1 else '今天成交的買權比賣權多', ne='More puts than calls traded today' if o >= 1 else 'More calls than puts traded today'))
        if rr.get('rr') is not None:
            o = rr['rr']
            rows.append(row('25Δ 風險逆轉（%s）' % rr.get('expiry', '30d').replace('d', ' 天'), '25Δ risk reversal (%s)' % rr.get('expiry', '30d'), o, f='s2', bar=clip(50 + o * 5), mk=50, col='up' if o > 2 else 'dn' if o < -2 else 'ink',
                            nz=('買權比賣權貴 %.1f 點：選擇權市場偏向押上漲' % o) if o > 2 else ('賣權比買權貴 %.1f 點：市場在買下跌保護' % -o) if o < -2 else '接近 0：押漲和押跌的需求大致平衡',
                            ne=('Calls cost %.1f points more than puts: leaning to upside bets' % o) if o > 2 else ('Puts cost %.1f points more than calls: buying downside protection' % -o) if o < -2 else 'Near 0: demand for upside and downside is balanced'))
            for kz, ke, key in (('25Δ 買權的隱含波動', '25Δ call implied vol', 'call_iv'), ('25Δ 賣權的隱含波動', '25Δ put implied vol', 'put_iv'), ('價平的隱含波動', 'At-the-money implied vol', 'atm_iv')):
                if rr.get(key) is not None: rows.append(row(kz, ke, rr[key], f='p1'))
        hv = pc.get('oi_pcr') if pc.get('oi_pcr') is not None else rr.get('rr')
        X['pcr'] = dict(k='pcr', zh='看跌／看漲比與風險逆轉', en='Put/call ratio and risk reversal', hz='賣權未平倉 ÷ 買權未平倉' if pc.get('oi_pcr') is not None else '25Δ 風險逆轉', he='Put open interest ÷ call open interest' if pc.get('oi_pcr') is not None else '25Δ risk reversal',
          hs=dict(v=hv, f='x2' if pc.get('oi_pcr') is not None else 's2'), list=dict(rows=rows),
          dz='兩個看選擇權市場偏哪一邊的讀數。賣權 ÷ 買權大於 1（直線的位置），代表避險或看空的部位比看漲的多；風險逆轉是同樣距離的買權和賣權誰比較貴，負的是賣權貴、市場在買下跌保護。%s' % (
              ('這兩個數字從 %s 起每天存一筆，目前 %d 筆，累積夠了才畫走勢。' % (ymd(pc['first']), pc.get('n') or 0)) if pc.get('first') and (pc.get('n') or 0) < 60 else ''),
          de='Two readings of which way the options market leans. A put ÷ call ratio above 1 (the tick) means more hedging or bearish positions than bullish ones; the risk reversal compares equally distant calls and puts, and negative means puts cost more, so the market is buying downside protection. %s' % (
              ('Both have been saved daily since %s (%d readings so far); a history chart needs more of them.' % (pc['first'], pc.get('n') or 0)) if pc.get('first') and (pc.get('n') or 0) < 60 else ''))
    else:
        na('pcr', '看跌／看漲比與風險逆轉', 'Put/call ratio and risk reversal', 'deriv.pcr、deriv.rr25', 'Deribit', '這張卡列出賣權 ÷ 買權的比值和 25Δ 風險逆轉。', 'This card lists the put ÷ call ratio and the 25-delta risk reversal.')

    # ══ 情緒 ══
    # 恐懼貪婪指數（drawFng）：線是 s4；≤ 20 的底是 down 色、≥ 80 的底是 up 色
    x = fw.get('fng_hist')
    if has(x):
        lo, hi = x.get('lo', 20), x.get('hi', 80); f30 = x.get('f30') or {}
        zs = near([dict(lo=None, hi=lo, col='dn', zh='極度恐懼（≤ %d）' % lo, en='Extreme fear (≤ %d)' % lo, nz='極度恐懼的門檻', ne='the extreme-fear line'),
                   dict(lo=hi, hi=None, col='up', zh='極度貪婪（≥ %d）' % hi, en='Extreme greed (≥ %d)' % hi, nz='極度貪婪的門檻', ne='the extreme-greed line')], x.get('value'))
        # 2026-12-05 使用者看到外面「恐慌到 2」（CoinMarketCap），網站是 alternative.me 的 9，要求「加第二條線」：兩家算法不同，回測只用有 2018 年起歷史的 alternative.me
        cm_ = x.get('cmc') or {}
        cmz = ('第二條線是 CoinMarketCap 自己算的版本（看前幾大幣、一天內會更新，2023 年 6 月才有），常比 alternative.me 低；兩條都標在收盤那天，下面的回測只用 alternative.me。' if cm_ else '')
        cme = (' The second line is CoinMarketCap\'s own version (built from the top coins, updated during the day, available since June 2023) and often runs lower than alternative.me; both are dated to the close, and the backtests below use alternative.me only.' if cm_ else '')
        X['fng'] = dict(k='fng', zh='恐懼貪婪指數', en='Fear & Greed Index', hz='0 極度恐懼，100 極度貪婪', he='0 = extreme fear, 100 = extreme greed', f='n0', rows=x['rows'], p=1, dom=[0, 100],
          **(dict(src='alternative.me · 2018 起 · CoinMarketCap · {d}', srce='alternative.me · since 2018 · CoinMarketCap · {d}') if cm_ else {}),
          ser=[ser(2, zh='alternative.me（2018 起）', en='alternative.me (since 2018)', col='c5', w=1.3)] + ([ser(3, zh='CoinMarketCap（2023 起）', en='CoinMarketCap (since 2023)', col='c3', w=1.1)] if x.get('cmc') else []), zones=zs,
          refs=[dict(v=50, col='k2'), dict(v=lo, col='dn', zh='極度恐懼 ≤ %d' % lo, en='Extreme fear ≤ %d' % lo), dict(v=hi, col='up', zh='極度貪婪 ≥ %d' % hi, en='Extreme greed ≥ %d' % hi)],
          dz='由波動、成交量、社群熱度、搜尋熱度等合成的情緒分數，0 是極度恐懼、100 是極度貪婪。情緒是反向參考，但不是買賣訊號%s。%s' % (
              ('：過去 %d 次跌到 %d 以下之後的 30 天，只有 %d 次上漲，第一次掉進去不一定是底' % (f30['n'], lo, f30['up'])) if f30.get('n') else '', cmz),
          de='A sentiment score built from volatility, volume, social activity and search trends: 0 is extreme fear, 100 extreme greed. Sentiment is a contrarian reference, not a trading signal%s.%s' % (
              (': of the %d past drops to %d or below, price was higher 30 days later only %d times, so the first dip into fear is not necessarily the low' % (f30['n'], lo, f30['up'])) if f30.get('n') else '', cme))
    else:
        na('fng', '恐懼貪婪指數', 'Fear & Greed Index', 'flows.fng_hist', 'alternative.me', '這張圖畫恐懼貪婪指數的歷史，以及 20 以下、80 以上兩個極端區。', 'This chart shows the history of the Fear & Greed Index with its extreme zones at 20 and 80.')

    # 散戶關注度（drawWiki）：線是 s1、對數刻度；暴增線以上的底是 down 色
    x = fw.get('wiki')
    if has(x):
        sp = x.get('spike', 2.5); nsp = len(x.get('spikes') or [])
        X['wiki'] = dict(k='wiki', zh='散戶關注度：維基百科瀏覽量', en='Retail attention: Wikipedia page views', hz='7 日平均瀏覽量 ÷ 過去一年的中位數', he='7-day average views ÷ past-year median', f='x2', log=1, rows=[[r[0], r[1], r[3]] + r[4:5] for r in x['rows']], p=1, hero=len(D1s(x['rows'], 4)),
          ser=D1s([[r[0], r[1], r[3]] + r[4:5] for r in x['rows']], 3) + [ser(2, zh='7 日平均 ÷ 過去一年中位數', en='7-day avg ÷ past-year median', col='c3', w=1.3)],
          refs=[dict(v=1, col='k2', zh='1 倍：和過去一年差不多', en='1×: in line with the past year'), dict(v=sp, col='dn', zh='暴增 ≥ %g 倍' % sp, en='Spike ≥ %g×' % sp)],
          zones=[dict(lo=sp, hi=None, col='dn', zh='暴增：關注度是平常的 %g 倍以上' % sp, en='Spike: attention at %g× normal or more' % sp, nz='暴增線', ne='the spike line')],
          dz='英文維基百科「Bitcoin」條目每天的瀏覽量，取 7 日平均，再除以自己過去一年的中位數（灰色細線是每天的值除以同一個中位數），看關注度有沒有突然升溫。大量新手湧進來的時候會暴增，頂部和急跌都會出現；它只代表有人在查，不分買賣%s。' % (
              ('。%s 以來到 %g 倍以上只有 %d 次' % (ym(ymd_of(x['rows'][0][0])), sp, nsp)) if nsp else ''),
          de='Daily views of the English Wikipedia "Bitcoin" article as a 7-day average, divided by its own past-year median, to see whether attention is suddenly heating up. It spikes when newcomers pour in, at tops and in crashes alike; it only shows people looking things up, not whether they buy or sell%s.' % (
              ('. It has reached %g× only %d times since %s' % (sp, nsp, ymd_of(x['rows'][0][0])[:7])) if nsp else ''))
        # 2026-12-21 視圖「每天幾次」：絕對瀏覽量（30 日平均）對價格，標出歷次週期低點和低點之後瀏覽量的最低點。
        #   同一個讀數換單位（規則 ㊻），立場不變；舊的 latest.json 沒有第 6 欄或 lows 就不加
        wl = [l for l in (x.get('lows') or []) if l.get('tr')]
        if wl and len(x['rows'][-1]) > 5:
            from say_data import own as _own
            n0_ = lambda v: format(int(round(v)), ','); ymz = lambda d_: d_[:7].replace('-', '/'); sg0 = lambda v: ('%+.0f%%' % v).replace('-', '−'); md0 = lambda d_: '%d/%d' % (int(d_[5:7]), int(d_[8:10]))
            cl = [l for l in wl if not l.get('open') and l['tr']['days'] > 0]; op = next((l for l in wl if l.get('open')), None)
            J = lambda f_, sep='、': sep.join(f_(l) for l in cl); JE = lambda f_: ', '.join(f_(l) for l in cl)
            wr = [[r[0], r[1], r[5], r[2]] for r in x['rows']]   # 底下的灰線用 7 日平均（每天的值尖峰太多，對數刻度上會蓋過主線）
            mk = [dict(d=dn(l['d']), v=l['px'], on='p', col='c4', up=0, zh=('低點（暫定）' if l.get('open') else '底 ' + ymz(l['d'])), en=('Low so far' if l.get('open') else 'Low ' + l['d'][:7])) for l in wl] + \
                 [dict(d=dn(l['tr']['d']), v=l['tr']['v'], col='c3', up=0, zh='%s 最低 %s' % (ymz(l['tr']['d']), n0_(l['tr']['v'])), en='%s low %s' % (l['tr']['d'][:7], n0_(l['tr']['v']))) for l in cl] + \
                 ([dict(d=dn(op['pre']['d']), v=op['pre']['v'], col='c3', up=1, zh='%s 最低 %s' % (ymz(op['pre']['d']), n0_(op['pre']['v'])), en='%s low %s' % (op['pre']['d'][:7], n0_(op['pre']['v'])))] if op and op['pre']['days'] < 0 else [])
            its = [('現在', 'Now', '%s 次' % n0_(x['v30']), n0_(x['v30']), 'neu',
                    '%s 的 30 日平均每天 %s 次；7 日平均 %s 次，在 %s 以來第 %d 百分位。最高是 %s 的 %s 次（7 日平均），是現在的 %d 倍。' % (md0(x['date']), n0_(x['v30']), n0_(x['v7']), ym(ymd_of(x['rows'][0][0])), round(x['pct']), ymz(x['peak']['date']), n0_(x['peak']['v7']), round(x['peak']['v7'] / x['v7'])),
                    'The 30-day average on %s is %s views a day; the 7-day average is %s, the %s percentile since %s. The peak was %s in %s (7-day average), %d times today.' % (x['date'], n0_(x['v30']), n0_(x['v7']), '%d%s' % (round(x['pct']), 'th'), ymd_of(x['rows'][0][0])[:7], n0_(x['peak']['v7']), x['peak']['date'][:7], round(x['peak']['v7'] / x['v7'])))]
            if cl:
                y1 = [l for l in cl if l.get('y1')]; bk = [l for l in cl if l.get('back')]
                its.append(('價格見底那天', 'On the day of the price low', '不是最低', 'Not the low', 'neu',
                    '%s 價格見底那天，30 日平均是 %s 次，都不是最低：急跌本身會把人引來查。最低出現在 %s 天之後（%s），那時價格已經比低點高 %s。' % (
                        J(lambda l: ymz(l['d'])), J(lambda l: n0_(l['v'])), J(lambda l: '%d' % l['tr']['days']), J(lambda l: '%s 的 %s 次' % (ymz(l['tr']['d']), n0_(l['tr']['v']))), J(lambda l: '%d%%' % round(l['tr']['px']))),
                    'On the days price bottomed (%s) the 30-day average was %s, not the low: a crash itself draws people in. Views bottomed %s days later (%s), by when price was %s above its low.' % (
                        JE(lambda l: l['d'][:7]), JE(lambda l: n0_(l['v'])), JE(lambda l: '%d' % l['tr']['days']), JE(lambda l: '%s in %s' % (n0_(l['tr']['v']), l['tr']['d'][:7])), JE(lambda l: '%d%%' % round(l['tr']['px'])))))
                if y1 and bk:
                    its.append(('誰先回來', 'Which came back first', '價格', 'Price', 'neu',
                        '低點一年後價格 %s，瀏覽量 %s。瀏覽量回到低點那天的水準花了 %s 天，那時價格是低點的 %s 倍。關注度跟在價格後面，不能拿來提前看；只有 %d 輪可以比。' % (
                            '、'.join(sg0(l['y1']['px']) for l in y1), '、'.join(sg0(l['y1']['v']) for l in y1), '、'.join('%d' % l['back']['days'] for l in bk), '、'.join('%.1f' % (1 + l['back']['px'] / 100) for l in bk), len(cl)),
                        'A year after the low price was %s and views %s. Views took %s days to get back to their level on the day of the low, by when price was %s times the low. Attention trails price and gives no early read; only %d cycles to compare.' % (
                            ', '.join(sg0(l['y1']['px']) for l in y1), ', '.join(sg0(l['y1']['v']) for l in y1), ', '.join('%d' % l['back']['days'] for l in bk), ', '.join('%.1f' % (1 + l['back']['px'] / 100) for l in bk), len(cl))))
            if op:
                seq = [l['tr']['v'] for l in cl] + [op['pre']['v']]; dec = all(a_ > b_ for a_, b_ in zip(seq, seq[1:]))
                its.append(('這一輪', 'This cycle', '%s 次' % n0_(op['pre']['v']), n0_(op['pre']['v']), 'neu',
                    '這一輪到目前最低是 %s 的 %s 次，比 %s 的價格低點早 %d 天，那時價格還比低點高 %d%%；價格低點那天是 %s 次。%s' % (
                        ymz(op['pre']['d']), n0_(op['pre']['v']), md0(op['d']), -op['pre']['days'], round(op['pre']['px']), n0_(op['v']),
                        ('歷次最低一次比一次低（%s），絕對量不能跨輪直接比，也分不出是沒人在乎還是大家不再查維基百科；要看有沒有突然升溫，用「相對過去一年」那個畫面。' % ' → '.join(n0_(v_) for v_ in seq)) if dec else '要看有沒有突然升溫，用「相對過去一年」那個畫面。'),
                    'The low so far this cycle is %s in %s, %d days before the price low of %s, when price was still %d%% above that low; on the day of the price low it was %s.%s' % (
                        n0_(op['pre']['v']), op['pre']['d'][:7], -op['pre']['days'], op['d'], round(op['pre']['px']), n0_(op['v']),
                        (' Each low has been lower than the last (%s), so absolute levels do not compare across cycles, and the chart cannot tell indifference from people simply not using Wikipedia; for sudden surges use the "vs past year" view.' % ' → '.join(n0_(v_) for v_ in seq)) if dec else '')))
            X['wiki']['modes'] = [dict(mz='相對過去一年', me='vs past year'),
                dict(mz='每天幾次', me='Daily views', hz='30 日平均，每天瀏覽幾次', he='30-day average, views a day', f='n0', rows=wr, hero=len(D1s(wr, 3)), refs=[], zones=[], marks=mk,
                     ser=D1s(wr, 3, zh='7 日平均', en='7-day average') + [ser(2, zh='30 日平均', en='30-day average', col='c3', w=1.3)],
                     leg=[['c4', '價格的週期低點', 'Cycle lows in price', 'ring'], ['c3', '低點之後瀏覽量的最低點（30 日平均）', 'Where views bottomed after each low (30-day average)', 'ring']],
                     dz='這是什麼：英文維基百科「Bitcoin」條目每天被看幾次，取 30 日平均（灰色細線是 7 日平均），對數刻度；上面是價格。怎麼看這張圖：價格上的圓圈是歷次週期低點，瀏覽量線上的圓圈是那個低點之後瀏覽量最低的一天。兩個圓圈隔很遠：價格先見底、先漲，瀏覽量還繼續掉，要等價格漲了好幾倍人才回來。要保留的地方：只有兩輪走完可以比；每一輪的最低都比上一輪低，絕對量不能跨輪比；它只代表有人在查，不分買賣。只作讀值。',
                     de='What it is: how many times a day the English Wikipedia "Bitcoin" article is viewed, as a 30-day average (the thin grey line is the 7-day average), on a log scale, with price above. How to read it: rings on price mark cycle lows; rings on the views line mark where views bottomed after that low. The two sit far apart: price bottoms and rises first while views keep falling, and people only return after price has multiplied. Caveats: only two completed cycles; each low in views is lower than the last, so absolute levels do not compare across cycles; it only shows people looking things up, not buying or selling. A reading only.',
                     say=_own(its))]
    else:
        na('wiki', '散戶關注度：維基百科瀏覽量', 'Retail attention: Wikipedia page views', 'flows.wiki', 'Wikimedia', '這張圖畫維基百科「Bitcoin」條目的 7 日平均瀏覽量，除以過去一年的中位數。', 'This chart shows the 7-day average views of the Wikipedia "Bitcoin" article divided by its past-year median.')

    # ══ 2026-11-12 新圖（舊版沒有）：槓桿在 ETH 還是 BTC ══
    from say_data import own
    mi_ = lambda s_: s_.replace('-', '−'); ymd_ = lambda s_: s_.replace('-', '/')
    x = d.get('oi_eth')
    if has(x):   # 顏色：一條線 c4（冷色），下面淡出的面積
        c30 = x['chg30']; verdict = ('ETH 這邊的槓桿相對在退。', 'Leverage is retreating from ETH relative to BTC.') if c30 <= -2 else ('新開的槓桿比較多押在 ETH。', 'New leverage is leaning towards ETH.') if c30 >= 2 else ('兩邊差不多，沒有明顯移動。', 'No clear rotation either way.')
        X['oieth'] = dict(k='oieth', zh='槓桿在 ETH 還是 BTC', en='Leverage: ETH or BTC', hz='ETH 佔 BTC＋ETH 永續未平倉', he='ETH share of BTC + ETH perpetual open interest', f='p1', rows=x['rows'], p=1,
          ser=[ser(2, zh='ETH 佔比', en='ETH share', col='c4', w=1.8), ser(3, zh='BTC 未平倉（十億美元）', en='BTC open interest ($B)', hide=1, f='n1'), ser(4, zh='ETH 未平倉（十億美元）', en='ETH open interest ($B)', hide=1, f='n1')],
          say=own([('現在', 'Now', '%.1f%%' % x['share'], '%.1f%%' % x['share'], 'neu',
                    'ETH 永續未平倉 %.1f 億美元、BTC %.1f 億美元，ETH 佔兩者合計的 %.1f%%，%s 以來比 %d%% 的日子高。30 天%s %.1f 個百分點：ETH 未平倉 %s%%、BTC %s%%。%s' % (x['eth_usd_b'] * 10, x['btc_usd_b'] * 10, x['share'], ym(x['since']), x['pct'], '上升' if c30 >= 0 else '下降', abs(c30), sg(x['eth30']), sg(x['btc30']), verdict[0]),
                    'ETH perpetual open interest is $%.1fB against $%.1fB for BTC, so ETH is %.1f%% of the two combined, higher than on %d%% of days since %s. Over 30 days the share %s %.1f points: ETH open interest %s%%, BTC %s%%. %s' % (x['eth_usd_b'], x['btc_usd_b'], x['share'], x['pct'], x['since'][:7], 'rose' if c30 >= 0 else 'fell', abs(c30), sg(x['eth30']), sg(x['btc30']), verdict[1])),
                   ('區間', 'Range', '%.1f%%–%.1f%%' % (x['lo']['share'], x['hi']['share']), '%.1f%%–%.1f%%' % (x['lo']['share'], x['hi']['share']), 'neu',
                    '%s 以來最高 %.1f%%（%s），最低 %.1f%%（%s）。' % (ym(x['since']), x['hi']['share'], ymd_(x['hi']['date']), x['lo']['share'], ymd_(x['lo']['date'])),
                    'Since %s the high is %.1f%% (%s) and the low %.1f%% (%s).' % (x['since'][:7], x['hi']['share'], x['hi']['date'], x['lo']['share'], x['lo']['date']))],
                  'ETH 佔 %.1f%%，30 天%s %.1f 個百分點' % (x['share'], '升' if c30 >= 0 else '降', abs(c30)), 'ETH is %.1f%% of the two, %s %.1f points in 30 days' % (x['share'], 'up' if c30 >= 0 else 'down', abs(c30))),
          dz='同樣 %d 家交易所、同樣那幾個永續合約，ETH 的未平倉除以 BTC 加 ETH 的未平倉（都換成美元）。比例上升代表新開的槓桿比較多押在 ETH，通常是市場願意冒更多風險；下降代表 ETH 這邊的槓桿相對在退。要注意價格本身會改變比例：ETH 漲得比 BTC 多，就算沒有人加倉，比例也會上升。合約陸續上線，資料從 %s 開始。只作讀值。' % (len(x.get('exch') or []), ym(x['since'])),
          de='Across the same %d venues and the same set of perpetual contracts: ETH open interest divided by BTC plus ETH open interest, all in dollars. A rising share means new leverage is leaning towards ETH, which usually goes with more appetite for risk; a falling share means leverage is retreating from ETH relative to BTC. Price alone moves the share: if ETH rises more than BTC the share goes up even with no new positions. Contracts were listed over time; data starts in %s. A reading only.' % (len(x.get('exch') or []), x['since'][:7]))
    else:
        na('oieth', '槓桿在 ETH 還是 BTC', 'Leverage: ETH or BTC', 'deriv.oi_eth', 'Coinalyze', '這張圖畫 ETH 佔 BTC＋ETH 永續未平倉的比例。', 'This chart shows ETH as a share of BTC plus ETH perpetual open interest.')
    x = d.get('bfx_margin')
    if has(x):   # 顏色：多單一條線 c5（暖色），下面淡出的面積；空單太小不畫，數字在游標讀值裡
        c30, p30 = x['chg30'], x['px30']; u_, d_, b_ = x.get('up10') or {}, x.get('dn10') or {}, x.get('base') or {}
        pat = {(True, False): ('價格跌、多單增加：有人借錢逢低買', 'Price down with longs up: someone is borrowing to buy the dip'), (False, True): ('價格漲、多單減少：之前借錢買的人在獲利了結', 'Price up with longs down: earlier margin buyers are taking profit'),
               (True, True): ('價格漲、多單也增加：借錢追價', 'Price up with longs up: margin buyers are chasing'), (False, False): ('價格跌、多單也減少：在認賠或被迫平倉', 'Price down with longs down: positions are being cut or liquidated')}[(c30 >= 0, p30 >= 0)]
        if abs(c30) < 1: pat = ('多單幾乎沒動：借錢買的部位沒有跟著價格加碼，也沒有撤', 'Longs barely moved: margin buyers have neither added nor pulled back')
        elif abs(c30) < 5:   # 不到 5% 只講方向，不硬套「逢低買」「獲利了結」這類說法（多單 30 天的變動常常超過 10%）
            pat = ('價格%s、多單小幅%s：幅度還小，看不出借錢買的人是在加碼還是在撤' % ('漲' if p30 >= 0 else '跌', '增加' if c30 >= 0 else '減少'),
                   'Price %s with longs slightly %s: too small a move to say whether margin buyers are adding or pulling back' % ('up' if p30 >= 0 else 'down', 'up' if c30 >= 0 else 'down'))
        it = [('現在', 'Now', '%s 顆' % n0(x['long']), '%s BTC' % n0(x['long']), 'neu',
               '多單 %s 顆，30 天 %s%%，同期價格 %s%%。%s。空單只有 %s 顆，所以這裡看的是多單自己的增減，不是多空比。多單現在比 %s 以來 %d%% 的日子高。' % (n0(x['long']), sg(c30), sg(p30), pat[0], n0(x['short']), ym(x['since']), x['pct']),
               'Longs are %s BTC, %s%% over 30 days while price moved %s%%. %s. Shorts are only %s BTC, so this is about the change in longs, not a long/short ratio. Longs are higher than on %d%% of days since %s.' % (n0(x['long']), sg(c30), sg(p30), pat[1], n0(x['short']), x['pct'], x['since'][:7]))]
        if u_.get('n') and d_.get('n') and b_.get('up') is not None:
            flat = abs(u_['up'] - b_['up']) < 8 and abs(d_['up'] - b_['up']) < 8
            it.append(('過去的統計', 'Track record', '%d%% / %d%%' % (u_['up'], d_['up']), '%d%% / %d%%' % (u_['up'], d_['up']), 'neu',
              '多單 30 天增加超過 10%% 的日子有 %d 天，之後 30 天價格較高的佔 %d%%（中位數 %s%%）；減少超過 10%% 的有 %d 天，佔 %d%%（%s%%）；隨便一天是 %d%%（%s%%）。' % (u_['n'], u_['up'], sg(u_['med']), d_['n'], d_['up'], sg(d_['med']), b_['up'], sg(b_['med']))
                + ('和隨便一天差不多，不能當訊號。' if flat else '有差別，但這些日子是連在一起的幾段行情，實際上只有少數幾次，不能當訊號。') + '只作讀值。',
              'Longs rose more than 10%% in 30 days on %d days; price was higher 30 days later on %d%% of them (median %s%%). They fell more than 10%% on %d days: %d%% (%s%%). Any day: %d%% (%s%%). ' % (u_['n'], u_['up'], sg(u_['med']), d_['n'], d_['up'], sg(d_['med']), b_['up'], sg(b_['med']))
                + ('About the same as any day, so not a signal. ' if flat else 'There is a difference, but those days cluster into a handful of episodes, so not a signal. ') + 'A reading only.'))
        X['bfx'] = dict(k='bfx', zh='Bitfinex 保證金多單', en='Bitfinex margin longs', pr=dict(ud=['逢低加多單', 'Longs added into the dip', '價格跌、Bitfinex 借錢買 BTC 的部位反而增加：這裡的大戶習慣逢低加碼。但這張卡的回測裡，多單增減之後的漲跌和任一天差不多，只說明有人在接，不代表接對。', 'Price fell while margin longs on Bitfinex rose: the big accounts there tend to add into dips. In this card’s backtest, though, what followed was much like any other day; it shows someone is buying, not that they are right.'], du=['逢高減多單', 'Longs cut on the rise', '價格漲、保證金多單反而減少：逢高獲利了結。同樣，過去這和之後的漲跌關係不大。', 'Price rose while margin longs fell: profits taken into strength. As above, this has said little about what came next.']), hz='借錢買 BTC 的部位', he='BTC bought on margin', f='btc0', rows=x['rows'], p=1, src='Bitfinex · %s' % x['date'][5:].replace('-', '/'), srce='Bitfinex · %s' % x['date'][5:].replace('-', '/'),
          ser=[ser(2, zh='多單', en='Longs', col='c5', w=1.8), ser(3, zh='空單', en='Shorts', hide=1), ser(4, zh='多單 30 日增減', en='Longs, 30-day change', hide=1, f='pct1')],
          say=own(it, '多單 30 天 %s%%，價格 %s%%' % (sg(c30), sg(p30)), 'Longs %s%% in 30 days, price %s%%' % (sg(c30), sg(p30))),
          dz='Bitfinex 上借美元買 BTC 的保證金多單總量（顆），每天取 UTC 最後一筆。這家交易所的保證金多單長期由少數大戶持有，常被拿來看「大戶有沒有借錢買」：價格跌的時候多單增加，是有人逢低加碼；價格漲的時候多單減少，是在獲利了結。空單一直很小，不看多空比。只有一家交易所，而且多單增減也可能是在做套利或避險的另一隻腳，所以只作讀值。資料從 %s 開始。' % ym(x['since']),
          de='Total margin longs in BTC/USD on Bitfinex (BTC bought with borrowed dollars), taken as the last reading of each UTC day. These longs have long been held by a small number of large accounts, so they are watched for whether big players are borrowing to buy: longs rising while price falls means dip buying; longs falling while price rises means profit-taking. Shorts are always small, so the long/short ratio is not used. One exchange only, and a change in longs can be one leg of an arbitrage or hedge, so a reading only. Data starts in %s.' % x['since'][:7])
    else:
        na('bfx', 'Bitfinex 保證金多單', 'Bitfinex margin longs', 'deriv.bfx_margin', 'Bitfinex', '這張圖畫 Bitfinex 上借錢買 BTC 的保證金多單總量。', 'This chart shows total BTC margin longs on Bitfinex.')
    grp = lambda zh, en, sz, se, keys: dict(zh=zh, en=en, sz=sz, se=se, charts=[X[k_] for k_ in keys if k_ in X])
    # ── Hyperliquid 大戶部位（deriv.hl_whales；2026-11-14 使用者要求）：每天一筆的合計，歷史從 2026-11-04 起，Hyperliquid 查不到更早的 ──
    hw = d.get('hl_whales') or {}; hh = [r for r in hw.get('hist') or [] if r[2] is not None and r[3] is not None]
    if len(hh) >= 2:
        z = hh[-1]; a0 = hh[0]; net = z[2] - z[3]; md_ = lambda s_: s_[5:].replace('-', '/'); cm = lambda v: format(int(abs(v)), ','); days_ = dn(z[0]) - dn(a0[0])
        rows = [[dn(r[0]), r[1], r[2] - r[3], r[2], r[3]] for r in hh]; top_ = hw.get('scanned') or 2000; fl_ = hw.get('floor_usd_m')
        fz = '（淨值約 %s 萬美元以上）' % format(int(round(fl_ * 100)), ',') if fl_ else ''; fe = ' (about $%.1fM in equity and up)' % fl_ if fl_ else ''
        NST = [['淨多', 'Net long'], ['淨空', 'Net short']]
        rp_ = [r for r in hh if len(r) >= 10 and r[6] is not None and r[7] is not None]; pz_ = rp_[-1] if rp_ and rp_[-1][0] == z[0] else None   # 2026-11-18 起：歷來賺錢的帳戶
        from say_data import own   # 2026-11-15 新版自己的圖，直接寫讀值
        y_ = hh[-2]; dn_ = net - (y_[2] - y_[3]); dl_, ds_ = z[2] - y_[2], z[3] - y_[3]; d0_ = net - (a0[2] - a0[3])
        sgc = lambda v: ('+' if v >= 0 else '−') + cm(v); side = lambda v, en=False: (('Net long ' if v > 0 else 'Net short ') if en else ('淨多 ' if v > 0 else '淨空 ')) + cm(v)
        hsay = own([
            ('淨部位', 'Net', side(net) + ' 顆', side(net, True) + ' BTC', 'neu',
             '多單 %s 顆（%d 個帳戶）、空單 %s 顆（%d 個帳戶）。大帳戶裡有做市和對沖的，長期淨空是常態，看變化不看水位。' % (cm(z[2]), z[4], cm(z[3]), z[5]),
             'Longs %s BTC (%d accounts), shorts %s BTC (%d accounts). Big accounts include market makers and hedgers, so a standing net short is normal: read the change, not the level.' % (cm(z[2]), z[4], cm(z[3]), z[5])),
            ('比前一天', 'Versus the day before', sgc(dn_) + ' 顆', sgc(dn_) + ' BTC', 'neu',
             '和 %s 比，多單%s %s 顆、空單%s %s 顆。' % (md_(y_[0]), '增加' if dl_ >= 0 else '減少', cm(dl_), '增加' if ds_ >= 0 else '減少', cm(ds_)),
             'Since %s, longs %s %s BTC and shorts %s %s BTC.' % (y_[0], 'rose' if dl_ >= 0 else 'fell', cm(dl_), 'rose' if ds_ >= 0 else 'fell', cm(ds_))),
            ('從 %s 起' % md_(a0[0]), 'Since %s' % a0[0], sgc(d0_) + ' 顆', sgc(d0_) + ' BTC', 'neu',
             '歷史從 %s 開始，只有 %d 天；淨部位這段期間變化 %s 顆。' % (md_(a0[0]), days_ + 1, sgc(d0_)), 'History starts %s and covers %d days; the net position changed by %s BTC over that span.' % (a0[0], days_ + 1, sgc(d0_)))]
          + ([('賺錢的帳戶', 'Profitable accounts', side(pz_[6] - pz_[7]) + ' 顆', side(pz_[6] - pz_[7], True) + ' BTC', 'neu',
               '其中歷來賺錢的帳戶（排行榜累計損益為正）：多單 %s 顆（%d 個帳戶）、空單 %s 顆（%d 個帳戶）。%s 起才記，「聰明錢」換個定義數字就差很多，只作讀值。' % (cm(pz_[6]), pz_[8] or 0, cm(pz_[7]), pz_[9] or 0, md_(rp_[0][0])),
               'Of these, accounts with a positive all-time profit on the leaderboard: longs %s BTC (%d accounts), shorts %s BTC (%d accounts). Recorded since %s; "smart money" numbers swing a lot with the definition, so a reading only.' % (cm(pz_[6]), pz_[8] or 0, cm(pz_[7]), pz_[9] or 0, rp_[0][0]))] if pz_ else []),
          '%s 顆，比前一天%s %s 顆' % (side(net), '多' if dn_ >= 0 else '少', cm(dn_)), '%s BTC, %s %s BTC from the day before' % (side(net, True), 'up' if dn_ >= 0 else 'down', cm(dn_)))
        X['hlw'] = dict(k='hlw', zh='Hyperliquid 大戶部位', en='Hyperliquid big accounts', rng=0, say=hsay, src='Hyperliquid · %s' % md_(z[0]), srce='Hyperliquid · %s' % md_(z[0]),
          modes=[dict(mz='淨部位', me='Net', hz='多單減空單', he='Longs minus shorts', f='sbtc', rows=rows, p=1, npc=1, ser=[ser(2, zh='淨部位', en='Net position', t='split', base=0, st=NST, w=1.8)], refs=[dict(v=0, col='k2', solid=1, zh='0：多空一樣多', en='0: longs equal shorts')]),   # 只畫線不填色：長期淨空，填色會變成一整塊紅
                 dict(mz='多單和空單', me='Longs and shorts', hz='多單合計', he='Total longs', f='cbtc', rows=rows, p=1, npc=1, hero=1, ser=[ser(4, zh='空單', en='Shorts', col='dn', w=1.8), ser(3, zh='多單', en='Longs', col='up', w=1.8)])]
                + ([dict(mz='賺錢的帳戶', me='Profitable accounts', hz='歷來賺錢的帳戶：多單減空單', he='Accounts with all-time profit: longs minus shorts', f='sbtc', p=1, npc=1,
                         rows=[[dn(r[0]), r[1], r[6] - r[7], r[2] - r[3]] for r in rp_],
                         ser=[ser(2, zh='賺錢的帳戶', en='Profitable accounts', t='split', base=0, st=NST, w=1.8), ser(3, zh='全部大帳戶', en='All big accounts', col='k2', w=1.2, dash='4 3')],
                         refs=[dict(v=0, col='k2', solid=1, zh='0：多空一樣多', en='0: longs equal shorts')])] if len(rp_) >= 2 else []),
          dz='Hyperliquid 帳戶淨值前 %s 名%s的 BTC 永續部位，每天收盤後掃一次、只記合計。%s：多單 %s 顆（%d 個帳戶）、空單 %s 顆（%d 個帳戶）。這些是實際部位，不是推算。大帳戶裡有做市和對沖的（現貨買、永續空），長期偏空是常態，所以看的是變化，不是水位。歷史從 %s 開始、目前只有 %d 天，Hyperliquid 查不到更早的部位；別家用不同方式定義「鯨魚」，數字不會一樣。「賺錢的帳戶」是其中排行榜累計損益為正的帳戶，2026/11/18 起才記：那天試算，全部淨空 1,756 顆、賺錢的帳戶淨空 5,418 顆、排除像做市的高週轉帳戶只淨空 318 顆，「聰明錢」的數字很看怎麼定義。只有這一家交易所，只作讀值。'
             % (format(top_, ','), fz, md_(z[0]), cm(z[2]), z[4], cm(z[3]), z[5], a0[0].replace('-', '/'), days_ + 1),
          de='BTC perpetual positions of the top %s Hyperliquid accounts by equity%s, scanned once after each daily close and stored as totals only. %s: longs %s BTC (%d accounts), shorts %s BTC (%d accounts). These are actual positions, not estimates. Big accounts include market makers and hedgers (long spot, short perps), so a standing net short is normal: read the change, not the level. History starts %s and covers only %d days so far, because Hyperliquid does not expose past positions; other providers define "whales" differently, so their numbers will not match. "Profitable accounts" are those with a positive all-time profit on the leaderboard, recorded since 2026-11-18: on that day all accounts were net short 1,756 BTC, profitable ones 5,418 BTC, and excluding high-turnover, market-maker-like accounts only 318 BTC, so "smart money" figures depend heavily on the definition. One exchange only. A reading only.'
             % (format(top_, ','), fe, z[0], cm(z[2]), z[4], cm(z[3]), z[5], a0[0], days_ + 1))
    else:
        na('hlw', 'Hyperliquid 大戶部位', 'Hyperliquid big accounts', 'deriv.hl_whales', 'Hyperliquid', '這張圖畫 Hyperliquid 帳戶淨值前 2,000 名的 BTC 永續多單、空單和淨部位。', 'This chart shows BTC perpetual longs, shorts and the net position of the top 2,000 Hyperliquid accounts by equity.')
    _ln = (L.get('flows') or {}).get('loan')   # 2026-12-25 cards1225.py：借貸的槓桿，期貨那幾張看不到
    if has(_ln):
        import cards1225; X['loan'] = cards1225.loan(_ln, dn)
    else: na('loan', '拿 BTC 抵押借錢的人，離強平多遠', 'Borrowers against BTC: how far from liquidation?', 'flows.loan', 'DefiLlama', '這張圖畫鏈上用 BTC 抵押借錢的平均借款成數。', 'This chart shows the average loan-to-value of on-chain loans against BTC.')
    return [grp('槓桿', 'Leverage', '做多的槓桿擠不擠，最近是誰在被清算', 'How crowded leveraged longs are, and who has been getting liquidated', ['fh', 'basis', 'basis3m', 'oih', 'oiq', 'oieth', 'lsa', 'bfx', 'hlw', 'lqv', 'loan']),
            grp('波動', 'Volatility', '選擇權市場預期接下來會動多大', 'How big a move the options market is pricing', ['vol', 'ivt', 'orng']),
            grp('選擇權', 'Options', '未平倉堆在哪個到期日，錢押在哪一邊', 'Which expiries hold the open interest, and which side money is paying for', ['oi', 'prem', 'pcr']),
            grp('情緒', 'Sentiment', '大家是害怕還是貪心，新手有沒有湧進來', 'Whether the crowd is fearful or greedy, and whether newcomers are pouring in', ['fng', 'wiki'])]


def ordinal(n):
    return '%d%s' % (n, 'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th'))


def ymd_of(day):
    import datetime as dt
    return (dt.date(1970, 1, 1) + dt.timedelta(int(day))).isoformat()
