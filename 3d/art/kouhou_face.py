"""広報ちゃんの表情の絵を作る。

    python3 art/kouhou_face.py <Tripo の GLB> <表情の絵のフォルダ> [確認用の絵を置くフォルダ]        (numpy・scipy・pillow)
    python3 art/kouhou_face.py <Tripo の GLB> --base <書き出す PNG>        Nano Banana に渡す、元の顔

3D の顔を正面から平らに起こした絵 (--base) を Nano Banana に渡し、目・まゆ・口だけを変えてもらう。
もらった絵 (happy・surprised・worried・blink・talk の .jpg) から目と口を切り出して、src/models/kouhou_face.webp に並べる。
ゲームでは kouhou.js が、顔の上にこの絵を重ねる。並びと写す範囲は、kouhou.js・rig_kouhou.py と同じ値にすること。
"""
import io
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, zoom

ROOT = Path(__file__).resolve().parent.parent
S = 4000  # 1 (身長 1.5 の単位) を何 px で起こすか
X0, X1, Z0, Z1 = -0.25, 0.25, 0.95, 1.40
EYES, MOUTH = (330, 530, 1640, 1140), (800, 1250, 1170, 1510)  # 描き替える範囲 (px)
SCALE = 0.6
MID = 985  # 顔の真ん中 (px)
BROW = (72, 42, 34)
BASE = (250, 430, 1720, 1900)  # Nano Banana に渡す範囲 (px)
# 顔の肌がある所 (テクスチャの UV。左下が 0)。rig_kouhou.py の FACE_UV と同じ
FACE_UV = [((.706, .7), (.86, .856)), ((.742, .441), (.883, .575)), ((.278, .761), (.413, .872)), ((.145, .78), (.277, .891)), ((.391, .696), (.546, .783))]


def flatten(path):
    d = Path(path).read_bytes()
    n = struct.unpack("<I", d[12:16])[0]
    j = json.loads(d[20:20 + n])
    base = 28 + n

    def view(i):
        v = j["bufferViews"][i]
        o = base + v.get("byteOffset", 0)
        return d[o:o + v["byteLength"]]

    def acc(i, kind, k):
        a = j["accessors"][i]
        return np.frombuffer(view(a["bufferView"])[a.get("byteOffset", 0):], kind)[:a["count"] * k].reshape(-1, k)
    p = j["meshes"][0]["primitives"][0]
    g = acc(p["attributes"]["POSITION"], "<f4", 3) * 10
    P = np.stack([g[:, 0], -g[:, 2], g[:, 1]], 1)
    uv = acc(p["attributes"]["TEXCOORD_0"], "<f4", 2)
    kind = {5123: "<u2", 5125: "<u4"}[j["accessors"][p["indices"]]["componentType"]]
    tri = acc(p["indices"], kind, 1).reshape(-1, 3)
    tex = np.asarray(Image.open(io.BytesIO(view(j["images"][0]["bufferView"]))).convert("RGB")).astype(np.float32)
    H = tex.shape[0]
    w, h = round((X1 - X0) * S), round((Z1 - Z0) * S)
    img, near = np.zeros((h, w, 3), np.float32), np.full((h, w), 9.0)
    for t in tri:
        u = uv[t] * (1, -1) + (0, 1)
        lo, hi = u.min(0) + 0.002, u.max(0) - 0.002
        q = P[t]
        if not any((lo >= a).all() and (hi <= b).all() for a, b in FACE_UV) or q[:, 2].max() < 0.94 or q[:, 1].mean() > 0.02: continue
        x, y = (q[:, 0] - X0) * S, (Z1 - q[:, 2]) * S
        a, b = max(0, int(x.min())), min(w - 1, int(x.max()) + 1)
        c, e = max(0, int(y.min())), min(h - 1, int(y.max()) + 1)
        den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if a >= b or c >= e or den == 0: continue
        gx, gy = np.meshgrid(np.arange(a, b + 1) + 0.5, np.arange(c, e + 1) + 0.5)
        A = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
        B = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den
        C = 1 - A - B
        depth = A * q[0, 1] + B * q[1, 1] + C * q[2, 1]
        ok = (np.minimum(np.minimum(A, B), C) >= -1e-4) & (depth < near[c:e + 1, a:b + 1])
        iy, ix = np.nonzero(ok)
        U = A[ok][:, None] * u[0] + B[ok][:, None] * u[1] + C[ok][:, None] * u[2]
        img[iy + c, ix + a] = tex[np.clip(((1 - U[:, 1]) * H).astype(int), 0, H - 1), np.clip((U[:, 0] * H).astype(int), 0, H - 1)]
        near[iy + c, ix + a] = depth[ok]
    return Image.fromarray(img.astype(np.uint8))


