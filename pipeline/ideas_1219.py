# -*- coding: utf-8 -*-
"""2026-12-19 運營 chart-ideas.md 12/14–12/19 那批（使用者：「全部處理」）的資料端。頁面端在 next/ideas1219.py。
每個函式各自失敗不擋別的（collect.py 逐一 try）。全部只作讀值。
  gold_dd   以黃金計價的歷輪回撤（Yahoo GC=F）：BTC÷黃金從每輪高點跌了多少、各輪最深，對齊高點那天
  dxy_ev    美元指數（Yahoo DX-Y.NYB）從 52 週高點回落 5% 的日子，之後 BTC 30／90 天，和任一天比
  okx_ls    OKX BTC-USDT 永續：大戶部位多空比 vs 全部帳戶多空比（2024 起，每天一筆）
  sopr_z    短期持有者 SOPR（Bitview ssopr）對自己過去 365 天的 Z 分數，歷次低點
  reclaim   歷輪熊底之後多久站回上一輪高點，對齊低點那天
  cvdd_ex   CVDD 扣掉疑似搬錢包日多出來的幣天銷毀（Bitview cdd）
"""
import json, math, time, urllib.request, datetime as dt, statistics as stt

D0 = dt.date(1970, 1, 1)
dn = lambda d: (dt.date.fromisoformat(d) - D0).days
ymd = lambda t: dt.datetime.utcfromtimestamp(t).strftime('%Y-%m-%d')


def _get(u, tries=3):
    for i in range(tries):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40))
        except Exception:
            if i == tries - 1: raise
            time.sleep(2 + 3 * i)


def yahoo(sym, frm='2010-01-01'):
    t0 = int((dt.date.fromisoformat(frm) - D0).days * 86400)
    r = _get('https://query1.finance.yahoo.com/v8/finance/chart/%s?period1=%d&period2=%d&interval=1d' % (sym, t0, int(time.time())))['chart']['result'][0]
    cl = r['indicators']['quote'][0]['close']
    return {ymd(t): c for t, c in zip(r['timestamp'], cl) if c}


def _ffill(src, days):
    out, last = {}, None
    for d in days:
        if d in src: last = src[d]
        if last is not None: out[d] = last
    return out


# ---------- 以黃金計價的歷輪回撤 ----------
def gold_dd(px, tops, gold=None, span=1500):
    """px：{date: BTC 收盤}；tops：[[date, price]] 歷輪 BTC 頂（cycle.tops）。每輪取 BTC 頂前後 120 天內 BTC÷黃金最高的那天當起點。"""
    gold = gold or yahoo('GC=F', '2010-01-01')
    D = sorted(d for d in px if d >= min(gold)); g = _ffill(gold, D); R = {d: px[d] / g[d] for d in D if d in g and g[d]}
    RD = sorted(R); cyc = []
    for t, _ in tops:
        a, b = dn(t) - 120, dn(t) + 120
        win = [d for d in RD if a <= dn(d) <= b]
        if not win: continue
        pk = max(win, key=lambda d: R[d]); i0 = RD.index(pk)
        # 這一輪到下一輪起點前（或資料尾）
        cyc.append(dict(top=pk, btc_top=t, i0=i0))
    out = []
    for j, c in enumerate(cyc):
        end = cyc[j + 1]['i0'] if j + 1 < len(cyc) else len(RD)
        seg = RD[c['i0']:end][:span]; r0 = R[RD[c['i0']]]
        low = min(seg, key=lambda d: R[d])
        rows = [[k, round(R[d] / r0, 4)] for k, d in enumerate(seg)][::3]
        out.append(dict(top=c['top'], btc_top=c['btc_top'], dd=round((R[low] / r0 - 1) * 100, 1), low=low, low_day=seg.index(low),
                        now=j == len(cyc) - 1, day=len(seg) - 1, cur=round((R[seg[-1]] / r0 - 1) * 100, 1), rows=rows))
    d1 = RD[-1]
    return dict(date=d1, ratio=round(R[d1], 2), gold=round(g[d1], 1), cycles=out, src='Yahoo Finance（COMEX 黃金期貨 GC=F）',
                note='BTC 收盤 ÷ 黃金期貨收盤（週末沿用週五）；每輪從 BTC 頂前後 120 天內 BTC÷黃金最高那天起算；只作讀值，不換算成美元價位')


