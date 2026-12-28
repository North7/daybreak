#!/usr/bin/env python3
"""檢查當期 data/notes.json／notes.en.json 是否符合 docs/CLAUDE_DAILY.md 的格式與長度規則（2026-10-21 建立）。
2026-10-21 自我檢查發現：事件表連 7 期缺 CPI、摘要寫到 4–6 句、頭條 76–107 字、制式提醒句每期約 20 次，都是規則有寫但沒人檢查。
用法（在倉庫根目錄）：python3 pipeline/notes_lint.py   # 有問題會列出並以非零結束
2026-10-23：加查 findings／followups（發現與追蹤），上一期從 data/archive/ 讀
2026-11-09：加查「說重點」的固定說法與中文常用名（使用者要日報照運營長文的寫法；詞表取自 daybreak-ops/ops/replies/check.py 的 AI_WORDS、EN_NAMES）
2026-11-09：加查去 AI 味第二輪（運營 voice.md 同名一節；lieflat 人類 vs AI 配對實測、Wikipedia「Signs of AI writing」）：套話直接擋，句型與口頭禪只提醒（△，不影響結束碼）"""
# 2026-12-20 repo 瘦身：latest.json、data/next*.js、app/index.html 不在 main，放在 site-data 分支；讀之前先確認工作目錄裡有最新的（pipeline/sdata.py）
try:
    import importlib.util as _iu, os as _os
    _sp = _iu.spec_from_file_location('sdata', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', 'pipeline', 'sdata.py'))
    _sd = _iu.module_from_spec(_sp); _sp.loader.exec_module(_sd); _sd.ensure()
except Exception as _e: print('sdata:', _e, file=__import__('sys').stderr)
import json, os, re, sys, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CJK = re.compile(r'[一-鿿]')
HEAD_ZH, HEAD_EN, SUM_ZH, SUM_EN = 60, 150, 180, 480   # 頭條與摘要的字數上限（字元）
DETAIL_MIN = 300   # 2026-12-02 X 日報詳細解讀最少字數（不含空白）
SUM_LAB_ZH = ((r'短線[^：，。、]{1,8}：', '短線偏X：'), (r'長線[^：，。、]{1,8}：', '長線偏X：'), (r'轉折點：', '轉折點：'))   # 2026-12-02 日報三層
SUM_LAB_EN = (r'^\s*Short[- ]term [^:.]{1,30}:', r'(^|[.!?]\s+)Long[- ]term [^:.]{1,30}:', r'(^|[.!?]\s+)Turning point:')
# 2026-12-26 產品檢視（使用者「全部都做」）：摘要多一句「中線偏X：」，stance.label 固定寫「短線X・中線Y・長線Z」。從這一天的收盤版起要求；之前的期數照舊三句
MID_FROM = '2026-12-26'; SUM_ZH4, SUM_EN4 = 240, 640
SUM_LAB_ZH4 = (SUM_LAB_ZH[0], (r'中線[^：，。、]{1,8}：', '中線偏X：'), SUM_LAB_ZH[1], SUM_LAB_ZH[2])
SUM_LAB_EN4 = (SUM_LAB_EN[0], r'(^|[.!?]\s+)(?:Mid|Medium)[- ]term [^:.]{1,30}:', SUM_LAB_EN[1], SUM_LAB_EN[2])
STANCE_ZH = re.compile(r'短線(偏多|偏空|中性)・中線(偏多|偏空|中性)・長線(偏多|偏空|中性)')
STANCE_EN = re.compile(r'Short-term (bullish|bearish|neutral) · Mid-term (bullish|bearish|neutral) · Long-term (bullish|bearish|neutral)')
has_mid = lambda n: (n.get('date') or '') >= MID_FROM


def stance_check(n, en=None):
    """2026-12-26 起：stance.label 只寫三個期限的方向，而且和摘要三句標籤的方向一致（網站的立場紀錄、週報靠它認方向）。回傳要修的清單"""
    if not has_mid(n): return []
    bad = []; lab = (n.get('stance') or {}).get('label') or ''; m = STANCE_ZH.fullmatch(lab.strip())
    if not m: return ['stance.label「%s」要寫成「短線X・中線Y・長線Z」（X／Y／Z 是 偏多／偏空／中性，不加理由），見 CLAUDE_DAILY.md「日報三層」' % lab]
    for k, v in zip(('短線', '中線', '長線'), m.groups()):
        q = re.search(k + r'([^：，。、]{1,8})：', n.get('summary') or '')
        if q and v not in q.group(1): bad.append('stance.label 寫%s%s，摘要的標籤是「%s%s：」，兩邊方向要一致' % (k, v, k, q.group(1)))
    if en is not None:
        le = (en.get('stance') or {}).get('label') or ''; me = STANCE_EN.fullmatch(le.strip())
        if not me: bad.append('英文 stance.label「%s」要寫成 "Short-term X · Mid-term Y · Long-term Z"（bullish／bearish／neutral）' % le)
        elif tuple({'偏多': 'bullish', '偏空': 'bearish', '中性': 'neutral'}[v] for v in m.groups()) != me.groups(): bad.append('英文 stance.label 的方向和中文不同')
    return bad
BOILER = ('只作讀值', '不改變', '不是框架條件', '不碰')   # 制式提醒句；news[].read 本來就要寫影不影響週期，不算在內
BOILER_MAX = 4
F_KEYS = ('id', 'title', 'module', 'signals', 'confidence', 'lean', 'lean_why', 'what', 'why', 'alt', 'history', 'so', 'next', 'check')   # 2026-10-23 發現與追蹤
F_TITLE_ZH, F_TITLE_EN = 30, 90
STATUS = ('open', 'confirmed', 'refuted', 'expired')
# 2026-11-09 說重點：結論講成市場的事實、兩種走法直接講，不寫「看錯／照舊走／找不到誰／看了一圈」（見 docs/CLAUDE_DAILY.md 寫作規則）
VAGUE = re.compile(r'看錯|照舊走|照舊在走|不一定照舊|找不到誰|找不到有誰|看了一圈|我找不到|我沒找到|could be wrong|I\'m wrong|I was wrong|nobody I can find|I can\'t find any', re.I)
EN_NAMES = {'比特幣': 'BTC', '以太坊': 'ETH', '以太幣': 'ETH', '那斯達克': 'Nasdaq', '納斯達克': 'Nasdaq', '標普': 'S&P 500', '輝達': 'Nvidia', '英偉達': 'Nvidia',
            '微策略': 'Strategy', '幣安': 'Binance', '貝萊德': 'BlackRock', '富達': 'Fidelity', '灰度': 'Grayscale'}   # 中文版有英文常用名的直接用英文（hashtag 不算）
EN_NAME = re.compile(r'(?<!#)(' + '|'.join(EN_NAMES) + ')')
SKIP = ('.url', '.source', '.cat', '.time')   # 新聞的網址、來源名、分類、時間不檢查
# 2026-11-09 去 AI 味第二輪（見 docs/CLAUDE_DAILY.md「去 AI 味」），一出現就擋。新聞標題是轉述別家的標題，不算
AIW = (('泛指來源：說是誰（「X 上這兩天好幾則」、資料商名），或刪掉直接講正確解讀；別人的說法用「」框起來',
        re.compile(r"很多人說|不少人說|大家都說|(?<![沒没])有人說|市場普遍|普遍認為|不少人認為|很多人認為|\b(lots of people|(?<!how )many people|some (people )?say)\b", re.I)),
       ('書面填充詞／淺層分析尾句：刪掉直接講；尾句寫具體後果，沒有後果就刪',
        re.compile(r"某種程度|一定程度上|本質上|換句話說|不難發現|毋庸置疑|顯而易見|值得注意的是|凸顯|彰顯|體現了|反映了[^，。；]{0,16}的重要性|\b(the reality is|to be clear|let's be (clear|honest)|at the end of the day|bottom line|in other words|key takeaway|game.?changers?)\b", re.I)),
       ('固定收尾句：樣本小、外推寫進引用數字的那一句（「2012 年以來才 3 次」「照近 30 天的速度直線外推」），不另起一句',
        re.compile(r"只能當個?(參考|背景)|有變化再更新|\b(not a forecast|only as background|background only)\b", re.I)))
# 只提醒：一則解讀（一版、一則 finding……）裡出現第二次才算
FOCUS = re.compile(r"分辨的方法是|要盯的是|要看的是|要注意的是|關鍵在於|關鍵是|的原因是|真正的(問題|差別|重點)是|What(?:'s| is) (?:missing|different|new|changed|interesting) is|The (?:tell|catch|difference|problem|key|short version) is", re.I)
CONTRAST = re.compile(r"不是[^，。？\n]{1,24}[，,、 ]?(而)?是|不等於|\bnot (just |only )?an? [^,.]{1,30}, (but )?|, not an? |isn't [^,.]{1,30}[,.] it's|rather than", re.I)
PET = {'比較像': 2, '真的': 3, '其實': 3, '我覺得': 3, 'to me': 2, 'though': 2}   # 一天全部解讀加起來的上限
# 2026-11-17 使用者：「頭版不能直接寫要避險，這屬於交易指令了」「頭版是要對外的，網站內有提示沒問題，但是對外宣傳不能直接有交易指令」。
# 頭版＝頭條（分享圖也用它）、摘要、stance、三個價位（watch）：只講市場的事實和距離，不寫買賣動作。網站裡的各版判讀、出場頁照舊可以寫框架提示
FRONT = ('.headline', '.summary', '.stance.label', '.stance.short', '.watch.label', '.watch.note')
TRADE = re.compile(r"分批(買|賣|進|出|布局|佈局|獲利)|留(點|些)?現金|避險|減倉|減碼|補回(?!來)|清倉|建倉|抄底|停損|止損|該賣|該買|就賣|就買|賣出\s?\d|賣\s?\d+(\.\d+)?\s?%|減\s?\d+(\.\d+)?\s?%|照做|出場(?!框架|頁)|依框架|"
                   r"\b(hedg(e|es|ed|ing)|de-?risk(ing)?|trim(ming)?|scale (in|out)|buy(ing)?[- ]back|add(ing)? back|sell \d+(\.\d+)?%|cut \d+(\.\d+)?%|take profits?|stop[- ]loss|per the plan)\b", re.I)
# 2026-12-26 使用者：「今天要做什麼」改成只講要留意什麼。actions 只剩 watch／dont／flip，不寫動作也不寫出場框架。
#   「避險」「補回」在這裡常是在講市場（避險需求、空單被迫補回），不擋；框架的寫法都帶「框架」兩個字，由 ACT_EXTRA 抓
ACT_KIND = ('watch', 'dont', 'flip')
ACT_EXTRA = re.compile(r"框架|出場梯子|價格階梯|今天不動|不用動|不動作|\b(frameworks?|exit (ladder|plan)|price ladder|no action|do nothing|stay put)\b", re.I)
ACT_MARKET = re.compile(r"避險|補回|hedg|buy(ing)?[- ]back", re.I)


def act_check(n, en=None):
    out = []
    for doc, tag in ((n, ''), (en, '英文版')):
        for i, a in enumerate((doc or {}).get('actions') or []):
            if a.get('kind') not in ACT_KIND: out.append(f'{tag}actions[{i}] 的 kind「{a.get("kind")}」不能用：只有 watch 要盯、dont 別誤讀、flip 會改看法（「今天要留意什麼」不寫該做什麼）')
            t = (a.get('head') or '') + ' ' + (a.get('text') or '')
            ws = {m.group(0) for m in ACT_EXTRA.finditer(t)} | {m.group(0) for m in TRADE.finditer(t) if not ACT_MARKET.match(m.group(0))}
            if ws: out.append(f'{tag}actions[{i}] 寫了動作或出場框架「{"」「".join(sorted(ws))}」：這一區只講要留意什麼，框架寫在 exit 版')
    if en is not None and [a.get('kind') for a in n.get('actions') or []] != [a.get('kind') for a in en.get('actions') or []]: out.append('actions 中英文的項數或順序對不上')
    return out


# 2026-11-17 使用者：「今日判讀…需要的是綜合所有數據後的判讀，需要有觀點」：頭條或摘要要有一個表態的詞
VIEW_ZH = re.compile(r"偏多|偏空|看多|看空|中性|偏強|偏弱|轉強|轉弱|築底|見底|見頂|過熱|出清|便宜|偏貴|短空|長多|短多|長空")
VIEW_EN = re.compile(r"\b(bullish|bearish|neutral|cheap|expensive|overheated|bottoming|topping|washed out|leans? (up|down))\b", re.I)
# 2026-12-08 使用者：「現在的日報總結總感覺看不太懂，講的不是很清晰」。頭條和摘要是給一般讀者的：指標名、交易行話不能直接當主詞，
#   要嘛換成白話（誰在做什麼），要嘛放進括號當附註（「價格已經跌到全市場平均成本以下（MVRV 0.92）」）。括號外出現就擋。
JARGON_ZH = (('資金費率', '做多的人付給做空的人的費用'), ('吃單', '用市價買／賣的人'), ('主動買', '用市價買的人'), ('主動賣', '用市價賣的人'), ('未平倉', '合約裡押著的部位'),
             ('永續', '借錢押漲跌的合約'), ('合約這一邊', '借錢押漲跌的人'), ('基差', '期貨比現貨貴多少'), ('逆價差', '期貨比現貨便宜'), ('正價差', '期貨比現貨貴'),
             ('賣權', '買來防跌的保險'), ('買權', '押漲的選擇權'), ('籌碼', '一大批人的買進成本'), ('套牢', '買在上面、現在賠錢'),
             ('MVRV', '價格對全市場平均成本'), ('Puell', '礦工收入對過去一年平均'), ('SOPR', '賣出的人賺還是賠'), ('NUPL', '帳面賺賠佔市值多少'), ('URPD', '各價位買進成本的分布'),
             ('AVIV', '價格對活躍投資人成本'), ('VDD', '放久的幣動得多不多'), ('CVDD', '歷次熊底的長期地板'), ('Gamma', '做市商避險的方向'), ('Tidemark', '外部的週期模型'))
JARGON_SOFT = ('強平', '清算帶', '獲利供給', '已實現價格', '已實現虧損', '持有者成本')
COND_ZH = re.compile(r'才算數?|才能確認|才是真的|才算是|要等到')   # 2026-12-08 條件句只放轉折點
AHEAD_ZH = re.compile(r'會|大概|多半|可能|恐怕|很難|走不遠|撐不久|撐不住|守不住|守得住|還沒(走完|結束|到底|見底|出清|完)|見底|築底|見頂|離底|底部|再跌|再漲|續跌|續漲|止跌|止穩|偏多|偏空|看多|看空|轉強|轉弱|偏強|偏弱|延續|結束|沒變|不變|還在|仍在|依舊')   # 頭條第一段要往前看：方向、強弱或判斷沒變
SURE_ZH = re.compile(r'很可能|多半|大概|可能|還說不準|說不準|幾乎|八成|不確定|把握|\d+ ?次裡|\d+ ?張(圖)?(裡|有|偏)|\d+ ?件(事)?(裡|有|偏)|明顯|強烈')   # 短線、長線兩句要說有多確定
SAME_ZH = re.compile(r'沒變|不變|還是|還在|仍|依舊|又|再|更|第一次|開始|鬆動|減弱|變小|變大|加強')   # 立場和上一期一樣：頭條第一段說判斷沒變或更強／更弱
VAGUE_ZH = ('換手', '接手', '這一邊', '那一邊', '這層', '那層', '撐著', '牆', '後勁', '承接')   # 抽象的比喻：讀者要自己猜指的是誰、在做什麼；寫成具體的人和動作（「沒有新買家」「買的人用市價買了多少」）   # 只提醒：第一次出現要讓人看得懂（轉折點的價位名稱可以用正式說法，但要接著說站上／跌破代表什麼）
JARGON_EN = re.compile(r"\b(funding( rate)?|takers?|open interest|perps?|basis|backwardation|contango|MVRV|Puell|SOPR|NUPL|URPD|AVIV|VDD|CVDD|gamma|Tidemark)\b", re.I)
PAREN = re.compile(r'（[^（）]*）|\([^()]*\)')
EVENTS = {'CPI': 'CPI', 'FOMC': 'FOMC', '非農': '非農', '難度調整': '難度', 'Deribit 到期': 'Deribit', '月底路徑重估': '路徑'}


def texts(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items(): yield from texts(v, path + '.' + k)
    elif isinstance(o, list):
        for v in o: yield from texts(v, path)
    elif isinstance(o, str): yield path, o


def _get(o, path):
    for k in path.split('.'):
        if not isinstance(o, dict) or k not in o: return None
        o = o[k]
    return o


def units(doc):
    """一則解讀＝一個單位：頭條＋摘要、各版（lead＋points）、各則 finding、各則 action／change／followup、新聞解讀。"""
    yield '頭條摘要', [doc.get('headline', ''), doc.get('summary', '')]
    for m, v in (doc.get('modules') or {}).items(): yield f'modules.{m}', [v.get('lead', '')] + list(v.get('points') or [])
    for f in doc.get('findings') or []: yield f'finding {f.get("id")}', [f.get(k) for k in ('title', 'what', 'why', 'alt', 'history', 'so', 'next', 'lean_why') if isinstance(f.get(k), str)]
    for i, a in enumerate(doc.get('actions') or []): yield f'actions[{i}]', [a.get('text', '')]; yield f'actions[{i}].head', [a.get('head', '')]
    for i, c in enumerate(doc.get('changes') or []): yield f'changes[{i}]', [c.get('title', ''), c.get('say', '')]
    for f in doc.get('followups') or []: yield f'followup {f.get("id")}', [f.get('say', '')]
    for i, x in enumerate(doc.get('news') or []): yield f'news[{i}]', [x.get('read', '')]


def _sents(t, zh):
    return [x.strip() for x in (re.split(r'(?<=[。！？；])|\n', t) if zh else re.split(r'(?<=[.!?;])\s+|\n', t)) if x and x.strip()]


def _tail(t):   # 收尾句比對用：去掉標點與空白
    return re.sub(r'[\W_]', '', t)


def lint_voice(doc, zh, prev=None):
    """去 AI 味第二輪（2026-11-09）。回傳 (要修, 提醒)。不抓精確數字、序數、設問、「這意味著」、被動句、段首連接詞（實測不是 AI 味）。"""
    bad, warn, tag = [], [], '' if zh else '英文版'
    for why, rx in AIW:
        hit = {}
        for p, t in texts(doc):
            if p.endswith(SKIP) or p.endswith('news.title'): continue
            for m in rx.finditer(t): hit.setdefault(m.group(0), set()).add(p)
        for w, ps in hit.items(): bad.append(f'{tag}有「{w}」（{"、".join(sorted(ps)[:3])}）：{why}')
    U = list(units(doc)); allt = '\n'.join(t for _, ts in U for t in ts if t)
    for lab, ts in U:
        body = '\n'.join(t for t in ts if t)
        f = [m.group(0) for m in FOCUS.finditer(body)]
        if len(f) > 1: warn.append(f'{tag}{lab} 焦點後置 {len(f)} 處（{"／".join(f)}）：直接講後面那件事，一則最多一次')
        c = len(CONTRAST.findall(body))
        if c > 1: warn.append(f'{tag}{lab}「不是 X，是 Y」對比句 {c} 處：一則最多 1 處')
    pets = []
    for w, mx in PET.items():
        if w[0].isascii() == zh: continue
        k = len(re.findall(r'\bthough(?=[,.;!?]|$)' if w == 'though' else (r'\b' + re.escape(w) + r'\b' if w[0].isascii() else re.escape(w)), allt, re.I | re.M))
        if k > mx: pets.append(f'{w} {k} 次（上限 {mx}）')
    if pets: warn.append(f'{tag}口頭禪：' + '、'.join(pets) + '，判斷詞換著用（就是／應該是／看起來像／多半；looks like／my guess is／probably）')
    if zh:   # 2026-11-17 使用者：「以後幾成這種表達方式都換成百分數表達方式」（長文、回覆、推薦圖表、圖上的字都一樣）
        ch = sorted({m.group(0) for m in re.finditer(r'[一兩二三四五六七八九半幾]成(?=[以左上下的在多少內時，。、；）\s]|$)', allt)})
        if ch: warn.append(f'{tag}用了「{"、".join(ch)}」：幾成一律寫成百分數（一成→10%、兩成→20%）')
        tm = sorted({m.group(0) for m in re.finditer(r'(?<![已未])實現(獲利|虧損|市值|價格|損益)|淨認賠|認賠分界線', allt)})   # 2026-11-27 使用者：指標名照業界正式說法
        if tm: warn.append(f'{tag}用了「{"、".join(tm)}」：指標名照業界正式說法，「已實現」是固定前綴（已實現虧損、淨已實現損益），「認賠」不當指標名（pipeline/next/WRITING.md 第 0 節）')
    ss = [x for _, ts in U for t in ts if t for x in _sents(t, zh)]
    so = sum(1 for x in ss if re.match(r'所以' if zh else r'So\b', x))
    if so > 4: warn.append(f'{tag}「{"所以" if zh else "So"}」開頭的句子 {so} 句：一天最多三四次，結論已經在前面')
    punch, tails = [], {}
    for lab, ts in U:   # 新聞解讀照規則要寫影不影響週期、action 的 head 是狀態列，這兩種不算收尾句；用數字或細節收的也不算
        if lab.startswith('news') or lab.endswith('.head'): continue
        for t in ts:
            s_ = _sents(t or '', zh)
            if not s_ or re.search(r'\d', s_[-1]): continue
            if len(s_) >= 2 and len(_tail(s_[-1]) if zh else s_[-1]) <= (8 if zh else 25): punch.append(f'{lab}「{s_[-1]}」')
            if len(_tail(s_[-1])) >= 6: tails.setdefault(_tail(s_[-1]), []).append(lab)
    if len(punch) > 2: warn.append(f'{tag}短句收尾 {len(punch)} 處（{"；".join(punch[:4])}）：一天一兩處就好，其他用數字或細節收')
    rep = [f'「{k[:16]}」×{len(v)}' for k, v in tails.items() if len(v) >= 3]
    if rep: warn.append(f'{tag}同一句收尾用了好幾次：{"、".join(rep)}：每則解讀都同一句型收尾就是模板')
    if prev:
        pt = {_tail(_sents(t, zh)[-1]) for lab, ts in units(prev) if not (lab.startswith('news') or lab.endswith('.head')) for t in ts if t and _sents(t, zh)}
        same = sorted({k for k in tails if k in pt})
        if same: warn.append(f'{tag}和上一期用同一句收尾：{"、".join("「" + k[:16] + "」" for k in same[:3])}：固定收尾句不要每天一樣')
    return bad, warn


def lint_findings(n, en, L, prev):
    """findings／followups（2026-10-23）：欄位齊全、標題是結論長度、check 的 path 在 latest.json 是數字、signals id 存在；
    上一期每則 finding 與上一期 open 的 followup，這期都要有一筆 followup。"""
    bad = []; fs = n.get('findings')
    if fs is None: return ['缺 findings（沒有值得寫的發現就給空陣列 []）']
    if len(fs) > 3: bad.append(f'findings {len(fs)} 則，上限 3')
    sg = (L or {}).get('signals') or {}; known = {x['id'] for x in sg.get('items') or []} | set(sg.get('more') or [])
    ids = [f.get('id') for f in fs]
    if len(set(ids)) != len(ids): bad.append('findings 的 id 重複')
    for f in fs:
        fid = f.get('id') or '?'
        miss = [k for k in F_KEYS if f.get(k) in (None, '') and k != 'signals']
        if miss: bad.append(f'finding {fid} 缺欄位：{"、".join(miss)}')
        if not str(fid).startswith(n.get('date', '') + '-'): bad.append(f'finding id {fid} 應為 {n.get("date")}-序號')
        if len(f.get('title', '')) > F_TITLE_ZH: bad.append(f'finding {fid} 標題 {len(f.get("title", ""))} 字，上限 {F_TITLE_ZH}')
        if f.get('confidence') not in ('high', 'medium', 'low'): bad.append(f'finding {fid} confidence 要是 high／medium／low')
        if f.get('lean') not in ('bull', 'bear', 'neutral'): bad.append(f'finding {fid} lean 要是 bull／bear／neutral')
        unk = [x for x in f.get('signals') or [] if x not in known]
        if unk: bad.append(f'finding {fid} 引用了 signals 沒有的 id：{unk}')
        if not f.get('signals') and len(f.get('why', '')) < 40: bad.append(f'finding {fid} 沒有引用 signal，why 要寫明依據')
        bad += [f'finding {fid} {x}' for x in _check_ok(f.get('check'), L, n.get('date'), need=True)]
    pf = [f['id'] for f in (prev or {}).get('findings') or [] if f.get('id')] + [f['id'] for f in (prev or {}).get('followups') or [] if f.get('status') == 'open' and f.get('id')]
    fu = n.get('followups') or []; have = {f.get('id') for f in fu}
    miss = [x for x in pf if x not in have]
    if miss: bad.append(f'followups 缺上一期的：{miss}（每則上期 finding 與 open 的追蹤都要列一筆）')
    # 2026-11-19：文字裡不寫原始代號（「和 2026-11-16-1 同一組條件」讀者看不懂），寫「11/16 第一則發現」或直接寫那則的結論；id、since 欄位不算
    for doc, tag in ((n, ''), (en or {}, '英文版 ')):
        for p, t in texts({k: v for k, v in doc.items() if k in ('findings', 'followups', 'summary', 'headline', 'actions', 'changes', 'modules', 'cards')}):
            if p.endswith(('.id', '.since')): continue
            for m in re.finditer(r'(?<![\d-])20\d\d-\d\d-\d\d-\d{1,2}(?![\d-])', t): bad.append(f'{tag}{p} 寫了原始代號 {m.group(0)}：改寫成「{int(m.group(0)[5:7])}/{int(m.group(0)[8:10])} 第 {int(m.group(0)[11:])} 則發現」或直接寫那則的結論')
    for f in fu:
        if f.get('status') not in STATUS: bad.append(f'followup {f.get("id")} status 要是 {"／".join(STATUS)}')
        if not f.get('say'): bad.append(f'followup {f.get("id")} 缺 say')
        if f.get('status') == 'open': bad += [f'followup {f.get("id")} {x}' for x in _check_ok(f.get('check'), L, n.get('date'), need=False)]
    if en is not None:
        if [f.get('id') for f in en.get('findings') or []] != ids: bad.append('英文版 findings 的 id／順序和中文版不同')
        if [f.get('id') for f in en.get('followups') or []] != [f.get('id') for f in fu]: bad.append('英文版 followups 和中文版不同')
        if [f.get('lean') for f in en.get('findings') or []] != [f.get('lean') for f in fs]: bad.append('英文版 findings 的 lean 和中文版不同')
        if [json.dumps([(c.get('path'), c.get('op'), c.get('value')) for c in _cl(f.get('check'))]) for f in en.get('findings') or []] != [json.dumps([(c.get('path'), c.get('op'), c.get('value')) for c in _cl(f.get('check'))]) for f in fs]:
            bad.append('英文版 findings 的 check 和中文版不同')
        for f in en.get('findings') or []:
            if len(f.get('title', '')) > F_TITLE_EN: bad.append(f'英文 finding {f.get("id")} 標題超過 {F_TITLE_EN} 字元')
    return bad


def _cl(ck): return [ck] if isinstance(ck, dict) else list(ck or [])


def _check_ok(ck, L, date, need):
    cs = _cl(ck); bad = []
    if need and not 1 <= len(cs) <= 2: bad.append(f'check 要 1–2 個，現在 {len(cs)} 個')
    for c in cs:
        v = _get(L or {}, c.get('path', ''))
        if not isinstance(v, (int, float)) or isinstance(v, bool): bad.append(f'check path {c.get("path")} 在 latest.json 不是數字')
        if c.get('op') not in ('<', '<=', '>', '>='): bad.append(f'check op {c.get("op")} 要是 < <= > >=')
        if not isinstance(c.get('value'), (int, float)): bad.append('check value 要是數字')
        if c.get('means') not in ('confirm', 'refute'): bad.append('check means 要是 confirm 或 refute')
        if not c.get('by') or (date and c['by'] < date): bad.append(f'check by（期限）{c.get("by")} 要是今天或之後的日期')
    return bad


def lint_plain(n, en):
    """2026-12-08 白話（使用者：「現在的日報總結總感覺看不太懂，講的不是很清晰」）。回傳 (要修, 提醒)。
    行話不放在括號外；短線、長線兩句第一個逗號前先講白話結論、不放數字；英文版的行話只提醒"""
    bad, warn = [], []
    h, s = n.get('headline', ''), n.get('summary', ''); sents = [x for x in re.split(r'[。！？]', s) if x.strip()]
    for nm, t in (('頭條', h), ('摘要', s)):
        bare = PAREN.sub('', t)
        hit = [(w, g) for w, g in JARGON_ZH if w in bare]
        if hit: bad.append(f'{nm}有沒解釋的行話：' + '、'.join(f'「{w}」→ 寫成「{g}」' for w, g in hit) + '；指標名要用就放進括號當附註，見 CLAUDE_DAILY.md「頭版要讓一般讀者看得懂」')
    LB = SUM_LAB_ZH4 if has_mid(n) else SUM_LAB_ZH; NS = len(LB) - 1   # 帶方向的句數：2026-12-26 起 3 句（短線、中線、長線），之前 2 句
    for i in range(NS):
        if len(sents) > i:
            body_ = PAREN.sub('', re.sub(LB[i][0], '', sents[i].strip(), count=1)); first = re.split(r'[，；,]', body_)[0]
            if re.search(r'\d', first) and any(w in first for w, _ in JARGON_ZH): bad.append(f'摘要第 {i + 1} 句一開頭就是指標名加數字（「{first[:24]}」）：先用白話講結論（「這兩天的上漲沒有真買盤」），指標和數字放後面或括號裡')
            elif re.search(r'\d', first): warn.append(f'摘要第 {i + 1} 句第一個逗號前就有數字（「{first[:24]}」）：如果是讀者一看就懂的事實（「ETF 連 10 個交易日流出」）可以留；是指標讀數就先講它代表什麼')
    soft = [w for w in JARGON_SOFT if w in PAREN.sub('', h + s)]
    if soft: warn.append('頭條／摘要用了「' + '」「'.join(soft) + '」：第一次出現時讀者看得懂嗎？轉折點的價位名可以用正式說法，但要接著寫站上／跌破對市場代表什麼')
    lead = re.split(r'[：:]', h)[0]
    if COND_ZH.search(h): bad.append(f'頭條有條件句「{COND_ZH.search(h).group(0)}」：「站回 X 才算數」是轉折點的工作，頭條直接講接下來偏漲還是偏跌、有多強（見 CLAUDE_DAILY.md「今日判讀要有觀點」）')
    if not AHEAD_ZH.search(lead): bad.append(f'頭條第一段「{lead[:30]}」沒有往前看：先講接下來偏漲還是偏跌、有多強（「這波反彈大概走不遠」「跌勢還沒走完」），機制和數字放冒號後面')
    for i, nm in enumerate(('短線', '中線', '長線') if has_mid(n) else ('短線', '長線')):
        if len(sents) > i:
            t_ = sents[i]
            if COND_ZH.search(t_): warn.append(f'摘要{nm}那句有條件句「{COND_ZH.search(t_).group(0)}」：條件放轉折點，{nm}這句直接講判斷')
            if not SURE_ZH.search(t_): warn.append(f'摘要{nm}那句沒說有多確定：用「很可能／多半／還說不準」，依據是 leans.votes 的件數或 brief 的回測次數')
    if str(n.get('date') or '') >= '2026-12-28' and re.search(r'\d+ ?張(?:圖)?(?:裡)?(?:有|偏)', h + s): bad.append('摘要寫了圖表張數：2026-12-28 起問同一件事的圖只算一件，照抄 brief leans.votes 的 text（「中線看的 26 件事裡有 7 件偏空」）')
    if re.search(r'短線(?:的)?[三3]頁', h + s): bad.append('寫了「短線三頁」：賣壓、買盤、槓桿三頁裡也有中線、長線的指標。按頁數就寫「賣壓、買盤、槓桿三頁 N 張」（brief leans.pages），講短線就用 brief leans.hz.s 的張數（2026-12-12 Codex 檢視 04）')
    if re.search(r'short-term (?:three )?pages|three short-term pages', (en or {}).get('summary', '') + ' ' + (en or {}).get('headline', ''), re.I): bad.append('英文寫了 "short-term pages"：寫 "the selling, buying and leverage pages" 或用 leans.hz.s 的短線張數')
    vg = [w for w in VAGUE_ZH if w in h + s]
    if vg: warn.append('頭條／摘要用了比喻「' + '」「'.join(vg) + '」：讀者要自己猜指誰、在做什麼；寫成具體的人和動作，再講對價格代表什麼')
    if en is not None:
        w = sorted({m.group(0).lower() for m in JARGON_EN.finditer(PAREN.sub('', en.get('headline', '') + ' ' + en.get('summary', '')))})
        if w: warn.append('英文頭條／摘要有行話：' + '、'.join(w) + '：一般讀者看得懂嗎？換成白話（"shorts were forced to buy back"），指標名放括號')
    return bad, warn


def lint(n, en, bar_date):
    bad = []
    if n.get('date') != bar_date: bad.append(f"date {n.get('date')} ≠ bar_date {bar_date}")
    h, s = n.get('headline', ''), n.get('summary', '')
    if not re.search(r'\d', h): bad.append('頭條沒有數字')
    if not VIEW_ZH.search(h + s): bad.append('頭條和摘要沒有表態（偏多／偏空／中性／築底／見頂……）：今日判讀要綜合各版下判斷，不是數據摘要，見「今日判讀要有觀點」')
    if len(h) > HEAD_ZH: bad.append(f'頭條 {len(h)} 字，上限 {HEAD_ZH}')
    sents = [x for x in re.split(r'[。！？]', s) if x.strip()]
    LB = SUM_LAB_ZH4 if has_mid(n) else SUM_LAB_ZH; cap = SUM_ZH4 if has_mid(n) else SUM_ZH
    if len(sents) > len(LB): bad.append(f'摘要 {len(sents)} 句，上限 {len(LB)} 句')
    if len(s) > cap: bad.append(f'摘要 {len(s)} 字，上限 {cap}')
    # 2026-12-02 日報三層（使用者：「主次不明，文章結構不清楚」）：摘要三句是第二層「主要理由」，各帶固定標籤，網站和 X 日報都一句一行、標籤加粗
    bad += stance_check(n)
    for i, (rx, want) in enumerate(LB):
        if len(sents) <= i or not re.match(rx, sents[i].strip()): bad.append(f'摘要第 {i + 1} 句要用「{want}」開頭（日報三層，見 CLAUDE_DAILY.md「日報三層」）')
    for k, lo, hi in (('watch', 3, 3), ('actions', 4, 6), ('changes', 3, 5), ('news', 6, 10)):
        c = len(n.get(k) or [])
        if not lo <= c <= hi: bad.append(f'{k} {c} 項，應為 {lo}–{hi}')
    for m, v in (n.get('modules') or {}).items():
        c = len(v.get('points') or [])
        if not 2 <= c <= 4: bad.append(f'modules.{m} points {c} 點，應為 2–4')
    body = json.dumps({k: v for k, v in n.items() if k != 'news'}, ensure_ascii=False) + ''.join(x.get('title', '') for x in n.get('news') or [])
    c = sum(body.count(p) for p in BOILER)
    if c > BOILER_MAX: bad.append(f'制式提醒句（{"／".join(BOILER)}）{c} 次，上限 {BOILER_MAX}（新聞解讀不算）')
    ev = n.get('events') or []; ed = [e.get('date', '') for e in ev]; lab = ' '.join(e.get('label', '') for e in ev)
    if any(d < bar_date for d in ed): bad.append(f'events 有已過去的日期：{[d for d in ed if d < bar_date]}')
    if ed != sorted(ed): bad.append('events 沒有依日期排序')
    miss = [k for k, kw in EVENTS.items() if kw not in lab]
    if miss: bad.append(f'events 缺：{"、".join(miss)}（未來 60 天內每一類都會發生；官方未公布就寫慣例日期並標「待官方排程確認」）')
    if ed and max(ed) < (dt.date.fromisoformat(bar_date) + dt.timedelta(days=45)).isoformat(): bad.append(f'events 只排到 {max(ed)}，應滾動到 60 天後')
    for doc, tag in ((n, ''), (en, '英文版')):
        if doc is None: continue
        hit = {}
        for p, t in texts(doc):
            if p.endswith(SKIP): continue
            for m in VAGUE.finditer(t): hit.setdefault(m.group(0), []).append(p)
        for w, ps in hit.items(): bad.append(f'{tag}有「{w}」（{"、".join(sorted(set(ps))[:3])}）：說重點，結論講成市場的事實、兩種走法直接講，見寫作規則')
    for doc, tag in ((n, ''), (en, '英文版')):   # 2026-11-17 頭版不寫交易指令
        if doc is None: continue
        hit = {}
        for p, t in texts(doc):
            if p not in FRONT and not p.startswith('.cards'): continue   # 主卡判讀（cards）在分享圖上也看得到
            for m in TRADE.finditer(t): hit.setdefault(m.group(0), set()).add(p)
        for w, ps in hit.items(): bad.append(f'{tag}頭版有交易指令「{w}」（{"、".join(sorted(ps)[:3])}）：頭條、摘要、stance、watch 是對外的，只講市場的事實和距離（「連 5 天收在 200 日均線下」），不寫避險、減倉、賣幾 %、補回這類動作；框架提示寫在各版判讀')
    bad += act_check(n, en)
    for k, z in (n.get('cards') or {}).items():   # 2026-11-17 主卡判讀：{"lean": up|down|neu, "text": 一句}，英文版是字串
        if not isinstance(z, dict) or z.get('lean') not in ('up', 'down', 'neu') or not z.get('text'): bad.append(f'cards.{k} 要寫成 {{"lean": "up|down|neu", "text": "…"}}')
        elif en is not None and not ((en.get('cards') or {}).get(k)): bad.append(f'英文版缺 cards.{k}')
    names = {}
    for p, t in texts(n):
        if not p.endswith(SKIP):
            for w in EN_NAME.findall(t): names.setdefault(w, set()).add(p)
    if names: bad.append('中文版的常用名要用英文：' + '、'.join(f'{w}→{EN_NAMES[w]}（{"、".join(sorted(ps)[:2])}）' for w, ps in names.items()))
    if en is None: bad.append('缺 notes.en.json'); return bad
    if (en.get('date'), en.get('edition')) != (n.get('date'), n.get('edition')): bad.append('英文版 date／edition 和中文版不同')
    if not VIEW_EN.search(en.get('headline', '') + ' ' + en.get('summary', '')): bad.append('英文頭條和摘要沒有表態（bullish／bearish／neutral／cheap……）')
    if len(en.get('headline', '')) > HEAD_EN: bad.append(f"英文頭條 {len(en.get('headline', ''))} 字元，上限 {HEAD_EN}")
    capE = SUM_EN4 if has_mid(n) else SUM_EN
    if len(en.get('summary', '')) > capE: bad.append(f"英文摘要 {len(en.get('summary', ''))} 字元，上限 {capE}")
    if not all(re.search(rx, en.get('summary', '')) for rx in (SUM_LAB_EN4 if has_mid(n) else SUM_LAB_EN)): bad.append('英文摘要每句要用「Short-term …:」「Mid-term …:」（2026-12-26 起）「Long-term …:」「Turning point:」開頭（日報三層）')
    bad += [b for b in stance_check(n, en) if '英文' in b]
    cjk = sorted({p for p, t in texts(en) if CJK.search(t) and not p.endswith('news.cat')})
    if cjk: bad.append(f'英文版有中文字：{cjk[:5]}')
    if [x.get('url') for x in en.get('news') or []] != [x.get('url') for x in n.get('news') or []]: bad.append('英文版 news 和中文版不一致')
    return bad



# 2026-11-18 使用者：「怎麼感覺和昨天內容很接近，短線偏空，長線便宜，而且怎麼又開始只說數據，收盤連 6 天在 200 日均線下，所以呢？」
# 頭條要回答「所以呢」（見 docs/CLAUDE_DAILY.md「今日判讀要有觀點」）：不用 stance 的標籤開頭、不沿用上一期的開頭、讀值不堆在頭條
LABEL_ZH = re.compile(r'^\s*短線[^：:，,、；;]{0,6}[、，,]\s*長線')
LABEL_EN = re.compile(r'^\s*(short|near)[- ]term [a-z]+,\s*(long|longer)[- ]term', re.I)
HEAD_NUM = 2
def _lead(h): return re.split(r'[：:；;]', h or '')[0].strip().lower()
warn_head = []   # lint_head 的提醒（主程式一起印）
def lint_head(n, en, prev, pen):
    bad = []
    for doc, pv, lab, tag in ((n, prev, LABEL_ZH, '頭條'), (en, pen, LABEL_EN, '英文頭條')):
        if not doc: continue
        h = doc.get('headline', '')
        if tag == '頭條' and pv and pv.get('date') != doc.get('date') and (pv.get('stance') or {}).get('short') and (pv.get('stance') or {}).get('short') == (doc.get('stance') or {}).get('short') and not SAME_ZH.search(_lead(h)):
            warn_head.append(f'立場和上一期一樣（{(doc.get("stance") or {}).get("short")}），頭條第一段「{_lead(h)[:24]}」沒說判斷沒變或更強／更弱：直接講「還在偏空」「跌勢還沒走完，今天又多一個證據」，不要另找新角度')
        if lab.search(h): bad.append(f'{tag}用「短線X、長線Y」開頭：那是 stance 和摘要第一句的工作，頭條直接寫判斷（「止跌還不是見底：……」）')
        if pv and pv.get('date') != doc.get('date') and _lead(h) and _lead(h) == _lead(pv.get('headline')):
            bad.append(f'{tag}的第一段「{_lead(h)}」和上一期一樣：從今天的變化出發，寫它讓看法更強還是更弱')
    k = len(re.findall(r'\d+(?:[.,]\d+)*', n.get('headline', '')))
    if k > HEAD_NUM: bad.append(f'頭條有 {k} 個數字，上限 {HEAD_NUM}：頭條寫判斷，讀值（連 N 天、流入多少）放摘要、changes、watch')
    return bad


PRICE_RX = re.compile(r'(?<![\d.])(?:\$)?(\d{1,3}(?:,\d{3})+|\d{5,6})(?![\d.,%])')
def lint_watch(n, close):
    """2026-12-07 頭版三格＝今天的轉折價位（使用者同意「頭部三格改成今天真正要看的價位」）：
    頭條、摘要「轉折點」寫的現價 ±30% 內的價位要是三格裡的價位（歷史高點這類遠的不算），三格要有上有下，note 不重寫距離（頁面自己算）"""
    bad = []; W = n.get('watch') or []
    vs = [w.get('value') for w in W if isinstance(w.get('value'), (int, float))]
    if len(vs) != len(W): return ['watch 每一項都要有數字 value']
    if close and vs and not (any(v > close for v in vs) and any(v < close for v in vs)):
        bad.append(f'watch 三個價位要有在收盤 {close:,.0f} 上方的、也有下方的：放今天的轉折價位（上方要站回的、下方守不住的），不是固定的出場價位')
    for w in W:
        if len(w.get('label') or '') > 8: bad.append(f'watch「{w.get("label")}」超過 8 個字：手機三格並排會折成兩行，大數字對不齊')
        if re.search(r'距離|[+＋−-]\d+(\.\d+)?%', w.get('note') or ''): bad.append(f'watch「{w.get("label")}」的 note 不要寫距離（頁面自己算、大字已經有）：寫站上／跌破代表什麼')
    h = n.get('headline', ''); s = n.get('summary', '')
    for t, where in ((h, '頭條'), (s.split('轉折點')[-1] if '轉折點' in s else '', '摘要「轉折點」')):
        for m in PRICE_RX.finditer(t):
            p = float(m.group(1).replace(',', ''))
            if close and abs(p / close - 1) < .3 and not any(abs(p / v - 1) < .002 for v in vs):
                bad.append(f'{where}的價位 {m.group(1)} 不在 watch 三個價位裡：頭條、轉折點、頭部三格要用同一組價位')
    return bad

if __name__ == '__main__':
    D = lambda f: os.path.join(ROOT, 'data', f)
    n = json.load(open(D('notes.json'))); en = json.load(open(D('notes.en.json'))) if os.path.exists(D('notes.en.json')) else None
    L = json.load(open(D('latest.json')))
    bad = lint(n, en, L['meta']['bar_date'])
    arc = sorted(f for f in os.listdir(D('archive')) if re.fullmatch(r'\d{4}-\d{2}-\d{2}\.json', f) and f[:10] < n.get('date', '')) if os.path.isdir(D('archive')) else []
    prev = json.load(open(os.path.join(D('archive'), arc[-1]))) if arc else None
    bad += lint_findings(n, en, L, prev)
    bad += lint_watch(n, ((L.get('price') or {}).get('bar') or {}).get('c'))
    pen = os.path.join(D('archive'), arc[-1][:10] + '.en.json') if arc else ''
    warn = []
    for doc, zh, pv in ((n, True, prev), (en, False, json.load(open(pen)) if os.path.exists(pen) else None)):
        if doc is None: continue
        b, w = lint_voice(doc, zh, pv); bad += b; warn += w
    bad += lint_head(n, en, prev, json.load(open(pen)) if pen and os.path.exists(pen) else None)
    b, w = lint_plain(n, en); bad += b; warn += w + warn_head
    try:   # 2026-12-02 日報三層（使用者：「現在每天日報的文字內容，感覺主次不明，文章結構不清楚」）：
        #   ① 頭條一行（＝分享圖大字）② 摘要三句（短線／長線／轉折點，一句一行）③「今天的變化：」一段 ＋ 位置兩行（post_facts.py 產生）④ 連結與 hashtag
        xp = json.load(open(D('x_post.json'))); sq = lambda t: re.sub(r'\s+', '', t or '')
        z = xp.get('zh') or ''
        if xp.get('date') == n.get('date') and z:
            ls = [x.strip() for x in z.strip().split('\n')]
            if sq(ls[0]) != sq(n.get('headline')): bad.append('x_post.json 第一行要是當期 headline（結論，和分享圖大字同一句），見 CLAUDE_DAILY.md「日報三層」')
            pos = lambda t: sq(z).find(sq(t)) if t else -1
            iS, iC, iF = pos(n.get('summary')), pos('今天的變化：'), pos('・市場階段')
            if iS < 0: bad.append('x_post.json 要接上當期 summary 全文（一字不改，只在句號後換行），見 CLAUDE_DAILY.md「日報三層」')
            if iC < 0: bad.append('x_post.json 少了「今天的變化：」開頭的詳細解讀（第三層），見 CLAUDE_DAILY.md「日報三層」')
            det = z[z.find('今天的變化：'):z.find('・市場階段')] if iC >= 0 and iF > iC else ''
            # 2026-12-02 使用者：「文章內需要儘量詳細一點，圖片和第一句話已經可以看到概括了，內容就要詳細一點」
            if iC >= 0 and (len(sq(det)) < DETAIL_MIN or len([x for x in det.split('\n') if x.strip()]) < 3):
                bad.append(f'x_post.json 的詳細解讀只有 {len(sq(det))} 字、{len([x for x in det.split(chr(10)) if x.strip()])} 段，要至少 3 段、{DETAIL_MIN} 字：把頭條那件事完整拆開，再寫 2–3 件 findings／changes，最後「對拿現貨的人來說」，見 CLAUDE_DAILY.md「詳細解讀怎麼寫」')
            if iF < 0 or '・ETF' not in z: bad.append('x_post.json 少了「・市場階段」「・ETF」兩行（照抄 brief 的 post_facts.zh），見 CLAUDE_DAILY.md「日報三層」')
            if min(iS, iC, iF) >= 0 and not iS < iC < iF: bad.append('x_post.json 的順序要是：頭條 → 摘要三句 → 今天的變化 → 市場階段、ETF 兩行 → 連結')
            try:
                import post_facts as _pf
                for want in _pf.facts(L, 'zh')[:1]:
                    if want not in z: bad.append(f'x_post.json 的市場階段那行要照抄 brief 的 post_facts：「{want}」')
            except Exception: pass
            hd = det   # 2026-11-20 句型規則（運營去 AI 味第五輪）套在整段詳細解讀
            for why, rx in (('用了「問句？＋秒答」', r'？'), ('用了「不是 A，是 B」', r'不是[^，。\n]{1,24}[，,]\s?(而)?是'),
                            ('有直譯腔', r'比較高|比較低|讀不出|以上是讀數'), ('寫了讀者心聲鋪墊', r'最想知道|最關心的是|你可能(會)?(想|問)')):
                if re.search(rx, hd): bad.append(f'x_post.json 的詳細解讀{why}，見 CLAUDE_DAILY.md 第 9 步')
    except Exception as e: bad.append(f'x_post.json 讀不到：{e}')
    for f, keys in (('x_post.json', ('zh',)), ('picks.json', None)):   # 2026-11-17 早報貼文、推薦圖文也是對外的
        try: d = json.load(open(D(f)))
        except Exception: continue
        items = [d] if keys else (d.get('picks') or [])
        for it in items:
            for k in ('zh', 'en', 'q_zh', 'q_en'):
                for m in TRADE.finditer(it.get(k) or ''): bad.append(f'{f} 的 {k} 有交易指令「{m.group(0)}」：對外貼文只講市場的事實和距離，不寫避險、減倉、賣幾 %、補回這類動作')
    for b in bad: print('✗', b)
    for w in warn: print('△', w)
    print(f"notes {n.get('date')} No.{n.get('edition')}：{'有 ' + str(len(bad)) + ' 項要修' if bad else '通過'}" + (f'；{len(warn)} 項提醒（△，看過再決定要不要改）' if warn else ''))
    sys.exit(1 if bad else 0)
