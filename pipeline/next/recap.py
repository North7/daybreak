# -*- coding: utf-8 -*-
"""判讀的流水帳（2026-12-26 產品檢視，使用者「全部都做」）：每個收盤日一筆，三個地方用同一份。

1. 頭部摘要每句後面的紀錄（runs）：這個立場從哪天起、第幾天、起算那天收盤到今天漲跌多少。只寫事實，不算準確率
   （完整的成績頁等 calls_score.py 的公開條件滿足才上）。
2.「你上次來之後」（since）：近 45 個收盤日每天一列，讀者的瀏覽器自己比上次看的那一期到今天變了什麼（page.html）。
3. 週報頁（weeks，weekly.py）：週一到週日一頁。

來源都是已經發布、之後不改的紀錄：
- data/calls.jsonl（calls_log.py）：每天的立場 st／mt／lt、轉折價位、收盤。立場取那一天最後一版（網站現在顯示的）。
  今天這一期如果還沒記進去（calls_log 在 share.yml 裡比建站晚跑），用 notes.json 現算一筆。
- data/archive/日期.json：那一期的頭條、追蹤中的發現（followups 的 status）。
- data/leans.json 的 hist：每張圖每天的偏向，數相鄰兩天換方向的張數（2026-12-12 起才有）。
中線（mt）2026-12-26 那一期才開始寫，之前是 None：不回填，沒有發布過的判讀不能事後補。"""
import datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(1, os.path.join(REPO, 'pipeline'))
import calls_log

