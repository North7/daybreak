#!/usr/bin/env python3
"""自己找新帳號（2026-12-05 建立，Grok 額度用完時頂替 Grok 表一）。

做法：讀固定名單（watchlist.json）最近的貼文，打開留言區，收集在裡面講話的中文帳號；
留下還沒關注我們、不在固定名單、以前沒回過的，再讀他們自己最近的原創貼文，挑出新鮮的 BTC 數據帖，
用 scan.py 同一套 12 分制排序。在固定名單留言區講話的人，本來就是會看、會回比特幣數據的真人，回關機率比關鍵字搜出來的高。

用法（在倉庫根目錄）：
  python3 ops/replies/discover.py                       種子取名單最近 12 小時、候選帖 6 小時內
  python3 ops/replies/discover.py --seed-hours 24 --hours 8
  python3 ops/replies/discover.py --min 1000 --max 30000    只要 1,000–3 萬粉（RULES.md 第 1 節「新帳號」）
  python3 ops/replies/discover.py --out <檔名.csv>         另存 CSV（fetch.py 可以直接讀）
  python3 ops/replies/discover.py --seed-from replies      種子改用今天 replies.json 裡我們主動回過的帖子（Grok、搜尋、大帳號…）的留言區
  python3 ops/replies/discover.py --seed-from all          名單＋回過的帖子兩種種子一起
  python3 ops/replies/discover.py --likers <檔>            不用種子，直接讀按讚我們帖子的人（檔裡一行一個帳號，或 JSON 陣列）

2026-12-18 加 --seed-from、--likers：名單留言區的人幾乎都回過了（12/14 起一天只剩 1–3 個新人），
新帳號一天從 152 個掉到 107 個；使用者要補新來源。按讚名單只有作者看得到，要用內建瀏覽器（已登入）打開
https://x.com/aronlabX/status/<ID>/likes 跑 LIKES_JS（`--likes-js` 印出來）收帳號。

「有沒有關注我們」讀 log.py 存的粉絲快取（~/.cache/daybreak-ops/followers-<帳號>.json），太舊會提醒先跑 log.py update。
讀自 api.fxtwitter.com（第三方、公開、不需登入），一輪約 2–4 分鐘。"""
import argparse, csv, glob, json, os, re, sys, time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fxtl                        # noqa: E402  個人頁時間線（和 scan.py 共用存檔）
import scan                        # noqa: E402  同一套 BTC／廣告／主題／打分
from scan import fetch, topics, BTC, SPAM, opsprivate, ROOT   # noqa: E402

HANDLE = 'aronlabX'
ZH = re.compile(r'[一-鿿]')


def zh(s):
    lang = s.get('lang') or ''
    return lang.startswith('zh') or (lang in ('ja', 'und', 'qme', 'qht', 'art') and bool(ZH.search(s.get('text') or '')))


def known_handles():
    """以前回過的帳號（成效紀錄＋今天的 replies.json），小寫。"""
    hs = set()
    for f in glob.glob(os.path.join(opsprivate.path('log'), '20*.json')):
        hs |= {(p.get('to') or '').lower() for p in json.load(open(f, encoding='utf-8')).get('posts', [])}
    try:
        hs |= {(it.get('author') or '').lower() for it in json.load(open(os.path.join(ROOT, 'data', 'replies.json'), encoding='utf-8'))['items']}
    except Exception:
        pass
    hs.discard('')
    return hs


def followers():
    p = os.path.expanduser(f'~/.cache/daybreak-ops/followers-{HANDLE}.json')
    try:
        d = json.load(open(p, encoding='utf-8'))
    except Exception:
        return set(), None
    return set(map(str, d.get('ids') or [])), d.get('at')