def shape(size, draw):
    m = Image.new("L", size, 0)
    draw(ImageDraw.Draw(m))
    return m


def wipe(img, mask, light=330):
    """mask の所を消して、まわりの肌の色でなめらかに埋める"""
    a = np.asarray(img).astype(np.float32)[::4, ::4]
    hole = np.asarray(mask.filter(ImageFilter.MaxFilter(9)))[::4, ::4] > 0
    good = ~hole & (a.sum(2) > light)  # 髪の影や、何もない所の色は使わない
    fill = np.zeros_like(a)
    left = np.ones(hole.shape, bool)
    for s in (3, 6, 12, 24, 48, 96):  # 近くの色から順に使う
        w = gaussian_filter(good.astype(np.float32), s)
        use = left & (w > 0.08)
        for c in range(3): fill[..., c][use] = (gaussian_filter(a[..., c] * good, s) / np.maximum(w, 1e-6))[use]
        left &= ~use
    soft = np.stack([gaussian_filter(np.where(hole, fill[..., c], a[..., c]), 5) for c in range(3)], 2)
    big = np.stack([zoom(soft[..., c], 4, order=1)[:img.height, :img.width] for c in range(3)], 2)
    big = np.pad(big, ((0, img.height - big.shape[0]), (0, img.width - big.shape[1]), (0, 0)), "edge")
    return Image.composite(Image.fromarray(big.clip(0, 255).astype(np.uint8)), img, mask.filter(ImageFilter.GaussianBlur(5)))


def curve(points, n=60):
    """3 点か 4 点のベジエ"""
    k = len(points) - 1
    return [tuple(sum(math.comb(k, i) * (1 - t) ** (k - i) * t ** i * p[a] for i, p in enumerate(points)) for a in (0, 1)) for t in np.linspace(0, 1, n)]


def stroke(d, points, width, ink, taper=(0.25, 0.25)):
    """筆の線。taper = 両はしの細さ"""
    c = curve(points)
    for i, (x, y) in enumerate(c):
        t = i / (len(c) - 1)
        r = width / 2 * (taper[0] + (1 - taper[0]) * min(1, t * 3.5)) * (taper[1] + (1 - taper[1]) * min(1, (1 - t) * 3.5))
        d.ellipse((x - r, y - r, x + r, y + r), fill=ink)
        if i:
            px, py = c[i - 1]
            d.line((px, py, x, y), fill=ink, width=max(1, round(r * 2)))


def both(points):
    """画面の左の目の線と、写した右の目の線"""
    return [points, [(2 * MID - x, y) for x, y in points]]


def paint(img, draw):
    """2 倍で描いて縮める (ふちをなめらかに)"""
    big = Image.new("RGBA", (img.width * 2, img.height * 2), (0, 0, 0, 0))

    class Pen:
        d = ImageDraw.Draw(big)
        def ellipse(self, box, fill): self.d.ellipse([v * 2 for v in box], fill=fill)
        def line(self, box, fill, width): self.d.line([v * 2 for v in box], fill=fill, width=width * 2)
        def polygon(self, pts, fill): self.d.polygon([(x * 2, y * 2) for x, y in pts], fill=fill)
    draw(Pen())
    # すけるふちに黒がまざらないよう、色と形を分けて縮める
    a = np.asarray(big).astype(np.float32)
    al = a[..., 3:] / 255
    f = lambda v: v.reshape(img.height, 2, img.width, 2, -1).mean((1, 3))
    cover, color = f(al), f(a[..., :3] * al)
    return Image.fromarray((np.asarray(img) * (1 - cover) + color).clip(0, 255).astype(np.uint8))


def brows(img):
    def go(d):
        for p in both([(560, 606), (650, 562), (770, 560), (880, 604)]): stroke(d, p, 25, BROW, (0.15, 0.35))
    return paint(img, go)


def tidy(plate):
    """髪の影がまざった まゆを消して、描き直す"""
    brow = [(500, 640), (520, 560), (640, 535), (960, 535), (985, 600), (985, 760), (830, 760), (780, 700), (600, 660)]
    return brows(wipe(plate, shape(plate.size, lambda d: [d.polygon(p, fill=255) for p in (brow, [(2 * MID - x, y) for x, y in brow if x > 505])])))


