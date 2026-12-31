#!/usr/bin/env python3
"""固定名單掃描（2026-11-04 建立）：直接讀 watchlist.json 每個帳號最近的原創貼文，
篩出值得用數據回覆的，依 Grok 同一套 12 分制排序，並建議主題與配圖。名單以外的新帳號才交給 Grok 找。

用法（在倉庫根目錄）：
  python3 ops/replies/scan.py                 最近 24 小時
  python3 ops/replies/scan.py --hours 12      最近 12 小時
  python3 ops/replies/scan.py --all           低於 7 分的也列出
  python3 ops/replies/scan.py --out <檔名.csv>  另存 CSV（fetch.py 可以直接讀）
  python3 ops/replies/scan.py --second --hours 12  不掃固定名單，改掃「第二、第三次」候選（見 second_accounts()）

讀自 api.fxtwitter.com 的個人頁貼文（第三方、公開、不需登入）；只有原創貼文和引用，沒有他們回覆別人的貼文。
2026-12-31 起經 fxtl.py 讀：25 分鐘內讀過的直接用，讀不到的用 3.5 小時內存過的（會寫是幾分鐘前的）；每輪先跑 fxtl.py 最省事。
已經在 data/replies.json、或 ops/log/（私人倉庫）裡回覆過的貼文會略過。watchlist.json 也在私人倉庫（2026-11-08 起）。"""
import argparse, csv, glob, json, os, re, sys, time, urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'ops'))
import opsprivate   # noqa: E402  watchlist.json、ops/log/ 2026-11-08 起在私人倉庫
sys.path.insert(0, HERE)
import fxtl         # noqa: E402  個人頁時間線（共用存檔、停手、等時段）
UA = {'User-Agent': 'daybreak-ops-scan'}

BTC = re.compile(r'btc|bitcoin|比特币|比特幣|大饼|大餅', re.I)
SPAM = re.compile(r'空投|抽奖|抽獎|giveaway|airdrop|返佣|返傭|进群|進群|VIP|私信|私訊|referral|邀请码|邀請碼|跟单|跟單', re.I)
# 主題 → (關鍵字, 建議配圖；None＝沒有現成的回覆配圖)
TOPICS = {
    'ETF 資金': (r'ETF|IBIT|FBTC|贝莱德|貝萊德|blackrock|inflow|outflow|净流|淨流', 'etf'),
    '現貨溢價': (r'coinbase ?(溢价|溢價|premium)|premium|溢价|溢價|折价|折價|场外|場外|美国现货|美國現貨', 'cbp'),
    '槓桿清算': (r'清算|爆仓|爆倉|liquidat|资金费率|資金費率|funding|未平仓|未平倉|open interest|\bOI\b|杠杆|槓桿|leverage|多空比|squeeze|轧空|軋空', 'liq'),
    '籌碼分布': (r'筹码|籌碼|URPD|短期持有|长期持有|長期持有|\bSTH\b|\bLTH\b|巨鲸|巨鯨|鲸鱼|鯨魚|whale|大户|大戶|交易所.{0,2}(余额|餘額)|exchange (reserve|balance)|提币|提幣|withdraw|增持|减持|減持|\bATS\b|accumulation|卖方|賣方|买方|買方|卖压|賣壓|买盘|買盤', 'cohort'),
    '成本線': (r'成本|cost basis|realized price|实现价格|實現價格|STH-RP|TMMP|true market mean', 'cost'),
    'SOPR／認賠': (r'SOPR|亏损|虧損|认赔|認賠|割肉|capitulat|realized loss', 'sopr'),
    '賣方衰竭': (r'卖方衰竭|賣方衰竭|seller exhaustion', 'sec'),
    '新買家／老幣': (r'新买家|新買家|first buy|老币|老幣|一年以上', 'ad'),
    '週期': (r'牛市|熊市|周期|週期|cycle|均线|均線|200 ?(日|D|day)|幂律|冪律|power law|减半|減半|halving|金叉|死叉|底部|顶部|頂部', None),
    '宏觀': (r'美联储|美聯儲|聯準會|\bFed\b|降息|加息|利率|美债|美債|yield|DXY|纳斯达克|那斯達克|nasdaq|纳指|納指|标普|標普|S&P|美股|流动性|流動性|选举|選舉|election', None),
}


def fetch(url):
    for n in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=12))   # 12/17：25 秒×3 次，卡幾個帳號就超過 10 分鐘
        except Exception:
            if n == 2: raise
            time.sleep(2)


def done_ids():
    """已經寫過回覆、或已經回覆過的貼文。"""
    ids = set()
    try:
        ids |= {it['id'] for it in json.load(open(os.path.join(ROOT, 'data', 'replies.json'), encoding='utf-8'))['items']}
    except Exception:
        pass
    for f in glob.glob(os.path.join(opsprivate.path('log'), '20*.json')):
        ids |= {p.get('to_id') for p in json.load(open(f, encoding='utf-8')).get('posts', []) if p.get('to_id')}
    return ids


