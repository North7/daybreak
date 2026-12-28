# -*- coding: utf-8 -*-
"""給助理和程式讀的結構化資料（2026-12-27）。頁面用的 data/next*.js 是內部格式，改版就會變；這裡把同一份內容轉成固定欄位，外面的程式讀這份就好。

  data/agent.json        當期判讀：頭條、摘要、三種期限的立場和張數、轉折點、變化、發現、行事曆，和每張圖的看法、理由、現在的讀數
  data/series/<k>.json   一張圖一檔：主角線和其他線的完整數列；有好幾個檢視的圖，其他檢視放在 views

約定：v 只在欄位改名或刪除時加 1，新增欄位不加；讀的人碰到不認得的欄位要略過。日期都是資料日（UTC 收盤那天），不是產生的日子；小時圖寫到分鐘。
一週一筆的圖，日期是那一週結束的日子，還沒走完的那週會晚於資料日。兩年前左右更早的點會抽稀，要「前一天」請看日期、不要數第幾個。
雙語欄位是 {zh, en}；方向一律 up／down／neu（偏多／偏空／中性）；期限 s／m／l（短／中／長線）。

部署時產生（.github/actions/deploy-cf，和 pages.py 同一步），只寫進上傳的資料夾，不進程式庫。讀 build.py 已經寫好的檔案，不重算任何數字。
只放網站上看得到的內容；運營的檔案（replies、longposts、picks、發文紀錄）不讀也不放。
本機要看：python3 pipeline/next/agent.py --out <資料夾>（寫到 <資料夾>/data/）"""
import datetime as dt, glob, json, os, re, sys
from decimal import Decimal, ROUND_HALF_UP

V = 1
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
SITE = 'https://daybreak.aronlab.dev/'
EP = dt.date(1970, 1, 1)
def iso(n):
    """頁面的日子（1970 起第幾天）→ 日期；小時圖帶小數，寫成 2026-12-26T23:00（UTC）"""
    if n == int(n): return (EP + dt.timedelta(int(n))).isoformat()
    return (dt.datetime(1970, 1, 1) + dt.timedelta(minutes=round(n * 1440))).strftime('%Y-%m-%dT%H:%M')

num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
two = lambda z, e: dict(zh=z or '', en=e or z or '')

# ---------- 數字怎麼寫：照 page.html 的 FM（f 是格式代號），讀的人不用認代號，直接用 text ----------
def _fx(v, d): return format(Decimal(abs(v)).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP), ',f' if d == 0 else 'f')
def _s(v, d, plus=True): return ('+' if v > 0 and plus else '−' if v < 0 else '') + _fx(v, d)
_trim = lambda t: t.rstrip('0').rstrip('.') if '.' in t else t
def _n0(v): return ('−' if v < 0 else '') + _fx(v, 0)
def _wan(v): w = abs(v) / 1e4; return _trim(_fx(w, 1 if w >= 10 else 2))
def _coin(v, plus):
    s = '−' if v < 0 else '+' if v > 0 and plus else ''
    return (s + _wan(v) + ' 萬顆', s + _trim(_fx(v / 1e3, 1)) + 'K BTC') if abs(v) >= 1e4 else (s + _fx(v, 0) + ' 顆', s + _fx(v, 0) + ' BTC')
_same = lambda f: (lambda v: (f(v), f(v)))
FM = {k: _same(f) for k, f in dict(
    pct1=lambda v: _s(v, 1) + '%', rpc=lambda v: _s((v - 1) * 100, 1) + '%', xpct=lambda v: _s((v - 1) * 100, 0) + '%', ps2=lambda v: _s(v, 2) + '%',
    p0=lambda v: _s(v, 0, 0) + '%', p1=lambda v: _s(v, 1, 0) + '%', p2=lambda v: _s(v, 2, 0) + '%', p3=lambda v: _s(v, 3, 0) + '%', x2=lambda v: _s(v, 2, 0) + '×',
    n0=_n0, n1=lambda v: _s(v, 1, 0), n2=lambda v: _s(v, 2, 0), n3=lambda v: _s(v, 3, 0), n5=lambda v: _s(v, 5, 0), s1=lambda v: _s(v, 1), s2=lambda v: _s(v, 2),
    usd0=lambda v: '$' + _n0(v), usd2=lambda v: '$' + _s(v, 2, 0), usdM=lambda v: ('−' if v < 0 else '') + '$' + _fx(v, 0) + 'M', bp=lambda v: _s(v, 1, 0) + ' bp', sbp=lambda v: _s(v, 0) + ' bp',
    ehs=lambda v: _n0(v) + ' EH/s' if v >= 1 else _n0(v * 1000) + ' PH/s' if v >= .001 else _n0(v * 1e6) + ' TH/s').items()}
