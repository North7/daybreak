# -*- coding: utf-8 -*-
"""卡片怎麼分、放哪一段（2026-12-07 使用者：「全部的視圖全部看一遍，有沒有可以拆開會更合適的，就拆開處理。包含視圖的歸類有沒有需要調整的」）。

拆卡規則（一張卡回答一個問題、只有一個看法）：
  視圖只能是「同一個讀數換個方式看」：換時間範圍、換單位（百分比／金額）、換畫法（分布／地形、2D／3D）、
  換族群（全部／短期／長期）、拆組成、或說明這個讀數需要的調整（例如扣掉老幣、扣掉的量有多大）。
  下面三種拆成自己的卡：
    1 換了讀數本身（分子分母或資料不同）；
    2 自己有一套門檻或回測，會得出和卡片不同的看法；
    3 管的時間長度和卡片不同（短線／中線／長線，見 horizon.py）。
合併（MERGES，2026-12-22）：看法一樣、只差畫法或組成的卡，建站最後收成同一張卡的檢視。
歸類規則：頁＝一個大問題，段＝它底下的小問題，卡放在它的看法真正回答的那一段。

這裡在各頁的卡都建好之後執行（build.py，在讀數和看法之前）：
  SPLITS 把某張卡裡指定的視圖（照視圖名稱 mz 找）搬成一張新卡，插在原卡後面；只有一個視圖的就攤平成單張圖。
  MOVES 把卡搬到別頁、別段。
舊的截圖網址（k＋m）由 page.html 的 MV 對到新卡。新卡的看法在 leans.py、讀數在 reads_*.py、管多久在 horizon.py。"""
import copy

SPLITS = [
    # 美股：「跟漲少、跟跌多」有自己的回測和看法；那斯達克回撤是另一組資料、只當背景
    dict(src='stk', mz=['跟漲少、跟跌多', '漲跌 Beta 差'], names=[('跟到多少（60 日）', 'Capture (60 sessions)'), ('漲跌 Beta 差（120 日）', 'Beta gap (120 sessions)')], k='stkc', zh='BTC 跟那斯達克：跟漲少、跟跌多', en='BTC vs the Nasdaq 100: rising less, falling more'),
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
    # 2026-12-22 整體檢視（使用者「全部照做」）：兩張「月收盤亮綠柱」各自有門檻和回測、等月底才算數，和原卡（CVDD 地板、MVRV 估值帶）不是同一個問題，合成一張
    dict(src='cvdd', mz=['月線綠柱'], more=[('mvrvb', '月線 Z')], names=[('CVDD', 'CVDD'), ('MVRV Z', 'MVRV Z')], k='mbars', zh='月收盤底部訊號：這個月亮綠柱了嗎', en='Month-end bottom signals: has a green bar lit?'),
    # 「損失地板」問的是價格跌到哪裡；「常動的幣虧多少」問的是現在有多痛，有自己的 92.5% 線和回測
    dict(src='floors', mz=['常動的幣虧多少', '常動的資金虧多少'], names=[('幣（顆數）', 'Coins'), ('資金（買進成本）', 'Capital (at cost)')], k='awloss', zh='常動的幣虧多少', en='Awake coins at a loss'),
]

MOVES = [
    ('awloss', 'lv', '籌碼在哪', 'pnlb'),      # 和「賺賠分布：虧多深」同一段：現在有多少幣在虧
    # (卡, 頁, 段, 放在哪張後面；None＝段的最後)
    ('p6', 'cycle', '頂部訊號', 'p20'),        # 頂部三指標：看的是離頂部多近（門檻 80），不是估值冷熱
    ('p6v', 'cycle', '頂部訊號', 'p6'),
    ('agecost', 'lv', '成本線', 'sthgap'),     # 各幣齡已實現價格：哪一批買家的成本在哪，屬於成本線；交叉那張（agex）留在底部訊號
    ('hashr', 'sell', '礦工', 'pcost'),        # Hash Ribbons：礦工有沒有在投降，和礦工那段同一個問題
]

