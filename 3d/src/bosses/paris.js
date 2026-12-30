// パンやの クマ (パリ)。背中のかごの バゲットを、つぎつぎ投げてくる。10 回よけきると パンがなくなり、白い旗をふる。
import { Bone, BufferAttribute, Group, InstancedMesh, Matrix4, Mesh, Object3D, Quaternion, Skeleton, SkinnedMesh, Vector3 } from 'three';
import { near, mix } from './ease.js';

const bones = {
  Body: null, Knot: 'Body', Basket: 'Body', Head: 'Body', Hat: 'Head', MusL: 'Head', MusR: 'Head',
  EyeL: 'Head', EyeR: 'Head', CheekL: 'Head', CheekR: 'Head',
  FootL: null, FootR: null,
};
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
const LOAVES = [[72, 0.12, 0.98, -0.80], [58, 0.17, 1.10, -0.67], [45, 0.16, 1.22, -0.80], [32, 0.15, 1.34, -0.67], [20, 0.12, 1.42, -0.80]]
  .flatMap(([lean, x, long, z]) => [-1, 1].map((s) => ({ lean: s * lean, x: s * x, long, z })));

/** うでの形。右 (+x) の うでで書く。at: 手首の場所 (Body から)、dir: 持ち物の向き。左は鏡にする */
const POSE = {
  pin: { at: V(0.86, 0.50, 0.26), dir: V(0.42, 1, 0.12) },
  club: { at: V(0.88, 0.62, 0.14), dir: V(0.50, 1, -0.10) }, // いつでも投げられる構え
  throw: { at: V(0.58, 0.42, 0.52), dir: V(0.10, 0.10, 1) },
  high: { at: V(0.66, 0.98, 0.16), dir: V(-0.20, 1, -0.10) }, // 両手をふりあげる
  slam: { at: V(0.60, 0.22, 0.50), dir: V(0.05, -0.15, 1) },
  limp: { at: V(0.82, 0.18, 0.20), dir: V(0.55, -0.22, 0.70) },
  flag: { at: V(0.92, 0.76, 0.30), dir: V(0.40, 1, 0.22) },
  // 投げる前の ため
  cock: { at: V(0.80, 0.98, -0.16), dir: V(0.10, 0.70, -1) }, // 頭のうしろへ 引く
  scoop: { at: V(0.80, 0.10, -0.20), dir: V(0.50, -0.55, -0.70) }, // 下から すくう
  lob: { at: V(0.50, 0.94, 0.42), dir: V(0.05, 0.75, 0.80) },
  aim: { at: V(0.62, 0.60, 0.46), dir: V(0.05, 0.55, 1) }, // めん棒で ねらいを付ける
  sorry: { at: V(0.70, 0.12, 0.30), dir: V(0.60, -0.20, 0.60) },
};

const DUST = 44;
const CRUMBS = 22;
/** まう粉と パンくず。使いおわった つぶから、つぎに使う */
function specks(geo, material, count, gravity) {
  const mesh = new InstancedMesh(geo, material, count);
  mesh.frustumCulled = false;
  const at = new Object3D();
  const list = Array.from({ length: count }, () => ({ p: V(0, 0, 0), v: V(0, 0, 0), age: 9, life: 1, size: 1 }));
  let turn = 0;
  return {
    mesh,
    puff(p, n, speed, up, size, life) {
      for (let i = 0; i < n; i++) {
        const o = list[turn = (turn + 1) % count];
        const a = Math.random() * Math.PI * 2;
        const k = speed * (0.4 + 0.6 * Math.random());
        o.p.copy(p).add(at.position.set(Math.sin(a) * 0.04, 0, Math.cos(a) * 0.04));
        o.v.set(Math.sin(a) * k, up * (0.5 + Math.random()), Math.cos(a) * k);
        Object.assign(o, { age: 0, life: life * (0.7 + 0.6 * Math.random()), size: size * (0.6 + 0.8 * Math.random()) });
      }
    },
    update(dt) {
      list.forEach((o, i) => {
        o.age += dt;
        const c = Math.min(1, o.age / o.life);
        o.v.y -= gravity * dt;
        o.v.multiplyScalar(Math.exp(-(gravity > 1 ? 0.4 : 2.6) * dt));
        o.p.addScaledVector(o.v, dt);
        at.position.copy(o.p);
        if (gravity > 1) at.position.y = Math.max(0.02, o.p.y);
        at.rotation.set(o.age * 7 + i, i, o.age * 5);
        at.scale.setScalar(Math.max(0.0001, o.size * (gravity > 1 ? Math.min(1, (1 - c) * 4) : Math.sin(Math.sqrt(c) * Math.PI))));
        at.updateMatrix();
        mesh.setMatrixAt(i, at.matrix);
      });
      mesh.instanceMatrix.needsUpdate = true;
    },
  };
}