# 在 https://x.com/aronlabX/status/<ID>/likes 跑：往下捲、收按讚的人的帳號（只有作者看得到這頁）
LIKES_JS = r"""(async()=>{const seen=new Set();for(let i=0;i<10;i++){document.querySelectorAll('[data-testid="UserCell"] a[href^="/"]').forEach(a=>{const h=a.getAttribute('href').split('/')[1];if(h&&!/^(i|home|explore|notifications|messages|search)$/.test(h))seen.add(h)});window.scrollBy(0,1500);await new Promise(r=>setTimeout(r,900))}return [...seen]})()"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed-hours', type=float, default=12, help='名單貼文取多久內的當種子')
    ap.add_argument('--hours', type=float, default=6, help='候選帳號的貼文要多新')
    ap.add_argument('--min', type=int, default=1000, help='候選帳號最少粉絲')
    ap.add_argument('--max', type=int, default=300_000, help='候選帳號最多粉絲')
    ap.add_argument('--seeds', type=int, default=40, help='最多打開幾則名單貼文的留言區')
    ap.add_argument('--people', type=int, default=80, help='最多讀幾個候選帳號')
    ap.add_argument('--top', type=int, default=20)
    ap.add_argument('--all', action='store_true', help='低於 7 分的也列')
    ap.add_argument('--out')
    ap.add_argument('--seed-from', choices=('watchlist', 'replies', 'all'), default='watchlist',
                    help='種子：固定名單的貼文／今天主動回過的帖子／兩種都要')
    ap.add_argument('--likers', help='按讚我們的人（一行一個帳號或 JSON 陣列），給了就不讀種子')
    ap.add_argument('--likes-js', action='store_true', help='印出在 /likes 頁收帳號的 JavaScript')
    ap.add_argument('--wait', type=float, default=16, help='候選帳號的個人頁讀不到時，最多等幾分鐘到下一個好讀的時段')
    o = ap.parse_args()
    if o.likes_js:
        print(LIKES_JS); return

    W = json.load(open(opsprivate.path('replies', 'watchlist.json'), encoding='utf-8'))['accounts']
    wl = {a['handle'].lower() for a in W}
    fol, fol_at = followers()
    known, skip, now = known_handles(), scan.done_ids(), time.time()
    if fol_at:
        age = (now - datetime.strptime(fol_at, '%Y-%m-%dT%H:%MZ').replace(tzinfo=timezone.utc).timestamp()) / 3600
        if age > 36: print(f'⚠ 粉絲快取是 {age:.0f} 小時前的，先跑 python3 ops/log/log.py update 比較準')
    else:
        print('⚠ 找不到粉絲快取，分不出誰已經關注我們；先跑 python3 ops/log/log.py update')

    # 1. 種子：名單最近有人留言的貼文，中文帳號優先、留言多的優先
    seeds = []
    use = W if o.seed_from in ('watchlist', 'all') and not o.likers else []
    TL, miss_w = fxtl.get([a['handle'] for a in use])
    for acc in use:
        d = TL.get(acc['handle'].lower())
        if not d: continue
        for s in d['results']:
            a = s.get('author') or {}
            if a.get('screen_name', '').lower() != acc['handle'].lower() or s.get('replying_to'): continue
            if (now - (s.get('created_timestamp') or 0)) / 3600 > o.seed_hours or (s.get('replies') or 0) < 2: continue
            seeds.append((acc.get('lang') == 'zh' or zh(s), s.get('replies') or 0, s))
    seeds.sort(key=lambda x: (not x[0], -x[1]))
    seeds = [s for _, _, s in seeds[:o.seeds]]
    if o.seed_from in ('replies', 'all') and not o.likers:
        # 今天主動回過的帖子（不含接話）：Grok、搜尋、大帳號、固定名單都算，越新的越先
        try:
            items = json.load(open(os.path.join(ROOT, 'data', 'replies.json'), encoding='utf-8'))['items']
        except Exception:
            items = []
        have = {s['id'] for s in seeds}
        mine = []
        for it in items:
            if it.get('kind') == 'followup' or it.get('status') == 'skip' or not it.get('id') or it['id'] in have: continue
            try:
                t = datetime.strptime(it.get('posted') or '', '%a %b %d %H:%M:%S %z %Y').timestamp()
            except Exception:
                t = 0
            if t and (now - t) / 3600 > max(o.seed_hours, 24): continue
            mine.append((t, it)); have.add(it['id'])
        mine.sort(key=lambda x: -x[0])
        seeds += [{'id': it['id'], 'author': {'screen_name': it.get('author') or '?'}} for _, it in mine[:o.seeds]]

    # 2. 留言區裡的人
    people = {}
    for s in seeds:
        try:
            c = fetch(f'https://api.fxtwitter.com/2/conversation/{s["id"]}')
        except Exception:
            continue
        time.sleep(0.3)
        for r in c.get('replies') or []:
            a = r.get('author') or {}
            h = (a.get('screen_name') or '').lower()
            f = a.get('followers') or 0
            if not h or h == HANDLE.lower() or h in wl or h in known or str(a.get('id')) in fol: continue
            if (a.get('verification') or {}).get('verified') is False: continue   # 2026-12-28 使用者：非藍勾不主動回（RULES 第 2 節）；讀不到不算
            if not (o.min <= f <= o.max) or not zh(r) or SPAM.search(r.get('text') or '') : continue
            p = people.setdefault(h, {'a': a, 'under': set(), 'n': 0})
            p['under'].add(s['author']['screen_name']); p['n'] += 1
    if o.likers:
        raw = open(o.likers, encoding='utf-8').read()
        try:
            hs = json.loads(raw)
        except Exception:
            hs = raw.split()
        for h in hs:
            h = str(h).strip().lstrip('@').strip('/').split('/')[0]
            if not h or h.lower() in (HANDLE.lower(),) or h.lower() in wl or h.lower() in known: continue
            p = people.setdefault(h.lower(), {'a': {'screen_name': h}, 'under': set(), 'n': 0, 'lazy': True})
            p['under'].add('按讚我們'); p['n'] += 1
    order = sorted(people.values(), key=lambda p: (-len(p['under']), -p['n'], -(p['a'].get('followers') or 0)))[:o.people]

    # 3. 他們自己最近的原創貼文
    rows, quiet = [], 0
    TP, miss_p = fxtl.get([p['a']['screen_name'] for p in order], wait=o.wait)
    now = time.time()
    for p in order:
        h = p['a']['screen_name']
        d = TP.get(h.lower())
        if not d: continue
        own = [s for s in d.get('results') or [] if (s.get('author') or {}).get('screen_name', '').lower() == h.lower() and not s.get('replying_to')]
        if p.get('lazy'):                                       # 按讚名單只有帳號名，粉絲數、有沒有關注我們到這裡才知道
            a = next((s.get('author') for s in d.get('results') or [] if (s.get('author') or {}).get('screen_name', '').lower() == h.lower()), None)
            if not a or not (o.min <= (a.get('followers') or 0) <= o.max) or str(a.get('id')) in fol:
                continue
        views = sorted(s.get('views') or 0 for s in own)
        med = views[len(views) // 2] if views else 0
        hit = False
        for s in own:
            hrs = (now - (s.get('created_timestamp') or 0)) / 3600
            if hrs > o.hours or s['id'] in skip: continue
            text, q = s.get('text') or '', (s.get('quote') or {}).get('text') or ''
            why = []
            if not zh(s): why.append('不是中文')
            if SPAM.search(text): why.append('像廣告或導流')
            if ((s.get('author') or {}).get('verification') or {}).get('verified') is False: why.append('非藍勾')
            tps = topics(text + ' ' + q)
            if not BTC.search(text + ' ' + q): why.append('沒講比特幣')
            elif not tps: why.append('沒有對得上的主題')
            if med < 50: why.append('平常瀏覽不到 50')
            sc, parts = scan.score({'type': 'blogger'}, s, hrs, tps)
            rows.append({'score': sc, 'parts': parts, 'why': why, 's': s, 'hrs': hrs, 'tps': tps, 'med': med,
                         'under': p['under'], 'chart': next((c for _, c in tps if c), None)})
            hit = True
        quiet += not hit

    ok = [r for r in rows if not r['why'] and (r['score'] >= 7 or o.all)]
    ok.sort(key=lambda r: (-r['score'], r['hrs']))
    per, kept = {}, []
    for r in ok:                                                # 同一個帳號只列 1 則：目的是拉回關，一人一則就夠
        h = r['s']['author']['screen_name'].lower()
        if not per.get(h):
            kept.append(r); per[h] = 1
    ok = kept[:o.top]
    src = '按讚名單' if o.likers else {'watchlist': '名單', 'replies': '回過的帖子', 'all': '名單＋回過的帖子'}[o.seed_from]
    print(f'種子：{src} {len(seeds)} 則貼文的留言區 → {len(people)} 個沒關注我們、沒回過的中文帳號（{o.min:,}–{o.max:,} 粉）'
          f'→ 讀到 {len(TP)}／{len(order)} 個，{quiet} 個最近 {o.hours:g} 小時沒發原創；列出 {len(ok)} 則')
    nr = [len([m for m in x if '存的' not in m]) for x in (miss_w, miss_p)]
    if any(nr): print(f'⚠ 個人頁讀不到：種子帳號 {nr[0]} 個、候選帳號 {nr[1]} 個，候選有漏')
    print('\n| # | 帳號（粉絲） | 藍勾 | 幾小時前 | 平常瀏覽 | 在誰底下留言 | 主題 → 配圖 | 讚／回覆／瀏覽 | 分數 | 開頭 | 連結 |')
    print('|---|---|---|---|---|---|---|---|---|---|---|')
    for n, r in enumerate(ok, 1):
        s, a = r['s'], r['s']['author']
        print(f'| {n} | @{a.get("screen_name")}（{a.get("followers"):,}） | {"是" if (a.get("verification") or {}).get("verified") else "否"} '
              f'| {r["hrs"]:.1f} | {r["med"]} | {"、".join(sorted(r["under"]))} | {"、".join(k for k, _ in r["tps"]) or "-"} → {r["chart"] or "-"} '
              f'| {s.get("likes")}／{s.get("replies")}／{s.get("views")} | {r["score"]} '
              f'| {(s.get("text") or "")[:50].replace(chr(10), " ").replace("|", "／")} | {s.get("url")} |')
    reasons = {}
    for r in rows:
        for w in r['why']: reasons[w] = reasons.get(w, 0) + 1
    if reasons: print('\n排除：' + '、'.join(f'{w} {n} 則' for w, n in sorted(reasons.items(), key=lambda x: -x[1])))
    print('\n這只是初篩：寫之前用 fetch.py 讀原文，照 RULES.md 第 3 節第 1 點先判斷他在問、吐槽、講觀點還是分析數據。')
    if o.out:
        with open(o.out, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['#', '連結', '帳號', '粉絲', '藍勾', '發文時間（UTC）', '語言', '主題', '建議配圖', '讚', '回覆', '瀏覽', '分數', '在誰底下留言', '原文開頭'])
            for n, r in enumerate(ok, 1):
                s, a = r['s'], r['s']['author']
                w.writerow([n, s.get('url'), a.get('screen_name'), a.get('followers'), '是' if (a.get('verification') or {}).get('verified') else '否',
                            datetime.fromtimestamp(s.get('created_timestamp') or 0, timezone.utc).strftime('%Y-%m-%d %H:%M'), 'zh',
                            '、'.join(k for k, _ in r['tps']), r['chart'] or '', s.get('likes'), s.get('replies'), s.get('views'),
                            r['score'], '、'.join(sorted(r['under'])), (s.get('text') or '')[:120]])
        print(f'\n另存 {o.out}')


if __name__ == '__main__':
    main()
