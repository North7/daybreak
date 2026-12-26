# -*- coding: utf-8 -*-
"""買盤頁的讀數（2026-11-17，取代舊版抽來的讀數；規則見 reads.py）。每個函式回傳 (一句結論中, 英, [最多三條事實])"""
import datetime as dt
from reads import sg, pc, pu, n0, sn0, wan, kb, yi, bn, md, ymd, ym, ord_en, it, M, mde, ymde, yme, lth_excl

def etf(L):
    E = [e for e in L['flows']['etf'] if not e.get('partial')]
    if len(E) < 8: return None
    last = E[-1]; s = 1 if last['musd'] >= 0 else -1; run = []
    for e in reversed(E):
        if (1 if e['musd'] >= 0 else -1) != s: break
        run.append(e)
    tot = sum(e['musd'] for e in run); f5 = sum(e['musd'] for e in E[-5:]); px = L['price']['bar']['c']; btc = tot * 1e6 / px
    days = (dt.date.fromisoformat(last['d']) - dt.date.fromisoformat(run[-1]['d'])).days + 1; mined = days * 450
    wz, we = ('淨流出', 'net outflows') if s < 0 else ('淨流入', 'net inflows')
    sz = '現貨 ETF 連 %d 個交易日%s，合計 %s（到 %s）。' % (len(run), wz, yi(abs(tot), False), md(last['d']))
    se = 'Spot ETFs have seen %d straight trading days of %s, %s in all (to %s).' % (len(run), we, bn(abs(tot), False), mde(last['d']))
    return sz, se, [
        it('最近完整日', 'Latest full day', yi(last['musd']), bn(last['musd']), 'down' if last['musd'] < 0 else 'up', '%s 的%s。' % (md(last['d']), '淨流出' if last['musd'] < 0 else '淨流入'), 'Net %s on %s.' % ('outflow' if last['musd'] < 0 else 'inflow', mde(last['d']))),
        it('這一段合計', 'This run', yi(tot), bn(tot), 'down' if s < 0 else 'up', '換算約 %s，是同期礦工新挖約 %s 顆的 %.1f 倍。' % (wan(abs(btc), False), n0(mined), abs(btc) / mined),
           'About %s at today\'s close, %.1f times the roughly %s BTC miners issued over the same days.' % (kb(abs(btc), False), abs(btc) / mined, n0(mined))),
        it('近 5 個交易日', 'Last 5 trading days', yi(f5), bn(f5), 'down' if f5 < 0 else 'up', '看連續方向和 5–7 天合計，比單日重要。', 'The run and the 5–7 day total matter more than any single day.')]

def cot(L):
    c = L['flows']['cot']; d = md(c['date'])
    sz = '槓桿基金淨%s %s、資產管理機構淨%s %s（%s 持倉）。' % ('空' if c['lev'] < 0 else '多', wan(abs(c['lev']), False), '多' if c['am'] >= 0 else '空', wan(abs(c['am']), False), d)
    se = 'Leveraged funds are net %s %s and asset managers net %s %s (positions as of %s).' % ('short' if c['lev'] < 0 else 'long', kb(abs(c['lev']), False), 'long' if c['am'] >= 0 else 'short', kb(abs(c['am']), False), mde(c['date']))
    return sz, se, [
        it('槓桿基金', 'Leveraged funds', wan(c['lev']), kb(c['lev']), 'neu', '4 週前比 %s。空單多半是基差交易，淨空不等於看空。' % wan(c['lev4']), '%s versus four weeks ago. Their shorts are mostly basis trades, so net short is not a bearish bet.' % kb(c['lev4'])),
        it('資產管理機構', 'Asset managers', wan(c['am']), kb(c['am']), 'neu', '4 週前比 %s；%s 年以來第 %d 百分位。' % (wan(c['am4']), c['since'][:4], round(c['am_pct'])), '%s versus four weeks ago; the %s percentile since %s.' % (kb(c['am4']), ord_en(c['am_pct']), c['since'][:4])),
        it('CME 未平倉', 'CME open interest', wan(c['oi'], False), kb(c['oi'], False), 'neu', '比一年前%s %.0f%%。' % ('少' if c['oi52'] < 0 else '多', abs(c['oi52'])), '%.0f%% %s than a year ago.' % (abs(c['oi52']), 'lower' if c['oi52'] < 0 else 'higher'))]

def pr_us(L):
    p = L['flows']['cb_premium']; u = p['usdt']; r = p['raw']; lo, hi = p['band']
    v_ = [q[1] for q in p['rows']]; a7 = [sum(v_[i - 6:i + 1]) / 7 for i in range(6, len(v_))]; rk = 1 + sum(1 for a in a7[:-1] if a < a7[-1])   # 7 日平均在資料起點以來排第幾低（和 cb_premium.py 同一份每日值）
    st = ('比海外弱' if p['avg7'] < lo else '比海外積極' if p['avg7'] > hi else '和海外差不多'); ste = ('weaker than offshore' if p['avg7'] < lo else 'stronger than offshore' if p['avg7'] > hi else 'about the same as offshore')
    sz = '扣掉 USDT 後，兩地價差 7 日平均 %s：美國買盤%s。' % (pc(p['avg7'], 3), st); se = 'Net of USDT, the 7-day average gap is %s: US buying is %s.' % (pc(p['avg7'], 3), ste)
    return sz, se, [
        it('7 日平均', '7-day average', pc(p['avg7'], 3), pc(p['avg7'], 3), 'down' if rk <= len(a7) * .05 else 'neu', '扣掉 USDT 後；%s 以來 %d 天裡排第 %d 低（第 %d 百分位）。30 日平均 %s，第 %d 百分位。' % (ym(p['since']), len(a7), rk, round(p['avg7_pct_own']), pc(p['avg30'], 3), round(p['avg30_pct_own'])),
           'Net of USDT; the %s lowest of %d days since %s (the %s percentile). The 30-day average is %s, the %s percentile.' % (ord_en(rk), len(a7), yme(p['since']), ord_en(p['avg7_pct_own']), pc(p['avg30'], 3), ord_en(p['avg30_pct_own']))),
        it('一般看到的溢價', 'The usual premium', pc(r['avg7'], 3), pc(r['avg7'], 3), 'neu', '沒扣 USDT 的 7 日平均；其中 %s 是 USDT 自己不等於 1 美元。' % pc(u['disc7'], 3), 'The 7-day average before netting out USDT; %s of it is USDT itself trading off $1.' % pc(u['disc7'], 3)),
        it('USDT 對美元', 'USDT vs the dollar', '%.4f' % u['px'], '$%.4f' % u['px'], 'neu', '7 日平均 %s，近四年只有 %d%% 的日子更低；折價代表有人把穩定幣換回美元。' % (pc(u['disc7'], 2), round(u['disc7_pct_own'])),
           '7-day average %s; lower on only %d%% of days in four years. A discount means stablecoins are being swapped back into dollars.' % (pc(u['disc7'], 2), round(u['disc7_pct_own'])))]

def pr_asia(L):
    u = L['flows']['premium3']['usdt']; v = u['pct']
    st, ste = ('接近匯率，亞洲買賣大致平衡' if abs(v) < .5 else '高於匯率，亞洲買盤積極' if v > 0 else '低於匯率，亞洲有人在換回人民幣'), ('close to the exchange rate: buying and selling in Asia are balanced' if abs(v) < .5 else 'above the exchange rate: Asian buyers are keen' if v > 0 else 'below the exchange rate: Asian holders are cashing out')
    return '亞洲場外 USDT 溢價 %s，%s。' % (pc(v, 2), st), 'The Asian OTC USDT premium is %s, %s.' % (pc(v, 2), ste), [
        it('OKX 場外 USDT', 'OKX OTC USDT', '%.3f 人民幣' % u['mid'], 'CNY %.3f' % u['mid'], 'neu', '匯率 %.3f；只有每日快照（%s）。' % (u['fx'], u['ts'][:10].replace('-', '/')), 'Exchange rate %.3f; one snapshot a day (%s).' % (u['fx'], ymde(u['ts'][:10])))]