const HAIRS = 11; // まゆの骨の数
const BROW = { y: 1.465 - 0.98, z: -0.02, wide: 0.44 }; // Head から見た、まゆの場所
/** 頭の表面の、前後の場所 (だ円)。まゆが上下しても、おでこから はなれないように */
const foreheadZ = (x, y) => 0.435 * Math.sqrt(Math.max(0.10, 1 - (x / 0.52) ** 2 - ((y + 0.98 - 1.30) / 0.425) ** 2));
/** つながった 1 本まゆ。横にならべた骨で 波打たせる。shape(u) = 高さ。u: -1 = 画面の左はし、1 = 右はし */
function unibrow(geo, material) {
  const at = (i) => ((i / (HAIRS - 1)) * 2 - 1) * BROW.wide;
  if (!geo.attributes.skinIndex) {
    const { position } = geo.attributes;
    const index = new Uint16Array(position.count * 4);
    const weight = new Float32Array(position.count * 4);
    for (let i = 0; i < position.count; i++) {
      const v = Math.min(HAIRS - 1.001, Math.max(0, (position.getX(i) / BROW.wide + 1) * 0.5 * (HAIRS - 1)));
      const k = Math.floor(v);
      index.set([k, k + 1, 0, 0], i * 4);
      weight.set([1 - (v - k), v - k, 0, 0], i * 4);
    }
    geo.setAttribute('skinIndex', new BufferAttribute(index, 4));
    geo.setAttribute('skinWeight', new BufferAttribute(weight, 4));
  }
  const mesh = new SkinnedMesh(geo, material);
  mesh.castShadow = mesh.receiveShadow = true;
  mesh.frustumCulled = false;
  mesh.position.set(0, BROW.y, BROW.z);
  const list = Array.from({ length: HAIRS }, (_, i) => {
    const b = new Bone();
    b.position.x = at(i);
    mesh.add(b);
    return b;
  });
  mesh.bind(new Skeleton(list, list.map((_, i) => new Matrix4().makeTranslation(-at(i), 0, 0))), new Matrix4());
  return {
    mesh,
    set(shape, out) {
      list.forEach((b, i) => {
        const u = (i / (HAIRS - 1)) * 2 - 1;
        b.position.y = shape(u);
        b.position.z = foreheadZ(at(i), BROW.y + b.position.y) - foreheadZ(at(i), BROW.y) + out;
        b.rotation.z = Math.atan2(shape(u + 0.05) - shape(u - 0.05), 0.1 * BROW.wide);
      });
    },
  };
}

