"""sky.py の絵を 1 枚の空テクスチャにまとめる。  python3 pack_sky.py <作業先> <出力先>

正面と地平線の近くほど画素を多く割り当てる。同じ式を JS の空シェーダーが使う (materials.js の skyUV)。
    u = 0.5 + 0.5 * sign(az) * f(|az| / 180°, 3)
    v = f(el / 90°, 1.5)          f(x, k) = x * (1 + k) / (1 + k x)
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

WORK, OUT = Path(sys.argv[1]), Path(sys.argv[2])
W, H = 2048, 1024
# 明るさ / 色味 (RGB の掛け率) / 彩度 / 地平線のもや (色と濃さ)
LOOK = {
    "beach": (1.12, (0.90, 1.04, 1.06), 1.25, (0.62, 0.76, 0.90), 0.55),
    "town": (0.92, (1.03, 1.0, 0.96), 1.1, (0.80, 0.76, 0.70), 0.45),
    "festival": (1.25, (0.62, 0.80, 1.75), 1.0, (0.030, 0.036, 0.085), 0.6),
    "snow": (1.0, (1.0, 1.0, 1.03), 1.1, (0.80, 0.74, 0.74), 0.5),
}
SHOULDER = 0.8


def inv(y, k):  # f の逆関数
    return y / (1 + k - k * y)


def sample(img, x, y):
    h, w = img.shape[:2]
    x, y = np.clip(x, 0, w - 1.001), np.clip(y, 0, h - 1.001)
    i, j = x.astype(int), y.astype(int)
    fx, fy = (x - i)[..., None], (y - j)[..., None]
    return (img[j, i] * (1 - fx) + img[j, i + 1] * fx) * (1 - fy) + (img[j + 1, i] * (1 - fx) + img[j + 1, i + 1] * fx) * fy


def tone(c, shoulder):
    """明るすぎる所だけなだらかに寝かせる"""
    m = c.max(-1, keepdims=True)
    over = np.maximum(m - shoulder, 0)
    y = np.where(m > shoulder, shoulder + (1 - shoulder) * (1 - np.exp(-over / (1 - shoulder) * 0.6)), m)
    k = y / np.maximum(m, 1e-6)
    white = 1 - np.exp(-over * 0.35)
    return c * k * (1 - white) + y * white


u = (np.arange(W) + 0.5) / W * 2 - 1
v = 1 - (np.arange(H) + 0.5) / H
az = np.sign(u) * inv(np.abs(u), 3) * 180
el = inv(v, 1.5) * 90
AZ, EL = np.meshgrid(az, el)
for world in sys.argv[3:] or LOOK:
    front = np.minimum(np.load(WORK / f"{world}_front.npy"), 60).astype(np.float32)
    whole = np.minimum(np.load(WORK / f"{world}_all.npy"), 60).astype(np.float32)
    a = sample(front, (AZ + 66) / 132 * front.shape[1] - 0.5, (33 - EL) / 36 * front.shape[0] - 0.5)
    b = sample(whole, (AZ + 180) / 360 * whole.shape[1] - 0.5, (90 - EL) / 94 * whole.shape[0] - 0.5)
    k = np.clip((62 - np.abs(AZ)) / 8, 0, 1) * np.clip((31 - EL) / 5, 0, 1)
    c = a * k[..., None] + b * (1 - k[..., None])
    gain, tint, sat, mist, thick = LOOK[world]
    c = c * gain * np.array(tint, np.float32)
    lum = (c @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    c = tone(np.maximum(lum + (c - lum) * sat, 0), SHOULDER)
    k = (thick * np.exp(-np.maximum(EL, 0) / 2.6))[..., None]
    c = c * (1 - k) + np.array(mist, np.float32) * k
    c = np.where(c < 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - 0.055)
    rng = np.random.default_rng(1)
    c = c * 255 + rng.random(c.shape[:2])[..., None]  # 夜空の縞を散らす
    with tempfile.TemporaryDirectory() as t:
        png = Path(t) / "a.png"
        Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(png, compress_level=1)
        out = OUT / f"sky_{world}.webp"
        subprocess.run(["cwebp", "-quiet", "-m", "6", "-sharp_yuv", "-q", "84", str(png), "-o", str(out)], check=True)
        print(out.name, out.stat().st_size // 1024, "KB")
