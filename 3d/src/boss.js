// ボス。なめらかな短い毛と、仕立てた布で作った、大きな子の見た目と動き。ゲームのルールは知らない。
//
// 形は blender/build_boss_<世界>.py が作る boss_<世界>.glb に入っている。部品は骨ごとに分かれていて、ここで骨につなぐ。
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { toyKit } from './mikuchan.js';

const URLS = { gotanda: new URL('./models/boss_gotanda.glb', import.meta.url).href };

/** 骨 → 親 */
const BONES = {
  Body: null, Tie: 'Body', Head: 'Body', Jaw: 'Head',
  BrowL: 'Head', BrowR: 'Head', LidL: 'Head', LidR: 'Head',
  ArmL: 'Body', ForeL: 'ArmL', HandL: 'ForeL', Papers: 'HandL',
  ArmR: 'Body', ForeR: 'ArmR', HandR: 'ForeR', Stamp: 'HandR',
  Tail1: 'Body', Tail2: 'Tail1', Tail3: 'Tail2', Tail4: 'Tail3',
  FootL: null, FootR: null,
};
/** 目玉のふちに うつる、顔の色 */
const GLOW = { gotanda: 0xf0953a };
/** 目玉の場所と大きさ (Blender の側の EYE_AT・EYE_R と同じ)。glint: 窓の光の高さ (まぶたに切られない所) */
const EYES = { gotanda: { x: 0.205, y: 1.585, z: 0.395, r: 0.155, tilt: 0.087, glint: '0.13' } };
/** いつもの顔。敵なので、どの子も悪そうな目つきにする。lid: まぶたの [開き, つり上がり]、brow: まゆの [つり上がり, 下げる高さ]、pupil: 黒目の小ささ (0〜1) */
const FACES = { gotanda: { lid: [-0.44, 0.36], brow: [0.40, 0.030], pupil: 0.30 } };

const loaded = {};
const loading = {};
let shared = null; // 全部のボスで使い回す材質

export const hasBoss = (id) => id in URLS;
export const bossReady = (id) => id in loaded;
/** loadMikuchan() のあとで呼ぶ。姿のないボスなら、何もしない */
export function loadBoss(id) {
  if (!hasBoss(id)) return Promise.resolve();
  loading[id] ??= new GLTFLoader().loadAsync(URLS[id]).then(({ scene }) => {
    const parts = [];
    const pivots = {};
    let cloth;
    scene.updateMatrixWorld(true);
    scene.traverse((o) => {
      if (o.name.startsWith('Pivot_')) pivots[o.name.slice(6)] = o.position.clone();
      else if (o.isMesh) {
        const [bone, kind] = o.name.split('_');
        parts.push({ bone, kind, geo: o.geometry });
        if (kind === 'Cloth') cloth = o.material;
      }
    });
    for (const t of [cloth.map, cloth.normalMap]) Object.assign(t, { colorSpace: THREE.NoColorSpace, anisotropy: 4 });
    loaded[id] = { parts, pivots, weave: cloth, cloth: null, eyes: null };
  }).catch((err) => { delete loading[id]; throw err; });
  return loading[id];
}

/** ボスが落とす物 → { 部品, 大きさ }。手に持っている物と同じ形を、大きくして道に置く */
const DROPS = { gotanda: { low: { bone: 'Papers', size: 3.3 }, wall: { bone: 'Stamp', size: 4.5 } } };
export const hasDrop = (id, kind) => bossReady(id) && Boolean(DROPS[id]?.[kind]);
export function createDrop(id, kind) {
  const { bone, size } = DROPS[id][kind];
  const root = new THREE.Group();
  const box = new THREE.Box3();
  for (const part of loaded[id].parts.filter((p) => p.bone === bone)) {
    part.geo.computeBoundingBox();
    box.union(part.geo.boundingBox);
    const m = new THREE.Mesh(part.geo, shared[part.kind]);
    m.castShadow = m.receiveShadow = true;
    root.add(m);
  }
  for (const m of root.children) {
    m.scale.setScalar(size);
    m.position.set(-(box.min.x + box.max.x) / 2, -box.min.y, -(box.min.z + box.max.z) / 2).multiplyScalar(size);
  }
  return { root, update() {} };
}

