"""把當天的日報短片放上去，讓發文小幫手換成影片（2026-12-17 使用者：日報配影片）。
1. 影片傳到 GitHub Release daily-video（大檔不進程式庫），檔名 daybreak-<日期>.mp4；只留最近 7 天。
2. 寫 data/daily_video.json（日期、期數、檔名、長度），推到 main。小幫手從 /ops-live/ 即時讀，日期對上 x_post.json 就把中文日報的配圖換成影片。
用法：python publish_daily.py <daybreak-ops 倉庫> <日期> <mp4> <edition> [--dry]"""
import datetime as D, json, os, subprocess, sys
REPO, DATE, MP4, ED = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
DRY = '--dry' in sys.argv; TAG, KEEP = 'daily-video', 7
NAME = f'daybreak-{DATE}.mp4'
def sh(*a, check=True, **k): return subprocess.run(a, cwd=REPO, check=check, capture_output=True, text=True, **k)
assert os.path.getsize(MP4) < 200e6
br = sh('git', 'branch', '--show-current').stdout.strip(); assert br == 'main', f'daybreak-ops 不在 main（{br}），先確認別的 session 沒在用'
import imageio_ffmpeg
info = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-i', MP4], capture_output=True, text=True).stderr
dur = next(l for l in info.splitlines() if 'Duration' in l).split('Duration: ')[1].split(',')[0]
secs = round(sum(float(x) * m for x, m in zip(dur.split(':'), (3600, 60, 1))), 1)
if DRY: print('dry', NAME, secs); sys.exit()
if sh('gh', 'release', 'view', TAG, check=False).returncode:
    sh('gh', 'release', 'create', TAG, '--title', '每天的日報短片（不放進程式庫，只留最近 7 天）', '--notes', '發文小幫手從 /ops-live/video/<檔名> 讀；ops/video/publish_daily.py 上傳。', '--latest=false')
tmp = os.path.join(os.path.dirname(os.path.abspath(MP4)), NAME)
if os.path.abspath(MP4) != tmp:
    import shutil; shutil.copyfile(MP4, tmp)
sh('gh', 'release', 'upload', TAG, tmp, '--clobber')
assets = json.loads(sh('gh', 'release', 'view', TAG, '--json', 'assets').stdout)['assets']
cut = (D.date.fromisoformat(DATE) - D.timedelta(days=KEEP)).isoformat()
for a in assets:
    n = a['name']
    if n.startswith('daybreak-') and n[9:19] < cut: sh('gh', 'release', 'delete-asset', TAG, n, '-y'); print('刪掉舊的', n)
sh('git', 'pull', '-q', '--rebase', '--autostash', 'origin', 'main')
out = {'date': DATE, 'edition': ED, 'video': NAME, 'seconds': secs, 'url': f'https://github.com/North7/daybreak/releases/download/{TAG}/{NAME}',
       'made_utc': D.datetime.now(D.timezone.utc).isoformat(timespec='seconds')}
p = os.path.join(REPO, 'data', 'daily_video.json'); json.dump(out, open(p, 'w'), ensure_ascii=False, indent=1); open(p, 'a').write('\n')
sh('git', 'add', 'data/daily_video.json')
sh('git', 'commit', '-q', '-m', f'video: {DATE} 日報短片（No.{ED:03d}，{secs:.0f} 秒）', '-m', 'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>')
for k in range(3):
    if sh('git', 'push', '-q', 'origin', 'main', check=False).returncode == 0: break
    sh('git', 'pull', '-q', '--rebase', '--autostash', 'origin', 'main')
else: raise SystemExit('push 失敗')
print('published', NAME, secs, 's')
