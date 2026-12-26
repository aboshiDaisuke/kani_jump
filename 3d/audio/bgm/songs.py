# title・town・festival・snow の譜面と編曲。4 曲とも 48 小節、みくちゃんの節（ソ・ラ・ド・ソ）で始まる
# 曲ごとに、BPM・はね・調・主役の楽器・刻み方が違う。弾き方の道具は ensemble.py
from ensemble import *
P1 = ('JHPiano', 'lead_p', 0, 1, 99, dict(pan=.05)); P8 = ('JHPiano', 'lead_p', -12, .5, 99, dict(pan=-.08))
Z1 = ('vpz', 'lead_z', 0, 1, 91, dict(layers=[.45], pan=-.1, ring=1.5)); Z8 = ('vpz', 'lead_z', -12, .8, 91, dict(layers=[.45], pan=.15, ring=1.5))
glk = lambda q=1., ring=.35: ('glk', 'lead_g', 12, q, 108, dict(alt=0, layers=[.3], pan=.12, rel=.25, ring=ring))
K1 = ('kal', 'lead_k', 0, 1, 86, dict(fold=True, alt=2, rel=.12, pan=-.12, lp=3800, ring=.5))

class Song:
    """bpm・swing・ref(音の釣り合いを測るサビの小節)・gain(小節ごとの音量の段)・mix(楽器の大きさを変える所)"""
    mix = {}; gain = [(0, 0)]; mel_top = 99
    def parts(self, S): return [Part(S, a, c, m, self.seed + i, self.leg) for i, (a, c, m) in enumerate(self.form)]
    def hot(self, S):
        for i, p in enumerate(self.parts(S)):
            p.begin(plus=500); self.hot_part(p, self.big[i])
        S.shift = 0
    def play(self, S):
        for i, p in enumerate(self.parts(S)): p.begin(); getattr(self, self.how[i])(p)
        S.shift = 0
    def hot_common(self, p, big, rows, gtr=1., arp=None, tamb='4.7.8.7.4.7.8.74', kick='8...8...8...8...'):
        """にじスター・高速のときに重なる層の土台"""
        p.strum('high', rows, gtr, pan=.5, late=3, base=66, stem='h_gtr')
        for e in p.mel: p.S.note('JHPiano', 'h_pno', e['n'], e['m'] - 12, e['l'] + .1, e['v'] * .8, rel=.07, layers=[.5, .78], late=-1, jit=2, pan=-.25); p.S.note('vpz', 'h_piz', e['n'], e['m'] - 12, 2, e['v'] * .85, layers=[.45], jit=3, pan=-.3)
        for b in range(p.bars):
            for i, c in enumerate(tamb):
                if c != '.': p.S.perc(r'^pc_Tamb1_Hit', 'h_tmb', b * 4 + i / 4, int(c) / 9, pan=-.45, jit=3, late=2, dur=.45)
            for i in range(16): p.S.perc(r'^pc_LShaker_Shake1D' if i % 2 == 0 else r'^pc_LShaker_Shake1U_rr[1367]', 'h_shk', b * 4 + i / 4, [.75, .5, .9, .55][i % 4], shake=True, pan=.5, jit=4)
        p.drums(dict(kick=[kick]), g=.85); p.S.drum('crash', 0, .6)