def pr_perp(L):
    p = L['flows']['premium3']['perp']; q = p['avg7_pct_own']
    st, ste = ('永續偏貴，槓桿多頭偏擠' if q >= 85 else '永續偏便宜，槓桿偏空' if q <= 15 else '和平常差不多，槓桿沒有明顯偏向'), ('perps are rich and leveraged longs crowded' if q >= 85 else 'perps are cheap and leverage leans short' if q <= 15 else 'about normal, with leverage leaning neither way')
    return 'OKX 永續對現貨 %s（7 日平均），%s。' % (pc(p['avg7'], 3), st), 'OKX perps versus spot are %s (7-day average): %s.' % (pc(p['avg7'], 3), ste), [
        it('7 日平均', '7-day average', pc(p['avg7'], 3), pc(p['avg7'], 3), 'neu', '平常（30 日平均）%s；近 %d 天第 %d 百分位。' % (pc(p['avg30'], 3), p['n'], round(q)), 'Normal (30-day average) is %s; the %s percentile of the last %d days.' % (pc(p['avg30'], 3), ord_en(q), p['n']))]

def kp(L):
    k = L['flows']['kp']; h = k['hot90']; b = k['base90']; hot = k['a7'] >= 5
    sz = ('韓國溢價 %s（7 日平均），韓國散戶在追價。' if hot else '韓國溢價 %s（7 日平均），在常態範圍，韓國散戶沒有明顯追價。') % pc(k['a7'], 2)
    se = ('The Korean premium is %s (7-day average): Korean retail is chasing.' if hot else 'The Korean premium is %s (7-day average), within its normal range: no sign of Korean retail chasing.') % pc(k['a7'], 2)
    lh = k['hot'][-1]
    return sz, se, [
        it('7 日平均', '7-day average', pc(k['a7'], 2), pc(k['a7'], 2), 'warn' if hot else 'neu', '最新一天 %s、30 日 %s；近 4 年第 %d 百分位。' % (pc(k['value'], 2), pc(k['a30'], 2), round(k['pct4'])), 'Latest day %s, 30-day %s; the %s percentile over four years.' % (pc(k['value'], 2), pc(k['a30'], 2), ord_en(k['pct4']))),
        it('衝上 5% 之後', 'After topping 5%', '%d/%d' % (h['up'], h['n']), '%d/%d' % (h['up'], h['n']), 'neu', '90 天後上漲的次數，中位數 %s；任一天是 %d%% 上漲、%s。' % (pc(h['med']), b['up'], pc(b['med'])), 'Rises 90 days later, median %s; any day: %d%% up, %s.' % (pc(h['med']), b['up'], pc(b['med']))),
        it('最近一次', 'Last time', ym(lh['start']), yme(lh['start']), 'neu', '%s 衝上 5%%（$%s），90 天後 %s。' % (ymd(lh['start']), n0(lh['price']), pc(lh['r90']) if lh.get('r90') is not None else '還沒滿 90 天'), 'Topped 5%% on %s at $%s; %s 90 days later.' % (ymde(lh['start']), n0(lh['price']), pc(lh['r90']) if lh.get('r90') is not None else 'not yet'))]

def _exm(L):
    """交易所公告的內部搬移（pipeline/exch_moves.py）：(摘要, 名稱中文, 名稱英文)；最近 30 天沒有加回任何東西就回傳 None"""
    m = (L['onchain'].get('exchange') or {}).get('exchange_moves')
    if not m or not m.get('sum30'): return None
    return m, '、'.join(q['zh'] for q in m['sets']), ', '.join(q['en'] for q in m['sets'])


def exflow(L):
    x = L['flows']['exflow']; o, i_, b = x['out_r90'], x['in_r90'], x['base90']; xm = _exm(L)
    mz = '已加回 %s搬走的 %s（資料源記成流出，幣其實還在交易所）；不加回是 %s。' % (xm[1].replace('公告換冷錢包', '換冷錢包'), wan(xm[0]['sum30'], False), wan(x['s30'] - xm[0]['sum30'])) if xm else ''
    me = ' Adds back %s moved in the %s (the source logs it as an outflow, but the coins never left the exchange); without it the total is %s.' % (kb(xm[0]['sum30'], False), xm[2], kb(x['s30'] - xm[0]['sum30'])) if xm else ''
    sz = ('幣在離開交易所：30 天合計 %s，已連續 %d 天淨流出。' if x['s30'] < 0 else '幣在流入交易所：30 天合計 %s，已連續 %d 天淨流入。') % (wan(x['s30']), x['run'])
    se = ('Coins are leaving exchanges: %s over 30 days, net outflows for %d days.' if x['s30'] < 0 else 'Coins are moving onto exchanges: %s over 30 days, net inflows for %d days.') % (kb(x['s30']), x['run'])
    return sz, se, [
        it('30 天合計', '30-day total', wan(x['s30']), kb(x['s30']), 'neu', '近 4 年第 %d 百分位；30 天前 %s。' % (round(x['pct4']), wan(x['s30_30'])) + mz, 'The %s percentile over four years; %s thirty days ago.' % (ord_en(x['pct4']), kb(x['s30_30'])) + me),
        it('強流出之後', 'After heavy outflows', '%d/%d' % (o['up'], o['n']), '%d/%d' % (o['up'], o['n']), 'neu', '進入近 4 年最低 10%% 後 90 天上漲次數，中位數 %s%s（任一天 %d%%、%s）。' % (pc(o['med']), ('、最差 %s' % pc(o['worst'])) if o.get('worst') is not None else '', b['up'], pc(b['med'])), 'Rises 90 days after entering the lowest 10%%, median %s%s (any day: %d%%, %s).' % (pc(o['med']), (', worst %s' % pc(o['worst'])) if o.get('worst') is not None else '', b['up'], pc(b['med']))),
        it('強流入之後', 'After heavy inflows', '%d/%d' % (i_['up'], i_['n']), '%d/%d' % (i_['up'], i_['n']), 'neu', '中位數 %s。流量本身分不出方向，要和價格一起看。' % pc(i_['med']), 'Median %s. Flows alone do not tell direction; read them with price.' % pc(i_['med']))]

def exch(L):
    e = L['onchain']['exchange']; c30, c90 = e['exchange_supply_chg30_pct'], e['exchange_supply_chg90_pct']; xm = _exm(L)
    sz = '交易所供給 %s，30 天 %s（幣在%s交易所）。' % (pu(e['exchange_supply_share_pct'], 2), pc(c30, 2), '流入' if c30 > 0 else '離開')
    se = 'Exchange supply is %s, %s over 30 days (coins are %s exchanges).' % (pu(e['exchange_supply_share_pct'], 2), pc(c30, 2), 'moving onto' if c30 > 0 else 'leaving')
    return sz, se, [
        it('30 天', '30 days', pc(c30, 2), pc(c30, 2), 'neu', '流入代表潛在賣壓增加，流出代表幣被提走保管。' if c30 > 0 else '幣被提走保管，潛在賣壓減少。', 'Inflows add potential selling; outflows mean coins are being withdrawn.' if c30 > 0 else 'Coins are being withdrawn, which lowers potential selling.'),
        it('90 天', '90 days', pc(c90, 2), pc(c90, 2), 'neu', ('和 30 天方向相反，趨勢還不明確。' if (c30 > 0) != (c90 > 0) else '和 30 天同方向。'), ('The opposite direction to 30 days, so the trend is unclear.' if (c30 > 0) != (c90 > 0) else 'The same direction as 30 days.'))] + (
        [it('已加回的內部搬移', 'Internal transfer added back', wan(xm[0]['sum30'], False), kb(xm[0]['sum30'], False), 'neu',
            '%s：幣搬到新公告的地址，資料源還沒把新地址算進交易所，會多記一筆流出。這裡把它算回交易所；不算回的話 30 天是 %s。' % (xm[1], pc(e['exchange_supply_chg30_raw_pct'], 2)),
            '%s: the coins went to newly announced addresses that the data source does not yet count as the exchange, so it logs an extra outflow. They are counted back here; without that the 30-day change is %s.' % (xm[2], pc(e['exchange_supply_chg30_raw_pct'], 2)))] if xm and e.get('exchange_supply_chg30_raw_pct') is not None else [])

