"""量配音的音高（2026-12-17 使用者：聲音要和 1 BTC 那支差不多，不要一段比一段高）。
用法：python voice_pitch.py <audio 資料夾> [...]；印出 mix.wav 的音高中位數，以及每 12 秒一段的中位數。
目標：中位數約 130 Hz（1 BTC 那支 132 Hz）；同一支裡分段的中位數差超過 10% 就重錄。"""
import sys, wave, numpy as np
def f0(x, sr):
    n = int(0.04 * sr); f = []
    for i in range(0, len(x) - n, n):
        s = x[i:i + n]
        if np.sqrt((s ** 2).mean()) < 0.03: continue
        s = s - s.mean(); c = np.correlate(s, s, 'full')[n - 1:]; lo, hi = int(sr / 300), int(sr / 70); k = lo + np.argmax(c[lo:hi])
        if c[k] > 0.4 * c[0]: f.append(sr / k)
    return np.array(f)
for d in sys.argv[1:]:
    w = wave.open(f'{d}/mix.wav'); sr = w.getframerate(); ch = w.getnchannels()
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    if ch > 1: x = x.reshape(-1, ch).mean(1)
    a = f0(x, sr); seg = int(12 * sr)
    parts = [np.median(p) for p in (f0(x[i:i + seg], sr) for i in range(0, len(x), seg)) if len(p) > 20]
    print(f'{d}: 中位 {np.median(a):.0f} Hz；每 12 秒 ' + ' '.join(f'{v:.0f}' for v in parts))