def second_accounts(days=4):
    """2026-12-16 使用者（RULES 第 2 節「回同一個人第二、第三次」）：同一個帳號回過越多次越看得到
    （以前回過 0 次 23%、1 次 30%、2 次 36%），看得到的 81% 回關。xsearch／榜單會把以前回過的排掉，所以另外列：
    最近 days 天主動回過、至少一則非粉絲看得到（visible.jsonl state=visible）的帳號，固定名單和停掉的不算；
    連著兩次以上被收、一次都沒看得到的不列。粉絲 1,000–1 萬的條件在掃描時看。"""
    W = json.load(open(opsprivate.path('replies', 'watchlist.json'), encoding='utf-8'))
    skip = {a['handle'].lower() for a in W['accounts']} | {h.lower() for h in (W.get('stopped') or {}).get('accounts', {})}
    since, st = time.time() - days * 86400, {}
    for line in open(opsprivate.path('log', 'visible.jsonl'), encoding='utf-8'):
        v = json.loads(line)
        if v.get('kind') != 'cold' or (v.get('at') or 0) < since or v.get('state') not in ('visible', 'missing'): continue
        st.setdefault(v['to'].lower(), []).append(v['state'])
    out = [{'handle': h, 'type': 'blogger', 'seen': x} for h, x in st.items() if h not in skip and 'visible' in x]
    have = {a['handle'] for a in out}
    for h, n in buddy_accounts().items():   # 搭子：粉絲數不限，已經在上面的改標搭子
        if h in skip: continue
        if h in have: next(a for a in out if a['handle'] == h).update(buddy=n)
        else: out.append({'handle': h, 'type': 'blogger', 'seen': [], 'buddy': n})
    return out


def buddy_accounts(days=10, min_days=3):
    """2026-12-16 使用者：「對那些經常在我文章回覆我的帳戶，我也要主動在對方文章下回覆一下，培養固定回覆搭子」，試行。
    最近 days 天裡，至少 min_days 天在我們原創底下留言（replies.json 的 followup、thread ours）的帳號。
    replies.json 一天會被改很多次、隔天整份換掉，所以把最近 days 天每一版都讀一遍取聯集（12/17 改：只讀每天最後一版會漏，
    airbtcbtc 三天都留言卻沒算到）。watchlist.json 的 buddies 是使用者點名加的，不管天數一律算。回傳 {帳號: 留言天數}。"""
    import subprocess
    since = datetime.fromtimestamp(time.time() - days * 86400).strftime('%Y-%m-%d')
    try:
        log = subprocess.check_output(['git', '-C', ROOT, 'log', f'--since={since}', '--format=%H', '--', 'data/replies.json'], text=True).split()
    except Exception:
        log = []
    per = {}
    for h in log:
        try: R = json.loads(subprocess.check_output(['git', '-C', ROOT, 'show', f'{h}:data/replies.json'], stderr=subprocess.DEVNULL))
        except Exception: continue
        for it in R.get('items') or []:
            if it.get('kind') == 'followup' and it.get('thread') == 'ours' and it.get('status') != 'skip':
                per.setdefault((it.get('author') or '').lower(), set()).add(R.get('date'))
    out = {h: len(ds) for h, ds in per.items() if h and len(ds) >= min_days}
    try: W = json.load(open(opsprivate.path('replies', 'watchlist.json'), encoding='utf-8'))
    except Exception: W = {}
    for h in (W.get('buddies') or {}).get('accounts', {}):
        out.setdefault(h.lower(), len(per.get(h.lower(), ())))
    # 2026-12-20 使用者：自動算到、但不適合當搭子的（很少發 BTC、回了沒人看、沒在我們底下留言），列在 buddies.exclude
    for h in (W.get('buddies') or {}).get('exclude', {}):
        out.pop(h.lower(), None)
    return out


def topics(text):
    return [(k, chart) for k, (pat, chart) in TOPICS.items() if re.search(pat, text, re.I)]


