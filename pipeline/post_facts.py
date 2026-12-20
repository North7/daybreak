"""日報的「位置」兩行與市場階段進度（2026-12-02 建立）：X 日報、分享圖、brief 共用同一份，數字不會各算各的。
使用者 12/02：「現在牛市，但是正在走退回熊市的進度，這個要在圖片體現出來」。
進度照 pipeline/build.py 的市場階段規則（P23）與網站階段卡第一列（pipeline/next/cycle_data.py）：
  牛市：收盤連 30 天在「下降中」的 200 日均線之下才退回熊市（below_falling_run / bear_back.bull_below_falling_run）
  轉換期：收盤連 30 天在上升的 200 日均線之上成為牛市；連 5 天收在均線下退回熊市
  熊市：投降出現過＋收盤站上上升的均線（兩個條件）進入轉換期
用法：from post_facts import stage_progress, facts"""
# 2026-12-20 repo 瘦身：latest.json、data/next*.js、app/index.html 不在 main，放在 site-data 分支；讀之前先確認工作目錄裡有最新的（pipeline/sdata.py）
try:
    import importlib.util as _iu, os as _os
    _sp = _iu.spec_from_file_location('sdata', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', 'pipeline', 'sdata.py'))
    _sd = _iu.module_from_spec(_sp); _sp.loader.exec_module(_sd); _sd.ensure()
except Exception as _e: print('sdata:', _e, file=__import__('sys').stderr)
import datetime as dt

NAMES = {'熊市': ('熊市', 'Bear'), '轉換期': ('熊牛轉換期', 'Transition'), '過渡': ('熊牛轉換期', 'Transition'), '過渡期': ('熊牛轉換期', 'Transition'), '牛市': ('牛市', 'Bull')}


def stage_progress(L):
    """市場階段與往下一階段的進度。回傳 dict：stage、day（牛市第幾天）、n、N、dir（'bear' 往熊、'bull' 往牛）、
    frm／to（進度條兩端的名字，中英）、cap（一句規則與現況，中英）、eta（照現在的走法最快哪天換階段，沒有就 None）。"""
    st = (L.get('cycle') or {}).get('stage') or {}
    if not st.get('stage'): return None
    bd = dt.date.fromisoformat(L['meta']['bar_date'])
    day = (bd - dt.date.fromisoformat(st['since'])).days + 1 if st.get('since') else None
    bb = st.get('bear_back') or {}; ar = st.get('above_rising_run') or 0; br = st.get('below_run') or 0
    eta = lambda left: bd + dt.timedelta(days=left)
    s = st['stage']; o = dict(stage=s, day=day, name=NAMES.get(s, (s, s)))
    if s == '牛市':
        n, N = st.get('below_falling_run') or 0, bb.get('bull_below_falling_run', 30)
        if n:
            e = eta(N - n)
            cz = '收盤在下降的 200 日均線下第 %d 天，滿 %d 天轉熊市，最快 %d/%d' % (n, N, e.month, e.day)
            ce = 'Day %d under a falling 200-day MA; bear at %d, %s at the earliest' % (n, N, f'{e:%b} {e.day}')
        elif br:
            e = None; cz = '收盤已在 200 日均線下 %d 天，均線還在上升，倒數還沒開始' % br; ce = '%d days under the 200-day MA; the MA still rises, no count yet' % br
        else:
            e = None; cz = '收盤在 200 日均線上，倒數沒有開始；收在下降的均線下連 %d 天才轉熊市' % N; ce = 'Above the 200-day MA; %d closes under a falling MA turn it bear' % N
        o.update(n=n, N=N, dir='bear', frm=('牛市', 'Bull'), to=('熊市', 'Bear'), lz='退回熊市的進度', le='Progress back to bear', cz=cz, ce=ce, eta=e)
    elif s in ('轉換期', '過渡', '過渡期'):
        N1, N2 = (st.get('bull_need') or {}).get('run', 30), bb.get('transition_below_run', 5)
        if br and br / N2 >= ar / N1:
            o.update(n=br, N=N2, dir='bear', frm=('轉換期', 'Transition'), to=('熊市', 'Bear'), lz='退回熊市的進度', le='Progress back to bear',
                     cz='收盤連 %d 天在 200 日均線下，滿 %d 天退回熊市' % (br, N2), ce='%d straight closes under the 200-day MA; %d sends it back to bear' % (br, N2), eta=eta(N2 - br))
        else:
            o.update(n=ar, N=N1, dir='bull', frm=('轉換期', 'Transition'), to=('牛市', 'Bull'), lz='成為牛市的進度', le='Progress to bull',
                     cz='收盤連 %d 天在上升的 200 日均線上，滿 %d 天成為牛市' % (ar, N1), ce='%d straight closes above a rising 200-day MA; %d makes it bull' % (ar, N1), eta=eta(N1 - ar) if ar else None)
    else:
        cs = bool(st.get('capitulation_seen')); k = int(cs) + int(bool(ar))
        o.update(n=k, N=2, dir='bull', frm=('熊市', 'Bear'), to=('轉換期', 'Transition'), lz='進入轉換期的條件', le='Conditions for transition',
                 cz='投降%s；收盤%s上升的 200 日均線' % ('出現過' if cs else '還沒出現', '站上' if ar else '還沒站上'),
                 ce='Capitulation %s; the close is %s a rising 200-day MA' % ('seen' if cs else 'not seen yet', 'above' if ar else 'not yet above'), eta=None)
    return o


def etf7(L):
    """ETF 最後 7 個非暫定交易日合計（百萬美元）與最後一天；分享圖與 X 日報共用。"""
    rows = [r for r in (L.get('flows') or {}).get('etf', []) if not r.get('partial')][-7:]
    return (sum(r['musd'] for r in rows), dt.date.fromisoformat(rows[-1]['d'])) if rows else (None, None)


def facts(L, lang='zh'):
    """X 日報的「位置」兩行（照抄進貼文，share.yml 畫圖時也會用同一份覆寫）。"""
    p = stage_progress(L); s7, d7 = etf7(L)
    if lang == 'zh':
        a = '・市場階段：—' if not p else '・市場階段：%s%s，%s %d/%d%s' % (p['name'][0], '（第 %d 天）' % p['day'] if p['stage'] == '牛市' and p['day'] else '', p['lz'], p['n'], p['N'], ' 天' if p['N'] > 2 else '')
        b = '・ETF 7 個交易日（至 %d/%d）：%s' % (d7.month, d7.day, '%s%.2f 億美元' % ('+' if s7 >= 0 else '−', abs(s7) / 100)) if d7 else '・ETF 7 個交易日：—'
    else:
        a = '・Market stage: —' if not p else '・Market stage: %s%s, %s %d/%d' % (p['name'][1], ' (day %d)' % p['day'] if p['stage'] == '牛市' and p['day'] else '', p['le'].lower(), p['n'], p['N'])
        b = '・ETF 7 trading days to %s: %s' % (f'{d7:%b} {d7.day}', '%s$%sM' % ('+' if s7 >= 0 else '−', format(round(abs(s7)), ','))) if d7 else '・ETF 7 trading days: —'
    return [a, b]


if __name__ == '__main__':
    import json, os
    L = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'latest.json')))
    p = stage_progress(L); print({k: v for k, v in p.items()})
    print('\n'.join(facts(L, 'zh') + facts(L, 'en')))
