// タコ船長 (海)。足を砂にもぐらせて、みくちゃんを追いかけさせる。砂から出た足の先を 8 本ふむと勝ち。
import { Color, Group, InstancedMesh, Matrix4 } from 'three';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const bones = { Body: null, Head: 'Body', BrowL: 'Head', BrowR: 'Head', LidL: 'Head', LidR: 'Head', Hat: 'Head', Plume: 'Hat', Scarf: 'Head' };
/** まぶたの [開き, つり上がり]、まゆの [つり上がり, 下げる高さ]。傷のある目 (R) は半分とじて、まゆを上げる */
const FACE = { L: { lid: [-0.50, 0.42], brow: [0.40, 0.030] }, R: { lid: [-0.30, 0.34], brow: [0.30, -0.012] } };
const D = Math.PI / 180;
const ease = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
/** 足の付け根。az: 正面からの向き (度)。はじめの 2 本は道具を持つ。wear: 足に付けた物と、その骨 */
const LEGS = [
  { az: -62, hold: 'Glass', wear: ['Band', 3] }, { az: 62, hold: 'Wheel' },
  { az: -38 }, { az: 38, wear: ['Rope', 4] }, { az: -98, wear: ['Rope', 4] }, { az: 98 }, { az: -150 }, { az: 150, wear: ['Band', 4] },
];
const HURT_ORDER = [2, 3, 5, 4, 7, 6, 1, 0]; // ばんそうこうが ふえる順

/** 遅れてついてくる物。行きすぎて、もどる */
function spring(stiff = 90, soft = 7) {
  let x = 0, v = 0;
  return (to, dt) => {
    const h = Math.min(dt, 1 / 30);
    v += ((to - x) * stiff - v * soft) * h;
    return (x += v * h);
  };
}

/** とびちる 水と すみ。1 回の描画で まとめて出す */
function spray(parent, geo, material, count = 26) {
  const mesh = new InstancedMesh(geo, material, count);
  const bits = Array.from({ length: count }, () => ({ life: 0 }));
  const [m, color] = [new Matrix4(), new Color()];
  mesh.frustumCulled = false;
  for (let i = 0; i < count; i++) { mesh.setMatrixAt(i, m.makeScale(0, 0, 0)); mesh.setColorAt(i, color); }
  parent.add(mesh);
  let at = 0;
  const some = (r) => (Math.random() - 0.5) * 2 * r;
  return {
    emit(n, [x, y, z], [vx, vy, vz], wide, size, tint) {
      for (let k = 0; k < n; k++) {
        const i = at++ % count;
        Object.assign(bits[i], { life: 1, x: x + some(0.06), y, z: z + some(0.06), vx: vx + some(wide), vy: vy * (0.6 + 0.6 * Math.random()), vz: vz + some(wide), size: size * (0.5 + 0.8 * Math.random()) });
        mesh.setColorAt(i, color.set(tint));
      }
      mesh.instanceColor.needsUpdate = true;
    },
    update(dt) {
      mesh.visible = bits.some((b) => b.life > 0);
      if (!mesh.visible) return;
      bits.forEach((b, i) => {
        if (b.life > 0) {
          b.life -= dt * 1.3;
          b.vy -= 5.2 * dt;
          b.x += b.vx * dt; b.y += b.vy * dt; b.z += b.vz * dt;
          if (b.y < 0.01) b.life = 0;
        }
        const r = b.life > 0 ? b.size * Math.min(1, b.life * 3) : 0;
        mesh.setMatrixAt(i, m.makeScale(r, r * (1 + 0.25 * Math.min(2, Math.abs(b.vy ?? 0))), r).setPosition(b.x ?? 0, b.y ?? 0, b.z ?? 0));
      });
      mesh.instanceMatrix.needsUpdate = true;
    },
    dispose: () => mesh.dispose(),
  };
}
const WATER = 0xbfeaff, INK = 0x24103c;

