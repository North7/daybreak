# -*- coding: utf-8 -*-
"""每張卡都套的異動偵測（2026-12-02 使用者問「為什麼最近的異動提醒，一直是那幾張卡，不怎麼變」，說「三項都改」）。

原本的異動（pipeline/signals.py）只盯 26 條數列，140 張卡大多從來不會被檢查。這裡對每張卡的主數列套同一套規則：
- 極端：最新值落在近一年（365 天）最高或最低 2%（依這條數列自己之前一年排名）。
- 急變：7 天變化落在近一年 7 天變化的最高或最低 2%。
要求：最新一點離資料日 10 天內、整條數列跨 400 天以上、近一年至少 40 個點；價格本身、只有幾十天的卡、分類色的卡不判斷。
已經有 signals.py 異動的卡不再重複判斷。

跌勢裡常常很多張卡同一天創一年新低，所以同一組（頁面上的一個段落）只留分數最高的一則，其他寫成「同組另有 N 張」。

新與持續中：data/sigcards.json 記住每則異動第一次出現的資料日和最極端的值。
連續超過 ONGOING 天、這幾天也沒有更極端的，標成持續中（on=1）：卡上照樣看得到，但不算進右下角的提示、不亮橘點。
只作讀值：統計上的極端，不代表方向。"""
import json, os

EXT, JMP = 98, 98            # 百分位門檻（同 signals.py）
WIN, SPAN, MINPT = 365, 400, 40
ONGOING = 7                  # 連續超過幾天算持續中
STEPD = 30                   # 極端值離年齡階梯幾天內，算階梯造成的（2026-12-02）
FRESH = 10                   # 最新一點離資料日幾天內才判斷
SKIP_T = ('cat',)            # 分類色的數列（數值是價格）不判斷
SKIP_NAME = ('價格', '收盤')


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _series(c):
    """這張卡的主數列：英雄數列沒藏起來就用它，否則第一條看得見的數列"""
    S = c.get('ser') or []; h = c.get('hero') or 0
    order = ([S[h]] if 0 <= h < len(S) else []) + S
    for s in order:
        if not isinstance(s, dict) or s.get('hide') or s.get('noext') or s.get('t') in SKIP_T: continue   # noext：和另一張卡同一條數列（2026-12-04 lthpk 歷次高峰＝lthrl），只在那張判斷
        if any(w in (s.get('zh') or '') for w in SKIP_NAME): continue
        col = s.get('c')
        if not isinstance(col, int): continue
        return s
    return None


def _rows(c, s):
    out = []
    for r in c.get('rows') or []:
        if not isinstance(r, list) or len(r) <= s['c'] or not _num(r[0]) or not _num(r[s['c']]): continue
        out.append((r[0], float(r[s['c']])))
    out.sort()
    return out


def _rank(vals, v):
    if len(vals) < MINPT: return None
    return 100.0 * sum(1 for x in vals if x <= v) / len(vals)


def _at(rows, x, tol=3):
    best = None
    for xx, v in rows:
        if abs(xx - x) <= tol and (best is None or abs(xx - x) < abs(best[0] - x)): best = (xx, v)
    return best


def _fmt(v):
    a = abs(v)
    if a >= 1000: s = format(round(a), ',')
    elif a >= 100: s = '%.0f' % a
    elif a >= 10: s = '%.1f' % a
    elif a >= 1: s = '%.2f' % a
    else:
        s = '%.3g' % a
        if 'e' in s: s = ('%.8f' % a).rstrip('0')
    return ('−' if v < 0 else '') + s


def _md(x, ep):
    import datetime as dt
    d = (dt.date(1970, 1, 1) + dt.timedelta(days=int(x))); return d.isoformat(), '%d/%d' % (d.month, d.day)


def _since(rows, i, up):
    """上一次比現在更極端是哪一天（沒有就是整段資料最極端）"""
    v = rows[i][1]
    for j in range(i - 1, -1, -1):
        if (rows[j][1] >= v) if up else (rows[j][1] <= v): return rows[j][0]
    return None


