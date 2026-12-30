# 旅の 5 つの世界 (gotanda・kyoto・paris・newyork・cyber) の譜面と編曲。どれも 48 小節、みくちゃんの節（ソ・ラ・ド・ソ）で始まる
# 形も弾き方の道具も songs.py・ensemble.py と同じ。和音の 'Gm7/Eb' は「左手が E♭、右手が Gm7」= E♭ のおしゃれな和音（長 7 度と 9 度）の書き方
from songs import *

def register(kit, rows):
    """meta.json に無い楽器を足す。rows = [(録音, 高さ, 強さの段, 何セント高いか)]"""
    KITS[kit] = [(f, dict(k=kit, m=m, v=v, ct=ct)) for f, m, v, ct in rows if f in HAVE]
    META.update(dict(KITS[kit]))
# ウッドベース (Sneakybass)。同じ高さが 4 本ずつ。ずれは live-bgm スキルの道具で測った値
_NAMES = 'c db d eb e f gb g ab a bb b'.split()
_TUNE = json.load(open(os.path.join(HERE, 'meta-upright.json')))
register('upr', [(f'{k}.wav', _NAMES.index(k.split('_')[1][:-1]) + 12 * int(k.split('_')[1][-1]), 1, ct) for k, ct in _TUNE.items()])

class TripPart(Part):
    def begin(self, S=None, plus=0):
        p = super().begin(S, plus); self.S.skip = r'hh_closed_vl2_rr4|crossstick_vl10\.'; return p # 当たる音が針のように鋭い録音は使わない
    def upright(self, rows, after, v=.85, a=0, z=None):
        """ウッドベース。行は 8 分 8 個で 1 小節。記号は bass と同じ"""
        low = lambda p: 28 + (p - 28) % 12
        for b in range(a, z or self.bars):
            row = rows[(b - a) % len(rows)]
            for i, c in enumerate(row):
                if c in '.~': continue
                n = b * 4 + i / 2; bb, t = chord(self.at(n)); root = low(bb); k = 1
                while i + k < 8 and row[i + k] == '~': k += 1
                nx = low(chord(self.at(n + k / 2) if n + k / 2 < self.beats else after)[0]); m = root
                if c == '5': m = low(bb + 7) if (bb + 7) % 12 in t else low(t[1]); m += 12 if m < root else 0
                if c == '3': m = low(t[1] if bb == t[0] else t[0]); m += 12 if m < root else 0
                if c == '8': m = root + 12
                if c == 'a': m = nx - 1 if nx >= root else nx + 1; m = nx + 7 if m == root else m
                self.S.note('upr', 'upr', n, m, k * .5 * .94, v * (1 if n % 2 == 0 else .72 if n % 1 else .9), late=4, jit=3, rel=.06, pan=0)
    def comp(self, rows, v=.7, lo=56, k=4, a=0, z=None):
        """ピアノの合いの手。行は 8 分 8 個で 1 小節: x 短く切る / o のばす。裏のおわりの音は、つぎの和音を先取りする"""
        for b in range(a, z or self.bars):
            row = rows[(b - a) % len(rows)]
            for i, c in enumerate(row):
                if c == '.': continue
                n = b * 4 + i / 2; t = chord(self.at(min(n + (.5 if i % 2 else 0), self.beats - .1)))[1]; ms = [m for m in range(lo, lo + 19) if m % 12 in t][:k]
                for j, m in enumerate(ms): self.S.note('JHPiano', 'pad_p', n, m, .28 if c == 'x' else 1.1, v * (.9 + .05 * j) * (1 if i % 2 else .92), rel=.06, layers=[.62, .9], late=4 + j * 2, jit=2, pan=-.2)

class Trip(Song):
    def parts(self, S): return [TripPart(S, a, c, m, self.seed + i, self.leg) for i, (a, c, m) in enumerate(self.form)]

J1 = ('tranh', 'lead_t', 0, 1, 86, dict(fold=True, alt=1, layers=[.4], pan=.12, rel=.2, ring=1.4)); J8 = ('tranh', 'lead_t', -12, .6, 88, dict(alt=1, layers=[.4], pan=-.15, rel=.15, ring=.8))
G1 = ('gta', 'lead_t', 0, 1, 90, dict(alt=1, layers=[.34, .58, .8], pan=.2, rel=.06, ring=.1, fin=.006, lp=7000)) # つま先の当たる音が鋭いので、出だしを丸める
XY = ('xyl', 'lead_x', 0, 1, 108, dict(alt=0, layers=[.4], pan=.15, ring=.6)); MR = ('mar', 'mar', -12, .8, 96, dict(alt=0, pan=.1, ring=.6))

