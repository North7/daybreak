# -*- coding: utf-8 -*-
"""data/agent.json、data/series/ 的欄位約定（pipeline/next/agent.py，2026-12-27）。外面的程式（語音助理）照這些欄位讀，改名或刪除要把 agent.V 加 1。
先跑過 pipeline/next/build.py 才有資料可讀。用法：python3 tests/test_agent.py"""
import json, os, re, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'pipeline', 'next'))
import agent as A
FAIL = []
def ok(name, cond, got=''):
    if not cond: FAIL.append('%s %s' % (name, got))
D = re.compile(r'^\d{4}-\d\d-\d\d(T\d\d:\d\d)?$'); two = lambda o: isinstance(o, dict) and set(o) >= {'zh', 'en'} and all(isinstance(o[k], str) for k in ('zh', 'en'))

out = tempfile.mkdtemp(); A.main(out); rd = lambda *p: json.load(open(os.path.join(out, 'data', *p), encoding='utf-8')); J = rd('agent.json')
ok('版本', J['v'] == 1, J['v'])
ok('最上層欄位', set(J) >= set('v date updated edition close chg complete headline summary stance lean watch changes findings events pages series_url charts'.split()), sorted(J))
ok('300 KB 內', os.path.getsize(os.path.join(out, 'data', 'agent.json')) < 300 * 1024, os.path.getsize(os.path.join(out, 'data', 'agent.json')))
ok('雙語', two(J['headline']) and two(J['summary']) and two(J['stance']['label']))
ok('三種期限', all(J['lean'][h]['dir'] in ('up', 'down', 'neu', None) and set(J['lean'][h]) == {'dir', 'since', 'counts', 'questions'} for h in 'sml'), J['lean'])
ok('不放運營資料', not re.search(r'"(replies|longposts|picks|x_post|followups)"', json.dumps(J)))
WK = (A.dt.date.fromisoformat(J['date']) + A.dt.timedelta(7)).isoformat()   # 一週一筆的圖，還沒走完的那週記在週末
ks = [c['k'] for c in J['charts']]; ok('圖代號不重複、不會少一大片', len(ks) == len(set(ks)) and len(ks) > 100, len(ks))
F = {f[:-5] for f in os.listdir(os.path.join(out, 'data', 'series'))}; ok('series 欄位和檔案對得上', F == {c['k'] for c in J['charts'] if c['series']}, F ^ {c['k'] for c in J['charts'] if c['series']})
for c in J['charts']:
    k = c['k']; ok(k + ' 欄位', set(c) >= set('k zh en page section lab horizon lean prev_lean flipped strength view why changes_if now prev also names search src url url_en series'.split()) and all(two(c[x]) for x in ('section', 'view', 'why', 'changes_if', 'src')))
    ok(k + ' 方向', c['lean'] in ('up', 'down', 'neu', None) and c['prev_lean'] in ('up', 'down', 'neu', None) and c['horizon'] in ('s', 'm', 'l', None), (c['lean'], c['prev_lean'], c['horizon']))
    for r in [c['now']] + c['also'] + [c['prev']]:
        ok(k + ' 讀數', r is None or (two(r['text']) and D.match(r['date']) and r['date'] <= J['date'] and (r['v'] is None or A.num(r['v']))), r)
    if not c['series']: continue
    s = rd('series', k + '.json')
    for w in [s] + s.get('views', []):
        for l in [w['main']] + w['others']:
            d = [p[0] for p in l['points']]; ok(k + ' 數列', two(l['label']) and d == sorted(set(d)) and d[-1] <= WK and all(D.match(p[0]) and A.num(p[1]) for p in l['points']), (l['label'], len(d)))
    n = c['now']
    if n and c['prev']: ok(k + ' 現在的讀數＝數列最後一點', s['main']['points'][-1] == [n['date'], n['v']] and s['main']['points'][-2] == [c['prev']['date'], c['prev']['v']])
# 預設打開的檢視（_m）排第一，讀數和頁面卡片上的一樣；只換畫法的檢視不重複出讀數
_c = dict(k='x', zh='圖', en='X', f='n1', ser=[dict(c=1, zh='一年', en='1y')], rows=[[1, 5], [2, 6]], _m=1, modes=[dict(mz='90 天', me='90d', rows=[[1, 7], [2, 8]]), dict(mz='一年', me='1y'), dict(mz='粗線', me='bold', w=2)])
ok('預設檢視', [A.reading(A.views(_c)[0], '1970-01-03')[0]['v'], [x['v'] for x in A.also(_c, '1970-01-03', A.reading(A.views(_c)[0], '')[0])], A.series(_c)['main']['points'][-1], A.series(_c)['view']['zh']] == [6, [8], ['1970-01-03', 6], '一年'])
# 轉折點方向：在收盤上面＝等站上，下面＝等跌破；判讀和數字不同天時不混在一起
w = lambda *v: A.watch(dict(watch=[dict(label='甲', value=x, note='') for x in v]), dict(watch=[dict(label='A', value=v[0], note='')]), 100)
ok('轉折點方向', [x['side'] for x in w(110, 90)] == ['above', 'below'] and w(110, 90)[0]['label'] == dict(zh='甲', en='A'))
L = list(A.load()); L[3] = dict(L[3], date='2000-01-01'); B, _ = A.build(*L, 'x'); ok('判讀還沒寫好：標成不完整、不放舊的', not B['complete'] and not B['watch'] and not B['findings']['zh'])
ok('數字寫法', [A.text(*x) for x in (('usd0', -1234.5), ('pct1', 0), ('btc', -96607), ('btc0', 16798), ('usdB', -2.4), ('n2', .125))] ==
   [A.two(*x) for x in (('$−1,235', '$−1,235'), ('0.0%',) * 2, ('−9.7 萬顆', '−97K BTC'), ('1.68 萬顆', '16.8K BTC'), ('−24 億美元', '−$2.4B'), ('0.13',) * 2)], [A.text(*x) for x in (('usd0', -1234.5), ('pct1', 0), ('btc', -96607), ('btc0', 16798), ('usdB', -2.4), ('n2', .125))])
if FAIL: print('\n'.join('✗ ' + f for f in FAIL[:40])); print('共 %d 個問題' % len(FAIL)); sys.exit(1)
print('agent.json 檢查通過：%d 張圖、%d 個數列檔' % (len(ks), len(F)))
