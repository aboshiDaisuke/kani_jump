// おそうじロボ (町)。ゴミを吸いながら追ってきて、ゴミぶくろ・モップ・ゴミ玉を出す。高い所の けいとだまを、おなかの口に 3 つ詰まらせると勝ち。
import * as THREE from 'three';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const bones = {
  Body: null, Head: 'Body', Lens: 'Head', Focus: 'Lens', Tube: 'Lens', WinkL: 'Head', WinkR: 'Head',
  Fan: 'Head', Plug: 'Head', Siren: 'Head', Bag: 'Head', Needle: 'Head', Hatch: 'Head',
  FootL: null, SpinL: 'FootL', FootR: null, SpinR: 'FootR',
};
const D = Math.PI / 180;
const HEAD = [0, 0.40, 0]; // Head の付け根
const MOUTH = [0, 0.86 - HEAD[1], 0.50];
const PIPES = [[-0.505, 1.51, -0.345], [0.505, 1.51, -0.345]]; // えんとつの口 (Head から)
const clamp = (v) => Math.min(1, Math.max(0, v));
const smooth = (x, a, b) => { const k = clamp((x - a) / (b - a)); return k * k * (3 - 2 * k); };
const rand = (i) => { const v = Math.sin(i * 91.7 + 4.1) * 43758.5; return v - Math.floor(v); };
/** 投げたあとの動き。left: 1 → 0 と へる残り。すばやく出て、ゆっくりもどる */
const snap = (left) => { const x = 1 - left; return left <= 0 ? 0 : x < 0.18 ? Math.sin((x / 0.18) * Math.PI / 2) : (1 - smooth(x, 0.18, 1)); };
/** ばね。目あてに遅れて追いつき、行きすぎて もどる */
const spring = (stiff, damping) => ({ x: 0, v: 0, step(goal, dt) { this.v += ((goal - this.x) * stiff - this.v * damping) * dt; this.x += this.v * dt; return this.x; }, kick(v) { this.v += v; } });

/** 同じ形の小さな物を、まとめて 1 回で描く。put(番号, 場所, 大きさ, 回転, 色) */
function createBits(geo, material, n) {
  const mesh = new THREE.InstancedMesh(geo, material, n);
  const at = new THREE.Object3D();
  mesh.frustumCulled = false;
  at.scale.setScalar(0);
  at.updateMatrix();
  for (let i = 0; i < n; i++) mesh.setMatrixAt(i, at.matrix);
  return {
    mesh,
    put(i, [x, y, z], [w, h, d], turn = 0, tilt = 0) {
      at.position.set(x, y, z);
      at.rotation.set(turn, turn * 0.7, tilt);
      at.scale.set(w, h, d);
      at.updateMatrix();
      mesh.setMatrixAt(i, at.matrix);
      mesh.instanceMatrix.needsUpdate = true;
    },
    dispose() { mesh.dispose(); },
  };
}

// ---- 顔: カメラのレンズ ----

