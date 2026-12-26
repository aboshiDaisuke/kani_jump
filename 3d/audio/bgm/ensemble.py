# title・town・festival・snow の 4 曲に共通の、バンドの弾き方。譜面は songs.py（海の曲だけは beach.py が自分で持っている）
import itertools, re
import numpy as np
from band import *

PC = dict(zip('C C# D D# E F F# G G# A A# B'.split(), range(12))); PC.update(Db=1, Eb=3, Gb=6, Ab=8, Bb=10)
QUAL = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'o': (0, 3, 6, 9), 'm6': (0, 3, 7, 9), '6': (0, 4, 7, 9)}
def chord(name):
    """'Am7/G' → (ベースの音名番号, 和音の音名番号)"""
    r, q, b = re.fullmatch(r'([A-G][#b]?)(m7|m6|m|7|6|o|)(?:/([A-G][#b]?))?', name).groups(); t = [(PC[r] + i) % 12 for i in QUAL[q]]
    return (PC[b] if b else PC[r]), t
def pitch(s): m = re.fullmatch(r'([A-G][#b]?)(\d)', s); return PC[m[1]] + 12 * (int(m[2]) + 1)

_shape = {}
def guitar(name):
    """ギターの押さえ方。低い弦から順に、手が届く 4 フレットの中で選ぶ"""
    if ('g', name) in _shape: return _shape['g', name]
    b, t = chord(name); best = None
    for p in range(0, 8):
        s = [40, 45, 50, 55, 59, 64]
        for i in range(3):
            f = next((f for f in ([0] if p else []) + list(range(p, p + 4)) if (s[i] + f) % 12 == b), None)
            if f is None: continue
            v = [s[i] + f]
            for o in s[i + 1:]:
                c = [o + f for f in range(p, p + 4) if (o + f) % 12 in t] + ([o] if p and o % 12 in t else [])
                if c: v.append(min(c, key=lambda m: (m % 12 in [x % 12 for x in v], m)))
            miss = len(set(t) - {m % 12 for m in v}); z = miss * 10 + p + i * .4 + (4 if len(v) < 4 else 0)
            if best is None or z < best[0]: best = (z, v)
    _shape['g', name] = best[1]; return best[1]
UKE = sorted(q['m'] for _, q in KITS['uke']); UFILE = {q['m']: f for f, q in KITS['uke']}
def uke_files(ms):
    """弦ごとに別々の録音を割り当てる組み合わせ（引き伸ばしは半音 2 つまで）"""
    return [c for c in itertools.product(*[[u for u in UKE if abs(u - m) <= 2] for m in ms]) if len(set(c)) == len(c)]
def ukulele(name):
    """ウクレレの押さえ方。同じ録音を 2 本の弦で使わずに済む形だけを選ぶ"""
    if ('u', name) in _shape: return _shape['u', name]
    _, t = chord(name); best = None; op = [67, 60, 64, 69]
    for fs in itertools.product(*[[f for f in range(0, 6) if (o + f) % 12 in t] for o in op]):
        used = [f for f in fs if f]
        if used and max(used) - min(used) > 3: continue
        v = [o + f for o, f in zip(op, fs)]; opt = uke_files(v)
        if not opt: continue
        z = 8 * len(set(t) - {m % 12 for m in v}) + 3 * (4 - len(set(v))) + .25 * sum(fs) + .6 * min(sum(abs(a - b) for a, b in zip(c, v)) for c in opt)
        if best is None or z < best[0]: best = (z, v)
    _shape['u', name] = best[1]; return best[1]

