// パンやの クマ (パリ)。背中のかごの バゲットを、つぎつぎ投げてくる。10 回よけきると パンがなくなり、白い旗をふる。
import { Group, Matrix4, Mesh, Quaternion, Vector3 } from 'three';
import { near, mix } from './ease.js';

const bones = {
  Body: null, Knot: 'Body', Basket: 'Body', Head: 'Body', Hat: 'Head', MusL: 'Head', MusR: 'Head',
  BrowL: 'Head', BrowR: 'Head', LidL: 'Head', LidR: 'Head',
  FootL: null, FootR: null,
};
const face = { lid: [-0.46, 0.42], brow: [0.44, 0.02] };
const D = Math.PI / 180;
const SIZE = 3.4; // ゲームでの大きさ。足が すべらないように、進む速さを直すのに使う
const V = (x, y, z) => new Vector3(x, y, z);
const DOWN = V(0, -1, 0);

const UPPER = 0.285;
const FORE = 0.265;
const HIP = [0.26, 0.17, 0]; // Body から見た、足の付け根
const DUTY = 0.54; // 足が地面についている割合
const TOE = 0.26; // 足首から、つま先・かかとまで
const HEEL = 0.15;
const ANKLE = 0.17;

/** かごのパン。外がわから なくなる。[かたむき, かごの中の横の場所, 長さ, 前後] */
const LOAVES = [[52, 0.12, 0.98, -0.80], [42, 0.17, 1.08, -0.67], [32, 0.16, 1.20, -0.80], [22, 0.14, 1.30, -0.67], [12, 0.10, 1.38, -0.80]]
  .flatMap(([lean, x, long, z]) => [-1, 1].map((s) => ({ lean: s * lean, x: s * x, long, z })));

/** うでの形。右 (+x) の うでで書く。at: 手首の場所 (Body から)、dir: 持ち物の向き。左は鏡にする */
const POSE = {
  pin: { at: V(0.86, 0.50, 0.26), dir: V(0.42, 1, 0.12) },
  club: { at: V(0.88, 0.62, 0.14), dir: V(0.50, 1, -0.10) }, // いつでも投げられる構え
  throw: { at: V(0.58, 0.42, 0.52), dir: V(0.10, 0.10, 1) },
  high: { at: V(0.66, 0.98, 0.16), dir: V(-0.20, 1, -0.10) }, // 両手をふりあげる
  slam: { at: V(0.60, 0.22, 0.50), dir: V(0.05, -0.15, 1) },
  limp: { at: V(0.82, 0.18, 0.20), dir: V(0.55, -0.22, 0.70) },
  flag: { at: V(0.84, 0.68, 0.24), dir: V(0.12, 1, 0.05) },
  sorry: { at: V(0.70, 0.12, 0.30), dir: V(0.60, -0.20, 0.60) },
};

