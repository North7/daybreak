#!/usr/bin/env python3
"""檢查 data/replies.json（2026-11-04 建立）：欄位齊全、語言對（英文貼文回英文、中文貼文回繁體中文、其他語言跳過）、
X 字數 280 以內、不談出場框架、配圖檔存在、數據日期是當期。有錯就以非零結束。
另外印不擋的提醒：整批的 AI 腔、看不到看法的回覆（2026-11-17）。
用法（在倉庫根目錄）：python3 ops/replies/check.py"""
# 2026-12-20 repo 瘦身：latest.json、data/next*.js、app/index.html 不在 main，放在 site-data 分支；讀之前先確認工作目錄裡有最新的（pipeline/sdata.py）
try:
    import importlib.util as _iu, os as _os
    _sp = _iu.spec_from_file_location('sdata', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'pipeline', 'sdata.py'))
    _sd = _iu.module_from_spec(_sp); _sp.loader.exec_module(_sd); _sd.ensure()
except Exception as _e: print('sdata:', _e, file=__import__('sys').stderr)
import json, os, re, sys
from collections import Counter
from statistics import mean, pstdev

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
sys.path.insert(0, os.path.join(ROOT, 'ops'))
from x_len import weight   # noqa: E402

CJK = re.compile(r'[㐀-鿿]')
SIMP = set('这们说为来对时国会个过还没发么从动场实现价币机构资线买卖盘关头应该开间觉进处净链亿万点涨')
CHENG = re.compile(r'[一二三四五六七八九十兩幾]成(?![功立為長熟本員交績型不])')   # 2026-11-17 使用者：「以後幾成這種表達方式都換成百分數表達方式」
CANDLE = re.compile(r'紅 ?K|收紅|長紅|翻紅')   # 2026-12-14 使用者：「k線漲是綠色」（寫綠 K 或直接寫收漲）
FINDING_ID = re.compile(r'(?<![\d-])20\d\d-\d\d-\d\d-\d{1,2}(?![\d-])')   # 2026-11-19 網站 #235：發現不寫原始代號（2026-11-16-1），寫「11/16 第一則發現」或直接寫結論
BAN = re.compile(r'出場|階梯|避險|賣出線|減碼|加碼|分批賣|分批買|留現金|買進後|exit (plan|ladder|framework)|sell (signal|trigger)|take profit', re.I)
# 2026-11-12 使用者：品牌名中英文都只寫 Daybreak，中文也不寫「破曉」（譯名保留，但對外儘量用英文）。hashtag、網址不受影響（不會出現這兩字）
BRAND = re.compile(r'破曉')
CONCL = re.compile(r'先講結論|先說結論|結論先講')   # 長文放寬（2026-12-20 使用者），回覆照舊擋
COLUMN = re.compile(r'^[\u4e00-\u9fff]{2,8}\s*[-－｜]\s*')   # 標題前的欄目名（「一週資金盤點-」，2026-12-20 使用者放寬：定期欄目可以加）
BAN_OK = re.compile(r'避險(?:基金|資產|情緒|需求|部位|買盤)|(?:做市商|造市商|交易商|賣方|買方)[^，。；\n]{0,14}避險|(?:Delta|Gamma)\s*避險', re.I)   # 只給長文用，見 check_longposts
NEED = ('n', 'order', 'status', 'url', 'id', 'author', 'followers', 'posted', 'lang', 'angle', 'summary', 'reply')
# 2026-11-17 使用者：「目前我覺得回覆最大的問題就是缺乏觀點，大量的放了數據，但沒有對目標文的直接觀點輸出。需要先有觀點，你的數據才有意義」。
# 同一天補充：「不用那麼死，要看具體內容靈活調整，不能硬擋，我只是說之前的回覆大部分是直接放數據，沒有觀點，這樣不行」。
# 所以這裡只提醒、不擋：列出看不到看法的回覆（沒寫 take，或 angle 是補數據這類），寫的人逐則看內容決定。純補一個數字的回覆可以有，不能是大部分。
# 接話（kind followup）和閒聊型（angle 寫「同感」「閒聊」開頭：對方發心情、爆倉故事、梗圖，我們只接一句人話）不列。
DATA_ANGLE = re.compile(r'^\s*(補(充)?(一個|一組|個)?(數據|數字|深度|份量)|交叉驗證|補他沒有的)')
CHAT_ANGLE = re.compile(r'^\s*(同感|閒聊)')


def take_notes(items):
    """看法提醒（不擋）：回別人貼文的回覆和引用裡，哪幾則看不到看法。"""
    R = [it for it in items if it.get('status') != 'skip' and it.get('kind') != 'followup' and not CHAT_ANGLE.search(it.get('angle') or '')
         and ((it.get('reply') or '').strip() or (it.get('quote') or '').strip())]
    no = [it.get('n') for it in R if not (it.get('take') or '').strip() or DATA_ANGLE.search(it.get('angle') or '')]
    if not no: return []
    return [f'回別人貼文的 {len(R)} 則裡有 {len(no)} 則看不到看法（沒寫 take，或角度是補數據）：{no}。先有看法、數字才有意義；純補一個數字的可以有，但不能是大部分，逐則看內容決定要不要補上']


def quote_retells(it):
    """引用第一行是不是「XX 說…」「XX: …」這種轉述。"""
    l = (it.get('quote') or '').strip().split('\n')[0]
    return bool(re.match(r'@?[\w .\-]{2,30}?\s*(說|提到|整理|拆了|指出|認為|算了|:|：|says|said|points|notes|shows|argues)', l, re.I | re.A))


HASH = re.compile(r'(^|\s)#[^\s#]+')   # hashtag：原創貼文（引用、快訊）要帶，回覆不帶
# 太機械的寫法（README「要有人味」）：報告式開頭、自稱本站
ROBOT = re.compile(r'^(補一個|補一組|補兩個|Daily data|Our .{0,40}estimate|Data shows)|本站', re.I)
# AI 腔（2026-11-05 研究後訂，見 ops/brand/voice.md「真人說話，不要 AI 腔」）：一出現就擋；2026-11-09 加「我會說是／不會叫它／再說它／得先看到／我會把…看成／先講清楚」（替判斷貼標籤的翻譯腔）和「什麼情況代表我看錯／最後提醒一下」（每篇都有的模板句）
# 2026-11-09 使用者：「我這邊數據」「我這邊算的」「on my end」這類自稱很 AI，一律不用，直接講數字
# 2026-11-09 使用者：開頭「看了一圈，現在找不到誰在接」像是能力不夠找不到，誰還要往下看；要講的是「現在真的沒人接」。
# 2026-11-09 使用者：「不能說看錯，另外什麼是照舊走，舊是怎麼走的，不照舊會怎麼走，直接說出來」。
# 2026-11-09 使用者改稿：同意對方不用說出來、不幫對方核對數字（n60「我很同意」、n45「這句我同意」「跟你寫的 73,150 對得上」、n47「我是佩服的」都被刪）
# 2026-11-11 使用者看推薦圖表「歷史只說 11 月漲多跌少，說不了這個月」：「這句話什麼意思，看不懂」。省掉受詞的「說不了／說不準這個月」改成講清楚說不出什麼（「說不出今年這個 11 月最後會怎麼收」）。
# 2026-11-11 使用者看賣壓滿格長文「（跟 Glassnode 的 BRS）算法不一樣，抓的是同一件事」：「不能這樣說，因為我們完全不知道 BRS 的算法」。別人的指標沒公開算法，只能比結果（節奏、時間點），不寫一樣或不一樣。
AI_WORDS = re.compile(r'(算法|演算法|公式|算的方式)(不一樣|不同|一樣|相同)|(different|same) (math|formula|algorithm|methodology)|那條[^，。\n]{0,2}(重|輕|強|弱)得很|(?:最低|最高|最貴|最便宜)的 ?\d+ ?%|說不了(這|今|本)|潑.{0,2}冷水|這(兩|幾)個字就|打個?問號|味道就?不太?一樣|的燃料|蠻有意思|很有意思|先緩一下|我倒擔心|我很好奇|我很同意|這句我同意|這點我同意|我是佩服|跟你寫的[^，。\n]{0,12}對得上|看錯|照舊走|照舊在走|could be wrong|I\'m wrong|I was wrong|找不到誰|找不到有誰|看了一圈|我找不到|我沒找到|nobody I can find|I can\'t find any|我這邊|我们这边|我們這邊|我算(的|在|出來|到)|算出來是|新手|老手|新買家|老買家|短線的人|值得注意的是|值得一提|整體而言|總的來說|總而言之|綜上|我的(看法|判斷|結論|讀法)是|我對[^，。\n]{0,10}的讀法是|所以我的判斷|什麼情況會讓我改看法|會讓我改看法|我會說(是|它)|(不會|會)叫它|再說它|(得|要)先看到|我會把[^，。\n]{1,20}看成|先講清楚|什麼情況代表我看錯|最後提醒一下|說白了|說穿了|先說結論|結論先講|首先[，,].{0,40}其次|不僅僅?是|而且老實說|說到底|這就是全部|'
                      r'\b(delve|crucial|pivotal|underscores?|testament|tapestry|showcases?|Additionally|Moreover|Furthermore|'
                      r"on (my|our) end|on my side|by my (math|count|numbers|estimate)|my estimate (puts|is|has)|Here's the thing|That's the whole story|Fun (fact|detail)|No fluff|Let that sink in|"
                      # 2026-11-09 第二輪（voice.md「去 AI 味第二輪」）：泛指來源、過度禮貌、固定收尾、淺層分析尾句、書面填充詞、英文套話
                      r"Lots of people|Many people|Some say|A lot of people (are )?(saying|think)|The reality is|Let's be (clear|honest)|To be clear|At the end of the day|bottom line|In other words|Think of it (as|this way)|key takeaway|game.?changers?|not a forecast|"
                      r"Great (point|post|thread|analysis|chart|call)|Well said|Spot on|Nice (breakdown|work|chart|call)|Thanks for sharing|Love this)\b|"
                      r'很多人說|不少人說|大家都說|某種程度|一定程度上|本質上|換句話說|不難發現|毋庸置疑|顯而易見|凸顯了?|彰顯|體現了|只能當個?參考|說得好|好文|感謝分享|謝謝分享|受教了|學到了|兩堆|分堆|幾堆|那堆|這堆|第[一二三]堆|——|—', re.I)   # 2026-11-09 使用者：「分成兩堆，沒人會用堆來形容」→ 分類寫「兩種走法」；「一堆多單」這種量詞不擋
# 2026-12-11 使用者：「不要用量的什麼這樣的說法，改成看的就行」（「這條線量的是…」→「看的是…」）。只擋 12/11 起的長文，舊文不動
LIANG = re.compile(r'(?<![成交能流])量的是|衡量的是|在量(?:誰|什麼)')
# 只提醒、不擋：一天裡出現太多次才是問題
CONTRAST = re.compile(r'不是[^，。？\n]{1,24}[，,、 ]?(而)?是|不等於|兩回事|\bnot (just |only )?an? [^,.]{1,30}, (but )?|, not an? |isn\'t [^,.]{1,30}[,.] it\'s|rather than', re.I)
# 2026-11-20 Gemini 三篇改稿學到的（voice.md「去 AI 味第五輪」）：只提醒、不擋
SELFQA_SHORT = re.compile(r'[^。？！\n]{2,30}？[^。？！\n？]{1,8}。')   # 問完自己馬上短答：「是誰砸出來的？長期持有者。」
SELFQA = re.compile(SELFQA_SHORT.pattern + r'|(?:^|\n)[^。？！\n]{0,6}(?:那|所以)?[^。？！\n]{2,20}(?:嗎|呢|什麼樣|怎麼樣)？')   # 長文段落用問句破題；回覆不用這條（回覆問對方是對的，見 ask-friendly-question）
BRIDGE = re.compile(r'還有一件事|順帶一提|更(?:扎心|重要|關鍵|有意思|可怕|諷刺)的是|說到這裡|是這個：|看得到來源：|答案是|只有一件事：|只有一種：|能說的只有|問題出在|最常被點名的是|？因為|結果呢？')
FANYI = re.compile(r'(?:後|之後|那天)[^，。\n]{0,10}比較(?:高|低)|讀不出|有一塊看得到|最常被點名|它告訴你|告訴我們|值得一看的是')
DECIMAL = re.compile(r'\d\.\d')
QEND = re.compile(r'[？?]\s*$')
# 2026-11-06 依 @lieflat_3 配對實測（voice.md AI 腔清單）：逐句提醒、不擋
LIST3 = re.compile(r'[^，。！？；：\n]*、[^，。！？；：\n]*、[^，。！？；：\n]*')        # 一個分句裡兩個以上頓號
PREMOD = re.compile(r'[^，。！？；：\n、]{16,}的[^，。！？；：\n、的]{1,6}(?=[，。！？；\n]|$)|的[^，。！？；：\n]{0,8}的[^，。！？；：\n]{0,8}的')  # 過長前置定語／連著三個「的」
SHELL = re.compile(r'對於[^，。]{1,15}(來說|而言)|就[^，。]{1,10}而言|當[^，。]{2,20}時，|(^|\n)(然而|因此|此外)，')
# 2026-11-09 第二輪：焦點後置／假分裂句（Claude 指紋，lieflat +0.47）：新資訊吊到句尾。直接講後面那件事，一篇最多一次
FOCUS = re.compile(r'(分辨的方法|要盯的|要看的|要注意的|真正的(問題|差別|重點)|的原因)是|What(\'s| is) (missing|different|new|changed|interesting) is|The (tell|catch|difference|problem|key|messy part|tricky part|short version) is', re.I)
# 固定收尾段「這週看兩件事：」連續幾篇都有就是模板（voice.md 第二輪）
CLOSER = re.compile(r'[這本]週[先]?看[兩三幾]件事|[Tt]wo things to watch|things to watch this week|What (I\'m|to) watch(ing)? this week')
# 長貼文有沒有講「對交易來說這代表什麼」（voice.md「要有交易上的意義」2026-11-09）：歷史對照基準、什麼翻過去讀法就換、風險偏哪邊、交易心理。沒看到只提醒。
TRADE = re.compile(r'隨便挑|任一天|隨機|跟.{0,6}天差不多|\d+ ?(次|段|回).{0,30}(之後|後).{0,30}(漲|跌|高|低)|站回|站穩|翻回|跌破|突破|翻過|翻負|讀法|分辨|反過來|改(變|看)(判斷|想法|看法)|改變.{0,4}判斷|不成立|就(是|代表|不是).{0,10}(底|頂|訊號|方向)|風險偏|比較擠|是空的|沒.{0,4}墊|雜訊|'
                   r'random day|any (given|random) day|(is|isn\'t|not) (a|the) signal|no edge|can check|\d+ (times|cases|crossings)|out of \d+|would mean|tell (the two|them) apart|change my mind|lopsided|the (risk|downside|upside) is|is noise|reclaim|back above|breaks? (below|above)|below it|above it', re.I)


