# ボス戦の曲（どのボスでも共通）。48 小節のくり返し。2 つの見本からユーザーが選んだ「かけまわる対決」の 12 小節が、そのまま 1〜12 小節目に入る（乱数の種も同じなので、演奏の揺れまで同じ）
# みくちゃんの節（ソ・ラ・ド・ソ）は、前ふりで「ソ・ラ♭・ド・ソ」とあやしく曲げて出し、サビで元の明るい形にもどす
from songs_trip import *

class BossPart(TripPart):
    def riff(self, lines, v=.85, a=0, bass=True, up=.6):
        """低い決めのフレーズ。ギター（オクターブ上も重ねる）・エレキベース・ピアノが同じ節を弾く"""
        S = self.S
        for e in read(lines, .8):
            n, m, l = e['n'] + a * 4, e['m'], max(e['l'], e['d'] * .8); w = v * (1.06 if n % 2 == 0 else .94 if n % 1 else 1) * (1 + S.rng.normal(0, .03))
            S.note('gta', 'riff_g', n, m, l, w, alt=1, layers=[.3, .5, .7], pan=-.35, late=3, jit=2, rel=.05)
            S.note('gta', 'riff_g', n, m + 12, l, w * up, alt=1, layers=[.34, .58, .8], pan=.4, late=5, jit=2, rel=.05)
            S.note('JHPiano', 'riff_p', n, m if m >= 43 else m + 12, l, w, rel=.06, layers=[.45, .7], late=1, jit=1.5, pan=.05)
            if bass: S.note('ebs', 'bass', n, m - 12, l, w, late=3, jit=2, rel=.05, pan=0)
    def tremolo(self, lines, v=.6, a=0, pan=.3):
        """ギターの単音を 16 分で細かくはじき続ける"""
        for e in read(lines):
            k = round(e['d'] * 4)
            for i in range(k): self.S.note('gta', 'trem', a * 4 + e['n'] + i / 4, e['m'], .24, v * (1.1 if i == 0 else .86 if i % 2 else .96) * (1 + .12 * i / k), alt=1, layers=[.34, .58, .8], pan=pan, late=2, jit=3, rel=.05, fin=.005, lp=7500)

