// かいとう アライグマ (ニューヨーク)。黄色いタクシーで にげながら、うしろへ物を投げる。落とした宝を 6 つ ひろって追いつくと勝ち。
// 車は うしろ (トランク) が +z。アライグマは屋根の上で、こちらを ふり向いている。
import { AdditiveBlending, CanvasTexture, Group, Mesh, MeshBasicMaterial, Sprite, SpriteMaterial, Vector3 } from 'three';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const WHEELS = ['WheelFL', 'WheelFR', 'WheelBL', 'WheelBR'];
const bones = {
  Body: null, Trunk: 'Body', Heap: 'Body', Crown: 'Body', Gems: 'Body', Spill: 'Body',
  Torso: 'Body', Head: 'Torso', BrowL: 'Head', BrowR: 'Head', LidL: 'Head', LidR: 'Head', Grin: 'Head', Oops: 'Head', Hat: 'Head',
  WheelFL: null, WheelFR: null, WheelBL: null, WheelBR: null,
};
const face = { lid: [-0.46, 0.38], brow: [0.42, 0.02] };
const D = Math.PI / 180;
const clamp = (v) => Math.min(1, Math.max(0, v));
const TYRE = 0.2 * 3.4; // 道の上でのタイヤの半径 (m)
/** 宝が なくなる順番 (stuck がここまで来たら、ぽんと とび出して消える) */
const LOSE = [['Spill', 0.1], ['Crown', 0.4], ['Gems', 0.72]];

