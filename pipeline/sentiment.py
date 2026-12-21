"""2026-11-09 使用者要求（「還能做什麼市場情緒層面的圖表」→「按照你說的做」）：三張情緒圖，外加開始累積選擇權看跌／看漲比。
都是免費、不用金鑰的公開資料，不佔 bitcoin-data 額度；只作讀值、不是買賣訊號，回測一律附樣本數。

fng_viz   恐懼貪婪指數全部歷史（alternative.me，2018/02 起）：歷次極度恐懼（≤ 20）、極度貪婪（≥ 80）之後 30／90 天漲跌。
wiki_viz  散戶關注度：英文維基百科「Bitcoin」條目每日瀏覽量（Wikimedia 公開 API，2015/07 起，只算真人 user）。
          7 日平均 ÷ 自己過去一年的中位數；大量新手湧入時會暴增（2017/12、2021 年都是），只代表關注度，不分買賣。
          2026-12-21 lows：歷次週期低點前後的絕對瀏覽量（30 日平均）——低點那天不是最低，最低在 600 多天後，關注度跟在價格後面。
cot_viz   CME 機構持倉：CFTC 每週「金融期貨交易者持倉」（Traders in Financial Futures）的 CME 比特幣期貨（代號 133741，每口 5 顆）。
          槓桿基金（避險基金、CTA）與資產管理機構的淨部位（多單 − 空單）。槓桿基金的空單很大一部分是基差交易
          （買現貨／ETF、放空期貨賺價差），不等於看空；週二持倉、週五公布。
pcr_update 選擇權看跌／看漲比（Deribit 全部到期的未平倉與 24 小時成交）與 25Δ 風險逆轉：每天存一筆到 coc_cache/opt_daily.json。
          Deribit 不提供歷史，從 2026-11-09 開始累積，之後再畫圖。
x 一律為 1970-01-01 起的天數；px＝統一收盤 {日期: 價}。"""
import datetime as dt, json, os, statistics as st, subprocess
from stage_viz import dn, thin
from oc_extra import _fwd, _base, _stat

UA = 'Daybreak/1.0 (https://daybreak.aronlab.dev)'   # Wikimedia 要求說明用途的 User-Agent（不放個人資料）
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)))
OPT_DAILY = os.path.join(ROOT, 'coc_cache', 'opt_daily.json')


def _get(url, timeout=60):
    out = subprocess.run(['curl', '-sS', '--max-time', str(timeout), '-A', UA, url], capture_output=True, text=True).stdout
    if not out.strip().startswith(('{', '[')): raise RuntimeError(f'{url[:80]}：{out[:120]}')
    return json.loads(out)


def _prices(px, last):
    D = sorted(d for d in px if d <= last and px[d])
    return D, {d: i for i, d in enumerate(D)}, (lambda d: px.get(d))


def _near_price(px, D, d):
    """d 當天或之前最近一天的收盤（週資料、缺日用）"""
    import bisect
    i = bisect.bisect_right(D, d) - 1
    return (D[i], px[D[i]]) if i >= 0 else (None, None)


def _eps(D, ix, P, days, cond, gap=30):
    """條件成立的段落起點（隔 gap 天以上算新的一段），附 30／90 天後漲跌"""
    out, prev = [], None
    for d in days:
        if not cond(d): continue
        if prev is None or dn(d) - dn(prev) > gap:
            d0 = d if d in ix else None
            if d0: out.append(dict(date=d, price=round(P(d)), r30=_fwd(D, ix, P, d, 30), r90=_fwd(D, ix, P, d, 90)))
        prev = d
    return out


# ---------- 恐懼貪婪指數 ----------
FG_LO, FG_HI = 20, 80


