// ボス。大きな子の見た目と動き。表面の手ざわりは surface.js。ゲームのルールは知らない。
// 1 体ずつの骨・顔・動きは bosses/<世界>.js にある。
//
// 形は blender/build_boss_<世界>.py が作る boss_<世界>.glb に入っている。部品は骨ごとに分かれていて、ここで骨につなぐ。
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { toyKit } from './mikuchan.js';
import { addSurface } from './surface.js';

// 章の名前 → その章のボスの作り方。その章に来たときだけ読む
const FILES = import.meta.glob(['./bosses/*.js', '!./bosses/ease.js', '!./bosses/limb.js']);
const fileOf = (id) => FILES[`./bosses/${id}.js`];
const BOSSES = {}; // 読みおわった物

const loaded = {};
const loading = {};
let shared = null; // 全部のボスで使い回す材質

export const hasBoss = (id) => Boolean(fileOf(id));
export const bossReady = (id) => id in loaded;
/** loadMikuchan() のあとで呼ぶ。姿のないボスなら、何もしない */
export function loadBoss(id) {
  if (!hasBoss(id)) return Promise.resolve();
  loading[id] ??= fileOf(id)().then((file) => {
    BOSSES[id] = file.default;
    return new GLTFLoader().loadAsync(BOSSES[id].url);
  }).then(({ scene }) => {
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
    if (cloth) for (const t of [cloth.map, cloth.normalMap]) Object.assign(t, { colorSpace: THREE.NoColorSpace, anisotropy: 4 });
    loaded[id] = { parts, pivots, weave: cloth, cloth: null, eyes: null };
  }).catch((err) => { delete loading[id]; throw err; });
  return loading[id];
}

/** そのボスが道に出す物の種類 */
export const dropsOf = (id) => Object.keys(BOSSES[id]?.drops ?? {});
export const dropStyle = (id, kind) => BOSSES[id].drops[kind];
/** sway: 左右に ゆれる広さ (m)。shrink: 体力がなくなるころの大きさ。dim: はじめの暗さ (1 = ふつう)。当てるたびに明るくなる */
export const bossStyle = (id) => ({ sway: 0, shrink: 1, dim: 1, ...BOSSES[id] });
const geoOf = (id) => (bone) => loaded[id].parts.find((p) => p.bone === bone).geo;
const skins = {}; // 手ざわりつきの材質。同じ組み合わせは使い回す
/**
 * その部品の材質。ボスの表の surface に書いた手ざわりが付く。
 * surface: { 'Body_Leather': 'twill', Skin: ['coat', { size: 1.5 }] } … 部品の名前がなければ、材質の名前で引く
 */
