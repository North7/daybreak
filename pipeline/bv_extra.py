"""2026-11-06 使用者要求（「Bitview 還有什麼圖表可以搬過來的」→「推薦的都做」）：用 Bitview（免費、不佔 bitcoin-data 額度）再做六項。
賣方風險比（ssr_viz）、長短期持有者 NUPL（nupl_viz）、儲備風險（rr_viz）、AVIV（aviv_viz）、依持有時間的已實現獲利／虧損（age_viz）、
Dormancy 與 Liveliness（dorm_viz）。每項都附歷次頂部／底部的讀值與回測，只作讀值、不是買賣訊號。
bv＝bitview.cols(rows)；px＝統一收盤（PXC），缺日用 Bitview 自己的收盤。x 一律為 1970-01-01 起的天數。"""
import statistics as st
from stage_viz import dn, ds, thin
from oc_extra import _P, _fwd, _base, _stat

FROM = '2012-01-01'


def _near(s, D, d, w, f):
    xs = [s[x] for x in D if abs(dn(x) - dn(d)) <= w]
    return f(xs) if xs else None


def _cyc(s, D, tops, bottoms, dg=4):
    """各輪週期頂部前後 30 天的最高值、底部前後 30 天的最低值"""
    tp = [dict(date=t[0], value=round(_near(s, D, t[0], 30, max), dg)) for t in tops if t[0] >= D[0] and _near(s, D, t[0], 30, max) is not None]
    bt = [dict(date=b[0], value=round(_near(s, D, b[0], 30, min), dg)) for b in bottoms if b[0] >= D[0] and _near(s, D, b[0], 30, min) is not None]
    return tp, bt


def _pct(s, D, v):
    H = [s[d] for d in D]
    return round(sum(x < v for x in H) / len(H) * 100, 1)


def _zone_eps(s, D, ix, P, cond, gap=30):
    """條件成立的段落（隔 gap 天以上算新的一段），附進入時的價格、90／365 天後漲跌"""
    eps = []
    for d in D:
        if not cond(s[d]): continue
        if eps and dn(d) - dn(eps[-1]['end']) <= gap: eps[-1]['end'] = d; eps[-1]['days'] += 1
        else: eps.append(dict(start=d, end=d, days=1))
    for e in eps:
        e['price'] = round(P(e['start'])); e['r90'] = _fwd(D, ix, P, e['start'], 90); e['r365'] = _fwd(D, ix, P, e['start'], 365)
    return eps


ROLL = 1460   # 近 4 年


def _roll(s, D, q=None):
    """近 4 年滾動百分位（每天和自己之前 4 年比，含當天、沒有前視）；q 給定時改回傳近 4 年的第 q 百分位數值（門檻線）"""
    import bisect
    out, win = {}, []
    for j, d in enumerate(D):
        bisect.insort(win, s[d])
        if j >= ROLL: win.pop(bisect.bisect_left(win, s[D[j - ROLL]]))
        if j < 365: continue
        out[d] = win[min(len(win) - 1, int(len(win) * q))] if q is not None else round(bisect.bisect_left(win, s[d]) / len(win) * 100, 1)
    return out


def _prep(bv, px, last, keys):
    P = _P(bv, px); S = [bv.get(k) or {} for k in keys]
    D = [d for d in sorted(S[0]) if FROM <= d <= last and P(d) and all(d in s for s in S)]
    return P, S, D, {d: i for i, d in enumerate(D)}


