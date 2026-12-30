// ヤドカリの おうさま (最後の海)。らせんの貝の お城を せおって、ずんずん迫る。負けに近づくたびに、城が 1 か所ずつ割れて なくなっていく。
import { Euler, Group, Mesh, Quaternion, Vector3 } from 'three';
import { near, mix } from './ease.js';

const bones = {
  Body: null, Head: 'Body', BrowL: 'Head', BrowR: 'Head', LidL: 'Head', LidR: 'Head', AntL: 'Head', AntR: 'Head', Crown: 'Head',
  Cape: 'Body', House: 'Body', Base: 'House', CrackB: 'House', MidF: 'House', CrackF: 'MidF', MidL: 'House', MidR: 'House',
  Spire: 'House', TurL: 'House', TurR: 'House', Tail: 'House', Mini: 'Body',
};
const face = { lid: [-0.46, 0.42], brow: [0.46, 0.03] };
const D = Math.PI / 180;
const clamp = (v) => Math.min(1, Math.max(0, v));
const UP = new Vector3(0, 1, 0);

/** 割れる順。at: なん回目の当たりで割れるか、to: 飛んでいく向き */
const BREAKS = [
  { name: 'TurR', at: 1, to: [1.3, 1.1, 0.5], spin: [1, -5] },
  { name: 'Spire', at: 2, to: [-0.7, 1.9, 0.4], spin: [2, 6] },
  { name: 'MidF', at: 4, to: [0.5, 1.8, 1.1], spin: [6, -2] },
  { name: 'TurL', at: 5, to: [-1.3, 1.1, 0.5], spin: [1, 5] },
  { name: 'MidL', at: 5, to: [-1.4, 1.3, -0.2], spin: [-2, 5] },
  { name: 'MidR', at: 6, to: [1.4, 1.3, -0.2], spin: [-2, -5] },
  { name: 'Base', at: 7, to: [0, 0.3, -0.6], spin: [0, 0] }, // 負けたあと。小さい貝に ひっこしする
];
/** 足。hip・foot: 右がわの場所、beat: 歩く順番 */
const LEGS = [
  { s: -1, hip: [0.30, 0.35, 0.40], foot: [0.52, 0, 0.66], beat: 0 },
  { s: 1, hip: [0.30, 0.35, 0.40], foot: [0.52, 0, 0.66], beat: 0.5 },
  { s: -1, hip: [0.36, 0.36, 0.16], foot: [0.96, 0, 0.12], beat: 0.5 },
  { s: 1, hip: [0.36, 0.36, 0.16], foot: [0.96, 0, 0.12], beat: 0 },
];
const THIGH = 0.40;
const SHIN = 0.46;
const DUTY = 0.56; // 1 歩のうち、足が地面についている間
const BIG = 1; // 大きなハサミのある側
/** 腕の形。arm・claw: [前への倒し, 外への倒し] (度)。0 = 真上 */
const POSES = {
  rest: { arm: [48, 66], claw: [12, 14] },
  up: { arm: [4, 42], claw: [-16, 10] },
  hit: { arm: [76, 40], claw: [122, 4] },
  tired: { arm: [58, 46], claw: [96, 6] },
  wave: { arm: [16, 52], claw: [-6, 14] },
};