def sentence_notes(tag, t):
    """單篇文字的逐句提醒（長貼文、快訊、回覆共用）：頓號罗列、前置定語、話題殼／句首路標、相鄰三句同款開頭。"""
    out = [f'{tag} 頓號罗列：「{m.group(0).strip()[:40]}」' for m in LIST3.finditer(t)]
    out += [f'{tag} 前置定語太長：「{m.group(0)[:40]}」' for m in PREMOD.finditer(t) if '是' not in m.group(0)]   # 「……是……的底」是謂語，不是前置定語
    out += [f'{tag} 話題殼／句首路標：「{m.group(0).strip()[:30]}」' for m in SHELL.finditer(t)]
    out += [f'{tag} 焦點後置（「{m.group(0)}」）：直接講後面那件事（voice.md 2026-11-09 第二輪）' for m in FOCUS.finditer(t)]
    s = [x.strip() for x in re.split(r'[。！？\n]', t) if len(x.strip()) >= 6]
    for i in range(len(s) - 2):
        if s[i][:2] == s[i + 1][:2] == s[i + 2][:2]: out.append(f'{tag} 連三句同款開頭：「{s[i][:12]}…」')
    return out


# 2026-11-10 第三輪（voice.md「把人寫回來」）：兩輪去 AI 味之後文字太平。有沒有一處自己的反應、有沒有對著人講話，只提醒不擋。
# 11/04–11/09：有情緒或語氣詞的回覆互動率 4.2%、對方回話 32%（沒有的 1.4%、17%）；數字開頭的回覆有互動的只有 29%（其他 45%）。
# 2026-11-18 使用者：「你寫文章的結構，用語，每篇文章都太像了，什麼先講結論，我有點不舒服，我沒想到，一把尺，我回來對一次。每篇文章都一個結構。太假了」
# 沒發的中文長文出現就擋。同義的新套話被退稿時加進來；2026-12-11 起每月初審一次，擋到好句子或沒人會寫的拿給使用者決定刪不刪（刪要點頭，同時拿掉 REGRESS 樣本）。
# 2026-12-20 使用者：「兩個都放寬」→ 長文可以寫「先講結論：」（他 12/12 發出的版本自己加的），所以從這裡拿掉「先講結論｜結論先講」；最近 5 篇有兩篇以上用才提醒（見 check_longposts）。回覆照舊擋（AI_WORDS）。
STOCK = re.compile(r"我回來對一次|回來對一次|我回來對|有點不舒服|我沒想到|沒想到的是|老實說|老實講|這把尺|一把尺|同一把尺|哪把尺|兩把尺|兩邊都只說對|兩邊拿的都是|弱點也講清楚|邊界也講清楚|也講清楚")
EMO = re.compile(r"哈|欸|啊|吧|啦|蠻|老實講|說真的|沒想到|我以為|本來以為|原本以為|原本也是|才發現|有點不舒服|居然|竟然|難受|不舒服|還好|佩服|我服|誇張|又是|偏偏|結果呢|"
                 r"honestly|\bhuh\b|ouch|\bfair\b|\bha\b|\bwild\b|didn't expect|surpris|not gonna", re.I)
PERSON = re.compile(r"你|我|？|\byou\b|\bI\b|\bI'|\?", re.I)


# 2026-12-20 長文規則 v3（使用者：「優化一下不合理的地方…文章結構是不是過於刻板」，私人 research/GEMINI.md 第 6 節）：12/14 取消字數上限後，數據篇一篇 100–170 個數字、第一段 8–14 個，
# 段落固定成「先看…再看…最後看…放到現在…接下來看 N 件事」。下面幾條只提醒不擋，看的是「是不是在堆數字、是不是又長成同一個樣子」，不規定要寫什麼。
DATE_TOK = re.compile(r'20\d\d\s*年(?:\s*\d{1,2}\s*月(?:\s*\d{1,2}\s*日)?)?|\d{1,2}\s*月\s*\d{1,2}\s*日|\d{1,2}/\d{1,2}|\d{1,2}\s*月|圖\s*\d')
def data_nums(p): return re.findall(r'\d[\d,.]*', DATE_TOK.sub(' ', p))   # 日期和圖號不算數字
SIGNPOST = re.compile(r'^(?:先看|再看|最後看|接著看|放到現在|放到價格上|放回[^，。]{0,6}看|拉回[^，。]{0,6}看)')
LISTCLOSE = re.compile(r'(?:接下來|往後|之後|這週|本週|下週)[^，。：\n]{0,4}(?:看|盯)[^，。：\n]{0,3}[兩二三四幾][件條個](?:事|線|開關|地方|數字)')
GLOSSDEF = re.compile(r'（[A-Za-z][A-Za-z0-9 /\-]{2,}[，,][^）]*[\u4e00-\u9fff]{2,}[^）]*）')   # 括號英文後面接中文定義；「（At-The-Market，ATM）」這種英文＋縮寫不算


def longpost_notes(tag, t, lang, posted=None):
    """單篇長貼文的結構提醒（不擋，voice.md「去 AI 味第二輪」2026-11-09）：小標數、段落長度都一樣、對比句、每段短句收尾。
    lieflat 配對實測：人寫的長文一篇 0–1 個小標（AI 1.26 個／千字）、段落長度 CV 人類 0.83（AI 0.31）、「不是 A 而是 B」人類 0.22 次／千字（AI 0.94）。"""
    body = re.sub(r'（數據：[^）]*）|\(Data:[^)]*\)|#\S+|https?://\S+', '', t)
    paras = [p.strip() for p in body.split('\n') if p.strip()][1:]   # 第一行是標題
    heads = [p for p in paras if len(p) <= (22 if lang == 'zh' else 60) and not re.search(r'[。）)!?.]$|\d[KkMm%]?$', p)]
    out = []
    if len(heads) > 3: out.append(f'{tag} 小標 {len(heads)} 個（{"／".join(h[:10] for h in heads[:4])}…）：人寫的長文一篇 0–1 個，最多留 3 個，其餘併進段落第一句')
    pl = [len(p) for p in paras if p not in heads]
    if len(pl) >= 4 and pstdev(pl) / mean(pl) < 0.3: out.append(f'{tag} 段落長度都差不多（{min(pl)}–{max(pl)} 字）：併一段長的、留一段短的，不要為了參差硬拆')
    c = len(CONTRAST.findall(body))
    if c > 1: out.append(f'{tag} 對比句（不是 X 是 Y／not X）{c} 處：一篇最多 1 處')
    short = 0
    for p in paras:
        if p in heads: continue
        ss = [x.strip() for x in re.split(r'[。！？.!?]', p) if x.strip()]
        if len(ss) >= 3 and len(ss[-1]) <= (10 if lang == 'zh' else 30): short += 1
    if short > 2: out.append(f'{tag} {short} 段都用一句短的收尾：一篇一兩處就好，其他段用數字或細節收')
    head = ''.join(paras)[:280]
    # 2026-12-07 長文規則 v2（使用者：「照 v2 換掉」）：塑形用的提醒拿掉，見私人 research/GEMINI.md 第 6 節：拿掉「前 280 字裡沒有人」
    # 2026-11-18 拿掉「全篇沒有一處自己的反應」的提醒：它讓每篇都硬塞一句「老實說／我有點不舒服／差點寫成」，使用者說太假。有真的反應才寫，沒有就不寫
    if lang == 'zh' and not posted and re.search(r'老實(說|講)', body): out.append(f'{tag} 「老實說／老實講」：最近幾乎每篇都用，變成口頭禪了（2026-11-18 使用者：「不要總說：老實說」）。反應直接講事實，不用先宣告')
    # 2026-12-07 長文規則 v2（使用者：「照 v2 換掉」）：塑形用的提醒拿掉，見私人 research/GEMINI.md 第 6 節：拿掉「第一句在列數據」
    if lang == 'zh' and not posted:   # 2026-11-20 使用者：「長文不要再加系列名字了。比如翻舊帳這種，看起來太死板」
        sx = re.findall(r'(?:^|｜|#)(翻舊帳|對帳|本週帳本|拆指標)(?=｜|\s|$)', t.split('\n')[0] + '\n' + ' '.join(re.findall(r'#\S+', t)))
        if sx: out.append(f'{tag} 系列名「{"、".join(dict.fromkeys(sx))}」：這四個舊系列名和 hashtag 不放（2026-11-20 使用者：看起來太死板）；定期欄目在標題前加欄目名可以（「一週資金盤點-」，2026-12-20 使用者放寬）')
    if lang == 'zh' and not posted and '以上是讀數' in body: out.append(f'{tag} 結尾改成「純看數據，不是買賣建議」（2026-11-20 使用者：「讀數」是直譯腔）')
    if lang == 'zh' and not posted:   # 2026-11-20 使用者貼 Gemini 改稿：自問自答、「還有一件事」這種過渡、「是這個：」揭曉都是簡報腔
        qa = SELFQA.findall('\n'.join(body.split('\n')[1:]))   # 只看正文；標題可以是問句（2026-11-26 使用者：「可以是疑問句，也可以是陳述句」）
        if qa: out.append(f'{tag} 自問自答 {len(qa)} 處（「{qa[0].strip()[:20]}」）：直接講答案，問句留給讀者心裡的問題，正文不要自己問自己答')
        tr = BRIDGE.findall(body)
        if tr: out.append(f'{tag} 簡報式過渡 {"、".join(dict.fromkeys(tr))}：拿掉，直接接下一件事')
        title = (t.split('\n')[0] if t else '').strip()   # 2026-11-20 Gemini 看主頁：5 篇有 4 篇標題「問句→秒答」、「不是 A，是 B」當標題公式、第一段寫讀者心聲鋪墊
        if re.search(r'？\s*[^？，,、\s]{1,8}[。！]?\s*$', re.sub(r'（[上中下]）\s*$', '', title.split('｜')[0])): out.append(   # 2026-12-20 v3：只抓問完馬上短答（「…還算數嗎？不算了。」）；問句後面接場景的不算（「BTC被破解？恐慌那兩小時，2009 年的老幣也動了」8,192 瀏覽，使用者自己下的標題）
            f'{tag} 標題是「問句＋秒答」（「{title[:24]}…」）：主頁連著看最像同一個 Prompt 產的。換成直接給反直覺的結論，或第一人稱「我把…拆開看」')
        if CONTRAST.search(title): out.append(f'{tag} 標題用「不是 A，是 B」：已經是帳號最明顯的 Claude 指紋，標題一律不用')
        title = COLUMN.sub('', title)   # 欄目名不算進標題長度
        tnum = re.findall(r'\d[\d,.]*\s*(?:%|萬|億|次|天|年|倍|顆|K)?', re.sub(r'（[上中下]）', '', title))   # 2026-11-26 使用者看小幫手：「標題應該就一句話，要說到別人心裡那種…不是一堆數據。要有結論，一句話鉤子」
        tlen = len(re.sub(r'（[A-Za-z][^）]*）', '', title))   # 2026-11-27 使用者：標題的關鍵名詞也加括號英文，英文註解不算進標題長度
        if tlen > 36 or len(tnum) >= 2 or '：' in title:   # 2026-12-20 v3：30 字上下、超過 36 才提醒（使用者自己改的標題有 38 字的）
            out.append(f'{tag} 標題太長或數字太多（{tlen} 字、{len(tnum)} 個數字{"、有冒號接第二句" if "：" in title else ""}）：標題只要一句話、有結論、說到讀者心裡，數字留在正文和圖上；上下篇用同一個標題加（上）（下）（2026-11-26 使用者）')
        p0 = paras[0] if paras else ''
        rv = re.search(r'最想知道的是|你是不是(?:還|又)?在想|你手上的[^，。？]{0,8}是不是|很多人在問|很多人覺得', p0)
        if rv: out.append(f'{tag} 第一段在寫讀者心聲鋪墊（「{rv.group(0)}」）：刪掉，第一句直接進數據、自己的發現，或吐槽市場共識')
        if re.search(r'？[^？\n]{4,}', p0) and not rv: out.append(f'{tag} 第一段問完馬上自己答：問句留著就讓它懸著（連珠炮問讀者的焦慮可以），答案放下一段')
        if re.search(r'兩種人在吵|有兩種說法|兩派在吵|兩種人在爭', p0): out.append(f'{tag} 開頭「兩種人在吵／兩種說法」：11/17 起連著用成固定開場（2026-11-20 Gemini 看全部歷史），換一種進法')
        kp = re.findall(r'你可以把[^，。]{0,12}想成|這個(?:指標|比值|數字)算的是|先解釋一下|簡單說，|所謂的', body)
        if kp: out.append(f'{tag} 科普段（「{kp[0]}」）：假設讀者懂基礎名詞，定義用一句括號帶過，直接進數據反差（2026-11-20 Gemini 看全部歷史）')
        HG = r'樣本只有|只有[三四五兩]輪|只有[三四五兩]次可以比|回答不了|答不了|說不準|兩個弱點|有兩個弱點|不能保證|保證不了|這個讀法的弱點'
        hg = [m for x in re.split(r'[。！？\n]', body) for m in re.findall(HG, x)[:1]]   # 同一句算一處
        if len(hg) > 1: out.append(f'{tag} 免責疊甲 {len(hg)} 處（{"、".join(dict.fromkeys(hg))}）：留一句就好，口語帶過（2026-11-20 Gemini：每篇都一樣疊甲，像 AI 的安全聲明）')
        hd = re.findall(r'我個人(?:覺得|認為|也這樣看|看法)', body)
        if hd: out.append(f'{tag} 緩衝詞「我個人覺得」{len(hd)} 處：刪掉，觀點直接講')
        fy = FANYI.findall(body)
        if fy: out.append(f'{tag} 直譯腔 {"、".join(dict.fromkeys(fy))}：換成講行情的人會說的（比較高→高過當時／漲回來；讀不出方向→看它猜不出；有一塊看得到→明牌的…擺著）')
    # 2026-12-07 長文規則 v2（使用者：「照 v2 換掉」）：塑形用的提醒拿掉，見私人 research/GEMINI.md 第 6 節：拿掉「沒看到對交易來說這代表什麼」
    if lang == 'zh' and not posted:   # 2026-12-20 v3：6.5 篇幅和數字、6.6 結構、6.8 語言
        bp = [p for p in paras if p not in heads and '純看數據' not in p]
        if bp:
            n0 = len(data_nums(bp[0]))
            if n0 > 4: out.append(f'{tag} 第一段 {n0} 個數字（日期不算）：「顯示更多」之前留一個判斷和最狠的那一兩個數字，其餘往後放或上圖（v3 6.5；瀏覽最高的幾篇第一段只有 0–3 個）')
            dense = sorted(((len(data_nums(p)), p) for p in bp[1:]), key=lambda x: -x[0])
            dn = [(n, p) for n, p in dense if n > 10]
            if dn: out.append(f'{tag} {len(dn)} 段的數字超過 10 個（最多的「{dn[0][1][:14]}…」{dn[0][0]} 個）：逐輪逐次的數列畫在圖上，正文講方向和頭尾；每段問一次「拿掉它判斷會不會變」（v3 6.5）')
            sp = [p[:8] for p in bp if SIGNPOST.search(p)]
            if len(sp) >= 2: out.append(f'{tag} 路標句開頭 {len(sp)} 段（{"／".join(sp[:4])}）：第一句直接寫內容，段落的關係寫進句子裡（v3 6.6）')
        fd = re.findall(r'20\d\d\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日', body)
        if len(fd) >= 3: out.append(f'{tag} 完整年月日 {len(fd)} 處（{fd[0]}…）：今年的寫 12/05，跨年的寫「去年 12/31」「今年 6/30」（v3 6.8）')
        gd = GLOSSDEF.findall(body)
        if gd: out.append(f'{tag} 括號英文裡又塞定義（{gd[0][:24]}…）：括號只放英文名或縮寫，定義要講就寫成句子（v3 6.8）')
    return out


