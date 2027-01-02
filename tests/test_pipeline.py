# -*- coding: utf-8 -*-
"""資料流程的驗收測試（2026-12-12 Codex 檢視「建議加進每次發布的驗收」，使用者「接著做」）。
不連網、不讀正式資料（只有第 15 節拿工作目錄裡的資料算一次，檔案不在就跳過），只測容易改壞、改壞了頁面看不出來的邏輯：
看法翻轉的「昨天」、記帳認得的立場寫法、平盤算法、昨天價位的四種狀態、ETF 20 日合計的拆解、待核對搬移的窗口、日報用語檢查。
用法：python3 tests/test_pipeline.py（Site checks 會跑）。"""
import json, os, sys

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path[:0] = [os.path.join(R, 'pipeline'), os.path.join(R, 'pipeline', 'next')]
FAIL = []


def eq(name, got, want):
    if got != want: FAIL.append('%s：得到 %r，應該是 %r' % (name, got, want))


# ── 1. 看法翻轉的「昨天」（flipstate.update；Codex 01：12/11 被拿去和 12/08 比）──
import flipstate
A, B, C = {'x': 'up', 'y': 'down'}, {'x': 'neu', 'y': 'down'}, {'x': 'down', 'y': 'down'}
s = flipstate.update({}, '2026-12-09', A)
eq('第一天沒有前一天', s['prev_date'], None)
s = flipstate.update(s, '2026-12-10', B)
eq('隔天：前一天是 12/09', (s['prev_date'], s['prev']), ('2026-12-09', A))
s2 = flipstate.update(s, '2026-12-10', C)
eq('同一天重跑：前一天不動', (s2['prev_date'], s2['prev']), ('2026-12-09', A))
eq('同一天重跑：今天被覆蓋', s2['hist']['2026-12-10'], C)
s3 = flipstate.update(s, '2026-12-12', C)
eq('漏了 12/11：前一天是 12/10（頁面寫「和 12/10 比」）', s3['prev_date'], '2026-12-10')
old = dict(date='2026-12-08', today=A, prev_date='2026-12-05', prev=B)
s4 = flipstate.update(old, '2026-12-11', C)
eq('舊格式（沒有 hist）讀得進來', (s4['prev_date'], sorted(s4['hist'])), ('2026-12-08', ['2026-12-05', '2026-12-08', '2026-12-11']))
s5 = {}
for i in range(20): s5 = flipstate.update(s5, '2026-11-%02d' % (i + 1), A)
eq('只留最近 14 天', (len(s5['hist']), min(s5['hist'])), (14, '2026-11-07'))
s6 = flipstate.update(s, '2026-12-08', C)
eq('重建較早的一天：前一天不能是之後的日子', s6['prev_date'], None)

# ── 2. 記帳認得的立場寫法（calls_log.sides；Codex：12/09「短線轉中性」被記成空白）──
import calls_log
for t, want in (('短空長空', ('down', 'down')), ('短多長空', ('up', 'down')), ('短線轉中性，長線仍偏空', ('neu', 'down')),
                ('短線仍偏空、長線偏多', ('down', 'up')), ('短線中性', ('neu', None)), ('', (None, None))):
    eq('立場「%s」' % t, calls_log.sides(t)[::2], want)
eq('立場寫在標籤裡', calls_log.sides('', '短線轉為偏多')[::2], ('up', None))
# 2026-12-26 加中線：標籤固定寫「短線X・中線Y・長線Z」；舊寫法中線是空的，記帳那一行不多欄位、key 不變
eq('三個期限都認得', (calls_log.sides('短中性・中空・長多', '短線中性・中線偏空・長線偏多'), calls_log.sides('短空長多', '短線偏空・長線在底部區')), (('neu', 'down', 'up'), ('down', None, 'up')))
_cr = lambda s_: calls_log.row(dict(date='2026-12-26', stance=dict(label='', short=''), summary=s_, watch=[]), 50000)
_r3 = _cr('短線中性：甲。中線偏空：乙。長線偏多：丙。轉折點：丁。'); _r2 = _cr('短線中性：甲。長線偏多：丙。轉折點：丁。')
eq('摘要的中線那句記得下來', (_r3['st'], _r3['mt'], _r3['lt'], _r3['st_why'], _r3['mt_why'], _r3['lt_why']), ('neu', 'down', 'up', '甲。', '乙。', '丙。'))
eq('沒寫中線的舊版：不多欄位', ('mt' in _r2, 'mt_why' in _r2, _r2['st_why']), (False, False, '甲。'))

# ── 3. 平盤不算對錯、中性不算對錯（calls_score.group）──
import calls_score
C7 = {'2026-12-01': 100.0, '2026-12-08': 100.0, '2026-12-02': 100.0, '2026-12-09': 95.0, '2026-12-03': 100.0, '2026-12-10': 105.0}
rows = [dict(date='2026-12-01', c='down'), dict(date='2026-12-02', c='down'), dict(date='2026-12-03', c='neu')]
g = calls_score.group(C7, rows, lambda r: r['c'], 7, 't')
eq('平盤和中性都不算：只剩一筆、而且對', (g['n'], g['hits']), (1, 1))

# ── 4. 昨天盯的價位（today_data.wstate；Codex：46,000 盤中跌破又收回）──
import today_data
for args, want in ((('up', 47557, 47424, 45624, 46933), 'none'), (('down', 46000, 47424, 45624, 46933), 'touch_dn'),
                   (('down', 42866, 47424, 45624, 46933), 'none'), (('down', 46000, 47000, 45000, 45900), 'close_dn'),
                   (('up', 47000, 47500, 46000, 47200), 'close_up'), (('up', 47000, 47500, 46000, 46800), 'touch_up'),
                   (('up', 47000, 47500, 46000, 47000), 'close_up')):
    eq('價位 %s' % (args,), today_data.wstate(*args), want)

# ── 5. ETF 20 日合計的拆解（etf.roll20 chg：變化＝新納入 − 移出）──
import datetime as dt, etf
d0 = dt.date(2026, 1, 1); tb = {}; v = [((i * 37) % 23 - 11) * 10.0 for i in range(60)]
for i, x in enumerate(v): tb[(d0 + dt.timedelta(i)).isoformat()] = x
r = etf.roll20(tb)
ok = all(abs(c[1] - (c[2] - c[3])) < 0.2 for c in r['chg']) and abs(sum(v[-20:]) - sum(v[-21:-1]) - r['chg'][-1][1]) < 0.2
eq('合計的變化＝新納入 − 移出，而且等於兩天合計的差', ok, True)
eq('移出的是 20 個交易日前那一天', r['chg'][-1][3], v[-21])

# ── 6. 待核對搬移的窗口（exch_moves.pending；Upbit 12/10，30 天）──
import exch_moves
eq('Upbit 當天', [p['id'] for p in exch_moves.pending('2026-12-10', 'exch')], ['upbit-2026-12'])
eq('Upbit 第 29 天還在', len(exch_moves.pending('2027-01-08', 'exch')), 1)
eq('Upbit 第 30 天結束', len(exch_moves.pending('2027-01-09', 'exch')), 0)
eq('搬移之前不算', len(exch_moves.pending('2026-12-09', 'exch')), 0)
eq('不受影響的卡', len(exch_moves.pending('2026-12-11', 'fh')), 0)

# ── 7. 日報用語（notes_lint.lint_plain；Codex 04：「短線三頁」）──
import notes_lint
bad, _ = notes_lint.lint_plain(dict(headline='短線偏空', summary='短線三頁 85 張有 35 張偏空。'), {})
eq('擋「短線三頁」', any('短線' in b and '頁' in b for b in bad), True)
bad, _ = notes_lint.lint_plain(dict(headline='短線偏空', summary='賣壓、買盤、槓桿三頁 86 張有 35 張偏空。'), {})
eq('「賣壓、買盤、槓桿三頁」可以', any('短線' in b and '頁' in b for b in bad), False)

# ── 8. 回測統計帶最差的一次（oc_extra._stat；Codex：回測要有次數、最差、一般日基準）──
import oc_extra
eq('回測統計有最差', oc_extra._stat([3.0, -5.5, None, 8.0]), dict(n=3, up=2, med=3.0, worst=-5.5))
eq('沒有樣本', oc_extra._stat([None]), dict(n=0, up=0, med=None))

# ── 9. 已實現市值大幅流出的段落（rc_bleed；2026-12-22）──
import rc_bleed
_D = [(dt.date(2020, 1, 1) + dt.timedelta(i)).isoformat() for i in range(8)]
_E = rc_bleed.episodes(_D, [100, 90, 80, 100, 120, 130, 110, 105], [1, -1, -5, -2, 0.5, 1, -1, -4.5], -4)
eq('兩段：一段翻正、一段進行中', [bool(e.get('open')) for e in _E], [False, True])
eq('翻正時離底多遠、晚幾天', (_E[0]['up'], _E[0]['late'], _E[0]['turn']), (50.0, 2, '2020-01-05'))
eq('沒縮到門檻不算', rc_bleed.episodes(_D, [100] * 8, [1, -1, -2, 1, 1, 1, 1, 1], -4), [])
eq('30 天內沒有搬錢包日就不出扣除後的數字', rc_bleed.adj([(dt.date(2020, 1, 1) + dt.timedelta(i)).isoformat() for i in range(40)], [100.0] * 40, []), None)

# ── 10. etf.py 寫進 flows 的欄位，build.py 也要帶（2026-12-22：build.py 後跑，漏帶 etf_fvr，「佔成交」檢視在正式網站上一直沒出現）──
_R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pipeline')
_keys = __import__('re').findall(r"lat\['flows'\]\['(\w+)'\]", open(os.path.join(_R, 'etf.py'), encoding='utf-8').read()); _bs = open(os.path.join(_R, 'build.py'), encoding='utf-8').read()
eq('etf.py 的欄位 build.py 都有帶', [k for k in _keys if "'%s':" % k not in _bs], [])

