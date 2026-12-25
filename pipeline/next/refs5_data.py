# -*- coding: utf-8 -*-
"""2026-12-07 參考圖調查第一批（使用者：「去Glassnode、CryptoQuant、Coinalyze…看看有沒有什麼圖有價值」→「先做第一批 5 張」）。
五張卡：賣壓頁 qexp（公鑰已公開的供給）、spl（虧損中的轉移量佔比）、svol（現貨成交量）；槓桿頁 basis3m（3 個月年化基差 vs 2 年期美債）、oiq（未平倉量四象限）。
資料：pipeline/bv_spent.py、cz_viz.spot_vol／oi_quad、basis3m.py。看法在 leans.py，管多久在 horizon.py，放哪一段在 sell_data／lev_data 的 grp。
顏色：方向用 up／dn，類別用 c3／c4／c5，參考線 k2。"""
from daily1 import D1, D1s
from say_data import own

ser = lambda c, **k: dict(c=c, **k)
sl = lambda s: s.replace('-', '/')
ym = lambda s: s[:7].replace('-', '/')
p0 = lambda v: ('%+.0f%%' % v).replace('-', '−')
p1 = lambda v: ('%+.1f%%' % v).replace('-', '−')
n0 = lambda v: format(int(round(v)), ',')
wan = lambda v: ('%.1f 萬' % (v / 1e4)).replace('.0 萬', ' 萬')
sw = lambda v: ('−' if v < 0 else '+') + wan(abs(v))
ke = lambda v: ('−' if v < 0 else '+') + ('%.1fK' % (abs(v) / 1e3)).replace('.0K', 'K')


def _na(X, k, zh, en, path, src):
    X[k] = dict(k=k, zh=zh, en=en, na=dict(zh='今天沒有資料：%s（來源 %s）是空的。' % (path, src), en='No data today: %s (source: %s) is empty.' % (path, src)))


def _qwk(x):   # qexp 第 4 個視圖「每週變化」（2026-12-09 加）：同一個讀數換成每週增減，放最後，前面視圖的 m 編號不動
    w = x.get('wk')
    if not w or not w.get('rows'): return []
    top = w['top']; cur = w['cur']
    mk = [dict(d=q['dn'], v=q['v'], col='k2', up=0, zh='%s %s 顆' % (ym(q['d']), sw(q['v'])), en='%s %s BTC' % (q['d'][:7], ke(q['v']))) for q in top[:3]]
    if cur is not None: mk.append(dict(d=w['rows'][-1][0], v=cur, col='dn', up=0, zh='這週 %s 顆' % sw(cur), en='This week %s BTC' % ke(cur)))
    rk = ('2012 年以來 %d 週裡少最多的一週' % w['n']) if w['rank'] == 1 else ('2012 年以來 %d 週裡第 %d 多' % (w['n'], w['rank']))
    rke = ('the largest weekly drop of %d weeks since 2012' % w['n']) if w['rank'] == 1 else ('number %d of %d weeks since 2012' % (w['rank'], w['n']))
    return [dict(mz='每週變化', me='Weekly change', hz='公鑰已公開的幣，每週增減', he='Exposed-key coins, weekly change', f='btc0', rows=w['rows'], p=1, sym=1, hero=0, rng=0, wk=1,
                 ser=[ser(2, zh='每週增減', en='Weekly change', t='bar')], refs=[dict(v=0, col='k2', solid=1)], marks=mk,
                 leg=[['up', '增加', 'Rose', 'box'], ['dn', '減少', 'Fell', 'box'], ['k2', '之前少最多的幾週', 'Largest earlier drops', 'ring']],
                 say=own([('這一週', 'This week', sw(cur) + ' 顆', ke(cur) + ' BTC', 'neu',
                           '最近 7 天%s %s 顆，%s。之前少最多的是 %s。一週少 10 萬顆以上，之前有 %d 次。' % ('少了' if cur < 0 else '多了', wan(abs(cur)), rk, '、'.join('%s %s 顆' % (ym(q['d']), sw(q['v'])) for q in top[:3]), w['n_big']),
                           'The last 7 days %s by %s BTC, %s. The largest earlier drops were %s. A week down 100K BTC or more happened %d times before.' % ('fell' if cur < 0 else 'rose', ke(abs(cur)).lstrip('+'), rke, ', '.join('%s %s BTC' % (q['d'][:7], ke(q['v'])) for q in top[:3]), w['n_big']))],
                         '公鑰已公開的幣這週%s %s 顆，%s；多半是交易所換冷錢包，搬動不等於賣出。' % ('少了' if cur < 0 else '多了', wan(abs(cur)), rk),
                         'Exposed-key coins %s by %s BTC this week, %s; mostly exchanges rotating cold wallets, and moving is not selling.' % ('fell' if cur < 0 else 'rose', ke(abs(cur)).lstrip('+'), rke)),
                 dz='同一條線換成每週增減：從最新一天往回每 7 天一根，不重疊。往下的柱子是那一週有幣搬離公鑰已公開的地址（換到新地址或賣掉）。灰圈是之前少最多的幾週，大多也是交易所或託管整理錢包。只作讀值。',
                 de='The same line as weekly changes: one bar per 7 days counting back from the latest day, not overlapping. A bar below zero means coins left exposed-key addresses that week (to fresh addresses or sold). Grey circles mark the largest earlier drops, most of them also exchanges or custodians reorganizing wallets. A reading only.')]