# ---------- 賣方風險比 ----------
# 賣方風險比＝7 天實現的獲利＋虧損 ÷ 已實現市值（Bitview，全網／短期持有者／長期持有者）：賣出的人一共「兌現」了多少帳面損益。
#   很低＝賣出的人很少、而且賣價接近成本，市場在找新的平衡（常在盤整末端、底部區）；很高＝大量獲利了結或認賠（頂部、恐慌）。
#   低檔區＝2012 年起全網值最低的 10%（寫死、不回頭調）。頂部的高點一輪比一輪低（2013 0.70、2017 0.23、2021 0.14），只比相對位置
def ssr_viz(bv, px, last, tops=(), bottoms=(), step=4):
    P, (a, s_, l_), D, ix = _prep(bv, px, last, ['ssr', 'ssr_s', 'ssr_l'])
    if len(D) < 1500: return None
    H = sorted(a[d] for d in D); lo, hi = H[int(len(H) * 0.10)], H[int(len(H) * 0.90)]
    p4, l4, h4 = _roll(a, D), _roll(a, D, 0.10), _roll(a, D, 0.90)
    R4 = [d for d in D if d in p4]; rx = {d: i for i, d in enumerate(R4)}
    d1 = D[-1]; eps = _zone_eps(p4, R4, rx, P, lambda v: v <= 10)
    run = 0
    for d in reversed(R4):
        if p4[d] <= 10: run += 1
        else: break
    tp, bt = _cyc(a, D, tops, bottoms)
    rows = thin([[dn(d), round(P(d)), a[d], s_[d], l_[d], l4.get(d), h4.get(d)] for d in D], step)
    if rows[-1][0] != dn(d1): rows.append([dn(d1), round(P(d1)), a[d1], s_[d1], l_[d1], l4.get(d1), h4.get(d1)])
    back = lambda n: max((d for d in D if dn(d) <= dn(d1) - n), default=None); d30 = back(30)
    return dict(date=d1, all=a[d1], sth=s_[d1], lth=l_[d1], all30=a[d30] if d30 else None, pct=_pct(a, D, a[d1]), pct_s=_pct(s_, D, s_[d1]), pct_l=_pct(l_, D, l_[d1]),
                pct4=p4.get(d1), lo4=l4.get(d1), n_recent=sum(1 for e in eps if e['start'] >= '2022-01-01'), lo=round(lo, 6), hi=round(hi, 6), run=run, eps=eps[-10:], n_eps=len(eps), r90=_stat([e['r90'] for e in eps]), r365=_stat([e['r365'] for e in eps]),
                base90=_base(D, ix, P, 90, FROM), base365=_base(D, ix, P, 365, FROM), tops=tp, bottoms=bt, rows=rows, src='Bitview',
                note='7 天已實現獲利＋虧損 ÷ 已實現市值（Bitview，逐筆 UTXO）；低檔區＝全網近 4 年滾動百分位 ≤ 10（頂部一輪比一輪低）；只作讀值')


# ---------- 長短期持有者 NUPL ----------
# NUPL＝（帳面獲利 − 帳面虧損）÷ 市值，分長期持有者（不動 ≥150 天）與短期持有者。長期持有者的五個階段（常見的分法）：
#   < 0 投降、0–0.25 希望／恐懼、0.25–0.5 樂觀／焦慮、0.5–0.75 信念／否認、≥ 0.75 狂熱／貪婪。短期持有者以 0 為界：新進場的人整體賺或賠
LN_STAGE = [(0, 'cap'), (0.25, 'hope'), (0.5, 'opt'), (0.75, 'belief'), (9, 'euph')]


def _stage(v):
    return next(k for t, k in LN_STAGE if v < t)


