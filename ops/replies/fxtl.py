#!/usr/bin/env python3
"""讀個人頁時間線的共用模組（2026-12-31 建立）：scan.py、discover.py 都從這裡拿，同一輪不重複讀。

為什麼要有這支：2026-12-11 起 fxtwitter 的 /2/profile/<帳號>/statuses 大多回 500／404（單則貼文、留言串正常），
官方回報 https://github.com/FxEmbed/FxEmbed/issues/2850 還沒修。有人逐分鐘量過，每小時的 00、15、30、45 分開始
約 3 分鐘讀得到，之後大多失敗，很像它整個服務被 X 限流。12/31 09:30 那輪 341 個帳號只讀到 34 個，三個必看帳號都沒讀到。

做法：
- 必看、固定名單、搭子排前面；一次 4 條執行緒，不加快、不換身分，讀不到就少讀。
- 時段開頭先用一般讀法，其他時間先用 with_replies（原創比較少，只當備用）；兩種都失敗才算失敗。
- 最近 10 個帳號有 9 個以上失敗就停手，隔一下再接著讀：好讀時段（每 15 分鐘的前 6 分鐘）隔 40 秒，其他時間隔 2 分鐘
  （12/31 12:00 實測：開門時間會晚一兩分鐘，12:00 還不行、12:01–12:05 才好讀，死等整點會剛好錯過）。
  wait＝最多等幾分鐘，0＝不等，直接列讀不到。失敗過的排到後面，必看的一直排最前面。
- 讀到的存在 ~/.cache/daybreak-ops/timelines/，25 分鐘內不重讀；讀不到就用 3.5 小時內存過的，並說明是幾分鐘前的。
- 第二次的帳號有兩三百個，分 3 組，每輪讀一組，其他用存的。

用法（在倉庫根目錄；自動任務每輪一開始放背景跑）：
  python3 ops/replies/fxtl.py                 預先讀好固定名單、搭子、這輪輪到的第二次帳號，最多等 31 分鐘
  python3 ops/replies/fxtl.py --wait 0        不等，讀到多少算多少
  python3 ops/replies/fxtl.py --only A B      只讀這幾個帳號"""
import argparse, json, os, sys, threading, time, urllib.request, zlib
from concurrent.futures import ThreadPoolExecutor

UA = {'User-Agent': 'daybreak-ops/1.0'}
DIR = os.path.expanduser('~/.cache/daybreak-ops/timelines')
FRESH, STALE, KEEP_H, GROUPS = 25, 210, 72, 3        # 分鐘、分鐘、小時、組


def _path(h): return os.path.join(DIR, h.lower() + '.json')


def _load(h):
    try: return json.load(open(_path(h), encoding='utf-8'))
    except Exception: return None


def _age(c): return (time.time() - c['at']) / 60 if c else 1e9


def _read(h):
    """讀一個帳號；回傳 (貼文, 讀法) 或丟出最後一個錯誤。"""
    ways = ['', '?with_replies=true']
    if time.localtime().tm_min % 15 >= 3: ways.reverse()
    err = None
    for w in ways:
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(
                f'https://api.fxtwitter.com/2/profile/{h}/statuses{w}', headers=UA), timeout=12))
            own = [s for s in d.get('results') or [] if (s.get('author') or {}).get('screen_name', '').lower() == h.lower()]
            return own, '含回覆' if w else '一般'
        except Exception as e: err = e
    raise err


def _save(h, own, how):
    """新讀到的蓋過舊的，舊的留 72 小時（含回覆的讀法原創少，靠這個補齊）。"""
    old, now = _load(h), time.time()
    m = {s['id']: s for s in (old or {}).get('results') or []}
    m.update({s['id']: s for s in own})
    c = {'at': now, 'how': how, 'results': sorted((s for s in m.values() if now - (s.get('created_timestamp') or 0) < KEEP_H * 3600),
                                                 key=lambda s: -(s.get('created_timestamp') or 0))}
    os.makedirs(DIR, exist_ok=True)
    tmp = f'{_path(h)}.{os.getpid()}.{threading.get_ident()}'
    json.dump(c, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False); os.replace(tmp, _path(h))
    return c


def _pause():
    """停手後隔幾秒再試；不要睡過下一個 15 分鐘的開頭。"""
    q = time.time() % 900
    return 40 if q < 360 else min(120, 900 - q + 20)


