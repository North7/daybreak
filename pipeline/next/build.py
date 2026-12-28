# -*- coding: utf-8 -*-
"""首頁的建置（2026-11-11 起取代舊版；舊版 2026-11-17 從倉庫刪除，讀數全部由 reads.py 產生）：
1. 從 data/latest.json、data/notes*.json 組出每一頁、每張圖要用的資料（site_data.py 和各頁的 *_data.py）。
3. 寫 data/next.js（window.DAYBREAK_NEXT），並把 page.html 寫成 app/index.html（只換資料檔的版本號）。
   2026-11-20 根網址改放介紹頁（pipeline/intro/build.py 寫根目錄的 index.html），數據頁搬到 /app/。
   2026-11-15 瘦身：卡片多的頁（週期、價位、賣壓、買盤、槓桿）的卡片另外寫成 data/next-<頁>.js，點到那一頁才載（頁面閒下來時也會先在背景載）。
   data/next.js 裡這幾頁只留每張卡的代號、名稱這些小欄位（ops/post/next_shot.py 的目錄照樣讀得到），和每頁的主圖（桌機分頁卡片上的小圖要用）。
用法：python3 pipeline/next/build.py（舊的 --no-interp 參數照收，不再有作用）
      python3 pipeline/next/build.py --tally <輸出檔> [--latest <latest.json>]：只算每張卡今天的看法給日報數張數（pipeline/brief.py），
      用當天資料、不管網站是不是還停在上一期，除了輸出檔什麼都不寫（2026-12-23）
每日資料流程（daily.yml）和日報推送後（share.yml）都會跑一次。"""
# 2026-12-20 repo 瘦身：latest.json、data/next*.js、app/index.html 不在 main，放在 site-data 分支；讀之前先確認工作目錄裡有最新的（pipeline/sdata.py）
try:
    import importlib.util as _iu, os as _os
    _sp = _iu.spec_from_file_location('sdata', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'pipeline', 'sdata.py'))
    _sd = _iu.module_from_spec(_sp); _sp.loader.exec_module(_sd); _sd.need()
except Exception as _e: print('sdata:', _e, file=__import__('sys').stderr)
import json, os, sys, datetime as dt, bisect
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import subprocess, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
_arg = lambda f: sys.argv[sys.argv.index(f) + 1] if f in sys.argv else None
TALLY = _arg('--tally')
L = json.load(open(_arg('--latest') or os.path.join(REPO, 'data', 'latest.json'), encoding='utf-8'))
def _closed(L):
    """短期持有者 SOPR、獲利與虧損退回最後一根收盤那天（2026-12-28）：來源白天多給的「今天」只有半天。新資料在 coc._trace 就擋掉了，這裡處理已經存進 latest.json 的"""
    e = (dt.date.fromisoformat(L['meta']['bar_date']) - dt.date(1970, 1, 1)).days; O, day = L.get('onchain') or {}, L['meta']['bar_date']
    cut = lambda x: bool(x and x.get('rows') and x['rows'][-1][0] > e and x.update(rows=[r for r in x['rows'] if r[0] <= e], date=day) is None)
    s = ((L.get('chips') or {}).get('viz') or {}).get('sopr'); v = (O.get('viz') or {}).get('sth-sopr'); p = O.get('sth_pnl'); m = (O.get('metrics') or {}).get('sth-sopr')
    if cut(s): s['value'] = s['rows'][-1][1]
    if cut(v):
        v['last'] = v['rows'][-1][1]
        if m: m.update(date=day, ma7=v['rows'][-1][1], value=v['rows'][-1][2])
    if cut(p): r = p['rows'][-1]; p.update(profit=r[1], loss=r[2], ratio=round(r[1] / r[2], 2) if r[2] else None)
_closed(L)
# 2026-12-20 repo 瘦身：latest.json 不在 main，每日判讀的排程改不到它。排程查到 ETF 暫定值時只在 data/etf.json 加一列（partial），這裡補進來
try:
    _er = json.load(open(os.path.join(REPO, 'data', 'etf.json'), encoding='utf-8')).get('rows') or []; _le = (L.get('flows') or {}).get('etf') or []
    _nw = [r for r in _er if r.get('partial') and _le and r.get('d') and r['d'] > _le[-1]['d']]
    if _nw: L['flows']['etf'] = _le + _nw; print('etf partial rows from etf.json:', [r['d'] for r in _nw])
except Exception as e: print('etf partial overlay failed', e)
N = json.load(open(os.path.join(REPO, 'data', 'notes.json'), encoding='utf-8'))
# 2026-11-19 使用者同意 Gemini 的建議：發現與追蹤的文字裡出現「2026-11-16-1」這種原始代號，讀者看不懂。顯示時換成「11/16 第 1 則發現」／"finding 1 of Nov 16"
#   （id、since 欄位本身不動；notes_lint 也會擋，這裡是寫漏時的保險）
import re as _re
_RID = _re.compile(r'( ?)(?<![\d-])(20\d\d)-(\d\d)-(\d\d)-(\d{1,2})(?![\d-])( ?)')   # 中文：前面的空格留著（數字前），後面的拿掉（換成的字以中文結尾）
_MON = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
def _rid(o, en, k=''):
    if isinstance(o, dict): return {k_: (v if k_ in ('id', 'since') else _rid(v, en, k_)) for k_, v in o.items()}
    if isinstance(o, list): return [_rid(v, en, k) for v in o]
    if isinstance(o, str): return _RID.sub((lambda m: '%sfinding %d of %s %d%s' % (m[1], int(m[5]), _MON[int(m[3]) - 1], int(m[4]), m[6])) if en else (lambda m: '%s%d/%d 第 %d 則發現' % (m[1], int(m[3]), int(m[4]), int(m[5]))), o)
    return o