function rig({ bones, eyeUniforms, geoOf, material, piece }) {
  const legs = LEGS.map(({ az, hold, wear }, i) => {
    const limb = createLimb(geoOf('Leg'), material('Skin', 'Leg'));
    limb.root.position.set(Math.sin(az * D) * (hold ? 0.34 : 0.30), hold ? 0.26 : 0.15, Math.cos(az * D) * (hold ? 0.30 : 0.27));
    limb.root.rotation.y = az * D;
    bones.Body.add(limb.root);
    if (hold) {
      const p = piece(hold);
      p.position.set(0, 0.05, 0.05);
      if (hold === 'Wheel') p.rotation.y = -0.6; // 正面へ向ける
      limb.bones[6].add(p);
    }
    if (wear) limb.bones[wear[1]].add(piece(wear[0]));
    const wrap = piece('Wrap');
    limb.bones[7].add(wrap);
    return { ...limb, az, hold, wrap, sore: 0, i, side: Math.sign(az) };
  });
  const st = { time: 0, crawl: 0, run: 0, roar: 0, up: 0, down: 0, dizzy: 0, kind: 0, tall: 1, wind: 0, enter: 1, stuck: 0, sweat: 0, slam: false };
  const lag = { hatX: spring(70, 6), hatZ: spring(70, 6), hop: spring(110, 7), plumeX: spring(45, 4), plumeZ: spring(45, 4), scarfX: spring(60, 5), scarfZ: spring(60, 5), jelly: spring(130, 7) };
  const drops = spray(bones.Body.parent, geoOf('Drop'), material('Shiny', 'Drop'));

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0, level = 0, enter = 1, windup = 0, next }) {
    st.time += dt;
    const t = st.time;
    st.crawl += walk * dt * 1.5;
    st.run = near(st.run, Math.min(1, Math.abs(walk) / 1.5), 8, dt);
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    if (raise > 0) st.tall = near(st.tall, next === 'critter' ? 0.62 : 1, 14, dt); // ふむ足は低く、柱の足は高くかまえる
    st.wind = near(st.wind, windup, 14, dt);
    const hit = slam || throwing;
    st.down = hit ? 1 : Math.max(0, st.down - dt * 1.8);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.stuck = near(st.stuck, stuck, 8, dt);
    const { dizzy: d, kind: k, run } = st;
    const open = Math.max(d, k, hurt);
    const mad = kind ? 0 : level; // 0〜2。負けそうになるほど、いらいらして動きが はやい
    const down = st.down > 0 ? Math.sin(Math.min(1, st.down * 1.3) * Math.PI / 2) : 0;

    // 登場: 砂の中から、足、頭、帽子の順に とび出す
    const sunk = 1 - ease(0.12, 0.62, enter);
    const reach = Math.sin(Math.PI * ease(0, 0.95, enter)) * (enter < 1 ? 1 : 0);
    if (dt > 0 && enter < 1) for (const [at, n] of [[0.10, 8], [0.36, 12]]) if (st.enter < at && enter >= at) drops.emit(n, [0, 0.05, 0.3], [0, 3.6, 0.5], 1.5, 0.045, WATER);
    st.enter = enter;

    for (const leg of legs) {
      const wave = Math.sin(t * (3.2 + 0.7 * mad) + leg.i * 1.9);
      const p = st.crawl + leg.i * 2.4; // はって進む 1 本ずつの かき
      const stride = leg.hold ? 0 : run * Math.sin(p); // + 前 / - うしろ
      const air = leg.hold ? 0 : run * Math.max(0, Math.cos(p)); // 前へ出すあいだだけ、砂から はなす
      const across = Math.abs(Math.sin(leg.az * D)), along = Math.cos(leg.az * D);
      let base; // 付け根の倒れぐあい (0 = 真上、90 = 横)
      let bend; // 骨 1 つずつの曲がり (度)
      if (leg.hold) {
        const swing = k * 16 * Math.sin(t * 9) + 7 * wave;
        const show = leg.hold === 'Wheel' ? 14 * Math.sin(t * 1.3) * (1 - k) : 0; // かじを ゆっくり切る
        base = mix(72, 46, Math.max(st.up, k, st.roar)) + swing + d * 25 + 16 * st.wind - 26 * down;
        bend = (j) => (j < 5 ? -11 - 3 * wave - 5 * st.wind + 7 * down : j < 7 ? 7 : 34 + 6 * wave) - d * 4 * Math.sin(t * 8 + j) + show * 0.12 * j;
      } else {
        const dig = leg.i < 4 ? down : 0; // 前の 2 本を、砂へ もぐらせる
        const lift = leg.i < 4 ? st.up * (1 - dig) * st.tall : 0;
        const tip = leg.i < 4 ? 8 : 19;
        base = mix(mix(137, 38, lift), 150, dig) + 2 * wave - 17 * air - 5 * stride * along - 26 * hurt - 34 * reach;
        leg.root.rotation.y = (leg.az + leg.side * 48 * lift - leg.side * 19 * across * stride) * D; // 上げるときは外へ開いて、顔を かくさない
        const curl = 5 * Math.sin(t * (4.4 + mad) - leg.i);
        bend = (j) => mix(mix(j < 4 ? -14 + 3 * stride * along - 3 * air : j < 6 ? -5 - 5 * air - 4.5 * stride * along : -tip - 4 * wave, -9 - (j > 6 ? 9 * Math.sin(t * 13 + leg.i) : 0), lift), 3, dig)
          + (j < 4 ? 0.8 : j - 2) * (0.9 + 1.7 * d + 0.5 * hurt) * Math.sin(t * (3.6 + mad) - j * 0.9 + leg.i * 1.7) + (j > 6 ? curl : 0) - 16 * hurt * (j > 4 ? 1 : 0); // 波が付け根から先へ、大きくなりながら走る
      }
      leg.root.rotation.x = base * D;
      leg.bones.forEach((b, j) => { b.rotation.set(j ? bend(j) * D : 0, 0, j ? (3 + 0.6 * j) * D * Math.sin(t * 2.3 - j * 0.7 + leg.i) : 0); });
      const sore = st.stuck * 8 > HURT_ORDER.indexOf(leg.i) + 0.5 ? 1 : 0;
      leg.sore = near(leg.sore, sore, 9, dt);
      leg.wrap.visible = leg.sore > 0.02;
      leg.wrap.scale.setScalar(Math.max(0.01, leg.sore * (1 + 0.5 * Math.sin(leg.sore * Math.PI))));
    }

    const blink = open < 0.1 && Math.sin(t * 0.9) > 0.997 ? 1 : 0;
    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      const { lid, brow } = FACE[name];
      const squint = 0.20 * st.wind - 0.20 * down + 0.06 * mad; // ためるときは にらみ、投げた瞬間に かっと開く
      bones[`Lid${name}`].rotation.set(mix(mix(lid[0] + squint, -1.25, open), 0.5, blink), 0, s * lid[1] * (1 - open));
      const b = bones[`Brow${name}`];
      b.rotation.z = s * mix(brow[0] + 0.12 * st.wind, -0.25, open);
      b.position.y = b.userData.rest.y - mix(brow[1] + 0.022 * st.wind - 0.05 * down + 0.008 * Math.sin(t * 1.1 + s), -0.05, open);
    }
    eyeUniforms.uEyeMood.value.set(k, Math.max(hurt * (1 - d), 0.3 + 0.15 * st.wind) * (1 - k) * (1 - d), d * (1 - k));
    eyeUniforms.uSpin.value = (t * 0.9) % 1;

    // 頭は、水の入った ふくろのように ふくらんだり しぼんだりする。止まるときに ぷるんと ゆれる
    const { Body, Head, Hat, Plume, Scarf } = bones;
    const heave = Math.sin(st.crawl * 2);
    const goal = 0.022 * Math.sin(t * 3.2) + 0.05 * st.up + 0.09 * st.wind - 0.13 * down - 0.14 * hurt + 0.20 * reach;
    const puff = Math.min(0.24, Math.max(-0.2, lag.jelly(goal, dt)));
    Head.scale.set(1 - puff * 0.6, 1 + puff, 1 - puff * 0.6);
    const bow = k * ease(0.35, 1, Math.sin(t * 2.2)); // 帽子をとって、おじぎ
    Head.rotation.set(-0.10 * st.up - 0.14 * st.wind + 0.12 * st.roar + 0.30 * down - 0.25 * hurt + 0.04 * run * heave + 0.22 * bow, 0.06 * Math.sin(t * 1.7) + 0.05 * run * Math.sin(st.crawl), 0.06 * Math.sin(t * 2.1) + 0.2 * d * (1 - k) * Math.sin(t * 3.4) + 0.1 * k * Math.sin(t * 5));
    Body.position.y = Body.userData.rest.y + 0.018 * Math.sin(t * 3.2 + 1) + 0.030 * run * heave - 0.05 * st.wind - 0.05 * down - 1.95 * sunk;
    Body.rotation.set(-0.05 * st.wind + 0.07 * down, 0, 0.04 * Math.sin(t * 1.6) + 0.035 * run * Math.sin(st.crawl));

    // 帽子・羽根・スカーフは、頭に おくれて ついてくる
    const [hx, hz] = [Head.rotation.x + Body.rotation.x, Head.rotation.z + Body.rotation.z];
    const hop = Math.max(-0.01, lag.hop(0.09 * Math.sin(hurt * Math.PI) + 0.11 * reach + 0.05 * down + 0.16 * bow, dt));
    Hat.position.y = Hat.userData.rest.y + hop;
    Hat.rotation.set((lag.hatX(hx, dt) - hx) * 0.8 - 0.35 * hop + 0.05 * st.stuck * (1 - k), 0.5 * d * (1 - k) * Math.sin(t * 5), (lag.hatZ(hz, dt) - hz) * 0.8 - 0.13 * st.stuck * (1 - k)); // 負けそうになるほど、ずり落ちる
    Plume.rotation.set((lag.plumeX(hx * 1.6 + hop * 2, dt) - hx) * 1.0 + 0.05 * Math.sin(t * 3.7), 0, (lag.plumeZ(hz * 1.6, dt) - hz) * 1.0 + 0.05 * Math.sin(t * 2.9) - 0.06 * run);
    Scarf.rotation.set(Math.max(-0.12, (lag.scarfX(hx, dt) - hx) * 1.1 - 0.10 * run * (0.6 + 0.4 * Math.sin(t * 9)) - 0.2 * hurt) , 0, (lag.scarfZ(hz * 2, dt) - hz) * 0.9 + 0.05 * Math.sin(t * 4.1));

    // 水しぶきと すみ
    if (hit && dt > 0) {
      for (const s of [-1, 1]) drops.emit(4, [s * 0.52, 0.05, 0.75], [s * 0.5, 2.6, 0.4], 0.8, 0.034, WATER);
      if (level > 0) drops.emit(3 + level * 3, [0.02, 0.84, 0.74], [0, 0.7, 2.6], 0.9, 0.034, INK); // おこると、口から すみを とばす
    }
    st.sweat += dt * (mad > 1 && !dizzy ? 2.4 : run > 0.5 ? 1.2 : 0.4);
    if (st.sweat > 1) { // ぬれた頭から、しずくが落ちる
      st.sweat = 0;
      const s = Math.random() < 0.5 ? -1 : 1;
      drops.emit(1, [s * 0.56, 1.45, 0.25], [s * 0.35, 0.7, 0.1], 0.15, 0.026, WATER);
    }
    drops.update(dt);
  }
  act.dispose = () => { legs.forEach((l) => l.dispose()); drops.dispose(); };
  return act;
}