def _adparts(x, t, diff):   # 2026-12-09 使用者說「修」：搬家和回音分開寫，各自往哪個方向推讀數；cut 是兩者相抵後的淨額，不能寫成「其中 N 是搬家」
    rg = lambda dd, f: f(dd[0]) + ('–' + f(dd[-1]) if len(dd) > 1 else '')
    if x.get('mv' + t) is None:
        return ('搬家和回音相抵後讓讀數%s了 %s（疑似交易所或託管整理錢包，不是真的需求）。' % ('低' if diff < 0 else '高', wan(abs(diff), False)),
                'Net of each other, reshuffles and echoes %s the reading by %s (likely an exchange or custodian moving wallets, not real demand). ' % ('lowered' if diff < 0 else 'raised', kb(abs(diff), False)))
    ec, mv, ecd, mvd = x['ec' + t], x['mv' + t], x['ecd' + t], x['mvd' + t]
    z = ([('%s 是一年前搬家的回音（1 年以上的幣一下多了 %s，把讀數壓低）' % (rg(ecd, md), wan(ec, False)))] if ec else []) + \
        ([('%s 是搬家（1 年以上的幣一下少了 %s，把讀數墊高）' % (rg(mvd, md), wan(mv, False)))] if mv else [])
    e = ([('%s is the echo of a reshuffle a year ago (coins held a year or more jumped %s, pulling the reading down)' % (rg(ecd, mde), kb(ec, False)))] if ec else []) + \
        ([('%s is a reshuffle (coins held a year or more fell %s, pushing the reading up)' % (rg(mvd, mde), kb(mv, False)))] if mv else [])
    return ('；'.join(z) + '，都是疑似交易所或託管整理錢包，不是真的需求。', '; '.join(e) + '; both look like an exchange or custodian moving wallets, not real demand. ')

def ad(L):   # 2026-11-27 搬家或它一年後的回音落在窗口裡時，讀數改用扣掉它們的版本（stage_viz.ad_viz 的 adj），原始數字放在說明裡
    a = L['onchain']['ad']; y = a['y1']; cb = y['combo']; x = a.get('adj') or {}
    o30 = bool(x.get('on30')); o1 = bool(x.get('on1y')) and x.get('y1') is not None
    v30 = x['value'] if o30 else a['value']; v1 = x['y1'] if o1 else y['value']; neg = v30 < 0 and v1 < 0
    mv = [m for m in a.get('moves') or [] if any(m['start'] <= d <= m['end'] for d in x.get('days30') or [])]
    kz, ke = ('搬家', 'reshuffle') if mv else ('一年前搬家的回音', 'echo of a reshuffle a year ago')
    dd = x.get('days30') or []; dz_ = md(dd[0]) + ('–' + md(dd[-1]) if len(dd) > 1 else '') if dd else ''; de_ = mde(dd[0]) + ('–' + mde(dd[-1]) if len(dd) > 1 else '') if dd else ''
    tz = '扣掉%s之後還是負的。' % kz if o30 and neg else ''; te = ' Still negative after taking out the %s.' % ke if o30 and neg else ''
    view = it('我們的看法', 'Our read', '需求偏弱' if neg else '需求接得住', 'Demand is weak' if neg else 'Demand is holding', 'warn' if neg else 'neu',
              ('30 天和 1 年都是負的：新買盤追不上舊幣沉澱的速度。' + tz if neg else '至少有一個時間尺度是正的：新買盤還接得住沉澱的速度。'),
              ('Both the 30-day and 1-year readings are negative: old coins being taken up cannot keep pace with coins ageing past a year.' + te if neg else 'At least one horizon is positive: new buying still keeps pace with coins settling.'), view=1)
    sz = ('30 天和 1 年的表觀需求都是負的，新買盤偏弱。' if neg else '表觀需求 30 天 %s。' % wan(v30)); se = ('Apparent demand is negative over both 30 days and a year: new buying is weak.' if neg else 'Apparent demand over 30 days is %s.' % kb(v30))
    if o30:
        eo = x.get('ec30') if x.get('mv30') is not None else not mv; lz, le = ('搬家和回音', 'reshuffle & echo') if mv and eo else ('搬家', 'reshuffle') if mv else ('回音', 'echo')
        i30 = it('30 天（扣掉%s）' % lz, '30 days (ex-%s)' % le, wan(v30), kb(v30), 'warn' if v30 < 0 else 'neu',
                 '原始讀數 %s，%s 年以來 %d%% 的日子比現在低。%s扣掉之後是 %s 年以來 %d%% 的日子比現在低。' % (wan(a['value']), a['since'][:4], round(a['pct']), _adparts(x, '30', a['value'] - v30)[0], a['since'][:4], round(x['pct'])),
                 'The raw reading is %s; %d%% of days since %s were lower. %sExcluding them, %d%% of days since %s were lower.' % (kb(a['value']), round(a['pct']), a['since'][:4], _adparts(x, '30', a['value'] - v30)[1], round(x['pct']), a['since'][:4]))
    else:
        i30 = it('30 天', '30 days', wan(a['value']), kb(a['value']), 'warn' if a['value'] < 0 else 'neu', '新挖 %s，1 年以上沒動的幣多了 %s；%s 年以來第 %d 百分位。' % (wan(a['issued30'], False), wan(a['inact_chg30'], False), a['since'][:4], round(a['pct'])),
                 '%s newly mined while coins unmoved for a year rose %s; the %s percentile since %s.' % (kb(a['issued30'], False), kb(a['inact_chg30'], False), ord_en(a['pct']), a['since'][:4]))
    cz = '%s 年以來這種組合 %d 天，之後 90 天 %d%% 上漲（任一天 %d%%）。' % (cb['since'][:4], cb['days'], cb['up90_pct'], cb['all_up90_pct']); ce = 'This combination came on %d days since %s; %d%% rose over the next 90 days (any day: %d%%).' % (cb['days'], cb['since'][:4], cb['up90_pct'], cb['all_up90_pct'])
    if o1:
        if x.get('mv1y') is not None:
            pz = '、'.join(([('回音讓 1 年以上的幣多了 %s' % wan(x['ec1y'], False))] if x['ec1y'] else []) + ([('搬家讓它少了 %s' % wan(x['mv1y'], False))] if x['mv1y'] else []))
            pe = ', '.join(([('the echo added %s to coins held a year or more' % kb(x['ec1y'], False))] if x['ec1y'] else []) + ([('the reshuffle took %s away' % kb(x['mv1y'], False))] if x['mv1y'] else []))
            cz = '已扣掉搬家和回音：%s（原始 %s）。' % (pz, wan(y['value'])) + cz; ce = 'Reshuffles and echoes excluded: %s (raw %s). ' % (pe, kb(y['value'])) + ce
        else: cz = '已扣掉搬家和回音（原始 %s）。' % wan(y['value']) + cz; ce = 'Reshuffles and echoes excluded (raw %s). ' % kb(y['value']) + ce
    return sz, se, [view, i30, it('1 年', '1 year', wan(v1), kb(v1), 'neu', cz, ce)]

def dmd(L):
    d = L['onchain']['dmd']; r, b = d['r60'], d['base60']; f = d['flips'][-1]
    both = not d['spot_pos'] and not d['perp_pos']
    sz = ('現貨和永續的需求都在減，兩邊都沒有新買盤。' if both else '現貨需求 %s、永續需求 %s。' % ('增' if d['spot_pos'] else '減', '增' if d['perp_pos'] else '減'))
    se = ('Spot and perpetual demand are both shrinking: no new buying on either side.' if both else 'Spot demand is %s and perpetual demand is %s.' % ('rising' if d['spot_pos'] else 'falling', 'rising' if d['perp_pos'] else 'falling'))
    return sz, se, [
        it('現貨（30 天）', 'Spot (30 days)', wan(d['spot']), kb(d['spot']), 'down' if d['spot'] < 0 else 'up', '表觀需求 30 天。', 'Apparent demand over 30 days.'),
        it('永續（30 天）', 'Perps (30 days)', yi(d['perp']), bn(d['perp']), 'down' if d['perp'] < 0 else 'up', 'OKX 永續主動買 − 主動賣。', 'OKX perpetual taker buys minus sells.'),
        it('現貨轉正之後', 'After spot turns positive', '%d/%d' % (r['up'], r['n']), '%d/%d' % (r['up'], r['n']), 'neu', '60 天後上漲次數，中位數 %s（任一天 %d%%、%s）；上次 %s。' % (pc(r['med']), b['up'], pc(b['med']), ymd(f['date'])), 'Rises 60 days later, median %s (any day: %d%%, %s); last on %s.' % (pc(r['med']), b['up'], pc(b['med']), ymde(f['date'])))]

