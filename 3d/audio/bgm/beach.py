# なみうちビーチ 48 小節。128 BPM・ニ長調。ウクレレとギターのかき鳴らしが前に出る編成。
# ユーザーが選んだ「見本1」の 12 小節（前ふり 4 + サビ 8）が土台で、5〜16 小節目にそのまま入る（乱数の種も同じなので、演奏の揺れまで同じ）。
#   1-4 走り出し / 5-8 前ふり / 9-16 サビ / 17-24 間の1: つまびき / 25-32 間の2: ふくらむ / 33-36 前ふり / 37-44 サビ（飾りつき） / 45-48 頭へもどる
from band import *

SWING, BEATS = .53, 192
# 和音: 名前 → (ベースの音, 和音の音の並び, ギターの押さえ方, ウクレレの押さえ方)
CH = {
    'D':   (38, 'D F# A',    [50, 57, 62, 66],         [69, 62, 66, 69]),
    'A/C#':(37, 'A C# E',    [49, 52, 57, 61, 64],     [69, 61, 64, 69]),
    'Bm':  (35, 'B D F#',    [47, 54, 59, 62, 66],     [71, 62, 66, 71]),
    'D/A': (33, 'D F# A',    [45, 50, 57, 62, 66],     [69, 62, 66, 69]),
    'G':   (31, 'G B D',     [43, 50, 55, 59, 67],     [67, 62, 67, 71]),
    'D/F#':(42, 'D F# A',    [42, 50, 57, 62, 66],     [69, 62, 66, 69]),
    'Em':  (40, 'E G B',     [40, 47, 52, 55, 59, 64], [67, 64, 67, 71]),
    'A7':  (33, 'A C# E G',  [45, 52, 55, 61, 64],     [67, 61, 64, 69]),
    'G#o': (32, 'G# B D F',  [44, 53, 59, 62],         [68, 62, 65, 71]),
    'B7':  (35, 'B D# F# A', [47, 51, 57, 59, 66],     [69, 63, 66, 71]),
    'Gm6': (31, 'G Bb D E',  [43, 52, 58, 62],         [67, 62, 67, 70]),
    'A':   (33, 'A C# E',    [45, 52, 57, 61, 64],     [69, 61, 64, 69]),
    'F#m': (30, 'F# A C#',   [42, 49, 54, 57, 61, 66], [69, 61, 66, 69]),
    'E7/G#': (32, 'E G# B D', [44, 52, 56, 62, 64],    [68, 62, 64, 71]),
}
PC = dict(zip('C C# D D# E F F# G G# A Bb B'.split(), range(12)))
tones = lambda c: [PC[x] for x in CH[c][1].split()]
def bars2(text): return [(i * 2, 2, c) for i, c in enumerate(text.split())]  # 2 拍ごと
def bars4(text): return [(i * 4, 4, c) for i, c in enumerate(text.split())]  # 1 小節ごと
class Seg:
    def __init__(self, seg): self.seg = seg; self.end = seg[-1][0] + seg[-1][1]
    def at(self, n): return next((c for a, l, c in reversed(self.seg) if n >= a), self.seg[0][2])

# ---- 旋律 [拍, 音, 長さ, 強さ, 前打音]。「ソ・ラ・ド・ソ」(81 83 86 81) で始まり、サビは「ソ・ラ」を前に出して「ド」で着地する
A = [[0, 81, .3, .66], [.5, 83, .3, .7], [1, 86, .55, .82, 1], [2, 81, .5, .72], [3, 76, .3, .56], [3.5, 73, .3, .54],
     [4, 74, .3, .6], [4.5, 78, .3, .62], [5, 78, .28, .58], [5.5, 83, .7, .8, 1], [6.5, 81, .3, .64], [7, 78, .3, .58], [7.5, 74, .3, .56],
     [8, 79, .3, .66, 1], [8.5, 81, .3, .66], [9, 83, .55, .76], [10, 78, .3, .6], [10.5, 81, .3, .68], [11, 86, .5, .82, 1], [11.5, 81, .3, .66],
     [12, 79, .3, .68], [12.5, 83, .3, .74], [13, 88, .7, .9, 1], [14, 85, .4, .84], [15, 81, .3, .74], [15.5, 83, .3, .8]]
