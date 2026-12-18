# -*- coding: utf-8 -*-
"""長期持有者已實現虧損：扣掉單一區塊的大額批次，只留「很多人一起賠」的部分（2026-12-09 使用者「加分散版」）。

起因：12/08 長期持有者單日虧損 28 億美元，九成集中在 134 個區塊裡的 15 個（託管機構把 2025 年買的幣批次搬到新的多簽地址、或掃進交易用錢包），
一般區塊每個只有約 110 萬美元；12/03–12/05 暴跌那幾天，一般區塊是平常的 8–11 倍，那才是很多人一起賣。

做法（Bitview 逐區塊的 lth_realized_loss，height 索引）：
- 每天的基準＝前後 W 天（不含當天）每天「區塊中位數」的中位數（近似前後 W 天所有區塊的中位數，回測高點幾乎一樣）。
- 單一區塊超過 max(M × max(基準, 當天區塊中位數), FL × 當天市值) 的部分算「大額批次」，扣掉。只用前後的基準時，暴跌日（很多區塊一起變大）
  會被扣掉大半；加上當天自己的中位數後，12/03 留 23.5 億（原始 30 億），12/08 只留 8.1 億（原始 28 億），2023/03/30 搬家 61 億只留 0.3 億。
- 回測（2017 起，見 memory lth-loss-batch-backtest）：只看集中度分不出搬家和賣（2022 年 Celsius、3AC 被迫拋售也集中在少數區塊），
  所以這不是排除規則，是另一個讀法：「很多持有者同時認賠」有多兇。扣掉之後 2023/04、2023/08 那種搬家假高點只剩 2–3 bp，
  2018/11、2020/03、2022/06、2022/11 和現在都還在；拿來預測之後漲跌，和原始的差不多（好壞參半），只作讀值。
快取在 coc_cache/lth_blocks.json：每天 [當天合計, 區塊中位數, 大額批次]，每天只重抓最近 REDO 天的區塊（前後 W 天的基準會跟著新資料變）。"""
import datetime as dt
import json
import os
import statistics as S
import time
import urllib.request

API = 'https://bitview.space/api/series/%s/%s'
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coc_cache', 'lth_blocks.json')
FROM = '2015-01-01'
M, W, FL = 20, 7, 2e-6
STEP, REDO = 40000, 21   # Bitview 一次最多約 4 萬個值
D0 = dt.date(2009, 1, 1)   # Bitview day1 索引 0 是 2009-01-01


def _j(u):
    err = None
    for k in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'daybreak'}), timeout=90))
        except Exception as e: err = e; time.sleep(3 + 4 * k)
    raise RuntimeError('%s：%s' % (u, err))


def _load():
    try: return json.load(open(CACHE)).get('days') or {}
    except Exception: return {}


def refresh(mcap):
    """mcap：{日期: 市值美元}。回傳 {日期: (當天合計, 大額批次)}；抓不到就用快取（呼叫端記錯誤）。"""
    C = _load()
    fh = _j(API % ('first_height', 'day1') + '?start=0')
    H = [((D0 + dt.timedelta(fh['start'] + k)).isoformat(), h) for k, h in enumerate(fh['data']) if h is not None]
    rng = [(H[i][0], H[i][1], H[i + 1][1]) for i in range(len(H) - 1) if H[i][0] >= FROM]   # 最後一天還沒過完、沒有下一天的起點，不算
    # 2026-12-18：每日流程 00:1x UTC 跑時，Bitview 常常已經有昨天的日數字、但下一天的 first_height 還沒出來，昨天就被漏掉，
    #   分散版因為最後一天對不上整段不畫（12/17 長期持有者單日 53.6 億、85% 是大額批次，首頁寫稿時剛好沒有分散版）。
    #   最後一天在 UTC 已經過完時，終點改用 Bitview 逐區塊序列目前的最後一個區塊；之後幾次執行會重算最近 REDO 天，補齊漏掉的區塊
    if H and H[-1][0] >= FROM and H[-1][0] < dt.datetime.now(dt.timezone.utc).date().isoformat():
        tail = _j(API % ('lth_realized_loss', 'height') + '?start=%d' % H[-1][1]).get('data') or []
        if len(tail) >= 100: rng.append((H[-1][0], H[-1][1], H[-1][1] + len(tail)))
    if not rng: raise RuntimeError('Bitview first_height 沒有資料')
    old = sorted(C); st = (dt.date.fromisoformat(old[-1]) - dt.timedelta(REDO)).isoformat() if old and old[0] <= FROM else FROM
    todo = [r for r in rng if r[0] >= st]
    a, b = todo[0][1], todo[-1][2]; blk = []
    for s in range(a, b, STEP):
        blk += _j(API % ('lth_realized_loss', 'height') + '?start=%d&end=%d' % (s, min(b, s + STEP)))['data']
    if len(blk) != b - a: raise RuntimeError('Bitview 逐區塊資料長度不對（%d / %d）' % (len(blk), b - a))
    BL = {}
    for d, h1, h2 in todo:
        v = [x or 0 for x in blk[h1 - a:h2 - a]]
        if v: BL[d] = v; C[d] = [sum(v), S.median(v), C.get(d, [0, 0, 0])[2]]
    K = sorted(C)
    ix = {d: i for i, d in enumerate(K)}
    for d, v in BL.items():
        j = ix[d]; nb = [C[K[k]][1] for k in range(max(0, j - W), min(len(K), j + W + 1)) if k != j]
        cap = max(M * max(S.median(nb) if nb else 0, C[d][1]), FL * (mcap.get(d) or 0))   # 當天自己的區塊中位數也算進來：很多人一起賣的日子一般區塊都變大，門檻跟著拉高
        C[d][2] = sum(max(0, x - cap) for x in v)
    C = {d: [round(x) for x in C[d]] for d in K}
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE, 'w') as f:
        f.write('{"fetched_utc": "%s", "source": "https://bitview.space/api/series/lth_realized_loss/height", "cols": ["total_usd", "median_block_usd", "batch_usd"], "days": {\n' % dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'))
        f.write(',\n'.join('"%s": %s' % (d, json.dumps(C[d])) for d in K)); f.write('\n}}\n')
    return {d: (C[d][0], C[d][2]) for d in K}


def cached():
    return {d: (v[0], v[2]) for d, v in _load().items()}
