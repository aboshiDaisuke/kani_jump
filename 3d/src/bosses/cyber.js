// バグの おうさま (サイバー)。体の電気を、床の電源タップから取っている。ケーブルの下を すべりこむたびにコンセントが抜け、光る線が 1 本ずつ消える。8 つで電池ぎれ。
import * as THREE from 'three';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const bones = {
  Body: null, LitBody: 'Body', ShellL: 'Body', LitShellL: 'ShellL', ShellR: 'Body', LitShellR: 'ShellR',
  Head: 'Body', LitHead: 'Head', EyeL: 'Head', EyeR: 'Head', DotA: 'Head', DotB: 'Head', DotC: 'Head', FeelL: 'Head', FeelR: 'Head', Crown: 'Head', JawL: 'Head', JawR: 'Head',
};
const LIT = ['LitBody', 'LitShellL', 'LitShellR', 'LitHead'];
const SCALE = 3.4; // ゲームでの大きさ。足が すべらないように、進む速さを直すのに使う
const SIDES = [[-1, 'L'], [1, 'R']];
/** ばね。目あてに遅れて追いつき、行きすぎて もどる */
const spring = (stiff, damping) => ({ x: 0, v: 0, step(goal, dt) { this.v += ((goal - this.x) * stiff - this.v * damping) * dt; this.x += this.v * dt; return this.x; }, kick(v) { this.v += v; } });
const smooth = (x, a, b) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };

// ---- 光る材質 ----

/** 文字化け: 体が横に うすく切れて、ずれる */
const SLIP = /* glsl */ `
  float slipBand = floor( ( modelMatrix * vec4( transformed, 1.0 ) ).y * 5.0 );
  float slipRand = fract( sin( slipBand * 12.99 + floor( uTime * 16.0 ) * 78.23 ) * 43758.5 );
  transformed.x += uGlitch * ( slipRand > 0.62 ? ( slipRand - 0.81 ) * 0.9 : 0.0 );
  #include <project_vertex>`;

/** 頂点の色で光る。line: 体の線 (uv.x が線の番号、uv.y が線の中の位置) */
function glowing(base, uniforms, line = false) {
  const m = base.clone();
  m.onBeforeCompile = (s) => {
    base.onBeforeCompile(s);
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vWire; uniform float uTime, uGlitch;')
      .replace('#include <project_vertex>', SLIP)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWire = uv;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uTime, uPower, uCut; uniform vec3 uTint; varying vec2 vWire;')
      .replace('#include <emissivemap_fragment>', line ? /* glsl */ `
        float wire = floor( vWire.x * 8.0 );
        float alive = step( uCut, wire + 0.001 );
        float dying = step( uCut - 1.0, wire ) * ( 1.0 - alive ) * step( 0.55, fract( sin( floor( uTime * 14.0 ) * 12.9 ) * 43758.5 ) ) * 0.35; // 消えたばかりの線は、ちらつく
        float pulse = 0.62 + 0.75 * pow( 0.5 + 0.5 * sin( vWire.y * 5.0 - uTime * 6.0 + wire ), 6.0 );
        float on = ( vWire.x > 0.99 ? 1.0 : max( alive, dying ) ) * uPower;
        totalEmissiveRadiance += vColor.rgb * uTint * on * pulse;
        diffuseColor.rgb *= mix( 0.16, 0.35, on );` : /* glsl */ `
        totalEmissiveRadiance += vColor.rgb * uTint * uPower * ( 0.92 + 0.10 * sin( uTime * 7.0 + vWire.x * 3.0 ) );
        diffuseColor.rgb *= 0.35;`);
  };
  m.customProgramCacheKey = () => `${base.customProgramCacheKey()}-cyber-${line ? 'line' : 'glow'}`;
  return m;
}

/**
 * 夜の青い町に まぎれないように、自分の色で少しだけ明るくする。rim: ふちの光、own: 自分の明るさ
 * warm: 自分の明るさに足す赤み (青い夜でも むらさきに見せる)。sheen: カブトムシの からのように、見る向きで 青みどりへ うつる強さ
 */