def check_longposts():
    """data/longposts.json（長貼文）：AI 用語、簡體、框架用詞直接擋；逐句、結構提醒另外印。"""
    p = os.path.join(ROOT, 'data', 'longposts.json')
    if not os.path.exists(p): return [], []
    err, notes = [], []
    items = json.load(open(p, encoding='utf-8')).get('items', [])
    for it in items:
        for lang in ('zh', 'en'):
            t = it.get(lang)
            if not t: continue
            tag = f'長貼文 {it.get("id")} {lang}'
            ta = CONCL.sub('', t)   # 2026-12-20：長文的「先講結論／先說結論／結論先講」不擋
            if AI_WORDS.search(ta): err.append(f'{tag} AI 腔（「{AI_WORDS.search(ta).group(0)}」）')
            tb = BAN_OK.sub('', t)   # 2026-12-20 v3：做市商避險、避險基金、避險資產是在描述市場，不是出場框架（12/20 選擇權篇被擋後只好寫成大陸用語「對沖」）；「200 日均線避險」照擋
            if BAN.search(tb): err.append(f'{tag} 提到出場框架或買賣動作：{BAN.search(tb).group(0)}')
            if (it.get('time') or '') >= '2026-12-11' and LIANG.search(t + (it.get('title') or '')): err.append(f'{tag} 「{LIANG.search(t + (it.get("title") or "")).group(0)}」改成「看的是」（2026-12-11 使用者）')
            # 2026-12-07 長文規則 v2（使用者：「照 v2 換掉」）：塑形用的提醒拿掉，見私人 research/GEMINI.md 第 6 節：拿掉「沒有括號英文」「標題或第一段有括號英文」（英文放哪一段自己決定）
            if not it.get('posted') and FINDING_ID.search(t + (it.get('title') or '')): err.append(f'{tag} 寫了發現的原始代號「{FINDING_ID.search(t + (it.get("title") or "")).group(0)}」：改成「11/16 第一則發現」或直接寫結論（網站 #235，2026-11-19）')
            if not it.get('posted') and BRAND.search(t + (it.get('title') or '')): err.append(f'{tag} 品牌名寫 Daybreak，不寫「破曉」（2026-11-12 使用者）')
            if lang == 'zh' and not it.get('posted') and '網站' in t + (it.get('title') or ''): err.append(f'{tag} 「網站」改寫「Daybreak 上」（2026-11-15 使用者：文章裡的「網站裡」都改為「Daybreak 上」）')
            if lang == 'zh' and not it.get('posted') and CANDLE.search(t + (it.get('title') or '')): err.append(f'{tag} 「{CANDLE.search(t + (it.get("title") or "")).group(0)}」：K 線漲是綠色，寫綠 K 或直接寫收漲（2026-12-14 使用者）')
            if lang == 'zh' and not it.get('posted') and CHENG.search(t + (it.get('title') or '')): err.append(f'{tag} 「{CHENG.search(t + (it.get("title") or "")).group(0)}」改成百分數（2026-11-17 使用者：幾成都換成百分數）')
            if lang == 'zh' and not it.get('posted'):   # 2026-11-18 使用者：「長文控制在1000字以內」。算法跟發文小幫手顯示的一樣：標題＋空一行＋全文，空白、標點、hashtag 都算（11/18 晚上：原本只算正文不算空白，920 字的稿子小幫手顯示 1,131，使用者：「昨天我說了，長文內容控制在1000字以內」）
                tt = (it.get('title') or '').strip(); full = t if re.sub(r'\s', '', t).startswith(re.sub(r'\s', '', tt)) else tt + '\n\n' + t
                n = len(full)
                lim = it.get('max_len')   # 2026-12-14 使用者：「沒有把話說全…會讓人看不懂…那就不要限制字數」→ 預設不再擋 1000 字；只有個別篇寫了 max_len 才擋
                if lim and n > lim: err.append(f'{tag} 全文 {n} 字（含標題、空白、hashtag，和小幫手顯示的一樣），超過 {lim} 字。先刪重複的數字、講第二遍的話和圖上看得到的細節')
                # 2026-12-05 使用者：「長文裡提到之前自己寫的內容，最好都附帶引用link」→ 在「純看數據，不是買賣建議。」和 hashtag 之間加「日期＋哪篇：https://x.com/aronlabX/status/…」，max_len 放寬到含連結的長度（正文本身還是 1000 內）
                SELF = re.search(r'\d{1,2}/\d{1,2}\s*(?:我(?:也)?寫|我列|那篇)|我(?:之前|上次|前幾天|昨天|今早)?寫過|那天我列|今早那篇|上一篇', t)
                if SELF and not re.search(r'x\.com/(?:aronlabX|songpu717)/status/', t, re.I): notes.append(f'{tag} 提到之前自己寫的（「{SELF.group(0)}」）卻沒附連結：在「不是買賣建議」和 hashtag 之間加一行「日期＋哪篇：https://x.com/aronlabX/status/…」（2026-12-05 使用者）')
                for w in STOCK.findall(tt + '\n' + t): err.append(f'{tag} 套話「{w}」：最近每篇都出現，使用者 2026-11-18：「每篇文章都一個結構。太假了」。整句拿掉或換成這篇才有的說法，不要換一個同義的套話')
            if lang == 'zh' and set(t) & SIMP: err.append(f'{tag} 有簡體字：{"".join(sorted(set(t) & SIMP))}')
            if lang == 'zh' and not it.get('posted') and EN_NAME.search(t): err.append(f'{tag} 有英文常用名的詞要用英文：' + '、'.join(sorted(set(EN_NAME.findall(t)))) + '（voice.md 用詞，2026-11-09）')
            notes += sentence_notes(tag, t)
            tt0 = (it.get('title') or '').strip(); tl = t if (not tt0 or re.sub(r'\s', '', t).startswith(re.sub(r'\s', '', tt0))) else tt0 + '\n' + t   # longpost_notes 把第一行當標題跳過；zh 只放正文時要先補上標題，不然第一段會被漏掉（2026-11-19）
            notes += longpost_notes(tag, tl, lang, it.get('posted'))
    zh5 = sorted([it for it in items if it.get('zh') and it.get('title') and it.get('lang', 'zh') == 'zh'], key=lambda it: it.get('time') or '')[-5:]
    qt = [it['id'] for it in zh5 if '？' in it['title'].split('｜')[0]]
    # 2026-12-07 長文規則 v2（使用者：「照 v2 換掉」）：塑形用的提醒拿掉，見私人 research/GEMINI.md 第 6 節：拿掉「主頁最近 5 篇標題問句比例」
    # 2026-11-30 使用者：長文第一段要先給結論，但「也不要每個文章都用這個開頭」→ 最近 5 篇中文長文的正文開頭 5 個字一樣就提醒（不擋）
    def _open5(it):
        z = (it.get('zh') or '').strip(); tt = (it.get('title') or '').strip()
        if tt and z.startswith(tt): z = z[len(tt):].strip()
        return re.sub(r'\s', '', z)[:5]
    op = {}
    for it in zh5: op.setdefault(_open5(it), []).append(it['id'])
    for k, ids in op.items():
        if k and len(ids) >= 2 and any(not it.get('posted') for it in zh5 if it['id'] in ids): notes.append(f'最近 5 篇中文長文有 {len(ids)} 篇正文用同一個開頭「{k}…」：{ids}。第一段要先給結論，但開頭的說法每篇換（2026-11-30 使用者：也不要每個文章都用這個開頭）')
    # 2026-12-20 v3：收尾和標題的形狀只看最近 5 篇、其中有還沒發的才提醒（原本看全部歷史，而且只認「這週看幾件事」，12/13 以後 16 篇有 8 篇「接下來看兩／三件事。第一…第二…」沒被抓到）
    pend = lambda ids: any(not it.get('posted') for it in zh5 if it['id'] in ids)
    closers = [it['id'] for it in zh5 if CLOSER.search(it.get('zh') or '') or LISTCLOSE.search(it.get('zh') or '')]
    if len(closers) >= 2 and pend(closers): notes.append(f'最近 5 篇中文長文有 {len(closers)} 篇用列點式「接下來看幾件事」收尾：{closers}。最多一篇；其他停在最重的那句判斷、把價位和推翻條件寫成一段連著的話，或只留一個開關（v3 6.6）')
    two = [it['id'] for it in zh5 if re.search(r'[，,]', re.sub(r'（[^）]*）|(?<=\d),(?=\d)', '', COLUMN.sub('', it['title'])))]   # 12/21：千分位逗號不算（「7,500 顆」被當成兩段式）
    cc = [it['id'] for it in zh5 if CONCL.search(it.get('zh') or '')]
    if len(cc) >= 2 and pend(cc): notes.append(f'最近 5 篇中文長文有 {len(cc)} 篇寫「先講結論」：{cc}。可以用（2026-12-20 使用者放寬），但連著用就是 11/18 被退的「每篇一個樣」，這篇換一種講法')
    if len(two) >= 4 and pend(two): notes.append(f'最近 5 篇中文長文有 {len(two)} 篇標題是「前半，後半」兩段式：{two}。換一種形狀：一句到底的判斷、懸著的問句、場景或時間點、對著讀者講、帶情緒的短開頭、一個數字（v3 6.8）')
    return err, notes


