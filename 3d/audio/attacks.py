"""ボスの技。python audio/attacks.py <作業先> で、各 2 テイクのモノラル WAV を作る。

配布元と CC0 の表は CREDITS.md。Freesound はログインなしで公開されている
試聴用 MP3 を使用。楽器は既存の effects.Fx と同じ VCSL の録音と部屋の響き。
"""
import os
import sys
from pathlib import Path
from urllib.parse import quote

import numpy as np
import requests
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

# 公開プレイヤーの音源番号と作者番号
RECORDINGS = {
    "cat": "508686_10953321", "paper": "586519_13235535",
    "sand": "851733_9616576", "robot": "701272_1629501",
    "fox": "865258_1544275", "leaves": "594400_13391684",
    "snow": "639269_7414526", "bread": "495813_9224723",
    "jacket": "495390_9250976", "run": "682772_14662423",
    "coin": "565700_1971023", "static": "84915_854782",
    "shell": "595630_12595651", "stone": "328926_1153764",
}
VCSL = "https://raw.githubusercontent.com/sgossner/VCSL/7f9e4b50cf48d03092cbcb8091c77bc67cd81409/"


def fetch(folder):
    def get(path, url):
        if not path.exists():
            response = requests.get(url, timeout=90)
            response.raise_for_status()
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(response.content)

    for key, clip in RECORDINGS.items():
        group = int(clip.split("_")[0]) // 1000
        get(folder / f"{key}.mp3", f"https://cdn.freesound.org/previews/{group}/{clip}-hq.mp3")
    for note, take in [("E4", 1), ("A4", 2)]:
        for name in [
            f"Aerophones/Edge-blown Aerophones/Ocarina, Typical/Sustains/SusVib/StdOcarina_SusVib_{note}.wav",
            f"Membranophones/Struck Membranophones/Frame Drum/HDrumL_Hit_v2_rr{take}_Sum.wav",
        ]:
            get(folder / "VCSL" / name, VCSL + quote(name))


