// おばけ ちょうちん (おまつり)。町の明かりを すいとって、くらい道を 1 本足で はねてくる。消えた ちょうちんに 8 回さわると勝ち。
import { AdditiveBlending, Bone, CanvasTexture, Color, Float32BufferAttribute, Group, Matrix4, Mesh, Skeleton, SkinnedMesh, Sprite, SpriteMaterial, Uint16BufferAttribute } from 'three';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const bones = {
  Body: null, Rim: 'Body', Bowl: 'Rim', Fire: 'Rim', Head: 'Rim', Dome: 'Head', BrowL: 'Head', BrowR: 'Head', LidL: 'Head', LidR: 'Head',
  Leg: null, Foot: null,
};
const face = { lid: [-0.44, 0.42], brow: [0.42, 0.035] };
const D = Math.PI / 180;
const LONG = 0.42; // 下の胴の長さ (blender の LONG)
const FOLDS = 6; // 下の胴の骨の数
const SCALE = 3.4; // ゲームでの大きさ

// ---- くらい道でも光って見える材質。1 回だけ作る ----
const glows = {};
/** もとの材質に、自分の色の光を足す */
function glow(material, kind, power) {
  return (glows[`${kind}${power}`] ??= (() => {
    const base = material(kind);
    const m = base.clone();
    m.emissive = new Color(0xffffff);
    m.emissiveIntensity = power;
    m.onBeforeCompile = (s, r) => {
      base.onBeforeCompile(s, r);
      s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n  totalEmissiveRadiance *= vColor.rgb;');
    };
    m.customProgramCacheKey = () => `${base.customProgramCacheKey()}-glow`;
    return m;
  })());
}
let haloMap;
/** 明かりの まわりの、ぼんやりした光 */
function halo(color, size, opacity) {
  if (!haloMap) {
    const c = Object.assign(document.createElement('canvas'), { width: 64, height: 64 });
    const g = c.getContext('2d');
    const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    r.addColorStop(0, 'rgba(255,255,255,1)');
    r.addColorStop(0.45, 'rgba(255,255,255,0.5)');
    r.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = r;
    g.fillRect(0, 0, 64, 64);
    haloMap = new CanvasTexture(c);
  }
  const m = (glows[`halo${color}${opacity}`] ??= new SpriteMaterial({ map: haloMap, color, opacity, transparent: true, blending: AdditiveBlending, depthWrite: false, toneMapped: false }));
  const s = new Sprite(m);
  s.scale.setScalar(size);
  s.renderOrder = 5; // 地面や空を塗ったあとで重ねる
  return s;
}
const solid = (geo, mat) => Object.assign(new Mesh(geo, mat), { castShadow: true, receiveShadow: true });

/** じゃばらの胴。紙と はっぴを、同じ骨で のびちぢみさせる */
function bellows(meshes) {
  const step = LONG / FOLDS;
  const chain = Array.from({ length: FOLDS + 1 }, () => new Bone());
  chain.forEach((c, i) => i && chain[i - 1].add(c));
  const root = new Group().add(chain[0]);
  const skeleton = new Skeleton(chain, chain.map((_, i) => new Matrix4().makeTranslation(0, -i * step, 0)));
  for (const { geometry: geo, material } of meshes) {
    if (!geo.attributes.skinIndex) {
      const index = [];
      const weight = [];
      const { position } = geo.attributes;
      for (let i = 0; i < position.count; i++) {
        const at = Math.min(FOLDS, Math.max(0, position.getY(i) / step));
        const k = Math.min(FOLDS - 1, Math.floor(at));
        index.push(k, k + 1, 0, 0);
        weight.push(1 - (at - k), at - k, 0, 0);
      }
      geo.setAttribute('skinIndex', new Uint16BufferAttribute(index, 4));
      geo.setAttribute('skinWeight', new Float32BufferAttribute(weight, 4));
    }
    const m = new SkinnedMesh(geo, material);
    m.bind(skeleton, new Matrix4());
    m.castShadow = m.receiveShadow = true;
    m.frustumCulled = false;
    root.add(m);
  }
  return {
    root, chain, dispose: () => skeleton.dispose(),
    /** size: のび (1 = もとの長さ)、lean・side: 全体の曲がり (rad) */
    set(size, lean, side) {
      chain.forEach((c, i) => {
        c.position.y = i ? step * size : 0;
        c.rotation.set(lean / FOLDS, 0, side / FOLDS);
      });
    },
  };
}