# ---------------------------------------------------------------------------
# タイトルとお話: 旅に出る朝。まっすぐ明るいハ長調。ハープとピアノが歌い、サビでは弦も旋律を一緒に歌う
# ---------------------------------------------------------------------------
class Title(Song):
    bpm, swing, seed, leg, ref = 102, .52, 100, .7, (8, 16)
    gain = [(0, -.4), (8, 0), (16, -.5), (24, -.8), (28, -.5), (32, 0), (40, -.4)]
    mix = dict(lead_p=-19.5, lead_g=-28, lead_h=-24.5, str_ld=-26.5, uke=-20.5, harp=-30)
    big = [0, 1, 0, 0, 1, 0]; how = ['a', 'b', 'a2', 'm', 'b2', 't']
    A = ["G5 A5 C6' ~ G5 . E5 G5", "A5 ~ C6 . A5 G5 E5 .", "F5 A5 C6' ~ A5 . F5 A5", "G5 ~ B5 . D6 B5 G5 .", "G5 B5 E6' ~ B5 . G5 B5", "A5 ~ C6 . E6 C6 A5 .", "F5 A5 C6 A5 G5 B5 D6 B5", "C6' ~ G5 . C6 . . G5"]
    B = ["A5 ~ C6 A5 F6' ~ E6 C6", "D6' ~ B5 D6 G5 ~ B5 D6", "E6' ~ B5 E6 . B5 G5 B5", "C6 ~ A5 C6 . E6 C6 A5", "F6' ~ D6 A5 D6 ~ F6 E6", "D6 B5 G5 B5 D6' ~ F6 D6", "E6' ~ C6 . G5 A5 C6' G5", "C6' ~ . . C6 . C6 ."]
    A2 = ["G5 A5 C6' ~ G5 . E5 G5", "C6 ~ E6 . C6 A5 E5 .", "F5 A5 C6' ~ F6 . C6 A5", "D6 ~ B5 . G5 B5 D6 .", "E6' ~ B5 G5 B5 ~ E6 B5", "C6 ~ A5 . E6 C6 A5 .", "A5 C6 F6' C6 B5 D6 G5 B5", "C6' ~ G5 E5 C6 ~ . ."]
    M = ["A5 ~ ~ C6 E6' ~ C6 A5", "B5 ~ ~ G5 E5 ~ G5 B5", "A5 ~ ~ C6 F6' ~ C6 A5", "G5 ~ ~ E5 C6 ~ G5 E5", "F5 A5 D6' ~ A5 D6 F6 D6", "E6 ~ B5 G#5 B5 ~ E6 B5", "C6 ~ A5 C6 F6' ~ E6 C6", "D6 B5 G5 B5 D6 ~ B5 G5"]
    T = ["G5 A5 C6' ~ G5 . E5 .", "A5 C6 E6' ~ C6 . A5 .", "F5 A5 C6' ~ F6 . C6 .", "G5 B5 D6' ~ B5 . G5 B5", "A5 ~ C6 . F6' ~ C6 A5", "G#5 ~ C6 . F6 ~ C6 G#5", "G5 C6 E6' C6 D6 ~ B5 G5", "C6' ~ G5 E5 C6 . D6 ."]
    CB = 'F | G | Em | Am | Dm | G7 | C | F C'
    form = [(0, 'C | Am | F | G | Em | Am | F G | C', A), (8, CB, B), (16, 'C | Am | F | G | Em | Am | F G | C', A2), (24, 'Am | Em | F | C/E | Dm | E7 | F | G7', M), (32, CB, B), (40, 'C | Am | F | G | F | Fm | C/G G7 | C G7', T)]
    U1, U2 = 'D..uD.du..duD.du', 'D.duD.du.uduD.du'
    H = ('harp', 'lead_h', 0, 1, 99, dict(layers=[.45], pan=.1, rel=.25, ring=.8))
    def base(s, p, after, full=False):
        p.pedal(); p.drums(dict(shk=SHK), g=1 if full else .85)
        p.bass(['1~~51~~a', '1~~51~5a'] if not full else ['1~~18~5a', '1~~15~8a'], after)
    def a(s, p, v=1.):
        p.lead([P1, Z1, s.H, glk(.8)]); s.base(p, 'F'); p.strum('uke', [s.U1, s.U2]); p.strum('high', ['D...D.u.D.u.D.u.', 'D.u.D.u...u.D.u.'], .86)
        p.arp('mar', 'mar', ['..1.2...', '..2.1.3.'], 60, .5, .8, .45, alt=0); p.drums(dict(kick=['8.....5.8.......', '8.....5.8..5....'], snr=['....7.......7...'], hat=['7.5.7.5.7.5.7.5.']), z=7)
        p.drums(dict(kick=['8.....5.8.......'], snr=['....7......57.67'], hat=['7.5.7.5.7.5.....'], tomL=['..............6.']), a=7); p.S.drum('crash', 0, .55); p.pad(.6, 4)
        p.run('harp', 'harp', 32, [60, 64, 67, 72, 76, 79, 84, 88], .125, .45, layers=[.55]); p.rise(32)
    def a2(s, p):
        p.lead([P1, Z1, s.H, glk(.9), Z8]); s.base(p, 'Am'); p.strum('uke', [s.U2, s.U1]); p.strum('high', ['D.u.D.u...u.D.u.', 'D...D.u.D.u.D.u.'], .9); p.strum('low', ['D.......D.......'], .8); p.pad(.8); p.counter(.7)
        p.arp('mar', 'mar', ['..1.2...', '..2.1.3.'], 60, .5, .8, .45, alt=0); p.drums(dict(kick=['8.....5.8..5....', '8.....5.8.....5.'], snr=['....7.......7...', '....7..3....7...'], hat=['7.5.7.5.7.5.7.5.']), z=7)
        p.drums(dict(kick=['8.....5.8.......'], snr=['....7.......6.55'], hat=['7.5.7.5.7.5.....'], tomH=['.............6..']), a=7); p.S.drum('crash', 0, .5)
    def b(s, p, deco=False):
        p.lead([P1, P8, Z1, Z8, s.H, glk(1.)]); p.legato(.8); s.base(p, 'Am' if deco else 'C', True); p.strum('uke', ['D.duD.du.uduD.du', 'D.duD.uuD.duD.du'], 1.08); p.strum('high', ['D.u.D.u.D.u.D.u.', 'D..uD.u..du.D.u.']); p.strum('low', ['D.....D.D...D.u.'], .95)
        p.pad(1.); p.counter(1., octave=.5 if deco else 0); p.arp('mar', 'mar', ['..1.2.1.', '..2.1.3.'], 60, .58, .8, .45, alt=0)
        p.drums(dict(kick=['9.....7.9..6....', '9.....7.9.....6.'], snr=['....8.......8...', '....8..3....8..4'], rim=['....5.......5...'], hat=['8...7...8...7...'], ohat=['..5...5...5...5.'], tamb=['....8.......8...']), z=7)
        p.drums(dict(kick=['9.....7.8...8...'], snr=['....8...8...8.56'], rim=['....5...........'], hat=['8.5.8.5.........'], tomL=['.............6..'], tamb=['....8...7...7...']), a=7); p.S.drum('crash', 0, .85); p.S.drum('crash', 16, .6)
        if deco: p.arp('harp', 'harp', ['0123432101234321'], 67, .5, 1.5, .35, layers=[.55], rel=.25); p.arp('glk', 'spark', ['................', '..........0.1.2.'], 88, .5, .8, .45, alt=0, layers=[.3], rel=.25)
    def b2(s, p): s.b(p, True)
    def m(s, p):
        p.lead([P1, s.H, Z1, glk(.7, .8)]); p.legato(.62, stem='str_ld'); s.base(p, 'F'); p.pluck('uke', ['10213231', '10312132'], .76); p.pluck('gtr', ['02132423', '02314232'], .74); p.strum('high', ['D.......D.u.....', 'D.......D.....u.'], .8); p.pad(.9); p.counter(.75, step=4)
        p.arp('harp', 'harp', ['01234321', '02134231'], 60, .5, 1.5, .35, layers=[.55], rel=.25); p.drums(dict(kick=['8.........6.....'], stick=['....7.......7...'], hat=['6.4.6.4.6.4.6.4.']), z=6)
        p.drums(dict(kick=['8.....5.8.......', '8...8...8...8...'], snr=['....7.......7...', '5.5.6.6.6.6.7777'], hat=['7.5.7.5.7.5.7.5.', '................'], tomL=['................', '................']), a=6); p.rise(32); p.S.drum('crash', 0, .45); p.run('harp', 'harp', 32, [62, 67, 71, 74, 79, 83, 86, 91], .125, .45, layers=[.55])
    def t(s, p):
        p.lead([P1, Z1, s.H, glk(.95), K1]); s.base(p, 'C'); p.strum('uke', [s.U1, s.U2]); p.strum('high', ['D...D.u.D.u.D.u.'], .92); p.strum('low', ['D.....D.D.......'], .85); p.pad(.8); p.counter(.8)
        p.arp('mar', 'mar', ['....1.2.', '....2.3.'], 60, .6, .8, .45, alt=0); p.drums(dict(kick=['8.....5.8..5....'], snr=['....7.......7...'], hat=['7.5.7.5.7.5.7.5.'], tamb=['....6.......6...']), z=7)
        p.drums(dict(kick=['8.....5.8.......'], snr=['....7.......7.55'], hat=['7.5.7.5.7.5.....'], tomH=['..............6.'], tomL=['...............6']), a=7); p.S.drum('crash', 0, .6)
    def hot_part(s, p, big):
        s.hot_common(p, big, ['D.duD.du.uduD.du'], tamb='4...8.5.4...8.55'); p.arp('glk', 'h_glk', ['.0.1.2.3.2.1.3.2'] if big else ['................', '.........0.1.2.3'], 86, .5, .7, .35, alt=0, layers=[.3], rel=.2); p.arp('harp', 'h_hrp', ['0246420202464202'], 64, .5, 1.2, .3, layers=[.55], rel=.2)

