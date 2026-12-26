#!/usr/bin/env python3
"""判讀成績的算分（2026-12-08；成績單頁還沒公開，這支只在本機跑、看數字和草稿頁）。

讀 data/calls.jsonl（calls_log.py 記的，每天取 rev=1：讀者當時先看到的那一版）和 data/history/index.json 的收盤。
規則：
- 短線（st）看 7 天後的收盤，長線（lt）看 30／90／365 天後；偏多＝之後比當天高算對，偏空＝比當天低算對，中性不算對錯、只記次數。
- 每一組都同時算「同一批日子每天都猜漲／都猜跌」會對幾成：行情一路跌的時候偏空會全對，這不算本事，要並排給讀者看。
- 「不重疊」：每隔 h 天取一筆（7 天的判讀連續 7 天其實是同一段行情），獨立的樣本數看這個。
- 階段標籤時期（10/09–11/15，立場寫成「牛市第 N 天，不動」）：標籤是牛市的算成長線偏多、看 30 天。使用者 12/07 同意這段也要放進成績單（當時 29 次全錯），另外列一組、寫明是事後對應。
- 轉折價位（TURN_FROM 起的 watch）：7 天內收盤有沒有站上／跌破；觸發之後 7 天有沒有照那個方向走。
- 公開條件（提案）：立場至少翻過一次，而且短線不重疊的結果滿 8 週。
用法：python3 pipeline/calls_score.py            # 印摘要
      python3 pipeline/calls_score.py --html 路徑  # 另外寫一頁草稿（不要寫進會部署的位置）
      python3 pipeline/calls_score.py --json 路徑"""
import json, os, sys, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
D = dt.date.fromisoformat
ZH = {'up': '偏多', 'down': '偏空', 'neu': '中性', None: '—'}
MIN_WEEKS, MIN_FLIPS = 8, 1
TURN_FROM = '2026-12-07'   # 轉折價位從這一期的第一版開始算：12/06 那期第一版放的還是出場價位（200 日均線、MVRV 0.75 線、$125,000），重寫的第二版才換成轉折價位


def load():
    C = {r['date']: r['close'] for r in json.load(open(P('data', 'history', 'index.json'), encoding='utf-8')) if r.get('close')}
    R = [json.loads(l) for l in open(P('data', 'calls.jsonl'), encoding='utf-8') if l.strip()]
    first = {}
    for r in R:
        if r['date'] not in first or r['rev'] < first[r['date']]['rev']: first[r['date']] = r
    out = [first[d] for d in sorted(first)]
    # 2026-12-12 Codex 檢視：舊版記帳漏掉不是「短X長Y」寫法的立場（12/09「短線轉中性」）。記帳檔只增不改，這裡用存下來的原文重新認，標 fixed 讓明細看得出是補認的
    import calls_log as _cl
    for r in out:
        if r['date'] >= '2026-11-16' and not (r.get('st') or r.get('lt')):
            a, _, b = _cl.sides(r.get('stance_short'), r.get('stance_label'))
            if a or b: r.update(st=a, lt=b, fixed=1)
    return C, out


def ret(C, d, h):
    t = (D(d) + dt.timedelta(h)).isoformat()
    return (C[t] / C[d] - 1) * 100 if t in C and d in C else None


def group(C, rows, call, h, name, note=''):
    """rows 裡 call(r) 是 up／down／neu 的拿來算；回傳摘要和每天的明細"""
    det = []
    for r in rows:
        c = call(r)
        if c not in ('up', 'down', 'neu'): continue
        x = ret(C, r['date'], h)
        det.append(dict(date=r['date'], call=c, ret=None if x is None else round(x, 1), rx=x, hit=None if x is None or c == 'neu' or x == 0 else (x > 0) == (c == 'up'),   # 2026-12-12 平盤不算對錯；基準比較用沒四捨五入的 rx
                        due=(D(r['date']) + dt.timedelta(h)).isoformat()))
    done = [x for x in det if x['ret'] is not None]; sc = [x for x in done if x['hit'] is not None]; pend = [x for x in det if x['ret'] is None]
    ind, last = [], None                      # 不重疊：每隔 h 天取一筆
    for x in sc:
        if last is None or (D(x['date']) - last).days >= h: ind.append(x); last = D(x['date'])
    pc = lambda a, b: round(100 * a / b) if b else None
    return dict(name=name, note=note, h=h, n=len(sc), hits=sum(x['hit'] for x in sc), pct=pc(sum(x['hit'] for x in sc), len(sc)),
                up_pct=pc(sum(x['rx'] > 0 for x in sc), len(sc)), down_pct=pc(sum(x['rx'] < 0 for x in sc), len(sc)),
                mean=round(sum(x['rx'] for x in sc) / len(sc), 1) if sc else None, neu=sum(1 for x in done if x['call'] == 'neu'),
                ind_n=len(ind), ind_hits=sum(x['hit'] for x in ind), calls={k: sum(1 for x in sc if x['call'] == k) for k in ('up', 'down')},
                span=[sc[0]['date'], sc[-1]['date']] if sc else None, pending=len(pend), next_due=min((x['due'] for x in pend), default=None), det=det)