def base(plate, normal):
    """髪にかくれる所のよごれと、顔の外の黒を、肌の色でうめる"""
    dirt = [
        [(0, 0), (2000, 0), (2000, 585), (0, 585)], [(0, 0), (350, 0), (350, 1330), (0, 1330)], [(1640, 0), (2000, 0), (2000, 1330), (1640, 1330)],
        [(1424, 570), (1700, 570), (1700, 860), (1605, 860), (1600, 790)], [(1555, 1010), (1700, 960), (1700, 1260), (1555, 1260)], [(345, 600), (540, 600), (520, 735), (345, 770)],
    ]
    f = np.asarray(wipe(normal, shape(plate.size, lambda d: [d.polygon(q, fill=255) for q in dirt]))).copy()
    y = np.indices(f.shape[:2])[0]
    f[(np.asarray(plate).astype(int).sum(2) < 60) & (y > 1000)] = (216, 180, 158)
    f[y > 1640] = (205, 166, 143)
    return Image.fromarray(np.pad(f, ((0, 120), (0, 0), (0, 0)), "edge"))


def painted(path, ref):
    """Nano Banana の絵を、もとの顔の座標に置く。肌の色のわずかなちがいは、もとの顔に合わせる"""
    side = BASE[2] - BASE[0]
    new = np.asarray(Image.open(path).convert("RGB").resize((side, side), Image.LANCZOS)).astype(np.float32)
    old = np.asarray(ref.crop(BASE)).astype(np.float32)
    gap = old - new
    skin = lambda v: (v[..., 0] - v[..., 2] > 28) & (v.sum(2) > 420)
    same = ((np.abs(gap).max(2) < 34) & skin(old) & skin(new)).astype(np.float32)  # 目や口を描き替えた所は、くらべない
    weight = gaussian_filter(same, 30)
    fix = np.stack([gaussian_filter(gap[..., c] * same, 30) / np.maximum(weight, 0.02) for c in range(3)], 2)
    out = ref.copy()
    out.paste(Image.fromarray((new + fix).clip(0, 255).astype(np.uint8)), BASE[:2])
    return out


def cell(img, box):
    c = img.crop(box)
    w, h = round(c.width * SCALE), round(c.height * SCALE)
    c = c.resize((w, h), Image.LANCZOS).convert("RGBA")
    y, x = np.indices((h, w))
    edge = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / 14  # はしは、下の顔へ とけこませる
    c.putalpha(Image.fromarray((np.clip(edge - 0.2, 0, 1) * 255).astype(np.uint8)))
    return c


plate = flatten(sys.argv[1])
normal = tidy(plate)
ref = base(plate, normal)
if sys.argv[2] == "--base":
    ref.crop(BASE).resize((1254, 1254), Image.LANCZOS).save(sys.argv[3])
    sys.exit()
P = {k: painted(Path(sys.argv[2]) / f"{k}.jpg", ref) for k in ("happy", "surprised", "worried", "blink", "talk")}
stray = [(681, 722), (790, 722), (790, 782), (681, 782)]  # 笑顔のまゆの下に残った、短い線
P["happy"] = wipe(P["happy"], shape(ref.size, lambda d: [d.polygon(p, fill=255) for p in both(stray)]))
E = {"normal": normal, "blink": P["blink"], "happy": P["happy"], "surprised": P["surprised"], "worried": P["worried"]}
M = {"smile": plate, "open": P["happy"], "talk": P["talk"], "round": P["surprised"], "worried": P["worried"], "grin": P["blink"]}
ew, eh = cell(plate, EYES).size
mw, mh = cell(plate, MOUTH).size
sheet = Image.new("RGBA", (ew * 2, eh * 3), (200, 160, 135, 0))
for i, img in enumerate(E.values()): sheet.paste(cell(img, EYES), (i % 2 * ew, i // 2 * eh))
for i, img in enumerate(M.values()): sheet.paste(cell(img, MOUTH), (ew + i % 3 * mw, 2 * eh + i // 3 * mh))
out = ROOT / "src" / "models" / "kouhou_face.webp"
sheet.save(out, quality=92, method=6, exact=True)
print("目", list(E), (ew, eh), "口", list(M), (mw, mh), "全体", sheet.size, out.stat().st_size // 1024, "KB")
if len(sys.argv) > 3:
    looks = [("normal", "smile"), ("happy", "open"), ("surprised", "round"), ("worried", "worried"), ("happy", "grin"), ("normal", "talk")]
    o = Image.new("RGB", (3 * 700, 2 * 560))
    for i, (e, m) in enumerate(looks):
        f = plate.copy()
        for box, img in ((EYES, E[e]), (MOUTH, M[m])): f.paste(img.crop(box), box[:2])
        o.paste(f.crop((250, 480, 1720, 1600)).resize((690, 526)), (i % 3 * 700, i // 3 * 560))
    o.save(Path(sys.argv[3]) / "faces.png")
