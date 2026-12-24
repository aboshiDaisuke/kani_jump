"""みくちゃん (毛糸のポンポンのカニ) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_mikuchan.py -- src/models/mikuchan.glb [テクスチャの確認用フォルダ]

お手本は art/reference_pompom_3colors.png。寸法はお手本を 3 倍に拡大した画像で測った
ピクセル数 (px) で書き、PX をかけてゲームの長さ (m) にする。

座標はゲーム (three.js) と同じ「x: 右, y: 上, z: 正面」で書き、Blender に渡す所だけ b() で変換する。

glb に入るもの
  Body      毛の下地 (影を落とす芯)
  Tuft      毛糸のふさ 1 本 (これをゲーム側で約 1 万本ならべる)
  TuftLow   軽量版のふさ
  Roots     ふさを植える点の表 (前半が太いふさ、後ろが細い糸くず。どちらも「先頭から n 個取っても均等」になる順)
  Limbs     フェルトのハサミと脚 (スキン付き)
  Eyes      目玉 2 つ (黒目はゲーム側のシェーダーで描く)
  Mouth     フェルトの口 (happy / surprised / dizzy の変形つき)
  Hat_*     着せかえ。_Soft: 布, _Shiny: つや, _Fluff: 白いふわふわを植える点
"""

import math
import os
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "src/models/mikuchan.glb")
DEBUG_DIR = os.path.abspath(argv[1]) if len(argv) > 1 else None

PX = 0.0016
FELT_SIZE = 0.55  # フェルトのテクスチャ 1 枚分の長さ (m)
rng = np.random.default_rng(20261224)


def b(p):
    """ゲーム座標 → Blender 座標"""
    return Vector((p[0], -p[2], p[1]))


def g(v):
    """Blender 座標 → ゲーム座標"""
    return np.array((v[0], v[2], -v[1]))


# ---------------------------------------------------------------------------
# テクスチャ: フェルト。細い繊維を 1 本ずつ描いて作る
# ---------------------------------------------------------------------------

def blur(a, r):
    """箱ぼかし 3 回 (≒ガウスぼかし)。端は折り返す"""
    for axis in (0, 1):
        for _ in range(3):
            pad = [(0, 0)] * a.ndim
            pad[axis] = (r + 1, r)
            c = np.cumsum(np.pad(a, pad, mode="wrap"), axis=axis)
            n = c.shape[axis]
            hi = np.take(c, range(2 * r + 1, n), axis=axis)
            lo = np.take(c, range(0, n - 2 * r - 1), axis=axis)
            a = (hi - lo) / (2 * r + 1)
    return a


