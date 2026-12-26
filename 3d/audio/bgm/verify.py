# 書き出した mp3 を戻して、長さ・つなぎ目・重ねたときの大きさを確かめる。
# python3 verify.py <mp3のフォルダ> <もとのwavのフォルダ>   (numpy と、環境変数 FFMPEG か PATH の ffmpeg)
import os, subprocess, sys
import numpy as np
SR = 44100
SONGS = {'title': (102, 24), 'beach': (128, 32), 'town': (138, 32), 'festival': (126, 32), 'snow': (122, 32)}
def read(f):
    raw = subprocess.run([os.environ.get('FFMPEG', 'ffmpeg'), '-loglevel', 'error', '-i', f, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, '<f4').reshape(-1, 2)
bad = 0
for name, (bpm, bars) in SONGS.items():
    loop = bars * 240 / bpm
    got = {}
    for tag in (name, name + '-hot'):
        x, w = read(f'{sys.argv[1]}/{tag}.mp3'), read(f'{sys.argv[2]}/{tag}.wav')
        a, n = int(10 * SR), 2 * SR
        ref = w[a:a + n, 0]
        lag = max(range(-1500, 1500), key=lambda l: float(ref @ x[a + l:a + l + n, 0]))
        s, e = round(.5 * SR), round((.5 + loop) * SR)
        y = np.concatenate([x[s:e], x[s:e]])  # 2 周つなげた所
        j = e - s
        step = np.abs(np.diff(y, axis=0)).max(1)
        seam, near = step[j - 1], np.sort(step[j - 2400:j + 2400])[-48]  # つなぎ目の飛び / まわり 0.1 秒の大きいほうの飛び
        same = np.abs(x[s:s + 9000] - x[e:e + 9000]).max() if len(x) >= e + 9000 else 9
        ok = abs(lag) <= 2 and seam <= near and len(x) / SR >= loop + 1 - .001
        bad += not ok
        got[tag] = x[s:e]
        print(f"{'OK  ' if ok else 'だめ '}{tag:13s} 長さ {len(x)/SR:.3f}秒 (要る長さ {loop+1:.3f}) ずれ {lag/SR*1000:+.2f}ms つなぎ目の飛び {seam:.4f} (まわり {near:.4f}) 頭と続きの差 {same:.3f} 最大 {20*np.log10(np.abs(x).max()):.1f}dB")
    peak = np.abs(got[name] + got[name + '-hot']).max()
    bad += peak >= 1
    print(f"{'OK  ' if peak < 1 else 'だめ '}{name} を重ねた最大 {20*np.log10(peak):.1f}dB")
sys.exit(bool(bad))