def fng_viz(px, last, step=2):
    j = _get('https://api.alternative.me/fng/?limit=0&format=json')
    # 2026-12-04：alternative.me 標的是發布日（00:00 UTC），反映前一天的市場，日期往前一天對齊日線（見 collect.py G9e）
    fg = sorted(((dt.datetime.fromtimestamp(int(x['timestamp']), dt.timezone.utc).date() - dt.timedelta(days=1)).isoformat(), int(x['value']), x['value_classification']) for x in j['data'])
    fg = [x for x in fg if x[0] <= last]
    if len(fg) < 1000: raise RuntimeError(f'恐懼貪婪只有 {len(fg)} 天')
    D, ix, P = _prices(px, last); V = {d: v for d, v, _ in fg}; days = [d for d, _, _ in fg if d in ix]
    d1, v1, lab = fg[-1]
    zone = lambda v: 'xf' if v <= FG_LO else 'xg' if v >= FG_HI else 'mid'
    z1, since = zone(v1), d1
    for d, v, _ in reversed(fg):
        if zone(v) != z1: break
        since = d
    fear = _eps(D, ix, P, days, lambda d: V[d] <= FG_LO); greed = _eps(D, ix, P, days, lambda d: V[d] >= FG_HI)
    H = [v for _, v, _ in fg]; back = lambda n: V.get((dt.date.fromisoformat(d1) - dt.timedelta(days=n)).isoformat())
    cm = cmc_fng(last)   # 2026-12-05 第二條線：CoinMarketCap 自己的恐懼貪婪指數（2023-06 起）；失敗就只畫 alternative.me
    C = cm.pop('_v') if cm else {}
    rows = thin([[dn(d), round(P(d)), V[d], C.get(d)] for d in days], step)
    if rows[-1][0] != dn(d1) and d1 in ix: rows.append([dn(d1), round(P(d1)), v1, C.get(d1)])
    lo = min(fg, key=lambda x: x[1]); hi = max(fg, key=lambda x: x[1])
    return dict(date=d1, value=v1, label=lab, d7=back(7), d30=back(30), avg30=round(st.mean(H[-30:]), 1), pct=round(sum(h < v1 for h in H) / len(H) * 100, 1),
                zone=z1, since=since, lo=FG_LO, hi=FG_HI, low=dict(date=lo[0], value=lo[1]), high=dict(date=hi[0], value=hi[1]),
                share_xf=round(sum(h <= FG_LO for h in H) / len(H) * 100, 1), share_xg=round(sum(h >= FG_HI for h in H) / len(H) * 100, 1),
                fear=fear, greed=greed, f30=_stat([e['r30'] for e in fear]), f90=_stat([e['r90'] for e in fear]), g30=_stat([e['r30'] for e in greed]), g90=_stat([e['r90'] for e in greed]),
                base30=_base(D, ix, P, 30, fg[0][0]), base90=_base(D, ix, P, 90, fg[0][0]), since_first=fg[0][0], rows=rows, src='alternative.me', cmc=cm,
                note='alternative.me 恐懼貪婪指數（0 極度恐懼、100 極度貪婪）；rows 第 4 欄是 CoinMarketCap 版本（2023-06 起，沒有就是 null）；極度恐懼 ≤ 20、極度貪婪 ≥ 80（隔 30 天以上算新的一段）；情緒是反向參考，只作讀值')



def cmc_fng(last):
    """CoinMarketCap 恐懼貪婪指數（2026-12-05 使用者看到外面「恐慌到 2」，網站是 alternative.me 的 9，要求「加第二條線」）。
    兩家算法不同：CMC 看前幾大幣、一天內一直更新，2023-06-29 才開始有。
    日期：timestamp 是 D 日 00:00 UTC 的點，裡面的 btcPrice 等於 D−1 的收盤，所以和 alternative.me 一樣往前一天；
    最後一筆是即時值（例如 01:53），用「時間減 12 小時」取日期，00:05 跑時也算前一天收盤，白天的半天值超過 last 會被濾掉。
    公開但非正式的 data-api，失敗回 None。"""
    try:
        now = int(dt.datetime.now(dt.timezone.utc).timestamp())
        L = _get('https://api.coinmarketcap.com/data-api/v3/fear-greed/chart?start=1687996800&end=%d' % now)['data']['dataList']
        C = {}
        for x in L:
            d = (dt.datetime.fromtimestamp(int(x['timestamp']), dt.timezone.utc) - dt.timedelta(hours=12)).date().isoformat()
            if d <= last: C[d] = int(x['score'])
        if len(C) < 700: raise RuntimeError('CMC 恐懼貪婪只有 %d 天' % len(C))
        K = sorted(C); H = [C[d] for d in K]; d1 = K[-1]; v1 = C[d1]; lo = min(K, key=lambda d: (C[d], d))
        back = lambda n: C.get((dt.date.fromisoformat(d1) - dt.timedelta(days=n)).isoformat())
        return dict(_v=C, date=d1, value=v1, d7=back(7), d30=back(30), first=K[0], pct=round(sum(h < v1 for h in H) / len(H) * 100, 1),
                    low=dict(date=lo, value=C[lo]), n_le=sum(h <= v1 for h in H), src='CoinMarketCap')
    except Exception as e:
        print('cmc_fng', e); return None

