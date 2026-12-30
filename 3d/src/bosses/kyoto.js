// きゅうびの キツネ (京都)。扇子をふって、分身のキツネを道に走らせる。しっぽを ふっている 本物を 4 回ふむと勝ち。
import * as THREE from 'three';
import { toyKit } from '../mikuchan.js';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';

const bones = {
  Body: null, Head: 'Body', Eyes: 'Head', BrowL: 'Head', BrowR: 'Head', Gape: 'Head', Hat: 'Head', Tas: 'Head', Bell: 'Body',
  ArmL: 'Body', HandL: 'ArmL', Fire: 'HandL', TsuyuL: 'ArmL', ArmR: 'Body', HandR: 'ArmR', Fan: 'HandR', FanT: 'Fan', TsuyuR: 'ArmR',
  LegL: null, FootL: null, LegR: null, FootR: null,
};
const D = Math.PI / 180;
const LEG = 0.395; // 足の付け根から足首まで
const STRIDE = 0.23; // 足をつく所の、前後のはば
const SIZE = 3.4; // ゲームでの大きさ
const clamp = (v) => Math.min(1, Math.max(0, v));
const ease = (v, a, b) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };

// きつね火は、かげに入っても 青く光る。下から上へ、ゆらぎが 流れていく
let fire = null;
const fireTime = { value: 0 };
const glow = () => (fire ??= (() => {
  const m = new THREE.MeshBasicMaterial({ vertexColors: true });
  m.onBeforeCompile = (s) => {
    s.uniforms.uFireTime = fireTime;
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float uFireTime; varying vec3 vFireAt;')
      .replace('#include <begin_vertex>', /* glsl */ `#include <begin_vertex>
        vFireAt = position;
        float fireUp = position.y * position.y;
        transformed.x += fireUp * ( 0.075 * sin( position.y * 11.0 - uFireTime * 9.0 + position.z * 6.0 ) + 0.035 * sin( position.y * 23.0 - uFireTime * 17.0 ) );
        transformed.z += fireUp * 0.05 * sin( position.y * 9.0 - uFireTime * 7.0 + position.x * 8.0 );
        transformed.xz *= 1.0 + 0.10 * sin( position.y * 14.0 - uFireTime * 12.0 ) * smoothstep( 0.05, 0.3, position.y );`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFireTime; varying vec3 vFireAt;')
      .replace('#include <color_fragment>', /* glsl */ `#include <color_fragment>
        float fireAng = atan( vFireAt.x, vFireAt.z );
        float fireRun = sin( vFireAt.y * 13.0 - uFireTime * 8.0 + 1.6 * sin( fireAng * 2.0 + vFireAt.y * 5.0 ) ) * 0.6 + sin( vFireAt.y * 27.0 - uFireTime * 15.0 + fireAng * 3.0 ) * 0.4;
        diffuseColor.rgb *= 1.0 + 0.16 * fireRun;
        diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.55, 0.95, 1.0 ), 0.5 * smoothstep( 0.45, 0.8, fireRun ) * ( 1.0 - smoothstep( 0.35, 0.9, vFireAt.y ) ) ); // すじになって のぼる明るい所`);
  };
  m.customProgramCacheKey = () => 'kyoto-fire';
  return m;
})());

// 糸目。顔にそった 1 枚の面に、目の線・紅・金の ひとみを かく。線が そのまま 上下に ひらいて、目になる
// uOpen: ひらき / uJoy: 本当の笑顔 / uSqueeze: ＞＜ / uLook: ひとみの よこ / uRoll: ひとみの まわり / uGlow: 光
const eyeLook = { uOpen: { value: 0 }, uJoy: { value: 0 }, uSqueeze: { value: 0 }, uLook: { value: 0 }, uRoll: { value: 0 }, uGlow: { value: 1 } };
let eyes = null;
const eyePaint = () => (eyes ??= (() => {
  const m = new THREE.MeshStandardMaterial({ roughness: 0.4, transparent: true, depthWrite: false });
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, eyeLook);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vEye; varying float vEyeSide;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vEyeSide = position.x < 0.0 ? - 1.0 : 1.0;
        vEye = vec2( abs( position.x ) - 0.235, position.y - 1.465 ); // x: 鼻から外へ`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', /* glsl */ `#include <common>
      varying vec2 vEye; varying float vEyeSide;
      uniform float uOpen, uJoy, uSqueeze, uLook, uRoll, uGlow;
      const float EYE_W = 0.165;
      /** 目の線の高さ。u: 目頭 -1 〜 目じり 1。way: 上まぶた 1、下まぶた -1 */
      float eyeLid( float u, float way ) {
        float p = max( 0.0, 1.0 - u * u );
        float sly = 0.050 * u + 0.030 * ( 1.0 - u * u ) + 0.040 * smoothstep( 0.5, 1.3, u );
        float glare = 0.046 * u + 0.022 * smoothstep( 0.6, 1.3, u );
        float line = mix( mix( sly, glare, min( 1.0, uOpen ) ), 0.095 * ( 1.0 - u * u ) - 0.040, uJoy );
        return line + uOpen * ( way > 0.0 ? 0.082 * pow( p, 0.62 ) : - 0.056 * pow( p, 0.80 ) );
      }
      float eyeFar( float u, float y, float way ) { // 線からの遠さ。+ = 上
        float slope = ( eyeLid( u + 0.03, way ) - eyeLid( u - 0.03, way ) ) / ( 0.06 * EYE_W );
        return ( y - eyeLid( u, way ) ) / sqrt( 1.0 + min( 1.2, slope * slope ) );
      }`)
      .replace('#include <color_fragment>', /* glsl */ `
        float eu = vEye.x / EYE_W, soft = fwidth( vEye.y ) * 0.8 + 0.0006;
        float dTop = eyeFar( eu, vEye.y, 1.0 ), dLow = eyeFar( eu, vEye.y, - 1.0 );
        float tail = mix( 1.28, 1.04, uJoy );
        float thick = smoothstep( - 1.10, - 0.55, eu ) * ( 1.0 - smoothstep( mix( 0.45, 0.70, uJoy ), tail, eu ) );
        float inside = step( abs( eu ), 1.0 ) * smoothstep( soft, - soft, dTop ) * smoothstep( - soft, soft, dLow ) * step( 0.02, uOpen );
        float ink = 1.0 - smoothstep( - soft, soft, abs( dTop ) - 0.0225 * thick );
        ink = max( ink, ( 1.0 - smoothstep( - soft, soft, abs( dLow ) - 0.0100 * thick ) ) * step( abs( eu ), 1.0 ) );
        ink *= step( - 1.10, eu ) * step( eu, tail );
        // 紅: 目じりに こく。まぶたと いっしょに動く
        float redTop = 0.056 * smoothstep( - 0.55, 0.55, eu ) * ( 1.0 - smoothstep( 0.80, 1.24, eu ) );
        float redLow = 0.036 * smoothstep( 0.05, 0.70, eu ) * ( 1.0 - smoothstep( 0.80, 1.18, eu ) );
        float red = max( step( 0.0, dTop ) * ( 1.0 - smoothstep( - soft, soft, dTop - redTop ) ) * smoothstep( 0.004, 0.016, redTop ), step( dLow, 0.0 ) * ( 1.0 - smoothstep( - soft, soft, - dLow - redLow ) ) * smoothstep( 0.004, 0.016, redLow ) );
        // 金の ひとみ
        vec2 at = vEye - vec2( vEyeSide * uLook, 0.012 );
        float rs = sin( uRoll ), rc = cos( uRoll );
        vec2 slit = mat2( rc, - rs, rs, rc ) * at;
        float far = length( at / vec2( 1.5, 1.0 ) ) / 0.080;
        vec3 gold = mix( vec3( 1.0, 0.80, 0.16 ), vec3( 0.95, 0.30, 0.01 ), smoothstep( 0.35, 1.15, far ) );
        float cat = 1.0 - smoothstep( - soft, soft, abs( slit.x ) - 0.0165 * max( 0.0, 1.0 - slit.y * slit.y / 0.0050 ) );
        // ＞＜
        float vee = abs( abs( vEye.y ) - 0.076 * ( eu + 0.72 ) / 1.44 ) / 1.05;
        float wince = ( 1.0 - smoothstep( - soft, soft, vee - 0.0200 ) ) * step( - 0.80, eu ) * step( eu, 0.76 );
        float hard = step( 0.5, uSqueeze );
        ink = mix( ink, wince, hard ); inside *= 1.0 - hard; red *= 1.0 - hard;
        float shine = inside * ( 1.0 - ink ) * ( 1.0 - cat );
        diffuseColor.a = max( ink, max( inside, red ) );
        if ( diffuseColor.a < 0.01 ) discard;
        diffuseColor.rgb = mix( mix( vec3( 0.68, 0.022, 0.012 ), mix( gold * 0.35, vec3( 0.012 ), cat ), inside ), vec3( 0.010, 0.008, 0.014 ), ink );`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n        totalEmissiveRadiance += gold * shine * uGlow;');
  };
  return toyKit().finish(m, 'kyoto-eyes');
})());

/** ぶら下がる物。もとの部品が動いた分だけ おくれて、ぶらぶら もどる */
function dangle(bone, stiff = 60, soft = 4.5) {
  const s = { x: 0, vx: 0, z: 0, vz: 0, px: 0, pz: 0 };
  return (dt, x, z) => { // x・z: つるした所の、世界に対する かたむき
    for (const [k, v, p, now] of [['x', 'vx', 'px', x], ['z', 'vz', 'pz', z]]) {
      s[v] += (now - s[p]) * 5;
      s[p] = now;
      s[v] += (-s[k] * stiff - s[v] * soft) * dt;
      s[k] = Math.max(-1, Math.min(1, s[k] + s[v] * dt));
    }
    bone.rotation.set(s.x - x, 0, s.z - z);
  };
}

/** まいあがる 小さな火の粉 */
function sparks(count, color) {
  const m = new THREE.InstancedMesh(new THREE.OctahedronGeometry(0.013), new THREE.MeshBasicMaterial({ color, toneMapped: false }), count);
  m.frustumCulled = false;
  const at = Array.from({ length: count }, (_, i) => ({ p: new THREE.Vector3(), v: new THREE.Vector3(), age: 9, life: 1, i }));
  const mat = new THREE.Matrix4();
  let wait = 0;
  return {
    mesh: m,
    /** from(p): 出る場所を p に入れる。rate: 1 秒に出る数 */
    update(dt, rate, from) {
      wait += dt * rate;
      for (const s of at) {
        s.age += dt;
        if (s.age > s.life && wait >= 1) {
          wait -= 1;
          from(s.p);
          s.v.set((Math.random() - 0.5) * 0.25, 0.35 + Math.random() * 0.45, (Math.random() - 0.5) * 0.25);
          s.age = 0;
          s.life = 0.6 + Math.random() * 0.7;
        }
        s.p.addScaledVector(s.v, dt);
        s.p.x += 0.25 * Math.sin(s.age * 7 + s.i) * dt;
        const k = s.age < s.life ? Math.sin((1 - s.age / s.life) * Math.PI * 0.5) : 0;
        m.setMatrixAt(s.i, mat.makeScale(k, k * 1.6, k).setPosition(s.p));
      }
      wait = Math.min(wait, 1);
      m.instanceMatrix.needsUpdate = true;
    },
    dispose() { m.geometry.dispose(); m.material.dispose(); m.dispose(); },
  };
}

function rig({ bones, geoOf, material }) {
  for (const o of bones.Eyes.children) Object.assign(o, { material: eyePaint(), castShadow: false });
  const tails = Array.from({ length: 9 }, (_, i) => {
    const limb = createLimb(geoOf('Tail'), material('Skin', 'Tail'), 8);
    const fan = (i - 4) * 19.5; // 0 = まっすぐ上、左右へ扇のように
    limb.root.rotation.order = 'ZXY';
    limb.root.position.set(Math.sin(fan * D) * 0.13, 0.05 + 0.05 * Math.cos(fan * D), -0.40 - (i % 2) * 0.05);
    limb.root.scale.setScalar(1.13 - 0.0022 * Math.abs(fan));
    bones.Body.add(limb.root);
    const spark = new THREE.Mesh(geoOf('Spark'), glow()); // 力をためると、先に火が ともる
    spark.position.y = 0.17;
    spark.visible = false;
    limb.bones[7].add(spark);
    return { ...limb, fan, i, spark, far: Math.abs(i - 4) / 4, x: 0, vx: 0, y: 0, vy: 0 };
  });
  const flame = createLimb(geoOf('Flame'), glow(), 5);
  flame.root.castShadow = flame.root.receiveShadow = false;
  bones.Fire.add(flame.root);
  const dust = sparks(16, 0x7fdcff);
  bones.Body.add(dust.mesh);
  const hang = { tas: dangle(bones.Tas, 70), fan: dangle(bones.FanT, 80), tl: dangle(bones.TsuyuL, 75), tr: dangle(bones.TsuyuR, 75) };
  const st = { time: 0, phase: 0, run: 0, roar: 0, up: 0, toss: 0, dizzy: 0, kind: 0, stuck: 0, wind: 0, last: '', twist: 0, hat: 0, hatV: 0, hurt: 0, level: 0, open: 0, wince: 0 };
  const tip = new THREE.Vector3();

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0, enter = 1, windup = 0, next = '', level = 0 }) {
    st.time += dt;
    const t = st.time;
    const h = Math.min(dt, 0.033);
    fireTime.value = t;
    st.run = near(st.run, Math.min(1, Math.abs(walk) / 3), 8, dt);
    const duty = mix(0.6, 0.38, Math.min(1, Math.abs(walk) / 8)); // 足が地面についている割合。速いほど、とんでいる時間が長い
    st.phase = (st.phase + (walk * dt * duty) / (SIZE * 2 * STRIDE) + 1) % 1; // ついている足が、地面と同じ速さで うしろへ流れる
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    if (windup > 0) st.last = next;
    st.wind = near(st.wind, windup, windup > st.wind ? 9 : 16, dt);
    const thrown = slam || throwing;
    st.toss = thrown ? 1 : Math.max(0, st.toss - dt * 1.7);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.stuck = near(st.stuck, kind ? 0 : stuck, 5, dt);
    st.level = near(st.level, kind ? 0 : level, 4, dt);
    const { run, dizzy: d, kind: k } = st;
    const pillar = st.last === 'wall'; // 火の柱か、分身か
    const tossed = Math.sin(st.toss ** 1.6 * Math.PI) * (1 - d);
    const slap = pillar ? tossed : 0; // 上げた手を ふりおろす
    const toss = pillar ? 0 : tossed; // 扇で はらう
    const wind = st.wind * (1 - d) * (1 - k);
    const pull = pillar ? 0 : wind; // 扇を うしろへ引いて ためる
    const lift = Math.max(st.up, pillar ? wind : 0); // 火を かかげて ためる
    const mad = st.level * 0.5 * (1 - d); // 段が進むほど、いらいら
    const beat = 2 * Math.PI * (st.phase - duty / 2); // 左足に乗りきったとき 0
    const side = Math.cos(beat); // +1 = 左足 (向かって左) に乗っている
    const bob = -Math.cos(beat * 2); // 乗りきったとき いちばん低い
    // 登場: うつむいて しっぽをたたんでいる → 顔を上げる → 扇をひらく → しっぽが 1 本ずつ ひらく → 火がともる
    const wake = ease(enter, 0.12, 0.40);
    const snap = ease(enter, 0.34, 0.50);
    const lit = ease(enter, 0.62, 0.85);
    const pose = Math.sin(clamp((enter - 0.34) / 0.66) * Math.PI); // 見えを切る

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

      const brow = bones[`Brow${name}`]; // まろまゆ。目が ひらくと、ぴょこんと上がる
      brow.position.y = brow.userData.rest.y + 0.022 * Math.max(st.open, hurt, 0.6 * k) + (s > 0 ? 0.012 * pose : 0) - 0.010 * mad;
      brow.rotation.z = s * (0.30 * Math.min(1, st.open) * (1 - d) - 0.25 * Math.max(hurt, k));
    }

    // うで: 走るときは足と反対にふる。扇は、うしろへ引いてから前をはらう。火の柱の前は、火を高くかかげて ふりおろす
    const breath = Math.sin(t * 2.4);
    const swing = 0.42 * run * side;
    const flail = d * (1 - k);
    const { ArmL, ArmR, HandL, HandR, Fan, Fire } = bones;
    ArmR.rotation.set(0, swing * 0.8 + 0.75 * pull - 1.35 * toss, 0.20 + 0.06 * breath + 0.45 * st.roar + 0.25 * lift + 0.50 * pull + 0.65 * toss + 0.45 * pose + flail * (0.5 + 0.4 * Math.sin(t * 7)) - 0.35 * (1 - wake));
    ArmL.rotation.set(0, swing * 0.8 - 0.35 * pull + 0.30 * toss + 0.7 * slap, -0.12 - 0.06 * breath - 0.40 * st.roar - 1.10 * lift + 0.25 * slap - 0.25 * pull - 0.20 * pose - flail * (0.5 + 0.4 * Math.sin(t * 7 + 1)) - k * (1.05 + 0.30 * Math.sin(t * 10)) + 0.30 * (1 - wake));
    HandR.rotation.set(0, 0, -ArmR.rotation.z * 0.75 + 0.10 * Math.sin(t * 3.1) - 0.35 * pull);
    HandL.rotation.set(0, 0, -ArmL.rotation.z * (1 - 0.8 * k));
    Fan.rotation.set(0.15 - 0.5 * toss + 0.25 * pull, 0, (0.10 + 0.10 * mad) * Math.sin(t * (5 + 3 * mad)) - 0.5 * toss + 0.35 * pull + 0.25 * k * Math.sin(t * 7));
    Fan.scale.x = mix(0.10, 1, snap) * (1 - 0.30 * pull + 0.06 * toss); // ためるとき、少し とじる
    const burn = (0.40 + 0.40 * lift + 0.14 * pull + 0.05 * Math.sin(t * 13) * Math.sin(t * 5.3) + 0.12 * tossed) * (1 - 0.6 * d) * (1 - 0.35 * st.stuck * (1 - wind));
    Fire.scale.setScalar(Math.max(0.001, burn * (1 - k) * lit));
    flame.root.rotation.set(-0.25 * run - ArmL.rotation.y * 0.3, 0, 0);
    flame.bones.forEach((b, j) => b.rotation.set(0, 0, j ? 0.13 * Math.sin(t * 8 - j * 1.1) + 0.05 * Math.sin(t * 19 - j * 2) - 0.10 * slap : 0));

    // 体: ためるときは ひねって しずみ、投げると 体が先に回って、うで・しっぽが おくれて ついてくる
    const { Body, Head, Bell, Hat } = bones;
    st.twist = near(st.twist, 0.34 * pull - 0.42 * toss, toss > 0.1 ? 22 : 10, dt);
    const fury = 0.012 * mad * Math.sin(t * 31) * (Math.sin(t * 1.9) > 0.2);
    Body.position.set(-0.035 * run * side + fury, Body.userData.rest.y + run * 0.042 * bob + 0.008 * breath - 0.045 * pull + 0.030 * lift - 0.05 * slap, 0);
    Body.rotation.set(0.10 * run + 0.12 * st.roar - 0.14 * lift + 0.05 * pull + 0.16 * toss + 0.26 * slap - 0.26 * hurt + 0.20 * k * Math.max(0, Math.sin(t * 2.2)) + 0.10 * (1 - wake), -0.10 * run * side + st.twist, 0.055 * run * side + 0.10 * d * (1 - k) * Math.sin(t * 3.4) + 0.05 * pull);
    Head.rotation.set(0.03 * breath - 0.08 * run + 0.05 * st.roar - 0.10 * lift + 0.10 * pull - 0.08 * slap + 0.12 * hurt + 0.34 * (1 - wake) - 0.06 * pose, 0.09 * run * side - st.twist * 0.8 + 0.10 * toss + 0.05 * Math.sin(t * 1.3), 0.05 * Math.sin(t * 1.7) - 0.05 * run * side + 0.18 * d * (1 - k) * Math.sin(t * 3.4 + 0.8) + 0.10 * k * Math.sin(t * 5) - 0.10 * pose - 0.07 * pull);
    Bell.rotation.set(-0.12 * run * (1 + bob) - 0.3 * hurt + 0.25 * slap, 0, 0.16 * Math.sin(t * 4.6) + 0.18 * run * side - 0.5 * st.twist);
    // えぼし: 当たると ぽんと とびあがる。負けが近いほど ずれていく
    if (hurt > st.hurt + 0.2) st.hatV = 1.5;
    st.hurt = hurt;
    st.hatV -= 6.5 * h;
    st.hat = Math.max(0, st.hat + st.hatV * h);
    if (st.hat === 0) st.hatV = Math.max(0, st.hatV);
    const rest = Hat.userData.rest;
    const slip = st.stuck * (1 - k);
    Hat.position.set(rest.x + 0.030 * slip, rest.y + st.hat - 0.006 * slip, rest.z);
    Hat.rotation.set(-1.2 * st.hat, 2.5 * st.hat, -0.20 * slip - 0.9 * st.hat + 0.10 * d * Math.sin(t * 3.4 - 0.6));

    const lean = Body.rotation.z + Head.rotation.z;
    const nod = Body.rotation.x + Head.rotation.x;
    hang.tas(h, nod * 0.6 + 0.10 * run * bob, lean);
    hang.tl(h, 0.10 * run * bob, Body.rotation.z + ArmL.rotation.z);
    hang.tr(h, 0.10 * run * bob, Body.rotation.z + ArmR.rotation.z);
    hang.fan(h, Fan.rotation.x, Body.rotation.z + ArmR.rotation.z + HandR.rotation.z + Fan.rotation.z);

    // 9 本のしっぽ: 体の動きに 1 本ずつ別の間で おくれて ついてくる。いかると大きくひらく。負けが近いほど、外から しおれる
    for (const l of tails) {
      const s = Math.sign(l.fan);
      const out1 = ease(enter, 0.42 + 0.30 * l.far, 0.62 + 0.36 * l.far); // まん中から外へ ひらく
      const w = Math.sin(t * (1.7 + 0.25 * mad) + l.i * 0.62); // となりへ つたわる波
      const limp = clamp(st.stuck * 1.6 - 1 + l.far) * (1 - k) * (1 - 0.7 * wind);
      const wantX = 20 * pull - 30 * toss + 42 * st.twist - 26 * Body.rotation.z - 5 * run * side;
      const wantY = 14 * lift - 26 * slap + 10 * toss - 8 * pull - 6 * run - 4 * run * bob - 18 * hurt;
      const stiff = 74 - 22 * l.far + 7 * Math.sin(l.i * 2.4);
      l.vx += ((wantX - l.x) * stiff - l.vx * 6.5) * h; l.x += l.vx * h;
      l.vy += ((wantY - l.y) * stiff - l.vy * 7.5) * h; l.y += l.vy * h;
      const lash = 7 * k * Math.sin(t * 8 + l.i * 0.5) + 10 * d * Math.sin(t * 6 + l.i) + 2.5 * mad * Math.sin(t * 9 + l.i * 1.9);
      const out = l.fan * mix(0.10, 1, out1) * (1 + 0.05 * st.roar - 0.05 * run + 0.10 * lift - 0.12 * pull) + 5 * w + s * 12 * limp + lash + l.x;
      const bend = Math.max(-26, Math.min(26, l.vx * 0.055)); // 根もとが動くと、先は おくれて しなる
      const nodY = Math.max(-20, Math.min(20, l.vy * 0.05));
      l.root.rotation.set((-20 + 4 * Math.sin(t * 1.45 + l.i * 0.9) + l.y - 14 * (1 - out1)) * D, 0, -out * D);
      l.bones.forEach((b, j) => {
        const late = j / 7;
        const wave = (3.0 + 2.2 * run + 1.6 * late) * Math.sin(t * (2.5 + 0.8 * run) - j * 0.62 + l.i * 0.62 - 0.9);
        const curl = l.fan / 78 * mix(5.5, -4, limp) * (j / 4) * out1; // 外の しっぽほど、先が上へ そりかえる
        b.rotation.set(j ? (1.6 + (1.5 + late) * Math.sin(t * 2.1 - j * 0.6 + l.i * 0.9) - nodY * late * 0.8 + 9 * lift * late) * D : 0, 0, j ? (wave + curl + bend * late * 0.8) * D : 0);
      });
      const hot = Math.max(lift * ease(lift, 0.10 + 0.5 * l.far, 0.5 + 0.5 * l.far), 0.75 * pull * (l.i % 2 ? 0 : 1), 0.8 * pose * ease(enter, 0.62 + 0.2 * l.far, 0.72 + 0.2 * l.far)) * (1 - limp) * (1 - d);
      l.spark.visible = hot > 0.03;
      l.spark.scale.setScalar(0.34 * hot * (1 + 0.12 * Math.sin(t * 15 + l.i * 2)));
      l.spark.rotation.z = out * D * 0.6;
    }
    dust.update(h, (7 + 26 * lift + 14 * pull + 20 * tossed) * lit * (1 - k), (p) => {
      if (lift > 0.3 && Math.random() < 0.6) {
        const l = tails[Math.floor(Math.random() * 9)];
        l.spark.getWorldPosition(p);
      } else Fire.getWorldPosition(p);
      bones.Body.worldToLocal(p);
      p.add(tip.set((Math.random() - 0.5) * 0.12, 0.06, (Math.random() - 0.5) * 0.10));
    });

    // 目: ふだんは にんまり閉じた糸目。技の ためのときだけ、すっと ひらいて 金色に光る。いかると ひらきっぱなし
    st.wince = Math.max(hurt > 0.25 ? 1 : 0, st.wince - dt * 2.5);
    const rage = ease(st.level, 1.3, 1.9);
    const want = Math.max(st.wind, st.up, 0.9 * tossed, 0.85 * rage, pose * ease(enter, 0.45, 0.60), d) * (1 - k);
    st.open = near(st.open, want, want > st.open ? 13 : 7, dt);
    const peek = Math.max(0, Math.sin(t * 0.8) - 0.94) * 4 * (1 - k); // ときどき、うす目で ようすを見る
    eyeLook.uOpen.value = Math.max(st.open * (1 + 0.12 * tossed - 0.18 * rage * (0.5 + 0.5 * Math.sin(t * 6))), peek);
    eyeLook.uJoy.value = k;
    eyeLook.uSqueeze.value = st.wince * (1 - k); // 先に ＞＜、そのあと 目を回す
    eyeLook.uLook.value = 0.018 * Math.sin(t * 1.3) * (1 - st.wind);
    eyeLook.uRoll.value = d > 0.02 ? d * t * 7 : 0; // 目を回すと、ひとみが 針のように まわる
    eyeLook.uGlow.value = 0.80 + 0.35 * st.wind + 0.12 * Math.sin(t * 9);
    const gape = Math.max(st.wince * (1 - k), 0.8 * d * (1 - k), k);
    bones.Gape.visible = gape > 0.05;
    bones.Gape.scale.set(0.6 + 0.4 * gape + 0.25 * k, Math.max(0.01, gape), 1);
  }
  act.dispose = () => { [...tails, flame].forEach((l) => l.dispose()); dust.dispose(); };
  return act;
}

/** 分身のキツネ。wag: しっぽを ふるか。ちがいは しっぽの動きだけ */
const fox = (wag) => ({ geoOf, material }) => {
  const root = new THREE.Group();
  const all = new THREE.Group();
  const mesh = (name) => {
    const m = new THREE.Mesh(geoOf(name), material('Skin', name));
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
  const tail = createLimb(geoOf('MiniTail'), material('Skin', 'MiniTail'), 6);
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
  const stand = new THREE.Mesh(geoOf('Lantern'), material('Skin', 'Lantern'));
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
      fireTime.value = clock;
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
  surface: {
    Head_Skin: ['coat', { size: 0.9, depth: 0.55 }], Tail_Skin: ['coat', { size: 1.3, depth: 0.8 }], HandL_Skin: ['coat', { depth: 0.6 }], HandR_Skin: ['coat', { depth: 0.6 }],
    Mini_Skin: ['coat', { depth: 0.7 }], MiniLeg_Skin: ['coat', { depth: 0.7 }], MiniTail_Skin: ['coat', { depth: 0.7 }],
    Body_Skin: ['silk', { size: 0.8, depth: 0.5 }], ArmL_Skin: ['silk', { size: 0.8, depth: 0.5 }], ArmR_Skin: ['silk', { size: 0.8, depth: 0.5 }],
    LegL_Skin: ['twill', { size: 0.8, depth: 0.7 }], LegR_Skin: ['twill', { size: 0.8, depth: 0.7 }], FootL_Skin: ['cotton', { size: 0.6, depth: 0.6 }], FootR_Skin: ['cotton', { size: 0.6, depth: 0.6 }],
    Fan_Skin: ['paper', { size: 0.8 }], Lantern_Skin: ['wood', { size: 3, depth: 0.5 }], Gold: ['metal', { size: 0.7, depth: 0.7 }],
  },
  sway: 1.1,
  bones,
  drops: {
    critter: { make: fox(true), from: [1.6, 2.4] },
    decoy: { make: fox(false), from: [1.6, 2.4] },
    wall: { make: pillar, rise: 4 },
  },
  rig,
};