def get(handles, wait=0, fresh=FRESH, workers=4, log=None, cached_only=(), must=()):
    """回傳 ({帳號小寫: {'at','how','results'}}, 讀不到的說明清單)。handles 照重要順序排；cached_only 裡的這次不讀，只用存的。"""
    log = log or (lambda s: print(s, file=sys.stderr, flush=True))
    hs = list(dict.fromkeys(h.lower() for h in handles)); skip = {h.lower() for h in cached_only}
    out, todo = {}, []
    for h in hs:
        c = _load(h)
        if _age(c) <= fresh or (h in skip and _age(c) <= STALE): out[h] = c
        elif h not in skip: todo.append(h)
    end, errs, n_net, fails, first = time.time() + wait * 60, {}, len(todo), {}, {h.lower() for h in must}
    said = 0
    while todo:
        last, stop, lock = [], threading.Event(), threading.Lock()

        def one(h):
            if stop.is_set(): return h, None
            try: c = _save(h, *_read(h)); ok = True
            except Exception as e: c = None; ok = False; errs[h] = str(e); fails[h] = fails.get(h, 0) + 1
            with lock:
                last.append(ok)
                if len(last) >= 10 and sum(last[-10:]) <= 1: stop.set()
            time.sleep(0.2)
            return h, c
        with ThreadPoolExecutor(workers) as ex: rs = list(ex.map(one, todo))
        out.update({h: c for h, c in rs if c})
        todo = [h for h, c in rs if not c]
        if not todo: break
        s = _pause()
        if time.time() + s > end: break
        todo.sort(key=lambda h: (h not in first, fails.get(h, 0)))      # 穩定排序：同樣次數的照原本的重要順序
        if time.time() - said > 170: said = time.time(); log(f'{time.strftime("%H:%M")} 還有 {len(todo)} 個讀不到，隔一下再試')
        time.sleep(s)
    miss = []
    for h in todo:
        c = _load(h)
        if _age(c) <= STALE: out[h] = c; miss.append(f'{h}（用 {_age(c):.0f} 分鐘前存的）')
        else: miss.append(f'{h}（{errs.get(h, "這次沒輪到就停手")}）')
    if n_net: log(f'個人頁：要讀 {n_net} 個，讀到 {n_net - len(todo)} 個，讀不到 {len(todo)} 個')
    return out, miss


def off_turn(accs):
    """第二次帳號裡這一輪不輪到的（搭子每輪都讀）。照帳號名分組、每小時換一組。"""
    g = int((time.time() - 1500) // 3600) % GROUPS      # 每小時 25 分換組：一輪從 :30 開始、跑過整點，中途不能換
    return [a['handle'] for a in accs if not a.get('buddy') and zlib.crc32(a['handle'].lower().encode()) % GROUPS != g]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--wait', type=float, default=31, help='最多等幾分鐘')
    ap.add_argument('--only', nargs='+')
    o = ap.parse_args()
    if o.only: hs, off, must = o.only, [], []
    else:
        import scan
        W = json.load(open(scan.opsprivate.path('replies', 'watchlist.json'), encoding='utf-8'))['accounts']
        S = scan.second_accounts(); off = off_turn(S); must = [a['handle'] for a in W if a.get('must')]
        hs = must + [a['handle'] for a in W] + [a['handle'] for a in S if a.get('buddy')] + [a['handle'] for a in S if a['handle'] not in set(off)]
    out, miss = get(hs, wait=o.wait, must=must)
    print(f'{time.strftime("%H:%M")} 完成：{len(set(h.lower() for h in hs))} 個帳號，拿到 {len(out)} 個' + (f'；另外 {len(off)} 個第二次的帳號這輪不輪到' if off else ''))
    if must: print('必看：' + '、'.join(f'{h} {"✓" if _age(_load(h)) <= FRESH else "✗ 沒讀到"}' for h in must))
    if miss: print('讀不到：' + '、'.join(miss))
    for f in os.listdir(DIR) if os.path.isdir(DIR) else []:      # 清掉 7 天沒更新的
        p = os.path.join(DIR, f)
        if time.time() - os.path.getmtime(p) > 7 * 86400: os.remove(p)


if __name__ == '__main__':
    main()
