# -*- coding: utf-8 -*-
"""「週期」這一頁的資料：頭部的週期儀，加五個小問題。site_data.py 會 import。
階段色照現有網站 stg0–4：深夜 c3、入夜 c4、破曉 up、白晝 c5、黃昏 ac。"""
from daily1 import D1, D1s

SG = [('深夜', 'Deep night', '底部區', 'bottom zone', 'c3'), ('入夜', 'Nightfall', '下跌', 'falling', 'c4'), ('破曉', 'Daybreak', '初升', 'early rise', 'up'), ('白晝', 'Daylight', '上升', 'rising', 'c5'), ('黃昏', 'Dusk', '過熱', 'overheated', 'ac')]
SC = [s[4] for s in SG]
HG = [(0, 'c3'), (20, 'c4'), (45, 'up'), (70, 'c5'), (90, 'ac'), (100, 'ac')]
def hcol(v):   # 照現有網站 dwCol：熱度 0/20/45/70/90 對到五個階段色，中間線性內插
    if v is None: return 'k2'   # 2026-12-01：某一項當天沒資料（CoinMetrics 最新一天的 MVRV 空白），整頁建置不能因此失敗
    v = max(0, min(100, v))
    for i in range(len(HG) - 1):
        if v <= HG[i + 1][0]:
            f = int(round((v - HG[i][0]) / float((HG[i + 1][0] - HG[i][0]) or 1) * 10) * 10); a, b = HG[i][1], HG[i + 1][1]
            return a if f <= 0 or a == b else b if f >= 100 else 'color-mix(in srgb, var(--%s) %d%%, var(--%s))' % (b, f, a)
    return 'ac'
def gsm(v, sg):   # 高斯平滑（照現有網站 dwGs）
    import math
    K = int(math.ceil(sg * 3)); out = []
    for i in range(len(v)):
        a = w = 0.0
        for k in range(-K, K + 1):
            j = i + k
            if j < 0 or j >= len(v) or v[j] is None: continue
            q = math.exp(-k * k / (2.0 * sg * sg)); a += v[j] * q; w += q
        out.append(round(a / w, 2) if w else None)
    return out

from reads import lth_moves, lth_excl   # 長期持有者的幣被搬的日子、扣掉搬錢包之後的淨部位（頂部雷達、買盤頁的部位變化共用）


