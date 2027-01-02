// 世界: 地面・景色・空・光・影、障害物と拾える物の見た目。
// 使い方の約束は、ゲーム側からは loadWorld / createWorld / createObstacle / createItem だけを呼ぶこと。
import * as THREE from 'three';
import { OBSTACLES, LETTERS, WORLDS, CORE_WORLDS } from './config.js';
import { loadAssets, keepGuest, dropGuest, textures, horizonColor, skyAmbient, props } from './world/assets.js';
import { materials, uniforms, setMaterialQuality, skyMaterial } from './world/materials.js';
import { ambient as liteAmbient } from './world/lite.js';
import { Builder, Slot, LENGTH, singleGeometry, hasSign } from './world/chunks.js';
import { LOOKS, lookOf, blendLook, emptyLook, toward } from './world/looks.js';
import { Stamp, setRenderer, dropBatches } from './world/batch.js';
import { unpackPlan, geometriesOf } from './world/pack.js';
import { Ambient } from './world/ambient.js';
import { LAYOUTS } from './world/layout/index.js';

const TRANSITION = 2; // 世界が切り替わるときに、光と空が変わりきるまでの秒数
const QUALITY = {
  high: { chunks: 7, behind: 1, ends: [30, 60], shadowTo: 32, shadowMap: [1024, 2048], sceneryShadow: true, haze: 1 },
  low: { chunks: 4, behind: 1, ends: [20, 50], shadowTo: 0, shadowMap: [512, 1024], sceneryShadow: false, haze: 1.3 },
  // 影の絵を描かない。足もとの丸い陰 (view.js の blob と footing) だけにする
  lite: { chunks: 4, behind: 1, ends: [14, 34], shadowTo: 0, shadowMap: [16, 16], sceneryShadow: false, haze: 1.3, noShadow: true },
};

// --- 読みこみ ----------------------------------------------------------------

/** 世界 id → { gate, list }。30m ぶんの景色の設計図。はじめに読む世界は最初に全部組み立てて、後は使い回す */
const plans = {};
/** 飾りの散らばり方の種。世界の順が変わっても、景色が変わらないように、番号を決めておく */
const SEEDS = { gotanda: 0, town: 100, festival: 200, snow: 300, beach: 400, kyoto: 500, paris: 600, newyork: 700, cyber: 800 };
const seedOf = (id) => SEEDS[id];
const isGuest = (id) => WORLDS.find((w) => w.id === id)?.guest === true;
const GUESTS_KEPT = 2; // 追加の世界を、いちどに いくつまで持つか

/** 追加の世界の景色を、別の処理係に組み立ててもらう */
function buildGuest(id) {
  const worker = new Worker(new URL('./world/guest.worker.js', import.meta.url), { type: 'module' });
  return new Promise((ok, no) => {
    worker.onmessage = ({ data }) => (data.error ? no(new Error(data.error)) : ok(data));
    worker.onerror = (e) => no(new Error(e.message));
    worker.postMessage({ id, seed: seedOf(id), bounce: LOOKS[id].bounce.toArray() });
  }).finally(() => worker.terminate());
}