# ---------------------------------------------------------------------------
# もみじの きょうと: 金色の午後、石だたみを はずんで歩く。変ロ長調。箏に近いダン・チャインとピアノが歌い、合間に箏が さらさらと答える
# おまつりと違い、大太鼓も鉦も 3・3・2 のかき鳴らしも使わない。ウクレレは つまびき、打楽器は木と鈴だけで軽く
# ---------------------------------------------------------------------------
class Kyoto(Trip):
    bpm, swing, seed, leg, ref = 118, .54, 500, .72, (16, 24)
    gain = [(0, -.4), (8, -.3), (16, 0), (24, -.5), (32, 0), (40, -.4)]
    mix = dict(lead_p=-20.5, lead_t=-19, lead_z=-25.5, lead_g=-31, uke=-20.5, gtrR=-24, gtrL=-24.5, harp=-29, tranh=-25, str_pz=-27, str_ld=-28.5, snare=-24, kick=-23.5, hat=-30.5, wood=-31)
    big = [0, 0, 1, 0, 1, 0]; how = ['a', 'a2', 'b', 'm', 'b2', 't']
    A = ["F5 ~ G5 Bb5' ~ F5 . .", "D5 F5 G5' . F5 . . .", "G5 ~ Bb5 C6' ~ G5 . .", "F5 G5 C6' . A5 . . .", "F5 ~ G5 Bb5' ~ D6 . .", "C6 Bb5 G5' . Bb5 . G5 .", "G5 ~ Eb5 G5 F5 ~ A5 C6", "Bb5' ~ ~ . F5 . Bb5 ."]
    A2 = ["F5 ~ G5 Bb5' ~ F5 . D5", "F5 G5 Bb5' . G5 . F5 .", "G5 ~ Bb5 C6' ~ D6 . Bb5", "C6 A5 C6' . F5 . A5 .", "D6 ~ C6 Bb5' ~ F5 . .", "G5 Bb5 D6' . Bb5 . G5 .", "C6 ~ Bb5 G5 Eb5 ~ G5 Bb5", "C6' ~ A5 C6 Eb6 ~ C6 A5"]
    B = ["D6' ~ ~ C6 Bb5 ~ F5 .", "C6' ~ ~ Bb5 A5 ~ F5 .", "Bb5' ~ ~ G5 Bb5 ~ D6 .", "F6' ~ ~ D6 A5 ~ . .", "G5 Bb5 Eb6' ~ D6 ~ Bb5 G5", "F5 Bb5 D6' ~ C6 ~ Bb5 F5", "G5 Bb5 C6 Eb6 D6' ~ C6 A5", "Bb5 ~ F5 G5 Bb5' . . ."]
    M = ["G5 . D6 . Bb5' ~ G5 .", "F5 . D6 . A5' ~ F5 .", "Eb5 . C6 . Bb5' ~ G5 .", "F5 ~ D5 F5 Bb5 ~ . .", "G5 . Eb6 . C6' ~ G5 .", "D6 . Bb5 . G5' ~ Bb5 .", "E5 G5 Bb5 C6 E6' ~ C6 Bb5", "A5 ~ C6 ~ Eb6' ~ C6 A5"]
    T = ["F5 ~ G5 Bb5' ~ F5 . .", "G5 ~ Bb5 D6' ~ Bb5 . .", "G5 ~ Bb5 Eb6' ~ D6 C6 Bb5", "C6' ~ A5 . F5 . . .", "F5 ~ Bb5 D6' ~ F6 . D6", "D6 Bb5 G5' . Bb5 . D6 .", "Eb6 ~ D6 C6' ~ Bb5 G5 Bb5", "A5' . C6 . F5 . . ."]
    CB = 'Bb | F/A | Gm7 | Dm/F | Eb | Bb/D | Cm7 F7 | Bb'
    form = [(0, 'Bb | Gm7 | Eb | F | Bb/D | Gm | Eb F | Bb', A), (8, 'Bb | Gm7 | Eb | F | Bb/D | Gm | Cm7 | F7', A2), (16, CB, B), (24, 'Gm | Dm | Eb | Bb/D | Cm7 | Gm/Bb | C7 | F7', M), (32, CB, B), (40, 'Bb | Gm7 | Eb | F | Bb/D | Gm | Cm7 | F7', T)]
    SARA = [65, 67, 70, 72, 74, 77, 79, 82] # 区切りの前の、箏の「さらさら」（ファ・ソ・シ♭・ド・レ）
    def base(s, p, after, rows): p.pedal(.52); p.bass(rows, after); p.drums(dict(shk=['5253525352535253']), g=.9)
    def sara(s, p, v=.5): p.run('tranh', 'tranh', 32, s.SARA, .125, v, layers=[.4], pan=-.35)
    def a(s, p):
        p.lead([J1, P1, Z1, glk(.6)]); s.base(p, 'Bb', ['1~~~5~~.', '1~~~5~1a']); p.pluck('uke', ['1.2.3.2.', '1.2.3.12'], .82); p.pluck('gtr', ['0.2.3.2.', '0.2.4.3.'], .74); p.pad(.65, 2)
        p.arp('tranh', 'tranh', ['................', '..........0123..'], 60, .55, .9, -.35, layers=[.4], top=87); p.arp('vpz', 'str_pz', ['..1...1.', '..2...1.'], 60, .6, .6, .35, layers=[.45])
        p.drums(dict(kick=['7.......6.......'], wb=['....6.......6.4.', '....6.....4.6...'], hat=['5.3.5.3.5.3.5.3.'], tri=['7...............', '................'])); p.S.drum('crash', 0, .35); p.strum('high', ['D.......D.u.....'], .85, a=4)
    def a2(s, p):
        p.lead([J1, P1, Z1, glk(.75), J8]); s.base(p, 'Bb', ['1~~15~~.', '1~~15~1a']); p.pluck('uke', ['10213231', '10312132'], .82); p.strum('high', ['D.....u.D...D.u.', 'D.....u.D.u.....'], .88); p.pluck('gtr', ['0.2.3.2.', '0.2.4.3.'], .74); p.pad(.8); p.counter(.7)
        p.arp('tranh', 'tranh', ['................', '..........2101..'], 60, .55, .9, -.35, layers=[.4], top=87); p.arp('vpz', 'str_pz', ['..1...1.', '..2...1.'], 60, .6, .6, .35, layers=[.45])
        p.drums(dict(kick=['7.......7.....4.'], stick=['....5.......5...'], wb=['......4.......4.', '......4...4...4.'], hat=['6.4.5.4.6.4.5.4.']), z=7); p.drums(dict(kick=['7.......7.......'], snr=['....5.....4.5.66'], tomH=['............5...']), a=7); p.S.drum('crash', 0, .4); p.rise(32, .8); s.sara(p)
    def b(s, p, deco=False):
        p.lead([J1, J8, P1, P8, Z1, Z8, glk(.9)]); p.legato(.75); s.base(p, 'Bb' if deco else 'Gm', ['1~~15~~a', '1~~18~5a']); p.strum('uke', ['D...D.u.D.u.D.u.', 'D...D.u...u.D.u.'], 1.04); p.strum('high', ['D.u...u.D.u.D...', 'D.u...u.D...D.u.'], .95); p.strum('low', ['D.......D...D...'], .88); p.pad(1.); p.counter(1., octave=.45 if deco else 0)
        p.arp('harp', 'harp', ['0.2.1.3.2.4.3.2.', '0.1.2.3.4.3.2.1.'], 58, .52, 1.4, -.3, layers=[.55], rel=.25); p.arp('vpz', 'str_pz', ['..1...1.', '..2...1.'], 60, .6, .6, .35, layers=[.45])
        p.drums(dict(kick=['8.....5.8.......', '8.....5.8.....5.'], snr=['....7.......7...', '....7.......7..3'], hat=['7.4.6.4.7.4.6.4.'], tamb=['....6.......6...'], wb=['..5...5...5...5.'], tri=['8...............', '................']), z=7)
        p.drums(dict(kick=['8.....5.7...7...'], snr=['....7...5...6.66'], hat=['7.4.6.4.........'], tomL=['.............5..'], tamb=['....6.......6...']), a=7); p.S.drum('crash', 0, .7); p.S.drum('crash', 16, .45)
        if deco: p.arp('tranh', 'tranh', ['........0123....', '............4321'], 62, .58, .8, -.4, layers=[.4], top=87); p.arp('glk', 'spark', ['................', '..........0.1.2.'], 86, .5, .8, .45, alt=0, layers=[.3], rel=.25)
    def b2(s, p): s.b(p, True)
    def m(s, p):
        p.lead([J1, P1, Z8, glk(.55, .9)]); p.legato(.55); s.base(p, 'Bb', ['1~~~5~~~', '1~~~5~~a']); p.pluck('uke', ['.2.3.2.3', '.3.2.1.2'], .82); p.pluck('gtr', ['02132423', '02314232'], .76); p.pad(.95); p.counter(.8, step=4); p.strum('high', ['D.......D.......'], .85)
        p.arp('tranh', 'tranh', ['..0...1.....2101', '..0...1.....1234'], 62, .55, .9, -.35, layers=[.4], top=87); p.arp('harp', 'harp', ['0.1.2.3.4.3.2.1.'], 58, .48, 1.6, .3, layers=[.55], rel=.3)
        p.drums(dict(kick=['7.........5.....'], stick=['....5.......5...'], hat=['5.3.5.3.5.3.5.3.'], wb=['..........5.5...', '......5.....5...'], tri=['7...............', '........5.......']), z=7); p.drums(dict(kick=['7...7...7...7...'], snr=['4.4.4.4.5.5.5566']), a=7); p.S.drum('crash', 0, .35); p.rise(32, .9); s.sara(p)
    def t(s, p):
        p.lead([J1, P1, Z1, glk(.7)]); s.base(p, 'Bb', ['1~~15~~.', '1~~15~1a']); p.strum('uke', ['D...D.u...u.D...', 'D...D.u.D.u.....']); p.strum('high', ['D.....u.D...D.u.'], .88); p.pluck('gtr', ['0.2.3.2.', '0.2.4.3.'], .74); p.pad(.8); p.counter(.75); p.arp('vpz', 'str_pz', ['..1...1.', '..2...1.'], 60, .6, .6, .35, layers=[.45])
        p.arp('tranh', 'tranh', ['............0121', '..........0123..'], 60, .55, .9, -.35, layers=[.4], top=87); p.drums(dict(kick=['7.......7.....4.'], snr=['....5.......5...'], hat=['6.4.5.4.6.4.5.4.'], wb=['......5.......5.', '......5...5...5.']), z=7); p.drums(dict(kick=['7.......6.......'], stick=['....5.......5...'], wb=['......5...5...5.'], hat=['6.4.5.4.6.4.....']), a=7); p.S.drum('crash', 0, .45)
    def hot_part(s, p, big):
        s.hot_common(p, big, ['D.u.D.u.D.u.D.u.', 'D.u.D.u...u.D.uu'], tamb='4...8.5.4...8.5.', kick='8.....5.8.......'); p.arp('tranh', 'h_trn', ['0123210123432101'] if big else ['................', '........01232101'], 62, .58, .7, .35, layers=[.4], top=87); p.arp('glk', 'h_glk', ['............0123'], 86, .5, .6, .4, alt=0, layers=[.3], rel=.2)

