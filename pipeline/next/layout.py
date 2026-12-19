# -*- coding: utf-8 -*-
"""卡片怎麼分、放哪一段（2026-12-07 使用者：「全部的視圖全部看一遍，有沒有可以拆開會更合適的，就拆開處理。包含視圖的歸類有沒有需要調整的」）。

拆卡規則（一張卡回答一個問題、只有一個看法）：
  視圖只能是「同一個讀數換個方式看」：換時間範圍、換單位（百分比／金額）、換畫法（分布／地形、2D／3D）、
  換族群（全部／短期／長期）、拆組成、或說明這個讀數需要的調整（例如扣掉老幣、扣掉的量有多大）。
  下面三種拆成自己的卡：
    1 換了讀數本身（分子分母或資料不同）；
    2 自己有一套門檻或回測，會得出和卡片不同的看法；
    3 管的時間長度和卡片不同（短線／中線／長線，見 horizon.py）。
歸類規則：頁＝一個大問題，段＝它底下的小問題，卡放在它的看法真正回答的那一段。

這裡在各頁的卡都建好之後執行（build.py，在讀數和看法之前）：
  SPLITS 把某張卡裡指定的視圖（照視圖名稱 mz 找）搬成一張新卡，插在原卡後面；只有一個視圖的就攤平成單張圖。
  MOVES 把卡搬到別頁、別段。
舊的截圖網址（k＋m）由 page.html 的 MV 對到新卡。新卡的看法在 leans.py、讀數在 reads_*.py、管多久在 horizon.py。"""
import copy

