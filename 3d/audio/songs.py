"""5 つの曲。作曲・編曲はすべてこのゲームのためのオリジナル。

どの曲にも「みくちゃん」のテーマ (ソ・ラ・ド・ソ の 4 つの音) が、調と楽器を変えて出てくる。
譜面は 1 行 = 1 小節。8 分音符 8 つを、音名・「~」(のばす)・「-」(休み) で書く。
"""
import numpy as np

import band
from engine import SR, Mix, master, midi

QUAL = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "M7": (0, 4, 7, 11), "6": (0, 4, 7, 9), "sus4": (0, 5, 7), "5": (0, 7)}


def chord(name):
    root = name[:2] if len(name) > 1 and name[1] in "#b" else name[:1]
    r = midi(root + "4") % 12
    return r, [(r + i) % 12 for i in QUAL[name[len(root):]]]


def voicing(pcs, lo, count):
    """lo から上へ、和音の音を順に count 個ならべる。"""
    out, p = [], lo
    while len(out) < count:
        if p % 12 in pcs:
            out.append(p)
        p += 1
    return out


def near(pc, lo):
    return lo + (pc - lo) % 12


class Song:
    def __init__(self, bpm, bars, swing=0.0, seed=1, feel=0.006):
        """bars: [(和音 1 つか 2 つ, メロディ)]"""
        self.bpm, self.swing, self.feel = bpm, swing, feel
        self.beat = 60 / bpm
        self.bars = bars
        self.length = len(bars) * 4 * self.beat
        self.mix = Mix(self.length, seed=seed)
        self.hot = Mix(self.length, seed=seed + 100)  # 盛り上がりだけ重ねる別トラック
        self.rng = np.random.default_rng(seed + 7)

    def time(self, bar, e):
        """小節 bar の 8 分音符 e (小数も可) の時刻。スイングは裏拍を遅らせる。"""
        whole = int(np.floor(e / 2))
        rest = e / 2 - whole
        rest = rest + self.swing * (rest * 2 if rest <= 0.5 else (1 - rest) * 2) / 2
        return (bar * 4 + whole + rest) * self.beat

    def chord_at(self, bar, e=0):
        c = self.bars[bar][0].split(",")
        return chord(c[0] if e < 4 or len(c) == 1 else c[1])

    def hit(self, inst, kind, bar, e, v=0.7, hot=False, semis=0.0, dur=None, gain=1.0):
        i = band.get(inst)
        v = float(np.clip(v + self.rng.normal(0, 0.05), 0.1, 1))
        at = self.time(bar, e) + self.rng.normal(0, self.feel)
        m = self.hot if hot else self.mix
        m.put(i.play(kind, v, self.rng, semis, dur), at, i, gain)

    def note(self, inst, p, bar, e, dur, v=0.7, gain=1.0, hot=False, lag=0.0, **kw):
        i = band.get(inst)
        v = float(np.clip(v + self.rng.normal(0, 0.05), 0.1, 1))
        at = self.time(bar, e) + self.rng.normal(0, self.feel) + lag
        sec = self.time(bar, e + dur) - self.time(bar, e)
        m = self.hot if hot else self.mix
        m.put(i.play(p, sec, v, self.rng, **kw), at, i, gain)

    def melody(self, inst, bars, shift=0, v=0.75, gain=1.0, staccato=None, harmony=None, hold=1.0, legato=False, grace=False, lag=0.0):
        """メロディを弾く。短い音は staccato の楽器に持ちかえ、フレーズの山を少し強くする。"""
        for b in bars:
            tokens = self.bars[b][1].split()
            unit = 8 / len(tokens)
            prev_end = -1
            for i, tok in enumerate(tokens):
                if tok in "~-":
                    continue
                n = 1
                while i + n < len(tokens) and tokens[i + n] == "~":
                    n += 1
                p = midi(tok) + shift
                if harmony:
                    p = self.under(p, b, i * unit, harmony)
                e, d = i * unit, n * unit
                accent = 0.09 if e % 4 == 0 else 0.0 if e % 2 == 0 else -0.08
                swell = 0.06 * np.sin(np.pi * ((b % 4) * 8 + e) / 32)
                use = staccato if staccato and d <= 1 else inst
                kw = {}
                if legato and use == inst and prev_end == i:
                    kw = {"skip": 0.05, "attack": 0.045}
                vel = v + accent + swell
                if grace and d >= 2 and e % 4 == 0:
                    self.note(staccato or inst, p + 2, b, e, 0.2, vel - 0.2, gain * 0.7, lag=lag - 0.055)
                self.note(use, p, b, e, d * hold, vel, gain, lag=lag, **kw)
                prev_end = i + n

    def under(self, p, bar, e, steps):
        """メロディの下 (steps < 0) か上の、和音に合う音。"""
        _, pcs = self.chord_at(bar, e)
        q, left = p, abs(steps)
        while left:
            q += 1 if steps > 0 else -1
            if q % 12 in pcs and abs(q - p) >= 3:
                left -= 1
        return q

    def finish(self, room=1.5, bright=5200, level=-17.0):
        a = self.mix.render(room, bright)
        b = self.hot.render(room, bright)
        x = master(a, level)
        g = np.sqrt((x ** 2).mean() / (a ** 2).mean())
        hot = b * g
        peak = np.abs(hot).max()
        return x, hot * min(1, 0.8 / peak)