function rig({ bones, eyeUniforms, geoOf, material, piece }) {
  const limb = (geo, kind, joints, at, parent) => {
    const l = createLimb(geoOf(geo), material(kind), joints);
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
  const cape = limb('Cape', 'Shiny', 5, [0, 0.335, -0.135], bones.Torso);
  const drops = [[-0.40, 0.40, 0.10], [0.42, 0.36, 0.08], [-0.30, 0.52, 0.12]].map(([x, y, z], i) => {
    const p = piece('Sweat');
    p.position.set(x, y, z);
    bones.Head.add(p);
    return { p, x, y, z, i };
  });
  for (const w of WHEELS) bones[w].rotation.order = 'ZXY';
  const palm = new Vector3();
  const st = { time: 0, spin: 0, roll: 0, roar: 0, up: 0, toss: [0, 0], dizzy: 0, kind: 0, stuck: 0, lean: 0, x: null, hat: 0, laugh: 0, lost: LOSE.map(() => 0) };

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0 }) {
    st.time += dt;
    const t = st.time;
    st.roll = near(st.roll, Math.min(1, Math.abs(walk) / 6), 6, dt);
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    st.toss = [throwing, slam].map((on, i) => (on ? 1 : Math.max(0, st.toss[i] - dt * 2)));
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 8, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.stuck = near(st.stuck, stuck, 6, dt);
    const { dizzy: d, kind: k } = st;
    const worry = clamp((st.stuck - 0.45) / 0.3) * (1 - k) * (1 - d); // あせり
    const open = Math.max(d, k, hurt);
    // 左右へ寄る速さで、車を傾ける
    const { x } = bones.Body.parent?.position ?? { x: 0 };
    const side = dt > 0 && st.x !== null ? (x - st.x) / dt : 0;
    st.x = x;
    st.lean = near(st.lean, Math.max(-1, Math.min(1, side / 4)), 6, dt);
    // ときどき、肩をゆらして笑う
    st.laugh = near(st.laugh, Math.sin(t * 1.1) > 0.1 && worry < 0.3 && !d && !k && !raise ? 1 : 0, 7, dt);
    const ha = st.laugh * Math.abs(Math.sin(t * 11));

    // 車
    const shake = st.roll * (1 - d);
    const body = bones.Body;
    body.position.y = body.userData.rest.y + shake * (0.010 * Math.sin(t * 23) + 0.008 * Math.sin(t * 9.3)) + 0.004 * Math.sin(t * 31) * (1 - d) - 0.055 * d * (1 - k);
    body.rotation.set(0.012 * shake * Math.sin(t * 11) + 0.05 * d * (1 - k) - 0.06 * hurt, -0.10 * st.lean, 0.065 * st.lean + 0.010 * shake * Math.sin(t * 14) + 0.035 * d * (1 - k) * Math.sin(t * 3.4));
    st.spin -= (walk * dt) / TYRE; // 向こうへ走る
    WHEELS.forEach((name, i) => {
      const s = i % 2 ? 1 : -1;
      bones[name].rotation.set(st.spin, 0, -s * 0.16 * d * (1 - k));
    });
    bones.Trunk.rotation.x = -0.03 + 0.05 * shake * Math.sin(t * 17) + 0.18 * hurt + 0.10 * d * (1 - k) * (1 + Math.sin(t * 3.4));

    // 宝は、ひろわれるごとに へる
    bones.Heap.position.y = bones.Heap.userData.rest.y - 0.02 * st.stuck + 0.006 * shake * Math.sin(t * 19);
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

    // 腕。0 = 真上、90 = 真横
    const windup = st.up;
    arms.forEach((a, i) => {
      const s = a.side;
      const q = st.toss[i];
      const swing = Math.sin(q * Math.PI);
      const wave = Math.sin(t * 2.6 + s);
      let out = mix(84 + 7 * wave, 48, Math.max(windup * (i ? 1 : 0.35), swing));
      out = mix(out, 58 + 12 * Math.sin(t * 13 + s), worry * (1 - swing)); // あせって ばたばた
      out = mix(out, 108 + 8 * Math.sin(t * 5 + s), d * (1 - k));
      out = mix(out, i ? 66 : 50 + 17 * Math.sin(t * 8), k); // 右手は帽子、左手をふる
      const pitch = -34 * windup * i + (q > 0.55 ? -40 : 78) * swing;
      a.root.rotation.set(pitch * D, 0, -s * out * D);
      const curl = mix(mix(mix(6 + 3 * wave, 2, Math.max(swing, windup * i)), 9, worry), i ? 5 : 2, k) - 12 * d * (1 - k);
      a.bones.forEach((b, j) => b.rotation.set(j ? (3 + (q > 0.55 ? -6 : 8) * swing) * D : 0, 0, j ? s * curl * D : 0));
    });

    // しっぽは右へ出て、上へ まき上がる
    tail.root.rotation.set(-20 * D, 0, (-74 + 5 * Math.sin(t * 2.2) - 14 * d) * D);
    tail.bones.forEach((b, j) => b.rotation.set(0, 0, j ? (13 * (1 - 1.25 * d * (1 - k)) + (4 + 5 * worry) * Math.sin(t * (2.6 + 5 * worry) - j * 0.6)) * D : 0));
    // マントは、走る風で ひらく
    const wind = 0.35 + 0.65 * st.roll;
    cape.root.rotation.set((-36 * wind - 10 + 3 * Math.sin(t * 6)) * D, 0, Math.PI + 0.05 * Math.sin(t * 3.1));
    cape.bones.forEach((b, j) => b.rotation.set(j ? (-5 * wind + 7 * wind * Math.sin(t * 8 - j * 1.1)) * D : 0, 0, j ? 1.6 * D * Math.sin(t * 5 - j) : 0));

    // 体と顔
    const throwTwist = Math.sin(st.toss[0] * Math.PI) - Math.sin(st.toss[1] * Math.PI);
    bones.Torso.position.y = bones.Torso.userData.rest.y + 0.012 * ha;
    bones.Torso.rotation.set(-0.07 * windup + 0.10 * Math.abs(throwTwist) + 0.05 * ha - 0.18 * hurt, 0.35 * throwTwist, -0.12 * st.lean + 0.05 * Math.sin(t * 2.1) + 0.13 * d * (1 - k) * Math.sin(t * 3.4 + 0.6));
    bones.Head.rotation.set(0.06 - 0.07 * ha + 0.10 * st.roar - 0.12 * hurt + 0.10 * k, -0.22 * throwTwist + 0.12 * Math.sin(t * 1.3) * (1 - d) + 0.16 * worry * Math.sin(t * 7), 0.09 * Math.sin(t * 1.7) * (1 - d) + 0.16 * d * (1 - k) * Math.sin(t * 3.4) + 0.07 * k * Math.sin(t * 5));
    const oops = Math.max(worry > 0.5 ? 1 : 0, d * (1 - k) > 0.5 ? 1 : 0, hurt > 0.3 && !k ? 1 : 0) * (k < 0.5 ? 1 : 0);
    bones.Oops.visible = oops > 0;
    bones.Grin.visible = !oops;
    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      const blink = open < 0.1 && Math.sin(t * 0.9) > 0.997 ? 1 : 0;
      const wide = Math.max(open, worry * 0.75);
      bones[`Lid${name}`].rotation.set(mix(mix(face.lid[0], -1.25, wide), 0.5, blink), 0, s * face.lid[1] * (1 - wide));
      const brow = bones[`Brow${name}`];
      brow.rotation.z = s * mix(face.brow[0], -0.28, wide);
      brow.position.y = brow.userData.rest.y - mix(face.brow[1], -0.035, wide) + 0.012 * ha;
    }
    eyeUniforms.uEyeMood.value.set(k, Math.max(hurt * (1 - d), 0.3) * (1 - k) * (1 - d), d * (1 - k));
    eyeUniforms.uSpin.value = (t * 0.9) % 1;
    for (const { p, x: sx, y, z, i } of drops) {
      const q = (t * 1.3 + i * 0.37) % 1;
      const show = Math.max(worry, 0.8 * d * (1 - k));
      p.visible = show > 0.05;
      p.position.set(sx * (1 + 0.45 * q), y + 0.10 * Math.sin(q * Math.PI) - 0.16 * q * q, z);
      p.rotation.z = -Math.sign(sx) * 0.7 * (1 - q);
      p.scale.setScalar(Math.max(0.001, show * 1.25 * Math.sin(q * Math.PI) ** 0.5));
    }

    // 帽子。負けたら右手で とって、おじぎする
    const hat = bones.Hat;
    hat.position.copy(hat.userData.rest);
    hat.position.y += 0.02 * ha + 0.10 * hurt;
    hat.rotation.set(0, 0, 0.10 * hurt);
    if (k > 0.01) {
      arms[1].glove.updateWorldMatrix(true, false);
      bones.Head.updateWorldMatrix(true, false);
      bones.Head.worldToLocal(arms[1].glove.localToWorld(palm.set(0, 0.20, 0.05)));
      hat.position.lerp(palm, k);
      hat.rotation.z = -0.55 * k + 0.1 * k * Math.sin(t * 4);
    }
  }
  act.dispose = () => [...arms, tail, cape].forEach((l) => l.dispose());
  return act;
}