# ── 11. 合併（layout.merge，2026-12-22）：主卡的看法管整張、舊代號對得到檢視、主卡的標記不漏到併進來的檢視 ──
import layout
_v = lambda z: dict(view=1, tone='down', vz=z)
_ch = [dict(id='buy', groups=[dict(zh='g', charts=[
    dict(k='lthnet', zh='A', f='pct', rows=[[1, 2]], ser=[1], marks=[9], say=dict(items=[_v('主')], sz='主句')),
    dict(k='lsrchg', zh='B', f='pct1', rows=[[1, 3]], ser=[2], say=dict(items=[_v('副'), dict(vz='讀數')], sz='副句')),
    dict(k='sthd', zh='C', rows=[[1, 4]], ser=[3], modes=[dict(mz='x'), dict(mz='y', rows=[[1, 5]])], say=dict(copy=1, items=[_v('主')], sz='主句'))])])]
_mk = layout.merge(_ch)['map']; _c = _ch[0]['groups'][0]['charts']
eq('併完剩一張', [c['k'] for c in _c], ['lthnet'])
eq('舊代號對到檢視', _mk, {'lsrchg': ['lthnet', 1], 'sthd': ['lthnet', 2]})
eq('一張卡只有主卡的看法', [q['vz'] for q in _c[0]['modes'][1]['say']['items']], ['主', '讀數'])
eq('主卡的標記不漏過去', _c[0]['modes'][1]['marks'], None)
eq('照抄讀數的檢視用主卡的', 'say' in _c[0]['modes'][2], False)
eq('原本有檢視的一個一個搬', [(m['mz'], m.get('rows')) for m in _c[0]['modes'][2:]], [('短期持有者 90 天', [[1, 4]]), ('短期持有者 90 天', [[1, 5]])])
_ch = [dict(id='cycle', groups=[dict(zh='g', charts=[dict(k='p6', zh='A', hz='h', hs=1, list=dict(rows=[1]), say=dict(items=[], sz='s')), dict(k='p6v', zh='B', modes=[dict(mz='Z', rows=[[1, 2]], ser=[1])])])])]
layout.merge(_ch); _c = _ch[0]['groups'][0]['charts'][0]
eq('清單搬進第一個檢視', ('list' in _c, 'list' in _c['modes'][0], [m['mz'] for m in _c['modes']]), (False, True, ['現在排第幾', 'Z']))

# ── 12. 強度（lean_str，2026-12-22 調嚴）：強烈＝近 4 年和全部歷史都最極端 1%、至少 4 年資料 ──
import lean_str
eq('兩個都最極端', lean_str._lvl(0.5, 0.8, 10), 3)
eq('歷史上更低過', lean_str._lvl(0.5, 1.5, 10), 2)
eq('資料只有三年', lean_str._lvl(0.5, 0.5, 3), 2)
eq('兩邊方向相反不算', lean_str._lvl(0.5, 99.5, 10), 2)
eq('近 4 年最極端 5%', [lean_str._lvl(p, p, 10) for p in (4.9, 5.1, 95.1)], [2, 1, 2])
eq('讀數本身是百分位', [lean_str._lvl(p) for p in (99.5, 96, 60)], [3, 2, 1])

# ── 13. 急跌後的區間（crash_range，2026-12-23）──
import crash_range
_P = [100.0] * 8 + [70.0] + [75.0] * 15 + [80.0] + [90.0] * 5 + [65.0] + [66.0] * 100   # 第 8 天急跌見低、第 25 天向上突破、第 30 天又跌破區間底
_D = [(dt.date(2020, 1, 1) + dt.timedelta(i)).isoformat() for i in range(len(_P))]
_I = crash_range.lows(_D, _P); _a = crash_range.after(_P, 8)
eq('急跌的低點', _I[0], 8)
eq('區間、突破日、又跌破', (_a['lo'], _a['hi'], _a['b'], _a['up'], _a['fail'], _a['newlow'], _a['full']), (70.0, 80.0, 17, True, True, True, True))
eq('只跌 15% 不算急跌', crash_range.lows(_D, [100.0] * 8 + [85.0] * (len(_P) - 8)), [])
_n = crash_range.build(dict(zip(_D[:20], _P[:20])))['now']
eq('還沒滿 16 天＝成形中', (_n['st'], _n['day'], _n['lo']), ('forming', 11, 70))
_n = crash_range.build(dict(zip(_D[:25], _P[:25])))['now']
eq('滿 16 天還沒突破', (_n['st'], _n['day'], _n['hi']), ('in', 16, 80))

# ── 14. 選擇權權利金差（opt_flow，2026-12-23）：大宗／組合單先互抵、只算價外 ──
import opt_flow
def _t(name, side, usd, **k): return dict(timestamp=k.pop('ts', 1782000000000), instrument_name=name, direction=side, price=usd / 45000, amount=1, index_price=45000, **k)
_c, _G = dict(days={}, net={}), {}
for _x in [_t('BTC-25DEC26-40000-P', 'buy', 100), _t('BTC-25DEC26-60000-P', 'buy', 9000), _t('BTC-25DEC26-60000-C', 'buy', 50), _t('BTC-25DEC26-40000-C', 'buy', 700),   # 單筆：價外才算
           _t('BTC-25DEC26-42000-P', 'buy', 300, block_trade_id='B1'), _t('BTC-25DEC26-38000-P', 'sell', 120, block_trade_id='B1'),   # 買賣權價差：淨付 180
           _t('BTC-25DEC26-38000-P', 'buy', 120, block_trade_id='B2'), _t('BTC-25DEC26-42000-P', 'sell', 300, block_trade_id='B2'),   # 了結：淨收，算 0
           _t('BTC-25DEC26-70000-C', 'buy', 40, combo_trade_id=7), _t('BTC-25DEC26-80000-C', 'sell', 10, combo_trade_id=7),
           _t('BTC-25DEC26-70000-C', 'buy', 999, block_trade_id='B3', ts=1782000009000)]: opt_flow._add(_c, _G, _x)
_k = opt_flow._fold(_c, _G, 1782000005000); _r = next(iter(_c['days'].values()))
eq('互抵後的價外買權、賣權', [round(v) for v in _r[5:]], [80, 280])
eq('沒互抵的總額不變', round(_r[1]), 9520)
eq('剛成交的大宗留到下一批', list(_k), ['B3'])
_c['days'][next(iter(_c['days']))] = [1, 2, 3, 4, 5]; opt_flow._add(_c, _G, _t('BTC-25DEC26-40000-P', 'buy', 100)); opt_flow._fold(_c, _G)
eq('舊格式的列不混進新欄位', len(next(iter(_c['days'].values()))), 5)
_q = {(dt.date(2026, 1, 1) + dt.timedelta(i)).isoformat(): [9e6, 9e8, 0, 0, 1, 3e6, 1e6] for i in range(40)}; _q['2025-12-31'] = [1, 1, 1, 1, 1]
_v = opt_flow.prem_viz(dict(days=_q), {d: 100 for d in _q}, '2026-02-09')
eq('只用新欄位', (_v['net'], _v['run'], _v['since'], _v['gross']['put'], _v['after']['pos']['med']), (2.0, 40, '2026-01-01', 900.0, 0.0))

# ── 15. 日報的看法張數（brief.py，2026-12-23）：用傳進去的那天資料當場算，不讀還停在上一期的網站檔；只算不寫 ──
_DD = os.path.join(R, 'data'); _LP, _PP = os.path.join(_DD, 'latest.json'), os.path.join(_DD, 'latest.prev.json')
if os.path.exists(_LP) and os.path.exists(_PP):
    import subprocess
    _snap = lambda: {f: os.stat(os.path.join(_DD, f)).st_mtime_ns for f in os.listdir(_DD)}
    for _nm, _f in (('當天', _LP), ('前一天', _PP)):
        _o = json.loads(subprocess.run([sys.executable, os.path.join(R, 'pipeline', 'brief.py'), _f], capture_output=True, text=True, check=True).stdout)['leans']
        if _nm == '當天': _s0 = _snap()   # 第一次可能先拉最新的 site-data，從第二次開始比
        eq('張數的資料日：' + _nm, (_o.get('source'), _o.get('date')), ('tally', json.load(open(_f, encoding='utf-8'))['meta']['bar_date']))
        eq('張數有分短中長線：' + _nm, sorted(_o.get('hz') or {}), ['l', 'm', 's'])
    eq('數張數不寫 data/', _snap(), _s0)

# ── 16. 現貨成交量加上 ETF（vol_etf，2026-12-24）──
import vol_etf
_A = vol_etf.A; _S = {_A('2017-08-01', i): 10.0 for i in range(3400)}   # 平常每天 10 顆
for _l, _v in (('2018-12-15', 30.0), ('2022-11-21', 20.0), ('2026-10-05', 15.0)):
    for i in range(7): _S[_A(_l, i)] = _v   # 低點後一週放量
