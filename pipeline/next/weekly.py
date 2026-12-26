# -*- coding: utf-8 -*-
"""週報頁（2026-12-26 產品檢視，使用者「全部都做」）：給不是每天來的讀者，一週一頁。

全部由程式從已經發布的日報整理，不另外寫判讀：
  week/<2026-W52>/      週一到週日：這週收盤怎麼走、三個期限的立場有沒有改、每天的頭條、結案的發現（成立／不成立）、
                        這週列過的轉折價位有沒有被收盤越過、每天幾張圖換方向、接下來一週的日子
  week/                 索引，新的在前
  en/week/…、zh-hans/week/…  英文版要那一週每一期都有英文存檔才出；簡體版和其他靜態頁一樣整頁轉
這一週還沒過完也出一頁，標「進行中」，每天跟著更新；週日那一期出來（週一早上）就是完整的一週。
資料：recap.py（data/calls.jsonl、data/archive、data/leans.json）。pages.py 的 main 呼叫 write_all，頁面外框、樣式、頁尾都用 pages.py 的。
只寫事實：立場從哪天改、價位有沒有被收盤越過、發現結案的結果；不算準確率，不給交易建議。"""
import datetime as dt, html, json, os
import recap
import hans as HANS

esc = lambda s: html.escape(str(s if s is not None else ''), quote=True)
WD = ('一', '二', '三', '四', '五', '六', '日'); WDE = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')
MON = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
DN = recap.DIR; CLS = dict(up='up', down='dn', neu='')
n0 = lambda v: format(int(round(v)), ',')
pct = lambda v: ('+' if v > 0 else '−' if v < 0 else '') + '%.1f%%' % abs(v)
md = lambda d: '%d/%d' % (int(d[5:7]), int(d[8:10]))
mde = lambda d: '%s %d' % (MON[int(d[5:7]) - 1], int(d[8:10]))
wd = lambda d: dt.date.fromisoformat(d).weekday()
DSC_ZH = '比特幣週報：每週一頁，整理這一週收盤怎麼走、短線中線長線的看法有沒有改、每天的頭條、哪些發現成立或不成立、轉折價位有沒有被收盤越過。'
DSC_EN = 'Weekly Bitcoin review: one page a week on how the close moved, whether the short-, mid- and long-term views changed, each day’s headline, which findings held or failed, and which turning levels a close went through.'


def wk_name(w, en):
    y, n = w['id'].split('-W'); return ('Week %d, %s' % (int(n), y)) if en else ('%s 第 %d 週' % (y, int(n)))


def stance_rows(w, prev):
    """三個期限這一週怎麼走：[(鍵, 週初方向, 週末方向, [(改的那天, 從, 到)], 週中才開始寫的那天或 None)]；整週都沒寫的期限不列"""
    out = []
    for k, _, _ in recap.HZ:
        seq = [(e['d'], e.get(k)) for e in w['days'] if e.get(k) in DN]
        if not seq: continue
        p0 = prev.get(k) if prev and prev.get(k) in DN else None; ch = []; cur = p0
        for d, v in seq:
            if cur and v != cur: ch.append((d, cur, v))
            cur = v
        out.append((k, p0 or seq[0][1], seq[-1][1], ch, seq[0][0] if not p0 and seq[0][0] != w['days'][0]['d'] else None))
    return out


def facts(w, prev, after):
    c1 = w['days'][-1]['c']; ch = (c1 / w['base'] - 1) * 100
    fu = [(e['d'], i, s) for e in w['days'] for i, s in e['fu']]
    return dict(c0=w['base'], c1=c1, ch=ch, st=stance_rows(w, prev), fu=fu, ok=sum(1 for x in fu if x[2] == 'confirmed'), no=sum(1 for x in fu if x[2] == 'refuted'), lv=recap.levels(w, after))


