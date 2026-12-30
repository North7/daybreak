# -*- coding: utf-8 -*-
"""2026-12-28 起強度改看機率（odds.py：之後上漲的比例和平常差多少），下面這把「讀數多極端」的尺只用在之前的資料日；SP 表（每張卡看哪個讀數）odds.py 照用，加新卡一樣要補。

偏向的強度（2026-12-02 使用者：「偏多和偏空可以給出相對等級的標示方式嗎？我需要知道每個指標多空的程度，是一點點，還是極度」）。

一把尺量全部的卡：找出決定這張卡偏向的那個讀數，看它現在落在自己近 4 年（不足 4 年就用全部）的哪個百分位，
離中間越遠越強：
- 3 強烈：近 4 年和手上全部的歷史都落在最極端的 1%（第 1 百分位以下或第 99 百分位以上），而且至少有 4 年資料
- 2 明顯：近 4 年落在最極端的 5%
- 1 略偏：其他（剛過門檻、或只是看正負號的規則讀數其實不大）
2026-12-22 使用者：「調嚴」。原本是 5%／15%、只看近 4 年，12 月急跌時 58 張裡 36 張是強烈（12/6 到過 79%），分不出輕重。2016 年起每兩週回算：
平常的中位數舊標準 7%、新標準 0%；2018/12 熊底新標準 38%。只把門檻縮到 1% 還有 20 張；再加「歷史上也要最極端」，以前一樣低或更低過的（冪律 2015、MVRV 估值帶 2015／2018／2022）和只有兩三年資料的（ETF 類）就不會是強烈。
只有偏多、偏空才分級；中性不分。強度說的是讀數多極端，不是之後漲跌的把握（把握看卡上的回測）。
沒有夠長歷史的卡（只有一張快照、或資料不到 90 個點、不到 11 個月）不分級，頁面上照舊只寫偏多／偏空，滑過看法會說明為什麼不分級（2026-12-03）。
快照、模型或看狀態、沒有歷史可排的：liq、oi、path、pullback、legs、miners、treasury；還在累積的：pr-asia、pcr、ivt、fedmkt、svd、book（滿 11 個月自動分級）。
2026-12-08 補：agepl（6 個月以上佔已實現獲利的比重）、basis（借 3 個月年化基差的歷史，曲線中位數本身只有快照）、macro（10 年期實質利率，collect.py 多存一份每週一點的歷史 flows.dfii10.hist）、book（掛單簿買賣比，ob_hist 從 2026-10-07 起累積）。
看狀態、樣本很少的：lthpk（退潮了沒，2026-12-04 從 lthrl 拆出來）只寫偏多／偏空不分級；lthvs 永遠中性。
2026-12-26 lthnet（長期持有者 30 天淨部位）排的是扣掉搬錢包之後的數字（reads.lth_excl；有搬錢包日時 oc_data 把它放在卡片的第 3 欄，原始移到第 4 欄）。
2026-12-28 fedx（聯準會在收錢還是放錢）刻意不分級：資產一年增減在近 4 年排第 96 百分位，但實際只多 2.9%，排名會把很小的力道說成明顯；而且過去只有 5 段。
使用者先同意「有搬錢包日時最高只評明顯」，接著問能不能把搬錢包排除掉；扣掉之後（−87.8 萬顆）仍是四年最低，所以直接排扣掉後的讀數，不另外設上限。
"""
import bisect

WIN, MINPT, MINSPAN = 1461, 90, 330   # 至少 90 個點、跨 11 個月以上（只有幾個月的資料，排名說不了「極端」）
CUT3, CUT2 = 98, 90          # 離中間的距離（0–100）：≥98＝最極端 1%，≥90＝最極端 5%
FULL = 3.9                   # 資料至少幾年才可能是「強烈」


def _r(a, b): return lambda r: (r[a] / r[b] - 1) * 100 if r[a] and r[b] else None   # 價格離某條線幾 %


