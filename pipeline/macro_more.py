# -*- coding: utf-8 -*-
"""大環境三張（2026-12-13 回覆 session 轉來的點子，chart-ideas.md 第 23、22、6 則；使用者：「開始做」）。

jpy  日圓和 BTC：美元兌日圓（歐洲央行每日參考匯率，Frankfurter API；FRED 的 DEXJPUS 晚一週，不用）疊 BTC，標日銀升息日。
     日圓 5 個交易日升 3% 以上（美元兌日圓跌 3%）算一次急升，相隔 30 天內只記第一天；之後 BTC 7、30 天漲跌（帶最差）對照任何一天。
     2014 年起 22 次，30 天上漲 59%、任何一天 55%：沒有優勢，只作讀值。
dvix DVOL ÷ VIX：BTC 選擇權的 30 天隱含波動（Deribit，2021-03-24 起）除以美股的（FRED VIXCLS）。比值越高＝BTC 比美股越不安。
     依比值分五等分看之後 30 天：最高那一等分（約 4.1 倍以上）上漲只有 37%、中位數 −3%，其他四等分 50–57%；集中在 2021 年和 2024 年初，只作參考。
crd  信用利差：穆迪 BAA 公司債殖利率減 10 年期公債（FRED BAA10Y，1986 年起）＋ ICE BofA 美國高收益債利差（FRED BAMLH0A0HYM2，FRED 只給近三年）。
     BAA 利差 20 個交易日擴大 0.3 個百分點以上算一次快速走闊（相隔 30 天只記第一天）；之後 BTC 30 天：13 次裡 10 次漲，中位數 +8.6%，
     任何一天 55%、+2.1%；但最差 −44%（2022-05），樣本少、2022 年佔四次，只作讀值。
失敗只是沒有那張卡。"""
import datetime as dt
import re
import statistics as st

FX = 'https://api.frankfurter.dev/v1/%s..?base=USD&symbols=JPY'
FRED = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=%s'
# 日銀升息（決議日）。2026-12-13 查證：2024-03-19 結束負利率、2024-07-31 0.25%、2025-01-24 0.5%、2025-12-19 0.75%、2026-06-16 1.0%、2026-09-18 1.25%。
# 之後的決議要手動加一筆（12/18 那次開完會加）
BOJ = [('2024-03-19', '結束負利率', 'Ended negative rates'), ('2024-07-31', '0.25%', '0.25%'), ('2025-01-24', '0.5%', '0.5%'),
       ('2025-12-19', '0.75%', '0.75%'), ('2026-06-16', '1.0%', '1.0%'), ('2026-09-18', '1.25%', '1.25%')]
dn = lambda d: (dt.date.fromisoformat(d) - dt.date(1970, 1, 1)).days
add = lambda d, k: (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()
R1 = lambda v: round(v, 1) if v is not None else None


def fred(get, sid):
    raw = get(FRED % sid)
    if not isinstance(raw, str) or 'DATE' not in raw.upper()[:40]: raise RuntimeError('FRED %s 沒有回應' % sid)
    out = []
    for l in raw.splitlines()[1:]:
        p = l.split(',')
        if len(p) > 1 and p[1] not in ('.', ''): out.append((p[0], float(p[1])))
    return out


def _fwd(px, d, k):
    t = add(d, k)
    return (px[t] / px[d] - 1) * 100 if t in px and d in px else None


def _worst(px, d, k):
    if add(d, k) not in px or d not in px: return None
    return (min(px.get(add(d, i), px[d]) for i in range(1, k + 1)) / px[d] - 1) * 100


def _events(dates, gap=30):
    ev = []
    for d in dates:
        if not ev or (dt.date.fromisoformat(d) - dt.date.fromisoformat(ev[-1])).days >= gap: ev.append(d)
    return ev


def _stat(px, ev, k, frm, last):
    r = [x for x in (_fwd(px, d, k) for d in ev) if x is not None]; w = [x for x in (_worst(px, d, k) for d in ev) if x is not None]
    b = [x for x in (_fwd(px, d, k) for d in px if frm <= d <= last) if x is not None]
    if not r or not b: return None
    return dict(n=len(r), up=round(sum(x > 0 for x in r) / len(r) * 100), med=R1(st.median(r)), worst=R1(min(w)) if w else None,
                base=dict(up=round(sum(x > 0 for x in b) / len(b) * 100), med=R1(st.median(b))))


def _corr(a, b):
    n = len(a)
    if n < 10: return None
    ma, mb = sum(a) / n, sum(b) / n; sa = sum((x - ma) ** 2 for x in a) ** .5; sb = sum((y - mb) ** 2 for y in b) ** .5
    return round(sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb), 2) if sa and sb else None


