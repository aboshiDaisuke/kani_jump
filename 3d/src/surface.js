// ボスの表面の手ざわり。布・革・金属・和紙・雪・パンなどの細かい凹凸を、その場で 1 枚の絵にして、体の 3 方向から貼る。
// UV がいらないので、どの部品にも使える。
//
// 絵の中身: R・G = 凹凸のかたむき、B = 色の濃さ、A = ざらつき
import * as THREE from 'three';

const N = 256; // 絵の 1 辺
const TAU = Math.PI * 2;
const fract = (v) => v - Math.floor(v);
const hash = (x, y, k = 0) => fract(Math.sin(x * 127.1 + y * 311.7 + k * 74.7) * 43758.5453);
const wrap = (v, n) => ((v % n) + n) % n;
const smooth = (t) => t * t * (3 - 2 * t);
const clamp = (v) => Math.min(1, Math.max(0, v));

/** くり返しても つなぎ目の出ない まだら (0〜1)。n: 1 辺に入る山の数 */
function noise(u, v, nu, nv = nu, k = 0) {
  const x = u * nu, y = v * nv;
  const [i, j] = [Math.floor(x), Math.floor(y)];
  const [a, b] = [smooth(x - i), smooth(y - j)];
  const h = (p, q) => hash(wrap(p, nu), wrap(q, nv), k);
  return (h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b;
}
const cloud = (u, v, n, k = 0) => (noise(u, v, n, n, k) * 4 + noise(u, v, n * 2, n * 2, k + 1) * 2 + noise(u, v, n * 4, n * 4, k + 2)) / 7;
/** いちばん近い点と、2 番目に近い点までの距離。うろこ・しわ・ひび割れに使う */
function cells(u, v, n, k = 0) {
  const x = u * n, y = v * n;
  const [i, j] = [Math.floor(x), Math.floor(y)];
  let near = 9, next = 9, id = 0;
  for (let q = j - 1; q <= j + 1; q++) for (let p = i - 1; p <= i + 1; p++) {
    const [a, b] = [wrap(p, n), wrap(q, n)];
    const d = Math.hypot(p + 0.15 + 0.7 * hash(a, b, k) - x, q + 0.15 + 0.7 * hash(a, b, k + 1) - y);
    if (d < near) { next = near; near = d; id = hash(a, b, k + 2); } else if (d < next) next = d;
  }
  return { near, edge: next - near, id };
}

// 高さ h・色の濃さ t (1 = もとの色)・ざらつき r (0.5 = もとのまま) を返す。size: 絵 1 枚の大きさ (m、モデルの寸法)。depth: 凹凸の強さ
const KINDS = {
  // あや織りの厚い布
  twill: { size: 0.22, depth: 1.0, sheen: 0.35, at(u, v) {
    const rib = Math.abs(Math.sin((u + v) * TAU * 10)), yarn = 0.5 + 0.5 * Math.sin((u - v) * TAU * 20);
    const wear = cloud(u, v, 4);
    return { h: rib * 0.7 + yarn * 0.3 * rib, t: 0.74 + 0.26 * rib + 0.14 * (wear - 0.5), r: 0.85 };
  } },
  // 平織りの木綿。はっぴ・エプロン・手ぬぐい
  cotton: { size: 0.20, depth: 0.9, sheen: 0.3, at(u, v) {
    const n = 18, over = (Math.floor(u * n) + Math.floor(v * n)) % 2;
    const [a, b] = [Math.sin(fract(u * n) * Math.PI), Math.sin(fract(v * n) * Math.PI)];
    const h = over ? b * (0.55 + 0.45 * a) : a * (0.55 + 0.45 * b);
    return { h, t: 0.78 + 0.24 * h + 0.12 * (cloud(u, v, 5) - 0.5), r: 0.88 };
  } },
  // つやのある絹。うずのもようが、うっすら浮く
  silk: { size: 0.42, depth: 0.45, sheen: 0.5, at(u, v) {
    const [x, y] = [fract(u * 4 + (Math.floor(v * 4) % 2) * 0.5) - 0.5, fract(v * 4) - 0.5];
    const ring = Math.sin(Math.hypot(x, y) * 34) > 0.1 && Math.hypot(x, y) < 0.44 ? 1 : 0;
    const thread = 0.5 + 0.5 * Math.sin(v * TAU * 40);
    return { h: ring * 0.6 + thread * 0.25, t: 0.90 + 0.13 * ring + 0.03 * thread, r: ring ? 0.3 : 0.55 };
  } },
  // しわのある革
  leather: { size: 0.34, depth: 0.9, at(u, v) {
    const c = cells(u + 0.02 * noise(u, v, 8), v, 13), crease = smooth(clamp(c.edge * 3.2));
    return { h: crease * 0.8 + 0.2 * c.id, t: 0.72 + 0.28 * crease + 0.08 * (cloud(u, v, 4) - 0.5), r: 0.72 - 0.25 * crease };
  } },
  // つやのあるビニール。口から下へ、やわらかいしわが流れる。ひび割れには見せない
  vinyl: { size: 0.9, depth: 0.55, sheen: 0.35, at(u, v) {
    const pull = u + 0.05 * Math.sin(v * TAU) + 0.05 * (noise(u, v, 4) - 0.5);
    const fold = smooth(1 - Math.abs(2 * noise(pull, v, 11, 3, 2) - 1)), soft = cloud(u, v, 3, 4);
    return { h: 0.9 * fold + 0.4 * soft, t: 0.95 + 0.07 * fold, r: 0.12 + 0.10 * soft };
  } },
  // ねかせた短い毛なみ。ふわふわではなく、くしを通した感じ
  coat: { size: 0.40, depth: 0.7, sheen: 0.25, at(u, v) {
    const bend = u + 0.03 * Math.sin(v * TAU * 2) + 0.02 * (noise(u, v, 6) - 0.5);
    const lock = noise(bend, v, 34, 9, 3), hair = noise(bend, v, 110, 14, 5);
    return { h: lock * 0.35 + hair * 0.5, t: 0.86 + 0.10 * lock + 0.14 * hair, r: 0.75 };
  } },
  // 使いこんだ金属。すりきずと、小さなへこみ
  metal: { size: 0.60, depth: 0.45, at(u, v) {
    const brushed = noise(u, v, 4, 120), dent = smooth(clamp(cells(u, v, 5, 8).near * 1.5));
    const line = Math.abs(fract(u * 3 + v * 5 + 0.15 * noise(u, v, 5)) - 0.5) < 0.012 * (noise(u, v, 7, 7, 4) > 0.55) ? 1 : 0;
    const line2 = Math.abs(fract(u * 4 - v * 2 + 0.1 * noise(u, v, 4, 4, 9)) - 0.5) < 0.010 * (noise(u, v, 6, 6, 5) > 0.6) ? 1 : 0;
    return { h: dent * 0.6 + brushed * 0.12 - 0.35 * Math.max(line, line2), t: 0.90 + 0.06 * brushed + 0.16 * Math.max(line, line2), r: 0.38 + 0.3 * cloud(u, v, 5, 6) + 0.3 * Math.max(line, line2) };
  } },
  // ぬった金属。はげた所と、水あかのよごれ
  enamel: { size: 0.70, depth: 0.5, at(u, v) {
    const peel = noise(u, v, 40), dirt = cloud(u, v, 5, 2), chip = clamp((noise(u, v, 22, 22, 7) * 0.6 + cloud(u, v, 6, 9) * 0.6 - 0.93) * 14);
    return { h: 0.10 * peel - 0.4 * chip, t: 1.02 - 0.20 * clamp((dirt - 0.45) * 2) - 0.45 * chip, r: 0.38 + 0.35 * dirt + 0.3 * chip };
  } },
  // すいた和紙。長いせんいが見える
  paper: { size: 0.55, depth: 0.5, at(u, v) {
    let f = 0;
    for (let k = 0; k < 4; k++) { const a = [[3, 1], [1, 4], [-2, 3], [4, -1]][k]; const q = fract(u * a[0] * 2 + v * a[1] * 2 + 0.35 * noise(u, v, 3, 3, k)); if (Math.abs(q - 0.5) < 0.018 && noise(u, v, 5, 5, k + 20) > 0.5) f = 1; }
    const pulp = cloud(u, v, 14, 3);
    return { h: 0.5 * pulp + 0.5 * f, t: 0.84 + 0.22 * pulp + 0.10 * f, r: 0.75 };
  } },
  // にぎって固めた雪。つぶが きらめく
  snow: { size: 0.50, depth: 0.9, glint: 1, at(u, v) {
    const lump = cloud(u, v, 7), c = cells(u, v, 34, 4), grain = 1 - clamp(c.near);
    return { h: lump * 1.4 + grain * 0.35, t: 0.88 + 0.12 * lump + 0.05 * grain, r: c.id > 0.86 ? 0.02 + 0.83 * smooth(clamp(c.near * 2.4)) : 0.85 };
  } },
  // すけた氷。中に ひびが走る
  ice: { size: 0.50, depth: 0.5, at(u, v) {
    const c = cells(u, v, 5, 6), crack = 1 - clamp(c.edge * 16);
    return { h: 0.5 * c.id + 0.3 * cloud(u, v, 6), t: 0.88 + 0.12 * c.id + 0.45 * crack, r: 0.18 + 0.4 * crack };
  } },
  // ぬれた、つぶつぶの肌 (タコ)
  wet: { size: 0.36, depth: 0.8, at(u, v) {
    const c = cells(u, v, 15, 2), bump = smooth(clamp(1 - c.near * 1.35)), spot = cloud(u, v, 5, 5);
    return { h: bump * 0.8 + 0.4 * spot, t: 0.80 + 0.16 * bump + 0.24 * spot, r: 0.18 + 0.35 * (1 - bump) };
  } },
  // カニ・カブトムシの かたいからり。小さなあなと、つぶ
  shell: { size: 0.44, depth: 1.0, at(u, v) {
    const c = cells(u, v, 17, 1), wart = c.id > 0.55 ? smooth(clamp(1 - c.near * 2)) : 0, pit = c.id < 0.3 ? smooth(clamp(1 - c.near * 2.6)) : 0;
    const age = cloud(u, v, 4, 7);
    return { h: wart - 0.7 * pit + 0.5 * age, t: 0.80 + 0.28 * age + 0.12 * wart - 0.28 * pit, r: 0.30 + 0.3 * age + 0.25 * pit };
  } },
  // 焼けたパンの皮。ひび割れと、こげと、粉
  crust: { size: 0.40, depth: 0.9, at(u, v) {
    const c = cells(u + 0.04 * noise(u, v, 6), v, 9, 3), crack = 1 - smooth(clamp(c.edge * 5)), burn = cloud(u, v, 5, 1), flour = clamp((cloud(u, v, 12, 8) - 0.56) * 6);
    return { h: 0.5 * burn - 0.5 * crack + 0.15 * noise(u, v, 40), t: 0.78 + 0.34 * burn + 0.16 * crack + 0.28 * flour, r: 0.5 + 0.35 * flour };
  } },
  // 木目
  wood: { size: 0.50, depth: 0.7, at(u, v) {
    const ring = 0.5 + 0.5 * Math.sin((u * 9 + 0.55 * noise(u, v, 4, 2) + 0.25 * noise(u, v, 8, 3, 2)) * TAU), pore = noise(u, v, 90, 7, 4);
    return { h: 0.6 * ring + 0.4 * pore, t: 0.74 + 0.24 * ring + 0.14 * pore, r: 0.6 };
  } },
  // 石・しっくい。ざらっとして、はしがかける
  stone: { size: 0.50, depth: 1.0, at(u, v) {
    const a = cloud(u, v, 8, 2), hole = clamp((noise(u, v, 24, 24, 6) - 0.74) * 5);
    return { h: a + 0.3 * noise(u, v, 60) - 0.8 * hole, t: 0.80 + 0.30 * a - 0.25 * hole, r: 0.85 };
  } },
  // きめのある人の肌
  skin: { size: 0.30, depth: 0.45, at(u, v) {
    const c = cells(u, v, 24, 9);
    return { h: smooth(clamp(c.edge * 3)), t: 0.93 + 0.08 * cloud(u, v, 5, 3), r: 0.6 };
  } },
};
export const SURFACES = Object.keys(KINDS);

const drawn = {};
/** 手ざわりの絵。はじめて使うときに 1 回だけ描く (1 枚 数十ミリ秒) */
function picture(name) {
  if (drawn[name]) return drawn[name];
  const { at } = KINDS[name];
  const high = new Float32Array(N * N);
  const data = new Uint8Array(N * N * 4);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const { h, t, r } = at((i + 0.5) / N, (j + 0.5) / N);
    high[j * N + i] = h;
    data[(j * N + i) * 4 + 2] = clamp(t / 1.5) * 255;
    data[(j * N + i) * 4 + 3] = clamp(r) * 255;
  }
  const h = (i, j) => high[wrap(j, N) * N + wrap(i, N)];
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const k = (j * N + i) * 4;
    data[k] = clamp(0.5 + (h(i + 1, j) - h(i - 1, j)) * 0.9) * 255;
    data[k + 1] = clamp(0.5 + (h(i, j + 1) - h(i, j - 1)) * 0.9) * 255;
  }
  const tex = new THREE.DataTexture(data, N, N);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  return (drawn[name] = tex);
}

