# -*- coding: utf-8 -*-
"""量的是同一件事的圖（2026-12-25 產品檢視第三批）。

「長線指標 31 張有 14 張偏多」讀起來像 14 份各自的證據，其實裡面 11 張都在量「價格有多便宜」（比持有者成本、生產成本或長期趨勢低多少），只是換一種算法：
用近 4 年每週的數列算等級相關（Spearman），這一家每張和其他各張的四週變化，相關係數中位數 0.71–0.94，水位 0.72–0.96。
所以張數要連同「其中幾張是同一件事」一起講，讀者才不會把一個理由數成十一個。張數本身不改（和找圖、概覽同一套）。

加新圖時：看的是價格對成本或長期趨勢（未實現損益、成本線、賺賠供給）就加進 KS。tests/test_pipeline.py 第 19 節會用圖上的數列重算，掉到 0.5 以下就報錯。
趨勢類（週線多空分數、離高點的回撤）和它也很像，但問的是另一個問題，不放進來。"""

KS = set('dawn avgd hnupl rup mvrvb pl lthloss psx quant pnlb pcost tiercost floors awloss p20 aviv wkbuy'.split())
ZH, EN = '價格有多便宜（比成本和長期趨勢低多少）', 'how cheap price is against cost and its long-term trend'


# ── 2026-12-28 同一件事只算一票（使用者：「五項都改」）──
# 每種期限先把問同一件事的圖收成一組，一組一票，再數幾件偏空、幾件偏多。沒列到的圖自己一組。
# 分組要兩個條件都成立：問的是同一個問題，而且數字真的一起動（近 3 年每週讀數的四週變化，和同組最像的那張等級相關大約 0.4 以上；沒有長歷史的照問題分）。
# 題目相近但不一起動的不合併：BTC 對美股的漲跌和跟漲跟跌（0.19）、現貨主動買賣和大單（0.01）、各種溢價（0.03）、大戶地址和長期持有者（0.18 以下）。
# 同一組在不同期限各算各的（短線的 ETF 每日流量、中線的 20 日合計）。沒列到的圖自己一組。加新圖時想一下它是不是在問已經有的問題。
G = [
    ('under', '收盤在誰的成本上面還是下面', 'whose cost price is above or below', 'levels agecost tiercost etfcost cohort profit sthgap dd'),
    ('cheap', '價格有多便宜', 'how cheap price is', KS - {'tiercost'} | set('cvdd mbars mrsi blist rrisk rupl'.split())),
    ('loss', '賣出的人在賺還是在賠', 'whether sellers are taking profits or losses', 'npl rcliq rpl mom soprf sopr pnlr sthsig rloss rlossr lthrl lthpk lthvs spl npl365'),
    ('etf', 'ETF 的錢在進還是在出', 'ETF money in or out', 'etf20 etfb etf cot'),
    ('hold', '長期持有者在存還是在賣', 'whether long-term holders are saving or selling', 'lthnet lsrchg sthd capflow'),
    ('whale', '大戶地址在買還是在賣', 'whether large addresses are buying or selling', 'whale whalet whstrip whcorr'),
    ('old', '放很久的幣有沒有動', 'whether long-dormant coins are moving', 'oldc dorm oldpl vddm'),
    ('trend', '大方向是漲勢還是跌勢', 'whether the broad trend is up or down', 'stage regime regc ma50 sx pullback wkst'),
    ('stable', '場邊的穩定幣有多少', 'how much stablecoin cash is on the sidelines', 'stab staby ssro'),
    ('usd', '美元和利率緊不緊', 'how tight the dollar and rates are', 'macro r2y fedmkt dxyev jpy'),
    ('glob', '全球的錢多不多', 'how much money is around globally', 'netliq gliq'),
    ('miner', '礦工的壓力', 'pressure on miners', 'miners hashr hashp'),
    ('mstr', '上市公司還買不買得動', 'whether listed companies can keep buying', 'mnav strc treasury'),
    ('exch', '幣在進還是出交易所', 'coins moving on or off exchanges', 'exch exflow'),
    ('where', '籌碼集中在哪些價位', 'where coins last changed hands', 'urpd conc urpdchg'),
    ('ussp', '美國現貨買盤', 'US spot demand', 'pr-us pr-neg'),
    ('taker', '現貨是主動買的多還是主動賣的多', 'whether spot takers are buying or selling', 'svd tk'),
    ('fund', '借錢做多貴不貴', 'how expensive leveraged longs are', 'fh basis basis3m pr-perp'),
    ('crowd', '用槓桿的人擠在哪一邊', 'which side leveraged traders crowd', 'lsa lqv bfx hlw'),
    ('oi', '合約部位在增加還是減少', 'whether futures positions are growing or shrinking', 'oih oiq oieth'),
    ('opt', '選擇權市場怕不怕', 'how worried the options market is', 'pcr ivt vol orng'),
    ('expiry', '選擇權部位堆在哪些價位', 'where option positions sit', 'oi gex strike'),
    ('px', '眼前的價位和掛單', 'nearby levels and orders', 'k20 legs book bookimb'),
    ('top', '離頂部訊號多遠', 'how far price is from top signals', 'p6 p6v radar radarv pi'),
    ('clock', '這一輪走到哪裡', 'where in the cycle this is', 'mvrvh cyccmp path simd yrs wma'),
]
FAM = {k: g for g, _, _, ks in reversed(G) for k in (ks if isinstance(ks, set) else ks.split())}
NAME = {g: (z, e) for g, z, e, _ in G}


