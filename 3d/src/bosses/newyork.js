// かいとう アライグマ (ニューヨーク)。黄色いタクシーで にげながら、うしろへ物を投げる。落とした宝を 6 つ ひろって追いつくと勝ち。
// 車は うしろ (トランク) が +z。アライグマは屋根の上で、こちらを ふり向いている。夜の道でも読めるように、ふちに町の明かりを当てる。
import { AdditiveBlending, CanvasTexture, Group, InstancedMesh, Matrix4, Mesh, MeshBasicMaterial, NormalBlending, Quaternion, Euler, Sprite, SpriteMaterial, Vector3 } from 'three';
import { toyKit } from '../mikuchan.js';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const WHEELS = ['WheelFL', 'WheelFR', 'WheelBL', 'WheelBR'];
const bones = {
  Body: null, Trunk: 'Body', Heap: 'Body', Crown: 'Body', Gems: 'Body', Spill: 'Body',
  Torso: 'Body', Head: 'Torso', BrowL: 'Head', BrowR: 'Head', LidL: 'Head', LidR: 'Head', Grin: 'Head', Oops: 'Head', Hat: 'Head',
  WheelFL: null, WheelFR: null, WheelBL: null, WheelBR: null,
};
const face = { lid: [-0.30, 0.30], brow: [0.20, 0.02] }; // 半分とじた、ずるい目
const D = Math.PI / 180;
const clamp = (v) => Math.min(1, Math.max(0, v));
const smooth = (v) => clamp(v) ** 2 * (3 - 2 * clamp(v));
/** 0→1。すこし行きすぎて もどる */
const over = (v) => { const q = clamp(v) - 1; return 1 + 2.4 * q ** 3 + 1.4 * q * q; };
const TYRE = 0.2 * 3.4; // 道の上でのタイヤの半径 (m)
/** 宝が なくなる順番 (stuck がここまで来たら、ぽんと とび出して消える) */
const LOSE = [['Spill', 0.1], ['Crown', 0.4], ['Gems', 0.72]];
/** 投げる前の ため。arm: [左, 右] の [外への開き, うしろへの引き] (度)、twist・lean: 体のひねりと そり */
const READY = {
  low: { arm: [[46, -16], [96, 24]], twist: -0.40, lean: -0.10 }, // 左手で、肩ごしに
  wall: { arm: [[34, -6], [34, -6]], twist: 0, lean: -0.26 }, // 両手で 高く持ち上げる
  mover: { arm: [[78, 34], [86, -8]], twist: 0.45, lean: 0.08 }, // 右手で、横から ころがす
};
const THROW = {
  low: { arm: [[52, 84], [70, -30]], twist: 0.50, lean: 0.26 },
  wall: { arm: [[40, 88], [40, 88]], twist: 0, lean: 0.36 },
  mover: { arm: [[60, -36], [96, 72]], twist: -0.60, lean: 0.30 },
};

/**
 * 夜の道で黒い服が しずまないように、ふちに町の明かりを当てた材質。左は むらさきのネオン、右は あたたかい街灯。
 * self: 自分の色で光る強さ
 */