FM.update(sbtc=lambda v: (_s(v, 0) + ' 顆', _s(v, 0) + ' BTC'), cbtc=lambda v: (_n0(v) + ' 顆', _n0(v) + ' BTC'), d1=lambda v: (_s(v, 1, 0) + ' 天', _s(v, 1, 0) + ' d'),
          sbw=lambda v: _coin(v, True), btc0=lambda v: _coin(v, False), kbtc=lambda v: (_s(v / 10, 1) + ' 萬顆', _s(v, 0).replace(',', '') + 'K BTC'), btc=lambda v: (_s(v / 1e4, 1) + ' 萬顆', _s(v / 1e3, 0).replace(',', '') + 'K BTC'),
          usdB=lambda v: (_s(v * 10, 0) + ' 億美元', _s(v, 1)[:v != 0] + '$' + _fx(v, 1) + 'B'), usdB1=lambda v: (_s(v * 10, 1) + ' 億美元', _s(v, 1)[:v != 0] + '$' + _fx(v, 2) + 'B'))


def text(f, v):
    """數字照圖上的寫法：{zh, en}。不認得的格式代號直接出錯（頁面加了新格式，這裡要跟著加；測試會擋）"""
    return two(*FM[f or 'n1'](v))


# ---------- 一張卡 → 看法、讀數、數列 ----------
def views(c):
    """這張卡的每個檢視，合併成頁面實際畫的樣子（同 page.html 的 SP），預設打開的那個（_m）排第一；沒有檢視切換的就是卡片自己。
    _v 檢視名稱，_own 這個檢視有沒有自己的數字（沒有的只是換個畫法）"""
    ms = c.get('modes') or []; i = c.get('_m') or 0
    return [dict(c, modes=None, **m, _v=two(m.get('mz'), m.get('me')), _own=bool(m.get('rows') or m.get('hs') or m.get('hero') is not None)) for m in ms[i:i + 1] + ms[:i] + ms[i + 1:]] if ms else [dict(c, _v=None, _own=True)]


def timed(s):
    """這個檢視是不是「一天一個數」的時間圖"""
    r = s.get('rows')
    return bool(r and s.get('ser') and isinstance(r[0], list) and not any(s.get(k) for k in ('dist', 'na', 'list', 'xy', 'grid', 'strip', 'sim', 'qa', 'pano')))


def points(s, q):
    """一條線的 [[日期, 值], …]，舊到新；來源同一天給兩筆時留後面那筆"""
    return [list(x) for x in {iso(r[0]): r[q['c']] for r in s['rows'] if isinstance(r, list) and len(r) > q['c'] and num(r[q['c']])}.items()]


def lines(s):
    """(主角線, 其他線)：主角＝卡片大數字那條（hero）；同一欄畫兩次的、沒有名字的線不重複出"""
    S = s['ser']; h = S[s.get('hero') or 0]
    lab = two(s.get('hz') or h.get('zh') or s['zh'], s.get('he') or h.get('en') or s.get('en')); f = h.get('f') or s.get('f') or 'n1'
    main = dict(label=lab, f=f, points=points(s, h)); seen = {h['c']}; ot = []
    for q in S:
        if q.get('c') in seen or not isinstance(q.get('c'), int) or not q.get('zh'): continue
        seen.add(q['c']); p = points(s, q)
        if p: ot.append(dict(label=two(q['zh'], q.get('en')), f=q.get('f') or s.get('f') or 'n1', points=p))
    return main, ot


def series(c):
    """這張圖的數列檔內容；沒有時間數列的圖回傳 None。最上層是預設打開的檢視；它是清單的話（頂部訊號、雷達）用第一個有數列的檢視"""
    out = []
    for s in views(c):
        if not timed(s): continue
        m, o = lines(s)
        if len(m['points']) >= 2: out.append(dict(view=s['_v'], main=m, others=o))
    if not out: return None
    a = out[0]; r = dict(v=V, k=c['k'], f=a['main']['f'], main=a['main'], others=a['others'])
    if a['view']: r['view'] = a['view']
    if out[1:]: r['views'] = out[1:]
    return r


