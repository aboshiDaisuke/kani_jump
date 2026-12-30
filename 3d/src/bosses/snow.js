// ゆきだるま だいおう (雪)。下の雪玉を ころがして追ってきて、雪玉を横一列に ころがす。とびこえるたびに とけて、小さくなる。
import { BufferAttribute, InstancedMesh, Matrix4, Mesh, MeshBasicMaterial, Object3D, SkinnedMesh } from 'three';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const bones = {
  Body: null, Base: 'Body', Ball: 'Base', Torso: 'Body', TorsoDrip: 'Torso', Head: 'Torso', HeadDrip: 'Head', Nose: 'Head', Crown: 'Head', ShardA: 'Crown', ShardB: 'Crown',
  EyeL: 'Head', EyeR: 'Head',
  Puddle: null, Slush: 'Puddle', Mini: null, MiniL: 'Mini', MiniR: 'Mini',
};
const D = Math.PI / 180;
const ROUND = 0.52 * 3.4; // 下の雪玉の半径 (m)。道の上を すべらないように ころがす
const DRIPS = [[-0.36, 0.95, 0.42], [0.40, 0.90, 0.36], [0.06, 1.0, 0.50], [-0.50, 0.7, 0.10], [0.52, 0.72, 0.16], [-0.22, 1.0, 0.46], [0.30, 1.05, 0.42], [-0.44, 0.6, 0.34], [0.46, 0.62, 0.34], [0.20, 0.7, 0.50]]; // しずくの落ちる所
const POOLS = [[0.95, 0.78, 1.1], [-1.12, 0.55, 0.9], [1.22, 0.10, 0.8], [-0.62, 1.12, 0.75], [0.25, 1.26, 0.6]]; // とけるたびに ふえる水たまり [x, z, 大きさ]
const FLAKES = 30;
const WISPS = 6; // 片目の 火の粉の数
// 目の火。大きさ (よこ・たて)、くぼみの まん中 [横, 高さ] と まわる半径
const FIRE = [{ name: 'EyeL', wide: 0.250, tall: 0.300, mid: [0, 0.105], orbit: 0.086 }, { name: 'EyeR', wide: 0.172, tall: 0.235, mid: [-0.012, 0.090], orbit: 0.060 }];
const TAU = Math.PI * 2;
const hash = (i, k) => { const v = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return v - Math.floor(v); };
/** 技ごとの うで [ひらき (0 = 真上、90 = 真横), ひじ, 前へ おし出す角度]。[左, 右 (王しゃく)] */
const WIND = {
  mover: [[116, 18, -40], [112, 18, -40]], // 雪玉を かき集める
  low: [[84, 40, 10], [20, 6, -8]], // 王しゃくを ふりかぶる
  bar: [[96, 50, 48], [66, 10, -62]], // 横へ ひきしぼる
};
const HIT = {
  mover: [[74, 8, 74], [74, 8, 74]],
  low: [[100, 24, -20], [104, 26, 70]], // 地面を どすんと つく
  bar: [[80, 30, -36], [70, 4, 84]], // なぎはらう
};
const smooth = (v) => { const t = Math.min(1, Math.max(0, v)); return t * t * (3 - 2 * t); };

/** もえて ゆれる火の材質。根もとは動かず、先ほど 大きく ゆれる */
function burning(phase) {
  const uniforms = { uTime: { value: 0 } };
  const m = new MeshBasicMaterial({ vertexColors: true });
  m.onBeforeCompile = (s) => {
    s.uniforms.uTime = uniforms.uTime;
    s.vertexShader = `uniform float uTime;\n${s.vertexShader}`.replace('#include <begin_vertex>', `#include <begin_vertex>
      float high = max(position.y, 0.0);
      transformed.x += high * (0.16 * sin(high * 5.0 - uTime * 9.0 + ${phase.toFixed(1)} + position.x * 3.0) + 0.05 * sin(high * 11.0 - uTime * 17.0));
      transformed.y *= 1.0 + 0.13 * sin(uTime * 12.0 + ${phase.toFixed(1)} + position.x * 9.0) * high;`);
  };
  m.customProgramCacheKey = () => `snow-fire-${phase}`;
  return { m, uniforms };
}