def votes(views):
    """views：[(卡, 方向, 短中長)]，已經去掉研究庫和共用判讀。回傳 {期限: {up, down, neu, by: [[組, 方向, 給了方向的幾張, 全部幾張]]}}。
    一組給了同一個方向的圖要佔三分之一以上、而且比另一個方向多，才算那個方向；不然算中性"""
    T = {}
    for k, v, h in views:
        if h: T.setdefault(h, {}).setdefault(FAM.get(k, k), []).append(v)
    out = {}
    for h, M in T.items():
        o = out[h] = dict(up=0, down=0, neu=0, by=[])
        for g, vs in M.items():
            u, d = vs.count('up'), vs.count('down'); t = 'up' if u > d and u * 3 >= len(vs) else 'down' if d > u and d * 3 >= len(vs) else 'neu'
            o[t] += 1; o['by'].append([g, t, u if t == 'up' else d if t == 'down' else 0, len(vs)])
    return out


def vtext(o, h):
    """一種期限的一句（中、英）：「中線看的 17 件事裡有 5 件偏空、1 件偏多」"""
    n = o['up'] + o['down'] + o['neu']; z, e = {'s': ('短線', 'short-term'), 'm': ('中線', 'mid-term'), 'l': ('長線', 'long-term')}[h]
    a = sorted([(o['down'], '偏空', 'bearish'), (o['up'], '偏多', 'bullish')], key=lambda q: -q[0])
    return '%s看的 %d 件事裡有 %d 件%s、%d 件%s' % (z, n, a[0][0], a[0][1], a[1][0], a[1][1]), '%d of %d %s questions %s, %d %s' % (a[0][0], n, e, a[0][2], a[1][0], a[1][2])


def vall(views):
    """市場全景下面那一段（中、英）：三種期限各一句"""
    V = votes(views); q = [vtext(V[h], h) for h in 'sml' if h in V]
    return '把問同一件事的圖併成一件來數：' + '；'.join(z for z, _ in q) + '。一組裡給方向的圖不到三分之一，就算中性。', 'Counting charts that ask the same question once: ' + '; '.join(e for _, e in q) + '. A group counts as neutral when fewer than a third of its charts lean.'


def note(views):
    """views：[(卡, 方向, 短中長)]，已經去掉研究庫和共用判讀。回傳長線偏多／偏空裡同一家佔幾張、算成一件之後剩幾件；不到 3 張就不提"""
    out = {}
    for t in ('up', 'down'):
        ks = [k for k, v, h in views if h == 'l' and v == t]; f = [k for k in ks if k in KS]
        if len(f) >= 3: out[t] = dict(n=len(ks), same=len(f), left=len(ks) - len(f) + 1, ks=sorted(f))
    return out


def text(nt):
    """市場全景下面那一句（中、英）。兩個方向都有就都寫"""
    zz, ee = [], []
    for t, a, b in (('up', '偏多', 'bullish'), ('down', '偏空', 'bearish')):
        q = nt.get(t)
        if not q: continue
        zz.append('長線%s的 %d 張裡，有 %d 張量的是同一件事：%s。當成一個理由算，長線%s的理由是 %d 個，不是 %d 個。' % (a, q['n'], q['same'], ZH, a, q['left'], q['n']))
        ee.append('Of the %d long-term %s charts, %d measure the same thing: %s. Counted once, that is %d separate reasons, not %d.' % (q['n'], b, q['same'], EN, q['left'], q['n']))
    return ''.join(zz), ' '.join(ee)


# 每張卡用哪個數列驗證（圖上 rows 的一列 → 數值）；價格對成本的圖用「價格 ÷ 那條成本線」
COL = dict(dawn=lambda r: r[1], avgd=lambda r: r[1], hnupl=lambda r: r[2], mvrvb=lambda r: r[1] / r[8], lthloss=lambda r: r[1], quant=lambda r: r[1] / r[3],
           pcost=lambda r: r[1] / r[2], tiercost=lambda r: r[1] / r[3], floors=lambda r: r[1] / r[2], aviv=lambda r: r[2], p20=lambda r: r[1])


def check(cards, weeks=208):
    """cards：{卡: 那張卡}。回傳 {卡: 四週變化和同一家其他張的相關係數（絕對值）中位數}；COL 裡沒列的、數列不夠長的不算"""
    import bisect
    V, end = {}, max(o['rows'][-1][0] for o in ((c['modes'][0] if c.get('modes') else c) for k, c in cards.items() if k in COL) if o.get('rows'))
    grid = [end - 7 * i for i in range(weeks, -1, -1)]
    for k, f in COL.items():
        c = cards.get(k) or {}; o = c['modes'][0] if c.get('modes') else c; x, y = [], []
        for r in o.get('rows') or c.get('rows') or []:
            try: v = float(f(r))
            except (TypeError, ValueError, IndexError, ZeroDivisionError): continue
            x.append(r[0]); y.append(v)
        if len(x) < 100 or x[0] > grid[60]: continue
        w = []
        for g in grid:
            j = bisect.bisect_left(x, g); w.append(y[0] if j == 0 else y[-1] if j >= len(x) else y[j - 1] + (y[j] - y[j - 1]) * (g - x[j - 1]) / ((x[j] - x[j - 1]) or 1))
        d = [b - a for a, b in zip(w, w[4:])]; o2 = sorted(range(len(d)), key=lambda i: d[i]); rk = [0] * len(d)
        for i, j in enumerate(o2): rk[j] = i - (len(d) - 1) / 2
        n = sum(q * q for q in rk) ** .5; V[k] = [q / n for q in rk]
    out = {}
    for k in V:
        s = sorted(abs(sum(p * q for p, q in zip(V[k], V[j]))) for j in V if j != k); out[k] = round(s[len(s) // 2], 2) if s else None
    return out