function rig({ bones, eyeUniforms, piece }) {
  const { Body, Head, Hat, Knot, Basket } = bones;
  const root = Body.parent;
  const arms = [-1, 1].map((s) => {
    const [upper, fore, hand, grip] = [piece('Upper'), piece('Fore'), new Group(), new Group()];
    const fist = piece('Fist');
    fist.scale.x = s; // 左右で鏡
    grip.position.y = -0.115;
    hand.add(fist, grip);
    Body.add(upper, fore, hand);
    return { s, upper, fore, hand, grip, at: V(0, 0, 0), dir: V(0, 1, 0) };
  });
  const [left, right] = arms;
  const [held, flag, pin] = [piece('Loaf'), piece('Flag'), piece('Pin')];
  held.position.y = -0.17;
  const heldAt = new Group().add(held);
  left.grip.add(heldAt, flag);
  right.grip.add(pin);
  const legs = [[-1, 'L'], [1, 'R']].map(([s, name]) => {
    const leg = piece('Leg');
    root.add(leg);
    return { s, leg, foot: bones[`Foot${name}`], shift: s > 0 ? 0 : 0.5 };
  });
  const loaves = LOAVES.map((l) => {
    const p = piece('Loaf');
    p.rotation.order = 'ZXY';
    Basket.add(p);
    return { ...l, p, gone: 0 };
  });

  const st = { time: 0, run: 0, phase: 0, roar: 0, up: 0, toss: 0, both: false, dizzy: 0, kind: 0 };
  const [a, d, pole, elbow, x, y, z] = Array.from({ length: 7 }, () => new Vector3());
  const m = new Matrix4();
  const q = new Quaternion();

  /** うでを、つぎの形へ k だけ近づける */
  const lean = (arm, { at, dir }, k) => {
    arm.at.lerp(a.set(at.x * arm.s, at.y, at.z), k);
    arm.dir.lerp(a.set(dir.x * arm.s, dir.y, dir.z), k);
  };
  /** 手首の場所から、ひじの曲がりと 手の向きを決める */
  function bend(arm) {
    const { s, upper, fore, hand, grip, at, dir } = arm;
    upper.position.set(s * 0.50, 0.545, 0.02);
    d.copy(at).sub(upper.position);
    const long = Math.min(d.length(), (UPPER + FORE) * 0.985);
    d.normalize();
    const c = Math.min(1, (UPPER * UPPER + long * long - FORE * FORE) / (2 * UPPER * long));
    pole.set(s * 0.75, -0.8, -0.35).addScaledVector(d, -pole.dot(d)).normalize(); // ひじは 外の下へ
    elbow.copy(upper.position).addScaledVector(d, UPPER * c).addScaledVector(pole, UPPER * Math.sqrt(1 - c * c));
    hand.position.copy(upper.position).addScaledVector(d, long);
    upper.quaternion.setFromUnitVectors(DOWN, a.copy(elbow).sub(upper.position).normalize());
    fore.position.copy(elbow);
    y.copy(elbow).sub(hand.position).normalize();
    fore.quaternion.setFromUnitVectors(DOWN, a.copy(y).negate());
    z.copy(dir).normalize(); // にぎる棒の向き
    y.addScaledVector(z, -y.dot(z)).normalize();
    hand.quaternion.setFromRotationMatrix(m.makeBasis(x.crossVectors(y, z), y, z));
    // 持ち物は 棒の向きに立て、おもてを正面へ向ける
    a.set(0, 0, 1).addScaledVector(z, -z.z);
    if (a.lengthSq() < 0.05) a.set(0, 1, 0).addScaledVector(z, -z.y);
    a.normalize();
    grip.quaternion.setFromRotationMatrix(m.makeBasis(x.crossVectors(z, a), z, a)).premultiply(q.copy(hand.quaternion).invert());
  }

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0 }) {
    st.time += dt;
    const t = st.time;
    st.run = near(st.run, Math.min(1, Math.max(0, walk) / 2), 9, dt);
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    if (slam || throwing) { st.both = slam && st.up > 0.3; st.toss = 1; } else st.toss = Math.max(0, st.toss - dt * 1.9);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    const { run, dizzy: dz, kind: k } = st;
    const open = Math.max(dz, k, hurt);

    // --- 足どり。ついている足は、進む速さと同じだけ うしろへ送る ---
    const v = Math.max(0, walk) / SIZE;
    const reach = 0.15 + 0.13 * Math.min(1, v / 2);
    st.phase = (st.phase + dt * v * DUTY / (2 * reach)) % 1;
    const turn = st.phase * Math.PI * 2; // 0 = 右足がついた所
    const side = Math.sin(turn); // + = 右足に のっている
    const swing = Math.cos(turn); // + = 右足が前
    for (const { foot, shift } of legs) {
      const p = (st.phase + shift) % 1;
      let [fz, fy, tip] = [0, 0, 0]; // tip: + = かかとが上がる
      if (p < DUTY) {
        const c = p / DUTY;
        fz = reach * (1 - 2 * c);
        tip = c < 0.16 ? -0.34 * (1 - c / 0.16) : c > 0.66 ? 0.62 * ((c - 0.66) / 0.34) ** 1.5 : 0;
      } else {
        const c = (p - DUTY) / (1 - DUTY);
        fz = -reach * Math.cos(c * Math.PI);
        fy = 0.13 * Math.sin(c * Math.PI);
        tip = mix(0.62, -0.34, c * c * (3 - 2 * c));
      }
      tip *= run;
      const edge = tip > 0 ? TOE : -HEEL; // つま先・かかとを軸に かたむける
      const [sn, cs] = [Math.sin(tip), Math.cos(tip)];
      const { rest } = foot.userData;
      foot.position.set(rest.x, rest.y + fy * run - ANKLE + ANKLE * cs + edge * sn, rest.z + fz * run + edge + ANKLE * sn - edge * cs);
      foot.rotation.x = tip;
    }

    // --- 体。ふんだ足に おなかの重さが のって沈み、肩は足と反対にゆれる ---
    const breath = Math.sin(t * 2.2);
    const drop = Math.cos(2 * turn - 1.1);
    const toss = st.toss > 0 ? Math.sin(Math.min(1, (1 - st.toss) * 2.6 + 0.35) * Math.PI) : 0; // 投げる いきおい
    const { rest } = Body.userData;
    Body.position.set(rest.x + 0.055 * run * side, rest.y - 0.038 * run * drop + 0.006 * breath - 0.02 * dz, rest.z);
    Body.rotation.set(
      0.10 * run + 0.10 * st.roar - 0.14 * st.up + 0.24 * toss - 0.26 * hurt + 0.12 * k * Math.max(0, Math.sin(t * 2.6)),
      0.17 * run * swing + (st.both ? 0 : 0.34) * toss,
      -0.095 * run * side + 0.10 * dz * (1 - k) * Math.sin(t * 3.4) + 0.05 * k * Math.sin(t * 5),
    );
    const squash = 0.018 * run * drop + 0.05 * hurt + 0.006 * breath;
    Body.scale.set(1 + squash, 1 - squash, 1 + squash);
    Head.rotation.set(-0.06 * run - 0.04 * st.roar + 0.10 * st.up - 0.10 * toss - 0.10 * hurt + 0.10 * k * Math.max(0, Math.sin(t * 2.6)), -0.13 * run * swing - 0.2 * toss * (st.both ? 0 : 1), 0.065 * run * side + 0.17 * dz * (1 - k) * Math.sin(t * 3.4 + 0.8));
    Hat.rotation.set(-0.05 * run * Math.sin(2 * turn - 1.6) - 0.12 * hurt, 0, 0.05 * run * side + 0.10 * dz * Math.sin(t * 3.4 + 1.6) - 0.10 * Math.max(dz, k));
    Hat.position.y = Hat.userData.rest.y + 0.012 * run * Math.max(0, Math.sin(2 * turn - 2)) + 0.05 * hurt;
    Knot.rotation.set(-0.25 * run * Math.max(0, drop), 0, 0.10 * Math.sin(t * 4.3));
    Basket.rotation.set(0.035 * run * Math.sin(2 * turn - 2), 0, 0.045 * run * Math.sin(turn - 0.7));

    // --- うで ---
    for (const arm of arms) {
      const mine = arm === left; // パンを投げるほう
      lean(arm, mine ? POSE.club : POSE.pin, 1);
      arm.at.z += arm.s * -0.13 * run * swing;
      arm.at.y += 0.030 * run * Math.sin(2 * turn - 1.8) + 0.012 * breath + 0.05 * st.roar;
      lean(arm, POSE.high, st.up);
      if (st.toss > 0 && (mine || st.both)) {
        const c = 1 - st.toss;
        const go = Math.min(1, c / 0.12) * (1 - Math.min(1, Math.max(0, (c - 0.40) / 0.50)) ** 2); // さっと ふりおろし、ゆっくり もどす
        lean(arm, st.both ? POSE.slam : POSE.throw, go);
      }
      lean(arm, POSE.limp, dz * (1 - k));
      lean(arm, mine ? POSE.flag : POSE.sorry, k);
      if (mine) {
        arm.at.x += 0.07 * k * Math.sin(t * 7);
        arm.dir.x += 0.42 * k * Math.sin(t * 7 - 0.5);
      }
      bend(arm);
    }

    // --- パン。よけられるたびに、かごから 1 本ずつ飛んでいく ---
    const used = Math.round(stuck * loaves.length);
    loaves.forEach((l, i) => {
      l.gone = near(l.gone, i < used ? 1 : 0, 6, dt);
      const w = (l.lean + 1.6 * run * Math.sin(2 * turn - 2.2 + i)) * D;
      const out = l.gone * 0.75;
      l.p.position.set(l.x - Math.sin(-w) * out, 0.16 + Math.cos(w) * out, l.z + 0.50);
      l.p.rotation.set(-0.05, ((i % 3) - 1) * 0.55, -w);
      const size = Math.max(0.001, Math.min(1, (1 - l.gone) * 2.2));
      l.p.scale.set(size, size * l.long, size);
      l.p.visible = l.gone < 0.98;
    });
    const empty = used >= loaves.length;
    const again = st.toss > 0 ? Math.max(0, 1 - st.toss / 0.42) : 1; // 投げたら、つぎの 1 本を持ちなおす
    heldAt.scale.setScalar(empty ? 0.001 : Math.max(0.001, st.toss > 0.96 ? 1 : again));
    heldAt.visible = !empty;
    flag.scale.setScalar(Math.max(0.001, empty ? Math.max(k, dz) : 0));
    flag.visible = empty;

    // --- ズボンは、こしから 足首まで のばす ---
    Body.updateMatrix();
    for (const { s, leg, foot } of legs) {
      leg.position.set(s * HIP[0], HIP[1], HIP[2]).applyMatrix4(Body.matrix);
      a.copy(foot.position).sub(leg.position);
      leg.scale.y = a.length() / 0.30;
      leg.quaternion.setFromUnitVectors(DOWN, a.normalize());
    }

    // --- 顔 ---
    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      const blink = open < 0.1 && Math.sin(t * 0.9) > 0.997 ? 1 : 0;
      bones[`Lid${name}`].rotation.set(mix(mix(face.lid[0], -1.25, open), 0.5, blink), 0, s * face.lid[1] * (1 - open));
      const brow = bones[`Brow${name}`];
      brow.rotation.z = s * mix(face.brow[0], -0.25, open);
      brow.position.y = brow.userData.rest.y - mix(face.brow[1], -0.02, open);
      bones[`Mus${name}`].rotation.z = s * (0.05 * Math.sin(t * 3.1) + 0.07 * run * drop + 0.16 * st.roar - 0.42 * Math.max(dz, k)); // 負けると、ひげも たれる
    }
    eyeUniforms.uEyeMood.value.set(k, Math.max(hurt * (1 - dz), 0.3) * (1 - k) * (1 - dz), dz * (1 - k));
    eyeUniforms.uSpin.value = (t * 0.9) % 1;
  }
  return act;
}

