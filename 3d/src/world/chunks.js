// 30m ぶんの景色 (チャンク) を組み立てる。
// 小物をまとめて 1 つの形にするので、どれだけ並べても描画命令は「小物・看板・葉・地面・絵・明かり」の 6 回で済む。
import * as THREE from 'three';
import { props, decalCells } from './assets.js';
import { materials } from './materials.js';

export const LENGTH = 30;

export function random(seed) {
  let s = (seed * 2654435761) >>> 0 || 1;
  const next = () => {
    s ^= s << 13; s >>>= 0;
    s ^= s >>> 17;
    s ^= s << 5; s >>>= 0;
    return s / 4294967296;
  };
  next(); next();
  return {
    next,
    range: (a, b) => a + (b - a) * next(),
    pick: (list) => list[Math.floor(next() * list.length)],
    chance: (p) => next() < p,
  };
}

const enc = (v) => Math.min(255, Math.max(0, Math.round(Math.sqrt(Math.max(0, v)) * 255)));

/**
 * チャンクの設計図。p は道のり方向 (0 が手前、30 が奥)、x は右が +。
 * detail: true の小物は、遠くのチャンクでは描かない。
 */
export class Builder {
  constructor(world, seed) {
    this.world = world;
    this.rng = random(seed);
    this.items = [];
    this.decals = [];
    this.lights = [];
    this.glows = [];
    this.height = () => 0;
    this.mix = () => [0, 0, 0, 1];
    this.xs = null;
    this.skirt = false; // 世界の境目のチャンク: 手前の切り口を下までふさぐ
  }

  /** rot は度。0 でカメラ向き、90 で右向き、-90 で左向き */
  put(name, x, p, { y = null, rot = 0, scale = 1, sy = 1, tint = null, detail = false, shadow = true, glow = 1 } = {}) {
    const prop = props.get(name);
    if (!prop) throw new Error(`小物がない: ${name}`);
    const py = y === null ? this.height(x, p) : y;
    const m = new THREE.Matrix4().compose(
      new THREE.Vector3(x, py, -p),
      new THREE.Quaternion().setFromEuler(new THREE.Euler(0, (rot * Math.PI) / 180, 0)),
      new THREE.Vector3(scale, scale * sy, scale),
    );
    this.items.push({ prop, m, tint, detail });
    for (const [lx, ly, lz, r, g, b, reach] of prop.lights) {
      const v = new THREE.Vector3(lx, ly, lz).applyMatrix4(m);
      this.lights.push({ x: v.x, y: v.y, z: v.z, r, g, b, reach: reach * scale });
    }
    for (const [lx, ly, lz, r, g, b, size] of prop.glows) {
      const v = new THREE.Vector3(lx, ly, lz).applyMatrix4(m);
      this.glows.push({ x: v.x, y: v.y, z: v.z, r: r * glow, g: g * glow, b: b * glow, size: size * scale });
    }
    if (shadow && prop.solid) {
      // 足もとの陰。影の届かない遠くでも、地面に立って見える
      const { min, max } = prop.solid;
      const w = (max[0] - min[0]) * scale;
      const d = (max[2] - min[2]) * scale;
      if (min[1] < 0.4 && w < 16) {
        const c = new THREE.Vector3((min[0] + max[0]) / 2, 0, (min[2] + max[2]) / 2).applyMatrix4(m);
        this.decal(w > 1 || d > 1 ? 'block' : 'shadow', c.x, -c.z, w * 1.45 + 0.1, d * 1.45 + 0.1, { rot, alpha: 0.62, under: true });
      }
    }
    return this;
  }

  /** 地面の絵。w は横、l は道のり方向 */
  decal(cell, x, p, w, l, { rot = 0, alpha = 1, color = [1, 1, 1], under = false, cut = 1 } = {}) {
    this.decals.push({ cell, x, p, w, l, rot: (rot * Math.PI) / 180, alpha, color, under, cut });
    return this;
  }

  light(x, y, p, color, reach) {
    this.lights.push({ x, y, z: -p, r: color[0], g: color[1], b: color[2], reach });
    return this;
  }

  build() {
    return {
      world: this.world,
      ...splitSigns(this.mergeItems('solid')),
      leaf: this.mergeItems('leaf'),
      ground: this.buildGround(),
      decal: this.buildDecals(),
      glow: this.buildGlows(),
    };
  }

