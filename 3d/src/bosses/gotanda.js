// ネコ部長 (五反田)。こちらへ走ってきながら、書類とはんこを投げる。
import { near, mix } from './ease.js';

/** 骨 → 親 */
const bones = {
  Body: null, Tie: 'Body', Head: 'Body', Jaw: 'Head',
  BrowL: 'Head', BrowR: 'Head', LidL: 'Head', LidR: 'Head',
  ArmL: 'Body', ForeL: 'ArmL', HandL: 'ForeL', Papers: 'HandL',
  ArmR: 'Body', ForeR: 'ArmR', HandR: 'ForeR', Stamp: 'HandR',
  Tail1: 'Body', Tail2: 'Tail1', Tail3: 'Tail2', Tail4: 'Tail3',
  FootL: null, FootR: null,
};
const REST = { ArmR: [0, -0.3, 0.55], ForeR: [-0.3, 0, 0.95], HandR: [-0.02, 0.98, -1.09], ArmL: [-0.3, 0.15, -0.1], ForeL: [-0.75, 0.25, 0], HandL: [1, 0, 0] };
const UP = { ArmR: [-0.2, -0.35, 1.55], ForeR: [-0.2, 0, 0.55], HandR: [0.93, 0.58, -2.11] }; // はんこを振り上げる
const DOWN = { ArmR: [0, -1.05, 0.1], ForeR: [0, 0, 0.1], HandR: [-0.3, 0, 0] }; // ドン。印を下へ向けて押す
const TOSS = { ArmL: [-1.7, 0.1, -0.5], ForeL: [-0.6, 0.1, 0], HandL: [0.5, 0, 0] }; // 書類をほうり上げる
const WAVE = { ArmL: [0, 0, -1.25], ForeL: [0, 0, -0.55], HandL: [0, 0, 0] }; // 書類をしまって、あいた手をふる

/** いつもの顔。敵なので、どの子も悪そうな目つきにする。lid: まぶたの [開き, つり上がり]、brow: まゆの [つり上がり, 下げる高さ]、pupil: 黒目の小ささ (0〜1) */
const face = { lid: [-0.44, 0.36], brow: [0.40, 0.030], pupil: 0.30 };

