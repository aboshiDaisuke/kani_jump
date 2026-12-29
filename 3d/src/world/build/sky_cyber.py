"""サイバー空間の空。光る星雲、しま模様の太陽、輪のある惑星、遠くのデータの塔と基板の線。  python3 sky_cyber.py"""
import random

from skykit import *

r = random.Random(7)
c = gradient([(0, "#6d48d8"), (5, "#5636c4"), (16, "#3a2aa0"), (38, "#22206c"), (90, "#121442")])

# 星雲
for f, seed, lo, hi, tone, k, mid, wide in ((2.2, 3, 0.46, 0.80, "#ff4cc4", 0.62, 30, 26), (2.8, 11, 0.47, 0.82, "#22b8ff", 0.60, 24, 24), (3.6, 19, 0.52, 0.85, "#a884ff", 0.6, 48, 30)):
    m = smooth(lo, hi, noise(f, seed, 6)) * np.exp(-((EL - mid) / wide) ** 2) * k
    c = c + srgb(tone) * m[..., None]

# 星 (小さな四角。いくつかは十字に光る)
for n, size, tone in ((420, 0.16, "#dfe8ff"), (90, 0.30, "#8fe8ff"), (60, 0.30, "#ffb0e8")):
    q = []
    for _ in range(n):
        a, e = r.uniform(-180, 180), 90 * r.random() ** 1.3
        s = size * (0.35 + abs(a) / 120)
        q.append(rect(a, s / max(0.2, np.cos(np.radians(e))), e, e + s))
    c = c + srgb(tone) * (mask(q) * smooth(6, 16, EL))[..., None]

# 正面の、しま模様の太陽
AZ0, EL0, R0 = 0, 9.0, 4.4
c = c + srgb("#ff4cc0") * (0.75 * glow(AZ0, EL0, 11))[..., None]
rad = np.sqrt(((AZ - AZ0) * np.cos(np.radians(EL))) ** 2 + (EL - EL0) ** 2)
disk = 1 - smooth(R0 - 0.05, R0 + 0.05, rad)
v = np.clip((EL - (EL0 - R0)) / (2 * R0), 0, 1)
sun = srgb("#ff3fa8") * (1 - smooth(0.0, 0.55, v))[..., None] + srgb("#ffd86a") * smooth(0.0, 0.55, v)[..., None]
gap = np.zeros_like(EL)
for k in range(6):  # 下ほど太いすき間
    e, w = EL0 + 2.4 - k * 0.92, 0.08 + 0.045 * k
    gap = np.maximum(gap, 1 - smooth(w - 0.04, w + 0.04, np.abs(EL - e)))
c = over(c, disk * (1 - gap * 0.92), sun)

# 右と左の惑星。経線と緯線の光る網
for az, el, R1, tone, line, tilt in ((44, 27, 9, "#2a4ee0", "#7df0ff", 0.35), (-52, 33, 6.5, "#a02fd0", "#ffb8f0", -0.4)):
    x, y = (AZ - az) * np.cos(np.radians(EL)) / R1, (EL - el) / R1
    d = np.sqrt(x * x + y * y)
    X, Y = x * np.cos(tilt) + y * np.sin(tilt), -x * np.sin(tilt) + y * np.cos(tilt)
    z = np.sqrt(np.clip(1 - X * X - Y * Y, 0, 1))
    lat, lon = np.degrees(np.arcsin(np.clip(Y, -1, 1))), np.degrees(np.arctan2(X, z))
    g = np.maximum(1 - smooth(1.0, 2.6, np.abs((lat + 90) % 20 - 10)), (1 - smooth(1.0, 2.8, np.abs((lon + 90) % 20 - 10))) * smooth(0.05, 0.3, z))
    ball = srgb(tone)[None, None] * (0.45 + 0.75 * np.clip(0.55 * z + 0.45 * Y - 0.3 * X, 0, 1))[..., None] + srgb(line) * (0.55 * g)[..., None]
    c = c + srgb(tone) * (0.5 * glow(az, el, R1 * 1.6))[..., None]
    c = over(c, 1 - smooth(0.985, 1.01, d), ball)
    e = np.sqrt((X / 1.75) ** 2 + (Y / 0.34) ** 2)  # 輪
    m = (smooth(0.86, 0.88, e) - smooth(0.99, 1.01, e)) * np.where((d < 1) & (Y > 0), 0, 1)
    c = over(c, m * 0.85, srgb(line)[None, None] * 0.9)

# 基板の線。ななめに折れて、丸い点で終わる
for tone, n, seed in (("#4ce8ff", 15, 2), ("#ff7ad8", 12, 5)):
    rr = random.Random(seed)
    q = []
    for _ in range(n):
        a, e = rr.choice((-1, 1)) * rr.uniform(16, 170), rr.uniform(3, 8)
        w = 0.10 + abs(a) / 700
        e1, s = e + rr.uniform(6, 16), rr.choice((-1, 1)) * rr.uniform(3, 7)
        e2, e3 = e1 + abs(s), e1 + abs(s) + rr.uniform(4, 15)
        q += [rect(a, w * 2, 0, e1), [(a - w, e1), (a + w, e1), (a + s + w, e2), (a + s - w, e2)], rect(a + s, w * 2, e2, e3)]
        q.append([(a + s + 5 * w * np.sin(t) / np.cos(np.radians(e3)), e3 + 5 * w * np.cos(t)) for t in np.linspace(0, 6.28, 14, False)])
    m = mask(q)
    c = c + srgb(tone) * (0.55 * m + 0.4 * np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255)[..., None]

# 遠くのデータの塔。奥と手前の 2 重で、まどの光がビットのように並ぶ
for layer, (tone, h0, h1, lights) in enumerate((("#5a3cc8", 5, 15, 0.45), ("#352a94", 3, 10, 0.9))):
    rr = random.Random(40 + layer)
    body, win = [], {k: [] for k in ("#46e4ff", "#ff62cc", "#c8ff70")}
    a = -180.0
    while a < 180:
        w = min(180 - a, rr.uniform(2.2, 5.5) * (0.45 + min(1, abs(a) / 60)))
        near = min(1, abs(a + w / 2) / 14)  # 太陽の前は低く
        h = rr.uniform(h0, h1) * (0.35 + 0.65 * near)
        body.append(rect(a + w / 2, w * 0.94, 0, h))
        if rr.random() < 0.4:
            body.append(rect(a + w / 2, w * 0.10, h, h + rr.uniform(1, 3.5)))
        cw = 0.55 * (0.5 + min(1, abs(a) / 60))
        for i in range(int(w * 0.8 / cw)):
            for j in range(int((h - 1.2) / 0.85)):
                if rr.random() < 0.42:
                    win[rr.choice(("#46e4ff", "#46e4ff", "#ff62cc", "#c8ff70"))].append(rect(a + w * 0.12 + (i + 0.5) * cw, cw * 0.55, 1.0 + j * 0.85, 1.42 + j * 0.85))
        a += w + 1e-3
    c = over(c, mask(body), srgb(tone)[None, None] * (0.8 + 0.5 * np.exp(-EL / 5))[..., None])
    for t, q in win.items():
        c = c + srgb(t) * (mask(q) * lights)[..., None]

save("cyber", c, "#6a48dc", 0.62, 2.2)