_P = {d: 100.0 for d in _S}; _E = {d: 1000.0 for d in _S if dt.date.fromisoformat(d).weekday() < 5}   # ETF 平日 1,000 美元＝10 顆
_x = vol_etf.build(_S, _P, _E, _P, [['2015-01-14', 1], ['2018-12-15', 1], ['2022-11-21', 1], ['2026-10-05', 1]], '2026-11-06')
eq('2018 以前的低點不算', [q['low'][:4] for q in _x['lows']], ['2018', '2022', '2026'])
eq('低點前後最大的 7 日平均和倍數', [(q['ex']['v'], q['ex']['x']) for q in _x['lows']], [(30, 3.0), (20, 2.0), (15, 1.5)])
eq('上市前的 ETF（場外 GBTC）不算、上市後換成顆數', [q['all']['v'] for q in _x['lows']], [30, 20, 22])
eq('ETF 上市滿一週才有合計', [next(r[3] for r in _x['rows'] if r[0] >= vol_etf.dn(d)) is None for d in ('2024-01-14', '2024-01-22')], [True, False])
eq('平日還沒有 ETF 成交就算到前一個交易日；週末照算', [vol_etf._end(a, {b: 1}) for a, b in (('2026-12-22', '2026-12-21'), ('2026-12-20', '2026-12-18'))], ['2026-12-21', '2026-12-20'])

# ── 17. 兩週換過幾次方向、出場頁頂部和清單寫同一個狀態（2026-12-25 產品檢視）──
import copy, exit_data
_H = {'2026-12-%02d' % (i + 1): {'liq': v} for i, v in enumerate(['up', 'neu', 'up', 'up', 'down'])}
eq('換過幾次：5 天換 3 次', flipstate.flips(_H, 'liq', '2026-12-05'), 3)
eq('換過幾次：只算到那一天', flipstate.flips(_H, 'liq', '2026-12-03'), 2)
eq('換過幾次：沒有這張', flipstate.flips(_H, 'x', '2026-12-05'), 0)
_step = [125000, 135000]
_EX = dict(cycle=dict(cm=dict(mvrv=2.0)), exit=dict(
    framework=dict(ladder=_step, per_step_pct=12.5, time_stop='t', time_stop_en='t', unit='u', unit_en='u', name='出場框架', top3='a', top3_en='a', onchain=[], hedge=dict(pct=20, rule='r', rule_en='r')),
    status=dict(close=50000, sma200=60000, below_sma200_run=43, next_step=125000, next_step_dist_pct=150.0, steps_hit=[], p20_ratio=.36, k075_price=100000, k080_price=110000, p20_run_075=0, p20_run_080=0, p6=dict(a=3))))
def _ex(**k):
    L_ = copy.deepcopy(_EX); L_['cycle']['cm']['mvrv'] = k.pop('mvrv', 2.0); L_['exit']['status'].update(k); X_ = {}
    r_ = exit_data.build(L_, {}, {}, None, X_)[1]; return r_['sz'], X_['x_now']['list']['rows'][0]['nz']
_a = _ex(z7=1.2); eq('線下 43 天、補回條件沒成立：頂部寫已觸發', ('已觸發' in _a[0], '減 20%' in _a[1]), (True, True))
_a = _ex(z7=-.03); eq('補回條件成立：兩處都寫到', ('補回條件也成立' in _a[0], '補回條件也成立' in _a[1]), (True, True))
_a = _ex(mvrv=.99); eq('舊資料沒有 z7、MVRV 低於 1：一樣算成立', '補回條件也成立' in _a[0], True)
_a = _ex(sma200=48000, below_sma200_run=0, z7=1.2); eq('在線上方：沒有觸發', _a[0], '沒有任何一條規則觸發')
_a = _ex(p20_run_075=6, z7=1.2); eq('鏈上賣點連 5 天以上：頂部寫已觸發', '鏈上賣點已觸發' in _a[0], True)

# ── 18. 同一張卡的說明和看法不能打架（2026-12-25 產品檢視第二批）──
import leans, reads_sell, txtfix
def _so(v, low=.899): return dict(meta=dict(bar_date='2026-12-24'), chips=dict(viz=dict(sopr=dict(date='2026-12-24', value=v, below_run=49, dips=[dict(d='2026-10-30', sopr=.992, open=False), dict(d='2026-12-17', sopr=low, open=True)]))))
eq('SOPR 縮回一半以上：不寫加重', leans.sopr(_so(.981))[1], '還在賠錢賣，最重的一天過了')
eq('SOPR 還在最深附近：加重', leans.sopr(_so(.91))[1], '賠錢賣在加重')
def _pn(r, r7, drv): return reads_sell.pnlr(dict(onchain=dict(sth_pnl=dict(date='2026-12-24', ratio=r, profit=4e3, loss=27e3, d7=dict(date='2026-12-17', ratio=r7, profit=4e3, loss=50e3, profit_chg_pct=-4, loss_chg_pct=-46, drive=drv)))))[0]
eq('比值上升、虧損變動較大：認賠變少', '認賠變少' in _pn(.15, .08, 'loss'), True)
eq('比值下降、虧損變動較大：認賠變多', '認賠變多' in _pn(.08, .15, 'loss'), True)
eq('比值下降、獲利變動較大：獲利了結變少', '獲利了結變少' in _pn(.08, .15, 'profit'), True)
def _ss(ago): _f = dict(f30=dict(up=10, n=23, med=-3)); return dict(onchain=dict(sthsig=dict(above200=False, base=dict(up=dict(f30=dict(up=59)), dn=dict(f30=dict(up=53))), tp=dict(on=False, ago=63, last=dict(end='2026-10-22'), up=_f, dn=_f), cap=dict(on=False, ago=ago, last=dict(end='2026-12-18'), up=_f, dn=_f))))
eq('集中認賠結束 6 天：寫剛過，不寫正在', leans.sthsig(_ss(6))[1], '集中認賠剛過 6 天')
eq('超過 30 天沒有訊號：中性', leans.sthsig(_ss(45))[0], 'neu')
def _lr(bar, dp): return dict(meta=dict(bar_date=bar), onchain=dict(lthrl=dict(pct=98, disp=dict(pct=dp, raw7_m=7271, batch7_m=5806))))
eq('長期持有者認賠多半是大額搬移：不表態', leans.lthrl(_lr('2026-12-25', 94.3))[0], 'neu')
eq('扣掉之後也在最高 5%：照舊', leans.lthrl(_lr('2026-12-25', 97))[0], 'up')
eq('改規則那天之前照舊（當天日報的張數已經寫了）', leans.lthrl(_lr('2026-12-24', 94.3))[0], 'up')
import say_data
_c = dict(say=dict(copy=1), modes=[dict(rows=[[1, .964, .974]]), dict(rows=[[1, 1.11, .618]]), dict(rows=[[1, .962, .981]])]); say_data._soprf_say(_c)
eq('SOPR 三個視角：用 7 日平均、不是當天', _c['say']['sz'], '7 日平均：全網 0.964、長期持有者 1.110、短期持有者 0.962；全網、短期持有者在賠錢賣。')
eq('多餘的空格', txtfix.fix('少了 27 萬 顆，MVRV 約 20.1 萬顆 也算在裡面， MVRV 0.8'), '少了 27 萬顆，MVRV 約 20.1 萬顆也算在裡面，MVRV 0.8')

# ── 19. 量同一件事的圖：張數旁邊寫清楚，而且真的同步（2026-12-25 產品檢視第三批）──
import fam
_v = [('dawn', 'up', 'l'), ('rup', 'up', 'l'), ('pl', 'up', 'l'), ('tmh', 'up', 'l'), ('floors', 'neu', 'l'), ('tiercost', 'up', 'm'), ('treasury', 'down', 'l')]
eq('同一家 3 張、其他 1 張：理由 2 個', fam.note(_v), {'up': dict(n=4, same=3, left=2, ks=['dawn', 'pl', 'rup'])})
eq('不到 3 張就不提', (fam.note(_v[1:]), fam.text({})), ({}, ('', '')))
_cd = {}
for _p in ('cycle', 'lv'):
    _s = open(os.path.join(R, 'data', 'next-%s.js' % _p), encoding='utf-8').read()
    for _g in json.JSONDecoder().raw_decode(_s[_s.index('=[') + 1:])[0]:
        for _c in _g['charts']: _cd[_c['k']] = _c
_ck = fam.check(_cd)
eq('抓得到 8 張以上的數列', len(_ck) >= 8, True)
eq('同一家的四週變化真的同步（中位相關 ≥ 0.5）', {k: v for k, v in _ck.items() if v < .5}, {})

