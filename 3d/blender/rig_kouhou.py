"""広報ちゃん (みくちゃんの飼い主) に骨を入れて、ゲーム用の GLB にする。

    blender -b --factory-startup -P blender/rig_kouhou.py -- <Tripo の GLB> <出力 GLB> [ポーズの確認用フォルダ]

Tripo のスマートメッシュは、頭と髪・上着・手・スカート・足が別々の部品になっている。
上着だけ Blender の自動の重みを使い、ほかは部品ごとに決めた重みを付ける。身長は 1.5、正面は -Y。
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = map(os.path.abspath, argv[:2])
SHOTS = os.path.abspath(argv[2]) if len(argv) > 2 else None
SCALE = 10
TEX = 2048

# 名前: (親, 根元, 先)。左 (x > 0) だけ書き、右は写す
BONES = {
    "hips": (None, (0, 0, 0.56), (0, 0, 0.68)),
    "spine": ("hips", (0, 0, 0.68), (0, 0, 0.80)),
    "chest": ("spine", (0, 0, 0.80), (0, 0, 0.95)),
    "neck": ("chest", (0, -0.01, 0.95), (0, -0.01, 1.01)),
    "head": ("neck", (0, -0.01, 1.01), (0, -0.01, 1.45)),
    "hair_back": ("head", (0, 0.17, 1.16), (0, 0.19, 0.95)),
    "hair.L": ("head", (0.21, 0.0, 1.16), (0.24, 0.0, 0.95)),
    "shoulder.L": ("chest", (0.03, 0.01, 0.93), (0.135, 0.01, 0.945)),
    "arm.L": ("shoulder.L", (0.142, 0.01, 0.935), (0.212, 0.005, 0.79)),
    "forearm.L": ("arm.L", (0.212, 0.005, 0.79), (0.29, -0.01, 0.64)),
    "hand.L": ("forearm.L", (0.29, -0.01, 0.64), (0.335, -0.015, 0.585)),
    "fingers.L": ("hand.L", (0.335, -0.015, 0.585), (0.376, -0.02, 0.54)),
    "thigh.L": ("hips", (0.066, 0.0, 0.52), (0.069, -0.012, 0.29)),
    "shin.L": ("thigh.L", (0.069, -0.012, 0.29), (0.062, 0.018, 0.09)),
    "foot.L": ("shin.L", (0.062, 0.018, 0.09), (0.06, -0.07, 0.02)),
}


# 顔の肌がある所 (テクスチャの UV) と、表情の絵が写す範囲。art/kouhou_face.py と同じ値
FACE_UV = [((.706, .7), (.86, .856)), ((.742, .441), (.883, .575)), ((.278, .761), (.413, .872)), ((.145, .78), (.277, .891)), ((.391, .696), (.546, .783))]
FACE_BOX = (-0.25, 0.25, 0.95, 1.40)


# 顔の肌の色 (ほほとあごの真ん中の値) と、手足の明るさ。顔とほぼ同じ
SKIN = (224 / 255, 178 / 255, 152 / 255)
SKIN_LIGHT = 0.73


def ramp(x, a, b):
    """a で 0、b で 1 (なめらか)"""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lap_of(x, z):
    """スカートと上着のすそが、どれだけ太ももについていくか。足の付け根 (z = 0.51) までは、太ももと同じ動き"""
    return 1 - ramp(z, 0.515, 0.625), ramp(x, -0.075, 0.075)


def load():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    o = next(x for x in bpy.data.objects if x.type == "MESH")
    o.data.transform(Matrix.Scale(SCALE, 4) @ o.matrix_world)
    o.parent = None
    o.matrix_world = Matrix.Identity(4)
    for x in [x for x in bpy.data.objects if x is not o]:
        bpy.data.objects.remove(x)
    o.name = o.data.name = "Kouhou"
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=1e-5, use_sharp_edge_from_normals=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    return o


def mark_face(me):
    """2 枚目の UV に「正面から見た顔の中の場所」を入れる。顔でない所は、範囲の外 (-1)"""
    uv = me.uv_layers.active
    face = me.uv_layers.new(name="Face", do_init=False)
    x0, x1, z0, z1 = FACE_BOX
    for p in me.polygons:
        u = np.array([uv.data[i].uv[:] for i in p.loop_indices])
        lo, hi = u.min(0) + 0.002, u.max(0) - 0.002
        c = [me.vertices[i].co for i in p.vertices]
        on = any((lo >= a).all() and (hi <= b).all() for a, b in FACE_UV) and sum(v.y for v in c) / len(c) < 0.02
        for i, v in zip(p.loop_indices, c): face.data[i].uv = ((v.x - x0) / (x1 - x0), (v.z - z0) / (z1 - z0)) if on else (-1, -1)
    me.uv_layers.active = me.uv_layers[0]


def parts_of(me):
    """つながっている部品ごとの頂点番号"""
    root = list(range(len(me.vertices)))

    def find(a):
        while root[a] != a:
            root[a] = root[root[a]]
            a = root[a]
        return a
    for e in me.edges:
        a, b = map(find, e.vertices)
        root[a] = b
    groups = {}
    for i in range(len(root)):
        groups.setdefault(find(i), []).append(i)
    return [np.array(g) for g in groups.values()]


def coords(me):
    p = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", p)
    return p.reshape(-1, 3)


def name_parts(me):
    P = coords(me)
    out = {"small": []}
    for g in parts_of(me):
        lo, hi = P[g].min(0), P[g].max(0)
        side = "L" if lo[0] + hi[0] > 0 else "R"
        if hi[2] > 1.4: out["head"] = g
        elif len(g) < 100: out["small"].append(g)
        elif hi[2] > 1: out["jacket"] = g
        elif lo[2] < 0.01: out["leg." + side] = g
        elif lo[0] * hi[0] < 0: out["skirt"] = g
        else: out["hand." + side] = g
    assert len(out) == 8, out.keys()
    return P, out


def brightness(me):
    """頂点の所のテクスチャの明るさ (髪と肌を見分ける)"""
    img = next(i for i in bpy.data.images if i.size[0])
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    vi = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", vi)
    c = px[(uv[:, 1] * h).astype(int) % h, (uv[:, 0] * w).astype(int) % w, :3].mean(1)
    n = np.bincount(vi, minlength=len(me.vertices))
    return np.bincount(vi, c, len(me.vertices)) / np.maximum(n, 1)


def clean_wrists(me):
    """手首に写りこんだ、そでの黒を消す。黒い所のある面は、手の甲のきれいな肌の 1 点を写す"""
    P, parts = name_parts(me)
    light = brightness(me)
    uv = me.uv_layers.active.data
    a, b = (np.array(BONES["hand.L"][i]) for i in (1, 2))
    d = (b - a) / np.linalg.norm(b - a)
    for s in "LR":
        g = parts["hand." + s]
        along = (P[g] * (1 if s == "L" else -1, 1, 1) - a) @ d
        wrist = set(g[along < 0.022].tolist())
        skin = g[(along > 0.025) & (along < 0.06)]
        skin = int(skin[np.argsort(light[skin])[len(skin) * 3 // 4]])
        at = next(tuple(uv[i].uv) for p in me.polygons for i in p.loop_indices if me.loops[i].vertex_index == skin)
        for p in me.polygons:
            if wrist.issuperset(p.vertices):
                for i in p.loop_indices: uv[i].uv = at


def even_skin(me):
    """手と足に焼きこまれた強い光をならして、顔の肌の色にそろえる。指のあいだの影は残す"""
    P, parts = name_parts(me)
    img = next(i for i in bpy.data.images if i.size[0])
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    uv = me.uv_layers.active.data
    skin = np.zeros((h, w), bool)
    for g in (parts["hand.L"], parts["hand.R"], parts["leg.L"], parts["leg.R"]):
        own = set(g.tolist())
        for p in me.polygons:
            if not own.issuperset(p.vertices): continue
            q = np.array([uv[i].uv for i in p.loop_indices]) * (w, h)
            for k in range(1, len(q) - 1): fill_triangle(skin, q[[0, k, k + 1]])
    c = px[skin, :3]
    light = c.mean(1)
    ok = light > 0.42  # くつと、そでの黒は変えない
    mid = np.median(light[ok])
    even = SKIN_LIGHT * np.where(light < mid, (light / mid) ** 0.6, (light / mid) ** 0.15)
    c[ok] = np.array(SKIN) / np.mean(SKIN) * even[ok][:, None]
    px[skin, :3] = c.clip(0, 1)
    img.pixels.foreach_set(px.ravel())


def fill_triangle(mask, q):
    """三角形の内側を True にする。ふちは 2 px 広げる (縮めたとき、となりの色がにじまないように)"""
    h, w = mask.shape
    x0, y0 = np.maximum(np.floor(q.min(0)).astype(int) - 2, 0)
    x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int) + 3, (w, h))
    if x1 <= x0 or y1 <= y0: return
    gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
    e = np.roll(q, -1, 0) - q
    turn = 1 if e[0][0] * e[1][1] - e[0][1] * e[1][0] > 0 else -1
    inside = np.ones(gx.shape, bool)
    for (ax, ay), (ex, ey) in zip(q, e):
        inside &= turn * (ex * (gy - ay) - ey * (gx - ax)) >= -2 * max(math.hypot(ex, ey), 1e-6)
    mask[y0:y1, x0:x1] |= inside


def make_rig():
    arm = bpy.data.objects.new("Rig", bpy.data.armatures.new("Rig"))
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    flip = lambda p: (-p[0], p[1], p[2])
    for name, (parent, a, b) in BONES.items():
        for n, par, h, t in [(name, parent, a, b)] + ([(name[:-1] + "R", parent and parent.replace(".L", ".R"), flip(a), flip(b))] if name.endswith(".L") else []):
            e = arm.data.edit_bones.new(n)
            e.head, e.tail = h, t
            if par: e.parent = arm.data.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm


def jacket_weights(o, arm, idx):
    """上着だけの写しに自動の重みを付けて、読み取る"""
    use = ["hips", "spine", "chest"] + [f"{b}.{s}" for b in ("shoulder", "arm", "forearm") for s in "LR"]
    for b in arm.data.bones: b.use_deform = b.name in use
    c = o.copy()
    c.data = o.data.copy()
    bpy.context.collection.objects.link(c)
    keep = set(idx.tolist())
    import bmesh
    b = bmesh.new()
    b.from_mesh(c.data)
    b.verts.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[v for v in b.verts if v.index not in keep], context="VERTS")
    b.to_mesh(c.data)
    b.free()
    bpy.ops.object.select_all(action="DESELECT")
    c.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    W = {n: np.zeros(len(idx)) for n in use}
    names = [g.name for g in c.vertex_groups]
    for i, v in enumerate(c.data.vertices):  # 消した後も順番は同じ
        for g in v.groups: W[names[g.group]][i] = g.weight
    bpy.data.objects.remove(c)
    for b in arm.data.bones: b.use_deform = True
    print("上着の重みなし:", int((sum(W.values()) < 0.01).sum()), "/", len(idx))
    return W


def weigh(o, arm):
    me = o.data
    P, parts = name_parts(me)
    n = len(P)
    W = {b.name: np.zeros(n) for b in arm.data.bones}
    x, y, z = P.T  # P を動かすと、ここも変わる

    g = parts["jacket"]
    for k, w in jacket_weights(o, arm, g).items(): W[k][g] = w
    sleeve = sum(W[k][g] for k in W if k.startswith(("arm", "forearm")))
    trunk = (np.abs(x[g]) < 0.172) & (z[g] < 0.735) & (sleeve < 0.5)  # ポケットのあたりの胴。腕につられないように
    for k in W:
        if k.startswith(("arm", "forearm", "shoulder")):
            W["chest"][g] += np.where(trunk, W[k][g], 0) * ramp(z[g], 0.72, 0.82)
            W["spine"][g] += np.where(trunk, W[k][g], 0) * (1 - ramp(z[g], 0.72, 0.82))
            W[k][g] = np.where(trunk, 0, W[k][g])
    low = 1 - ramp(z[g], 0.60, 0.70)  # すそは腰に付ける。腕の下がりは入れない
    body = (np.abs(x[g]) < 0.18) & (sleeve < 0.5)
    for k in W: W[k][g] = np.where(body, W[k][g] * (1 - low), W[k][g])
    lap, left = lap_of(x[g], z[g])  # 上着のすそは、スカートと同じように太ももへ乗せる。別々に動くと、スカートをつきぬける
    W["hips"][g] += np.where(body, low * (1 - lap), 0)
    W["thigh.L"][g] += np.where(body, low * lap * left, 0)
    W["thigh.R"][g] += np.where(body, low * lap * (1 - left), 0)

    g = parts["head"]
    up = ramp(z[g], 0.965, 1.02)
    near = np.hypot(x[g], y[g] + 0.01) < 0.10  # 首
    dark = brightness(me)[g] < 0.45
    hang = np.where(dark & ~near, 1 - ramp(z[g], 0.98, 1.17), 0) * 0.9
    back = ramp(y[g], 0.02, 0.14)
    side = ramp(np.abs(x[g]), 0.13, 0.19) * (1 - back)
    skull = np.where(near, up, 1)
    W["neck"][g] = 1 - skull
    W["hair_back"][g] = hang * back
    for s, m in (("L", x[g] > 0), ("R", x[g] < 0)): W["hair." + s][g] = hang * side * m
    W["head"][g] = skull - hang * (back + side)

    g = parts["skirt"]
    # すその少し上に、内側をふさぐ面がある。しゃがむと足がつきぬけて見えるので、おくへ上げる
    roof = [i for i in g if 0.405 < P[i][2] < 0.425 and me.vertices[i].normal.z < -0.45]
    assert len(roof) >= 8, "スカートの内側の面が見つからない"
    for i in roof:
        P[i] = (P[i][0] * 0.92, P[i][1] * 0.92, 0.525)
        me.vertices[i].co = P[i]
    legs, left = lap_of(x[g], z[g])
    W["hips"][g] = 1 - legs
    W["thigh.L"][g] = legs * left
    W["thigh.R"][g] = legs * (1 - left)

    for s in "LR":
        g = parts["leg." + s]
        slim = 1 - 0.24 * ramp(z[g], 0.335, 0.39)  # スカートの中は細くする。曲げても、すそに食いこまない
        cx, cy = (0.069 if s == "L" else -0.069), -0.02
        for i, k in zip(g, slim): me.vertices[i].co = (cx + (P[i][0] - cx) * k, cy + (P[i][1] - cy) * k, P[i][2])
        shin = 1 - ramp(z[g], 0.24, 0.335)
        foot = 1 - ramp(z[g], 0.065, 0.12)
        W["thigh." + s][g] = 1 - shin
        W["shin." + s][g] = shin * (1 - foot)
        W["foot." + s][g] = shin * foot
        g = parts["hand." + s]
        a, b = (Vector(BONES["hand.L"][i]) for i in (1, 2))
        d = np.array((b - a).normalized())
        q = P[g] * (1 if s == "L" else -1, 1, 1)
        along = (q - np.array(a)) @ d
        palm = ramp(along, -0.02, 0.02)
        tip = ramp(along, 0.045, 0.085) * ramp(q[:, 1], -0.056, -0.042)  # 親指は、ほかの指と一緒に曲げない
        W["forearm." + s][g] = 1 - palm
        W["hand." + s][g] = palm * (1 - tip)
        W["fingers." + s][g] = palm * tip

    for g in parts["small"]:  # ボタンとポケットは、すぐ下の布と同じ動き
        c = P[g].mean(0)
        cloth = parts["jacket"]
        if abs(c[0]) < 0.2: cloth = cloth[(np.abs(x[cloth]) < 0.172) & (sleeve < 0.5)]  # 胴に付く物は、そばの袖につられないように
        for grp in ([g] if len(g) < 30 else [[i] for i in g]):
            d = ((P[cloth] - P[grp].mean(0)) ** 2).sum(1)
            near = np.argsort(d)[:5]
            f = 1 / (d[near] + 1e-5)
            for k in W: W[k][grp] = (W[k][cloth[near]] * f).sum() / f.sum()

    M = np.stack([W[k] for k in W], 1)
    M = np.where(M < np.sort(M, 1)[:, -4:-3], 0, M)  # 1 頂点に 4 本まで
    M[M < 0.01] = 0
    total = M.sum(1, keepdims=True)
    assert (total > 0).all(), "重みのない頂点がある"
    M /= total
    o.vertex_groups.clear()
    for j, k in enumerate(W):
        vg = o.vertex_groups.new(name=k)
        for i in np.nonzero(M[:, j])[0]: vg.add([int(i)], float(M[i, j]), "REPLACE")
    o.parent = arm
    o.modifiers.new("Rig", "ARMATURE").object = arm


# 確認用のポーズ。骨: [(世界の軸, 度), ...]。前に倒す・ひざを曲げる = X の +、前へ上げる = X の -
POSES = {
    "stand": {"arm.L": [("Y", 17)], "arm.R": [("Y", -17)]},
    "wave": {"arm.L": [("Y", -75)], "forearm.L": [("Y", -75)], "arm.R": [("Y", -17)], "head": [("Y", 8)]},
    "bow": {"hips": [("X", 12)], "spine": [("X", 18)], "chest": [("X", 10)], "head": [("X", 8)], "thigh.L": [("X", -12)], "thigh.R": [("X", -12)],
            "arm.L": [("Y", 20)], "arm.R": [("Y", -20)]},
    "crouch": {"hips": [("X", 12)], "spine": [("X", 14)], "thigh.L": [("X", -92)], "thigh.R": [("X", -92)], "shin.L": [("X", 118)], "shin.R": [("X", 118)],
               "foot.L": [("X", -38)], "foot.R": [("X", -38)], "arm.L": [("Y", 15), ("X", -60)], "arm.R": [("Y", -15), ("X", -60)],
               "forearm.L": [("X", -25)], "forearm.R": [("X", -25)]},
    "walk": {"thigh.L": [("X", -24)], "thigh.R": [("X", 18)], "shin.L": [("X", 6)], "shin.R": [("X", 28)], "arm.L": [("Y", 15), ("X", 25)],
             "arm.R": [("Y", -15), ("X", -25)], "forearm.R": [("X", -20)]},
    "hug": {"arm.L": [("Y", 10), ("X", -55), ("Z", -20)], "arm.R": [("Y", -10), ("X", -55), ("Z", 20)], "forearm.L": [("X", -40), ("Z", -45)], "forearm.R": [("X", -40), ("Z", 45)],
            "head": [("X", 14)]},
}


def pose(arm, turns):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        r = Matrix.Identity(3)
        for axis, deg in turns.get(pb.name, []): r = Matrix.Rotation(math.radians(deg), 3, axis) @ r
        rest = pb.bone.matrix_local.to_3x3()
        pb.rotation_quaternion = (rest.inverted() @ r @ rest).to_quaternion()


def shoot(arm):
    os.makedirs(SHOTS, exist_ok=True)
    s = bpy.context.scene
    s.render.engine = "BLENDER_WORKBENCH"
    s.display.shading.light = "STUDIO"
    s.display.shading.color_type = "TEXTURE"
    s.render.resolution_x, s.render.resolution_y = 520, 720
    s.world = bpy.data.worlds.new("w")
    s.display.shading.background_type = "VIEWPORT"
    s.display.shading.background_color = (0.75, 0.82, 0.9)
    s.render.film_transparent = False
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 1.75
    for name, turns in POSES.items():
        pose(arm, turns)
        for view, deg in (("a", 30), ("b", 90)):
            a = math.radians(deg)
            cam.location = (5 * math.sin(a), -5 * math.cos(a), 0.76)
            cam.rotation_euler = (math.pi / 2, 0, a)
            s.render.filepath = f"{SHOTS}/{name}_{view}.png"
            bpy.ops.render.render(write_still=True)
    pose(arm, {})
    bpy.data.objects.remove(cam)


o = load()
mark_face(o.data)
clean_wrists(o.data)
even_skin(o.data)
rig = make_rig()
weigh(o, rig)
print("頂点", len(o.data.vertices), "面", sum(len(p.vertices) - 2 for p in o.data.polygons), "骨", len(rig.data.bones))
if SHOTS: shoot(rig)
for i in bpy.data.images:
    if i.size[0] > TEX: i.scale(TEX, TEX)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_image_format="JPEG", export_jpeg_quality=88, export_animations=False, export_skins=True)
print("書き出し", OUT, os.path.getsize(OUT) // 1024, "KB")