SPLITS = [
    # 美股：「跟漲少、跟跌多」有自己的回測和看法；那斯達克回撤是另一組資料、只當背景
    dict(src='stk', mz=['跟漲少、跟跌多'], k='stkc', zh='BTC 跟那斯達克：跟漲少、跟跌多', en='BTC vs the Nasdaq 100: rising less, falling more'),
    dict(src='stk', mz=['那斯達克歷年回撤', 'BTC 跟著跌多少'], k='ndd', zh='那斯達克回撤和 BTC 跟跌', en='Nasdaq drawdowns and how far BTC follows', nosay=1,
         dz='兩個視圖：那斯達克每一年從高點最深跌了多少；那斯達克再跌時，BTC 同一段時間通常跟著跌多少。只當背景，不指方向。',
         de='Two views: how far the Nasdaq fell from each year\'s high, and how far BTC usually fell over the same stretch when the Nasdaq fell further. Background only; no direction.'),
    # 2026-12-19 chart-ideas：以黃金計價的歷輪回撤換了讀數（BTC÷黃金），自己一張（ideas1219._stk 先加在 stk 上，這裡拆出來）
    dict(src='stk', mz=['以黃金計價的回撤'], k='stkg', zh='以黃金計價的歷輪回撤', en='Bear-market drawdowns priced in gold'),
    # 穩定幣：對美債殖利率是另一組資料（殖利率），自己有相關係數的說法
    dict(src='stab', mz=['對美債殖利率'], k='staby', zh='穩定幣總供給 vs 美債殖利率', en='Stablecoin supply vs the T-bill yield'),
    # 已實現虧損：÷ 一年獲利換了分母，自己有門檻和回測
    dict(src='rloss', mz=['÷ 一年獲利'], k='rlossr', zh='已實現虧損 ÷ 一年已實現獲利', en='Realized Loss ÷ 1-Year Realized Profit'),
    # 波動：暴衝之後是事件回測，看的是之後 90 天，卡片看的是現在隱含和實際差多少
    dict(src='vol', mz=['暴衝之後'], k='volspk', zh='DVOL 暴衝之後', en='After DVOL spikes'),
    # 各幣齡已實現獲利：老幣每日金額是金額不是佔比
    dict(src='agepl', mz=['老幣每日金額'], k='oldpl', zh='老幣每日已實現獲利', en='Old-coin realized profit, daily',
         dz='持有 2 年以上的幣每天實現多少獲利（百萬美元），前面深色的是其中 5 年以上的，圓圈是近一年最大的五天和近 30 天最大的一天。不做 30 天合計、也不是佔比，看的是老幣當天賣出（或搬動）的金額。偶爾有一天幾十億，多半是搬錢包不是賣出（2024/05/28 的 96 億對得上 Mt. Gox 搬幣那天），所以縱軸用開根號刻度。這是依幣齡分，不是依錢包大小，分不出是不是大戶；只作讀值。',
         de='How much profit coins held 2+ years realized each day (in $ millions), with the 5+ year part in front in the darker colour and rings on the five largest days of the past year and the largest of the past 30 days. No 30-day sum and no shares: just the dollar amount old coins sold (or moved) that day. An occasional day of several billion is usually a wallet move, not a sale (the $9.6B on 2024-05-28 matches the day Mt. Gox moved its coins), which is why the axis uses a square-root scale. It sorts by coin age, not wallet size, so it cannot tell whether the seller is a whale. A reading only.'),
    # 各幣齡已實現價格：6–12 與 12–18 個月的交叉是週期訊號（長線），3–6 個月和 1 週–1 個月是反彈的解套壓力（中線）
    dict(src='agecost', mz=['6–12 與 12–18 個月'], k='agex', zh='各幣齡已實現價格交叉', en='Realized Price by Coin Age: the Cross',
         dz='這是什麼：6–12 個月前買的幣和 12–18 個月前買的幣（最後一次移動），兩批人各自的平均成本。怎麼看：較新的一批成本跌到較早一批下面（紅點，往下交叉），代表新買家買得比較便宜，過去幾次都在熊市底部附近；重新翻上去（綠點，往上交叉），大約是主升段的開始。要保留的地方：兩條線是半年到一年半前的買價，比價格落後很多，交叉時價格往往已經走了一段；樣本只有 4 輪，2020 年疫情後還有一次短暫交叉。',
         de='What it is: the average cost of coins bought (last moved) 6–12 months ago and 12–18 months ago. Reading it: the newer group\'s cost falling below the older group\'s (red dots, a cross down) means new buyers paid less, which has come near past bear-market bottoms; crossing back above (green dots, a cross up) has roughly marked the start of the main bull leg. Caveats: both lines are what people paid six to eighteen months ago, so they lag price a long way and price has usually moved by the time they cross; only 4 cycles, plus a brief post-pandemic cross in 2020.'),
]

MOVES = [
    # (卡, 頁, 段, 放在哪張後面；None＝段的最後)
    ('p6', 'cycle', '頂部訊號', 'p20'),        # 頂部三指標：看的是離頂部多近（門檻 80），不是估值冷熱
    ('p6v', 'cycle', '頂部訊號', 'p6'),
    ('agecost', 'lv', '成本線', 'sthgap'),     # 各幣齡已實現價格：哪一批買家的成本在哪，屬於成本線；交叉那張（agex）留在底部訊號
    ('hashr', 'sell', '礦工', 'pcost'),        # Hash Ribbons：礦工有沒有在投降，和礦工那段同一個問題
]

# 2026-12-15 研究庫（使用者看了精簡方案「照建議做」）：回測沒有比任一天好、只當背景、和別張重複、資料太短還沒回測的卡，
# 從原本的段搬到該頁最後一段「研究庫」（group 帶 lab=1）。page.html 把這段收成一列、點了才展開；頁面和日報的偏向張數不算這段（build._qa_tally、brief.py）。
# 資料照每天更新、網址照舊、找圖搜得到。以後的新卡照 README.md「加卡門檻和研究庫」，不符合的直接加進這裡。
LAB = {
    'cycle': ['simd', 'wkst', 'agex', 'wma', 'capeff', 'long', 'mon', 'yrs'],
    'lv': ['bookimb'],
    'sell': ['oldpl', 'qexp'],
    'buy': ['ssro', 'move', 'jpy', 'gliq', 'ndd', 'pmi', 'staby', 'whcorr', 'pr-neg', 'r2y', 'txu', 'stkg'],
    'lev': ['basis3m', 'bfx', 'oieth', 'hlw', 'wiki'],
}
LAB_G = dict(zh='研究庫', en='Research shelf', sz='回測不指方向、只當背景，或資料還太短的圖：照常每天更新，不算進這一頁的偏向張數',
             se='Charts whose backtests show no edge, that are background only, or whose data is still too short: updated daily, not counted in this page\'s lean tally', lab=1)

