// きゅうびの キツネ (京都)。扇子をふって、分身のキツネを道に走らせる。しっぽを ふっている 本物を 4 回ふむと勝ち。
import * as THREE from 'three';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const bones = {
  Body: null, Head: 'Body', BrowL: 'Head', BrowR: 'Head', LidL: 'Head', LidR: 'Head', Bell: 'Body',
  ArmL: 'Body', HandL: 'ArmL', Fire: 'HandL', ArmR: 'Body', HandR: 'ArmR', Fan: 'HandR',
  LegL: null, FootL: null, LegR: null, FootR: null,
};
const face = { lid: [-0.42, 0.44], brow: [0.46, 0.03] };
const D = Math.PI / 180;
const LEG = 0.395; // 足の付け根から足首まで
const STRIDE = 0.23; // 足をつく所の、前後のはば
const SIZE = 3.4; // ゲームでの大きさ

let fire = null; // きつね火は、かげに入っても 青く光る
const glow = () => (fire ??= new THREE.MeshBasicMaterial({ vertexColors: true }));

function rig({ bones, eyeUniforms, geoOf, material }) {
  const tails = Array.from({ length: 9 }, (_, i) => {
    const limb = createLimb(geoOf('Tail'), material('Skin'), 8);
    const fan = (i - 4) * 19.5; // 0 = まっすぐ上、左右へ扇のように
    limb.root.rotation.order = 'ZXY';
    limb.root.position.set(Math.sin(fan * D) * 0.13, 0.05 + 0.05 * Math.cos(fan * D), -0.40 - (i % 2) * 0.05);
    limb.root.scale.setScalar(1.13 - 0.0022 * Math.abs(fan));
    bones.Body.add(limb.root);
    return { ...limb, fan, i, far: Math.abs(i - 4) / 4 };
  });
  const flame = createLimb(geoOf('Flame'), glow(), 5);
  flame.root.castShadow = flame.root.receiveShadow = false;
  bones.Fire.add(flame.root);
  const st = { time: 0, phase: 0, run: 0, roar: 0, up: 0, toss: 0, dizzy: 0, kind: 0, stuck: 0 };

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0 }) {
    st.time += dt;
    const t = st.time;
    st.run = near(st.run, Math.min(1, Math.abs(walk) / 3), 8, dt);
    const duty = mix(0.6, 0.38, Math.min(1, Math.abs(walk) / 8)); // 足が地面についている割合。速いほど、とんでいる時間が長い
    st.phase = (st.phase + (walk * dt * duty) / (SIZE * 2 * STRIDE) + 1) % 1; // ついている足が、地面と同じ速さで うしろへ流れる
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    st.toss = slam || throwing ? 1 : Math.max(0, st.toss - dt * 2);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.stuck = near(st.stuck, kind ? 0 : stuck, 5, dt);
    const { run, dizzy: d, kind: k } = st;
    const open = Math.max(d, k, hurt);
    const toss = Math.sin(st.toss * Math.PI);
    const beat = 2 * Math.PI * (st.phase - duty / 2); // 左足に乗りきったとき 0
    const side = Math.cos(beat); // +1 = 左足 (向かって左) に乗っている
    const bob = -Math.cos(beat * 2); // 乗りきったとき いちばん低い

    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      const p = (st.phase + (s > 0 ? 0.5 : 0)) % 1;
      let z, lift = 0, pitch = 0;
      if (p < duty) z = STRIDE * (1 - (2 * p) / duty);
      else {
        const q = (p - duty) / (1 - duty);
        z = -STRIDE * Math.cos(q * Math.PI) - 0.12 * Math.sin(q * Math.PI) * Math.cos(q * Math.PI);
        lift = 0.15 * Math.sin(q * Math.PI);
        pitch = 0.75 * Math.sin(q * Math.PI) * Math.cos(q * Math.PI * 0.75); // けったあとは つま先が下、つく前は 上
      }
      z *= run; lift *= run; pitch *= run;
      const leg = bones[`Leg${name}`];
      const foot = bones[`Foot${name}`];
      leg.rotation.x = -Math.atan2(z, LEG - lift); // はかまは、こしから足首へ のびちぢみする
      const thin = 1 - 1.55 * lift - 0.2 * Math.abs(z); // 上げた ひざが、着物の すそを つきぬけないように
      leg.scale.set(thin, Math.hypot(z, LEG - lift) / LEG, thin);
      foot.position.set(foot.userData.rest.x, foot.userData.rest.y + lift, z);
      foot.rotation.x = pitch;

      const blink = open < 0.1 && Math.sin(t * 0.9) > 0.997 ? 1 : 0;
      bones[`Lid${name}`].rotation.set(mix(mix(face.lid[0], -1.25, open), 0.5, blink), 0, s * face.lid[1] * (1 - open));
      const brow = bones[`Brow${name}`];
      brow.rotation.z = s * mix(face.brow[0], -0.25, open);
      brow.position.y = brow.userData.rest.y - mix(face.brow[1], -0.05, open);
    }

    // うで: 走るときは足と反対にふる。投げるときは扇子で前をはらう。火の柱の前は、火を高くかかげる
    const breath = Math.sin(t * 2.4);
    const swing = 0.42 * run * side;
    const flail = d * (1 - k);
    const { ArmL, ArmR, HandL, HandR, Fan, Fire } = bones;
    ArmR.rotation.set(0, swing * 0.8 - 1.15 * toss, 0.20 + 0.06 * breath + 0.45 * st.roar + 0.35 * st.up + 0.75 * toss + flail * (0.5 + 0.4 * Math.sin(t * 7)));
    ArmL.rotation.set(0, swing * 0.8 + 0.25 * toss, -0.12 - 0.06 * breath - 0.40 * st.roar - 0.95 * st.up - flail * (0.5 + 0.4 * Math.sin(t * 7 + 1)) - k * (1.05 + 0.30 * Math.sin(t * 10)));
    HandR.rotation.set(0, 0, -ArmR.rotation.z * 0.75 + 0.10 * Math.sin(t * 3.1));
    HandL.rotation.set(0, 0, -ArmL.rotation.z * (1 - 0.8 * k));
    Fan.rotation.set(0.15 - 0.5 * toss, 0, 0.10 * Math.sin(t * 5) - 0.5 * toss);
    Fire.scale.setScalar(Math.max(0.001, (0.38 + 0.34 * st.up + 0.03 * Math.sin(t * 13)) * (1 - k) * (1 - 0.6 * d)));
    flame.root.rotation.set(-0.25 * run, 0, 0);
    flame.bones.forEach((b, j) => b.rotation.set(0, 0, j ? 0.13 * Math.sin(t * 8 - j * 1.1) : 0));

    // 9 本のしっぽ: 1 本ずつ別の間で ゆれ、いかると大きくひらく。負けが近いほど、外から しおれる
    for (const l of tails) {
      const w = Math.sin(t * 2.3 + l.i * 1.37);
      const s = Math.sign(l.fan);
      const limp = Math.max(0, Math.min(1, st.stuck * 1.6 - 1 + l.far)) * (1 - k);
      const lash = 7 * k * Math.sin(t * 8 + l.i * 0.5) + 10 * d * Math.sin(t * 6 + l.i);
      const out = l.fan * (1 + 0.05 * st.roar - 0.05 * run) + 4.5 * w + s * 12 * limp + lash;
      l.root.rotation.set((-20 + 5 * Math.sin(t * 1.9 + l.i * 2.1) - 6 * run + 12 * st.up + 14 * toss) * D, 0, -out * D);
      l.bones.forEach((b, j) => {
        const wave = (3.2 + 2 * run) * Math.sin(t * 3.1 - j * 0.65 + l.i * 1.37);
        const curl = l.fan / 78 * mix(5.5, -4, limp) * (j / 4); // 外の しっぽほど、先が上へ そりかえる
        b.rotation.set(j ? (1.6 + 1.5 * Math.sin(t * 2.7 - j * 0.6 + l.i)) * D : 0, 0, j ? (wave + curl) * D : 0);
      });
    }

    eyeUniforms.uEyeMood.value.set(k, Math.max(hurt * (1 - d), 0.3) * (1 - k) * (1 - d), d * (1 - k));
    eyeUniforms.uSpin.value = (t * 0.9) % 1;

    const { Body, Head, Bell } = bones;
    Body.position.set(-0.035 * run * side, Body.userData.rest.y + run * 0.042 * bob + 0.008 * breath, 0);
    Body.rotation.set(0.10 * run + 0.12 * st.roar - 0.10 * st.up + 0.16 * toss - 0.26 * hurt, -0.10 * run * side - 0.28 * toss, 0.055 * run * side + 0.10 * d * (1 - k) * Math.sin(t * 3.4));
    Head.rotation.set(0.03 * breath - 0.08 * run + 0.05 * st.roar - 0.10 * st.up - 0.20 * hurt, 0.09 * run * side + 0.18 * toss + 0.05 * Math.sin(t * 1.3), 0.05 * Math.sin(t * 1.7) - 0.05 * run * side + 0.18 * d * (1 - k) * Math.sin(t * 3.4 + 0.8) + 0.10 * k * Math.sin(t * 5));
    Bell.rotation.set(-0.12 * run * (1 + bob) - 0.3 * hurt, 0, 0.16 * Math.sin(t * 4.6) + 0.18 * run * side);
  }
  act.dispose = () => [...tails, flame].forEach((l) => l.dispose());
  return act;
}

