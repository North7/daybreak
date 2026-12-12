# -*- coding: utf-8 -*-
"""3 個月年化基差 vs 2 年期美債殖利率（2026-12-07 參考圖調查第一批，使用者：「先做第一批 5 張」）。

基差＝季度期貨比現貨貴多少，換算成年化 %：買現貨、賣季度期貨放到到期，一年大約賺這麼多（基差交易）。
和 2 年期美債比：基差低於美債時，這種套利不如買美債，機構做多 BTC 的意願也偏低。Glassnode 2026-08 指出基差低於美債已經 157 天，
紀錄上更長的只有 2022/08–2023/01 那一段（結束在週期底部）。

資料：Binance USDT 本位季度合約（BTCUSDT_YYMMDD）日收盤，data.binance.vision 的公開檔（月檔、日檔），2021-02 起；
現貨用 Binance BTCUSDT 現貨日收盤（data-api.binance.vision）。每天把兩個合約的年化基差內插到固定 90 天；
2021–2023 年很多日子只有一個合約掛牌，就用離 90 天最近的那一個（各期的天數記在 n）。
歷史存在 data/basis_hist.json（{日期: [90 天年化基差 %, 合約數]}），每天只補缺的日子。美債殖利率用 rates2y 的快取。
回測（basis_hist 全段）：低於美債的日子 90 天後上漲 47%、中位數 −2.7%；高於美債 54%、+2.1%，差距不大。
低於美債超過 100 天的兩段（2022/08–2023/01、2026/02–07）結束後 90 天都上漲（+47%、+32%），只有兩次。只作讀值。"""
import bisect, datetime as dt, io, json, os, re, statistics as st, subprocess, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, '..', 'data', 'basis_hist.json')
TSY = os.path.join(HERE, 'coc_cache', 'tsy2y.json')
DAILY = 'https://data.binance.vision/data/futures/um/daily/klines/BTCUSDT_{c}/1d/BTCUSDT_{c}-1d-{d}.zip'
EP = dt.date(1970, 1, 1)
dn = lambda s: (dt.date.fromisoformat(s) - EP).days


def _curl(u, binary=False):
    r = subprocess.run(['curl', '-sS', '-f', '--max-time', '40', u], capture_output=True, text=not binary)
    return r.stdout if r.returncode == 0 else None


def _expiries(d):
    """d 之後還沒到期的季度合約代號（每季最後一個星期五 08:00 UTC），由近到遠取 3 個"""
    out, y, q = [], d.year, (d.month - 1) // 3
    while len(out) < 3:
        m = 3 * (q % 4) + 3; yy = y + q // 4
        last = dt.date(yy, m + 1, 1) - dt.timedelta(days=1) if m < 12 else dt.date(yy, 12, 31)
        fri = last - dt.timedelta(days=(last.weekday() - 4) % 7)
        if fri > d: out.append(fri)
        q += 1
    return out