B = [[0, 86, .62, .92, 1], [1, 81, .3, .7], [1.5, 83, .3, .74], [2, 86, .3, .82], [2.5, 81, .3, .68], [3, 78, .3, .64], [3.5, 81, .3, .7],
     [4, 83, .62, .86, 1], [5, 79, .3, .66], [5.5, 83, .3, .72], [6, 86, .3, .82], [6.5, 83, .3, .7], [7, 80, .3, .7], [7.5, 83, .3, .74],
     [8, 81, .3, .74], [8.5, 86, .3, .82], [9, 90, .75, .98, 1], [10, 87, .3, .84, 1], [10.5, 83, .3, .72], [11, 81, .3, .68], [11.5, 78, .3, .64],
     [12, 79, .3, .7], [12.5, 83, .3, .76], [13, 88, .7, .92, 1], [14, 85, .3, .78], [14.5, 81, .3, .68], [15, 81, .3, .72], [15.5, 83, .3, .8],
     [16, 86, .62, .94, 1], [17, 81, .3, .7], [17.5, 83, .3, .74], [18, 86, .3, .84], [18.5, 81, .3, .68], [19, 78, .3, .64], [19.5, 81, .3, .7],
     [20, 83, .62, .88, 1], [21, 79, .3, .66], [21.5, 83, .3, .74], [22, 86, .3, .84], [22.5, 82, .3, .74], [23, 79, .3, .7], [23.5, 82, .3, .76],
     [24, 81, .3, .76], [24.5, 86, .3, .84], [25, 90, .75, 1., 1], [26, 87, .3, .86], [26.5, 90, .3, .88], [27, 87, .3, .8], [27.5, 83, .3, .74],
     [28, 88, .3, .92, 1], [28.5, 83, .3, .76], [29, 85, .3, .8], [29.5, 88, .3, .86], [30, 86, .5, .96, 1], [31, 86, .45, .9]]
CHO = 16
CORE = [list(x) for x in A] + [[x[0] + CHO, *x[1:]] for x in B]
START = [[0, 81, .3, .7, 1], [.5, 83, .3, .72], [1, 86, .55, .84, 1], [2, 81, .4, .72], [2.5, 78, .3, .6], [3, 76, .3, .58], [3.5, 81, .3, .66],
         [4, 83, .55, .8, 1], [5, 78, .3, .6], [5.5, 83, .3, .68], [6, 81, .5, .72], [7, 78, .3, .6], [7.5, 81, .3, .66],
         [8, 79, .3, .66], [8.5, 83, .3, .7], [9, 86, .55, .84, 1], [10, 81, .3, .68], [10.5, 78, .3, .6], [11, 81, .3, .66], [11.5, 78, .3, .6],
         [12, 79, .3, .66], [12.5, 76, .3, .6], [13, 79, .3, .66], [13.5, 83, .7, .8, 1], [14.5, 81, .3, .68], [15, 76, .3, .6], [15.5, 79, .3, .66]]
# 間の1: 問いかけ（1 小節）を、高さを変えてくり返す。20 小節目に鉄琴の答え
PICK = [[0, 83, .5, .78, 1], [1, 79, .3, .62], [1.5, 83, .3, .7], [2.5, 86, .8, .84, 1], [3.5, 83, .3, .68],
        [4, 81, .5, .76], [5, 76, .3, .62], [5.5, 81, .3, .7], [6.5, 85, .8, .84, 1], [7.5, 81, .3, .68],
        [8, 78, .3, .66], [8.5, 81, .3, .7], [9, 85, .55, .82, 1], [10, 81, .3, .68], [10.5, 78, .3, .62], [11, 81, .3, .66],
        [12, 83, .7, .82, 1], [13, 78, .3, .64], [13.5, 78, .3, .62], [14, 83, .5, .76],
        [16, 79, .3, .66], [16.5, 83, .3, .72], [17, 88, .55, .86, 1], [18, 83, .3, .7], [18.5, 79, .3, .64], [19, 83, .3, .7],
        [20, 78, .3, .66], [20.5, 81, .3, .72], [21, 85, .55, .84, 1], [22, 81, .3, .7], [22.5, 78, .3, .64], [23, 81, .3, .7],
        [24, 79, .3, .68], [24.5, 83, .3, .74], [25, 86, .55, .86, 1], [26, 83, .3, .72], [26.5, 86, .3, .78], [27, 88, .3, .82], [27.5, 86, .3, .76],
        [28, 85, .6, .86, 1], [29, 81, .3, .7], [29.5, 85, .3, .76], [30, 88, .5, .86], [31, 81, .3, .7], [31.5, 79, .3, .68]]
SWELL = [[0, 83, .55, .82, 1], [1, 86, .3, .74], [1.5, 83, .3, .7], [2, 78, .55, .7], [3, 83, .3, .72], [3.5, 81, .3, .68],
         [4, 81, .55, .8], [5, 85, .3, .74], [5.5, 81, .3, .7], [6, 78, .55, .7], [7, 81, .3, .72], [7.5, 78, .3, .66],
         [8, 79, .55, .78, 1], [9, 83, .3, .74], [9.5, 79, .3, .7], [10, 86, .55, .84], [11, 83, .3, .74], [11.5, 86, .3, .78],
         [12, 81, .8, .82, 1], [13.5, 78, .3, .68], [14, 81, .5, .76], [15, 78, .3, .68], [15.5, 81, .3, .72],
         [16, 79, .3, .7], [16.5, 83, .3, .76], [17, 88, .6, .88, 1], [18, 83, .5, .74], [19, 79, .3, .7], [19.5, 83, .3, .74],
         [20, 80, .3, .72], [20.5, 83, .3, .78], [21, 88, .6, .9, 1], [22, 86, .3, .8], [22.5, 83, .3, .74], [23, 80, .3, .72], [23.5, 83, .3, .76],
         [24, 81, .3, .76], [24.5, 85, .3, .8], [25, 88, .7, .92, 1], [26, 85, .3, .8], [26.5, 88, .3, .84], [27, 85, .3, .8], [27.5, 88, .3, .84],
         [28, 88, .55, .92, 1], [29, 85, .3, .8], [29.5, 81, .3, .74], [30, 85, .55, .84], [31, 79, .3, .72], [31.5, 76, .3, .68]]
