"""ニューヨーク: 青い夜 の小物と障害物。正面は -Y。"""
from shapes import *

for name, size in (("newyork_low", (1.9, 0.7, 0.95)), ("newyork_bar", (2.2, 0.3, 2.5)), ("newyork_wall", (2.0, 3.2, 3.6)), ("newyork_mover", (1.7, 1.9, 1.35)), ("gate_newyork", (0.6, 0.6, 5)), ("newyork_sill", (8, 0.3, 0.05))):
    p = Prop(name)
    p.add(box(*size).at(0, 0, 0.85 if name.endswith("_bar") else 0).mat("plain", "#b0a090", 0.6))