def read(lines, swing_len=.62):
    """旋律を読む。1 行 = 1 小節。'C5' 音、'~' のばす、'.' 休み、' 付き = すぐ下の音をかすめてから"""
    out = []
    for b, line in enumerate(lines):
        w = line.split(); st = 4 / len(w)
        if len(w) not in (8, 16): raise ValueError(f'{b + 1} 小節目が {len(w)} 個: {line}')
        for i, x in enumerate(w):
            if x in '~.': continue
            k = 1
            while i + k < len(w) and w[i + k] == '~': k += 1
            d = k * st; out.append(dict(n=b * 4 + i * st, m=pitch(x.rstrip("'")), d=d, l=.3 if d <= .5 else d * swing_len if d < 2 else d * .8, g=x.endswith("'")))
    ms = [e['m'] for e in out]; lo, hi = min(ms), max(ms); prev = None
    for i, e in enumerate(out): # 強さ: 高い音・小節の頭・長い音・飾りの付いた音を立て、くり返しの 2 つ目は少し引く
        n = e['n']; e['v'] = .62 + .2 * (e['m'] - lo) / (hi - lo) + (.06 if n % 4 == 0 else .03 if n % 1 == 0 else 0) + (.05 if e['g'] else 0) + (.03 if e['d'] >= 1 else 0) - (.05 if prev == e['m'] else 0); prev = e['m']
        e['to'] = out[i + 1]['n'] if i + 1 < len(out) else len(lines) * 4
    return out

DRUM = dict(kick='kick', snr='snr', rim='rim', stick='stick', hat='hat', ohat='ohat', crash='crash', tomH='tomH', tomL='tomL')
PERC = { # 名前: (録音の名前, 混ぜる所, 左右, 鳴らす長さ)
    'tamb': (r'^pc_Tamb1_Hit', 'tamb', -.4, .5), 'don': (r'^tk_BDrumNew', 'don', 0, 9), 'tkH': (r'^tk_TomH', 'taiko', .4, 9), 'tkL': (r'^tk_TomL', 'taiko', -.4, 9),
    'agoH': (r'^pc_Agogo_High_v[12]_', 'kane', .35, 1), 'agoL': (r'^pc_Agogo_Low_v[12]_', 'kane', .35, 1), 'clv': (r'^pc_Claves1_Hit_v[12]_', 'wood', -.45, 1), 'wb': (r'^wb_wood_click_', 'wood', .45, 1),
    'slb': (r'^Sleighbells_Hit|^sleighbell2_hit_2|^slb_sleighbell2_hit', 'bell', .35, .6), 'tri': (r'^tri_|^Triangle1_Hit', 'tri', -.45, 9), 'bgH': (r'^pc_BongoH_Hit1_v[23]_', 'bongo', .35, 1), 'bgL': (r'^pc_BongoL_Hit1_v[23]_', 'bongo', .2, 1)}

