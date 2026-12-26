# 録音を譜面どおりに並べて演奏し、混ぜる道具（合成音は使わない）。numpy と scipy がいる
import json, os, re, glob
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, lfilter
from wavread import load
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
F32 = os.environ.get('F32') or os.path.join(HERE, '..', 'f32')
META = json.load(open(os.path.join(HERE, 'meta.json')))
FILES = sorted(os.listdir(F32)); HAVE = set(FILES)
db = lambda x: 20 * np.log10(max(1e-9, x))
lin = lambda d: 10 ** (d / 20)

KITS = {}
for _f, _q in META.items(): KITS.setdefault(_q['k'], []).append((_f, _q))
_find = {}
def find(pat, how=re.search):
    """名前が pat に合う録音の一覧（一度調べたら覚えておく）"""
    if (pat, how) not in _find: _find[pat, how] = [f for f in FILES if how(pat, f)]
    return _find[pat, how]
_cache = {}
def sample(f):
    """録音を読む。on = 音の始まり、wait = 始まりからしっかり鳴るまで、ref = 出だし 0.2 秒の大きさ"""
    if f in _cache: return _cache[f]
    x = load(f'{F32}/{f}').astype(np.float64)[:SR * 9]
    if x.shape[1] == 1: x = np.repeat(x, 2, 1); mono = True
    else: x = x[:, :2]; mono = False
    a = np.abs(x).max(1); pk = a[:SR].max(); on = int(np.argmax(a > pk * .05)); w = a[on:on + 9600]
    wait = int(np.argmax(w > w.max() * .5)); ref = np.sqrt((x[on:on + 9600] ** 2).mean())
    _cache[f] = dict(x=x, on=on, wait=wait, ref=ref, late=int(w.argmax()), mono=mono)
    return _cache[f]

def filt(x, kind, hz, order=2):
    return sosfilt(butter(order, hz, kind, fs=SR, output='sos'), x, axis=0)
def bell(x, hz, gain, q=1.0):
    A = 10 ** (gain / 40); w = 2 * np.pi * hz / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + al * A, -2 * c, 1 - al * A]); a = np.array([1 + al / A, -2 * c, 1 - al / A])
    return lfilter(b / a[0], a / a[0], x, axis=0)