# ---------------------------------------------------------------------------
# ゆうぐれの パリ: 石畳のカフェ通り。ヘ長調、三連ふうにはねる。ギターが 2・4 拍を短く切るマヌーシュふうの刻み（ズン・チャッ）、
# 旋律はギターの単音とピアノとピチカート。サビは長 7 度の和音で夕焼け色に
# ---------------------------------------------------------------------------
class Paris(Trip):
    bpm, swing, seed, leg, ref = 124, .63, 600, .58, (16, 24)
    gain = [(0, -.4), (8, -.3), (16, 0), (24, -.5), (32, 0), (40, -.4)]
    mix = dict(lead_p=-20, lead_t=-20.5, lead_z=-23.5, lead_g=-31.5, gtrL=-19.5, gtrR=-22.5, uke=-24, str_ld=-27.5, snare=-26, kick=-25, hat=-30.5, harp=-31, pad_p=-28, upr=-22)
    big = [0, 0, 1, 0, 1, 0]; how = ['a', 'a2', 'b', 'm', 'b2', 't']
    A = ["C5 D5 F5' . C5 . A5 .", "G#5 A5 C6' . A5 . F#5 .", "G5 ~ Bb5 . D6' . Bb5 .", "C6 Bb5 G5 E5 C5' . . .", "C5 D5 F5' . A5 . C6 .", "D6 ~ C6 . A5' . F#5 .", "G5 A5 Bb5 D6 C6' . E5 G5", "F5' . A5 . F5 . . ."]
    A2 = ["C5 D5 F5' . C5 . A5 .", "G#5 A5 C6' . Eb6 . C6 .", "D6 ~ Bb5 . G5' . Bb5 .", "C6 D6 E6' . C6 . Bb5 .", "A5 C6 F6' . E6 D6 C6 A5", "C6 ~ A5 . F#5' . A5 .", "Bb5 D6 G5 Bb5 E6' . C6 G5", "F5 . A5 . C6' . Eb6 ."]
    B = ["D6' ~ ~ C6 A5 . F5 .", "E5 G5 C#6' . E6 . C#6 .", "D6' ~ ~ A5 F5 . A5 .", "C6 Bb5 G5 Eb5 F5' . A5 .", "D6' ~ ~ F6 D6 . C6 .", "Bb5 C6 E6' . G5 . Bb5 .", "A5 C6 F6' . D6 C6 A5 F#5", "G5 . Bb5 . E5 . G5 ."]
    B2 = B[:6] + ["Bb5 D6 F6' D6 C6 . G5 .", "F5' ~ . A5 F5 . . ."]
    M = ["A5 . A5 . D6' . A5 .", "G5 . G5 . C#6' . G5 .", "F5 . F5 . D6' . A5 .", "F5 . B5 . D6' . B5 .", "F5 G5 Bb5 Db6 F6' . Db6 .", "C6' ~ A5 . F5 . A5 .", "B5 D6 F6' . D6 B5 G5 .", "E5 G5 Bb5 C6 E6' . C6 Bb5"]
    T = ["C5 D5 F5' . C5 . A5 .", "F#5 A5 C6' . Eb6 . C6 .", "Bb5 ~ D6 . G5' . Bb5 .", "E5 G5 Bb5' . C6 . . .", "A5 C6 F6' . C6 . A5 .", "B5 . D6 . F6' . D6 .", "D6 Bb5 G5' . F5 G5 Bb5 D6", "C6' . G5 . E5 . . ."]
    CB = 'Dm/Bb | A7 | Dm7 | Cm7 F7 | Dm/Bb | C7 | '
    form = [(0, 'F6 | F#o | Gm7 | C7 | F6/A | D7 | Gm7 C7 | F6', A), (8, 'F6 | F#o | Gm7 | C7 | F6/A | D7 | Gm7 C7 | F F7', A2), (16, CB + 'F6 D7 | Gm7 C7', B), (24, 'Dm | A7/C# | Dm/C | G7/B | Bbm6 | F/A | G7 | C7', M), (32, CB + 'Gm7 C7 | F6', B2), (40, 'F6 | F#o | Gm7 | C7 | F6/A | G#o | Gm7 | C7', T)]
    def pompe(s, p, g=1., a=0, z=None):
        """ズン・チャッ: 1・3 拍は低めにやわらかく、2・4 拍は鋭く短く。4 拍目の前に小さな返し"""
        p.strum('low', ['d...D...d...D...', 'd...D...d..uD...'], g, short=.34, a=a, z=z); p.strum('high', ['....D.......D...', '....D.......D.u.'], .92 * g, short=.28, a=a, z=z)
    def base(s, p, after, rows): p.pedal(.46); p.upright(rows, after)
    def a(s, p):
        p.lead([G1, P1, Z1, glk(.55)]); s.base(p, 'F', ['1~~.5~~.', '1~~.5~a~']); s.pompe(p); p.pad(.6, 4); p.arp('vpz', 'str_pz', ['........', '......12'], 65, .65, .4, -.3, layers=[.45])
        p.drums(dict(kick=['6.......6.......'], stick=['....4.......4...'], hat=['4...6...4...6.3.']), z=7); p.drums(dict(kick=['6.......6.......'], stick=['....5.......5...'], hat=['4...6...4.4.6.4.']), a=7); p.S.drum('crash', 0, .35)
    def a2(s, p):
        p.lead([G1, P1, Z1, Z8, glk(.7)]); s.base(p, 'Bb', ['1~~.5~~.', '1~3~5~a~']); s.pompe(p, 1.03); p.strum('uke', ['......u.......u.'], .9, short=.3); p.pad(.75); p.counter(.7); p.arp('mar', 'mar', ['..1...2.', '..2...1.'], 60, .5, .5, .45, alt=0)
        p.drums(dict(kick=['7.......7.......'], stick=['....6.......6...'], hat=['5...7...5...7.4.']), z=7); p.drums(dict(kick=['7.......7.......'], snr=['....4...4.4.5.5.'], hat=['5...7...5.......']), a=7); p.S.drum('crash', 0, .4); p.rise(32, .8); p.run('harp', 'harp', 32, [65, 69, 72, 75, 77, 81, 84, 87], .125, .42, layers=[.55])
    def b(s, p, deco=False):
        p.lead([G1, P1, P8, Z1, Z8, glk(.95)]); p.legato(.85); s.base(p, 'F' if deco else 'Dm', ['1~3~5~a~', '1~5~8~a~']); s.pompe(p, 1.08); p.strum('uke', ['..u...u...u...u.', '..u...u...u.D.u.'], .95, short=.35); p.pad(1.); p.counter(.95, octave=.45 if deco else 0); p.arp('mar', 'mar', ['..1...2.', '..2.1.3.'], 60, .55, .5, .45, alt=0)
        p.drums(dict(kick=['8.......8.......', '8.......8.....5.'], snr=['....6.......6...'], hat=['6...7...6...7...'], ohat=['..4...4...4...4.'], tamb=['....6.......6...']), z=7)
        p.drums(dict(kick=['8.......7.......'], snr=['....6...5...6.6.'], hat=['6...7...........'], tomL=['..............5.'], tamb=['....6.......6...']), a=7); p.S.drum('crash', 0, .65); p.S.drum('crash', 16, .45)
        if deco: p.arp('vpz', 'str_pz', ['0...0...0...0...', '1...1...1...1...'], 67, .55, .4, -.35, layers=[.45]); p.arp('glk', 'spark', ['............0.1.', '........2.1.0...'], 86, .5, .8, .45, alt=0, layers=[.3], rel=.25)
    def b2(s, p): s.b(p, True)
    def m(s, p):
        p.lead([Z1, P1, MR, glk(.55, .8), G1]); s.base(p, 'Dm', ['1~~~5~~.', '1~~~5~a~']); s.pompe(p, .95); p.pad(.95); p.counter(.85, step=4); p.arp('harp', 'harp', ['0.1.2.3.4.3.2.1.'], 57, .5, 1.3, .3, layers=[.55], rel=.25); p.arp('vpz', 'str_pz', ['..1...1.', '..2...2.'], 64, .6, .4, -.3, layers=[.45])
        p.drums(dict(kick=['7.......6.......'], stick=['....5.......5...'], hat=['4...6...4...6.3.'], tri=['7...............', '................']), z=7); p.drums(dict(kick=['7...7...7...7...'], snr=['4...4...5.5.6.6.']), a=7); p.S.drum('crash', 0, .35); p.rise(32, .9)
    def t(s, p):
        p.lead([G1, P1, Z1, glk(.65)]); s.base(p, 'F', ['1~~.5~~.', '1~3~5~a~']); s.pompe(p, 1.02); p.strum('uke', ['......u.......u.'], .9, short=.3); p.pad(.8); p.counter(.75); p.arp('mar', 'mar', ['..1...2.', '..2...1.'], 60, .5, .5, .45, alt=0)
        p.drums(dict(kick=['7.......7.......'], snr=['....5.......5...'], hat=['5...7...5...7.4.']), z=7); p.drums(dict(kick=['7.......6.......'], stick=['....6.......6...'], hat=['5...7...5.5.7.4.']), a=7); p.S.drum('crash', 0, .45)
    def hot_part(s, p, big):
        s.hot_common(p, big, ['D.u.D.u.D.u.D.u.'], tamb='4...8.5.4...8.5.', kick='8.......8.......'); p.arp('vpz', 'h_piz', ['0.1.2.1.0.1.2.1.'], 72, .55, .4, .3, layers=[.45], top=91); p.arp('glk', 'h_glk', ['..0...1...2...1.'] if big else ['................', '........0.1.2.1.'], 86, .5, .6, .4, alt=0, layers=[.3], rel=.2)

