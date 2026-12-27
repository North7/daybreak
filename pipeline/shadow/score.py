# -*- coding: utf-8 -*-
"""試跑的評分（固定，提案程式不能改這個檔）。每條試跑開始時記下這個檔的指紋；檔案變了，進行中的試跑一律作廢重來。

短線：每 7 天取一天，得分＝方向 × 之後 7 天漲跌（對數 %），中性是 0。只算開始之後的日子。
  過關要同時成立：平均高於日報原本的判讀；高於「每天都猜漲」和「每天都猜跌」；最差一次不比原本多賠 1 個百分點；
  和原本的差距不像碰巧（正負號隨機翻轉，乘上同時試的條數之後仍 ≤ 0.2）。
發現：把開始之後的發現分成「規則說別寫的」和「留下的」，比兩邊成立的比例。過關：留下的高 15 個百分點以上，而且不像碰巧（乘上同時試的條數之後 ≤ 0.1）。
每條只判一次，沒過就結束，不能等到剛好過關那天再停。"""
import datetime as dt, hashlib, math

H, NEED, DIFF, CAP = 7, 8, 6, 26          # 看幾天後、至少幾個不重疊的結果、其中至少幾個和原本不同、最多等幾週
F_WEEKS, F_SKIP, F_KEEP, F_GAP = 8, 12, 20, .15
P_MAX, F_P, WORST = .2, .1, 1.0
SG = dict(up=1, down=-1, neu=0)
add = lambda d, k: (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()
weeks = lambda a, b: (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days / 7


def fingerprint():
    return hashlib.sha256(open(__file__, 'rb').read()).hexdigest()[:12]


def fwd(px, d):
    e = add(d, H); return math.log(px[e] / px[d]) * 100 if d in px and e in px else None


def signflip(x):
    """差距的正負號隨機翻轉，平均至少這麼大的機會（單尾，全部列舉）"""
    v = [a for a in x if abs(a) > 1e-9]
    if not v: return 1.0
    if len(v) > 16: v = v[:16]
    s = sum(v); n = len(v); hit = sum(1 for m in range(1 << n) if sum(a if m >> i & 1 else -a for i, a in enumerate(map(abs, v))) >= s - 1e-9)
    return hit / (1 << n)


def fisher(a, b, c, d):
    """留下的 a 成立 b 不成立、別寫的 c 成立 d 不成立：留下的比例至少這麼高的機會（單尾）"""
    n, r, k = a + b + c + d, a + b, a + c
    return sum(math.comb(r, i) * math.comb(n - r, k - i) for i in range(a, min(r, k) + 1) if k - i <= n - r) / math.comb(n, k)


def stance(pub, var, px, start, today, trials):
    """pub／var：{日期: up／down／neu}。回傳 dict(res=None 還在等｜pass｜fail｜void, …)"""
    S, d = [], start
    while d <= today:
        r = fwd(px, d)
        if d in pub and d in var and r is not None: S.append((d, SG[pub[d]] * r, SG[var[d]] * r, r)); d = add(d, H)
        else: d = add(d, 1)
    n = len(S); nd = sum(1 for s in S if abs(s[1] - s[2]) > 1e-9); av = lambda i: sum(s[i] for s in S) / n if n else 0.0
    o = dict(res=None, n=n, diff=nd, pub=round(av(1), 2), var=round(av(2), 2), up=round(av(3), 2), down=round(-av(3), 2))
    if n < NEED or nd < DIFF:
        if weeks(start, today) >= CAP: o['res'] = 'void'
        return o
    p = min(1.0, signflip([s[2] - s[1] for s in S]) * max(1, trials)); o['p'] = round(p, 3)
    ok = av(2) > av(1) and av(2) > max(av(3), -av(3)) and min(s[2] for s in S) >= min(s[1] for s in S) - WORST and p <= P_MAX
    o['res'] = 'pass' if ok else 'fail'; return o


def findings(rows, skip, start, today, trials):
    """rows：[{d 發現那天, ok 成立與否, …}]；skip(row) 為真＝規則說別寫"""
    R = [r for r in rows if r['d'] >= start]; K = [r['ok'] for r in R if not skip(r)]; X = [r['ok'] for r in R if skip(r)]
    o = dict(res=None, keep=[sum(K), len(K)], skip=[sum(X), len(X)])
    if weeks(start, today) < F_WEEKS or len(K) < F_KEEP or len(X) < F_SKIP:
        if weeks(start, today) >= CAP: o['res'] = 'void'
        return o
    p = min(1.0, fisher(sum(K), len(K) - sum(K), sum(X), len(X) - sum(X)) * max(1, trials)); o['p'] = round(p, 3)
    o['res'] = 'pass' if sum(K) / len(K) - sum(X) / len(X) >= F_GAP and p <= F_P else 'fail'; return o