def lead(w, F, en):
    """這一週一句話：收盤、立場有沒有改、結案幾則"""
    hn = {k: (z, e) for k, z, e in recap.HZ}; chg = [r for r in F['st'] if r[1] != r[2]]; back = [r for r in F['st'] if r[1] == r[2] and r[3]]; same = [r for r in F['st'] if not r[3] and not r[4]]; new = [r for r in F['st'] if not r[3] and r[4]]   # new：這一週中間才開始寫的期限   # back：中間改過、週末又回到原本的方向
    if en:
        s = 'The close went from %s to %s (%s)%s.' % (n0(F['c0']), n0(F['c1']), pct(F['ch']), '' if w['done'] else ' so far this week')
        if chg: s += ' ' + '; '.join('the %s view went from %s to %s' % (hn[k][1].lower(), DN[a][1], DN[b][1]) for k, a, b, _, _ in chg).capitalize() + '.'
        if back: s += ' ' + '; '.join('the %s view changed during the week and ended back at %s' % (hn[k][1].lower(), DN[b][1]) for k, a, b, _, _ in back).capitalize() + '.'
        if same: s += ' ' + ', '.join('%s stayed %s' % (hn[k][1].lower(), DN[b][1]) for k, a, b, _, _ in same).capitalize() + '.'
        if new: s += ' ' + '; '.join('the %s view is recorded from %s: %s' % (hn[k][1].lower(), mde(d), DN[b][1]) for k, a, b, _, d in new).capitalize() + '.'
        if F['fu']: s += ' %d finding%s closed: %d held, %d failed.' % (len(F['fu']), 's' if len(F['fu']) > 1 else '', F['ok'], F['no'])
        return s
    s = '收盤從 %s 到 %s（%s）%s。' % (n0(F['c0']), n0(F['c1']), pct(F['ch']), '' if w['done'] else '，這一週還沒過完')
    if chg: s += '、'.join('%s從%s改成%s' % (hn[k][0], DN[a][0], DN[b][0]) for k, a, b, _, _ in chg) + '。'
    if back: s += '、'.join('%s中間改過，週末回到%s' % (hn[k][0], DN[b][0]) for k, a, b, _, _ in back) + '。'
    if same: s += '、'.join('%s維持%s' % (hn[k][0], DN[b][0]) for k, a, b, _, _ in same) + '。'
    if new: s += '、'.join('%s從 %s 開始寫，%s' % (hn[k][0], md(d), DN[b][0]) for k, a, b, _, d in new) + '。'
    if F['fu']: s += '結案 %d 則發現：%d 則成立、%d 則不成立。' % (len(F['fu']), F['ok'], F['no'])
    return s


def title_line(w, F, en):
    v = '漲' if F['ch'] > 0 else '跌' if F['ch'] < 0 else '持平'
    if en: return 'The week: close %s → %s, %s' % (n0(F['c0']), n0(F['c1']), pct(F['ch']))
    return '這一週：收盤 %s → %s，%s' % (n0(F['c0']), n0(F['c1']), ('%s %.1f%%' % (v, abs(F['ch']))) if F['ch'] else v)


def has_en(w, A):
    return all(A.get(e['d']) and A[e['d']][1] for e in w['days'])