# ── 日圓 ──
def jpy_fetch(get, last):
    r = get(FX % '2013-01-01')
    rates = (r or {}).get('rates') if isinstance(r, dict) else None
    if not rates or len(rates) < 2500: raise RuntimeError('美元兌日圓只有 %d 筆' % len(rates or {}))
    return sorted((d, v['JPY']) for d, v in rates.items() if d <= last and v.get('JPY'))


def jpy(fx, px, last, th=3.0):
    fx = [(d, v) for d, v in fx if d <= last]; fd = dict(fx)
    spk = [fx[i][0] for i in range(5, len(fx)) if (fx[i][1] / fx[i - 5][1] - 1) * 100 <= -th and fx[i][0] >= '2014-01-01']
    ev = _events(spk); s7, s30 = _stat(px, ev, 7, '2014-01-01', last), _stat(px, ev, 30, '2014-01-01', last)
    com = [d for d, _ in fx if d in px][-31:]
    cr = _corr([px[com[i]] / px[com[i - 1]] - 1 for i in range(1, len(com))], [fd[com[i - 1]] / fd[com[i]] - 1 for i in range(1, len(com))])   # 日圓漲（美元兌日圓跌）記正
    d1, v1 = fx[-1]; v5 = fx[-6][1]; y5 = R1((v5 / v1 - 1) * 100)   # 日圓 5 個交易日的漲跌（美元兌日圓跌＝日圓漲）
    hk = []
    for d, z, e in BOJ:
        if d > last: continue
        i = next((k for k, (t, _) in enumerate(fx) if t >= d), None)
        yen5 = R1((fx[i][1] / fx[i + 5][1] - 1) * 100) if i is not None and i + 5 < len(fx) else None
        hk.append(dict(d=d, zh=z, en=e, px=round(px[d]) if d in px else None, b7=R1(_fwd(px, d, 7)), w7=R1(_worst(px, d, 7)), b30=R1(_fwd(px, d, 30)), yen5=yen5))
    rows = []
    for k, (d, v) in enumerate(fx):
        if d < '2013-01-01' or d not in px: continue
        rows.append([dn(d), round(px[d]), round(v, 2), R1(-((fx[k][1] / fx[k - 5][1]) - 1) * 100) if k >= 5 else None])
    return dict(date=d1, v=v1, y5=y5, hi=max(fx[-260:], key=lambda x: x[1]), lo=min(fx[-260:], key=lambda x: x[1]), corr30=cr, th=th,
                ev=[e for e in ev], s7=s7, s30=s30, hikes=hk, rows=rows, src='歐洲央行參考匯率（Frankfurter）',
                note='美元兌日圓：歐洲央行每個工作日的參考匯率；日圓 5 天漲跌＝美元兌日圓 5 個交易日跌幅；急升＝日圓 5 天升 %.0f%% 以上，相隔 30 天只記第一天；'
                     '之後 BTC 7、30 天漲跌對照 2014 年起任何一天；30 日相關用每日報酬；只作讀值' % th)


