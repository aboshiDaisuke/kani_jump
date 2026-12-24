"""曲を演奏して src/sounds/*.mp3 に書き出す。  python3 build_music.py <曲名> [--wav 出力先]"""
import subprocess
import sys
from pathlib import Path

import numpy as np

from engine import SR, write
from songs import SONGS

PAD = 0.5  # 前後に、つながる部分を少し余分に付ける (mp3 の頭のずれを吸収する)
OUT = Path(__file__).resolve().parent.parent / "src" / "sounds"


def main(name, tmp):
    OUT.mkdir(exist_ok=True)
    x, hot = SONGS[name]()
    n = int(PAD * SR)
    for tag, y, rate in ((name, x, "112k"), (f"{name}-hot", hot, "80k")):
        y = np.concatenate([y[-n:], y, y[:n]])
        wav = Path(tmp) / f"{tag}.wav"
        write(wav, y)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "libmp3lame", "-b:a", rate, "-map_metadata", "-1", str(OUT / f"{tag}.mp3")], check=True)
    rms = 20 * np.log10(np.sqrt((x ** 2).mean()))
    print(f"{name:9s} loop {len(x) / SR:.4f}s rms {rms:.1f}dB peak {np.abs(x).max():.2f} hot peak {np.abs(hot).max():.2f}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