def _spot(to_ms):
    out, end = {}, to_ms - 1
    for _ in range(3):
        r = json.loads(_curl(f'https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1d&limit=1000&endTime={end}') or '[]')
        if not r: break
        for k in r: out[dt.datetime.fromtimestamp(k[0] // 1000, dt.timezone.utc).date().isoformat()] = float(k[4])
        end = r[0][0] - 1
    return out


def _day_close(c, d):
    b = _curl(DAILY.format(c=c, d=d), binary=True)
    if not b: return None
    try:
        z = zipfile.ZipFile(io.BytesIO(b)); line = [x for x in z.read(z.namelist()[0]).decode().splitlines() if x[:1].isdigit()][0]
        return float(line.split(',')[4])
    except Exception: return None


def basis90(d, fut, spot):
    """d 那天收盤（隔天 00:00 UTC）時，各合約年化基差內插到 90 天；fut＝{到期日: 期貨收盤}"""
    t = dt.datetime.fromisoformat(d) + dt.timedelta(days=1); pts = []
    for ex, f in fut.items():
        dte = (dt.datetime(ex.year, ex.month, ex.day, 8) - t).total_seconds() / 86400
        if dte >= 7: pts.append((dte, (f / spot - 1) / (dte / 365) * 100))
    if not pts: return None
    pts.sort(); lo = [p for p in pts if p[0] <= 90]; hi = [p for p in pts if p[0] > 90]
    if lo and hi: a, b = lo[-1], hi[0]; v = a[1] + (b[1] - a[1]) * (90 - a[0]) / (b[0] - a[0])
    else: v = min(pts, key=lambda p: abs(p[0] - 90))[1]
    return [round(v, 2), len(pts)]


def update(last):
    """補 data/basis_hist.json 缺的日子（最多 20 天；日檔隔天才有，今天抓不到就留空明天再補）"""
    H = json.load(open(PATH)); rows = H['rows']; d0 = max(rows)
    todo = [d for d in (dt.date.fromisoformat(d0) + dt.timedelta(days=k) for k in range(1, 21)) if d.isoformat() <= last]
    if not todo: return H, 0
    sp = _spot(int(dt.datetime.combine(dt.date.fromisoformat(last) + dt.timedelta(days=1), dt.time(), dt.timezone.utc).timestamp()) * 1000)
    add = 0
    for d in todo:
        ds = d.isoformat()
        if ds not in sp: break
        fut = {}
        for ex in _expiries(d):
            c = _day_close(ex.strftime('%y%m%d'), ds)
            if c: fut[ex] = c
        if not fut: break   # 日檔還沒出：停在這天，明天再補（不跳過，序列不留洞）
        v = basis90(ds, fut, sp[ds])
        if v: rows[ds] = v; add += 1
    if add:
        H['rows'] = dict(sorted(rows.items()))
        with open(PATH, 'w') as f: json.dump(H, f, separators=(',', ':'))
    return H, add


def _tsy():
    T = {}
    for h in json.load(open(TSY)).values():
        if isinstance(h, dict): T.update(h)
    return T


def build(last, px):
    """px＝全站統一收盤 {日期: 收盤}"""
    H, add = update(last)
    B = {d: v[0] for d, v in H['rows'].items() if d <= last}; N = {d: v[1] for d, v in H['rows'].items()}
    T = _tsy(); tk = sorted(T)
    ty = lambda d: (lambda i: T[tk[i]] if i >= 0 else None)(bisect.bisect_right(tk, d) - 1)
    D = [d for d in sorted(B) if ty(d) is not None]
    if len(D) < 800: raise RuntimeError(f'基差歷史不足（{len(D)} 天）')
    b7 = {D[i]: sum(B[x] for x in D[max(0, i - 6):i + 1]) / len(D[max(0, i - 6):i + 1]) for i in range(len(D))}
    sp = {d: b7[d] - ty(d) for d in D}
    runs, cur = [], None
    for d in D:
        if sp[d] < 0: cur = [d, d] if cur is None else [cur[0], d]
        elif cur: runs.append(cur); cur = None
    if cur: runs.append(cur)
    A = lambda d, k: (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()
    fw = lambda d, k: round((px[A(d, k)] / px[d] - 1) * 100, 1) if px.get(A(d, k)) and px.get(d) else None
    long_ = [dict(a=a, b=b, days=dn(b) - dn(a) + 1, open=b == D[-1], r90=None if b == D[-1] else fw(b, 90)) for a, b in runs if dn(b) - dn(a) + 1 >= 60]
    st_ = lambda v: (lambda w: dict(n=len(w), upp=round(sum(1 for x in w if x > 0) / len(w) * 100) if w else None, med=round(st.median(w), 1) if w else None))([x for x in v if x is not None])
    d1 = D[-1]; run = 0
    for d in reversed(D):
        if (sp[d] < 0) != (sp[d1] < 0): break
        run += 1
    hi = max(D, key=lambda d: b7[d]); lo = min(D, key=lambda d: b7[d])
    yr = [d for d in D if dn(d) > dn(d1) - 365]
    rows = [[dn(d), round(px[d]) if px.get(d) else None, round(b7[d], 2), ty(d), round(B[d], 2)] for k, d in enumerate(D) if k % 2 == 0 or k >= len(D) - 400]   # 第 5 欄＝當天（D1）；最近 400 天每天都留
    return dict(date=d1, v=round(b7[d1], 2), v1=B[d1], y2=ty(d1), spread=round(sp[d1], 2), below=sp[d1] < 0, run=run, n=N.get(d1), added=add,
                v30=round(b7[D[-31]], 2), hi=dict(d=hi, v=round(b7[hi], 1)), lo=dict(d=lo, v=round(b7[lo], 1)),
                hi365=round(max(b7[d] for d in yr), 1), lo365=round(min(b7[d] for d in yr), 1), pct=round(sum(1 for d in D if b7[d] < b7[d1]) / len(D) * 100),
                runs=long_, below90=st_([fw(d, 90) for d in D if sp[d] < 0]), above90=st_([fw(d, 90) for d in D if sp[d] >= 0]),
                rows=rows, since=D[0], src='Binance · U.S. Treasury',
                note='Binance USDT 本位季度合約年化基差內插到 90 天（7 日平均），對 2 年期美債殖利率；2021–2023 年常只有一個合約；只作讀值')