def capflow(L):
    c = L['onchain']['capflow']; p1, py = c['peaks_m1'], c['peaks_y12']
    a30, s30 = c.get('adj30'), c.get('step30') or 0
    d1 = dt.date.fromisoformat(c['date'])
    age = lambda x: (d1 - dt.date.fromisoformat(x[0])).days
    st = next((x for x in reversed(c.get('steps') or []) if x[2] == 'age1' and age(x) < 365 and x[1] >= 2), None)   # 2026-12-02：一年內最近一階「整批滿一年」（2 點以上）
    rise = a30 > 0 if a30 is not None else c['y12'] > c['y12_30']
    if c['m1'] >= 25: sz, se = '一個月內換手 %s，投機在升溫。' % pu(c['m1']), 'Coins turned over within a month are %s: speculation is heating up.' % pu(c['m1'])
    elif s30 >= 1 and st and age(st) < 30:
        ch = c['y12'] - c['y12_30']
        sz = '一個月內換手 %s、1–2 年沒動 %s。30 天升的 %.1f 點裡，%.1f 點是 %s 一天整批幣滿一年，不等於新的長線買盤；扣掉之後%s。' % (pu(c['m1']), pu(c['y12']), ch, s30, md(st[0]), '還升 %.1f 點' % a30 if rise else '沒有增加')
        se = 'Coins turned over within a month are %s and those unmoved for 1–2 years %s. Of the %.1f-point 30-day rise, %.1f came from one batch passing the one-year mark on %s, not new long-term buying; %s.' % (pu(c['m1']), pu(c['y12']), ch, s30, mde(st[0]), 'net of it the share still rose %.1f points' % a30 if rise else 'net of it there is no rise')
    else:
        sz = '一個月內換手 %s、1–2 年沒動 %s：沒有投機狂熱，%s。' % (pu(c['m1']), pu(c['y12']), '長線比重在升' if rise else '長線比重沒有增加')
        se = 'Coins turned over within a month are %s and those unmoved for 1–2 years %s: no speculative frenzy, and the long-term share is %s.' % (pu(c['m1']), pu(c['y12']), 'rising' if rise else 'not rising')
    items = [
        it('1 個月內換手', 'Turned over in a month', pu(c['m1']), pu(c['m1']), 'neu', '一年前 %s；週期頂部會衝高（%s %s、%s %s）。' % (pu(c['m1_1y']), ym(p1[1][0]), pu(p1[1][1]), ym(p1[3][0]), pu(p1[3][1])), '%s a year ago; it spikes near cycle tops (%s at %s, %s at %s).' % (pu(c['m1_1y']), pu(p1[1][1]), yme(p1[1][0]), pu(p1[3][1]), yme(p1[3][0]))),
        it('1–2 年沒動', 'Unmoved 1–2 years', pu(c['y12']), pu(c['y12']), 'up' if rise else 'neu', '一年前 %s、30 天前 %s；熊底附近最大（%s %s），多半是放滿一年的幣。' % (pu(c['y12_1y']), pu(c['y12_30']), ym(py[-2][0]), pu(py[-2][1])),
           '%s a year ago and %s thirty days ago; it peaks near bear-market bottoms (%s at %s). Mostly coins passing the one-year mark, so partly just time.' % (pu(c['y12_1y']), pu(c['y12_30']), pu(py[-2][1]), yme(py[-2][0])))]
    if st:
        y2 = dt.date.fromisoformat(st[0]).replace(year=int(st[0][:4]) + 1).isoformat()[:7]
        src = ('一年前 %s 一天移動的大批幣（一個月內那條當天 +%.1f 點）' % (ymd(st[3]), st[4])) if st[3] and st[4] else '一年前同一天移動的大批幣'
        srce = ('a large batch moved on %s (the one-month line jumped %.1f points that day)' % (ymde(st[3]), st[4])) if st[3] and st[4] else 'a large batch moved on the same day a year earlier'
        items.append(it('整批滿一年', 'One batch aging', '+%.1f 點' % st[1], '+%.1f pts' % st[1], 'neu',
           '%s 一天：%s剛好滿一年。這是時間到，不是買進；那批幣當初也可能只是交易所或託管整理錢包。%s 這批滿兩年，線會掉一階，那是變老，不是賣出。' % (md(st[0]), src, y2.replace('-', '/')),
           'On %s %s passed the one-year mark. That is time passing, not buying, and the original move may have been an exchange or custodian reshuffling wallets. When it turns two in %s the line will drop a step: aging, not selling.' % (mde(st[0]), srce, yme(y2 + '-01'))))
    return sz, se, items

def grad(L):
    g = L['onchain']['grad']; b = g['back120']; z1, z3 = g['z120'], g['z30']
    dz = lambda z: '價格跌得比資金撤出快很多' if z <= -1 else '價格漲得比資金流入快很多' if z >= 1 else '價格和資金大致同步'
    de = lambda z: 'price is falling much faster than capital is leaving' if z <= -1 else 'price is rising much faster than capital is arriving' if z >= 1 else 'price and capital are roughly in step'
    d1, d3 = g['div120'][-1], g['div30'][-1]; kz = lambda d: '底背離' if d['kind'] == 'bot' else '頂背離'; ke = lambda d: 'bullish divergence' if d['kind'] == 'bot' else 'bearish divergence'
    sh = lambda z: '價格偏弱' if z <= -1 else '價格偏強' if z >= 1 else '大致同步'
    return '近 30 天%s；120 天%s（%s 個標準差）。' % (dz(z3), sh(z1), sg(z1, 2)), 'Over 30 days %s; over 120 days %s (%s standard deviations).' % (de(z3), de(z1), sg(z1, 2)), [
        it('大級別（120 日）', '120-day', sg(z1, 2), sg(z1, 2), 'neu', '最近一次背離：%s %s。' % (ymd(d1['date']), kz(d1)), 'Last divergence: %s on %s.' % (ke(d1), ymde(d1['date']))),
        it('小級別（30 日）', '30-day', sg(z3, 2), sg(z3, 2), 'neu', '最近一次背離：%s %s。小級別容易被消息打破。' % (ymd(d3['date']), kz(d3)), 'Last divergence: %s on %s. The short scale is easily broken by news.' % (ke(d3), ymde(d3['date']))),
        it('120 日背離之後', 'After 120-day divergences', '%d/%d' % (b['bot']['r90']['up'], b['bot']['r90']['n']), '%d/%d' % (b['bot']['r90']['up'], b['bot']['r90']['n']), 'neu',
           '底背離 90 天後上漲的次數，中位數 %s；頂背離 %d/%d、中位數 %s。' % (pc(b['bot']['r90']['med']), b['top']['r90']['up'], b['top']['r90']['n'], pc(b['top']['r90']['med'])),
           'Rises 90 days after a bullish divergence, median %s; after a bearish one %d/%d, median %s.' % (pc(b['bot']['r90']['med']), b['top']['r90']['up'], b['top']['r90']['n'], pc(b['top']['r90']['med'])))]

def rcliq(L):
    r = L['flows']['rc_liq']; e = r['last_episode']; z = r['chg30_pct'] <= 0
    sz = ('已實現市值 30 天 %s，新資金停止流入已 %d 天。' % (pc(r['chg30_pct'], 2), r['state_run_days']) if z else '已實現市值 30 天 %s，新資金還在流入。' % pc(r['chg30_pct'], 2))
    se = ('Realized cap is %s over 30 days: new money stopped coming in %d days ago.' % (pc(r['chg30_pct'], 2), r['state_run_days']) if z else 'Realized cap is %s over 30 days: new money is still coming in.' % pc(r['chg30_pct'], 2))
    return sz, se, [
        it('30 天變化', '30-day change', pc(r['chg30_pct'], 2), pc(r['chg30_pct'], 2), 'down' if z else 'up', '90 天 %s、180 天 %s。只是資金背景，不是買賣訊號。' % (pc(r['chg90_pct'], 2), pc(r['chg180_pct'], 2)), '%s over 90 days and %s over 180. Background, not a trade signal.' % (pc(r['chg90_pct'], 2), pc(r['chg180_pct'], 2))),
        it('上一次停止流入', 'Last stall', '%d 天' % e['days'], '%d days' % e['days'], 'neu', '%s–%s。' % (ymd(e['start']), ymd(e['end'])), '%s to %s.' % (ymde(e['start']), ymde(e['end'])))]