function rig({ bones, eyeUniforms, piece }) {
  const root = bones.Body.parent;
  const legs = LEGS.map((leg) => {
    const thigh = piece('Thigh');
    const shin = piece('Shin');
    root.add(thigh, shin);
    return { ...leg, thigh, shin };
  });
  const arms = [-1, 1].map((s) => {
    const big = s === BIG;
    const arm = new Group().add(piece('Upper'));
    arm.position.set(s * 0.43, 0.56, 0.40).sub(bones.Body.userData.rest);
    const claw = piece('Palm');
    const jaw = piece('Jaw');
    const hinge = new Group();
    hinge.position.set(-0.15, 0.44, 0);
    jaw.position.set(0.15, -0.44, 0);
    claw.add(hinge.add(jaw));
    if (big) claw.add(piece('Cuff'));
    claw.position.y = 0.37;
    claw.scale.set(s * (big ? 1 : 0.58), big ? 1 : 0.68, big ? 1 : 0.66); // 小さいほうは、うらがえして左右を合わせる
    arm.add(claw);
    bones.Body.add(arm);
    return { s, big, arm, claw, hinge };
  });
  const st = { time: 0, step: 0, stride: 0.3, go: 0, roar: 0, up: 0, down: 0, small: false, dizzy: 0, kind: 0, mini: 0 };
  const broken = BREAKS.map((b) => ({ ...b, bone: bones[b.name], t: 0 }));
  const [hip, foot, knee, dir, side] = Array.from({ length: 5 }, () => new Vector3());
  const [q0, q1] = [new Quaternion(), new Quaternion()];
  const e = new Euler();
  const lean = [0, 0, 0, 0];

  function setArm(a, p) { // どちらも体から見た向きで決める
    const [ax, az, cx, cz] = p;
    a.arm.quaternion.copy(q0.setFromEuler(e.set(ax * D, 0, -a.s * az * D)));
    a.claw.quaternion.copy(q0.invert().multiply(q1.setFromEuler(e.set(cx * D, 0, -a.s * cz * D))));
  }
  const pose = (name) => [...POSES[name].arm, ...POSES[name].claw];
  const blend = (name, k) => pose(name).forEach((v, i) => { lean[i] = mix(lean[i], v, k); });

  function crumble(dt, steps) {
    for (const b of broken) {
      b.t = steps >= b.at ? Math.min(1, b.t + dt / 0.65) : 0;
      const { bone, t, to, spin } = b;
      bone.visible = t < 1;
      bone.position.set(to[0] * t, to[1] * t - 1.5 * t * t, to[2] * t).add(bone.userData.rest);
      bone.rotation.set(spin[0] * t, 0, spin[1] * t);
      bone.scale.setScalar(Math.max(0.001, 1 - clamp((t - 0.3) / 0.7)));
    }
    bones.CrackF.visible = bones.CrackB.visible = steps >= 3 && steps < 7;
  }

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0, level = 0 }) {
    st.time += dt;
    const t = st.time;
    const speed = Math.abs(walk) / 3.4; // 体の大きさで割った、足もとの速さ
    st.go = near(st.go, Math.min(1, speed * 3), 8, dt);
    st.stride = near(st.stride, Math.min(0.5, 0.24 + speed * 0.09), 5, dt);
    st.step += (walk / 3.4) * dt * (DUTY / st.stride);
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 11, dt);
    if (slam || throwing) st.small = throwing;
    st.down = slam || throwing ? 1 : Math.max(0, st.down - dt * 1.7);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 9, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    const { dizzy: d, kind: k, go } = st;
    const open = Math.max(d, k, hurt);
    const steps = kind ? 7 : Math.max(level * 2, Math.floor(stuck * 6 + 0.01));
    crumble(dt, steps);
    st.mini = near(st.mini, kind ? 1 : 0, 7, dt);

    // 体: 1 歩ごとに しずみ、ついた足の側へ 重さがのる。せなかの城は、少しおくれて ゆれる
    const beat = st.step * Math.PI * 2;
    const hit = Math.sin(clamp(st.down * 1.25) * Math.PI / 2) * (st.down > 0 ? 1 : 0); // 打ちおろした はじめに いちばん強い
    const body = bones.Body;
    body.position.set(0.035 * go * Math.sin(beat), body.userData.rest.y + 0.022 * go * Math.cos(beat * 2) + 0.010 * Math.sin(t * 2.2) * (1 - go) - 0.12 * d * (1 - k) + 0.03 * st.up - 0.03 * hit, body.userData.rest.z);
    body.rotation.set(0.03 * st.roar - 0.07 * st.up + 0.09 * hit - 0.10 * hurt + 0.10 * d * (1 - k), 0.05 * go * Math.sin(beat), -0.045 * go * Math.sin(beat) + 0.05 * k * Math.sin(t * 5));
    bones.House.rotation.set(0.030 * go * Math.sin(beat * 2 - 0.9) + 0.05 * st.up - 0.05 * hit, 0, 0.050 * go * Math.sin(beat - 0.8) + 0.018 * Math.sin(t * 1.9) + 0.07 * d * Math.sin(t * 3.4 - 0.6) + 0.10 * hurt * Math.sin(t * 38));
    bones.Cape.rotation.set(0.03 * Math.sin(t * 2.6) + 0.04 * go, 0, 0.03 * Math.sin(beat - 0.5) * go);
    bones.Head.rotation.set(0.05 * st.roar - 0.10 * st.up + 0.08 * hit - 0.18 * hurt + 0.12 * d * (1 - k), 0.05 * Math.sin(t * 1.7), -body.rotation.z * 0.6 + 0.14 * d * (1 - k) * Math.sin(t * 3.4));
    bones.Crown.position.y = bones.Crown.userData.rest.y + 0.10 * hurt + 0.010 * go * Math.abs(Math.sin(beat));
    bones.Crown.rotation.set(0, 0, 0.03 * Math.sin(beat - 1) * go - 0.24 * d - 0.10 * Math.min(1, steps / 6) * (1 - d) + 0.14 * d * Math.sin(t * 3.4 + 1));
    const bare = steps >= 4 ? 1 : 0;
    bones.Tail.scale.setScalar(Math.max(0.001, (1 + 0.14 * bare + 0.03 * Math.sin(t * 7) * bare + 0.06 * hurt) * (1 - st.mini)));
    bones.Tail.rotation.z = bare * 0.10 * Math.sin(t * 7);
    bones.Mini.visible = st.mini > 0.01;
    bones.Mini.scale.setScalar(Math.max(0.001, st.mini));
    bones.Mini.rotation.z = 0.06 * Math.sin(t * 5 - 0.8) * k;

    // 足: 地面についている間は、進んだぶんだけ うしろへ流れる (すべらない)
    body.updateMatrix();
    for (const leg of legs) {
      const at = (((st.step + leg.beat) % 1) + 1) % 1;
      const air = at > DUTY ? (at - DUTY) / (1 - DUTY) : 0;
      const z = air ? -0.5 + air * air * (3 - 2 * air) : 0.5 - at / DUTY;
      hip.set(leg.s * leg.hip[0], leg.hip[1], leg.hip[2]).sub(body.userData.rest).applyMatrix4(body.matrix);
      foot.set(leg.s * (leg.foot[0] + 0.10 * d * (1 - k)), 0.13 * Math.sin(air * Math.PI) * go, leg.foot[2] + z * st.stride * go);
      dir.subVectors(foot, hip);
      const far = Math.min(dir.length(), THIGH + SHIN - 0.01);
      dir.normalize();
      const along = (THIGH * THIGH - SHIN * SHIN + far * far) / (2 * far);
      const off = Math.sqrt(Math.max(0, THIGH * THIGH - along * along));
      side.set(leg.s * 0.7, 1, 0.25).addScaledVector(dir, -dir.dot(side)).normalize(); // ひざは 上の外へ
      knee.copy(hip).addScaledVector(dir, along).addScaledVector(side, off);
      leg.thigh.position.copy(hip);
      leg.thigh.quaternion.setFromUnitVectors(UP, side.subVectors(knee, hip).normalize());
      leg.shin.position.copy(knee);
      leg.shin.quaternion.setFromUnitVectors(UP, side.subVectors(foot, knee).normalize());
    }

    for (const a of arms) {
      pose('rest').forEach((v, i) => { lean[i] = v; });
      const mine = a.big !== st.small;
      blend('up', a.big ? Math.max(st.up, 0.35 * st.roar) : 0.45 * Math.max(st.up, st.roar));
      if (mine) blend('hit', hit);
      blend('tired', d * (1 - k));
      blend('wave', k);
      lean[0] += 5 * go * Math.sin(beat + a.s) + 2 * Math.sin(t * 2.2 + a.s);
      lean[1] += 3 * Math.sin(t * 1.9 + a.s * 2);
      lean[3] += (a.big ? 24 : 8) * k * Math.sin(t * 7.5) + 4 * Math.sin(t * 2.3 + a.s) + 6 * d * (1 - k) * Math.sin(t * 3.4 + a.s);
      setArm(a, lean);
      const snap = Math.max(0, Math.sin(t * (st.roar > 0.5 ? 9 : 3) + a.s)) * (0.35 + 0.35 * st.roar);
      a.hinge.rotation.z = mix(mix(0.12 + snap, 0.75, st.up), 0.04, Math.max(mine ? hit : 0, d * 0.7)) + 0.2 * k * Math.max(0, Math.sin(t * 7.5));
    }

    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      const blink = open < 0.1 && Math.sin(t * 0.9) > 0.997 ? 1 : 0;
      bones[`Lid${name}`].rotation.set(mix(mix(face.lid[0], -1.25, open), 0.5, blink), 0, s * face.lid[1] * (1 - open));
      const brow = bones[`Brow${name}`];
      brow.rotation.z = s * mix(face.brow[0], -0.25, open);
      brow.position.y = brow.userData.rest.y - mix(face.brow[1], -0.05, open);
      bones[`Ant${name}`].rotation.set(0.10 * Math.sin(t * 3 + s) + 0.12 * go * Math.sin(beat * 2 - 1), 0, s * (0.08 * Math.sin(t * 2.4 + s * 0.7) - 0.45 * d * (1 - k)));
    }
    eyeUniforms.uEyeMood.value.set(k, Math.max(hurt * (1 - d), 0.3) * (1 - k) * (1 - d), d * (1 - k));
    eyeUniforms.uSpin.value = (t * 0.9) % 1;
  }
  return act;
}