class Part:
    """曲のひと区切り。和音（小節は | で区切る）と旋律を持ち、その上で各楽器を弾く"""
    def __init__(self, S, start, chords, mel, seed, leg=.62):
        self.S = S; self.start = start; self.mel = read(mel, leg) if mel else []; self.seed = seed; self.seg = []
        for b, bar in enumerate(x.split() for x in chords.split('|')):
            for i, c in enumerate(bar): self.seg.append((b * 4 + i * 4 / len(bar), 4 / len(bar), c))
        self.bars = b + 1; self.beats = self.bars * 4
        if mel and len(mel) != self.bars: raise ValueError(f'和音 {self.bars} 小節、旋律 {len(mel)} 小節')
    def begin(self, S=None, plus=0):
        if S is not None: self.S = S
        self.S.shift = self.start * 4; self.S.rng = np.random.default_rng(self.seed + plus); self.S.last = {}; self.lastu = None; return self
    def at(self, n): return next((c for a, l, c in reversed(self.seg) if n >= a - 1e-6), self.seg[0][2])
    def ladder(self, n, lo, k): # 和音の音を lo から上へ数えて k 番目
        t = chord(self.at(n))[1]; up = [m for m in range(lo, lo + 40) if m % 12 in t]; return up[k]

    def lead(self, voices, g=1.):
        """主役。voices = [(録音, 混ぜる所, 何半音上, 強さ, 上限の高さ, その他)]。同じ瞬間に重ねて、ひとつの楽器に聞かせる"""
        S, r, drift = self.S, self.S.rng, 0
        for e in self.mel:
            n, m = e['n'], e['m']; drift = .7 * drift + r.normal(0, 1.8); late = drift - 2; l = e['l'] * (1 + r.normal(0, .1)); v = float(np.clip(e['v'] * g * (1 + r.normal(0, .035)), .2, 1))
            for kit, stem, up, q, top, o in voices:
                o = dict(o); ring = o.pop('ring', 0); fold = o.pop('fold', False); x = m + up
                if x > top and fold: x -= 12 # 録音の無い高さは 1 オクターブ下で
                if x > top: continue
                if kit == 'JHPiano': S.note(kit, stem, n, x, l * (1.2 if up < 0 else 1), v * q, rel=.08, layers=[.5, .78], late=late, jit=1.5, **o)
                else: S.note(kit, stem, n, x, l + ring, v * q, late=late, jit=1.5, **o)
                if e['g'] and up >= 0 and kit in ('JHPiano', 'glk', 'tranh', 'xyl'): S.note(kit, stem, n, x - 1, .05, v * q * (.5 if kit != 'glk' else .32), rel=.04, late=late - 52, jit=4, **{k: w for k, w in o.items() if k in ('layers', 'alt', 'pan')})
    def legato(self, v=.8, up=0, kit='vln', stem='str_ld', pan=-.2):
        """弦が旋律を、つなげて歌う"""
        for e in self.mel: self.S.sus(kit, stem, e['n'], e['m'] + up, min(e['to'] - e['n'], 3) * .98, v * (.8 + .3 * (e['v'] - .6)), pan=pan, late=-45, fin=.05, rel=.12)

    def strum(self, kind, rows, g=1., pan=None, late=None, short=0, base=57, stem=None, a=0, z=None):
        """かき鳴らし。行は 16 分 16 個で 1 小節: D/d 下ろす強・弱、U/u 上げる強・弱"""
        S, r = self.S, self.S.rng; z = z or self.bars; hold = 0; ev = []
        pan = {'uke': -.55, 'high': .72, 'low': -.8}[kind] if pan is None else pan; late = {'uke': -3, 'high': 5, 'low': 8}[kind] if late is None else late; stem = stem or {'uke': 'uke', 'high': 'gtrR', 'low': 'gtrL'}[kind]
        for b in range(a, z):
            row = rows[(b - a) % len(rows)]
            for i, c in enumerate(row):
                if c != '.': ev.append((b * 4 + i / 4, c.upper(), dict(D=.84, U=.66, d=.56, u=.5)[c] * (1.04 if i % 8 == 0 else 1)))
        for i, (n, d, v) in enumerate(ev):
            nxt = ev[i + 1][0] if i + 1 < len(ev) else z * 4; c = self.at(n + (.5 if n % 1 == .5 and nxt - n >= .5 else 0)); v = min(1, v * g)
            if kind == 'uke': notes = ukulele(c)
            elif kind == 'low': notes = guitar(c)
            else: t = chord(c)[1]; notes = [m for m in range(base, base + 19) if m % 12 in t][:4]
            idx = list(range(len(notes))); idx = idx if d == 'D' else idx[::-1][:4 if kind == 'low' else 3]
            w = (11 if kind == 'uke' else 9) * (1 + r.normal(0, .15)) * (1.15 - .4 * v); hold = .75 * hold + r.normal(0, 2.4); length = min(nxt - n - .02, 2.); length = min(length, short) if short else length
            if kind == 'uke': # 弦ごとに違う録音。前の一振りともなるべく変える
                opt = uke_files([notes[s] for s in idx]); prev = self.lastu or {}; cost = [sum(abs(x - notes[s]) + 1.6 * (prev.get(s) == x) for x, s in zip(o, idx)) + r.random() * 2.2 for o in opt]; pickd = opt[int(np.argmin(cost))]; self.lastu = {**prev, **dict(zip(idx, pickd))}
            for j, s in enumerate(idx):
                vv = v * (1 - .05 * j) * (1 + r.normal(0, .06)); o = dict(pan=pan, late=late + hold + j * w - w, jit=1.2, rel=.045)
                if kind == 'uke': S.note('uke', stem, n, notes[s], length, vv, alt=2, lp=4500 + 6000 * vv * v, fin=.006, avoid=set(UFILE.values()) - {UFILE[pickd[j]]}, **o)
                else: S.note('gta', stem, n, notes[s], length, vv, alt=1, layers=[.34, .58, .8], fin=.005 if base > 60 else .002, **o)
            if kind == 'high' and r.random() < .25 and d == 'U': S.perc(r'^chk_[12]_', stem, n, v * .3, pan=pan, late=late, jit=3)
    def pluck(self, kind, rows, v=.72, a=0, z=None):
        """つまびき。数字 = 押さえた和音の何本目の弦か。行は 8 個か 16 個で 1 小節"""
        S = self.S; last = None
        for b in range(a, z or self.bars):
            row = rows[(b - a) % len(rows)]; st = 4 / len(row)
            for i, c in enumerate(row):
                if c == '.': continue
                n = b * 4 + i * st; notes = ukulele(self.at(n)) if kind == 'uke' else guitar(self.at(n)); m = notes[int(c) % len(notes)]; vv = v * (1.08 if n % 2 == 0 else .92 if n % 1 else 1) * (1 + S.rng.normal(0, .05))
                if kind == 'uke': f = {last}; S.note('uke', 'uke', n, m, 1.4, vv, alt=2, lp=6500, fin=.006, avoid=f, pan=-.55, late=-2, jit=3, rel=.08); last = S.last['uke', m]
                else: S.note('gta', 'gtrL', n, m, 1.8, vv, alt=1, layers=[.34, .58, .8], pan=-.8, late=5, jit=3, rel=.08)
    def arp(self, kit, stem, rows, lo, v=.5, ln=1., pan=.35, a=0, z=None, top=108, **o):
        """和音の音を lo から数えた番号で散らす"""
        for b in range(a, z or self.bars):
            row = rows[(b - a) % len(rows)]; st = 4 / len(row)
            for i, c in enumerate(row):
                if c == '.': continue
                n = b * 4 + i * st; m = self.ladder(n, lo, int(c, 16))
                if m <= top: self.S.note(kit, stem, n, m, ln, v * (1.08 if n % 2 == 0 else .93 if n % .5 else 1), pan=pan, jit=3, **o)
    def pedal(self, v=.5, lo=50, k=3):
        """下で長く伸びるピアノ"""
        for a, l, c in self.seg:
            t = chord(c)[1]; ms = [m for m in range(lo, lo + 19) if m % 12 in t][:k]
            for s in np.arange(a, a + l, 2):
                for j, m in enumerate(ms): self.S.note('JHPiano', 'pad_p', s, m, min(l, 2) * .98, v - .03 * j, rel=.18, layers=[.62, .9], late=6 + j * 7, jit=3, pan=-.15)
    def pad(self, v=1., a=0, z=None):
        """弦の土台。和音から和音へ、いちばん近い音でつなぐ"""
        prev = None; S = self.S
        for s, l, c in self.seg:
            if not a * 4 <= s < (z or self.bars) * 4: continue
            b, t = chord(c); bass = 36 + (b - 36) % 12; bass += 12 if bass < 38 else 0; cand = [m for m in range(55, 75) if m % 12 in t]; vo = []
            for q in prev or cand[1:4]: vo.append(min((m for m in cand if m not in vo), key=lambda m: abs(m - q)))
            prev = vo; d = l * .98; S.sus('vcl', 'str_lo', s, bass, d, v * .9, pan=.2)
            S.sus('vla', 'str_mid', s, vo[0], d, v, pan=.3); S.sus('vla', 'str_mid', s, vo[1], d, v, pan=.1); S.sus('vln', 'str_mid', s, vo[2], d, v, pan=-.35)
    def counter(self, v=1., lo=67, hi=81, octave=0, step=2):
        """弦の対旋律。旋律と半音でぶつからず、なめらかに動く音を、和音の中から選ぶ"""
        cut = [(s, min(step, l), c) for a, l, c in self.seg for s in np.arange(a, a + l, step)]; cost = {None: (0, [])}
        for s, l, c in cut:
            now = {}; t = chord(c)[1]; near = [e['m'] for e in self.mel if s - .01 <= e['n'] < s + l]
            for m in range(lo, hi + 1):
                if m % 12 not in t: continue
                own = 7 * any(abs(m - q) % 12 in (1, 11) for q in near) + 1.5 * (bool(near) and near[0] % 12 == m % 12) + .12 * abs(m - (lo + hi) / 2)
                q = min(((w + own + (0 if p is None else 1.3 if p == m else abs(p - m) * .35), path + [m]) for p, (w, path) in cost.items()), key=lambda x: x[0]); now[m] = q
            cost = now
        path = min(cost.values(), key=lambda x: x[0])[1]; i = 0
        while i < len(cut): # 同じ音が続くときは、弾き直さずにのばす
            s, l, _ = cut[i]; k = i + 1
            while k < len(cut) and path[k] == path[i] and cut[k][0] - s < 4: l += cut[k][1]; k += 1
            self.S.sus('vln', 'str_hi', s, path[i], l, v, pan=-.3, late=-50, fin=.06)
            if octave and path[i] + 12 <= 91: self.S.sus('vln', 'str_hi', s, path[i] + 12, l, octave, pan=.35, late=-45, fin=.06, skip=.55)
            i = k
    def bass(self, rows, after, v=.85, a=0, z=None):
        """ベース。行は 8 分 8 個で 1 小節: 1 根音 / 5 五度 / 3 三度 / 8 オクターブ上 / a 次の和音へ半音で寄る / ~ のばす / . 休み"""
        z = z or self.bars
        for b in range(a, z):
            row = rows[(b - a) % len(rows)]
            for i, c in enumerate(row):
                if c in '.~': continue
                n = b * 4 + i / 2; low = lambda p: 31 + (p - 31) % 12; bb, t = chord(self.at(n)); root = low(bb); k = 1
                while i + k < 8 and row[i + k] == '~': k += 1
                nx = low(chord(self.at(n + .5) if n + .5 < self.beats else after)[0]); m = root
                if c == '5': f = low(t[2]) if bb == t[0] else low(t[0]); m = f if f != root else root + 12
                if c == '3': m = low(t[1])
                if c == '8': m = root + 12
                if c == 'a': m = nx - 1 if nx >= root else nx + 1; m = root + 7 if m == root else m
                self.S.note('ebs', 'bass', n, m, k * .5 * .9, v * (1 if n % 2 == 0 else .8 if n % 1 else .88), late=3, jit=2.5, rel=.05, pan=0)
    def drums(self, rows, a=0, z=None, g=1.):
        """行は 16 分 16 個で 1 小節。数字 = 強さ"""
        S = self.S
        for k, R in rows.items():
            for b in range(a, z or self.bars):
                row = R[(b - a) % len(R)]
                for i, c in enumerate(row):
                    if c == '.': continue
                    n = b * 4 + i / 4; v = int(c) / 9.5 * g
                    if k == 'shk': S.perc(r'^pc_LShaker_Shake1D' if i % 2 == 0 else r'^pc_LShaker_Shake1U_rr[1367]', 'shk', n, v, shake=True, pan=.4, jit=4)
                    elif k in DRUM: S.drum(k, n, v, late=2 if k in ('snr', 'rim', 'stick') else -1 if 'hat' in k else 0, **(dict(dur=.36) if k == 'ohat' else {}))
                    else: pat, stem, pan, d = PERC[k]; S.perc(pat, stem, n, v, pan=pan, jit=3, **(dict(dur=d) if d < 9 else {}))
    def rise(self, at, g=1.):
        """シンバルのふくらみ。at 拍に、いちばん大きくなる所を合わせる"""
        f = 'swl_susp_hit_softmall_roll2_cresc.wav'; s = sample(f); e = np.sqrt(sosfilt(butter(1, 8, 'low', fs=SR, output='sos'), (s['x'] ** 2).mean(1)).clip(0)); top = int(e.argmax()); W = 1.8
        self.S.put('swell', f, at - W / self.S.B, g * .1 / e.max(), skip=max(.001, (top - W * SR - s['on']) / SR), fin=.5, dur=(W + .05) / self.S.B, rel=.25)
    def run(self, kit, stem, at, notes, step, v, pan=.3, **o):
        """かけ上がり。at 拍に着くように並べる"""
        for i, m in enumerate(notes): self.S.note(kit, stem, at - (len(notes) - i) * step, m, 2.5, v + .02 * i, pan=pan, jit=2, rel=.3, **o)
SHK = ['7485748574857485']
