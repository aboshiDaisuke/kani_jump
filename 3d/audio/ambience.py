"""街の環境音。python audio/ambience.py ＜リポジトリ外の録音保存先＞ [出力先]

必要なものは numpy、scipy、imageio-ffmpeg、curl。
1 周 16 秒。曲と同様に前後にも音を入れ、MP3 の端を避けて再生する。
"""
import os
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

import numpy as np
from imageio_ffmpeg import get_ffmpeg_exe
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, fftconvolve, sosfilt


# 配布ページの共有用高音質 MP3。作品名、録音者、CC0 の確認先は CREDITS.md に掲載。
FIELD = {
    "surf": "585622_1287465",
    "cycle": "383631_4067257",
    "wind": "450141_612689",
    "station": "75248_384438",
    "bamboo": "843520_1680683",
    "cafe": "437461_2010973",
    "cars": "637857_612689",
    "fans": "349689_2205380",
}
VCSL = "https://raw.githubusercontent.com/sgossner/VCSL/7f9e4b50cf48d03092cbcb8091c77bc67cd81409/"
M = "Membranophones/Struck Membranophones/"
I = "Idiophones/Struck Idiophones/"
DRUMS = {
    "large": M + "Bass Drum 1/BDrumNew_hit_v3_rr1_Sum.wav",
    "small": M + "Frame Drum/HDrumS_Hit_v2_rr1_Sum.wav",
    "wood": I + "Claves/Claves1_Hit_v1_rr1_Mid.wav",
    "gong": I + "Agogo Bells/Agogo_High_v1_rr1_Mid.wav",
    "chime": I + "Finger Cymbals/Fing_Cymb.wav",
}
FF = [get_ffmpeg_exe(), "-loglevel", "error", "-nostdin"]
SR = 44100
N = 16 * SR


def fetch(folder):
    urls = {key: VCSL + quote(path) for key, path in DRUMS.items()}
    for key, name in FIELD.items():
        group = int(name.split("_")[0]) // 1000
        urls[key] = f"https://cdn.freesound.org/previews/{group}/{name}-hq.mp3"
    folder.mkdir(parents=True, exist_ok=True)
    paths = {}
    for key, url in urls.items():
        path = folder / Path(url).name
        if not path.is_file():
            path.write_bytes(subprocess.check_output(["curl", "-fsSL", "--retry", "3", url]))
        paths[key] = path
    return paths


def rms(x):
    return np.sqrt(np.mean(x ** 2))


def band(x, low, high):
    return sosfilt(butter(2, [low, high], fs=SR, btype="band", output="sos"), x)


def level(x):
    """近くを通る車や砕ける波の山を少し抑える。境界でも音量を連続にする。"""
    local = np.sqrt(np.maximum(0, uniform_filter1d(x ** 2, SR // 3, mode="wrap")))
    x = x / np.maximum(1, local / rms(x)) ** 0.65
    return x / rms(x)


def build(paths):
    from engine import Hits, room

    @lru_cache(maxsize=1)
    def field(key):
        raw = subprocess.check_output(FF + ["-i", str(paths[key]), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"])
        return np.frombuffer(raw, dtype="<f4")

    def bed(key, start, low, high):
        # 18 秒の両端を 2 秒重ね、元の音が途切れず続く位置で 1 周にする。
        k, i = 2 * SR, round(start * SR)
        x = band(field(key)[i:i + N + k], low, high)
        if len(x) != N + k:
            raise ValueError(f"{key} の録音が短すぎます")
        a = np.linspace(0, np.pi / 2, k)
        x[:k] = np.sin(a) * x[:k] + np.cos(a) * x[N:]
        return level(x[:N])

    rng = np.random.default_rng(350)
    # 読み込む打楽器は上の 5 点だけ。effects.py と同じ方法で強弱と高さを付ける。
    drums = Hits(paths["large"].parent, {k: ("^" + p.stem + r"\.wav$", 1) for k, p in paths.items() if k in DRUMS})
    hall = room(1.45, 3500)[:, 0]

    def distant(loop, x, at, gain, high=3200):
        # 音の終わりに響きを足して奥へ。1 周を越えた分は先頭へ回す。
        x = band(x, 60, high)
        y = fftconvolve(x, hall)
        y[:len(x)] += 0.7 * x
        y *= gain / np.max(np.abs(y))
        y = np.pad(y, (0, N - len(y)))
        loop += np.roll(y, round(SR * at))

    yield "beach", bed("surf", 3.25, 110, 5300)

    town = bed("cars", 27, 150, 1900)
    bell = field("cycle")
    # 自転車のベルは元の 4 kHz 付近の響きを下げ、小さな二度打ちにする。
    for at, rate, gain in [(3.7, 0.52, 2.9), (4.02, 0.51, 2.1), (12.65, 0.46, 1.5)]:
        x = np.interp(np.arange(0, len(bell), rate), np.arange(len(bell)), bell)
        distant(town, x, at, gain, 2500)
    yield "town", town

    # 遠くの人波の中で太鼓と鳴り物が二度、近づいては遠ざかる。
    festival = bed("station", 62, 140, 1400)
    for start, strength in [(0.6, 1), (9.3, 0.77)]:
        for key, beats, gain, semi in [
            ("large", [0, 2, 3.5, 4, 6, 8], 8, 4),
            ("small", [1, 1.5, 3, 5, 5.5, 7, 7.5], 4, 0),
            ("wood", [1.5, 2.5, 5.5, 6.5, 7], 2.2, -3),
            ("gong", [0.5, 3, 4.5, 7.5], 2, -1),
        ]:
            for b in beats:
                g = gain * strength * (0.6 + 0.4 * np.sin(np.pi * b / 8))
                x = drums.play(key, 0.8, rng, semis=semi)
                distant(festival, x.mean(1), start + b * 60 / 126 + rng.normal(0, 0.01), g)
    yield "festival", festival
    yield "snow", bed("wind", 17, 100, 2600)

    # 違う区間を重ねて、近い言葉が聞き取れない距離の人混みにする。
    yield "gotanda", sum(bed("station", t, 145, 2300) for t in [59, 116, 135])

    kyoto = bed("bamboo", 37, 120, 5600)
    for at, semi, gain in [(3.15, -7, 1.8), (3.82, -7, 1.1), (13, -10, 1.4)]:
        x = drums.play("chime", 0.7, rng, semis=semi, dur=3)
        distant(kyoto, x.mean(1), at, gain)
    yield "kyoto", kyoto
    yield "paris", sum(bed("cafe", t, 190, 2900) for t in [22, 57, 97])
    yield "newyork", bed("cars", 15, 100, 2000)
    yield "cyber", bed("fans", 10, 70, 830)


def main(folder, out):
    os.environ.setdefault("KANI_SAMPLES", str(folder))
    out.mkdir(parents=True, exist_ok=True)
    for key, loop in build(fetch(folder)):
        x = level(loop) * 10 ** (-25 / 20)
        x = 0.6 * np.tanh(x / 0.6)
        # 各端 0.25 秒の余白にも続きの音を入れる。再生区間は [0.25, 16.25)。
        data = np.pad(x, SR // 4, mode="wrap").astype("<f4").tobytes()
        path = out / f"air-{key}.mp3"
        subprocess.run(FF + ["-y", "-ar", str(SR), "-ac", "1", "-f", "f32le", "-i", "-",
                             "-ar", "24000", "-c:a", "libmp3lame", "-b:a", "64k",
                             "-map_metadata", "-1", str(path)], input=data, check=True)
        print(key, path.stat().st_size)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[1] / "src/sounds")
