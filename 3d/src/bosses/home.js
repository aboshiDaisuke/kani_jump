// ヤドカリの おうさま (最後の海)。らせんの貝の お城を せおって、ずんずん迫る。負けに近づくたびに、城が 1 か所ずつ割れて なくなっていく。
import { CanvasTexture, Color, Euler, Group, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial, Quaternion, SphereGeometry, Sprite, SpriteMaterial, Vector2, Vector3 } from 'three';
import { toyKit } from '../mikuchan.js';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const bones = {
  Body: null, Head: 'Body', EyeL: 'Head', EyeR: 'Head', MandL: 'Head', MandR: 'Head', AntL: 'Head', AntR: 'Head', Crown: 'Head', Goat: 'Head',
  Cape: 'Body', House: 'Body', Base: 'House', CrackB: 'House', MidF: 'House', CrackF: 'MidF', MidL: 'House', MidR: 'House',
  Spire: 'House', TurL: 'House', TurR: 'House', Tail: 'House', Mini: 'Body',
  CrackS: 'Spire', CrackL: 'MidL', CrackR: 'MidR',
};
const EYE = 0.160; // 目玉の半径 (build_boss_home.py と同じ)
const JOINTS = 6; // 目の柄の骨の数
/**
 * 目の柄の形 [外への開き, 前への倒し, とちゅうからの 外への曲がり, 前への曲がり] (度)、sink: 頭へ ひっこむ深さ (m)、
 * lid: [上まぶた, 下まぶた] (0 = 全開、1 = とじる)、pupil: ひとみの [横, 縦]
 */
const GAZE = {
  proud: { stalk: [15, 8, -14, -4], sink: 0, lid: [0.50, 0.12], pupil: [0.56, 0.24] }, // いばった 半目
  glare: { stalk: [7, 30, -4, -22], sink: 0, lid: [0.40, 0.34], pupil: [0.60, 0.15] }, // 両方そろって にらむ
  rage: { stalk: [5, 16, -2, -6], sink: 0, lid: [0.02, 0.02], pupil: [0.62, 0.27] }, // かっと見ひらく
  fret: { stalk: [24, 10, 26, 14], sink: 0.05, lid: [0.16, 0.05], pupil: [0.34, 0.17] },
  shock: { stalk: [8, 4, 0, 0], sink: 0.29, lid: [0, 0], pupil: [0.24, 0.13] }, // 貝のように ひっこむ
  daze: { stalk: [-58, 20, -4, 0], sink: 0, lid: [0.34, 0.10], pupil: [0.42, 0.20] }, // からまる
  kind: { stalk: [17, 10, -8, 8], sink: 0.03, lid: [0.12, 0.40], pupil: [0.52, 0.50] },
};
const D = Math.PI / 180;
const clamp = (v) => Math.min(1, Math.max(0, v));
const UP = new Vector3(0, 1, 0);

const smooth = (v) => clamp(v) ** 2 * (3 - 2 * clamp(v));

/** 割れる順。at: なん回目の当たりで割れるか、to: とび出す速さ、spin: 回る速さ、stones: いっしょに くずれる石の数 */
const BREAKS = [
  { name: 'TurR', at: 1, to: [1.5, 1.5, -0.3], spin: [1, -4], stones: 9 },
  { name: 'Spire', at: 2, to: [-1.5, 1.6, -0.6], spin: [-1.5, 3.6], stones: 13 },
  { name: 'MidF', at: 4, to: [1.6, 2.0, -0.3], spin: [3, -3], stones: 13 },
  { name: 'TurL', at: 5, to: [-1.5, 1.4, -0.3], spin: [1, 4], stones: 8 },
  { name: 'MidL', at: 5, to: [-1.4, 1.5, -0.6], spin: [-2, 3], stones: 9 },
  { name: 'MidR', at: 6, to: [1.4, 1.5, -0.6], spin: [-2, -3], stones: 13 },
  { name: 'Base', at: 7, to: [0, 0.5, -1.0], spin: [-0.9, 0.3], stones: 18 }, // 負けたあと。小さい貝に ひっこしする
];
/** ひびが 見えはじめる回数。くずれる前に、かならず ひびが入る */
const CRACKS = { CrackS: 1, CrackF: 2, CrackB: 3, CrackL: 4, CrackR: 4 };
/** 旗を付ける所 [部品, 場所, 向き, 大きさ] */
const FLAGS = [['Spire', [0.01, 0.516, 0], 1, 1.3], ['TurL', [-0.01, 0.765, 0], -1, 0.95], ['TurR', [0.01, 0.765, 0], 1, 0.95]];
/** 足。hip・foot: 右がわの場所、beat: 歩く順番 */
const LEGS = [
  { s: -1, hip: [0.30, 0.35, 0.40], foot: [0.52, 0, 0.66], beat: 0 },
  { s: 1, hip: [0.30, 0.35, 0.40], foot: [0.52, 0, 0.66], beat: 0.5 },
  { s: -1, hip: [0.36, 0.36, 0.16], foot: [0.96, 0, 0.12], beat: 0.5 },
  { s: 1, hip: [0.36, 0.36, 0.16], foot: [0.96, 0, 0.12], beat: 0 },
];
const THIGH = 0.40;
const SHIN = 0.46;
const DUTY = 0.56; // 1 歩のうち、足が地面についている間
const BIG = 1; // 大きなハサミのある側
/** 腕の形。arm・claw: [前への倒し, 外への倒し] (度)。0 = 真上 */
const POSES = {
  rest: { arm: [48, 66], claw: [12, 14] },
  up: { arm: [-10, 34], claw: [-30, 10] }, // 大きく ふりかぶる
  hit: { arm: [76, 40], claw: [122, 4] },
  cock: { arm: [-2, 58], claw: [-22, 34] }, // 小さいハサミで、肩ごしに投げる
  toss: { arm: [70, 30], claw: [84, -4] },
  pull: { arm: [10, 96], claw: [-34, 70] }, // 両うでを ひらいて ためる
  push: { arm: [84, 22], claw: [92, -16] }, // 両手で 前へ おし出す
  tired: { arm: [58, 46], claw: [96, 6] },
  wave: { arm: [16, 52], claw: [-6, 14] },
};
/** 技ごとの [ため, 投げ]。big・small: どちらのハサミを使うか */
const TRICKS = {
  low: { ready: 'cock', go: 'toss', small: true },
  critter: { ready: 'up', go: 'hit', big: true },
  wall: { ready: 'up', go: 'hit', big: true, small: true },
  mover: { ready: 'pull', go: 'push', big: true, small: true },
};
const PUFFS = 22;
const STONES = 44;

