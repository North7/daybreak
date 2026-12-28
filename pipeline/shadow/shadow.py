# -*- coding: utf-8 -*-
"""每日判斷的自我改進試跑（2026-12-27 使用者：「用Self-Improving Harness 和 遞迴式自我演進 RSI 自我優化」→ 同意先試跑）。

只在背後記錄：不改日報、不改網站、不改 docs/CLAUDE_DAILY.md。每週一跑一次（.github/workflows/shadow.yml）：
1. 記下上週每天的輸入（days.jsonl）：收盤、日報第一版的短／中／長線、各期限圖表的多空張數。
2. 算進行中的試跑。評分在 score.py，固定不能動；過關才開一張 issue 問使用者要不要採用，不會自己採用。
3. 找弱點：哪一種情況下的判讀最不準；從 GRID 這張固定清單挑一條對應的修改，過去的前半和後半都要變好才登記，從明天開始算。
遞迴的那一層只有一點：哪一類修改以前試過沒過，就往後排（rank）。12/27 用均線規則測過，更複雜的遞迴沒有比較好。

長線要等半年以上、中線要等一到三個月，不重疊的結果太少，這裡只記輸入、不試。
trials.jsonl 只加不改：open 一行、close 一行。用法：python3 pipeline/shadow/shadow.py [--apply 過關時開 issue] [--today 日期]"""
import datetime as dt, glob, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(REPO, 'pipeline'), os.path.join(REPO, 'pipeline', 'next')]
import calls_log, score as sc

DAYS, TRIALS, STATUS = (os.path.join(HERE, f) for f in ('days.jsonl', 'trials.jsonl', 'STATUS.md'))
OPEN_MAX, AGAIN = 3, 26   # 同一條線最多同時試幾條；同一條規則幾週內不重試
rl = lambda p: [json.loads(x) for x in open(p, encoding='utf-8') if x.strip()] if os.path.exists(p) else []
rj = lambda *p: json.load(open(os.path.join(REPO, *p), encoding='utf-8'))
ZH = dict(up='偏多', down='偏空', neu='中性')

# 可以提的修改，全部列在這裡（固定清單，提案不能寫程式）
GRID = [dict(t='st', f='trend', L=L) for L in (10, 20, 30, 50)] + [dict(t='st', f='vote', q=q) for q in (.1, .2, .3, .4)] + \
       [dict(t='st', f='chase', x=x) for x in (5, 8, 12)] + [dict(t='st', f='wait', k=k) for k in (2, 3, 5)] + \
       [dict(t='fd', f='kind', v=v) for v in ('combo', 'level', 'jump', 'extreme', 'cross', 'streak', 'none')] + [dict(t='fd', f='lean', v=v) for v in ('bear', 'bull', 'neutral')]
KIND = dict(combo='多個指標組合', level='關鍵價位', jump='七日急變', extreme='一年極端值', cross='狀態翻轉', streak='連續多日', none='沒有對應訊號')
LEAN = dict(bear='偏空', bull='偏多', neutral='中性')


def say(r):
    return dict(trend=lambda: '判讀和 %d 日均線方向相反時，改成中性' % r['L'], vote=lambda: '短線圖表的多空差不到 %d%% 時，改成中性' % round(r['q'] * 100),
                chase=lambda: '七天內已經往判讀的方向走了 %d%% 以上，改成中性' % r['x'], wait=lambda: '新方向連續出現 %d 期才改口' % r['k'],
                kind=lambda: '少寫「%s」這一類的發現' % KIND[r['v']], lean=lambda: '少寫%s的發現' % LEAN[r['v']])[r['f']]()


def variant(r, days, px):
    """照規則改過的短線判讀 {日期: 方向}；只用到當天為止的資料，缺資料的日子照原本的"""
    out, cur, new, cnt = {}, None, None, 0
    for e in days:
        d, s = e['d'], e['st']
        if s not in sc.SG: continue
        v = s
        if r['f'] == 'trend':
            w = [px.get(sc.add(d, -i)) for i in range(r['L'])]
            if all(w) and s != 'neu' and (px[d] > sum(w) / len(w)) != (s == 'up'): v = 'neu'
        elif r['f'] == 'vote':
            t = (e.get('v') or {}).get('s')
            if t and sum(t) and s != 'neu' and (t[0] - t[1]) / sum(t) * sc.SG[s] < r['q']: v = 'neu'
        elif r['f'] == 'chase':
            a = px.get(sc.add(d, -7))
            if a and s != 'neu' and (px[d] / a - 1) * 100 * sc.SG[s] >= r['x']: v = 'neu'
        elif r['f'] == 'wait':
            if cur is None: cur = s
            cnt = cnt + 1 if s == new else 1; new = s
            if s != cur and cnt >= r['k']: cur = s
            v = cur
        out[d] = v
    return out


def skip(r):
    return (lambda x: r['v'] in x['kinds']) if r['f'] == 'kind' else (lambda x: x['lean'] == r['v'])