function rig({ bones, eyeUniforms, geoOf, material, piece }) {
  const paper = glow(material, 'Leather', 0.42);
  const fire = glow(material, 'Skin', 1);
  const soft = [glow(material, 'Skin', 0.31), glow(material, 'Shiny', 0.3)]; // くらい中でも、手足・はっぴ・うちわが しずまないように
  for (const m of bones.Head.children) if (m.material === material('Leather')) m.material = paper;
  for (const name of ['Dome', 'Bowl', 'Fire']) bones[name].children.forEach((m) => { if (m.isMesh) Object.assign(m, { material: fire, castShadow: false }); });

  const low = bellows(piece('Low').children.map((m) => ({ geometry: m.geometry, material: m.material === material('Leather') ? paper : m.material })));
  low.root.position.y = 0.10; // 下の枠の上
  bones.Body.add(low.root);
  low.chain[FOLDS].add(bones.Rim);
  bones.Rim.position.set(0, 0, 0);

  const tongue = createLimb(geoOf('Tongue'), material('Skin'), 9);
  tongue.root.rotation.order = 'YXZ';
  tongue.root.position.set(0.16, 0.035, 0.16);
  bones.Rim.add(tongue.root);

  // side -1 = 画面の左。うちわを持つ
  const arms = [[-1, 'Grip'], [1, 'Hand']].map(([side, hold]) => {
    const limb = createLimb(geoOf('Arm'), material('Skin'), 6);
    limb.root.rotation.order = 'ZXY';
    limb.root.position.set(side * 0.60, 0.02, 0.02);
    limb.root.add(piece('Sleeve'));
    low.chain[FOLDS - 1].add(limb.root);
    const p = piece(hold);
    p.position.y = 0.075;
    limb.bones[5].add(p);
    return { ...limb, side, hand: p };
  });

  bones.Body.parent.traverse((m) => {
    if (m.isMesh && m.material !== paper && m.material !== fire) m.material = { [material('Skin').uuid]: soft[0], [material('Shiny').uuid]: soft[1] }[m.material.uuid] ?? m.material;
  });

  const st = { time: 0, hop: 0, run: 0, roar: 0, up: 0, slam: 0, dizzy: 0, kind: 0, stuck: 0, size: 1, speed: 0, jaw: 0.2 };

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0 }) {
    st.time += dt;
    const t = st.time;
    st.run = near(st.run, dizzy ? 0 : Math.min(1, Math.abs(walk) / 3), 7, dt);
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    st.slam = slam || throwing ? 1 : Math.max(0, st.slam - dt * 2.4);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.stuck = near(st.stuck, kind ? 1 : stuck, 5, dt);
    const { dizzy: d, kind: k, run } = st;
    const open = Math.max(d, k, hurt);
    const toss = Math.sin(st.slam * Math.PI);

    // ---- 1 本足で はねる。地面にいるあいだ、足は道といっしょに うしろへ流れる ----
    const rate = 1.7 + Math.min(1.5, Math.abs(walk) * 0.17); // 1 秒に はねる回数
    st.hop = (st.hop + dt * rate) % 1;
    const ON = 0.40; // 地面にいる割合
    const high = mix(0.035, 0.17, run) * (1 - d) * (1 - 0.6 * st.up);
    const reach = Math.min(0.17, (Math.abs(walk) / SCALE) * (ON / rate) / 2);
    const land = st.hop < ON;
    const u = land ? st.hop / ON : (st.hop - ON) / (1 - ON);
    const press = land ? Math.sin(u * Math.PI) : 0;
    const air = land ? 0 : 4 * u * (1 - u);
    const dip = high * 0.55 * press; // つぶれの速さを、はねる速さに そろえる
    const footZ = land ? mix(reach, -reach, u) : mix(-reach, reach, u * u * (3 - 2 * u));
    const footY = high * air + 0.05 * run * air;
    const sway = 0.10 * d * (1 - k) * Math.sin(t * 3.4);
    bones.Foot.position.set(0, 0.20 + footY, footZ);
    bones.Foot.rotation.x = land ? 0 : 0.50 * run * Math.sin(u * Math.PI * 2) * (1 - u * 0.5);
    bones.Body.position.set(sway, 0.50 + high * air - dip, 0);
    bones.Body.rotation.set(0.05 * run, 0.05 * Math.sin(t * 1.7), -sway * 0.8);
    // 足は、枠の底と足首を つなぐ
    const top = bones.Body.position.y + 0.02;
    const dy = top - bones.Foot.position.y;
    bones.Leg.position.set(sway, top, 0);
    bones.Leg.scale.set(1, Math.hypot(dy, footZ, sway) / 0.32, 1);
    bones.Leg.rotation.set(-Math.atan2(footZ, dy), 0, -Math.atan2(sway, dy));

    // ---- じゃばら。ばねで おくれて のびちぢみする ----
    const want = 1.14 + 0.30 * air * run - 0.42 * press * run + 0.05 * Math.sin(t * 3) + 0.85 * st.up - 0.55 * toss * (1 - st.up) + 0.22 * st.roar - 0.35 * hurt + d * (0.10 + 0.22 * Math.sin(t * 5)) + 0.10 * k * Math.sin(t * 6);
    const h = Math.min(dt, 0.033);
    st.speed += ((want - st.size) * 260 - st.speed * 15) * h;
    st.size = Math.min(2.1, Math.max(0.42, st.size + st.speed * h));
    low.set(st.size, 0.38 * st.jaw + 0.06 + 0.08 * run + 0.10 * st.roar - 0.14 * st.up + 0.25 * toss - 0.30 * hurt, 0.05 * Math.sin(t * 1.9) + 0.34 * d * (1 - k) * Math.sin(t * 3.1) + 0.12 * k * Math.sin(t * 4));

    // ---- 口と舌 ----
    const chew = 0.03 * Math.sin(t * 6.3);
    st.jaw = near(st.jaw, mix(0.27 + 0.20 * st.roar + 0.20 * st.up + 0.18 * toss + 0.10 * air * run + chew, 0.24 + 0.03 * Math.sin(t * 5), Math.max(d, k)), 16, dt);
    bones.Head.rotation.set(-st.jaw, 0, 0.05 * Math.sin(t * 2.3) + 0.10 * d * Math.sin(t * 4.1));
    bones.Fire.scale.set(1, (0.86 + 0.14 * Math.sin(t * 17) + 0.06 * Math.sin(t * 29) + 0.5 * st.jaw) * mix(1, 0.7, st.stuck), 1);
    const wag = Math.sin(t * 4.2);
    tongue.root.rotation.set((80 - 14 * st.roar - 8 * st.up) * D, (13 + 7 * wag * (1 - d)) * D, 0);
    const droop = [0, 0, 0, 10, 22, 22, 6, -14, -22]; // 口のふちを こえて たれ、先が くるんと上がる
    tongue.bones.forEach((b, j) => b.rotation.set(
      j ? (mix(droop[j], j > 3 ? 15 : droop[j], d) - (st.roar + st.up) * 9 * (j > 2) + (5 + 4 * st.roar) * Math.sin(t * 5.2 - j * 0.8)) * D : 0, 0,
      j ? (3.5 * wag + 4 * Math.sin(t * 4.2 - j * 0.6)) * D * (1 - 0.6 * d) : 0,
    ));

    // ---- うで ----
    for (const a of arms) {
      const fan = a.side < 0;
      const wave = Math.sin(t * 3.1 + a.side);
      const lift = Math.max(st.up, 0.75 * st.roar, k);
      const out = mix(fan ? 72 : 88, fan ? 44 : 40, lift) + 5 * wave - 9 * air * run + 7 * press * run + 24 * d + 20 * toss; // 0 = 真上、90 = 真横
      a.root.rotation.set((14 + 16 * st.roar - 10 * st.up + 46 * toss) * D, 0, -a.side * out * D);
      a.bones.forEach((b, j) => b.rotation.set(j > 2 ? 7 * D : 0, 0, j > 1 ? a.side * (mix(fan ? 13 : 17, 5, lift) + 2 * Math.sin(t * 3.4 - j * 0.7) + (fan ? 0 : 8 * k * Math.sin(t * 9)) - 12 * d) * D : 0));
      a.hand.rotation.set(fan ? -0.62 + (0.10 + 0.34 * k) * Math.sin(t * (4 + 5 * k)) : -0.25, fan ? 0.22 * Math.sin(t * 4 + 1) : 0, 0);
    }

    // ---- 顔 ----
    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      const blink = open < 0.1 && Math.sin(t * 0.9) > 0.997 ? 1 : 0;
      bones[`Lid${name}`].rotation.set(mix(mix(face.lid[0], -1.25, open), 0.5, blink), 0, s * face.lid[1] * (1 - open));
      const brow = bones[`Brow${name}`];
      brow.rotation.z = s * mix(face.brow[0], -0.25, open);
      brow.position.y = brow.userData.rest.y - mix(face.brow[1], -0.03, open);
    }
    eyeUniforms.uEyeMood.value.set(k, Math.max(hurt * (1 - d), 0.3) * (1 - k) * (1 - d), d * (1 - k));
    eyeUniforms.uSpin.value = (t * 0.9) % 1;

    // すいとった明かり。町に もどるほど、体の光が よわくなる
    paper.emissiveIntensity = mix(0.85, 0.12, st.stuck) * (1 + 0.10 * Math.sin(t * 11) * Math.sin(t * 7));
    fire.emissiveIntensity = mix(1.1, 0.45, st.stuck);
    for (const m of soft) m.emissiveIntensity = mix(0.55, 0.10, st.stuck);
  }
  act.dispose = () => { low.dispose(); tongue.dispose(); arms.forEach((a) => a.dispose()); };
  return act;
}

