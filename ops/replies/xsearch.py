#!/usr/bin/env python3
"""X 關鍵字搜尋找新帳號（2026-12-07 建立，補 discover.py 只找得到名單讀者圈的缺口）。

fxtwitter 不能搜尋，所以分兩段：
  1. 印出搜尋網址和抓連結的 JavaScript：
       python3 ops/replies/xsearch.py --urls [--hours 6]
     用內建瀏覽器（已登入 X）逐個打開網址，跑印出來的 JS，它會往下捲、回傳一串 "/帳號/status/ID"。
     把每個網址回傳的陣列都存進同一個檔（一行一個 JSON 陣列，或直接貼在一起都可以）。
  2. 篩選：
       python3 ops/replies/xsearch.py --hours 8 <存連結的檔>
     逐則用 fxtwitter 讀原文，留下：中文、原創、N 小時內、講比特幣、對得上 Daybreak 的主題、
     作者 1,000–30 萬粉、沒關注我們、不在固定名單、以前沒回過、平常瀏覽 50 以上；
     用 scan.py 同一套 12 分制排序，一個作者只列 1 則。輸出格式跟 discover.py 一樣。

「有沒有關注我們」讀 log.py 的粉絲快取，太舊會提醒。

12/12 加 --list xbangdan：不用關鍵字，改用 from: 分批搜私人 ops/replies/xbangdan.json
（X榜單財經 1千-1万、7 天漲粉榜）裡的帳號 N 小時內講 BTC 的原創帖；互關號單獨一批、放最後。
第 2 段篩法一樣，加 --list xbangdan 只是把 note 開頭換成「X榜單找到」。"""
import argparse, json, os, re, sys, time, urllib.parse
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scan                                    # noqa: E402
from scan import fetch, topics, BTC, SPAM, opsprivate   # noqa: E402
from discover import zh, known_handles, followers, HANDLE   # noqa: E402

# 關鍵字分幾組，各搜一次：同一組字太多，X 的「最新」只會給最前面那一小段
GROUPS = [
    '(比特币 OR BTC OR 大饼) (链上 OR 资金费率 OR ETF OR 爆仓 OR 清算 OR 筹码 OR 成本)',
    '(比特币 OR BTC OR 大饼) (美联储 OR 加息 OR 降息 OR CPI OR FOMC OR 流动性 OR 美股)',
    '(比特币 OR BTC) (长期持有者 OR 短期持有者 OR MVRV OR 鲸鱼 OR 巨鲸 OR 交易所 OR 矿工 OR 期权)',
    '(比特币 OR BTC OR 大饼) (底部 OR 熊市 OR 牛市 OR 周期 OR 抄底 OR 割肉 OR 恐慌)',
    '(比特幣 OR BTC) (鏈上 OR 資金費率 OR ETF OR 爆倉 OR 籌碼 OR 聯準會 OR 熊市 OR 底部)',
]

JS = r"""const seen=new Set();for(let i=0;i<8;i++){document.querySelectorAll('article').forEach(a=>{const l=[...a.querySelectorAll('a[href*="/status/"]')].map(x=>x.getAttribute('href')).find(h=>/^\/[^/]+\/status\/\d+$/.test(h));if(l)seen.add(l)});window.scrollBy(0,2500);await new Promise(r=>setTimeout(r,1500));} JSON.stringify([...seen])"""


BTCQ = '(比特币 OR 比特幣 OR BTC OR 大饼 OR 大餅)'
XB_BATCH = 18                                  # 一次搜幾個帳號：from: 太多 X 搜尋會不回


def xb_accounts():
    d = json.load(open(opsprivate.path('replies', 'xbangdan.json'), encoding='utf-8'))
    age = (datetime.now() - datetime.strptime(d['updated'], '%Y-%m-%d')).days
    if age > 7: print(f'⚠ X榜單名單是 {age} 天前抓的，照自動任務 SKILL B4 用內建瀏覽器重抓')
    return d['accounts']


def xb_urls(hours):
    acc = xb_accounts()
    out = []
    for grp in ([a for a in acc if not a['mutual']], [a for a in acc if a['mutual']]):
        hs = [a['h'] for a in grp]
        for k in range(0, len(hs), XB_BATCH):
            q = f'{BTCQ} ({" OR ".join("from:" + h for h in hs[k:k + XB_BATCH])}) -filter:replies -filter:retweets within_time:{int(hours)}h'
            out.append('https://x.com/search?' + urllib.parse.urlencode({'q': q, 'src': 'typed_query', 'f': 'live'}))
    return out


