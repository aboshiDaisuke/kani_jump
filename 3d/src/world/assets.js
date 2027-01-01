// 世界の素材を読みこむ。絵は tex/ の webp、形は ../models/*.glb (blender/build_assets.py が作る専用形式)
import * as THREE from 'three';
import { fetchGlb } from '../glb.js';
import layers from './tex/layers.json';
import foliageCells from './foliage_cells.json';
import signCells from './sign_cells.json';
import decalCells from './decal_cells.json';

export { layers, foliageCells, signCells, decalCells };

const TEX = import.meta.glob('./tex/*.webp', { query: '?url', import: 'default', eager: true });
const url = (name) => TEX[`./tex/${name}.webp`];
const MODELS = {
  gotanda: new URL('../models/gotanda.glb', import.meta.url).href,
  beach: new URL('../models/beach.glb', import.meta.url).href,
  town: new URL('../models/town.glb', import.meta.url).href,
  festival: new URL('../models/festival.glb', import.meta.url).href,
  snow: new URL('../models/snow.glb', import.meta.url).href,
  pals_kyoto: new URL('../models/pals_kyoto.glb', import.meta.url).href,
  pals_paris: new URL('../models/pals_paris.glb', import.meta.url).href,
  pals_newyork: new URL('../models/pals_newyork.glb', import.meta.url).href,
  pals_cyber: new URL('../models/pals_cyber.glb', import.meta.url).href,
  flock: new URL('../models/flock.glb', import.meta.url).href,
  critters: new URL('../models/critters.glb', import.meta.url).href,
  items: new URL('../models/items.glb', import.meta.url).href,
};
/** 近づいたときだけ読む世界 */
const GUEST_MODELS = {
  kyoto: new URL('../models/kyoto.glb', import.meta.url).href,
  paris: new URL('../models/paris.glb', import.meta.url).href,
  newyork: new URL('../models/newyork.glb', import.meta.url).href,
  cyber: new URL('../models/cyber.glb', import.meta.url).href,
};
const WORLD_IDS = ['beach', 'town', 'festival', 'snow']; // 空と地面の絵を持っている世界
/** 地面の絵を、ほかの世界から借りる世界 */
const BORROW = { gotanda: 'town', kyoto: 'festival', paris: 'town', newyork: 'town', cyber: 'town' };
export const paintedAs = (world) => BORROW[world] ?? world;
const skyOf = (world) => (world === 'gotanda' ? 'town' : world);

const images = {};
/** 小物の名前 → { solid, leaf, lights, glows } */
export const props = new Map();

async function loadImage(name) {
  const im = new Image();
  im.decoding = 'async';
  im.src = url(name);
  await im.decode();
  images[name] = im;
}

async function loadModels(href) {
  parseGlb(await fetchGlb(href));
}

export const loadModelsOf = (world) => loadModels(GUEST_MODELS[world]);

/** 処理係の中で空の絵を開き、色の計算に使えるようにする。返り値は GPU へそのまま送れる、上下を返した絵 */
export async function openSky(world) {
  const res = await fetch(url(`sky_${world}`));
  if (!res.ok) throw new Error(`空の絵を読めません: ${world} (${res.status})`);
  const blob = await res.blob();
  const [im, flipped] = await Promise.all([createImageBitmap(blob), createImageBitmap(blob, { imageOrientation: 'flipY' })]);
  images[`sky_${world}`] = im;
  return flipped;
}
const guestNames = new Map();
export function keepGuest(world, bitmap, parts) {
  guestNames.set(world, parts.map((p) => p.name));
  for (const part of parts) props.set(part.name, part);
  images[`sky_${world}`] = bitmap;
  const t = imageTexture(`sky_${world}`, { mip: false });
  t.flipY = false; // ImageBitmap は、送るときに上下を返せない
  textures().sky[world] = t;
}
/** 使わなくなった空の絵と、障害物・乗り物の元データを手放す */
export function dropGuest(world) {
  for (const name of guestNames.get(world) ?? []) props.delete(name);
  guestNames.delete(world);
  textures().sky[world]?.dispose();
  delete textures().sky[world];
  images[`sky_${world}`]?.close();
  delete images[`sky_${world}`];
}

