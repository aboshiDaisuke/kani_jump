// タコ船長 (海)。足を砂にもぐらせて、みくちゃんを追いかけさせる。砂から出た足の先を 8 本ふむと勝ち。
import { Color, Group, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial, SphereGeometry, Vector2 } from 'three';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';
import { toyKit } from '../mikuchan.js';

const bones = { Body: null, Head: 'Body', Eye: 'Head', LidU: 'Head', LidD: 'Head', Eye2: 'Head', Patch: 'Head', Mouth: 'Head', Hat: 'Head', Plume: 'Hat', Scarf: 'Head' };
const D = Math.PI / 180;
const ease = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
/** 足の付け根。az: 正面からの向き (度)。はじめの 2 本は道具を持つ。wear: 足に付けた物と、その骨 */
const LEGS = [
  { az: -62, hold: 'Glass', wear: ['Band', 3] }, { az: 62, hold: 'Wheel' },
  { az: -38 }, { az: 38, wear: ['Rope', 4] }, { az: -98, wear: ['Rope', 4] }, { az: 98 }, { az: -150 }, { az: 150, wear: ['Band', 4] },
];
const HURT_ORDER = [2, 3, 5, 4, 7, 6, 1, 0]; // ばんそうこうが ふえる順

/** 遅れてついてくる物。行きすぎて、もどる */
function spring(stiff = 90, soft = 7) {
  let x = 0, v = 0;
  return (to, dt) => {
    const h = Math.min(dt, 1 / 30);
    v += ((to - x) * stiff - v * soft) * h;
    return (x += v * h);
  };
}

/**
 * タコの目玉。黄色い玉に、横長の四角い ひとみ。玉ごと回して、ぎょろりと見る。
 * uSlab: ひとみの 横・たての半分の大きさ (rad)、uRoll: ひとみの かたむき、uAnger: 赤み、uSweet: うるうるの光
 */
function eyeball(r) {
  const uniforms = { uSlab: { value: new Vector2(0.6, 0.2) }, uRoll: { value: 0 }, uAnger: { value: 0 }, uSweet: { value: 0 } };
  const m = new MeshStandardMaterial({ roughness: 0.16, metalness: 0, emissive: 0xffffff, emissiveIntensity: 0.42 });
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vBall;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n  vBall = position;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vBall; uniform vec2 uSlab; uniform float uRoll, uAnger, uSweet;')
      .replace('#include <color_fragment>', /* glsl */ `
        vec3 ball = normalize( vBall );
        float far = acos( clamp( ball.z, -1.0, 1.0 ) );
        vec2 at = ball.xy / max( 1e-4, length( ball.xy ) ) * far; // 目の まん中からの角度
        float turn = atan( at.y, at.x );
        float c = cos( uRoll ), s = sin( uRoll );
        vec2 q = mat2( c, -s, s, c ) * at;
        float round_ = min( min( uSlab.x, uSlab.y ), 0.13 + 0.4 * uSweet );
        vec2 e = abs( q ) - uSlab + round_;
        float slab = length( max( e, 0.0 ) ) + min( max( e.x, e.y ), 0.0 ) - round_; // 角の丸い四角までの距離
        float ray = 0.5 + 0.5 * sin( turn * 34.0 + 3.0 * sin( turn * 7.0 ) );
        vec3 gold = mix( vec3( 1.0, 0.66, 0.03 ), vec3( 1.0, 0.30, 0.03 ), uAnger );
        vec3 iris = mix( mix( vec3( 1.0, 0.86, 0.22 ), vec3( 1.0, 0.55, 0.06 ), uAnger ), gold, smoothstep( 0.35, 1.05, far ) );
        iris = mix( iris, vec3( 0.80, 0.26, 0.01 ), ( 0.22 + 0.45 * ray ) * smoothstep( 0.20, 0.0, slab ) * step( 0.0, slab ) );
        iris *= 1.0 - 0.60 * smoothstep( 1.05, 1.45, far );
        float aa = fwidth( slab );
        iris = mix( iris, vec3( 0.012, 0.006, 0.022 ), 1.0 - smoothstep( -aa, aa, slab ) );
        float wet = 1.0 - smoothstep( 0.115, 0.135, length( ( at - vec2( -0.20, 0.20 ) ) ) );
        float wet2 = 1.0 - smoothstep( 0.05, 0.07, length( at - vec2( 0.20, -0.16 ) ) );
        iris = mix( iris, vec3( 1.0 ), max( wet, wet2 ) * uSweet );
        diffuseColor.rgb = iris;`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n  totalEmissiveRadiance *= diffuseColor.rgb;');
  };
  const mesh = new Mesh(new SphereGeometry(r, 40, 28), toyKit().finish(m, 'boss-octopus-eye'));
  mesh.receiveShadow = true;
  return { mesh, uniforms, dispose() { mesh.geometry.dispose(); toyKit().drop(m); } };
}
/** 見る向き。つぎつぎに とんで、ときどき こちらを見る [横, たて] (rad) */
const LOOKS = [[0, 0], [-0.62, 0.10], [0.05, -0.05], [0.50, 0.24], [0, 0], [-0.45, -0.26], [0.58, -0.12], [0, 0.05]];