def rows(text):
    out = []
    for r in text.strip().split("\n"):
        c, m = r.split("|")
        m = m.strip()
        assert len(m.split()) in (8, 16), r
        out.append((c.strip(), m))
    return out


def fever(s, claps=(2, 6), jingle="tamb"):
    """にじスターや高速のときに重なる、手拍子とタンバリンと大きな太鼓。"""
    for b in range(len(s.bars)):
        for e in range(8):
            s.hit(jingle, "x" if e % 4 == 2 else "sh", b, e, 0.8 if e % 2 else 0.55, hot=True)
        for e in claps:
            s.hit("clap", "x", b, e, 0.9, hot=True)
            s.hit("clap", "x", b, e, 0.7, hot=True, semis=-1.5)
        for e in (0, 2, 4, 6):
            s.hit("kick", "x", b, e, 0.75, hot=True, gain=0.8)
        if b % 8 == 7:
            for e in np.arange(4, 8, 0.5):
                s.hit("snare", "x", b, e, 0.4 + 0.07 * (e - 4) * 2, hot=True)
        if b % 8 == 0:
            s.hit("cym", "x", b, 0, 0.85, hot=True)


# ---------------------------------------------------------------------------
# タイトル: ひだまりの部屋 (カリンバ・オカリナ・弦のつまびき)
# ---------------------------------------------------------------------------

