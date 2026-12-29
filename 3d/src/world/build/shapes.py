"""いくつかの世界で使い回す形。"""
import math
import random

from mathutils import Vector

from kit import *


def frond(p, cell, base, az, elev, length, width, droop, fold=0.55, n=6, color=(1, 1, 1), sway=1.0):
    """ヤシの葉 1 枚。主脈で折れて、先へ行くほど垂れる"""
    x, y, w, h = LEAF["cells"][cell]
    s = LEAF["size"]
    c = Vector(base)
    d = Vector((math.sin(az), -math.cos(az), 0))
    side = Vector((math.cos(az), math.sin(az), 0))
    vs, ns, uvs, sw, idx = [], [], [], [], []
    ang = elev
    for i in range(n + 1):
        t = i / n
        fwd = d * math.cos(ang) + Vector((0, 0, math.sin(ang)))
        up = side.cross(fwd) * -1 if side.cross(fwd).z < 0 else side.cross(fwd)
        for k in (-1, 0, 1):
            f = fold * (0.4 + t)
            vs.append(c + side * k * width / 2 * math.cos(f) - up * abs(k) * width / 2 * math.sin(f))
            ns.append((up * 0.75 + d * 0.25 + side * k * 0.45).normalized())
            uvs.append(((x + w * t) / s, 1 - (y + h * (0.5 - k * 0.5)) / s))
            sw.append(sway * (0.08 + t * t))
        if i:
            b = i * 3
            for k in (0, 1):
                idx += [(b - 3 + k, b - 2 + k, b + 1 + k), (b - 3 + k, b + 1 + k, b + k)]
        c = c + fwd * length / n
        ang -= droop / n * (0.5 + t)
    p.cards.append(dict(v=vs, n=ns, uv=uvs, sway=sw, idx=idx, color=color))


def scallop(r, ribs=9, nu=18, nv=4, bulge=0.34, two=True):
    """ほたて貝。中心が原点、扇の上が +Z、ふくらみが -Y"""
    def f(sgn):
        def g(u, v):
            a = (u - 0.5) * math.radians(236)
            rib = math.cos(u * ribs * 2 * PI)
            q = v ** 0.8
            rr = r * q * (1 + 0.045 * rib * q) * (1 - 0.10 * abs(u - 0.5) * 2)
            b = bulge * r * math.sin(PI * min(1, 0.06 + v * 0.94)) ** 0.8 * (1 - (abs(u - 0.5) * 2) ** 3 * 0.8)
            return Vector((math.sin(a) * rr, -sgn * (b * (1 + 0.16 * rib) + 0.012), math.cos(a) * rr - r * 0.30))
        return g
    parts = [sheet(f(1), nu, nv, w=2 * r, h=r)]
    if two:
        back = sheet(f(-1), nu, nv, w=2 * r, h=r)
        back.f = [tuple(reversed(q)) for q in back.f]
        back.uv = [list(reversed(q)) for q in back.uv]
        parts.append(back)
    hinge = box(r * 0.62, r * 0.22, r * 0.2, r * 0.05).at(0, 0, -r * 0.42)
    return parts + [hinge]