SP = {
    # ── 買盤 ──
    'etf': ('L', lambda L, X: [(w[0], w[1]) for w in (L['flows'].get('etfcost') or {}).get('wk') or [] if w[3] >= 4], 'lvl'),   # 2026-12-03 每日流量只留 60 天、排不出來；改用 2024 起每週流量（顆，含 GBTC，交易日 4 天以上的週）
    'exch': ('ref', 'exflow'),   # 交易所餘額 30 天變化＝淨流量 30 天合計（2026-11-29 起餘額本來就是流量推算）
    'pr-asia': ('L', lambda L, X: [(r[0], r[1]) for r in (L['flows'].get('premium3') or {}).get('usdt_hist') or []], 'lvl'),   # 2026-11 起累積，滿 11 個月才分級
    'pcr': ('L', lambda L, X: [(r[0], r[3]) for r in (L['deriv'].get('pcr') or {}).get('rows') or []], 'lvl'),   # 25 delta 風險逆轉，2026-11-08 起累積
    'ivt': ('L', lambda L, X: [(r[0], r[2]) for r in (L['deriv'].get('ivterm') or {}).get('rows') or []], 'lvl'),   # 期限結構斜率，2026-11-07 起累積
    'etf20': (None, 1, 'lvl'),
    'cot': (None, 3, ('chg', 28)),
    'etfb': (0, 5, 'lvl'),   # 「每週」檢視第 5 欄＝扣掉基差後的 4 週合計（2026-12-03）
    'pr-us': (1, 3, 'lvl'), 'pr-neg': ('ref', 'pr-us'),
    'pr-perp': (None, 1, 'lvl'),
    'kp': (None, 3, 'lvl'),
    'exflow': (None, 3, 'lvl'),
    'ad': (None, lambda r: r[5] if len(r) > 5 and r[5] is not None else r[1], 'lvl'),
    'dmd': (None, 2, 'lvl'),
    'capflow': {'up': (None, 4, ('chg', 30)), 'down': (None, 2, 'lvl')},   # 第 5 欄＝扣掉整批滿一年／滿兩年的階梯（2026-12-02）
    'grad': (None, 3, 'lvl'),
    'rcliq': (None, 1, 'lvl'),
    'rlc': (None, 1, 'lvl'),
    'stab': (0, 1, 'lvl'),
    'whale': (None, lambda r: r[1] + r[2] if r[1] is not None and r[2] is not None else None, 'lvl'), 'whalet': ('ref', 'whale'),
    'lthnet': (None, 2, 'lvl'),   # 2026-12-26 有搬錢包日時第 3 欄是扣掉之後的（oc_data），原始在第 4 欄
    'lsrchg': (None, 2, 'lvl'),
    'sthd': (None, 2, 'lvl'),
    'dorm': (None, 3, 'lvl'),
    'svd': (0, 2, ('sum', 7)),
    'tk': (None, 2, 'lvl'),
    'stk': (1, 1, 'lvl'),
    'stkc': (0, 3, 'lvl'),   # 2026-12-07 從 stk 拆出來：跌的日子跟到多少（第一個檢視；2026-12-30 加了 Beta 差）
    'usdt-usd': (0, 3, 'lvl'),
    'supliq': (0, 1, ('pchg', 30)),
    'cvdsz': (2, 4, ('sum', 30)),
    'fedmkt': {'down': (None, 1, 'lvl'), 'up': (None, 3, 'lvl')},
    'mnav': (None, 2, 'lvl'), 'strc': (0, 2, 'lvl'), 'dvix': (None, 2, 'lvl'), 'crd': (None, 2, ('chg', 28)),   # 2026-12-13 DVOL ÷ VIX、BAA 信用利差（macro_more.py）
    'r2y': ('L', lambda L, X: [(r[0], r[3]) for r in (L['flows'].get('rates2y') or {}).get('rows') or []], 'lvl'),   # 2 年期殖利率減目標利率上限，2021 起
    'etfcost': (None, _r(1, 2), 'lvl'),
    'macro': ('L', lambda L, X: [(r[0], r[1]) for r in (L['flows'].get('dfii10') or {}).get('hist') or []], 'lvl'),   # 10 年期實質利率（2026-12-08 起 collect.py 存每週一點的歷史）
    # ── 週期 ──
    'dawn': (None, 1, 'lvl'),
    'regime': (None, 1, 'lvl'),
    'hnupl': (None, 2, 'lvl'),
    'rup': (None, 2, 'lvl'),
    'aviv': (None, 2, 'lvl'),
    'rrisk': (None, 2, 'lvl'),
    'pl': (0, 2, 'lvl'),
    'p6': ('pct', lambda c, L: max(r['v'] for r in c['list']['rows'] if isinstance(r.get('v'), (int, float)))),   # 卡上就是三個指標各自在近 4 年的排名，取最高的
    'p20': (None, 1, 'lvl'),
    'radar': ('pct', lambda c, L: max(x['pct_since_2022_11'] for x in L['onchain']['top_radar'].values())),   # 三項各自在 2022 年 11 月以來的排名，取最高的
    'pi': ('L', lambda L, X: _pi(X), 'lvl'),
    'tmh': {'up': (1, 5, 'lvl'), 'down': (0, 2, 'lvl')}, 'tm': ('ref', 'tmh'),
    'lthloss': (None, 1, 'lvl'),
    'npl365': (None, 2, 'lvl'),
    'agecost': (0, _r(1, 4), 'lvl'),   # 2026-12-07 交叉拆成 agex 之後，近 3–6 個月變成第一個檢視
    'agex': (None, _r(2, 3), 'lvl'),   # 6–12 對 12–18 個月成本差多少
    'cohort': ('ref', 'profit'),   # 短期持有者有多少在獲利（同一群人、同一個成本）
    'dd': (0, 1, 'lvl'),
    'avgd': (None, 1, 'lvl'), 'avgdc': ('ref', 'avgd'),
    # ── 賣壓 ──
    'sx': (None, 2, 'lvl'),
    'profit': (None, 1, 'lvl'),
    'sopr': (None, 1, 'lvl'), 'soprf': (2, 1, 'lvl'),
    'pnlr': (None, lambda r: r[1] / r[2] if r[1] is not None and r[2] else None, 'lvl'),
    'sthsig': {'down': (None, 3, 'lvl'), 'up': (None, 2, 'lvl')},
    'conf': (None, 4, 'lvl'),
    'npl': (1, 2, 'lvl'),
    'rpl': (None, 1, 'lvl'),
    'rloss': (1, 2, 'lvl'),   # 2026-12-07「÷ 一年獲利」拆成 rlossr（永遠中性），改用全部歷史的已實現虧損 ÷ 市值
    'ssr': (None, 2, 'lvl'),
    'sec': (None, 1, 'lvl'),
    'mom': (None, 2, 'lvl'),
    'lthrl': (None, 1, 'lvl'),
    'psx': (0, 2, 'lvl'),
    'cvdd': (1, 5, 'lvl'),
    'vddm': (None, 1, 'lvl'),
    'oldc': (0, 3, 'lvl'),
    'agepl': (0, lambda r: r[4] + r[5] + r[6] + r[7] if len(r) > 7 and all(_num(q) for q in r[4:8]) else None, 'lvl'),   # 「獲利」檢視第 3–6 組（6 個月以上）佔已實現獲利的比重＝leans.agepl 看的 lth_prof
    # ── 價位 ──
    'levels': (None, _r(1, 6), 'lvl'),
    'sthgap': (1, 1, 'lvl'),
    'quant': (None, _r(1, 2), 'lvl'),
    'pcost': (None, _r(1, 2), 'lvl'),
    'floors': (None, _r(1, 2), 'lvl'),
    'mvrvb': (None, _r(1, 2), 'lvl'),   # 2026-12-08 MVRV 估值帶：收盤離 −1 SD 幾 %
    'tiercost': (None, _r(1, 3), 'lvl'),
    'pnlb': (0, 2, 'lvl'),
    # ── 槓桿 ──
    'fh': (None, 2, 'lvl'),
    'oih': (None, 2, ('pchg', 30)),
    'oiq': (1, 3, 'lvl'),   # 2026-12-07 四象限：倉位 30 天變化多極端（第二個視圖的 rows）
    'lsa': (None, 2, 'lvl'),
    'lqv': (None, 4, 'lvl'),
    'prem': (None, 3, 'lvl'),
    'fng': (None, 2, 'lvl'),
    'basis3m': (None, 2, 'lvl'), 'basis': ('ref', 'basis3m'),   # 基差曲線只有當天快照；強度借 3 個月年化基差在自己近 4 年的排名（basis3m 本身固定中性，不會用到）
    'book': ('L', lambda L, X: [(r[0], r[2]) for r in (X.get('bookimb') or {}).get('rows') or [] if isinstance(r, list) and len(r) > 2], 'lvl'),   # ±15% 內買單比賣單多幾 %（每日快照，2026-10-07 起累積）
}