def rlc(L):   # 2026-11-22 獨立的卡「流動性週期」（Checkonchain Liquidity Index；collect.py G1b-2）
    li = L['flows']['rc_liq']['li']
    v = '%.2f' % li['idx']; z0 = li['idx'] < 1e-6; yrs = sorted({e['start'][:4] for e in li.get('zero_eps') or [] if not e.get('ongoing')})
    bk = next((b for b in li.get('buckets') or [] if b['lo'] <= li['idx'] < b['hi']), None)
    if z0:
        sz = '流動性指數 0：已實現市值創一年新低。2013 年以來只有 %s 出現過，都在週期底部附近，但碰到後價格還可能再跌。' % '、'.join(yrs)
        se = 'Liquidity index at 0: realized cap is at a one-year low. Since 2013 this happened only in %s, each near a cycle bottom, though price could still fall after the first touch.' % ', '.join(yrs)
    else:
        sz = '流動性指數 %s，已實現市值離 %s 的一年低點還有 %s，跌破就是 0。' % (v, ymd(li['low365']), pc(li['gap365_pct'], 1).lstrip('+'))
        se = 'Liquidity index %s; realized cap is %s above its one-year low of %s, and a break below it puts the index at 0.' % (v, pc(li['gap365_pct'], 1).lstrip('+'), ymde(li['low365']))
    fst = {}
    for e in li.get('zero_eps') or []:
        if not e.get('ongoing'): fst.setdefault(e['start'][:4], e)   # 2015 有兩小段，算一輪、用第一段
    ez = [fst[y] for y in sorted(fst)]
    items = [it('30／90／365 天位置', '30 / 90 / 365-day', '%.2f / %.2f / %.2f' % (li['c30'], li['c90'], li['c365']), '%.2f / %.2f / %.2f' % (li['c30'], li['c90'], li['c365']), 'neu',
                '每一個是已實現市值在那段期間最低～最高之間的位置（0＝最低、1＝最高），指數是三個的平均。一週前指數 %.2f。' % li['prev7'], 'Each is where realized cap sits between that window\'s low and high (0 = low, 1 = high); the index is their average. A week ago it was %.2f.' % li['prev7'])]
    if bk and bk['n'] and not z0:
        rz = '%.1f–%.1f' % (bk['lo'], min(1, bk['hi'])) if bk['hi'] < 1 else '1'
        items.append(it('指數在 %s 之後 180 天' % rz, '180 days after %s' % rz, pc(bk['med180']), pc(bk['med180']), 'neu',
                        '2013 年以來的中位數，上漲的日子 %d%%（平常是約 62%%）。相鄰日子重疊，樣本不獨立，只作參考。' % bk['up180'], 'Median since 2013; up on %d%% of days (about 62%% normally). Overlapping days, so not independent; a reference only.' % bk['up180']))
    if ez:
        items.append(it('過去到 0 的時候', 'Past touches of 0', '%d 輪' % len(ez), '%d cycles' % len(ez), 'neu',
                        '%s：第一次碰到 0 時價格離高點 %s，之後最多再跌 %s，一年後 %s。' % ('、'.join(e['start'][:4] for e in ez), '、'.join(pc(e['dd_ath']) for e in ez), '、'.join(pc(e['low_pct']) if e['low_pct'] else '0%' for e in ez), '、'.join(pc(e['fwd365']) for e in ez if e['fwd365'] is not None)),
                        '%s: at the first touch price was %s from its high, then fell at most a further %s, and was %s a year later.' % (', '.join(e['start'][:4] for e in ez), ', '.join(pc(e['dd_ath']) for e in ez), ', '.join(pc(e['low_pct']) if e['low_pct'] else '0%' for e in ez), ', '.join(pc(e['fwd365']) for e in ez if e['fwd365'] is not None))))
    return sz, se, items

def stab(L):
    s = L['flows']['stables']; dn = s['chg30_pct'] < 0
    sz = '穩定幣 %s 億美元，30 天%s %s 億（%s），%s。' % (n0(s['usd_b'] * 10), '少' if dn else '多', n0(abs(s['chg30_usd_b']) * 10), pc(s['chg30_pct'], 2), '場外美元在萎縮' if dn else '場外美元在增加')
    se = 'Stablecoin supply is $%.1fB, %s $%.1fB (%s) over 30 days: %s.' % (s['usd_b'], 'down' if dn else 'up', abs(s['chg30_usd_b']), pc(s['chg30_pct'], 2), 'sideline dollars are shrinking' if dn else 'sideline dollars are growing')
    return sz, se, [
        it('30 天', '30 days', '%s 億美元' % sn0(s['chg30_usd_b'] * 10), sg(s['chg30_usd_b']) + 'B', 'down' if dn else 'up', '%s，2021 年以來第 %d 百分位。' % (pc(s['chg30_pct'], 2), round(s['pct30'])), '%s, the %s percentile since 2021.' % (pc(s['chg30_pct'], 2), ord_en(s['pct30']))),
        it('7 天', '7 days', pc(s['chg7_pct'], 2), pc(s['chg7_pct'], 2), 'neu', '90 天 %s。' % pc(s['chg90_pct'], 2), '%s over 90 days.' % pc(s['chg90_pct'], 2))]

def staby(L):   # 2026-12-07 從 stab 拆出來（layout.py）；數字在 buy_data.c_stab 的 tb_mode 算好放在 flows._staby
    t = L['flows'].get('_staby')
    if not t: return None
    sz = '穩定幣 90 天 %s，3 個月美債殖利率 90 天 %s 個基點；2022 年起兩條同方向的日子約 %d%%。' % (pc(t['s90']), sg(t['y90'], 0), t['ag'])
    se = 'Stablecoins are %s over 90 days and the 3-month T-bill yield is %s bp; since 2022 the two have moved the same way on about %d%% of days.' % (pc(t['s90']), sg(t['y90'], 0), t['ag'])
    return sz, se, [
        it('殖利率 90 天', 'Yield, 90 days', '%s 個基點' % sg(t['y90'], 0), '%s bp' % sg(t['y90'], 0), 'neu', '3 個月美債殖利率（FRED DTB3）的 90 天變化；圖上倒過來畫。', 'The 90-day change in the 3-month T-bill yield (FRED DTB3); drawn inverted.'),
        it('關係多強', 'How strong the link is', '%.2f' % t['cr'], '%.2f' % t['cr'], 'neu', '每 90 天取一點（%d 點）的相關係數：殖利率是原因之一，加密市場自己的需求也在推。' % t['n'], 'Correlation on %d non-overlapping 90-day points: yields are one driver, crypto demand is another.' % t['n'])]

def _coh(L): return {c['key']: c for c in L['onchain']['whales']['cohorts']}
def whale(L):
    C = _coh(L); a, b, c = C['100_1k'], C['1k_10k'], C['ge10k']; d30 = a['chg30'] + b['chg30']; d7 = a['chg7'] + b['chg7']
    st = ('這個月在減持' if d30 < 0 else '這個月在加碼') + (('，最近一週仍在賣' if d30 < 0 else '，但最近一週在賣') if d7 < 0 else ('，但最近一週在買' if d30 < 0 else '')); ste = ('trimming this month' if d30 < 0 else 'adding this month') + (', still selling this week' if d7 < 0 else ', buying this week')
    return '大戶 30 天 %s、7 天 %s：%s。' % (wan(d30), wan(d7), st), 'Large holders (100–10K BTC addresses): %s over 30 days and %s over 7: %s.' % (kb(d30), kb(d7), ste), (lambda q: q[:1] + _whcyc_it(L) + q[1:])([
        it('100–1K 顆', '100–1K BTC', wan(a['chg30']), kb(a['chg30']), 'neu', '30 天；7 天 %s。' % wan(a['chg7']), '30 days; %s over 7.' % kb(a['chg7'])),
        it('1K–10K 顆', '1K–10K BTC', wan(b['chg30']), kb(b['chg30']), 'neu', '30 天；7 天 %s。' % wan(b['chg7']), '30 days; %s over 7.' % kb(b['chg7'])),
        it('1 萬顆以上', 'Over 10K BTC', wan(c['chg30']), kb(c['chg30']), 'neu', '30 天；多半是交易所和託管，看方向就好。', '30 days; mostly exchanges and custodians, so read the direction only.')])   # 2026-12-16 證據只顯示前 3 條：頂前買的那批放第 2 條，1 萬顆以上擠掉

