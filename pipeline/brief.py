"""印出 data/latest.json 的精簡數字摘要（略去圖表陣列），給每日結論任務讀，避免把整份資料讀進上下文。
用法：python3 pipeline/brief.py [latest.json 路徑]
2026-10-23：異動偵測 signals 放在最前面（每日任務先讀它找「發現」）；active／base 是偵測器自己的狀態，略去"""
# 2026-12-20 repo 瘦身：latest.json、data/next*.js、app/index.html 不在 main，放在 site-data 分支；讀之前先確認工作目錄裡有最新的（pipeline/sdata.py）
try:
    import importlib.util as _iu, os as _os
    _sp = _iu.spec_from_file_location('sdata', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', 'pipeline', 'sdata.py'))
    _sd = _iu.module_from_spec(_sp); _sp.loader.exec_module(_sd); _sd.ensure()
except Exception as _e: print('sdata:', _e, file=__import__('sys').stderr)
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'data', 'latest.json')))
DROP = {'rows', 'model_rows', 'rows20', 'history', 'viz', 'wide', 'near', 'band', 'cost', 'profit', 'ratio', 'meta_venues', 'nodes', 'realized', 'episodes', 'conc_hist', 'heat', 'candles'}
def slim(o, depth=0):
    if isinstance(o, dict):
        return {k: slim(v, depth + 1) for k, v in o.items() if k not in DROP}
    if isinstance(o, list):
        if len(o) > 24: return f'[{len(o)} 筆，略]'
        return [slim(x, depth + 1) for x in o]
    return o
sg = d.get('signals') or {}
out = dict(signals={k: v for k, v in sg.items() if k not in ('active', 'base')}, **slim({k: v for k, v in d.items() if k != 'signals'}))
sp = (d.get('onchain') or {}).get('sth_pnl')   # 2026-10-23：DROP 的 ratio（籌碼圖用）會連帶刪掉這裡的 ratio，補回摘要
if sp: out['onchain']['sth_pnl'] = {k: v for k, v in sp.items() if k != 'rows'}
if (d.get('flows') or {}).get('etf'):   # ETF 有 60 筆會被上面省略，摘要只放最近 10 個交易日與最新完整日
    e = d['flows']['etf']; out['flows']['etf'] = e[-10:]
    out['flows']['etf_last_complete'] = next((r['d'] for r in reversed(e) if not r.get('partial')), None)
sv = ((d.get('cycle') or {}).get('stage') or {}).get('viz') or {}   # 2026-10-14：佐證燈號走勢圖只留讀值（陣列略去）
if sv: out['cycle']['stage']['viz_reads'] = dict(mom12={k: (sv.get('mom12') or {}).get(k) for k in ('hi30', 'flat_flip')}, tmm_cross=(sv.get('tmm') or {}).get('est'))
so = ((d.get('chips') or {}).get('viz') or {}).get('sopr')   # 2026-10-14：短期持有者認賠賣壓只留讀值
if so: out.setdefault('chips', {})['sopr_read'] = dict(date=so.get('date'), value=so.get('value'), below_run=so.get('below_run'), last_dips=(so.get('dips') or [])[-3:])
ch = (d.get('chips') or {}).get('conc_hist') or []   # 2026-10-15：籌碼集中度（現價 ±5%）只留最新與 7 天前、紀錄天數
if ch: out.setdefault('chips', {})['conc5_read'] = dict(pct=ch[-1][2], d7=next((r[2] for r in reversed(ch) if r[0] <= ch[-1][0] - 7), None), days=len(ch), since=str(__import__('datetime').date(1970, 1, 1) + __import__('datetime').timedelta(days=ch[0][0])), src='Bitview（2026-11-05 起；2018 起每 3 天一點、近期每天）')
co = (d.get('chips') or {}).get('cohort')   # 2026-10-27：長短期持有者籌碼（推算）：格子陣列略去，只留最厚的格子與近 30 天換手最多的格子
if co:
    top = lambda rows, k, n=3: [[r[0], r[k]] for r in sorted(rows or [], key=lambda r: -r[k])[:n]]
    f = co.get('flow') or {}
    out.setdefault('chips', {})['cohort_read'] = dict(sth_top=top(co.get('rows'), 1), lth_top_above_price=top([r for r in co.get('rows') or [] if r[0] >= co.get('price', 0)], 2),
                                                      sth_spent_top=top(f.get('rows'), 1), lth_spent_top=top(f.get('rows'), 2), new_top=top(f.get('rows'), 3))
if d.get('orderbook'):
    ob = d['orderbook']; out['orderbook'] = {k: ob.get(k) for k in ('ts', 'mid', 'walls', 'rounds', 'totals')}
