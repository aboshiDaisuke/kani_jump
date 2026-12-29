"""空の絵を描く道具。世界ごとの sky_<世界>.py が使う (絵の作り直しは README を参照)。

絵の点と向きの対応は pack_sky.py・materials.js の skyUV と同じ。正面と地平線の近くほど、画素が多い。
    u = 0.5 + 0.5 * sign(az) * f(|az| / 180°, 3)     v = f(el / 90°, 1.5)     f(x, k) = x (1 + k) / (1 + k x)
az = 方角 (0 = 正面の奥、90 = 右)、el = 高さ。色は線形 RGB。
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TEX = Path(__file__).resolve().parent.parent / "tex"
W, H = 2048, 1024
SS = 3  # 影絵のふちをなめらかにするため、大きく描いて縮める


def _f(x, k):
    return x * (1 + k) / (1 + k * x)


def _inv(y, k):
    return y / (1 + k - k * y)


_u = (np.arange(W) + 0.5) / W * 2 - 1
_v = 1 - (np.arange(H) + 0.5) / H
AZ, EL = np.meshgrid(np.sign(_u) * _inv(np.abs(_u), 3) * 180, _inv(_v, 1.5) * 90)
AZ, EL = AZ.astype(np.float32), EL.astype(np.float32)


def srgb(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def load(world):
    """今ある空の絵 (sky_<world>.webp) を線形の色で読む。雲を借りるときに使う"""
    c = np.asarray(Image.open(TEX / f"sky_{world}.webp").convert("RGB"), np.float32) / 255
    return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def gradient(stops):
    """高さ → 色。stops = [(el, "#rrggbb"), …] 低い順"""
    e = [s[0] for s in stops]
    c = np.array([srgb(s[1]) for s in stops])
    return np.stack([np.interp(EL, e, c[:, k]) for k in range(3)], -1).astype(np.float32)


def noise(freq, seed=0, octaves=5):
    """向きで決まる、継ぎ目のない雲のもと (0..1)"""
    rng = np.random.default_rng(seed)
    a, e = np.radians(AZ), np.radians(EL)
    d = np.stack([np.sin(a) * np.cos(e), np.sin(e), -np.cos(a) * np.cos(e)], -1) * freq
    total, amp, out = 0.0, 1.0, 0
    for _ in range(octaves):
        p = d + rng.uniform(0, 100, 3)
        i = np.floor(p).astype(np.int64)
        f = p - i
        f = f * f * (3 - 2 * f)
        g = 0
        for k in range(8):
            o = np.array([k & 1, k >> 1 & 1, k >> 2 & 1])
            q = i + o
            h = np.sin(q @ np.array([127.1, 311.7, 74.7])) * 43758.5453
            g = g + (h - np.floor(h)) * np.prod(np.where(o, f, 1 - f), -1)
        out = out + g * amp
        total += amp
        amp *= 0.5
        d = d * 2.03
    return (out / total).astype(np.float32)


def px(az, el):
    """向き → 絵の中の場所 (画素)"""
    az, el = (az + 180) % 360 - 180, max(0.0, el)
    return ((0.5 + 0.5 * (1 if az >= 0 else -1) * _f(abs(az) / 180, 3)) * W, (1 - _f(min(el, 90) / 90, 1.5)) * H)


def mask(polys, blur=0.0):
    """[(az, el), …] の多角形の集まり → 0..1 の濃さ。長い辺は曲がるので、間に点を足す"""
    im = Image.new("L", (W * SS, H * SS), 0)
    d = ImageDraw.Draw(im)
    for poly in polys:
        pts = []
        for (a0, e0), (a1, e1) in zip(poly, poly[1:] + poly[:1]):
            n = max(1, int(max(abs(a1 - a0), abs(e1 - e0)) / 1.0))
            pts += [px(a0 + (a1 - a0) * k / n, e0 + (e1 - e0) * k / n) for k in range(n)]
        d.polygon([(x * SS, y * SS) for x, y in pts], fill=255)
    im = im.resize((W, H), Image.LANCZOS)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(im, np.float32) / 255


def rect(az, w, e0, e1):
    """方角 az を中心に、幅 w 度、高さ e0〜e1 度の四角"""
    return [(az - w / 2, e0), (az + w / 2, e0), (az + w / 2, e1), (az - w / 2, e1)]


def ridge(height):
    """山なみ。height(方角の列) → 高さ (度) の列。下を全部うめた濃さ"""
    h = height(AZ[0].astype(np.float64)).astype(np.float32)
    e = EL[:, 0]
    soft = np.maximum(np.abs(np.gradient(e))[:, None], 1e-3)
    return np.clip((h[None] - e[:, None]) / soft + 0.5, 0, 1)


def over(base, m, color):
    """濃さ m で、色 (か絵) を重ねる"""
    return base * (1 - m[..., None]) + color * m[..., None]


def glow(az, el, size):
    """その向きを中心にした、まるい光 (0..1)。size = 広がり (度)"""
    a, e, A, E = (np.radians(v) for v in (AZ, EL, az, el))
    dot = np.sin(e) * np.sin(E) + np.cos(e) * np.cos(E) * np.cos(a - A)
    return np.exp(-(np.degrees(np.arccos(np.clip(dot, -1, 1))) / size) ** 2)


def save(world, c, mist=None, thick=0.5, spread=2.6):
    """mist = 地平線のもやの色 (遠くの景色がとける色)"""
    if mist is not None:
        k = (thick * np.exp(-np.maximum(EL, 0) / spread))[..., None]
        c = c * (1 - k) + srgb(mist) * k
    c = np.clip(c, 0, 1)
    c = np.where(c < 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - 0.055)
    c = c * 255 + np.random.default_rng(1).random(c.shape[:2])[..., None]  # 夜空の縞を散らす
    out = TEX / f"sky_{world}.webp"
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(out, quality=84, method=6)
    print(out.name, out.stat().st_size // 1024, "KB")
