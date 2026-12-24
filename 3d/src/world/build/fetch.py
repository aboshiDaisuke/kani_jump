"""CC0 素材を Poly Haven から取ってくる。  python3 fetch.py <キャッシュ先>

取得するのは manifest.py にある物だけ。すでにある物は取り直さない。
"""
import json
import subprocess
import sys
from pathlib import Path

import manifest as M

CACHE = Path(sys.argv[1]).resolve()
UA = "asset-fetch/1.0"


def get(url, path=None, size=None):
    """size (公表バイト数) と合わない物は、途中で切れたとみなして取り直す"""
    if path is not None and path.exists() and path.stat().st_size == (size or path.stat().st_size) > 0:
        return
    cmd = ["curl", "-sSfL", "-m", "300", "--retry", "3", "-A", UA, url]
    if path is None:
        return subprocess.run(cmd, check=True, capture_output=True).stdout
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([*cmd, "-o", str(path)], check=True)
    if size and path.stat().st_size != size:
        sys.exit(f"大きさが合わない: {path}")
    print("  ", path.name, path.stat().st_size // 1024, "KB")


def files(asset):
    p = CACHE / "index" / f"{asset}.json"
    get(f"https://api.polyhaven.com/files/{asset}", p)
    return json.loads(p.read_text())


def texture(asset, res):
    f = files(asset)
    for key, short in (("Diffuse", "col"), ("nor_gl", "nor"), ("Rough", "rough"), ("AO", "ao")):
        if key in f:
            entry = f[key].get(res) or f[key]["1k"]
            get(entry["jpg"]["url"], CACHE / "tex" / f"{asset}_{short}_{res}.jpg", entry["jpg"]["size"])


for name, asset, *_ in M.LAYERS:
    if asset:
        texture(asset, "1k")
for layers in M.GROUNDS.values():
    for _, asset, *_ in layers:
        texture(asset, "2k")
for asset in M.HDRIS.values():
    f = files(asset)["hdri"]["4k"]
    get(f["hdr"]["url"], CACHE / "hdri" / f"{asset}.hdr", f["hdr"]["size"])
for asset in M.MODELS:
    f = files(asset)["blend"]["1k"]["blend"]
    base = CACHE / "models" / asset
    get(f["url"], base / f"{asset}.blend", f["size"])
    for rel, sub in f.get("include", {}).items():
        if ".." not in Path(rel).parts:
            get(sub["url"], base / rel, sub["size"])
print("done")
