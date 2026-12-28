# -*- coding: utf-8 -*-
"""新版自己產生的讀數（2026-11-17 起，手機長頁改版第二步：舊版網站停用的第三步）。
規則（page.html ㉞-7，使用者照建議）：每張卡一句結論（40 字內）＋最多三條事實（每條 50 字內）＋收起的「怎麼讀」三行。
數字都從 data/latest.json（L）讀；回測的統計在資料流程裡已經算好（collect.py、oc_extra.py 等），這裡只組句子。
「怎麼讀這張圖」是固定說明，從舊版凍結在 how.json，不再每天從舊版抽。
做好的頁：買盤（reads_buy）、週期（reads_cycle）、賣壓（reads_sell）、價位（reads_lv）、槓桿（reads_lev）；say_data.attach 遇到 say['own'] 的卡片就不再掛舊版的讀數（資料來源、異動照舊）。只作讀值。"""
import json, os, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
HOW = json.load(open(os.path.join(HERE, 'how.json'), encoding='utf-8')) if os.path.exists(os.path.join(HERE, 'how.json')) else {}
M = '−'
HOWX = {}   # 各頁模組補的「怎麼讀」（舊版沒有的卡片）
def sg(v, d=1):
    s = ('%.' + str(d) + 'f') % abs(v); return ('+' if v > 0 and float(s) else M if v < 0 and float(s) else '') + s
def pc(v, d=1): return sg(v, d) + '%'
def pu(v, d=1): return (('%.' + str(d) + 'f%%') % v).replace('-', M)   # 2026-12-05 負值原本印成 -11.4%
def n0(v): return format(int(round(v)), ',')
def sn0(v): return ('+' if v > 0 else M if v < 0 else '') + n0(abs(v))
def wan(v, sign=True):
    a = abs(v); s = (('%.1f' % (a / 1e4)).rstrip('0').rstrip('.') + ' 萬顆') if a >= 1e4 else n0(a) + ' 顆'
    return (('+' if v > 0 else M if v < 0 else '') if sign else '') + s
def kb(v, sign=True):
    a = abs(v); s = ('%.2fM BTC' % (a / 1e6)) if a >= 1e6 else (('%.1f' % (a / 1e3)).rstrip('0').rstrip('.') + 'K BTC') if a >= 1e4 else n0(a) + ' BTC'
    return (('+' if v > 0 else M if v < 0 else '') if sign else '') + s
def yi(musd, sign=True):   # 百萬美元 → 億美元
    a = abs(musd); s = ('%.2f 億美元' % (a / 100)) if a >= 100 else ('%d 百萬美元' % round(a))
    return (('+' if musd > 0 else M if musd < 0 else '') if sign else '') + s
def bn(musd, sign=True):
    a = abs(musd); s = ('$%.2fB' % (a / 1000)) if a >= 1000 else ('$%dM' % round(a))
    return (('+' if musd > 0 else M if musd < 0 else '') if sign else '') + s
