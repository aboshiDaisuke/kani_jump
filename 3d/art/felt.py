"""画面の部品 (フェルトの生地と、ぬいあわせたロゴ) を作る。画像生成 AI は使わず、全部ここで計算する。

- src/img/felt.webp : くり返して敷ける、フェルトのけば。白と黒の細い毛を、すける絵にして重ねただけ
- src/logo.json     : ロゴ「カニジャンプ」の形。同梱フォントの輪郭 (d) と、ぬい目の通り道 (s = ふちから少し内側の線)

python3 art/felt.py
"""
import json
from pathlib import Path

import numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from skimage import measure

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

# ---- ロゴ ----
font = TTFont(ROOT / "src" / "fonts" / "mochiy-pop-one.woff2")
glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
INSET = 30  # ふちから、ぬい目まで
PAD = 60
letters = []
for ch in "カニジャンプ":
    glyph = glyphs[cmap[ord(ch)]]
    path = SVGPathPen(glyphs, ntos=lambda v: str(round(v)))
    glyph.draw(TransformPen(path, (1, 0, 0, -1, 0, 0)))
    # 輪郭を塗りつぶして、ふちからの距離を測る
    rec = DecomposingRecordingPen(glyphs)
    glyph.draw(rec)
    contours, at = [], None
    for op, args in rec.value:
        if op == "moveTo":
            contours.append([args[0]])
        elif op == "lineTo":
            contours[-1].append(args[0])
        elif op in ("curveTo", "qCurveTo"):
            p0 = contours[-1][-1]
            if op == "curveTo":
                a, b, c = args
                for t in np.linspace(0.1, 1, 10):
                    contours[-1].append(tuple((1 - t) ** 3 * np.array(p0) + 3 * (1 - t) ** 2 * t * np.array(a) + 3 * (1 - t) * t * t * np.array(b) + t ** 3 * np.array(c)))
            else:
                offs, end = list(args[:-1]), args[-1]
                for i, q in enumerate(offs):
                    to = end if i == len(offs) - 1 else tuple((np.array(q) + np.array(offs[i + 1])) / 2)
                    for t in np.linspace(0.125, 1, 8):
                        contours[-1].append(tuple((1 - t) ** 2 * np.array(p0) + 2 * (1 - t) * t * np.array(q) + t * t * np.array(to)))
                    p0 = to
    points = np.concatenate([np.array(c, float) for c in contours])
    lo, hi = points.min(0) - PAD, points.max(0) + PAD
    w, h = np.ceil(hi - lo).astype(int)
    area = [sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(c, c[1:] + c[:1])) for c in contours]
    outer = np.sign(max(area, key=abs))
    mask = np.zeros((h, w), bool)
    for c, a in sorted(zip(contours, area), key=lambda v: -abs(v[1])):  # 回る向きが逆の輪郭は、穴
        im = Image.new("1", (int(w), int(h)))
        ImageDraw.Draw(im).polygon([(x - lo[0], hi[1] - y) for x, y in c], fill=1)
        mask = mask | np.asarray(im) if np.sign(a) == outer else mask & ~np.asarray(im)
    field = ndimage.gaussian_filter(ndimage.distance_transform_edt(mask), 5)
    seam = ""
    for line in measure.find_contours(field, INSET):
        line = measure.approximate_polygon(line, 1.2)
        if len(line) > 6:
            seam += "M" + "L".join(f"{round(x + lo[0])} {round(y - hi[1])}" for y, x in line) + "Z"
    box = [round(lo[0] + PAD), round(-hi[1] + PAD), round(w - 2 * PAD), round(h - 2 * PAD)]
    letters.append({"c": ch, "d": path.getCommands(), "s": seam, "box": box, "w": glyph.width})
out = ROOT / "src" / "logo.json"
out.write_text(json.dumps(letters, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(out.name, out.stat().st_size // 1024, "KB", [(g["c"], g["box"], g["w"]) for g in letters])
