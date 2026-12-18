"""市場階段佐證燈號的走勢圖資料與第 6 盞燈（2026-10-14 使用者要求）。
只作讀值、不參與 P23 判定；collect.py 在 G4c 呼叫，不另打 API（沿用 CoinMetrics 與 bitcoin-data 已抓的序列）。
x 一律為 1970-01-01 起的天數（頁面 JS 轉回日期）；序列每 STEP 天取一點，最後一點一定保留。"""
import bisect, datetime as dt, math, statistics

EP = dt.date(1970, 1, 1)
YEARS, STEP, AHEAD, PROJ_MAX = 3, 3, 120, 365
dn = lambda s: (dt.date.fromisoformat(s) - EP).days
ds = lambda n: (EP + dt.timedelta(days=n)).isoformat()


def thin(rows, step=STEP):
    return rows[::-1][::step][::-1]


def thin_recent(rows, step=STEP, keep=400):
    """2026-12-12（D1，next/daily1.py）：有每日值的圖，最近 keep 天每天都留（每日淡線才看得出每天），更早的照 thin 抽稀"""
    if not rows: return rows
    cut = rows[-1][0] - keep; old = [r for r in rows if r[0] < cut]
    return thin(old, step) + [r for r in rows if r[0] >= cut]


def _at_or_before(dates, t):   # 以日期回推（資料缺日時不以列位置代替）；沒有回傳 None
    b = bisect.bisect_right(dates, t) - 1
    return b if b >= 0 else None


def tmm_light(sth, tmm, src='bitcoin-data，晚約 7 天'):
    """第 6 盞：短期持有者成本 vs 真實市場均價（兩條同一家同日比較，不跨資料商相減；2026-11-04 起是 Bitview，失敗時退回 bitcoin-data）。"""
    cd = sorted(set(sth) & set(tmm))
    if len(cd) < 31: return None
    d = cd[-1]; s0, t0 = sth[d], tmm[d]
    return dict(id='tmm', label='短期持有者成本 vs 真實市場均價', ok=s0 > t0, value=round((s0 / t0 - 1) * 100, 2), unit='%',
                cond=f'短期持有者成本高於真實市場均價（{src}）', src=src.split('，')[0], date=d, est=_cross(sth, tmm, cd))


def _cross(sth, tmm, cd):
    """以近 30 日的速度線性外推兩條線何時交叉。只是讀值：前提是速度不變，價格跌破短期持有者成本時成本線就不再上升。"""
    d = cd[-1]; j = _at_or_before(cd, (dt.date.fromisoformat(d) - dt.timedelta(days=30)).isoformat())
    if j is None: return None
    n = (dt.date.fromisoformat(d) - dt.date.fromisoformat(cd[j])).days or 1
    a, b = (sth[d] - sth[cd[j]]) / n, (tmm[d] - tmm[cd[j]]) / n   # 每天變化（美元）
    gap = tmm[d] - sth[d]
    out = dict(sth_per_day=round(a, 1), tmm_per_day=round(b, 1), basis_days=n, direction='up' if gap > 0 else 'down')
    rel = a - b if gap > 0 else b - a
    if rel <= 0: return dict(out, days=None)   # 以目前速度不會交叉
    days = abs(gap) / rel
    if days > PROJ_MAX: return dict(out, days=None)
    days = round(days)
    return dict(out, days=days, date=ds(dn(d) + days), sth_at=round(sth[d] + a * days), tmm_at=round(tmm[d] + b * days))


def build(mv, ex, sth, tmm, last, src='bitcoin-data'):
    """mv：CoinMetrics (date, price, mvrv, mktcap, supply)；ex：(date, 交易所供給)；sth、tmm：{date: 美元}（src 那一家，2026-11-04 起是 Bitview）。"""
    d = [x[0] for x in mv]; p = [x[1] for x in mv]; m = [x[2] for x in mv]; rc = [x[3] / x[2] for x in mv]
    start = (dt.date.fromisoformat(d[-1]) - dt.timedelta(days=365 * YEARS)).isoformat(); i0 = bisect.bisect_left(d, start)
    V = dict(start=start, step=STEP, source=f'價格與 MVRV、已實現市值、交易所供給：CoinMetrics；短期持有者成本、真實市場均價：{src}', cost_src=src)
    V['px'] = thin([[dn(d[k]), round(p[k])] for k in range(i0, len(d))])
    # 12 個月動能：一年前的價格（往後延伸 AHEAD 天：未來每一天要比的那個價格現在就已知道）
    ago = []
    for k in range(i0, len(d) + AHEAD):
        t = dn(d[k]) if k < len(d) else dn(d[-1]) + (k - len(d) + 1)
        j = _at_or_before(d, ds(t - 365))
        if j is not None: ago.append([t, round(p[j])])
    nxt = [r for r in ago if dn(d[-1]) < r[0] <= dn(d[-1]) + 30]
    hi30 = max(nxt, key=lambda r: r[1]) if nxt else None
    now_ok = p[-1] > p[_at_or_before(d, ds(dn(d[-1]) - 365))]
    flip = next((r for r in ago if r[0] > dn(d[-1]) and (p[-1] > r[1]) != now_ok), None)   # 價格不動時，燈號第一個會翻轉的日子
    V['mom12'] = dict(ago=thin(ago[:len(d) - i0]) + ago[len(d) - i0:][STEP - 1::STEP], ahead_from=dn(d[-1]),
                      hi30=dict(date=ds(hi30[0]), price=hi30[1], vs_now_pct=round((p[-1] / hi30[1] - 1) * 100, 1)) if hi30 else None,
                      flat_flip=dict(date=ds(flip[0]), price=flip[1]) if flip else None)
    # MVRV 與自己的一年均值（與燈號同算法：最近 365 筆平均）
    V['mvrv1y'] = dict(v=thin([[dn(d[k]), round(m[k], 3)] for k in range(i0, len(d))]),
                       ma=thin([[dn(d[k]), round(sum(m[k - 364:k + 1]) / 365, 3)] for k in range(max(i0, 364), len(d))]))
    # 資金流入：已實現市值 30 日變化（%）
    rg = []
    for k in range(i0, len(d)):
        j = _at_or_before(d, (dt.date.fromisoformat(d[k]) - dt.timedelta(days=30)).isoformat())
        if j is not None: rg.append([dn(d[k]), round((rc[k] / rc[j] - 1) * 100, 2)])
    V['rcgrowth'] = dict(v=thin(rg))
    # 交易所供給 90 日變化（%；與燈號同算法：往前第 90 筆）
    ed = [x[0] for x in ex]; e0 = bisect.bisect_left(ed, start)
    V['xs90'] = dict(v=thin([[dn(ex[k][0]), round((ex[k][1] / ex[k - 90][1] - 1) * 100, 2)] for k in range(max(e0, 90), len(ex))]))
    V.update(cost_viz(sth, tmm, start))
    return V


def cost_viz(sth, tmm, start):
    """短期持有者成本（與價格同一張圖）、短期持有者成本 vs 真實市場均價 ＋ 以近 30 日速度的外推（2026-11-04 從 build 拆出，補值時可單獨重算）"""
    V = dict(sth=dict(v=thin([[dn(t), round(v)] for t, v in sorted(sth.items()) if t >= start])))
    cd = sorted(set(sth) & set(tmm))
    if cd:
        est = _cross(sth, tmm, cd); x0 = dn(cd[-1])
        proj = None
        if est and est.get('sth_per_day') is not None:
            span = est['days'] if est.get('days') else 90   # 不會交叉時只畫 90 天，讓人看到兩條線的方向
            proj = dict(sth=[[x0, round(sth[cd[-1]])], [x0 + span, round(sth[cd[-1]] + est['sth_per_day'] * span)]],
                        tmm=[[x0, round(tmm[cd[-1]])], [x0 + span, round(tmm[cd[-1]] + est['tmm_per_day'] * span)]])
        V['tmm'] = dict(tmm=thin([[dn(t), round(tmm[t])] for t in cd if t >= start]), est=est, proj=proj,
                        crosses=[[dn(cd[k]), 'up' if sth[cd[k]] > tmm[cd[k]] else 'down'] for k in range(1, len(cd))
                                 if (sth[cd[k]] > tmm[cd[k]]) != (sth[cd[k - 1]] > tmm[cd[k - 1]]) and cd[k] >= start])
    return V


def sopr_viz(sopr, px, days=365, depth=0.995, near=0.04, within=60):
    """2026-10-14 使用者要求：短期持有者認賠賣壓（STH-SOPR；2026-10-15 起資料來自 CheckOnChain，晚約 1 天）。只作讀值、不連動任何規則。
    認賠段＝SOPR 連續低於 1 的日子；段內最低點＝這次認賠的深度（最低 < depth 才算一次）。
    價格回到前一次認賠低點附近（±near）、且相隔 ≤ within 天時，比較兩次深度：比上次淺＝賣壓遞減，比上次深＝賣壓加重。
    日線粒度：隔幾天內的兩次下殺可能落在同一段。"""
    s = sorted(sopr.items())
    if len(s) < 60: return None
    last = s[-1][0]; start = (dt.date.fromisoformat(last) - dt.timedelta(days=days)).isoformat()
    dips, seg = [], []
    for t, v in s + [(None, 9)]:
        if t is not None and v < 1: seg.append((t, v)); continue
        if seg:
            m = min(seg, key=lambda z: z[1])
            if m[1] < depth: dips.append(dict(d=m[0], sopr=round(m[1], 4), days_below=len(seg), open=t is None))
            seg = []
    for i, dp in enumerate(dips):
        p = px.get(dp['d']); dp['price'] = round(p) if p else None
        if not p: continue
        prev = [q for q in dips[:i] if q.get('price') and 0 < (dt.date.fromisoformat(dp['d']) - dt.date.fromisoformat(q['d'])).days <= within and abs(p / q['price'] - 1) <= near]
        if prev:
            q = prev[-1]; dp['vs'] = dict(d=q['d'], sopr=q['sopr'], price=q['price'])
            dp['kind'] = 'easing' if dp['sopr'] > q['sopr'] else 'heavier' if dp['sopr'] < q['sopr'] else 'flat'
    rows = [[dn(t), round(v, 4), round(px[t]) if t in px else None] for t, v in s if t >= start]
    lv = s[-1][1]
    return dict(date=last, value=round(lv, 4), rows=rows, dips=[dict(dp, x=dn(dp['d'])) for dp in dips if dp['d'] >= start],
                below_run=next((k for k, (_, v) in enumerate(reversed(s)) if v >= 1), len(s)),
                note='CheckOnChain，晚約 1 天；日線。只作讀值')


def sth_pnl_viz(pnl, px, days=365):
    """2026-10-23 使用者要求：短期持有者已實現獲利與已實現虧損（CheckOnChain，BTC，已平滑）。只作讀值、不連動任何規則。
    和 7 天前比，各自變化多少，用來分辨獲利 ÷ 虧損的升降是哪一邊帶動的（兩邊取對數變化比大小）。"""
    s = sorted(pnl.items())
    if len(s) < 30: return None
    last, (p, l) = s[-1]; start = (dt.date.fromisoformat(last) - dt.timedelta(days=days)).isoformat()
    d7 = (dt.date.fromisoformat(last) - dt.timedelta(days=7)).isoformat()
    p7, l7 = pnl.get(d7, (None, None))
    out = dict(date=last, profit=round(p), loss=round(l), ratio=round(p / l, 2) if l else None,
               rows=[[dn(t), round(a), round(b), round(px[t]) if t in px else None] for t, (a, b) in s if t >= start],
               note='CheckOnChain，晚約 1 天；BTC；數值已平滑。只作讀值')
    if p7 and l7:
        lp, ll = math.log(p / p7), -math.log(l / l7)   # 兩項相加＝獲利 ÷ 虧損的對數變化
        out['d7'] = dict(date=d7, profit=round(p7), loss=round(l7), ratio=round(p7 / l7, 2),
                         profit_chg_pct=round((p / p7 - 1) * 100, 1), loss_chg_pct=round((l / l7 - 1) * 100, 1),
                         drive='profit' if abs(lp) >= abs(ll) else 'loss')
    return out


# 2026-10-14 使用者要求：鏈上指標表與頂部雷達的每一項都畫近 3 年走勢（配價格線，價格沿用 build() 的 px）。只作讀值。
#   (key, 畫法, 參考線)：ma7＝畫 7 日均（SOPR 日值雜訊大）；p80＝四年 80 百分位（頂部三指標的頂部區門檻）；top2025＝2025 頂部附近的極值；one＝1.0
OC_VIZ = [('mvrv-zscore', 'raw', 'p80'), ('nupl', 'raw', 'p80'), ('puell-multiple', 'raw', 'p80'),
          ('asopr', 'ma7', 'one'), ('sth-sopr', 'ma7', 'one'), ('lth-sopr', 'ma7', 'one'),
          ('illiquid-supply', 'raw', None), ('highly-liquid-supply', 'raw', None),
          ('lth-mvrv-zscore', 'raw', 'top2025'), ('supply-in-profit-pct', 'raw', 'top2025'), ('lth-net-position-change-30d-btc', 'raw', 'top2025')]


def onchain_viz(SER, years=YEARS, step=STEP):
    out = {}
    for key, how, ref in OC_VIZ:
        ser = sorted((SER.get(key) or {}).items())
        if len(ser) < 30: continue
        last = ser[-1][0]; start = (dt.date.fromisoformat(last) - dt.timedelta(days=365 * years)).isoformat()
        vals = [v for _, v in ser]
        if how == 'ma7': pts = [[dn(ser[k][0]), round(sum(vals[k - 6:k + 1]) / 7, 4), round(vals[k], 4)] for k in range(6, len(ser)) if ser[k][0] >= start]   # 第 3 欄＝當天（D1）
        else: pts = [[dn(t), round(v, 4) if abs(v) < 1e4 else round(v)] for t, v in ser if t >= start]
        o = dict(date=last, how=how, rows=thin_recent(pts, step) if how == 'ma7' else thin(pts, step), last=pts[-1][1] if pts else None)
        if ref == 'p80':
            w4 = sorted(v for t, v in ser if t >= (dt.date.fromisoformat(last) - dt.timedelta(days=1461)).isoformat())
            o['ref'] = dict(kind='p80', y=round(w4[int(len(w4) * 0.8)], 4))
        elif ref == 'top2025':
            at = [v for t, v in ser if '2025-09-22' <= t <= '2025-10-20']
            if at: o['ref'] = dict(kind='top2025', y=round((min if 'net-position' in key else max)(at), 4))
        elif ref == 'one': o['ref'] = dict(kind='one', y=1.0)
        # 方向：與 30 天前、90 天前比（同一畫法）
        for dd in (30, 90):
            j = _at_or_before([ds(r[0]) for r in pts], ds(pts[-1][0] - dd)) if pts else None
            if j is not None: o[f'chg{dd}'] = round(pts[-1][1] - pts[j][1], 4)
        out[key] = o
    return out


# 2026-10-29 使用者要求（Glassnode「吸籌趨勢評分」圖）：價格線依長期持有者 30 日淨部位上色。只作讀值。
#   Glassnode 的評分要先把地址歸成實體、排除交易所與礦工（付費資料），做不出來；bitcoin-data 同名的 accumulation-trend-score
#   與 LTH 30 日淨部位相關 0.97（同一個數字換算），所以直接用已抓的 lth-net-position-change-30d-btc，不另打 API。
#   淨部位上升也包括幣放滿 155 天自動算成長期持有者，不等於有人買入。
LC_CLIP, LC_FLAT = 400000, 50000   # 顏色最深（±40 萬顆）；|淨部位| < 5 萬顆算持平


