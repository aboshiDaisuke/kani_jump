# 曲を演奏して mp3 に書き出す。 python3 build.py <出力先> [曲名…]   録音の場所は環境変数 F32
import sys, os
import numpy as np
from mix import *

def beach(out, save):
    """海の曲。ユーザーが選んだ見本1 の 12 小節で決めた倍率を、48 小節ぜんぶに使う（釣り合いを変えない）"""
    import beach as song
    band = lambda: Band(128, 192, seed=12, swing=song.SWING, tail=9)
    R = band(); song.main_part(R, 'core'); a = round((R.lead + 16 * R.B) * SR); b = a + round((48 * R.B + 4) * SR); G = {}; dry = np.zeros((b - a, 2)); wet = dry.copy()
    for k, x in R.stem.items(): x = fx(k, x)[a:b]; G[k] = lin(T[k][0] - lufs(x)); dry += x * G[k]; wet += x * G[k] * echo(k)
    c = 16 * R.B; soft = 10 ** (-1.3 * np.interp(np.arange(b - a) / SR, [c - .03, c - .005], [1, 0]) / 20)
    master = lin(-16 - lufs(filt(dry + reverb(wet), 'high', 30, 2) * soft[:, None])); R = None
    S = band(); song.main_part(S); t = np.arange(S.N) / SR - S.lead; bars = lambda n: n * 4 * S.B
    gain = lin(np.interp(t, [bars(4) - .06, bars(4) - .03, bars(8) - .03, bars(8) - .005, bars(16) - .06, bars(16) - .03, bars(28) - .1, bars(28), bars(32) - .06, bars(32) - .03, bars(36) - .03, bars(36) - .005, bars(44) - .06, bars(44) - .03, bars(48) - .06, bars(48) - .03],
                         [-.3, -1.3, -1.3, 0, 0, -.4, -.4, -.2, -.2, -.7, -.7, 0, 0, -.6, -.6, -.3]))[:, None]
    H = band(); song.hot_part(H); both(out, 'beach', S, H, G, gain, master, save)
def other(name, out, save):
    """ほかの曲。サビで測った大きさで楽器ごとの倍率を決める"""
    from songs import SONGS
    if name not in SONGS: from songs_trip import TRIP as SONGS # 旅の 5 つの世界
    if name not in SONGS: from songs_boss import BOSS as SONGS # ボス戦
    song = SONGS[name]()
    def band():
        S = Band(song.bpm, 192, seed=song.seed, swing=song.swing, tail=9); S.skip = r'hh_closed_vl2_rr4'; return S # この一打だけ、当たる音が針のように鋭い
    T.update(getattr(song, 'voices', {})) # その曲だけの音
    for k, d in song.mix.items(): T[k] = (d, *T[k][1:])
    S = band(); song.play(S); a, b = (round((S.lead + n * 4 * S.B) * SR) for n in song.ref); G = {}
    for k, x in S.stem.items():
        y = fx(k, x); most = max(lufs(y[round((S.lead + p[0] * 4 * S.B) * SR):][:round(32 * S.B * SR)]) for p in song.form); L = lufs(y[a:b])
        G[k] = lin(T[k][0] - (L if L > most - 5 else most)) # サビでほとんど鳴らない楽器は、いちばん鳴る区切りで測る
    H = band(); song.hot(H); both(out, name, S, H, G, steps(S, song.gain), None, save)
def both(out, name, S, H, G, gain, master, save):
    dry = np.zeros((S.N, 2)); wet = dry.copy(); stems = {}
    for k, x in S.stem.items():
        x = fx(k, x); x = x * (G[k] if k in G else lin(T[k][0] - lufs(x))); dry += x; wet += x * echo(k)
        if save: stems[k] = (x * gain).astype('f4')
    main = wrap(filt(dry + reverb(wet), 'high', 30, 2) * gain, S); S.stem = {}
    if master is None: master = lin(-16 - circ(main))
    dry = np.zeros((H.N, 2)); wet = dry.copy()
    for k, x in H.stem.items():
        q = {'kick': -27, 'cym': -31, 'room': -34, 'taiko': -30}.get(k, T[k][0]); x = fx(k, x); x = x * lin(q - lufs(x)); dry += x; wet += x * echo(k)
        if save: stems['H_' + k] = x.astype('f4')
    hot = wrap(filt(dry + reverb(wet), 'high', 30, 2), H); H.stem = {}; finish(name, out, main, master, hot, (stems, S, H), save)

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--save']; save = '--save' in sys.argv; os.makedirs(f'{HERE}/wav', exist_ok=True); os.makedirs(args[0], exist_ok=True)
    for name in args[1:] or ['title', 'beach', 'town', 'festival', 'snow', 'gotanda', 'kyoto', 'paris', 'newyork', 'cyber', 'boss']:
        keep = dict(T); beach(args[0], save) if name == 'beach' else other(name, args[0], save); T.clear(); T.update(keep)
