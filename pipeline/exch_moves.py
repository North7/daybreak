# -*- coding: utf-8 -*-
"""交易所自己公告的內部搬移（換冷錢包）：資料源還沒把新地址算進交易所之前，把它補回去。

2026-12-08（使用者：「修交易所餘額」）。12/06 Binance 在 X 公告 10 個新的冷錢包地址、分批把幣搬過去；當天 9 個地址收進約 34 萬顆。
CoinMetrics 社群版還沒把新地址歸給 Binance，12/06 記成流出 369,377 顆（平常一天 1–8 萬），
網站的交易所餘額（流量推算）7 天變成 −12%、看法從偏空翻成偏多，淨流量卡 30 天合計掉到近 4 年最低、亮「強流出」。幣其實沒有離開交易所。

做法：把公告的地址當成交易所的一部分。每天「公告地址的餘額變化」加回資料源的淨流量：
  修正後的淨流量 = 資料源的淨流量 + 公告地址當天的餘額變化
搬進新地址（資料源記成流出）會被抵掉；之後從新地址搬回熱錢包（資料源會記成流入）也會被抵掉；新地址之間互轉不影響。
只收「交易所官方帳號公告、地址可以在鏈上對到」的搬移（SETS），不做自動偵測：真的大量提幣也是單日尖峰，自動扣會把真事件扣掉。

資料源之後如果把新地址歸回去（追溯修正），同一筆就不能再扣一次：拿搬最多的那一天當檢查，
資料源那天的流出（或流入）已經小於搬移量的 9 成，就整組停用（狀態 restated）。

鏈上資料：mempool.space（每個地址一到數次請求）。抓不到就用 data/exch_moves.json 裡上次算好的每日數字；每日流程會提交這個檔。
本機看結果：python3 pipeline/exch_moves.py（會抓 CoinMetrics 近 60 天和 mempool.space，印出修正前後）。"""
import datetime as dt, json, os, subprocess

SETS = [
    dict(id='binance-2026-12', who='Binance', since='2026-12-06',
         zh='Binance 12/06 公告換冷錢包', en='Binance cold-wallet migration announced Dec 6',
         url='https://x.com/binance/status/2129417642910142687',
         addrs=['bc1qa49ctl3tejed67xq7var6vvfjq6cfr54ady55w', 'bc1q3rmpl50ppalxsd7szg6w3wyu00s6e0c0wme6mz', 'bc1qa48crqszqflx93ytzhwwr5lnkkjzaq9qg37mdd',
                'bc1qjvwl8s36vpd22m7sxjfg7pencmfatspst4tpe5', 'bc1q70wy90qqr4vh5js7mkull8t27uagvdhxvmaejh', 'bc1qhauqjz4wae4tr4f52pjze5fwsfvq44lm4ajr8y',
                'bc1qnpzv8j5q0m05s8axksa8z56mgr8h4crgpqz5mc', 'bc1qthemhrvrfjprg8jgnph2pxvxl2phkznf3t77ph', 'bc1qufj6y9n2l7r738n53gydte9j65qar6ja06m33m',
                'bc1qvymnhqx5r0w26yklqurxwkf2p34sagtlnnpnkr']),
]
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'exch_moves.json')
MINBTC, PAGES = 1.0, 40   # 一天變化不到 1 顆不理；每個地址最多翻 40 頁（1,000 筆）
ERR = []                  # 這次沒抓到鏈上資料的組（collect.py 會記進 errors；有快取就照用，但新的一批搬移會漏）


def _get(url):
    out = subprocess.run(['curl', '-sS', '--max-time', '30', url], capture_output=True, text=True).stdout
    return json.loads(out)


def _txs(addr, since):
    """這個地址 since 那天以後已確認的交易（mempool.space 每頁 25 筆，從新到舊）"""
    t0 = dt.datetime.fromisoformat(since).replace(tzinfo=dt.timezone.utc).timestamp(); out, last = [], None
    for _ in range(PAGES):
        page = _get('https://mempool.space/api/address/%s/txs%s' % (addr, '/chain/' + last if last else ''))
        if not isinstance(page, list): raise ValueError('mempool.space: %s' % str(page)[:80])
        conf = [t for t in page if (t.get('status') or {}).get('confirmed')]
        out += conf
        if len(conf) < 25 or min(t['status']['block_time'] for t in conf) < t0: break
        last = conf[-1]['txid']
    return [t for t in out if t['status']['block_time'] >= t0]


def day_delta(s):
    """{日期: 這組地址當天的餘額變化（顆）}：收進 − 轉出，組內互轉自動抵掉"""
    A = set(s['addrs']); seen, D = set(), {}
    for a in s['addrs']:
        for t in _txs(a, s['since']):
            if t['txid'] in seen: continue
            seen.add(t['txid'])
            v = sum(o['value'] for o in t['vout'] if o.get('scriptpubkey_address') in A) - sum(i['prevout']['value'] for i in t['vin'] if (i.get('prevout') or {}).get('scriptpubkey_address') in A)
            d = dt.datetime.fromtimestamp(t['status']['block_time'], dt.timezone.utc).date().isoformat()
            D[d] = D.get(d, 0) + v
    return {d: round(v / 1e8, 2) for d, v in sorted(D.items())}