function materialOf(id) {
  return (kind, bone) => {
    const { surface = {} } = BOSSES[id];
    const [name, set] = [surface[`${bone}_${kind}`] ?? surface[kind]].flat();
    if (!name) return (shared[kind] ??= plain(kind.toLowerCase(), looks[kind] ?? looks.Skin));
    return (skins[`${kind} ${name} ${JSON.stringify(set)}`] ??= plain(`${kind}-fine`, looks[kind] ?? looks.Skin, (m) => addSurface(m, name, set, toyKit().isLite)));
  };
}
// つやと色味。手ざわりを足すときも、ここから作る
const looks = {
  Shiny: { roughness: 0.32, metalness: 0.02 },
  Gold: { roughness: 0.26, metalness: 0.6, emissive: 0x7a4c00, emissiveIntensity: 0.35 }, // 映る物の少ない夜でも金色に見えるように
  Steel: { roughness: 0.30, metalness: 0.55 },
  Leather: { roughness: 0.22, metalness: 0.05 },
  Skin: { roughness: 0.40, metalness: 0 }, // ぬれた、つるんとした肌
};
const plain = (name, params, edit = (m) => m) => toyKit().finish(edit(new THREE.MeshStandardMaterial({ vertexColors: true, ...params })), `boss-${name}`);
export const hasDrop = (id, kind) => bossReady(id) && Boolean(BOSSES[id].drops[kind]);
export function createDrop(id, kind) {
  const { bone, size, make, roll } = BOSSES[id].drops[kind];
  const material = materialOf(id);
  if (make) return make({ geoOf: geoOf(id), material });
  const root = new THREE.Group();
  const box = new THREE.Box3();
  for (const part of loaded[id].parts.filter((p) => p.bone === bone)) {
    part.geo.computeBoundingBox();
    box.union(part.geo.boundingBox);
    const m = new THREE.Mesh(part.geo, material(part.kind, bone));
    m.castShadow = m.receiveShadow = true;
    root.add(m);
  }
  if (roll) { // 玉。まん中を軸に ころがる
    const ball = new THREE.Group().add(...root.children);
    ball.position.y = roll;
    root.add(ball);
    return { root, update(dt) { ball.rotation.x += dt * 9; } };
  }
  if (kind === 'token') { // 取る物。まん中を軸に まわる
    const spin = new THREE.Group().add(...root.children);
    for (const m of spin.children) {
      m.scale.setScalar(size);
      m.position.copy(box.getCenter(new THREE.Vector3())).multiplyScalar(-size);
    }
    root.add(spin);
    return { root, update(dt) { spin.rotation.y += dt * 2.6; } };
  }
  for (const m of root.children) {
    m.scale.setScalar(size);
    m.position.set(-(box.min.x + box.max.x) / 2, -box.min.y, -(box.min.z + box.max.z) / 2).multiplyScalar(size);
  }
  return { root, update() {} };
}

export function createBoss(id) {
  const kit = toyKit();
  const data = loaded[id];
  const def = BOSSES[id];
  const root = new THREE.Group();
  root.name = 'Boss';
  const bones = {};
  for (const [name, parent] of Object.entries(def.bones)) {
    const at = data.pivots[name];
    const b = bones[name] = new THREE.Group();
    b.name = name;
    b.position.copy(at);
    if (parent) b.position.sub(data.pivots[parent]);
    b.userData.rest = b.position.clone();
    (parent ? bones[parent] : root).add(b);
  }
  const material = materialOf(id);
  shared ??= { Felt: kit.felt, Pelt: kit.pelt(), ...Object.fromEntries(Object.entries(looks).map(([kind, look]) => [kind, plain(kind.toLowerCase(), look)])) };
  if (data.weave) data.cloth ??= kit.cloth(data.weave.map, data.weave.normalMap);
  const meshes = (name, to) => {
    for (const { kind, geo } of data.parts.filter((p) => p.bone === name)) {
      const m = new THREE.Mesh(geo, kind === 'Cloth' ? data.cloth : material(kind, name));
      m.position.copy(data.pivots[name] ?? new THREE.Vector3()).negate();
      m.castShadow = m.receiveShadow = true;
      to.add(m);
    }
    return to;
  };
  for (const name of Object.keys(def.bones)) meshes(name, bones[name]);

  // 目玉は、みくちゃんと同じ作り
  const eye = { ...data.pivots.LidR, ...def.eye };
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
    uEyeScale: { value: new THREE.Vector3(1, 1, 1) }, uBounce: { value: new THREE.Color(def.glow) },
  };
  const eyeMaterial = kit.eye(eyeUniforms, eye);
  const eyes = new THREE.Mesh(data.eyes, eyeMaterial);
  eyes.position.copy(data.pivots.Head).negate();
  bones.Head.add(eyes);

  const act = def.rig({ bones, eyeUniforms, geoOf: geoOf(id), material, piece: (name) => meshes(name, new THREE.Group()) });
  act(0, {});
  return {
    root, bones, eyes: eyeUniforms,
    update: (dt, pose = {}) => act(dt, pose),
    dispose() {
      root.removeFromParent();
      act.dispose?.();
      kit.drop(eyeMaterial);
    },
  };
}