/** とびちる 水と すみ。1 回の描画で まとめて出す */
function spray(parent, geo, material, count = 26) {
  const mesh = new InstancedMesh(geo, material, count);
  const bits = Array.from({ length: count }, () => ({ life: 0 }));
  const [m, color] = [new Matrix4(), new Color()];
  mesh.frustumCulled = false;
  for (let i = 0; i < count; i++) { mesh.setMatrixAt(i, m.makeScale(0, 0, 0)); mesh.setColorAt(i, color); }
  parent.add(mesh);
  let at = 0;
  const some = (r) => (Math.random() - 0.5) * 2 * r;
  return {
    emit(n, [x, y, z], [vx, vy, vz], wide, size, tint) {
      for (let k = 0; k < n; k++) {
        const i = at++ % count;
        Object.assign(bits[i], { life: 1, x: x + some(0.06), y, z: z + some(0.06), vx: vx + some(wide), vy: vy * (0.6 + 0.6 * Math.random()), vz: vz + some(wide), size: size * (0.5 + 0.8 * Math.random()) });
        mesh.setColorAt(i, color.set(tint));
      }
      mesh.instanceColor.needsUpdate = true;
    },
    update(dt) {
      mesh.visible = bits.some((b) => b.life > 0);
      if (!mesh.visible) return;
      bits.forEach((b, i) => {
        if (b.life > 0) {
          b.life -= dt * 1.3;
          b.vy -= 5.2 * dt;
          b.x += b.vx * dt; b.y += b.vy * dt; b.z += b.vz * dt;
          if (b.y < 0.01) b.life = 0;
        }
        const r = b.life > 0 ? b.size * Math.min(1, b.life * 3) : 0;
        mesh.setMatrixAt(i, m.makeScale(r, r * (1 + 0.25 * Math.min(2, Math.abs(b.vy ?? 0))), r).setPosition(b.x ?? 0, b.y ?? 0, b.z ?? 0));
      });
      mesh.instanceMatrix.needsUpdate = true;
    },
    dispose: () => mesh.dispose(),
  };
}
const WATER = 0xbfeaff, INK = 0x24103c;

