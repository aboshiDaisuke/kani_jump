# 混ぜて、輪にして、音量をそろえて、mp3 に書き出す部分。どの曲も同じ
import os, json, struct, subprocess
import numpy as np
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from band import *
PAD = .5; FF = os.environ.get('FFMPEG', 'ffmpeg')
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
    # ほかの 4 曲の楽器
    'lead_h': (-24, 200, 0, [(450, -2, 1)], -9, .9), 'lead_x': (-22, 350, 13000, [], -10, 1), 'lead_t': (-19, 200, 0, [(420, -2, 1), (3500, 2, .7)], -10, .9), 'str_ld': (-27, 220, 0, [], -7, 1), 'str_sp': (-32, 250, 0, [], -7, 1), 'str_pz': (-29, 180, 0, [(450, -2, 1)], -9, 1), 'tranh': (-28, 220, 0, [(420, -2, 1)], -8, 1),
    'upr': (-21, 45, 5000, [(80, -11, .7), (210, 1, .9), (900, 4, .9)], -99, 0), # ウッドベース (paris・newyork)。いちばん低い所を引いて、弦をはじく音を出す
    'don': (-21.5, 38, 6000, [(250, -4, .8)], -16, .4), 'taiko': (-24, 80, 0, [(350, -3, .9), (3000, 2, .8)], -13, 1), 'kane': (-33, 600, 9000, [], -12, 1), 'wood': (-32, 500, 10000, [], -11, 1), 'bell': (-29, 1500, 12000, [], -12, 1), 'tri': (-35, 1500, 12000, [], -9, 1), 'bongo': (-30, 150, 0, [], -13, 1),
    'h_hrp': (-29, 250, 0, [], -7, 1), 'h_xyl': (-28, 500, 12000, [], -10, 1), 'h_trn': (-26, 250, 0, [(420, -2, 1)], -9, 1), 'h_bel': (-28, 1500, 12000, [], -12, 1),
    'h_gtr': (-23, 260, 0, [(400, -3, .9), (4000, 2, .7)], -13, 1), 'h_pno': (-27, 220, 0, [(400, -2, 1)], -12, .9), 'h_piz': (-28, 200, 0, [(450, -2, 1)], -9, 1), 'h_glk': (-28, 700, 13000, [], -8, 1), 'h_shk': (-29, 1500, 0, [], -16, 1), 'h_tmb': (-27, 1200, 14000, [], -12, 1),
}
SEND = -7
def fx(k, x):
    """楽器ごとの下ごしらえ"""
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
def circ(x):
    """くり返しとして数えた音量"""
    return lufs(np.vstack([x, x[:19200]]))
def write(out, name, x, rate):
    p = round(PAD * SR); y = np.vstack([x[-p:], x, x[:p]]).astype('<f4').tobytes(); w = f'{HERE}/wav/{name}.wav'
    open(w, 'wb').write(b'RIFF' + struct.pack('<I', 36 + len(y)) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 3, 2, SR, SR * 8, 8, 32) + b'data' + struct.pack('<I', len(y)) + y)
    subprocess.run([FF, '-y', '-loglevel', 'error', '-i', w, '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', rate, '-map_metadata', '-1', f'{out}/{name}.mp3'], check=True)

def opened(f): return np.frombuffer(subprocess.run([FF, '-loglevel', 'error', '-i', f, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, '<f4').reshape(-1, 2)
def echo(k): return lin(T[k][4] + SEND) if T[k][4] > -90 else 0
def finish(name, out, main, master, hot, info, save):
    """まとめ → 音量 → hot を本体に重ねても割れないようにする → 書き出し"""
    main, gr = ring(lambda x: glue(x, -23, 2), main * master)
    for _ in range(3): main = main * lin(LOUD['main'] - circ(main)); main, lg = ring(lambda x: limit(x, CEIL['main']), main)
    hot, _ = ring(lambda x: glue(x, -23, 2), hot * lin(-16 - circ(hot))); hot *= lin(LOUD['hot'] - circ(hot))
    raw, top = hot, CEIL['sum']
    for _ in range(4): # mp3 にすると山が少し伸びるので、書き出した物を開いて確かめ、-0.75dB をこえていたら天井を下げてやり直す
        need = np.minimum(1, ((top - np.abs(main)) / np.maximum(np.abs(raw), 1e-9)).min(1)); g = uniform_filter1d(minimum_filter1d(need, 481, mode='wrap'), 481, mode='wrap'); hot = raw * g[:, None]
        write(out, name, main, '192k'); write(out, f'{name}-hot', hot, '128k'); peak = np.abs(opened(f'{out}/{name}.mp3') + opened(f'{out}/{name}-hot.mp3')).max()
        if peak <= lin(-.75): break
        top *= lin(-.8) / peak
    if save: # 点検用: 楽器ごとの音と、使った録音
        stems, S, H = info; np.savez(f'{HERE}/{name}-stems.npz', **stems); json.dump(dict(used=S.used, hot=H.used, log=[[a, float(b), float(c), float(d)] for a, b, c, d in S.log]), open(f'{HERE}/{name}-used.json', 'w'))
    print(f'{name}: 本体 {circ(main):.1f} LUFS 最大 {db(np.abs(main).max()):.1f} / hot {circ(hot):.1f} 最大 {db(np.abs(hot).max()):.1f} / 重ねて {db(peak):.1f}dB（mp3 を開いて）、まとめ 平均 {gr.mean():.1f} 最大 {gr.max():.1f}dB、おさえ 最大 {-db(lg.min()):.1f}dB、hot のおさえ 最大 {-db(g.min()):.1f}dB・1dB以上 {(g<.89).mean()*100:.1f}%', flush=True)
def steps(S, points):
    """小節ごとの音量の段（dB）。[(小節, dB)]。切りかわりは 30ms"""
    t = np.arange(S.N) / SR - S.lead; x, y = [], []; bar = 4 * S.B; pts = list(points) + [(S.beats / 4, points[0][1])]
    for (b, d), (_, d0) in zip(pts[1:], pts): x += [b * bar - .06, b * bar - .03]; y += [d0, d]
    return lin(np.interp(t, x, y))[:, None]