# ---------------------------------------------------------------------------
# ボス「かけまわる対決」: 152・イ短調・はねない。ギターとウクレレが「ジャンジャカ ジャンジャカ」と走り、低い弦の決めのフレーズが追いかけてくる
#   1-4 前ふり / 5-8 追いかけっこ / 9-16 サビ / 17-24 追いかけっこの2 / 25-32 ボスの低い声と、みくちゃんの返事 / 33-40 サビ（飾りつき） / 41-48 頭へもどる
# ---------------------------------------------------------------------------
class Boss(Song):
    bpm, swing, seed, leg, ref = 152, .5, 1000, .62, (8, 12)
    gain = [(0, 0)]
    # mix.py の表に無い 3 つの音。並びは mix.py の T と同じ。音量は、見本と同じ釣り合いになる値
    voices = {'riff_g': (-20.5, 75, 0, [(260, -3, .9), (3000, 2.5, .7)], -15, .8), 'riff_p': (-24.8, 80, 0, [(300, -3, .9), (3000, 2, .7)], -15, .7), 'trem': (-22.5, 220, 0, [(420, -2, 1), (3500, 1.5, .7)], -9, .9)}
    mix = dict(lead_p=-19.5, lead_x=-25, lead_z=-25.5, lead_g=-31, uke=-20, gtrR=-22.5, gtrL=-23, kick=-21, snare=-20.5, tom=-24.5, str_ld=-26, lead_t=-18.4)
    how = ['i', 'a', 'b', 'e', 'a2', 'm', 'b2', 'e2', 't']; big = [0, 0, 1, 1, 0, 0, 1, 1, 0]
    I = ["A2 A2 C3 A2 D#3 D3 C3 A2", "A2 A2 C3 A2 G3 E3 D#3 E3"]
    IM = [". . . . . . . .", ". . . . . . . .", "E5 F5 A5' ~ E5 . . .", "E5 F5 A5' . B5 . G#5 ."]
    A = ["A5 . A5 C6' . B5 A5 E5", "F5 . A5 C6' . A5 F5 .", "D6' . D6 C6 . A5 F5 A5", "G#5 B5 D6' . E6 . E6 ."]
    B = ["G5 A5 C6' ~ G5 . B5 C6", "D6' ~ . G5 D6 . B5 D6", "E6' . C6 A5 F6' . E6 C6", "B5 . D6 . E6' . G#5 B5"]
    E = ["A5 C6 E6' ~ D6 . B5 D6", "C6' ~ A5 F5 E5 . G5 C6", "D6 F6' . D6 E6 . D6 B5", "C6' . B5 . A5' ~ . ."]
    A2 = ["A5 . A5 C6' . B5 A5 E5", "F5 . A5 C6' . D6 C6 A5", "B5 . D6 G5' . B5 D6 .", "E6' . C6 G5 . C6 . .", "F6' . D6 A5 . D6 F6 .", "E6' . C6 A5 . C6 E6 .", "D#6 . B5 F#5' . B5 D#6 .", "E6 . D6 . B5' . G#5 ."]
    M = [". . . . . . . .", "E5 F5 A5' . E5 . . .", ". . . . . . . .", "A5 A#5 D6' . A5 . . .", "E5 F5 A5' ~ C6 . B5 A5", "F5 A5 C6' ~ F6 . E6 C6", "D#6' . B5 . F#5 . B5 D#6", "E6 . E6 E6 E6' . G#5 B5"]
    T = ["A5 C6 F6' ~ C6 . A5 C6", "B5 D6 G5' ~ D6 . B5 D6", "C6 E6 A5' ~ E6 . C6 E6", "C6 . A5 . E5' . G5 .", "F5 A5 C6' . A5 F5 . A5", "D6 . A5 D6 F6' . D6 .", "D#6 B5 D#6' . F#5 . A5 B5", "E6' . B5 . G#5 . . ."]
    LOW = dict(Am="A2 ~ . A2 C3 A2 G2 A2", F="F2 ~ . F2 A2 F2 E2 F2", G="G2 ~ . G2 B2 G2 F2 G2", C="C3 ~ . C3 E3 C3 B2 C3", Dm="D3 ~ . D3 F3 D3 C3 D3", E7="E3 ~ . E3 G#3 E3 B2 G#2", B7="B2 ~ . B2 D#3 B2 A2 B2")
    CB, CE = 'C | G/B | Am F | E7', 'Am G | F C/E | Dm E7 | Am'
    form = [(0, 'Am | Am | Am | Am E7', IM), (4, 'Am | F | Dm | E7', A), (8, CB, B), (12, CE, E), (16, 'Am | F | G | C | Dm | Am/E | B7 | E7', A2), (24, 'Am | Am | Dm | Dm | Am | F | B7 | E7', M), (32, CB, B), (36, CE, E), (40, 'F | G | Am | Am/G | F | Dm | B7 | E7', T)]
    G1, G2 = 'D.duD.duD.duD.du', 'D.duD.duD.uDuDuD' # ジャンジャカ
    def parts(s, S): return [BossPart(S, a, c, m, s.seed + i, s.leg) for i, (a, c, m) in enumerate(s.form)]
    def low(s, names): return [s.LOW[k] for k in names.split()]
    def i(s, p):
        p.riff(s.I + [s.I[0], "A2 A2 C3 A2 E3 B2 G#2 B2"]); p.tremolo(["E5 F5 A5 ~ ~ ~ E5 ~", "E5 F5 A5 ~ B5 ~ G#5 ~"], a=2); p.lead([P1, XY, Z1])
        p.strum('low', [s.G1], .72, short=.2, a=0); p.strum('uke', [s.G1, s.G2], .95, a=1); p.strum('high', ['D...D...D...D.du'], .85, a=2); p.pad(.8, 2)
        p.drums(dict(kick=['9...8...9...8...'], tomL=['8.558.558.558.55', '8.558.558.55....'], tomH=['................', '............7.77'], hat=['6.4.6.4.6.4.6.4.'], shk=SHK), z=2)
        p.drums(dict(kick=['9...8...9...8...'], snr=['....7.......7...', '....7.....6.7.77'], tomL=['8.55..558.55..55', '8.55..55........'], hat=['7.5.7.5.7.5.7.5.'], shk=SHK), a=2); p.S.drum('crash', 0, .75); p.S.drum('crash', 8, .55); p.rise(16)
    def a(s, p):
        p.lead([P1, P8, G1, XY, Z1]); p.riff(["A2 ~ . A2 C3 A2 G2 A2", "F2 ~ . F2 A2 F2 E2 F2", "D3 ~ . D3 F3 D3 C3 D3", "E3 ~ . E3 G#3 E3 B2 G#2"], .76, bass=False, up=.4); p.bass(['1111115a', '1111118a'], 'C')
        p.strum('uke', [s.G1, s.G2]); p.strum('high', ['D.duD.u.D.duD.u.'], .88); p.strum('low', [s.G1], .72, short=.2); p.pad(.9)
        p.drums(dict(kick=['9...7.5.9...7...'], snr=['....8.......8...', '....8.......8..4'], hat=['7.5.7.5.7.5.7.5.'], shk=SHK, tamb=['....6.......6...']), z=3)
        p.drums(dict(kick=['9...7...9...9...'], snr=['....8...6.6.7777'], tomH=['..........6.66..'], tomL=['..............77'], shk=SHK), a=3); p.S.drum('crash', 0, .7); p.rise(16)
    def b(s, p, after='Am', deco=False):
        p.lead([P1, P8, XY, Z1, Z8, glk(.9)]); p.legato(.95); p.bass(['11811815', '1181185a'], after); p.pedal(.5)
        p.strum('uke', [s.G2, 'D.duDuduD.duDudu'], 1.08); p.strum('high', [s.G1, s.G2]); p.strum('low', ['D.....D.D.D.D...'], .95); p.pad(1.); p.counter(1., octave=.45)
        p.drums(dict(kick=['9...7.6.9..67...'], snr=['....8.......8...', '....8.......8..4'], rim=['....5.......5...'], ohat=['..6...6...6...6.'], hat=['7...7...7...7...'], shk=SHK, tamb=['....8.......8...', '....8.......8.5.']), z=3)
        p.drums(dict(kick=['9...7...9...9...'], snr=['....8...7.7.7788'], tomH=['......6.6...66..'], tomL=['..........7...77'], shk=SHK, tamb=['....8.......8...']), a=3); p.S.drum('crash', 0, .85); p.S.drum('crash', 8, .55); p.rise(16)
        if deco: p.arp('glk', 'spark', ['............0123', '........3.2.1.0.'], 86, .5, .6, .45, alt=0, layers=[.3], rel=.2); p.arp('mar', 'mar', ['0121012101210121', '1232123212321232'], 60, .5, .3, .45, alt=0)
    def e(s, p, after='Am', deco=False): s.b(p, after, deco)
    def b2(s, p): s.b(p, 'Am', True)
    def e2(s, p): s.e(p, 'F', True)
    def a2(s, p):
        p.lead([P1, P8, G1, XY, Z1, glk(.6)]); p.riff(s.low('Am F G C Dm Am B7 E7'), .76, bass=False, up=.4); p.bass(['1111115a', '1111118a'], 'Am'); p.strum('uke', [s.G1, s.G2]); p.strum('high', ['D.duD.u.D.duD.u.', 'D.u.D.duD.duD.u.'], .9); p.strum('low', [s.G1], .72, short=.2); p.pad(.95); p.counter(.7, step=4)
        p.drums(dict(kick=['9...7.5.9...7...', '9...7.5.9..67...'], snr=['....8.......8...', '....8.......8..4'], hat=['7.5.7.5.7.5.7.5.'], shk=SHK, tamb=['....6.......6...']), z=7)
        p.drums(dict(kick=['9...7...9...9...'], snr=['....8...6.6.7777'], tomH=['..........6.66..'], tomL=['..............77'], hat=['7.5.7.5.........'], shk=SHK), a=7); p.S.drum('crash', 0, .7); p.S.drum('crash', 16, .5)
    def m(s, p):
        """低い声のボスが 1 小節どなると、みくちゃんが高い声で言い返す。後ろの 4 小節でサビへ駆けのぼる"""
        p.riff([s.I[0], "A2 ~ . A2 E3 ~ . .", "D3 D3 F3 D3 G#3 G3 F3 D3", "D3 ~ . D3 A2 ~ . .", *s.low('Am F B7 E7')]); p.lead([P1, P8, XY, Z1, Z8]); p.pad(.95); p.tremolo(["E5 F5 A5 ~ C6 ~ B5 A5", "F5 A5 C6 ~ A5 ~ C6 ~", "D#6 ~ B5 ~ F#5 ~ B5 ~", "B5 ~ ~ ~ G#5 ~ B5 ~"], a=4)
        p.strum('uke', [s.G1, s.G2], .95); p.strum('high', ['D.......D.......', 'D...D.u.D...D.du'], .88, z=4); p.strum('high', [s.G1], .9, a=4); p.strum('low', [s.G1], .72, short=.2)
        p.drums(dict(kick=['9...8...9...8...'], tomL=['8.558.558.558.55', '................'], tomH=['................', '............6.66'], snr=['............6...', '....7.......7...'], hat=['6.4.6.4.6.4.6.4.'], wb=['................', '......7.7.......'], shk=SHK), z=4)
        p.drums(dict(kick=['9...8...9...8...'], snr=['....7.......7...', '....7.......7..5'], tomL=['8.55..558.55..55'], hat=['7.5.7.5.7.5.7.5.'], shk=SHK, tamb=['....6.......6...']), a=4, z=7); p.drums(dict(kick=['9...8...9...9...'], snr=['7...7...7.7.7788'], tomL=['..66..66..66..77'], shk=SHK), a=7); p.S.drum('crash', 0, .65); p.S.drum('crash', 16, .55); p.rise(32)
    def t(s, p):
        p.lead([P1, P8, G1, XY, Z1, glk(.7)]); p.riff(s.low('F G Am Am F Dm B7 E7'), .76, bass=False, up=.4); p.bass(['1111115a', '1111118a'], 'Am'); p.strum('uke', [s.G2, s.G1], 1.02); p.strum('high', [s.G1, 'D.duD.u.D.duD.u.'], .92); p.strum('low', [s.G1], .75, short=.2); p.pad(.95); p.counter(.85, step=4); p.legato(.55, up=-12, kit='vla', pan=.15)
        p.drums(dict(kick=['9...7.6.9...7...', '9...7.6.9..67...'], snr=['....8.......8...', '....8.......8..4'], hat=['7...7...7...7...'], ohat=['..4...4...4...4.'], shk=SHK, tamb=['....7.......7...']), z=7)
        p.drums(dict(kick=['9...8...9...9...'], snr=['....8...7.7.7777'], tomH=['......6.6...66..'], tomL=['..........7...77'], hat=['7...7...........'], shk=SHK), a=7); p.S.drum('crash', 0, .75); p.S.drum('crash', 16, .5); p.rise(32)
    def hot_part(s, p, big):
        s.hot_common(p, big, [s.G2, s.G1], tamb='5.488.485.488.48', kick='8...8...8...8...'); p.arp('xyl', 'h_xyl', ['0121012321012123'] if big else ['0.1.2.1.0.1.2.1.'], 76, .5, .3, -.35, alt=0, layers=[.4]); p.arp('glk', 'h_glk', ['.0.1.2.3.2.1.3.2'] if big else ['............0123'], 86, .5, .6, .35, alt=0, layers=[.3], rel=.2)
        p.drums(dict(tomH=['....5.55....5.55'], tomL=['..5.......5.....']), g=.9)

BOSS = dict(boss=Boss)
