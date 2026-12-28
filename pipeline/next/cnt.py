# -*- coding: utf-8 -*-
"""日報文字裡的「短線指標 35 張有 11 張偏空」跟著網站最後的張數走（2026-12-26 使用者：「自動改成最新」）。
日報 08:27 寫的時候數過一次，09:06 重點圖判讀（notes.cards 的 lean）又會改幾張的看法，近 13 期有 7 期差 1–2 張。
只換網頁上顯示的文字，不改 data/notes*.json：X 貼文已經照原文發出，notes_lint 也要兩邊逐字相同。
每個資料日最後的張數記在 data/leans.json 的 cnt，之後重建那一天的簡報頁（pages.py）才不會退回舊數字。"""
import re
import fam
HZ = {'短': 's', '中': 'm', '長': 'l', 'short': 's', 'mid': 'm', 'medium': 'm', 'long': 'l'}
# 2026-12-27 英文也寫 charts（12/26 那期漏換，中文 12 張、英文停在 10 張）；同一句後面接的第二個張數（「、1 張偏多」「and 1 bullish」）一起換
ZH = re.compile(r'(短|中|長)線指標 ?(\d+) ?張(?:裡|中)?有 ?(\d+) ?張偏(空|多)(?:(、|，)(\d+) ?張偏(空|多))?')
EN = re.compile(r'\b(\d+) of (the |our )?(\d+) (short|mid|medium|long)-term (indicators|charts)( are| lean| now)? (bearish|bullish)\b(?:( and |, )(\d+) (bearish|bullish)\b)?')

# 2026-12-28 起日報寫「中線看的 17 件事裡有 5 件偏空、1 件偏多」（同一件事只算一票）；上面的張數寫法留給之前的期數
ZHV = re.compile(r'(短|中|長)線看的 ?(\d+) ?件事(?:裡|中)?有 ?(\d+) ?件偏(空|多)(?:(、|，)(\d+) ?件偏(空|多))?')
ENV = re.compile(r'\b(\d+) of (?:the )?(\d+) (short|mid|medium|long)-term questions( are| lean)? (bearish|bullish)\b(?:( and |, )(\d+) (bearish|bullish)\b)?')


def counts(chapters):
    """每種期限的張數 {s: {up, down, neu}, m:…, l:…}。和 brief.py 數給日報的同一套：研究庫、照抄判讀、沒資料的不算，同一張只算一次"""
    out, seen, vw = {}, set(), []
    for ch in chapters:
        if ch.get('id') not in ('cycle', 'lv', 'sell', 'buy', 'lev'): continue
        for g in ch.get('groups') or []:
            if g.get('lab'): continue
            for c in g.get('charts') or []:
                y = c.get('say') or {}; v = next((q for q in y.get('items') or [] if q.get('view')), None)
                if c.get('lab') or c.get('na') or y.get('copy') or c['k'] in seen or not v or v.get('tone') not in ('up', 'down', 'neu'): continue
                seen.add(c['k']); h = v.get('hr') or c.get('hr'); vw.append((c['k'], v['tone'], h))
                if h: e = out.setdefault(h, dict(up=0, down=0, neu=0)); e[v['tone']] += 1
    for h, o in fam.votes(vw).items(): out[h]['v'] = {t: o[t] for t in ('up', 'down', 'neu')}   # 2026-12-28 同一件事只算一票（fam.G）
    return out


def fix(t, C):
    """把文字裡的張數換成 C（counts 的結果）；沒有這個期限的張數就照原文"""
    if not t or not C: return t
    side = lambda w: 'down' if w in ('空', 'bearish') else 'up'; tot = lambda c: c['up'] + c['down'] + c['neu']
    def one(h, w):
        c = C.get(HZ[h]); return (tot(c), c[side(w)]) if c else None
    def vt(h, w):
        c = (C.get(HZ[h]) or {}).get('v'); return (tot(c), c[side(w)]) if c else None
    def zv(m):
        r = vt(m[1], m[4]); return '%s線看的 %d 件事裡有 %d 件偏%s%s' % (m[1], r[0], r[1], m[4], '%s%d 件偏%s' % (m[5], vt(m[1], m[7])[1], m[7]) if m[5] else '') if r else m[0]
    def ev(m):
        r = vt(m[3], m[5]); return '%d of %d %s-term questions%s %s%s' % (r[1], r[0], m[3], m[4] or '', m[5], '%s%d %s' % (m[6], vt(m[3], m[8])[1], m[8]) if m[6] else '') if r else m[0]
    def z(m):
        r = one(m[1], m[4]); return '%s線指標 %d 張有 %d 張偏%s%s' % (m[1], r[0], r[1], m[4], '%s%d 張偏%s' % (m[5], one(m[1], m[7])[1], m[7]) if m[5] else '') if r else m[0]
    def e(m):
        r = one(m[4], m[7]); return '%d of %s%d %s-term %s%s %s%s' % (r[1], m[2] or '', r[0], m[4], m[5], m[6] or '', m[7], '%s%d %s' % (m[8], one(m[4], m[10])[1], m[10]) if m[8] else '') if r else m[0]
    return ENV.sub(ev, ZHV.sub(zv, EN.sub(e, ZH.sub(z, t))))