def levels(C, rows, h=7):
    out = []; last = max(C)
    for r in rows:
        if r.get('watch_kind') != 'turning' or r['date'] < TURN_FROM: continue
        for w in r.get('watch') or []:
            v, d = w.get('value'), w.get('dir')
            if not isinstance(v, (int, float)) or d not in ('up', 'down'): continue
            hit = None
            for k in range(1, h + 1):
                t = (D(r['date']) + dt.timedelta(k)).isoformat()
                if t in C and ((C[t] >= v) if d == 'up' else (C[t] <= v)): hit = t; break
            full = (D(r['date']) + dt.timedelta(h)).isoformat() <= last
            aft = ret(C, hit, h) if hit else None
            out.append(dict(date=r['date'], label=w.get('label'), value=v, dir=d, close=r.get('close'), hit=hit, status='觸發' if hit else '沒觸發' if full else '未滿 %d 天' % h,
                            after=None if aft is None else round(aft, 1), follow=None if aft is None else (aft > 0) == (d == 'up')))
    return out


def score():
    C, rows = load()
    ex = [r for r in rows if r.get('st') or r.get('lt')]
    G = [group(C, ex, lambda r: r.get('st'), 7, '短線立場 → 7 天後')]
    G += [group(C, ex, lambda r: r.get('lt'), h, '長線立場 → %d 天後' % h) for h in (30, 90, 365)]
    bull = [r for r in rows if not (r.get('st') or r.get('lt')) and '牛市' in ((r.get('stance_short') or '') + (r.get('stance_label') or ''))]
    G.append(group(C, bull, lambda r: 'up', 30, '階段標籤「牛市」→ 30 天後', '10/09–11/15 的立場只寫階段標籤，這裡事後把「牛市」對應成長線偏多'))
    def chg(k):   # 沒表態（None）的日子跳過，不算翻轉
        d_ = [r.get(k) for r in ex if r.get(k)]; return sum(1 for a, b in zip(d_, d_[1:]) if a != b)
    flips = dict(st=chg('st'), lt=chg('lt'))
    def rev(k):   # 2026-12-12 分開「多空反向」（中間經過中性也算，只看有方向的前後兩次）和「轉中性／從中性開始有方向」
        d_ = [r.get(k) for r in ex if r.get(k) in ('up', 'down')]; return sum(1 for a, b in zip(d_, d_[1:]) if a != b)
    flips.update(st_rev=rev('st'), lt_rev=rev('lt'))
    ready = (flips['st'] + flips['lt']) >= MIN_FLIPS and G[0]['ind_n'] >= MIN_WEEKS
    return dict(asof=max(C), first=rows[0]['date'], last=rows[-1]['date'], days=len(rows), explicit=len(ex), explicit_from=ex[0]['date'] if ex else None,
                groups=G, flips=flips, levels=levels(C, rows), ready=ready, need=dict(flips=MIN_FLIPS, weeks=MIN_WEEKS), rows=rows, closes=C)