def title():
    A = rows("""
        F   | C5 D5 F5 ~ C5 ~ A4 ~
        Dm  | D5 ~ F5 ~ A5 ~ ~ ~
        Bb  | G5 F5 D5 ~ F5 ~ D5 ~
        C   | C5 ~ ~ ~ - - C5 C5
        F   | C5 D5 F5 ~ C5 ~ F5 ~
        Dm  | A5 ~ G5 F5 A5 ~ ~ ~
        Bb,C | A#5 A5 G5 ~ F5 G5 E5 ~
        F   | F5 ~ ~ ~ ~ ~ - -""")
    B = rows("""
        Bb  | D6 ~ C6 ~ A#5 ~ A5 ~
        F   | C6 ~ ~ A5 F5 ~ ~ ~
        Gm  | A#5 ~ A5 ~ G5 ~ F5 ~
        C   | G5 ~ ~ E5 C5 ~ ~ ~
        Bb  | D6 ~ C6 ~ A#5 ~ D6 ~
        Am  | C6 ~ ~ A5 E5 ~ ~ ~
        Gm  | G5 A5 A#5 ~ D6 ~ C6 A#5
        C7  | C6 ~ ~ ~ G5 ~ E5 ~""")
    s = Song(102, A + B + A, swing=0.12, seed=11, feel=0.007)
    s.melody("kalimba", range(0, 8), v=0.8, gain=1.15)
    s.melody("ocarina", range(8, 16), v=0.75, gain=0.55, legato=True, hold=0.98)
    s.melody("kalimba", range(16, 24), v=0.8, gain=1.05)
    s.melody("altorec", range(16, 24), v=0.7, gain=0.34, legato=True, hold=0.97)
    s.melody("glock", range(20, 24), shift=12, v=0.4, gain=0.5)
    for b in range(24):
        for h, e0 in ((0, 0), (1, 4)):
            r, pcs = s.chord_at(b, e0)
            s.note("bass", near(r if h == 0 else pcs[2] if len(s.bars[b][0].split(",")) == 1 else r, 41 if h == 0 else 40), b, e0, 3, 0.75, 0.85)
        # ポロンポロンと分けて弾く
        for e, k in ((0, 0), (1, 2), (2, 1), (3, 3), (4, 0), (5, 2), (6, 1), (7, 3)):
            _, pcs = s.chord_at(b, e)
            v4 = voicing(pcs, 57, 4)
            s.note("strum", v4[k], b, e, 2, 0.42 + (0.12 if e % 4 == 0 else 0), 0.62)
        if b >= 8:
            for e in (0, 4):
                _, pcs = s.chord_at(b, e)
                for j, p in enumerate(voicing(pcs, 65, 3)):
                    s.note("harp" if b < 16 else "vlapizz", p, b, e, 3, 0.45, 0.5, lag=j * 0.03)
        for e in range(8):
            s.hit("shaker", "d" if e % 2 == 0 else "u", b, e, 0.5 if e % 4 == 2 else 0.34)
        if b >= 4:
            s.hit("cajon", "b", b, 0, 0.55); s.hit("cajon", "s", b, 2, 0.4); s.hit("cajon", "b", b, 5, 0.4); s.hit("cajon", "s", b, 6, 0.45)
        if b % 8 == 7:
            s.hit("tri", "x", b, 4, 0.4)
    s.hit("wind", "up", 7, 5, 0.35); s.hit("wind", "up", 15, 5, 0.4)
    fever(s)
    return s.finish(1.3, level=-18.5)


# ---------------------------------------------------------------------------
# なみうちビーチ: カリプソ (マリンバ・フルート・ボンゴとコンガ)
# ---------------------------------------------------------------------------

