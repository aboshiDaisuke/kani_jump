"""広報ちゃんの表情の絵を作る。

    python3 art/kouhou_face.py <Tripo の GLB> [確認用の絵を置くフォルダ]        (numpy・scipy・pillow)

3D の顔を正面から平らに起こし、目・眉・口だけを描き替えて、src/models/kouhou_face.webp に並べる。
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
EYES, MOUTH = (330, 530, 1640, 1140), (800, 1285, 1170, 1475)  # 描き替える範囲 (px)
SCALE = 0.6
MID = 985  # 顔の真ん中 (px)
INK = (52, 33, 30)
BROW = (72, 42, 34)
LIP = (164, 40, 44)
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


def brows(img, tilt=0, lift=0):
    """tilt: 内側を何 px 上げるか"""
    def go(d):
        for p in both([(560, 606 + tilt * 0.9 - lift), (650, 562 + tilt * 0.3 - lift), (770, 560 - tilt * 0.4 - lift), (880, 604 - tilt - lift)]):
            stroke(d, p, 25, BROW, (0.15, 0.35))
    return paint(img, go)


def eyes(plate):
    size = plate.size
    lids = [(345, 890), (385, 780), (470, 715), (600, 700), (740, 712), (815, 790), (815, 960), (770, 1080), (660, 1135), (520, 1128), (440, 1060), (385, 960)]
    brow = [(500, 640), (520, 560), (640, 535), (960, 535), (985, 600), (985, 760), (830, 760), (780, 700), (600, 660)]
    clean = wipe(plate, shape(size, lambda d: [d.polygon(p, fill=255) for p in (brow, [(2 * MID - x, y) for x, y in brow if x > 505] )]))
    bare = wipe(clean, shape(size, lambda d: [d.polygon(p, fill=255) for p in both(lids)]), 500)

    def happy(d):
        for p in both([(398, 1004), (476, 866), (735, 860), (812, 1010)]): stroke(d, p, 46, INK, (0.3, 0.12))
        for p in both([(424, 946), (396, 962), (362, 962), (394, 984), (412, 984)]): d.polygon(p, fill=INK)  # 目じりのまつげ
        for p in both([(470, 838), (540, 784), (680, 780), (755, 832)]): stroke(d, p, 9, (150, 104, 86), (0.1, 0.1))  # ふたえ

    def blink(d):
        for p in both([(394, 950), (466, 1066), (712, 1072), (804, 968)]): stroke(d, p, 44, INK, (0.3, 0.12))
        for p in both([(408, 962), (384, 968), (356, 962), (388, 996), (424, 1000)]): d.polygon(p, fill=INK)

    # びっくり: 白目を広く塗り直し、元の黒目を小さくして置く
    wide = clean.copy()
    shade = np.clip((np.indices((size[1], size[0]))[0] - 815) / 90, 0, 1)[..., None]
    white = Image.fromarray((np.array((186, 176, 178)) * (1 - shade) + np.array((236, 232, 232)) * shade).astype(np.uint8))
    inside = curve([(446, 985), (462, 870), (545, 815), (640, 812)]) + curve([(640, 812), (730, 812), (783, 890), (780, 975)]) + curve([(780, 975), (770, 1075), (705, 1117), (630, 1117)]) + curve([(630, 1117), (530, 1112), (455, 1060), (446, 985)])
    wide.paste(white, mask=shape(size, lambda d: [d.polygon(p, fill=255) for p in both(inside)]).filter(ImageFilter.GaussianBlur(1.2)))
    for cx in (632, 1338):
        cy, rx, ry, k = 962, 127, 152, 0.86
        box = (cx - rx, cy - ry, cx + rx, cy + ry)
        small = (round(2 * rx * k), round(2 * ry * k))
        m = Image.new("L", (rx * 2, ry * 2), 0)
        ImageDraw.Draw(m).ellipse((5, 5, rx * 2 - 6, ry * 2 - 6), fill=255)
        wide.paste(clean.crop(box).resize(small, Image.LANCZOS), (cx - small[0] // 2, cy - small[1] // 2), m.resize(small, Image.LANCZOS))
    wide = paint(wide, lambda d: [stroke(d, p, 7, (128, 84, 70), (0.2, 0.2)) for p in both([(500, 1078), (570, 1130), (690, 1130), (752, 1072)])])
    return {
        "normal": brows(clean), "blink": brows(paint(bare, blink), lift=-4), "happy": brows(paint(bare, happy), lift=-30),
        "surprised": brows(wide, lift=22), "worried": brows(clean, tilt=42, lift=2),
    }


def mouths(plate):
    bare = wipe(plate, shape(plate.size, lambda d: d.rounded_rectangle((815, 1305, 1155, 1405), 40, fill=255)))
    skin = lambda draw: paint(bare, draw)

    def bowl(w, top, depth, sag, tongue):
        """上がまっすぐで下が丸い、開いた口"""
        def go(d):
            edge = curve([(MID - w, top), (MID, top + sag), (MID + w, top)]) + curve([(MID + w, top), (MID + w * 0.8, top + depth * 1.3), (MID - w * 0.8, top + depth * 1.3), (MID - w, top)])
            d.polygon(edge, fill=(118, 26, 34))
            if tongue:
                low = [(MID + (x - MID) * 0.94, y) for x, y in curve([(MID + w, top), (MID + w * 0.8, top + depth * 1.3), (MID - w * 0.8, top + depth * 1.3), (MID - w, top)])[17:43]]
                d.polygon(low + curve([low[-1], (MID - w * 0.3, top + depth * 0.36), (MID + w * 0.3, top + depth * 0.36), low[0]]), fill=(224, 112, 108))
            for a, b in zip(edge, edge[1:] + edge[:1]): d.line((*a, *b), fill=LIP, width=8)
        return go

    def oval(d):
        d.ellipse((MID - 41, 1312, MID + 41, 1416), fill=LIP)
        d.ellipse((MID - 33, 1320, MID + 33, 1408), fill=(118, 26, 34))
        d.ellipse((MID - 23, 1376, MID + 23, 1406), fill=(224, 112, 108))
    return {
        "smile": plate, "open": skin(bowl(124, 1320, 122, 24, True)), "talk": skin(bowl(100, 1330, 64, 20, True)), "round": skin(oval),
        "worried": skin(lambda d: stroke(d, [(MID - 66, 1374), (MID - 24, 1330), (MID + 24, 1330), (MID + 66, 1374)], 11, LIP, (0.5, 0.5))),
        "grin": skin(lambda d: stroke(d, [(MID - 138, 1322), (MID - 76, 1392), (MID + 76, 1392), (MID + 138, 1322)], 13, LIP, (0.5, 0.5))),
    }


def cell(img, box):
    c = img.crop(box)
    w, h = round(c.width * SCALE), round(c.height * SCALE)
    c = c.resize((w, h), Image.LANCZOS).convert("RGBA")
    y, x = np.indices((h, w))
    edge = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / 14  # はしは、下の顔へ とけこませる
    c.putalpha(Image.fromarray((np.clip(edge - 0.2, 0, 1) * 255).astype(np.uint8)))
    return c


plate = flatten(sys.argv[1])
E, M = eyes(plate), mouths(plate)
ew, eh = cell(plate, EYES).size
mw, mh = cell(plate, MOUTH).size
sheet = Image.new("RGBA", (ew * 2, eh * 3), (200, 160, 135, 0))
for i, img in enumerate(E.values()): sheet.paste(cell(img, EYES), (i % 2 * ew, i // 2 * eh))
for i, img in enumerate(M.values()): sheet.paste(cell(img, MOUTH), (ew + i % 3 * mw, 2 * eh + i // 3 * mh))
out = ROOT / "src" / "models" / "kouhou_face.webp"
sheet.save(out, quality=92, method=6, exact=True)
print("目", list(E), (ew, eh), "口", list(M), (mw, mh), "全体", sheet.size, out.stat().st_size // 1024, "KB")
if len(sys.argv) > 2:
    looks = [("normal", "smile"), ("happy", "open"), ("surprised", "round"), ("worried", "worried"), ("blink", "smile"), ("normal", "talk")]
    o = Image.new("RGB", (3 * 700, 2 * 560))
    for i, (e, m) in enumerate(looks):
        f = plate.copy()
        for box, img in ((EYES, E[e]), (MOUTH, M[m])): f.paste(img.crop(box), box[:2])
        o.paste(f.crop((250, 480, 1720, 1600)).resize((690, 526)), (i % 3 * 700, i // 3 * 560))
    o.save(Path(sys.argv[2]) / "faces.png")
