"""画面の部品に敷く、フェルトの生地 src/img/felt.webp を作る。画像生成 AI は使わず、ここで計算する。

くり返して敷ける、フェルトのけば。白と黒の細い毛を、すける絵にして重ねただけ。

python3 art/felt.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
SIZE = 320  # 画面では半分の大きさ (160px) で敷く
SCALE = 3
rng = np.random.default_rng(7)


def fibres(count, width, blur):
    """つなぎ目なしで並ぶ、短く曲がった毛"""
    n = SIZE * SCALE
    im = Image.new("L", (n * 3, n * 3), 0)
    d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y = rng.uniform(0, n, 2)
        a = rng.uniform(0, 2 * np.pi)
        bend = rng.normal(0, 0.16)
        points = []
        for _ in range(rng.integers(7, 16)):
            points.append((x, y))
            x += np.cos(a) * SCALE * 2.2
            y += np.sin(a) * SCALE * 2.2
            a += bend
        tone = int(rng.uniform(90, 255))
        for ox in range(3):
            for oy in range(3):
                d.line([(px + ox * n, py + oy * n) for px, py in points], fill=tone, width=width)
    im = im.filter(ImageFilter.GaussianBlur(blur)).crop((n, n, 2 * n, 2 * n))
    return np.asarray(im.resize((SIZE, SIZE), Image.LANCZOS)).astype(float) / 255


light = fibres(2600, 3, 1.1)
dark = np.roll(fibres(2600, 3, 1.1), (37, 61), (0, 1))
cloud = ndimage.gaussian_filter(rng.normal(0, 1, (SIZE, SIZE)), 9, mode="wrap")  # 生地のむら
cloud /= np.abs(cloud).max()
tone = light * 0.26 - dark * 0.13 + cloud * 0.012
rgba = np.zeros((SIZE, SIZE, 4), np.uint8)
rgba[..., :3] = np.where(tone[..., None] > 0, 255, (120, 66, 36))
rgba[..., 3] = np.clip(np.abs(tone) * 255, 0, 60)
out = ROOT / "src" / "img" / "felt.webp"
Image.fromarray(rgba).save(out, quality=60, method=6, alpha_quality=60)
print(out.name, out.stat().st_size // 1024, "KB")