def week_page(w, i, W, A, en, P):
    """一週一頁。W 是所有週（舊到新），i 是這一週的位置；A 是 pages.archive() 的 {日期: (中文, 英文)}"""
    prev = W[i - 1]['days'][-1] if i > 0 else None; after = W[i + 1]['days'][:1] if i + 1 < len(W) else []
    F = facts(w, prev, after); T = lambda z, e: e if en else z; D = mde if en else md
    pz, pe = 'week/%s/' % w['id'], ('en/week/%s/' % w['id'] if has_en(w, A) else None); me = pe if en else pz; up = '../' * me.count('/')
    bb = up + ('en/brief/' if en else 'brief/'); note = lambda d: (A.get(d) or (None, None))[1 if en else 0] or {}
    last = w['days'][-1]['d']
    b = ['<p class="mono crumb"><a href="%s">%s</a> / %s</p>' % (up + ('en/week/' if en else 'week/'), T('週報', 'Weekly review'), esc(wk_name(w, en))),
         '<p class="mono" style="margin:14px 0 0">%s%s</p>' % (T('%s（一）–%s（日）' % (md(w['mon']), md(w['sun'])), '%s (Mon) – %s (Sun)' % (mde(w['mon']), mde(w['sun']))),
                                                               '' if w['done'] else T(' · 進行中，目前到 %s' % md(last), ' · in progress, up to %s' % mde(last))),
         '<h1 class="long">%s</h1>' % esc(title_line(w, F, en)), '<p class="read">%s</p>' % esc(lead(w, F, en))]
    if i == len(W) - 1: b.append('<a class="cta" href="%sapp/?lang=%s">%s →</a>' % (up, 'en' if en else 'zh', T('打開今天的 Daybreak', 'Open today’s Daybreak')))
    # 立場
    if F['st']:
        li = []
        for k, a, z, ch, st0 in F['st']:
            nm = next(T(zh, e_) for kk, zh, e_ in recap.HZ if kk == k)
            v = ('%s → %s' % (DN[a][1 if en else 0], DN[z][1 if en else 0])) if a != z else DN[z][1 if en else 0]
            p = T('；'.join('%s 從%s改成%s' % (md(d), DN[x][0], DN[y][0]) for d, x, y in ch), '; '.join('%s: %s to %s' % (mde(d), DN[x][1], DN[y][1]) for d, x, y in ch)) if ch else T('%s 起開始寫，之後沒有改' % md(st0), 'Recorded from %s; no change since' % mde(st0)) if st0 else T('整週沒有改', 'No change all week')
            li.append('<li><div class="mono">%s</div><div class="v %s">%s</div><p>%s</p></li>' % (esc(nm), CLS[z], esc(v), esc(p)))
        b.append('<section><h2>%s</h2><ul class="items">%s</ul><p class="src" style="margin-top:14px">%s</p></section>' % (T('看法有沒有改', 'Did the view change'), ''.join(li),
                 T('短線是幾天到幾週，中線一到三個月，長線半年以上。這裡只記每天日報寫的方向和哪天改的，不算對錯。', 'Short-term means days to weeks, mid-term one to three months, long-term half a year or more. This only records the side each daily brief took and the day it changed; it does not grade them.')))
    # 每天的頭條
    li = []; pc = w['base']
    for e in w['days']:
        a = note(e['d']); dch = (e['c'] / pc - 1) * 100 if pc else 0; pc = e['c']
        hd = a.get('headline') or (A.get(e['d']) or ({},))[0].get('headline') or ''
        li.append('<li><div class="mono">%s · %s %s · %s</div>%s</li>' % (T('%s（%s）' % (md(e['d']), WD[wd(e['d'])]), '%s, %s' % (WDE[wd(e['d'])], mde(e['d']))), T('收盤', 'close'), n0(e['c']), pct(dch),
                  ('<a class="t" href="%s%s/">%s</a>' % (bb, e['d'], esc(hd))) if A.get(e['d']) and (not en or A[e['d']][1]) else '<span class="t">%s</span>' % esc(hd)))
    b.append('<section><h2>%s</h2><ul class="list">%s</ul></section>' % (T('每天的頭條', 'Each day’s headline'), ''.join(li)))
    # 結案的發現
    if F['fu']:
        li = []
        for d, fid, st in F['fu']:
            z = next((f for f in ((A.get(d) or ({},))[0].get('followups') or []) if f.get('id') == fid), {}); ef = next((f for f in (((A.get(d) or (None, None))[1] or {}).get('followups') or []) if f.get('id') == fid), None)
            f = (ef or z) if en else z
            if en and not ef: continue
            li.append('<li><span class="pill %s">%s</span><a class="t" href="%s%s/">%s</a><p>%s</p></li>' % ('up' if st == 'confirmed' else 'dn', T('成立', 'Held') if st == 'confirmed' else T('不成立', 'Failed'), bb, d, esc(f.get('title') or fid),
                      esc(T('%s 結案。' % md(d), 'Closed %s. ' % mde(d)) + (f.get('say') or ''))))
        if li: b.append('<section><h2>%s</h2><p class="dim">%s</p><ul class="list">%s</ul></section>' % (T('這一週結案的發現', 'Findings that closed this week'),
                        T('每則發現寫的時候就定好什麼算成立、什麼算不成立，到期或條件達到就結案。這一週 %d 則：%d 則成立、%d 則不成立。' % (len(F['fu']), F['ok'], F['no']),
                          'Each finding states up front what would confirm or refute it, and closes when a condition is met or the deadline passes. This week %d closed: %d held, %d failed.' % (len(F['fu']), F['ok'], F['no'])), ''.join(li)))
    # 轉折價位
    if F['lv']:
        WEN = {}
        for e in w['days']:
            zz, ee = (A.get(e['d']) or ({}, None))
            for x, y in zip((zz or {}).get('watch') or [], (ee or {}).get('watch') or []):
                if x.get('label') and y.get('label'): WEN.setdefault(x['label'], y['label'])
        li = []
        for x in F['lv']:
            upd = x['dir'] == 'up'
            res = (T('%s 收盤 %s，%s' % (md(x['hit']), n0(x['c']), '站上了' if upd else '跌破了'), 'Closed at %s on %s, %s it' % (n0(x['c']), mde(x['hit']), 'above' if upd else 'below')) if x['hit']
                   else T('到%s都沒有收盤%s' % ('週末' if w['done'] else '目前', '站上' if upd else '跌破'), 'No close %s it %s' % ('above' if upd else 'below', 'by the end of the week' if w['done'] else 'so far')))
            li.append('<li><div class="mono">%s</div><span class="t">%s %s</span><p>%s</p></li>' % (T('%s 列出 · 當時在價格%s' % (md(x['on']), '上方' if upd else '下方'), 'Listed %s · %s price then' % (mde(x['on']), 'above' if upd else 'below')),
                      esc(T(x['label'], WEN.get(x['label']) or x['label'])), n0(x['value']), esc(res)))
        b.append('<section><h2>%s</h2><p class="dim">%s</p><ul class="list">%s</ul></section>' % (T('這一週盯的價位，後來怎樣', 'The levels watched this week, and what happened'),
                 T('每天頭版列三個轉折價位。同一個名字只算第一次列出的那個值，只看之後的收盤有沒有越過，盤中碰到不算。', 'Each front page lists three turning levels. A level counts at the value it was first listed with, and only a later close beyond it counts; intraday touches do not.'), ''.join(li)))
    # 換方向的圖
    nf = [(e['d'], e['nf']) for e in w['days'] if e.get('nf') is not None]
    if nf: b.append('<section><h2>%s</h2><p class="dim">%s</p></section>' % (T('每天幾張圖換了方向', 'How many charts changed side each day'),
                    esc(T('、'.join('%s %d 張' % (md(d), n) for d, n in nf) + '。翻成中性也算一次；一張圖來回翻會算好幾次。', ', '.join('%s: %d' % (mde(d), n) for d, n in nf) + '. A flip to neutral counts too, and a chart that flips back and forth counts each time.'))))
    # 接下來的日子
    ev = [x for x in (note(last).get('events') or []) if isinstance(x, dict) and last < (x.get('date') or '') <= recap.A(w['sun'], 7)]
    if ev: b.append('<section><h2>%s</h2><ul class="list">%s</ul></section>' % (T('接下來一週的日子' if w['done'] else '接下來的日子', 'Dates in the week ahead' if w['done'] else 'Dates ahead'),
                    ''.join('<li><div class="mono">%s</div><span class="t">%s</span></li>' % (T('%s（%s）' % (md(x['date']), WD[wd(x['date'])]), '%s, %s' % (WDE[wd(x['date'])], mde(x['date']))), esc(x.get('label') or '')) for x in ev)))
    ok = lambda j: 0 <= j < len(W) and (not en or has_en(W[j], A))
    nav = [('<a href="../%s/">← %s</a>' % (W[i - 1]['id'], esc(wk_name(W[i - 1], en)))) if ok(i - 1) else '<span></span>']
    if ok(i + 1): nav.append('<a href="../%s/">%s →</a>' % (W[i + 1]['id'], esc(wk_name(W[i + 1], en))))
    b.append('<section class="pn">%s</section>' % ''.join(nav))
    rng = T('%s–%s' % (md(w['mon']), md(w['sun'])), '%s – %s' % (mde(w['mon']), mde(w['sun'])))
    t = T('比特幣週報 %s（%s）：收盤 %s → %s · Daybreak' % (wk_name(w, False), rng, n0(F['c0']), n0(F['c1'])), 'Bitcoin weekly review, %s (%s): close %s → %s · Daybreak' % (wk_name(w, True), rng, n0(F['c0']), n0(F['c1'])))
    dsc = lead(w, F, en)
    graph = [P.WEBSITE, P.PERSON,
             {'@type': 'Article', '@id': P.SITE + me + '#page', 'url': P.SITE + me, 'headline': t[:110], 'description': dsc, 'inLanguage': 'en' if en else 'zh-Hant', 'datePublished': w['days'][0]['d'], 'dateModified': last,
              'author': {'@id': P.PERSON['@id']}, 'publisher': {'@id': P.PERSON['@id']}, 'isPartOf': {'@id': P.WEBSITE['@id']}, 'about': {'@type': 'Thing', 'name': 'Bitcoin', 'sameAs': 'https://en.wikipedia.org/wiki/Bitcoin'}},
             P.crumbs(P.SITE + me + '#crumbs', [('Daybreak', 'app/'), (T('週報', 'Weekly review'), 'en/week/' if en else 'week/'), (wk_name(w, en), me)])]
    return P.shell(en, pz, pe, t, dsc, ''.join(b), graph)