def fit_normals(part, ref):
    """面が ref と逆向きなら裏返す"""
    part._bake_uv()
    n = newell([part.v[i] for i in part.f[len(part.f) // 2]])
    if n.dot(Vector(ref)) < 0:
        part.f = [tuple(reversed(q)) for q in part.f]
        part.uv = [list(reversed(q)) for q in part.uv]
    return part


def parasol(p, x, y, z, r, h, c1, c2, tilt=(0, 0), n=8):
    def place(q):
        return q.ry(tilt[0]).rx(tilt[1]).at(x, y, z)
    p.add(place(cyl(0.022, h, 6).mat("plain", "#f2f0ea", 0.35)))
    for k in range(n):
        def fn(u, v, k=k):
            a = (k + u) * 2 * PI / n
            sag = 4 * u * (1 - u)
            rr = r * v * (1 - 0.03 * sag * v)
            return Vector((math.sin(a) * rr, -math.cos(a) * rr, h * (1 - 0.30 * v ** 1.9 * r / 1.3) - 0.05 * sag * v))
        q = fit_normals(sheet(fn, 2, 4, w=0.9, h=r), (0, 0, 1))
        c = c1 if k % 2 == 0 else c2
        p.add(place(q.copy().mat("fabric", c, 0.85)))
        under = q.copy().mat("fabric", tuple(v * 0.8 for v in srgb(c)), 0.9)
        under.f = [tuple(reversed(g)) for g in under.f]
        under.uv = [list(reversed(g)) for g in under.uv]
        under.at(0, 0, -0.008)
        p.add(place(under))
        def val(u, v, k=k):
            a = (k + u) * 2 * PI / n
            e = fn(u, 1)
            return Vector((e.x, e.y, e.z - v * (0.11 + 0.05 * math.sin(u * PI))))
        p.add(place(sheet(val, 3, 1, two=True, w=0.9, h=0.15).mat("fabric", c2 if k % 2 == 0 else c1, 0.85)))
    p.add(place(ball(0.045, 8, 5).at(0, 0, h + 0.01).mat("plain", "#f2f0ea", 0.35)))


def hull(length, width, depth, u0=0.0, v0=-1.0, v1=1.0, nu=12, nv=4, thick=0.05, grow=0.0):
    """小舟の胴。長手が Y (へさきが -Y)、ふちが z = depth 付近。u は船尾 → へさき"""
    def fn(a, b):
        u = u0 + (1 - u0) * a
        v = v0 + (v1 - v0) * b
        hw = (width / 2 + grow) * (0.80 + 0.2 * min(1, u * 3)) * max(0, 1 - max(0, (u - 0.42) / 0.58) ** 2.3) ** 0.75
        rise = depth * 0.55 * max(0, (u - 0.5) / 0.5) ** 2.6
        s = abs(v)
        z = rise + (depth - rise) * s ** 2.4 + 0.18 * depth * (u - 0.35) ** 2 * s
        return Vector((hw * math.copysign(s ** 0.75, v), length * (0.5 - u), z - grow))
    return sheet(fn, nu, nv, thick=thick, w=length, h=width)


def spiral_shell(r, turns=3.0, n=9, steps=30):
    """巻き貝。口が -Y の下、先が上うしろ"""
    pts, rs = [], []
    for i in range(steps + 1):
        t = i / steps
        k = (1 - t) ** 1.25 + 0.02
        a = t * turns * 2 * PI
        pts.append(Vector((math.cos(a) * r * 0.62 * k, math.sin(a) * r * 0.62 * k, r * 1.75 * (1 - k))))
        rs.append(r * 0.56 * k + 0.006)
    return tube(pts, rs, n)


hang = lambda v: -v.z * 0.42  # つるした物: 下ほど大きくゆれる (原点 = つり元)


def lantern(r, h, sign="lantern_red", n=14, turn=0.0, emit=0.85, m=8):
    """ちょうちん。上の端が原点からぶら下がる。返り値は部品の並び"""
    prof = [(r * (0.52 + 0.48 * math.sin(PI * (0.06 + 0.88 * i / m)) ** 0.62), h * i / m) for i in range(m + 1)]
    body = lathe(prof, n, False, sharp=180)
    ln = [0.0]
    for a, b in zip(prof, prof[1:]):
        ln.append(ln[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    wrap(body, sign, (2 * PI * max(q[0] for q in prof), ln[-1]))
    body.mat("plain", (1, 1, 1), 0.7, 0, emit)
    out = [body.rz(90 + turn)]
    for z in (-0.02, h - 0.02):
        out.append(cyl(r * 0.58, 0.045, n - 4).at(0, 0, z).mat("plain", "#17120f", 0.4))
    out = [q.at(0, 0, -h - 0.05) for q in out] + [cyl(0.008, 0.07, 4).at(0, 0, -0.07).mat("plain", "#17120f", 0.6)]
    return [q.wind(hang, False) for q in out]


def flag(name, w, h, wave=0.05, nu=8, nv=3, phase=0.0, emit=0.0, two=True):
    """なびく布。左上が原点、右へ w、下へ h"""
    def fn(u, v):
        return Vector((u * w, -wave * math.sin(u * 7 + phase + v) * u ** 0.5, -h * (1 - v)))
    q = sheet(fn, nu, nv, two=two, w=w, h=h)
    if name in SIGN["cells"]:
        wrap(q, name, (w, h))
        q.rough, q.emit = 0.85, emit
    # さおに近い所と上の横棒は動かず、すその角がいちばん はためく
    return q.wind(lambda v: 0.30 * w ** 0.5 * min(1, max(0, v.x / w)) ** 0.8 * (0.12 + 0.88 * min(1, max(0, -v.z / h)) ** 0.7))


def noren(name, w, h, cuts=3, wave=0.03, emit=0.0):
    """切れ目の入ったのれん。上の中央が原点"""
    x, y, cw, ch = SIGN["cells"][name]
    out = []
    for k in range(cuts):
        def fn(u, v, k=k):
            t = (k + 0.03 + u * 0.94) / cuts
            return Vector(((t - 0.5) * w, wave * math.sin(t * 19) * (1 - v), -h * (1 - v)))
        q = sheet(fn, 2, 2, two=True)
        s = SIGN["size"]
        q.uv = [[((x + ((k + 0.03 + u * 0.94) / cuts) * cw) / s, 1 - (y + ch - v * ch) / s) for u, v in face] for face in q.uv]
        q.sign = name
        q.rough, q.emit = 0.9, emit
        out.append(q.wind(lambda v: 0.13 * max(0, -v.z / h)))
    return out


def rope(a, b, r=0.012, sag=0.1, n=8, sides=4):
    a, b = Vector(a), Vector(b)
    pts = [a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    return tube(pts, r, sides, False)


def snowcap(w, d, h, seed=0, over=0.06, nu=6, nv=4):
    """屋根や柵の上に積もった、ふちの丸い雪。底の中心が原点"""
    rng = random.Random(seed)
    ph = [rng.uniform(0, 6.28) for _ in range(4)]

    def fn(u, v):
        x, y = (u - 0.5) * 2, (v - 0.5) * 2
        e = (1 - abs(x) ** 5) * (1 - abs(y) ** 5)
        lump = 0.82 + 0.18 * math.sin(x * 3.1 + ph[0]) * math.cos(y * 2.3 + ph[1])
        ox = over * (0.6 + 0.4 * math.sin(y * 5 + ph[2]))
        return Vector((x * (w / 2 + ox), y * (d / 2 + over), h * max(0, e) ** 0.35 * lump - (0 if e > 1e-3 else h * 0.25)))
    return fit_normals(sheet(fn, nu, nv, w=w, h=d), (0, 0, 1)).mat("snow", (1, 1, 1), 0.7)


def wheel(r, w, hub="#c9ccd0"):
    """横向きの車輪。軸が X"""
    t = lathe([(r * 0.62, 0), (r * 0.94, 0), (r, w * 0.2), (r, w * 0.8), (r * 0.94, w), (r * 0.62, w)], 16, False).ry(90).at(-w / 2, 0, r)
    h = cyl(r * 0.62, w * 0.8, 12).ry(90).at(-w * 0.4, 0, r)
    return [t.mat("plain", "#1c1c1e", 0.85), h.mat("plain", hub, 0.35, 0.7)]


FONT = None


def text(s, h, depth=0.05, color="#ffffff", emit=0.0, rough=0.5):
    """立体の文字。下の中央が原点、正面が -Y、h = 高さ"""
    global FONT
    if FONT is None:
        FONT = bpy.data.fonts.load("/System/Library/Fonts/ヒラギノ角ゴシック W7.ttc")
    c = bpy.data.curves.new("t", "FONT")
    c.body, c.font, c.align_x, c.size, c.extrude, c.resolution_u = s, FONT, "CENTER", h, depth / 2, 2
    o = bpy.data.objects.new("t", c)
    bpy.context.scene.collection.objects.link(o)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    q = Part([(v.co.x, -v.co.z, v.co.y + h * 0.12) for v in me.vertices], [tuple(f.vertices) for f in me.polygons], None, 30)
    bpy.data.objects.remove(o)
    q.keep = True
    return q.mat("plain", color, rough, 0, emit)


def quad(name, w, h, emit=0.0, tint=(1, 1, 1), rough=0.5):
    return plate(name, w, h).mat("plain", tint, rough, 0, emit)