/** 線路のある景色が見えているあいだ、電車を走らせる。どの線路にいつ来るかは layout の rails */
function createTrains(scene) {
  const cars = new Map(); // 線路 → 電車。追加の世界の形はあとから届くので、はじめて見えたときに作る
  const carOf = (rail) => {
    if (cars.has(rail)) return cars.get(rail);
    const mesh = new THREE.Mesh(singleGeometry(rail.train), materials().solid);
    mesh.matrixAutoUpdate = false;
    mesh.visible = false;
    mesh.receiveShadow = true;
    scene.add(mesh);
    cars.set(rail, mesh);
    return mesh;
  };
  const REACH = 92; // 線路の真ん中から何 m まで走るか。その先は建物と かすみの向こう
  /** 端から端まで走る。wait があれば、まんなかの駅でゆっくり止まってから出ていく */
  const along = ({ speed, wait = 0 }, t) => {
    if (!wait) return -REACH + speed * t;
    const slow = 3.2; // 止まるまで・動きだすまでの秒数
    const from = t - (REACH / speed + slow / 2);
    const ease = (s) => (s >= slow ? speed * (s - slow / 2) : (speed * s * s) / (2 * slow));
    return from < 0 ? -ease(-from) : ease(Math.max(0, from - wait));
  };
  // ---- ふみきり。時計ではなく、線路まで あと何 m かで動かす ----
  const CROSS = { ring: 66, shut: 54, nose: 37, pace: 2.2, rush: 5 }; // 鳴りはじめ・下りきる所・電車の先頭が道に着く所 (m)、みくちゃんの何倍の速さか、みくちゃんが止まっても進む速さ (m/秒)
  const CAR = 11.05; // 1 両の長さ
  const { smoothstep } = THREE.MathUtils;
  const crossings = new Map(); // 線路 → { root, train, arms, blinks, was, left, go }
  const crossingOf = (rail) => {
    if (crossings.has(rail)) return crossings.get(rail);
    const part = (geometry) => {
      const mesh = new THREE.Mesh(geometry, materials().solid);
      mesh.frustumCulled = false;
      mesh.receiveShadow = true;
      return mesh;
    };
    const names = [rail.train, ...rail.cars];
    const train = part(singleGeometry(names.map((name, i) => [name, -(i + 0.5) * CAR, i > 0 && i === names.length - 1 ? Math.PI : 0]))); // 先頭の鼻先が x = 0。さいごの車は うしろ向き
    train.scale.setScalar(rail.scale);
    const arms = [-1, 1].map((s) => {
      const arm = part(singleGeometry(s < 0 ? 't_arm_l' : 't_arm_r'));
      arm.position.set(s * 4.78, 1.11, 0);
      return arm;
    });
    const blinks = ['t_blink_a', 't_blink_b'].map((name) => part(singleGeometry(name)));
    blinks.forEach((m) => { m.position.y = 0.06; });
    const root = new THREE.Group();
    root.add(train, ...arms, ...blinks);
    scene.add(root);
    const c = { root, train, arms, blinks, long: names.length * CAR * rail.scale, was: Infinity, left: Infinity, go: false };
    crossings.set(rail, c);
    return c;
  };
  /**
   * ahead: 線路まで あと何 m か。鳴りはじめの所を通ったときに 1 回だけ、走らせるか決める。
   * とちゅうから見えたとき・面を始め直したとき・線路の上に障害物があるときは、遮断機を上げたまま電車も来ない。
   */
  const cross = (rail, ahead, dt, clock, free) => {
    const c = crossingOf(rail);
    const steady = c.was - ahead > -0.5 && c.was - ahead < 6;
    if (!steady) c.go = false;
    if (steady && c.was > CROSS.ring && ahead <= CROSS.ring) {
      c.go = free(ahead);
      c.left = ahead;
    }
    c.was = ahead;
    c.left = Math.min(ahead, c.left - CROSS.rush * dt); // ころんで止まっても、電車は走りぬける
    const nose = CROSS.pace * (CROSS.nose - c.left) - 40 * smoothstep(c.left, CROSS.nose + 14, CROSS.ring);
    const tail = nose - c.long;
    const shut = c.go ? smoothstep(CROSS.ring - c.left, 1, CROSS.ring - CROSS.shut) * (1 - smoothstep(tail, 5, 16)) : 0;
    c.root.position.z = -ahead;
    c.train.visible = c.go && tail < REACH;
    c.train.position.set(nose, rail.y, 0);
    c.arms.forEach((arm, i) => { arm.rotation.z = (i ? -1 : 1) * 1.42 * (1 - shut); });
    const ringing = c.go && tail < 12;
    const beat = Math.floor(clock * 2.4) % 2;
    c.blinks.forEach((m, i) => { m.visible = ringing && i === beat; });
    c.root.visible = true;
  };
  return {
    update(slots, dist, clock, free, cull, dt) {
      for (const mesh of cars.values()) mesh.visible = false;
      const seen = new Set();
      for (const { index, plan, root } of slots) {
        if (!plan?.rails || !root.visible) continue;
        for (const rail of plan.rails) {
          if (rail.crossing) {
            const ahead = index * LENGTH + rail.crossing - dist;
            if (seen.has(rail) || ahead < -20) continue; // 通りすぎた踏切より、つぎの踏切
            seen.add(rail);
            cross(rail, ahead, dt, clock, free);
            continue;
          }
          const mesh = carOf(rail);
          if (mesh.visible) continue;
          mesh.frustumCulled = cull;
          const x = along(rail, (clock + rail.at) % rail.every) ;
          mesh.visible = Math.abs(x) < REACH;
          mesh.matrix.makeTranslation(x * rail.dir, rail.y, dist - index * LENGTH - rail.p);
          mesh.matrixWorldNeedsUpdate = true;
        }
      }
      for (const [rail, c] of crossings) {
        if (seen.has(rail)) continue;
        c.root.visible = false;
        c.was = Infinity;
      }
    },
    dispose(rails = [...cars.keys(), ...crossings.keys()]) {
      for (const rail of rails) {
        crossings.get(rail)?.root.children.forEach((m) => m.geometry.dispose());
        crossings.get(rail)?.root.removeFromParent();
        crossings.delete(rail);
        const mesh = cars.get(rail);
        if (!mesh) continue;
        mesh.removeFromParent();
        mesh.geometry.dispose();
        cars.delete(rail);
      }
    },
  };
}

export async function loadWorld(onProgress = () => {}) {
  await loadAssets((r) => onProgress(r * 0.85));
  const jobs = CORE_WORLDS.flatMap(({ id }) => Array.from({ length: LAYOUTS[id].variants + 1 }, (_, i) => [id, i]));
  let done = 0;
  for (const [id, i] of jobs) {
    plans[id] ??= { gate: null, list: [] };
    const gate = i === LAYOUTS[id].variants;
    if (gate ? !plans[id].gate : !plans[id].list[i]) {
      const b = new Builder(id, seedOf(id) + i + 1);
      b.skirt = gate;
      LAYOUTS[id].build(b, i, gate);
      if (gate) plans[id].gate = b.build();
      else plans[id].list[i] = { ...b.build(), rails: LAYOUTS[id].rails?.[i] };
      await new Promise((r) => setTimeout(r)); // 読みこみ画面を止めない
    }
    done += 1;
    onProgress(0.85 + (0.15 * done) / jobs.length);
  }
}

// --- 世界 --------------------------------------------------------------------