function rig({ bones, geoOf, material, piece }) {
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

  const soft = material('Dust', 'Puff');
  Object.assign(soft, { transparent: true, opacity: 0.36, depthWrite: false, roughness: 1 });
  const flour = specks(geoOf('Puff'), soft, DUST, -0.05);
  const crumbs = specks(geoOf('Crumb'), material('Crust', 'Crumb'), CRUMBS, 4.5);
  root.add(flour.mesh, crumbs.mesh);
  const sweat = [[-0.47, 0.44, 0.26], [0.47, 0.40, 0.26], [0.42, 0.56, 0.22]].map(([x_, y_, z_], i) => {
    const p = piece('Sweat');
    Head.add(p);
    return { p, x: x_, y: y_, z: z_, at: i * 0.37 };
  });

  const brow = unibrow(geoOf('Brow'), material('Coat', 'Brow'));
  Head.add(brow.mesh);
  const eyes = [[-1, 'L'], [1, 'R']].map(([s, name]) => {
    const eye = bones[`Eye${name}`];
    const dot = new Group().add(...eye.children);
    const cross = piece('Cross');
    eye.add(dot, cross);
    return { s, eye, dot, cross, cheek: bones[`Cheek${name}`], mus: bones[`Mus${name}`] };
  });

  // ほおの赤み。塗りの明るさを すけ具合に使い、ふちを ぼかす
  Object.assign(material('Blush', 'CheekL'), { transparent: true, depthWrite: false, roughness: 0.9 });
  for (const name of ['CheekL', 'CheekR']) {
    const geo = geoOf(name);
    const { color } = geo.attributes;
    if (!geo.userData.soft) {
      geo.userData.soft = true;
      const soft4 = new Float32Array(color.count * 4);
      for (let i = 0; i < color.count; i++) soft4.set([0.86, 0.07, 0.05, 0.8 * color.getX(i)], i * 4);
      geo.setAttribute('color', new BufferAttribute(soft4, 4));
    }
    for (const mesh of bones[name].children) mesh.castShadow = false;
  }

  const st = { puff: 0, jump: 0, peek: 0, wind: 0, what: 'low', look: 0, land: false, foot: 0, dust: 0, hurt: 0, time: 0, run: 0, phase: 0, roar: 0, up: 0, toss: 0, both: false, dizzy: 0, kind: 0 };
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

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0, level = Math.floor(stuck * 2.99), enter = 1, windup = 0, next = '' }) {
    st.time += dt;
    const t = st.time;
    st.run = near(st.run, Math.min(1, Math.max(0, walk) / 2), 9, dt);
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    st.wind = near(st.wind, windup, 15, dt);
    if (windup > 0 && next) st.what = next;
    if (slam || throwing) { st.both = slam && st.up > 0.3; st.toss = 1; } else st.toss = Math.max(0, st.toss - dt * 1.9);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    const { run, dizzy: dz, kind: k } = st;
    const wind = st.wind * (1 - dz) * (1 - k) * (st.toss > 0 ? 0 : 1);
    const lob = st.what === 'bar';
    // とうじょう: どすんと とびおりて 粉がまい、両手をあげて いばる
    const come = (from, to) => Math.min(1, Math.max(0, (enter - from) / (to - from)));
    const fall = 1.7 * (1 - come(0, 0.34) ** 2);
    const land = enter < 1 && enter > 0.34 ? Math.exp(-(enter - 0.34) * 9) * Math.cos((enter - 0.34) * 22) : 0;
    const boast = enter < 1 ? Math.sin(Math.PI * come(0.46, 1)) : 0;
    if (enter < 0.34) st.land = true;
    else if (st.land) {
      st.land = false;
      flour.puff(a.set(0, 0.08, 0.1), 26, 1.5, 0.35, 2.6, 0.9);
    }
    // のこりが少ないと、かごを ちらちら ふりかえる
    st.look = near(st.look, level >= 2 && !dizzy && !kind && wind < 0.1 && Math.sin(t * 1.7) > 0.72 ? 1 : 0, 9, dt);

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
      foot.position.set(rest.x, rest.y + fall + fy * run - ANKLE + ANKLE * cs + edge * sn, rest.z + fz * run + edge + ANKLE * sn - edge * cs);
      foot.rotation.x = tip;
    }

    const step = Math.floor(st.phase * 2); // 足がつくたびに、粉が まう
    if (step !== st.foot && run > 0.5) flour.puff(a.set(step ? -0.27 : 0.27, 0.05, 0.12), 3, 0.35, 0.18, 1.0, 0.55);
    st.foot = step;

    // --- 体。ふんだ足に おなかの重さが のって沈み、肩は足と反対にゆれる ---
    const breath = Math.sin(t * 2.2);
    const drop = Math.cos(2 * turn - 1.1);
    const toss = st.toss > 0 ? Math.sin(Math.min(1, (1 - st.toss) * 2.6 + 0.35) * Math.PI) : 0; // 投げる いきおい
    const { rest } = Body.userData;
    Body.position.set(rest.x + 0.055 * run * side, rest.y - 0.038 * run * drop + 0.006 * breath - 0.02 * dz + fall - 0.10 * land - 0.045 * wind, rest.z);
    Body.rotation.set(
      0.10 * run + 0.10 * st.roar - 0.14 * st.up + (lob ? -0.10 : 0.24) * toss + (lob ? 0.16 : -0.10) * wind - 0.26 * hurt - 0.10 * boast + 0.12 * k * Math.max(0, Math.sin(t * 2.6)),
      0.17 * run * swing + (st.both ? 0 : 0.34) * toss - (st.what === 'wall' ? 0 : 0.42) * wind - 0.12 * st.look,
      -0.095 * run * side + 0.10 * dz * (1 - k) * Math.sin(t * 3.4) + 0.05 * k * Math.sin(t * 5),
    );
    const squash = 0.018 * run * drop + 0.05 * hurt + 0.006 * breath + 0.10 * land + 0.035 * wind;
    Body.scale.set(1 + squash, 1 - squash, 1 + squash);
    Head.rotation.set(-0.06 * run - 0.04 * st.roar + 0.10 * st.up - 0.10 * toss - 0.10 * hurt + 0.10 * k * Math.max(0, Math.sin(t * 2.6)), -0.13 * run * swing - 0.2 * toss * (st.both ? 0 : 1) + (st.what === 'wall' ? 0 : 0.36) * wind - 0.75 * st.look, 0.065 * run * side + 0.17 * dz * (1 - k) * Math.sin(t * 3.4 + 0.8));
    Hat.rotation.set(-0.05 * run * Math.sin(2 * turn - 1.6) - 0.12 * hurt, 0, 0.05 * run * side + 0.10 * dz * Math.sin(t * 3.4 + 1.6) - 0.10 * Math.max(dz, k));
    Hat.rotation.x -= 0.10 * wind;
    Hat.position.y = Hat.userData.rest.y + 0.16 * Math.max(0, -land) + 0.10 * fall + 0.012 * run * Math.max(0, Math.sin(2 * turn - 2)) + 0.05 * hurt;
    Knot.rotation.set(-0.25 * run * Math.max(0, drop), 0, 0.10 * Math.sin(t * 4.3));
    const light = 1 + 1.3 * stuck; // 軽くなった かごは、よく はねる
    Basket.rotation.set(0.10 * toss - 0.06 * wind + 0.035 * light * run * Math.sin(2 * turn - 2), 0, 0.045 * light * run * Math.sin(turn - 0.7));

    // --- うで ---
    for (const arm of arms) {
      const mine = arm === left; // パンを投げるほう
      lean(arm, mine ? POSE.club : POSE.pin, 1);
      arm.at.z += arm.s * -0.13 * run * swing;
      arm.at.y += 0.030 * run * Math.sin(2 * turn - 1.8) + 0.012 * breath + 0.05 * st.roar;
      if (st.what !== 'wall') lean(arm, mine ? (lob ? POSE.scoop : POSE.cock) : POSE.aim, wind);
      lean(arm, POSE.high, Math.max(st.up, boast, st.what === 'wall' ? wind : 0));
      if (st.toss > 0 && (mine || st.both)) {
        const c = 1 - st.toss;
        const go = Math.min(1, c / 0.12) * (1 - Math.min(1, Math.max(0, (c - 0.40) / 0.50)) ** 2); // さっと ふりおろし、ゆっくり もどす
        lean(arm, st.both ? POSE.slam : lob ? POSE.lob : POSE.throw, go);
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
      if (i < used && l.gone === 0 && !dizzy && !kind) crumbs.puff(a.set(l.x + Math.sin(l.lean * D) * 0.7, 0.95 + Math.cos(l.lean * D) * 0.6, -0.55), 6, 0.7, 1.3, 1.3, 0.9);
      l.gone = i < used ? Math.min(1, l.gone + dt * 1.7) : 0;
      const w = (l.lean + 1.6 * run * Math.sin(2 * turn - 2.2 + i)) * D;
      const out = l.gone * 1.5; // くるくる回りながら、上へ とび出す
      l.p.position.set(l.x - Math.sin(-w) * out, 0.16 + Math.cos(w) * out - 0.5 * l.gone * l.gone, l.z + 0.50);
      l.p.rotation.set(-0.05 - 5 * l.gone, ((i % 3) - 1) * 0.55, -w);
      const size = Math.max(0.001, Math.min(1, (1 - l.gone) * 3));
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

    // --- 粉とパンくず ---
    if (slam || throwing) {
      crumbs.puff(a.copy(left.at).setY(left.at.y + 0.4), 5, 0.6, 1.0, 1.2, 0.9);
      flour.puff(a, 6, 0.5, 0.25, 1.5, 0.7);
      if (st.both) flour.puff(a.set(0.6, 0.6, 0.5), 8, 0.7, 0.25, 1.8, 0.8);
    }
    if (hurt > 0.5 && st.hurt <= 0.5) flour.puff(a.set(0, 0.85, 0.5), 14, 1.1, 0.5, 2.0, 0.8);
    st.hurt = hurt;
    st.dust += dt * (1 + 2 * wind);
    if (st.dust > 0.34 && enter > 0.5) { // 手と 前かけから、いつも少し こぼれる
      st.dust = 0;
      const arm = Math.random() < 0.5 ? left : right;
      flour.puff(a.copy(arm.at).setY(arm.at.y + 0.30), 1, 0.12, -0.10, 1.0, 1.1);
    }
    flour.update(dt);
    crumbs.update(dt);
    // あせ。パンが のこり少なくなると とぶ
    const fret = level >= 2 && !kind ? 1 : 0;
    for (const o of sweat) {
      o.at = (o.at + dt * 1.1) % 1;
      const far = 1 + 0.45 * o.at;
      o.p.position.set(o.x * far * 1.18, o.y + 0.26 * o.at - 0.42 * o.at * o.at, o.z * far);
      o.p.rotation.z = -Math.sign(o.x) * (0.9 - 1.4 * o.at);
      o.p.scale.setScalar(Math.max(0.001, fret * 1.3 * Math.sin(Math.min(1, o.at * 1.15) * Math.PI)));
      o.p.visible = Boolean(fret) && dz < 0.5;
    }

    // --- 顔。目は動かない点。1 本まゆの波で、気もちを ぜんぶ 出す ---
    const calm = (1 - dz) * (1 - k);
    st.jump = near(st.jump, Math.max(hurt > 0.2 ? 1 : 0, 0.45 * toss) * calm, 22, dt);
    st.peek = near(st.peek, st.look ? -1 : wind > 0.1 || st.roar > 0.5 ? 0 : Math.sign(Math.sin(t * 0.8)) * (Math.abs(Math.sin(t * 0.8)) > 0.75 ? 1 : 0), 14, dt);
    const worry = calm * (1 - wind) * st.look;
    const cocky = calm * (1 - worry) * Math.max(level >= 1 ? 0.75 + 0.25 * Math.sin(t * 2.6) : 0, 0.7 * st.roar, st.up) * (1 - 0.6 * wind); // 怒ると、かた方だけ 上がる
    const blink = calm > 0.9 && hurt < 0.1 && Math.sin(t * 0.9) > 0.995 ? 1 : 0;
    const glare = calm * (1 - st.jump) * (1 - worry); // ふだんから、まん中の下がった V の字で にらむ。怒るほど 急になる
    const steep = 0.135 + 0.045 * level + 0.05 * st.roar + 0.02 * wind;
    const press = calm * (0.004 * wind + 0.006 * st.roar + 0.018 * blink) * (1 - st.jump);
    brow.set((u) => {
      const far = Math.abs(u);
      const v = Math.min(1, Math.max(0, (u - 0.28) / 0.45));
      const temple = Math.min(1, Math.max(0, (far - 0.62) / 0.38));
      const y = 0.004 * Math.sin(u * 3 - t * 2.2) - press
        + glare * (-0.032 - 0.004 * level + steep * (Math.min(0.66, Math.sqrt(u * u + 0.004)) - 0.34))
        + 0.016 * wind * Math.sin(u * 5 - t * 15) + 0.020 * boast * Math.sin(u * 4 - t * 18)
        + cocky * 0.050 * v * v * (3 - 2 * v)
        + st.jump * (0.095 + 0.018 * Math.cos(u * 3))
        + worry * 0.050 * (0.8 - 1.7 * far)
        + dz * (1 - k) * (0.030 + 0.042 * Math.sin(u * 5.5 - t * 7))
        + k * (0.062 - 0.050 * u * u + 0.006 * Math.sin(t * 5));
      return y * (1 - 0.75 * temple * temple * (3 - 2 * temple)); // はしは こめかみに ついたまま
    }, 0.030 * st.jump);
    for (const { s, eye, dot, cross, cheek, mus } of eyes) {
      const size = 1 + 0.45 * st.jump + 0.18 * k + 0.10 * worry - 0.14 * wind;
      dot.scale.set(size, size * (blink ? 0.12 : 1), 1);
      dot.visible = dz * (1 - k) < 0.5;
      eye.position.x = eye.userData.rest.x + 0.016 * st.peek * calm;
      cross.visible = !dot.visible;
      cross.rotation.z = 0.25 * s * Math.sin(t * 7);
      cheek.scale.setScalar(Math.max(0.001, k * (1 + 0.05 * Math.sin(t * 5))));
      cheek.visible = k > 0.02;
      mus.rotation.z = s * (0.035 * Math.sin(t * 3.1) + 0.05 * run * drop + 0.10 * st.roar + 0.08 * wind * Math.sin(t * 15) + 0.14 * boast + 0.16 * st.jump - 0.20 * Math.max(dz, k)); // 負けると、ひげも たれる
    }
    // 怒ると、鼻から ふんっと 粉をふく
    st.puff = level >= 1 && calm > 0.9 && enter >= 1 ? st.puff + dt : 0;
    if (st.puff > 1.7) {
      st.puff = 0;
      for (const s of [-1, 1]) flour.puff(a.set(s * 0.12, 1.16 + Body.position.y - Body.userData.rest.y, 0.80), 4, 0.35, -0.10, 1.5, 0.6);
    }
  }
  act.dispose = () => { flour.mesh.dispose(); crumbs.mesh.dispose(); brow.mesh.skeleton.dispose(); };
  return act;
}

