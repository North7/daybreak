#!/usr/bin/env python3
"""判讀記帳檔 data/calls.jsonl（2026-12-07 使用者同意改版提案「照建議開工」：先開始記帳，成績單頁等條件滿足再上）。

每次日報發布（notes.json 有新內容）就加一行，只增不改：同一天重寫加一行、rev 加 1，舊的不覆蓋。
公開成績時用每天 rev=1 那一行（讀者當時看到的版本）；結果（7／30／90／365 天後的價格）不存在這裡，建頁時用 data/history 的收盤算。

欄位：
- date 收盤日、edition 期數、rev 同一天第幾版、written_utc、commit（回補的才有）、close 那天收盤
- st／lt：短線／長線偏向 up／down／neu；只在立場寫成「短X長Y」（11/16 起）時填，之前的階段標籤（「牛市第 N 天，不動」）填 null，原文留在 stance_short
- mt：中線（一到三個月）偏向，2026-12-26 那一期起才有（產品檢視：中線 54 張圖最一面倒，頭版卻沒有結論）；之前的行沒有這一欄，不回填
- st_why／mt_why／lt_why：摘要裡「短線偏X：」「中線偏X：」「長線偏X：」那一句
- headline、stance_label、stance_short、tone
- watch：每條 {label, value, dir}；dir＝up 代表收盤站上它算偏多、down 代表跌破它算偏空（照發布時在收盤的上方或下方判定）；
  watch_kind＝turning（12/06 起，當天的轉折價位）或 exit（之前放的是出場價位，不算判讀）
- leans：發布那天卡片偏向的票數 {up, down, neu, n}（leans.json 日期對得上才填）
- h：評分期限 {st: 7, lt: [30, 90, 365]}
用法：python3 pipeline/calls_log.py            # share.yml 每次跑：內容和這一天最後一行不同才加
      python3 pipeline/calls_log.py --backfill  # 一次性：從 git 歷史回補 10/06 起每個版本（會覆寫整個檔）"""
import json, os, re, sys, subprocess, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
OUT = P('data', 'calls.jsonl')
DIR = {'多': 'up', '空': 'down', '中': 'neu'}


def closes():
    try: return {r['date']: r['close'] for r in json.load(open(P('data', 'history', 'index.json'))) if r.get('close')}
    except Exception: return {}


def side(s, which):
    m = re.search(which + r'偏?([多空中])', s or ''); return DIR[m.group(1)] if m else None


def sides(short, label='', summ=''):
    """回傳 (短線, 中線, 長線)。2026-12-12 Codex 檢視：12/09 的立場寫成「短線轉中性」（不是「短中長多」），舊的只認「短X長Y」，短線長線都記成空白、中性日漏掉。
    先認「短X長Y」（中線另外找）；認不到就各自找「短線／中線／長線（轉）偏多／偏空／中性」，依序看 stance.short、stance.label、摘要的標籤。
    2026-12-26 起 stance.label 固定寫「短線X・中線Y・長線Z」，三個都從那裡認得到"""
    def one(k):
        for t in (short, label, summ):
            q = re.search(k + r'(?:仍|還是|轉為|轉)?(?:偏([多空])|(中性))', t or '')
            if q: return DIR[q.group(1)] if q.group(1) else 'neu'
        return None
    m = re.fullmatch(r'短([多空中])長([多空中])', (short or '').strip())
    if m: return DIR[m.group(1)], one('中線'), DIR[m.group(2)]
    return one('短線'), one('中線'), one('長線')