def _load():
    try: return json.load(open(CACHE, encoding='utf-8'))
    except Exception: return {}


def apply(cmj, last, fetch=True, save=True):
    """把公告地址的每日餘額變化併進 cmj 的 FlowInExNtv／FlowOutExNtv（就地改）。回傳給卡片用的摘要；什麼都沒扣回傳 None。"""
    C = _load(); by = {x['time'][:10]: x for x in cmj if x.get('FlowInExNtv') and x.get('FlowOutExNtv')}; res = []
    for s in SETS:
        c = C.get(s['id']) or {}; days = dict(c.get('days') or {}); src = 'cache'
        if fetch:
            try:
                new = day_delta(s); today = dt.datetime.now(dt.timezone.utc).date().isoformat()
                days.update({d: v for d, v in new.items() if d < today}); src = 'mempool.space'   # 今天還沒收完的不存
                for d in [d for d in days if d >= s['since'] and d < today and d not in new]: days.pop(d)   # 重抓之後沒有的日子（鏈重組之類）拿掉
            except Exception as e: ERR.append('%s: %s' % (s['id'], e)); print('exch_moves %s fetch failed, using cache: %s' % (s['id'], e))
        use = {d: v for d, v in days.items() if d <= last and abs(v) >= MINBTC and d in by}
        st = 'none'
        if use:
            cd = max(use, key=lambda d: abs(use[d])); cv = use[cd]; r = by[cd]
            have = float(r['FlowOutExNtv'] if cv > 0 else r['FlowInExNtv'])
            st = 'restated' if have < abs(cv) * .9 else 'applied'   # 資料源已經把這筆拿掉（把新地址歸回去了）就不再扣
        if st == 'applied':
            for d, v in use.items():
                r = by[d]; i_, o_ = float(r['FlowInExNtv']), float(r['FlowOutExNtv'])
                if v > 0: o_ -= v
                else: i_ += v
                if o_ < 0: i_, o_ = i_ - o_, 0.0
                if i_ < 0: i_, o_ = 0.0, o_ - i_
                r['FlowInExNtv'], r['FlowOutExNtv'] = repr(i_), repr(o_)
            res.append(dict(id=s['id'], who=s['who'], zh=s['zh'], en=s['en'], url=s['url'], days=sorted(use.items()), total=round(sum(use.values())), first=min(use), latest=max(use)))
        C[s['id']] = dict(who=s['who'], url=s['url'], days=dict(sorted(days.items())), status=st, src=src, checked=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M'),
                          note='公告地址每天的餘額變化（顆）；pipeline/exch_moves.py 把它加回 CoinMetrics 的交易所淨流量。status：applied 有扣、restated 資料源已自己修正所以停用、none 沒有可扣的')
        print('exch_moves', s['id'], st, src, sorted(use.items())[-5:])
    if save:
        try:
            with open(CACHE, 'w', encoding='utf-8') as f: json.dump(C, f, ensure_ascii=False, indent=1); f.write('\n')
        except Exception as e: print('exch_moves cache not saved:', e)
    if not res: return None
    D = {}
    for x in res:
        for d, v in x['days']: D[d] = D.get(d, 0) + v
    return dict(sets=[{k: v for k, v in x.items() if k != 'days'} for x in res], days=sorted(D.items()), total=round(sum(D.values())), latest=max(D),
                note='交易所公告的內部搬移：公告地址當天的餘額變化（顆，mempool.space）已加回交易所淨流量；資料源把新地址歸回去之後自動停用')


def summ(m, last, n):
    """最近 n 天（到 last 為止）加回了多少顆"""
    if not m: return 0
    t1 = dt.date.fromisoformat(last); t0 = t1 - dt.timedelta(days=n - 1)
    return round(sum(v for d, v in m['days'] if t0 <= dt.date.fromisoformat(d) <= t1))


if __name__ == '__main__':
    start = (dt.date.today() - dt.timedelta(days=70)).isoformat()
    cmj = _get('https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=SplyExNtv,FlowInExNtv,FlowOutExNtv&frequency=1d&start_time=%s&page_size=1000' % start)['data']
    cmj = [x for x in cmj if x.get('FlowInExNtv') and x.get('FlowOutExNtv')]; last = cmj[-1]['time'][:10]
    net = lambda rows: [float(x['FlowInExNtv']) - float(x['FlowOutExNtv']) for x in rows]
    raw = net(cmj); m = apply(cmj, last, save=False); adj = net(cmj)
    print('last', last, '| 1d raw %.0f adj %.0f | 7d raw %.0f adj %.0f | 30d raw %.0f adj %.0f' % (raw[-1], adj[-1], sum(raw[-7:]), sum(adj[-7:]), sum(raw[-30:]), sum(adj[-30:])))
    print(json.dumps(m, ensure_ascii=False)[:600])