# ---------- 散戶關注度（維基百科瀏覽量） ----------
WK_SPIKE = 2.5


def _wiki_lows(days, v, D, ix, P, first):
    """2026-12-21 歷次週期低點前後的絕對瀏覽量（使用者貼的說法：熊底時關注度也在最低、之後價格先漲人才回來）。
    一律用 30 日平均比（單週會被新聞帶著跳）。每個低點：低點那天、低點之後到下一個週期高點之間的最低（還沒走到高點就到最新一天）、
    前一個高點到低點之間的最低、一年後、回到低點那天水準花了幾天。週期高低點讀 data/model.json（cycle_low.py 會跟著新低移動最後一個）。"""
    m = json.load(open(os.path.join(ROOT, '..', 'data', 'model.json')))
    tops = [t[0] for t in m['cycle_tops']]; v30 = {}
    for i, d in enumerate(days): w = v[max(0, i - 29):i + 1]; v30[d] = sum(w) / len(w)
    U = [d for d in days if d in ix]; last = U[-1]; gap = lambda a, b: dn(b) - dn(a); pc = lambda a, b: round((b / a - 1) * 100, 1)
    out = []
    for L, _ in m['cycle_bottoms']:
        if L < first or L not in v30 or L not in ix: continue
        nt = next((t for t in tops if t > L), None); pt = max((t for t in tops if t < L), default=None)
        aft = [d for d in U if L <= d <= (nt or last)]; t = min(aft, key=lambda d: v30[d])
        bef = [d for d in U if (pt or first) <= d <= L]; b = min(bef, key=lambda d: v30[d])
        y1 = next((d for d in U if gap(L, d) >= 365), None)
        bk = next((d for d in U if d > t and v30[d] >= v30[L]), None) if t != L else None
        out.append(dict(d=L, px=round(P(L)), v=round(v30[L]), open=nt is None,
                        tr=dict(d=t, v=round(v30[t]), days=gap(L, t), px=pc(P(L), P(t))), pre=dict(d=b, v=round(v30[b]), days=gap(L, b), px=pc(P(L), P(b))),
                        y1=dict(px=pc(P(L), P(y1)), v=pc(v30[L], v30[y1])) if y1 else None,
                        back=dict(d=bk, days=gap(L, bk), px=pc(P(L), P(bk))) if bk else None))
    return out


