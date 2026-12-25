# -*- coding: utf-8 -*-
"""交易所自己公告的內部搬移（換冷錢包）：資料源還沒把新地址算進交易所之前，把它補回去。

2026-12-08（使用者：「修交易所餘額」）。12/06 Binance 在 X 公告 10 個新的冷錢包地址、分批把幣搬過去；當天 9 個地址收進約 34 萬顆。
CoinMetrics 社群版還沒把新地址歸給 Binance，12/06 記成流出 369,377 顆（平常一天 1–8 萬），
網站的交易所餘額（流量推算）7 天變成 −12%、看法從偏空翻成偏多，淨流量卡 30 天合計掉到近 4 年最低、亮「強流出」。幣其實沒有離開交易所。

做法：把公告的地址當成交易所的一部分。每天「公告地址的餘額變化」加回資料源的淨流量：
  修正後的淨流量 = 資料源的淨流量 + 公告地址當天的餘額變化
搬進新地址（資料源記成流出）會被抵掉；之後從新地址搬回熱錢包（資料源會記成流入）也會被抵掉；新地址之間互轉不影響。
只收「交易所官方帳號公告、地址可以在鏈上對到」的搬移（SETS；2026-12-15 起也收鏈上直接連到公告地址或交易所冷錢包的新地址，見 binance-2026-12b），不做自動偵測：真的大量提幣也是單日尖峰，自動扣會把真事件扣掉。

資料源之後如果把新地址歸回去（追溯修正），同一筆就不能再扣一次：拿搬最多的那一天當檢查，
資料源那天的流出（或流入）已經小於搬移量的 9 成，就整組停用（狀態 restated）。

2026-12-08 同一天第二批（使用者：「也扣掉」）：Bitview 的幣齡類讀數也含這筆搬移（長期持有者供給單日 −36.6 萬顆、5 年以上的幣已實現虧損 17.7 億美元幾乎全是它）。
多查每一批幣原本的建立日期和搬移當下的價格（_lots，存在快取的 lots），用來修 Bitview 數列（fix_bv）、bitcoin-data 的 URPD（fix_urpd）、
長短期持有者籌碼分布（fix_cohort）和籌碼集中度（fix_conc）。驗算：照每一批算出來的 5 年以上已實現虧損 17.3 億美元、銷毀幣天數 6.86 億，Bitview 當天是 17.7 億、7.54 億。

鏈上資料：mempool.space（每個地址一到數次請求）。抓不到就用 data/exch_moves.json 裡上次算好的每日數字；每日流程會提交這個檔。
本機看結果：python3 pipeline/exch_moves.py（會抓 CoinMetrics 近 60 天和 mempool.space，印出修正前後）。"""
import datetime as dt, json, os, subprocess, time