export function createWorld({ scene, renderer, camera, quality = 'high' }) {
  setRenderer(renderer);
  const mats = materials();
  const tex = textures();
  let q = QUALITY[quality];

  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;

  // 光
  const sun = new THREE.DirectionalLight(0xffffff, 1);
  sun.castShadow = true;
  sun.shadow.camera.up.set(0, 0, -1); // 影の絵の縦軸を道の向きにそろえる (下の snap のため)
  Object.assign(sun.shadow.camera, { left: -17, right: 17, top: 31, bottom: -31, near: 1, far: 130 });
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.035;
  sun.shadow.radius = 2.2;
  const hemi = new THREE.HemisphereLight(0xffffff, 0xffffff, 1);
  const lamp = new THREE.PointLight(0xffffff, 0, 16, 1.6);
  lamp.position.set(0, 5.2, 3.4);
  scene.add(sun, sun.target, hemi, lamp);
  scene.background = null;
  scene.fog = new THREE.FogExp2(0xffffff, 0.005);

  // 空と海
  const sky = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 4), mats.sky);
  sky.frustumCulled = false;
  sky.renderOrder = 1000; // ほかの物で隠れない所だけを塗る
  const sea = new THREE.Mesh(seaGrid(), mats.water);
  sea.frustumCulled = false;
  sea.renderOrder = 2;
  scene.add(sky, sea);

  let ambient = new Ambient(scene, quality !== 'high');
  const trains = createTrains(scene);

  // 写り込みと環境光: 世界ごとに空から作っておき、切り替え中は 2 枚を混ぜる
  const env = environments(renderer, tex);
  const horizon = Object.fromEntries(CORE_WORLDS.map(({ id }) => [id, horizonColor(id)]));
  const softLight = Object.fromEntries(CORE_WORLDS.map(({ id }) => [id, skyAmbient(id, LOOKS[id].bounce)])); // lite の段で使う、空からの光
  const look = emptyLook();
  const from = emptyLook();
  const fog = new THREE.Color();
  const fogFrom = new THREE.Color();

  let slots = [];
  const makeSlots = () => {
    slots.forEach((s) => s.dispose());
    slots = Array.from({ length: q.chunks + q.behind }, () => new Slot(scene));
  };

  let segments = [{ from: -Infinity, id: WORLDS[0].id }];
  let current = WORLDS[0].id; // 光がいま向かっている世界
  let previous = current;
  let dusk = false; // 光がいま、夕暮れに向かっているか
  let t = 1; // 光の切り替わり具合 0..1
  let pending = null; // 境目まで来たら切り替える { id, at }
  let dist = 0;
  let lastShown = -Infinity;
  let stageSun = null; // ムービーのカットが決めた太陽の向き
  let skip = 0; // 景色の並び順を、いくつ先から始めるか

  const planAt = (index) => {
    let seg = segments[0];
    for (const s of segments) if (index >= s.from) seg = s;
    const { gate, list } = plans[seg.id];
    if (index === seg.from) return gate;
    const { order } = LAYOUTS[seg.id];
    const n = (order ?? list).length;
    const at = (((index + skip) % n) + n) % n;
    return list[order ? order[at] : at];
  };

  const startLook = (id, late) => {
    if (id === current && late === dusk && t >= 1) return;
    blendLook(from, look, look, 0);
    fogFrom.copy(fog);
    previous = uniforms.uSkyMix.value > 0.5 || t >= 1 ? current : previous;
    current = id;
    dusk = late;
    t = 0;
  };

  const applyLook = () => {
    const k = t * t * (3 - 2 * t);
    const goal = lookOf(current, dusk);
    blendLook(look, from, goal, k);
    if (stageSun) look.sun.copy(stageSun);
    fog.copy(horizon[current]).multiply(goal.hazeTint).multiplyScalar(goal.skyGain);
    if (k < 1) fog.lerpColors(fogFrom, fog, k);
    sun.color.copy(look.sunColor);
    sun.intensity = look.sunPower;
    sun.shadow.intensity = look.shadow;
    hemi.color.copy(look.sky);
    hemi.groundColor.copy(look.floor);
    hemi.intensity = look.fill;
    lamp.color.copy(look.lamp);
    lamp.intensity = look.lampPower;
    renderer.toneMappingExposure = look.exposure;
    scene.environmentIntensity = look.env;
    scene.environment = env.blend(previous, current, k);
    for (const [to, part] of [[liteAmbient.uAmbUp, 'up'], [liteAmbient.uAmbSide, 'side'], [liteAmbient.uAmbDown, 'down']]) {
      to.value.lerpColors(softLight[previous][part], softLight[current][part], k).multiplyScalar(look.env);
    }
    scene.fog.color.copy(fog);
    scene.fog.density = look.haze * q.haze * 0.8;
    uniforms.uFog.value.copy(fog);
    uniforms.uFogSun.value.copy(fog).multiplyScalar(look.hazeSun);
    uniforms.uFogDensity.value = look.haze * q.haze;
    uniforms.uGlow.value = look.glow;
    uniforms.uLocal.value = look.local;
    uniforms.uWind.value = look.wind;
    uniforms.uSkyGain.value = look.skyGain;
    uniforms.uSkyLow.value.copy(look.skyLow);
    uniforms.uSkyTop.value.copy(look.skyTop);
    uniforms.uMoon.value = look.moon;
    uniforms.uShade.value.copy(look.shade);
    uniforms.uSunDir.value.copy(look.sun);
    uniforms.uSunColor.value.copy(look.sunColor).multiplyScalar(look.sunPower);
    uniforms.uSkyA.value = tex.sky[previous];
    uniforms.uSkyB.value = tex.sky[current];
    uniforms.uSkyMix.value = k;
    for (const { id } of WORLDS) ambient.weight(id, (id === current ? k : 0) + (id === previous ? 1 - k : 0));
  };

  /** 影の絵の 1 画素ぶんずつ景色と一緒に動かす。流れる物の影のふちがちらつかない */
  const placeSun = () => {
    const d = look.sun;
    const texel = 62 / sun.shadow.mapSize.height;
    const step = texel / Math.sqrt(Math.max(0.05, 1 - d.z * d.z));
    const slide = dist - Math.floor(dist / step) * step;
    sun.target.position.set(0, 0, -17 + slide);
    sun.position.copy(d).multiplyScalar(62).add(sun.target.position);
  };

  const applyQuality = () => {
    setMaterialQuality(quality);
    sun.castShadow = !q.noShadow;
    lamp.visible = !q.noShadow;
    sun.shadow.mapSize.set(...q.shadowMap);
    sun.shadow.map?.dispose();
    sun.shadow.map = null;
    makeSlots();
  };

  const size = new THREE.Vector2();
  applyQuality();
  blendLook(look, LOOKS[current], LOOKS[current], 0);

  /** 追加の世界。id → { job, ready, used } */
  const guests = new Map();
  let disposed = false;
  let visits = 0;
  /** 走っている途中で画面が止まらないように、用意を何コマかに分ける */
  const breath = () => new Promise((ok) => { setTimeout(ok, 34); });
  async function prepare(id) {
    const { packed, sky, colors, parts } = await buildGuest(id);
    await breath();
    if (disposed) { sky.close(); return; }
    const list = unpackPlan(packed);
    const color = (key) => new THREE.Color().fromArray(colors[key]);
    keepGuest(id, sky, parts);
    renderer.initTexture(tex.sky[id]);
    horizon[id] = color('horizon');
    softLight[id] = { up: color('up'), side: color('side'), down: color('down') };
    await breath();
    if (disposed) return;
    env.add(id);
    plans[id] = { gate: list.at(-1), list: list.slice(0, -1).map((plan, i) => ({ ...plan, rails: LAYOUTS[id].rails?.[i] })) };
  }
  function releaseGuest(id) {
    guests.delete(id);
    trains.dispose(Object.values(LAYOUTS[id].rails ?? {}).flat());
    slots.forEach((s) => { if (s.plan?.world === id) s.index = null; });
    if (plans[id]) geometriesOf(plans[id]).forEach((g) => g.dispose());
    delete plans[id];
    env.drop(id);
    dropGuest(id);
  }
  /** 遠ざかった世界を手放す。いま見えている物と、これから行く所は残す */
  function tidy() {
    const busy = new Set([current, previous, pending?.id, ...segments.map((s) => s.id)]);
    // 同時に何か所か選んだとき、読みこみ中の街を数えると、先に届いた選択先まで消えてしまう
    const ready = [...guests].filter(([, g]) => g.ready);
    const old = ready.filter(([id, g]) => !busy.has(id) && g.used !== visits).sort((a, b) => a[1].used - b[1].used);
    for (const [id] of old.slice(0, Math.max(0, ready.length - GUESTS_KEPT))) releaseGuest(id);
  }

  const world = {
    /** 光がいま向かっている世界 */
    get shown() { return current; },
    /** その世界を、いますぐ出せるか */
    ready: (id) => !isGuest(id) || guests.get(id)?.ready === true,
    /** その世界を用意する。もう用意できていれば、すぐ終わる */
    need(id) {
      if (!isGuest(id)) return Promise.resolve();
      if (!guests.has(id)) {
        const guest = { ready: false, used: 0, job: null };
        guests.set(id, guest);
        guest.job = prepare(id).then(() => {
          if (disposed) return;
          guest.ready = true;
          tidy();
        }, (err) => {
          if (!disposed) releaseGuest(id);
          throw err;
        });
      }
      guests.get(id).used = visits += 1;
      return guests.get(id).job;
    },
    /** いまの光と空気の値 (looks.js の表と同じ形) */
    get look() { return look; },
    get dusk() { return dusk; },
    /** ムービーのカットだけ、太陽の向きを変える。[方角, 高さ]。null でもとに戻す */
    /** みくちゃんが走る勢い (向き × 速さ)。横を通った旗やちょうちんが あおられる */
    setWake(speed) { uniforms.uWake.value = speed / 20; },
    setSun(angles) { stageSun = angles && toward(...angles); },

    /**
     * 世界を切り替える。instant なら今すぐ全部。
     * そうでなければ光と空が 2 秒で変わり、新しい景色は遠くから (境目の門と一緒に) やってくる。
     * at (道のり m) を渡すと、門をそこに置き、光は門の手前で変わり始める。
     * dusk: 夕暮れの光にする (2 周目)。
     * sight: { variant, at }。道のり at m の所に、その景色が来るように並べる (instant のときだけ)。
     */
    setWorld(id, { instant = false, at, dusk: late = false, sight = null } = {}) {
      if (!LOOKS[id]) throw new Error(`知らない世界: ${id}`);
      if (!world.ready(id)) throw new Error(`まだ用意していない世界: ${id}`);
      if (instant) {
        segments = [{ from: -Infinity, id }];
        skip = sight ? LAYOUTS[id].order.indexOf(sight.variant) - Math.floor(sight.at / LENGTH) : 0;
        slots.forEach((s) => { s.index = null; });
        lastShown = -Infinity;
        pending = null;
        previous = current = id;
        dusk = late;
        t = 1;
        blendLook(from, lookOf(id, late), lookOf(id, late), 0);
        return;
      }
      if (segments.at(-1).id === id) return;
      const border = at === undefined ? lastShown + 1 : Math.round(at / LENGTH);
      segments = [...segments.filter((s) => s.from < border).slice(-3), { from: border, id }];
      slots.forEach((s) => { if (s.index !== null && s.index >= border) s.index = null; });
      if (at === undefined) startLook(id, late);
      else pending = { id, at, late };
    },

    /** ステージのゴール。いまの世界の門を、道のり at m に立てる */
    goal(at) {
      const border = Math.round(at / LENGTH);
      segments = [...segments.filter((s) => s.from < border).slice(-3), { from: border, id: segments.at(-1).id }];
      slots.forEach((s) => { if (s.index === border) s.index = null; });
    },

    setQuality(name) {
      if (quality === name) return;
      quality = name;
      q = QUALITY[name];
      applyQuality();
      ambient.dispose();
      ambient = new Ambient(scene, name !== 'high');
    },

    /** free(m): m 先の道の上を、電車が横切ってよいか */
    update(dt, d, clock, free = () => false) {
      dist = d;
      if (pending && dist > pending.at - 16) {
        startLook(pending.id, pending.late);
        pending = null;
      }
      if (t < 1) t = Math.min(1, t + dt / TRANSITION);
      uniforms.uTime.value = clock % 3600;
      uniforms.uDist.value = dist;
      applyLook();
      placeSun();
      sky.position.copy(camera.position);

      const first = Math.floor((dist - q.behind * LENGTH) / LENGTH);
      const back = Math.max(12, camera.position.z + 1);
      let seaFrom = Infinity, seaTo = -Infinity;
      for (let index = first; index < first + slots.length; index++) {
        const slot = slots[((index % slots.length) + slots.length) % slots.length];
        if (slot.index !== index) slot.show(index, planAt(index));
        slot.place(dist, q, back);
        if (slot.plan.world === 'beach') {
          seaFrom = Math.min(seaFrom, index * LENGTH);
          seaTo = Math.max(seaTo, (index + 1) * LENGTH);
        }
      }
      lastShown = first + slots.length - 1;
      trains.update(slots, dist, clock, free, quality !== 'high', dt);
      sea.visible = seaTo > seaFrom;
      mats.water.uniforms.uFrom.value = seaFrom <= first * LENGTH ? -1e6 : seaFrom;
      mats.water.uniforms.uTo.value = seaTo >= (lastShown + 1) * LENGTH ? 1e6 : seaTo;

      renderer.getDrawingBufferSize(size);
      ambient.scale(size.y / (2 * Math.tan((camera.fov * Math.PI) / 360)));
    },

    /** 全部の世界の地面・景色・空気の粒を、いちどに置く (view.js が、シェーダーをまとめて用意するため) */
    showAll() {
      CORE_WORLDS.forEach(({ id }, i) => slots[i % slots.length].show(i, plans[id].gate));
      for (const { id } of WORLDS) ambient.weight(id, 1);
    },

    /**
     * 初めて見える瞬間に引っかからないよう、全部の材質・絵・形を先に GPU へ送っておく。
     * 描く先が画面でないと別のシェーダーになり、遊んでいる途中で作り直しになるので、(読みこみ画面のうしろの) 画面へ描く
     */
    /** 追加の世界の地面の塗り方を、GPU に用意してもらう。景色を読む前でもできる */
    warmGuests() {
      const patches = new THREE.Group();
      for (const { id } of WORLDS.filter((w) => w.guest)) {
        const patch = new THREE.Mesh(plans[WORLDS[0].id].list[0].ground, materials().ground[id]);
        patch.receiveShadow = true;
        patches.add(patch);
      }
      return renderer.compileAsync(patches, new THREE.PerspectiveCamera(), scene);
    },
    async warmUp(onStep) {
      const eye = new THREE.PerspectiveCamera(60, 1, 0.1, 400);
      eye.position.set(0, 5, 8);
      eye.updateMatrixWorld();
      slots.forEach((s) => s.root.traverse((o) => { o.frustumCulled = false; }));
      const drawPlans = (id) => {
        for (const plan of [plans[id].gate, ...plans[id].list]) {
          slots[0].show(0, plan);
          slots[0].place(0, { ends: [1e3, 1e3], shadowTo: 1e3, sceneryShadow: true }, 1e3);
          renderer.render(scene, eye);
        }
      };
      for (const [i, { id }] of CORE_WORLDS.entries()) {
        ambient.weight(id, 1);
        if (quality === 'high') drawPlans(id);
        else {
          // 読みこみ中は転送だけが目的。画面の小さな一角に描き、待ち時間に入る前に戻す
          const viewport = renderer.getViewport(new THREE.Vector4());
          const scissor = renderer.getScissor(new THREE.Vector4());
          const enabled = renderer.getScissorTest();
          try {
            renderer.setViewport(0, 0, 8, 8);
            renderer.setScissor(0, 0, 8, 8);
            renderer.setScissorTest(true);
            drawPlans(id);
          } finally {
            renderer.setScissorTest(enabled);
            renderer.setScissor(scissor);
            renderer.setViewport(viewport);
          }
        }
        env.blend(WORLDS[0].id, id, 0.5); // 世界の変わり目で空の光を混ぜるシェーダーも、ここで作る
        onStep((i + 1) / CORE_WORLDS.length);
        await new Promise((r) => setTimeout(r)); // 読みこみ画面を止めない
      }
      slots.forEach((s) => {
        s.root.traverse((o) => { o.frustumCulled = true; });
        s.index = null;
      });
    },

    dispose() {
      disposed = true;
      for (const id of guests.keys()) releaseGuest(id);
      slots.forEach((s) => s.dispose());
      trains.dispose();
      ambient.dispose();
      dropBatches(scene);
      for (const o of [sun, sun.target, hemi, lamp, sky, sea]) o.removeFromParent();
      sun.shadow.dispose();
      sky.geometry.dispose();
      sea.geometry.dispose();
      env.dispose();
      scene.environment = null;
      scene.fog = null;
    },
  };
  return world;
}