  /** 前後のチャンクの明かりも、少しだけ越えて届く */
  lit(px, py, pz, nx, ny, nz, out, o, wrap = 0.35) {
    let r = 0, g = 0, b = 0;
    for (const L of this.lights) {
      const dx = L.x - px, dy = L.y - py;
      let dz = L.z - pz;
      if (dz > LENGTH / 2) dz -= LENGTH;
      else if (dz < -LENGTH / 2) dz += LENGTH;
      const d2 = dx * dx + dy * dy + dz * dz;
      const R2 = L.reach * L.reach * 4;
      if (d2 > R2) continue;
      const d = Math.sqrt(d2) + 1e-4;
      const face = Math.max(0, ((nx * dx + ny * dy + nz * dz) / d + wrap) / (1 + wrap));
      const win = 1 - d2 / R2;
      const k = (face * win * win) / (1 + (d2 / (L.reach * L.reach)) * 3);
      r += L.r * k;
      g += L.g * k;
      b += L.b * k;
    }
    out[o] = enc(r / 2);
    out[o + 1] = enc(g / 2);
    out[o + 2] = enc(b / 2);
    out[o + 3] = 255;
  }

  mergeItems(kind) {
    const list = this.items.filter((i) => i.prop[kind]);
    if (!list.length) return null;
    // 索引は「遠くでも描く物」を先に、「近くだけの細かい物」を後に並べる
    let nv = 0, ni = 0;
    const cut = [0, 0]; // [いちばん遠くでも描く, 中ほどまで描く] 索引の数
    for (const { prop, detail } of list) {
      nv += prop[kind].count;
      ni += prop[kind].index.length;
      if (!detail) prop[kind].big.forEach((n, k) => { cut[k] += n; });
    }
    const pos = new Float32Array(nv * 3);
    const nrm = new Int8Array(nv * 4);
    const uv = kind === 'solid' ? new Int16Array(nv * 2) : new Uint16Array(nv * 2);
    const tint = new Uint8Array(nv * 4);
    const surf = kind === 'solid' ? new Uint8Array(nv * 4) : null;
    // 4 つ目に風でのゆれを入れる (255 = 動かない)
    const light = this.lights.length || list.some((i) => i.prop[kind].sway) ? new Uint8Array(nv * 4) : null;
    const index = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni);
    let v = 0;
    const at = [0, cut[0], cut[1]]; // 大きい部品・中くらい・細かい部品の、書きこみ位置
    const N = new THREE.Matrix3();
    for (const { prop, m, tint: t, detail } of list) {
      const g = prop[kind];
      const e = m.elements;
      N.getNormalMatrix(m);
      const n = N.elements;
      for (let k = 0; k < g.count; k++) {
        const x = g.pos[k * 3], y = g.pos[k * 3 + 1], z = g.pos[k * 3 + 2];
        const o = v + k;
        const X = e[0] * x + e[4] * y + e[8] * z + e[12];
        const Y = e[1] * x + e[5] * y + e[9] * z + e[13];
        const Z = e[2] * x + e[6] * y + e[10] * z + e[14];
        pos[o * 3] = X; pos[o * 3 + 1] = Y; pos[o * 3 + 2] = Z;
        const a = g.nrm[k * 4], b = g.nrm[k * 4 + 1], c = g.nrm[k * 4 + 2];
        let nx = n[0] * a + n[3] * b + n[6] * c;
        let ny = n[1] * a + n[4] * b + n[7] * c;
        let nz = n[2] * a + n[5] * b + n[8] * c;
        const len = Math.hypot(nx, ny, nz) || 1;
        nx /= len; ny /= len; nz /= len;
        nrm[o * 4] = nx * 127; nrm[o * 4 + 1] = ny * 127; nrm[o * 4 + 2] = nz * 127;
        if (light) this.lit(X, Y, Z, nx, ny, nz, light, o * 4, kind === 'leaf' ? 1 : 0.35);
        if (g.sway) light[o * 4 + 3] = 255 - g.sway[k];
      }
      if (kind === 'solid') uv.set(g.uv, v * 2);
      else for (let k = 0; k < g.uv.length; k++) uv[v * 2 + k] = Math.min(65535, g.uv[k] * 4);
      tint.set(g.col, v * 4);
      if (t) {
        const s = t.map((c) => Math.sqrt(c));
        for (let k = 0; k < g.count; k++) for (let c = 0; c < 3; c++) tint[(v + k) * 4 + c] = Math.min(255, tint[(v + k) * 4 + c] * s[c]);
      }
      if (surf) surf.set(g.surf, v * 4);
      const [a, b] = detail ? [0, 0] : g.big;
      for (let k = 0; k < g.index.length; k++) index[at[k < a ? 0 : k < b ? 1 : 2]++] = g.index[k] + v;
      v += g.count;
    }
    return levels(attributes(kind, { pos, nrm, uv, tint, surf, light, index }), cut);
  }

  buildGround() {
    const xs = this.xs;
    const step = 1.25;
    const nz = LENGTH / step;
    const nx = xs.length;
    const rows = nz + 1 + (this.skirt ? 1 : 0);
    const count = nx * rows;
    const pos = new Float32Array(count * 3);
    const nrm = new Int8Array(count * 4);
    const mix = new Uint8Array(count * 4);
    const light = this.lights.length ? new Uint8Array(count * 4) : null;
    const n = new THREE.Vector3();
    for (let j = 0; j < rows; j++) {
      for (let i = 0; i < nx; i++) {
        const o = j * nx + i;
        const x = xs[i];
        const p = j > nz ? 0 : j * step;
        const y = this.height(x, p) - (j > nz ? 14 : 0);
        pos[o * 3] = x; pos[o * 3 + 1] = y; pos[o * 3 + 2] = -p;
        const e = 0.25;
        n.set(this.height(x - e, p) - this.height(x + e, p), 2 * e, this.height(x, p + e) - this.height(x, p - e)).normalize();
        nrm[o * 4] = n.x * 127; nrm[o * 4 + 1] = n.y * 127; nrm[o * 4 + 2] = n.z * 127;
        const w = this.mix(x, p, y);
        for (let c = 0; c < 4; c++) mix[o * 4 + c] = Math.min(255, Math.max(0, w[c] * 255));
        if (light) this.lit(pos[o * 3], y, -p, n.x, n.y, n.z, light, o * 4);
      }
    }
    const index = new Uint16Array((nx - 1) * (rows - 1) * 6);
    let k = 0;
    for (let j = 0; j < nz; j++) {
      for (let i = 0; i < nx - 1; i++) {
        const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1;
        index.set([a, b, d, a, d, c], k);
        k += 6;
      }
    }
    if (this.skirt) {
      for (let i = 0; i < nx - 1; i++, k += 6) {
        const a = (nz + 1) * nx + i, b = a + 1, c = i, d = i + 1;
        index.set([a, b, d, a, d, c], k);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('normal', new THREE.BufferAttribute(nrm, 4, true));
    g.setAttribute('aMix', new THREE.BufferAttribute(mix, 4, true));
    if (light) g.setAttribute('aLight', new THREE.BufferAttribute(light, 4, true));
    g.setIndex(new THREE.BufferAttribute(index, 1));
    g.computeBoundingSphere();
    return g;
  }

  buildDecals() {
    const list = [...this.decals].sort((a, b) => b.under - a.under);
    // 起伏に沿わせるため、大きい絵は細かく分ける
    const quads = [];
    for (const d of list) {
      const nx = Math.max(1, Math.round(d.w / 2.5));
      const nl = Math.max(1, Math.round(d.l / 2.5));
      quads.push({ d, nx, nl });
    }
    const count = quads.reduce((s, q) => s + (q.nx + 1) * (q.nl + 1), 0);
    const tris = quads.reduce((s, q) => s + q.nx * q.nl * 6, 0);
    if (!count) return null;
    const pos = new Float32Array(count * 3);
    const nrm = new Int8Array(count * 4);
    const uv = new Uint16Array(count * 2);
    const tint = new Uint8Array(count * 4);
    const light = this.lights.length ? new Uint8Array(count * 4) : null;
    const index = new Uint16Array(tris);
    let v = 0, k = 0;
    const S = decalCells.size;
    for (const { d, nx, nl } of quads) {
      const [cx, cy, cw, ch] = decalCells.cells[d.cell];
      const base = v;
      for (let j = 0; j <= nl; j++) {
        for (let i = 0; i <= nx; i++) {
          const a = i / nx, b = j / nl;
          const lx = (a - 0.5) * d.w, lp = (b - 0.5) * d.l;
          const x = d.x + lx * Math.cos(d.rot) + lp * Math.sin(d.rot);
          const p = d.p - lx * Math.sin(d.rot) + lp * Math.cos(d.rot);
          const y = this.height(x, p) + (d.under ? 0.012 : 0.02);
          pos.set([x, y, -p], v * 3);
          nrm.set([0, 127, 0, 0], v * 4);
          const u0 = (cx + 1 + a * (cw - 2)) / S;
          const v0 = 1 - (cy + 1 + (1 - b * d.cut) * (ch - 2)) / S;
          uv.set([u0 * 65535, v0 * 65535], v * 2);
          tint.set([enc(d.color[0]), enc(d.color[1]), enc(d.color[2]), d.alpha * 255], v * 4);
          if (light) this.lit(x, y, -p, 0, 1, 0, light, v * 4);
          v += 1;
        }
      }
      for (let j = 0; j < nl; j++) {
        for (let i = 0; i < nx; i++) {
          const a = base + j * (nx + 1) + i, b = a + 1, c = a + nx + 1, e = c + 1;
          index.set([a, b, e, a, e, c], k);
          k += 6;
        }
      }
    }
    return attributes('decal', { pos, nrm, uv, tint, light, index });
  }

  buildGlows() {
    const n = this.glows.length;
    if (!n) return null;
    const pos = new Float32Array(n * 12);
    const corner = new Float32Array(n * 12);
    const tint = new Uint8Array(n * 16);
    const index = new Uint16Array(n * 6);
    this.glows.forEach((g, i) => {
      [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(([a, b], k) => {
        pos.set([g.x, g.y, g.z], (i * 4 + k) * 3);
        corner.set([a, b, g.size], (i * 4 + k) * 3);
        tint.set([enc(g.r), enc(g.g), enc(g.b), 255], (i * 4 + k) * 4);
      });
      index.set([0, 1, 2, 0, 2, 3].map((q) => q + i * 4), i * 6);
    });
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('aCorner', new THREE.BufferAttribute(corner, 3));
    geo.setAttribute('aTint', new THREE.BufferAttribute(tint, 4, true));
    geo.setIndex(new THREE.BufferAttribute(index, 1));
    geo.computeBoundingSphere();
    return geo;
  }
}

function attributes(kind, a) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(a.pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(a.nrm, 4, true));
  if (kind === 'solid') {
    g.setAttribute('aUv', new THREE.BufferAttribute(a.uv, 2));
    g.setAttribute('aSurf', new THREE.BufferAttribute(a.surf, 4));
  } else {
    g.setAttribute('uv', new THREE.BufferAttribute(a.uv, 2, true));
  }
  g.setAttribute('aTint', new THREE.BufferAttribute(a.tint, 4, true));
  if (a.light) g.setAttribute('aLight', new THREE.BufferAttribute(a.light, 4, true));
  g.setIndex(new THREE.BufferAttribute(a.index, 1));
  g.computeBoundingSphere();
  return g;
}

/** 同じ頂点を共有したまま、[いちばん遠く用, 中ほど用, 近く用] の形を作る。遠いほど細かい部品を省く */
function levels(full, cut) {
  full.userData.cast = cut[0]; // 影の絵に描く索引の数
  return [...cut.map((n) => {
    if (n === full.index.count) return full;
    const g = new THREE.BufferGeometry();
    for (const [k, v] of Object.entries(full.attributes)) g.setAttribute(k, v);
    g.setIndex(full.index);
    g.setDrawRange(0, n);
    g.boundingSphere = full.boundingSphere;
    g.userData.cast = cut[0];
    return g;
  }), full];
}

const SIGN = 255; // aSurf の 1 つ目がこれなら、看板の絵の面 (materials.js)

/** 看板の面だけを、頂点は共有したまま別の形に分ける。{ solid, sign } のどちらも、無ければ null */
function splitSigns(shapes) {
  if (!shapes) return { solid: null, sign: null };
  const full = shapes[2];
  const { array } = full.index;
  const surf = full.attributes.aSurf.array;
  const ends = shapes.map((g, i) => (i === 2 ? array.length : g === full ? array.length : g.drawRange.count));
  const part = (want) => {
    const index = [];
    const cut = [];
    for (let k = 0, level = 0; level < 3; level++) {
      for (; k < ends[level]; k += 3) if ((surf[array[k] * 4] === SIGN) === want) index.push(array[k], array[k + 1], array[k + 2]);
      if (level < 2) cut.push(index.length);
    }
    if (!index.length) return null;
    const g = new THREE.BufferGeometry();
    for (const [name, v] of Object.entries(full.attributes)) g.setAttribute(name, v);
    g.setIndex(new THREE.BufferAttribute(new array.constructor(index), 1));
    g.boundingSphere = full.boundingSphere;
    return levels(g, cut);
  };
  return { solid: part(false), sign: part(true) };
}

/** その形に、看板の面があるか */
export const hasSign = (geometry) => geometry.attributes.aSurf.array.some((v, i) => i % 4 === 0 && v === SIGN);

/** 1 つの小物だけの形 (障害物・拾える物のまとめ描き用) */
export function singleGeometry(name) {
  const b = new Builder(null, 1);
  // [名前, x, 向き] の一覧なら、つなげて 1 つにする (何両かの電車)
  for (const [part, x, turn] of Array.isArray(name) ? name : [[name, 0, 0]]) {
    b.items.push({ prop: props.get(part), m: new THREE.Matrix4().makeRotationY(turn).setPosition(x, 0, 0), tint: null, detail: false });
  }
  return b.mergeItems('solid')[2];
}

// --- 道に並べる --------------------------------------------------------------

/** チャンク 1 つぶんの表示。形は設計図の物を借りるだけなので、使い回しても作り直さない */
export class Slot {
  constructor(scene) {
    const m = materials();
    this.root = new THREE.Group();
    this.root.matrixAutoUpdate = false;
    this.meshes = {
      ground: new THREE.Mesh(undefined, m.ground.beach),
      solid: new THREE.Mesh(undefined, m.solid),
      sign: new THREE.Mesh(undefined, m.sign),
      leaf: new THREE.Mesh(undefined, m.leaf),
      decal: new THREE.Mesh(undefined, m.decal),
      glow: new THREE.Mesh(undefined, m.glow),
    };
    this.meshes.leaf.customDepthMaterial = m.leafDepth;
    this.meshes.solid.customDepthMaterial = this.meshes.sign.customDepthMaterial = m.solidDepth;
    this.meshes.ground.renderOrder = 0.5; // 物の後に塗ると、隠れる地面を塗らずに済む
    this.meshes.decal.renderOrder = 1;
    this.meshes.glow.renderOrder = 4;
    for (const k of ['ground', 'solid', 'sign', 'leaf', 'decal']) this.meshes[k].receiveShadow = true;
    // 影の絵には、細かい部品を描かない
    let range = Infinity;
    for (const mesh of [this.meshes.solid, this.meshes.sign]) {
      mesh.onBeforeShadow = (r, o, c, sc, g) => { range = g.drawRange.count; g.setDrawRange(0, g.userData.cast); };
      mesh.onAfterShadow = (r, o, c, sc, g) => g.setDrawRange(0, range);
    }
    for (const mesh of Object.values(this.meshes)) {
      mesh.matrixAutoUpdate = false;
      this.root.add(mesh);
    }
    scene.add(this.root);
    this.index = null;
    this.plan = null;
  }

  show(index, plan) {
    this.index = index;
    this.plan = plan;
    const { ground, solid, sign, leaf, decal, glow } = this.meshes;
    ground.geometry = plan.ground;
    ground.material = materials().ground[plan.world];
    for (const [mesh, geo] of [[decal, plan.decal], [glow, plan.glow]]) {
      mesh.visible = !!geo;
      if (geo) mesh.geometry = geo;
    }
    solid.visible = !!plan.solid;
    sign.visible = !!plan.sign;
    leaf.visible = !!plan.leaf;
    this.level = null;
  }

  /** ends = [中ほど, いちばん遠く] の形に替える距離。back = カメラより後ろで、もう何も映らない位置 */
  place(dist, { ends, shadowTo, sceneryShadow }, back) {
    const z = dist - this.index * LENGTH;
    this.root.matrix.makeTranslation(0, 0, z);
    this.root.matrixWorldNeedsUpdate = true;
    this.root.visible = z - LENGTH < back;
    const level = z < -ends[1] ? 0 : z < -ends[0] ? 1 : 2;
    if (level !== this.level) {
      this.level = level;
      for (const k of ['solid', 'sign', 'leaf']) if (this.plan[k]) this.meshes[k].geometry = this.plan[k][level];
    }
    const cast = sceneryShadow && z > -shadowTo && z - LENGTH < 12;
    this.meshes.solid.castShadow = this.meshes.sign.castShadow = cast;
    this.meshes.leaf.castShadow = cast;
  }

  dispose() {
    this.root.removeFromParent();
  }
}