# ---------- 美元從 52 週高點回落 5% ----------
def dxy_ev(px, dxy=None, drop=5.0, gap=60):
    dxy = dxy or yahoo('DX-Y.NYB', '2009-01-01'); end = max(px)
    dxy = {d: v for d, v in dxy.items() if d <= end}   # 2026-12-28 Yahoo 會給當天還沒收盤的一筆（週一早上跑到 12/28），只留到最後一個 BTC 收盤日
    D = sorted(dxy); hi = []; ev = []; armed = True
    for i, d in enumerate(D):
        w = [dxy[x] for x in D[max(0, i - 251):i + 1]]; h = max(w); dd = (dxy[d] / h - 1) * 100
        hi.append((d, h, dd))
        if dxy[d] >= h: armed = True   # 創 52 週新高才重新算下一次
        if armed and dd <= -drop and d >= '2011-01-01':
            ev.append(d); armed = False
    PD = sorted(px)
    def fwd(d, n):
        j = next((k for k, x in enumerate(PD) if x >= d), None)
        if j is None or j + n >= len(PD): return None
        return (px[PD[j + n]] / px[PD[j]] - 1) * 100
    E = [dict(d=d, dxy=round(dxy[d], 2), r30=fwd(d, 30), r90=fwd(d, 90)) for d in ev]
    for e in E:
        for k in ('r30', 'r90'): e[k] = None if e[k] is None else round(e[k], 1)
    base = [fwd(d, 90) for d in PD if '2011-01-01' <= d][::5]; base = [b for b in base if b is not None]
    base30 = [fwd(d, 30) for d in PD if '2011-01-01' <= d][::5]; base30 = [b for b in base30 if b is not None]
    st = lambda v: dict(n=len(v), up=round(sum(x > 0 for x in v) / len(v) * 100), med=round(stt.median(v), 1), worst=round(min(v), 1)) if v else None
    d1, h1, dd1 = hi[-1]
    PX = sorted(px); _lp = lambda d: px.get(d) or px[max((x for x in PX if x <= d), default=PX[0])]
    rows = [[dn(d), round(_lp(d)), round(dxy[d], 2), round(dd, 2)] for d, h, dd in hi if d >= '2014-01-01']
    return dict(date=d1, dxy=round(dxy[d1], 2), hi52=round(h1, 2), dd=round(dd1, 2), events=E,
                s90=st([e['r90'] for e in E if e['r90'] is not None]), s30=st([e['r30'] for e in E if e['r30'] is not None]),
                b90=st(base), b30=st(base30), rows=rows, drop=drop, src='Yahoo Finance（美元指數 DX-Y.NYB）',
                note='美元指數收盤比過去 52 週最高低 5%（含）的第一天算一次，之後要再創 52 週新高才算下一次；BTC 之後 30／90 天用收盤；和 2011 年起任一天比；只作讀值')


# ---------- OKX 大戶部位 vs 帳戶 ----------
OKX = 'https://www.okx.com/api/v5/rubik/stat/contracts/%s?instId=BTC-USDT-SWAP&period=1D&limit=100'


def _okx_all(ep, pages=15):
    out, end = {}, None
    for _ in range(pages):
        d = _get(OKX % ep + (('&end=%s' % end) if end else '')).get('data') or []
        if not d: break
        for t, v in d: out[ymd(int(t) / 1000)] = float(v)
        end = d[-1][0]; time.sleep(1.2)
    return out