/** 分身のキツネ。wag: しっぽを ふるか。ちがいは しっぽの動きだけ */
const fox = (wag) => ({ geoOf, material }) => {
  const root = new THREE.Group();
  const all = new THREE.Group();
  const mesh = (name) => {
    const m = new THREE.Mesh(geoOf(name), material('Skin'));
    m.castShadow = m.receiveShadow = true;
    all.add(m);
    return m;
  };
  mesh('Mini');
  const legs = [[-1, 0.06], [1, 0.06], [-1, -0.34], [1, -0.34]].map(([s, z], i) => {
    const m = mesh('MiniLeg');
    m.position.set(s * 0.125, 0.255, z);
    return { m, at: i === 0 || i === 3 ? 0 : Math.PI };
  });
  const tail = createLimb(geoOf('MiniTail'), material('Skin'), 6);
  tail.root.rotation.order = 'ZXY';
  tail.root.position.set(0, 0.43, -0.42);
  all.add(tail.root);
  root.add(all);
  return {
    root,
    update(dt, clock) {
      const p = clock * 15;
      for (const { m, at } of legs) m.rotation.x = 0.7 * Math.sin(p + at);
      all.position.y = 0.05 * Math.abs(Math.sin(p));
      const w = wag ? clock * 11 : 0;
      const side = Math.sin(w);
      tail.root.rotation.set(-0.16, 0, wag ? 1.0 * Math.sign(side) * Math.abs(side) ** 0.6 : 0); // まん中は すばやく通る。いつ見ても、かたむいて見える
      tail.bones.forEach((b, j) => b.rotation.set(0, 0, wag && j ? 0.13 * Math.sin(w - j * 0.35) : 0));
    },
  };
};

