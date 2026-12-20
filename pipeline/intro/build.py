# -*- coding: utf-8 -*-
"""介紹頁（/intro/）的建置。2026-11-19 新增。
讀首頁已經建好的 data/next.js、data/next-*.js、data/leans.json、data/notes.en.json，寫出：
  data/intro.js     window.DAYBREAK_INTRO：每張圖的表態、資料種類、所屬的頁、中英圖名（讀圖掃描用），加上當期的期數、收盤、頭條、判讀（中英）
  index.html        根目錄（2026-11-20 起根網址就是介紹頁）：pipeline/intro/page.html 換上資料檔的版本號
  intro/index.html 是固定的轉址檔（舊的 /intro/ 連結轉到 /?intro），不在這裡寫
圖的張數、每頁幾張、每種資料幾張都從資料算，不寫死（使用者：「圖的數量可能會一直增加」）。
用法：python3 pipeline/intro/build.py（pipeline/next/build.py 跑完會接著呼叫；失敗不影響首頁）"""
# 2026-12-20 repo 瘦身：latest.json、data/next*.js、app/index.html 不在 main，放在 site-data 分支；讀之前先確認工作目錄裡有最新的（pipeline/sdata.py）
try:
    import importlib.util as _iu, os as _os
    _sp = _iu.spec_from_file_location('sdata', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'pipeline', 'sdata.py'))
    _sd = _iu.module_from_spec(_sp); _sp.loader.exec_module(_sd); _sd.need()
except Exception as _e: print('sdata:', _e, file=__import__('sys').stderr)
import json, glob, os, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
D_ = lambda *p: os.path.join(REPO, 'data', *p)

def ld(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:s.rindex('}') + 1])

NX = ld(D_('next.js'))
PAGES = {c['id']: c['groups'] for c in NX['site']['chapters']}
for f in glob.glob(D_('next-*.js')):
    t = open(f, encoding='utf-8').read()
    PAGES[t[t.index('["') + 2:t.index('"]')]] = json.loads(t[t.index(']=') + 2:].rstrip().rstrip(';'))
ORDER = ['today', 'cycle', 'lv', 'sell', 'buy', 'lev', 'exit']
ORDER = [p for p in ORDER if p in PAGES] + [p for p in PAGES if p not in ORDER]
PGN = {c['id']: [c.get('zh') or c['id'], c.get('en') or c['id']] for c in NX['site']['chapters']}
LEANS = json.load(open(D_('leans.json'), encoding='utf-8')).get('today', {})
try:
    EN = json.load(open(D_('notes.en.json'), encoding='utf-8'))
except Exception:
    EN = {}
if EN.get('date') != NX.get('date'):   # 英文判讀還沒跟上這一期時不要拿上一期的
    EN = {}

# 六種資料：先看資料來源的字，再看所在的頁（介紹頁用的粗分，不影響首頁）
LAY = [('鏈上', 'On-chain'), ('價格結構', 'Price structure'), ('衍生品', 'Derivatives'), ('資金流', 'Flows'), ('宏觀情緒', 'Macro & sentiment'), ('綜合', 'Composite')]
KW = [(2, ['Coinalyze', 'Deribit', 'OKX', 'Bitfinex', 'Hyperliquid', '買權', '年化', '資金費率', '未平倉']),
      (3, ['Coinbase', 'CoinMarketCap', 'DefiLlama', 'CFTC', 'Upbit', '財政部', '表觀需求', 'ETF', '穩定幣']),
      (4, ['FRED', 'alternative.me', 'Wikimedia', '恐懼', '利率']),
      (1, ['Kraken', '統一收盤', '交易所', '收盤價', '均線', '冪律']),
      (0, ['Bitview', 'CheckOnChain', 'CoinMetrics', 'bitcoin-data', 'mempool', 'HODL', 'MVRV', '持有者'])]
DEF = {'cycle': 0, 'lv': 1, 'sell': 0, 'buy': 3, 'lev': 2, 'exit': 1, 'today': 5}

def layer(pid, c):
    if pid == 'today':
        return 5
    txt = (c.get('src') or '') + ' ' + c.get('zh', '')
    for li, ws in KW:
        if any(w in txt for w in ws):
            return li
    return DEF.get(pid, 0)

CH, NM = [], []
for pid in ORDER:
    for g in PAGES[pid]:
        for c in g['charts']:
            # 第 5 欄：「今天」頁的六個問題各自對應哪一頁（第 02 段讀完那一頁的圖就點亮它），其他圖是 -1
            go = ORDER.index(c['go']) if pid == 'today' and c.get('go') in ORDER else -1
            # 第 6 欄：算不算「一張圖」：和網站「找圖」同一個標準（2026-12-04 使用者：「找圖的全部顯示只有128個圖，首頁介紹先說有144個圖」→「統一成 128」）：
            # 「今天」頁的問題卡和文字卡、出場模擬器、跳頁卡、今天沒資料的不算；動畫照樣畫它們（綜合那一層），但張數和表態統計只算圖
            real = int(pid != 'today' and not (c.get('na') or c.get('sim') or c.get('go')))
            CH.append([c['k'], LEANS.get(c['k'], ''), layer(pid, c), ORDER.index(pid), go, real])
            NM.append([c.get('zh') or c['k'], c.get('en') or c.get('zh') or c['k']])

st = NX.get('stance') or {}
OUT = {
    'date': NX['date'], 'issue': NX.get('issue'), 'close': NX.get('price'), 'n': len(CH), 'nc': sum(c[5] for c in CH),
    'head': [NX.get('headline') or '', EN.get('headline') or ''],
    'stance': [st.get('short') or st.get('label') or '', (EN.get('stance') or {}).get('short') or (EN.get('stance') or {}).get('label') or ''],
    'lay': LAY, 'pg': ORDER, 'pgn': [PGN.get(p, [p, p]) for p in ORDER], 'ch': CH, 'nm': NM,
}
js = 'window.DAYBREAK_INTRO=' + json.dumps(OUT, ensure_ascii=False, separators=(',', ':')) + ';\n'
open(D_('intro.js'), 'w', encoding='utf-8').write(js)
ver = hashlib.sha1(js.encode('utf-8')).hexdigest()[:10]
page = open(os.path.join(HERE, 'page.html'), encoding='utf-8').read()
assert page.count('data/intro.js?v=__V__') == 1
assert page.count('hans.js?v=__HV__') == 1   # 2026-11-25 簡體轉換器（assets/hans.js）的版本號
try: hv = hashlib.sha1(open(os.path.join(REPO, 'assets', 'hans.js'), 'rb').read()).hexdigest()[:10]
except Exception: hv = 'x'
open(os.path.join(REPO, 'index.html'), 'w', encoding='utf-8').write(page.replace('data/intro.js?v=__V__', 'data/intro.js?v=' + ver).replace('hans.js?v=__HV__', 'hans.js?v=' + hv))
print('wrote data/intro.js', len(js), 'bytes;', len(CH), 'cards,', OUT['nc'], 'charts; index.html v=' + ver)
