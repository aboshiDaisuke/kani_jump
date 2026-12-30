// タコ船長 (海)。足を砂にもぐらせて、みくちゃんを追いかけさせる。砂から出た足の先を 8 本ふむと勝ち。
import { Group } from 'three';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const bones = { Body: null, Head: 'Body', BrowL: 'Head', BrowR: 'Head', LidL: 'Head', LidR: 'Head' };
const face = { lid: [-0.50, 0.40], brow: [0.42, 0.02] };
const D = Math.PI / 180;
/** 足の付け根。az: 正面からの向き (度)。はじめの 2 本は道具を持つ */
const LEGS = [
  { az: -62, hold: 'Glass' }, { az: 62, hold: 'Wheel' },
  { az: -38 }, { az: 38 }, { az: -98 }, { az: 98 }, { az: -150 }, { az: 150 },
];

function rig({ bones, eyeUniforms, geoOf, material, piece }) {
  const legs = LEGS.map(({ az, hold }, i) => {
    const limb = createLimb(geoOf('Leg'), material('Skin'));
    limb.root.position.set(Math.sin(az * D) * 0.34, hold ? 0.26 : 0.16, Math.cos(az * D) * 0.30);
    limb.root.rotation.y = az * D;
    bones.Body.add(limb.root);
    if (hold) {
      const p = piece(hold);
      p.position.set(0, 0.05, 0.05);
      limb.bones[6].add(p);
    }
    return { ...limb, az, hold, i, side: Math.sign(az) };
  });
  const st = { time: 0, crawl: 0, roar: 0, up: 0, down: 0, dizzy: 0, kind: 0 };

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false }) {
    st.time += dt;
    const t = st.time;
    st.crawl += walk * dt * 1.1;
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    st.down = slam || throwing ? 1 : Math.max(0, st.down - dt * 1.8);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    const { dizzy: d, kind: k } = st;
    const open = Math.max(d, k, hurt);

    for (const leg of legs) {
      const wave = Math.sin(t * 3.2 + leg.i * 1.9);
      const stride = leg.hold ? 0 : Math.sin(st.crawl + (leg.i % 4) * 1.6); // はって進む 1 本ずつの かき
      let base; // 付け根の倒れぐあい (0 = 真上、90 = 横)
      let bend; // 骨 1 つずつの曲がり (度)
      if (leg.hold) {
        const swing = k * 16 * Math.sin(t * 9) + 7 * wave;
        base = mix(72, 46, Math.max(st.up, k, st.roar)) + swing + d * 25;
        bend = (j) => (j < 5 ? -11 - 3 * wave : 7) - d * 4 * Math.sin(t * 8 + j);
      } else {
        const dig = leg.i < 4 ? Math.sin(Math.min(1, st.down * 1.3) * Math.PI / 2) * (st.down > 0 ? 1 : 0) : 0; // 前の 2 本を、砂へ もぐらせる
        const lift = leg.i < 4 ? st.up * (1 - dig) : 0;
        base = mix(mix(103, 38, lift), 128, dig) + 4 * wave - 13 * Math.max(0, stride);
        leg.root.rotation.y = (leg.az + leg.side * 34 * lift + leg.side * 9 * stride) * D; // 上げるときは外へ開いて、顔を かくさない
        bend = (j) => mix(mix(j < 3 ? -4 : leg.i < 4 ? -7 - j : -7 - j * 3.2, -9, lift), 3, dig) + (5 + 9 * d) * Math.sin(t * 4.4 - j * 0.8 + leg.i * 1.7);
      }
      leg.root.rotation.x = base * D;
      leg.bones.forEach((b, j) => { b.rotation.set(j ? bend(j) * D : 0, 0, j ? 4 * D * Math.sin(t * 2.3 - j * 0.6 + leg.i) : 0); });
    }

    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      const blink = open < 0.1 && Math.sin(t * 0.9) > 0.997 ? 1 : 0;
      bones[`Lid${name}`].rotation.set(mix(mix(face.lid[0], -1.25, open), 0.5, blink), 0, s * face.lid[1] * (1 - open));
      const brow = bones[`Brow${name}`];
      brow.rotation.z = s * mix(face.brow[0], -0.25, open);
      brow.position.y = brow.userData.rest.y - mix(face.brow[1], -0.05, open);
    }
    eyeUniforms.uEyeMood.value.set(k, Math.max(hurt * (1 - d), 0.3) * (1 - k) * (1 - d), d * (1 - k));
    eyeUniforms.uSpin.value = (t * 0.9) % 1;

    // 頭は、水の入った ふくろのように ふくらんだり しぼんだりする
    const puff = 0.022 * Math.sin(t * 3.2) + 0.07 * st.up - 0.06 * st.down;
    bones.Head.scale.set(1 - puff * 0.6, 1 + puff, 1 - puff * 0.6);
    bones.Head.rotation.set(-0.12 * st.up + 0.12 * st.roar + 0.16 * st.down - 0.25 * hurt, 0.06 * Math.sin(t * 1.7), 0.06 * Math.sin(t * 2.1) + 0.2 * d * (1 - k) * Math.sin(t * 3.4) + 0.1 * k * Math.sin(t * 5));
    bones.Body.position.y = bones.Body.userData.rest.y + 0.03 * Math.sin(t * 3.2 + 1);
    bones.Body.rotation.z = 0.04 * Math.sin(t * 1.6);
  }
  act.dispose = () => legs.forEach((l) => l.dispose());
  return act;
}

/** 砂から つき出た足。gait: ゆれの大きさ */
function pillar({ geoOf, material }) {
  const limb = createLimb(geoOf('Leg'), material('Skin'));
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
  surface: { Skin: 'wet', Gold: 'metal', Wheel_Shiny: 'wood' },
  sway: 1.5,
  bones,
  glow: 0x9a5cc8,
  eye: { r: 0.165, tilt: 0.087, glint: '0.13' }, // 場所は、まぶたの骨と同じ
  drops: { wall: { make: pillar, rise: 4 }, critter: { bone: 'Foot', size: 1.45, rise: 1.6 } }, // rise: 砂の中から出てくる高さ
  rig,
};