def row(n, close, leans=None, commit=None, ts=None):
    st = n.get('stance') or {}; sh = st.get('short') or ''; summ = n.get('summary') or ''
    sst, smt, slt = sides(sh, st.get('label'), summ)
    why = lambda k: (re.search(k + r'(?:偏[多空中]性?|中性)[：:]\s*(.+?)\s*(?=(?:短線|中線|長線)(?:偏[多空中]性?|中性)[：:]|轉折點[：:]|\n|$)', summ) or [None, None])[1]   # 摘要三句常接在同一行，切到下一個標籤為止；12/12 也認「短線中性：」
    kind = 'turning' if n['date'] >= '2026-12-06' else 'exit'
    W = [dict(label=w.get('label'), value=w.get('value'), dir=(None if not close or not isinstance(w.get('value'), (int, float)) else 'up' if w['value'] > close else 'down')) for w in n.get('watch') or []]
    lz = None
    if leans and leans.get('date') == n['date']:
        t = leans.get('today') or {}; v = [x if isinstance(x, str) else (x or {}).get('l') for x in t.values()]
        lz = dict(up=v.count('up'), down=v.count('down'), neu=v.count('neu'), n=len(v))
    return dict(date=n['date'], edition=n.get('edition'), rev=None, written_utc=ts or n.get('written_utc'), commit=commit, close=close,
                st=sst, lt=slt, st_why=why('短線'), lt_why=why('長線'), **(dict(mt=smt, mt_why=why('中線')) if smt else {}),   # 沒寫中線的舊版不多這兩欄，key 也就不變
                headline=n.get('headline'), stance_label=st.get('label'), stance_short=sh or None, tone=st.get('tone'),
                watch_kind=kind, watch=W, leans=lz, h=dict(st=7, lt=[30, 90, 365]))


def key(r):   # 判斷「內容有沒有變」：只看讀者看得到的判讀內容
    return hashlib.sha1(json.dumps([r[k] for k in ('headline', 'stance_label', 'stance_short', 'st_why', 'lt_why', 'watch')] + ([r['mt_why']] if r.get('mt') else []), ensure_ascii=False).encode()).hexdigest()[:12]


def load():
    if not os.path.exists(OUT): return []
    return [json.loads(l) for l in open(OUT, encoding='utf-8') if l.strip()]


def append():
    n = json.load(open(P('data', 'notes.json'), encoding='utf-8'))
    L = json.load(open(P('data', 'latest.json'), encoding='utf-8'))
    close = L['price']['bar']['c'] if (L.get('meta') or {}).get('bar_date') == n['date'] else closes().get(n['date'])
    try: le = json.load(open(P('data', 'leans.json')))
    except Exception: le = None
    r = row(n, close, le); r['key'] = key(r)
    old = [x for x in load() if x['date'] == n['date']]
    if old and old[-1].get('key') == r['key']: print('calls: 內容沒變，不加'); return
    r['rev'] = len(old) + 1
    with open(OUT, 'a', encoding='utf-8') as f: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('calls: 加一行', r['date'], 'rev', r['rev'])


def backfill():
    git = lambda *a: subprocess.run(['git', '-C', ROOT] + list(a), capture_output=True, text=True).stdout
    revs = git('log', '--reverse', '--format=%H %cI', '--', 'data/notes.json').split('\n')
    C = closes(); out = []; last = {}
    for ln in revs:
        if not ln.strip(): continue
        h, ts = ln.split(' ', 1)
        try: n = json.loads(git('show', h + ':data/notes.json'))
        except Exception: continue
        if not n.get('date'): continue
        try: le = json.loads(git('show', h + ':data/leans.json'))
        except Exception: le = None
        r = row(n, C.get(n['date']), le, commit=h[:8], ts=n.get('written_utc') or ts); r['key'] = key(r)
        if last.get(n['date']) == r['key']: continue
        last[n['date']] = r['key']; r['rev'] = sum(1 for x in out if x['date'] == n['date']) + 1; out.append(r)
    import glob   # git 歷史從 10/08 開始；更早的期數只有 data/archive 的最後一版
    for f in sorted(glob.glob(P('data', 'archive', '2026-??-??.json'))):
        n = json.load(open(f, encoding='utf-8'))
        if n.get('date') and n['date'] not in last:
            r = row(n, C.get(n['date'])); r['key'] = key(r); r['rev'] = 1; r['src'] = 'archive'; out.append(r); last[n['date']] = r['key']
    out.sort(key=lambda r: (r['date'], r['rev']))
    with open(OUT, 'w', encoding='utf-8') as f:
        for r in out: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('calls: 回補', len(out), '行，', len({r['date'] for r in out}), '天')


if __name__ == '__main__':
    backfill() if '--backfill' in sys.argv else append()