def lth_color_viz(lth, px, step=2, clip=LC_CLIP, flat=LC_FLAT):
    """lth：{date: 30 日淨部位（顆）}；px：{date: 收盤}。回傳價格線上色資料與讀值（目前這段顏色從哪天開始、期間價格變化、上一次一樣深）。"""
    cd = sorted(t for t in lth if t in px)
    if len(cd) < 60: return None
    last = cd[-1]; v = lth[last]; vals = sorted(lth[t] for t in cd)
    sg = lambda x: (x > 0) - (x < 0)   # 這段從哪天開始只看正負（顏色的「持平」只是幅度小，方向沒變）
    k = len(cd) - 1
    while k > 0 and sg(lth[cd[k - 1]]) == sg(v): k -= 1
    seg = [lth[t] for t in cd[k:]]
    run = dict(start=cd[k], days=(dt.date.fromisoformat(last) - dt.date.fromisoformat(cd[k])).days + 1, sign=sg(v),
               price0=round(px[cd[k]]), price=round(px[last]), price_chg_pct=round((px[last] / px[cd[k]] - 1) * 100, 1),
               extreme=round(min(seg) if v < 0 else max(seg)))
    # 這段之前，上一次淨部位一樣深（同方向、絕對值不小於現在）
    prev = next((t for t in reversed(cd[:k]) if abs(v) >= flat and (lth[t] <= v if v < 0 else lth[t] >= v)), None)
    y1 = [px[t] for t in px if ds(dn(last) - 365) <= t <= last]
    out = dict(date=last, last=round(v), pct_4y=round(sum(x < v for x in vals) / len(vals) * 100, 1), clip=clip, flat=flat, run=run,
               prev_same=dict(date=prev, value=round(lth[prev]), price=round(px[prev])) if prev else None,
               hi1y=round(max(y1)), vs_hi1y_pct=round((px[last] / max(y1) - 1) * 100, 1),
               rows=thin([[dn(t), round(px[t]), round(lth[t])] for t in cd], step),
               note='bitcoin-data lth-net-position-change-30d；不是 Glassnode 的吸籌趨勢評分（那個以實體計、排除交易所）；淨部位上升也包括幣放滿 155 天自動轉成長期持有者；只作讀值')
    j = _at_or_before(cd, ds(dn(last) - 30))
    if j is not None: out['chg30'] = round(v - lth[cd[j]])
    return out


def canon_px(ser, px):
    """2026-11-04：{date: (值…, 來源自帶的價格)} 的價格換成網站統一的收盤（px，Kraken 優先、更早 CoinMetrics）；px 沒有的日子保留原值"""
    return {d: tuple(v[:-1]) + (px.get(d, v[-1]),) for d, v in ser.items()}


# 2026-11-02 使用者要求：賣方衰竭常數＝獲利供給比例 × 30 天價格波動（Checkmate 設計，資料取自 CheckOnChain，見 coc.get_sec）。
#   CheckOnChain 的刻度和 Glassnode 版不同（常見的 0.01 線不能套），極端區用本身的歷史分布：低於 0.13 約是 2011 年起最低 1% 的日子。只作讀值
SEC_TH, SEC_FROM, SEC_ROWS = 0.13, '2011-01-01', '2012-01-01'


def sec_viz(ser, last, th=SEC_TH, block=4):
    """ser：{date: (常數, 價格)}。回傳圖表資料（每 block 天取最低值，低點不會被抽樣漏掉）、現值百分位、歷次跌破與之後的價格表現。"""
    D = sorted(d for d in ser if SEC_FROM <= d <= last)
    if len(D) < 1000: return None
    v = {d: ser[d][0] for d in D}; px = {d: ser[d][1] for d in D}; d1 = D[-1]; cur = v[d1]
    hits, lastb = [], None
    for d in D:
        if v[d] < th:
            if lastb is None or dn(d) - dn(lastb) > 90: hits.append(dict(date=d, price=round(px[d])))
            lastb = d
    for h in hits:   # 第一次跌破後 90 天內的最低值；之後 90／180／365 天的漲跌與一年內最大回撤
        t = dn(h['date']); p0 = px[h['date']]; win = [x for x in D if t <= dn(x) <= t + 90]; m = min(win, key=v.get)
        h.update(low=round(v[m], 4), low_date=m, low_price=round(px[m]))
        for n in (90, 180, 365):
            x = ds(t + n); h[f'r{n}'] = round((px[x] / p0 - 1) * 100, 1) if x in px else None
        y = [px[x] for x in D if t <= dn(x) <= t + 365]
        h['dd365'] = round((min(y) / p0 - 1) * 100, 1) + 0.0; h['done'] = dn(d1) - t >= 365
    w30 = [x for x in D if dn(x) > dn(d1) - 30]; r = min(w30, key=v.get)
    rows, k0 = [], next(i for i, d in enumerate(D) if d >= SEC_ROWS)
    for i in range(len(D) - 1, k0 - 1, -block):   # 由最新往回切
        seg = D[max(k0, i - block + 1): i + 1]; m = min(seg, key=v.get)
        # 2026-11-04：低點標在它自己那天（原本標在段尾，日期最多差 3 天、價格也是段尾的）；最新一天另外補上，圖的終點一定是最新值
        if i == len(D) - 1 and m != seg[-1]: rows.append([dn(seg[-1]), round(v[seg[-1]], 4), round(px[seg[-1]])])
        rows.append([dn(m), round(v[m], 4), round(px[m])])
    rows.reverse()
    vals = sorted(v.values())
    return dict(date=d1, value=round(cur, 4), price=round(px[d1]), pct=round(sum(x < cur for x in vals) / len(vals) * 100, 1), th=th,
                th_share=round(sum(x < th for x in vals) / len(vals) * 100, 1), since=D[0],
                min=dict(date=min(D, key=v.get), value=round(min(vals), 4)), hits=hits,
                recent_low=dict(date=r, value=round(v[r], 4), price=round(px[r])), rows=rows,
                note='CheckOnChain 賣方衰竭常數＝獲利供給比例 × 30 天價格波動；刻度和 Glassnode 版不同；極端區＝低於 0.13（本身歷史最低約 1%）；只作讀值')


# 2026-11-02 使用者要求（Glassnode 的 Realized P/L 比率圖）：全網已實現獲利 ÷ 已實現虧損，取 90 天平均（Glassnode 圖的做法），資料取自 CheckOnChain（coc.get_rpl）。
#   低於 1＝認賠多於獲利（紅色）。歷史上大段紅色都在熊市；回到 1 以上之後多半到週期頂部都沒再跌破，但 2019/12–2020/1 例外。只作讀值
RPL_N, RPL_FROM, RPL_MAJOR = 90, '2011-01-01', 60


def rpl_viz(ser, last, block=4):
    """ser：{date: (每日比值, 價格)}。回傳 90 天平均的圖表資料、紅色期間（低於 1）、最近 7 天每日比值與「維持這個水準何時跌破 1」的試算。"""
    D = sorted(d for d in ser if d <= last)
    if len(D) < 1000: return None
    r = [ser[d][0] for d in D]; px = {d: ser[d][1] for d in D}
    m = {D[i]: sum(r[i - RPL_N + 1:i + 1]) / RPL_N for i in range(RPL_N - 1, len(D))}
    M = [d for d in D if d in m and d >= RPL_FROM]; d1 = M[-1]
    reds, cur = [], None
    for d in M:
        if m[d] < 1:
            if cur is None: cur = dict(start=d, end=d, low=m[d], low_date=d)
            cur['end'] = d
            if m[d] < cur['low']: cur['low'], cur['low_date'] = m[d], d
        elif cur: reds.append(cur); cur = None
    if cur: reds.append(dict(cur, open=True))
    reds = [x for x in reds if dn(x['end']) - dn(x['start']) + 1 >= 5]
    for x in reds:
        x['days'] = dn(x['end']) - dn(x['start']) + 1; x['low'] = round(x['low'], 3); x['low_price'] = round(px[x['low_date']]); x['major'] = x['days'] >= RPL_MAJOR
        e = ds(dn(x['end']) + 365); x['r365'] = round((px[e] / px[x['end']] - 1) * 100, 1) if e in px and not x.get('open') else None
    for x in reds:   # 大段紅色結束後一年內，有沒有再跌回 1 以下
        if x['major'] and not x.get('open'):
            t = dn(x['end']); x['relapse'] = [dict(start=y['start'], days=y['days'], low=y['low']) for y in reds if t < dn(y['start']) <= t + 365]
    above = m[d1] >= 1
    k = len(M) - 1
    while k > 0 and (m[M[k - 1]] >= 1) == above: k -= 1
    l7 = sum(r[-7:]) / 7
    proj = None   # 每日比值維持最近 7 天平均時，90 天平均哪天會穿過 1（只是試算）
    w = r[-RPL_N:]
    for n in range(1, 366):
        w = w[1:] + [l7]
        if (sum(w) / RPL_N >= 1) != above: proj = dict(date=ds(dn(D[-1]) + n), days=n, daily=round(l7, 3)); break
    rows, k0 = [], next(i for i, d in enumerate(M) if d >= '2012-01-01')
    for i in range(len(M) - 1, k0 - 1, -block):
        # 2026-11-04：每 block 天取一點；段內有低於 1 的日子就取最低那天（原本固定取段尾，5–59 天的短紅段可能在線上看不到）
        seg = M[max(k0, i - block + 1): i + 1]; lo_ = min(seg, key=m.get); d_ = lo_ if m[lo_] < 1 else seg[-1]
        if i == len(M) - 1 and d_ != seg[-1]: rows.append([dn(seg[-1]), round(m[seg[-1]], 3), round(px[seg[-1]])])
        rows.append([dn(d_), round(m[d_], 3), round(px[d_])])
    rows.reverse()
    return dict(date=d1, value=round(m[d1], 3), price=round(px[d1]), above=above, since=M[k], since_days=dn(d1) - dn(M[k]),
                first2=next((d for d in M[k:] if m[d] >= 2), None) if above else None,
                daily=[[d, round(ser[d][0], 3)] for d in D[-14:]], last7=round(l7, 3), proj=proj, reds=reds, rows=rows,
                note='CheckOnChain 全網已實現獲利 ÷ 已實現虧損，每日比值取 90 天平均；低於 1＝認賠多於獲利；試算假設每日比值維持最近 7 天平均；只作讀值')


# 2026-11-03 使用者要求（CryptoPainter 的 JT_Regime_Osc 不公開，做我們自己的版本）：週線多空分數。
#   用網站已有、可追溯到 2013 年的六個訊號合成一條以零為中心的柱狀圖，每一項都看得到原因：
#   200 日均線位置、12 個月動能、MVRV 對一年均值、已實現市值 30 日、交易所供給 90 日（減少為正）、已實現獲利 ÷ 虧損 90 天平均（log10）。
#   每項先除以自己 2013 年起絕對值的中位數再取 tanh（典型大小約 ±0.76、極端趨近 ±1），六項平均後乘 6，範圍 −6 到 +6。
#   多空翻轉＝連續 4 週在另一邊才算（第一週為翻轉日），避免在零軸附近來回跳。只作讀值
# 2026-12-18 使用者決定（rpl-sum-ratio 回測後選「只改週線多空分數」）：已實現獲利 ÷ 虧損改用 Bitview 90 天總獲利 ÷ 總虧損（bv_rpl90）。
#   CheckOnChain 每日比值取平均會被少數比值很大的日子拉高（12/17 讀 1.59，總和相除 0.44）；回測 17 次翻轉 6 次差一週、策略 275.7× 對 272.8×，晨昏指數不跟著改（會多出 2023 年一次假翻空）
REG_KEYS = ('d200', 'mom12', 'mvrv1y', 'rc30', 'xs90', 'rpl')
REG_FROM, REG_CONFIRM = '2013-01-01', 4


def bv_rpl90(bv, w=90):
    """Bitview 90 天已實現獲利總和 ÷ 已實現虧損總和（獲利＝6 個持有時間組 ap1–ap6 加總，虧損＝rloss）。"""
    G = [bv.get('ap%d' % i) or {} for i in range(1, 7)]; L = bv.get('rloss') or {}
    D = sorted(d for d in L if all(d in g for g in G)); out, sp, sl = {}, 0.0, 0.0
    for i, d in enumerate(D):
        sp += sum(g[d] for g in G); sl += L[d]
        if i >= w: sp -= sum(g[D[i - w]] for g in G); sl -= L[D[i - w]]
        if i >= w - 1 and sl > 0 and sp > 0: out[d] = sp / sl
    return out