SETS = [
    dict(id='binance-2026-12', who='Binance', since='2026-12-06',
         zh='Binance 12/06 公告換冷錢包', en='Binance cold-wallet migration announced Dec 6',
         url='https://x.com/binance/status/2129417642910142687',
         addrs=['bc1qa49ctl3tejed67xq7var6vvfjq6cfr54ady55w', 'bc1q3rmpl50ppalxsd7szg6w3wyu00s6e0c0wme6mz', 'bc1qa48crqszqflx93ytzhwwr5lnkkjzaq9qg37mdd',
                'bc1qjvwl8s36vpd22m7sxjfg7pencmfatspst4tpe5', 'bc1q70wy90qqr4vh5js7mkull8t27uagvdhxvmaejh', 'bc1qhauqjz4wae4tr4f52pjze5fwsfvq44lm4ajr8y',
                'bc1qnpzv8j5q0m05s8axksa8z56mgr8h4crgpqz5mc', 'bc1qthemhrvrfjprg8jgnph2pxvxl2phkznf3t77ph', 'bc1qufj6y9n2l7r738n53gydte9j65qar6ja06m33m',
                'bc1qvymnhqx5r0w26yklqurxwkf2p34sagtlnnpnkr']),
    # 2026-12-15 使用者：「好，扣掉」。12/11 11:32（區塊 979677）Binance 的老冷錢包 3M219KR5…（連同幾個 Binance 的 3 開頭地址）四筆共轉出 185,902 顆到下面兩個新地址，
    #   CoinMetrics 記成流出 −187,208（12/11）。地址沒有公告，但鏈上對得到：bc1qa3zz79… 只從 Binance 的冷錢包收幣，12/12 把 2 萬顆轉進上面那組公告地址之一（bc1qufj6y…，
    #   tx f8b323f3…），其餘轉給 bc1q5kvqgze3…（現在 10 萬顆）和幾個 CoinMetrics 已認得的地址（所以 12/12 記成流入 +87,274，加回之後約 +1,400）。
    #   規則因此放寬一點：公告的地址，或鏈上直接和公告地址／交易所冷錢包互轉、對得到的新地址，才放進 SETS；只有第三方說法的（Upbit）照舊放 PEND
    dict(id='binance-2026-12b', who='Binance', since='2026-12-11',
         zh='Binance 12/11 第二批換冷錢包', en="Binance's second cold-wallet batch on Dec 11",
         url='https://mempool.space/tx/f8b323f31a10b8023ea392eb489716bcbcdd9d7c039aa45299373a237a3f5142',
         addrs=['bc1qa3zz79vvex6qztn3euqldw5xnwgyfjnut4926r', 'bc1q5kvqgze3ryd78xw0txfluk8qpk4yklfrzag2wd']),
]
# 2026-12-12 Codex 檢視 03：交易所沒公布地址、只有第三方追到的搬移（「待核對」）。SETS 的做法要官方公布、鏈上對得到的地址，這裡的不能扣，
#   也不拿兩個來源相近的數字直接相減（交易所淨流出 206,131 和 Upbit 200,940 是不同口徑）。只做兩件事：
#   1. 交易所餘額、淨流量兩張卡在 window 天內不表態（leans.py：讀數照列，標「搬移待核對」，不算進多空統計）；
#   2. cards 裡的卡在「這是什麼」最後加一句資料說明（next/build.py _pend_note）。有了官方地址就搬進 SETS，這裡刪掉。
#   cards＝12/10 單日跳動對得上的卡：交易所兩張、老幣移動、賣出的幣平均放幾天（2026-12-25 補）、各幣齡損益、老幣獲利、VDD 倍數、SOPR（長期持有者）、長期持有者虧損三張
PEND = [
    dict(id='upbit-2026-12', who='Upbit', date='2026-12-10', btc=200940, window=30,
         zh='Upbit 12/10 的內部搬移', en="Upbit's internal transfer on Dec 10",
         src='Galaxy Research 2026-12-11', url='https://www.galaxy.com/insights/research/bitcoin-post-quantum-address-migration',
         cards=['exch', 'exflow', 'oldc', 'dorm', 'agepl', 'oldpl', 'vddm', 'soprf', 'lthrl', 'lthpk', 'lthvs']),
]
def pending(date, card=None):
    """date 當天還在 window 內的待核對搬移（card 給了就只回影響這張卡的）"""
    if not date: return []
    d = dt.date.fromisoformat(date[:10])
    return [p for p in PEND if 0 <= (d - dt.date.fromisoformat(p['date'])).days < p['window'] and (card is None or card in p['cards'])]


CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'exch_moves.json')
MINBTC, PAGES = 1.0, 40   # 一天變化不到 1 顆不理；每個地址最多翻 40 頁（1,000 筆）
STATE = {}                # apply() 跑完後每組的 {days, lots}，fix_bv 用（沒先跑 apply 就讀快取）
ERR = []                  # 這次沒抓到鏈上資料的組（collect.py 會記進 errors；有快取就照用，但新的一批搬移會漏）


def _get(url):
    out = subprocess.run(['curl', '-sS', '--max-time', '30', '-H', 'User-Agent: curl', url], capture_output=True, text=True).stdout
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


