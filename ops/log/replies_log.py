"""把那天實際發出的回覆加進成效紀錄（2026-12-11 起；12/18 從 ~/.cache 搬進倉庫，排進自動任務每天最後一輪）。

用法（在倉庫根目錄）：python3 ops/log/replies_log.py [日期] [commit]
  日期預設今天（台北）；commit 不給就往回找 data/replies.json 的 date 等於那天的最新一版。
做的事：sync 原創 → 逐則 replies.json（status send、不是引用）打開對話找我們的回覆 → 新的加進紀錄 → comments。
同一天跑第二次只加還沒記過的（隔天再跑可以補到前一晚才發的回覆）。找不到的多半是被 X 收起來、訪客看不到。
fxtwitter 偶爾回 404／500／429，會等一下重試最多 6 次。帳號 12/05 改名 aronlabX，兩個名字都認。
"""
import json, subprocess, sys, os, urllib.parse
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT); sys.path.insert(0, os.path.join(ROOT, 'ops/log'))
import log, time
_f = log.fetch
def _retry(url, _f=_f):
    for k in range(6):
        try: return _f(url)
        except Exception as e:
            if k == 5 or '404' not in str(e) and '500' not in str(e) and '429' not in str(e) and 'timed out' not in str(e): raise
            time.sleep(10 + 10 * k)
log.fetch = _retry
ME = ('songpu717', 'aronlabx')
date = sys.argv[1] if len(sys.argv) > 1 else log.today()
commit = sys.argv[2] if len(sys.argv) > 2 else None
def rj(c): return json.loads(subprocess.check_output(['git', 'show', f'{c}:data/replies.json']))
if not commit:
    for c in subprocess.check_output(['git', 'log', '-300', '--format=%H', '--', 'data/replies.json'], text=True).split():
        if rj(c).get('date') == date: commit = c; break
    if not commit: sys.exit(f'找不到 date={date} 的 data/replies.json（最近 300 版）')
R = rj(commit)
assert R['date'] == date, R['date']
items = [i for i in R['items'] if i.get('status') == 'send' and i.get('mode') != 'quote']
byid = {i['id']: i for i in R['items']}
def ref(to_id):
    it = byid.get(to_id)
    if not it: return {}
    img = it.get('image')
    return {'ref': it.get('n'), 'angle': it.get('angle'), 'style': it.get('style'),
            'chart': img.get('chart') if isinstance(img, dict) else None, 'to_followers': it.get('followers')}
log.replies_ref = ref
if not os.environ.get('NOSYNC'): log.sync(date)
def find(it):
    cur = None
    for _ in range(4):
        try: d = log.fx2(f"conversation/{it['id']}" + (f'?cursor={urllib.parse.quote(cur)}' if cur else ''))
        except Exception: return it, None
        for r in d.get('replies') or []:
            if (r.get('author') or {}).get('screen_name', '').lower() in ME: return it, r['id']
        cur = (d.get('cursor') or {}).get('bottom')
        if not cur or not d.get('replies'): break
    return it, None
with ThreadPoolExecutor(8) as ex: res = list(ex.map(find, items))
D = log.load(date); have = {p['id'] for p in D['posts']}
todo = [(mine, 'followup' if it.get('kind') == 'followup' else 'reply') for it, mine in res if mine and mine not in have]
miss = [{'n': it.get('n'), 'to': it.get('handle') or it.get('author'), 'id': it['id']} for it, mine in res if not mine]
def ent(a):
    try: return log.entry(*a)
    except Exception as e: print('entry fail', a, e); return None
with ThreadPoolExecutor(8) as ex: ents = [e for e in ex.map(ent, todo) if e]
D['posts'] += ents
D.setdefault('notes', []).append(f'{log.now()} 從 replies.json（{commit}，{len(items)} 則 send）找回覆：找到 {len(ents)} 則新加，{len(miss)} 則找不到')
D['replies_missing'] = miss; D['metrics_at'] = log.now()
log.save(D)
log.comments(date)
print('DONE', date, 'items', len(items), 'added', len(ents), 'missing', len(miss))
