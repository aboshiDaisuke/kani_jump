"""タコ船長 (海のボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_beach.py -- src/models/boss_beach.glb

つるんとした肌のタコに、フェルトの船長の帽子とスカーフ。足 (Leg) は まっすぐな 1 本だけ作り、ゲーム側で 8 本に増やして曲げる。
Leg・Foot・Wheel・Glass は原点を付け根にして置く (骨ではない)。
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_kit import *  # noqa: E402,F403
from boss_kit import mats  # noqa: E402

SKIN, DEEP, SPOT, CUP = srgb(0x8A3FB0), srgb(0x5A2388), srgb(0xC48BE0), srgb(0xFFB9A0)
NAVY, GOLD, RED, CREAM, WOOD = srgb(0x22305C), srgb(0xFFC44A), srgb(0xD2202B), srgb(0xFFF3DC), srgb(0xB06A34)
mix = lambda a, c, t: tuple(np.array(a) * (1 - t) + np.array(c) * t)
clamp = lambda v: min(1.0, max(0.0, v))
SPOTS = [((x, y, z), r) for x, y, z, r in ((0.40, 1.52, 0.36, 0.085), (0.52, 1.36, 0.20, 0.055), (-0.44, 1.60, 0.28, 0.070), (-0.54, 1.38, 0.18, 0.090), (0.30, 1.66, 0.38, 0.045), (-0.30, 1.72, 0.34, 0.050),
                                          (0.50, 1.50, -0.25, 0.11), (-0.48, 1.45, -0.30, 0.10), (0.15, 1.55, -0.55, 0.12), (-0.20, 1.25, -0.52, 0.09), (0.28, 1.15, -0.45, 0.07), (0.0, 1.78, -0.38, 0.08))]


def skin(p):
    c = mix(DEEP, SKIN, clamp((p[1] - 0.45) / 0.7 + 0.25 * speckle(p, 3)))
    for q, r in SPOTS:
        d = np.linalg.norm(np.array(p) - q)
        c = mix(c, SPOT, clamp((r - d) / 0.030 + 0.5))
    return c


def make_head():
    bone("Body", (0, 0.30, 0))
    bone("Head", (0, 0.72, 0))
    lumps = [ball("mantle", O, (0, 1.40, -0.06), (0.610, 0.620, 0.560), None, (1, 1, 1), 40, 28),
             ball("face", O, (0, 1.05, 0.08), (0.540, 0.350, 0.450), None, (1, 1, 1), 32, 20),
             ball("neck", O, (0, 0.76, 0.02), (0.400, 0.260, 0.360), None, (1, 1, 1), 28, 16)]
    for s in (-1, 1):
        lumps.append(ball("cheek", O, (s * 0.30, 0.98, 0.26), (0.220, 0.180, 0.200), None, (1, 1, 1), 24, 14))
    head = thin(blend(lumps, 0.020, 8), 26000)
    tree = bvh_of([head])
    put("Head", "Skin", paint(head, skin))
    eyelids(tree, 0.215, 1.235, 0.165, mix(SKIN, DEEP, 0.45), srgb(0x2C0F48), "Skin", srgb(0x2C0F48), sink=0.20, brow=0.070)
    grin(tree, "Head", 0.965, 0.255, 0.125, srgb(0x2C0F48), teeth=7, lift=0.045, gold=5)

    # スカーフ
    neck = bvh_of([head])
    ring = []
    for a in np.linspace(0, 2 * math.pi, 64, endpoint=False):
        d = np.array((math.sin(a), 0, math.cos(a)))
        hit = neck.ray_cast(b(d * 3 + (0, 0.735, 0)), b(-d))[0]
        ring.append(g(hit) + d * 0.022 + (0, -0.05 * max(0, math.cos(a)), 0))
    dots = lambda p: CREAM if (math.sin(math.atan2(p[0], p[2]) * 22) * math.sin(p[1] * 85)) > 0.72 else RED
    put("Head", "Felt", paint(tube("scarf", O, ring, 0.070, mats["Felt"], RED, nv=18, close=True, flat=0.62, up=(0, 0.0, 1)), dots))
    k = ring[0] + (0.0, 0.0, 0.05)
    put("Head", "Felt", ball("knot", O, k, (0.070, 0.058, 0.050), mats["Felt"], RED, 18, 12))
    for s in (-1, 1):
        put("Head", "Felt", paint(tube("end", O, spline([k, k + (s * 0.085, -0.065, 0.030), k + (s * 0.150, -0.175, 0.020)], 12), np.linspace(0.030, 0.072, 12), mats["Felt"], RED, nv=12, flat=0.28), dots))
    # 足の付け根をかくす、すそ
    skirt = lathe("skirt", O, [(0.0, 0.62), (0.34, 0.62), (0.43, 0.52), (0.47, 0.42), (0.42, 0.34), (0.0, 0.32)], 48, mats["Felt"], DEEP, closed=True)
    put("Body", "Skin", paint(reshape(skirt, lambda p: p * (1, 1, 0.92)), skin))


def make_hat():
    """つばを 3 方向に折り上げた、船長の帽子"""
    seat = Seat((0.0, 1.800, -0.05), back=7, roll=-6)
    fold = lambda a: 0.5 + 0.5 * math.cos(3 * a)  # 正面・左右のうしろで高く、角でさがる

    def brim(v):
        out = []
        for x, y, z in np.asarray(v, float):
            r, a = math.hypot(x, z), math.atan2(x, z)
            k = clamp((r - 0.40) / 0.32)
            h = 0.34 * k ** 1.1 * (0.30 + 0.70 * fold(a))
            r2 = r - 0.20 * k * fold(a) + 0.08 * k * (1 - fold(a))
            out.append((r2 * math.sin(a), y + h, r2 * math.cos(a)))
        return seat(out)
    prof = [(0.0, 0.0)] + [(r, 0.0) for r in np.linspace(0.30, 0.70, 12)] + [(0.715, 0.018)] + [(r, 0.036) for r in np.linspace(0.70, 0.30, 12)] + [(0.0, 0.036)]
    put("Head", "Felt", lathe("brim", brim, prof, 96, mats["Felt"], NAVY, closed=True))
    put("Head", "Gold", tube("trim", brim, [(math.sin(a) * 0.715, 0.018, math.cos(a) * 0.715) for a in np.linspace(0, 2 * math.pi, 120, endpoint=False)], 0.022, mats["Gold"], GOLD, nv=8, close=True))
    put("Head", "Felt", lathe("crown", seat, [(0.44, 0.0), (0.435, 0.10), (0.40, 0.20), (0.31, 0.285), (0.17, 0.325), (0.0, 0.335)], 56, mats["Felt"], NAVY, closed=True))
    # 正面の いかりの印
    front = brim([(0, 0.0, 0.60)])[0]
    n = unit(np.array((0.0, -0.10, 1.0)))
    m = facing(front + n * 0.045 + (0, 0.01, 0), n)
    T = lambda pts, r: put("Head", "Gold", tube("anchor", m, pts, r, mats["Gold"], GOLD, nv=10))
    T([(0, 0.085, 0), (0, -0.100, 0)], 0.0165)
    T([(-0.060, 0.045, 0), (0.060, 0.045, 0)], 0.0145)
    T([(math.sin(a) * 0.100, -0.005 - math.cos(a) * 0.095, 0) for a in np.linspace(-1.25, 1.25, 18)], [0.006] + [0.017] * 16 + [0.006])
    put("Head", "Gold", tube("eyelet", m, [(math.sin(a) * 0.027, 0.112 + math.cos(a) * 0.027, 0) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], 0.010, mats["Gold"], GOLD, nv=8, close=True))


LENGTH = 1.55
radius = lambda t: 0.128 * (1 - t) ** 0.72 + 0.022


def leg_color(p):
    back = clamp(0.5 - p[2] / (radius(clamp(p[1] / LENGTH)) * 1.1))
    c = mix(mix(SKIN, SPOT, 0.55), SKIN, clamp(back * 1.6))
    c = mix(c, DEEP, 0.55 * clamp(speckle(p, 7) * 2.2 - 0.3) * back)
    return c


def cups(name, seat, t0, t1, n, path=None):
    """吸盤 2 列。path(t) → 中心, 前, 横, 半径"""
    out = []
    for i in range(n):
        t = t0 + (t1 - t0) * (i / (n - 1)) ** 0.92
        c, f, side, r = path(t)
        for s in (-1, 1):
            d = unit(f * 0.86 + side * s * 0.52)
            m = facing(c + d * r * 0.93, d)
            q = r * 0.40
            out.append(lathe("cup", lambda v, m=m: m(np.asarray(v)[:, [0, 2, 1]] * (1, -1, 1)), [(0.55 * q, -0.3 * q), (q, 0.0), (0.98 * q, 0.38 * q), (0.70 * q, 0.48 * q), (0.45 * q, 0.10 * q), (0.0, 0.02 * q)], 12, mats["Felt"], CUP, closed=True))
    for o in out:
        put(name, "Skin", o)


def make_leg():
    ts = np.linspace(0, 1, 60)
    o = tube("leg", O, [(0, t * LENGTH, 0) for t in ts], [radius(t) for t in ts], mats["Felt"], SKIN, nv=20)
    box_uv(o, FELT_SIZE)
    put("Leg", "Skin", paint(o, leg_color))
    cups("Leg", O, 0.10, 0.94, 15, lambda t: (np.array((0, t * LENGTH, 0)), np.array((0, 0, 1.0)), np.array((1.0, 0, 0)), radius(t)))


def make_foot():
    """砂から出た足の先。くるんと まいた、ふめる こぶ"""
    n = 90
    ts = np.linspace(0, 1, n)
    a = -0.5 + ts * 7.6
    r = 0.30 * (1 - ts) ** 0.8 + 0.055
    path = np.stack([np.zeros(n) + 0.04 * np.sin(ts * 5), 0.42 - np.cos(a) * r, np.sin(a) * r], 1)
    path = np.vstack([[(0, -0.30, -0.52), (0, -0.05, -0.42)], path[6:]])
    path = spline(path[[0, 1, *range(2, len(path), 3)]], 80)
    ts = np.linspace(0, 1, 80)
    rad = 0.205 * (1 - ts) ** 0.55 + 0.035
    o = tube("foot", O, path, rad, mats["Felt"], SKIN, nv=20)
    box_uv(o, FELT_SIZE)
    near = lambda p: int(np.argmin(np.linalg.norm(path - np.array(p), axis=1)))
    put("Foot", "Skin", paint(o, lambda p: mix(SPOT, SKIN, clamp(0.8 - speckle(p, 5)) * (0.4 + 0.6 * (1 - ts[near(p)])))))
    # 金の輪。ふむ所の めじるし
    i = 22
    t = unit(path[i + 1] - path[i - 1])
    x = np.array((1.0, 0, 0))
    y = np.cross(t, x)
    for off, r2 in ((-0.045, 0.026), (0.0, 0.034), (0.045, 0.026)):
        put("Foot", "Gold", tube("ring", O, [path[i] + t * off + (x * math.cos(q) + y * math.sin(q)) * (rad[i] + 0.012) for q in np.linspace(0, 2 * math.pi, 36, endpoint=False)], r2, mats["Gold"], GOLD, nv=10, close=True))


def grain(p):
    k = 0.5 + 0.5 * math.sin(p[0] * 60 + p[1] * 60 + 3 * speckle(p, 9))
    return tuple(np.array(WOOD) * (0.70 + 0.38 * k))


def make_goods():
    # かじ (z を正面に)
    ring = lambda r, w, c, kind, f=0.8: put("Wheel", kind, tube("rim", O, [(math.sin(a) * r, math.cos(a) * r, 0) for a in np.linspace(0, 2 * math.pi, 56, endpoint=False)], w, mats["Shiny"], c, nv=12, close=True, flat=f))
    paint(ring(0.245, 0.034, WOOD, "Shiny"), grain)
    ring(0.245, 0.014, GOLD, "Gold", 3.0)
    for i in range(8):
        d = np.array((math.sin(i * math.pi / 4), math.cos(i * math.pi / 4), 0))
        r = np.linspace(0.02, 0.385, 22)
        w = np.interp(r, [0.02, 0.10, 0.19, 0.24, 0.29, 0.34, 0.375, 0.385], [0.022, 0.016, 0.022, 0.024, 0.017, 0.028, 0.020, 0.004])
        put("Wheel", "Shiny", paint(tube("spoke", O, [d * q for q in r], w, mats["Shiny"], WOOD, nv=10), grain))
    put("Wheel", "Gold", ball("hub", O, (0, 0, 0), (0.070, 0.070, 0.050), mats["Gold"], GOLD, 20, 12))
    # 望遠鏡 (上へのびる)
    prof = [(0.0, -0.20), (0.052, -0.20), (0.060, -0.185), (0.052, -0.165), (0.046, -0.16), (0.046, 0.02)]
    put("Glass", "Gold", lathe("g1", O, prof + [(0.0, 0.02)], 28, mats["Gold"], GOLD, closed=True))
    put("Glass", "Leather", lathe("g2", O, [(0.0, -0.02), (0.060, -0.02), (0.060, 0.17), (0.0, 0.17)], 28, mats["Leather"], srgb(0x7A3F1C), closed=True))
    put("Glass", "Gold", lathe("g3", O, [(0.0, 0.15), (0.066, 0.15), (0.072, 0.165), (0.072, 0.19), (0.075, 0.30), (0.088, 0.36), (0.094, 0.375), (0.094, 0.40), (0.078, 0.405), (0.074, 0.385), (0.0, 0.38)], 32, mats["Gold"], GOLD, closed=True))
    put("Glass", "Shiny", lathe("lens", O, [(0.0, 0.392), (0.076, 0.388), (0.0, 0.384)], 28, mats["Shiny"], srgb(0x8FD8F0), closed=True))


start()
make_head()
make_hat()
make_leg()
make_foot()
make_goods()
finish({"Head": ("Head", "BrowL", "BrowR", "LidL", "LidR"), "LidL": ("LidL", "Head"), "LidR": ("LidR", "Head"), "Body": ("Body", "Head")})