# ── DVOL ÷ VIX ──
def dvix(dvs, vix, px, last):
    """dvs＝[(日期, 最高, 收盤)]（dvol_spk.fetch）；vix＝[(日期, 收盤)]"""
    dv = {d: c for d, _, c in dvs if d <= last}; vx = dict(v for v in vix if v[0] <= last)
    D = sorted(set(dv) & set(vx))
    if len(D) < 800: raise RuntimeError('DVOL 和 VIX 重疊只有 %d 天' % len(D))
    r = [(d, dv[d] / vx[d]) for d in D]; v = sorted(x for _, x in r)
    q = lambda p: v[min(int(len(v) * p / 100), len(v) - 1)]
    q80, q20, med = q(80), q(20), st.median(v)
    grp = []
    for lo, hi in ((0, 20), (20, 40), (40, 60), (60, 80), (80, 100)):
        a, b = q(lo), q(hi) if hi < 100 else v[-1] + 1
        f = [x for x in (_fwd(px, d, 30) for d, y in r if a <= y < b) if x is not None]
        w = [x for x in (_worst(px, d, 30) for d, y in r if a <= y < b) if x is not None]
        grp.append(dict(lo=round(a, 2), hi=round(b, 2) if hi < 100 else None, n=len(f), up=round(sum(x > 0 for x in f) / len(f) * 100) if f else None,
                        med=R1(st.median(f)) if f else None, worst=R1(min(w)) if w else None))
    d1, x1 = r[-1]; y1 = [x for d, x in r if d >= add(d1, -365)]
    rows = [[dn(d), round(px[d]) if d in px else None, round(x, 2), round(dv[d], 1), round(vx[d], 2)] for d, x in r]
    mx, mn = max(r, key=lambda x: x[1]), min(r, key=lambda x: x[1])
    return dict(date=d1, v=round(x1, 2), dvol=round(dv[d1], 1), vix=round(vx[d1], 2), pct=round(sum(x < x1 for x in v) / len(v) * 100), pct1y=round(sum(x < x1 for x in y1) / len(y1) * 100),
                med=round(med, 2), q80=round(q80, 2), q20=round(q20, 2), max=[mx[0], round(mx[1], 2)], min=[mn[0], round(mn[1], 2)], grp=grp, since=D[0], rows=rows,
                note='DVOL（Deribit BTC 30 天隱含波動）÷ VIX（標普 500 的 30 天隱含波動，FRED VIXCLS），美股交易日；五等分＝全部天數依比值排序切五段，之後 30 天的 BTC 漲跌；只作參考')


# ── 信用利差 ──
def crd(baa, hy, px, last, th=0.3):
    baa = [x for x in baa if x[0] <= last]; hy = [x for x in hy if x[0] <= last]; hd = dict(hy)
    wid = [baa[i][0] for i in range(20, len(baa)) if baa[i][1] - baa[i - 20][1] >= th and baa[i][0] >= '2014-01-01']
    ev = _events(wid); s30, s90 = _stat(px, ev, 30, '2014-01-01', last), _stat(px, ev, 90, '2014-01-01', last)
    evd = [dict(d=d, v=next(v for t, v in baa if t == d), b30=R1(_fwd(px, d, 30)), w30=R1(_worst(px, d, 30))) for d in ev]
    rows = [[dn(d), round(px[d]) if d in px else None, v, hd.get(d)] for d, v in baa if d >= '2014-01-01']
    d1, v1 = baa[-1]; c4 = round(v1 - baa[-21][1], 2)
    h = dict(date=hy[-1][0], v=hy[-1][1], c4=round(hy[-1][1] - hy[-21][1], 2), lo=min(hy, key=lambda x: x[1]), hi=max(hy, key=lambda x: x[1]), since=hy[0][0]) if len(hy) > 60 else None
    b10 = [v for d, v in baa if d >= add(d1, -3653)]
    return dict(date=d1, v=v1, c4=c4, th=th, on=bool(ev) and ev[-1] >= add(d1, -30), ev=evd, s30=s30, s90=s90, hy=h,
                pct10=round(sum(x < v1 for x in b10) / len(b10) * 100), lo10=min(b10), hi10=max(b10), rows=rows,
                note='穆迪 BAA 公司債殖利率減 10 年期公債（FRED BAA10Y）、ICE BofA 美國高收益債利差（FRED BAMLH0A0HYM2，只有近三年）；'
                     '快速走闊＝BAA 利差 20 個交易日擴大 %.1f 個百分點以上，相隔 30 天只記第一天；之後 BTC 30、90 天對照 2014 年起任何一天；只作讀值' % th)