function rig({ bones, geoOf, material, piece }) {
  const legs = LEGS.map(({ az, hold, wear }, i) => {
    const limb = createLimb(geoOf('Leg'), material('Skin', 'Leg'));
    limb.root.position.set(Math.sin(az * D) * (hold ? 0.34 : 0.30), hold ? 0.26 : 0.15, Math.cos(az * D) * (hold ? 0.30 : 0.27));
    limb.root.rotation.y = az * D;
    bones.Body.add(limb.root);
    if (hold) {
      const p = piece(hold);
      p.position.set(0, 0.05, 0.05);
      if (hold === 'Wheel') p.rotation.y = -0.6; // 正面へ向ける
      limb.bones[6].add(p);
    }
    if (wear) limb.bones[wear[1]].add(piece(wear[0]));
    const wrap = piece('Wrap');
    limb.bones[7].add(wrap);
    return { ...limb, az, hold, wrap, sore: 0, i, side: Math.sign(az) };
  });
  const st = { time: 0, crawl: 0, run: 0, roar: 0, up: 0, down: 0, dizzy: 0, kind: 0, tall: 1, wind: 0, enter: 1, stuck: 0, sweat: 0, look: [0, 0], roll: 0, slab: [0.6, 0.2], lids: [0.4, 0.4], tilt: 0 };
  const lag = { hatX: spring(70, 6), hatZ: spring(70, 6), hop: spring(110, 7), plumeX: spring(45, 4), plumeZ: spring(45, 4), scarfX: spring(60, 5), scarfZ: spring(60, 5), jelly: spring(130, 7), patch: spring(120, 6), pout: spring(170, 8) };
  const eye = eyeball(0.225), eye2 = eyeball(0.150);
  bones.Eye.add(eye.mesh);
  bones.Eye2.add(eye2.mesh);
  const drops = spray(bones.Body.parent, geoOf('Drop'), material('Shiny', 'Drop'));

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0, level = 0, enter = 1, windup = 0, next }) {
    st.time += dt;
    const t = st.time;
    st.crawl += walk * dt * 1.5;
    st.run = near(st.run, Math.min(1, Math.abs(walk) / 1.5), 8, dt);
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    if (raise > 0) st.tall = near(st.tall, next === 'critter' ? 0.62 : 1, 14, dt); // ふむ足は低く、柱の足は高くかまえる
    st.wind = near(st.wind, windup, 14, dt);
    const hit = slam || throwing;
    st.down = hit ? 1 : Math.max(0, st.down - dt * 1.8);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.stuck = near(st.stuck, stuck, 8, dt);
    const { dizzy: d, kind: k, run } = st;
    const mad = kind ? 0 : level; // 0〜2。負けそうになるほど、いらいらして動きが はやい
    const down = st.down > 0 ? Math.sin(Math.min(1, st.down * 1.3) * Math.PI / 2) : 0;

    // 登場: 砂の中から、足、頭、帽子の順に とび出す
    const sunk = 1 - ease(0.12, 0.62, enter);
    const reach = Math.sin(Math.PI * ease(0, 0.95, enter)) * (enter < 1 ? 1 : 0);
    if (dt > 0 && enter < 1) for (const [at, n] of [[0.10, 8], [0.36, 12]]) if (st.enter < at && enter >= at) drops.emit(n, [0, 0.05, 0.3], [0, 3.6, 0.5], 1.5, 0.045, WATER);
    st.enter = enter;

    for (const leg of legs) {
      const wave = Math.sin(t * (3.2 + 0.7 * mad) + leg.i * 1.9);
      const p = st.crawl + leg.i * 2.4; // はって進む 1 本ずつの かき
      const stride = leg.hold ? 0 : run * Math.sin(p); // + 前 / - うしろ
      const air = leg.hold ? 0 : run * Math.max(0, Math.cos(p)); // 前へ出すあいだだけ、砂から はなす
      const across = Math.abs(Math.sin(leg.az * D)), along = Math.cos(leg.az * D);
      let base; // 付け根の倒れぐあい (0 = 真上、90 = 横)
      let bend; // 骨 1 つずつの曲がり (度)
      if (leg.hold) {
        const swing = k * 16 * Math.sin(t * 9) + 7 * wave;
        const show = leg.hold === 'Wheel' ? 14 * Math.sin(t * 1.3) * (1 - k) : 0; // かじを ゆっくり切る
        base = mix(72, 46, Math.max(st.up, k, st.roar)) + swing + d * 25 + 16 * st.wind - 26 * down;
        bend = (j) => (j < 5 ? -11 - 3 * wave - 5 * st.wind + 7 * down : j < 7 ? 7 : 34 + 6 * wave) - d * 4 * Math.sin(t * 8 + j) + show * 0.12 * j;
      } else {
        const dig = leg.i < 4 ? down : 0; // 前の 2 本を、砂へ もぐらせる
        const lift = leg.i < 4 ? st.up * (1 - dig) * st.tall : 0;
        const tip = leg.i < 4 ? 8 : 19;
        base = mix(mix(137, 38, lift), 150, dig) + 2 * wave - 17 * air - 5 * stride * along - 26 * hurt - 34 * reach;
        leg.root.rotation.y = (leg.az + leg.side * 48 * lift - leg.side * 19 * across * stride) * D; // 上げるときは外へ開いて、顔を かくさない
        const curl = 5 * Math.sin(t * (4.4 + mad) - leg.i);
        bend = (j) => mix(mix(j < 4 ? -14 + 3 * stride * along - 3 * air : j < 6 ? -5 - 5 * air - 4.5 * stride * along : -tip - 4 * wave, -9 - (j > 6 ? 9 * Math.sin(t * 13 + leg.i) : 0), lift), 3, dig)
          + (j < 4 ? 0.8 : j - 2) * (0.9 + 1.7 * d + 0.5 * hurt) * Math.sin(t * (3.6 + mad) - j * 0.9 + leg.i * 1.7) + (j > 6 ? curl : 0) - 16 * hurt * (j > 4 ? 1 : 0); // 波が付け根から先へ、大きくなりながら走る
      }
      leg.root.rotation.x = base * D;
      leg.bones.forEach((b, j) => { b.rotation.set(j ? bend(j) * D : 0, 0, j ? (3 + 0.6 * j) * D * Math.sin(t * 2.3 - j * 0.7 + leg.i) : 0); });
      const sore = st.stuck * 8 > HURT_ORDER.indexOf(leg.i) + 0.5 ? 1 : 0;
      leg.sore = near(leg.sore, sore, 9, dt);
      leg.wrap.visible = leg.sore > 0.02;
      leg.wrap.scale.setScalar(Math.max(0.01, leg.sore * (1 + 0.5 * Math.sin(leg.sore * Math.PI))));
    }

    // ---- 目。ぎょろぎょろ よそ見をして、投げる前だけ ぴたりと こちらを にらむ ----
    const calm = (1 - d) * (1 - hurt);
    const beat = t * (0.95 + 0.35 * mad);
    const [lx, ly] = LOOKS[Math.floor(beat) % LOOKS.length];
    const stare = (1 - st.wind) * (1 - down) * calm * (1 - k);
    st.look[0] = near(st.look[0], lx * stare + 0.30 * d * Math.sin(t * 6), 22, dt);
    st.look[1] = near(st.look[1], ly * stare + 0.30 * d * Math.cos(t * 6), 22, dt);
    const shake = 0.05 * st.wind * Math.sin(t * 47) * (1 - k);
    eye.mesh.rotation.set(-st.look[1], 0.10 + st.look[0] + shake, 0);
    eye2.mesh.rotation.set(0, -0.12, 0);
    // ひとみ: ふだんは横長の四角。ためると細い すじ、投げると かっと広がり、当たると点になる
    let slab = [mix(0.60, 0.70, st.wind) + 0.06 * down, mix(0.215, 0.115, st.wind) + 0.20 * down];
    slab = slab.map((v, i) => mix(mix(mix(v, 0.085, hurt * (1 - d)), [0.66, 0.15][i], d), [0.52, 0.50][i], k));
    slab.forEach((v, i) => { st.slab[i] = near(st.slab[i], v, 26, dt); });
    eye.uniforms.uSlab.value.fromArray(st.slab);
    eye2.uniforms.uSlab.value.set(0.52, 0.50);
    st.roll = d > 0.05 ? st.roll + dt * 11 * d : near(st.roll % Math.PI, 0, 12, dt); // 目を回すと、ひとみが プロペラのように回る
    eye.uniforms.uRoll.value = st.roll;
    eye.uniforms.uAnger.value = near(eye.uniforms.uAnger.value, kind || dizzy ? 0 : mad / 2, 5, dt);
    eye.uniforms.uSweet.value = k;
    eye2.uniforms.uSweet.value = 1;
    // まぶた: 上下から はさむ。[上, 下] の開き (rad)
    const at = beat % 1, blink = calm > 0.9 && Math.floor(beat) % 3 === 0 && at < 0.14 ? Math.sin(at / 0.14 * Math.PI) : 0; // 目を動かすときに まばたき
    let lids = [mix(0.50 - 0.05 * mad, 0.20, st.wind) + 0.75 * down, mix(0.62, 0.26, st.wind) + 0.35 * down];
    const wide = Math.max(d, hurt);
    lids = lids.map((v, i) => mix(mix(Math.min(v, 1.05), [1.12, 1.0][i], wide), [0.95, 0.52][i], k) * (1 - blink) - 0.04 * blink);
    lids.forEach((v, i) => { st.lids[i] = near(st.lids[i], v, blink ? 60 : 24, dt); });
    st.tilt = near(st.tilt, (0.20 + 0.10 * mad + 0.10 * st.wind) * (1 - wide) * (1 - k), 12, dt); // 内がわが さがる
    bones.LidU.rotation.set(-st.lids[0], 0.10, st.tilt, 'ZYX');
    bones.LidD.rotation.set(st.lids[1], 0.10, st.tilt * 0.4, 'ZYX');
    // 眼帯: ゆれると ぱたぱた。負けたら めくれて、もう 1 つの目が出る
    const flip = lag.patch(2.0 * k + 0.50 * hurt * (1 - k) + 0.22 * down, dt);
    bones.Patch.rotation.x = -Math.max(0, flip);
    bones.Eye2.scale.setScalar(Math.max(0.01, ease(0.35, 0.9, k)));
    // 口: ためると すぼんで ふくらみ、投げると ぐっと のびて すみを ふく
    const pout = Math.max(-0.45, lag.pout(-0.30 * st.wind + 0.55 * down + 0.20 * hurt - 0.25 * k + 0.05 * Math.sin(t * 3.2), dt));
    const fat = 1 - 0.35 * pout + 0.12 * st.wind + 0.10 * d;
    bones.Mouth.scale.set(fat, fat, 1 + pout);
    bones.Mouth.rotation.set(-0.12 * down + 0.10 * Math.sin(t * 2.3) + 0.14 * d * Math.cos(t * 6), 0.16 * Math.sin(t * 1.4) * (1 - st.wind) + 0.20 * d * Math.sin(t * 6), 0);

    // 頭は、水の入った ふくろのように ふくらんだり しぼんだりする。止まるときに ぷるんと ゆれる
    const { Body, Head, Hat, Plume, Scarf } = bones;
    const heave = Math.sin(st.crawl * 2);
    const goal = 0.022 * Math.sin(t * 3.2) + 0.05 * st.up + 0.09 * st.wind - 0.13 * down - 0.14 * hurt + 0.20 * reach;
    const puff = Math.min(0.24, Math.max(-0.2, lag.jelly(goal, dt)));
    Head.scale.set(1 - puff * 0.6, 1 + puff, 1 - puff * 0.6);
    const bow = k * ease(0.35, 1, Math.sin(t * 2.2)); // 帽子をとって、おじぎ
    Head.rotation.set(-0.10 * st.up - 0.14 * st.wind + 0.12 * st.roar + 0.30 * down - 0.25 * hurt + 0.04 * run * heave + 0.22 * bow, 0.06 * Math.sin(t * 1.7) + 0.05 * run * Math.sin(st.crawl), 0.06 * Math.sin(t * 2.1) + 0.2 * d * (1 - k) * Math.sin(t * 3.4) + 0.1 * k * Math.sin(t * 5));
    Body.position.y = Body.userData.rest.y + 0.018 * Math.sin(t * 3.2 + 1) + 0.030 * run * heave - 0.05 * st.wind - 0.05 * down - 1.95 * sunk;
    Body.rotation.set(-0.05 * st.wind + 0.07 * down, 0, 0.04 * Math.sin(t * 1.6) + 0.035 * run * Math.sin(st.crawl));

    // 帽子・羽根・スカーフは、頭に おくれて ついてくる
    const [hx, hz] = [Head.rotation.x + Body.rotation.x, Head.rotation.z + Body.rotation.z];
    const hop = Math.max(-0.01, lag.hop(0.09 * Math.sin(hurt * Math.PI) + 0.11 * reach + 0.05 * down + 0.16 * bow, dt));
    Hat.position.y = Hat.userData.rest.y + hop;
    Hat.rotation.set((lag.hatX(hx, dt) - hx) * 0.8 - 0.35 * hop + 0.05 * st.stuck * (1 - k), 0.5 * d * (1 - k) * Math.sin(t * 5), (lag.hatZ(hz, dt) - hz) * 0.8 - 0.13 * st.stuck * (1 - k)); // 負けそうになるほど、ずり落ちる
    Plume.rotation.set((lag.plumeX(hx * 1.6 + hop * 2, dt) - hx) * 1.0 + 0.05 * Math.sin(t * 3.7), 0, (lag.plumeZ(hz * 1.6, dt) - hz) * 1.0 + 0.05 * Math.sin(t * 2.9) - 0.06 * run);
    Scarf.rotation.set(Math.max(-0.12, (lag.scarfX(hx, dt) - hx) * 1.1 - 0.10 * run * (0.6 + 0.4 * Math.sin(t * 9)) - 0.2 * hurt) , 0, (lag.scarfZ(hz * 2, dt) - hz) * 0.9 + 0.05 * Math.sin(t * 4.1));

    // 水しぶきと すみ
    if (hit && dt > 0) {
      for (const s of [-1, 1]) drops.emit(4, [s * 0.52, 0.05, 0.75], [s * 0.5, 2.6, 0.4], 0.8, 0.034, WATER);
      if (level > 0) drops.emit(3 + level * 3, [0, 0.93, 0.90], [0, 0.7, 2.6], 0.9, 0.034, INK); // おこると、口から すみを とばす
    }
    st.sweat += dt * (mad > 1 && !dizzy ? 2.4 : run > 0.5 ? 1.2 : 0.4);
    if (st.sweat > 1) { // ぬれた頭から、しずくが落ちる
      st.sweat = 0;
      const s = Math.random() < 0.5 ? -1 : 1;
      drops.emit(1, [s * 0.56, 1.45, 0.25], [s * 0.35, 0.7, 0.1], 0.15, 0.026, WATER);
    }
    drops.update(dt);
  }
  act.dispose = () => { legs.forEach((l) => l.dispose()); drops.dispose(); eye.dispose(); eye2.dispose(); };
  return act;
}