def nupl_viz(bv, px, last, tops=(), bottoms=(), step=4):
    P, (l_, s_), D, ix = _prep(bv, px, last, ['lnupl', 'snupl'])
    if len(D) < 1500: return None
    d1 = D[-1]; tp, bt = _cyc(l_, D, tops, bottoms, 3); stp, sbt = _cyc(s_, D, tops, bottoms, 3)
    since = d1   # 長期持有者目前這個階段從哪天開始
    for d in reversed(D):
        if _stage(l_[d]) != _stage(l_[d1]): break
        since = d
    cross = None   # 短期持有者 NUPL 最近一次穿越 0
    for i in range(len(D) - 1, 0, -1):
        if (s_[D[i]] >= 0) != (s_[D[i - 1]] >= 0): cross = dict(date=D[i], up=s_[D[i]] >= 0); break
    # 短期持有者 NUPL 由負轉正（隔 60 天以上算新的一次）之後的漲跌
    ups, prev = [], None
    for i in range(1, len(D)):
        d = D[i]
        if s_[d] >= 0 > s_[D[i - 1]] and (prev is None or dn(d) - dn(prev) > 60):
            ups.append(dict(date=d, price=round(P(d)), r30=_fwd(D, ix, P, d, 30), r90=_fwd(D, ix, P, d, 90))); prev = d
    # 2026-12-11 長期持有者 NUPL 第一次跌破 0（Murphy 回測「剩餘跌幅逐輪遞減、觸底耗時逐輪遞增」，使用者：「加」）：
    #   隔 365 天以上再跌破才算新的一輪；之後一年內的最低收盤、花幾天、一年後漲跌。near＝已結束各輪低於 0 的日子，有幾天在當時以前的週期底部前後 180 天內
    lx = []
    for d in D:
        if l_[d] >= 0: continue
        if lx and dn(d) - dn(lx[-1]['last']) <= 365: lx[-1]['last'] = d; lx[-1]['days'] += 1
        else: lx.append(dict(date=d, last=d, days=1))
    lx = [e for e in lx if e['date'] != D[0]]   # 資料從 2012 年開始：開頭就在 0 以下的那段（2011 年那輪的尾巴）不算第一次跌破
    for e in lx:
        i = ix[e['date']]; w = D[i:i + 366]; k = min(w, key=P)
        e.update(price=round(P(e['date'])), low=k, low_px=round(P(k)), worst=round((P(k) / P(e['date']) - 1) * 100, 1), to_low=dn(k) - dn(e['date']), y1=_fwd(D, ix, P, e['date'], 365), open=dn(d1) - dn(e['date']) < 365)
    pb = [b[0] for b in bottoms if lx and b[0] < lx[-1]['date']] if lx and lx[-1]['open'] else [b[0] for b in bottoms]
    nd = [d for e in lx if not e['open'] for d in D[ix[e['date']]:ix[e['last']] + 1] if l_[d] < 0]
    lneg = dict(eps=lx, n=len(nd), near=sum(1 for d in nd if any(abs(dn(d) - dn(b)) <= 180 for b in pb))) if lx else None
    back = lambda n: max((d for d in D if dn(d) <= dn(d1) - n), default=None); d30 = back(30)
    rows = thin([[dn(d), round(P(d)), l_[d], s_[d]] for d in D], step)
    if rows[-1][0] != dn(d1): rows.append([dn(d1), round(P(d1)), l_[d1], s_[d1]])
    return dict(date=d1, lth=l_[d1], sth=s_[d1], lth30=l_[d30] if d30 else None, sth30=s_[d30] if d30 else None, stage=_stage(l_[d1]), since=since,
                tops=tp, bottoms=bt, sth_tops=stp, sth_bottoms=sbt, cross=cross, lneg=lneg, ups=ups[-8:], n_ups=len(ups), r30=_stat([u['r30'] for u in ups]), r90=_stat([u['r90'] for u in ups]),
                base30=_base(D, ix, P, 30, FROM), base90=_base(D, ix, P, 90, FROM), rows=rows, src='Bitview',
                note='（帳面獲利 − 帳面虧損）÷ 市值，分長期持有者（不動 ≥150 天）與短期持有者（Bitview）；只作讀值')


# ---------- 儲備風險 ----------
# 儲備風險＝價格 ÷ 長期持有者的「信心」（他們沒賣、放著不動所累積的機會成本）。低＝價格相對長期持有者的信心便宜，過去都在熊市底部附近；高＝頂部區。
#   低檔區＝2012 年起最低 10%、高檔區＝最高 10%（寫死）
def rr_viz(bv, px, last, tops=(), bottoms=(), step=4):
    P, (r,), D, ix = _prep(bv, px, last, ['rr'])
    if len(D) < 1500: return None
    H = sorted(r[d] for d in D); lo, hi = H[int(len(H) * 0.10)], H[int(len(H) * 0.90)]
    p4, l4, h4 = _roll(r, D), _roll(r, D, 0.10), _roll(r, D, 0.90)
    R4 = [d for d in D if d in p4]; rx = {d: i for i, d in enumerate(R4)}
    d1 = D[-1]; eps = _zone_eps(p4, R4, rx, P, lambda v: v <= 10)
    run = 0
    for d in reversed(R4):
        if p4[d] <= 10: run += 1
        else: break
    tp, bt = _cyc(r, D, tops, bottoms, 5)
    bp4 = [dict(date=b['date'], pct4=p4.get(min(R4, key=lambda d: abs(dn(d) - dn(b['date']))))) for b in bt]   # 各輪底部在當時近 4 年的百分位
    tp, bt = _cyc(r, D, tops, bottoms, 5)
    rows = thin([[dn(d), round(P(d)), r[d], l4.get(d), h4.get(d)] for d in D], step)
    if rows[-1][0] != dn(d1): rows.append([dn(d1), round(P(d1)), r[d1], l4.get(d1), h4.get(d1)])
    return dict(date=d1, value=r[d1], pct=_pct(r, D, r[d1]), pct4=p4.get(d1), lo=lo, hi=hi, lo4=l4.get(d1), bp4=bp4, run=run, eps=eps[-10:], n_eps=len(eps),
                n_recent=sum(1 for e in eps if e['start'] >= '2022-01-01'), r365=_stat([e['r365'] for e in eps]), r90=_stat([e['r90'] for e in eps]),
                base365=_base(D, ix, P, 365, FROM), base90=_base(D, ix, P, 90, FROM), tops=tp, bottoms=bt, rows=rows, src='Bitview',
                note='價格 ÷ 長期持有者的信心（Bitview reserve_risk）；低檔區＝近 4 年滾動百分位 ≤ 10（頂部一輪比一輪低，全部歷史的百分位會偏向近年）；只作讀值')