# ---------------------------------------------------------------------------
# まち: 商店街をスキップ。ト長調、すこしはねて、木琴がころころ。ウクレレは裏拍、ベースは 2 歩ずつ
# ---------------------------------------------------------------------------
class Town(Song):
    bpm, swing, seed, leg, ref = 138, .56, 200, .6, (16, 24)
    gain = [(0, -.5), (16, 0), (24, -.6), (32, 0), (40, -.4)]
    mix = dict(lead_p=-20, lead_x=-22, lead_z=-24.5, lead_g=-30, mar=-26, uke=-20, wood=-32)
    big = [0, 0, 1, 0, 1, 0]; how = ['a', 'a2', 'b', 'm', 'b2', 't']
    A = ["D5 E5 G5' D5 G#5 . B5 G#5", "A5' . C6 A5 F#5 . A5 F#5", "B5' . D6 B5 G#5 . B5 D6", "C#6 . A5 C#6 D6' . A5 F#5", "D5 E5 G5' D5 F#5 . B5 F#5", "G5 . B5 E6' D6 . B5 G5", "E5 G5 C6' G5 A5 . C6 A5", "B5 G5 . G5 G5' . . ."]
    A2 = ["D5 E5 G5' D5 G#5 . B5 D6", "C6' . A5 C6 D6 C6 A5 F#5", "D6' . B5 G5 E6 . D6 B5", "C#6 E6' . C#6 D6 . C6 A5", "D5 E5 G5' B5 D#6 . B5 F#5", "E6' . B5 G5 F6 D6 B5 G5", "E6' C6 G5 C6 D6 C6 A5 F#5", "G5 . B5 . D6' . D6 ."]
    B = ["E6' ~ G5 C6 E6 C6 G5 C6", "E6' ~ G5 C#6 E6 C#6 A#5 C#6", "D6' ~ B5 D6 . B5 G5 B5", "D6 ~ G#5 B5 E6' D6 B5 G#5", "C#6' ~ A5 C#6 . E6 C#6 A5", "D6 C6 A5 F#5 A5 C6 D6 C6", "E6' C6 G5 . E6' C#6 G5 .", "D6 . F#5 A5 G5' . G5 ."]
    M = ["B5' . . G5 E5 . G5 B5", "A5' . . F#5 D#5 . F#5 A5", "G5' . . B5 D6 . B5 G5", "E6' . . C#6 A5 . C#6 A5", "G5 C6 E6' . C6 G5 C6 .", "D6' . B5 G5 . B5 D6 .", "C6 A5 . C6 E6' C6 A5 .", "D6' . A5 . F#5 A5 C6 D6"]
    T = ["D5 E5 G5' D5 . . B5 G#5", "A5 . C6' . F#5 . A5 .", "B5 D6' . B5 G#5 B5 E6 .", "C6' A5 . A5 D6 . C6 A5", "G5 C6 E6' C6 G5 C#6 E6' C#6", "D6 B5 G5 . E6 D6 B5 G#5", "C#6' . E6 C#6 D6 C6 A5 F#5", "G5' . B5 . F#5 . A5 ."]
    CA = 'G G#o | Am D7 | G/B E7 | A7 D7 | G B7/D# | Em G7 | C D7 | G'; CB = 'C | C#o | G/D | E7 | A7 | D7 | C C#o | D7 G'
    form = [(0, CA, A), (8, CA.rsplit('|', 1)[0] + '| G G7', A2), (16, CB, B), (24, 'Em | B7/D# | G/D | A7/C# | C | G/B | Am | D7', M), (32, CB, B), (40, 'G G#o | Am D7 | G/B E7 | Am D7 | C C#o | G/D E7 | A7 D7 | G D7', T)]
    X = ('xyl', 'lead_x', 0, 1, 108, dict(alt=0, layers=[.4], pan=.15, ring=.6)); MR = ('mar', 'mar', -12, .8, 96, dict(alt=0, pan=.1, ring=.6))
    SK = ['..u.D.u...u.D.u.', '..u.D.u...u.D.uu']
    def base(s, p, after, rows): p.pedal(); p.bass(rows, after); p.drums(dict(shk=['6373637363736373']), g=.95)
    def a(s, p):
        p.lead([P1, s.X, Z1, glk(.6)]); s.base(p, 'G', ['1~5~1~5a']); p.strum('uke', s.SK, 1.06); p.strum('high', ['....D.......D.u.', '....D.u.....D...'], .95, short=.5); p.strum('low', ['D.......D.......'], .7, short=.9)
        p.drums(dict(kick=['8.......8.......', '8.......8.....5.'], snr=['....6.......6...'], ohat=['..4...4...4...4.'], hat=['6...6...6...6...'], wb=['7..5..7...5.....', '7..5..7.5.7.....']), z=7); p.drums(dict(kick=['8.......8.......'], snr=['....6...6.5.7.7.'], hat=['6...6...........'], wb=['7..5..7.........']), a=7); p.S.drum('crash', 0, .5); p.pad(.6, 4)
    def a2(s, p):
        p.lead([P1, s.X, Z1, s.MR, glk(.7)]); s.base(p, 'C', ['1~5~1~5a', '1~5~1535']); p.strum('uke', s.SK[::-1], 1.06); p.strum('high', ['..u.D.u...u.D.u.'], .95, short=.45); p.strum('low', ['D...d...D...d...'], .72, short=.8); p.pad(.75); p.counter(.7)
        p.drums(dict(kick=['8.......8.....5.'], snr=['....7.......7...', '....7..3....7...'], ohat=['..4...4...4...4.'], hat=['6...6...6...6...'], wb=['7..5..7...5.7...'], tamb=['....5.......5...']), z=7); p.drums(dict(kick=['8...8...8...8...'], snr=['....6...6.6.7777'], hat=['6...6...........'], tomH=['............5.5.']), a=7); p.S.drum('crash', 0, .5); p.rise(32)
    def b(s, p, deco=False):
        p.lead([P1, P8, s.X, Z1, Z8, s.MR, glk(1.)]); s.base(p, 'G' if deco else 'Em', ['1~5~8~5a', '1~5~8535']); p.strum('uke', ['D.u.D.u...u.D.u.', 'D.u.D.uuD.u.D.u.'], 1.08); p.strum('high', ['..u.D.u...u.D.u.', '..u.D.uu..u.D.u.']); p.strum('low', ['D...D...D...D.u.'], .92)
        p.pad(1.); p.counter(1., octave=.5 if deco else 0)
        p.drums(dict(kick=['9...7...9...7...', '9...7...9...7.5.'], snr=['....8.......8...', '....8.......8..4'], rim=['....5.......5...'], hat=['7...7...7...7...'], ohat=['..6...6...6...6.'], tamb=['....8.......8...'], wb=['7..5..7...5.7...']), z=7)
        p.drums(dict(kick=['9...7...8...8...'], snr=['....8...8...8.66'], rim=['....5...........'], ohat=['..6...6.........'], hat=['7...7...........'], tamb=['....8...7...7...']), a=7); p.S.drum('crash', 0, .85); p.S.drum('crash', 16, .6)
        if deco: p.arp('glk', 'spark', ['............0123', '........3210....'], 86, .5, .8, .45, alt=0, layers=[.3], rel=.25); p.arp('vpz', 'str_pz', ['..0...0...0...0.'], 67, .6, .6, -.3, layers=[.45]); p.arp('vpz', 'str_pz', ['..1...1...1...1.'], 67, .6, .6, .3, layers=[.45])
    def b2(s, p): s.b(p, True)
    def m(s, p):
        p.lead([P1, s.MR, s.X, K1, glk(.55, .7)]); s.base(p, 'C', ['1~~~5~~a', '1~~~5~3a']); p.pluck('uke', ['.2.3.2.3', '.3.2.1.2'], .8); p.pluck('gtr', ['0.2.1.3.', '0.3.2.4.'], .8); p.strum('high', ['....D.......D...', '....D.u.....D.u.'], .95, short=.6); p.pad(.95); p.counter(.85, step=4)
        p.arp('vpz', 'str_pz', ['......12', '......32'], 60, .7, 1, .3, layers=[.45]); p.drums(dict(kick=['8.......7.......'], stick=['....7.......7...'], hat=['6.4.6.4.6.4.6.4.'], clv=['......6.....6...', '..........6.6...']), z=7); p.drums(dict(kick=['8...8...8...8...'], snr=['5.5.5.5.6.6.7777'], tomL=['............5.6.']), a=7); p.S.drum('crash', 0, .45); p.rise(32)
    def t(s, p):
        p.lead([P1, s.X, Z1, s.MR, glk(.8)]); s.base(p, 'G', ['1~5~1~5a']); p.strum('uke', s.SK, 1.06); p.strum('high', ['....D.u.....D.u.'], .95, short=.5); p.strum('low', ['D.......D.......'], .8, short=.9); p.pad(.75); p.counter(.75)
        p.drums(dict(kick=['8.......8.....5.'], snr=['....7.......7...'], ohat=['..4...4...4...4.'], hat=['6...6...6...6...'], wb=['7..5..7...5.7...'], tamb=['....6.......6...']), z=7); p.drums(dict(kick=['8.......8.......'], snr=['....7.....6.7.66'], hat=['6...6...........'], tomL=['..............6.'], wb=['7..5..7.........']), a=7); p.S.drum('crash', 0, .55)
    def hot_part(s, p, big):
        s.hot_common(p, big, ['D.u.D.u.D.u.D.uu'], tamb='4.6.8.6.4.6.8.6.'); p.arp('xyl', 'h_xyl', ['.0.1.2.3.2.1.3.2'] if big else ['................', '.........0.1.2.3'], 84, .55, .5, .35, alt=0, layers=[.4]); p.arp('glk', 'h_glk', ['............3210'], 88, .5, .6, .4, alt=0, layers=[.3], rel=.2)