def check():
    R = json.load(open(os.path.join(ROOT, 'data', 'replies.json'), encoding='utf-8'))
    L = json.load(open(os.path.join(ROOT, 'data', 'latest.json'), encoding='utf-8'))
    err = [f'缺少 {k}' for k in ('date', 'data_date', 'edition', 'items') if k not in R]
    if R.get('data_date') != L['meta']['bar_date']: err.append(f'data_date {R.get("data_date")} 不是當期數據 {L["meta"]["bar_date"]}')
    ns, ids = set(), {}
    for it in R.get('items', []):
        tag = f'#{it.get("n")}'
        err += [f'{tag} 缺少 {k}' for k in NEED if k not in it]
        if it.get('n') in ns: err.append(f'{tag} 編號重複')
        ns.add(it.get('n'))
        # 小幫手用 id 記「已回覆」、也用 id 當回覆對象：接話（kind followup）要填對方那則留言的 id，不能沿用原文的（2026-11-07）
        key = (str(it.get('id')), it.get('mode') == 'quote')
        if key in ids: err.append(f'{tag} 和 #{ids[key]} 的 id 重複（接話要用對方留言的 id，回覆和引用同一則才可以共用）')
        ids[key] = it.get('n')
        if it.get('status') not in ('send', 'optional', 'skip'): err.append(f'{tag} status 只能是 send／optional／skip')
        if str(it.get('id')) not in str(it.get('url')): err.append(f'{tag} id 和網址對不上')
        # 2026-12-09 使用者：主動回覆每次都被 X 收起來的帳號停掉（watchlist.json stopped），接話照常
        # 2026-12-16：理由寫「自 YYYY-MM-DD 起」的從那天才擋（haliluya8911 加進來時，當天回他的那則已經發了）
        _st = stopped_accounts().get((it.get('author') or '').lower())
        if _st is not None and (R.get('date') or '') >= max(STOPPED_FROM, _st) and it.get('kind') != 'followup' and it.get('status') != 'skip':
            err.append(f'{tag} @{it.get("author")} 已停掉主動回覆（watchlist.json stopped）：改成 status skip，或不寫；他在我們帖子底下留言才接話')
        t = it.get('reply') or ''
        if it.get('status') == 'skip':
            if not it.get('note'): err.append(f'{tag} 跳過要寫原因（note）')
            continue
        if it.get('lang') not in ('zh', 'en'): err.append(f'{tag} 原文是 {it.get("lang")}：只回中文和英文貼文，請改成 skip')
        if not t and not (it.get('mode') == 'quote' and it.get('quote')): err.append(f'{tag} 沒有回覆內容')   # 只引用不回覆的可以留空（2026-11-06）
        if t and it.get('lang') == 'zh' and not it.get('posted') and REPLY_ONLY.search(t): err.append(f'{tag} 回覆 AI 腔（「說明」）：回覆直接把意思講出來，「說明」是長文的動作（voice.md 第四輪，2026-11-11）')
        rlim = 25000 if it.get('long') and not it.get('quote') else 420 if (it.get('followers') or 0) >= 30000 else 280   # 2026-11-15 使用者要長篇回覆（Premium）：回覆也可以 "long": true，X 先露前 280 字左右，重點放前面；2026-11-30 使用者：「大帳號的回覆字數限制可以再提高一點」，3 萬粉以上 280 → 420（約 210 個中文字），重點還是放前 280
        if t: err += [e for e in text_errors(tag + ' 回覆', t, it.get('lang'), rlim) if not ('打分數' in e and R.get('date', '') < PRAISE_FROM) and not (R.get('date', '') < GEMINI_1208 and re.search(r'改作業|「(?:最高|最貴|最便宜)的', e))]   # 2026-11-30（Gemini 審稿抓到）：原本用 it.get('posted') 想跳過「已發出」的，但回覆的 posted 存的是對方發文時間、每則都有，AI 腔／英文常用名／百分數三條其實從沒對回覆生效過；replies.json 每天換新，直接全擋   # 11/20 的新擋只管規則訂了之後寫的；replies.json 沒有「已發出」的標記，用檔案日期分   # 已發出的不用改（規則是發出之後才加的，2026-11-09）
        if t and not it.get('long') and ONE_LINE.search(t): err.append(f'{tag} 回覆一行裡有兩句（「{ONE_LINE.search(t).group(0)}」）：每句話換一行，見 voice.md 2026-11-08')
        if HASH.search(t): err.append(f'{tag} 回覆不加 hashtag（引用文和快訊才加）')
        # 2026-12-16 使用者問有沒有尷尬的：#197 寫了「用 AI 整理數據、在自媒體上講 BTC」，自己說用 AI，正好坐實別人罵的「AI 號」，也違反不透露個人資訊
        if t and (R.get('date') or '') >= '2026-12-17' and re.search(r'(我|我們|自己)[^。]{0,20}(用|靠|拿|叫|請) ?(AI|ChatGPT|GPT|Claude|Gemini|Grok)|(用|靠|拿|叫) ?(AI|ChatGPT|GPT|Claude|Gemini|Grok) ?(整理|寫|做|跑|生成|幫我)', t): err.append(f'{tag} 寫了自己用 AI：別人已經在罵「AI 號」，這等於自己承認；也不講自己怎麼做內容（使用者，2026-12-16）')
        q = it.get('quote')
        if q:
            lim = 25000 if it.get('long') else 280   # 2026-11-08：Premium 可以引用發長文（"long": true），X 先顯示前 280 字左右，重點放前面
            if weight(q) + 23 > lim: err.append(f'{tag} 引用文 {weight(q) + 23}/{lim}（含原文網址 23），超過')
            err += [e for e in text_errors(tag + ' 引用文', q, it.get('lang'), lim) if '太機械' not in e]
            if not HASH.search(q): err.append(f'{tag} 引用文結尾要帶 hashtag 關鍵詞（見 README「hashtag」）')
        if it.get('mode') not in (None, 'reply', 'quote'): err.append(f'{tag} mode 只能是 reply／quote')
        if it.get('mode') == 'quote' and not q: err.append(f'{tag} mode 是 quote 但沒有 quote 文字')
        # 2026-11-20 使用者：英文「只引用」（Gemini 看歷史：英文回覆和英文自說自話的短文 31–115 瀏覽，只有回大帳號的引用有量）。
        # 英文只做引用（mode quote）；別人回我們的英文接話（kind followup）照常回。2026-12-29 使用者：「引用不用卡條件」→ 拿掉 5 萬粉門檻
        # 2026-12-03 使用者：點名要回的英文帖可以用回覆（note 寫「使用者點名」）
        if (R.get('date') or '') >= '2026-11-20' and it.get('lang') == 'en' and it.get('kind') != 'followup' and it.get('status') != 'skip' and not (it.get('mode') != 'quote' and '使用者點名' in (it.get('note') or '')):
            if it.get('mode') != 'quote' or not q: err.append(f'{tag} 英文只做引用（2026-11-20 使用者：「只引用」）：改成 mode "quote"，或不回')
        if it.get('image') and not os.path.exists(os.path.join(ROOT, 'data', 'replies', f'{it["n"]}.png')):
            err.append(f'{tag} 有 image 但 data/replies/{it["n"]}.png 不存在（先跑 cards.py）')
    err += repeat_errors(R.get('items', []))
    return err + check_flash()


CERTAIN = re.compile(r'底(早就|已經|已)?(到了|出現|確認)|週期底已|見底了|第二波(真正)?開始|換手完成|該跌的(都)?跌完|熊市(已經)?結束|牛市(已經)?回來|bottom is (in|confirmed)|the bottom is in|bear market is over', re.I)
BIG = 250000   # 2026-11-07：X 對 25 萬粉以上帳號底下的回覆跑 AI 檢查（"llm slop" 標籤，14–30 天，對方收不到通知）


IMG_USE = {}   # (圖代號, 語言) → 今天用過的編號，repeat_errors 填、tone_notes 讀


def repeat_errors(items):
    """同一天的回覆／引用不能一字不差重複自己的句子（X 的 copypasta／duplicate 標籤）；25 萬粉以上的回覆要使用者自己改寫。"""
    err = []
    for it in items:
        if it.get('status') == 'skip': continue
        if (it.get('followers') or 0) >= BIG and it.get('mode') != 'quote' and it.get('reply') and it.get('status') != 'optional':
            err.append(f'#{it["n"]} @{it.get("author")} 有 {it["followers"]:,} 粉（25 萬以上）：回覆會被 X 跑 AI 檢查，改成 status "optional" 並在 note 請使用者用自己的話改寫，或改成引用（mode "quote"）')
    # 2026-11-08（帳號分析）：①有外推線／推算日期的圖不配（佐證圖 c-ev-* 畫「近 30 日速度外推」和「外推交叉 12/02」，等於在推未來日期）；
    # ②（11/27 起改成提醒）同一張圖、同一種語言原本一天只給一則（11/05 兩則 DVOL 回覆圖文幾乎一樣、隔 21 分鐘）；③太肯定的階段斷言要改成帶前提的說法
    try:
        _t = open(os.path.join(ROOT, 'data', 'next.js'), encoding='utf-8').read(); OLD = json.loads(_t[_t.index('{'):_t.rindex('}') + 1]).get('old') or {}
    except Exception: OLD = {}
    def chart_key(im):
        """同一張圖不管用新寫法（site.k）還是舊寫法（site.sel）都算同一張：舊代號用 data/next.js 的 old 對照表換成新版代號（2026-11-16 改截新版）"""
        st = im.get('site') or {}
        if st.get('k') or im.get('k'):
            k = st.get('k') or im.get('k'); m = st.get('m', im.get('m'))
            return f'{k}:m{m}' if m not in (None, 0) else k   # 2026-11-26：同一張卡的不同檢視（例：stk m=4 分組長條 vs 預設走勢）畫面不同，算不同的圖
        if st.get('sel'): return OLD.get(st['sel'].replace('#c-', '')) or st['sel']
        return im.get('chart')
    free = no_quota_accounts()   # 2026-11-15 使用者：no_quota 的帳號（Murphy）不受「同一張圖一天一次」限制，也不佔別人的那一次
    for it in items:
        if it.get('status') == 'skip' or not it.get('image'): continue
        # 2026-11-27 使用者看到 #128（英文引用）配圖標題是中文：英文的圖標題要英文、中文的要中文
        t = it['image'].get('title') or ''
        if it.get('lang') != 'zh' and re.search(r'[\u4e00-\u9fff]', t): err.append(f'#{it["n"]} 英文回覆的配圖標題是中文「{t}」，改成英文（卡片本身會照 lang 截英文版）')
        if it.get('lang') == 'zh' and t and not re.search(r'[\u4e00-\u9fff]', t): err.append(f'#{it["n"]} 中文回覆的配圖標題沒有中文「{t}」')
        if (it.get('author') or '').lower() in free:
            im = it['image']; sel = (im.get('site') or {}).get('sel') or im.get('chart')   # 外推圖只有舊版寫法才指得到
            if str(sel).startswith('#c-ev-'): err.append(f'#{it["n"]} 配圖 {sel} 有外推線和推算日期，不配（只放已經發生的走勢）')
            continue
        im = it['image']; key = (chart_key(im), 'zh' if it.get('lang') == 'zh' else 'en'); raw = (im.get('site') or {}).get('sel') or im.get('chart')
        if str(raw).startswith('#c-ev-'): err.append(f'#{it["n"]} 配圖 {raw} 有外推線和推算日期，不配（只放已經發生的走勢）')
        if key[0] is None: continue   # 自己畫的圖（custom、沒寫代號）沒辦法比
        # 2026-11-27 使用者：「一個圖使用限制可以按需要增加」：同一張圖一天一次的硬擋拿掉，改在 tone_notes 第 4 次起提醒
        IMG_USE.setdefault(key, []).append(it['n'])
    for it in items:
        if it.get('status') == 'skip': continue
        for k in ('reply', 'quote'):
            m = CERTAIN.search(it.get(k) or '')
            if m: err.append(f'#{it["n"]} {"回覆" if k == "reply" else "引用"}「{m.group(0)}」太肯定：改成帶前提的說法（例如「如果 6/30 是這輪的底…」「照過去三輪的時間…」）')
    K = 14; seen = {}; hit = {}
    for it in sorted(items, key=lambda x: x.get('n') or 0):   # 編號小的先：重複算在後寫的那則
        if it.get('status') == 'skip': continue
        for k in ('reply', 'quote'):
            t = re.sub(r'https?://\S+|@\w+|#\S+', '', it.get(k) or '')
            t = re.sub(r'[\s，。、,.!?！？：:；;（）()「」"\'…—-]', '', t.lower())
            for i in range(len(t) - K + 1):
                g = t[i:i + K]
                if g in seen and seen[g] != it['n']:
                    if not it.get('repeat_ok'): hit.setdefault((seen[g], it['n']), g)   # repeat_ok：兩則都已經發出去了，改不了
                else: seen.setdefault(g, it['n'])
    for (a, b), g in hit.items():
        err.append(f'#{a} 和 #{b} 有一樣的句子（「{g}…」）：數字可以一樣，說法要換（X 會把一字不差的重複標成 copypasta）')
    return err


# 2026-11-08 使用者：開頭常是「我和你差不多」「我這邊數據也是」，太機械、像 AI。第一句不要先附和／確認對方，直接講新東西。
ECHO = re.compile(r'我這邊(也|的數據也|看到的也|算的也)?|跟你(的)?(說的|讀數|數字)?(差不多|一樣|對得上|接近)|讀數跟你|數據也(是|一樣)|我也(看到|是這樣|算到)|^(同意|沒錯|對[，,]|確實)|'
                  r'\b(same|too|agreed?|either|as well|matches|lines? up|backs? (you|that|it) up)\b|^(yep|yeah|exactly|true|right)\b', re.I)


# 2026-11-20 使用者（貼 11/19 165 則角度分析）：AI 味在「同意＋補充」，第一句先幫原文打分數（這個觀察很準、拆出來很有用、這個說法我同意、好問題、只同意一半）。直接講自己的看法，見 voice.md「回覆角度的 AI 指紋」
GEMINI_1208 = '2026-12-08'   # 這天以前的 replies.json 已發出，不擋 TEACH 和「最高的 N%」
PRAISE_FROM = '2026-11-20'   # 這天以前的 replies.json（多半已發出）不擋 PRAISE
PRAISE = re.compile(r'^(好問題|只同意一半|同意)|(觀察|說法|拆法|對照|比喻|設計|問題|角度|分法|比較|整理|提醒|快照|習慣)[^，,\n]{0,4}?(做得|寫得|抓得)?(很|真|挺|蠻|超)?(準|好|妙|有用|貼切|實在|誠實|到位|完整|清楚)|(說法|觀點|看法|結論|這句)[^，,\n]{0,3}我(很|也)?(同意|認同|喜歡)|我(很|也)?(同意|認同)(你|他)?(的|這|說)|我(很)?喜歡(這|你)|'
                    r'^(great|good|fair|solid|nice) (point|question|call|take|catch)|\b(love|like) (this|the|your) (framing|take|breakdown|point)', re.I)


# 2026-11-08 使用者：「以後回覆，每句話換一行」。句號／問號／驚嘆號後面還有字就是兩句擠一行；句尾不加「。」。
ONE_LINE = re.compile(r'[。！？][^\n]|(?<!vs)(?<!e\.g)(?<!i\.e)(?<!U\.S)[.!?] +(?=[A-Z0-9$"“(])|。$', re.M)


def first_clause(t):
    return re.split(r'[，。！？\n]|[,.!?](\s|$)', t.strip(), maxsplit=1)[0]


# 2026-11-09 使用者：「以後文章比特幣就用 BTC，這種有英文的常用名詞就用英文，世界很少有人用中文比特幣，還有納斯達克這種詞」。hashtag（#比特幣）不算。
EN_NAMES = {'比特幣': 'BTC', '比特币': 'BTC', '以太坊': 'ETH', '以太幣': 'ETH', '那斯達克': 'Nasdaq', '納斯達克': 'Nasdaq', '標普': 'S&P 500',
            '輝達': 'Nvidia', '英偉達': 'Nvidia', '微策略': 'Strategy', '幣安': 'Binance', '貝萊德': 'BlackRock', '富達': 'Fidelity', '灰度': 'Grayscale'}
EN_NAME = re.compile(r'(?<!#)(' + '|'.join(EN_NAMES) + ')')


# 2026-12-08 Gemini 審 12/07 整天（voice.md 同日）：結尾像老師改作業、切開對方句子打分數、對大帳號帶嘲諷
TEACH = re.compile(r'最好(?:標|寫|加|補|附|註明|說|講|查)[^，。\n]{0,8}(?:一下|出處|清楚)|(?:這|那)(?:半句|句話?|點|段)[^。\n]{0,12}站(?:不|得)住|還是第一次看到')
REPLY_ONLY = re.compile(r'說明')   # 回覆才擋（長文 Murphy 式可以用，一篇最多兩處），voice.md 第四輪 2026-11-11


