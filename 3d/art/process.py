"""ゲームの中で撮った絵 (art/*.png) から、アイコン・共有画像・入口ページの絵を作る。

    python3 art/process.py

mikuchan_pink.png  背景が透明なみくちゃん (dev/icon.html で作る)
ogp_mikuchan.png   スタート画面のムービーの 1 コマ
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT / "art"
ICONS = ROOT / "public" / "icons"
IMG = ROOT / "public" / "img"
PORTAL = ROOT.parent / "portal-assets"
for d in (ICONS, IMG):
    d.mkdir(parents=True, exist_ok=True)

miku = Image.open(ART / "mikuchan_pink.png").convert("RGBA")
miku = miku.crop(miku.getbbox())


def icon(width):
    """海辺の色の上に立つみくちゃん。width: 絵の幅に対する、みくちゃんの幅"""
    n = 1024
    top, low, sand = (58, 160, 248), (178, 228, 255), (250, 222, 160)
    im = Image.new("RGB", (n, n))
    d = ImageDraw.Draw(im)
    shore = int(n * 0.70)
    for y in range(n):
        k = min(1, y / shore)
        d.line([(0, y), (n, y)], fill=tuple(round(a + (b - a) * k) for a, b in zip(top, low)) if y < shore else sand)
    w = int(n * width)
    h = round(miku.height * w / miku.width)
    x, y = (n - w) // 2, (n - h) // 2 + int(n * 0.01)
    shadow = Image.new("L", (n, n), 0)
    ImageDraw.Draw(shadow).ellipse([n / 2 - w * 0.36, y + h * 0.90, n / 2 + w * 0.36, y + h * 1.06], fill=120)
    im.paste((120, 82, 50), (0, 0), shadow.filter(ImageFilter.GaussianBlur(18)))
    body = miku.resize((w, h), Image.LANCZOS)
    im.paste(body, (x, y), body)
    return im


full, safe = icon(0.90), icon(0.70)  # safe: 丸く切り抜かれても欠けない大きさ
for size, name in ((512, "icon-512"), (192, "icon-192"), (180, "apple-touch-icon"), (64, "favicon-64")):
    full.resize((size, size), Image.LANCZOS).save(ICONS / f"{name}.png", optimize=True)
safe.resize((512, 512), Image.LANCZOS).save(ICONS / "icon-maskable-512.png", optimize=True)

Image.open(ART / "ogp_mikuchan.png").convert("RGB").resize((1200, 630), Image.LANCZOS).save(
    IMG / "ogp.jpg", quality=84, optimize=True, progressive=True)

if PORTAL.exists():  # 入口ページのカード
    side = max(miku.size)
    sq = Image.new("RGBA", (side, side))
    sq.paste(miku, ((side - miku.width) // 2, (side - miku.height) // 2))
    sq.resize((300, 300), Image.LANCZOS).save(PORTAL / "kani-3d.webp", quality=90, method=6)

for p in sorted([*ICONS.iterdir(), *IMG.iterdir()]):
    print(f"{p.relative_to(ROOT)}  {p.stat().st_size // 1024} KB")