def text(S):
    L = ['判讀成績（算到 %s 收盤；記帳 %s–%s 共 %d 天，明確立場 %d 天、從 %s 起）' % (S['asof'], S['first'], S['last'], S['days'], S['explicit'], S['explicit_from'])]
    for g in S['groups']:
        if not g['n']:
            L.append('- %s：還沒有結果（等 %d 筆，最早 %s）' % (g['name'], g['pending'], g['next_due'])); continue
        L.append('- %s：%d 次對 %d 次（%d%%）｜同一批日子都猜漲 %d%%、都猜跌 %d%%｜平均 %+.1f%%｜判讀 偏多 %d／偏空 %d｜不重疊 %d 次對 %d 次｜%s–%s｜還在等 %d 筆%s%s'
                 % (g['name'], g['n'], g['hits'], g['pct'], g['up_pct'], g['down_pct'], g['mean'], g['calls']['up'], g['calls']['down'], g['ind_n'], g['ind_hits'], g['span'][0], g['span'][1], g['pending'],
                    ('（最早 %s）' % g['next_due']) if g['next_due'] else '', ('｜' + g['note']) if g['note'] else ''))
    L.append('- 立場翻轉：短線 %d 次（其中多空反向 %d 次）、長線 %d 次（反向 %d 次）；其餘是轉中性或從中性開始有方向' % (S['flips']['st'], S['flips'].get('st_rev', 0), S['flips']['lt'], S['flips'].get('lt_rev', 0)))
    lv = S['levels']
    if lv:
        tr = [x for x in lv if x['hit']]
        L.append('- 轉折價位：%d 條，7 天內觸發 %d 條、沒觸發 %d 條、還沒滿 7 天 %d 條；觸發後滿 7 天的 %d 條裡 %d 條照方向走' % (len(lv), len(tr), sum(x['status'] == '沒觸發' for x in lv), sum(x['status'].startswith('未滿') for x in lv),
                 sum(x['follow'] is not None for x in tr), sum(bool(x['follow']) for x in tr)))
    L.append('- 公開條件（翻轉 ≥ %d 次、短線不重疊結果 ≥ %d 週）：%s（現在翻轉 %d 次、不重疊 %d 週）' % (S['need']['flips'], S['need']['weeks'], '滿足' if S['ready'] else '還沒滿足', S['flips']['st'] + S['flips']['lt'], S['groups'][0]['ind_n']))
    return '\n'.join(L)