HZ = (('st', '短線', 'Short-term'), ('mt', '中線', 'Mid-term'), ('lt', '長線', 'Long-term'))
DIR = dict(up=('偏多', 'bullish'), down=('偏空', 'bearish'), neu=('中性', 'neutral'))
A = lambda d, k: (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()
_J = lambda *p: json.load(open(os.path.join(REPO, *p), encoding='utf-8'))


def _closed(fu):
    return [(f.get('id'), f.get('status')) for f in fu or [] if isinstance(f, dict) and f.get('id') and f.get('status') in ('confirmed', 'refuted')]


def days(notes=None, close=None, repo=None):
    """每個收盤日一筆，舊到新：{d, c 收盤, st, mt, lt, ed 期數, w 轉折價位（那天第一版，讀者先看到的）, fu 那天第一次結案的發現 [(id, status)], nf 換方向的張數或 None}"""
    R = repo or REPO; J = lambda *p: json.load(open(os.path.join(R, *p), encoding='utf-8'))
    try: C = [json.loads(x) for x in open(os.path.join(R, 'data', 'calls.jsonl'), encoding='utf-8') if x.strip()]
    except Exception: C = []
    try: px = {r['date']: r['close'] for r in J('data', 'history', 'index.json') if r.get('close')}
    except Exception: px = {}
    D = {}
    for r in C:   # 檔案是照時間加的：同一天後面的版本蓋掉前面的立場，轉折價位留第一版
        e = D.setdefault(r['date'], dict(d=r['date'], w=[x for x in r.get('watch') or [] if isinstance(x.get('value'), (int, float)) and x.get('dir')] if r.get('watch_kind') == 'turning' else []))
        e.update(c=r.get('close') or px.get(r['date']), st=r.get('st'), mt=r.get('mt'), lt=r.get('lt'), ed=r.get('edition'))
    if notes and notes.get('date'):   # 今天這一期：以現在的 notes 為準
        r = calls_log.row(notes, close or px.get(notes['date'])); e = D.setdefault(notes['date'], dict(d=notes['date'], w=[x for x in r['watch'] if isinstance(x.get('value'), (int, float)) and x.get('dir')]))
        e.update(c=r['close'] or e.get('c'), st=r['st'], mt=r.get('mt'), lt=r['lt'], ed=r['edition'])
    try: H = J('data', 'leans.json').get('hist') or {}
    except Exception: H = {}
    import odds   # 2026-12-28 看法改照機率給的第一天，換方向的張數改用規則函式原本的方向數，不把規則調整算成行情變化
    try: H1 = J('data', 'leans.json').get('raw') or {}
    except Exception: H1 = {}
    hd = sorted(H); seen = set(); out = []; W = lambda d, p: H1[d] if p < odds.START <= d and d in H1 else H[d]
    for d in sorted(D):
        e = D[d]; e.setdefault('c', px.get(d)); fu = None; an = None
        if notes and notes.get('date') == d: fu = notes.get('followups')
        else:
            try: an = J('data', 'archive', d + '.json'); fu = an.get('followups')
            except Exception: fu = None
        if an and d >= '2026-11-16' and not (e.get('st') and e.get('lt')):   # 舊版記帳漏認的日子（12/09「短線轉中性」、長線只寫在摘要的標籤）：用那一期存檔的原文重新認
            a_, m_, b_ = calls_log.sides((an.get('stance') or {}).get('short'), (an.get('stance') or {}).get('label'), an.get('summary'))
            e['st'] = e.get('st') or a_; e['lt'] = e.get('lt') or b_; e['mt'] = e.get('mt') or m_
        e['fu'] = [x for x in _closed(fu) if x[0] not in seen]; seen.update(x[0] for x in e['fu'])
        i = hd.index(d) if d in H else -1
        e['nf'] = sum(1 for k, v in W(d, hd[i - 1]).items() if k in H[hd[i - 1]] and H[hd[i - 1]][k] != v) if i > 0 and (dt.date.fromisoformat(d) - dt.date.fromisoformat(hd[i - 1])).days == 1 else None
        if e.get('c'): out.append(e)
    return out


def runs(DS):
    """現在每個期限的立場連了幾天：{st: {dir, since, n, c0, c1, chg, prev}, mt:…, lt:…}。n 是日曆天（含起算那天）；
    中間缺一期照樣連著算，但立場欄是空的那天（還沒開始寫）就斷。prev 是改之前的方向"""
    out = {}
    if not DS: return out
    last = DS[-1]
    for k, _, _ in HZ:
        v = last.get(k)
        if v not in DIR: continue
        i = len(DS) - 1
        while i > 0 and DS[i - 1].get(k) == v: i -= 1
        s = DS[i]; pv = DS[i - 1].get(k) if i > 0 else None
        out[k] = dict(dir=v, since=s['d'], n=(dt.date.fromisoformat(last['d']) - dt.date.fromisoformat(s['d'])).days + 1, c0=round(s['c']), c1=round(last['c']),
                      chg=round((last['c'] / s['c'] - 1) * 100, 1), prev=pv if pv in DIR else None)
    return out


def since(DS, n=45):
    """給「你上次來之後」：近 n 個收盤日，每天 [日期, 收盤, 短, 中, 長, 換方向張數, 成立幾則, 不成立幾則]"""
    return [[e['d'], round(e['c']), e.get('st'), e.get('mt'), e.get('lt'), e.get('nf'), sum(1 for x in e['fu'] if x[1] == 'confirmed'), sum(1 for x in e['fu'] if x[1] == 'refuted')] for e in DS[-n:]]


def week_of(d):
    y, w, _ = dt.date.fromisoformat(d).isocalendar(); return '%d-W%02d' % (y, w)


def weeks(DS):
    """週一到週日一組，舊到新：{id '2026-W52', mon, sun, days [...], base 上一週最後一天的收盤（沒有就用這週第一天）, done 週日那一期出了沒}"""
    out = []; prev = None
    for e in DS:
        k = week_of(e['d'])
        if not out or out[-1]['id'] != k:
            m = A(e['d'], -dt.date.fromisoformat(e['d']).weekday()); out.append(dict(id=k, mon=m, sun=A(m, 6), days=[], base=prev['c'] if prev else None))
        out[-1]['days'].append(e); prev = e
    for w in out:
        if w['base'] is None: w['base'] = w['days'][0]['c']
        w['done'] = w['days'][-1]['d'] == w['sun']
    return out


def levels(w, after=None):
    """這週列過的轉折價位各自怎麼了：同一個名字只算第一次列的那個值，看它列出之後（到下一週第一天為止的收盤）有沒有哪天收盤越過。
    回傳 [{label, value, dir, on 列出那天, hit 越過那天或 None, c 那天收盤}]；只看收盤，盤中碰到不算（和今天頁「昨天盯的價位」同一個標準）"""
    seen = {}; ds = list(w['days']) + list(after or [])
    for e in w['days']:
        for x in e.get('w') or []:
            if x['label'] in seen: continue
            hit = next((q for q in ds if q['d'] > e['d'] and (q['c'] >= x['value'] if x['dir'] == 'up' else q['c'] <= x['value'])), None)
            seen[x['label']] = dict(label=x['label'], value=x['value'], dir=x['dir'], on=e['d'], hit=hit['d'] if hit else None, c=round(hit['c']) if hit else None)
    return list(seen.values())


if __name__ == '__main__':
    N = _J('data', 'notes.json'); DS = days(N)
    print(len(DS), '天', DS[0]['d'], '→', DS[-1]['d']); print('runs', json.dumps(runs(DS), ensure_ascii=False)); print('since', since(DS)[-3:])
    for w in weeks(DS)[-2:]: print(w['id'], w['mon'], w['sun'], len(w['days']), 'base', w['base'], 'done', w['done'], levels(w))