/** 岸の近くは細かく、沖は粗い海面の格子 (カメラと一緒に動かず、z = 0 に固定) */
function seaGrid() {
  const xs = [];
  for (let x = 4.6; x < 24; x += 0.55) xs.push(x);
  for (let x = xs.at(-1), d = 0.8; x < 900; d *= 1.3) xs.push((x += d));
  const zs = [];
  for (let z = 34; z > -70; z -= 1.0) zs.push(z);
  for (let z = zs.at(-1), d = 1.3; z > -900; d *= 1.22) zs.push((z -= d));
  const pos = new Float32Array(xs.length * zs.length * 3);
  zs.forEach((z, j) => xs.forEach((x, i) => pos.set([x, 0, z], (j * xs.length + i) * 3)));
  const idx = [];
  for (let j = 0; j < zs.length - 1; j++) {
    for (let i = 0; i < xs.length - 1; i++) {
      const a = j * xs.length + i, b = a + xs.length;
      idx.push(a, a + 1, b + 1, a, b + 1, b);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setIndex(idx);
  return g;
}

function environments(renderer, tex) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const scene = new THREE.Scene();
  const mat = skyMaterial(true);
  const ball = new THREE.Mesh(new THREE.IcosahedronGeometry(10, 5), mat);
  scene.add(ball);
  const targets = {};
  const add = (id) => {
    mat.uniforms.uSkyA.value = mat.uniforms.uSkyB.value = tex.sky[id];
    mat.uniforms.uGround.value.copy(LOOKS[id].bounce);
    const before = renderer.getRenderTarget();
    targets[id] = pmrem.fromScene(scene, 0.02, 0.1, 100);
    renderer.setRenderTarget(before);
  };
  for (const { id } of CORE_WORLDS) add(id);

  const { width, height } = targets.beach;
  const mixed = new THREE.WebGLRenderTarget(width, height, {
    type: THREE.HalfFloatType, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter, generateMipmaps: false, depthBuffer: false,
    colorSpace: THREE.LinearSRGBColorSpace,
  });
  mixed.texture.mapping = THREE.CubeUVReflectionMapping;
  mixed.texture.name = 'PMREM.cubeUv';
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    uniforms: { a: { value: null }, b: { value: null }, k: { value: 0 } }, depthTest: false, depthWrite: false, toneMapped: false,
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: 'varying vec2 vUv; uniform sampler2D a; uniform sampler2D b; uniform float k; void main() { gl_FragColor = mix(texture2D(a, vUv), texture2D(b, vUv), k); }',
  }));
  quad.frustumCulled = false;
  const flat = new THREE.Camera();
  return {
    add,
    drop(id) {
      targets[id]?.dispose();
      delete targets[id];
    },
    blend(from, to, k) {
      if (k >= 1 || from === to) return targets[to].texture;
      quad.material.uniforms.a.value = targets[from].texture;
      quad.material.uniforms.b.value = targets[to].texture;
      quad.material.uniforms.k.value = k;
      const before = renderer.getRenderTarget();
      renderer.setRenderTarget(mixed);
      renderer.render(quad, flat);
      renderer.setRenderTarget(before);
      return mixed.texture;
    },
    dispose() {
      Object.values(targets).forEach((x) => x.dispose());
      mixed.dispose();
      pmrem.dispose();
      ball.geometry.dispose();
      mat.dispose();
      quad.geometry.dispose();
      quad.material.dispose();
    },
  };
}