def html(S):
    e = lambda s: str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    sg = lambda v: ('+' if v > 0 else '−' if v < 0 else '') + ('%.1f%%' % abs(v))
    C = S['closes']; G = {g['name']: g for g in S['groups']}; g7 = S['groups'][0]; g30 = S['groups'][1]; gb = S['groups'][4]
    d7 = {x['date']: x for x in g7['det']}; d30 = {x['date']: x for x in g30['det']}; db = {x['date']: x for x in gb['det']}
    def cell(x):
        if not x: return '<td class="na">—</td>'
        if x['ret'] is None: return '<td class="pd">等 %s</td>' % x['due'][5:].replace('-', '/')
        k = 'neu' if x['hit'] is None else 'ok' if x['hit'] else 'no'
        return '<td class="%s">%s <b>%s</b></td>' % (k, sg(x['ret']), '' if x['hit'] is None else '對' if x['hit'] else '錯')
    def card(g):
        if not g['n']: return '<div class="cd"><small>%s</small><b class="big">還沒有結果</b><p>等 %d 筆，最早 %s 有第一筆。</p></div>' % (e(g['name']), g['pending'], g['next_due'])
        return ('<div class="cd"><small>%s</small><b class="big">%d / %d<i>%d%%</i></b><p>同一批日子：每天都猜漲 %d%%、都猜跌 %d%%。之後平均 %s。不重疊的樣本 %d 次、對 %d 次。%s</p></div>'
                % (e(g['name']), g['hits'], g['n'], g['pct'], g['up_pct'], g['down_pct'], sg(g['mean']), g['ind_n'], g['ind_hits'], e(g['note'])))
    rows = ''.join('<tr><td>%s</td><td class="r">%s</td><td>%s</td><td>%s</td>%s%s</tr>' % (
        r['date'][5:].replace('-', '/'), format(round(r['close']), ',') if r.get('close') else '—',
        e(('短' + ZH[r.get('st')] + '・長' + ZH[r.get('lt')]) if (r.get('st') or r.get('lt')) else (r.get('stance_short') or '')), e((r.get('headline') or '')[:44]),
        cell(d7.get(r['date'])), cell(d30.get(r['date']) or db.get(r['date']))) for r in reversed(S['rows']))
    lv = ''.join('<tr><td>%s</td><td>%s</td><td class="r">%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
        x['date'][5:].replace('-', '/'), e(x['label']), format(round(x['value']), ','), '收盤站上' if x['dir'] == 'up' else '收盤跌破', x['status'] + ((' ' + x['hit'][5:].replace('-', '/')) if x['hit'] else ''),
        '—' if x['after'] is None else sg(x['after']) + ('（照方向）' if x['follow'] else '（反向）')) for x in S['levels'])
    return ('''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Daybreak 判讀成績（草稿，未公開）</title>
<style>:root{--bg:#0B0B0C;--sheet:#141416;--ink:#EDEDE8;--k2:#8F8F8A;--ac:#FF4F1F;--up:#C6FF3D;--rule:rgba(237,237,232,.12)}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 "Inter Tight","Noto Sans TC",system-ui,sans-serif}
main{max-width:1080px;margin:0 auto;padding:44px clamp(22px,4vw,56px) 80px}h1{font-size:34px;line-height:1.2;margin:10px 0 6px}h2{font-size:20px;margin:44px 0 12px}.tag{display:inline-block;font:600 11px/1 ui-monospace,monospace;letter-spacing:.08em;padding:6px 10px;border-radius:99px;background:var(--ac);color:var(--bg)}
.sub{color:var(--k2);max-width:70ch}.g{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;margin-top:18px}.cd{background:var(--sheet);border:1px solid var(--rule);border-radius:16px;padding:20px 22px}.cd small{color:var(--k2);font:500 12px ui-monospace,monospace;letter-spacing:.04em}
.big{display:block;font-size:34px;line-height:1.15;margin:8px 0 6px;font-weight:600}.big i{font-style:normal;font-size:16px;color:var(--k2);margin-left:10px}.cd p{margin:0;color:var(--k2);font-size:13px}
.note{border-left:2px solid var(--ac);padding:2px 0 2px 14px;margin:18px 0;max-width:74ch}.tw{overflow-x:auto}table{border-collapse:collapse;width:100%%;font-size:13px}th,td{text-align:left;padding:8px 10px;border-top:1px solid var(--rule);vertical-align:top;white-space:nowrap}td:nth-child(4){white-space:normal;color:var(--k2);min-width:22ch}
th{color:var(--k2);font:500 11.5px ui-monospace,monospace;letter-spacing:.04em}.r{text-align:right;font-variant-numeric:tabular-nums}.ok{color:var(--up)}.no{color:var(--ac)}.pd,.na,.neu{color:var(--k2)}td b{font-weight:600;margin-left:4px}</style>
<main><span class="tag">草稿・未公開</span><h1>判讀成績</h1><p class="sub">每天的判讀發布時就記一筆、之後不改（data/calls.jsonl，同一天重寫的取第一版）。這頁算到 %s 收盤，記帳 %s–%s 共 %d 天。</p>
<div class="note"><b>%s</b>　公開條件：立場至少翻過 %d 次、短線不重疊的結果滿 %d 週。現在：翻轉 %d 次（短線 %d、長線 %d），不重疊 %d 週。</div>
<div class="g">%s</div>
<div class="note">怎麼讀：行情一路跌的時候，偏空會幾乎全對，那不算本事。所以每一格都並排寫了「同一批日子每天都猜漲／都猜跌」會對多少；要比這個高才算數。連續好幾天的判讀其實是同一段行情，獨立的樣本數看「不重疊」。</div>
<h2>轉折價位（12/07 那一期起）</h2><div class="tw"><table><tr><th>日期</th><th>價位</th><th class="r">數值</th><th>條件</th><th>7 天內</th><th>觸發後 7 天</th></tr>%s</table></div>
<h2>每天的判讀</h2><div class="tw"><table><tr><th>日期</th><th class="r">收盤</th><th>立場</th><th>頭條</th><th>短線・7 天後</th><th>長線・30 天後</th></tr>%s</table></div></main></html>'''
            % (S['asof'], S['first'], S['last'], S['days'], '可以公開了。' if S['ready'] else '還不能公開。', S['need']['flips'], S['need']['weeks'], S['flips']['st'] + S['flips']['lt'], S['flips']['st'], S['flips']['lt'], g7['ind_n'],
               ''.join(card(g) for g in (g7, g30, gb)), lv or '<tr><td colspan="6" class="na">還沒有</td></tr>', rows))


if __name__ == '__main__':
    S = score(); print(text(S))
    a = sys.argv
    if '--html' in a: open(a[a.index('--html') + 1], 'w', encoding='utf-8').write(html(S)); print('wrote', a[a.index('--html') + 1])
    if '--json' in a: json.dump({k: v for k, v in S.items() if k not in ('rows', 'closes')}, open(a[a.index('--json') + 1], 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('wrote', a[a.index('--json') + 1])