def render(folder):
    # 音を選ぶ際に別の録音が混じらないよう、今回の 4 本だけを参照する
    os.environ["KANI_SAMPLES"] = str(folder)
    from engine import SR, room, Hits
    from effects import Fx

    frame = Hits(folder / "VCSL" / "Membranophones", {"l": (r"HDrumL_Hit_v2", 1)})
    reverb = room(0.7, 6000).mean(1)

    def clip(key, start, length, rate=1, low=75, high=5500, release=0.04):
        """録音を切り出し、再生速度を変えながら音の角を落とす。"""
        n = round(length * SR)
        speed = np.linspace(*rate, n) if isinstance(rate, tuple) else np.full(n, rate)
        with sf.SoundFile(folder / f"{key}.mp3") as f:
            f.seek(round(start * f.samplerate))
            pos = np.cumsum(speed * f.samplerate / SR)
            src = f.read(int(pos[-1]) + 2, always_2d=True).mean(1)
        assert len(src) > pos[-1], (key, start)
        x = np.interp(pos, np.arange(len(src)), src)
        x = sosfilt(butter(3, [low, high], "band", fs=SR, output="sos"), x)
        a, b = round(0.003 * SR), round(release * SR)
        x[:a] *= np.linspace(0, 1, a)
        x[-b:] *= np.linspace(1, 0, b)
        return x

    def write(name, length, *layers):
        x = np.zeros(round(length * SR))
        for seconds, weight, y in layers:
            a = round(seconds * SR)
            x[a:a+len(y)] += y * weight / np.sqrt(np.mean(y ** 2))
        x += 0.15 * fftconvolve(x, reverb)[:len(x)]
        # 抜き出すときに頭の余白を残しすぎない。鋭い一発だけ軽く丸める
        x = x[max(0, np.argmax(abs(x) > 0.025 * abs(x).max()) - round(SR * .002)):]
        x = np.tanh(0.21 * x / np.sqrt(np.mean(x ** 2)))
        attack = round(SR * (.012 if name == "robo" else .002))
        x[:attack] *= np.linspace(0, 1, attack)
        x[-2600:] *= np.linspace(1, 0, 2600)
        sf.write(folder / f"{name}{i+1}.wav", x * .8 / abs(x).max(), SR, subtype="PCM_24")

    for i in range(2):
        # 紙束がぱらっ。ネコの短い鳴き声を少し伸ばす
        write("neko", .53,
              (0, .74, clip("paper", (2.333, 4.507)[i], .32, 1.06 + .1*i)),
              (.035, 1, clip("cat", (.195, 1.025)[i], .39, (.65, .48 + .06*i), 210, 3200)))

        # 砂が飛び散り、砂の下から丸い足がポンと出る
        rng = np.random.default_rng(i + 1)

        def drum(semis):
            return frame.play("l", .8, rng, semis, .25).mean(1)

        write("tako", .54,
              (0, .94, clip("sand", (38.13, 47.47)[i], .39, (.75, 1.28), 150, 6200)),
              (.035, .94, drum(6 + i*3)))

        # 吸い込みでモーターの高さが変化し、短く息をつく
        write("robo", .56,
              (0, 1, clip("robot", (.09, 5.94)[i], .32, (.77, 1.23 + .13*i), 145, 3050, .08)),
              (.283, .68, clip("robot", (2.14, 9.21)[i], .22, (1.09, .59), 165, 3400, .1)))

        # 葉をひと振り。犬の声を避け、キツネの最初と最後のひと声を使う
        write("kitsune", .62,
              (0, .8, clip("leaves", (1.35, 2.01)[i], .46, 1.08 - .13*i, 220, 6100, .14)),
              (.03, 1, clip("fox", (.352, 15.22)[i], .47, (.88 + .07*i, .69), 400, 2400, .17)))

        # ひゅ〜どろ。オカリナをゆらして、たいこでおどける
        def bend(t):
            return np.interp(t, [0, .09, .32, .41, .5], [0, 3, -7, -4, -8])

        flute = Fx(.61, i + 1, wet=0).n("ocarina", ("E5", "A5")[i], dur=.46, bend=bend).out()
        write("chochin", .76,
              (0, .88, flute.mean(1)), (.32, .95, drum(2)), (.455, .76, drum(-3)))

        # 雪を巻き込む音と、次第に間隔が詰まるゴロゴロ
        roll = clip("snow", (1.49, 4.74)[i], .65, (.66, .94), 48, 2900, .17)
        write("yuki", .73, (0, .95, roll),
              *[(at, .61 - .09*j, drum(-9 + j + i)) for j, at in enumerate([0, .168, .31, .43])])

        # バゲットの皮のパリッとした音、腕を振り抜く風
        write("pan", .46,
              (0, .87, clip("bread", (6.796, 8.015)[i], .18, 1.18 - .14*i, 155, 5600)),
              (.01, 1, clip("jacket", (2.888, 5.15)[i], .36, (1.27, .83), 70, 4300, .1)))

        # とととっ、と逃げる足音の合間に宝の袋を揺らす
        steps = [(0.04, .317, .577), (2.023, 2.32, 2.6)][i]
        write("kaitou", .58,
              *[(j*(.105 - .007*i), 1 - .12*j, clip("run", t, .14, 1.38 + .09*j))
                for j, t in enumerate(steps)],
              (.12, .89, clip("coin", (.155, .627)[i], .39, 1.07 - .19*i, 420, 7200)))

        # 長波ラジオの空き周波数。短く途切れながら速度が変わる
        write("bagu", .42,
              *[(at, 1 - .1*j, clip("static", 1.3 + 4*i + .12*j, width,
                                     rate, 190, 3500, .016))
                for j, (at, width, rate) in enumerate([
                    (0, .074, .87), (.092, .05, 1.65), (.15, .052, 1.32),
                    (.235, .128, (1.22, .48 + .35*i))])])

        # 石がかち合って、巻き貝が転がる
        write("yado", .57 - .18*i,
              (0, 1, clip("stone", (2.13, 6.57)[i], .36, .82 - .13*i, 75, 4100)),
              (.04, .84, clip("shell", (3.205, 4.25)[i], .42 - .17*i, .81 + .16*i, 145, 5500)))


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    fetch(work)
    render(work)