# 2026-11-17 使用者：「今日判讀只是在描述數據，並不是判讀，需要的是綜合所有數據後的判讀，需要有觀點」。
# 給日報一份網站每張指標卡今天的偏向（pipeline/next/leans.py，和網站上「我們的看法」同一套），分頁統計，綜合判讀時當依據
try:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'next')); import leans as _ln
    _nx = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'next.js'), encoding='utf-8').read(); _nx = json.loads(_nx[_nx.index('{'):_nx.rindex('}') + 1])
    _pg = {c['k']: ch['id'] for ch in _nx['site']['chapters'] for g in ch.get('groups') or [] for c in g.get('charts') or []}
    # 2026-12-12 Codex 檢視 04：日報的張數改讀網頁發布的方向（data/next-*.js，和卡片、概覽同一份：AI 判讀蓋過的方向、排除共用判讀 say.copy 和沒資料的卡），
    #   強度也讀卡片上的 lv（不再讀 leans.json，那份 12/09–12/11 沒提交，強度停在 12/08）。另外照 horizon.py 分短線／中線／長線（hz），
    #   「短線」只能用 hz.s 的張數；三頁合計要寫「賣壓、買盤、槓桿三頁」。讀不到發布檔才退回規則原始方向（舊做法）
    # 2026-12-23 改成當場用當天資料算（build.py --tally，同一套建站程式，不寫檔）：日報 08:15 讀的時候網站還停在上一期（build.py 的 HELD），
    #   發布檔數到的是前一天的張數（12/22 寫成短線 16、長線 16，實際 15、13）。算不出來才讀發布檔，而且發布檔的日期要等於當天，不然退回規則
    _lv, _hz, _seen, _vw, _bk = {}, {}, set(), [], {}
    _dd = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
    def _walk(o, pg):
        if isinstance(o, dict):
            if o.get('lab'): return   # 2026-12-15 研究庫那段（layout.LAB）不算進日報的偏向張數
            y = o.get('say') if isinstance(o.get('say'), dict) else None
            if o.get('k') and y is not None:
                v = next((q for q in y.get('items') or [] if q.get('view')), None)
                if v and v.get('tone') in ('up', 'down', 'neu') and not y.get('copy') and not o.get('na') and o['k'] not in _seen:
                    _seen.add(o['k']); t = v['tone']; st = int(v['lv']) if str(v.get('lv') or '').isdigit() else None
                    _e = _lv.setdefault(pg, dict(up=0, down=0, neu=0, strong=dict(up=0, down=0), cards=[])); _e[t] += 1; _e['cards'].append([o['k'], t, v.get('vz') or ''] + ([st] if st else []))
                    if st and st >= 2 and t in ('up', 'down'): _e['strong'][t] += 1
                    h = v.get('hr') or o.get('hr')
                    _vw.append((o['k'], t, h))
                    if t != 'neu' and (v.get('od') or {}).get('st') == 'ok': _bk[o['k']] = {q: z for q, z in v['od'].items() if q != 'lit'}
                    if h:
                        _h = _hz.setdefault(h, dict(up=0, down=0, neu=0, strong=dict(up=0, down=0))); _h[t] += 1
                        if st and st >= 2 and t in ('up', 'down'): _h['strong'][t] += 1
                return
            for x in o.values(): _walk(x, pg)
        elif isinstance(o, list):
            for x in o: _walk(x, pg)
    _bd, _from = (d.get('meta') or {}).get('bar_date'), 'tally'
    try:
        import subprocess as _sp2, tempfile as _tf
        with _tf.TemporaryDirectory() as _td:
            _o = os.path.join(_td, 'tally.json')
            _r = _sp2.run([sys.executable, os.path.join(ROOT, 'pipeline', 'next', 'build.py'), '--tally', _o] + (['--latest', os.path.abspath(sys.argv[1])] if len(sys.argv) > 1 else []), capture_output=True, text=True, timeout=180)
            if _r.returncode: raise RuntimeError((_r.stderr or '').strip()[-300:])
            _T = json.load(open(_o, encoding='utf-8'))
        if _T['date'] != _bd: raise RuntimeError('tally %s != %s' % (_T['date'], _bd))
        for _p in ('cycle', 'lv', 'sell', 'buy', 'lev'): _walk(_T['pages'][_p], _p)
    except Exception as _e: print('leans tally:', _e, file=sys.stderr); _lv, _hz = {}, {}; _seen.clear(); _vw.clear(); _bk.clear(); _from = 'published'
    for _p in ('cycle', 'lv', 'sell', 'buy', 'lev') if _from == 'published' and _nx.get('date') == _bd else ():
        try: _s = open(os.path.join(_dd, 'next-%s.js' % _p), encoding='utf-8').read(); _walk(json.loads(_s[_s.index(']=') + 2:_s.rindex(']') + 1]), _p)
        except Exception: _lv, _hz = {}, {}; _vw.clear(); break
    if not _lv:
        _from = 'rules'
        try: _LS = json.load(open(os.path.join(_dd, 'leans.json'), encoding='utf-8')).get('lv') or {}
        except Exception: _LS = {}
        for _k, _f in _ln.FN.items():
            if _k not in _pg or _k in ('dawnc', 'regc', 'p6v', 'radarv', 'tm', 'soprf', 'avgdc', 'whalet'): continue   # 附屬卡和主卡同一個看法，不重複算
            try: _v = _f(d)
            except Exception: continue
            if not _v: continue
            _e = _lv.setdefault(_pg[_k], dict(up=0, down=0, neu=0, strong=dict(up=0, down=0), cards=[])); _e[_v[0]] += 1; _st = _LS.get(_k); _e['cards'].append([_k, _v[0], _v[1]] + ([_st] if _st else []))
            if _st and _st >= 2 and _v[0] in ('up', 'down'): _e['strong'][_v[0]] += 1
    import odds as _odds   # 2026-12-28 看法照機率給：同一件事只算一票（votes），X 日報寫件數
    import fam as _fam   # 2026-12-25 長線偏多／偏空裡，量「價格有多便宜」這同一件事的佔幾張
    out['leans'] = dict(date=_bd, source=_from, same=_fam.note(_vw), same_text=_fam.text(_fam.note(_vw))[0], note='每張指標卡今天的偏向（up 偏多／down 偏空／neu 中性）＋立場短句＋強度（第 4 欄，1 略偏／2 明顯／3 強烈＝讀數排多極端：3＝近 4 年和全部歷史都在最極端 1%，2＝近 4 年最極端 5%，2026-12-22 調嚴，和之前的張數不能直接比；沒有就是不分級）；strong＝明顯以上的張數；cycle＝長線估值與週期，lv＝價位與籌碼，sell＝賣壓，buy＝買盤與資金，lev＝槓桿與情緒。date＝張數是哪個資料日的；source＝tally（當天資料當場算，正常）／published（網站發布檔）／rules（只有規則方向，沒有 hz，不要寫張數）。pages 是按頁數，頁面不等於時間長度：sell＋buy＋lev 要寫「賣壓、買盤、槓桿三頁」，不能寫「短線三頁」；hz 是按看法管多久（s 短線／m 中線／l 長線，和找圖的篩選同一套），講「短線」就用 hz.s', pages=_lv, hz=_hz)
    if _odds.active(d) and _hz:
        _V = _fam.votes(_vw); _K = {}
        for _k, _t, _h in _vw: _K.setdefault((_h, _fam.FAM.get(_k, _k), _t), []).append(_k)
        out['leans'].pop('same', None); out['leans'].pop('same_text', None)
        out['leans']['note'] = '每張指標卡今天的看法（up 偏多／down 偏空／neu 中性）＋立場短句＋強弱（第 4 欄：過去讀數像現在這樣之後，上漲的比例和平常差多少，1 略偏 5–15 個百分點／2 明顯 15 以上／3 強烈 25 以上；沒有＝測不出機率）。2026-12-28 起看法照機率給：和平常差不多的一律中性，中性不代表沒事，只是不拿來判斷漲跌。摘要寫張數一律用 votes 的 text（問同一件事的圖併成一件）；votes 的 why 是給了方向的每一件：在問什麼、方向、backed＝過去的漲跌真的支持（天數、上漲 %、平常 %、段數），沒有 backed 的只是照定義給方向，不要當主要理由。date＝張數是哪個資料日的；source 要是 tally。pages 是按頁的圖表張數，只供找圖，不寫進摘要。'
        out['leans']['votes'] = {h: dict(text=_fam.vtext(_V[h], h)[0], text_en=_fam.vtext(_V[h], h)[1], **{t: _V[h][t] for t in ('up', 'down', 'neu')},
            why=[dict(q=_fam.NAME.get(g, (next((c['zh'] for pg in _T['pages'].values() for gg in pg for c in gg.get('charts') or [] if c['k'] == g), g),))[0] if _from == 'tally' else g, dir=t, charts=_K[(h, g, t)],
                      backed=[[k] + [_bk[k][x] for x in ('h', 'up', 'b', 's')] for k in _K[(h, g, t)] if k in _bk]) for g, t, _, _ in _V[h]['by'] if t != 'neu']) for h in ('s', 'm', 'l') if h in _V}
except Exception as _e:
    out['leans'] = dict(error=repr(_e))
# 2026-12-02 日報三層：X 日報的「位置」兩行（市場階段＋往下一階段的進度、ETF 7 個交易日）照這裡抄，和分享圖同一份（pipeline/post_facts.py）
try:
    import post_facts as _pf; out['post_facts'] = dict(zh=_pf.facts(d, 'zh'), progress={k: (str(v) if k == 'eta' else v) for k, v in (_pf.stage_progress(d) or {}).items()})
except Exception as e: out['post_facts'] = dict(error=str(e))
print(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
