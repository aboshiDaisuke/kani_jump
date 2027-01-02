// 広報ちゃん (みくちゃんの飼い主) の見た目と動き。お話の場面にだけ出てくる。いつ何をするかは scenes.js が決める。
//
// 形と骨は blender/rig_kouhou.py が作る kouhou.glb、表情は art/kouhou_face.py が作る kouhou_face.webp。
// 表情は 3D の顔の上に、目と口の絵を重ねて切りかえる。
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { fetchGlb } from './glb.js';
import { liteLight } from './world/lite.js';

const MODEL_URL = new URL('./models/kouhou.glb', import.meta.url).href;
const FACE_URL = new URL('./models/kouhou_face.webp', import.meta.url).href;
const HEIGHT = 1.75; // モデル (身長 1.5) を何倍で置くか。しゃがむと、みくちゃんと目が合う

// 表情の絵の並び (art/kouhou_face.py と同じ)
const EYES = ['normal', 'blink', 'happy', 'surprised', 'worried'];
const MOUTHS = ['smile', 'open', 'talk', 'round', 'worried', 'grin'];
const FACE = { w: 2000, h: 1800, eyes: [330, 530, 1310, 610], mouth: [800, 1250, 370, 260], eyeCell: [786, 366], mouthCell: [222, 156], sheet: [1572, 1098] };
const MOODS = {
  normal: ['normal', 'smile'], happy: ['happy', 'open'], gentle: ['normal', 'open'], tender: ['happy', 'grin'],
  surprised: ['surprised', 'round'], worried: ['worried', 'worried'],
};

/**
 * ポーズ。骨: [前へ倒す, 向きを変える, 横へ倒す] (度)。モデルの正面は +z。
 * X の + は、体なら前かがみ・ひざなら曲げる向き、腕と太ももは - で前へ上がる。Z の + は、左腕 (x の + 側) が上がる向き
 */
const both = (pose) => Object.fromEntries(Object.entries(pose).flatMap(([k, [x, y, z]]) => (k.endsWith('*') ? [[`${k.slice(0, -1)}L`, [x, y, z]], [`${k.slice(0, -1)}R`, [x, -y, -z]]] : [[k, [x, y, z]]])));
const LOW = { hips: [12, 0, 0], spine: [12, 0, 0], 'thigh*': [-92, 0, -5], 'shin*': [118, 0, 0], 'foot*': [-38, 0, 0] };
const REST = both({ 'arm*': [0, 0, -17], 'forearm*': [-8, 0, 0], 'fingers*': [0, 0, -14] });
const POSES = {
  stand: REST,
  wave: { ...REST, head: [0, 0, -5] },
  ask: { ...REST, ...both({ ...LOW, head: [-16, 0, 0] }) },
  offer: { ...REST, ...both({ ...LOW, head: [-16, 0, 0] }) },
  open: { ...REST, ...both({ ...LOW, spine: [6, 0, 0], head: [-14, 0, 0] }) },
  hug: { ...REST, ...both({ ...LOW, hips: [16, 0, 0], spine: [18, 0, 0], 'thigh*': [-96, 0, 0], head: [-22, 0, 0] }) },
};

/**
 * 手の置き場所。腕の角度は、ここから逆に求める。L = 左手 (モデルの x の + 側)、R = 右手
 *   on: 'shoulder' 肩から / 'lap' 同じ側の太ももの上 / 'miku' みくちゃんの体の表面
 *   at: 手のひらの真ん中、tip: 指先の向き、palm: 手のひらの向き、elbow: ひじを張る向き。どれも、広報ちゃんから見た向き (x 左手側・y 上・z 前)
 *   swing: 手をふる幅 (ラジアン)。ひじから先をふり、手は少しおくれて ついてくる
 *   curl: 指を手のひらの方へ曲げる角度 (度)
 *   lap は、at = [外へのずれ, 太ももの芯からの高さ, 付け根 0 〜 ひざ 1]。手のひらは太ももの面、指先はひざの向き。over = ひざの丸みにそって、前へ回りこむ角度 (度)
 *   miku は、at = 体の真ん中から見て さわる所の向き、tip = 指先の向き (どちらも場面の中の向き)。手のひらは、体の表面にそわせる
 */