let art = null; // 土けむりと あわの絵。1 回だけ描く
function pictures() {
  if (art) return art;
  const draw = (paint) => {
    const c = Object.assign(document.createElement('canvas'), { width: 128, height: 128 });
    paint(c.getContext('2d'));
    return new CanvasTexture(c);
  };
  return (art = {
    dust: draw((g) => {
      for (const [x, y, r] of [[64, 68, 42], [38, 78, 28], [92, 76, 28], [50, 46, 28], [80, 46, 26]]) {
        const f = g.createRadialGradient(x, y - 4, 2, x, y, r);
        f.addColorStop(0, 'rgba(255,248,228,0.85)');
        f.addColorStop(0.6, 'rgba(226,200,156,0.50)');
        f.addColorStop(1, 'rgba(205,172,122,0)');
        g.fillStyle = f;
        g.fillRect(0, 0, 128, 128);
      }
    }),
    foam: draw((g) => {
      const f = g.createRadialGradient(52, 46, 4, 64, 64, 58);
      f.addColorStop(0, 'rgba(255,255,255,0.95)');
      f.addColorStop(0.35, 'rgba(235,250,255,0.35)');
      f.addColorStop(0.82, 'rgba(210,240,255,0.45)');
      f.addColorStop(0.94, 'rgba(255,255,255,0.95)');
      f.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = f;
      g.beginPath();
      g.arc(64, 64, 60, 0, 7);
      g.fill();
    }),
  });
}

let lamp = null; // 窓あかり。自分の色で光る
function lampOf(base) {
  if (lamp) return lamp;
  lamp = base.clone();
  lamp.userData.self = { value: 0.6 };
  lamp.onBeforeCompile = (s, r) => {
    base.onBeforeCompile(s, r);
    s.uniforms.uSelf = lamp.userData.self;
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uSelf;')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n  totalEmissiveRadiance += diffuseColor.rgb * uSelf;');
  };
  lamp.customProgramCacheKey = () => `${base.customProgramCacheKey()}-lamp`;
  return lamp;
}

