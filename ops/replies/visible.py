#!/usr/bin/env python3
"""抽查我們最近的回覆，非粉絲還看不看得到（2026-12-03 建立）。

為什麼：X 開源演算法（xai-org/x-algorithm，12/03 版）會給回覆打 AI 腔（llm_slop）、太快回覆（fast_reply_spam）
這類標籤。被標的回覆 30 天內不給非粉絲看；整個帳號被判 AI 腔的話，7 天內所有帖子都不推給非粉絲。
接話不會被查（對方 @ 了我們，或對方是在回我們），主動回大帳號、Grok 名單、固定名單的才會。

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


def invited(me, parent):
    """接話：上一則 @ 了我們，或上一則是在回我們。X 的 spam 標籤會跳過這種。"""
    if not parent: return False
    if re.search(rf'@(?:{HANDLE}|songpu717)\b', parent.get('text') or '', re.I): return True   # 改名前的留言還寫著舊帳號
    return parent_author(parent).lower() == HANDLE.lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pages', type=int, default=6, help='每串最多翻幾頁')
    ap.add_argument('--quiet', action='store_true')
    ap.add_argument('--log', action='store_true', help='每則結果記到私人倉庫 ops/log/visible.jsonl（用回覆 id 去重）')
    a = ap.parse_args()

    d = fetch(f'https://api.fxtwitter.com/2/profile/{HANDLE}/statuses?with_replies=true&count=40')
    mine = [t for t in d.get('results') or []
            if (t.get('author') or {}).get('screen_name', '').lower() == HANDLE.lower()
            and parent_of(t) and parent_author(t).lower() != HANDLE.lower()]   # 回自己的串不算
    if not mine:
        print('讀不到我們最近的回覆（fxtwitter 可能暫時壞了）'); sys.exit(1)

    def one(t):
        try: par = fetch(f'https://api.fxtwitter.com/2/status/{parent_of(t)}').get('status')
        except Exception: par = None
        st, why = check(t, a.pages)
        return t, par, st, why
    with ThreadPoolExecutor(6) as ex: rows = list(ex.map(one, mine))

    bad = 0
    for t, par, st, why in rows:
        kind = '接話' if invited(t, par) else '主動'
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
        for t, par, st, why in rows:
            if st == 'error': continue
            seen[t['id']] = json.dumps({'id': t['id'], 'at': t.get('created_timestamp'), 'to': parent_author(t),
                                        'kind': 'invited' if invited(t, par) else 'cold', 'state': st,
                                        'checked': int(time.time()), 'views': t.get('views')}, ensure_ascii=False) + '\n'
        with open(lp, 'w', encoding='utf-8') as f: f.writelines(sorted(seen.values(), key=lambda l: json.loads(l)['at'] or 0))
    print(f'總結：抽 {len(rows)} 則，看得到 {n_vis} 則；主動回覆整串讀完卻不在的 {bad} 則'
          + (f'（{bad / max(1, sum(1 for r in rows if not invited(r[0], r[1]))):.0%}；和 visible.jsonl 前幾天比，明顯變多就回報使用者）' if bad else ''))


if __name__ == '__main__':
    main()