function rig({ bones, eyeUniforms }) {
  const st = { time: 0, phase: 0, roar: 0, run: 0, up: 0, down: 0, toss: 0, hurt: 0, dizzy: 0, kind: 0 };
  /** 骨を、from から to へ k だけ動かす */
  const lean = (to, k) => { for (const [name, r] of Object.entries(to)) { const e = bones[name].rotation; e.set(mix(e.x, r[0], k), mix(e.y, r[1], k), mix(e.z, r[2], k)); } };

  /**
   * pose: walk: 前へ歩く速さ (m/秒。ボスの大きさで) / roar: 近づいて おどす 0〜1
   *        raise: はんこを振り上げる 0〜1 / slam: いま押した / throwing: いま書類を投げた
   *       hurt: いま当たった 0〜1 / dizzy: 目を回している / kind: 負けて、いい子になった
   */
  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false }) {
    st.time += dt;
    const t = st.time;
    st.run = near(st.run, Math.min(1, Math.abs(walk) / 1.5), 10, dt);
    st.phase += walk * dt * 2.5; // 1 歩で 約 1.25 m
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 14, dt);
    st.down = slam ? 1 : Math.max(0, st.down - dt * 2.6);
    st.toss = throwing ? 1 : Math.max(0, st.toss - dt * 2.6);
    st.hurt = hurt;
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    const { run, dizzy: d, kind: k } = st;
    const step = Math.sin(st.phase); // 右足が上がっているとき +
    const breath = Math.sin(t * 2.2);

    lean(REST, 1);
    lean(UP, st.up);
    lean(DOWN, Math.sin(Math.min(1, st.down * 1.25) * Math.PI / 2) * (st.down > 0 ? 1 : 0));
    lean(TOSS, Math.sin(st.toss * Math.PI) ** 0.7 || 0);
    if (k > 0.01) {
      lean(WAVE, k);
      bones.ForeL.rotation.z += k * 0.40 * Math.sin(t * 10);
    }
    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      bones[`Arm${name}`].rotation.z += s * (0.05 * run * step + 0.55 * d * (1 - k) * Math.sin(t * 7 + s)) - s * 0.5 * d * (1 - k);
      const foot = bones[`Foot${name}`];
      foot.rotation.x = run * 0.55 * s * Math.cos(st.phase);
      foot.position.y = foot.userData.rest.y + run * 0.13 * Math.max(0, s * step);
      bones[`Arm${name}`].rotation.z += s * 0.45 * st.roar;
      // 目つき: いつもは悪い顔。目を回す・びっくりで開き、負けたらにっこり
      const open = Math.max(d, k, st.hurt);
      const blink = open < 0.1 && Math.sin(t * 0.9) > 0.997 ? 1 : 0;
      bones[`Lid${name}`].rotation.set(mix(mix(face.lid[0], -1.25, open), 0.5, blink), 0, s * face.lid[1] * (1 - open));
      const brow = bones[`Brow${name}`];
      brow.rotation.z = s * mix(face.brow[0], -0.25, open);
      brow.position.y = brow.userData.rest.y - mix(face.brow[1], -0.05, open);
    }
    eyeUniforms.uEyeMood.value.set(k, Math.max(st.hurt * (1 - d), face.pupil) * (1 - k) * (1 - d), d * (1 - k));
    eyeUniforms.uSpin.value = (t * 0.9) % 1;

    const { Body, Head, Jaw, Tie, Papers, Stamp } = bones;
    Body.position.y = Body.userData.rest.y + run * 0.06 * Math.abs(step) + 0.008 * breath;
    Body.rotation.set(-0.10 * st.up + 0.20 * st.roar + 0.30 * Math.min(1, st.down * 1.2) - 0.3 * st.hurt, 0.05 * run * step, -0.09 * run * step + 0.12 * d * (1 - run * 0.5) * Math.sin(t * 3.4));
    Head.rotation.set(0.04 * breath - 0.12 * st.up + 0.10 * st.down - 0.25 * st.hurt, 0, -0.05 * run * step + 0.20 * d * (1 - k) * Math.sin(t * 3.4 + 0.8) + 0.10 * k * Math.sin(t * 5));
    Jaw.position.y = Jaw.userData.rest.y - 0.035 * Math.max(st.up, st.hurt, d * 0.8, st.roar * 1.3);
    Tie.rotation.set(-0.10 * Math.abs(run * step) - 0.25 * st.hurt, 0, 0.06 * Math.sin(t * 4.5));
    Papers.rotation.z = 0.05 * Math.sin(t * 6);
    Papers.scale.setScalar(st.toss > 0.45 || k > 0.1 ? 0.001 : 1); // 投げたら、つぎの山を持ちなおす
    Stamp.scale.setScalar(mix(1, 0.001, k)); // 負けたら、しまう
    for (let i = 1; i <= 4; i++) bones[`Tail${i}`].rotation.set(0, 0.16 * Math.sin(t * 3 - i * 0.7), (0.10 + 0.06 * run) * Math.sin(t * 3.6 - i * 0.8));
  }
  return act;
}

export default {
  url: new URL('../models/boss_gotanda.glb', import.meta.url).href,
  surface: { Leather: 'leather', Shiny: 'enamel', Gold: 'metal' },
  bones,
  glow: 0xf0953a, // 目玉のふちに うつる、顔の色
  eye: { x: 0.205, y: 1.585, z: 0.395, r: 0.155, tilt: 0.087, glint: '0.13' }, // Blender の側の EYE_AT・EYE_R と同じ。glint: 窓の光の高さ (まぶたに切られない所)
  drops: { low: { bone: 'Papers', size: 3.3, from: [-2.4, 3.4] }, wall: { bone: 'Stamp', size: 4.5, from: [2.2, 2.6] } }, // 手に持っている物と同じ形を、大きくして道に置く。from: 手もとの [横, 高さ]
  rig,
};