function rig({ bones, geoOf, material, piece }) {
  const cape = createLimb(geoOf('Cape'), material('Silk', 'Cape'), 6);
  cape.root.rotation.x = Math.PI; // さかさに作ってあるので、下へ たらす
  cape.root.position.y = 1.125 - 0.68; // Torso の付け根から
  bones.Torso.add(cape.root);
  // ふち・ししゅう・つららも、マントと同じ骨で しなう
  const long = geoOf('Cape').boundingBox.max.y / 6;
  for (const [bone, kind] of [['CapeFur', 'Fur'], ['CapeIce', 'Leather'], ['CapeSew', 'Gold'], ['CapeStar', 'Leaf']]) {
    const geo = geoOf(bone);
    if (!geo.attributes.skinIndex) follow(geo, long, 6);
    const m = new SkinnedMesh(geo, material(kind, bone));
    m.frustumCulled = false;
    m.castShadow = m.receiveShadow = kind === 'Fur';
    m.bind(cape.root.skeleton, new Matrix4());
    cape.root.add(m);
  }
  // すける氷と、中の光
  const glass = material('Iceglass', 'Crown');
  Object.assign(glass, { transparent: true, opacity: 0.6, roughness: 0.10 });
  glass.emissive.set(0x1f7fe0);
  glass.emissiveIntensity = 0.16;
  const light = material('Icelight', 'Crown');
  light.emissive.set(0x6fd4ff);
  const flakes = new InstancedMesh(geoOf('Flake'), light, FLAKES);
  flakes.frustumCulled = false;
  bones.Body.parent.add(flakes);
  const flake = new Object3D();
  // 目: 暗い くぼみの おくの火と、火の粉
  const eyes = FIRE.map((o, i) => {
    const bone = bones[o.name];
    const pit = new MeshBasicMaterial({ vertexColors: true });
    for (const mesh of bone.children) Object.assign(mesh, { material: pit, castShadow: false });
    const { m, uniforms } = burning(i * 2.4);
    const flame = new Object3D().add(...['FlameO', 'FlameM', 'FlameC'].map((name) => new Mesh(geoOf(name), m)));
    const wisps = new InstancedMesh(geoOf('Wisp'), new MeshBasicMaterial({ vertexColors: true }), WISPS);
    wisps.frustumCulled = false;
    bone.add(flame, wisps);
    return { ...o, pit, m, uniforms, flame, wisps, fire: 0, lean: 0 };
  });
  const glare = { x: 0 };
  const arms = [-1, 1].map((side) => {
    const arm = piece('Arm');
    const fore = piece('Fore');
    for (const [to, name] of [[arm, 'ArmSnow'], [fore, 'ForeSnow']]) { // つもった雪は 上がわに来るよう、左右で鏡にする
      const snow = piece(name);
      snow.scale.x = side;
      to.add(snow);
    }
    arm.rotation.order = 'YXZ';
    arm.position.set(side * 0.475, 1.005 - 0.68, 0.13);
    fore.position.y = 0.36;
    arm.add(fore);
    bones.Torso.add(arm);
    let staff = null;
    if (side > 0) {
      staff = piece('Scepter');
      staff.position.set(0, 0.42, 0.05);
      staff.rotation.order = 'ZYX';
      fore.add(staff);
    }
    return { side, arm, fore, staff };
  });
  const drops = DRIPS.map(([x, y, z], i) => {
    const d = piece('Drop');
    d.position.set(x, y, z);
    bones.Body.add(d);
    return { d, x, y, z, at: i * 0.23 };
  });
  const pools = POOLS.map(([x, z, size], i) => {
    const p = piece('Pool');
    p.position.set(x, 0, z);
    p.rotation.y = i * 1.9;
    bones.Puddle.add(p);
    return { p, size, grow: 0 };
  });
  const shards = [[bones.ShardA, 1, 1], [bones.ShardB, -1, 2]].map(([b, side, level]) => ({ b, side, level, fall: 0 }));
  const st = { wind: 0, what: 'mover', whirl: 0, snow: 0, time: 0, phase: 0, run: 0, roar: 0, up: 0, toss: 0, dizzy: 0, kind: 0, melt: 0, pop: 0 };

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0, level = Math.floor(stuck * 2.99), enter = 1, windup = 0, next = '' }) {
    st.time += dt;
    const t = st.time;
    st.melt = near(st.melt, stuck, 5, dt);
    const m = st.melt;
    st.phase += (walk * dt) / (ROUND * (1 - 0.45 * m));
    st.run = near(st.run, Math.min(1, Math.abs(walk) / 5), 5, dt);
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    st.wind = near(st.wind, windup, 16, dt);
    if (windup > 0 && WIND[next]) st.what = next;
    st.toss = slam || throwing ? 1 : Math.max(0, st.toss - dt * 1.7);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.pop = kind ? Math.min(1, st.pop + dt * 1.5) : 0;
    const { dizzy: d, run, phase: f } = st;
    // 投げる: ぐっと ちぢんで → とびあがり → どすんと落ちて つぶれる
    const p = 1 - st.toss;
    const live = st.toss > 0;
    const hop = live ? Math.sin(smooth(p / 0.45) * Math.PI) * 0.17 : 0;
    const land = live ? Math.sin(smooth((p - 0.38) / 0.45) * Math.PI) * 0.11 : 0;
    const fling = live ? Math.sin(smooth(p / 0.6) * Math.PI) : 0;
    const wind = smooth(st.wind) * (1 - fling) * (1 - d);
    const { what } = st;
    const twist = what === 'bar' ? -0.42 * wind + 0.50 * fling : what === 'low' ? -0.12 * wind + 0.14 * fling : 0;
    // とうじょう: 雪玉が ふくらみ、胴・頭・王冠の順に 上から どすんと乗る
    const come = (from, to) => Math.min(1, Math.max(0, (enter - from) / (to - from)));
    const [inBall, inTorso, inHead, inCrown, inArms] = [come(0, 0.28), come(0.14, 0.42), come(0.32, 0.58), come(0.50, 0.76), come(0.60, 0.90)];
    const thud = [0.42, 0.58, 0.76].reduce((sum, at) => sum + (enter < 1 && enter > at ? Math.exp(-(enter - at) * 14) * Math.cos((enter - at) * 30) : 0), 0);
    const seen = (v) => Math.max(0.001, Math.min(1, v * 5));
    const fret = level >= 2 && !kind ? 0.006 * Math.sin(t * 38) * (1 - d) : 0; // のこり少ないと、ぶるぶる あせる

    // ころがる雪玉の上で、重い体が つりあいを取る。上へいくほど おくれて ゆれる
    const sway = (lag) => Math.sin(f - lag) * run;
    const bump = (lag) => Math.sin(2 * f - lag) * run;
    const breath = Math.sin(t * 2.4) * (1 - run);
    const flat = land + 0.10 * hurt + 0.075 * wind + 0.09 * thud;
    bones.Body.position.y = hop;
    const swell = inBall < 1 ? Math.max(0.001, 1 - (1 - inBall) ** 2 * Math.cos(inBall * 7)) : 1;
    bones.Base.scale.set(1 + 0.13 * m + flat * 0.7, 1 - 0.20 * m - flat, 1 + 0.13 * m + flat * 0.7).multiplyScalar(swell);
    bones.Ball.rotation.x = f;
    const torso = bones.Torso;
    torso.position.set(0.030 * sway(0.2) + fret, torso.userData.rest.y - 0.215 * m - flat * 0.9 + 0.030 * bump(0) + 0.006 * breath + 1.5 * (1 - inTorso ** 2), 0.02 * run);
    torso.rotation.set(0.05 * run + 0.07 * st.roar + 0.03 * bump(0.5) + (what === 'bar' ? 0.08 : 0.22) * fling - 0.14 * st.up + (what === 'mover' ? 0.16 : -0.05) * wind - 0.16 * hurt, 0.10 * sway(0.9) + twist, -0.085 * sway(0) + 0.10 * d * Math.sin(t * 3.2));
    const puff = 0.012 * breath + 0.5 * flat;
    torso.scale.set(1 + 0.07 * m + puff, 1 - 0.13 * m - puff, 1 + 0.07 * m + puff).multiplyScalar(seen(inTorso));
    const head = bones.Head;
    head.position.y = head.userData.rest.y - 0.045 * m + 0.014 * bump(1.0) - 0.030 * wind + 1.3 * (1 - inHead ** 2);
    head.scale.setScalar(seen(inHead));
    head.rotation.set(-0.03 * run - 0.05 * st.roar - 0.035 * bump(1.2) - 0.10 * fling + 0.10 * m - (what === 'mover' ? 0.20 : 0.04) * wind - 0.10 * hurt, 0.05 * Math.sin(t * 1.3) - 0.06 * sway(1.6) - 0.55 * twist, 0.075 * sway(1.0) + 0.02 * Math.sin(t * 1.9) + 0.17 * d * Math.sin(t * 3.2 - 0.8));
    // にんじんの鼻。体より おくれて ゆれ、とけると だらりと たれる
    bones.Nose.rotation.set(0.62 * smooth(m * 1.1) + 0.05 * bump(2.2) + 0.03 * Math.sin(t * 2.4 - 1) + 0.16 * hurt * Math.sin(t * 26), 0.06 * sway(2.0) - 0.4 * twist, 0);
    // とけて、しずくが 表面に うき出し、王冠が ずり落ちる
    bones.HeadDrip.scale.setScalar(mix(0.86, 1.02, smooth(m * 1.5)));
    bones.TorsoDrip.scale.setScalar(mix(0.84, 1.02, smooth(m * 1.9)));
    const slip = smooth((m - 0.12) / 0.8);
    const crown = bones.Crown;
    crown.position.set(-0.05 * slip, crown.userData.rest.y - 0.065 * slip + 0.012 * bump(1.8) + 0.05 * hop + 1.2 * (1 - inCrown ** 2), crown.userData.rest.z + 0.095 * slip);
    crown.rotation.set(0.10 * slip + 0.03 * bump(1.8), 0, 0.36 * slip + 0.03 * sway(1.6) + 0.06 * d * Math.sin(t * 6.4));
    crown.scale.set(1 + 0.26 * slip, 1 + 0.05 * slip, 1 + 0.26 * slip);

    if (inCrown < 1) crown.scale.setScalar(seen(inCrown));
    for (const o of shards) { // 段が進むと、王冠の氷が 1 本ずつ折れて落ちる
      o.fall = level < o.level || kind ? 0 : Math.min(1, o.fall + dt * 1.2);
      const { b, side, fall } = o;
      const { rest } = b.userData;
      b.position.set(rest.x + side * 0.75 * fall, rest.y + 0.75 * fall - 2.9 * fall * fall, rest.z + 0.25 * fall);
      b.rotation.set(2.2 * fall, 0, -side * 5.5 * fall);
      b.visible = fall < 1;
    }

    for (const { side, arm, fore, staff } of arms) {
      const wave = Math.sin(t * 2.2 + side);
      const lift = Math.max(st.up, 0.75 * st.roar) * (1 - fling);
      const pose = (table, k, from) => mix(from, table[what][side > 0 ? 1 : 0][k], table === HIT ? fling : wind);
      const out = pose(HIT, 0, pose(WIND, 0, mix(80, 58, lift))) + 4 * wave - side * 9 * sway(0.5) + 20 * m * (1 - lift) + d * 12 * Math.sin(t * 5 + side); // 0 = 真上、90 = 真横
      const bend = pose(HIT, 1, pose(WIND, 1, mix(44, 26, lift))) + 5 * Math.sin(t * 2.2 + side - 0.8) - 14 * m;
      const push = pose(HIT, 2, pose(WIND, 2, 8 - 16 * st.up)); // 前へ おし出す
      arm.scale.setScalar(Math.max(0.001, 1 - (1 - inArms) ** 2 * Math.cos(inArms * 6)));
      arm.rotation.set(0, -side * push * D, -side * out * D);
      fore.rotation.set(0, 0, side * bend * D);
      if (staff) staff.rotation.set(0, 0, side * (out - bend) * D - (0.10 + 0.55 * fling + 0.25 * m) * side + 0.05 * wave);
    }
    // マント: 走ると うしろへ なびき、すそほど大きく はためく
    const spread = Math.max(0.001, Math.min(1, inArms * 1.6));
    cape.root.scale.set(spread, (1 - 0.10 * m) * Math.max(0.001, inArms), spread);
    cape.bones.forEach((b, j) => b.rotation.set(j ? (1.0 + 5.5 * run + 5 * hop / 0.17 + 2.5 * wind + 1.6 * m + (0.6 + 2.6 * run) * Math.sin(t * (2.6 + 5 * run) - j * 0.8)) * D : 0, 0, j ? (0.5 + 1.2 * run) * D * Math.sin(t * 2.1 - j * 0.6) : 0));

    // 水たまりは、とびあがっても 道に のこる
    const { parent } = bones.Puddle;
    const wet = smooth(m * 1.15);
    bones.Puddle.visible = m > 0.02 && !kind;
    bones.Puddle.position.y = -parent.position.y / parent.scale.y + 0.004;
    bones.Puddle.scale.set(0.45 + 0.62 * wet, 0.3 + 0.7 * wet, 0.45 + 0.62 * wet);
    bones.Slush.scale.set(0.72 + 0.30 * wet, Math.max(0.01, wet), 0.72 + 0.30 * wet);
    pools.forEach((o, i) => {
      o.grow = near(o.grow, m > (i + 0.6) / (POOLS.length + 0.6) ? 1 : 0, 5, dt);
      o.p.scale.setScalar(Math.max(0.001, o.grow * o.size));
    });
    drops.forEach((o, i) => {
      o.at = (o.at + dt * (0.5 + 0.7 * m)) % 1;
      const y = (o.y - 0.20 * m) - 0.9 * Math.max(0, o.at - 0.35) ** 2 * 2.6;
      o.d.visible = m > 0.08 && i < 3 + 9 * m && y > 0.03 && !kind;
      o.d.position.set(o.x * (1 + 0.1 * m), y, o.z * (1 + 0.1 * m));
      o.d.scale.setScalar(Math.min(1, o.at * 3) * (0.7 + 0.5 * m));
    });

    // 粉雪。いつもは はらはら、技のまえと 近づいたときは うずをまく
    const storm = Math.max(wind, 0.6 * st.roar, 0.8 * fling, enter < 1 ? 1 : 0);
    st.whirl += dt * (0.35 + 3.6 * storm);
    st.snow += dt * (0.15 + 0.10 * run);
    for (let i = 0; i < FLAKES; i++) {
      const [h, a, r] = [(hash(i, 1) + st.snow * (0.7 + 0.6 * hash(i, 2))) % 1, hash(i, 3) * TAU + st.whirl * (0.7 + 0.6 * hash(i, 4)), 0.72 + 0.50 * hash(i, 5)];
      flake.position.set(Math.sin(a) * r + 0.06 * Math.sin(t * 1.7 + i), mix(2.35, 0.03, h), Math.cos(a) * r - 0.35 * run * h);
      flake.rotation.set(t * (0.6 + hash(i, 6)) + i, t * 1.1 + i * 2, 0);
      flake.scale.setScalar((0.55 + 0.65 * hash(i, 7)) * Math.min(1, h * 8, (1 - h) * 8));
      flake.updateMatrix();
      flakes.setMatrixAt(i, flake.matrix);
    }
    flakes.instanceMatrix.needsUpdate = true;
    light.emissiveIntensity = (0.55 + 0.15 * Math.sin(t * 2.6)) * (1 - 0.5 * m) + 1.5 * wind + 0.8 * fling;

    // 目の火。ための間は 大きく もえあがり、当たると消えて、また つく。目を回すと 火の玉になって まわる
    const alert = Math.max(wind, 0.5 * st.roar, fling);
    glare.x = near(glare.x, alert > 0.3 ? 0 : Math.sign(Math.sin(t * 0.7)) * Math.max(0, Math.sin(t * 1.4)) ** 0.3, 6, dt); // ときどき 横目
    eyes.forEach((o, i) => {
      const blink = Math.sin(t * 0.9) > 0.997 ? 0.75 : 0;
      const cough = i && level >= 2 ? 0.55 * Math.max(0, Math.sin(t * 7) * Math.sin(t * 2.3)) : 0; // とけると、小さい火は 消えそうになる
      const lit = come(0.46, 0.58) * (1 + 0.5 * Math.sin(Math.PI * come(0.46, 0.80))); // 頭が乗ると、ぼっと つく
      const goal = hurt > 0.25 ? 0 : (1 + 0.16 * level + 0.65 * wind + 0.30 * st.roar + 0.5 * fling) * (1 - blink) * (1 - cough) * lit;
      o.fire = near(o.fire, goal, hurt > 0.25 ? 30 : 12, dt);
      o.lean = near(o.lean, -0.25 * glare.x + 0.8 * twist - 0.35 * sway(1.4), 8, dt);
      const size = o.fire * (1 - d);
      o.flame.visible = size > 0.02;
      o.flame.scale.set(o.wide * Math.sqrt(size), o.tall * size, o.wide * 0.55);
      o.flame.position.set(0.018 * glare.x, 0, 0.14 * Math.max(0, size - 1));
      o.flame.rotation.set(0.50 - 0.40 * fling, 0, o.lean);
      o.uniforms.uTime.value = t * (1 + 0.5 * alert);
      o.pit.color.setScalar(0.35 + 0.65 * Math.min(1.5, Math.max(o.fire, 0.8 * d)));
      for (let j = 0; j < WISPS; j++) {
        const up = (hash(j, 8 + i) + t * (0.55 + 0.4 * alert)) % 1; // のぼる 火の粉
        const a = (i ? -1 : 1) * t * 9 - j * 0.60 * (i ? -1 : 1); // しっぽを引いて まわる
        const far = 0.7 * o.wide * (hash(j, 5) - 0.5);
        flake.position.set(
          mix(far * (1 - 0.4 * up) + 0.02 * Math.sin(t * 5 + j), o.mid[0] + Math.cos(a) * o.orbit, d),
          mix(o.tall * (0.35 + 1.15 * up), o.mid[1] + Math.sin(a) * o.orbit, d),
          mix(0.05 + 0.15 * up, 0.080, d),
        );
        const spark = hurt > 0.25 ? (j ? 0 : 1.6) : Math.min(1, o.fire) * Math.sin(Math.PI * up) * 0.7; // 消えても、火だねが 1 つ のこる
        if (hurt > 0.25 && !j) flake.position.set(0, 0.03, 0.03);
        flake.rotation.set(0, 0, 0);
        flake.scale.setScalar(Math.max(0.0001, o.wide * mix(0.085 * spark, 0.13 * (1 - j / (WISPS + 1)), d)));
        flake.updateMatrix();
        o.wisps.setMatrixAt(j, flake.matrix);
      }
      o.wisps.instanceMatrix.needsUpdate = true;
    });

    // まけたら、大きな体が しゅっと消えて、小さな雪だるまが ぽんと出る
    const gone = smooth(st.pop / 0.22);
    bones.Body.visible = gone < 0.98;
    bones.Body.scale.set(1 - 0.75 * gone, Math.max(0.02, 1 - gone), 1 - 0.75 * gone);
    const mini = bones.Mini;
    const grow = Math.max(0, (st.pop - 0.14) / 0.86);
    mini.visible = grow > 0;
    const spring = grow >= 1 ? 1 : 1 - Math.exp(-7 * grow) * Math.cos(grow * 17);
    const step = Math.abs(Math.sin(t * 5));
    mini.scale.set(1.02 * Math.max(0.01, 2 - spring) ** 0.3 * Math.min(1, grow * 7), Math.max(0.01, spring) * (0.96 + 0.05 * step), 1.02 * Math.min(1, grow * 7));
    mini.position.y = 0.07 * step * st.kind;
    mini.rotation.z = 0.07 * Math.sin(t * 5);
    bones.MiniR.rotation.z = 0.55 + 0.42 * Math.sin(t * 10);
    bones.MiniL.rotation.z = 0.10 + 0.10 * Math.sin(t * 5);
  }
  act.dispose = () => {
    cape.dispose();
    flakes.dispose();
    for (const { pit, m, wisps } of eyes) {
      pit.dispose();
      m.dispose();
      wisps.material.dispose();
      wisps.dispose();
    }
  };
  return act;
}

