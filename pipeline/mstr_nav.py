# -*- coding: utf-8 -*-
"""Strategy（MSTR）的 mNAV：股票市值 ÷ 持有的 BTC 市值（2026-12-13 回覆 session 轉來的點子，chart-ideas.md 第 9、17 則，三次有人問；使用者：「開始做」）。

資料：Strategy 自己網站用的 api.strategy.com/btc/timeSeries（沒有文件、免金鑰、回應是 gzip，要 --compressed；2020-08-10 起每個美股交易日一筆）。
  basic：marketCap（百萬美元）÷ btcNav（百萬美元）。2022-02-16 以前它的 marketCap 用固定的 1.1216 億股算，比 SEC 10-Q／10-K 封面的股數高 8–21%，
         那段改用封面股數（A＋B 類，拆股前 ×10）× 股價。這段歷史不會再變，直接寫在 COVER。
  官方：Strategy 自己公布的 mNAV 是企業價值版（市值＋債務＋優先股−現金，÷ 持幣市值）：2024-12-31 起 mNavEntVal，2026-06-15 起改成 mNav（新算法）。
        兩種差很多（2026-12-11 basic 0.64、官方 1.03），文字要分清楚。
圖從 2021 年起畫（2020 年持幣還少，倍數沒有意義）。這個 API 哪天改了或關了，就沒有這張卡（失敗只記在 errors）。"""
import bisect
import json
import subprocess
import datetime as dt

URL = 'https://api.strategy.com/btc/timeSeries?tickers=MSTR,BTC'
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36'
# SEC 封面（申報日, A 類＋B 類股數，拆股前）；2024-08-08 起 10 比 1 拆股，這裡全部 ×10
COVER = [('2020-07-28', 9686177), ('2020-10-27', 9266989), ('2021-02-12', 9587022), ('2021-04-29', 9745593),
         ('2021-07-29', 9747468), ('2021-10-28', 10357609), ('2022-02-16', 11285419)]
FROM = '2021-01-01'
dn = lambda d: (dt.date.fromisoformat(d) - dt.date(1970, 1, 1)).days


def fetch():
    out = subprocess.run(['curl', '-sS', '--compressed', '--max-time', '60', '-A', UA, URL], capture_output=True, text=True).stdout
    j = json.loads(out)
    m = next(t for t in j if t.get('ticker') == 'MSTR')['values']
    if len(m) < 1200: raise RuntimeError('MSTR 只有 %d 筆' % len(m))
    return m


def build(vals, pxc, last):
    fd = [c[0] for c in COVER]; rows = []; R = []
    for x in sorted(vals, key=lambda v: v['date']):
        d = x['date'][:10]
        if d > last or not x.get('price') or not x.get('btcNav') or not x.get('marketCap'): continue
        if d < '2022-02-16':
            i = bisect.bisect_right(fd, d) - 1; mc = COVER[max(i, 0)][1] * 10 * x['price']
        else: mc = x['marketCap'] * 1e6
        b = mc / (x['btcNav'] * 1e6); o = x.get('mNav') if d >= '2026-06-15' else x.get('mNavEntVal')
        R.append(dict(d=d, b=b, o=o, h=x.get('btcHoldings'), px=x['price']))
    R = [r for r in R if r['d'] >= FROM]
    if len(R) < 500: raise RuntimeError('mNAV 只有 %d 天' % len(R))
    runs, cur = [], None   # basic 低於 1 的連續期間（交易日；中間回到 1 以上不到 5 天的接起來）
    for k, r in enumerate(R):
        if r['b'] < 1:
            if cur and k - cur[2] <= 5: cur[1], cur[2] = r['d'], k
            else:
                if cur: runs.append(cur)
                cur = [r['d'], r['d'], k, k]
        elif cur and k - cur[2] > 5: runs.append(cur); cur = None
    if cur: runs.append(cur)
    days = lambda a, b: (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days + 1
    rn = [dict(a=a, b=b, days=days(a, b)) for a, b, *_ in runs if days(a, b) >= 20]
    last_r = R[-1]; below = last_r['b'] < 1
    pk = max((r for r in R if r['d'] >= '2023-01-01'), key=lambda r: r['b']); pk1 = max((r for r in R if r['d'] < '2023-01-01'), key=lambda r: r['b'])
    lo = min(R, key=lambda r: r['b'])
    rows = [[dn(r['d']), round(pxc[r['d']]) if pxc.get(r['d']) else None, round(r['b'], 3), round(r['o'], 3) if r['o'] else None] for r in R]
    return dict(date=last_r['d'], b=round(last_r['b'], 3), o=round(last_r['o'], 2) if last_r['o'] else None, h=last_r['h'], sh=round(last_r['px'], 2),
                below=below, run=rn[-1] if below and rn else None, runs=rn, pk=[pk['d'], round(pk['b'], 2)], pk1=[pk1['d'], round(pk1['b'], 2)], lo=[lo['d'], round(lo['b'], 3)],
                b30=round(R[-22]['b'], 3) if len(R) > 22 else None, rows=rows, src='Strategy（api.strategy.com）',
                note='basic mNAV＝股票市值 ÷ 持有 BTC 的市值（2022-02-16 以前股數用 SEC 封面）；官方＝Strategy 公布的企業價值版（含債務、優先股）；美股交易日；低於 1 的期間中間回到 1 以上不到 5 個交易日的接成一段')
