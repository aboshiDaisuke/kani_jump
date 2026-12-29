"""世界の小物・障害物・拾える物のモデルを作る。

    blender -b --factory-startup -P blender/build_assets.py -- src/models [gotanda kyoto paris newyork cyber pals_kyoto pals_paris pals_newyork pals_cyber beach town festival snow critters flock items]

形は src/world/build/props_*.py、道具は src/world/build/kit.py にある。
できる glb は量子化した専用の頂点形式 (kit.py の先頭を参照) で、src/world/assets.js が読む。
テクスチャの作り方は src/world/build/README.md。
"""
import importlib
import os
import sys

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src", "world", "build"))

import kit

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = os.path.abspath(argv[0] if argv else os.path.join(ROOT, "src", "models"))
for name in argv[1:] or ("gotanda", "kyoto", "paris", "newyork", "cyber", "pals_kyoto", "pals_paris", "pals_newyork", "pals_cyber", "beach", "town", "festival", "snow", "critters", "flock", "items"):
    before = set(kit.REGISTRY)
    importlib.import_module(f"props_{name}")
    kit.export(os.path.join(out, f"{name}.glb"), [k for k in kit.REGISTRY if k not in before])