BACK = [[0, 83, .55, .82, 1], [1, 79, .3, .66], [1.5, 83, .3, .72], [2, 81, .5, .74], [3, 78, .3, .64], [3.5, 81, .3, .7],
        [4, 79, .3, .68], [4.5, 83, .3, .74], [5, 88, .55, .86, 1], [6, 85, .3, .76], [6.5, 81, .3, .7], [7, 85, .3, .76],
        [8, 86, .6, .86, 1], [9, 81, .3, .7], [9.5, 78, .3, .66], [10, 83, .5, .78], [11, 78, .3, .66], [11.5, 83, .3, .72],
        [12, 79, .3, .7], [12.5, 83, .3, .76], [13, 88, .6, .88, 1], [14, 85, .4, .8], [14.5, 81, .3, .7], [15, 76, .3, .64], [15.5, 79, .3, .7]]
CORE_SEG = bars2('D A/C# Bm D/A  G D/F# Em A7   D D/F# G G#o  D/A B7 Em A7  D D/F# G Gm6  D/F# B7') + [(44, 1, 'Em'), (45, 1, 'A7'), (46, 2, 'D')]
FORM = { # 名前: (始まりの小節 0 から, 和音, 旋律)
    'start': (0, Seg(bars2('D A/C# Bm D/A G D/F# Em A7')), START), 'core': (4, Seg(CORE_SEG), CORE), 'pick': (16, Seg(bars4('G A F#m Bm Em F#m G A7')), PICK),
    'swell': (24, Seg(bars4('Bm F#m G D/F# Em E7/G# A A7')), SWELL), 'core2': (32, Seg(CORE_SEG), CORE), 'back': (44, Seg(bars2('G D/F# Em A7 D Bm Em A7')), BACK),
}

def melody(S, mel, full=lambda n: n >= CHO - 1, mar=False, glock=1., nail=5000):
    """主役: ピアノ・鉄琴・ピチカート・カリンバを重ねて、ひとつの楽器のように鳴らす"""
    r = S.rng; drift = 0
    for x in mel:
        n, m, l, v = x[:4]; g = len(x) > 4; cho = full(n)
        drift = .7 * drift + r.normal(0, 1.8); late = drift - 2 # 走ったり、ためたりは、音ごとでなく流れで
        l *= 1 + r.normal(0, .1); v = np.clip(v * (1 + r.normal(0, .035)), .2, 1); o = dict(late=late, jit=1.5)
        S.note('JHPiano', 'lead_p', n, m, l, v, rel=.07, layers=[.5, .78], pan=.05, **o)
        if cho: S.note('JHPiano', 'lead_p', n, m - 12, l * 1.2, v * .5, rel=.08, layers=[.5, .78], pan=-.08, **o)
        S.note('glk', 'lead_g', n, m + 12, l + .35, v * (1 if cho else .85) * glock, rel=.25, alt=0, layers=[.3], pan=.12, **o)
        S.note('vpz', 'lead_z', n, min(m, 91), 2, v, layers=[.45], pan=-.1, **o)
        if cho: S.note('vpz', 'lead_z', n, m - 12, 2, v * .8, layers=[.45], pan=.15, **o)
        S.note('kal', 'lead_k', n, min(m, 88), l + .5, v, alt=2, rel=.12, pan=-.12, lp=nail, **o)
        if mar: S.note('mar', 'mar', n, m - 12, 1, v * .75, alt=0, pan=.2, **o)
        if g: # すぐ下の音をかすめる
            S.note('JHPiano', 'lead_p', n, m - 1, .05, v * .5, rel=.03, layers=[.5, .78], late=late - 52, jit=4)
            S.note('glk', 'lead_g', n, m + 11, .05, v * .32, rel=.04, alt=0, layers=[.3], late=late - 52, jit=4)

