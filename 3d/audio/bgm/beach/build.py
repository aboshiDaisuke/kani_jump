# 曲を演奏して mp3 に書き出す。 python3 build.py <出力先> [f32フォルダは環境変数 F32]
import sys, os, json, struct, subprocess, time
import numpy as np
from band import *
import beach as song
OUT = sys.argv[1]; PAD = .5; FF = os.environ.get('FFMPEG', 'ffmpeg')
LOUD = dict(main=-15.5, hot=-24.); CEIL = dict(main=.8, sum=.91) # ほかの曲と同じ大きさ
# 楽器ごとの [音量, 低い所をここから切る Hz, 上を落とす Hz, こもりなどの直し [(Hz, dB, 幅)], 響きへ送る dB, 左右の広がり]
# 音量は「見本1 の 12 小節だけを鳴らしたときの大きさ (LUFS)」。その倍率を 48 小節ぜんぶに使うので、選ばれた釣り合いが変わらない
T = {
    'lead_p': (-19, 220, 0, [(400, -2, 1), (3500, 2.5, .7)], -12, .7), 'lead_g': (-27, 700, 13000, [], -8, 1), 'lead_z': (-25, 200, 0, [(450, -2, 1)], -9, .8), 'lead_k': (-26, 300, 0, [(500, -2, 1)], -10, 1),
    'uke': (-20, 220, 0, [(420, -3, 1), (900, -1.5, 1)], -13, 1), 'gtrR': (-23.5, 220, 0, [(320, -4, .9), (4000, 2, .7)], -13, 1), 'gtrL': (-25.5, 180, 0, [(260, -5, .8), (4000, 2.5, .7)], -13, 1),
    'pad_p': (-29, 130, 0, [(280, -4, .8)], -11, 1), 'str_lo': (-31, 100, 0, [(280, -2.5, 1)], -8, 1), 'str_mid': (-29, 200, 0, [(400, -2, 1)], -7, 1), 'str_hi': (-27.5, 260, 0, [], -7, 1),
    'mar': (-29, 220, 0, [(400, -2, 1)], -9, 1), 'bass': (-21, 38, 5000, [(200, -4, .9), (1000, 3, .9)], -99, 0),
    'kick': (-22, 35, 0, [(280, -6, .8), (3500, 5, .8)], -99, .2), 'snare': (-20.5, 150, 0, [(260, -3, 1), (500, -3, 1.2), (4500, 3, .7)], -15, .7), 'hat': (-28.5, 400, 14000, [], -99, .9), 'cym': (-27, 300, 0, [], -14, 1), 'tom': (-28, 70, 0, [(400, -4, 1)], -14, 1),
    'room': (-26, 90, 0, [(350, -2, 1)], -99, 1.1), 'shk': (-32, 1500, 0, [], -16, 1), 'tamb': (-31, 1200, 14000, [], -12, 1), 'swell': (-30, 300, 0, [], -14, 1),
    # 見本に無い飾り。鳴っている所の大きさで決める
    'harp': (-30, 250, 0, [], -7, 1), 'spark': (-33, 700, 13000, [], -7, 1),
    'h_gtr': (-23, 260, 0, [(400, -3, .9), (4000, 2, .7)], -13, 1), 'h_pno': (-27, 220, 0, [(400, -2, 1)], -12, .9), 'h_piz': (-28, 200, 0, [(450, -2, 1)], -9, 1), 'h_glk': (-28, 700, 13000, [], -8, 1), 'h_shk': (-29, 1500, 0, [], -16, 1), 'h_tmb': (-27, 1200, 14000, [], -12, 1),
}
SEND = -7
def fx(k, x):
    _, lo, hi, eq, send, w = T[k]; x = filt(x, 'high', lo, 2)
    if hi: x = filt(x, 'low', hi, 1)
    for h, d, q in eq: x = bell(x, h, d, q)
    return width(x, w) if w != 1 else x
def wrap(x, S):
    """余韻を頭へ、頭より前の音を終わりへ回りこませて、輪にする"""
    M = round(S.beats * S.B * SR); i0 = round(S.lead * SR); y = np.zeros((M, 2)); p = (np.arange(len(x)) - i0) % M
    for a in range(0, len(x), M): np.add.at(y, p[a:a + M], x[a:a + M])
    return y
def ring(f, x):
    """輪のまま、2 周目の結果を使う処理"""
    y, g = f(np.vstack([x, x])); return y[len(x):], g[len(x):]
def seam(L):
    return lambda x: lufs(np.vstack([x, x[:19200]]))
circ = seam(0)
def write(name, x, rate):
    p = round(PAD * SR); y = np.vstack([x[-p:], x, x[:p]]).astype('<f4').tobytes(); w = f'{HERE}/wav/{name}.wav'
    open(w, 'wb').write(b'RIFF' + struct.pack('<I', 36 + len(y)) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 3, 2, SR, SR * 8, 8, 32) + b'data' + struct.pack('<I', len(y)) + y)
    subprocess.run([FF, '-y', '-loglevel', 'error', '-i', w, '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', rate, '-map_metadata', '-1', f'{OUT}/{name}.mp3'], check=True)
