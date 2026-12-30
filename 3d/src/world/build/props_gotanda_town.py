"""五反田の街なみの続き: 東口の飲食ビル、駅前広場、西口のオフィス、大きな複合ビル、川ぞいのカフェ、坂の上の住宅、走る電車。

props_gotanda.py の最後から読む。正面は -Y。
"""
from shapes import *


def city(bldg, train, GREEN):
    # --- 東口の飲食ビル。階ごとに ちがう店が入り、縦の看板が道へつき出す ---------------
    def tate(p, x, y, z, word, back, ink, glow=0.5):
        """縦書きの看板。両面"""
        n, w = len(word), 1.0
        h = n * 0.88 + 0.3
        p.add(box(0.2, w + 0.1, h, 0.04).at(x, y, z).mat("plain", back, 0.45, 0, glow * 0.45))
        for s in (-1, 1):
            p.add(box(0.03, w, h - 0.12).at(x + s * 0.1, y, z + 0.06).mat("plain", back, 0.45, 0, glow * 0.6))
            for k, c in enumerate(word):
                up = {"ー": True}.get(c)
                q = text(c, 0.74, 0.012, ink, glow)
                if up:  # 縦書きの のばす棒
                    q = text("｜", 0.66, 0.012, ink, glow)
                p.add(q.rz(90 * s).at(x + s * 0.122, y, z + h - 0.98 - k * 0.88))
        for zz in (0.35, h - 0.4):
            p.add(box(0.07, 0.42, 0.07).at(x, y + w / 2 + 0.2, z + zz).mat("plain", "#7f878c", 0.5, 0.5))
        return z + h

    def eat(name, floors, wall, tone, shop, shopback, signs, awning, seed):
        w, tall, g0 = 5.6, 3.1, 4.3
        p = Prop(name, ao=2.0, fine=3.0)
        r = random.Random(seed)
        h = g0 + floors * tall
        p.add(box(w - 0.1, 8.0, h - g0 + 0.5).at(0, 4.6, g0 - 0.5).mat(wall, tone, 0.8), box(w - 0.1, 0.3, g0).at(0, 1.5, 0).mat("plain", "#ffdca0", 0.8, 0, 0.32))
        for s in (-1, 1):
            p.add(box(0.36, 2.2, g0).at(s * (w / 2 - 0.18), 1.1, 0).mat(wall, tone, 0.8))
        # 1 階: カウンターと、あたたかい明かり、のれん、ちょうちん
        p.add(box(w - 0.9, 0.5, 1.0, 0.03).at(0, 1.0, 0).mat("darkwood", (0.9, 0.7, 0.5), 0.7), box(w - 0.8, 0.12, 0.14).at(0, 0.7, 1.0).mat("hinoki", (1, 0.9, 0.75), 0.6))
        for k in range(4):
            x = -1.65 + k * 1.1
            p.add(cyl(0.17, 0.1, 12).at(x, 0.25, 0.62).mat("plain", "#c8402e", 0.6), cyl(0.035, 0.62, 6).at(x, 0.25, 0).mat("plain", "#50565a", 0.4, 0.5))
            p.add(lathe([(0.0, 0), (0.12, 0.0), (0.17, 0.12), (0.15, 0.12), (0.0, 0.05)], 12, False).at(x, 0.8, 1.14).mat("plain", ("#ffffff", "#e9523c")[k % 2], 0.4))
            p.add(box(0.62, 0.03, 0.42).at(x, 1.33, 2.0).mat("plain", ("#fff4dc", "#ffe08a")[k % 2], 0.7, 0, 0.35))
        for k in range(4):  # のれん
            p.add(box(1.02, 0.03, 0.85, 0.01).at(-1.62 + k * 1.08, 0.1, 2.3).mat("fabric", awning, 0.85))
            p.add(ball(0.17, 12, 8).scale(1, 0.12, 1).at(-1.62 + k * 1.08, 0.075, 2.72).mat("plain", "#fff6e2", 0.8))
        p.add(tube([(-2.35, 0.1, 3.16), (2.35, 0.1, 3.16)], 0.035, 6).mat("darkwood", (0.8, 0.6, 0.45)))
        p.add(box(w - 0.3, 0.26, 0.98, 0.03).at(0, -0.06, 3.3).mat("plain", shopback, 0.5, 0, 0.18), text(shop, 0.72, 0.05, "#fff8e8", 0.6).at(0, -0.21, 3.42))
        for s in (-1, 1):
            for q in lantern(0.26, 0.66, "lantern_red", 12, 0, 0.8, 6):
                p.add(q.at(s * 2.5, -0.32, 3.25))
            p.glow((s * 2.5, -0.55, 2.85), "#ff9a50", 0.5)
        p.light((0, -0.6, 2.2), (1.0, 0.74, 0.42), 3.4)
        # 上の階: 横長の窓。明かりのついた店が多い
        for f in range(floors):
            z = g0 + f * tall
            p.add(box(w - 0.9, 0.12, 1.75).at(0, 0.58, z + 0.85).mat("plain", "#46616f", 0.12, 0.3))
            for k in range(3):
                if r.random() < 0.62:
                    p.add(quad("window_lit", 1.4, 1.62, 0.5, rough=0.15).at(-1.52 + k * 1.52, 0.50, z + 0.92))
            for k in range(4):
                p.add(box(0.08, 0.1, 1.75).at(-2.28 + k * 1.52, 0.50, z + 0.85).mat("plain", "#e6e8e6", 0.4, 0.3))
            p.add(box(w - 0.2, 0.34, 0.2).at(0, 0.5, z + 0.05).mat(wall, tuple(c * 0.86 for c in tone), 0.8))
        p.add(box(w, 8.2, 0.7).at(0, 4.6, h).mat(wall, tone, 0.8), cyl(0.8, 1.5, 14).at(-1.0, 4.4, h + 1.1).mat("plain", "#d9dcda", 0.6), box(1.5, 1.2, 1.1, 0.04).at(1.2, 4.0, h + 0.7).mat("plain", "#c3c9cb", 0.6, 0.2))
        z = 4.7
        for word, back, ink in signs:
            z = tate(p, w / 2 - 0.35, -0.42, z, word, back, ink) + 0.25

    eat("go_eat1", 5, "tiles", (0.93, 0.89, 0.82), "やきとり", "#b3271c", [("ラーメン", "#ffd23e", "#c02418"), ("すし", "#1d3f8f", "#ffffff"), ("カレー", "#ff8a1e", "#ffffff")], "#b3271c", 21)
    eat("go_eat2", 6, "brick", (0.86, 0.66, 0.56), "ラーメン", "#e0731a", [("ぎょうざ", "#c8281e", "#fff3c4"), ("カラオケ", "#7a35b8", "#ffffff"), ("そば", "#fff8ea", "#26324a")], "#22366e", 22)
    eat("go_eat3", 4, "mosaic", (0.72, 0.82, 0.84), "たこやき", "#c8281e", [("おでん", "#fff3d6", "#b8261a"), ("うどん", "#1f7a56", "#ffffff"), ("やきにく", "#24262c", "#ff7a3a")], "#1f6a52", 23)

    # --- 西口のオフィスと、大きな複合ビル ----------------------------------------------
    bldg("go_office1", 14, 12, 9, "glass", "granite", "#dbe3e6", "#4f8fb8", None, None, 31, "pent")
    bldg("go_office2", 12, 12, 7, "band", "granite", (0.80, 0.84, 0.88), "#4d7f9c", None, None, 32, "units")
    bldg("go_tower", 17, 15, 18, "glass", "granite", "#eef2f3", "#6aa9cf", None, None, 33, "mast", 3.3)
    # 複合ビルの前の、広いひさしと 階段と 水ぎわの植えこみ
    p = Prop("go_porch", ao=1.2, fine=2.5)
    p.add(box(15.0, 4.2, 0.36, 0.05).at(0, -2.0, 4.6).mat("plain", "#f2f4f3", 0.4, 0.2), box(15.0, 0.06, 0.12).at(0, -4.12, 4.72).mat("plain", "#ffe6b0", 0.4, 0, 0.7))
    for k in range(4):
        p.add(cyl(0.17, 4.6, 14).at(-6.6 + k * 4.4, -3.6, 0).mat("plain", "#e4e8e9", 0.3, 0.4))
        p.light((-6.6 + k * 4.4, -2.6, 3.6), "#ffe9c0", 3.0)
    for k in range(3):
        p.add(box(13.0 - k * 0.7, 1.6 - k * 0.42, 0.13).at(0, -0.8 + k * 0.2, 0.13 * k).mat("granite", (0.93, 0.92, 0.89), 0.8))

    # --- 駅前広場 ---------------------------------------------------------------------
    p = Prop("go_bay", ao=0, ground=False, fine=4.0)  # 車よせの、黒い道
    p.add(box(4.4, 23, 0.03, 0.01).at(0, 0, 0).mat("concrete", (0.42, 0.43, 0.45), 0.9))
    for s in (-1, 1):
        p.add(box(0.12, 22.6, 0.012).at(s * 2.05, 0, 0.03).mat("plain", "#f2f2ee", 0.8))
    for k in range(5):
        p.add(box(3.9, 0.12, 0.012).at(0, -9.2 + k * 4.6, 0.03).mat("plain", "#f2f2ee", 0.8))

    def stop(name, label, tone, l):
        """屋根つきの のりば。ベンチと時刻表"""
        p = Prop(name, ao=0.9, fine=2.0)
        p.add(box(l, 1.9, 0.12, 0.04).at(0, 0, 2.7).mat("plain", "#e9eeee", 0.35, 0.2), box(l, 0.06, 0.34).at(0, -0.95, 2.62).mat("plain", tone, 0.45, 0, 0.15))
        n = 3
        for k in range(n):
            x = -l / 2 + 0.3 + k * (l - 0.6) / (n - 1)
            p.add(box(0.11, 0.11, 2.7).at(x, 0.7, 0).mat("plain", "#8b979c", 0.4, 0.5))
        for k in range(n - 1):
            x = -l / 2 + 0.3 + (k + 0.5) * (l - 0.6) / (n - 1)
            p.add(box((l - 0.6) / (n - 1) - 0.16, 0.04, 1.75).at(x, 0.7, 0.55).mat("plain", "#a9cad6", 0.1, 0.2))
            p.add(box(1.7, 0.42, 0.08, 0.02).at(x, 0.32, 0.46).mat("hinoki", (0.95, 0.8, 0.62), 0.6))
            for s in (-1, 1):
                p.add(box(0.07, 0.36, 0.46).at(x + s * 0.7, 0.32, 0).mat("plain", "#5d686e", 0.5, 0.4))
        p.add(text(label, 0.25, 0.02, "#ffffff", 0.5).at(0, -0.99, 2.67))
        p.add(cyl(0.05, 2.5, 8).at(-l / 2 - 0.5, -0.6, 0).mat("plain", "#d6dcde", 0.4, 0.4), cyl(0.36, 0.06, 20).rx(90).at(-l / 2 - 0.5, -0.57, 2.5).mat("plain", tone, 0.4, 0, 0.2), box(0.5, 0.05, 0.7, 0.02).at(-l / 2 - 0.5, -0.6, 1.2).mat("plain", "#f7f6ef", 0.6))
        p.light((0, 0, 2.3), "#fff0d0", 2.2)

    stop("go_busstop", "バス のりば", "#2f8f5e", 5.4)
    stop("go_taxistop", "タクシー のりば", "#e08a14", 4.4)

    # 駅前の時計。待ち合わせの目じるし
    p = Prop("go_clock", ao=0.8)
    p.add(cyl(0.9, 0.42, 22, None, 0.05).mat("granite", (0.92, 0.91, 0.88), 0.8), cyl(0.09, 3.6, 10).at(0, 0, 0.4).mat("plain", "#4b5a5c", 0.4, 0.5), cyl(0.56, 0.24, 24).rx(90).at(0, 0.12, 4.3).mat("plain", "#3c5a52", 0.4, 0.3))
    for s in (-1, 1):
        q = [cyl(0.49, 0.02, 24).rx(90).at(0, -0.125, 4.3).mat("plain", "#fffdf2", 0.4, 0, 0.45), box(0.05, 0.02, 0.34).at(0, -0.155, 4.3).mat("plain", "#20242a", 0.5), box(0.22, 0.02, 0.05).at(0.1, -0.155, 4.28).mat("plain", "#20242a", 0.5)]
        p.add(*[x.rz(0 if s > 0 else 180) for x in q])
    for k in range(6):
        p.cross("broadleaf", 0.62 * math.cos(k * 1.05), 0.62 * math.sin(k * 1.05), 0.4, 0.6, 0.5, 2, k, (1, 1.05, 0.8), 0.4)

    # 昼ごはんの車。会社の人が ならぶ
    p = Prop("go_kitchen", ao=0.8, fine=1.5)
    p.add(box(1.9, 4.2, 2.1, 0.16, 3).at(0, 0, 0.42).mat("plain", "#ff8f5a", 0.35), box(1.93, 4.0, 0.5).at(0, 0, 0.6).mat("plain", "#fff3dc", 0.4), box(1.7, 0.03, 0.75, 0.01).at(0, -2.09, 1.5).mat("plain", "#2a3b46", 0.08))
    for s in (-1, 1):
        for y in (-1.3, 1.3):
            for q in wheel(0.36, 0.22, "#e6e8e8"):
                p.add(q.at(s * 0.82, y, 0))
        p.add(cyl(0.13, 0.05, 14).rx(90).at(s * 0.62, -2.1, 0.86).mat("plain", "#fff4d0", 0.2, 0, 0.6))
        p.add(box(0.03, 2.4, 0.95).at(s * 0.955, 0.4, 1.35).mat("plain", "#ffe2a8", 0.6, 0, 0.45), box(0.34, 2.5, 0.06).at(s * 1.1, 0.4, 1.28).mat("hinoki", (1, 0.86, 0.68), 0.6))
        for k in range(6):
            p.add(box(0.95, 0.42, 0.04).ry(s * 22).at(s * 1.36, -0.65 + k * 0.42, 2.3).mat("fabric", ("#ffffff", "#e8452e")[k % 2], 0.85))
        p.add(box(0.05, 1.5, 0.42, 0.01).at(s * 0.96, 0.4, 2.56).mat("plain", "#7a3a1c", 0.6), text("カレー", 0.32, 0.015, "#ffe08a", 0.4).rz(90 * s).at(s * 0.995, 0.4, 2.62))
        p.light((s * 1.5, 0.4, 1.7), "#ffd79a", 1.8)

    # --- 川ぞいのカフェ (木のデッキと、ガラスの平屋) ----------------------------------------
    p = Prop("go_terrace", ao=1.2, fine=2.5)
    p.add(box(10, 5.0, 3.3).at(0, 4.2, 0.2).mat("plain", "#ffe5b8", 0.7, 0, 0.3), box(11.4, 7.4, 0.32, 0.05).at(0, 3.4, 3.5).mat("planks", (0.86, 0.66, 0.50), 0.7), box(11.4, 0.08, 0.34).at(0, -0.32, 3.49).mat("plain", "#f5f2ea", 0.5))
    p.add(box(11.4, 4.0, 0.2).at(0, 0.2, 0).mat("planks", (0.80, 0.62, 0.46), 0.8))
    for k in range(8):
        p.add(box(0.1, 0.12, 3.3).at(-5.0 + k * 10 / 7, 1.66, 0.2).mat("plain", "#4a4038", 0.4, 0.3))
    for k in range(7):
        p.add(box(1.28, 0.03, 2.2).at(-4.28 + k * 10 / 7, 1.68, 0.9).mat("plain", ("#fff1cf", "#ffd98f", "#ffe9bd")[k % 3], 0.2, 0, 0.42))
    p.add(text("さくら カフェ", 0.52, 0.05, "#a8485e", 0.25).at(0, -0.38, 3.92))
    for x in (-3.6, 0, 3.6):
        p.add(cyl(0.42, 0.05, 18).at(x, -0.7, 0.92).mat("plain", "#ffffff", 0.4), cyl(0.04, 0.72, 8).at(x, -0.7, 0.2).mat("plain", "#6a6f72", 0.4, 0.4))
        for s in (-1, 1):
            p.add(box(0.4, 0.4, 0.05, 0.02).at(x + s * 0.72, -0.7, 0.66).mat("plain", "#ff9fb8", 0.5), box(0.05, 0.4, 0.45, 0.02).at(x + s * 0.92, -0.7, 0.68).mat("plain", "#ff9fb8", 0.5), cyl(0.03, 0.46, 6).at(x + s * 0.72, -0.7, 0.2).mat("plain", "#6a6f72", 0.4, 0.4))
        p.add(cyl(0.05, 0.12, 10).at(x + 0.1, -0.76, 0.97).mat("plain", "#ffffff", 0.3), ball(0.07, 10, 7).at(x - 0.13, -0.66, 1.02).mat("plain", "#ff7a9a", 0.5))
    p.light((0, -0.4, 2.8), "#ffe0a8", 4.5)

    # --- 坂の上の、しずかな住宅 --------------------------------------------------------------
    def mansion(name, floors, wall, tone, rail, seed):
        """石がきの上の、ベランダのある集合住宅"""
        p = Prop(name, ao=1.8, fine=3.0)
        r = random.Random(seed)
        w, tall = 10.0, 3.0
        p.add(box(w, 1.0, 1.7).at(0, 0.5, 0).mat("stonewall", (0.94, 0.92, 0.88), 0.9), box(w, 1.1, 0.14).at(0, 0.5, 1.7).mat("granite", (0.92, 0.91, 0.88), 0.8), box(w, 9, 1.75).at(0, 5.5, 0).mat("stonewall", (0.9, 0.88, 0.84), 0.9))
        for k in range(12):
            p.cross("broadleaf", -4.6 + k * 0.83, 0.75, 1.75, 0.95, 0.85, 2, k + seed, (0.95, 1.05, 0.78), 0.4)
        h = 1.75 + floors * tall
        p.add(box(w - 0.6, 7.6, floors * tall).at(0, 6.4, 1.75).mat(wall, tone, 0.85))
        for f in range(floors):
            z = 1.75 + f * tall
            p.add(box(w - 0.3, 1.3, 0.2).at(0, 2.1, z).mat("concrete", (0.93, 0.92, 0.9)), box(w - 0.3, 0.1, 0.95).at(0, 1.5, z + 0.18).mat("plain", rail, 0.35, 0.1))
            p.add(box(w - 0.3, 0.16, 0.08).at(0, 1.5, z + 1.13).mat("plain", "#f2f2ee", 0.4, 0.3))
            for k in range(4):
                x = -3.45 + k * 2.3
                p.add(box(1.75, 0.08, 2.1).at(x, 2.58, z + 0.25).mat("plain", "#5f7f8f", 0.12, 0.2))
                if r.random() < 0.5:
                    p.add(quad("window_lit", 1.6, 1.95, 0.45, rough=0.2).at(x, 2.52, z + 0.32))
                if r.random() < 0.35:  # ほした ふとん
                    p.add(box(1.1, 0.16, 0.8, 0.05).at(x, 1.42, z + 0.5).mat("fabric", r.choice(["#ffffff", "#ffd0da", "#cfe6ff", "#fff0b8"]), 0.9))
            for k in range(5):
                p.add(box(0.12, 1.2, tall).at(-4.75 + k * 2.375, 2.1, z).mat(wall, tone, 0.85))
        p.add(box(w - 0.1, 8.6, 0.36).at(0, 5.9, h).mat("concrete", (0.94, 0.93, 0.9)))
        p.add(box(1.4, 1.4, 1.5, 0.04).at(2.4, 6, h + 0.36).mat("plain", "#d9dcda", 0.6))

    mansion("go_home1", 4, "stucco", (1.0, 0.95, 0.86), "#e9e2d2", 41)
    mansion("go_home2", 3, "tiles", (0.90, 0.74, 0.64), "#cfdfe4", 42)

    # --- 走る電車。線路にそって x の向きに動かす (world.js) -----------------------------------------
    p = Prop("go_train_loop", ao=0.5, ground=False, fine=4.0)
    train(p, 0, 0, -13.5, 3, GREEN)
    for s in (-1, 1):  # 先頭と後ろの顔
        x = s * 20.02
        p.add(box(0.04, 2.3, 1.15, 0.01).at(x, 0, 1.55).mat("plain", "#1d2a33", 0.08), box(0.05, 2.5, 0.42).at(x, 0, 0.75).mat("plain", GREEN, 0.4, 0, 0.12))
        for y in (-0.85, 0.85):
            p.add(box(0.06, 0.34, 0.16, 0.01).at(x + s * 0.01, y, 1.25).mat("plain", "#fff8dc", 0.2, 0, 1.0))
        p.add(box(0.05, 1.0, 0.26).at(x + s * 0.01, 0, 2.5).mat("plain", "#ffb02e", 0.4, 0, 0.8))
    p = Prop("go_train_ikegami", ao=0.5, ground=False, fine=4.0)
    train(p, 0, 0, -6.75, 2, "#ec7fae", "#ec7fae", "#e9edee")
    for s in (-1, 1):
        x = s * 13.27
        p.add(box(0.04, 2.3, 1.15, 0.01).at(x, 0, 1.55).mat("plain", "#1d2a33", 0.08), box(0.05, 2.5, 0.42).at(x, 0, 0.75).mat("plain", "#ec7fae", 0.4, 0, 0.12))
        for y in (-0.85, 0.85):
            p.add(box(0.06, 0.34, 0.16, 0.01).at(x + s * 0.01, y, 1.25).mat("plain", "#fff8dc", 0.2, 0, 1.0))
