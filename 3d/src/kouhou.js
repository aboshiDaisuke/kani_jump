// 広報ちゃん (みくちゃんの飼い主) の見た目と動き。お話の場面にだけ出てくる。いつ何をするかは scenes.js が決める。
//
// 形と骨は blender/rig_kouhou.py が作る kouhou.glb、表情は art/kouhou_face.py が作る kouhou_face.webp。
// 表情は 3D の顔の上に、目と口の絵を重ねて切りかえる。
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { liteLight } from './world/lite.js';

const MODEL_URL = new URL('./models/kouhou.glb', import.meta.url).href;
const FACE_URL = new URL('./models/kouhou_face.webp', import.meta.url).href;
const HEIGHT = 1.75; // モデル (身長 1.5) を何倍で置くか。しゃがむと、みくちゃんと目が合う

// 表情の絵の並び (art/kouhou_face.py と同じ)
const EYES = ['normal', 'blink', 'happy', 'surprised', 'worried'];
const MOUTHS = ['smile', 'open', 'talk', 'round', 'worried'];
const FACE = { w: 2000, h: 1800, eyes: [330, 530, 1310, 610], mouth: [800, 1285, 370, 190], eyeCell: [786, 366], mouthCell: [222, 114], sheet: [1572, 1098] };
const MOODS = {
  normal: ['normal', 'smile'], happy: ['happy', 'open'], gentle: ['normal', 'open'], tender: ['happy', 'smile'],
  surprised: ['surprised', 'round'], worried: ['worried', 'worried'],
};

/**
 * ポーズ。骨: [前へ倒す, 向きを変える, 横へ倒す] (度)。モデルの正面は +z。
 * X の + は、体なら前かがみ・ひざなら曲げる向き、腕と太ももは - で前へ上がる。Z の + は、左腕 (x の + 側) が上がる向き
 */
const both = (pose) => Object.fromEntries(Object.entries(pose).flatMap(([k, [x, y, z]]) => (k.endsWith('*') ? [[`${k.slice(0, -1)}L`, [x, y, z]], [`${k.slice(0, -1)}R`, [x, -y, -z]]] : [[k, [x, y, z]]])));
const LOW = { hips: [12, 0, 0], spine: [12, 0, 0], 'thigh*': [-92, 0, 0], 'shin*': [118, 0, 0], 'foot*': [-38, 0, 0] };
const POSES = {
  stand: both({ 'arm*': [0, 0, -17], 'forearm*': [-8, 0, 0] }),
  wave: { ...both({ 'arm*': [0, 0, -17], 'forearm*': [-8, 0, 0] }), armR: [0, 0, -92], forearmR: [0, 0, -38], head: [0, 0, -5] },
  ask: both({ ...LOW, 'arm*': [-52, 0, -12], 'forearm*': [-42, -18, 0], head: [-16, 0, 0] }),
  open: both({ ...LOW, spine: [6, 0, 0], 'arm*': [-58, 0, 22], 'forearm*': [-14, 0, 0], head: [-14, 0, 0] }),
  hug: both({ ...LOW, hips: [16, 0, 0], spine: [18, 0, 0], 'thigh*': [-96, 0, 0], 'arm*': [-62, -14, 4], 'forearm*': [-22, -48, 0], head: [-22, 0, 0] }),
};

const RAD = Math.PI / 180;
const approach = (from, to, rate, dt) => from + (to - from) * (1 - Math.exp(-rate * dt));

let source = null;
let loading = null;
export function loadKouhou() {
  loading ??= Promise.all([new GLTFLoader().loadAsync(MODEL_URL), new THREE.TextureLoader().loadAsync(FACE_URL)])
    .then(([gltf, face]) => {
      face.colorSpace = THREE.SRGBColorSpace;
      face.flipY = false;
      face.anisotropy = 4;
      source = { scene: gltf.scene, face };
    })
    .catch((err) => { loading = null; throw err; });
  return loading;
}

/** 目と口の絵を、顔の色の上に重ねる材質 */
function makeMaterial(map, uniforms, isLite) {
  const m = new THREE.MeshStandardMaterial({ map, roughness: 0.72, metalness: 0 });
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec2 face;\nvarying vec2 vFace;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvFace = face;');
    const v = (a) => `vec2( ${a.map((n) => n.toFixed(1)).join(', ')} )`;
    const patch = (box, cell, at) => `{
      vec2 p = ( vFace * ${v([FACE.w, FACE.h])} - ${v(box.slice(0, 2))} ) / ${v(box.slice(2))};
      vec4 c = texture2D( uFace, ( ${at} + p * ${v(cell)} ) / ${v(FACE.sheet)} );
      vec2 inside = step( vec2( 0.0 ), p ) * step( p, vec2( 1.0 ) );
      diffuseColor.rgb = mix( diffuseColor.rgb, c.rgb, c.a * inside.x * inside.y );
    }`;
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vFace;\nuniform sampler2D uFace;\nuniform vec2 uEyeAt, uMouthAt;')
      .replace('#include <map_fragment>', `#include <map_fragment>\n${patch(FACE.eyes, FACE.eyeCell, 'uEyeAt')}\n${patch(FACE.mouth, FACE.mouthCell, 'uMouthAt')}`);
    // 逆光でも顔が沈まないよう、少しだけ自分の色で光らせる
    shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * 0.2;');
    if (isLite()) liteLight(shader);
  };
  m.customProgramCacheKey = () => `kouhou${isLite() ? '-lite' : ''}`;
  return m;
}