// --- 障害物と拾える物 ---------------------------------------------------------

const sources = new Map();
/** 小物 1 種類の、まとめ描きの元。形は 1 回だけ作る */
function source(name) {
  let s = sources.get(name);
  if (!s) {
    const geometry = singleGeometry(name);
    s = { key: name, geometry, material: materials().many[hasSign(geometry) ? 'sign' : 'solid'], depth: materials().solidDepth, cast: true, receive: !name.startsWith('item_') };
    sources.set(name, s);
  }
  return s;
}

/** 足もとの陰。影の絵が届かない遠くでも、地面についているのが分かる */
function footing(w, d, cell = 'block', alpha = 1) {
  const key = `footing-${cell}`;
  let s = sources.get(key);
  if (!s) {
    const b = new Builder(null, 1);
    b.decal(cell, 0, 0, 1, 1, { alpha });
    s = { key, geometry: b.buildDecals(), material: materials().many.decal, order: 1 };
    sources.set(key, s);
  }
  const stamp = new Stamp(s);
  stamp.scale.set(w * 1.5, 1, d * 1.5);
  return stamp;
}

function glows(name) {
  const key = `${name}:glow`;
  if (!sources.has(key)) {
    const b = new Builder(null, 1);
    for (const [x, y, z, r, g, bl, size] of props.get(name).glows) b.glows.push({ x, y, z, r, g, b: bl, size });
    const geometry = b.buildGlows();
    sources.set(key, geometry && { key, geometry, material: materials().many.glow, order: 4 });
  }
  const s = sources.get(key);
  return s ? new Stamp(s) : null;
}