def wiki_viz(px, last, step=2):
    end = last.replace('-', '')
    j = _get(f'https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/Bitcoin/daily/20150701/{end}')
    raw = sorted((f"{x['timestamp'][:4]}-{x['timestamp'][4:6]}-{x['timestamp'][6:8]}", int(x['views'])) for x in j['items'])
    if len(raw) < 2000: raise RuntimeError(f'維基百科瀏覽量只有 {len(raw)} 天')
    days = [d for d, _ in raw]; v = [x for _, x in raw]
    v7, med, ratio = {}, {}, {}
    import bisect
    win = []
    for i, d in enumerate(days):
        v7[d] = sum(v[max(0, i - 6):i + 1]) / len(v[max(0, i - 6):i + 1])
        bisect.insort(win, v7[d])
        if i >= 365: win.pop(bisect.bisect_left(win, v7[days[i - 365]]))
        if i >= 365: med[d] = win[len(win) // 2]; ratio[d] = v7[d] / med[d]
    D, ix, P = _prices(px, last); R_ = [d for d in days if d in ratio and d in ix]
    d1 = R_[-1]; H = [v7[d] for d in R_]
    spikes = _eps(D, ix, P, R_, lambda d: ratio[d] >= WK_SPIKE, gap=60)
    for e in spikes:   # 這一段的最高倍數
        w = [d for d in R_ if 0 <= dn(d) - dn(e['date']) <= 60]; m = max(w, key=lambda d: ratio[d]); e['peak'] = round(ratio[m], 1); e['peak_date'] = m
    vd = dict(raw)   # 第 5 欄＝當天瀏覽量 ÷ 同一個一年中位數（D1）；第 6 欄＝30 日平均（2026-12-21「每天幾次」視圖用）；最近 400 天每天都留
    v30 = {d: sum(v[max(0, i - 29):i + 1]) / len(v[max(0, i - 29):i + 1]) for i, d in enumerate(days)}
    from stage_viz import thin_recent
    rows = thin_recent([[dn(d), round(P(d)), round(v7[d]), round(ratio[d], 2), round(vd[d] / med[d], 2), round(v30[d])] for d in R_], step)
    try: lows = _wiki_lows(days, v, D, ix, P, R_[0])
    except Exception as e: lows = None; print('  wiki lows 失敗:', str(e)[:80])
    top = max(R_, key=lambda d: v7[d]); back = max((d for d in R_ if dn(d) <= dn(d1) - 30), default=None)
    return dict(date=d1, v7=round(v7[d1]), med=round(med[d1]), ratio=round(ratio[d1], 2), r30=round(ratio[back], 2) if back else None, pct=round(sum(h < v7[d1] for h in H) / len(H) * 100, 1),
                peak=dict(date=top, v7=round(v7[top])), spike=WK_SPIKE, spikes=spikes, s30=_stat([e['r30'] for e in spikes]), s90=_stat([e['r90'] for e in spikes]),
                base30=_base(D, ix, P, 30, R_[0]), base90=_base(D, ix, P, 90, R_[0]), rows=rows, lows=lows, v30=round(v30[d1]), src='Wikimedia',
                note='英文維基百科「Bitcoin」條目每日瀏覽量（只算真人）；7 日平均 ÷ 過去一年中位數；倍數 ≥ 2.5 算暴增（隔 60 天以上算新的一段）；只代表關注度、不分買賣，只作讀值')


# ---------- CME 機構持倉（CFTC） ----------
COT_CODE, COT_BTC = '133741', 5   # 輸出全部已經乘過，是顆數；用 flows.cot 的人不要再乘 5（運營 11/28、12/03 兩次重複乘，基差被放大 5 倍）


def cot_viz(px, last):
    q = ('https://publicreporting.cftc.gov/resource/gpe5-46if.json?$select=report_date_as_yyyy_mm_dd,open_interest_all,lev_money_positions_long,lev_money_positions_short,'
         'asset_mgr_positions_long,asset_mgr_positions_short&$where=cftc_contract_market_code=%27' + COT_CODE + '%27&$order=report_date_as_yyyy_mm_dd&$limit=5000')
    j = _get(q.replace(' ', '%20'))
    f = lambda r, k: int(float(r.get(k) or 0))
    W = [(r['report_date_as_yyyy_mm_dd'][:10], f(r, 'open_interest_all'), f(r, 'lev_money_positions_long') - f(r, 'lev_money_positions_short'),
          f(r, 'asset_mgr_positions_long') - f(r, 'asset_mgr_positions_short'), f(r, 'lev_money_positions_short')) for r in j]
    W = [w for w in W if w[0] <= last and w[1] > 0]
    if len(W) < 200: raise RuntimeError(f'CFTC 只有 {len(W)} 週')
    D = sorted(d for d in px if d <= last and px[d])
    rows = []
    for d, oi, lev, am, ls in W:
        _, p = _near_price(px, D, d)
        rows.append([dn(d), round(p) if p else None, lev * COT_BTC, am * COT_BTC, oi * COT_BTC])
    d1, oi1, lev1, am1, ls1 = W[-1]
    # 2026-12-16 起 CFTC 一週發兩次（週一、週三的持倉），不能再用「往前數 4 筆／52 筆」當 4 週／52 週前：改找 28／364 天前最近的那筆
    _bk = lambda n: next((w for w in reversed(W) if (dt.date.fromisoformat(d1) - dt.date.fromisoformat(w[0])).days >= n), None)
    w4 = _bk(28); w52 = _bk(364)
    L = [w[2] for w in W]; A = [w[3] for w in W]
    pct = lambda H, v: round(sum(h < v for h in H) / len(H) * 100, 1)
    return dict(date=d1, lev=lev1 * COT_BTC, am=am1 * COT_BTC, oi=oi1 * COT_BTC, lev_short_share=round(ls1 / oi1 * 100, 1),
                lev4=(lev1 - w4[2]) * COT_BTC if w4 else None, am4=(am1 - w4[3]) * COT_BTC if w4 else None, oi52=round((oi1 / w52[1] - 1) * 100, 1) if w52 else None,
                lev_pct=pct(L, lev1), am_pct=pct(A, am1), lev_min=dict(date=W[L.index(min(L))][0], v=min(L) * COT_BTC), am_max=dict(date=W[A.index(max(A))][0], v=max(A) * COT_BTC),
                since=W[0][0], weeks=len(W), rows=rows, src='CFTC', code=COT_CODE,
                note='CFTC 金融期貨交易者持倉（Traders in Financial Futures，期貨部分），CME 比特幣期貨 133741；rows、lev、am、oi、lev4、am4 都已經換算成顆（每口 5 顆已經乘過），不要再乘 5；淨部位＝多單 − 空單；'
                     '槓桿基金的空單多半是基差交易（買現貨或 ETF、放空期貨），不等於看空；2026-12-16 前每週一次（週二持倉、週五公布），之後一週兩次（週一持倉週三公布、週三持倉週五公布）；只作讀值')


# ---------- 選擇權看跌／看漲比（開始累積） ----------
def pcr_update(opt_result, last, rr25=None):
    oi_p = sum(o.get('open_interest') or 0 for o in opt_result if o['instrument_name'].endswith('-P'))
    oi_c = sum(o.get('open_interest') or 0 for o in opt_result if o['instrument_name'].endswith('-C'))
    vo_p = sum(o.get('volume') or 0 for o in opt_result if o['instrument_name'].endswith('-P'))
    vo_c = sum(o.get('volume') or 0 for o in opt_result if o['instrument_name'].endswith('-C'))
    if not oi_c or not vo_c: raise RuntimeError('Deribit 選擇權未平倉或成交是 0')
    try: c = json.load(open(OPT_DAILY))
    except Exception: c = {'_about': 'Deribit BTC 選擇權每日快照（資料管線 00:06 UTC 左右取得，記在前一個收盤日）：看跌／看漲比（未平倉、24 小時成交，單位 BTC）與 30 天 25Δ 風險逆轉；2026-11-09 開始累積', 'days': {}}
    import snapday   # 2026-12-04：收盤後 3 小時以後的重跑不覆寫收盤日那筆（見 snapday.py）
    if not snapday.keep(last in c['days'], last): c['days'][last] = dict(oi_pcr=round(oi_p / oi_c, 3), vol_pcr=round(vo_p / vo_c, 3), oi_put=round(oi_p), oi_call=round(oi_c),
                           rr25=(rr25 or {}).get('rr'), fly=(rr25 or {}).get('fly'))
    os.makedirs(os.path.dirname(OPT_DAILY), exist_ok=True)
    json.dump(c, open(OPT_DAILY, 'w'), ensure_ascii=False, indent=0, sort_keys=True)
    days = sorted(c['days']); x = c['days'][last]
    return dict(date=last, oi_pcr=x['oi_pcr'], vol_pcr=x['vol_pcr'], oi_put=x['oi_put'], oi_call=x['oi_call'], rr25=x['rr25'], first=days[0], n=len(days),
                fly=x.get('fly'), rows=[[dn(d), c['days'][d]['oi_pcr'], c['days'][d]['vol_pcr'], c['days'][d].get('rr25'), c['days'][d].get('fly')] for d in days], src='Deribit',
                note='Deribit BTC 選擇權全部到期：看跌未平倉 ÷ 看漲未平倉、24 小時成交同理；> 1＝買看跌（避險或看空）的部位比看漲多；每天累積一筆，只作讀值')