def _scan(s):
    """回傳 ({日期: 這組地址當天的餘額變化（顆）}, {日期: [從組外收進來的交易]})。餘額變化＝收進 − 轉出，組內互轉自動抵掉"""
    A = set(s['addrs']); seen, D, T = set(), {}, {}
    B = {a: 0 for a in s['addrs']}; SP = set()   # 2026-12-21 每個地址的餘額、有沒有花過（花過公鑰就露出，剩下的幣又算曝險；qexp「誰在搬」視圖用）
    for a in s['addrs']:
        for t in _txs(a, s['since']):
            if t['txid'] in seen: continue
            seen.add(t['txid'])
            v = sum(o['value'] for o in t['vout'] if o.get('scriptpubkey_address') in A) - sum(i['prevout']['value'] for i in t['vin'] if (i.get('prevout') or {}).get('scriptpubkey_address') in A)
            for o in t['vout']:
                if o.get('scriptpubkey_address') in A: B[o['scriptpubkey_address']] += o['value']
            for i in t['vin']:
                x = (i.get('prevout') or {}).get('scriptpubkey_address')
                if x in A: B[x] -= i['prevout']['value']; SP.add(x)
            d = dt.datetime.fromtimestamp(t['status']['block_time'], dt.timezone.utc).date().isoformat()
            D[d] = D.get(d, 0) + v
            if v > 0: T.setdefault(d, []).append(t)
    s['_bal'] = dict(held=round(sum(B.values()) / 1e8, 2), reexp=round(sum(v for a, v in B.items() if a in SP) / 1e8, 2))   # reexp＝花過的地址裡還剩的幣（公鑰已露出）
    return {d: round(v / 1e8, 2) for d, v in sorted(D.items())}, T


def day_delta(s): return _scan(s)[0]


def _px_at(ts):
    """那一分鐘的美元價：Binance 1 分鐘線收盤（公開行情端點）→ Coinbase 1 分鐘線 → mempool.space 的小時價。
    2026-12-08：一開始只用小時價，12/06 有 20 萬顆的搬移價其實在 45,9xx，被放進 46,000 那一格；籌碼分布每 2,000 美元一格，價格要準到分鐘"""
    m = ts // 60 * 60; iso = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    for f in (lambda: float(_get('https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1m&startTime=%d&limit=1' % (m * 1000))[0][4]),
              lambda: float(_get('https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=60&start=%s&end=%s' % (iso(m), iso(m + 60)))[-1][4]),
              lambda: float(_get('https://mempool.space/api/v1/historical-price?currency=USD&timestamp=%d' % ts)['prices'][0]['USD'])):
        try:
            v = f()
            if v > 0: return v
        except Exception: pass
    return None


def _lots(s, txs):
    """一天裡搬進來的每一批幣：[[原本那顆幣建立的日期, 顆數, 搬移當下的價格], …]（同日期同價格併在一起）。
    建立日期查每個輸入的上一筆交易（mempool.space /tx/<id>/status），價格查搬移那個小時的美元價（/v1/historical-price）；
    給 fix_bv 算幣齡、成本和這筆搬移被記成的已實現獲利／虧損。"""
    A = set(s['addrs']); when, agg = {}, {}
    for t in txs:
        bt = t['status']['block_time']
        px = _px_at(bt)
        for i in t['vin']:
            if (i.get('prevout') or {}).get('scriptpubkey_address') in A: continue
            if i['txid'] not in when:
                for k in range(3):
                    try: when[i['txid']] = _get('https://mempool.space/api/tx/%s/status' % i['txid'])['block_time']; break
                    except Exception:
                        if k == 2: raise
                        time.sleep(2)
                time.sleep(.12)
            c = dt.datetime.fromtimestamp(when[i['txid']], dt.timezone.utc).date().isoformat()
            agg[(c, px)] = agg.get((c, px), 0) + i['prevout']['value']
    return [[c, round(v / 1e8, 4), px] for (c, px), v in sorted(agg.items(), key=lambda x: (x[0][0], x[0][1] or 0)) if v >= 1e4]