def _dn(s):
    import datetime as dt
    return (dt.date.fromisoformat(s) - dt.date(1970, 1, 1)).days


def _pi(X):
    """Pi Cycle 比值（111 日均線 ÷ 350 日均線 × 2）的歷史，用「價格長期走勢」那張卡的每日收盤算"""
    px = sorted((r[0], float(r[1])) for r in (X.get('long') or {}).get('rows') or [] if isinstance(r, list) and len(r) > 1 and _num(r[1]))
    out, v = [], [q for _, q in px]
    for i in range(349, len(px)):
        if px[i][0] - px[i - 349][0] > 360: continue   # 中間缺資料就跳過
        out.append((px[i][0], (sum(v[i - 110:i + 1]) / 111) / (2 * sum(v[i - 349:i + 1]) / 350)))
    return out


def _num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)


def _pts(c, mode, get, L, X):
    if mode == 'L': return sorted((x, float(v)) for x, v in get(L, X or {}) if _num(v))
    src = c if mode is None else ((c.get('modes') or [])[mode] if mode < len(c.get('modes') or []) else {})
    out = []
    for r in src.get('rows') or []:
        if not isinstance(r, list) or not r or not _num(r[0]): continue
        try: v = r[get] if isinstance(get, int) else get(r)
        except (IndexError, TypeError, ZeroDivisionError): v = None
        if _num(v): out.append((r[0], float(v)))
    out.sort(); return out