# ---------------------------------------------------------------------------
# よるの ニューヨーク: 青いネオンの大通り。変ホ長調、かるくはねる ジャズポップ。ピアノの旋律は半拍前に飛び出し、9 度の和音で合いの手、
# ウッドベースは 4 拍を歩く。金管も大きなスウィングも使わない
# ---------------------------------------------------------------------------
class NewYork(Trip):
    bpm, swing, seed, leg, ref = 132, .57, 700, .55, (16, 24)
    gain = [(0, -.4), (8, -.3), (16, 0), (24, -.5), (32, 0), (40, -.4)]
    mix = dict(lead_p=-18.5, lead_g=-29.5, lead_z=-26, upr=-22, pad_p=-21.5, uke=-26, gtrR=-24, gtrL=-27, snare=-22, kick=-23, hat=-28, str_ld=-30)
    big = [0, 0, 1, 0, 1, 0]; how = ['a', 'a2', 'b', 'm', 'b2', 't']
    A = ["Bb4 C5 Eb5' Bb4 ~ . G5 .", ". F5 G5 . Eb5' ~ C5 .", "Ab5 . G5 F5 ~ . C5 Eb5", "D5 . F5 Ab5' ~ . . .", "Bb4 C5 Eb5' Bb4 ~ . Bb5 .", ". Ab5 Bb5 . G5' ~ E5 .", "F5 Ab5 C6' . Bb5 . D5 F5", "Eb5' . G5 Eb5 ~ . . ."]
    A2 = ["Bb4 C5 Eb5' Bb4 ~ . G5 Bb5", ". C6 Bb5 . G5' ~ Eb5 .", "Ab5 . C6 Ab5 ~ . F5 Ab5", "Bb5 . Ab5 D6' ~ . Bb5 .", "G5 Bb5 Eb6' Bb5 ~ . G5 .", ". E5 G5 . Db6' ~ Bb5 .", "C6 . Ab5 C6 D6' . Bb5 Ab5", "G5 . Eb5 G5 Bb5 . Db6 ."]
    B = ["Eb6' ~ . C6 G5 . Bb5 .", "Eb6' ~ . B5 Ab5 . Eb5 .", "D6' ~ . Bb5 F5 . G5 .", "E5 G5 Bb5 Db6' ~ . Bb5 .", "C6 . Ab5 C6' ~ . Eb6 .", "F6' . Eb6 C6 ~ D6 . Bb5", "G5 Bb5 D6' . E5 G5 Bb5 Db6", "C6 . Ab5 . F5 . D5 ."]
    B2 = B[:6] + ["C6 . Ab5 C6' . Bb5 F5 D5", "Eb5 . G5 Bb5 Eb6' . . ."]
    M = ["C5 Eb5 F5 . Ab5' . F5 .", "D5 F5 G5 . Bb5' . G5 .", "Eb5 G5 Ab5 . C6' . G5 .", "F5 Ab5 Bb5 . D6' . Bb5 .", "C6 . C6 Ab5 ~ . F5 .", "D6 . D6 Bb5 ~ . G5 E5", "A5 C6 Eb6' . C6 A5 F5 .", "Eb6 . C6 . D6' . Bb5 Ab5"]
    T = ["Bb4 C5 Eb5' Bb4 ~ . G5 .", ". Bb5 G5 . Eb5' ~ . .", "Ab5 . G5 F5 ~ . C5 F5", "Ab5 . F5 D5 ~ . . .", "Bb5 . G5 Eb6' ~ . D6 .", "B5 . Ab5 F5 ~ . Eb5 .", "F5 Ab5 C6' . Eb6 C6 Ab5 .", "D6' . Bb5 . Ab5 . F5 ."]
    CB = 'Cm7/Ab | Abm6/Db | Gm7 | C#o/C | Fm7 | Fm7/Bb Bb7 | '
    form = [(0, 'Gm7/Eb | Cm7 | Fm7 | Bb7 | Eb/G | C#o/C | Fm7 Bb7 | Eb6', A), (8, 'Gm7/Eb | Cm7 | Fm7 | Bb7 | Eb/G | C#o/C | Fm7 Bb7 | Eb Eb7', A2), (16, CB + 'Gm7/Eb C#o/C | Fm7 Bb7', B), (24, 'Fm7 | Gm7 | Cm7/Ab | Bb7 | Fm7 | Gm7 C7 | F7 | Fm7/Bb Bb7', M), (32, CB + 'Fm7 Bb7 | Eb6', B2), (40, 'Gm7/Eb | Cm7 | Fm7 | Bb7 | Gm7/Eb | Abm6 | Fm7 | Bb7', T)]
    RIDE = '6...7.5.6...7.5.'
    def base(s, p, after, rows): p.upright(rows, after, .88)
    def a(s, p):
        p.lead([P1, Z1, glk(.6)]); s.base(p, 'Eb', ['1~3~5~a~', '1~5~8~a~']); p.comp(['...x..x.', '.x..x...'], .7); p.strum('high', ['....D.......D...'], .85, short=.25); p.pad(.55, 4)
        p.drums(dict(kick=['6.......6.....4.'], stick=['....4.......4...'], hat=[s.RIDE]), z=7); p.drums(dict(kick=['6.......6.......'], stick=['....4...........'], snr=['..........4.5.5.'], hat=['6...7.5.6.......']), a=7); p.S.drum('crash', 0, .4)
    def a2(s, p):
        p.lead([P1, Z1, Z8, glk(.75)]); s.base(p, 'Ab', ['1~3~5~a~', '1~5~8~a~']); p.comp(['...x..x.', '.x..x..x'], .66); p.strum('high', ['....D.......D.u.'], .88, short=.25); p.strum('low', ['d...D...d...D...'], .7, short=.4); p.pad(.75); p.counter(.7)
        p.drums(dict(kick=['7.......7.....5.', '7.....4.7.......'], snr=['....6.......6...', '....6..3....6...'], hat=[s.RIDE], tamb=['....4.......4...']), z=7); p.drums(dict(kick=['7.......7.......'], snr=['....6...5.5.6.66'], hat=['6...7...........'], tomH=['.............5..']), a=7); p.S.drum('crash', 0, .45); p.rise(32, .85)
    def b(s, p, deco=False):
        p.lead([P1, P8, Z1, Z8, glk(1.), ('mar', 'mar', -12, .8, 96, dict(alt=0, pan=.1, ring=.4))]); p.legato(.7); s.base(p, 'Eb' if deco else 'F', ['1~3~5~a~', '1~5~8~a~']); p.comp(['o..x..x.', '.x..x..x'], .72); p.strum('uke', ['..u.D.u...u.D.u.'], .95, short=.4); p.strum('high', ['..u.D.....u.D...', '..u.D.u...u.D...'], .95, short=.32); p.strum('low', ['D...D...D...D...'], .85, short=.5); p.pad(1.); p.counter(1., octave=.45 if deco else 0)
        p.drums(dict(kick=['8.....5.8.......', '8.......8.....6.'], snr=['....7.......7...', '....7..3....7..3'], hat=['7...7.5.7...7.5.'], ohat=['......4.......4.'], tamb=['....6.......6...']), z=7)
        p.drums(dict(kick=['8.....5.7...7...'], snr=['....7...6...6.66'], hat=['7...7.5.........'], tomL=['.............6..'], tamb=['....6.......6...']), a=7); p.S.drum('crash', 0, .75); p.S.drum('crash', 16, .5)
        if deco: p.arp('glk', 'spark', ['............0.1.', '......2.1.0.....'], 86, .5, .7, .45, alt=0, layers=[.3], rel=.25); p.arp('vpz', 'str_pz', ['..0...0.....0...', '......1...1...1.'], 67, .6, .4, -.3, layers=[.45])
    def b2(s, p): s.b(p, True)
    def m(s, p):
        p.lead([P1, P8, Z8, glk(.55)]); s.base(p, 'Eb', ['1~~11~a~', '1~~15~a~']); p.comp(['.x.x..x.', '...x..xx'], .74); p.strum('high', ['......D.......D.'], .92, short=.25); p.arp('vpz', 'str_pz', ['....1.0.....1.0.'], 62, .65, .4, .3, layers=[.45]); p.pad(.85); p.counter(.8, step=4)
        p.drums(dict(kick=['7.....6.7.......', '7.....6.7.....5.'], stick=['....5.......5...'], hat=['6.4.6.4.6.4.6.4.'], bgH=['..4..4....4..4..'], bgL=['......5.......5.']), z=7); p.drums(dict(kick=['7...7...7...7...'], snr=['4...5...5.5.6.66'], tomL=['............5.5.']), a=7); p.S.drum('crash', 0, .4); p.rise(32, .9)
    def t(s, p):
        p.lead([P1, Z1, glk(.7)]); s.base(p, 'Eb', ['1~3~5~a~', '1~5~8~a~']); p.comp(['...x..x.', '.x..x...'], .66); p.strum('uke', ['....D.......D.u.'], .9, short=.35); p.strum('high', ['..u.D.....u.D...'], .9, short=.28); p.strum('low', ['d...D...d...D...'], .72, short=.4); p.pad(.8); p.counter(.75)
        p.drums(dict(kick=['7.......7.....5.'], snr=['....6.......6...'], hat=[s.RIDE], tamb=['....4.......4...']), z=7); p.drums(dict(kick=['7.......6.......'], stick=['....5.....4.5...'], hat=['6...7.5.6...7...']), a=7); p.S.drum('crash', 0, .5)
    def hot_part(s, p, big):
        s.hot_common(p, big, ['..u.D.u...u.D.u.', 'D.u.D.u...u.D.uu'], tamb='4...8.5.4...8.5.', kick='8.....5.8.......'); p.arp('glk', 'h_glk', ['..0...1...2...1.'] if big else ['................', '........0.1.2.1.'], 86, .5, .6, .4, alt=0, layers=[.3], rel=.2); p.arp('xyl', 'h_xyl', ['0.1.2.1.0.1.2.1.'] if big else ['....0.1.....1.0.'], 79, .5, .4, .35, alt=0, layers=[.4])

