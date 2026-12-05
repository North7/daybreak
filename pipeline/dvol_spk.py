# -*- coding: utf-8 -*-
"""DVOL 暴衝之後（2026-12-05 使用者傳 Deribit DVOL 截圖：12/04 UTC 23 點衝到 139，IV Rank 95.5、IV Percentile 99.7；看完回測說「加進網站」）。

DVOL 是 Deribit 用 BTC 選擇權價格算的 30 天隱含波動（年化），2021-03-24 起有日線。
暴衝的定義：那一天 DVOL 最高 ≥ HI，而且 BTC 收盤比近 30 天最高收盤低 DD% 以上（跌出來的恐慌，不算漲上去的波動，例如 2021-10）。
相鄰兩次的符合日相隔不到 GAP 天算同一次，只記第一天。
每一次記：那天的 DVOL 最高和收盤、BTC 收盤、之後 90 天內最低收盤（再跌多少、第幾天）、90 天後漲跌；不滿 90 天的標 pending。
rank：IV Rank＝（今天 − 一年最低）÷（一年最高 − 一年最低），用日收盤；pct：一年裡比今天低的天數比例。
只有六、七次，結果一半是三週內見低、一半之後又跌，只作讀值。失敗只是沒有這個檢視。"""
import datetime as dt

URL = ('https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC'
       '&start_timestamp=%d&end_timestamp=%d&resolution=1D')
START = 1616544000000   # 2021-03-24，DVOL 第一天
HI, DD, GAP, FWD = 90, 20, 30, 90


def fetch(get, now_ms):
    out, t = {}, now_ms
    for _ in range(10):
        r = (get(URL % (START, t)) or {}).get('result') or {}
        for x in r.get('data') or []: out[x[0]] = x
        c = r.get('continuation')
        if not c or c >= t: break
        t = c
    if len(out) < 1500: raise RuntimeError('DVOL 日線只有 %d 筆' % len(out))
    return [(dt.datetime.utcfromtimestamp(x[0] / 1000).date().isoformat(), x[2], x[4]) for x in sorted(out.values())]


def build(dv, px, last):
    """dv＝[(日期, 當天最高, 收盤)]；px＝{日期: BTC 收盤}；last＝最後一個收盤日"""
    dv = [x for x in dv if x[0] <= last]
    P = sorted((d, v) for d, v in px.items() if d <= last and v); pd = dict(P); days = [d for d, _ in P]
    add = lambda d, k: (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()

    def dd30(d):
        c = pd.get(d)
        if c is None: return None
        w = [pd[t] for t in days if add(d, -30) <= t <= d]
        return (c / max(w) - 1) * 100

    ev, lastq = [], None
    for d, h, c in dv:
        q = h >= HI and (dd30(d) or 0) <= -DD
        if q and (lastq is None or (dt.date.fromisoformat(d) - dt.date.fromisoformat(lastq)).days > GAP):
            p0 = pd[d]; nx = [(t, pd[t]) for t in days if d < t <= add(d, FWD)]
            lo = min(nx, key=lambda x: x[1]) if nx else None
            full = add(d, FWD) <= last
            ev.append(dict(d=d, hi=round(h, 1), cl=round(c, 1), px=round(p0), dd30=round(dd30(d), 1), pending=not full,
                           low=round((lo[1] / p0 - 1) * 100, 1) if lo else None, low_d=lo[0] if lo else None,
                           low_n=(dt.date.fromisoformat(lo[0]) - dt.date.fromisoformat(d)).days if lo else None,
                           r90=round((pd[add(d, FWD)] / p0 - 1) * 100, 1) if full and add(d, FWD) in pd else None))
        if q: lastq = d
    done = [e for e in ev if not e['pending']]
    # 任一天的 90 天後（同一段時間，2021-03-24 起），給「跟平常比」
    r = [(pd[add(d, FWD)] / pd[d] - 1) * 100 for d in days if d >= dv[0][0] and add(d, FWD) in pd]
    r.sort()
    base = dict(n=len(r), up=round(sum(1 for x in r if x > 0) / len(r) * 100), med=round(r[len(r) // 2], 1)) if r else None
    cur = dv[-1]; yr = [c for _, _, c in dv[-365:]]; lo_, hi_ = min(yr), max(yr)
    rows = [[d, round(c, 2), round(h, 2), round(pd[d], 2 if pd[d] < 10 else 0)] for d, h, c in dv if d in pd]
    return dict(date=cur[0], v=round(cur[2], 1), hi=round(cur[1], 1), rank=round((cur[2] - lo_) / (hi_ - lo_) * 100, 1) if hi_ > lo_ else None,
                pct=round(sum(1 for c in yr if c < cur[2]) / len(yr) * 100, 1), y_lo=round(lo_, 1), y_hi=round(hi_, 1),
                ev=ev, n=len(done), bottom=sum(1 for e in done if e['low'] is not None and e['low'] >= -5), base=base, rows=rows,
                rule=dict(hi=HI, dd=DD, gap=GAP, fwd=FWD), src='Deribit DVOL',
                note='rows＝[日期, DVOL 收盤, DVOL 當天最高, BTC 收盤]；ev＝暴衝（當天最高 ≥ %d 且 BTC 比 30 天最高收盤低 %d%% 以上，%d 天內算同一次）；low＝之後 %d 天內最低收盤比那天收盤；bottom＝再跌不到 5%% 的次數；只作讀值' % (HI, DD, GAP, FWD))


if __name__ == '__main__':
    import json, subprocess, time
    def get(u): return json.loads(subprocess.run(['curl', '-sS', '--max-time', '60', u], capture_output=True, text=True).stdout)
    dv = fetch(get, int(time.time() * 1000))
    cm = get('https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=PriceUSD&frequency=1d&start_time=2021-01-01&page_size=10000')['data']
    px = {x['time'][:10]: float(x['PriceUSD']) for x in cm}
    o = build(dv, px, max(px))
    print({k: v for k, v in o.items() if k not in ('rows', 'ev', 'note')}, len(o['rows']))
    for e in o['ev']: print(e)