def _whcyc_it(L):   # 2026-12-16 長文 session 轉使用者的問題「散戶買、大戶賣不是頂部才有嗎」：這一輪頂前買的那批吐回多少（whale_cyc.py）
    x = (L['onchain']['whales'].get('cyc') or {}).get('cycles')
    if not x: return []
    cu = x[-1]; a = cu['t100']; pv = [c for c in x[:-1]]; ymz = lambda s_: s_[:7].replace('-', '/')
    best = max(pv, key=lambda c: c['t100']['pre']) if pv else None
    return [it('頂前買的那批', 'Bought before the top', wan(a['after']), kb(a['after']), 'neu',
               '100–1K 顆在 %s 頂前 180 天增加 %s，%s，頂到今天合計 %s；熊市裡最差的 30 天 %s（%s）。%s' % (
                   ymz(cu['top']), wan(a['pre']), '比前幾輪都多' if best and a['pre'] > best['t100']['pre'] else '前幾輪最多是 %s 頂的 %s' % (ymz(best['top']), wan(best['t100']['pre'])) if best else '',
                   wan(a['after']), wan(a['w30']), md(a['w30d']), '歷次對照在「頂前後」「歷次對照」檢視。'),
               'The 100–1K BTC tier added %s in the 180 days before the %s top%s; from the top to today the net is %s, with the worst 30 days of the bear at %s (%s). Past cycles are in the Around tops and Cycle by cycle views.' % (
                   kb(a['pre']), cu['top'][:7], ', more than any past cycle' if best and a['pre'] > best['t100']['pre'] else '', kb(a['after']), kb(a['w30']), mde(a['w30d'])))]

def whalet(L):
    C = list(_coh(L).values()); up = [c for c in C if c['chg30'] > 0]; lo = min(C, key=lambda c: c['chg30']); hi = max(C, key=lambda c: c['chg30'])
    N = {'lt1': ('1 顆以下', 'under 1 BTC'), '1_10': ('1–10 顆', '1–10 BTC'), '10_100': ('10–100 顆', '10–100 BTC'), '100_1k': ('100–1K 顆', '100–1K BTC'), '1k_10k': ('1K–10K 顆', '1K–10K BTC'), 'ge10k': ('1 萬顆以上', 'over 10K BTC')}
    return '30 天持幣增加 %d 層、減少 %d 層；%s減最多（%s）。' % (len(up), len(C) - len(up), N[lo['key']][0], wan(lo['chg30'])), \
           'Over 30 days %d tiers added and %d trimmed; the %s tier cut most (%s).' % (len(up), len(C) - len(up), N[lo['key']][1], kb(lo['chg30'])), [
        it('加最多', 'Added most', N[hi['key']][0], N[hi['key']][1], 'neu', '30 天 %s。' % wan(hi['chg30']), '%s over 30 days.' % kb(hi['chg30']))]

def lthnet(L):
    l = L['onchain']['lth_color']; r = l['run']; ls = L['onchain']['lsrchg']; ps = l['prev_same']
    sell = r['sign'] < 0; hold = r['price_chg_pct'] > -5
    view = it('我們的看法', 'Our read', '換手中' if sell and hold else '出貨壓價' if sell else '在沉澱', 'Changing hands' if sell and hold else 'Distribution weighs on price' if sell else 'Settling', 'neu' if hold or not sell else 'warn',
              ('籌碼從長期轉到短期持有者，價格沒跌、有人接得住；前幾輪走到新高前都經過這種換手。' if sell and hold else '長期持有者在賣，價格跟著跌。' if sell else '長期持有者在增加持幣。'),
              ('Coins are passing from long- to short-term holders, and someone is absorbing them (price has held). Past cycles all went through this on the way from the true market mean to new highs.' if sell and hold else 'Long-term holders are selling and price is falling with it.' if sell else 'Long-term holders are adding.'), view=1)
    sz = ('長期持有者從 %s 起淨%s %d 天，同期價格 %s。' % (md(r['start']), '減' if sell else '增', r['days'], pc(r['price_chg_pct'], 0)))
    se = 'Long-term holders have been net %s for %d days since %s, with price %s over the same stretch.' % ('sellers' if sell else 'buyers', r['days'], mde(r['start']), pc(r['price_chg_pct'], 0))
    # 2026-12-26 使用者：「我們的數據可以把搬錢包的數據排除的部分表示出來嗎？避免失真」：最新 30 天裡有搬錢包日時，這一條改列扣掉之後的數字（reads.lth_excl），原始數字寫在說明裡
    lx = lth_excl(L['onchain']); lx = lx if lx and lx['cut'] else None
    if lx:
        pz_ = '四年來最低' if lx['pct'] < 1 else '四年來最高' if lx['pct'] > 99 else '四年來第 %d 百分位' % round(lx['pct'])
        pe_ = 'the lowest in four years' if lx['pct'] < 1 else 'the highest in four years' if lx['pct'] > 99 else 'the %s percentile over four years' % ord_en(lx['pct'])
        net = it('30 天淨部位（扣掉搬錢包）', '30-day net position (wallet moves removed)', wan(lx['adj']), kb(lx['adj']), 'warn' if lx['adj'] < 0 else 'neu',
                 '原始數字 %s。這 30 天有 %d 天是交易所搬錢包或疑似搬錢包（%s），幣一搬就不再算長期持有者；那幾天多掉的約 %s先拿掉，剩下 %s，%s。扣掉的量是估計，最多算到搬動的顆數。'
                 % (wan(lx['raw']), len(lx['days']), '、'.join(md(d) for d in lx['days']), wan(abs(lx['cut']), False), wan(lx['adj']), pz_),
                 'The raw figure is %s. %d of these 30 days saw exchange or likely wallet moves (%s), and a coin that moves stops counting as long-term held; the roughly %s of extra drop on those days is removed, leaving %s, %s. The amount removed is an estimate, capped at the amount moved.'
                 % (kb(lx['raw']), len(lx['days']), ', '.join(mde(d) for d in lx['days']), kb(abs(lx['cut']), False), kb(lx['adj']), pe_))
    else:
        net = it('30 天淨部位', '30-day net position', wan(l['last']), kb(l['last']), 'warn' if l['last'] < 0 else 'neu', '四年來第 %d 百分位；這一段最多 %s。' % (round(l['pct_4y']), wan(r['extreme'])), 'The %s percentile over four years; this run peaked at %s.' % (ord_en(l['pct_4y']), kb(r['extreme'])))
    return sz, se, [view, net,
        it('長短期供給比', 'LTH/STH supply ratio', '%.2f' % ls['ratio'], '%.2f' % ls['ratio'], 'neu', '30 天 %s：%s。' % (pc(ls['value']), '幣在流向短期持有者' if ls['value'] < 0 else '籌碼在沉澱'), '%s over 30 days: %s.' % (pc(ls['value']), 'coins are moving to short-term holders' if ls['value'] < 0 else 'supply is settling'))]

def lsrchg(L):
    s = L['onchain']['lsrchg']; t = s['trans']; neg = s['value'] < 0
    sz = ('長短期供給比 30 天 %s、連 %d 天為負：幣在流向短期持有者。' if neg else '長短期供給比 30 天 %s、連 %d 天為正：籌碼在沉澱。') % (pc(s['value']), s['days'])
    se = ('The LTH/STH supply ratio is %s over 30 days, negative for %d days: long-term holders\' coins are moving to short-term holders.' if neg else 'The LTH/STH supply ratio is %s over 30 days, positive for %d days: supply is settling.') % (pc(s['value']), s['days'])
    hist = '、'.join('%s %d%%' % (x['bottom'][:4], x['neg']) for x in t if not x.get('open')); cur = [x for x in t if x.get('open')]
    return sz, se, [
        it('熊底後一年為負', 'Negative in the year after a bottom', '%d%%' % cur[0]['neg'] if cur else '—', '%d%%' % cur[0]['neg'] if cur else '—', 'neu', '熊底後一年為負的天數：%s；這一輪還未滿一年。' % hist if cur else hist,
           'Share of days negative in the year after a bottom: %s; this cycle %d%% (under a year).' % (', '.join('%s %d%%' % (x['bottom'][:4], x['neg']) for x in t if not x.get('open')), cur[0]['neg']) if cur else '')]

