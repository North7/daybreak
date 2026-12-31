#!/usr/bin/env python3
"""抽查我們最近的回覆，非粉絲還看不看得到（2026-12-03 建立）。

為什麼：X 開源演算法（xai-org/x-algorithm，12/03 版）會給回覆打 AI 腔（llm_slop）、太快回覆（fast_reply_spam）
這類標籤。被標的回覆 30 天內不給非粉絲看；整個帳號被判 AI 腔的話，7 天內所有帖子都不推給非粉絲。
接話不會被查，主動回大帳號、Grok 名單、固定名單的才會。接話的判斷 12/15 版放寬成往上查 8 層加根帖，見 invited_how()。

做法：fxtwitter 用沒登入的訪客身分讀，看到的就是非粉絲看到的。
1. /2/profile/aronlabX/statuses?with_replies=true：我們最近的回覆（fxtwitter 只回最新約 20 則，所以每輪自動任務都跑）。
2. 每一則打開上一層那串 /2/conversation/<上一則>，翻幾頁，找我們那則在不在。
3. 不在的列出來。主動回覆（不是接話）不在，最可能是被標了。

注意：conversation 讀不到 X 摺進「Show replies」（較低品質）和「Show probable spam」的回覆，也讀不到被標籤藏掉的，
所以「不在」是這三種的合計：非粉絲在主列表看不到我們。用登入的瀏覽器看不出來（作者自己永遠看得到自己的回覆）。
12/03 晚上第一次跑：主動 10 則有 6 則不在，還沒有基準，--log 每輪記一筆到私人倉庫 ops/log/visible.jsonl，累積後再比。
大帳號底下留言很多，翻完 --pages 頁還沒找到的，標「沒翻到」，不算確定被藏。

用法（在倉庫根目錄）：
  python3 ops/replies/visible.py            # 最近的回覆逐則列出，最後一行是總結
  python3 ops/replies/visible.py --quiet    # 只列不在的
  python3 ops/replies/visible.py --relabel  # 用現在的接話判斷重標 visible.jsonl 裡還沒有 via 欄位的舊紀錄（原本的標在 kind_v1）
只讀不寫。"""
import argparse, json, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

HANDLE = 'aronlabX'   # 2026-12-05 使用者把帳號從 @songpu717 改成 @aronlabX（舊網址 x.com/songpu717/status/… 靠 ID 照樣打得開）
UA = {'User-Agent': 'daybreak-ops/1.0'}


def fetch(url, tries=3):
    for n in range(tries):
        try:
            time.sleep(0.3)
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25))
        except Exception:
            if n == tries - 1: raise
            time.sleep(2 + n * 2)


def parent_of(t):
    r = t.get('replying_to') or {}
    return (r.get('status') if isinstance(r, dict) else None) or t.get('replying_to_status')


def parent_author(t):
    r = t.get('replying_to') or {}
    return (r.get('screen_name') if isinstance(r, dict) else None) or ''


def check(me, pages):
    """回傳 (狀態, 說明)。狀態：visible / missing / not_reached / error。"""
    pid = parent_of(me)
    cur, n_seen, last_len = None, 0, None
    try:
        for _ in range(pages):
            q = f'?cursor={urllib.parse.quote(cur)}' if cur else ''
            d = fetch(f'https://api.fxtwitter.com/2/conversation/{pid}{q}')
            reps = d.get('replies') or []
            n_seen += len(reps)
            if any(r.get('id') == me['id'] for r in reps): return 'visible', f'第 {_ + 1} 頁'
            cur = (d.get('cursor') or {}).get('bottom')
            if not reps or not cur: return 'missing', f'整串讀完 {n_seen} 則都沒有'
        return 'not_reached', f'翻了 {pages} 頁 {n_seen} 則還沒找到'
    except Exception as e:
        return 'error', str(e)[:80]


ME_ID = '1249977443944779776'   # @aronlabX 的使用者 id（改名前的 @songpu717 也是這個 id）
ME_NAMES = (HANDLE.lower(), 'songpu717')
MAX_HOPS = 8   # 2026-12-16：X 12/15 版 invited-core 的 DEFAULT_MAX_CHAIN_HOPS
_cache = {}


def status(i):
    if i not in _cache:
        try: _cache[i] = fetch(f'https://api.fxtwitter.com/2/status/{i}').get('status')
        except Exception: _cache[i] = None
    return _cache[i]


def is_me(name): return (name or '').lower() in ME_NAMES


def author(p): return (p.get('author') or {}).get('screen_name') or ''


def typed_mention(p):
    """帖子正文 @ 了我們。回覆開頭自動帶的 @ 不算（X 的 filter_visible_mentions 只看 display_text_range 起點之後）。"""
    rt = p.get('raw_text') or {}
    if not isinstance(rt, dict) or 'facets' not in rt:
        return bool(re.search(rf'@(?:{HANDLE}|songpu717)\b', p.get('text') or '', re.I))
    lo = (rt.get('display_text_range') or [0])[0]
    return any(f.get('type') == 'mention' and (f.get('indices') or [0])[0] >= lo
               and (f.get('id') == ME_ID or is_me(f.get('original'))) for f in rt.get('facets') or [])


def reason(p, is_root, root_mine):
    """照 x-algorithm evaluate_ancestor_post：這一層是不是把我們拉進來的。"""
    if is_me(author(p)): return 'thread_owner' if is_root else None   # 串中間我們自己的帖不算，根帖算
    if typed_mention(p): return 'mention'
    if is_me(parent_author(p)): return 'replied_to'
    if is_me(author(p.get('quote') or {})): return 'quoted'
    if root_mine: return 'thread_owner'
    return None