# 網站卡片寫明的限制（2026-12-14 產品 session #400）：這幾種講法數字或推論是錯的
SITE_CAVEAT = [
    (re.compile(r'投降.{0,20}(一成|10 ?%)|(多|高)(一成|10 ?%).{0,12}投降'), '投降的定義是認賠峰值比前一個多 25% 以上，不是一成／10%'),
    (re.compile(r'實物.{0,14}\d+(\.\d+)? ?%|\d+(\.\d+)? ?%.{0,10}實物'), '網站拆不出 ETF 實物申購的比例，不要寫「多少 % 是實物」'),
    (re.compile(r'流動性.{0,12}(轉正|轉增|回升|擴張).{0,20}(會漲|要漲|就漲|利多|跟著漲)'), '全球央行資產和 BTC 近三年相關是 −0.76，不能說流動性轉正 BTC 會漲'),
    (re.compile(r'(跌破|跌穿|跌到).{0,24}(成本|已實現價格).{0,24}(很快|快速|馬上|不久就|一下就)(站回|收回|拉回)'), '跌破已實現價格之後大的四次先再跌 29%–70%、132–384 天才站回（rupl m=2，#403），不寫很快站回'),
    (re.compile(r'(30 ?萬|三十萬|300K)顆?.{0,12}(離開|流出|搬出|提走|撤出)|交易所.{0,16}(30 ?萬|三十萬|300K)顆'), '12/11 Binance 換冷錢包 18.6 萬顆已加回，交易所 30 天淨流出現在約 20.5 萬顆，剩下大多是 Upbit 12/10 搬錢包（site-new.md 12/15）'),
    (re.compile(r'交易所.{0,14}(198 ?萬|1\.98 ?(M|百萬))|(198 ?萬|1\.98 ?M)顆?.{0,10}交易所'), '交易所餘額加回 Binance 冷錢包後約 207 萬顆、30 天 −9%，不是 198 萬（site-new.md 12/15）'),
    (re.compile(r'49 ?張.{0,12}(偏空|偏多|看空|看多)|(偏空|看空).{0,6}\d+ ?張.{0,4}(中|裡)?.{0,4}49'), '買點頁 27 張移到研究庫後是 38 張（偏空 21、偏多 4、中性 13），用當天數字（site-new.md 12/15 #410）'),
    (re.compile(r'\d+ ?張.{0,8}(偏空|偏多|看空|看多).{0,12}(所以|就會|會跌|會漲|機率|勝率)'), '市場全景／偏空張數是看法分布，不是漲跌機率（site-new.md 12/15 #417）'),
    (re.compile(r'(200 ?日|避險線).{0,16}52\.2|52\.2 ?%.{0,16}(200 ?日|避險線)'), '出場頁 200 日避險線那列 12/15 前方向寫反，52.2% 不用（site-new.md 12/15 #415）'),
    (re.compile(r'照賣壓進出|(能|可以|就能)賺.{0,4}\d+(\.\d+)? ?倍|(持有|拿著不動|囤幣).{0,6}(沒用|失效|不管用|過時|行不通)'), 'sx「照賣壓進出」回測只能說順勢在熊市少賠很多，不寫能賺幾倍、不寫持有失效；sx 本來就不進社群內容（RULES 6）'),
    (re.compile(r'(底部清單|[68八] ?[／/] ?8|八項).{0,30}亮.{0,2}盞|亮.{0,2}盞.{0,30}(底部清單|[68八] ?[／/] ?8|八項)'), '底部清單是我們自己挑的八項，不是 Glassnode 那九項，不要和「亮幾盞」混在一起講'),
]


def text_errors(tag, t, lang, lim=280):
    """一段要發出去的文字：字數、語言、簡體字、框架用詞、機械開頭。"""
    err = []
    if weight(t) > lim: err.append(f'{tag} {weight(t)}/{lim}，超過')
    if lang == 'en' and CJK.search(t): err.append(f'{tag}：英文的文字裡有中文')
    if lang == 'zh':
        if not CJK.search(t): err.append(f'{tag}：中文要用繁體中文')
        s = sorted(set(t) & SIMP)
        if s: err.append(f'{tag} 有簡體字：{"".join(s)}')
    if lang == 'zh' and EN_NAME.search(t):
        w = sorted(set(EN_NAME.findall(t))); err.append(f'{tag} 有英文常用名的詞要用英文：' + '、'.join(f'{x}→{EN_NAMES[x]}' for x in w) + '（voice.md 用詞，2026-11-09）')
    if BAN.search(t): err.append(f'{tag} 提到出場框架或買賣動作：{BAN.search(t).group(0)}')
    if TEACH.search(t): err.append(f'{tag} 「{TEACH.search(t).group(0)}」：像在改作業或給對方打分數，講完自己的讀數就停，不教對方怎麼寫、不評他哪句站不站得住（2026-12-08 Gemini 審 12/07）')
    if FINDING_ID.search(t): err.append(f'{tag} 寫了發現的原始代號「{FINDING_ID.search(t).group(0)}」：改成「11/16 第一則發現」／"finding 1 of Nov 16"，或直接寫結論（網站 #235，2026-11-19）')
    if lang == 'zh' and CANDLE.search(t): err.append(f'{tag} 「{CANDLE.search(t).group(0)}」：K 線漲是綠色，寫綠 K 或直接寫收漲（2026-12-14 使用者）')
    if lang == 'zh' and CHENG.search(t): err.append(f'{tag} 「{CHENG.search(t).group(0)}」改成百分數（2026-11-17 使用者：幾成都換成百分數）')
    err += [f'{tag} {why}（「{rx.search(t).group(0)}」，site-new.md 2026-12-14）' for rx, why in SITE_CAVEAT if rx.search(t)]
    if BRAND.search(t): err.append(f'{tag} 品牌名寫 Daybreak，不寫「破曉」（2026-11-12 使用者）')
    if ROBOT.search(t): err.append(f'{tag} 太機械（「{ROBOT.search(t).group(0)}」）：先回應對方、用「我」，見 README「要有人味」')
    if AI_WORDS.search(t): err.append(f'{tag} AI 腔（「{AI_WORDS.search(t).group(0)}」）：見 voice.md「真人說話，不要 AI 腔」')
    m = ECHO.search(first_clause(t))
    if m: err.append(f'{tag} 開頭先附和（「{m.group(0)}」）：第一句直接講新東西，見 voice.md 2026-11-08')
    m = PRAISE.search(first_clause(t))
    if m: err.append(f'{tag} 開頭先幫原文打分數（「{m.group(0)}」）：不先肯定再補充，直接講自己的看法（voice.md「回覆角度的 AI 指紋」，2026-11-20）')
    return err


def known_accounts():
    """ops/log/ 裡回覆過的對象（不含今天）＝熟帳號。ops/log/ 2026-11-08 起在私人倉庫。"""
    import glob
    import opsprivate
    R = json.load(open(os.path.join(ROOT, 'data', 'replies.json'), encoding='utf-8'))
    out = set()
    for f in glob.glob(os.path.join(opsprivate.path('log'), '2*.json')):
        if os.path.basename(f)[:10] >= R.get('date', '9'): continue
        for p in json.load(open(f, encoding='utf-8')).get('posts', []):
            if p.get('kind') in ('reply', 'followup') and p.get('to'): out.add(p['to'].lower())
    return out


STOPPED_FROM = '2026-12-09'


def stopped_accounts():
    """私人 watchlist.json 的 stopped：主動回覆每次都被 X 收起來、2026-12-09 使用者決定停掉的帳號。讀不到就當沒有。"""
    try:
        import opsprivate
        W = json.load(open(opsprivate.path('replies', 'watchlist.json'), encoding='utf-8'))
        return {h.lower(): ((re.search(r'自 (\d{4}-\d{2}-\d{2}) 起', str(v)) or [None, ''])[1]) for h, v in (W.get('stopped') or {}).get('accounts', {}).items()}
    except Exception:
        return {}


def no_quota_accounts():
    """私人 watchlist 標 no_quota 的帳號：（「3 萬粉以上一天 1–2 則」11/27 起取消），也不算進熟帳號比例（2026-11-14 起）；同一張圖一天一次也不算他（2026-11-15）。讀不到就當沒有。"""
    try:
        import opsprivate
        W = json.load(open(opsprivate.path('replies', 'watchlist.json'), encoding='utf-8'))
        return {a['handle'].lower() for a in W.get('accounts', []) if a.get('no_quota')}
    except Exception:
        return set()


def image_title_notes(items):
    """配圖標題（不擋，2026-12-07 使用者選 A 版：「以後回覆圖都是這個標準」）：上面是卡片的大數字＋一句結論，
    標題要寫結論句；寫成卡片名稱就跟卡片自己的標題重複。"""
    try:
        _t = open(os.path.join(ROOT, 'data', 'next.js'), encoding='utf-8').read(); D = json.loads(_t[_t.index('{'):_t.rindex('}') + 1])
        names = {x['k']: {x.get('zh', ''), x.get('en', '')} for c in D['site']['chapters'] for g in c.get('groups') or [] for x in g.get('charts') or []}
    except Exception: return []
    norm = lambda t: re.sub(r'[\s（）()：:、，,.。]', '', t or '').lower()
    out = []
    for it in items:
        im = it.get('image') or {}; k = (im.get('site') or {}).get('k')
        if it.get('status') == 'skip' or not k or not im.get('title'): continue
        if any(norm(im['title']) == norm(nm) or (nm and norm(im['title']) in norm(nm)) for nm in names.get(k, ())):
            out.append(f'#{it["n"]} 配圖標題「{im["title"]}」是卡片名稱：上面那段是大數字＋一句結論，標題改寫成白話結論（例：「一天賠掉的錢，是過去一年獲利的 2.8%，有資料以來最高」），卡片名稱圖上已經有了（RULES 第 5 節）')
    return out