# ── 全球央行資產負債（2026-12-14 chart-ideas：宏觀帳號拿全球流動性解釋 BTC）──
# Fed（FRED WALCL，每週三，百萬美元）、ECB（ECBASSETSW，每週五，百萬歐元）、日銀（JPNASSETS，月，億日圓）、人行（BIS WS_CBTA M.CN，月，十億人民幣，晚約 3 個月）。
# 每週五取四家「到那天為止最新的一筆」，用當天匯率（FRED DEXUSEU、DEXJPUS、DEXCHUS）換成美元相加。匯率變動也會讓合計變動（業界常見的算法）。
BIS_CN = 'https://stats.bis.org/api/v1/data/WS_CBTA/M.CN.B.XDC/all?format=csv'
BIS_ZIP = 'https://data.bis.org/static/bulk/WS_CBTA_csv_col.zip'   # 2026-12-28 查詢介面（stats.bis.org）從 12/24 起一直 503，官方整包下載（同一份資料，約 1.6 MB，每月更新）照常：介面斷線時改讀這包


def _bis_zip():
    """官方整包 CSV（每列一個序列、每欄一期）→ [(月底, 十億人民幣)]。選月資料、人民幣、斷點已調整那一列。"""
    import csv, io, subprocess, zipfile
    z = zipfile.ZipFile(io.BytesIO(subprocess.run(['curl', '-sS', '-L', '--max-time', '60', BIS_ZIP], capture_output=True).stdout))
    out = []
    with z.open(next(n for n in z.namelist() if n.endswith('.csv'))) as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding='utf-8-sig')):
            if (r.get('FREQ'), r.get('REF_AREA'), r.get('UNIT_MEASURE'), r.get('CURRENCY'), r.get('TRANSFORMATION')) != ('M', 'CN', 'XDC', 'CNY', 'B'): continue
            for k, v in r.items():
                if v and re.fullmatch(r'\d{4}-\d\d', k or ''): out.append((_mend(k), float(v)))
    if len(out) < 100: raise RuntimeError('BIS 整包只有 %d 筆' % len(out))
    return sorted(out)


def _mend(ym):   # '2026-09' → 那個月最後一天
    y, m = map(int, ym.split('-')); return (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)).isoformat()


def gliq_fetch(get):
    import time
    def rt(fn, *a):   # FRED／BIS 偶爾回空（HTTP/2 中斷），重試三次
        for i in range(3):
            try:
                r = fn(*a)
                if r: return r
            except Exception:
                if i == 2: raise
            time.sleep(3)
        return fn(*a)
    S = {k: rt(fred, get, k) for k in ('WALCL', 'ECBASSETSW', 'JPNASSETS', 'DEXUSEU', 'DEXJPUS', 'DEXCHUS')}
    # 2026-12-25 BIS 整站 503 兩天，整張卡跟著停。人行資產一個月才一筆、晚三個月，抓到就存一份，斷線時用存檔（其他三家照樣更新）
    import csv, io, json, os
    CF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coc_cache', 'bis_cn.json')
    try: raw = rt(get, BIS_CN)
    except Exception: raw = None
    cn = []
    if not isinstance(raw, str) or 'TIME_PERIOD' not in raw[:2000]:
        try:
            S['CN'] = rt(_bis_zip); json.dump(S['CN'], open(CF, 'w', encoding='utf-8'), separators=(',', ':')); return S
        except Exception: pass
        try: S['CN'] = [tuple(x) for x in json.load(open(CF, encoding='utf-8'))]
        except Exception: raise RuntimeError('BIS 人行資產沒有回應')
        if (dt.date.today() - dt.date.fromisoformat(S['CN'][-1][0])).days > 200: raise RuntimeError('BIS 人行資產沒有回應，存檔也太舊')
        return S
    for r in csv.DictReader(io.StringIO(raw)):
        if r.get('CURRENCY') == 'CNY' and r.get('OBS_VALUE'):
            cn.append((_mend(r['TIME_PERIOD']), float(r['OBS_VALUE'])))
    S['CN'] = sorted(cn)
    if len(S['CN']) < 100: raise RuntimeError('BIS 人行資產只有 %d 筆' % len(S['CN']))
    json.dump(S['CN'], open(CF, 'w', encoding='utf-8'), separators=(',', ':'))
    return S