/** 布と いっしょに しなう物に、同じ骨の番号を付ける (createLimb と同じ分け方) */
function follow(geo, step, joints) {
  const { position } = geo.attributes;
  const index = new Uint16Array(position.count * 4);
  const weight = new Float32Array(position.count * 4);
  for (let i = 0; i < position.count; i++) {
    const at = Math.min(joints - 1, Math.max(0, position.getY(i) / step - 0.5));
    const k = Math.floor(at);
    index.set([k, Math.min(joints - 1, k + 1), 0, 0], i * 4);
    weight.set([1 - (at - k), at - k, 0, 0], i * 4);
  }
  geo.setAttribute('skinIndex', new BufferAttribute(index, 4));
  geo.setAttribute('skinWeight', new BufferAttribute(weight, 4));
}

export default {
  url: new URL('../models/boss_snow.glb', import.meta.url).href,
  surface: {
    Skin: ['snow', { size: 0.8, depth: 0.8 }], Leather: ['ice', { depth: 0.8 }], Iceglass: ['ice', { size: 0.7, depth: 0.5 }],
    Bark: ['wood', { size: 0.6 }], Coal: ['stone', { size: 0.5 }], Carrot: ['skin', { size: 0.7 }],
    Fur: ['coat', { size: 0.45 }], Silk: 'silk', Knit: 'cotton', Gold: 'metal',
  },
  sway: 1.0,
  shrink: 0.65,
  bones,
  drops: {
    mover: { bone: 'Roll', size: 1, from: [0, 1.6], roll: 0.67 }, // roll: ころがる玉の半径
    low: { bone: 'Spikes', size: 1, rise: 1.1 }, // 雪の中から つき出る
    bar: { bone: 'Arch', size: 1, from: [2.4, 1.5] },
  },
  rig,
};