let born = 0;

// 鳥のむれ。[x, y, z, 大きさ] を、1.6〜4.2m の「跳ぶすき間がない」高さいっぱいに並べる
const FLOCK = [
  [-0.56, 2.16, 0.18, 1], [0.54, 2.28, -0.12, 0.96],
  [0.02, 2.82, 0.30, 1.04],
  [-0.62, 3.34, -0.22, 0.94], [0.62, 3.46, 0.10, 1],
  [-0.02, 3.86, -0.16, 0.92],
];
const FLAP = { gotanda: [8, 0.7], kyoto: [21, 0.34], paris: [11, 0.75], newyork: [8, 0.72], cyber: [9, 0.6], beach: [7, 0.62], town: [12, 0.78], festival: [9, 0.80], snow: [15, 0.85] }; // 羽ばたきの速さと深さ

function createFlock(worldId) {
  const name = `${worldId}_flock`;
  if (!props.has(`${name}_body`)) throw new Error(`障害物がない: ${name}`);
  const root = new THREE.Group();
  const [speed, depth] = FLAP[worldId];
  const phase = (born++ * 1.7) % 6.28;
  const birds = FLOCK.map(([x, y, z, size], i) => {
    const bird = new THREE.Group();
    bird.position.set(x, y, z);
    bird.scale.setScalar(size);
    const shoulders = new THREE.Group();
    shoulders.position.set(0, 0.07, -0.03);
    shoulders.rotation.x = -0.95; // 羽の面をこちらへ向けて、遠くからでも鳥の形に見せる
    const left = new Stamp(source(`${name}_wingL`));
    const right = new Stamp(source(`${name}_wingR`));
    left.position.x = -0.10;
    right.position.x = 0.10;
    shoulders.add(left, right);
    bird.add(new Stamp(source(`${name}_body`)), shoulders);
    const light = glows(`${name}_body`);
    if (light) bird.add(light);
    root.add(bird);
    return { bird, left, right, x, y, at: phase + i * 2.4 };
  });
  const shade = footing(2.0, 1.4, 'shadow', 0.5);
  root.add(shade);
  return {
    root,
    update(dt, clock) {
      for (const b of birds) {
        const s = clock * speed + b.at;
        // 打ち下ろしは速く、引き上げはゆっくり
        const beat = Math.sin(s + 0.45 * Math.sin(s));
        const lift = 0.12 + beat * depth;
        b.left.rotation.z = -lift;
        b.right.rotation.z = lift;
        b.bird.position.y = b.y - beat * 0.045 + Math.sin(clock * 1.3 + b.at) * 0.05;
        b.bird.position.x = b.x + Math.sin(clock * 0.9 + b.at * 1.7) * 0.06;
        b.bird.rotation.z = Math.sin(clock * 1.1 + b.at) * 0.10;
      }
    },
  };
}