N = _rid(N, False)
# 2026-11-18 使用者：「右邊寫 17 日收盤版，但看起來判讀內容沒變」。整期一起換（2026-11-06 的規則，舊版 app.js 的 HELD；新版漏了）：
#   資料管線先寫好新一天的 latest.json，日報判讀約 15–30 分鐘後才提交。這段時間判讀還是上一期，就整期沿用上一份數字（latest.prev.json，
#   pipeline/build.py 換日前存的），日期、價格、卡片都和判讀對得上；判讀一提交（share.yml 重建）就整期換新
HELD = None
try:
    _pf = os.path.join(REPO, 'data', 'latest.prev.json')
    if not TALLY and N.get('date') != L['meta']['bar_date'] and os.path.exists(_pf):
        _P = json.load(open(_pf, encoding='utf-8'))
        if _P['meta']['bar_date'] == N.get('date'): HELD = L['meta']['bar_date']; L = _P
except Exception as e: print('held check failed', e)
print('held', HELD and '%s data waiting for notes; showing %s' % (HELD, L['meta']['bar_date']))
EP = dt.date(1970, 1, 1); dn = lambda s: (dt.date.fromisoformat(s) - EP).days; ymd = lambda n: (EP + dt.timedelta(n)).isoformat()

dw = L['cycle']['dawn']; R = dw['rows']                       # [day, heat, price, stage, dir]
days = [r[0] for r in R]
def align(rows, col, tol=6):
    xs = [r[0] for r in rows]; out = []
    for d in days:
        k = bisect.bisect_right(xs, d) - 1
        out.append(rows[k][col] if k >= 0 and d - xs[k] <= tol and rows[k][col] is not None else None)
    return out
hn = L['onchain']['hnupl']['rows']                             # [day, price, lth, sth]
fg = L['flows']['fng_hist']['rows']                            # [day, price, value]
fu = L['deriv']['fund_hist']['rows']                           # [day, price, 7d avg annualized %]
st = L['flows']['stables']['rows']                             # [day, usd_b]
sm = {r[0]: r[1] for r in st}
def p30(d):
    for k in (30, 31, 29, 32, 28):
        if sm.get(d - k): return round((sm[d] / sm[d - k] - 1) * 100, 2)
    return None
stab = [[r[0], p30(r[0])] for r in st]; stab = [r for r in stab if r[1] is not None]
px = [r[2] for r in R]
mayer = [round(px[i] / (sum(px[i - 39:i + 1]) / 40), 3) if i >= 39 else None for i in range(len(px))]
wk = dict(t0=days[0], n=len(days), heat=[r[1] for r in R], px=px, stg=[r[3] for r in R], dir=[r[4] for r in R],
          nupl=[None if v is None else round(v, 3) for v in align(hn, 3)], fng=align(fg, 2), fund=[None if v is None else round(v, 1) for v in align(fu, 2)],
          stab=align(stab, 1), mayer=mayer)
assert all(days[i + 1] - days[i] == 7 for i in range(len(days) - 1)), 'weekly step'

u = L['chips']['viz']['urpd']; W = u.get('width', 2000); c = L['price']['bar']['c']
band = sorted([b for b in u['band'] if min(50000, c * 0.6) <= b[0] < 126000])   # 2026-12-05 收盤 45K 時固定 50K 下限讓 thick 找不到、整個建置失敗（網站停在前一天），下限改跟著價格
def win(lo, hi, k, more):
    best = None
    for i in range(len(band) - k + 1):
        w = band[i:i + k]
        if w[0][0] < lo or w[-1][0] + W > hi: continue
        t = sum(b[1] for b in w)
        if best is None or (t > best[2] if more else t < best[2]): best = [w[0][0], w[-1][0] + W, t]
    return best
