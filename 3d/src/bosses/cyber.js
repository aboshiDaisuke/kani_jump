// バグの おうさま (サイバー)。体の電気を、床の電源タップから取っている。ケーブルの下を すべりこむたびにコンセントが抜け、光る線が 1 本ずつ消える。8 つで電池ぎれ。
import * as THREE from 'three';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const bones = {
  Body: null, LitBody: 'Body', ShellL: 'Body', LitShellL: 'ShellL', ShellR: 'Body', LitShellR: 'ShellR',
  Head: 'Body', LitHead: 'Head', BrowL: 'Head', BrowR: 'Head', LidL: 'Head', LidR: 'Head', JawL: 'Head', JawR: 'Head',
};
const LIT = ['LitBody', 'LitShellL', 'LitShellR', 'LitHead'];
const face = { lid: [-0.46, 0.40], brow: [0.44, 0.03] };
const SCALE = 3.4; // ゲームでの大きさ。足が すべらないように、進む速さを直すのに使う
const SIDES = [[-1, 'L'], [1, 'R']];
const smooth = (x, a, b) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };

// ---- 光る材質 ----

/** 頂点の色で光る。line: 体の線 (uv.x が線の番号、uv.y が線の中の位置) */
function glowing(base, uniforms, line = false) {
  const m = base.clone();
  m.onBeforeCompile = (s) => {
    base.onBeforeCompile(s);
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vWire;')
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

/** 夜の青い町に まぎれないように、自分の色で少し明るくする。rim: ふちの光 */
function lifted(base, rim = 0, own = 0.42) {
  const m = base.clone();
  m.onBeforeCompile = (s) => {
    base.onBeforeCompile(s);
    s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', /* glsl */ `#include <emissivemap_fragment>
      float brim = 1.0 - saturate( dot( normalize( vNormal ), normalize( vViewPosition ) ) );
      totalEmissiveRadiance += diffuseColor.rgb * ${own.toFixed(2)} + vec3( 0.25, 0.85, 1.0 ) * ${rim.toFixed(2)} * brim * brim * brim;`);
  };
  m.customProgramCacheKey = () => `${base.customProgramCacheKey()}-cyber-lift${rim}-${own}`;
  return m;
}
const KINDS = ['Shiny', 'Leather', 'Gold', 'Steel'];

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
const dials = () => ({ uTime: { value: 0 }, uPower: { value: 1 }, uCut: { value: 0 }, uTint: { value: new THREE.Color(1, 1, 1) } });

/** 道に出す物の光。何個出ても同じ材質を使い回すので、ゲームが終わるまで持っておく */
let street = null;
const streetGlow = (material) => (street ??= (() => {
  const u = dials();
  return { u, glow: glowing(material('Shiny'), u), holo: hologram(u), solid: Object.fromEntries(KINDS.map((k) => [k, lifted(material(k), 0.25)])) };
})());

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
    draw(name, color, back, noise, beat) {
      const key = `${name}${color}${noise ? beat : ''}`;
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

function rig({ bones, eyeUniforms, geoOf, material, piece }) {
  const made = []; // あとで片づける物
  const root = bones.Body.parent;
  const wires = dials();
  const wireMaterial = glowing(material('Shiny'), wires, true);
  const wing = dials();
  const wingMaterial = hologram(wing);
  const screen = createScreen();
  made.push(wireMaterial, wingMaterial, screen);
  const armor = new Map(KINDS.map((k) => [material(k), lifted(material(k), 1.0, 0.7)]));
  made.push(...armor.values());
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
    const limb = createLimb(geoOf('Feeler'), material('Leather'), 5);
    limb.root.position.set(s * 0.370, 0.505, 0.275);
    limb.root.rotation.order = 'ZXY';
    bones.Head.add(limb.root);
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
    const m = lifted(material('Leather'), 0.3);
    m.color.set(def.color);
    made.push(m);
    const limb = createLimb(geoOf('Cord'), m, JOINTS);
    limb.bones.forEach((b) => limb.root.add(b)); // つながりを外して、曲線の上に 1 つずつ置く
    root.add(limb.root);
    const plug = piece('Plug');
    plug.traverse((o) => { if (o.isMesh && o.material === material('Leather')) o.material = m; });
    root.add(plug);
    made.push(limb);
    return { ...def, ...limb, plug, i, free: 0, at: [V(), V(), V(), V()] };
  });

  root.traverse((o) => { if (armor.has(o.material)) o.material = armor.get(o.material); });

  const st = { time: 0, phase: 0, speed: 0, roar: 0, up: 0, toss: 0, throw: 0, dizzy: 0, kind: 0, stuck: 0, open: 0, mood: 'angry' };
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

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0, level = 0 }) {
    st.time += dt;
    const t = st.time;
    const speed = Math.max(0, walk) / SCALE;
    st.speed = near(st.speed, speed, 14, dt);
    const half = 0.27 * Math.min(1, st.speed / 0.9);
    const down = mix(0.62, 0.42, smooth(st.speed, 0.2, 3.4));
    if (half > 0.004) st.phase = (st.phase + (speed * down * dt) / (2 * half)) % 1;
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    st.toss = slam ? 1 : Math.max(0, st.toss - dt * 2.2);
    st.throw = throwing ? 1 : Math.max(0, st.throw - dt * 2.2);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.stuck = stuck;
    st.open = near(st.open, kind || dizzy ? 0 : Math.max(raise, slam || st.toss > 0.3 ? 1 : 0, roar * 0.75, level * 0.22), 9, dt);
    const { dizzy: d, kind: k } = st;
    const open = Math.max(d, k, hurt);
    const tired = Math.max(d, smooth(stuck, 0.6, 1) * 0.5) * (1 - k);
    const go = Math.min(1, half / 0.12);
    const beat = st.phase * Math.PI * 2;
    const swing = Math.cos(beat - down * Math.PI); // 右足に のっているとき +
    const toss = Math.sin(Math.min(1, st.toss) * Math.PI);
    const fling = Math.sin(Math.min(1, st.throw) * Math.PI);

    // 体: のっている足のほうへ かたむき、着くたびに しずむ
    bones.Body.position.set(0.050 * go * swing, inBody.y + go * 0.028 * Math.cos(2 * beat - 0.6 - down * Math.PI * 2 + Math.PI) + 0.008 * Math.sin(t * 2.4) - 0.05 * tired - 0.03 * toss, 0);
    bones.Body.rotation.set(0.05 * go + 0.13 * st.roar - 0.12 * st.up + 0.20 * toss + 0.10 * fling - 0.22 * hurt, -0.09 * go * Math.sin(beat), -0.055 * go * swing + 0.10 * d * (1 - k) * Math.sin(t * 3.4) + 0.05 * k * Math.sin(t * 5));
    bones.Head.rotation.set(0.10 * tired - 0.10 * st.up - 0.05 * go - 0.22 * hurt + 0.02 * Math.sin(t * 2.4 + 1), 0.07 * go * Math.sin(beat) + 0.05 * Math.sin(t * 1.3), 0.04 * go * swing + 0.16 * d * (1 - k) * Math.sin(t * 3.4 + 0.8) + 0.08 * k * Math.sin(t * 5 + 0.5));
    walkLegs();

    // うで
    for (const a of arms) {
      const { s } = a;
      const along = go * Math.sin(beat) * s; // 足と反対に ふる
      if (a.top) {
        hip.set(s * 0.43, 0.98, 0.10);
        if (s > 0) { // しゃく
          tip.set(0.80, 0.93 + 0.02 * Math.sin(t * 2.4), 0.36 + 0.05 * along);
          tip.lerp(p.set(0.76, 1.30, 0.26), st.up).lerp(p.set(0.66, 0.92, 0.52), toss).lerp(p.set(0.76, 0.80, 0.30), Math.max(d * 0.8, 0) * (1 - k));
          pole.set(0.6, -1, -0.2);
        } else { // あいた手。ふだんは「こっちだ」と さそい、負けたら ふる
          tip.set(-0.80, 1.02 + 0.03 * Math.sin(t * 3), 0.36 + 0.05 * along);
          tip.lerp(p.set(-0.88, 1.24, 0.24), Math.max(st.roar, st.up)).lerp(p.set(-0.55, 1.05, 0.56), fling).lerp(p.set(-0.80, 0.72, 0.22), d * (1 - k)).lerp(p.set(-0.84 + 0.05 * Math.sin(t * 9), 1.30, 0.22), k);
          pole.set(-0.6, -1, -0.2);
        }
        reach(a.one, a.two, q.copy(hip).sub(inBody), tip.sub(inBody), pole, 0.27, 0.27);
      } else { // 下の うでは 腰に当てる
        hip.set(s * 0.47, 0.76, 0.12);
        tip.set(s * 0.50, 0.545 + 0.02 * along, 0.33 + 0.03 * along);
        reach(a.one, a.two, q.copy(hip).sub(inBody), tip.sub(inBody), pole.set(s, 0.1, -0.35), 0.232, 0.232);
      }
      a.hand.position.copy(tip);
      if (a.top && s > 0) a.hand.rotation.set(0.10 + 0.9 * toss - 0.25 * st.up, 0, -0.16 - 0.12 * st.up - 0.5 * d * (1 - k) + 0.03 * Math.sin(t * 2.4));
      else if (a.top) a.hand.rotation.set(0.15 - 0.2 * k + 0.9 * fling, 0.3, mix(0.40 + 0.10 * Math.sin(t * 3), 0.30 * Math.sin(t * 9), k) + 0.9 * d * (1 - k));
      else a.hand.rotation.set(0, s * 0.9, s * 1.25);
    }
    scepter.rotation.y = 0.3;

    // せなかの羽。ひらくと、ホログラムの羽が のびる
    const flap = st.open * Math.sin(t * 21) * 0.10;
    for (const [s, name] of SIDES) bones[`Shell${name}`].rotation.set(0.20 * st.open, s * 0.42 * st.open, s * (0.86 * st.open + 0.03 * hurt));
    for (const { p: w, s } of wings) {
      const grow = smooth(st.open, 0.12, 0.9);
      w.visible = grow > 0.01;
      w.scale.set(s * mix(0.2, 1.08, grow), mix(0.2, 1.08, grow), 1);
      w.rotation.set(0, s * (0.18 + flap * 2.2), s * (0.10 + flap));
    }
    wing.uTime.value = t;
    wing.uPower.value = Math.min(1, st.open * 1.5) * (1 - 0.55 * stuck);

    // 顔
    for (const [s, name] of SIDES) {
      const blink = open < 0.1 && Math.sin(t * 0.9) > 0.997 ? 1 : 0;
      bones[`Lid${name}`].rotation.set(mix(mix(face.lid[0], -1.25, open), 0.5, blink), 0, s * face.lid[1] * (1 - open));
      const brow = bones[`Brow${name}`];
      brow.rotation.z = s * mix(face.brow[0], -0.25, open);
      brow.position.y = brow.userData.rest.y - mix(face.brow[1], -0.05, open);
      const clack = Math.max(st.up, st.roar * (0.5 + 0.5 * Math.sin(t * 11)), hurt, d * 0.5) * (1 - k) + 0.12 * Math.sin(t * 2.4);
      bones[`Jaw${name}`].rotation.set(0.10 * clack, s * 0.34 * clack, 0);
    }
    eyeUniforms.uEyeMood.value.set(k, Math.max(hurt * (1 - d), 0.3) * (1 - k) * (1 - d), d * (1 - k));
    eyeUniforms.uSpin.value = (t * 0.9) % 1;
    for (const f of feelers) {
      f.root.rotation.set(-0.20 + 0.10 * go * Math.sin(beat * 2) + 0.6 * tired, 0, -f.s * (0.62 + 0.05 * Math.sin(t * 2.1 + f.s) + 0.35 * tired));
      f.bones.forEach((b, j) => b.rotation.set(j ? 0.07 * Math.sin(t * 5 - j * 0.8) + 0.10 * tired + 0.05 * go * Math.sin(beat * 2 - j) : 0, 0, j ? -f.s * (0.16 + 0.04 * Math.sin(t * 3 - j * 0.7) + 0.14 * tired) : 0));
    }

    // 光の線と、おなかの画面
    wires.uTime.value = t;
    wires.uCut.value = k > 0.5 ? 0 : Math.round(stuck * 8);
    wires.uPower.value = mix(mix(1.15, 1.5, Math.max(st.roar, st.up)) * (hurt > 0.3 && Math.sin(t * 60) > 0 ? 0.25 : 1), 0.55, k);
    wires.uTint.value.setRGB(1, 1, 1).lerp(tint, k);
    const frame = Math.floor(t * 9);
    const weak = stuck > 0.45 && Math.sin(t * 2.6) > mix(0.6, -0.6, stuck); // だんだん「電池ぎれ」の印が多くなる
    const name = k > 0.5 ? 'smile' : stuck > 0.95 || weak ? 'empty' : st.up > 0.4 || st.toss > 0.2 ? 'mark' : Math.sin(t * 0.9) > 0.2 ? 'grin' : 'angry';
    const noise = k > 0.5 ? 0 : Math.min(1, stuck * 0.62 + hurt * 0.8) * (stuck > 0.95 ? 0.35 : 1);
    if (name === 'smile') screen.draw(name, '#9dffa0', '#0c3a30', 0, 0);
    else if (name === 'empty') screen.draw(name, Math.sin(t * 7) > -0.4 ? '#ff5a4e' : '#7a2230', '#1c0f2a', noise, frame);
    else screen.draw(name, name === 'mark' ? '#ff4f6e' : '#5dffe6', name === 'mark' ? '#3a0c2c' : '#07303a', noise, frame);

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
  surface: { Leather: 'shell', Steel: 'metal', Gold: 'metal' },
  sway: 0.9,
  bones,
  glow: 0x5a3cc8,
  eye: { r: 0.160, tilt: 0.087, glint: '0.13' },
  drops: {
    bar: { make: thing('Cable', ['Leather', 'Shiny', 'Gold', 'Steel']), from: [2.6, 2.4] },
    low: { make: thing('Laser', ['Leather', 'Gold', 'Steel']), from: [-2.6, 3.2] },
    wall: { make: thing('Window', ['Shiny', 'Leather'], (o, clock) => { o.rotation.z = 0.012 * Math.sin(clock * 3); }), from: [2.4, 2.6] },
  },
  rig,
};