def regime_viz(cm, rpl, last, step=7, px=None, r90=None):
    """cm：CoinMetrics [(date, 價格, MVRV, 市值, 流通量, 交易所供給)]；rpl：{date: 每日已實現獲利 ÷ 虧損 或 (比值, 價格)}。
    r90：已算好的 90 天獲利 ÷ 虧損（collect.py 傳 Bitview 總和相除）；沒有才用 rpl 每日比值取平均。"""
    rows = [x for x in cm if x[0] <= last and x[2]]
    D = [x[0] for x in rows]; P = [x[1] for x in rows]; MV = [x[2] for x in rows]; RC = [x[3] / x[2] for x in rows]; EX = [x[5] for x in rows]
    n = len(D)
    if n < 800: return None
    # 2026-12-04：最新一天的鏈上數字改用 Bitview 接上（collect.py G1），Bitview 沒有交易所餘額：最後幾天缺值時沿用最後一個已知餘額（只補尾端，中間缺值照舊）
    k_ = max((i for i in range(n) if EX[i]), default=None)
    if k_ is not None and n - 1 - k_ <= 3: EX[k_ + 1:] = [EX[k_]] * (n - 1 - k_)
    cp, cm_ = [0.0], [0.0]
    for i in range(n): cp.append(cp[-1] + P[i]); cm_.append(cm_[-1] + MV[i])
    if not r90:
        rr = {d: (v[0] if isinstance(v, (list, tuple)) else v) for d, v in (rpl or {}).items()}
        RD = sorted(rr); r90, s = {}, 0.0
        for i, d in enumerate(RD):
            s += rr[d]
            if i >= 90: s -= rr[RD[i - 90]]
            if i >= 89: r90[d] = s / 90
    raw = {}
    for i in range(365, n):
        d = D[i]
        raw[d] = dict(d200=P[i] / ((cp[i + 1] - cp[i - 199]) / 200) - 1, mom12=math.log(P[i] / P[i - 365]),
                      mvrv1y=MV[i] / ((cm_[i + 1] - cm_[i - 364]) / 365) - 1, rc30=RC[i] / RC[i - 30] - 1,
                      xs90=-(EX[i] / EX[i - 90] - 1) if EX[i] and EX[i - 90] else None, rpl=math.log10(r90[d]) if r90.get(d) else None)
    days = [d for d in D if d in raw and d >= REG_FROM]
    sc = {}
    for k in REG_KEYS:
        a = sorted(abs(raw[d][k]) for d in days if raw[d][k] is not None)
        sc[k] = (a[len(a) // 2] if a else 0) or 1e-9   # 2026-11-04：某一項整條缺（例如已實現損益比沒抓到）時其餘五項照算，不讓整張消失
    def score(d):
        v = [math.tanh(raw[d][k] / sc[k]) for k in REG_KEYS if raw[d][k] is not None]
        return sum(v) / len(v) * len(REG_KEYS) if v else None
    W = days[::-1][::step][::-1]   # 由最新一天往回每 7 天一點
    S = [(d, score(d)) for d in W]; S = [x for x in S if x[1] is not None]
    pi = {d: (px or {}).get(d, P[i]) for i, d in enumerate(D)}   # 顯示與翻轉後漲跌用統一收盤（2026-11-04）；分數本身仍用 CoinMetrics 價格算
    flips, reg, run = [], (1 if S[0][1] >= 0 else -1), 0
    for j, (d, v) in enumerate(S):
        sg = 1 if v >= 0 else -1
        run = run + 1 if sg != reg else 0
        if run >= REG_CONFIRM:
            reg = sg; f = S[j - REG_CONFIRM + 1][0]; t = dn(f)
            fw = {w: (round((pi[ds(t + w * 7)] / pi[f] - 1) * 100, 1) if ds(t + w * 7) in pi else None) for w in (26, 52)}
            flips.append(dict(date=f, dir=sg, price=round(pi[f]), r26=fw[26], r52=fw[52])); run = 0
    for a, b in zip(flips, flips[1:]): a['weeks'] = (dn(b['date']) - dn(a['date'])) // 7
    d1, v1 = S[-1]; last_f = flips[-1] if flips else None
    pend = 0
    for d, v in reversed(S):
        if (1 if v >= 0 else -1) != reg: pend += 1
        else: break
    return dict(date=d1, value=round(v1, 2), prev=round(S[-2][1], 2), prev4=round(S[-5][1], 2), regime=reg,
                since=last_f['date'] if last_f else None, weeks=(dn(d1) - dn(last_f['date'])) // 7 if last_f else None, pending=pend,
                comps=[dict(key=k, raw=round(raw[d1][k], 4) if raw[d1][k] is not None else None, val=round(math.tanh(raw[d1][k] / sc[k]), 2) if raw[d1][k] is not None else None) for k in REG_KEYS],
                scales={k: round(sc[k], 4) for k in REG_KEYS}, flips=flips, rows=[[dn(d), round(v, 2), round(pi[d])] for d, v in S],
                note='六項（200 日均線位置、12 個月動能、MVRV 對一年均值、已實現市值 30 日、交易所供給 90 日、已實現獲利 ÷ 虧損 90 天總和，Bitview）各除以自己的歷史中位數取 tanh 後平均 ×6；連續 4 週在另一邊才算翻轉；只作讀值')


# 2026-11-03 使用者要求（CryptoQuant 的 Apparent Demand，@xwinfinance 的圖）：表觀需求（30 天合計）＝30 天新挖出的幣 − 30 天內 1 年以上未動供給的變化。
#   1 年以上供給取自 CheckOnChain HODL Waves（coc.get_hodl1y，逐筆 UTXO、不是實體調整）；新挖出的幣照減半時程 × 每天 144 個區塊估。
#   單日 1 年以上供給掉超過 max(10 萬, 20 倍日變化中位數) 標成「疑似搬家」（交易所／託管整理錢包，CryptoQuant 的版本看不到這種尖峰），
#   這批幣若一直不動會在一年後同一天滿一年、把數值拉低同樣的量（回音）。原始數字照實顯示；2026-11-27 起另算扣掉搬家和回音的版本（adj）。只作讀值
AD_FROM, AD_MOVE = '2020-01-01', 100000


def _subsidy(d):
    for h, s in (('2028-04-15', 1.5625), ('2024-04-20', 3.125), ('2020-05-11', 6.25), ('2016-07-09', 12.5), ('2012-11-28', 25.0)):
        if d >= h: return s * 144
    return 50.0 * 144


def ad_viz(ser, last, step=3):
    """ser：{date: (1 年以上供給, 價格)}。回傳 30 天表觀需求、它的 30 日平均、疑似搬家日與回音、圖表資料。"""
    D = sorted(d for d in ser if d <= last)
    if len(D) < 800: return None
    iv = {d: ser[d][0] for d in D}; px = {d: ser[d][1] for d in D}; ix = {d: k for k, d in enumerate(D)}
    ad = {}; ad1y = {}; sub = [_subsidy(d) for d in D]; cs = [0.0]
    for v in sub: cs.append(cs[-1] + v)
    for k in range(30, len(D)):
        d = D[k]; ad[d] = cs[k + 1] - cs[k - 29] - (iv[d] - iv[D[k - 30]])
        if k >= 365: ad1y[d] = cs[k + 1] - cs[k - 364] - (iv[d] - iv[D[k - 365]])   # 2026-11-05 1 年版（365 天合計）
    A = [d for d in D if d in ad]
    sma = {A[k]: sum(ad[A[j]] for j in range(k - 29, k + 1)) / 30 for k in range(29, len(A))}
    dl = [(D[k], iv[D[k]] - iv[D[k - 1]]) for k in range(1, len(D)) if D[k] >= '2016-01-01']
    med = sorted(abs(v) for _, v in dl)[len(dl) // 2]; thr = max(AD_MOVE, 20 * med)
    moves = []
    for d, v in dl:   # 相鄰幾天的大量搬動併成一次
        if v > -thr: continue
        if moves and dn(d) - dn(moves[-1]['end']) <= 2: moves[-1]['end'] = d; moves[-1]['btc'] += round(-v)
        else: moves.append(dict(start=d, end=d, btc=round(-v)))
    dmap = dict(dl)
    for m in moves:   # 回音：一年後那幾天 1 年以上供給的最大單日增加（驗證過 2023-07-28 → 2024-07-27、2024-10-08 → 2025-10-08 都對得上）
        m['echo'] = ds(dn(m['start']) + 365)
        if m['echo'] <= last: m['echo_rise'] = round(max(dmap.get(ds(dn(m['echo']) + k), 0) for k in range(-2, 4)))
    # 2026-11-27 長文 session 轉來使用者的需求：搬家和它一年後的回音會讓讀數一下很差、一下又像需求回來（2025-11-22 搬走 46.8 萬，2026-11-22 回音 +67 萬，
    #   30 天讀數 −93.8 萬，扣掉約 −26 萬）。另算一條「扣掉搬家和回音」的版本：搬家那幾天的單日減少整筆扣掉；回音是一年後那幾天（搬家日 +364 到 +366 天）
    #   比「搬家後一年裡 90% 的日子」還大的增加，超出的部分扣掉。回音常比原本搬走的多（一起被搬的還有不到一年的幣），所以用回音當天的增加去扣，不用原本搬走的量。
    exc = {}
    for m in moves:
        for k in range(dn(m['start']), dn(m['end']) + 1):
            v = dmap.get(ds(k), 0)
            if v < 0: exc[ds(k)] = exc.get(ds(k), 0) + v
        ea, eb = dn(m['start']) + 364, dn(m['end']) + 366
        if ds(ea) > last: continue
        ref = sorted(v for d, v in dl if dn(m['end']) < dn(d) < ea); base = ref[int(len(ref) * .9)] if ref else 0; er = 0
        for k in range(ea, eb + 1):
            v = dmap.get(ds(k))
            if v is not None and v > base: exc[ds(k)] = exc.get(ds(k), 0) + v - base; er += v - base
        m['echo_adj'] = round(er)
    off, iva = 0.0, {}
    for d in D: off += exc.get(d, 0); iva[d] = iv[d] - off
    adx, adx1 = {}, {}
    for k in range(30, len(D)):
        d = D[k]; adx[d] = cs[k + 1] - cs[k - 29] - (iva[d] - iva[D[k - 30]])
        if k >= 365: adx1[d] = cs[k + 1] - cs[k - 364] - (iva[d] - iva[D[k - 365]])
    d1 = A[-1]; w7 = A[-8] if len(A) > 8 else None
    vals = sorted(ad[d] for d in A if d >= AD_FROM); valx = sorted(adx[d] for d in A if d >= AD_FROM)
    win = lambda n: [d for d in D[ix[d1] - n + 1:ix[d1] + 1] if d in exc]
    w30, w365 = win(30), win(365)
    adj = dict(value=round(adx[d1]), y1=round(adx1[d1]) if d1 in adx1 else None, pct=round(sum(x < adx[d1] for x in valx) / len(valx) * 100, 1),
               on30=bool(w30), on1y=bool(w365), cut30=round(sum(exc[d] for d in w30)), days30=w30, cut1y=round(sum(exc[d] for d in w365)))
    # 2026-12-09 使用者說「修」：cut 是搬家（1 年以上供給減少）和回音（增加）相抵後的淨額，說明要分開寫；mv＝搬家扣掉的顆數（正數）、ec＝回音扣掉的顆數
    for t, w in (('30', w30), ('1y', w365)):
        adj['mv' + t] = round(-sum(exc[d] for d in w if exc[d] < 0)); adj['ec' + t] = round(sum(exc[d] for d in w if exc[d] > 0))
        adj['mvd' + t] = [d for d in w if exc[d] < 0]; adj['ecd' + t] = [d for d in w if exc[d] > 0]
    rows = [[dn(d), round(ad[d]), round(sma[d]) if d in sma else None, round(px[d]), round(ad1y[d]) if d in ad1y else None, round(adx[d])] for d in A if d >= AD_FROM][::-1][::step][::-1]
    # 2026-11-05 使用者要求（補充指標 PDF）：1 年版。「30 天負、1 年正」常被說成牛市中的回調，照實列出 2016 起這種組合之後 90 天的價格變化
    v1 = sorted(ad1y[d] for d in A if d >= AD_FROM and d in ad1y)
    fw = [(px[D[ix[d] + 90]] / px[d] - 1) * 100 for d in A if d >= '2016-01-01' and d in ad1y and ad[d] < 0 < ad1y[d] and ix[d] + 90 < len(D)]
    fa = [(px[D[ix[d] + 90]] / px[d] - 1) * 100 for d in A if d >= '2016-01-01' and ix[d] + 90 < len(D)]
    med = lambda a: sorted(a)[len(a) // 2] if a else None
    y1 = dict(value=round(ad1y[d1]), issued=round(cs[ix[d1] + 1] - cs[ix[d1] - 364]), inact_chg=round(iv[d1] - iv[D[ix[d1] - 365]]),
              pct=round(sum(x < ad1y[d1] for x in v1) / len(v1) * 100, 1),
              combo=dict(days=len(fw), up90_pct=round(sum(x > 0 for x in fw) / len(fw) * 100) if fw else None, med90=round(med(fw), 1) if fw else None,
                         all_up90_pct=round(sum(x > 0 for x in fa) / len(fa) * 100), all_med90=round(med(fa), 1), since='2016-01-01')) if d1 in ad1y else None
    up = [m for m in moves if d1 < m['echo'] <= ds(dn(d1) + 60)]
    rec = [m for m in moves if dn(d1) - 30 < dn(m['start']) <= dn(d1) or dn(d1) - 30 < dn(m['echo']) <= dn(d1)]
    return dict(date=d1, value=round(ad[d1]), sma30=round(sma[d1]), d7=round(ad[w7]) if w7 else None, price=round(px[d1]),
                inact=round(iv[d1]), inact_chg30=round(iv[d1] - iv[D[ix[d1] - 30]]), issued30=round(sum(_subsidy(D[j]) for j in range(ix[d1] - 29, ix[d1] + 1))),
                pct=round(sum(x < ad[d1] for x in vals) / len(vals) * 100, 1), since=AD_FROM, moves=moves[-12:], echo_soon=up, in_window=rec, move_thr=round(thr),
                y1=y1, adj=adj, rows=rows, note='rows 第 5 欄是 1 年版（365 天合計），第 6 欄是扣掉搬家和回音的 30 天版；CryptoQuant 定義：30 天新挖出的幣 − 30 天內 1 年以上未動供給的變化；1 年以上供給取自 CheckOnChain HODL Waves（逐筆 UTXO）；新挖出的幣照減半時程估；只作讀值')


# 2026-11-05 使用者要求（補充指標 PDF：LTH／STH Supply Ratio）：長短期持有者供給比＝長期持有者供給 ÷ 短期持有者供給（Bitview lth_supply／sth_supply）。
#   上升＝籌碼沉澱（也包括幣放滿 155 天自動轉成長期），下降＝短期籌碼增加（長期持有者分發或短期持有者進場）。和「長期持有者 30 日淨部位」同一件事的比例版，
#   只放進「價格 × 長期持有者動向」的判讀，不另開圖。只作讀值
LS_FROM = '2015-01-01'


def lsr_viz(bv, last):
    ls, ss = bv.get('lths') or {}, bv.get('sths') or {}
    D = [d for d in sorted(ls) if d <= last and ss.get(d)]
    if len(D) < 800: return None
    r = {d: ls[d] / ss[d] for d in D}; d1 = D[-1]
    at = lambda n: next((d for d in reversed(D) if dn(d) <= dn(d1) - n), None)
    a30, a365 = at(30), at(365)
    y = [d for d in D if dn(d) > dn(d1) - 365]; hi, lo = max(y, key=r.get), min(y, key=r.get)
    H = [r[d] for d in D if d >= LS_FROM]
    return dict(date=d1, value=round(r[d1], 2), lth=round(ls[d1]), sth=round(ss[d1]),
                d30=round(r[a30], 2) if a30 else None, chg30_pct=round((r[d1] / r[a30] - 1) * 100, 1) if a30 else None,
                d365=round(r[a365], 2) if a365 else None, hi1y=dict(date=hi, value=round(r[hi], 2)), lo1y=dict(date=lo, value=round(r[lo], 2)),
                pct=round(sum(v < r[d1] for v in H) / len(H) * 100, 1), since=LS_FROM, src='Bitview',
                note='長期持有者供給 ÷ 短期持有者供給（Bitview，持有 155 天分界）；上升也包括幣放滿 155 天自動轉成長期；只作讀值')


# 2026-11-08 使用者要求（X 上 Alphractal 的清算圖下格）：短期持有者供給 90 天變化（Bitview sth_supply，顆）。
#   正＝90 天內被移動、變成「短期」的幣比放滿 155 天轉成長期的多（舊幣在換手），負＝幣在沉澱。轉正／轉負本身不是買賣訊號（2015 年起轉正後 90 天的漲跌和任一天差不多），只作讀值
SD_FROM, SD_N = '2015-01-01', 90


def sthd_viz(bv, px, last, tops=(), step=3):
    ss = bv.get('sths') or {}
    P = lambda d: px.get(d, (bv.get('px') or {}).get(d))
    D = [d for d in sorted(ss) if d <= last and ss.get(d) and P(d)]
    if len(D) < 1500: return None
    v = {D[k]: ss[D[k]] - ss[D[k - SD_N]] for k in range(SD_N, len(D))}
    K = [d for d in D if d in v]; d1 = K[-1]; ix = {d: i for i, d in enumerate(D)}
    at = lambda n: next((d for d in reversed(K) if dn(d) <= dn(d1) - n), None)
    flips = []   # 正負翻轉（30 天內又翻回來的不算新的一次，取最後一次）
    for a, b in zip(K, K[1:]):
        if (v[a] > 0) != (v[b] > 0) and b >= SD_FROM:
            if flips and dn(b) - dn(flips[-1][0]) < 30: flips[-1] = (b, v[b] > 0)
            else: flips.append((b, v[b] > 0))
    run0 = flips[-1][0] if flips else K[0]
    run = [d for d in K if d >= run0]; pk = max(run, key=lambda d: abs(v[d]))
    def fwd(d, n=90):
        i = ix[d] + n
        return P(D[i]) / P(d) - 1 if i < len(D) else None
    def stat(ds_):
        r = [x for x in (fwd(d) for d in ds_) if x is not None]
        return dict(n=len(r), up=sum(x > 0 for x in r), med=round(statistics.median(r) * 100, 1)) if r else dict(n=0)
    base = [x for x in (fwd(d) for d in K if d >= SD_FROM) if x is not None]
    tp = []
    for t, _ in tops:   # 每輪頂部前後 180 天內的最大正值
        w = [d for d in K if abs(dn(d) - dn(t)) <= 180]
        if w: m = max(w, key=v.get); tp.append(dict(top=t, date=m, value=round(v[m])))
    rows = [[dn(d), round(P(d)), round(v[d] / 1e3, 1)] for d in K if d >= SD_FROM][::-1][::step][::-1]
    return dict(date=d1, value=round(v[d1]), sth=round(ss[d1]), sth90=round(ss[D[ix[d1] - SD_N]]),
                v30=round(v[at(30)]) if at(30) else None, sign=1 if v[d1] > 0 else -1, since=run0,
                peak=dict(date=pk, value=round(v[pk])), off_peak=round(v[d1] - v[pk]),
                up=stat([d for d, s in flips if s]), down=stat([d for d, s in flips if not s]),
                base=dict(up=round(sum(x > 0 for x in base) / len(base) * 100), med=round(statistics.median(base) * 100, 1)),
                flips=[dict(date=d, pos=s, r90=None if fwd(d) is None else round(fwd(d) * 100, 1)) for d, s in flips[-8:]],
                tops=tp, rows=rows, from_=SD_FROM, src='Bitview',
                note='短期持有者供給（Bitview，持有未滿 155 天）今天 − 90 天前，顆；rows 第 3 欄千顆、每 3 天一筆；轉正／轉負後 90 天的漲跌和任一天比；只作讀值')


# 2026-11-05 使用者要求（補充指標 PDF：已實現虧損）：長期持有者已實現虧損（Bitview lth_realized_loss_sum_24h，美元；不是 Glassnode 的實體調整版）。
#   相對值＝7 日合計 ÷ 市值（價格 × 長短期持有者供給合計），跨年份才能比。擺動低點＝收盤是前後 30 天最低、且比之前 180 天最高跌 ≥ 20%；低點的值取前後 7 天內最大。
#   2011 起驗證：「低點一次比一次低、虧損一次比一次小＝賣壓衰竭」不成立。2015、2018、2022 三次熊市（前一個頂部到底部後 45 天）都是底部那次低點虧損最大
#   （2015-01 0.86%、2018-12 2.86%、2022-11 1.30%；本輪 2026-06 0.29%）；2018 年 6→8→10 月虧損縮小（0.84 → 0.29 → 0.48）之後還有一次最大的投降。只作讀值
RL_FROM, RL_WIN = '2015-01-01', 30
DL_FROM = '2017-01-01'   # 2026-12-04 單日金額檢視從 2017 起（和 Glassnode 那類圖對照）


def lthrl_viz(bv, px, last, bottoms, tops, step=3, lblk=None):
    L, ls, ss = bv.get('lthrl') or {}, bv.get('lths') or {}, bv.get('sths') or {}
    P = lambda d: px.get(d, bv['px'].get(d))
    D = [d for d in sorted(L) if d <= last and P(d) and ls.get(d) and ss.get(d)]
    if len(D) < 1500: return None
    import lth_shuffle   # 2026-12-04 排除疑似搬錢包的單日尖峰（Bitview 沒有實體調整，見 lth_shuffle.py）
    TL = bv.get('rloss') or {}; raw = [L[d] for d in D]; cl, _, SH = lth_shuffle.clean(raw, [TL.get(d) for d in D]); L = dict(zip(D, cl))
    usd, rel = {}, {}
    for j, d in enumerate(D):
        u = sum(L[D[i]] for i in range(max(0, j - 6), j + 1)); usd[d] = u; rel[d] = u / (P(d) * (ls[d] + ss[d])) * 100
    shuf = [dict(date=D[i], raw_m=round(raw[i] / 1e6), keep_m=round(m / 1e6), share=round(raw[i] / TL[D[i]] * 100) if TL.get(D[i]) else None) for i, m in sorted(SH.items()) if raw[i] >= 1e8]
    E1 = [d for d in D if d >= DL_FROM]; drow = []
    for i in range(0, len(E1), 2):   # 單日金額（百萬美元，排除後），每 2 天取大的那天
        blk = E1[i:i + 2]; m = max(blk, key=L.get); drow.append([dn(m), round(L[m] / 1e6, 1), round(P(m))])
    if drow and drow[-1][0] != dn(D[-1]): drow.append([dn(D[-1]), round(L[D[-1]] / 1e6, 1), round(P(D[-1]))])
    dv = [L[d] for d in E1]; d1v = L[D[-1]]
    daily = dict(rows=drow, from_=DL_FROM, usd_m=round(d1v / 1e6), raw_m=round(raw[-1] / 1e6), rank=1 + sum(1 for v in dv if v > d1v), n=len(dv),
                 top=[dict(date=d, usd_m=round(L[d] / 1e6), price=round(P(d))) for d in sorted(E1, key=lambda d: -L[d])[:5]])
    lows = []
    for j in range(RL_WIN, len(D) - RL_WIN):
        p = P(D[j])
        if p == min(P(D[i]) for i in range(j - RL_WIN, j + RL_WIN + 1)) and p <= 0.8 * max(P(D[i]) for i in range(max(0, j - 180), j)):
            k = max(range(max(0, j - 7), min(len(D), j + 8)), key=lambda i: rel[D[i]])
            lows.append(dict(date=D[j], price=round(p), rel=round(rel[D[k]], 3), usd_m=round(usd[D[k]] / 1e6)))
    tp = [t for t, _ in tops]; bear = []
    for bd, _ in bottoms:   # 每次熊市：前一個頂部之後到這個底部（含前後 45 天）的擺動低點
        t0 = max((t for t in tp if t < bd), default=None)
        if not t0 or bd < RL_FROM: continue
        w = [x for x in lows if t0 < x['date'] <= ds(dn(bd) + 45)]
        if not w: continue
        b = max(w, key=lambda x: x['rel'])
        bear.append(dict(top=t0, bottom=bd, lows=w, max=b, last_is_max=b is w[-1]))
    d1 = D[-1]; t_last = tp[-1] if tp else None
    H = [rel[d] for d in D if d >= RL_FROM]
    rows = []
    E = [d for d in D if d >= RL_FROM]
    for i in range(0, len(E), step):   # 每段取最大，尖峰不會被抽樣抽掉
        blk = E[i:i + step]; m = max(blk, key=rel.get); rows.append([dn(m), round(rel[m], 3), round(P(m))])
    if rows and rows[-1][0] != dn(d1): rows.append([dn(d1), round(rel[d1], 3), round(P(d1))])
    # 2026-12-04 拆卡（使用者：「這麼多視角合併成一個判讀不確定合不合適」）：偏向照百分位，這裡補回測給偏向和說明引用
    #   top5＝第一次進入 2015 年以來最高 5%（60 天內再進入算同一次）：一年後漲跌、180 天內最深再跌；band＝第 60–95 百分位的日子 90 天後，和任一天比
    import bisect
    Hs = sorted(H); pq = lambda v: bisect.bisect_left(Hs, v) / len(Hs) * 100; Ei = {d: i for i, d in enumerate(D)}
    fw = lambda i, h: P(D[i + h]) / P(D[i]) - 1 if i + h < len(D) else None
    ep, li = [], -999
    for d in E[1:]:   # 第一天不算「進入」（2015-01-01 是起算日，前一年底本來就高）
        i = Ei[d]
        if pq(rel[d]) >= 95:
            if i - li > 60 and pq(rel[D[i - 1]]) < 95: ep.append(i)
            li = i
    top5 = [dict(date=D[i], rel=round(rel[D[i]], 3), r365=round(fw(i, 365) * 100) if fw(i, 365) is not None else None,
                 dd180=round((min(P(D[k]) for k in range(i, min(len(D), i + 181))) / P(D[i]) - 1) * 100), full=i + 365 < len(D)) for i in ep]
    def bstat(a, b):
        v = [fw(Ei[d], 90) for d in E if a <= pq(rel[d]) < b and fw(Ei[d], 90) is not None]
        return dict(n=len(v), up=round(sum(x > 0 for x in v) / len(v) * 100), med=round(sorted(v)[len(v) // 2] * 100)) if v else None
    bt = dict(top5=top5, band=bstat(60, 95), any=bstat(0, 101))
    # 2026-12-09 使用者「加分散版」：扣掉單一區塊的大額批次（lth_blocks.py），只留很多人一起賠的部分；7 日合計 ÷ 市值，和上面同一個尺度
    disp = None
    if lblk:
        DD = [d for d in D if d >= RL_FROM and d in lblk]
        if len(DD) > 1500 and DD[-1] == d1:
            Ld = {d: max(0.0, min(L[d], lblk[d][0] - lblk[d][1])) for d in DD}; mc = lambda d: P(d) * (ls[d] + ss[d])
            rd, ud, bx = {}, {}, {}
            for j in range(6, len(DD)):
                w_ = DD[j - 6:j + 1]
                if dn(w_[-1]) - dn(w_[0]) != 6: continue
                d = DD[j]; ud[d] = sum(Ld[q] for q in w_); rd[d] = ud[d] / mc(d) * 100; bx[d] = sum(lblk[q][1] for q in w_)
            K_ = sorted(rd); Hd = sorted(rd.values()); pqd = lambda v: bisect.bisect_left(Hd, v) / len(Hd) * 100
            pk_ = []
            for d in sorted(K_, key=lambda q: -rd[q]):   # 各段高點：彼此相隔 45 天以上
                if all(abs(dn(d) - dn(q)) > 45 for q in pk_): pk_.append(d)
                if len(pk_) >= 8: break
            cur = max((d for d in K_ if dn(d) > dn(d1) - 30), key=lambda q: rd[q])
            prev = sorted((q for q in pk_ if dn(q) <= dn(d1) - 45), key=lambda q: -rd[q])
            Ki = {d: i for i, d in enumerate(D)}; ep2, li2 = [], -999
            for d in K_[1:]:   # 第一次進入最高 5%（60 天內再進入算同一次），一年後漲跌、半年內最深再跌：和原始版比，看扣掉批次有沒有比較準
                i = Ki[d]
                if pqd(rd[d]) >= 95:
                    if i - li2 > 60 and D[i - 1] in rd and pqd(rd[D[i - 1]]) < 95: ep2.append(i)
                    li2 = i
            t5d = [dict(date=D[i], rel=round(rd[D[i]], 3), r365=round(fw(i, 365) * 100) if fw(i, 365) is not None else None,
                        dd180=round((min(P(D[k]) for k in range(i, min(len(D), i + 181))) / P(D[i]) - 1) * 100), full=i + 365 < len(D)) for i in ep2]
            drw = []
            for i in range(0, len(K_), step):
                b_ = K_[i:i + step]; m = max(b_, key=rd.get); drw.append([dn(m), round(rd[m], 3), round(P(m)), round(rel[m], 3)])
            if drw[-1][0] != dn(d1): drw.append([dn(d1), round(rd[d1], 3), round(P(d1)), round(rel[d1], 3)])
            disp = dict(rel=round(rd[d1], 3), usd7_m=round(ud[d1] / 1e6), raw7_m=round(usd[d1] / 1e6), batch7_m=round(bx[d1] / 1e6), pct=round(pqd(rd[d1]), 1),
                        cur=dict(date=cur, rel=round(rd[cur], 3), raw=round(rel[cur], 3), rank=1 + sum(1 for q in prev if rd[q] > rd[cur])),
                        peaks=[dict(date=q, rel=round(rd[q], 3), raw=round(rel[q], 3), price=round(P(q))) for q in sorted(pk_)],
                        raw_peaks=[dict(date=q, rel=round(rel[q], 3), disp=round(rd[q], 3)) for q in sorted(rel, key=lambda q: -rel[q])[:400] if q in rd and rel[q] >= 4 * rd[q] and rel[q] >= .5][:3],
                        top5=t5d, from_=K_[0], rows=drw)
    return dict(disp=disp, date=d1, rel=round(rel[d1], 3), usd7_m=round(usd[d1] / 1e6), price=round(P(d1)), pct=round(sum(v < rel[d1] for v in H) / len(H) * 100, 1),
                since=RL_FROM, lows_now=[x for x in lows if t_last and x['date'] > t_last], bears=bear, rows=rows, src='Bitview', daily=daily, shuf=shuf, bt=bt,
                note='長期持有者已實現虧損（Bitview，美元，不是實體調整；疑似搬錢包的單日尖峰已排除，見 lth_shuffle.py）7 日合計 ÷ 市值；擺動低點＝前後 30 天最低且比之前 180 天最高跌 ≥ 20%；只作讀值')


# 2026-11-04 使用者要求（ForeDex／加密貝兒的 Supply In Loss % - LTH）：長期持有者虧損比例（CheckOnChain，coc.get_lthloss）。只作讀值。
#   歷輪高點＝各熊市底部（model.json 的 cycle_bottoms）前後 240 天內的最高值；「之後最高」＝高點後 90–730 天內的最高值（驗證「脫離底部後不再創新高」）。
#   打破規律的價位：用 CheckOnChain 依實際幣齡算的長期持有者籌碼分布（cohort，每 2,000 美元一格、格內均勻）推算虧損比例超過這輪高點的價格；
#   最近買進的短期持有者滿 155 天後會轉成長期持有者，價格不漲時這條線會上移，所以每天重算
LL_FROM = '2013-01-01'


def _loss_at(rows, p):
    tot = sum(r[2] for r in rows) or 1; s = 0.0
    for lo, sth, lth in rows:
        if lo >= p: s += lth
        elif lo + 2000 > p: s += lth * (lo + 2000 - p) / 2000
    return s / tot


def lthloss_viz(ser, last, bottoms, cohort=None, block=4):
    """ser：{date: (比例 0–1, 價格)}；bottoms：[[date, price], ...]；cohort：{date, rows:[[價位下緣, STH, LTH]]}"""
    D = sorted(d for d in ser if LL_FROM <= d <= last)
    if len(D) < 800: return None
    v = {d: ser[d][0] for d in D}; px = {d: ser[d][1] for d in D}; d1 = D[-1]
    peaks = []
    for bd, bp in bottoms:
        w = [d for d in D if abs(dn(d) - dn(bd)) <= 240]
        if not w: continue
        pk = max(w, key=v.get); a = [d for d in D if dn(pk) + 90 <= dn(d) <= dn(pk) + 730]
        am = max(a, key=v.get) if a and dn(d1) - dn(pk) >= 730 else None
        peaks.append(dict(bottom=bd, date=pk, value=round(v[pk] * 100, 1), price=round(px[pk]),
                          after_max=dict(date=am, value=round(v[am] * 100, 1), price=round(px[am])) if am else None))
    lp = peaks[-1] if peaks else None
    pm = min((d for d in D if lp and d > lp['date']), key=v.get, default=None)
    out = dict(date=d1, value=round(v[d1] * 100, 1), price=round(px[d1]), peaks=peaks,
               post_min=dict(date=pm, value=round(v[pm] * 100, 1), price=round(px[pm])) if pm else None,
               post_max=round(max(v[d] for d in D if lp and d > lp['date']) * 100, 1) if lp and d1 > lp['date'] else None,
               note='CheckOnChain 長期持有者（持有 ≥155 天）虧損比例；打破規律的價位由 CheckOnChain 長期持有者籌碼分布推算，每天重算；只作讀值')
    rows = []
    for i in range(len(D) - 1, -1, -block):   # 每 4 天取最高值，高點不會被抽樣漏掉
        seg = D[max(0, i - block + 1): i + 1]; m = max(seg, key=v.get)
        # 2026-11-05：高點標在它自己那天（原本標在段尾）；最新一天另外補上，線尾一定是當天值。
        #   原本最後一段取 4 天最高，11/04 線尾畫在 33.6%、旁邊文字寫 31.5%（同 sec_viz、rpl_viz 的做法）
        if i == len(D) - 1 and m != seg[-1]: rows.append([dn(seg[-1]), round(v[seg[-1]] * 100, 1), round(px[seg[-1]])])
        rows.append([dn(m), round(v[m] * 100, 1), round(px[m])])
    out['rows'] = rows[::-1]
    if cohort and cohort.get('rows') and lp:
        R = cohort['rows']; tgt = lp['value'] / 100
        grid = [p for p in range(int(px[d1]) // 500 * 500, 20000, -500)]
        bp = next((p for p in grid if _loss_at(R, p) >= tgt), None)
        out['cohort'] = dict(date=cohort.get('date'), at_close=round(_loss_at(R, px[d1]) * 100, 1), break_price=bp,
                             table=[[p, round(_loss_at(R, p) * 100, 1)] for p in range(int(px[d1]) // 2000 * 2000, max(20000, (bp or 50000) - 4000), -4000)])
    return out


# 2026-11-04 使用者要求（Glassnode 的 STH cost basis ±1/±2 標準差）：資料 Bitview（bitview.get）。
#   帶＝短期持有者成本 ×（近 4 年〔1,460 天〕「價格 ÷ 短期持有者成本」的平均 ± k 個標準差）。帶的中心不是成本線，所以上下不對稱。
#   驗算：2026-11-04 的 −1 標準差算出 68,991，公開的參考數字約 68,900。價格用網站統一收盤（px，沒有的日子用 Bitview 自帶的價格）。只作讀值
#   2026-11-05 加 ±0.5 標準差兩條（bands 的鍵 '0.5'、'-0.5'）：離現價最近的上下兩條，前端畫成點線
SB_W, SB_FROM = 1460, '2022-01-01'


def sth_bands_viz(bv, px, last, step=3):
    sth = bv['sth']; P = {d: px.get(d, bv['px'].get(d)) for d in sth}
    D = [d for d in sorted(sth) if d <= last and P.get(d)]
    if len(D) < SB_W + 200: return None
    r = [P[d] / sth[d] for d in D]; s1 = s2 = 0.0; mu, sd = {}, {}
    for i, x in enumerate(r):
        s1 += x; s2 += x * x
        if i >= SB_W: s1 -= r[i - SB_W]; s2 -= r[i - SB_W] ** 2
        if i >= SB_W - 1:
            m = s1 / SB_W; mu[D[i]] = m; sd[D[i]] = math.sqrt(max(0.0, s2 / SB_W - m * m))
    z = {d: (P[d] / sth[d] - mu[d]) / sd[d] for d in mu if sd[d] > 0}
    d1 = D[-1]; S = sth[d1]; Z = sorted(z)
    last4 = [d for d in Z if dn(d) > dn(d1) - SB_W]
    hi120 = max((d for d in Z if dn(d) > dn(d1) - 120), key=z.get)
    lastof = lambda f: next((d for d in reversed(Z) if f(z[d])), None)
    rows = thin([[dn(d), round(P[d]), round(sth[d]), round(mu[d], 4), round(sd[d], 4)] for d in D if d >= SB_FROM and d in mu], step)
    return dict(date=d1, src='Bitview', window=SB_W, rows=rows,
                now=dict(px=round(P[d1]), sth=round(S), mu=round(mu[d1], 4), sd=round(sd[d1], 4), z=round(z[d1], 2), center=round(S * mu[d1]),
                         bands={str(k): round(S * (mu[d1] + k * sd[d1])) for k in (-2, -1, -0.5, 0.5, 1, 2)}),   # 2026-11-05 加 ±0.5（使用者決定，點子清單）
                stats=dict(above1_pct=round(sum(z[d] >= 1 for d in last4) / len(last4) * 100, 1), below1_pct=round(sum(z[d] <= -1 for d in last4) / len(last4) * 100, 1),
                           last_above1=lastof(lambda v: v >= 1), last_below1=lastof(lambda v: v <= -1), max120=dict(date=hi120, z=round(z[hi120], 2))),
                note='短期持有者成本（Bitview）×（近 4 年價格 ÷ 成本的平均 ± k 個標準差）；Glassnode 的同類模型；只作讀值')


# 2026-11-04 使用者要求（6M–12M 與 12M–18M 成本線，原圖用 Bitview／BRK）：兩個年齡層的平均買價（已實現價格）。資料 Bitview（bitview.get）。
#   6–12 個月線跌破 12–18 個月線（死叉）大致在熊底附近，重新上穿（金叉）在主升段前後；交叉日與間隔照實列出。只作讀值
AC_FROM, AC_X = '2015-01-01', '2012-01-01'   # 圖從 2015 起（2014 年 12–18 個月線還在反映 2012–13 年的幣，會把刻度拉到 10 美元）


def age_cost_viz(bv, px, last, step=4):
    a, b = bv['c612'], bv['c1218']
    D = [d for d in sorted(set(a) & set(b)) if d <= last]
    if len(D) < 1000: return None
    P = lambda d: px.get(d, bv['px'].get(d))
    xs = []
    for i in range(1, len(D)):
        if D[i] < AC_X: continue
        up0, up1 = a[D[i - 1]] > b[D[i - 1]], a[D[i]] > b[D[i]]
        if up0 != up1: xs.append(dict(date=D[i], kind='golden' if up1 else 'death', cost=round(a[D[i]]), price=round(P(D[i]) or 0)))
    for i, x in enumerate(xs):
        nx = xs[i + 1] if i + 1 < len(xs) else None
        x['days_to_next'] = dn(nx['date']) - dn(x['date']) if nx else None
    d1 = D[-1]; lx = xs[-1] if xs else None
    c3 = bv.get('c36') or {}; c1 = bv.get('c1m') or {}
    rows = thin([[dn(d), round(P(d)) if P(d) else None, round(a[d]), round(b[d]), round(c3[d]) if d in c3 else None, round(c1[d]) if d in c1 else None] for d in D if d >= AC_FROM], step)
    return dict(date=d1, src='Bitview', rows=rows, crosses=[x for x in xs if x['date'] >= AC_FROM], c612=round(a[d1]), c1218=round(b[d1]),
                gap_pct=round((a[d1] / b[d1] - 1) * 100, 1), price=round(P(d1)), last_cross=lx, days_since=dn(d1) - dn(lx['date']) if lx else None,
                c36=_c36_view(c3, P, D, d1), c1m=_c1m_view(c1, P, D, d1, bv.get('sth') or {}),
                note='Bitview：6–12 個月＝6–9、9–12 個月兩段的已實現市值合計 ÷ 供給合計；12–18 個月＝age_1y_to_18m_realized_price；3–6 個月＝3–4、4–5、5–6 個月三段合計；只作讀值')


# 2026-11-05 使用者要求（X 帳號掃描：CryptoQuant 的 Trader Realized Price、短期持有者成本）：1 週–1 個月持幣成本（Bitview age_1w_to_1m_realized_price）＝最近一個月進場、
#   還沒動的人的平均買價。列出和收盤的距離、30 天變化、這次在線上／線下連續幾天、和短期持有者成本的距離。只作讀值
def _c1m_view(c1, P, D, d1, sth):
    DD = [d for d in D if d in c1 and P(d)]
    if not DD or DD[-1] != d1: return None
    above = P(d1) >= c1[d1]; k = len(DD) - 1
    while k > 0 and (P(DD[k - 1]) >= c1[DD[k - 1]]) == above: k -= 1
    return dict(cost=round(c1[d1]), price=round(P(d1)), gap_pct=round((P(d1) / c1[d1] - 1) * 100, 1), above=above, since=DD[k], days=len(DD) - k,
                chg30=round(c1[d1] - c1[DD[-31]]) if len(DD) > 31 else None, sth=round(sth[d1]) if sth.get(d1) else None,
                vs_sth_pct=round((c1[d1] / sth[d1] - 1) * 100, 1) if sth.get(d1) else None)


# 2026-11-04 使用者要求（3–6 個月持幣成本，價格上穿後的天數）：價格由下往上穿越 3–6 個月成本的日子。熊市後的第一次（之前在線下 ≥ 250 天）另外標出，
#   列出之後 180 天內的最高收盤與天數（「約 80 天到頂」只有 2019 年吻合：2015、2023 的半年高點在 170 天後）。只作讀值，不做到頂倒數
C36_BEAR = 250


def _c36_view(c3, P, D, d1):
    if not c3: return None
    DD = [d for d in D if d in c3 and P(d)]
    ups, below = [], 0
    for i, d in enumerate(DD):
        if P(d) < c3[d]: below += 1; continue
        if below >= 30 and d >= '2012-01-01':
            w = [x for x in DD[i:] if dn(x) - dn(d) <= 180]; hi = max(w, key=P)
            ups.append(dict(date=d, below=below, price=round(P(d)), cost=round(c3[d]), bear=below >= C36_BEAR,
                            hi=dict(date=hi, price=round(P(hi)), days=dn(hi) - dn(d)), done=dn(d1) - dn(d) >= 180))
        below = 0
    last_up = ups[-1] if ups else None
    above = P(d1) >= c3[d1]
    return dict(cost=round(c3[d1]), price=round(P(d1)), gap_pct=round((P(d1) / c3[d1] - 1) * 100, 1), above=above,
                chg30=round(c3[d1] - c3[DD[-31]]) if len(DD) > 31 else None, ups=[u for u in ups if u['date'] >= AC_FROM],
                since=dict(date=last_up['date'], days=dn(d1) - dn(last_up['date'])) if above and last_up else None)


# 2026-11-04 使用者要求（Glassnode 週報〈Retesting the Breakout〉）：價格和下方各條成本線、均線放在同一張圖。
#   均線用統一收盤（px：Kraken 優先、更早 CoinMetrics）；短期持有者成本、真實市場均價、實現價、長期持有者成本用 Bitview（同一家）。
#   只作讀值：列出價格上下各條線的位置與距離，不說「守住就延續」
#   2026-11-09 使用者要求（國外 X 多用 50 週均線看牛熊）：50 週均線改用週收盤算，和週線圖一樣——週日的日收盤＝週收盤，
#   每天的值＝最近 49 根完成週 K 的收盤＋當天收盤，再平均（週日當天就是正式的週線值）；原本是 350 日均線。
#   另加 w50：最近一根週 K 收在上／下、連幾週、上一次穿越、2013 年起每次週收盤跌破後幾週收回，和 200 日均線是否同調
LV_FROM, LV_NEAR = '2025-06-01', 8
LV_KEYS = ('sma200', 'sma365', 'w50', 'sth', 'tmm', 'rp', 'lth', 'act')   # 2026-11-05 加 act：活躍投資人成本（Bitview active_price，Cointime）；2026-11-09 sma350 → w50
W50_FROM = '2013-01-01'


def _w50(D, P):
    """每天的 50 週均線（週線算法）：最近 49 根完成週 K 的收盤＋當天收盤，平均。週日的收盤是週收盤。"""
    out, wk = [None] * len(D), []
    for i, d in enumerate(D):
        if len(wk) >= 49: out[i] = (sum(wk[-49:]) + P[i]) / 50
        if dt.date.fromisoformat(d).weekday() == 6: wk.append(P[i])
    return out


def _w50_read(D, P, W, sma200):
    S = [i for i, d in enumerate(D) if W[i] and d >= W50_FROM and dt.date.fromisoformat(d).weekday() == 6]
    if len(S) < 2: return None
    up = [P[i] > W[i] for i in S]; j = len(S) - 1; i = S[j]
    run = 1
    while run <= j and up[j - run] == up[j]: run += 1
    xs = [k for k in range(1, len(S)) if up[k] != up[k - 1]]
    cross = None
    if xs:
        k = xs[-1]; pr = 1
        while pr < k and up[k - 1 - pr] == up[k - 1]: pr += 1
        cross = dict(date=D[S[k]], up=up[k], prev_run=pr)
    brk = []
    for k in xs:
        if up[k]: continue
        nx = next((m for m in xs if m > k), None)
        brk.append(dict(date=D[S[k]], price=round(P[S[k]]), ma=round(W[S[k]]), weeks=nx - k if nx else None))
    s2 = sma200(i)
    out = dict(date=D[i], close=round(P[i]), ma=round(W[i]), dist_pct=round((P[i] / W[i] - 1) * 100, 1), above=up[j], run=run, cross=cross,
               sma200=round(s2) if s2 else None, above200=P[i] > s2 if s2 else None, breaks=brk, since=W50_FROM)
    n = len(D) - 1
    if n != i and W[n]:   # 週中：本週還沒收，先用當天收盤代入
        s2 = sma200(n)
        out['live'] = dict(date=D[n], price=round(P[n]), ma=round(W[n]), dist_pct=round((P[n] / W[n] - 1) * 100, 1), above=P[n] > W[n],
                           sma200=round(s2) if s2 else None, above200=P[n] > s2 if s2 else None)
    return out


def levels_viz(bv, px, last, step=2):
    D = sorted(d for d in px if d <= last)
    P = [px[d] for d in D]; n = len(D)
    if n < 400: return None
    cs = [0.0]
    for v in P: cs.append(cs[-1] + v)
    sma = lambda i, w: (cs[i + 1] - cs[i + 1 - w]) / w if i >= w - 1 else None
    bvv = lambda k, d: (bv.get(k) or {}).get(d)
    W = _w50(D, P)
    def row(i):
        d = D[i]; vals = [sma(i, 200), sma(i, 365), W[i]] + [bvv(k, d) for k in ('sth', 'tmm', 'rp', 'lth', 'act')]
        return [dn(d), round(P[i])] + [round(v) if v else None for v in vals]
    rows = thin([row(i) for i in range(n) if D[i] >= LV_FROM], step)
    i = n - 1; c = P[i]; now = row(i)
    levels = sorted([dict(key=k, value=v, dist_pct=round((v / c - 1) * 100, 1)) for k, v in zip(LV_KEYS, now[2:]) if v], key=lambda x: -x['value'])
    near = [x for x in levels if x['value'] < c and x['dist_pct'] >= -LV_NEAR]
    # 2026-11-05 使用者要求（X 帳號掃描：Glassnode「85K 一直把價格擋回來」）：活躍投資人成本今年收在上方的天數、最近一次穿越。只作讀值
    A = bv.get('act') or {}; act = None
    if A.get(D[i]):
        y0 = D[i][:4] + '-01-01'; YD = [d for d in D if d >= y0 and A.get(d)]; ab = [d for d in YD if px[d] > A[d]]
        AD = [d for d in D if A.get(d)]; xs = [AD[k] for k in range(1, len(AD)) if (px[AD[k]] > A[AD[k]]) != (px[AD[k - 1]] > A[AD[k - 1]])]
        act = dict(value=round(A[D[i]]), dist_pct=round((A[D[i]] / c - 1) * 100, 1), above=c > A[D[i]], ytd_days=len(YD), ytd_above=len(ab),
                   last_above=ab[-1] if ab else None, last_cross=dict(date=xs[-1], up=px[xs[-1]] > A[xs[-1]]) if xs else None)
    return dict(date=D[i], price=round(c), levels=levels, near=dict(pct=LV_NEAR, lo=min(x['value'] for x in near), hi=max(x['value'] for x in near), keys=[x['key'] for x in near]) if near else None,
                act=act, w50=_w50_read(D, P, W, lambda k: sma(k, 200)), rows=rows,
                note='價格、200／365 日均線、50 週均線（週收盤算法：最近 49 根週 K 收盤＋當天收盤）（統一收盤）與 Bitview 的短期持有者成本、真實市場均價、實現價、長期持有者成本、活躍投資人成本（rows 第 10 欄）；只作讀值')


# 2026-11-05 使用者要求（Look Into Bitcoin〈Bitcoin Cycle Capital Flows〉）：已實現市值加權的幣齡，1 個月內換手（投機、新錢）與 1–2 年沒動（長線、循環投資人）
#   各佔全體已實現市值的 %（Bitview）。頂部時 1 個月內的比例衝高（2017 年 66%、2021 年 51%），熊底時 1–2 年的比例最高（2019 年 42%、2022 年 47%）。只作讀值
CF_FROM = '2015-06-01'


def _peaks(ser, D, sep=500, top=6, floor=0):
    out = []
    for d in sorted(D, key=lambda x: -ser[x]):
        if ser[d] < floor: break
        if any(abs(dn(d) - dn(p)) < sep for p in out): continue
        out.append(d)
        if len(out) == top: break
    return sorted(out)


# 2026-12-02（運營長文 session 拆 Bitview 年齡帶時發現，使用者要求轉來）：1–2 年那條偶爾一天跳一階。
#   2026-11-22 一天 +4.5 點：一年前（2025-11-22）一天移動的大批幣（一個月內那條同一天 +4.4 點）剛好滿一年，30 天升幅的大半是這一階。
#   幣只能「滿一年」才進到 1–2 年這段，所以單日往上跳一定是整批幣滿一年（age1），是時間到，不等於新的長線買盤（那批幣當初也可能只是交易所或託管整理錢包）。
#   往下跳：一年前同一天附近有一階往上（至少一半大小）＝同一批幣滿兩年離開（age2），也是時間到；其他往下跳＝整批移動（move），可能是賣出或整理錢包。
#   看法和強度用「扣掉 age1／age2 階梯」的 30 天變化（rows 第 5 欄是扣掉之後的累計線，只看變化、不看高低）；整批移動不扣。
CF_STEP, CF_TOL = 1.0, 3   # 一天變化至少 1 個百分點算一階（平常一天中位數 0.04 點）；滿兩年配對容許差幾天


def _cf_steps(a, b):
    """1–2 年那條的單日階梯：[(日期, 變化, 種類, 一年前同批的日期, 那天一個月內那條的單日變化)]"""
    D = sorted(b); out = []
    for k in range(1, len(D)):
        d, v = D[k], b[D[k]] - b[D[k - 1]]
        if D[k] < '2013-01-01' or abs(v) < CF_STEP or dn(d) - dn(D[k - 1]) > 2: continue   # 2013 起找（滿兩年要配到前一年的階梯），輸出只留 CF_FROM 起
        if v > 0:
            cand = [x for x in D if abs(dn(x) - dn(d) + 365) <= CF_TOL and x in a and _prev(a, x) is not None]
            src = max(cand, key=lambda x: a[x] - _prev(a, x), default=None)
            out.append((d, round(v, 2), 'age1', src, round(a[src] - _prev(a, src), 2) if src else None))
        else:
            up = [s for s in out if s[2] == 'age1' and abs(dn(s[0]) - dn(d) + 365) <= CF_TOL and s[1] >= -v / 2]
            out.append((d, round(v, 2), 'age2' if up else 'move', up[0][0] if up else None, None))
    return [x for x in out if x[0] >= CF_FROM]


def _prev(ser, d):
    ks = [x for x in ser if dn(d) - 2 <= dn(x) < dn(d)]
    return ser[max(ks)] if ks else None


def capflow_viz(bv, px, last, step=3):
    a, b = bv.get('cf1m') or {}, bv.get('cf12') or {}
    D = [d for d in sorted(set(a) & set(b)) if CF_FROM <= d <= last]
    if len(D) < 800: return None
    P = lambda d: px.get(d, bv['px'].get(d))
    d1 = D[-1]; back = lambda k: max((d for d in D if dn(d) <= dn(d1) - k), default=None)
    d30, d365 = back(30), back(365)
    st = [x for x in _cf_steps(a, {d: v for d, v in b.items() if d <= last}) if x[0] <= last]
    cum, adj = 0.0, {}
    sd = {x[0]: x[1] for x in st if x[2] in ('age1', 'age2')}
    for d in D: cum += sd.get(d, 0.0); adj[d] = b[d] - cum
    rows = thin([[dn(d), round(P(d)) if P(d) else None, round(a[d], 1), round(b[d], 1), round(adj[d], 2)] for d in D], step)
    s30 = round(sum(v for d, v, k, *_ in st if k in ('age1', 'age2') and d30 and d30 < d <= d1), 2)
    return dict(date=d1, src='Bitview', price=round(P(d1)), m1=round(a[d1], 1), y12=round(b[d1], 1),
                m1_30=round(a[d30], 1) if d30 else None, y12_30=round(b[d30], 1) if d30 else None, m1_1y=round(a[d365], 1) if d365 else None, y12_1y=round(b[d365], 1) if d365 else None,
                steps=[list(x) for x in st], step30=s30, adj30=round(b[d1] - b[d30] - s30, 2) if d30 else None,
                peaks_m1=[[d, round(a[d], 1)] for d in _peaks(a, D, floor=15)], peaks_y12=[[d, round(b[d], 1)] for d in _peaks(b, D, floor=25)],
                rows=rows, note='Bitview：1 個月內＝<1h、1h–1d、1d–1w、1w–1m 四段已實現市值合計；1–2 年＝1y–18m、18m–2y；÷ 全體已實現市值；rows 第 5 欄＝1–2 年扣掉整批滿一年／滿兩年的階梯（只看變化）；steps＝[日期, 一天變化, age1 滿一年／age2 滿兩年離開／move 整批移動, 一年前同批的日期, 那天一個月內那條的單日變化]；只作讀值')


# 2026-11-07 指標擴充（取代 2026-11-05 的四項短期持有者百分位版「短期壓力分數」）：本站自製的一對讀值，只用每日收盤。
#   動能品質（0–1）：近 21 天日報酬的平均 ÷ 標準差 × √21（t 值），再用常態分布換成 0–1（Φ(0.7 × t)）。漲得又快又穩接近 1，跌得又快又穩接近 0。
#   賣壓累積（0–100）：用「短線動能」累加——日報酬的指數加權平均 ÷ 指數加權標準差 × √10（跨度 10 天，越近的日子權重越大），再用常態分布換成 0–1。
#     短線動能低於 0.45 時每天加 20 ×（0.45 − 短線動能），高於 0.45 時每天減 20 ×（短線動能 − 0.45），夾在 0–100。沒有歸零規則。
#     弱勢拖得越久累積越高（急跌一兩天不會馬上到 100），反彈當天就會回落，持續上漲才降回 0。
#   2026-11-11 使用者決定：原本用 21 天動能累加（加 30、減 50、動能到 0.7 直接歸零），反彈時幾乎不回落，11/07 就到 100、比參考讀數早三天。
#     對照一整年的逐日參考讀數重新校準：平均差距從約 24 點降到約 12 點、整年平均不偏高也不偏低。歷史讀數全部照新算法重算。
#     底部組合的回測沒有因此變好（90 天後上漲比例和任一天進場差不多），換的理由只有貼近度；門檻或加減比例稍微動一點，整條線的高低會差很多，不要隨手調。
#   2026-11-11 稍晚，使用者決定「上線平均版」：賣壓累積＝上面那條（慢線）和一條反應快的線各佔一半。
#     快線：當天報酬 ÷ 近 30 天日報酬的標準差，取 5 天指數平均 u；u < 0 時每天加 12 × |u|^0.7，u > 0 時每天減 14 × u^0.7，夾在 0–100。
#       大跌當天就會加很多（慢線一天最多加 9 分），行情很安靜時小跌也算數。
#     為什麼不直接換成快線：對照三段共約 1,500 天的參考讀數，快線比較貼近（平均差距 13／14／11 分，慢線 21／20／12），
#       但它在連跌的行情裡太早到 100：2012 年起和慢線同一波的 26 次裡，日期不同的 23 次有 20 次比較早，急跌時進場價高出 16–41%
#       （2018-01、2018-03、2018-11、2020-03、2021-05、2026-02），之後 60 天最深中位 −16%（慢線 −11%）。慢線的優勢就是它慢。
#       也試過快線到 100 之後等價格止跌再算（十種確認條件）、快慢各進一半，都救不了。
#     取平均：到 100 要兩條都到，所以時間跟慢線走（26 次裡 21 次同一天、其餘差 1–3 天），進場結果不變；
#       100 以下的讀數反應變快、比較貼近（平均差距 16／13／11 分）。快線佔 25%、50%、75% 時到 100 的次數和進場結果都一樣，取 50%。
#       幾天內就反轉的低點還是到不了 100（2022-11 讀 83、2024-09 讀 87），那是慢線的代價，不要為了抓它們把快線的比重調到 100%。
#     歷史讀數全部照平均版重算。兩條線都有路徑依賴，一定要從 2011 年一路算下來。
#   底部組合＝賣壓 100 且動能 < 0.3（和上一次相隔 60 天以上才算新的一次）。回測照實列出：30／90 天後漲跌、等賣壓回到 0 再出場的結果、分年代；
#   強勢動能（賣壓 0 且動能 > 0.85）之後多半繼續漲，不是頂部訊號，也照實列出。只作讀值、不是買賣訊號。
SX_N, SX_K, SX_FROM, SX_GAP = 21, 0.7, '2012-06-01', 60      # 動能品質：近 21 天的 t 值 × 0.7
SX_RN, SX_RK, SX_TH, SX_UP, SX_DN = 10, 1.0, 0.45, 20, 20   # 賣壓累積的慢線：短線動能的跨度、係數；門檻、每天加、每天減
SX_FN, SX_FM, SX_FUP, SX_FDN, SX_FP, SX_FW = 5, 30, 12, 14, 0.7, 0.5   # 賣壓累積的快線：平均天數、波動天數；每天加、每天減的係數、次方；快線佔的比重


# 2026-11-11 使用者要求（和相對未實現獲利合併回測）：賣壓累積到 100 時，看當天的相對未實現獲利（未實現獲利 ÷ 市值，Bitview）在不在 37.5% 以下
#   （＝oc_extra.RUP_NEAR，近地板區的上緣）。2012 年起賣壓在 100 的日子：37.5% 以下的一年後全部上漲，37.5% 以上的一年後多半更低
#   （熊市前半段也常到 100）。結果寫在 rupf：by_day 是「賣壓在 100 的每一天」，by_ev 是「每一次底部組合」。門檻寫死，只作讀值
SX_RUP = 37.5


# 2026-12-15 使用者：「加這個視圖」（Murphy 12/15 公開帖：BRS 趨勢策略 2018-01-06 起本金 84 倍、直接持有 2.7 倍）。
#   用賣壓累積照同樣的想法做一個「照賣壓進出」的淨值，旁邊放最簡單的 50 日均線當對照，看好處是不是只是跟趨勢：
#   賣壓連兩天低於 25 就持有、連兩天 25 以上就空手；收盤連兩天在 50 日均線上就持有、連兩天在下就空手。訊號那天的下一天收盤成交，每次進出扣 0.15%（手續費 0.10%＋滑點 0.05%）。
#   規則事先定、不挑最好的：門檻 0／25／50／75 × 確認 0／1／3 天，從 2018-01-06 起的倍數差到 4 倍（SXT_GRID 照實列出範圍）。
#   起點會左右結論：2018-01-06 離 2017 年頂三週，是持有最難看的起點，所以另外算 2012 起每個月初各抱 4 年的勝負（SXT_ROLL）
SXT_FROM, SXT_TH, SXT_CF, SXT_MA, SXT_FEE, SXT_ROLL = '2018-01-06', 25, 1, 50, 0.0015, 4
SXT_PH = (('2018 熊市', '2018 bear', '2018-01-06', '2018-12-15'), ('2019–21 牛市', '2019–21 bull', '2018-12-15', '2021-11-10'), ('2021–22 熊市', '2021–22 bear', '2021-11-10', '2022-11-21'),
          ('2022–25 牛市', '2022–25 bull', '2022-11-21', '2025-10-06'), ('2025 年 10 月起', 'Since Oct 2025', '2025-10-06', None))


def _sx_trend(D, P, R, dn, step=3):
    n = len(D); ma = [None] * n; sm = 0.0
    for i in range(n):
        sm += P[i] - (P[i - SXT_MA] if i >= SXT_MA else 0)
        if i >= SXT_MA - 1: ma[i] = sm / SXT_MA
    sig_s = lambda th: (lambda i: None if R[i] is None else R[i] < th)
    sig_m = lambda i: None if ma[i] is None else P[i] > ma[i]
    def run(sig, a, b, cf, sw=None):
        pos, want, cnt, eq, E, tr = False, None, 0, 1.0, [1.0], 0
        for i in range(a + 1, b + 1):
            if pos: eq *= P[i] / P[i - 1]
            s = sig(i - 1)
            if s is not None:
                cnt = cnt + 1 if s == want else 1; want = s
                if want != pos and cnt > cf:
                    pos = want; eq *= 1 - SXT_FEE; tr += 1
                    if sw is not None: sw.append((i, pos))   # 第 i 天收盤成交
            E.append(eq)
        return E, pos, tr
    def st(E):
        pk, mdd = E[0], 0.0
        for v in E: pk = max(pk, v); mdd = min(mdd, v / pk - 1)
        r = [E[i] / E[i - 1] - 1 for i in range(1, len(E))]; m = sum(r) / len(r); sd = (sum((x - m) ** 2 for x in r) / len(r)) ** 0.5
        return dict(x=round(E[-1], 2), mdd=round(mdd * 100, 1), sh=round(m / sd * 365 ** 0.5, 2) if sd else None)
    try: a = next(i for i, d in enumerate(D) if d >= SXT_FROM)
    except StopIteration: return None
    b = n - 1
    if b - a < 365: return None
    hold = lambda i: True
    sw = []; Eh, _, _ = run(hold, a, b, 0); Es, ps, ts = run(sig_s(SXT_TH), a, b, SXT_CF, sw); Em, pm, tm = run(sig_m, a, b, SXT_CF)
    # 2026-12-15 使用者：「把賣壓累積的分數也畫出一條線，在線上標出 25」：rows 第 5 欄是當天賣壓；最近 400 天逐日、更早每 step 天一筆（規則 ㊾）
    rows = [[dn(D[a + j]), round(P[a + j]), round(Eh[j], 3), round(Es[j], 3), round(Em[j], 3), round(R[a + j], 1)] for j in range(b - a + 1) if j % step == 0 or j >= b - a - 400]
    held, t0 = [], None   # 照賣壓持有的期間 [買進那天, 賣出那天（還在持有＝最後一天）]，買賣價和那天的賣壓
    for i, on in sw:
        if on: t0 = i
        elif t0 is not None: held.append([dn(D[t0]), dn(D[i]), round(P[t0]), round(P[i])]); t0 = None
    if t0 is not None: held.append([dn(D[t0]), dn(D[b]), round(P[t0]), None])
    grid = [run(sig_s(th), a, b, cf)[0][-1] for th in (0.5, 25, 50, 75) for cf in (0, 1, 3)]
    ix = lambda d: next((i for i, x in enumerate(D) if x >= d), None)
    ph = []
    for zh, en, d0, d1 in SXT_PH:
        i, j = ix(d0), ix(d1) if d1 else b
        if i is None or j is None or j <= i: continue
        f = lambda sig, cf: round((run(sig, i, j, cf)[0][-1] - 1) * 100)
        ph.append(dict(zh=zh, en=en, a=D[i], b=D[j], hold=f(hold, 0), spi=f(sig_s(SXT_TH), SXT_CF), ma=f(sig_m, SXT_CF)))
    W = SXT_ROLL * 365; ro = dict(n=0, s_win=0, m_win=0, s_dd=0, m_dd=0, s_sh=0, m_sh=0)
    for i in [k for k, d in enumerate(D) if d[8:] == '01' and d >= '2012-06-01' and k + W <= b]:
        h = st(run(hold, i, i + W, 0)[0]); s_ = st(run(sig_s(SXT_TH), i, i + W, SXT_CF)[0]); m_ = st(run(sig_m, i, i + W, SXT_CF)[0])
        ro['n'] += 1; ro['s_win'] += s_['x'] > h['x']; ro['m_win'] += m_['x'] > h['x']; ro['s_dd'] += s_['mdd'] > h['mdd']; ro['m_dd'] += m_['mdd'] > h['mdd']
        ro['s_sh'] += (s_['sh'] or 0) > (h['sh'] or 0); ro['m_sh'] += (m_['sh'] or 0) > (h['sh'] or 0)
    ro.update(first=next(d for d in D if d[8:] == '01' and d >= '2012-06-01'), yrs=SXT_ROLL)
    return dict(start=D[a], th=SXT_TH, cf=SXT_CF, ma=SXT_MA, fee=SXT_FEE * 100, rows=rows, held=held, hold=st(Eh), spi=dict(st(Es), pos=ps, tr=ts), mab=dict(st(Em), pos=pm, tr=tm),
                grid=[round(min(grid), 1), round(max(grid), 1)], ph=ph, roll=ro)


def stress_viz(bv, px, last, step=3, keep=1095):
    P_ = lambda d: px.get(d) or (bv.get('px') or {}).get(d)
    D = [d for d in sorted(set(px) | set(bv.get('px') or {})) if '2011-06-01' <= d <= last and P_(d)]
    if len(D) < 1500: return None
    P = [P_(d) for d in D]; n = len(D)
    lr = [0.0] + [math.log(P[i] / P[i - 1]) for i in range(1, n)]
    Phi = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
    S, R, r = [None] * n, [None] * n, 0.0
    al, em, ev2 = 2 / (SX_RN + 1), 0.0, 0.0   # 短線動能：日報酬與日報酬平方的指數加權平均
    af, u, rf = 2 / (SX_FN + 1), 0.0, 0.0     # 快線：當天報酬 ÷ 近 30 天標準差的 5 天指數平均 u，和它累加出來的分數
    for i in range(1, n):
        em += al * (lr[i] - em); ev2 += al * (lr[i] ** 2 - ev2)
        if i >= SX_FM + 2:
            w = lr[i - SX_FM + 1: i + 1]; m = sum(w) / SX_FM; sd = (sum((a - m) ** 2 for a in w) / (SX_FM - 1)) ** 0.5
            u += af * ((lr[i] / sd if sd > 0 else 0.0) - u)
            rf = min(100.0, rf + SX_FUP * (-u) ** SX_FP) if u < 0 else max(0.0, rf - SX_FDN * u ** SX_FP)
        if i < SX_N: continue
        w = lr[i - SX_N + 1: i + 1]; m = sum(w) / SX_N; sd = (sum((a - m) ** 2 for a in w) / (SX_N - 1)) ** 0.5
        s = Phi(SX_K * m / sd * math.sqrt(SX_N)) if sd > 0 else 0.5
        if i > 3 * SX_RN:   # 前 30 天指數加權還沒穩定，不累加
            f = Phi(SX_RK * em / max(1e-12, ev2 - em * em) ** 0.5 * math.sqrt(SX_RN))
            r = min(100.0, r + SX_UP * (SX_TH - f)) if f < SX_TH else max(0.0, r - SX_DN * (f - SX_TH))
        S[i], R[i] = s, (1 - SX_FW) * r + SX_FW * rf
    i0 = next(i for i, d in enumerate(D) if d >= SX_FROM)
    fwd = lambda i, h: (P[i + h] / P[i] - 1) * 100 if i + h < n else None
    med = lambda v: round(sorted(v)[len(v) // 2], 1) if v else None
    def stat(ix, h):
        v = [x for x in (fwd(i, h) for i in ix) if x is not None]
        return dict(n=len(v), up=sum(x > 0 for x in v), med=med(v), worst=round(min(v), 1) if v else None)
    def base(h):
        v = [x for x in (fwd(i, h) for i in range(i0, n)) if x is not None]
        return dict(up=round(sum(x > 0 for x in v) / len(v) * 100), med=med(v))
    def eps(cond):
        out, lastk = [], -10 ** 9
        for i in range(i0, n):
            if cond(i):
                if i - lastk > SX_GAP: out.append(i)
                lastk = i
        return out
    bot = eps(lambda i: R[i] >= 99.5 and S[i] < 0.3)
    ev = []
    for i in bot:
        j = next((k for k in range(i + 1, n) if R[k] == 0), None)
        ev.append(dict(date=D[i], price=round(P[i]), f30=None if fwd(i, 30) is None else round(fwd(i, 30), 1), f90=None if fwd(i, 90) is None else round(fwd(i, 90), 1),
                       exit=D[j] if j else None, ret=round((P[j] / P[i] - 1) * 100, 1) if j else None, days=(j - i) if j else None,
                       dip=round((min(P[i:(j if j else n - 1) + 1]) / P[i] - 1) * 100, 1)))
    done = [e for e in ev if e['ret'] is not None]
    RU = bv.get('rup') or {}; rupf = None
    if len(RU) > 1500:
        for e in ev: e['rup'] = RU.get(e['date'])
        def dstat(ix, h):
            v = [x for x in (fwd(i, h) for i in ix) if x is not None]
            return dict(n=len(v), up=round(sum(x > 0 for x in v) / len(v) * 100), med=med(v)) if v else None
        def grp(lo):
            ix = [i for i in range(i0, n) if R[i] >= 99.5 and RU.get(D[i]) is not None and (RU[D[i]] <= SX_RUP) == lo]
            E = [e for e in ev if e.get('rup') is not None and (e['rup'] <= SX_RUP) == lo]; Ed = [e for e in E if e['ret'] is not None]
            return dict(days=len(ix), d90=dstat(ix, 90), d365=dstat(ix, 365), n=len(E), f90=stat([D.index(e['date']) for e in E], 90),
                        ex=dict(n=len(Ed), win=sum(e['ret'] > 0 for e in Ed), med=med([e['ret'] for e in Ed]), dip=med([e['dip'] for e in Ed])))
        rupf = dict(th=SX_RUP, lo=grp(True), hi=grp(False), base90=base(90), base365=base(365),
                    value=RU.get(D[n - 1]), now=None if R[n - 1] < 99.5 or RU.get(D[n - 1]) is None else 'lo' if RU[D[n - 1]] <= SX_RUP else 'hi')
        # 2026-12-15 使用者：「把相對未實現獲利放入賣壓的圖裡一起看」→「加這個視圖」：逐日 [日, 價, 賣壓, 相對未實現獲利 %]（最近 400 天逐日、更早每 step 天）；
        #   sp＝賣壓在 100 的期間，依當天相對未實現獲利分成低檔（≤37.5%）和高檔兩組（連續同組的日子併一段，隔 3 天內算連續）；
        #   pend＝低檔那組的底部組合還沒滿一年的：那天的價格和到今天的漲跌（一年後全部上漲只算滿一年的，這幾次要照實列）
        ix_ = [i for i in range(i0, n) if RU.get(D[i]) is not None]
        rrows = [[dn(D[i]), round(P[i]), round(R[i]), round(RU[D[i]], 1)] for i in ix_ if (n - 1 - i) % step == 0 or i >= n - 400 or i == ix_[-1]]
        sp, cur = [], None
        for i in ix_:
            if R[i] < 99.5: continue
            g = 'lo' if RU[D[i]] <= SX_RUP else 'hi'
            if cur and cur[2] == g and i - cur[3] <= 3: cur[1] = dn(D[i]); cur[3] = i
            else:
                if cur: sp.append(cur[:3])
                cur = [dn(D[i]), dn(D[i]), g, i]
        if cur: sp.append(cur[:3])
        pend = [dict(date=e['date'], rup=e['rup'], price=e['price'], chg=round((P[n - 1] / e['price'] - 1) * 100, 1)) for e in ev
                if e.get('rup') is not None and e['rup'] <= SX_RUP and fwd(D.index(e['date']), 365) is None]
        rupf['rv'] = dict(rows=rrows, sp=sp, pend=pend, rdate=D[ix_[-1]])
    era = []
    for lo, hi in (('2012', '2017'), ('2018', '2022'), ('2023', last[:4])):
        x = [e for e in done if lo <= e['date'][:4] <= hi]
        era.append(dict(lo=lo, hi=hi, n=len(x), win=sum(e['ret'] > 0 for e in x)))
    top = eps(lambda i: R[i] == 0 and S[i] > 0.85)
    k = n - 1; d1 = D[k]; rk = round(R[k])
    z0 = next((j for j in range(k, i0, -1) if R[j - 1] == 0), None) if R[k] > 0 else None   # 這一段從 0 升上來的第一天
    at100 = next((k - j for j in range(k, i0, -1) if R[j] < 99.5), 0) if R[k] >= 99.5 else 0
    s2 = round(S[k], 2)   # 現況標籤用頁面上顯示的兩位小數判斷（0.296 顯示 0.30，就不說「已低於 0.3」）
    near = R[k] >= 60 and (R[k] >= 99.5 or s2 < 0.3 or (R[k] >= 75 and s2 < 0.35))
    state = 'bottom' if R[k] >= 99.5 and s2 < 0.3 else 'near' if near else 'build' if R[k] > 0 else 'strong' if s2 > 0.85 else 'calm'
    cut = dn(d1) - keep
    rows = [[dn(D[i]), round(P[i]), round(R[i]), round(S[i], 3)] for i in range(i0, n) if dn(D[i]) >= cut or (n - 1 - i) % step == 0]
    b7 = D.index(d1) - 7
    return dict(date=d1, price=round(P[k]), r=rk, s=round(S[k], 2), r7=round(R[b7]), s7=round(S[b7], 2), state=state,
                rise_from=D[z0] if z0 else None, at100=at100, max30=round(max(R[k - 29: k + 1])),
                ev=ev, f30=stat(bot, 30), f90=stat(bot, 90), base30=base(30), base90=base(90),
                ex=dict(n=len(done), win=sum(e['ret'] > 0 for e in done), med=med([e['ret'] for e in done]), days=med([e['days'] for e in done]), dip=med([e['dip'] for e in done])),
                era=era, top=dict(n=len(top), f90=stat(top, 90), last=D[top[-1]] if top else None), since=SX_FROM, rupf=rupf, trend=_sx_trend(D, P, R, dn),
                prm=dict(n=SX_N, k=SX_K, rn=SX_RN, rk=SX_RK, th=SX_TH, up=SX_UP, dn=SX_DN, fn=SX_FN, fm=SX_FM, fup=SX_FUP, fdn=SX_FDN, fp=SX_FP, fw=SX_FW), rows=rows,
                note='本站自製，只用每日收盤：動能品質＝Φ(0.7 × 近 21 天報酬 t 值)；賣壓累積＝兩條線各佔一半（0–100）：慢線在短線動能（跨度 10 天的指數加權）低於 0.45 時累加、高於時以同樣速度遞減；快線用「當天報酬 ÷ 近 30 天波動」的 5 天平均加減，大跌當天就反應；到 100 要兩條都到；2026-11-11 起改成這個平均版，歷史讀數重算；只作讀值、不是買賣訊號')



# 2026-11-11 使用者要求：短期持有者集中止盈／集中認賠訊號（本站自製，Bitview 免費資料）。
#   輸入：持有未滿 6 個月的幣每天的已實現獲利、已實現虧損（美元；Bitview 依持有時間分組，1 個月內＋1–6 個月兩組相加，比 155 天的短期持有者定義多出第 155–180 天的幣）
#         ÷ 短期持有者已實現市值（短期持有者成本 × 短期持有者供給）→ 每天賣出實現的獲利／虧損佔這群人總成本的比例，跨年份才能比。
#   算法：5 日指數平均 → 和自己近 105 天比的 z 分數（今天 − 105 天平均）÷ 105 天標準差。已實現獲利強度＝獲利那條的 z、已實現虧損強度＝虧損那條的 z；圖上認賠畫成負值。
#         強度 > 2＝集中止盈／集中認賠。相隔 14 天以上才算新的一次。
#   2012 年起回測（2026-11-11）：集中認賠 64 次，30 天後 54% 上漲、中位 +1.7%，90 天後 56%、+10.6%，和任一天（57%、+3.0%；60%、+10.1%）沒有差別，不是低風險訊號。
#     集中止盈 57 次，整體也不是壞事（90 天後 63% 上漲、+12.6%）；差別在位置：收盤在 200 日均線上方時 31 次裡 27 次 90 天後上漲（中位 +35%），
#     在 200 日均線下方時 23 次只有 7 次上漲（中位 −8%，同條件任一天 48%、−1.9%）＝下跌趨勢裡的反彈被拿來出貨。視窗 90／120 天、平滑 3／7 天結論相同。只作讀值
SS_EMA, SS_WIN, SS_TH, SS_GAP, SS_FROM = 5, 105, 2.0, 14, '2012-01-01'


def sthsig_viz(bv, px, last, step=3, keep=1095):
    G = lambda k: bv.get(k) or {}
    P_ = lambda d: px.get(d) or G('px').get(d)
    sth, sths = G('sth'), G('sths')
    D = [d for d in sorted(sth) if '2011-06-01' <= d <= last and P_(d) and sths.get(d)]
    if len(D) < 1500 or not G('ap1') or not G('al1'): return None
    n = len(D); P = [P_(d) for d in D]; al = 2 / (SS_EMA + 1)
    def ema(a, b, rel):   # 兩個年齡組相加；rel＝除以短期持有者已實現市值（%），否則留美元
        out, e = [None] * n, None
        for i, d in enumerate(D):
            x, y = G(a).get(d), G(b).get(d)
            if x is not None or y is not None:
                v = (x or 0) + (y or 0)
                if rel: v = v / (sth[d] * sths[d]) * 100
                e = v if e is None else e + al * (v - e)
            out[i] = e
        return out
    def zs(x):
        out = [None] * n
        for i in range(n):
            w = [v for v in x[max(0, i - SS_WIN + 1): i + 1] if v is not None]
            if len(w) < SS_WIN * 0.8 or x[i] is None: continue
            m = sum(w) / len(w); sd = (sum((v - m) ** 2 for v in w) / (len(w) - 1)) ** 0.5
            out[i] = (x[i] - m) / sd if sd > 0 else 0.0
        return out
    ep, el = ema('ap1', 'ap2', True), ema('al1', 'al2', True)
    up_, ul_ = ema('ap1', 'ap2', False), ema('al1', 'al2', False)
    ZP, ZL = zs(ep), zs(el)
    i0 = next(i for i, d in enumerate(D) if d >= SS_FROM and ZP[i] is not None and ZL[i] is not None)
    k = n - 1; d1 = D[k]
    if ZP[k] is None or ZL[k] is None: return None
    ma = [None] * n; s = 0.0
    for i in range(n):
        s += P[i] - (P[i - 200] if i >= 200 else 0)
        if i >= 199: ma[i] = s / 200
    fwd = lambda i, h: (P[i + h] / P[i] - 1) * 100 if i + h < n else None
    med = lambda v: round(sorted(v)[len(v) // 2], 1) if v else None
    def stat(ix, h):
        v = [x for x in (fwd(i, h) for i in ix) if x is not None]
        return dict(n=len(v), up=sum(x > 0 for x in v), med=med(v))
    def base(ix, h):
        v = [x for x in (fwd(i, h) for i in ix) if x is not None]
        return dict(up=round(sum(x > 0 for x in v) / len(v) * 100), med=med(v)) if v else None
    R = range(i0, n)
    reg = dict(all=lambda i: True, up=lambda i: ma[i] is not None and P[i] > ma[i], dn=lambda i: ma[i] is not None and P[i] <= ma[i])
    BASE = {r: dict(f30=base([i for i in R if f(i)], 30), f90=base([i for i in R if f(i)], 90)) for r, f in reg.items()}
    def side(Z):
        on = lambda i: Z[i] is not None and Z[i] > SS_TH
        eps, runs, lastk = [], [], -10 ** 9
        for i in R:
            if not on(i): continue
            if i - lastk > SS_GAP: eps.append(i)
            if runs and i - runs[-1][1] <= 2: runs[-1][1] = i   # 中間只斷一天的併成一段（畫底色帶用）
            else: runs.append([i, i])
            lastk = i
        cur = next((k - j for j in range(k, i0 - 1, -1) if not on(j)), k - i0 + 1) if on(k) else 0   # 目前連續幾天在門檻上
        rr = []
        for a, b in runs:
            pk = max(range(a, b + 1), key=lambda j: Z[j]); rr.append(dict(a=a, b=b, pk=pk))
        lr = rr[-1] if rr else None
        out = dict(on=on(k), days=cur, n=len(eps), ago=(k - lr['b']) if lr else None,
                   last=dict(start=D[lr['a']], end=D[lr['b']], days=lr['b'] - lr['a'] + 1, peak=round(Z[lr['pk']], 1), peak_date=D[lr['pk']], price=round(P[lr['a']])) if lr else None,
                   ev=[dict(date=D[i], price=round(P[i]), above200=bool(reg['up'](i)), f30=None if fwd(i, 30) is None else round(fwd(i, 30), 1), f90=None if fwd(i, 90) is None else round(fwd(i, 90), 1)) for i in eps if dn(D[i]) >= dn(d1) - 365])
        for r, f in reg.items(): out[r] = dict(f30=stat([i for i in eps if f(i)], 30), f90=stat([i for i in eps if f(i)], 90))
        return out, rr
    tp, rtp = side(ZP); cp, rcp = side(ZL)
    cut = dn(d1) - keep; rows = []; i = i0
    while i < n:   # 近 keep 天每天一筆；更早每 step 天一筆，取這幾天裡兩條各自的最大值（尖峰不會被抽掉）
        if dn(D[i]) >= cut: rows.append([dn(D[i]), round(P[i]), round(ZP[i], 2), round(-ZL[i], 2)]); i += 1; continue
        j = min(i + step, n); j = next((q for q in range(i + 1, j) if dn(D[q]) >= cut), j)
        rows.append([dn(D[j - 1]), round(P[j - 1]), round(max(ZP[i:j]), 2), round(-max(ZL[i:j]), 2)]); i = j
    runs = [[dn(D[r['a']]), dn(D[r['b']]), kd, dn(D[r['pk']]), round(Z[r['pk']], 1)] for kd, rr, Z in ((1, rtp, ZP), (0, rcp, ZL)) for r in rr]
    b7 = k - 7
    return dict(date=d1, price=round(P[k]), zp=round(ZP[k], 2), zl=round(ZL[k], 2), zp7=round(ZP[b7], 2), zl7=round(ZL[b7], 2),
                state='both' if tp['on'] and cp['on'] else 'tp' if tp['on'] else 'cap' if cp['on'] else 'none',
                profit_usd_m=round(up_[k] / 1e6), loss_usd_m=round(ul_[k] / 1e6), profit_pct=round(ep[k], 3), loss_pct=round(el[k], 3),
                above200=bool(reg['up'](k)), sma200=round(ma[k]) if ma[k] else None,
                tp=tp, cap=cp, base=BASE, runs=sorted(runs), rows=rows, since=D[i0], src='Bitview',
                prm=dict(ema=SS_EMA, win=SS_WIN, th=SS_TH, gap=SS_GAP),
                note='本站自製（Bitview）：持有未滿 6 個月的幣每天的已實現獲利／虧損 ÷ 短期持有者已實現市值，5 日指數平均後和自己近 105 天比的 z 分數；zp＝已實現獲利強度、zl＝已實現虧損強度（正值，圖上畫成負的），> 2＝集中止盈／集中認賠；'
                     'rows＝[日, 收盤, 已實現獲利強度, −已實現虧損強度]，近 3 年每天、更早每 3 天取最大；runs＝[起, 迄, 1 止盈／0 認賠, 峰值日, 峰值]；tp／cap 的 all／up／dn＝全部、收盤在 200 日均線上方、下方的訊號之後 30／90 天；只作讀值、不是買賣訊號')

# 2026-11-05 使用者要求（X 帳號掃描：頂部後 13 個月前幾輪跌 71–80%、這輪約 35%；回到前高花的時間比跌下去久）：各輪週期頂部之後，
#   每天收盤 ÷ 頂部收盤，畫在同一個「頂部後第幾天」的橫軸上。頂部用 model.json 的 cycle_tops（收盤價），價格用統一收盤。
#   每輪列出：今天這個天數時的位置、最低點（第幾天、跌幅）、從底部到重新站上頂部價花幾天。只作讀值，不推論這輪會怎麼走
CC_DAYS, CC_STEP = 1300, 3


def cycle_cmp_viz(px, tops, last):
    D = sorted(d for d in px if d <= last)
    if len(D) < 2000 or len(tops) < 2: return None
    I = {d: k for k, d in enumerate(D)}
    t_now = tops[-1][0]; n_now = dn(last) - dn(t_now)
    out = []
    for t, tp in tops:
        if t not in I: continue
        k0 = I[t]; top = px[t]; pts = []
        for k in range(k0, len(D)):
            n = dn(D[k]) - dn(t)
            if n > CC_DAYS: break
            pts.append((n, px[D[k]] / top))
        if len(pts) < 30: continue
        lo = min(pts, key=lambda p: p[1]); back = next((p[0] for p in pts if p[0] > lo[0] and p[1] >= 1), None)
        at = next((p for p in reversed(pts) if p[0] <= n_now), None)
        rows = [[n, round(r, 4)] for n, r in pts if n % CC_STEP == 0 or n == pts[-1][0]]
        out.append(dict(top=t, top_price=round(top), now=t == t_now, rows=rows,
                        at=dict(day=at[0], pct=round((at[1] - 1) * 100, 1)) if at else None,
                        low=dict(day=lo[0], pct=round((lo[1] - 1) * 100, 1), date=ds(dn(t) + lo[0]), price=round(top * lo[1])),
                        back_day=back, back_after_low=back - lo[0] if back else None))
    return dict(date=last, day_now=n_now, cycles=out, days=CC_DAYS,
                note='各輪週期頂部（model.json cycle_tops）之後每天收盤 ÷ 頂部收盤；at＝今天這個天數時的位置；low＝頂部後最低；back_day＝最低之後第一次收回頂部價的天數；只作讀值')


# 2026-12-11 月線 RSI（Jeffrey @jeffreyac 回我們「月線 RSI 連續頂背離之後要重置到 30 附近」，核對後使用者：「加」）
#   月收盤（統一收盤 PXC，2010-07 起）算 14 個月 Wilder RSI；這個月還沒收時用最新一天（open）。
#   頂背離＝月收盤創歷史新高的波段高點（也比之後 2 個月高），RSI 卻比上一個這樣的高點低，兩個都在 60 以上、相隔 24 個月內；2011 年 RSI 才剛算出來（暖身不夠），熊底從 2015 起
MRSI_LOWS = [('2014-06', '2015-12'), ('2018-06', '2019-06'), ('2022-01', '2023-03')]


def mrsi_viz(px, last, n=14):
    import datetime as dt
    D = sorted(d for d in px if d <= last and px[d])
    if not D: return None
    me = {}
    for d in D: me[d[:7]] = (d, px[d])
    K = sorted(me); C = [me[k][1] for k in K]; R = [None] * len(C); g = l = 0.0; GL = [None] * len(C)
    for i in range(1, len(C)):
        ch = C[i] - C[i - 1]; up, dn_ = max(ch, 0), max(-ch, 0)
        if i <= n: g += up / n; l += dn_ / n
        else: g = (g * (n - 1) + up) / n; l = (l * (n - 1) + dn_) / n
        if i >= n: R[i] = 100.0 if l == 0 else 100 - 100 / (1 + g / l); GL[i] = (g, l)
    d_last = dt.date.fromisoformat(me[K[-1]][0]); op = (d_last + dt.timedelta(days=1)).month == d_last.month
    fw = lambda i, h: round((C[i + h] / C[i] - 1) * 100) if i + h < len(C) - (1 if op else 0) else None
    ix = {k: i for i, k in enumerate(K)}
    lows = []
    for a, b in MRSI_LOWS:
        js = [i for i in range(len(K)) if a <= K[i] <= b and R[i] is not None]
        if js: j = min(js, key=lambda i: R[i]); lows.append(dict(m=K[j], d=me[K[j]][0], dn=dn(me[K[j]][0]), px=round(C[j]), rsi=round(R[j], 1)))
    sw = [i for i in range(2, len(C)) if R[i] is not None and C[i] > max(C[:i]) and (i + 2 >= len(C) or C[i] > max(C[i + 1:i + 3]))]   # 創歷史新高的波段高點
    divs = []
    for k_, i in enumerate(sw):
        pr = [j for j in sw[:k_] if i - j <= 24 and C[j] < C[i]]
        if not pr: continue
        j = pr[-1]
        if R[i] < R[j] and R[j] >= 60 and R[i] >= 60: divs.append(dict(m=K[i], d=me[K[i]][0], dn=dn(me[K[i]][0]), px=round(C[i]), rsi=round(R[i], 1), pm=K[j], ppx=round(C[j]), prsi=round(R[j], 1), y1=fw(i, 12), low=round((min(C[i + 1:]) / C[i] - 1) * 100) if i + 1 < len(C) else None))
    i0 = len(C) - 1; done = range(n, i0 if op else i0 + 1)
    def bt(sel):
        v = [fw(i, 12) for i in done if R[i] is not None and sel(R[i]) and fw(i, 12) is not None]
        return dict(n=len(v), up=round(sum(x > 0 for x in v) * 100 / len(v)) if v else None, med=sorted(v)[len(v) // 2] if v else None)
    prior = [R[i] for i in range(n, i0) if R[i] is not None]
    g0, l0 = GL[i0 - 1]
    def at(c):   # 這個月月底收在 c 時的 RSI
        ch = c - C[i0 - 1]; G = (g0 * (n - 1) + max(ch, 0)) / n; L_ = (l0 * (n - 1) + max(-ch, 0)) / n; return 100 - 100 / (1 + G / L_)
    lo_, hi_ = 1.0, C[i0 - 1]
    for _ in range(60):
        mid = (lo_ + hi_) / 2
        if at(mid) > 30: hi_ = mid
        else: lo_ = mid
    def steps(st):   # 從現在起每個月都跌 st%，幾個月後 RSI 到 30
        gg, ll, p_ = GL[i0][0], GL[i0][1], C[i0]
        for k_ in range(1, 61):
            c = p_ * (1 + st / 100); ch = c - p_; gg = (gg * (n - 1) + max(ch, 0)) / n; ll = (ll * (n - 1) + max(-ch, 0)) / n; p_ = c
            if 100 - 100 / (1 + gg / ll) <= 30: return dict(st=st, months=k_, px=round(p_))
        return None
    rows = [[dn(me[K[i]][0]), round(C[i]), round(R[i], 1)] for i in range(len(K)) if R[i] is not None]
    return dict(date=me[K[-1]][0], month=K[-1], open=op, px=round(C[i0]), rsi=round(R[i0], 1), prev=round(R[i0 - 1], 1), min_prior=round(min(prior), 1), min_prior_m=K[n + prior.index(min(prior))],
                record=R[i0] < min(prior), lows=lows, divs=divs, z45=bt(lambda r: r < 45), any=bt(lambda r: True), px30=round(hi_), steps=[x for x in (steps(-5), steps(-10), steps(-15)) if x],
                rows=rows, n=n, note='月收盤 14 個月 Wilder RSI（統一收盤 PXC）；這個月還沒收時用最新一天；頂背離＝創歷史新高的月收盤波段高點、RSI 比上一個低（兩個都 ≥60、相隔 24 個月內）；只作讀值')


# 2026-11-08 指標擴充：月度報酬熱力表。每格＝上個月最後一天收盤 → 這個月最後一天收盤（本月＝到最新收盤為止，月底前還會變）。
#   2013 年起（更早的市場太小）；各月中位數、上漲次數不含本月。價格用統一收盤 PXC（Kraken 優先、更早 CoinMetrics）。只作讀值
MON_FROM = 2013


def monthly_viz(px, last, y0=MON_FROM):
    D = sorted(d for d in px if d <= last and px[d])
    if not D: return None
    d1 = D[-1]; me = {}
    for d in D: me[d[:7]] = (d, px[d])   # 每個月最後一個有收盤的日子
    def prev(ym): y, m = int(ym[:4]), int(ym[5:]); return f'{y - (m == 1)}-{12 if m == 1 else m - 1:02d}'
    def ret(ym): p = prev(ym); return round((me[ym][1] / me[p][1] - 1) * 100, 2) if ym in me and p in me else None
    def yret(y):   # 全年＝前一年 12 月底 → 今年 12 月底（今年到最新收盤為止）
        a, b = f'{y - 1}-12', f'{y}-12' if y < int(d1[:4]) else d1[:7]
        return round((me[b][1] / me[a][1] - 1) * 100, 2) if a in me and b in me else None
    cur, Y = d1[:7], list(range(y0, int(d1[:4]) + 1))
    rows = [[y, [ret(f'{y}-{m:02d}') if f'{y}-{m:02d}' <= cur else None for m in range(1, 13)], yret(y)] for y in Y]
    def stat(v):
        v = [x for x in v if x is not None]
        if not v: return None
        s = sorted(v); return dict(n=len(v), up=sum(x > 0 for x in v), med=round(statistics.median(v), 2), best=round(s[-1], 2), worst=round(s[0], 2))
    stats = [stat([ret(f'{y}-{m:02d}') for y in Y if f'{y}-{m:02d}' < cur]) for m in range(1, 13)]
    m0 = int(cur[5:]); st0 = stats[m0 - 1] or {}
    best = max(((y, ret(f'{y}-{m0:02d}')) for y in Y if f'{y}-{m0:02d}' < cur), key=lambda z: z[1] if z[1] is not None else -1e9, default=(None, None))
    worst = min(((y, ret(f'{y}-{m0:02d}')) for y in Y if f'{y}-{m0:02d}' < cur), key=lambda z: z[1] if z[1] is not None else 1e9, default=(None, None))
    return dict(date=d1, month=cur, mtd=ret(cur), ytd=yret(int(d1[:4])), base=round(me[prev(cur)][1]) if prev(cur) in me else None,
                cur=dict(st0, m=m0, best_y=best[0], worst_y=worst[0]), rows=rows, stats=stats,
                ystat=stat([r[2] for r in rows if r[0] < int(d1[:4])]), since=y0,
                note='每格＝上個月最後一天收盤到這個月最後一天收盤的漲跌（本月到最新收盤為止）；2013 年起；中位數與上漲次數不含本月；只描述過去，不是預測')