def tally(m, HR):
    o = {h: [0, 0, 0] for h in 'sml'}
    for k, v in m.items():
        if k in HR and v in ('up', 'down', 'neu'): o[HR[k]][('up', 'down', 'neu').index(v)] += 1
    return o


def new_days(have, calls, leans, HR):
    """還沒記過的日子。日報第一版才算（讀者當時看到的）；圖表張數只留 14 天，沒有的那天就不寫"""
    first = {}
    for r in calls: first.setdefault(r['date'], r)
    for r in first.values():   # 12/09 寫成「短線轉中性」，當時的記帳漏認；和 calls_score.py 一樣用存下來的原文重新認
        if not (r.get('st') or r.get('lt')): q = calls_log.sides(r.get('stance_short'), r.get('stance_label')); r.update(st=q[0], lt=q[2])
    H = {**(leans.get('hist') or {}), **(leans.get('raw') or {})}   # 2026-12-28 看法改照機率給：試驗的張數照舊用規則函式原本的方向（raw），前後口徑才一樣
    got = {e['d'] for e in have}
    return [dict(d=d, c=r['close'], st=r.get('st'), mt=r.get('mt'), lt=r.get('lt'), **(dict(v=tally(H[d], HR)) if d in H else {})) for d, r in sorted(first.items()) if d not in got and d >= '2026-11-16' and r.get('close')]


def verdicts(docs):
    """每則有結論（成立／不成立）的發現：{d, ok, kinds, lean}；過期沒結論的不算"""
    F, S = {}, {}
    for n in docs:
        for x in n.get('findings') or []: F.setdefault(x['id'], dict(d=n['date'], kinds=sorted({str(s).split(':')[0] for s in x.get('signals') or []}) or ['none'], lean=x.get('lean')))
        for x in n.get('followups') or []:
            if x.get('status') in ('confirmed', 'refuted') and x['id'] in F: S.setdefault(x['id'], x['status'] == 'confirmed')
    return sorted((dict(F[i], ok=ok) for i, ok in S.items()), key=lambda r: r['d'])


def past(r, days, px, V):
    """過去的資料上，前半、後半各改善多少（短線：每天平均得分差；發現：留下的減別寫的成立比例）。資料不夠回 None。只用來挑，不算成績"""
    if r['t'] == 'st':
        A = variant(r, days, px); D = [(e['d'], sc.fwd(px, e['d'])) for e in days if e['d'] in A]; P = {e['d']: e['st'] for e in days}
        X = [(sc.SG[A[d]] - sc.SG[P[d]]) * x for d, x in D if x is not None]; h = len(X) // 2
        if h < 10 or sum(1 for x in X if x) < 4: return None
        return sum(X[:h]) / h, sum(X[h:]) / (len(X) - h)
    f = skip(r); h = len(V) // 2; o = []
    for part in (V[:h], V[h:]):
        k = [x['ok'] for x in part if not f(x)]; s = [x['ok'] for x in part if f(x)]
        if len(k) < 10 or len(s) < 5: return None
        o.append(sum(k) / len(k) - sum(s) / len(s))
    return tuple(o)


def propose(T, days, px, V, today):
    """這週登記哪一條：先輪到試得比較少的那條線；同一類以前沒過的往後排；前半後半都要變好，取兩半裡較小的那個最大的"""
    op = [t for t in T if t['ev'] == 'open']; cl = {t['id']: t for t in T if t['ev'] == 'close'}
    run = [t for t in op if t['id'] not in cl]; fails = {}
    for t in op:
        if t['id'] in cl: fails[t['rule']['f']] = fails.get(t['rule']['f'], 0) + dict(fail=1, void=0, **{'pass': -1})[cl[t['id']]['res']]
    busy = {json.dumps(t['rule'], sort_keys=True) for t in op if t not in run and sc.weeks(t['on'], today) < AGAIN}
    for tr in sorted(('st', 'fd'), key=lambda k: sum(t['rule']['t'] == k for t in op)):
        if sum(t['rule']['t'] == tr for t in run) >= OPEN_MAX: continue
        C = []
        for r in GRID:
            if r['t'] != tr or json.dumps(r, sort_keys=True) in busy or any(t['rule']['f'] == r['f'] and (tr == 'st' or t['rule']['v'] == r['v']) for t in run): continue
            g = past(r, days, px, V)
            if g and min(g) > 0: C.append((fails.get(r['f'], 0), -min(g), json.dumps(r, sort_keys=True), r, g))
        if C: return C and min(C)[3:]
    return None


def closed_now(T, days, px, V, today):
    cl = {t['id'] for t in T if t['ev'] == 'close'}; P = {e['d']: e['st'] for e in days if e['st'] in sc.SG}; out, live = [], []
    for t in [t for t in T if t['ev'] == 'open' and t['id'] not in cl]:
        r = t['rule']
        if t['scorer'] != sc.fingerprint(): out.append(dict(ev='close', id=t['id'], on=today, res='void', why='評分方式改過，重來')); continue
        n = sum(1 for x in T if x['ev'] == 'open' and x['rule']['t'] == r['t'] and sc.weeks(x['on'], today) < sc.CAP)   # 這半年同一條線一共試了幾條：試越多越容易碰巧過關
        o = sc.stance(P, variant(r, days, px), px, t['start'], today, n) if r['t'] == 'st' else sc.findings(V, skip(r), t['start'], today, n)
        if o['res']: out.append(dict(ev='close', id=t['id'], on=today, tried=n, **o))
        else: live.append((t, o))
    return out, live