/** 砂から つき出た足。gait: ゆれの大きさ */
function pillar({ geoOf, material }) {
  const limb = createLimb(geoOf('Leg'), material('Skin', 'Leg'));
  limb.root.scale.set(5.6, 2.8, 5.6);
  const root = new Group().add(limb.root); // 大きさは view.js も動かすので、1 つ外がわを渡す
  const phase = Math.random() * 6;
  return {
    root,
    update(dt, clock) {
      limb.bones.forEach((b, j) => b.rotation.set((j < 5 ? 3 : -26) * D * (j ? 1 : 0) + 3 * D * Math.sin(clock * 3 - j * 0.7 + phase), 0, 3.5 * D * Math.sin(clock * 2.6 - j * 0.6 + phase)));
    },
  };
}

export default {
  url: new URL('../models/boss_beach.glb', import.meta.url).href,
  surface: { // 肌の凹凸を強くすると、明かりのまわりに輪のもようが出る
    Skin: ['wet', { size: 1.5, depth: 0.05 }], LidU_Skin: '', LidD_Skin: '',
    Gold: ['metal', { depth: 0.7 }], Wheel_Shiny: 'wood', Glass_Leather: ['leather', { depth: 0.5 }], Patch_Leather: ['leather', { depth: 0.6 }],
    Hat_Felt: ['twill', { size: 0.8, depth: 0.7 }], Head_Felt: 'cotton', Scarf_Felt: 'cotton', Wrap_Felt: 'cotton', Stone: 'stone', Coat: ['coat', { depth: 0.5 }], Hemp: ['twill', { size: 0.5, depth: 0.5 }],
  },
  sway: 1.5,
  bones,
  drops: { wall: { make: pillar, rise: 4 }, critter: { bone: 'Foot', size: 1.45, rise: 1.6 } }, // rise: 砂の中から出てくる高さ
  rig,
};