const lap = (side) => ({ on: 'lap', at: [0.01 * side, 0.095, 0.9], tip: [-0.05 * side, 0, 1], over: 30, curl: 40, elbow: [0.7 * side, -0.1, -1] });
const LAP = { L: lap(1), R: lap(-1) };
export const HANDS = {
  wave: { R: { on: 'shoulder', at: [-0.42, 0.5, 0.16], tip: [-0.12, 1, 0], palm: [0.1, 0, 1], elbow: [-1, -0.9, 0], swing: 0.3 } },
  ask: {
    R: { on: 'miku', at: [0.62, 0.5, 0.6], tip: [-1, 0.25, 0.3], elbow: [-0.4, -1, 0] },
    L: LAP.L,
  },
  offer: {
    R: LAP.R,
    L: { on: 'shoulder', at: [-0.04, -0.2, 0.56], tip: [-0.2, 0.1, 1], palm: [-0.25, 1, 0.1], curl: 12, elbow: [0.35, -1, 0] },
  },
  open: {
    R: { on: 'shoulder', at: [-0.32, -0.08, 0.54], tip: [-0.45, 0.15, 0.9], palm: [0.65, 0.7, 0.2], elbow: [-0.6, -1, 0] },
    L: { on: 'shoulder', at: [0.2, -0.12, 0.6], tip: [0.25, 0.15, 0.9], palm: [-0.65, 0.7, 0.2], elbow: [0.6, -1, 0] },
  },
  hug: {
    R: { on: 'miku', at: [0.37, 0.64, -0.67], tip: [-1, 0.1, 0], gap: 0.045, curl: 8, elbow: [-1, -0.5, 0] },
    L: { on: 'miku', at: [-0.03, 0.53, 0.85], tip: [-1, 0.1, 0], gap: 0.045, curl: 8, elbow: [1, -0.5, 0] },
  },
};

const FUR = 0.015; // さわった手のひらと、毛の下の体とのすきま (m)。毛に少しうまる

const RAD = Math.PI / 180;
const approach = (from, to, rate, dt) => from + (to - from) * (1 - Math.exp(-rate * dt));

