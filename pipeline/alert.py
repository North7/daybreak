# -*- coding: utf-8 -*-
"""資料來源連續失敗就開一張 GitHub issue（2026-12-20 產品檢視）。

12/19–12/20 FRED 擋了兩天、每日流程照樣顯示成功，沒有人知道。這支在 daily.yml 建完資料之後跑：
  1 讀 data/latest.json 的 meta.errors，整理成「哪個來源」；
  2 和 pipeline/src_fail.json（每個來源從哪個收盤日開始壞、壞了幾個收盤日）比，同一天重跑不重複算；
  3 連續兩個收盤日以上都壞的來源，寫進一張標題固定的 issue（沒有就開、有就更新內文）；全部恢復就把那張關掉。

只印出要做什麼、實際開／改／關 issue 要加 --apply（daily.yml 會加，需要 GH_TOKEN 和 issues: write）。
錯誤訊息只留前 100 個字、網址的 ? 之後拿掉（有些 API 把金鑰放在網址上）。
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, 'src_fail.json')
TITLE = '資料來源連續失敗'
NEED = 2   # 連續幾個收盤日才通知


def name(e):
    """一條錯誤訊息 → 來源名。'x: 今天沒抓到，用上一版…' 是沿用的通知，算同一個來源 x。"""
    e = e.strip()
    m = re.match(r'^(?:sentiment |i19 |fred )?([A-Za-z0-9_.\-]+)', e)
    k = m.group(1).rstrip(':') if m else e[:20]
    if e.startswith('fred '): k = 'fred ' + k
    if e.startswith('http'): k = re.sub(r'^https?://([^/]+).*', r'\1', e.split(':', 2)[0] + ':' + e.split(':', 2)[1]) if '//' in e else k
    return k


def clean(e):
    return re.sub(r'\?[^\s：:]*', '?…', e).replace('\n', ' ')[:100]


def main(apply):
    L = json.load(open(os.path.join(HERE, '..', 'data', 'latest.json'), encoding='utf-8'))
    bar = L['meta']['bar_date']; errs = L['meta'].get('errors') or []
    try: S = json.load(open(STATE, encoding='utf-8'))
    except Exception: S = {}
    now = {}
    for e in errs:
        k = name(e)
        if '已沿用超過' in e or '今天沒抓到' in e: now.setdefault(k, clean(e))   # 沿用的通知不蓋掉原本的錯誤訊息
        else: now[k] = clean(e)
    out = {}
    for k, msg in now.items():
        o = S.get(k) or {'since': bar, 'days': 0, 'last': None}
        if o.get('last') != bar: o['days'] = o.get('days', 0) + 1
        o['last'] = bar; o['msg'] = msg; out[k] = o
    json.dump(out, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
    bad = {k: o for k, o in out.items() if o['days'] >= NEED}
    print('alert: %d 個來源今天有錯，其中 %d 個連續 %d 個收盤日以上' % (len(out), len(bad), NEED), sorted(bad))
    if not apply: return
    def gh(*a, **kw): return subprocess.run(['gh'] + list(a), capture_output=True, text=True, **kw)
    r = gh('issue', 'list', '--state', 'open', '--search', TITLE + ' in:title', '--json', 'number,title')
    try: num = next((i['number'] for i in json.loads(r.stdout or '[]') if i['title'].startswith(TITLE)), None)
    except Exception: num = None
    if not bad:
        if num: gh('issue', 'close', str(num), '--comment', '%s 收盤那次全部恢復，自動關閉。' % bar)
        return
    body = ('每日資料流程裡，下面這些來源已經連續 %d 個收盤日以上沒抓到（最新 %s）。網站上對應的卡會沿用舊讀數並標「資料停在哪天」，'
            '沿用超過 7 天就變成沒有資料。\n\n| 來源 | 從哪天開始 | 幾個收盤日 | 最近的錯誤 |\n|---|---|---|---|\n' % (NEED, bar)
            + '\n'.join('| `%s` | %s | %d | %s |' % (k, o['since'], o['days'], o['msg'].replace('|', '／')) for k, o in sorted(bad.items(), key=lambda x: -x[1]['days']))
            + '\n\n由 `pipeline/alert.py` 自動維護：每次流程更新這段內文，全部恢復會自動關閉。')
    if num: gh('issue', 'edit', str(num), '--body', body)
    else: gh('issue', 'create', '--title', '%s（%s 起）' % (TITLE, min(o['since'] for o in bad.values())), '--body', body)


if __name__ == '__main__':
    main('--apply' in sys.argv)