/** 迫ってくる物が、ころがらずに走ってくる世界 */
const DRIVES = new Set(['town', 'gotanda', 'kyoto', 'paris', 'newyork', 'cyber']);

export function createObstacle(kind, worldId, { lite = false } = {}) {
  if (kind === 'flock') return createFlock(worldId);
  const fine = `${worldId}_${kind}`;
  const name = lite && props.has(`${fine}_lite`) ? `${fine}_lite` : fine; // 遊んでいるとき・「かるい」画質は、間引いた形
  const box = OBSTACLES[kind];
  if (!box || !props.has(name)) throw new Error(`障害物がない: ${name}`);
  const root = new THREE.Group();
  const body = new THREE.Group();
  body.add(new Stamp(source(name)));
  const light = glows(name);
  if (light) body.add(light);
  root.add(body, footing(box.halfX * 2, box.halfZ * 2));
  const phase = (born++ * 1.7) % 6.28;
  const rolls = kind === 'mover' && !DRIVES.has(worldId);
  const radius = 0.7;
  if (rolls) body.position.y = radius;
  return {
    root,
    update(dt, clock) {
      const s = clock * 5 + phase;
      if (rolls) body.rotation.x = (body.rotation.x + (box.approach / radius) * dt) % (Math.PI * 2);
      else if (kind === 'mover') body.position.y = Math.abs(Math.sin(clock * 17 + phase)) * 0.018;
      else if (kind === 'critter') MOVES[worldId](body, s);
      else if (kind === 'bar') body.rotation.x = Math.sin(clock * 1.6 + phase) * 0.012;
    },
  };
}