_sig = lambda txs: 'v2:%d:%d' % (len(txs), sum(sum(i['prevout']['value'] for i in t['vin']) for t in txs))   # v2＝搬移價改用分鐘價（舊快取會重查一次）


def _load():
    try: return json.load(open(CACHE, encoding='utf-8'))
    except Exception: return {}


def refresh(fetch=True, save=True):
    """抓公告地址的鏈上資料（每日餘額變化＋每一批幣的剖面），更新 STATE 和快取檔。一次執行只抓一次；抓不到就用快取"""
    if STATE.get('_done'): return STATE
    C = _load()
    for s in SETS:
        c = C.get(s['id']) or {}; days = dict(c.get('days') or {}); lots = dict(c.get('lots') or {}); src = 'cache'
        if fetch:
            try:
                new, intx = _scan(s); today = dt.datetime.now(dt.timezone.utc).date().isoformat()
                days.update({d: v for d, v in new.items() if d < today}); src = 'mempool.space'   # 今天還沒收完的不存
                for d in [d for d in days if d >= s['since'] and d < today and d not in new]: days.pop(d)   # 重抓之後沒有的日子（鏈重組之類）拿掉
                for d, txs in intx.items():   # 幣齡剖面：那天收進來的交易有變才重查（每個輸入要查一次上一筆交易）
                    if d >= today or abs(new.get(d, 0)) < MINBTC or (lots.get(d) or {}).get('sig') == _sig(txs): continue
                    try: lots[d] = dict(sig=_sig(txs), rows=_lots(s, txs))
                    except Exception as e: ERR.append('%s lots %s: %s' % (s['id'], d, e))
            except Exception as e: ERR.append('%s: %s' % (s['id'], e)); print('exch_moves %s fetch failed, using cache: %s' % (s['id'], e))
        STATE[s['id']] = dict(set=s, days=dict(sorted(days.items())), lots=dict(sorted(lots.items())), src=src)
        if src != 'cache' and s.get('_bal'): c = dict(c, bal=s['_bal'])
        C[s['id']] = dict(c, who=s['who'], url=s['url'], days=STATE[s['id']]['days'], lots=STATE[s['id']]['lots'], src=src, checked=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M'),
                          note='days＝公告地址每天的餘額變化（顆），pipeline/exch_moves.py 把它加回 CoinMetrics 的交易所淨流量；status：applied 有扣、restated 資料源已自己修正所以停用、none 沒有可扣的。lots＝每天搬進來的每一批 [原本建立日期, 顆數, 搬移當下美元價]，fix_bv 用它修正 Bitview 的幣齡類數列。bal＝這組地址現在的餘額 held，其中 reexp 在已經花過的地址裡（公鑰已露出）')
    STATE['_done'] = True
    if save: _save(C)
    return STATE


def _save(C):
    try:
        with open(CACHE, 'w', encoding='utf-8') as f: json.dump(C, f, ensure_ascii=False, indent=1); f.write('\n')
    except Exception as e: print('exch_moves cache not saved:', e)


def _sets(): return [v for k, v in refresh(fetch=False, save=False).items() if k != '_done'] if not STATE.get('_done') else [v for k, v in STATE.items() if k != '_done']


def apply(cmj, last, fetch=True, save=True):
    """把公告地址的每日餘額變化併進 cmj 的 FlowInExNtv／FlowOutExNtv（就地改）。回傳給卡片用的摘要；什麼都沒扣回傳 None。"""
    refresh(fetch, save); C = _load() if save else {}
    by = {x['time'][:10]: x for x in cmj if x.get('FlowInExNtv') and x.get('FlowOutExNtv')}; res = []
    for st_ in _sets():
        s, days = st_['set'], st_['days']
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
        if s['id'] in C: C[s['id']]['status'] = st
        print('exch_moves', s['id'], st, st_.get('src'), sorted(use.items())[-5:])
    if save and C: _save(C)
    if not res: return None
    D = {}
    for x in res:
        for d, v in x['days']: D[d] = D.get(d, 0) + v
    return dict(sets=[{k: v for k, v in x.items() if k != 'days'} for x in res], days=sorted(D.items()), total=round(sum(D.values())), latest=max(D),
                note='交易所公告的內部搬移：公告地址當天的餘額變化（顆，mempool.space）已加回交易所淨流量；資料源把新地址歸回去之後自動停用')