def index_page(W, A, en, P):
    T = lambda z, e: e if en else z; li = []
    for i in range(len(W) - 1, -1, -1):
        w = W[i]
        if en and not has_en(w, A): continue
        F = facts(w, W[i - 1]['days'][-1] if i > 0 else None, W[i + 1]['days'][:1] if i + 1 < len(W) else [])
        li.append('<li><div class="mono">%s · %s%s</div><a class="t" href="%s/">%s</a><p>%s</p></li>' % (esc(wk_name(w, en)), T('%s–%s' % (md(w['mon']), md(w['sun'])), '%s – %s' % (mde(w['mon']), mde(w['sun']))),
                  '' if w['done'] else T(' · 進行中', ' · in progress'), w['id'], esc(title_line(w, F, en)), esc(lead(w, F, en))))
    t = T('比特幣週報：每週一頁的行情整理 · Daybreak', 'Bitcoin weekly review: one page a week · Daybreak'); p = 'en/week/' if en else 'week/'
    b = '<p class="mono crumb">%s</p><h1>%s</h1><p class="dim">%s</p><section><ul class="list">%s</ul></section>' % (T('%d 週' % len(li), '%d weeks' % len(li)), T('比特幣週報', 'Bitcoin weekly review'), T(DSC_ZH, DSC_EN), ''.join(li))
    graph = [P.WEBSITE, P.PERSON, {'@type': 'CollectionPage', '@id': P.SITE + p + '#page', 'url': P.SITE + p, 'name': t, 'inLanguage': 'en' if en else 'zh-Hant', 'dateModified': W[-1]['days'][-1]['d'], 'isPartOf': {'@id': P.WEBSITE['@id']}}]
    return P.shell(en, 'week/', 'en/week/', t, T(DSC_ZH, DSC_EN), b, graph)


