#!/usr/bin/env python3
"""X榜單（xbangdan.com）新帳號名單：抓榜、存進私人倉庫（2026-12-12 建立）。

為什麼：12/08–12/11 回追最多的是 1 萬粉以下帳號；X榜單「財經、1千-1万、涨粉、7天」列的就是這一段、而且最近在漲粉。
名單存私人 ops/replies/xbangdan.json，xsearch.py --list xbangdan 用 from: 分批搜這些人講 BTC 的帖。

更新（名單超過 7 天、xsearch.py 會提醒）：
  1. python3 ops/replies/xbangdan.py --js   印出抓榜的 JavaScript
  2. 內建瀏覽器打開 https://xbangdan.com/accounts/（免登入），依序點「财经」「1千-1万」「涨粉」「7天」，
     跑那段 JS（自己翻 10 頁，約 15 秒），回傳的字串存進 scratchpad 一個檔
  3. python3 ops/replies/xbangdan.py <那個檔>   排掉 stopped、固定名單、7 天發帖不到 5 則，寫回私人倉庫
  4. 私人倉庫 commit、push（ops/replies/xbangdan.json）
"""
import json, os, re, sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import opsprivate   # noqa: E402

JS = r"""const n=s=>{s=(s||'').trim();if(s==='-'||!s)return 0;return s.endsWith('万')?Math.round(parseFloat(s)*1e4):parseInt(s)};
const ext=()=>[...document.querySelectorAll('table tbody tr')].map(r=>{const a=r.querySelector('a[href^="https://x.com/"]');const t=[...r.querySelectorAll('td')].map(td=>td.innerText.replace(/\s+/g,' ').trim());if(!a)return null;const [f,g]=t[2].split(' ');return [a.href.split('/').pop(),f,g,t[4],t[5],n(t[6].split(' ')[0]),/互/.test(t[1])?1:0].join(',')}).filter(Boolean);
let all=ext();
for(let p=2;p<=10;p++){const nx=[...document.querySelectorAll('button,a')].find(b=>b.innerText.trim()==='下一页');if(!nx)break;const last=all[all.length-1];nx.click();for(let i=0;i<30;i++){await new Promise(r=>setTimeout(r,300));const e=ext();if(e.length&&!all.includes(e[0]))break;}all=all.concat(ext().filter(x=>!all.includes(x)));}
all.join(';')"""

MUTUAL_CM = 3000   # 7 天評論這麼多的多半是互關號：可以回，一天不超過 5 則


def build(raw):
    W = json.load(open(opsprivate.path('replies', 'watchlist.json'), encoding='utf-8'))
    wl = {a['handle'].lower() for a in W['accounts']}
    st = {k.lower() for k in W.get('stopped', {}).get('accounts', {})}
    acc, drop = [], {}
    for r in re.sub(r'\s', '', raw.strip().strip('"')).split(';'):
        if not r: continue
        h, f, g, p, c, av, mu = r.split(',')
        f, g, p, c, av, mu = int(f), int(g), int(p), int(c), int(av), int(mu)
        why = 'stopped' if h.lower() in st else '固定名單' if h.lower() in wl else '7 天發帖不到 5' if p < 5 else None
        if why:
            drop.setdefault(why, []).append(h); continue
        acc.append({'h': h, 'fol': f, 'gain7': g, 'posts7': p, 'cm7': c, 'avg7': av, 'mutual': bool(mu or c >= MUTUAL_CM)})
    return acc, drop


def main():
    if '--js' in sys.argv or len(sys.argv) < 2:
        print(__doc__.split('更新')[1] if len(sys.argv) < 2 else '')
        print(JS); return
    acc, drop = build(open(sys.argv[1], encoding='utf-8').read())
    p = opsprivate.path('replies', 'xbangdan.json')
    old = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    old_h = {a['h'].lower() for a in old.get('accounts', [])}
    out = {k: old[k] for k in ('_about', 'source', 'fields') if k in old}
    out.update({'updated': date.today().isoformat(), 'accounts': acc})
    s = json.dumps(out, ensure_ascii=False, indent=1)
    s = re.sub(r'\{\n\s+("h".*?)\n\s+\}', lambda m: '{' + re.sub(r'\n\s+', ' ', m.group(1)) + '}', s, flags=re.S)
    open(p, 'w', encoding='utf-8').write(s + '\n')
    new = [a['h'] for a in acc if a['h'].lower() not in old_h]
    print(f'寫回 {p}：{len(acc)} 個帳號（互關號 {sum(a["mutual"] for a in acc)}），新上榜 {len(new)} 個')
    for w, hs in drop.items():
        print(f'  排掉 {w} {len(hs)} 個：{"、".join(hs[:15])}')


if __name__ == '__main__':
    main()