// ---- 道に出す物 ----

/** 部品をまとめる。肌 (Skin) は power の強さで光る。ほかの材質の部品は「名前 + 材質」で入っている */
function gather({ geoOf, material }, name, power, kinds = ['Shiny']) {
  return new Group().add(solid(geoOf(name), glow(material, 'Skin', power)), ...kinds.map((k) => solid(geoOf(name + k), material(k))));
}

/** さわる ちょうちん。あたたかい黄色に光って、ゆっくりまわる */
function lamp(kit) {
  const spin = gather(kit, 'Lamp', 2.0, ['Shiny', 'Gold']);
  spin.scale.setScalar(1.2);
  const light = halo(0xffb43a, 3.4, 1);
  light.scale.y = 1.9; // 地面で まっすぐ切れて見えない高さ
  const root = new Group().add(spin, light);
  return { root, update(dt) { spin.rotation.y += dt * 2.2; } };
}

/** 地面を走る、青白い火の列 */
function wisps(kit) {
  const list = [[-0.78, 0.93, 0.06], [-0.41, 0.74, -0.06], [-0.03, 1, 0.08], [0.36, 0.76, -0.06], [0.70, 0.90, 0.06]].map(([x, size, z], i) => {
    const f = gather(kit, 'Wisp', 1.0);
    f.position.set(x, 0, z);
    f.userData = { size, i };
    return f;
  });
  const light = halo(0x3a7bff, 2.8, 0.6);
  light.position.y = 0.4;
  const root = new Group().add(...list, light);
  return {
    root,
    update(dt, clock) {
      for (const f of list) {
        const { size, i } = f.userData;
        const w = Math.sin(clock * 11 + i * 2.1);
        f.scale.set(size * (1 - 0.05 * w), size * (0.94 + 0.06 * w), size);
        f.rotation.z = 0.08 * Math.sin(clock * 6 + i * 1.7);
      }
    },
  };
}