def _tf(pts, tf):
    if tf == 'lvl': return pts
    kind, n = tf
    if kind == 'sum': return [(pts[i][0], sum(v for _, v in pts[i - n + 1:i + 1])) for i in range(n - 1, len(pts))]
    xs = [x for x, _ in pts]; out = []
    for x, v in pts:
        j = bisect.bisect_right(xs, x - n) - 1
        if j < 0 or x - n - xs[j] > max(3, n // 7): continue
        b = pts[j][1]
        if kind == 'chg': out.append((x, v - b))
        elif b: out.append((x, (v / b - 1) * 100))
    return out


def _lvl(p, pa=None, yrs=None):
    """p＝近 4 年百分位，pa＝全部歷史的百分位，yrs＝歷史幾年（pa、yrs 沒給＝讀數本身就是百分位，只看 p）"""
    e = abs(p - 50) * 2
    if e >= CUT3 and (pa is None or ((p - 50) * (pa - 50) > 0 and abs(pa - 50) * 2 >= CUT3 and yrs >= FULL)): return 3
    return 2 if e >= CUT2 else 1


def _pp(p): return round(p, 1) if p < 5 or p > 95 else round(p)   # 靠近兩端留一位小數：1.4 寫成 1 會看不出為什麼不算強烈


def _rank(w, v): return 100.0 * (sum(1 for q in w if q < v) + sum(1 for q in w if q == v) / 2.0) / len(w)


def measure(c, tone, L, X=None):
    """回傳 dict(lv＝1–3, lp＝近 4 年百分位, ly＝用了幾年的歷史, la＝全部歷史的百分位, lt＝全部歷史幾年)；量不到回傳 None"""
    sp = SP.get(c.get('k'))
    if isinstance(sp, dict): sp = sp.get(tone)
    if not sp: return None
    if sp[0] == 'ref':
        o = (X or {}).get(sp[1]); return measure(o, tone, L, X) if o else None
    if sp[0] == 'pct':
        p = float(sp[1](c, L)); return dict(lv=_lvl(p), lp=_pp(p), ly=4)
    mode, get, tf = sp
    pts = _tf(_pts(c, mode, get, L, X), tf)
    if len(pts) < MINPT: return None
    x, v = pts[-1]
    win = [(xx, vv) for xx, vv in pts if xx > x - WIN]; w = [vv for _, vv in win]
    if len(w) < MINPT or x - win[0][0] < MINSPAN or len(set(round(q, 9) for q in w)) < 10: return None
    p, pa, yrs = _rank(w, v), _rank([vv for _, vv in pts], v), (x - pts[0][0]) / 365.25
    return dict(lv=_lvl(p, pa, yrs), lp=_pp(p), ly=round((x - win[0][0]) / 365.25, 1), la=_pp(pa), lt=round(yrs, 1))


def apply(chapters, L):
    import odds
    if odds.active(L): return 'by odds'   # 2026-12-28 起強弱照機率（odds.py），這裡的排名不再決定強弱；SP（每張卡看哪個讀數）和排名的算法 odds.py 照用
    X = {}
    for ch in chapters:
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []: X.setdefault(c['k'], c)
    n, miss = 0, []
    for k, c in X.items():
        y = c.get('say') or {}
        if y.get('copy'): continue
        v = next((q for q in y.get('items') or [] if q.get('view')), None)
        if not v or v.get('tone') not in ('up', 'down'): continue
        try: m = measure(c, v['tone'], L, X)
        except Exception as e: m = None; miss.append('%s!%s' % (k, e)); continue
        if m: v.update(m); n += 1
        else: miss.append(k)
    return dict(graded=n, ungraded=sorted(miss))
