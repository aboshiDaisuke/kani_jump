"""効果音。すべて録音された本物の楽器で作り、1 本の mp3 に並べて src/sounds/ に書き出す。

高さのある音は C のヨナ抜き音階 (ド・レ・ミ・ソ・ラ) に寄せて、BGM と重なってもにごらないようにする。
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

import band
from engine import SR, Mix, midi, room, write
from scipy.signal import fftconvolve

OUT = Path(__file__).resolve().parent.parent / "src" / "sounds"
PENTA = [midi(n) for n in ("C5", "D5", "E5", "G5", "A5", "C6", "D6", "E6", "G6", "A6")]
THEME = [midi(n) for n in ("G4", "A4", "C5", "G4", "C5")]  # み・く・ち・ゃ・ん


class Fx:
    """1 つの効果音。楽器を何秒目に鳴らすかを書いていく。"""

    def __init__(self, sec, seed=1, wet=0.8, peak=0.7):
        self.sec, self.wet, self.peak = sec, wet, peak
        self.m = Mix(sec, tail=0.5, seed=seed)
        self.rng = np.random.default_rng(seed)

    def n(self, inst, p, at=0.0, dur=0.3, v=0.8, g=1.0, bend=None, pan=0.0, **kw):
        i = band.get(inst)
        self.m.put(i.play(midi(p) if isinstance(p, str) else p, dur, v, self.rng, bend=bend, **kw), at, i, g, pan=pan)
        return self

    def h(self, inst, kind, at=0.0, v=0.8, g=1.0, semis=0.0, dur=None, pan=0.0):
        i = band.get(inst)
        self.m.put(i.play(kind, v, self.rng, semis, dur), at, i, g, pan=pan)
        return self

    def out(self):
        x = self.m.dry + self.wet * fftconvolve(self.m.wet, room(0.7, 6000), axes=0)[: len(self.m.dry)]
        n = int(self.sec * SR)
        x = x[:n]
        k = min(n, int(0.08 * SR))
        x[-k:] *= np.linspace(1, 0, k)[:, None]
        return x * self.peak / (np.abs(x).max() + 1e-6)


def up(semi, sec):
    return lambda t: semi * np.clip(t / sec, 0, 1) ** 0.7


def hop(semi, sec):
    """ぴょん、と上がって少し戻る。"""
    return lambda t: semi * np.sin(np.clip(t / sec, 0, 1) * np.pi * 0.62)


def run(fx, inst, notes, gap, at=0.0, v=0.7, g=1.0, dur=0.3, **kw):
    for i, p in enumerate(notes):
        fx.n(inst, p, at + i * gap, dur, min(1, v + 0.02 * i), g, **kw)
    return fx


def table():
    t = {}
    # --- うごき ---
    t["jump"] = [Fx(0.42, s, peak=0.5).n("vcpizz", "C4", 0, 0.3, 0.9, 1.0, bend=hop(9, 0.2)).n("marimba", "G5", 0.03, 0.2, 0.6, 0.5) for s in (1, 2, 3)]
    t["doubleJump"] = [Fx(0.5, 1, peak=0.55).n("vcpizz", "G4", 0, 0.3, 0.9, 0.9, bend=hop(10, 0.18)).n("marimba", "C6", 0.03, 0.2, 0.7, 0.6).n("glock", "G6", 0.08, 0.3, 0.6, 0.7)]
    t["step"] = [Fx(0.2, s, peak=0.26).h("shaker", "d", 0, 0.8).h("wood", "p", 0.0, 0.8, 0.8, semis=4) for s in (1, 2, 3, 4)]
    t["slide"] = [Fx(0.55, s, peak=0.42).h("shaker", "roll", 0, 0.9, dur=0.45).h("guiro", "s", 0.02, 0.6, 0.6, semis=-4, dur=0.4) for s in (1, 2)]
    t["fastFall"] = [Fx(0.32, 1, peak=0.45).n("ocarina", "C6", 0, 0.22, 0.8, 1.0, bend=up(-15, 0.2))]
    t["land"] = [Fx(0.25, s, peak=0.38).h("cajon", "b", 0, 0.6, dur=0.2).h("shaker", "u", 0.01, 0.5, 0.5) for s in (1, 2, 3)]
    t["bump"] = [Fx(0.25, 1, peak=0.4).h("frame", "m", 0, 0.8, semis=-3)]
    # --- 貝がら: つづけて取るほど高くなる ---
    t["shell"] = [Fx(0.45, i, peak=0.36).n("glock", p + 12, 0, 0.4, 0.62, 0.8).n("kalimba", p, 0.0, 0.3, 0.7, 0.8) for i, p in enumerate(PENTA)]
    t["line"] = [run(Fx(0.9, 1, peak=0.5), "harp", [midi(n) for n in ("C5", "E5", "G5", "C6", "E6")], 0.05, v=0.7).n("glock", "C7", 0.26, 0.4, 0.6, 0.7)]
    # --- 踏む・ギリギリ・コンボ ---
    t["bounce"] = [Fx(0.5, i, peak=0.62).h("bongo", "l", 0, 0.95, 1.0).h("cajon", "b", 0, 0.9, 0.8, dur=0.2).n("vcpizz", PENTA[i] - 12, 0.02, 0.3, 0.95, 1.0, bend=hop(7, 0.16)).n("marimba", PENTA[i], 0.05, 0.3, 0.8, 0.8) for i in range(8)]
    t["nearMiss"] = [run(Fx(0.7, i, peak=0.42 + 0.05 * i).h("cym", "scrape", 0, 0.7, 0.8, dur=0.3).h("shaker", "slap", 0, 0.8), "xylo", [PENTA[2 + i + k] + 0 for k in range(2 + min(i, 2))], 0.06, 0.05, 0.8, 0.8) for i in range(4)]
    t["combo"] = [run(Fx(0.7, i, peak=0.46), "marimba", [72 + 2 * i, 76 + 2 * i, 79 + 2 * i], 0.07, v=0.8).n("glock", 91 + 2 * i, 0.14, 0.4, 0.6, 0.5) for i in range(5)]
    t["good"] = [run(Fx(0.7, 1, peak=0.42), "chimes", [midi("G5"), midi("C6")], 0.1, v=0.8)]
    # --- アイテム ---
    t["powerUp"] = [run(Fx(1.2, 1, peak=0.6), "harp", [midi(n) for n in ("C4", "E4", "G4", "C5", "E5", "G5", "C6")], 0.045, v=0.75).n("trumpstac", "G4", 0.3, 0.2, 0.8, 0.5).n("trumpstac", "C5", 0.42, 0.3, 0.9, 0.55).h("belltree", "x", 0.2, 0.6, 0.7)]
    t["powerEnding"] = [Fx(0.45, 1, peak=0.4).h("wood", "x", 0, 0.8).h("wood", "x", 0.15, 0.7, semis=-4)]
    f = Fx(2.0, 1, peak=0.8).h("cym", "x", 0.62, 0.95).h("snare", "roll", 0, 0.7, 0.8, dur=0.6).h("timp", "hi", 0.62, 0.9).h("belltree", "x", 0.55, 0.9)
    for k, (a, b) in enumerate((("C5", "E4"), ("E5", "G4"), ("G5", "C5"))):
        f.n("trumpstac", a, k * 0.13 + 0.2, 0.2, 0.9, 0.8, pan=0.2).n("bonestac", b, k * 0.13 + 0.2, 0.2, 0.85, 0.6, pan=-0.2)
    f.n("trumpet", "C6", 0.62, 0.7, 0.9, 0.8, pan=0.2).n("trumpet", "G5", 0.62, 0.7, 0.85, 0.6, pan=0.1).n("bonestac", "C4", 0.62, 0.4, 0.95, 0.7, pan=-0.2)
    t["fever"] = [f]
    t["bubblePop"] = [Fx(0.6, 1, peak=0.6).h("wood", "ff", 0, 0.9, semis=7).n("ocastac", "A6", 0.0, 0.1, 0.8, 0.5, bend=up(8, 0.06)).h("fingercym", "x", 0.03, 0.7, 0.8).h("bubbles", "x", 0.02, 0.8, 0.7, semis=5, dur=0.45)]
    t["smash"] = [Fx(0.6, s, peak=0.72).h("slap", "x", 0, 0.9, 0.9).h("tomlow", "l", 0, 0.9, 1.0).h("snare", "x", 0.01, 0.8, 0.8).h("wood", "ff", 0.05, 0.8, 0.8, semis=-5) for s in (1, 2, 3)]
    # --- み・く・ち・ゃ・ん ---
    t["letter"] = [Fx(1.2, i, peak=0.55).n("chimes", THEME[i] + 12, 0, 0.9, 0.85, 1.0).n("glock", THEME[i] + 24, 0.0, 0.5, 0.6, 0.6).n("harp", THEME[i], 0.0, 0.8, 0.8, 0.8) for i in range(5)]
    f = Fx(2.6, 1, peak=0.8)
    for k, at in enumerate((0, 0.16, 0.32, 0.56, 0.8)):
        d = 0.9 if k == 4 else 0.2
        f.n("trumpet" if k == 4 else "trumpstac", THEME[k] + (12 if k == 4 else 0), at, d, 0.9, 0.8, pan=0.2).n("glock", THEME[k] + 24, at, 0.5, 0.7, 0.8).n("marimba", THEME[k] + 12, at, 0.3, 0.8, 0.7).h("snare", "x", at, 0.6, 0.6)
    run(f, "harp", [midi(n) for n in ("C4", "E4", "G4", "C5", "E5", "G5", "C6", "E6")], 0.04, 0.8, 0.8)
    f.h("cym", "x", 0.8, 0.9).h("timp", "hi", 0.8, 0.9).n("bonestac", "C4", 0.8, 0.4, 0.95, 0.7)
    t["lettersDone"] = [f]
    t["missionDone"] = [run(Fx(1.4, 1, peak=0.55), "clarstac", [midi(n) for n in ("G4", "C5", "E5")], 0.1, v=0.85).n("clarinet", "G5", 0.3, 0.4, 0.85, 0.9).n("glock", "G6", 0.3, 0.5, 0.7, 0.8).h("tri", "x", 0.3, 0.7)]
    f = Fx(3.0, 1, peak=0.8).h("snare", "roll", 0, 0.7, 0.8, dur=0.75).h("cym", "x", 0.75, 0.95).h("timp", "hi", 0.75, 0.95)
    for p, at, d in (("G4", 0.15, 0.12), ("G4", 0.3, 0.12), ("G4", 0.45, 0.12), ("C5", 0.75, 0.3), ("A4", 1.05, 0.12), ("C5", 1.2, 0.12), ("E5", 1.35, 1.0)):
        f.n("trumpet" if d > 0.2 else "trumpstac", p, at, d, 0.92, 0.85, pan=0.2)
        f.n("trumpet" if d > 0.2 else "trumpstac", midi(p) - (4 if p in ("E5", "C5") else 5), at, d, 0.85, 0.5, pan=0.05)
    f.h("cym", "x", 1.35, 0.9).h("timp", "hi", 1.35, 0.9).n("bonestac", "C4", 1.35, 0.5, 0.95, 0.8)
    run(f, "glock", [midi(n) for n in ("C6", "E6", "G6", "C7")], 0.07, 1.4, 0.7)
    t["record"] = [f]
    t["worldChange"] = [Fx(2.4, 1, peak=0.5).h("wind", "up", 0, 0.9).h("cym", "cresc", 0, 0.4, 0.6, dur=1.6)]
    f = Fx(0.8, 1, peak=0.5).h("snare", "x", 0.24, 0.6, 0.7).h("cym", "p", 0.32, 0.6, 0.7)
    t["speedUp"] = [run(f, "xylo", [midi(n) for n in ("G5", "A5", "C6", "D6", "E6", "G6")], 0.055, 0, 0.8)]
    t["glide"] = [Fx(1.3, 1, peak=0.3).h("wind", "up", 0, 0.7, dur=1.2).n("flute", "G5", 0, 0.7, 0.5, 0.25, bend=up(5, 0.6))]
    f = Fx(0.9, 1, peak=0.4)
    for k in range(6):
        f.h("shaker", "slap", k * 0.1, 0.75 - 0.08 * k, 0.8, semis=-7, dur=0.08)
    t["flock"] = [f.n("ocastac", "E6", 0.12, 0.07, 0.6, 0.5, bend=up(3, 0.05)).n("ocastac", "G6", 0.3, 0.07, 0.55, 0.45, bend=up(-3, 0.05))]
    # --- おしまい ---
    t["crash"] = [Fx(1.6, 1, peak=0.85).h("slap", "x", 0, 1.0, 1.0).h("kick", "f", 0, 1.0, 1.2).h("cym", "x", 0.01, 0.9, 1.0, dur=1.2).h("tom", "h", 0.03, 0.9).h("flexa", "x", 0.18, 0.9, 0.9)]
    f = Fx(2.6, 1, peak=0.6)
    for p, at in (("G4", 0.0), ("F#4", 0.28), ("F4", 0.56)):
        f.n("bonestac", p, at, 0.25, 0.8, 0.9, pan=-0.1).n("clarstac", p, at, 0.2, 0.7, 0.5, pan=0.15).n("bass", midi(p) - 24, at, 0.25, 0.8, 0.7)
    f.n("bonefall", "E4", 0.84, 1.2, 0.9, 1.0).h("cym", "p", 0.86, 0.5, 0.6)
    t["gameOver"] = [f]
    # --- はじまり ---
    t["count"] = [Fx(0.35, 1, peak=0.5).h("wood", "ff", 0, 0.85).n("marimba", "G4", 0, 0.2, 0.8, 0.8)]
    f = Fx(1.3, 1, peak=0.7).h("cym", "x", 0.3, 0.8, 0.9, dur=0.9).h("kick", "x", 0.3, 0.9)
    for p, at, d in (("G4", 0, 0.1), ("C5", 0.1, 0.1), ("E5", 0.2, 0.1), ("G5", 0.3, 0.45)):
        f.n("trumpet" if d > 0.2 else "trumpstac", p, at, d, 0.9, 0.8, pan=0.15).n("glock", midi(p) + 12, at, 0.3, 0.6, 0.5)
    t["go"] = [f]
    t["revive"] = [run(run(Fx(1.4, 1, peak=0.6), "harp", [midi(n) for n in ("G3", "C4", "E4", "G4", "C5", "E5", "G5", "C6")], 0.06, v=0.75), "glock", [midi(n) for n in ("G5", "C6", "E6", "G6")], 0.07, 0.4, 0.7)]
    # --- 画面の操作 ---
    t["uiTap"] = [Fx(0.16, 1, peak=0.4).h("wood", "x", 0, 0.8, semis=3, dur=0.12)]
    t["uiBack"] = [Fx(0.18, 1, peak=0.38).h("wood", "x", 0, 0.75, semis=-4, dur=0.14)]
    t["denied"] = [Fx(0.4, 1, peak=0.45).h("cow", "m", 0, 0.8, semis=-3).h("cow", "m", 0.13, 0.8, semis=-6)]
    t["buy"] = [Fx(1.3, 1, peak=0.6).h("ratchet", "x", 0, 0.7, 0.7, dur=0.12).h("handbell", "x", 0.1, 0.9, 1.0).h("tri", "x", 0.1, 0.9, 0.9).n("glock", "E7", 0.1, 0.4, 0.8, 0.8).n("glock", "C7", 0.02, 0.4, 0.7, 0.6)]
    t["equip"] = [run(Fx(0.9, 1, peak=0.5).h("tri", "x", 0.16, 0.7), "chimes", [midi(n) for n in ("E5", "G5", "C6")], 0.08, v=0.8)]
    t["start"] = [run(Fx(0.7, 1, peak=0.5).h("wood", "ff", 0, 0.8), "marimba", [midi(n) for n in ("C5", "G5")], 0.09, v=0.85)]
    t["shutter"] = [Fx(0.3, 1, wet=0.1, peak=0.6).h("clave", "x", 0, 0.7, semis=9, dur=0.03).h("ratchet", "x", 0.015, 0.8, dur=0.06).h("hat", "foot", 0.09, 0.9, dur=0.08)]
    # --- みくちゃんと ボール ---
    t["poke"] = [Fx(0.36, i, peak=0.5).n("ocastac", 83 + i, 0, 0.12, 0.8, 1.0, bend=hop(5, 0.07)).n("ocastac", 88 + i, 0.1, 0.15, 0.75, 0.9, bend=up(-4, 0.1)) for i in range(6)]
    f = Fx(0.75, 1, peak=0.5)
    for k, p in enumerate((88, 86, 88, 86, 84)):
        f.n("ocastac", p, k * 0.11, 0.09, 0.8 - 0.05 * k, 0.9, bend=hop(3, 0.06))
    t["giggle"] = [f]
    t["surprised"] = [Fx(0.6, 1, peak=0.5).n("ocarina", "D5", 0, 0.32, 0.85, 1.0, bend=up(19, 0.28)).h("vibraslap", "x", 0.3, 0.5, 0.4, dur=0.25)]
    t["dizzy"] = [Fx(1.5, 1, peak=0.5).h("flexa", "long", 0, 0.8, dur=1.4)]
    t["ball"] = [Fx(0.3, s, peak=0.5).h("frame", "s", 0, 0.8, semis=3, dur=0.25) for s in (1, 2, 3)]
    t["kick"] = [Fx(0.45, i, peak=0.55).h("bongo", "h", 0, 0.9).n("marimba", PENTA[i], 0.02, 0.3, 0.8, 0.9) for i in range(8)]
    t["pop"] = [Fx(0.4, s, peak=0.4).n("kalimba", PENTA[s + 2], 0, 0.3, 0.8, 1.0, bend=up(2, 0.05)) for s in (0, 1, 2)]
    return t


def main(tmp):
    OUT.mkdir(exist_ok=True)
    # 頭に短い目印の音を入れる。mp3 の再生ソフトごとの頭のずれを、ゲーム側でこの目印から測る
    mark = np.zeros((int(0.25 * SR), 2), np.float32)
    k = int(0.1 * SR)
    mark[k:k + 220] = (np.sin(np.arange(220) / 220 * np.pi * 8) * 0.9)[:, None]
    parts, at, regions = [mark], len(mark), {}
    gap = np.zeros((int(0.06 * SR), 2), np.float32)
    for name, takes in table().items():
        regions[name] = []
        for fx in takes:
            y = fx.out()
            regions[name].append([round(at / SR, 4), round(len(y) / SR, 4)])
            parts += [y, gap]
            at += len(y) + len(gap)
    x = np.concatenate(parts)
    wav = Path(tmp) / "effects.wav"
    write(wav, x)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "libmp3lame", "-b:a", "128k", "-map_metadata", "-1", str(OUT / "effects.mp3")], check=True)
    (OUT / "effects.json").write_text(json.dumps(regions, separators=(",", ":")))
    print(f"{len(regions)} 種類 / {sum(map(len, regions.values()))} 個 / {len(x) / SR:.1f} 秒")


if __name__ == "__main__":
    main(sys.argv[1])