const bright = {};
/** 夜の道に しずまないように、自分の色で明るくする。1 回だけ作る */
function lifted(material, kind) {
  return (bright[kind] ??= (() => {
    const base = material(kind);
    const m = base.clone();
    m.onBeforeCompile = (s, r) => {
      base.onBeforeCompile(s, r);
      s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n  totalEmissiveRadiance += diffuseColor.rgb * 0.6;');
    };
    m.customProgramCacheKey = () => `${base.customProgramCacheKey()}-lid`;
    return m;
  })());
}

/** 立って ころがってくる、ゴミかんの ふた。少し ななめを向いて、おもてを見せる */
function cover({ geoOf, material }) {
  const wheel = new Group();
  for (const [name, kind] of [['Cover', 'Steel'], ['Paint', 'Shiny']]) {
    const m = new Mesh(geoOf(name), lifted(material, kind));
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
    const m = new Mesh(geoOf(name), material(kind));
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
  surface: { Skin: 'coat', Torso_Leather: 'twill', Arm_Shiny: 'twill', Cape_Shiny: 'silk', Hat_Leather: 'silk', Hat_Shiny: 'silk', Glove_Shiny: 'cotton', Body_Shiny: 'enamel', Trunk_Shiny: 'leather', Leather: 'leather', Crate_Leather: 'wood', Crate_Shiny: 'wood', Steel: 'metal', Gold: 'metal' },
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