/** 砂から つき出た足。gait: ゆれの大きさ */
function pillar({ geoOf, material }) {
  const limb = createLimb(geoOf('Leg'), material('Skin', 'Leg'));
  limb.root.scale.set(5.6, 2.8, 5.6);
  const root = new Group().add(limb.root); // 大きさは view.js も動かすので、1 つ外がわを渡す
  const phase = Math.random() * 6;
  return {
    root,
    update(dt, clock) {
      limb.bones.forEach((b, j) => b.rotation.set((j < 5 ? 3 : -26) * D * (j ? 1 : 0) + 3 * D * Math.sin(clock * 3 - j * 0.7 + phase), 0, 3.5 * D * Math.sin(clock * 2.6 - j * 0.6 + phase)));
    },
  };
}

export default {
  url: new URL('../models/boss_beach.glb', import.meta.url).href,
  surface: { // 肌の凹凸を強くすると、明かりのまわりに輪のもようが出る
    Skin: ['wet', { size: 1.5, depth: 0.05 }], LidL_Skin: '', LidR_Skin: '', BrowL_Skin: '', BrowR_Skin: '',
    Gold: ['metal', { depth: 0.7 }], Wheel_Shiny: 'wood', Glass_Leather: ['leather', { depth: 0.5 }],
    Hat_Felt: ['twill', { size: 0.8, depth: 0.7 }], Head_Felt: 'cotton', Scarf_Felt: 'cotton', Wrap_Felt: 'cotton', Stone: 'stone', Coat: ['coat', { depth: 0.5 }], Hemp: ['twill', { size: 0.5, depth: 0.5 }],
  },
  sway: 1.5,
  bones,
  glow: 0x9a5cc8,
  eye: { r: 0.165, tilt: 0.087, glint: '0.13' }, // 場所は、まぶたの骨と同じ
  drops: { wall: { make: pillar, rise: 4 }, critter: { bone: 'Foot', size: 1.45, rise: 1.6 } }, // rise: 砂の中から出てくる高さ
  rig,
};