def okx_ls(last, px):
    pos = _okx_all('long-short-position-ratio-contract-top-trader'); acc = _okx_all('long-short-account-ratio-contract')
    # OKX 1D 標在 UTC+8 00:00（＝前一天 16:00 UTC），收在前一個 UTC 日
    sh = lambda d: (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()
    P = {sh(d): v / (1 + v) * 100 for d, v in pos.items()}; A = {sh(d): v / (1 + v) * 100 for d, v in acc.items()}
    D = [d for d in sorted(set(P) & set(A)) if d <= last and d in px]
    if len(D) < 200: raise RuntimeError('OKX 多空比只有 %d 天' % len(D))
    d1 = D[-1]; gapv = [A[d] - P[d] for d in D]
    rows = [[dn(d), round(px[d]), round(P[d], 1), round(A[d], 1)] for d in D]
    srt = sorted(gapv); g1 = A[d1] - P[d1]
    return dict(date=d1, pos=round(P[d1], 1), acc=round(A[d1], 1), gap=round(g1, 1), gap_pct=round(sum(x < g1 for x in srt) / len(srt) * 100),
                pos7=round(P[D[-8]], 1) if len(D) > 8 else None, acc7=round(A[D[-8]], 1) if len(D) > 8 else None,
                gap_max=dict(d=D[gapv.index(max(gapv))], v=round(max(gapv), 1)), since=D[0], rows=rows, src='OKX',
                note='OKX BTC-USDT 永續：大戶（持倉前 5% 的帳戶）多單部位佔多空部位合計的 %，和全部帳戶裡持多單的帳戶 %；比值換成多方佔比；只作讀值')


# ---------- 短期持有者 SOPR 的 Z 分數 ----------
def sopr_z(bv, px, win=365, th=-3.0):
    s = bv.get('ssopr') or {}; D = sorted(d for d in s if s[d])
    Z = {}
    for i in range(win, len(D)):
        w = [s[x] for x in D[i - win:i]]; m = sum(w) / win; sd = (sum((x - m) ** 2 for x in w) / win) ** .5
        if sd > 0: Z[D[i]] = (s[D[i]] - m) / sd
    ZD = sorted(Z); lows = []; cur = None
    for d in ZD:   # 低於門檻的每一段取最低那天；隔 30 天以上算新的一段
        if Z[d] <= th:
            if cur and dn(d) - dn(cur['end']) <= 30:
                cur['end'] = d
                if Z[d] < cur['z']: cur.update(d=d, z=Z[d])
            else:
                cur = dict(d=d, z=Z[d], end=d); lows.append(cur)
    srt = sorted(Z[d] for d in ZD if d >= '2012-01-01'); d1 = ZD[-1]
    rk = sum(1 for x in srt if x < Z[d1])
    PD = sorted(px)
    def fwd(d, n):
        j = next((k for k, x in enumerate(PD) if x >= d), None)
        return None if j is None or j + n >= len(PD) else round((px[PD[j + n]] / px[PD[j]] - 1) * 100, 1)
    L = [dict(d=l['d'], z=round(l['z'], 2), px=round(px.get(l['d']) or 0), r90=fwd(l['d'], 90)) for l in lows]
    rows = [[dn(d), round(px[d]) if d in px else None, round(Z[d], 2), round(s[d], 4)] for d in ZD if d >= '2012-01-01'][::2]
    if rows[-1][0] != dn(d1): rows.append([dn(d1), round(px.get(d1) or 0), round(Z[d1], 2), round(s[d1], 4)])
    return dict(date=d1, z=round(Z[d1], 2), sopr=round(s[d1], 4), rank=rk + 1, n=len(srt), lows=L, th=th, win=win, rows=rows, src='Bitview',
                note='Bitview 短期持有者 SOPR 每日值，對自己過去 365 天的平均和標準差算 Z 分數；低於 −3 的每一段取最低那天（隔 30 天以上算新的一段）；排名從 2012 年起；只作讀值')


# ---------- 熊底之後多久站回上一輪高點 ----------
def reclaim(px, tops, bottoms, span=1100):
    D = sorted(px); out = []
    for (b, bp), (t, tp) in zip(bottoms, tops):
        if b <= t: continue
        i0 = D.index(b) if b in D else next(k for k, x in enumerate(D) if x >= b)
        top_close = max(px[d] for d in D if d <= b)   # 低點之前的最高收盤（上一輪頂）
        seg = D[i0:i0 + span]; rows = []; back = None
        for k, d in enumerate(seg):
            rows.append([k, round(px[d] / top_close, 4)])
            if back is None and px[d] >= top_close: back = k
        side = sum(1 for d in seg[:back if back is not None else len(seg)] if px[d] <= px[seg[0]] * 1.5)   # 低點上方 50% 以內待了幾天
        out.append(dict(low=b, top=t, low_px=round(px[seg[0]]), top_px=round(top_close), back=back, side=side, now=seg[-1] == D[-1],
                        day=len(seg) - 1, cur=round(px[seg[-1]] / top_close, 4), rows=rows[::2] + ([rows[-1]] if len(rows) % 2 == 0 else [])))
    return dict(date=D[-1], cycles=out, note='每輪熊底（cycle.bottoms）那天起算，價格 ÷ 低點之前的最高收盤；站回＝第一次收盤回到那個高點；橫盤天數＝站回之前收盤在低點上方 50% 以內的天數；這一輪的低點還沒確認；只作讀值')


# ---------- CVDD 扣掉疑似搬錢包日 ----------
def cvdd_ex(bv, px, moves, cv_now, cv_date):
    """Bitview cdd（幣天銷毀）。CVDD＝累計（每天幣天銷毀 × 當天價格）÷（天數 × 600 萬）。
    搬錢包日的幣天銷毀換成前 30 天中位數，多出來的那一截 × 當天價格，從累計扣掉，同一個分母。"""
    cdd = bv.get('cdd') or {}; D = sorted(d for d in cdd if cdd[d] is not None)
    ex, det = 0.0, []
    for m in moves or []:
        d = m['date']
        if d not in cdd or d > cv_date: continue
        i = D.index(d); med = stt.median(cdd[x] for x in D[max(0, i - 30):i]); p = px.get(d)
        if not p: continue
        x = max(0.0, cdd[d] - med); ex += x * p; det.append(dict(d=d, cdd=round(cdd[d] / 1e6, 1), med=round(med / 1e6, 1), x=round(x / 1e6, 1)))
    # 分母：反推當天的「天數 × 600 萬」，用累計 ÷ CVDD（直接用 Bitview 自己的值，避免起點定義不同）
    cum = sum(cdd[d] * px[d] for d in D if d <= cv_date and d in px)
    den = cum / cv_now if cv_now else None
    adj = cv_now - ex / den if den else None
    return dict(date=cv_date, cvdd=round(cv_now), adj=round(adj) if adj else None, days=det,
                share=round(ex / cum * 100, 2) if cum else None,
                note='疑似搬錢包日（onchain.moves.days）的幣天銷毀換成前 30 天中位數，多出來的部分乘當天價格後從累計扣掉；分母用 Bitview CVDD 反推；只作讀值')


# ---------- 現貨 ETF：換成顆數、急跌之後怎麼流 ----------
def etf_x(px, F, last, btc_day=450):
    """F：etf_src.fetch() 的每日各檔淨流量（美元，含 GBTC）。÷ 當天收盤＝顆數；急跌分組＝之前 5 個交易日 BTC 跌幅，之後 5／10 個交易日淨流量平均（百萬美元）"""
    E = [(d, sum(f.values()) / 1e6) for d, f in sorted(F.items()) if d <= last and d in px and f]
    if len(E) < 200: raise RuntimeError('ETF 只有 %d 天' % len(E))
    btc = [(d, m * 1e6 / px[d]) for d, m in E]
    rows = [[dn(d), round(b), round(sum(x for _, x in btc[max(0, i - 29):i + 1]))] for i, (d, b) in enumerate(btc)]
    d1 = E[-1][0]; s30 = rows[-1][2]; s7 = round(sum(b for _, b in btc[-5:]))
    G = {'a': [], 'b': [], 'c': [], 'all': []}   # a：5 天跌 10% 以上；b：跌 5–10%；c：其他
    for i in range(5, len(E) - 10):
        r5 = (px[E[i][0]] / px[E[i - 5][0]] - 1) * 100
        n5 = sum(m for _, m in E[i + 1:i + 6]) / 5; n10 = sum(m for _, m in E[i + 1:i + 11]) / 10
        g = 'a' if r5 <= -10 else 'b' if r5 <= -5 else 'c'
        G[g].append((E[i][0], r5, n5, n10)); G['all'].append((E[i][0], r5, n5, n10))
    st = lambda v: dict(n=len(v), n5=round(sum(x[2] for x in v) / len(v)), n10=round(sum(x[3] for x in v) / len(v)),
                        out5=round(sum(1 for x in v if x[2] < 0) / len(v) * 100)) if v else None
    r5_now = (px[d1] / px[E[-6][0]] - 1) * 100 if len(E) > 6 else None
    return dict(date=d1, s30=s30, s5=s7, d1btc=rows[-1][1], btc_day=btc_day, rows=rows, since=E[0][0],
                grp={k: st(v) for k, v in G.items()}, a_days=[x[0] for x in G['a']], r5_now=round(r5_now, 1) if r5_now is not None else None,
                note='美國現貨 ETF 每日淨流量（百萬美元）÷ 當天 BTC 收盤＝約當顆數（發行商實際申購用的價格不同，只是估算）；急跌分組看之前 5 個交易日 BTC 收盤的跌幅，之後 5／10 個交易日的平均每日淨流量；只作讀值')
