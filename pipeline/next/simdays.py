# -*- coding: utf-8 -*-
"""歷史相似日（2026-12-08，使用者同意改版提案「照建議開工」的第三項；研究過程在本機 .claude/research/next/v2/similar）。

做法：拿 10 個彼此不太重複的鏈上／週期指標今天的讀數，各自換成 2013 年以來的百分位，
在歷史上（至少一年以前）找這 10 個百分位合起來最接近今天的日子（距離＝各指標百分位差的均方根）。
前後 60 天內的命中算同一次，列出最像的 5 次和之後 30／90／365 天的價格、一年內最深再跌多少。

講實話（卡片文字一定要帶）：照這個方法回頭測（walk-forward，每一天只用當時的資料、找最像的 5 次多數決猜漲跌），
2016 年以來一年後猜對 68%，和「每天都猜漲」的 69% 差不多；90 天 46% 對 60%，更差。所以只當歷史對照：偏向固定中性、不寫機率、5 次全列（含之後再跌的）。
回測數字（2026-12-08 起自動更新）：存在 data/simdays_wf.json；建置時那份比資料日舊 WF_DAYS 天以上就重跑一次（約 5 秒）再寫回去，每日流程會把它提交。
新數字如果讓卡片上的結論站不住（一年那組贏「每天都猜漲」3 個百分點以上，或 90 天那組不再輸），不採用、沿用舊的，建置日誌印「simdays WF held」，要人來看文字該不該改。
檔案讀不到時用下面的 WF（2026-12-08 用每日收盤、和卡片同一套分群跑的結果；研究階段用 3 天一點的價格和較寬的分群，是 66% 對 69%、52% 對 60%，結論一樣）。手動看：python3 pipeline/next/simdays.py --walk（讀 data/next-*.js）。

資料：直接讀各張卡已經算好的數列（卡片代號、第幾欄見 IND），所以要在各頁卡片組好之後、拆卡（layout.py）之前跑。
指標最新一點離資料日超過 STALE 天就當天不用那一個（至少要 MINF 個才出卡）。
異動：今天最像的那一次和「昨天的讀數」算出來的不是同一次（相差 90 天以上），就標一則新的異動（不用另存狀態檔）。"""
import bisect, datetime as dt, json, math, os, statistics as st

IND = [   # (代號, 卡片, 第幾欄, 中文名, 英文名)
    ('aviv', 'aviv', 2, 'AVIV 估值', 'AVIV valuation'),
    ('lthloss', 'lthloss', 1, '長期持有者虧損供給', 'long-term holder supply in loss'),
    ('rpl', 'rpl', 1, '已實現損益比', 'realized profit/loss ratio'),
    ('spl', 'spl', 2, '虧損轉移量佔比', 'transfer volume in loss'),
    ('sthn', 'hnupl', 3, '短期持有者 NUPL', 'short-term holder NUPL'),
    ('vddm', 'vddm', 1, 'VDD 倍數', 'VDD Multiple'),
    ('hashr', 'hashr', 3, 'Hash Ribbons', 'Hash Ribbons'),
    ('ssr', 'ssr', 2, '賣方風險比', 'Sell-Side Risk Ratio'),
    ('rlc', 'rlc', 1, '流動性週期', 'liquidity cycle'),
    ('sx', 'sx', 2, '賣壓累積', 'Sell Pressure Index'),
]
PRICE = ('long', 1)       # 備用：價格長期走勢那張卡（每 3 天一點）；平常用 latest.json 的每日收盤（flows.rc_liq.li.rows 第 2 欄，Bitview）
START = 15706              # 2013-01-01
STEP, GAP, NEP, HITS = 4, 60, 5, 50
STALE, MINF = 6, 8
WF = dict(date='2026-12-08', since=2016, y1=(68, 69), d90=(46, 60))   # walk-forward：(這個方法猜對 %, 每天都猜漲 %)；data/simdays_wf.json 讀不到時的備用
WF_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'simdays_wf.json')
WF_DAYS = 7               # 存檔比資料日舊這麼多天就重跑
EP = dt.date(1970, 1, 1)
iso = lambda d: (EP + dt.timedelta(int(d))).isoformat()


def _col(card, c):
    d = {}
    for r in card.get('rows') or []:
        if c < len(r) and isinstance(r[0], (int, float)) and isinstance(r[c], (int, float)) and not isinstance(r[c], bool): d[int(r[0])] = float(r[c])
    return sorted(d.items())


