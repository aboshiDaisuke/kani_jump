"""写真素材をゲーム用に縮めて束ねる。  python3 pack.py <キャッシュ> <出力先 src/world/tex> [作業先 (signs.png・decals.png・foliage/)]

  layers_c.webp / layers_n.webp      小物用 512px の層を格子に並べた物 (色 / 法線xy+粗さ)
  ground_<世界>_c.webp / _n.webp     地面用 (色は 1024px、法線は 512px の層を縦に 3 枚)
  foliage.webp                       foliage.py が焼いた葉のマスを並べた物 (透過つき)
  signs.webp / decals.webp           看板と、地面に置く透過の絵
  layers.json                        層の名前と実寸 (JS と Blender の両方が読む)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

import manifest as M

CACHE, OUT = Path(sys.argv[1]).resolve() / "tex", Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
COLS = 6


def load(asset, short, res, size, mode="RGB"):
    p = CACHE / f"{asset}_{short}_{res}.jpg"
    if not p.exists():
        return None
    im = Image.open(p).convert(mode).resize((size, size), Image.LANCZOS)
    return np.asarray(im, dtype=np.float32) / 255


def grade(col, ao, how, mean, contrast):
    """平均色と濃淡をそろえる。AO は少しだけ焼き込んで、遠目でも凹凸が残るようにする"""
    if ao is not None:
        col = col * (0.55 + 0.45 * ao[..., None])
    lum = col @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    keep = {"keep": 1.0, "tint": 0.12, "gray": 0.0}[how]
    col = lum[..., None] * (1 - keep) + col * keep
    m = col.mean((0, 1))
    target = np.array(mean, dtype=np.float32) / 255 if mean else m
    return np.clip(target * (1 + (col / m - 1) * contrast), 0, 1)


def tile_noise(n, seed, octaves=5, base=8):
    """継ぎ目のない雑音 (0..1)"""
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32)
    amp = 1.0
    for o in range(octaves):
        c = base * 2**o
        if c > n:
            break
        g = rng.random((c, c), dtype=np.float32)
        g = np.pad(g, 2, mode="wrap")
        im = Image.fromarray(g).resize(((c + 4) * n // c, (c + 4) * n // c), Image.BICUBIC)
        k = 2 * n // c
        out += np.asarray(im)[k:k + n, k:k + n] * amp
        amp *= 0.5
    return (out - out.min()) / (out.max() - out.min())


def height_to_normal(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * strength
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def generated(name, n):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    noise = tile_noise(n, 3)
    if name == "plain":
        col = np.repeat((0.965 + 0.035 * noise)[..., None], 3, -1)
        return col, height_to_normal(noise, 0.6), 0.42 + 0.16 * noise
    if name == "washi":  # 竹ひごの横骨に紙を張ったちょうちん
        rib = np.abs(((y * 8) % 1) - 0.5) * 2
        fiber = tile_noise(n, 9, 6, 16)
        shade = 0.8 + 0.2 * np.sqrt(np.clip(1 - rib**6, 0, 1))
        col = np.repeat((shade * (0.92 + 0.08 * fiber))[..., None], 3, -1)
        return col, height_to_normal(np.sqrt(np.clip(1 - rib**2, 0, 1)) * 9 + fiber * 0.6, 1.0), np.full((n, n), 0.75, np.float32)
    strand = ((x + y) * 3) % 1  # 斜めによった縄
    bulge = np.sqrt(np.clip(1 - (strand * 2 - 1) ** 2, 0, 1))
    fiber = tile_noise(n, 5, 6, 32)
    col = (0.35 + 0.65 * bulge) * (0.8 + 0.2 * fiber)
    return np.repeat(col[..., None], 3, -1), height_to_normal(bulge * 14 + fiber * 2, 1.0), np.full((n, n), 0.9, np.float32)


def layer(spec, res, size_c, size_n):
    name, asset, _, how, mean, contrast = spec
    if asset is None:
        col, nor, rough = generated(name, size_c)
        return col, np.dstack([nor[..., 0], nor[..., 1], rough])
    ao = load(asset, "ao", res, size_c, "L")
    col = grade(load(asset, "col", res, size_c), ao, how, mean, contrast)
    nor = load(asset, "nor", res, size_n)
    rough = load(asset, "rough", res, size_n, "L")
    if rough is None:
        rough = np.full((size_n, size_n), 0.8, np.float32)
    return col, np.dstack([nor[..., 0], nor[..., 1], rough])


def save(arr, name, quality, extra=()):
    with tempfile.TemporaryDirectory() as t:
        png = Path(t) / "a.png"
        Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8)).save(png, compress_level=1)
        out = OUT / name
        subprocess.run(["cwebp", "-quiet", "-m", "6", "-sharp_yuv", "-q", str(quality), *extra, str(png), "-o", str(out)], check=True)
        print(f"{name:28} {arr.shape[1]}x{arr.shape[0]}  {out.stat().st_size // 1024} KB")


S = 512
rows = (len(M.LAYERS) + COLS - 1) // COLS
grid_c, grid_n = np.zeros((rows * S, COLS * S, 3), np.float32), np.full((rows * S, COLS * S, 3), 0.5, np.float32)
for i, spec in enumerate(M.LAYERS):
    c, n = layer(spec, "1k", S, S)
    y, x = i // COLS * S, i % COLS * S
    grid_c[y:y + S, x:x + S], grid_n[y:y + S, x:x + S] = c, n
save(grid_c, "layers_c.webp", 54)
save(grid_n, "layers_n.webp", 46)

for world, specs in M.GROUNDS.items():
    parts = [layer(s, "2k", 1024, 512) for s in specs]
    save(np.concatenate([p[0] for p in parts]), f"ground_{world}_c.webp", 44)
    save(np.concatenate([p[1] for p in parts]), f"ground_{world}_n.webp", 62)



def bleed(rgba):
    """透明な所へ近くの葉の色を広げて、縮小したときに縁が黒ずまないようにする"""
    out = rgba.copy()
    a = rgba[..., 3:4]
    level = np.concatenate([rgba[..., :3] * a, a], -1)
    pyramid = []
    while level.shape[0] > 1 and level.shape[1] > 1:
        level = (level[0::2, 0::2] + level[1::2, 0::2] + level[0::2, 1::2] + level[1::2, 1::2]) / 4
        pyramid.append(level)
    fill = pyramid[-1][..., :3] / np.maximum(pyramid[-1][..., 3:4], 1e-6)
    for lv in reversed(pyramid[:-1]):
        fill = fill.repeat(2, 0).repeat(2, 1)
        k = np.clip(lv[..., 3:4] * 8, 0, 1)
        fill = fill * (1 - k) + lv[..., :3] / np.maximum(lv[..., 3:4], 1e-6) * k
    fill = fill.repeat(2, 0).repeat(2, 1)
    k = np.clip(a * 4, 0, 1)
    out[..., :3] = rgba[..., :3] * k + fill * (1 - k)
    return out


def water(n=512):
    """海面。RG = さざ波の法線、B = 泡の網目"""
    rng = np.random.default_rng(4)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    h = np.zeros((n, n), np.float32)
    for _ in range(90):
        k = rng.integers(2, 26) * (1 if rng.random() < 0.5 else -1), rng.integers(-14, 15)
        m = (k[0] ** 2 + k[1] ** 2) ** 0.5
        h += np.sin(2 * np.pi * (k[0] * x + k[1] * y) + rng.random() * 6.28) / m**1.25
    crest = np.exp(h / h.std() * 0.8)  # 山をとがらせる
    nor = height_to_normal(crest / crest.std() * 3.2, 1.0)
    pts = rng.random((210, 2)).astype(np.float32)
    f1, f2 = np.full((n, n), 9.0, np.float32), np.full((n, n), 9.0, np.float32)
    wx, wy = x + 0.02 * np.sin(2 * np.pi * (3 * y + x)), y + 0.02 * np.sin(2 * np.pi * (2 * x - y))
    for px, py in pts:
        dx, dy = np.abs(wx - px) % 1, np.abs(wy - py) % 1
        d = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy))
        f2 = np.minimum(f2, np.maximum(f1, d))
        f1 = np.minimum(f1, d)
    web = np.clip(1 - (f2 - f1) * 42, 0, 1) ** 1.3
    foam = np.clip(web * 0.8 + 0.5 * (tile_noise(n, 12, 6, 16) - 0.35), 0, 1)
    return np.dstack([nor[..., 0], nor[..., 1], foam])


save(water(), "water.webp", 80)


def grime(n, seed):
    """写真のコンクリートの濃淡を、汚れやかすれの型として使う (平均 1)"""
    im = Image.open(CACHE / "concrete_wall_006_col_1k.jpg").convert("L").resize((n, n), Image.LANCZOS)
    g = np.roll(np.asarray(im, np.float32), seed, (0, 1))
    return g / g.mean()


WORK = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None
if WORK:
    signs = np.asarray(Image.open(WORK / "signs.png").convert("RGBA"), np.float32) / 255
    cells = json.loads((Path(__file__).resolve().parent.parent / "sign_cells.json").read_text())
    dirt = np.ones(signs.shape[:2], np.float32)
    dirt[:] = 1 + (np.clip(grime(2048, 0), 0.5, 1.4) - 1) * 0.4
    for name, (x, y, w, h) in cells["cells"].items():  # 拾う物と店の中はきれいなまま
        if name[:2] in ("L_", "g_") or name in ("x2", "face_robot", "window_lit"):
            dirt[y:y + h, x:x + w] = 1
    signs = signs.copy()
    signs[..., :3] = np.clip(signs[..., :3] * dirt[..., None], 0, 1)
    save(signs, "signs.webp", 70, ["-alpha_q", "60"])
    dec = np.asarray(Image.open(WORK / "decals.png").convert("RGBA"), np.float32).copy() / 255
    spec = json.loads((Path(__file__).resolve().parent.parent / "decal_cells.json").read_text())
    worn = np.clip((grime(1024, 300) - 0.62) * 3.2, 0, 1) * 0.55 + 0.4 * np.clip((tile_noise(1024, 6, 6, 32) - 0.3) * 4, 0, 1)
    for name in spec["worn"]:
        x, y, w, h = spec["cells"][name]
        dec[y:y + h, x:x + w, 3] *= np.clip(worn[y:y + h, x:x + w], 0, 1)
    save(bleed(dec), "decals.webp", 74, ["-alpha_q", "100", "-exact"])
    CELLS = WORK / "foliage"
    spec = json.loads((Path(__file__).resolve().parent.parent / "foliage_cells.json").read_text())
    atlas = np.zeros((spec["size"], spec["size"], 4), np.float32)
    for name, (x, y, w, h) in spec["cells"].items():
        im = Image.open(CELLS / f"{name}.png").convert("RGBA")
        cell = np.asarray(im, np.float32) / 255
        cell[[0, 1, -2, -1], :, 3] = 0  # となりのマスへにじませない
        cell[:, [0, 1, -2, -1], 3] = 0
        atlas[y:y + h, x:x + w] = bleed(cell)
    save(atlas, "foliage.webp", 62, ["-alpha_q", "70", "-exact"])

(OUT / "layers.json").write_text(json.dumps({
    "size": S, "cols": COLS,
    "names": [s[0] for s in M.LAYERS],
    "metres": [s[2] for s in M.LAYERS],
    "ground": {w: [s[2] for s in v] for w, v in M.GROUNDS.items()},
}, ensure_ascii=False, indent=1) + "\n")
