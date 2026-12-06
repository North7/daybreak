# -*- coding: utf-8 -*-
"""景氣循環（PMI）、美元淨流動性和 BTC 的關係（2026-12-04 使用者在 X 上被說「以前的四年週期是和 PMI 的經濟週期共振」「流動性在收緊」，問能不能用數據驗證，看完回測後說「加入」）。

一、景氣循環：OECD 的美國企業信心指數（BCICP，振幅調整，100＝長期平均，每月一筆，大約晚一個月）。ISM 製造業 PMI 的官方歷史資料要付費，
   這個指數用的也是製造業採購經理調查，走勢和 ISM 幾乎一樣，免費、有長歷史。
   - turns：data/model.json 每個已確認的 BTC 週期頂和底，在前後 12 個月裡找企業信心的最高（頂）／最低（底），算兩邊差幾個月；
     找到的那個月就是最新一筆資料時，代表還沒轉頭（pending）。目前最低的那個底（後面還沒有頂）不算。
   - seg：每一輪（相鄰兩個已確認的底之間，最後一段到現在）BTC 一年漲跌（取對數）和企業信心水準的相關係數；lead：企業信心往前挪 0／3／6 個月的全期相關。
二、美元淨流動性：聯準會資產負債表（WALCL）− 財政部在聯準會的帳戶（WTREGEN）− 隔夜逆回購（RRPONTSYD），每週三一筆，單位十億美元。
   - seg、lead 同上，用每週的一年變化；lead 往前挪 0／13／26 週。
一年變化是重疊算的（相鄰幾個月幾乎一樣），真正獨立的樣本只有三、四輪，相關係數會被高估，只作讀值。失敗只是沒有這兩張卡。"""
import bisect, csv, io, math, datetime as dt

OECD = ('https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_CLI,4.1/USA.M.BCICP...AA...H'
        '?startPeriod=2009-01&dimensionAtObservation=AllDimensions&format=csvfile')
FRED = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=%s'
WIN = 12   # 找企業信心轉折的前後月數


def _fred(get, sid):
    raw = get(FRED % sid) or ''
    out = {}
    for l in raw.splitlines()[1:]:
        p = l.split(',')
        if len(p) > 1 and p[1] not in ('.', ''): out[p[0]] = float(p[1])
    if len(out) < 100: raise RuntimeError('FRED %s 只有 %d 筆' % (sid, len(out)))
    return out


def fetch(get):
    raw = get(OECD) or ''
    bci = {r['TIME_PERIOD']: float(r['OBS_VALUE']) for r in csv.DictReader(io.StringIO(raw)) if r.get('MEASURE') == 'BCICP' and r.get('OBS_VALUE')}
    if len(bci) < 150: raise RuntimeError('OECD 企業信心只有 %d 筆' % len(bci))
    return bci, _fred(get, 'WALCL'), _fred(get, 'WTREGEN'), _fred(get, 'RRPONTSYD')


def _corr(a, b):
    if len(a) < 12: return None
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return round(sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb), 2) if sa and sb else None