# ---------------------------------------------------------------------------
# よるの おまつり: ちょうちんの下で踊る。ニ短調だけど長調の和音をたっぷり。箏に近いダン・チャイン、大太鼓・締太鼓のかわりのタム、鉦のかわりのアゴゴ
# ---------------------------------------------------------------------------
class Festival(Song):
    bpm, swing, seed, leg, ref = 126, .5, 300, .62, (12, 20)
    gain = [(0, -.4), (4, -.4), (12, 0), (20, -.4), (28, -.5), (32, 0), (40, -.1)]
    mix = dict(lead_p=-21, lead_t=-19, lead_z=-25, lead_g=-31, uke=-21, gtrR=-22.5, kick=-27, don=-24, taiko=-24, kane=-32.5, snare=-22, mar=-30, tranh=-27)
    big = [0, 0, 1, 0, 0, 1, 1]; how = ['i', 'a', 'b', 'm', 'a3', 'b2', 'o']
    I = ["C5 D5 F5' C5 D5 . . .", "F5 G5 A5' F5 G5 . A5 .", "F5' . D5 F5 G5' . E5 G5", "A5 C6 D6' . D6 . . ."]
    A = ["A5' . A5 G5 F5 G5 A5 .", "G5' . G5 E5 C5 E5 G5 .", "F5 G5 A5' . D6 . C6 A5", "C6' ~ A5 F5 A5 . C6 .", "A#5' . A#5 A5 G5 A5 A#5 .", "A5' . F5 D5 F5 . A5 .", "F5 . A#5' . G5 . C6' .", "D6' . A5 . D6 . . ."]
    B = ["D6' ~ D6 C6 A#5 . D6 .", "C6' ~ C6 G5 E5 . G5 C6", "C6' . A5 C6 E6 . C6 A5", "D6' ~ A5 . F5 A5 D6 .", "A#5 D6' . A#5 G5 A#5 D6 .", "C6 E6' . C6 G5 C6 E6 .", "C6' ~ A5 F5 A5 . C6 A5", "C#6' . A5 C#6 E6 . E6 ."]
    M = ["D6' . D6 . A5 . . F5", "D5 F5 A5' . . . F5 A5", "C6' . C6 . G5 . . E5", "C5 E5 G5' . . . E5 G5", "A#5' . A#5 . F5 . D5 F5", "A#5 . D6' . A#5 . F5 .", "A5 . C#6' . E6 . C#6 .", "E6 E6' . E6 E6 . C#6 A5"]
    A3 = ["C5 D5 F5' C5 D5 . F5 A5", "G5' . E5 G5 C6 . G5 E5", "F5 . A#5' . D6 . A#5 F5", "E5 A5 C#6' . E6 . C#6 A5"]
    B2 = B[:7] + ["C#6' . E6 . D6' . D6 ."]
    O = ["D6' . A5 D6 C6 . G5 C6", "A5' . F5 A5 A#5 . F5 A#5", "G5 A#5 D6' . E6 C6 G5 .", "F5 A5 C6' . C#6 . A5 .", "D6' . A5 D6 C6 . G5 C6", "A5 C6' . A5 D6 . A#5 .", "A#5 D6 G5 . A5 C#6 E6 .", "D6' . D6 . E5 . A5 ."]
    CB = 'Bb | C | Am | Dm | Gm | C | F | '
    form = [(0, 'F Dm | F C | Bb C | Dm', I), (4, 'Dm | C | Dm | F | Gm | Dm/F | Bb C | Dm', A), (12, CB + 'A7', B), (20, 'Dm | Dm/F | C | C/E | Bb | Bb/D | A7 | A7', M), (28, 'F Dm | C | Bb | A7', A3), (32, CB + 'A7 Dm', B2), (40, 'Dm C | F Bb | Gm C | F A7 | Dm C | F Bb | Gm A7 | Dm A7', O)]
    W = ('tranh', 'lead_t', 0, 1, 86, dict(fold=True, alt=1, layers=[.4], pan=.12, rel=.15, ring=1.)); W8 = ('tranh', 'lead_t', -12, .7, 88, dict(alt=1, layers=[.4], pan=-.15, rel=.15, ring=.6))
    J1, J2 = 'D.uD.uD.D.uD.uDu', 'D.uD.uD.D.duD.du' # じゃかじゃか: 3・3・2 の区切り
    DON = ['9.....6.9...5...', '9.....6.9..6.6..']; DOK = dict(tkH=['....6.66....6.6.', '....6.66..6.6.66'], tkL=['..5.......5.....', '..5.......5.....']); KANE = dict(agoH=['7...7.4.7...7.4.', '7...7.4.7.4.7...'], agoL=['..5.......5...5.', '..5.......5.....'])
    def base(s, p, after, rows): p.pedal(.5); p.bass(rows, after); p.drums(dict(shk=['5364536453645364']), g=.95)
    def i(s, p):
        p.lead([s.W, s.W8, P1, Z1]); s.base(p, 'Dm', ['1~~1~~5~', '1~~11~5a']); p.strum('uke', [s.J1]); p.strum('high', [s.J1], .85); p.strum('low', ['D.....D.D.......'], .85); p.drums(dict(don=s.DON, **s.DOK, **s.KANE), z=3); p.drums(dict(hat=['6.4.6.4.6.4.6.4.'], snr=['....5.......5...'], kick=['7.......7.......']), z=3)
        p.drums(dict(don=['9.....6.9...9...'], tkH=['....6.66....7.7.'], tkL=['..5.......6.6.77'], agoH=['7...7.4.7...7...']), a=3); p.S.drum('crash', 0, .5)
    def a(s, p):
        p.lead([s.W, P1, Z1, glk(.6)]); s.base(p, 'Bb', ['1~~11~5a', '1~~11~8a']); p.strum('uke', [s.J1, s.J2]); p.strum('high', [s.J1, s.J1], .88); p.arp('mar', 'mar', ['..1..2..', '..2..1.3'], 60, .5, .7, .45, alt=0); p.pad(.65, 4)
        p.drums(dict(don=['9.....6.9.......'], **s.DOK, **s.KANE), z=7, g=.92); p.drums(dict(kick=['7.......7.......'], snr=['....6.......6...'], hat=['7.4.6.4.7.4.6.4.']), z=7); p.drums(dict(don=['9.....6.8...8...'], tkH=['....6.6.6.6.7.77'], tkL=['..5.......6...6.'], snr=['....6.......6.6.'], agoH=['7...7.4.7...7...']), a=7); p.S.drum('crash', 0, .5); p.rise(32)
    def b(s, p, deco=False):
        p.lead([s.W, s.W8, P1, P8, Z1, Z8, glk(.9)]); s.base(p, 'Dm', ['1~~18~5a', '1~~11~8a']); p.strum('uke', [s.J2, 'D.uuD.uuD.uuD.du'], 1.08); p.strum('high', [s.J1, s.J2]); p.strum('low', ['D..D..D.D..D..D.'], .92); p.pad(1.); p.counter(1., octave=.5 if deco else 0); p.arp('mar', 'mar', ['..1..2..', '..2..1.3'], 60, .55, .7, .45, alt=0)
        p.drums(dict(don=s.DON, **s.DOK, **s.KANE), z=7); p.drums(dict(kick=['8...6...8...6...'], snr=['....8.......8...', '....8.......8..4'], rim=['....5.......5...'], hat=['7...7...7...7...'], ohat=['..5...5...5...5.'], tamb=['....8.......8...']), z=7)
        p.drums(dict(don=['9.....6.9...9...'], tkH=['....7.77..7.7.77'], tkL=['..6.....6.....6.'], snr=['....8.......8...'], kick=['8...6...8...8...'], agoH=['7...7.4.7...7...']), a=7); p.S.drum('crash', 0, .8); p.S.drum('crash', 16, .55)
        if deco: p.arp('tranh', 'tranh', ['........0123....', '............3456'], 62, .6, .8, .4, layers=[.4], top=87); p.arp('glk', 'spark', ['................', '..........0.1.2.'], 86, .5, .8, .45, alt=0, layers=[.3], rel=.25)
    def b2(s, p): s.b(p, True)
    def m(s, p):
        p.lead([s.W, s.W8, P1, Z8]); s.base(p, 'Dm', ['1~~~~~5~', '1~~1~~5a']); p.strum('high', ['D.....u.D.u.....', 'D..D..D.D.u.D.u.'], .9); p.strum('uke', ['D.....d.D.du....', 'D.uD.uD.D.uD.uDu']); p.pluck('gtr', ['02132413', '02314232'], .78); p.pad(.95); p.counter(.85, step=4)
        p.arp('tranh', 'tranh', ['................', '........01234567'], 57, .6, .8, -.35, layers=[.4], top=87); p.drums(dict(don=['9..6..6.9.......', '9..6..6.9.6.6.66'], tkH=['............6.66', '....7.77..7.7.7.'], tkL=['..........6.....', '..6.....6.......'], agoH=['7...7...7...7.4.'], agoL=['..5...5...5...5.'], hat=['6.4.6.4.6.4.6.4.'], stick=['....6.......6...']), z=7)
        p.drums(dict(don=['9...9...9...9...'], tkH=['6.6.6.6.66667777'], tkL=['..5...5.5.5.6.6.'], snr=['....5...5.5.6666']), a=7); p.S.drum('crash', 0, .5); p.rise(32)
    def a3(s, p):
        p.lead([s.W, P1, Z1, Z8, glk(.7)]); s.base(p, 'Bb', ['1~~11~5a']); p.strum('uke', [s.J1, s.J2]); p.strum('high', [s.J1], .9); p.pad(.75); p.counter(.7); p.drums(dict(don=['9.....6.9.......'], **s.DOK, **s.KANE), z=3, g=.92); p.drums(dict(kick=['7.......7.......'], snr=['....6.......6...'], hat=['7.4.6.4.7.4.6.4.']), z=3)
        p.drums(dict(don=['9.....6.8.8.8.8.'], tkH=['....6.6.6.667777'], tkL=['..5.......6...6.'], snr=['....6.......6.66']), a=3); p.S.drum('crash', 0, .5); p.rise(16)
    def o(s, p):
        p.lead([s.W, s.W8, P1, Z1, glk(.8)]); s.base(p, 'Dm', ['1~~11~5a', '1~~81~5a']); p.strum('uke', [s.J2, s.J1], 1.04); p.strum('high', [s.J1, s.J2], .95); p.strum('low', ['D..D..D.D..D..D.'], .85); p.pad(.85); p.counter(.85); p.arp('mar', 'mar', ['..1..2..', '..2..1.3'], 60, .5, .7, .45, alt=0)
        p.drums(dict(don=s.DON, **s.DOK, **s.KANE), z=7); p.drums(dict(kick=['8.......8...5...'], snr=['....7.......7...'], hat=['7...7...7...7...'], ohat=['..4...4...4...4.'], tamb=['....6.......6...']), z=7); p.drums(dict(don=['9.....6.9...9...'], tkH=['....7.77..7.7.7.'], tkL=['..6.....6.....66'], snr=['....7.......6.6.'], agoH=['7...7.4.7...7...']), a=7); p.S.drum('crash', 0, .6)
    def hot_part(s, p, big):
        s.hot_common(p, big, [s.J2, s.J1], tamb='5.48.48.5.48.485', kick='8.....6.8...6...'); p.arp('tranh', 'h_trn', ['0.12.3210.12.321'] if big else ['................', '........01234321'], 62, .6, .7, .35, layers=[.4], top=87); p.arp('glk', 'h_glk', ['............0123'], 86, .5, .6, .4, alt=0, layers=[.3], rel=.2)
        p.drums(dict(tkH=['....5.55..5.5.55']), g=.9)