def tone_notes(items):
    """整批回覆的 AI 腔提醒（不擋）：單則看不出來，排在一起才看得出是同一個模板。"""
    R = [it for it in items if it.get('status') != 'skip' and it.get('reply')]
    if len(R) < 5: return []
    n = len(R); out = []
    def share(f): return sum(1 for it in R if f(it['reply'])) / n
    for name, rx in (('自問自答', SELFQA_SHORT), ('簡報式過渡', BRIDGE), ('直譯腔', FANYI)):   # 2026-11-20 Gemini 三篇改稿
        hit = [it.get('n') for it in R if rx.search(it['reply'])]
        if hit: out.append(f'{name}：{hit}，直接講（voice.md「去 AI 味第五輪」）')
    c = [it['n'] for it in R if CONTRAST.search(it['reply'])]
    if len(c) > max(1, n // 10): out.append(f'對比句（不是 X 是 Y／X 和 Y 是兩回事／not X）{len(c)} 則：{c}，一批裡偶爾一兩次，其他改直述（2026-11-20）')
    # 2026-11-20 使用者（11/19 角度分析）：長度要亂，不少回覆只要一句、20 字上下；角度別都寫成「同意＋補」；方向題別都縮回「不替人答」
    one = [it for it in R if len([x for x in it['reply'].strip().split('\n') if x.strip()]) == 1 and (len(re.sub(r'\s', '', it['reply'])) <= 25 if it.get('lang') != 'en' else len(it['reply']) <= 90)]
    # 2026-12-22 使用者定案：長度放短、像平常聊天（RULES.md 4-1），大帳號 45／25 字下限的提醒拿掉
    ang = [it['n'] for it in R if it.get('kind') != 'followup' and re.search(r'同意|補|順著', it.get('angle') or '')]
    if len(ang) > max(3, n * 3 // 10): out.append(f'角度寫成「同意／補／順著」{len(ang)} 則：{ang[:15]}…，角度寫態度（吐槽、心涼、好笑、哪點講對、想知道他什麼），不要每則都補一層數據')
    dodge = [it['n'] for it in R if re.search(r'不替人答|不猜|不答|兩種讀法都', it['reply'])]
    if len(dodge) > 2: out.append(f'「不替人答／不猜」{len(dodge)} 則：{dodge}，方向題可以給一句帶感受的看法（這位置誰都不敢喊），不給價位和買賣就好''')
    dec = [it['n'] for it in R if DECIMAL.search(re.sub(r'\d+\.\d\s?萬', '', it['reply']))]   # 「7.2 萬」這種價位不算小數
    if len(dec) > max(2, n // 10): out.append(f'帶小數的回覆 {len(dec)} 則：{dec[:15]}，不寫小數，用約數（「快 10 萬顆」「約 20%」）（RULES.md 3-4）')
    # 2026-11-08 使用者：回覆要有深度、嚴謹、有態度、有觀點。「短回覆約三分之一」只看接話；回別人原創太短的另外列出來。
    F = [it['reply'] for it in R if it.get('kind') == 'followup']
    # 2026-11-29：「接話短回覆四分之一」提醒拿掉（使用者選 Grok：本文至少 45 字）
    # 2026-11-09 使用者：「回覆更是這樣，多說觀點和結論，數據少量支持就行，不然很像數據機器人」。日期（11/06、2025/10）、年份、網址、「200 日均線」「30 天」這種名稱不算數字。
    NUM = re.compile(r'(?<![\d/.A-Za-z])(?!(?:19|20)\d\d(?![\d,]))\d[\d,]*(?:\.\d+)?(?![\d/])(?!-day|-week| ?(?:日|週)均線| ?天| ?月| ?條| ?則| ?輪| ?年)')   # 年份、200 日均線、30 天、6 月、第 5 條這種名稱不算
    many = [it['n'] for it in R if len(NUM.findall(re.sub(r'https?://\S+', '', it['reply']))) > 2]
    if many: out.append(f'數字超過 2 個：{many[:20]}，一則最多 2 個、大部分 1 個（RULES.md 3-4）')
    # 2026-11-20 使用者：「現在的回覆好像又幾乎沒有數據了，走到另一個灌水的極端」「按照 10% 的比例調整」。沒數字的中文回覆 11/19 是 55%。
    # 方向：大部分帶一個對方沒有的讀數撐看法、翻成白話；沒數字的（閒聊、短接話）抓 10% 左右。只提醒、不擋。日期、年份不算數字，「連 192 天」算。
    zh = [it for it in R if it.get('lang') == 'zh']
    if len(zh) >= 8:
        def has_num(t):
            t = re.sub(r'https?://\S+|@\w+|\d+/\d+|(?<!\d)(?:19|20)\d\d(?![\d,.%])\s*年?', '', t)
            return bool(re.search(r'\d', t))
        # 2026-12-22：不看整批比例（取代「三成是下限」），看類型：聊天、吐槽、觀點預設不放數字，見下面 vent、view
        # 2026-12-04 使用者：「很多時候對方只是吐槽、宣洩，或者表達和數據沒太多關係……而不是一直貼數據出去」。summary 第一句寫對方在表達什麼（RULES.md 3-1）
        vent = [it['n'] for it in zh if re.match(r'\s*(?:在我們[^：]{0,30}底下[：:]\s*)?(?:吐槽|宣洩|自嘲|玩笑|開玩笑|感慨|抱怨|閒聊)', it.get('summary') or '') and has_num(it['reply'])]
        if vent: out.append(f'對方在吐槽／宣洩／開玩笑，回覆卻帶數字：{vent}，接他的情緒和梗、像朋友回一句人話，不貼數據、不糾正他隨口講的數字（RULES.md 3-1，12/04）')
        view = [it for it in zh if re.match(r'\s*(?:觀點|聊天|接話|同意)', it.get('summary') or '')]
        vn = [it['n'] for it in view if has_num(it['reply'])]
        if len(view) >= 5 and len(vn) > len(view) // 4: out.append(f'對方在講觀點、聊天，回覆帶數字 {len(vn)}/{len(view)} 則：{vn[:20]}，預設不放，少了數字就不成立才放（RULES.md 3-1、3-4，12/22）')
    # 2026-11-26 使用者轉 Gemini 評語（#81 AiCoinzh）：「你看 A，還是看 B？」二選一反問收尾是硬塞互動
    ab = [it['n'] for it in R if re.search(r'還是[^\n？?]{1,30}[？?]\s*$|\bor\b[^\n?]{1,40}\?\s*$', it['reply'])]
    if ab: out.append(f'二選一反問收尾（是 A 還是 B？）{len(ab)} 則：{ab}，想知道就直接問一件事，不想知道就停在上一句（voice.md 2026-11-26）')
    q = share(lambda t: QEND.search(t))
    if q > 0.15: out.append(f'問句收尾 {q:.0%}：不為互動硬塞問句，真的想知道答案才問（2026-11-20 起，取代 11/17「能問就問」）')
    if share(lambda t: re.search(r'[。.]\s*$', t)) > 0.5: out.append('超過一半句尾有句號：手機上打字通常不加')
    # 2026-11-09 第二輪（voice.md「去 AI 味第二輪」）：11/08 禁掉附和開頭之後，第一行長出「X 是真的，但」這種讓步開頭（當天 26%）；第三行「所以」收結論（26%）；口頭禪；長度、行數太整齊
    CONCEDE = re.compile(r'是真的|確實|^(對|是)[，,]|沒錯|說得對|說得通|對得上|這點你|這點同意|同意這點|is real|isn\'t the only|isn\'t wrong|fair,? but|^(True|Fair)\b|\bthough$', re.I)
    cc = [it['n'] for it in R if CONCEDE.search(it['reply'].strip().split('\n')[0])]
    if len(cc) > 3: out.append(f'第一行讓步開頭（是真的，但／沒錯／說得對／isn\'t the only／though）{len(cc)} 則：{cc}，一天兩三則就好，直接講不同意的點或新東西')
    # 2026-12-02 使用者轉來的整天審稿（RULES.md 3-3、4-2、4-7、4-8）：在抓別人的錯、引原話點評、口頭禪、大帳號長成同一個三行
    judge = [it['n'] for it in R if re.search(r'對不上帳|對不太上|接不上|不一定好套|沒什麼關係', it['reply'])]
    if judge: out.append(f'替對方判對錯的字（對不上帳／接不上／不一定好套／沒什麼關係）{judge}：把另一邊的帳擺出來讓對方自己對，說法看情況換，不套固定句子（RULES.md 3-3）')
    qo = [it['n'] for it in R if re.search(r'^[^\n]{0,6}(跟|對)?「[^」\n]{1,20}」(這|那)?(半句|幾個字|這點|那段|那句)?', it['reply'].strip())]
    if len(qo) > 3: out.append(f'引對方原話再點評的開頭 {len(qo)} 則：{qo}，一批 3 則以內，直接講自己看到的事實（RULES.md 4-2）')
    dui = [it['n'] for it in R if re.search(r'對(得|不|不太)上', it['reply'])]
    if len(dui) > 3: out.append(f'「對得上／對不上」{len(dui)} 則：{dui}，一批 3 次以內（RULES.md 4-7）')
    B3 = [it for it in R if it.get('kind') != 'followup' and (it.get('followers') or 0) >= 30000 and it.get('lang') == 'zh']
    shape = [it['n'] for it in B3 if len([x for x in it['reply'].strip().split('\n') if x.strip()]) == 3 and re.search(r'(要等|哪天|之前).{0,40}才|^以前|前三輪', it['reply'].strip().split('\n')[-1])]
    if len(B3) >= 4 and len(shape) > len(B3) // 2: out.append(f'回大帳號 {len(shape)}/{len(B3)} 則都是「接話＋數據＋要等…才算／以前…」三行：要有長有短，有的講完事實就停（RULES.md 4-1、4-7）')
    so = [it['n'] for it in R if re.search(r'(^|\n)(所以|So\b)', it['reply'])]
    if len(so) > max(3, n // 5): out.append(f'有一行用「所以／So」開頭 {len(so)} 則：{so}，結論已經在第一行，最後一行放細節或留白')
    PET = {'比較像': 3, '真的': 3, '其實': 3, '我覺得': 3, 'to me': 2, 'though': 2, "I don't think": 2}
    pets = []
    for w, m in PET.items():
        k = sum(1 for it in R if re.search((r'\b' if w[0].isascii() else '') + re.escape(w) + (r'\b' if w[-1].isascii() else ''), it['reply']))
        if k > m: pets.append(f'{w} {k} 則')
    if pets: out.append('口頭禪：' + '、'.join(pets) + '，換著講（就是／八成／應該是／看起來像／my guess is／probably）')
    # 2026-12-03 使用者轉來的整天審稿（RULES.md 3-5、4-3、4-7）：冒號先下標籤、名詞＋括號科普、免責尾巴、點題金句收尾、帳／約數口頭禪
    zh_r = [it for it in R if it.get('lang') == 'zh']
    col = [it['n'] for it in zh_r if re.search(r'^[^：\n]{4,}：', re.sub(r'https?://\S+', '', it['reply']).strip())]
    if len(col) > max(3, len(zh_r) // 12): out.append(f'第一行用全形冒號先下標籤再解釋（「A 很 X，B 很 Y：…」）{len(col)} 則：{col}，一批一成以內，改用逗號順著講，或刪掉前面的鋪陳直接進重點（RULES.md 4-7）')
    gloss = [it['n'] for it in zh_r if re.search(r'（[^）\n]{2,30}(的那種|那種)）|，就是[^，\n]{1,12}的(保單|那種|那批)|這個(指數|指標|數)(講|說|量)的是|，算的是', it['reply'])]
    if len(gloss) > 2: out.append(f'名詞後面補括號或半句定義 {gloss}：對方不熟的詞直接換成白話、不提名詞；對方自己在用的詞直接用、不解釋（RULES.md 3-5）')
    disc = [it['n'] for it in zh_r if re.search(r'(^|\n)[^\n]{0,16}(只當讀值|只當參考|僅供參考|當參考就好)\s*$', it['reply'])]
    if disc: out.append(f'免責尾巴 {disc}：「只當讀值」這種單獨一行拿掉；口徑真的要講，併進數字那句（「推算約…」）（RULES.md 4-3）')
    multi = [it for it in zh_r if len([x for x in it['reply'].split('\n') if x.strip() and not x.startswith('http')]) >= 2]
    punch = [it['n'] for it in multi if (lambda L: len(L) <= 18 and not re.search(r'\d', L) and not L.endswith(('？', '?')))([x for x in it['reply'].split('\n') if x.strip() and not x.startswith('http')][-1].strip())]
    if len(multi) >= 8 and len(punch) > len(multi) // 6: out.append(f'最後一行是不帶數字的短句 {len(punch)}/{len(multi)} 則：{punch}，裡面是比喻或點題總結的（「柴早就堆好了」「兩邊總有一邊要先讓步」）一天留兩三則，其他事實講完就停；補一句事實或口徑的（「這還是今天這一插之前的數字」）不用改（RULES.md 4-3）')
    acc = [it['n'] for it in zh_r if re.search(r'帳(上|本|面)|的帳|帳很', it['reply'])]
    if len(acc) > 5: out.append(f'「帳／帳上／帳本」{len(acc)} 則：{acc}，「另一邊的帳」是方向不是用詞，一批 5 則以內（RULES.md 4-7）')
    approx = [it['n'] for it in zh_r if re.search(r'多半|左右|上下', it['reply'])]
    if len(approx) > max(5, len(zh_r) // 8): out.append(f'「多半／左右／上下」{len(approx)} 則：約數換著寫（快、約、不到、出頭、將近、一半、三分之一），或乾脆不寫數字（RULES.md 3-4、4-7）')
    Z = [len(re.sub(r'\s', '', it['reply'])) for it in R if it.get('lang') == 'zh']
    if len(Z) >= 8 and pstdev(Z) / mean(Z) < 0.35: out.append(f'中文回覆長度太整齊（{min(Z)}–{max(Z)} 字，CV {pstdev(Z) / mean(Z):.2f}）：要有一行的、也有五行的')
    la = Counter(len([x for x in it['reply'].strip().split('\n') if x.strip()]) for it in R)   # 11/30 Gemini：34 則全是 2 行，接話也算進來
    if len(R) >= 10 and la.most_common(1)[0][0] != 1 and la.most_common(1)[0][1] / len(R) > 0.7: out.append(f'全部回覆 {la.most_common(1)[0][1]}/{len(R)} 則都是 {la.most_common(1)[0][0]} 行：接話可以混一些一行的短接、偶爾三行，行數要亂')
    ln = Counter(len(it['reply'].strip().split('\n')) for it in R if it.get('kind') != 'followup')
    if ln and ln.most_common(1)[0][0] != 1 and ln.most_common(1)[0][1] / sum(ln.values()) > 0.5: out.append(f'回原創的回覆 {ln.most_common(1)[0][1]}/{sum(ln.values())} 則都是 {ln.most_common(1)[0][0]} 行：行數要亂')
    for it in items:   # 2026-11-06：長貼文那套逐句提醒，回覆和引用也跑
        if it.get('status') == 'skip': continue
        for k in ('reply', 'quote'):
            if it.get(k): out += sentence_notes(f'#{it["n"]} {"回覆" if k == "reply" else "引用"}', it[k])
    known = known_accounts()   # 2026-11-06：熟帳號三成、新帳號七成（接續對話不算）
    rp = [it for it in R if it.get('kind') != 'followup' and it.get('mode') != 'quote' and it.get('status') == 'send']   # 可選的不算
    known -= no_quota_accounts()   # 2026-11-14 使用者：no_quota 的帳號也不算熟帳號比例
    try:   # 2026-11-30 使用者：固定名單（帶得來關注度）照回，不算熟帳號；其他熟帳號一天 5 則以內
        import opsprivate
        known -= {a['handle'].lower() for a in json.load(open(opsprivate.path('replies', 'watchlist.json'), encoding='utf-8')).get('accounts', [])}
    except Exception: pass
    kn = [it['author'] for it in rp if it.get('author', '').lower() in known]
    if len(kn) > 5: out.append(f'固定名單以外的熟帳號回原創 {len(kn)} 則（{", ".join(kn[:12])}…）：一天 5 則以內，其餘回新帳號；接話、固定名單不算（2026-11-30 使用者）')
    # 2026-11-09 晚上使用者同意（當天成效：3 萬粉以上互動率 0.07%、1k–3 萬粉 2.83%；69 則裡 39 則零互動）：一天 35–40 則、曝光型 1–2 則且配圖、引用最多 2 則
    live = [it for it in items if it.get('status') != 'skip']
    free = no_quota_accounts()
    big = [it for it in live if it.get('kind') != 'followup' and it.get('mode') != 'quote' and (it.get('followers') or 0) >= 30000
           and (it.get('author') or '').lower() not in free]
    # 2026-11-27 使用者：「大帳號不設限」，取消「3 萬粉以上一天 1–2 則」的提醒（1 小時內、一律配圖照舊）
    noimg = [it['n'] for it in big if not it.get('image')]
    # 2026-11-30 使用者：「恢復 1 萬粉以上配圖」（11/29 晚照 Grok 拿掉之後，11/30 早上 76 則回原創只配 2 張，連十幾萬粉的大帳號都沒配）
    # 2026-12-09 使用者：配圖改成「圖本身是重點才配」，不分粉絲數（12/08 配圖 24 則，對方回話 0、回追 1），這條提醒拿掉
    noimg = []
    # 2026-11-13 使用者同意：配圖門檻從 3 萬粉降到 1 萬粉（依據見私人倉庫 ops/replies/README.md）
    mid = [it['n'] for it in live if it.get('kind') != 'followup' and it.get('mode') != 'quote' and 10000 <= (it.get('followers') or 0) < 30000
           and not it.get('image') and '不配圖' not in (it.get('note') or '')]
    # 1 萬–3 萬粉的沒配圖提醒拿掉：配圖不強制、只有大帳號優先（RULES.md 5，2026-11-30 使用者）

    if any(it.get('image') for it in items):
        many = {k: v for k, v in IMG_USE.items() if len(v) > 3}
        for (k, lang), ns in many.items(): out.append(f'同一張圖 {k}（{lang}）今天用了 {len(ns)} 次：{ns}，可以再用，但看看有沒有更貼的圖、文字別跟前幾則同一個讀法（11/27 使用者：用量按需要增加）')
    # 2026-11-15 使用者同意：回覆以中文為主，英文三成以內（依據見私人倉庫 ops/replies/README.md）
    rr = [it for it in live if it.get('kind') != 'followup' and it.get('mode') != 'quote']
    en = [it['n'] for it in rr if it.get('lang') == 'en']
    if len(rr) >= 5 and len(en) / len(rr) > 0.3: out.append(f'英文回覆 {len(en)}/{len(rr)} 則，超過三成：英文只回 2 小時內、網站有圖能回應的，其餘改找中文')
    qn = [it['n'] for it in live if it.get('mode') == 'quote']
    if len(qn) > 2: out.append(f'引用 {len(qn)} 則：{qn}，一天最多 2 則')
    # 2026-12-29 使用者：「觀點才是別人看你的核心，而不是新聞分發器」：引用第一句寫判斷，不重講原帖（提醒，不擋）
    rq = [it['n'] for it in live if it.get('mode') == 'quote' and quote_retells(it)]
    if rq: out.append(f'引用第一行在重講對方說了什麼：{rq}，改成第一句就是我們的判斷（RULES.md 第 2 節「引用」，12/29）')
    # 2026-11-19 使用者：「不設定上限」，每日則數不再提醒
    im = sum(1 for it in R if it.get('image')) / n
    if im > 0.5: out.append(f'配圖 {im:.0%}：只有圖本身就是重點時才配')
    SITE = {'rpl': 'onchain #c-rpl', 'sec': 'onchain #c-sec', 'ad': 'flows #c-ad', 'lthloss': 'onchain #c-lthloss', 'bands': 'onchain #c-sthband',
            'sopr': 'onchain #c-sopr', 'agecost': 'cycle #c-agecost', 'etf': 'flows #c-etf', 'cbp': 'flows #c-pr-us', 'liq': 'deriv #c-liq'}   # 2026-11-07：網站有的圖優先用原圖；2026-11-08 表觀需求搬到資金版（手機寬度截圖只畫目前那一版，版面要寫對）
    for it in R:
        c = (it.get('image') or {}).get('chart')
        if c in SITE: out.append(f'#{it["n"]} 配圖用 cards.py 的 {c}，網站有原圖（{SITE[c]}）：改成 site_cards.py')
    # 2026-11-11 第四輪（有人留言「太AI了吧老哥」）：性格版長出新模板：每則都是 反應→數據→「說明」→條件句／造句收尾，三四行
    O = [it for it in R if it.get('kind') != 'followup' and it.get('mode') != 'quote']
    if len(O) >= 6:
        long_ = [it['n'] for it in O if len(it['reply'].strip().split('\n')) >= 3]
        if len(long_) / len(O) > 0.85: out.append(f'回原創的回覆 {len(long_)}/{len(O)} 則有三行以上：兩到三行就好，整批同一個長度就是模板（voice.md 第四輪；11/29 起門檻放寬）')
        cond = [it['n'] for it in O if re.search(r'(要是|如果|等.{1,25}(才|再)|之前，|\bif\b|\buntil\b|\bonce\b)[^\n]*$', it['reply'].strip(), re.I)]
        if len(cond) / len(O) > 0.8: out.append(f'最後一行是條件句（要是…就／等…才／…之前）{len(cond)} 則：{cond[:15]}，條件句和歷史比例換著用，整批都是條件句就是模板（11/29 使用者選 Grok：最後一句放條件或歷史比例；門檻從五分之一放寬）')
        qo = [it['n'] for it in O if re.match(r'\s*[「"“]', it['reply'])]
        if len(qo) > max(1, len(O) // 5): out.append(f'用「」撿對方原話開頭 {len(qo)} 則：{qo}，一天五分之一就好（voice.md 第四輪）')
    # 2026-11-11 使用者：「絕對不能用模板」。每則算一個形狀（怎麼開、幾行、怎麼收），同一個形狀太多就是模板
    def shape(t):
        L = [x.strip() for x in t.strip().split('\n') if x.strip()]
        f, l = L[0], L[-1]
        op = ('引原話' if re.match(r'[「"“]', f) else '數字' if re.match(r'[\d$]', f) else '問句' if re.search(r'[？?]$', f)
              else '反應' if re.match(r'(哈|欸|嗯|對|喔|啊|honestly|huh|ha\b|fair|ouch)', f, re.I)
              else '表態' if re.search(r'我(先|倒|不同意|同意|沒想過|也有點|覺得更|看)|有意思|意外|先緩|先不說|倒不至於|is the part|bugs me|careful', f, re.I) else '直講')
        cl = ('問句' if re.search(r'[？?]$', l) else '條件' if re.search(r'(要是|如果|等.{1,25}(才|再)|之前|\bif\b|\buntil\b|\bonce\b)', l, re.I)
              else '短句' if len(L) > 1 and len(l) <= 14 else '事實')
        return (op, '3+' if len(L) >= 3 else str(len(L)), cl)
    if len(O) >= 6:
        sh = Counter(shape(it['reply']) for it in O)
        (k, c), = sh.most_common(1)
        if c > max(2, len(O) // 4) and k != ('直講', '1', '事實'):   # 一行直講是 12/22 起的預設，不算模板
            who = [it['n'] for it in O if shape(it['reply']) == k]
            out.append(f'同一個形狀（{k[0]}開頭、{k[1]} 行、{k[2]}收尾）{c}/{len(O)} 則：{who}，這就是模板，改掉一半（voice.md「寫之前 60 秒」第 0 條）')
        for name, i in (('開法', 0), ('收法', 2)):
            cc = Counter(shape(it['reply'])[i] for it in O)
            for v, m in cc.items():
                if v not in ('直講', '事實') and m / len(O) > 0.25: out.append(f'{name}「{v}」{m}/{len(O)} 則，超過四分之一：換別的（voice.md 第 0 條）')
    # 2026-11-29 使用者把當天 253 則丟給 Gemini 審稿（voice.md 11/29 條）：單看像真人、排在一起是模板；還有星期寫錯、萬顆層前後矛盾。只提醒、不擋
    nothread = [it['n'] for it in R if it.get('kind') == 'followup' and it.get('thread') not in ('ours', 'chain')]
    if nothread: out.append(f'接話沒標 thread {nothread[:15]}：我們原創底下的寫 "thread": "ours"、其他串寫 "chain"，小幫手照這個排先後（2026-11-30 使用者）')
    ha = [it['n'] for it in R if re.match(r'\s*(哈|欸|對[，,啊])', it['reply'])]
    if len(ha) > max(3, n // 10): out.append(f'「哈／欸／對啊」開頭 {len(ha)} 則：{ha}，可以用（12/22 放寬），連著用就是新模板')
    # 2026-12-22 使用者：「需要讓說話更自然，更像真人」。長度、轉折、示範句被用爛，都只提醒（RULES.md 4-1、4-3、4-8）
    for name, G, lim in (('接話', [it for it in R if it.get('kind') == 'followup' and it.get('lang') == 'zh'], 35), ('主動回覆', [it for it in R if it.get('kind') != 'followup' and it.get('mode') != 'quote' and it.get('lang') == 'zh'], 50)):
        z = sorted(len(re.sub(r'\s', '', it['reply'])) for it in G)
        if len(z) >= 5 and z[len(z) // 2] > lim: out.append(f'{name}長度中位 {z[len(z) // 2]} 字，太長：接話多半 25 字以內、主動多半 25–45 字，想「當面會這樣講嗎」，補充那半句先刪（RULES.md 4-1）')
    tz = [it['n'] for it in R if re.search(r'只是|不過|反而|其實|倒是|倒不', it['reply'])]
    if len(tz) > max(3, n * 3 // 20): out.append(f'轉折詞（只是／不過／反而／其實／倒是）{len(tz)}/{n} 則：{tz[:20]}，別人留言大約 7%，直接講那一句就好（RULES.md 4-3）')
    for w in ('哈哈', '太真實了', '不敢講', '我也越', '有點感慨', '歡迎常來'):
        hw = [it['n'] for it in R if w in it['reply']]
        if len(hw) > 3: out.append(f'「{w}」{len(hw)} 則：{hw}，示範句被用成模板了，一天兩三則就好（RULES.md 4-8）')
    for who in sorted({it.get('writer') or 'claude' for it in R}):   # 分寫手算：Claude 和 Gemini 各自的習慣不同
        W_ = [it for it in R if (it.get('writer') or 'claude') == who]
        yd = [it['n'] for it in W_ if re.search(r'要等[^\n]{0,40}(才|再)', it['reply'].strip().split('\n')[-1])]
        if len(W_) >= 9 and len(yd) > len(W_) // 3: out.append(f'{who} 的回覆最後一行「要等…才算」{len(yd)}/{len(W_)} 則：{yd[:15]}，超過三分之一就是模板；條件句、歷史比例、事實講完就停，三種換著用（11/29 Gemini 那批 32/70）')
    dao = [it['n'] for it in R if re.search(r'倒(是|還|沒)', it['reply'])]
    if len(dao) > 5: out.append(f'「X 倒 Y」轉折 {len(dao)} 則：{dao[:12]}，少用（11/29）')
    pre = [it['n'] for it in R if re.search(r'真(要|的)(砸|賣|跌|拋)[^\n]{0,20}(不會|也就|頂多)', it['reply'])]
    if pre: out.append(f'接近預判的寫法（真要砸…不會／也就）{pre}：改講已知的事實或日期（11/29）')
    ABBR = re.compile(r'\b(STH|LTH|SOPR|MVRV|NUPL|CVDD|RSI|ATR|OI|URPD|aSOPR|RHODL|NVT|SSR|CDD|HODL)\b')
    ab2 = [it['n'] for it in R if len(set(ABBR.findall(it['reply']))) >= 2]
    if ab2: out.append(f'一則疊兩個以上指標縮寫 {ab2}：一則最多一個指標名，用白話講（「剛買進的那批人連 23 天在賠錢賣」，11/29）')
    guess = [it['n'] for it in R if re.search(r'猜不到|不敢猜|猜不了|押不了|說不準|我不敢|就不敢猜|[^\n，,]{1,8}不知道[，,]', it['reply'])]
    if len(guess) > 2: out.append(f'「X 猜不到，Y 倒是…」{len(guess)} 則：{guess}，連著看像免責機器人，一天兩則就好，其他直接講 Y（11/29）')
    # 「A 是 A，只是 B」的提醒 11/29 晚拿掉：使用者選 Grok 的「多用『X 是 X，但 Y』」
    wk = [it['n'] for it in R if re.search(r'週[一二三四五六日][^\n]{0,20}(ETF|IBIT|流出|流入|贖回|申購)|(ETF|IBIT|流出|流入|贖回|申購)[^\n]{0,12}週[一二三四五六日]', it['reply'])]
    if wk: out.append(f'ETF 數據配星期幾 {wk}：寫日期（11/27），不寫星期幾（11/29：11/26 週四感恩節休市，11/27 是週五，6 則寫成週四）')
    wk2 = [it['n'] for it in R if it['n'] not in wk and re.search(r'(?<![下上])週[一二三四五六日][^\n]{0,24}\d[\d,.]*\s?(?:億|萬|顆|%|美元)', it['reply'])]
    if wk2: out.append(f'數據配星期幾 {wk2}：數據寫日期（11/29），星期只留給還沒發生的事件（11/30 Gemini：週日 3 則）')
    big10k = [it['n'] for it in R if re.search(r'(1 ?萬顆以上|萬顆以上|超巨鯨)[^\n]{0,20}(在買|吸|增持|接盤|撿)|(在買|吸|增持|接盤)[^\n]{0,12}(1 ?萬顆以上|萬顆以上)', it['reply'])]
    if big10k: out.append(f'把萬顆以上地址寫成在買 {big10k}：這層多半是交易所和託管，跟 ETF 還反著走（whcorr，2024 起 −0.40），不寫成有人在買（11/29 #132 跟其他則自相矛盾）')
    # 2026-11-29 使用者同意 Gemini 第 3 條、改成「限制4次」：同一個讀數一天最多 4 則（11/27 是 3 次，一直沒有提醒；Gemini 看到 7.9 萬、16 次只有 4 次漲在主頁刷屏）
    RD = re.compile(r'(?<![\d/.–到])[−-]?\d[\d,]*(?:\.\d+)?\s?(?:萬顆|萬美元|萬|億美元|億|%|顆|個百分點|倍|次只有 ?\d+ ?次)(?!\s?(?:以上|以下|那層|那檔|級|到|–|-))|連 ?\d+ ?(?:個交易日|天|週)')   # 11/30：「連 8 個交易日」一天 5 則沒被算到
    seen = {}
    for it in R:
        for tok in set(m.group(0).replace(' ', '') for m in RD.finditer(re.sub(r'https?://\S+', '', it['reply']))):
            if re.fullmatch(r'\d+萬', tok): continue   # 6 萬、10 萬這種整數價位不算讀數
            seen.setdefault(tok, []).append(it['n'])
    rep = {k: v for k, v in seen.items() if len(v) > 4}
    if rep: out.append('同一個讀數超過 4 則：' + '、'.join(f'{k} {len(v)} 則 {v[:8]}' for k, v in sorted(rep.items(), key=lambda kv: -len(kv[1]))[:8]) + '，一天最多 4 則，之後換讀數或改閒聊角度（2026-11-29 使用者：「限制4次」，取代 11/27 的 3 次）')
    # 2026-12-16 使用者問「有沒有尷尬的重複、沒營養的」：上面只數數字，換了說法的同一個讀數抓不到
    # （12/16「拿不到半年的人在認賠」「上週剛追進來的那批」「剛套牢的人」同一件事寫了 10 次以上）。按意思分組數，一組一天也是最多 4 則。
    # 組是照最近幾天最常用的說法列的，新的老梗出現就加一組
    CONCEPTS = {
        '剛進場那批在認賠': r'拿不到(半年|五個月|155 ?天)|(上週|12 月)(才|剛)?(追|進場|進來)|剛(套牢|轉虧|上車)的|剛進場那批',
        '搬地址／露出公鑰': r'露出公鑰|換(新格式的)?地址|搬(錢包|家)|在搬',
        '礦工電費兩平價': r'兩平價|回本電價|電費[^\n]{0,6}(打平|蓋不住|打不平)|挖一顆虧一顆',
        '多空兩邊都被強平': r'(多單|空單)[^\n]{0,10}(差不多|一樣多)|兩(邊|頭)都(被掃|挨)',
        '錢回到美元': r'美元指數|升破 ?106|回到美元|躲回美元|擠回美元',
        '全市場平均成本': r'(全市場|全網)[^\n]{0,4}(平均)?(持有|持幣)?成本',
        'BTC 跟跌不跟漲': r'(Nasdaq|美股)[^\n]{0,6}漲[^\n]{0,12}(三分之一|32%)|跟了 ?131%',
        '多單清算帶 4.3 萬': r'清算帶',
        'Strategy 買回優先股': r'(STRC|優先股)[^\n]{0,12}(發太多|買回|回購)',
    }
    cc = {k: [it['n'] for it in R if re.search(v, it['reply'])] for k, v in CONCEPTS.items()}
    cc = {k: v for k, v in cc.items() if len(v) > 4}
    if cc: out.append('同一個意思換了說法也算一個讀數，超過 4 則：' + '、'.join(f'{k} {len(v)} 則 {v[:10]}' for k, v in sorted(cc.items(), key=lambda kv: -len(kv[1]))) + '，第 5 則起換角度，不是換同義詞（RULES 3-8，2026-12-16）')
    mainland = {'松口': '鬆口', '放松': '放鬆', '彩票': '樂透／彩券', '视频': '影片', '质量': '品質',
                '黑客': '駭客', '(?<!已)實現價格': '已實現價格', '(?<=\\d) ?家所': ' 家交易所', '加息': '升息', '抄(?:得|不)走': '學得走／抄不來'}   # 12/08 Gemini 審 12/07
    mw = [(it['n'], m.group(0), v) for it in R for w, v in mainland.items() for m in [re.search(w, it['reply'])] if m]
    if mw: out.append('大陸用語或簡體：' + '、'.join(f'#{n}「{w}」→{v}' for n, w, v in mw) + '（11/29、12/08）')
    # 2026-12-08 Gemini 審 12/07：同一個比喻一天用太多次，連著看會熟臉
    for fam, alt in ((r'換鎖|鑰匙', '搬地址、舊格式老幣、公鑰露在鏈上'), (r'[這一兩哪]把尺|同一把尺', '口徑、看法、算法')):
        hit = [it['n'] for it in R if re.search(fam, it['reply'])]
        if len(hit) > 3: out.append(f'比喻「{fam}」{len(hit)} 則：{hit}，一天 3 則以內，其他直接講（{alt}）（2026-12-08 Gemini）')
    heads = {}
    orig = [it for it in R if it.get('kind') != 'followup']   # 第三輪：回原創的回覆整批太平就提醒
    if len(orig) >= 6:
        q = [it['n'] for it in orig if re.search(r'[？?]', re.sub(r'https?://\S+', '', it['reply']))]
        if len(q) / len(orig) > 0.2: out.append(f'問句 {len(q)}/{len(orig)} 則，太多了：不想知道就不問（2026-11-20）')
        num = [it['n'] for it in orig if re.match(r"\s*[\d$]", it['reply'])]
        if len(num) > max(1, len(orig) // 5): out.append(f'數字開頭的回覆 {len(num)} 則：{num}，第一行先講反應或判斷（數字開頭實測偏弱）')
    for it in R: heads.setdefault(it['reply'][:3].lower(), []).append(it['n'])
    dup = {k: v for k, v in heads.items() if len(v) >= 3}
    if dup: out.append(f'開頭重複：{dup}')
    return out


def check_flash():
    """data/flash.json（發文小幫手的快訊）：欄位、文字、配圖檔。檔案不存在就略過。"""
    p = os.path.join(ROOT, 'data', 'flash.json')
    if not os.path.exists(p): return []
    F = json.load(open(p, encoding='utf-8')); err = []; ids = set()
    for it in F.get('items', []):
        tag = f'快訊 {it.get("id")}'
        err += [f'{tag} 缺少 {k}' for k in ('id', 'time', 'title') if not it.get(k)]
        if it.get('id') in ids: err.append(f'{tag} id 重複')
        ids.add(it.get('id'))
        if not (it.get('zh') or it.get('en')): err.append(f'{tag} 中英文至少要有一則')
        for lang in ('zh', 'en'):
            if not it.get(lang): continue
            err += [e for e in text_errors(f'{tag} {lang}', it[lang], lang) if '太機械' not in e]
            if not HASH.search(it[lang]): err.append(f'{tag} {lang} 結尾要帶 hashtag 關鍵詞')
            if it.get('image') and not os.path.exists(os.path.join(ROOT, 'data', 'flash', f'{it["id"]}-{lang}.png')):
                err.append(f'{tag} 有 image 但 data/flash/{it["id"]}-{lang}.png 不存在（先跑 ops/post/flash.py）')
    return err


# 2026-11-11 使用者：「對於語言我們在不停的修正去 AI 味，不要再往回走」。
# 倒退樣本：使用者退過、或規則定案時實際寫出來過的句子。每次執行先跑一遍，哪一句不再被抓到，就是有人把規則放寬了，直接報錯。
# 擋的詞只能加不能刪；要刪先問使用者，並在 voice.md「不往回走」那張表和改稿紀錄寫清楚。新的退稿句子照樣加進來。
REGRESS = [
    ('zh', '群裡不聊行情這個觀察很準，安靜比吵鬧好讀'),   # 2026-11-20 先打分數再補充
    ('zh', '好問題，固定數量的話墊子就沒了'),
    ('zh', '這跟 2026-11-16-1 那則發現對得上'),   # 2026-11-19 發現代號
    ('zh', 'Coinbase 那條重得很，排在 2021 年以來最低的 4%'),   # 2026-11-11 使用者看不懂：「那條」指誰不清楚、淨賣講「最低」方向反
    ('zh', '月還沒過半，歷史只說 11 月漲多跌少，說不了這個月'),
    ('zh', '它的節奏跟 Glassnode 的 BRS 也很像，今年三次到 100 前後只差幾天。算法不一樣，抓的是同一件事'),   # 2026-11-11 賣壓滿格長文，BRS 算法沒公開   # 2026-11-11 推薦圖表，使用者看不懂
    ('zh', '你要看的兩點，費率那條我先潑個冷水'),            # 11/11 宣告式反應（n40 被留言「太AI了」）
    ('zh', '要是又沒降，「清洗」這兩個字就得打問號'),        # 11/11 造句收尾
    ('zh', '這些沒清掉的多單是下一次急跌的燃料'),
    ('zh', '往回踩的均線再被踩，味道就不太一樣了'),
    ('zh', '75K 這檔我們兩邊的符號是反的，蠻有意思'),
    ('zh', '心碎先緩一下，砸盤的主力我看不是礦企'),
    ('zh', '「被洗出去的倉位回不來」我倒擔心反過來'),
    ('zh', '這句我同意，週末只有幣圈開著'),                  # 11/09 表態客套
    ('zh', '你最後那句我很同意'),
    ('zh', '這心態我是佩服的'),
    ('zh', '200 日均線現在 73,171，跟你寫的 73,150 對得上'),  # 11/09 幫對方核對數字
    ('zh', '我這邊也是，讀數跟你差不多'),                    # 11/08 附和開頭
    ('zh', '我這邊算的成本在 75,881'),                       # 11/09 自稱數字來源
    ('zh', '那什麼情況會讓我改看法？'),                      # 11/06 固定條件收尾
    ('zh', '我會說是被套、不是淡定'),                        # 11/09 替判斷貼標籤
    ('zh', '最後提醒一下，週五有數據'),
    ('zh', '先說結論，還沒見底'),                            # 起手式
    ('zh', '我的讀法是，這輪下跌裡套最深的是 ETF'),          # 2026-12-10 使用者：「不要寫我的讀法這種ai腔」
    ('zh', '我對今晚的讀法是：這段漲還在等人換手'),
    ('zh', '說白了就是沒人接'),
    ('zh', '值得注意的是費率回來了'),                        # 11/05 書面路標
    ('zh', '總的來說還在弱勢'),
    ('zh', '很多人說資金費率快 10%'),                        # 11/09 泛指來源
    ('zh', '說得好，費率確實回來了'),                        # 11/09 過度禮貌
    ('zh', '只有 3 次，只能當參考'),                         # 11/09 固定收尾
    ('zh', '這凸顯了現貨的重要性'),                          # 11/09 淺層分析尾句
    ('zh', '選擇權的保險費也貴到近一年最高的 1%'),          # 12/08 Gemini：讀成「費率 1%」，改「近一年 99% 的日子都比現在便宜」
    ('zh', '比你寫的低快一千，這幾條線最好標一下出處'),      # 12/08 Gemini：結尾像老師改作業
    ('zh', '只是老幣交得少這半句，這週不太站得住'),          # 12/08 Gemini：切開對方句子打分數
    ('zh', '熊市第 426 天就喊超級週期的，我還是第一次看到'),  # 12/08 Gemini：對 6.7 萬粉帶嘲諷
    ('en', '0.75 on my end'),
    ('en', 'By my estimate the average is near 79K'),
    ('en', 'Great point, funding is back'),
    ('en', 'At the end of the day, nobody is buying'),
    ('en', 'Lots of people read this as capitulation'),
]
REGRESS_LONG = [   # 2026-11-20 Gemini 三篇改稿前的原句：longpost_notes 要一直提醒得到（擋的只能加不能刪）
    ('自問自答', '那種很深的更低點是誰砸出來的？長期持有者。'), ('自問自答', '那接下來會補漲嗎？2018 年以來，有 17 次。'),
    ('簡報式過渡', '還有一件事。那 20 次裡，先漲的有 12 次。'), ('簡報式過渡', '問題出在 0.4 是什麼時候出現的。'),
    ('簡報式過渡', '它能說的只有一件事：拿 0.4 當門檻會晚很多。'), ('簡報式過渡', '更扎心的是，那 17 次裡 Nasdaq 有 13 次是漲的。'),
    ('直譯腔', '三個月後只有 6 次比較高。'), ('直譯腔', '所以美股漲不漲，讀不出 BTC 的方向。'), ('直譯腔', '賣壓有一塊看得到，ETF 淨流出。'),
    ('結尾改成', '以上是讀數，不是買賣建議。'),
    ('讀者心聲鋪墊', 'BTC 收到 200 週均線下面，手上有部位的人最想知道的是：這條講了好幾年的長期支撐，破了代表什麼？'),
    ('緩衝詞', '我個人覺得這不是真的恐慌，費率還是正的。'),
    ('兩種人在吵', '痛夠了沒？這兩天時間軸上有兩種人在吵。一種說恐懼指數都到 10 了。'),
    ('科普段', '你可以把挖礦想成一場抽獎，算力越多抽越多次。'),
    ('免責疊甲', '樣本只有三次。這個讀法有兩個弱點。它也回答不了會跌到哪裡。'),
    ('系列名', '#比特幣 #BTC #割肉 #翻舊帳'),
]
REGRESS_REPLY = ['週日那次爆倉完，年化費率隔天不降反升，說明被清掉的位置馬上有人補回去']   # 11/11 回覆裡的「說明」
# 11/10 的四段模板（宣告反應→數據→說明→條件句），整批放進 tone_notes 一定要被點名
REGRESS_BATCH = ['你要看的兩點，費率那條我先潑個冷水\n週日那次爆倉完，費率隔天不降反升\n今晚的要等明天才看得到，要是又沒降就得打問號',
                 '反常倒不至於，這一個月賣壓都是合約那頭打出來的\n永續 30 天主動賣比主動買多了 7.7 萬顆\n要講到底得等現貨從不動變成主動買',
                 '「抵消」我覺得還差一點，上週有四天是淨流出\n賠 5% 的人沒在砸\n等 ETF 翻回淨流入，這種背離才會收掉',
                 '心碎先緩一下，砸盤的主力我看不是礦企\n礦企一天才賣三百多顆\n算力一週退了 9%\n要是難度下調，這條賣壓才會收斂',
                 '「槓桿還在被動出清」這句我不同意\n未平倉這 30 天多了一成多\n在那之前，這些多單是下一次急跌的燃料',
                 '75K 這檔我們兩邊的符號是反的\n你的表 75K 是重負\n正的話價格會被黏住，要是負的就一碰就放大']


def regress():
    """去 AI 味不往回走：以前退過的句子和模板，現在的規則一定要還抓得到。"""
    err = [f'去 AI 味規則倒退了：「{t}」現在不會被擋（voice.md「不往回走」：擋詞要刪先經使用者同意，同時拿掉這裡的樣本）' for l, t in REGRESS if not text_errors('x', t, l)]
    err += [f'去 AI 味規則倒退了：長文「{t[:16]}…」不再被提醒「{k}」（voice.md「去 AI 味第五輪」）' for k, t in REGRESS_LONG if not any(k in x for x in longpost_notes('x', '標題\n\n' + t + '\n\n我看了。', 'zh'))]
    err += [f'去 AI 味規則倒退了：回覆裡的「說明」不再被擋（「{t[:20]}…」）' for t in REGRESS_REPLY if not REPLY_ONLY.search(t)]
    if not take_notes([{'n': 1, 'status': 'send', 'reply': 'ETF 這 7 天流出換成幣約 2.7 萬顆', 'angle': '補數據：流出換成顆數'}]): err.append('看法提醒倒退了：看不到看法的回覆不再被列出來（2026-11-17 使用者：需要先有觀點；只提醒、不擋）')
    tn = '\n'.join(tone_notes([{'n': i + 1, 'reply': t, 'lang': 'zh', 'status': 'send'} for i, t in enumerate(REGRESS_BATCH)]))
    for k in ('三行以上', '條件句'):
        if k not in tn: err.append(f'去 AI 味規則倒退了：11/10 的四段模板整批不再被提醒「{k}」（voice.md「不往回走」）')
    return err


if __name__ == '__main__':
    e = regress() + check()
    print('\n'.join(e) if e else 'replies.json OK')
    tn = tone_notes(json.load(open(os.path.join(ROOT, 'data', 'replies.json'), encoding='utf-8')).get('items', []))
    tn = take_notes(json.load(open(os.path.join(ROOT, 'data', 'replies.json'), encoding='utf-8')).get('items', [])) + tn
    tn = image_title_notes(json.load(open(os.path.join(ROOT, 'data', 'replies.json'), encoding='utf-8')).get('items', [])) + tn
    if tn: print('AI 腔提醒（不擋，排在一起看）：\n- ' + '\n- '.join(tn))
    le, ln = check_longposts()
    if le: print('長貼文（要修，但不影響回覆的檢查結果；已發出的就留著，隔天清掉）：\n- ' + '\n- '.join(le))
    if ln: print('長貼文逐句提醒（不擋，見 voice.md AI 腔清單）：\n- ' + '\n- '.join(ln))
    sys.exit(1 if e else 0)
