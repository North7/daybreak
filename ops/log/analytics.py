#!/usr/bin/env python3
"""X 官方 Analytics → 成效紀錄（2026-12-12 起）。

fxtwitter 只有瀏覽數；X Analytics（x.com/i/account_analytics）每則貼文和回覆還有
主頁點擊（ProfileVisits）、新追蹤（Follows）、收藏（Bookmark），是 X 自己算的，
比拿追蹤者名單前後比對去猜「誰是看了哪則回覆才追」準。

Analytics 的資料要登入才讀得到，所以經過內建瀏覽器（已登入 @aronlabX）：

  1. 內建瀏覽器打開 https://x.com/i/account_analytics/content?type=replies
  2. python3 ops/log/analytics.py hook        印出攔截器 JS，用 javascript_tool 在那一頁執行
  3. 點一下頁面上的 7D／2W／4W 任一個（讓頁面自己發一次查詢，攔截器記下它的標頭）
  4. python3 ops/log/analytics.py js 2026-12-09 2026-12-10   印出查詢 JS，在同一頁執行
  5. 把 JS 回傳的文字原樣存成檔案，python3 ops/log/analytics.py merge <檔案>（或從 stdin）

標頭只留在那一頁的記憶體裡，不印出、不存檔。頁面一重新整理就要從第 2 步重來。
頁面上的 2W／4W 只回最近 500 則上下，所以第 4 步一天查一次（台北時間 00:00–23:59）。

merge 寫進私人倉庫 ops/log/<日期>.json：
  posts[].an = {"imp", "pv", "fol", "bm"}   有主頁點擊／追蹤／收藏的才有完整數字，其他填 0、imp 為 None
  analytics  = {"at", "n", "replies": {...}, "orig": {...}, "unlogged": [...]}   當天合計
"""
import json, os, sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import log   # noqa: E402

HOOK = r"""window.__an={hdr:null,base:null};
const __of=window.fetch;
window.fetch=function(...a){try{const u=String(a[0]&&a[0].url||a[0]);
 if(u.includes('contentPageQuery')){const h=a[1]&&a[1].headers;const o={};
  if(h)(h instanceof Headers?[...h.entries()]:Object.entries(h)).forEach(([k,v])=>o[k.toLowerCase()]=v);
  delete o['x-client-transaction-id'];window.__an={hdr:o,base:u.split('?')[0]};}}catch(e){}
 return __of.apply(this,a)};
'hook ok：點一下 7D／2W／4W，再跑 js'"""

JS = r"""const days=%s;
if(!window.__an||!window.__an.hdr) throw new Error('先跑 hook，再點一下 7D／2W／4W');
const M=["Impressions","Engagements","Bookmark","Follows","ProfileVisits"];
const out=[];
for(const d of days){
 const f=new Date(d+'T00:00:00+08:00'),t=new Date(f.getTime()+86400e3-1);
 const v={from_time:f.toISOString(),to_time:t.toISOString(),max_results:1000,query_page_size:100,requested_metrics:M};
 const r=await fetch(window.__an.base+'?variables='+encodeURIComponent(JSON.stringify(v)),{headers:window.__an.hdr,credentials:'include'});
 if(r.status!==200){out.push(d+' ERROR '+r.status);continue}
 const j=await r.json();
 const ts=(j.data.viewer_v2.user_results.result.tweets_results||[]).filter(x=>x.result&&x.result.details);
 const S={r:[0,0,0,0,0],o:[0,0,0,0,0]};const rows=[];
 for(const x of ts){const m={};(x.result.organic_metrics_total||[]).forEach(o=>m[o.metric_type]=o.metric_value||0);
  const rep=/^@/.test(x.result.details.full_text)?1:0;const a=[m.Impressions||0,m.ProfileVisits||0,m.Follows||0,m.Bookmark||0];
  const s=S[rep?'r':'o'];s[0]++;a.forEach((v,i)=>s[i+1]+=v);
  if(a[1]||a[2]||a[3])rows.push([x.rest_id,...a,rep].join(':'));}
 out.push(d+' r='+S.r.join(',')+' o='+S.o.join(',')+' | '+rows.join(' '));
}
out.join('\n')"""


def merge(text):
    at = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    text = text.strip().strip('"').replace('\\n', '\n')   # javascript_tool 回傳的是帶引號、\n 沒展開的字串
    for line in text.splitlines():
        line = line.strip().strip('"')
        if not line or ' ERROR ' in line:
            if line: print('略過', line)
            continue
        head, _, body = line.partition(' | ')
        date, rs, os_ = head.split()
        tot = lambda s: dict(zip(('n', 'imp', 'pv', 'fol', 'bm'), map(int, s.split('=')[1].split(','))))
        rows = {}
        for tok in body.split():
            i, imp, pv, fol, bm, rep = tok.split(':')
            rows[i] = {'imp': int(imp), 'pv': int(pv), 'fol': int(fol), 'bm': int(bm), 'reply': rep == '1'}
        D = log.load(date)
        ids = set()
        for p in D['posts']:
            ids.add(p['id'])
            r = rows.get(p['id'])
            p['an'] = {k: r[k] for k in ('imp', 'pv', 'fol', 'bm')} if r else {'imp': None, 'pv': 0, 'fol': 0, 'bm': 0}
        D['analytics'] = {'at': at, 'replies': tot(rs), 'orig': tot(os_),
                          'unlogged': sorted(i for i in rows if i not in ids)}
        log.save(D)
        R, O = D['analytics']['replies'], D['analytics']['orig']
        print(f"{date}：回覆 {R['n']} 則、曝光 {R['imp']:,}、主頁點擊 {R['pv']}、新追蹤 {R['fol']}；"
              f"原創 {O['n']} 則、曝光 {O['imp']:,}、主頁點擊 {O['pv']}、新追蹤 {O['fol']}；"
              f"有數字但紀錄裡沒有的 {len(D['analytics']['unlogged'])} 則")


def main(a):
    if not a or a[0] not in ('hook', 'js', 'merge'):
        sys.exit(__doc__)
    if a[0] == 'hook':
        print(HOOK)
    elif a[0] == 'js':
        print(JS % json.dumps(a[1:] or [log.today()]))
    else:
        merge(open(a[1]).read() if len(a) > 1 else sys.stdin.read())


if __name__ == '__main__':
    main(sys.argv[1:])