def sthd(L):
    s = L['onchain']['sthd']; u, b = s['up'], s['base']; tp = s['tops'][-1]; pos = s['value'] > 0
    sz = ('短期持有者供給 90 天 %s：舊幣在換手。' if pos else '短期持有者供給 90 天 %s：幣在沉澱。') % wan(s['value']); se = ('Short-term holder supply is %s over 90 days: old coins are changing hands.' if pos else 'Short-term holder supply is %s over 90 days: coins are settling.') % kb(s['value'])
    return sz, se, [
        it('90 天變化', '90-day change', wan(s['value']), kb(s['value']), 'neu', '這一段最高 %s %s，之後回落 %s。' % (md(s['peak']['date']), wan(s['peak']['value']), wan(abs(s['off_peak']), False)), 'This run peaked at %s on %s and has eased %s since.' % (kb(s['peak']['value']), mde(s['peak']['date']), kb(abs(s['off_peak']), False))),
        it('上一輪頂部附近', 'Near the last top', wan(tp['value']), kb(tp['value']), 'neu', '每輪頂部前後的最大值；現在 %s。' % wan(s['value']), 'The largest reading around each cycle top; now %s.' % kb(s['value'])),
        it('轉正之後', 'After turning positive', '%d/%d' % (u['up'], u['n']), '%d/%d' % (u['up'], u['n']), 'neu', '90 天後上漲的次數，中位數 %s（任一天 %d%%、%s）；翻正翻負不是買賣訊號。' % (pc(u['med']), b['up'], pc(b['med'])), 'Rises 90 days later, median %s (any day: %d%%, %s); flips are not trade signals.' % (pc(u['med']), b['up'], pc(b['med'])))]

def dorm(L):
    import leans
    d = L['onchain']['dorm']; t, bt = d['tops'][-1], d['bottoms'][-2]; pm = leans._pend(L['meta']['bar_date'], 'dorm')
    lv = '在近 4 年的平常範圍' if 20 <= d['a30_pct4'] <= 80 else '偏高，老幣在動' if d['a30_pct4'] > 80 else '偏低，賣出的多是新幣'
    lve = 'within its normal four-year range' if 20 <= d['a30_pct4'] <= 80 else 'high: old coins are moving' if d['a30_pct4'] > 80 else 'low: mostly young coins are being sold'
    if pm: lv += '；其中有 %s，不是賣出' % pm[0]['zh']; lve += "; that includes %s, which is not selling" % pm[0]['en']
    return '賣出的幣平均放了 %.1f 天（30 天平均），%s。' % (d['dorm30'], lv), 'Coins spent had sat %.1f days on average (30-day average), %s.' % (d['dorm30'], lve), [
        it('30 天平均', '30-day average', '%.1f 天' % d['dorm30'], '%.1f days' % d['dorm30'], 'neu', '近 4 年第 %d 百分位；%s 頂部附近 %.1f 天、%s 底部附近 %.1f 天。' % (round(d['a30_pct4']), t['date'][:4], t['value'], bt['date'][:4], bt['value']), 'The %s percentile over four years; %.1f days near the %s top and %.1f near the %s bottom.' % (ord_en(d['a30_pct4']), t['value'], t['date'][:4], bt['value'], bt['date'][:4])),
        it('Liveliness 90 天', 'Liveliness, 90 days', sg(d['live90'], 2) + '‰', sg(d['live90'], 2) + '‰', 'neu', '花掉的持有時間比新累積的%s；看方向不看絕對值。' % ('多' if d['live90'] > 0 else '少'), 'Holding time spent is %s than time added; read the direction, not the level.' % ('greater' if d['live90'] > 0 else 'less'))]

def svd(L):
    s = L['deriv']['svd']
    return '近 7 天主動%s比主動%s多 %s 顆，最近 %d 天賣方主導。' % ('買' if s['sum7'] >= 0 else '賣', '賣' if s['sum7'] >= 0 else '買', n0(abs(s['sum7'])), s['neg_run']) if s['neg_run'] else '近 7 天主動買賣差 %s 顆。' % sn0(s['sum7']), \
           'Over 7 days taker %s exceeded taker %s by %s BTC; sellers have led for %d days.' % ('buys' if s['sum7'] >= 0 else 'sells', 'sells' if s['sum7'] >= 0 else 'buys', n0(abs(s['sum7'])), s['neg_run']) if s['neg_run'] else 'Taker buys minus sells over 7 days: %s BTC.' % sn0(s['sum7']), [
        it('最近一天', 'Latest day', sn0(s['delta']) + ' 顆', sn0(s['delta']) + ' BTC', 'neu', '7 天裡 %d 天賣方主導。' % s['neg7'], 'Sellers led on %d of the 7 days.' % s['neg7']),
        it('近 24 小時', 'Last 24 hours', sn0(s['h24']) + ' 顆', sn0(s['h24']) + ' BTC', 'neu', 'OKX 單一交易所，只作讀值。', 'One exchange (OKX); a reading only.')]

def tk(L):
    t = L['deriv']['taker']; sp, pp, cb = t['spot'], t['perp'], t['cb']
    sb = sp['d30'] > sp['med']; pb = pp['d30'] > pp['med']; cbw = cb['pct'] <= 10
    sz = '30 天現貨比常態多%s、永續比常態多%s%s。' % ('買' if sb else '賣', '買' if pb else '賣', '；Coinbase 現貨賣得比平常重很多' if cbw else '')
    se = 'Over 30 days spot is %s than normal and perps are %s than normal%s.' % ('buying more' if sb else 'selling more', 'buying more' if pb else 'selling more', '; Coinbase spot is selling far more than usual' if cbw else '')
    return sz, se, [
        it('現貨 30 天', 'Spot, 30 days', wan(sp['d30']), kb(sp['d30']), 'neu', '常態 %s，%s 以來第 %d 百分位。' % (wan(sp['med']), ym(t['from_']), sp['pct']), 'Normal is %s; the %s percentile since %s.' % (kb(sp['med']), ord_en(sp['pct']), yme(t['from_']))),
        it('永續 30 天', 'Perps, 30 days', wan(pp['d30']), kb(pp['d30']), 'neu', '常態 %s，第 %d 百分位；永續長期就是賣多，要和常態比。' % (wan(pp['med']), pp['pct']), 'Normal is %s, the %s percentile; perps always lean to selling, so compare with normal.' % (kb(pp['med']), ord_en(pp['pct']))),
        it('Coinbase 現貨', 'Coinbase spot', wan(cb['d30']), kb(cb['d30']), 'warn' if cbw else 'neu', '常態 %s，第 %d 百分位；美國現貨的代表。' % (wan(cb['med']), cb['pct']), 'Normal is %s, the %s percentile; the US spot proxy.' % (kb(cb['med']), ord_en(cb['pct'])))]

def stk(L):
    b = L['flows']['btc_vs_stocks']; r = b['rel']['rows'][-1]; nm = [('S&P 500', 'the S&P 500'), ('那斯達克', 'the Nasdaq'), ('黃金', 'gold')]
    lag = [nm[i] for i in range(3) if r[1] < r[2 + i]]
    jz = lambda a: '、'.join(a[:-1]) + '和' + a[-1] if len(a) > 1 else a[0]; je = lambda a: ', '.join(a[:-1]) + ' and ' + a[-1] if len(a) > 1 else a[0]
    sz = '近兩個月 BTC %s，%s。' % (pc(r[1]), ('落後 ' + jz([n[0] for n in lag])) if lag else '贏過美股和黃金')
    se = 'Over two months BTC is %s, %s.' % (pc(r[1]), ('behind ' + je([n[1] for n in lag])) if lag else 'ahead of stocks and gold')
    return sz, se, [
        it('近兩個月', 'Two months', pc(r[1]), pc(r[1]), 'neu', '自 %s：S&P 500 %s、那斯達克 %s、黃金 %s。' % (ymd(b['rel']['start']), pc(r[2]), pc(r[3]), pc(r[4])), 'Since %s: S&P 500 %s, Nasdaq %s, gold %s.' % (ymde(b['rel']['start']), pc(r[2]), pc(r[3]), pc(r[4]))),
        it('90 日勝率', '90-day win rate', '%.0f%%' % b['win90'], '%.0f%%' % b['win90'], 'neu', '近 90 個美股交易日 BTC 漲幅大於 S&P 500 的比例；上次高於 50%% 是 %s。' % md(b['last_above50']), 'Share of the last 90 US sessions where BTC beat the S&P 500; last above 50%% on %s.' % mde(b['last_above50']))]