def _held(st, d):
    """到 d 這天為止搬進來的每一批 [(原本建立日期, 還留著的顆數, 搬移價, 搬移日)]：公告地址之後把幣轉走（餘額低於搬進來的量）就按比例縮"""
    lots = [(c, b, pm, d0) for d0, x in st['lots'].items() if d0 <= d for c, b, pm in (x.get('rows') or []) if pm]
    q = sum(b for _, b, _, _ in lots)
    if not q: return []
    h = max(0.0, min(1.0, sum(v for dd, v in st['days'].items() if dd <= d) / q))
    return [(c, b * h, pm, d0) for c, b, pm, d0 in lots] if h > 0 else []


LTH_D, M1_D = 155, 30                                   # 長短期持有者的分界、「一個月內」的天數
AGE_D = (30.44, 182.6, 365.25, 730.5, 1826.25)          # Bitview 已實現損益的 6 個幣齡組（bitview.AGE_G）：1 個月內、1–6 個月、6–12 個月、1–2 年、2–5 年、5 年以上


def fix_bv(BV, last):
    """把公告的內部搬移從 Bitview 的幣齡類數列裡拿掉（就地改 BV＝bitview.cols() 的結果）。回傳摘要，沒有東西可修回傳 None。

    Bitview 逐筆 UTXO、不認實體：交易所把舊幣搬到新地址，會被記成「長期持有者賣出、短期持有者買進」，
    幣齡歸零、成本改成搬移當下的價格，還記一筆已實現獲利或虧損。用 _lots 查到的每一批（原本建立日期、顆數、搬移價）反過來修：
    - 長短期持有者供給（lths、sths）：搬移後 155 天內，把這些幣算回長期（155 天後 Bitview 自己會把它們算回長期）。
    - 短期／長期持有者成本（sth、lth）：已實現市值扣掉（加回）這些幣再除以修正後的供給；NUPL（snupl、lnupl）照成本重算。
    - 短期持有者獲利供給佔比（sthp）：搬移價低於當天收盤的那幾批原本被算成「短期、獲利」，拿掉。
    - 搬移當天依幣齡的已實現獲利／虧損（ap1–6、al1–6）、長期持有者已實現虧損（lthrl）、全網已實現虧損（rloss）、銷毀幣天數（cdd）：扣掉這幾批算出來的量。
    - 一個月內換手的已實現市值佔比（cf1m）：搬移後 30 天內扣掉。
    公告地址之後把幣轉走（餘額低於搬進來的量）就按比例少修。搬移前不到 155 天的幣（本來就是短期）不處理。
    沒修的：SOPR、賣方風險比、Dormancy、Liveliness、成本分位線、各幣齡成本線、全體獲利供給（要每天逐筆的花費資料才算得準）。"""
    need = ('px', 'sth', 'lth', 'sths', 'lths')
    if not BV or any(not BV.get(k) for k in need): return None
    D = lambda x: dt.date.fromisoformat(x); px = BV['px']; out = []
    rnd = lambda v: round(v) if v >= 1000 else round(v, 2)
    for st in _sets():
        days = st['days']; lots = {d: [r for r in (x.get('rows') or []) if r[2] and r[0] in px] for d, x in st['lots'].items() if d <= last}
        lots = {d: r for d, r in lots.items() if r}
        if not lots: continue
        allq = {d: sum(r[1] for r in rows) for d, rows in lots.items()}
        def hold(d):   # 公告地址還留著多少比例（搬進來的量當分母）
            bal = sum(v for dd, v in days.items() if dd <= d); q = sum(v for dd, v in allq.items() if dd <= d)
            return max(0.0, min(1.0, bal / q)) if q else 0.0
        first = min(lots); d0s = sorted(lots)
        for d in sorted(x for x in BV['sths'] if first <= x <= last and x in BV['lths'] and x in BV['sth'] and x in BV['lth'] and x in px):
            h = hold(d); q = rc_s = rc_l = pq = q1 = rc1 = pl = 0.0
            for d0 in d0s:
                if d0 > d: break
                age = (D(d) - D(d0)).days
                for c, b, pm in lots[d0]:
                    if (D(d0) - D(c)).days <= LTH_D: continue
                    b *= h
                    if age < LTH_D:
                        q += b; rc_s += b * pm; rc_l += b * px[c]
                        if pm < px[d]: pq += b
                    if age < M1_D: q1 += b; rc1 += b * pm; pl += b * (pm - px[c])
            if q:
                s0, l0 = BV['sths'][d], BV['lths'][d]; s1, l1 = s0 - q, l0 + q
                if s1 <= 0: continue
                BV['sth'][d] = rnd((BV['sth'][d] * s0 - rc_s) / s1); BV['lth'][d] = rnd((BV['lth'][d] * l0 + rc_l) / l1)
                if d in (BV.get('sthp') or {}): BV['sthp'][d] = round(max(0.0, BV['sthp'][d] / 100 * s0 - pq) / s1 * 100, 2)
                if d in (BV.get('snupl') or {}): BV['snupl'][d] = round(1 - BV['sth'][d] / px[d], 4)
                if d in (BV.get('lnupl') or {}): BV['lnupl'][d] = round(1 - BV['lth'][d] / px[d], 4)
                BV['sths'][d], BV['lths'][d] = round(s1), round(l1)
                if q1 and d in (BV.get('cf1m') or {}) and d in (BV.get('rp') or {}):
                    rc = BV['rp'][d] * (s0 + l0)
                    if rc - pl > 0: BV['cf1m'][d] = round(max(0.0, BV['cf1m'][d] / 100 * rc - rc1) / (rc - pl) * 100, 2)
        for d0 in d0s:   # 搬移當天：這幾批被記成的已實現獲利／虧損、銷毀的幣天數
            prof, loss, lthl, cdd = [0.0] * 6, [0.0] * 6, 0.0, 0.0
            for c, b, pm in lots[d0]:
                age = (D(d0) - D(c)).days; g = sum(age >= x for x in AGE_D); v = b * (pm - px[c]); cdd += b * age
                if v > 0: prof[g] += v
                else:
                    loss[g] -= v
                    if age > LTH_D: lthl -= v
            def sub(k, v):
                if v and d0 in (BV.get(k) or {}): BV[k][d0] = max(0, round(BV[k][d0] - v))
            for g in range(6): sub('ap%d' % (g + 1), prof[g]); sub('al%d' % (g + 1), loss[g])
            sub('lthrl', lthl); sub('rloss', sum(loss)); sub('cdd', cdd)
            out.append(dict(id=st['set']['id'], date=d0, btc=round(allq[d0]), cost=round(sum(b * px[c] for c, b, _ in lots[d0]) / allq[d0]), px=round(sum(b * pm for _, b, pm in lots[d0]) / allq[d0]),
                            profit=round(sum(prof)), loss=round(sum(loss)), lth_loss=round(lthl), cdd=round(cdd), back=(D(d0) + dt.timedelta(days=LTH_D)).isoformat()))
    if not out: return None
    print('exch_moves fix_bv', [(o['date'], o['btc'], o['cost'], o['px'], round(o['profit'] / 1e6), round(o['loss'] / 1e6)) for o in out])
    return dict(moves=out, btc=sum(o['btc'] for o in out), latest=max(o['date'] for o in out), back=max(o['back'] for o in out),
                note='交易所公告的內部搬移已從 Bitview 的幣齡類數列拿掉：長短期持有者供給與成本、NUPL、短期持有者獲利供給、搬移當天的已實現獲利／虧損和銷毀幣天數、一個月內換手佔比（pipeline/exch_moves.py fix_bv）；cost＝這批幣原本的平均成本、px＝搬移均價（美元）')