def _interp(s, xs, day, maxgap=10):
    j = bisect.bisect_left(xs, day)
    if j < len(xs) and xs[j] == day: return s[j][1]
    if j == 0: return None
    if j == len(xs): return s[-1][1] if day - xs[-1] <= STALE else None
    (x0, y0), (x1, y1) = s[j - 1], s[j]
    if x1 - x0 > maxgap: return y0 if day - x0 <= 4 else y1 if x1 - day <= 4 else None
    return y0 + (y1 - y0) * (day - x0) / (x1 - x0)


def _pct(srt, x):   # 平均排名的百分位
    return 100 * (bisect.bisect_left(srt, x) + bisect.bisect_right(srt, x) - 1) / 2 / max(1, len(srt) - 1)


class Model:
    def __init__(self, cards, today, px=None):
        self.T = today; self.G = list(range(today - ((today - START) // STEP) * STEP, today + 1, STEP)); self.N = len(self.G)
        self.S, self.X, self.name = {}, {}, {}
        for k, ck, c, zh, en in IND:
            card = cards.get(ck)
            if not card: continue
            s = _col(card, c)
            if len(s) < 400 or today - s[-1][0] > STALE: continue
            xs = [a for a, _ in s]; v = [_interp(s, xs, d) for d in self.G]
            if v[-1] is None or sum(x is None for x in v) > 8: continue
            for i in range(len(v) - 1, -1, -1):          # 開頭缺的幾點用後面第一個值補
                if v[i] is None: v[i] = v[i + 1]
            self.S[k] = (s, xs); self.X[k] = v; self.name[k] = (zh, en)
        self.F = [k for k, *_ in IND if k in self.X]
        self.srt = {k: sorted(self.X[k]) for k in self.F}
        self.R = {k: [_pct(self.srt[k], x) for x in self.X[k]] for k in self.F}
        p = px or _col(cards[PRICE[0]], PRICE[1]); self.P = p; self.PX = [a for a, _ in p]; self.PV = [b for _, b in p]

    def price(self, d): return _interp(self.P, self.PX, d)

    def outcome(self, d):
        p0 = self.price(d); o = dict(price=round(p0))
        for h in (30, 90, 365):
            p1 = self.price(d + h) if d + h <= self.T else None
            o['r%d' % h] = None if p1 is None else round(100 * (p1 / p0 - 1), 1)
        if d + 365 <= self.T:
            j0, j1 = bisect.bisect_right(self.PX, d), bisect.bisect_right(self.PX, d + 365); mn = min(self.PV[j0:j1])
            o['dd'] = round(100 * (mn / p0 - 1), 1); o['dd_day'] = self.PX[j0 + self.PV[j0:j1].index(mn)] - d
        return o

    def episodes(self, q, cand=None, feats=None, R=None):
        """q＝查詢那一天各指標的百分位 {k: pct}；回傳最像的 NEP 次 [{best, bd, m}]（best＝格點索引）"""
        F = feats or self.F; R = R or self.R
        cand = cand if cand is not None else [i for i in range(self.N) if self.G[i] <= self.T - 365]
        ds = sorted((math.sqrt(sum((R[f][i] - q[f]) ** 2 for f in F) / len(F)), i) for i in cand); eps = []
        for n, (d, i) in enumerate(ds):
            if n >= HITS and len(eps) >= NEP: break
            mine = [e for e in eps if any(abs(self.G[i] - self.G[m]) <= GAP for m in e['m'])]
            if not mine: eps.append(dict(best=i, bd=d, m=[i]))
            else:
                e = mine[0]; e['m'].append(i)
                for o in mine[1:]:
                    e['m'] += o['m']; eps.remove(o)
                    if o['bd'] < e['bd']: e['best'], e['bd'] = o['best'], o['bd']
        eps.sort(key=lambda e: e['bd'])
        return eps[:NEP]

    def today(self):
        q = {k: self.R[k][-1] for k in self.F}; eps = self.episodes(q); out = []
        for e in eps:
            b = e['best']; d0 = self.G[b]; p0 = self.price(d0)
            df = sorted(((self.R[k][b] - q[k], k) for k in self.F), key=lambda x: abs(x[0]))
            path = [[t, round(self.price(d0 + t) / p0, 4)] for t in range(0, 366, 3) if d0 + t <= self.T and self.price(d0 + t)]
            out.append(dict(d=iso(d0), dist=round(e['bd'], 1), hits=len(e['m']), near=[k for _, k in df[:3]],
                            far=[dict(k=k, then=round(self.R[k][b]), now=round(q[k])) for _, k in df[::-1][:2]], path=path, **self.outcome(d0)))
        # 昨天的讀數算出來最像的是哪一次（異動用）
        prev = None
        try:
            qy = {k: _pct(self.srt[k], _interp(self.S[k][0], self.S[k][1], self.T - 1)) for k in self.F}
            ey = self.episodes(qy, cand=[i for i in range(self.N) if self.G[i] <= self.T - 366]); prev = iso(self.G[ey[0]['best']])
        except Exception: pass
        base = [self.outcome(self.G[i]) for i in range(self.N) if self.G[i] <= self.T - 365]
        B = dict(n=len(base), up365=round(100 * sum(o['r365'] > 0 for o in base) / len(base)), med365=round(st.median(o['r365'] for o in base)),
                 up90=round(100 * sum(o['r90'] > 0 for o in base) / len(base)), dd=round(st.median(o['dd'] for o in base)))
        ch = bool(prev and out and abs((dt.date.fromisoformat(prev) - dt.date.fromisoformat(out[0]['d'])).days) > 90)
        return dict(date=iso(self.T), n=len(self.F), inds=[dict(k=k, zh=self.name[k][0], en=self.name[k][1], pct=round(q[k])) for k in self.F],
                    eps=out, base=B, prev=prev, changed=ch, wf=WF)

    def walk(self, K=5, start=16801, horizons=(90, 365)):
        """walk-forward：每個測試日只用當天以前的資料排百分位、找最像的 K 次多數決猜漲跌；回傳 {h: (猜對 %, 每天都猜漲 %, 天數)}"""
        srt = {f: [] for f in self.F}; ptr = 0; OUT = [self.outcome(d) for d in self.G]; res = {h: [] for h in horizons}
        for t in range(self.N):
            if self.G[t] < start or self.G[t] > self.T - min(horizons): continue
            while ptr < self.N and self.G[ptr] <= self.G[t]:
                for f in self.F: bisect.insort(srt[f], self.X[f][ptr])
                ptr += 1
            cand = [i for i in range(self.N) if self.G[i] <= self.G[t] - 365]
            RR = {f: {i: _pct(srt[f], self.X[f][i]) for i in cand} for f in self.F}; q = {f: _pct(srt[f], self.X[f][t]) for f in self.F}
            T0, self.T = self.T, self.G[t]
            try: ep = self.episodes(q, cand=cand, R=RR)[:K]
            finally: self.T = T0
            for h in horizons:
                y = OUT[t]['r%d' % h]
                if y is None: continue
                v = [OUT[e['best']]['r%d' % h] > 0 for e in ep]; pred = sum(v) * 2 > len(v) if len(v) % 2 else sum(v) * 2 >= len(v)
                res[h].append((pred, y > 0))
        return {h: (round(100 * sum(p == y for p, y in r) / len(r), 1), round(100 * sum(y for _, y in r) / len(r), 1), len(r)) for h, r in res.items()}


def wf_load():
    try:
        w = json.load(open(WF_FILE, encoding='utf-8'))
        if all(isinstance(q, (int, float)) for q in list(w['y1']) + list(w['d90'])) and len(w['y1']) == 2 and len(w['d90']) == 2 and dt.date.fromisoformat(w['date']): return w
    except Exception: pass
    return None


def wf_refresh(m, bar):
    """回傳 (回測數字, 狀態)。狀態：cached 沿用存檔、refreshed 重跑並寫檔、held 新數字和卡片結論不合所以不採用、fallback 用程式裡的備用值"""
    cur = wf_load()
    if cur and (dt.date.fromisoformat(bar) - dt.date.fromisoformat(cur['date'])).days < WF_DAYS: return cur, 'cached'
    try:
        w = m.walk(); y, d = w[365], w[90]
        new = dict(date=bar, since=2016, y1=[round(y[0]), round(y[1])], d90=[round(d[0]), round(d[1])], days=[y[2], d[2]], raw=dict(y1=[y[0], y[1]], d90=[d[0], d[1]]),
                   note='歷史相似日的回頭測試（walk-forward）：[這個方法猜對 %%, 每天都猜漲 %%]；pipeline/next/simdays.py 每 %d 天重跑一次' % WF_DAYS)
    except Exception as e:
        print('simdays WF failed:', e); return cur or WF, 'cached' if cur else 'fallback'
    if not (new['y1'][0] - new['y1'][1] < 3 and new['d90'][0] < new['d90'][1]):   # 卡片寫的是「一年和每天猜漲差不多、90 天更差」
        print('simdays WF held: 新回測 %s 和卡片上的結論不合，沿用舊數字，請看 simdays.py 的文字要不要改' % new['raw']); return cur or WF, 'held'
    try:
        with open(WF_FILE, 'w', encoding='utf-8') as f: json.dump(new, f, ensure_ascii=False, indent=1); f.write('\n')
    except Exception as e: print('simdays WF not saved:', e)
    return new, 'refreshed'


# ── 卡片 ──
M = '−'
def pc0(v): return ('+' if v > 0 else M if v < 0 else '') + '%d%%' % round(abs(v))
def ymz(s): return s[:7].replace('-', '/')
MON = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
def yme(s): return '%s %s' % (MON[int(s[5:7]) - 1], s[:4])
def ddz(e): return '沒再跌破當天' if e['dd'] > -1 else '最深再跌 %d%%' % round(abs(e['dd']))
def dde(e): return 'never below that day' if e['dd'] > -1 else 'as much as %d%% lower first' % round(abs(e['dd']))


def card(R):
    from say_data import own
    E = R['eps']; e0 = E[0]; n = len(E); nup = sum(1 for e in E if e['r365'] > 0); B = R['base']; wf = R['wf']; nm = {q['k']: q for q in R['inds']}
    worst = min(E, key=lambda e: e['dd']); COL = ['c4', 'c3', 'c5', 'k2']; DEEP = -15
    # 顏色（全站規則：紅＝往下）：最像的那一次白色粗線；之後一年內先再跌 15% 以上的用紅色，圖例寫明跌多少；其他冷暖色交錯
    col = lambda i, e: 'dn' if e['dd'] <= DEEP else 'ink' if i == 0 else COL[(i - 1) % 4]
    tgz = lambda i, e: (lambda a: '（%s）' % '，'.join(a) if a else '')((['最像'] if i == 0 else []) + (['先再跌 %d%%' % round(abs(e['dd']))] if e['dd'] <= DEEP else []))
    tge = lambda i, e: (lambda a: ' (%s)' % ', '.join(a) if a else '')((['closest'] if i == 0 else []) + (['fell %d%% more first' % round(abs(e['dd']))] if e['dd'] <= DEEP else []))
    near_z = '、'.join(nm[k]['zh'] for k in e0['near']); near_e = ', '.join(nm[k]['en'] for k in e0['near']); f0 = e0['far'][0]
    lst_z = '、'.join('%s 一年後 %s（%s）' % (ymz(e['d']), pc0(e['r365']), ddz(e)) for e in E)
    lst_e = '; '.join('%s: %s a year on (%s)' % (yme(e['d']), pc0(e['r365']), dde(e)) for e in E)
    wz = '但 %s 那次一年內先再跌了 %d%%' % (ymz(worst['d']), round(abs(worst['dd']))) if worst['dd'] <= DEEP else '其間最深再跌 %d%%' % round(abs(worst['dd']))
    we = 'but after %s price first fell another %d%% within the year' % (yme(worst['d']), round(abs(worst['dd']))) if worst['dd'] <= DEEP else 'with a deepest further fall of %d%%' % round(abs(worst['dd']))
    sz = '指標讀數最像今天的是 %s。最像的 %d 次裡 %d 次一年後比當時高，%s；回頭測這個方法，猜方向沒有比「每天都猜漲」準，只當歷史對照。' % (ymz(e0['d']), n, nup, wz)
    se = 'The readings most like today\'s were in %s. Of the %d closest matches, %d were higher a year later, %s; back-tested, this method called direction no better than always guessing up, so it is a history comparison only.' % (yme(e0['d']), n, nup, we)
    c = dict(k='simd', zh='歷史相似日：指標讀數最像今天的時候', en='Similar Days in History', hz='讀數最像今天的一次', he='Closest match to today\'s readings', hs=dict(f='txt', v=ymz(e0['d']), ve=yme(e0['d'])),
             src='Daybreak · {d}', srce='Daybreak · {d}',
             xy=dict(xk='days', log=1, f='xpct', z0=['當天', 'Day 0', 'day 0'],
                     series=[dict(zh=ymz(e['d']) + tgz(i, e), en=yme(e['d']) + tge(i, e), col=col(i, e), w=2.4 if i == 0 else 1.6 if e['dd'] <= DEEP else 1.4, op=1 if i == 0 or e['dd'] <= DEEP else .8, rows=e['path']) for i, e in enumerate(E)],
                     ref=dict(v=1, col='k2', zh='當天收盤', en='Match-day close')),
             dz='這是什麼：拿 %d 個鏈上和週期指標今天的讀數（估值、長短期持有者的盈虧、已實現損益、老幣移動、礦工、賣壓、流動性），各自換成「在 2013 年以來排第幾」的百分位，再到歷史上找這些百分位合起來最接近今天的日子。前後 60 天內算同一次，只找一年以前的，列出最像的 %d 次。'
                '怎麼看這張圖：每條線是一次相似日之後一年的價格，起點都對齊在 0%%（相似日當天的收盤）；白色粗線是最像的那一次，紅線是之後一年內先再跌 15%% 以上的。線在 0%% 上面代表之後比當時高，下面代表比當時低。'
                '要保留的地方：只有 %d 次可以比。而且回頭測這個方法（每一天只用當時看得到的資料，找最像的 5 次、多數決猜之後漲或跌），%d 年以來猜一年後的方向對了 %d%%，和「每天都猜漲」的 %d%% 差不多；猜 90 天後是 %d%% 對 %d%%，反而更差。所以它只能拿來看「過去像這樣的時候後來怎麼走」，不能拿來猜方向。'
                % (R['n'], n, n, wf['since'], wf['y1'][0], wf['y1'][1], wf['d90'][0], wf['d90'][1]),
             de='What it is: today\'s readings on %d on-chain and cycle indicators (valuation, long- and short-term holder profit and loss, realized profit and loss, old-coin movement, miners, sell pressure, liquidity) are each turned into a percentile against their own history since 2013, and history is searched for the days whose percentiles sit closest to today\'s. Hits within 60 days count as one episode, only days more than a year back qualify, and the %d closest are listed. '
                'How to read it: each line is price over the year after one match, all starting at 0%% (the close on the match day); the thick white line is the closest match, and a red line marks an episode that first fell 15%% or more within the year. Above 0%% means higher than that day, below means lower. '
                'Caveats: there are only %d episodes. Back-tested (each day using only data available then, taking the five closest matches and a majority vote on up or down), the method got the one-year direction right %d%% of the time since %d, about the same as the %d%% from always guessing up; at 90 days it was %d%% against %d%%, which is worse. It shows how similar moments played out; it does not forecast direction.'
                % (R['n'], n, n, wf['y1'][0], wf['since'], wf['y1'][1], wf['d90'][0], wf['d90'][1]))
    c['say'] = own([
        ('最像的一次', 'Closest match', ymz(e0['d']), yme(e0['d']), 'neu',
         '%d 個指標的百分位平均只差 %s 個百分點。最接近的是%s；差最多的是%s（當時第 %d 百分位、現在第 %d）。那天之後 90 天 %s、一年 %s，一年內%s。' % (R['n'], ('%.0f' % e0['dist']), near_z, nm[f0['k']]['zh'], f0['then'], f0['now'], pc0(e0['r90']), pc0(e0['r365']), ddz(e0)),
         'Across %d indicators the percentiles differ by about %.0f points on average. Closest: %s; furthest apart: %s (percentile %d then, %d now). After that day price was %s at 90 days and %s at one year, %s within the year.' % (R['n'], e0['dist'], near_e, nm[f0['k']]['en'], f0['then'], f0['now'], pc0(e0['r90']), pc0(e0['r365']), dde(e0))),
        ('%d 次之後的一年' % n, 'The year after each', '%d 次較高' % nup, '%d of %d higher' % (nup, n), 'neu', lst_z + '。', lst_e + '.'),
        ('和隨便一天比', 'Versus any day', '沒有比較準', 'No better', 'neu',
         '2013 年以來隨便挑一天，一年後有 %d%% 比當時高，一年內最深再跌的中位數是 %d%%。回頭測這個方法猜一年後的方向：對 %d%%，每天都猜漲是 %d%%。只作讀值。' % (B['up365'], abs(B['dd']), wf['y1'][0], wf['y1'][1]),
         'Pick any day since 2013: %d%% were higher a year later, with a median deepest further fall of %d%% within the year. Back-tested, this method called the one-year direction right %d%% of the time; always guessing up scored %d%%. A reading only.' % (B['up365'], abs(B['dd']), wf['y1'][0], wf['y1'][1]))],
        sz, se)
    c['say']['hz'] = ['每條線是一次「指標讀數最像今天」的日子之後一年的價格，起點都是 0%（當天的收盤）；白色粗線是最像的那一次，紅線是之後先再跌 15% 以上的。', '線在 0% 上面代表之後比當時高。看的是這幾次各自怎麼走、差多少，不是平均。', '只有 %d 次，而且回測這個方法猜方向沒有比每天都猜漲準：只當歷史對照。' % n]
    c['say']['he'] = ['Each line is price over the year after one day whose readings were most like today\'s, starting at 0% (that day\'s close); the thick white line is the closest match, red marks one that first fell 15% or more.', 'Above 0% means higher than that day. Look at how differently the episodes played out, not at an average.', 'There are only %d, and back-tested the method calls direction no better than always guessing up: a history comparison only.' % n]
    if R['changed']:
        c['sig'] = [dict(tz='最像今天的歷史日子換了：%s → %s' % (ymz(R['prev']), ymz(e0['d'])), te='Closest historical match changed: %s → %s' % (yme(R['prev']), yme(e0['d'])), fz='', fe='',
                         mz='指標合起來最像今天的那一次換了一段時期；只作讀值，不代表方向。', me='The episode most like today across the indicators has switched; a reading only, not a direction.',
                         rz='每天重算；相差 90 天以上才算換了。', re='Recomputed daily; counted as a change only when the two are more than 90 days apart.', new=1, d=1, on=0)]
    return c


def daily_px(L):
    """每日收盤（2012 年起）：流動性週期那份資料帶的 Bitview 收盤；3 天一點的卡片數列內插會把 2022/06 這種急跌日的價格算錯"""
    try:
        d = {int(r[0]): float(r[2]) for r in L['flows']['rc_liq']['li']['rows'] if len(r) > 2 and isinstance(r[2], (int, float)) and r[2] > 0}
        return sorted(d.items()) if len(d) > 3000 else None
    except Exception: return None


def apply(chapters, L):
    """算好放進 L['cycle']['simdays']（leans.simd 用），卡片插進週期頁「和歷史比」（減半後 MVRV 後面）。出錯就不出卡，不擋建置"""
    X = {}
    for ch in chapters:
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []: X.setdefault(c['k'], c)
    T = (dt.date.fromisoformat(L['meta']['bar_date']) - EP).days
    m = Model(X, T, daily_px(L))
    if len(m.F) < MINF: return dict(skipped='only %d indicators fresh' % len(m.F))
    R = m.today()
    if len(R['eps']) < 3: return dict(skipped='too few episodes')
    R['wf'], wfs = wf_refresh(m, L['meta']['bar_date'])
    cy = next(ch for ch in chapters if ch['id'] == 'cycle'); g = next(g for g in cy['groups'] if g.get('zh') == '和歷史比')
    ks = [c['k'] for c in g['charts']]; g['charts'].insert(ks.index('mvrvh') + 1 if 'mvrvh' in ks else min(1, len(ks)), card(R))
    L.setdefault('cycle', {})['simdays'] = {k: v for k, v in R.items() if k != 'eps'} | dict(eps=[{k: v for k, v in e.items() if k != 'path'} for e in R['eps']])
    return dict(n=R['n'], top=[(e['d'], e['dist']) for e in R['eps']], prev=R['prev'], changed=R['changed'], wf=(wfs, R['wf']['date'], list(R['wf']['y1']), list(R['wf']['d90'])))


if __name__ == '__main__':
    import json, os, sys, glob
    REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); X = {}
    def walk(o):
        if isinstance(o, dict):
            if 'k' in o and isinstance(o.get('rows'), list): X.setdefault(o['k'], o)
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    for f in glob.glob(os.path.join(REPO, 'data', 'next-*.js')):
        s = open(f, encoding='utf-8').read(); walk(json.JSONDecoder().raw_decode(s[s.index('"]=') + 3:])[0])
    L = json.load(open(os.path.join(REPO, 'data', 'latest.json'), encoding='utf-8'))
    T = max(r[0] for r in X[PRICE[0]]['rows']); m = Model(X, T, daily_px(L)); R = m.today()
    print(iso(T), 'indicators', m.F)
    for e in R['eps']: print({k: v for k, v in e.items() if k != 'path'})
    print('base', R['base'], '| prev', R['prev'], 'changed', R['changed'])
    if '--walk' in sys.argv: print('walk-forward K=5 {天數: (猜對 %, 每天都猜漲 %, 測試天數)}', m.walk())