let loading = null;
export function loadAssets(onProgress) {
  const names = [
    'layers_c', 'layers_n', 'signs', 'decals', 'foliage', 'water',
    ...WORLD_IDS.flatMap((w) => [`sky_${w}`, `ground_${w}_c`, `ground_${w}_n`]),
  ];
  if (!loading) {
    const jobs = [...names.map(loadImage), ...Object.values(MODELS).map(loadModels)];
    let done = 0;
    loading = { report: new Set(), all: null };
    loading.all = Promise.all(jobs.map((j) => j.then(() => {
      done += 1;
      loading.report.forEach((f) => f(done / jobs.length));
    })));
    loading.all.catch(() => { loading = null; }); // 通信が切れたら、次の呼び出しでやり直せるようにする
  }
  loading.report.add(onProgress);
  return loading.all;
}

// --- glb --------------------------------------------------------------------

const ARRAYS = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array };
const SIZES = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };

function parseGlb(buf) {
  const view = new DataView(buf);
  const jsonLen = view.getUint32(12, true);
  const json = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, jsonLen)));
  const bin = 20 + jsonLen + 8;
  // stride ぶんの幅で切り出す (位置と法線は 4 つ組で入っている)
  const read = (i) => {
    const a = json.accessors[i];
    const v = json.bufferViews[a.bufferView];
    const Type = ARRAYS[a.componentType];
    const n = v.byteStride ? v.byteStride / Type.BYTES_PER_ELEMENT : SIZES[a.type];
    return new Type(buf, bin + v.byteOffset, a.count * n);
  };
  for (const node of json.nodes) {
    const prop = { name: node.name, solid: null, leaf: null, lights: node.extras.lights, glows: node.extras.glows };
    for (const p of json.meshes[node.mesh].primitives) {
      const { step, uvStep, kind, big } = p.extras;
      const q = read(p.attributes.POSITION);
      const count = q.length / 4;
      const pos = new Float32Array(count * 3);
      let sway = null; // 風でのゆれ (kit.py の sway_code)
      const min = [Infinity, Infinity, Infinity];
      const max = [-Infinity, -Infinity, -Infinity];
      for (let i = 0; i < count; i++) {
        for (let k = 0; k < 3; k++) {
          const c = q[i * 4 + k] * step;
          pos[i * 3 + k] = c;
          if (c < min[k]) min[k] = c;
          if (c > max[k]) max[k] = c;
        }
        if (q[i * 4 + 3]) (sway ??= new Uint8Array(count))[i] = q[i * 4 + 3];
      }
      prop[kind] = {
        count, pos, min, max, uvStep, big, sway,
        nrm: read(p.attributes.NORMAL),
        uv: read(p.attributes.TEXCOORD_0),
        col: read(p.attributes.COLOR_0),
        surf: p.attributes._SURF === undefined ? null : read(p.attributes._SURF),
        index: read(p.indices),
      };
    }
    props.set(node.name, prop);
  }
}

// --- テクスチャ --------------------------------------------------------------

/** 格子や縦並びの絵を切り分けて、テクスチャ配列にする */
function arrayTexture(name, { cell, cols, count, size, srgb, anisotropy }) {
  const im = images[name];
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  const data = new Uint8Array(size * size * 4 * count);
  const row = size * 4;
  for (let i = 0; i < count; i++) {
    ctx.drawImage(im, (i % cols) * cell, Math.floor(i / cols) * cell, cell, cell, 0, 0, size, size);
    const px = ctx.getImageData(0, 0, size, size).data;
    for (let y = 0; y < size; y++) data.set(px.subarray((size - 1 - y) * row, (size - y) * row), i * size * row + y * row);
  }
  canvas.width = canvas.height = 0;
  const t = new THREE.DataArrayTexture(data, size, size, count);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = Math.min(anisotropy, sharpness);
  t.onUpdate = letGo;
  t.needsUpdate = true;
  return t;
}

function imageTexture(name, { srgb = true, wrap = THREE.ClampToEdgeWrapping, mip = true, anisotropy = 1 } = {}) {
  const t = new THREE.Texture(images[name]);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.wrapS = t.wrapT = wrap;
  t.minFilter = mip ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter;
  t.generateMipmaps = mip;
  t.anisotropy = Math.min(anisotropy, sharpness);
  t.needsUpdate = true;
  return t;
}

let sharpness = 8;
/** 斜めに見た絵のくっきりさの上限。弱いグラフィックでは下げる。textures() を初めて呼ぶ前に決める */
export const setSharpness = (n) => { sharpness = n; };

/** GPU へ送り終わったら、手もとの写しは捨てる (全部で約 100MB。スマホでは、これだけで落ちることがある) */
const letGo = (t) => {
  t.source.data.data = null;
  t.onUpdate = null;
};