class Band:
    def __init__(self, bpm, beats, seed=1, swing=.5, lead=.5, tail=4):
        self.B = 60 / bpm; self.lead = lead; self.beats = beats; self.swing = swing
        self.N = int(SR * (lead + beats * self.B + tail)); self.rng = np.random.default_rng(seed)
        self.stem = {}; self.last = {}; self.log = []; self.shift = 0; self.used = []
        self.skip = None # ドラムで使わない録音の名前（海の曲では使わない）
    def sw(self, n):
        """8 分の裏だけ、ほんの少し後ろへ"""
        i = np.floor(n); f = n - i; s = self.swing
        return i + (f * 2 * s if f <= .5 else s + (f - .5) * 2 * (1 - s))
    def put(self, stem, f, n, g, r=1., dur=9e9, rel=.08, pan=0., late=0., jit=3., skip=0., fin=.002, lp=0, align=True):
        """録音 f を n 拍目に鳴らす。dur 拍の長さ、late/jit ミリ秒、skip 秒だけ録音の中から始める"""
        n = n + self.shift; s = sample(f); b = self.stem.setdefault(stem, np.zeros((self.N, 2)))
        pre = 0 if skip else min(s['on'], 144 if align else 720); a0 = s['on'] - pre + int(skip * SR)
        t = (self.lead + self.sw(n) * self.B) * SR + (late + np.clip(self.rng.normal(0, 1), -2, 2) * jit) * SR / 1000
        t -= (pre + (max(0, s['wait'] - 200) if align and not skip else 0)) / r
        L = int(min((len(s['x']) - a0 - 3) / r, (dur * self.B + rel * 7) * SR)); o = int(round(t))
        if o < 0: L += o; a0 += int(-o * r); o = 0
        L = min(L, self.N - o)
        if L <= 0: return
        p = a0 + np.arange(L) * r; k = p.astype(int); fr = (p - k)[:, None]; x = s['x']
        y0, y1, y2, y3 = x[np.maximum(k - 1, 0)], x[k], x[k + 1], x[k + 2]
        y = y1 + .5 * fr * (y2 - y0 + fr * (2 * y0 - 5 * y1 + 4 * y2 - y3 + fr * (3 * (y1 - y2) + y3 - y0))) if r != 1 else y1.copy()
        e = np.ones(L); h = int(dur * self.B * SR) if dur < 1e6 else L
        if h < L: e[h:] = np.exp(-np.arange(L - h) / (rel * SR))
        m = max(2, int(fin * SR)); m = min(m, L); e[:m] *= .5 - .5 * np.cos(np.pi * np.arange(m) / m)
        m = min(1200, L); e[-m:] *= np.linspace(1, 0, m)
        if lp: y = filt(y, 'low', lp, 1)
        if s['mono']: gl, gr = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414
        else: gl, gr = min(1, 1 - pan), min(1, 1 + pan)
        b[o:o + L] += y * e[:, None] * [g * gl, g * gr]
        self.log.append((stem, n, min(dur, L / SR / self.B), g)); self.used.append((stem, round(n, 3), f, round(12 * np.log2(r), 2)))
    def pick(self, key, c):
        w = [f for f in c if f != self.last.get(key)] or c
        f = w[int(self.rng.integers(len(w)))]; self.last[key] = f; return f
    def note(self, kit, stem, n, m, dur, v, alt=1, curve=1.35, layers=None, avoid=None, **o):
        """高さのある音。強さに合った録音を選び、同じ録音は続けない。alt: 半音いくつ隣の録音まで借りて変化をつけるか"""
        A = KITS[kit]; vs = sorted({q['v'] for _, q in A})
        cut = layers or [i / len(vs) for i in range(1, len(vs))]; want = vs[sum(v >= c for c in cut)]
        A = [(f, q) for f, q in A if q['v'] == want]; d = min(abs(q['m'] - m) for _, q in A)
        if d > 6: raise ValueError(f'{kit} の録音がない高さ {m}')
        c = [f for f, q in A if abs(q['m'] - m) <= max(d, alt)]
        if avoid is not None: c = [f for f in c if f not in avoid] or c # 同じ和音の中で、同じ録音を 2 本の弦に使わない
        f = self.pick((stem, m), c); q = META[f]
        if avoid is not None: avoid.add(f)
        g = v ** curve * .1 / sample(f)['ref'] * (1 + self.rng.normal(0, .03))
        self.put(stem, f, n, g, r=2 ** ((m - q['m'] - q['ct'] / 100) / 12), dur=dur, **o)
    def sus(self, kit, stem, n, m, dur, v, late=-60, fin=.09, rel=.16, skip=.3, **o):
        """弦の長い音。ゆっくり立ち上がる録音なので、鳴り始めた所から、ふくらませて入る"""
        A = [(f, q) for f, q in KITS[kit] if q['v'] >= 2]; d = min(abs(q['m'] - m) for _, q in A)
        f = self.pick((stem, m), [f for f, q in A if abs(q['m'] - m) == d]); q = META[f]; s = sample(f)
        a = s['on'] + int(skip * SR); ref = np.sqrt((s['x'][a:a + SR] ** 2).mean())
        self.put(stem, f, n, v * .1 / ref, r=2 ** ((m - q['m'] - q['ct'] / 100) / 12), dur=dur, late=late, jit=9, skip=skip, fin=fin, rel=rel, **o)

    KIT = dict(kick=(r'^mid_kick_snon_vl(\d+)_', 2, 4), snr=(r'^mid_snare_center_vl(\d+)\.', 8, 30), rim=(r'^mid_snare_rimshot_vl([4568])\.', 4, 8), stick=(r'^mid_snare_crossstick_vl(\d+)', 1, 9),
               hat=(r'^mid_hh_closed_vl(\d+)_', 1, 4), ohat=(r'^mid_hh_open_vl(\d+)_', 1, 3), crash=(r'^mid_crash_crash_vl(\d+)_', 1, 3), tomH=(r'^mid_htom_center_vl(\d+)\.', 5, 12), tomL=(r'^mid_ltom_center_vl(\d+)\.', 5, 12))
    def drum(self, k, n, v, mics=dict(mid=1., oh=.8, room=.5), late=0, dur=9e9, **o):
        """太鼓。近い・上・部屋の 3 本のマイクの録音を、同じ一打どうしで重ねる"""
        rx, lo, hi = self.KIT[k]; A = [(f, int(re.match(rx, f)[1])) for f in find(rx, re.match) if not (self.skip and re.search(self.skip, f))]
        w = lo + (hi - lo) * min(1, v); d = sorted(abs(q - w) for _, q in A); lim = d[min(2, len(d) - 1)]
        if k == 'hat': mics = dict(mid=1., oh=.15, room=.12) # 上のマイクは、棒の当たる音が鋭すぎるので少しだけ
        f = self.pick(k, [f for f, q in A if abs(q - w) <= max(lim, .5)]); g = v ** 1.2 * .1 / sample(f)['ref']
        j = float(np.clip(self.rng.normal(0, 1.5), -3, 3)); st = {'kick': 'kick', 'snr': 'snare', 'rim': 'snare', 'stick': 'snare', 'tomH': 'tom', 'tomL': 'tom', 'crash': 'cym'}.get(k, 'hat')
        for mic, mg in mics.items():
            q = f.replace('mid_', mic + '_', 1)
            if q in HAVE: self.put('room' if mic == 'room' else st, q, n, g * mg, late=late + j, jit=0, align=False, dur=dur, rel=.04, fin=.008, lp=dict(hat=8000, tom=6000, snare=12000).get(st, 0) if mic != 'room' else 12000, **o)
    def perc(self, pat, stem, n, v, shake=False, late=0, **o):
        f = self.pick(pat, find(pat)); s = sample(f)
        self.put(stem, f, n, v ** 1.2 * .1 / s['ref'], align=False, late=late - (min(s['late'], 2400) * .8 / 48 if shake else 0), fin=.012, lp=7000 if shake else 10000, **o)