def build_weeks(A):
    """有存檔的日子才算；一週不到 3 期（最早那幾天、資料斷掉）不出頁"""
    try: N = json.load(open(os.path.join(recap.REPO, 'data', 'notes.json'), encoding='utf-8'))   # 今天這一期還沒進存檔時，結案的發現從 notes.json 讀
    except Exception: N = None
    DS = [e for e in recap.days(N) if e['d'] in A]
    return [w for w in recap.weeks(DS) if len(w['days']) >= 3]


def write_all(out, P, A):
    """pages.py 的 main 呼叫：寫出每一週和索引（繁、簡、英），回傳 sitemap 要加的 (繁體網址, 英文網址, lastmod, 簡體網址)"""
    W = build_weeks(A); urls = []; H = HANS.available()
    if not W: return urls
    for i, w in enumerate(W):
        P.write(out, 'week/%s' % w['id'], week_page(w, i, W, A, False, P))
        e = has_en(w, A)
        if e: P.write(out, 'en/week/%s' % w['id'], week_page(w, i, W, A, True, P))
        if H: P.write(out, 'zh-hans/week/%s' % w['id'], P.hans_page(week_page, w, i, W, A, False, P))
        urls.append(('week/%s/' % w['id'], ('en/week/%s/' % w['id']) if e else None, w['days'][-1]['d'], ('zh-hans/week/%s/' % w['id']) if H else None))
    for en in (False, True): P.write(out, 'en/week' if en else 'week', index_page(W, A, en, P))
    if H: P.write(out, 'zh-hans/week', P.hans_page(index_page, W, A, False, P))
    urls.append(('week/', 'en/week/', W[-1]['days'][-1]['d'], 'zh-hans/week/' if H else None))
    print('weekly: %d weeks (%d en), latest %s%s' % (len(W), sum(1 for w in W if has_en(w, A)), W[-1]['id'], '' if W[-1]['done'] else ' in progress'))
    return urls