# 2026-12-15 研究庫（使用者看了精簡方案「照建議做」）：回測沒有比任一天好、只當背景、和別張重複、資料太短還沒回測的卡，
# 從原本的段搬到該頁最後一段「研究庫」（group 帶 lab=1）。page.html 把這段收成一列、點了才展開；頁面和日報的偏向張數不算這段（build._qa_tally、brief.py）。
# 資料照每天更新、網址照舊、找圖搜得到。以後的新卡照 README.md「加卡門檻和研究庫」，不符合的直接加進這裡。
# 2026-12-23 cyccmp（和前幾輪比）、volspk（DVOL 暴衝之後）移進來：兩張自己的看法就寫「只是背景」「暴衝之後結果對半」，沒有方向。
LAB = {
    'cycle': ['simd', 'wkst', 'agex', 'wma', 'capeff', 'long', 'mon', 'yrs', 'cyccmp'],
    'lv': ['bookimb'],
    'sell': ['oldpl', 'qexp'],
    'buy': ['ssro', 'move', 'jpy', 'gliq', 'ndd', 'pmi', 'staby', 'whcorr', 'pr-neg', 'r2y', 'txu', 'stkg'],
    'lev': ['basis3m', 'bfx', 'oieth', 'hlw', 'wiki', 'volspk'],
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


def _base(c): return {k: v for k, v in c.items() if k not in KEEP}


def _drop(c, ms):
    """從原卡拿掉幾個檢視；只剩一個就攤平"""
    c['modes'] = [m for m in c['modes'] if not any(m is x for x in ms)]
    if len(c['modes']) == 1:
        m0 = c.pop('modes')[0]; c.update({k: v for k, v in m0.items() if k not in FLAT and k not in ('dz', 'de')})


def _own_views(chapters, s, c, ms):
    """拆出來的檢視各自是完整的一張圖（可以來自不同的卡）：每個檢視先帶原卡畫圖用的欄位、再蓋上自己的，新卡本身只留第一個檢視的格式。
    卡片的讀數用第一個檢視的（leans.py 再放上看法），所以第一個檢視不另外帶 say；其餘檢視照用自己的讀數"""
    got = [(c, m) for m in ms]
    for k2, mz in s.get('more') or []:
        f = _find(chapters, k2); m = next((m for m in (f[3].get('modes') if f else None) or [] if isinstance(m, dict) and m.get('mz') == mz), None)
        if m: got.append((f[3], m))
    if not got: return None
    names = {**{z: n for z, n in zip(s['mz'] + [q[1] for q in s.get('more') or []], s['names'])}}
    out = []
    for src, m in got:
        v = dict(copy.deepcopy(_base(src)), **m); v['mz'], v['me'] = names.get(m['mz'], (m['mz'], m.get('me')))
        v.pop('o', None); v.pop('split_from', None)
        if src.get('src') and not v.get('src'): v['src'], v['srce'] = src['src'], src.get('srce') or src['src']
        out.append(v)
    for src in {id(q[0]): q[0] for q in got}.values(): _drop(src, [m for q, m in got if q is src])
    v0 = out[0]; n = dict(k=s['k'], zh=s['zh'], en=s['en'], split_from=s['src'])
    n.update({k: v0[k] for k in ('f', 'p', 'rng', 'ser', 'src', 'srce', 'hz', 'he') if k in v0})
    n['dz'], n['de'] = v0.get('dz', ''), v0.get('de', '')
    if v0.get('say'): n['say'] = v0.pop('say')
    for k in ('src', 'srce'): v0.pop(k, None)
    n['modes'] = out
    return n


# ══ 合併（2026-12-22 整體檢視，使用者「全部照做」）══
# 看法一樣、只差畫法／組成／時間範圍的卡收成一張卡的不同檢視（規則 ㊻ 允許的那幾種）。在讀數、看法、強度、文字整理都做完之後才併（build.py），
# 每張原本的卡照舊算自己的讀數，這裡只是搬進主卡的 modes：
#   主卡的看法管整張；併進來的檢視保留自己的結論和讀數，看法換成主卡的那一條；照抄主卡讀數的（say.copy）直接用主卡的。
#   舊網址 ?k=舊代號[&m=] 由 data/next.js 的 mk 轉到主卡的檢視（page.html 的 MK）。
MERGES = [
    dict(k='dawn', mz=('指數', 'Index'), add=[('dawnc', '組成', 'Components')]),
    dict(k='regime', mz=('分數', 'Score'), add=[('regc', '組成', 'Components')]),
    dict(k='avgd', add=[('avgdc', '九條線各自排名', 'Each line ranked')]),
    dict(k='p6', mz=('現在排第幾', 'Ranks now'), add=[('p6v', None, None)]),
    dict(k='radar', mz=('現在排第幾', 'Ranks now'), add=[('radarv', None, None)]),
    dict(k='tmh', zh='Tidemark：外部模型的頂部和底部分數', en='Tidemark: an outside model\'s top and bottom scores', add=[('tm', '今天的分數', 'Scores today')]),
    dict(k='whale', zh='各層地址的持幣變化', en='Balance change by address tier', add=[('whalet', '各層現在', 'Tiers now'), ('whstrip', '每 7 天熱力條', '7-day heat strip')]),
    dict(k='lthnet', zh='長短期持有者的部位變化', en='LTH and STH position change', mz=('長期持有者 30 日', 'LTH, 30 days'), add=[('lsrchg', '長短期供給比', 'LTH/STH ratio'), ('sthd', '短期持有者 90 天', 'STH, 90 days')]),
    dict(k='ad', zh='表觀需求', en='Apparent demand', mz=('30 天和 1 年', '30 days and 1 year'), add=[('dmd', '現貨和永續', 'Spot vs perpetual')]),
]
NOVIEW = ('k', 'zh', 'en', 'modes', 'say', 'hr', 'sig', 'nw', 'split_from', '_m', 'stl', 'al')   # 卡片層級的欄位，不搬進檢視
LISTY = ('list', 'strip', 'hs', 'hz', 'he')


def merge(chapters):
    """回傳 {舊代號: [主卡代號, 第一個檢視的編號]}"""
    mk, miss = {}, []
    for s in MERGES:
        f = _find(chapters, s['k'])
        if not f or f[3].get('na'): miss.append(s['k']); continue
        c = f[3]; adds = []
        for k2, mz, me in s['add']:
            f2 = _find_any(chapters, k2)
            if not f2 or f2[3].get('na'): miss.append(k2); continue
            adds.append((f2, mz, me))
        if not adds: continue
        if not c.get('modes'):
            m0 = dict(mz=s['mz'][0], me=s['mz'][1])
            if c.get('list'):   # 清單不能留在卡片層：page.html 的 MX 看的是檢視
                for q in LISTY:
                    if q in c: m0[q] = c.pop(q)
            c['modes'] = [m0]
        view = next((q for q in (c.get('say') or {}).get('items') or [] if q.get('view')), None)
        base = [q for q in c if q not in NOVIEW and q not in ('dz', 'de', 'src', 'srce')]
        al = []
        for (_, g2, _, a), mz, me in adds:
            mk[a['k']] = [c['k'], len(c['modes'])]; al += [a['k'], a.get('zh') or '', a.get('en') or '']
            y = a.get('say'); y = None if not y or y.get('copy') else dict(y, items=([view] if view else []) + [q for q in y.get('items') or [] if not q.get('view')])
            sub = a.get('modes') or [{}]
            for m in sub:
                v = {q: x for q, x in a.items() if q not in NOVIEW}; v.update(m)
                v['mz'], v['me'] = (mz, me) if mz else (m['mz'], m.get('me'))
                if y and not v.get('say'): v['say'] = y
                for q in base:   # 主卡自己的標記、參考線、範圍不能漏到併進來的檢視
                    if q not in v: v[q] = None
                c['modes'].append(v)
            have = {q.get('tz') for q in c.get('sig') or []}
            for q in a.get('sig') or []:
                if q.get('tz') not in have: c.setdefault('sig', []).append(q)
            g2['charts'] = [x for x in g2['charts'] if x is not a]
        if c.get('sig'): c['sig'].sort(key=lambda q: q.get('on', 0))
        if s.get('zh'): c['zh'], c['en'] = s['zh'], s['en']
        c['al'] = ' '.join(al)
    for s in SPLITS:   # 由幾張卡的檢視合成的新卡：其餘檢視也掛上同一個看法
        f = _find(chapters, s['k']) if s.get('names') else None
        view = next((q for q in ((f[3].get('say') if f else None) or {}).get('items') or [] if q.get('view')), None)
        for m in (f[3].get('modes') or []) if view else []:
            y = m.get('say')
            if y and not any(q.get('view') for q in y.get('items') or []): m['say'] = dict(y, items=[view] + list(y.get('items') or []))
    for ch in chapters: ch['groups'] = [g for g in ch.get('groups') or [] if g.get('charts')] if ch.get('groups') else ch.get('groups')
    return dict(map=mk, missing=miss)


def _find_any(chapters, k):   # 照抄讀數的附屬卡（say.copy）也要找得到
    for ch in chapters:
        if ch.get('id') == 'today': continue
        for g in ch.get('groups') or []:
            for i, c in enumerate(g.get('charts') or []):
                if c.get('k') == k: return ch, g, i, c
    return None


def apply(chapters):
    done, miss = [], []
    for s in SPLITS:
        f = _find(chapters, s['src'])
        if not f: miss.append(s['k']); continue
        ch, g, i, c = f
        ms = [m for m in c.get('modes') or [] if isinstance(m, dict) and m.get('mz') in s['mz']]
        if s.get('names'):
            n = _own_views(chapters, s, c, ms)
            if n: g['charts'].insert(i + 1, n); done.append(s['k'])
            else: miss.append(s['k'])
            continue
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
