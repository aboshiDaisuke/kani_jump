// ボス。みくちゃんと同じ毛糸とフェルトで作った、大きな子の見た目と動き。ゲームのルールは知らない。
//
// 形は blender/build_boss_<世界>.py が作る boss_<世界>.glb に入っている。部品は骨ごとに分かれていて、ここで骨につなぐ。
// 毛は 1 回の描画でまとめて描く (骨の番号を 1 本ごとに持つ)。
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { yarnKit } from './mikuchan.js';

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
const FUR_BONES = ['Head', 'BrowL', 'BrowR', 'HandL', 'HandR', 'Tail1', 'Tail2', 'Tail3', 'Tail4']; // Blender の側と同じ順
/** 毛の色。すきま・中ほど・毛先 (sRGB)。Blender の側の番号の順 */
const COATS = {
  gotanda: [[0xb8560c, 0xf0953a, 0xffcf8c], [0x4a1a06, 0x8c3f10, 0xc27235], [0xb9a894, 0xefe5d6, 0xfffaf0], [0x1c0c06, 0x4a2412, 0x855032]],
};
/** 目玉の場所と大きさ (Blender の側の EYE_AT・EYE_R と同じ) */
const EYES = { gotanda: { x: 0.205, y: 1.585, z: 0.395, r: 0.155, tilt: 0.087 } };
/** いつもの顔。敵なので、どの子も悪そうな目つきにする。lid: まぶたの [開き, つり上がり]、brow: まゆの [つり上がり, 下げる高さ]、pupil: 黒目の小ささ (0〜1) */
const FACES = { gotanda: { lid: [-0.44, 0.36], brow: [0.40, 0.030], pupil: 0.30 } };
const QUALITY = {
  high: { tuft: 'high', tufts: 1, wisps: 1, width: 1 },
  low: { tuft: 'low', tufts: 0.36, wisps: 0.3, width: 1.6 },
  lite: { tuft: 'low', tufts: 0.22, wisps: 0, width: 2 },
};

const FUZZY = new Set(['Body', 'Head', 'Tie', 'LidL', 'LidR']); // フェルトのふちに毛羽を出す骨

const loaded = {};
const loading = {};
let shared = null; // 全部のボスで使い回す材質

export const hasBoss = (id) => id in URLS;
export const bossReady = (id) => id in loaded;
/** loadMikuchan() のあとで呼ぶ */
export function loadBoss(id) {
  loading[id] ??= new GLTFLoader().loadAsync(URLS[id]).then(({ scene }) => {
    const parts = [];
    const pivots = {};
    let roots;
    let knit;
    scene.updateMatrixWorld(true);
    scene.traverse((o) => {
      if (o.name === 'Roots') roots = o.geometry;
      else if (o.name.startsWith('Pivot_')) pivots[o.name.slice(6)] = o.position.clone();
      else if (o.isMesh) {
        const [bone, kind] = o.name.split('_');
        parts.push({ bone, kind, geo: o.geometry });
        if (kind === 'Knit') knit = o.material;
      }
    });
    for (const t of [knit.map, knit.normalMap]) Object.assign(t, { colorSpace: THREE.NoColorSpace, anisotropy: 4 });
    const look = roots.attributes._look.array;
    let wispFrom = 0;
    while (wispFrom * 3 < look.length && look[wispFrom * 3 + 2] < 0.5) wispFrom++; // 表は毛束が先、糸くずが後
    loaded[id] = { parts, pivots, roots, knit, wispFrom, fur: {}, eyes: null };
  }).catch((err) => { delete loading[id]; throw err; });
  return loading[id];
}