def _all_held(d, px):
    out = []
    for st in _sets(): out += [(px[c], b, pm, d0) for c, b, pm, d0 in _held(st, d) if c in px]
    return out


def fix_urpd(js, px):
    """bitcoin-data 的 URPD（每格 dict：priceLower、priceUpper、btcSupply、pctSupply；就地改）：把搬移的幣從搬移價那一格放回原本成本那一格。回傳搬了幾顆"""
    if not js: return 0
    d = str(js[-1].get('theDate') or '')[:10]; lots = _all_held(d, px) if d else []
    if not lots: return 0
    B = [(float(r['priceLower']), float(r['priceUpper']), r) for r in js]; tot = sum(float(r['btcSupply']) for r in js) or 1; n = 0.0
    find = lambda p: next((r for lo, hi, r in B if lo <= p < hi), None)
    for cost, b, pm, _ in lots:
        a_, z_ = find(pm), find(cost)
        if a_ is None or z_ is None or a_ is z_: continue
        b = min(b, float(a_['btcSupply']))
        for r, v in ((a_, -b), (z_, b)):
            r['btcSupply'] = float(r['btcSupply']) + v
            if r.get('pctSupply') is not None: r['pctSupply'] = float(r['btcSupply']) / tot * 100
        n += b
    return round(n)


