"""京都: 紅葉の秋の午後 の小物と障害物。正面は -Y。"""
from shapes import *

for name, size in (("kyoto_low", (1.9, 0.7, 0.95)), ("kyoto_bar", (2.2, 0.3, 2.5)), ("kyoto_wall", (2.0, 3.2, 3.6)), ("kyoto_mover", (1.7, 1.9, 1.35)), ("gate_kyoto", (0.6, 0.6, 5)), ("kyoto_sill", (8, 0.3, 0.05))):
    p = Prop(name)
    p.add(box(*size).at(0, 0, 0.85 if name.endswith("_bar") else 0).mat("plain", "#b0a090", 0.6))