FLAT = ('mz', 'me', 'o')   # 攤平時不要的欄位
KEEP = ('k', 'zh', 'en', 'modes', 'dz', 'de', 'say', 'src', 'srce', 'hz', 'he', 'hs', '_m')   # 留在原卡、不帶到新卡的欄位


def _find(chapters, k):
    for ch in chapters:
        if ch.get('id') == 'today': continue   # 今天頁放的是複本
        for g in ch.get('groups') or []:
            for i, c in enumerate(g.get('charts') or []):
                if c.get('k') == k and not (c.get('say') or {}).get('copy'): return ch, g, i, c
    return None


def apply(chapters):
    done, miss = [], []
    for s in SPLITS:
        f = _find(chapters, s['src'])
        if not f: miss.append(s['k']); continue
        ch, g, i, c = f
        ms = [m for m in c.get('modes') or [] if isinstance(m, dict) and m.get('mz') in s['mz']]
        if not ms: miss.append(s['k']); continue
        c['modes'] = [m for m in c['modes'] if m not in ms]
        if len(c['modes']) == 1:   # 原卡只剩一個視圖：攤平
            m0 = c.pop('modes')[0]; c.update({k: v for k, v in m0.items() if k not in FLAT and k not in ('dz', 'de')})
        # 檢視原本是「卡片欄位＋檢視欄位」疊起來畫的（page.html 的 SP），新卡先帶卡片上畫圖用的欄位，再蓋上檢視自己的
        n = copy.deepcopy({k: v for k, v in c.items() if k not in KEEP})
        n.update(k=s['k'], zh=s['zh'], en=s['en'])
        if len(ms) == 1:
            m = ms[0]; n.update({k: v for k, v in m.items() if k not in FLAT})
        else:
            n['modes'] = ms
            if s.get('nosay'):   # 檢視自己的讀數併成整張卡一份（reads_*），不然打開時檢視的讀數會蓋掉卡片的看法
                for m in ms: m.pop('say', None)
        if s.get('dz'): n['dz'], n['de'] = s['dz'], s['de']
        n.setdefault('dz', c.get('dz', '')); n.setdefault('de', c.get('de', ''))
        n['split_from'] = s['src']
        g['charts'].insert(i + 1, n); done.append(s['k'])
    moved = []
    for k, cid, gz, after in MOVES:
        f = _find(chapters, k)
        tch = next((x for x in chapters if x.get('id') == cid), None)
        tg = next((x for x in (tch or {}).get('groups') or [] if x.get('zh') == gz), None)
        if not f or not tg: miss.append(k); continue
        ch, g, i, c = f
        if g is tg: continue
        g['charts'].pop(i)
        j = next((x + 1 for x, q in enumerate(tg['charts']) if q.get('k') == after), len(tg['charts'])) if after else len(tg['charts'])
        tg['charts'].insert(j, c); moved.append(k)
    lab = []
    for cid, ks in LAB.items():
        ch = next((x for x in chapters if x.get('id') == cid), None)
        if not ch: continue
        got = []
        for k in ks:
            f = _find([ch], k)
            if not f: miss.append('lab:' + k); continue
            _, g, i, c = f
            g['charts'].pop(i); got.append(c)
        ch['groups'] = [g for g in ch['groups'] if g.get('charts')]
        if got: ch['groups'].append(dict(LAB_G, charts=got)); lab += [c['k'] for c in got]
    return dict(split=done, moved=moved, lab=lab, missing=miss)