def reading(s, date):
    """一個檢視的 (現在的讀數, 前一筆)。時間圖用主角線最後兩筆；其他圖用卡片的大數字（沒有前一筆）"""
    if timed(s):
        m, _ = lines(s)
        if m['points']:
            p = m['points']; f = m['f']; g = lambda x: dict(v=x[1], text=text(f, x[1]), date=x[0])
            return dict(g(p[-1]), f=f, label=m['label']), (g(p[-2]) if len(p) > 1 else None)
    h = s.get('hs')
    if not h or h.get('v') is None: return None, None
    tx = h.get('f') == 'txt' or not num(h['v'])
    return dict(v=None if tx else h['v'], text=two(h['v'], h.get('ve')) if tx else text(h.get('f'), h['v']), date=date, f=h.get('f') or 'n1', label=two(s.get('hz') or s['zh'], s.get('he') or s.get('en'))), None


def also(c, date, cur):
    """其他檢視的讀數（例如 MVRV 估值帶的「MVRV 比值」）。檢視沒有自己的數字、只是換個畫法的不出"""
    out = []
    for s in views(c)[1:]:
        if not s['_own']: continue
        r, _ = reading(s, date)
        if r and all((r['label'], r['text']) != (q['label'], q['text']) for q in [cur or dict(label=0, text=0)] + out): out.append(dict(r, view=s['_v']))
    return out


def aliases(page):
    """大家口頭的叫法：找圖用的別名表（page.html 的 MALS）。讀原始檔，不另外抄一份"""
    a = page.index('const MALS = {'); b = page.index('let MAP = [', a); t = page[a:b]; e = t.index('};'); out = {}
    for k, q, w in re.findall(r"(?:([\w]+)|'([^']+)'): '([^']*)'", t[:e]): out.setdefault(k or q, []).append(w)
    for w, ks in re.findall(r"\['([^']+)',\s*'([^']+)'\]", t[e:]):
        for k in ks.split(): out.setdefault(k, []).append(w)
    return {k: ' '.join(v) for k, v in out.items()}


# ---------- 整份 ----------
def watch(N, E, close):
    """轉折點：在收盤上面的等「收盤站上」，在下面的等「收盤跌破」"""
    en = {w.get('value'): w for w in E.get('watch') or []}; out = []
    for w in N.get('watch') or []:
        if not num(w.get('value')): continue
        e = en.get(w['value']) or {}
        out.append(dict(label=two(w.get('label'), e.get('label')), value=w['value'], side='above' if w['value'] > close else 'below', basis='close', note=two(w.get('note'), e.get('note'))))
    return out