class Canvas:
    """高さつきのキャンバス。手前にある繊維が勝つ"""

    def __init__(self, w, h, wrap=False):
        self.w, self.h, self.wrap = w, h, wrap
        self.z = np.full(w * h, -1e9)
        self.n = np.zeros((w * h, 3))
        self.shade = np.zeros(w * h)

    def fiber(self, xy, z, radius, shade):
        """折れ線 xy (px) に沿って丸い断面の糸を描く"""
        seg = np.diff(xy, axis=0)
        length = np.hypot(seg[:, 0], seg[:, 1])
        s = np.concatenate([[0], np.cumsum(length)])
        t = np.linspace(0, s[-1], max(2, int(s[-1] / 0.6)))
        px = np.interp(t, s, xy[:, 0])
        py = np.interp(t, s, xy[:, 1])
        pz = np.interp(t, s, z)
        rad = np.broadcast_to(radius, xy.shape[:1])
        pr = np.interp(t, s, rad)
        tx, ty = np.gradient(px), np.gradient(py)
        ln = np.hypot(tx, ty) + 1e-9
        nx, ny = -ty / ln, tx / ln
        k = int(math.ceil(rad.max()))
        for off in range(-k * 2, k * 2 + 1):
            f = off * 0.5
            q = f / pr
            ok = np.abs(q) < 1
            ix = np.floor(px + nx * f).astype(int)
            iy = np.floor(py + ny * f).astype(int)
            if self.wrap:
                ix %= self.w
                iy %= self.h
            else:
                ok &= (ix >= 0) & (ix < self.w) & (iy >= 0) & (iy < self.h)
            i = (iy * self.w + ix)[ok]
            up = np.sqrt(1 - q[ok] ** 2)
            zz = pz[ok] + up * pr[ok]
            win = zz > self.z[i]
            i, up, zz = i[win], up[win], zz[win]
            self.z[i] = zz
            self.n[i, 0] = nx[ok][win] * q[ok][win]
            self.n[i, 1] = ny[ok][win] * q[ok][win]
            self.n[i, 2] = up
            self.shade[i] = shade

    def result(self, ss, cavity_r, cavity_k):
        """(明るさ, すきまの暗さ, 法線, 不透明度) を縮小して返す"""
        h, w = self.h, self.w
        cover = (self.z > -1e8).astype(float).reshape(h, w)
        z = np.where(cover > 0, self.z.reshape(h, w), 0)
        ao = np.ones((h, w))
        for rr in (cavity_r, cavity_r * 3):
            avg = blur(z, rr) / np.maximum(blur(cover, rr), 1e-3)
            ao -= (avg - z) * cavity_k / 2
        ao = np.clip(ao, 0, 1.25) * cover
        shade = self.shade.reshape(h, w) * (0.42 + 0.58 * self.n[:, 2].reshape(h, w)) * cover
        nrm = self.n.reshape(h, w, 3) * cover[..., None]

        def down(a):
            return a.reshape(h // ss, ss, w // ss, ss, -1).mean((1, 3)).squeeze()
        alpha = down(cover)
        d = np.maximum(alpha, 1e-3)
        return down(shade) / d, down(ao) / d, down(nrm) / d[..., None], alpha


def fill_empty(a, alpha):
    """毛の無い所にまわりの色をにじませる (縮小表示で縁が黒くならないように)"""
    out, w = a * (alpha[..., None] > 0.02), (alpha > 0.02).astype(float)
    for r in (2, 6, 20):
        bw = blur(w, r)
        ba = blur(out, r) / np.maximum(bw, 1e-4)[..., None]
        hole = (w == 0) & (bw > 1e-3)
        out = np.where(hole[..., None], ba, out)
        w = np.where(hole, 1.0, w)
    return np.where(w[..., None] > 0, out, a.reshape(-1, a.shape[-1]).mean(0))


# ---------------------------------------------------------------------------
# テクスチャ: 毛糸のふさ。ちぢれた糸を 1 本ずつ本物の形で組み、写真に撮って絵にする
# ---------------------------------------------------------------------------

CELL_W, CELL_H, COLS, ROWS, SS = 128, 512, 8, 2, 2
TALL = CELL_H / CELL_W  # 1 マスは幅 1 x 高さ TALL
LOCKS = 13  # 0〜12: 毛束, 13〜15: はみ出した糸くず


def crimp(r, t, amp):
    """毛糸のちぢれ。大きなうねりと小さなちりちり"""
    u = np.clip(t * 2.5, 0, 1)
    return amp * u * (np.sin(t * r.uniform(8, 17) + r.uniform(0, 6.3)) + 0.55 * np.sin(t * r.uniform(24, 46) + r.uniform(0, 6.3)))


def curl(p, r, size, turn):
    """糸の先をくるんと丸める"""
    n = max(8, int(turn * 6))
    th = np.linspace(0, turn, n)
    d = unit(p[-1] - p[-3])
    inn = np.array((-p[-1, 0] * 2 + r.normal(0, 0.8), 0, r.normal(-0.3, 0.7)))
    inn = unit(inn - d * inn.dot(d))
    step = size * (th[1] - th[0])
    p = np.concatenate([p, p[-1] + np.cumsum((np.cos(th)[:, None] * d + np.sin(th)[:, None] * inn) * step, 0)])
    p[:, 0] = np.clip(p[:, 0], -0.47, 0.47)
    p[:, 1] = np.clip(p[:, 1], 0, TALL - 0.06)
    return p


def lock_strands(r, count, spread, reach, thick):
    """ちぢれた糸の束。根元は細くまとまり、先はばらけて 1 本ずつ輪になる。[(点, 太さ), ...]"""
    out = []
    t = np.linspace(0, 1, 72)
    fan = 0.45 + 0.55 * np.sin(np.clip(t / 0.75, 0, 1) * math.pi / 2)
    sway = crimp(r, t, 0.035)
    for i in range(count):
        a, rho = r.uniform(0, 6.283), math.sqrt((i + 0.5) / count)
        end = (TALL - 0.35) * (1 - 0.16 * rho * rho) * r.uniform(*reach) ** 0.7
        x = spread * rho * math.cos(a) * fan + sway + crimp(r, t, r.uniform(0.02, 0.05))
        z = spread * rho * math.sin(a) * fan + crimp(r, t, r.uniform(0.02, 0.05))
        p = curl(np.stack([x, t * end, z], 1), r, r.uniform(0.09, 0.17), r.uniform(1.4, 4.0))
        rad = np.full(len(p), r.uniform(*thick))
        rad[-10:] *= np.linspace(1, 0.55, 10)
        out.append((p, rad))
    return out


def wool_shader(value):
    """光が少し透ける白い毛"""
    m = bpy.data.materials.new("Wool")
    nt = m.node_tree
    nt.nodes.clear()
    kinds = ("BsdfDiffuse", "BsdfTranslucent", "MixShader", "OutputMaterial")
    front, through, mix, out = (nt.nodes.new("ShaderNode" + k) for k in kinds)
    front.inputs[0].default_value = through.inputs[0].default_value = (value, value, value, 1)
    mix.inputs[0].default_value = 0.35
    nt.links.new(front.outputs[0], mix.inputs[1])
    nt.links.new(through.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m


def tuft_atlas():
    """RGB = 明るさ (0〜1) と 不透明度。糸の間に光が入りこんだ、やわらかい影ごと写す"""
    scene = bpy.context.scene
    link = scene.collection.objects.link
    wool = [wool_shader(v) for v in (0.72, 0.84, 0.95)]
    for i in range(COLS * ROWS):
        r = np.random.default_rng(300 + i)
        strands = lock_strands(r, 24, 0.35, (0.5, 1), (0.040, 0.060)) if i < LOCKS else lock_strands(r, 6, 0.38, (0.5, 1), (0.026, 0.036))
        for k, m in enumerate(wool):
            cu = bpy.data.curves.new("strand", "CURVE")
            cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 1.0, 1
            cu.materials.append(m)
            for p, rad in strands[k::3]:
                sp = cu.splines.new("POLY")
                sp.points.add(len(p) - 1)
                co = np.stack([p[:, 0] + i % COLS + 0.5, -p[:, 2], p[:, 1] + i // COLS * TALL, np.ones(len(p))], 1)
                sp.points.foreach_set("co", co.ravel())
                sp.points.foreach_set("radius", rad)
            link(bpy.data.objects.new("strand", cu))
    scene.world = bpy.data.worlds.new("Sky")
    sky = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    sky.inputs[0].default_value, sky.inputs[1].default_value = (1, 1, 1, 1), 0.55
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle = 1.6, 1.2
    sun.rotation_euler = Vector((0, 0.75, -0.66)).to_track_quat("-Z", "Y").to_euler()  # 毛先と手前から照らす
    link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", COLS
    cam.location, cam.rotation_euler = (COLS / 2, -10, ROWS * TALL / 2), (math.pi / 2, 0, 0)
    link(cam)
    scene.camera = cam
    rd = scene.render
    rd.engine, rd.film_transparent = "CYCLES", True
    scene.cycles.samples, scene.cycles.max_bounces, scene.cycles.use_denoising = 64, 6, False
    rd.resolution_x, rd.resolution_y, rd.resolution_percentage = CELL_W * COLS * SS, CELL_H * ROWS * SS, 100
    scene.view_settings.view_transform = "Raw"
    rd.image_settings.file_format, rd.image_settings.color_mode, rd.image_settings.color_depth = "PNG", "RGBA", "16"
    rd.filepath = os.path.join(tempfile.mkdtemp(), "tuft.png")
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(rd.filepath)
    img.colorspace_settings.name = "Non-Color"
    img.alpha_mode = "CHANNEL_PACKED"
    a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(img.size[1], img.size[0], 4)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    big = a[..., 3]
    down = lambda v: v.reshape(CELL_H * ROWS, SS, CELL_W * COLS, SS).mean((1, 3))
    alpha = down(big)
    light = down(a[..., 0] * big) / np.maximum(alpha, 1e-3)
    out = np.zeros((*alpha.shape, 4))
    for i in range(COLS * ROWS):
        cx, cy = (i % COLS) * CELL_W, (i // COLS) * CELL_H
        view = (slice(cy, cy + CELL_H), slice(cx, cx + CELL_W))
        lo, hi = np.percentile(light[view][alpha[view] > 0.6], (2, 98))
        v = np.clip((light[view] - lo) / (hi - lo), 0, 1)
        out[view][..., :3] = fill_empty(v[..., None], alpha[view])
        out[view][..., 3] = np.clip(alpha[view] * (1.1 if i < LOCKS else 1.4), 0, 1)  # 細い糸は少し太らせて、遠くでも消えないように
    return out


def felt_maps(size=512, strokes=8000):
    """つなぎ目なしのフェルト。明るさ と 法線マップ"""
    c = Canvas(size * SS, size * SS, wrap=True)
    r = np.random.default_rng(7)
    for i in range(strokes):
        layer = i / strokes
        n = 40
        a = r.uniform(0, 6.283) + np.cumsum(r.normal(0, 0.12, n)) + r.uniform(-0.05, 0.05) * np.arange(n)
        step = r.uniform(2.5, 6.0)
        xy = np.cumsum(np.stack([np.cos(a), np.sin(a)], 1) * step, 0) + r.uniform(0, size * SS, 2)
        z = layer * 26 + r.normal(0, 3) + 5 * np.sin(np.linspace(0, 3.14, n))
        c.fiber(xy, z, r.uniform(2.0, 4.2), r.uniform(0.58, 0.95) + (0.45 if r.random() < 0.07 else 0))
    shade, ao, nrm, alpha = c.result(SS, 9, 0.045)
    v = np.where(alpha > 0.5, np.clip(shade * (0.45 + 0.55 * ao) * 0.9, 0, 1), 0.4)
    ln = np.linalg.norm(nrm, axis=2, keepdims=True)
    return np.repeat(v[..., None], 3, 2), nrm / np.maximum(ln, 1e-3) * 0.5 + 0.5


def straw_maps(size=256):
    """むぎわらの編み目 (u 方向に編みひもが走る)"""
    y, x = np.mgrid[0:size, 0:size] / size
    rows = 8
    row = np.floor(y * rows)
    v = (y * rows) % 1
    braid = np.sin((x * 16 + row * 0.5 + (v - 0.5) * 0.9 * np.where(row % 2, 1, -1)) * 2 * math.pi)
    h = np.sqrt(np.clip(1 - (2 * v - 1) ** 2, 0, 1)) * (0.72 + 0.28 * braid)
    lines = 0.9 + 0.1 * np.sin((x * 90 + v * 7) * 2 * math.pi)
    shade = np.clip((0.42 + 0.58 * h) * lines, 0, 1)
    gx = np.roll(h, -1, 1) - np.roll(h, 1, 1)
    gy = np.roll(h, -1, 0) - np.roll(h, 1, 0)
    n = np.dstack([-gx * 2.2, -gy * 2.2, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.repeat(shade[..., None], 3, 2), n * 0.5 + 0.5


def make_image(name, a):
    h, w = a.shape[:2]
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :a.shape[2]] = a
    img = bpy.data.images.new(name, w, h, alpha=a.shape[2] == 4, float_buffer=False)
    img.colorspace_settings.name = "Non-Color"
    img.alpha_mode = "CHANNEL_PACKED"
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    img.pack()
    if DEBUG_DIR:
        os.makedirs(DEBUG_DIR, exist_ok=True)
        img.save(filepath=os.path.join(DEBUG_DIR, name + ".png"))
    return img


# === ここから組み立て ===

# ---------------------------------------------------------------------------
# 体の形。ふさの先がつくる外側の面 (お手本の輪郭) を式で持つ
# ---------------------------------------------------------------------------

HALF_W = 0.685        # 横の半径
HALF_H = 0.630        # 高さの半分 (= 中心の高さ)
DEPTH = 0.93          # 横に対する奥行き
FUR = 0.10            # ふさの長さの目安
CORE = 0.078          # 外側の面から下地までの深さ (ふさは寝ているので、長さより浅い)
POLE_FRONT = np.array((0.0, 0.70, 0.62))   # 毛の分け目 (正面: 口の上)
POLE_BACK = np.array((-0.06, 0.80, -0.60))  # 毛の分け目 (背中: 中心の少し上)


def power(y):
    """上は丸く、下はどっしり"""
    return np.where(y >= HALF_H, 2.2, 2.55)


def skin_f(p, inset=0.0):
    """外側の面を 1 とする距離のものさし (<1 なら中)"""
    p = np.asarray(p, float)
    a, h = HALF_W - inset, HALF_H - inset
    n = power(p[..., 1])
    rho = np.hypot(p[..., 0], p[..., 2] / DEPTH) / a
    return (rho ** n + np.abs((p[..., 1] - HALF_H) / h) ** n) ** (1 / n)


def skin_normal(p):
    e = 1e-4
    d = np.stack([skin_f(p + np.eye(3)[i] * e) - skin_f(p - np.eye(3)[i] * e) for i in range(3)], -1)
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def front_z(x, y):
    """正面から見て (x, y) にある外側の面の z"""
    n = float(power(y))
    rho = HALF_W * max(0.0, 1 - abs((y - HALF_H) / HALF_H) ** n) ** (1 / n)
    return DEPTH * math.sqrt(max(0.0, rho * rho - x * x))


def body_mesh(inset, subdiv):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=1)
    o = bpy.context.active_object
    for v in o.data.vertices:
        d = g(v.co)
        q = np.array((0, HALF_H, 0)) + d * 0.2
        for _ in range(12):  # その方向で面に乗る長さを求める
            q = np.array((0, HALF_H, 0)) + (q - (0, HALF_H, 0)) / skin_f(q, inset)
        v.co = b(q)
    o.data.update()
    return o


# ---------------------------------------------------------------------------
# 部品づくりの道具
# ---------------------------------------------------------------------------

def material(name, rough=1.0, image=None, normal=None):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = rough
    if image:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = image
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        if image.name == "tuft":
            nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
    if normal:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = normal
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def new_object(name, verts, faces, mat=None, uv=None, smooth=True):
    """verts はゲーム座標。uv は頂点ごと"""
    me = bpy.data.meshes.new(name)
    me.from_pydata([b(v) for v in verts], [], faces)
    me.update()
    if uv is not None:
        layer = me.uv_layers.new(name="UVMap")
        idx = np.empty(len(me.loops), int)
        me.loops.foreach_get("vertex_index", idx)
        layer.data.foreach_set("uv", np.asarray(uv, np.float32)[idx].ravel())
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        me.materials.append(mat)
    return o


def grid_faces(nu, nv, close_u=False, close_v=False, flip=False):
    """nu x nv の格子 (添字 = i * nv + j)"""
    out = []
    for i in range(nu if close_u else nu - 1):
        for j in range(nv if close_v else nv - 1):
            a, c = i * nv + j, ((i + 1) % nu) * nv + j
            d, e = ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv
            out.append((a, e, d, c) if flip else (a, c, d, e))
    return out


def outward(o):
    """面の向きを外にそろえる"""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    return o


def activate(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def apply_modifiers(o):
    activate(o)
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


def box_uv(o, size):
    """向きの近い面から貼る UV (size m でテクスチャ 1 枚分)"""
    me = o.data
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for f in me.polygons:
        n = [abs(c) for c in f.normal]
        ax = n.index(max(n))
        u, v = [(1, 2), (0, 2), (0, 1)][ax]
        for li in f.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            layer.data[li].uv = (co[u] / size + ax * 0.37, co[v] / size + ax * 0.21)


def paint(o, color):
    """頂点カラー (リニア)。関数なら頂点のゲーム座標ごとに色を決める"""
    me = o.data
    layer = me.color_attributes.get("Color") or me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    for v, d in zip(me.vertices, layer.data):
        d.color = (*(color(g(v.co)) if callable(color) else color), 1.0)
    return o


def join(name, objs):
    activate(objs[0])
    for o in objs:
        o.select_set(True)
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = o.data.name = name
    return o


def points(name, pos, attrs):
    """点の表。attrs は {名前: (n, 3) の配列}"""
    o = new_object(name, pos, [], smooth=False)
    for k, a in attrs.items():
        layer = o.data.attributes.new(k, "FLOAT_VECTOR", "POINT")
        layer.data.foreach_set("vector", np.asarray(a, np.float32).ravel())
    return o


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


# ---------------------------------------------------------------------------
# ふさ
# ---------------------------------------------------------------------------

def tuft_geo(name, rows, mat):
    """毛束の絵を貼る細長い札 1 枚。x: 幅 (-0.5〜0.5), y: 根元→先 (0〜1)。
    ゲーム側で先を曲げ、軸のまわりに回してカメラへ向けるので、どこから見ても丸いふさに見える"""
    verts = [(u - 0.5, j / rows, 0) for u in (0, 1) for j in range(rows + 1)]
    return new_object(name, verts, grid_faces(2, rows + 1), mat, [(x + 0.5, y) for x, y, _ in verts])


def farthest_order(p, n):
    """遠い点から順に選ぶ。どこで打ち切っても均等に散らばる"""
    pick = [0]
    d = np.linalg.norm(p - p[0], axis=1)
    for _ in range(n - 1):
        i = int(np.argmax(d))
        pick.append(i)
        d = np.minimum(d, np.linalg.norm(p - p[i], axis=1))
    return np.array(pick)


def surface_samples(o, count):
    me = o.data
    me.calc_loop_triangles()
    tri = np.array([[g(me.vertices[i].co) for i in t.vertices] for t in me.loop_triangles])
    area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    k = rng.choice(len(tri), count, p=area / area.sum())
    u, v = rng.random((2, count))
    f = u + v > 1
    u[f], v[f] = 1 - u[f], 1 - v[f]
    t = tri[k]
    return t[:, 0] + (t[:, 1] - t[:, 0]) * u[:, None] + (t[:, 2] - t[:, 0]) * v[:, None]


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


HAT_IDS = ("ribbon", "straw", "party", "headphones", "santa", "crown")  # config.js の HATS と同じ順
N_TUFT, N_WISP = 9600, 1400


def bvh_of(objs):
    v, f = [], []
    for o in objs:
        base = len(v)
        v += [o.matrix_world @ x.co for x in o.data.vertices]
        f += [[i + base for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(v, f)


def make_roots(base, limbs, mouth, eyes, hats):
    """ふさを植える点と、向き・大きさ・影・帽子でつぶれる量を決める"""
    p = surface_samples(base, 44000)
    p = p[(p[:, 1] > CORE + 0.012) | (rng.random(len(p)) < 0.12)]  # 底の裏は少なく
    p = p[farthest_order(p, N_TUFT + N_WISP)]
    count = len(p)
    wisp = np.zeros(count, bool)
    wisp[np.linspace(4, count - 1, N_WISP).astype(int)] = True
    n = skin_normal(p)

    # 毛並み: 分け目から外へ流れ、下半分は重みで少し垂れる。分け目のまわりだけは、ばらつきながら下へ寝かせる
    # (全部が外を向くと真ん中がくぼんで穴に見える)
    pole = np.where(p[:, 2:3] > 0.1, POLE_FRONT, POLE_BACK)
    away = p - pole
    dist = np.linalg.norm(away, axis=1)
    t = unit(away - (away * n).sum(1, keepdims=True) * n)
    t[:, 1] -= 0.75 * np.clip((1.10 - p[:, 1]) / 0.7, 0, 1)
    calm = np.clip(dist / 0.50, 0, 1)[:, None]
    t = unit(t + np.cross(n, t) * 0.9 * (1 - calm))  # ゆるい渦
    knot = p[farthest_order(p, 2100)]  # 4 束ずつ寄り集まって、丸いふさになる
    group = np.argmin(np.linalg.norm(p[:, None] - knot[None], axis=2), axis=1)
    t = t * calm + np.array((0, -0.6, 0)) * (1 - calm) + rng.normal(0, 1, knot.shape)[group] * (0.62 - 0.42 * calm) + rng.normal(0, 1, t.shape) * 0.12
    t = unit(t - (t * n).sum(1, keepdims=True) * n)
    gather = knot[group] - p
    gather -= (gather * n).sum(1, keepdims=True) * n

    # ふさの伸びる向き。面から起きた角度 (度) で決める
    rise = np.interp(dist, [0, 0.35, 0.8], [62, 52, 42]) + rng.normal(0, 6, knot.shape[0])[group] + rng.normal(0, 4, count)
    rise[wisp] += rng.uniform(0, 18, wisp.sum())
    a = np.radians(np.clip(rise, 30, 86))[:, None]
    up = unit(t * np.cos(a) + n * np.sin(a) + gather * 2.9)
    face = unit(n - (n * up).sum(1, keepdims=True) * up)  # ふさの表の向き

    dome = 1 - 0.16 * np.clip(np.linalg.norm(gather, axis=1) / 0.03, 0, 1.3) ** 2  # ふさの頭を丸く
    length = FUR * dome * (rng.uniform(1.62, 1.90, knot.shape[0])[group] + rng.uniform(-0.08, 0.08, count)) * np.where(wisp, 1.06, 1)
    width = rng.uniform(0.040, 0.052, count) * np.where(wisp, 1.25, 1)
    seed = np.where(wisp, LOCKS + rng.integers(0, COLS * ROWS - LOCKS, count), rng.integers(0, LOCKS, count)) + rng.uniform(0.02, 0.98, count)

    # 口・目・手足のそばは短くして、部品が毛に沈んで見えるようにする
    keep = np.ones(count, bool)
    for tree, near, far, low in ((bvh_of([mouth]), 0.0, 0.06, 0.72), (bvh_of([eyes]), 0.0, 0.07, 0.55), (bvh_of([limbs]), 0.0, 0.03, 0.95)):
        for i in range(count):
            tip = p[i] + up[i] * length[i] * 0.8
            hit = min(tree.find_nearest(b(q))[3] for q in (tip, (p[i] + tip) / 2))
            length[i] *= low + (1 - low) * float(np.clip((hit - near) / (far - near), 0, 1))
            inside = tree.ray_cast(b(p[i]), b(n[i]), 0.3)
            if tree.find_nearest(b(p[i]))[3] < 0.012 and inside[0] is None:
                keep[i] = False  # 根元が部品の中

    # 影: 床に近い所と口・目の下は暗い
    ao = np.interp(p[:, 1], [0.05, 0.25, 0.6, 1.05], [0.22, 0.44, 0.66, 1.0]) * rng.uniform(0.94, 1.04, count)
    ao *= 1.03 - 0.20 * np.clip(np.linalg.norm(gather, axis=1) / 0.034, 0, 1.2) ** 2  # ふさとふさの間は少し濃く
    shade = bvh_of([mouth, eyes, limbs])
    for i in range(count):
        for q in ((0, 1, 0.25), (0.5, 0.8, 0), (-0.5, 0.8, 0)):
            if shade.ray_cast(b(p[i] + n[i] * 0.05), b(q).normalized(), 0.22)[0] is not None:
                ao[i] *= 0.93

    # 帽子でつぶれる量 (1 = 当たらない, 0 = 根元から当たる)
    press = np.ones((count, 6))
    for k, hid in enumerate(HAT_IDS):
        tree = bvh_of(hats[hid])
        for i in range(count):
            for d in (up[i], n[i]):
                hit = tree.ray_cast(b(p[i]), b(d), float(length[i]) * 1.15)
                if hit[0] is not None:
                    press[i, k] = min(press[i, k], hit[3] / (length[i] * 1.15))
    lean = rng.uniform(-1, 1, count)
    s = np.concatenate([np.flatnonzero(keep & ~wisp), np.flatnonzero(keep & wisp)])  # 毛束が先、糸くずが後
    return points("Roots", p[s], {
        "_up": up[s], "_face": face[s],
        "_size": np.stack([width, length, seed], 1)[s],
        "_look": np.stack([ao, lean, wisp.astype(float)], 1)[s],
        "_hata": press[s, :3], "_hatb": press[s, 3:],
    })


# ---------------------------------------------------------------------------
# 手足 (フェルトを綿でふくらませた指)
# ---------------------------------------------------------------------------

LIMB_Z = 0.12  # 付け根の前後の位置
# 指: 名前 (空なら親の骨だけで動く), 付け根の関節 (px), 芯の点と太さ [(x, y, 半径), ...] (px), 前後の位置 (付け根, 真ん中, 先), 奥行きの倍率, ねじれ (度)
# 横から見ると、付け根は前寄りにそろい、先は指ごとに前後へずれて重なる
# ハサミはお手本の丸い二股のまま、切れこみを深くして先を内側へ曲げ、遠目でも「はさむ形」に見えるようにする
CLAW = [("", None, [(285, 590, 50), (330, 618, 48), (360, 640, 54)], (0.110, 0.110, 0.110), 0.70, 0),
        ("A", (370, 690), [(345, 640, 60), (352, 764, 74), (420, 842, 56)], (0.110, 0.105, 0.100), 1.05, 12),
        ("B", (410, 655), [(345, 630, 64), (502, 676, 80), (588, 768, 62)], (0.114, 0.114, 0.112), 1.10, 14)]
LEG = [("1", (400, 470), [(320, 465, 74), (490, 482, 80), (600, 452, 71)], (0.118, 0.100, 0.068), 1.12, 12),
       ("2", (400, 385), [(320, 400, 70), (475, 336, 75), (572, 300, 68)], (0.132, 0.100, 0.075), 1.02, -24),
       ("3", (380, 290), [(320, 320, 62), (425, 218, 67), (499, 156, 61)], (0.125, 0.128, 0.128), 0.96, -14)]
CLAW_PIVOT, LEG_PIVOT = (285, 600), (300, 400)


def spine(pts, k):
    """3 点を通るなめらかな曲線 (x, y, 半径)"""
    p0, p1, p2 = (np.array(p, float) for p in pts)
    c = 2 * p1 - (p0 + p2) / 2
    return (1 - k) ** 2 * p0 + 2 * k * (1 - k) * c + k * k * p2


def limb_mesh(name, fingers, mat, target):
    balls = []
    for _, _, pts, depth, dz, tilt in fingers:
        for k in np.linspace(0, 1, 15):
            x, y, r = spine(pts, k)
            z = spine([(d, 0, 0) for d in depth], k)[0]
            bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=r * PX, location=b((x * PX, y * PX, z)))
            o = bpy.context.active_object
            grow = min(1, k / 0.65)
            o.scale = (1, dz * (0.52 + 0.48 * grow), 1 - 0.10 * grow * abs(tilt) / 26)  # 付け根は毛にはさまれて薄い
            o.rotation_euler.x = math.radians(tilt) * grow
            balls.append(o)
    o = join(name, balls)
    activate(o)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    rm = o.modifiers.new("Remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = 0.009
    sm = o.modifiers.new("Smooth", "SMOOTH")
    sm.factor, sm.iterations = 0.5, 2
    # 手縫いらしい、ゆるいふくらみのむら
    tex = bpy.data.textures.new(name + "Lump", "CLOUDS")
    tex.noise_scale = 0.13
    dp = o.modifiers.new("Lump", "DISPLACE")
    dp.texture, dp.strength, dp.mid_level = tex, 0.016, 0.5
    apply_modifiers(o)
    dc = o.modifiers.new("Decimate", "DECIMATE")
    dc.ratio = target / tris(o)
    apply_modifiers(o)
    o.data.shade_smooth()
    o.data.materials.clear()
    o.data.materials.append(mat)
    box_uv(o, FELT_SIZE)
    return o


def limb_weights(o, prefix, side, fingers):
    """指ごとの曲がりやすさ。付け根は親の骨、先は指の骨"""
    base = o.vertex_groups.new(name=prefix)
    groups = [o.vertex_groups.new(name=f"{prefix}_{f[0]}") if f[0] else None for f in fingers]
    curves = [np.array([spine(f[2], k) for k in np.linspace(0, 1, 40)]) for f in fingers]
    for v in o.data.vertices:
        p = g(v.co)
        q = np.array((abs(p[0]) / PX, p[1] / PX))
        d, s = [], []
        for c in curves:
            m = np.hypot(c[:, 0] - q[0], c[:, 1] - q[1]) - c[:, 2]
            j = int(np.argmin(m))
            d.append(m[j])
            s.append(j / 39)
        w = np.exp(-(np.array(d) - min(d)) / 9.0)
        w /= w.sum()
        w *= [np.clip((x - 0.12) / 0.45, 0, 1) if f[0] else 0 for x, f in zip(s, fingers)]
        base.add([v.index], float(1 - w.sum()), "REPLACE")
        for grp, x in zip(groups, w):
            if x > 0.002:
                grp.add([v.index], float(x), "REPLACE")


def make_limbs(mat):
    parts, bones = [], []
    for kind, fingers, pivot, target in (("Claw", CLAW, CLAW_PIVOT, 1700), ("Leg", LEG, LEG_PIVOT, 2000)):
        right = limb_mesh(kind + "R", fingers, mat, target)
        left = right.copy()
        left.data = right.data.copy()
        left.name = kind + "L"
        bpy.context.scene.collection.objects.link(left)
        left.data.transform(Matrix.Scale(-1, 4, Vector((1, 0, 0))))
        left.data.flip_normals()
        for o, s, tag in ((right, 1, "R"), (left, -1, "L")):
            limb_weights(o, kind + tag, s, fingers)
            bones.append((kind + tag, None, (s * pivot[0], pivot[1])))
            bones += [(f"{kind}{tag}_{f[0]}", kind + tag, (s * f[1][0], f[1][1])) for f in fingers if f[0]]
            parts.append(o)
    limbs = join("Limbs", parts)
    arm = bpy.data.armatures.new("Rig")
    rig = bpy.data.objects.new("Rig", arm)
    bpy.context.scene.collection.objects.link(rig)
    activate(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    for name, parent, (x, y) in bones:
        e = arm.edit_bones.new(name)
        e.head = b((x * PX, y * PX, LIMB_Z))
        e.tail = e.head + Vector((0, 0.05, 0))
        if parent:
            e.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    limbs.parent = rig
    limbs.modifiers.new("Rig", "ARMATURE").object = rig
    return limbs


# ---------------------------------------------------------------------------
# 目・口
# ---------------------------------------------------------------------------

EYE_R = 0.192
EYE_TILT = -5  # 目玉の合わせ目の傾き (度。マイナスで上が後ろへ)
EYES = [(-124 * PX, 810 * PX, 0.205), (124 * PX, 810 * PX, 0.205)]


def make_eyes(mat):
    """つやのある玉。前の透明な殻と、ひとまわり小さい後ろの殻が、ふちどりのある合わせ目でつながる。
    正面からは、合わせ目のふちが外側にもう 1 本の線になって見える"""
    ang = np.radians(np.concatenate([np.linspace(0, 88, 12), [90, 92, 93.5, 95, 96.5, 98, 100, 103], np.linspace(110, 180, 8)]))
    seg = 36
    tilt = math.radians(EYE_TILT)
    verts, uv, faces = [], [], []
    for k, c in enumerate(EYES):
        base = len(verts)
        for a in ang:
            deg = math.degrees(a)
            r = EYE_R * (1 + 0.036 * math.exp(-((deg - 95) / 4.2) ** 2) - 0.018 * min(1, max(0, (deg - 95) / 6)))
            for j in range(seg):
                t = j / seg * 2 * math.pi
                x, y, z = r * math.sin(a) * math.cos(t), r * math.sin(a) * math.sin(t), r * math.cos(a)
                verts.append((c[0] + x, c[1] + y * math.cos(tilt) - z * math.sin(tilt), c[2] + y * math.sin(tilt) + z * math.cos(tilt)))
                uv.append((k, 0))  # どちらの目かをシェーダーに伝える
        faces += [tuple(i + base for i in f) for f in grid_faces(len(ang), seg, close_v=True)]
    return outward(new_object("Eyes", verts, faces, mat, uv))


def mouth_shape(kind, s):
    """口の芯の線 (s: -1〜1) → (x, y, 太さの半分, 体からの浮き)"""
    cap = 1 - 0.20 * abs(s) ** 3
    if kind == "smile":  # 大きな円の下側
        th = math.radians(39.5) * s
        return 0.61 * math.sin(th), 0.566 + 0.61 * (1 - math.cos(th)), 0.083 * cap, 0.004
    if kind == "happy":
        th = math.radians(66) * s
        return 0.485 * math.sin(th), 0.43 + 0.50 * (1 - math.cos(th)), 0.096 * cap, 0.02
    if kind == "surprised":  # 端どうしがくっついて輪になる
        th = math.radians(178) * s
        return 0.115 * math.sin(th), 0.55 - 0.135 * math.cos(th), 0.062, 0.03
    if kind == "dizzy":
        return 0.37 * s, 0.55 + 0.055 * math.sin(s * 3 * math.pi), 0.066 * cap, 0.014
    raise ValueError(kind)


def mouth_verts(kind, nu=44, nv=14):
    """芯の線にそった太いひも。体の丸みに沿わせる"""
    S = np.linspace(-1, 1, nu)
    core, half, tang = [], [], []
    for s in S:
        x, y, h, lift = mouth_shape(kind, s)
        n = skin_normal(np.array((x, y, front_z(x, y))))
        core.append(np.array((x, y, front_z(x, y))) + n * lift)
        half.append(h)
    core = np.array(core)
    tang = unit(np.gradient(core, axis=0))
    out = []
    for i in range(nu):
        n = skin_normal(core[i])
        side = unit(np.cross(tang[i], n))
        n = np.cross(side, tang[i])
        for j in range(nv):
            a = j / nv * 2 * math.pi
            out.append(core[i] + side * math.cos(a) * half[i] + n * math.sin(a) * half[i] * 0.72)
    # 両端の丸いふた
    for e, sgn in ((0, -1), (nu - 1, 1)):
        for ring in (0.45, 0.8, 0.97):
            k = math.sqrt(1 - ring * ring)
            for j in range(nv):
                q = out[e * nv + j]
                out.append(core[e] + (q - core[e]) * k + tang[e] * sgn * half[e] * ring)
        out.append(core[e] + tang[e] * sgn * half[e])
    return out


def make_mouth(mat, nu=44, nv=14):
    faces = grid_faces(nu, nv, close_v=True)
    base = nu * nv
    for e, flip in ((0, True), (nu - 1, False)):
        prev = e * nv
        for ring in range(3):
            cur = base + ring * nv
            for j in range(nv):
                q = (prev + j, cur + j, cur + (j + 1) % nv, prev + (j + 1) % nv)
                faces.append(q[::-1] if flip else q)
            prev = cur
        tip = base + 3 * nv
        for j in range(nv):
            q = (prev + j, tip, prev + (j + 1) % nv)
            faces.append(q[::-1] if flip else q)
        base = tip + 1
    o = new_object("Mouth", mouth_verts("smile", nu, nv), faces, mat)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    o.data.shade_smooth()
    box_uv(o, FELT_SIZE)
    o.shape_key_add(name="smile")
    for kind in ("happy", "surprised", "dizzy"):
        k = o.shape_key_add(name=kind)
        for d, v in zip(k.data, mouth_verts(kind, nu, nv)):
            d.co = b(v)
    return o


# ---------------------------------------------------------------------------
# 着せかえ。帽子は目玉のすぐ後ろ (頭のてっぺん) に、少し後ろへ傾けてのせる
# ---------------------------------------------------------------------------

def srgb(h):
    c = np.array([(h >> 16) & 255, (h >> 8) & 255, h & 255]) / 255
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


class Seat:
    """帽子の座る場所。back 度うしろへ、roll 度よこへ傾ける"""

    def __init__(self, pos, back=0.0, roll=0.0):
        t, r = math.radians(-back), math.radians(roll)
        rx = np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
        rz = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])
        self.m, self.pos = rx @ rz, np.array(pos, float)

    def __call__(self, verts):
        return np.asarray(verts, float) @ self.m.T + self.pos

    def dirs(self, v):
        return np.asarray(v, float) @ self.m.T


def lathe(name, seat, profile, seg, mat, color, wave=None, closed=False, vscale=1.0, uscale=1.0):
    """profile: [(半径, 高さ), ...] を y 軸まわりに回す"""
    pr = np.array(profile, float)
    n = len(pr)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))])
    verts, uv = [], []
    for i in range(seg + 1):
        a = i / seg * 2 * math.pi
        for j, (r, y) in enumerate(pr):
            dy = wave(r, a) if wave else 0
            verts.append((r * math.sin(a), y + dy, r * math.cos(a)))
            uv.append((i / seg * uscale, s[j] * vscale))
    o = new_object(name, seat(verts), grid_faces(seg + 1, n), mat, uv)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    if closed:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    o.data.shade_smooth()
    return paint(o, color)


def ball(name, seat, pos, scale, mat, color, segs=16, rings=10):
    prof = [(math.sin(a), -math.cos(a)) for a in np.linspace(0, math.pi, rings + 1)]
    sc = np.broadcast_to(np.array(scale, float), (3,))
    return lathe(name, lambda v: seat(np.asarray(v) * sc + pos), prof, segs, mat, color, closed=True)


def tube(name, seat, path, radius, mat, color, nv=10, flat=1.0, up=(0, 0, 1), close=False):
    """曲線にそった管。flat < 1 で平たくなる (up の向きに薄い)"""
    path = np.array(path, float)
    n = len(path)
    rad = np.broadcast_to(radius, (n,))
    t = unit(np.roll(path, -1, 0) - np.roll(path, 1, 0)) if close else unit(np.gradient(path, axis=0))
    verts = []
    for i in range(n):
        s = unit(np.cross(t[i], np.array(up, float)))
        w = np.cross(s, t[i])
        for j in range(nv):
            a = j / nv * 2 * math.pi
            verts.append(path[i] + s * math.cos(a) * rad[i] + w * math.sin(a) * rad[i] * flat)
    o = new_object(name, seat(verts), grid_faces(n, nv, close_u=close, close_v=True), mat)
    if not close:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
        bm.to_mesh(o.data)
        bm.free()
    outward(o)
    o.data.shade_smooth()
    box_uv(o, FELT_SIZE)
    return paint(o, color)


def fluff(name, seat, pos, nrm, length, width):
    """白いふわふわ (サンタのふち・ボンボン) を植える点"""
    pos, nrm = np.asarray(pos, float), unit(np.asarray(nrm, float))
    # ふさの絵は細い束なので、1 点のまわりに 3 本ずつ、ずらして植える
    pos, nrm = np.repeat(pos, 3, 0), np.repeat(nrm, 3, 0)
    d = rng.normal(0, 0.014, pos.shape)
    pos = pos + d - (d * nrm).sum(1, keepdims=True) * nrm
    c = len(pos)
    t = rng.normal(0, 1, (c, 3)) + (0, -0.5, 0)
    t = unit(t - (t * nrm).sum(1, keepdims=True) * nrm)
    a = np.radians(rng.uniform(38, 66, c))[:, None]
    up = t * np.cos(a) + nrm * np.sin(a)
    face = -t * np.sin(a) + nrm * np.cos(a)
    size = np.stack([rng.uniform(0.9, 1.15, c) * width, rng.uniform(0.85, 1.15, c) * length, rng.integers(0, LOCKS, c) + 0.5], 1)
    look = np.stack([np.full(c, 0.98), rng.uniform(-1, 1, c), np.zeros(c)], 1)
    one = np.ones((c, 3))
    return points(name, seat(pos), {"_up": seat.dirs(up), "_face": seat.dirs(face), "_size": size, "_look": look, "_hata": one, "_hatb": one})


def sphere_points(c, r, n):
    i = np.arange(n) + 0.5
    ph, th = np.arccos(1 - 2 * i / n), math.pi * (1 + 5 ** 0.5) * i
    d = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1)
    return np.array(c) + d * r, d


def hat_ribbon(soft, shiny, straw):
    """ふっくらした布のちょうリボン。輪が目玉の上にのぞく"""
    seat = Seat((0, 1.27, -0.09), back=14)
    main = srgb(0x23A9C4)
    parts = []
    for s in (-1, 1):
        nu, nv = 18, 20
        verts, uv = [], []
        ang = math.radians(33)
        for i in range(nu):
            k = i / (nu - 1)
            L = 0.47 * k
            h = 0.052 + 0.150 * math.sin(min(1, k * 1.12) * math.pi / 2) ** 1.3
            d = 0.045 + 0.055 * math.sin(k * math.pi)
            if k > 0.86:  # 先を丸く閉じる
                q = math.sqrt(max(0, 1 - ((k - 0.86) / 0.14) ** 2))
                h, d = h * (0.45 + 0.55 * q) if k < 1 else 0.001, d * q + 0.001
            for j in range(nv):
                a = j / nv * 2 * math.pi
                fold = 1 + 0.20 * math.cos(a * 4 + 0.6) * (1 - k) ** 1.5  # 結び目のしわ
                y, z = h * math.cos(a) * fold, d * math.sin(a) * fold
                x = 0.035 + L
                verts.append((s * (x * math.cos(ang) - y * math.sin(ang)), x * math.sin(ang) + y * math.cos(ang) + 0.045, z))
                uv.append((k, j / nv))
        o = outward(new_object("loop", seat(verts), grid_faces(nu, nv, close_v=True), soft, uv))
        o.data.shade_smooth()
        box_uv(o, FELT_SIZE)
        parts.append(paint(o, main))
        # 垂れ (背中がわ)
        nu2 = 12
        verts = []
        for i in range(nu2):
            k = i / (nu2 - 1)
            cx = s * (0.02 + 0.19 * k + 0.02 * math.sin(k * 5))
            cy = 0.05 - 0.02 * k - 0.24 * k * k
            cz = -0.03 - 0.36 * math.sin(k * 1.45)
            for w, th in ((-1, 0), (0, 0), (1, 0)):
                notch = -0.05 * (1 - abs(w)) * (k > 0.99)
                verts.append((cx + w * (0.035 + 0.05 * k), cy - notch + 0.012 * w * s, cz - notch * 0.4 + 0.014 * math.sin(k * 7) - 0.012 * abs(w)))
        o = new_object("tail", seat(verts), grid_faces(nu2, 3), soft)
        sol = o.modifiers.new("t", "SOLIDIFY")
        sol.thickness, sol.offset = 0.022, 0
        apply_modifiers(o)
        outward(o)
        o.data.shade_smooth()
        box_uv(o, FELT_SIZE)
        parts.append(paint(o, main))
    parts.append(ball("knot", seat, (0, 0.055, 0), (0.062, 0.075, 0.07), soft, srgb(0x1B93AD), 14, 10))
    box_uv(parts[-1], FELT_SIZE)
    return [join("Hat_ribbon_Soft", parts)]


def hat_straw(soft, shiny, straw):
    """目玉の上と背中の毛で支えた、あみだかぶりの麦わらぼうし"""
    seat = Seat((0, 1.325, -0.155), back=31)
    tan = lambda p: (0.98, 0.72, 0.36)
    wave = lambda r, a: (0.02 * math.sin(a * 3 + 0.8) + 0.014 * math.sin(a * 5)) * max(0, r - 0.34) / 0.3 if r > 0.34 else 0
    top = [(0, 0.29), (0.09, 0.287), (0.17, 0.274), (0.235, 0.243), (0.277, 0.19), (0.296, 0.12), (0.306, 0.05), (0.325, 0.012),
           (0.37, 0.0), (0.45, -0.004), (0.53, -0.004), (0.60, 0.004), (0.655, 0.018), (0.668, 0.014), (0.655, 0.0)]
    under = [(0.60, -0.014), (0.53, -0.022), (0.45, -0.022), (0.37, -0.018), (0.29, -0.012), (0.27, 0.10), (0.0, 0.2)]
    hat = lathe("hat", seat, (top + under)[::-1], 56, straw, tan, wave=wave, vscale=2.6, uscale=6)
    band = lathe("band", seat, [(0.300, 0.010), (0.332, 0.014), (0.326, 0.060), (0.313, 0.112), (0.286, 0.114)][::-1], 56, soft, srgb(0x1F3F7A))
    box_uv(band, FELT_SIZE)
    # うしろの結び目 (プレイ中に見える)
    parts = [band]
    for s in (-1, 1):
        parts.append(ball("bow", seat, (s * 0.062, 0.068, -0.345), (0.062, 0.042, 0.024), soft, srgb(0x1F3F7A), 12, 8))
        tail = [(s * (0.012 + 0.055 * k), 0.05 - 0.05 * k + 0.012 * math.sin(k * 5), -0.33 - 0.20 * k) for k in np.linspace(0, 1, 8)]
        parts.append(tube("tail", seat, tail, np.linspace(0.016, 0.034, 8), soft, srgb(0x1F3F7A), nv=8, flat=0.22, up=(0, 1, 0)))
    parts.append(ball("knot", seat, (0, 0.068, -0.350), (0.022, 0.03, 0.026), soft, srgb(0x16305F), 10, 8))
    return [join("Hat_straw_Weave", [hat]), join("Hat_straw_Soft", parts)]


def hat_party(soft, shiny, straw):
    """ななめしまのとんがり帽子。てっぺんとふちに白いボンボン"""
    seat = Seat((0, 1.14, -0.17), back=11, roll=-5)
    colors = [0x2FB7D6, 0xFFF7E3, 0xFFB52E, 0xFFF7E3, 0x7C5BD0, 0xFFF7E3]
    n, h, r0 = 12, 0.60, 0.275
    parts = []
    for i in range(n):
        verts, uv = [], []
        for a in range(5):
            for j in range(15):
                k = j / 14
                th = (i + a / 4) / n * 2 * math.pi + k * 1.5
                r = r0 * (1 - k) + 0.008
                verts.append((r * math.sin(th), h * k, r * math.cos(th)))
                uv.append((a / 4, k))
        o = new_object("stripe", seat(verts), grid_faces(5, 15), shiny, uv)
        parts.append(paint(o, srgb(colors[i % 6])))
    pos, d = sphere_points((0, h + 0.01, 0), 0.035, 70)
    th = np.linspace(0, 2 * math.pi, 130, endpoint=False)
    row = np.arange(130) % 3 - 1  # 3 段に植える
    ring = np.stack([np.sin(th) * (r0 - 0.01), 0.02 + 0.022 * row, np.cos(th) * (r0 - 0.01)], 1)
    out = np.stack([np.sin(th), 0.7 * row, np.cos(th)], 1)
    return [join("Hat_party_Shiny", parts), fluff("Hat_party_Fluff", seat, np.concatenate([pos, ring]), np.concatenate([d, out]), 0.075, 0.042)]


def hat_headphones(soft, shiny, straw):
    """うしろから耳当てがよく見えるヘッドホン"""
    seat = Seat((0, 0, 0))
    c = np.array((0.575, 0.80, -0.30))
    n = skin_normal(c)
    white, mint, dark = srgb(0xF6F3EC), srgb(0x18B79A), srgb(0x23252E)
    top = np.array((0, 1.52, -0.13))
    parts, pads = [], []
    path = []
    for k in np.linspace(-1, 1, 41):
        a = k * math.pi / 2
        q = np.array((0.64 * math.sin(a), 0.86 + (top[1] - 0.86) * math.cos(a) ** 0.92, 0))
        q[2] = c[2] - 0.02 + (top[2] - c[2] + 0.02) * (q[1] - 0.86) / (top[1] - 0.86)
        path.append(q)
    path = np.array(path)
    parts.append(tube("band", seat, path, 0.052, shiny, white, nv=12, flat=0.42, up=(0, 0.3, -1)))
    pads.append(tube("pad", seat, (path * (0.945, 1, 1) - (0, 0.03, 0))[9:32], 0.05, soft, dark, nv=12, flat=0.5, up=(0, 0.3, -1)))
    for s in (-1, 1):
        axis = unit(n * (s, 0.6, 1))
        q = c * (s, 1, 1)
        x = unit(np.cross((0, 1, 0), axis))
        y = np.cross(axis, x)

        class Cup(Seat):
            def __init__(self, x=x, y=y, a=axis, q=q):
                self.m, self.pos = np.stack([x, a, -y], 1), q
        cup = Cup()
        pads.append(lathe("cushion", cup, [(0, 0.0), (0.12, 0.0), (0.165, 0.012), (0.182, 0.04), (0.172, 0.068), (0.14, 0.078)], 32, soft, dark))
        parts.append(lathe("shell", cup, [(0.15, 0.062), (0.163, 0.072), (0.163, 0.105), (0.15, 0.130), (0.118, 0.143)], 32, shiny, white))
        parts.append(lathe("ring", cup, [(0.118, 0.143), (0.110, 0.150), (0.094, 0.150), (0.088, 0.142)], 32, shiny, mint))
        parts.append(lathe("cap", cup, [(0.088, 0.142), (0.07, 0.150), (0.04, 0.155), (0, 0.157)], 32, shiny, srgb(0xE9E4D8)))
        yoke = [cup([(0, 0.10, 0)])[0] + d for d in np.linspace((0, 0, 0), path[-1 if s > 0 else 0] - cup([(0, 0.10, 0)])[0], 6)]
        parts.append(tube("yoke", seat, yoke, 0.03, shiny, mint, nv=8, flat=0.6, up=(0, 0, 1)))
    for o in pads:
        box_uv(o, FELT_SIZE)
    return [join("Hat_headphones_Shiny", parts), join("Hat_headphones_Soft", pads)]


def hat_santa(soft, shiny, straw):
    """先がくたっと横へ垂れるサンタ帽"""
    seat = Seat((0, 1.14, -0.20), back=10)
    n, seg = 26, 32
    K = np.linspace(0, 1, n)
    # 芯の線: 上へのびてから右うしろへ折れる
    axis = np.stack([0.02 + 0.40 * np.clip(K - 0.32, 0, 1) ** 1.35 * 1.7, 0.02 + 0.70 * K - 0.86 * np.clip(K - 0.42, 0, 1) ** 1.75, -0.10 * K - 0.10 * K * K], 1)
    t = unit(np.gradient(axis, axis=0))
    verts, uv = [], []
    for i in range(n):
        r = 0.292 * (1 - K[i]) ** 0.82 + 0.02
        s = unit(np.cross(t[i], (0, 0, 1.0)))
        w = np.cross(s, t[i])
        for j in range(seg):
            a = j / seg * 2 * math.pi
            rr = r * (1 + 0.05 * math.sin(a * 3 + K[i] * 9) * math.sin(K[i] * math.pi))  # 布のたるみ
            verts.append(axis[i] + s * math.cos(a) * rr + w * math.sin(a) * rr)
            uv.append((j / seg, K[i]))
    o = outward(new_object("cone", seat(verts), grid_faces(n, seg, close_v=True), soft, uv))
    o.data.shade_smooth()
    box_uv(o, FELT_SIZE)
    paint(o, srgb(0xC8141C))
    pos, d = sphere_points(axis[-1], 0.055, 110)
    P, D = [pos], [d]
    m = 74
    for row, (dy, up) in enumerate(((-0.045, -0.9), (-0.015, -0.2), (0.02, 0.25), (0.05, 0.9))):
        th = (np.arange(m) + row * 0.33) / m * 2 * math.pi
        P.append(np.stack([np.sin(th) * 0.295, np.full(m, 0.03 + dy), np.cos(th) * 0.295], 1))
        D.append(np.stack([np.sin(th), np.full(m, up), np.cos(th)], 1))
    trim = tube("trim", seat, [(math.sin(a) * 0.295, 0.03, math.cos(a) * 0.295) for a in np.linspace(0, 2 * math.pi, 36, endpoint=False)], 0.046, soft, (0.90, 0.89, 0.91), nv=8, up=(0, 1, 0), close=True)
    bob = ball("bob", seat, axis[-1], 0.055, soft, (0.75, 0.74, 0.76), 12, 8)
    return [join("Hat_santa_Soft", [o, trim, bob]), fluff("Hat_santa_Fluff", seat, np.concatenate(P), np.concatenate(D), 0.080, 0.046)]


def hat_crown(soft, shiny, straw):
    """金のおうかん。中に赤いビロード"""
    seat = Seat((0, 1.15, -0.18), back=10)
    gold = srgb(0xF2B53A)
    parts, inner = [], []
    n, pts = 72, 6
    def rim(a):  # とんがりの高さ
        k = abs(((a / (2 * math.pi) * pts) % 1) * 2 - 1)
        return 0.185 + 0.20 * k ** 1.35
    verts, uv = [], []
    prof = np.linspace(0, 1, 6)
    for i in range(n):
        a = i / n * 2 * math.pi
        top = rim(a)
        for side in (0, 1):
            for v in (prof if side == 0 else prof[::-1]):
                y = v * top
                r = 0.262 + 0.075 * (y / 0.38) ** 1.4 - side * 0.016
                verts.append((r * math.sin(a), y, r * math.cos(a)))
                uv.append((i / n, v))
    o = new_object("band", seat(verts), grid_faces(n, 12, close_u=True, close_v=True), shiny, uv)
    outward(o)
    activate(o)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
    apply_modifiers(o)
    parts.append(paint(o, gold))
    for y, r, w in ((0.018, 0.268, 0.019), (0.135, 0.281, 0.012)):
        parts.append(tube("hoop", seat, [(math.sin(a) * r, y, math.cos(a) * r) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], w, shiny, srgb(0xFFCB55), nv=8, up=(0, 1, 0), close=True))
    gems = [0xE0203A, 0x1E7BE0, 0x17A86B]
    for i in range(pts):
        a = (i + 0.0) / pts * 2 * math.pi
        r = 0.262 + 0.075 * (0.385 / 0.38) ** 1.4 - 0.008
        parts.append(ball("tip", seat, (r * math.sin(a), 0.402, r * math.cos(a)), 0.032, shiny, srgb(0xFFDD80), 12, 8))
        parts.append(ball("gem", seat, (0.277 * math.sin(a), 0.077, 0.277 * math.cos(a)), 0.036, shiny, srgb(gems[i % 3]), 12, 8))
        a += math.pi / pts
        parts.append(ball("bead", seat, (0.275 * math.sin(a), 0.077, 0.275 * math.cos(a)), 0.017, shiny, srgb(0xFFF3D0), 10, 6))
    velvet = lathe("velvet", seat, [(0.255, 0.05), (0.25, 0.16), (0.215, 0.235), (0.14, 0.275), (0.0, 0.29)], 28, soft, srgb(0xA3122B))
    box_uv(velvet, FELT_SIZE)
    return [join("Hat_crown_Shiny", parts), join("Hat_crown_Soft", [velvet])]


# ---------------------------------------------------------------------------
# 書き出し
# ---------------------------------------------------------------------------

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tuft = tuft_atlas()
    felt_rgb, felt_n = felt_maps()
    straw_rgb, straw_n = straw_maps()
    yarn = material("Yarn", 1.0, make_image("tuft", tuft))
    felt = material("Felt", 1.0, make_image("felt", felt_rgb), make_image("felt_n", felt_n))
    straw = material("Straw", 0.8, make_image("straw", straw_rgb), make_image("straw_n", straw_n))
    plain = material("Plain", 0.3)

    core = body_mesh(CORE, 4)
    core.name = core.data.name = "Body"
    core.data.materials.append(plain)
    core.data.shade_smooth()
    fine = body_mesh(CORE, 5)

    tuft_geo("Tuft", 3, yarn)
    tuft_geo("TuftLow", 2, yarn)
    limbs = make_limbs(felt)
    eyes = make_eyes(plain)
    mouth = make_mouth(felt)
    hats = {hid: globals()["hat_" + hid](felt, plain, straw) for hid in HAT_IDS}
    solid = {k: [o for o in v if len(o.data.polygons)] for k, v in hats.items()}
    bpy.context.view_layer.update()
    roots = make_roots(fine, limbs, mouth, eyes, solid)
    bpy.data.objects.remove(fine, do_unlink=True)

    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            print(f"[mikuchan] {o.name:24s} tris={tris(o):6d} verts={len(o.data.vertices)}")
    print("[mikuchan] roots", len(roots.data.vertices))

    bpy.ops.export_scene.gltf(
        filepath=OUT, export_format="GLB", export_yup=True, export_apply=False,
        export_attributes=True, use_mesh_vertices=True, export_morph=True, export_morph_normal=True,
        export_skins=True, export_animations=False, export_vertex_color="ACTIVE", export_all_vertex_colors=False,
        export_image_format="WEBP", export_image_quality=88,
    )
    print(f"[mikuchan] {OUT} {os.path.getsize(OUT) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