const grid = { cell: layers.size, cols: layers.cols, count: layers.names.length, size: layers.size };
let shared = null;
/** GPU に置くテクスチャ一式。ページで 1 組だけ作って使い回す */
export function textures() {
  if (shared) return shared;
  shared = {
    layersC: arrayTexture('layers_c', { ...grid, srgb: true, anisotropy: 4 }),
    signs: imageTexture('signs', { anisotropy: 4 }),
    decals: imageTexture('decals', { anisotropy: 8 }),
    foliage: imageTexture('foliage'),
    water: imageTexture('water', { srgb: false, wrap: THREE.RepeatWrapping, anisotropy: 4 }),
    sky: {}, groundC: {},
  };
  for (const w of WORLD_IDS) {
    shared.sky[w] = imageTexture(`sky_${w}`, { mip: false });
    shared.groundC[w] = arrayTexture(`ground_${w}_c`, { cell: 1024, cols: 1, count: 3, size: 1024, srgb: true, anisotropy: 8 });
  }
  for (const [w, from] of Object.entries(BORROW)) shared.groundC[w] = shared.groundC[from];
  shared.sky.gotanda = shared.sky.town;
  return shared;
}

// 法線マップは高画質のときだけ使う。使わないと GPU に送られず、手もとに 18.5 MiB 残ってしまう
let layersN;
const groundN = {};
export function layerNormals() {
  return layersN ??= arrayTexture('layers_n', { ...grid, size: layers.size / 2, srgb: false, anisotropy: 2 });
}
export function groundNormals(id) {
  const w = paintedAs(id);
  return groundN[w] ??= arrayTexture(`ground_${w}_n`, { cell: 512, cols: 1, count: 3, size: 512, srgb: false, anisotropy: 4 });
}

/** 色を読むための小さな紙。処理係の中には document がない */
const sheet = (width, height) => (typeof document === 'undefined' ? new OffscreenCanvas(width, height) : Object.assign(document.createElement('canvas'), { width, height }));

/**
 * 空からの光を「上・横・下」の 3 色にまとめる (線形。lite.js が使う)。bounce = 地平線より下の、地面の色
 * 空の絵の引き方は materials.js の skyUV と同じ
 */
export function skyAmbient(world, bounce) {
  const W = 64;
  const H = 32;
  const c = sheet(W, H);
  const ctx = c.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(images[`sky_${skyOf(world)}`], 0, 0, W, H);
  const px = ctx.getImageData(0, 0, W, H).data;
  const out = { up: new THREE.Color(0, 0, 0), side: new THREE.Color(0, 0, 0), down: new THREE.Color(0, 0, 0) };
  const warp = (x, k) => (x * (1 + k)) / (1 + k * x);
  const one = new THREE.Color();
  const N = 1500;
  for (let i = 0; i < N; i++) { // 球の上に、まんべんなく散らした向き
    const y = 1 - (2 * (i + 0.5)) / N;
    if (y > 0) {
      const az = ((i * 0.381966) % 1) * 2 - 1;
      const u = 0.5 + 0.5 * Math.sign(az) * warp(Math.abs(az), 3);
      const v = warp(Math.asin(y) / (Math.PI / 2), 1.5);
      const at = (Math.min(H - 1, Math.floor((1 - v) * H)) * W + Math.min(W - 1, Math.floor(u * W))) * 4;
      one.setRGB(px[at] / 255, px[at + 1] / 255, px[at + 2] / 255, THREE.SRGBColorSpace);
    } else one.copy(bounce);
    for (const [to, w] of [[out.up, y], [out.side, Math.sqrt(1 - y * y) / Math.PI], [out.down, -y]]) {
      if (w <= 0) continue;
      const k = (4 * w) / N;
      to.r += one.r * k;
      to.g += one.g * k;
      to.b += one.b * k;
    }
  }
  return out;
}

/** 地平線のすぐ上の空の色 (線形)。霧の色に使うと、遠くの物が空にとける */
export function horizonColor(world) {
  const im = images[`sky_${skyOf(world)}`];
  const c = sheet(8, 1);
  const ctx = c.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(im, im.width * 0.3, im.height * 0.955, im.width * 0.4, im.height * 0.03, 0, 0, 8, 1);
  const px = ctx.getImageData(0, 0, 8, 1).data;
  const out = new THREE.Color(0, 0, 0);
  const one = new THREE.Color();
  for (let i = 0; i < 8; i++) out.add(one.setRGB(px[i * 4] / 255, px[i * 4 + 1] / 255, px[i * 4 + 2] / 255, THREE.SRGBColorSpace));
  return out.multiplyScalar(1 / 8);
}