def _asof(seq, d, _c={}):
    """seq＝[(日期, 值)] 排好；回傳 d 當天或之前最新的一筆 (日期, 值)"""
    import bisect
    k = id(seq)
    if k not in _c: _c[k] = [x[0] for x in seq]
    i = bisect.bisect_right(_c[k], d) - 1
    return seq[i] if i >= 0 else (None, None)


def gliq(S, px, last):
    d0 = dt.date(2011, 1, 7); fr = []
    while d0.isoformat() <= last: fr.append(d0.isoformat()); d0 += dt.timedelta(days=7)
    if fr[-1] != last: fr.append(last)
    tot = {}; parts = {}
    for d in fr:
        (_, us), (_, eu), (_, jp), (_, cn) = (_asof(S[k], d) for k in ('WALCL', 'ECBASSETSW', 'JPNASSETS', 'CN'))
        (_, eur), (_, jpy), (_, cny) = (_asof(S[k], d) for k in ('DEXUSEU', 'DEXJPUS', 'DEXCHUS'))
        if None in (us, eu, jp, cn, eur, jpy, cny): continue
        p = dict(us=us / 1e6, eu=eu * eur / 1e6, jp=jp * 1e8 / jpy / 1e12, cn=cn * 1e9 / cny / 1e12)   # 兆美元
        parts[d] = p; tot[d] = sum(p.values())
    D = sorted(tot); yoy = {}; TL = [(d, tot[d]) for d in D]
    yb = lambda d: _asof(TL, add(d, -364))[0]   # 一年前（52 週前那個週五，或之前最近的一筆）
    for d in D:
        b = yb(d)
        if b and (dt.date.fromisoformat(add(d, -364)) - dt.date.fromisoformat(b)).days <= 7: yoy[d] = (tot[d] / tot[b] - 1) * 100
    # BTC 一年漲跌，和合計的年增率同一天比（相關）
    pyo = {d: (px[d] / px[add(d, -364)] - 1) * 100 for d in yoy if d in px and add(d, -364) in px and d >= '2014-01-01'}
    cd = sorted(pyo); r_all = _corr([yoy[d] for d in cd], [pyo[d] for d in cd]); r3 = _corr([yoy[d] for d in cd if d >= add(last, -1095)], [pyo[d] for d in cd if d >= add(last, -1095)])
    # 年增率轉正／轉負：之後 BTC 90、365 天（相隔 90 天只記第一次）
    Y = [d for d in sorted(yoy) if d >= '2014-01-01']
    up = _events([Y[i] for i in range(1, len(Y)) if yoy[Y[i - 1]] <= 0 < yoy[Y[i]]], 90); dnv = _events([Y[i] for i in range(1, len(Y)) if yoy[Y[i - 1]] > 0 >= yoy[Y[i]]], 90)
    pos = [d for d in Y if yoy[d] > 0]; neg = [d for d in Y if yoy[d] <= 0]
    def fw(ds, k):
        r = [x for x in (_fwd(px, d, k) for d in ds) if x is not None]
        return dict(n=len(r), up=round(sum(x > 0 for x in r) / len(r) * 100), med=R1(st.median(r))) if r else None
    d1 = D[-1]; p1 = parts[d1]
    lastd = {k: _asof(S[k2], d1)[0] for k, k2 in (('us', 'WALCL'), ('eu', 'ECBASSETSW'), ('jp', 'JPNASSETS'), ('cn', 'CN'))}
    rows = [[dn(d), round(px[d]) if d in px else None, round(tot[d], 2), R1(yoy.get(d))] + [round(parts[d][k], 2) for k in ('us', 'eu', 'jp', 'cn')] for d in D if d >= '2013-01-01']
    return dict(date=d1, tot=round(tot[d1], 2), yoy=R1(yoy.get(d1)), parts={k: round(v, 2) for k, v in p1.items()}, asof=lastd,
                yoy_parts={k: R1((p1[k] / parts[yb(d1)][k] - 1) * 100) if yb(d1) in parts else None for k in p1},
                hi=max(((d, tot[d]) for d in D), key=lambda x: x[1]), corr=r_all, corr3=r3,
                pos=dict(r90=fw(pos, 90), r365=fw(pos, 365)), neg=dict(r90=fw(neg, 90), r365=fw(neg, 365)), turn_up=up, turn_dn=dnv,
                up90=fw(up, 90), dn90=fw(dnv, 90), rows=rows,
                note='Fed（FRED WALCL）、ECB（ECBASSETSW）、日銀（JPNASSETS，月）、人行（BIS，月，晚約三個月）；每週五取各家最新一筆、用當天匯率換成美元相加；'
                     '匯率也會讓合計變動；年增率和 BTC 一年漲跌的相關、轉正轉負之後 BTC 90 天，2014 年起；只作讀值')