/** 朱ぬりの台に立つ、青い きつね火の柱 */
function pillar({ geoOf, material }) {
  const root = new THREE.Group();
  const stand = new THREE.Mesh(geoOf('Lantern'), material('Skin'));
  stand.castShadow = stand.receiveShadow = true;
  root.add(stand);
  const flames = [[0, 0, 2.62, 2.2], [-0.40, 0.12, 1.55, 1.30], [0.40, 0.12, 1.75, 1.30]].map(([x, z, tall, wide], i) => {
    const l = createLimb(geoOf('Flame'), glow(), 5);
    l.root.position.set(x, 0.96, z);
    l.root.castShadow = l.root.receiveShadow = false;
    root.add(l.root);
    return { ...l, tall, wide, i };
  });
  return {
    root,
    update(dt, clock) {
      for (const f of flames) {
        const t = clock * 7 + f.i * 2.1;
        f.root.scale.set(f.wide * (1 - 0.05 * Math.sin(t * 1.3)), f.tall * (1 + 0.05 * Math.sin(t * 1.3)), f.wide);
        f.bones.forEach((b, j) => b.rotation.set(0, 0, j ? 0.12 * Math.sin(t - j * 1.0) : 0));
      }
    },
  };
}

export default {
  url: new URL('../models/boss_kyoto.glb', import.meta.url).href,
  surface: { Skin: 'coat', Body_Skin: 'silk', ArmL_Skin: 'silk', ArmR_Skin: 'silk', LegL_Skin: 'silk', LegR_Skin: 'silk', Fan_Skin: 'paper', Lantern_Skin: 'stone', Gold: 'metal', FootL_Leather: 'wood', FootR_Leather: 'wood' },
  sway: 1.1,
  bones,
  glow: 0xf5a623,
  eye: { r: 0.142, tilt: 0.087, glint: '0.13' },
  drops: {
    critter: { make: fox(true), from: [1.6, 2.4] },
    decoy: { make: fox(false), from: [1.6, 2.4] },
    wall: { make: pillar, rise: 4 },
  },
  rig,
};