export function createBoss(id, { quality = 'high' } = {}) {
  const kit = yarnKit();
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
    fuzz: kit.feltFuzz(),
  };
  data.cloth ??= kit.cloth(data.knit.map, data.knit.normalMap);
  const fluffs = []; // 布のふちの毛羽。いちばんきれいな画質だけ
  for (const { bone, kind, geo } of data.parts) {
    const m = new THREE.Mesh(geo, kind === 'Knit' ? data.cloth : shared[kind]);
    m.position.copy(data.pivots[bone]).negate();
    m.castShadow = m.receiveShadow = true;
    bones[bone].add(m);
    if (kind !== 'Knit' && (kind !== 'Felt' || !FUZZY.has(bone))) continue;
    const f = new THREE.Mesh(geo, shared.fuzz);
    f.position.copy(m.position);
    f.receiveShadow = true;
    bones[bone].add(f);
    fluffs.push(f);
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
    uEyeScale: { value: new THREE.Vector3(1, 1, 1) }, uBounce: { value: new THREE.Color(COATS[id][0][1]) },
  };
  const eyeMaterial = kit.eye(eyeUniforms, eye);
  const eyes = new THREE.Mesh(data.eyes, eyeMaterial);
  eyes.position.copy(data.pivots.Head).negate();
  bones.Head.add(eyes);

  const uniforms = {
    uBones: { value: FUR_BONES.map(() => new THREE.Matrix4()) },
    uCoat: { value: COATS[id].flat().map((c) => new THREE.Color(c)) },
    uSway: { value: new THREE.Vector3() }, uTime: { value: 0 }, uWidth: { value: 1 }, uFloor: { value: 0 },
    uHatA: { value: new THREE.Vector3() }, uHatB: { value: new THREE.Vector3() },
  };
  const [coat, frizz] = [false, true].map((fuzz) => kit.coat(uniforms, fuzz, FUR_BONES.length));
  const [fur, wisps] = [coat, frizz].map((m) => {
    const f = new THREE.Mesh(new THREE.BufferGeometry(), m);
    f.receiveShadow = true;
    f.frustumCulled = false;
    root.add(f);
    return f;
  });
  fur.renderOrder = kit.order;

  function setQuality(q) {
    const set = QUALITY[q] ?? QUALITY.high;
    const total = data.roots.attributes.position.count;
    data.fur[q] ??= [
      kit.plant(data.roots, set.tuft, 0, Math.round(data.wispFrom * set.tufts)),
      kit.plant(data.roots, set.tuft, data.wispFrom, Math.round((total - data.wispFrom) * set.wisps)),
    ];
    [fur.geometry, wisps.geometry] = data.fur[q];
    wisps.visible = set.wisps > 0;
    for (const f of fluffs) f.visible = q === 'high';
    uniforms.uWidth.value = set.width;
  }

  const inverse = new THREE.Matrix4();
  const back = new THREE.Matrix4();
  /** 骨の今の場所を、毛に伝える */
  function comb() {
    root.updateMatrixWorld(true);
    inverse.copy(root.matrixWorld).invert();
    FUR_BONES.forEach((name, i) => {
      const p = data.pivots[name];
      uniforms.uBones.value[i].multiplyMatrices(inverse, bones[name].matrixWorld).multiply(back.makeTranslation(-p.x, -p.y, -p.z));
    });
  }

  const face = FACES[id];
  for (const [side, s] of [['L', -1], ['R', 1]]) {
    bones[`Lid${side}`].rotation.set(face.lid[0], 0, s * face.lid[1]);
    bones[`Brow${side}`].rotation.z = s * face.brow[0];
    bones[`Brow${side}`].position.y -= face.brow[1];
  }
  eyeUniforms.uEyeMood.value.y = face.pupil;

  setQuality(quality);
  comb();
  return {
    root, bones, eyes: eyeUniforms, setQuality,
    update(dt, pose = {}) {
      uniforms.uTime.value += dt;
      for (const [name, r] of Object.entries(pose)) bones[name].rotation.set(...r);
      comb();
    },
    dispose() {
      root.removeFromParent();
      for (const m of [coat, frizz, eyeMaterial]) kit.drop(m);
    },
  };
}