def beach():
    A = rows("""
        C   | G4 A4 C5 G4 - E5 D5 C5
        C   | E5 - D5 C5 - A4 G4 -
        F   | A4 C5 F5 C5 - A5 G5 F5
        G   | G5 - F5 D5 - B4 G4 -
        C   | G4 A4 C5 G4 - E5 D5 C5
        Am  | E5 - G5 E5 - C5 A4 -
        Dm,G | F5 E5 D5 A4 - D5 F5 D5
        C   | E5 - D5 B4 C5 - - -""")
    B = rows("""
        F   | A5 ~ ~ G5 F5 - A5 -
        C   | G5 ~ ~ E5 C5 - - -
        F   | A5 ~ ~ G5 F5 - A5 C6
        C   | G5 ~ ~ ~ - - E5 F5
        F   | A5 - G5 F5 - A5 C6 -
        Em  | B5 - G5 E5 - G5 B5 -
        Dm  | A5 - F5 D5 - F5 A5 F5
        G7  | G5 - D5 G5 B5 - - -""")
    s = Song(128, A + A + B + A, seed=21)
    s.melody("marimba", range(0, 16), v=0.82, gain=1.05)
    s.melody("marimba", range(8, 16), v=0.62, gain=0.7, harmony=-1)
    s.melody("flute", range(16, 24), v=0.8, gain=0.85, staccato="flutestac", legato=True, hold=0.95)
    s.melody("marimba", range(24, 32), v=0.85, gain=1.0)
    s.melody("flute", range(24, 32), shift=12, v=0.7, gain=0.34, staccato="flutestac", hold=0.9)
    s.melody("xylo", range(28, 32), shift=12, v=0.5, gain=0.5)
    for b in range(32):
        for e, w in ((0, 0), (3, 2), (4, 0), (6, 2), (7, 0)):
            r, pcs = s.chord_at(b, e)
            s.note("bass", near(pcs[w], 36 if w == 0 else 38), b, e, 1.2 if e in (3, 6, 7) else 2.4, 0.8 if e in (0, 4) else 0.6, 0.95)
        # ジャカジャカ (上下に弦をなでる時間差)
        for e, up in ((1, 0), (2, 0), (3, 1), (5, 1), (6, 0), (7, 1)):
            _, pcs = s.chord_at(b, e)
            v4 = voicing(pcs, 60, 4)
            for j, p in enumerate(v4[::-1] if up else v4):
                s.note("strum", p, b, e, 0.9, 0.62 if e in (2, 6) else 0.42, 0.42, lag=j * 0.011, bend=None)
        if 16 <= b < 24:
            for e in (0, 1.5, 3, 4, 5.5, 7):
                _, pcs = s.chord_at(b, e)
                v3 = voicing(pcs, 64, 3)
                s.note("marimba", v3[int(e * 2) % 3], b, e, 1, 0.45, 0.6)
        for e, k, v in ((0, "o", .7), (1.5, "m", .35), (2, "t", .6), (3, "o", .5), (4, "m", .4), (5, "o", .55), (6, "t", .7), (7, "o", .75), (7.5, "o", .5)):
            s.hit("conga", k, b, e, v, gain=0.8)
        for e, k, v in ((0, "h", .6), (1, "hm", .3), (2, "h", .4), (3, "hm", .35), (3.5, "h", .5), (4, "l", .7), (5, "hm", .3), (6, "h", .6), (7, "hm", .4)):
            if b >= 8:
                s.hit("bongo", k, b, e, v)
        for i in range(16):
            s.hit("shaker", "d" if i % 2 == 0 else "u", b, i / 2, 0.55 if i % 4 == 2 else 0.3)
        # 3-2 クラーベ
        for e in ((0, 3, 6) if b % 2 == 0 else (2, 4)):
            s.hit("clave", "x", b, e, 0.55)
        s.hit("kick", "p", b, 0, 0.55); s.hit("kick", "p", b, 4, 0.5)
        if b % 8 == 7:
            for e in (5, 5.5, 6, 6.5, 7, 7.5):
                s.hit("bongo", "h" if e < 6.5 else "l", b, e, 0.55 + e * 0.04)
        if b % 8 == 0 and b:
            s.hit("cym", "p", b, 0, 0.55)
    fever(s)
    return s.finish(1.2, level=-17)


# ---------------------------------------------------------------------------
# にぎやかタウン: 商店街のスイング (ピアノ・クラリネット・トランペット)
# ---------------------------------------------------------------------------

