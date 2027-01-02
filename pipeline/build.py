"""Daybreak 資料建置：把 collect.py 輸出的 today.json 整理成網站讀的 data/latest.json，並更新 data/history/。
用法（在倉庫根目錄）：python3 pipeline/build.py pipeline/today.json
只輸出市場資料與模型讀值；不含任何個人持倉資訊。"""
# 2026-12-20 repo 瘦身：latest.json、data/next*.js、app/index.html 不在 main，放在 site-data 分支；讀之前先確認工作目錄裡有最新的（pipeline/sdata.py）
try:
    import importlib.util as _iu, os as _os
    _sp = _iu.spec_from_file_location('sdata', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', 'pipeline', 'sdata.py'))
    _sd = _iu.module_from_spec(_sp); _sp.loader.exec_module(_sd); _sd.need()
except Exception as _e: print('sdata:', _e, file=__import__('sys').stderr)
import json, sys, os, math, subprocess, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
td = json.load(open(sys.argv[1] if len(sys.argv) > 1 else P('pipeline', 'today.json')))
model = json.load(open(P('data', 'model.json')))
# 2026-11-03 使用者要求：長期路徑的每月例行重估自動化（換錨、補已實現點、貝氏更新權重、61,000 失效、包絡檢查），規則見 path_review.py。
#   到了月底就做一次並寫回 data/model.json；形狀要不要重畫需要判斷，只標記 fan.reshape_needed
try:
    import path_review
    _ix = P('data', 'history', 'index.json')
    _closes = {x['date']: x['close'] for x in (json.load(open(_ix)) if os.path.exists(_ix) else []) if x.get('close')}
    _closes[td['bar_date']] = td['bar']['c']
    _pchg, _pdone = path_review.review(model['paths'], _closes, td['bar_date'])
    if _pchg: path_review.write_paths(P('data', 'model.json'), model['paths']); print('path_review', [(r['kind'], r.get('month') or r['date'], r['after']) for r in _pdone])
    model['paths']['fan'] = path_review.fan(model['paths'], _closes, td['bar_date'])
except Exception as e: print('path_review 失敗', e)
etf = json.load(open(P('data', 'etf.json')))
EP = dt.date(1970, 1, 1)
dn = lambda s: (dt.date.fromisoformat(s[:10]) - EP).days

def get(url):
    out = subprocess.run(['curl', '-sS', '--max-time', '60', url], capture_output=True, text=True).stdout
    return json.loads(out)

# 長期價格（CoinMetrics，每 7 天一點，2012 起）
hist = []
try:
    cm = get('https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=PriceUSD&frequency=1d&start_time=2012-01-01&page_size=10000')['data']
    px = [(x['time'][:10], float(x['PriceUSD'])) for x in cm if x.get('PriceUSD')]
    hist = [[dn(d), round(p, 2)] for d, p in px[::-7]][::-1]
    if hist[-1][0] != dn(px[-1][0]): hist.append([dn(px[-1][0]), round(px[-1][1], 2)])
except Exception as e:
    print('price history failed', e)

c = td['bar']['c']; ma = td['ma']; cmr = td.get('cm_radar') or {}
sm_f = P('pipeline', 'state_min.json')
sm = json.load(open(sm_f)) if os.path.exists(sm_f) else {'series': [], '_conventions': {'position_framework_p19_state': {'ladder_filled': [], 'cancelled_price_levels': []}}}

# 市場階段 P23（只是標籤，不連動出場規則）。熊市 → 熊牛轉換期 → 牛市；牛市單向鎖定，狀態存在 state_min.json。
#   轉換期：燈號一（投降出現過）✓ 且收盤在上升的 200 日均線之上（上升＝高於 30 天前）
#   牛市：燈號一 ✓ 且收盤連 30 日在上升的 200 日均線之上（2026-10-09 使用者裁示：交易所供給 90 日 <0 由必要條件降為佐證燈號，見 stage_evidence）
#   退回熊市：轉換期中連 5 日收在 200 日均線之下；牛市鎖定後需連 30 日在下降的 200 日均線之下（之後燈號一需重新出現）
#   燈號一＝收盤創歷史新高之後，30 天淨已實現損益 ÷ 市值跌破之前 4 年第 3 百分位（投降線，2026-12-19 起自動判定，見 collect.py stage cap）
def stage_p23(prev, ms):
    cur, cap = prev['stage'], prev.get('capitulation_seen', False)
    if not ms or ms.get('above_rising_run') is None: return dict(prev, stale=True)
    ar, br, bfr = ms['above_rising_run'], ms['below_run'], ms['below_falling_run']
    new = cur
    if cur == '牛市':
        if bfr >= 30: new, cap = '熊市', False
    else:
        if cur == '轉換期' and br >= 5: new = '熊市'
        elif cur == '熊市' and cap and ar > 0: new = '轉換期'
        if new == '轉換期' and cap and ar >= 30: new = '牛市'
    # 2026-12-19 燈號一重新出現：收盤創歷史新高之後出現過投降線（collect.py 的 cap_date）。沒有這段時翻熊之後 cap 永遠是 False
    if new != '牛市' and ms.get('cap_date'): cap = True
    return {'stage': new, 'since': td['bar_date'] if new != cur else prev['since'], 'capitulation_seen': cap, 'cap_date': ms.get('cap_date') if cap else None}
ms = td.get('market_stage') or {}
sm['market_stage_p23'] = st23 = stage_p23(sm.get('market_stage_p23') or {'stage': '轉換期', 'since': '2026-09-10', 'capitulation_seen': True}, ms)
stage = dict({k: v for k, v in ms.items() if k != 'note'}, **st23, evidence=td.get('stage_evidence'), viz=td.get('stage_viz'),
             bull_need=dict(run=30), bear_back=dict(transition_below_run=5, bull_below_falling_run=30))
ladder = model['exit_framework']['ladder']
nxt = next((x for x in ladder if x > c), None)
onchain = {k: {kk: v.get(kk) for kk in ('date', 'value', 'pct_4y', 'ma7', 'chg30_pct', 'source') if kk != 'source' or v.get('source')} for k, v in (td.get('onchain') or {}).items() if isinstance(v, dict)}   # 2026-11-05：帶上 source（Bitview／CheckOnChain），頁面的資料狀態與驗證列才標得對

out = {
  'meta': {'bar_date': td['bar_date'], 'generated_utc': td.get('generated_utc'), 'errors': td.get('errors', []), 'bd_rotation': td.get('bd_rotation'),
           'bitview_fill': dict(cm=(td.get('cm_radar') or {}).get('bitview_fill') or [], **{m_: v_.get('bitview_fill') or [] for m_, v_ in (td.get('top_radar') or {}).items()}),   # 2026-12-04：鏈上最新幾天用 Bitview 接上的日子（來源標籤用）
           'sources': ['Kraken', 'Deribit', 'CoinMetrics Community', 'bitcoin-data.com', 'CheckOnChain（STH-SOPR）', 'mempool.space', 'FRED', 'CoinMarketCap（ETF）', 'Tidemark', 'DefiLlama（穩定幣）', 'Coinbase／Binance（溢價）', 'OKX／Hyperliquid（資金費率）', 'Coinalyze（多家交易所未平倉量與清算量：清算熱力圖、每日多空清算量）', 'alternative.me（恐懼貪婪）', '13 個交易所掛單簿']},
  'price': {'bar': td['bar'], 'ma': ma, 'atr': td.get('atr'), 'vol': td.get('vol'), 'mayer': td.get('mayer'), 'q365': td.get('q365'), 'pi_cycle': td.get('pi_cycle'),
            'range20_pos_pct': td.get('range20_pos_pct'), 'swing': td.get('swing'), 'volprofile': td.get('volprofile_v2'), 'rows20': td.get('chart_rows_20d'), 'history': hist,
            'monthly': td.get('monthly'), 'mrsi': td.get('mrsi'), 'wkst': td.get('wkst'), 'wma': td.get('wma'), 'yrs': td.get('yrs'), 'ma50': td.get('ma50')},   # 2026-11-08 月度報酬熱力表；2026-12-11 月線 RSI
  'deriv': {'dvol': td.get('dvol'), 'dvol_spk': td.get('dvol_spk'), 'deriv': td.get('deriv'), 'rr25': td.get('rr25'), 'pcr': td.get('pcr'), 'samesource': td.get('samesource'), 'funding_multi': td.get('funding_multi'), 'liq_heat': td.get('liq_heat'), 'liq_vol': td.get('liq_vol'), 'fund_hist': td.get('fund_hist'), 'taker': td.get('taker'), 'oi_hist': td.get('oi_hist'), 'oi_eth': td.get('oi_eth'), 'bfx_margin': td.get('bfx_margin'), 'ls_acct': td.get('ls_acct'), 'hl_whales': td.get('hl_whales'), 'gex': td.get('gex'), 'prem': td.get('prem'), 'svd': td.get('svd'), 'ivterm': td.get('ivterm'),
            'options': {'total_oi': (td.get('options') or {}).get('total_oi'), 'grid': (td.get('options') or {}).get('grid'), 'expiries': [{k: e.get(k) for k in ('expiry', 'dte', 'oi', 'share', 'pc', 'maxpain', 'top_calls', 'top_puts')} for e in (td.get('options') or {}).get('expiries', [])]},
            'viz': {k: (td.get('ex_viz') or {}).get(k) for k in ('vol', 'basis', 'options')}},
  'flows': {'etf': etf['rows'], 'etf20': etf.get('roll20'), 'etf_fvr': etf.get('fvr'), 'rates2y': td.get('rates2y'), 'tbill': td.get('tbill'), 'usdc': td.get('usdc'), 'treasury': td.get('treasury'), 'fed_mkt': td.get('fed_mkt'), 'cvd_size': td.get('cvd_size'), 'fred': td.get('fred'), 'btc_vs_stocks': td.get('btc_vs_stocks'), 'ndx_cap': td.get('ndx_cap'), 'ndx_dd': td.get('ndx_dd'), 'macro_cycle': td.get('macro_cycle'), 'dfii10': (td.get('extra') or {}).get('dfii10'), 'rc_liq': td.get('rc_liquidity'), 'jpy': td.get('jpy'), 'dvix': td.get('dvix'), 'crd': td.get('crd'), 'mnav': td.get('mnav'), 'gliq': td.get('gliq'), 'move': td.get('move'), 'fedx': td.get('fedx'), 'i19': td.get('i19'),
            'stables': td.get('stables'), 'cb_premium': td.get('cb_premium'), 'premium3': td.get('premium3'), 'fear_greed': td.get('fear_greed'), 'fng_hist': td.get('fng_hist'), 'wiki': td.get('wiki'), 'cot': td.get('cot'), 'exflow': td.get('exflow'), 'etfcost': td.get('etfcost'), 'kp': td.get('kp')},
  'onchain': {'metrics': onchain, 'npl': td.get('npl'), 'sth_pnl': td.get('sth_pnl'), 'top_radar': td.get('top_radar'), 'viz': td.get('onchain_viz'), 'lth_color': td.get('lth_color'), 'sec': td.get('sec'), 'rpl': td.get('rpl'), 'rpl365': td.get('rpl365'), 'ad': td.get('ad'), 'lthloss': td.get('lthloss'), 'lthrl': td.get('lthrl'), 'lsr': td.get('lsr'), 'sthd': td.get('sthd'), 'sthsig': td.get('sthsig'), 'sth_bands': td.get('sth_bands'), 'capflow': td.get('capflow'), 'cost_ratio': td.get('lth_sth_cost_ratio'), 'mining': td.get('mining'), 'whales': td.get('whales'), 'hash_ribbons': td.get('hash_ribbons'), 'quant': td.get('quant'), 'sthl': td.get('sthl'), 'rup': td.get('rup'), 'rupl': td.get('rupl'), 'rloss': td.get('rloss'), 'lsrchg': td.get('lsrchg'), 'dd': td.get('dd'), 'avgd': td.get('avgd'), 'sthosc': td.get('sthosc'), 'grad': td.get('grad'), 'mom': td.get('mom'), 'pullback': td.get('pullback'), 'ssr': td.get('ssr'), 'hnupl': td.get('hnupl'), 'mvzm': td.get('mvzm'), 'rrisk': td.get('rrisk'), 'aviv': td.get('aviv'), 'agepl': td.get('agepl'), 'dorm': td.get('dorm'), 'sthconf': td.get('sthconf'), 'dmd': td.get('dmd'), 'npl365': td.get('npl365'), 'capeff': td.get('capeff'),
              'exchange': {k: cmr.get(k) for k in ('exchange_supply_btc', 'exchange_supply_share_pct', 'exchange_supply_chg7_pct', 'exchange_supply_chg30_pct', 'exchange_supply_chg90_pct', 'exchange_supply_date', 'exchange_supply_reported_btc', 'exchange_supply_flow_from', 'exchange_moves', 'exchange_moves_bv', 'exchange_supply_chg7_raw_pct', 'exchange_supply_chg30_raw_pct')}},
  'chips': {'flow': {k: v for k, v in (td.get('murphy_flow') or {}).items() if k != 'urpd'}, 'urpd': {k: v for k, v in ((td.get('murphy_flow') or {}).get('urpd') or {}).items() if k != 'band'}, 'viz': td.get('murphy_viz'), 'cohort': td.get('cohort')},
  'orderbook': {k: v for k, v in (td.get('orderbook_viz') or {}).items() if k != 'near'} or None,   # 2026-10-12 掛單簿併入衍生品版（保留全景柱狀圖；不再用的 ±1% 近端分格不輸出）
  'cycle': {'cm': {k: cmr.get(k) for k in ('date', 'mvrv', 'realized_price', 'prior_cycle_peak', 'mvrv_vs_prior', 'k075_price', 'k080_price', 'mvrv_vs_365d_max', 'price_ath_close', 'divergence', 'p20_run_ge075', 'p20_run_ge080')},
            'p20': (td.get('ex_viz') or {}).get('p20'), 'p6': (td.get('ex_viz') or {}).get('p6'), 'p6_date': (td.get('ex_viz') or {}).get('p6_date'),
            'powerlaw': dict(td.get('powerlaw') or {}, rows=((td.get('ex_viz') or {}).get('powerlaw') or {}).get('rows')),
            'tidemark': td.get('tidemark'), 'stage': stage, 'regime': td.get('regime'), 'dawn': td.get('dawn'), 'levels': td.get('levels'), 'age_cost': td.get('age_cost'), 'cycle_cmp': td.get('cycle_cmp'), 'mvrv_halv': td.get('mvrv_halv'), 'mvrvb': td.get('mvrvb'), 'model': model['paths'], 'halvings': model['halvings'],
            'next_halving_est': model['next_halving_est'], 'tops': model['cycle_tops'], 'bottoms': model['cycle_bottoms'],
            'low': __import__('cycle_low').info(model, td['bar_date'])},   # 2026-12-03 這一輪到目前的最低收盤（開放的低點，見 pipeline/cycle_low.py）
  'exit': {'framework': model['exit_framework'], 'status': {
            'close': c, 'sma200': ma.get('sma200'), 'below_sma200_run': (td.get('p19') or {}).get('below_sma200_run'), 'z7': ((td.get('onchain') or {}).get('mvrv-zscore') or {}).get('ma7'),   # 2026-12-25 避險線的補回條件（MVRV Z 7 日平均 < 0.5）
            'next_step': nxt, 'next_step_dist_pct': round((nxt / c - 1) * 100, 1) if nxt else None, 'steps_hit': [x for x in ladder if x <= c],
            'p20_ratio': cmr.get('mvrv_vs_prior'), 'k075_price': cmr.get('k075_price'), 'k080_price': cmr.get('k080_price'),
            'p20_run_075': cmr.get('p20_run_ge075'), 'p20_run_080': cmr.get('p20_run_ge080'),
            'p6': (td.get('ex_viz') or {}).get('p6')}},
}
snap = {'date': td['bar_date'], 'close': c, 'chg_pct': td['bar'].get('chg_pct'), 'p20': cmr.get('mvrv_vs_prior'), 'pl_ratio': (td.get('powerlaw') or {}).get('ratio'),
        'dvol': (td.get('dvol') or {}).get('value'), 'tm_top': ((td.get('tidemark') or {}).get('top') or {}).get('signal'), 'tm_bottom': ((td.get('tidemark') or {}).get('bottom') or {}).get('signal'),
        'conc5': ((td.get('murphy_flow') or {}).get('conc5') or {}).get('pct'), 'conc5_urpd': ((td.get('murphy_flow') or {}).get('conc5') or {}).get('urpd_date'),
        'usdt_prem': (((td.get('premium3') or {}).get('usdt')) or {}).get('pct')}   # 2026-11-03 OKX 場外 USDT 溢價只有快照，靠這裡每日累積
idx_f = P('data', 'history', 'index.json')
idx = json.load(open(idx_f)) if os.path.exists(idx_f) else []
idx = [x for x in idx if x['date'] != snap['date']] + [snap]
idx = sorted(idx, key=lambda x: x['date'])[-800:]
json.dump(idx, open(idx_f, 'w'), ensure_ascii=False, indent=0)
# 2026-10-15：籌碼集中度（現價 ±5%）每日走勢 [天數, 收盤, 佔流通 %]，只作讀值
out['chips']['conc_hist'] = [[dn(x['date']), x['close'], x['conc5']] for x in idx if x.get('conc5') is not None]
out['chips']['urpd_chg'] = td.get('urpd_chg')   # 2026-11-12 籌碼搬家（urpd_chg.py）
out['chips']['urpd_terr'] = td.get('urpd_terr')   # 2026-11-16 籌碼地形（urpd_terr.py）
if td.get('conc_long'): out['chips']['conc_hist'] = [[dn(r[0]), r[1], r[2]] for r in td['conc_long']]
if td.get('conc_stats'): out['chips']['conc_stats'] = td['conc_stats']
# 2026-11-16 Bitview 四項（bv_more.py）：損失地板、賺賠分布、老幣移動。今天沒抓到就沿用上一份 latest.json 的（最多晚 4 天，圖上的日期照實寫）
out['onchain']['bvx'] = td.get('bvx')
if not out['onchain']['bvx']:
    try:
        _ob = (json.load(open(P('data', 'latest.json'))).get('onchain') or {}).get('bvx')
        if _ob and (dt.date.fromisoformat(td['bar_date']) - dt.date.fromisoformat(_ob['date'])).days <= 4: out['onchain']['bvx'] = dict(_ob, stale=True)
    except Exception as e: print('bvx fallback failed', e)
# 2026-11-17 生產成本（pcost.py）：今天沒抓到就沿用上一份的（最多晚 4 天）
out['onchain']['pcost'] = td.get('pcost')
out['onchain']['blist'] = td.get('blist')   # 2026-12-14 btm_list.py：底部清單
out['onchain']['bvi'] = td.get('bvi')   # 2026-12-13 bv_ideas.py：hashprice 歷史、鏈上用量、未實現虧損美元、量子曝險拆分
if not out['onchain']['pcost']:
    try:
        _op = (json.load(open(P('data', 'latest.json'))).get('onchain') or {}).get('pcost')
        if _op and (dt.date.fromisoformat(td['bar_date']) - dt.date.fromisoformat(_op['date'])).days <= 4: out['onchain']['pcost'] = dict(_op, stale=True)
    except Exception as e: print('pcost fallback failed', e)
# 2026-12-07 參考圖第一批：今天沒抓到就沿用上一份的（最多晚 4 天，圖上的日期照實寫）
try: _ol = json.load(open(P('data', 'latest.json')))
except Exception: _ol = {}
for _sec, _k in (('onchain', 'qexp'), ('onchain', 'spl'), ('deriv', 'svol'), ('deriv', 'vol_etf'), ('deriv', 'oiq'), ('deriv', 'basis3m'), ('onchain', 'bvv')):
    out[_sec][_k] = td.get(_k)
    _o = (_ol.get(_sec) or {}).get(_k)
    if not out[_sec][_k] and _o and (dt.date.fromisoformat(td['bar_date']) - dt.date.fromisoformat(_o['date'])).days <= 4: out[_sec][_k] = dict(_o, stale=True)
for _k, _n in (('strc', 7), ('loan', 5), ('ibsi', 35)):   # 2026-12-25 new_1225.py；沿用上一份的天數照各自的更新頻率（ibsi 每月兩次、晚約 8 個工作天公布）
    out['flows'][_k] = td.get(_k); _o = (_ol.get('flows') or {}).get(_k)
    if not out['flows'][_k] and _o and (dt.date.fromisoformat(td['bar_date']) - dt.date.fromisoformat(_o['date'])).days <= _n: out['flows'][_k] = dict(_o, stale=True)
out['flows']['i31'] = dict(td.get('i31') or {})   # 2026-12-31 ideas_1231.py：今天沒抓到的那幾項各自沿用上一份的（最多晚 4 天；一週一次的 fedten、worst 放寬到 12、11 天，圖上的日期照實寫）
for _k, _o in ((_ol.get('flows') or {}).get('i31') or {}).items():
    if _o and not out['flows']['i31'].get(_k) and (dt.date.fromisoformat(td['bar_date']) - dt.date.fromisoformat(_o['date'])).days <= {'fedten': 12, 'worst': 11}.get(_k, 4): out['flows']['i31'][_k] = dict(_o, stale=True)
out['flows']['i01'] = dict(td.get('i01') or {})   # 2027-01-01 ideas_0101.py：成交量和失衡率講的是當天，只沿用 2 天；100 個月均線一個月才變一次
for _k, _o in ((_ol.get('flows') or {}).get('i01') or {}).items():
    if _o and not out['flows']['i01'].get(_k) and (dt.date.fromisoformat(td['bar_date']) - dt.date.fromisoformat(_o['date'])).days <= {'ma100': 31}.get(_k, 2): out['flows']['i01'][_k] = dict(_o, stale=True)
out['flows']['i02'] = dict(td.get('i02') or {})   # 2027-01-02 ideas_0102.py：沿用上一份最多 4 天
for _k, _o in ((_ol.get('flows') or {}).get('i02') or {}).items():
    if _o and not out['flows']['i02'].get(_k) and (dt.date.fromisoformat(td['bar_date']) - dt.date.fromisoformat(_o['date'])).days <= (6 if _k == 'efund' else 4): out['flows']['i02'][_k] = dict(_o, stale=True)   # ETF 遇連假本來就晚幾天
out['onchain']['moves'] = td.get('moves')   # 2026-12-18 疑似搬錢包日（move_days.py）：rloss、lthrl、agepl 的讀數和每日寫稿用
if td.get('stress'): out['chips']['stress'] = td['stress']   # 2026-11-07 賣壓累積與動能品質（本站自製，取代 11/05 的短期壓力分數）
if out['flows'].get('premium3') is not None: out['flows']['premium3']['usdt_hist'] = [[dn(x['date']), x['usdt_prem']] for x in idx if x.get('usdt_prem') is not None]
# 2026-11-08 清算熱力圖的長期範圍（約 200 KB）另存 data/liq_long.json，網頁點「2 年」才載入；這次沒取到就沿用舊檔。latest.json 只記它的時間（網頁用來避開瀏覽器快取）
try:
    _ll = P('data', 'liq_long.json')
    if td.get('liq_long'): json.dump(td['liq_long'], open(_ll, 'w'), separators=(',', ':'))
    if os.path.exists(_ll) and out['deriv'].get('liq_heat'):
        _lj = json.load(open(_ll)); out['deriv']['liq_heat']['long'] = {'asof': _lj['asof'], 'days': _lj['days']}
except Exception as e: print('liq_long failed', e)
# 2026-10-23 使用者要求：異動偵測（pipeline/signals.py）。和上一期比狀態翻轉（只存一小份上一期快照 signals.base，不存整份）；
#   notes.json 此時還是上一期，用來檢查它寫下的追蹤條件。同一天重建時沿用第一次建置的上一期快照
try:
    import signals
    _lf = P('data', 'latest.json'); _nf = P('data', 'notes.json')
    _old = json.load(open(_lf)) if os.path.exists(_lf) else None
    _base = ((_old.get('signals') or {}).get('base') if _old['meta']['bar_date'] == td['bar_date'] else signals.snapshot(_old)) if _old else None
    out['signals'] = signals.build(out, _base, json.load(open(_nf)) if os.path.exists(_nf) else None)
except Exception as e:
    print('signals failed', e); out['meta']['errors'] = out['meta']['errors'] + [f'signals {e}']
# 2026-11-06 使用者要求（「不然有一段時間就會出現數字和判讀對不上的情況」）：整期一起換。新的一天的資料寫進來之前，
#   把上一份存成 latest.prev.json；網站發現判讀還是上一期時，先顯示上一份數字配上一期判讀，判讀寫好再整期換新（2026-11-18 起在 pipeline/next/build.py 的 HELD；舊版 app.js 已刪）。
#   同一天重建不覆蓋（prev 一直是前一天那份）
try:
    _lf = P('data', 'latest.json')
    if os.path.exists(_lf) and json.load(open(_lf))['meta']['bar_date'] != td['bar_date']:
        import shutil; shutil.copyfile(_lf, P('data', 'latest.prev.json'))
except Exception as e:
    print('latest.prev failed', e)
json.dump(out, open(P('data', 'latest.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('built data/latest.json', td['bar_date'], os.path.getsize(P('data', 'latest.json')), 'bytes')

# 給下一次 collect.py 用的最小前一日狀態（URPD 週變化、ATR 回測）；只含市場資料
row = {'bar_date': td['bar_date'], 'c': c, 'atr14': (td.get('atr') or {}).get('atr14'), 'atr7': (td.get('atr') or {}).get('atr7'),
       'murphy_flow': {'urpd': {k: ((td.get('murphy_flow') or {}).get('urpd') or {}).get(k) for k in ('date', 'band')}}}
sm['series'] = [r for r in sm['series'] if r.get('bar_date') != row['bar_date']] + [row]
sm['series'] = sorted(sm['series'], key=lambda r: r['bar_date'])[-21:]
json.dump(sm, open(sm_f, 'w'), ensure_ascii=False, separators=(',', ':'))

# 2026-10-12：往期封存與判讀回顧（data/archive/）。此時 notes.json 還是前一期，存檔後重建索引
try:
    import archive
    print('archive', archive.update(), 'editions')
except Exception as e:
    print('archive failed', e)
