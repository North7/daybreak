# -*- coding: utf-8 -*-
"""FRED 序列怎麼拿（2026-12-20 產品檢視）。

fred.stlouisfed.org/graph/fredgraph.csv 從 2026-12-19 起對程式回 Access Denied（連 5 次每日流程、本機也一樣），
信用利差、恐慌比、全球央行資產負債沒資料，美股對照幾張停在 12/16–12/17。不偽裝瀏覽器去繞，改走三條正規的路，照順序：

  1 有 FRED_API_KEY（環境變數；GitHub secret）→ 官方 API api.stlouisfed.org（免費金鑰，給程式用的正式管道）
  2 原本的 fredgraph.csv（封鎖時有時無：通了就照舊；這次執行被擋過一次，後面的序列就不再試）
  3 Yahoo 有同一個東西的序列 → Yahoo 日線（ideas_1219.yahoo，管線其他地方本來就在用）

回傳的都是和 fredgraph.csv 一樣的文字：第一行 observation_date,<序列代號>，之後每行 日期,數值。呼叫的地方不用改解析。
Yahoo 的對應不是每個都完全同一個定義（美元用 DXY 代替 Fed 的廣義美元指數，只拿來算 30 日相關；匯率是收盤不是中午買入價），
只有 FRED 有的（實質利率、信用利差、聯準會／歐洲／日本央行資產、財政部帳戶、逆回購）沒有金鑰就拿不到，由 collect.py 的沿用機制撐著。
"""
import os, json, subprocess

YAHOO = {'NASDAQCOM': '%5EIXIC', 'NASDAQ100': '%5ENDX', 'SP500': '%5EGSPC', 'VIXCLS': '%5EVIX', 'DGS10': '%5ETNX', 'DTB3': '%5EIRX',
         'DEXKOUS': 'KRW%3DX', 'DEXUSEU': 'EURUSD%3DX', 'DEXJPUS': 'JPY%3DX', 'DEXCHUS': 'CNY%3DX', 'DTWEXBGS': 'DX-Y.NYB'}
API = 'https://api.stlouisfed.org/fred/series/observations?series_id=%s&file_type=json&observation_start=%s&api_key=%s'
GRAPH = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=%s'
USED = {}   # 序列 → 這次用了哪條路（collect.py 寫進 meta，方便看現在靠誰）


def _curl(url, timeout=40):
    return subprocess.run(['curl', '-sS', '--max-time', str(timeout), url], capture_output=True, text=True).stdout


def _text(sid, rows):
    return 'observation_date,%s\n' % sid + '\n'.join('%s,%s' % (d, v) for d, v in rows) + '\n'


def _api(sid, start, key):
    j = json.loads(_curl(API % (sid, start, key)))
    rows = [(o['date'], o['value']) for o in j.get('observations') or [] if o.get('value') not in (None, '', '.')]
    if len(rows) < 5: raise RuntimeError('官方 API 只有 %d 筆' % len(rows))   # 錯誤訊息不帶網址（網址裡有金鑰）
    return rows


def _yahoo(sym, start):
    import ideas_1219   # 管線原本抓 Yahoo 的那支（會重試）
    out = sorted((d, round(v, 4)) for d, v in ideas_1219.yahoo(sym, max(start, '1971-01-01')).items())
    if len(out) < 5: raise RuntimeError('Yahoo 只有 %d 筆' % len(out))
    return out


BLOCKED = [False]   # 這次執行裡 fredgraph.csv 已經被擋過：後面的序列不再試（每次被擋要等 9 秒左右）


def csv(sid, start='1971-01-01'):
    """回傳 fredgraph.csv 樣子的文字；每條路都不行就丟例外（訊息裡是各自的原因）。"""
    why = []
    key = (os.environ.get('FRED_API_KEY') or '').strip()
    if key:
        try:
            rows = _api(sid, start, key); USED[sid] = 'fred-api'; return _text(sid, rows)
        except Exception as e: why.append('官方 API：%s' % str(e)[:60].replace(key, '…'))
    if not BLOCKED[0] or sid not in YAHOO:   # 只有 FRED 有的序列沒有別條路，被擋過也各試一次
        raw = _curl(GRAPH % sid, 20)
        if isinstance(raw, str) and 'DATE' in raw.upper()[:40] and raw.count('\n') > 5:
            USED[sid] = 'fredgraph'; return raw
        if 'Access Denied' in (raw or ''): BLOCKED[0] = True
        why.append('fredgraph.csv 被擋' if 'Access Denied' in (raw or '') else 'fredgraph.csv 沒有回應')
    else: why.append('fredgraph.csv 被擋')
    if sid in YAHOO:
        try:
            rows = _yahoo(YAHOO[sid], start); USED[sid] = 'yahoo'; return _text(sid, rows)
        except Exception as e: why.append('Yahoo：%s' % str(e)[:60])
    raise RuntimeError('FRED %s 拿不到（%s）' % (sid, '；'.join(why)) + ('' if key else '；沒有設 FRED_API_KEY'))
