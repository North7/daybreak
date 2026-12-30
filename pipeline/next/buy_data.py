# -*- coding: utf-8 -*-
"""「買盤：誰在買、錢從哪裡來」這一頁的資料：六組。site_data.py 會 import。
顏色照現有網站 assets/app.js 每張圖自己的 draw 函式：s1→c3、s2→ac、s3→c4、s4／warn→c5、up→up、down→dn、ink-2→ink、ink-3→k2。
每張圖旁邊的註解寫的是顏色取自哪一個函式。缺資料的圖改放「沒有資料」的卡片，不整張拿掉。
為了控制頁面大小，很長的歷史在三年以前的部分抽稀（見 thin），近三年每一筆都留。"""
import datetime as dt
from daily1 import D1, D1s

EP = dt.date(1970, 1, 1)


def build(L, N, E, dn, X):
    f = L.get('flows') or {}; o = L.get('onchain') or {}; dv = L.get('deriv') or {}; cy = L.get('cycle') or {}
    ser = lambda c, **k: dict(c=c, **k)
    row = lambda zh, en, v, **k: dict(zh=zh, en=en, v=v, **k)
    R = lambda v, d=2: None if v is None else round(v, d)
    day = lambda n: EP + dt.timedelta(int(n))
    ymd = lambda s: s.replace('-', '/')                               # '2026-11-08' → '2026/11/08'
    ym = lambda n: day(n).strftime('%Y/%m')                           # 日數 → '2026/11'
    md = lambda s: '%d/%d' % (int(s[5:7]), int(s[8:10]))              # '2026-11-08' → '11/8'
    mi = lambda s: s.replace('-', '−')
    pc = lambda v, d=0: mi('%+.*f%%' % (d, v))                        # +12%、−3%
    sn = lambda v: ('+' if v > 0 else '−' if v < 0 else '') + format(abs(int(round(v))), ',')   # +26,522
    usdm = lambda v: ('+' if v >= 0 else '−') + '$' + (('%.2fB' % (abs(v) / 1000)) if abs(v) >= 1000 else ('%.0fM' % abs(v)))
    # 2026-12-20 產品檢視：說明裡的欄位名（flows.crd 這種）是給我們自己找問題用的，讀者看到的那句拿掉、另存在 na.f
    _nf = lambda t: __import__('re').sub(r'\s*[（(]\s*[a-z][a-z0-9_]*(?:\.[a-z0-9_]+)+(?:[、,]\s*[a-z][a-z0-9_]*(?:\.[a-z0-9_]+)+)*\s*[）)]', '', t)
    NA = lambda k, zh, en, sz, se: dict(k=k, zh=zh, en=en, na=dict(zh='今天沒有資料：%s沒有取得，來源恢復後會自動補上。' % _nf(sz), en='No data today: %s is missing. It fills in once the source is back.' % _nf(se), f=sz))
    has = lambda x, key='rows', n=2: bool(x) and isinstance(x.get(key), list) and len(x[key]) >= n

    def thin(rows, col, step=3, keep=1100):   # 控制頁面大小：近 3 年（預設範圍）每一筆都留；更早的每 step 筆留一筆，留 col 那一欄絕對值最大的，極值不會被抽掉
        cut = rows[-1][0] - keep; old = [r for r in rows if r[0] < cut]
        return [max(old[i:i + step], key=lambda r: abs(r[col] or 0)) for i in range(0, len(old), step)] + [r for r in rows if r[0] >= cut]

    def ma7(vals):   # 7 日平均（前 6 筆為 None），照現有網站 ma7r
        return [None if i < 6 else sum(vals[i - 6:i + 1]) / 7 for i in range(len(vals))]

    def runmarks(rows, i, min_run, min_abs, lab):   # 照現有網站 oxRunMarks：每段同號期間（至少 min_run 天）標出最大值；最後一段不標
        out = []; st = 0; n = len(rows)
        for j in range(1, n + 1):
            if j < n and (rows[j][i] >= 0) == (rows[st][i] >= 0): continue
            if j < n and rows[j - 1][0] - rows[st][0] >= min_run:
                ex = max(rows[st:j], key=lambda r: abs(r[i]))
                if abs(ex[i]) >= min_abs: out.append(dict(d=ex[0], v=ex[i], col='up' if ex[i] >= 0 else 'dn', up=1 if ex[i] >= 0 else 0, zh=lab(ex), en=lab(ex)))
            st = j
        return out

    # ════ 1. 機構 ════
    def c_etf():   # 顏色：V.flows.after 裡 #c-etf 的 barChart（正綠、負紅；暫定或部分回報的那天淡掉→灰；最近連續同方向的一段和之前最大的一天用全色）
        e = f.get('etf')
        if not e: return NA('etf', '現貨 ETF 每日淨流量', 'Spot ETF daily net flow', 'ETF 每日淨流量（flows.etf）', 'the daily ETF flow feed (flows.etf)')
        rows = []; run = 0; prev = None
        for r in e:
            up = r['musd'] >= 0; run = r['musd'] + (run if prev == up else 0); prev = up
            rows.append([dn(r['d']), r['musd'], 1 if r.get('partial') else 0, round(run, 1), 0])
        n = len(e); k = n - 1; sg = e[-1]['musd'] >= 0
        while k > 0 and (e[k - 1]['musd'] >= 0) == sg: k -= 1
        days = n - k; part = any(r.get('partial') for r in e[k:]); col = 'up' if sg else 'dn'
        ex = max(range(k), key=lambda i: abs(e[i]['musd'])) if k > 0 else None
        for i_, r_ in enumerate(rows): r_[4] = .45 if r_[2] else 0 if (i_ >= k or i_ == ex) else .3
        runv = sum(r['musd'] for r in e[k:]); tipv = (min if not sg else max)(r['musd'] for r in e[k:])
        hz = ('連續 %d 個交易日淨%s的合計' % (days, '流入' if sg else '流出')) if days > 1 else '最新一個交易日的淨流量'
        he = ('Net %s for %d sessions running, total' % ('inflow' if sg else 'outflow', days)) if days > 1 else 'Latest session, net flow'
        if part: hz += '（最新一天是暫定值）'; he += ' (latest day provisional)'
        return dict(k='etf', zh='現貨 ETF 每日淨流量', en='Spot ETF daily net flow', hz=hz, he=he, f='usdM', rows=rows, hero=1,
          ser=[ser(1, zh='每日淨流量', en='Daily net flow', t='bar', dim=4), ser(3, hide=1, t='bar', f='usdM')], refs=[dict(v=0, col='k2', solid=1)],
          marks=([dict(d=rows[ex][0], v=e[ex]['musd'], col='up' if e[ex]['musd'] >= 0 else 'dn', up=1 if e[ex]['musd'] >= 0 else 0, zh=md(e[ex]['d']) + ' ' + usdm(e[ex]['musd']) + ('，這段期間最大的單日流入' if e[ex]['musd'] >= 0 else '，這段期間最大的單日流出'), en=md(e[ex]['d']) + ' ' + usdm(e[ex]['musd']) + (', largest daily inflow in the window' if e[ex]['musd'] >= 0 else ', largest daily outflow in the window'))] if ex is not None else []) +
                ([dict(d=rows[-1][0], v=tipv, col=col, up=1 if sg else 0, zh='近 %d 天連續%s %s%s' % (days, '流入' if sg else '流出', usdm(runv), '（含暫定）' if part else ''), en='%d days of %s, %s%s' % (days, 'inflow' if sg else 'outflow', usdm(runv), ' (incl. provisional)' if part else ''))] if days > 1 else []),
          leg=[[col, '全色：最近連續同方向的一段，和之前最大的單日；其餘的日子調淡，暫定值也較淡', 'Full colour: the latest same-direction run and the largest earlier day; other days are dimmed, as is a provisional value', 'box']],
          dz='美國現貨 ETF 每個交易日淨流入或流出的金額（百萬美元）。全色的柱子是最近這段連續同方向的日子，和在這之前金額最大的一天，兩處都有文字標出金額；其餘的日子調淡。最新一天如果是暫定值，顏色也會比較淡。要保留的地方：流入不一定都是新買盤。實物申購是直接拿比特幣換 ETF 份額，帳上一樣記成流入，可能只是舊幣換個地方放；發行商沒有每天公布哪些是實物申購。',
          de='Net money into or out of US spot ETFs each trading day ($M). Full-colour bars are the latest run of same-direction days and the largest day before it, both labelled with their amounts; other days are dimmed. A provisional latest day is drawn lighter too. Caveat: inflow is not always new buying. In-kind creations swap bitcoin directly for ETF shares and still count as inflow, so they may just be existing coins changing wrappers; issuers do not report daily which creations were in kind.')

    def c_mnav():   # 2026-12-13 Strategy 的 mNAV（pipeline/mstr_nav.py；chart-ideas.md 第 9、17 則）。顏色：basic c5、官方 c3、1 倍線 k2；低於 1 的期間 dn 底色
        from say_data import own
        x = f.get('mnav')
        if not has(x, 'rows', 500): return NA('mnav', 'Strategy 的 mNAV', 'Strategy\'s mNAV', 'Strategy 的股價和持幣資料（flows.mnav）', 'Strategy\'s share price and holdings (flows.mnav)')
        rn = x['runs']; prv = max((r for r in rn if r is not x.get('run') and r['a'] < (x['run'] or {}).get('a', '9999')), key=lambda r: r['days'], default=None)
        fmt = lambda v: '%.2f 倍' % v; fme = lambda v: '%.2fx' % v
        if x['below'] and x['run']:
            now_z = 'basic mNAV %.2f（%s）：股市只用持幣價值的 %d%% 在估它，從 %s 起連續 %d 天低於 1 倍%s。' % (x['b'], md(x['date']), round(x['b'] * 100), ymd(x['run']['a']), x['run']['days'], ('，比 %s 那段的 %d 天長' % (ymd(prv['a'])[:7], prv['days'])) if prv and x['run']['days'] > prv['days'] else '')
            now_e = 'Basic mNAV is %.2f (%s): the market values the company at %d%% of its bitcoin, below 1x for %d days in a row since %s%s.' % (x['b'], x['date'], round(x['b'] * 100), x['run']['days'], x['run']['a'], (', longer than the %d days from %s' % (prv['days'], prv['a'][:7])) if prv and x['run']['days'] > prv['days'] else '')
        else:
            now_z = 'basic mNAV %.2f（%s）：股市用持幣價值的 %.2f 倍在估它。' % (x['b'], md(x['date']), x['b']); now_e = 'Basic mNAV is %.2f (%s): the market values the company at %.2f times its bitcoin.' % (x['b'], x['date'], x['b'])
        items = [('basic', 'Basic', fmt(x['b']), fme(x['b']), 'down' if x['b'] < 1 else 'neu', now_z + ' 一個月前 %.2f。持有 %s 顆。' % (x['b30'], format(x['h'], ',')), now_e + ' A month ago it was %.2f. It holds %s BTC.' % (x['b30'], format(x['h'], ',')))]
        if x.get('o'):
            items.append(('官方版本', 'Official version', fmt(x['o']), fme(x['o']), 'neu',
              'Strategy 自己公布的 mNAV 是 %.2f 倍：它用企業價值（市值加上債務和優先股、減現金）去除，所以比 basic 高。網路上說「mNAV 0.6 幾」的是 basic，說「還在 1 倍附近」的多半是官方這個。' % x['o'],
              'Strategy\'s own published mNAV is %.2fx: it divides enterprise value (market cap plus debt and preferred stock, minus cash), so it sits above the basic figure. People quoting "mNAV in the 0.6s" mean basic; "still around 1x" usually means this one.' % x['o']))
        items.append(('和過去比', 'Against the past', fmt(x['pk'][1]), fme(x['pk'][1]), 'neu',
          '這一輪最高 %.2f 倍（%s），上一輪最高 %.2f 倍（%s）；最低 %.2f 倍（%s，2022 年熊市）。低於 1 倍超過 20 天的期間：%s。' % (x['pk'][1], ymd(x['pk'][0]), x['pk1'][1], ymd(x['pk1'][0]), x['lo'][1], ymd(x['lo'][0]), '、'.join('%s–%s（%d 天）' % (ymd(r['a'])[:7], ymd(r['b'])[:7], r['days']) for r in rn)),
          'This cycle peaked at %.2fx (%s), the last at %.2fx (%s); the low was %.2fx (%s, the 2022 bear). Stretches below 1x lasting 20+ days: %s.' % (x['pk'][1], x['pk'][0], x['pk1'][1], x['pk1'][0], x['lo'][1], x['lo'][0], ', '.join('%s to %s (%d days)' % (r['a'][:7], r['b'][:7], r['days']) for r in rn))))
        hz2 = ('Strategy 的股票只值它那包幣的 %d%%，連續 %d 天低於 1 倍，是有紀錄以來最長；低於 1 倍時增發新股買幣會稀釋股東，這輪最大買家的買盤在變小。' % (round(x['b'] * 100), x['run']['days']) if x['run'] and prv and x['run']['days'] > prv['days'] else
               'Strategy 的股票只值它那包幣的 %d%%；低於 1 倍時增發新股買幣會稀釋股東，最大買家的買盤在變小。' % round(x['b'] * 100)) if x['below'] else 'Strategy 的股票是它那包幣的 %.2f 倍，增發新股買幣還划算。' % x['b']
        he2 = ('Strategy\'s stock is worth only %d%% of its bitcoin, below 1x for %d days, the longest on record; below 1x, selling new shares to buy bitcoin dilutes holders, so the biggest buyer of this cycle has less firepower.' % (round(x['b'] * 100), x['run']['days']) if x['run'] and prv and x['run']['days'] > prv['days'] else
               'Strategy\'s stock is worth only %d%% of its bitcoin; below 1x, selling new shares to buy bitcoin dilutes holders, so the biggest buyer has less firepower.' % round(x['b'] * 100)) if x['below'] else 'Strategy\'s stock trades at %.2f times its bitcoin, so selling shares to buy more still pays.' % x['b']
        sp = [dict(a=dn(r['a']), b=dn(r['b']), col='dn', op=.14) for r in rn]
        return dict(k='mnav', zh='Strategy 的 mNAV：股價對持幣價值', en='Strategy\'s mNAV: share price against its bitcoin', hz='basic mNAV（倍）', he='Basic mNAV (times)', f='n2', rows=x['rows'], p=1, rng=1100,
          ser=[ser(2, zh='basic：市值 ÷ 持幣市值', en='Basic: market cap ÷ bitcoin value', col='c5', w=1.7), ser(3, zh='官方（企業價值版）', en='Official (enterprise value)', col='c3', w=1.2)],
          refs=[dict(v=1, col='k2', solid=1, zh='1 倍', en='1x')], spans=sp,
          marks=[dict(d=dn(x['pk'][0]), v=x['pk'][1], col='c5', up=1, zh='%s %.2f' % (ymd(x['pk'][0])[:7], x['pk'][1]), en='%s %.2f' % (x['pk'][0][:7], x['pk'][1])),
                 dict(d=dn(x['lo'][0]), v=x['lo'][1], col='dn', up=0, zh='%s %.2f' % (ymd(x['lo'][0])[:7], x['lo'][1]), en='%s %.2f' % (x['lo'][0][:7], x['lo'][1]))],
          leg=[['dn', '塗色：basic 低於 1 倍超過 20 天的期間', 'Shaded: basic below 1x for 20+ days', 'box']],
          src='Strategy · ' + md(x['date']), srce='Strategy · ' + x['date'], say=own(items, hz2, he2),
          dz='這是什麼：Strategy（MSTR）是這一輪買最多 BTC 的上市公司。mNAV 是它的股票總市值除以它持有的 BTC 市值：高於 1 倍，它可以發新股換錢買幣、每股分到的幣反而變多；低於 1 倍，發新股買幣會稀釋股東，這條路就變窄。'
             '怎麼看：黃線是 basic（只用股票市值），青線是 Strategy 自己公布的版本（用企業價值，含債務和優先股，2024 年底起才有）。紅色塗色是 basic 連續低於 1 倍超過 20 天的期間。上格是 BTC 價格。'
             '要保留的地方：資料來自 Strategy 網站自己用的介面，美股交易日才有；2022 年 2 月以前的股數用 SEC 季報封面。Strategy 也會發債和優先股買幣，所以 mNAV 低不代表它一定停止買。',
          de='What it is: Strategy (MSTR) is the listed company that bought the most bitcoin this cycle. mNAV is its stock market value divided by the market value of the bitcoin it holds: above 1x it can sell new shares to buy bitcoin and each share ends up with more coins; below 1x, doing so dilutes holders and that route narrows. '
             'How to read it: the yellow line is basic (stock market value only); the teal line is Strategy\'s own version (enterprise value, including debt and preferred stock, from late 2024). Red shading marks stretches with basic below 1x for 20+ days. The top pane is the BTC price. '
             'Caveats: the data comes from the interface Strategy\'s own website uses, on US trading days only; share counts before February 2022 come from SEC filing covers. Strategy also raises debt and preferred stock to buy bitcoin, so a low mNAV does not mean it must stop buying.')

    def c_strc():   # 2026-12-25 cards1225.py：最大買家另一條籌錢的路
        import cards1225; x = f.get('strc')
        return cards1225.strc(x, dn) if has(x, 'rows', 200) else NA('strc', 'STRC 優先股：Strategy 還籌得到錢買幣嗎', 'STRC preferred stock: can Strategy still raise money to buy?', 'STRC 股價和 Strategy 持幣（flows.strc）', 'the STRC price and Strategy\'s holdings (flows.strc)')
    def c_ibsi():   # 2026-12-25 cards1225.py；chart-ideas 12/21（問了五次）
        import cards1225; x = f.get('ibsi')
        return cards1225.ibsi(x, dn) if has(x, 'rows', 40) else NA('ibsi', 'IBIT 放空餘額', 'IBIT short interest', 'FINRA 放空資料（flows.ibsi）', 'FINRA short interest (flows.ibsi)')

    def c_cot():   # 顏色：drawCot（槓桿基金 s1→c3、資產管理機構 s3→c4）
        x = f.get('cot')
        if not has(x): return NA('cot', 'CME 機構持倉', 'CME institutional positioning', 'CFTC 持倉報告（flows.cot）', 'the CFTC positioning report (flows.cot)')
        return dict(k='cot', zh='CME 機構持倉', en='CME institutional positioning', hz='槓桿基金淨部位（%s 的持倉）' % md(x['date']), he='Leveraged funds, net (positions as of %s)' % x['date'], f='btc0',
          rows=thin([r for r in x['rows'] if r[1]], 2, 2), p=1,
          ser=[ser(2, zh='槓桿基金淨部位', en='Leveraged funds, net', col='c3', w=1.5), ser(3, zh='資產管理機構淨部位', en='Asset managers, net', col='c4', w=1.5)], refs=[dict(v=0, col='k2', solid=1)],
          dz='CME 比特幣期貨的淨部位（多單減空單，換算成顆）。槓桿基金的空單多半是買現貨或 ETF、放空期貨的套利，淨空變大不等於看空；資產管理機構較少做套利，淨多比較接近真的看多。2026-12-16 以前每週一筆（週二持倉、週五公布），之後一週兩筆（週一持倉週三公布、週三持倉週五公布），「4 週前」照日期往回找。',
          de='Net positions in CME bitcoin futures (longs minus shorts, in BTC). Much of the leveraged-fund short is arbitrage (long spot or ETFs, short futures), so a bigger net short is not a bearish bet; asset managers do less arbitrage, so their net long is closer to a real bullish position. Until 2026-12-16 there was one report a week (Tuesday positions, published Friday); since then there are two (Monday positions published Wednesday, Wednesday positions published Friday), and "four weeks ago" is found by date.')

    def c_etfb():   # 2026-12-03 使用者：「產品能不能加一個排除基差交易平倉後的對價格有影響的賣壓圖」（etf_basis.py）。顏色：原始流量 k2 淡灰柱；扣掉後正綠負紅（照 c_etf）；累計：扣掉後 ac、原始 k2 細線
        import etf_basis as EB
        from say_data import own
        W = EB.weeks(L)
        if not W: return NA('etfb', 'ETF 流量扣掉基差交易', 'ETF flows net of the basis trade', 'ETF 每週流量或 CME 持倉（flows.etfcost.wk、flows.cot）', 'weekly ETF flows or CME positions (flows.etfcost.wk, flows.cot)')
        S = EB.summary(W); Kw = [w for w in W if w['adj'] is not None]; a4 = {}
        for i in range(3, len(Kw)): a4[Kw[i]['d']] = sum(Kw[j]['adj'] for j in range(i - 3, i + 1))
        rows = []; cf = ca = 0
        for w in W:
            cf += w['fl']; ca = None if w['adj'] is None or ca is None else ca + w['adj']
            rows.append([w['d'], w['fl'], w['adj'], w['bs'], EB.DIM if w['adj'] is not None else EB.DIMP, R(a4.get(w['d']), 0), cf, ca])
        lw = S['last']; ld = day(lw['d']); lds = ld.isoformat(); wd0 = (ld - dt.timedelta(days=6)).isoformat()
        wan_ = lambda v, s=True: (('+' if v > 0 else '−' if v < 0 else '') if s else '') + ((('%.1f' % (abs(v) / 1e4)).rstrip('0').rstrip('.') + ' 萬顆') if abs(v) >= 1e4 else format(int(round(abs(v))), ',') + ' 顆')
        kb_ = lambda v, s=True: (('+' if v > 0 else '−' if v < 0 else '') if s else '') + ((('%.1f' % (abs(v) / 1e3)).rstrip('0').rstrip('.') + 'K BTC') if abs(v) >= 1e4 else format(int(round(abs(v))), ',') + ' BTC')
        mde_ = lambda s: dt.date.fromisoformat(s).strftime('%b ') + str(int(s[8:10]))
        pend = S['pend']; pz = pe = ''
        if pend:
            p0 = day(pend[0]['d'] - 6).isoformat(); p1 = day(pend[-1]['d']).isoformat(); fri = day(pend[0]['d'] + 3).isoformat()
            pz = '%s–%s ETF 又%s %s，這週的 CME 持倉 %s 才公布，還沒扣。' % (md(p0), md(p1), '流出' if S['pend_fl'] < 0 else '流入', wan_(abs(S['pend_fl']), False), md(fri))
            pe = 'ETFs saw a further %s of %s from %s to %s; that week\'s CME positions come out on %s, so it is not netted yet.' % ('outflow' if S['pend_fl'] < 0 else 'inflow', kb_(abs(S['pend_fl']), False), mde_(p0), mde_(p1), mde_(fri))
        off4 = sum(w['bs'] for w in S['four'] if w['fl'] < 0); out4 = sum(w['fl'] for w in S['four'] if w['fl'] < 0)
        shr = lambda a, b: round(100 * a / -b) if b else 0
        rkz = ('2024 年上市以來最大的 4 週淨流出' if S['worst4'] else '2024 年以來 %d 個 4 週裡排第 %d 低' % (S['n4'], S['rk4'])) if S['cur4'] < 0 else '2024 年以來第 %d 百分位' % round(S['pct4'])
        rke = ('the largest four-week net outflow since the 2024 launch' if S['worst4'] else 'the %s lowest of %d four-week spans since 2024' % (('%d' % S['rk4']) + ('st' if S['rk4'] % 10 == 1 and S['rk4'] != 11 else 'nd' if S['rk4'] % 10 == 2 and S['rk4'] != 12 else 'rd' if S['rk4'] % 10 == 3 and S['rk4'] != 13 else 'th'), S['n4'])) if S['cur4'] < 0 else 'the %d percentile since 2024' % round(S['pct4'])
        tone = 'down' if S['cur4'] < 0 else 'up'
        it1 = ('最近一週', 'Latest week', wan_(lw['adj']), kb_(lw['adj']), 'down' if lw['adj'] < 0 else 'up',
               '%s–%s ETF %s，同週槓桿基金%s期貨 %s，扣掉後 %s。' % (md(wd0), md(lds), wan_(lw['fl']), '買回' if lw['lev'] > 0 else '加空', wan_(abs(lw['lev']), False), wan_(lw['adj'])),
               'ETFs %s from %s to %s; leveraged funds %s %s of futures that week, leaving %s.' % (kb_(lw['fl']), mde_(wd0), mde_(lds), 'bought back' if lw['lev'] > 0 else 'added shorts on', kb_(abs(lw['lev']), False), kb_(lw['adj'])))
        it2 = ('近 4 週合計', 'Last 4 weeks', wan_(S['cur4']), kb_(S['cur4']), tone,
               '原始 %s，扣掉基差 %s；%s。' % (wan_(S['raw4']), wan_(S['cur4'] - S['raw4']), rkz) + (('流出裡約 %d%% 有同週的期貨回補。' % shr(off4, out4)) if out4 else ''),
               'Raw %s, basis %s; %s.' % (kb_(S['raw4']), kb_(S['cur4'] - S['raw4']), rke) + ((' About %d%% of the outflow was matched by futures buybacks the same week.' % shr(off4, out4)) if out4 else ''))
        it3 = ('待 COT', 'Awaiting COT', wan_(S['pend_fl']), kb_(S['pend_fl']), 'neu', pz, pe) if pend else \
              ('2024 年以來', 'Since 2024', '%d%%' % shr(S['out'] - S['out_adj'], S['out']), '%d%%' % shr(S['out'] - S['out_adj'], S['out']), 'neu',
               '流出週合計 %s，其中約這個比例有同週的期貨回補；扣掉後 %s。' % (wan_(S['out']), wan_(S['out_adj'])), 'Outflow weeks total %s, about this share matched by futures buybacks the same week; %s net of them.' % (kb_(S['out']), kb_(S['out_adj'])))
        sz = '扣掉基差交易平倉後，近 4 週 ETF 還是%s %s，%s。' % ('淨賣' if S['cur4'] < 0 else '淨買', wan_(abs(S['cur4']), False), '同期期貨回補很少' if out4 and shr(off4, out4) < 30 else '有一部分是基差平倉') if S['cur4'] < 0 else '扣掉基差交易之後，近 4 週 ETF 淨買 %s。' % wan_(S['cur4'], False)
        se = ('Net of basis-trade unwinds, ETFs still sold %s over four weeks, %s.' % (kb_(abs(S['cur4']), False), 'with few futures buybacks alongside' if out4 and shr(off4, out4) < 30 else 'part of it basis unwinds')) if S['cur4'] < 0 else 'Net of the basis trade, ETFs bought %s over four weeks.' % kb_(S['cur4'], False)
        mk = [dict(d=lw['d'], v=lw['adj'], col='dn' if lw['adj'] < 0 else 'up', up=0 if lw['adj'] < 0 else 1, zh='扣掉基差 %s（原始 %s）' % (wan_(lw['adj']), wan_(lw['fl'])), en='Net of basis %s (raw %s)' % (kb_(lw['adj']), kb_(lw['fl'])))]
        if pend: mk.append(dict(d=pend[-1]['d'], v=pend[-1]['fl'], col='k2', up=0 if pend[-1]['fl'] < 0 else 1, zh='待 COT（%s 公布）' % md(day(pend[0]['d'] + 3).isoformat()), en='Awaiting COT (%s)' % mde_(day(pend[0]['d'] + 3).isoformat())))
        # 2026-12-12 使用者看到「12/1 那週」以為資料停在 12/1：標題寫整週起訖，大數字下面那行（hd）說之後的週為什麼還沒扣、CFTC 哪天公布
        if pend:
            p0d = day(pend[0]['d'] - 6).isoformat(); fd = day(pend[0]['d'] + 3)
            late = fd.isoformat() < str((L.get('meta') or {}).get('bar_date') or '')
            hd = ['%s 起還沒扣：%s' % (md(p0d), 'CFTC 持倉晚了，還沒公布' if late else 'CFTC 持倉 %s（週五）公布' % md(fd.isoformat())),
                  'From %s not netted yet: %s' % (mde_(p0d), 'CFTC positions are late' if late else 'CFTC positions out %s (Fri)' % mde_(fd.isoformat()))]
        else: hd = ['最後一個扣完的週', 'Latest netted week']
        wkm = dict(mz='每週', me='Weekly', hz='扣掉基差後（%s–%s）' % (md(wd0), md(lds)), he='Net of basis (%s – %s)' % (mde_(wd0), mde_(lds)), hd=hd, f='sbtc', rows=rows, hero=1, rng=365,
          ser=[ser(1, zh='ETF 淨流量（原始）', en='ETF net flow (raw)', t='bar', col='k2', dim=4), ser(2, zh='扣掉基差交易後', en='Net of the basis trade', t='bar'), ser(3, hide=1, zh='扣掉的基差', en='Basis netted out', f='sbtc')],
          refs=[dict(v=0, col='k2', solid=1)], marks=mk,
          leg=[['k2', '淡灰：ETF 原始淨流量；深灰：還沒有 COT、還沒扣的週', 'Light grey: raw ETF net flow; darker grey: weeks without COT yet, not netted', 'box']])
        cum = dict(mz='累計', me='Cumulative', hz='2024 年以來累計，扣掉基差後', he='Cumulative since 2024, net of basis', f='btc0', rows=rows, hero=0, rng=0,
          ser=[ser(7, zh='扣掉基差交易後', en='Net of the basis trade', col='ac', w=2), ser(6, zh='ETF 原始淨流量', en='ETF net flow (raw)', col='k2', w=1.2)],
          refs=[dict(v=0, col='k2', solid=1)])
        return dict(k='etfb', zh='ETF 流量扣掉基差交易', en='ETF flows net of the basis trade', src='CoinMarketCap · CFTC · {d}', modes=[wkm, cum],
          say=own([it1, it2, it3], sz, se),
          dz=('這是什麼：很多 ETF 的買家是在做「基差交易」：買現貨 ETF，同時在 CME 放空一樣多的期貨，賺期貨比現貨貴的那段價差（年化幾個百分點），不賭漲跌。這種部位平倉時是賣 ETF、同時買回期貨，兩邊一起拆，對價格的影響小。'
              '這張圖每週（週三到週二，對齊 CFTC 週二的持倉）拿 ETF 淨流量（含 GBTC，每天淨流量 ÷ 當天收盤換成顆數），扣掉同一週 CME 槓桿基金淨空單的減少（買回期貨），最多扣到流出量為止；剩下的才算真的壓價格的賣。流入週反過來，扣掉同週新加的空單。'
              '怎麼看：彩色柱子是扣掉後的每週流量，淡灰是原始流量，兩者差距就是基差交易。2024 年以來兩者每週的相關是 %.2f（ETF 流入的週，槓桿基金多半加空），基差交易確實很大一塊。「累計」檢視看 2024 年以來扣掉前後各累積多少。'
              '要保留的地方：槓桿基金的空單不全是基差，直接看空的人回補也會被當成基差扣掉，所以扣掉後的賣壓可能偏小；基差交易也可以用其他期貨或交易所做。COT 每週二的持倉、週五才公布，最新一週先畫原始流量（深灰）。ETF 流量和同期價格高度同步，對之後幾週的漲跌沒有明顯的預測力；只作讀值。') % S['corr'],
          de=('What it is: many ETF buyers run a basis trade: long spot ETFs and short the same amount of CME futures, earning the futures premium (a few percent a year) without betting on direction. Unwinding it means selling the ETF and buying back the futures together, which moves price little. '
              'Each week (Wednesday to Tuesday, matching CFTC Tuesday positions) this chart takes the ETF net flow (including GBTC; each day\'s flow divided by that day\'s close) and nets out the drop in CME leveraged funds\' net short that week (futures bought back), up to the size of the outflow; what is left is the selling that presses on price. Inflow weeks are netted the other way, against new shorts. '
              'How to read it: coloured bars are the netted weekly flow, light grey the raw flow; the gap between them is the basis trade. Since 2024 the weekly correlation between the two is %.2f (leveraged funds tend to add shorts in ETF inflow weeks), so the basis trade is a big share. The Cumulative view shows how much has built up since 2024 with and without it. '
              'Caveats: not every leveraged-fund short is a basis trade; short covering by outright bears is netted too, so the selling left over may be understated; basis trades can also run on other venues. COT positions are as of Tuesday and published Friday, so the latest week is shown raw (darker grey). ETF flows move with price in the same week and have shown little power to predict the next few weeks; a reading only.') % S['corr'])

    # ════ 2. 各地買盤 ════
    p3 = f.get('premium3') or {}

    def c_prus():   # 「只看扣掉後」的顏色：drawCbPrem（每日柱 ≥0 綠、<0 紅；7 日平均 s4→c5；深度折價線和它下面的底色 down→dn；歷次跌破的圓圈 down→dn）
        x = f.get('cb_premium'); rs = [r for r in (x or {}).get('rows') or [] if r[2] is not None]
        if len(rs) < 60: return NA('pr-us', '美國現貨：Coinbase 溢價', 'US spot: Coinbase premium', 'Coinbase 對 Binance 的每日價差（flows.cb_premium）', 'the daily Coinbase vs Binance spread (flows.cb_premium)')
        ADJ = bool(x.get('adj')); DEEP, REARM = (x.get('deep'), x.get('rearm', 0.0)) if x.get('deep') is not None else (-0.15, -0.05); a7 = ma7([r[1] for r in rs])   # 2026-11-12：扣掉 USDT 後門檻由資料帶（cb_premium.py）
        dtx = ('%.3f' % DEEP).replace('-', '−') + '%'
        def at(i, n):
            t = rs[i][0] + n
            for k in range(i, len(rs)):
                if rs[k][0] >= t: return (rs[k][2] / rs[i][2] - 1) * 100
            return None
        ev = []; armed = True   # 照現有網站 cbStats：7 日平均跌破 −0.15% 記一次，回到 −0.05% 以上才重新計
        for i, a in enumerate(a7):
            if a is None: continue
            if armed and a < DEEP: ev.append((i, a, at(i, 30))); armed = False
            elif not armed and a > REARM: armed = True
        vs_ = sorted(r[1] for r in rs if r[1] is not None); qv = lambda p_: vs_[int((len(vs_) - 1) * p_)]; a7v = [a for a in a7 if a is not None]; ylo, yhi = (min(qv(.005), min(a7v)) * 1.12, max(qv(.995), max(a7v)) * 1.12) if ADJ else (min(-0.3, qv(.005) * 1.1), max(.2, qv(.995) * 1.1))
        card = dict(k='pr-us', zh='美國現貨：Coinbase 溢價', en='US spot: Coinbase premium', hz='7 日平均', he='7-day average', f='p3', rows=[[r[0], r[1], r[2], R(a7[i], 4), None if r[1] is None else max(ylo, min(yhi, r[1]))] for i, r in enumerate(rs)], p=2, hero=1, dom=[R(ylo, 4), R(yhi, 4)],
          ser=[ser(4, vc=1, zh='每日', en='Daily', t='bar', op=.42), ser(3, zh='7 日平均', en='7-day average', col='c5', w=1.8)],
          refs=[dict(v=0, col='k2', solid=1), dict(v=DEEP, col='dn', zh='深度折價線 ' + dtx, en='Deep-discount line ' + dtx)],
          zones=[dict(lo=None, hi=DEEP, col='dn', zh='7 日平均在深度折價區', en='7-day average in the deep-discount zone', nz='深度折價線', ne='the deep-discount line')],
          marks=[dict(d=rs[i][0], v=R(a, 4), col='dn', up=0, zh=None if r30 is None else '30 天 ' + pc(r30), en=None if r30 is None else '30d ' + pc(r30)) for i, a, r30 in ev],
          leg=[['dn', '7 日平均跌破 ' + dtx + ' 的那一天，和之後 30 天的漲跌', 'Days the 7-day average broke ' + dtx + ', with the 30-day change after', 'ring']],
          dz=('Coinbase 的美元價格，除以 Binance 的 USDT 價格換回美元（乘上 USDT 對美元的價格）再減 1，大於 0 代表美國買方比海外積極。2026-11-12 起扣掉 USDT 對美元的折溢價：沒扣之前，USDT 低於 1 美元會讓折價看起來比實際深。扣掉後兩地只差幾個基點。柱子是每天的值，沙金色的線是 7 日平均。7 日平均跌破 ' + dtx + '（近四年最低 5% 的線）算深度折價，圓圈是歷次跌破的那一天，旁邊是之後 30 天的漲跌；次數很少、結果好壞都有，只作讀值。' if ADJ else 'Coinbase 的美元價格除以 Binance 的 USDT 價格再減 1，大於 0 代表美國買方比海外積極。今天取不到 USDT 對美元的價格，沒有扣掉 USDT 的折溢價。柱子是每天的值，沙金色的線是 7 日平均。7 日平均跌破 ' + dtx + ' 算深度折價，圓圈是歷次跌破的那一天，旁邊是之後 30 天的漲跌。'),
          de=('Coinbase\'s USD price divided by Binance\'s USDT price converted to dollars (times the USDT price in USD), minus 1; above 0 means US buyers are keener than offshore. Since 2026-11-12 the USDT discount is netted out: before that, USDT trading below $1 made the discount look deeper than it was. What is left is a few basis points. Bars are daily values and the sand line is the 7-day average. A 7-day average below ' + dtx + ' (its lowest 5% in four years) counts as a deep discount; circles mark each break, labelled with the price change 30 days later. The cases are few and the results mixed; a reading only.' if ADJ else 'Coinbase\'s USD price divided by Binance\'s USDT price, minus 1; above 0 means US buyers are keener than offshore. The USDT price in dollars was not available today, so the USDT discount is not netted out. Bars are daily values and the sand line is the 7-day average. A 7-day average below ' + dtx + ' counts as a deep discount; circles mark each break, labelled with the price change 30 days later.'))

        ng = x.get('neg') if ADJ else None
        if not ng: return card
        # ── 拆開看（2026-11-12，㉕）：一般看到的溢價＝USDT 對美元的折溢價＋扣掉後剩下的兩地價差。三條都是 7 日平均 ──
        # 顏色（2026-11-12 使用者說比運營的圖難看之後重配）：一般看到的 c5（暖色，貼著面積的邊）、USDT 那一塊 c3（面積，從 0 畫起）、扣掉後 c4（冷色，和另外兩個分開）；連負的段落 k2 淡灰底。預設看 1 年
        r7 = ma7([r[3] for r in rs]); u7 = ma7([(r[4] - 1) * 100 for r in rs])
        rows0 = [[r[0], R(r7[i], 4), r[2], R(u7[i], 4), R(a7[i], 4)] for i, r in enumerate(rs) if a7[i] is not None]
        net = {k_: card.pop(k_) for k_ in ('hz', 'he', 'f', 'rows', 'p', 'hero', 'dom', 'ser', 'refs', 'zones', 'marks', 'leg')}
        for q_ in net['ser']:   # 兩個檢視裡「扣掉後的 7 日平均」同一個顏色（c4）；舊版 drawCbPrem 是 s4→c5，這裡為了和「拆開看」一致改掉
            if q_.get('col') == 'c5': q_['col'] = 'c4'
        dec = dict(mz='拆開看', me='Breakdown', hz='扣掉 USDT 後的 7 日平均', he='7-day average net of USDT', f='p3', rows=rows0, p=2, hero=2, rng=365,
          ser=[ser(3, zh='USDT 對美元', en='USDT vs the dollar', t='sign', hi='c3', lo='c3', w=1.1),
               ser(1, zh='一般看到的溢價（沒扣 USDT）', en='Premium as usually shown (USDT not netted)', col='c5', w=1.6),
               ser(4, zh='扣掉 USDT 之後', en='Net of USDT', col='c4', w=2)],
          refs=[dict(v=0, col='k2', solid=1)], zones=[], marks=[],
          spans=[dict(a=s_['a'], b=s_['b'], col='k2', soft=1, zh='連負 %d 天' % s_['n'], en='%d days' % s_['n']) for s_ in ng['list']],
          spk=[dict(c=3, col='c3', fill=1), dict(c=1, col='c5')],
          leg=[['k2', '沒扣 USDT 的每日溢價連續 %d 天以上是負的' % ng['min'], 'Unadjusted daily premium negative for %d+ days in a row' % ng['min'], 'box']])
        card['modes'] = [dec, dict(mz='只看扣掉後', me='Net only', **net)]
        card['dz'] = ('Coinbase 的美元價格比 Binance 的 USDT 價格貴多少，大於 0 代表美國買方比海外積極。一般的圖直接拿兩個價格相除，前提是 1 USDT 等於 1 美元；USDT 不到 1 美元時那個數字會跟著變負，和美國買不買沒有關係。'
          '「拆開看」把它分成兩塊：藍紫色的面積是 USDT 在 Coinbase 上比 1 美元高或低多少，青色的線是扣掉這一塊之後剩下的兩地價差，沙金色的線是一般看到的溢價，三條都是 7 日平均。灰底是沒扣的每日溢價連續 %d 天以上為負的期間。'
          'USDT 折價代表有人把穩定幣換回美元；扣掉之後剩下的那條，才是美國和海外誰買得比較急。'
          '「只看扣掉後」把剩下那條放大：柱子是每天的值，7 日平均跌破 %s（近四年最低 5%% 的線）算深度折價，圓圈是歷次跌破的那一天，旁邊是之後 30 天的漲跌；次數很少、結果好壞都有，只作讀值。' % (ng['min'], dtx))
        card['de'] = ('How much more Coinbase\'s USD price costs than Binance\'s USDT price; above 0 means US buyers are keener than offshore. Most charts divide one price by the other, which assumes 1 USDT is worth $1; when USDT trades below $1 that number turns negative for a reason that has nothing to do with US demand. '
          'The Breakdown view splits it in two: the blue-violet area is how far USDT sits above or below $1 on Coinbase, the cyan line is the spread that is left once that is netted out, and the sand line is the premium as usually shown; all three are 7-day averages. Grey bands mark periods when the unadjusted daily premium stayed negative for %d days or more. '
          'A USDT discount means holders are swapping stablecoins back into dollars; the line that is left is the part that compares US buyers with offshore. '
          'The Net only view zooms in on that line: bars are daily values, and a 7-day average below %s (its lowest 5%% in four years) counts as a deep discount; circles mark each break, labelled with the price change 30 days later. The cases are few and the results mixed; a reading only.' % (ng['min'], dtx))
        return card

    def c_prneg():   # 2026-11-12 新圖（舊版沒有）：歷次連負，每一段拆成 USDT 和扣掉後剩下的。顏色：USDT 那一段 c3（和「拆開看」的面積同色）、扣完還剩的負值 dn
        from say_data import own
        x = f.get('cb_premium') or {}; ng = x.get('neg') or {}; lst = ng.get('list') or []
        if not lst: return NA('pr-neg', 'Coinbase 溢價連負：扣掉 USDT 還剩多少', 'Coinbase premium negative runs: what is left net of USDT', '歷次連負的拆解（flows.cb_premium.neg）', 'the breakdown of past negative runs (flows.cb_premium.neg)')
        MIN, TH = ng['min'], ng['th']; cur = ng.get('cur'); live = bool(cur and cur['n'] >= MIN)
        thx = mi('%g%%' % TH); p3 = lambda v: mi('%+.3f%%' % v); kf = lambda v: ('%.1fK' % (v / 1000)) if v < 20000 else ('%dK' % round(v / 1000))
        dz_ = lambda s_: day(s_['a']).strftime('%Y/%m/%d') + '–' + day(s_['b']).strftime('%m/%d' if day(s_['a']).year == day(s_['b']).year else '%Y/%m/%d')
        de_ = lambda s_: day(s_['a']).isoformat() + ' to ' + (day(s_['b']).strftime('%m-%d') if day(s_['a']).year == day(s_['b']).year else day(s_['b']).isoformat())
        mx = max(abs(s_['raw']) for s_ in lst) or 1
        def one(s_):
            tot = abs(s_['raw']) / mx * 100; sh = 1.0 if s_['adj'] >= 0 or not s_['raw'] else max(0.0, min(1.0, s_['usdt'] / s_['raw']))
            return row(dz_(s_) + ' · %d 天' % s_['n'] + ('（進行中）' if s_['open'] else ''), de_(s_) + ' · %d days' % s_['n'] + (' (ongoing)' if s_['open'] else ''), p3(s_['adj']), ve=p3(s_['adj']),
                       col='dn' if s_['adj'] <= TH else None, seg=[[round(tot * sh, 1), 'c3']] + ([[round(tot * (1 - sh), 1), 'dn']] if sh < 1 else []),
                       nz='沒扣 %s，其中 USDT %s；價格 %s → %s' % (p3(s_['raw']), p3(s_['usdt']), kf(s_['p0']), kf(s_['p1'])), ne='Unadjusted %s, of which USDT %s; price %s → %s' % (p3(s_['raw']), p3(s_['usdt']), kf(s_['p0']), kf(s_['p1'])))
        done = [s_ for s_ in lst if not s_['open']]; deep = [s_ for s_ in done if s_['adj'] <= TH]; since = day(ng['since'])
        it = []
        if cur:
            it.append(('這一次', 'This run', '%d 天' % cur['n'], '%d days' % cur['n'], 'neu',
              '沒扣 USDT 的每日溢價從 %s 起天天是負的，到 %s 連續 %d 天%s。這段平均 %s，其中 %s 是 USDT 低於 1 美元，扣掉後剩 %s。' % (md(day(cur['a']).isoformat()), md(day(cur['b']).isoformat()), cur['n'],
                ('，是 %s 有資料以來第 %d 長（最長 %d 天）' % (since.strftime('%Y/%m'), ng['rank'], ng['longest'])) if live and ng.get('rank') else '', p3(cur['raw']), p3(cur['usdt']), p3(cur['adj'])),
              'The unadjusted daily premium has been negative every day from %s to %s, %d days in a row%s. It averaged %s over the run, of which %s is USDT trading below $1; net of that, %s is left.' % (day(cur['a']).isoformat(), day(cur['b']).isoformat(), cur['n'],
                (', the %s longest since the data starts in %s (longest: %d days)' % ({1: '', 2: 'second', 3: 'third'}.get(ng['rank'], '%dth' % ng['rank']), since.strftime('%Y-%m'), ng['longest'])).replace('the  longest', 'the longest') if live and ng.get('rank') else '', p3(cur['raw']), p3(cur['usdt']), p3(cur['adj']))))
        if done:
            fr = ng.get('flat_rng'); dsp = ng.get('deep_span')
            it.append(('已經結束的 %d 次' % len(done), 'The %d runs that have ended' % len(done), '%d / %d' % (ng['flat'], ng['deep']), '%d / %d' % (ng['flat'], ng['deep']), 'neu',
              '%s 以來連負 %d 天以上、已經結束的有 %d 次。' % (since.strftime('%Y/%m'), MIN, len(done)) + ('%d 次扣掉 USDT 後平均在 %s 到 %s 之間，幾乎是 0。' % (ng['flat'], p3(fr[0]), p3(fr[1])) if fr else '')
                + ('%d 次扣完還低於 %s，都落在 %s 到 %s，那段期間價格從 %s 到 %s。' % (ng['deep'], thx, ym(dsp[0]), ym(dsp[1]), kf(deep[0]['p0']), kf(deep[-1]['p1'])) if deep else '') + '次數不多，只作讀值。',
              'Since %s, %d runs of %d or more negative days have ended. ' % (since.strftime('%Y-%m'), len(done), MIN) + ('In %d of them the average net of USDT was between %s and %s, close to zero. ' % (ng['flat'], p3(fr[0]), p3(fr[1])) if fr else '')
                + ('In %d it stayed below %s; all of those fall between %s and %s, when price went from %s to %s. ' % (ng['deep'], thx, day(dsp[0]).strftime('%Y-%m'), day(dsp[1]).strftime('%Y-%m'), kf(deep[0]['p0']), kf(deep[-1]['p1'])) if deep else '') + 'Few cases; a reading only.'))
        it.append(('扣掉後，最近 20 天', 'Net of USDT, last 20 days', '%d / 20' % ng['n20'], '%d / 20' % ng['n20'], 'neu',
          '扣掉 USDT 之後的每日溢價，最近 20 天有 %d 天小於 0。' % ng['n20'] + ('負的日子佔多數：剩下那一塊最近也偏負。' if ng['n20'] >= 14 else '正負差不多。' if ng['n20'] >= 7 else '多數日子在 0 以上。'),
          'Net of USDT, the daily premium was below 0 on %d of the last 20 days. ' % ng['n20'] + ('Mostly negative: the part that is left has been leaning negative too.' if ng['n20'] >= 14 else 'About even.' if ng['n20'] >= 7 else 'Mostly above 0.')))
        hd = dict(hz='沒扣 USDT 的每日溢價已經連續為負', he='Days in a row the unadjusted daily premium has been negative', hs=dict(v='%d 天' % cur['n'], ve='%d days' % cur['n'], f='txt')) if live else \
             dict(hz='%s 以來連負 %d 天以上' % (since.strftime('%Y/%m'), MIN), he='Runs of %d+ negative days since %s' % (MIN, since.strftime('%Y-%m')), hs=dict(v='%d 次' % len(lst), ve='%d runs' % len(lst), f='txt'))
        return dict(k='pr-neg', zh='Coinbase 溢價連負：扣掉 USDT 還剩多少', en='Coinbase premium negative runs: what is left net of USDT', list=dict(rows=[one(s_) for s_ in reversed(lst)]),
          say=own(it, ('連負 %d 天，平均 %s 裡有 %s 是 USDT 低於 1 美元' % (cur['n'], p3(cur['raw']), p3(cur['usdt']))) if live else '', ('Negative for %d days; of the %s average, %s is USDT trading below $1' % (cur['n'], p3(cur['raw']), p3(cur['usdt']))) if live else ''),
          dz='每一列是一段「沒扣 USDT 的每日溢價連續 %d 天以上小於 0」的期間，最新的在最上面。長條的長度是這段期間沒扣的平均溢價，越長越負：藍紫色是 USDT 低於 1 美元造成的部分，紅色是扣掉之後還剩的負值，沒有紅色代表扣完是 0 或正的。右邊的數字是扣掉 USDT 之後的平均，低於 %s 標紅。下面一行是沒扣的平均、其中 USDT 那一塊，和期間價格從多少到多少。資料從 %s 開始。次數不多，只作讀值。' % (MIN, thx, since.strftime('%Y/%m')),
          de='Each row is a period when the unadjusted daily premium stayed below 0 for %d days or more, newest first. Bar length is the average unadjusted premium over the period (longer = more negative): the blue-violet part is what USDT trading below $1 accounts for, the red part is the negative that remains after netting it out, and no red means the remainder was zero or positive. The number on the right is the average net of USDT, in red when below %s. The line underneath gives the unadjusted average, the USDT part, and where price started and ended. Data starts in %s. Few cases; a reading only.' % (MIN, thx, since.strftime('%Y-%m')), **hd)

    def c_usdt():   # 2026-11-12 新圖（舊版沒有）：USDT 對美元。顏色：7 日平均 c3 面積（和 Coinbase 溢價「拆開看」裡 USDT 那一塊同一個顏色）、每日 k2 細線、深度折價線和歷次跌破的圓圈 dn
        from say_data import own
        x = f.get('cb_premium') or {}; u = x.get('usdt') or {}; rs = [r for r in x.get('rows') or [] if r[4] is not None and r[2] is not None]
        if len(rs) < 60 or u.get('deep') is None: return NA('usdt-usd', 'USDT 對美元', 'USDT vs the dollar', 'Coinbase 上 USDT 對美元的每日價格（flows.cb_premium.usdt）', 'the daily USDT price in dollars on Coinbase (flows.cb_premium.usdt)')
        d = [(r[4] - 1) * 100 for r in rs]; a7 = ma7(d); DEEP = u['deep']; p3 = lambda v: mi('%+.3f%%' % v); dtx = mi('%.3f%%' % DEEP)
        rows = [[r[0], R(d[i], 3), r[2], R(a7[i], 4)] for i, r in enumerate(rs) if a7[i] is not None]
        ep = u.get('ep') or []; done = [e for e in ep if e.get('r30') is not None]; cur = next((e for e in ep if e.get('open')), None); up = sum(e['r30'] > 0 for e in done)
        mon = u.get('mon') or {}; since = day(rs[0][0]); st = f.get('stables') or {}
        it = [('現在', 'Now', '%.4f 美元' % u['px'], '$%.4f' % u['px'], 'neu',
               'USDT 在 Coinbase 收 %.4f 美元，比 1 美元%s %.3f%%；7 日平均 %s%s。' % (u['px'], '低' if u['disc'] < 0 else '高', abs(u['disc']), p3(u['disc7']), ('，%s 以來只有 %.0f%% 的日子比這低' % (since.strftime('%Y/%m'), u['disc7_pct_own'])) if u.get('disc7_pct_own') is not None and u['disc7_pct_own'] <= 50 else ''),
               'USDT closed at $%.4f on Coinbase, %.3f%% %s $1; the 7-day average is %s%s.' % (u['px'], abs(u['disc']), 'below' if u['disc'] < 0 else 'above', p3(u['disc7']), ('; only %.0f%% of days since %s were lower' % (u['disc7_pct_own'], since.strftime('%Y-%m'))) if u.get('disc7_pct_own') is not None and u['disc7_pct_own'] <= 50 else ''))]
        if mon.get('avg'):
            mz = '%d 月' % int(mon['ym'][5:]); rk = mon['rank']; low = mon.get('low') or {}
            it.append(('這個月', 'This month', '%.4f' % mon['avg'], '%.4f' % mon['avg'], 'neu',
              '%s到目前 %d 天，平均 %.4f 美元，' % (mz, mon['n'], mon['avg']) + ('是 %s 有資料以來最低的一個月' % since.strftime('%Y/%m') if rk == 1 else '在 %d 個月裡排第 %d 低' % (mon['months'], rk)) + ('（之前最低是 %s 的 %.4f）' % (low['ym'].replace('-', '/'), low['avg']) if rk == 1 and low else '') + '。這個月還沒過完，數字會變。',
              '%d days into %s the average is $%.4f, ' % (mon['n'], mon['ym'], mon['avg']) + ('the lowest month since the data starts in %s' % since.strftime('%Y-%m') if rk == 1 else 'ranked %d lowest of %d months' % (rk, mon['months'])) + (' (the previous low was $%.4f in %s)' % (low['avg'], low['ym']) if rk == 1 and low else '') + '. The month is not over, so this will move.'))
        if ep:
            rr = '、'.join('%s %s' % (ym(e['a']), pc(e['r30'])) for e in done); rre = ', '.join('%s %s' % (day(e['a']).strftime('%Y-%m'), pc(e['r30'])) for e in done)
            it.append(('過去的深度折價', 'Past deep discounts', '%d / %d' % (up, len(done)), '%d / %d' % (up, len(done)), 'neu',
              '7 日平均跌破 %s（近四年最低 5%% 的線）共 %d 次' % (dtx, len(ep)) + ('，這一次從 %s 開始，還沒結束' % md(day(cur['a']).isoformat()) if cur else '') + '。之前 %d 次，跌破那天起 30 天價格 %d 次較高（%s）' % (len(done), up, rr) + ('，和隨便一天（%.0f%%）差不多' % u['base'] if u.get('base') is not None else '') + '。結果好壞都有，只作讀值。',
              'The 7-day average has fallen below %s (its lowest 5%% in four years) %d times' % (dtx, len(ep)) + ('; the current one began on %s and has not ended' % day(cur['a']).isoformat() if cur else '') + '. After the earlier %d, price was higher 30 days after the break %d times (%s)' % (len(done), up, rre) + (', about the same as any day (%.0f%%)' % u['base'] if u.get('base') is not None else '') + '. Mixed results; a reading only.'))
        if st.get('chg30_usd_b') is not None:
            sb = st['chg30_usd_b']; sp = st.get('chg30_pct')
            it.append(('穩定幣供給', 'Stablecoin supply', pc(sp, 1) if sp is not None else '—', pc(sp, 1) if sp is not None else '—', 'neu',
              '全部美元穩定幣的流通量 30 天%s %.0f 億美元。' % ('少了' if sb < 0 else '多了', abs(sb) * 10) + ('USDT 折價加上供給在縮，兩個方向一致，比較像是有人把穩定幣換回美元。' if sb < 0 and u['disc7'] < 0 else 'USDT 溢價加上供給在增，兩個方向一致，比較像是有人把美元換成穩定幣。' if sb > 0 and u['disc7'] > 0 else '價格和供給方向不一致，單看一邊不夠。'),
              'The supply of all dollar stablecoins %s by $%.1fB over 30 days. ' % ('fell' if sb < 0 else 'rose', abs(sb)) + ('A USDT discount and shrinking supply point the same way: holders look to be swapping stablecoins back into dollars.' if sb < 0 and u['disc7'] < 0 else 'A USDT premium and growing supply point the same way: dollars look to be moving into stablecoins.' if sb > 0 and u['disc7'] > 0 else 'Price and supply point different ways; one alone is not enough.')))
        card = dict(k='usdt-usd', zh='USDT 對美元', en='USDT vs the dollar', hz='比 1 美元高或低多少（7 日平均）', he='Distance from $1 (7-day average)', f='p3', rows=rows, p=2, hero=1,
          ser=[ser(1, zh='每日', en='Daily', hide=1), ser(3, zh='7 日平均', en='7-day average', t='sign', hi='c3', lo='c3', w=1.8)],   # 每日值太抖，圖上只畫 7 日平均，每日的數字留在游標讀值裡
          refs=[dict(v=0, col='k2', solid=1), dict(v=DEEP, col='dn', zh='深度折價線 ' + dtx, en='Deep-discount line ' + dtx)],
          marks=[dict(d=e['d'], v=e['min'], col='dn', up=0, zh=None if e.get('r30') is None else '30 天 ' + pc(e['r30']), en=None if e.get('r30') is None else '30d ' + pc(e['r30'])) for e in ep],
          leg=[['dn', '歷次跌破深度折價線後最深的那一天，數字是跌破那天起 30 天的漲跌', 'Deepest day of each break below the line; the label is the price change over the 30 days from the break', 'ring']],
          say=own(it, 'USDT 比 1 美元%s %.2f%%（7 日平均）' % ('低' if u['disc7'] < 0 else '高', abs(u['disc7'])), 'USDT is %.2f%% %s $1 (7-day average)' % (abs(u['disc7']), 'below' if u['disc7'] < 0 else 'above')),
          dz='USDT 在 Coinbase 上對美元的價格減 1。低於 0（折價）是賣 USDT 換美元的人比較多，通常代表有人把穩定幣換回美元；高於 0（溢價）是搶著換進 USDT 的人比較多。藍紫色的面積是 7 日平均，和 Coinbase 溢價「拆開看」裡 USDT 那一塊是同一條。虛線是近四年 7 日平均最低 5%% 的位置（%s），圓圈是歷次跌破後最深的那一天，旁邊是跌破那天起 30 天的漲跌。這是 Coinbase 一個交易所的價格，別的地方會有小差異；和「亞洲：場外 USDT 溢價」不一樣，那張是 USDT 對人民幣。2023/03 的大幅溢價是 USDC 脫鉤時資金湧進 USDT。只作讀值。' % dtx,
          de='The price of USDT in dollars on Coinbase, minus 1. Below 0 (a discount) means more people are selling USDT for dollars, which usually means stablecoins are being cashed out; above 0 (a premium) means more people are rushing into USDT. The blue-violet area is the 7-day average, the same line as the USDT part of the Coinbase premium Breakdown. The dashed line marks the lowest 5%% of the 7-day average in four years (%s); circles mark the deepest day of each break, labelled with the price change over the 30 days from the break. This is the price on one exchange, Coinbase, and others differ slightly; it is not the same as the Asia OTC USDT premium, which is USDT against the yuan. The large premium in March 2023 was money moving into USDT while USDC lost its peg. A reading only.' % dtx)

        # ── USDC（2026-11-12）：同一張卡片上切換，畫法和 USDT 一樣；顏色用 c4，和 USDT 的 c3 分開 ──
        uc = f.get('usdc') or {}; rc = [r for r in uc.get('rows') or [] if r[1] is not None]
        if len(rc) < 60 or uc.get('deep') is None: return card
        dc = [(r[1] - 1) * 100 for r in rc]; ac = ma7(dc); dtc = mi('%.3f%%' % uc['deep']); epc = uc.get('ep') or []
        one = {k_: card.pop(k_) for k_ in ('hz', 'he', 'f', 'rows', 'p', 'hero', 'ser', 'refs', 'marks', 'leg')}
        two = dict(hz='USDC 比 1 美元高或低多少（7 日平均）', he='USDC: distance from $1 (7-day average)', f='p3', rows=[[r[0], R(dc[i], 3), r[2], R(ac[i], 4)] for i, r in enumerate(rc) if ac[i] is not None], p=2, hero=1,
          ser=[ser(1, zh='每日', en='Daily', hide=1), ser(3, zh='7 日平均', en='7-day average', t='sign', hi='c4', lo='c4', w=1.8)],
          refs=[dict(v=0, col='k2', solid=1), dict(v=uc['deep'], col='dn', zh='深度折價線 ' + dtc, en='Deep-discount line ' + dtc)],
          marks=[dict(d=e['d'], v=e['min'], col='dn', up=0, zh=None if e.get('r30') is None else '30 天 ' + pc(e['r30']), en=None if e.get('r30') is None else '30d ' + pc(e['r30'])) for e in epc], leg=one['leg'])
        one['hz'], one['he'] = 'USDT 比 1 美元高或低多少（7 日平均）', 'USDT: distance from $1 (7-day average)'
        card['modes'] = [dict(mz='USDT', me='USDT', **one), dict(mz='USDC', me='USDC', **two)]
        card['zh'], card['en'] = 'USDT、USDC 對美元', 'USDT and USDC vs the dollar'
        gap = uc['disc7'] - u['disc7']
        card['say']['items'].append(own([('USDC', 'USDC', '%.4f 美元' % uc['px'], '$%.4f' % uc['px'], 'neu',
          'USDC 在 Bitstamp 收 %.4f 美元，7 日平均 %s，比 USDT 的 %s %s。' % (uc['px'], p3(uc['disc7']), p3(u['disc7']), '貼近 1 美元' if abs(uc['disc7']) < abs(u['disc7']) else '離 1 美元更遠')
            + ('兩種穩定幣都低於 1 美元，但 USDT 低得多：壓力主要在 USDT，不是所有穩定幣一起被拋。' if uc['disc7'] < 0 and u['disc7'] < 0 and gap > 0.03 else '兩種穩定幣的折溢價差不多。' if abs(gap) <= 0.03 else '')
            + 'USDC 可以直接向發行商 1:1 兌回美元，平常波動比 USDT 小很多，所以它的深度折價線（%s）也淺得多。' % dtc,
          'USDC closed at $%.4f on Bitstamp; its 7-day average is %s, %s than USDT at %s. ' % (uc['px'], p3(uc['disc7']), 'closer to $1' if abs(uc['disc7']) < abs(u['disc7']) else 'further from $1', p3(u['disc7']))
            + ('Both trade below $1, but USDT by much more: the pressure is mostly on USDT, not on stablecoins across the board. ' if uc['disc7'] < 0 and u['disc7'] < 0 and gap > 0.03 else 'The two are about equally far from $1. ' if abs(gap) <= 0.03 else '')
            + 'USDC can be redeemed 1:1 with its issuer, so it normally moves far less than USDT and its deep-discount line (%s) is much shallower.' % dtc)])['items'][0])
        card['dz'] = card['dz'].replace('USDT 在 Coinbase 上對美元的價格減 1。', '穩定幣對美元的價格減 1，可以切換 USDT（Coinbase 的價格）和 USDC（Bitstamp 的價格；Coinbase 上 USDC 和美元是 1:1 互換，沒有成交價）。') + ' USDC 那一頁的面積是青色，畫法相同。'
        card['de'] = card['de'].replace('The price of USDT in dollars on Coinbase, minus 1.', 'The price of a stablecoin in dollars, minus 1. Switch between USDT (Coinbase price) and USDC (Bitstamp price; on Coinbase USDC converts 1:1 with dollars, so there is no traded price).') + ' The USDC view uses a cyan area and the same layout.'
        return card

    def c_treasury():   # 2026-11-12 新圖（舊版沒有）：上市公司持幣。清單，長條＝佔上市公司合計的比例（ink）
        from say_data import own
        t = f.get('treasury') or {}; m = t.get('mstr') or {}
        if not t.get('top') or not m.get('cost'): return NA('treasury', '上市公司持幣', 'Public-company holdings', 'CoinGecko 的上市公司持幣（flows.treasury）', 'CoinGecko\'s public-company treasury data (flows.treasury)')
        n0 = lambda v: format(int(round(v)), ','); usd = lambda v: '$' + n0(v); tot = t['total'] or 1; under = m['pnl_pct'] < 0
        rows = [row(('%s（%s）' % (c_['name'], c_['sym'])) if c_.get('sym') else c_['name'], ('%s (%s)' % (c_['name'], c_['sym'])) if c_.get('sym') else c_['name'], n0(c_['btc']) + ' 顆', ve=n0(c_['btc']) + ' BTC', bar=c_['btc'] / tot * 100, bc='ink',
                    nz=('平均成本 %s' % usd(c_['cost'])) if c_.get('cost') else '成本沒有公開', ne=('Average cost %s' % usd(c_['cost'])) if c_.get('cost') else 'Cost not disclosed') for c_ in t['top']]
        it = [('Strategy 的成本', 'Strategy\'s cost', usd(m['cost']), usd(m['cost']), 'neu',
               'Strategy 持有 %s 顆（全部供給的 %.1f%%），買進總成本 %.1f 億美元，平均每顆 %s。收盤比它的平均成本%s %.1f%%，整體帳面%s。它買幣的錢主要來自發股票和公司債，不是拿幣去抵押借的，所以跌破成本不等於會被迫賣；市場把這條線當參考價位，是因為跌破之後它再募資買幣會比較難。' % (n0(m['btc']), m.get('pct_supply') or 0, m['entry_usd_b'] * 10, usd(m['cost']), '低' if under else '高', abs(m['pnl_pct']), '虧損' if under else '獲利'),
               'Strategy holds %s BTC (%.1f%% of supply) bought for $%.1fB, an average of %s a coin. The close is %.1f%% %s that average, so the position as a whole is %s. Its purchases are funded mainly by equity and corporate debt, not by borrowing against the coins, so trading below cost does not mean forced selling; the line is watched because raising money to buy more gets harder below it.' % (n0(m['btc']), m.get('pct_supply') or 0, m['entry_usd_b'], usd(m['cost']), abs(m['pnl_pct']), 'below' if under else 'above', 'at a loss' if under else 'in profit')),
              ('上市公司合計', 'All public companies', n0(t['total']) + ' 顆', n0(t['total']) + ' BTC', 'neu',
               '%d 家上市公司合計持有 %s 顆，Strategy 一家佔 %.0f%%。' % (t['n'], n0(t['total']), m['share']), '%d public companies hold %s BTC in total; Strategy alone is %.0f%% of that.' % (t['n'], n0(t['total']), m['share']))]
        return dict(k='treasury', zh='上市公司持幣', en='Public-company holdings', hz='Strategy 的平均買進成本', he='Strategy\'s average purchase cost', hs=dict(v=m['cost'], f='usd0'), list=dict(rows=rows),
          say=own(it, '收盤比 Strategy 的平均成本%s %.1f%%' % ('低' if under else '高', abs(m['pnl_pct'])), 'The close is %.1f%% %s Strategy\'s average cost' % (abs(m['pnl_pct']), 'below' if under else 'above')),
          dz='持有比特幣最多的幾家上市公司。長條是這家佔所有上市公司持幣的比例，下面一行是它的平均買進成本（買進總成本除以持幣量；有的公司沒有公開）。Strategy 的平均成本也畫在「價位」頁的成本線那張圖上。來源只有現在的數字，沒有歷史。只作讀值。',
          de='The public companies that hold the most bitcoin. The bar is each company\'s share of all public-company holdings; the line underneath is its average purchase cost (total cost divided by coins held; some companies do not disclose it). Strategy\'s average cost is also drawn on the cost-basis chart on the Levels page. The source gives current figures only, no history. A reading only.')

    def c_fed():   # 2026-11-12 新圖（舊版沒有）：預測市場對聯準會下次決議的機率。顏色：升息 c5（暖）、降息 c4（冷）、不變 k2
        from say_data import own
        x = f.get('fed_mkt') or {}; rows = x.get('rows') or []
        if not x.get('opts'): return NA('fedmkt', '預測市場：聯準會下次決議', 'Prediction market: next Fed decision', 'Polymarket 的聯準會決議市場（flows.fed_mkt）', 'Polymarket\'s Fed decision market (flows.fed_mkt)')
        if len(rows) < 5:   # 2026-12-12 Codex 檢視：有今天的讀值、只是歷史不夠，不能寫「沒有取得」；寫出現在的機率和「歷史累積中」
            KZ0 = dict(up='升息', flat='不變', down='降息'); KE0 = dict(up='a hike', flat='no change', down='a cut')
            return dict(k='fedmkt', zh='預測市場：聯準會下次決議', en='Prediction market: next Fed decision', na=dict(
                zh='歷史累積中：%s（%s）現在的機率是升息 %.0f%%、不變 %.0f%%、降息 %.0f%%，最可能%s；走勢要累積幾天才畫得出來。' % (x.get('title') or '聯準會下次決議', x.get('date') or '', x['up'], x['flat'], x['down'], KZ0[x['lead']]),
                en='History still building: %s (%s) now prices a hike at %.0f%%, no change %.0f%%, a cut %.0f%%; most likely %s. The chart needs a few more days.' % (x.get('title') or 'next Fed decision', x.get('date') or '', x['up'], x['flat'], x['down'], KE0[x['lead']])))
        KZ = dict(up='升息', flat='不變', down='降息'); KE = dict(up='a hike', flat='no change', down='a cut'); lead = x['lead']; mo = x.get('month')
        OZ = {'50+ bps decrease': '降 2 碼以上', '25 bps decrease': '降 1 碼', 'No change': '不變', '25 bps increase': '升 1 碼', '50+ bps increase': '升 2 碼以上'}
        d7 = None if x.get('lead_7d') is None else x['lead_p'] - x['lead_7d']
        it = [('現在', 'Now', '%s %.0f%%' % (KZ[lead], x['lead_p']), '%s %.0f%%' % (KE[lead].capitalize(), x['lead_p']), 'neu',
               '%s聯準會（%s 公布）最可能的結果是%s，市場給 %.0f%% 的機率' % (('%d 月' % mo) if mo else '下一次', md(x['end']), KZ[lead], x['lead_p']) + ('；7 天前是 %.0f%%' % x['lead_7d'] if d7 is not None else '') + '。升息 %.0f%%、不變 %.0f%%、降息 %.0f%%。' % (x['up'], x['flat'], x['down']),
               'For the %sFed meeting (decision due %s) the most likely outcome is %s, priced at %.0f%%' % ((dt.date(2000, mo, 1).strftime('%B') + ' ') if mo else 'next ', x['end'], KE[lead], x['lead_p']) + ('; it was %.0f%% a week ago' % x['lead_7d'] if d7 is not None else '') + '. A hike %.0f%%, no change %.0f%%, a cut %.0f%%.' % (x['up'], x['flat'], x['down'])),
              ('各個結果', 'Each outcome', '%d 種' % len(x['opts']), '%d outcomes' % len(x['opts']), 'neu',
               '、'.join('%s %.1f%%' % (OZ.get(o['label'], o['label']), o['p']) for o in x['opts']) + '。這個市場累計成交 %.0f 萬美元。這是用真錢下注得出的機率，不是官方數字，也會錯。' % (x['vol_m'] * 100),
               ', '.join('%s %.1f%%' % (o['label'], o['p']) for o in x['opts']) + '. $%.1fM has traded in this market. These are probabilities implied by real-money bets, not official figures, and they can be wrong.' % x['vol_m'])]
        return dict(k='fedmkt', zh='預測市場：聯準會下次決議', en='Prediction market: next Fed decision', hz='%s的機率（%s）' % (KZ[lead], ('%d 月會議' % mo) if mo else '下次會議'), he='Probability of %s (%s)' % (KE[lead], (dt.date(2000, mo, 1).strftime('%B') + ' meeting') if mo else 'next meeting'),
          f='p1', rows=rows, hero={'up': 0, 'flat': 1, 'down': 2}[lead], dom=[0, 100],
          ser=[ser(1, zh='升息', en='Hike', col='c5', w=1.9), ser(2, zh='不變', en='No change', col='k2', w=1.4), ser(3, zh='降息', en='Cut', col='c4', w=1.9)],
          say=own(it, '市場給%s %.0f%% 的機率' % (KZ[lead], x['lead_p']), 'The market prices %s at %.0f%%' % (KE[lead], x['lead_p'])),
          dz='Polymarket 上「聯準會下一次會議會怎麼決定」的市場。每個結果的價格就是市場認為它發生的機率，這裡併成升息、不變、降息三條線。同一張圖只看同一次會議：會開完之後換成下一次，線會重新開始。利率的預期變了，風險資產通常會跟著動，所以放在大環境。只作讀值。',
          de='The Polymarket market on what the Fed will decide at its next meeting. The price of each outcome is the probability the market gives it; here they are grouped into three lines: a hike, no change, a cut. One chart covers one meeting: after the decision it switches to the next meeting and the lines start again. Risk assets usually move when rate expectations shift, which is why this sits under Macro. A reading only.')

    def c_cvd():   # 2026-11-12 新圖（舊版沒有）：依成交單大小分的累計買賣差。顏色：大單 c5（暖）、中單 c3、小單 c4（冷）
        from say_data import own
        x = f.get('cvd_size') or {}; rows = x.get('rows') or []
        if len(rows) < 60: return NA('cvdsz', '依成交單大小分的買賣差', 'Buy/sell imbalance by trade size', 'Binance 逐筆成交依金額分級的資料（flows.cvd_size）', 'Binance trades bucketed by size (flows.cvd_size)')
        um = lambda v: mi(('%+.2fB' % (v / 1000)) if abs(v) >= 1000 else ('%+.0fM' % v)).replace('+', '+$').replace('−', '−$'); d30 = x['d30']; sh = x.get('share30') or [0, 0, 0]
        NZ = ('小單', '中單', '大單'); NE = ('small', 'mid-size', 'large'); buy = [i for i in range(3) if d30[i] > 0]; sell = [i for i in range(3) if d30[i] < 0]
        who = (('、'.join(NZ[i] for i in buy) + '在買') if buy else '') + ('，' if buy and sell else '') + (('、'.join(NZ[i] for i in sell) + '在賣') if sell else '')
        whoe = ((' and '.join(NE[i] for i in buy) + ' trades net buying') if buy else '') + ('; ' if buy and sell else '') + ((' and '.join(NE[i] for i in sell) + ' trades net selling') if sell else '')
        it = [('近 30 天', 'Last 30 days', um(d30[2]), um(d30[2]), 'neu',
               '%s。主動買減主動賣：小單（不到 1 萬美元）%s、中單（1 萬–10 萬）%s、大單（10 萬以上）%s。' % (who, um(d30[0]), um(d30[1]), um(d30[2])) + ('同期價格 %s。' % pc(x['px30'], 1) if x.get('px30') is not None else ''),
               '%s. Taker buys minus taker sells: small trades (under $10K) %s, mid-size ($10K–100K) %s, large ($100K and up) %s.' % (whoe[:1].upper() + whoe[1:], um(d30[0]), um(d30[1]), um(d30[2])) + (' Price over the same period: %s.' % pc(x['px30'], 1) if x.get('px30') is not None else '')),
              ('近 7 天', 'Last 7 days', um(x['d7'][2]), um(x['d7'][2]), 'neu',
               '小單 %s、中單 %s、大單 %s。' % tuple(um(v) for v in x['d7']), 'Small %s, mid-size %s, large %s.' % tuple(um(v) for v in x['d7'])),
              ('成交額佔比', 'Share of volume', '%.0f%%' % sh[2], '%.0f%%' % sh[2], 'neu',
               '近 30 天的成交額裡，小單佔 %.0f%%、中單 %.0f%%、大單 %.0f%%。' % tuple(sh) + '大單的數字偏低：一張大的市價單吃掉好幾個價位，在這份資料裡會被拆成好幾筆比較小的。',
               'Of the last 30 days\' volume, small trades are %.0f%%, mid-size %.0f%% and large %.0f%%. ' % tuple(sh) + 'The large bucket is understated: a big market order that sweeps several price levels shows up here as several smaller trades.')]
        def reb(nd):   # 從視窗第一天重新從 0 累計：整段歷史的累計值很大，直接畫的話近期的起伏會被壓平
            w = rows[-nd:] if nd else rows; out = []; cum = [0.0, 0.0, 0.0]
            for r_ in w:
                cum = [cum[i] + r_[5 + i] for i in range(3)]; out.append([r_[0], r_[1]] + [round(v, 1) for v in cum])
            return out
        SER = [ser(2, zh='小單（不到 1 萬美元）', en='Small (under $10K)', col='c4', w=1.5), ser(3, zh='中單（1 萬–10 萬）', en='Mid-size ($10K–100K)', col='c3', w=1.5), ser(4, zh='大單（10 萬以上）', en='Large ($100K+)', col='c5', w=2)]
        md_ = lambda mz, me, nd: dict(mz=mz, me=me, rng=nd, rows=reb(nd), p=1, hero=2, f='usdM', ser=SER, refs=[dict(v=0, col='k2', solid=1)], hz='大單的累計買賣差（%s）' % mz, he='Cumulative imbalance, large trades (%s)' % me.lower())
        return dict(k='cvdsz', zh='依成交單大小分的買賣差', en='Buy/sell imbalance by trade size', modes=[md_('近 90 天', 'Last 90 days', 90), md_('近 1 年', 'Last year', 365), md_('全部', 'All', 0)],
          say=own(it, '近 30 天%s' % who, whoe[:1].upper() + whoe[1:] + ' over 30 days'),
          dz='Binance BTCUSDT 現貨的每一筆成交，依金額分成小單、中單、大單，各自把「主動買進減主動賣出」從圖上第一天開始累加（百萬美元；可以切換近 90 天、近 1 年、全部，資料從 %s 開始）。線往上是這一級的單子淨買進，往下是淨賣出。常見的讀法：價格漲的時候如果只有小單在買、大單在賣，漲勢比較虛；大單由賣轉買，才比較像有份量的資金進場。限制有三個：只有 Binance 一家的現貨；一張大的市價單吃掉好幾個價位會被拆成好幾筆，大單會被低估；大戶也可以故意把單拆小。前一天的資料隔天才有，這張圖可能比別張晚一天。只作讀值。' % ymd(x['since']),
          de='Every trade in Binance BTCUSDT spot, split by dollar size into small, mid-size and large; for each group, taker buys minus taker sells are added up from the first day shown (in $ millions; switch between the last 90 days, the last year and everything, with data from %s). A rising line means that size of trade is net buying; a falling line, net selling. A common reading: a rally with only small trades buying while large trades sell is fragile; large trades turning from selling to buying looks more like serious money arriving. Three limits: Binance spot only; a big market order that sweeps several price levels is recorded as several smaller trades, so large trades are understated; and big players can split orders on purpose. The previous day\'s data arrives a day later, so this chart can lag the others by a day. A reading only.' % x['since'])

    def c_prasia():   # 顏色：drawPrem 的 one('c-pr-asia', …, 'var(--s4)')→c5、零軸 ink-3→k2；±0.3% 的持平帶取自 premSay 的門檻，現有網站圖上沒畫，區帶顏色依意義選
        h = [r for r in p3.get('usdt_hist') or [] if r[1] is not None]; u = p3.get('usdt') or {}
        if len(h) < 2: return NA('pr-asia', '亞洲：場外 USDT 溢價', 'Asia: OTC USDT premium', 'OKX 場外 USDT 報價的每日快照（flows.premium3.usdt_hist，至少要兩天）', 'the daily OKX OTC USDT snapshot (flows.premium3.usdt_hist; it needs at least two days)')
        d0 = day(h[0][0])
        return dict(k='pr-asia', zh='亞洲：場外 USDT 溢價', en='Asia: OTC USDT premium', hz='最新一次快照' + ('（USDT 約 %.3f 人民幣、匯率 %.3f）' % (u['mid'], u['fx']) if u.get('mid') and u.get('fx') else ''),
          he='Latest snapshot' + (' (USDT about %.3f CNY vs a %.3f FX rate)' % (u['mid'], u['fx']) if u.get('mid') and u.get('fx') else ''), f='ps2', rows=h,
          ser=[ser(1, zh='場外 USDT 溢價', en='OTC USDT premium', col='c5', w=1.8)],
          refs=[dict(v=0, col='k2', solid=1), dict(v=.3, col='k2', zh='持平帶 ±0.3%', en='Flat band ±0.3%'), dict(v=-.3, col='k2')],
          zones=[dict(lo=-.3, hi=.3, col='k2', zh='接近匯率，亞洲買賣大致平衡', en='Near the FX rate: Asian flows roughly balanced', nz='持平帶', ne='the flat band'),
                 dict(lo=.3, hi=None, col='up', zh='溢價：有人搶著換 USDT 進場', en='Premium: buyers are rushing into USDT'),
                 dict(lo=None, hi=-.3, col='dn', zh='折價：換回人民幣的人比較多', en='Discount: more people are cashing out to yuan')],
          dz='OKX 場外用人民幣買賣 USDT 的中間價，除以美元兌人民幣匯率再減 1。高於 +0.3%% 是有人搶著換 USDT 進場，低於 −0.3%% 是換回人民幣的人比較多，中間算持平。這條只有每天一次的快照，紀錄從 %s 開始累積，目前 %d 天。' % (d0.strftime('%Y/%m/%d'), len(h)),
          de='The mid price of USDT against the yuan on OKX\'s OTC desk, divided by the USD/CNY rate, minus 1. Above +0.3%% means buyers are rushing into USDT; below −0.3%% means more people are cashing out to yuan; in between is flat. One snapshot a day, recorded since %s (%d days so far).' % (d0.isoformat(), len(h)))

    def c_prperp():   # 顏色：drawPrem 的 one('c-pr-perp', ma7(…), 'var(--s4)')→c5、零軸 ink-3→k2；「比平常貴／便宜」取自 premSay（自己歷史的第 70／30 百分位），現有網站圖上沒畫，區帶顏色依意義選
        x = p3.get('perp') or {}; rs = [r for r in x.get('rows') or [] if r[1] is not None]
        if len(rs) < 30: return NA('pr-perp', '槓桿：永續對現貨', 'Leverage: perpetual vs spot', 'OKX 永續對現貨的每日價差（flows.premium3.perp）', 'the daily OKX perpetual vs spot spread (flows.premium3.perp)')
        a7 = ma7([r[1] for r in rs]); rows = [[r[0], round(r[1], 4), round(a7[i], 4)] for i, r in enumerate(rs) if a7[i] is not None]   # 2026-12-12 每日值也畫（D1）
        s = sorted(r[2] for r in rows); q30 = s[int((len(s) - 1) * .3)]; q70 = s[int((len(s) - 1) * .7)]
        return dict(k='pr-perp', zh='槓桿：永續對現貨', en='Leverage: perpetual vs spot', hz='7 日平均', he='7-day average', f='p3', rows=rows, hero=1,
          ser=[D1(1), ser(2, zh='永續對現貨（7 日平均）', en='Perpetual vs spot (7-day average)', col='c5', w=1.8)], refs=[dict(v=0, col='k2', solid=1)],
          zones=[dict(lo=q70, hi=None, col='up', zh='比平常貴：多單願意付溢價追價', en='Richer than usual: longs are paying up to chase', nz='比平常貴的那條線', ne='the richer-than-usual line'),
                 dict(lo=None, hi=q30, col='dn', zh='比平常便宜：槓桿偏空或在避險', en='Cheaper than usual: leverage leans short or is hedging')],
          leg=[['up', '近 %d 天最高的 30%%' % len(rs), 'Top 30%% of the last %d days' % len(rs), 'box'], ['dn', '最低的 30%', 'Bottom 30%', 'box']],
          dz='OKX 永續合約的價格除以現貨價格再減 1，取 7 日平均（灰色細線是每天的值）。永續平常就略低於現貨，所以和自己的歷史比：落在近 %d 天最高的 30%% 是比平常貴，多單願意付溢價追價；落在最低的 30%% 是比平常便宜，槓桿偏空或在避險。' % len(rs),
          de='The OKX perpetual price divided by spot, minus 1, as a 7-day average. Perpetuals usually sit slightly below spot, so the line is judged against its own history: in the top 30%% of the last %d days it is richer than usual (longs paying up to chase); in the bottom 30%% it is cheaper than usual (leverage leaning short or hedging).' % len(rs))

    def c_kp():   # 顏色：drawKp（每日 ink-3→k2 細線；7 日平均 溢價綠、折價紅；5% 線 warn→c5；壓縮刻度）
        x = f.get('kp')
        if not has(x): return NA('kp', '韓國溢價', 'Korea premium', 'Upbit 韓元價格和匯率（flows.kp）', 'the Upbit won price and FX feed (flows.kp)')
        return dict(k='kp', zh='韓國溢價', en='Korea premium', hz='7 日平均', he='7-day average', f='ps2', rows=thin(x['rows'], 3), p=1, tf='slog', hero=1,
          ser=[ser(2, zh='每日', en='Daily', col='k2', w=1, op=.45), ser(3, zh='7 日平均', en='7-day average', t='sign', base=0, w=1.8)],
          refs=[dict(v=5, col='c5', zh='5%：偏熱', en='5%: running hot')], zones=[dict(lo=5, hi=None, col='c5', zh='高於 5%：韓國散戶在追價', en='Above 5%: Korean retail is chasing', nz='5% 偏熱線', ne='the 5% line')],
          leg=[['up', '7 日平均：溢價', '7-day average: premium', 'line'], ['dn', '7 日平均：折價', '7-day average: discount', 'line']],
          dz='Upbit 的韓元價格換成美元後，比美元價格貴多少。灰線是每天的值，粗線是 7 日平均；7 日平均到 5% 以上代表韓國散戶在追價。縱軸是壓縮過的刻度，因為 2018 年初曾經到 50%。',
          de='How much more Upbit\'s won price costs than the dollar price once converted. The grey line is the daily value and the thick line the 7-day average; a 7-day average above 5% means Korean retail is chasing. The vertical scale is compressed because the premium reached 50% in early 2018.')

    def c_exflow():   # 顏色：drawExf（30 天合計 split:[down, up]＝正值流入紅、負值流出綠；強流出期間底色 up、強流入期間底色 down）
        x = f.get('exflow')
        if not has(x): return NA('exflow', '交易所淨流量', 'Exchange Netflow', '交易所流入和流出（flows.exflow）', 'the exchange inflow and outflow feed (flows.exflow)')
        t0 = x['rows'][0][0]; vb = lambda eps, col: [dict(a=dn(e['start']), b=dn(e['end']) + 2, col=col, op=.14) for e in eps or [] if dn(e['end']) >= t0]
        return dict(k='exflow', zh='交易所淨流量', en='Exchange Netflow', hz='30 天合計', he='30-day sum', f='btc', rows=thin(x['rows'], 3), p=1,
          ser=[ser(3, zh='30 天合計', en='30-day sum', t='sign', base=0, hi='dn', lo='up', w=1.6)], spans=vb(x.get('out_eps'), 'up') + vb(x.get('in_eps'), 'dn'),
          leg=[['up', '淨流出：幣在離開交易所', 'Net outflow: coins leaving exchanges', 'line'], ['dn', '淨流入：幣在流向交易所', 'Net inflow: coins arriving at exchanges', 'line'],
               ['up', '強流出（近 4 年最低 10%）', 'Strong outflow (4-year bottom 10%)', 'box'], ['dn', '強流入（近 4 年最高 10%）', 'Strong inflow (4-year top 10%)', 'box']],
          dz='流入交易所的幣減掉流出的幣，30 天合計。負值（綠）是幣在離開交易所，正值（橘紅）是幣在流向交易所。底色是 30 天合計落在近 4 年最低 10%（強流出）或最高 10%（強流入）的期間。',
          de='Coins flowing into exchanges minus coins flowing out, summed over 30 days. Negative (green) means coins are leaving exchanges; positive (orange-red) means coins are arriving. Shading marks periods when the 30-day sum was in the lowest tenth (strong outflow) or highest tenth (strong inflow) of the past four years.')

    def c_exch():   # 現有網站只有讀數（ocInterp：減少偏多→綠、增加是潛在賣壓→紅），沒有走勢圖，所以是清單卡
        x = o.get('exchange') or {}
        if x.get('exchange_supply_share_pct') is None: return NA('exch', '交易所餘額', 'Exchange Balance', '交易所持幣量（onchain.exchange）', 'the exchange holdings reading (onchain.exchange)')
        def chg(zh, en, key):
            v = x.get(key)
            if v is None: return row(zh, en, '—', ve='—')
            return row(zh, en, v, f='ps2', col='up' if v < 0 else 'dn' if v > 0 else 'k2', nz='幣在離開交易所，可賣的現貨變少' if v < 0 else '幣在流入交易所，潛在賣壓增加', ne='Coins are leaving exchanges: less spot for sale' if v < 0 else 'Coins are arriving at exchanges: more potential selling')
        b = x.get('exchange_supply_btc'); dt_ = x.get('exchange_supply_date') or ''
        return dict(k='exch', zh='交易所餘額', en='Exchange Balance', hz='交易所持有的幣佔流通量', he='Share of supply held on exchanges', hs=dict(v=x['exchange_supply_share_pct'], f='p2'),
          list=dict(rows=([row('交易所持有的幣', 'Coins held on exchanges', '%.1f 萬顆' % (b / 1e4), ve='%.2fM BTC' % (b / 1e6), nz='資料日 ' + ymd(dt_), ne='As of ' + dt_)] if b else []) +
                    [row('佔流通量', 'Share of supply', x['exchange_supply_share_pct'], f='p2', bar=x['exchange_supply_share_pct'], col='c4'),
                     chg('7 天變化', '7-day change', 'exchange_supply_chg7_pct'), chg('30 天變化', '30-day change', 'exchange_supply_chg30_pct'), chg('90 天變化', '90-day change', 'exchange_supply_chg90_pct')]),
          dz='交易所地址持有的幣。減少代表幣離開交易所、可賣的現貨變少；增加代表幣流入交易所、潛在賣壓增加。2026 年 2 月以前用 CoinMetrics 的餘額；之後它的餘額和它自己的流入流出對不起來（到 11 月多漲了約 46 萬顆，有幾天一天跳 4 萬顆卻沒有對應的流入），所以改用「2026 年 1 月底的餘額加上之後每天的淨流入」，和交易所淨流量卡同一份資料。各家的交易所名單不同，持幣量差很多，看方向不看數量。' + ('CoinMetrics 原始餘額是 %.1f 萬顆。' % (x['exchange_supply_reported_btc'] / 1e4) if x.get('exchange_supply_reported_btc') else ''),
          de='Coins held at exchange addresses. A fall means coins are leaving and less spot is for sale; a rise means coins are arriving and potential selling grows. Before February 2026 this is CoinMetrics\' balance; after that its balance stopped matching its own inflows and outflows (about 460k BTC higher by November, with single-day jumps of 40k BTC and no matching inflow), so the balance is carried forward from end-January using daily net flows, the same data as the Exchange Netflow card. Each provider tracks a different set of exchange wallets and the totals differ a lot, so read the direction, not the size.' + (' CoinMetrics\' raw balance is %.2fM BTC.' % (x['exchange_supply_reported_btc'] / 1e6) if x.get('exchange_supply_reported_btc') else ''))

    # ════ 3. 鏈上需求 ════
    def c_ad():   # 顏色：drawAd（30 天柱 ≥0 綠、<0 紅；它的 30 日平均 ink-2→ink 虛線；1 年版 s3→c4，乘 30/365 放在同一個刻度；疑似搬家 warn→c5）
        x = o.get('ad')
        if not has(x): return NA('ad', '表觀需求（30 天與 1 年）', 'Apparent demand (30 days and 1 year)', '表觀需求（onchain.ad）', 'the apparent demand series (onchain.ad)')
        rows = [[r[0], r[1], r[2], r[3], None if len(r) < 5 or r[4] is None else round(r[4] * 30 / 365), r[5] if len(r) > 5 else None] for r in x['rows']]; y1 = any(r[4] is not None for r in rows[-5:]); xa = any(r[5] is not None for r in rows[-5:])
        on_ = xa and (x.get('adj') or {}).get('on30')   # 2026-11-27 搬家或回音落在最近 30 天時，大數字改用扣掉它們的版本（藍紫線）
        return dict(k='ad', zh='表觀需求（30 天與 1 年）', en='Apparent demand (30 days and 1 year)', hz='30 天合計，扣掉搬家回音' if on_ else '30 天合計', he='30-day sum, excluding reshuffle echoes' if on_ else '30-day sum',
          hero=(3 if y1 else 2) if on_ else 0, f='btc', rows=thin(rows, 1), p=3,
          ser=[ser(1, zh='表觀需求（30 天）', en='Apparent demand (30 days)', t='bar'), ser(2, zh='它的 30 日平均', en='Its 30-day average', col='ink', dash='4 3', w=1.3)] + ([ser(4, zh='1 年版（換算成每 30 天）', en='1-year version (per 30 days)', col='c4', w=1.6)] if y1 else []) + ([ser(5, zh='扣掉搬家和回音（30 天）', en='Excluding reshuffles and echoes (30 days)', col='c3', w=1.4)] if xa else []),
          vl=[dict(d=dn(m['start']), col='c5', dash='2 4', only='v', op=.95) for m in x.get('moves') or []] + [dict(d=dn(m['echo']), col='c5', dash='1 3', only='v', op=.6) for m in x.get('moves') or [] if m.get('echo_adj')],
          leg=[['c5', '疑似搬家（交易所或託管整理錢包），淡的是一年後的回音', 'Likely wallet reshuffle (exchange or custodian); fainter lines are the echo a year later', 'dash']],
          dz='30 天新挖出的幣，減掉「一年以上沒動過的供給」30 天的變化：舊幣醒來被市場接走時是正的，滿一年沒動的幣增加得比新挖出的快時是負的。虛線是它的 30 日平均，青線是同樣算法的 365 天合計，換算成每 30 天。沙金色的直條是疑似交易所或託管整理錢包的日子，不是真的需求；這批幣一年後會一起「滿一年」，讓讀數一下變很差（淡的直條是這個回音）。藍紫線是把搬家和回音都扣掉的 30 天版，搬家或回音落在最近 30 天時，看這條比較準。',
          de='Coins mined in 30 days minus the 30-day change in supply unmoved for a year or more: positive when old coins wake up and are absorbed, negative when coins reaching one year unmoved outpace new issuance. The dashed line is its 30-day average; the cyan line is the same sum over 365 days, scaled to a 30-day rate. Sand bars mark days that look like exchange or custodian wallet reshuffles, not real demand; a year later those coins all pass the one-year mark together and drag the reading down (the fainter bars mark this echo). The violet line is the 30-day version with both the reshuffles and their echoes taken out; when either falls within the last 30 days, that line is the better read.')

    def c_dmd():   # 顏色：drawDmd（現貨 s3→c4 粗線、永續 s2→ac；現貨轉正的標記 s3→c4）
        x = o.get('dmd')
        if not has(x): return NA('dmd', '現貨需求和永續需求', 'Spot vs perpetual demand', '現貨與永續需求（onchain.dmd）', 'the spot and perpetual demand series (onchain.dmd)')
        return dict(k='dmd', zh='現貨需求和永續需求', en='Spot vs perpetual demand', hz='現貨需求 30 天合計', he='Spot demand, 30-day sum', f='s2', rng=365, rows=x['rows'], p=1, hero=2,
          ser=[ser(2, zh='現貨（表觀需求 30 天）', en='Spot (30-day apparent demand)', col='c4', w=1.9), ser(3, zh='永續（OKX 30 天主動買 − 賣）', en='Perpetuals (OKX 30-day taker buy − sell)', col='ac', w=1.5), ser(4, hide=1, t='sign', f='btc')],
          refs=[dict(v=0, col='k2', solid=1)],
          marks=[dict(d=dn(m['date']), v=0, col='c4', up=1, zh='轉正' if m.get('r60') is None else '60 天 ' + pc(m['r60']), en='turns +' if m.get('r60') is None else '60d ' + pc(m['r60'])) for m in x.get('flips') or []],
          leg=[['c4', '現貨需求由負轉正，旁邊是之後 60 天的漲跌', 'Spot demand turns positive, with the 60-day change after', 'ring']],
          dz='現貨是表觀需求的 30 天合計（顆），永續是 OKX 合約 30 天主動買減主動賣（美元）。兩條單位不同，各自除以近一年絕對值的最大值，只比方向和相對強弱。圓圈是現貨需求由負轉正的日子，旁邊是之後 60 天的漲跌。',
          de='Spot is 30-day apparent demand (BTC); perpetuals are OKX contracts\' 30-day taker buys minus taker sells (USD). The units differ, so each is divided by its own largest absolute value of the past year, to compare direction and relative strength only. Circles mark days when spot demand turned from negative to positive, labelled with the price change 60 days later.')

    def c_capflow():   # 顏色：drawCapflow（CF_M1＝s2→ac 一個月內換手、CF_Y12＝s1→c3 一到兩年沒動；週期頂部底色 warn→c5、熊市底部底色 s3→c4；峰值標記用各自的線色）
        x = o.get('capflow')
        if not has(x): return NA('capflow', '循環資金流：投機和長線', 'Cycle capital flows: speculation vs conviction', '各持有時間的已實現市值佔比（onchain.capflow）', 'realized cap by holding time (onchain.capflow)')
        pk = lambda p, col: dict(d=dn(p[0]), v=p[1], col=col, up=1, zh='%s %.0f%%' % (p[0][:4], p[1]), en='%s %.0f%%' % (p[0][:4], p[1]))
        band = lambda d, col: dict(a=dn(d) - 45, b=dn(d) + 45, col=col, op=.13, zh='頂' if col == 'c5' else '底', en='Top' if col == 'c5' else 'Low')
        # 2026-12-02：1–2 年那條的單日階梯（stage_viz._cf_steps）。滿一年／滿兩年是時間到，標出來免得讀成買進或賣出；stp 給異動偵測（sig_cards）認
        stp = [t for t in x.get('steps') or [] if t[2] in ('age1', 'age2')]
        yv = lambda d: min(x['rows'], key=lambda r: abs(r[0] - dn(d)))[3]
        sm = lambda t: dict(d=dn(t[0]), v=yv(t[0]), col='c3', up=1 if t[1] > 0 else 0, zh='%s 整批滿%s年 %s' % (t[0][:7].replace('-', '/'), '一' if t[2] == 'age1' else '兩', ('%+.1f' % t[1]).replace('-', '−')), en='%s batch turns %s %+.1f' % (t[0][:7].replace('-', '/'), 'one' if t[2] == 'age1' else 'two', t[1]))
        return dict(k='capflow', zh='循環資金流：投機和長線', en='Cycle capital flows: speculation vs conviction', hz='一到兩年沒動的幣，佔全體已實現市值', he='Coins unmoved for 1–2 years, share of realized cap', f='p1', rng=0, rows=thin(x['rows'], 2), p=1, dom=[0, 70],
          ser=[ser(3, zh='1–2 年沒動（長線）', en='Unmoved 1–2 years (conviction)', col='c3', fill=1, w=2), ser(2, zh='1 個月內換手（投機）', en='Moved within a month (speculation)', col='ac', fill=1, w=2)],
          spans=[band(t[0], 'c5') for t in cy.get('tops') or []] + [band(b[0], 'c4') for b in cy.get('bottoms') or []],
          marks=[pk(p, 'ac') for p in x.get('peaks_m1') or [] if p[1] >= 30] + [pk(p, 'c3') for p in x.get('peaks_y12') or [] if p[0] != x.get('date') and p[1] >= 40] + [sm(t) for t in stp if abs(t[1]) >= 2],
          stp=[[dn(t[0]), t[1], t[2]] for t in stp],
          leg=[['c5', '週期頂部前後 45 天', '45 days either side of a cycle top', 'box'], ['c4', '熊市底部前後 45 天', '45 days either side of a bear-market bottom', 'box']],
          dz='把每顆幣用買進成本計價，看各種持有時間佔多少。橘線是最近一個月換手的幣（投機、新錢），過去在週期頂部衝得很高；藍紫線是一到兩年沒動的幣（長線），在熊市底部附近最大。底色是歷次週期頂部和底部的前後 45 天。藍紫線偶爾一天跳一階：一年前同一天移動的大批幣剛好滿一年（往上），或滿兩年離開（往下），那是時間到，不是買進或賣出，圖上有標。',
          de='Each coin is valued at its purchase cost, then split by holding time. The orange line is coins that changed hands in the last month (speculation, new money), which spiked at past cycle tops; the violet line is coins unmoved for one to two years (conviction), which peaks near bear-market bottoms. Shading marks 45 days either side of past cycle tops and bottoms. The violet line sometimes jumps in a single day: a large batch moved on the same day a year earlier turning one year old (up) or two (down). That is time passing, not buying or selling, and it is labelled.')

    def c_grad():   # 顏色：drawGr（30 日 s2→ac 細線、120 日 s4→c5 粗線；頂背離 warn→c5、底背離 s3→c4，虛線連兩個擺動點）；+1.5 的警示取自 grSay 的門檻
        x = o.get('grad')
        if not has(x): return NA('grad', '資金與價格增量梯度', 'Capital vs price momentum', '資金與價格梯度（onchain.grad）', 'the capital vs price gauge (onchain.grad)')
        dvs = x.get('div120') or []; KD = dict(top=('c5', '頂背離', 'Bear div'), bot=('c4', '底背離', 'Bull div'))
        return dict(k='grad', zh='資金與價格增量梯度', en='Capital vs price momentum', hz='120 日（幾個標準差）', he='120-day (standard deviations)', f='s2', rows=thin(x['rows'], 3), p=1, hero=1,
          ser=[ser(2, zh='30 日', en='30-day', col='ac', w=1, op=.55), ser(3, zh='120 日', en='120-day', col='c5', w=2, fill=1)], refs=[dict(v=0, col='k2', solid=1)],
          zones=[dict(lo=1.5, hi=None, col='c5', zh='高於 +1.5：價格跑得比資金快很多', en='Above +1.5: price far ahead of capital', nz='+1.5 警示線', ne='the +1.5 line')],
          links=[dict(a=dn(d['prev']), b=dn(d['date']), pa=d['prev_price'], pb=d['price'], va=d['za'], vb=d['zb'], col=KD[d['kind']][0], dash='5 4',
                      zh=(KD[d['kind']][1] + ' ' + md(d['date'])) if d in dvs[-3:] else None, en=(KD[d['kind']][2] + ' ' + md(d['date'])) if d in dvs[-3:] else None) for d in dvs if d.get('kind') in KD],
          leg=[['c5', '頂背離', 'Bearish divergence', 'dash'], ['c4', '底背離', 'Bullish divergence', 'dash']],
          dz='價格 N 天的漲跌，減掉已實現價格（全體的平均買進成本）N 天的漲跌，再除以自己過去 4 年的標準差。正值代表價格跑得比真正進場的資金快。虛線是 120 日那條的背離：價格創新高或新低，梯度卻沒有跟上。',
          de='The N-day change in price minus the N-day change in realized price (the average cost of all coins), divided by its own 4-year standard deviation. Positive means price is running ahead of the money actually coming in. Dashed lines are divergences on the 120-day line: price makes a new high or low and the gauge does not follow.')

    def c_rlc():   # 2026-11-21 使用者要求加 Checkonchain「Realised Cap Liquidity Cycle」；11/22 使用者：「和30日那個完全沒什麼關係」，從已實現市值卡的第二個檢視拆成獨立的卡。原本：Checkonchain「Realised Cap Liquidity Cycle」的 Liquidity Index（算法見 collect.py G1b-2）。
        # 顏色：主線 ac（萊姆，和全站主角線同色）；指數＝0（已實現市值創一年新低）的過去期間用 c4 底色；還在進行中的那一段用 k2，不和過去的結局同色
        li = (f.get('rc_liq') or {}).get('li')
        if not has(li, 'rows', 400): return NA('rlc', '流動性週期：已實現市值在一年區間的位置', 'Liquidity cycle: realized cap within its range', '已實現市值流動性指數（flows.rc_liq.li）', 'the realized cap liquidity index (flows.rc_liq.li)')
        rr = li['rows']; keep = 1100; old = rr[:-keep]; th = []
        for i in range(0, len(old), 3): th.append(min(old[i:i + 3], key=lambda r: r[1]))   # 早年每 3 天留一筆，留指數最低的那天（0 不會被抽掉）
        rows = th + rr[-keep:]; zs = li.get('zero_eps') or []
        sp_ = [dict(a=dn(e['start']), b=dn(e['end']) + 1, col='k2' if e.get('ongoing') else 'c4', op=.2, zh=('這一次' if e.get('ongoing') else e['start'][:4]), en=('Now' if e.get('ongoing') else e['start'][:4])) for e in zs]
        past = [e for e in zs if not e.get('ongoing')]; yrs = sorted({e['start'][:4] for e in past})
        p0 = lambda v: pc(v) if v else '0%'
        rg = lambda vs, e_: ('%s 到 %s' if not e_ else '%s to %s') % (p0(max(vs)), p0(min(vs))) if vs else '—'
        A = [e['dd_ath'] for e in past]; Lw = [e['low_pct'] for e in past]; Fw = [e['fwd365'] for e in past if e['fwd365'] is not None]
        fz = ('%s 到 %s' % (pc(min(Fw)), pc(max(Fw)))) if Fw else '—'; fe = ('%s to %s' % (pc(min(Fw)), pc(max(Fw)))) if Fw else '—'
        dz = ('已實現市值在過去 30、90、365 天的高低區間裡各落在哪裡（最低＝0、最高＝1），三個取平均。三個都在 1 代表資金持續流入、已實現市值一直創新高；掉到 0 代表已實現市值創一年新低，持有者的總成本在縮水。'
              '2013 年以來指數到 0 只有 %s 年（深色底），都在週期底部附近：第一次碰到 0 時價格已經離高點 %s，之後還再跌 %s，一年後 %s。只有 %d 輪，只作讀值，不是買點。'
              '算法照 Checkonchain 的 Realised Cap Liquidity Cycle 逐日核對過；他的圖例寫 180 天，實際用的是 365 天，這裡照實寫。資料：CoinMetrics 市值 ÷ MVRV。') % ('、'.join(yrs), rg(A, 0), rg(Lw, 0), fz, len(yrs))
        de = ('Where realized cap sits within its own range over the past 30, 90 and 365 days (low = 0, high = 1), averaged. All three at 1 means capital keeps arriving and realized cap keeps making new highs; a drop to 0 means realized cap is at a one-year low and holders\' total cost basis is shrinking. '
              'Since 2013 the index has reached 0 only in %s (dark shading), each time near a cycle bottom: at the first touch price was already %s from its high, fell a further %s, and was %s a year later. Only %d cycles, so a reading only, not a buy point. '
              'The method follows Checkonchain\'s Realised Cap Liquidity Cycle, checked day by day; his legend says 180-day but the window is 365 days, labelled as such here. Data: CoinMetrics market cap ÷ MVRV.') % (', '.join(yrs), rg(A, 1), rg(Lw, 1), fe, len(yrs))
        return dict(k='rlc', zh='流動性週期：已實現市值在一年區間的位置', en='Liquidity cycle: realized cap within its range', hz='流動性指數（0＝已實現市值一年新低）', he='Liquidity index (0 = realized cap at a one-year low)', f='n2', rng=0, rows=rows, p=2, hero=0, dom=[0, 1],
                     ser=[ser(1, zh='流動性指數（30、90、365 天位置的平均）', en='Liquidity index (average of the 30-, 90- and 365-day positions)', col='ac', w=2, fill=1)], spans=sp_, marks=[], refs=[],
                     leg=[['c4', '指數到 0 的期間（已實現市值一年新低）', 'Index at 0 (realized cap at a one-year low)', 'box']],
                     src='CoinMetrics · Checkonchain 算法 · ' + md(li['date']), srce='CoinMetrics · Checkonchain method · ' + md(li['date']), dz=dz, de=de)

    def c_rcliq():   # 顏色：V.flows.after 裡 #c-rcliq 的 oxPane（30 日變化 split:[up, down]＝>0 綠、≤0 紅；≤0 的期間底色 down→dn）
        x = f.get('rc_liq')
        if not has(x): return NA('rcliq', '資金流入：已實現市值 30 日變化', 'Capital inflow: realized cap, 30-day change', '已實現市值（flows.rc_liq）', 'the realized cap series (flows.rc_liq)')
        rows = x['rows']; t0 = rows[0][0]; cap = x.get('realized_cap_usd_b')
        bl = (x.get('bleed') or {}).get('rows'); rows = [[r[0], r[1]] for r in bl if r[0] >= t0] if bl else rows   # 2026-12-22 近 400 天逐日（原本每 3 天一點，「負值已經幾天」會少算兩天）
        return dict(k='rcliq', zh='資金流入：已實現市值 30 日變化', en='Capital inflow: realized cap, 30-day change', hz='30 日變化' + ('（已實現市值 %.2f 兆美元）' % (cap / 1000) if cap else ''), he='30-day change' + (' (realized cap $%.2fT)' % (cap / 1000) if cap else ''),
          f='ps2', rng=0, rows=thin(rows, 1), ser=[ser(1, zh='30 日變化', en='30-day change', t='sign', base=0, w=1.5)],
          spans=[dict(a=max(t0, dn(e['start'])), b=dn(e['end']) + 1, col='dn', op=.08) for e in x.get('episodes') or [] if dn(e['end']) >= t0],
          marks=runmarks(rows, 1, 60, 4, lambda r: ym(r[0]) + ' ' + pc(r[1])), leg=[['dn', '小於等於 0 的期間', 'Periods at or below 0', 'box']],
          dz='已實現市值是每顆幣用最後一次移動時的價格計價後的加總，可以看成全體持有者的總成本。30 日變化大於 0 代表有新資金用更高的價格接手；小於等於 0（橘紅底色）代表新資金停止流入。這只是資金背景，不是買賣訊號。',
          de='Realized cap values every coin at the price it last moved at, so it is roughly the total cost of all holders. A 30-day change above 0 means new money is paying higher prices; at or below 0 (orange-red shading) means inflows have stalled. Background only, not a trading signal.')

    def c_txu():   # 2026-12-13 鏈上用量（pipeline/bv_ideas.py；chart-ideas.md 第 16、21 則）。顏色：筆數 c3、每筆手續費 c5；轉帳量 k2、扣掉搬家 c3；搬家日 c5 圈
        from say_data import own
        x = (o.get('bvi') or {}).get('txu')
        if not has(x, 'rows', 500): return NA('txu', '鏈上用量：筆數、手續費、轉帳量', 'On-chain use: transactions, fees and volume', 'Bitview 的鏈上用量（onchain.bvi.txu）', 'Bitview on-chain usage (onchain.bvi.txu)')
        rv = {r[0]: r for r in x['rows']}; near = lambda d: min(x['rows'], key=lambda r: abs(r[0] - dn(d)))
        wn = lambda v: '%.1f 萬' % (v / 1e4); n0 = lambda v: format(int(round(v)), ',')
        mvz = '、'.join('%s %s 顆' % (md(d), n0(b)) for d, b in x['mv'][-4:]); mve = ', '.join('%s %s BTC' % (d, n0(b)) for d, b in x['mv'][-4:])
        items = [('交易筆數', 'Transactions', wn(x['tx7']) + ' 筆', n0(x['tx7']), 'neu',
                  '每天約 %s 筆（7 日平均），2012 年以來第 %d 百分位；一年前 %s 筆，最高是 %s 的 %s 筆。' % (wn(x['tx7']), x['tx_pct'], wn(x['tx365']) if x['tx365'] else '—', ymd(x['tx_max'][0]), wn(x['tx_max'][1])),
                  'About %s a day (7-day average), the %dth percentile since 2012; %s a year ago, with a high of %s on %s.' % (n0(x['tx7']), x['tx_pct'], n0(x['tx365']) if x['tx365'] else '—', n0(x['tx_max'][1]), x['tx_max'][0])),
                 ('每筆手續費', 'Fee per transaction', '$%.2f' % x['fpt'], '$%.2f' % x['fpt'], 'neu',
                  '平均每筆付 $%.2f（一年前 $%.2f），第 %d 百分位；手續費只佔礦工收入 %.2f%%。筆數多、付得少，多半是便宜的小額交易（銘文、整理零錢），不是搶著上鏈的真需求。' % (x['fpt'], x['fpt365'] or 0, x['fpt_pct'], x['fsh']),
                  'An average of $%.2f per transaction ($%.2f a year ago), the %dth percentile; fees are only %.2f%% of miner revenue. Many transactions paying little are mostly cheap small ones (inscriptions, consolidating change), not demand competing for block space.' % (x['fpt'], x['fpt365'] or 0, x['fpt_pct'], x['fsh'])),
                 ('轉帳量', 'Transfer volume', '$%.0fB' % x['tv'], '$%.0fB' % x['tv'], 'neu',
                  '每天約 %.0f 億美元（7 日平均），第 %d 百分位；扣掉已公布的交易所搬家（%s）後 %.0f 億，第 %d 百分位。轉帳量是地址層級，交易所整理錢包也會算進去。' % (x['tv'] * 10, x['tv_pct'], mvz, x['tvx'] * 10, x['tvx_pct']),
                  'About $%.0fB a day (7-day average), the %dth percentile; $%.0fB after removing announced exchange wallet moves (%s), the %dth. It is address-level, so exchanges reorganising wallets count too.' % (x['tv'], x['tv_pct'], x['tvx'], mve, x['tvx_pct']))]
        hz_ = '交易筆數在 2012 年以來第 %d 百分位，但每筆手續費只有 $%.2f（第 %d 百分位）：鏈上很忙，付費意願卻不高，「筆數創高＝需求強」這個說法要打折。' % (x['tx_pct'], x['fpt'], x['fpt_pct'])
        he_ = 'Transactions are at the %dth percentile since 2012, but the fee per transaction is only $%.2f (%dth percentile): the chain is busy, yet few are paying up, so "record transactions = strong demand" needs a discount.' % (x['tx_pct'], x['fpt'], x['fpt_pct'])
        mvk = [dict(d=near(d)[0], v=near(d)[5], col='c5', up=1, zh='%s 搬家 %s 萬顆' % (md(d), '%.1f' % (b / 1e4)), en='%s move %sK' % (d[5:], format(round(b / 1e3), ','))) for d, b in x['mv'] if dn(d) >= x['rows'][0][0]]
        return dict(k='txu', zh='鏈上用量：筆數、手續費、轉帳量', en='On-chain use: transactions, fees and volume', src='Bitview · ' + md(x['date']), srce='Bitview · ' + x['date'], say=own(items, hz_, he_),
          modes=[dict(mz='交易筆數', me='Transactions', hz='每天交易筆數（7 日平均）', he='Transactions a day (7-day average)', f='n0', rows=x['rows'], p=1, rng=0,
                      ser=[ser(2, zh='交易筆數', en='Transactions', col='c3', w=1.6), ser(3, hide=1, zh='每筆平均手續費（美元）', en='Average fee per transaction (USD)', f='usd2'), ser(4, hide=1, zh='手續費佔礦工收入', en='Fees as share of miner revenue', f='p2')]),
                 dict(mz='每筆手續費', me='Fee per transaction', hz='每筆平均手續費（美元，7 日平均）', he='Average fee per transaction (USD, 7-day)', f='usd2', log=1, rows=x['rows'], p=1, rng=0,   # 2017、2024/04 的尖峰幾十到上百美元，對數軸
                      ser=[ser(3, zh='每筆平均手續費', en='Average fee per transaction', col='c5', w=1.6), ser(2, hide=1, zh='交易筆數', en='Transactions', f='n0'), ser(4, hide=1, zh='手續費佔礦工收入', en='Fees as share of miner revenue', f='p2')]),
                 dict(mz='轉帳量', me='Transfer volume', hz='每天轉帳量（十億美元，7 日平均）', he='Daily transfer volume ($B, 7-day average)', f='n1', rows=x['rows'], p=1, rng=365,
                      ser=[ser(5, zh='轉帳量', en='Transfer volume', col='k2', w=1.2), ser(6, zh='扣掉已公布的交易所搬家', en='Excluding announced exchange moves', col='c3', w=1.7)], marks=mvk,
                      leg=[['c5', '已公布的交易所內部搬家', 'Announced exchange wallet moves', 'ring']])],
          dz='這是什麼：比特幣鏈上每天有多少筆交易、每筆平均付多少手續費、一共轉了多少錢（都是 7 日平均）。常有人說「鏈上交易筆數創新高、價格卻在低點」是看多的背離，這張把筆數和付費意願放在一起看。'
             '怎麼看：先看筆數，再切到「每筆手續費」（對數軸）；筆數多但每筆付得少，代表多半是便宜的小額交易。「轉帳量」視圖，灰線是全部，青線扣掉交易所公布過的內部搬家（黃圈）。'
             '要保留的地方：資料是地址層級（Bitview），不是把同一個人的地址歸在一起的實體資料；轉帳量含交易所和託管自己的整理，只扣得掉有公布的那幾次。只作讀值。',
          de='What it is: how many transactions the Bitcoin chain carries each day, the average fee paid per transaction and the total value moved (all 7-day averages). "Record transactions while price sits at a low" is often called a bullish divergence; this puts the count next to willingness to pay. '
             'How to read it: start with the count, then switch to "Fee per transaction" (log scale); many transactions each paying little mostly means cheap small ones. The "Transfer volume" view: the grey line is everything, the teal line removes announced exchange wallet moves (yellow circles). '
             'Caveats: the data is address-level (Bitview), not entity-adjusted; transfer volume includes exchanges and custodians reorganising, and only announced moves can be removed. A reading only.')

    def c_ssro():   # 2026-12-01 使用者看了貝格先生引用的 Glassnode「SSR Oscillator」後說「加這個指標」（ssr_osc.py）
        x = (f.get('stables') or {}).get('ssr')
        if not x or len(x.get('rows') or []) < 300: return NA('ssro', '穩定幣供應比率（SSR）震盪指標', 'Stablecoin Supply Ratio (SSR) Oscillator', '穩定幣供應比率（flows.stables.ssr）', 'the stablecoin supply ratio (flows.stables.ssr)')
        from say_data import own
        s2 = lambda v: ('%+.2f' % v).replace('-', '−'); p0 = lambda v: ('%+.0f%%' % v).replace('-', '−'); b, bb, s0, s1 = x['base90'], x['blue90'], x['s0'], x['s1']
        bad0 = [e for e in x['x0'] if e['r90'] is not None and e['r90'] < 0]
        where = '藍區（比近 200 天便宜）' if x['blue'] else '紅區（比近 200 天貴）'; wheree = 'the blue zone (cheaper than the past 200 days)' if x['blue'] else 'the red zone (dearer than the past 200 days)'
        return dict(k='ssro', zh='穩定幣供應比率（SSR）震盪指標', en='Stablecoin Supply Ratio (SSR) Oscillator', hz='SSR 在自己 200 天通道裡的位置（幾個標準差）', he='SSR within its own 200-day band (standard deviations)',
          f='s2', rows=x['rows'], p=1, rng=0, src='CoinMetrics · DefiLlama · {d}',
          ser=[ser(2, zh='SSR 震盪指標', en='SSR Oscillator', t='sign', base=0, hi='dn', lo='c4', w=1.6)],
          refs=[dict(v=0, col='k2', solid=1), dict(v=2, col='k2', zh='+2 通道上緣', en='+2 upper band'), dict(v=-2, col='k2', zh='−2 通道下緣', en='−2 lower band')],
          leg=[['c4', '藍：比近 200 天便宜（穩定幣相對多）', 'Blue: cheaper than the past 200 days (more stablecoins relative to BTC)', 'line'], ['dn', '紅：比近 200 天貴', 'Red: dearer than the past 200 days', 'line']],
          say=own([('現在', 'Now', s2(x['v']), s2(x['v']), 'neu', '在%s已經 %d 天；30 天前 %s，近一年在 %s 到 %s 之間。' % (where, x['run'], s2(x['v30']), s2(x['lo365']), s2(x['hi365'])), 'In %s for %d days; %s thirty days ago, between %s and %s over the past year.' % (wheree, x['run'], s2(x['v30']), s2(x['lo365']), s2(x['hi365']))),
                   ('剛轉藍之後', 'After turning blue', '%d / %d' % (s0['up'], s0['n']), '%d / %d' % (s0['up'], s0['n']), 'neu', '由紅轉藍 90 天後上漲的次數，中位數 %s；但 %s。任一天 %d%%、%s。' % (p0(s0['med']), '、'.join('%s 那次 %s' % (e['d'][:7].replace('-', '/'), p0(e['r90'])) for e in bad0), b['upp'], p0(b['med'])),
                    'Rises 90 days after turning from red to blue, median %s; but %s. Any day: %d%%, %s.' % (p0(s0['med']), ', '.join('%s in %s' % (p0(e['r90']), e['d'][:7]) for e in bad0), b['upp'], p0(b['med']))),
                   ('藍區的日子', 'Blue-zone days', '%d%%' % bb['upp'], '%d%%' % bb['upp'], 'neu', '90 天後上漲的比例，中位數 %s；和任一天（%d%%）差不多。跌得更深（穿過 −1、−2）也沒有比較好。' % (p0(bb['med']), b['upp']), 'Share up 90 days later, median %s, about the same as any day (%d%%). Deeper readings (below −1 or −2) did no better.' % (p0(bb['med']), b['upp']))],
                  'SSR 震盪指標 %s，在%s；穩定幣相對 BTC 變多了，但過去在藍區的日子，之後漲跌和平常差不多。' % (s2(x['v']), where), 'The SSR Oscillator is %s, in %s: stablecoins are larger relative to BTC, but blue-zone days have historically done about as well as any other day.' % (s2(x['v']), wheree)),
          dz=('這是什麼：SSR（穩定幣供應比率）＝ BTC 市值 ÷ 美元穩定幣總市值。數字低，代表場邊的穩定幣相對 BTC 多，能買的比較多；數字高則相反。震盪指標看的是 SSR 在自己近 200 天布林通道（200, 2）裡的位置：（今天的 SSR − 200 天平均）÷ 200 天標準差，±2 就是通道上下緣。'
              '怎麼看：小於 0（藍）是比近 200 天便宜，大於 0（紅）是比近 200 天貴；上面的價格線跟著塗色。這是中期的相對位置，不是週期底部指標。'
              '要保留的地方：回測（%s 起）：由紅轉藍 %d 次，90 天後 %d 次上漲、中位數 %s，但有 %d 次跌了 19%%–42%%；藍區的日子整體 %d%% 上漲，和任一天的 %d%% 差不多；穿過 −1、−2 也沒有比較好。短期也一樣：指標高低和之後 7、14、30 天漲跌的排序相關只有 0.01–0.03，最貴的 +2 以上反而 30 天後漲得最多（價格在漲，SSR 才會變高，是順勢不是便宜）。穩定幣用 DefiLlama 全部美元穩定幣，和 Glassnode 的名單不同，數值不會完全一樣。只作讀值。') % (x['since'][:7].replace('-', '/'), s0['n'], s0['up'], p0(s0['med']), len(bad0), bb['upp'], b['upp']),
          de=('What it is: SSR (Stablecoin Supply Ratio) = BTC market cap ÷ total USD stablecoin market cap. A low SSR means more stablecoins on the sidelines relative to BTC, with more buying power; a high SSR the reverse. The oscillator places SSR within its own 200-day Bollinger band (200, 2): (today\'s SSR − 200-day mean) ÷ 200-day standard deviation, so ±2 are the band edges. '
              'How to read it: below 0 (blue) is cheaper than the past 200 days, above 0 (red) dearer; the price line above takes the same colours. It is a medium-term relative position, not a cycle-bottom signal. '
              'Caveats: backtest since %s: turning from red to blue %d times, %d rose 90 days later with a median of %s, but %d fell 19–42%%; blue-zone days overall rose %d%% of the time, about the same as any day (%d%%); readings below −1 or −2 did no better. Short horizons are no different: the rank correlation with returns over the next 7, 14 and 30 days is only 0.01–0.03, and readings above +2 did best over 30 days (SSR rises because price is rising, so that is momentum, not cheapness). Stablecoins are all USD stablecoins from DefiLlama, a different list from Glassnode\'s, so values will not match exactly. A reading only.') % (x['since'][:7], s0['n'], s0['up'], p0(s0['med']), len(bad0), bb['upp'], b['upp']))

    def c_stab():   # 顏色：drawFlowCharts 裡 #c-stab 的 oxPane（30 天增減 split:[up, down]＝增加綠、減少紅）
        x = f.get('stables'); m = {r[0]: r[1] for r in (x or {}).get('rows') or []}; rows = []
        for d, v in sorted(m.items()):   # 照現有網站：30 天前那一筆（前後差兩天內都算）
            b = next((m[d - k] for k in (30, 31, 29, 32, 28) if m.get(d - k)), None)
            if b: rows.append([d, round((v / b - 1) * 100, 2), round(v - b, 1)])   # 第 2 欄：30 天增減的金額（十億美元），給「金額」視角
        if len(rows) < 2: return NA('stab', '穩定幣總供給', 'Total stablecoin supply', '穩定幣流通量（flows.stables）', 'the stablecoin supply series (flows.stables)')
        tot = x.get('usd_b')
        hz_ = '30 天增減' + ('（總量 %s 億美元）' % format(int(round(tot * 10)), ',') if tot else ''); he_ = '30-day change' + (' (total $%.0fB)' % tot if tot else '')
        umk = runmarks(rows, 2, 60, 5, lambda r: '')   # 金額視角的圓圈：同樣是每一段連續增加或減少的最大值，至少 50 億美元才標
        for q in umk: q['zh'] = ym(q['d']) + ' ' + mi('%+.0f' % (q['v'] * 10)) + ' 億'; q['en'] = ym(q['d']) + ' ' + mi('%+.1f' % q['v']).replace('+', '+$').replace('−', '−$') + 'B'
        LG = [['up', '增加：場外美元變多', 'Rising: more dollars on the sidelines', 'box'], ['dn', '減少：場外美元萎縮', 'Falling: sidelined dollars shrinking', 'box']]
        def dl_mode():   # 2026-12-06 使用者看 30 天線往上轉，問「是資金回流，還是只是走得少了」、「有每天的值可以看嗎」：每天增減的柱子（增加綠、減少紅）加 7 日平均線
            dd_ = (x or {}).get('daily') or {}; dr = dd_.get('rows') or []
            if len(dr) < 60: return []
            z = dr[-1]; d7 = dd_.get('d7'); up, n14 = dd_.get('up14'), dd_.get('n14')
            b1 = lambda v: ('+' if v > 0 else '−' if v < 0 else '') + '%.1f 億' % abs(v * 10); b1e = lambda v: ('+' if v > 0 else '−' if v < 0 else '') + '$%.2fB' % abs(v)
            a30 = [r[1] for r in dr if r[0] > z[0] - 30]; a7 = [r[1] for r in dr if r[0] > z[0] - 7]; avg = lambda a: sum(a) / len(a) if a else 0
            return [dict(mz='每天', me='Daily', hz='當天增減', he='Daily change', f='usdB1', rng=365, rows=dr, hero=0,
                         ser=[ser(1, zh='當天增減', en='Daily change', t='bar'), ser(2, zh='7 日平均', en='7-day average', col='ink', w=1.6)],
                         leg=LG + [['ink', '7 日平均', '7-day average', 'line']],
                         dz=('這是什麼：每天的穩定幣流通量減前一天，柱子綠色是當天增加、紅色是減少；那條線是 7 日平均。日期是收盤日（DefiLlama 標在 00:00 的值算前一天）。'
                             '怎麼看：30 天增減往上轉，可能是錢真的回來，也可能只是流出變慢，或 30 天前流出最多的那幾天剛好移出計算範圍；看這裡的柱子就分得出來。柱子連續轉綠、7 日平均站上 0，才算回流。'
                             '現在：%s 當天 %s；近 7 天合計 %s（平均每天 %s），近 30 天平均每天 %s；近 %d 天裡 %d 天增加。'
                             '要保留的地方：單日數字會受發行商一次性的鑄造或銷毀影響，常常隔天又反過來，看 7 日平均比較穩。') % (
                               md(day(z[0]).isoformat()), b1(z[1]), b1(d7 if d7 is not None else sum(a7)), b1(avg(a7)), b1(avg(a30)), n14 or 0, up or 0),
                         de=('What it is: each day\'s stablecoin supply minus the day before; green bars are increases, red decreases; the line is the 7-day average. Dates are close days (DefiLlama\'s 00:00 value counts for the day before). '
                             'How to read it: when the 30-day change turns up, the money may really be coming back, or outflows may just have slowed, or the heaviest outflow days of 30 days ago may simply have dropped out of the window; these bars tell them apart. It counts as money returning only when the bars stay green and the 7-day average is above 0. '
                             'Now: %s on %s; %s over the last 7 days (%s a day), %s a day over 30 days; %d of the last %d days were up. '
                             'Caveats: single days swing with one-off mints or burns by issuers, often reversed the next day, so the 7-day average is steadier.') % (
                               b1e(z[1]), day(z[0]).strftime('%b ') + str(day(z[0]).day), b1e(d7 if d7 is not None else sum(a7)), b1e(avg(a7)), b1e(avg(a30)), up or 0, n14 or 0))]
        def tb_mode():   # 2026-11-18 使用者要求（Glassnode 週報：穩定幣在美債殖利率上升時縮減；規則見 page.html ㊲ 第二個縱軸）：穩定幣 90 天增減 vs 3 個月美債殖利率 90 天變化（倒過來畫）
            import bisect, math
            tb = (f.get('tbill') or {}).get('rows') or []
            if len(tb) < 500: return []
            T = {dn(r[0]): r[1] for r in tb}; tk = sorted(T)
            def tat(d_):
                i = bisect.bisect_right(tk, d_) - 1; return T[tk[i]] if i >= 0 and d_ - tk[i] <= 5 else None
            r3 = []
            for d_, v_ in sorted(m.items()):
                b_ = next((m[d_ - k] for k in (90, 89, 91, 88, 92, 87, 93) if m.get(d_ - k)), None); t1, t0 = tat(d_), tat(d_ - 90)
                if b_ and t1 is not None and t0 is not None and d_ >= dn('2022-01-01'): r3.append([d_, round((v_ / b_ - 1) * 100, 2), round((t1 - t0) * 100)])
            if len(r3) < 200: return []
            nx, last = [], -999
            for r_ in r3:
                if r_[0] - last >= 90: nx.append(r_); last = r_[0]
            def corr(a_, b_):
                ma, mb = sum(a_) / len(a_), sum(b_) / len(b_); c_ = sum((x - ma) * (y - mb) for x, y in zip(a_, b_))
                return c_ / math.sqrt(sum((x - ma) ** 2 for x in a_) * sum((y - mb) ** 2 for y in b_))
            cr = corr([r_[1] for r_ in nx], [-r_[2] for r_ in nx]); ag = sum((r_[1] < 0) == (r_[2] > 0) for r_ in r3) * 100 / len(r3); z = r3[-1]
            f['_staby'] = dict(ag=round(ag), cr=round(cr, 2), s90=z[1], y90=z[2], n=len(nx))   # 2026-12-07 拆成自己的卡（layout.py）：讀數和看法用
            return [dict(mz='對美債殖利率', me='vs T-bill yield', hz='90 天增減', he='90-day change', f='ps2', rng=0, rows=r3,
                         ser=[ser(1, zh='穩定幣 90 天增減', en='Stablecoins, 90-day change', t='sign', base=0, w=1.5), ser(2, y2=1, inv=1, f='sbp', zh='3 個月美債殖利率 90 天變化（倒過來）', en='3-month T-bill yield, 90-day change (inverted)', col='ink', w=1.4)],
                         leg=LG[:1] + LG[1:] + [['ink', '3 個月美債殖利率的 90 天變化，倒過來畫（往下＝殖利率上升），刻度在左邊', '3-month T-bill yield, 90-day change, inverted (down = yields rising), scale on the left', 'line']],
                         dz='穩定幣不付利息，發行商拿著背後的美債賺殖利率；殖利率往上走時，有人會把穩定幣換成美債或貨幣基金。這張圖把穩定幣的 90 天增減，和 3 個月美債殖利率的 90 天變化（倒過來畫、刻度在左邊）放在一起。'
                            '2022 年起兩條同方向的日子約 %.0f%%，每 90 天取一點的相關係數 %.2f：殖利率是其中一個原因，但加密市場自己的需求也在推。現在穩定幣 90 天 %s，殖利率 90 天 %s 個基點。資料：穩定幣是 DefiLlama，殖利率是 FRED（DTB3）。只作讀值。' % (
                              ag, cr, ('%+.1f%%' % z[1]).replace('-', '−'), ('%+d' % z[2]).replace('-', '−')),
                         de='Stablecoins pay their holders nothing while issuers earn the yield on the bills behind them, so when yields climb some holders swap stablecoins for bills or money market funds. This chart sets the 90-day change in stablecoins against the 90-day change in the 3-month T-bill yield (inverted, scale on the left). '
                            'Since 2022 the two have moved the same way on about %.0f%% of days, with a correlation of %.2f on non-overlapping 90-day points: yields are one driver, crypto demand is another. Now stablecoins are %s over 90 days and the yield is %s basis points. Data: stablecoins from DefiLlama, yields from FRED (DTB3). A reading only.' % (
                              ag, cr, ('%+.1f%%' % z[1]).replace('-', '−'), ('%+d' % z[2]).replace('-', '−')))]
        return dict(k='stab', zh='穩定幣總供給', en='Total stablecoin supply',
          modes=[dict(mz='百分比', me='Percent', hz=hz_, he=he_, f='ps2', rows=thin([r[:2] for r in rows], 1), ser=[ser(1, zh='30 天增減', en='30-day change', t='sign', base=0, w=1.5)], marks=runmarks(rows, 1, 60, 2, lambda r: ym(r[0]) + ' ' + pc(r[1], 1)), leg=LG),
                 dict(mz='金額', me='Dollars', hz=hz_, he=he_, f='usdB', rows=thin([[r[0], r[2]] for r in rows], 1), ser=[ser(1, zh='30 天增減', en='30-day change', t='sign', base=0, w=1.5)], marks=umk, leg=LG)] + dl_mode() + tb_mode(),
          dz='全部美元穩定幣流通量的 30 天增減，可以切換看百分比或金額。穩定幣是加密市場裡等著進場的美元：增加代表場外的錢變多，減少代表在萎縮。圓圈是每一段連續增加或減少期間的最大值。總量一直在變大，同樣的金額在幾年前佔的比例高得多，所以跨年比較看百分比，講當下少了多少錢看金額。',
          de='The 30-day change in all US-dollar stablecoins in circulation, as a percentage or in dollars. Stablecoins are the dollars waiting on the sidelines of crypto: a rise means more of them, a fall means they are shrinking. Circles mark the extreme of each run of growth or contraction. Total supply keeps growing, so the same dollar amount was a much bigger share a few years ago: compare across years in percent, and use dollars for how much has left right now.')

    def c_etf20():   # 2026-11-12 新圖（舊版沒有）：近 20 個交易日合計淨流量。顏色照全站規則：流入綠、流出紅；流出段落線和它下面的底色用紅
        from say_data import own
        x = f.get('etf20')
        if not has(x, 'rows', 60): return NA('etf20', '現貨 ETF 近 20 個交易日合計', 'Spot ETF 20-session net flow', 'ETF 近 20 個交易日合計（flows.etf20）', 'the 20-session ETF flow sum (flows.etf20)')
        pxm = {r[0]: r[2] for r in (f.get('cb_premium') or {}).get('rows') or [] if len(r) > 2 and r[2]}
        rows = [[r[0], r[1], pxm.get(r[0])] for r in x['rows']]; th = x['th']; v = x['sum']; d1 = x['date']
        bn = ben = lambda m: ('−' if m < 0 else '+' if m > 0 else '') + '$' + format(abs(int(round(m))), ',') + 'M'   # 和卡片上的大數字同一個寫法（百萬美元）
        ymz = lambda s: '%s/%s' % (s[:4], s[5:7])
        past = [q for q in x['stretches'] if not q.get('open') and q['n'] >= 3]; cur = next((q for q in x['stretches'] if q.get('open')), None)
        aft = []   # 每一段結束後 30 天的漲跌（結束＝合計回到門檻以上的前一個交易日）
        ds = sorted(pxm)
        for q in past:
            b = dn(q['b']); p0 = pxm.get(b); p1 = next((pxm[d] for d in ds if d >= b + 30), None)
            aft.append(None if not p0 or not p1 or ds[-1] < b + 30 else (p1 / p0 - 1) * 100)
        ok = [a for a in aft if a is not None]
        lst_z = '、'.join('%s 最深 %s' % (ymz(q['min_d']), bn(q['min'])) for q in past); lst_e = ', '.join('%s to %s' % (ymz(q['min_d']), ben(q['min'])) for q in past)
        now_z = '近 20 個交易日合計淨%s %s（到 %s）。' % ('流入' if v >= 0 else '流出', bn(abs(v))[1:], md(d1))
        now_e = 'Net %s of %s over the last 20 sessions (through %s). ' % ('inflow' if v >= 0 else 'outflow', ben(abs(v))[1:], md(d1))
        if cur: now_z += '%s 起低於 %s，算進入一段流出，到今天第 %d 個交易日。' % (md(cur['a']), bn(th), cur['n']); now_e += 'It fell below %s on %s, which starts an outflow stretch; this is session %d.' % (ben(th), md(cur['a']), cur['n'])
        else: now_z += '高於流出段落線 %s，不在流出段落裡。' % bn(th); now_e += 'Above the outflow-stretch line of %s; not in a stretch.' % ben(th)
        items = [('現在', 'Now', bn(v), ben(v), 'down' if cur else 'up' if v > 0 else 'neu', now_z, now_e)]
        if past:
            pz = '上市以來合計低於 %s 的流出有 %d 段（只有一兩天的不算）：%s。' % (bn(th), len(past), lst_z) + ('這一段目前 %s，比它們都淺。' % bn(cur['min']) if cur and cur['min'] > max(q['min'] for q in past) else '')
            pe = 'Since launch the sum has run below %s in %d stretches (ignoring one- or two-day dips): %s. ' % (ben(th), len(past), lst_e) + ('This one is at %s so far, shallower than all of them. ' % ben(cur['min']) if cur and cur['min'] > max(q['min'] for q in past) else '')
            if ok:
                pz += '每一段結束後 30 天的漲跌：%s，好壞都有；只有 %d 段，不能當訊號。' % ('、'.join(pc(a) for a in ok), len(ok))
                pe += 'The 30 days after each ended: %s, a mixed record; only %d cases, so not a signal.' % (', '.join(pc(a) for a in ok), len(ok))
            items.append(('和過去的流出比', 'Against past outflows', '%d 段' % len(past), '%d stretches' % len(past), 'neu', pz, pe))
        fv = f.get('etf_fvr'); fmode = []   # 2026-11-19 第二個檢視：淨流入佔成交（近 30 個交易日淨流量 ÷ 成交額；和 Glassnode 的 ETF 淨流入成交比對得上）
        if has(fv, 'rows', 60):
            sp = lambda a: ('%+.1f%%' % a).replace('-', '−'); lo = fv['lo60']; u = fv['v']
            fz = '近 30 個交易日成交 %s 億美元，淨%s約佔 %.1f%%（到 %s）。比上市以來 %.0f%% 的日子%s；近 60 天最低是 %s 的 %s，5 個交易日前是 %s。這個比例跟著過去一個多月的價格走，和之後漲跌的關係很弱，只作讀值。' % (
                format(int(round(fv['vol_musd'] / 100)), ','), '流入' if u >= 0 else '流出', abs(u), md(fv['date']), 100 - fv['pct_own'] if u < 0 else fv['pct_own'], '低' if u < 0 else '高', md(lo['d']), sp(lo['v']), sp(fv['prev5']))
            fe = 'Over the last 30 sessions the ETFs traded $%sB, and net %s came to about %.1f%% of that (through %s). %s than on %.0f%% of days since launch; the 60-day low was %s on %s, and five sessions ago it was %s. The ratio tracks the past month or so of price and says little about what comes next; a reading only.' % (
                format(int(round(fv['vol_musd'] / 1000)), ','), 'inflow' if u >= 0 else 'outflow', abs(u), md(fv['date']), 'Lower' if u < 0 else 'Higher', 100 - fv['pct_own'] if u < 0 else fv['pct_own'], sp(lo['v']), md(lo['d']), sp(fv['prev5']))
            v5 = fv.get('vol5')
            if v5:   # 2026-12-22 成交熱不熱：只說高低，不表態（回測低量和高量之後的漲跌差別不穩）
                hot = '偏冷清' if v5['pct1y'] <= 25 else '偏熱' if v5['pct1y'] >= 75 else '不算冷也不算熱'; hoe = 'on the quiet side' if v5['pct1y'] <= 25 else 'on the busy side' if v5['pct1y'] >= 75 else 'neither quiet nor busy'
                fz += '最近 5 個交易日成交 %s 億美元，前 5 天是 %s 億；近一年有 %d%% 的時間比現在低，%s。' % (format(int(round(v5['musd'] / 100)), ','), format(int(round(v5['prev'] / 100)), ','), v5['pct1y'], hot)
                fe += ' The last 5 sessions traded $%.1fB, against $%.1fB in the 5 before; %d%% of the past year was lower, so %s.' % (v5['musd'] / 1000, v5['prev'] / 1000, v5['pct1y'], hoe)
            items.append(('淨流入佔成交', 'Net flow / volume', sp(u), sp(u), 'down' if u < 0 else 'up', fz, fe))
            fmode = [dict(mz='佔成交', me='Share of volume', hz='近 30 個交易日淨流入佔成交額', he='30-session net flow as a share of volume', f='pct1', rows=[[r[0], r[1], pxm.get(r[0])] for r in fv['rows']], p=2, hero=0,
                          ser=[ser(1, zh='淨流入佔成交', en='Net flow / volume', t='sign', base=0, w=1.5)], refs=[dict(v=0, col='k2', solid=1, zh='0：進出一樣多', en='0: inflows equal outflows')], zones=[], marks=[],
                          leg=[['up', '淨流入', 'Net inflow', 'box'], ['dn', '淨流出', 'Net outflow', 'box']])]
        # 2026-12-12 Codex 檢視第三批（使用者「做新功能」）：「ETF 今天流出，為何 20 日合計反而改善？」第三個檢視拆開每天的變化：
        #   合計的變化＝今天新納入的一天 − 移出的 20 個交易日前那一天。柱子是變化，兩條線是新納入的那一天和被移出的那一天。只說明合計怎麼變，不拿來預測漲跌
        cg = x.get('chg') or []
        if not cg:   # 舊資料沒有 chg：用最近 60 個交易日的單日流量自己拆（約 40 天）
            E_ = [e for e in f.get('etf') or [] if not e.get('partial')]
            cg = [[dn(E_[i]['d']), round(E_[i]['musd'] - E_[i - 20]['musd'], 1), E_[i]['musd'], E_[i - 20]['musd'], dn(E_[i - 20]['d'])] for i in range(20, len(E_))]
        cmode = []
        if len(cg) >= 20:
            z = cg[-1]; ymd0 = lambda n: (dt.date(1970, 1, 1) + dt.timedelta(int(n))).isoformat(); dz0, oz0 = md(ymd0(z[0])), md(ymd0(z[4]))
            opp = [r for r in cg if (r[2] < 0) != (r[1] < 0) and r[2] != 0 and r[1] != 0]; o1 = sum(1 for r in opp if r[2] < 0); o2 = len(opp) - o1
            cz = '%s 新納入 %s，移出 %s 的 %s，所以 20 日合計%s %s。' % (dz0, bn(z[2]), oz0, bn(z[3]), '改善' if z[1] > 0 else '變差' if z[1] < 0 else '沒變', bn(abs(z[1]))[1:] if z[1] else '')
            ce = '%s added %s and dropped %s from %s, so the 20-session sum %s by %s.' % (dz0, ben(z[2]), ben(z[3]), oz0, 'improved' if z[1] > 0 else 'worsened' if z[1] < 0 else 'held', ben(abs(z[1]))[1:])
            cz += '這 %d 個交易日裡，有 %d 天當天流出、合計反而改善，%d 天當天流入、合計反而變差：被移出的那一天比今天還大。這是在拆合計怎麼變，不拿來預測漲跌。' % (len(cg), o1, o2)
            ce += ' In these %d sessions, %d days had an outflow yet the sum improved, and %d had an inflow yet it worsened: the day dropped was bigger than the day added. This explains how the sum moves; it is not a forecast.' % (len(cg), o1, o2)
            items.append(('今天合計怎麼變', 'How the sum moved today', bn(z[1]), ben(z[1]), 'neu', cz, ce))
            cmode = [dict(mz='變化來源', me='What moved it', hz='20 日合計今天的變化（新納入 − 移出）', he='Change in the 20-session sum (added − dropped)', f='usdM', rows=[[r[0], r[1], r[2], r[3], pxm.get(r[0])] for r in cg], p=4, hero=0, rng=120,
                          ser=[ser(1, zh='合計的變化', en='Change in the sum', t='bar', w=1), ser(2, zh='新納入的一天', en='Day added', col='c4', w=1.3), ser(3, zh='被移出的一天（20 個交易日前）', en='Day dropped (20 sessions back)', col='k2', w=1.1, dash='3 3')],
                          refs=[dict(v=0, col='k2', solid=1)], zones=[], marks=[],
                          leg=[['up', '合計改善', 'Sum improved', 'box'], ['dn', '合計變差', 'Sum worsened', 'box']])]
        thz = '流出段落線 ' + bn(th); the = 'Outflow-stretch line ' + ben(th)
        return dict(k='etf20', zh='現貨 ETF 近 20 個交易日合計', en='Spot ETF 20-session net flow', hz='近 20 個交易日合計淨流量', he='Net flow over the last 20 sessions', f='usdM', rows=rows, p=2, hero=0, rng=1095,
          ser=[ser(1, zh='近 20 個交易日合計', en='20-session net flow', t='sign', base=0, w=1.5)],
          refs=[dict(v=0, col='k2', solid=1), dict(v=th, col='dn', zh=thz, en=the)],
          zones=[dict(lo=None, hi=th, col='dn', zh='在流出段落裡', en='In an outflow stretch', nz='流出段落線', ne='the outflow-stretch line')],
          marks=[dict(d=dn(q['min_d']), v=q['min'], col='dn', up=0, zh='%s %s' % (ymz(q['min_d']), bn(q['min'])), en='%s %s' % (ymz(q['min_d']), ben(q['min']))) for q in past],
          leg=[['up', '合計淨流入', 'Net inflow', 'box'], ['dn', '合計淨流出', 'Net outflow', 'box'], ['dn', '圓圈：每一段流出最深的那一天', 'Circles: the deepest day of each outflow stretch', 'ring']],
          **({'modes': [dict(mz='合計', me='Sum')] + fmode + cmode} if fmode or cmode else {}),
          src='CoinMarketCap · ' + md(d1) + (' · Yahoo' if fmode else ''), srce='CoinMarketCap · ' + md(d1) + (' · Yahoo' if fmode else ''), say=own(items, now_z, now_e),
          dz='美國現貨 ETF 每個交易日的淨流量，往回加 20 個交易日（大約一個月）。單日的流量很跳，加起來才看得出這一段是在進還是在出。合計低於 %s 算一段流出；圓圈是過去每一段最深的那一天。資料從 2024 年 1 月 ETF 上市起，來源是 CoinMarketCap 的逐檔數字（只算美國現貨 ETF）。流出段落只有幾段，只作讀值。' % bn(th) + ('「佔成交」檢視把近 30 個交易日的淨流量除以同期的成交額：成交裡有多少留下來變成淨買（正）或淨賣（負）。ETF 的成交規模一直在變大，用比例跨年比較公平。它和淨流量合計幾乎同步（相關係數 0.94），水位跟著過去一個多月的價格走；回測 2024 年到現在，從 0 以下快速回升只出現過 4 次，之後 3 次漲、1 次跌，不能當訊號。成交額是 Yahoo 各檔的成交量乘當天均價。' if fmode else ''),
          de='Daily net flow of the US spot ETFs, summed over the last 20 sessions (about a month). Single days jump around; the sum shows whether money is coming in or leaving over a stretch. A sum below %s counts as an outflow stretch; circles mark the deepest day of each past one. Data starts with the ETF launch in January 2024 and comes from CoinMarketCap\'s per-fund figures (US spot ETFs only). There have been only a few stretches; a reading only.' % ben(th) + (' The "Share of volume" view divides the 30-session net flow by the dollar volume traded over the same sessions: how much of the trading stayed behind as net buying (positive) or net selling (negative). ETF trading has grown a lot, so the ratio compares fairer across years. It moves almost in step with the flow sum (correlation 0.94) and tracks the past month or so of price; since 2024 a fast rebound from below zero has happened only 4 times, followed by 3 rises and 1 fall, so it is not a signal. Volume is each fund\'s Yahoo share volume times the day\'s average price.' if fmode else ''))

    # ════ 4. 大戶與長期持有者 ════
    wh = o.get('whales') or {}
    COH = {'lt1': ('散戶 <1 BTC', 'Shrimp <1 BTC'), '1_10': ('1–10 BTC', 'Crabs 1–10 BTC'), '10_100': ('10–100 BTC', 'Fish 10–100 BTC'), '100_1k': ('鯊魚 100–1K', 'Sharks 100–1K'), '1k_10k': ('鯨魚 1K–10K', 'Whales 1K–10K'), 'ge10k': ('≥10K', '≥10K')}

    def _whcyc():   # 2026-12-16 長文 session 轉使用者的問題「散戶買、大戶賣不是頂部才有嗎」：歷次牛頂、熊底前後各層在做什麼（pipeline/whale_cyc.py），做成 whale 卡的檢視（規則 ㊻）
        # 2026-12-17 長文 session 轉使用者看了配圖「前兩張看不太懂，體現不出結論」：每個檢視有自己的一句結論（mode 的 say 蓋掉卡片那句）；
        #   頂前後只畫亮這一輪、起點改頂部當天歸零、線上直接標三段；1–10 顆的頂前後換成「小戶」（1 顆以下、1–10 顆，熊底和深跌低點標值）
        x = wh.get('cyc')
        if not x or not x.get('cycles') or len(x.get('full') or []) < 200: return {}
        if 'rank100' not in x or 'pk' not in x['cycles'][-1]['t100']: return {}
        # 舊格式（沒有 tiers）時第一個檢視退回卡片本身的近一年   # 2026-12-16 舊格式的 latest.json（#421 合併後、下一次收集前）會讓建站當掉：沒有新欄位就先不出這幾個檢視
        CY = x['cycles']; cu = CY[-1]; pv = CY[:-1]; dN = cu['day_now']
        w1 = lambda v: mi('%+.1f 萬顆' % (v / 1e4)); k1 = lambda v: mi('%+.0fK BTC' % (v / 1e3)); wa = lambda v: '%.1f 萬' % (abs(v) / 1e4); ka = lambda v: '%.0fK' % (abs(v) / 1e3)
        yz = lambda s_: s_[:7].replace('-', '/')
        IT = lambda kz, ke, vz, ve, dz, de, hm='', hme='': dict(kz=kz, ke=ke, vz=vz, ve=ve, tone='neu', dz=dz, de=de, view=0, cz='', ce='', **(dict(hm=hm, hme=hme) if hm else {}))   # hm＝讀數那一列的粗體結論
        YT30 = ['縱軸：每天往前 30 天的增減（萬顆），0 以上＝那 30 天在加', 'Y-axis: change over the prior 30 days (BTC); above 0 = adding']   # 2026-12-17 長文 session：兩種畫法要寫清楚縱軸，檢視名也跟著檢視走
        SAY = lambda sz, se, items: dict(sz=sz, se=se, items=items, hz=[], he=[], own=1)
        mk = [dict(d=dn(t), v=p, on='p', col='c5', up=1, zh='頂 ' + yz(t), en='Top ' + t[:7]) for t, p in x['tops']] + \
             [dict(d=dn(b), v=p, on='p', col='c4', up=0, zh=('低點（暫定）' if b == x['bottoms'][-1][0] and cu['bot'] == b else '底 ' + yz(b)),
                   en=('Low (provisional)' if b == x['bottoms'][-1][0] and cu['bot'] == b else 'Bottom ' + b[:7])) for b, p in x['bottoms']]
        mk = [m for m in mk if m['d'] >= x['full'][0][0]]
        mk1 = mk + [dict(d=dn(e['b']), v=e['v30'], col='k2', up=1, zh='搬 %.0f 萬' % (e['sw'] / 1e4), en='%.0fK moved' % (e['sw'] / 1e3)) for e in x['swap_eps'] if e['b'] >= '2012-01-01'] + \
              [dict(d=dn(e['d']), v=e['v30'], col='k2', up=0) for e in x['swap100']]
        # ── 各層一張圖（2026-12-17 使用者：「30 天變化應該是一張圖吧？不同的群體只是不同的線而已」；取代原本的近一年、全部歷史、小戶三個檢視）──
        #   圖例開關各條線（tog）、顆數／佔該層 % 切換（units）；大數字、讀數照開著的線在網頁上算（tst）。網址 &on=lt1,t1&u=1&rg=0 可以指定
        eps = [e for e in x['swap_eps'] if e['b'] >= '2012-01-01']; e18 = next((e for e in eps if e['a'][:4] == '2018'), None); el = eps[-1] if eps else None
        exz = '、'.join(s_ for s_ in [('%s 前後一週約 %.0f 萬顆' % (yz(e18['a']), e18['sw'] / 1e4)) if e18 else '', ('%s 一天約 %.0f 萬顆' % (ymd(el['a']), el['sw'] / 1e4)) if el and el is not e18 else ''] if s_)
        exe = ', '.join(s_ for s_ in [('about %.0fK BTC over a week around %s' % (e18['sw'] / 1e3, e18['a'][:7])) if e18 else '', ('about %.0fK in one day on %s' % (el['sw'] / 1e3, el['a'])) if el and el is not e18 else ''] if s_)
        tv = x.get('tiers') or {}; tier = None
        if tv.get('rows') and tv.get('st'):
            TNM = [('lt1', '1 顆以下', 'Under 1 BTC', 'c4', 0), ('t1', '1–10 顆', '1–10 BTC', 'c3', 0), ('t10', '10–100 顆', '10–100 BTC', 'c5', 0), ('t100', '100–1K 顆', '100–1K BTC', 'ac', 0), ('g1k', '1K 以上合計', '1K+ combined', 'k2', 1)]
            sr = [ser(2 + i_, cu=7 + i_, id=k_, zh=z_, en=e_, col=cl_, w=1.9 if k_ == 't100' else 1.3, **(dict(dash='4 3') if ds_ else {})) for i_, (k_, z_, e_, cl_, ds_) in enumerate(TNM)]
            r0 = tv['rows'][0][0]
            tmk = [m for m in mk if m['d'] >= r0] + \
                  [dict(d=dn(e['b']), v=e['v30'], vu=e.get('v30p'), s='g1k', col='k2', up=1, zh='搬 %.0f 萬' % (e['sw'] / 1e4), en='%.0fK moved' % (e['sw'] / 1e3)) for e in eps if dn(e['b']) >= r0] + \
                  [dict(d=dn(e['d']), v=e['v30'], vu=e.get('v30p'), s='t100', col='k2', up=0) for e in x['swap100'] if dn(e['d']) >= r0]
            tier = dict(mz='各層 30 日', me='Tiers, 30-day', f='btc', rows=tv['rows'], p=1, rng=365, hero=3, src='Bitview · {d}', ser=sr, refs=[dict(v=0, col='k2', solid=1)], marks=tmk,
                        tog=1, hpri=['t100', 'g1k', 'lt1', 't1', 't10'], units=[['顆數', 'BTC', 'btc'], ['佔該層 %', '% of tier', 'ps2']], tst=tv['st'], tsince=tv['since'], lowd=1,
                        ytu=[YT30, ['縱軸：每天往前 30 天的增減，佔那一層 30 天前持幣的 %；0 以上＝那 30 天在加', 'Y-axis: change over the prior 30 days as a share of the tier\'s holdings 30 days earlier; above 0 = adding']],
                        dz='這是什麼：依地址餘額分層（1 顆以下、1–10 顆、10–100 顆、100–1K 顆，1K 顆以上三層合計），每一層每天往前 30 天淨增減了多少，上面是價格，歷次牛頂和熊底標在價格線上。'
                           '怎麼看：點圖例可以開關每一條線，刻度跟著開著的線重算；「顆數」「佔該層 %%」切換單位。小層一個月只動幾千到幾萬顆，用顆數會被大層壓平，換成佔那一層持幣的 %% 才比得出各層加減得多兇。只開一兩條線時，熊底那天之前 30 天的值會標在線上。大數字和讀數照開著的線自動算。'
                           '為什麼 1K 以上合在一起：交易所和託管常在 1K–10K、10K–100K、100K 以上三層之間搬錢包（%s），分開看會一層大增、一層大減，合在一起才互相抵掉；「搬 N 萬」是三層之間互換 20 萬顆以上的那幾段。100–1K 線上的灰點是這層和 1K–10K 方向相反、金額差不多的單日互換，那幾天的跳動多半不是買賣。'
                           '要保留的地方：1 顆以下＝長短期持有者供給合計扣掉 1 顆以上各層，交易所提幣給用戶也會算進來；一個地址不等於一個人；沒有回測說哪一層加減之後價格怎麼走。只作讀值。' % exz,
                        de='What it is: addresses grouped by balance (under 1, 1–10, 10–100 and 100–1K BTC, plus the three tiers above 1K combined), showing how much each tier gained or shed over the prior 30 days, with price above and past bull tops and bear lows marked on the price line. '
                           'How to read it: click the legend to switch lines on and off; the scale follows the lines that are on. "BTC" and "%% of tier" switch units: small tiers move only thousands to tens of thousands of coins a month and flatten next to the big ones, so the share of each tier\'s own holdings shows how hard each is adding or cutting. With one or two lines on, the 30-day value before each bear low is labelled on the line. The big number and the reading follow the lines that are on. '
                           'Why the 1K+ tiers are combined: exchanges and custodians often move coins between the 1K–10K, 10K–100K and 100K+ tiers (%s), so taken apart one tier jumps and another drops; combined, the moves cancel. "N moved" marks stretches where 200K+ BTC swapped among those tiers. Grey dots on the 100–1K line are days when that tier and 1K–10K moved by similar amounts in opposite directions; those jumps are mostly not buying or selling. '
                           'Caveats: under 1 BTC is long- plus short-term holder supply minus every tier from 1 BTC up, so exchange withdrawals to users count too; an address is not a person; there is no backtest of what price did after any tier added or cut. A reading only.' % exe)
        # ── 頂前後：100–1K（只畫亮這一輪，頂部當天歸零）。2026-12-17 標註和讀數改成每天照規則算：頂前半年、頂後最高那天、最高點到今天，不寫死某一天的結論 ──
        a = cu['t100']; pre, pk, pkk, aft = a['pre'], a['pk'], a['pk_k'], a['after']; drop = aft - pk
        hasPk = pk > 0 and 0 < pkk < dN - 7   # 頂後有比頂部那天高、而且高點不是這幾天
        ser_a = [dict(zh=yz(c['top']) + ' 頂', en=c['top'][:7] + ' top', col='k2', faint=1, w=1, op=.45, rows=c['t100']['rows']) for c in pv] + \
                [dict(zh='這一輪（%s 頂）' % yz(cu['top']), en='This cycle (%s top)' % cu['top'][:7], col='ac', w=3, op=1, rows=a['rows'])]
        amk = [dict(x=0, y=0, col='ac', zh='頂前半年 %s' % w1(pre), en='%s in the half-year before' % k1(pre))]
        if hasPk: amk.append(dict(x=pkk, y=pk, col='ac', zh='頂後最高 %s（%s）' % (w1(pk), md(a['pkd'])), en='Post-top high %s (%s)' % (k1(pk), a['pkd'][5:])))
        if hasPk and drop < 0:
            mid = next((r for r in a['rows'] if r[0] >= pkk + (dN - pkk) // 2), a['rows'][-1])   # 標籤放在高點到今天的中間，不壓到線尾的名字
            amk.append(dict(x=mid[0], y=mid[1], col='dn', zh='最高點到今天 %s' % w1(drop), en='%s since that high' % k1(drop)))
        pvz = '、'.join('%s %s' % (c['top'][:4], w1(c['t100']['pre']).replace(' 萬顆', '')) for c in pv); most = pv and pre > max(c['t100']['pre'] for c in pv)
        az = '100–1K 顆在頂前半年加了 %s顆%s。' % (wa(pre), '，比前幾輪都多（%s 萬）' % pvz if most else '（前幾輪 %s 萬）' % pvz if pv else '')
        ae = 'The 100–1K BTC tier added %s BTC in the half-year before the top%s. ' % (ka(pre), ', more than any past cycle' if most else '')
        if hasPk:
            az += '頂後最高在 %s（頂後第 %d 天），比頂部那天多 %s顆，那段價格多在 %.1f–%.1f 萬美元；%s。' % (md(a['pkd']), pkk, wa(pk), a['pk_lo'] / 1e4, a['pk_hi'] / 1e4, '之後到今天 %s' % w1(drop) if drop < 0 else '之後沒有吐回')
            ae += 'Its post-top high came on %s (day %d), %s above the top day, with price mostly $%.0fK–$%.0fK; %s. ' % (a['pkd'][5:], pkk, ka(pk), a['pk_lo'] / 1e3, a['pk_hi'] / 1e3, '%s since then' % k1(drop) if drop < 0 else 'nothing given back since')
        az += '頂到今天（頂後第 %d 天）合計 %s。' % (dN, w1(aft)); ae += 'From the top to today (day %d) the net is %s.' % (dN, k1(aft))
        ahm = ('頂後到今天還多 %s，頂前加的 %s沒有吐' % (wa(aft), wa(pre)), 'Still %s above the top day; the %s added before it is intact' % (ka(aft), ka(pre))) if aft >= 0 else \
              ('頂後到今天少了 %s，頂前加的 %s還剩 %s' % (wa(aft), wa(pre), wa(pre + aft)), 'Down %s since the top; %s of the %s added before it remains' % (ka(aft), ka(pre + aft), ka(pre))) if pre + aft > 0 else \
              ('頂後到今天少了 %s，比頂前加的 %s還多' % (wa(aft), wa(pre)), 'Down %s since the top, more than the %s added before it' % (ka(aft), ka(pre)))
        bigd = hasPk and drop < 0
        algn = dict(mz='頂前後：100–1K 顆', me='Around tops: 100–1K BTC', zh='100–1K 顆：頂部前後的持幣變化', en='100–1K BTC holders around cycle tops',
                    yt=['縱軸：從頂部當天起累計的增減（萬顆）；頂部左邊是頂前，0 以上＝比頂部那天多', 'Y-axis: cumulative change from the top day (BTC); left of the top is before it, above 0 = more than on the top day'],
                    hz='100–1K 顆，頂後最高點到今天' if bigd else '100–1K 顆，頂到今天', he='100–1K BTC, since the post-top high' if bigd else '100–1K BTC, top to today',
                    hs=dict(v=drop if bigd else aft, f='btc'), src='Bitview · {d}', say=SAY(az, ae, [IT('頂到今天', 'Top to today', w1(aft), k1(aft), az, ae, *ahm)]),
                    xy=dict(xk='days', f='btc', z0=['頂', 'Top', 'top'], series=ser_a, ref=dict(v=0, col='k2', zh='頂部當天的持幣量', en='Holdings on the top day'),
                            vl=[dict(x=dN, col='k2', zh='今天 第 %d 天' % dN, en='Today, day %d' % dN)], marks=amk,
                            leg=[['ac', '這一輪', 'This cycle', 'line'], ['k2', '細淡線：%s' % '、'.join(yz(c['top']) + ' 頂' for c in pv), 'Faint lines: ' + ', '.join(c['top'][:7] + ' top' for c in pv), 'line']]),
                    dz='這是什麼：100–1K 顆這一層的持幣量，以每一輪牛頂當天為 0：頂部左邊從低往上走到 0，爬的高度就是頂前半年加了多少；頂部右邊在 0 上面是頂後又加，往下掉是吐回。'
                       '怎麼看：亮的粗線是這一輪，線上標了頂前半年加了多少、頂後最高那天、最高點到今天（每天照資料重算）；細淡線是前幾輪，現在是頂後第 %d 天（「今天」那條直線）。'
                       '要保留的地方：只有四輪；一個地址不等於一個人，交易所和託管搬錢包也會讓線一天跳幾萬顆（「各層 30 日」檢視 100–1K 線上的灰點）。只作讀值，沒有回測。' % dN,
                    de='What it is: the 100–1K BTC tier\'s holdings with each bull top set to 0. Left of the top the line climbs to 0, and the climb is what the tier added in the half-year before; right of the top, above 0 means it kept adding, and a drop means coins given back. '
                       'How to read it: the bright thick line is this cycle, labelled with the half-year before the top, the post-top high and the change from that high to today (recomputed daily); faint lines are past cycles. Today is day %d after the top (the "Today" line). '
                       'Caveats: only four cycles; an address is not a person, and exchanges or custodians moving wallets can jump the line by tens of thousands of coins in a day (grey dots on the 100–1K line in the Tiers view). A reading only, not backtested.' % dN)
        # ── 歷次對照 ──
        def lrow(c):
            a_, b_, g_ = c['t100'], c['t1'], c['g1k']; now = c['now']
            return row('%s 頂（$%s）' % (yz(c['top']), format(round(c['top_px']), ',')), '%s top ($%s)' % (c['top'][:7], format(round(c['top_px']), ',')), w1(a_['pre']), ve=k1(a_['pre']), col='up' if a_['pre'] > 0 else 'dn',
                       nz='100–1K 顆頂前 180 天 %s，%s %s，熊市裡最差的 30 天 %s（%s）· 1–10 顆頂前 %s、之後 %s · 1K 以上合計頂前 %s、之後 %s' % (
                           w1(a_['pre']), '頂到今天' if now else '頂到底', w1(a_['after']), w1(a_['w30']), ymd(a_['w30d']), w1(b_['pre']), w1(b_['after']), w1(g_['pre']), w1(g_['after'])),
                       ne='100–1K BTC: %s in the 180 days before the top, %s %s, worst 30 days in the bear %s (%s) · 1–10 BTC: %s before, %s after · 1K+ combined: %s before, %s after' % (
                           k1(a_['pre']), 'top to today' if now else 'top to bottom', k1(a_['after']), k1(a_['w30']), a_['w30d'], k1(b_['pre']), k1(b_['after']), k1(g_['pre']), k1(g_['after'])))
        b1x = max(CY, key=lambda c: c['t1']['pre'])
        lz = '這一輪頂前半年 100–1K 顆加了 %s顆，前幾輪是 %s 萬；頂前小地址（1–10 顆）加最多的是 %s 那一輪（%s）。' % (wa(cu['t100']['pre']), pvz, yz(b1x['top']), w1(b1x['t1']['pre']))
        le = 'Before this top the 100–1K BTC tier added %s; past cycles: %s. The cycle where small addresses (1–10 BTC) added most before the top was %s (%s).' % (ka(cu['t100']['pre']), ', '.join('%s %s' % (c['top'][:4], k1(c['t100']['pre'])) for c in pv), b1x['top'][:7], k1(b1x['t1']['pre']))
        lst = dict(mz='歷次對照', me='Cycle by cycle', zh='各層地址：歷次牛頂前後', en='Address tiers around each bull top', hz='這一輪頂前 180 天，100–1K 顆增加', he='100–1K BTC added in the 180 days before this top', hs=dict(v=cu['t100']['pre'], f='btc'), src='Bitview · {d}',
                   list=dict(rows=[lrow(c) for c in reversed(CY)]), say=SAY(lz, le, [IT('這一輪頂前半年', 'This cycle, half-year before the top', w1(cu['t100']['pre']), k1(cu['t100']['pre']), lz, le, *(('這一輪頂前 100–1K 顆加了 %s顆，是歷輪最多' % wa(cu['t100']['pre']), 'The most the 100–1K tier has added before any top') if pv and cu['t100']['pre'] > max(c['t100']['pre'] for c in pv) else ('',)))]),
                   dz='這是什麼：每一輪牛頂前 180 天，各層地址淨增加多少，頂到熊底（這一輪是頂到今天）又變了多少，加上熊市裡 30 天減最多的一次。大字是 100–1K 顆頂前 180 天的增減，小字是其他數字。'
                      '要保留的地方：一個地址不等於一個人；1K 以上三層合在一起算，三層之間搬錢包會互相抵掉。只作讀值。',
                   de='What it is: for each bull top, how much each address tier added in the 180 days before it, how much changed from the top to the bear low (to today for this cycle), and the worst 30 days in the bear. The large figure is the 100–1K BTC tier\'s change before the top; the small print has the rest. '
                      'Caveats: an address is not a person; the three tiers above 1K are combined so wallet moves among them cancel. A reading only.')
        return dict(modes=([tier] if tier else [dict(mz='近一年', me='Last year')]) + [algn, lst])

    def c_whale():   # 顏色：drawWhale（鯊魚 100–1K s4→c5、鯨魚 1K–10K s1→c3、≥10K s3→c4、零軸 ink-3→k2）
        if not has(wh): return NA('whale', '各層地址 30 日淨變化', 'Holdings change by address tier, 30 days', '依地址餘額分層的持幣量（onchain.whales）', 'holdings by address tier (onchain.whales)')
        rows = [[r[0], r[1], r[2], r[3], None if r[1] is None or r[2] is None else r[1] + r[2]] for r in wh['rows']]
        return dict(k='whale', zh='各層地址 30 日淨變化', en='Holdings change by address tier, 30 days', hz='持有 100 到 1 萬顆的地址，30 天合計', he='Addresses holding 100–10K BTC, 30-day total', f='btc', rows=rows, hero=3,
          ser=[ser(1, zh='鯊魚 100–1K', en='Sharks 100–1K', col='c5', w=1.5), ser(2, zh='鯨魚 1K–10K', en='Whales 1K–10K', col='c3', w=1.5), ser(3, zh='≥10K', en='≥10K', col='c4', w=1.4), ser(4, hide=1, t='sign', f='btc')],
          refs=[dict(v=0, col='k2', solid=1)], **_whcyc(),
          dz='依地址餘額分層，各層 30 天增減了多少顆。一個地址不等於一個人，一萬顆以上多半是交易所和託管；錢包整理也會讓幣在分層之間移動，所以看 30 天以上的方向，不看單日的跳動。',
          de='Addresses grouped by balance, showing how many BTC each tier gained or shed over 30 days. One address is not one person, and the 10K-plus tier is mostly exchanges and custodians; wallet reshuffles also move coins between tiers, so read the direction over 30 days or more, not single-day jumps.')

    def c_whalet():   # 現有網站 whalePanel 的表格：增加綠、減少紅、持平灰
        co = [c for c in wh.get('cohorts') or [] if c.get('key') in COH]
        if not co: return NA('whalet', '各層地址的持幣變化', 'Holdings by address tier', '依地址餘額分層的持幣量（onchain.whales.cohorts）', 'holdings by address tier (onchain.whales.cohorts)')
        by = {c['key']: c for c in co}; big = sum((by.get(k) or {}).get('chg30') or 0 for k in ('100_1k', '1k_10k')); leg = wh.get('leg_start') or ''
        tone = lambda v: 'up' if v > 0 else 'dn' if v < 0 else 'k2'
        def one(c):
            v = c.get('chg30') or 0
            return row(COH[c['key']][0], COH[c['key']][1], sn(v) + ' 顆', ve=sn(v) + ' BTC', col=tone(v), bar=c.get('pct30'), mk=50,
                       nz='持幣 %.0f 萬顆 · 7 天 %s · 90 天 %s · 這一段以來 %s' % (c['btc'] / 1e4, sn(c.get('chg7') or 0), sn(c.get('chg90') or 0), sn(c.get('since_leg') or 0)),
                       ne='Holds %.2fM BTC · 7d %s · 90d %s · this leg %s' % (c['btc'] / 1e6, sn(c.get('chg7') or 0), sn(c.get('chg90') or 0), sn(c.get('since_leg') or 0)))
        return dict(k='whalet', zh='各層地址的持幣變化', en='Holdings by address tier', hz='持有 100 到 1 萬顆的地址，30 天合計', he='Addresses holding 100–10K BTC, 30-day total', hs=dict(v=big, f='btc'),
          list=dict(rows=[one(c) for c in reversed(co)]),
          dz='每一層地址 30 天的淨增減，橫條是這個數字在近 4 年的百分位，直線是中間值 50。下面小字是持幣量，和 7 天、90 天、這一段行情（%s 起）以來的增減。' % ymd(leg),
          de='Each tier\'s 30-day net change; the bar is that figure\'s percentile over the past four years, with the tick at 50. The small print gives holdings and the change over 7 days, 90 days and since this leg began (%s).' % leg)

    def c_whcorr():   # 2026-11-29 使用者「鯨魚圖要加」（回覆 session 轉來、參考 Murphy 的鯨魚分群圖）：whale_corr.py；主圖三組的一年滾動相關，另外兩個檢視是清單
        x = wh.get('corr')
        if not x or len(x.get('rows') or []) < 100: return NA('whcorr', '各層地址：跟著漲，還是逢低買？', 'Address tiers: buying strength or dips?', '各層地址和價格的相關（onchain.whales.corr）', 'tier-vs-price correlation (onchain.whales.corr)')
        from say_data import own
        c2 = lambda v: '—' if v is None else ('%+.2f' % v).replace('-', '−'); yrs = x['years']; y1 = yrs[-1]; nw = x['now']; ud = x['ud']['cur']; e = x.get('etf')
        by = {t['key']: t for t in x['yearly']}; ub = {t['key']: t for t in ud['tiers']}
        ccol = lambda v: 'k2' if v is None or abs(v) < .1 else 'c4' if v > 0 else 'c3'
        yr_z = lambda t: ' · '.join('%d %s' % (y, c2(v)) for y, v in zip(yrs[:-1], t['c'][:-1])); yr_e = yr_z
        rows_y = [row(COH[k][0], COH[k][1], c2(by[k]['c'][-1]), ve=c2(by[k]['c'][-1]), col=ccol(by[k]['c'][-1]), bar=min(100, abs(by[k]['c'][-1] or 0) / .6 * 100),
                      nz='前幾年：' + yr_z(by[k]), ne='Earlier: ' + yr_e(by[k])) for k in reversed(list(COH)) if k in by]
        rows_u = [row(COH[k][0], COH[k][1], '漲 %s／跌 %s' % (sn(ub[k]['up']), sn(ub[k]['dn'])), ve='Up %s / down %s' % (sn(ub[k]['up']), sn(ub[k]['dn'])),
                      col='c4' if ub[k]['up'] > ub[k]['dn'] else 'c3', nz='上漲週中位數 %s 顆、下跌週 %s 顆' % (sn(ub[k]['up']), sn(ub[k]['dn'])), ne='Median %s BTC in up weeks, %s in down weeks' % (sn(ub[k]['up']), sn(ub[k]['dn'])))
                  for k in reversed(list(COH)) if k in ub]
        if e and e.get('up') is not None:
            rows_u.append(row('ETF 週淨流量', 'ETF weekly net flow', '漲 %s／跌 %s' % (sn(e['up']), sn(e['dn'])), ve='Up %s / down %s' % (sn(e['up']), sn(e['dn'])), col='ink',
                              nz='美國現貨 ETF，換成顆。和 1 萬顆以上那層的週變化相關 %s（%s 起 %d 週）' % (c2(e['corr']), e['since'][:7].replace('-', '/'), e['n']),
                              ne='US spot ETFs in BTC. Correlation with the 10K+ tier\'s weekly change: %s (%d weeks since %s)' % (c2(e['corr']), e['n'], e['since'][:7])))
        mid_up = ub['100_1k']['up'] > ub['100_1k']['dn']; big_dn = ub['ge10k']['dn'] > ub['ge10k']['up']
        sz = '一年滾動相關：100–1K 顆 %s、1 萬顆以上 %s、100 顆以下 %s。中型大戶跟著價格加減，最大那層反著走。' % (c2(nw['mid']), c2(nw['big']), c2(nw['small']))
        se = '52-week correlation: 100–1K BTC %s, 10K+ %s, under 100 BTC %s. Mid-size holders add and trim with price; the largest tier moves the other way.' % (c2(nw['mid']), c2(nw['big']), c2(nw['small']))
        ez = ('和 ETF 週淨流量的相關是 %s（%s），ETF 流入的週這層反而減少，不是「託管層跟著 ETF 走」。' % (c2(e['corr']), '、'.join('%d 年 %s' % (q['y'], c2(q['c'])) for q in e['years']))) if e else ''
        ee = ('Its correlation with weekly ETF flows is %s (%s): in ETF inflow weeks this tier tends to shrink, so it is not a custody tier tracking ETFs. ' % (c2(e['corr']), ', '.join('%s in %d' % (c2(q['c']), q['y']) for q in e['years']))) if e else ''
        card = dict(k='whcorr', zh='各層地址：跟著漲，還是逢低買？', en='Address tiers: buying strength or dips?', hz='100–1K 顆和價格的一年滾動相關', he='100–1K BTC tier vs price, 52-week correlation',
          f='s2', rows=x['rows'], p=1, rng=0, hero=1, src='Bitview · {d}',
          ser=[ser(2, zh='100 顆以下', en='Under 100 BTC', col='c3', w=1.2, op=.8), ser(3, zh='100–1K 顆', en='100–1K BTC', col='ac', w=1.9), ser(4, zh='1 萬顆以上', en='10K+ BTC', col='c4', w=1.3, dash='4 3')],
          refs=[dict(v=0, col='k2', solid=1)],
          say=own([('100–1K 顆', '100–1K BTC', c2(nw['mid']), c2(nw['mid']), 'neu', '%d 年至今 %s；上漲週中位數 %s 顆、下跌週 %s 顆。' % (y1, c2(by['100_1k']['c'][-1]), sn(ub['100_1k']['up']), sn(ub['100_1k']['dn'])),
                    '%s so far in %d; median %s BTC in up weeks, %s in down weeks.' % (c2(by['100_1k']['c'][-1]), y1, sn(ub['100_1k']['up']), sn(ub['100_1k']['dn']))),
                   ('1 萬顆以上', '10K+ BTC', c2(nw['big']), c2(nw['big']), 'neu', ('%d 年起都是負的；' % 2024 if all((v or 0) < 0 for v in by['ge10k']['c'][2:]) else '') + ez,
                    ee)], sz, se),
          dz=('這是什麼：每一層地址（依錢包裡有多少顆分層）每週的持幣變化，和同一週價格的漲跌，算相關係數。正的是「價格漲的那幾週這層在加、跌的那幾週在減」，也就是跟著漲；負的是「跌的那幾週在加」，也就是逢低買。'
              '怎麼看：主圖是一年（52 週）滾動的相關，三條線是 100 顆以下合計（細線）、100–1K 顆（橘線）、1 萬顆以上（虛線），0 是橫線。另外兩個檢視：「分年」看每一層每一年的相關，「漲跌週分開」看上漲週和下跌週各加減多少，最後一列附 ETF。'
              '要保留的地方：這是同一週的相關，不是預測，沒有回測說翻正或翻負之後價格怎麼走；一年的週數只有 52 個，相關 0.3 上下只說明一小部分。地址不等於人，1 萬顆以上多半是交易所和託管，換錢包也會讓幣在層之間移動。只作讀值。'),
          de=('What it is: each address tier\'s weekly change in holdings (tiers by how many coins a wallet holds), correlated with the same week\'s price change. Positive means the tier adds in up weeks and trims in down weeks, buying strength; negative means it adds in down weeks, buying dips. '
              'How to read it: the main chart is the rolling 52-week correlation for three groups: under 100 BTC combined (thin), 100–1K BTC (orange) and 10K+ BTC (dashed), with 0 as the line across. Two more views: "By year" gives every tier\'s correlation each year, and "Up vs down weeks" shows how much each tier added or trimmed, with ETFs in the last row. '
              'Caveats: these are same-week correlations, not forecasts; there is no backtest of what price does after a sign flip, and a correlation around 0.3 over 52 weeks explains only a little. Addresses are not people: the 10K+ tier is mostly exchanges and custodians, and wallet reshuffles move coins between tiers. A reading only.'))
        card['modes'] = [dict(mz='一年滾動', me='Rolling 52 weeks'),
          dict(mz='分年', me='By year', hz='%d 年至今，各層和價格的相關' % y1, he='Correlation with price by tier, %d so far' % y1, hs=dict(v=by['100_1k']['c'][-1], f='s2'), notag=1, src='Bitview · {d}',
               list=dict(rows=rows_y),
               dz='每一列是一層地址：大字是 %d 年到現在（%d 週）的相關，長條長度是相關的大小（0.6 填滿），顏色分正負：正的跟著漲、負的逢低買，不到 0.1 是灰色；下面一行是 %d 年起每一年的值。同一層在不同年份會翻正負，所以不要拿一年的值當成那一層的個性。只作讀值。' % (y1, x['nwk_cur'], yrs[0]),
               de='Each row is a tier: the large figure is the correlation for %d so far (%d weeks); the bar length is the size of the correlation (full at 0.6) and its colour the sign: positive buys strength, negative buys dips, under 0.1 grey; the line below gives each year from %d. The same tier can flip sign from year to year, so one year is not its character. A reading only.' % (y1, x['nwk_cur'], yrs[0])),
          dict(mz='漲跌週分開', me='Up vs down weeks', hz='%d 年，上漲週和下跌週各層加減多少（中位數，顆）' % y1, he='%d: median weekly change by tier in up and down weeks (BTC)' % y1, hs=dict(v=ub['100_1k']['up'], f='btc'), notag=1, src='Bitview · CoinMarketCap · {d}',
               list=dict(rows=rows_u),
               dz='今年 %d 個上漲週、%d 個下跌週，分開算每一層週變化的中位數。顏色和「分年」一樣：青色是上漲週加得比下跌週多（跟著漲），藍色是下跌週加得比較多（逢低買）。最後一列是美國現貨 ETF 的週淨流量（換成顆），拿來對照 1 萬顆以上那層：%s只作讀值。' % (ud['n_up'], ud['n_dn'], ez),
               de='This year has %d up weeks and %d down weeks; each tier\'s median weekly change is computed separately. Colours match the By year view: teal means it added more in up weeks (buying strength), blue more in down weeks (buying dips). The last row is US spot ETF weekly net flow in BTC, to compare with the 10K+ tier: %sA reading only.' % (ud['n_up'], ud['n_dn'], ee))]
        return card

    def c_supliq():   # 顏色：drawOc 的 ocCol（OC_KIND 裡 illiquid-supply、highly-liquid-supply 都是 s3→c4）
        vz = o.get('viz') or {}; MD = [('illiquid-supply', '非流動性供給', 'Illiquid supply'), ('highly-liquid-supply', '高流動性供給', 'Highly liquid supply')]
        PR = {'illiquid-supply': dict(ud=['跌價中有人囤', 'Hoarding into the drop', '價格跌、很少動的錢包裡的幣反而增加：有人在低價收進來放著，浮動籌碼變少。分類是估算的，會事後修正。', 'Price fell while coins in rarely-spending wallets rose: someone is buying low and holding, so less float. The classification is an estimate and is revised later.'],
                                      du=['漲時囤幣流出', 'Hoards released on the rise', '價格漲、非流動性供給反而減少：原本囤著的幣拿出來賣，或移到常交易的錢包。', 'Price rose while illiquid supply fell: hoarded coins are being sold or moved to wallets that trade often.']),
              'highly-liquid-supply': dict(ud=['跌時流動籌碼變多', 'More float in the drop', '價格跌、常交易的錢包裡的幣反而增加：可交易、可能被賣出的籌碼變多。', 'Price fell while coins in frequently-trading wallets rose: more float that could be sold.'],
                                           du=['漲時流動籌碼變少', 'Less float on the rise', '價格漲、常交易的錢包裡的幣反而減少：籌碼被收走，上方的賣壓比較輕。', 'Price rose while highly liquid supply fell: float is being absorbed, so less supply overhead.'])}   # ⑮ 5 數字並排：一升一降各代表什麼（2026-12-06）
        modes = [dict(mz=zh, me=en, rows=vz[k]['rows'], hz=zh + '（顆）', he=en + ' (BTC)', pr=PR[k], ser=[ser(1, zh=zh, en=en, col='c4', w=1.7)]) for k, zh, en in MD if has(vz.get(k))]
        if not modes: return NA('supliq', '流動性供給', 'Supply by liquidity', '非流動性和高流動性供給（onchain.viz）', 'illiquid and highly liquid supply (onchain.viz)')
        from say_data import own   # 2026-11-15 舊版這兩張是單獨的面板，沒有接到讀值；直接寫 30 天變化
        def sl30(k, zh, en):
            r = vz[k]['rows']; z = r[-1]; a = next((x for x in reversed(r) if x[0] <= z[0] - 30), r[0]); d = z[1] - a[1]
            wz = lambda v: ('%.0f' % (v / 1e4)) if abs(v) >= 1e5 else ('%.1f' % (v / 1e4)); sg_ = lambda v: ('+' if v >= 0 else '−') + wz(abs(v))
            return (zh, en, '%s 萬顆' % wz(z[1]), '%.2fM BTC' % (z[1] / 1e6), 'neu', '30 天%s %s 萬顆（%s%.1f%%）。' % ('增加' if d >= 0 else '減少', wz(abs(d)), '+' if d >= 0 else '−', abs(d) / a[1] * 100),
                    '%s %sK BTC over 30 days (%s%.1f%%).' % ('Up' if d >= 0 else 'Down', format(int(round(abs(d) / 1e3)), ','), '+' if d >= 0 else '−', abs(d) / a[1] * 100)), d
        its = [sl30(k, zh, en) for k, zh, en in MD if has(vz.get(k))]; dd_ = {it[0][0]: it[1] for it in its}
        sq = ('非流動性供給 30 天%s、高流動性供給%s' % ('增加' if dd_.get('非流動性供給', 0) >= 0 else '減少', '增加' if dd_.get('高流動性供給', 0) >= 0 else '減少'),
              'Illiquid supply %s over 30 days, highly liquid supply %s' % ('up' if dd_.get('非流動性供給', 0) >= 0 else 'down', 'up' if dd_.get('高流動性供給', 0) >= 0 else 'down')) if len(dd_) == 2 else ('', '')
        return dict(k='supliq', zh='流動性供給', en='Supply by liquidity', f='btc0', modes=modes, say=own([it[0] for it in its], sq[0], sq[1]),
          dz='依錢包的花費習慣分類。非流動性供給是長期不動的錢包持有的幣，增加代表囤幣、浮動籌碼變少；高流動性供給是常在交易的錢包持有的幣，增加代表可交易的籌碼變多。分類是估算的，會事後修正。',
          de='Coins classified by how their wallets spend. Illiquid supply sits in wallets that rarely spend; a rise means hoarding and less float. Highly liquid supply sits in wallets that trade often; a rise means more tradable float. The classification is an estimate and is revised later.')

    def c_whstrip():   # 2026-11-12 新圖（舊版沒有）：各層地址 7 日持幣變化的熱力條。只有方向色：增加綠、減少紅，深淺是幅度
        from say_data import own
        st = wh.get('strip')
        if not st or not st.get('tiers') or len(st.get('days') or []) < 60: return NA('whstrip', '各層地址 7 日持幣變化', '7-day balance change by wallet tier', '各層地址的 7 日變化（onchain.whales.strip）', 'the 7-day change by wallet tier (onchain.whales.strip)')
        NM = {'ge10k': ('≥10K BTC', '≥10K BTC'), '1k_10k': ('1K–10K BTC', '1K–10K BTC'), '100_1k': ('100–1K BTC', '100–1K BTC'), '10_100': ('10–100 BTC', '10–100 BTC'), '1_10': ('1–10 BTC', '1–10 BTC'), 'lt1': ('小於 1 BTC', 'Below 1 BTC')}
        rows = [dict(zh=NM[t['key']][0], en=NM[t['key']][1], s=t['s'], p=t['p'], now=t['now']) for t in st['tiers'] if t['key'] in NM]
        up = [t for t in st['tiers'] if (t['now'] or 0) > 0]; dnn = [t for t in st['tiers'] if (t['now'] or 0) < 0]
        nz = lambda L_, i: '、'.join(NM[t['key']][i] for t in L_) if i == 0 else ', '.join(NM[t['key']][i] for t in L_)
        p2 = lambda v: mi('%+.2f%%' % v)
        now_z = '這 7 天持幣增加的有 %d 層%s，減少的有 %d 層%s（到 %s）。' % (len(up), '（' + nz(up, 0) + '）' if up else '', len(dnn), '（' + nz(dnn, 0) + '）' if dnn else '', md(st['date']))
        now_e = '%d tiers added over the last 7 days%s and %d reduced%s (through %s). ' % (len(up), ' (' + nz(up, 1) + ')' if up else '', len(dnn), ' (' + nz(dnn, 1) + ')' if dnn else '', md(st['date']))
        big = [t for t in st['tiers'] if t['key'] in ('100_1k', '1k_10k')]
        big_z = '；'.join('%s %s，已經連續 %d 天%s' % (NM[t['key']][0], p2(t['now']), t['run'], '增加' if t['up'] else '減少') for t in big if t['now'] is not None and t['run'])
        big_e = '; '.join('%s %s, %d days of %s running' % (NM[t['key']][1], p2(t['now']), t['run'], 'adding' if t['up'] else 'reducing') for t in big if t['now'] is not None and t['run'])
        cav_z = '這是依地址餘額分層的增減，不是做過實體歸併的吸籌評分：交易所、託管整理錢包會讓幣在層之間移動，≥10K 那一層多半是交易所。看連續幾天的顏色，不看單日。'
        cav_e = 'These are changes in balances grouped by address size, not an entity-adjusted accumulation score: exchanges and custodians reshuffling wallets move coins between tiers, and the ≥10K tier is mostly exchanges. Read runs of colour, not single days.'
        items = [('現在', 'Now', '%d 增 %d 減' % (len(up), len(dnn)), '%d up, %d down' % (len(up), len(dnn)), 'neu', now_z, now_e)]
        if big_z: items.append(('大戶兩層', 'The two large tiers', p2(big[0]['now']) if big and big[0]['now'] is not None else '', p2(big[0]['now']) if big and big[0]['now'] is not None else '', 'neu', big_z + '。' + cav_z, big_e + '. ' + cav_e))
        return dict(k='whstrip', zh='各層地址 7 日持幣變化', en='7-day balance change by wallet tier', hz='這 7 天持幣增加的層數', he='Tiers that added over 7 days', hs=dict(v='%d / %d 層' % (len(up), len(rows)), ve='%d of %d' % (len(up), len(rows)), f='txt'),
          strip=dict(days=st['days'], px=st['px'], rows=rows), src='Bitview · ' + md(st['date']), srce='Bitview · ' + md(st['date']), say=own(items, now_z, now_e),
          dz='每一層地址（依餘額大小分）一條色帶，每一格是那一天往回 7 天的持幣量變化：綠是增加、紅是減少，越深代表幅度越大（和這一層自己近 4 年的 7 日變化比，到第 90 百分位就是最深）。最上面是 BTC 價格，右邊是最新的 7 日變化。' + cav_z + '只作讀值。',
          de='One band per address tier (grouped by balance). Each cell is the change in that tier\'s holdings over the 7 days to that date: green for an increase, red for a decrease, darker for a bigger move (against the tier\'s own 7-day changes over four years; the 90th percentile is the darkest). BTC price runs along the top and the latest 7-day change is on the right. ' + cav_e + ' A reading only.')

    # ════ 5. 主動買賣 ════
    def c_svd():   # 顏色：drawSv、drawSvH（主動買多綠、主動賣多紅的柱）
        x = dv.get('svd'); rs = [r for r in (x or {}).get('rows') or [] if r[1]]
        if len(rs) < 2: return NA('svd', '現貨主動買賣差（OKX）', 'Spot taker buy − sell (OKX)', 'OKX 現貨主動買賣量（deriv.svd）', 'OKX spot taker volumes (deriv.svd)')
        roll = lambda vals, n: [None if i < n - 1 else round(sum(vals[i - n + 1:i + 1]), 1) for i in range(len(vals))]
        s7 = roll([r[2] for r in rs], 7)
        modes = [dict(mz='每日', me='Daily', hz='7 天合計', he='7-day total', rows=[[r[0], r[1], r[2], s7[i]] for i, r in enumerate(rs)], p=1, hero=1,
                      ser=[ser(2, zh='每日主動買 − 賣', en='Daily taker buy − sell', t='bar'), ser(3, hide=1, t='bar', f='btc0')])]
        end = ((dt.date.fromisoformat(L['meta']['bar_date']) - dt.date(1970, 1, 1)).days + 1) * 24; hs = [h for h in x.get('hours') or [] if h[2] and h[0] < end]   # 2026-12-28 只收到收盤那天為止：白天重跑時多出來的幾小時，下一期才算
        if len(hs) >= 24:   # 橫軸是「日數」：每小時那一根放在它結束的時間，最後一小時對齊到當天日線收盤的位置
            last = hs[-1][0]; base = last // 24; s24 = roll([h[1] for h in hs], 24)
            modes.append(dict(mz='每小時', me='Hourly', hz='近 24 小時合計', he='Last 24 hours, total', rows=[[round(base - (last - h[0]) / 24.0, 4), h[2], h[1], s24[i]] for i, h in enumerate(hs)], p=1, hero=1,
                              ser=[ser(2, zh='每小時主動買 − 賣', en='Hourly taker buy − sell', t='bar'), ser(3, hide=1, t='bar', f='btc0')]))
        return dict(k='svd', zh='現貨主動買賣差（OKX）', en='Spot taker buy − sell (OKX)', f='btc0', modes=modes,
          dz='OKX 現貨用市價主動買進的量，減掉主動賣出的量（顆）。下跌時主動賣出慢慢收斂、轉成買多，代表殺跌的人變少、開始有人主動接。只有 OKX 一家，日線用 UTC+8 的日界；每小時那一頁是近 7 天，每一根放在那一小時結束的位置。',
          de='Market buys minus market sells of spot BTC on OKX. During a drop, taker selling that fades and turns to net buying means fewer people are dumping and someone has started to buy actively. OKX only; daily bars use UTC+8 days, and the hourly view covers the last 7 days with each bar placed at the end of its hour.')

    def c_tk():   # 顏色：drawTk（現貨 s1→c3、永續 s2→ac，各自的中位數虛線同色）；「比常態多買／多賣」取自 tkPanel 兩張讀數卡（≥ 中位數綠、否則紅）
        x = dv.get('taker')
        if not has(x): return NA('tk', '現貨與永續的主動買賣', 'Spot vs perpetual taker flow', '多家交易所的主動買賣量（deriv.taker）', 'multi-exchange taker volumes (deriv.taker)')
        sm = (x.get('spot') or {}).get('med'); pm = (x.get('perp') or {}).get('med'); sv = ' + '.join(x.get('spot_venues') or []); pv = ', '.join(x.get('perp_venues') or [])
        dv_ = x.get('div') or {}; dmode = []; ditem = []
        if has(dv_, 'rows', 60):   # 2026-12-12 Codex 檢視第三批：現貨與永續分歧（cz_viz._tk_div），同一批交易所 7 天主動買賣各減一年中位數。回測沒有優勢，只作讀值
            SD = dict(ps=('永續在買、現貨在賣', 'Perps buying, spot selling'), sp=('現貨在買、永續在賣', 'Spot buying, perps selling'), bs=('兩邊都比常態多賣', 'Both selling more than usual'), bb=('兩邊都比常態多買', 'Both buying more than usual'))
            bt = dv_.get('bt') or {}; b0 = (bt.get('base') or {}); k_ = dv_['side']; bk = bt.get(k_) or {}
            kb = lambda v: format(int(round(v)), ',').replace('-', '−'); sg = lambda v: '0.0%' if round(v, 1) == 0 else ('%+.1f%%' % v).replace('-', '−')
            dz_ = '截至 %s，7 天主動買減主動賣：現貨 %s 顆（一年中位數 %s，第 %s 百分位），永續 %s 顆（中位數 %s，第 %s 百分位），所以是「%s」%s。' % (md(dv_['date']), kb(dv_['s7']), kb(dv_['ms']), dv_.get('qs', '—'), kb(dv_['p7']), kb(dv_['mp']), dv_.get('qp', '—'), SD[k_][0], ('，%s 起' % md(dv_['since'])) if dv_['since'] != dv_['date'] else '，今天開始')
            de_ = 'As of %s, 7-day taker buys minus sells: spot %s BTC (one-year median %s, percentile %s), perps %s (median %s, percentile %s), so: %s%s.' % (md(dv_['date']), kb(dv_['s7']), kb(dv_['ms']), dv_.get('qs', '—'), kb(dv_['p7']), kb(dv_['mp']), dv_.get('qp', '—'), SD[k_][1].lower(), (' since %s' % md(dv_['since'])) if dv_['since'] != dv_['date'] else ', starting today')
            if bk.get('d7') and b0.get('d7') and bk.get('d30') and b0.get('d30'):
                dz_ += '2021 年 8 月起這種情況開始過 %d 次，之後 7 天中位數 %s、上漲 %d%%，30 天 %s、最差 %s；一般日子是 %s、%d%%、%s。差距很小，不能拿來猜方向。' % (bk['d7']['n'], sg(bk['d7']['med']), bk['d7']['up'], sg(bk['d30']['med']), sg(bk['d30']['worst']), sg(b0['d7']['med']), b0['d7']['up'], sg(b0['d30']['med']))
                de_ += ' Since Aug 2021 this started %d times; the next 7 days had a median of %s (up %d%%), 30 days %s (worst %s), against %s, %d%% and %s on any day. The gap is small; it does not call direction.' % (bk['d7']['n'], sg(bk['d7']['med']), bk['d7']['up'], sg(bk['d30']['med']), sg(bk['d30']['worst']), sg(b0['d7']['med']), b0['d7']['up'], sg(b0['d30']['med']))
            ditem = [('現貨與永續分歧', 'Spot vs perps split', SD[k_][0], SD[k_][1], 'neu', dz_, de_)]
            from say_data import own as _own
            evc = dict(ps='dn', sp='up')
            pz = {r[0]: r[2] for r in dv_['rows']}
            dmode = [dict(mz='7 天分歧', me='7-day split', hz='現貨減永續（7 天主動買賣的一年百分位）', he='Spot minus perps (7-day taker flow, one-year percentile)', f='n0', rows=dv_['rows'], p=1, rng=365,
                          ser=[ser(2, zh='現貨減永續', en='Spot minus perps', t='sign', base=0, w=1.5), ser(3, hide=1, zh='現貨百分位', en='Spot percentile', f='p0'), ser(4, hide=1, zh='永續百分位', en='Perps percentile', f='p0')],
                          refs=[dict(v=0, col='k2', solid=1, zh='0：兩邊一樣', en='0: both alike'), dict(v=50, col='up', zh='+50 現貨明顯比較積極', en='+50 spot clearly leads'), dict(v=-50, col='dn', zh='−50 永續明顯比較積極', en='−50 perps clearly lead')], zones=[],
                          marks=[dict(d=dn(e), v=pz.get(dn(e)), col=evc[kk], up=1 if kk == 'sp' else 0, zh=('現貨買永續賣' if kk == 'sp' else '永續買現貨賣') + ' ' + md(e), en=('Spot buys, perps sell' if kk == 'sp' else 'Perps buy, spot sells') + ' ' + md(e)) for e, kk in [x for x in dv_.get('ev') or [] if isinstance(x, list)][-6:] if pz.get(dn(e)) is not None],
                          leg=[['up', '現貨比永續積極', 'Spot leads', 'box'], ['dn', '永續比現貨積極', 'Perps lead', 'box'], ['k2', '圓點：最近六次分歧開始的那天', 'Dots: the last six days a split started', 'ring']],
                          say=_own(ditem, '%s；回測沒有優勢，只作讀值。' % SD[k_][0], '%s; no edge in the backtest, a reading only.' % SD[k_][1]),
                          dz='同一批交易所（現貨 %s，永續 %s）7 天的主動買減主動賣，各自和自己過去一年比成百分位（永續的量比現貨大很多，不能直接比顆數），再用現貨的減永續的。正的是現貨比較積極，負的是永續比較積極；一邊在中位數以上、另一邊在以下就算分歧，圓點是最近六次分歧開始的那天（綠：現貨買、永續賣；紅：永續買、現貨賣）。2021 年 8 月起回測，分歧之後 7 天和 30 天的漲跌和一般日子差不多，只說明誰在主導成交，不拿來猜方向。' % (sv.replace(' + ', '＋'), pv.replace(', ', '、')),
                          de='The same venues (spot: %s; perps: %s), 7-day taker buys minus sells, each turned into a percentile of its own past year (perp volumes dwarf spot, so raw BTC cannot be compared), then spot minus perps. Positive means spot is the keener buyer, negative means perps are; one side above its median and the other below counts as a split, and dots mark the last six days a split started (green: spot buying, perps selling; red: perps buying, spot selling). Backtested from Aug 2021, the 7 and 30 days after a split look like any other days; it shows who leads trading, not where price goes.' % (sv, pv))]
        return dict(k='tk', zh='現貨與永續的主動買賣', en='Spot vs perpetual taker flow', hz='現貨 30 天合計', he='Spot, 30-day sum', f='kbtc', rng=365, rows=thin(x['rows'], 2), p=1,
          ser=[ser(2, zh='現貨 30 天', en='Spot, 30 days', col='c3', w=1.5), ser(3, zh='永續 30 天', en='Perpetuals, 30 days', col='ac', w=1.5)],
          refs=[dict(v=0, col='k2', solid=1)] + ([dict(v=sm / 1e3, col='c3', zh='現貨的常態', en='Spot, typical')] if sm is not None else []) + ([dict(v=pm / 1e3, col='ac', zh='永續的常態', en='Perpetuals, typical')] if pm is not None else []),
          zones=[dict(lo=sm / 1e3, hi=None, col='up', zh='現貨比常態多買', en='Spot: more buying than usual', nz='現貨的常態線', ne='the typical spot level'), dict(lo=None, hi=sm / 1e3, col='dn', zh='現貨比常態多賣', en='Spot: more selling than usual')] if sm is not None else [],
          leg=[['k2', '虛線：各自的常態（中位數）', 'Dashed: each one\'s typical level (median)', 'dash']], **({'_dvm': dmode[0]} if dmode else {}),
          dz='主動買減主動賣的 30 天加總（顆）。現貨是 %s 合計，永續是 %s 的 USDT 永續合計。永續長期就是主動賣比較多，所以要和虛線（各自的中位數）比，不是看正負；現貨主導的走勢通常比永續主導的走得穩。' % (sv.replace(' + ', '＋') or '幾家交易所', pv.replace(', ', '、') or '幾家交易所'),
          de='The 30-day sum of taker buys minus taker sells (BTC). Spot is %s combined; perpetuals are the USDT contracts on %s. Perpetual taker selling runs high over time, so compare each line with its dashed median rather than with zero; moves led by spot usually hold better than ones led by perpetuals.' % (sv or 'several exchanges', pv or 'several venues'))

    # ════ 6. 大環境 ════
    def c_stk():   # 顏色：drawStk（BTC s2→ac、S&P 500 ink、那斯達克 s1→c3、黃金 s4→c5；90 日勝率 s4→c5 面積、50% 線 ink-3→k2）；高於 50% 的區帶取自 stkSay（>50 是正面），顏色依意義選
        x = f.get('btc_vs_stocks') or {}; rel = x.get('rel') or {}; modes = []
        if has(rel):
            modes.append(dict(mz='近兩個月漲跌', me='Two-month change', hz='BTC 自 %s 以來' % md(rel.get('start') or '0000-00-00'), he='BTC since ' + (rel.get('start') or ''), f='pct1', rows=rel['rows'],
              ser=[ser(1, zh='BTC', en='BTC', col='ac', w=1.8), ser(2, zh='S&P 500', en='S&P 500', col='ink', w=1.4), ser(3, zh='那斯達克', en='Nasdaq', col='c3', w=1.4), ser(4, zh='黃金', en='Gold', col='c5', w=1.4)], refs=[dict(v=0, col='k2', solid=1)]))
        if has(x):
            modes.append(dict(mz='贏過 S&P 500 的比例', me='Win rate vs S&P 500', hz='近 90 個交易日，BTC 漲幅大於 S&P 500 的比例', he='Share of the last 90 sessions BTC beat the S&P 500', f='p1', rows=x['rows'],
              ser=[ser(1, zh='90 日勝率', en='90-session win rate', col='c5', fill=1, w=1.6)], refs=[dict(v=50, col='k2', zh='50%', en='50%')],
              zones=[dict(lo=50, hi=None, col='up', zh='高於 50%：BTC 贏的天數比較多', en='Above 50%: BTC wins on more days', nz='50% 線', ne='the 50% line')]))
        nc = f.get('ndx_cap') or {}
        if has(nc):   # 2026-11-25 使用者要求（Glassnode〈The Canary in the Coal Mine〉）：跟漲少、跟跌多（pipeline/ndx_capture.py）。上格價格、塗色＝那段期間、柱子＝進入之後 60 天的漲跌
            bk, bs = nc['back'], nc['base']; pz = lambda v: ('%+.1f%%' % v).replace('-', '−')
            st_z = ('現在是「跟漲少、跟跌多」（%s 起）' % md(nc['since']) if nc.get('since') else '現在是「跟漲少、跟跌多」') if nc['on'] else '現在不是「跟漲少、跟跌多」'
            st_e = ('Now in the "rises less, falls more" state (since %s)' % nc['since'] if nc.get('since') else 'Now in the "rises less, falls more" state') if nc['on'] else 'Not in the "rises less, falls more" state now'
            modes.append(dict(mz='跟漲少、跟跌多', me='Rises less, falls more', hz='近 60 個交易日，那斯達克 100 跌的日子 BTC 跌了它的多少', he='Last 60 sessions: BTC\'s fall as a share of the Nasdaq 100\'s on down days',
              f='pct1', rows=nc['rows'], p=1, rng=0, hero=1, notag=1,
              ser=[ser(4, zh='柱子：進入之後 60 天的漲跌', en='Bars: next 60 days after entry', t='bar', bw=7), ser(3, hide=1, zh='跌的日子跟到', en='Down-day capture', f='p1'), ser(2, hide=1, zh='漲的日子跟到', en='Up-day capture', f='p1')],
              refs=[dict(v=0, col='k2', solid=1)], spans=[dict(a=a, b=b, col='dn', op=.16) for a, b in nc['spans']],
              leg=[['dn', '塗色：跟漲少、跟跌多的期間', 'Shaded: rising less and falling more than the Nasdaq', 'box']],
              dz='近 60 個美股交易日裡，那斯達克 100 漲的日子 BTC 平均漲了它的百分之多少、跌的日子又跌了它的百分之多少。漲的日子不到 100%%、跌的日子超過 100%%，就是「跟漲少、跟跌多」，圖上塗色。%s：漲的日子跟到 %.1f%%，跌的日子跌了 %.1f%%（美股資料到 %s）。'
                 '%s 年起進入過 %d 次（相隔 45 天內不另算），走完 60 天的 %d 次裡 %d 次比進入時低，中位數 %s；同期任意一天之後 60 天比較低的是 %d%%，中位數 %s。BTC 用每日收盤、美股用紐約收盤，差約 3 小時。只作讀值。' % (
                   st_z, nc['uc'], nc['dc'], md(nc['date']), nc['eps'][0]['start'][:4], len(nc['eps']), bk['n'], bk['lower'], pz(bk['med']), bs['lower'], pz(bs['med'])),
              de='Over the last 60 US sessions: how much of the Nasdaq 100\'s gain BTC kept on up days, and how much of its fall BTC took on down days. Under 100%% on up days and over 100%% on down days is "rises less, falls more", shaded on the chart. %s: %.1f%% on up days, %.1f%% on down days (stock data to %s). '
                 'Since %s it entered %d times (re-entries within 45 days not counted); of the %d that have run 60 days, %d ended lower, median %s; from any day over the same years, %d%% ended lower 60 days later, median %s. BTC uses the daily close, stocks the New York close, about 3 hours apart. A reading, not a signal.' % (
                   st_e, nc['uc'], nc['dc'], nc['date'], nc['eps'][0]['start'][:4], len(nc['eps']), bk['n'], bk['lower'], pz(bk['med']), bs['lower'], pz(bs['med']))))
        bt = nc.get('beta') or {}
        if has(bt):   # 2026-12-30 使用者看了一則貼文說「加這個檢視」：漲跌 Beta 差（ndx_capture.beta）。和上一個檢視問同一件事，看法共用、不多算一票
            from say_data import own
            n2 = lambda v: ('%.2f' % v).replace('-', '−'); s2_ = lambda v: ('%+.2f' % v).replace('-', '−'); pz = lambda v: ('%+.1f%%' % v).replace('-', '−')
            red = bt['gap'] < 0; g0, g1 = bt['gap20'], bt['gap']; ch = abs(g1) - abs(g0)
            tz, te = (('從漲時跟得多，變成跌時跟得多', 'It went from following gains more to following falls more') if red else ('從跌時跟得多，變成漲時跟得多', 'It went from following falls more to following gains more')) if (g0 < 0) != red else \
                     ('兩邊的差距和 20 個交易日前差不多', 'The gap is about the same as 20 sessions ago') if abs(ch) < .05 else ('兩邊的差距比 20 個交易日前大', 'The gap is wider than 20 sessions ago') if ch > 0 else ('兩邊的差距比 20 個交易日前小', 'The gap is narrower than 20 sessions ago')
            uz, ue = ('漲 ' if bt['up'] >= 0 else '跌 ') + '%.2f%%' % abs(bt['up']), ('rises' if bt['up'] >= 0 else 'falls') + ' about %.2f%%' % abs(bt['up'])
            wz_, we_ = ('跌 ' if bt['dn'] >= 0 else '漲 ') + '%.2f%%' % abs(bt['dn']), ('falls' if bt['dn'] >= 0 else 'rises') + ' about %.2f%%' % abs(bt['dn'])
            a9, a18 = bt['bt']['r90'], bt['bt']['r180']; tl = bt['turns'][-1] if bt['turns'] else None
            wz = '跌的時候跟得比較多' if red else '漲的時候跟得比較多'; we = 'it follows falls more' if red else 'it follows gains more'
            hist_z = '%s 年起由紅翻綠 %d 次：90 天後 %d 次裡 %d 次上漲（任何一天 %d%%），180 天後 %d 次裡 %d 次上漲（任何一天 %d%%）。' % (bt['y0'], len(bt['turns']), a9['n'], a9['up'], a9['any'], a18['n'], a18['up'], a18['any'])
            hist_e = 'Since %s it has turned from red to green %d times: %d of %d were up after 90 days (any day: %d%%) and %d of %d after 180 days (any day: %d%%).' % (bt['y0'], len(bt['turns']), a9['up'], a9['n'], a9['any'], a18['up'], a18['n'], a18['any'])
            last_z = '最近一次是 %s 的 $%s，90 天%s。' % (ymd(tl['d']), format(tl['px'], ','), '還沒走完' if tl['r90'] is None else '後的漲跌是 ' + pz(tl['r90'])) if tl else ''
            last_e = ' The latest was at $%s on %s, %s.' % (format(tl['px'], ','), tl['d'], '90 days not yet up' if tl['r90'] is None else pz(tl['r90']) + ' after 90 days') if tl else ''
            mb_ = dict(mz='漲跌 Beta 差', me='Up vs down beta', hz='上漲 Beta − 下跌 Beta（近 120 個交易日）', he='Upside beta minus downside beta (last 120 sessions)', f='s2', rows=bt['rows'], p=1, rng=0, hero=0, dom=[-1.5, 1.5],
              src='FRED NASDAQ100 · Kraken · {d}', srce='FRED NASDAQ100 · Kraken · {d}',
              ser=[ser(4, zh='綠：漲時跟得多　紅：跌時跟得多', en='Green: follows gains more. Red: follows falls more', t='bar'), ser(2, hide=1, zh='上漲 Beta', en='Upside beta', f='n2'), ser(3, hide=1, zh='下跌 Beta', en='Downside beta', f='n2')],
              refs=[dict(v=0, col='k2', solid=1)],
              dz='這是什麼：近 120 個美股交易日，把那斯達克 100 上漲和下跌的日子分開，各算一次 BTC 的 Beta，也就是那斯達克動 1%% 時 BTC 大約跟著動幾 %%。柱子是上漲 Beta 減下跌 Beta。'
                 '怎麼看：柱子在 0 以下（紅）是跌的時候跟得比較多，在 0 以上（綠）是漲的時候跟得比較多；紅柱變短，代表兩邊的差距在縮小。'
                 '要保留的地方：這個差距和 BTC 自己近 120 個交易日的漲跌幅相關係數 %s，大半是在反映 BTC 本身的趨勢，不是領先訊號。%s%s例子很少，而且要等翻過來才知道。BTC 用每日收盤、美股用紐約收盤，差約 3 小時；超出 ±1.5 的部分截掉。' % (s2_(bt['corr']), hist_z, last_z),
              de='What it is: over the last 120 US sessions, days when the Nasdaq 100 rose and days when it fell are split, and BTC\'s beta is worked out for each: roughly how many percent BTC moves when the Nasdaq moves 1%%. The bar is upside beta minus downside beta. '
                 'How to read it: below 0 (red) BTC follows falls more; above 0 (green) it follows gains more; shorter red bars mean the gap is closing. '
                 'Caveats: the gap has a %s correlation with BTC\'s own change over the same 120 sessions, so it mostly reflects BTC\'s own trend and does not lead it. %s%s There are few cases, and each is only known after the turn. BTC uses the daily close, stocks the New York close, about 3 hours apart; values beyond ±1.5 are cut off.' % (s2_(bt['corr']), hist_e, last_e))
            mb_['say'] = own([
                ('上漲／下跌 Beta', 'Upside / downside beta', '%s／%s' % (n2(bt['up']), n2(bt['dn'])), '%s / %s' % (n2(bt['up']), n2(bt['dn'])), 'down' if red else 'up',
                 '那斯達克漲 1%% 時 BTC 大約%s，跌 1%% 時大約%s；美股資料到 %s。' % (uz, wz_, md(bt['date'])), 'BTC %s when the Nasdaq rises 1%% and %s when it falls 1%%; stock data to %s.' % (ue, we_, bt['date'])),
                ('和 20 個交易日前比', 'Versus 20 sessions ago', '%s → %s' % (s2_(bt['gap20']), s2_(bt['gap'])), '%s → %s' % (s2_(bt['gap20']), s2_(bt['gap'])), 'neu', tz + '。', te + '.'),
                ('過去由紅翻綠之後', 'After past turns to green', '180 天 %d／%d 上漲' % (a18['up'], a18['n']), '%d of %d up at 180 days' % (a18['up'], a18['n']), 'neu', hist_z + last_z, hist_e + last_e)],
                '近 120 個美股交易日，那斯達克漲 1%% 時 BTC 大約%s，跌 1%% 時大約%s：%s（%s 起）。' % (uz, wz_, wz, md(bt['since'])),
                'Over the last 120 US sessions BTC %s when the Nasdaq rises 1%% and %s when it falls 1%%: %s (since %s).' % (ue, we_, we, bt['since']))
            modes.append(mb_)
        nd = f.get('ndx_dd') or {}
        if has(nd, 'years'):   # 2026-11-26 使用者看了 Murphy 一則貼文說「都加」（pipeline/ndx_dd.py）：那斯達克歷年回撤、那斯達克再跌時 BTC 同期最深跌多少
            from say_data import own
            cu, sc = nd['cur'], nd['sc']; a_ = sc['any']; G_ = {g['id']: g for g in sc['groups']}; pz = lambda v: ('%+.1f%%' % v).replace('-', '−'); p0 = lambda v: ('%d%%' % v).replace('-', '−')
            wy = min((x for x in nd['years'] if x['y'] < cu['y']), key=lambda x: x['dd'])
            cmp_z = '比過去 %d 年的中位數（%.1f%%）深' % (nd['n'], abs(nd['med'])) if cu['dd'] < nd['med'] else '比過去 %d 年的中位數（%.1f%%）淺' % (nd['n'], abs(nd['med']))
            cmp_e = 'deeper than the %d-year median (%.1f%%)' % (nd['n'], abs(nd['med'])) if cu['dd'] < nd['med'] else 'shallower than the %d-year median (%.1f%%)' % (nd['n'], abs(nd['med']))
            ma = dict(mz='那斯達克歷年回撤', me='Nasdaq yearly drawdowns', hz='那斯達克今年最深跌了多少', he='The Nasdaq\'s deepest fall this year', hs=dict(v=cu['dd'], f='pct1'), src='FRED NASDAQCOM · {d}',
              xy=dict(xk='ym', f='p1', series=[dict(zh='當年最深跌幅', en='Deepest fall that year', col='c3', w=1.6, rows=[[x['y'] + .5, abs(x['dd'])] for x in nd['years'] if x['y'] < cu['y']]),
                                             dict(zh='今年 %.1f%%' % abs(cu['dd']), en='This year %.1f%%' % abs(cu['dd']), col='ac', w=2.6, rows=[[cu['y'] - .5, abs(next(x['dd'] for x in nd['years'] if x['y'] == cu['y'] - 1))], [cu['y'] + .5, abs(cu['dd'])]])],
                      ref=dict(v=abs(nd['med']), col='k2', zh='%d 年中位數 %.1f%%' % (nd['n'], abs(nd['med'])), en='%d-year median %.1f%%' % (nd['n'], abs(nd['med']))),
                      leg=[['c3', '每年從當年高點最深跌了多少', 'Deepest fall from each year\'s high', 'line'], ['ac', '今年（還沒過完）', 'This year (not over yet)', 'line'], ['k2', '虛線：%d 年中位數' % nd['n'], 'Dashed: %d-year median' % nd['n'], 'dash']]),
              dz='這是什麼：那斯達克綜合指數每一年裡，從當年最高的收盤到之後最低的收盤跌了多少。美股是 BTC 最常一起被拿來比的風險資產，這張用來看今年美股的回檔在歷史上算大還是小。'
                 '怎麼看：橫軸是年份，縱軸是那一年最深跌了幾 %%，越高跌得越深；虛線是 %d–%d 年這 %d 個完整年的中位數，橘線接到今年（還沒過完，數字還可能變）。'
                 '要保留的地方：一年切一刀是人為的，跨年的大跌會被切成兩段；這張只講美股本身，和 BTC 的關係看「BTC 跟著跌多少」那個檢視。' % (nd['y0'], nd['y1'], nd['n']),
              de='What it is: for each year, how far the Nasdaq Composite fell from that year\'s highest close to its lowest close afterwards. US stocks are the risk asset BTC is most often compared with; this shows whether this year\'s pullback is large or small by history. '
                 'How to read it: years run across, and the height is how far that year fell at its worst, so higher means deeper; the dashed line is the median of the %d full years %d–%d, and the orange line runs to this year (not over, so it can still change). '
                 'Caveats: cutting at calendar years is arbitrary, so a fall that spans New Year is split in two; this is about stocks alone; for BTC see the "How far BTC fell with it" view.' % (nd['n'], nd['y0'], nd['y1']))
            ma['say'] = own([
                ('今年', 'This year', pz(cu['dd']), pz(cu['dd']), 'neu', '%s 高點 %s 點，%s 收盤最低；現在離高點 %s。' % (md(cu['pk']), format(cu['ypv'], ','), md(cu['lo']), pz(cu['now'])),
                 'From the %s high of %s to the %s low; now %s from the high.' % (cu['pk'], format(cu['ypv'], ','), cu['lo'], pz(cu['now']))),
                ('過去 %d 年' % nd['n'], 'The past %d years' % nd['n'], '中位數 %s' % pz(nd['med']), 'Median %s' % pz(nd['med']), 'neu',
                 '%d 年跌超過 20%%、%d 年超過 30%%，最深是 %d 年的 %s。' % (nd['n20'], nd['n30'], wy['y'], pz(wy['dd'])), '%d years fell more than 20%% and %d more than 30%%; the deepest was %s in %d.' % (nd['n20'], nd['n30'], pz(wy['dd']), wy['y']))],
                '那斯達克今年最深跌了 %.1f%%，%s，但這 %d 年裡有 %d 年跌得更深。' % (abs(cu['dd']), cmp_z, nd['n'], nd['deeper']),
                'The Nasdaq\'s deepest fall this year is %.1f%%, %s, but %d of those %d years fell further.' % (abs(cu['dd']), cmp_e, nd['deeper'], nd['n']))
            modes.append(ma)
            gm = lambda g: '最深跌幅中位數 %s；跌 20%% 以上的佔 %d%%。' % (p0(g['med']), g['p20'])
            ge = lambda g: 'Median deepest fall %s; 20%% or more in %d%% of cases.' % (p0(g['med']), g['p20'])
            lrow = lambda g, z, e, col: row(z, e, '%d%%' % g['p10'], ve='%d%%' % g['p10'], col=col, bar=g['p10'], mk=a_['p10'], nz=gm(g), ne=ge(g))
            mb = dict(mz='BTC 跟著跌多少', me='How far BTC fell with it', hz='BTC 之後約 4 個月內，最深跌過 10% 的比例（任何一天起算）', he='Share of days BTC then fell 10% or more within about 4 months (from any day)',
              hs=dict(v=a_['p10'], f='p0'), src='FRED NASDAQCOM · {d}', notag=1,
              list=dict(rows=[lrow(a_, '任何一天', 'Any day', 'ink')] + [lrow(G_[k], G_[k]['zh'], G_[k]['en'], c_) for k, c_ in (('none', 'k2'), ('mid', 'c5'), ('big', 'dn'))]),
              dz='這是什麼：%s 年以來的每一天，看之後 %d 天（約 4 個月）裡 BTC 最深跌了多少，再照同一段時間那斯達克最深跌了多少分成三組。'
                 '怎麼看：每一列的數字和長條是「BTC 最深跌過 10%% 以上」的比例，長條上的細線是「任何一天」的比例（%d%%），拿來對照；下面一行是最深跌幅的中位數和跌 20%% 以上的比例。'
                 '要保留的地方：分組用的是那斯達克「之後」實際跌了多少，事前不會知道，所以這是「如果那斯達克這樣跌，BTC 通常跟著跌多少」的對照，不是預測。每天都算一次，相鄰的日子重疊很多，實際獨立的樣本少很多；早年 BTC 的波動比現在大。' % (sc['since'][:4], sc['H'], a_['p10']),
              de='What it is: for every day since %s, how far BTC fell at its worst over the next %d days (about 4 months), grouped by how far the Nasdaq fell at its worst over the same stretch. '
                 'How to read it: each row\'s number and bar is the share of days when BTC fell 10%% or more; the thin mark on the bar is the any-day share (%d%%) for comparison; the line below gives the median deepest fall and the share falling 20%% or more. '
                 'Caveats: the groups use how far the Nasdaq actually fell afterwards, which nobody knows in advance, so this shows "if the Nasdaq falls this much, how far BTC usually falls with it", not a forecast. Every day counts once, so neighbouring days overlap heavily and the truly independent sample is much smaller; BTC was more volatile in its early years.' % (sc['since'][:4], sc['H'], a_['p10']))
            mb['say'] = own([
                (G_['mid']['zh'], G_['mid']['en'], '%d%%' % G_['mid']['p10'], '%d%%' % G_['mid']['p10'], 'neu', 'BTC 最深跌幅中位數 %s，跌 20%% 以上的 %d%%，和任何一天（%d%%）差不多。' % (p0(G_['mid']['med']), G_['mid']['p20'], a_['p20']),
                 'BTC\'s median deepest fall was %s, with 20%%+ falls in %d%% of cases, about the same as any day (%d%%).' % (p0(G_['mid']['med']), G_['mid']['p20'], a_['p20'])),
                (G_['big']['zh'], G_['big']['en'], '%d%%' % G_['big']['p10'], '%d%%' % G_['big']['p10'], 'neu', 'BTC 最深跌幅中位數 %s，跌 20%% 以上的 %d%%。' % (p0(G_['big']['med']), G_['big']['p20']),
                 'BTC\'s median deepest fall was %s, with 20%%+ falls in %d%% of cases.' % (p0(G_['big']['med']), G_['big']['p20']))],
                'BTC 四個月內跌掉 10%% 本來就常見：%s 年以來從任何一天起算，%d%% 的時候都跌過；那斯達克同期再跌 10%% 以上時升到 %d%%。' % (sc['since'][:4], a_['p10'], G_['big']['p10']),
                'A 10%% drop for BTC within four months is common anyway: from any day since %s it happened %d%% of the time, rising to %d%% when the Nasdaq fell 10%% or more over the same stretch.' % (sc['since'][:4], a_['p10'], G_['big']['p10']))
            modes.append(mb)
        if not modes: return NA('stk', 'BTC 對美股和黃金', 'BTC vs stocks and gold', 'BTC 和美股、黃金的比較（flows.btc_vs_stocks）', 'the BTC vs stocks and gold comparison (flows.btc_vs_stocks)')
        return dict(k='stk', zh='BTC 對美股和黃金', en='BTC vs stocks and gold', modes=modes,
          dz='第一頁是近兩個月 BTC、S&P 500、那斯達克和黃金各自的漲跌。第二頁是近 90 個美股交易日裡，BTC 當天漲幅大於 S&P 500 的比例，高於 50% 代表 BTC 贏的天數比較多。黃金用一枚代表一盎司黃金的代幣代替。',
          de='The first view shows how BTC, the S&P 500, the Nasdaq and gold have each moved over the last two months. The second is the share of the last 90 US sessions in which BTC rose more than the S&P 500; above 50% means BTC won on more days. Gold is proxied by a token backed by one ounce of gold.')

    def c_r2y():   # 2026-11-12 新圖（舊版沒有）：2 年期殖利率減聯準會目標利率。差距為正＝債市押加息（對風險資產是逆風）用紅，為負＝押降息用綠
        from say_data import own
        x = f.get('rates2y')
        if not has(x, 'rows', 250): return NA('r2y', '2 年期殖利率減聯準會利率', '2-year yield minus the Fed rate', '2 年期殖利率與聯準會目標利率（flows.rates2y）', 'the 2-year yield and Fed target rate (flows.rates2y)')
        pxm = {r[0]: r[2] for r in (f.get('cb_premium') or {}).get('rows') or [] if len(r) > 2 and r[2]}
        wk = sorted((r[0], r[2]) for r in ((cy.get('dawn') or {}).get('rows') or []) if len(r) > 2 and r[2]); wi = 0   # Coinbase 日線只到 2022/10，更早用晨昏指數那份每週價格補
        last_px = None; rows = []
        for r in x['rows']:   # 殖利率只有交易日；價格用當天的 Coinbase 收盤
            while wi < len(wk) and wk[wi][0] <= r[0]:
                if r[0] not in pxm and (not pxm or r[0] < min(pxm)): last_px = wk[wi][1]
                wi += 1
            last_px = pxm.get(r[0], last_px); rows.append([r[0], r[1], r[2], r[3], last_px])
        g = x['gap']; mx, mn = x['max'], x['min']; pp = lambda v: mi('%+.2f' % v)
        bpz = lambda v: '%d 個基點' % round(abs(v) * 100); bpe = lambda v: '%d basis points' % round(abs(v) * 100)
        now_z = '2 年期殖利率 %.2f%%，聯準會目標利率上限 %.2f%%，%s %s（到 %s）。' % (x['y2'], x['ff'], '高出' if g > 0 else '低了', bpz(g), md(x['date']))
        now_e = 'The 2-year yield is %.2f%% against a Fed target ceiling of %.2f%%, %s %s (through %s). ' % (x['y2'], x['ff'], bpe(g), 'above' if g > 0 else 'below', md(x['date']))
        now_z += ('債市在押接下來會再加息。' if g > .1 else '債市在押接下來會降息。' if g < -.1 else '債市認為利率大致不動。')
        now_e += ('The bond market is pricing further hikes.' if g > .1 else 'The bond market is pricing cuts.' if g < -.1 else 'The bond market expects rates to hold.')
        if x.get('gap20') is not None:
            ch = g - x['gap20']
            now_z += '和 20 個交易日前比%s。' % ('幾乎沒變' if abs(ch) < .05 else ('多了 ' if ch > 0 else '少了 ') + bpz(ch)); now_e += ' Versus 20 sessions ago: %s.' % ('little changed' if abs(ch) < .05 else bpe(ch) + (' wider' if ch > 0 else ' narrower'))
        cmp_z = '%s 起最高是 %s 的 %s、最低是 %s 的 %s（押降息最深的時候）。' % (ymd(x['since'])[:7], ymd(mx['d'])[:7], pp(mx['v']), ymd(mn['d'])[:7], pp(mn['v']))
        cmp_e = 'Since %s the high was %s in %s and the low %s in %s (when cut bets ran deepest). ' % (x['since'][:7], pp(mx['v']), mx['d'][:7], pp(mn['v']), mn['d'][:7])
        if g > 0 and mx['v'] > 0: cmp_z += '現在大約是 %s 那次的 %d%%。' % (ymd(mx['d'])[:4], round(g / mx['v'] * 100)); cmp_e += 'Today is about %d%% of the %s peak.' % (round(g / mx['v'] * 100), mx['d'][:4])
        cmp_z += '利率預期往上對不生息的資產是逆風，但這只是背景，和 BTC 的漲跌沒有固定關係。'; cmp_e += ' Rising rate expectations are a headwind for assets that pay no income, but this is background; it has no fixed relationship with BTC moves.'
        items = [('現在', 'Now', pp(g) + ' 個百分點', pp(g) + ' pp', 'down' if g > .1 else 'up' if g < -.1 else 'neu', now_z, now_e),
                 ('和 2022 年比', 'Against 2022', pp(mx['v']), pp(mx['v']), 'neu', cmp_z, cmp_e)]
        return dict(k='r2y', zh='2 年期殖利率減聯準會利率', en='2-year yield minus the Fed rate', hz='差距（百分點）', he='Gap (percentage points)', f='ps2', rows=rows, p=4, hero=0, rng=0,
          ser=[ser(3, zh='2 年期殖利率 − 目標利率上限', en='2-year yield − target ceiling', t='sign', base=0, hi='dn', lo='up', w=1.6), ser(1, hide=1, zh='2 年期殖利率', en='2-year yield', f='p2'), ser(2, hide=1, zh='聯準會目標利率上限', en='Fed target ceiling', f='p2')],
          refs=[dict(v=0, col='k2', solid=1)],
          marks=[dict(d=dn(mx['d']), v=mx['v'], col='dn', up=1, zh='%s %s' % (ymd(mx['d'])[:7], pp(mx['v'])), en='%s %s' % (mx['d'][:7], pp(mx['v']))), dict(d=dn(mn['d']), v=mn['v'], col='up', up=0, zh='%s %s' % (ymd(mn['d'])[:7], pp(mn['v'])), en='%s %s' % (mn['d'][:7], pp(mn['v'])))],
          leg=[['dn', '高於目標利率：債市押加息', 'Above the target: bonds price hikes', 'box'], ['up', '低於目標利率：債市押降息', 'Below the target: bonds price cuts', 'box']],
          src='美國財政部 · 紐約聯準銀行 · ' + md(x['date']), srce='US Treasury · New York Fed · ' + md(x['date']), say=own(items, now_z, now_e),
          dz='2 年期美債殖利率反映市場認為未來兩年聯準會的利率平均會在哪裡。它減掉現在的目標利率上限：高於 0（紅）代表債市在押加息，低於 0（綠）代表在押降息。上格是 BTC 價格。資料是美國財政部每日公布的殖利率和紐約聯準銀行公布的目標區間，%s 起。只作背景讀值。' % ymd(x['since'])[:7],
          de='The 2-year Treasury yield reflects where the market expects the Fed\'s rate to average over the next two years. Here it is shown minus the current target ceiling: above 0 (red) means bonds price hikes, below 0 (green) means they price cuts. The top pane is the BTC price. Data: the Treasury\'s daily yield and the target range published by the New York Fed, from %s. A background reading only.' % x['since'][:7])

    def c_pmi():   # 2026-12-04 使用者「加入」（X 上有人說四年週期是和 PMI 共振）：OECD 美國企業信心（ISM 的免費替代）和 BTC 週期轉折、分段相關（pipeline/macro_cycle.py）
        from say_data import own
        x = (f.get('macro_cycle') or {}).get('pmi')
        if not has(x, 'rows', 60): return NA('pmi', '景氣循環（PMI）與 BTC', 'Business cycle (PMI) vs BTC', '美國企業信心（flows.macro_cycle）', 'US business confidence (flows.macro_cycle)')
        ymm = lambda m: m[:7].replace('-', '/')
        rows = [[dn(r[0]), r[1], r[2], r[3]] for r in x['rows']]
        D = {r[0][:7]: r[1] for r in x['rows']}
        T = x['turns']; done = [t for t in T if not t['pending']]; pend = [t for t in T if t['pending']]
        lagz = lambda t: 'BTC 早 %d 個月' % t['lag'] if t['lag'] > 0 else 'BTC 晚 %d 個月' % -t['lag'] if t['lag'] < 0 else '同一個月'
        lage = lambda t: 'BTC %d months earlier' % t['lag'] if t['lag'] > 0 else 'BTC %d months later' % -t['lag'] if t['lag'] < 0 else 'same month'
        marks, spans = [], []
        for t in T:
            top = t['kind'] == 'top'; col = 'dn' if top else 'up'; d_ = dn(t['pmi'] + '-15'); v_ = D.get(t['pmi'])
            if t['pending']:
                marks.append(dict(d=d_, v=v_, col=col, up=1, zh='還在升 · BTC %s 已見頂' % ymm(t['btc']), en='Still rising · BTC topped %s' % t['btc'][:7]))
            else:
                marks.append(dict(d=d_, v=v_, col=col, up=1 if top else 0, zh='%s%s · %s' % (ymm(t['pmi']), '頂' if top else '底', lagz(t)), en='%s %s · %s' % (t['pmi'], 'peak' if top else 'trough', lage(t))))
            a_, b_ = sorted((dn(t['btc']), d_)); spans.append(dict(a=a_, b=b_, col=col, op=.14))
        lead = {l['k']: l['r'] for l in x['lead']}
        sg = lambda r: mi('%+.2f' % r)
        f0 = next(r[0] for r in x['rows'] if r[2] is not None)   # 第一段從 BTC 有一年漲跌的那個月起
        def segl(s):
            return '%s–%s' % (ymm(s['a'] or f0), '現在' if s['now'] else ymm(s['b'])), '%s–%s' % ((s['a'] or f0)[:7], 'now' if s['now'] else s['b'][:7])
        lrows = []
        for s in x['seg']:
            if s['r'] is None: continue
            z, e = segl(s); r = s['r']
            lrows.append(row(z, e, sg(r), ve=sg(r), col='up' if r >= .3 else 'dn' if r <= -.3 else 'k2', bar=(r + 1) * 50, mk=50,
              nz='同向：企業信心高的時候 BTC 一年漲得多' if r >= .3 else '反向：企業信心低的時候 BTC 反而漲' if r <= -.3 else '幾乎無關',
              ne='Same direction: BTC gained more over a year when confidence was high' if r >= .3 else 'Opposite: BTC rose while confidence was low' if r <= -.3 else 'Almost unrelated'))
        nf, nd_ = sum(1 for t in done if t['lag'] > 0), len(done)
        rng_ = [t['lag'] for t in done if t['lag'] > 0]
        pz = '這一輪 BTC %s 見頂，企業信心到 %s 還在升（%s 個月了）。' % (ymm(pend[0]['btc']), ymm(x['date']), pend[0]['lag']) if pend else ''
        pe = ' This cycle BTC topped in %s, and confidence was still rising in %s (%s months on).' % (pend[0]['btc'][:7], x['date'], pend[0]['lag']) if pend else ''
        items = [('現在', 'Now', '%.2f' % x['v'], '%.2f' % x['v'], 'neu',
                  '%s 美國企業信心 %.2f（100＝長期平均），6 個月%s，是近兩年最高。' % (ymm(x['date']), x['v'], '多了 %.2f' % x['chg6'] if x['chg6'] > 0 else '少了 %.2f' % -x['chg6']) if x['peak'] == x['date'] else
                  '%s 美國企業信心 %.2f（100＝長期平均），6 個月%s。' % (ymm(x['date']), x['v'], '多了 %.2f' % x['chg6'] if x['chg6'] > 0 else '少了 %.2f' % -x['chg6']),
                  'US business confidence was %.2f in %s (100 = long-run average), %+.2f over 6 months.' % (x['v'], x['date'], x['chg6'])),
                 ('誰先轉', 'Who turns first', '%d／%d' % (nf, nd_), '%d of %d' % (nf, nd_), 'neu',
                  '已確認的 %d 次週期頂和底，%d 次是 BTC 先轉，早 %d–%d 個月；只有 2021 年的頂是企業信心先轉。%s' % (nd_, nf, min(rng_), max(rng_), pz),
                  'Of %d confirmed cycle tops and bottoms, BTC turned first %d times, %d–%d months earlier; only the 2021 top saw confidence turn first.%s' % (nd_, nf, min(rng_), max(rng_), pe))]
        m0 = dict(mz='轉折對照', me='Turning points', hz='美國企業信心減 100（0＝長期平均）', he='US business confidence minus 100 (0 = long-run average)', f='s2', rows=rows, p=3, hero=0, rng=0,
          ser=[ser(1, zh='企業信心減 100', en='Confidence minus 100', col='c3', w=1.6), ser(2, hide=1, zh='BTC 一年漲跌', en='BTC 1-year change', f='pct1')],
          refs=[dict(v=0, col='k2', solid=1)], marks=marks, spans=spans,
          leg=[['dn', '塗色：BTC 見頂到企業信心見頂', 'Shaded: BTC top to confidence peak', 'box'], ['up', '塗色：BTC 見底到企業信心見底', 'Shaded: BTC bottom to confidence trough', 'box']],
          src='OECD · ' + ymm(x['date']), srce='OECD · ' + x['date'], say=own(items,
            '企業信心沒有走在 BTC 前面：%d 次轉折有 %d 次是 BTC 先轉，這一輪更是 BTC 跌、企業信心升。' % (nd_, nf),
            'Business confidence does not lead BTC: BTC turned first in %d of %d turns, and this cycle BTC fell while confidence rose.' % (nf, nd_)),
          dz='這是什麼：OECD 編的美國企業信心指數，來自製造業採購經理調查，走勢和常說的 ISM 製造業 PMI 幾乎一樣（ISM 官方歷史資料要付費）。100 是長期平均，圖上減掉 100，高於 0 代表景氣比平常好。上格是 BTC 價格。'
             '怎麼看：標記是每次 BTC 週期頂和底前後 12 個月內，企業信心的最高點和最低點；塗色是兩邊轉折之間的那段時間，寫著誰先轉、差幾個月。'
             '要保留的地方：只有 %d 次可以比；這個指數大約晚一個月公布，最新一個月之後還會修正。' % nd_,
          de='What it is: the OECD\'s US business confidence index, built from manufacturing purchasing-manager surveys; it tracks the widely quoted ISM manufacturing PMI closely (ISM\'s own history is paid). 100 is the long-run average; the chart subtracts 100, so above 0 means business is better than usual. The top pane is the BTC price. '
             'How to read it: marks are confidence\'s high and low within 12 months of each BTC cycle top and bottom; the shading spans the gap between the two turns and says who turned first and by how many months. '
             'Caveats: only %d turns to compare; the index is published about a month late and the latest month gets revised.' % nd_)
        m1 = dict(mz='每一輪同不同步', me='In step each cycle?', hz='BTC 一年漲跌和企業信心的相關係數', he='Correlation of BTC\'s 1-year change with confidence',
          hs=dict(v=x['seg'][-1]['r'], f='s2'), notag=1, list=dict(rows=lrows), src='OECD · CoinMetrics · ' + ymm(x['date']), srce='OECD · CoinMetrics · ' + x['date'],
          dz='這是什麼：把每一輪（相鄰兩個 BTC 週期底之間，最後一段到現在）分開，算每個月 BTC 一年漲跌和企業信心高低的相關係數。+1 是完全同向、−1 是完全反向、0 是無關。'
             '怎麼看：長條中間的細線是 0。只有中間兩輪是同向，這一輪變成反向；全期合起來 %s，企業信心往前挪 3 個月變 %s、6 個月變 %s，越往前越弱，所以它不是領先指標。'
             '要保留的地方：一年漲跌是每個月重疊算的，相關係數會被高估；每一輪只有四年左右。' % (sg(lead[0]), sg(lead[3]), sg(lead[6])),
          de='What it is: each cycle (between two BTC cycle bottoms, the last one running to now) is taken on its own, correlating BTC\'s 1-year change each month with the level of business confidence. +1 means fully in step, −1 fully opposite, 0 unrelated. '
             'How to read it: the thin line on each bar marks 0. Only the middle two cycles moved together; this cycle runs opposite. Across all years the figure is %s; shifting confidence 3 months earlier gives %s and 6 months %s, weaker the further ahead, so it is not a leading indicator. '
             'Caveats: 1-year changes overlap month to month, which inflates correlations; each cycle is only about four years.' % (sg(lead[0]), sg(lead[3]), sg(lead[6])))
        say_ = m0.pop('say')
        return dict(k='pmi', say=say_, zh='景氣循環（PMI）與 BTC', en='Business cycle (PMI) vs BTC', modes=[m0, m1],
          dz='「四年週期是和 PMI 的景氣循環一起走」是常見的說法。第一頁把美國企業信心（和 ISM 製造業 PMI 同步）的轉折和 BTC 週期頂底對照，第二頁看每一輪兩邊同不同步。',
          de='A common claim is that the four-year cycle rides the PMI business cycle. The first view lines up turns in US business confidence (in step with the ISM manufacturing PMI) against BTC cycle tops and bottoms; the second checks whether the two moved together in each cycle.')

    def c_netliq():   # 2026-12-04 同上：美元淨流動性＝聯準會資產負債表 − 財政部帳戶 − 逆回購（pipeline/macro_cycle.py）。一年變化為正用綠、負用紅
        from say_data import own
        x = (f.get('macro_cycle') or {}).get('nl')
        if not has(x, 'rows', 200): return NA('netliq', '美元淨流動性', 'US dollar net liquidity', '聯準會資產負債表資料（flows.macro_cycle）', 'Fed balance-sheet data (flows.macro_cycle)')
        ymm = lambda m: m[:7].replace('-', '/')
        rows = thin([[dn(r[0]), r[1], r[2], r[3], r[4]] for r in x['rows']], 2, step=2)
        lead = {l['k']: l['r'] for l in x['lead']}
        sg = lambda r: mi('%+.2f' % r)
        lrows = []
        for s in x['seg']:
            if s['r'] is None: continue
            a = s['a'] or x['rows'][0][0]; z = '%s–%s' % (ymm(a), '現在' if s['now'] else ymm(s['b'])); e = '%s–%s' % (a[:7], 'now' if s['now'] else s['b'][:7]); r = s['r']
            lrows.append(row(z, e, sg(r), ve=sg(r), col='up' if r >= .3 else 'dn' if r <= -.3 else 'k2', bar=(r + 1) * 50, mk=50,
              nz='同向：淨流動性擴張的時候 BTC 一年漲得多' if r >= .3 else '反向' if r <= -.3 else '同向但很弱',
              ne='Same direction: BTC gained more over a year while net liquidity grew' if r >= .3 else 'Opposite' if r <= -.3 else 'Same direction but weak'))
        lrows.append(row('淨流動性往前挪 13 週', 'Net liquidity shifted 13 weeks earlier', sg(lead[13]), ve=sg(lead[13]), col='k2', bar=(lead[13] + 1) * 50, mk=50,
          nz='全期同時比是 %s，往前挪就變弱，不是領先指標' % sg(lead[0]), ne='%s when lined up week for week; weaker when shifted ahead, so not a leading indicator' % sg(lead[0])))
        lrows.append(row('淨流動性往前挪 26 週', 'Net liquidity shifted 26 weeks earlier', sg(lead[26]), ve=sg(lead[26]), col='k2', bar=(lead[26] + 1) * 50, mk=50, nz='挪越多越弱', ne='The further ahead, the weaker'))
        y = x['yoy']; lo = x.get('low_yoy')
        now_z = '%s 淨流動性 %s 億美元，一年%s %.1f%%，13 週%s %s 億美元。' % (md(x['date']), format(round(x['v'] * 10), ','), '多了' if y >= 0 else '少了', abs(y), '多了' if (x['chg13'] or 0) >= 0 else '少了', format(abs(round((x['chg13'] or 0) * 10)), ','))
        now_e = 'Net liquidity was $%sB on %s, %+.1f%% over a year and %+.0fB over 13 weeks.' % (format(round(x['v']), ','), x['date'], y, x['chg13'] or 0)
        if lo and lo['v'] < 0 and y > 0:
            now_z += '今年 %s 一年變化最低到 %s，之後轉正：用這個口徑看，現在不是在收緊。' % (md(lo['d']), mi('%.1f%%' % lo['v'])); now_e += ' The yearly change bottomed at %s on %s and has since turned positive: by this measure liquidity is not tightening now.' % (mi('%.1f%%' % lo['v']), lo['d'])
        seg_r = [s['r'] for s in x['seg'] if s['r'] is not None]
        pt = x.get('parts'); it_pt = []   # 2026-12-06 使用者問「不是升息、流動性收緊了嗎」：三個組成一年各增減多少
        if pt:
            yi = lambda b: (('%.2f 兆' % (b / 1000)) if abs(b) >= 1000 else ('%s 億' % format(round(b * 10), ',')))
            dy = lambda b: ('+' if b > 0 else '−' if b < 0 else '') + format(abs(round(b * 10)), ',') + ' 億'
            be = lambda b: ('$%.2fT' % (b / 1000)) if abs(b) >= 1000 else ('$%sB' % format(round(b), ','))
            de_ = lambda b: ('+' if b > 0 else '−' if b < 0 else '') + '$%sB' % format(abs(round(b)), ',')
            cf = pt['fed'][1] - pt['fed'][0]; ct = -(pt['tga'][1] - pt['tga'][0]); cr = -(pt['rrp'][1] - pt['rrp'][0])   # 對淨流動性的影響：財政部帳戶和逆回購是減項，增加就是扣掉
            big = max([('聯準會', 'Fed', cf), ('財政部帳戶', 'Treasury account', ct), ('逆回購', 'Reverse repo', cr)], key=lambda q: abs(q[2]))
            it_pt = [('一年的增減從哪裡來', 'Where the change came from', '%s %s' % (big[0], dy(big[2])), '%s %s' % (big[1], de_(big[2])), 'neu',
                      '和一年前（%s）比：聯準會資產負債表 %s → %s，淨流動性 %s；財政部帳戶 %s → %s，淨流動性 %s；逆回購 %s → %s，淨流動性 %s（後兩項是減項，增加就扣掉）。這是錢的數量，不是利率：升息時它也可能增加，例如聯準會停止縮表、開始買短期國庫券，反過來也一樣。' % (
                        md(pt['d0']), yi(pt['fed'][0]), yi(pt['fed'][1]), dy(cf), yi(pt['tga'][0]), yi(pt['tga'][1]), dy(ct), yi(pt['rrp'][0]), yi(pt['rrp'][1]), dy(cr)),
                      'Against a year earlier (%s): Fed balance sheet %s → %s, %s to net liquidity; Treasury account %s → %s, %s; reverse repo %s → %s, %s (the last two are subtracted, so a rise counts against). This is a quantity of money, not an interest rate: it can grow while rates rise, for example when the Fed stops shrinking its balance sheet and starts buying bills, and the reverse.' % (
                        pt['d0'], be(pt['fed'][0]), be(pt['fed'][1]), de_(cf), be(pt['tga'][0]), be(pt['tga'][1]), de_(ct), be(pt['rrp'][0]), be(pt['rrp'][1]), de_(cr)))]
        items = [('現在', 'Now', mi('%+.1f%%' % y), mi('%+.1f%%' % y), 'neu', now_z, now_e)] + it_pt + [
                 ('和 BTC 的關係', 'Link to BTC', '%s 到 %s' % (sg(min(seg_r)), sg(max(seg_r))), '%s to %s' % (sg(min(seg_r)), sg(max(seg_r))), 'neu',
                  '每一輪的相關係數都是正的（%s 到 %s），但往前挪 13 週就從 %s 降到 %s：它和 BTC 同時動，不能拿來提前看。' % (sg(min(seg_r)), sg(max(seg_r)), sg(lead[0]), sg(lead[13])),
                  'Every cycle shows a positive correlation (%s to %s), but shifting it 13 weeks ahead drops it from %s to %s: it moves with BTC, not ahead of it.' % (sg(min(seg_r)), sg(max(seg_r)), sg(lead[0]), sg(lead[13])))]
        m0 = dict(mz='一年變化', me='1-year change', hz='淨流動性一年變化', he='Net liquidity, 1-year change', f='pct1', rows=rows, p=4, hero=0, rng=0,
          ser=[ser(2, zh='淨流動性一年變化', en='Net liquidity, 1-year change', t='sign', base=0, hi='up', lo='dn', w=1.5), ser(1, hide=1, zh='淨流動性（十億美元）', en='Net liquidity ($B)', f='n0'), ser(3, hide=1, zh='BTC 一年漲跌', en='BTC 1-year change', f='pct1')],
          refs=[dict(v=0, col='k2', solid=1)],
          leg=[['up', '一年比一年多：在擴張', 'Higher than a year ago: expanding', 'box'], ['dn', '一年比一年少：在收縮', 'Lower than a year ago: shrinking', 'box']],
          src='FRED · ' + md(x['date']), srce='FRED · ' + x['date'], say=own(items,
            '美元淨流動性和 BTC 大致同方向，但不領先；現在一年多了 %.1f%%，不是收緊。' % y if y > 0 else '美元淨流動性和 BTC 大致同方向，但不領先；現在一年少了 %.1f%%。' % -y,
            'US dollar net liquidity broadly moves with BTC but does not lead it; it is %+.1f%% over a year now.' % y),
          dz='這是什麼：聯準會資產負債表的總資產，扣掉財政部放在聯準會的錢和隔夜逆回購，剩下的就是真的流到金融體系的美元，常被叫做「淨流動性」。這裡畫它和一年前比多了或少了幾 %%，綠色是擴張、紅色是收縮；上格是 BTC 價格。'
             '怎麼看：綠色連成一片時通常 BTC 也在漲，紅色時多半在跌，但兩邊幾乎同時發生。'
             '要保留的地方：這只算美國，沒算其他央行；每週三一筆，%s 起。' % ymm(x['rows'][0][0]),
          de='What it is: the Fed\'s total assets minus the Treasury\'s cash at the Fed and overnight reverse repos, i.e. the dollars actually left in the financial system, often called "net liquidity". The chart shows its change from a year earlier: green is expanding, red is shrinking; the top pane is the BTC price. '
             'How to read it: long green stretches usually come with BTC rising and red with BTC falling, but the two happen at about the same time. '
             'Caveats: US only, no other central banks; one reading each Wednesday, from %s.' % x['rows'][0][0][:7])
        m1 = dict(mz='每一輪同不同步', me='In step each cycle?', hz='BTC 一年漲跌和淨流動性一年變化的相關係數', he='Correlation of BTC\'s 1-year change with net liquidity\'s',
          hs=dict(v=x['seg'][-1]['r'], f='s2'), notag=1, list=dict(rows=lrows), src='FRED · CoinMetrics · ' + md(x['date']), srce='FRED · CoinMetrics · ' + x['date'],
          dz='這是什麼：把每一輪（相鄰兩個 BTC 週期底之間，最後一段到現在）分開，算每週 BTC 一年漲跌和淨流動性一年變化的相關係數；最後兩列把淨流動性往前挪，看它能不能提前反映。+1 是完全同向、0 是無關。'
             '要保留的地方：一年變化每週重疊算，相關係數會被高估；同向不代表誰帶動誰。',
          de='What it is: each cycle (between two BTC cycle bottoms, the last running to now) is taken on its own, correlating BTC\'s 1-year change each week with net liquidity\'s; the last two rows shift net liquidity earlier to see whether it leads. +1 means fully in step, 0 unrelated. '
             'Caveats: 1-year changes overlap week to week, which inflates correlations; moving together does not say which drives which.')
        say_ = m0.pop('say')
        return dict(k='netliq', say=say_, zh='美元淨流動性', en='US dollar net liquidity', modes=[m0, m1],
          dz='「流動性收緊，高貝塔資產就漲不起來」是常見的說法。第一頁是美元淨流動性（聯準會資產負債表扣掉財政部帳戶和逆回購）一年的變化，第二頁看每一輪它和 BTC 同不同步、有沒有領先。',
          de='A common claim is that high-beta assets cannot rise while liquidity tightens. The first view is the 1-year change in US dollar net liquidity (the Fed balance sheet minus the Treasury account and reverse repos); the second checks whether it moved with BTC in each cycle and whether it leads.')

    def c_macro():   # 現有網站只有讀數（V.flows 的 kpi 和 flInterp），沒有走勢圖，所以是清單卡；語氣色照 flInterp：warn→c5、neg→dn、pos→up、其餘灰
        fr = f.get('fred') or {}; nq = fr.get('NASDAQCOM') or {}; dx = fr.get('DTWEXBGS') or {}; tn = fr.get('DGS10') or {}; rr = f.get('dfii10') or {}; rows = []
        if nq.get('corr30') is not None:
            c = nq['corr30']
            rows.append(row('BTC 和那斯達克的 30 日相關', 'BTC–Nasdaq 30-day correlation', c, f='s2', bar=(c + 1) * 50, mk=75, col='c5' if c >= .5 else 'k2',
              nz='高度同步：美股大跌時 BTC 很難獨善其身' if c >= .5 else '有些同步，但不緊密' if c >= .2 else '幾乎無關，BTC 走自己的路' if c > -.2 else '反向，少見',
              ne='Moving together: BTC will struggle to escape a stock sell-off' if c >= .5 else 'Loosely in step' if c >= .2 else 'Almost unrelated: BTC is going its own way' if c > -.2 else 'Moving opposite, which is rare'))
        if dx.get('corr30') is not None:
            c = dx['corr30']
            rows.append(row('BTC 和美元指數的 30 日相關', 'BTC–dollar index 30-day correlation', c, f='s2', bar=(c + 1) * 50, mk=50, col='k2',
              nz='明顯反向：美元走強時 BTC 通常受壓' if c <= -.3 else '同向，少見' if c >= .3 else '關係不明顯，美元不是現在的主要推力', ne='Clearly opposite: a stronger dollar usually weighs on BTC' if c <= -.3 else 'Same direction, which is rare' if c >= .3 else 'No clear link: the dollar is not the main driver now'))
        if rr.get('value') is not None:
            v = rr['value']; bp = rr.get('chg_20obs_bp') or 0
            lv = ('實質利率為負，對不生息的資產有利', 'Negative real yield: good for assets that pay no income') if v < 0 else ('0–1%：寬鬆', '0–1%: loose') if v < 1 else ('1–2%：中性偏緊', '1–2%: neutral to tight') if v < 2 else ('2% 以上：偏緊，持有不生息資產的機會成本高', 'Above 2%: tight, a high cost for holding assets that pay no income')
            ch = ('近 20 個交易日上升 %d 個基點，壓力增加' % bp, 'up %d bp over 20 sessions, more pressure' % bp) if bp >= 20 else ('近 20 個交易日下降 %d 個基點，壓力減輕' % -bp, 'down %d bp over 20 sessions, less pressure' % -bp) if bp <= -20 else ('近 20 個交易日變化不大', 'little change over 20 sessions')
            rows.append(row('10 年期實質利率', '10-year real yield', v, f='p2', col='dn' if bp >= 20 else 'up' if bp <= -20 else 'k2', nz=lv[0] + '；' + ch[0], ne=lv[1] + '; ' + ch[1]))
        if tn.get('last') is not None: rows.append(row('10 年期美債殖利率（名目）', '10-year Treasury yield (nominal)', tn['last'], f='p2', nz='資料日 ' + ymd(tn.get('last_date') or ''), ne='As of ' + (tn.get('last_date') or '')))
        if nq.get('last') is not None: rows.append(row('那斯達克指數', 'Nasdaq Composite', format(int(round(nq['last'])), ','), ve=format(int(round(nq['last'])), ','), nz='資料日 ' + ymd(nq.get('last_date') or ''), ne='As of ' + (nq.get('last_date') or '')))
        if dx.get('last') is not None: rows.append(row('廣義美元指數', 'Broad dollar index', '%.1f' % dx['last'], ve='%.1f' % dx['last'], nz='資料日 ' + ymd(dx.get('last_date') or ''), ne='As of ' + (dx.get('last_date') or '')))
        if not rows: return NA('macro', '利率、美元與相關性', 'Rates, the dollar and correlations', '利率、美元和相關係數（flows.fred、flows.dfii10）', 'rates, the dollar and correlations (flows.fred, flows.dfii10)')
        hs = dict(hz='BTC 和那斯達克的 30 日相關', he='BTC–Nasdaq 30-day correlation', hs=dict(v=nq['corr30'], f='s2')) if nq.get('corr30') is not None else {}
        return dict(k='macro', zh='利率、美元與相關性', en='Rates, the dollar and correlations', list=dict(rows=rows),
          dz='BTC 和那斯達克、美元指數的 30 日相關係數，加上 10 年期美債的實質利率和名目殖利率。相關係數高於 0.5 代表同漲同跌；實質利率越高，持有不生息資產的機會成本越高。現有網站沒有這幾項的走勢圖，這裡只放讀數。',
          de='The 30-day correlation of BTC with the Nasdaq and with the dollar index, plus the real and nominal 10-year Treasury yields. A correlation above 0.5 means they rise and fall together; the higher the real yield, the higher the cost of holding an asset that pays no income. The live site has no charts for these, so this card shows readings only.', **hs)

    # ── 2026-12-13 回覆 session 轉來的點子（chart-ideas.md 第 23、22、6 則），使用者：「開始做」（pipeline/macro_more.py）──
    def c_jpy():   # 日圓和 BTC。顏色：美元兌日圓 c3；日銀升息 c5；日圓急升 dn（2024/8 那種套息平倉的擔心）
        from say_data import own
        x = f.get('jpy')
        if not has(x, 'rows', 500): return NA('jpy', '日圓和 BTC', 'The yen and BTC', '美元兌日圓匯率（flows.jpy）', 'the USD/JPY rate (flows.jpy)')
        rows = thin(x['rows'], 3, 2); rv = {r[0]: r[2] for r in x['rows']}
        near = lambda d: next((r for r in x['rows'] if r[0] >= dn(d)), x['rows'][-1])
        hk = x['hikes']; s7, s30 = x['s7'], x['s30']; pz = lambda v: mi('%+.1f%%' % v)
        dn7 = [h for h in hk if h['b7'] is not None and h['b7'] < 0]; big = min((h for h in hk if h['b7'] is not None), key=lambda h: h['b7'])
        hz_ = '；'.join('%s %s：BTC 一週 %s、日圓 5 天 %s' % (ymd(h['d']), ('升到 ' + h['zh']) if '%' in h['zh'] else h['zh'], pz(h['b7']), pz(h['yen5'])) for h in hk if h['b7'] is not None and h['yen5'] is not None)
        he_ = '; '.join('%s %s: BTC %s over a week, yen %s over 5 days' % (h['d'], ('to ' + h['en']) if '%' in h['en'] else h['en'].lower(), pz(h['b7']), pz(h['yen5'])) for h in hk if h['b7'] is not None and h['yen5'] is not None)
        spike = x['y5'] >= x['th']
        now_z = '美元兌日圓 %.2f（%s），日圓 5 個交易日 %s%s。一年裡日圓最弱在 %s（%.2f）、最強在 %s（%.2f）。近 30 天 BTC 和日圓每日漲跌的相關是 %s。' % (
            x['v'], md(x['date']), pz(x['y5']), '，算急升' if spike else '', ymd(x['hi'][0]), x['hi'][1], ymd(x['lo'][0]), x['lo'][1], ('%+.2f' % x['corr30']).replace('-', '−') if x['corr30'] is not None else '—')
        now_e = 'USD/JPY is %.2f (%s); the yen is %s over five sessions%s. Over the year the yen was weakest on %s (%.2f) and strongest on %s (%.2f). The 30-day correlation of daily BTC and yen moves is %s.' % (
            x['v'], x['date'], pz(x['y5']), ', a spike' if spike else '', x['hi'][0], x['hi'][1], x['lo'][0], x['lo'][1], ('%+.2f' % x['corr30']) if x['corr30'] is not None else '—')
        items = [('現在', 'Now', '%.2f' % x['v'], '%.2f' % x['v'], 'neu', now_z, now_e),
                 ('日銀升息之後', 'After BoJ hikes', '%d 次' % len(hk), '%d' % len(hk), 'neu',
                  '%s。%d 次裡 %d 次一週後 BTC 比較低，只有 %s 那次日圓同時急升、BTC 一週 %s（套息交易平倉）。' % (hz_, len(hk), len(dn7), ymd(big['d'])[:7], pz(big['b7'])),
                  '%s. BTC was lower a week later after %d of %d; only %s came with a yen spike and a %s BTC week (the carry-trade unwind).' % (he_, len(dn7), len(hk), big['d'][:7], pz(big['b7'])))]
        if s30:
            items.append(('日圓急升之後', 'After yen spikes', '%d 次' % s30['n'], '%d' % s30['n'], 'neu',
              '2014 年起日圓 5 個交易日升 %.0f%% 以上 %d 次（相隔 30 天只記第一天）：之後 7 天 BTC 上漲 %d%%（任何一天 %d%%），30 天上漲 %d%%、中位數 %s、最差 %s（任何一天 %d%%、%s）。和任何一天差不多，最差那幾次是 2020/3 這種全面恐慌。' % (
                  x['th'], s30['n'], s7['up'], s7['base']['up'], s30['up'], pz(s30['med']), pz(s30['worst']), s30['base']['up'], pz(s30['base']['med'])),
              'Since 2014 the yen rose %.0f%%+ in five sessions %d times (one per 30 days): BTC was up %d%% of the time a week later (any day %d%%) and %d%% after 30 days, median %s, worst %s (any day %d%%, %s). About the same as any day; the worst cases were broad panics like March 2020.' % (
                  x['th'], s30['n'], s7['up'], s7['base']['up'], s30['up'], pz(s30['med']), pz(s30['worst']), s30['base']['up'], pz(s30['base']['med']))))
        hz2 = '日圓 5 天 %s%s。過去 %d 次日銀升息，只有 %s 那次日圓急升、BTC 一週 %s；日圓急升之後 30 天，BTC 和任何一天差不多。' % (pz(x['y5']), '，正在急升' if spike else '，沒有急升', len(hk), ymd(big['d'])[:7], pz(big['b7']))
        he2 = 'The yen is %s over five sessions%s. Of %d BoJ hikes, only %s came with a yen spike and a %s BTC week; 30 days after yen spikes, BTC did about as well as on any day.' % (pz(x['y5']), ', spiking' if spike else ', no spike', len(hk), big['d'][:7], pz(big['b7']))
        return dict(k='jpy', zh='日圓和 BTC', en='The yen and BTC', hz='美元兌日圓（往下＝日圓變強）', he='USD/JPY (down = a stronger yen)', f='n2', rows=rows, p=1, rng=730,
          ser=[ser(2, zh='美元兌日圓', en='USD/JPY', col='c3', w=1.6), ser(3, hide=1, zh='日圓 5 天漲跌', en='Yen, 5-day change', f='pct1')],
          marks=[dict(d=near(h['d'])[0], v=near(h['d'])[2], col='c5', up=1, zh='日銀 %s' % h['zh'], en='BoJ %s' % h['en']) for h in hk]
                + [dict(d=near(d)[0], v=near(d)[2], col='dn', up=0) for d in x['ev'] if d >= '2024-01-01'],
          leg=[['c5', '日銀升息（決議日）', 'BoJ rate hikes (decision day)', 'ring'], ['dn', '日圓 5 天升 %.0f%% 以上' % x['th'], 'Yen up %.0f%%+ in five sessions' % x['th'], 'ring']],
          src='歐洲央行參考匯率 · ' + md(x['date']), srce='ECB reference rates · ' + x['date'], say=own(items, hz2, he2),
          dz='這是什麼：一美元換幾日圓（歐洲央行每個工作日的參考匯率），上格是 BTC 價格。數字往下代表日圓變強。日本利率很低，很多人借日圓去買別的資產（套息交易）；日圓急升或日本升息時，這些部位可能被迫平倉，連帶賣掉 BTC 這類風險資產，2024 年 8 月就是這樣。'
             '怎麼看：黃圈是日本央行升息的決議日，紅圈是日圓 5 個交易日升 %.0f%% 以上的日子。要看的是日圓有沒有在短時間急升，不是匯率本身的高低。'
             '要保留的地方：升息只有六次，只有 2024 年 7 月那次帶出大跌；日圓急升之後 BTC 的表現和任何一天差不多，只作讀值。' % x['th'],
          de='What it is: how many yen one dollar buys (the ECB\'s reference rate each working day), with BTC in the top pane. A falling line means a stronger yen. Japanese rates are low, so many investors borrow yen to buy other assets (the carry trade); a sharp yen rally or a BoJ hike can force those positions shut, dragging risk assets like BTC with them, as in August 2024. '
             'How to read it: yellow circles are BoJ hike decisions; red circles are days the yen rose %.0f%% or more in five sessions. What matters is a sudden yen rally, not the level itself. '
             'Caveats: only six hikes, and only July 2024 led to a crash; after yen spikes BTC did about as well as on any day. A reading only.' % x['th'])

    def c_dvix():   # DVOL ÷ VIX。顏色：比值 c5；中位數 k2；最高五分之一 dn
        from say_data import own
        x = f.get('dvix')
        if not has(x, 'rows', 500): return NA('dvix', 'BTC 和美股的恐慌比', 'BTC fear against stock fear', 'DVOL 和 VIX（flows.dvix）', 'DVOL and the VIX (flows.dvix)')
        g = x['grp']; top = g[-1]; pz = lambda v: mi('%+.1f%%' % v)
        rk = lambda q: next(k for k, t in enumerate(g) if t['hi'] is None or q < t['hi'])
        k_ = rk(x['v'])
        GZ = ['最低', '第二', '中間', '第四', '最高']; GE = ['lowest', 'second', 'middle', 'fourth', 'highest']
        gtxt = '；'.join('%s（%s 倍%s）上漲 %d%%、中位數 %s' % (GZ[i], '%.2f' % t['lo'], ('–%.2f' % t['hi']) if t['hi'] else ' 以上', t['up'], pz(t['med'])) for i, t in enumerate(g))
        gtxe = '; '.join('%s (%.2f%s) up %d%%, median %s' % (GE[i], t['lo'], ('–%.2f' % t['hi']) if t['hi'] else '+', t['up'], pz(t['med'])) for i, t in enumerate(g))
        now_z = 'DVOL %.1f ÷ VIX %.2f ＝ %.2f 倍（%s）：BTC 選擇權預期的波動是美股的 %.1f 倍。%s 年起排第 %d 百分位，近一年第 %d 百分位，落在%s那一等分。' % (x['dvol'], x['vix'], x['v'], md(x['date']), x['v'], x['since'][:4], x['pct'], x['pct1y'], GZ[k_])
        now_e = 'DVOL %.1f ÷ VIX %.2f = %.2fx (%s): options price BTC to move %.1f times as much as US stocks. That is the %dth percentile since %s and the %dth over the past year, in the %s fifth.' % (x['dvol'], x['vix'], x['v'], x['date'], x['v'], x['pct'], x['since'][:4], x['pct1y'], GE[k_])
        items = [('現在', 'Now', '%.2f 倍' % x['v'], '%.2fx' % x['v'], 'neu', now_z, now_e),
                 ('分五等分看之後 30 天', 'Next 30 days by fifth', '%d%%' % top['up'], '%d%%' % top['up'], 'neu',
                  '把 %s 年起每一天依比值排序切成五等分，之後 30 天 BTC：%s。只有最高那一等分明顯差，最差 %s；那一段多半在 2021 年和 2024 年初，BTC 自己過熱的時候。' % (x['since'][:4], gtxt, pz(top['worst'])),
                  'Every day since %s sorted by the ratio and cut into fifths, BTC over the next 30 days: %s. Only the top fifth stands out as worse, worst %s; it falls mostly in 2021 and early 2024, when BTC itself ran hot.' % (x['since'][:4], gtxe, pz(top['worst']))),
                 ('最高和最低', 'Extremes', '%.2f–%.2f' % (x['min'][1], x['max'][1]), '%.2f–%.2f' % (x['min'][1], x['max'][1]), 'neu',
                  '最高 %.2f 倍在 %s（BTC 剛從高點崩跌、美股平靜）；最低 %.2f 倍在 %s（美股因關稅恐慌，VIX 衝高）。' % (x['max'][1], ymd(x['max'][0]), x['min'][1], ymd(x['min'][0])),
                  'The high of %.2fx was on %s (BTC crashing off its top while stocks were calm); the low of %.2fx on %s (a tariff panic in stocks sent the VIX up).' % (x['max'][1], x['max'][0], x['min'][1], x['min'][0]))]
        hz2 = ('BTC 的預期波動是美股的 %.2f 倍（第 %d 百分位），比平常偏高，還沒進最高的五分之一；過去只有那一區之後明顯較差。' if x['pct'] >= 60 else 'BTC 的預期波動是美股的 %.2f 倍，在歷史中間（第 %d 百分位）：現在的不安有一大半是跟著美股，不是幣圈自己的。') % (x['v'], x['pct']) if k_ < 4 else 'BTC 的預期波動是美股的 %.2f 倍，在歷史最高的五分之一：幣圈自己的不安遠大於美股；過去在這一區，之後 30 天上漲只有 %d%%。' % (x['v'], top['up'])
        he2 = ('BTC\'s expected volatility is %.2f times the stock market\'s (percentile %d): above normal and just short of the top fifth, the only zone that was followed by clearly weaker returns.' if x['pct'] >= 60 else 'BTC\'s expected volatility is %.2f times the stock market\'s, mid-range (percentile %d): much of today\'s unease is shared with stocks, not crypto\'s own.') % (x['v'], x['pct']) if k_ < 4 else 'BTC\'s expected volatility is %.2f times the stock market\'s, in the top fifth: crypto\'s own unease far exceeds stocks\'; from this zone BTC was higher 30 days later only %d%% of the time.' % (x['v'], top['up'])
        return dict(k='dvix', zh='BTC 和美股的恐慌比', en='BTC fear against stock fear', hz='DVOL ÷ VIX（倍）', he='DVOL ÷ VIX (times)', f='n2', rows=x['rows'], p=1, rng=0,
          ser=[ser(2, zh='DVOL ÷ VIX', en='DVOL ÷ VIX', col='c5', w=1.5), ser(3, hide=1, zh='DVOL', en='DVOL', f='n1'), ser(4, hide=1, zh='VIX', en='VIX', f='n1')],
          refs=[dict(v=x['med'], col='k2', zh='中位數 %.2f' % x['med'], en='Median %.2f' % x['med']), dict(v=x['q80'], col='dn', zh='最高五分之一 %.2f' % x['q80'], en='Top fifth %.2f' % x['q80'])],
          zones=[dict(lo=x['q80'], hi=None, col='dn', zh='最高五分之一：之後 30 天上漲 %d%%' % top['up'], en='Top fifth: up %d%% of the time 30 days later' % top['up'], nz='最高五分之一那條線', ne='the top-fifth line')],
          src='Deribit · FRED VIXCLS · ' + md(x['date']), srce='Deribit · FRED VIXCLS · ' + x['date'], say=own(items, hz2, he2),
          dz='這是什麼：DVOL 是用 BTC 選擇權價格算出的未來 30 天預期波動（年化），VIX 是美股標普 500 的同一種數字，常被叫做恐慌指數。兩個相除，看 BTC 的不安是美股的幾倍。'
             '怎麼看：比值往上，代表幣圈自己比美股慌；往下（例如美股大跌、VIX 衝高時）代表大家一起慌，BTC 的不安主要是跟著美股。虛線是 %s 年起的中位數，紅色區是最高的五分之一。'
             '要保留的地方：DVOL 從 2021 年 3 月才有，只有一輪多；VIX 只有美股交易日。最高五分之一之後表現較差，但多半集中在兩段時間，只作參考。' % x['since'][:4],
          de='What it is: DVOL is the 30-day expected volatility (annualised) implied by BTC options; the VIX is the same measure for the S&P 500, often called the fear gauge. Dividing one by the other shows how many times more uneasy BTC is than stocks. '
             'How to read it: a rising ratio means crypto is more nervous than stocks on its own account; a falling one (say, when stocks crash and the VIX jumps) means everyone is nervous together and BTC\'s unease mostly follows stocks. The dashed line is the median since %s; the red zone is the top fifth. '
             'Caveats: DVOL only starts in March 2021, little more than one cycle; the VIX only has US trading days. The top fifth did worse afterwards, but mostly in two stretches; for reference only.' % x['since'][:4])

    def c_crd():   # 信用利差。顏色：BAA 利差 c3、高收益債利差 c5；快速走闊 dn 圈
        from say_data import own
        x = f.get('crd')
        if not has(x, 'rows', 500): return NA('crd', '信用利差', 'Credit spreads', '公司債利差（flows.crd）', 'corporate credit spreads (flows.crd)')
        s30, s90, h = x['s30'], x['s90'], x['hy']; pz = lambda v: mi('%+.1f%%' % v); pp = lambda v: mi('%+.2f' % v)
        rows = thin(x['rows'], 2, 2); bv = {r[0]: r[2] for r in x['rows']}
        now_z = 'BAA 公司債利差 %.2f 個百分點（%s），20 個交易日 %s；在近十年第 %d 百分位（%.2f–%.2f），很窄，代表傳統市場借錢給公司還不覺得危險。' % (x['v'], md(x['date']), pp(x['c4']), x['pct10'], x['lo10'], x['hi10'])
        now_e = 'The BAA corporate spread is %.2f points (%s), %s over 20 sessions; the %dth percentile of the past decade (%.2f–%.2f), tight, meaning lenders are not yet worried about companies.' % (x['v'], x['date'], pp(x['c4']), x['pct10'], x['lo10'], x['hi10'])
        items = [('BAA 利差', 'BAA spread', '%.2f' % x['v'], '%.2f' % x['v'], 'neu', now_z, now_e)]
        if h:
            items.append(('高收益債利差', 'High-yield spread', '%.2f' % h['v'], '%.2f' % h['v'], 'neu',
              '%.2f 個百分點，20 個交易日 %s。%s 起最低 %.2f（%s）、最高 %.2f（%s，關稅恐慌）。高收益債比 BAA 敏感，FRED 只給近三年，不拿來回測。' % (h['v'], pp(h['c4']), ymd(h['since'])[:7], h['lo'][1], ymd(h['lo'][0]), h['hi'][1], ymd(h['hi'][0])),
              '%.2f points, %s over 20 sessions. Since %s the low was %.2f (%s) and the high %.2f (%s, the tariff panic). High yield reacts faster than BAA, but FRED only serves three years, so it is not backtested.' % (h['v'], pp(h['c4']), h['since'][:7], h['lo'][1], h['lo'][0], h['hi'][1], h['hi'][0])))
        if s30:
            items.append(('快速走闊之後', 'After fast widening', '%d 次' % s30['n'], '%d' % s30['n'], 'neu',
              '2014 年起 BAA 利差 20 個交易日擴大 %.1f 個百分點以上 %d 次（相隔 30 天只記第一天）：之後 30 天 BTC 上漲 %d%%、中位數 %s、最差 %s；90 天上漲 %d%%、中位數 %s（任何一天 30 天 %d%%、%s）。和一般說法相反，走闊多半發生在恐慌已經在價格裡的時候；但 2020/3、2022/5 兩次之後又跌了 25%%，樣本少。' % (
                  x['th'], s30['n'], s30['up'], pz(s30['med']), pz(s30['worst']), s90['up'], pz(s90['med']), s30['base']['up'], pz(s30['base']['med'])),
              'Since 2014 the BAA spread widened %.1f points or more in 20 sessions %d times (one per 30 days): BTC was up %d%% of the time 30 days later, median %s, worst %s; after 90 days up %d%%, median %s (any day over 30 days: %d%%, %s). Contrary to the usual story, widening mostly came once fear was already priced in; but after March 2020 and May 2022 BTC fell another 25%%, and the sample is small.' % (
                  x['th'], s30['n'], s30['up'], pz(s30['med']), pz(s30['worst']), s90['up'], pz(s90['med']), s30['base']['up'], pz(s30['base']['med']))))
        hyz = '高收益債利差 20 天 %s，在走闊' % pp(h['c4']) if h and h['c4'] >= .3 else ''
        hye = 'the high-yield spread is %s over 20 sessions, widening' % pp(h['c4']) if h and h['c4'] >= .3 else ''
        if x['on']: hz2 = 'BAA 利差 20 天內擴大 %.1f 個百分點以上；過去這樣之後 30 天，BTC 上漲 %d%%（任何一天 %d%%），但最差 %s。' % (x['th'], s30['up'], s30['base']['up'], pz(s30['worst'])); he2 = 'The BAA spread has widened %.1f+ points within 20 sessions; after past cases BTC was up %d%% of the time 30 days later (any day %d%%), worst %s.' % (x['th'], s30['up'], s30['base']['up'], pz(s30['worst']))
        else: hz2 = 'BAA 利差 %.2f、還很窄%s；傳統市場的信用壓力還沒到要被迫賣資產的程度。' % (x['v'], ('，但' + hyz) if hyz else ''); he2 = 'The BAA spread is %.2f and still tight%s; credit stress in traditional markets is not yet forcing asset sales.' % (x['v'], (', though ' + hye) if hye else '')
        return dict(k='crd', zh='信用利差', en='Credit spreads', hz='利差（百分點）', he='Spread (percentage points)', f='n2', rows=rows, p=1, rng=1100,
          ser=[ser(2, zh='BAA 公司債 − 10 年期公債', en='BAA corporates − 10-year Treasury', col='c3', w=1.6), ser(3, zh='高收益債利差', en='High-yield spread', col='c5', w=1.3)],
          marks=[dict(d=dn(e['d']), v=e['v'], col='dn', up=1, zh=ymd(e['d'])[:7], en=e['d'][:7]) for e in x['ev'][-8:]],
          leg=[['dn', 'BAA 利差 20 天擴大 %.1f 以上' % x['th'], 'BAA spread up %.1f+ in 20 sessions' % x['th'], 'ring']],
          src='FRED BAA10Y · BAMLH0A0HYM2 · ' + md(x['date']), srce='FRED BAA10Y · BAMLH0A0HYM2 · ' + x['date'], say=own(items, hz2, he2),
          dz='這是什麼：公司借錢要比美國政府多付多少利息。青線是穆迪 BAA 評級公司債減 10 年期公債（1986 年起），黃線是高收益債（垃圾債）利差，FRED 只給近三年。利差走闊＝借錢給公司的人開始擔心違約，傳統市場的風險胃口在退。'
             '怎麼看：看方向和速度，不是高低本身。紅圈是 BAA 利差 20 個交易日擴大 %.1f 個百分點以上的日子；上格是 BTC 價格，對照當時 BTC 怎麼走。'
             '要保留的地方：2014 年起只有 %d 次快速走闊，其中 2022 年就佔四次；回測結果和「利差走闊對 BTC 不好」的說法相反，但最差的幾次很深，只作讀值。' % (x['th'], (s30 or {}).get('n', 0)),
          de='What it is: how much more companies pay to borrow than the US government. The teal line is Moody\'s BAA corporate yield minus the 10-year Treasury (from 1986); the yellow line is the high-yield (junk) spread, which FRED only serves for three years. A widening spread means lenders are starting to fear defaults and risk appetite is fading. '
             'How to read it: watch direction and speed, not the level. Red circles mark days the BAA spread widened %.1f points or more in 20 sessions; the top pane shows BTC for comparison. '
             'Caveats: only %d fast widenings since 2014, four of them in 2022; the backtest runs against the usual "wider spreads hurt BTC" story, but the worst cases were deep. A reading only.' % (x['th'], (s30 or {}).get('n', 0)))

    def c_fedx():   # 2026-12-28 聯準會在收錢還是放錢（pipeline/fed_turn.py）。顏色：50 週 c4、100 週 k2、總資產 ink 細線；兩線之間 50 週在上綠、在下紅
        from say_data import own
        x = f.get('fedx')
        ZH, EN = '聯準會在收錢還是放錢：總資產 50／100 週均線', 'Is the Fed adding or draining money: total assets, 50/100-week averages'
        if not has(x, 'rows', 300): return NA('fedx', ZH, EN, '聯準會總資產（flows.fedx）', 'Fed total assets (flows.fedx)')
        T = x['tiers']; B = x['base']; lc = x['last']; y = x['yoy']; p1 = lambda v: mi('%+.1f%%' % v); p0 = lambda v: ('+' if v >= 0 else '−') + format(abs(int(round(v))), ',') + '%'
        NM = dict(shrink=('比一年前少', 'Lower than a year ago'), small=('比一年前多 0–10%', '0–10% more than a year ago'), early=('多 10% 以上，前半年', 'Over 10% more, first half-year'), late=('多 10% 以上，半年之後', 'Over 10% more, after half a year'))
        t = T.get(x['tier']); cool = [g for g in (T.get('small') or {}).get('seg') or [] if g.get('cool')]
        G = [g for g in x['grid'] if g['after'] is not None]; hot = [g for g in G if g['peak'] > 10]; flat = [g for g in G if g['peak'] <= 10]; g1 = x['grid'][-1] if x['grid'] and x['grid'][-1]['after'] is None else None
        h = x['h26'] * 10; md_ = lambda d: ymd(d)
        items = [('現在', 'Now', '一年 ' + p1(y), p1(y) + ' in a year', 'neu',
                  '總資產 %.2f 兆美元，一年%s %.2f 兆，最近半年%s %s 億美元。50 週均線在 %s %s 100 週。' % (x['v'], '多了' if x['chg'] >= 0 else '少了', abs(x['chg']), '只多' if 0 <= h < 1000 else '多' if h >= 0 else '少了', format(abs(round(h)), ','), md_(lc['d']), '站上' if lc['up'] else '跌破'),
                  'Total assets are $%.2fT, %s$%.2fT over a year and %s$%.0fB over the last half-year. The 50-week average crossed %s the 100-week on %s.' % (x['v'], '+' if x['chg'] >= 0 else '−', abs(x['chg']), '+' if x['h26'] >= 0 else '−', abs(x['h26']), 'above' if lc['up'] else 'below', lc['d']))]
        if t: items.append(('前提：先從收轉成放', 'The condition: from draining to adding', '%d%% 對 %d%%' % (t['up'], B['up']), '%d%% vs %d%%' % (t['up'], B['up']), 'neu',
                  '過去「%s」的時候，之後一年 BTC 上漲的比例是 %d%%，任何一週是 %d%%。這 %d 週併起來只有 %d 段%s，不能當成 %d 次驗證。' % (NM[x['tier']][0], t['up'], B['up'], t['n'], len(t['seg']), ('，其中 %s 年開始的 %d 段是從大增降下來的，漲幅（%s）和同期任何一天（%s）差不多' % ('、'.join(g['a'][:4] for g in cool), len(cool), '、'.join(p0(g['med']) for g in cool), '、'.join(p0(g['same']) for g in cool))) if x['tier'] == 'small' and cool else '', t['n']),
                  'When assets were "%s", BTC was higher a year later %d%% of the time, against %d%% for any week. Those %d weeks form only %d separate stretches%s, so they are not %d independent tests.' % (NM[x['tier']][1].lower(), t['up'], B['up'], t['n'], len(t['seg']), (' (the ones starting %s came down from faster growth, and their gains of %s were about the same as %s for any day around then)' % (' and '.join(g['a'][:4] for g in cool), ' and '.join(p0(g['med']) for g in cool), ' and '.join(p0(g['same']) for g in cool))) if x['tier'] == 'small' and cool else '', t['n'])))
        if hot and flat: items.append(('強弱：看加了多少', 'The strength: how much is added', '這次最高 ' + p1(g1['peak']) if g1 else '看力道', 'Peak so far ' + p1(g1['peak']) if g1 else 'By size', 'neu',
                  '放寬均線長度來看，%s 年金叉（短均線站上長均線）後，資產一年最多增加 %s，BTC 一年後中位數 %s，同期任何一天 %s。%s 年幾乎沒增加，BTC %s，和同期的 %s 差不多。' % ('、'.join(g['y'] for g in hot), '、'.join('%.0f%%' % g['peak'] for g in hot), '、'.join(p0(g['after']) for g in hot), '、'.join(p0(g['same']) for g in hot), '、'.join(g['y'] for g in flat), '、'.join(p0(g['after']) for g in flat), '、'.join(p0(g['same']) for g in flat)),
                  'With a range of average lengths, after the %s crosses assets grew by up to %s in a year and BTC\'s 1-year median was %s, against %s for any day around then. In %s assets barely grew and BTC\'s %s was about the same as %s for any day.' % (' and '.join(g['y'] for g in hot), ' and '.join('%.0f%%' % g['peak'] for g in hot), ' and '.join(p0(g['after']) for g in hot), ' and '.join(p0(g['same']) for g in hot), ' and '.join(g['y'] for g in flat), ' and '.join(p0(g['after']) for g in flat), ' and '.join(p0(g['same']) for g in flat))))
        if T.get('late'): items.append(('什麼時候失效', 'When it stops helping', '後段 %d%%' % T['late']['up'], '%d%% late on' % T['late']['up'], 'neu',
                  '一年增加 10%% 以上、持續超過半年之後，一年後上漲的比例只剩 %d%%（%d 段）：錢還在增加，但價格早就反映了。' % (T['late']['up'], len(T['late']['seg'])),
                  'Once growth has been above 10%% for more than half a year, BTC was higher a year later only %d%% of the time (%d stretches): money was still being added, but the price already reflected it.' % (T['late']['up'], len(T['late']['seg']))))
        if lc.get('chg') is not None and lc['up'] and lc['r365'] is None:
            gl = f.get('gliq') or {}; gz = ('美歐日中四家央行合計一年 %s，全球的錢%s。' % (p1(gl['yoy']), '還沒變多' if gl['yoy'] <= 0 else '也在變多')) if gl.get('yoy') is not None else ''; ge = (' The four big central banks together are %s over a year: %s.' % (p1(gl['yoy']), 'money has not grown globally yet' if gl['yoy'] <= 0 else 'money is growing globally too')) if gl.get('yoy') is not None else ''
            items.append(('這次走到哪', 'So far this time', '%d 天 %s' % (lc['days'], p1(lc['chg'])), '%s in %d days' % (p1(lc['chg']), lc['days']), 'neu',
                  '站上之後 %d 天，BTC %s，中途最低 %s。%s' % (lc['days'], p1(lc['chg']), p1(lc['low']), gz), '%d days after the cross BTC is %s, with a low of %s.%s' % (lc['days'], p1(lc['chg']), p1(lc['low']), ge)))
        SZ = {'shrink': '聯準會還在收錢，過去這種時候一年後的上漲比例和平常差不多。', 'small': '聯準會從收錢轉成放錢，對一年後有利；但這次力道還小，過去也只有 %d 段可以參考。' % len(t['seg']) if t else '', 'early': '聯準會正在大量放錢，過去這是對一年後最有利的階段，但只有兩段。', 'late': '聯準會已經大量放錢超過半年，過去走到這裡，好處多半用完了。'}[x['tier']]
        SE = {'shrink': 'The Fed is still draining money; in the past the odds a year out were about the same as usual.', 'small': 'The Fed has turned from draining to adding money, which helps a year out; but the push is still small and there are only %d past stretches to go by.' % len(t['seg']) if t else '', 'early': 'The Fed is adding money fast, historically the most helpful phase a year out, though there are only two.', 'late': 'The Fed has been adding money fast for over half a year; in the past most of the benefit was gone by then.'}[x['tier']]
        src = dict(src='FRED · ' + md(x['date']), srce='FRED · ' + x['date'])
        P0 = next((r[0] for r in x['rows'] if r[1]), 0)
        mk = [dict(d=dn(c['d']), v=c['px'], on='p', col='up' if c['up'] else 'dn', up=1, zh='%s %s' % (c['d'][:7].replace('-', '/'), '轉放' if c['up'] else '轉收'), en='%s %s' % (c['d'][:7], 'adding' if c['up'] else 'draining')) for c in x['crosses'] if c.get('px') and dn(c['d']) >= P0]
        m0 = dict(mz='收還是放', me='Adding or draining', hz='聯準會總資產（兆美元）', he='Fed total assets ($ trillion)', f='n2', p=1, rng=0, rows=x['rows'], refs=[],
          ser=[ser(2, zh='總資產（兆美元）', en='Total assets ($T)', col='ink', w=1), ser(4, zh='100 週均線', en='100-week average', col='k2', w=1.4), ser(3, zh='50 週均線', en='50-week average', col='c4', w=2)],
          bands=[dict(a=3, b=4, col='up', col2='dn', op=.3)], marks=mk,
          leg=[['up', '50 週在上：在放錢', '50-week on top: adding money', 'box'], ['dn', '50 週在下：在收錢', '50-week below: draining money', 'box']], **src)
        m1 = dict(mz='力道', me='How strong', hz='聯準會總資產一年增減', he='Fed total assets, 1-year change', f='pct1', p=1, rng=0, rows=x['rows'],
          ser=[ser(5, zh='一年增減', en='1-year change', t='sign', base=0, hi='up', lo='dn', w=1.5)], refs=[dict(v=0, col='k2', solid=1), dict(v=10, col='c5', zh='10%', en='10%')],
          leg=[['up', '比一年前多', 'More than a year ago', 'box'], ['dn', '比一年前少', 'Less than a year ago', 'box']], **src,
          dz='這是什麼：聯準會總資產和一年前比多了或少了幾 %。怎麼看：綠色是在增加、紅色是在減少，離零越遠力道越大。要保留的地方：最有利的是剛開始增加的那段；已經大增超過半年，價格多半早就反映了。',
          de='What it is: how much larger or smaller the Fed\'s total assets are than a year ago. How to read it: green is growing, red is shrinking, and the further from zero the stronger the push. Caveat: the start of the growth has helped most; once it has run above 10% for over half a year, the price has usually reflected it.')
        lr = []
        for k in ('shrink', 'small', 'early', 'late'):
            s = T.get(k)
            if not s: continue
            on = k == x['tier']; yrs = '、'.join(g['a'][:4] for g in s['seg']); lr.append(row(NM[k][0] + ('（現在）' if on else ''), NM[k][1] + (' (now)' if on else ''), '%d%%' % s['up'], ve='%d%%' % s['up'], col='up' if s['up'] - B['up'] >= 10 else 'dn' if s['up'] - B['up'] <= -10 else 'k2', bar=s['up'], mk=B['up'],
              nz='中位數 %s，最差 %s；%d 段（%s 年開始）' % (p0(s['med']), p0(s['worst']), len(s['seg']), yrs), ne='Median %s, worst %s; %d stretches (from %s)' % (p0(s['med']), p0(s['worst']), len(s['seg']), yrs.replace('、', ', '))))
        lr.append(row('任何一週', 'Any week', '%d%%' % B['up'], ve='%d%%' % B['up'], col='k2', bar=B['up'], mk=B['up'], nz='對照用，2013 年起；中位數 %s，最差 %s' % (p0(B['med']), p0(B['worst'])), ne='For comparison, since 2013; median %s, worst %s' % (p0(B['med']), p0(B['worst']))))
        m2 = dict(mz='上漲機率', me='Odds', hz='現在這個狀態，一年後上漲的比例', he='Higher a year later, from the current state', hs=dict(v=t['up'] if t else B['up'], f='p0'), notag=1, list=dict(rows=lr), src='FRED · CoinMetrics · ' + md(x['date']), srce='FRED · CoinMetrics · ' + x['date'],
          dz='這是什麼：把每一週照聯準會資產的一年增減分成四種狀態，看之後一年 BTC 上漲的比例。直線是任何一週的比例，超過它越多，代表這個狀態把機率推高越多。要保留的地方：相鄰幾週的結果幾乎一樣，真正的樣本是段數，每種只有兩到五段。',
          de='What it is: every week is sorted into four states by the Fed\'s 1-year asset change, with how often BTC was higher a year later. The line marks the share for any week: the further past it, the more that state raised the odds. Caveat: neighbouring weeks share almost the same outcome, so the real sample is the number of stretches, two to five per state.')
        gr = []
        for g in x['grid']:
            if g['after'] is None:
                gr.append(row('%s 年（現在）' % g['y'], '%s (now)' % g['y'], '還不到一年', ve='Under a year', col='k2', nz='到目前資產一年最多 %s' % p1(g['peak']), ne='Assets up by at most %s in a year so far' % p1(g['peak']))); continue
            gr.append(row('%s 年' % g['y'], g['y'], p0(g['after']), ve=p0(g['after']), col='up' if g['after'] > 0 else 'dn', nz='同期任何一天 %s；之後資產一年最多 %s' % (p0(g['same']), p1(g['peak'])), ne='Any day around then %s; assets then grew by up to %s in a year' % (p0(g['same']), p1(g['peak']))))
        m3 = dict(mz='歷次金叉', me='Past crosses', hz='金叉後一年 BTC 的中位數', he='BTC\'s median a year after the cross', notag=1, list=dict(rows=gr), src='FRED · CoinMetrics · ' + md(x['date']), srce='FRED · CoinMetrics · ' + x['date'],
          dz='這是什麼：50／100 週的金叉只有 2020 年一次走完一年，太少，所以把均線長度放寬（短的 20–60 週、長的 50–130 週），同一年出現的收成一段，看一年後 BTC 的中位數，再和同一時期任何一天比。要保留的地方：同一段裡的各組均線幾乎同時交叉，不是獨立的樣本。',
          de='What it is: only one 50/100-week cross, in 2020, has a full year behind it, so the averages are widened (short 20–60 weeks, long 50–130 weeks), crosses in the same year are grouped, and BTC\'s median a year later is set against any day around that time. Caveat: within a group the crosses come almost together, so they are not independent samples.')
        return dict(k='fedx', zh=ZH, en=EN, modes=[m0, m1, m2, m3], say=own(items, SZ, SE), **src,
          dz='這是什麼：聯準會買債、放款時總資產會變大，市場上的美元變多；縮表時相反。50 週均線在 100 週上面，等於最近一年的平均比前一年多，代表從收錢轉成放錢。錢變多會壓低利率、把資金推向股票、黃金和比特幣。'
             '怎麼看：下格兩條均線之間，綠色是在放錢、紅色是在收錢，圓圈標出每次轉向。有用的前提是「剛從收轉成放」，強弱看增加多少；其他檢視是力道、四種狀態之後的上漲機率、歷次金叉。'
             '要保留的地方：均線轉向比實際晚幾個月；只算美國；歷史上只有幾段，它提高的是機率，要和其他指標一起看。',
          de='What it is: when the Fed buys bonds or lends, its total assets grow and there are more dollars in markets; when it shrinks them, the opposite. The 50-week average above the 100-week means the past year averaged more than the year before: the Fed has turned from draining to adding money. More money tends to push rates down and funds toward stocks, gold and bitcoin. '
             'How to read it: between the two averages in the lower pane, green is adding and red is draining; circles mark each turn. The condition is a fresh turn from draining to adding, and the strength is how much is added; the other views show the pace, the odds after each of four states, and past crosses. '
             'Caveats: the averages turn months after the fact; US only; history has just a few stretches. It shifts the odds and should be read with the other indicators.')

    def c_gliq():   # 2026-12-14 chart-ideas：全球央行資產負債（macro_more.gliq）。顏色：合計 ink、年增率 c3；Fed c3、ECB c4、日銀 c5、人行 ac
        from say_data import own
        x = f.get('gliq')
        if not has(x, 'rows', 200): return NA('gliq', '全球央行資產負債', 'Global central bank balance sheets', '四家央行資產負債（flows.gliq）', 'four central bank balance sheets (flows.gliq)')
        pz = lambda v: mi('%+.1f%%' % v) if v is not None else '—'; P_ = x['parts']; Y_ = x['yoy_parts']; A_ = x['asof']
        NM = [('us', 'Fed', 'Fed', 'c3'), ('eu', '歐洲央行', 'ECB', 'c4'), ('jp', '日銀', 'BoJ', 'c5'), ('cn', '人行', 'PBoC', 'ac')]
        pos, neg = x['pos']['r90'], x['neg']['r90']
        items = [('合計', 'Total', '%.1f 兆美元' % x['tot'], '$%.1fT' % x['tot'], 'neu',
                  '四家合計 %.1f 兆美元，一年 %s；最高是 %s 的 %.1f 兆。' % (x['tot'], pz(x['yoy']), ymd(x['hi'][0])[:7], x['hi'][1]),
                  'The four together hold $%.1fT, %s over a year; the peak was $%.1fT in %s.' % (x['tot'], pz(x['yoy']), x['hi'][1], x['hi'][0][:7])),
                 ('各家一年', 'Each over a year', ' '.join('%s %s' % (z, pz(Y_[k])) for k, z, _, _ in NM), ' '.join('%s %s' % (e, pz(Y_[k])) for k, _, e, _ in NM), 'neu',
                  '換成美元後：%s。日銀和人行是月資料，最新分別到 %s、%s；匯率變動也算在裡面。' % ('、'.join('%s %.1f 兆（%s）' % (z, P_[k], pz(Y_[k])) for k, z, _, _ in NM), ymd(A_['jp'])[:7], ymd(A_['cn'])[:7]),
                  'In dollars: %s. The BoJ and PBoC report monthly, latest %s and %s; currency moves are included.' % (', '.join('%s $%.1fT (%s)' % (e, P_[k], pz(Y_[k])) for k, _, e, _ in NM), A_['jp'][:7], A_['cn'][:7])),
                 ('和 BTC 的關係', 'Link to BTC', '相關 %s' % mi('%.2f' % x['corr']), 'r %s' % mi('%.2f' % x['corr']), 'neu',
                  '2014 年起，合計的年增率和 BTC 一年漲跌相關 %s，近三年 %s（反著走）。年增率為正的日子，BTC 之後 90 天上漲 %d%%、中位數 %s；為負的日子 %d%%、%s，沒有比較好。' % (mi('%.2f' % x['corr']), mi('%.2f' % x['corr3']), pos['up'], pz(pos['med']), neg['up'], pz(neg['med'])),
                  'Since 2014 the total\'s yearly growth and BTC\'s yearly change correlate at %s, and at %s over the last three years (moving opposite). When growth was positive BTC rose over the next 90 days %d%% of the time, median %s; when negative %d%%, %s: no better.' % (mi('%.2f' % x['corr']), mi('%.2f' % x['corr3']), pos['up'], pz(pos['med']), neg['up'], pz(neg['med'])))]
        hz2 = '四家央行資產負債合計 %.1f 兆美元，一年 %s；這個數字和 BTC 的關係不穩，近三年甚至反著走，只作背景。' % (x['tot'], pz(x['yoy']))
        he2 = 'The four central banks hold $%.1fT together, %s over a year; its link to BTC is unstable and has even run the other way over the last three years, so treat it as background.' % (x['tot'], pz(x['yoy']))
        DZ = ('這是什麼：美國聯準會、歐洲央行、日本央行、中國人民銀行四家的總資產，換成美元加起來。央行買債、放款，資產負債表變大，市場上的錢通常變多，所以常被拿來當「全球流動性」。'
              '怎麼看：預設看合計的一年增減（年增率），上格是 BTC；另外兩個檢視看合計金額和四家各自。每週五取各家最新的一筆，用當天匯率換成美元。'
              '要保留的地方：日銀和人行是月資料，人行要晚約三個月；美元強弱也會讓合計變動，不全是央行在放水或收水；抵押品乘數、影子貨幣沒有公開的日資料，沒有算進來。2014 年起年增率和 BTC 的關係不穩，只作讀值。')
        DE = ('What it is: the total assets of the Federal Reserve, the ECB, the Bank of Japan and the People\'s Bank of China, converted to dollars and added up. When central banks buy bonds or lend, their balance sheets grow and there is usually more money in markets, so this is often used as "global liquidity". '
              'How to read it: the default view is the total\'s change over a year, with BTC above; the other two views show the total in dollars and each bank. Each Friday takes every bank\'s latest figure at that day\'s exchange rate. '
              'Caveats: the BoJ and PBoC report monthly, the PBoC about three months late; the dollar\'s moves change the total too, so not every move is central banks easing or tightening; collateral multipliers and shadow money have no public daily data and are left out. Since 2014 the link to BTC has been unstable; a reading only.')
        return dict(k='gliq', zh='全球央行資產負債（美歐日中）', en='Global central bank balance sheets (US, EU, Japan, China)', hz='四家合計的一年增減', he='The four combined, change over a year', f='pct1', rows=x['rows'], p=1, rng=0,
          ser=[ser(3, zh='合計年增率', en='Total, year on year', col='c3', w=1.6)], refs=[dict(v=0, col='k2', solid=1)],
          src='FRED · BIS · ' + md(x['date']), srce='FRED · BIS · ' + x['date'], say=own(items, hz2, he2), dz=DZ, de=DE,
          modes=[dict(mz='年增率', me='Year on year'),
                 dict(mz='合計金額', me='Total', hz='四家合計（兆美元）', he='Four combined ($ trillion)', f='n1', ser=[ser(2, zh='合計（兆美元）', en='Total ($T)', col='ink', w=1.6)], refs=[]),
                 dict(mz='四家各自', me='Each bank', hz='各家總資產（兆美元）', he='Each bank\'s assets ($ trillion)', f='n1', refs=[],
                      ser=[ser(4 + i, zh=z, en=e, col=c, w=1.4) for i, (k, z, e, c) in enumerate(NM)])])

    def c_move():   # 2026-12-14 chart-ideas：MOVE（美債波動，macro_more.move）。顏色：MOVE c4；120 線 dn
        from say_data import own
        x = f.get('move')
        if not has(x, 'rows', 500): return NA('move', 'MOVE 美債波動', 'MOVE: Treasury volatility', 'MOVE 指數（flows.move）', 'the MOVE index (flows.move)')
        pz = lambda v: mi('%+.1f%%' % v); s30, s90 = x['s30'], x['s90']; q = x['q5']
        items = [('現在', 'Now', '%.1f' % x['v'], '%.1f' % x['v'], 'neu', '%s 收 %.1f，在近十年第 %d 百分位（%.0f–%.0f）；最高是 %s 的 %.0f（矽谷銀行倒閉）。' % (md(x['date']), x['v'], x['pct10'], x['lo10'], x['hi10'], ymd(x['max'][0])[:7], x['max'][1]),
                  '%.1f on %s, the %dth percentile of the past decade (%.0f–%.0f); the high was %.0f in %s (the SVB collapse).' % (x['v'], x['date'], x['pct10'], x['lo10'], x['hi10'], x['max'][1], x['max'][0][:7]))]
        if s30: items.append(('突破 %d 之後' % x['hi'], 'After crossing %d' % x['hi'], '%d 次' % s30['n'], '%d' % s30['n'], 'neu',
                  '2014 年起突破 %d %d 次（相隔 30 天只記第一天）：BTC 之後 30 天上漲 %d%%、中位數 %s、最差 %s（任何一天 %d%%、%s）；90 天上漲 %d%%。' % (x['hi'], s30['n'], s30['up'], pz(s30['med']), pz(s30['worst']), s30['base']['up'], pz(s30['base']['med']), s90['up']),
                  'Since 2014 it crossed %d %d times (one per 30 days): BTC was up %d%% of the time 30 days later, median %s, worst %s (any day %d%%, %s); after 90 days up %d%%.' % (x['hi'], s30['n'], s30['up'], pz(s30['med']), pz(s30['worst']), s30['base']['up'], pz(s30['base']['med']), s90['up'])))
        items.append(('分五等分', 'By fifths', '%d%%–%d%%' % (min(a['up'] for a in q), max(a['up'] for a in q)), '%d%%–%d%%' % (min(a['up'] for a in q), max(a['up'] for a in q)), 'neu',
                  '依 MOVE 高低分五等分，BTC 之後 30 天上漲的比例在 %d%% 到 %d%% 之間，最高那一等分 %d%%：高低和之後漲跌沒有固定關係。' % (min(a['up'] for a in q), max(a['up'] for a in q), q[-1]['up']),
                  'Split into fifths by MOVE level, BTC rose over the next 30 days between %d%% and %d%% of the time, %d%% in the top fifth: the level says little about what follows.' % (min(a['up'] for a in q), max(a['up'] for a in q), q[-1]['up'])))
        hz2 = 'MOVE %.1f，近十年第 %d 百分位：美債市場%s。過去 MOVE 高低和 BTC 之後怎麼走沒有固定關係，只作背景。' % (x['v'], x['pct10'], '很緊張' if x['v'] >= x['hi'] else '偏緊張' if x['pct10'] >= 70 else '不算緊張')
        he2 = 'MOVE is %.1f, the %dth percentile of the past decade: Treasury markets are %s. Past MOVE levels said little about BTC afterwards; background only.' % (x['v'], x['pct10'], 'stressed' if x['v'] >= x['hi'] else 'somewhat tense' if x['pct10'] >= 70 else 'not especially tense')
        return dict(k='move', zh='MOVE：美債波動', en='MOVE: Treasury volatility', hz='MOVE 指數', he='MOVE index', f='n1', rows=thin(x['rows'], 2, 2), p=1, rng=1100,
          ser=[ser(2, zh='MOVE', en='MOVE', col='c4', w=1.5)], refs=[dict(v=x['hi'], col='dn', zh='%d：高壓' % x['hi'], en='%d: stress' % x['hi'])],
          marks=[dict(d=dn(e['d']), v=e['v'], col='dn', up=1) for e in x['ev'][-8:]], leg=[['dn', '突破 %d（相隔 30 天只記第一天）' % x['hi'], 'Crossing %d (one per 30 days)' % x['hi'], 'ring']],
          src='ICE BofA MOVE（Yahoo）· ' + md(x['date']), srce='ICE BofA MOVE (Yahoo) · ' + x['date'], say=own(items, hz2, he2),
          dz='這是什麼：美國公債的「恐慌指數」，用一個月期公債選擇權算出來的隱含波動，就像美股的 VIX。數字越高，代表債市預期利率會大幅波動，借錢和拿債券抵押都變得不穩，宏觀帳號常拿它看全球資金緊不緊。'
             '怎麼看：上格是 BTC，下格是 MOVE，紅線是 %d，紅圈是突破 %d 的日子。'
             '要保留的地方：2014 年起依 MOVE 高低分組，BTC 之後 30 天的表現差不多；突破 %d 的次數集中在 2022–2023 年升息那段。只作讀值。' % (x['hi'], x['hi'], x['hi']),
          de='What it is: the "fear gauge" for US Treasuries, the implied volatility from one-month Treasury options, like the VIX for stocks. The higher it is, the bigger the rate swings bond markets expect, which makes borrowing and posting bonds as collateral less stable; macro accounts use it to judge how tight global money is. '
             'How to read it: BTC above, MOVE below; the red line is %d and red circles mark crossings above it. '
             'Caveats: since 2014, grouping by MOVE level shows similar BTC returns over the next 30 days, and crossings of %d cluster in the 2022–2023 hiking cycle. A reading only.' % (x['hi'], x['hi']))

    def c_dxy():   # 2026-12-19 chart-ideas：美元從 52 週高點回落 5% 之後（ideas_1219.dxy_ev、ideas1219.dxy_card）
        x = (f.get('i19') or {}).get('dxy_ev')
        if not has(x, 'rows', 500): return NA('dxyev', '美元從高點回落之後', 'After the dollar falls from its high', '美元指數（flows.i19.dxy_ev）', 'the dollar index (flows.i19.dxy_ev)')
        bd = L['meta']['bar_date']
        if x['date'] > bd:   # 2026-12-28 資料裡混進當天還沒收盤的一筆：只畫到收盤日（ideas_1219.dxy_ev 之後也會先裁掉）
            rw = [r for r in x['rows'] if r[0] <= dn(bd)]; x = dict(x, rows=rw, date=day(rw[-1][0]).isoformat(), dxy=rw[-1][2], dd=rw[-1][3])
        import ideas1219; return ideas1219.dxy_card(x, dn, thin)

    def reuse(k, zh, en):   # 已經在鏈上那一頁做好的圖，直接拿來用
        return X[k] if k in X else NA(k, zh, en, '「%s」這張圖（鏈上那一頁還沒做出來）' % zh, 'the "%s" chart (not built by the on-chain page)' % en)

    def grp(zh, en, sz, se, charts):
        for c in charts: X[c['k']] = c
        return dict(zh=zh, en=en, sz=sz, se=se, charts=charts)

    return [
        grp('機構', 'Institutions', 'ETF 和 CME 的機構資金是進還是出', 'Is institutional money in ETFs and on CME coming in or going out', [c_etf(), c_etf20(), c_treasury(), c_mnav(), c_strc(), c_cot(), c_etfb(), c_ibsi()]),
        grp('各地買盤', 'Regional demand', '美國、亞洲、韓國哪邊在買，幣往交易所進還是出', 'Which region is buying, and whether coins are moving onto or off exchanges', [c_prus(), c_prneg(), c_usdt(), c_prasia(), c_prperp(), c_kp(), c_exflow(), c_exch()]),
        grp('鏈上需求', 'On-chain demand', '新的需求接不接得住供給，新的錢有沒有進來', 'Is new demand absorbing supply, and is new money arriving', [c_ad(), c_dmd(), c_capflow(), c_grad(), c_rcliq(), c_rlc(), c_stab(), c_ssro(), c_txu()]),
        grp('大戶與長期持有者', 'Whales and long-term holders', '大戶和長期持有者在加碼、出貨還是不動', 'Are whales and long-term holders adding, distributing or sitting still',
            [c_whale(), c_whalet(), c_whcorr(), c_whstrip(), reuse('lthnet', '長期持有者 30 日淨部位變化', 'LTH 30-day net position change'), reuse('lsrchg', '長短期供給比 30 日變化', 'LTH/STH supply ratio, 30-day change'),
             reuse('sthd', '短期持有者供給 90 天變化', 'STH supply, 90-day change'), reuse('dorm', 'Dormancy', 'Dormancy'), c_supliq()]),
        grp('主動買賣', 'Taker flow', '誰在用市價主動買、誰在主動賣', 'Who is hitting the market to buy, and who to sell', [c_svd(), c_cvd(), c_tk()]),
        grp('大環境', 'Macro', '美股、黃金、流動性、景氣、利率和美元怎麼走', 'What stocks, gold, liquidity, the business cycle, rates and the dollar are doing', [c_stk(), c_fedx(), c_netliq(), c_pmi(), c_r2y(), c_fed(), c_crd(), c_jpy(), c_dvix(), c_gliq(), c_move(), c_dxy(), c_macro()]),
    ]
