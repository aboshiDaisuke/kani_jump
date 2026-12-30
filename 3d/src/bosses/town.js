// おそうじロボ (町)。ゴミを吸いながら追ってきて、ゴミぶくろ・モップ・ゴミ玉を出す。高い所の けいとだまを、おなかの口に 3 つ詰まらせると勝ち。
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const bones = {
  Body: null, Head: 'Body', BrowL: 'Head', BrowR: 'Head', LidL: 'Head', LidR: 'Head',
  Fan: 'Head', Plug: 'Head', Siren: 'Head', Bag: 'Head',
  FootL: null, SpinL: 'FootL', FootR: null, SpinR: 'FootR',
};
const face = { lid: [-0.46, 0.40], brow: [0.44, 0.03] };
const D = Math.PI / 180;

function rig({ bones, eyeUniforms, geoOf, material, piece }) {
  const arms = [[-1, 'Nozzle'], [1, 'Mop']].map(([side, tool]) => {
    const limb = createLimb(geoOf('Hose'), material('Leather'), 8);
    limb.root.rotation.order = 'ZXY';
    limb.root.position.set(side * 0.60, 0.70, 0.02); // Head の付け根から
    bones.Head.add(limb.root);
    const p = piece(tool);
    p.position.y = 0.12;
    limb.bones[7].add(p);
    return { ...limb, side };
  });
  const st = { time: 0, roll: 0, fan: 0, spin: 0, roar: 0, up: 0, toss: 0, dizzy: 0, kind: 0, stuck: 0 };

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0 }) {
    st.time += dt;
    const t = st.time;
    st.roll = near(st.roll, Math.min(1, Math.abs(walk) / 4), 6, dt);
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    st.toss = slam || throwing ? 1 : Math.max(0, st.toss - dt * 2.2);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.stuck = near(st.stuck, kind ? 0 : stuck, 9, dt);
    const { dizzy: d, kind: k } = st;
    const open = Math.max(d, k, hurt);
    const buzz = Math.sin(t * 47) * 0.006 * (1 - k); // モーターの ふるえ
    st.fan += dt * (9 + 14 * st.roar) * (1 - 0.9 * d) * (1 - 0.8 * st.stuck);
    st.spin += dt * (6 + 8 * st.roll);
    const toss = Math.sin(st.toss * Math.PI);

    bones.Fan.rotation.z = -st.fan;
    bones.Siren.rotation.y = t * (k ? 0 : 7);
    bones.SpinL.rotation.y = st.spin;
    bones.SpinR.rotation.y = -st.spin;
    bones.Plug.scale.setScalar(Math.max(0.001, st.stuck ? 0.45 + 0.75 * st.stuck : 0));
    bones.Plug.rotation.z = 0.12 * Math.sin(t * 13) * st.stuck;
    bones.Bag.scale.setScalar(1 + 0.03 * Math.sin(t * 5) + 0.22 * st.stuck + 0.1 * hurt);

    for (const a of arms) {
      const wave = Math.sin(t * 3 + a.side);
      const out = mix(mix(84, 58, Math.max(st.roar, st.up)), 40, k) + 6 * wave + 26 * d * Math.sin(t * 6 + a.side); // 0 = 真上、90 = 真横
      a.root.rotation.set((18 + 22 * st.up - 55 * toss * (a.side < 0 ? 1 : 0.4)) * D, 0, -a.side * out * D);
      a.bones.forEach((b, j) => b.rotation.set(j ? (3 - 5 * toss) * D : 0, 0, j ? a.side * (9 + 3 * Math.sin(t * 4 - j * 0.7) + 5 * k * Math.sin(t * 9) + 7 * d * Math.sin(t * 7 - j)) * D : 0));
    }
    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      const blink = open < 0.1 && Math.sin(t * 0.9) > 0.997 ? 1 : 0;
      bones[`Lid${name}`].rotation.set(mix(mix(face.lid[0], -1.25, open), 0.5, blink), 0, s * face.lid[1] * (1 - open));
      const brow = bones[`Brow${name}`];
      brow.rotation.z = s * mix(face.brow[0], -0.25, open);
      brow.position.y = brow.userData.rest.y - mix(face.brow[1], -0.05, open);
      const foot = bones[`Foot${name}`];
      foot.position.z = foot.userData.rest.z + 0.07 * st.roll * Math.sin(t * 7 + s * 1.57);
      foot.rotation.y = 0.10 * Math.sin(t * 5 + s);
    }
    eyeUniforms.uEyeMood.value.set(k, Math.max(hurt * (1 - d), 0.3) * (1 - k) * (1 - d), d * (1 - k));
    eyeUniforms.uSpin.value = (t * 0.9) % 1;

    bones.Body.position.y = bones.Body.userData.rest.y + 0.02 * Math.sin(t * 7) + buzz;
    bones.Head.rotation.set(0.10 * st.roll + 0.10 * st.roar - 0.12 * st.up - 0.28 * hurt, 0.05 * Math.sin(t * 1.8), 0.04 * Math.sin(t * 7) * st.roll + 0.16 * d * (1 - k) * Math.sin(t * 3.4) + 0.08 * k * Math.sin(t * 5));
    const puff = 0.05 * hurt + 0.012 * Math.sin(t * 9) * st.roar;
    bones.Head.scale.set(1 + puff, 1 - puff * 0.5, 1 + puff);
  }
  act.dispose = () => arms.forEach((a) => a.dispose());
  return act;
}

export default {
  url: new URL('../models/boss_town.glb', import.meta.url).href,
  surface: { Shiny: 'enamel', Steel: 'metal', Leather: 'leather', Gold: 'metal' },
  sway: 0.9,
  bones,
  glow: 0x35b8ae,
  eye: { r: 0.165, tilt: 0.087, glint: '0.13' },
  drops: {
    low: { bone: 'Trash', size: 1, from: [-2.6, 3.2] },
    bar: { bone: 'Curtain', size: 1, from: [2.6, 1.5] },
    mover: { bone: 'Ball', size: 1, from: [0, 2.2], roll: 0.7 }, // roll: ころがる玉の半径
  },
  rig,
};
