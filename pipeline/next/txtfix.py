# -*- coding: utf-8 -*-
"""卡片文字的最後一道整理（2026-12-20 產品檢視）。

各張卡的句子是幾十個地方各自拼的，同一種小毛病會一再出現。建站最後把所有中文句子走一遍，只修寫法、不動數字：

  1 「再跌 −27%」「又跌 −37%」：跌已經是往下，後面的數字不再帶負號（同一串用頓號接的也一起拿掉）。
    「跌到 −0.3」這種是讀數的位置不是跌幅，不動（只認後面帶 % 的）。
  2 「895 百萬美元」「−1,500 百萬美元」：滿 100 的改寫成億（8.95 億美元、−15 億美元），和同一張卡其他地方一致。
  3 「27 萬 顆」「， MVRV」：單位中間、全形標點後面多出來的空格拿掉（2026-12-25）。
英文句子不動。回傳改了幾處，建站時印出來。"""
import re

_DROP = re.compile(r'((?:再|又|還再|先再|多)跌(?:了|掉)?(?:最多)?\s?)[−-](?=\d[\d.,]*(?:–\d[\d.,]*)?%)')
_LIST = re.compile(r'((?:再|又|還再|先再|多)跌(?:了|掉)?(?:最多)?\s?\d[\d.,–]*%)((?:、[−-]\d[\d.,–]*%)+)')
_MUSD = re.compile(r'([−+-]?)(\d{1,3}(?:,\d{3})+|\d{3,})(?:\.\d+)? 百萬美元')


_SP = re.compile(r'(?<=萬) (?=顆)|(?<=顆) (?=也)|(?<=[，。；：、（]) +(?=\S)')


def _yi(m):
    v = float(m.group(2).replace(',', '')) / 100
    t = ('%.2f' % v).rstrip('0').rstrip('.') if v < 100 else format(round(v), ',')
    return '%s%s 億美元' % (m.group(1), t)


def fix(t):
    if not isinstance(t, str) or not re.search('[一-鿿]', t): return t
    t = _DROP.sub(r'\1', t)
    t = _LIST.sub(lambda m: m.group(1) + re.sub(r'、[−-]', '、', m.group(2)), t)
    return _SP.sub('', _MUSD.sub(_yi, t))


def apply(chapters):
    n = [0]
    def walk(o):
        if isinstance(o, dict):
            for k, v in list(o.items()):
                if k in ('rows', 'px', 'xy'): continue
                if isinstance(v, str):
                    f = fix(v)
                    if f != v: o[k] = f; n[0] += 1
                else: walk(v)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                if isinstance(v, str):
                    f = fix(v)
                    if f != v: o[i] = f; n[0] += 1
                else: walk(v)
    for ch in chapters:
        for g in ch.get('groups') or []:
            for c in g.get('charts') or []: walk(c)
    return n[0]
