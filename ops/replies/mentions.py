#!/usr/bin/env python3
"""找出別人回我們、我們還沒接的留言（2026-11-08 建立，給排程任務自動接話用）。

做法（都讀 api.fxtwitter.com，不需登入）：
1. /2/profile/aronlabX/statuses?with_replies=true：我們最近的原創和回覆（翻頁到 --since-hours 之前）。
2. 每一則 /2/conversation/<id>：底下別人的直接回覆；原創那串另外列留言者彼此之間的回覆（2026-12-07，排在最後，可插話）。
3. 已經接過的不列：我們有一則回覆的對象就是那則留言、或 data/replies.json 裡已經有那則留言的 id。
4. 引用：7 天內原創和置頂文的引用數比上一輪多的，列出引用頁網址（2026-12-07，fxtwitter 列不出引用清單，只能列數字；上一輪的數字存在 ~/.cache/daybreak-quotes.json）。
5. 算「第幾輪」：從我們那則往上追，同一串裡我們已經回過幾次（同串最多兩輪，見 README「X 演算法的限制」）。

2026-11-25 補：只看最近 30 小時的貼文，會漏掉舊原創和置頂文底下的留言（11/12 置頂介紹文 11/21–11/24 有 3 則留言沒接，
使用者在手機上看到才發現）。現在另外掃：最近 --orig-days 天的原創（不含回覆）＋ EVERGREEN 列的置頂、宣傳文，
這些貼文底下最近 --orig-reply-hours 小時的留言也列出來。換置頂時更新 EVERGREEN。

用法（在倉庫根目錄）：
  python3 ops/replies/mentions.py                 # 我們最近 30 小時的貼文底下、最近 12 小時的新留言；加上 7 天內原創＋置頂文底下最近 72 小時的
  python3 ops/replies/mentions.py --since-hours 48 --reply-hours 24 --json out.json
只讀不寫；寫回覆照 README「接續對話」。"""
import argparse, json, os, sys, time, urllib.parse, urllib.request

HANDLE = 'aronlabX'   # 2026-12-05 使用者把帳號從 @songpu717 改成 @aronlabX（舊網址 x.com/songpu717/status/… 靠 ID 照樣打得開）
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UA = {'User-Agent': 'daybreak-ops/1.0'}
_cache = {}
# 置頂、宣傳文：發很久了還會有人留言，固定每輪都掃（2026-11-25）
EVERGREEN = ['2120733066939482177']   # 11/12 One minute every morning to see where BTC stands（置頂）


def fetch(url, tries=3):
    for n in range(tries):
        try:
            time.sleep(0.35)
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25))
        except Exception:
            if n == tries - 1: raise
            time.sleep(2 + n * 2)


def _pinned_from(d):
    """時間線第 1 頁的 cursor.top 是 base64，裡面帶最上面那則（置頂）的 id。"""
    import base64, re
    c = ((d.get('cursor') or {}).get('top')) or ''
    try: b = base64.urlsafe_b64decode(c + '=' * (-len(c) % 4))
    except Exception: return set()
    return {x.decode() for x in re.findall(rb'\d{18,20}', b)}


def status(i):
    if i not in _cache:
        try: _cache[i] = fetch(f'https://api.fxtwitter.com/status/{i}').get('tweet') or {}
        except Exception: _cache[i] = {}
    return _cache[i]