DN, UP = 'D', 'U'
R1 = [(0, DN, .84), (1, DN, .74), (1.5, UP, .55), (2, DN, .7), (2.5, UP, .6), (3, DN, .78), (3.5, UP, .58)]
R2 = [(0, DN, .8), (.5, UP, .5), (1, DN, .78), (1.5, UP, .6), (2.5, UP, .62), (3, DN, .8), (3.5, UP, .6)]
R3 = [(0, DN, .8), (.75, UP, .42), (1, DN, .85), (1.5, UP, .6), (1.75, DN, .42), (2, DN, .66), (2.5, UP, .62), (3, DN, .86), (3.5, UP, .6), (3.75, DN, .45)]
CHOP = [(.5, UP, .66), (1.5, UP, .72), (2.5, UP, .66), (3.25, DN, .5), (3.5, UP, .74)]                # 裏だけ短く
WIDE = [(0, DN, .88), (1.5, UP, .6), (2, DN, .72), (3, DN, .7), (3.5, UP, .6)]                        # 長めに鳴らす
ROLL = [(k / 2, DN if k % 2 == 0 else UP, .62 + .03 * k) for k in range(8)] + [(3.25, UP, .6), (3.75, UP, .7)]  # だんだん強く
def strum(S, seg, kind, stem, pan, late, pats, a, z, g=1., core=False, short=0, base=57, fresh=True):
    """かき鳴らし。1 本ずつの弦を、下ろすときは低い弦から、上げるときは高い弦から。次に弾くまで鳴らしたまま"""
    ev = [(b * 4 + n, d, v) for b in range(a // 4, z // 4) for n, d, v in pats[b % len(pats)] if a <= b * 4 + n < z and not (core and (14.25 <= b * 4 + n < 16 or (b == 11 and n > 0)))]
    if core and a <= 44 < z: ev += [(45, DN, .85), (46, DN, .95), (47, DN, .9)]
    ev.sort(); r = S.rng; hold = 0
    for i, (n, d, v) in enumerate(ev):
        nxt = ev[i + 1][0] if i + 1 < len(ev) else z
        c = seg.at(n + (.5 if n % 2 == 1.5 else 0)) # 次の和音を、裏で先に弾く
        _, _, gt, uk = CH[c]
        if kind == 'uke': notes = uk
        elif kind == 'low': notes = gt
        else: t = tones(c); notes = [m for m in range(base, base + 19) if m % 12 in t][:4] # 高い所の押さえ方。左のギターとは別の形
        idx = range(len(notes)); idx = list(idx) if d == DN else list(idx)[::-1][:4 if kind == 'low' else 3]
        w = (11 if kind == 'uke' else 9) * (1 + r.normal(0, .15)) * (1.15 - .4 * v); hold = .75 * hold + r.normal(0, 2.4)
        length = min(nxt - n - .02, 2.0); length = .5 if core and n >= 47 else length
        if short: length = min(length, short)
        seen = set() if fresh else None
        for j, s in enumerate(idx):
            vv = v * g * (1 - .05 * j) * (1 + r.normal(0, .06)); o = dict(pan=pan, late=late + hold + j * w - w, jit=1.2, rel=.045)
            if kind == 'uke': S.note('uke', stem, n, notes[s], length, vv, alt=2, lp=4500 + (6000 if fresh else 9000) * vv * v, fin=.004 if fresh else .002, avoid=seen, **o)
            else: S.note('gta', stem, n, notes[s], length, vv, alt=1, layers=[.34, .58, .8], **o)
        if kind == 'high' and r.random() < .3 and d == UP: S.perc(r'^chk_[12]_', stem, n, v * .3, pan=pan, late=late, jit=3)
def pluck(S, seg, stem, pan, late, order, a, z, v=.7, kind='uke'):
    """つまびき。和音の形を 1 本ずつ。前の音の余韻を残す"""
    for i in range((z - a) * 2):
        n = a + i / 2; c = seg.at(n); notes = CH[c][3] if kind == 'uke' else CH[c][2]; m = notes[order[i % len(order)] % len(notes)]
        vv = v * (1.1 if i % 4 == 0 else .92 if i % 2 else 1) * (1 + S.rng.normal(0, .05))
        if kind == 'uke': S.note('uke', stem, n, m, 1.4, vv, alt=2, lp=6500, fin=.004, pan=pan, late=late, jit=3, rel=.08)
        else: S.note('gta', stem, n, m, 1.8, vv, alt=1, layers=[.34, .58, .8], pan=pan, late=late, jit=3, rel=.08)

def pedal(S, seg):
    """下で長く伸びるピアノ"""
    for a, l, c in seg.seg:
        t = tones(c); ms = [m for m in range(50, 69) if m % 12 in t][:3]
        for s in range(a, a + l, 2):
            d = 1.4 if seg.seg is CORE_SEG and a >= 46 else min(l, 2)
            for j, m in enumerate(ms): S.note('JHPiano', 'pad_p', s, m, d * .98, .5 - .03 * j, rel=.18, layers=[.62, .9], late=6 + j * 7, jit=3, pan=-.15)
def pad(S, seg, a, z, v):
    """弦の土台。和音から和音へ、いちばん近い音でつなぐ"""
    prev = None
    for s, l, c in seg.seg:
        if not a <= s < z: continue
        t = tones(c); bass = CH[c][0]; bass += 12 if bass < 36 else 0; cand = [m for m in range(55, 74) if m % 12 in t]
        if prev is None: vo = cand[1:4]
        else:
            vo = []
            for q in prev: vo.append(min((m for m in cand if m not in vo), key=lambda m: abs(m - q)))
        prev = vo; d = l * (.5 if seg.seg is CORE_SEG and s >= 46 else .98)
        S.sus('vcl', 'str_lo', s, bass, d, v * .9, pan=.2)
        S.sus('vla', 'str_mid', s, vo[0], d, v, pan=.3); S.sus('vla', 'str_mid', s, vo[1], d, v, pan=.1); S.sus('vln', 'str_mid', s, vo[2], d, v, pan=-.35)
def sing(S, notes, at, v=1.):
    """弦の対旋律 (拍, 長さ, 高さ)"""
    for a, l, m in notes:
        S.sus('vln', 'str_hi', at + a, m, l * 1.0, v, pan=-.3, late=-50, fin=.06)
COUNTER = [(0, 2, 66), (2, 2, 69), (4, 2, 71), (6, 2, 74), (8, 2, 74), (10, 1, 75), (11, 1, 78), (12, 2, 76), (14, 2, 73), (16, 2, 74), (18, 2, 78), (20, 2, 79), (22, 1, 79), (23, 1, 82), (24, 2, 81), (26, 2, 75), (28, 1, 76), (29, 1, 73), (30, .6, 74), (31, .6, 74)]
def reply(S, seg, v=.5, skip=()):
    """合いの手のマリンバ"""
    for a0, l0, c in seg.seg:
        if a0 in skip: continue
        for a in range(a0, a0 + l0, 2):
            t = tones(c); up = [m for m in range(62, 82) if m % 12 in t]
            for k, q in ([(.5, 1), (1.5, 2)] if a % 4 == 0 else [(.5, 2), (1, 1), (1.5, 3)]): S.note('mar', 'mar', a + k, up[q], .8, v if not callable(v) else v(a), alt=0, pan=.45)
def bass(S, seg, full, after, core=False):
    """ベース。根音を長めに弾き、次の和音へ半音で寄っていく"""
    bs = [(a, l, CH[c][0]) for a, l, c in seg.seg]
    for i, (a, l, m) in enumerate(bs):
        nx = bs[i + 1][2] if i + 1 < len(bs) else after; m = m + 12 if m < 31 else m; nx = nx + 12 if nx < 31 else nx; o = dict(late=3, jit=2.5, rel=.05, pan=0)
        if core and a == 14: S.note('ebs', 'bass', a, m, .6, .85, **o); continue
        if core and a >= 46: S.note('ebs', 'bass', 46, 38, .7, .95, **o); S.note('ebs', 'bass', 47, 26, .9, .95, **o); break
        if l < 2: S.note('ebs', 'bass', a, m, .85, .9, **o); continue
        ap = nx - 1 if nx > m else nx + 1
        if abs(nx - m) <= 1: ap = m + 7 if m < 38 else m - 5
        if l == 4: # 1 小節に 1 つの和音: 根音・五度・根音・次へ
            t = tones(seg.at(a)); fifth = m + ((t[2] - m) % 12)
            S.note('ebs', 'bass', a, m, 1.3, .85, **o); S.note('ebs', 'bass', a + 1.5, fifth, .46, .66, **o); S.note('ebs', 'bass', a + 2, m, 1.05 if full(a) else .9, .8, **o)
            if full(a): S.note('ebs', 'bass', a + 3, fifth, .4, .62, **o)
            S.note('ebs', 'bass', a + 3.5, ap, .46, .7, **o); continue
        S.note('ebs', 'bass', a, m, 1.05 if full(a) else 1.3, .85, **o)
        if full(a): S.note('ebs', 'bass', a + 1, m + 12 if m < 36 else m, .4, .6, **o)
        S.note('ebs', 'bass', a + 1.5, ap, .46, .68, **o)

def core_drums(S):
    D = S.drum
    for b in range(12):
        n = b * 4; cho = b >= 4; g = 1. if cho else .82
        if b == 3: # ため: 半分で止めて、サビの前をあける
            D('kick', n, .8); D('snr', n + 1, .7); D('kick', n + 2, .9); D('snr', n + 2, .75); D('crash', n + 2, .3, dur=.5)
            for k, v in ((3, .55), (3.25, .45), (3.5, .7), (3.75, .85)): D('snr' if k < 3.5 else 'tomH', n + k, v)
            continue
        if b == 11:
            for k in (0, 1, 2, 3): D('kick', n + k, .85)
            for k, v in ((1, .8), (1.5, .5), (1.75, .6), (2, .85), (3, .9)): D('snr', n + k, v)
            D('crash', n + 2, .55); D('crash', n + 3, .6); continue
        for k, v in ([(0, .95), (1.5, .6), (2, .85), (3.5, .55)] if cho else [(0, .85), (2, .75), (2.5, .5)]): D('kick', n + k, v * g)
        for k in (1, 3):
            D('snr', n + k, .85 if cho else .62, late=2)
            if cho: D('rim', n + k, .5, late=2)
        if cho and b % 2: D('snr', n + 3.75, .3)
        if b == 7:
            for k, v in ((2.5, .5), (3, .75), (3.25, .5), (3.5, .7), (3.75, .75)): D('snr' if k < 3.4 else 'tomL', n + k, v)
        for k in range(8):
            if cho and k % 2: D('ohat', n + k / 2, .5, late=-1, dur=.38)
            else: D('hat', n + k / 2, (.75 if k % 2 == 0 else .5) * g, late=-1)
    D('crash', CHO, .9); D('crash', CHO + 16, .75); D('crash', 0, .4)
def shaker(S, a, z, loud=lambda n: False, stop=lambda n: False, tamb=True):
    for q in range(a * 4, z * 4):
        n = q / 4
        if stop(n): continue
        S.perc(r'^pc_LShaker_Shake1D' if q % 2 == 0 else r'^pc_LShaker_Shake1U_rr[1367]', 'shk', n, [.7, .4, .85, .45][q % 4] * (1 if loud(n) else .8), shake=True, pan=.4, jit=4)
        if tamb and loud(n) and q % 4 == 0 and n % 2 == 1: S.perc(r'^pc_Tamb1_Hit', 'tamb', n, .8, pan=-.4, jit=3, late=3, dur=.6)
def swell(S, at, g=1.):
    """シンバルのふくらみ。いちばん大きくなる所を at 拍に合わせる"""
    f = 'swl_susp_hit_softmall_roll2_cresc.wav'; s = sample(f); e = np.sqrt(sosfilt(butter(1, 8, 'low', fs=SR, output='sos'), (s['x'] ** 2).mean(1)).clip(0)); top = int(e.argmax()); W = 1.8
    S.put('swell', f, at - W / S.B, g * .1 / e.max(), skip=max(.001, (top - W * SR - s['on']) / SR), fin=.5, dur=(W + .05) / S.B, rel=.25)
def groove(S, bars, kick, snr, g=.85, kind='snr', ohat=False, fills={}):
    D = S.drum
    for b in range(bars):
        n = b * 4; cut = min((k for k, _, _ in fills.get(b, [])), default=9)
        for k, v in kick[b % len(kick)]: D('kick', n + k, v)
        for k in (1, 3):
            if k < cut: D(kind, n + k, snr, late=2)
        for k in range(8):
            if k / 2 >= cut + .5: continue
            if ohat and k % 2: D('ohat', n + k / 2, .42, late=-1, dur=.34)
            else: D('hat', n + k / 2, (.75 if k % 2 == 0 else .5) * g, late=-1)
        for k, d, v in fills.get(b, []): D(d, n + k, v)

def core(S, deco=False):
    """見本1 の 12 小節。順番を変えると乱数がずれて別の演奏になるので、ここは触らない"""
    seg = Seg(CORE_SEG); cho = lambda n: n >= CHO
    melody(S, CORE, nail=3800 if deco else 5000)
    strum(S, seg, 'uke', 'uke', -.55, -3, [R1, R2], 0, CHO, core=True, fresh=deco); strum(S, seg, 'uke', 'uke', -.55, -3, [R3, R2], CHO, 48, 1.08, core=True, fresh=deco)
    strum(S, seg, 'high', 'gtrR', .72, 5, [R2, R1], 0, CHO, .85, core=True); strum(S, seg, 'high', 'gtrR', .72, 5, [R1, R3], CHO, 48, core=True)
    strum(S, seg, 'low', 'gtrL', -.8, 8, [R1, R1], CHO, 48, .95, core=True)
    for a, l, c in CORE_SEG:
        t = tones(c); ms = [m for m in range(50, 69) if m % 12 in t][:3]
        for j, m in enumerate(ms): S.note('JHPiano', 'pad_p', a, m, (1.4 if a >= 46 else l) * .98, .5 - .03 * j, rel=.18, layers=[.62, .9], late=6 + j * 7, jit=3, pan=-.15)
    pad(S, seg, 8, CHO, .6); pad(S, seg, CHO, 48, 1.); sing(S, COUNTER, CHO)
    reply(S, seg, lambda a: .6 if a >= CHO else .5, skip=(14, 44, 45, 46))
    bass(S, seg, cho, 38, core=True); core_drums(S); shaker(S, 0, 48, cho, lambda n: 14 <= n < 16 or n >= 46); swell(S, CHO)
    if deco: # 2 回目のサビの飾り: かけ上がるハープ、1 オクターブ上の弦、すきまの鉄琴
        for i, m in enumerate([57, 61, 64, 67, 69, 73, 76, 79, 81, 85, 88, 91]): S.note('harp', 'harp', 14.5 + i * .125, m, 3, .45 + .03 * i, layers=[.55], rel=.3, pan=.3)
        for a, l, m in COUNTER:
            if m < 76: S.sus('vln', 'str_hi', CHO + a, m + 12, l, .5, pan=.35, late=-45, fin=.06, skip=.55)
        for a, l, c in CORE_SEG:
            if a >= CHO and a % 4 == 2 and a < 44:
                t = tones(c); up = [m for m in range(88, 106) if m % 12 in t][:3]
                for k, m in zip((1.25, 1.5, 1.75), up): S.note('glk', 'spark', a + k, m, .8, .5, rel=.25, alt=0, layers=[.3], pan=.45)
        for n in np.arange(CHO, 44, .5):
            if n % 2 != 1: S.perc(r'^pc_Tamb1_Hit', 'tamb', n, .42, pan=-.4, jit=3, late=3, dur=.4)

def main_part(S, only=None):
    """本体。S には 192 拍ぶんの場所がある"""
    def sect(k, seed):
        S.shift = FORM[k][0] * 4; S.rng = np.random.default_rng(seed); S.last = {}; return FORM[k][1], FORM[k][2]
    seg, mel = sect('core', 12); core(S)
    if only == 'core': return
    sect('core2', 32); core(S, deco=True)
    # 1-4 走り出し
    seg, mel = sect('start', 25); melody(S, mel, full=lambda n: False, glock=1.12, nail=3800)
    strum(S, seg, 'uke', 'uke', -.55, -3, [R1, R2], 0, 16); strum(S, seg, 'high', 'gtrR', .72, 5, [R2, R1], 0, 16, .88)
    pedal(S, seg); reply(S, seg, .44); bass(S, seg, lambda a: False, 38); shaker(S, 0, 16, lambda n: True)
    groove(S, 4, [[(0, .88), (2, .76), (2.5, .5)]], .64, fills={3: [(3, 'snr', .6), (3.5, 'snr', .5), (3.75, 'snr', .6)]}); S.drum('crash', 0, .62)
    # 17-24 間の1: ウクレレはつまびき、ギターは裏で短く。スネアはふちを軽く。主役にマリンバ
    seg, mel = sect('pick', 22); melody(S, mel, full=lambda n: False, mar=True, glock=.7, nail=3800)
    pluck(S, seg, 'uke', -.55, -2, [1, 2, 0, 2, 3, 2, 0, 2], 0, 32, .74); strum(S, seg, 'high', 'gtrR', .72, 5, [CHOP], 0, 32, 1., short=.32)
    pluck(S, seg, 'gtrL', -.8, 5, [0, 2, 3, 1, 4, 3, 2, 3], 0, 32, .72, 'gta')
    pedal(S, seg); pad(S, seg, 0, 32, .75); bass(S, seg, lambda a: a >= 16, 35); shaker(S, 0, 32)
    sing(S, [(0, 4, 71), (4, 4, 73), (8, 4, 69), (12, 4, 74), (16, 4, 71), (20, 4, 73), (24, 4, 74), (28, 2, 73), (30, 2, 76)], 0, .75)
    for k, m, v in ((15, 90, .6), (15.5, 86, .5), (3, 98, .35), (7, 97, .35), (19.5, 95, .4), (23.5, 93, .4)): S.note('glk', 'spark', k, m, 1.2, v, rel=.25, alt=0, layers=[.3], pan=.4)
    groove(S, 8, [[(0, .88), (1.5, .5), (2, .8)], [(0, .88), (2, .8), (3.5, .5)]], .62, kind='stick', fills={3: [(3.5, 'tomH', .45), (3.75, 'tomL', .5)], 7: [(3, 'snr', .62), (3.25, 'snr', .45), (3.5, 'tomH', .65), (3.75, 'tomL', .7)]}); S.drum('crash', 0, .5)
    # 25-32 間の2: 弦が主役と一緒に歌い、かき鳴らしは長く、だんだんふくらむ
    seg, mel = sect('swell', 23); melody(S, mel, full=lambda n: n >= 16, nail=3800)
    strum(S, seg, 'uke', 'uke', -.55, -3, [R1, WIDE, R2, WIDE, R2, R2, R3, ROLL], 0, 32, 1.); strum(S, seg, 'high', 'gtrR', .72, 5, [WIDE, R1, WIDE, R1, R1, R1, R1, ROLL], 0, 32, .95); strum(S, seg, 'low', 'gtrL', -.8, 8, [WIDE, WIDE, WIDE, WIDE, R1, R1, R1, R1], 0, 32, .9)
    pedal(S, seg); pad(S, seg, 0, 32, .95); reply(S, seg, .5)
    sing(S, [(0, 2, 74), (2, 2, 78), (4, 2, 73), (6, 2, 78), (8, 2, 74), (10, 2, 79), (12, 4, 78), (16, 2, 76), (18, 2, 79), (20, 2, 76), (22, 2, 80), (24, 2, 81), (26, 2, 76), (28, 2, 79), (30, 2, 73)], 0, .95)
    bass(S, seg, lambda a: a >= 8, 38); shaker(S, 0, 32, lambda n: n >= 16); swell(S, 16, .7); swell(S, 32, .9)
    groove(S, 8, [[(0, .9), (2, .8), (2.5, .5)], [(0, .9), (1.5, .55), (2, .82)]], .74, fills={3: [(3, 'snr', .7), (3.5, 'tomH', .65), (3.75, 'tomL', .7)], 6: [(3.5, 'snr', .5), (3.75, 'snr', .55)], 7: [(k / 4, 'snr' if k < 12 else 'tomH' if k < 14 else 'tomL', .42 + .028 * k) for k in range(4, 16)]}, ohat=True); S.drum('crash', 0, .6); S.drum('crash', 16, .6)
    # 45-48 頭へもどる
    seg, mel = sect('back', 24); melody(S, mel, full=lambda n: n < 0, nail=3800)
    strum(S, seg, 'uke', 'uke', -.55, -3, [R2, R1, R2, R3], 0, 16); strum(S, seg, 'high', 'gtrR', .72, 5, [R1, R2, R1, R1], 0, 16, .92); strum(S, seg, 'low', 'gtrL', -.8, 8, [WIDE, WIDE], 0, 12, .85)
    pedal(S, seg); pad(S, seg, 0, 16, .7); reply(S, seg, .55); bass(S, seg, lambda a: a < 8, 38); shaker(S, 0, 16)
    sing(S, [(0, 2, 74), (2, 2, 69), (4, 2, 71), (6, 2, 73), (8, 2, 74), (10, 2, 71), (12, 2, 71), (14, 2, 73)], 0, .75)
    groove(S, 4, [[(0, .9), (2, .8), (2.5, .5)], [(0, .9), (1.5, .55), (2, .8)]], .7, fills={3: [(2.5, 'snr', .5), (3, 'snr', .7), (3.25, 'snr', .5), (3.5, 'tomH', .7), (3.75, 'tomL', .75)]}); S.drum('crash', 0, .55)
    S.shift = 0

def hot_part(S):
    """にじスター・高速のときに重なる層: 高いかき鳴らし・鉄琴の飾り・タンバリン・シェイカー"""
    for i, (k, (b0, seg, mel)) in enumerate(FORM.items()):
        S.shift = b0 * 4; S.rng = np.random.default_rng(80 + i); S.last = {}; z = seg.end; core_ = k.startswith('core'); quiet = lambda n: core_ and (14.25 <= n < 16 or n >= 46)
        big = (lambda n: n >= CHO) if core_ else (lambda n: k == 'swell')
        strum(S, seg, 'high', 'h_gtr', .5, 3, [R3, R3, R2, R3], 0, z, 1., core=core_, base=66) # 高い所の形
        for x in mel: # 旋律の 1 オクターブ下をピチカートとピアノで足し、休みのすきまに鉄琴をころがす
            S.note('JHPiano', 'h_pno', x[0], x[1] - 12, x[2] + .1, x[3] * .8, rel=.07, layers=[.5, .78], late=-1, jit=2, pan=-.25); S.note('vpz', 'h_piz', x[0], x[1] - 12, 2, x[3] * .85, layers=[.45], jit=3, pan=-.3)
        on = {x[0] for x in mel}
        for q in range(z * 4):
            n = q / 4
            if quiet(n): continue
            if n % 1 in (.25, .75): # 旋律の音と音のあいだだけ
                t = tones(seg.at(n)); up = [m for m in range(86, 104) if m % 12 in t]; m = up[[0, 1, 2, 3, 2, 1, 3, 2][(q // 2) % 8] % len(up)]
                if big(n) or q % 16 >= 8: S.note('glk', 'h_glk', n, m, .7, .55 if big(n) else .45, rel=.2, alt=0, layers=[.3], jit=4, pan=.35)
            S.perc(r'^pc_LShaker_Shake1D' if q % 2 == 0 else r'^pc_LShaker_Shake1U_rr[1367]', 'h_shk', n, [.75, .5, .9, .55][q % 4], shake=True, pan=.5, jit=4)
            if q % 2 == 0: S.perc(r'^pc_Tamb1_Hit', 'h_tmb', n, .9 if n % 2 == 1 else .62 if n % 1 else .5, pan=-.45, jit=3, late=2, dur=.45)
            if n % 1 == 0: S.drum('kick', n, .7)
        S.drum('crash', CHO if core_ else 0, .6)
    S.shift = 0
