"""逐段把配音送 Gemini 轉寫，核對唸錯的字（數字、買／賣、年份最常出錯）。
用法：[TXH=<hash1,hash2,...>] python tx_check.py <audio 資料夾> <暫存資料夾> <model>；hash 是 audio 資料夾裡 gemini_<hash>.wav。
模型輪流用 gemini-3.8-flash、gemini-3.7-flash、gemini-3.6-flash、gemini-3.5-flash（免費額度一個模型一天有限，429 就換下一個）。"""
import base64, json, os, subprocess, sys, urllib.request, glob
import imageio_ffmpeg
A, OUT, MODEL = sys.argv[1], sys.argv[2], sys.argv[3]
key = [l.split('=', 1)[1].strip() for l in open(os.path.expanduser('~/.gemini_key')) if l.startswith('GEMINI_API_KEY')][0]
fs = [os.path.join(A, f'gemini_{h}_sr.wav') for h in (os.environ['TXH'].split(',') if os.environ.get('TXH') else json.load(open(os.path.join(A, 'chunks.json'))))]   # 沒給 TXH 就讀 make_audio.py 寫的 chunks.json
for i, f in enumerate(fs):
    mp3 = os.path.join(OUT, f'c{i}.mp3')
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', f, '-ac', '1', '-b:a', '64k', mp3], check=True)
    body = {'contents': [{'parts': [{'inline_data': {'mime_type': 'audio/mp3', 'data': base64.b64encode(open(mp3, 'rb').read()).decode()}},
                                    {'text': '逐字轉寫這段台灣華語配音，用繁體中文，數字照唸出來的寫成中文字，英文照原樣。只輸出轉寫內容。'}]}]}
    req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={key}', json.dumps(body).encode(), {'Content-Type': 'application/json'})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=180)); txt = r['candidates'][0]['content']['parts'][0]['text']
    except Exception as e:   # 429 印出是每分鐘還是每天的額度
        import re; m = e.read().decode() if hasattr(e, 'read') else ''
        txt = f'FAILED {e} ' + ' '.join(re.findall(r'(per (?:day|minute)|PerDay\w*|PerMinute\w*|retry in [\d.hms]+)', m))
    print(f'== chunk {i} ({os.path.basename(f)})\n{txt}\n', flush=True)