/** ころがってくる 太いバゲット */
function rolling({ geoOf, material }) {
  const root = new Group();
  const loaf = new Group();
  const R = 0.475;
  const mesh = new Mesh(geoOf('Roll'), material('Crust', 'Roll'));
  mesh.castShadow = mesh.receiveShadow = true;
  loaf.add(mesh);
  loaf.position.y = R;
  root.add(loaf);
  loaf.rotation.x = Math.random() * 6;
  return { root, update(dt) { loaf.rotation.x += dt * 6; } };
}

export default {
  url: new URL('../models/boss_paris.glb', import.meta.url).href,
  surface: {
    Coat: ['coat', { size: 0.52, depth: 1.0 }], Skin: ['cotton', { size: 0.8, depth: 0.7 }], Leg_Skin: 'twill',
    MusL_Leather: ['coat', { size: 0.35, depth: 0.5 }], MusR_Leather: ['coat', { size: 0.35, depth: 0.5 }], Brow_Coat: ['coat', { size: 0.35, depth: 0.5 }], Body_Leather: ['leather', { size: 0.6 }],
    Crust: 'crust', Loaf_Crust: ['crust', { size: 0.7 }], Wood: ['wood', { size: 0.7 }], Wicker: ['wood', { size: 0.35, depth: 0.6 }], Gold: 'metal', Steel: ['metal', { size: 0.5 }],
  },
  sway: 1.1,
  bones,
  drops: {
    low: { make: rolling, from: [-2.4, 3.2] },
    bar: { bone: 'Rack', size: 1, from: [-2.4, 2.4] },
    wall: { bone: 'Tower', size: 1, from: [0, 3.4] },
  },
  rig,
};
