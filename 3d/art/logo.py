"""タイトルのロゴ「カニジャンプ」の文字の形を src/logo.json に書き出す。色や並べ方は src/logo-html.js。

    pip install fonttools skia-pathops
    python3 art/logo.py

文字は Cherry Bomb One (Google Fonts・SIL Open Font License)。使う 6 文字だけを取ってくる。
d は輪郭。横の真ん中・足もとが (0, 0)、上がマイナス、1000 で 1 文字の大きさ。w・h は文字の幅と高さ。
"""
import io
import json
import re
import subprocess
import urllib.parse
from pathlib import Path

import pathops
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

TEXT = "カニジャンプ"
OUT = Path(__file__).resolve().parent.parent / "src" / "logo.json"


def fetch(url):  # 古いブラウザのふりをすると、ttf で返ってくる
    return subprocess.run(["curl", "-sSfL", "-m", "60", "-A", "Mozilla/4.0", url], check=True, capture_output=True).stdout


css = fetch("https://fonts.googleapis.com/css2?" + urllib.parse.urlencode({"family": "Cherry Bomb One", "text": TEXT})).decode()
font = TTFont(io.BytesIO(fetch(re.search(r"url\((https://[^)]+)\)", css).group(1))))
glyphs, cmap, k = font.getGlyphSet(), font.getBestCmap(), 1000 / font["head"].unitsPerEm
letters = []
for ch in TEXT:
    glyph = glyphs[cmap[ord(ch)]]
    bounds = BoundsPen(glyphs)
    glyph.draw(bounds)
    x0, y0, x1, y1 = (v * k for v in bounds.bounds)
    shape = pathops.Path()  # 「プ」などは部品が重なっているので、1 つの輪郭にまとめる
    glyph.draw(TransformPen(shape.getPen(glyphSet=glyphs), (k, 0, 0, -k, -(x0 + x1) / 2, y0)))
    shape.simplify()
    path = SVGPathPen(glyphs, ntos=lambda v: str(round(v)))
    shape.draw(path)
    letters.append({"c": ch, "d": path.getCommands(), "w": round(x1 - x0), "h": round(y1 - y0)})
OUT.write_text(json.dumps(letters, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(OUT.name, OUT.stat().st_size, "B", [(g["c"], g["w"], g["h"]) for g in letters])