def invited_how(me, parent):
    """接話判斷，回傳 (理由, 第幾層)；不是接話回 (None, 0)。

    2026-12-16 改：X 12/15 版（xai-org/x-algorithm 716b683，abuse-enforcement-service/invited-core 的
    evaluate_invited_chain）不只看上一則，往上最多查 8 層、再跳到根帖。任何一層 @ 了我們（正文裡打的）、
    在回我們、引用我們，或整串的根帖是我們發的，就算接話，不會被標 fast_reply_spam、llm_slop。
    上一則是我們自己發的就直接不算（自回防護）；串中間其他層是我們發的跳過、繼續往上。
    舊版只看上一則有沒有 @ 我們、是不是在回我們，連 12/05 就有的「引用我們」「根帖是我們的」都漏掉。"""
    if not parent or is_me(author(parent)): return None, 0
    chain, p = [parent], parent
    while parent_of(p) and len(chain) < 40:   # 往上走到根，才知道根帖是誰發的
        p = status(parent_of(p))
        if not p: break
        chain.append(p)
    root = chain[-1] if not parent_of(chain[-1]) else None
    root_mine = bool(root) and is_me(author(root))
    for hop, anc in enumerate(chain[:MAX_HOPS + 1], 1):
        r = reason(anc, anc is root, root_mine)
        if r: return r, hop
    if root is not None and len(chain) > MAX_HOPS + 1:
        r = reason(root, True, root_mine)
        if r: return r, len(chain)
    return None, 0


def invited(me, parent): return invited_how(me, parent)[0] is not None


def relabel():
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import opsprivate
    lp = opsprivate.path('log', 'visible.jsonl')
    rows = [json.loads(l) for l in open(lp, encoding='utf-8')]
    todo = [r for r in rows if 'via' not in r]

    def one(r):
        me = status(r['id'])
        par = me and parent_of(me) and status(parent_of(me))
        if not par: return r, None   # 讀不到上一則就不判斷（不當成主動）
        return r, invited_how(me, par)
    with ThreadPoolExecutor(6) as ex: res = list(ex.map(one, todo))
    flip = 0
    for r, got in res:
        if got is None: continue   # 讀不到（刪了或 fxtwitter 掛了）就保留原標
        via, hop = got
        new = 'invited' if via else 'cold'
        if new != r['kind']: r['kind_v1'], flip = r['kind'], flip + 1
        r.update(kind=new, via=via, hop=hop)
    with open(lp, 'w', encoding='utf-8') as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
    miss = sum(1 for _, g in res if g is None)
    print(f'重標 {len(todo)} 則：改了 {flip} 則，讀不到 {miss} 則保留原標')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pages', type=int, default=6, help='每串最多翻幾頁')
    ap.add_argument('--quiet', action='store_true')
    ap.add_argument('--log', action='store_true', help='每則結果記到私人倉庫 ops/log/visible.jsonl（用回覆 id 去重）')
    ap.add_argument('--relabel', action='store_true', help='只重標 visible.jsonl 舊紀錄的 kind，不抽查')
    a = ap.parse_args()
    if a.relabel: return relabel()

    d = fetch(f'https://api.fxtwitter.com/2/profile/{HANDLE}/statuses?with_replies=true&count=40', tries=6)   # 12/31：個人頁時好時壞，多試幾次
    mine = [t for t in d.get('results') or []
            if (t.get('author') or {}).get('screen_name', '').lower() == HANDLE.lower()
            and parent_of(t) and parent_author(t).lower() != HANDLE.lower()]   # 回自己的串不算
    if not mine:
        print('讀不到我們最近的回覆（fxtwitter 可能暫時壞了）'); sys.exit(1)

    def one(t):
        par = status(parent_of(t))
        st, why = check(t, a.pages)
        return t, par, st, why, invited_how(t, par)
    with ThreadPoolExecutor(6) as ex: rows = list(ex.map(one, mine))

    bad = 0
    for t, par, st, why, (via, hop) in rows:
        kind = f'接話（{via}，第 {hop} 層）' if via else '主動'
        if st == 'missing' and kind == '主動': bad += 1
        if a.quiet and st == 'visible': continue
        mark = {'visible': '看得到', 'missing': '不在！', 'not_reached': '沒翻到', 'error': '讀取失敗'}[st]
        print(f"{mark}  {kind}  {t['created_at'][4:16]}  @{parent_author(t)}  {why}  https://x.com/{HANDLE}/status/{t['id']}")
    n_vis = sum(1 for r in rows if r[2] == 'visible')
    if a.log:
        import os
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import opsprivate
        lp = opsprivate.path('log', 'visible.jsonl')
        seen = {}
        try:
            for line in open(lp, encoding='utf-8'): seen[json.loads(line)['id']] = line
        except FileNotFoundError: pass
        for t, par, st, why, (via, hop) in rows:
            if st == 'error': continue
            seen[t['id']] = json.dumps({'id': t['id'], 'at': t.get('created_timestamp'), 'to': parent_author(t),
                                        'kind': 'invited' if via else 'cold', 'via': via, 'hop': hop, 'state': st,
                                        'checked': int(time.time()), 'views': t.get('views')}, ensure_ascii=False) + '\n'
        with open(lp, 'w', encoding='utf-8') as f: f.writelines(sorted(seen.values(), key=lambda l: json.loads(l)['at'] or 0))
    print(f'總結：抽 {len(rows)} 則，看得到 {n_vis} 則；主動回覆整串讀完卻不在的 {bad} 則'
          + (f'（{bad / max(1, sum(1 for r in rows if not r[4][0])):.0%}；和 visible.jsonl 前幾天比，明顯變多就回報使用者）' if bad else ''))


if __name__ == '__main__':
    main()