# ---- 混ぜる
_ir = {}
def hall(name='HALL_1', length=1.6):
    """本物の演奏会場（ヘルシンキ音楽院のホール）の響きの録音"""
    if name in _ir: return _ir[name]
    s = load(f'{F32}/ir_{name}.wav').astype(np.float64); a = np.abs(s).max(1); on = int(np.argmax(a > a.max() * .05))
    on += int(.006 * SR); x = s[on:on + int(length * SR)].copy() # 風船の音がじかに届く所は外し、部屋の返りだけ使う（二重に聞こえるのを防ぐ）
    n = len(x); f = int(.4 * SR); x[-f:] *= (.5 + .5 * np.cos(np.pi * np.arange(f) / f))[:, None]
    x[:384] *= np.linspace(0, 1, 384)[:, None]; x = x / np.sqrt((x ** 2).sum(0)) # 左右の大きさをそろえる
    _ir[name] = x; return x
def reverb(x, pre=.018):
    h = hall(); y = np.stack([fftconvolve(x[:, c], h[:, c])[:len(x)] for c in (0, 1)], 1)
    y = filt(filt(y, 'high', 300), 'low', 10000, 1); p = int(pre * SR); return np.vstack([np.zeros((p, 2)), y[:-p]])
def kweight(x):
    y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0)
    return lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y, axis=0)
def lufs(x):
    k = kweight(x) ** 2; c = np.vstack([[0, 0], np.cumsum(k, 0)]); i = np.arange(0, len(x) - 19200, 4800)
    if len(i) == 0: return -99
    p = ((c[i + 19200] - c[i]) / 19200).sum(1) + 1e-12; L = -.691 + 10 * np.log10(p); p = p[L > -70]
    if len(p) == 0: return -99
    p = p[-.691 + 10 * np.log10(p) > -.691 + 10 * np.log10(p.mean()) - 10]; return float(-.691 + 10 * np.log10(p.mean()))
def width(x, k):
    m, s = x.mean(1), (x[:, 0] - x[:, 1]) / 2 * k; return np.stack([m + s, m - s], 1)
def glue(x, thr=-20., ratio=2., att=.03, rel=.18):
    """全体を軽くまとめる。左右同じだけ下げる"""
    p = np.sqrt(sosfilt(butter(1, 60, 'low', fs=SR, output='sos'), (filt(x, 'high', 90, 1) ** 2).mean(1)).clip(1e-12)); L = 20 * np.log10(p)
    want = np.maximum(0, L - thr) * (1 - 1 / ratio); H = 48; w = want[::H]; g = np.zeros(len(w)); a, r = np.exp(-H / SR / att), np.exp(-H / SR / rel); z = 0
    for i, v in enumerate(w): z = v + (z - v) * (a if v > z else r); g[i] = z
    g = np.interp(np.arange(len(x)), np.arange(len(w)) * H, g); return x * lin(-g)[:, None], g
def limit(x, ceil=.84, look=240, rel=.08):
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    # 山と山の間の、録音の点に出ない高さも見る（4 倍に細かくして測る）
    from scipy.signal import resample_poly
    up = np.abs(resample_poly(x, 4, 1, axis=0)).max(1)[:len(x) * 4].reshape(-1, 4).max(1); need = np.minimum(1, ceil / np.maximum(up, 1e-9))
    low = minimum_filter1d(need, 2 * look + 1); H = 1; g = np.empty_like(low); z = 1.; k = np.exp(-1 / (rel * SR))
    for i, v in enumerate(low): z = v if v < z else 1 - (1 - z) * k if 1 - (1 - z) * k < v else v; g[i] = z
    g = uniform_filter1d(g, 2 * look + 1); return x * g[:, None], g