# ---------------------------------------------------------------------------
# ゆき: きらきら。イ長調。鉄琴が主役で、ハープが降るように散り、鈴が刻む。ウクレレはつまびきから始まり、サビでかき鳴らす
# ---------------------------------------------------------------------------
class Snow(Song):
    bpm, swing, seed, leg, ref = 122, .51, 400, .7, (8, 16)
    gain = [(0, -.4), (8, 0), (16, -.6), (24, -.4), (32, 0), (40, -.4)]
    mix = dict(lead_p=-20.5, lead_g=-22.5, lead_h=-23.5, lead_z=-26, uke=-21, gtrR=-24, harp=-27, bell=-29, tri=-35, shk=-34, str_ld=-29)
    big = [0, 1, 0, 0, 1, 0]; how = ['a', 'b', 'm', 'a2', 'b2', 't']
    A = ["E5 F#5 A5' ~ E5 . C#5 E5", "G#5' ~ . E5 C#5 . E5 G#5", "A5' ~ F#5 . C#6 ~ A5 F#5", "E5 ~ A5 . C#6' ~ A5 .", "F#5 A5 D6' ~ A5 . F#5 A5", "E6' ~ C#6 . A5 ~ C#6 .", "D6 ~ B5 F#5 B5 . D6 .", "B5' ~ G#5 . E5 ~ G#5 B5"]
    B = ["A5 ~ D6 F#6' ~ ~ D6 A5", "F6' ~ ~ D6 B5 ~ D6 .", "E6' ~ C#6 A5 C#6 ~ E6 .", "C#6 ~ A#5 C#6 E6' ~ C#6 A#5", "D6' ~ B5 F#5 B5 ~ D6 F#6", "E6' ~ D6 B5 G#5 ~ B5 D6", "C#6' ~ E5 F#5 A5 ~ E5 C#6", "A5' ~ C#6 . E6 . . ."]
    A2 = ["E5 F#5 A5' ~ C#6 . A5 E5", "G#5' ~ C#6 . E6 ~ C#6 G#5", "F#6' ~ C#6 A5 F#5 ~ A5 C#6", "E6' ~ C#6 . A5 . E5 A5", "F#5 A5 D6' ~ F#6 . D6 A5", "E6' ~ C#6 A5 . C#6 E6 .", "D6 ~ F#6' D6 B5 ~ F#5 B5", "G#5 B5 E6' ~ D6 . B5 G#5"]
    M = ["C#6' ~ ~ A5 F#5 ~ A5 C#6", "E6' ~ ~ C#6 G#5 ~ C#6 .", "D6' ~ ~ A5 F#5 ~ A5 D6", "C#6' ~ ~ A5 E5 ~ A5 .", "B5 D6 F#6' ~ D6 . B5 D6", "F6' ~ C#6 G#5 C#6 ~ F6 .", "F#6' ~ D6 A5 D6 ~ F#6 D6", "E6' ~ B5 G#5 B5 . D6 B5"]
    T = ["E5 F#5 A5' ~ E5 . C#5 .", "F#5 A5 D6' ~ A5 . F#5 .", "C#6 ~ A5 . E6' ~ C#6 A5", "B5 ~ G#5 . E5 ~ G#5 B5", "A5 C#6 F#6' ~ C#6 . A5 C#6", "D6' ~ A5 F#5 A5 . D6 .", "B5 D6 F#6 D6 E6' ~ B5 G#5", "A5' ~ E5 . B5 . G#5 ."]
    CB = 'D | Dm6 | A/C# | F#7 | Bm | E7 | A/E | A'
    form = [(0, 'A | C#m/G# | F#m | A/E | D | A/C# | Bm | E', A), (8, CB, B), (16, 'F#m | C#m | D | A | Bm | C#7 | D | E7', M), (24, 'A | C#m/G# | F#m | A/E | D | A/C# | Bm | E', A2), (32, CB, B), (40, 'A | D | A | E | F#m | D | Bm E | A E7', T)]
    G = glk(1., .9); H = ('harp', 'lead_h', 0, 1, 99, dict(layers=[.45], pan=.1, rel=.3, ring=1.)); BELL = ['7.4.6.4.7.4.6.4.']
    def base(s, p, after, rows): p.pedal(.52); p.bass(rows, after); p.drums(dict(slb=s.BELL, tri=['8...............', '................']))
    def a(s, p):
        p.lead([s.G, P1, s.H]); s.base(p, 'D', ['1~~~1~5~', '1~~~1~5a']); p.pluck('uke', ['10213231', '10312132'], .82); p.strum('high', ['D.......D.u.....', 'D.......D.....u.'], .92); p.pluck('gtr', ['0213', '0231'], .7); p.arp('harp', 'harp', ['..1.3.5...1.3.5.'], 57, .5, 1.5, -.3, layers=[.55], rel=.3); p.pad(.75)
        p.drums(dict(kick=['8.........6.....'], stick=['....6.......6...'], hat=['6.4.5.4.6.4.5.4.']), z=7); p.drums(dict(kick=['8.......7.......'], snr=['....5...5...6.66'], tomH=['..............5.']), a=7); p.S.drum('crash', 0, .4); p.rise(32); p.run('harp', 'harp', 32, [64, 68, 71, 76, 80, 83, 88, 92], .125, .45, layers=[.55])
    def b(s, p, deco=False):
        p.lead([s.G, P1, P8, s.H, Z1, Z8]); p.legato(.8, up=-12, kit='vla', pan=.15); s.base(p, 'A' if deco else 'F#m', ['1~~11~5a', '1~~18~5a']); p.strum('uke', ['D...D.u...u.D.u.', 'D.u.D.u...u.D.uu'], 1.06); p.strum('high', ['D...D.u.D.u.D.u.', 'D.u.D.u...u.D.u.']); p.strum('low', ['D.....D.D...D...'], .92); p.pad(1.); p.counter(1., octave=.5 if deco else 0)
        p.arp('harp', 'harp', ['0123432101234321', '0213243502132435'], 64, .52, 1.4, -.3, layers=[.55], rel=.25); p.drums(dict(kick=['9.....6.9.......', '9.....6.9.....6.'], snr=['....8.......8...', '....8.......8..3'], rim=['....4.......4...'], hat=['7.5.7.5.7.5.7.5.'], tamb=['....7.......7...'], shk=['5364536453645364']), z=7)
        p.drums(dict(kick=['9.....6.8...8...'], snr=['....8...6...7.66'], hat=['7.5.7.5.........'], tomL=['.............5..'], tamb=['....7.......7...']), a=7); p.S.drum('crash', 0, .75); p.S.drum('crash', 16, .5)
        if deco: p.arp('glk', 'spark', ['............0123', '........3.2.1.0.'], 88, .5, .8, .45, alt=0, layers=[.3], rel=.25); p.drums(dict(tri=['....6...6...6...']))
    def b2(s, p): s.b(p, True)
    def m(s, p):
        p.lead([s.H, P1, Z1, glk(.6, 1.)]); p.legato(.75, kit='vln'); s.base(p, 'A', ['1~~~5~~a', '1~~15~8a']); p.strum('uke', ['D.......D.du....', 'D...D.u.D.......']); p.strum('high', ['D.......D.......', 'D.....u.D.......'], .92); p.pluck('gtr', ['02132423', '02314232'], .78); p.pad(1.); p.counter(.8, step=4); p.arp('harp', 'harp', ['0.2.1.3.2.4.3.5.', '0.1.2.3.4.3.2.1.'], 57, .55, 1.6, -.3, layers=[.55], rel=.3)
        p.drums(dict(kick=['8.......7.....5.'], stick=['....7.......7...'], hat=['6.4.5.4.6.4.5.4.'], shk=['4253425342534253']), z=7); p.drums(dict(kick=['8...7...8...7...'], snr=['....5...5.5.6666'], tomL=['..............5.']), a=7); p.S.drum('crash', 0, .45); p.rise(32, .8)
    def a2(s, p):
        p.lead([s.G, P1, s.H, Z1]); s.base(p, 'D', ['1~~1~~5~', '1~~11~5a']); p.strum('uke', ['D...D.u...u.D...', 'D...D.u.D.u.....']); p.strum('high', ['D.....u.D...D.u.'], .92); p.pluck('gtr', ['02132423', '02314232'], .74); p.pad(.85); p.counter(.75); p.arp('harp', 'harp', ['..1.3.5...1.3.5.', '..1.3.5.4.3.2.1.'], 57, .5, 1.5, -.3, layers=[.55], rel=.3)
        p.drums(dict(kick=['8.....5.8.......'], snr=['....6.......6...'], hat=['7.4.6.4.7.4.6.4.'], shk=['5253525352535253']), z=7); p.drums(dict(kick=['8.......7.......'], snr=['....6...5...6.66'], tomH=['..............6.']), a=7); p.S.drum('crash', 0, .5); p.rise(32); p.run('harp', 'harp', 32, [64, 68, 71, 76, 80, 83, 88, 92], .125, .45, layers=[.55])
    def t(s, p):
        p.lead([s.G, P1, s.H, Z1, K1]); s.base(p, 'A', ['1~~11~5a']); p.strum('uke', ['D...D.u...u.D.u.', 'D...D.u.D.u.D...']); p.strum('high', ['D.....u.D...D.u.'], .92); p.strum('low', ['D.......D.......'], .85); p.pad(.85); p.counter(.8); p.arp('harp', 'harp', ['0.1.2.3.4.3.2.1.'], 57, .5, 1.5, -.3, layers=[.55], rel=.3)
        p.drums(dict(kick=['8.....5.8.......'], snr=['....7.......7...'], hat=['7.4.6.4.7.4.6.4.'], tamb=['....5.......5...'], shk=['5253525352535253']), z=7); p.drums(dict(kick=['8.......7.......'], snr=['....6.....5.6.66'], tomL=['.............6..']), a=7); p.S.drum('crash', 0, .5)
    def hot_part(s, p, big):
        s.hot_common(p, big, ['D...D.u.D.u.D.u.', 'D.u.D.u...u.D.uu'], tamb='4...8.5.4...8.5.'); p.arp('glk', 'h_glk', ['.0.1.2.3.4.3.2.1'] if big else ['................', '.0.1.2.3.2.1.0.1'], 88, .5, .8, .35, alt=0, layers=[.3], rel=.25); p.arp('harp', 'h_hrp', ['0246420202464202'], 69, .5, 1.2, -.3, layers=[.55], rel=.2)
        for b in range(p.bars * 8): p.S.perc(r'^Sleighbells_Hit|^sleighbell2_hit_2|^slb_sleighbell2_hit', 'h_bel', b / 2, .8 if b % 2 == 0 else .55, pan=.4, jit=3, dur=.5)

SONGS = dict(title=Title, town=Town, festival=Festival, snow=Snow)