def build(NX, PAGES, LEANS, N, E, AL, now):
    date = NX['date']; N = N if N.get('date') == date else {}; E = E if N and E.get('date') == date else {}   # 判讀和數字不是同一天時（剛換日的空檔）不混在一起
    CH = NX['site']['chapters']; br = (next((c for c in CH if c['id'] == 'today'), {}) or {}).get('brief') or {}
    st = NX.get('stance') or {}; se = E.get('stance') or {}; rec = NX.get('rec') or {}; cnt = (LEANS.get('cnt') or {}).get(date) or {}; close = NX['price']
    prev = LEANS.get('prev') or {} if LEANS.get('date') == date else {}; charts, files, seen = [], {}, set()
    for ch in CH:
        if ch['id'] == 'today' or ch.get('todo'): continue
        for g in PAGES.get(ch['id']) or []:
            for c in g.get('charts') or []:
                k = c['k']
                if k in seen or c.get('na') or c.get('sim') or c.get('go'): continue   # 和「找圖」、單頁同一個標準（geo.ANY）
                seen.add(k); v = next((q for q in (c.get('say') or {}).get('items') or [] if q.get('view')), None) or {}; cur, was = reading(views(c)[0], date); sr = series(c)
                if sr: files[k] = dict(sr, date=date, zh=c['zh'], en=c.get('en') or c['zh'], url=SITE + 'charts/%s/' % k)
                charts.append(dict(k=k, zh=c['zh'], en=c.get('en') or c['zh'], page=ch['id'], section=two(g.get('zh'), g.get('en')), lab=bool(g.get('lab')), horizon=v.get('hr') or c.get('hr'),
                                   lean=v.get('tone') if v.get('tone') in ('up', 'down', 'neu') else None, prev_lean=prev.get(k), flipped=bool(v.get('pt')), strength=v.get('lv'), odds=(lambda o: dict(days=o['h'], up=o['up'], normal=o['b'], cases=o['s'], tested=o['st'] == 'ok') if 'up' in o else None)(v.get('od') or {}),
                                   view=two(v.get('vz'), v.get('ve')), why=two(v.get('dz'), v.get('de')), changes_if=two(v.get('cz'), v.get('ce')), now=cur, prev=was, also=also(c, date, cur),
                                   names=[x for x in dict.fromkeys([c['zh'], c.get('en'), c.get('hz'), c.get('he')]) if x],
                                   search=' '.join(x for x in (AL.get(k), c.get('al')) if x), src=two(c.get('src'), c.get('srce')), url=SITE + 'charts/%s/' % k, url_en=SITE + 'en/charts/%s/' % k, series=bool(sr)))
    lean = {h: dict(dir=(rec.get(r) or {}).get('dir'), since=(rec.get(r) or {}).get('since'), counts={t: (cnt.get(h) or {}).get(t, 0) for t in ('up', 'down', 'neu')} if cnt.get(h) else None, questions=(cnt.get(h) or {}).get('v')) for h, r in (('s', 'st'), ('m', 'mt'), ('l', 'lt'))}
    pair = lambda key: dict(zh=N.get(key) or [], en=E.get(key) or [])
    return dict(v=V, date=date, updated=now, edition=NX.get('issue'), close=close, chg=NX.get('chg'), complete=bool(N), prev_date=LEANS.get('prev_date') if prev else None,
                headline=two(br.get('hz') or NX.get('headline'), br.get('he') if E else ''), summary=two(br.get('sz') or NX.get('summary'), br.get('se') if E else ''), stance=dict(label=two(st.get('label'), se.get('label'))),
                lean=lean, watch=watch(N, E, close), changes=pair('changes'), findings=pair('findings'), events=pair('events'),
                pages=[dict(id=ch['id'], zh=ch['zh'], en=ch.get('en') or ch['zh'], question=two(ch.get('qz'), ch.get('qe'))) for ch in CH if ch['id'] != 'today' and not ch.get('todo')],
                series_url=SITE + 'data/series/{k}.json', charts=charts), files


def load():
    rd = lambda *p: open(os.path.join(REPO, *p), encoding='utf-8').read()
    t = rd('data', 'next.js'); NX = json.loads(t[t.index('=') + 1:t.rindex('}') + 1]); PAGES = {c['id']: c.get('groups') or [] for c in NX['site']['chapters']}
    for f in glob.glob(os.path.join(REPO, 'data', 'next-*.js')):
        t = open(f, encoding='utf-8').read(); PAGES[t[t.index('["') + 2:t.index('"]')]] = json.loads(t[t.index(']=') + 2:].rstrip().rstrip(';'))
    J = lambda f: json.loads(rd('data', f)) if os.path.exists(os.path.join(REPO, 'data', f)) else {}
    return NX, PAGES, J('leans.json'), J('notes.json'), J('notes.en.json'), aliases(rd('pipeline', 'next', 'page.html'))


def main(out):
    A, F = build(*load(), dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')); d = os.path.join(out, 'data'); sd = os.path.join(d, 'series'); os.makedirs(sd, exist_ok=True)
    w = lambda p, o: open(p, 'w', encoding='utf-8').write(json.dumps(o, ensure_ascii=False, separators=(',', ':'), allow_nan=False))
    for f in glob.glob(os.path.join(sd, '*.json')): os.remove(f)
    n = sum(w(os.path.join(sd, k + '.json'), o) for k, o in F.items()); w(os.path.join(d, 'agent.json'), A)   # agent.json 最後寫：它說有的數列一定已經在
    print('agent.json %d KB, %d charts, %d series files %d KB, bar %s, complete %s' % (os.path.getsize(os.path.join(d, 'agent.json')) // 1024, len(A['charts']), len(F), n // 1024, A['date'], A['complete']))


if __name__ == '__main__':
    if '--out' not in sys.argv: sys.exit('用法：python3 pipeline/next/agent.py --out <資料夾>')
    main(sys.argv[sys.argv.index('--out') + 1])