def town():
    A = rows("""
        G   | D5 E5 G5 D5 ~ B4 D5 ~
        E7  | G#4 B4 E5 ~ D5 B4 G#4 ~
        A7  | A4 C#5 E5 G5 ~ E5 C#5 ~
        D7  | F#5 E5 D5 C5 A4 ~ - -
        G   | D5 E5 G5 D5 ~ B4 D5 ~
        E7  | E5 G#5 B5 ~ A5 G#5 E5 ~
        A7,D7 | G5 E5 C#5 E5 D5 C5 A4 F#4
        G   | G4 B4 D5 ~ G5 ~ - -""")
    B = rows("""
        C   | E5 ~ E5 F5 F#5 ~ G5 ~
        C   | E5 ~ G5 E5 ~ C5 E5 ~
        G   | D5 ~ G5 D5 ~ B4 D5 ~
        E7  | E5 ~ D5 B4 G#4 ~ B4 ~
        A7  | C#5 ~ E5 G5 ~ ~ E5 C#5
        A7  | E5 G5 A5 G5 E5 ~ C#5 ~
        D7  | F#5 ~ A5 ~ C6 ~ A5 ~
        D7  | F#5 D5 E5 F#5 A5 ~ - -""")
    s = Song(138, A + A + B + A, swing=0.24, seed=31)
    s.melody("clarinet", range(0, 8), v=0.75, gain=0.62, staccato="clarstac", hold=0.9, legato=True)
    s.melody("clarinet", range(8, 16), v=0.75, gain=0.6, staccato="clarstac", hold=0.9, legato=True)
    s.melody("xylo", range(8, 16), shift=12, v=0.55, gain=0.55)
    s.melody("trumpet", range(16, 24), v=0.7, gain=0.55, staccato="trumpstac", hold=0.88, legato=True)
    s.melody("flute", range(24, 32), shift=12, v=0.7, gain=0.45, staccato="flutestac", hold=0.88, legato=True)
    s.melody("trumpet", range(24, 32), v=0.72, gain=0.5, staccato="trumpstac", hold=0.85)
    for b in range(32):
        for e in (0, 4):
            r, pcs = s.chord_at(b, e)
            low = near(r if e == 0 or len(s.bars[b][0].split(",")) > 1 else pcs[2], 31)
            s.note("bass", low, b, e, 2.2, 0.8, 0.72)
            s.note("piano", low + 12, b, e, 1.4, 0.6, 0.55)
        # 歩くベース (後半)
        if b >= 16:
            for e in (2, 6):
                r, pcs = s.chord_at(b, e)
                s.note("bass", near(pcs[1 if e == 2 else -1], 34), b, e, 1.8, 0.62, 0.68)
        for e in (2, 6):
            _, pcs = s.chord_at(b, e)
            for p in voicing(pcs, 55, 4):
                s.note("piano", p, b, e, 0.8, 0.55, 0.42, lag=s.rng.uniform(0, 0.008))
        if b % 4 == 3:
            _, pcs = s.chord_at(b, 5)
            for e in (5, 7):
                for p in voicing(pcs, 62, 3):
                    s.note("piano", p, b, e, 0.6, 0.5, 0.4)
        if 16 <= b < 24:
            for e in (3, 7):
                _, pcs = s.chord_at(b, e)
                for j, p in enumerate(voicing(pcs, 57, 2)):
                    s.note("bonestac" if j == 0 else "clarstac", p, b, e, 0.7, 0.6, 0.36)
        for e, k, v in ((0, "c", .5), (2, "c", .7), (3, "c", .45), (4, "c", .5), (6, "c", .7), (7, "c", .45)):
            s.hit("hat", k, b, e, v)
        s.hit("hat", "foot", b, 2, 0.4); s.hit("hat", "foot", b, 6, 0.4)
        s.hit("kick", "p", b, 0, 0.7); s.hit("kick", "p", b, 4, 0.65)
        s.hit("snare", "x", b, 2, 0.42); s.hit("snare", "x", b, 6, 0.5)
        for e in (3, 5, 7):
            if s.rng.random() < 0.5:
                s.hit("snare", "g", b, e, 0.3)
        if b % 8 == 7:
            for e in (4, 5, 5.5, 6, 7, 7.5):
                s.hit("snare", "x", b, e, 0.45 + 0.04 * e)
            s.hit("wood", "x", b, 6, 0.6); s.hit("wood", "x", b, 7, 0.6)
        if b % 8 == 0 and b:
            s.hit("cym", "p", b, 0, 0.6)
    fever(s)
    return s.finish(1.0, level=-17)


# ---------------------------------------------------------------------------
# よるの おまつり: 笛と太鼓 (たて笛・箏に似た弦・大太鼓・鉦・拍子木・手拍子)
# ---------------------------------------------------------------------------