# ── 20. 2026-12-25 三張新卡（new_1225.py、cards1225.py）──
import new_1225 as n25, cards1225 as c25, re as _re2
_D = lambda i: (dt.date(2025, 1, 1) + dt.timedelta(days=i)).isoformat()
_pxc = {_D(i): 100000 - i * 50 for i in range(720)}
# 2026-12-26 借貸改讀 Morpho 的 Read API：00:00 UTC 的快照算前一天；最後一筆是抓的當下，隔天凌晨 3 點前才當最後一天用
_ts = lambda i: (dt.date.fromisoformat(_D(i)) - dt.date(1970, 1, 1)).days * 86400
_mp = lambda i, t: dict(timestamp=t, total_borrow_assets=str(int((31 if i == 700 else 25) * 1e12)), total_collateral_assets=str(int(50e6 / _pxc[_D(i)] * 1e8)))
_mk = lambda live: [_mp(i, _ts(i + 1)) for i in range(719)] + [_mp(719, _ts(720) + live)]
_hd = n25.loan_days([_mk(600)] * 2, _D(719))
eq('Morpho 快照算前一天、剛過午夜的那筆算最後一天', (min(_hd), max(_hd), len(_hd), _hd[_D(0)][0]), (_D(0), _D(719), 720, 50000000))
eq('白天抓到的那筆不當成前一天收盤', max(n25.loan_days([_mk(8 * 3600)] * 2, _D(719))), _D(718))
_lh = json.load(open(n25.LOAN_HIST, encoding='utf-8')); _ld = sorted(_lh)
eq('借貸存檔從 2025 年起、近 300 天沒有缺日', (_ld[0], [d for a, d in zip(_ld[-300:], _ld[-299:]) if (dt.date.fromisoformat(d) - dt.date.fromisoformat(a)).days != 1]), ('2025-01-01', []))
_l = n25.loan(_hd, _pxc, _D(719))
eq('借款成數、離強平、最近最緊的一天', (_l['v'], _l['buf'], _l['hi30']), (50.0, 42, [_D(700), 62.0, 28]))
_ms = [d for d in (_D(i) for i in range(400, 720)) if dt.date.fromisoformat(d).weekday() < 5]
_v = [dict(date=d, btcHoldings=1000 + 10 * sum(1 for q in _ms if q <= d and dt.date.fromisoformat(q).weekday() == 0)) for d in _ms]
_s = n25.strc(_v, {d: 90.0 if d > _D(650) else 99.5 for d in _ms}, _pxc, _ms[-1])
eq('STRC：每週買 10 顆，兩個價位分開算', (_s['weeks']['hi']['med'], _s['weeks']['hi']['none'], _s['v5'], _s['buy28']), (10, 0, 90.0, 40))
_ib = n25.ibsi([dict(settlementDate=_D(i * 15), currentShortPositionQuantity=(i + 1) * 1e6) for i in range(45)], _pxc, _D(719))
eq('IBIT 放空：約當顆數、創新高', (round(_ib['btc'], -2), _ib['peak'], _ib['prev'][1]), (25500, True, 44.0))
eq('STRC 低於 95 才偏空', [leans.strc(dict(flows=dict(strc=dict(_s, v5=v))))[0] for v in (90, 97)], ['down', 'neu'])
_dn = lambda s: (dt.date.fromisoformat(s) - dt.date(1970, 1, 1)).days
for _c in (c25.strc(_s, _dn), c25.loan(_l, _dn), c25.ibsi(_ib, _dn)):
    eq('每個檢視都有線（少了手機整頁畫不出來）：' + _c['k'], [bool(m.get('ser') and m.get('rows')) for m in _c.get('modes') or [_c]], [True] * len(_c.get('modes') or [_c]))
_pg = open(os.path.join(R, 'pipeline', 'next', 'page.html'), encoding='utf-8').read()
eq('選擇器沒有多打引號（12/08–12/25「每張圖怎麼說」點了沒反應）', _re2.findall(r"""\[data-[a-z]+=""['"]""", _pg), [])

# ── 21. 2026-12-26 日報裡的張數跟著網站最後的張數（cnt.py）──
import cnt as _cn, re as _re2
_v = lambda k, h, t, **a: dict(dict(k=k, say=dict(items=[dict(view=1, tone=t, hr=h)])), **a)
_ch = [dict(id='today', groups=[dict(charts=[_v('x', 's', 'up')])]), dict(id='buy', groups=[dict(charts=[_v('a', 's', 'down'), _v('b', 's', 'down'), _v('c', 's', 'neu'), _v('d', 'l', 'up'), _v('a', 's', 'down'), _v('e', 's', 'up', na=1)]), dict(lab=1, charts=[_v('f', 's', 'up')])])]
_C = _cn.counts(_ch); eq('張數：研究庫、沒資料、重複、今天頁不算', {h_: {t_: o_[t_] for t_ in ('up', 'down', 'neu')} for h_, o_ in _C.items()}, dict(s=dict(up=0, down=2, neu=1), l=dict(up=1, down=0, neu=0)))
eq('中文張數換掉，其他字不動', _cn.fix('短線偏空：短線指標 35 張有 11 張偏空，但…。長線指標 31 張有 14 張偏多，價格 35 張', _C), '短線偏空：短線指標 3 張有 2 張偏空，但…。長線指標 1 張有 1 張偏多，價格 35 張')
eq('英文張數', _cn.fix('Short-term bearish: 11 of 35 short-term indicators are bearish, with 14 of 31 long-term indicators bullish and 5 of 9', _C), 'Short-term bearish: 2 of 3 short-term indicators are bearish, with 1 of 1 long-term indicators bullish and 5 of 9')
eq('英文寫 charts、後面接第二個張數（12/26 那期漏換）', [_cn.fix('with 10 of 36 long-term charts bearish and 3 bullish, 10 of our 36 short-term charts bearish;', _C), _cn.fix('短線指標 36 張有 10 張偏空、5 張偏多，', _C)], ['with 0 of 1 long-term charts bearish and 1 bullish, 2 of our 3 short-term charts bearish;', '短線指標 3 張有 2 張偏空、0 張偏多，'])
eq('沒有張數就照原文', _cn.fix('中線指標 50 張有 27 張偏空', _C), '中線指標 50 張有 27 張偏空')
_n = json.load(open(os.path.join(R, 'data', 'notes.json'), encoding='utf-8')); _ne = json.load(open(os.path.join(R, 'data', 'notes.en.json'), encoding='utf-8'))
eq('這一期寫的張數都換得到（寫法變了要改 cnt.py）', [_n['summary'].count('張有') == len(_cn.ZH.findall(_n['summary'])), len(_re2.findall(r'\d+ (?:short|mid|medium|long)-term (?:\w+ )?(?:indicators|charts|gauges|readings)', _ne['summary'])) == len(_cn.EN.findall(_ne['summary']))], [True, True])
import flipstate as _fs
eq('張數按日期留著', _fs.update(_fs.update({}, '2026-12-24', {}, None, _C), '2026-12-25', {}, None, None)['cnt'], {'2026-12-24': _C})

# ── 22. 2026-12-26 剛結束的一段還沒有之後的漲跌，建站不能當掉（12/25 站回已實現價格，整站停在前一天一個多小時）──
#   把每一份「歷次紀錄」最後一筆改成「已結束、之後的漲跌全部空白」，一次全改，建得起來才算過
import re as _re4, subprocess as _sp4, tempfile as _tf4
_L4 = json.load(open(os.path.join(R, 'data', 'latest.json'), encoding='utf-8')); _n4 = 0
def _blank(o):
    global _n4
    for k, v in (o.items() if isinstance(o, dict) else []):
        if k in ('eps', 'events', 'cases') and isinstance(v, list) and v and isinstance(v[-1], dict):
            e = v[-1]; ks = [q for q in e if _re4.match(r'(r|dd|f|y)\d+$', q)]
            if ks:
                _n4 += 1; e.update({q: None for q in ks}); e.update({q: False for q in ('open', 'full', 'done') if q in e})
                if isinstance(o.get('open'), dict): o['open'] = None
        _blank(v)
_blank(_L4)
with _tf4.TemporaryDirectory() as _t4:
    json.dump(_L4, open(os.path.join(_t4, 'l.json'), 'w'))
    _r4 = _sp4.run([sys.executable, os.path.join(R, 'pipeline', 'next', 'build.py'), '--tally', os.path.join(_t4, 'o.json'), '--latest', os.path.join(_t4, 'l.json')], capture_output=True, text=True)
eq('剛結束的紀錄（10 份以上）沒有之後的漲跌，建站照樣成功', [_n4 >= 10, _r4.returncode, _r4.stderr.strip().split('\n')[-1] if _r4.returncode else ''], [True, 0, ''])

# ── 23. 2026-12-26「今天要留意什麼」：不顯示、也不准寫「今天不動」這類動作和出場框架 ──
import copy as _cp5
import today_data as _td, notes_lint as _nl
_L5 = json.load(open(os.path.join(R, 'data', 'latest.json'), encoding='utf-8'))
_n5 = _cp5.deepcopy(_n); _e5 = _cp5.deepcopy(_ne)
_n5['actions'] = [dict(kind=k, head=k + str(i), text='') for i, k in enumerate(('do', 'dont', 'watch', 'flip'))]; _e5['actions'] = [dict(kind=a['kind'], head='E' + a['head'], text='') for a in _n5['actions']]
_px5 = dict(px=49865)
_g5 = [c for g in _td.build(_L5, _n5, _e5, _dn, _px5)[0] for c in g['charts'] if c['k'] == 't_act'][0]['list']['rows']
eq('留意的事：do 不顯示、要盯排前面、中英文對得上', [(r['v'], r['zh'], r['en']) for r in _g5], [('要盯', 'watch2', 'Ewatch2'), ('別誤讀', 'dont1', 'Edont1'), ('會改看法', 'flip3', 'Eflip3')])
_ac = lambda k, t: len(_nl.act_check(dict(actions=[dict(kind=k, head=t, text='')])))
eq('擋動作和框架，市場的事實放行', [_ac('do', '等'), _ac('flip', '下一個會讓框架動的是 102,945'), _ac('watch', '今天不動'), _ac('watch', 'No action today.'), _ac('dont', '不要把一天收在平均成本上面讀成底部確認'), _ac('watch', '空單被迫補回，避險需求還在')], [1, 1, 1, 1, 0, 0])
eq('這一期的 actions 過得了檢查', _nl.act_check(_n, _ne), [])

# ── 24. 2026-12-26 產品檢視「全部都做」：立場加中線、立場紀錄、你上次來之後、週報、今天頁順序 ──
import recap as _rc, weekly as _wk, types as _ty
_mkd = lambda d, c, st, mt, lt, **k: dict(dict(d=d, c=c, st=st, mt=mt, lt=lt, ed=1, w=[], fu=[], nf=None), **k)
_ds = [_mkd('2026-12-13', 100, 'down', None, 'up'), _mkd('2026-12-14', 110, 'down', None, 'up'), _mkd('2026-12-15', 99, 'neu', None, 'up', w=[dict(label='甲線', value=105, dir='up'), dict(label='乙線', value=90, dir='down')]),
       _mkd('2026-12-16', 106, 'down', 'down', 'up', fu=[('2026-12-14-1', 'confirmed'), ('2026-12-14-2', 'refuted')], nf=4), _mkd('2026-12-17', 88, 'down', 'down', 'up', nf=2), _mkd('2026-12-21', 80, 'down', 'down', 'up')]