const GLASS = 0.196; // ガラスの半径
/** ふくらんだガラスの面。おくの しぼりの羽根・赤い光・うず・「∩」は、見る向きに合わせて ずらして描く */
function createEye() {
  const u = {
    uTime: { value: 0 }, uOpen: { value: 0.5 }, uCore: { value: 0.2 }, uPower: { value: 1 }, uGlare: { value: 0 },
    uSwirl: { value: 0 }, uKind: { value: 0 }, uNoise: { value: 0 }, uCrack: { value: 0 },
  };
  const geo = new THREE.SphereGeometry(0.30, 48, 12, 0, Math.PI * 2, 0, Math.asin(GLASS / 0.30)).rotateX(Math.PI / 2).translate(0, 0, -0.30 * Math.cos(Math.asin(GLASS / 0.30)));
  const material = new THREE.MeshBasicMaterial();
  material.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vAt, vLook;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vAt = position / ${GLASS.toFixed(3)};
        vLook = position - ( inverse( modelViewMatrix ) * vec4( 0.0, 0.0, 0.0, 1.0 ) ).xyz;`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', /* glsl */ `#include <common>
        varying vec3 vAt, vLook;
        uniform float uTime, uOpen, uCore, uPower, uGlare, uSwirl, uKind, uNoise, uCrack;
        float hash1( float n ) { return fract( sin( n * 91.7 + 4.1 ) * 43758.5 ); }
        float seg( vec2 p, vec2 a, vec2 b ) { vec2 d = b - a; return length( p - a - d * clamp( dot( p - a, d ) / dot( d, d ), 0.0, 1.0 ) ); }`)
      .replace('#include <map_fragment>', /* glsl */ `
        vec3 look = normalize( vLook );
        vec2 slide = look.xy / max( 0.35, -look.z );
        vec2 at = vAt.xy + slide * ( vAt.z + 0.10 );  // 羽根の面
        vec2 deep = vAt.xy + slide * ( vAt.z + 0.75 ); // おくの光の面
        float jump = step( 0.62, hash1( floor( deep.y * 9.0 ) + floor( uTime * 22.0 ) ) ) * uNoise;
        deep.x += jump * ( hash1( floor( deep.y * 9.0 ) + 7.0 ) - 0.5 ) * 0.9;
        float r = length( deep );

        // おくの光。おこると、上が まっすぐ切れた ジト目の形になる
        float cut = smoothstep( -0.02, 0.02, mix( 1.2, 0.035, uGlare ) - deep.y );
        float core = smoothstep( uCore + 0.025, uCore - 0.025, r ) * cut;
        vec3 inside = vec3( 0.035, 0.004, 0.012 );
        inside += vec3( 1.0, 0.03, 0.015 ) * ( 0.85 * exp( -max( 0.0, r - uCore ) * 4.2 ) * mix( 1.0, 0.45 + 0.55 * cut, uGlare ) );
        inside += vec3( 0.55, 0.05, 0.04 ) * ( smoothstep( 0.022, 0.0, abs( r - 0.52 ) ) + 0.7 * smoothstep( 0.018, 0.0, abs( r - 0.74 ) ) );
        inside = mix( inside, mix( vec3( 1.0, 0.16, 0.03 ), vec3( 1.0, 0.93, 0.55 ), smoothstep( uCore, uCore * 0.35, r ) ), core );
        // 目を回す: うず
        float turn = sin( atan( deep.y, deep.x ) * 2.0 + r * 13.0 - uTime * 9.0 );
        inside = mix( inside, mix( vec3( 0.30, 0.01, 0.03 ), vec3( 1.0, 0.72, 0.08 ), smoothstep( -0.15, 0.15, turn ) ), uSwirl );
        // 負けたら、みどりの にっこり
        vec2 q = deep - vec2( 0.0, -0.20 );
        float arch = q.y > 0.0 ? abs( length( q ) - 0.44 ) : length( vec2( abs( q.x ) - 0.44, q.y ) );
        vec3 calm = vec3( 0.01, 0.16, 0.09 ) + vec3( 0.04, 0.55, 0.22 ) * exp( -arch * 5.0 );
        inside = mix( inside, mix( calm, vec3( 0.62, 1.0, 0.55 ), smoothstep( 0.135, 0.10, arch ) ), uKind );
        inside *= uPower;

        // しぼりの羽根 8 まい
        float spin = 1.1 * uOpen - 0.75 * length( at );
        vec2 w = mat2( cos( spin ), sin( spin ), -sin( spin ), cos( spin ) ) * at;
        float a = atan( w.x, w.y ) / 6.2831853 * 8.0;
        float blade = floor( a + 0.5 );
        float off = a - blade;
        float hole = length( w ) * cos( off * 0.7853982 ) - uOpen;
        vec3 leaf = mix( vec3( 0.055, 0.065, 0.095 ), vec3( 0.30, 0.34, 0.44 ), clamp( off + 0.5, 0.0, 1.0 ) );
        leaf *= 0.75 + 0.45 * smoothstep( 0.3, -0.6, -at.y );
        leaf += vec3( 0.55, 0.60, 0.70 ) * smoothstep( 0.055, 0.0, abs( off - 0.47 ) ) * 0.55;
        leaf += mix( vec3( 1.0, 0.10, 0.04 ), vec3( 0.2, 1.0, 0.4 ), uKind ) * uPower * exp( -max( 0.0, hole ) * 9.0 ) * 0.75; // 光が ふちに あたる
        vec3 c = mix( inside, leaf, smoothstep( -0.008, 0.012, hole ) );
        c = mix( c, vec3( 0.012, 0.014, 0.02 ), smoothstep( 0.90, 0.99, length( at ) ) );

        // ガラスの むらさきと みどりの てかり
        float edge = length( vAt.xy );
        vec2 s1 = vAt.xy - vec2( 0.16, -0.20 );
        float moon = smoothstep( 0.97, 0.90, edge ) * smoothstep( 0.93, 1.04, length( s1 ) );
        c += moon * mix( vec3( 0.62, 0.42, 1.0 ), vec3( 0.55, 0.95, 1.0 ), smoothstep( -0.4, 0.7, vAt.y ) ) * 0.75;
        c += smoothstep( 0.10, 0.06, length( ( vAt.xy - vec2( 0.50, -0.56 ) ) * mat2( 0.7, 0.7, -1.3, 1.3 ) ) ) * vec3( 0.25, 0.75, 0.45 ) * 0.7;
        // ひび
        vec2 g = vAt.xy;
        float line = min( min( seg( g, vec2( 0.30, 0.42 ), vec2( 0.62, 0.78 ) ), seg( g, vec2( 0.30, 0.42 ), vec2( -0.06, 0.60 ) ) ), min( seg( g, vec2( 0.30, 0.42 ), vec2( 0.52, 0.12 ) ), min( seg( g, vec2( 0.52, 0.12 ), vec2( 0.90, 0.02 ) ), seg( g, vec2( -0.06, 0.60 ), vec2( -0.22, 0.95 ) ) ) ) );
        c = mix( c, vec3( 0.88, 0.96, 1.0 ), smoothstep( 0.030, 0.012, line ) * uCrack );
        diffuseColor.rgb = c;`);
  };
  material.customProgramCacheKey = () => 'town-eye';
  const mesh = new THREE.Mesh(geo, material);
  return { mesh, u, dispose() { geo.dispose(); material.dispose(); } };
}

function rig({ bones, geoOf, material, piece }) {
  const made = []; // あとで片づける物
  const own = (m) => { made.push(m); return m; };
  const arms = [[-1, 'Nozzle'], [1, 'Mop']].map(([side, tool]) => {
    const limb = createLimb(geoOf('Hose'), material('Leather', 'Hose'), 8);
    limb.root.rotation.order = 'ZXY';
    limb.root.position.set(side * 0.62, 0.70, 0.02); // Head の付け根から
    bones.Head.add(limb.root);
    const p = piece(tool);
    p.position.y = 0.12;
    limb.bones[7].add(p);
    made.push(limb);
    return { ...limb, side, tool: p, late: spring(60, 7) };
  });

  // 光る回転灯と、回る光
  const glass = own(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.12, transparent: true, opacity: 0.78, emissive: 0xff1a10, emissiveIntensity: 0 }));
  const lamp = piece('Lamp');
  lamp.traverse((o) => { if (o.isMesh) { o.material = glass; o.castShadow = false; } });
  lamp.position.set(...HEAD).negate();
  bones.Head.add(lamp);
  const ray = own(new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
  const beam = new THREE.Mesh(geoOf('Beam'), ray);
  bones.Siren.add(beam);

  // こわれると出る、バネと ふだ
  const coils = [
    { at: [0.555, 1.12, 0.095], lean: [0, -72 * D], from: 1, end: piece('Nut'), size: 1.0 },
    { at: [-0.30, 1.36, 0.10], lean: [0.12, 24 * D], from: 2, end: piece('Sign'), size: 1.15 },
  ].map((def) => {
    const root = new THREE.Group();
    root.position.set(...def.at);
    root.rotation.set(def.lean[0], 0, def.lean[1]);
    const body = piece('Coil');
    root.add(body, def.end);
    bones.Head.add(root);
    return { ...def, root, body, out: spring(150, 6), sway: spring(70, 4) };
  });

  // レンズの目と、両わきの小さなランプ
  const eye = own(createEye());
  eye.mesh.position.z = 0.150;
  bones.Tube.add(eye.mesh);
  const bead = own(new THREE.SphereGeometry(0.043, 20, 10, 0, Math.PI * 2, 0, Math.PI / 2).rotateX(Math.PI / 2));
  const winks = ['L', 'R'].map((k) => {
    const m = own(new THREE.MeshStandardMaterial({ color: 0x401008, roughness: 0.15, emissive: 0xff3a10 }));
    bones[`Wink${k}`].add(new THREE.Mesh(bead, m));
    return m;
  });
  const [RED_LAMP, GREEN_LAMP] = [new THREE.Color(0xff3a10), new THREE.Color(0x3dff6a)];

  // 吸いこむゴミ・けむり・火花
  const scrap = own(createBits(geoOf('Scrap'), material('Shiny'), 14));
  const PAPER = [0xfff3d6, 0xffc21e, 0x6fc7e8, 0xe0262c, 0x7fbf5a].map((c) => new THREE.Color(c));
  for (let i = 0; i < 14; i++) scrap.mesh.setColorAt(i, PAPER[i % PAPER.length]);
  bones.Head.add(scrap.mesh);
  const smoke = own(new THREE.MeshStandardMaterial({ color: 0xf4f6f8, roughness: 1, transparent: true, opacity: 0.72, depthWrite: false }));
  const steam = own(createBits(geoOf('Puff'), smoke, 22));
  bones.Head.add(steam.mesh);
  const hot = own(new THREE.MeshBasicMaterial({ color: 0xffd23c }));
  const sparks = own(createBits(geoOf('Scrap'), hot, 10));
  bones.Head.add(sparks.mesh);
  const flash = Array.from({ length: 10 }, () => ({ age: 9, at: [0, 0, 0], v: [0, 0, 0] }));
  let spare = 0, nextSpark = 1;
  const burst = (n, [x, y, z], out) => {
    for (let i = 0; i < n; i++) {
      const f = flash[spare = (spare + 1) % flash.length];
      f.age = 0;
      f.at = [x, y, z];
      f.v = [out * (0.5 + Math.random()), 0.6 + Math.random() * 1.1, 0.5 + (Math.random() - 0.3) * 1.2];
    }
  };

  const st = { time: 0, roll: 0, fan: 0, spin: 0, roar: 0, up: 0, wind: 0, toss: 0, dizzy: 0, kind: 0, stuck: 0, rage: 0, needle: 0, level: 0, hurt: 0, job: 'low', hot: 0, dt: 0, yaw: 0, pitch: 0 };
  const nod = spring(90, 8), lean = spring(70, 7), squash = spring(160, 9), needle = spring(120, 7), zoom = spring(190, 13), iris = spring(260, 20);

  /** レンズ: のびちぢみ・首ふり・しぼり・おくの光で、気持ちを出す */
  function lookAround(t, { d, k, hurt, level, boot, toss, enter }) {
    const dt = st.dt, w = st.wind, calm = (1 - w) * (1 - d);
    const wake = smooth(enter, 0.42, 0.62);
    // のびちぢみ。ふだんも、ときどき「ジッ、ジッ」と ピントを さがす
    const hunt = (Math.sin(t * 1.1) > 0.55 ? 0.022 * Math.sign(Math.sin(t * 17)) : 0) + 0.030 * Math.round(1.4 * Math.sin(t * 0.7));
    const z = zoom.step(-0.05 * (1 - wake) + 0.175 * w + 0.05 * st.roar * calm + hunt * calm * (1 - k) - 0.05 * hurt + 0.05 * d * (1 - k) * Math.sin(t * 8), dt);
    bones.Tube.position.z = bones.Tube.userData.rest.z + Math.min(0.20, Math.max(-0.048, z));
    bones.Focus.rotation.z = -z * 16 - 0.6 * t * d;
    // 首ふり。さがして見まわし、ためでは まっすぐ にらむ
    const scan = Math.round(1.6 * Math.sin(t * 0.8)) / 1.6; // カクッと 止まりながら
    st.yaw = near(st.yaw, (0.15 * scan * (1 - st.roar) + 0.03 * Math.sin(t * 2.3)) * calm * (1 - k) + 0.17 * d * (1 - k) * Math.sin(t * 6), 13, dt);
    st.pitch = near(st.pitch, 0.05 * Math.sin(t * 1.3) * calm + 0.17 * d * (1 - k) * Math.cos(t * 6) - 0.15 * hurt + 0.07 * k * Math.sin(t * 5) + 0.16 * (1 - wake) + (level > 1 ? 0.05 * Math.sin(t * 9) * (1 - k) : 0), 13, dt);
    bones.Lens.rotation.set(st.pitch, st.yaw, (level > 1 ? 0.07 : 0) * (1 - k));

    // しぼり。まばたきは、パチッと閉じる
    const blink = calm > 0.8 && hurt < 0.1 && Math.sin(t * 1.9) > 0.985 ? 1 : 0;
    let open = mix(0.66, 0.54, st.rage) + 0.02 * Math.sin(t * 3);
    open = mix(open, 0.17, w);
    open = mix(open, 0.88, Math.max(toss * (1 - w), hurt, d));
    open = mix(mix(open, 0.90, k), 0.0, Math.max(blink * (1 - k), 1 - wake));
    const u = eye.u;
    u.uTime.value = t;
    u.uOpen.value = Math.max(0, iris.step(open, dt));
    u.uCore.value = mix(mix(0.24 + 0.015 * Math.sin(t * 5), 0.34, st.rage), 0.10, hurt) + 0.10 * toss;
    u.uGlare.value = st.rage * (1 - hurt) * (1 - toss) * (1 - w);
    u.uSwirl.value = d * (1 - k);
    u.uKind.value = k;
    u.uNoise.value = Math.max(hurt * (1 - d), level > 1 && Math.sin(t * 2.7) > 0.8 ? 0.6 : 0) * (1 - k);
    u.uCrack.value = level > 1 || st.stuck > 0.9 ? 1 - 0.6 * k : 0;
    u.uPower.value = boot * (1 + 0.5 * w) * (hurt > 0.3 && Math.sin(t * 70) > 0.3 ? 0.35 : 1);

    // 両わきのランプ。ふだんは かわりばんこ、ためでは 両方が はやく つく
    winks.forEach((m, i) => {
      const slow = Math.sin(t * 4 + i * Math.PI) > 0 ? 1 : 0.12, fast = Math.sin(t * 26) > 0 ? 1 : 0.1;
      m.emissive.copy(RED_LAMP).lerp(GREEN_LAMP, k);
      m.emissiveIntensity = 1.7 * boot * mix(mix(slow, fast, Math.max(w, st.rage * 0.99) > 0.5 ? 1 : 0), 0.9, k) * (level > 1 && i ? 0.2 : 1);
    });
  }

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0, level = 0, enter = 1, windup = 0, next = '' }) {
    dt = Math.min(dt, 1 / 24);
    st.time += dt;
    st.dt = dt;
    const t = st.time;
    if (windup > 0.35 && next) st.job = next; // いま用意している物
    st.roll = near(st.roll, Math.min(1, Math.abs(walk) / 4), 6, dt);
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    st.wind = near(st.wind, Math.max(windup, raise * 0.7), windup > 0 ? 14 : 22, dt);
    st.toss = slam || throwing ? 1 : Math.max(0, st.toss - dt * 1.7);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.stuck = near(st.stuck, kind ? 0 : stuck, 9, dt);
    st.rage = near(st.rage, kind || dizzy ? 0 : Math.max(level / 2, roar, windup * 0.8), 5, dt);
    if (hurt > 0.9 && st.hurt <= 0.9) { squash.kick(-3.2); nod.kick(-5); zoom.kick(-1.6); burst(7, [0.2, 0.75, 0.45], 0.7); }
    if (level > st.level) { coils.forEach((c) => { if (c.from === level) { c.out.kick(9); burst(4, c.at, Math.sign(c.at[0])); } }); }
    if ((slam || throwing)) { squash.kick(2.2); lean.kick(st.job === 'bar' ? -2.4 : 2.4); zoom.kick(-2.2); }
    st.level = level;
    st.hurt = hurt;
    const { dizzy: d, kind: k } = st;
    const boot = smooth(enter, 0.10, 0.55); // 登場: 電げんが入って、起きあがる
    const wake = smooth(enter, 0.35, 0.70);
    const buzz = Math.sin(t * 47) * (0.006 + 0.008 * st.wind + 0.004 * level) * (1 - k) * boot; // モーターの ふるえ
    const toss = snap(st.toss);
    const job = (name) => (st.job === name ? 1 : 0);
    const [low, bar, ball] = [job('low'), job('bar'), Math.max(job('mover'), job('wall'))];
    const suck = boot * (1 - d) * (1 - k) * (1 - 0.7 * st.stuck);

    st.fan += dt * (9 + 14 * st.roar + 16 * st.wind * ball) * (1 - 0.9 * d) * (1 - 0.8 * st.stuck) * boot * (ball && st.wind > 0.3 ? -1 : 1); // ゴミ玉を はく前は、ぎゃくに回る
    st.spin += dt * (6 + 8 * st.roll);
    bones.Fan.rotation.z = -st.fan;
    bones.SpinL.rotation.y = st.spin;
    bones.SpinR.rotation.y = -st.spin;
    bones.Plug.scale.setScalar(Math.max(0.001, st.stuck > 0.01 ? 0.45 + 0.75 * st.stuck : 0));
    bones.Plug.rotation.z = 0.12 * Math.sin(t * 13) * st.stuck;
    const gulp = 0.05 * Math.sin(t * 5) * suck;
    bones.Bag.scale.set(1 + gulp * 0.6 + 0.20 * st.stuck + 0.12 * st.wind * low + 0.1 * hurt, 1 - gulp * 0.4 + 0.16 * st.stuck, 1 + gulp + 0.22 * st.stuck + 0.16 * st.wind * low);

    // 回転灯
    const alarm = st.rage * (1 - k) * (1 - d);
    st.hot = near(st.hot, alarm, 8, dt);
    bones.Siren.rotation.y += dt * (3 + 9 * alarm) * (1 - k) * boot;
    const pulse = 0.5 + 0.5 * Math.sin(t * (7 + 9 * alarm));
    glass.emissiveIntensity = (0.15 + (0.35 + 1.5 * pulse) * alarm + 0.8 * (wake - smooth(enter, 0.75, 1))) * boot * (level > 1 && Math.sin(t * 31) > 0.7 ? 0.2 : 1);
    beam.visible = st.hot > 0.05;
    beam.scale.setScalar(0.6 + 0.4 * st.hot);
    ray.color.setScalar(0.6 * st.hot);

    // うで。ためでは うしろへ引き、投げで前へ ふりぬく。先ほど遅れて ついてくる
    for (const a of arms) {
      const left = a.side < 0;
      const mine = left ? low : bar; // この うでの仕事か
      const wave = Math.sin(t * 3 + a.side);
      const w = st.wind, busy = mine + ball * 0.8;
      const out = mix(mix(mix(84, 58, Math.max(st.roar, st.up)), mix(76, left ? 48 : 22, mine), w * busy), 56, k) + 6 * wave + 26 * d * Math.sin(t * 6 + a.side) + 58 * (1 - boot) - 30 * toss * mine * (left ? -0.6 : -1); // 0 = 真上、90 = 真横
      const front = 18 + 22 * st.up - 58 * w * mine - 26 * w * ball + toss * (88 * mine + 46 * ball); // + で前へ
      const lag = a.late.step(front, dt) - front; // 根もとと先の ずれ
      a.root.rotation.set(front * D, 0, -a.side * out * D);
      a.bones.forEach((b, j) => b.rotation.set(j ? (3 + clampTo(lag, 70) * 0.16) * D : 0, 0, j ? a.side * (9 + 3 * Math.sin(t * 4 - j * 0.7) + 5 * k * Math.sin(t * 9 - j * 0.3) + 7 * d * Math.sin(t * 7 - j) + 9 * (1 - boot) + 60 * (nod.v * 0.02)) * D : 0));
      a.tool.rotation.y = (left ? 0.3 : 0.9) * Math.sin(t * 2.2 + a.side) * (1 - w) + 6 * toss * (left ? 0 : mine);
    }

    lookAround(t, { d, k, hurt, level, boot, toss, enter });
    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      const foot = bones[`Foot${name}`];
      foot.position.z = foot.userData.rest.z + 0.07 * st.roll * Math.sin(t * 7 + s * 1.57);
      foot.position.y = foot.userData.rest.y + 0.012 * st.roll * Math.max(0, Math.sin(t * 19 + s)) + 0.10 * d * (1 - k) * Math.max(0, Math.sin(t * 6 + s * 1.57));
      foot.rotation.set(-0.12 * toss, 0.10 * Math.sin(t * 5 + s), 0);
    }

    // メーター。詰まるほど「赤」へ ふれて ふるえる
    needle.step(mix(-1.9 + 4.0 * Math.max(stuck, 0.35 * roar, 0.5 * windup), -1.9, k) * boot - 2.1 * (1 - boot), dt);
    bones.Needle.rotation.z = -needle.x - 0.12 * Math.sin(t * 40) * stuck;

    // 体。ためで しずみ、投げで のびる
    const press = 0.055 * st.wind + 0.05 * (1 - boot);
    squash.step(0, dt);
    nod.step(0.10 * st.roll + 0.10 * st.roar - 0.12 * st.up - 0.28 * hurt - st.wind * (0.10 * low + 0.14 * bar + 0.05 * ball) + toss * (0.24 * low + 0.30 * bar + 0.22 * ball) + 0.34 * (1 - boot), dt);
    lean.step(st.wind * (0.13 * low - 0.13 * bar) - toss * (0.10 * low - 0.10 * bar), dt);
    bones.Body.position.y = bones.Body.userData.rest.y + 0.02 * Math.sin(t * 7) * st.roll + 0.008 * Math.sin(t * 2.6) + buzz - press + 0.05 * (wake - smooth(enter, 0.7, 1));
    bones.Body.position.x = 0.06 * lean.x;
    bones.Head.rotation.set(nod.x, 0.05 * Math.sin(t * 1.8) + st.wind * (0.32 * low - 0.28 * bar) * -1 + toss * (0.30 * low - 0.26 * bar), lean.x * 0.6 + 0.04 * Math.sin(t * 7) * st.roll + 0.16 * d * (1 - k) * Math.sin(t * 3.4) + 0.08 * k * Math.sin(t * 5));
    const puff = 0.05 * hurt + 0.012 * Math.sin(t * 9) * st.roar + 0.05 * st.wind * ball - 0.03 * toss * ball + squash.x * 0.4;
    bones.Head.scale.set(1 + puff + press * 0.5, 1 - puff * 0.5 - press, 1 + puff + press * 0.5);

    // バネと、ひらいた ふた
    for (const c of coils) {
      const goal = level >= c.from || stuck > 0.99 || (k > 0.5 && c.from === 1) ? 1 : 0;
      const x = Math.max(0.001, c.out.step(goal, dt));
      const bend = c.sway.step(0.10 * Math.sin(t * 7 + c.from) - 1.6 * nod.v * 0.05 + 0.5 * d * Math.sin(t * 6), dt);
      c.root.visible = x > 0.03;
      c.body.scale.set(c.size, c.size * x, c.size);
      c.root.rotation.z = c.lean[1] + bend;
      c.end.position.y = 0.34 * c.size * x;
      c.end.rotation.z = c.from === 2 ? -c.lean[1] - bend * 0.5 : 0; // ふだは まっすぐ
    }
    bones.Hatch.rotation.z = -1.9 * clamp(coils[0].out.x) + 0.12 * coils[0].sway.x - 0.03 * Math.abs(Math.sin(t * 30)) * st.rage;

    // 吸いこまれるゴミ。うずをまいて口へ
    for (let i = 0; i < 14; i++) {
      const u = (t * (0.55 + 0.35 * st.roar) + i / 14 + rand(i) * 0.05) % 1;
      const far = 1 - u, turn = i * 2.4 + u * 7;
      const wide = (0.10 + 0.62 * far * far) * (0.7 + 0.5 * rand(i + 9));
      const size = (0.020 + 0.018 * rand(i + 30)) * smooth(u, 0, 0.2) * (1 - smooth(u, 0.9, 1)) * suck;
      scrap.put(i, [MOUTH[0] + Math.sin(turn) * wide, Math.max(MOUTH[1] + Math.cos(turn) * wide * 0.9, -0.34), MOUTH[2] + 0.95 * far ** 1.4 - 0.05], [size, size * 0.45, size * 1.3], t * 5 + i);
    }
    // えんとつの けむり。おこると いきおいよく出る
    const blow = Math.max(st.rage, hurt, 0.8 * d * (1 - k), 0.42 * (1 - k)) * boot;
    for (let i = 0; i < 22; i++) {
      const u = (t * (0.8 + 0.5 * st.rage) + i / 22) % 1;
      const p = PIPES[i % 2];
      const size = (0.045 + 0.125 * Math.sqrt(u)) * Math.sin(Math.PI * Math.min(1, u * 1.05)) ** 0.6 * blow;
      steam.put(i, [p[0] * (1 + 0.35 * u) + 0.04 * Math.sin(t * 3 + i * 2), p[1] - 0.03 + (0.34 + 0.34 * blow) * u, p[2] - 0.16 * u], [size || 0, (size || 0) * 0.9, size || 0], i);
    }
    // 火花。段が進むと、こわれた所から ときどき とぶ
    nextSpark -= dt * (level + (stuck > 0.99 ? 2 : 0)) * (1 - k);
    if (nextSpark < 0) { nextSpark = 0.5 + rand(t) * 0.7; burst(3, coils[level > 1 && rand(t * 3) > 0.5 ? 1 : 0].at, level > 1 ? 0.3 : 1); }
    flash.forEach((f, i) => {
      f.age += dt;
      const life = 1 - f.age / 0.45;
      if (life <= 0) { sparks.put(i, [0, 0, 0], [0, 0, 0]); return; }
      const y = f.v[1] * f.age - 2.6 * f.age * f.age;
      sparks.put(i, [f.at[0] + f.v[0] * f.age, f.at[1] + y, f.at[2] + f.v[2] * f.age], [0.013 * life, 0.055 * life, 0.013 * life], 0, Math.atan2(-f.v[0], f.v[1] - 5.2 * f.age));
    });
  }
  act.dispose = () => made.forEach((m) => m.dispose());
  return act;
}
const clampTo = (v, m) => Math.min(m, Math.max(-m, v));

export default {
  url: new URL('../models/boss_town.glb', import.meta.url).href,
  surface: {
    Paint: ['enamel', { size: 1.3, depth: 0.45 }], Steel: ['metal', { depth: 0.9 }], Gold: ['metal', { depth: 0.6 }],
    Leather: ['leather', { size: 0.45, depth: 0.28 }], // ゴム
    Bag_Leather: ['leather', { size: 2.6, depth: 0.4 }], Trash_Leather: ['leather', { size: 3.2, depth: 0.7 }], Ball_Leather: ['leather', { size: 2.6, depth: 0.8 }], // ビニール
  },
  sway: 0.9,
  bones,
  drops: {
    low: { bone: 'Trash', size: 1, from: [-2.6, 3.2] },
    bar: { bone: 'Curtain', size: 1, from: [2.6, 1.5] },
    mover: { bone: 'Ball', size: 1, from: [0, 2.2], roll: 0.7 }, // roll: ころがる玉の半径
  },
  rig,
};
