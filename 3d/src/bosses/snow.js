// ゆきだるま だいおう (雪)。下の雪玉を ころがして追ってきて、雪玉を横一列に ころがす。とびこえるたびに とけて、小さくなる。
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const bones = {
  Body: null, Base: 'Body', Ball: 'Base', Torso: 'Body', TorsoDrip: 'Torso', Head: 'Torso', HeadDrip: 'Head', Crown: 'Head',
  BrowL: 'Head', BrowR: 'Head', LidL: 'Head', LidR: 'Head',
  Puddle: null, Slush: 'Puddle', Mini: null, MiniL: 'Mini', MiniR: 'Mini',
};
const face = { lid: [-0.42, 0.42], brow: [0.46, 0.03] };
const D = Math.PI / 180;
const ROUND = 0.52 * 3.4; // 下の雪玉の半径 (m)。道の上を すべらないように ころがす
const DRIPS = [[-0.36, 0.95, 0.42], [0.40, 0.90, 0.36], [0.06, 1.0, 0.50], [-0.50, 0.7, 0.10], [0.52, 0.72, 0.16]]; // しずくの落ちる所
const smooth = (v) => { const t = Math.min(1, Math.max(0, v)); return t * t * (3 - 2 * t); };

function rig({ bones, eyeUniforms, geoOf, material, piece }) {
  const cape = createLimb(geoOf('Cape'), material('Skin'), 6);
  cape.root.rotation.x = Math.PI; // さかさに作ってあるので、下へ たらす
  cape.root.position.y = 1.125 - 0.68; // Torso の付け根から
  bones.Torso.add(cape.root);
  const arms = [-1, 1].map((side) => {
    const arm = piece('Arm');
    const fore = piece('Fore');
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
  const st = { time: 0, phase: 0, run: 0, roar: 0, up: 0, toss: 0, dizzy: 0, kind: 0, melt: 0, pop: 0 };

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0 }) {
    st.time += dt;
    const t = st.time;
    st.melt = near(st.melt, stuck, 5, dt);
    const m = st.melt;
    st.phase += (walk * dt) / (ROUND * (1 - 0.45 * m));
    st.run = near(st.run, Math.min(1, Math.abs(walk) / 5), 5, dt);
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    st.toss = slam || throwing ? 1 : Math.max(0, st.toss - dt * 1.7);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.pop = kind ? Math.min(1, st.pop + dt * 1.5) : 0;
    const { dizzy: d, run, phase: f } = st;
    const open = Math.max(d, hurt);
    // 投げる: ぐっと ちぢんで → とびあがり → どすんと落ちて つぶれる
    const p = 1 - st.toss;
    const live = st.toss > 0;
    const hop = live ? Math.sin(smooth(p / 0.45) * Math.PI) * 0.17 : 0;
    const land = live ? Math.sin(smooth((p - 0.38) / 0.45) * Math.PI) * 0.11 : 0;
    const fling = live ? Math.sin(smooth(p / 0.6) * Math.PI) : 0;

    // ころがる雪玉の上で、重い体が つりあいを取る。上へいくほど おくれて ゆれる
    const sway = (lag) => Math.sin(f - lag) * run;
    const bump = (lag) => Math.sin(2 * f - lag) * run;
    const breath = Math.sin(t * 2.4) * (1 - run);
    const flat = land + 0.10 * hurt;
    bones.Body.position.y = hop;
    bones.Base.scale.set(1 + 0.13 * m + flat * 0.7, 1 - 0.20 * m - flat, 1 + 0.13 * m + flat * 0.7);
    bones.Ball.rotation.x = f;
    const torso = bones.Torso;
    torso.position.set(0.030 * sway(0.2), torso.userData.rest.y - 0.215 * m - flat * 0.9 + 0.030 * bump(0) + 0.006 * breath, 0.02 * run);
    torso.rotation.set(0.05 * run + 0.07 * st.roar + 0.03 * bump(0.5) + 0.22 * fling - 0.14 * st.up - 0.16 * hurt, 0.10 * sway(0.9), -0.085 * sway(0) + 0.10 * d * Math.sin(t * 3.2));
    const puff = 0.012 * breath + 0.5 * flat;
    torso.scale.set(1 + 0.07 * m + puff, 1 - 0.13 * m - puff, 1 + 0.07 * m + puff);
    const head = bones.Head;
    head.position.y = head.userData.rest.y - 0.045 * m + 0.014 * bump(1.0);
    head.rotation.set(-0.03 * run - 0.05 * st.roar - 0.035 * bump(1.2) - 0.10 * fling + 0.10 * m - 0.10 * hurt, 0.05 * Math.sin(t * 1.3) - 0.06 * sway(1.6), 0.075 * sway(1.0) + 0.02 * Math.sin(t * 1.9) + 0.17 * d * Math.sin(t * 3.2 - 0.8));
    // とけて、しずくが 表面に うき出し、王冠が ずり落ちる
    bones.HeadDrip.scale.setScalar(mix(0.86, 1.02, smooth(m * 1.5)));
    bones.TorsoDrip.scale.setScalar(mix(0.84, 1.02, smooth(m * 1.9)));
    const slip = smooth((m - 0.12) / 0.8);
    const crown = bones.Crown;
    crown.position.set(-0.05 * slip, crown.userData.rest.y - 0.115 * slip + 0.012 * bump(1.8) + 0.05 * hop, crown.userData.rest.z + 0.095 * slip);
    crown.rotation.set(0.24 * slip + 0.03 * bump(1.8), 0, 0.36 * slip + 0.03 * sway(1.6) + 0.06 * d * Math.sin(t * 6.4));
    crown.scale.set(1 + 0.26 * slip, 1 + 0.05 * slip, 1 + 0.26 * slip);

    for (const { side, arm, fore, staff } of arms) {
      const wave = Math.sin(t * 2.2 + side);
      const lift = Math.max(st.up, 0.75 * st.roar) * (1 - fling);
      const out = mix(mix(80, 58, lift), 74, fling) + 4 * wave - side * 9 * sway(0.5) + 20 * m * (1 - lift) + d * 12 * Math.sin(t * 5 + side); // 0 = 真上、90 = 真横
      const bend = mix(mix(44, 26, lift), 8, fling) + 5 * Math.sin(t * 2.2 + side - 0.8) - 14 * m;
      const push = mix(8, 74, fling) - 16 * st.up; // 前へ おし出す
      arm.rotation.set(0, -side * push * D, -side * out * D);
      fore.rotation.set(0, 0, side * bend * D);
      if (staff) staff.rotation.set(0, 0, side * (out - bend) * D - (0.10 + 0.55 * fling + 0.25 * m) * side + 0.05 * wave);
    }
    // マント: 走ると うしろへ なびき、すそほど大きく はためく
    cape.root.scale.set(1, 1 - 0.10 * m, 1);
    cape.bones.forEach((b, j) => b.rotation.set(j ? (1.0 + 5.5 * run + 5 * hop / 0.17 + 1.6 * m + (0.6 + 2.6 * run) * Math.sin(t * (2.6 + 5 * run) - j * 0.8)) * D : 0, 0, j ? (0.5 + 1.2 * run) * D * Math.sin(t * 2.1 - j * 0.6) : 0));

    // 水たまりは、とびあがっても 道に のこる
    const { parent } = bones.Puddle;
    const wet = smooth(m * 1.15);
    bones.Puddle.visible = m > 0.02 && !kind;
    bones.Puddle.position.y = -parent.position.y / parent.scale.y + 0.004;
    bones.Puddle.scale.set(0.45 + 0.62 * wet, 0.3 + 0.7 * wet, 0.45 + 0.62 * wet);
    bones.Slush.scale.set(0.72 + 0.30 * wet, Math.max(0.01, wet), 0.72 + 0.30 * wet);
    drops.forEach((o) => {
      o.at = (o.at + dt * (0.5 + 0.7 * m)) % 1;
      const y = (o.y - 0.20 * m) - 0.9 * Math.max(0, o.at - 0.35) ** 2 * 2.6;
      o.d.visible = m > 0.08 && y > 0.03 && !kind;
      o.d.position.set(o.x * (1 + 0.1 * m), y, o.z * (1 + 0.1 * m));
      o.d.scale.setScalar(Math.min(1, o.at * 3) * (0.7 + 0.5 * m));
    });

    // 目もと。とけるほど、いばった まゆが こまった まゆに なる
    const worry = smooth((m - 0.55) / 0.45) * 0.75;
    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      const blink = open < 0.1 && Math.sin(t * 0.9) > 0.997 ? 1 : 0;
      bones[`Lid${name}`].rotation.set(mix(mix(mix(face.lid[0], -1.25, open), -0.75, worry * (1 - open)), 0.5, blink), 0, s * face.lid[1] * (1 - open) * (1 - worry));
      const brow = bones[`Brow${name}`];
      brow.rotation.z = s * mix(face.brow[0] + 0.08 * st.roar, -0.28, Math.max(open, worry));
      brow.position.y = brow.userData.rest.y - mix(face.brow[1], -0.03, Math.max(open, worry)) - 0.070 * slip + 0.012 * bump(1.5);
    }
    eyeUniforms.uEyeMood.value.set(0, Math.max(hurt * (1 - d), 0.3) * (1 - d), d);
    eyeUniforms.uSpin.value = (t * 0.9) % 1;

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
  act.dispose = () => cape.dispose();
  return act;
}

export default {
  url: new URL('../models/boss_snow.glb', import.meta.url).href,
  surface: { Skin: 'snow', Leather: 'ice', Arm_Skin: 'wood', Fore_Skin: 'wood', Cape_Skin: 'silk', Gold: 'metal' },
  sway: 1.0,
  shrink: 0.65,
  bones,
  glow: 0x9cd0ff,
  eye: { r: 0.140, tilt: 0.087, glint: '0.13' }, // 場所は、まぶたの骨と同じ
  drops: {
    mover: { bone: 'Roll', size: 1, from: [0, 1.6], roll: 0.67 }, // roll: ころがる玉の半径
    low: { bone: 'Spikes', size: 1, rise: 1.1 }, // 雪の中から つき出る
    bar: { bone: 'Arch', size: 1, from: [2.4, 1.5] },
  },
  rig,
};