_rn = _rc.runs(_ds)
eq('立場連了幾天：長線從第一天起、短線從改回偏空那天起、中線從開始寫那天起', [(k, _rn[k]['since'], _rn[k]['n'], _rn[k]['c0'], _rn[k]['chg'], _rn[k]['prev']) for k in ('st', 'mt', 'lt')],
   [('st', '2026-12-16', 6, 106, -24.5, 'neu'), ('mt', '2026-12-16', 6, 106, -24.5, None), ('lt', '2026-12-13', 9, 100, -20.0, None)])
eq('你上次來之後：每天一列', _rc.since(_ds)[3], ['2026-12-16', 106, 'down', 'down', 'up', 4, 1, 1])
_ws = _rc.weeks(_ds)
eq('週一到週日一組、基準是上一週最後一天的收盤', [(w['id'], w['mon'], w['sun'], len(w['days']), w['base'], w['done']) for w in _ws], [('2026-W50', '2026-12-07', '2026-12-13', 1, 100, True), ('2026-W51', '2026-12-14', '2026-12-20', 4, 100, False), ('2026-W52', '2026-12-21', '2026-12-27', 1, 88, False)])
eq('轉折價位只看之後的收盤：站上、跌破各一', [(x['label'], x['hit'], x['c']) for x in _rc.levels(_ws[1], _ws[2]['days'][:1])], [('甲線', '2026-12-16', 106), ('乙線', '2026-12-17', 88)])
eq('這一週的立場：短線中間改過又改回、中線週中才開始寫', [(k, a, z, len(ch), st0) for k, a, z, ch, st0 in _wk.stance_rows(_ws[1], _ds[0])], [('st', 'down', 'down', 2, None), ('mt', 'down', 'down', 0, '2026-12-16'), ('lt', 'up', 'up', 0, None)])
_PS = _ty.SimpleNamespace(WEBSITE={'@id': 'w'}, PERSON={'@id': 'p'}, SITE='https://x/', crumbs=lambda i, it: {}, shell=lambda en, pz, pe, t, d, b, g: '%s|%s|%s|%s' % (pz, pe, t, b))
_A = {e['d']: (dict(headline='頭條' + e['d'][-2:], followups=[dict(id='2026-12-14-1', title='成立的那則', say='說明'), dict(id='2026-12-14-2', title='不成立的那則', say='')], events=[dict(date='2026-12-22', label='下週的事')], watch=[dict(label='甲線'), dict(label='乙線')]), None) for e in _ds}
_wp = _wk.week_page(_ws[1], 1, _ws, _A, False, _PS)
eq('週報頁：標題、進行中、頭條連到那天的日報、結案兩則、價位、沒有英文版',
   [x in _wp for x in ('week/2026-W51/|None|', '收盤 100 → 88', '進行中，目前到 12/17', 'brief/2026-12-16/">頭條16', '<span class="pill up">成立</span>', '<span class="pill dn">不成立</span>', '12/16 收盤 106，站上了', '12/17 收盤 88，跌破了', '短線中間改過，週末回到偏空', '中線從 12/16 開始寫，偏空', '12/16 起開始寫，之後沒有改', '下週的事')], [True] * 12)
eq('週報索引新的在前', (lambda t: t.index('2026 第 52 週') < t.index('2026 第 51 週'))(_wk.index_page(_ws, _A, False, _PS)), True)
_n6 = dict(date='2026-12-26', stance=dict(label='短線中性・中線偏空・長線偏多'), summary='短線中性：甲。中線偏空：乙。長線偏多：丙。轉折點：丁。')
eq('12/26 起立場標籤固定三個期限，而且和摘要的標籤一致', [len(_nl.stance_check(dict(_n6, **k))) for k in ({}, dict(stance=dict(label='短線中性・買盤進場，長線在底部區')), dict(summary='短線偏空：甲。中線偏空：乙。長線偏多：丙。轉折點：丁。'), dict(date='2026-12-25', stance=dict(label='隨便')))], [0, 1, 1, 0])
eq('英文立場標籤', [len(_nl.stance_check(_n6, dict(stance=dict(label=t)))) for t in ('Short-term neutral · Mid-term bearish · Long-term bullish', 'Short-term bearish · Mid-term bearish · Long-term bullish', 'Neutral for now')], [0, 1, 1])
eq('摘要的標籤 12/26 起四句', ([w for _, w in _nl.SUM_LAB_ZH4], _nl.has_mid(dict(date='2026-12-25')), _nl.has_mid(dict(date='2026-12-26'))), (['短線偏X：', '中線偏X：', '長線偏X：', '轉折點：'], False, True))
_g6 = [g['zh'] for g in _td.build(_L5, _n5, _e5, _dn, _px5)[0]]
eq('今天頁：要留意什麼排在今日發現後面', _g6[:2], ['今日發現', '今天要留意什麼'])
_pg6 = open(os.path.join(R, 'pipeline', 'next', 'page.html'), encoding='utf-8').read()
eq('頁面認得中線那一句、有立場紀錄、上次來之後、追蹤入口', [x in _pg6 for x in ('(?:短線|中線|長線|短线|中线|长线)', 'Mid[- ]term', 'sumLines(T(br.sz, br.se), D.rec)', "localStorage.getItem('daybreak.last')", 'https://x.com/aronlabX', "pre + 'week/")], [True] * 6)

# ── 25. 清單列的小走勢線、頂部雷達的搬錢包說明（2026-12-26 使用者「頂部雷達裡的指標，為什麼不在頂部訊號裡顯示出圖」→「兩處都改」）──
import cycle_data as _cyd
_o7 = dict(moves=dict(days=[dict(date='2026-12-10', btc=200000, px=1), dict(date='2026-12-23', btc=100000, px=1), dict(date='2026-11-20', btc=50000, px=1), dict(date='2026-12-12')]),
           exchange=dict(exchange_moves_bv=dict(moves=[dict(date='2026-12-06', btc=340000, cdd=340000 * 2000), dict(date='2026-12-11', btc=186000, cdd=186000 * 42), dict(date='2026-12-10', btc=1000, cdd=1000 * 400)])))
eq('長期持有者的幣被搬的日子：30 天內、疑似搬錢包日加上交易所搬的老幣（幣齡不到 155 天的不算）', _cyd.lth_moves(_o7, '2026-12-25'), [('2026-12-06', 340000), ('2026-12-10', 201000), ('2026-12-23', 100000)])
eq('舊的 latest.json 沒有這些欄位也不出錯', (_cyd.lth_moves({}, '2026-12-25'), _cyd.lth_moves(dict(moves=None, exchange=dict(exchange_moves_bv=None)), '2026-12-25')), ([], []))
_pg7 = open(os.path.join(R, 'pipeline', 'next', 'page.html'), encoding='utf-8').read()
eq('頁面：清單列畫小走勢線、點列換檢視、縮圖畫成一疊線', [x in _pg7 for x in ("${r.sp ? spLine(r.sp) : ''}", "t.closest('.rl-r[data-jm]')", 'R.every(r => r.sp && r.sp.v && r.sp.v.length > 1)', '.rl-r.sp > .rl-b, .rl-r.sp > .rl-d { grid-column: 1 / 3; }')], [True] * 4)
_cs7 = open(os.path.join(R, 'pipeline', 'next', 'cycle_data.py'), encoding='utf-8').read()
eq('頂部三指標和頂部雷達的每一列都帶走勢線', [_cs7.count(x) for x in ("**spk('mvrv-zscore', 1)", "**spk('nupl', 2)", "**spk('puell-multiple', 3, 'c5')", "**spk(k2, j_ + 1,")], [1] * 4)

# ── 26. 扣掉搬錢包之後的長期持有者 30 天淨部位（2026-12-26 使用者：「我們的數據可以把搬錢包的數據排除的部分表示出來嗎？避免失真」）──
import reads as _rd8, datetime as _dt8
_D8 = lambda x: (_dt8.date(1970, 1, 1) + _dt8.timedelta(days=x)).isoformat()
_r8 = [[x, 0, -50000 - (300000 if 20760 <= x < 20790 else 0) - (50000 if 20780 <= x < 20810 else 0)] for x in range(20700, 20800, 2)]
_o8 = dict(moves=dict(days=[dict(date=_D8(20760), btc=200000), dict(date=_D8(20780), btc=400000)]), lth_color=dict(rows=_r8))
_x8 = _rd8.lth_excl(_o8)
eq('每個搬錢包日只扣那一步多掉的部分，最多算到搬動的顆數', _x8['ev'], [(20760, 200000, [_D8(20760)], 200000), (20780, 50000, [_D8(20780)], 400000)])
eq('加回 30 天、155 天後放滿再扣掉', [_x8['f'](x) for x in (20759, 20760, 20789, 20790, 20810, 20915, 20945)], [0, 200000, 250000, 50000, 0, -200000, -50000])
eq('最新讀數：原始、扣掉後、扣了多少、還在窗裡的日子', (_x8['raw'], _x8['adj'], _x8['cut'], _x8['days']), (-100000, -50000, 50000, [_D8(20780)]))
eq('沒有搬錢包日、資料不夠、舊的 latest.json：回 None', [_rd8.lth_excl(o_) for o_ in (dict(lth_color=dict(rows=_r8)), dict(_o8, lth_color=dict(rows=_r8[:5])), {})], [None] * 3)
eq('疑似搬家（1 年以上供給大跌）和同一天的其他來源取大的', _rd8.lth_moves(dict(_o7, ad=dict(moves=[dict(start='2026-12-06', btc=362000), dict(start='2025-11-22', btc=467000)]))), [('2025-11-22', 467000), ('2026-11-20', 50000), ('2026-12-06', 362000), ('2026-12-10', 201000), ('2026-12-23', 100000)])
eq('強度排卡片的第 3 欄（有搬錢包日時是扣掉之後的）', lean_str.SP['lthnet'][:2], (None, 2))