def status(T, live, today, nd, nv):
    cl = {t['id']: t for t in T if t['ev'] == 'close'}; op = {t['id']: t for t in T if t['ev'] == 'open'}
    L = ['# 每日判斷的自我改進試跑', '', '最近一次：%s（資料到這一天）。只在背後記錄，不影響日報和網站；過關才會問要不要採用。' % today, '',
         '已記 %d 天的判讀、%d 則有結論的發現。' % (nd, nv), '', '## 進行中', '']
    for t, o in live:
        L.append('- **%s** %s（%s 起）：%s' % (t['id'], say(t['rule']), t['start'], '不重疊的結果 %d／%d，其中 %d／%d 次和日報不同' % (o['n'], sc.NEED, o['diff'], sc.DIFF) if t['rule']['t'] == 'st' else
                 '留下的 %d／%d 則成立，別寫的 %d／%d 則成立（要滿 %d 週、各 %d 和 %d 則）' % (*o['keep'], *o['skip'], sc.F_WEEKS, sc.F_KEEP, sc.F_SKIP)))
    if not live: L.append('- 沒有')
    L += ['', '## 結束的', '']; Z = dict(fail='沒過', void='作廢', **{'pass': '過關，等使用者決定'})
    L += ['- **%s** %s：%s（%s）' % (i, say(op[i]['rule']), Z[c['res']], c['on']) for i, c in cl.items()] or ['- 沒有']
    return '\n'.join(L) + '\n'


def ask(t, c):
    """過關：開一張 issue 問使用者（同一條只開一次）"""
    title = '自我改進試跑 %s 過關，要不要採用' % t['id']
    r = subprocess.run(['gh', 'issue', 'list', '--state', 'all', '--search', title + ' in:title', '--json', 'title'], capture_output=True, text=True)
    if r.returncode == 0 and any(x['title'] == title for x in json.loads(r.stdout or '[]')): return
    b = '規則：%s\n\n從 %s 試到 %s，數字：`%s`\n\n還沒有改任何東西。採用的話要改 `docs/CLAUDE_DAILY.md`，請在 session 裡決定。' % (say(t['rule']), t['start'], c['on'], json.dumps({k: v for k, v in c.items() if k not in ('ev', 'id', 'on')}, ensure_ascii=False))
    subprocess.run(['gh', 'issue', 'create', '--title', title, '--body', b], check=True)


def main(apply=False, today=None):
    from horizon import HR
    days = rl(DAYS); add = new_days(days, rl(os.path.join(REPO, 'data', 'calls.jsonl')), rj('data', 'leans.json'), HR)
    days = sorted(days + add, key=lambda e: e['d'])
    px = {r['date']: r['close'] for r in rj('data', 'history', 'index.json') if r.get('close')}; today = today or days[-1]['d']
    docs = {}
    for f in glob.glob(os.path.join(REPO, 'data', 'archive', '2026-*.json')) + glob.glob(os.path.join(REPO, 'data', 'archive', '202[7-9]-*.json')) + [os.path.join(REPO, 'data', 'notes.json')]:
        n = json.load(open(f, encoding='utf-8')); docs.setdefault(n['date'], n)
    V = verdicts([docs[d] for d in sorted(docs)]); T = rl(TRIALS); n0 = len(T)
    out, _ = closed_now(T, days, px, V, today); T += out
    wk = lambda d: dt.date.fromisoformat(d).isocalendar()[:2]
    p = None if any(t['ev'] == 'open' and wk(t['on']) == wk(today) for t in T) else propose(T, days, px, V, today)
    if p:
        r, g = p; T.append(dict(ev='open', id='T%02d' % (sum(t['ev'] == 'open' for t in T) + 1), on=today, start=sc.add(today, 1), rule=r, say=say(r), past=[round(x, 3) for x in g], scorer=sc.fingerprint()))
    elif not any(t['ev'] == 'open' and wk(t['on']) == wk(today) for t in T): print('這週沒有前半、後半都變好的修改，不登記')
    for path, rows in ((DAYS, add), (TRIALS, T[n0:])):
        with open(path, 'a', encoding='utf-8') as f: f.writelines(json.dumps(x, ensure_ascii=False) + '\n' for x in rows)
    _, live = closed_now(T, days, px, V, today); s = status(T, live, today, len(days), len(V)); open(STATUS, 'w', encoding='utf-8').write(s); print(s)
    for c in out:
        if c['res'] == 'pass' and apply: ask(next(t for t in T if t['ev'] == 'open' and t['id'] == c['id']), c)


if __name__ == '__main__':
    a = sys.argv[1:]; main('--apply' in a, a[a.index('--today') + 1] if '--today' in a else None)