def fix_cohort(u, px):
    """Bitview 長短期持有者籌碼分布（bitview.urpd_rows：dict(date, rows=[[價位下緣, STH, LTH]])，就地改）：
    搬移後 155 天內這批幣在「短期、搬移價那一格」，放回「長期、原本成本那一格」；155 天後它們已經是長期，只換格子"""
    if not u or not u.get('rows') or len(u['rows']) < 2: return u
    d = u['date']; lots = _all_held(d, px)
    if not lots: return u
    w = u['rows'][1][0] - u['rows'][0][0]; R = {r[0]: r for r in u['rows']}
    for cost, b, pm, d0 in lots:
        a_, z_ = R.get(int(pm // w * w)), R.get(int(cost // w * w)); j = 1 if (dt.date.fromisoformat(d) - dt.date.fromisoformat(d0)).days < LTH_D else 2
        if a_ is None or z_ is None: continue
        b = min(b, a_[j]); a_[j] -= b; z_[2] += b
    for r in u['rows']: r[1], r[2] = round(r[1]), round(r[2])
    return u


def fix_conc(rows, one, px, sup):
    """籌碼集中度（bitview.conc_rows：rows=[[日期, 收盤, ±5% %, ±10% %]]、one＝最新一天明細）：搬移價落在收盤 ±5%／±10% 內的那幾批拿掉，原本成本落在裡面的加回。
    回傳修好的 (rows, one)，不動快取檔。sup＝{日期: 流通量}"""
    first = min((d0 for st in _sets() for d0 in st['lots']), default=None)
    if not first or not rows: return rows, one
    out = []
    for r in rows:
        d, c = r[0], r[1]; lots = _all_held(d, px) if d >= first and sup.get(d) else []
        if not lots: out.append(r); continue
        f = lambda k: sum(b * ((c * (1 - k) <= cost <= c * (1 + k)) - (c * (1 - k) <= pm <= c * (1 + k))) for cost, b, pm, _ in lots)
        d5, d10 = f(.05), f(.10); r2 = [d, c, round(max(0.0, r[2] + d5 / sup[d] * 100), 2), round(max(0.0, r[3] + d10 / sup[d] * 100), 2)] + list(r[4:])
        out.append(r2)
        if one and one.get('date') == d: one = dict(one, c5=r2[2], c10=r2[3], btc5=round(one.get('btc5', 0) + d5), raw_c5=r[2])
    return out, one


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
