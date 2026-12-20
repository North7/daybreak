"""每天日報短片的資料（2026-12-17 起日報配影片）：讀網站 origin/main 的 data/x_post.json、latest.json、notes.json（同一期），加 Kraken 日 K。
用法：python daily_data.py <daybreak 倉庫> <輸出 data.json> [--rev origin/main]
輸出：date、edition、x_post 拆好的 headline／summary（短線、長線、轉折點）／details（今天的變化各段）、watch（三個轉折價位）、bar、k1（近 90 天日 K）、
leans（各頁偏多偏空張數）、notes 各模組的 lead／points，給寫稿和 scenes.json 用。數字照抄網站，不要自己重算。"""
# 2026-12-20 repo 瘦身：latest.json、data/next*.js、app/index.html 不在 main，放在 site-data 分支；讀之前先確認工作目錄裡有最新的（pipeline/sdata.py）
try:
    import importlib.util as _iu, os as _os
    _sp = _iu.spec_from_file_location('sdata', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'pipeline', 'sdata.py'))
    _sd = _iu.module_from_spec(_sp); _sp.loader.exec_module(_sd); _sd.ensure()
except Exception as _e: print('sdata:', _e, file=__import__('sys').stderr)
import json, subprocess, sys, urllib.request, datetime as D
REPO, OUT = sys.argv[1], sys.argv[2]
REV = sys.argv[sys.argv.index('--rev') + 1] if '--rev' in sys.argv else 'origin/main'
# 2026-12-20 repo 瘦身（#441）：latest.json 不在 main 了，在 site-data 分支。x_post.json、notes.json 照舊讀 main；latest.json 先讀 REV，沒有再讀 origin/site-data。
#   下面的 assert 會檢查三個檔是同一期：site-data 比 x_post 晚更新（或 --rev 指到舊的一期）就直接停，不會用到別期的資料
subprocess.run(['git', '-C', REPO, 'fetch', '-q', 'origin', 'main', 'site-data'], check=False)
def g(p):
    for rev in [REV] + (['origin/site-data'] if p == 'data/latest.json' else []):
        r = subprocess.run(['git', '-C', REPO, 'show', f'{rev}:{p}'], capture_output=True)
        if r.returncode == 0: return json.loads(r.stdout)
    sys.exit(f'讀不到 {p}（{REV} 和 origin/site-data 都沒有）')
xp, d, n = g('data/x_post.json'), g('data/latest.json'), g('data/notes.json')
assert xp['date'] == d['meta']['bar_date'] == n['date'], (xp['date'], d['meta']['bar_date'], n['date'])
zh = xp['zh'].split('\n')
head = zh[0].strip()
summ = [l.strip() for l in zh[1:] if l.strip() and not l.startswith('今天的變化') and l.split('：')[0] in ('短線偏空', '短線偏多', '短線中性', '長線偏多', '長線偏空', '長線中性', '轉折點') or l.startswith(('短線', '長線', '轉折點'))]
i = next((k for k, l in enumerate(zh) if l.startswith('今天的變化')), None)
det = [l.strip() for l in zh[i:] if l.strip() and 'http' not in l] if i is not None else []
since = int((D.datetime.fromisoformat(xp['date']) - D.timedelta(days=95)).replace(tzinfo=D.timezone.utc).timestamp())
r = json.load(urllib.request.urlopen(f'https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=1440&since={since}', timeout=60))
k1 = [[D.datetime.fromtimestamp(int(x[0]), D.timezone.utc).date().isoformat(), float(x[1]), float(x[2]), float(x[3]), float(x[4])] for x in list(r['result'].values())[0]]
k1 = [x for x in k1 if x[0] <= xp['date']]; assert k1[-1][0] == xp['date'], k1[-1]
bar = d['price']['bar']; assert abs(k1[-1][4] - bar['c']) / bar['c'] < 0.002, (k1[-1], bar['c'])   # 網站收盤用 Kraken
out = {'date': xp['date'], 'edition': xp['edition'], 'headline': head, 'summary': summ, 'details': det, 'x_post': xp['zh'],
       'stance': n.get('stance'), 'watch': n.get('watch'), 'bar': bar, 'k1': k1,
       'modules': {k: {'lead': v.get('lead'), 'points': v.get('points')} for k, v in (n.get('modules') or {}).items() if isinstance(v, dict) and k != 'exit'},   # 出場框架不進短片（只放資訊）
       'news': n.get('news'), 'calendar': n.get('calendar') or n.get('events')}
json.dump(out, open(OUT, 'w'), ensure_ascii=False, indent=1)
print(out['date'], 'No.%d' % out['edition'], bar['c'], bar['chg_pct']); print(head); [print(' ·', s) for s in summ]; print(len(det), 'detail paragraphs')