def urls(hours):
    out = []
    for g in GROUPS:
        q = f'{g} lang:zh -filter:replies -filter:retweets min_faves:2 within_time:{int(hours)}h -from:{HANDLE}'
        out.append('https://x.com/search?' + urllib.parse.urlencode({'q': q, 'src': 'typed_query', 'f': 'live'}))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='*', help='存了 "/帳號/status/ID" 連結的檔')
    ap.add_argument('--urls', action='store_true', help='印出搜尋網址和抓連結的 JS')
    ap.add_argument('--hours', type=float, default=8, help='貼文要多新')
    ap.add_argument('--min', type=int, default=1000)
    ap.add_argument('--max', type=int, default=300_000)
    ap.add_argument('--top', type=int, default=30)
    ap.add_argument('--all', action='store_true', help='低於 7 分的也列')
    ap.add_argument('--list', choices=['xbangdan'], help='改用 from: 搜名單裡的帳號（xbangdan＝X榜單財經 1千-1万漲粉榜）')
    o = ap.parse_args()

    if o.urls or not o.files:
        print('逐個用內建瀏覽器打開，頁面載入後跑下面的 JS，回傳的陣列都存進同一個檔：\n')
        for u in (xb_urls(o.hours) if o.list else urls(min(o.hours, 6))):
            print(u)
        print('\nJS：\n' + JS)
        return

    raw = ''.join(open(f, encoding='utf-8').read() for f in o.files)
    pairs = {}
    for h, i in re.findall(r'/([A-Za-z0-9_]{1,15})/status/(\d+)', raw):
        pairs.setdefault(i, h)

    W = json.load(open(opsprivate.path('replies', 'watchlist.json'), encoding='utf-8'))['accounts']
    wl = {a['handle'].lower() for a in W}
    mutual = {a['h'].lower() for a in xb_accounts() if a['mutual']} if o.list else set()
    fol, fol_at = followers()
    known, skip, now = known_handles(), scan.done_ids(), time.time()
    if fol_at:
        age = (now - datetime.strptime(fol_at, '%Y-%m-%dT%H:%MZ').replace(tzinfo=timezone.utc).timestamp()) / 3600
        if age > 36: print(f'⚠ 粉絲快取是 {age:.0f} 小時前的，先跑 python3 ops/log/log.py update 比較準')

    why_n, rows, meds = {}, [], {}

    def drop(w):
        why_n[w] = why_n.get(w, 0) + 1

    for i, h in pairs.items():
        hl = h.lower()
        if hl == HANDLE.lower(): continue
        if hl in wl: drop('固定名單（scan.py 會掃）'); continue
        if hl in known: drop('以前回過'); continue
        if i in skip: drop('已經寫過'); continue
        try:
            s = fetch(f'https://api.fxtwitter.com/2/status/{i}')['status']
        except Exception:
            drop('讀不到'); continue
        time.sleep(0.25)
        a = s.get('author') or {}
        if (a.get('screen_name') or '').lower() != hl: drop('引用或轉推裡的別人帖'); continue
        hrs = (now - (s.get('created_timestamp') or 0)) / 3600
        f = a.get('followers') or 0
        text, q = s.get('text') or '', (s.get('quote') or {}).get('text') or ''
        if s.get('replying_to'): drop('是回覆'); continue
        if hrs > o.hours: drop(f'超過 {o.hours:g} 小時'); continue
        if str(a.get('id')) in fol: drop('已經關注我們'); continue
        if not (o.min <= f <= o.max): drop('粉絲數不在範圍'); continue
        if not zh(s): drop('不是中文'); continue
        if SPAM.search(text): drop('像廣告或導流'); continue
        if not BTC.search(text + ' ' + q): drop('沒講比特幣'); continue
        tps = topics(text + ' ' + q)
        if not tps: drop('沒有對得上的主題'); continue
        if hl not in meds:
            try:
                d = fetch(f'https://api.fxtwitter.com/2/profile/{h}/statuses')
                v = sorted(x.get('views') or 0 for x in d.get('results') or []
                           if (x.get('author') or {}).get('screen_name', '').lower() == hl and not x.get('replying_to'))
                meds[hl] = v[len(v) // 2] if v else None
            except Exception:
                meds[hl] = None   # 12/11：fxtwitter 帳號時間線 404 時不能當成 0，改用這則自己的瀏覽
            time.sleep(0.25)
        med = meds[hl] if meds[hl] is not None else (s.get('views') or 0)
        if med < 50: drop('平常瀏覽不到 50'); continue
        sc, _ = scan.score({'type': 'blogger'}, s, hrs, tps)
        rows.append({'score': sc, 's': s, 'hrs': hrs, 'tps': tps, 'med': med if meds[hl] is not None else f'本則 {med}',
                     'chart': next((c for _, c in tps if c), None)})

    ok = sorted([r for r in rows if r['score'] >= 7 or o.all], key=lambda r: (-r['score'], r['hrs']))
    seen, kept = set(), []
    for r in ok:                                     # 一個作者只列 1 則
        h = r['s']['author']['screen_name'].lower()
        if h not in seen:
            kept.append(r); seen.add(h)
    low = len(rows) - len(ok)
    if low: why_n['低於 7 分'] = low
    kept = kept[:o.top]

    print(f'搜尋結果 {len(pairs)} 則 → 列出 {len(kept)} 則（{len(kept)} 個帳號）')
    print('\n| # | 帳號（粉絲） | 藍勾 | 幾小時前 | 平常瀏覽 | 主題 → 配圖 | 讚／回覆／瀏覽 | 分數 | 開頭 | 連結 |')
    print('|---|---|---|---|---|---|---|---|---|---|')
    for n, r in enumerate(kept, 1):
        s, a = r['s'], r['s']['author']
        print(f'| {n} | @{a.get("screen_name")}（{a.get("followers"):,}） | {"是" if (a.get("verification") or {}).get("verified") else "否"} '
              f'| {r["hrs"]:.1f}{"（互關號）" if a.get("screen_name", "").lower() in mutual else ""} | {r["med"]} | {"、".join(k for k, _ in r["tps"])} → {r["chart"] or "-"} '
              f'| {s.get("likes")}／{s.get("replies")}／{s.get("views")} | {r["score"]} '
              f'| {(s.get("text") or "")[:50].replace(chr(10), " ").replace("|", "／")} | {s.get("url")} |')
    if why_n:
        print('\n排除：' + '、'.join(f'{w} {n} 則' for w, n in sorted(why_n.items(), key=lambda x: -x[1])))
    print('\n這只是初篩：寫之前用 fetch.py 讀原文，照 RULES.md 第 3 節第 1 點先判斷他在問、吐槽、講觀點還是分析數據。'
          + ('note 用「X榜單找到；<粉絲>；發文 N 小時」開頭；標「互關號」的一天不超過 5 則。' if o.list else
             'note 用「xsearch.py 搜尋找到；<粉絲>；發文 N 小時」開頭。'))


if __name__ == '__main__':
    main()
