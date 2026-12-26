# -*- coding: utf-8 -*-
"""「今天」這一頁的資料：頭版和消息併成一頁。頭部是晨報，下面依序：今日發現、今天要留意什麼、跟昨天比、六個問題各一句、消息。site_data.py 會 import。"""

WST = dict(close_up=('收盤站上', 'Closed above', 'up', 'up'), touch_up=('盤中碰到、收盤沒站上', 'Touched, closed below', 'c5', 'pend'),
           close_dn=('收盤跌破', 'Closed below', 'dn', 'dn'), touch_dn=('盤中跌破又收回', 'Broke intraday, closed back above', 'c5', 'pend'), none=('沒碰到', 'Not reached', 'k2', 'flat'))


def wstate(d, v, hi, lo, cl):
    """昨天盯的價位今天怎樣（t_wtrk）：d＝up（在價格上方，收盤站上算數）／down。只有收盤越過才算，盤中越過又收回另列。tests/test_pipeline.py 測"""
    if d == 'up': return 'close_up' if cl >= v else 'touch_up' if hi >= v else 'none'
    return 'close_dn' if cl <= v else 'touch_dn' if lo <= v else 'none'


def build(L, N, E, dn, pm):
    E = E or {}
    g = lambda d, k, dflt=None: (d or {}).get(k, dflt)
    en = lambda lst, i, k, zh: (g(lst[i], k) if isinstance(lst, list) and i < len(lst) and isinstance(lst[i], dict) else None) or zh
    row = lambda zh, en_, **k: dict(zh=zh, en=en_, **k)
    md = lambda s: s[5:].replace('-', '/') if s else ''
    MZ = N['modules']; ME = E.get('modules') or {}
    close = pm['px']; dw = L['cycle']['dawn']; fl = L['chips']['flow']; dv = L['deriv']; ex = L['exit']['status']; fw = L['exit']['framework']
    # ── 六個問題各一句（page.html 規則 ㊵，2026-11-20 使用者：「六張概覽卡內容重複，要整理」）──
    # 一張卡只有四樣：問題、一個大數字、那一版的 lead 一句、這一頁的偏向統計（build.py 的 _qa_tally 補）。
    # 各版的 points 只放在那一頁的頭部，不再搬到這裡（原本四行重點和頭版摘要、彼此之間一再重複）。
    # 大數字不能和頭部重複：頭部已經有收盤價和「要盯的價位」（2026-12-07 起是當天的三個轉折價位，原本是 200 日均線、MVRV 0.75 線、出場第一階），所以價位卡不用收盤
    sb = (L['onchain'].get('sth_bands') or {}).get('rows') or []; sbg = (sb[-1][1] / sb[-1][2] - 1) * 100 if sb and sb[-1][2] else None
    e20 = (L.get('flows') or {}).get('etf20') or {}; nh = len(ex.get('steps_hit') or []); nl = len(fw.get('ladder') or [])
    Q = [('cycle', '週期', 'Cycle', '現在在週期的哪裡', 'Where we are in the cycle', 'cycle', dict(v=dw['heat'], f='n1'), '晨昏指數的熱度', 'Dawn–Dusk heat'),
         ('lv', '價位', 'Levels', '價格站在哪些成本和關卡上', 'Which cost bases and levels price is standing on', 'market', dict(v=round(sbg, 1), f='pct1') if sbg is not None else None, '收盤離短期持有者成本', 'Close vs short-term holder cost'),
         ('sell', '賣壓', 'Selling', '賣壓出清了沒', 'Has the selling been worked through', 'onchain', dict(v=fl['sth_in_profit_pct']['value'], f='p1'), '短期持有者獲利供給佔比', 'Short-Term Holder Supply in Profit (%)'),
         ('buy', '買盤', 'Demand', '誰在買、錢從哪裡來', 'Who is buying and where the money comes from', 'flows', dict(v=e20['sum'], f='usdM') if e20.get('sum') is not None else None, '現貨 ETF 近 %d 個交易日淨流' % e20.get('n', 20), 'Spot ETF net flow, last %d trading days' % e20.get('n', 20)),
         ('lev', '槓桿', 'Leverage', '槓桿和情緒擠不擠', 'How crowded leverage and sentiment are', 'deriv', dict(v=dv['fund_hist']['value'], f='p1'), '資金費率（年化）', 'Funding rate (annualized)'),
         ('exit', '出場', 'Exit', '那我該怎麼做', 'So what do I do', 'exit', dict(v='%d / %d' % (nh, nl), f='txt', ve='%d / %d' % (nh, nl)) if nl else None, '出場梯子已觸發的階數', 'Exit ladder steps triggered')]
    qc = []
    for cid, zh, en_, qz, qe, mod, hs, hz, he in Q:
        m = MZ.get(mod) or {}; me = ME.get(mod) or {}
        c = dict(k='q_' + cid, zh=zh + '：' + qz, en=en_ + ': ' + qe, dz=m.get('lead') or '', de=me.get('lead') or m.get('lead') or '', go=cid, nofx=1,
                 qa=dict(n={}) if cid != 'exit' else dict(n={}, nz='出場照規則行動，不表態多空。', ne='Exit follows its rules; it takes no side on direction.'))
        if hs: c['hs'] = hs; c['hz'] = hz; c['he'] = he
        qc.append(c)
    # ── 今天要留意什麼 ──（2026-12-26 使用者：「改成留意什麼」。原本叫「今天要做什麼」，標籤是 照做／不做，讀起來像交易指令）
    # 只有三種：要盯（事件與價位）、別誤讀（容易看錯的數字）、會改看法；舊日報裡的 do（「今天不動」）不顯示
    AK = dict(watch=('要盯', 'Watch', 'c5', 'eye'), dont=('別誤讀', 'Misread', 'k2', 'ban'), flip=('會改看法', 'Flips view', 'ac', 'flip'))   # 第四個是圖示代號（page.html 規則 ㉑）；紅綠只留給方向，別誤讀用灰
    AE = E.get('actions') or []; AO = list(AK)
    A = sorted(((i, a) for i, a in enumerate(N.get('actions') or []) if a.get('kind') in AK), key=lambda x: AO.index(x[1]['kind']))   # i 是原本的位置，英文版照它對
    c_act = dict(k='t_act', zh='要留意的事件和價位', en='Events and levels to watch', nofx=1, dz='今明兩天要看的事件和價位、哪些數字容易看錯，以及出現什麼會改變現在的看法。', de='Events and levels to watch over the next day or two, readings that are easy to misread, and what would change the current view.',
      list=dict(rows=[row(a.get('head') or '', en(AE, i, 'head', a.get('head') or ''), v=AK[a['kind']][0], ve=AK[a['kind']][1], col=AK[a['kind']][2], ic=AK[a['kind']][3], nz=a.get('text') or '', ne=en(AE, i, 'text', a.get('text') or '')) for i, a in A]))
    C = N.get('changes') or []; CE = E.get('changes') or []
    c_chg = dict(k='t_chg', zh='今天變了什麼', en='What changed today', nofx=1, dz='和昨天比，有變化的幾件事。', de='What moved since yesterday.',
      list=dict(rows=[row(c.get('title') or '', en(CE, i, 'title', c.get('title') or ''), v='上升' if c.get('dir') == 'up' else '下降' if c.get('dir') == 'down' else '持平', ve='Up' if c.get('dir') == 'up' else 'Down' if c.get('dir') == 'down' else 'Flat', ic='up' if c.get('dir') == 'up' else 'dn' if c.get('dir') == 'down' else 'go', io=1, col='up' if c.get('dir') == 'up' else 'dn' if c.get('dir') == 'down' else 'k2',
                          nz=(c.get('fig') or '') + '。' + (c.get('say') or ''), ne=en(CE, i, 'fig', c.get('fig') or '') + '. ' + en(CE, i, 'say', c.get('say') or '')) for i, c in enumerate(C)]))
    EV = [e for e in (N.get('events') or []) if e.get('date', '') >= N.get('date', '')][:8]; EVE = {e.get('date', '') + str(i): e for i, e in enumerate(E.get('events') or [])}
    eve = [e for e in (E.get('events') or []) if e.get('date', '') >= N.get('date', '')][:8]
    c_evt = dict(k='t_evt', zh='接下來的日期', en='Coming dates', nofx=1, dz='接下來會影響行情的日子。', de='Dates ahead that could move the market.',
      list=dict(rows=[row(e.get('label') or '', (eve[i].get('label') if i < len(eve) else None) or e.get('label') or '', v=md(e.get('date')), ve=md(e.get('date'))) for i, e in enumerate(EV)]))
    # ── 消息 ──
    CATE = {'宏觀': 'Macro', '產業': 'Industry', '資金': 'Flows', '機構': 'Institutions', '衍生品': 'Derivatives', '監管': 'Regulation', '地緣': 'Geopolitics', '鏈上': 'On-chain'}   # 2026-12-03 英文翻譯沒帶分類時，英文版原本直接顯示中文分類
    IM = dict(bull=('利多', 'Bullish', 'up', 'up'), bear=('利空', 'Bearish', 'dn', 'dn'), neutral=('中性', 'Neutral', 'k2', 'flat'))
    NW = sorted(N.get('news') or [], key=lambda x: -(x.get('weight') or 0)); NE = {x.get('url'): x for x in (E.get('news') or [])}
    def nrow(x):
        im = IM.get(x.get('impact'), IM['neutral']); xe = NE.get(x.get('url')) or {}
        return row(x.get('title') or '', xe.get('title') or x.get('title') or '', v=im[0], ve=im[1], col=im[2], ic=im[3], u=x.get('url'), nz=(x.get('cat') or '') + ' · ' + (x.get('source') or '') + '｜' + (x.get('read') or ''), ne=(CATE.get(xe.get('cat') or x.get('cat') or '', xe.get('cat') or x.get('cat') or '')) + ' · ' + (xe.get('source') or x.get('source') or '') + ' | ' + (xe.get('read') or x.get('read') or ''))
    c_news = dict(k='t_news', zh='今日要聞', en="Today's news", nofx=1, wide=1, dz='每則新聞下面是它對行情的意思。依重要性排。', de='Each story is followed by what it means for the market, ordered by weight.', list=dict(rows=[nrow(x) for x in NW]))
    R = N.get('research') or {}; RE = E.get('research') or {}; RI = R.get('items') or []; RIE = RE.get('items') or []
    c_res = dict(k='t_res', zh='權威研報怎麼看', en='What institutional research says', nofx=1, dz=R.get('summary') or '', de=RE.get('summary') or R.get('summary') or '',
      list=dict(rows=[row((x.get('source') or '') + '：' + (x.get('title') or ''), (x.get('source') or '') + ': ' + en(RIE, i, 'title', x.get('title') or ''), v=md(x.get('date')), ve=md(x.get('date')), u=x.get('url'), nz=x.get('points') or '', ne=en(RIE, i, 'points', x.get('points') or '')) for i, x in enumerate(RI)]))
    LN = dict(bull=('偏多', 'Leans up', 'up', 'up'), bear=('偏空', 'Leans down', 'dn', 'dn'), neutral=('中性', 'Neutral', 'k2', 'flat'))
    F = N.get('findings') or []; FE = E.get('findings') or []
    c_find = dict(k='t_find', zh='今日發現', en="Today's findings", nofx=1, dz='今天從數據裡看到、值得記下來追蹤的幾件事。每一則之後會回頭檢查對不對。', de='What today\'s data showed that is worth recording and checking later. Each one is revisited to see whether it held.',
      list=dict(rows=[row(x.get('title') or '', en(FE, i, 'title', x.get('title') or ''), v=LN.get(x.get('lean'), LN['neutral'])[0], ve=LN.get(x.get('lean'), LN['neutral'])[1], col=LN.get(x.get('lean'), LN['neutral'])[2], ic=LN.get(x.get('lean'), LN['neutral'])[3], nz=(x.get('what') or '') + (x.get('lean_why') or ''), ne=en(FE, i, 'what', x.get('what') or '') + ' ' + en(FE, i, 'lean_why', x.get('lean_why') or '')) for i, x in enumerate(F)]))
    # ── 昨天盯的價位，今天怎麼了（2026-12-12 Codex 檢視第三批，使用者「做新功能」）：上一期頭版的三個轉折價位（data/calls.jsonl 那天第一版＝讀者當時看到的），
    #   對今天的最高、最低、收盤（Kraken 日線）分四種：沒碰到／盤中越過又收回／收盤越過；價位今天改了另外寫新值，分得出是價格動了還是線動了。只看收盤算不算越過，盤中不算
    c_wtrk = None
    try:
        import json as _j, os as _o
        _cl = [_j.loads(x) for x in open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', '..', 'data', 'calls.jsonl'), encoding='utf-8') if x.strip()]
        _pv = [r for r in _cl if r['date'] < N['date'] and r.get('watch_kind') == 'turning']; bar = L['price']['bar']
        if _pv and L['meta']['bar_date'] == N['date'] and bar.get('h') and bar.get('l'):
            pd_ = max(r['date'] for r in _pv); P0 = min((r for r in _pv if r['date'] == pd_), key=lambda r: r.get('rev') or 1)
            WN = {w.get('label'): w.get('value') for w in N.get('watch') or []}; WEN = {w.get('label'): (E.get('watch') or [{}] * 9)[i].get('label') if i < len(E.get('watch') or []) else None for i, w in enumerate(N.get('watch') or [])}
            # 2026-12-25 產品檢視：今天沒再列的價位，英文版印出中文名（WEN 只有今天的）。先查那一期的英文存檔，再查更早的
            try:
                for _d in sorted({r['date'] for r in _pv}):
                    _a = _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', '..', 'data', 'archive', _d)
                    if not (_o.path.exists(_a + '.json') and _o.path.exists(_a + '.en.json')): continue
                    for _z, _e in zip(_j.load(open(_a + '.json', encoding='utf-8')).get('watch') or [], _j.load(open(_a + '.en.json', encoding='utf-8')).get('watch') or []):
                        if _z.get('label') and _e.get('label') and not WEN.get(_z['label']): WEN[_z['label']] = _e['label']
            except Exception as _x: print('t_wtrk en labels:', _x)
            hi, lo, cl = bar['h'], bar['l'], bar['c']; n0 = lambda v: format(int(round(v)), ','); rows_ = []
            for w in P0.get('watch') or []:
                v, d = w.get('value'), w.get('dir')
                if not isinstance(v, (int, float)) or d not in ('up', 'down'): continue
                st = WST[wstate(d, v, hi, lo, cl)]
                gz = '最高 %s，還差 %s' % (n0(hi), n0(v - hi)) if d == 'up' and hi < v else '最低 %s，還高 %s' % (n0(lo), n0(lo - v)) if d == 'down' and lo > v else ('最高 %s、收盤 %s' % (n0(hi), n0(cl)) if d == 'up' else '最低 %s、收盤 %s' % (n0(lo), n0(cl)))
                ge = 'high %s, %s short' % (n0(hi), n0(v - hi)) if d == 'up' and hi < v else 'low %s, still %s above' % (n0(lo), n0(lo - v)) if d == 'down' and lo > v else ('high %s, close %s' % (n0(hi), n0(cl)) if d == 'up' else 'low %s, close %s' % (n0(lo), n0(cl)))
                nv = WN.get(w.get('label')); chz = ('；今天這條線改成 %s' % n0(nv)) if isinstance(nv, (int, float)) and abs(nv - v) >= 1 else ('；今天維持 %s' % n0(v)) if isinstance(nv, (int, float)) else '；今天不再列這條'
                che = ('; today the line moved to %s' % n0(nv)) if isinstance(nv, (int, float)) and abs(nv - v) >= 1 else ('; still %s today' % n0(v)) if isinstance(nv, (int, float)) else '; dropped from today\'s list'
                rows_.append(row('%s %s' % (w.get('label') or '', n0(v)), '%s %s' % (WEN.get(w.get('label')) or w.get('label') or '', n0(v)), v=st[0], ve=st[1], col=st[2], ic=st[3],
                                 nz='%s 列的時候在價格%s，%s：%s%s。' % (md(pd_), '上方' if d == 'up' else '下方', '收盤站上算偏多' if d == 'up' else '收盤跌破算偏空', gz, chz), ne='Listed %s price on %s, %s: %s%s.' % ('above' if d == 'up' else 'below', md(pd_), 'a close above leans up' if d == 'up' else 'a close below leans down', ge, che)))
            if rows_:
                c_wtrk = dict(k='t_wtrk', zh='昨天盯的價位，今天怎麼了', en='Yesterday\'s levels, today', nofx=1,
                              dz='%s 頭版列的三個轉折價位，對 %s 的最高 %s、最低 %s、收盤 %s。只有收盤越過才算數，盤中越過又收回不算；價位今天改了會另外寫新值，分得出是價格動了還是線動了。' % (md(pd_), md(N['date']), n0(hi), n0(lo), n0(cl)),
                              de='The three turning levels on the %s front page, against %s\'s high %s, low %s and close %s. Only a close beyond a level counts; an intraday break that closes back does not. If a level moved today, the new value is noted, so price moves and line moves stay apart.' % (md(pd_), md(N['date']), n0(hi), n0(lo), n0(cl)),
                              list=dict(rows=rows_))
    except Exception as _e: print('t_wtrk failed:', _e)
    FU = (N.get('followups') or [])[:6]; FUE = E.get('followups') or []
    SN = dict(open=('追蹤中', 'Open', 'c5', 'pend'), confirmed=('成立', 'Held', 'up', 'ok'), refuted=('不成立', 'Failed', 'dn', 'close'))
    c_fol = dict(k='t_fol', zh='之前的發現，現在怎樣', en='Earlier findings, checked', nofx=1, dz='前幾天記下來的發現，今天回頭看有沒有成立。', de='Findings recorded on earlier days, checked again today.',
      list=dict(rows=[row(x.get('title') or '', en(FUE, i, 'title', x.get('title') or ''), v=SN.get(x.get('status'), SN['open'])[0], ve=SN.get(x.get('status'), SN['open'])[1], col=SN.get(x.get('status'), SN['open'])[2], ic=SN.get(x.get('status'), SN['open'])[3], nz=x.get('say') or '', ne=en(FUE, i, 'say', x.get('say') or '')) for i, x in enumerate(FU)]))
    # ── 跟昨天比（2026-11-25，讀者建議「標出跟昨天比的變化，不只是水位」；deltas.py）：幾個關鍵讀數的日變化，變化大的排前面，每個都說平常算不算大 ──
    import deltas
    DL = deltas.build(L); c_dlt = None
    if DL and DL['rows']:
        MI = lambda v: v.replace('-', '−')
        def dv(x):   # 右邊的變化量
            if x.get('flow'): return MI('%+.1f 億美元' % (x['t'] / 100)), MI('%+.0fM USD' % x['t'])
            if x['unit'] == '%': return MI('%+.1f%%' % x['ch']), MI('%+.1f%%' % x['ch'])
            if x['unit'] == 'pt': return MI('%+.3f 個百分點' % x['ch'] if abs(x['ch']) < .01 else '%+.2f 個百分點' % x['ch']), MI('%+.3f pt' % x['ch'] if abs(x['ch']) < .01 else '%+.2f pt' % x['ch'])
            return ('持平', 'Flat') if not x['ch'] else (MI('%+d' % x['ch']), MI('%+d' % x['ch']))
        LV = [('變化平常', 'An ordinary move'), ('變化偏大', 'A larger move than usual'), ('變化很大', 'A big move')]
        def dz(x):
            r_ = None if x['p'] is None else round(100 - x['p'])   # 2026-12-05 全站查錯：原本會印成「只有 0% 的日子動得比這多」
            q = '' if r_ is None or not x['lvl'] else '（過去一年沒有一天動得比這多）' if x['p'] >= 100 else '（過去一年不到 1% 的日子動得比這多）' if r_ < 1 else '（過去一年只有 %d%% 的日子動得比這多）' % r_
            qe = '' if r_ is None or not x['lvl'] else ' (the biggest move of the past year)' if x['p'] >= 100 else ' (under 1% of days in the past year moved more)' if r_ < 1 else ' (only %d%% of days in the past year moved more)' % r_
            if x.get('flow'):
                yz = ('淨流入' if x['y'] > 0 else '淨流出') + ' %.1f 億美元' % (abs(x['y']) / 100); tz = ('淨流入' if x['t'] > 0 else '淨流出') + ' %.1f 億美元' % (abs(x['t']) / 100)
                tr = ('流出變少' if abs(x['t']) < abs(x['y']) else '流出變多') if x['t'] < 0 and x['y'] < 0 else ('流入變多' if x['t'] > x['y'] else '流入變少') if x['t'] > 0 and x['y'] > 0 else ('從流出轉成流入' if x['t'] > 0 else '從流入轉成流出')
                ye = ('in' if x['y'] > 0 else 'out') + 'flow of $%.0fM' % abs(x['y']); te = ('in' if x['t'] > 0 else 'out') + 'flow of $%.0fM' % abs(x['t'])
                tre = ('smaller outflow' if abs(x['t']) < abs(x['y']) else 'bigger outflow') if x['t'] < 0 and x['y'] < 0 else ('bigger inflow' if x['t'] > x['y'] else 'smaller inflow') if x['t'] > 0 and x['y'] > 0 else ('flipped to inflow' if x['t'] > 0 else 'flipped to outflow')
                return ('%s %s，前一天%s：%s。%s%s。' % (md(x['d']), tz, yz, tr, LV[x['lvl']][0], q)), ('%s: net %s, after a net %s the day before: %s. %s%s.' % (md(x['d']), te, ye, tre, LV[x['lvl']][1], qe))
            if not x['lvl']: return ('昨天 %s → 今天 %s，變化平常。' % (MI(x['fz'](x['y'])), MI(x['fz'](x['t'])))), ('%s yesterday, %s today: an ordinary move.' % (MI(x['fe'](x['y'])), MI(x['fe'](x['t']))))   # 平常的小波動不替它講意思，免得把雜訊講成訊號
            return ('昨天 %s → 今天 %s：%s。%s%s。' % (MI(x['fz'](x['y'])), MI(x['fz'](x['t'])), x['mz'], LV[x['lvl']][0], q)), ('%s yesterday, %s today: %s. %s%s.' % (MI(x['fe'](x['y'])), MI(x['fe'](x['t'])), x['me'], LV[x['lvl']][1], qe))
        big = [x for x in DL['rows'] if x['lvl']]
        c_dlt = dict(k='t_dlt', zh='跟昨天比', en='Since yesterday', nofx=1, wide=1,
          dz='幾個關鍵讀數今天和前一天（%s）比變了多少，變化大的排前面。「平常算不算大」是和這個讀數過去一年每天的變化比；只有變化偏大的才上色：綠是往上、紅是往下，資金費率和未平倉不分好壞用黃色；平常的小波動不用太在意。%s' % (md(DL['d0']), ('今天動得比平常大的是' + '、'.join(x['zh'].split('（')[0] for x in big) + '。') if big else '今天沒有哪一項動得比平常大。'),
          de='How much a few key readings moved since the previous day (%s), biggest moves first. "Usual or not" compares today\'s move with every day of the past year; only larger-than-usual moves are coloured: green up, red down, and yellow for funding and open interest, which are neither good nor bad. Ordinary wiggles are not worth much attention. %s' % (md(DL['d0']), ('Moving more than usual today: ' + ', '.join(x['en'].split(' (')[0] for x in big) + '.') if big else 'Nothing moved more than usual today.'),
          list=dict(rows=[row(x['zh'], x['en'], v=dv(x)[0], ve=dv(x)[1], col='k2' if not x['lvl'] else ('up' if x['ch'] > 0 else 'dn') if x['k'] in ('px', 'etf', 'stab', 'cbp', 'fng') else 'c5', nz=dz(x)[0], ne=dz(x)[1]) for x in DL['rows']]))
    # 2026-12-12 Codex 檢視：手機上「今日發現」在 10,811px 才出現，前面是 8 則新聞和 8 篇研報；影響今天怎麼讀圖卡的事（例如 Upbit 搬錢包）就藏在後面。
    #   改成頭條之後先放今日發現和之前發現的追蹤，再跟昨天比、六個問題，新聞和研報放最後
    # 2026-12-26 產品檢視（使用者「全部都做」）：「今天要留意什麼」原本排在六個問題、市場全景後面，手機要滑到第 7 屏；它是每天最先要看的，移到今日發現後面
    G = [dict(zh='今日發現', en="Today's findings", sz='今天最影響判讀的幾件事，和之前的發現到期了沒有', se="What matters most for today's read, and how earlier findings turned out", charts=[c_find] + ([c_wtrk] if c_wtrk else []) + [c_fol]),
         dict(zh='今天要留意什麼', en='What to watch today', sz='事件和價位、變化、接下來的日子', se='Events and levels, changes and dates ahead', charts=[c_act, c_chg, c_evt])] + \
        ([dict(zh='跟昨天比', en='Since yesterday', sz='幾個關鍵讀數今天變了多少，變化大的排前面', se='How key readings moved since yesterday, biggest first', charts=[c_dlt])] if c_dlt else []) + \
        [dict(zh='六個問題各一句', en='The six questions, one line each', sz='每個問題今天的結論，點進去看證據', se="Today's verdict on each question; open the page for the evidence", charts=qc),
         dict(zh='消息', en='News', sz='新聞和研報', se='News and research', charts=[c_news, c_res])]
    st = N.get('stance') or {}; ste = E.get('stance') or {}; W = N.get('watch') or []; WE = E.get('watch') or []
    brief = dict(edition=N.get('edition'), date=N.get('date'), hz=N.get('headline') or '', he=E.get('headline') or N.get('headline') or '', sz=N.get('summary') or '', se=E.get('summary') or N.get('summary') or '',
                 st=[st.get('label') or '', ste.get('label') or st.get('label') or '', st.get('tone') or 'neutral'], close=close, chg=L['price']['bar']['chg_pct'],
                 watch=[row(w.get('label') or '', en(WE, i, 'label', w.get('label') or ''), v=w.get('value'), f='usd0', nz=w.get('note') or '', ne=en(WE, i, 'note', w.get('note') or '')) for i, w in enumerate(W)])
    return G, brief