/** ころがってくる 太いバゲット */
function rolling({ geoOf, material }) {
  const root = new Group();
  const loaf = new Group();
  const R = 0.475;
  const mesh = new Mesh(geoOf('Roll'), material('Skin'));
  mesh.castShadow = mesh.receiveShadow = true;
  loaf.add(mesh);
  loaf.position.y = R;
  root.add(loaf);
  loaf.rotation.x = Math.random() * 6;
  return { root, update(dt) { loaf.rotation.x += dt * 6; } };
}

export default {
  url: new URL('../models/boss_paris.glb', import.meta.url).href,
  surface: { Leather: 'coat', Body_Skin: 'cotton', Upper_Skin: 'cotton', Fore_Skin: 'cotton', Hat_Skin: 'cotton', Knot_Skin: 'cotton', Leg_Skin: 'twill', Flag_Skin: 'cotton', Skin: 'crust', Pin_Shiny: 'wood', Rack_Shiny: 'wood', Gold: 'metal' },
  sway: 1.1,
  bones,
  glow: 0xb8743c,
  eye: { r: 0.140, tilt: 0.087, glint: '0.13' },
  drops: {
    low: { make: rolling, from: [-2.4, 3.2] },
    bar: { bone: 'Rack', size: 1, from: [-2.4, 2.4] },
    wall: { bone: 'Tower', size: 1, from: [0, 3.4] },
  },
  rig,
};