/** 砂から つき出た ハサミ。ぱくぱくする */
function nipper({ geoOf, material }) {
  const solid = (name, kind) => {
    const m = new Mesh(geoOf(name), material(kind));
    m.castShadow = m.receiveShadow = true;
    return m;
  };
  const claw = new Group().add(solid('Palm', 'Skin'), solid('Cuff', 'Gold'));
  const jaw = solid('Jaw', 'Skin');
  const hinge = new Group();
  hinge.position.set(-0.15, 0.44, 0);
  jaw.position.set(0.15, -0.44, 0);
  claw.add(hinge.add(jaw));
  claw.scale.setScalar(1.45);
  claw.position.y = -0.34;
  const root = new Group().add(claw);
  const phase = Math.random() * 6;
  return {
    root,
    update(dt, clock) {
      hinge.rotation.z = 0.05 + 0.55 * Math.max(0, Math.sin(clock * 7 + phase)) ** 2;
      claw.rotation.z = 0.07 * Math.sin(clock * 3.5 + phase);
    },
  };
}

export default {
  url: new URL('../models/boss_home.glb', import.meta.url).href,
  surface: { Skin: 'shell', Cape_Skin: 'silk', Shiny: 'stone', Head_Shiny: 'enamel', Gold: 'metal' },
  sway: 0.8,
  bones,
  glow: 0xe07a3c,
  eye: { r: 0.165, tilt: 0.087, glint: '0.13' },
  drops: {
    low: { bone: 'Spikes', size: 1, from: [-2.8, 3.4] },
    critter: { make: nipper, rise: 1.6 }, // rise: 砂の中から出てくる高さ
    wall: { bone: 'Pillar', size: 1, rise: 4 },
    mover: { bone: 'Roller', size: 1, from: [0, 2.4], roll: 0.67 }, // roll: ころがる玉の半径
  },
  rig,
};