def stkc(L):   # 2026-12-07 從 stk 拆出來（layout.py）：跟漲少、跟跌多
    n = L['flows'].get('ndx_cap')
    if not n: return None
    bk, bs = n['back'], n['base']; sn = ('，%s 起' % md(n['since'])) if n['on'] and n.get('since') else ''; sne = (', since %s' % mde(n['since'])) if n['on'] and n.get('since') else ''
    sz = '近 60 個美股交易日，那斯達克 100 漲的日子 BTC 跟到 %.0f%%、跌的日子跌了它的 %.0f%%：%s。' % (n['uc'], n['dc'], ('跟漲少、跟跌多' + sn) if n['on'] else '不是跟漲少、跟跌多')
    se = 'Over the last 60 US sessions BTC kept %.0f%% of the Nasdaq 100\'s up days and took %.0f%% of its down days: %s.' % (n['uc'], n['dc'], ('rising less and falling more' + sne) if n['on'] else 'not rising less and falling more')
    return sz, se, [
        it('跟漲／跟跌', 'Up / down capture', '%.0f%% / %.0f%%' % (n['uc'], n['dc']), '%.0f%% / %.0f%%' % (n['uc'], n['dc']), 'down' if n['on'] else 'neu',
           '漲的日子 BTC 平均漲了那斯達克的 %.1f%%，跌的日子跌了它的 %.1f%%；美股資料到 %s。' % (n['uc'], n['dc'], md(n['date'])),
           'On up days BTC rose %.1f%% as much as the Nasdaq, on down days it fell %.1f%% as much; stock data to %s.' % (n['uc'], n['dc'], mde(n['date']))),
        it('過去進入之後 60 天', 'After past entries', '%d／%d 較低' % (bk['lower'], bk['n']), '%d of %d lower' % (bk['lower'], bk['n']), 'neu',
           '中位數 %s；隨便一天之後 60 天較低的是 %d%%，中位數 %s。相鄰的幾次樣本重疊，只能說多半偏弱。' % (pc(bk['med']), bs['lower'], pc(bs['med'])),
           'Median %s; from any day, %d%% were lower 60 days later, median %s. Neighbouring cases overlap, so it only says weaker more often than not.' % (pc(bk['med']), bs['lower'], pc(bs['med'])))]

def ndd(L):   # 2026-12-07 從 stk 拆出來（layout.py）：那斯達克歷年回撤、BTC 跟著跌多少（兩個檢視一份讀數）
    nd = L['flows'].get('ndx_dd')
    if not nd or not nd.get('cur'): return None
    cu, sc = nd['cur'], nd['sc']; a = sc['any']; G = {g['id']: g for g in sc['groups']}; b = G['big']; dp = cu['dd'] < nd['med']
    p0 = lambda v: ('%d%%' % v).replace('-', M)
    sz = '那斯達克今年最深跌了 %.1f%%，比過去 %d 年的中位數（%.1f%%）%s；BTC 四個月內跌過 10%% 本來就常見（任何一天起算 %d%%），那斯達克同期再跌 10%% 以上時升到 %d%%。' % (abs(cu['dd']), nd['n'], abs(nd['med']), '深' if dp else '淺', a['p10'], b['p10'])
    se = 'The Nasdaq\'s deepest fall this year is %.1f%%, %s than the %d-year median (%.1f%%); a 10%% drop for BTC within four months is common anyway (%d%% from any day), rising to %d%% when the Nasdaq fell 10%% or more over the same stretch.' % (abs(cu['dd']), 'deeper' if dp else 'shallower', nd['n'], abs(nd['med']), a['p10'], b['p10'])
    return sz, se, [
        it('那斯達克今年', 'Nasdaq this year', pc(cu['dd']), pc(cu['dd']), 'neu',
           '%s 高點 %s 點，%s 收盤最低；現在離高點 %s。過去 %d 年有 %d 年跌得更深。' % (md(cu['pk']), format(cu['ypv'], ','), md(cu['lo']), pc(cu['now']), nd['n'], nd['deeper']),
           'From the %s high of %s to the %s low; now %s from the high. %d of the past %d years fell further.' % (mde(cu['pk']), format(cu['ypv'], ','), mde(cu['lo']), pc(cu['now']), nd['deeper'], nd['n'])),
        it(b['zh'], b['en'], '%d%%' % b['p10'], '%d%%' % b['p10'], 'neu',
           'BTC 跌過 10%% 的比例；最深跌幅中位數 %s，跌 20%% 以上的 %d%%（任何一天 %d%%）。' % (p0(b['med']), b['p20'], a['p20']),
           'Share of cases where BTC fell 10%%+; median deepest fall %s, 20%%+ falls in %d%% (any day %d%%).' % (p0(b['med']), b['p20'], a['p20']))]

def macro(L):
    f = L['flows']['fred']; nq, dx = f['NASDAQCOM']['corr30'], f['DTWEXBGS']['corr30']; ri = L['flows']['dfii10']
    hi = nq >= .5
    return ('BTC 和那斯達克高度同步（30 天相關 %.2f）；美元不是現在的主要驅動。' % nq if hi and abs(dx) < .3 else 'BTC 和那斯達克 30 天相關 %.2f、和美元 %.2f。' % (nq, dx)), \
           ('BTC moves closely with the Nasdaq (30-day correlation %.2f); the dollar is not the main driver now.' % nq if hi and abs(dx) < .3 else 'BTC\'s 30-day correlation is %.2f with the Nasdaq and %.2f with the dollar.' % (nq, dx)), [
        it('BTC–那斯達克', 'BTC–Nasdaq', '%.2f' % nq, '%.2f' % nq, 'warn' if hi else 'neu', '美股大跌時 BTC 很難獨善其身。' if hi else '關係不強。', 'When US tech sells off, BTC rarely escapes.' if hi else 'A weak link.'),
        it('BTC–美元', 'BTC–dollar', sg(dx, 2), sg(dx, 2), 'neu', '關係不明顯。' if abs(dx) < .3 else ('美元走強時 BTC 偏弱。' if dx < 0 else '和美元同向。'), 'No clear link.' if abs(dx) < .3 else ('BTC tends to weaken as the dollar strengthens.' if dx < 0 else 'Moves with the dollar.')),
        it('10 年期實質利率', '10-year real yield', '%.2f%%' % ri['value'], '%.2f%%' % ri['value'], 'neu', ('2%% 以上偏緊，持有不生息資產的機會成本高；近 20 天 %s 個基點。' if ri['value'] >= 2 else '近 20 天 %s 個基點。') % sg(ri['chg_20obs_bp'], 0), ('Above 2%% is tight: holding a non-yielding asset costs more; %s bp over 20 days.' if ri['value'] >= 2 else '%s bp over 20 days.') % sg(ri['chg_20obs_bp'], 0))]

CARDS = {'etf': etf, 'cot': cot, 'pr-us': pr_us, 'pr-asia': pr_asia, 'pr-perp': pr_perp, 'kp': kp, 'exflow': exflow, 'exch': exch, 'ad': ad, 'dmd': dmd, 'capflow': capflow, 'grad': grad, 'rcliq': rcliq, 'rlc': rlc, 'stab': stab, 'staby': staby, 'stkc': stkc, 'ndd': ndd,
         'whale': whale, 'whalet': whalet, 'lthnet': lthnet, 'lsrchg': lsrchg, 'sthd': sthd, 'dorm': dorm, 'svd': svd, 'tk': tk, 'stk': stk, 'macro': macro}