/** つやのある目玉。横に長い ひとみを、金の輪が ふちどる。夜でも見えるように、すこし自分の色で光る */
function eyeball() {
  const u = { uPupil: { value: new Vector2(0.56, 0.24) }, uRage: { value: 0 } };
  const m = new MeshStandardMaterial({ roughness: 0.30, metalness: 0 });
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vBall;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n  vBall = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        varying vec3 vBall;
        uniform vec2 uPupil;
        uniform float uRage;
        float oval( vec2 p, vec2 r ) {
          float k = max( length( p / r ), 1e-3 );
          return ( k - 1.0 ) * k / max( length( p / ( r * r ) ), 1e-3 );
        }`)
      .replace('#include <map_fragment>', `
        vec3 n = normalize( vBall );
        float d = oval( n.xy, uPupil );
        float ring = oval( n.xy, uPupil + 0.13 );
        float line = oval( n.xy, uPupil + 0.155 );
        if ( n.z < 0.0 ) d = ring = line = 1.0;
        float w = fwidth( d ) * 0.8 + 1e-4;
        vec3 white = mix( vec3( 0.86, 0.96, 0.86 ), vec3( 0.34, 0.66, 0.58 ), smoothstep( 0.95, 0.10, n.z ) );
        vec3 gold = mix( vec3( 1.0, 0.72, 0.10 ), vec3( 0.86, 0.36, 0.02 ), smoothstep( -0.09, 0.0, ring ) );
        gold = mix( gold, vec3( 1.0, 0.16, 0.02 ), uRage ); // おこると、輪が 赤く焼ける
        vec3 dark = mix( vec3( 0.050, 0.006, 0.030 ), vec3( 0.20, 0.03, 0.09 ), smoothstep( 0.10, -0.25, n.y ) );
        vec3 c = mix( white, vec3( 0.26, 0.10, 0.03 ), 1.0 - smoothstep( - w, w, line ) );
        c = mix( c, gold, 1.0 - smoothstep( - w, w, ring ) );
        c = mix( c, dark, 1.0 - smoothstep( - w, w, d ) );
        diffuseColor.rgb = c;`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n  totalEmissiveRadiance += diffuseColor.rgb * 0.28;');
  };
  return { m: toyKit().finish(m, 'king-eye'), u };
}

function rig({ bones, geoOf, material, piece }) {
  const root = bones.Body.parent;
  const stage = new Group(); // 登場のときに、砂の下から まるごと せり上がる
  root.add(stage.add(bones.Body));
  const windows = material('Lamp', 'Spire');
  bones.House.traverse((o) => { if (o.isMesh && o.material === windows) o.material = lampOf(windows); });
  const light = lampOf(windows).userData.self;
  const legs = LEGS.map((leg) => {
    const thigh = piece('Thigh');
    const shin = piece('Shin');
    stage.add(thigh, shin);
    return { ...leg, thigh, shin };
  });
  const arms = [-1, 1].map((s) => {
    const big = s === BIG;
    const arm = new Group().add(piece('Upper'));
    arm.position.set(s * 0.43, 0.56, 0.40).sub(bones.Body.userData.rest);
    const claw = piece('Palm').add(piece('PalmT'));
    const jaw = piece('Jaw').add(piece('JawT'));
    const hinge = new Group();
    hinge.position.set(-0.15, 0.44, 0);
    jaw.position.set(0.15, -0.44, 0);
    claw.add(hinge.add(jaw));
    if (big) claw.add(piece('Cuff'), piece('Knob'));
    claw.position.y = 0.37;
    claw.scale.set(s * (big ? 1 : 0.58), big ? 1 : 0.68, big ? 1 : 0.66); // 小さいほうは、うらがえして左右を合わせる
    arm.add(claw);
    bones.Body.add(arm);
    return { s, big, arm, claw, hinge, now: [48, 66, 12, 14], speed: [0, 0, 0, 0] };
  });
  // 長い柄の先に 飛び出した目。左右べつべつに 動き、しなって おくれる
  const ballGeo = new SphereGeometry(EYE, 36, 24);
  const eyes = [-1, 1].map((s) => {
    const stalk = createLimb(geoOf('Stalk'), material('Skin', 'Stalk'), JOINTS);
    stalk.root.rotation.order = 'ZXY';
    bones[s < 0 ? 'EyeL' : 'EyeR'].add(stalk.root);
    const cup = piece('EyeCup');
    cup.position.y = 0.44 / JOINTS + EYE * 1.18;
    stalk.bones[JOINTS - 1].add(cup);
    const { m, u } = eyeball();
    const ball = new Mesh(ballGeo, m);
    ball.castShadow = ball.receiveShadow = true;
    const [up, low] = [piece('LidUp'), piece('LidLow')];
    const head = new Group().add(ball, up, low); // 柄が曲がっても、顔は前を向く
    cup.add(head);
    // now・speed: [外, 前, 外の曲がり, 前の曲がり, 深さ] の ばね
    return { s, stalk, head, ball, up, low, m, u, now: [15, 8, -14, -4, 0], speed: [0, 0, 0, 0, 0], lid: [0.5, 0.12], look: [0, 0], pupil: [0.56, 0.24], trail: Array(JOINTS).fill(0) };
  });
  // 小さいハサミに はさんで見せる、つぎの とげ貝
  const spikes = piece('Spikes');
  spikes.scale.setScalar(0.001);
  spikes.position.set(-0.02, 0.86, 0);
  arms[0].claw.add(spikes);
  const flags = FLAGS.map(([bone, at, way, size], i) => {
    const l = createLimb(geoOf('Flag'), material('Satin', 'Flag'), 6);
    l.root.position.set(...at);
    l.root.scale.setScalar(size);
    bones[bone].add(l.root);
    return { ...l, way, i };
  });

  // 土けむり・くずれる石・口の あわ
  const puffs = Array.from({ length: PUFFS }, () => {
    const p = new Sprite(new SpriteMaterial({ map: pictures().dust, depthWrite: false, transparent: true }));
    p.visible = false;
    root.add(p);
    return { p, t: 9, life: 1, size: 1, at: new Vector3(), v: new Vector3() };
  });
  const rubble = new InstancedMesh(geoOf('Rubble'), material('Shiny', 'Rubble'), STONES);
  rubble.frustumCulled = false;
  rubble.castShadow = rubble.receiveShadow = true;
  root.add(rubble);
  const tints = ['#ffffff', '#d9b98c', '#ffffff', '#3fb0b4', '#e9d3b0'].map((c) => new Color(c));
  const stones = Array.from({ length: STONES }, (_, i) => {
    rubble.setColorAt(i, tints[i % tints.length]);
    return { t: 9, size: 1, at: new Vector3(), v: new Vector3(), turn: i, spin: 5 + (i % 7) };
  });
  const foam = Array.from({ length: 8 }, (_, i) => {
    const p = new Sprite(new SpriteMaterial({ map: pictures().foam, depthWrite: false, transparent: true }));
    bones.Head.add(p);
    return { p, i, side: i % 2 ? 1 : -1 };
  });
  let [nextPuff, nextStone] = [0, 0];
  const rnd = (a, b) => a + (b - a) * Math.random();
  function puff(x, y, z, size, vx = 0, vy = 0.3, vz = 0) {
    const q = puffs[nextPuff++ % PUFFS];
    Object.assign(q, { t: 0, life: rnd(0.6, 1.05), size });
    q.at.set(x, y, z);
    q.v.set(vx, vy, vz);
  }
  /** けむりの わ */
  function thud(x, z, size, n = 6) {
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2 + rnd(0, 0.6);
      puff(x + Math.sin(a) * size * 0.3, 0.08, z + Math.cos(a) * size * 0.3, size * rnd(0.7, 1.1), Math.sin(a) * size * 1.5, 0.35, Math.cos(a) * size * 1.1);
    }
  }
  function crumbs(x, y, z, n, force = 1, size = 1) {
    for (let i = 0; i < n; i++) {
      const q = stones[nextStone++ % STONES];
      Object.assign(q, { t: 0, size: size * rnd(0.45, 1.25), turn: rnd(0, 6) });
      q.at.set(x + rnd(-0.22, 0.22), y + rnd(-0.18, 0.18), z + rnd(-0.1, 0.25));
      q.v.set(x * 0.6 * force + rnd(-1, 1) * force, rnd(0.4, 1.9) * force, rnd(-0.3, 0.9) * force);
    }
  }

  const st = { time: 0, step: 0, stride: 0.3, go: 0, roar: 0, up: 0, down: 0, trick: 'critter', act: 'critter', landed: true, dizzy: 0, kind: 0, mini: 0, enter: 1, jolt: 0, lagX: 0, lagZ: 0, bare: 0, crown: 0, lagV: 0,  hurt: 0, spill: 0, foot: 0, rise: 0 };
  const broken = BREAKS.map((b) => {
    const bone = bones[b.name];
    return { ...b, bone, t: -1, down: false, at: b.at, p: new Vector3(), v: new Vector3(), r: new Vector3(), tall: bone.userData.rest.y + bones.House.userData.rest.y + bones.Body.userData.rest.y };
  });
  const [hip, foot, knee, dir, side, tip] = Array.from({ length: 6 }, () => new Vector3());
  const [q0, q1] = [new Quaternion(), new Quaternion()];
  const e = new Euler();
  const m4 = new Matrix4();
  const lean = [0, 0, 0, 0];
  const [q2, q3] = [new Quaternion(), new Quaternion()];
  let wasLite = toyKit().isLite();

  function setArm(a, p) { // どちらも体から見た向きで決める
    const [ax, az, cx, cz] = p;
    a.arm.quaternion.copy(q0.setFromEuler(e.set(ax * D, 0, -a.s * az * D)));
    a.claw.quaternion.copy(q0.invert().multiply(q1.setFromEuler(e.set(cx * D, 0, -a.s * cz * D))));
  }
  const pose = (name) => [...POSES[name].arm, ...POSES[name].claw];
  const blend = (name, k) => pose(name).forEach((v, i) => { lean[i] = mix(lean[i], v, k); });

  /** お城: ひびが入り、ぐらぐら ふるえてから、とび出して 落ち、はずんで 砂けむりを上げる */
  function crumble(dt, steps, drift) {
    for (const b of broken) {
      const { bone } = b;
      const { rest } = bone.userData;
      if (steps < b.at) {
        b.t = -1;
        bone.visible = true;
        bone.position.copy(rest);
        bone.rotation.set(0, 0, 0);
        bone.scale.setScalar(1);
        continue;
      }
      if (b.t < 0) {
        b.t = 0;
        b.down = b.out = false;
        b.p.set(0, 0, 0);
        b.v.set(...b.to);
        b.r.set(0, 0, 0);
        st.jolt = 1;
      }
      b.t += dt;
      if (b.t < 0.16) { // ぐらっ
        bone.position.set(0.02 * Math.sin(b.t * 90), 0.012 * Math.sin(b.t * 70), 0).add(rest);
        bone.rotation.set(0, 0, 0.05 * Math.sin(b.t * 80));
        continue;
      }
      if (!b.out) {
        b.out = true;
        crumbs(rest.x, b.tall, rest.z - 0.35, b.stones);
        for (let i = 0; i < 4; i++) puff(rest.x + rnd(-0.25, 0.25), b.tall + rnd(-0.15, 0.2), rest.z - 0.2, rnd(0.45, 0.7), rnd(-0.6, 0.6), 0.4, 0.3);
      }
      b.v.y -= 4.6 * dt;
      b.p.addScaledVector(b.v, dt);
      b.r.x += b.spin[0] * dt * (b.down ? 0.35 : 1);
      b.r.z += b.spin[1] * dt * (b.down ? 0.35 : 1);
      const floor = 0.20 - b.tall;
      if (b.p.y < floor) {
        b.p.y = floor;
        if (!b.down) {
          thud(rest.x + b.p.x, rest.z - 0.4 + b.p.z, 0.62, 5);
          crumbs(rest.x + b.p.x, 0.25, rest.z - 0.4 + b.p.z, 5, 0.8);
        }
        b.down = true;
        b.v.set(b.v.x * 0.5, Math.abs(b.v.y) * 0.30, b.v.z * 0.5);
      }
      if (b.down) b.p.z -= drift * dt; // 道に おいていかれる
      const gone = smooth((b.t - 1.15) / 0.45);
      bone.visible = gone < 1;
      bone.position.copy(b.p).add(rest);
      bone.rotation.set(b.r.x, 0, b.r.z);
      bone.scale.setScalar(Math.max(0.001, 1 - gone));
    }
    for (const [name, at] of Object.entries(CRACKS)) bones[name].visible = steps >= at && steps < 7;
  }

  function act(dt, { walk = 0, roar = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0, level = 0, enter = 1, windup = 0, next = '' }) {
    st.time += dt;
    const t = st.time;
    if (wasLite !== toyKit().isLite()) { // 画質の段が変わったら、作り直す
      wasLite = !wasLite;
      lamp.needsUpdate = true;
    }
    const speed = Math.abs(walk) / 3.4; // 体の大きさで割った、足もとの速さ
    st.go = near(st.go, Math.min(1, speed * 3), 8, dt);
    st.stride = near(st.stride, Math.min(0.5, 0.24 + speed * 0.09), 5, dt);
    st.step += (walk / 3.4) * dt * (DUTY / st.stride);
    st.roar = near(st.roar, roar, 8, dt);
    if (slam || throwing) {
      st.act = throwing ? 'low' : st.trick === 'low' ? 'critter' : st.trick;
      st.down = 1;
      st.up = 0;
      st.landed = false;
    } else {
      st.down = Math.max(0, st.down - dt * 1.5);
      if (windup > 0 && TRICKS[next]) st.trick = next;
      st.up = near(st.up, st.down > 0.7 ? 0 : windup, 9, dt);
    }
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 9, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.enter = enter >= 1 ? Math.min(1, st.enter + dt * 1.5) : enter;
    const { dizzy: d, kind: k, go } = st;
    const down = d * (1 - k);
    const calm = (1 - d) * (1 - k);
    const steps = kind ? 7 : Math.max(level * 2, Math.floor(stuck * 6 + 0.01));
    crumble(dt, steps, speed);
    st.mini = near(st.mini, kind ? 1 : 0, 7, dt);
    st.bare = near(st.bare, steps >= 4 ? 1 : 0, 4, dt);
    st.jolt = Math.max(0, st.jolt - dt * 1.8);
    if (hurt > st.hurt + 0.2) { // 当たった所から、石のかけらが こぼれる
      st.jolt = 1;
      crumbs(0, 1.35, -0.1, steps < 6 ? 7 : 3, 1.1, 0.8);
    }
    st.hurt = hurt;
    const angry = Math.min(1, steps / 3) * (1 - st.bare) * calm; // 半分までは おこり、そのあとは あせる
    const worry = st.bare * calm;
    if (steps >= 3 && steps < 7 && go > 0.3 && (st.spill -= dt) < 0) { // ひびから、ぱらぱら こぼれる
      st.spill = rnd(0.25, 0.6);
      crumbs(rnd(-0.6, 0.6), 1.05, -0.2, 1, 0.35, 0.6);
    }

    // 登場: 砂が もり上がり、お城の先から せり上がって、両方のハサミで 地面を たたく
    const rise = 1 - smooth(st.enter / 0.72);
    const bang = st.enter < 1 ? smooth((st.enter - 0.76) / 0.10) : 0;
    const ready = st.enter < 1 ? (1 - bang) * smooth((st.enter - 0.25) / 0.3) : 0;
    stage.position.set(rise * 0.03 * Math.sin(t * 47), -2.45 * rise, 0);
    stage.rotation.z = rise * 0.05 * Math.sin(t * 21);
    if (st.enter < 0.74 && (st.rise -= dt) < 0) {
      st.rise = 0.045;
      const a = rnd(0, Math.PI * 2);
      puff(Math.sin(a) * 0.75, 0.06, Math.cos(a) * 0.6, rnd(0.5, 0.85), Math.sin(a) * 0.9, 0.9, Math.cos(a) * 0.6);
      crumbs(Math.sin(a) * 0.7, 0.10, Math.cos(a) * 0.5, 1, 1.1, 0.6);
    }
    if (bang > 0.5 && !st.banged) {
      thud(-0.6, 1.0, 0.8, 7);
      thud(0.7, 1.05, 0.9, 7);
      crumbs(0, 0.1, 1.0, 10, 1.2, 0.7);
      st.jolt = 1;
    }
    st.banged = bang > 0.5;

    // 体: 1 歩ごとに しずみ、ついた足の側へ 重さがのる。せなかの城は、少しおくれて ゆれる
    const beat = st.step * Math.PI * 2;
    const hold = st.down > 0 ? smooth(st.down / 0.55) : 0; // 打ちおろした あと、しばらく そのまま
    const strain = st.up * (0.6 + 0.4 * Math.sin(t * 31)); // ふりかぶって ふるえる
    const body = bones.Body;
    const breath = Math.sin(t * 2.2);
    body.position.set(0.035 * go * Math.sin(beat), body.userData.rest.y + 0.022 * go * Math.cos(beat * 2) + 0.012 * breath * (1 - go) - 0.12 * down + 0.05 * Math.max(st.up, ready) - 0.06 * Math.max(hold, bang) + 0.05 * k * Math.abs(Math.sin(t * 5)), body.userData.rest.z - 0.05 * st.up + 0.05 * hold);
    const sideways = st.trick === 'low' ? 0.10 : st.trick === 'mover' ? 0 : -0.07;
    body.rotation.set(0.03 * st.roar - 0.13 * Math.max(st.up, ready) + 0.15 * Math.max(hold, bang) - 0.12 * hurt + 0.10 * down, 0.05 * go * Math.sin(beat) + (st.trick === 'low' ? -0.22 : st.trick === 'mover' ? 0 : 0.14) * st.up * calm, -0.045 * go * Math.sin(beat) + sideways * st.up * calm + 0.006 * strain + 0.05 * k * Math.sin(t * 5));
    st.lagX = near(st.lagX, body.rotation.x, 5, dt);
    st.lagZ = near(st.lagZ, body.rotation.z, 5, dt);
    const [dragX, dragZ] = [st.lagX - body.rotation.x, st.lagZ - body.rotation.z];
    const loose = 1 + 0.35 * Math.min(steps, 6) / 2; // こわれるほど、ぐらつく
    bones.House.rotation.set(0.030 * go * Math.sin(beat * 2 - 0.9) + 0.9 * dragX, 0, (0.045 * go * Math.sin(beat - 0.8) + 0.018 * Math.sin(t * 1.9)) * loose + 0.9 * dragZ + 0.07 * d * Math.sin(t * 3.4 - 0.6) + 0.055 * st.jolt * Math.sin(t * 38));
    bones.House.scale.setScalar(1 + 0.006 * breath);
    bones.Cape.rotation.set(0.03 * Math.sin(t * 2.6) + 0.05 * go + 0.7 * dragX, 0, 0.045 * Math.sin(beat - 1.0) * go + 0.8 * dragZ);
    bones.Cape.scale.set(1 + 0.02 * go * Math.sin(beat * 2 - 1.6), 1, 1 + 0.02 * Math.sin(t * 2.9));
    const peek = worry * smooth((Math.sin(t * 1.15) - 0.55) * 4); // こわれた お城を ふりかえる
    const shout = st.enter < 1 ? bang * Math.sin(t * 40) * 0.03 : 0;
    bones.Head.rotation.set(0.05 * st.roar - 0.12 * Math.max(st.up, ready) + 0.05 * hold - 0.20 * hurt + 0.12 * down - body.rotation.x * 0.3 - 0.08 * peek, 0.05 * Math.sin(t * 1.7) + 0.42 * peek + shout - body.rotation.y * 0.6, -body.rotation.z * 0.6 + 0.14 * down * Math.sin(t * 3.4) + 0.10 * peek);
    // 王冠は、当たると ぽんと はねる。負けが近いほど ずれる
    const hop = hurt > 0.01 ? Math.sin(clamp(1 - hurt) * Math.PI) : 0;
    bones.Crown.position.y = bones.Crown.userData.rest.y + 0.26 * hop + 0.012 * go * Math.abs(Math.sin(beat)) + 0.10 * Math.max(0, bang - 0.6) * (1 - bang) * 6;
    bones.Crown.rotation.set(0.4 * dragX, 0.5 * hop, 0.03 * Math.sin(beat - 1) * go - 0.24 * d - 0.13 * Math.min(1, steps / 6) * (1 - d) + 0.14 * d * Math.sin(t * 3.4 + 1) + 0.25 * hop * Math.sin(t * 20));
    bones.Goat.rotation.set(-0.10 + 1.4 * dragX + 0.10 * go * Math.sin(beat * 2 - 1.4) - 0.4 * hurt, 0, 0.10 * Math.sin(t * 2.3) + 0.16 * go * Math.sin(beat - 1.2) + 1.2 * dragZ);
    const { bare } = st;
    bones.Tail.scale.setScalar(Math.max(0.001, (1 + 0.14 * bare + 0.03 * Math.sin(t * 7) * bare + 0.08 * hurt) * (1 - st.mini)));
    bones.Tail.rotation.z = bare * 0.10 * Math.sin(t * 7) + 0.5 * dragZ;
    bones.Mini.visible = st.mini > 0.01;
    bones.Mini.scale.setScalar(Math.max(0.001, st.mini * (1 + 0.25 * Math.sin(st.mini * Math.PI))));
    bones.Mini.rotation.z = 0.06 * Math.sin(t * 5 - 0.8) * k;

    // 窓あかり。登場で ともり、当たると ちらつき、目を回すと 消えかける
    const flick = Math.sin(t * 13) * Math.sin(t * 7.7) * 0.10;
    light.value = Math.max(0.05, (0.75 + flick + 0.5 * st.roar) * smooth((st.enter - 0.55) * 5) * (1 - 0.8 * d) * (st.jolt > 0.1 && Math.sin(t * 60) > 0 ? 0.25 : 1));
    for (const f of flags) {
      const w = 0.55 + 0.45 * go;
      f.root.rotation.set(0, 0.25 * Math.sin(t * 1.7 + f.i), -f.way * (90 + 16 * (1 - w) - 6 * hurt) * D);
      f.bones.forEach((b, j) => b.rotation.set(j ? (9 + 3.5 * j) * w * Math.sin(t * 8.5 - j * 1.05 + f.i * 2) * D : 0, 0, j ? 2 * f.way * Math.sin(t * 3 - j) * D : 0));
    }

    // 足: 地面についている間は、進んだぶんだけ うしろへ流れる (すべらない)
    body.updateMatrix();
    for (const leg of legs) {
      const at = (((st.step + leg.beat) % 1) + 1) % 1;
      const air = at > DUTY ? (at - DUTY) / (1 - DUTY) : 0;
      const z = air ? -0.5 + air * air * (3 - 2 * air) : 0.5 - at / DUTY;
      hip.set(leg.s * leg.hip[0], leg.hip[1], leg.hip[2]).sub(body.userData.rest).applyMatrix4(body.matrix);
      foot.set(leg.s * (leg.foot[0] + 0.10 * down), 0.13 * Math.sin(air * Math.PI) * go, leg.foot[2] + z * st.stride * go);
      if (leg.air && !air && go > 0.4) puff(foot.x, 0.04, foot.z, 0.26, leg.s * 0.25, 0.22, -speed * 0.5); // 足が つくたびに 砂がまう
      leg.air = air > 0;
      dir.subVectors(foot, hip);
      const far = Math.min(dir.length(), THIGH + SHIN - 0.01);
      dir.normalize();
      const along = (THIGH * THIGH - SHIN * SHIN + far * far) / (2 * far);
      const off = Math.sqrt(Math.max(0, THIGH * THIGH - along * along));
      side.set(leg.s * 0.7, 1, 0.25).addScaledVector(dir, -dir.dot(side)).normalize(); // ひざは 上の外へ
      knee.copy(hip).addScaledVector(dir, along).addScaledVector(side, off);
      leg.thigh.position.copy(hip);
      leg.thigh.quaternion.setFromUnitVectors(UP, side.subVectors(knee, hip).normalize());
      leg.shin.position.copy(knee);
      leg.shin.quaternion.setFromUnitVectors(UP, side.subVectors(foot, knee).normalize());
    }

    // 腕: 重いので、ゆっくり持ち上がって 行きすぎ、一気に落ちる (ばね)
    const aim = TRICKS[st.trick];
    const did = TRICKS[st.act];
    for (const a of arms) {
      pose('rest').forEach((v, i) => { lean[i] = v; });
      const uses = a.big ? aim.big : aim.small;
      const used = a.big ? did.big : did.small;
      blend('up', a.big ? 0.35 * st.roar + 0.25 * angry : 0.45 * st.roar);
      blend(uses ? aim.ready : 'rest', st.up);
      if (used) blend(did.go, hold);
      if (st.enter < 1) {
        blend('up', ready);
        blend('hit', bang);
      }
      blend('tired', down);
      blend('wave', k);
      lean[0] += 5 * go * Math.sin(beat + a.s) + 2 * Math.sin(t * 2.2 + a.s) + 1.5 * strain;
      lean[1] += 3 * Math.sin(t * 1.9 + a.s * 2) + 22 * hurt * calm + 12 * worry * Math.sin(t * 9 + a.s);
      lean[2] -= 26 * hurt * calm;
      lean[3] += (a.big ? 24 : 8) * k * Math.sin(t * 7.5) + 4 * Math.sin(t * 2.3 + a.s) + 6 * down * Math.sin(t * 3.4 + a.s);
      const fast = (used && st.down > 0.6) || bang > 0.05;
      const stiff = (fast ? 900 : a.big ? 95 : 150) * (st.enter < 1 && !fast ? 3 : 1);
      const damp = 2 * Math.sqrt(stiff) * (fast ? 0.75 : 0.62);
      const n = Math.max(1, Math.ceil(dt / 0.009));
      for (let i = 0; i < n; i++) {
        for (let j = 0; j < 4; j++) {
          const slow = j > 1 ? 0.7 : 1; // 手首から先は、もう少し おくれる
          a.speed[j] += ((lean[j] - a.now[j]) * stiff * slow - a.speed[j] * damp * Math.sqrt(slow)) * (dt / n);
          a.now[j] += a.speed[j] * (dt / n);
        }
      }
      setArm(a, a.now);
      const snap = Math.max(0, Math.sin(t * (st.roar > 0.5 || angry > 0.5 ? 9 : 3) + a.s)) * (0.35 + 0.35 * Math.max(st.roar, angry));
      const wide = uses ? st.up : 0;
      const shut = used ? hold : 0;
      a.hinge.rotation.z = mix(mix(0.12 + snap, a.big || st.trick !== 'low' ? 0.85 : 0.42, Math.max(wide, ready)), 0.04, Math.max(shut, d * 0.7, bang)) + 0.2 * k * Math.max(0, Math.sin(t * 7.5));
    }
    const carry = st.trick === 'low' && st.down < 0.7 ? smooth(st.up * 1.6) * calm : 0;
    spikes.visible = carry > 0.02;
    spikes.scale.setScalar(Math.max(0.001, 0.30 * carry));
    if (!st.landed && st.down < 0.88) { // ハサミが 地面を打った
      st.landed = true;
      if (did.go === 'hit') {
        for (const a of arms) if (a.big ? did.big : did.small) {
          a.claw.updateWorldMatrix(true, false);
          root.worldToLocal(a.claw.localToWorld(tip.set(0, 0.95, 0)));
          thud(tip.x, tip.z, a.big ? 0.85 : 0.55, a.big ? 8 : 5);
          crumbs(tip.x, 0.08, tip.z, a.big ? 5 : 3, 0.9, 0.5);
        }
        st.jolt = Math.max(st.jolt, 0.5);
      } else if (st.act === 'mover') thud(0, 1.1, 0.7, 6);
    }

    // けむりと石
    for (const q of puffs) {
      q.t += dt / q.life;
      q.p.visible = q.t < 1;
      if (q.t >= 1) continue;
      q.at.addScaledVector(q.v, dt);
      q.v.multiplyScalar(Math.exp(-2.6 * dt));
      q.at.z -= speed * dt;
      q.p.position.copy(q.at);
      q.p.scale.setScalar(q.size * (0.45 + 0.75 * Math.sqrt(q.t)));
      q.p.material.opacity = 0.85 * (1 - q.t) ** 1.2 * clamp(q.t * 12);
    }
    let any = false;
    stones.forEach((q, i) => {
      q.t += dt;
      const size = q.t < 1.5 ? q.size * (1 - smooth((q.t - 1.1) / 0.4)) : 0;
      if (size > 0) {
        any = true;
        q.v.y -= 4.6 * dt;
        q.at.addScaledVector(q.v, dt);
        if (q.at.y < 0.035) {
          q.at.y = 0.035;
          q.v.set(q.v.x * 0.55, Math.abs(q.v.y) * 0.38, q.v.z * 0.55);
          q.at.z -= speed * dt;
          q.spin *= 0.8;
        }
        q.turn += q.spin * dt;
      } else q.spin = 5 + (i % 7);
      m4.compose(q.at, q0.setFromEuler(e.set(q.turn, q.turn * 0.7, i)), side.setScalar(Math.max(0.0001, size)));
      rubble.setMatrixAt(i, m4);
    });
    rubble.visible = any;
    if (any) rubble.instanceMatrix.needsUpdate = true;

    // 目。ふだんは、片方が こっちを見て、片方は よそ見
    const face = k > 0.5 ? 'kind' : d > 0.5 ? 'daze' : hurt > 0.15 || st.enter < 0.72 ? 'shock' : Math.max(st.up, ready) > 0.2 || hold > 0.3 ? 'glare' : worry > 0.5 ? 'fret' : angry > 0.6 ? 'rage' : 'proud';
    const g = GAZE[face];
    const turnY = bones.Head.rotation.y;
    const swayX = (st.lagV - turnY) * 60; // 頭のふりに おくれる
    st.lagV = near(st.lagV, turnY, 4, dt);
    const [n, stiff] = [Math.max(1, Math.ceil(dt / 0.009)), face === 'shock' ? 620 : 120];
    for (const y of eyes) {
      const { s } = y;
      const slow = t * (s < 0 ? 0.9 : 1.15) + s;
      const free = face === 'proud' || face === 'fret' ? 1 : 0.25;
      const to = [
        g.stalk[0] + free * 5 * Math.sin(slow * 1.3) - s * swayX - s * dragZ * 90,
        g.stalk[1] + free * 5 * Math.sin(slow * 1.7 + 1) + 5 * go * Math.sin(beat * 2 - 1) + dragX * 120 + (face === 'daze' ? -s * 13 : 0),
        g.stalk[2] + free * 9 * Math.sin(slow) + (face === 'daze' ? 9 * Math.sin(t * 3.4 + s) : 0) + (face === 'kind' ? 13 * s * Math.sin(t * 5) : 0),
        g.stalk[3] + free * 8 * Math.sin(slow * 1.1 + 2) + (face === 'rage' ? 2.5 * Math.sin(t * 43 + s) : 0),
        g.sink,
      ];
      for (let i = 0; i < n; i++) {
        for (let j = 0; j < 5; j++) {
          const hard = j > 1 ? stiff : stiff * 1.6;
          y.speed[j] += ((to[j] - y.now[j]) * hard - y.speed[j] * Math.sqrt(hard) * 0.62) * (dt / n);
          y.now[j] += y.speed[j] * (dt / n);
        }
      }
      const { root: base, bones: chain } = y.stalk;
      base.rotation.set(y.now[1] * D, 0, -s * y.now[0] * D);
      base.position.set(0, -Math.max(-0.05, y.now[4]), 0).applyQuaternion(base.quaternion); // 柄の向きに ひっこむ
      q2.copy(base.quaternion);
      chain.forEach((b, j) => { // 先へ行くほど、おくれて しなる
        y.trail[j] = j ? near(y.trail[j], y.trail[j - 1], 26, dt) : y.now[2];
        b.rotation.set(j ? (y.now[3] / (JOINTS - 1)) * D : 0, 0, j ? (-s * y.trail[j] * D) / (JOINTS - 1) : 0);
        q2.multiply(b.quaternion);
      });
      // どこを見るか。ふだん右は こっち、左は きょろきょろ。ためで両方そろう
      const wander = s < 0 ? [-0.66 + 0.30 * Math.sin(t * 0.8), 0.10 * Math.sin(t * 1.3)] : [0.16 * (Math.sin(t * 0.5) > 0.8 ? 3 : 0), 0.06];
      const aim = face === 'proud' ? wander : face === 'fret' ? [0.45 * Math.sign(Math.sin(t * 5 + s)), -0.1] : face === 'daze' ? [0.55 * Math.sin(t * 6 * s), 0.45 * Math.cos(t * 6 * s)] : [-0.10 * s * (face === 'glare' ? 1 : 0), face === 'glare' ? 0.10 : 0];
      const quick = face === 'daze' ? 30 : 13;
      aim.forEach((v, i) => { y.look[i] = near(y.look[i], v, quick, dt); });
      y.ball.rotation.set(y.look[1], y.look[0] * 0.8, 0);
      const back = face === 'fret' && s > 0 ? 1.0 * peek : 0; // 片目だけ お城を ふりかえる
      q3.setFromEuler(e.set(0.06 + 0.10 * (face === 'glare' ? 1 : 0), s * 0.10 + y.look[0] * 0.35 + back, -s * 0.05 * y.now[0] * D * 8 + (face === 'daze' ? 0.25 * Math.sin(t * 3.4 + s) : 0)));
      y.head.quaternion.copy(q2.invert().multiply(q3));
      const wink = face === 'proud' && Math.sin(t * 0.9 + s * 1.4) > 0.985 ? 1 : 0; // まばたきも べつべつ
      g.lid.forEach((v, i) => { y.lid[i] = near(y.lid[i], wink ? [0.86, 0.32][i] : v, wink ? 30 : 16, dt); });
      y.up.rotation.x = mix(-1.15, 0.72, y.lid[0]);
      y.low.rotation.x = mix(0.85, -0.55, y.lid[1]);
      g.pupil.forEach((v, i) => { y.pupil[i] = near(y.pupil[i], v, face === 'shock' ? 40 : 14, dt); });
      y.u.uPupil.value.fromArray(y.pupil);
      y.u.uRage.value = near(y.u.uRage.value, face === 'rage' ? 1 : 0, 6, dt);
      bones[s < 0 ? 'AntL' : 'AntR'].rotation.set(0.10 * Math.sin(t * 3 + s) + 0.12 * go * Math.sin(beat * 2 - 1) + 2.4 * dragX - 0.5 * hurt, 0, s * (-0.42 + 0.08 * Math.sin(t * 2.4 + s * 0.7) - 0.45 * down - 0.18 * worry) + 1.6 * dragZ);
      // 口のハサミ。左右に ひらいて、かちかち鳴らす
      const chew = Math.max(0, Math.sin(t * (angry > 0.5 || st.roar > 0.5 ? 15 : 3.2))) * (0.12 + 0.30 * Math.max(angry, st.roar));
      bones[s < 0 ? 'MandL' : 'MandR'].rotation.set(0, 0, s * (0.10 + chew + 0.75 * Math.max(hurt, 0.8 * hold, ready, bang * 0.8) + 0.45 * down + 0.4 * worry * Math.abs(Math.sin(t * 12)) + 0.35 * k * Math.abs(Math.sin(t * 5))));
    }
    // カニの あわ。おこったときと、目を回したときに ぶくぶく出る
    const bubbly = Math.max(st.roar, angry * 0.8, down, 0.9 * st.up * calm);
    for (const { p, i, side: s } of foam) {
      const q = (t * (0.55 + 0.05 * i) + i * 0.29) % 1;
      const size = bubbly * (0.07 + 0.030 * (i % 3)) * Math.sin(Math.min(1, q * 1.6) * Math.PI / 2) * (q > 0.93 ? 1.3 : 1);
      p.visible = size > 0.004;
      p.position.set(s * (0.235 + 0.05 * (i % 3) + 0.05 * Math.sin(t * 3 + i)), 0.10 - 0.02 * (i % 2) + 0.30 * q * q, 0.585 + 0.06 * q);
      p.scale.setScalar(Math.max(0.001, size));
    }
  }
  act.dispose = () => {
    flags.forEach((l) => l.dispose());
    [...puffs, ...foam].forEach(({ p }) => p.material.dispose());
    rubble.dispose();
    ballGeo.dispose();
    for (const { stalk, m } of eyes) {
      stalk.dispose();
      toyKit().drop(m);
    }
  };
  return act;
}

/** 砂から つき出た ハサミ。ぱくぱくする */
function nipper({ geoOf, material }) {
  const solid = (name, kind) => {
    const m = new Mesh(geoOf(name), material(kind, name));
    m.castShadow = m.receiveShadow = true;
    return m;
  };
  const claw = new Group().add(solid('Palm', 'Skin'), solid('PalmT', 'Glass'), solid('Cuff', 'Gold'));
  const jaw = new Group().add(solid('Jaw', 'Skin'), solid('JawT', 'Glass'));
  const hinge = new Group();
  hinge.position.set(-0.15, 0.44, 0);
  jaw.position.set(0.15, -0.44, 0);
  claw.add(hinge.add(jaw));
  claw.scale.setScalar(1.45);
  claw.position.y = -0.34;
  const root = new Group().add(claw);
  const phase = Math.random() * 6;
  return {
    root,
    update(dt, clock) {
      hinge.rotation.z = 0.05 + 0.55 * Math.max(0, Math.sin(clock * 7 + phase)) ** 2;
      claw.rotation.z = 0.07 * Math.sin(clock * 3.5 + phase);
    },
  };
}

export default {
  url: new URL('../models/boss_home.glb', import.meta.url).href,
  surface: {
    Skin: ['shell', { size: 1.7, depth: 0.55 }], Cape_Skin: ['silk', { size: 0.9, depth: 0.35 }], Crown_Skin: ['silk', { size: 0.6, depth: 0.3 }], Tail_Skin: ['cotton', { size: 0.8, depth: 0.5 }], Satin: ['silk', { size: 0.6, depth: 0.3 }],
    Shiny: ['stone', { size: 1.3, depth: 0.75 }], Head_Shiny: '', Tail_Shiny: '', Cape_Shiny: '', Gold: ['metal', { size: 0.7, depth: 0.6 }], // 歯・口・ゴムは つるつる
  },
  sway: 0.8,
  bones,
  drops: {
    low: { bone: 'Spikes', size: 1, from: [-2.8, 3.4] },
    critter: { make: nipper, rise: 1.6 }, // rise: 砂の中から出てくる高さ
    wall: { bone: 'Pillar', size: 1, rise: 4 },
    mover: { bone: 'Roller', size: 1, from: [0, 2.4], roll: 0.67 }, // roll: ころがる玉の半径
  },
  rig,
};