def build(L, N, E, dn, X):
    cy = L['cycle']; o = L['onchain']; p = L['price']; tE = dn(L['meta']['bar_date'])
    clo = cy.get('low'); lopen = lambda d: bool(clo) and d > clo['top']   # 2026-12-03 這一輪的低點是開放的（跟著最低收盤移動），標成「目前最低」，不叫「底」
    ser = lambda c, **k: dict(c=c, **k)
    yr = lambda s: s[:4]
    row = lambda zh, en, v, **k: dict(zh=zh, en=en, v=v, **k)
    # ── 現在的階段 ──
    st = cy['stage']; EVN = dict(mom12='12-month momentum', mvrv1y='MVRV vs its 1-year mean', rcgrowth='Capital inflow', xs90='Exchange Balance', sth='Short-term holder cost', tmm='STH cost vs true market mean')
    def evv(e):
        v = e.get('value'); u = e.get('unit') or ''
        return '—' if v is None else (('%+.1f%%' % v).replace('-', '−') if u == '%' else ('$' + format(int(v), ',') if v > 1000 else '%.2f' % v))
    STN = {'牛市': 'Bull market', '熊市': 'Bear market', '過渡': 'Transition', '過渡期': 'Transition'}
    # 2026-11-20 使用者：「『階段鎖定』的說明換個位置放」。原本「牛市一旦成立就鎖定」只藏在「證據」和右下的說明裡，卡上只看到大字「牛市」加偏多，
    #   和收盤已在下降的 200 日均線下 15% 打架。現在鎖定直接寫在大字上方（hz），清單第一列是「退回／前進到下一階段」的進度條，佐證燈排在後面
    bb = st.get('bear_back') or {}; bn = (st.get('bull_need') or {}).get('run', 30); ar = st.get('above_rising_run', 0)
    if st['stage'] == '牛市':
        n_, N_ = st.get('below_falling_run', 0), bb.get('bull_below_falling_run', 30)
        prog = [row('退回熊市的進度', 'Progress back to bear', '%d / %d 天' % (n_, N_), ve='%d / %d days' % (n_, N_), bar=n_ / N_ * 100, col='dn' if n_ else 'k2',
                    nz='牛市成立後鎖定：收盤要在下降中的 200 日均線下連 %d 天才退回熊市。收盤已在均線下 %d 天，%s。' % (N_, st.get('below_run', 0), '均線還在上升，還沒開始算' if st.get('sma200_rising') else '均線轉成下降後算到第 %d 天' % n_),
                    ne='Bull is locked once set: it takes %d straight closes under a falling 200-day MA to go back to bear. The close has been under the MA for %d days; %s.' % (N_, st.get('below_run', 0), 'the MA is still rising, so the count has not started' if st.get('sma200_rising') else 'since the MA turned down, this is day %d' % n_))]
    elif st['stage'] in ('過渡', '過渡期', '轉換期'):
        b_, N2 = st.get('below_run', 0), bb.get('transition_below_run', 5)
        prog = [row('成為牛市的進度', 'Progress to bull', '%d / %d 天' % (ar, bn), ve='%d / %d days' % (ar, bn), bar=ar / bn * 100, col='up' if ar else 'k2', nz='收盤在上升的 200 日均線上連 %d 天成為牛市。' % bn, ne='%d straight closes above a rising 200-day MA make it bull.' % bn),
                row('退回熊市的進度', 'Progress back to bear', '%d / %d 天' % (b_, N2), ve='%d / %d days' % (b_, N2), bar=b_ / N2 * 100, col='dn' if b_ else 'k2', nz='連 %d 天收在均線下退回熊市。' % N2, ne='%d straight closes below the MA send it back to bear.' % N2)]
    else:
        cs = st.get('capitulation_seen'); k_ = (1 if cs else 0) + (1 if ar else 0)
        prog = [row('進入轉換期的條件', 'To enter transition', '%d / 2' % k_, ve='%d / 2' % k_, bar=k_ / 2 * 100, col='up' if k_ else 'k2',
                    nz='投降訊號%s；收盤%s上升的 200 日均線。投降訊號＝創歷史新高之後，30 天淨已實現損益跌破之前 4 年第 3 百分位（淨已實現損益那張的投降線）。' % ('出現過（%s）' % st['cap_date'].replace('-', '/') if cs and st.get('cap_date') else '出現過' if cs else '還沒出現', '站上' if ar else '還沒站上'),
                    ne='Capitulation %s; the close is %s a rising 200-day MA. Capitulation = after an all-time high, 30-day net realized P/L falls below the 4-year 3rd percentile (the capitulation line on the Net Realized Profit/Loss card).' % (('seen (%s)' % st['cap_date']) if cs and st.get('cap_date') else 'seen' if cs else 'not seen yet', 'above' if ar else 'not yet above'))]
    X['stage'] = dict(k='stage', zh='市場階段', en='Market stage', hz=('從 %s 起・鎖定中' if st['stage'] == '牛市' else '從 %s 起') % st['since'].replace('-', '/'), he=('Since %s, locked' if st['stage'] == '牛市' else 'Since %s') % st['since'], hs=dict(v=st['stage'], f='txt', ve=STN.get(st['stage'], st['stage'])),
      list=dict(rows=prog + [row(e['label'], EVN.get(e['id'], e['label']), evv(e), ve=evv(e), col='up' if e['ok'] else 'k2', nz=('成立：' if e['ok'] else '不成立：') + e['cond'], ne='Met' if e['ok'] else 'Not met') for e in st['evidence']['items']]),
      dz='這是什麼：用最簡單的規則替市場貼標籤，只看價格和 200 日均線（過去 200 天收盤的平均，常被當成長期趨勢線），加上「投降」有沒有出現過（大跌之後大量認賠賣出）。三個階段：熊市 → 轉換期 → 牛市。投降出現過、收盤又站上還在往上走的 200 日均線，進入轉換期；這樣連 30 天，成為牛市並鎖定。'
         '怎麼看：大字是現在的階段；第一列是往下一個階段走的進度，後面六項是其他佐證，綠色代表成立，只作參考、不參與判定。'
         '要保留的地方：鎖定是為了不被短暫跌破洗掉標籤，代價是反應慢：價格跌破均線之後，還會顯示牛市好一段時間。',
      de='What it is: the simplest possible label for the market, using only price against the 200-day MA (the average close of the past 200 days, often used as the long-run trend line) and whether a capitulation (heavy loss-taking after a big fall) has happened. Three stages: bear → transition → bull. A capitulation plus a close above a still-rising 200-day MA starts the transition; 30 straight days of that makes it bull, and it locks. '
         'How to read it: the big text is the current stage; the first row is progress toward the next stage, and the six rows after it are other checks, green when met, shown for reference only. '
         'Caveats: the lock keeps a brief dip from flipping the label, at the cost of speed: after price breaks below the average, the card can still say bull for quite a while.')
    rg = cy['regime']
    # 照現有網站 regStages：每週分到五個階段之一。≥ +4 過熱、≤ −4 極熊、分數為負是熊；空方滿 26 週後翻多的頭 26 週是初牛，其餘是牛
    RSN = [['極熊', 'Extreme bear'], ['熊', 'Bear'], ['初牛', 'Early bull'], ['牛', 'Bull'], ['過熱', 'Overheated']]; HOT, EARLY = 4, 26
    seg = [dict(t=-10 ** 9, dir=1 if rg['rows'][0][1] >= 0 else -1, prev=0)]
    for f in rg.get('flips') or []:
        pv = seg[-1]; tt = dn(f['date']); seg.append(dict(t=tt, dir=f['dir'], prev=0 if pv['t'] < 0 else int(round((tt - pv['t']) / 7.0))))
    rrows = []; jx = 0
    for r in rg['rows']:
        while jx + 1 < len(seg) and seg[jx + 1]['t'] <= r[0]: jx += 1
        gg = seg[jx]; v = r[1]; w = (r[0] - gg['t']) / 7.0
        stg = 4 if v >= HOT else 0 if v <= -HOT else 1 if v < 0 else ((2 if (w < EARLY and gg['prev'] >= EARLY) else 3) if gg['dir'] > 0 else (2 if w >= EARLY else 3))
        rrows.append([r[0], r[1], r[2], stg])
    X['regime'] = dict(k='regime', zh='週線多空分數', en='Weekly regime score', f='s2', rows=rrows, p=2, dom=[-6, 6],
      ser=[ser(1, zh='多空分數', en='Regime score', t='bar', base=0, cc=3, cols=SC, names=RSN)], refs=[dict(v=4, col='ac', zh='過熱 ≥ +4', en='Overheated ≥ +4'), dict(v=-4, col='c3', zh='極熊 ≤ −4', en='Extreme bear ≤ −4')],
      leg=[[SC[i_], RSN[i_][0], RSN[i_][1], 'box'] for i_ in range(5)],
      dz='這是什麼：本站自己的中期多空分數。把六個項目（價格對 200 日均線、一年來的漲跌、市值對持有成本、流入的資金、交易所裡的幣、賣出的人賺多還是賠多）各自和自己的歷史比，合成一個 −6 到 +6 的分數：正的代表中期趨勢往上，負的代表往下；要連 4 週在另一邊才算翻轉。'
         '怎麼看：每根柱子是一週，顏色是當週的階段：分數為負是熊；熊市滿 26 週之後翻正的頭 26 週是初牛，之後是牛；到 +4 以上是過熱，−4 以下是極熊。'
         '要保留的地方：連 4 週才算翻轉，所以轉折會晚幾週；分數在 0 附近（−1 到 +1）容易來回翻，過去也有翻多之後一年反而更低的時候。',
      de='What it is: our own medium-term score. Six inputs (price against the 200-day MA, the one-year change, market value against holders\' cost, money flowing in, coins on exchanges, and whether sellers are taking profits or losses) are each compared with their own history and combined into a score from −6 to +6: positive means the medium-term trend is up, negative down; it takes four weeks on the other side to flip. '
         'How to read it: each bar is a week, coloured by that week\'s stage: negative is bear; the first 26 positive weeks after a bear run of 26 weeks or more are early bull, then bull; +4 and above is overheated, −4 and below extreme bear. '
         'Caveats: the four-week rule makes turns show up late; near 0 (−1 to +1) the score flips easily, and some past long flips were followed by lower prices a year on.')
    RGN = dict(d200=('價格對 200 日均線', 'Price vs 200-day MA'), mom12=('一年來的漲跌', 'One-year change'), mvrv1y=('市值對成本（比一年平均）', 'Value vs cost, against its 1-year mean'), rc30=('流入的資金（30 日）', 'Money flowing in, 30-day'), xs90=('交易所裡的幣（90 日）', 'Coins on exchanges, 90-day'), rpl=('賣出的人賺多還是賠多（90 日）', 'Sellers\' profit vs loss, 90-day'),
               sth=('價格對短期持有者成本', 'Price vs short-term holder cost'), asopr=('賣出的幣賺還是賠（30 日）', 'Coins sold at a profit or loss, 30-day'), lnupl=('長期持有者的帳面獲利', 'Long-term holders\' paper profit'), rup=('帳面獲利佔市值', 'Paper profit ÷ market cap'), pl=('價格對長期趨勢價', 'Price vs long-run trend'), rr=('儲備風險', 'Reserve Risk'), mvz=('市值對成本（MVRV-Z）', 'Value vs cost (MVRV-Z)'))
    zbar = lambda z: dict(bar=max(0, min(100, 50 + z * 50)), mk=50, col='up' if z > 0 else 'dn')
    dw = cy['dawn']; k = dw['stage']; th = dw['th']
    hv_ = [r[1] for r in dw['rows']]; hS = gsm(hv_, 5); hC = gsm(hv_, 11); drows = [list(r[:5]) + [hS[i], hC[i]] for i, r in enumerate(dw['rows'])]
    def hat(arr, d):
        i = min(range(len(drows)), key=lambda j: abs(drows[j][0] - d)); return arr[i]
    dck = [list(c[:5]) + [hat(hC, c[0] + 15)] for c in dw['candles']]
    dvl = []
    for m in dw['marks']:
        d = dn(m['date'])
        if m['kind'] == 'top':
            near = [c for c in dck if abs(c[0] - d) < 120]; best = max(near, key=lambda c: c[2]) if near else None
            if best: dvl.append(dict(d=best[0] + 15, pa=best[2], col='ink', zh=yr(m['date']) + ' 頂', en=yr(m['date']) + ' top'))
        else: dvl.append(dict(d=d, va=min(50, hat(hS, d) or 0), col='ink', zh=yr(m['date']) + ' 底', en=yr(m['date']) + ' low'))
    X['dawn'] = dict(k='dawn', zh='晨昏指數', en='Dawn–Dusk Index', hz='熱度（0–100）', he='Heat (0–100)', f='n1', rows=[list(r_[:5]) for r_ in dw['rows']], p=2, dom=[0, 100], rng=0,
      ser=[ser(1, zh='熱度', en='Heat', t='cat', cc=3, cols=SC, w=2, names=[[s_[0] + '（' + s_[2] + '）', s_[1] + ' (' + s_[3] + ')'] for s_ in SG])],
      refs=[dict(v=th['hot'], col='ac', zh='黃昏 ≥ %d' % th['hot'], en='Dusk ≥ %d' % th['hot']), dict(v=50, col='k2'), dict(v=th['cold'], col='c3', zh='深夜 ≤ %d' % th['cold'], en='Deep night ≤ %d' % th['cold'])],
      marks=[dict(d=dn(m['date']), v=m['heat'], col='ac' if m['kind'] == 'top' else 'c3', up=1 if m['kind'] == 'top' else 0, zh='%s %s %d' % (yr(m['date']), '頂' if m['kind'] == 'top' else '底', m['heat']), en='%s %s %d' % (yr(m['date']), 'top' if m['kind'] == 'top' else 'low', m['heat'])) for m in dw['marks']],
      leg=[[s_[4], s_[0] + '（' + s_[2] + '）', s_[1] + ' (' + s_[3] + ')', 'line'] for s_ in SG],
      dz=('這是什麼：晨昏指數把一輪週期比成一天，從深夜（最便宜）走到黃昏（過熱）。它看兩件事。熱度：五項估值（例如持有者帳面賺多少、價格離長期趨勢多遠）各自和近 4 年比排第幾，平均成 0 到 100，0 是近 4 年最便宜。方向：四項趨勢指標合起來往上還是往下。'
          '兩個合起來分五段：熱度 %d 以下是深夜（底部區），%d 以上是黃昏（過熱）；中間方向往下是入夜（下跌），方向往上、熱度低於 %d 是破曉（初升），%d 以上是白晝（上升）。'
          '怎麼看：下格是每週的熱度，上格是價格，兩條線都用當時那一段的顏色；圓圈是歷次週期的頂和底，旁邊是當時的熱度。'
          '要保留的地方：熱度只和近 4 年比，所以每一輪都會有「最便宜」的時候，不代表絕對便宜；近兩輪估值都比價格先見頂，黃昏常提早出現；2013 年以來只有三輪多，統計只是歷史描述。') % (th['cold'], th['hot'], th['mid'], th['mid']),
      de=('What it is: the Dawn–Dusk Index treats a cycle as one day, from deep night (cheapest) to dusk (overheated). It looks at two things. Heat: five valuation measures (such as how much paper profit holders have, or how far price is from its long-run trend), each ranked against the last four years and averaged into 0–100, where 0 is the cheapest of those years. Direction: whether four trend measures, taken together, point up or down. '
          'Together they give five stages: heat at %d or below is deep night (bottom zone), %d or above is dusk (overheated); in between, a downward direction is nightfall (falling), an upward one with heat under %d is daybreak (early rise), and %d or more is daylight (rising). '
          'How to read it: the lower panel is weekly heat and the upper one price, both coloured by the stage at the time; circles mark past cycle tops and bottoms, with the heat then. '
          'Caveats: heat is only ranked against four years, so every cycle has a "cheapest" stretch that is not cheap in absolute terms; in the last two cycles valuations peaked before price, so dusk tends to come early; there are only about three cycles since 2013, so the statistics describe history.') % (th['cold'], th['hot'], th['mid'], th['mid']))
    comp = [(row(RGN[c['key']][0], RGN[c['key']][1], c['pct'], f='n0', bar=c['pct'], mk=th['hot'], col=hcol(c['pct']), nz='估值 · 和近 4 年比的排名', ne='Valuation · rank against four years') if c.get('pct') is not None else
             row(RGN[c['key']][0], RGN[c['key']][1], '—', ve='—', nz='估值 · 今天沒有資料，熱度用其他幾項平均', ne='Valuation · no data today; heat averages the others')) for c in dw['heat_c']] + \
           [(row(RGN[c['key']][0], RGN[c['key']][1], c['z'], f='s2', nz='趨勢 · 正的往上、負的往下', ne='Trend · positive up, negative down', **zbar(c['z'])) if c.get('z') is not None else
             row(RGN[c['key']][0], RGN[c['key']][1], '—', ve='—', nz='趨勢 · 今天沒有資料', ne='Trend · no data today')) for c in dw['trend_c']]
    X['dawnc'] = dict(k='dawnc', zh='晨昏指數的組成', en='What the Dawn–Dusk Index is made of', hz='熱度', he='Heat', hs=dict(v=dw['heat'], f='n1'), list=dict(rows=comp),
      dz=('這是什麼：把晨昏指數拆開來看。前五列是熱度的來源，後四列是方向的來源。'
          '怎麼看：估值那五列，每一項和近 4 年比排第幾（0＝近 4 年最便宜，100＝最貴），五個的平均就是熱度，橫條上的直線是黃昏的門檻 %d。趨勢那四列，往右（綠）是往上、往左（紅）是往下，直線是 0，四個合起來決定方向。'
          '要保留的地方：這張只是拆開的數字，位置判斷看晨昏指數那張；排名只和近 4 年比。') % th['hot'],
      de=('What it is: the Dawn–Dusk Index taken apart. The first five rows feed the heat, the last four the direction. '
          'How to read it: each valuation row is ranked against the last four years (0 = the cheapest of those years, 100 = the richest); their average is the heat, and the tick on the bar marks the dusk line at %d. In the four trend rows, right (green) is up and left (red) is down, the tick is 0, and together they set the direction. '
          'Caveats: these are only the parts; the position call is on the Dawn–Dusk card, and the ranks only cover four years.') % th['hot'])
    X['regc'] = dict(k='regc', zh='週線多空分數的組成', en='What the regime score is made of', hz='分數', he='Score', hs=dict(v=rg['value'], f='s2'),
      list=dict(rows=[row(RGN[c['key']][0], RGN[c['key']][1], c['val'], f='s2', bar=max(0, min(100, 50 + c['val'] * 50)), mk=50, col='up' if c['val'] >= .15 else 'dn' if c['val'] <= -.15 else 'k2') for c in rg['comps']]),
      dz='這是什麼：把週線多空分數拆成六項，每一項和自己的歷史比，換成 −1 到 +1。怎麼看：往右是偏多、往左是偏空，直線是 0；+0.15 以上算偏多（綠）、−0.15 以下算偏空（紅），中間算持平（灰）。六項加起來就是多空分數。要保留的地方：單一項目常來回，幾項同一邊才有意義。',
      de='What it is: the weekly regime score split into its six inputs, each compared with its own history and scaled from −1 to +1. How to read it: right leans long, left leans short, the tick is 0; +0.15 or more counts as long (green), −0.15 or less as short (red), in between flat (grey). The six add up to the score. Caveats: single inputs swing back and forth; it matters when several point the same way.')
    # ── 估值冷熱 ──
    hn = o['hnupl']
    X['hnupl'] = dict(k='hnupl', zh='長短期持有者淨未實現損益（NUPL）', en='LTH and STH Net Unrealized Profit/Loss (NUPL)', hz='長期持有者 NUPL', he='Long-term holder NUPL', f='n3', rows=hn['rows'], p=1, hero=1,
      ser=[ser(3, zh='短期持有者 NUPL', en='Short-term holder NUPL', col='ac', w=1, op=.7), ser(2, zh='長期持有者 NUPL', en='Long-term holder NUPL', col='c3', w=1.9)],
      zones=[dict(lo=None, hi=0, col='c3', zh='低於 0：投降（整體虧損）', en='Below 0: capitulation (a loss overall)'), dict(lo=0, hi=.25, col='c4', zh='0–0.25：希望', en='0–0.25: hope'), dict(lo=.25, hi=.5, col='up', zh='0.25–0.5：樂觀', en='0.25–0.5: optimism'), dict(lo=.5, hi=.75, col='c5', zh='0.5–0.75：信念', en='0.5–0.75: belief'), dict(lo=.75, hi=None, col='ac', zh='高於 0.75：過熱', en='Above 0.75: overheated')],
      marks=[dict(d=dn(t['date']), v=t['value'], col='ac', up=1, zh='%s %.2f' % (yr(t['date']), t['value']), en='%s %.2f' % (yr(t['date']), t['value'])) for t in hn['tops']] + [dict(d=dn(t['date']), v=t['value'], col='c3', up=0, zh='%s %.2f' % (yr(t['date']), t['value']), en='%s %.2f' % (yr(t['date']), t['value'])) for t in hn['bottoms']],
      dz='這是什麼：NUPL 是「帳面賺賠佔市值的比例」：所有還沒賣的幣，照現在的價格算，賺的減掉賠的，再除以市值。這裡分成長期持有者（幣放超過 150 天沒動）和短期持有者（不到 150 天，多半是最近買的人）。長期持有者的帳面獲利越厚，越接近頂部；越薄，越接近底部。'
         '怎麼看：粗線是長期持有者，細的橘線是短期持有者，橘線在 0 上面代表最近買的人整體在賺、下面是在賠。底色是長期持有者的五個區間，由冷到熱：0 以下投降、0–0.25 希望、0.25–0.5 樂觀、0.5–0.75 信念、0.75 以上過熱；圓圈是歷次頂和底的讀數。'
         '要保留的地方：頂部的讀數一輪比一輪低，這一輪底部長期持有者也沒有跌成虧損；區間的界線是常見分法，不是定律。',
      de='What it is: NUPL is paper profit or loss as a share of market cap: for every unsold coin, gains minus losses at today\'s price, divided by market cap. It is split into long-term holders (coins unmoved for 150+ days) and short-term holders (under 150 days, mostly recent buyers). The fatter long-term holders\' paper profit, the nearer a top; the thinner, the nearer a bottom. '
         'How to read it: the thick line is long-term holders and the thin orange line short-term holders; orange above 0 means recent buyers are in profit as a group, below 0 at a loss. The shading marks five long-term holder bands, cold to hot: below 0 capitulation, 0–0.25 hope, 0.25–0.5 optimism, 0.5–0.75 belief, above 0.75 overheated; circles mark readings at past tops and bottoms. '
         'Caveats: top readings fall every cycle, and this cycle\'s long-term holders never went underwater at the bottom; the bands are a common convention, not a law.')
    for e_ in ((hn.get('lneg') or {}).get('eps') or []):   # 2026-12-11 長期持有者第一次跌破 0 的位置（reads_cycle.lneg_it）
        X['hnupl']['marks'].append(dict(d=dn(e_['date']), v=0, col='dn', up=1, zh='%s 跌破 0' % e_['date'][:7].replace('-', '/'), en='%s below 0' % e_['date'][:7]))
    nx_ = (o.get('bvx') or {}).get('lnx')
    if nx_ and len(nx_.get('rows') or []) > 300:   # 2026-11-29 使用者問長期持有者的圖要不要扣 OG 老幣，比較兩種扣法後說「兩種都同時要」：第二個檢視（bv_more 第 14 段）
        N3 = lambda v: '0.00' if abs(v) < .005 else ('%+.2f' % v).replace('-', '−'); MV = lambda v: '%.2f' % (1 / (1 - v)); ym_ = lambda d: d[:7].replace('-', '/')
        lw = nx_['lows']; l15, lpre, lcur = lw[0], lw[1:-1], lw[-1]; t17 = dn('2017-01-01'); wan2 = lambda v: '%d 萬' % round(v / 1e4)
        bvd = o['bvx']['date']
        X['hnupl']['modes'] = [dict(mz='不扣', me='All coins'),
          dict(mz='扣掉老幣', me='Excluding old coins', hz='長期持有者 NUPL，扣掉老幣', he='Long-term holder NUPL, excluding old coins', src='Bitview · %d/%d' % (int(bvd[5:7]), int(bvd[8:10])), srce='Bitview · ' + bvd[5:].replace('-', '/'),
               f='n3', p=1, hero=1, rows=[r for r in nx_['rows'] if r[0] >= t17],
               ser=[ser(2, zh='不扣', en='All long-term holders', col='c3', w=1, op=.6), ser(3, zh='固定扣 2009–2012 年的幣', en='Excluding 2009–2012 coins (fixed)', col='c5', w=1.9),
                    ser(4, zh='滾動扣放了 10 年以上的幣', en='Excluding coins unmoved 10+ years (rolling)', col='c4', w=1.3, dash='4 3')],
               zones=[dict(lo=None, hi=0, col='c3', zh='低於 0：扣掉之後整體虧損', en='Below 0: at a loss overall once old coins are excluded', nz='扣掉之後整體虧損', ne='a loss overall')],   # nz：讀數不在區間裡時，顯示「離『…』還差多少」
               marks=[dict(d=q['fix']['dn'], v=q['fix']['v'], col='c5', up=0, zh='%s %s' % (q['fix']['d'][:4], N3(q['fix']['v'])), en='%s %s' % (q['fix']['d'][:4], N3(q['fix']['v']))) for q in lpre + [lcur]],
               leg=[['c5', '固定扣：各輪熊底的最低點', 'Fixed exclusion: low at each bear bottom', 'ring']],
               dz=('這是什麼：同一個長期持有者 NUPL，但把成本幾乎是零、多半不會再動的老幣拿掉，看真正可能賣的那些人賺賠多少。兩種扣法一起畫，細線是不扣的。'
                   '實線是固定扣：每天都扣 2009–2012 年最後一次移動、到那天還沒動的幣（現在 %s顆，佔長期持有者 %s%%）。每輪扣的是同一批幣，跨輪比較看這條。'
                   '虛線是滾動扣：扣當天已經放了 10 年以上的幣（現在 %s顆，佔 %s%%），和「獲利供給」「長期持有者虧損比例」兩張卡的扣法一樣。'
                   '怎麼看：現在不扣 %s，固定扣 %s（價格是扣掉之後成本的 %s 倍），滾動扣 %s。固定扣在歷次熊底的最低點：%s；這一輪到目前最低是 %s %s。'
                   '要保留的地方：兩種扣法各有偏差。固定扣在 2015 年太深：那批幣當時才放 2–5 年，還是正常的長期持有者，又佔了 %s%%，算出來是 %s（價格只有成本的 %s 倍），所以圖從 2017 年畫起。'
                   '滾動扣在 %s 年以前沒有幣可扣，2018 年那輪和不扣是同一條，跨輪不能比；扣掉的那堆一年比一年多，也開始混進 2015–2016 年幾百美元買的幣。'
                   '2012 年以後遺失的幣、ETF 託管的幣都還在裡面。只作讀值。') % (
                   wan2(nx_['fix_coins']), nx_['fix_share'], wan2(nx_['roll_coins']), nx_['roll_share'], N3(nx_['raw']), N3(nx_['fix']), MV(nx_['fix']), N3(nx_['roll']),
                   '、'.join('%s 年 %s' % (q['fix']['d'][:4], N3(q['fix']['v'])) for q in lpre), ym_(lcur['fix']['d']), N3(lcur['fix']['v']),
                   nx_['fix_share15'], N3(l15['fix']['v']), MV(l15['fix']['v']), nx_['roll_first'][:4]),
               de=('What it is: the same long-term holder NUPL with old coins removed, coins that cost almost nothing and mostly never move, to show how the holders who might actually sell are doing. Both exclusions are drawn; the thin line excludes nothing. '
                   'The solid line is the fixed exclusion: every day it removes coins last moved in 2009–2012 and still unmoved (now %.2fM BTC, %s%% of long-term holders). It removes the same coins in every cycle, so use it to compare cycles. '
                   'The dashed line is the rolling exclusion: coins unmoved for 10+ years on that day (now %.2fM BTC, %s%%), the same as the Supply in profit and Long-term holders at a loss cards. '
                   'Reading it: now %s with nothing excluded, %s with the fixed exclusion (price is %s times the cost after excluding) and %s with the rolling one. Fixed-exclusion lows at past bear bottoms: %s; this cycle\'s low so far is %s in %s. '
                   'Caveats: each exclusion is biased. The fixed one is too deep in 2015: those coins were only 2–5 years old then, still ordinary long-term holders, and made up %s%%, giving %s (price at %s times cost), so the chart starts in 2017. '
                   'The rolling one has nothing to remove before %s, so the 2018 cycle matches the unadjusted line and cycles cannot be compared; the pile grows every year and now includes coins bought for a few hundred dollars in 2015–2016. '
                   'Coins lost after 2012 and coins held by ETF custodians are still included. A reading only.') % (
                   nx_['fix_coins'] / 1e6, nx_['fix_share'], nx_['roll_coins'] / 1e6, nx_['roll_share'], N3(nx_['raw']), N3(nx_['fix']), MV(nx_['fix']), N3(nx_['roll']),
                   ', '.join('%s in %s' % (N3(q['fix']['v']), q['fix']['d'][:4]) for q in lpre), N3(lcur['fix']['v']), ym_(lcur['fix']['d']),
                   nx_['fix_share15'], N3(l15['fix']['v']), MV(l15['fix']['v']), nx_['roll_first'][:4]))]
    av = o.get('avgd')   # 2026-11-15 離成本線和均線多遠（oc_extra.avg_viz）：走勢一張（綜合／快和慢），九條線各自的百分位一張
    if av:
        AVN = dict(pl=('冪律', 'Power law'), ctp=('Cointime 價格', 'Cointime price'), tmm=('真實市場均價', 'True market mean'), rp=('實現價', 'Realized price'), v365=('365 天鏈上均價', '365-day on-chain average price'),
                   w200=('200 週均線', '200-week MA'), sth=('短期持有者成本', 'STH cost'), v90=('90 天鏈上均價', '90-day on-chain average price'), d200=('200 日均線', '200-day MA'))
        aym = lambda s_: s_[:7].replace('-', '/'); an1 = lambda v: '%.1f' % v; apc = lambda v: ('%.1f%%' % abs(v))
        past = [x for x in av['lows'] if not x['cur']]; cur = next((x for x in av['lows'] if x['cur']), None)
        amk = [dict(d=dn(x['d']), v=x['v'], col='c3', up=0, zh='%s %s' % (aym(x['d']), an1(x['v'])), en='%s %s' % (x['d'][:7], an1(x['v']))) for x in av['lows']]
        ev = [e_ for e_ in av['ev10'] if e_['f365'] is not None]; eup = sum(e_['f365'] > 0 for e_ in ev); edd = min([e_['dd365'] for e_ in ev] or [0]); bk = av['bk']
        aleg = [['c3', '每一輪熊市的最低讀值', 'Lowest reading of each bear market', 'ring']] + ([['k2', '10：前幾輪熊市都跌破過', '10: broken in every earlier bear market', 'dash']] if past and all(x['v'] < 10 for x in past) else [])
        X['avgd'] = dict(k='avgd', zh='離成本線和均線多遠', en='Distance from cost bases and averages', f='n1', rows=av['rows'], p=2, dom=[0, 100], rng=0,
          modes=[dict(mz='綜合', me='Overall', hz='九條線的平均排名（0＝歷史最低，100＝最高）', he='Average rank of the nine lines (0 = lowest ever, 100 = highest)', ser=[ser(1, zh='平均排名', en='Average rank', col='c3', w=1.8)],
                      refs=[dict(v=10, col='k2')], marks=amk, leg=aleg),
                 dict(mz='快和慢', me='Fast and slow', hz='快線（三條）的平均排名', he='Average rank, three fast lines', hero=1, rng=1095,
                      ser=[ser(3, zh='慢線（六條）', en='Slow lines (six)', col='c3', w=1.7), ser(4, zh='快線（三條）', en='Fast lines (three)', col='c5', w=1.4)])],
          dz='這是什麼：把價格和九條常見的成本線、均線各比一次（例如所有幣的平均成本、短期持有者成本、200 週均線、長期趨勢價），看今天的距離在到當天為止的全部歷史裡排第幾（0＝歷史上最低，100＝最高），九個取平均。數字越低，代表價格比這些線低得越少見，也就是越便宜。'
             '怎麼看：「綜合」是九條的平均，圓圈是每一輪熊市的最低讀值，虛線是 10。「快和慢」把九條分成兩組：快線（短期持有者成本、90 天鏈上均價、200 日均線）跟得快，快線比慢線低，代表最近跌得急。'
             '要保留的地方：它拿全部歷史排名，而每一輪的波動都比上一輪小，近年的低點比較難排到最前面；樣本只有幾輪週期，大方向和晨昏指數的熱度一樣。',
          de='What it is: price is compared with nine common cost lines and averages (such as the average cost of all coins, the short-term holder cost, the 200-week MA and the long-run trend price); for each, today\'s distance is ranked against all history up to that day (0 = the lowest ever, 100 = the highest), and the nine ranks are averaged. The lower the number, the rarer it is for price to sit this far below the lines, so the cheaper it is. '
             'How to read it: "Overall" is the average of the nine; circles mark the lowest reading of each bear market, and the dashed line is 10. "Fast and slow" splits the lines in two: the fast ones (short-term holder cost, 90-day on-chain average price, 200-day MA) react quickly, and fast below slow means the recent fall was quick. '
             'Caveats: it ranks against all history, and each cycle swings less than the one before, so recent lows rarely reach the very bottom of the ranking; there are only a few cycles, and its broad direction matches the Dawn–Dusk heat.')
        arow = lambda c_: row(AVN[c_['key']][0], AVN[c_['key']][1], c_['pct'], f='n0', bar=c_['pct'], col=hcol(c_['pct']),
                              nz='%s · 線在 $%s · 價格比它%s %s' % ('慢' if c_['grp'] == 's' else '快', format(c_['line'], ','), '低' if c_['dist'] < 0 else '高', apc(c_['dist'])),
                              ne='%s · line at $%s · price %s %s' % ('Slow' if c_['grp'] == 's' else 'Fast', format(c_['line'], ','), apc(c_['dist']), 'below' if c_['dist'] < 0 else 'above'))
        X['avgdc'] = dict(k='avgdc', zh='九條線各自排第幾', en='Where price ranks against each line', hz='平均', he='Average', hs=dict(v=av['value'], f='n1'), list=dict(rows=[arow(c_) for c_ in av['comps']]),
          dz='這是什麼：把「離成本線和均線多遠」拆成九條線各自來看。每一條的數字是價格離它的距離在全部歷史裡排第幾（0＝歷史上最低的位置，100＝最高），九個的平均就是那張圖的讀數。'
             '怎麼看：小字是這條線現在在多少錢，和價格比它高或低多少；「慢」的線變得慢（例如所有幣的平均成本、200 週均線），「快」的線跟得快。鏈上均價是這段期間鏈上轉帳的金額除以顆數，可以想成這段期間換手的平均價格。'
             '要保留的地方：價格在某條線上面，不代表那條線的排名就高：每條線的歷史擺幅不一樣。',
          de='What it is: "Distance from cost bases and averages" split into its nine lines. Each number is where price\'s distance from that line ranks in all history (0 = the lowest ever, 100 = the highest); the average of the nine is the reading on that chart. '
             'How to read it: the small print gives the line\'s current level and how far price is above or below it; "slow" lines move slowly (such as the average cost of all coins or the 200-week MA), "fast" lines react quickly. The on-chain average price is the dollar value of on-chain transfers in the period divided by the coins moved, roughly the average price at which coins changed hands. '
             'Caveats: price being above a line does not mean that line ranks high, because each line has swung by different amounts in the past.')
        from say_data import own   # 2026-11-15 這兩張是新版自己的圖，舊版沒有讀值可以接，直接寫
        zs = lambda t: (' ' if t[:1].isascii() else '') + t + (' ' if t[-1:].isascii() else '')   # 中文句子裡夾英文、數字開頭的名稱，前後留空格
        v0, v7 = av['value'], av.get('prev7'); evy = [e_ for e_ in ev if e_['f365'] is not None]; worst = min(evy, key=lambda e_: e_['dd365']) if evy else None
        # 2026-11-25 照 WRITING.md：標題講位置（便宜區、貴區、中間），百分位改成「歷史上只有 X% 的日子更低」，同一個數字只出現一次
        deeper = past and all(x['v'] < v0 for x in past)
        if v0 <= 20:
            asz = '和九條成本線、均線比，平均來說歷史上只有約 %d%% 的日子價格比現在更低：這是便宜區；%s。' % (round(v0), '但前幾輪熊底都比現在更低，還有往下的空間' if deeper else '已經和前幾輪熊底差不多低，但便宜區不等於最低點')
            ase = 'Against nine cost lines and averages, on average only about %d%% of days in history had price lower than now: a cheap zone, %s.' % (round(v0), 'though past bear bottoms all went lower, so there is room to fall' if deeper else 'about as low as past bear bottoms, though a cheap zone is not the exact low')
        elif v0 >= 80:
            asz = '和九條成本線、均線比，平均來說歷史上只有約 %d%% 的日子價格比現在更高：這是貴區，接近過去頂部的位置。' % round(100 - v0)
            ase = 'Against nine cost lines and averages, on average only about %d%% of days in history had price higher than now: a rich zone, where past tops sat.' % round(100 - v0)
        else:
            asz = '和九條成本線、均線比，價格在歷史的中段（平均排名 %d，0＝最低、100＝最高）：不便宜也不貴。' % round(v0)
            ase = 'Against nine cost lines and averages, price is mid-history (average rank %d, 0 = lowest, 100 = highest): neither cheap nor rich.' % round(v0)
        X['avgd']['say'] = own([
            ('這一輪最低', "This cycle's low", an1(cur['v']) if cur else '—', an1(cur['v']) if cur else '—', 'neu',
             '這一輪到目前最低是在 %s；前幾輪熊底是 %s。每一輪波動都比上一輪小，近年的低點比較難排到最前面。' % (aym(cur['d']), '、'.join(an1(x['v']) for x in past)) if cur else '這一輪還沒有低點。',
             'This cycle\'s lowest so far came in %s; earlier bear markets bottomed at %s. Each cycle swings less than the one before, so recent lows rarely reach the very bottom of the ranking.' % (cur['d'][:7], ', '.join(an1(x['v']) for x in past)) if cur else 'No low yet in this cycle.'),
            ('第一次跌破 10 之後', 'After first breaking 10', '%d 次裡 %d 次一年後漲' % (len(evy), eup), 'Up a year on: %d of %d' % (eup, len(evy)), 'neu',
             '過去第一次跌到 10 以下的那幾次，%s；但 %s 那次之後一年內還再跌了 %s：這是便宜區，不是底。' % ('多半一年後比當時高' if eup * 2 > len(evy) else '一年後比當時高的不到一半', aym(worst['d']), apc(worst['dd365'])) if worst else '還沒有跌到 10 以下的紀錄。',
             '%s first breaks below 10 were followed by a higher price a year on, but after the %s case price fell another %s within the year: a cheap zone, not a bottom.' % ('Most' if eup * 2 > len(evy) else 'Fewer than half of', worst['d'][:7], apc(worst['dd365'])) if worst else 'No break below 10 on record.'),
            ('一週前', 'A week ago', an1(v7) if v7 is not None else '—', an1(v7) if v7 is not None else '—', 'neu',
             '這一週%s了 %s：%s。' % ('降' if v0 < v7 else '升', an1(abs(v0 - v7)), '價格離這些線更遠、更便宜' if v0 < v7 else '價格往這些線靠近了一些') if v7 is not None else '沒有一週前的讀值。',
             '%s %s this week: %s.' % ('Down' if v0 < v7 else 'Up', an1(abs(v0 - v7)), 'price moved further below the lines, cheaper' if v0 < v7 else 'price moved a little closer to the lines') if v7 is not None else 'No reading from a week ago.')],
          asz, ase)
        cs_ = sorted(av['comps'], key=lambda c_: c_['pct']); lo_, hi_ = cs_[0], cs_[-1]; n10 = sum(1 for c_ in cs_ if c_['pct'] < 10)
        cline = lambda c_, en=False: (('price is %s %s it' % (apc(c_['dist']), 'below' if c_['dist'] < 0 else 'above')) if en else ('價格比它%s %s' % ('低' if c_['dist'] < 0 else '高', apc(c_['dist']))))
        rk = lambda c_: ('歷史上沒有一天，價格相對這條線比現在更低' if round(c_['pct']) <= 0 else '歷史上%s %d%% 的日子，價格相對這條線比現在更低' % ('只有' if c_['pct'] < 50 else '有', round(c_['pct'])))
        rke = lambda c_: ('no day in history had price lower against this line' if round(c_['pct']) <= 0 else '%s%d%% of days in history had price lower against this line' % ('only ' if c_['pct'] < 50 else '', round(c_['pct'])))
        X['avgdc']['say'] = own([
            ('最便宜的一條', 'Cheapest line', AVN[lo_['key']][0], AVN[lo_['key']][1], 'neu', '%s；%s。' % (rk(lo_), cline(lo_)), '%s; %s.' % (rke(lo_)[0].upper() + rke(lo_)[1:], cline(lo_, True))),
            ('最貴的一條', 'Richest line', AVN[hi_['key']][0], AVN[hi_['key']][1], 'neu', '九條裡最不便宜的是這條：%s；%s。' % (rk(hi_), cline(hi_)), 'The least cheap of the nine: %s; %s.' % (rke(hi_), cline(hi_, True)))],
          ('九條線裡有 %d 條已經排到歷史最低的 10%% 以內，最便宜的是%s' % (n10, zs(AVN[lo_['key']][0]).rstrip()) if n10 else '九條線都還沒排到歷史最低的 10%% 以內，最便宜的是%s' % zs(AVN[lo_['key']][0]).rstrip()),
          ('%d of the nine lines are already in the lowest 10%% of history; the cheapest is the %s' % (n10, AVN[lo_['key']][1]) if n10 else 'None of the nine lines is in the lowest 10%% of history yet; the cheapest is the %s' % AVN[lo_['key']][1]))
    rr = o['rrisk']
    X['rrisk'] = dict(k='rrisk', zh='儲備風險', en='Reserve Risk', f='n5', rows=rr['rows'], p=1, log=1, hero=2,
      ser=[ser(3, zh='近 4 年最低 10%', en='4-year bottom 10%', col='c4', dash='4 3', w=1), ser(4, zh='近 4 年最高 10%', en='4-year top 10%', col='c5', dash='4 3', w=1), ser(2, zh='儲備風險', en='Reserve Risk', col='c3', w=1.8)],
      spans=[dict(a=dn(e['start']), b=dn(e['end']), col='c4', op=.18) for e in rr['eps']], leg=[['c4', '在低檔區的期間', 'Time in the low zone', 'box']],
      dz='這是什麼：儲備風險比的是價格和長期持有者的信心。老手把幣放著不賣的時間越久、價格又越低，數值越低，代表「現在的價格相對持有者的信心很便宜」；價格衝高、老手開始賣，數值就變高。單位 ‰ 是千分之一。'
         '怎麼看：實線是儲備風險（對數刻度）；兩條虛線是近 4 年最低 10% 和最高 10% 的門檻，每天跟著移動；青色區塊是落在最低 10% 的期間。'
         '要保留的地方：頂部一輪比一輪低，整條線被壓扁，所以和近 4 年比，不和全部歷史比；2018 年的熊底沒有掉進最低 10%，單看這張會漏掉底部。',
      de='What it is: reserve risk compares price with long-term holders\' conviction. The longer seasoned holders sit on their coins and the lower the price, the lower the reading: price is cheap relative to holders\' conviction. When price runs up and they start selling, it rises. The unit ‰ means per thousand. '
         'How to read it: the solid line is reserve risk (log scale); the two dashed lines are the lowest-10% and highest-10% marks of the last four years, moving daily; cyan bands mark stays in the lowest 10%. '
         'Caveats: tops fall every cycle and squash the line, so it is compared with four years, not all history; the 2018 bear bottom never reached the lowest 10%, so this gauge alone can miss a bottom.')
    def spk(key, jm, col='c3', adj=None):
        """2026-12-26 使用者「頂部雷達裡的指標，為什麼不在頂部訊號裡顯示出圖」→「兩處都改」：12/22 把走勢併成檢視之後，這一段只剩排名橫條。
        清單每一列右邊放一條近一年的小走勢線（sp：v 數值、ref 參考線），點那一列跳到同一張卡的第 jm 個檢視（合併後清單是第 0 個）。沒有走勢資料就不放"""
        v = (o.get('viz') or {}).get(key) or {}; R = [q for q in v.get('rows') or [] if len(q) > 1 and q[1] is not None]
        if len(R) < 20: return {}
        R = [q for q in R if q[0] >= R[-1][0] - 365]; R = [[q[0], q[1] + adj(q[0])] for q in R] if adj else R; sg = lambda y: (lambda z: int(z) if abs(z) >= 1000 else z)(float('%.4g' % y))
        return dict(sp=dict(v=[sg(q[1]) for q in R], ref=(v.get('ref') or {}).get('y'), col=col), jm=jm)
    p6 = cy['p6']; hot = lambda v: 'ac' if v >= 80 else 'c5'
    X['p6'] = dict(k='p6', zh='頂部三指標', en='Top three indicators', hz='進入頂部區的有幾個', he='How many are in the top zone', hs=dict(v=sum(1 for v in p6.values() if v >= 80), f='n0'),
      list=dict(rows=[row('MVRV Z', 'MVRV Z', p6['mvrv_z'], f='n0', bar=p6['mvrv_z'], mk=80, bc='ac', nz='市值對成本 · 和近 4 年比的排名', ne='Value vs cost · rank against four years', **spk('mvrv-zscore', 1)), row('NUPL', 'NUPL', p6['nupl'], f='n0', bar=p6['nupl'], mk=80, bc='ac', nz='帳面賺賠 · 和近 4 年比的排名', ne='Paper profit · rank against four years', **spk('nupl', 2)),
                      row('Puell 倍數', 'Puell multiple', p6['puell'], f='n0', bar=p6['puell'], mk=80, bc='ac', nz='礦工收入 · 和近 4 年比的排名', ne='Miner income · rank against four years', **spk('puell-multiple', 3, 'c5'))]),
      dz='這是什麼：三個常用來找週期頂部的指標。MVRV Z：市值比所有幣的平均成本高多少（換算成和平常相比的倍數）；NUPL：全體帳面賺賠佔市值的比例；Puell 倍數：礦工今天的收入是過去一年平均的幾倍。每一項都和自己近 4 年比排第幾，0 最冷、100 最熱。'
         '怎麼看：橫條是排名，直線是 80（近 4 年最熱的 20%）；任兩項到 80 以上，算進入頂部區。每一列右邊的小線是那一項近一年的原始數值，紅色虛線是它近 4 年的熱門檻，點那一列看大圖。'
         '要保留的地方：只看估值，不看時間；而且只說離頂部多遠，很冷不代表已經到底。',
      de='What it is: three indicators commonly used to spot cycle tops. MVRV Z: how far market value sits above the average cost of all coins (scaled against its usual swings); NUPL: all holders\' paper profit or loss as a share of market value; Puell multiple: miners\' income today against their one-year average. Each is ranked against its own last four years, 0 coldest, 100 hottest. '
         'How to read it: bars show the rank and the tick is 80 (the hottest 20% of four years); any two at 80 or above count as the top zone. The small line on each row is that indicator\'s raw value over the past year, with its four-year hot line dashed in red; tap a row for the full chart. '
         'Caveats: valuation only, not timing; it only measures distance from a top, and cold does not mean the bottom is in.')
    vz = o['viz']
    def vmode(key, zh, en, f, rz, re_, col='c3'):
        v = vz[key]; return dict(mz=zh, me=en, rows=v['rows'], f=f, ser=[ser(1, zh=zh, en=en, col=col, w=1.6)], refs=[dict(v=v['ref']['y'], col='dn', zh=rz, en=re_)] if v.get('ref') else [])
    X['p6v'] = dict(k='p6v', zh='頂部三指標的走勢', en='Top three indicators over time',
      dz='這是什麼：頂部三指標近一年的原始數值，可以切換：MVRV Z（市值比平均成本高多少）、NUPL（全體帳面賺賠佔市值）、Puell 倍數（礦工收入對一年平均）。怎麼看：紅色虛線是各自近 4 年的熱門檻（只有 20% 的日子比它高），線碰到虛線，那一項就算「熱」。要保留的地方：門檻每天跟著近 4 年移動，不是固定的數字。',
      de='What it is: the raw values of the three top indicators over the past year, one at a time: MVRV Z (how far value sits above average cost), NUPL (all holders\' paper profit as a share of value) and the Puell multiple (miner income against its one-year average). How to read it: the red dashed line is each one\'s hot line for the last four years (only 20% of days were higher); when the line touches it, that indicator counts as hot. Caveats: the hot line moves with the four-year window; it is not a fixed number.',
      modes=[vmode('mvrv-zscore', 'MVRV Z', 'MVRV Z', 'n3', '近 4 年的熱門檻', 'Four-year hot line'), vmode('nupl', 'NUPL', 'NUPL', 'n3', '近 4 年的熱門檻', 'Four-year hot line'), vmode('puell-multiple', 'Puell 倍數', 'Puell multiple', 'n3', '近 4 年的熱門檻', 'Four-year hot line', 'c5')])
    pl = cy['powerlaw']; bb = pl['bottom_band']
    import math
    g0 = dn('2009-01-03')
    def pfit(P):
        xs = [math.log10(dn(q[0]) - g0) for q in P]; ys = [math.log10(q[1]) for q in P]; n = float(len(xs)); mx = sum(xs) / n; my = sum(ys) / n
        b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs); return my - b * mx, b
    PU = pfit(pl['tops']); PLo = pfit(pl['bottoms']); pup = lambda t: PU[0] + PU[1] * math.log10(t - g0); plo = lambda t: PLo[0] + PLo[1] * math.log10(t - g0)
    pxm = dict((r[0], r[1]) for r in L['chips']['stress']['rows']); plr = []
    for r in pl['rows']:
        px_ = pxm.get(r[0])
        if not px_: continue
        pos = max(0.0, min(100.0, (r[1] - plo(r[0])) / (pup(r[0]) - plo(r[0])) * 100)); fair = px_ / 10 ** r[1]
        plr.append([r[0], px_, round(pos, 1), round(fair), round(fair * 10 ** pup(r[0])), round(fair * 10 ** plo(r[0])), 0 if pos < 15 else 1 if pos < 35 else 2 if pos < 55 else 3 if pos < 75 else 4, round(10 ** r[1], 4)])
    PLN = [['底部區', 'Bottom zone'], ['偏低', 'Low'], ['中段', 'Middle'], ['偏高', 'High'], ['頂部區', 'Top zone']]; PCUT = [0, 15, 35, 55, 75, 100]
    fairl = dict(c=3, zh='趨勢價（冪律合理價）', en='Trend price (power-law fair value)', col='k2', dash='3 3')
    X['pl'] = dict(k='pl', zh='冪律：比特幣的長期趨勢價', en='Power law: Bitcoin\'s long-run trend price',
      modes=[dict(mz='在通道裡的高低', me='Place in the channel', hz='通道位置（0%＝貼著底線，100%＝碰到頂線）', he='Channel position (0% = on the bottom line, 100% = at the top line)', rows=plr, p=1, f='p1', tf='lin', dom=[-4, 104], ax=[100, 50, 0],
                  ser=[ser(2, zh='通道位置', en='Channel position', t='cat', cc=6, cols=SC, w=2, names=PLN)], zones=[dict(lo=PCUT[i_], hi=PCUT[i_ + 1], col=SC[i_]) for i_ in range(5)],
                  top=[dict(c=4, zh='頂線（歷次牛頂的連線）', en='Top line (through past tops)', col='dn', dash='5 4'), fairl, dict(c=5, zh='底線（歷次熊底的連線）', en='Bottom line (through past bottoms)', col='c3', dash='5 4')],
                  leg=[[SC[i_], PLN[i_][0] + ' %d–%d%%' % (PCUT[i_], PCUT[i_ + 1]), PLN[i_][1] + ' %d–%d%%' % (PCUT[i_], PCUT[i_ + 1]), 'box'] for i_ in range(5)]),
             dict(mz='是趨勢價的幾倍', me='Multiple of trend', hz='價格 ÷ 趨勢價', he='Price ÷ trend price', rows=plr, p=1, f='x2', log=1, ser=[ser(7, zh='價格 ÷ 趨勢價', en='Price ÷ trend price', col='ac', w=1.7)], refs=[dict(v=1, col='k2', zh='1 倍＝剛好在趨勢價', en='1× = exactly on trend')], top=[fairl],
                  zones=[dict(lo=bb[0], hi=bb[1], col='c3', zh='在歷次底部的範圍內', en='Inside the range of past bottoms', nz='歷次底部範圍', ne='the range of past bottoms')],
                  marks=[dict(d=dn(t[0]), v=t[1], col='dn' if t[1] >= 1 else 'c3', up=1 if t[1] >= 1 else 0, zh='%s%s %.2f×' % (yr(t[0]), ' 目前最低' if lopen(t[0]) else '', t[1]), en='%s%s %.2f×' % (yr(t[0]), ' low so far' if lopen(t[0]) else '', t[1])) for t in pl['tops'] + pl['bottoms']],
                  leg=[['c3', '歷次底部的範圍 %.2f–%.2f×' % (bb[0], bb[1]), 'Range of past bottoms %.2f–%.2f×' % (bb[0], bb[1]), 'box']])],
      dz='冪律是什麼：把比特幣 2010 年以來的價格畫在對數圖上，它一直沿著一條越來越平的曲線往上長，這條線就是冪律趨勢，可以想成「照過去的成長速度，今天大概值多少」，這裡叫趨勢價（每天只用當天以前的價格算，沒有偷看未來）。價格會繞著它上下擺：牛市頂部衝到它的好幾倍，熊市底部跌到它的 %.2f–%.2f 倍。''「在通道裡的高低」：把歷次熊底連成一條底線、歷次牛頂連成一條頂線，0%% 是貼著底線（跌破也顯示 0%%）、100%% 是碰到頂線，線從冷色到熱色分五段。「是趨勢價的幾倍」：價格直接除以趨勢價，1 倍就是剛好在趨勢上。''要保留的地方：底線和頂線是事後把過去的底和頂連起來的，只有四輪；比特幣越長越大，以後的擺幅可能更小，便宜也可能便宜很久。' % (bb[0], bb[1]), de='What a power law is: plot Bitcoin\'s price since 2010 on a log chart and it keeps climbing along a curve that flattens over time. That curve is the power-law trend: roughly what Bitcoin is worth today if it keeps growing at its past pace, called the trend price here (each day fitted only on prices up to that day, so no hindsight). Price swings around it: bull-market tops reach several times the trend, bear-market bottoms fall to %.2f–%.2f× of it. ''Place in the channel: past bear bottoms are joined into a bottom line and past bull tops into a top line; 0%% is on the bottom line (below it also shows 0%%) and 100%% is at the top line, coloured from cool to hot in five bands. Multiple of trend: price divided by the trend price; 1× is exactly on trend. ''Caveats: the bottom and top lines join past lows and highs after the fact, and there are only four cycles. As Bitcoin grows its swings may shrink, and cheap can stay cheap for a long time.' % (bb[0], bb[1]))
    # ── 頂部訊號 ──
    p20 = cy['p20']
    X['p20'] = dict(k='p20', zh='MVRV ÷ 前一輪高點', en='MVRV ÷ prior-cycle peak', f='n3', rows=p20['rows'], ser=[ser(1, zh='MVRV ÷ 前高', en='MVRV ÷ prior peak', col='c3', w=1.7)],
      refs=[dict(v=.75, col='dn', zh='0.75 警戒線（約 $%s）' % format(p20['k075'], ','), en='0.75 warning line (about $%s)' % format(p20['k075'], ',')), dict(v=.8, col='dn', zh='0.80', en='0.80')],
      marks=[dict(d=r_[0], v=r_[1], col='dn', up=1, zh='2025 頂 %.2f' % r_[1], en='2025 top %.2f' % r_[1]) for r_ in [min(p20['rows'], key=lambda q_: abs(q_[0] - dn('2025-10-06')))] if abs(r_[0] - dn('2025-10-06')) <= 7],
      zones=[dict(lo=.75, hi=None, col='dn', zh='0.75 以上：接近前一輪頂部的熱度', en='Above 0.75: close to the last top\'s heat', nz='0.75 警戒線', ne='the 0.75 warning line')],
      dz='這是什麼：MVRV 是價格除以所有幣的平均成本（每顆幣最後一次移動時的價格），1 倍代表大家平均不賺不賠，越高代表整體賺得越多、市場越熱。每輪頂部的 MVRV 一輪比一輪低，所以這張拿現在的 MVRV 去比前一輪頂部時的最高值，比值 1 就是和那時一樣熱。'
         '怎麼看：線是這個比值；紅線 0.75 和 0.80 是警戒線，0.75 以上塗淡紅，要連 5 天站上才算數。紅點是 2025 年頂部時的比值。'
         '要保留的地方：這張圖 2021 年起才有，只經過 2021 和 2025 兩次頂部；警戒線是看這兩次定的。',
      de='What it is: MVRV is price divided by the average cost of all coins (the price when each coin last moved). 1× means holders are break-even on average; the higher it is, the more they are up and the hotter the market. Each cycle\'s top comes at a lower MVRV, so this chart compares today\'s MVRV with the last top\'s peak; a ratio of 1 would be as hot as then. '
         'Reading it: the line is that ratio; the red lines at 0.75 and 0.80 are warning lines, shaded above 0.75, and they count only after five straight days above. The red dot is the ratio at the 2025 top. '
         'Caveats: the chart starts in 2021 and has seen only two tops, 2021 and 2025; the warning lines were set by looking at them.')
    tr = o['top_radar']; RN = {'lth-mvrv-zscore': ('長期持有者的獲利熱度（MVRV Z）', 'Long-term holder profit heat (MVRV Z)', 'n3'), 'supply-in-profit-pct': ('在賺錢的幣佔比', 'Share of coins in profit', 'p1'), 'lth-net-position-change-30d-btc': ('長期持有者 30 天淨增減', 'Long-term holders\' 30-day net change', 'btc')}
    fx = lambda f, v: ('%.2f' % v).replace('-', '−') if f == 'n3' else ('%.1f%%' % v) if f == 'p1' else (('%+.1f 萬顆' % (v / 1e4)).replace('-', '−'))
    fxe = lambda f, v: fx(f, v) if f != 'btc' else '%s%sK BTC' % ('+' if v > 0 else '−' if v < 0 else '', format(int(round(abs(v) / 1e3)), ','))   # 英文的顆數（舊版把「15.2 萬顆」換成「15.20K」是錯的，應該是 152K）
    # 2026-12-26 使用者「兩處都改」：長期持有者 30 天淨減少 173.7 萬顆，是 2025 年頂部的 547%，但這 30 天有好幾天是交易所搬錢包（幣一搬就重新算持有時間，
    # 從長期持有者變成短期持有者）。30 天內有疑似搬錢包日（move_days.py）或交易所公告搬的老幣（exch_moves，平均幣齡 155 天以上的那幾筆）時：
    # 那一列不標紅、不和 2025 年頂部比，文字講清楚哪幾天、約多少顆。原始數字不改
    # 2026-12-26 使用者：「我們的數據可以把搬錢包的數據排除的部分表示出來嗎？避免失真」：最新 30 天裡有搬錢包日時，這一列的數字、橫條、小走勢線都改用扣掉之後的（reads.lth_excl），原始數字寫在旁邊
    LX = lth_excl(o) if tr.get('lth-net-position-change-30d-btc', {}).get('value') is not None and tr['lth-net-position-change-30d-btc']['value'] < 0 else None; LX = LX if LX and LX['cut'] else None
    lxv = round(tr['lth-net-position-change-30d-btc']['value'] + LX['cut']) if LX else None   # 雷達自己的最新值加回同一塊（和 lth_color 的最新一天同一個數列）
    LK_ = 'lth-net-position-change-30d-btc'; RMV = LX['days'] if LX else []; _md = lambda d: '%d/%02d' % (int(d[5:7]), int(d[8:10])); _mde = lambda d: '%s %d' % (['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][int(d[5:7]) - 1], int(d[8:10]))
    def rtone(k2, x):
        v = lxv if k2 == 'lth-net-position-change-30d-btc' and LX else x['value']
        if k2 == 'lth-mvrv-zscore': return 'dn' if x['pct_since_2022_11'] >= 90 else None
        if k2 == 'supply-in-profit-pct': return 'dn' if v >= 95 else 'up' if v <= 50 else None
        return 'up' if v > 0 else 'dn' if v <= x['p10_since_2022_11'] else None
    X['radar'] = dict(k='radar', zh='頂部雷達：2025 年頂部時亮起的三項', en='Top radar: three gauges that lit up at the 2025 top', hz='三項裡排名最高的一項（100＝2022/11 以來最高）', he='Highest-ranked of the three (100 = highest since Nov 2022)', hs=dict(v=max(x['pct_since_2022_11'] for x in tr.values()), f='n0'),
      list=dict(rows=[row(RN[k2][0], RN[k2][1], lxv if (k2 == LK_ and LX) else x['value'], f=RN[k2][2], bar=round(LX['pct'], 1) if (k2 == LK_ and LX) else x['pct_since_2022_11'], bc='ink', col=rtone(k2, x),
                          nz=('已扣掉搬錢包約 %s（原始 %s）；' % (fx('btc', abs(LX['cut'])).lstrip('+'), fx('btc', x['value'])) if k2 == LK_ and LX else '') + '2025 頂部附近的極值 ' + fx(RN[k2][2], x['extreme_near_2025_top']),
                          ne=('About %s of wallet moves removed (raw %s); ' % (fxe('btc', abs(LX['cut'])).lstrip('+'), fxe('btc', x['value'])) if k2 == LK_ and LX else '') + 'Extreme near the 2025 top ' + fxe(RN[k2][2], x['extreme_near_2025_top']),
                          **spk(k2, j_ + 1, 'c3' if k2 == 'lth-mvrv-zscore' else 'c4', adj=LX['f'] if (k2 == LK_ and LX) else None)) for j_, (k2, x) in enumerate(tr.items())]),
      dz='這是什麼：2025 年頂部附近，有三個指標同時到了極端：長期持有者（幣放了 155 天以上沒動的人）的帳面獲利特別高（MVRV Z：拿他們現在的獲利和歷史平常比，高出幾個標準差）、幾乎所有幣都在賺錢、長期持有者一個月內大量賣出或轉手。這張把三項放在一起，看現在離那時的樣子多遠。'
         '怎麼看：每一列是一個指標，大數字是現在的值，橫條是它在 2022 年 11 月以來的排名（越長代表越少日子比現在高），下面寫 2025 年頂部附近的極值。每一列右邊的小線是那一項近一年的走勢，紅色虛線是 2025 年頂部附近的極值，點那一列看大圖。'
         '要保留的地方：三項是事後挑的，只對過一次頂部；長期持有者賣出那一項，頂部時是很大的負數，橫條短反而比較像頂部。交易所或大戶搬錢包時，幣一搬就不再算長期持有者，這一項會突然掉很多；最近 30 天有這種日子時，這一列用的是扣掉之後的數字（估計：只扣那幾天比平常多掉的部分，最多算到搬動的顆數）。',
      de='What it is: near the 2025 top three gauges hit extremes together: long-term holders (coins unmoved for 155+ days) sat on unusually large paper profits (MVRV Z: their profit against its history, in standard deviations), almost every coin was in profit, and long-term holders sold or moved a lot within a month. This card puts the three side by side to show how far today is from that. '
         'Reading it: each row is one gauge; the big number is today\'s value, the bar its rank since November 2022 (longer means fewer days were higher), and the note gives its extreme near the 2025 top. The small line on each row is that gauge over the past year, with the 2025-top extreme dashed in red; tap a row for the full chart. '
         'Caveats: the three were picked after the fact and checked against only one top; for the long-term holder selling row the top reading was a large negative number, so a short bar is the more top-like one. When an exchange or a large holder moves wallets, the coins stop counting as long-term held and this row drops sharply; when the last 30 days include such days, the row shows the figure with them removed (an estimate: only the extra drop on those days, capped at the amount moved).')
    X['radarv'] = dict(k='radarv', zh='頂部雷達的走勢', en='Top radar over time', dz='這是什麼：頂部雷達三項指標近一年的原始數值，一個檢視看一項。怎麼看：紅色虛線是 2025 年頂部附近的極值，線離它越近越像當時。要保留的地方：只對過一次頂部。', de='What it is: the three top-radar gauges over the past year, one per view. Reading it: the red dashed line is the extreme near the 2025 top; the closer the line, the more today resembles then. Caveat: checked against only one top.',
      modes=[vmode(k2, RN[k2][0], RN[k2][1], RN[k2][2], '2025 頂部附近的極值', 'Extreme near the 2025 top', 'c3' if k2 == 'lth-mvrv-zscore' else 'c4') for k2 in tr])
    for m_ in X['radarv']['modes'] if LX else []:
        if m_['mz'] == RN[LK_][0]:
            m_['rows'] = [[q[0], round(q[1] + LX['f'](q[0])), q[1]] for q in m_['rows']]
            m_['ser'] = [ser(1, zh='扣掉搬錢包（估計）', en='Wallet moves removed (estimate)', col='c4', w=1.7), ser(2, zh='原始', en='Raw', col='k2', w=1.1, op=.75)]
            m_['vl'] = [dict(d=dn(d_), col='k2', dash='2 3', op=.8) for t_, _, ds_, _ in LX['ev'] for d_ in ds_]; m_['leg'] = [['k2', '交易所搬錢包或疑似搬錢包的日子', 'Exchange or likely wallet-move days', 'dash']]
    from say_data import own   # 2026-11-15 頂部雷達：舊版面板只有資料來源、沒有讀值，直接寫
    zs = lambda t: (' ' if t[:1].isascii() else '') + t + (' ' if t[-1:].isascii() else '')
    rmx = max(tr.items(), key=lambda kv: kv[1]['pct_since_2022_11'])
    # 2026-11-25 改寫（WRITING.md）：百分位寫成「2022 年 11 月以來有多少日子比現在高／低」，每項說它代表什麼；標題先講離頂部多遠
    RK = {'lth-mvrv-zscore': ('長期持有者賺多少', 'How much long-term holders are up'), 'supply-in-profit-pct': ('多少幣在賺錢', 'How much supply is in profit'), 'lth-net-position-change-30d-btc': ('長期持有者在賣嗎', 'Are long-term holders selling')}
    def rpc(x, hi=True):   # 「2022 年 11 月以來有 X% 的日子比現在高」；幾乎是最低／最高時直接說
        q = x['pct_since_2022_11']
        if q < 1: return ('2022 年 11 月以來幾乎是最低', 'about the lowest since November 2022')
        if q > 99: return ('2022 年 11 月以來幾乎是最高', 'about the highest since November 2022')
        return ('2022 年 11 月以來有 %d%% 的日子比現在高' % round(100 - q), 'higher on %d%% of days since November 2022' % round(100 - q))
    def rdz(k2, x):
        v, ex = x['value'], x['extreme_near_2025_top']; pz, pe = rpc(x)
        if k2 == 'lth-mvrv-zscore':   # 2026-12-05 負值原本寫成「只高出 -0.08 個標準差」
            if v < 0: return ('長期持有者現在的帳面獲利，比歷史平常還低 %.2f 個標準差，%s；2025 年頂部附近是 %.2f。' % (-v, pz, ex), 'Long-term holders\' paper profit is %.2f standard deviations below normal, %s; near the 2025 top it was %.2f.' % (-v, pe, ex))
            return ('長期持有者現在的帳面獲利，和歷史平常比只高出 %.2f 個標準差，%s；2025 年頂部附近是 %.2f。' % (v, pz, ex), 'Long-term holders\' paper profit is only %.2f standard deviations above normal, %s; near the 2025 top it was %.2f.' % (v, pe, ex))
        if k2 == 'supply-in-profit-pct': return ('現在 %s 的幣價格高於它最後一次移動時的價格，%s；2025 年頂部附近是 %s，幾乎全部在賺錢。' % (fx('p1', v), pz, fx('p1', ex)), '%s of coins are worth more than when they last moved, %s; near the 2025 top it was %s, nearly all of them.' % (fx('p1', v), pe, fx('p1', ex)))
        r = round(v / ex * 100) if ex else 0
        if v < 0 and LX:
            ra = round(lxv / ex * 100) if ex else 0; tail_z = ('約是 2025 年頂部附近那次（%s）的 %d%%' % (fx('btc', -ex).lstrip('+'), ra)) if lxv < 0 and ex else '已經不是淨減少'
            tail_e = ('about %d%% of the %s near the 2025 top' % (ra, fxe('btc', -ex).lstrip('+'))) if lxv < 0 and ex else 'no longer a net decrease'
            return ('長期持有者 30 天內淨減少 %s，其中約 %s出現在 %d 個交易所搬錢包或疑似搬錢包的日子（%s）。幣一搬動就重新算持有時間、不再算長期持有者，這一塊先拿掉，剩下 %s，%s。扣掉的量是估計：只算那幾天比平常多掉的部分，最多算到搬動的顆數。'
                    % (fx('btc', -v).lstrip('+'), fx('btc', abs(LX['cut'])).lstrip('+'), len(RMV), '、'.join(_md(d_) for d_ in RMV), fx('btc', lxv), tail_z),
                    'Long-term holders shed a net %s in 30 days, about %s of it on %d days of exchange or likely wallet moves (%s). A coin that moves restarts its holding clock and stops counting as long-term held, so that part is removed, leaving %s, %s. The amount removed is an estimate: only the extra drop on those days, capped at the amount moved.'
                    % (fxe('btc', -v).lstrip('+'), fxe('btc', abs(LX['cut'])).lstrip('+'), len(RMV), ', '.join(_mde(d_) for d_ in RMV), fxe('btc', lxv), tail_e))
        if v < 0: return ('長期持有者 30 天內淨減少 %s（賣出或轉手），約是 2025 年頂部附近那次（%s）的 %d%%。' % (fx('btc', -v).lstrip('+'), fx('btc', -ex).lstrip('+'), r), 'Long-term holders shed a net %s in 30 days (sold or moved), about %d%% of the %s near the 2025 top.' % (fxe('btc', -v).lstrip('+'), r, fxe('btc', -ex).lstrip('+')))
        return ('長期持有者 30 天內淨增加 %s，在累積，不是頂部時的樣子（2025 年頂部附近是淨減少 %s）。' % (fx('btc', v).lstrip('+'), fx('btc', -ex).lstrip('+')), 'Long-term holders added a net %s in 30 days: accumulating, not what a top looks like (near the 2025 top they shed %s).' % (fxe('btc', v).lstrip('+'), fxe('btc', -ex).lstrip('+')))
    rps = [x['pct_since_2022_11'] for x in tr.values()]; rhot = sum(1 for q_ in rps if q_ >= 90)
    rsz = ('頂部跡象出現：三項裡有 %d 項排到 2022 年 11 月以來最熱的 10%%。' % rhot, 'Top signs are showing: %d of the three are in the hottest 10%% of days since November 2022.' % rhot) if rhot >= 2 else \
          ('接近頂部門檻：%s排到 2022 年 11 月以來最熱的 20%%。' % zs(RN[rmx[0]][0]).strip(), 'Close to the top line: %s is in the hottest 20%% of days since November 2022.' % RN[rmx[0]][1]) if max(rps) >= 80 else \
          ('離頂部還遠：2025 年頂部時亮起的三個指標，現在都沒有升溫。', 'A top is far off: none of the three gauges that lit up at the 2025 top is warming.')
    X['radar']['say'] = own([(RK[k2][0], RK[k2][1], fx(RN[k2][2], lxv if (k2 == LK_ and LX) else x['value']), fxe(RN[k2][2], lxv if (k2 == LK_ and LX) else x['value']), 'warn' if x['pct_since_2022_11'] >= 90 else 'neu', rdz(k2, x)[0], rdz(k2, x)[1]) for k2, x in tr.items()], rsz[0], rsz[1])
    pi = p['pi_cycle']
    X['pi'] = dict(k='pi', zh='Pi Cycle：短期漲得太快了嗎', en='Pi Cycle: has price run up too fast', hz='短期均線 ÷ 長期均線的兩倍（到 1 就是碰到）', he='Short average ÷ twice the long average (1 = a touch)', hs=dict(v=pi, f='n3'),
      list=dict(rows=[row('現在的比值', 'Ratio now', pi, f='n3', bar=pi * 100, mk=100, bc='ac', col='dn' if pi >= 1 else 'c5' if pi >= .9 else None, nz='到 1 就是碰到；前三輪頂部都在那前後', ne='1 is a touch; the last three tops came around one')]),
      dz='這是什麼：拿兩條價格均線比：111 日均線（大約最近四個月的平均價）和 350 日均線的兩倍（大約一年平均價的兩倍）。短期均線追上長期均線的兩倍，代表價格幾個月內漲得遠遠超過一年的平均，2013、2017、2021 年的頂部都在這前後不久。'
         '怎麼看：大數字和橫條是兩者的比值，橫條上的刻度是 1，碰到就是過去頂部出現的位置。'
         '要保留的地方：只用價格，而且 2025 年的頂部沒碰到 1；頂部一輪比一輪溫和，以後可能更難碰到。',
      de='What it is: two price averages compared: the 111-day average (roughly the last four months) and twice the 350-day average (roughly twice the one-year average). When the short one catches up with twice the long one, price has run far above its yearly average within months; the 2013, 2017 and 2021 tops all came soon around that. '
         'Reading it: the big number and the bar are the ratio of the two; the tick on the bar is 1, where past tops appeared. '
         'Caveats: it uses price alone, and the 2025 top never reached 1; tops are getting milder, so it may get harder to reach.')
    tm = cy['tidemark']; tl = lambda v: 'ac' if v is not None and v >= 70 else 'c5' if v is not None and v >= 50 else 'k2'
    CE = {'鏈上估值': 'On-chain valuation', '持有者行為': 'Holder behaviour', '資金流與機構': 'Flows and institutions', '槓桿與衍生品': 'Leverage and derivatives', '情緒': 'Sentiment'}
    TMB = tm['bottom']['signal'] > tm['top']['signal']   # 2026-12-01 使用者「daybreak 上的 tidemark 是不是只有頂部訊號」→「改，跟著分數切」：底部分數比較高時，大數字、第一列和歷史圖的預設都換成底部
    _tr = [row('頂部分數', 'Top score', tm['top']['signal'], f='n1', bar=tm['top']['signal'], mk=[50, 70], bc='ac', nz='50 進入頂部窗口、70 高度警戒', ne='50 opens the top window, 70 is high alert'), row('熱度（估值多貴）', 'Heat (how expensive)', tm['top']['heat'], f='n1', bar=tm['top']['heat'], mk=[40, 65], bc='ac')]
    _br = [row('底部分數', 'Bottom score', tm['bottom']['signal'], f='n1', bar=tm['bottom']['signal'], mk=[50, 70], bc='ac', nz='50 進入底部區、70 強烈底部', ne='50 opens the bottom zone, 70 a strong bottom'), row('冷度（估值多便宜）', 'Cold (how cheap)', tm['bottom']['cold'], f='n1', bar=tm['bottom']['cold'], bc='ac')]
    X['tm'] = dict(k='tm', zh='Tidemark：外部模型的頂部和底部分數', en='Tidemark: an outside model\'s top and bottom scores',
      hz='底部分數（0–100，50 進入底部區）' if TMB else '頂部分數（0–100，50 進入頂部窗口）', he='Bottom score (0–100; 50 opens the bottom zone)' if TMB else 'Top score (0–100; 50 opens the top window)', hs=dict(v=tm['bottom' if TMB else 'top']['signal'], f='n1'),
      list=dict(rows=([_br[0], _tr[0], _br[1], _tr[1]] if TMB else [_tr[0], _br[0], _tr[1], _br[1]]) +
                     [row(c[0], CE.get(c[0], c[0]), c[1], f='n1', bar=c[1] if c[1] is not None else None, bc='ac' if (c[1] or 0) >= 80 else 'ink', nz='分項' if c[1] is not None else '這一項今天沒有資料', ne='Category' if c[1] is not None else 'No data today') for c in tm['cats']]),
      dz='這是什麼：Tidemark 是外部做的綜合模型，不是我們的指標。它把鏈上估值、持有者行為、資金流、槓桿、情緒等指標各自打分，再加上「離上一輪頂部或底部過了多久」，合成兩個 0–100 的分數：頂部分數量離頂部多近，底部分數量離底部多近。'
         '怎麼看：每一列是一個分數，橫條上的刻度是門檻：頂部 50 進入窗口、70 高度警戒；底部 50 進入底部區、70 強烈底部。下面幾列是各分項（越高越熱），今天沒資料的會標出來。'
         '要保留的地方：規則和權重是 Tidemark 定的、可能改版，我們照抄它每天的分數，沒有自己回測過。',
      de='What it is: Tidemark is an outside composite model, not one of ours. It scores on-chain valuation, holder behaviour, flows, leverage and sentiment, adds how long it has been since the last top or bottom, and combines them into two 0–100 scores: the top score for how close a top is, the bottom score for how close a bottom is. '
         'Reading it: each row is one score, and the ticks on the bars are the lines: 50 opens the top window and 70 is high alert; 50 is the bottom zone and 70 a strong bottom. The rows below are its categories (higher is hotter); any without data today are marked. '
         'Caveats: Tidemark sets the rules and weights and may change them; we copy its daily scores and have not backtested them ourselves.')
    th_ = [list(r) for r in tm['hist']['rows']]
    if th_ and (tm.get('price_date') or tm.get('date')) and th_[-1][0] == dn(tm.get('price_date') or tm['date']) and (tm.get('top') or {}).get('signal') is not None and (tm.get('bottom') or {}).get('signal') is not None:   # 2026-12-01：Tidemark 頁面裡的歷史是逐輪回算的，最後一天和它的即時讀數（上一張卡、讀數、推薦文字用的）會差幾分（11/30 底部 49.2 對 51.5）；最後一點改用即時讀數，圖和字才一致
        tp_, bt_ = tm['top'], tm['bottom']; th_[-1][2:7] = [tp_['signal'], tp_.get('heat', th_[-1][3]), tp_.get('timing', th_[-1][4]), bt_['signal'], bt_.get('cold', th_[-1][6])]
    tmt = [dict(d=dn(d_), col='k2', dash='4 3') for d_ in tm['hist'].get('tops') or []]; tmb = [dict(d=dn(d_), col='k2', dash='4 3') for d_ in tm['hist'].get('bottoms') or []] + ([dict(d=dn(tm['hist']['low']['date']), col='up', dash='1 3', op=.9)] if (tm['hist'].get('low') or {}).get('date') else [])
    X['tmh'] = dict(k='tmh', zh='Tidemark 分數的歷史', en='Tidemark scores over time', _m=1 if TMB else 0,   # 底部分數比較高時預設打開「底部視角」（_m 是網站記目前檢視的欄位）
      dz='這是什麼：外部模型 Tidemark 兩個分數（各自怎麼算，見「今天的分數」）的歷史，2011 年起每週、近一年每天，可以看過去頂部和底部前後分數升到多高、提前多久亮。'
         '怎麼看：「頂部視角」粗線是頂部分數，另一條實線是熱度（估值多貴），灰虛線是時間（離以前頂部出現的時間多近），橫線是 50 窗口和 70 警戒，直虛線是歷次頂部。「底部視角」粗的綠線是底部分數，藍線是冷度（估值多便宜），橫線是 50 底部區，直虛線是歷次底部，綠色點線是這一輪到目前的低點。'
         '要保留的地方：歷史是用現在的規則回算的，不是當時真的這樣亮；有些指標 2012 年底以後才有，之前只有熱度。最後一天用的是 Tidemark 當天的即時讀數（和「今天的分數」同一個數），回算的歷史在同一天可能差幾分。',
      de='What it is: the history of the two scores from the outside model Tidemark (how they are built: see "Scores today"), weekly since 2011 and daily for the past year, to see how high they rose around past tops and bottoms and how early. '
         'Reading it: in the top view the thick line is the top score, the other solid line is heat (how expensive) and the grey dashes are timing (how close to when past tops came); horizontal lines mark the 50 window and 70 alert, vertical dashes past tops. In the bottom view the thick green line is the bottom score and the blue line is cold (how cheap); the horizontal line is the 50 bottom zone, vertical dashes past bottoms, and the green dotted line this cycle\'s low so far. '
         'Caveats: the history is back-calculated under today\'s rules, not what it showed at the time; some inputs start in late 2012, before which only heat exists. The last day uses Tidemark\'s live reading for that day (the same figure as in "Scores today"); the back-calculated history can differ by a few points on the same day.',
      modes=[dict(mz='頂部視角', me='Top view', rows=th_, p=1, f='n1', dom=[0, 100], hero=2, ser=[ser(4, zh='時間', en='Timing', col='k2', dash='4 3', w=1), ser(3, zh='熱度', en='Heat', col='c5', w=1.2), ser(2, zh='頂部分數', en='Top score', col='dn', w=2)], refs=[dict(v=50, col='k2', zh='50 窗口', en='50 window'), dict(v=70, col='k2', zh='70 警戒', en='70 alert')], vl=tmt, leg=[['k2', '歷次週期頂部', 'Past cycle tops', 'dash']]),
             dict(mz='底部視角', me='Bottom view', rows=th_, p=1, f='n1', dom=[0, 100], hero=1, ser=[ser(6, zh='冷度', en='Cold', col='c3', w=1.2), ser(5, zh='底部分數', en='Bottom score', col='up', w=2)], refs=[dict(v=50, col='k2', zh='50 底部區', en='50 bottom zone')], vl=tmb, leg=[['k2', '歷次週期底部', 'Past cycle bottoms', 'dash'], ['up', '這一輪目前的低點', 'This cycle\'s low so far', 'dash']])])
    # ── 底部訊號 ──
    ac = cy['age_cost']; cr = ac['crosses']
    apx = ser(1, zh='BTC 價格', en='BTC price', col='ink', w=1.3, op=.7); c36 = ac.get('c36') or {}
    X['agecost'] = dict(k='agecost', zh='各幣齡已實現價格', en='Realized Price by Coin Age',
      modes=[dict(mz='6–12 與 12–18 個月', me='6–12 vs 12–18 months', hz='6–12 個月前買的成本', he='Cost of coins bought 6–12 months ago', hero=2, one=1, f='usd0', rows=ac['rows'], ser=[apx, ser(3, zh='持有 12–18 個月的成本', en='Cost of coins held 12–18 months', col='c3', w=2), ser(2, zh='持有 6–12 個月的成本', en='Cost of coins held 6–12 months', col='ac', w=2)],
                  marks=[dict(d=dn(x['date']), v=x['cost'], on=0, col='up' if x['kind'] == 'golden' else 'dn', up=1 if x['kind'] == 'golden' else 0, zh=x['date'][:7].replace('-', '/') + (' 上穿' if x['kind'] == 'golden' else ' 下穿'), en=x['date'][:7] + (' cross up' if x['kind'] == 'golden' else ' cross down')) for x in cr]),
             dict(mz='3–6 個月', me='3–6 months', hz='近 3–6 個月買家的成本', he='Cost of buyers from the last 3–6 months', hero=1, one=1, f='usd0', rows=ac['rows'], ser=[apx, ser(4, zh='持有 3–6 個月的成本', en='Cost of coins held 3–6 months', col='ac', w=2)],
                  marks=[dict(d=dn(u_['date']), v=u_['cost'], on=0, col='up' if u_.get('bear') else 'k2', up=0, zh=u_['date'][:7].replace('-', '/') + ' 站回', en=u_['date'][:7] + ' reclaimed') for u_ in c36.get('ups') or []],
                  leg=[['up', '熊市之後第一次站回', 'First reclaim after a bear market', 'ring'], ['k2', '其他幾次站回', 'Other reclaims', 'ring']]),
             dict(mz='1 週–1 個月', me='1 week–1 month', hz='1 週到 1 個月前買家的成本', he='Cost of buyers from 1 week to 1 month ago', hero=1, one=1, f='usd0', rows=ac['rows'], ser=[apx, ser(5, zh='持有 1 週–1 個月的成本', en='Cost of coins held 1 week–1 month', col='ac', w=2)])],
      dz='這是什麼：把幣依「多久前買的（最後一次移動）」分組，看每一組的平均成本。價格在某一組的成本下面，代表那一批人在虧損；反彈到他們的成本附近，常有人想解套賣出。'
         '怎麼看：第一個視角是近 3–6 個月買家的成本和價格，綠圈是熊市後第一次站回、灰圈是其他幾次站回。第二個視角是 1 週到 1 個月前買的人。6–12 個月和 12–18 個月兩批人成本的交叉在另一張「各幣齡已實現價格交叉」。'
         '要保留的地方：這些線是幾週到幾個月前的買價，比價格落後，價格穿過時往往已經走了一段。',
      de='What it is: coins grouped by when they were bought (last moved), with each group\'s average cost. Price below a group\'s cost means that group is underwater, and rallies back to their cost tend to meet people selling to break even. '
         'Reading it: the first view sets the 3–6 month buyers\' cost against price: green rings are the first reclaim after a bear market, grey rings other reclaims. The second view is coins bought one week to one month ago. The cross between the 6–12 and 12–18 month groups is on its own chart, "Realized Price by Coin Age: the 6–12 vs 12–18 month cross". '
         'Caveats: these lines are what people paid weeks to months ago, so they lag price, and price has usually moved by the time it crosses them.')
    hr = o['hash_ribbons']
    X['hashr'] = dict(k='hashr', zh='Hash Ribbons：礦工在投降嗎', en='Hash Ribbons: are miners capitulating', hz='算力 30 日均 ÷ 60 日均', he='Hashrate 30-day ÷ 60-day average', hs=dict(v=hr['ratio'], f='n3'),
      list=dict(rows=[row('現在的比值', 'Ratio now', hr['ratio'], f='n3', col='c5' if hr['capitulation'] else None, nz='低於 1 是礦工投降' if not hr['capitulation'] else '礦工投降中', ne='Below 1 means miner capitulation'),
                      row('這個狀態已經', 'In this state for', '%d 天' % hr['state_days'], ve='%d days' % hr['state_days']), row('上次交叉', 'Last cross', hr['last_cross'].replace('-', '/'), ve=hr['last_cross']), row('近 90 天最低', '90-day low', hr['min_ratio_90d'], f='n3')]),
      dz='這是什麼：算力是全網礦機的總運算量。30 日平均跌到 60 日平均下面，代表有礦工在關機，通常是挖礦不賺錢、礦工被迫賣幣（礦工投降），過去常出現在底部附近；重新站回上面是投降結束。怎麼看：比值低於 1 就是投降中。要保留的地方：這裡暫時只有讀數，沒有圖。',
      de='What it is: hashrate is the total computing power of all mining rigs. When its 30-day average drops below the 60-day, miners are switching off, usually because mining no longer pays and they are forced to sell (miner capitulation), which has often come near bottoms; crossing back above ends it. Reading it: a ratio below 1 means capitulation. Caveat: readings only here for now, no chart.')
    # ── 2026-11-19 Hash Ribbons 改成圖（bv_more.py 第 7 項；使用者傳 Capriole 的 TradingView 圖：「可以做出這種線嗎？提示買入時間」，看過回測後「做，照實標」）──
    #   上格價格，下格算力 30／60 日均線（對數），兩線之間 30 日在上綠、在下紅；投降期塗淡紅底；原版訊號畫在價格上：一年後漲綠圈、跌紅圈、還不到一年用青色（不和結局同色，㉝）
    hb = (o.get('bvx') or {}).get('hrib')
    if hb and len(hb.get('rows') or []) > 300:
        SG_ = lambda v: ('+%d%%' % v) if v >= 0 else ('−%d%%' % -v)
        YMD = lambda d_: d_.replace('-', '/'); bys = hb['buys']; pre, post, bp = hb['pre'], hb['post'], hb['base_post']
        bcol = lambda b: 'c4' if b['r365'] is None else 'up' if b['r365'] > 0 else 'dn'
        yr0 = L['meta']['bar_date'][:4]; ty = [b for b in bys if b['d'][:4] == yr0]; lb = bys[-1] if bys else None
        X['hashr'] = dict(k='hashr', zh='Hash Ribbons：礦工在投降嗎', en='Hash Ribbons: are miners capitulating', hz='30 日均算力', he='30-day average hashrate', f='ehs', tf='log', p=4, npc=1, hero=1, rng=1095, rows=hb['rows'],
          ser=[ser(2, zh='60 日均線', en='60-day average', col='k2', w=1.2), ser(1, zh='30 日均線', en='30-day average', col='up', w=1.7)],
          bands=[dict(a=1, b=2, col='up', col2='dn', op=.3)],
          spans=[dict(a=a_, b=b_, col='dn', soft=1) for a_, b_ in hb['spans']],
          marks=[dict(d=b['dn'], v=b['px'], on='p', col=bcol(b), up=1, zh='' if b['r365'] is None else '一年 ' + SG_(b['r365']), en='' if b['r365'] is None else '1y ' + SG_(b['r365'])) for b in bys],
          leg=[['dn', '投降期（30 日均在 60 日均下面）', 'Capitulation (30-day below 60-day)', 'box'], ['up', 'Capriole 原版訊號：一年後較高', 'Capriole\'s original signal: higher a year later', 'ring'], ['dn', 'Capriole 原版訊號：一年後較低', 'Capriole\'s original signal: lower a year later', 'ring'], ['c4', '原版訊號：還不到一年，不知道是哪一種', 'Original signal: under a year, outcome unknown', 'ring']],
          src='Bitview · %d/%d' % (int(o['bvx']['date'][5:7]), int(o['bvx']['date'][8:10])), srce='Bitview · ' + o['bvx']['date'][5:].replace('-', '/'),
          dz='這是什麼：算力是全網礦機的總運算量。30 日平均跌到 60 日平均下面，代表有礦工在關機，通常是挖礦不賺錢、礦工被迫賣幣（礦工投降，圖上淡紅底）。Capriole 原版（Hash Ribbons 的作者）把投降結束之後、價格 10 日均線第一次站上 20 日均線那天當訊號，圖上用圓圈標在價格上。'
             '怎麼看：下格是算力的兩條均線，30 日在上面時兩線之間是綠、在下面是紅。圓圈照一年後價格比當時高（綠）或低（紅）上色，還不到一年的是另一個顏色。這裡只算持續 %d 天以上的投降。'
             '要保留的地方：2021 年以前 %d 次訊號，一年後價格 %d 次較高；2021 年以後滿一年的 %d 次只有 %d 次較高、中位數 %s，和同期隨便一天（%d%% 較高、中位數 %s）差不多。礦機效率、託管和算力出租改變了礦工關機的原因，投降和價格的關係比以前弱。只作讀值。' % (hb['min_eps'], pre['n'], pre['up'], post['n'], post['up'], SG_(post['med']), bp['up'], SG_(bp['med'])),
          de='What it is: hashrate is the total computing power of all mining rigs. When its 30-day average drops below the 60-day, miners are switching off, usually because mining no longer pays and they are forced to sell (miner capitulation, red shade). Capriole\'s original version (from the author of Hash Ribbons) takes as its signal the first day after capitulation ends that the 10-day price average crosses above the 20-day; circles mark it on price. '
             'Reading it: the lower pane shows the two hashrate averages, green between them while the 30-day is on top and red while it is below. Circles are coloured by whether price was higher (green) or lower (red) a year later; those under a year old get another colour. Only capitulations of %d days or more count here. '
             'Caveats: before 2021 there were %d signals and price was higher a year later %d times; since 2021 only %d of the %d with a full year were higher, median %s, about the same as any day in that span (%d%% higher, median %s). Rig efficiency, hosting and hashrate rental have changed why miners switch off, so the link to price is weaker than it was. A reading only.' % (hb['min_eps'], pre['n'], pre['up'], post['up'], post['n'], SG_(post['med']), bp['up'], SG_(bp['med'])))
    # ── 2026-11-19 獲利供給：全體 vs 扣掉十年老幣（pipeline/bv_more.py 第 6 項；使用者看了白仙女〈浮盈籌碼佔比，剔除休眠超過 10 年的幣〉的研究後說「加這張卡」）──
    #   只放讀值和歷次熊底，不放對方的分檔建倉規則（網站不給操作建議）；他的 36%／40% 兩條線只有最近兩輪碰過，也不畫
    q_ = (o.get('bvx') or {}).get('psx')
    if q_ and len(q_.get('rows') or []) > 300:
        from say_data import own
        P1 = lambda v: '%.1f%%' % v; YM = lambda d_: d_[:7].replace('-', '/'); lw = q_['lows']; lc = lw[-1]
        done = [c_ for c_ in q_['cross45'] if c_['y1'] is not None]; nup = sum(1 for c_ in done if c_['y1'] > 0); wst = min(c_['worst'] for c_ in done) if done else 0
        ml = lambda w, k: '' if w[k]['d'][:4] == '2020' else P1(w[k]['v'])   # 圖上只寫數字（年份看橫軸，手機上才放得下）；2020 年 3 月的急跌離 2018 太近，只畫圈，數字在讀數裡
        pmk = [dict(d=w['ex']['dn'], v=w['ex']['v'], col='c5', up=0, zh=ml(w, 'ex'), en=ml(w, 'ex')) for w in lw] + \
              [dict(d=w['raw']['dn'], v=w['raw']['v'], col='c3', up=1, zh=ml(w, 'raw'), en=ml(w, 'raw')) for w in lw if w['raw']['v'] - w['ex']['v'] >= 1]
        X['psx'] = dict(k='psx', zh='獲利供給：全體 vs 扣掉十年老幣', en='Supply in profit: all vs excluding 10-year-old coins',
          modes=[dict(mz='兩條比較', me='Both', hz='扣掉十年老幣，在獲利的比例', he='In profit, excluding 10-year-old coins', f='p1', rng=0, p=4, npc=1, hero=1 + len(D1s(q_['rows'], 5)), dom=[25, 100], rows=q_['rows'],
                      ser=D1s(q_['rows'], 5, zh='每日（扣掉十年老幣）', en='Daily (excluding 10-year-old coins)') + [ser(1, zh='全體', en='All supply', col='c3', w=1.5), ser(2, zh='扣掉十年老幣', en='Excluding 10-year-old coins', col='c5', w=2)],
                      refs=[dict(v=50, col='k2', zh='50%', en='50%')], marks=pmk,
                      leg=[['c5', '扣掉十年老幣：歷次熊底', 'Excluding old coins: past bear lows', 'ring'], ['c3', '全體：歷次熊底（2020 年起兩條才分開）', 'All supply: past bear lows (the lines split from 2020)', 'ring']]),
                 dict(mz='十年老幣佔流通量', me='Share of 10-year-old coins', hz='放了 10 年以上的幣佔流通量', he='Coins unmoved for 10+ years, share of supply', f='p1', rng=0, p=4, npc=1, hero=0, rows=q_['rows'],
                      ser=[ser(3, zh='10 年以上的幣佔流通量', en='10+ year coins, share of supply', col='c4', w=2)])],
          src='Bitview · %d/%d' % (int(L['onchain']['bvx']['date'][5:7]), int(L['onchain']['bvx']['date'][8:10])), srce='Bitview · ' + L['onchain']['bvx']['date'][5:].replace('-', '/'),
          dz='這是什麼：在賺錢的幣，是現在價格比它最後一次移動時還高的幣；這張是它們佔全部幣的比例（7 日平均）。熊市底部時，大部分的幣都在虧損。一條是全體，一條扣掉放了 10 年以上沒動的幣（含中本聰時期的幣，現在佔流通量 %s，%s 年才開始有）：這些幣成本極低、幾乎永遠在賺錢，而且越積越多，會把全體的比例墊高。'
             '怎麼看：圓圈是歷次熊底那段的最低點。不扣的話熊底一輪比一輪高，扣掉之後反過來一輪比一輪低，所以兩種都沒有一條固定的線能跨輪通用，要和歷次熊底的高低比。第二個檢視是 10 年以上的幣佔流通量多少。'
             '要保留的地方：老幣不一定是遺失的，哪天動了就會回到計算裡；逐筆 UTXO 計算，沒有排除交易所內部移轉。只作讀值。' % (P1(q_['old']), q_['old_first'][:4]),
          de='What it is: a coin is in profit when today\'s price is above the price when it last moved; this chart is the share of all coins in profit (7-day average). At bear-market bottoms most coins are underwater. One line is all supply; the other leaves out coins unmoved for 10+ years (Satoshi-era coins included; %s of supply now, and none before %s): they cost almost nothing, sit in profit nearly always and keep piling up, which props up the all-supply share. '
             'Reading it: circles mark the low of each bear phase. Left in, each bear bottom sits higher than the last; taken out, each sits lower, so neither version has a fixed line that works across cycles: compare with past bear lows instead. The second view shows how much of supply has been still for 10+ years. '
             'Caveats: old coins are not necessarily lost; any that move rejoin the count. Per UTXO, with exchange-internal transfers not excluded. A reading only.' % (P1(q_['old']), q_['old_first'][:4]))
        lowp = [w['ex']['v'] for w in lw[:-1]]; below = q_['ex'] < min(lowp); sy = q_['since'][:4]
        pz = ('是 %s 年以來最低' % sy) if q_['pct'] < .5 else ('%s 年以來只有 %s 的日子比現在低' % (sy, P1(q_['pct'])))
        pe = ('the lowest since %s' % sy) if q_['pct'] < .5 else ('lower on only %s of days since %s' % (P1(q_['pct']), sy))
        pend = [c_['d'] for c_ in q_['cross45'] if c_['y1'] is None]; all_ = nup == len(done)
        if q_['ex'] <= 45:
            psz = '扣掉十年老幣，只有 %s 的幣在賺錢，%s：照這張圖，這是長期的底部區間，但便宜不代表已經是最低點。' % (P1(q_['ex']), '比歷次熊底都低' if below else '和歷次熊底差不多')
            pse = 'Excluding 10-year-old coins, only %s of supply is in profit, %s: on this chart that is long-run bottom territory, though cheap is not the same as the low.' % (P1(q_['ex']), 'below every past bear bottom' if below else 'about where past bear bottoms were')
        elif q_['ex'] >= 95:
            psz, pse = '扣掉十年老幣，%s 的幣在賺錢，幾乎全部：牛市初期也常這樣，不能單獨當頂部訊號。' % P1(q_['ex']), 'Excluding 10-year-old coins, %s of supply is in profit, nearly all: that is common early in bull markets too, so it is not a top signal on its own.' % P1(q_['ex'])
        else:
            psz, pse = '扣掉十年老幣，%s 的幣在賺錢：不在歷次熊底的位置，也不在高檔。' % P1(q_['ex']), 'Excluding 10-year-old coins, %s of supply is in profit: neither where past bear bottoms were nor high.' % P1(q_['ex'])
        X['psx']['say'] = own([
            ('現在有多少幣在賺錢', 'How much is in profit', P1(q_['ex']), P1(q_['ex']), 'up' if q_['ex'] <= 45 else 'neu',
             '扣掉放了 10 年以上的幣，30 天前還有 %s，%s。不扣的話是 %s，差的部分就是老幣（幾乎全在賺錢）。' % (P1(q_['ex30']), pz, P1(q_['raw'])),
             'Leaving out coins unmoved for 10+ years. It was %s 30 days ago and is now %s. With them left in it is %s; the gap is the old coins, nearly all in profit.' % (P1(q_['ex30']), pe, P1(q_['raw']))),
            ('歷次熊底', 'Past bear lows', '%s–%s' % (P1(min(lowp)), P1(max(lowp))), '%s–%s' % (P1(min(lowp)), P1(max(lowp))), 'neu',
             '扣掉老幣，前 %d 次熊底的最低點都在這個範圍；這一輪%s。不扣的話，熊底反而一輪比一輪高（%s 年是 %s）。' % (len(lowp), '已經比它們都低' if below else '還在這個範圍裡' if q_['ex'] <= max(lowp) else '還沒跌到這裡', lw[-2]['raw']['d'][:4], P1(lw[-2]['raw']['v'])),
             'Excluding old coins, the lows of the past %d bear phases all fell in this range; this cycle %s. Left in, bear lows rise each cycle instead (%s in %s).' % (len(lowp), 'is already below all of them' if below else 'is inside it' if q_['ex'] <= max(lowp) else 'has not got there', P1(lw[-2]['raw']['v']), lw[-2]['raw']['d'][:4])),
            ('第一次跌破 45% 之後', 'After the first drop below 45%', ('%d 次一年後都較高' % len(done)) if all_ else '%d 次裡 %d 次較高' % (len(done), nup), ('Higher a year on, %d of %d' % (nup, len(done))), 'neu',
             '扣掉老幣的比例每一段第一次跌破 45%%（回到 60%% 以上才算新的一段），一年後價格 %s，但之間最多再跌 %d%%。%s次數少，只作讀值。' % (('%d 次都比當時高' % len(done)) if all_ else '%d 次裡 %d 次比當時高' % (len(done), nup), abs(wst), ('最近 %s 跌破過，還沒滿一年。' % '、'.join(YM(d_) for d_ in pend)) if pend else ''),
             'Each first drop of the excluded share below 45%% (a new episode starts only after a return above 60%%): a year later price was higher %s, but it fell as much as another %d%% in between.%s Few cases; a reading only.' % (('all %d times' % len(done)) if all_ else '%d of %d times' % (nup, len(done)), abs(wst), (' The latest, in %s, are under a year old.' % ' and '.join(d_[:7] for d_ in pend)) if pend else ''))],
            psz, pse)
    # ── 2026-11-24 CVDD（pipeline/bv_more.py 第 8 項；使用者看了一篇用 CVDD 找熊底的研究後說「做新卡」）──
    #   價格對數座標配 CVDD 線，第二個檢視是收盤高出 CVDD 多少；照實寫：常數是事後調的、只有四輪
    cq = (o.get('bvx') or {}).get('cvdd')
    if cq and len(cq.get('rows') or []) > 300:
        from say_data import own
        Uc = lambda v: '$' + format(int(round(v)), ','); P1 = lambda v: '%.1f%%' % v; SGc = lambda v: ('+%d%%' % v) if v >= 0 else ('−%d%%' % -v); YM = lambda d_: d_[:7].replace('-', '/'); MDc = lambda d_: '%d/%d' % (int(d_[5:7]), int(d_[8:10]))
        # 2026-12-05 運營回報：12/04 收盤 45,433 第一次跌破 CVDD（2014 年以來唯一一天），卡上寫成「高出 -8.2%」、偏多。負值改寫「低了」，標記帶正負號
        S1 = lambda v: ('+%.1f%%' % v) if v >= 0 else ('−%.1f%%' % -v); GZ = lambda v: ('高出 %.1f%%' % v) if v >= 0 else ('低了 %.1f%%' % -v); GE = lambda v: ('%.1f%% above' % v) if v >= 0 else ('%.1f%% below' % -v)
        cl, cn = cq['lows'], cq['now']; done = [e for e in cq['eps'] if e['y1'] is not None]; nup = sum(1 for e in done if e['y1'] > 0); wst = abs(min(e['worst'] for e in done)) if done else 0
        z, an = cq['z25'], cq['any180']; bd = (int(cq['date'][5:7]), int(cq['date'][8:10])) if cq.get('date') else None
        bvd = o['bvx']['date']; rg = '%s–%s' % (P1(min(w['prem'] for w in cl)), P1(max(w['prem'] for w in cl)))
        X['cvdd'] = dict(k='cvdd', zh='CVDD：歷次熊底的長期地板', en='CVDD: the long-run floor under past bear lows',
          modes=[dict(mz='價格與 CVDD', me='Price and CVDD', hz='CVDD（累計價值幣天銷毀）', he='CVDD (cumulative value-days destroyed)', one=1, f='usd0', log=1, rng=0, hero=2, rows=cq['rows'],
                      ser=[ser(3, zh='BTC 價格', en='BTC price', col='ink', w=1.3, op=.7), ser(2, zh='CVDD 高出 25%', en='CVDD +25%', col='c4', dash='4 3', w=1), ser(1, zh='CVDD', en='CVDD', col='c5', w=2)],
                      marks=[dict(d=w['dn'], v=w['px'], on=0, col='c5', up=0, zh='+' + P1(w['prem']), en='+' + P1(w['prem'])) for w in cl] + [dict(d=cn['dn'], v=cn['px'], on=0, col='ac', up=0, zh=S1(cn['prem']), en=S1(cn['prem']))],
                      leg=[['c5', '歷次熊底離 CVDD 最近的一天（收盤高出多少）', 'Closest close to CVDD in each past bear (premium)', 'ring'], ['ac', '這一輪到目前最近的一天', 'This cycle\'s closest so far', 'ring']]),
                 dict(mz='價格是它的幾倍', me='Price ÷ CVDD', hz='價格 ÷ CVDD', he='Price ÷ CVDD', f='x2', log=1, rng=0, p=3, npc=1, hero=0, rows=cq['rows'],   # 用倍數配對數座標：2013、2017 年的高峰（上千 %）和靠近地板的 1.0x 倍都看得清楚
                      ser=[ser(5, zh='價格 ÷ CVDD', en='Price ÷ CVDD', col='c5', w=1.8)],
                      refs=[dict(v=1.25, col='c4', zh='高出 25%', en='25% above'), dict(v=1, col='dn', zh='CVDD', en='CVDD')],
                      marks=[dict(d=w['dn'], v=round(1 + w['prem'] / 100, 3), col='c5', up=0, zh=P1(w['prem']), en=P1(w['prem'])) for w in cl] + [dict(d=cn['dn'], v=round(1 + cn['prem'] / 100, 3), col='ac', up=0, zh=S1(cn['prem']), en=S1(cn['prem']))])],
          src='Bitview · %d/%d' % (int(bvd[5:7]), int(bvd[8:10])), srce='Bitview · ' + bvd[5:].replace('-', '/'),
          dz='這是什麼：CVDD（累計價值幣天銷毀）把每天被移動的幣，乘上「放了幾天」和當天價格，從 2009 年累加起來，再除以比特幣存在的天數和一個常數（600 萬）。算出來是一條幾乎只往上走的線（過去一年 %s），2014 年以來四次熊底，收盤最接近時都還高出它 %s，沒有跌破過，所以被當成熊底的長期地板。'
             '怎麼看：第一個檢視是價格（對數刻度）和 CVDD，虛線是高出 25%% 的位置，圓圈標出歷次熊底和這一輪離它最近的一天、高出多少。第二個檢視是價格除以 CVDD，1 倍就是碰到地板。'
             '要保留的地方：600 萬這個常數是原作者事後調出來、讓過去的低點剛好碰到線，所以「沒跌破過」有一部分是調出來的；而且只有四輪。用收盤價，算最低價會更近一點。只作讀值。'
             '各家版本：這裡是原作者的公式，和 Glassnode、CoinGlass 的數字差不到 1%%。TradingView 上常見的「CVDD」腳本其實是已實現市值 ÷ 2,200 萬，沒有用到幣天銷毀，數值大約是已實現價格的 91%%（流通量 ÷ 2,200 萬），它的「藍線」是那條 × 1.2；網路上兩種數字讀法會相反。' % (SGc(cq['grow']), rg),
          de='What it is: CVDD (cumulative value-days destroyed) takes each day\'s coins moved, times how long they sat, times that day\'s price, sums it from 2009, then divides by Bitcoin\'s age in days and a constant of 6 million. The result is a line that almost only rises (%s over the past year); in the four bear lows since 2014 the closest close was still %s above it and it has never closed below, which is why it is used as a long-run floor under bear bottoms. '
             'Reading it: the first view shows price (log scale) and CVDD, with a dashed line 25%% above it and circles marking the closest day in each past bear and in this cycle, with how far above it was. The second view is price divided by CVDD: 1× is touching the floor. '
             'Caveats: the 6 million constant was tuned after the fact so past lows touch the line, so "never broken" is partly by design, and there are only four cycles. Closing prices; intraday lows come a little closer. A reading only. '
             'Versions: this is the original formula, within 1%% of Glassnode and CoinGlass. The popular TradingView "CVDD" script is actually realised cap ÷ 22 million, with no coin-days destroyed in it, so it runs at about 91%% of the realised price (supply ÷ 22 million); its "blue line" is that × 1.2. Posts quoting the two read in opposite directions.' % (SGc(cq['grow']), rg))
        cfew = sum(1 for w in cl if w['prem'] < cq['prem']); pend = [e['d'] for e in cq['eps'] if e['y1'] is None]; all_ = nup == len(done)
        if cq['prem'] < 0:
            csz = '價格跌破 CVDD 這條長期地板，收盤低了 %s：2014 年以來 %d 次熊底收盤都沒跌破過，這是第一次，圖上沒有前例可以對照。' % (P1(-cq['prem']), len(cl))
            cse = 'Price has closed below CVDD, the long-run floor, by %s: in %d bear lows since 2014 no close went below it, so this is the first time and the chart has no precedent.' % (P1(-cq['prem']), len(cl))
        elif cq['prem'] < 25:
            csz = '價格只比 CVDD 這條長期地板高 %s：照這張圖，這是歷次熊底的位置，但過去 %d 次熊底%s更貼近地板。' % (P1(cq['prem']), len(cl), '最近時都' if cfew == len(cl) else '多半')
            cse = 'Price is only %s above CVDD, the long-run floor: on this chart that is where past bear bottoms were, though %s of the past %d came closer to the floor.' % (P1(cq['prem']), 'all' if cfew == len(cl) else 'most', len(cl))
        elif cq['prem'] < 60:
            csz, cse = '價格比 CVDD 這條長期地板高 %s：在靠近，但還不在歷次熊底的位置。' % P1(cq['prem']), 'Price is %s above CVDD, the long-run floor: closer, but not yet where past bear bottoms were.' % P1(cq['prem'])
        else:
            csz, cse = '價格比 CVDD 這條長期地板高 %s，離地板還遠：這張圖現在不指方向。' % P1(cq['prem']), 'Price is %s above CVDD, the long-run floor, and far from it: the chart gives no direction now.' % P1(cq['prem'])
        X['cvdd']['say'] = own([
            ('離地板多遠', 'Distance to the floor', S1(cq['prem']), S1(cq['prem']), 'neu' if cq['prem'] < 0 else 'up' if cq['prem'] < 25 else 'neu',
             '收盤 %s、CVDD %s，%s；30 天前還%s%s。這一輪到目前最近的一天是 %s，%s。' % (Uc(cq['px']), Uc(cq['v']), '跌到線下' if cq['prem'] < 0 else '還在線上', GZ(cq['prem30']), ('，一個月裡快速' + ('跌穿' if cq['prem'] < 0 else '靠近')) if cq['prem30'] - cq['prem'] >= 15 else '', MDc(cn['d']), GZ(cn['prem'])),
             'Close %s, CVDD %s, %s; 30 days ago price was %s%s. This cycle\'s closest day so far was %s, %s.' % (Uc(cq['px']), Uc(cq['v']), 'now below the line' if cq['prem'] < 0 else 'still above it', GE(cq['prem30']), (', so it ' + ('broke through' if cq['prem'] < 0 else 'closed in') + ' fast this month') if cq['prem30'] - cq['prem'] >= 15 else '', cn['d'][5:].replace('-', '/'), GE(cn['prem']))),
            ('歷次熊底', 'Past bear lows', '中位數 ' + P1(cq['low_med']), 'Median ' + P1(cq['low_med']), 'neu',
             '%d 次熊底，收盤最接近 CVDD 時高出 %s，中位數換算今天約 %s。CVDD 一年 %s，橫盤越久地板越高，底部不一定要跌到今天算出來的價位。' % (len(cl), rg, Uc(cq['at_med']), SGc(cq['grow'])),
             'In %d bear lows the closest close was %s above CVDD; the median on today\'s CVDD is about %s. CVDD rose %s in a year, so the longer price moves sideways the higher the floor: a bottom need not reach today\'s numbers.' % (len(cl), rg, Uc(cq['at_med']), SGc(cq['grow']))),
            ('第一次靠近到 25% 以內之後', 'After first coming within 25%', ('%d 次一年後都較高' % len(done)) if all_ else '%d 次裡 %d 次較高' % (len(done), nup), 'Higher a year on, %d of %d' % (nup, len(done)), 'neu',
             '每一段第一次高出不到 25%%（回到 60%% 以上才算新的一段），一年後價格 %s，但之間最多再跌 %d%%。落在這一區的日子，半年後價格%s（隨便一天是 %d%%）。%s只有四輪，只作讀值。' % (
                 ('%d 次都比當時高' % len(done)) if all_ else '%d 次裡 %d 次比當時高' % (len(done), nup), wst, '全都比較高' if z['up'] >= 100 else '%d%% 比較高' % z['up'], an['up'], ('這一輪 %s 剛碰到，還沒滿一年。' % '、'.join(YM(d_) for d_ in pend)) if pend else ''),
             'Each first close under 25%% above (a new episode starts after a return above 60%%): a year later price was higher %s, but it fell as much as another %d%% in between. Days inside this zone were %s higher 180 days later (any day: %d%%).%s Only four cycles; a reading only.' % (
                 ('all %d times' % len(done)) if all_ else '%d of %d times' % (nup, len(done)), wst, 'all' if z['up'] >= 100 else '%d%%' % z['up'], an['up'], (' This cycle touched it in %s, under a year ago.' % ' and '.join(d_[:7] for d_ in pend)) if pend else ''))],
            csz, cse)
    # ── 2026-11-25 VDD 倍數（pipeline/bv_more.py 第 10 項；使用者傳了 Checkonchain 那張加註「底背离」的圖，看過回測後說「加成新卡」）──
    #   上格價格，下格倍數（對數），熱度分區照原圖；底背離放寬版標在價格上、照一年後的結果上色，嚴格版（倍數翻倍）圈在倍數上；照實寫放寬版和隨便一天差不多
    vq = (o.get('bvx') or {}).get('vddm')
    if vq and len(vq.get('rows') or []) > 300:
        from say_data import own; import datetime as dt
        N2 = lambda v: '%.2f' % v; YMD = lambda d_: '%d/%d/%d' % (int(d_[:4]), int(d_[5:7]), int(d_[8:10])); SGv = lambda v: ('+%d%%' % v) if v >= 0 else ('−%d%%' % -v); YM = lambda d_: d_[:7].replace('-', '/')
        ZN = lambda v: ('冷', 'cold') if v < .75 else ('涼', 'cool') if v < 1.4 else ('溫', 'warm') if v < 2.9 else ('熱', 'hot')
        vs, vl, bs, bl, bb = vq['strict'], vq['loose'], vq['bs'], vq['bl'], vq['base']; bvd = o['bvx']['date']
        ecol = lambda e: 'c4' if e['r365'] is None else 'up' if e['r365'] > 0 else 'dn'
        fails = [e for e in vl if e['r365'] is not None and e['r365'] <= 0]; lf = fails[-1] if fails else None
        rex = next((e for e in reversed(vq.get('ex') or []) if (dt.date.fromisoformat(bvd) - dt.date.fromisoformat(e['d'])).days < 30), None) if vq.get('raw') is not None else None   # 最近 30 天內扣過搬家才在讀值裡講
        dv = vq['div']; st = 2 if dv is not None and dv >= 2 else 1 if dv is not None and dv >= 1.5 else 0
        X['vddm'] = dict(k='vddm', zh='VDD 倍數：放久的幣動得多不多', en='VDD Multiple: are long-held coins moving',
          hz='VDD 倍數：最近 30 天 ÷ 過去一年（1＝平常）', he='VDD Multiple: last 30 days ÷ past year (1 = usual)', f='n2', log=1, p=2, npc=1, hero=0, rng=0, rows=vq['rows'],
          ser=[ser(1, zh='VDD 倍數', en='VDD Multiple', col='c5', w=1.6), ser(3, zh='沒扣搬錢包', en='Wallet moves left in', col='k2', w=1, op=.6, dash='4 3')],   # 主線放第一條：大數字、異動、一年區間都讀第一條
          zones=[dict(lo=None, hi=.75, col='c3', zh='冷：低於 0.75', en='Cold: below 0.75', nz='冷區 0.75', ne='the 0.75 cold line'), dict(lo=1.4, hi=2.9, col='c5', zh='溫：1.4–2.9', en='Warm: 1.4–2.9', nz='溫區 1.4', ne='the 1.4 warm line'), dict(lo=2.9, hi=None, col='ac', zh='熱：高於 2.9', en='Hot: above 2.9', nz='熱區 2.9', ne='the 2.9 hot line')],
          refs=[dict(v=1, col='k2', zh='一年平均', en='1-year average')],
          marks=[dict(d=e['dn'], v=e['px'], on='p', col=ecol(e), up=0, zh='' if e['r365'] is None else '一年 ' + SGv(e['r365']), en='' if e['r365'] is None else '1y ' + SGv(e['r365'])) for e in vl]
                + [dict(d=e['dn'], v=e['m'], col='ink', up=1, zh='×%.1f' % e['x'], en='×%.1f' % e['x']) for e in vs],
          leg=[['up', '底背離（放寬版）：一年後漲', 'Divergence (loose): up a year later', 'ring'], ['dn', '底背離（放寬版）：一年後跌', 'Divergence (loose): down a year later', 'ring'],
               ['c4', '還不到一年，不知道是哪一種', 'Under a year, outcome unknown', 'ring'], ['ink', '嚴格版：倍數到 60 天前的 2 倍以上', 'Strict: multiple at 2× its level 60 days earlier', 'ring']],
          src='Bitview · %d/%d' % (int(bvd[5:7]), int(bvd[8:10])), srce='Bitview · ' + bvd[5:].replace('-', '/'),
          dz='這是什麼：VDD（價值幣天銷毀）是每天被移動的幣，乘上「放了幾天」和當天價格：放得越久、越值錢的幣一動，數字越大。倍數是最近 30 天平均 ÷ 過去一年平均，高於 1 代表放久的幣最近動得比平常多。熊底前後常見的一種樣子是「底背離」：價格還在跌，放久的幣卻大量移動（老手認賠、籌碼換手）。'
             '怎麼看：線是倍數（對數刻度），色帶照 Checkonchain 原圖分冷（0.75 以下）、溫（1.4–2.9）、熱（2.9 以上）。價格上的圓圈是放寬版的底背離（收盤在 60 日低點 3%% 以內、比 60 天前跌 10%% 以上，倍數卻升到 60 天前的 1.5 倍以上，前後 60 天只算一次），照一年後價格較高或較低上色；倍數上的圓圈是嚴格版（升到 2 倍以上）。'
             '要保留的地方：%s 年以來嚴格版只有 %d 次，一年後 %d 次較高；放寬版滿一年的 %d 次有 %d 次較高、中位數 %s，和隨便一天（%d%% 較高、中位數 %s）差不多。倍數升高只代表老幣在動，可能是認賠投降，也可能是還在出貨。'
             '單日搬錢包已經扣掉：某一天的幣天銷毀是前後兩週中位數的 8 倍以上、而且放了 1 年以上的幣幾乎全從同一個年齡層動（85%% 以上），多半是交易所或託管機構換冷錢包，那天換成中位數；%s 年以來扣了 %d 天%s，虛線是沒扣的。這是照形狀猜的，抓不到每一次。幣天數用 Bitview，和 Checkonchain 近年差 5%% 上下、早年差得多，Checkonchain 沒有扣搬家。只作讀值。'
             % (vq['since'][:4], bs['n'], bs['up'], bl['n'], bl['up'], SGv(bl['med']), bb['up'], SGv(bb['med']), vq['since'][:4], len(vq.get('ex') or []), ('，最近一次 %s' % YMD(vq['ex'][-1]['d'])) if vq.get('ex') else ''),
          de='What it is: VDD (value-days destroyed) is each day\'s coins moved, times how long they sat, times that day\'s price: the older and more valuable the coins that move, the bigger it gets. The multiple is its 30-day average ÷ its one-year average; above 1 means long-held coins moved more than usual lately. One common pattern around bear bottoms is a "bottom divergence": price still falling while old coins move heavily (veterans capitulating, coins changing hands). '
             'Reading it: the line is the multiple (log scale), with bands from the Checkonchain original: cold below 0.75, warm 1.4–2.9, hot above 2.9. Circles on price are the loose divergence (the close within 3%% of its 60-day low and down 10%% or more on 60 days earlier while the multiple reached 1.5× its level then; one count per 60 days), coloured by whether price was higher or lower a year later; circles on the multiple are the strict version (2× or more). '
             'Caveats: since %s the strict version fired only %d times, %d higher a year later; the loose version %d times with a full year, %d higher, median %s, about the same as any day (%d%% higher, median %s). A rising multiple only means old coins are moving: capitulation or continued distribution. '
             'One-day wallet moves are taken out: a day whose coin-days destroyed is 8× or more the median of the two weeks around it, with 85%% or more of the 1-year-plus coins moved coming from a single age band, is most likely an exchange or custodian rotating cold storage, and is replaced by that median; %d days since %s%s. The dashed line leaves them in. This works from the shape alone and will not catch every case. Coin-days from Bitview, within about 5%% of Checkonchain in recent years and further apart early on; Checkonchain does not take out wallet moves. A reading only.'
             % (vq['since'][:4], bs['n'], bs['up'], bl['n'], bl['up'], SGv(bl['med']), bb['up'], SGv(bb['med']), len(vq.get('ex') or []), vq['since'][:4], (', the latest on %s' % vq['ex'][-1]['d']) if vq.get('ex') else ''))
        dvg = vq['chg60'] < 0 and vq['x60'] > 1; vsw = [e for e in vs if e['r365'] is not None]; swst = abs(min(e['worst'] for e in vsw)) if vsw else 0; sall = bs['up'] == bs['n']
        hz_ = ('價格 60 天跌了 %d%%，VDD 倍數反而升到 60 天前的 %.2f 倍：%s。' % (abs(vq['chg60']), vq['x60'], '嚴格版（2 倍以上）成立' if st == 2 else '放寬版（1.5 倍以上）成立，嚴格版要 2 倍' if st == 1 else '還不到 1.5 倍，不算底背離')) if dvg else \
              ('價格 60 天 %s，VDD 倍數 60 天前是 %s：沒有「價格跌、老幣動」的反向。' % (SGv(vq['chg60']), N2(vq['v60'])))
        he_ = ('Price fell %d%% in 60 days while the VDD Multiple rose to %.2f× its level then: %s.' % (abs(vq['chg60']), vq['x60'], 'the strict version (2× or more) is on' if st == 2 else 'the loose version (1.5× or more) is on; the strict one needs 2×' if st == 1 else 'under 1.5×, so not a divergence')) if dvg else \
              ('Price %s over 60 days, with the VDD Multiple at %s 60 days ago: no split of falling price and moving old coins.' % (SGv(vq['chg60']), N2(vq['v60'])))
        mv = '比過去一年平常多' if vq['v'] > 1.1 else '比過去一年平常少' if vq['v'] < .9 else '和過去一年平常差不多'; mve = 'more than usual' if vq['v'] > 1.1 else 'less than usual' if vq['v'] < .9 else 'about as usual'
        if st == 2: vsz, vse = '價格還在跌，放久的幣卻動得是兩個月前的 %.1f 倍：出現熊底才見過的強背離，但過去只有 %d 次。' % (dv, bs['n']), 'Price is still falling while old coins move %.1f× as much as two months ago: a strong divergence seen only at bear lows, though only %d times before.' % (dv, bs['n'])
        elif st == 1: vsz, vse = '價格兩個月跌了 %d%%，放久的幣反而動得更多：出現了較弱的底背離，但這種程度過去和隨便一天差不多，要到 2 倍的強背離才只在熊底出現過。' % abs(vq['chg60']), 'Price is down %d%% in two months while old coins move more: a weak bottom divergence, which has done no better than any day; only the strong 2× kind has shown up solely at bear lows.' % abs(vq['chg60'])
        elif vq['v'] > 2.9: vsz, vse = '放久的幣大量移動（VDD 倍數 %s，熱區）：過去多在牛市段出現，不能單獨當頂部訊號。' % N2(vq['v']), 'Old coins are moving heavily (VDD Multiple %s, hot): that has mostly come in bull phases and is not a top signal on its own.' % N2(vq['v'])
        else: vsz, vse = '放久的幣沒有異常移動，價格和它沒有反向：沒有底背離，這張現在不指方向。', 'Old coins are not moving unusually and price is not splitting from them: no bottom divergence, so the chart gives no direction now.'
        X['vddm']['say'] = own([
            ('有沒有底背離', 'Bottom divergence', '嚴格版成立' if st == 2 else '放寬版成立' if st == 1 else '沒有', 'Strict, on' if st == 2 else 'Loose, on' if st == 1 else 'None', 'up' if st == 2 else 'neu', hz_, he_),
            ('放久的幣動得多不多', 'How much old coins are moving', N2(vq['v']), N2(vq['v']), 'neu',
             '%s區：最近 30 天放久的幣動得%s；30 天前 %s、60 天前 %s。%s 年以來 %.0f%% 的日子比現在低。%s' % (ZN(vq['v'])[0], mv, N2(vq['v30']), N2(vq['v60']), vq['since'][:4], vq['pct'],
                 ('已扣掉 %s 的單日搬錢包（%.1f 億幣天，前後中位數的 %.0f 倍），沒扣是 %s。' % (YMD(rex['d']), rex['cdd'] / 100, rex['x'], N2(vq['raw']))) if rex else ''),
             '%s: over the last 30 days old coins moved %s; %s 30 days ago and %s 60 days ago. Since %s, %.0f%% of days were lower.%s' % (ZN(vq['v'])[1].capitalize(), mve, N2(vq['v30']), N2(vq['v60']), vq['since'][:4], vq['pct'],
                 (' The one-day wallet move on %s (%sM coin-days, %.0f× the median around it) is taken out; left in, it reads %s.' % (rex['d'], format(rex['cdd'], ','), rex['x'], N2(vq['raw']))) if rex else '')),
            ('過去的底背離之後', 'After past divergences', ('嚴格版 %d 次都較高' % bs['n']) if sall else '嚴格版 %d 次裡 %d 次較高' % (bs['n'], bs['up']), 'Strict: %d of %d higher' % (bs['up'], bs['n']), 'neu',
             '嚴格版 %d 次都在熊底附近（%s），一年後價格%s，但之間最多再跌 %d%%。放寬版滿一年的 %d 次，%d 次較高，和隨便一天的 %d%% 差不多%s。' % (len(vs), '、'.join(YM(e['d']) for e in vs), '都比當時高' if sall else '%d 次比當時高' % bs['up'], swst, bl['n'], bl['up'], bb['up'], ('；最近一次落空是 %s，一年後 %s' % (YM(lf['d']), SGv(lf['r365']))) if lf else ''),
             'The strict version\'s %d cases were all near bear lows (%s); a year later price was %s, but it fell as much as another %d%% in between. The loose version: %d with a full year, %d higher, about the same as any day (%d%%)%s.' % (len(vs), ', '.join(e['d'][:7] for e in vs), 'higher every time' if sall else 'higher %d times' % bs['up'], swst, bl['n'], bl['up'], bb['up'], ('; the latest miss was %s, %s a year on' % (lf['d'][:7], SGv(lf['r365']))) if lf else ''))],
            vsz, vse)
    # ── 和歷史比 ──
    cc = cy['cycle_cmp']; CCOL = ['k2', 'c3', 'c4', 'ac']; NC = len(cy['cycle_cmp']['cycles'])
    ccsh = cc['cycles'][-1]['at']['pct'] > max(x_['at']['pct'] for x_ in cc['cycles'][:-1]) + 10   # 這輪比前幾輪同一天淺 10 個百分點以上
    X['cyccmp'] = dict(k='cyccmp', zh='和前幾輪比：頂部之後', en='Versus past cycles: after the top', hz='現在離這一輪頂部多遠', he='Now, below this cycle\'s top', hs=dict(v=(cc['cycles'][-1]['rows'][-1][1] - 1) * 100, f='pct1'),
      xy=dict(xk='days', log=1, f='xpct', series=[dict(zh=yr(c['top']) + (' 這一輪' if c['now'] else ''), en=yr(c['top']) + (' (now)' if c['now'] else ''), col=CCOL[(i + 4 - NC) % 4], w=2.4 if c['now'] else 1.4, op=1 if c['now'] else .8, rows=c['rows']) for i, c in enumerate(cc['cycles'])], ref=dict(v=1, col='k2', zh='頂部收盤', en='Top close'), vl=[dict(x=cc['day_now'], col='k2', zh='今天', en='Today')]),
      dz='這是什麼：把每一輪牛市的頂部對齊在同一天（第 0 天），看頂部之後每天的收盤比頂部低多少，這樣就能拿這一輪和前幾輪「同一個時間點」比。前幾輪頂部後都跌掉四分之三以上、大約一年後見底，再花兩三年回到頂部價，常聽到的「四年週期時間表」就是從這裡來的。'
         '怎麼看這張圖：每條線是一輪，粗的橘線是這一輪，現在是頂部後第 %d 天（「今天」那條直線）；橫軸是頂部後第幾天，縱軸是比頂部低多少（−50%% 是跌掉一半），「頂部收盤」那條橫線就是頂部的價格。'
         '要保留的地方：只有三輪可以比%s，前幾輪的時間表不能直接套。' % (cc['day_now'], '，而且這輪跌得淺得多、形狀不像' if ccsh else ''),
      de='What it is: every bull-market top is lined up on the same day (day 0), showing how far each later close sat below that top, so this cycle can be compared with past ones at the same point in time. Past cycles lost three quarters or more after the top, bottomed about a year later and took another two or three years to get back; that is where the familiar "four-year cycle timetable" comes from. '
         'How to read it: each line is one cycle; the thick orange line is this one, now %d days past its top (the "Today" line). The x-axis is days since the top, the y-axis how far below the top (−50%% means half gone), and the "Top close" line is the top price itself. '
         'Caveats: there are only three cycles to compare%s, so their timetable does not simply carry over.' % (cc['day_now'], ', and this one has fallen much less and looks different' if ccsh else ''))
    mh = cy.get('mvrv_halv')   # 2026-12-04 使用者看了 Murphy 的「減半後 MVRV 重疊曲線（三線合一）」後說「做，加成新卡」（pipeline/mvrv_halv.py）
    if mh:
        from say_data import own
        HCOL = ['k2', 'c3', 'c4']; pv = [c_ for c_ in mh['cycles'] if not c_['now']][-3:]; cu = next(c_ for c_ in mh['cycles'] if c_['now']); dN = mh['day_now']; rp = mh['rp']
        n2 = lambda v: '%.2f' % v; kU = lambda v: '$%.1fK' % (v * rp / 1000); ymz = lambda s_: s_[:7].replace('-', '/'); p0 = lambda v: ('%+.0f%%' % v).replace('-', '−')
        lows = [c_['low'] for c_ in pv]; ldays = [l_['day'] for l_ in lows]; lv = [l_['v'] for l_ in lows]; ats = [c_['at'] for c_ in pv if c_['at'] is not None]; aft = [c_['after'] for c_ in pv if c_['after']]
        late = dN > max(ldays); deep = mh['mvrv'] <= max(lv); bl = [c_['below'] for c_ in pv]; nup = sum(1 for a_ in aft if a_['r365'] > 0)
        X['mvrvh'] = dict(k='mvrvh', zh='減半後的 MVRV：四輪對齊', en='MVRV Since Each Halving', hz='這一輪減半後第 %d 天的 MVRV' % dN, he='This cycle\'s MVRV on day %d after the halving' % dN, hs=dict(v=mh['mvrv'], f='n2'), src='CoinMetrics · {d}',
          xy=dict(xk='days', log=1, f='n2', z0=['減半', 'Halving', 'halving'],
                  series=[dict(zh='%s 減半' % yr(c_['halving']), en='%s halving' % yr(c_['halving']), col=HCOL[i_], w=1.4, op=.8, rows=c_['rows']) for i_, c_ in enumerate(pv)] +
                         [dict(zh='%s 減半 這一輪' % yr(cu['halving']), en='%s halving (now)' % yr(cu['halving']), col='ac', w=2.4, op=1, rows=cu['rows'])],
                  ref=dict(v=1, col='k2', zh='MVRV 1（平均成本）', en='MVRV 1 (average cost)'),
                  vl=[dict(x=dN, col='k2', zh='今天 第 %d 天' % dN, en='Today, day %d' % dN)],
                  marks=[dict(x=c_['low']['day'], y=c_['low']['v'], col=HCOL[i_]) for i_, c_ in enumerate(pv)],
                  leg=[[HCOL[i_], '%s 減半那一輪・最低 %s' % (yr(c_['halving']), n2(c_['low']['v'])), 'The %s halving cycle, low %s' % (yr(c_['halving']), n2(c_['low']['v'])), 'line'] for i_, c_ in enumerate(pv)] + [['ac', '這一輪（%s 減半）' % yr(cu['halving']), 'This cycle (%s halving)' % yr(cu['halving']), 'line'], ['k2', '圓圈：那一輪 MVRV 最低的一天', 'Circles: each cycle\'s lowest MVRV', 'ring']]),
          dz='這是什麼：MVRV＝市值 ÷ 已實現市值，也就是價格是全體持有者平均成本的幾倍；1 代表價格剛好等於平均成本，低於 1 代表平均來說大家都在賠。這張把每一輪的減半日對齊在同一天（第 0 天），看減半後每天的 MVRV，就能拿這一輪和前幾輪「減半後同一天」比。'
             '怎麼看這張圖：每條線是一輪，粗的橘線是這一輪，現在是減半後第 %d 天（「今天」那條直線）；縱軸是 MVRV（對數刻度），虛線是 1；圓圈是前幾輪 MVRV 最低的那一天，最低值寫在圖例裡。'
             '要保留的地方：只有三輪可以比，每一輪的節奏不一樣，時間表不能直接套；把 MVRV 換算成價格時用的是今天的已實現價格（$%s），價格跌的時候已實現價格也會慢慢往下，換算只是量級。只作讀值。' % (dN, format(rp, ',')),
          de='What it is: MVRV = market cap ÷ realized cap, i.e. how many times the average holder\'s cost price is; 1 means price equals the average cost, below 1 means holders are underwater on average. This chart lines each cycle up on its halving day (day 0) and plots MVRV for every day after, so this cycle can be compared with past ones on the same day after the halving. '
             'How to read it: each line is one cycle; the thick orange line is this one, now on day %d after the halving (the "Today" line). The y-axis is MVRV on a log scale, with the dashed line at 1; circles mark the day each past cycle hit its lowest MVRV, with the value in the legend. '
             'Caveats: there are only three past cycles and each ran at its own pace, so the timetable does not simply carry over. Converting MVRV to a price uses today\'s realized price ($%s); realized price also drifts down when price falls, so the conversion is a rough scale only. A reading only.' % (dN, format(rp, ',')))
        if late and not deep:
            mz = '減半後第 %d 天：前三輪到這一天都已經見底（MVRV 最低在第 %d–%d 天），這一輪的 MVRV 才剛跌到 %s，還沒跌到前幾輪底部的 %s–%s。按時間算這輪晚了，按估值還沒到前幾輪的底。' % (dN, min(ldays), max(ldays), n2(mh['mvrv']), n2(min(lv)), n2(max(lv)))
            me = 'Day %d after the halving: all three past cycles had bottomed by now (lowest MVRV on days %d–%d), while this cycle has only just fallen to %s, above the %s–%s of past bottoms. By the calendar it is late; by valuation it has not reached past bottoms.' % (dN, min(ldays), max(ldays), n2(mh['mvrv']), n2(min(lv)), n2(max(lv)))
        elif deep:
            mz = '減半後第 %d 天，MVRV %s，已經跌進前幾輪底部的水準（%s–%s）；前幾輪的底在第 %d–%d 天。' % (dN, n2(mh['mvrv']), n2(min(lv)), n2(max(lv)), min(ldays), max(ldays))
            me = 'Day %d after the halving, MVRV %s: down in the range of past bottoms (%s–%s), which came on days %d–%d.' % (dN, n2(mh['mvrv']), n2(min(lv)), n2(max(lv)), min(ldays), max(ldays))
        else:
            mz = '減半後第 %d 天，MVRV %s；前幾輪的底在第 %d–%d 天、MVRV %s–%s，這一輪還沒走到那個時間點。' % (dN, n2(mh['mvrv']), min(ldays), max(ldays), n2(min(lv)), n2(max(lv)))
            me = 'Day %d after the halving, MVRV %s; past bottoms came on days %d–%d at MVRV %s–%s, and this cycle has not reached that point yet.' % (dN, n2(mh['mvrv']), min(ldays), max(ldays), n2(min(lv)), n2(max(lv)))
        # 2026-12-21 這一輪到目前的最低值也寫出來（使用者問「哪個圖有這輪最低只到 0.83」：資料裡有、卡上沒寫）
        cl_ = cu.get('low') or {}; clz = cle = ''
        if cl_.get('v') and cl_['v'] < 1 and cl_.get('date'):
            clz = '這一輪到目前最低是 %d/%d 的 %s%s。' % (int(cl_['date'][5:7]), int(cl_['date'][8:10]), n2(cl_['v']), ('，比前幾輪底部裡最高的 %s 還高' % n2(max(lv))) if cl_['v'] > max(lv) else '')
            cle = ' The low so far this cycle is %s on %s%s.' % (n2(cl_['v']), cl_['date'], (', above the %s of the highest past low' % n2(max(lv))) if cl_['v'] > max(lv) else '')
        X['mvrvh']['say'] = own([
            ('這一輪', 'This cycle', n2(mh['mvrv']), n2(mh['mvrv']), 'neu',
             '減半後第 %d 天（第 %.0f 個月），價格是全體平均成本的 %s 倍；%s。%s' % (dN, mh['month_now'], n2(mh['mvrv']), '在 1 以下已經 %d 天' % cu['below'] if cu['below'] else '還沒在 1 以下待過', clz),
             'Day %d after the halving (month %.0f); price is %s× the average cost; %s.%s' % (dN, mh['month_now'], n2(mh['mvrv']), '%d days below 1 so far' % cu['below'] if cu['below'] else 'it has not spent a day below 1 yet', cle)),
            ('前幾輪的最低', 'Past cycle lows', '%s–%s' % (n2(min(lv)), n2(max(lv))), '%s–%s' % (n2(min(lv)), n2(max(lv))), 'warn' if not deep else 'neu',
             '%s。前幾輪在 1 以下待了 %d–%d 天。用今天的已實現價格換算是 %s–%s。' % ('、'.join('%s 在第 %d 天 %s' % (ymz(l_['date']), l_['day'], n2(l_['v'])) for l_ in lows), min(bl), max(bl), kU(min(lv)), kU(max(lv))),
             '%s. Past cycles spent %d–%d days below 1. At today\'s realized price that is %s–%s.' % ('; '.join('%s on day %d at %s' % (l_['date'][:7], l_['day'], n2(l_['v'])) for l_ in lows), min(bl), max(bl), kU(min(lv)), kU(max(lv)))),
            ('前幾輪同一天', 'Past cycles on this day', '%s–%s' % (n2(min(ats)), n2(max(ats))), '%s–%s' % (n2(min(ats)), n2(max(ats))), 'neu',
             '換算是 %s–%s%s。從這一天起一年後 %d 輪裡 %d 輪較高（%s 到 %s），之間最深再跌 %s（%s）%s' % (kU(min(ats)), kU(max(ats)), '，但這是前幾輪見底之後、已經在回升時的值，不是它們的底' if late else '', len(aft), nup, p0(min(a_['r365'] for a_ in aft)), p0(max(a_['r365'] for a_ in aft)), p0(min(a_['worst'] for a_ in aft)), ymz(min(aft, key=lambda a_: a_['worst'])['worst_date']), '；那時它們都已經見底，這一輪還沒有，不能直接套。' if late else '。'),
             'That converts to %s–%s%s. A year on, %d of %d were higher (%s to %s), with the deepest further fall %s (%s)%s' % (kU(min(ats)), kU(max(ats)), ', but these are values from after past bottoms, already on the way back up, not the bottoms themselves' if late else '', nup, len(aft), p0(min(a_['r365'] for a_ in aft)), p0(max(a_['r365'] for a_ in aft)), p0(min(a_['worst'] for a_ in aft)), min(aft, key=lambda a_: a_['worst'])['worst_date'][:7], '; those cycles had already bottomed and this one has not, so it does not carry over.' if late else '.'))],
            mz, me)
    mb = cy.get('mvrvb')   # 2026-12-08 使用者看了 wander 的「MVRV 估值帶 −1 SD 只待 2 天」後說「做」（pipeline/mvrv_bands.py，CheckOnChain MVRV Pricing Bands）
    if mb and len(mb.get('rows') or []) > 200:
        from say_data import own; import datetime as dt
        bd = mb['band']; m1 = bd['-1.0sd']; m05 = bd['-0.5sd']; rp_ = bd['Realised Price']; px_ = mb['px']; mv1 = mb['mband']['MVRV -1.0sd']
        U0 = lambda v: '$' + format(int(round(v)), ','); ymz = lambda s_: s_[:7].replace('-', '/'); mdz = lambda s_: '%d/%d' % (int(s_[5:7]), int(s_[8:10])); mde_ = lambda s_: '%s %d' % (['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][int(s_[5:7]) - 1], int(s_[8:10]))
        p0 = lambda v: ('%+.0f%%' % v).replace('-', '−'); a0 = lambda v: '%d%%' % abs(round(v))
        EP = [e for e in mb['eps'] if e['full']]; op = mb.get('open')
        r1 = [e['r365'] for e in EP]; dds = [e['dd'] for e in EP]; r1m = sorted(r1)[len(r1) // 2] if r1 else None
        # 2026-12-11 長文指出「5 段裡 4 段站回後又跌回」把貼線晃也算進去：改成分開「貼線晃」和「真正彈開」（第一次站回後最高離線 ≥ BOUNCE%），比較條件用最高離線
        BT = mb.get('bounce', 5); bo = lambda e: e.get('bounce') or {}
        HB = bool(EP) and all(e.get('bounce') for e in EP) and bool(op is None or op.get('bounce'))   # 舊的 latest.json（12/11 以前）沒有 bounce：先只寫離線多少，不比站回後的歷史
        BB = [e for e in EP if (bo(e).get('max') or 0) >= BT]; WB = [e for e in EP if e not in BB] if HB else []; nbb = sum(1 for e in BB if bo(e).get('back'))
        bdays = [bo(e)['days'] for e in BB if bo(e).get('back')]
        p1 = lambda v: ('%+.1f%%' % v).replace('-', '−'); pH = lambda v: ('%+d%%' % int(v + 0.5 if v >= 0 else v - 0.5)).replace('-', '−'); worst = min(EP, key=lambda e: e['r365']) if EP else None
        def fell(e):   # 跌回落在下一段（不在本段裡）：補一句跌回後再低多少
            b_ = bo(e)['back']
            return '（%s 跌回，價格比第一次跌破時再低 %s）' % (ymz(b_), a0(e['dd'])) if b_ and b_ > e['end'] and e['dd'] <= -5 else ''
        def felle(e):
            b_ = bo(e)['back']
            return ' (back below in %s, price %s under the first break)' % (b_[:7], a0(e['dd'])) if b_ and b_ > e['end'] and e['dd'] <= -5 else ''
        dz_ = lambda n: '隔天' if n == 1 else '%d 天後' % n; de_ = lambda n: 'the next day' if n == 1 else '%d days later' % n
        bz = '；'.join(('%s 站回後最高離線 %s，%s跌回%s' if k == 0 else '%s %s，%s%s') % (ymz(e['start']), pH(bo(e)['max']), dz_(bo(e)['days']), fell(e)) for k, e in enumerate(BB) if bo(e).get('back'))
        be = '; '.join('%s peaked %s above, back below %s%s' % (e['start'][:7], pH(bo(e)['max']), de_(bo(e)['days']), felle(e)) for e in BB if bo(e).get('back'))
        wz = '%s 站回只離線 %s，%s掉回，只算貼線晃' % (' 和 '.join(ymz(e['start']) for e in WB), '、'.join(p1(bo(e)['max']) for e in WB), '隔天就' if all(bo(e).get('days') == 1 for e in WB) else '很快') if WB else ''
        we = '%s recovered by only %s and slipped back %s, mere wobbles around the line' % (' and '.join(e['start'][:7] for e in WB), ' and '.join(p1(bo(e)['max']) for e in WB), 'the next day' if all(bo(e).get('days') == 1 for e in WB) else 'soon after') if WB else ''
        yz = ('%d 段跌破一年後都比當時高，中位數 %s' % (len(EP), p0(r1m)) if all(x > 0 for x in r1) else '%d 段裡 %d 段跌破一年後比當時高，中位數 %s' % (len(EP), sum(x > 0 for x in r1), p0(r1m))) if EP else ''
        ye = ('all %d stretches were higher a year after the first break, median %s' % (len(EP), p0(r1m)) if all(x > 0 for x in r1) else '%d of %d stretches were higher a year after the first break, median %s' % (sum(x > 0 for x in r1), len(EP), p0(r1m))) if EP else ''
        bbz = ('真的彈開（離線 %d%% 以上）的 %d 次%s' % (BT, len(BB), '最後都又跌回線下' if nbb == len(BB) else '有 %d 次又跌回線下' % nbb) + ('，間隔 %d 到 %d 天' % (min(bdays), max(bdays)) if len(bdays) > 1 else '')) if BB else ''
        bbe = ('the %d that truly bounced (%d%%+ above) %s' % (len(BB), BT, 'all fell back below' if nbb == len(BB) else '%d fell back below' % nbb) + (', %d to %d days later' % (min(bdays), max(bdays)) if len(bdays) > 1 else '')) if BB else ''
        BCOL = ['c4', 'c3', 'k2', 'c5', 'dn', 'dn']
        BN = [('−1 SD', '−1 SD'), ('−0.5 SD', '−0.5 SD'), ('平均', 'Mean'), ('+0.5 SD', '+0.5 SD'), ('+1 SD', '+1 SD'), ('+2 SD', '+2 SD')]
        bser = lambda c0, f_=None: [ser(c0 + i_, zh=BN[i_][0], en=BN[i_][1], col=BCOL[i_], w=1.9 if i_ == 0 else 1.1, noext=1, **(dict(dash='4 3') if i_ == 5 else {}), **(dict(f=f_) if f_ else {})) for i_ in range(6)]
        emk = lambda vk: [dict(d=dn(e['start']), v=vk(e), col='c4', up=0, zh='%s 待 %d 天' % (ymz(e['start']), e['days']), en='%s, %d day%s' % (e['start'][:7], e['days'], '' if e['days'] == 1 else 's')) for e in mb['eps'] if e['start'] >= '2014-01-01' and e['full']]
        pxs = {r[0]: r for r in mb['rows']}; mxs = {r[0]: r for r in mb['mrows']}
        near = lambda R_, d_: min(R_, key=lambda r: abs(r[0] - d_))
        X['mvrvb'] = dict(k='mvrvb', zh='MVRV 估值帶', en='MVRV Pricing Bands', hz='−1 SD 價位', he='−1 SD price', one=1, f='usd0', hero=1, rows=mb['rows'],
          src='CheckOnChain · ' + mdz(mb['date']), srce='CheckOnChain · ' + mde_(mb['date']),
          ser=[ser(1, zh='BTC 價格', en='BTC price', col='ink', w=1.5)] + bser(2) + [ser(8, zh='已實現價格', en='Realized price', col='k2', w=1, dash='2 3', noext=1)],
          marks=emk(lambda e: near(mb['rows'], dn(e['start']))[1]),
          modes=[dict(mz='價格', me='Price'),
                 dict(mz='MVRV 比值', me='MVRV ratio', one=0, hero=0, p=1, f='n2', log=1, hz='MVRV', he='MVRV', rows=mb['mrows'],
                      ser=[ser(2, zh='MVRV', en='MVRV', col='ink', w=1.6)] + bser(3), marks=emk(lambda e: near(mb['mrows'], dn(e['start']))[2]))],
          dz='這是什麼：已實現價格是全體持有者的平均成本，MVRV＝價格 ÷ 已實現價格。這張把 MVRV 從 2010 年以來的平均和標準差換回價格：「平均」那條是 MVRV 在歷史平均時的價格，往下 0.5 個、1 個標準差就是 −0.5 SD、−1 SD 兩條，往上同理。平均和標準差只用到當天為止的歷史，逐日累積；早年 MVRV 很高，所以這幾條線一路往已實現價格靠近，現在的 −1 SD 是 MVRV %.2f，比平均成本低 %d%%。'
             '怎麼看這張圖：粗的青線是 −1 SD，收盤跌到它下面是這套算法最便宜的一區；圓圈是 2014 年以來每一段跌破，標的是那一段一共待了幾天（60 天內再跌破算同一段）。「MVRV 比值」是同一組線換成倍數來看。'
             '要保留的地方：數字直接用 CheckOnChain 的 MVRV Pricing Bands，和外面引用的一致；2012 年以來跌破只有 %d 段，2012 年那次的 −1 SD 在 MVRV 1 以上，跟現在不是同一個水準。只作讀值。' % (mv1, round((1 - mv1) * 100), len(EP)),
          de='What it is: realized price is the average cost of all holders, and MVRV = price ÷ realized price. This chart turns MVRV\'s average and standard deviation since 2010 back into prices: "Mean" is the price at which MVRV would sit at its historical average, and the −0.5 SD and −1 SD lines are half and one standard deviation below it, with the upper bands likewise. The average and deviation use only the history up to each day, so they accumulate; early MVRV readings were very high, so the lines have drifted toward realized price, and −1 SD is now MVRV %.2f, %d%% below the average cost. '
             'How to read it: the thick teal line is −1 SD, and a close below it is the cheapest zone in this scheme; circles mark each stretch below it since 2014, labelled with the total days spent there (a new break within 60 days counts as the same stretch). "MVRV ratio" shows the same lines as multiples. '
             'Caveats: the numbers come straight from CheckOnChain\'s MVRV Pricing Bands, so they match what others quote; there have been only %d stretches below since 2012, and in 2012 −1 SD sat above MVRV 1, a different level from today. A reading only.' % (mv1, round((1 - mv1) * 100), len(EP)))
        if mb['below']:
            mz = '收盤在 −1 SD（%s）下面 %s%s：這套算法最便宜的一區。過去 %d 段跌破，一年後都比當時高，但第一次跌破後一年內還再跌過最多 %s。' % (U0(m1), a0(mb['gap1']), '，這一段第 %d 天' % op['days'] if op else '', len(EP), a0(min(dds)))
            me = 'The close is %s below −1 SD (%s)%s, the cheapest zone in this scheme. After each of the past %d stretches price was higher a year later, but after the first break it still fell as much as another %s within a year.' % (a0(mb['gap1']), U0(m1), ', day %d of this stretch' % op['days'] if op else '', len(EP), a0(min(dds)))
        elif op and mb.get('since_out') is not None and not HB:
            mz = '收盤 %s 站回 −1 SD（%s），之前在下面待了 %d 天，現在離線 %s。過去 %s。' % (mdz(op['first_out']), U0(m1), op['days'], p1(mb['gap1']), yz)
            me = 'The close got back above −1 SD (%s) on %s after %d days below, now %s above. In the past, %s.' % (U0(m1), mde_(op['first_out']), op['days'], p1(mb['gap1']), ye)
        elif op and mb.get('since_out') is not None:
            cb = bo(op); cm = cb.get('max') or mb['gap1']
            now_z = '現在離線 %s' % p1(mb['gap1']) + ('（%s 最高 %s）' % (mdz(cb['max_d']), p1(cm)) if cm - mb['gap1'] >= 0.5 else '')
            now_e = 'now %s above' % p1(mb['gap1']) + (' (peak %s on %s)' % (p1(cm), mde_(cb['max_d'])) if cm - mb['gap1'] >= 0.5 else '')
            if cm >= BT:
                mz = '收盤 %s 站回 −1 SD（%s），之前在下面待了 %d 天，%s。過去 %d 段跌破，%s；但 %s。' % (mdz(op['first_out']), U0(m1), op['days'], now_z, len(EP), bbz, yz)
                me = 'The close got back above −1 SD (%s) on %s after %d days below, %s. Of the past %d stretches, %s; yet %s.' % (U0(m1), mde_(op['first_out']), op['days'], now_e, len(EP), bbe, ye)
            else:
                mz = '收盤 %s 站回 −1 SD（%s），之前在下面待了 %d 天，%s，還貼著線。過去 %s；%s。%s。' % (mdz(op['first_out']), U0(m1), op['days'], now_z, wz or '沒有只貼線的例子', bbz, yz)
                me = 'The close got back above −1 SD (%s) on %s after %d days below, %s, still hugging the line. In the past, %s; %s. %s.' % (U0(m1), mde_(op['first_out']), op['days'], now_e, we or 'no recovery stayed this close', bbe, ye[:1].upper() + ye[1:])
        else:
            mz = '收盤在 −1 SD（%s）上方 %s%s。' % (U0(m1), '%.1f%%' % mb['gap1'], '，還在 −0.5 SD（%s）下面，屬於偏低估的區間' % U0(m05) if mb.get('pxo', px_) < m05 else '')
            me = 'The close is %.1f%% above −1 SD (%s)%s.' % (mb['gap1'], U0(m1), ', still below −0.5 SD (%s), in the undervalued range' % U0(m05) if mb.get('pxo', px_) < m05 else '')
        z1, z5, za = mb['zone']['m1'], mb['zone']['m05'], mb['zone']['any']
        X['mvrvb']['say'] = own([
            ('−1 SD 價位', '−1 SD price', U0(m1), U0(m1), 'warn' if mb['below'] or mb['gap1'] < 5 else 'neu',
             ('收盤在 −1 SD %s %s（用 CheckOnChain 的價格算，和過去各段同口徑）。' % ('下面' if mb['below'] else '上方', '%.1f%%' % abs(mb['gap1']))) + '−1 SD 對應 MVRV %.2f，比全體平均成本 %s 低 %d%%。' % (mv1, U0(rp_), round((1 - mv1) * 100))
             + ('這一輪 %s–%s 收在它下面 %d 天%s。' % (mdz(op['start']), mdz(op['end']), op['days'], '，%s 站回' % mdz(op['first_out']) if op.get('first_out') and not mb['below'] else '') if op else ''),
             ('The close is %.1f%% %s −1 SD (on CheckOnChain\'s price, as for past stretches). ' % (abs(mb['gap1']), 'below' if mb['below'] else 'above')) + '−1 SD is MVRV %.2f, %d%% below the average cost of all holders (%s). ' % (mv1, round((1 - mv1) * 100), U0(rp_))
             + ('This cycle closed below it for %d days, %s–%s%s.' % (op['days'], mde_(op['start']), mde_(op['end']), ', back above on %s' % mde_(op['first_out']) if op.get('first_out') and not mb['below'] else '') if op else '')),
            ('跌破之後一年', 'A year after a break', '%d / %d 段漲' % (sum(x > 0 for x in r1), len(r1)), 'Up in %d of %d' % (sum(x > 0 for x in r1), len(r1)), 'neu',
             '2012 年以來跌破 −1 SD 有 %d 段（%s），一年後%s比第一次跌破時高，中位數 %s（最弱 %s 也 %s）；但第一次跌破之後一年內還再跌過 %s 到 %s。收在 −1 SD 和 −0.5 SD 之間的日子，一年後 %d%% 比當時高；任一天是 %d%%。' % (len(EP), '、'.join(ymz(e['start']) for e in EP), '都' if all(x > 0 for x in r1) else '多半', p0(r1m), ymz(worst['start']), p0(worst['r365']), a0(max(dds)), a0(min(dds)), z5['up'], za['up']),
             '%d stretches below −1 SD since 2012 (%s); a year after the first break price was %s higher, median %s (weakest %s, %s), though it first fell another %s to %s within that year. On days between −1 SD and −0.5 SD, %d%% were higher a year later, against %d%% for any day.' % (len(EP), ', '.join(e['start'][:7] for e in EP), 'always' if all(x > 0 for x in r1) else 'mostly', p0(r1m), worst['start'][:7], p0(worst['r365']), a0(max(dds)), a0(min(dds)), z5['up'], za['up'])),
            ('站回之後', 'After getting back above', '彈開 %d 次，%d 次跌回' % (len(BB), nbb), '%d bounced, %d fell back' % (len(BB), nbb), 'neu',
             '；'.join(x for x in (bz, wz) if x) + ('。這次站回後%s。' % ('最高離線 %s、現在 %s' % (p1(bo(op)['max']), p1(mb['gap1'])) if (bo(op).get('max') or mb['gap1']) - mb['gap1'] >= 0.5 else '目前離線 %s' % p1(mb['gap1'])) if op and mb.get('since_out') is not None else '。')
             + ('彈開之後早晚都跌回過，間隔從幾天到幾個月，時間抓不準；' if BB and nbb == len(BB) else '') + '跌回也不代表一年後比較差，%s。' % yz,
             '; '.join(x for x in (be, we) if x) + ('. This time %s. ' % ('the peak so far is %s and the close is now %s' % (p1(bo(op)['max']), p1(mb['gap1'])) if (bo(op).get('max') or mb['gap1']) - mb['gap1'] >= 0.5 else 'the close is %s above so far' % p1(mb['gap1'])) if op and mb.get('since_out') is not None else '. ')
             + ('Every bounce has fallen back sooner or later, anywhere from days to months, so the timing is unreliable; ' if BB and nbb == len(BB) else '') + 'falling back did not mean a weaker year: %s.' % ye)][:3 if HB else 2],
            mz, me)
    ddv = o.get('dd')   # 2026-11-13 離高點的回撤（oc_extra.dd_viz）：兩個視角，週期的頂底沿用全站同一套
    if ddv:
        dc, da = ddv['cyc'], ddv['ath']; ps = dc['past']; ymz = lambda s_: s_[:7].replace('-', '/'); sl = lambda s_: s_.replace('-', '/'); mn = lambda v: ('%.0f%%' % v).replace('-', '−'); mn1 = lambda v: ('%.1f%%' % v).replace('-', '−')
        DST = [['在高點', 'At the high'], ['在高點下方', 'Below the high']]
        dmk = [dict(d=dn(x['d']), v=x['v'], col='dn', up=0, zh='%s %s' % (ymz(x['d']), mn(x['v'])), en='%s %s' % (x['d'][:7], mn(x['v']))) for x in ps['deep']]
        amk = [dict(d=dn(x['d']), v=x['v'], col='dn' if x['d'] == dc['bottom'] else 'c3', up=0, zh='%s %s %s' % (yr(x['d']), '目前最低' if lopen(x['d']) else '底', mn(x['v'])), en='%s %s %s' % (yr(x['d']), 'low so far' if lopen(x['d']) else 'low', mn(x['v']))) for x in da['bottoms']]
        X['dd'] = dict(k='dd', zh='離高點的回撤', en='Drawdown from the high',
          modes=[dict(mz='從這輪低點起算', me="From this cycle's low", hz='比這輪的高點低多少', he="Below this cycle's high", f='pct1', rows=[[r[0], r[1], r[2]] for r in ddv['rows']], p=2, npc=1,
                      ser=[ser(1, zh='離這一輪高點', en="From the cycle's high", t='sign', base=0, st=DST, w=1.5)], refs=[dict(v=ps['med'], col='k2')],
                      marks=dmk, leg=[['k2', '前四輪的中位數 %s' % mn1(ps['med']), 'Median of the past four, %s' % mn1(ps['med']), 'dash'], ['dn', '每一輪最深的一次', 'Deepest pullback of each cycle', 'ring']]),
                 dict(mz='和歷史高點比', me='Against the all-time high', hz='比歷史高點低多少', he='Below the all-time high', f='pct1', rng=0, rows=[[r[0], r[3], r[2]] for r in ddv['rows']], p=2, npc=1,
                      ser=[ser(1, zh='離歷史高點', en='From the all-time high', t='split', base=0, st=DST, w=1.5)], refs=[dict(v=0, col='k2', solid=1)],
                      marks=amk, leg=[['c3', '週期底部', 'Cycle bottoms', 'ring'], ['dn', '這一輪目前的低點', "This cycle's low so far", 'ring']])],
          dz='這是什麼：收盤比之前的最高收盤低多少，叫回撤。「從這輪低點起算」把這一輪到目前的最低收盤（%s）當成起點，和之後的最高收盤比，用來看上升段裡的回檔有多深；「和歷史高點比」直接和歷史最高收盤比。'
             '怎麼看這張圖：線越往下，離高點越遠，0%% 就是剛好在高點。「從這輪低點起算」只畫每一輪從底部漲到頂部的那一段，灰色虛線是前四輪上升段的中位數，紅圈是每一輪最深的一次回檔；「和歷史高點比」的圓圈是每一輪的底部，紅圈是這一輪目前的低點。'
             '要保留的地方：這一輪的最低收盤會跟著新低移動，下一輪頂部出現之前都不算確定的底，收出新低時第一個看法整段重算；這張只說明跌得多深，不說接下來往哪走。' % ymz(dc['bottom']),
          de='What it is: how far the close sits below the highest close before it, known as a drawdown. "From this cycle\'s low" starts at this cycle\'s lowest close so far (%s) and measures against the highest close since, to show how deep pullbacks get within an upswing; "Against the all-time high" measures against the highest close on record. '
             'How to read it: the lower the line, the further below the high; 0%% means right at the high. "From this cycle\'s low" draws only each cycle\'s climb from bottom to top; the grey dashed line is the median of the past four upswings and red circles mark each cycle\'s deepest pullback. In "Against the all-time high", circles mark each cycle bottom and the red one is this cycle\'s low so far. '
             'Caveats: this cycle\'s lowest close moves with every new low and is not a settled bottom until the next top; a new low redraws the first view. The chart says how deep the fall is, not where price goes next.' % dc['bottom'][:7])
        if clo and clo['fresh']:   # 2026-12-07 回覆 session 轉來：12/05 收出新低，「從這輪低點起算」變成 0.0%，大數字和分享圖會讓人以為沒跌；剛創新低時先看「和歷史高點比」
            X['dd']['modes'].reverse()
        from say_data import own   # 2026-11-15 新版自己的圖，直接寫讀值；2026-11-25 改寫（WRITING.md）
        dpx = L['price']['bar']['c']; dgap = (dpx / dc['bottom_px'] - 1) * 100; dlo = [abs(x['v']) for x in ps['deep']]; dwr = all(x['v'] > dc['value'] for x in ps['deep']); dhv = dc['value'] <= ps['p25']
        fr = bool(clo) and clo['fresh']   # 2026-12-03 剛創新低（30 天內）：新低之後還沒有上升段，不和前幾輪的上升段比
        if fr:
            bk = clo.get('broken'); fd = '最新收盤' if clo['days'] == 0 else '%d 天前' % clo['days']; fde = 'latest close' if clo['days'] == 0 else '%d days ago' % clo['days']
            bz = ('，跌破了 %s 的 $%s' % (sl(bk[0]), format(bk[1], ',')) + ('（%s 第一次收盤跌破）' % sl(bk[2]) if bk[2] != clo['date'] else '')) if bk else ''
            be = (', breaking the $%s low of %s' % (format(bk[1], ','), bk[0]) + (' (first close below on %s)' % bk[2] if bk[2] != clo['date'] else '')) if bk else ''
            it1 = ('這一輪剛創新低', 'A fresh cycle low', fd, fde, 'warn',
                   '這一輪到目前的最低收盤是 %s 的 $%s%s。新低之後還不到 30 天，沒有像樣的上升段，先不和前幾輪的上升段比；下一輪頂部出現之前，這個最低都不算確定的底。' % (sl(clo['date']), format(clo['price'], ','), bz),
                   "This cycle's lowest close so far is $%s on %s%s. Less than 30 days have passed since, so there is no real upswing to compare with past ones yet; until the next top, this low is not a settled bottom." % (format(clo['price'], ','), clo['date'], be))
            sz_ = '離歷史高點 %s：這一輪 %s 收出新低 $%s%s，從新低起算的回撤要重算，還沒有反彈段可以比。' % (mn1(da['value']), sl(clo['date']), format(clo['price'], ','), bz)
            se_ = '%s below the all-time high: a new cycle-low close of $%s on %s%s, so drawdowns restart from the new low, with no bounce to compare yet.' % (mn1(abs(da['value'])), format(clo['price'], ','), clo['date'], be)
        ita = ('離歷史高點', 'From the all-time high', mn1(da['value']), mn1(da['value']), 'neu',
             '收盤比 %s 的歷史最高收盤 $%s 低這麼多，已經 %d 天沒有回到那裡。' % (sl(da['high']), format(da['high_px'], ','), da['days']),
             'The close is this far below the record close of $%s on %s, and has not been back for %d days.' % (format(da['high_px'], ','), da['high'], da['days']))
        X['dd']['say'] = own(([ita] if fr else []) + [
            it1 if fr else ('比這輪的高點低多少', "Below this cycle's high", mn1(dc['value']), mn1(dc['value']), 'warn' if dhv else 'neu',
             '這一輪從 %s 的低點起算，最高收盤是 %s 的 $%s。前四輪從底部漲到頂部的那幾年裡，只有 %d%% 的日子回檔比現在深。' % (sl(dc['bottom']), sl(dc['high']), format(dc['high_px'], ','), ps['deeper']),
             "Counting from this cycle's low on %s, the highest close was $%s on %s. In the climbs from bottom to top of the past four cycles, only %d%% of days saw a deeper pullback than now." % (dc['bottom'], format(dc['high_px'], ','), dc['high'], ps['deeper'])),
            ('上升段裡一般的回檔', 'A typical pullback in an upswing', mn1(ps['med']), mn1(ps['med']), 'neu',
             '前四輪上升段裡，一半的日子回檔比這個淺，四分之三在 %s 以內；每一輪最深的一次落在 %s 到 %s。%s' % (mn1(abs(ps['p25'])), mn(min(dlo)), mn(max(dlo)), '現在比每一輪最深的都深。' if dwr else ''),
             'In the past four upswings, half of all days had a shallower pullback than this and three quarters stayed within %s; each cycle\'s deepest fell %s to %s.%s' % (mn1(abs(ps['p25'])), mn(min(dlo)), mn(max(dlo)), ' Today is deeper than every one of them.' if dwr else ''))] + ([] if fr else [ita]),
          sz_ if fr else '比這輪的高點低 %s：放在前幾輪的上升段裡算%s的回檔%s' % (mn(abs(dc['value'])), '偏深' if dhv else '一般', '，而且只比 %s 的低點高 %.0f%%，跌破的話這段就不算上升段' % (ymz(dc['bottom']), dgap) if 0 < dgap < 10 else '') + '。',
          se_ if fr else "%s below this cycle's high: %s for an upswing in past cycles%s" % (mn(abs(dc['value'])), 'a fairly deep pullback' if dhv else 'an ordinary pullback', ', and only %.0f%% above the %s low; a break below it would mean this is no upswing at all' % (dgap, dc['bottom'][:7]) if 0 < dgap < 10 else '') + '.')
    ce = o['capeff']; cema = max(math.log10(1 + max(0, c_['add_b'])) for c_ in ce['cycles'] + [ce['cur']]) or 1; cemm = max(math.log10(max(1, c_['mult'])) for c_ in ce['cycles'] + [ce['cur']]) or 1
    X['capeff'] = dict(k='capeff', zh='每輪資金效率', en='Capital efficiency by cycle', hz='這一輪從目前最低漲了幾倍', he='This cycle\'s multiple from its lowest close so far', hs=dict(v='剛創新低', ve='Fresh low', f='txt') if clo and clo['fresh'] else dict(v=ce['cur']['mult'], f='x2'),   # 2026-12-07 剛創新低時 1.00× 沒有意義
      list=dict(rows=[row('%s → %s' % (yr(c['bottom']), yr(c['top'])) if not now_ else '%s 目前最低 → 現在' % yr(c['bottom']), '%s → %s' % (yr(c['bottom']), yr(c['top'])) if not now_ else '%s low so far → now' % yr(c['bottom']), ('%.0f×' % c['mult']) if c['mult'] >= 20 else ('%.1f×' % c['mult']) if c['mult'] >= 10 else ('%.2f×' % c['mult']),
                          col='c4' if now_ else None, bar=math.log10(1 + max(0, c['add_b'])) / cema * 100, bc='c4', bar2=math.log10(max(1, c['mult'])) / cemm * 100, bc2='c5',
                          nz='剛創新低，還沒有反彈段' if now_ and clo and clo['fresh'] else '流入 %s 億美元 · %d 天' % (format(int(round(c['add_b'] * 10)), ','), c.get('days') or 0), ne='Fresh low, no bounce yet' if now_ and clo and clo['fresh'] else '$%sB in · %d days' % (format(c['add_b'], ',.1f'), c.get('days') or 0)) for c, now_ in [(c_, 0) for c_ in ce['cycles']] + [(ce['cur'], 1)]]),
      dz='這是什麼：每一輪從熊市底部到牛市頂部，流進來多少錢、價格漲了幾倍。流進來的錢用已實現市值的增加來算：已實現市值是每顆幣按它最後一次移動時的價格加總，可以當成市場真正投入的資金。'
         '怎麼看這張圖：每一列是一輪，最後一列是這一輪到現在（大數字是這一輪從到目前的最低收盤漲了幾倍，最低收盤會跟著新低移動）；青色橫條是流進來的錢，金色橫條是價格倍數，長度用對數刻度，才能把差上百倍的數字放在一起比。市場越大，同樣的錢推得越少，所以青色一輪比一輪長、金色一輪比一輪短。'
         '要保留的地方：只有四輪；底部和頂部的日期用本站的週期劃分；交易所整理錢包、遺失的幣都會影響已實現市值，只看數量級。',
      de='What it is: for each cycle from bear-market bottom to bull-market top, how much money came in and how many times the price rose. Money in is the increase in realized cap: every coin valued at the price it last moved, which can be read as the money actually put into the market. '
         'How to read it: one row per cycle, the last row being this cycle so far (the big number is how many times price has risen from its lowest close so far, which moves with each new low). The cyan bar is money in and the gold bar the price multiple, on a log scale so numbers hundreds of times apart fit side by side. The bigger the market, the less the same money moves it, so the cyan bars grow and the gold bars shrink cycle after cycle. '
         'Caveats: only four cycles; bottom and top dates follow this site\'s cycle split; exchange wallet reshuffles and lost coins both affect realized cap, so read it for orders of magnitude.')
    md = cy['model']; ym = lambda y, m: y + (m - 1) / 12.0; PN = {'直接修復': 'Direct recovery', '淺回檔': 'Shallow pullback', '基準雙底': 'Base case: double bottom', '延後新低': 'Delayed new low'}; PC = {'直接修復': 'c5', '淺回檔': 'c3', '基準雙底': 'ac', '延後新低': 'c4'}; nh = cy['next_halving_est']
    X['path'] = dict(k='path', zh='長期路徑：四種走法', en='Long-term paths: four scenarios', hz='頂部模型的中位數', he='Top-model median', hs=dict(v=md['top_model']['median'], f='usd0'),
      xy=dict(xk='ym', log=1, f='usd0', series=[dict(zh='%s %d%%' % (n, md['weights'][n]), en='%s %d%%' % (PN.get(n, n), md['weights'][n]), col=PC.get(n, 'k2'), w=1.4, op=.9, dash='5 4', rows=[[ym(a[0], a[1]), a[2]] for a in rows]) for i, (n, rows) in enumerate(md['nodes'].items())] + [dict(zh='已實現', en='Realized', col='ink', w=2.4, rows=[[ym(a[0], a[1]), a[2]] for a in md['realized']])],
              band=[md['top_model']['p10'], md['top_model']['p90'], 'dn'], vl=[dict(x=int(nh[:4]) + (int(nh[5:7]) - 1 + (int(nh[8:10]) - 1) / 30.0) / 12.0, col='k2', zh='下一次減半（估）', en='Next halving (est.)')], ref=dict(v=md['top_model']['median'], col='dn', zh='頂部中位 $%s' % format(md['top_model']['median'], ','), en='Top median $%s' % format(md['top_model']['median'], ','))),
      dz='這是什麼：本站自己的長期路徑模型，畫出從現在到下一輪頂部的四種可能走法：「直接修復」不回頭、直接往上；「淺回檔」先小跌一段再往上；「基準雙底」先跌回這輪的低點附近、做出第二個底再往上；「延後新低」先跌破這輪的低點，整輪往後延。每種走法都有權重，代表我們估計它發生的機會，四個加起來 100%%。'
         '怎麼看這張圖：虛線是四種走法（圖例寫著名稱和權重），粗實線是每個月底實際的收盤；橘色帶是頂部模型估計下一輪頂部 80%% 機會落在的範圍，時間在 %s，灰色直線是下一次減半（估計）。每個月底用收盤調整權重：收盤越接近哪一條，那條的權重就調高；收盤跌破 $61,000 時「直接修復」就判定失效。下次調整 %s。'
         '要保留的地方：這是推估，不是準確的預測，四條線的形狀是人畫的；2028 年以後只能看大概的數量級。' % (md['top_model']['timing'], md['next_review'].replace('-', '/')),
      de='What it is: this site\'s own long-run path model, drawing four possible routes from here to the next top. Direct recovery heads straight up without looking back; shallow pullback dips a little first, then rises; base-case double bottom falls back near this cycle\'s low, makes a second bottom, then rises; delayed new low breaks below this cycle\'s low first and pushes the whole cycle later. Each path has a weight, our estimate of how likely it is; the four add up to 100%%. '
         'How to read it: the dashed lines are the four paths (the legend gives names and weights), the thick solid line the actual month-end closes. The orange band is where the top model puts the next top with 80%% probability, timed for %s; the grey vertical line is the next halving (estimated). Weights are adjusted at each month-end close: the closer the close is to a path, the more its weight goes up, and a close below $61,000 rules out direct recovery. Next re-check %s. '
         'Caveats: this is an estimate, not a precise forecast, and the shapes of the four lines are drawn by hand; beyond 2028 read only the order of magnitude.' % (md['top_model']['timing_en'], md['next_review']))
    hv = [dn(h) for h in cy['halvings']]; px = [[r[0], r[1]] for r in L['chips']['stress']['rows']]
    X['long'] = dict(k='long', zh='價格長期走勢', en='Long-term price', hz='收盤', he='Close', one=1, f='usd0', rng=0, rows=px, ser=[ser(1, zh='BTC 價格', en='BTC price', col='ac', w=1.5)],
      marks=[dict(d=dn(t[0]), v=t[1], on=0, col='dn', up=1, zh='%s 頂' % yr(t[0]), en='%s top' % yr(t[0])) for t in cy['tops']] + [dict(d=dn(t[0]), v=t[1], on=0, col='dn' if t[1] > 50000 else 'c3', up=0, zh='%s %s' % (yr(t[0]), '目前最低' if lopen(t[0]) else '底'), en='%s %s' % (yr(t[0]), 'low so far' if lopen(t[0]) else 'low')) for t in cy['bottoms']],
      vl=[dict(d=h, col='k2', dash='4 3') for h in hv], leg=[['dn', '週期頂部', 'Cycle tops', 'ring'], ['c3', '週期底部', 'Cycle bottoms', 'ring'], ['k2', '減半日', 'Halvings', 'dash']],
      dz='這是什麼：比特幣全部歷史的收盤，標出每一輪的頂部、底部和減半日。減半是大約每四年一次、礦工新挖出的比特幣減少一半；過去幾輪的頂部大約在減半後 12 到 18 個月，底部大約在頂部後一年，常聽到的「四年週期」就是這個節奏。'
         '怎麼看這張圖：縱軸是對數刻度，同樣的高度代表同樣的漲跌比例（從 1 萬漲到 2 萬，和從 5 萬漲到 10 萬一樣高）；圓圈標出每一輪的頂部和底部（顏色見圖例），灰色虛直線是減半日。'
         '要保留的地方：只有三四輪，時間規律不保證重演；這輪從頂部跌得比以前淺，節奏可能已經不一樣。',
      de='What it is: every Bitcoin close on record, with each cycle\'s top, bottom and halving marked. A halving cuts the new bitcoin paid to miners in half, about every four years. Past tops came roughly 12–18 months after a halving and bottoms about a year after the top; that is the familiar "four-year cycle". '
         'How to read it: the price axis is logarithmic, so equal heights are equal percentage moves (10k to 20k looks as tall as 50k to 100k). Circles mark each cycle\'s top and bottom (colours in the legend); grey dashed verticals are the halvings. '
         'Caveats: only three or four cycles, so the timing need not repeat; this cycle has fallen less from its top than before, so the rhythm may already be different.')
    mr = p.get('mrsi')   # 2026-12-11 月線 RSI（stage_viz.mrsi_viz）：Jeffrey 回我們「月線 RSI 連續頂背離後要重置到 30」，核對後使用者：「加」
    if mr and len(mr.get('rows') or []) > 100:
        from say_data import own
        YMr = lambda s_: s_[:7].replace('-', '/'); Ur = lambda v: '$' + format(int(round(v)), ','); Kr = lambda v: '$%.1fK' % (v / 1000) if v < 1e5 else '$%dK' % round(v / 1000); Pr = lambda v: ('%+d%%' % v).replace('-', '−')
        lw, dv, z45, za = mr['lows'], mr['divs'], mr['z45'], mr['any']; lr = '%.1f–%.1f' % (min(w['rsi'] for w in lw), max(w['rsi'] for w in lw)) if lw else ''
        mi_ = lambda s_: int(s_[:4]) * 12 + int(s_[5:7]); nxtd = lambda k_: k_ + 1 < len(dv) and mi_(dv[k_ + 1]['m']) - mi_(dv[k_]['m']) <= 12
        dgrp = lambda x: [q_ for q_ in dv if 0 <= mi_(x['m']) - mi_(q_['m']) <= 12 * len(dv) and all(mi_(dv[t_ + 1]['m']) - mi_(dv[t_]['m']) <= 12 for t_ in range(dv.index(q_), dv.index(x)))]
        mlab = ('%s（還沒收，照 %d/%d）' % (YMr(mr['month']), int(mr['date'][5:7]), int(mr['date'][8:10]))) if mr['open'] else YMr(mr['month'])
        mlae = ('%s (not closed; as of %s)' % (mr['month'], mr['date'][5:].replace('-', '/'))) if mr['open'] else mr['month']
        X['mrsi'] = dict(k='mrsi', zh='月線 RSI：這一輪跌到多弱', en='Monthly RSI: how weak this cycle has got', hz='RSI（14 個月，月收盤）', he='RSI (14 months, monthly closes)', f='n1', rng=0, p=1, rows=mr['rows'],
          src='Kraken · CoinMetrics', srce='Kraken · CoinMetrics',
          ser=[ser(2, zh='月線 RSI', en='Monthly RSI', col='c5', w=1.8)],
          refs=[dict(v=70, col='k2', zh='70', en='70'), dict(v=mr['min_prior'], col='c4', zh='歷次熊底最低 %.1f' % mr['min_prior'], en='Lowest past bear low %.1f' % mr['min_prior']), dict(v=30, col='dn', zh='30', en='30')],
          marks=[dict(d=w['dn'], v=w['rsi'], col='c4', up=0, zh='%s %.1f' % (YMr(w['m']), w['rsi']), en='%s %.1f' % (w['m'], w['rsi'])) for w in lw]
                + [dict(d=x['dn'], v=x['rsi'], col='dn', up=1, **(dict(zh='頂背離 %s' % '、'.join([YMr(q_['m']) for q_ in dv[:k_] if q_ in dgrp(x)] + [YMr(x['m'])]), en='Divergence %s' % ', '.join([q_['m'] for q_ in dv[:k_] if q_ in dgrp(x)] + [x['m']])) if not nxtd(k_) else {})) for k_, x in enumerate(dv)]   # 連續的頂背離只在最後一個標字，免得標籤疊在一起
                + [dict(d=mr['rows'][-1][0], v=mr['rsi'], col='ac', up=0, zh='%s %.1f' % ('現在' if mr['open'] else YMr(mr['month']), mr['rsi']), en='%s %.1f' % ('Now' if mr['open'] else mr['month'], mr['rsi']))],
          leg=[['c4', '歷次熊底月線 RSI 最低的那個月', 'Lowest monthly RSI in each past bear', 'ring'], ['dn', '頂背離：月收盤創新高，RSI 比上一個高點低', 'Bearish divergence: a record monthly close with lower RSI than the last high', 'ring']],
          dz='這是什麼：RSI（相對強弱指標）比較一段時間裡上漲和下跌的幅度，0 到 100，越低代表最近跌得越多、越弱。這張用每個月最後一天的收盤，算 14 個月的 RSI（Wilder 算法）；這個月還沒收時先用最新一天，月底前還會變。'
             '怎麼看：上格是月收盤價格（對數），下格是月線 RSI。圓圈是 2015、2019、2022 三次熊底 RSI 最低的那個月（%s），紅圈是頂背離：月收盤創歷史新高，RSI 卻比上一個高點低，代表漲勢在變弱。青色虛線是歷次熊底的最低值，紅線是 30。'
             '要保留的地方：價格橫著不動，RSI 也會停住，要繼續跌才會往下，所以「到 30」不只看價格，也看時間。2011 年 RSI 才剛算得出來，不列入熊底比較；只有三輪，只作讀值。' % lr,
          de='What it is: RSI (Relative Strength Index) compares the size of gains and losses over a window, from 0 to 100; lower means a weaker, more one-sided fall. This chart uses month-end closes and a 14-month RSI (Wilder\'s method); while the month is open the latest close is used, so it can still change. '
             'How to read it: the upper panel is the monthly close (log scale), the lower one the monthly RSI. Circles mark the month of lowest RSI in the 2015, 2019 and 2022 bear lows (%s); red circles mark bearish divergences, where a record monthly close came with a lower RSI than the previous high, a sign of a fading rally. The teal dashed line is the lowest past bear-low reading; the red line is 30. '
             'Caveats: if price moves sideways the RSI stalls; it only falls with further declines, so reaching 30 is about time as well as price. The 2011 reading had barely warmed up and is left out of the bear-low comparison. Only three cycles; a reading only.' % lr.replace('–', ' to '))
        st = mr.get('steps') or []
        sz_ = '、'.join('每月跌 %d%% 要 %d 個月（約 %s）' % (-x['st'], x['months'], Kr(x['px'])) for x in st); se_ = '; '.join('%d%% a month takes %d months (about %s)' % (-x['st'], x['months'], Kr(x['px'])) for x in st)
        items = [('和歷次熊底比', 'Against past bear lows', '%.1f' % mr['rsi'], '%.1f' % mr['rsi'], 'neu',
                  '%s的月線 RSI %.1f（上個月 %.1f）。2015、2019、2022 三次熊底最低是 %s（%s），%s。' % (mlab, mr['rsi'], mr['prev'], lr, '、'.join('%s %.1f' % (YMr(w['m']), w['rsi']) for w in lw),
                      '現在已經比每一次熊底都低，是 2012 年以來最低' if mr['record'] else '現在還在 %.1f（%s）之上' % (mr['min_prior'], YMr(mr['min_prior_m']))),
                  'Monthly RSI for %s is %.1f (last month %.1f). The 2015, 2019 and 2022 bear lows bottomed at %s (%s); %s.' % (mlae, mr['rsi'], mr['prev'], lr.replace('–', ' to '), ', '.join('%s %.1f' % (w['m'], w['rsi']) for w in lw),
                      'today is below every one of them, the lowest since 2012' if mr['record'] else 'today is still above %.1f (%s)' % (mr['min_prior'], mr['min_prior_m'])))]
        if dv:
            items.append(('頂背離', 'Bearish divergences', '%d 次' % len(dv), '%d' % len(dv), 'neu',
                          '；'.join('%s 收 %s 創新高，RSI %.1f，比 %s 的 %.1f 低%s' % (YMr(x['m']), Kr(x['px']), x['rsi'], YMr(x['pm']), x['prsi'], ('，一年後 %s' % Pr(x['y1'])) if x['y1'] is not None else ('，之後最低收盤到目前 %s' % Pr(x['low'])) if x['low'] is not None else '') for x in dv)
                          + '。這一輪是第一次連續兩次頂背離；2021 年只有一次，2013、2017 年沒有。',
                          '; '.join('%s closed at a record %s with RSI %.1f, below %.1f in %s%s' % (x['m'], Kr(x['px']), x['rsi'], x['prsi'], x['pm'], (', %s a year later' % Pr(x['y1'])) if x['y1'] is not None else (', lowest close since %s' % Pr(x['low'])) if x['low'] is not None else '') for x in dv)
                          + '. This cycle is the first with two divergences in a row; 2021 had one, 2013 and 2017 none.'))
        items.append(('到 30 要多久', 'How far to 30', Kr(mr['px30']), Kr(mr['px30']), 'neu',
                      '過去熊底沒有一次到 30。這個月要直接到 30，月底得收在約 %s；分幾個月慢慢跌：%s。價格橫盤時 RSI 不會往下。' % (Ur(mr['px30']), sz_),
                      'No past bear low reached 30. To get there this month, the month would need to close near %s; spread over time: %s. Sideways prices leave the RSI where it is.' % (Ur(mr['px30']), se_)))
        if mr['record']:
            hz2 = '月線 RSI %.1f，比 2015、2019、2022 三次熊底（%s）都低，2012 年以來最低。這一輪也是第一次連續兩次頂背離；過去熊底沒有一次到 30，再往下沒有前例可以對照。' % (mr['rsi'], lr)
            he2 = 'Monthly RSI is %.1f, below all three past bear lows (%s) and the lowest since 2012. This cycle also had the first back-to-back bearish divergences; no past bear low reached 30, so there is no precedent below here.' % (mr['rsi'], lr.replace('–', ' to '))
        elif mr['rsi'] < 45:
            hz2 = '月線 RSI %.1f，在歷次熊底的範圍（%s）。過去低於 45 的 %d 個月，一年後都比當時高。' % (mr['rsi'], lr, z45['n']) if z45['up'] == 100 else '月線 RSI %.1f，在歷次熊底的範圍（%s）。' % (mr['rsi'], lr)
            he2 = 'Monthly RSI is %.1f, within the range of past bear lows (%s).' % (mr['rsi'], lr.replace('–', ' to '))
        else:
            hz2, he2 = '月線 RSI %.1f，還沒到歷次熊底的範圍（%s）。' % (mr['rsi'], lr), 'Monthly RSI is %.1f, not yet in the range of past bear lows (%s).' % (mr['rsi'], lr.replace('–', ' to '))
        X['mrsi']['say'] = own(items, hz2, he2)
    # ── 2026-12-13 回覆 session 轉來的點子（chart-ideas.md 第 5＋19、12、25 則），使用者：「開始做」（pipeline/wk_viz.py）──
    from say_data import own as _own
    _P = lambda v: ('%+.1f%%' % v).replace('-', '−'); _P0 = lambda v: ('%+d%%' % round(v)).replace('-', '−'); _U = lambda v: '$' + format(int(round(v)), ',')
    _Y = lambda s_: s_.replace('-', '/'); _M = lambda s_: '%d/%d' % (int(s_[5:7]), int(s_[8:10]))
    wk = p.get('wkst')
    if wk and len(wk.get('rows') or []) > 200:   # 週 K 連漲連跌。顏色：收紅 up、收黑 dn（t='sign'）；連跌 6 週以上那幾段 dn 圈
        r_ = wk['run']; dw_ = r_ < 0; n_ = abs(r_); E_ = wk['eps']; done_ = [e for e in E_ if e.get('f12') is not None]
        cur_z = '連%s %d 週' % ('跌' if dw_ else '漲', n_) if n_ else '持平'; cur_e = '%d %s week%s in a row' % (n_, 'down' if dw_ else 'up', '' if n_ == 1 else 's')
        if wk.get('wk_chg') is None:   # 2026-12-14 修：週日剛收完那天 wk_chg 是 None（wk_viz：還沒有進行中的週），12/13 那天建站當掉
            brk_z, brk_e = '下週日收盤在 %s 以上就斷掉連跌。' % _U(wk['brk']), 'A weekly close above %s next Sunday ends the losing streak.' % _U(wk['brk'])
        else:
            brk_z = ('這週日收盤在 %s 以上就斷掉連跌；%s 收盤 %s，%s。' % (_U(wk['brk']), _M(wk['date']), _U(wk['now']), '在線上 %s' % _P(wk['wk_chg']) if wk['wk_chg'] >= 0 else '還在線下 %s' % _P(wk['wk_chg'])))
            brk_e = ('A weekly close above %s ends the losing streak; the %s close was %s, %s.' % (_U(wk['brk']), wk['date'], _U(wk['now']), 'above it by %s' % _P(wk['wk_chg']) if wk['wk_chg'] >= 0 else 'still %s below' % _P(wk['wk_chg'])))
        if not dw_: brk_z, brk_e = '這週收在 %s 以下就斷掉連漲。' % _U(wk['brk']), 'A weekly close below %s ends the winning streak.' % _U(wk['brk'])
        tb_z = '；'.join('%s–%s 連跌 %d 週（%s），%s 斷：之後 4 週 %s、12 週 %s，12 週內最深 %s' % (_Y(e['a'])[:7], _Y(e['z'])[:7], e['n'], _P0(e['dd']), _Y(e['brk']), _P0(e['f4']), _P0(e['f12']), _P0(e['lo12'])) for e in done_)
        tb_e = '; '.join('%s to %s, %d weeks down (%s), broke %s: %s after 4 weeks, %s after 12, deepest %s within 12' % (e['a'][:7], e['z'][:7], e['n'], _P0(e['dd']), e['brk'], _P0(e['f4']), _P0(e['f12']), _P0(e['lo12'])) for e in done_)
        items = [('現在', 'Now', cur_z, cur_e, 'neu', '%s 那週收盤 %s，%s（%s 起）。%s' % (_M(wk['week']), _U(wk['brk']), cur_z, _Y(E_[-1]['a']) if dw_ and E_ and E_[-1]['brk'] is None else '—', brk_z),
                  'The week to %s closed at %s: %s. %s' % (wk['week'], _U(wk['brk']), cur_e, brk_e)),
                 ('最長紀錄', 'Longest on record', '%d 週' % wk['longest'], '%d weeks' % wk['longest'], 'neu',
                  '2011 年起連跌最長 %d 週，出現 %d 次%s。' % (wk['longest'], wk['n_long'], '（包括這一次）' if dw_ and n_ == wk['longest'] else ''), 'The longest run since 2011 is %d weeks, seen %d times%s.' % (wk['longest'], wk['n_long'], ' (including this one)' if dw_ and n_ == wk['longest'] else '')),
                 ('斷掉之後', 'After the streak broke', '%d／%d 更低' % (wk['lower12'], wk['n12']), '%d of %d lower' % (wk['lower12'], wk['n12']), 'neu',
                  '連跌 %d 週以上的 %d 段，斷掉那週之後：%s。%d 次裡 %d 次 12 週後比斷掉那週更低，斷連跌不等於見底。' % (wk['min'], len(done_), tb_z, wk['n12'], wk['lower12']),
                  'The %d streaks of %d+ weeks, after the week that broke them: %s. In %d of %d, price was lower 12 weeks later; breaking the streak is not the same as a bottom.' % (len(done_), wk['min'], tb_e, wk['lower12'], wk['n12']))]
        hz_ = ('週 K %s，%s。過去連跌 %d 週以上的 %d 段，斷掉之後 12 週有 %d 段更低。' % (cur_z, brk_z.rstrip('。'), wk['min'], wk['n12'], wk['lower12'])) if dw_ and n_ >= 3 else '週 K %s。過去連跌 %d 週以上的 %d 段，斷掉之後 12 週有 %d 段更低。' % (cur_z, wk['min'], wk['n12'], wk['lower12'])
        he_ = ('Weekly candles: %s; %s. Of %d past streaks of %d+ weeks, %d were lower 12 weeks after breaking.' % (cur_e, brk_e.rstrip('.'), wk['n12'], wk['min'], wk['lower12'])) if dw_ and n_ >= 3 else 'Weekly candles: %s. Of %d past streaks of %d+ weeks, %d were lower 12 weeks after breaking.' % (cur_e, wk['n12'], wk['min'], wk['lower12'])
        X['wkst'] = dict(k='wkst', zh='週 K 連漲連跌', en='Weekly winning and losing streaks', hz='連漲（+）／連跌（−）幾週', he='Weeks up (+) or down (−) in a row', f='n0', rows=wk['rows'], p=1, rng=1100,
          ser=[ser(2, zh='連漲連跌週數', en='Streak, weeks', t='sign', base=0, hi='up', lo='dn', w=1.4)], refs=[dict(v=0, col='k2', solid=1), dict(v=-wk['min'], col='dn', zh='連跌 %d 週' % wk['min'], en='%d weeks down' % wk['min'])],
          marks=[dict(d=dn(e['z']), v=-e['n'], col='dn', up=0, zh='%s %d 週' % (_Y(e['a'])[:7], e['n']), en='%s %dw' % (e['a'][:7], e['n'])) for e in E_],
          leg=[['dn', '連跌 %d 週以上的段落（最後一週）' % wk['min'], 'Losing streaks of %d+ weeks (last week)' % wk['min'], 'ring']],
          src='Kraken · CoinMetrics', srce='Kraken · CoinMetrics', say=_own(items, hz_, he_),
          dz='這是什麼：每週日（UTC）的收盤和上一週比，收高算一週收紅、收低算收黑，連續幾週同一個方向就往上或往下累加。連跌的週數可以看成賣方的耐力。'
             '怎麼看：下格往下越深代表連跌越久，紅線是 %d 週；紅圈是 2011 年起連跌 %d 週以上的每一段。這一週還沒收時，最後一點是最新一天的價格，週數還沒算進去。'
             '要保留的地方：週日收盤是日曆切法，換一個時區或交易所、斷不斷的價位會差幾百美元；連跌 %d 週以上只有 %d 段，只作讀值。' % (wk['min'], wk['min'], wk['min'], len(E_)),
          de='What it is: each Sunday close (UTC) against the week before; a higher close is an up week, a lower one a down week, and runs in the same direction add up. The length of a losing streak is a rough gauge of how long sellers keep at it. '
             'How to read it: the lower panel dips further the longer the losing run; the red line marks %d weeks and red circles each streak of %d+ weeks since 2011. While the week is still open, the last point is the latest price and the count has not moved yet. '
             'Caveats: the Sunday close is a calendar cut; another time zone or exchange moves the break level by a few hundred dollars. Only %d streaks of %d+ weeks, so a reading only.' % (wk['min'], wk['min'], len(E_), wk['min']))
    wm = p.get('wma')
    if wm and len(wm.get('rows') or []) > 200:   # 週線 50／200 均線距離。顏色：50 週在上 up、在下 dn（t='sign'）；交叉 c5 圈
        cx = wm['cx']; dth = [c for c in cx if c['kind'] == 'death']; gld = [c for c in cx if c['kind'] == 'gold']
        cxz = '；'.join('%s %s（收 %s）：之後 13 週 %s、一年 %s' % (_Y(c['d']), '死叉' if c['kind'] == 'death' else '金叉', _U(c['px']), _P0(c['f13']) if c['f13'] is not None else '—', _P0(c['f52']) if c['f52'] is not None else '—') for c in cx)
        cxe = '; '.join('%s %s (close %s): %s after 13 weeks, %s after a year' % (c['d'], 'death cross' if c['kind'] == 'death' else 'golden cross', _U(c['px']), _P0(c['f13']) if c['f13'] is not None else '—', _P0(c['f52']) if c['f52'] is not None else '—') for c in cx)
        wkz = ('照 %s 週收 %s 不動，大約再 %d 週%s。' % (_M(wm['date']), _U(wm['px']), wm['wk'], '死叉' if wm['above'] else '金叉')) if wm['wk'] else ''
        wke = ('If every week closed at %s (the %s close), they would cross in about %d weeks.' % (_U(wm['px']), wm['date'], wm['wk'])) if wm['wk'] else ''
        items = [('現在', 'Now', _P(wm['gap']), _P(wm['gap']), 'neu', '50 週均線 %s、200 週均線 %s，50 週%s %s（4 週前 %s）。%s' % (_U(wm['ma50']), _U(wm['ma200']), '還在上面' if wm['above'] else '在下面', _P(wm['gap']), _P(wm['gap4']), wkz),
                  'The 50-week average is %s and the 200-week %s; the 50-week sits %s (4 weeks ago %s). %s' % (_U(wm['ma50']), _U(wm['ma200']), _P(wm['gap']), _P(wm['gap4']), wke)),
                 ('歷次交叉', 'Past crosses', '%d 次' % len(cx), '%d' % len(cx), 'neu',
                  '%s 年有 200 週均線以來只交叉過 %d 次：%s。2023 年那次死叉離熊底已經三個月，是落後的訊號。' % (wm['since'][:4], len(cx), cxz) if cx else '%s 年起沒有交叉過。' % wm['since'][:4],
                  'Since the 200-week average exists (%s) they crossed only %d times: %s. The 2023 death cross came three months after the bear low: a lagging signal.' % (wm['since'][:4], len(cx), cxe) if cx else 'No crosses since %s.' % wm['since'][:4])]
        hz_ = '50 週均線只比 200 週高 %s，%s 2014 年以來只交叉過 %d 次，上一次死叉（2023/2）是在熊底之後，均線交叉是落後的。' % (_P(wm['gap']), wkz, len(cx))
        he_ = 'The 50-week average is only %s above the 200-week. %s They have crossed only %d times since 2014; the last death cross (Feb 2023) came after the bear low, so crosses lag.' % (_P(wm['gap']), wke, len(cx))
        X['wma'] = dict(k='wma', zh='週線 50／200 均線', en='Weekly 50 and 200 moving averages', hz='50 週比 200 週高幾 %', he='50-week vs 200-week average', f='pct1', rows=wm['rows'], p=1, rng=0,
          ser=[ser(4, zh='50 週 ÷ 200 週 − 1', en='50-week ÷ 200-week − 1', t='sign', base=0, hi='up', lo='dn', w=1.6), ser(2, hide=1, zh='50 週均線', en='50-week average', f='usd0'), ser(3, hide=1, zh='200 週均線', en='200-week average', f='usd0')],
          refs=[dict(v=0, col='k2', solid=1, zh='交叉', en='Cross')],
          marks=[dict(d=dn(c['d']), v=0, col='c5', up=1 if c['kind'] == 'gold' else 0, zh='%s %s' % (_Y(c['d'])[:7], '死叉' if c['kind'] == 'death' else '金叉'), en='%s %s' % (c['d'][:7], 'death' if c['kind'] == 'death' else 'golden')) for c in cx],
          src='Kraken · CoinMetrics', srce='Kraken · CoinMetrics', say=_own(items, hz_, he_),
          dz='這是什麼：週收盤的 50 週和 200 週簡單平均（約一年和四年）。50 週掉到 200 週下面叫「死叉」，常被拿來喊週期轉空或喊底。'
             '怎麼看：下格是 50 週比 200 週高多少 %%，綠色在上、紅色在下，碰到 0 就是交叉；黃圈是歷次交叉。「再幾週交叉」是假設之後每週都收在最新週收盤算的。'
             '要保留的地方：200 週要四年資料，%s 年才開始有，之後只交叉過 %d 次；兩條都是很慢的平均，交叉時大多已經走完一大段，只作讀值。' % (wm['since'][:4], len(cx)),
          de='What it is: the 50-week and 200-week simple averages of weekly closes (about one and four years). The 50-week dropping under the 200-week is called a "death cross" and gets quoted as both a cycle turn and a bottom call. '
             'How to read it: the lower panel is how far the 50-week sits above the 200-week, green above and red below; zero is a cross. Yellow circles mark past crosses. "Weeks to a cross" assumes every week closes at the latest weekly close. '
             'Caveats: the 200-week needs four years of data, so it starts in %s, and there have only been %d crosses since; both are slow averages, so by the time they cross most of the move is done. A reading only.' % (wm['since'][:4], len(cx)))
    m5 = p.get('ma50')
    if m5 and len(m5.get('rows') or []) > 400:   # 2026-12-29 50 日均線策略（ma50.py）。顏色：均線和照規則的淨值 c4、一直持有 k2、規則持有時價格線 up、空手時 k2；進出時點那個檢視另外鋪 up 底色，進場 c4 圈、出場照那一趟賺賠 up／dn 圈
        S5, ru, ho, od = m5['state'], m5['rule'], m5['hold'], m5['odds']; on5 = S5['on']; XM = lambda v: ('%.1f 倍' % v) if v < 100 else format(int(round(v)), ',') + ' 倍'; XE = lambda v: ('%.1f×' % v) if v < 100 else format(int(round(v)), ',') + '×'
        T5 = m5['trades']; d9 = m5['rows'][-1][0]; ab = lambda v: '%.1f%%' % abs(v)
        posz, pose = ('持有', 'holding') if on5 else ('空手', 'in cash'); nowz = '規則現在%s，已經 %d 天' % (posz, S5['days']); nowe = 'the rule has been %s for %d days' % (pose, S5['days'])
        sp5 = [dict(a=dn(t[0]), b=dn(t[1]) if t[1] else d9, col='up', op=.13) for t in T5]
        mk5 = []
        for t in T5:
            if dn(t[0]) >= d9 - 365: mk5.append(dict(d=dn(t[0]), v=t[2], on='p', col='c4', up=0))
            if t[1] and dn(t[1]) >= d9 - 365: mk5.append(dict(d=dn(t[1]), v=t[3], on='p', col='up' if t[4] > 0 else 'dn', up=1, zh=_P(t[4]), en=_P(t[4])))
        PR = lambda v: ('%+d%%' % v if abs(v) < 1000 else '%s%s%%' % ('+' if v > 0 else '-', format(abs(v), ','))).replace('-', '−'); xb = ru['x'] / (1 + m5['best'] / 100); bear = [q for q in m5['ph'] if q['hold'] < 0]; bull = [q for q in m5['ph'] if q['hold'] >= 0]
        fz = lambda Q: '；'.join('%s %s 對 %s' % (q['zh'], PR(q['x']), PR(q['hold'])) for q in Q); fe = lambda Q: '; '.join('%s %s vs %s' % (q['en'], PR(q['x']), PR(q['hold'])) for q in Q)
        ro = m5['roll']; l0 = min(m5['lens'], key=lambda q: q['x']); l1 = max(m5['lens'], key=lambda q: q['x']); nb = 1 + sum(1 for q in m5['lens'] if q['x'] > ru['x']); fl = sum(1 for q in ro['late'] if not q[1])
        items = [('規則現在', 'The rule now', posz, pose.capitalize(), 'neu',
                  '%s 收盤 %s %s，%s。50 日均線在 %s，收盤比它%s %s；連兩天收在均線%s，規則才會改成%s。這是規則的狀態，不是建議。' % (_M(S5['since']), _U(S5['px']), '進場' if on5 else '出場', '到現在價格 %s' % _P(S5['chg']), _U(m5['ma']), '高' if m5['gap'] > 0 else '低', ab(m5['gap']), '下面' if on5 else '上面', '空手' if on5 else '持有'),
                  'It went %s at the %s close (%s); price is %s since. The 50-day average is at %s and the close sits %s %s it; two closes in a row %s it would switch the rule to %s. This is the rule\'s state, not advice.' % ('in' if on5 else 'out', S5['since'], _U(S5['px']), _P(S5['chg']), _U(m5['ma']), ab(m5['gap']), 'above' if m5['gap'] > 0 else 'below', 'below' if on5 else 'above', 'cash' if on5 else 'holding')),
                 ('從 2018 年到現在', 'Since 2018', XM(ru['x']), XE(ru['x']), 'neu',
                  '%s 投入 1，照規則變成 %s，一直持有是 %s。最深回撤 %s，一直持有是 %s。' % (_Y(m5['start']), XM(ru['x']), XM(ho['x']), _P0(ru['mdd']), _P0(ho['mdd'])),
                  '1 invested on %s became %s under the rule and %s by holding. Deepest drawdown %s against %s.' % (m5['start'], XE(ru['x']), XE(ho['x']), _P0(ru['mdd']), _P0(ho['mdd']))),
                 ('熊市少賠、牛市跑輸', 'Loses less in bears, lags in bulls', '%d/%d 熊市少賠' % (sum(q['x'] > q['hold'] for q in bear), len(bear)), '%d of %d bears' % (sum(q['x'] > q['hold'] for q in bear), len(bear)), 'neu',
                  '下跌段（規則對一直持有）：%s。上漲段：%s。' % (fz(bear), fz(bull)), 'Falling stretches (rule vs holding): %s. Rising stretches: %s.' % (fe(bear), fe(bull))),
                 ('多數進出是小賠', 'Most trades lose a little', '%d/%d 次賺' % (m5['win'], m5['nt']), '%d of %d won' % (m5['win'], m5['nt']), 'neu',
                  '走完的 %d 次進出，%d 次賺、平均 %s；其他平均 %s，最差 %s。結果靠少數幾次大漲撐起來：拿掉最好的那一次（%s），%s就只剩 %s。' % (m5['nt'], m5['win'], _P0(m5['avgw']), _P(m5['avgl']), _P(m5['worst']), _P0(m5['best']), XM(ru['x']), XM(xb)),
                  'Of %d finished trades, %d made money (average %s); the rest averaged %s, the worst %s. A few big runs carry the result: without the single best trade (%s), %s would be %s.' % (m5['nt'], m5['win'], _P0(m5['avgw']), _P(m5['avgl']), _P(m5['worst']), _P0(m5['best']), XE(ru['x']), XE(xb))),
                 ('換條件還成立嗎', 'Does it hold up', '%d/%d 段勝出' % (ro['win'], ro['n']), '%d of %d windows' % (ro['win'], ro['n']), 'neu',
                  '2012 年 6 月起每個月初起算、各走 %d 年，%d 段裡 %d 段贏過一直持有，回撤%s；最近 6 段輸了 %d 段。均線換成 %d 到 %d 天，結果從 %s到 %s都有，50 天在 %d 種裡排第 %d，不能當成固定的優勢。' % (ro['yrs'], ro['n'], ro['win'], '每一段都比較小' if ro['dd'] == ro['n'] else '有 %d 段比較小' % ro['dd'], fl, m5['lens'][0]['k'], m5['lens'][-1]['k'], XM(l0['x']), XM(l1['x']), len(m5['lens']), nb),
                  'Starting on the first of every month from June 2012 for %d years each, it beat holding in %d of %d windows, with a smaller drawdown in %s; it lost %d of the latest 6. With averages of %d to %d days the result ranges from %s to %s, and 50 days ranks no. %d of %d, so do not treat it as a fixed edge.' % (ro['yrs'], ro['win'], ro['n'], 'every one' if ro['dd'] == ro['n'] else str(ro['dd']), fl, m5['lens'][0]['k'], m5['lens'][-1]['k'], XE(l0['x']), XE(l1['x']), nb, len(m5['lens'])))]
        hz_ = '50 日均線規則現在%s：收盤 %s，均線 %s。從 2018 年起照規則是 %s、一直持有 %s，差別主要來自大跌時不在場。' % (posz, _U(m5['px']), _U(m5['ma']), XM(ru['x']), XM(ho['x']))
        he_ = 'The 50-day rule is %s: close %s, average %s. Since 2018 it turned 1 into %s against %s for holding, mostly by being out during the big falls.' % (pose, _U(m5['px']), _U(m5['ma']), XE(ru['x']), XE(ho['x']))
        t5 = [dict(c=2, zh='50 日均線', en='50-day average', col='c4')]; lg5 = [['up', '規則持有的期間', 'Rule holding', 'box']]; lp5 = [['up', '規則持有時的價格', 'Price while the rule holds', 'line'], ['k2', '空手時的價格', 'Price while in cash', 'line']]; st5 = dict(pcc=8, pcols={'1': 'up', '0': 'k2'})   # 價格那格照規則持有／空手分色（page.html 的 stc）
        s5 = dict(src='Kraken · CoinMetrics', srce='Kraken · CoinMetrics')
        yrow5 = lambda z, e, x, xh, md, **k: row(z, e, XM(x), ve=XE(x), col='up' if x > xh else 'dn', bar=min(abs(md), 100), bc='k2', **k)
        X['ma50'] = dict(k='ma50', zh='50 日均線策略：倉位和回測', en='50-day average rule: position and back-test', say=_own(items, hz_, he_), **s5,
          modes=[
            dict(mz='資金曲線', me='Equity curve', hz='照規則進出的淨值（%s投入 1）；%s' % (_Y(m5['start']) + ' ', nowz), he='Value of following the rule (1 invested on %s); %s' % (m5['start'], nowe), hs=dict(v=ru['x'], f='x2'), f='x2', log=1, rng=0, p=1, ph=.46, hero=1, rows=m5['rows'], top=t5, leg=lp5,
                 ser=[ser(4, zh='一直持有', en='Buy and hold', col='k2', w=1.4), ser(3, zh='照 50 日均線進出', en='50-day rule', col='c4', w=2, **st5)], refs=[dict(v=1, col='k2', zh='本金', en='Starting value')], **s5),
            dict(mz='進出時點', me='When it trades', hz='收盤離 50 日均線；%s' % nowz, he='Close vs the 50-day average; %s' % nowe, hs=dict(v=m5['gap'], f='pct1'), f='pct1', rng=365, p=1, ph=.56, rows=m5['rows'], top=t5, spans=sp5, marks=mk5,
                 ser=[ser(7, zh='收盤比均線高或低多少', en='Close above or below the average', t='sign', base=0, hi='up', lo='dn', w=1.6)], refs=[dict(v=0, col='k2', solid=1)],
                 leg=lg5 + [['c4', '進場', 'In', 'ring'], ['dn', '出場，標這一趟賺或賠', 'Out, with that trade\'s result', 'ring']],
                 dz='這是什麼：規則每次進場和出場的位置。上格是價格和 50 日均線，綠底是規則持有的期間；下格是收盤比均線高（綠）或低（紅）多少。怎麼看：下格連兩天換邊，隔天收盤就換倉位，所以進出都比轉折晚；最近一年每次出場標了那一趟賺或賠多少（扣掉成本）。要保留的地方：價格貼著均線來回時會連續小賠。這是回測規則的狀態，不是進出建議。',
                 de='What it is: where the rule went in and out. The upper panel shows price and the 50-day average, with green shading while the rule holds; the lower panel shows how far the close is above (green) or below (red) the average. How to read it: two closes on the other side switch the position at the next close, so it always acts after the turn; each exit in the past year shows that trade\'s result after costs. Caveat: when price hovers around the average, small losses add up. This is the state of a back-tested rule, not trading advice.', **s5),
            dict(mz='回撤', me='Drawdown', hz='照規則現在離淨值高點', he='The rule\'s value below its peak', hs=dict(v=ru['dd'], f='pct1'), f='pct1', rng=0, p=1, hero=1, rows=m5['rows'], leg=lp5,
                 ser=[ser(6, zh='一直持有', en='Buy and hold', col='k2', w=1.3), ser(5, zh='照 50 日均線進出', en='50-day rule', col='c4', w=1.9, **st5)], refs=[dict(v=0, col='k2', solid=1)],
                 dz='這是什麼：照規則和一直持有，各自從淨值最高點跌下來多少。怎麼看：越靠近 0 越好；上格價格線綠色是規則持有的時候，灰色是空手，空手時規則的淨值不動。最深時照規則是 %s，一直持有是 %s。要保留的地方：規則也跌過一半以上，不是不會賠。' % (_P0(ru['mdd']), _P0(ho['mdd'])),
                 de='What it is: how far the rule and buy-and-hold have each fallen from their own peak value. How to read it: closer to 0 is better; the price line is green while the rule holds and grey while it is in cash, when its value does not move. At the deepest the rule was down %s and holding %s. Caveat: the rule has also lost more than half; it is not loss-proof.' % (_P0(ru['mdd']), _P0(ho['mdd'])), **s5),
            dict(mz='換起點', me='Other start years', hz='從 2018 年起，照規則的倍數', he='The rule\'s multiple since 2018', hs=dict(v=ru['x'], f='x2'), notag=1,
                 list=dict(rows=[yrow5('%d 年初起' % q['y'], 'From Jan %d' % q['y'], q['x'], q['hold'], q['mdd'], mk=abs(q['hmdd']), nz='一直持有 %s；最深回撤 %s 對 %s' % (XM(q['hold']), _P0(q['mdd']), _P0(q['hmdd'])), ne='Holding %s; deepest drawdown %s vs %s' % (XE(q['hold']), _P0(q['mdd']), _P0(q['hmdd']))) for q in m5['years']]),
                 dz='這是什麼：同一條規則，從不同年份的年初起算，到現在變成幾倍。怎麼看：綠字是贏過一直持有；灰色長條是規則最深跌了多少，細線是一直持有最深跌多少。要保留的地方：每一列都走到現在，現在正好在大跌之後，對一直持有不利；早年價格很低、成交很少，倍數只能參考。',
                 de='What it is: the same rule started at the beginning of different years and run to today. How to read it: green means it beat holding; the grey bar is the rule\'s deepest drawdown and the thin mark is holding\'s. Caveat: every row ends today, right after a big fall, which flatters the rule; early prices were tiny and thinly traded, so those multiples are only indicative.', **s5),
            dict(mz='換天數', me='Other lengths', hz='50 天均線，從 2018 年起的倍數', he='50-day average, multiple since 2018', hs=dict(v=ru['x'], f='x2'), notag=1,
                 list=dict(rows=[yrow5('%d 日均線' % q['k'] + ('（這張圖）' if q['k'] == m5['k'] else ''), '%d-day average' % q['k'] + (' (this chart)' if q['k'] == m5['k'] else ''), q['x'], ho['x'], q['mdd'], mk=abs(ho['mdd']), nz='最深回撤 %s；換手 %d 次' % (_P0(q['mdd']), q['tr']), ne='Deepest drawdown %s; %d switches' % (_P0(q['mdd']), q['tr'])) for q in m5['lens']]),
                 dz='這是什麼：規則不變，只把均線長度換掉，從 %s 到現在變成幾倍（一直持有是 %s）。怎麼看：綠字是贏過一直持有；灰色長條是最深回撤，細線是一直持有的。要保留的地方：差幾天結果就差很多，代表倍數有運氣成分；比較可靠的是回撤：%d 種長度裡 %d 種跌得比一直持有淺。' % (_Y(m5['start']), XM(ho['x']), len(m5['lens']), sum(q['mdd'] > ho['mdd'] for q in m5['lens'])),
                 de='What it is: the same rule with a different average length, from %s to today (holding made %s). How to read it: green means it beat holding; the grey bar is the deepest drawdown and the thin mark is holding\'s. Caveat: a few days\' difference changes the result a lot, so part of the multiple is luck; the drawdown holds up better: %d of %d lengths fell less than holding.' % (m5['start'], XE(ho['x']), sum(q['mdd'] > ho['mdd'] for q in m5['lens']), len(m5['lens'])), **s5)],
          dz='這是什麼：一條很簡單的規則。收盤連兩天在 50 日均線（最近 50 天收盤的平均）上面就持有，連兩天在下面就空手，隔天收盤換手。'
             '怎麼看：上格是價格和 50 日均線，價格線綠色是規則持有的時候、灰色是空手；下格是 %s投入 1 之後的淨值，對照一直持有，用對數座標。其他檢視是進出時點、回撤、換起點和換天數。'
             '要保留的地方：每次換手扣 %.2f%%，沒算稅和空手時的利息；起點剛好在 2017 年高點之後，對規則有利；牛市會跑輸。這是歷史回測，不代表以後，也不是進出建議。' % (_Y(m5['start']) + ' ', m5['fee']),
          de='What it is: a very simple rule. Hold after two closes in a row above the 50-day average (the mean of the last 50 closes), step into cash after two closes below it, and switch at the next close. '
             'How to read it: the upper panel shows price and the 50-day average, with the price line green while the rule holds and grey while in cash; the lower panel is the value of 1 invested on %s against buy-and-hold, on a log scale. The other views show when it trades, drawdowns, other start years and other lengths. '
             'Caveats: %.2f%% is charged per switch; taxes and interest on cash are left out. The start falls just after the 2017 top, which favours the rule, and it lags in bull markets. This is a back-test, not a forecast or trading advice.' % (m5['start'], m5['fee']))
    ys = p.get('yrs')
    if ys and len(ys.get('years') or []) >= 10:   # 逐年表。清單：數字＝年漲跌（正綠負紅）、長條＝年內最深回撤
        Y_ = ys['years']; cur = Y_[-1]; n2 = [y for y in Y_ if y['n'] == 2 and not y['open']]; neg = [y for y in Y_ if y['ret'] < 0 and not y['open']]
        HZ = ['減半那年', '減半後第 1 年', '減半後第 2 年', '減半後第 3 年']; HE = ['Halving year', '1st year after', '2nd year after', '3rd year after']
        yrow = lambda y: row('%d%s' % (y['y'], '（進行中）' if y['open'] else ''), '%d%s' % (y['y'], ' (so far)' if y['open'] else ''), _P0(y['ret']), ve=_P0(y['ret']), col='up' if y['ret'] >= 0 else 'dn', bar=min(abs(y['dd']), 100), bc='k2', mk=abs(med_dd),
                             nz='%s；年內最深 %s（%s → %s）' % (HZ[y['n']] if y['n'] is not None else '第一次減半之前', _P0(y['dd']), _M(y['hi']), _M(y['lo'])), ne='%s; deepest fall %s (%s to %s)' % (HE[y['n']] if y['n'] is not None else 'Before the first halving', _P0(y['dd']), y['hi'][5:], y['lo'][5:]))
        med_dd = sorted(y['dd'] for y in Y_ if not y['open'])[len([y for y in Y_ if not y['open']]) // 2]
        n3 = [y for y in Y_ if y['n'] == 3 and not y['open']]
        hz_ = '今年到 %s %s、年內最深 %s，是減半後第 %d 年。過去減半後第 2 年（%s）全部收跌，第 3 年（%s）全部收漲；只有三輪，是日曆切法。' % (_M(ys['date']), _P0(cur['ret']), _P0(cur['dd']), cur['n'], '、'.join('%d %s' % (y['y'], _P0(y['ret'])) for y in n2), '、'.join('%d %s' % (y['y'], _P0(y['ret'])) for y in n3))
        he_ = 'This year to %s: %s, deepest fall %s; it is the %s year after a halving. Past 2nd years (%s) all closed down, 3rd years (%s) all up; only three cycles, and a calendar cut.' % (ys['date'][5:], _P0(cur['ret']), _P0(cur['dd']), '2nd' if cur['n'] == 2 else '%dth' % cur['n'], ', '.join('%d %s' % (y['y'], _P0(y['ret'])) for y in n2), ', '.join('%d %s' % (y['y'], _P0(y['ret'])) for y in n3))
        X['yrs'] = dict(k='yrs', zh='逐年漲跌和年內回撤', en='Year by year: return and deepest fall', hz='今年到現在（減半後第 %d 年）' % cur['n'], he='This year so far (year %d after the halving)' % cur['n'], hs=dict(v=cur['ret'], f='pct1'),
          list=dict(rows=[yrow(y) for y in reversed(Y_)]),
          say=_own([('收跌的年', 'Down years', '%d 年' % len(neg), '%d' % len(neg), 'neu', '%s；全都是減半後第 2 年。' % '、'.join('%d %s' % (y['y'], _P0(y['ret'])) for y in neg) if all(y['n'] == 2 for y in neg) else '、'.join('%d %s' % (y['y'], _P0(y['ret'])) for y in neg) + '。',
                     '%s; all in the 2nd year after a halving.' % ', '.join('%d %s' % (y['y'], _P0(y['ret'])) for y in neg) if all(y['n'] == 2 for y in neg) else ', '.join('%d %s' % (y['y'], _P0(y['ret'])) for y in neg) + '.'),
                    ('年內回撤', 'Deepest fall within the year', '中位數 %s' % _P0(med_dd), 'Median %s' % _P0(med_dd), 'neu', '就算是收漲的年，年內也常跌掉 30%% 以上：%s。' % '、'.join('%d %s' % (y['y'], _P0(y['dd'])) for y in Y_ if y['ret'] > 0 and y['dd'] <= -30 and not y['open']),
                     'Even up years often fell 30%%+ along the way: %s.' % ', '.join('%d %s' % (y['y'], _P0(y['dd'])) for y in Y_ if y['ret'] > 0 and y['dd'] <= -30 and not y['open']))], hz_, he_),
          dz='這是什麼：每一年 BTC 漲跌多少（上一年最後一天收盤到今年最後一天），和那一年從最高收盤往下最深跌過多少，旁邊標減半後第幾年（減半那年算第 0 年）。'
             '怎麼看：數字是年漲跌，綠漲紅跌；灰色長條是年內最深跌了多少，越長越深，細線是所有完整年份的中位數。今年還沒過完，數字會變。'
             '要保留的地方：一年切一刀是人為的，跨年的大跌會被切成兩段；減半只有四次、完整的只有三輪，「第 2 年收跌」可能只是巧合，只作讀值。',
          de='What it is: how much BTC rose or fell each year (last close of the year before to the last close of the year), how far it fell from that year\'s highest close at its worst, and which year after a halving it was (the halving year counts as 0). '
             'How to read it: the number is the yearly return, green up and red down; the grey bar is the deepest fall within the year, longer meaning deeper, and the thin mark is the median of all full years. This year is not over, so its numbers can still change. '
             'Caveats: cutting at calendar years is arbitrary, so a fall that spans New Year is split in two; there have been four halvings and only three full cycles, so "the 2nd year closes down" may be coincidence. A reading only.')
    mo = p['monthly']
    X['mon'] = dict(k='mon', zh='月度報酬', en='Monthly returns', hz='今年到現在', he='Year to date', hs=dict(v=mo['ytd'], f='pct1'), grid=dict(rows=mo['rows'], stats=mo['stats'], ystat=mo.get('ystat'), month=mo.get('month')),
      dz='這是什麼：每個月月底和上個月月底比漲跌了多少，%d 年起每一年排成一列，用來看某些月份是不是特別容易漲或跌（季節性）。'
         '怎麼看這張圖：每一格是一個月，綠色是漲、紅色是跌，顏色越深幅度越大；加框的是這個月，算到最新收盤。最下面兩列是每個月的中位數（一半的年份比它好、一半比它差），和歷年裡上漲的比例（50%% 以上是綠色）。'
         '要保留的地方：每個月只有十幾個樣本，一兩個極端年份就能改變結論；季節性只描述過去，不能拿來猜這個月或下個月的方向。' % mo['since'],
      de='What it is: how much each month rose or fell from the previous month-end, one row per year since %d, to see whether some months tend to rise or fall (seasonality). '
         'How to read it: each cell is a month, green up and red down, darker for bigger moves; the outlined cell is this month, up to the latest close. The bottom two rows are each month\'s median (half the years did better, half worse) and the share of years it rose (green at 50%% or more). '
         'Caveats: each month has only a dozen or so samples, and one or two extreme years can flip the result; seasonality describes the past and cannot tell you which way this month or the next will go.' % mo['since'])
    bl = o.get('blist')
    if bl and bl.get('items') and bl.get('rows'):   # 2026-12-14 chart-ideas（中文圈轉 Glassnode「九大底部指標亮五盞」）：底部清單，和頂部雷達對稱（pipeline/btm_list.py）
        from say_data import own as _ownb
        YN = lambda v: '—' if v is None else '到' if v else '沒到'; YE = lambda v: '—' if v is None else 'met' if v else 'not met'
        fv = lambda f, v: ('%.2f' % v) if f in ('x2', 'n2') else ('%.1f%%' % v) if f == 'p1' else ('%.3f' % v).replace('-', '−') if f == 'n3' else ('%.1f' % v) if f == 'n1' else '%d' % round(v)
        md_ = lambda d: '%d/%d' % (int(d[5:7]), int(d[8:10])); ym_ = lambda d: d[:7].replace('-', '/')
        brow = lambda x: row(x['zh'], x['en'], x['v'], f=x['f'], col='up' if x['on'] else 'k2',
                             nz='門檻 %s · %s · 2015 %s、2018 %s、2022 %s' % (x['tz'], ('%s 起到了' % md_(x['since'])) if x['on'] and x['since'] else '還沒到', YN(x['at']['2015']), YN(x['at']['2018']), YN(x['at']['2022'])),
                             ne='Line %s · %s · 2015 %s, 2018 %s, 2022 %s' % (x['te'], ('met since %s' % md_(x['since'])) if x['on'] and x['since'] else 'not met', YE(x['at']['2015']), YE(x['at']['2018']), YE(x['at']['2022'])))
        off = [x for x in bl['items'] if not x['on']]; ep = [e for e in bl['eps'] if e['done']]
        epz = '、'.join(ym_(e['start']) + ('–' + ym_(e['end']) if ym_(e['end']) != ym_(e['start']) else '') for e in ep); epe = ', '.join(ym_(e['start']) + ('–' + ym_(e['end']) if ym_(e['end']) != ym_(e['start']) else '') for e in ep)
        ddz = '%.1f%%–%.1f%%' % (min(-e['dd'] for e in ep), max(-e['dd'] for e in ep)) if ep else ''
        an = bl['at_n']; NOF = bl['of']
        hz_ = '八項底部讀數到了 %d 項%s。過去三次週期低點前後 30 天內，分別到過 %d、%d、%d 項。' % (bl['n'], ('，還沒到的是' + '、'.join(x['zh'].split('（')[0] for x in off)) if off else '，全部到了', an['2015'], an['2018'], an['2022'])
        he_ = '%d of eight bottom readings are met%s. Around the last three cycle lows (within 30 days), %d, %d and %d were met.' % (bl['n'], ('; still not met: ' + ', '.join(x['en'].split(' (')[0] for x in off)) if off else ', all of them', an['2015'], an['2018'], an['2022'])
        items_ = [('現在', 'Now', '%d / %d 項' % (bl['n'], NOF), '%d / %d' % (bl['n'], NOF), 'neu',
                   ('還沒到：' + '、'.join('%s（%s）' % (x['zh'].split('（')[0], fv(x['f'], x['v'])) for x in off) + '。') if off else '八項都到了。',
                   ('Not met: ' + ', '.join('%s (%s)' % (x['en'].split(' (')[0], fv(x['f'], x['v'])) for x in off) + '.') if off else 'All eight are met.'),
                  ('過去三次低點', 'Past three lows', '%d、%d、%d 項' % (an['2015'], an['2018'], an['2022']), '%d, %d, %d' % (an['2015'], an['2018'], an['2022']), 'neu',
                   '2015、2018、2022 年低點前後 30 天內到過的項數；2015 年還沒有恐懼貪婪指數，只算七項。', 'Readings met within 30 days of the 2015, 2018 and 2022 lows; Fear & Greed did not exist in 2015, so that one counts seven.')]
        if ep: items_.append(('同一天到 %d 項以上' % bl['n'], '%d+ on one day' % bl['n'], '%d 段' % len(ep), '%d spells' % len(ep), 'neu',
                   '%s，都在週期低點前後；但從第一天算，之後一年內還跌過 %s。' % (epz, ddz), '%s, all around cycle lows; but from the first day, price still fell %s within the next year.' % (epe, ddz)))
        X['blist'] = dict(k='blist', zh='底部清單：八項熊市底部讀數', en='Bottom checklist: eight bear-market bottom readings', f='n0', rows=bl['rows'], p=1, rng=0,
          ser=[ser(2, zh='同一天到了幾項', en='Readings met that day', col='up', fill=1, w=1.1)], refs=[dict(v=bl['n'], col='k2', zh='現在 %d 項' % bl['n'], en='Now %d' % bl['n'])], src='Bitview · alternative.me · {d}', srce='Bitview · alternative.me · {d}',
          modes=[dict(mz='清單', me='Checklist', hz='八項裡現在到了幾項', he='How many of the eight are met', hs=dict(v=bl['n'], f='n0'), list=dict(rows=[brow(x) for x in bl['items']])),
                 dict(mz='每天到了幾項', me='How many each day', hz='同一天到了幾項（2014/11 起）', he='Readings met on each day (since Nov 2014)')],
          say=_ownb(items_, hz_, he_),
          dz='這是什麼：八項常被拿來判斷熊市底部的讀數，放在同一張表：價格低於 200 週均線、價格低於全網平均成本（MVRV 低於 1）、賺錢的幣不到一半、短期持有者平均套 20%% 以上、長期持有者帳面轉賠、週線 RSI 低於 30、礦工收入低於一年平均的一半（Puell）、極度恐懼。門檻都是常用的整數，不是看著過去低點調的。'
             '怎麼看：「清單」每一列是一項，綠色是現在到了，灰色是還沒；小字寫門檻、從哪天起到的，和 2015、2018、2022 三次週期低點前後 30 天內有沒有到過。「每天到了幾項」是 2014 年 11 月起每一天同時到了幾項，上面是價格。'
             '要保留的地方：同一天到很多項的時候都在週期低點前後，但不是最低那天，第一天之後價格還跌過 %s；八項有好幾項都是「價格低於某種成本」，彼此不獨立；只有三輪，只作讀值，不是買點。' % (ddz or '—'),
          de='What it is: eight readings commonly used to call bear-market bottoms, in one table: price below the 200-week average, price below the network\'s average cost (MVRV below 1), under half of supply in profit, short-term holders 20%%+ underwater on average, long-term holders at a paper loss, weekly RSI under 30, miner revenue under half its one-year average (Puell), and extreme fear. The lines are common round numbers, not tuned to past lows. '
             'How to read it: in Checklist each row is one reading, green if met now and grey if not; the small print gives the line, since when it has been met, and whether it was met within 30 days of the 2015, 2018 and 2022 cycle lows. How many each day shows, from November 2014, how many were met on each day, with price above. '
             'Caveats: many met on one day has always come around cycle lows, but not on the lowest day: price still fell %s after the first such day. Several of the eight are all "price below some cost basis", so they are not independent. Only three cycles; a reading, not a buy signal.' % (ddz or '—'))
    grp = lambda zh, en, sz, se, keys: dict(zh=zh, en=en, sz=sz, se=se, charts=[X[k_] for k_ in keys if k_ in X])
    G = [grp('現在的階段', 'Where we are', '熊市、轉換期還是牛市，偏多還是偏空', 'Bear, transition or bull; leaning long or short', ['dawn', 'dawnc', 'stage', 'regime', 'regc', 'ma50', 'wkst', 'wma']),
         grp('估值冷熱', 'Valuation heat', '和過去比，現在算貴還是便宜', 'Rich or cheap against history', ['avgd', 'avgdc', 'hnupl', 'rup', 'rupl', 'aviv', 'mvrvb', 'rrisk', 'pl', 'p6', 'p6v']),
         grp('頂部訊號', 'Top signals', '離頂部有多近；Tidemark 那張頂部和底部都看', 'How close to a top; the Tidemark card covers bottoms too', ['p20', 'radar', 'radarv', 'pi', 'tm', 'tmh']),
         grp('底部訊號', 'Bottom signals', '過去的底部長什麼樣，現在像不像', 'What past bottoms looked like, and whether this resembles one', [k_ for k_ in ['blist', 'lthloss', 'npl365', 'psx', 'cvdd', 'vddm', 'agecost', 'hashr'] if k_ not in ('psx', 'cvdd', 'vddm') or k_ in X]),
         grp('和歷史比', 'Against history', '和前幾輪、和模型比', 'Against past cycles and models', ['cyccmp', 'mvrvh', 'mrsi', 'dd', 'capeff', 'path', 'long', 'mon', 'yrs'])]
    s1 = dw['stats'][k] if k < len(dw['stats']) else {}
    hvs = [dn(h) for h in cy['halvings']] + [dn(cy['next_halving_est'])]
    dial = dict(stage=k, heat=dw['heat'], weeks=dw['stage_weeks'], stages=[[s[0], s[1], s[2], s[3], s[4]] for s in SG], comp=comp, y1=(s1.get('y1') or {}), nweeks=s1.get('weeks'), th=th, hv=hvs,
                rows=[[r[0], r[1], r[3], r[2]] for r in dw['rows'] if r[0] >= hvs[0] and r[1] is not None],
                marks=[[dn(m['date']), m['heat'], m['kind'], yr(m['date'])[2:] + ('頂' if m['kind'] == 'top' else '底'), "'" + yr(m['date'])[2:] + (' top' if m['kind'] == 'top' else ' low')] for m in dw['marks'] if dn(m['date']) >= hvs[0]],
                stats=[[x.get('weeks'), (x.get('y1') or {}).get('med'), (x.get('y1') or {}).get('up')] for x in dw['stats']])
    return G, dial