def parent_of(t):
    r = t.get('replying_to') or {}
    return (r.get('status') if isinstance(r, dict) else None) or t.get('replying_to_status')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--since-hours', type=float, default=30, help='看我們多久以內發的貼文底下')
    ap.add_argument('--reply-hours', type=float, default=12, help='只列多久以內的新留言')
    ap.add_argument('--orig-days', type=float, default=7, help='另外掃多少天內的原創（不含回覆）')
    ap.add_argument('--orig-reply-hours', type=float, default=72, help='舊原創和置頂文底下，列多久以內的留言')
    ap.add_argument('--json', help='另外存成 JSON')
    a = ap.parse_args()
    now = time.time(); t0 = now - a.since_hours * 3600; r0 = now - a.reply_hours * 3600
    o0 = now - a.orig_days * 86400; ro = now - a.orig_reply_hours * 3600

    ours, cur = [], None
    # 2026-11-08：fxtwitter 每頁不是照時間排（第 2 頁還會有比第 1 頁最舊那則更新的），
    # 原本「這頁最舊的早於 t0 就停」會漏掉後面頁的貼文（漏了 BirdTechVision 那則接話）。
    # 改成整頁都早於 t0、連續兩頁才停，最多 12 頁，用 id 去重。
    old_pages = 0
    for _ in range(12):   # 翻頁
        q = 'with_replies=true' + (f'&cursor={urllib.parse.quote(cur)}' if cur else '')
        try:
            try: d = fetch(f'https://api.fxtwitter.com/2/profile/{HANDLE}/statuses?{q}')
            except Exception:      # 2026-12-31：兩種讀法常常只壞一種，第 1 頁換另一種再試（只有原創，回覆靠下面的 replies.json 補）
                if cur: raise
                d = fetch(f'https://api.fxtwitter.com/2/profile/{HANDLE}/statuses', tries=1); d['cursor'] = {}
        except Exception as e:     # 2026-12-06：第 2 頁起 404 會讓整支掛掉；翻不下去就停，後面靠 replies.json 補
            # 2026-12-13：profile 端點 12/11 起整個 404，第 1 頁就讀不到；不再整支掛掉，靠 replies.json 補我們的回覆，原創底下改看通知頁
            print(f'（我們的時間線讀不到：{e}；原創底下的留言請對照 https://x.com/notifications/mentions）', file=sys.stderr); break
            print(f'（翻頁停在第 {_ + 1} 頁：{e}）', file=sys.stderr); break
        res = [t for t in d.get('results') or [] if (t.get('author') or {}).get('screen_name', '').lower() == HANDLE.lower()]
        ours += res
        for t in res: _cache[t['id']] = t
        cur = ((d.get('cursor') or {}).get('bottom'))
        if not res or not cur: break
        old_pages = old_pages + 1 if max(t.get('created_timestamp') or 0 for t in res) < t0 else 0
        if old_pages >= 2: break
    # 2026-11-30：fxtwitter 的 with_replies 只回最新約 20 則、第 2 頁起常 404。一天回 300 則時，
    # 昨天傍晚以後我們發的回覆全看不到，底下 24 則留言沒接（使用者在通知頁發現）。
    # 補法：從 replies.json（今天＋git 裡前一天的版本）拿我們回過的對方貼文，打開那串，找我們自己那則回覆。
    have_ids = {t['id'] for t in ours}
    targets = set()
    def _ids_from(js):
        try: return {str(i.get('id')) for i in json.loads(js).get('items', []) if i.get('status') == 'send' and i.get('id')}
        except Exception: return set()
    try: targets |= _ids_from(open(os.path.join(ROOT, 'data', 'replies.json'), encoding='utf-8').read())
    except Exception: pass
    try:
        import subprocess
        day0 = time.strftime('%Y-%m-%d 00:00', time.localtime(now))
        rev = subprocess.run(['git', '-C', ROOT, 'rev-list', '-1', f'--before={day0}', 'HEAD', '--', 'data/replies.json'], capture_output=True, text=True).stdout.strip()
        if rev: targets |= _ids_from(subprocess.run(['git', '-C', ROOT, 'show', f'{rev}:data/replies.json'], capture_output=True, text=True).stdout)
    except Exception as e: print('讀前一天的 replies.json 失敗', e, file=sys.stderr)
    def _mine_under(tid):
        try: c = fetch(f'https://api.fxtwitter.com/2/conversation/{tid}')
        except Exception: return []
        return [r for r in c.get('replies') or [] if (r.get('author') or {}).get('screen_name', '').lower() == HANDLE.lower()]
    from concurrent.futures import ThreadPoolExecutor as _TPE
    with _TPE(6) as ex:
        for rs in ex.map(_mine_under, sorted(targets)):
            for r in rs:
                if r['id'] not in have_ids: ours.append(r); _cache[r['id']] = r; have_ids.add(r['id'])
    answered = {parent_of(t) for t in ours if parent_of(t)}   # 翻到的全部回覆都算（舊留言可能是更早接的）
    ours = list({t['id']: t for t in ours if (t.get('created_timestamp') or 0) >= t0}.values())
    for t in ours: t['_r0'] = r0
    # 舊原創（不含回覆）＋置頂文：留言窗口放寬到 --orig-reply-hours
    # 2026-11-28：原創一頁只回 20 則（約 2–3 天），第 2 頁常吃到 404，原本 3 次失敗就默默 break，
    # 11/25 CVDD 長文底下 11/26–11/27 三則留言（MceeyCare、yinghong1388、zhoujinyuanfafa）因此一直沒接，使用者在手機上發現。
    # 改成多試幾次（6 次、間隔拉長），真的讀不到就在輸出最後列出來，不再只印到 stderr。
    # 2026-12-01：fxtwitter 的時間線不回置頂那則，換置頂後新長文底下的留言整串漏掉（gaudy168，使用者發現）。
    # 置頂的 id 藏在第 1 頁 cursor.top（base64 裡第一則的 id），解出來當 EVERGREEN 一起掃。
    pinned = set()
    olds, cur, have, olds_fail = [], None, {t['id'] for t in ours}, None
    for page in range(6):
        q = 'count=50' + (f'&cursor={urllib.parse.quote(cur)}' if cur else '')
        try: d = fetch(f'https://api.fxtwitter.com/2/profile/{HANDLE}/statuses?{q}', tries=6)
        except Exception as e:
            olds_fail = f'原創列表第 {page + 1} 頁讀取失敗（{e}），已讀到 {time.strftime("%m/%d %H:%M", time.localtime(min(t.get("created_timestamp") or now for t in olds))) if olds else "無"} 為止'
            print('讀取原創失敗', e, file=sys.stderr); break
        res = [t for t in d.get('results') or [] if (t.get('author') or {}).get('screen_name', '').lower() == HANDLE.lower() and not parent_of(t)]
        olds += res
        if page == 0: pinned |= _pinned_from(d)
        cur = ((d.get('cursor') or {}).get('bottom'))
        if not res or not cur or max(t.get('created_timestamp') or 0 for t in res) < o0: break
    # 2026-12-13：fxtwitter 時間線 12/12 晚起時好時壞，讀不到就整批原創（含置頂長文）底下的留言都漏掉，
    # 10:30、11:30 兩輪長文底下 5 則留言等了 2–3 小時（使用者：「很久沒回覆了」）。
    # 讀得到時把 7 天內原創＋置頂的 id 存起來；讀不到時用上次存的，逐則用 status 端點補回來。
    oc = os.path.expanduser('~/.cache/daybreak-originals.json')
    if olds and not olds_fail:
        try:
            os.makedirs(os.path.dirname(oc), exist_ok=True)
            keep = [t['id'] for t in olds if (t.get('created_timestamp') or 0) >= o0]
            json.dump({'saved': now, 'ids': keep, 'pinned': sorted(pinned)}, open(oc, 'w'))
        except Exception as e: print('存原創清單失敗', e, file=sys.stderr)
    elif olds_fail:
        try:
            c = json.load(open(oc)); got = {t['id'] for t in olds}
            pinned |= set(c.get('pinned') or [])
            for i in c.get('ids') or []:
                if i in got: continue
                t = status(i)
                if t: olds.append(t)
            # 2026-12-31：這份存檔裡沒有的新原創，上面 with_replies 那頁讀得到的已經在 ours 裡；一起存回去，下一輪也讀不到時才不會漏
            new = [t['id'] for t in ours if not parent_of(t) and t['id'] not in (c.get('ids') or [])]
            if new: json.dump({**c, 'ids': new + (c.get('ids') or [])}, open(oc, 'w'))
            olds_fail += f'；已改用 {time.strftime("%m/%d %H:%M", time.localtime(c.get("saved") or now))} 存的原創清單（{len(c.get("ids") or [])} 則＋置頂），之後新發的原創還是要看通知頁'
        except Exception as e: print('讀存檔的原創清單失敗', e, file=sys.stderr)
    if pinned: print('置頂：', ', '.join(sorted(pinned)), file=sys.stderr)
    for i in list(dict.fromkeys(EVERGREEN + sorted(pinned))):
        t = status(i)
        if t: olds.append(t)
    for t in olds:
        if t['id'] in have: continue
        if t['id'] not in EVERGREEN and t['id'] not in pinned and (t.get('created_timestamp') or 0) < o0: continue
        _cache[t['id']] = t; t['_r0'] = ro; ours.append(t); have.add(t['id'])
    try:
        done = {str(i.get('id')) for i in json.load(open(os.path.join(ROOT, 'data', 'replies.json'), encoding='utf-8')).get('items', [])}
    except Exception:
        done = set()
    # 2026-12-03：過了午夜新一天開檔後，前一天按讚（status: skip）的感謝留言又被列回來；前一天的 id 也算處理過
    try:
        import subprocess
        day0 = json.load(open(os.path.join(ROOT, 'data', 'replies.json'), encoding='utf-8')).get('date', '')
        rev = subprocess.run(['git', '-C', ROOT, 'rev-list', '-1', f'--before={day0} 00:00', 'HEAD', '--', 'data/replies.json'], capture_output=True, text=True).stdout.strip()
        if rev: done |= {str(i.get('id')) for i in json.loads(subprocess.run(['git', '-C', ROOT, 'show', f'{rev}:data/replies.json'], capture_output=True, text=True).stdout).get('items', [])}
    except Exception as e: print('讀前一天的 replies.json 失敗', e, file=sys.stderr)

    out, gaps = [], []
    # 2026-11-29（Gemini 跑一輪 8 分鐘，大部分花在逐則打 conversation）：留言數是 0、發出超過 1 小時的貼文不打 conversation；
    # 剩下的用 4 條執行緒一起抓。1 小時內的照打，怕留言數還沒更新；漏的下一輪留言數變了就會抓到。
    # 2026-12-01 晚：fxtwitter 的留言數會停在 0 好幾個小時（mcf0310、fgchiu、thevernaldawn、PumpVaultBase、Xingge888668 ×3
    # 都是貼文顯示 0 則、實際有人留言，整串沒打開；使用者在通知頁發現）。留言數不可信，改成全部打開，執行緒加到 8 條。
    need = list(ours)
    def grab(p):
        try: return p['id'], fetch(f'https://api.fxtwitter.com/2/conversation/{p["id"]}'), None
        except Exception as e: return p['id'], None, e
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as ex: convs = {i: (c, e) for i, c, e in ex.map(grab, need)}
    for p in need:
        conv, err = convs[p['id']]
        if err is not None: print('讀取失敗', p['id'], err, file=sys.stderr); gaps.append((p, '讀取失敗')); continue
        # 2026-11-08：conversation 有時少回留言（hzql7878 回我們給 Murphy 那則，貼文顯示 1 則留言、conversation 回 0 則，
        # 翻 cursor 也是空的），這種只能在瀏覽器打開看。貼文顯示的留言數比讀到的多，就列出來。
        # 2026-12-02：X 收進「可能的垃圾訊息」的留言 conversation 也讀不到（推薦圖表那則 rex、CRUX），
        # 原本拿全部回覆數比，我們自己在底下的接話把數字補齊了，就沒列出來。只數別人直接回這則的。
        got = sum(1 for r in conv.get('replies') or [] if parent_of(r) == p['id']
                  and (r.get('author') or {}).get('screen_name', '').lower() != HANDLE.lower())
        if (p.get('replies') or 0) > got and (p.get('created_timestamp') or 0) >= r0 - 12 * 3600:
            gaps.append((p, f'顯示 {p.get("replies")} 則留言、讀到 {got} 則'))
        byid = {x['id']: x for x in conv.get('replies') or []}
        for r in conv.get('replies') or []:
            au = r.get('author') or {}
            if au.get('screen_name', '').lower() == HANDLE.lower(): continue
            side = None
            if parent_of(r) and parent_of(r) != p['id']:
                # 2026-12-07：X 12/05 起，我們自己開的串裡任何一層回覆都不會被標 spam（invited-core 的 root_author），
                # 原創底下留言者彼此之間的對話也可以插話（RULES 第 2 節）。上一則是我們的不在這裡列（那則會當成我們的回覆另外掃）。
                if parent_of(p): continue                                    # 只有原創（串是我們開的）才往下看
                up = byid.get(parent_of(r)) or status(parent_of(r))
                if not up or (up.get('author') or {}).get('screen_name', '').lower() in (HANDLE.lower(), 'songpu717'): continue   # 舊帳號名也算我們
                side = (up.get('author') or {}).get('screen_name')
            if (r.get('created_timestamp') or 0) < p.get('_r0', r0): continue
            if r['id'] in answered or r['id'] in done: continue
            # 舊貼文的留言：我們可能是很早以前接的、不在翻到的那幾頁，再看一次這則留言底下有沒有我們
            if p.get('_r0') == ro and any((x.get('author') or {}).get('screen_name', '').lower() == HANDLE.lower() and parent_of(x) == r['id']
                                          for x in conv.get('replies') or []): continue
            # 往上追：同一串我們已經回過幾次
            rounds, x, seen, top = 0, p, 0, p
            while x and seen < 8:
                top = x
                if (x.get('author') or {}).get('screen_name', '').lower() == HANDLE.lower(): rounds += 1
                pid = parent_of(x); x = status(pid) if pid else None; seen += 1
            # 2026-12-16：lbolbo123456 回「你这 ai 调一下」。串頭是他的長帖，最後一段寫「只看日線 EMA120、一年操作四五次、設提醒點 30 秒」，
            # 這裡以前只存上一則的前 200 字、畫面也沒印，接話的人沒看到，回了「一根 K 要等一整天，等的時候手最癢」。串頭原帖改成全文存、全文印。
            root = top if top is not p or not parent_of(p) else {}
            if root and (root.get('author') or {}).get('screen_name', '').lower() == HANDLE.lower(): root = {}   # 串是我們開的，「我們」那行就是
            par = status(parent_of(p)) if parent_of(p) else {}
            out.append({
                'id': r['id'], 'url': f'https://x.com/{au.get("screen_name")}/status/{r["id"]}',
                'author': au.get('screen_name'), 'name': au.get('name'), 'followers': au.get('followers'),
                'verified': bool((au.get('verification') or {}).get('verified')),
                'posted': r.get('created_at'), 'lang': r.get('lang'), 'text': r.get('text'),
                'likes': r.get('likes'), 'views': r.get('views'),
                'our_id': p['id'], 'our_text': p.get('text'), 'our_rounds': rounds,
                'above': {'author': (par.get('author') or {}).get('screen_name'), 'text': (par.get('text') or '')[:200]} if par else None,
                'root': {'author': (root.get('author') or {}).get('screen_name'), 'id': root.get('id'), 'text': root.get('text') or ''} if root else None,
                'is_original': not parent_of(p),
                'side': side,
            })
    out.sort(key=lambda o: (bool(o.get('side')), o.get('posted') or ''))
    if a.json:
        json.dump(out, open(a.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'我們最近 {a.since_hours:g} 小時的貼文（最近 {a.reply_hours:g} 小時的留言）＋{a.orig_days:g} 天內原創和置頂文（最近 {a.orig_reply_hours:g} 小時的留言），共 {len(ours)} 則貼文（有留言、要打開看的 {len(need)} 則），有 {len(out)} 則還沒接的留言\n')
    for i, o in enumerate(out, 1):
        tag = (f'原創串裡、在回 @{o["side"]}（插話，不急）' if o.get('side') else
               '原創底下' if o['is_original'] else f'我們已回 {o["our_rounds"]} 輪')
        print(f'#{i} @{o["author"]}（{o["followers"] or 0:,} 粉{"，藍勾" if o["verified"] else ""}）{o["posted"]}  {tag}  {o["url"]}')
        print('   他：' + (o['text'] or '').replace('\n', ' ')[:200])
        if o.get('root'):   # 串頭是別人的帖：全文印出來，接話要對得上他原帖寫的事（RULES 第 3 節第 1 點）
            print(f'   串頭 @{o["root"]["author"]}（全文，回之前讀完）：' + (o['root']['text'] or '').replace('\n', ' '))
        print('   我們：' + (o['our_text'] or '').replace('\n', ' ')[:120])
    # 2026-12-07：X 12/05 起，在「引用我們帖子的那則」底下回覆也不會被貼 spam 標籤（invited-core 的 quoted_user），
    # 那裡的留言要像我們原創底下一樣接（RULES 第 1 節）。fxtwitter 列不出引用清單（搜尋接口 503），
    # 只拿得到每則的引用數：7 天內原創和置頂文引用數比上一輪多的，列出引用頁網址，打開找到引用那則後照接話處理。
    qpath = os.path.expanduser('~/.cache/daybreak-quotes.json')
    try: qseen = json.load(open(qpath))
    except Exception: qseen = {}
    quoted = []
    for t in olds:
        n = t.get('quotes') or 0
        if n and (t['id'] in EVERGREEN or t['id'] in pinned or (t.get('created_timestamp') or 0) >= o0):
            quoted.append({'id': t['id'], 'quotes': n, 'new': n - int(qseen.get(t['id'], 0)),
                           'url': f'https://x.com/{HANDLE}/status/{t["id"]}/quotes', 'text': (t.get('text') or '')[:60]})
    quoted = list({q['id']: q for q in quoted}.values())
    if a.json:
        json.dump(quoted, open(a.json.rsplit('.', 1)[0] + '-quotes.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    fresh = [q for q in quoted if q['new'] > 0]
    if fresh:
        print(f'\n★ {len(fresh)} 則有新的引用（引用那則底下回覆不會被標 spam，照原創底下的接話處理；打開引用頁看）：')
        for q in fresh:
            print(f'   {q["url"]}  共 {q["quotes"]} 則、新 {q["new"]} 則  ' + q['text'].replace('\n', ' '))
    if not os.environ.get('MENTIONS_NO_SAVE'):
        try:
            qseen.update({q['id']: q['quotes'] for q in quoted})
            os.makedirs(os.path.dirname(qpath), exist_ok=True); json.dump(qseen, open(qpath, 'w'))
        except Exception as e: print('存引用數失敗', e, file=sys.stderr)
    if olds_fail:
        print(f'\n⚠ {olds_fail}：{a.orig_days:g} 天內更早的原創底下沒掃到，請重跑一次，或在瀏覽器打開 https://x.com/notifications/mentions 補看')
    if gaps:
        print(f'\n⚠ 這 {len(gaps)} 則 fxtwitter 可能漏了留言，請在瀏覽器打開看底下有沒有還沒接的（或看 https://x.com/notifications/mentions）：')
        for p, why in gaps:
            print(f'   https://x.com/{HANDLE}/status/{p["id"]}  {why}  ' + (p.get('text') or '').replace('\n', ' ')[:60])


if __name__ == '__main__':
    main()