function lifted(base, uniforms, { rim = 0, own = 0.3, sheen = 0, warm = 1 } = {}) {
  const m = base.clone();
  m.onBeforeCompile = (s) => {
    base.onBeforeCompile(s);
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float uTime, uGlitch;')
      .replace('#include <project_vertex>', SLIP);
    s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', /* glsl */ `#include <emissivemap_fragment>
      float brim = 1.0 - saturate( dot( normal, normalize( vViewPosition ) ) );
      float deep = max( diffuseColor.r, max( diffuseColor.g, diffuseColor.b ) ); // みぞや くぼみは 暗いまま
      vec3 shift = mix( vec3( 0.03, 0.42, 0.62 ), vec3( 0.05, 0.75, 0.50 ), smoothstep( 0.45, 0.9, brim ) ) * deep * 1.5;
      diffuseColor.rgb = mix( diffuseColor.rgb, shift, ${sheen.toFixed(2)} * smoothstep( 0.18, 0.85, brim ) );
      totalEmissiveRadiance += diffuseColor.rgb * vec3( ${warm.toFixed(2)}, 1.0, 1.0 ) * ${own.toFixed(2)} + vec3( 0.25, 0.85, 1.0 ) * ${rim.toFixed(2)} * pow( brim, 5.0 );`);
  };
  m.customProgramCacheKey = () => `${base.customProgramCacheKey()}-cyber-lift${rim}-${own}-${sheen}-${warm}`;
  return m;
}
/** 部品ごとの つや */
const WEAR = {
  Carapace: [{ rim: 0.75, own: 0.50, sheen: 0.55, warm: 2.6 }, { roughness: 0.24, metalness: 0.28, envMapIntensity: 1.5 }],
  Leather: [{ rim: 0.45, own: 0.30 }, { roughness: 0.42 }],
  Gold: [{ own: 0.34 }, {}],
  Steel: [{ own: 0.30 }, {}],
  Case: [{ own: 0.42 }, { roughness: 0.55 }],
  Shiny: [{ own: 0.40 }, { roughness: 0.14 }],
};
const KINDS = Object.keys(WEAR);
const dress = (kind, base, uniforms) => Object.assign(lifted(base, uniforms, WEAR[kind][0]), WEAR[kind][1]);

/** すきとおる光の板。色の明るさが、こさになる */
function hologram(uniforms) {
  const m = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, side: THREE.DoubleSide });
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vSpot;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvSpot = position;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uTime, uPower; varying vec3 vSpot;')
      .replace('#include <color_fragment>', /* glsl */ `
        float level = max( vColor.r, max( vColor.g, vColor.b ) );
        diffuseColor.rgb = vColor.rgb / max( level, 0.01 );
        diffuseColor.a = clamp( level * 1.15, 0.0, 1.0 ) * uPower * ( 0.82 + 0.18 * sin( vSpot.y * 70.0 - uTime * 9.0 ) );`);
  };
  m.customProgramCacheKey = () => 'cyber-holo';
  return m;
}
const dials = () => ({ uTime: { value: 0 }, uPower: { value: 1 }, uCut: { value: 0 }, uGlitch: { value: 0 }, uTint: { value: new THREE.Color(1, 1, 1) } });

/** 道に出す物の光。何個出ても同じ材質を使い回すので、ゲームが終わるまで持っておく */
let street = null;
const streetGlow = (material) => (street ??= (() => {
  const u = dials();
  return { u, glow: glowing(material('Shiny'), u), holo: hologram(u), solid: Object.fromEntries(KINDS.map((k) => [k, dress(k, material(k), u)])) };
})());

// ---- 複眼 ----

const EYE = { r: [0.330, 0.238, 0.245], up: 24 * Math.PI / 180, back: 36 * Math.PI / 180 }; // blender の EYE と同じ
/** 六角のつぶを ならべた、横長の玉。正二十面体を分けて、点ごとに 1 つぶ作る。つぶの まわりに すきまを あける */
function facets(side) {
  const ico = new THREE.IcosahedronGeometry(1, 4).attributes.position;
  const cells = new Map(); // つぶの まん中 → まわりの三角の まん中
  const key = (v) => v.toArray().map((x) => Math.round(x * 1000)).join();
  for (let i = 0; i < ico.count; i += 3) {
    const tri = [0, 1, 2].map((k) => new THREE.Vector3().fromBufferAttribute(ico, i + k));
    const mid = tri[0].clone().add(tri[1]).add(tri[2]).normalize();
    for (const v of tri) {
      if (!cells.has(key(v))) cells.set(key(v), { at: v, ring: [] });
      cells.get(key(v)).ring.push(mid);
    }
  }
  const { r, up, back } = EYE;
  const turn = new THREE.Matrix4().makeRotationY(back).multiply(new THREE.Matrix4().makeRotationZ(up));
  const place = (v) => { const q = v.clone().multiply(size).applyMatrix4(turn); q.x *= side; return q; };
  const lean = (n) => { const q = n.clone().divide(size).normalize().applyMatrix4(turn); q.x *= side; return q; };
  const size = new THREE.Vector3(...r);
  const out = { position: [], normal: [], aCell: [], aMid: [], aIn: [] };
  const index = [];
  let id = 0;
  for (const { at, ring } of cells.values()) {
    if (at.z < -0.12) continue; // うしろは おわんの中
    id++;
    const x = new THREE.Vector3(1, 0, 0).addScaledVector(at, -at.x).normalize(), y = new THREE.Vector3().crossVectors(at, x);
    const angle = (v) => Math.atan2(v.dot(y), v.dot(x));
    ring.sort((p, q) => angle(p) - angle(q));
    const mid = place(at), start = out.position.length / 3;
    const flat = [mid.x * side / 0.265, mid.y / 0.235, (Math.sin(id * 91.7) * 43758.5) % 1]; // 正面から見た場所と、つぶごとの でたらめ
    const wide = place(ring[0]).distanceTo(mid);
    const add = (dir, high, tilt, edge) => {
      const p = place(dir.clone().multiplyScalar(high));
      out.position.push(...p);
      out.normal.push(...lean(at.clone().addScaledVector(dir.clone().sub(at), tilt)));
      out.aCell.push(flat[0], flat[1], Math.abs(flat[2]));
      out.aMid.push(...mid);
      out.aIn.push((p.x - mid.x) / wide, (p.y - mid.y) / wide, edge);
    };
    const n = ring.length;
    add(at, 1.045, 0, 0);
    for (const [k, high, tilt, edge] of [[0.60, 1.036, 3.2, 0.6], [0.90, 1.006, 7, 0.9], [0.92, 0.955, 9, 1]]) ring.forEach((v) => add(at.clone().lerp(v, k), high, tilt, edge));
    for (let i = 0; i < n; i++) {
      const j = (i + 1) % n, face = [start, start + 1 + i, start + 1 + j];
      for (const g of [0, n]) face.push(start + 1 + i + g, start + 1 + i + g + n, start + 1 + j + g, start + 1 + j + g, start + 1 + i + g + n, start + 1 + j + g + n);
      if (side < 0) face.reverse();
      index.push(...face);
    }
  }
  const geo = new THREE.BufferGeometry();
  for (const [name, list] of Object.entries(out)) geo.setAttribute(name, new THREE.Float32BufferAttribute(list, 3));
  geo.setIndex(index);
  return geo;
}

/** つぶの 1 つ 1 つが 画面の点になる。色の波・にらみ・ため・文字化け・うず・「^ ^」を、つぶの明るさで描く */
function createEyes(base, body, letters) {
  const u = {
    ...body, uLetters: { value: letters }, uRage: { value: 0 }, uWind: { value: 0 }, uBroken: { value: 0 }, uHit: { value: 0 },
    uSwirl: { value: 0 }, uKind: { value: 0 }, uShut: { value: 0 },
  };
  const material = Object.assign(base.clone(), { vertexColors: false, roughness: 0.16, metalness: 0.1 });
  material.color.set(0x0a0818);
  material.onBeforeCompile = (s) => {
    base.onBeforeCompile(s);
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', /* glsl */ `#include <common>
        attribute vec3 aCell, aMid, aIn;
        varying vec3 vCell, vIn;
        varying float vLost;
        uniform float uTime, uGlitch, uBroken, uHit;`)
      .replace('#include <begin_vertex>', /* glsl */ `#include <begin_vertex>
        vCell = aCell;
        vIn = aIn;
        // 欠けた つぶは 中へ ひっこむ
        float beat = fract( sin( aCell.z * 71.3 + floor( uTime * 10.0 ) * 12.7 ) * 43758.5 );
        vLost = max( step( aCell.z, uBroken ), step( beat, uHit * 0.22 ) );
        transformed = mix( transformed, aMid * 0.93 + ( transformed - aMid ) * 0.9, vLost );`)
      .replace('#include <project_vertex>', SLIP);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', /* glsl */ `#include <common>
        varying vec3 vCell, vIn;
        varying float vLost;
        uniform sampler2D uLetters;
        uniform float uTime, uPower, uRage, uWind, uHit, uSwirl, uKind, uShut;
        float dice( float n ) { return fract( sin( vCell.z * 57.3 + n * 91.7 ) * 43758.5 ); }`)
      .replace('#include <emissivemap_fragment>', /* glsl */ `
        vec2 c = vCell.xy; // x は 外がわが +
        float far = length( c ), turn = atan( c.x, c.y );
        // ふだん: みどりから青へ、色の波が 走る
        vec3 ink = mix( vec3( 0.02, 0.95, 0.62 ), vec3( 0.06, 0.42, 1.0 ), smoothstep( -0.7, 0.8, c.y - 0.3 * c.x ) );
        float wave = pow( 0.5 + 0.5 * sin( c.x * 3.2 + c.y * 2.2 - uTime * 3.2 ), 5.0 );
        ink = mix( ink, vec3( 1.0, 0.10, 0.62 ), wave * 0.9 );
        // おこる: 赤と だいだい
        vec3 fire = mix( vec3( 1.0, 0.05, 0.16 ), vec3( 1.0, 0.55, 0.04 ), max( wave, smoothstep( 0.2, -0.8, c.y ) * 0.8 ) );
        ink = mix( ink, fire, uRage );
        // ため: 時計まわりに 1 つぶずつ 黄色く つく
        float order = fract( turn / 6.2831853 + 0.5 ) + 0.06 * dice( 3.0 );
        ink = mix( ink, mix( vec3( 1.0, 0.86, 0.10 ), vec3( 1.0, 0.98, 0.75 ), step( 0.5, fract( uTime * 7.0 + far ) ) ), step( order, uWind * 1.12 ) * step( 0.02, uWind ) );
        // にらみ: 上の つぶを、ななめに 消す
        float lid = mix( 0.46, 0.20, max( uRage, uWind * 0.6 ) ) + 0.50 * c.x;
        float on = mix( 1.0, 0.07, smoothstep( lid - 0.03, lid + 0.03, c.y ) * ( 1.0 - uHit ) * ( 1.0 - uSwirl ) );
        // まばたき: 上から下へ 消えて、また つく
        on *= mix( 1.0, 0.05, smoothstep( 1.0 - 2.2 * uShut, 1.05 - 2.2 * uShut, c.y ) );
        on *= 0.86 + 0.14 * sin( uTime * 5.0 + vCell.z * 40.0 );
        // 目を回す: うず
        float arms = smoothstep( -0.2, 0.2, sin( turn + far * 7.0 - uTime * 8.0 ) );
        ink = mix( ink, mix( vec3( 0.20, 0.04, 0.45 ), vec3( 1.0, 0.88, 0.12 ), arms ), uSwirl );
        // 負けたら「^ ^」
        float hat = abs( c.y - 0.42 + 1.05 * abs( c.x + 0.02 ) );
        float smile = step( hat, 0.27 ) * step( abs( c.x + 0.02 ), 0.78 );
        ink = mix( ink, mix( vec3( 0.0, 0.10, 0.09 ), vec3( 0.75, 1.5, 0.30 ), smile ), uKind );
        on = mix( on, 1.0, uKind );
        // つぶの まん中ほど明るい
        float glow = mix( 1.25, 0.30, smoothstep( 0.15, 0.98, vIn.z ) );
        // 当たった: 文字化けした字に なる
        float beat = floor( uTime * 12.0 + vCell.z * 5.0 );
        float garbled = step( dice( beat ), uHit * 0.6 );
        float pick = floor( dice( beat + 5.0 ) * 16.0 );
        vec2 slot = ( vec2( mod( pick, 4.0 ), 3.0 - floor( pick / 4.0 ) ) + clamp( vIn.xy * 0.50 + 0.5, 0.02, 0.98 ) ) / 4.0;
        float letter = texture2D( uLetters, slot ).a;
        vec3 wild = dice( beat + 9.0 ) > 0.5 ? vec3( 0.2, 1.0, 0.9 ) : vec3( 1.0, 0.2, 0.5 );
        ink = mix( ink * glow, mix( wild * 0.10, wild * 2.0, letter ), garbled );
        totalEmissiveRadiance += ink * on * max( uPower, uHit * 1.1 ) * ( 1.0 - vLost );`);
  };
  material.customProgramCacheKey = () => `${base.customProgramCacheKey()}-cyber-eye`;
  const made = [material];
  return {
    u,
    make(side) {
      const geo = facets(side);
      made.push(geo);
      const mesh = new THREE.Mesh(geo, material);
      mesh.castShadow = true;
      return mesh;
    },
    dispose() { made.forEach((m) => m.dispose()); },
  };
}

// ---- おなかの画面 (ドット絵) ----

const PICTURES = {
  angry: [
    '....................',
    '.###............###.',
    '..####........####..',
    '....####....####....',
    '......##....##......',
    '.....##......##.....',
    '.....##......##.....',
    '....................',
    '..##..##..##..##....',
    '..#.##..##..##..##..',
    '....................',
  ],
  mark: [
    '.......#....#.......',
    '.......#....#.......',
    '......##....##......',
    '...####......####...',
    '....................',
    '....................',
    '...####......####...',
    '......##....##......',
    '.......#....#.......',
    '.......#....#.......',
    '....................',
  ],
  grin: [
    '....................',
    '..##............##..',
    '...###........###...',
    '.....##......##.....',
    '....................',
    '..################..',
    '..#..#..#..#..#..#..',
    '...##############...',
    '....#..#..#..#..#...',
    '.....##########.....',
    '....................',
  ],
  empty: [
    '....................',
    '..###############...',
    '..#.............#...',
    '..#.##..........###.',
    '..#.##..........###.',
    '..#.##..........###.',
    '..#.##..........###.',
    '..#.............#...',
    '..###############...',
    '....................',
    '....................',
  ],
  smile: [
    '....................',
    '....##........##....',
    '...#..#......#..#...',
    '...#..#......#..#...',
    '....................',
    '..#..............#..',
    '..##............##..',
    '...##..........##...',
    '.....##########.....',
    '.......######.......',
    '....................',
  ],
};

const CRACKS = [[[122, 30], [104, 22], [92, 4], [84, 0]], [[122, 30], [140, 22], [160, 26]], [[122, 30], [128, 52], [118, 70], [124, 100]], [[122, 30], [100, 44], [86, 42]], [[128, 52], [146, 62], [160, 60]], [[104, 22], [110, 8], [106, 0]]];

/** 体のまわりで ちらつく、文字化けした字。まとめて 1 回で描く */
const GARBLE = '縺繧蜷譁ﾊﾞｸﾞ〓◇�?#繝ｱﾇ';
function createGarble(n) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 256;
  const c = canvas.getContext('2d');
  Object.assign(c, { fillStyle: '#fff', textAlign: 'center', textBaseline: 'middle', font: '900 50px "Hiragino Sans", "Noto Sans JP", sans-serif' });
  for (let i = 0; i < 16; i++) c.fillText([...GARBLE][i], (i % 4) * 64 + 32, Math.floor(i / 4) * 64 + 34, 58);
  const map = new THREE.CanvasTexture(canvas);
  const geo = new THREE.BufferGeometry();
  const [at, uv, col] = [new Float32Array(n * 12), new Float32Array(n * 8), new Float32Array(n * 12)];
  const index = [];
  for (let i = 0; i < n; i++) index.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3);
  geo.setIndex(index);
  geo.setAttribute('position', new THREE.BufferAttribute(at, 3));
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const material = new THREE.MeshBasicMaterial({ map, vertexColors: true, transparent: true, depthWrite: false, side: THREE.DoubleSide });
  const mesh = new THREE.Mesh(geo, material);
  mesh.frustumCulled = false;
  const INKS = [[0.18, 1, 0.9], [1, 0.16, 0.45], [1, 0.8, 0.12]];
  let last = -1;
  return {
    mesh, map,
    /** power: 0〜1。多いほど、たくさん ちらつく */
    update(t, power) {
      mesh.visible = power > 0.02;
      const beat = Math.floor(t * 12);
      if (!mesh.visible || beat === last) return;
      last = beat;
      for (let i = 0; i < n; i++) {
        const hold = Math.floor((beat + i * 3) / (3 + (i % 4))); // 字ごとに、変わる はやさが ちがう
        const r = (k) => { const v = Math.sin(i * 57.3 + hold * 91.7 + k * 13.1) * 43758.5; return v - Math.floor(v); };
        const on = r(1) < power * 0.8 ? 1 : 0;
        const size = on * (0.045 + 0.075 * r(2) ** 2), wide = r(3) > 0.8 ? 2.2 : 1;
        const a = r(4) * Math.PI * 2, far = 0.62 + 0.42 * r(5);
        const [x, y, z] = [Math.sin(a) * far * 1.12, 1.12 + Math.cos(a) * far * 0.95, 0.30 + 0.32 * r(6)];
        const cell = Math.floor(r(7) * 16), [u, v] = [(cell % 4) / 4, 1 - Math.floor(cell / 4) / 4];
        at.set([x - size * wide, y + size, z, x - size * wide, y - size, z, x + size * wide, y + size, z, x + size * wide, y - size, z], i * 12);
        uv.set([u, v, u, v - 0.25, u + 0.25, v, u + 0.25, v - 0.25], i * 8);
        const ink = INKS[Math.floor(r(8) * 3)];
        for (let k = 0; k < 4; k++) col.set(ink, i * 12 + k * 3);
      }
      for (const name of ['position', 'uv', 'color']) geo.attributes[name].needsUpdate = true;
    },
    dispose() { map.dispose(); geo.dispose(); material.dispose(); },
  };
}

function createScreen() {
  const canvas = document.createElement('canvas');
  const [W, H, DOT] = [160, 100, 8];
  Object.assign(canvas, { width: W, height: H });
  const c = canvas.getContext('2d');
  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  const material = new THREE.MeshBasicMaterial({ map });
  let last = '';
  return {
    material,
    /** noise: みだれ 0〜1。beat: こま送りの番号 */
    draw(name, color, back, noise, beat, cracked = false) {
      const key = `${name}${color}${cracked}${noise ? beat : ''}`;
      if (key === last) return;
      last = key;
      c.fillStyle = back;
      c.fillRect(0, 0, W, H);
      const rand = (i) => { const v = Math.sin(i * 91.7 + beat * 37.3) * 43758.5; return v - Math.floor(v); };
      c.fillStyle = color;
      PICTURES[name].forEach((row, y) => {
        const slip = rand(y) < noise * 0.55 ? Math.round((rand(y + 20) - 0.5) * 7 * noise) * DOT : 0;
        for (let x = 0; x < row.length; x++) if (row[x] === '#') c.fillRect(x * DOT + slip + 0.5, 6 + y * DOT + 0.5, DOT - 1, DOT - 1);
      });
      for (let i = 0; i < noise * 26; i++) c.fillRect(Math.floor(rand(i + 40) * 20) * DOT, Math.floor(rand(i + 80) * 12) * DOT + 6, DOT * (1 + Math.floor(rand(i + 120) * 3)), 3);
      c.fillStyle = 'rgba(0,0,0,0.22)'; // 走査線
      for (let y = 0; y < H; y += 4) c.fillRect(0, y, W, 1.4);
      const shine = c.createLinearGradient(0, 0, 60, 60); // ガラスのてかり
      shine.addColorStop(0, 'rgba(255,255,255,0.34)');
      shine.addColorStop(0.7, 'rgba(255,255,255,0)');
      c.fillStyle = shine;
      c.fillRect(0, 0, W, H);
      if (cracked) { // ひび
        for (const [w, ink] of [[3.2, 'rgba(0,0,0,0.75)'], [1.1, 'rgba(255,255,255,0.9)']]) {
          c.strokeStyle = ink;
          c.lineWidth = w;
          c.beginPath();
          for (const line of CRACKS) line.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y)));
          c.stroke();
        }
      }
      map.needsUpdate = true;
    },
    dispose() { map.dispose(); material.dispose(); },
  };
}

// ---- 手足 (2 節を、手先・足先の場所から曲げる) ----

const UP = new THREE.Vector3(0, 1, 0);
const [toTip, across, elbow, bend] = [0, 0, 0, 0].map(() => new THREE.Vector3());
const depth = new THREE.Vector3();
const basis = new THREE.Matrix4();
/** a から長さ l1・l2 の 2 節で tip へ。pole: ひじ・ひざの出る向き。とどかなければ、とどく所まで */
function reach(one, two, a, tip, pole, l1, l2) {
  toTip.subVectors(tip, a);
  const far = Math.min(toTip.length(), (l1 + l2) * 0.995);
  toTip.normalize();
  bend.copy(pole).addScaledVector(toTip, -pole.dot(toTip)).normalize();
  const along = (l1 * l1 - l2 * l2 + far * far) / (2 * far);
  elbow.copy(a).addScaledVector(toTip, along).addScaledVector(bend, Math.sqrt(Math.max(0, l1 * l1 - along * along)));
  tip.copy(a).addScaledVector(toTip, far);
  for (const [part, from, to] of [[one, a, elbow], [two, elbow, tip]]) {
    part.position.copy(from);
    const y = toTip.subVectors(to, from).normalize();
    across.crossVectors(y, bend).normalize();
    part.quaternion.setFromRotationMatrix(basis.makeBasis(across, y, depth.crossVectors(across, y)));
  }
}

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const CORDS = [ // 抜ける順。side: 左右、x: タップの どの穴か、port: 体の差しこみ口
  { side: 1, x: 0.095, port: [0.46, 0.50, -0.10], color: 0xff3d96 },
  { side: -1, x: -0.095, port: [-0.46, 0.50, -0.10], color: 0x18c8bd },
  { side: 1, x: -0.095, port: [0.46, 0.60, -0.24], color: 0xffc21f },
  { side: -1, x: 0.095, port: [-0.46, 0.60, -0.24], color: 0x7a4dff },
];
const TAP = V(0.98, 0, -0.16);
const JOINTS = 9;

function rig({ bones, geoOf, material, piece }) {
  const made = []; // あとで片づける物
  const root = bones.Body.parent;
  const wires = dials();
  const wireMaterial = glowing(material('Shiny'), wires, true);
  const wing = dials();
  const wingMaterial = hologram(wing);
  const screen = createScreen();
  made.push(wireMaterial, wingMaterial, screen);
  const armor = new Map(); // もとの材質 → この子の つやの材質
  const looks = new Map();
  for (const name of [...Object.keys(bones), 'Thigh', 'Shin', 'Boot', 'Arm', 'Fore', 'Fist', 'Hand', 'Scepter', 'Feeler', 'Tap', 'Plug', 'Cord']) for (const kind of KINDS) looks.set(material(kind, name), kind);
  const armorOf = (base) => {
    if (!armor.has(base)) { const m = dress(looks.get(base), base, wires); armor.set(base, m); made.push(m); }
    return armor.get(base);
  };
  const wear = (o, m) => { o.traverse((q) => { if (q.isMesh) { q.material = m; q.castShadow = false; } }); return o; };
  for (const name of LIT) bones[name].children.forEach((o) => wear(o, wireMaterial));

  const inBody = bones.Body.userData.rest;
  const add = (parent, name) => { const p = piece(name); parent.add(p); return p; };
  const glass = wear(piece('Screen'), screen.material);
  bones.Body.add(glass);

  const legs = SIDES.map(([s]) => ({ s, one: add(root, 'Thigh'), two: add(root, 'Shin'), foot: add(root, 'Boot') }));
  const arms = SIDES.flatMap(([s]) => [
    { s, top: true, one: add(bones.Body, 'Arm'), two: add(bones.Body, 'Fore'), hand: add(bones.Body, s > 0 ? 'Fist' : 'Hand') },
    { s, top: false, one: add(bones.Body, 'Arm'), two: add(bones.Body, 'Fore'), hand: add(bones.Body, 'Fist') },
  ]);
  const scepter = add(arms.find((a) => a.top && a.s > 0).hand, 'Scepter');
  for (const a of arms) for (const p of [a.one, a.two, a.hand]) p.scale.setScalar(a.top ? 1 : 0.86);

  const feelers = SIDES.map(([s]) => {
    const limb = createLimb(geoOf('Feeler'), material('Leather', 'Feeler'), 5);
    limb.root.rotation.order = 'ZXY';
    bones[s < 0 ? 'FeelL' : 'FeelR'].add(limb.root);
    const tip = wear(piece('LitTip'), wireMaterial);
    tip.position.y = 0.12;
    limb.bones[4].add(tip);
    made.push(limb);
    return { ...limb, s };
  });
  const wings = SIDES.map(([s]) => {
    const p = wear(piece('Wing'), wingMaterial);
    p.position.set(s * 0.06, 0.60, -0.47);
    p.scale.x = s;
    bones.Body.add(p);
    return { p, s };
  });
  const taps = SIDES.map(([s]) => { const p = add(root, 'Tap'); return { p, s }; });
  const cords = CORDS.map((def, i) => {
    const m = dress('Leather', material('Leather', 'Cord'), wires);
    m.color.set(def.color);
    made.push(m);
    const limb = createLimb(geoOf('Cord'), m, JOINTS);
    limb.bones.forEach((b) => limb.root.add(b)); // つながりを外して、曲線の上に 1 つずつ置く
    root.add(limb.root);
    const plug = piece('Plug');
    plug.traverse((o) => { if (o.isMesh && o.material === material('Leather', 'Plug')) o.material = m; });
    root.add(plug);
    made.push(limb);
    return { ...def, ...limb, plug, i, free: 0, at: [V(), V(), V(), V()] };
  });

  root.traverse((o) => { if (looks.has(o.material)) o.material = armorOf(o.material); });
  const garble = createGarble(16);
  root.add(garble.mesh);
  made.push(garble);
  // 複眼と、ひたいの小さな目 3 つ
  const eyes = createEyes(material('Shiny'), wires, garble.map);
  made.push(eyes);
  for (const [s, name] of SIDES) bones[`Eye${name}`].add(eyes.make(s));
  const bead = new THREE.SphereGeometry(1, 20, 14);
  made.push(bead);
  const dots = [['DotA', 0.044], ['DotB', 0.034], ['DotC', 0.034]].map(([name, r]) => {
    const m = new THREE.MeshStandardMaterial({ color: 0x30040f, roughness: 0.12, emissive: 0xff1f4c });
    const o = new THREE.Mesh(bead, m);
    o.scale.set(r, r, r * 0.8);
    bones[name].add(o);
    made.push(m);
    return m;
  });
  // 火花 (四角い ドット)
  const dot = new THREE.BoxGeometry(1, 1, 1), hot = new THREE.MeshBasicMaterial({ color: 0x7dfff0 });
  const sparks = new THREE.InstancedMesh(dot, hot, 14);
  sparks.frustumCulled = false;
  root.add(sparks);
  made.push(dot, hot, sparks);
  const bits = Array.from({ length: 14 }, () => ({ age: 9, from: V(), v: V() }));
  const pose = new THREE.Object3D();
  let spare = 0, nextBurst = 1;
  const burst = (n, x, y, z) => {
    for (let i = 0; i < n; i++) {
      const f = bits[spare = (spare + 1) % bits.length];
      f.age = 0;
      f.from.set(x, y, z);
      f.v.set((Math.random() - 0.5) * 2 + Math.sign(x) * 0.7, 0.5 + Math.random() * 1.3, 0.3 + Math.random() * 0.7);
    }
  };
  const sway = [spring(80, 6), spring(80, 6)], crown = spring(110, 7), nod = spring(110, 10), tilt = spring(90, 8), pop = spring(130, 8);

  const st = { wind: 0, glitch: 0, hurt: 0, job: 'low', time: 0, phase: 0, speed: 0, roar: 0, up: 0, toss: 0, throw: 0, dizzy: 0, kind: 0, stuck: 0, open: 0, mood: 'angry' };
  const [hip, tip, pole, p, q] = [V(), V(), V(), V(), V()];
  const curve = new THREE.CubicBezierCurve3();

  function walkLegs() {
    const run = smooth(st.speed, 0.2, 3.4);
    const half = 0.27 * Math.min(1, st.speed / 0.9); // 足が前後に とどく広さの半分
    const down = mix(0.62, 0.42, run); // 足が床についている割合
    bones.Body.updateMatrix();
    for (const { s, one, two, foot } of legs) {
      const at = (st.phase + (s > 0 ? 0 : 0.5)) % 1;
      const stand = at < down;
      const u = stand ? at / down : (at - down) / (1 - down);
      const go = Math.min(1, half / 0.12);
      const z = stand ? half * (1 - 2 * u) : -half * Math.cos(Math.PI * u);
      const lift = stand ? 0 : (0.11 + 0.05 * run) * Math.sin(Math.PI * u) * go;
      const pitch = (stand ? 0.38 * smooth(u, 0.72, 1) : mix(0.38, 0, smooth(u, 0, 0.4)) + 0.55 * Math.sin(Math.PI * u) * (u < 0.5 ? 1 : -0.8)) * go;
      foot.rotation.set(pitch, s * 0.20, 0);
      foot.position.set(s * 0.285, 0.110 + lift + 0.13 * Math.max(0, Math.sin(pitch)), 0.02 + z);
      hip.set(s * 0.235, 0.46, 0.02).sub(inBody).applyMatrix4(bones.Body.matrix);
      tip.copy(foot.position);
      reach(one, two, hip, tip, pole.set(s * 0.55, 0.1, 1), 0.25, 0.25);
      foot.position.copy(tip);
    }
  }

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0, level = 0, enter = 1, windup = 0, next = '' }) {
    dt = Math.min(dt, 1 / 24);
    st.time += dt;
    if (windup > 0.35 && next) st.job = next; // いま用意している物
    const t = st.time;
    const speed = Math.max(0, walk) / SCALE;
    st.speed = near(st.speed, speed, 14, dt);
    const half = 0.27 * Math.min(1, st.speed / 0.9);
    const down = mix(0.62, 0.42, smooth(st.speed, 0.2, 3.4));
    if (half > 0.004) st.phase = (st.phase + (speed * down * dt) / (2 * half)) % 1;
    st.roar = near(st.roar, roar, 8, dt);
    st.wind = near(st.wind, windup, windup > 0 ? 14 : 24, dt);
    const [low, bar, wall] = ['low', 'bar', 'wall'].map((n) => (st.job === n ? 1 : 0));
    st.up = near(st.up, Math.max(raise, windup * Math.max(bar, wall)), 12, dt);
    st.toss = slam ? 1 : Math.max(0, st.toss - dt * 2.2);
    st.throw = throwing ? 1 : Math.max(0, st.throw - dt * 2.2);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.stuck = stuck;
    st.open = near(st.open, kind || dizzy ? 0 : Math.max(raise, slam || st.toss > 0.3 ? 1 : 0, roar * 0.75, windup * (0.35 + 0.65 * wall), level * 0.22, enter < 0.85 ? enter * 1.1 : 0), 9, dt);
    const boot = smooth(enter, 0.15, 0.65); // 登場: ちらつきながら あらわれて、起きあがる
    if (hurt > 0.9 && st.hurt <= 0.9) { nod.kick(-5); crown.kick(5); pop.kick(3); burst(10, stuck * 8 % 2 < 1 ? 0.55 : -0.55, 0.65, 0.2); }
    st.hurt = hurt;
    if (slam || throwing) { crown.kick(-4); pop.kick(-2.4); }
    const { dizzy: d, kind: k } = st;
    const open = Math.max(d, k, hurt);
    const tired = Math.max(d, smooth(stuck, 0.6, 1) * 0.5) * (1 - k);
    const go = Math.min(1, half / 0.12);
    const beat = st.phase * Math.PI * 2;
    const swing = Math.cos(beat - down * Math.PI); // 右足に のっているとき +
    const toss = Math.sin(Math.min(1, st.toss) * Math.PI);
    const fling = Math.sin(Math.min(1, st.throw) * Math.PI);

    // 文字化け。当たったとき・登場・弱ってきたときに、体が ずれて ちらつく
    const twitch = Math.sin(t * 1.7) + Math.sin(t * 2.9 + 1) > 1.55 - 0.45 * level ? 0.35 + 0.15 * level : 0;
    st.glitch = near(st.glitch, k > 0.5 ? 0 : Math.max(hurt, 1.2 * (1 - boot), twitch, 0.35 * d), 16, dt);
    wires.uGlitch.value = 0.22 * st.glitch;
    garble.update(t, Math.max(st.glitch, 0.55 * st.wind, 0.10 + 0.14 * level) * (1 - k));

    // 体: のっている足のほうへ かたむき、着くたびに しずむ
    bones.Body.position.set(0.050 * go * swing, inBody.y + go * 0.028 * Math.cos(2 * beat - 0.6 - down * Math.PI * 2 + Math.PI) + 0.008 * Math.sin(t * 2.4) - 0.05 * tired - 0.03 * toss - 0.075 * (1 - boot) - 0.045 * st.wind, 0);
    bones.Body.rotation.set(0.05 * go + 0.13 * st.roar - 0.12 * st.up + 0.20 * toss + 0.10 * fling - 0.22 * hurt - 0.07 * st.wind + 0.22 * (1 - boot), -0.09 * go * Math.sin(beat) + st.wind * (0.24 * low - 0.24 * bar) - 0.26 * fling + 0.22 * toss * bar, -0.055 * go * swing + 0.10 * d * (1 - k) * Math.sin(t * 3.4) + 0.05 * k * Math.sin(t * 5));
    nod.step(0.10 * tired - 0.10 * st.up - 0.05 * go - 0.22 * hurt - 0.10 * st.wind + 0.20 * Math.max(toss, fling) + 0.42 * (1 - boot), dt); // 頭は 体に遅れて うごく
    tilt.step(-0.5 * bones.Body.rotation.z, dt);
    crown.step(0.10 * go * Math.sin(beat * 2) + 0.6 * nod.v * 0.05, dt);
    bones.Crown.rotation.set(0.05 * crown.x, 0, -0.045 * level + 0.10 * crown.x - (level > 1 ? 0.035 : 0)); // 段が進むほど、かんむりが ずりおちる
    bones.Crown.position.y = bones.Crown.userData.rest.y + 0.05 * Math.abs(crown.x) * 0.5;
    pop.step(0, dt);
    bones.Body.scale.set(1 + 0.25 * pop.x + 0.03 * st.wind, 1 - 0.25 * pop.x - 0.03 * st.wind, 1 + 0.25 * pop.x);
    bones.Head.rotation.set(nod.x + 0.02 * Math.sin(t * 2.4 + 1), 0.07 * go * Math.sin(beat) + 0.05 * Math.sin(t * 1.3), tilt.x + 0.04 * go * swing + 0.16 * d * (1 - k) * Math.sin(t * 3.4 + 0.8) + 0.08 * k * Math.sin(t * 5 + 0.5));
    walkLegs();

    // うで
    for (const a of arms) {
      const { s } = a;
      const along = go * Math.sin(beat) * s; // 足と反対に ふる
      if (a.top) {
        hip.set(s * 0.43, 0.98, 0.10);
        if (s > 0) { // しゃく
          tip.set(0.88, 0.93 + 0.02 * Math.sin(t * 2.4), 0.36 + 0.05 * along);
          tip.lerp(p.set(0.82, 1.16, 0.02), st.wind * low).lerp(p.set(0.86, 1.26, 0.26), st.up).lerp(p.set(0.66, 0.92, 0.52), toss).lerp(p.set(0.76, 0.80, 0.30), Math.max(d * 0.8, 0) * (1 - k));
          pole.set(0.6, -1, -0.2);
        } else { // あいた手。ふだんは「こっちだ」と さそい、負けたら ふる
          tip.set(-0.80, 1.02 + 0.03 * Math.sin(t * 3), 0.36 + 0.05 * along);
          tip.lerp(p.set(-0.88, 1.24, 0.24), Math.max(st.roar, st.up)).lerp(p.set(-0.86, 1.18, -0.12), st.wind * low).lerp(p.set(-0.55, 1.05, 0.56), fling).lerp(p.set(-0.80, 0.72, 0.22), d * (1 - k)).lerp(p.set(-0.88 + 0.05 * Math.sin(t * 9), 1.26, 0.22), k);
          pole.set(-0.6, -1, -0.2);
        }
        reach(a.one, a.two, q.copy(hip).sub(inBody), tip.sub(inBody), pole, 0.27, 0.27);
      } else { // 下の うでは 腰に当てる
        hip.set(s * 0.47, 0.76, 0.12);
        tip.set(s * 0.50, 0.545 + 0.02 * along, 0.33 + 0.03 * along);
        tip.lerp(p.set(s * 0.66, 0.80 + 0.03 * Math.sin(t * 26 + s), 0.42), Math.max(st.wind * 0.9, toss) * (1 - k)).lerp(p.set(s * 0.60, 0.50 + 0.04 * Math.sin(t * 6 + s), 0.28), d * (1 - k));
        reach(a.one, a.two, q.copy(hip).sub(inBody), tip.sub(inBody), pole.set(s, 0.1, -0.35), 0.232, 0.232);
      }
      a.hand.position.copy(tip);
      if (a.top && s > 0) a.hand.rotation.set(0.10 + 0.9 * toss - 0.25 * st.up - 0.35 * st.wind * bar, 0, -0.16 - 0.12 * st.up - 0.5 * d * (1 - k) + 0.03 * Math.sin(t * 2.4));
      else if (a.top) a.hand.rotation.set(0.15 - 0.2 * k + 0.9 * fling, 0.3, mix(0.40 + 0.10 * Math.sin(t * 3), 0.30 * Math.sin(t * 9), k) + 0.9 * d * (1 - k));
      else a.hand.rotation.set(0, s * 0.9, s * 1.25);
    }
    scepter.rotation.y = 0.3;

    // せなかの羽。ひらくと、ホログラムの羽が のびる
    const flap = st.open * Math.sin(t * 21) * 0.10;
    for (const [s, name] of SIDES) {
      const loose = level > 1 && s > 0 ? 0.16 + 0.05 * Math.sin(t * 8) : 0; // こわれて、かた方が ずれたまま とじない
      const o = Math.max(0, sway[s > 0 ? 1 : 0].step(st.open, dt) + loose);
      bones[`Shell${name}`].rotation.set(0.20 * o, s * 0.42 * o, s * (0.86 * o + 0.03 * hurt) + 0.012 * Math.sin(t * 2.4) * s);
    }
    for (const { p: w, s } of wings) {
      const grow = smooth(st.open, 0.12, 0.9);
      w.visible = grow > 0.01;
      w.scale.set(s * mix(0.2, 1.08, grow), mix(0.2, 1.08, grow), 1);
      w.rotation.set(0, s * (0.18 + flap * 2.2), s * (0.10 + flap));
    }
    wing.uTime.value = t;
    wing.uPower.value = Math.min(1, st.open * 1.5) * (1 - 0.55 * stuck);

    // 顔。左右に ひらく あごと、つぶの目
    const clack = Math.max(0.9 * st.up, st.wind * (0.65 + 0.35 * Math.sin(t * 34)), 1.1 * fling, st.roar * (0.5 + 0.5 * Math.sin(t * 11)), 1.25 * hurt, d * (0.4 + 0.2 * Math.sin(t * 5))) * (1 - k) + 0.10 + 0.09 * Math.sin(t * 2.4) + 0.16 * k * Math.max(0, Math.sin(t * 9));
    for (const [s, name] of SIDES) bones[`Jaw${name}`].rotation.set(0.10 * clack, s * 0.62 * clack, 0);
    const wake = smooth(enter, 0.35, 0.75);
    const e = eyes.u;
    e.uRage.value = near(e.uRage.value, k > 0.5 || dizzy ? 0 : Math.max(level > 1 ? 1 : 0.35 * level, 0.9 * roar), 6, dt);
    e.uWind.value = kind || dizzy ? 0 : windup;
    e.uHit.value = Math.max(hurt, 0.9 * (1 - wake) * boot, level > 1 && twitch ? 0.25 : 0) * (1 - k) * (1 - d);
    e.uSwirl.value = d * (1 - k);
    e.uKind.value = k;
    e.uShut.value = Math.max(1 - wake, open < 0.1 && st.wind < 0.1 ? Math.max(0, Math.sin(t * 1.3 + 2) - 0.975) / 0.025 : 0);
    e.uBroken.value = (0.035 * level + 0.10 * smooth(stuck, 0.3, 1)) * (1 - k);
    dots.forEach((m, i) => {
      const step = st.wind > 0.1 ? (Math.floor(t * 12) % 3 === i ? 1 : 0.15) : 0.55 + 0.45 * Math.sin(t * 2.2 - i * 2.1);
      m.emissive.copy(DOT_INK).lerp(tint, k);
      m.emissiveIntensity = 1.6 * boot * mix(hurt > 0.3 ? (Math.sin(t * 50 + i * 2) > 0 ? 1 : 0) : step, 0.8, k) * (level > 1 && i === 2 ? 0.1 : 1);
    });
    for (const f of feelers) {
      f.root.rotation.set(0.16 + 0.10 * go * Math.sin(beat * 2) + 0.6 * tired, 0, -f.s * (0.50 + 0.05 * Math.sin(t * 2.1 + f.s) + 0.35 * tired));
      f.bones.forEach((b, j) => b.rotation.set(j ? 0.07 * Math.sin(t * 5 - j * 0.8) + 0.10 * tired + 0.05 * go * Math.sin(beat * 2 - j) : 0, 0, j ? -f.s * (0.16 + 0.04 * Math.sin(t * 3 - j * 0.7) + 0.14 * tired) : 0));
    }

    // 光の線と、おなかの画面
    wires.uTime.value = t;
    wires.uCut.value = k > 0.5 ? 0 : Math.max(Math.round(stuck * 8), Math.round((1 - smooth(enter, 0.2, 0.9)) * 8)); // 登場では 1 本ずつ つく
    wires.uPower.value = mix(mix(1.15, 1.5, Math.max(st.roar, st.up, st.wind)) * (hurt > 0.3 && Math.sin(t * 60) > 0 ? 0.25 : 1), 0.55, k);
    wires.uTint.value.setRGB(1, 1, 1).lerp(tint, k);
    const frame = Math.floor(t * 9);
    const weak = stuck > 0.45 && Math.sin(t * 2.6) > mix(0.6, -0.6, stuck); // だんだん「電池ぎれ」の印が多くなる
    const name = k > 0.5 ? 'smile' : stuck > 0.95 || weak ? 'empty' : st.up > 0.4 || st.wind > 0.4 || st.toss > 0.2 ? 'mark' : Math.sin(t * 0.9) > 0.2 ? 'grin' : 'angry';
    const noise = k > 0.5 ? 0 : Math.min(1, stuck * 0.62 + hurt * 0.8 + 0.5 * st.glitch + 1.2 * (1 - boot)) * (stuck > 0.95 ? 0.35 : 1);
    if (name === 'smile') screen.draw(name, '#9dffa0', '#0c3a30', 0, 0);
    else if (name === 'empty') screen.draw(name, Math.sin(t * 7) > -0.4 ? '#ff5a4e' : '#7a2230', '#1c0f2a', noise, frame, level > 1);
    else screen.draw(name, name === 'mark' ? '#ff4f6e' : '#5dffe6', name === 'mark' ? '#3a0c2c' : '#07303a', noise, frame, level > 1);

    // 火花。抜けたコードの先と、こわれた所から とぶ
    nextBurst -= dt * level * (1 - k);
    if (nextBurst < 0) { nextBurst = 0.5 + Math.random(); const c = cords[Math.floor(Math.random() * Math.min(4, Math.floor(stuck * 4)))]; if (c) burst(4, c.plug.position.x, c.plug.position.y - 0.1, c.plug.position.z); }
    bits.forEach((f, i) => {
      f.age += dt;
      const life = Math.max(0, 1 - f.age / 0.5);
      pose.position.copy(f.from).addScaledVector(f.v, f.age);
      pose.position.y = Math.max(0.02, pose.position.y - 2.4 * f.age * f.age);
      pose.scale.setScalar(0.034 * life);
      pose.updateMatrix();
      sparks.setMatrixAt(i, pose.matrix);
    });
    sparks.instanceMatrix.needsUpdate = true;

    // 電源タップとコード
    for (const tap of taps) {
      tap.p.position.set(tap.s * TAP.x + 0.012 * go * Math.sin(beat + tap.s), 0.008 * go * Math.abs(Math.sin(beat * 2 + tap.s)), TAP.z);
      tap.p.rotation.y = tap.s * 0.10 * Math.sin(t * 2 + tap.s) * go;
      tap.p.updateMatrix();
    }
    for (const c of cords) {
      c.free = near(c.free, k < 0.5 && stuck * 4 >= c.i + 1 - 0.01 ? 1 : 0, 7, dt);
      const [a, b1, b2, e] = c.at;
      a.fromArray(c.port).sub(inBody).applyMatrix4(bones.Body.matrix);
      const tap = taps[c.side < 0 ? 0 : 1].p;
      e.set(c.x, 0.272, 0).applyMatrix4(tap.matrix);
      b1.copy(a).add(p.set(c.side * 0.30, 0.10, -0.06));
      b2.copy(e).add(p.set(0, 0.34, 0));
      // 抜けたら、はねて ぶらぶらする
      const w = Math.sin(t * 6 + c.i * 1.7);
      e.lerp(p.set(c.side * (0.92 + 0.05 * w), 0.40 + 0.05 * Math.cos(t * 6 + c.i) + (c.i > 1 ? 0.18 : 0), -0.52 + 0.06 * w), c.free);
      b2.lerp(p.set(c.side * (0.98 + 0.03 * w), 0.74 + (c.i > 1 ? 0.18 : 0), -0.44), c.free);
      curve.v0.copy(a); curve.v1.copy(b1); curve.v2.copy(b2); curve.v3.copy(e);
      const lay = (o, u) => {
        curve.getPoint(u, o.position);
        o.quaternion.setFromUnitVectors(UP, curve.getTangent(Math.min(1, u), q));
      };
      c.bones.forEach((bone, j) => lay(bone, j / (JOINTS - 1) * 0.97));
      c.plug.position.copy(e);
      c.plug.quaternion.setFromUnitVectors(UP, curve.getTangent(1, q).negate());
    }
  }
  act.dispose = () => made.forEach((m) => m.dispose());
  return act;
}
const DOT_INK = new THREE.Color(0xff1f4c);
const tint = new THREE.Color(0.55, 1, 0.45); // 省エネの みどり

// ---- 道に出す物 ----

/** 材質ごとの部品と、光る所 (〜Glow)を組み立てる。move: 内がわを動かす */
const thing = (name, kinds, move) => ({ geoOf, material }) => {
  const { u, glow, holo, solid } = streetGlow(material);
  const inner = new THREE.Group();
  const add = (geo, m, shadow = true) => { const o = new THREE.Mesh(geo, m); o.castShadow = o.receiveShadow = shadow; inner.add(o); return o; };
  for (const kind of kinds) add(geoOf(name + kind), solid[kind]);
  add(geoOf(`${name}Glow`), glow, false);
  if (name === 'Laser') add(geoOf('LaserHolo'), holo, false);
  const root = new THREE.Group().add(inner);
  return {
    root,
    update(dt, clock) {
      u.uTime.value = clock;
      move?.(inner, clock);
    },
  };
};

export default {
  url: new URL('../models/boss_cyber.glb', import.meta.url).href,
  surface: {
    Carapace: ['shell', { size: 0.9, depth: 0.42 }], Leather: ['leather', { size: 0.4, depth: 0.25 }], // からり と、ゴム
    Steel: 'metal', Gold: ['metal', { size: 0.8, depth: 0.8 }], Case: ['enamel', { size: 1.4, depth: 0.15 }], // 古いプラスチック
  },
  sway: 0.9,
  bones,
  drops: {
    bar: { make: thing('Cable', ['Carapace', 'Leather', 'Case', 'Shiny', 'Gold', 'Steel']), from: [2.6, 2.4] },
    low: { make: thing('Laser', ['Carapace', 'Leather', 'Gold', 'Steel']), from: [-2.6, 3.2] },
    wall: { make: thing('Window', ['Shiny', 'Leather'], (o, clock) => { o.rotation.z = 0.012 * Math.sin(clock * 3); }), from: [2.4, 2.6] },
  },
  rig,
};
