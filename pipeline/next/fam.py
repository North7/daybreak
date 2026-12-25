# -*- coding: utf-8 -*-
"""量的是同一件事的圖（2026-12-25 產品檢視第三批）。

「長線指標 31 張有 14 張偏多」讀起來像 14 份各自的證據，其實裡面 11 張都在量「價格有多便宜」（比持有者成本、生產成本或長期趨勢低多少），只是換一種算法：
用近 4 年每週的數列算等級相關（Spearman），這一家每張和其他各張的四週變化，相關係數中位數 0.71–0.94，水位 0.72–0.96。
所以張數要連同「其中幾張是同一件事」一起講，讀者才不會把一個理由數成十一個。張數本身不改（和找圖、概覽同一套）。

加新圖時：看的是價格對成本或長期趨勢（未實現損益、成本線、賺賠供給）就加進 KS。tests/test_pipeline.py 第 19 節會用圖上的數列重算，掉到 0.5 以下就報錯。
趨勢類（週線多空分數、離高點的回撤）和它也很像，但問的是另一個問題，不放進來。"""

KS = set('dawn avgd hnupl rup mvrvb pl lthloss psx quant pnlb pcost tiercost floors awloss p20 aviv'.split())
ZH, EN = '價格有多便宜（比成本和長期趨勢低多少）', 'how cheap price is against cost and its long-term trend'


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