export function createKouhou({ quality = 'high' } = {}) {
  let lite = quality === 'lite';
  const root = new THREE.Group();
  root.name = 'Kouhou';
  root.visible = false;
  const model = source.scene;
  model.scale.setScalar(HEIGHT);
  root.add(model);

  const uniforms = { uFace: { value: source.face }, uEyeAt: { value: new THREE.Vector2() }, uMouthAt: { value: new THREE.Vector2() } };
  let material = null;
  const bones = {};
  model.updateMatrixWorld(true);
  const toModel = new THREE.Quaternion();
  model.getWorldQuaternion(toModel).invert();
  model.traverse((o) => {
    if (o.isBone) {
      const world = o.getWorldQuaternion(new THREE.Quaternion()).premultiply(toModel);
      bones[o.name.replace('.', '')] = { o, rest: o.quaternion.clone(), world, back: world.clone().invert(), now: new THREE.Vector3() };
    }
    if (!o.isMesh) return;
    o.geometry.setAttribute('face', o.geometry.attributes.uv1);
    o.geometry.deleteAttribute('uv1');
    material = makeMaterial(o.material.map, uniforms, () => lite);
    o.material = material;
    o.castShadow = o.receiveShadow = true;
    o.frustumCulled = false; // しゃがむと、もとの形の範囲からはみ出す
  });
  const ankle = new THREE.Vector3();
  const footHeight = () => Math.min(...['footL', 'footR'].map((k) => root.worldToLocal(bones[k].o.getWorldPosition(ankle)).y));
  const sole = footHeight();

  const euler = new THREE.Euler();
  const q = new THREE.Quaternion();
  const goal = new THREE.Vector3();
  let time = 0;
  let steps = 0; // 歩いた歩数 (ラジアン)

  function showFace(mood, talking) {
    const [eye, mouth] = MOODS[mood] ?? MOODS.normal;
    const shut = (eye === 'normal' || eye === 'worried') && time % 3.4 > 3.28;
    const e = EYES.indexOf(shut ? 'blink' : eye);
    const flap = ['talk', 'open', 'smile', 'talk', 'round', 'smile'][Math.floor(time * 8.5) % 6];
    const m = MOUTHS.indexOf(talking ? flap : mouth);
    const [ew, eh] = FACE.eyeCell;
    const [mw, mh] = FACE.mouthCell;
    uniforms.uEyeAt.value.set((e % 2) * ew, Math.floor(e / 2) * eh);
    uniforms.uMouthAt.value.set(ew + (m % 3) * mw, 2 * eh + Math.floor(m / 3) * mh);
  }

  return {
    root,
    setQuality(next) {
      const was = lite;
      lite = next === 'lite';
      if (was !== lite) material.needsUpdate = true;
    },
    /**
     * to: { x, z, turn 体の向き (0 = カメラの方), pose, mood, talking, walk 0..1, look 顔だけ横へ向ける (ラジアン), nod 顔を下へ (度) }
     * snap: カットの頭。前のポーズからつなげず、すぐその形にする
     */
    update(dt, to, snap = false) {
      root.visible = Boolean(to);
      if (!to) return;
      if (snap) time = 0.4;
      time += dt;
      const { x, z, turn = 0, pose = 'stand', mood = 'normal', talking = false, walk = 0, look = 0, nod = 0 } = to;
      root.position.set(x, 0, z);
      root.rotation.y = turn;
      steps += dt * 9.5 * walk;
      const s = Math.sin(steps) * walk;
      const breath = Math.sin(time * 2.1);
      for (const [name, b] of Object.entries(bones)) {
        goal.fromArray(POSES[pose][name] ?? [0, 0, 0]);
        const side = name.endsWith('L') ? 1 : -1;
        if (name === 'head') { goal.y += look / RAD; goal.x += nod; }
        if (walk) {
          if (name.startsWith('thigh')) goal.x -= 20 * s * side;
          if (name.startsWith('shin')) goal.x += walk * 6 + 20 * Math.max(0, -s * side);
          if (name.startsWith('arm')) goal.x += 20 * s * side;
        }
        if (snap) b.now.copy(goal);
        else for (const k of ['x', 'y', 'z']) b.now[k] = approach(b.now[k], goal[k], walk ? 16 : 7, dt);
        euler.set(b.now.x, b.now.y, b.now.z);
        // 息・手ふり・髪のゆれは、なめらかにつなぐ値の上から足す
        if (name === 'chest') euler.x += breath * 0.8;
        if (name === 'head') { euler.z += Math.sin(time * 1.3) * 1.2; if (talking) euler.x += Math.sin(time * 7) * 1.6; }
        if (name === 'forearmR' && pose === 'wave') euler.z += Math.sin(time * 9) * 17;
        if (name.startsWith('hair')) { euler.x += Math.sin(time * 2.6 + side) * 2 + walk * Math.sin(steps * 2) * 4; euler.z += Math.sin(time * 2.2) * 1.5; }
        euler.set(euler.x * RAD, euler.y * RAD, euler.z * RAD);
        b.o.quaternion.copy(b.rest).multiply(q.copy(b.back).multiply(new THREE.Quaternion().setFromEuler(euler)).multiply(b.world));
      }
      showFace(mood, talking);
      model.position.y = 0; // 足が地面につく高さへ
      root.updateMatrixWorld(true);
      model.position.y = sole - footHeight();
    },
  };
}