cur = int(c // W) * W
thick = win(c * 0.8, c * 1.25, 5, True)
thin = None if not thick else win(c * 0.8, min(cur, 10**9), 4, False) if thick[0] > c else win(max(thick[1], cur + W), c * 1.2, 4, False)   # 只印在日誌，找不到不能擋建置

sr = [[r[0], r[1]] for r in L['chips']['stress']['rows'][-30:]]
if sr[-1][0] == dn(L['meta']['bar_date']): sr[-1][1] = round(c)
d30 = sr
lv = L['cycle']['levels']; w50 = lv['w50']
lvrows = [[r[0], r[1], r[2], r[4], r[5], r[6]] for r in lv['rows']]   # day, price, sma200, w50, sth cost, true market mean
etf = [[e['d'], e['musd'], 1 if e.get('partial') else 0] for e in L['flows']['etf']]
full = [e for e in L['flows']['etf'] if not e.get('partial')]
sc = L['flows']['stables']; stg = L['cycle']['stage']; fl = L['chips']['flow']
brk = [b for b in w50['breaks'] if b.get('weeks') is not None]
import oc_data
E_ = _rid(json.load(open(os.path.join(REPO, 'data', 'notes.en.json'), encoding='utf-8')), True) if os.path.exists(os.path.join(REPO, 'data', 'notes.en.json')) else None
import site_data
SITE = site_data.build(L, N, E_, dn)
import simdays   # 2026-12-08 歷史相似日卡（simdays.py）：讀各頁卡片已經算好的數列，要在拆卡之前；出錯只印出來、不出卡
if TALLY: simdays.WF_DAYS = 10**6   # 只算張數時不重跑回測、不寫存檔
try: print('simdays', simdays.apply(SITE['chapters'], L))
except Exception as e: print('simdays failed:', e)
import layout   # 2026-12-07 拆卡和換段（layout.py）：要在讀數、看法、強度、管多久之前
print('layout', layout.apply(SITE['chapters']))
import say_data, reads
_NE = E_
print('reads', reads.apply(SITE['chapters'], L, N, _NE))   # 2026-11-17 新版自己產生的讀數（reads.py），做好的頁不再用舊版的
print('say', say_data.attach(SITE['chapters'], L, held=bool(HELD or TALLY)))   # held 只管 sig_cards 要不要寫 sigcards.json
import ideas1219; print('ideas1219 late', ideas1219.late(SITE['chapters']))   # 2026-12-19 讀數要等 attach 之後才插得進 say（rloss、oi 的讀數是 attach 才掛上）
import stale   # 2026-12-20 沿用舊讀數的卡標上資料日期（stale.py）
try: print('stale', stale.apply(SITE['chapters'], L))
except Exception as e: print('stale failed:', e)
import lean_str   # 2026-12-02 偏向的強度（略偏／明顯／強烈）：要在 AI 判讀蓋過偏向之後算
print('lean strength', lean_str.apply(SITE['chapters'], L))
import horizon   # 2026-12-06 每張圖的看法管多久（短線／中線／長線），看法膠囊、找圖、段落統計用
print('horizon', horizon.apply(SITE['chapters']))
import txtfix   # 2026-12-20 文字最後一道整理（「再跌 −27%」的負號、滿 100 的百萬美元改寫成億）
try: print('txtfix', txtfix.apply(SITE['chapters']))
except Exception as e: print('txtfix failed:', e)
def _exm_note():
    """2026-12-08 交易所公告的內部搬移（pipeline/exch_moves.py）：資料被修過的卡，在「這是什麼」最後加一句說明這筆已經拿掉；
    搬移後 155 天（Bitview 自己把這批幣算回長期持有者）之後不再寫。量子曝險那張是真的變化、沒有拿掉，只說明原因。"""
    e = L['onchain'].get('exchange') or {}; b = e.get('exchange_moves_bv'); m = e.get('exchange_moves') or {}
    if not b or L['meta']['bar_date'] >= b['back']: return 0
    try:   # 2026-12-15 名稱照 Bitview 這邊真的修過的幾組（含資料源已自己修正、流量不再扣的那組），不只流量還在扣的
        sys.path.insert(0, os.path.join(HERE, '..')); import exch_moves as _em0; SN = {x['id']: x for x in _em0.SETS}
        ids = list(dict.fromkeys(q['id'] for q in b.get('moves') or [] if q.get('id') in SN))
    except Exception: SN, ids = {}, []
    wz = '、'.join(SN[i]['zh'] for i in ids) or '、'.join(q['zh'] for q in m.get('sets') or []) or '交易所公告換冷錢包'
    we = ', '.join(SN[i]['en'] for i in ids) or ', '.join(q['en'] for q in m.get('sets') or []) or 'an announced exchange cold-wallet migration'
    qz = ('%.1f' % (b['btc'] / 1e4)).rstrip('0').rstrip('.') + ' 萬顆'; qe = ('%.1f' % (b['btc'] / 1e3)).rstrip('0').rstrip('.') + 'K BTC'
    fz = ' 資料說明：%s，把 %s舊幣搬到新地址。這只是換地址、不是買賣，已經從這張圖的資料裡拿掉。' % (wz, qz)
    fe = ' Data note: %s moved %s of old coins to new addresses. That is a change of address, not a trade, and it has been taken out of this chart\'s data.' % (we, qe)
    xz = ' 資料說明：最近少掉的幣主要來自 %s（%s）：舊地址重複使用過、公鑰已經公開，新地址還沒公開。這是曝險真的變少，沒有從資料裡拿掉。' % (wz, qz)
    xe = ' Data note: most of the recent drop comes from %s (%s): the old addresses had been reused, so their public keys were exposed, and the new ones are not yet. Exposure really fell, so it is left in the data.' % (we, qe)
    FIX = {'lthnet', 'lsrchg', 'sthd', 'levels', 'sthgap', 'hnupl', 'profit', 'agepl', 'oldpl', 'lthrl', 'lthpk', 'lthvs', 'rloss', 'rlossr', 'vddm', 'capflow', 'urpd', 'urpdchg', 'cohort', 'conc'}; n = 0
    for ch in SITE['chapters']:
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []:
                if c.get('k') in FIX or c.get('k') == 'qexp':
                    z, e_ = (xz, xe) if c['k'] == 'qexp' else (fz, fe)
                    c['dz'] = ((c.get('dz') or '') + z).strip(); c['de'] = ((c.get('de') or '') + e_).strip(); n += 1
    return n
try: print('exch moves note', _exm_note())
except Exception as e: print('exch moves note failed:', e)
def _pend_note():
    """2026-12-12 Codex 檢視 03：沒公布地址的搬移（exch_moves.PEND，待核對）。影響到的卡在「這是什麼」最後加一句：哪一天、約多少、還沒扣掉；
    交易所兩張卡的看法另外在 leans.py 改成不表態"""
    sys.path.insert(0, os.path.join(HERE, '..')); import exch_moves as _em
    n = 0
    for ch in SITE['chapters']:
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []:
                for p in _em.pending(L['meta']['bar_date'], c.get('k')):
                    qz = ('%.1f' % (p['btc'] / 1e4)).rstrip('0').rstrip('.') + ' 萬顆'; qe = '%.0fK BTC' % (p['btc'] / 1e3); dz_ = '%d/%d' % (int(p['date'][5:7]), int(p['date'][8:10]))
                    c['dz'] = ((c.get('dz') or '') + ' 資料說明：數字含 %s約 %s（%s 追到；交易所沒有公布地址）。這只是換地址、不是買賣，資料還沒扣掉，%s前後的尖峰不要照字面讀。' % (p['zh'], qz, p['src'], dz_)).strip()
                    c['de'] = ((c.get('de') or '') + ' Data note: the figures include %s of about %s (tracked by %s; the exchange published no addresses). It is a change of address, not a trade, and it is not taken out of the data yet, so read the spike around then with care.' % (p['en'], qe, p['src'])).strip(); n += 1
    return n
try: print('pending moves note', _pend_note())
except Exception as e: print('pending moves note failed:', e)
_MG = layout.merge(SITE['chapters']); print('merge', _MG)   # 2026-12-22 看法一樣的卡收成一張卡的檢視：要在讀數、強度、說明都掛好之後，計票、翻牌、全景之前
if TALLY:   # 2026-12-23 日報 08:15 數張數時，網站的卡片檔還停在上一期（HELD），數到前一天的。這裡看法、強度、管多久、併卡都套完了，交給 brief.py 數
    json.dump(dict(date=L['meta']['bar_date'], notes=N.get('date'), pages={ch['id']: ch.get('groups') or [] for ch in SITE['chapters']}), open(TALLY, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    sys.exit(0)
def _qa_tally():
    """㊵ 今天頁六張概覽卡的偏向：數那一頁每張圖「我們的看法」的方向（和每段答案同一套：AI 判讀的 lean 已經蓋上去），偏空多就偏空、偏多多就偏多、打平是中性"""
    CH = {ch['id']: ch for ch in SITE['chapters']}; out = {}
    for g in (CH.get('today') or {}).get('groups') or []:
        for c in g.get('charts') or []:
            if 'qa' not in c: continue
            n = {}
            for g2 in (CH.get(c.get('go')) or {}).get('groups') or []:
                if g2.get('lab'): continue   # 2026-12-15 研究庫那段不算進偏向張數（layout.LAB）
                for c2 in g2.get('charts') or []:
                    y = c2.get('say') or {}
                    if y.get('copy'): continue
                    v = next((q for q in y.get('items') or [] if q.get('view')), None)
                    if v: n[v['tone']] = n.get(v['tone'], 0) + 1
            if n and not c['qa'].get('nz'):
                c['qa']['n'] = n; c['qa']['tone'] = 'down' if n.get('down', 0) > n.get('up', 0) else 'up' if n.get('up', 0) > n.get('down', 0) else 'neu'
            out[c['k']] = n
    return out
print('qa', _qa_tally())
import cnt, fam, odds; CNT = cnt.counts(SITE['chapters'])
def _lean_flip():
    """2026-11-18 偏向翻牌（page.html ㉟ 1）：data/leans.json 記住每個資料日最後一次的偏向。換了資料日，前一天的那份變成「昨天」；
    今天和昨天不一樣的卡，看法那一項帶 pt＝昨天的偏向、pd＝昨天的資料日，頁面上的偏向膠囊從昨天翻到今天。同一天重跑（share.yml）不動「昨天」"""
    p = os.path.join(REPO, 'data', 'leans.json'); bd = L['meta']['bar_date']
    try: S = json.load(open(p, encoding='utf-8'))
    except Exception: S = {}
    vw = {}
    for ch in SITE['chapters']:
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []:
                v = next((q for q in (c.get('say') or {}).get('items') or [] if q.get('view')), None)
                if v: vw[c['k']] = v
    # 2026-12-12 Codex 檢視 01：12/09、12/10 的紀錄沒提交（share.yml 沒 git add leans.json），12/11 被拿去和 12/08 比，多列 3、漏列 2、前值錯 1。
    #   改成 hist 存最近 14 個資料日各自最後一次的方向；「昨天」＝hist 裡比今天早的最近一天，同一天重跑只覆蓋那一天。前一天缺了，頁面寫「和 12/08 比」不寫「跟昨天比」
    import flipstate, leans, odds   # 邏輯在 flipstate.py（tests/test_pipeline.py 測漏一天、同日重跑、舊格式）
    S = flipstate.update(S, bd, {k: v['tone'] for k, v in vw.items()}, {k: v['lv'] for k, v in vw.items() if v.get('lv') and v.get('tone') in ('up', 'down')}, CNT, {k: v['rt'] for k, v in vw.items() if v.get('rt')})   # 2026-12-08 lv＝強度 1 略偏／2 明顯／3 強烈（lean_str.py），brief 給日報寫「有多確定」
    json.dump(S, open(p, 'w', encoding='utf-8'), ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    P = S.get('prev') or {}; n = rc = 0
    for k, v in vw.items():
        if leans.SINCE.get(k, '') > (S.get('prev_date') or ''): continue   # 規則改了的那一天不算翻轉（不是市場變了）
        if (S.get('prev_date') or '9') < odds.START <= bd:   # 2026-12-28 看法改照機率給的第一天：原規則的方向沒變、只是規則換了的，標成規則調整（rc），不算翻轉
            if P.get(k) and P[k] != v['tone'] and v.get('rt', v['tone']) != v['tone']: v['rc'] = P[k]; rc += 1; continue
        if P.get(k) and P[k] != v['tone']: v['pt'] = P[k]; v['pd'] = S.get('prev_date'); v['fc'] = flipstate.flips(S['hist'], k, bd); n += 1
    return dict(date=bd, prev=S.get('prev_date'), flips=n, rc=rc)
_LF = _lean_flip() if not HELD else None
print('lean flip', _LF if _LF else 'skipped (held)')   # 沿用上一期時不動 leans.json，免得把新一天的紀錄蓋回前一天
def _flip_card():
    """2026-12-08「今天」頁的看法翻轉總表（t_flip）：卡片分層之後，每段標題只寫「今天變 N」，要一頁一頁翻才知道是哪幾張換了方向。
    這裡把全站「我們的看法」和前一個資料日不同的卡列成一張清單（卡名、從什麼翻成什麼、在哪一頁、現在的立場句），放在「跟昨天比」最前面，點卡名跳到那張圖（page.html 的 .rl-j → sgGo）。
    沒有翻轉的日子不出這張卡（不留空框）；異動另有右下角的訊號面板，這裡不重複。"""
    TZ = {'up': ('偏多', 'Bullish', 'up'), 'down': ('偏空', 'Bearish', 'dn'), 'neu': ('中性', 'Neutral', 'k2')}
    rows, seen = [], set()
    for ch in SITE['chapters']:
        if ch['id'] == 'today': continue
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []:
                y = c.get('say') or {}; v = next((q for q in y.get('items') or [] if q.get('view')), None)
                if not v or not v.get('pt') or y.get('copy') or c.get('na') or c['k'] in seen or v['pt'] not in TZ or v.get('tone') not in TZ: continue
                seen.add(c['k']); a, b = TZ[v['pt']], TZ[v['tone']]; fc = v.get('fc') or 1; jz, je = ('　這兩週換了 %d 次，容易來回跳，單看一天參考性低。' % fc, ' It has changed side %d times in two weeks, so a single day says little.' % fc) if fc >= 4 else ('', '')
                rows.append(dict(zh=c['zh'], en=c.get('en') or c['zh'], v='%s → %s' % (a[0], b[0]), ve='%s → %s' % (a[1], b[1]), col=b[2], jp=ch['id'], jk=c['k'],
                                 nz='%s頁 · 現在的看法：%s%s' % (ch['zh'], (v.get('vz') or '').rstrip('。'), '。' + jz.strip() if jz else ''), ne='%s page · the view now: %s%s' % (ch.get('en') or ch['zh'], (v.get('ve') or '').rstrip('.'), '.' + je if je else ''), _o=(fc >= 4, v['tone'] == 'neu')))
    nf = len(rows); nj = sum(r['_o'][0] for r in rows); rows.sort(key=lambda r: r['_o']); [r.pop('_o') for r in rows]   # 2026-12-25 排序：有新方向的在前、翻成中性的在後，兩週內換過 4 次以上的（容易來回跳）放最後
    rc = [(c['zh'].split('：')[0], v, (c.get('en') or c['zh']).split(':')[0]) for ch in SITE['chapters'] if ch['id'] != 'today' for g in ch.get('groups') or [] for c in g.get('charts') or [] for v in [next((q for q in (c.get('say') or {}).get('items') or [] if q.get('view')), None)] if v and v.get('rc') and not (c.get('say') or {}).get('copy')]
    if rc:   # 2026-12-28 看法改照歷史機率給的第一天：一列說明，不逐張列
        ne_, fl = [q for q in rc if q[1]['tone'] == 'neu'], [q for q in rc if q[1]['tone'] != 'neu']; TW = lambda q, i: '「%s」' % q[0] if i == 0 else q[2]
        rows.append(dict(zh='規則調整：%d 張圖的看法改照歷史機率給' % len(rc), en='Rule change: %d charts now follow past odds' % len(rc), v='不算翻轉', ve='not a flip', col='k2',
                         nz='行情沒有變，是規則換了。過去讀數像現在這樣之後，漲跌和平常沒有明顯差別的 %d 張改成中性，只描述現況%s。每張圖的看法下面都看得到機率。' % (len(ne_), ''.join('；%s改成%s' % (TW(q, 0), TZ[q[1]['tone']][0]) for q in fl)),
                         ne='The market did not change, the rule did. %d charts whose past readings like today\'s led to ordinary returns are now neutral and only describe the state%s. The odds are shown under each view.' % (len(ne_), ''.join('; %s is now %s' % (TW(q, 1), TZ[q[1]['tone']][1].lower()) for q in fl))))
    if not rows: return 0
    pd = (_LF or {}).get('prev') or ''; pdz = pd[5:].replace('-', '/') if pd else '前一天'
    gap = bool(pd) and (dt.date.fromisoformat(L['meta']['bar_date']) - dt.date.fromisoformat(pd)).days > 1   # 2026-12-12 前一個資料日不是昨天（漏了紀錄）：卡名寫明和哪天比，不冒稱昨天（同一段的「跟昨天比」讀數是另一份，和昨天比）
    card = dict(k='t_flip', zh=('看法翻轉：和 %s 比，哪幾張圖換了方向' % pdz) if gap else '看法翻轉：今天哪幾張圖換了方向', en=('View flips: which charts changed side since %s' % pd[5:].replace('-', '/')) if gap else 'View flips: which charts changed side today', nofx=1, wide=1,
                dz='和前一個資料日（%s）比，「我們的看法」換了方向的圖，今天有 %d 張。點圖名就跳到那張圖。有新方向的排前面；翻成中性的代表原本的理由不成立了，不等於反向。%s' % (pdz, nf, '其中 %d 張兩週內換了 4 次以上，容易來回跳，排在最後。' % nj if nj else ''),
                de='Charts whose "Our view" changed side since the previous data day (%s): %d today. Select a name to jump to that chart. A flip to neutral means the earlier reason no longer holds; it is not the opposite call. New directions come first.%s' % (pd or 'the previous day', nf, ' %d changed side four or more times in two weeks; those jump around easily and sit last.' % nj if nj else ''),
                list=dict(rows=rows))
    td = next((ch for ch in SITE['chapters'] if ch['id'] == 'today'), None)
    if not td: return 0
    g = next((g for g in td['groups'] if g.get('zh') == '跟昨天比'), None)
    if g is None: g = dict(zh='跟昨天比', en='Since yesterday', sz='', se='', charts=[]); td['groups'].insert(next((i + 1 for i, x in reversed(list(enumerate(td['groups']))) if x.get('zh') in ('今日發現', '今天要留意什麼')), 0), g)   # 2026-12-12 今日發現排第一
    g['charts'].insert(0, card); g['sz'], g['se'] = '哪幾張圖換了看法、幾個關鍵讀數變了多少', 'Which charts changed side, and how key readings moved'
    return len(rows)
def _sync_cnt():
    """2026-12-26 日報摘要裡的張數換成網站最後的張數（cnt.py）：首頁、今天頁的簡報、文字版都讀這兩處"""
    if N.get('date') != L['meta']['bar_date']: return 'skipped'
    t0 = N['summary']; N['summary'] = cnt.fix(t0, CNT); br = next((ch.get('brief') for ch in SITE['chapters'] if ch['id'] == 'today'), None) or {}
    for k in ('sz', 'se'):
        if br.get(k): br[k] = cnt.fix(br[k], CNT)
    return 'changed' if N['summary'] != t0 else 'same'
print('brief counts', _sync_cnt(), CNT)
print('flip card', _flip_card() if _LF else 'skipped (held)')
def _pano():
    """2026-12-15 ㊿-6 市場全景（Codex 研究日刊提案）：全站每張有「我們的看法」的圖一格，照六頁排成六列，顏色是偏向，
    今天翻轉的加圓點。放在「今天」頁「六個問題各一句」後面一段；研究庫（lab）、沒有看法的、照抄的不算（和每頁的偏向張數同一套）。
    點一格看那張的看法、理由和改變條件，再跳到那張圖（.rl-j → sgGo）。格子只帶判讀用的幾個欄位，不帶圖的資料，今天頁不用多載其他頁。"""
    import fam   # 2026-12-25 量同一件事的圖：張數旁邊講明白，不讓讀者把一個理由數成十一個
    rows = []; _rx = _re.compile(r'^(.*?[。！？；]|.*?[.!?;](\s|$))')
    s1 = lambda t: ((lambda m: m.group(1).strip() if m else t)(_rx.match(t or '')).rstrip('；;') if t else '')   # 理由只留第一句，今天頁少載一點
    for ch in SITE['chapters']:
        if ch['id'] == 'today': continue
        cells = []
        for g in ch.get('groups') or []:
            if g.get('lab'): continue
            for c in g.get('charts') or []:
                y = c.get('say') or {}; v = next((q for q in y.get('items') or [] if q.get('view')), None)
                if not v or y.get('copy') or c.get('na') or v.get('tone') not in ('up', 'down', 'neu'): continue
                sg = 1 if any(not q.get('on') for q in c.get('sig') or []) else 0
                cells.append([c['k'], c['zh'], c.get('en') or c['zh'], v['tone'], v.get('hr') or '', v.get('lv') or 0, v.get('pt') or '', sg,
                              (v.get('vz') or '').rstrip('。'), (v.get('ve') or '').rstrip('.'), s1(v.get('dz')), s1(v.get('de')), (v.get('cz') or ''), (v.get('ce') or ''), 0 if odds.active(L) else 1 if c['k'] in fam.KS else 0])
        if cells: rows.append(dict(id=ch['id'], zh=ch['zh'], en=ch.get('en') or ch['zh'], cells=cells))
    if not rows: return 0
    n = sum(len(r['cells']) for r in rows); cnt = lambda t: sum(1 for r in rows for q in r['cells'] if q[3] == t); nf = sum(1 for r in rows for q in r['cells'] if q[6])
    card = dict(k='t_pano', zh='市場全景：%d 張圖今天各自的看法' % n, en='Market overview: today\'s view on each of %d charts' % n, nofx=1, wide=1, pano=dict(rows=rows, fam=(fam.vall if odds.active(L) else lambda w: fam.text(fam.note(w)))([(q[0], q[3], q[4]) for r in rows for q in r['cells']])),
                dz='一格一張圖，照六頁排成六列，顏色是那張圖「我們的看法」。%s點一格看理由和什麼會讓它改變，再點圖名跳過去。張數是看法的分布，不是漲跌的機率；研究庫的圖不算。' % ('有圓點的 %d 格是今天換了方向的。' % nf if nf else ''),
                de='One cell per chart, one row per page, coloured by that chart\'s "Our view". %sSelect a cell for the reason and what would change it, then the name to jump there. The counts are a spread of views, not odds of a move; research-shelf charts are left out.' % ('The %d dotted cells changed side today. ' % nf if nf else ''))
    td = next((ch for ch in SITE['chapters'] if ch['id'] == 'today'), None)
    if not td: return 0
    gi = next((i for i, g in enumerate(td['groups']) if g.get('zh') == '六個問題各一句'), None)
    td['groups'].insert(gi if gi is not None else len(td['groups']), dict(zh='市場全景', en='Market overview', sz='每張圖今天各自偏哪邊，一眼看完', se='Where every chart leans today, at a glance', charts=[card]))
    return n
print('pano', _pano())
def _sigs():
    """2026-11-18 訊號清單（page.html ㉟ 6）：右下角的訊號提示點開是今天全部的訊號，其他頁的卡片資料是之後才載入的，所以清單先放在 next.js"""
    out = []
    for ch in SITE['chapters']:
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []:
                for q in c.get('sig') or []: out.append(dict(p=ch['id'], k=c['k'], zh=c.get('zh'), en=c.get('en'), tz=q['tz'], te=q['te'], new=q.get('new', 0), on=q.get('on', 0), d=q.get('d', 1)))
    return out
SIGS = _sigs(); print('sigs', len(SIGS))
# 2026-11-16 舊版（classic.html）對外下線：舊網址 #頁/代號 的「代號」是舊版的面板（pn-…）或圖（c-…），對到新版的圖代號，頁面讀到就轉過去（page.html ㉝）
def _old_map():
    have = {c['k'] for ch in SITE['chapters'] for g in ch.get('groups') or [] for c in g.get('charts') or []}
    out = {a: k for a, k in json.load(open(os.path.join(HERE, 'old.json'), encoding='utf-8')).items() if k in have or k in _MG['map']}   # 2026-11-17 從舊版凍結的對照（舊面板、舊圖 id、別名 → 新版圖代號）
    for k in have: out.setdefault(k, k)   # 舊版和新版同名的
    for k in _MG['map']: out.setdefault(k, k)   # 2026-12-22 併掉的卡：先轉到舊代號，page.html 的 MK 再對到主卡的檢視
    return out
OLD = _old_map(); print('old links', len(OLD))
import pm_data
# 2026-12-26 判讀的流水帳（recap.py）：頭部摘要每句後面的「第 N 天、起算以來」和「你上次來之後」用；出錯只是少這兩樣
import recap
try: _RD = recap.days(N, c if L['meta']['bar_date'] == N.get('date') else None); REC = recap.runs(_RD) if _RD and _RD[-1]['d'] == N.get('date') else {}; SINCE = recap.since(_RD)
except Exception as e: print('recap failed:', e); REC, SINCE = {}, []
print('recap', REC, '| since', len(SINCE), 'days')
try:   # 2026-11-16 頁尾「資料來源」要寫每天從 Bitview 抓幾條序列：直接數 bitview.COLS，不寫死
    sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import bitview as _bv; BVN = len(_bv.COLS)
except Exception as e: print('bitview count failed', e); BVN = None
D = dict(
    od=int(odds.active(L)), site=SITE, pm=pm_data.build(L), bvn=BVN, old=OLD, mk=_MG['map'], sigs=SIGS, rec=REC, since=SINCE,
    date=L['meta']['bar_date'], issue=N.get('edition'), price=round(c), chg=L['price']['bar']['chg_pct'],
    headline=N['headline'], summary=N['summary'], stance=N.get('stance'), leads={k: m.get('lead') for k, m in N['modules'].items()},
    dawn=dict(heat=dw['heat'], stage=dw['stage'], weeks=dw['stage_weeks'], heat4=dw['heat4']),
    _w50=dict(date=w50['date'], close=w50['close'], ma=w50['ma'], dist=w50['dist_pct'], above=w50['above'], prev_run=(w50.get('cross') or {}).get('prev_run'), live=w50.get('live'),
                        n=len(brk), fast=sum(1 for b in brk if b['weeks'] <= 2), slow=[b['weeks'] for b in brk if b['weeks'] >= 26], slow_y=[b['date'][:4] for b in brk if b['weeks'] >= 26]),
    stage=dict(name=stg['stage'], since=stg['since'], run=stg['above_rising_run'], sma200=round(stg['sma200'])),
    stabNow=dict(usd=sc['usd_b'], p30=sc['chg30_pct'], d30=sc['chg30_usd_b'], pct=sc['pct30']), etf5=round(sum(e['musd'] for e in full[-5:])),
    now=dict(sthProfit=fl['sth_in_profit_pct']['value'], fund=L['deriv']['fund_hist']['value'], dvol=L['deriv']['dvol']['value'], fng=L['flows']['fng_hist']['value'],
             mvrvPrior=L['cycle']['cm']['mvrv_vs_prior'], k075=L['cycle']['cm']['k075_price'], ladder1=L['exit']['framework']['ladder'][0]),
)
print('urpd thick', thick, 'thin', thin, '| w50', {k: v for k, v in D['_w50'].items() if k != 'live'}, D['_w50']['live']); D.pop('_w50')   # 2026-11-16 頁面不再讀 wk、lv、stab、etf、urpd、d30、w50、marks、th（只有設計提案的程式在讀，已刪）；日誌照舊印
print('stage', D['stage'], '| stab', D['stabNow'], '| etf5', D['etf5'], '| now', D['now'], '| dawn', D['dawn'])
# 2026-12-05 全站查錯：負值在各處文字裡常印成半形 -（NUPL -0.05、相關 -0.51、異動句 -4,340…），寫出前統一換成正式減號 −。
#   只換「開頭、空白或標點後面緊接數字」的 -，日期（2014-04）、代號（BTC-USD）、網址不動
_NEG = _re.compile(r'(^|[\s（(：:，,；;=~≈「『\[/])-(?=\d)')
def _minus(o):
    if isinstance(o, dict): return {k: (v if k in ('k', 'id', 'url', 'href', 'd', 'date') else _minus(v)) for k, v in o.items()}
    if isinstance(o, list): return [_minus(v) for v in o]
    if isinstance(o, str):   # 同一輪：「第 0／100 百分位」讀起來像出錯，改成最低／最高
        if '百分位' in o or 'percentile' in o: o = o.replace('第 0 百分位', '最低').replace('第 100 百分位', '最高').replace('the 0th percentile', 'the lowest').replace('the 100th percentile', 'the highest')
        if '-' in o and '://' not in o: o = _NEG.sub(lambda m: m.group(1) + '−', o)
    return o
# 2026-12-14 使用者：「最近一週加的新卡加一個標記，可以看出是新卡，可以在找圖裡也加」。
#   data/card_born.json 記每張卡第一次出現在網站上的日期（UTC），之後的建站碰到沒記過的卡就記今天；7 天內的卡帶 nw＝那一天，頁面畫「新」（page.html ㊺ 5）。
#   資料暫時拿不到（na）的卡不算上線；檔案不見時全部當舊卡記下，不會整站一起變新
NEW_DAYS = 7
_bp = os.path.join(REPO, 'data', 'card_born.json')
try: BORN = json.load(open(_bp, encoding='utf-8'))
except Exception as e: print('card_born missing, all cards counted as old:', e); BORN = None
_today = dt.datetime.utcnow().date(); _seed = BORN is None; BORN = BORN or {}; _nw = []
for ch in D['site']['chapters']:
    for g in ch.get('groups') or []:
        for c in g.get('charts', []):
            k = c.get('k')
            if not k or c.get('na') or c.get('stub'): continue
            if k not in BORN: BORN[k] = '2000-01-01' if _seed else _today.isoformat(); print('new card first seen:', k, BORN[k])
            try: age = (_today - dt.date.fromisoformat(BORN[k])).days
            except Exception: continue
            if 0 <= age < NEW_DAYS: c['nw'] = BORN[k]; _nw.append(k)
json.dump(BORN, open(_bp, 'w', encoding='utf-8'), ensure_ascii=False, sort_keys=True, indent=0)
print('new cards (%d days):' % NEW_DAYS, len(_nw), ' '.join(_nw))
D = _minus(D)
LZ_MIN = 20000   # 卡片資料超過這個大小（位元組）的頁才拆出去
STUB = ('k', 'zh', 'en', 'nofx', 'na', 'go', 'sim', 'wide', 'nw')   # 留在 next.js 的欄位：next_shot 的目錄、頁面切換前用不到其他欄位
keep = set()
for ch in D['site']['chapters']:
    gs = ch.get('groups') or []; gj = json.dumps(gs, ensure_ascii=False, separators=(',', ':'))
    if ch['id'] == 'today' or ch.get('todo') or len(gj) < LZ_MIN: continue
    h = ch.get('hero') or [0, 0]; fn = 'next-%s.js' % ch['id']; keep.add(fn)
    open(os.path.join(REPO, 'data', fn), 'w', encoding='utf-8').write('(window.DAYBREAK_CH=window.DAYBREAK_CH||{})[%s]=%s;\n' % (json.dumps(ch['id']), gj))
    ch['lz'] = hashlib.sha1(gj.encode('utf-8')).hexdigest()[:10]
    ch['groups'] = [dict({k: v for k, v in g.items() if k != 'charts'}, charts=[c if (gi, ci_) == tuple(h) else dict({k: c[k] for k in STUB if k in c}, stub=1) for ci_, c in enumerate(g['charts'])]) for gi, g in enumerate(gs)]
for fn in os.listdir(os.path.join(REPO, 'data')):   # 頁改名或不再拆出去時，舊檔一起清掉
    if fn.startswith('next-') and fn.endswith('.js') and fn not in keep: os.remove(os.path.join(REPO, 'data', fn))
js = json.dumps(D, ensure_ascii=False, separators=(',', ':'))
open(os.path.join(REPO, 'data', 'next.js'), 'w', encoding='utf-8').write('window.DAYBREAK_NEXT=' + js + ';\n')
print('split:', ', '.join('%s %d KB' % (f, os.path.getsize(os.path.join(REPO, 'data', f)) // 1024) for f in sorted(keep)))
ver = hashlib.sha1(js.encode('utf-8')).hexdigest()[:10]
page = open(os.path.join(HERE, 'page.html'), encoding='utf-8').read(); assert page.count('../data/next.js?v=__V__') == 1
# 2026-11-19 SEO（使用者同意 Gemini 的建議）：頁面內容全靠 JS 畫，原始 HTML 裡沒有今天的結論，爬蟲幾乎抓不到字。
#   把當期日期、頭條、摘要（中英）直接寫進 HTML（#oc-static，頁面跑起來就藏起來），另外寫 sitemap.xml
#   2026-11-20 GEO 第一批：文字版擴大成每張圖的表態和理由、加結構化資料，改由 geo.py 在介紹頁建好之後填（<!--STATIC-->、<!--LDJSON--> 兩個記號留在 HTML 裡給它換）
assert page.count('<!--STATIC-->') == 1 and page.count('<!--LDJSON-->') == 1
CS_ALT = ''.join('<xhtml:link rel="alternate" hreflang="%s" href="https://daybreak.aronlab.dev/case-study/%s"/>' % x for x in (('zh-Hant', ''), ('en', 'en/'), ('x-default', 'en/')))
open(os.path.join(REPO, 'sitemap.xml'), 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
    + ''.join('<url><loc>%s</loc><lastmod>%s</lastmod>%s</url>\n' % (u, lm, x) for u, lm, x in (
        ('https://daybreak.aronlab.dev/', L['meta']['bar_date'], '<changefreq>daily</changefreq>'),
        ('https://daybreak.aronlab.dev/app/', L['meta']['bar_date'], '<changefreq>daily</changefreq>'),
        # 2026-12-11 首頁和數據頁不標 hreflang（?lang= 是同一份 HTML，見 page.html）；案例頁中英互標（x-default＝英文版）
        ('https://daybreak.aronlab.dev/case-study/', '2026-11-30', CS_ALT), ('https://daybreak.aronlab.dev/case-study/en/', '2026-11-30', CS_ALT)))
    + '</urlset>\n')
os.makedirs(os.path.join(REPO, 'app'), exist_ok=True)
def hans_ver():   # 2026-11-25 簡體轉換器（assets/hans.js，pipeline/next/hans.py --js 產生）的版本號；兩頁都用
    try: return hashlib.sha1(open(os.path.join(REPO, 'assets', 'hans.js'), 'rb').read()).hexdigest()[:10]
    except Exception: return 'x'
assert page.count('hans.js?v=__HV__') == 1
open(os.path.join(REPO, 'app', 'index.html'), 'w', encoding='utf-8').write(page.replace('../data/next.js?v=__V__', '../data/next.js?v=' + ver).replace('hans.js?v=__HV__', 'hans.js?v=' + hans_ver()))
print('wrote data/next.js', len(js), 'bytes; app/index.html', len(page), 'bytes; v=' + ver, '| bar', D['date'], '| notes', N.get('date'))
# 2026-11-19 介紹頁用剛寫好的 data/next*.js 重建（2026-11-20 起它就是根目錄的 index.html）；失敗只印出來，不影響數據頁，根目錄留著上一版
try:
    subprocess.run([sys.executable, os.path.join(REPO, 'pipeline', 'intro', 'build.py')], check=True)
except Exception as e:
    print('intro build failed:', e)
# 2026-11-20 GEO：數據頁和介紹頁的文字版、結構化資料，llms.txt、latest.md、latest.en.md（見 geo.py）。失敗只印出來，頁面照常上線
try:
    subprocess.run([sys.executable, os.path.join(HERE, 'geo.py')], check=True)
except Exception as e:
    print('geo build failed:', e)