def build(L, dn, X):
    o = L.get('onchain') or {}; d = L.get('deriv') or {}

    # ── 公鑰已公開的供給 ──
    x = o.get('qexp')
    if x and x.get('rows'):
        rows = [[r[0], r[1], round(r[2] * 1e6), r[3], round(r[4] * 1e6)] for r in x['rows']]
        big = [q for q in x['drops'] if q['v'] <= -150000]
        mk = [dict(d=q['dn'], v=round(rows_v(rows, q['dn'], 2)), col='dn', up=0, zh='%s %s 顆' % (ym(q['d']), sw(q['v'])), en='%s %s BTC' % (q['d'][:7], ke(q['v']))) for q in big[:5]]
        jb = x['jump']; bigv = x.get('big_chg7')
        X['qexp'] = dict(k='qexp', zh='公鑰已公開的供給（量子曝險）', en='Supply with Exposed Public Keys (quantum exposure)', src='Bitview · {d}',
          modes=[dict(mz='數量', me='Amount', hz='公鑰已在鏈上公開的幣', he='Coins whose public key is already on-chain', f='btc0', rows=rows, p=1, npc=1,
                      ser=[ser(2, zh='公鑰已公開的供給', en='Exposed supply', col='c3', w=1.8), ser(4, zh='其中 P2PK（中本聰時代的格式）', en='of which P2PK (Satoshi-era format)', col='c5', w=1.4)],
                      marks=mk, leg=[['dn', '一天少最多的幾次', 'Largest one-day drops', 'ring']]),
                 dict(mz='P2PK', me='P2PK', hz='P2PK（中本聰時代的格式）', he='P2PK (Satoshi-era format)', f='btc0', rows=rows, p=1, npc=1,
                      ser=[ser(4, zh='P2PK 的幣', en='P2PK coins', col='c5', w=1.8)]),
                 dict(mz='佔流通量', me='Share of supply', hz='佔流通量', he='Share of circulating supply', f='p1', rows=rows, p=1, npc=1,
                      ser=[ser(3, zh='佔流通量', en='Share of supply', col='c3', w=1.8)])] + _qwk(x),
          say=own([('這一週', 'This week', sw(x['chg7']) + ' 顆', ke(x['chg7']) + ' BTC', 'warn' if x['pct7'] <= 1 else 'neu',
                    '公鑰已公開的幣 7 天%s %s 顆，2012 年以來只有 %.1f%% 的週比這次少得多。最大的一天是 %s（%s 顆）%s。' % ('少了' if x['chg7'] < 0 else '多了', wan(abs(x['chg7'])), x['pct7'], sl(jb['d']), sw(jb['v']),
                        '，其中持有 10 萬顆以上的地址 7 天 %s 顆：像是交易所或託管把幣搬到新地址，不是賣出' % sw(bigv) if bigv is not None and bigv <= -100000 else ''),
                    'Coins with exposed public keys %s by %s BTC over 7 days; only %.1f%% of weeks since 2012 fell further. The largest day was %s (%s BTC)%s.' % ('fell' if x['chg7'] < 0 else 'rose', ke(abs(x['chg7'])).lstrip('+'), x['pct7'], jb['d'], ke(jb['v']),
                        ', with addresses holding over 100K BTC down %s BTC in 7 days: it looks like an exchange or custodian moving coins to new addresses, not a sale' % ke(bigv) if bigv is not None and bigv <= -100000 else '')),
                   ('P2PK 老幣', 'P2PK coins', sw(x['p2pk_chg7']) + ' 顆', ke(x['p2pk_chg7']) + ' BTC', 'warn' if x['p2pk_rank'] <= 20 else 'neu',
                    'P2PK 是 2009–2010 年挖礦獎勵常用的格式，公鑰直接寫在鏈上，大部分沒動過（含中本聰的幣）。7 天%s %s 顆，%s；現在還有 %s 顆。' % ('少了' if x['p2pk_chg7'] < 0 else '多了', wan(abs(x['p2pk_chg7'])) if abs(x['p2pk_chg7']) >= 1e4 else n0(abs(x['p2pk_chg7'])),
                        ('一週減少這麼多，上一次是 %s 年' % x['p2pk_prev'][:4]) if x.get('p2pk_prev') else '是有紀錄以來最多的一週', wan(x['p2pk'])),
                    'P2PK was the common format for 2009–2010 mining rewards, with the public key written on-chain; most of these coins have never moved (including Satoshi\'s). They %s by %s BTC over 7 days, %s; %s BTC remain.' % ('fell' if x['p2pk_chg7'] < 0 else 'rose', n0(abs(x['p2pk_chg7'])),
                        ('the most in a week since %s' % x['p2pk_prev'][:4]) if x.get('p2pk_prev') else 'the most in any week on record', n0(x['p2pk']))),
                   ('現在', 'Now', wan(x['supply']) + ' 顆', '%.2fM BTC' % (x['supply'] / 1e6), 'neu',
                    '佔流通量 %.1f%%（一年前 %.1f%%）。量子電腦如果哪天能從公鑰推回私鑰，這些幣最先受影響；搬到沒用過的新地址就不再曝險。' % (x['share'], x['share_1y']),
                    '%.1f%% of circulating supply (%.1f%% a year ago). If a quantum computer could ever derive private keys from public keys, these coins would be exposed first; moving them to a fresh address removes the exposure.' % (x['share'], x['share_1y']))],
                  '公鑰已公開的幣 7 天%s %s 顆，P2PK 老幣%s；多半是換到新地址，搬動不等於賣出，不指方向。' % ('少了' if x['chg7'] < 0 else '多了', wan(abs(x['chg7'])), '沒有動' if abs(x['p2pk_chg7']) < 1 else '%s %s 顆' % ('少了' if x['p2pk_chg7'] < 0 else '多了', n0(abs(x['p2pk_chg7'])))),
                  'Exposed-key coins %s by %s BTC in 7 days and P2PK coins by %s BTC; mostly moves to new addresses. Moving is not selling, so no direction.' % ('fell' if x['chg7'] < 0 else 'rose', ke(abs(x['chg7'])).lstrip('+'), n0(abs(x['p2pk_chg7'])))),
          dz='這是什麼：放在「公鑰已經公開」地址裡的幣。比特幣地址平常只露出公鑰的雜湊，花過一次（或用 P2PK、Taproot 這類格式）公鑰就留在鏈上。量子電腦如果能從公鑰推回私鑰，這些幣最先受影響，2026 年 12 月初這是一波下跌的理由之一。'
             '怎麼看：藍線是全部，橘線是其中的 P2PK（第三個視圖單獨放大）（中本聰時代的格式，大多是 2009–2010 年的挖礦獎勵、從沒動過）。線往下掉，是有人把幣搬到沒用過的新地址（不再曝險）或賣掉；圓圈是一天少最多的幾次。'
             '要保留的地方：這是地址層級的資料，交易所和託管整理錢包就會讓它一天變動幾十萬顆（2026/12/06 少 30 萬顆，幾乎都是一個持有 10 萬顆以上的地址搬走）；搬動分不出是換地址還是賣出，所以這張只說明有沒有在搬，不指方向。只作讀值。',
          de='What it is: coins held in addresses whose public key is already visible on-chain. Normally an address shows only a hash of the public key; once it has spent (or uses formats such as P2PK or Taproot), the key stays on-chain. If quantum computers could derive private keys from public keys, these coins would be exposed first, and in early December 2026 that fear was one of the reasons given for a sell-off. '
             'How to read it: the blue line is the total and the orange line the P2PK part (enlarged on its own in the third view) (the Satoshi-era format, mostly 2009–2010 mining rewards that have never moved). A falling line means coins are moving to fresh addresses (no longer exposed) or being sold; circles mark the largest one-day drops. '
             'Caveats: this is address-level data, so an exchange or custodian reorganizing wallets can move it by hundreds of thousands of BTC in a day (300K BTC on 2026-12-06, almost all from one address holding over 100K BTC). A move cannot tell a new address from a sale, so the chart shows whether coins are moving, not direction. A reading only.')
    else: _na(X, 'qexp', '公鑰已公開的供給（量子曝險）', 'Supply with Exposed Public Keys (quantum exposure)', 'onchain.qexp', 'Bitview')

    # ── 虧損中的轉移量佔比 ──
    x = o.get('spl')
    if x and x.get('rows'):
        s, s25, b = x['st'], x['st25'], x['base']
        mk = [dict(d=e['dn'], v=e['v'], col='k2' if e['r90'] is None else 'up' if e['r90'] > 0 else 'dn', up=1, zh='%s %s' % (ym(e['d']), '…' if e['r90'] is None else p0(e['r90'])), en='%s %s' % (e['d'][:7], '…' if e['r90'] is None else p0(e['r90']))) for e in x['ev'] if e['d'] < '2025-01-01' or e['r90'] is None]
        X['spl'] = dict(k='spl', zh='虧損中的轉移量佔比（Transfer Volume in Loss）', en='Share of Transfer Volume in Loss', hz='7 天花出去的幣裡，虧本花出的佔比', he='Share of coins spent at a loss, 7-day total',
          f='p1', rows=x['rows'], p=1, npc=1, src='Bitview · {d}', hero=len(D1s(x['rows'], 3)),
          ser=D1s(x['rows'], 3) + [ser(2, zh='虧本花出的佔比（7 天）', en='Spent at a loss (7 days)', col='dn', w=1.6)],
          refs=[dict(v=50, col='k2', solid=1, zh='50%：虧本和獲利一樣多', en='50%: as many coins spent at a loss as in profit')],
          marks=mk, leg=[['up', '越過門檻後 90 天較高', 'Higher 90 days after crossing', 'ring'], ['dn', '90 天後較低', 'Lower 90 days later', 'ring']],
          say=own([('現在', 'Now', '%.1f%%' % x['v'], '%.1f%%' % x['v'], 'warn' if x['pct'] >= 95 else 'neu',
                    '7 天花出去的幣裡，%.1f%% 是以低於上次移動時的價格花出（虧損：獲利 ＝ %.2f：1）；2012 年以來第 %.1f 百分位，30 天前 %.1f%%。最高是 %s 的 %.1f%%。' % (x['v'], x['ratio'], x['pct'], x['v30'], sl(x['hi']['d']), x['hi']['v']),
                    '%.1f%% of coins spent over 7 days moved below the price they last moved at (loss to profit %.2f:1), the %.1f percentile since 2012, against %.1f%% thirty days ago. The high was %.1f%% on %s.' % (x['v'], x['ratio'], x['pct'], x['v30'], x['hi']['v'], x['hi']['d'])),
                   ('越過 %d%% 之後' % x['th'], 'After crossing %d%%' % x['th'], '%d / %d' % (s['up'], s['n']), '%d / %d' % (s['up'], s['n']), 'neu',
                    '過去 %d 次越過門檻，90 天後 %d 次較高、中位數 %s，期間最深再跌的中位數 %s；任一天 %d%% 較高。2025 年以後 %d 次裡只有 %d 次較高。高讀數代表虧本賣的人多，不是底部訊號。' % (s['n'], s['up'], p0(s['med']), p0(x['worst']['med']), b['upp'], s25['n'], s25['up']),
                    'Of %d past crossings, %d were higher 90 days later (median %s), with a median further drop of %s along the way; any day: %d%%. Since 2025 only %d of %d were higher. High readings mean many sellers are at a loss; they are not a bottom signal.' % (s['n'], s['up'], p0(s['med']), p0(x['worst']['med']), b['upp'], s25['up'], s25['n'])),
                   ('基準變了', 'A higher baseline', '%.1f%%' % x['med_25'], '%.1f%%' % x['med_25'], 'neu',
                    '2025 年以後的中位數是 %.1f%%，之前是 %.1f%%：ETF、託管和交易所搬幣也算「花出」，高價買進的機構一搬就算虧本，整體往上墊。和過去比要看相對位置。' % (x['med_25'], x['med_pre25']),
                    'The median since 2025 is %.1f%%, against %.1f%% before: ETF, custody and exchange moves also count as spending, and coins bought high count as a loss when moved, lifting the whole series. Compare relative levels.' % (x['med_25'], x['med_pre25']))],
                  '7 天花出去的幣有 %.1f%% 是虧本花出，2012 年以來第 %.1f 百分位；虧本賣的人很多，但過去高讀數之後漲跌各半，不是底部訊號。' % (x['v'], x['pct']),
                  '%.1f%% of coins spent over 7 days moved at a loss, the %.1f percentile since 2012: many sellers are underwater, but past high readings were followed by rises and falls in about equal measure, so it is not a bottom signal.' % (x['v'], x['pct'])),
          dz='這是什麼：每天被花出去（鏈上轉移）的幣，比較它這次和上一次移動時的價格：這次比較低就是虧本花出。算的是顆數不是金額，7 天合計後的佔比。Glassnode 的 Transfer Volume in Profit／Loss 是同一個算法。'
             '怎麼看：紅線越高，虧本賣的人越普遍；50%% 是虧本和獲利一樣多。圓圈是越過 %d%% 的時候，綠的是 90 天後較高、紅的是較低（2025 年以後的不標，太密）。和「已實現損益比」不同：那張算金額，這張算有多少顆。'
             '要保留的地方：交易所、託管、ETF 自己搬幣也算花出，2025 年以後整條線往上墊；高讀數之後常常還有一段跌（過去事件期間最深再跌的中位數 %s）。只作讀值。' % (x['th'], p0(x['worst']['med'])),
          de='What it is: for every coin spent (moved on-chain) each day, compare the price now with the price when it last moved; lower now means spent at a loss. It counts coins, not dollars, as a share of the 7-day total. Glassnode\'s Transfer Volume in Profit/Loss uses the same method. '
             'How to read it: the higher the red line, the more widespread loss selling is; 50%% means equal amounts. Circles mark crossings above %d%%: green if price was higher 90 days later, red if lower (those since 2025 are left off, as they cluster). Unlike the realized profit/loss ratio, which is in dollars, this counts coins. '
             'Caveats: exchange, custody and ETF internal moves also count, which has lifted the whole series since 2025; high readings were often followed by further falls (median further drop %s). A reading only.' % (x['th'], p0(x['worst']['med'])))
    else: _na(X, 'spl', '虧損中的轉移量佔比（Transfer Volume in Loss）', 'Share of Transfer Volume in Loss', 'onchain.spl', 'Bitview')

    # ── 現貨成交量 ──
    x = d.get('svol')
    if x and x.get('rows'):
        s = x['st']; bad = x['bad']; pk = x['peak']
        mk = [dict(d=e['dn'], v=e['v'], col='k2' if e['r90'] is None else 'up' if e['r90'] > 0 else 'dn', up=1, zh='%s %s' % (ym(e['d']), '…' if e['r90'] is None else p0(e['r90'])), en='%s %s' % (e['d'][:7], '…' if e['r90'] is None else p0(e['r90']))) for e in x['ev']]
        X['svol'] = dict(k='svol', zh='現貨成交量（Spot Volume）', en='Spot Volume', hz='今天是過去一年中位數的幾倍', he='Today versus the past year\'s median',
          f='x2', rows=x['rows'], p=1, npc=1, src='Binance · Coinalyze · {d}', link=x.get('link'),
          ser=[ser(2, zh='成交量 ÷ 一年中位數', en='Volume ÷ 1-year median', col='c3', w=1.3)],
          refs=[dict(v=1, col='k2', solid=1, zh='1 倍：平常', en='1×: normal'), dict(v=x['th'], col='k2', zh='%d 倍：爆量' % x['th'], en='%d×: a volume spike' % x['th'])],
          marks=mk, leg=[['up', '跌勢裡爆量，90 天後較高', 'Spike in a fall, higher 90 days later', 'ring'], ['dn', '90 天後較低', 'Lower 90 days later', 'ring']],
          say=own([('最近 14 天最大', 'Largest in 14 days', '%.1f 倍' % pk['v'], '%.1f×' % pk['v'], 'warn' if pk['v'] >= x['th'] else 'neu',
                    '%s 現貨成交量是過去一年中位數的 %.1f 倍；今天 %.2f 倍（%s 顆），2020 年以來第 %d 百分位。30 天內最低 %.2f 倍。' % (sl(pk['d']), pk['v'], x['v'], n0(x['vol']), x['pct'], x['low30']),
                    'On %s spot volume reached %.1f times its past-year median; today %.2f× (%s BTC), the %d percentile since 2020. The 30-day low was %.2f×.' % (pk['d'], pk['v'], x['v'], n0(x['vol']), x['pct'], x['low30'])),
                   ('跌勢裡的爆量', 'Spikes in a fall', '%d / %d' % (s['up'], s['n']), '%d / %d' % (s['up'], s['n']), 'neu',
                    '30 天跌 %d%% 以上、成交量到 %d 倍的日子，過去 %d 次 90 天後 %d 次較高、中位數 %s；但 %s。任一天 %d%% 較高。爆量是恐慌賣出被接走，不保證是底。' % (-x['dd'], x['th'], s['n'], s['up'], p0(s['med']),
                        '、'.join('%s 之後 90 天內又跌 %s' % (ym(e['d']), p0(e['low90'])) for e in bad) if bad else '期間都沒有再大跌', x['base']['up']),
                    'Days with a 30-day fall of %d%%+ and volume at %d×: %d of %d were higher 90 days later (median %s); but %s. Any day: %d%%. A spike is panic selling being absorbed, not a guaranteed bottom.' % (-x['dd'], x['th'], s['up'], s['n'], p0(s['med']),
                        '; '.join('after %s price fell another %s within 90 days' % (e['d'][:7], p0(e['low90'])) for e in bad) if bad else 'none fell much further', x['base']['up']))],
                  '現貨成交量 %s 衝到過去一年中位數的 %.1f 倍，和 2020/03、2022/11 同一級；跌勢裡的爆量過去 %d 次有 %d 次 90 天後較高，但也有 %d 次又跌 20%% 以上。' % (sl(pk['d']), pk['v'], s['n'], s['up'], len(bad)),
                  'Spot volume hit %.1f times its past-year median on %s, in the same league as March 2020 and November 2022; of %d past spikes in a fall, %d were higher 90 days later, but %d fell another 20%%+.' % (pk['v'], pk['d'], s['n'], s['up'], len(bad))),
          dz='這是什麼：Binance（BTC/USDT）和 Coinbase（BTC/USD）兩大現貨交易所每天成交多少顆，除以自己過去一年的中位數。Glassnode、CryptoQuant、K33 都用它看投降和枯竭：大跌時爆量，代表恐慌賣出有人接；長期很低，代表沒人想動。'
             '怎麼看：1 倍是平常，%d 倍以上是爆量；圓圈是跌勢裡（30 天跌 %d%% 以上）的爆量，綠的是 90 天後較高、紅的是較低。'
             '要保留的地方：只有兩家交易所，不含其他現貨和 ETF；Binance 2022/07 到 2023/03 零手續費，那段量偏大。爆量之後不一定是底，過去 %d 次裡有 %d 次 90 天內又跌 20%% 以上。只作讀值。' % (x['th'], -x['dd'], s['n'], len(bad)),
          de='What it is: daily spot volume in BTC on Binance (BTC/USDT) and Coinbase (BTC/USD), divided by its own median over the past year. Glassnode, CryptoQuant and K33 all use volume to read capitulation and exhaustion: a spike in a sharp fall means panic selling is being absorbed; a long stretch of very low volume means nobody wants to move. '
             'How to read it: 1× is normal and %d× or more is a spike; circles mark spikes during a fall (30 days down %d%% or more), green if price was higher 90 days later, red if lower. '
             'Caveats: only two venues, no other spot exchanges or ETFs; Binance ran zero fees from July 2022 to March 2023, inflating that stretch. A spike is not always the bottom: %d of %d past cases fell another 20%%+ within 90 days. A reading only.' % (x['th'], -x['dd'], len(bad), s['n']))
    else: _na(X, 'svol', '現貨成交量（Spot Volume）', 'Spot Volume', 'deriv.svol', 'Binance · Coinalyze')

    # ── 3 個月年化基差 vs 2 年期美債 ──
    x = d.get('basis3m')
    if x and x.get('rows'):
        lr = x['runs']; done = [r for r in lr if not r['open'] and r['days'] >= 100]
        sp = [dict(a=dn(r['a']), b=dn(r['b']), col='dn', op=.1) for r in lr]
        X['basis3m'] = dict(k='basis3m', zh='3 個月年化基差 vs 2 年期美債', en='3-Month Annualized Basis vs the 2-Year Treasury', hz='3 個月年化基差（7 日平均）', he='3-month annualized basis (7-day average)',
          f='p1', rows=x['rows'], p=1, npc=1, src='Binance · U.S. Treasury · {d}', spans=sp, dom=[-2, 20], hero=len(D1s(x['rows'], 4)),
          ser=D1s(x['rows'], 4) + [ser(2, zh='3 個月年化基差', en='3-month annualized basis', col='c3', w=1.7), ser(3, zh='2 年期美債殖利率', en='2-year Treasury yield', col='c5', w=1.3, dash='5 4')],
          refs=[dict(v=0, col='k2', solid=1)],
          leg=[['dn', '基差低於美債 60 天以上', 'Basis below the yield for 60+ days', 'box']],
          say=own([('現在', 'Now', '%.1f%%' % x['v'], '%.1f%%' % x['v'], 'warn' if x['below'] else 'neu',
                    '買現貨、賣 3 個月期貨，一年大約賺 %.1f%%；2 年期美債 %.2f%%，%s %.1f 個百分點，已經 %d 天。30 天前 %.1f%%，近一年在 %.1f%% 到 %.1f%%。' % (x['v'], x['y2'], '低' if x['below'] else '高', abs(x['spread']), x['run'], x['v30'], x['lo365'], x['hi365']),
                    'Buying spot and selling a 3-month future earns about %.1f%% a year; the 2-year Treasury pays %.2f%%, so the basis is %.1f points %s, for %d days. It was %.1f%% thirty days ago and %.1f–%.1f%% over the past year.' % (x['v'], x['y2'], abs(x['spread']), 'below' if x['below'] else 'above', x['run'], x['v30'], x['lo365'], x['hi365'])),
                   ('低於美債的時期', 'Stretches below the yield', '%d 段' % len(lr), '%d stretches' % len(lr), 'neu',
                    '%s 起，基差低於美債 60 天以上 %d 段：%s。%s低於美債的日子 90 天後 %d%% 較高、中位數 %s；高於美債 %d%%、%s，差別不大。' % (ym(x['since']), len(lr), '、'.join('%s–%s（%d 天）' % (ym(r['a']), '現在' if r['open'] else ym(r['b']), r['days']) for r in lr),
                        ('超過 100 天的 %d 段結束後 90 天都較高（%s），只有 %d 次。' % (len(done), '、'.join(p0(r['r90']) for r in done if r['r90'] is not None), len(done))) if done else '', x['below90']['upp'], p0(x['below90']['med']), x['above90']['upp'], p0(x['above90']['med'])),
                    'Since %s the basis sat below the yield for 60+ days %d times: %s. %sDays below the yield were higher 90 days later %d%% of the time (median %s), against %d%% (%s) above it: little difference.' % (x['since'][:7], len(lr), '; '.join('%s to %s (%d days)' % (r['a'][:7], 'now' if r['open'] else r['b'][:7], r['days']) for r in lr),
                        ('Both stretches over 100 days were followed by gains 90 days after they ended (%s), only %d cases. ' % (', '.join(p0(r['r90']) for r in done if r['r90'] is not None), len(done))) if done else '', x['below90']['upp'], p0(x['below90']['med']), x['above90']['upp'], p0(x['above90']['med'])))],
                  '3 個月年化基差 %.1f%%，比 2 年期美債%s %.1f 個百分點：%s' % (x['v'], '低' if x['below'] else '高', abs(x['spread']), '套利還不如買美債，機構做多的意願偏低。' if x['below'] else '套利只比美債多一點，做多 BTC 的需求不熱。' if x['spread'] < 2 else '期貨溢價高，做多的需求熱。'),
                  'The 3-month annualized basis is %.1f%%, %.1f points %s the 2-year Treasury: %s' % (x['v'], abs(x['spread']), 'below' if x['below'] else 'above', 'the carry trade pays less than Treasuries and institutional appetite for long BTC is low.' if x['below'] else 'carry barely beats Treasuries, so demand for long BTC is lukewarm.' if x['spread'] < 2 else 'futures carry a rich premium; demand for longs is hot.')),
          dz='這是什麼：季度期貨比現貨貴多少，換算成一年的報酬率，固定在 3 個月到期。買現貨、賣期貨放到到期就能賺這個差（基差交易，ETF 流入有一部分是這種套利）。和 2 年期美債比：低於美債時，這種套利還不如買美債，機構做多 BTC 的意願偏低。Glassnode 2026 年 8 月指出基差低於美債已經 157 天，紀錄上只有 2022/08–2023/01 那段更長，結束在週期底部。'
             '怎麼看：藍線是基差（7 日平均），橘色虛線是 2 年期美債殖利率；紅色底色是基差低於美債 60 天以上的時期。和「期貨基差曲線」那張不同：那張只有今天各個到期日，這張是 3 個月那一點的歷史。'
             '要保留的地方：只用 Binance 的 USDT 本位季度合約，和 CME、其他交易所會差一點；2021–2023 年常常只有一個季度合約，用離 90 天最近的那個。期貨每天的檔隔天才公開，最新一天通常晚一天。2021 年基差曾到 ' + '%.0f' % x['hi']['v'] + '%，縱軸截在 20%。只有兩段夠長的低於美債時期可以比。只作讀值。',
          de='What it is: how much more a quarterly future costs than spot, expressed as an annual return at a constant 3-month maturity. Buying spot and selling the future earns that spread at expiry (the basis trade, part of what drives ETF inflows). Against the 2-year Treasury: when the basis is lower, the trade pays less than Treasuries and institutional appetite for long BTC is low. In August 2026 Glassnode noted the basis had been below the 2-year yield for 157 days, with only the August 2022 to January 2023 stretch longer on record, ending at the cycle low. '
             'How to read it: the blue line is the basis (7-day average) and the orange dashed line the 2-year Treasury yield; red shading marks stretches of 60+ days below the yield. Unlike the futures basis curve card, which shows today\'s expiries only, this is the history of the 3-month point. '
             'Caveats: Binance USDT-margined quarterlies only, so it differs slightly from CME and other venues; in 2021–2023 there was often only one quarterly contract, and the one nearest 90 days is used. Daily futures files are published the next day, so the latest reading is usually a day behind. The basis reached ' + '%.0f' % x['hi']['v'] + '% in 2021; the axis is cut at 20%. Only two long below-yield stretches to compare. A reading only.')
    else: _na(X, 'basis3m', '3 個月年化基差 vs 2 年期美債', '3-Month Annualized Basis vs the 2-Year Treasury', 'deriv.basis3m', 'Binance')

    # ── 未平倉量四象限 ──
    x = d.get('oiq')
    if x and x.get('rows'):
        Q, QE, qs, b = x['names'], x['names_en'], x['quads'], x['base']; QC = ['up', 'c3', 'c4', 'dn']; f = x['fst']
        mk = [dict(d=e['dn'], v=e['px'], on=0, col='c5', up=0, zh='%s 去槓桿' % ym(e['d']), en='%s flush' % e['d'][:7]) for e in x['flush']]
        rws = [[r[0], r[1], r[2], r[3], r[4]] for r in x['rows']]
        X['oiq'] = dict(k='oiq', zh='未平倉量四象限：誰在推價格', en='Open Interest quadrants: who is moving price', src='Coinalyze · {d}', link=x.get('link'),
          hs=dict(v=Q[x['q']], ve=QE[x['q']], f='txt'),
          modes=[dict(mz='四象限', me='Quadrants', hz='BTC 價格（顏色＝近 30 天屬於哪一格）', he='BTC price (colour = the quadrant of the past 30 days)', f='usd0', rows=rws, p=None, one=1, kw=0, hero=0, hs=dict(v=Q[x['q']], ve=QE[x['q']], f='txt'),
                      ser=[ser(1, zh='BTC 價格', en='BTC price', t='cat', cc=2, cols=QC, w=2, names=[[Q[i], QE[i]] for i in range(4)])], marks=mk,
                      leg=[[QC[i], '%s（90 天後 %d%% 較高）' % (Q[i], qs[i]['upp']), '%s (higher 90 days later %d%%)' % (QE[i], qs[i]['upp']), 'line'] for i in range(4)] + [['c5', '全面去槓桿', 'Full deleveraging', 'ring']]),
                 dict(mz='未平倉 30 天變化', me='30-day change in open interest', hz='未平倉量 30 天變化', he='Open interest, 30-day change', f='pct1', rows=rws, p=1, npc=1,
                      ser=[ser(3, zh='未平倉 30 天變化', en='OI 30-day change', t='sign', base=0, w=1.5), ser(4, hide=1, zh='價格 30 天變化', en='Price 30-day change', f='pct1')], refs=[dict(v=0, col='k2', solid=1)])],
          say=own([('現在', 'Now', Q[x['q']], QE[x['q']], 'down' if x['q'] in (0, 3) else 'up',
                    '近 30 天價格 %s、未平倉量（顆）%s，已經 %d 天在這一格。%s' % (p1(x['px30']), p1(x['oi30']), x['run'], '跌的時候倉位反而增加，是新的空單在進場（也有多單在攤平），槓桿沒有洗掉。' if x['q'] == 3 else '漲的時候倉位跟著增加，是新的多單在追。' if x['q'] == 0 else '倉位在減少，是空單回補推高價格。' if x['q'] == 1 else '倉位在減少，是多單被清算或停損。'),
                    'Over 30 days price is %s and open interest (in BTC) %s, %d days in this quadrant. %s' % (p1(x['px30']), p1(x['oi30']), x['run'], 'Positions grew while price fell: new shorts are entering (and some longs averaging down), so leverage has not been flushed.' if x['q'] == 3 else 'Positions grew with price: new longs are chasing.' if x['q'] == 0 else 'Positions are shrinking: short covering is lifting price.' if x['q'] == 1 else 'Positions are shrinking: longs are being liquidated or stopped out.')),
                   ('各格之後', 'What followed each', '%d%%／%d%%' % (qs[x['q']]['upp'], b['upp']), '%d%% / %d%%' % (qs[x['q']]['upp'], b['upp']), 'neu',
                    '%s 起，「%s」的日子 90 天後 %d%% 較高、中位數 %s；任一天 %d%%、%s。倉位增加的兩格（新多單、新空單）都比較弱，倉位減少的兩格（空單回補 %d%%、多單被清 %d%%）比較好。' % (ym(x['from_']), Q[x['q']], qs[x['q']]['upp'], p0(qs[x['q']]['med']), b['upp'], p0(b['med']), qs[1]['upp'], qs[2]['upp']),
                    'Since %s, "%s" days were higher 90 days later %d%% of the time (median %s), against %d%% (%s) for any day. Both quadrants where positions grow (new longs, new shorts) were weaker; the two where they shrink (short covering %d%%, long liquidation %d%%) did better.' % (x['from_'][:7], QE[x['q']], qs[x['q']]['upp'], p0(qs[x['q']]['med']), b['upp'], p0(b['med']), qs[1]['upp'], qs[2]['upp'])),
                   ('全面去槓桿', 'Full deleveraging', '%d / %d' % (f['up'], f['n']), '%d / %d' % (f['up'], f['n']), 'neu',
                    '未平倉一天少 %d%% 以上、資金費率不是正的：%s，90 天後 %d 次較高。近 30 天最大的單日減少是 %s 的 %s（資金費率 %s），還沒到。' % (-x['th'], '、'.join('%s（%s）' % (ym(e['d']), '…' if e['r90'] is None else p0(e['r90'])) for e in x['flush']), f['up'], sl(x['drop30']['d']), p1(x['drop30']['v']), '正' if x['drop30']['f'] > 0 else '負'),
                    'Open interest down %d%%+ in a day with funding not positive: %s; %d were higher 90 days later. The largest one-day drop in the past 30 days was %s on %s (funding %s), short of that.' % (-x['th'], ', '.join('%s (%s)' % (e['d'][:7], '…' if e['r90'] is None else p0(e['r90'])) for e in x['flush']), f['up'], p1(x['drop30']['v']), x['drop30']['d'], 'positive' if x['drop30']['f'] > 0 else 'negative'))],
                  '近 30 天價格 %s、未平倉 %s：%s；過去這一格之後 90 天 %d%% 較高（任一天 %d%%）。' % (p1(x['px30']), p1(x['oi30']), '跌的時候倉位反而增加，槓桿還沒洗掉' if x['q'] == 3 else Q[x['q']], qs[x['q']]['upp'], b['upp']),
                  'Over 30 days price is %s and open interest %s: %s; this quadrant was higher 90 days later %d%% of the time (any day %d%%).' % (p1(x['px30']), p1(x['oi30']), 'positions grew into the fall, so leverage has not been flushed' if x['q'] == 3 else QE[x['q']].lower(), qs[x['q']]['upp'], b['upp'])),
          dz='這是什麼：把近 30 天價格和未平倉量（換成顆）的變化放進四格：價漲倉增＝新多單進場、價漲倉減＝空單回補、價跌倉減＝多單被清、價跌倉增＝新空單進場。Coinalyze、CryptoQuant 的分析師都用這個看「是誰在推價格」。另外標出「全面去槓桿」的日子：未平倉一天少 %d%% 以上、資金費率不是正的，例如 2026/02/06。'
             '怎麼看：價格線的顏色就是那天屬於哪一格（圖例寫著各格之後 90 天較高的比例），橘圈是全面去槓桿。第二個視圖是未平倉量的 30 天變化。'
             '要保留的地方：未平倉量是 7 家交易所 11 個永續合約，合約陸續上線，長期增加有一部分是新合約；各格的回測是逐日算的，相鄰的日子高度重疊，實際獨立的次數少得多。只作讀值。' % -x['th'],
          de='What it is: the 30-day change in price and in open interest (in BTC) placed in four quadrants: price up, OI up = new longs; price up, OI down = short covering; price down, OI down = long liquidation; price down, OI up = new shorts. Analysts at Coinalyze and CryptoQuant use it to see who is moving price. It also marks full deleveraging days, with open interest down %d%%+ in a day and funding not positive; 2026-02-06 was one. '
             'How to read it: the price line takes the colour of each day\'s quadrant (the legend shows how often each was higher 90 days later), and orange circles mark full deleveraging. The second view is the 30-day change in open interest. '
             'Caveats: open interest covers 11 perpetuals on 7 venues, added over time, so part of the long-run rise is new contracts; the quadrant backtest is daily, so neighbouring days overlap heavily and there are far fewer independent cases. A reading only.' % -x['th'])
    else: _na(X, 'oiq', '未平倉量四象限：誰在推價格', 'Open Interest quadrants: who is moving price', 'deriv.oiq', 'Coinalyze')


def rows_v(rows, d, c):
    """rows 裡最接近 d 那一列的第 c 欄"""
    r = min(rows, key=lambda r: abs(r[0] - d)); return r[c]
