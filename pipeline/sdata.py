# -*- coding: utf-8 -*-
"""把 site-data 分支上的資料檔拉到工作目錄（2026-12-20 repo 瘦身）。

latest.json、各頁資料（data/next*.js）、app/index.html 這些機器每次重寫的大檔不進 main，放在 site-data 分支（永遠只有一個提交，
清單在 .github/site-data.txt）。流程用 .github/site_data.sh；這支給其他會讀這些檔的地方用：本機、每日判讀的排程、運營工具。

    python3 pipeline/sdata.py            # 拉最新的（和上次同一版就不動）
    python3 pipeline/sdata.py --force    # 不管有沒有變都重拉
    import sdata; sdata.ensure()         # 在程式裡：檔案不在、或距離上次檢查超過 10 分鐘才去看

做法：先問 GitHub 現在 site-data 是哪個提交（git ls-remote），和上次記下的一樣就不動；不一樣就下載那個提交的壓縮檔
（codeload.github.com，不會在本機的 .git 裡留物件），下載不了再退回 git fetch。只解清單裡的路徑，不動 git 的索引。
還沒切換的 clone（這些檔在 main 上還是追蹤中的檔）什麼都不做：那時 main 才是正本，拉下來只會讓 git status 變髒。
"""
import fnmatch, io, os, subprocess, sys, tarfile, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = os.path.join(ROOT, '.github', 'site-data.txt')
BR = 'site-data'
REPO = 'North7/daybreak'


def _git(*a, **kw):
    return subprocess.run(['git', '-C', ROOT] + list(a), capture_output=True, text=True, **kw)


def _pats():
    return [l.strip() for l in open(LIST, encoding='utf-8') if l.strip() and not l.lstrip().startswith('#')]


def _mark():
    g = _git('rev-parse', '--git-dir').stdout.strip()
    g = g if os.path.isabs(g) else os.path.join(ROOT, g)
    return os.path.join(g, 'site-data.sha')


def tracked():
    """這個 clone 的 main 還追蹤著清單裡的檔（還沒切換）。"""
    return bool(_git('ls-files', '--', 'data/latest.json').stdout.strip())


def _want(name, pats):
    return any(fnmatch.fnmatchcase(name, p) for p in pats)


def _extract(tf, pats, strip):
    n = 0
    for m in tf:
        if not m.isfile(): continue
        name = m.name.split('/', 1)[1] if strip and '/' in m.name else m.name
        if name.startswith(('/', '..')) or '/../' in name or not _want(name, pats): continue   # 只解清單裡的路徑
        dst = os.path.join(ROOT, name); os.makedirs(os.path.dirname(dst), exist_ok=True)
        tmp = dst + '.sdtmp'
        with open(tmp, 'wb') as f: f.write(tf.extractfile(m).read())
        os.replace(tmp, dst); n += 1
    return n


def pull(force=False, quiet=False):
    say = (lambda *a: None) if quiet else (lambda *a: print(*a, file=sys.stderr))
    if tracked(): say('sdata：這個 clone 的 main 還帶著這些檔（還沒切換），不用拉'); return None
    r = _git('ls-remote', 'origin', 'refs/heads/' + BR)
    sha = (r.stdout.split() or [''])[0]
    if not sha:
        r = subprocess.run(['git', 'ls-remote', 'https://github.com/%s.git' % REPO, 'refs/heads/' + BR], capture_output=True, text=True)
        sha = (r.stdout.split() or [''])[0]
    if not sha: raise RuntimeError('問不到 site-data 分支現在的提交（網路或權限）')
    mk = _mark(); pats = _pats()
    try: old = open(mk).read().strip()
    except Exception: old = ''
    if old == sha and not force and os.path.exists(os.path.join(ROOT, 'data', 'latest.json')):
        os.utime(mk, None); say('sdata：已經是最新（%s）' % sha[:8]); return sha
    n = 0
    try:
        req = urllib.request.Request('https://codeload.github.com/%s/tar.gz/%s' % (REPO, sha), headers={'User-Agent': 'daybreak-sdata'})
        with urllib.request.urlopen(req, timeout=120) as resp:
            n = _extract(tarfile.open(fileobj=io.BytesIO(resp.read()), mode='r:gz'), pats, True)
    except Exception as e:
        say('sdata：壓縮檔下載不了（%s），改用 git fetch' % str(e)[:80])
        if _git('fetch', '-q', '--depth', '1', 'origin', BR).returncode: raise RuntimeError('git fetch origin %s 也失敗' % BR)
        raw = subprocess.run(['git', '-C', ROOT, 'archive', 'FETCH_HEAD'], capture_output=True).stdout
        n = _extract(tarfile.open(fileobj=io.BytesIO(raw), mode='r:'), pats, False)
        sha = _git('rev-parse', 'FETCH_HEAD').stdout.strip() or sha
    if not n: raise RuntimeError('site-data 裡沒有清單內的檔')
    open(mk, 'w').write(sha)
    say('sdata：拉了 %d 個檔（site-data %s）' % (n, sha[:8])); return sha


def ensure(max_age=600):
    """讀資料檔之前呼叫：檔案不在就拉；在的話，距離上次檢查超過 max_age 秒才再問一次。出錯只印出來，讓呼叫的程式照原樣往下走。"""
    try:
        if tracked(): return
        mk = _mark(); have = os.path.exists(os.path.join(ROOT, 'data', 'latest.json'))
        if have and os.path.exists(mk) and time.time() - os.path.getmtime(mk) < max_age: return
        pull(quiet=have)
    except Exception as e:
        print('sdata：拉不到最新資料（%s）；用工作目錄裡現有的檔' % e, file=sys.stderr)


if __name__ == '__main__':
    try: pull(force='--force' in sys.argv)
    except Exception as e: print('sdata 失敗：%s' % e, file=sys.stderr); sys.exit(1)