def festival():
    A = rows("""
        A5  | E5 G5 A5 ~ E5 ~ G5 ~
        A5  | A5 ~ G5 E5 D5 E5 - -
        G5  | D5 E5 G5 ~ D5 ~ E5 ~
        A5  | G5 E5 D5 C5 A4 ~ - -
        A5  | E5 G5 A5 ~ C6 ~ A5 ~
        D5  | D6 ~ C6 A5 G5 A5 C6 ~
        G5  | D6 C6 A5 G5 E5 ~ G5 ~
        A5  | A5 - A5 - A5 ~ - -""")
    B = rows("""
        F   | C6 ~ C6 D6 C6 A5 - -
        G   | D6 ~ D6 E6 D6 C6 - -
        Am  | E6 ~ D6 C6 A5 ~ C6 ~
        Em  | D6 C6 A5 G5 E5 ~ - -
        F   | A5 ~ C6 ~ A5 G5 - -
        G   | G5 ~ A5 ~ G5 E5 - -
        D5  | D5 E5 G5 A5 C6 A5 G5 E5
        A5  | A5 - A5 - A5 ~ ~ ~""")
    s = Song(126, A + A + B + A, swing=0.2, seed=41, feel=0.008)
    s.melody("recorder", range(0, 32), shift=0, v=0.8, gain=0.72, staccato="recstac", hold=0.95, legato=True, grace=True)
    s.melody("altorec", range(24, 32), shift=-5 + 5, v=0.7, gain=0.3, hold=0.95, legato=True, lag=0.012)
    s.melody("koto", range(8, 16), shift=-12, v=0.75, gain=0.75, lag=0.006)
    s.melody("koto", range(24, 32), shift=-12, v=0.8, gain=0.8, lag=0.006)
    for b in range(32):
        # 箏ふうの伴奏: 低い音と、かえし
        for e, k in ((0, 0), (2, 2), (3, 3), (4, 1), (6, 2), (7, 4)):
            _, pcs = s.chord_at(b, e)
            v5 = voicing(pcs, 50, 5)
            s.note("koto" if e != 4 else "kotovib", v5[k], b, e, 2, 0.6 if e % 4 == 0 else 0.45, 0.5)
        for e in (0, 4):
            r, pcs = s.chord_at(b, e)
            s.note("bass", near(r, 33), b, e, 2.6, 0.75, 0.8)
        # ドン ドドン カッ カッ
        pat = ((0, "don", .95), (3, "don", .55), (4, "don", .85), (6, "ka", .6), (7, "ka", .5)) if b % 2 == 0 else ((0, "don", .9), (2, "don", .6), (3, "don", .6), (4, "don", .9), (6, "ka", .65))
        for e, k, v in pat:
            s.hit("taiko", k, b, e, v)
        for e, v in ((1, .3), (2, .4), (5, .35), (5.5, .3), (6, .5), (7, .45)):
            s.hit("frame", "s" if e != 6 else "m", b, e, v, gain=0.55)
        # 鉦 (チャンチキ チャンチキ)
        for e, k, v in ((0, "l", .6), (1, "h", .35), (2, "h", .55), (3, "h", .3), (4, "l", .6), (5, "h", .35), (6, "h", .55), (7, "h", .4)):
            s.hit("agogo", k, b, e, v, semis=5, dur=0.22)
        if b % 4 == 3:
            for e in (0, 2, 4):
                s.hit("clap", "x", b, e, 0.75); s.hit("clap", "solo", b, e, 0.6)
        if b % 8 == 7:
            for i in range(8):
                s.hit("taiko", "stick", b, 4 + i / 2, 0.4 + i * 0.07)
        if b % 8 == 0:
            s.hit("clave", "x", b, 0, 0.9, semis=-3, gain=1.6)
            s.hit("handbell", "x", b, 0, 0.5)
    fever(s, claps=(0, 2, 4))
    return s.finish(1.7, level=-17)


# ---------------------------------------------------------------------------
# ゆきの くに: 雪あかり (鉄琴・ハンドチャイム・ハープ・弦楽合奏・そりの鈴)
# ---------------------------------------------------------------------------