# ── 27. 日報分享圖「地平線」（2026-12-27 使用者選 A）：頭條切開、斷行、山稜對的是當天的成本 ──
try: import PIL, share_card as _sc
except ImportError: _sc = None; print('（沒有 Pillow，略過分享圖測試）')
if _sc:
    eq('頭條在第一個冒號切開，沒有冒號整句當結論', [_sc.split_head(x) for x in ('甲，乙：丙 49,483。', '甲乙。', 'It held: ETFs took $1M.', 'Ratio 3:1 holds.')], [('甲，乙', '丙 49,483'), ('甲乙', ''), ('It held', 'ETFs took $1M'), ('Ratio 3:1 holds', '')])
    eq('斷行先在逗號斷，放不下才拆字；行尾逗號不算寬度', [_sc.flow('甲甲甲，乙乙', len, w) for w in (6, 3, 2)], [(['甲甲甲，乙乙'], False), (['甲甲甲，', '乙乙'], False), (['甲甲', '甲，', '乙乙'], True)])
    eq('英文行數不變、各行差不多長', (_sc.flow('aaa bbb ccc ddd eee', len, 16)[0], _sc.even('aaa bbb ccc ddd eee', lambda t: len(t) * 20, 320, ['', ''])), (['aaa bbb ccc ddd', 'eee'], ['aaa bbb ccc', 'ddd eee']))
    _T9 = (_dt8.date(2026, 12, 25) - _dt8.date(1970, 1, 1)).days
    _L9 = dict(meta=dict(bar_date='2026-12-25'), price=dict(bar=dict(c=200.0)), onchain=dict(rupl=dict(rp=100.0)), cycle=dict(mvrvb=dict(rows=[[_T9 - 10] + [0] * 7 + [200.0], [_T9] + [0] * 7 + [999.0]])))
    _r9 = _sc.ridge(_L9, [dict(date='2026-12-20', close=150.0), dict(date='2026-12-15', close=200.0), dict(date='2026-12-25', close=1.0), dict(date='2026-06-01', close=9.0), dict(date='2026-12-26', close=9.0)])
    eq('山稜：對當天的成本（中間照直線補）、今天用收盤和最新成本、90 天以外和之後的不算', ([(a, round(v, 4)) for a, v in _r9[0]], _r9[1:]), ([(10, 0.0), (5, 0.0), (0, 0.6931)], (200.0, 100.0)))
    eq('每日收盤檔讀不到也畫得出來', len(_sc.ridge(_L9, None)[0]), 1)