const near = (from, to, rate, dt) => from + (to - from) * (1 - Math.exp(-rate * dt));
const mix = (a, b, t) => a + (b - a) * t;
const REST = { ArmR: [0, -0.3, 0.55], ForeR: [-0.3, 0, 0.95], HandR: [-0.02, 0.98, -1.09], ArmL: [-0.3, 0.15, -0.1], ForeL: [-0.75, 0.25, 0], HandL: [1, 0, 0] };
const UP = { ArmR: [-0.2, -0.35, 1.55], ForeR: [-0.2, 0, 0.55], HandR: [0.93, 0.58, -2.11] }; // はんこを振り上げる
const DOWN = { ArmR: [0, -1.05, 0.1], ForeR: [0, 0, 0.1], HandR: [-0.3, 0, 0] }; // ドン。印を下へ向けて押す
const TOSS = { ArmL: [-1.7, 0.1, -0.5], ForeL: [-0.6, 0.1, 0], HandL: [0.5, 0, 0] }; // 書類をほうり上げる
const WAVE = { ArmL: [0, 0, -1.25], ForeL: [0, 0, -0.55], HandL: [0, 0, 0] }; // 書類をしまって、あいた手をふる

export function createBoss(id) {
  const kit = toyKit();
  const data = loaded[id];
  const root = new THREE.Group();
  root.name = 'Boss';
  const bones = {};
  for (const [name, parent] of Object.entries(BONES)) {
    const at = data.pivots[name];
    const b = bones[name] = new THREE.Group();
    b.name = name;
    b.position.copy(at);
    if (parent) b.position.sub(data.pivots[parent]);
    b.userData.rest = b.position.clone();
    (parent ? bones[parent] : root).add(b);
  }
  const plain = (name, params) => kit.finish(new THREE.MeshStandardMaterial({ vertexColors: true, ...params }), `boss-${name}`);
  shared ??= {
    Felt: kit.felt,
    Shiny: plain('shiny', { roughness: 0.32, metalness: 0.02 }),
    Gold: plain('gold', { roughness: 0.26, metalness: 0.6, emissive: 0x7a4c00, emissiveIntensity: 0.35 }), // 映る物の少ない夜でも金色に見えるように
    Leather: plain('leather', { roughness: 0.22, metalness: 0.05 }),
    Pelt: kit.pelt(),
  };
  data.cloth ??= kit.cloth(data.weave.map, data.weave.normalMap);
  for (const { bone, kind, geo } of data.parts) {
    const m = new THREE.Mesh(geo, kind === 'Cloth' ? data.cloth : shared[kind]);
    m.position.copy(data.pivots[bone]).negate();
    m.castShadow = m.receiveShadow = true;
    bones[bone].add(m);
  }

  // 目玉は、みくちゃんと同じ作り
  const eye = EYES[id];
  if (!data.eyes) {
    data.eyes = kit.eyeGeo.clone();
    const { position: p, uv } = data.eyes.attributes;
    const k = eye.r / kit.eyeAt.r;
    for (let i = 0; i < p.count; i++) {
      const side = uv.getX(i) < 0.5 ? -1 : 1;
      p.setXYZ(i, side * eye.x + (p.getX(i) - side * kit.eyeAt.x) * k, eye.y + (p.getY(i) - kit.eyeAt.y) * k, eye.z + (p.getZ(i) - kit.eyeAt.z) * k);
    }
    data.eyes.computeBoundingSphere();
  }
  const eyeUniforms = {
    uPupil: { value: new THREE.Vector4(0.05, -0.06, -0.05, -0.06) }, uEyeMood: { value: new THREE.Vector3() }, uSpin: { value: 0 },
    uEyeScale: { value: new THREE.Vector3(1, 1, 1) }, uBounce: { value: new THREE.Color(GLOW[id]) },
  };
  const eyeMaterial = kit.eye(eyeUniforms, eye);
  const eyes = new THREE.Mesh(data.eyes, eyeMaterial);
  eyes.position.copy(data.pivots.Head).negate();
  bones.Head.add(eyes);

  const face = FACES[id];
  const st = { time: 0, phase: 0, air: 0, roar: 0, run: 0, up: 0, down: 0, toss: 0, hurt: 0, dizzy: 0, kind: 0 };
  /** 骨を、from から to へ k だけ動かす */
  const lean = (to, k) => { for (const [name, r] of Object.entries(to)) { const e = bones[name].rotation; e.set(mix(e.x, r[0], k), mix(e.y, r[1], k), mix(e.z, r[2], k)); } };

  /**
   * pose: walk: 前へ歩く速さ (m/秒。ボスの大きさで) / air: うしろへ はねて浮いている 0〜1 / roar: 近づいて おどす 0〜1
   *        raise: はんこを振り上げる 0〜1 / slam: いま押した / throwing: いま書類を投げた
   *       hurt: いま当たった 0〜1 / dizzy: 目を回している / kind: 負けて、いい子になった
   */
  function act(dt, { walk = 0, air = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false }) {
    st.time += dt;
    const t = st.time;
    st.run = near(st.run, Math.min(1, Math.abs(walk) / 1.5), 10, dt);
    st.phase += walk * dt * 2.5; // 1 歩で 約 1.25 m
    st.air = near(st.air, air, 18, dt);
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 14, dt);
    st.down = slam ? 1 : Math.max(0, st.down - dt * 2.6);
    st.toss = throwing ? 1 : Math.max(0, st.toss - dt * 2.6);
    st.hurt = hurt;
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    const { run, dizzy: d, kind: k } = st;
    const step = Math.sin(st.phase); // 右足が上がっているとき +
    const breath = Math.sin(t * 2.2);

    lean(REST, 1);
    lean(UP, st.up);
    lean(DOWN, Math.sin(Math.min(1, st.down * 1.25) * Math.PI / 2) * (st.down > 0 ? 1 : 0));
    lean(TOSS, Math.sin(st.toss * Math.PI) ** 0.7 || 0);
    if (k > 0.01) {
      lean(WAVE, k);
      bones.ForeL.rotation.z += k * 0.40 * Math.sin(t * 10);
    }
    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      bones[`Arm${name}`].rotation.z += s * (0.05 * run * step + 0.55 * d * (1 - k) * Math.sin(t * 7 + s)) - s * 0.5 * d * (1 - k);
      const foot = bones[`Foot${name}`];
      foot.rotation.x = run * 0.55 * s * Math.cos(st.phase) - st.air * (0.45 + 0.12 * s); // はねているときは、足を前へ なげだす
      foot.position.y = foot.userData.rest.y + run * 0.13 * Math.max(0, s * step) + st.air * 0.05;
      bones[`Arm${name}`].rotation.z += s * (0.30 * st.air + 0.45 * st.roar);
      // 目つき: いつもは悪い顔。目を回す・びっくりで開き、負けたらにっこり
      const open = Math.max(d, k, st.hurt);
      const blink = open < 0.1 && Math.sin(t * 0.9) > 0.997 ? 1 : 0;
      bones[`Lid${name}`].rotation.set(mix(mix(face.lid[0], -1.25, open), 0.5, blink), 0, s * face.lid[1] * (1 - open));
      const brow = bones[`Brow${name}`];
      brow.rotation.z = s * mix(face.brow[0], -0.25, open);
      brow.position.y = brow.userData.rest.y - mix(face.brow[1], -0.05, open);
    }
    eyeUniforms.uEyeMood.value.set(k, Math.max(st.hurt * (1 - d), face.pupil) * (1 - k) * (1 - d), d * (1 - k));
    eyeUniforms.uSpin.value = (t * 0.9) % 1;

    const { Body, Head, Jaw, Tie, Papers, Stamp } = bones;
    Body.position.y = Body.userData.rest.y + run * 0.06 * Math.abs(step) + 0.008 * breath;
    Body.rotation.set(-0.10 * st.up - 0.12 * st.air + 0.20 * st.roar + 0.30 * Math.min(1, st.down * 1.2) - 0.3 * st.hurt, 0.05 * run * step, -0.09 * run * step + 0.12 * d * (1 - run * 0.5) * Math.sin(t * 3.4));
    Head.rotation.set(0.04 * breath - 0.12 * st.up + 0.10 * st.down - 0.25 * st.hurt, 0, -0.05 * run * step + 0.20 * d * (1 - k) * Math.sin(t * 3.4 + 0.8) + 0.10 * k * Math.sin(t * 5));
    Jaw.position.y = Jaw.userData.rest.y - 0.035 * Math.max(st.up, st.hurt, d * 0.8, st.roar * 1.3);
    Tie.rotation.set(-0.10 * Math.abs(run * step) - 0.25 * st.hurt, 0, 0.06 * Math.sin(t * 4.5));
    Papers.rotation.z = 0.05 * Math.sin(t * 6);
    Papers.scale.setScalar(st.toss > 0.45 || k > 0.1 ? 0.001 : 1); // 投げたら、つぎの山を持ちなおす
    Stamp.scale.setScalar(mix(1, 0.001, k)); // 負けたら、しまう
    for (let i = 1; i <= 4; i++) bones[`Tail${i}`].rotation.set(0, 0.16 * Math.sin(t * 3 - i * 0.7), (0.10 + 0.06 * run) * Math.sin(t * 3.6 - i * 0.8));
  }

  act(0, {});
  return {
    root, bones, eyes: eyeUniforms,
    update: (dt, pose = {}) => act(dt, pose),
    dispose() {
      root.removeFromParent();
      kit.drop(eyeMaterial);
    },
  };
}