# ---------- AVIV ----------
# AVIV＝價格 ÷ 真實市場均價（活躍投資人的平均成本，Cointime）：大於 1＝活躍投資人整體獲利。頂部讀數一輪比一輪低、底部一輪比一輪高
def aviv_viz(bv, px, last, tops=(), bottoms=(), step=4):
    P, (v,), D, ix = _prep(bv, px, last, ['aviv'])
    if len(D) < 1500: return None
    d1 = D[-1]; tp, bt = _cyc(v, D, tops, bottoms, 3)
    below = _zone_eps(v, D, ix, P, lambda x: x < 1, gap=20)
    run = 0
    for d in reversed(D):
        if (v[d] < 1) == (v[d1] < 1): run += 1
        else: break
    rows = thin([[dn(d), round(P(d)), v[d]] for d in D], step)
    if rows[-1][0] != dn(d1): rows.append([dn(d1), round(P(d1)), v[d1]])
    tmm = (bv.get('tmm') or {}).get(d1)
    # 2026-12-08 使用者要求（Murphy「AVIV 觸及 0.55 下沿」那則之後）：跌到 0.55、0.60 以下的各段（60 天內再碰到算同一段），
    #   第一次碰到之後一年內還再跌多少（一年內最低收盤 ÷ 第一天收盤）、一年後漲跌、這一段最低到多少；還沒走完一年的段不算進統計
    def deep(th):
        out = []
        for e in _zone_eps(v, D, ix, P, lambda x: x <= th, gap=60):
            j = ix[e['start']]; W = D[j:j + 366]; full = j + 365 < len(D)
            mv = min((d for d in D[j:ix[e['end']] + 1]), key=lambda d: v[d])
            out.append(dict(start=e['start'], end=e['end'], days=e['days'], min=round(v[mv], 3), min_date=mv, full=full,
                            dd=round((min(P(d) for d in W) / P(e['start']) - 1) * 100), r365=e['r365']))
        return dict(th=th, eps=out, r365=_stat([e['r365'] for e in out if e['full']]))
    y1 = D[-365:]; lo = min(y1, key=lambda d: v[d])
    return dict(date=d1, value=v[d1], pct=_pct(v, D, v[d1]), pct4=_roll(v, D).get(d1), run=run, below=v[d1] < 1, tmm=tmm, eps=[e for e in below if e['days'] >= 10][-10:],
                r365=_stat([e['r365'] for e in below if e['days'] >= 10]), base365=_base(D, ix, P, 365, FROM), tops=tp, bottoms=bt, rows=rows, src='Bitview',
                deep=[deep(0.55), deep(0.6)], low1y=dict(date=lo, value=round(v[lo], 3)),
                note='價格 ÷ 真實市場均價（Bitview aviv，Cointime）；低於 1＝活躍投資人整體虧損；只作讀值')


# ---------- 依持有時間的已實現獲利／虧損 ----------
# 每天賣出的幣依「持有多久」分 6 組，各組實現的獲利與虧損（美元，Bitview 逐筆 UTXO）；看 30 天合計各組佔多少，回答「是老幣在賣還是短線在賣」
AGE_LAB = ['lt1m', 'm1_6', 'm6_12', 'y1_2', 'y2_5', 'y5p']