let source = null;
let loading = null;
export function loadKouhou() {
  loading ??= Promise.all([fetchGlb(MODEL_URL).then((glb) => new GLTFLoader().parseAsync(glb, '')), new THREE.TextureLoader().loadAsync(FACE_URL)])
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
  const m = new THREE.MeshStandardMaterial({ map, roughness: 0.92, metalness: 0 });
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

  // ---- 手の置き場所 → 腕の角度 ----
  const UP = new THREE.Vector3(0, 1, 0);
  const V = () => new THREE.Vector3();
  const length = (from, to) => bones[from].o.getWorldPosition(V()).distanceTo(bones[to].o.getWorldPosition(V()));
  const arms = Object.fromEntries([['L', 1], ['R', -1]].map(([k, side]) => {
    const tip = UP.clone().applyQuaternion(bones[`hand${k}`].world); // もとの姿での、指先と手のひらの向き
    const palm = new THREE.Vector3(-0.75 * side, -0.65, 0);
    return [k, {
      relax: bones[`hand${k}`].world.clone().invert().multiply(bones[`fingers${k}`].world),
      straight: bones[`hand${k}`].world.clone().invert().multiply(bones[`forearm${k}`].world),
      upper: length(`arm${k}`, `forearm${k}`), fore: length(`forearm${k}`, `hand${k}`), power: 0, spec: null,
      frame: frameOf(tip, palm).invert().multiply(bones[`hand${k}`].world),
    }];
  }));
  function frameOf(tip, palm) {
    const y = tip.clone().normalize();
    const x = V().crossVectors(y, palm).normalize();
    return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, V().crossVectors(x, y)));
  }
  /** 骨を、世界での向き q にする。power = もとの角度からどれだけ寄せるか */
  function aim(o, world, power) {
    o.quaternion.slerp(o.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(world), power);
    o.updateWorldMatrix(false, true);
  }
  /** みくちゃんの体 (だ円) の表面で、dir の向きにある点と、そこから外への向き */
  function touch(body, dir) {
    body.updateWorldMatrix(true, false);
    body.geometry.boundingBox ?? body.geometry.computeBoundingBox();
    const box = body.geometry.boundingBox;
    const size = box.getSize(V()).multiplyScalar(0.5);
    const d = V().fromArray(dir).transformDirection(body.matrixWorld.clone().invert());
    const at = d.multiplyScalar(1 / V().copy(d).divide(size).length());
    const out = at.clone().divide(size).divide(size).applyNormalMatrix(new THREE.Matrix3().getNormalMatrix(body.matrixWorld)).normalize();
    return { at: at.add(box.getCenter(V())).applyMatrix4(body.matrixWorld), out };
  }
  function placeHand(k, dt, spec, snap, body) {
    const arm = arms[k];
    if (spec) arm.spec = spec;
    arm.power = snap ? Number(Boolean(spec)) : approach(arm.power, spec ? 1 : 0, 7, dt);
    if (!arm.spec || arm.power < 0.001) return;
    const { on, at, swing = 0, curl = 14 } = arm.spec;
    const [upper, fore, hand, fingers] = ['arm', 'forearm', 'hand', 'fingers'].map((n) => bones[n + k].o);
    const facing = (v) => V().fromArray(v).applyQuaternion(root.quaternion);
    const shoulder = upper.getWorldPosition(V());
    const tip = on === 'miku' ? V().fromArray(arm.spec.tip) : facing(arm.spec.tip);
    let palm, spot;
    if (on === 'miku') {
      const { at: skin, out } = touch(body, at);
      palm = out.clone().negate();
      spot = skin.addScaledVector(out, arm.spec.gap ?? FUR);
    } else if (on === 'lap') {
      const hip = bones[`thigh${k}`].o.getWorldPosition(V());
      const along = bones[`shin${k}`].o.getWorldPosition(V()).sub(hip);
      spot = hip.addScaledVector(along, at[2]);
      along.normalize();
      palm = along.clone().multiplyScalar(along.y).sub(UP).normalize();
      const bow = V().crossVectors(along, palm).normalize(); // ひざの上から前へ回りこむ軸
      palm.applyAxisAngle(bow, arm.spec.over * RAD);
      tip.applyAxisAngle(bow, arm.spec.over * RAD);
      spot.addScaledVector(palm, -at[1]).add(facing([at[0], 0, 0]));
    } else {
      palm = facing(arm.spec.palm).normalize();
      spot = facing(at).add(shoulder);
    }
    const flat = () => tip.addScaledVector(palm, -tip.dot(palm)).normalize(); // 指先を、手のひらと同じ面に
    flat();

    /** 手首をそこへ届かせる、上腕と前腕の向き */
    const reach = () => {
      const to = spot.clone().addScaledVector(tip, -0.09).addScaledVector(palm, -0.03).sub(shoulder); // 手のひら → 手首
      const far = Math.min(to.length(), (arm.upper + arm.fore) * 0.995);
      to.normalize();
      const bend = Math.acos(THREE.MathUtils.clamp((arm.upper ** 2 + far ** 2 - arm.fore ** 2) / (2 * arm.upper * far), -1, 1));
      const out = facing(arm.spec.elbow);
      out.addScaledVector(to, -out.dot(to)).normalize();
      const up = to.clone().multiplyScalar(Math.cos(bend)).addScaledVector(out, Math.sin(bend));
      return [up, to.multiplyScalar(far).addScaledVector(up, -arm.upper).normalize()];
    };
    let [upDir, foreDir] = reach();
    if (!swing) { // 手は、前腕の向きのまま面に乗せる。手首が横に折れない
      tip.add(foreDir);
      flat();
      [upDir, foreDir] = reach();
    }
    if (swing) { // ひじを支点に、前腕ごとふる。手首だけを動かすと、手が はがれそうに見える
      const beat = time * 6.4;
      tip.lerp(foreDir, 0.5);
      flat();
      foreDir.applyAxisAngle(palm, Math.sin(beat) * swing);
      tip.applyAxisAngle(palm, Math.sin(beat) * swing + Math.sin(beat - 0.9) * swing * 0.35);
    }
    const turnTo = (o, dir) => {
      const now = o.getWorldQuaternion(new THREE.Quaternion());
      const axis = UP.clone().applyQuaternion(now);
      aim(o, new THREE.Quaternion().setFromUnitVectors(axis, dir).multiply(now), arm.power);
    };
    turnTo(upper, upDir);
    turnTo(fore, foreDir);
    // 手首のひねりは、前腕も一緒に回して分ける。手だけ回すと、そで口がねじれる
    const frame = frameOf(tip, palm);
    const goalHand = frame.clone().multiply(arm.frame);
    const now = fore.getWorldQuaternion(new THREE.Quaternion());
    const off = goalHand.clone().multiply(arm.straight).multiply(now.clone().invert());
    if (off.w < 0) off.set(-off.x, -off.y, -off.z, -off.w);
    const twist = 2 * Math.atan2(off.x * foreDir.x + off.y * foreDir.y + off.z * foreDir.z, off.w);
    aim(fore, new THREE.Quaternion().setFromAxisAngle(foreDir, twist * 0.7).multiply(now), arm.power);
    aim(hand, goalHand, arm.power);
    const side = V().set(1, 0, 0).applyQuaternion(frame);
    aim(fingers, new THREE.Quaternion().setFromAxisAngle(side, curl * RAD).multiply(goalHand).multiply(arm.relax), arm.power);
  }

  const euler = new THREE.Euler();
  const q = new THREE.Quaternion();
  const goal = new THREE.Vector3();
  let time = 0;
  let steps = 0; // 歩いた歩数 (ラジアン)
  let face = null; // いまの表情
  let changed = -1; // 表情が替わった時刻
  let nodWeight = 0;

  function showFace(mood, speechMouth) {
    if (mood !== face) { if (face) changed = time; face = mood; }
    const [eye, mouth] = MOODS[mood] ?? MOODS.normal;
    // 表情が替わるときは、まばたきをはさむ (目が急に入れ替わって見えないように)
    const shut = time - changed < 0.11 || (eye !== 'happy' && time % 3.4 > 3.28);
    const e = EYES.indexOf(shut ? 'blink' : eye);
    const m = MOUTHS.indexOf(speechMouth ?? mouth);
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
     * to: { x, z, turn 体の向き (0 = カメラの方), pose, mood, walk 0..1, look 顔だけ横へ向ける (ラジアン), nod 顔を下へ (度) }
     * speechMouth: せりふと同じタイミングで切り替える口。話さない行は表情に合わせる
     * body: みくちゃんの体。手でさわるときに使う
     * snap: カットの頭。前のポーズからつなげず、すぐその形にする
     */
    update(dt, to, snap = false, body = null, speechMouth = null) {
      root.visible = Boolean(to);
      if (!to) return;
      if (snap) { time = 0.4; face = null; changed = -1; }
      time += dt;
      const { x, z, turn = 0, pose = 'stand', mood = 'normal', walk = 0, look = 0, nod = 0 } = to;
      const talking = speechMouth && speechMouth !== 'smile' && speechMouth !== 'grin';
      nodWeight = snap ? 0 : approach(nodWeight, talking ? 1 : 0, 10, dt);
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
        if (name === 'head') { euler.z += Math.sin(time * 1.3) * 1.2; euler.x += Math.sin(time * 7) * 1.6 * nodWeight; }
        if (name.startsWith('hair')) { euler.x += Math.sin(time * 2.6 + side) * 2 + walk * Math.sin(steps * 2) * 4; euler.z += Math.sin(time * 2.2) * 1.5; }
        euler.set(euler.x * RAD, euler.y * RAD, euler.z * RAD);
        b.o.quaternion.copy(b.rest).multiply(q.copy(b.back).multiply(new THREE.Quaternion().setFromEuler(euler)).multiply(b.world));
      }
      showFace(mood, speechMouth);
      model.position.y = 0; // 足が地面につく高さへ
      root.updateMatrixWorld(true);
      model.position.y = sole - footHeight();
      root.updateMatrixWorld(true);
      for (const k of ['L', 'R']) placeHand(k, dt, HANDS[pose]?.[k], snap, body);
    },
  };
}