def detect(c, bar):
    """回傳這張卡的偵測結果 dict（沒有就 None）"""
    s = _series(c)
    if not s: return None
    rows = _rows(c, s)
    if len(rows) < MINPT or rows[-1][0] - rows[0][0] < SPAN or bar - rows[-1][0] > FRESH: return None
    x, v = rows[-1]; i = len(rows) - 1
    win = [vv for xx, vv in rows[:-1] if x - WIN <= xx < x]
    if len(set(round(q, 9) for q in win)) < 10: return None
    best = None
    r = _rank(win + [v], v)
    if r is not None and (r >= EXT or r <= 100 - EXT):
        up = r >= EXT
        best = dict(kind='extreme', dir='up' if up else 'down', x=x, v=v, val=v, pct=round(r, 1), score=2 + abs(r - 50) / 25, since=_since(rows, i, up), x0=rows[0][0])
    # 7 天變化
    ch = []
    for xx, vv in rows:
        if xx < x - WIN - 7: continue
        p = _at(rows, xx - 7)
        if p and p[0] < xx: ch.append((xx, vv - p[1], p[1]))
    if len(ch) >= MINPT and ch[-1][0] == x:
        cw = [q[1] for q in ch[:-1] if x - WIN <= q[0] < x]; c7 = ch[-1][1]
        rj = _rank(cw + [c7], c7)
        if rj is not None and (rj >= JMP or rj <= 100 - JMP) and c7 != 0:
            sc = 1.5 + abs(rj - 50) / 25
            if best is None or sc > best['score']:
                best = dict(kind='jump', dir='up' if rj >= JMP else 'down', x=x, v=v, val=c7, v0=ch[-1][2], pct=round(rj, 1), score=sc)
    if best:
        best.update(name=s.get('zh') or '', name_en=s.get('en') or '')
        # 2026-12-02：卡上帶 stp（年齡帶的單日階梯，目前只有循環資金流）而且最近一階方向相同，這則異動來自整批幣滿一年／滿兩年，不是新的變化
        st = [t for t in c.get('stp') or [] if t[2] in ('age1', 'age2') and (t[1] > 0) == (best['dir'] == 'up') and 0 <= x - t[0] < (STEPD if best['kind'] == 'extreme' else 8)]
        if st: best['step'] = st[-1]
    return best


def _texts(c, b, ep):
    zc, ec = c.get('zh') or '', c.get('en') or ''
    zs, es = b.get('name') or '', b.get('name_en') or ''
    zc, ec = zc.split('：')[0], ec.split(': ')[0]   # 卡名有副標的只留主名
    if c.get('sgn'): zc, ec = c['sgn'], c.get('sgne') or c['sgn']   # 2026-12-20 卡名是一句話（「美元從高點回落之後」）的，自動異動改用數列自己的名字（「美元指數到近一年最高」）
    many = sum(1 for s in c.get('ser') or [] if isinstance(s, dict) and not s.get('hide')) > 1
    zn = '%s（%s）' % (zc, zs) if many and zs and len(zs) <= 12 and zs not in zc and zc not in zs else zc
    en = '%s (%s)' % (ec, es) if many and es and len(es) <= 28 and es not in ec and ec not in es else ec
    _, md = _md(b['x'], ep)
    up = b['dir'] == 'up'
    if b['kind'] == 'extreme':
        tz = '%s到近一年%s的 2%%' % (zn, '最高' if up else '最低'); te = '%s at a 1-year %s (%s 2%%)' % (en, 'high' if up else 'low', 'top' if up else 'bottom')
        if b.get('since') is None:
            d0, _ = _md(b['x0'], ep); sz = '整段資料（%s 起）%s' % (d0[:7], '最高' if up else '最低'); se = '%s in the whole series (since %s)' % ('highest' if up else 'lowest', d0[:7])
        else:
            ds, _ = _md(b['since'], ep); sz = '%s 以來%s' % (ds, '最高' if up else '最低'); se = '%s since %s' % ('highest' if up else 'lowest', ds)
        fz = '%s（%s），%s；近一年第 %.1f 百分位' % (_fmt(b['v']), md, sz, b['pct']); fe = '%s (%s), %s; 1-year percentile %.1f' % (_fmt(b['v']).replace('−', '-'), md, se, b['pct'])
        rz = '這張圖的主數列落在近一年最高或最低 2%（每張圖都套的自動偵測）。'; re_ = 'The chart\'s main series is in the top or bottom 2% of the past year (automatic check run on every chart).'
    else:
        tz = '%s 7 日%s' % (zn, '急升' if up else '急降'); te = '%s: sharp 7-day %s' % (en, 'rise' if up else 'drop')
        sg = '+' if b['val'] > 0 else '−'
        fz = '%s → %s（%s%s，%s）；7 日變化在近一年第 %.1f 百分位' % (_fmt(b['v0']), _fmt(b['v']), sg, _fmt(abs(b['val'])), md, b['pct'])
        fe = '%s → %s (%s%s, %s); 7-day change at 1-year percentile %.1f' % (_fmt(b['v0']).replace('−', '-'), _fmt(b['v']).replace('−', '-'), '+' if b['val'] > 0 else '-', _fmt(abs(b['val'])), md, b['pct'])
        rz = '這張圖主數列的 7 天變化落在近一年最大或最小的 2%（每張圖都套的自動偵測）。'; re_ = 'The 7-day change of the chart\'s main series is in the top or bottom 2% of the past year (automatic check run on every chart).'
    if b.get('step'):
        t = b['step']; one = t[2] == 'age1'; _, smd = _md(t[0], ep)
        tz = '%s：整批幣滿%s年' % (zc, '一' if one else '兩'); te = '%s: one batch turning %s' % (ec, 'one year old' if one else 'two')
        fz += '；其中 %s 一天 %s%s 點，是一年前同一天移動的大批幣%s' % (smd, '+' if t[1] > 0 else '−', _fmt(abs(t[1])), '剛好滿一年' if one else '滿兩年離開')
        fe += '; %s%s points of it came on %s, when a batch moved a year earlier %s' % ('+' if t[1] > 0 else '-', _fmt(abs(t[1])), _md(t[0], ep)[0], 'turned one year old' if one else 'turned two and left the band')
        rz = '持有時間分段的線，遇到同一天移動的整批幣跨過年齡分界，會一天跳一階：這是時間到，不是新的買進或賣出，所以不算新的異動。'
        re_ = 'Holding-age bands jump in a single day when a batch of coins moved on the same day crosses an age boundary: that is time passing, not new buying or selling, so it does not count as a new alert.'
    mz = '這是統計上的極端，本身不代表方向；方向看這張圖的說明和我們的看法。'
    me = 'A statistical extreme, not a direction on its own; see this chart\'s notes and our view for direction.'
    return dict(tz=tz, te=te, fz=fz, fe=fe, mz=mz, me=me, rz=rz, re=re_)