# ---------------------------------------------------------------------------
# サイバー くうかん: 光の粒が流れるコンピューターの中。ホ長調。電子音は使わず、木琴・マリンバ・ピチカート・鉄琴が 16 分を分け合って、光が走るように重なる
# 旋律は 3・3・2 の長い音で、粒の上をまっすぐ飛ぶ
# ---------------------------------------------------------------------------
class Cyber(Trip):
    bpm, swing, seed, leg, ref = 140, .5, 800, .75, (16, 24)
    gain = [(0, -.4), (8, -.3), (16, 0), (24, -.5), (32, 0), (40, -.4)]
    mix = dict(lead_p=-19.5, lead_x=-23, lead_g=-25.5, lead_z=-25.5, mar=-24.5, str_pz=-25, spark=-31, uke=-23.5, gtrR=-24.5, str_ld=-28, harp=-29, tamb=-32)
    big = [0, 0, 1, 0, 1, 0]; how = ['a', 'a2', 'b', 'm', 'b2', 't']
    A = ["B4 C#5 E5' ~ ~ B4 . G#5", "F#5 ~ ~ D#5 . B4 . .", "B4 C#5 E5' ~ ~ G#5 . B5", "A5 ~ ~ E5 . C#5 . .", "B4 C#5 E5' ~ ~ B5 . G#5", "F#5 ~ ~ B5 . D#6 . .", "C#6 ~ ~ A5 ~ ~ E5 ~", "F#5 ~ ~ . B5' . F#5 ."]
    A2 = ["B4 C#5 E5' ~ ~ B4 . G#5", "F#5 ~ ~ B5 . F#5 . D#5", "B4 C#5 E5' ~ ~ G#5 . C#6", "C#6 ~ ~ A5 . E5 . .", "E5 G#5 B5' ~ ~ E6 . B5", "D#6 ~ ~ B5 . F#5 . B5", "C#6 ~ ~ E6 ~ ~ C#6 ~", "D#6' ~ ~ B5 ~ ~ F#5 B5"]
    B = ["E6' ~ ~ C#6 ~ ~ A5 B5", "B5' ~ ~ G#5 ~ ~ E5 G#5", "F#5 B5 D#6' ~ F#6 ~ D#6 B5", "C#6 ~ ~ G#5 E5 . . .", "E6' ~ ~ C#6 ~ ~ E6 F#6", "G#6' ~ ~ E6 ~ ~ B5 .", "A5 C#6 F#6' E6 D#6 ~ B5 .", "E6' ~ B5 C#6 E6 . . ."]
    M = ["G#5 ~ E5 ~ C#6' ~ G#5 ~", "F#5 ~ D#5 ~ B5' ~ F#5 ~", "E5 ~ C#5 ~ A5' ~ E5 ~", "G#5 ~ B5 ~ E6' ~ . .", "C#6 ~ A5 ~ F#5' ~ A5 ~", "D#6 ~ C6 ~ G#5' ~ C6 ~", "C#6 C#6 . E6 E6 . C#6 .", "D#6 D#6 . F#6 F#6 . D#6 B5"]
    T = ["B4 C#5 E5' ~ ~ B4 . G#5", "F#5 ~ ~ B5 . F#5 . .", "E5 G#5 C#6' ~ ~ G#5 . E5", "A5 ~ ~ C#6 . A5 . .", "A5 ~ ~ C#6 ~ ~ E6 ~", "D#6 ~ ~ B5 ~ ~ G#5 ~", "C#6 ~ B5 A5 ~ . E5 A5", "B5' ~ ~ F#5 . . D#5 ."]
    CB = 'A | E/G# | B | C#m | A | E/G# | F#m7 B7 | E'
    form = [(0, 'E | B/D# | C#m | A | E | B | A | B', A), (8, 'E | B/D# | C#m | A | E | B | A | B', A2), (16, CB, B), (24, 'C#m | B | A | E | F#m | G#7 | A | B', M), (32, CB, B), (40, 'E | B/D# | C#m | A | F#m7 | G#m | A | B', T)]
    def light(s, p, v=1., full=False):
        """光の粒: 左のマリンバ・右のピチカート・真ん中の木琴が、16 分をすき間なく受けわたす"""
        p.arp('mar', 'mar', ['0..2..1.0..2..3.', '0..2..1.3..2..1.'], 59, .58 * v, .6, -.5, alt=0); p.arp('vpz', 'str_pz', ['.1..0..2.1..0..2', '.1..0..2.0..1..2'], 64, .6 * v, .4, .55, layers=[.45])
        p.arp('xyl', 'lead_x', ['..1..2....1..2..', '..1..2....3..2..'] if not full else ['0.1.2.3.2.1.2.1.', '3.2.1.0.1.2.3.2.'], 76, .32 * v, .4, .1, alt=0, layers=[.4])
    def base(s, p, after, rows): p.pedal(.5); p.bass(rows, after, .84); p.drums(dict(shk=SHK), g=.9)
    def a(s, p):
        p.lead([P1, glk(.85, .6), Z1]); s.light(p, 1.05); s.base(p, 'E', ['1.111.11', '1.111.1a']); p.strum('high', ['D.....D.....D...'], .85, short=.7); p.pad(.65, 2)
        p.drums(dict(kick=['7...6...7...6...'], stick=['....3.......3...'], hat=['..5...5...5...5.']), z=7); p.drums(dict(kick=['7...6...7.......'], stick=['....3...........'], snr=['........4.4.5555'], hat=['..5...5.........']), a=7); p.S.drum('crash', 0, .4)
    def a2(s, p):
        p.lead([P1, XY, glk(.9, .6), Z1]); s.light(p, 1.); s.base(p, 'A', ['1.111.11', '1.118.1a']); p.strum('high', ['D.....D.....D.u.'], .9, short=.7); p.strum('uke', ['..u...u...u...u.'], .92, short=.4); p.pad(.8); p.counter(.7)
        p.drums(dict(kick=['8...6...8...6...'], snr=['....6.......6...'], hat=['5.6.5.6.5.6.5.6.'], tamb=['....4.......4...']), z=7); p.drums(dict(kick=['8...7...8...7...'], snr=['....6...5.5.6666'], hat=['5.6.5.6.........']), a=7); p.S.drum('crash', 0, .45); p.rise(32, .9); p.run('harp', 'harp', 32, [66, 71, 75, 78, 83, 87, 90, 95], .125, .42, layers=[.55])
    def b(s, p, deco=False):
        p.lead([P1, P8, XY, glk(1., .6), Z1, Z8]); p.legato(.8, up=-12, kit='vla', pan=.15); s.light(p, 1.08, True); s.base(p, 'E' if deco else 'C#m', ['1.118.11', '1.118.1a']); p.strum('uke', ['D.u.D.uuD.u.D.uu', 'D.uuD.u.D.uuD.u.'], 1.02); p.strum('high', ['D..u..D...u.D.u.']); p.strum('low', ['D.....D.D...D...'], .9); p.pad(1.); p.counter(1., octave=.45 if deco else 0)
        p.arp('harp', 'harp', ['0123432101234321', '0213243502132435'], 64, .48, 1., -.3, layers=[.55], rel=.2)
        p.drums(dict(kick=['9...7...9...7...', '9...7...9...7.6.'], snr=['....7.......7...', '....7.......7..4'], hat=['6...6...6...6...'], ohat=['..5...5...5...5.'], tamb=['....7.......7...']), z=7)
        p.drums(dict(kick=['9...7...8...8...'], snr=['....7...6...6.66'], ohat=['..5...5.........'], tomL=['.............6..'], tamb=['....7.......7...']), a=7); p.S.drum('crash', 0, .8); p.S.drum('crash', 16, .5)
        if deco: p.arp('glk', 'spark', ['0...1...2...3...', '3...2...1...0...'], 88, .5, .8, .45, alt=0, layers=[.3], rel=.25)
    def b2(s, p): s.b(p, True)
    def m(s, p):
        p.lead([P1, glk(.9, 1.), MR, Z1]); p.legato(.6); s.base(p, 'E', ['1~~~1~~~', '1~~~1~~a']); p.pad(.95); p.counter(.8, step=4); p.strum('high', ['D.......D.......'], .88); p.arp('harp', 'harp', ['0123432101234321'], 64, .55, 1.3, -.3, layers=[.55], rel=.25); p.arp('vpz', 'str_pz', ['..1...2...1...2.'], 64, .62, .4, .55, layers=[.45]); p.arp('xyl', 'lead_x', ['.......2.......1', '...1.......2....'], 76, .32, .4, .1, alt=0, layers=[.4]); p.pluck('uke', ['.2.3.2.3', '.3.2.1.2'], .8)
        p.drums(dict(kick=['8.........6.....'], stick=['........5.......'], hat=['5.4.5.4.5.4.5.4.']), z=6); p.drums(dict(kick=['8...7...8...7...'], snr=['....5.......5...', '4.4.4.4.55556666'], hat=['5.4.5.4.5.4.5.4.', '................']), a=6); p.S.drum('crash', 0, .4); p.rise(32); p.run('harp', 'harp', 32, [66, 71, 75, 78, 83, 87, 90, 95], .125, .42, layers=[.55])
    def t(s, p):
        p.lead([P1, XY, glk(.85, .6), Z1]); s.light(p, 1.); s.base(p, 'E', ['1.111.11', '1.111.1a']); p.strum('high', ['D.....D.....D.u.'], .9, short=.7); p.strum('uke', ['..u...u...u...u.'], .92, short=.4); p.pad(.8); p.counter(.75)
        p.drums(dict(kick=['8...6...8...6...'], snr=['....6.......6...'], hat=['5.6.5.6.5.6.5.6.'], tamb=['....4.......4...']), z=7); p.drums(dict(kick=['8...6...7...6...'], stick=['....3.......3...'], hat=['5.5.5.5.5.5.5.5.']), a=7); p.S.drum('crash', 0, .5)
    def hot_part(s, p, big):
        s.hot_common(p, big, ['D.u.D.uuD.u.D.uu'], tamb='4.6.8.6.4.6.8.6.', kick='8...8...8...8...'); p.arp('glk', 'h_glk', ['.0.1.2.3.2.1.3.2'] if big else ['................', '.0.1.2.3.2.1.0.1'], 88, .5, .6, .35, alt=0, layers=[.3], rel=.2); p.arp('xyl', 'h_xyl', ['0121012321012123'] if big else ['0.1.2.1.0.1.2.1.'], 80, .5, .3, -.35, alt=0, layers=[.4])

