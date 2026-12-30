// ネコ部長 (五反田)。こちらへ走ってきながら、書類とはんこを投げる。
import { Color, DoubleSide, MeshBasicMaterial, Vector3 } from 'three';
import { near, mix } from './ease.js';

/** 骨 → 親 */
const bones = {
  Body: null, Tie: 'Body', Note: 'Body', Head: 'Body', Jaw: 'Head', Glasses: 'Head', Lens: 'Glasses', Anger: 'Head', WhiskL: 'Head', WhiskR: 'Head',
  EyeL: 'Head', EyeR: 'Head', JoyL: 'Head', JoyR: 'Head', Frown: 'Head', Smile: 'Head',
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

const COCK = { ArmL: [0.55, 0.35, 0.15], ForeL: [-1.25, 0.3, 0], HandL: [0.9, 0, 0] }; // 書類を、わきへ引いて ためる
const READ = { ArmL: [-0.45, 0.45, 0.05], ForeL: [-0.90, 0.25, 0], HandL: [1.2, 0, 0], ArmR: [0.1, -0.1, 0.12], ForeR: [0, 0, 0.1], HandR: [-0.1, 0, 0] }; // 登場: 書類を読んでいる

// めがねのレンズ。白く光って、目が見えない。光の帯が流れる。怒ると赤く、目を回すと うずまきになる
const LENS = [0.245, 1.63, 0.215]; // [横, 高さ, 半径]。Blender の側の LENS・LENS_R と同じ
const lensLook = { uFlow: { value: 0 }, uFlash: { value: 0 }, uMad: { value: 0 }, uDizzy: { value: 0 }, uTurn: { value: 0 } };
let lens = null;
const lensGlass = () => (lens ??= (() => {
  const m = new MeshBasicMaterial({ side: DoubleSide, toneMapped: false });
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, lensLook);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vLens; varying float vSide;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vSide = position.x < 0.0 ? - 1.0 : 1.0;
        vLens = ( position.xy - vec2( vSide * ${LENS[0].toFixed(3)}, ${LENS[1].toFixed(3)} ) ) / ${LENS[2].toFixed(3)};`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vLens; varying float vSide; uniform float uFlow, uFlash, uMad, uDizzy, uTurn;')
      .replace('#include <color_fragment>', /* glsl */ `
        float lensR = length( vLens ), lensA = vLens.x * 0.86 + vLens.y * 0.50; // ななめの帯の向き
        float soft = fwidth( lensA ) + 0.02;
        #define BAND( at, w ) ( 1.0 - smoothstep( ( w ) - soft, ( w ) + soft, abs( lensA - ( at ) ) ) )
        float run = fract( uFlow ) * 5.0 - 2.5;
        float shine = max( max( BAND( - 0.36, 0.17 ), BAND( - 0.02, 0.06 ) ), max( BAND( run, 0.20 ), BAND( run + 0.36, 0.06 ) ) );
        float deep = smoothstep( 1.0, - 0.9, vLens.y + 0.3 * vLens.x );
        vec3 calm = mix( vec3( 0.80, 0.93, 1.0 ), vec3( 0.36, 0.62, 0.84 ), deep );
        vec3 rage = mix( vec3( 1.0, 0.10, 0.03 ), vec3( 0.55, 0.0, 0.01 ), deep );
        vec3 lensColor = mix( mix( calm, rage, uMad ), mix( vec3( 1.0 ), vec3( 1.0, 0.24, 0.10 ), uMad ), shine );
        lensColor = mix( lensColor, mix( vec3( 1.0 ), vec3( 1.0, 0.30, 0.14 ), uMad ), uFlash * ( 1.0 - 0.35 * lensR * lensR * uMad ) );
        float coil = fract( lensR * 2.4 - vSide * atan( vLens.y, vLens.x ) / 6.28318 - uTurn );
        float edge = fwidth( lensR ) * 2.4 + 0.02;
        float swirl = smoothstep( 0.25 - edge, 0.25 + edge, abs( coil - 0.5 ) );
        lensColor = mix( lensColor, mix( vec3( 0.03, 0.05, 0.16 ), vec3( 0.95, 0.98, 1.0 ), swirl ), uDizzy );
        diffuseColor.rgb = lensColor * ( 1.0 - 0.30 * smoothstep( 0.86, 1.0, lensR ) );`);
  };
  m.customProgramCacheKey = () => 'gotanda-lens';
  return m;
})());

const ease = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
/** 遅れてついてくる物。行きすぎて、もどる */
function spring(stiff = 90, soft = 7) {
  let x = 0, v = 0;
  return (to, dt) => {
    const h = Math.min(dt, 1 / 30);
    v += ((to - x) * stiff - v * soft) * h;
    return (x += v * h);
  };
}

/** 怒ると、顔が あごから上へ 赤くなる。頂点の色をぬりかえる */
function blush(meshes) {
  const [c, red] = [new Color(), new Color(0xe8200c)];
  const all = meshes.map(({ geometry: { attributes: { position, color } } }) => {
    const base = new Float32Array(position.count * 3);
    for (let i = 0; i < position.count; i++) base.set([color.getX(i), color.getY(i), color.getZ(i)], i * 3);
    return { position, color, base };
  });
  let drawn = 0;
  const paint = (k) => {
    if (Math.abs(k - drawn) < 0.02 && !(k === 0 && drawn)) return;
    drawn = k;
    for (const { position, color, base } of all) {
      for (let i = 0; i < position.count; i++) {
        const [x, y, z] = [position.getX(i), position.getY(i), position.getZ(i)];
        const m = k * 0.72 * ease(0, 0.30, 1.08 + k * 1.35 - y) * ease(-0.45, 0.25, z) * (1 - 0.35 * ease(0.30, 0, Math.hypot(x, y - 1.36)));
        c.setRGB(base[i * 3], base[i * 3 + 1], base[i * 3 + 2]);
        const light = Math.min(1, (c.r + 0.15) * 1.1); // しまと かげは残す
        color.setXYZ(i, mix(c.r, red.r * light, m), mix(c.g, red.g * light, m), mix(c.b, red.b * light, m));
      }
      color.needsUpdate = true;
    }
  };
  return { paint, dispose: () => paint(0) };
}

function rig({ bones, piece }) {
  const st = { time: 0, phase: 0, roar: 0, run: 0, up: 0, down: 0, toss: 0, hurt: 0, dizzy: 0, kind: 0, wind: 0, shine: 0, mad: 0, stuck: 0, leaf: 0, puff: 0, drop: 0, flow: 0 };
  const lag = { tieX: spring(75, 5), tieZ: spring(75, 5), headX: spring(120, 11), headZ: spring(110, 10), slip: spring(80, 6), tail: spring(26, 4), tailX: spring(30, 4), whisk: spring(160, 7), note: spring(60, 4), pile: spring(120, 6), bump: spring(150, 9) };
  const room = bones.Body.parent;
  for (const o of bones.Lens.children) Object.assign(o, { material: lensGlass(), castShadow: false, receiveShadow: false });
  const flush = blush([bones.Head.children.find((o) => o.isMesh && o.geometry.attributes.uv)]);
  /** 骨を、from から to へ k だけ動かす */
  const lean = (to, k) => { for (const [name, r] of Object.entries(to)) { const e = bones[name].rotation; e.set(mix(e.x, r[0], k), mix(e.y, r[1], k), mix(e.z, r[2], k)); } };

  // 山から とぶ紙と、頭の湯気。使い回す
  const make = (name, n) => Array.from({ length: n }, () => { const o = piece(name); o.visible = false; o.userData.life = 0; o.traverse((m) => { m.castShadow = false; }); room.add(o); return o; });
  const [leaves, puffs] = [make('Sheet', 9), make('Puff', 8)];
  const at = new Vector3();
  const some = (r) => (Math.random() - 0.5) * 2 * r;
  const free = (list) => list.reduce((a, b) => (b.userData.life < a.userData.life ? b : a));
  /** 紙を 1 枚、書類の山から はなす */
  function leaf(vx, vy, vz) {
    const o = free(leaves);
    room.worldToLocal(bones.Papers.getWorldPosition(at));
    o.position.copy(at).add({ x: 0, y: 0.32, z: 0 });
    o.rotation.set(some(0.5), some(3), some(0.5));
    Object.assign(o.userData, { life: 1, vx, vy, vz, swing: Math.random() * 6 });
  }
  function puff(s) {
    const o = free(puffs);
    room.worldToLocal(bones.Head.localToWorld(at.set(s * 0.54, 0.86, 0.02)));
    o.position.copy(at);
    Object.assign(o.userData, { life: 1, vx: s * (0.9 + some(0.2)), vy: 0.5 + some(0.15), size: 0.050 + Math.random() * 0.035 });
  }
  function drift(dt) {
    for (const o of leaves) {
      const u = o.userData;
      if (u.life <= 0) continue;
      u.life -= dt * 0.55;
      u.swing += dt * 5.5;
      u.vy = Math.max(-0.55, u.vy - 3.2 * dt); // ひらひら落ちる
      const air = Math.exp(-1.6 * dt);
      u.vx *= air; u.vz = mix(-0.5, u.vz, air); // うしろへ流れていく
      o.position.x += (u.vx + 0.42 * Math.cos(u.swing)) * dt;
      o.position.y += (u.vy + 0.16 * Math.sin(u.swing * 2)) * dt;
      o.position.z += u.vz * dt;
      o.rotation.z = -0.65 * Math.cos(u.swing);
      o.rotation.x += dt * (0.6 + 0.8 * Math.max(0, u.vy));
      o.rotation.y += dt * 0.9;
      if (o.position.y < 0.03) u.life = 0;
      o.visible = u.life > 0;
      o.scale.setScalar(Math.min(1, u.life * 5));
    }
    for (const o of puffs) {
      const u = o.userData;
      if (u.life <= 0) continue;
      u.life -= dt * 1.5;
      u.vx *= Math.exp(-2.6 * dt);
      o.position.x += u.vx * dt;
      o.position.y += u.vy * dt;
      o.visible = u.life > 0;
      o.scale.setScalar(Math.max(0.001, u.size * Math.sin(Math.max(0, u.life) * Math.PI) ** 0.6 * (1.5 - u.life * 0.7)));
    }
  }

  /**
   * pose: walk: 前へ歩く速さ (m/秒。ボスの大きさで) / roar: 近づいて おどす 0〜1
   *        raise: はんこを振り上げる 0〜1 / slam: いま押した / throwing: いま書類を投げた
   *       hurt: いま当たった 0〜1 / dizzy: 目を回している / kind: 負けて、いい子になった
   */
  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0, level = 0, enter = 1, windup = 0, next }) {
    st.time += dt;
    const t = st.time;
    st.run = near(st.run, Math.min(1, Math.abs(walk) / 1.5), 10, dt);
    st.phase += walk * dt * 2.5; // 1 歩で 約 1.25 m
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 14, dt);
    st.wind = near(st.wind, next === 'low' ? windup : 0, 12, dt); // 書類の ため
    st.down = slam ? 1 : Math.max(0, st.down - dt * 2.6);
    st.toss = throwing ? 1 : Math.max(0, st.toss - dt * 2.6);
    const struck = hurt > st.hurt + 0.3;
    st.hurt = hurt;
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.stuck = near(st.stuck, kind ? 0 : stuck, 6, dt);
    st.mad = near(st.mad, kind || dizzy ? 0 : Math.min(1, level * 0.5), 3, dt); // 当てられるたび、頭に血がのぼる
    const { run, dizzy: d, kind: k, mad, wind } = st;
    const step = Math.sin(st.phase); // 右足が上がっているとき +
    const late = Math.sin(st.phase - 0.75); // 上半身は、足より おくれて ゆれる
    const breath = Math.sin(t * 2.2);
    const press = Math.sin(Math.min(1, st.down * 1.25) * Math.PI / 2) * (st.down > 0 ? 1 : 0);
    const toss = Math.sin(st.toss * Math.PI) ** 0.7 || 0;
    // 登場: 書類を読む → 気づいて こちらを見る → めがねを光らせて はんこを ふり上げる
    const reading = 1 - ease(0.38, 0.55, enter);
    const show = Math.sin(Math.PI * ease(0.55, 1, enter)) * (enter < 1 ? 1 : 0);

    lean(REST, 1);
    lean(COCK, wind * (1 - toss));
    lean(UP, Math.max(st.up, show));
    lean(READ, reading);
    lean(DOWN, press);
    lean(TOSS, toss);
    if (k > 0.01) {
      lean(WAVE, k);
      bones.ForeL.rotation.z += k * 0.40 * Math.sin(t * 10);
    }
    for (const [s, name] of [[-1, 'L'], [1, 'R']]) {
      const [arm, fore] = [bones[`Arm${name}`], bones[`Fore${name}`]];
      arm.rotation.z += s * (0.05 * run * late + 0.55 * d * (1 - k) * Math.sin(t * 7 + s)) - s * 0.5 * d * (1 - k);
      arm.rotation.x += 0.07 * run * s * late * (1 - k);
      fore.rotation.x += 0.06 * run * Math.sin(st.phase * 2 - 1.4) - 0.03 * breath * (1 - run); // ひじは、もっと おくれる
      const foot = bones[`Foot${name}`];
      foot.rotation.x = run * 0.55 * s * Math.cos(st.phase);
      foot.position.y = foot.userData.rest.y + run * 0.13 * Math.max(0, s * step);
      arm.rotation.z += s * 0.45 * st.roar;
    }
    const { Body, Head, Jaw, Tie, Papers, Stamp, Glasses, Anger, Note } = bones;
    Body.position.y = Body.userData.rest.y + run * 0.06 * Math.abs(step) + 0.008 * breath - 0.030 * wind - 0.035 * press + 0.05 * toss;
    Body.rotation.set(-0.10 * st.up + 0.20 * st.roar + 0.30 * Math.min(1, st.down * 1.2) - 0.3 * st.hurt - 0.13 * wind + 0.24 * toss - 0.08 * show, 0.05 * run * step + 0.38 * wind * (1 - toss) - 0.25 * toss, -0.09 * run * step + 0.12 * d * (1 - run * 0.5) * Math.sin(t * 3.4));
    Body.scale.set(1 + 0.006 * breath, 1, 1 + 0.010 * breath); // おなかで息をする
    // 頭は、体の かたむきに おくれて もどる
    const [bx, bz] = [Body.rotation.x, Body.rotation.z];
    const shake = mad > 0.6 ? 0.012 * Math.sin(t * 43) * mad : 0; // ぷるぷる ふるえる
    Head.rotation.set(0.04 * breath - 0.12 * st.up + 0.10 * st.down + 0.25 * st.hurt + (lag.headX(bx, dt) - bx) * 0.5 + 0.03 * run * Math.sin(st.phase * 2 - 0.9) + 0.30 * reading, -0.36 * reading - 0.34 * wind * (1 - toss) + 0.2 * toss + shake, -0.05 * run * step + (lag.headZ(bz, dt) - bz) * 0.6 + 0.20 * d * (1 - k) * Math.sin(t * 3.4 + 0.8) + 0.10 * k * Math.sin(t * 5));
    // 口: ふだんは への字。どなる・びっくりで あき、負けたら にっこり
    const shout = Math.min(1, Math.max(st.up * 0.8, st.hurt, d * 0.75, st.roar, toss, press, show));
    Jaw.visible = shout > 0.05 || k > 0.3;
    Jaw.scale.set(mix(0.55 + 0.45 * shout, 0.85, k), Math.max(0.01, mix(shout, 0.75, k)), 1);
    Jaw.position.y = Jaw.userData.rest.y - 0.012 * shout - 0.012 * k;
    const glad = k > 0.5;
    bones.Frown.visible = !glad;
    bones.Smile.visible = glad;
    bones.Frown.position.y = bones.Frown.userData.rest.y + 0.006 * wind + 0.004 * mad * Math.sin(t * 27); // くいしばる

    // めがね: いつもは 光って、目が見えない。当たると 鼻の先まで ずり落ちて、小さな猫目が出る。負けたら おでこへ あげる
    st.drop = Math.max(st.hurt > 0.25 ? 1 : 0, st.drop - dt * 1.6); // すこし間をおいてから、かけなおす
    const slip = lag.slip(Math.max(Math.min(1, st.drop * 2), 0.95 * reading) + 0.10 * st.stuck, dt) * (1 - k);
    Glasses.position.set(0, -0.250 * slip + 0.31 * k, 0.085 * Math.max(0, Math.min(1, slip)) - 0.15 * k).add(Glasses.userData.rest);
    Glasses.rotation.set(0.16 * slip - 0.80 * k, 0, -0.16 * slip * (1 - reading) - 0.05 * st.stuck * (1 - k) + 0.08 * d * (1 - k) * Math.sin(t * 9) + 0.010 * run * late);
    st.flow = (st.flow + dt * (0.38 + 0.5 * wind + 0.5 * mad)) % 1;
    st.shine = near(st.shine, Math.min(1, Math.max(windup * 0.9, st.up, press, show)) * (1 - d) * (1 - k), 14, dt); // ピカッと光ったら、つぎが来る
    lensLook.uFlow.value = st.flow;
    lensLook.uFlash.value = st.shine;
    lensLook.uMad.value = ease(0.2, 0.8, mad);
    lensLook.uDizzy.value = d * (1 - k) * (1 - Math.min(1, st.drop * 2)); // かけなおしてから、うずまき
    lensLook.uTurn.value = (t * 0.9) % 1;
    const wink = Math.sin(t * 2.3) > 0.97 ? 0.12 : 1;
    for (const name of ['L', 'R']) {
      const [eye, joy] = [bones[`Eye${name}`], bones[`Joy${name}`]];
      eye.visible = !glad;
      eye.scale.set(1.2, 1.2 * (st.drop > 0 ? 1.1 : wink * (1 - 0.35 * reading)), 1); // びっくりすると まるくなる
      joy.visible = glad;
      joy.position.y = joy.userData.rest.y + 0.006 * Math.sin(t * 5);
    }
    // ネクタイ・ひげ・ふせん・しっぽ
    Tie.rotation.set(Math.min(0.02, (lag.tieX(bx, dt) - bx) * 0.9 - 0.10 * run * (0.6 + 0.4 * Math.sin(st.phase * 2 - 1.2)) - 0.25 * st.hurt - 0.35 * toss), 0, (lag.tieZ(bz * 1.8, dt) - bz) * 0.8 + 0.04 * Math.sin(t * 4.5) + 0.20 * st.stuck * (1 - k)); // だんだん ゆるむ
    const twitchy = lag.whisk(0.10 * press + 0.18 * st.hurt - 0.10 * st.up + 0.05 * run * Math.sin(st.phase * 2 - 1.5), dt) + 0.025 * Math.sin(t * 17) * (0.3 + mad);
    for (const [s, name] of [[-1, 'WhiskL'], [1, 'WhiskR']]) bones[name].rotation.z = s * (twitchy + 0.10 * mad - 0.16 * d * (1 - k));
    Note.rotation.x = Math.max(0, lag.note(0.10 * run + 0.3 * st.hurt + 0.3 * press, dt) + 0.05 * run * Math.sin(t * 13)); // 背中の ふせんが ぱたぱた
    Papers.rotation.z = 0.05 * Math.sin(t * 6) + 0.6 * (lag.pile(bz, dt) - bz);
    Papers.scale.setScalar(st.toss > 0.45 || k > 0.1 ? 0.001 : 1); // 投げたら、つぎの山を持ちなおす
    Stamp.scale.setScalar(mix(1, 0.001, k)); // 負けたら、しまう
    const drag = lag.tail(-0.10 * run * step - 0.5 * Body.rotation.y, dt); // しっぽは、腰の動きが 先へ伝わる
    const rise = lag.tailX(0.12 * st.up + 0.16 * wind - 0.16 * press - 0.12 * toss + 0.10 * st.hurt, dt);
    for (let i = 1; i <= 4; i++) {
      const whip = (1 + 0.9 * mad) * (1 - 0.5 * k);
      bones[`Tail${i}`].rotation.set(rise * (0.4 + 0.2 * i), 0.16 * whip * Math.sin(t * (3 + 2.5 * (mad > 0.7)) - i * 0.7) + drag * (0.5 + 0.35 * i), (0.10 + 0.06 * run) * whip * Math.sin(t * 3.6 - i * 0.8));
    }

    // 怒り: 顔が赤くなり、おこりマークと 耳の湯気
    flush.paint(Math.round(Math.max(mad, 0.25 * st.roar * mad) * 50) / 50);
    const mark = lag.bump(mad > 0.35 && !dizzy ? 0.75 + 0.35 * mad : 0, dt);
    Anger.visible = mark > 0.03;
    Anger.scale.setScalar(Math.max(0.01, mark * (1 + 0.10 * Math.sin(t * 9))));

    if (dt > 0) { // 紙は、顔を かくさないように外がわへ とばす
      if (throwing) for (let i = 0; i < 4; i++) leaf(-0.9 + some(0.6), 1.1 + Math.random() * 0.7, 0.5 + some(0.5));
      if (struck) for (let i = 0; i < 5; i++) leaf(-0.8 + some(0.9), 1.2 + Math.random() * 0.8, some(0.7));
      st.leaf += dt * (run > 0.5 && k < 0.1 ? 0.75 + 0.6 * mad : 0);
      if (st.leaf > 1) { st.leaf = 0; if (Papers.scale.x > 0.5) leaf(-0.55 + some(0.25), 0.75, -0.6); } // 走ると、山から 1 枚ずつ とんでいく
      st.puff += dt * (mad > 0.7 ? 4.5 : 0);
      if (st.puff > 1) { st.puff = 0; puff(-1); puff(1); }
      drift(dt);
    }
  }
  act.dispose = flush.dispose;
  return act;
}

export default {
  url: new URL('../models/boss_gotanda.glb', import.meta.url).href,
  surface: { // Felt は UV を持たないので、かならず どれかを付ける
    Felt: ['twill', { size: 0.9, depth: 0.6 }], Tie_Felt: ['silk', { size: 0.55, depth: 0.7 }], Head_Felt: ['skin', { depth: 0.4 }], Jaw_Felt: ['skin', { depth: 0.1 }], HandL_Felt: ['skin', { depth: 0.4 }], HandR_Felt: ['skin', { depth: 0.4 }],
    Stamp_Felt: ['skin', { size: 1.4, depth: 0.3 }], Stamp_Shiny: ['wood', { size: 1.6, depth: 0.2 }],
    Leather: ['leather', { size: 0.8, depth: 0.12 }], Paper: ['paper', { depth: 0.4 }], Gold: ['metal', { depth: 0.5 }],
  },
  bones,
  drops: { low: { bone: 'Papers', size: 3.3, from: [-2.4, 3.4] }, wall: { bone: 'Stamp', size: 4.5, from: [2.2, 2.6] } }, // 手に持っている物と同じ形を、大きくして道に置く。from: 手もとの [横, 高さ]
  rig,
};