# ── 28. 每日判斷的自我改進試跑（2026-12-27 使用者同意先試跑）：評分固定、只用當天以前的資料、只判一次 ──
sys.path.insert(0, os.path.join(R, 'pipeline', 'shadow'))
import shadow as _sh, score as _sq
_dy = [_sq.add('2027-01-01', i) for i in range(120)]
_pz = {}; _c = 100.0
for _i, _d in enumerate(_dy): _c *= .97 if (_i // 7) % 2 == 0 else 1.03; _pz[_d] = _c   # 一週跌一週漲
_pb = {d: 'down' for d in _dy}; _good = {d: 'down' if (_i // 7) % 2 == 0 else 'up' for _i, d in enumerate(_dy)}
eq('短線：不重疊的結果不夠就等，夠了而且真的比較好才過關', [_sq.stance(_pb, _good, _pz, _dy[0], t_, 1)['res'] for t_ in (_dy[40], _dy[-1])], [None, 'pass'])
eq('短線：同時試很多條，同樣的成績就不夠', _sq.stance(_pb, _good, _pz, _dy[0], _dy[-1], 10 ** 5)['res'], 'fail')
eq('短線：和原本完全一樣，等滿 26 週作廢', _sq.stance(_pb, _pb, _pz, _dy[0], _sq.add(_dy[0], 182), 1)['res'], 'void')
_fv = [dict(d=_dy[i], ok=i % 4 != 0 if i % 3 else i % 4 == 0, kinds=['combo'] if i % 3 == 0 else ['level'], lean='bear') for i in range(90)]
eq('發現：開始之前的不算、滿 8 週才判', [_sq.findings(_fv, _sh.skip(dict(f='kind', v='combo')), s_, t_, 1)['res'] for s_, t_ in ((_dy[0], _dy[30]), (_dy[0], _dy[89]), (_dy[80], _dy[89]))], [None, 'pass', None])
_de = [dict(d=d, st='down', v=dict(s=[5, 10, 5])) for d in _dy]
eq('改過的判讀只看當天以前：把後面的價格換掉，前面不變', [[_sh.variant(r_, _de, p_)[_dy[60]] for r_ in _sh.GRID if r_['t'] == 'st'] for p_ in (_pz, {d: (v if d <= _dy[60] else 1.0) for d, v in _pz.items()})][0], [_sh.variant(r_, _de, {d: (v if d <= _dy[60] else 1.0) for d, v in _pz.items()})[_dy[60]] for r_ in _sh.GRID if r_['t'] == 'st'])
eq('新方向連續 3 期才改口', list(_sh.variant(dict(t='st', f='wait', k=3), [dict(d=_dy[i], st=x) for i, x in enumerate(['down', 'up', 'down', 'up', 'up', 'up', 'up'])], {}).values()), ['down'] * 5 + ['up'] * 2)
_op = dict(ev='open', id='T01', on=_dy[0], start=_dy[1], rule=dict(t='st', f='vote', q=.3), scorer='舊的')
eq('評分檔改過，進行中的試跑作廢', [x['res'] for x in _sh.closed_now([_op], _de, _pz, [], _dy[20])[0]], ['void'])
_tr = _sh.rl(_sh.TRIALS); _id = [t_['id'] for t_ in _tr if t_['ev'] == 'open']
eq('試跑記錄：編號不重複、規則都在固定清單裡、從登記隔天開始', (len(_id) == len(set(_id)), all(t_['rule'] in _sh.GRID and t_['start'] > t_['on'] for t_ in _tr if t_['ev'] == 'open')), (True, True))

# ── 29. 看法照機率給（2026-12-28 使用者：「任何可以提高判斷概率的數據指標都是有意義的」「只是要了解前提，和影響的強弱」；odds.py）──
import odds as _od, fam as _fm, cnt as _cn, coc as _cc
def _M(a, b, c, base=55, s=6, near=8, same=-8, h=60, main='A'):   # 三種算法各自比平常多幾個百分點
    f = lambda d, hh: dict(up=base + d, b=base, same=base + d + (same if d > 0 else -same), s=s)
    return dict(main=main, y=2013, **{k: {h: f(d, h), 30: f(near if d > 0 else -near, 30), 90: f(near if d > 0 else -near, 90)} for k, d in zip('ABC', (a, b, c))})
_J = lambda *a, prev=None, **k: (lambda e: (e['dir'], e['lv'], e['hard']))(_od.judge(_M(*a, **k), 'm', prev))
eq('機率：三種算法同向、差 5 個百分點以上才有方向；5／15／25 三級', [_J(-6, -4, -3)[:2], _J(-16, -9, -12)[:2], _J(27, 18, 16)[:2], _J(27, 18, 9)[:2]], [('down', 1), ('down', 2), ('up', 3), ('up', 2)])
eq('機率：算法互相矛盾、差太少、和同期其他週一樣，都不給方向', [_J(-9, 4, -6)[0], _J(4, 4, 4)[0], _J(9, 8, 8, same=2)[0]], ['flat'] * 3)
eq('機率：昨天已經有同一個方向，3 個百分點就留著，免得來回跳', [_J(4, 3, 3, prev=x)[0] for x in (None, 'down', 'up')], ['flat', 'flat', 'up'])
_V = lambda t: dict(tone=t, vz='z', ve='e', dz='理由。', de='Why.', cz='c', ce='c')
_E = lambda d, dr, st='ok', s=6, hard=False, ag=True: dict(h=60, up=55 + d, b=55, s=s, u='段', y=2013, d=d, st=st, dir=dr, lv=2, hard=hard, against=ag)
_S = lambda k, t, e: (lambda v: (v['tone'], v.get('lv'), v['rt'], (v.get('od') or {}).get('st')))(_od.settle(k, _V(t), e))
eq('機率支持就留著並給強度；沒差別、或相反但不夠穩就中性', [_S('x', 'down', _E(-16, 'down')), _S('x', 'down', _E(1, 'flat')), _S('x', 'down', _E(16, 'up', hard=True))], [('down', 2, 'down', 'ok'), ('neu', None, 'down', 'ok'), ('neu', None, 'down', 'ok')])
eq('相反又夠穩，而且說得出為什麼的才改方向', [_S('rcliq', 'down', _E(20, 'up', hard=h_))[0] for h_ in (True, False)], ['up', 'neu'])
eq('測不出機率的照定義、不分強弱；例子太少只擋相反的', [_S('x', 'down', None), _S('x', 'down', _E(-9, 'flat', st='few')), _S('x', 'down', _E(28, 'flat', st='few'))], [('down', None, 'down', 'none'), ('down', None, 'down', 'few'), ('neu', None, 'down', 'few')])
eq('中性的卡機率差很多時，寫明為什麼不給方向', [_od.settle('x', _V('neu'), _E(d_, 'up' if d_ > 5 else 'flat'))['od']['wz'] for d_ in (1, 20)], ['差不多', '差距還不夠穩'])
eq('圖上亮的段落：間隔小的連成一段，前後補 3 天（連法和「共 N 段」一樣）', (_od.spans([107, 100, 114, 200], 60), _od.spans([100, 180], 365), _od.spans([], 60)), ([[97, 117], [197, 203]], [[97, 183]], []))
eq('亮的段落跟著機率走，沒有就不帶', [_od.settle('x', _V('neu'), dict(_E(1, 'flat'), **q_))['od'].get('lit') for q_ in ({'lit': [[1, 9]]}, {'lit': []}, {})], [[[1, 9]], None, None])
_vt = _fm.votes([('levels', 'down', 'm'), ('cohort', 'down', 'm'), ('profit', 'neu', 'm'), ('regime', 'down', 'm'), ('sx', 'neu', 'm'), ('stk', 'down', 'm'), ('ssr', 'neu', 'm')])['m']
eq('問同一件事的只算一票', ({t_: _vt[t_] for t_ in ('up', 'down', 'neu')}, _fm.vtext(_vt, 'm')[0]), ({'up': 0, 'down': 3, 'neu': 1}, '中線看的 4 件事裡有 3 件偏空、0 件偏多'))
eq('分組沒有同一張圖放兩組', [k_ for k_ in _fm.FAM if sum(k_ in (x if isinstance(x, set) else x.split()) for _, _, _, x in _fm.G) > 1], [])
import horizon as _hz29
eq('分組代號不能和沒分組的圖同名（清算那張的 liq 曾經算進全球流動性）', [g_ for g_, *_ in _fm.G if g_ in _hz29.HR and g_ not in _fm.FAM], [])
_C9 = {'m': dict(up=1, down=9, neu=44, v=dict(up=0, down=7, neu=19))}
_zz, _ee = _fm.vtext(dict(up=1, down=6, neu=19), 'm')
eq('摘要的件數照當天重算', (_cn.fix(_zz, _C9), _cn.fix(_ee, _C9)), ('中線看的 26 件事裡有 7 件偏空、0 件偏多', '7 of 26 mid-term questions bearish, 0 bullish'))
import datetime as _dt29
_td = _dt29.datetime.now(_dt29.timezone.utc).date(); _yd = str(_td - _dt29.timedelta(days=1))
eq('CheckOnChain 今天那一點只有半天，不收', _cc._trace([dict(name='a', x=[_yd + ' 00:00', str(_td)], y=[1.0, 2.0])], 'a'), {_yd: 1.0})

# ── 30. 50 日均線策略那張圖（2026-12-29）：和「賣壓累積」卡裡的均線對照組是同一條規則，倍數、回撤、換手、各段行情、滾動四年都要一樣 ──
import ma50 as _m50, stage_viz as _sv30, random as _rd30
_rd30.seed(7); _d30 = _dt29.date(2011, 6, 1); _p30 = 10.0; _px30 = {}
while _d30 <= _dt29.date(2026, 12, 28): _p30 *= 1 + _rd30.gauss(.0018, .035); _px30[_d30.isoformat()] = _p30; _d30 += _dt29.timedelta(days=1)
_o30 = _m50.build(_px30, '2026-12-28'); _k30 = sorted(_px30); _t30 = _sv30._sx_trend(_k30, [_px30[d] for d in _k30], [50.0] * len(_k30), _m50.dn)
eq('50 日均線：規則和持有的倍數、最深回撤、換手次數', [_o30['rule']['x'], _o30['rule']['mdd'], _o30['ntr'], _o30['state']['on'], _o30['hold']['x'], _o30['hold']['mdd']], [_t30['mab']['x'], _t30['mab']['mdd'], _t30['mab']['tr'], _t30['mab']['pos'], _t30['hold']['x'], _t30['hold']['mdd']])
eq('50 日均線：各段行情、滾動四年', [[(q['x'], q['hold']) for q in _o30['ph']], _o30['roll']['n'], _o30['roll']['win'], _o30['roll']['dd']], [[(q['ma'], q['hold']) for q in _t30['ph']], _t30['roll']['n'], _t30['roll']['m_win'], _t30['roll']['m_dd']])
_e30 = 1.0
for _q in _o30['trades']: _e30 *= 1 + _q[4] / 100
eq('50 日均線：每一趟連乘起來就是淨值；最後一列的倉位和現在的狀態一致', [abs(_e30 / _o30['rule']['x'] - 1) < .03, _o30['rows'][-1][8] == int(_o30['state']['on']), (_o30['trades'][-1][1] is None) == _o30['state']['on']], [True, True, True])

# ── 31. 漲跌 Beta 差（2026-12-30）：滾動算的要和照定義直接算的一樣；知道答案的假資料要算得回來；沒走完、沒確認的不算進回測 ──
import ndx_capture as _nc31
_rd30.seed(11); _d31 = _dt29.date(2013, 1, 2); _p31 = _n31 = 100.0; _px31 = {}; _nd31 = {}; _i31 = 0
while _d31 <= _dt29.date(2020, 12, 30):
    if _d31.weekday() < 5:
        _x31 = _rd30.gauss(.0004, .012); _i31 += 1; _b31 = (1.5, .5) if (_i31 // 300) % 2 else (.5, 1.5)   # 每 300 個交易日換一次：漲時跟得多／跌時跟得多
        _n31 *= 1 + _x31; _p31 *= 1 + _x31 * _b31[0 if _x31 > 0 else 1]; _nd31[_d31.isoformat()] = _n31
    _px31[_d31.isoformat()] = _p31; _d31 += _dt29.timedelta(days=1)
_o31 = _nc31.beta(_px31, _nd31, '2020-12-30'); _k31 = sorted(_nd31)
_w31 = [(_px31[b] / _px31[a] - 1, _nd31[b] / _nd31[a] - 1) for a, b in zip(_k31, _k31[1:])][-120:]
_f31 = lambda q: sum(y * x for y, x in q) / sum(x * x for _, x in q)
eq('Beta 差：滾動算的和照定義直接算的一樣', [_o31['up'], _o31['dn']], [round(_f31([q for q in _w31 if q[1] > 0]), 2), round(_f31([q for q in _w31 if q[1] < 0]), 2)])
eq('Beta 差：假資料的兩種狀態都算得回來（低於 0＝跌的時候跟得多）', [min(r[4] for r in _o31['rows']), max(r[4] for r in _o31['rows'])], [-1.0, 1.0])
eq('Beta 差：由紅翻綠的次數；還沒走完的不算進回測', [len(_o31['turns']) > 1, _o31['bt']['r180']['n'] == sum(t['r180'] is not None for t in _o31['turns'])], [True, True])
eq('Beta 差：只看到當天為止，之後的資料不會改到前面', [r for r in _nc31.beta(_px31, _nd31, '2019-06-28', step=1)['rows']][-1], next(r for r in _nc31.beta(_px31, _nd31, '2020-12-30', step=1)['rows'] if r[0] == _nc31.dn('2019-06-28')))

# ── 32. 運營點子 12/31 那批（ideas_1231.py）：各項照定義直接算一遍要一樣；搬錢包那天要扣掉；資料缺了頁面照樣出得來 ──
import ideas_1231 as _i32
_A32 = _i32.A; _l32 = '2026-12-28'
_w32 = _i32.wkbuy(_px30, _l32); _c32 = [_px30[_A32(_l32, -7 * i)] for i in range(1, 209)]; _v32 = _px30[_l32]
eq('每週買一次：賠錢比例、平均成本照 208 筆直接算', [_w32['v'], _w32['cost']], [round(100 * sum(c > _v32 for c in _c32) / 208, 1), round(208 / sum(1 / c for c in _c32))])
eq('每週買一次：之前的資料拿掉後面的重算，過去那天不會變', next(r for r in _i32.wkbuy(_px30, '2024-06-30')['rows'] if r[0] == _i32.dn('2024-06-30'))[2], round(100 * sum(_px30[_A32('2024-06-30', -7 * i)] > _px30['2024-06-30'] for i in range(1, 209)) / 208, 1))
_t32 = [('2013-12-04', 1), ('2017-12-16', 1), ('2021-11-08', 1), ('2025-10-06', 1)]; _b32 = {k: {} for k in ('rloss', 'sths', 'lths', 'sth', 'lth')}
for _q in _px30: _b32['rloss'][_q] = 1e8; _b32['sths'][_q] = 3e6; _b32['lths'][_q] = 15e6; _b32['sth'][_q] = 120.0 if _q < '2026-06-01' else 90.0; _b32['lth'][_q] = 100.0
_u32 = _i32.cumloss(_b32, _px30, _l32, _t32, [dict(date='2026-03-01', ex_m=20)])['cycles'][-1]; _n32 = _i32.dn(_l32) - _i32.dn('2025-10-06') + 1
eq('高點以來累計虧損：每天 1 億、其中一天扣到剩 2,000 萬；沒扣的另外記', [_u32['now'], _u32['usd'], _u32['raw'], _u32['v']], [True, round(_n32 * .1 - .08, 1), round(_n32 * .1, 1), round((_n32 * 1e8 - 8e7) / (_px30['2025-10-06'] * 18e6) * 100, 2)])
_g32 = _i32.costgap(_b32, _px30, _l32, _t32)
eq('短期比長期成本：差幅、第一次翻負那天', [_g32['cycles'][-1]['v'], _g32['cycles'][-1]['neg']['d'], _g32['cycles'][0]['neg']], [-10.0, '2026-06-01', None])
_z32 = _i32.dn('2026-06-01'); _r32 = [[_z32 + i, 80 if 20 <= i < 50 or 60 <= i < 70 else 130, 100, 110, 120] for i in range(150)]
_e32 = _i32.tierdeep(_r32, _i32.A('2026-06-01', 149))
eq('跌破三層成本：隔 21 天以內算同一段；最深跌幅；現在在不在下面', [len(_e32['eps']), _e32['eps'][0]['days'], _e32['eps'][0]['deep'], _e32['eps'][0]['now'], _e32['under']], [1, 50, round((80 / 110 - 1) * 100, 1), False, False])
_o32 = [dict(instrument_name='BTC-26MAR27-%d-%s' % (k, c), mark_iv=50, open_interest=n, underlying_price=50000) for k, c, n in ((40000, 'C', 1000), (60000, 'C', 2000), (60000, 'P', 500), (30000, 'P', 1500))]
eq('選擇權價內金額：只算照現價有價值的', _i32.itm(_o32, 50000, _l32), [dict(d='2027-03-26', usd=250, itm=15, zero=70, put=33)])
_y32 = [dict(instrument_name='BTC-%s-%d-%s' % (e, k, c), mark_iv=(60 if c == 'P' else 50), open_interest=100, underlying_price=50000) for e in ('1JAN27', '29JAN27', '26MAR27', '25JUN27', '24DEC27') for k in range(20000, 120001, 1000) for c in 'CP']
_h32 = _i32.rr_ten(_y32, _dt29.datetime(2026, 12, 28, 9, tzinfo=_dt29.timezone.utc))
eq('四個期限的風險逆轉：賣權波動一律高 10 點，四個期限都是 −10', [round(_h32[t], 1) for t in _i32.TEN], [-10.0] * 4)
_s32 = [dict(date=_A32('2025-01-01', i) + 'T00:00:00', satsPerShare=100 + i * .1, btcHoldings=1000 + i) for i in range(727)]
_f32 = _i32.sats(_s32, _px30, _l32); eq('每股含幣量：近一年的變化，不受跨年影響', [_f32['ytd'], _f32['hytd'], _f32['date']], [round((172.6 / 136.1 - 1) * 100, 1), round((1726 / 1361 - 1) * 100, 1), '2026-12-28'])
import ideas1231 as _pg32
_ch32 = [dict(groups=[dict(charts=[dict(k=k, modes=[]) for k in ('sthgap', 'rloss', 'etf', 'fedx', 'wkst', 'blist')])])]
_pg32.apply({}, lambda d: 0, _ch32); _pg32.apply(dict(flows=dict(i31=dict(etfyear=None, wkbuy=None))), lambda d: 0, _ch32)
eq('資料整份沒有、或某幾項是空的：頁面不加檢視、也不會壞', [(c['k'], len(c['modes'])) for c in _ch32[0]['groups'][0]['charts']], [(k, 0) for k in ('sthgap', 'rloss', 'etf', 'fedx', 'wkst', 'blist')])

# ── 33. 運營點子 01/01 那批（ideas_0101.py）：合計和一家分得開；失衡率照定義；集中在一小時認得出來；均線兩種算法；資料缺了頁面照樣出得來 ──
import ideas_0101 as _i33
_D33 = [_i33.A('2025-09-01', i) for i in range(480)]; _l33 = _D33[-1]; _p33 = {d: 100.0 + i for i, d in enumerate(_D33)}
_v33 = {k: {d: n for d in _D33} for k, n in (('Binance', 800.0), ('Coinbase', 100.0), ('Bybit', 50.0), ('Kraken', 50.0))}; _v33['Kraken'][_l33] = 100.0
_o33 = _i33.volx(_v33, _p33, _l33)
eq('各家成交量：Kraken 一家 2 倍、合計只有 1.05 倍；這天算「Kraken 說放量、合計沒有」', [_o33['kx'], _o33['x'], _o33['nk'], _o33['miss'], _o33['nt']], [2.0, 1.05, 1, 1, 0])
_s33 = [{d: (100.0, 52.0) for d in _D33}, {d: (300.0, 150.0) for d in _D33}]; _q33 = [{d: (1000.0, 480.0) for d in _D33}]
_h33 = lambda big: [{i * 3600: (100.0, 50.0 + (big if i == 5 else 1.0)) for i in range(24)}]
_m33 = _i33.imb(_s33, _q33, _p33, _l33, _h33(40.0), _h33(1.0))
eq('失衡率＝（主動買 − 主動賣）÷ 成交量，合計後再除', [_m33['spot']['r7'], _m33['perp']['r7']], [1.0, -4.0])
eq('集中在一小時：拿掉最大的一小時剩不到一半才算', [_m33['spot']['day']['one'], _m33['spot']['day']['hour'], _m33['spot']['day']['net'], _m33['spot']['day']['left'], _m33['perp']['day']['one']], [True, 5, 126, 46, False])
_y33 = {_i33.A('2010-01-01', i): 100.0 for i in range(6200)}; _e33 = max(d for d in _y33 if _i33.A(d, 1)[8:] == '01'); _y33 = {d: v for d, v in _y33.items() if d <= _e33}; _y33[_e33] = 50.0
_a33 = _i33.ma100(_y33, _e33); eq('100 個月均線：簡單平均、指數平均、第一次跌破的月份', [_a33['ma'], _a33['ema'], _a33['under'], _a33['eunder']], [round(99.5), round(100 - 50 * 2 / 101), [_e33[:7]], [_e33[:7]]])
eq('100 個月均線：這個月還沒收就不算進去', _i33.ma100(_y33, _i33.A(_e33, -1))['under'], [])
import ideas0101 as _pg33
_ch33 = [dict(groups=[dict(charts=[dict(k=k, modes=[]) for k in ('svol', 'tk', 'wma')])])]
eq('資料整份沒有、或某幾項是空的：頁面不加檢視、也不會壞', [_pg33.apply({}, lambda d: 0, _ch33), _pg33.apply(dict(flows=dict(i01=dict(volx=None))), lambda d: 0, _ch33), [len(c['modes']) for c in _ch33[0]['groups'][0]['charts']]], [[], [], [0, 0, 0]])

# ── 34. 運營點子 01/02 那批（ideas_0102.py）：三組相加等於全部；連續流入中斷認得對；集中度和波動照定義；手續費跨年重新累計；資料缺了頁面照樣出得來 ──
import ideas_0102 as _i34
eq('連續流入 5 天以上、第一個流出日才算；0 不打斷也不累計', [_i34.breaks([1, 1, 1, 1, 1, -1, 1, 1, -1, 1, 1, 0, 1, 1, 1, -1]), _i34._run([1, -1, 0, -2]), _i34._run([-1, 3, 2])], [[5, 15], -2, 2])
_D34 = [_i34.A('2025-01-01', i) for i in range(400)]; _l34 = _D34[-1]; _p34 = {d: 100.0 * (1.01 if i % 2 else 1.0) for i, d in enumerate(_D34)}; _p34[_i34.A(_l34, 1)] = 100.0
_F34 = {d: {'IBIT': (1e8 if i % 2 == 0 else -1e8), 'FBTC': (1e8 if i % 2 else -1e8), 'GBTC': -1e7, 'ARKB': 2e7} for i, d in enumerate(_D34)}
_e34 = _i34.efund(_F34, _p34, _l34)
eq('ETF 各檔：其他＝全部減 IBIT、FBTC；和前一天、當天的同步程度分得開', [_e34['o']['s20'], _e34['nf'], _e34['f']['c'][1], _e34['i']['c'][0], _e34['f']['c'][0]], [0.2, 4, 1.0, 1.0, -1.0])
_K34 = [_i34.A('2018-01-01', i) for i in range(1000)]; _q34 = {d: 100.0 if i < 920 else 100.0 * (1 + .15 * (i % 2)) for i, d in enumerate(_K34)}
_h34 = _i34.sthden({d: 20.0 if i < 900 else 60.0 for i, d in enumerate(_K34)}, {d: 10.0 for d in _K34}, {d: 5e6 for d in _K34}, _q34, _K34[-1])
eq('短期持有者集中度：7 日平均、顆數、前 10% 之後超過 10% 的比例比任何一天高', [_h34['v'], _h34['btc'], _h34['all'], _h34['on'], _h34['hi']['g10'] > _h34['base']['g10'], _h34['seg']], [60.0, 3000000, 10.0, True, True, 1])
_f34 = {_i34.A('2019-01-01', i): 1e6 * (1 + (i >= 365)) for i in range(2233)}
_y34 = _i34.feeyr(_f34, '2025-02-10')
eq('手續費：每年從 0 重新累計、最近 365 天、同一段天數', [_y34['years'][-1]['v'], _y34['years'][-1]['n'], _y34['r365'], _y34['same'][0], _y34['top'][0]], [82.0, 41, 730.0, ['2020', 82.0], '2020'])
import ideas0102 as _pg34
_ch34 = [dict(groups=[dict(charts=[dict(k=k, modes=[]) for k in ('etf', 'conc', 'txu')])])]
eq('資料整份沒有、或某幾項是空的：頁面不加檢視、也不會壞', [_pg34.apply({}, lambda d: 0, _ch34), _pg34.apply(dict(flows=dict(i02=dict(efund=None))), lambda d: 0, _ch34), [len(c['modes']) for c in _ch34[0]['groups'][0]['charts']]], [[], [], [0, 0, 0]])
eq('三項都有：各加一個檢視在最後', [_pg34.apply(dict(flows=dict(i02=dict(efund=_e34, sthden=_h34, feeyr=_y34))), lambda d: 0, _ch34), [c['modes'][-1]['mz'] for c in _ch34[0]['groups'][0]['charts']]], [['etf', 'conc', 'txu'], ['各檔分開看', '只看短期持有者', '每年累計手續費']])

# 新的測試節加在這一行上面：下面這兩行要留在最後（2026-12-25 #462–#464 加在後面，錯了也不會擋）
if FAIL:
    print('\n'.join('✗ ' + f for f in FAIL)); print('共 %d 個問題' % len(FAIL)); sys.exit(1)
print('資料流程測試全部通過')