def age_viz(bv, px, last, days=1095, step=2):
    P = _P(bv, px); PP = [bv.get(f'ap{i}') or {} for i in range(1, 7)]; LL = [bv.get(f'al{i}') or {} for i in range(1, 7)]
    D = [d for d in sorted(PP[0]) if d <= last and P(d) and all(d in s for s in PP + LL)]
    if len(D) < 400: return None
    def s30(S, j): return [sum(S[g][D[k]] or 0 for k in range(max(0, j - 29), j + 1)) for g in range(6)]
    out = []
    for j in range(len(D) - days, len(D)):
        if j < 30: continue
        p, l = s30(PP, j), s30(LL, j); tp, tl = sum(p) or 1, sum(l) or 1
        out.append([dn(D[j]), round(P(D[j])), [round(x / tp * 100, 1) for x in p], [round(x / tl * 100, 1) for x in l], round(tp / 1e6), round(tl / 1e6)])
    d1 = D[-1]; z = out[-1]; z30 = next((r for r in reversed(out) if r[0] <= dn(d1) - 30), None)
    rows = thin(out, step)
    if rows[-1][0] != z[0]: rows.append(z)
    # 2026-11-13 使用者要求：老幣每日金額。持有 5 年以上、2 年以上的幣每天實現多少獲利（百萬美元），不做 30 天合計，看得到哪一天突然賣很多。
    #   這是幣齡，不是錢包大小；逐筆 UTXO，交易所或託管換錢包也會算進來。老幣幾乎沒有虧損可實現，所以只放獲利。
    dm = lambda j, gs: round(sum(PP[g][D[j]] or 0 for g in gs) / 1e6, 1)
    orow = [[dn(D[j]), round(P(D[j])), dm(j, (5,)), dm(j, (4, 5))] for j in range(max(0, len(D) - days), len(D))]
    oy = orow[-365:]; omed = lambda c: round(sorted(r[c] for r in oy)[len(oy) // 2], 1)
    old = dict(rows=orow, y5=orow[-1][2], y2=orow[-1][3], med5=omed(2), med2=omed(3), top5=[[r[0], r[2]] for r in sorted(oy, key=lambda r: -r[2])[:5]], m30=(lambda r: [r[0], r[2]])(max(orow[-30:], key=lambda r: r[2])),
               note='持有 5 年以上、2 年以上的幣每天實現的獲利（百萬美元；Bitview，逐筆 UTXO）；中位數和前五大是近 365 天，m30 是近 30 天最大的一天；只作讀值')
    lth = lambda sh: round(sum(sh[2:]), 1)   # 6 個月以上（約等於長期持有者）
    return dict(date=d1, groups=AGE_LAB, prof=z[2], loss=z[3], prof_m=z[4], loss_m=z[5], prof30=z30[2] if z30 else None, loss30=z30[3] if z30 else None,
                lth_prof=lth(z[2]), lth_loss=lth(z[3]), lth_prof30=lth(z30[2]) if z30 else None, rows=rows, old=old, src='Bitview',
                note='30 天合計：各持有時間組實現的獲利、虧損各佔多少（Bitview，逐筆 UTXO、不是實體調整）；只作讀值')


# ---------- Dormancy 與 Liveliness ----------
# Dormancy（7 日）＝賣出的幣平均放了幾天：數字高＝老幣在動（長期持有者在賣或搬幣）。Liveliness＝全部持有時間裡已經「花掉」的比例：
#   上升＝老幣在動、長期持有者在花費；下降＝大家在囤。Liveliness 長期往上漂（越來越多幣在某個時間點動過），所以看 90 天變化
def dorm_viz(bv, px, last, tops=(), bottoms=(), step=4):
    P, (dm, lv), D, ix = _prep(bv, px, last, ['dorm', 'live'])
    if len(D) < 1500: return None
    d1 = D[-1]; tp, bt = _cyc(dm, D, tops, bottoms, 1)
    back = lambda n: max((d for d in D if dn(d) <= dn(d1) - n), default=None); d30, d90 = back(30), back(90)
    a30 = {}
    for j, d in enumerate(D):
        w = D[max(0, j - 29):j + 1]; a30[d] = sum(dm[x] for x in w) / len(w)
    lv90 = round((lv[d1] - lv[d90]) * 1000, 2) if d90 else None   # 千分點
    up_from = d1   # Liveliness 90 天變化連續同號從哪天開始（日線連續，用位置回推 90 天）
    for j in range(len(D) - 1, 89, -1):
        if lv90 is None or ((lv[D[j]] - lv[D[j - 90]]) > 0) != (lv90 > 0): break
        up_from = D[j]
    rows = thin([[dn(d), round(P(d)), round(dm[d], 1), round(a30[d], 1), lv[d]] for d in D], step)
    if rows[-1][0] != dn(d1): rows.append([dn(d1), round(P(d1)), round(dm[d1], 1), round(a30[d1], 1), lv[d1]])
    return dict(date=d1, dorm=round(dm[d1], 1), dorm30=round(a30[d1], 1), dorm_pct=_pct(dm, D, dm[d1]), a30_pct=_pct(a30, D, a30[d1]), a30_pct4=_roll(a30, D).get(d1), live=lv[d1], live90=lv90,
                live_since=up_from, live_pct=_pct(lv, D, lv[d1]), tops=tp, bottoms=bt, rows=rows, src='Bitview',
                note='Dormancy＝7 天內賣出的幣平均放了幾天；Liveliness＝全部持有時間裡已花掉的比例（Bitview，Cointime）；只作讀值')


# ---------- 對趨勢的信心（短期持有者：賣出的人 vs 還在持有的人） ----------
# 2026-11-09 使用者要求（Glassnode 的 Investor Confidence in Trend，WoC 2023 第 38 週）：
#   信心＝（短期持有者「賣出的幣」的平均成本 − 短期持有者成本）÷ 收盤。賣出成本＝7 天賣出的幣的成本合計 ÷ 7 天賣出量（按量加權）。
#   > +0.05 正（賣的人成本比持有者高：新買家在高位也願意接、願意抱）；< −0.05 負（成本低的人也在賣：認賠、恐慌）；
#   ±0.05 之間是轉換期（Glassnode 原文：「中性帶 ±0.05 是任意訂的」）。只作讀值、不是買賣訊號。
#   轉正＝由 ≤ −0.05 之後第一次到 ≥ +0.05；轉負反之。附之後 30／90 天漲跌與同期任一天對照（樣本少時只當背景）
CF_NB = 0.05


def conf_viz(bv, px, last, step=3):
    P, (vd, vol, sth), D, ix = _prep(bv, px, last, ['stvd', 'stvol', 'sth'])
    D = [d for d in D if vol[d] and vol[d] > 0 and vd[d] and sth[d]]
    if len(D) < 1500: return None
    ix = {d: i for i, d in enumerate(D)}
    sp, cf, raw = {}, {}, {}
    for j, d in enumerate(D):
        w = [x for x in D[max(0, j - 6):j + 1] if dn(d) - dn(x) <= 6]   # 7 個日曆天內（缺日不跨過去）
        a, b = sum(vd[x] for x in w), sum(vol[x] for x in w)
        sp[d] = a / b; cf[d] = (sp[d] - sth[d]) / P(d); raw[d] = (vd[d] / vol[d] - sth[d]) / P(d)
    band = lambda v: 'pos' if v >= CF_NB else 'neg' if v <= -CF_NB else 'mid'
    d1 = D[-1]; b1 = band(cf[d1]); since = d1
    for d in reversed(D):
        if band(cf[d]) != b1: break
        since = d
    ups, downs, last_side = [], [], None
    for d in D:
        v = cf[d]
        if v >= CF_NB:
            if last_side == 'neg': ups.append(dict(date=d, price=round(P(d)), r30=_fwd(D, ix, P, d, 30), r90=_fwd(D, ix, P, d, 90)))
            last_side = 'pos'
        elif v <= -CF_NB:
            if last_side == 'pos': downs.append(dict(date=d, price=round(P(d)), r30=_fwd(D, ix, P, d, 30), r90=_fwd(D, ix, P, d, 90)))
            last_side = 'neg'
    back = max((d for d in D if dn(d) <= dn(d1) - 7), default=None)
    rows = thin([[dn(d), round(P(d)), round(sp[d]), round(sth[d]), round(cf[d], 4)] for d in D], step)
    if rows[-1][0] != dn(d1): rows.append([dn(d1), round(P(d1)), round(sp[d1]), round(sth[d1]), round(cf[d1], 4)])
    lo = min(D, key=lambda d: cf[d]); hi = max(D, key=lambda d: cf[d])
    return dict(date=d1, value=round(cf[d1], 4), raw=round(raw[d1], 4), d7=round(cf[back], 4) if back else None, spend=round(sp[d1]), hold=round(sth[d1]), price=round(P(d1)),
                band=b1, since=since, days=(dn(d1) - dn(since)) + 1, pct=_pct(cf, D, cf[d1]), nb=CF_NB, last_side=last_side,
                low=dict(date=lo, value=round(cf[lo], 3)), high=dict(date=hi, value=round(cf[hi], 3)),
                ups=ups, downs=downs, up30=_stat([e['r30'] for e in ups]), up90=_stat([e['r90'] for e in ups]), dn30=_stat([e['r30'] for e in downs]), dn90=_stat([e['r90'] for e in downs]),
                base30=_base(D, ix, P, 30, D[0]), base90=_base(D, ix, P, 90, D[0]), rows=rows, src='Bitview',
                note='（短期持有者賣出的幣的 7 日平均成本 − 短期持有者成本）÷ 收盤；±0.05 為轉換期。做法參考 Glassnode 週報（2023 第 38 週），資料 Bitview；只作讀值')