/** 踏める敵のしぐさ */
const MOVES = {
  gotanda(b, s) { b.position.y = Math.abs(Math.sin(s * 0.9)) * 0.05; b.rotation.z = Math.sin(s * 0.9) * 0.08; b.rotation.y = Math.sin(s * 0.3) * 0.25; }, // せかせか足ぶみ
  beach(b, s) { b.position.x = Math.sin(s * 0.8) * 0.07; b.rotation.z = Math.sin(s * 1.6) * 0.06; b.position.y = Math.abs(Math.sin(s * 1.6)) * 0.03; },
  kyoto(b, s) { b.position.y = Math.abs(Math.sin(s * 0.8)) * 0.06; b.rotation.y = Math.sin(s * 0.4) * 0.35; },
  paris(b, s) { b.rotation.z = Math.sin(s * 0.7) * 0.09; b.position.y = Math.abs(Math.sin(s * 0.7)) * 0.04; },
  newyork(b, s) { b.position.y = Math.abs(Math.sin(s)) * 0.05; b.rotation.y = Math.sin(s * 0.5) * 0.3; },
  cyber(b, s) { b.position.y = 0.07 + Math.sin(s * 0.6) * 0.05; b.rotation.y = Math.sin(s * 0.35) * 0.4; },
  town(b, s) { b.rotation.y = Math.sin(s * 0.5) * 0.45; b.position.x = Math.sin(s * 0.5) * 0.08; },
  festival(b, s) { b.position.y = 0.06 + Math.sin(s * 0.7) * 0.06; b.rotation.z = Math.sin(s * 0.45) * 0.12; },
  snow(b, s) { const k = Math.max(0, Math.sin(s)); b.position.y = k * 0.13; b.scale.set(1.03 - k * 0.05, 0.95 + k * 0.08, 1.03 - k * 0.05); },
};

const ROMAJI = ['mi', 'ku', 'chi', 'ya', 'n'];

export function createItem(kind, { letter } = {}) {
  const at = LETTERS.indexOf(letter);
  if (kind === 'letter' && at < 0) throw new Error(`知らない文字: ${letter}`);
  const name = kind === 'letter' ? `item_letter_${ROMAJI[at]}` : `item_${kind}`;
  if (!props.has(name)) throw new Error(`拾える物がない: ${name}`);
  const root = new THREE.Group();
  const body = new THREE.Group();
  body.add(new Stamp(source(name)));
  root.add(body);
  if (kind === 'bubble') body.add(new Stamp(bubbleSource()));
  const phase = kind === 'shell' ? 0 : (born++ * 0.9) % 6.28; // 貝がらは列でそろって回る
  return {
    root,
    update(dt, clock) {
      if (kind === 'shell') body.rotation.y = clock * 2.6 + root.position.z * 0.12;
      else {
        // 文字や絵がいつも読めるように、回しきらずに首をふる
        body.rotation.y = Math.sin(clock * 2 + phase) * 0.5;
        body.rotation.z = Math.sin(clock * 1.3 + phase) * 0.08;
        body.position.y = Math.sin(clock * 2.6 + phase) * 0.07;
        const k = 1 + Math.sin(clock * 5 + phase) * 0.03;
        body.scale.setScalar(k);
      }
    },
  };
}

function bubbleSource() {
  let s = sources.get('bubble-film');
  if (!s) {
    s = {
      key: 'bubble-film', geometry: new THREE.SphereGeometry(0.46, 28, 20), order: 6,
      material: new THREE.ShaderMaterial({
        uniforms, transparent: true, depthWrite: false,
        vertexShader: /* glsl */ `
          varying vec3 vN; varying vec3 vV; uniform float uTime;
          void main() {
            vec3 q = position * (1.0 + 0.025 * sin(uTime * 4.0 + position.y * 9.0));
            #ifdef USE_INSTANCING
              vec4 mv = modelViewMatrix * instanceMatrix * vec4(q, 1.0);
              vN = normalize(mat3(modelViewMatrix) * mat3(instanceMatrix) * normal);
            #else
              vec4 mv = modelViewMatrix * vec4(q, 1.0);
              vN = normalize(normalMatrix * normal);
            #endif
            vV = normalize(-mv.xyz);
            gl_Position = projectionMatrix * mv;
          }`,
        fragmentShader: /* glsl */ `
          varying vec3 vN; varying vec3 vV; uniform float uTime;
          void main() {
            float f = 1.0 - max(dot(normalize(vN), normalize(vV)), 0.0);
            vec3 film = 0.6 + 0.4 * cos(6.28318 * (f * 1.6 + vN.y * 0.35 + uTime * 0.12 + vec3(0.0, 0.33, 0.67)));
            float shine = smoothstep(0.955, 0.985, dot(normalize(vN), normalize(vec3(-0.45, 0.65, 0.62)))) + 0.6 * smoothstep(0.985, 0.995, dot(normalize(vN), normalize(vec3(0.5, -0.5, 0.7))));
            vec3 c = mix(vec3(0.45, 0.88, 1.0), film * vec3(0.8, 1.0, 1.15), 0.55) + shine;
            gl_FragColor = vec4(c, clamp(0.16 + pow(f, 1.8) * 0.85 + shine, 0.0, 1.0));
            #include <tonemapping_fragment>
            #include <colorspace_fragment>
          }`,
      }),
    };
    sources.set('bubble-film', s);
  }
  return s;
}
