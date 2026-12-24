"""録音された本物の楽器 (CC0) で譜面を演奏する小さなエンジン。

音は 1 音ずつ録音された WAV を並べて作る。電子的な合成音は使わない。
録音の置き場所は環境変数 KANI_SAMPLES (fetch_samples.py で取ってくる)。
"""
import hashlib
import json
import os
import re
import warnings
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
LIB = Path(os.environ["KANI_SAMPLES"])
V, S = LIB / "VCSL", LIB / "VSCO-2-CE"
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(name):
    m = re.match(r"([A-G])([#b]?)(-?\d)$", name)
    return NOTE[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]] + (int(m[3]) + 1) * 12


def read(path):
    """WAV (16/24/32bit) を float のステレオ、44.1kHz で読む。"""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        sr, x = wavfile.read(path)
    if x.dtype.kind == "i":
        x = x.astype(np.float64) / float(2 ** (x.dtype.itemsize * 8 - 1))
    x = x.astype(np.float32)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    x = x[:, :2]
    if sr != SR:
        n = int(len(x) * SR / sr)
        x = np.stack([np.interp(np.arange(n) * sr / SR, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
    return x.astype(np.float32)


def onset(x, thr=0.02):
    env = np.abs(x).max(1)
    hit = np.argmax(env > env.max() * thr)
    return max(0, int(hit) - int(0.002 * SR))


def detect(x, nominal):
    """録音の実際の高さ (MIDI の小数)。この 2 つの素材集の音名は、実際より 1 オクターブ低く書かれている。"""
    m = x.mean(1)
    # はじいた弦は鳴り始めの高さで聞こえるので、頭の 0.3 秒ほどで測る
    a = int(0.03 * SR)
    seg = m[a:a + 14000]
    if len(seg) < 4096:
        seg = m[:14000]
    n = 1 << 19
    mag = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n))
    best = (-1.0, 0.0)
    for cents in np.arange(-70, 71, 2):
        f = 440 * 2 ** ((nominal + 12 + cents / 100 - 69) / 12)
        score = 0.0
        for h, w in ((1, 1.0), (2, 0.5), (3, 0.3)):
            k = int(round(f * h * n / SR))
            if k + 2 < len(mag):
                score += w * mag[k - 1:k + 2].mean()
        if score > best[0]:
            best = (score, cents / 100)
    return nominal + 12 + best[1]


class Inst:
    """1 つの楽器。強さの段階と、同じ音の弾き直し (rr) を順に使い分ける。"""

    def __init__(self, folder, pattern, vel=None, pan=0.0, gain=1.0, rev=0.2, attack=0.002, release=0.12, ring=True, bright=None, tune=0.0, octave=0, lo=None, loose=False):
        self.pan, self.gain, self.rev = pan, gain, rev
        self.attack, self.release, self.ring, self.bright, self.lo = attack, release, ring, bright, lo
        rx = re.compile(pattern)
        vel = vel or {}
        cache_file = LIB / "pitch_cache3" / (hashlib.md5(f"{folder}{pattern}".encode()).hexdigest() + ".json")
        cache = json.loads(cache_file.read_text()) if cache_file.exists() else {}
        dirty = False
        self.notes = []
        for f in sorted(folder.rglob("*.wav")):
            m = rx.search(f.name)
            if not m:
                continue
            d = m.groupdict()
            nominal = midi(d["n"])
            if f.name not in cache:
                x = read(f)
                cache[f.name] = float(detect(x[onset(x):], nominal))
                dirty = True
            v = vel.get(d.get("v"), 0.7)
            self.notes.append((cache[f.name] + tune + octave * 12, v, f, nominal + 12))
        assert self.notes, (folder, pattern)
        # 1 つだけ大きく外れた値は測りまちがいなので、楽器全体のずれに合わせる (民族楽器は元からばらつく)
        mid = float(np.median([n[0] - n[3] for n in self.notes]))
        if not loose:
            self.notes = [(q + mid if abs(p - q - mid) > 0.25 else p, v, f, q) for p, v, f, q in self.notes]
        self.notes = [n[:3] for n in self.notes]
        if dirty:
            cache_file.parent.mkdir(exist_ok=True, parents=True)
            cache_file.write_text(json.dumps(cache))
        self.last = None

    @lru_cache(maxsize=400)
    def sample(self, f):
        x = read(f)
        x = x[onset(x):]
        # 録音ごとの音量のばらつきをそろえる
        head = x[: int(0.5 * SR)]
        return x / (np.sqrt((head ** 2).mean()) * 8 + 1e-6)

    def pick(self, p, v, rng):
        d = min(abs(n[0] - p) + 1.5 * abs(n[1] - v) for n in self.notes)
        near = [n for n in self.notes if abs(n[0] - p) + 1.5 * abs(n[1] - v) < d + 0.35]
        fresh = [n for n in near if n[2] != self.last] or near
        n = fresh[int(rng.integers(len(fresh)))]
        self.last = n[2]
        return n

    def play(self, p, dur, v, rng, skip=0.0, bend=None, attack=None, release=None):
        """高さ p (MIDI) を dur 秒鳴らした波形。bend は時刻 (秒) → 半音の関数。"""
        src_p, _, f = self.pick(p, v, rng)
        x = self.sample(f)
        rel = release or self.release
        total = (len(x) / SR) if self.ring else dur + rel
        n = int(min(total, 9.0) * SR)
        t = np.arange(n)
        semis = np.full(n, p - src_p) if bend is None else p - src_p + bend(t / SR)
        pos = np.cumsum(2 ** (semis / 12)) + skip * SR
        pos = pos[pos < len(x) - 2]
        y = np.stack([np.interp(pos, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
        n = len(y)
        # 録音に入った部屋の低いうなりを、その音より下だけ切る
        f0 = 440 * 2 ** ((p - 69) / 12)
        if f0 > 110:
            y = sosfilt(butter(2, f0 * 0.6, "high", fs=SR, output="sos"), y, axis=0)
        env = np.ones(n)
        a = int((attack or self.attack) * SR)
        if a > 1:
            env[:a] = np.sin(np.linspace(0, np.pi / 2, a))[: n]
        if not self.ring:
            s = min(n, int(dur * SR))
            r = min(n - s, int(rel * SR))
            env[s:s + r] *= np.cos(np.linspace(0, np.pi / 2, r)) if r else 1
            env[s + r:] = 0
        fade = min(n, int(0.02 * SR))
        env[n - fade:] *= np.linspace(1, 0, fade)
        return (y * env[:, None] * (0.25 + 0.75 * v ** 1.4)).astype(np.float32)


class Hits:
    """音の高さを持たない打楽器。{名前: (ファイル名の正規表現, 音量)}"""

    def __init__(self, folder, table, pan=0.0, gain=1.0, rev=0.15):
        self.pan, self.gain, self.rev = pan, gain, rev
        files = sorted(folder.rglob("*.wav"))
        self.table = {}
        for k, (rx, g) in table.items():
            self.table[k] = ([f for f in files if re.search(rx, f.name)], g)
            assert self.table[k][0], (folder, rx)
        self.last = {}

    @lru_cache(maxsize=200)
    def sample(self, f):
        x = read(f)
        x = x[onset(x, 0.04):]
        return x / (np.abs(x).max() + 1e-6)

    def play(self, k, v, rng, semis=0.0, dur=None):
        files, g = self.table[k]
        pool = [f for f in files if f != self.last.get(k)] or files
        f = pool[int(rng.integers(len(pool)))]
        self.last[k] = f
        x = self.sample(f)
        semis += rng.normal(0, 0.12)
        pos = np.arange(int(len(x) / 2 ** (semis / 12)) - 2) * 2 ** (semis / 12)
        y = np.stack([np.interp(pos, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
        if dur:
            n = min(len(y), int(dur * SR))
            y = y[:n].copy()
            r = min(n, int(0.05 * SR))
            y[n - r:] *= np.linspace(1, 0, r)[:, None]
        return (y * g * (0.15 + 0.85 * v ** 1.5)).astype(np.float32)


def room(seconds=1.5, bright=5200, seed=3):
    """小さなホールの響き (左右で少し違う、高音から先に消える残響)。"""
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for c in (0, 1):
        for lo, hi, k in ((120, 500, 1.0), (500, 2000, 0.85), (2000, bright, 0.55), (bright, 11000, 0.3)):
            band = sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), rng.normal(size=n))
            out[:, c] += band * np.exp(-6.9 * t / (seconds * k)) * k
        for d, g in ((0.011, 0.5), (0.019, 0.42), (0.027, 0.36), (0.041, 0.26), (0.057, 0.2)):
            out[int((d + 0.0013 * c * (1 + d * 30)) * SR), c] += g * 14
    out *= np.minimum(1, t / 0.008)[:, None]
    return (out / np.sqrt((out ** 2).sum(0))).astype(np.float32)


class Mix:
    """音を置いていく台。loop 秒を渡すと、終わりの余韻が頭に回りこんで継ぎ目なくつながる。"""

    def __init__(self, loop, tail=6.0, seed=1):
        self.loop = loop
        self.n = int(round(loop * SR))
        size = self.n + int(tail * SR)
        self.dry = np.zeros((size, 2), np.float32)
        self.wet = np.zeros((size, 2), np.float32)
        self.rng = np.random.default_rng(seed)

    def put(self, y, at, inst, gain=1.0, pan=None, rev=None):
        i = int(at * SR)
        if i < 0:
            i += self.n
        pan = inst.pan if pan is None else pan
        th = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        g = np.array([np.cos(th), np.sin(th)], np.float32) * 1.414 * inst.gain * gain
        y = y[: len(self.dry) - i] * g
        self.dry[i:i + len(y)] += y
        self.wet[i:i + len(y)] += y * (inst.rev if rev is None else rev)

    def render(self, seconds=1.5, bright=5200):
        wet = fftconvolve(self.wet, room(seconds, bright), axes=0)[: len(self.dry)]
        x = self.dry + wet
        if self.loop:
            y = x[: self.n].copy()
            rest = x[self.n:]
            while len(rest):
                k = min(len(rest), self.n)
                y[:k] += rest[:k]
                rest = rest[k:]
            x = y
        return x


def master(x, rms_db=-17.0, ceiling=0.89, loop=True):
    """低い濁りを切り、軽くまとめて音量をそろえる。"""
    pad = SR if loop else 0
    z = np.concatenate([x[-pad:], x, x[:pad]]) if loop else x
    z = sosfilt(butter(2, 38, "high", fs=SR, output="sos"), z, axis=0)
    # 高い音の抜けを少し足す
    z = z + 0.5 * sosfilt(butter(1, 4200, "high", fs=SR, output="sos"), z, axis=0)
    # ゆっくりした圧縮 (にかわ役)
    level = np.sqrt(np.maximum(1e-9, np.convolve((z ** 2).mean(1), np.ones(4410) / 4410, "same")))
    ref = np.sqrt((z ** 2).mean())
    z = z * np.minimum(1, (level / (ref * 1.25)) ** -0.35)[:, None]
    z = z * 10 ** (rms_db / 20) / np.sqrt((z ** 2).mean())
    # 山だけを抑える
    peak = np.abs(z).max(1)
    w = 256
    m = len(peak) // w + 1
    blocks = np.array([peak[i * w:(i + 1) * w].max(initial=0) for i in range(m)])
    spread = np.array([blocks[max(0, i - 3):i + 5].max(initial=0) for i in range(m)])
    g = np.minimum(1, ceiling / np.maximum(spread, 1e-6))
    g = np.convolve(np.pad(g, 4, "edge"), np.ones(9) / 9, "valid")
    g = np.minimum(np.interp(np.arange(len(peak)), np.arange(m) * w + w / 2, g), 1)
    z = np.clip(z * g[:, None], -0.98, 0.98)
    return z[pad: pad + len(x)] if loop else z


def write(path, x):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
