# -*- coding: utf-8 -*-
"""這一輪的低點自動跟著最低收盤走（2026-12-03 使用者「照建議改」）。

原本 data/model.json 的 cycle_bottoms 把 2026-06-30 的 $58,525 寫死成這一輪的底；12/03 盤中跌到 52K，收盤可能跌破。
規則：最後一個頂部（cycle_tops 最後一筆）之後的那個底是「開放的」，一律是「這一輪到目前的最低收盤」，
下一輪頂部出現之前都不叫它「底」。每天收盤後：
- 最後頂部之後有收盤比它更低，就把 cycle_bottoms 的最後一筆換成那天的收盤；
- 第一次被跌破的那個低點記在 cycle_low_broken（[原日期, 原價, 第一次收盤跌破的日期]），文字可以說「6/30 的低點在哪天被跌破」。
只往更低的方向移，不會往回改。過去幾輪（頂部之前的底）不動。"""
import json, re

OPEN_FRESH = 30   # 最低收盤在最近 30 天內＝剛創新低，還沒有反彈段


def _fmt(rows):
    return '[' + ', '.join('["%s", %s]' % (d, p) for d, p, *_ in rows) + ']'


def refresh(path, closes):
    """closes＝[(YYYY-MM-DD, 收盤)]（Kraken 日線，只含已收盤的日子）。回傳 (是否改動, 說明)。"""
    s = open(path, encoding='utf-8').read(); m = json.loads(s)
    T, B = m['cycle_tops'], m['cycle_bottoms']; lt = T[-1][0]
    if not B or B[-1][0] <= lt: return False, '最後一個頂部之後還沒有低點'
    after = [(d, c) for d, c in closes if d > lt]
    if not after: return False, '沒有頂部之後的收盤'
    d, c = min(after, key=lambda x: (x[1], x[0])); c = round(c)
    od, op = B[-1][0], B[-1][1]
    if c >= op: return False, '這一輪最低收盤仍是 %s $%s' % (od, op)
    broken = m.get('cycle_low_broken') or []
    if not any(x[0] == od for x in broken) and not any(x[0] > lt for x in broken):   # 每一輪只記第一次被跌破的那個低點
        first = next(dd for dd, cc in sorted(after) if dd > od and cc < op)
        broken = broken + [[od, op, first]]
    B = B[:-1] + [[d, c]]
    s2 = re.sub(r'"cycle_bottoms": \[.*?\]\],', '"cycle_bottoms": %s,' % _fmt(B), s, count=1)
    line = '  "cycle_low_broken": %s,\n' % json.dumps(broken)
    if '"cycle_low_broken"' in s2: s2 = re.sub(r'  "cycle_low_broken": .*\n', line, s2, count=1)
    else: s2 = s2.replace('"cycle_bottoms": %s,\n' % _fmt(B), '"cycle_bottoms": %s,\n' % _fmt(B) + line, 1)
    json.loads(s2)   # 寫回前確認還是合法 JSON
    open(path, 'w', encoding='utf-8').write(s2)
    return True, '這一輪最低收盤 %s $%s → %s $%s' % (od, op, d, c)


def info(m, last):
    """給網站用：這一輪到目前的最低收盤、是不是剛創新低、之前被跌破的低點。沒有開放的低點時回傳 None。"""
    import datetime as dt
    T, B = m['cycle_tops'], m['cycle_bottoms']
    if not B or B[-1][0] <= T[-1][0]: return None
    d, p = B[-1][0], B[-1][1]; days = (dt.date.fromisoformat(last) - dt.date.fromisoformat(d)).days
    br = [x for x in (m.get('cycle_low_broken') or []) if x[0] > T[-1][0]]
    return dict(date=d, price=p, days=days, fresh=days < OPEN_FRESH, top=T[-1][0], broken=br[-1] if br else None)