const lit = new Map();
let wasLite = null;
function neon(base, rim, self = 0) {
  const key = `${rim} ${self}`;
  if (!lit.has(base)) lit.set(base, {});
  return (lit.get(base)[key] ??= (() => {
    const m = base.clone();
    m.userData.self = { value: self };
    m.onBeforeCompile = (s, r) => {
      base.onBeforeCompile(s, r);
      s.uniforms.uSelf = m.userData.self;
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform float uSelf;')
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          float neonEdge = pow( 1.0 - saturate( dot( normal, normalize( vViewPosition ) ) ), 2.4 );
          totalEmissiveRadiance += mix( vec3( 0.42, 0.34, 1.0 ), vec3( 1.0, 0.66, 0.26 ), smoothstep( -0.45, 0.45, normal.x ) ) * neonEdge * ${rim.toFixed(2)} + diffuseColor.rgb * uSelf;`);
    };
    m.customProgramCacheKey = () => `${base.customProgramCacheKey()}-neon${rim}`;
    return m;
  })());
}

function rig({ bones, eyeUniforms, geoOf, material, piece }) {
  const root = bones.Body.parent;
  const car = new Group(); // 登場のときに、車ごと すべりこむ
  root.add(car.add(bones.Body, ...WHEELS.map((w) => bones[w])));
  const lamp = material('Lamp', 'Body');
  const relight = (from, rim, self) => from.traverse((o) => {
    if (o.isMesh && o.geometry.attributes.color && !lit.has(o.material) && !o.userData.neon) {
      o.material = o.material === lamp ? neon(lamp, 0, 0.9) : neon(o.material, rim, self);
      o.userData.neon = true;
    }
  });
  const limb = (geo, kind, joints, at, parent) => {
    const l = createLimb(geoOf(geo), material(kind, geo), joints);
    l.root.rotation.order = 'ZXY';
    l.root.position.set(...at);
    parent.add(l.root);
    return l;
  };
  const arms = [-1, 1].map((side) => {
    const l = limb('Arm', 'Shiny', 6, [side * 0.135, 0.275, 0.01], bones.Torso); // Torso の付け根から
    const glove = piece('Glove');
    glove.position.y = 0.075;
    glove.scale.set(-side, 1, 1); // 親指は内がわ
    l.bones[5].add(glove);
    return { ...l, side, glove };
  });
  const tail = limb('Tail', 'Skin', 9, [0.07, 0.07, -0.06], bones.Torso);
  // マントは 2 つの材質 (布と、金のふち) を、同じ曲げ方で重ねる
  const capes = piece('Cape').children.map((m) => {
    const l = createLimb(m.geometry, m.material, 8);
    l.root.rotation.order = 'ZXY';
    l.root.position.set(0, 0.335, -0.135);
    bones.Torso.add(l.root);
    return l;
  });
  const antenna = limb('Antenna', 'Steel', 5, [-0.472, 0.425, 0.40], bones.Body);
  const star = piece('AntStar');
  star.position.y = 0.105;
  antenna.bones[4].add(star);
  const drops = [[-0.40, 0.40, 0.10], [0.42, 0.36, 0.08], [-0.30, 0.52, 0.12]].map(([x, y, z], i) => {
    const p = piece('Sweat');
    p.position.set(x, y, z);
    bones.Head.add(p);
    return { p, x, y, z, i };
  });
  for (const w of WHEELS) bones[w].rotation.order = 'ZXY';
  // つぎに投げる物を、手に持って見せる
  const hold = (hand, size, at, turn, ...names) => {
    const g = new Group().add(...names.map((n) => piece(n)));
    const inner = new Group().add(g);
    g.position.set(...at);
    inner.rotation.set(...turn);
    inner.position.set(0, 0.20, 0.05);
    inner.visible = false;
    arms[hand].glove.add(inner);
    return { inner, size };
  };
  const held = {
    low: hold(0, 0.27, [0.2, -0.35, 0], [0, 0, 0.3], 'Can'),
    wall: hold(1, 0.20, [0, -0.2, 0], [0, 0, 0.35], 'Crate'),
    mover: hold(1, 0.30, [0, 0, 0], [0, -1.35, 0], 'Cover', 'Paint'),
  };
  relight(bones.Hat, 1.0, 0.12);
  relight(bones.Head, 0.45, 0.10);
  relight(bones.Torso, 0.95, 0.10);
  relight(bones.Body, 0.30, 0.22);
  for (const w of WHEELS) relight(bones[w], 0.35, 0.05);
  const lights = neon(lamp, 0, 0.9).userData.self;

  // はいきガス・とび出す金貨・きらめき
  const smoke = Array.from({ length: 10 }, (_, i) => {
    const p = new Sprite(glows().puff.clone());
    p.visible = false;
    car.add(p);
    return { p, t: i / 10, side: i % 2 ? 1 : -1 };
  });
  const coins = new InstancedMesh(geoOf('Coin'), material('Gold', 'Coin'), 12);
  coins.frustumCulled = false;
  coins.visible = false;
  car.add(coins);
  const fly = Array.from({ length: 12 }, (_, i) => ({ vx: Math.sin(i * 2.4) * (0.5 + 0.09 * i), vy: 1.9 + 0.17 * ((i * 5) % 7), vz: 0.15 + 0.10 * ((i * 3) % 5), spin: 7 + i }));
  const sparks = [[-0.20, 0.62, 0.70], [0.14, 0.68, 0.72], [0.30, 0.54, 0.74]].map(([x, y, z]) => {
    const p = new Sprite(glows().spark);
    p.position.set(x, y, z);
    bones.Body.add(p);
    return p;
  });
  const glint = new Sprite(glows().spark);
  glint.position.copy(bones.LidR.userData.rest).add(new Vector3(0.10, 0.09, 0.20));
  bones.Head.add(glint);

  const [m4, at, turn, one] = [new Matrix4(), new Vector3(), new Quaternion(), new Vector3()];
  const e3 = new Euler();
  const palm = new Vector3();
  const rest = eyeUniforms.uPupil.value.clone();
  const st = { time: 0, spin: 0, roll: 0, roar: 0, wind: 0, toss: 0, trick: 'low', kindOf: 'low', dizzy: 0, kind: 0, stuck: 0, lean: 0, x: null, laugh: 0, enter: 1, coin: 9, hurt: 0, glint: 9, twist: 0, tilt: 0, sway: 0, lost: LOSE.map(() => 0) };

  function act(dt, { walk = 0, roar = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0, enter = 1, windup = 0, next = '' }) {
    const lite = toyKit().isLite();
    if (wasLite !== lite) { // 画質の段が変わったら、作り直す
      wasLite = lite;
      for (const set of lit.values()) for (const m of Object.values(set)) m.needsUpdate = true;
    }
    st.time += dt;
    const t = st.time;
    st.roll = near(st.roll, Math.min(1, Math.abs(walk) / 6), 6, dt);
    st.roar = near(st.roar, roar, 8, dt);
    if (slam || throwing) {
      st.toss = 1;
      st.kindOf = throwing ? 'low' : st.trick === 'low' ? 'wall' : st.trick;
      st.wind = 0;
    } else {
      st.toss = Math.max(0, st.toss - dt * 1.7);
      if (windup > 0 && READY[next]) {
        if (st.wind < 0.02) st.glint = 0;
        st.trick = next;
      }
      st.wind = near(st.wind, st.toss > 0.75 ? 0 : windup, 14, dt);
    }
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 8, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.stuck = near(st.stuck, stuck, 6, dt);
    st.enter = enter >= 1 ? Math.min(1, st.enter + dt * 1.6) : enter;
    if (enter < 1) st.glint = enter > 0.80 ? (enter - 0.80) * 1.2 : 9;
    else st.glint += dt;
    if (hurt > st.hurt + 0.2) st.coin = 0;
    st.hurt = hurt;
    st.coin += dt;
    const { dizzy: d, kind: k } = st;
    const down = d * (1 - k);
    const calm = (1 - k) * (1 - d);
    const worry = clamp((st.stuck - 0.45) / 0.3) * calm; // あせり
    const open = Math.max(d, k, hurt);
    // 左右へ寄る速さで、車を傾ける
    const { x } = root.position;
    const side = dt > 0 && st.x !== null ? (x - st.x) / dt : 0;
    st.x = x;
    st.lean = near(st.lean, Math.max(-1, Math.min(1, side / 4)), 6, dt);
    // ときどき、肩をゆらして笑う
    st.laugh = near(st.laugh, Math.sin(t * 1.1) > 0.1 && worry < 0.3 && !d && !k && windup < 0.05 ? 1 : 0, 7, dt);
    const ha = st.laugh * Math.abs(Math.sin(t * 11));

    // 登場: 横から すべりこんで止まり、屋根の上に ぽんと立つ
    const drift = 1 - smooth(st.enter / 0.62);
    const pop = st.enter < 1 ? over((st.enter - 0.42) / 0.42) : 1;
    car.position.set(-1.9 * drift, 0, -1.3 * drift);
    car.rotation.y = 1.9 * drift;

    // 車
    const shake = st.roll * (1 - d);
    const limp = 1 + 1.6 * worry; // 宝がへるほど、がたがたになる
    const body = bones.Body;
    const p = 1 - st.toss;
    const swing = st.toss > 0 ? (p < 0.16 ? Math.sin((p / 0.16) * Math.PI / 2) : (1 - (p - 0.16) / 0.84) ** 1.6) : 0; // すばやく ふり、ゆっくりもどす
    body.position.y = body.userData.rest.y + shake * limp * (0.010 * Math.sin(t * 23) + 0.008 * Math.sin(t * 9.3)) + 0.004 * Math.sin(t * 31) * (1 - d) - 0.055 * down - 0.03 * st.wind + 0.02 * swing;
    body.rotation.set(0.012 * shake * limp * Math.sin(t * 11) + 0.05 * down - 0.06 * hurt - 0.025 * st.wind + 0.05 * swing, -0.10 * st.lean, 0.065 * st.lean - 0.22 * drift * smooth(st.enter * 5) + 0.010 * shake * limp * Math.sin(t * 14) + 0.035 * down * Math.sin(t * 3.4));
    st.spin -= (walk * dt) / TYRE + drift * dt * 14; // 向こうへ走る
    WHEELS.forEach((name, i) => {
      const s = i % 2 ? 1 : -1;
      bones[name].rotation.set(st.spin, i < 2 ? -0.5 * drift - 0.25 * st.lean : 0, -s * 0.16 * down + (i === 2 ? 0.10 * worry * Math.sin(st.spin) : 0));
    });
    bones.Trunk.rotation.x = -0.03 + 0.05 * shake * limp * Math.sin(t * 17) + 0.22 * hurt * Math.abs(Math.sin(t * 16)) + 0.10 * down * (1 + Math.sin(t * 3.4)) + 0.10 * swing;
    lights.value = mix(0.75, 1.5, Math.max(hurt, down)) * (worry > 0.2 && Math.sin(t * 17) + Math.sin(t * 7.3) > 1.1 ? 0.15 : 1); // ブレーキの明かり。弱ると ちかちかする
    antenna.root.rotation.set((-14 * st.roll) * D, 0, 0.10 - 0.3 * st.lean);
    antenna.bones.forEach((b, j) => b.rotation.set(j ? (-4 * st.roll + 5 * (shake + 0.2) * Math.sin(t * 19 - j * 0.8) - 14 * hurt * Math.sin(t * 24 - j)) * D : 0, 0, j ? 4 * Math.sin(t * 13 - j) * D * (shake + 0.2) : 0));
    star.rotation.y = 0.5 * Math.sin(t * 4);

    // 宝は、ひろわれるごとに へる
    bones.Heap.position.y = bones.Heap.userData.rest.y - 0.02 * st.stuck + 0.006 * shake * Math.sin(t * 19) + 0.03 * hurt;
    bones.Heap.scale.y = 1 - 0.4 * st.stuck;
    LOSE.forEach(([name, at], i) => {
      st.lost[i] = stuck > at ? Math.min(1, st.lost[i] + dt * 2.6) : Math.max(0, st.lost[i] - dt * 4);
      const b = bones[name];
      const q = st.lost[i];
      b.visible = q < 1;
      b.position.y = b.userData.rest.y - 0.10 * st.stuck * (1 - q) * (i ? 1 : 0) + 0.7 * Math.sin(q * Math.PI * 0.6) + 0.008 * shake * Math.abs(Math.sin(t * 19 + i));
      b.position.z = b.userData.rest.z + 0.35 * q;
      b.rotation.x = q * 5;
      b.scale.setScalar(Math.max(0.001, 1 - q ** 3));
    });
    sparks.forEach((q, i) => q.scale.setScalar(0.001 + 0.22 * (1 - 0.6 * st.stuck) * Math.max(0, Math.sin(t * 2.9 + i * 2.1)) ** 6));
    glint.scale.setScalar(0.001 + 0.62 * Math.sin(clamp(st.glint / 0.38) * Math.PI));
    glint.material.rotation = 0;

    // 腕。0 = 真上、90 = 真横
    const from = READY[st.trick];
    const to = THROW[st.kindOf];
    const strain = st.wind * Math.sin(t * 34) * (st.trick === 'wall' ? 2.4 : 1); // 重さに ふるえる
    arms.forEach((a, i) => {
      const s = a.side;
      const wave = Math.sin(t * 2.6 + s);
      let out = 84 + 7 * wave;
      let pitch = 4 * Math.sin(t * 2.1 + s);
      out = mix(out, 58 + 12 * Math.sin(t * 13 + s), worry); // あせって ばたばた
      out = mix(mix(out, from.arm[i][0] + strain, st.wind), to.arm[i][0], swing);
      pitch = mix(mix(pitch, from.arm[i][1], st.wind), to.arm[i][1], swing);
      out = mix(out, 108 + 8 * Math.sin(t * 5 + s), down);
      out = mix(out, 40 + 26 * Math.sin(t * 34 + s), hurt * calm); // びっくりして ばたつく
      out = mix(out, i ? 66 : 50 + 17 * Math.sin(t * 8), k); // 右手は帽子、左手をふる
      pitch *= (1 - k) * (1 - d);
      if (st.enter < 1) out = mix(150, i ? 30 : out, pop); // 登場は、ばんざいして見得を切る
      a.root.rotation.set(pitch * D, 0, -s * out * D);
      const busy = Math.max(swing, st.wind);
      const curl = mix(mix(mix(6 + 3 * wave, 2, busy), 9, worry * (1 - busy)), i ? 5 : 2, k) - 12 * down;
      const lag = (st.wind * -5 + (p < 0.3 ? -8 : 7) * swing) * calm; // ひじから先は、少しおくれる
      a.bones.forEach((b, j) => b.rotation.set(j ? (3 + lag) * D : 0, 0, j ? s * curl * D : 0));
    });
    for (const [name, { inner, size }] of Object.entries(held)) {
      const show = name === st.trick && st.toss < 0.75 ? smooth(st.wind * 1.6) * calm : 0;
      inner.visible = show > 0.02;
      inner.scale.setScalar(Math.max(0.001, size * show));
    }

    // しっぽは右へ出て、上へ まき上がる。体のひねりに おくれて ふれる
    st.twist = near(st.twist, bones.Torso.rotation.y, 5, dt);
    const whip = (bones.Torso.rotation.y - st.twist) * 14;
    tail.root.rotation.set(-20 * D, 0, (-74 + 5 * Math.sin(t * 2.2) - 14 * d) * D);
    tail.bones.forEach((b, j) => b.rotation.set(0, 0, j ? (13 * (1 - 1.25 * down) + whip + 10 * hurt * Math.sin(t * 30 + j) + (4 + 5 * worry) * Math.sin(t * (2.6 + 5 * worry) - j * 0.6)) * D : 0));
    // マントは、走る風で ひらく。ひだの波が、肩から すそへ走る
    const gust = 0.35 + 0.65 * Math.max(st.roll, drift);
    for (const l of capes) {
      l.root.rotation.set((-36 * gust - 10 + 3 * Math.sin(t * 6) - 14 * swing + 10 * st.wind) * D, 0, Math.PI + 0.05 * Math.sin(t * 3.1) - 0.20 * st.lean);
      l.bones.forEach((b, j) => b.rotation.set(j ? (-3.4 * gust + (3 + 0.9 * j) * gust * Math.sin(t * 9 - j * 0.95) + 1.4 * Math.sin(t * 15.7 - j * 1.7)) * D : 0, j ? 2.2 * D * Math.sin(t * 6.3 - j * 0.8) : 0, j ? (1.8 * Math.sin(t * 5 - j) + whip * 0.5) * D : 0));
    }

    // 体と顔
    const breath = Math.sin(t * 2.4);
    const turnTo = mix(from.twist * st.wind, to.twist, swing) * calm;
    const bend = mix(from.lean * st.wind, to.lean, swing) * calm;
    const torso = bones.Torso;
    torso.position.y = torso.userData.rest.y + 0.012 * ha - 0.80 * (1 - pop) - 0.02 * st.wind;
    torso.scale.set(1 - 0.006 * breath, (1 + 0.012 * breath) * mix(0.4, 1, clamp(pop)), 1 + 0.012 * breath);
    torso.visible = st.enter >= 0.42;
    torso.rotation.set(bend + 0.05 * ha - 0.20 * hurt, turnTo, -0.12 * st.lean + 0.05 * Math.sin(t * 2.1) + 0.13 * down * Math.sin(t * 3.4 + 0.6) + (st.trick === 'mover' ? -0.16 * st.wind * calm : 0));
    bones.Head.rotation.set(0.06 - 0.07 * ha + 0.10 * st.roar - 0.14 * hurt + 0.10 * k - bend * 0.7, -turnTo * 0.75 + 0.12 * Math.sin(t * 1.3) * (1 - d) + 0.16 * worry * Math.sin(t * 7), 0.09 * Math.sin(t * 1.7) * (1 - d) + 0.16 * down * Math.sin(t * 3.4) + 0.07 * k * Math.sin(t * 5) + 0.10 * st.wind * calm);
    const oops = Math.max(worry > 0.5 ? 1 : 0, down > 0.5 ? 1 : 0, hurt > 0.3 && !k ? 1 : 0) * (k < 0.5 ? 1 : 0);
    bones.Oops.visible = oops > 0;
    bones.Grin.visible = !oops;
    bones.Grin.position.y = bones.Grin.userData.rest.y + 0.008 * ha;
    // ときどき、宝を横目で ちらり
    const glance = (Math.sin(t * 0.7) > 0.75 ? 1 : 0) * calm * 0.03 + 0.035 * worry * Math.sign(Math.sin(t * 5));
    st.sway = near(st.sway, glance, 16, dt);
    eyeUniforms.uPupil.value.set(rest.x + st.sway, rest.y - Math.abs(st.sway) * 0.8, rest.z + st.sway, rest.w - Math.abs(st.sway) * 0.8);
    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      const blink = open < 0.1 && Math.sin(t * 0.9) > 0.997 ? 1 : 0;
      const wink = s < 0 ? Math.max(smooth((st.enter - 0.78) * 9) * (st.enter < 1 ? 1 : 0), 0.7 * st.wind * calm) : 0; // ねらいを さだめて、片目をほそめる
      const wide = Math.max(open, worry * 0.75);
      bones[`Lid${name}`].rotation.set(mix(mix(face.lid[0], -1.25, wide), 0.5, Math.max(blink, wink)), 0, s * face.lid[1] * (1 - wide));
      const brow = bones[`Brow${name}`];
      brow.rotation.z = s * mix(face.brow[0] + (s < 0 ? 0.12 : -0.04), -0.34, wide);
      brow.position.y = brow.userData.rest.y - mix(face.brow[1] + (s < 0 ? 0.012 : 0), -0.040, wide) + 0.012 * ha + (s > 0 ? 0.022 : -0.012) * st.wind * calm;
    }
    eyeUniforms.uEyeMood.value.set(k, Math.max(hurt * (1 - d), 0.3) * calm, down);
    eyeUniforms.uSpin.value = (t * 0.9) % 1;
    for (const { p, x: sx, y, z, i } of drops) {
      const q = (t * 1.3 + i * 0.37) % 1;
      const show = Math.max(worry, 0.8 * down);
      p.visible = show > 0.05;
      p.position.set(sx * (1 + 0.45 * q), y + 0.10 * Math.sin(q * Math.PI) - 0.16 * q * q, z);
      p.rotation.z = -Math.sign(sx) * 0.7 * (1 - q);
      p.scale.setScalar(Math.max(0.001, show * 1.25 * Math.sin(q * Math.PI) ** 0.5));
    }

    // 帽子。当たると ぽーんと とび、回って もどる。負けたら右手で とって、おじぎする
    const hat = bones.Hat;
    const toss = Math.sin(clamp(1 - hurt) * Math.PI) * (hurt > 0.01 ? 1 : 0);
    hat.position.copy(hat.userData.rest);
    hat.position.y += 0.02 * ha + 0.34 * toss * (1 - k) + 0.05 * swing - 0.02 * down + 0.45 * Math.max(0, 1 - clamp(pop)) + 0.06 * drift;
    hat.position.x += 0.05 * down;
    hat.rotation.set(-0.12 * swing, toss * 2 * Math.PI * (1 - k) * (1 - hurt), -0.26 * down + 0.25 * toss + 0.04 * st.lean);
    if (k > 0.01) {
      arms[1].glove.updateWorldMatrix(true, false);
      bones.Head.updateWorldMatrix(true, false);
      bones.Head.worldToLocal(arms[1].glove.localToWorld(palm.set(0, 0.20, 0.05)));
      hat.position.lerp(palm, k);
      hat.rotation.z = -0.55 * k + 0.1 * k * Math.sin(t * 4);
    }

    // はいきガス。弱ると 黒くなる
    const rate = 0.9 + 0.9 * Math.max(st.roll, drift);
    for (const q of smoke) {
      q.t += dt * rate;
      if (q.t >= 1) q.t %= 1;
      q.p.visible = !(k > 0.5) && st.enter > 0.02;
      q.p.position.set(q.side * (0.30 + 0.05 * Math.sin(q.t * 5 + q.side)) + 0.10 * q.t * Math.sin(t + q.side), 0.18 + 0.26 * q.t ** 1.4, 0.92 + 0.42 * q.t * (0.6 + st.roll));
      q.p.scale.setScalar(0.07 + 0.30 * q.t);
      q.p.material.opacity = (0.42 + 0.25 * worry) * (1 - q.t) * clamp(q.t * 8);
      q.p.material.color.setScalar(mix(0.80, 0.22, Math.max(worry, down)));
    }
    coins.visible = st.coin < 1;
    if (coins.visible) {
      fly.forEach((c, i) => {
        const h = st.coin * 1.15;
        at.set(c.vx * h, 0.66 + c.vy * h - 3.4 * h * h, 0.55 + c.vz * h);
        if (at.y < 0.05) at.y = 0.05 + 0.2 * Math.abs(Math.sin(at.y * 3));
        m4.compose(at, turn.setFromEuler(e3.set(c.spin * h, c.spin * 0.6 * h, 0)), one.setScalar(1.25 * (1 - smooth((st.coin - 0.7) / 0.3)) + 0.001));
        coins.setMatrixAt(i, m4);
      });
      coins.instanceMatrix.needsUpdate = true;
    }
  }
  act.dispose = () => {
    [...arms, tail, ...capes, antenna].forEach((l) => l.dispose());
    smoke.forEach(({ p }) => p.material.dispose());
    coins.dispose();
  };
  return act;
}

/** 立って ころがってくる、ゴミかんの ふた。少し ななめを向いて、おもてを見せる */
function cover({ geoOf, material }) {
  const wheel = new Group();
  for (const [name, kind] of [['Cover', 'Steel'], ['Paint', 'Shiny']]) {
    const m = new Mesh(geoOf(name), neon(material(kind, name), 0.4, 0.45));
    m.castShadow = m.receiveShadow = true;
    wheel.add(m);
  }
  const turn = new Group().add(wheel);
  turn.position.y = 0.67;
  const root = new Group().add(turn); // 大きさと場所は view.js も動かすので、1 つ外がわを渡す
  const phase = Math.random() * 6;
  return {
    root,
    update(dt, clock) {
      wheel.rotation.x += dt * 9;
      turn.rotation.y = -0.75 + 0.16 * Math.sin(clock * 3 + phase);
      turn.rotation.z = 0.05 * Math.sin(clock * 4 + phase);
    },
  };
}

let glow = null; // 宝の うしろの光と、きらめき。1 回だけ描いて使い回す
function glows() {
  if (glow) return glow;
  const draw = (paint) => {
    const c = Object.assign(document.createElement('canvas'), { width: 128, height: 128 });
    paint(c.getContext('2d'));
    return new SpriteMaterial({ map: new CanvasTexture(c), blending: AdditiveBlending, depthWrite: false, fog: false });
  };
  glow = {
    // 夜の道でも色が しずまないように、同じ形を うすく光らせて重ねる
    shine: new MeshBasicMaterial({ vertexColors: true, color: 0x9a9a9a, blending: AdditiveBlending, depthWrite: false, fog: false }),
    halo: draw((g) => {
      const f = g.createRadialGradient(64, 64, 4, 64, 64, 64);
      f.addColorStop(0, 'rgba(255,205,90,0.85)');
      f.addColorStop(0.45, 'rgba(255,170,40,0.35)');
      f.addColorStop(1, 'rgba(255,150,20,0)');
      g.fillStyle = f;
      g.fillRect(0, 0, 128, 128);
    }),
    // はいきガスの けむり
    puff: Object.assign(draw((g) => {
      for (const [x, y, r] of [[64, 66, 40], [42, 74, 26], [86, 74, 26], [54, 46, 26], [78, 48, 24]]) {
        const f = g.createRadialGradient(x, y, 2, x, y, r);
        f.addColorStop(0, 'rgba(255,255,255,0.75)');
        f.addColorStop(0.55, 'rgba(255,255,255,0.45)');
        f.addColorStop(1, 'rgba(255,255,255,0)');
        g.fillStyle = f;
        g.fillRect(0, 0, 128, 128);
      }
    }), { blending: NormalBlending }),
    spark: draw((g) => {
      g.fillStyle = '#fff6d0';
      g.beginPath();
      for (let i = 0; i < 8; i++) {
        const [a, q] = [(i * Math.PI) / 4, i % 2 ? 9 : 62];
        g.lineTo(64 + Math.sin(a) * q, 64 + Math.cos(a) * q);
      }
      g.fill();
    }),
  };
  glow.halo.color.setScalar(1.6);
  glow.spark.color.setScalar(2);
  return glow;
}

/** ひろう宝。王冠をかぶった金の ふくろが まわり、うしろが光って、きらきらする。まん中が原点 */
function treasure({ geoOf, material }) {
  const spin = new Group();
  for (const [name, kind] of [['Loot', 'Gold'], ['Jewel', 'Shiny']]) {
    const m = new Mesh(geoOf(name), material(kind, name));
    m.position.y = -0.42;
    m.castShadow = m.receiveShadow = true;
    const light = new Mesh(m.geometry, glows().shine);
    light.position.copy(m.position);
    light.renderOrder = 1;
    spin.add(m, light);
  }
  spin.scale.setScalar(1.2);
  const halo = new Sprite(glows().halo);
  const sparks = [[-0.42, 0.34], [0.46, 0.10], [0.20, 0.52], [-0.38, -0.24]].map(([x, y]) => {
    const p = new Sprite(glows().spark);
    p.position.set(x, y, 0.35);
    return p;
  });
  const root = new Group().add(spin, halo, ...sparks);
  return {
    root,
    update(dt, clock = 0) {
      spin.rotation.y += dt * 2.6;
      halo.scale.setScalar(2.3 + 0.2 * Math.sin(clock * 5));
      sparks.forEach((p, i) => p.scale.setScalar(0.02 + 0.42 * Math.max(0, Math.sin(clock * 4.2 + i * 1.7)) ** 3));
    },
  };
}

export default {
  url: new URL('../models/boss_newyork.glb', import.meta.url).href,
  surface: {
    Skin: ['coat', { size: 1.2, depth: 0.7 }], Can_Skin: '', Head_Leather: '', // 鼻とバナナは つるつる
    Torso_Shiny: ['twill', { size: 0.8, depth: 0.6 }], Arm_Shiny: ['twill', { size: 0.8, depth: 0.6 }], Satin: ['silk', { size: 0.7, depth: 0.25 }],
    Cape_Shiny: ['silk', { size: 0.9, depth: 0.3 }], Hat_Leather: ['coat', { size: 0.6, depth: 0.35 }], Hat_Shiny: ['twill', { size: 0.6, depth: 0.7 }], // 絹の帽子は、ねかせた毛の つや
    Glove_Shiny: ['cotton', { size: 0.7, depth: 0.5 }], Body_Shiny: ['enamel', { depth: 0.8 }], Trunk_Shiny: ['enamel', { depth: 0.8 }], Trunk_Leather: '', Torso_Leather: ['leather', { size: 0.5, depth: 0.5 }],
    Leather: ['leather', { size: 0.6, depth: 0.6 }], Can_Leather: 'paper', Crate_Leather: 'wood', Crate_Shiny: '', Steel: ['metal', { depth: 0.8 }], Gold: ['metal', { size: 0.6, depth: 0.5 }],
  },
  sway: 1.3,
  bones,
  glow: 0xffc21e,
  eye: { r: 0.128, tilt: 0.087, glint: '0.13' },
  drops: {
    token: { make: treasure },
    low: { bone: 'Can', size: 1, from: [-1.9, 5.2] }, // 投げる手のあたり
    wall: { bone: 'Crate', size: 1, from: [1.9, 5.2] },
    mover: { make: cover, from: [1.9, 5.2] },
  },
  rig,
};