# ── MOVE（美債選擇權隱含波動，ICE BofA；Yahoo ^MOVE，FRED 沒有）──
def move_fetch():
    import json, time, urllib.request
    u = 'https://query1.finance.yahoo.com/v8/finance/chart/%%5EMOVE?period1=%d&period2=%d&interval=1d' % (1262304000, int(time.time()))
    j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (daybreak-reader)', 'Accept': 'application/json'}), timeout=40))
    r = j['chart']['result'][0]; c = r['indicators']['quote'][0]['close']
    out = sorted((dt.datetime.utcfromtimestamp(t).date().isoformat(), round(v, 2)) for t, v in zip(r['timestamp'], c) if v)
    if len(out) < 2000: raise RuntimeError('MOVE 只有 %d 天' % len(out))
    return out


def move(mv, px, last, hi=120):
    mv = [x for x in mv if x[0] <= last]; d1, v1 = mv[-1]
    b10 = [v for d, v in mv if d >= add(d1, -3653)]
    # MOVE 突破 120（高壓）：相隔 30 天只記第一天；之後 BTC 30、90 天對照 2014 年起任何一天
    ev = _events([mv[i][0] for i in range(1, len(mv)) if mv[i - 1][1] < hi <= mv[i][1] and mv[i][0] >= '2014-01-01'], 30)
    s30, s90 = _stat(px, ev, 30, '2014-01-01', last), _stat(px, ev, 90, '2014-01-01', last)
    # 依 MOVE 分五等分看之後 30 天
    ds = [(d, v) for d, v in mv if d >= '2014-01-01' and _fwd(px, d, 30) is not None]; qs = sorted(v for _, v in ds); cut = [qs[int(len(qs) * k / 5)] for k in range(1, 5)]
    q5 = []
    for k in range(5):
        lo = cut[k - 1] if k else -1; hi_ = cut[k] if k < 4 else 1e9; r = [_fwd(px, d, 30) for d, v in ds if lo <= v < hi_]
        q5.append(dict(lo=lo if k else None, hi=hi_ if k < 4 else None, n=len(r), up=round(sum(x > 0 for x in r) / len(r) * 100), med=R1(st.median(r))))
    rows = [[dn(d), round(px[d]) if d in px else None, v] for d, v in mv if d >= '2014-01-01']
    return dict(date=d1, v=v1, pct10=round(sum(x < v1 for x in b10) / len(b10) * 100), lo10=min(b10), hi10=max(b10), max=max(mv, key=lambda x: x[1]),
                hi=hi, ev=[dict(d=d, v=dict(mv)[d], b30=R1(_fwd(px, d, 30))) for d in ev], s30=s30, s90=s90, q5=q5, rows=rows,
                note='ICE BofA MOVE 指數（美債一個月選擇權的隱含波動，Yahoo ^MOVE）；突破 %d 相隔 30 天只記第一天；之後 BTC 30、90 天對照 2014 年起任何一天；只作讀值' % hi)