def md(d): return '%d/%d' % (int(d[5:7]), int(d[8:10]))
def ymd(d): return d.replace('-', '/')
def ym(d): return d[:7].replace('-', '/')
MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
def mde(d): return '%s %d' % (MON[int(d[5:7]) - 1], int(d[8:10]))
def ymde(d): return '%s %d, %s' % (MON[int(d[5:7]) - 1], int(d[8:10]), d[:4])
def yme(d): return '%s %s' % (MON[int(d[5:7]) - 1], d[:4])
def ord_en(n): n = int(round(n)); return '%d%s' % (n, 'th' if 10 < n % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th'))
def mvs(L, d1, days):
    """疑似搬錢包日（move_days.py）裡，d1 之前 days 天內（不含 d1 減 days 那天、含 d1）有收盤價和顆數的那幾天。2026-12-18 使用者「都是1」：籌碼、成本線的卡也標出來"""
    import datetime as _dt
    e = _dt.date.fromisoformat(d1); r = []
    for m in ((L.get('onchain') or {}).get('moves') or {}).get('days') or []:
        if m.get('px') and m.get('btc') and 0 <= (e - _dt.date.fromisoformat(m['date'])).days < days: r.append(m)
    return r
def lth_moves(o, d1=None, days=30):
    """長期持有者的幣被搬動的日子 [(日期, 顆數)]：疑似搬錢包日（move_days.py）、交易所公告搬的老幣（exch_moves，平均幣齡 155 天以上的那幾筆）、1 年以上供給單日大跌的疑似搬家（onchain.ad.moves）。
    d1 給了就只回 d1 之前 days 天內（含 d1）的；沒給回全部。幣一搬就重新算持有時間，長期持有者的 30 天淨增減會突然掉很多（2026-12 掉到 −173.7 萬顆）。
    欄位不在（舊的 latest.json）就回空的"""
    import datetime as _dt
    e = _dt.date.fromisoformat(d1) if d1 else None; near = lambda d: e is None or 0 <= (e - _dt.date.fromisoformat(d)).days < days; M = {}
    for m in (o.get('moves') or {}).get('days') or []:
        if m.get('btc') and m.get('date') and near(m['date']): M[m['date']] = M.get(m['date'], 0) + m['btc']
    for m in ((o.get('exchange') or {}).get('exchange_moves_bv') or {}).get('moves') or []:
        if m.get('btc') and m.get('date') and near(m['date']) and (m.get('cdd') or 0) / m['btc'] >= 155: M[m['date']] = M.get(m['date'], 0) + m['btc']
    for m in (o.get('ad') or {}).get('moves') or []:   # 1 年以上沒動的供給單日大跌（stage_viz 的疑似搬家，例：2025-11-22 46.8 萬顆）；和上面同一天的是同一批，取大的
        if m.get('btc') and m.get('start') and near(m['start']): M[m['start']] = max(M.get(m['start'], 0), m['btc'])
    return sorted(M.items())
def lth_excl(o, rows=None, col=2, win=30, back=155):
    """扣掉搬錢包之後的長期持有者 30 天淨增減（2026-12-26 使用者：「我們的數據可以把搬錢包的數據排除的部分表示出來嗎？避免失真」）。
    這個數列來自 bitcoin-data，交易所公告的搬移沒有像 Bitview 那幾條一樣修過（exch_moves.fix_bv 只修 Bitview）。這裡用估計的：
    每個搬錢包日（lth_moves），看淨部位在那一步比平常多掉多少（和前 15 步的中位數比），最多算到搬動的顆數，這一塊就是搬錢包造成的；
    搬動的顆數是公鑰已曝光供給的變化，不一定全是長期持有者的幣（12/16–17 搬了 57.3 萬顆，淨部位只多掉約 23 萬顆），所以不能直接加回整筆。
    之後 30 天的讀數把這一塊加回去；155 天後這批幣放滿又算回長期持有者，那時再扣掉。
    rows＝[[日序, …, 原始讀數]]（預設 lth_color 的 rows，隔天取樣也可以）。回傳 dict(ev＝[(生效日序, 估計顆數, [日期], 搬動顆數)], f＝函式(日序)→要加回的顆數,
    raw／adj＝最新的原始和扣掉後、cut＝最新讀數裡扣掉多少、days＝還在 30 天窗裡的搬錢包日、pct＝扣掉後在整段（扣掉後）歷史的百分位、adjs＝每一列扣掉後)；沒有搬錢包日或資料不夠回 None"""
    import bisect, datetime as _dt
    rows = rows if rows is not None else ((o.get('lth_color') or {}).get('rows') or [])
    R = [(r[0], r[col]) for r in rows if len(r) > col and r[col] is not None]
    M = lth_moves(o)
    if len(R) < 20 or not M: return None
    X = [x for x, _ in R]; V = [v for _, v in R]; E0 = _dt.date(1970, 1, 1); G = {}
    for d, b in M:
        m = (_dt.date.fromisoformat(d) - E0).days; i = bisect.bisect_left(X, m)
        if 0 < i < len(X) and X[i] - X[i - 1] <= 7: g = G.setdefault(i, [0, []]); g[0] += b; g[1].append(d)
    ev = []
    for i in sorted(G):
        cap, ds = G[i]; base = sorted(V[j] - V[j - 1] for j in range(max(1, i - 15), i) if j not in G and X[j] - X[j - 1] <= 7)
        med = base[len(base) // 2] if len(base) >= 5 else 0
        est = min(cap, max(0, -(V[i] - V[i - 1] - med)))
        if est > 0: ev.append((X[i], round(est), ds, cap))
    if not ev: return None
    f = lambda x: sum(e for t, e, _, _ in ev if x - win < t <= x) - sum(e for t, e, _, _ in ev if x - win < t + back <= x)
    adjs = [v + f(x) for x, v in R]; a = adjs[-1]
    return dict(ev=ev, f=f, raw=V[-1], adj=a, cut=a - V[-1], days=[d for t, _, ds, _ in ev if X[-1] - win < t <= X[-1] for d in ds],
                pct=100.0 * (sum(1 for q in adjs if q < a) + sum(1 for q in adjs if q == a) / 2.0) / len(adjs), adjs=adjs, xs=X)
def dlist(ms, en=False): return (', ' if en else '、').join((mde if en else md)(m['date']) for m in ms)
def sth_ex(S, c, ms):
    """把疑似搬錢包的幣從短期持有者拿掉：幣一搬就算成短期持有者、成本記成當天收盤。S＝短期持有者顆數，c＝成本"""
    n = sum(m['btc'] for m in ms); v = sum(m['btc'] * m['px'] for m in ms)
    return (S * c - v) / (S - n) if S > n else None
def it(kz, ke, vz, ve, tone, dz, de, view=0, cz='', ce='', sh=None):
    """sh＝(中, 英)：分享截圖也要看到的一句短註（2026-12-18 長文：疑似搬錢包的提示截圖看不到），page.html 放在頁尾上方"""
    return dict(kz=kz, ke=ke, vz=vz, ve=ve, tone=tone, dz=dz, de=de, view=view, cz=cz, ce=ce, sh=sh)
def say(k, sz, se, items):
    """組成卡片的 say：和 say_data.own 同一個格式，多一個 own＝1"""
    from say_data import heads, wan as wz
    out = []
    for q in items[:3]:
        hm, hme = heads(wz(q['dz']), q['de'])
        out.append(dict(kz=q['kz'], ke=q['ke'], vz=wz(q['vz']), ve=q['ve'], tone=q['tone'] if q['tone'] in ('up', 'down', 'warn') else 'neu', dz=wz(q['dz']), de=q['de'], cz=q['cz'], ce=q['ce'], view=q['view'], hm=hm, hme=hme, **({'sh': [wz(q['sh'][0]), q['sh'][1]]} if q.get('sh') else {})))
    h = HOW.get(k) or ({'hz': HOWX[k][0], 'he': HOWX[k][1]} if k in HOWX else {})
    return dict(items=out, sz=wz(sz), se=se, hz=list(h.get('hz') or []), he=list(h.get('he') or []), own=1)

def apply(chapters, L, N=None, E=None):
    """把做好的頁的讀數掛到卡片上；某一張出錯就跳過那一張（照舊用舊版的），不影響其他"""
    import reads_buy, reads_cycle, reads_sell, reads_lv, reads_lev
    F = {}; X = {}
    for m_ in (reads_buy, reads_cycle, reads_sell, reads_lv, reads_lev):
        F.update(m_.CARDS); HOWX.update(getattr(m_, 'HOWX', {}))
    for ch in chapters:
        for g in ch['groups']:
            for c in g['charts']: X.setdefault(c['k'], c)
    done, bad = [], []
    for k, fn in F.items():
        if k not in X: continue
        try:
            r = fn(L)
            if r: X[k]['say'] = say(k, *r); done.append(k)
        except Exception as e: bad.append('%s: %s' % (k, e))
    nl = lean(X, L)
    import odds as _od   # 2026-12-28 看法照機率給（odds.py）：規則先說狀態，過去像現在這樣之後的漲跌和平常比，決定給不給方向、多強。AI 判讀不能改有機率可查的方向
    print('odds', _od.apply(X, L, _prev(L)))
    # 2026-11-17 使用者：「先把今天的主卡用 Opus 5.5 更新一遍，我看看效果」。判讀檔的 cards＝每段主卡的綜合判讀（AI 寫，日期要等於資料日），
    # 蓋掉規則產生的一句結論；沒有或過期就照舊用規則的句子。偏向（我們的看法）照舊由 leans.py 決定
    nc = 0
    if N and N.get('date') == L['meta']['bar_date']:
        ce = (E or {}).get('cards') or {} if (E or {}).get('date') == N.get('date') else {}
        for k, z in (N.get('cards') or {}).items():
            c = X.get(k); ln = z.get('lean') if isinstance(z, dict) else None; z = z.get('text') if isinstance(z, dict) else z
            if c is None or not c.get('say') or not z: continue
            c['say']['sz'] = z; c['say']['se'] = ce.get(k) or c['say'].get('se') or z; c['say']['ai'] = 1; nc += 1
            import leans as _ln9
            if ln == 'up' and k in _ln9.NOBULL: ln = 'neu'   # 2026-12-22 離頂部遠不代表接近底部
            if ln and _od.active(L): ln = next((q['tone'] for q in c['say'].get('items') or [] if q.get('view')), ln)   # 2026-12-28 方向照機率，句子照 AI 的（cards_write.py 會擋方向不同的句子）
            if ln in ('up', 'down', 'neu'):   # 判讀句自己的方向：卡片上的偏向膠囊和每段答案的統計都用它，不和句子打架（2026-11-17）
                for q in c['say'].get('items') or []:
                    if not q.get('view'): continue
                    if q.get('tone') != ln:   # 2026-12-05 全站查錯：AI 改了方向，標籤和理由還是規則的（fh「槓桿不擁擠」配偏空、pr-us「美國買盤偏弱」配中性）。
                        #   標籤換成方向本身，理由寫「單看這張是什麼、綜合判成什麼」，翻面條件是規則那個方向的，拿掉
                        lz, le = {'up': ('偏多', 'Bullish'), 'down': ('偏空', 'Bearish'), 'neu': ('中性', 'Neutral')}[ln]
                        q['dz'] = '單看這張：%s（%s）。綜合其他資料判為%s，理由見上方結論。' % (q['vz'], q.get('dz', '').rstrip('。'), lz)
                        d_ = q.get('de', '').rstrip('.'); d_ = d_[:1].lower() + d_[1:] if d_[1:2].islower() else d_
                        q['de'] = 'This chart alone: %s (%s). Weighed with the rest it reads %s; see the summary above.' % (q['ve'][:1].lower() + q['ve'][1:] if q['ve'][1:2].islower() else q['ve'], d_, le.lower())
                        q['vz'], q['ve'], q['cz'], q['ce'] = lz, le, '', ''
                    q['tone'] = ln
    return dict(done=len(done), bad=bad, lean=nl, cards=nc)

def _prev(L):
    """前一個資料日每張卡的方向（data/leans.json），給 odds.py 的緩衝帶用"""
    try: H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'leans.json'), encoding='utf-8')).get('hist') or {}
    except Exception: return {}
    d = max((x for x in H if x < L['meta']['bar_date']), default=None); return H.get(d) or {}

def lean(X, L):
    """每張指標卡的偏向（leans.py，2026-11-17 使用者：「指標偏多還是空要有」）：放成讀數裡的「我們的看法」（view＝1），排在最前面；原本的看法換掉"""
    import leans
    n, bad = 0, []
    for k, fn in leans.FN.items():
        c = X.get(k)
        if c is None or not c.get('say') or c['say'].get('copy'): continue
        try: v = fn(L)
        except Exception as e: bad.append('%s: %s' % (k, e)); continue
        if not v: continue
        t, vz, ve, dz, de, cz, ce = v
        y = c['say']; y['items'] = [q for q in y.get('items') or [] if not q.get('view')]
        y['items'].insert(0, dict(kz='我們的看法', ke='Our view', vz=vz, ve=ve, tone=t if t in ('up', 'down') else 'neu', dz=dz, de=de, cz=cz, ce=ce, view=1, hm='', hme='')); n += 1
    return dict(n=n, bad=bad)