def snow():
    A = rows("""
        D   | A4 B4 D5 ~ A4 ~ F#5 ~
        A   | E5 ~ ~ ~ C#5 ~ A4 ~
        Bm  | B4 C#5 D5 ~ F#5 ~ D5 ~
        G   | D5 ~ B4 ~ - - A4 A4
        D   | A4 B4 D5 ~ A5 ~ F#5 ~
        A   | E5 ~ F#5 E5 C#5 ~ ~ ~
        G,A | B4 D5 G5 ~ F#5 E5 C#5 ~
        D   | D5 ~ ~ ~ ~ ~ - -""")
    B = rows("""
        G   | B5 ~ ~ A5 G5 ~ D5 ~
        D   | A5 ~ ~ F#5 D5 ~ ~ ~
        Em  | G5 ~ ~ F#5 E5 ~ B4 ~
        A   | E5 ~ ~ C#5 A4 ~ ~ ~
        G   | B5 ~ ~ A5 G5 ~ B5 ~
        F#m | A5 ~ ~ F#5 C#5 ~ ~ ~
        Em  | G5 F#5 E5 ~ G5 ~ B5 ~
        A7  | A5 ~ ~ ~ G5 ~ E5 ~""")
    s = Song(122, A + A + B + A, seed=51, feel=0.007)
    s.melody("chimes", range(0, 16), v=0.8, gain=0.75)
    s.melody("glock", range(0, 16), shift=12, v=0.5, gain=0.62)
    s.melody("violins", range(16, 24), v=0.8, gain=0.9, legato=True, hold=1.06)
    s.melody("chimes", range(24, 32), v=0.75, gain=0.5)
    s.melody("glock", range(24, 32), shift=12, v=0.55, gain=0.6)
    s.melody("violins", range(24, 32), v=0.75, gain=0.6, legato=True, hold=1.06)
    s.melody("clarinet", range(8, 16), v=0.55, gain=0.3, harmony=-1, legato=True, hold=1.0)
    for b in range(32):
        two = len(s.bars[b][0].split(",")) > 1
        for e in range(8):
            _, pcs = s.chord_at(b, e)
            v6 = voicing(pcs, 50, 6)
            s.note("harp", v6[(0, 2, 3, 4, 5, 4, 3, 2)[e]], b, e, 2, 0.55 if e % 4 == 0 else 0.4, 0.55)
        for e in (0, 4):
            r, pcs = s.chord_at(b, e)
            s.note("bass", near(r if e == 0 or two else pcs[2], 34), b, e, 3, 0.7, 0.8)
        if b >= 8:
            for e in ((0, 4) if two else (0,)):
                _, pcs = s.chord_at(b, e)
                d = 4 if two else 8
                s.note("violas", voicing(pcs, 60, 2)[1], b, e, d * 1.04, 0.6, 0.24)
                s.note("violas", voicing(pcs, 57, 1)[0], b, e, d * 1.04, 0.6, 0.22)
                s.note("cellos", near(s.chord_at(b, e)[0], 43), b, e, d * 1.04, 0.6, 0.45)
        if 16 <= b < 24:
            for e in (2, 3, 6, 7):
                _, pcs = s.chord_at(b, e)
                s.note("vlnpizz", voicing(pcs, 69, 3)[int(e) % 3], b, e, 1, 0.55, 0.5)
        for e in (0, 2, 4, 6):
            s.hit("sleigh", "x", b, e, 0.7 if e % 4 == 0 else 0.5)
        for e in (1, 3, 5, 7):
            s.hit("sleigh", "x", b, e, 0.3)
        if b >= 4:
            s.hit("kick", "p", b, 0, 0.5); s.hit("frame", "l", b, 4, 0.4, gain=0.7)
            s.hit("wood", "p", b, 2, 0.6); s.hit("wood", "p", b, 6, 0.6)
        if b % 8 == 7:
            s.hit("tri", "x", b, 4, 0.5)
            s.hit("cym", "cresc", b, 8 - 1.5 / s.beat * 2 + 0.2, 0.3, gain=0.7)
    s.hit("wind", "up", 15, 4, 0.5); s.hit("wind", "down", 23, 4, 0.5)
    fever(s, jingle="tamb")
    return s.finish(2.0, 6200, level=-17.5)


SONGS = {"title": title, "beach": beach, "town": town, "festival": festival, "snow": snow}
BPM = {"title": 102, "beach": 128, "town": 138, "festival": 126, "snow": 122}