def _madd(m, k):   # '2026-10' 加 k 個月
    y, mo = int(m[:4]), int(m[5:7]) - 1 + k
    return '%04d-%02d' % (y + mo // 12, mo % 12 + 1)


def _mdiff(a, b):  # a − b，月數
    return (int(a[:4]) - int(b[:4])) * 12 + int(a[5:7]) - int(b[5:7])


def build(bci, walcl, tga, rrp, px, tops, bottoms, last):
    """px＝{日期: BTC 收盤}；tops／bottoms＝model.json 的 [[日期, 價格], …]；回傳 dict(pmi=…, nl=…)"""
    P = sorted((d, v) for d, v in px.items() if d <= last and v)
    pd = dict(P); pdates = [d for d, _ in P]

    def close_on(d):   # d 當天或之前最近一天的收盤
        i = bisect.bisect_right(pdates, d) - 1
        return P[i][1] if i >= 0 else None

    def yoy_on(d):
        a = close_on(d); b = close_on((dt.date.fromisoformat(d) - dt.timedelta(days=365)).isoformat())
        return (a / b - 1) * 100 if a and b and pdates[0] <= (dt.date.fromisoformat(d) - dt.timedelta(days=365)).isoformat() else None

    tp = [t[0] for t in tops]
    ok_b = [b[0] for b in bottoms if any(t > b[0] for t in tp)]   # 後面已經有頂的底才算確認
    cuts = ok_b + [last]
    def seg_of(d):
        for i, c in enumerate(cuts):
            if d <= c: return i
        return len(cuts) - 1
    seg_lab = []
    for i, c in enumerate(cuts):
        a = cuts[i - 1] if i else None
        seg_lab.append(dict(a=a, b=c, now=(c == last)))

    # ---------- 一、景氣循環 ----------
    ms = sorted(m for m in bci if m >= '2010-01')
    mlast = ms[-1]
    def mend(m):   # 那個月最後一天
        y, mo = int(m[:4]), int(m[5:7])
        return (dt.date(y + mo // 12, mo % 12 + 1, 1) - dt.timedelta(days=1)).isoformat()
    rows = []
    for m in ms:
        e = min(mend(m), last); c = close_on(e); y = yoy_on(e)
        if c is None: continue
        rows.append([m + '-15', round(bci[m] - 100, 3), None if y is None else round(y, 1), round(c, 2 if c < 10 else 0)])
    turns = []
    for kind, lst in (('top', tp), ('bottom', ok_b)):
        for d in lst:
            bm = d[:7]; w = [m for m in ms if abs(_mdiff(m, bm)) <= WIN]
            if len(w) < WIN: continue
            pick = (max if kind == 'top' else min)(w, key=lambda m: bci[m])
            pend = pick == mlast   # 最新一筆就是最高／最低：還在往同一個方向走，不算轉折
            turns.append(dict(kind=kind, btc=d, pmi=pick, v=round(bci[pick], 2), lag=_mdiff(pick, bm), pending=pend))
    turns.sort(key=lambda t: t['btc'])
    done = [t for t in turns if not t['pending']]
    first = sum(1 for t in done if t['lag'] > 0)

    def seg_corr(series, key_date, step_lead):   # series：[(日期, x)]；回傳每一輪的 r 和全期 lead 表
        seg = []
        for i, s in enumerate(seg_lab):
            a, b = [], []
            for d, x in series:
                if seg_of(d) != i or x is None: continue
                y = yoy_on(key_date(d))
                if y is None: continue
                a.append(x); b.append(math.log(1 + y / 100))
            seg.append(dict(a=s['a'], b=s['b'], now=s['now'], n=len(a), r=_corr(a, b)))
        lead = []
        for L in step_lead:
            a, b = [], []
            for j in range(L, len(series)):
                x = series[j - L][1]; y = yoy_on(key_date(series[j][0]))
                if x is None or y is None: continue
                a.append(x); b.append(math.log(1 + y / 100))
            lead.append(dict(k=L, n=len(a), r=_corr(a, b)))
        return seg, lead

    pser = [(m + '-15', bci[m]) for m in ms]
    pseg, plead = seg_corr(pser, lambda d: min(mend(d[:7]), last), (0, 3, 6))
    m6 = _madd(mlast, -6)
    pmi = dict(date=mlast, v=round(bci[mlast], 2), chg6=round(bci[mlast] - bci[m6], 2) if m6 in bci else None,
               peak=max((m for m in ms if _mdiff(mlast, m) <= 24), key=lambda m: bci[m]), rows=rows, turns=turns, first=first, n=len(done),
               seg=pseg, lead=plead, src='OECD BCI (USA, amplitude adjusted)',
               note='OECD 美國企業信心（100＝長期平均，rows 存的是減 100）；turns＝BTC 週期頂底前後 12 個月內企業信心的轉折，lag＝企業信心晚幾個月（負＝比 BTC 早）；seg＝每一輪 BTC 一年漲跌（對數）和企業信心水準的相關；只作讀值')

    # ---------- 二、美元淨流動性 ----------
    rk = sorted(rrp)
    def rrp_on(d):
        i = bisect.bisect_right(rk, d) - 1
        return rrp[rk[i]] if i >= 0 else 0.0
    nl = [(d, walcl[d] / 1000 - tga[d] / 1000 - rrp_on(d)) for d in sorted(walcl) if d in tga and d >= '2009-01-01']
    nd = dict(nl); nrows = []; nser = []
    for d, v in nl:
        p = (dt.date.fromisoformat(d) - dt.timedelta(days=364)).isoformat()
        y = (v / nd[p] - 1) * 100 if p in nd else None
        if d >= '2011-01-01': nser.append((d, y))
        if d < '2012-01-01' or d > last: continue
        c = close_on(d); by = yoy_on(d)
        if c is None or y is None: continue
        nrows.append([d, round(v, 1), round(y, 2), None if by is None else round(by, 1), round(c, 2 if c < 10 else 0)])
    nseg, nlead = seg_corr([x for x in nser if x[0] <= last], lambda d: d, (0, 13, 26))
    lv = nrows[-1]; d13 = (dt.date.fromisoformat(lv[0]) - dt.timedelta(days=91)).isoformat()
    v13 = max((r for r in nrows if r[0] <= d13), key=lambda r: r[0], default=None)
    lo = min((r for r in nrows if r[0] >= '2026-01-01'), key=lambda r: r[2], default=None)
    # 2026-12-06 使用者問「不是升息、流動性收緊了嗎，為什麼是增加」：三個組成各自一年的增減（十億美元），和 yoy 用同一個一年前的週三
    p0 = (dt.date.fromisoformat(lv[0]) - dt.timedelta(days=364)).isoformat()
    parts = dict(d0=p0, fed=[round(walcl[p0] / 1000, 1), round(walcl[lv[0]] / 1000, 1)], tga=[round(tga[p0] / 1000, 1), round(tga[lv[0]] / 1000, 1)],
                 rrp=[round(rrp_on(p0), 1), round(rrp_on(lv[0]), 1)]) if p0 in walcl and p0 in tga and lv[0] in walcl and lv[0] in tga else None
    netliq = dict(date=lv[0], v=lv[1], yoy=lv[2], chg13=round(lv[1] - v13[1], 1) if v13 else None, low_yoy=dict(d=lo[0], v=lo[2]) if lo else None, parts=parts,
                  rows=nrows, seg=nseg, lead=nlead, src='FRED WALCL · WTREGEN · RRPONTSYD',
                  note='聯準會資產負債表 − 財政部帳戶 − 隔夜逆回購（十億美元，每週三）；rows＝[日期, 淨流動性, 一年變化 %, BTC 一年漲跌 %, BTC 收盤]；parts＝三個組成 [一年前, 現在]；seg、lead 同 pmi；只作讀值')
    return dict(pmi=pmi, nl=netliq, segs=seg_lab)


if __name__ == '__main__':
    import json, subprocess, sys
    def get(u): return subprocess.run(['curl', '-sS', '--max-time', '60', u], capture_output=True, text=True).stdout
    b, w, t, r = fetch(get)
    cm = json.loads(get('https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=PriceUSD&frequency=1d&start_time=2010-07-18&page_size=10000'))['data']
    px = {x['time'][:10]: float(x['PriceUSD']) for x in cm}
    M = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'data/model.json'))
    o = build(b, w, t, r, px, M['cycle_tops'], M['cycle_bottoms'], max(px))
    for k in ('pmi', 'nl'):
        print(k, {a: v for a, v in o[k].items() if a not in ('rows', 'note')}, len(o[k]['rows']), o[k]['rows'][-2:])