/**
 * 材質に手ざわりを足す。name: 上の表の名前。size・depth: 表の値への倍率。isLite: いちばん軽い画質なら true を返す (何もしない)
 */
export function addSurface(material, name, { size = 1, depth = 1 } = {}, isLite = () => false) {
  const kind = KINDS[name];
  const uniforms = {
    uFine: { value: picture(name) },
    uFineSet: { value: new THREE.Vector4(1 / (kind.size * size), kind.depth * depth, kind.sheen ?? 0, kind.glint ?? 0) },
  };
  const before = material.onBeforeCompile;
  material.onBeforeCompile = (s, r) => {
    before(s, r);
    if (isLite()) return;
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vFineAt, vFineN, vFineX, vFineY;')
      .replace('#include <begin_vertex>', /* glsl */ `#include <begin_vertex>
        vFineAt = position; vFineN = normal;
        mat3 fineTurn = normalMatrix;
        #ifdef USE_SKINNING
          fineTurn = normalMatrix * mat3( skinMatrix );
        #endif
        vFineX = fineTurn * vec3( 1.0, 0.0, 0.0 ); vFineY = fineTurn * vec3( 0.0, 1.0, 0.0 );`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', /* glsl */ `#include <common>
        varying vec3 vFineAt, vFineN, vFineX, vFineY; uniform sampler2D uFine; uniform vec4 uFineSet;`)
      .replace('#include <color_fragment>', /* glsl */ `#include <color_fragment>
        vec3 fineW = pow( abs( normalize( vFineN ) ), vec3( 5.0 ) ); fineW /= fineW.x + fineW.y + fineW.z;
        vec3 fineP = vFineAt * uFineSet.x;
        vec4 fineA = texture2D( uFine, fineP.zy ), fineB = texture2D( uFine, fineP.xz ), fineC = texture2D( uFine, fineP.xy );
        vec4 fine = fineA * fineW.x + fineB * fineW.y + fineC * fineW.z;
        float fineBroad = texture2D( uFine, ( vFineAt.xy + vFineAt.zz * vec2( 0.7, 0.4 ) ) * uFineSet.x * 0.17 ).b; // 大きなむら
        diffuseColor.rgb *= fine.b * 1.5 * mix( 1.0, fineBroad * 1.65, 0.35 );`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = clamp( roughnessFactor + ( fine.a - 0.5 ) * 0.7, 0.08, 1.0 );')
      .replace('#include <normal_fragment_maps>', /* glsl */ `#include <normal_fragment_maps>
        vec2 fa = fineA.xy - 0.5, fb = fineB.xy - 0.5, fc = fineC.xy - 0.5;
        vec3 fineG = vec3( 0.0, fa.y, fa.x ) * fineW.x + vec3( fb.x, 0.0, fb.y ) * fineW.y + vec3( fc.xy, 0.0 ) * fineW.z;
        vec3 fineX = normalize( vFineX ), fineY = normalize( vFineY );
        fineG = fineX * fineG.x + fineY * fineG.y + cross( fineX, fineY ) * fineG.z;
        fineG -= normal * dot( fineG, normal );
        normal = normalize( normal - fineG * uFineSet.y * 2.2 );`)
      .replace('#include <emissivemap_fragment>', /* glsl */ `#include <emissivemap_fragment>
        vec3 fineEye = normalize( vViewPosition );
        float fineRim = 1.0 - saturate( dot( normal, fineEye ) );
        totalEmissiveRadiance += diffuseColor.rgb * uFineSet.z * fineRim * fineRim * fineRim * 0.8; // 布のふちが、うっすら明るい
        totalEmissiveRadiance += vec3( 0.75, 0.9, 1.0 ) * uFineSet.w * smoothstep( 0.42, 0.16, fine.a ) * pow( saturate( sin( dot( fineP, vec3( 12.9, 17.2, 14.7 ) ) + dot( fineEye, vec3( 40.0 ) ) ) ), 6.0 ) * 0.7; // 雪のきらめき`);
  };
  return material;
}