def score(acc, s, hrs, tps):
    a = s.get('author') or {}
    f = a.get('followers') or 0
    blue = bool((a.get('verification') or {}).get('verified'))
    dt = [t for t in tps if t[0] not in ('週期', '宏觀')]       # Daybreak 有具體數字的主題
    data = 4 if len(dt) >= 2 else 3 if dt else 2 if any(t[0] == '週期' for t in tps) else 1 if tps else 0
    blogger = 2 if acc['type'] == 'blogger' else 1
    fresh = 2 if hrs <= 2 else 1 if hrs <= 8 else 0
    reach = 2 if 10_000 <= f <= 300_000 or (f > 300_000 and hrs <= 1) else 1 if 2_000 <= f < 10_000 else 0
    if not blue: reach = min(reach, 1)
    room = 2 if (s.get('replies') or 0) < 30 else 1 if s['replies'] <= 150 else 0
    return data + blogger + fresh + reach + room, dict(數據=data, 博主=blogger, 時效=fresh, 曝光=reach, 回覆空間=room)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hours', type=float, default=24)
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--out')
    ap.add_argument('--top', type=int, default=15, help='最多列幾則（0＝不限）')
    ap.add_argument('--second', action='store_true', help='掃「第二、第三次」候選，不掃固定名單')
    ap.add_argument('--buddies', action='store_true', help='只掃搭子（約 15 個帳號，1 分鐘內；--second 要掃一百多個帳號）')
    ap.add_argument('--wait', type=float, default=0, help='讀不到時最多等幾分鐘到下一個好讀的時段（預設不等，用存的）')
    o = ap.parse_args()
    if o.buddies: o.second = True
    W = [a for a in second_accounts() if a.get('buddy')] if o.buddies else second_accounts() if o.second else json.load(open(opsprivate.path('replies', 'watchlist.json'), encoding='utf-8'))['accounts']
    off = fxtl.off_turn(W) if o.second else []
    TL, miss = fxtl.get([a['handle'] for a in sorted(W, key=lambda a: not a.get('must'))], wait=o.wait, cached_only=off, must=[a['handle'] for a in W if a.get('must')])
    skip, now, rows = done_ids(), time.time(), []
    # 2026-12-20 使用者：watchlist 帳號可以設 daily_max（一天最多主動回幾則；接話不算），量多回報少的降頻
    try: RJ = json.load(open(os.path.join(ROOT, 'data', 'replies.json'), encoding='utf-8'))
    except Exception: RJ = {}
    today_n = {}
    for it in RJ.get('items') or []:
        if it.get('kind') != 'followup' and it.get('status') != 'skip':
            today_n[(it.get('author') or '').lower()] = today_n.get((it.get('author') or '').lower(), 0) + 1
    for acc in W:
        d = TL.get(acc['handle'].lower())
        if not d: continue
        for s in d['results']:
            a = s.get('author') or {}
            if a.get('screen_name', '').lower() != acc['handle'].lower() or s.get('replying_to'):
                continue                                         # 轉推別人、或回覆別人
            hrs = (now - (s.get('created_timestamp') or 0)) / 3600
            # 必看帳號（must）時間窗至少 24 小時：哪一輪沒跑或漏掉，下一輪還撿得回來（2026-12-01 使用者：「必看帳號就是不能擋的」）
            if hrs > (max(o.hours, 24) if acc.get('must') else o.hours) or s['id'] in skip:
                continue
            text = s.get('text') or ''
            q = (s.get('quote') or {}).get('text') or ''
            lang = (s.get('lang') or '')
            lang = 'zh' if lang.startswith('zh') or (lang in ('ja', 'und', 'qme', 'qht') and re.search(r'[一-鿿]', text)) else lang
            why = []
            must = bool(acc.get('must'))
            if must: pass   # 必看帳號一條都不擋：語言、粉絲、廣告、主題、大帳號時效都不看，只要還沒寫過就列出來
            elif lang not in ('zh', 'en'): why.append(f'語言 {lang}')
            if o.second:
                if not acc.get('buddy') and not 1000 <= (a.get('followers') or 0) <= 10000: why.append('粉絲不在 1,000–1 萬')
            elif not must and (a.get('followers') or 0) < 2000: why.append('粉絲不到 2,000')
            if not must and SPAM.search(text): why.append('像廣告或導流')
            if not must and (a.get('verification') or {}).get('verified') is False: why.append('非藍勾')   # 2026-12-28 使用者：非藍勾不主動回，只接話（RULES 第 2 節）；讀不到不算
            tps = topics(text + ' ' + q)
            # 2026-12-01：Murphy 11/30 20:17 那則（ATS 轉深色）只寫「鲸鱼」「交易所的余额」，主題對不上被濾掉，三輪都沒抓到。
            # 必看（must）帳號不看主題、也不要求本文寫出比特幣（他常省略），只擋語言和廣告；其他帳號照舊
            if must: pass
            elif not BTC.search(text + ' ' + q): why.append('沒講比特幣')
            elif not tps and not acc.get('buddy'): why.append('沒有對得上的主題')   # 搭子只要在講 BTC 就列，回法照接話（12/16）
            if not must and (a.get('followers') or 0) > 500_000 and hrs > 1: why.append('大帳號超過 1 小時')
            if acc.get('daily_max') is not None and today_n.get(acc['handle'].lower(), 0) >= acc['daily_max']:
                why.append(f"今天已回 {today_n[acc['handle'].lower()]} 則（一天上限 {acc['daily_max']}）")
            sc, parts = score(acc, s, hrs, tps)
            rows.append({'must': bool(acc.get('must')) and not why, 'score': sc, 'parts': parts, 'why': why, 'acc': acc, 's': s,
                         'hrs': hrs, 'lang': lang, 'tps': tps,
                         'chart': next((c for _, c in tps if c), None)})
    ok = [r for r in rows if not r['why'] and (r['must'] or r['acc'].get('buddy') or r['score'] >= 7 or o.all)]
    ok.sort(key=lambda r: (not r['must'], not r['acc'].get('buddy'), -r['score'], r['hrs']))
    per, kept = {}, []                                           # 同一個帳號最多列 2 則（必看不限）
    for r in ok:
        h = r['acc']['handle']
        if r['must'] or per.get(h, 0) < (3 if r['acc'].get('buddy') else 2):   # 搭子一人一天 3 則（12/16 使用者）
            kept.append(r); per[h] = per.get(h, 0) + 1
    ok = kept[:o.top] if o.top else kept
    if o.second:
        print('搭子（最近 10 天至少 3 天在我們原創底下留言；粉絲數不限，note 開頭寫「搭子」）：' + ('、'.join(f"{a['handle']}（{a['buddy']} 天）" for a in W if a.get('buddy')) or '無'))
        print('第二、第三次候選（最近 4 天回過、至少一則看得到）：' + '、'.join(f"{a['handle']}（{'/'.join(a['seen'])}）" for a in W if a['seen']))
    print(f'掃描 {len(W)} 個帳號、最近 {o.hours:g} 小時：{len(rows)} 則原創，列出 {len(ok)} 則' + ('' if o.all else '（7 分以上＋必看＋搭子，每個帳號最多 2 則、搭子 3 則）'))
    if off: print(f'第二次的帳號分 3 組輪流讀：這輪沒輪到的 {len(off)} 個，其中 {sum(h.lower() in TL for h in off)} 個用存的')
    if miss: print(f'讀不到 {len(miss)} 個：' + '、'.join(miss))
    lost = [a['handle'] for a in W if a.get('must') and a['handle'].lower() not in TL]
    if lost: print('⚠ 必看帳號沒讀到，回報要寫：' + '、'.join(lost))
    print('\n| # | 帳號（粉絲） | 藍勾 | 幾小時前 | 語言 | 主題 → 配圖 | 讚／回覆／瀏覽 | 分數 | 開頭 | 連結 |')
    print('|---|---|---|---|---|---|---|---|---|---|')
    for n, r in enumerate(ok, 1):
        s, a = r['s'], r['s'].get('author') or {}
        tp = '、'.join(k for k, _ in r['tps']) or '-'
        print(f'| {"★" if r["must"] else "搭" if r["acc"].get("buddy") else ""}{n} | @{a.get("screen_name")}（{a.get("followers"):,}） | {"是" if (a.get("verification") or {}).get("verified") else "否"} '
              f'| {r["hrs"]:.1f} | {r["lang"]} | {tp} → {r["chart"] or "-"} | {s.get("likes")}／{s.get("replies")}／{s.get("views")} '
              f'| {r["score"]} | {(s.get("text") or "")[:50].replace(chr(10), " ").replace("|", "／")} | {s.get("url")} |')
    reasons = {}
    for r in rows:
        for w in r['why']:
            reasons[w] = reasons.get(w, 0) + 1
    if reasons:
        print('\n排除：' + '、'.join(f'{w} {n} 則' for w, n in sorted(reasons.items(), key=lambda x: -x[1])))
    print('\n這只是初篩：寫回覆前照 README 先用 fetch.py 讀原文，內容不對（不是在講比特幣數據、廣告、政治）就跳過。')
    if o.out:
        with open(o.out, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['#', '連結', '帳號', '粉絲', '藍勾', '發文時間（UTC）', '語言', '主題', '建議配圖', '讚', '回覆', '瀏覽', '分數', '分數明細', '原文開頭'])
            for n, r in enumerate(ok, 1):
                s, a = r['s'], r['s'].get('author') or {}
                w.writerow([('★' if r['must'] else '') + str(n), s.get('url'), a.get('screen_name'), a.get('followers'),
                            '是' if (a.get('verification') or {}).get('verified') else '否',
                            datetime.fromtimestamp(s.get('created_timestamp') or 0, timezone.utc).strftime('%Y-%m-%d %H:%M'),
                            r['lang'], '、'.join(k for k, _ in r['tps']), r['chart'] or '', s.get('likes'), s.get('replies'),
                            s.get('views'), r['score'], json.dumps(r['parts'], ensure_ascii=False), (s.get('text') or '')[:120]])
        print(f'\n另存 {o.out}')


if __name__ == '__main__':
    main()