# ---------------------------------------------------------------------------
# とうきょう ごたんだ: 朝の駅前、旅のはじまり。変イ長調、はねない。カリンバとピチカートが やわらかく歌い、ギターとウクレレの つまびきが流れる
# 線路の「かたん・ことん」をウッドブロックで。まち (138・木琴・裏拍のかき鳴らし・はねる) と はっきり分ける
# ---------------------------------------------------------------------------
class Gotanda(Trip):
    bpm, swing, seed, leg, ref = 112, .5, 900, .8, (16, 24)
    gain = [(0, -.4), (8, -.3), (16, 0), (24, -.5), (32, 0), (40, -.4)]
    mix = dict(lead_k=-20.5, lead_z=-21.5, lead_p=-22.5, lead_g=-32, gtrL=-22.5, gtrR=-24, uke=-20.5, wood=-34, room=-29.5, harp=-30, snare=-23.5, kick=-23, hat=-31, str_ld=-28)
    big = [0, 0, 1, 0, 1, 0]; how = ['a', 'a2', 'b', 'm', 'b2', 't']
    A = ["Eb5 F5 Ab5' ~ Eb5 ~ ~ .", "G5 ~ Bb5 ~ G5 . Eb5 .", "Ab5 ~ C6 ~ Bb5 Ab5 F5 .", "G5 ~ ~ Eb5 C5 . . .", "Db5 F5 Ab5' ~ C6 ~ Ab5 .", "C6 ~ Bb5 Ab5 Eb5 . . .", "Bb5 ~ Ab5 F5 Db6' ~ Bb5 .", "G5 ~ Bb5 ~ Eb5 . G5 ."]
    A2 = ["Eb5 F5 Ab5' ~ Eb5 ~ ~ .", "G5 Bb5 Eb6' ~ Bb5 . G5 .", "Ab5 ~ C6 ~ Eb6 C6 Ab5 .", "G5 ~ Bb5 G5 Eb5 . . .", "F5 Ab5 Db6' ~ C6 ~ Ab5 .", "C6 ~ Eb6 C6 Ab5 . Eb5 .", "F5 Ab5 Bb5 Db6 F6' ~ Db6 .", "Eb6' ~ Db6 Bb5 G5 ~ Bb5 ."]
    B = ["C6' ~ Ab5 C6 ~ Eb6 ~ C6", "Db6' ~ Ab5 Db6 ~ C6 ~ Ab5", "C6' ~ Eb6 C6 ~ Ab5 ~ Eb5", "Bb5' ~ G5 Bb5 ~ Eb6 ~ .", "C6' ~ Ab5 C6 ~ F6 ~ Eb6", "Db6' ~ F6 Db6 ~ Ab5 ~ .", "F5 Ab5 Db6' ~ Bb5 ~ G5 .", "Ab5' ~ Eb5 F5 Ab5 . . ."]
    M = ["F5 . Ab5 . F5' ~ ~ .", "Eb5 . G5 . Eb5' ~ ~ .", "Db5 . F5 . Bb5' ~ Ab5 F5", "Eb5 ~ Ab5 ~ C6 . . .", "F5 . Ab5 . Db6' ~ ~ .", "E5 . Ab5 . Db6' ~ Bb5 .", "C6 ~ Ab5 ~ Eb6' ~ C6 .", "Db6 ~ Bb5 F5 G5 ~ Bb5 ."]
    T = ["Eb5 F5 Ab5' ~ Eb5 ~ ~ .", "G5 ~ Bb5 ~ Eb6 . Bb5 .", "C6 ~ Ab5 F5 Ab5 . . .", "Bb5 ~ G5 Eb5 G5 . . .", "Ab5 ~ F5 Ab5 Db6' ~ Ab5 .", "Eb6 ~ C6 Ab5 C6 . . .", "Db6 ~ Bb5 Ab5 F5 ~ Ab5 .", "Bb5' ~ G5 . Eb5 . . ."]
    CA = 'Ab | Eb/G | Fm7 | Cm7 | Db | Ab/C | Bbm7 | Eb7'; CB = 'Fm7 | Db | Ab | Eb/G | Fm7 | Db | Bbm7 Eb7 | Ab'
    form = [(0, CA, A), (8, CA, A2), (16, CB, B), (24, 'Db | Cm7 | Bbm7 | Ab | Db | Dbm6 | Ab/C | Bbm7 Eb7', M), (32, CB, B), (40, CA, T)]
    K = ('kal', 'lead_k', 0, 1, 89, dict(alt=2, rel=.15, pan=.05, lp=2600, fin=.014, ring=.7)); RAIL = ['6.5.......5.4...', '6.5.......5.4.3.']
    G1, G2 = ['0.2.3.2.4.2.3.2.', '0.2.3.4.3.2.3.2.'], ['0.1.2.3.4.3.2.1.']
    def base(s, p, after, rows): p.pedal(.52); p.bass(rows, after, .82); p.drums(dict(wb=s.RAIL), g=.9)
    def a(s, p):
        p.lead([s.K, Z1, P1, glk(.5)]); s.base(p, 'Ab', ['1~~~5~~.', '1~~~5~~a']); p.pluck('gtr', s.G1, .8); p.pluck('uke', ['..1...2.', '..2...3.'], .8); p.pad(.65, 2)
        p.drums(dict(kick=['7.......6.......'], hat=['4...5...4...5...']), z=7); p.drums(dict(kick=['7.......6.......'], snr=['............4.55']), a=7); p.S.drum('crash', 0, .35)
    def a2(s, p):
        p.lead([s.K, Z1, P1, glk(.7), Z8]); s.base(p, 'F', ['1~~15~~.', '1~~15~1a']); p.pluck('gtr', s.G1, .8); p.pluck('uke', ['.1.2.3.2', '.2.3.1.2'], .84); p.strum('high', ['D.......D.u.....'], .88); p.pad(.8); p.counter(.7)
        p.drums(dict(kick=['7.......7.....4.'], stick=['....5.......5...'], hat=['5.3.5.3.5.3.5.3.']), z=7); p.drums(dict(kick=['7.......7.......'], snr=['....5.....4.5.66']), a=7); p.S.drum('crash', 0, .4); p.rise(32, .85); p.run('harp', 'harp', 32, [63, 67, 70, 73, 75, 79, 82, 85], .125, .42, layers=[.55])
    def b(s, p, deco=False):
        p.lead([s.K, Z1, Z8, P1, P8, glk(.95)]); p.legato(.8); s.base(p, 'Ab' if deco else 'Db', ['1~~11~5a', '1~~18~5a']); p.strum('uke', ['D...D.uu..u.D.u.', 'D...D.uu..uuD.u.'], 1.04); p.strum('high', ['D.....uu..u.D...', 'D.....uu..u.D.u.'], .95); p.pluck('gtr', s.G1[:1], .8); p.pad(1.); p.counter(1., octave=.45 if deco else 0)
        p.drums(dict(kick=['8.....5...8.....', '8.....5...8...5.'], snr=['....7.......7...', '....7.......7..3'], hat=['6.4.6.4.6.4.6.4.'], tamb=['....6.......6...']), z=7)
        p.drums(dict(kick=['8.....5...8.....'], snr=['....7.....5.6.66'], hat=['6.4.6.4.........'], tomL=['.............5..'], tamb=['....6.......6...']), a=7); p.S.drum('crash', 0, .7); p.S.drum('crash', 16, .45)
        if deco: p.arp('harp', 'harp', s.G2, 63, .5, 1.4, -.3, layers=[.55], rel=.25); p.arp('glk', 'spark', ['................', '..........0.1.2.'], 86, .5, .8, .45, alt=0, layers=[.3], rel=.25)
    def b2(s, p): s.b(p, True)
    def m(s, p):
        p.lead([s.K, P1, Z1, glk(.55, .9)]); p.legato(.6); s.base(p, 'Ab', ['1~~~~~5~', '1~~~5~~a']); p.pluck('gtr', s.G1, .82); p.strum('uke', ['D.......D.du....'], .9); p.pad(.95); p.counter(.8, step=4); p.arp('harp', 'harp', s.G2, 58, .5, 1.6, .3, layers=[.55], rel=.3)
        p.drums(dict(kick=['7.........5.....'], stick=['............5...'], hat=['4.3.4.3.4.3.4.3.']), z=7); p.drums(dict(kick=['7...7...7...7...'], snr=['4...4...5.5.5566']), a=7); p.S.drum('crash', 0, .35); p.rise(32, .9)
    def t(s, p):
        p.lead([s.K, Z1, P1, glk(.65)]); s.base(p, 'Ab', ['1~~15~~.', '1~~15~1a']); p.strum('uke', ['D...D.u.....D.u.'], .95); p.pluck('gtr', s.G1, .8); p.strum('high', ['D.......D.u.....'], .88); p.pad(.8); p.counter(.75)
        p.drums(dict(kick=['7.......7.....4.'], snr=['....5.......5...'], hat=['5.3.5.3.5.3.5.3.']), z=7); p.drums(dict(kick=['7.......6.......'], stick=['....5.......5...'], hat=['5.3.5.3.5.3.....']), a=7); p.S.drum('crash', 0, .45)
    def hot_part(s, p, big):
        s.hot_common(p, big, ['D...D.uu..u.D.u.'], tamb='4...8.5.4...8.5.'); p.arp('glk', 'h_glk', ['..0...1...2...1.'] if big else ['................', '........0.1.2.1.'], 86, .5, .6, .4, alt=0, layers=[.3], rel=.2); p.arp('harp', 'h_hrp', ['0.2.4.2.0.2.4.2.'], 63, .5, 1.2, -.3, layers=[.55], rel=.2)

TRIP = dict(gotanda=Gotanda, kyoto=Kyoto, paris=Paris, newyork=NewYork, cyber=Cyber)