band = lambda beats: Band(128, beats, seed=12, swing=song.SWING, tail=9)

os.makedirs(f'{HERE}/wav', exist_ok=True)
# 1) 見本1 の 12 小節だけを演奏して、楽器ごとの倍率と、全体の倍率を決める
R = band(192); song.main_part(R, 'core'); a = round((R.lead + 16 * R.B) * SR); b = a + round((48 * R.B + 4) * SR); G = {}; dry = np.zeros((b - a, 2)); wet = dry.copy()
for k, x in R.stem.items(): x = fx(k, x)[a:b]; G[k] = lin(T[k][0] - lufs(x)); dry += x * G[k]; wet += x * G[k] * (lin(T[k][4] + SEND) if T[k][4] > -90 else 0)
c = 16 * R.B; soft = lambda t, c: 10 ** (-1.3 * np.interp(t, [c - .03, c - .005], [1, 0]) / 20)
ref = filt(dry + reverb(wet), 'high', 30, 2) * soft(np.arange(b - a) / SR, c)[:, None]; MASTER = lin(-16 - lufs(ref))
if '--save' in sys.argv: np.savez_compressed(f'{HERE}/ref.npz', **{k: (fx(k, x)[a:b] * G[k]).astype('f4') for k, x in R.stem.items()})
# 2) 48 小節
S = band(192); song.main_part(S); t = np.arange(S.N) / SR - S.lead; dry = np.zeros((S.N, 2)); wet = dry.copy(); stems = {}
# サビの手前までは少しひかえて、サビで開く（見本と同じ 1.3dB）
B_ = S.B; bars = lambda n: n * 4 * B_; gain = np.interp(t, [bars(4) - .06, bars(4) - .03, bars(8) - .03, bars(8) - .005, bars(16) - .06, bars(16) - .03, bars(28) - .1, bars(28), bars(32) - .06, bars(32) - .03, bars(36) - .03, bars(36) - .005, bars(44) - .06, bars(44) - .03, bars(48) - .06, bars(48) - .03],
                         [-.3, -1.3, -1.3, 0, 0, -.4, -.4, -.2, -.2, -.7, -.7, 0, 0, -.6, -.6, -.3])
gain = lin(gain)[:, None]
for k, x in S.stem.items():
    x = fx(k, x); x = x * (G[k] if k in G else lin(T[k][0] - lufs(x))) ; dry += x; wet += x * (lin(T[k][4] + SEND) if T[k][4] > -90 else 0); stems[k] = (x * gain).astype('f4')
main = wrap(filt(dry + reverb(wet), 'high', 30, 2) * gain, S) * MASTER; main, gr = ring(lambda x: glue(x, -23, 2), main)
for _ in range(3): main = main * lin(LOUD['main'] - circ(main)); main, lg = ring(lambda x: limit(x, CEIL['main']), main)
# 3) hot
H = band(192); song.hot_part(H); dry = np.zeros((H.N, 2)); wet = dry.copy()
for k, x in H.stem.items():
    q = {'kick': -27, 'cym': -31, 'room': -34}.get(k, T[k][0]); x = fx(k, x); x = x * lin(q - lufs(x)); dry += x; wet += x * (lin(T[k][4] + SEND) if T[k][4] > -90 else 0); stems['H_' + k] = x.astype('f4')
hot = wrap(filt(dry + reverb(wet), 'high', 30, 2), H); hot, _ = ring(lambda x: glue(x, -23, 2), hot * lin(-16 - circ(hot))); hot *= lin(LOUD['hot'] - circ(hot))
from scipy.ndimage import minimum_filter1d, uniform_filter1d
need = np.minimum(1, ((CEIL['sum'] - np.abs(main)) / np.maximum(np.abs(hot), 1e-9)).min(1)); g = uniform_filter1d(minimum_filter1d(need, 481, mode='wrap'), 481, mode='wrap'); hot *= g[:, None]
write('beach', main, '192k'); write('beach-hot', hot, '128k')
if '--save' in sys.argv: np.savez(f'{HERE}/full.npz', **stems); json.dump(S.used, open(f'{HERE}/used.json', 'w')); json.dump(H.used, open(f'{HERE}/usedhot.json', 'w')); json.dump([[a, float(b), float(c), float(d)] for a, b, c, d in S.log], open(f'{HERE}/logfull.json', 'w'))
print(f'本体 {circ(main):.1f} LUFS 最大 {db(np.abs(main).max()):.1f} / hot {circ(hot):.1f} 最大 {db(np.abs(hot).max()):.1f} / 重ねて {db(np.abs(main+hot).max()):.1f}dB、まとめ 平均 {gr.mean():.1f} 最大 {gr.max():.1f}dB、おさえ 最大 {-db(lg.min()):.1f}dB、hot のおさえ 最大 {-db(g.min()):.1f}dB・1dB以上 {(g<.89).mean()*100:.1f}%')