def _more(texts, peers):
    if not peers: return texts
    nz = '、'.join(p['zh'] for p in peers[:3]) + ('等' if len(peers) > 3 else '')
    ne = ', '.join(p['en'] for p in peers[:3]) + (' and others' if len(peers) > 3 else '')
    texts['fz'] += '。同一段另有 %d 張也到極端：%s' % (len(peers), nz)
    texts['fe'] += '. %d more chart%s in this section also at an extreme: %s' % (len(peers), 's' if len(peers) > 1 else '', ne)
    return texts


def apply(chapters, bar, bd, state_path, held=False):
    """偵測每張卡，把結果放進 c['sig']（已經有 sig 的卡不判斷），並更新 state。回傳統計 dict。
    bar＝資料日（日數）、bd＝資料日字串；held＝沿用上一期（不寫 state）"""
    try: S = json.load(open(state_path, encoding='utf-8'))
    except Exception: S = {}
    if S.get('date') == bd: prev = S.get('prev') or {}
    elif S.get('date') and S['date'] < bd: prev = S.get('act') or {}
    else: prev = {}
    import datetime as dt
    ep = dt.date(1970, 1, 1)
    ddays = lambda a, b: (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
    act, n_hit, n_show, n_on = {}, 0, 0, 0
    for ch in chapters:
        if ch.get('id') == 'today': continue
        for g in ch.get('groups') or []:
            hits = []
            for c in g.get('charts') or []:
                if c.get('na') or c.get('sig') or c.get('qa'): continue
                try: b = detect(c, bar)
                except Exception: b = None
                if not b: continue
                sid = '%s:%s:%s' % (c['k'], b['kind'], b['dir'])
                p = prev.get(sid); first = p[0] if p else bd; peak = p[1] if p else None
                renew = bool(p) and peak is not None and ((b['val'] > peak) if b['dir'] == 'up' else (b['val'] < peak))
                npk = b['val'] if peak is None else (max(peak, b['val']) if b['dir'] == 'up' else min(peak, b['val']))
                act[sid] = [first, round(npk, 6)]
                days = ddays(first, bd) + 1
                b.update(c=c, sid=sid, days=days, new=days == 1 and not b.get('step'), renew=renew and not b.get('step'), on=(days > ONGOING and not renew) or bool(b.get('step')))   # 年齡階梯造成的：卡上照樣寫，但算持續中、不亮提示
                b['rank'] = b['score'] * (1.5 if b['new'] or renew else max(0.35, 0.75 ** (days - 1)))
                n_hit += 1
                if b.get('step'):   # 年齡階梯造成的：不和同組比，自己的卡上寫明「整批滿一年」，算持續中
                    t = _texts(c, b, ep); t.update(new=0, d=days, on=1, auto=1); c['sig'] = [t]; n_show += 1; n_on += 1
                    continue
                hits.append(b)
            if not hits: continue
            hits.sort(key=lambda q: (q['on'], -q['rank']))
            top = hits[0]; peers = [dict(zh=q['c'].get('zh') or '', en=q['c'].get('en') or '') for q in hits[1:] if not q['on']] if not top['on'] else []
            t = _more(_texts(top['c'], top, ep), peers)
            t.update(new=1 if (top['new'] or top['renew']) else 0, d=top['days'], on=1 if top['on'] else 0, auto=1)
            top['c']['sig'] = [t]; n_show += 1; n_on += 1 if top['on'] else 0
    if not held:
        json.dump(dict(date=bd, prev=prev, act=act), open(state_path, 'w', encoding='utf-8'), ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return dict(hits=n_hit, shown=n_show, ongoing=n_on)