/** ぬりかべ。のっそり 左右に ゆれる */
function wall(kit) {
  const body = gather(kit, 'Wall', 0.6);
  const root = new Group().add(body);
  const phase = Math.random() * 6;
  return { root, update(dt, clock) { body.rotation.z = 0.035 * Math.sin(clock * 5 + phase); } };
}

/** とんでくる火の玉。まわりの炎が ゆらめく */
function orb(kit) {
  const body = new Group().add(gather(kit, 'Orb', 1.0));
  const mat = glow(kit.material, 'Skin', 1.0);
  // [横への かたむき, うしろへの かたむき, 大きさ]
  const licks = [[0, -0.25, 1.0], [-0.55, -0.35, 0.86], [0.55, -0.35, 0.86], [-1.15, -0.5, 0.66], [1.15, -0.5, 0.66], [-0.3, -0.95, 0.95], [0.3, -0.95, 0.95], [0, -1.5, 0.9]].map(([side, back, size], i) => {
    const m = solid(kit.geoOf('Lick'), mat);
    m.rotation.order = 'XZY';
    m.rotation.set(back, 0, -side);
    m.position.set(0, 0.26, 0).applyEuler(m.rotation);
    m.userData = { size, i };
    body.add(m);
    return m;
  });
  body.scale.setScalar(1.15);
  const light = halo(0x7a4dff, 2.6, 0.6);
  light.position.z = -0.2;
  body.add(light);
  const root = new Group().add(body);
  return {
    root,
    update(dt, clock) {
      body.position.y = 0.56 + 0.03 * Math.sin(clock * 7);
      body.rotation.z = 0.10 * Math.sin(clock * 5);
      for (const m of licks) {
        const { size, i } = m.userData;
        m.scale.set(size, size * (0.70 + 0.14 * Math.sin(clock * 13 + i * 1.9)), size);
      }
    },
  };
}

export default {
  url: new URL('../models/boss_festival.glb', import.meta.url).href,
  surface: { Skin: 'skin', Dome_Skin: 'paper', Low_Skin: 'paper', Head_Skin: 'paper', Body_Shiny: 'cotton', Sleeve_Skin: 'cotton', Foot_Shiny: 'wood', Wall_Skin: 'stone', Gold: 'metal' },
  sway: 0.8,
  dim: 0.3,
  bones,
  glow: 0xff6a2a,
  eye: { r: 0.178, tilt: 0.087, glint: '0.13' },
  drops: {
    token: { make: lamp },
    low: { make: wisps, from: [2.4, 2.6] },
    wall: { make: wall, rise: 3.8 },
    mover: { make: orb, from: [0.3, 3.6] },
  },
  rig,
};
