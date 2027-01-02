// 3D の絵。ルール (sim.js / playground.js / movie.js) の状態を受けとって描くだけで、何も決めない。
//
// 景色は -z を向いて見るように作ってあるので、カメラはいつも -z の側を向く。
// 走るときのみくちゃんは向こうを向く (yaw = π、dir = 1)。ムービーで顔を見せるときは、
// 道の流れを逆にして、こちらへ走ってくる (yaw = 0、dir = -1)。物は手前からカメラの横をかすめて来る。

import * as THREE from 'three';
import { loadMikuchan, createMikuchan, stageLight } from './mikuchan.js';
import { hasBoss, bossReady, loadBoss, createBoss, hasDrop, createDrop, dropsOf, dropStyle, bossStyle } from './boss.js';
import { loadKouhou, createKouhou } from './kouhou.js';
import { loadWorld, createWorld, createObstacle, createItem } from './world.js';
import { FILM } from './world/looks.js';
import { createFx, DUST as dust } from './fx.js';
import { poseChief } from './reactions.js';
import { placeCamera, whip } from './movie.js';
import { mark, restart } from './world/trail.js';
import { WORLDS, CORE_WORLDS, OBSTACLES, ITEMS, LETTERS, HATS, PHYSICS, BOSS } from './config.js';
import { paceOf, movePlayerLane, moverPosition, READY_TIME } from './sim.js';
import { LEVELS, LOW, ratioOf, firstLevel, createAuto, watchPeriod } from './quality.js';
import { createPacer, calmEvery } from './pace.js';
import { measurePower } from './power.js';
import { setSharpness } from './world/assets.js';

const damp = (a, b, rate, dt) => a + (b - a) * (1 - Math.exp(-rate * dt));
const { clamp, lerp, smoothstep } = THREE.MathUtils;
const VIEW_AHEAD = 118;
export const KNOCK_BACK = 1.15; // ぶつかったあと、物にめりこんで見えないよう手前へはね返る (m)。きょりは変わらない
const FEVER_SCALE = 1.85;
const ROAD_START = 6300; // 景色の道のりの、はじめの値 (逆向きに流しても 0 より下がらないように)
const YARN = { pink: ['#ffc2cf', '#f58ea5', '#ffffff'], yellow: ['#ffe98f', '#f6c62f', '#ffffff'], red: ['#f0554e', '#b51519', '#ffd9d0'] };
const CHUNK = 30; // 景色の 1 区切り (m)。世界の門は、この境目に立つ
const GLIDE = 0.95; // 場面が変わったとき、カメラが次の場所へ着くまでの秒数
/** 行きすぎずに、なめらかに追いかける (動きだしも止まりも急にならない)。s = { x, v }、w が大きいほど速い */
function follow(s, to, w, dt) {
  const d = s.x - to;
  const n = (s.v + w * d) * dt;
  const e = Math.exp(-w * dt);
  s.x = to + (d + n) * e;
  s.v = (s.v - w * n) * e;
  return s.x;
}
const easeInOut = (k) => (k < 0.5 ? 4 * k ** 3 : 1 - (2 - 2 * k) ** 3 / 2);

function canvasTexture(w, h, draw) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  draw(c.getContext('2d'), w, h);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

function makeBlob() {
  const map = canvasTexture(128, 128, (g) => {
    const grad = g.createRadialGradient(64, 64, 6, 64, 64, 64);
    grad.addColorStop(0, 'rgba(0,0,0,0.62)');
    grad.addColorStop(0.5, 'rgba(0,0,0,0.3)');
    grad.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = grad;
    g.fillRect(0, 0, 128, 128);
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }));
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.y = 0.02;
  mesh.renderOrder = 1;
  return mesh;
}

function makeBeachBall(r) {
  const colors = ['#fdfdf8', '#e8483c', '#fdfdf8', '#ffc928', '#fdfdf8', '#2f8fdd'];
  const map = canvasTexture(768, 256, (g, w, h) => {
    colors.forEach((c, i) => {
      g.fillStyle = c;
      g.fillRect((i * w) / 6, 0, w / 6 + 1, h);
      g.fillStyle = 'rgba(70,50,40,0.22)'; // 継ぎ目
      g.fillRect((i * w) / 6 - 1.5, 0, 3, h);
    });
    g.fillStyle = '#fdfdf8';
    g.fillRect(0, 0, w, 12);
    g.fillRect(0, h - 12, w, 12);
  });
  return new THREE.Mesh(new THREE.SphereGeometry(r, 40, 28), new THREE.MeshPhysicalMaterial({ map, roughness: 0.32, clearcoat: 0.5, clearcoatRoughness: 0.25 }));
}

function makeYarnBall(r) {
  const draw = (base, dark, light) => (g, w, h) => {
    g.fillStyle = base;
    g.fillRect(0, 0, w, h);
    g.lineWidth = 7;
    // 何度も向きを変えて巻いた毛糸
    for (let turn = 0; turn < 7; turn++) {
      const slope = (turn - 3) * 0.42;
      for (let i = -40; i < 80; i += 1) {
        if ((i * 7 + turn * 13) % 11 > 6) continue;
        for (const [c, o] of [[dark, 0], [light, 3]]) {
          g.strokeStyle = c;
          g.lineWidth = o ? 4 : 8;
          g.beginPath();
          g.moveTo(0, i * 13 + o);
          g.bezierCurveTo(w * 0.3, i * 13 + slope * 120 + o, w * 0.7, i * 13 - slope * 120 + o, w, i * 13 + o);
          g.stroke();
        }
      }
    }
  };
  const map = canvasTexture(512, 256, draw('#4aa6a0', '#2f7f7b', '#7fd0c8'));
  const bumpMap = canvasTexture(512, 256, draw('#777', '#222', '#eee'));
  bumpMap.colorSpace = THREE.NoColorSpace;
  return new THREE.Mesh(new THREE.SphereGeometry(r, 32, 22), new THREE.MeshStandardMaterial({ map, bumpMap, bumpScale: 3, roughness: 0.95 }));
}

/** いちばん遠くまで走った所に立つ旗 */
function makeBestFlag() {
  const group = new THREE.Group();
  const pole = new THREE.MeshStandardMaterial({ color: 0xf5efe2, roughness: 0.5 });
  const cloth = canvasTexture(512, 256, (g, w, h) => {
    g.fillStyle = '#ffd23f';
    g.fillRect(0, 0, w, h);
    g.strokeStyle = '#4a2b26';
    g.lineWidth = 18;
    g.strokeRect(9, 9, w - 18, h - 18);
    g.fillStyle = '#4a2b26';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.font = '900 92px "M PLUS Rounded 1c", sans-serif';
    g.fillText('いちばん', w / 2, h * 0.36);
    g.fillText('とおく', w / 2, h * 0.7);
  });
  const flagGeo = new THREE.PlaneGeometry(1.9, 0.95, 12, 1);
  const flagMat = new THREE.MeshStandardMaterial({ map: cloth, side: THREE.DoubleSide, roughness: 0.9 });
  const flags = [-1, 1].map((side) => {
    const p = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.07, 3.4, 10), pole);
    p.position.set(side * 3.95, 1.7, 0);
    p.castShadow = true;
    const f = new THREE.Mesh(flagGeo.clone(), flagMat);
    f.position.set(side * 3.95 + 1, 2.75, 0);
    f.castShadow = true;
    group.add(p, f);
    return f;
  });
  const line = new THREE.Mesh(
    new THREE.PlaneGeometry(7.4, 0.7),
    new THREE.MeshStandardMaterial({
      map: canvasTexture(352, 32, (g) => {
        for (let x = 0; x < 22; x++) for (let y = 0; y < 2; y++) {
          g.fillStyle = (x + y) % 2 ? '#2b2320' : '#fffdf5';
          g.fillRect(x * 16, y * 16, 16, 16);
        }
      }),
      roughness: 0.9, polygonOffset: true, polygonOffsetFactor: -1,
    }),
  );
  line.rotation.x = -Math.PI / 2;
  line.position.y = 0.012;
  line.receiveShadow = true;
  group.add(line);
  group.visible = false;
  return {
    group,
    wave(t) {
      for (const f of flags) {
        const a = f.geometry.attributes.position;
        for (let i = 0; i < a.count; i++) {
          const x = a.getX(i) + 0.95;
          a.setZ(i, Math.sin(x * 3.2 - t * 7) * 0.13 * x);
        }
        a.needsUpdate = true;
      }
    },
  };
}

function makeBubble() {
  const mat = new THREE.ShaderMaterial({
    uniforms: { time: { value: 0 }, power: { value: 1 } },
    transparent: true,
    depthWrite: false,
    vertexShader: `
      varying vec3 vN; varying vec3 vV; varying vec3 vP; uniform float time;
      void main() {
        vec3 p = position * (1.0 + 0.018 * sin(time * 5.0 + position.y * 5.0));
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz); vP = position;
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `
      varying vec3 vN; varying vec3 vV; varying vec3 vP; uniform float time; uniform float power;
      void main() {
        float rim = pow(1.0 - abs(dot(vN, vV)), 2.2);
        vec3 film = 0.5 + 0.5 * cos(6.283 * (vec3(0.0, 0.33, 0.66) + rim * 1.4 + vP.y * 0.35 + time * 0.12));
        float glint = smoothstep(0.93, 0.98, dot(vN, normalize(vec3(-0.45, 0.62, 0.64))));
        gl_FragColor = vec4(mix(vec3(0.75, 0.93, 1.0), film, 0.45) + glint, (rim * 0.75 + 0.06 + glint * 0.8) * power);
        #include <colorspace_fragment>
      }`,
  });
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(1.12, 40, 28), mat);
  mesh.position.y = 0.72;
  mesh.renderOrder = 3;
  mesh.visible = false;
  return mesh;
}

function makeMagnetRings() {
  const group = new THREE.Group();
  const geo = new THREE.TorusGeometry(1, 0.028, 8, 48);
  const rings = [0, 1, 2].map(() => {
    const mesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0xff6a5a, transparent: true, depthWrite: false }));
    mesh.rotation.x = -Math.PI / 2;
    group.add(mesh);
    return mesh;
  });
  group.visible = false;
  return {
    group,
    update(t) {
      rings.forEach((r, i) => {
        const k = (t * 0.9 + i / 3) % 1;
        r.scale.setScalar(2.5 - k * 1.7);
        r.position.y = 0.15 + k * 0.5;
        r.material.opacity = Math.sin(k * Math.PI) * 0.65;
      });
    },
  };
}

/**
 * 1 コマの描画にかかる GPU の時間を、絵を止めずに測る (答えは何コマか後に届く)。
 * 測れない機種 (iPhone の Safari など) では、read() はいつも null
 */
function createMeter(gl) {
  const ext = gl.getExtension('EXT_disjoint_timer_query_webgl2');
  const EVERY = 6; // 何コマに 1 回測るか
  const waiting = [];
  const spare = [];
  let recent = [];
  let count = 0;
  function collect() {
    while (waiting.length && gl.getQueryParameter(waiting[0], gl.QUERY_RESULT_AVAILABLE)) {
      const q = waiting.shift();
      const ms = gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6;
      spare.push(q);
      if (!gl.getParameter(ext.GPU_DISJOINT_EXT) && ms > 0.02 && ms < 1000) recent = [...recent.slice(-8), ms];
    }
  }
  return {
    around(render) {
      count += 1;
      if (!ext || count % EVERY) return void render();
      collect();
      if (waiting.length > 3) return void render();
      const q = spare.pop() ?? gl.createQuery();
      gl.beginQuery(ext.TIME_ELAPSED_EXT, q);
      render();
      gl.endQuery(ext.TIME_ELAPSED_EXT);
      waiting.push(q);
    },
    /** 最近の 1 コマの ms (真ん中の値)。まだ少なければ null */
    read: () => (recent.length < 4 ? null : [...recent].sort((a, b) => a - b)[recent.length >> 1]),
    clear() { recent = []; },
  };
}

/** mode: 画質の設定 'auto' | 'high' | 'low' */
export async function createView({ canvas, look, mode = 'auto', onProgress, onBossAttack }) {
  const screenSize = () => ({ width, height, dpr: window.devicePixelRatio || 1 });
  let width = Math.max(1, window.innerWidth);
  let height = Math.max(1, window.innerHeight);
  const power = mode === 'high' ? null : measurePower();
  const firstOf = (m) => (m === 'high' ? 0 : Math.max(m === 'low' ? LOW : 0, power ? firstLevel(power, screenSize()) : 0));

  // 葉や毛糸のふちは半分だけ描かれるので、すけるキャンバスだと後ろのページの色が白くにじむ。
  // three.js は alpha: false と言っても すけるキャンバスを作るので、描く先はここで用意する
  const context = canvas.getContext('webgl2', { alpha: false, antialias: true, depth: true, stencil: false, powerPreference: 'high-performance' });
  const renderer = new THREE.WebGLRenderer({ canvas, context, antialias: true });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.toneMapping = THREE.NeutralToneMapping;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 600);

  const progress = [0, 0];
  const report = (i) => (v) => {
    progress[i] = v;
    onProgress(progress[0] * 0.3 + progress[1] * 0.4);
  };
  const stopWatch = watchPeriod();
  await Promise.all([loadMikuchan(report(0)), loadWorld(report(1)), loadKouhou()]);
  // スマホは、熱で遅くならないよう、速い画面でも約 60 コマにおさえる
  const period = stopWatch();
  const pacer = createPacer({ period, every: window.matchMedia('(pointer: coarse)').matches ? calmEvery(period) : 1 });

  let level = firstOf(mode);
  let quality = LEVELS[level].quality;
  setSharpness(quality === 'high' ? 8 : 2);
  const world = createWorld({ scene, renderer, camera, quality });
  let worldId = WORLDS[0].id;
  world.setWorld(worldId, { instant: true });

  const miku = createMikuchan({ color: look.color, hat: look.hat, quality });
  const holder = new THREE.Group(); // 位置・傾き・大きさ。向き (yaw) は miku.root が持つ
  holder.add(miku.root);
  scene.add(holder);
  const kouhou = createKouhou({ quality }); // お話の場面にだけ出てくる
  let kouhouIn = false; // 前のコマにも出ていたか
  const kouhouBlob = makeBlob();
  kouhouBlob.position.y = 0.02;
  kouhouBlob.scale.set(1.5, 1.1, 1);
  kouhou.root.add(kouhouBlob);
  scene.add(kouhou.root);
  const blob = makeBlob();
  scene.add(blob);
  const bubble = makeBubble();
  const magnet = makeMagnetRings();
  holder.add(bubble, magnet.group);
  const flag = makeBestFlag();
  scene.add(flag.group);
  const fx = createFx(scene);

  const balls = { beach: makeBeachBall(0.42), yarn: makeYarnBall(0.27) };
  for (const b of Object.values(balls)) {
    b.castShadow = b.receiveShadow = true;
    scene.add(b);
  }

  // ---- 使い回し ----
  const pool = new Map();
  function acquire(key, make) {
    const v = pool.get(key)?.pop() ?? Object.assign(make(), { key });
    v.root.visible = true;
    scene.add(v.root);
    return v;
  }
  function release(v) {
    scene.remove(v.root);
    v.root.rotation.set(0, 0, 0);
    v.root.scale.setScalar(1);
    v.born = null;
    v.landed = 0;
    v.pulled = false;
    if (!pool.has(v.key)) pool.set(v.key, []);
    pool.get(v.key).push(v);
  }
  const obstacleView = (kind, id) => {
    const lite = quality !== 'high' || current !== 'movie'; // 仲間を大きく映すお話の場面だけ、細かい形にする
    return acquire(`${id}:${kind}${lite ? '' : ':fine'}`, () => createObstacle(kind, id, { lite }));
  };
  /** まだ読めていない世界の障害物は、いま見えている世界の姿で出す。仲間と鳥は、はじめに読んであるので いつでも出せる */
  const skinOf = (kind, id) => (kind === 'critter' || kind === 'flock' || world.ready(id) ? id : world.shown);
  const itemView = (kind, letter) => acquire(`${kind}:${letter ?? ''}`, () => createItem(kind, { letter }));

  const live = new Map(); // sim の id → 絵
  const leaving = []; // はじきとばされた物・踏まれた物

  function clearThings() {
    for (const v of live.values()) release(v);
    live.clear();
    for (const l of leaving.splice(0)) release(l.v);
    dropBoss();
  }

  /**
   * 走りだす前に、全部の世界・物・ぼうしの材質を用意しておく (途中のひっかかりを防ぐ)。
   * シェーダーは、まとめて頼めばブラウザが並行して作る。1 つずつ描いて作らせると、その間ずっと画面が止まる
   */
  async function warmUp(onStep = () => {}) {
    const all = [];
    for (const { id } of CORE_WORLDS) for (const kind of Object.keys(OBSTACLES)) all.push(obstacleView(kind, id));
    for (const { id } of WORLDS.filter((w) => w.guest)) for (const kind of ['critter', 'flock']) all.push(obstacleView(kind, id)); // 仲間は、お話の終わりに みんな来る
    for (const kind of Object.keys(ITEMS)) if (kind !== 'letter') all.push(itemView(kind));
    for (const letter of LETTERS) all.push(itemView('letter', letter));
    all.forEach((v, i) => v.root.position.set(((i % 9) - 4) * 1.6, 0, -8 - Math.floor(i / 9) * 5));
    const extras = [bubble, magnet.group, flag.group, kouhou.root];
    for (const o of extras) o.visible = true;
    camera.position.set(0, 8, 12);
    camera.lookAt(0, 0, -12);
    world.update(0, road, 0);
    world.showAll();
    scene.updateMatrixWorld();
    for (const { id } of HATS) {
      miku.setHat(id);
      renderer.compile(scene, camera);
    }
    miku.setHat(look.hat);
    onStep(0.1);
    await Promise.all([renderer.compileAsync(scene, camera), world.warmGuests()]);
    onStep(0.6);
    booth.add(miku.root); // お店の見本は光がちがうので、別のシェーダーになる
    await renderer.compileAsync(booth, boothCam);
    holder.add(miku.root);
    onStep(0.8);
    await world.warmUp((k) => onStep(0.8 + k * 0.2)); // 絵と形を GPU へ送る
    renderer.render(scene, camera);
    for (const o of extras) o.visible = false;
    all.forEach(release);
    hatThumbs(look.hat); // お店を初めて開くときに止まらないように
  }

  // ---- ぼうしの見本 (お店のボタンに出す小さな絵) ----
  const booth = new THREE.Scene();
  booth.background = new THREE.Color('#cdeafd');
  const boothSun = new THREE.DirectionalLight(0xfff2df, 2.6);
  boothSun.position.set(2, 4, 5);
  booth.add(boothSun, new THREE.HemisphereLight(0xffffff, 0xd9b48a, 1.6));
  const boothCam = new THREE.PerspectiveCamera(26, 84 / 76, 0.1, 20);
  boothCam.position.set(1.3, 2, 4.6);
  boothCam.lookAt(0, 1.02, 0);

  function hatThumbs(hat) {
    const w = 168;
    const h = 152;
    const facing = miku.root.rotation.y;
    const lift = miku.root.position.clone();
    booth.add(miku.root);
    miku.root.rotation.y = 0;
    miku.root.position.set(0, 0, 0);
    for (let i = 0; i < 20; i++) { // 前にいた所の ゆれが残らないよう、落ち着くまで待つ
      booth.updateMatrixWorld(true);
      miku.update(0.05);
    }
    renderer.setPixelRatio(1);
    renderer.setSize(w, h, false);
    renderer.render(booth, boothCam); // 最初の 1 枚は、腕の置き場所がまだ前のままなので捨てる
    const out = {};
    for (const { id } of HATS) {
      miku.setHat(id);
      miku.update(0);
      renderer.render(booth, boothCam);
      const c = document.createElement('canvas');
      c.width = w;
      c.height = h;
      c.getContext('2d').drawImage(renderer.domElement, 0, 0);
      out[id] = c;
    }
    miku.setHat(hat);
    miku.root.rotation.y = facing;
    miku.root.position.copy(lift);
    holder.add(miku.root);
    sized = '';
    resize();
    renderer.render(scene, camera); // 大きさを戻すと絵が消える。つぎのコマまで真っ黒に見えないよう、すぐ描く
    return out;
  }

  // ---- 画面の大きさ・画質 ----
  let sized = ''; // いまのキャンバスの大きさ
  /** 大きさが同じなら何もしない (スマホは、回転や道具の出入りで何度も知らせてくる。作り直すと 1 コマ止まる) */
  function resize() {
    width = Math.max(1, window.innerWidth);
    height = Math.max(1, window.innerHeight);
    camera.aspect = width / height;
    const ratio = ratioOf(level, screenSize());
    const next = `${width}x${height}x${ratio}`;
    if (next === sized) return;
    sized = next;
    renderer.setPixelRatio(ratio);
    renderer.setSize(width, height, false);
  }
  /**
   * 窓の大きさが変わった。キャンバスの大きさを変えると絵が消えるので、ここでは変えずに、つぎに描く直前 (frame) で変える。
   * 描かない番のコマ (pace.js の every) に当たると、消えたままの真っ黒な画面が一瞬見えてしまう
   */
  function measureWindow() {
    width = Math.max(1, window.innerWidth);
    height = Math.max(1, window.innerHeight);
    camera.aspect = width / height;
  }
  /**
   * 点の数はすぐ変える。材質の作り直し (applyQuality) は、Windows では何秒も止まることがあるので、
   * later なら、走りもムービーも終わって画面が止まるとき (enter) まで待つ
   */
  function setLevel(next, later = false) {
    level = next;
    resize();
    if (!later) applyQuality();
  }
  function applyQuality() {
    if (LEVELS[level].quality === quality) return;
    quality = LEVELS[level].quality;
    miku.setQuality(quality);
    kouhou.setQuality(quality);
    world.setQuality(quality);
    // 画質が変わると材質が作り直される。世界が変わる所で ひっかからないよう、全部の世界を先に 1 度ずつ描いておく
    const { dusk } = world;
    for (const { id } of [...WORLDS.filter((w) => world.ready(w.id)), { id: worldId }]) {
      world.setWorld(id, { instant: true, dusk });
      world.update(0, road, clock);
      renderer.render(scene, camera);
    }
    world.warmGuests();
    auto.rest();
  }
  window.addEventListener('resize', measureWindow);
  resize();

  // ---- 自動画質 (判断は quality.js) ----
  const gl = renderer.getContext();
  const onePixel = new Uint8Array(4);
  const drain = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, onePixel); // 読みとると、描き終わるまで待つ
  /** いまの絵を 1 枚描ききるのにかかる ms */
  function timedRender() {
    drain();
    const from = performance.now();
    renderer.render(scene, camera);
    drain();
    return performance.now() - from;
  }
  const meter = createMeter(gl);
  const auto = createAuto({
    pace: pacer,
    level: () => level,
    screen: screenSize,
    gpu: meter.read,
    setLevel(next) {
      setLevel(next, !tuning);
      meter.clear();
    },
    measure() {
      renderer.render(scene, camera); // 1 枚目は材質の用意で遅いので、数えない
      return Math.min(timedRender(), timedRender(), timedRender()); // ほかの処理に じゃまされたコマを よける
    },
  });
  let watching = mode !== 'high';
  let untuned = watching; // 次のコマで、はじめの画質を決める
  let tuning = false;
  function draw() {
    if (untuned) {
      untuned = false;
      tuning = true;
      auto.tune();
      tuning = false;
      return;
    }
    if (watching && auto.probing) {
      auto.probed(timedRender());
      if (!auto.probing) renderer.render(scene, camera); // 段が変わると画面が消えるので、描き直す
      return;
    }
    meter.around(() => renderer.render(scene, camera));
    if (!watching || document.hidden) return;
    const before = sized;
    auto.watch(pacer.raw);
    if (sized !== before) renderer.render(scene, camera);
  }

  // ---- カメラ ----
  const cam = { x: 0, y: 1.6, z: 8, tx: 0, ty: 0.9, tz: 0, fov: 50, ox: 0, oy: 0, roll: 0 };
  let glide = null; // 場面が変わったあと、前のカメラから次のカメラへ移っている途中 { from, t }
  let shake = 0;
  let calm = false;
  let free = { left: 0, top: 0, right: 0, bottom: 0 }; // パネルなどでかくれる幅 (px)

  /** みくちゃんを (w × h m) の箱ごと、かくれていない所の真ん中に入れる */
  function frameSubject({ x = 0, w, h, y = 0, lift = 0, fov = 34 }) {
    const fw = Math.max(80, width - free.left - free.right);
    const fh = Math.max(80, height - free.top - free.bottom);
    const metersPerPixel = Math.max(w / fw, h / fh);
    const distance = (metersPerPixel * height) / (2 * Math.tan((fov * Math.PI) / 360));
    const cx = free.left + fw / 2 - width / 2;
    const cy = free.top + fh / 2 - height / 2;
    return { x, y: y + h / 2 + lift, z: distance, tx: x, ty: y + h / 2, tz: 0, fov, ox: -cx, oy: -cy, roll: 0, halfWidth: (metersPerPixel * fw) / 2 };
  }

  function runCamera(p, speed) {
    const portrait = smoothstep(1.35 - camera.aspect, 0, 0.9); // 1 = 縦長
    const rush = smoothstep(paceOf(speed), 0, 1);
    const lift = Math.max(0, p.y - 1.4) * 0.3 + (p.scale > 1 ? 0.7 : 0);
    const x = p.x * lerp(0.42, 0.76, portrait);
    return {
      x, y: lerp(3.7, 5, portrait) + lift, z: lerp(6.8, 8.4, portrait) + (p.scale > 1 ? 1.3 : 0),
      tx: x * 0.9, ty: lerp(1, 0.8, portrait) + lift * 0.7, tz: lerp(-7.5, -8, portrait),
      fov: lerp(50, 55, portrait) + rush * (calm ? 3 : 9), ox: 0, oy: 0, roll: 0,
    };
  }

  function moveCamera(goal, dt, rate) {
    if (glide) {
      glide.t = Math.min(1, glide.t + dt / GLIDE);
      const k = easeInOut(glide.t);
      for (const key of Object.keys(cam)) cam[key] = lerp(glide.from[key], goal[key], k);
      if (current === 'run' && !calm) { // みくちゃんの後ろへ、弧をかいて回りこむ
        const swing = Math.sin(k * Math.PI);
        cam.x += swing * 2.4;
        cam.roll -= swing * 0.07;
        // 回りこむ間は みくちゃんを見つづけて、うしろに着くころに前を向く
        const catching = smoothstep(glide.t, 0, 0.2);
        const leaving = smoothstep(glide.t, 0.35, 1);
        for (const [key, at] of [['tx', body.x], ['ty', body.y + 0.8], ['tz', 0]]) cam[key] = lerp(lerp(glide.from[key], at, catching), goal[key], leaving);
      }
      if (glide.t >= 1) glide = null;
    } else {
      for (const key of Object.keys(cam)) cam[key] = rate === Infinity ? goal[key] : damp(cam[key], goal[key], rate, dt);
    }
    shake = Math.max(0, shake - dt * 2.6);
    const amp = calm ? 0 : shake * shake * 0.35;
    camera.position.set(cam.x + (Math.random() - 0.5) * amp, cam.y + (Math.random() - 0.5) * amp, cam.z);
    camera.lookAt(cam.tx, cam.ty, cam.tz);
    if (cam.roll) camera.rotateZ(cam.roll);
    camera.fov = cam.fov;
    camera.setViewOffset(width, height, cam.ox, cam.oy, width, height);
    fx.setHeight(renderer.domElement.height, cam.fov);
  }

  // ---- みくちゃんだけの光 ----
  const toSun = new THREE.Vector3();
  /** 太陽の側のふちを太陽の色で、反対側のふちを空の色で光らせる。世界の光が決まったあとに呼ぶ */
  function lightMiku(shot) {
    const { look: l } = world;
    const film = shot ? { ...FILM[shot.world], ...shot.light } : null;
    camera.updateMatrixWorld();
    toSun.copy(l.sun).transformDirection(camera.matrixWorldInverse);
    const side = toSun.x < 0 ? -1 : 1;
    stageLight.uRimDirA.value.set(side * 0.8, 0.55, -0.25).normalize();
    stageLight.uRimDirB.value.set(-side * 0.9, 0.2, -0.3).normalize();
    stageLight.uKeyDir.value.set(side * 0.35, 0.5, 0.8).normalize();
    stageLight.uRimA.value.copy(l.rim).multiplyScalar(film ? film.rim : l.rimPower);
    stageLight.uRimB.value.copy(l.back).multiplyScalar(l.backPower * (film ? 1.6 : 1));
    stageLight.uKey.value.copy(l.key).multiplyScalar(film ? film.key : l.keyPower);
  }

  // ---- みくちゃん ----
  const body = { squash: 0, squashV: 0, yaw: 0, spin: 0, spinning: false, lean: 0, scale: 1, x: 0, z: 0, y: 0, tumble: 0, gait: 1, cheer: 0 };
  let spinDrag = 0; // きせかえで指で回した角度
  let gaze = 0;
  let spins = true; // ムービーのこのカットで、ひねりジャンプをするか (顔が見えなくなるので、決めた所だけ)
  let dir = 1; // 走る向き (1 = 向こうへ, -1 = カメラへ)
  let road = ROAD_START; // 景色の道のり。走った距離のぶんだけ動かすので、回が替わっても景色はつながる
  let drift = 0; // 走りだすとき、門が本当の境目に立つように景色をずらす残り (m)
  // ムービーでの横の動き。ルールの上では 0.1 秒で となりへ移って急に止まるので、そのまま撮ると、景色ごと何かにぶつかったように見える。
  // みくちゃんをなめらかに動かし、カメラはぴったり付ける (カメラを別におくらせると、よけるたびに みくちゃんが画面の真ん中から外れる)
  const filmed = { x: 0, v: 0, to: 0 };
  const SWERVE = 14; // よける速さ。小さいほど ゆったり
  const EARLY = 0.13; // なめらかにすると遅れるぶん、早く動き始める (秒)
  let lagged = 0; // いま、ルールの上の場所から どれだけおくれているか (m)
  const walked = { run: null, travel: 0 };
  const RETREAT = 0.7; // ボスから下がる速さ (走る速さの何倍か)
  let pace = 1; // 景色の流れる速さ (走る速さの何倍か)。マイナスは うしろへ
  let coast = 0; // ムービーを止めたあと、景色が流れて止まるまでの速さ
  const carry = { x: 0, y: 0 }; // 場面が変わったときの位置のずれ。すぐ 0 になる

  function poseMiku(dt, { x, y, mode, yaw, running, speed = 0, gliding = false, scale = 1, cheer = 0, down = false, back = 0, blink = false }) {
    carry.x = damp(carry.x, 0, 7, dt);
    carry.y = damp(carry.y, 0, 9, dt);
    x += carry.x;
    y += carry.y;
    const vx = dt > 0 ? (x - body.x) / dt : 0;
    const vy = dt > 0 ? (y - body.y) / dt : 0;
    body.x = x;
    body.y = y;

    // つぶれ・のび (ばね)。すべっている間は平たく
    const rest = mode === 'slide' ? 1 : mode === 'air' ? clamp(-Math.abs(vy) * 0.016, -0.24, 0) : 0;
    body.squashV += ((rest - body.squash) * 520 - body.squashV * 26) * dt;
    body.squash = clamp(body.squash + body.squashV * dt, -0.3, 1);

    // ひねりジャンプ: 1 回転する間、こちらを向いた所で少しゆっくりになる
    let twirl = 0;
    if (body.spinning) {
      body.spin = Math.min(1, body.spin + dt / 0.66);
      const t = body.spin;
      twirl = (t - Math.sin(t * Math.PI * 4) * 0.055) * Math.PI * 2;
      if (body.spin >= 1) body.spinning = false;
    }
    const toYaw = yaw - Math.round((yaw - body.yaw) / (Math.PI * 2)) * Math.PI * 2;
    body.yaw = damp(body.yaw, toYaw, 9, dt);
    const facing = body.yaw + twirl;
    miku.root.rotation.set(0, facing, 0);

    body.lean = damp(body.lean, clamp(-vx * 0.017, -0.42, 0.42), 18, dt);
    body.tumble = damp(body.tumble, down ? 1 : 0, down ? 9 : 14, dt);
    body.scale = damp(body.scale, scale, 7, dt);
    body.cheer = damp(body.cheer, cheer, 12, dt);
    body.z = damp(body.z, back, 10, dt);
    holder.position.set(x, y, body.z);
    holder.rotation.set(body.tumble * 0.5, 0, body.lean * (calm ? 0.4 : 1));
    holder.scale.setScalar(body.scale);
    holder.visible = !blink;

    miku.update(dt, {
      vx: vx * Math.cos(facing), vy, airborne: mode === 'air' && !gliding, running: running && mode === 'run', squash: calm ? body.squash * 0.7 : body.squash,
      gait: speed < 0 ? -0.75 + speed / 22 : 0.75 + speed / 22, // うしろへ下がるときは、足も逆に回す
      cheer: gliding ? 1 : body.cheer,
    });

    const s = (2.1 * body.scale) / (1 + y * 0.28);
    blob.position.set(x, 0.02, body.z);
    blob.scale.set(s, s * 0.72, 1);
    blob.material.opacity = 0.85 / (1 + y * 0.55);
  }

  // ---- 物 ----
  let clock = 0;

  /** くぐったあとの物が みくちゃんをかくさないよう、カメラとの間に来たぶんだけ上へ逃がす高さ */
  const outOfSight = (z, bottom) => Math.max(0, 1.05 + (z * (cam.y - 0.6)) / Math.max(1, cam.z) - bottom) * smoothstep(z, 0.1, 0.8);

  const SHELL_R = 0.45;
  const toFace = new THREE.Vector3();
  const toShell = new THREE.Vector3();
  /**
   * ムービーで、カメラが物の中にいるか、表面から pad m より近いか。
   * 車などの中を通りぬけると、内がわの黒い面で画面が一瞬まっ暗になり、ちらついて見えるので、その間はかくす
   */
  const SOLID = new Set(['wall', 'mover', 'low', 'critter']); // 門と鳥のむれは、すきまを通りぬけて見せる
  const eye = new THREE.Vector3();
  const turn = new THREE.Quaternion();
  function swallowsLens(v, pad) {
    if (current !== 'movie') return false;
    const { root } = v;
    if (!v.box) { // 形の大きさは変わらないので、1 度だけ測る
      v.box = new THREE.Box3();
      root.updateWorldMatrix(true, true); // updateMatrixWorld だと、その場で まとめ描きの一覧に載ってしまい、かくせない (world/batch.js)
      const inverse = root.matrixWorld.clone().invert();
      root.traverse((x) => {
        const geometry = x.geometry ?? x.source?.geometry;
        if (!geometry) return;
        if (!geometry.boundingBox) geometry.computeBoundingBox();
        v.box.union(geometry.boundingBox.clone().applyMatrix4(x.matrixWorld).applyMatrix4(inverse));
      });
    }
    eye.copy(camera.position).sub(root.position).applyQuaternion(turn.copy(root.quaternion).invert());
    return v.box.distanceToPoint(eye) < pad;
  }

  /**
   * ムービーで、貝がらが みくちゃんや画面をふさがないようにする大きさ (0.01..1)。
   * カメラに近い物ほど小さくし、顔の前に来た物は、目と口にかからない所まで小さくする
   */
  function clearLens(root) {
    if (current !== 'movie') return 1;
    const squash = clamp(body.squash, 0, 1);
    toFace.set(body.x, body.y + (0.95 - 0.4 * squash) * body.scale, 0).sub(camera.position);
    toShell.copy(root.position).sub(camera.position);
    const far = toFace.length();
    const near = smoothstep(toShell.length() / far, 0.4, 0.95);
    const depth = toShell.dot(toFace) / (far * far); // 0 = レンズ、1 = 顔のある所
    if (depth <= 0.02 || depth > 1.12) return Math.max(0.01, near);
    const aside = toShell.divideScalar(depth).distanceTo(toFace); // 画面の上で、顔の中心からどれだけ離れて見えるか (m)
    return clamp(Math.min(near, ((aside - 0.84 * body.scale) * depth) / SHELL_R), 0.01, 1);
  }

  /**
   * ルールは 1/120 秒ずつ進むので、そのまま描くと、コマによって 1 回も進まなかったり 2 回進んだりして、動きが間引かれて見える。
   * 半端に残った時間 (lead) のぶんだけ先の、みくちゃんの場所を出す
   */
  function ahead(p, lead) {
    const at = { lane: p.lane, x: p.x };
    movePlayerLane(at, lead);
    return { ...p, x: at.x, y: Math.max(0, p.y + (p.mode === 'air' ? p.vy * lead : 0)) };
  }

  function syncRun(run, dt) {
    const s = run.state;
    const travel = s.travel + s.speed * run.lead;
    const fallen = s.phase === 'down' || s.phase === 'offer';
    const styleOf = (o) => dropStyle(s.stage.chapter, o.decoy ? 'decoy' : o.kind);
    for (const o of s.obstacles) {
      if (o.d - travel > VIEW_AHEAD) continue;
      if (s.boss && !s.boss.leaving && current === 'run' && o.d - travel > s.boss.gap) continue; // ボスが まだ落としていない
      if (fallen && travel - o.d > -0.4) continue; // 倒れたみくちゃんの手前に立つ物は片づける
      let v = live.get(o.id);
      if (!v) {
        const kind = o.decoy ? 'decoy' : o.kind;
        const own = s.boss?.tricks && hasDrop(s.stage.chapter, kind);
        live.set(o.id, (v = own ? acquire(`drop:${s.stage.chapter}:${kind}`, () => createDrop(s.stage.chapter, kind)) : obstacleView(o.kind, skinOf(o.kind, o.world))));
        if (chief && s.boss) chief.dropped = o.kind;
      }
      const d = o.state === 'on' && !o.prop && !fallen ? moverPosition(o, travel, s.speed) : o.d; // 迫ってくる物も、半端な時間のぶん先へ
      const z = dir * (travel - d);
      const spec = OBSTACLES[o.kind];
      v.root.position.set(o.x, o.y + (spec.bottom > 0 && dir > 0 ? outOfSight(z, spec.bottom) : 0), z);
      v.root.rotation.y = dir < 0 && spec.approach ? Math.PI : 0; // 迫ってくる物は、進む向きに顔を向ける
      if (s.boss && current === 'run') { // ボスの手もとから、ぽんと落ちてくる
        v.born ??= clock;
        const age = clock - v.born;
        const k = clamp(age / (chief ? 0.42 : 0.32), 0, 1);
        v.root.scale.setScalar(lerp(0.3, 1, k));
        if (!chief) v.root.position.y += 2.2 * (1 - k * k);
        else if (styleOf(o)?.rise) { // 砂から つき出て、砂をかきわけながら追ってくる
          v.root.scale.setScalar(1);
          v.root.position.y -= styleOf(o).rise * Math.max((1 - k) ** 2, smoothstep(z, 0.4, 3.2) * 1.15); // 通りすぎたら もぐって、画面をふさがない
          const beat = Math.floor(age / 0.13) + 1;
          if (v.landed !== beat) {
            const first = !v.landed;
            v.landed = beat;
            const grit = GRIT[worldId] ?? GRIT.road;
            if (first || o.kind !== 'low') fx.burst(o.x, 0.15, z + 0.5, grit, first ? 16 : 2, first ? 6 : 2.6);
            if (first) fx.ring(o.x, 0.08, z, { size: 4, flat: true, color: dust[worldId] });
          }
        } else if (k < 1) { // 手もとから、弧をかいて飛んでくる
          const [side, tall] = (styleOf(o)?.from ?? [0, 2]).map((v) => v * (giant?.grow ?? 1));
          v.root.position.x = lerp(chief.boss.root.position.x + side, o.x, k);
          v.root.position.y += lerp(tall, 0, k * k) + Math.sin(k * Math.PI) * 1.2;
          v.root.position.z = lerp(1.6 + chief.boss.root.position.z, z, k);
        } else if (o.kind === 'wall') { // はんこは、ドン、ドンと はねながら来る
          const beat = Math.floor((age - 0.42) / 0.42);
          v.root.position.y += Math.abs(Math.sin(((age - 0.42) / 0.42) * Math.PI)) * 0.6;
          if (v.landed !== beat + 1) {
            v.landed = beat + 1;
            fx.ring(o.x, 0.1, z, { size: beat ? 2.8 : 5, flat: true });
            if (!beat) fx.burst(o.x, 0.4, z, ['#e0262c', '#ff6a5a', '#fff3e0'], 12, 6);
            shake = Math.min(1.2, Math.max(shake, beat ? 0.08 : 0.22));
          }
        } else if (o.kind === 'low') v.root.rotation.y = Math.sin(age * 7) * 0.10; // 書類やゴミぶくろは、すべってくる
      }
      if (o.under && !v.pulled && s.boss?.by === 'slide') { // すべりぬけて、コンセントが ぬけた
        v.pulled = true;
        fx.burst(o.x, 1.1, z, ['#fff27a', '#27e0d0', '#ff4fa3'], 26, 8);
        fx.ring(o.x, 1.1, z, { size: 4 });
      }
      v.root.visible = !(SOLID.has(o.kind) && swallowsLens(v, 0.4));
      v.stamp = clock;
      v.update(dt, clock);
    }
    for (const it of s.items) {
      if (it.d - travel > VIEW_AHEAD || (fallen && travel - it.d > -0.4)) continue;
      let v = live.get(it.id);
      if (!v) {
        const own = it.kind === 'yarn' && s.boss?.tricks && hasDrop(s.stage.chapter, 'token') && it.y < 3; // 取る物の姿も、ボスによって変わる
        live.set(it.id, (v = own ? acquire(`drop:${s.stage.chapter}:token`, () => createDrop(s.stage.chapter, 'token')) : itemView(it.kind, it.letter)));
      }
      v.root.position.set(it.x, it.y, dir * (travel - it.d));
      // ボスのときは、通りすぎた貝がらで画面をふさがない。ボスの体に めりこむ物も出さない
      const behind = chief && !s.boss?.leaving ? smoothstep(it.d - travel, -2.4, -0.6) * smoothstep(giant.gap - (it.d - travel), 0.6, 2.4) : 1;
      v.root.scale.setScalar(it.prop ? 1 : Math.max(0.01, clearLens(v.root) * behind));
      v.stamp = clock;
      v.update(dt, clock);
    }
    for (const [id, v] of live) {
      if (v.stamp === clock) continue;
      live.delete(id);
      release(v);
    }
    syncBoss(s, travel, dt);
    const best = s.bestDist > 80 ? s.bestDist + s.origin - travel : -99;
    flag.group.visible = current === 'run' && s.phase !== 'tutorial' && best > -8 && best < VIEW_AHEAD;
    if (flag.group.visible) {
      flag.group.position.z = -best;
      flag.wave(clock);
    }
    // 姿を作ったボスは こちらへ走ってくるので、みくちゃんは うしろへ下がりながら戦う。ふらふらになったら、立ちどまって待ちかまえる
    const facing = Boolean(chief && s.boss && !s.boss.leaving && !s.stage.boss.chase);
    const want = facing ? (s.boss.last ? 0 : -RETREAT) : 1;
    pace = walked.run !== run ? want : Math.abs(want - pace) < 0.01 ? want : damp(pace, want, 7, dt);
    if (walked.run === run) {
      const gone = dir * (travel - walked.travel);
      road += gone * pace;
      if (!facing) drift += gone * (1 - pace); // 前へ走りだすまでの遅れは、あとで取りもどす (ゴールの門が、本当の場所に立つように)
    }
    Object.assign(walked, { run, travel });
  }

  // ---- ボス (その世界の仲間の、おおきな子) ----
  const BOSS_SIZE = 5.8;
  const GRIT = { beach: ['#ffe9b8', '#f2d08c', '#fff6dc'], snow: ['#ffffff', '#d8eeff', '#a9d6f5'], road: ['#c9bba8', '#8f8478', '#e8dccb'] }; // 地面から物が出るときに飛びちる、砂・雪・土
  let giant = null; // { v, thrown: [とんでいる けいとだま] }
  // 姿を作ったボス。みくちゃんが見上げる大きさで、道の幅いっぱいに立つ
  const CHIEF_SIZE = 3.4;
  /** 速い面ほど遠くに立つので、遠いぶん大きくして、顔が見えるようにする。近づくと もとの大きさ */
  const growOf = (gap) => Math.pow((Math.max(15, gap) + 9) / 24, 0.85);
  const shade = blob.clone(); // ボスの足もとの影
  shade.material = blob.material.clone();
  shade.visible = false;
  scene.add(shade);
  const chiefs = new Map();
  let chief = null; // いま出ている { boss, dropped }
  /** ボスの姿を読んでおく */
  async function needBoss(id) {
    await loadBoss(id);
    if (!hasBoss(id) || chiefs.has(id)) return;
    const boss = createBoss(id);
    chiefs.set(id, { boss, dropped: null });
    const drops = dropsOf(id).map((kind) => createDrop(id, kind).root);
    const set = new THREE.Group().add(boss.root, ...drops);
    await renderer.compileAsync(set, camera, scene).catch(() => {});
    set.clear();
  }

  const NEAR = 8; // いちばん近づいてくる所 (m)
  /**
   * 姿を作ったボスの足どり。いつも こちらへ走ってくる。うしろへは下がらない。
   * すきがあれば ぐっと追いつき、つぎを投げるころには、下がる みくちゃんに少し はなされている
   */
  function syncChief(b, s, travel, dt) {
    const { root } = chief.boss;
    if (!root.parent) scene.add(root);
    const speed = Math.max(1, s.speed);
    const moving = s.speed > 1;
    const beaten = b.leaving;
    const g = giant;
    g.gap ??= b.gap;
    const old = g.gap;
    const { chapter, boss: { chase } } = s.stage;
    const style = bossStyle(chapter);
    const left = b.hp / b.max;
    const on = s.obstacles.filter((o) => o.state === 'on');
    const next = on.find((o) => o.home - travel > b.gap);
    const wait = next && !b.last ? (next.home - travel - b.gap) / speed : 9; // つぎの物を出すまでの秒数
    const thrown = Math.max(0, ...on.map((o) => o.home - travel).filter((d) => d <= b.gap)); // いちばん遠くの、投げた物
    let up = 0;
    if (b.last || beaten || !moving) {
      g.gap = b.gap;
      if (b.last && b.dizzy && !beaten) up = Math.abs(Math.sin(clock * 9)) * 0.5;
    } else if (chase) { // にげるボスは、同じ間をあけて前を走る
      g.gap = b.gap - 1;
    } else {
      const slip = RETREAT * speed - 1.5; // はなされる速さ。下がる速さより おそいので、足は いつも前へ出る
      const goal = b.dizzy ? b.gap : clamp(Math.max(thrown + 3.4, NEAR, b.gap - Math.max(0, wait - 0.2) * slip), 0, b.gap);
      g.gap = goal > g.gap ? Math.min(goal, g.gap + slip * dt) : Math.max(goal, g.gap - 4.5 * dt);
    }
    const ground = dt > 0 && moving && !beaten && !(b.last && b.dizzy) ? clamp((old - g.gap) / dt - s.speed * pace, 0, 16) : 0; // 道に対する、前へ進む速さ
    g.ground = damp(g.ground ?? 0, chase && moving && !b.last && !beaten ? s.speed : ground, 10, dt);
    g.aside = beaten && !b.dizzy ? Math.min(1, g.aside + dt * 1.6) : 0;
    if (beaten && b.dizzy) up = Math.sin(clamp(1 - b.dizzy, 0, 1) * Math.PI) * 2.2; // ふんづけられて、ぽーんと とぶ
    g.x = damp(g.x ?? 0, b.last ? 0 : b.x * 0.4 + Math.sin(clock * 1.5) * style.sway, 4, dt);
    root.position.set(lerp(g.x, camera.aspect < 1 ? -3.5 : -4.3, g.aside), up, -g.gap - (b.last ? 1.2 : 0));
    root.rotation.set(0, beaten && b.dizzy ? (1 - b.dizzy) * Math.PI * 4 : g.aside * 0.5, 0); // とばされているあいだは、こまのように回る
    // つぶれ・のび: 当たった所と、頭に とびのられる所
    const bow = b.last && !beaten ? smoothstep(BOSS.stomp + 4 - g.gap, 0, 5) * 0.16 : 0;
    const k = Math.sin(g.hit * Math.PI) * 0.16 + bow;
    g.size = damp(g.size ?? 1, lerp(style.shrink, 1, left), 5, dt);
    g.grow = damp(g.grow ?? growOf(g.gap), b.last || beaten ? 1 : growOf(g.gap), 5, dt); // さいごは、頭に とびのれる大きさ
    const size = CHIEF_SIZE * g.size * g.grow * lerp(1, 0.72, g.aside);
    g.lit = damp(g.lit ?? 1, beaten ? 1 : lerp(style.dim, 1, 1 - left), 3, dt);
    root.scale.set(size * (1 + k * 0.8), size * (1 - k), size * (1 + k * 0.8));
    shade.visible = true;
    shade.position.set(root.position.x, 0.03, root.position.z);
    shade.scale.set(size * 1.7, size * 1.15, 1).multiplyScalar(1 / (1 + up * 0.2));
    const close = 1 - smoothstep(g.gap, NEAR, NEAR + 4);
    poseChief(chief, s, dt, {
      walk: g.ground,
      roar: b.last || beaten || b.dizzy ? 0 : close,
      raise: next && wait < 0.75 && (next.kind === 'wall' || dropStyle(chapter, next.kind)?.rise) ? 1 : 0,
      enter: (g.enter = Math.min(1, (g.enter ?? 0) + (s.phase === 'ready' && s.phaseTime < READY_TIME * 0.5 ? 0 : dt / 1.5))), // 幕が開いてから
      windup: next && !b.dizzy ? clamp(1 - wait / 0.9, 0, 1) : 0,
      next: next?.kind,
      stuck: 1 - left,
      level: Math.floor(((b.max - Math.max(1, b.hp)) * 3) / b.max),
      hurt: g.hit,
      dizzy: b.dizzy > 0 || b.last,
      kind: beaten && !b.dizzy,
    }, onBossAttack);
    if ((b.dizzy || b.last) && !beaten) fx.dizzyStars(root.position.x, up + size * 2.15 * (1 - k), root.position.z + 0.8, clock);
  }

  function dropBoss() {
    if (!giant) return;
    shade.visible = false;
    if (chief) chief.boss.root.removeFromParent();
    else release(giant.v);
    chief = null;
    for (const y of giant.thrown) release(y.v);
    giant = null;
  }
  function syncBoss(s, travel, dt) {
    const b = current === 'run' ? s.boss : null;
    if (!b) {
      dropBoss();
      return;
    }
    if (giant && !chief && b.tricks && chiefs.has(s.stage.chapter)) dropBoss(); // 用意が間に合ったら、本当の姿に替える
    if (!giant) {
      chief = b.tricks ? chiefs.get(s.stage.chapter) ?? null : null;
      giant = { v: chief ? { root: chief.boss.root } : obstacleView('critter', s.stage.world), thrown: [], hit: 0, lift: 0, aside: 0 };
    }
    giant.hit = Math.max(0, giant.hit - dt * 2.2);
    // 背の高い物のうしろに かくれないよう、高くとぶ
    const hidden = !chief && !b.leaving && s.obstacles.some((o) => (o.kind === 'wall' || o.kind === 'mover') && o.d - travel > 3 && o.d - travel < b.gap && Math.abs(o.x - b.x * 0.8) < 2.4);
    giant.lift += ((hidden ? 3.2 : 0) - giant.lift) * Math.min(1, dt * 6);
    if (chief) {
      syncChief(b, s, travel, dt);
      syncYarn(b, dt);
      return;
    }
    const { root } = giant.v;
    const running = s.speed > 1;
    const hop = calm ? 0 : Math.abs(Math.sin(clock * 6.5)) * (running && !b.dizzy ? 1.3 : 0.1) + (b.leaving ? 0 : 0.7) + giant.lift;
    const size = BOSS_SIZE * (b.leaving && !b.dizzy ? clamp(1 - (b.gap - 40) / 90, 0.35, 1) : 1);
    root.position.set(b.x * 0.8, hop, -b.gap);
    root.rotation.set(0, b.dizzy ? Math.sin(clock * 14) * 0.5 : b.leaving ? Math.PI : Math.sin(clock * 2.1) * 0.14, b.dizzy ? Math.sin(clock * 9) * 0.16 : 0);
    const k = Math.sin(giant.hit * Math.PI) * 0.28;
    root.scale.set(size * (1 + k), size * (1 - k), size * (1 + k));
    giant.v.update(dt, clock);
    if (b.dizzy) fx.dizzyStars(root.position.x, hop + BOSS_SIZE * 0.98, -b.gap + 0.6, clock);
    syncYarn(b, dt);
  }

  /** なげかえした けいとだま */
  function syncYarn(b, dt) {
    const { root } = giant.v;
    for (const y of [...giant.thrown]) {
      y.t += dt / BOSS.fly;
      const at = Math.min(1, y.t);
      y.v.root.position.set(lerp(y.x, root.position.x, at), lerp(y.y, 2.8 + giant.lift, at) + Math.sin(at * Math.PI) * 2.2, lerp(-0.5, root.position.z + 2.4, at));
      y.v.root.rotation.x -= dt * 16;
      y.v.root.scale.setScalar(1.6);
      if (y.t >= 1) {
        release(y.v);
        giant.thrown.splice(giant.thrown.indexOf(y), 1);
      }
    }
  }

  function syncPlay(pg, dt) {
    for (const b of pg.state.balls) {
      const mesh = balls[b.id];
      mesh.position.set(b.x + b.vx * pg.lead, Math.max(b.r, b.y + b.vy * pg.lead), b.z + b.vz * pg.lead);
      mesh.rotateOnWorldAxis(AXIS_Z, (-b.vx / b.r) * dt);
      mesh.rotateOnWorldAxis(AXIS_X, (b.vz / b.r) * dt);
    }
    for (const it of pg.state.shells) {
      const id = `play${it.id}`;
      let v = live.get(id);
      if (!v) live.set(id, (v = itemView('shell')));
      v.root.position.set(it.x, it.y, 0);
      v.root.scale.setScalar(Math.min(1, it.life * 2));
      v.stamp = clock;
      v.update(dt, clock);
      v.root.children[0].rotation.y = Math.sin(clock * 1.7 + it.id) * 0.6; // 貝の形が分かるよう、こちらを向いて首をふる
    }
    for (const [id, v] of live) {
      if (v.stamp === clock) continue;
      live.delete(id);
      release(v);
    }
  }

  function updateLeaving(dt, flow) {
    for (let i = leaving.length - 1; i >= 0; i--) {
      const l = leaving[i];
      l.age += dt;
      const { root } = l.v;
      if (l.kind === 'flung') {
        l.vy -= 24 * dt;
        root.position.x += l.vx * dt;
        root.position.y += l.vy * dt;
        root.position.z += l.vz * dt;
        root.rotation.x += l.rx * dt;
        root.rotation.z += l.rz * dt;
        if (l.shell) root.scale.setScalar(l.size * clearLens(root));
      } else if (l.kind === 'gone') {
        root.position.z += flow * dt;
        root.scale.setScalar(Math.max(0.01, 1 - (l.age / 0.3) ** 2));
      } else {
        root.position.z += flow * dt;
        const k = Math.min(1, l.age / 0.09);
        root.scale.set(1 + k * 0.28, 1 - k * 0.86, 1 + k * 0.28);
        if (l.age > 0.3) root.scale.multiplyScalar(Math.max(0.01, 1 - (l.age - 0.3) / 0.12));
      }
      root.visible = !swallowsLens(l.v, 1.5); // はじけとんだ物が、レンズの前をかすめて画面をおおわないように
      if (l.age > LEAVE_TIME[l.kind]) {
        release(l.v);
        leaving.splice(i, 1);
      }
    }
  }

  const LEAVE_TIME = { flung: 1.1, flat: 0.42, gone: 0.3 };
  const AXIS_X = new THREE.Vector3(1, 0, 0);
  const AXIS_Z = new THREE.Vector3(0, 0, 1);
  const point = new THREE.Vector3();
  const ray = new THREE.Raycaster();
  let cheerLeft = 0;
  let lineStrength = 0;
  let flowNow = 0; // いま景色が流れている速さ
  let current = null; // いまの場面

  await warmUp((k) => onProgress(0.7 + k * 0.3));
  onProgress(1);

  const api = {
    fx,
    miku,
    get level() { return level; },
    get info() { return { ...renderer.info.render, ratio: renderer.getPixelRatio(), quality, period: pacer.period, every: pacer.every, gpu: meter.read(), power }; },
    /** モニターの更新のたびに呼ぶ。描く番なら、進める秒数を返す。まだなら null (pace.js) */
    next: (now) => pacer.next(now),
    get worldId() { return worldId; },
    /** 道のりの差 (手前が +) → 画面の奥行き z */
    zOf: (gap) => dir * gap,
    get size() { return { width, height }; },

    setCalm(v) {
      calm = v;
      fx.setCalm(v);
    },
    /** next: 'auto' | 'high' | 'low' */
    setQuality(next) {
      if (next === mode) return;
      mode = next;
      watching = mode !== 'high'; // 「かるい」でも足りなければ、さらに下げる
      untuned = watching;
      auto.rest();
      setLevel(firstOf(mode));
    },
    /** 点検用。画質の段を決めて、自動調整を止める */
    hold(next) {
      watching = untuned = false;
      setLevel(next);
    },
    /** いま夕暮れか (2 周目) */
    get dusk() { return world.dusk; },
    /** sight: { variant, ahead }。ahead m 先に、その景色が来るようにする */
    setWorld(id, instant = false, dusk = false, sight = null) {
      worldId = id;
      if (instant) world.setWorld(id, { instant, dusk, sight: sight && { variant: sight.variant, at: road + drift + sight.ahead } });
    },
    /** その世界を用意する (近づいたときだけ読む世界)。ready なら、いますぐ出せる */
    need: (id) => world.need(id),
    ready: (id) => world.ready(id),
    /** 姿を作ったボスを用意する。ない・まだのボスは、その世界の仲間の おおきな子で出る */
    needBoss,
    bossReady: (id) => !hasBoss(id) || chiefs.has(id),
    /** つぎの世界の門を、ahead m 先に立てる */
    nextWorld(id, ahead, dusk) {
      world.setWorld(id, { at: road + drift + ahead, dusk });
    },
    /** ステージのゴールの門を、ahead m 先に立てる */
    goalGate(ahead) {
      world.goal(road + drift + ahead);
    },
    /** パネルなどでかくれている幅 (px) */
    setFree(insets) {
      free = insets;
    },

    // ---- 出来事への反応 ----
    squash(amount) {
      body.squashV += amount * 30;
    },
    twirl() {
      if (calm || (current === 'movie' && !spins)) return;
      Object.assign(body, { spinning: true, spin: 0 });
    },
    /** けいとだまを、ボスへ なげる */
    throwYarn(x, y) {
      if (giant) giant.thrown.push({ v: itemView('yarn'), x, y, t: 0 });
    },
    /** 取った物から、光のつぶが飛ぶ */
    sparkle(x, y, d) {
      const z = dir * (walked.travel - d);
      fx.burst(x, y, z, ['#ffd45a', '#fff3c0', '#ff9a3c'], 22, 6);
      fx.ring(x, y, z, { size: 4 });
    },
    /** ボスに あたった。いる所 { x, y, z } を返す */
    bossHit() {
      if (!giant) return null;
      giant.hit = 1;
      const { x, z } = giant.v.root.position;
      return { x, y: (chief ? 4.4 : 3) + giant.lift, z: z + 2 };
    },
    cheer(seconds) {
      cheerLeft = seconds;
    },
    kickCamera(amount) {
      shake = Math.min(1.2, Math.max(shake, amount));
    },
    fling(id, x) {
      const v = live.get(id);
      if (!v) return;
      live.delete(id);
      if (current === 'movie') { // 顔の前を横切らないよう、カメラのいない側へ低く飛ばす
        const away = -Math.sign(cam.x - cam.tx) || 1;
        leaving.push({ v, kind: 'flung', age: 0, vx: away * 15, vy: 7, vz: 1.5, rx: -5, rz: -away * 9 });
        return;
      }
      const side = Math.sign(v.root.position.x - x) || (Math.random() < 0.5 ? -1 : 1);
      leaving.push({ v, kind: 'flung', age: 0, vx: side * (6 + Math.random() * 5), vy: 9 + Math.random() * 4, vz: -dir * (dir > 0 ? 16 : 7) - Math.random() * 10 * dir, rx: -6 - Math.random() * 5, rz: -side * 6 });
    },
    flatten(id) {
      const v = live.get(id);
      if (!v) return;
      live.delete(id);
      leaving.push({ v, kind: 'flat', age: 0 });
    },
    /** 貝がらを、まわりへ はじけとばす */
    burstShells(x, y, n) {
      for (let i = 0; i < n; i++) {
        const v = itemView('shell');
        const a = ((i + Math.random() * 0.6) / n) * Math.PI * 2;
        const out = 2.6 + Math.random() * 2.4;
        const r = i % 2 ? 1.25 : 1.6; // 大小を二重の輪にして、壁にならないようにする
        v.root.position.set(x + Math.cos(a) * r, y + Math.sin(a) * r, i % 2 ? 0.1 : -0.5);
        v.root.rotation.set(Math.random() * 1.2 - 0.6, Math.random() * 1.6 - 0.8, -a + Math.PI / 2);
        leaving.push({ v, kind: 'flung', shell: true, size: i % 2 ? 0.5 + Math.random() * 0.2 : 0.85, age: 0, vx: Math.cos(a) * out, vy: 3 + Math.sin(a) * out, vz: Math.random() * 2, rx: 5 + Math.random() * 6, rz: (Math.random() - 0.5) * 10 });
      }
    },

    /** 場面を切りかえる。cut: カメラをつなげず、すぐ切りかえる */
    enter(name, { cut = false, startDist = 0 } = {}) {
      if (current === name && !cut) return; // 「さいしょから」は run → run。前の回の物を残さないよう、切りかえ直す
      if (name !== 'run' && name !== 'movie') applyQuality();
      current = name;
      glide = cut || name === 'movie' ? null : { from: { ...cam }, t: 0 };
      flag.group.visible = false;
      if (name !== 'run') dropBoss();
      if (cut) clearThings();
      else for (const [id, v] of live) { // 残っている物は、しゅっと小さくして片づける
        live.delete(id);
        leaving.push({ v, kind: 'gone', age: 0 });
      }
      for (const b of Object.values(balls)) b.visible = name === 'title';
      spinDrag = 0;
      if (name !== 'movie') coast = cut ? 0 : dir * flowNow;
      if (name === 'run') {
        dir = 1;
        // 景色の区切りを、走る距離の区切りに合わせる。こちら向きに流れていた続きに見えるよう、おもに後ろへずらす
        const off = (((startDist - road) % CHUNK) + CHUNK) % CHUNK;
        drift = off > 10 ? off - CHUNK : off;
        if (cut) road += drift;
        if (cut) restart(road, 0);
        if (cut) drift = 0;
      }
      // 走りだすときは真ん中のレーンから。いまいる所からなめらかにつなぐ
      Object.assign(carry, name === 'run' && !cut ? { x: body.x, y: body.y } : { x: cut ? 0 : lagged, y: 0 });
      lagged = 0;
      if (cut) body.yaw = name === 'run' ? Math.PI : 0;
    },
    /** ムービーの新しいカットへ。前のカットの物は残さない */
    cut(take) {
      clearThings();
      kouhouIn = false;
      fx.clear();
      dir = take.shot.dir;
      spins = Boolean(take.shot.spin);
      shake = 0;
      const p = take.run.state.player;
      Object.assign(body, { x: p.x, y: p.y, z: 0, yaw: (dir > 0 ? Math.PI : 0) + take.yaw, lean: 0, spinning: false, tumble: 0, scale: p.scale > 1 ? FEVER_SCALE : 1 });
      Object.assign(filmed, { x: p.x, v: 0, to: p.x });
      api.setWorld(take.shot.world, true, take.shot.dusk);
      restart(road, p.x, take.shot.still ? 0 : dir);
    },
    resetThings: clearThings,
    /** 毛糸をまきちらして、くるっと回りながら色が替わる */
    changeColor(id) {
      const tints = YARN[id];
      miku.setColor(id);
      body.squashV -= 18;
      api.twirl();
      const { x, y } = body;
      fx.puff(x, y + 0.7, 0.3, tints);
      fx.ring(x, y + 0.7, 0.2, { size: 2.2, flat: false, color: tints[0] });
    },
    hatThumbs,

    dragSpin(radians) {
      spinDrag += radians;
    },
    lookAt(x) {
      gaze = clamp(x, -1, 1);
    },

    /** タイトルで動ける幅の半分 (m) */
    playWidth() {
      return clamp(frameSubject(TITLE_FRAME()).halfWidth - 0.9, 0.6, 2.4);
    },

    /** 3D の点 → 画面の px */
    project(x, y, z) {
      point.set(x, y, z).project(camera);
      return { x: ((point.x + 1) / 2) * width, y: ((1 - point.y) / 2) * height };
    },
    /** 画面の px → みくちゃんのいる面 (z = 0) の x、つついたかどうか */
    pick(px, py) {
      const ndc = new THREE.Vector2((px / width) * 2 - 1, 1 - (py / height) * 2);
      ray.setFromCamera(ndc, camera);
      const t = -ray.ray.origin.z / ray.ray.direction.z;
      const at = ray.ray.at(t, point);
      const dx = at.x - holder.position.x;
      const dy = at.y - holder.position.y;
      const onEyes = Math.abs(dx) < 0.45 && dy > 1.08 && dy < 1.72;
      return { x: at.x, part: onEyes ? 'eyes' : Math.abs(dx) < 1 && dy > -0.05 && dy < 1.35 ? 'body' : null };
    },

    /** 毎フレーム。場面は enter() で決まる: 'movie' | 'title' | 'run' | 'result' | 'shop' */
    frame(real, { run, playground, take, moving = 1, mouth }) {
      resize();
      const dt = current === 'movie' ? real * take.rate : real; // ムービーの見せ場では、時間がゆっくりになる
      clock += dt;
      cheerLeft = Math.max(0, cheerLeft - dt);
      const cheer = cheerLeft > 0 ? 1 : 0;
      let flow = 0;
      let speed = 0;
      if (current === 'movie') {
        const s = take.run.state;
        const p = ahead(s.player, take.run.lead);
        const lane = p.x;
        const goal = take.laneSoon(EARLY);
        filmed.to += clamp(goal - filmed.to, -PHYSICS.laneSpeed * dt, PHYSICS.laneSpeed * dt);
        p.x = follow(filmed, filmed.to, SWERVE, dt);
        lagged = p.x - lane;
        speed = s.speed;
        flow = dir * speed;
        poseMiku(dt, {
          x: p.x, y: p.y, mode: p.mode, yaw: (dir > 0 ? Math.PI : 0) + take.yaw, running: speed > 0.5, speed, gliding: p.gliding,
          scale: p.scale > 1 ? FEVER_SCALE : 1, cheer: s.powers.fever || take.shot.burst || take.shot.cheer ? 1 : cheer,
        });
        if (s.powers.fever) fx.trail(p.x, p.y + 1, 0.4, clock);
        if (speed > 0.5 && p.mode !== 'air' && Math.random() < dt * (p.mode === 'slide' ? 60 : 26)) fx.dust(p.x, 1, 0, dust[worldId]);
        fx.wind(dt, { world: worldId, near: cam.z, flow, gust: take.shot.wind });
        const shot = placeCamera(take.camera, { x: p.x, y: p.y }, { width, height, free });
        shot.ox += whip(take) * width * (take.side ?? 1);
        moveCamera({ tz: 0, ...shot }, real, Infinity);
        syncRun(take.run, dt); // カメラを置いたあと。先にすると、カットの最初の 1 コマだけ、前のカメラから見た大きさの貝がらが顔をかくす
      } else if (current === 'title') {
        const p = playground.state.player;
        const { lead } = playground;
        syncPlay(playground, dt);
        poseMiku(dt, { x: p.x + p.vx * lead, y: Math.max(0, p.y + (p.mode === 'air' ? p.vy * lead : 0)), mode: p.mode, yaw: clamp(p.vx * 0.16, -0.8, 0.8) + gaze * 0.35, running: Math.abs(p.vx) > 0.6, speed: Math.abs(p.vx) * 2.4, gliding: p.gliding, cheer });
        const frame = frameSubject(TITLE_FRAME());
        if (!calm) frame.x += Math.sin(clock * 0.45) * 0.5; // ゆっくり ただよう
        moveCamera(frame, dt, 8);
      } else if (current === 'run') {
        const s = run.state;
        const down = s.phase === 'down' || s.phase === 'offer';
        const p = ahead(s.player, moving && !down ? run.lead : 0);
        syncRun(run, dt);
        speed = s.speed * moving * pace;
        flow = speed;
        poseMiku(dt, {
          x: p.x, y: p.y, mode: p.mode, yaw: down ? Math.PI * 2 : Math.PI, running: Math.abs(speed) > 0.5, speed, gliding: p.gliding,
          scale: p.scale > 1 ? FEVER_SCALE : 1, cheer, down: s.phase === 'down', back: down ? KNOCK_BACK : 0, blink: s.safe > 0 && !down && !calm && Math.sin(clock * 42) > 0.45,
        });
        bubble.visible = Boolean(s.powers.bubble) && !down;
        bubble.material.uniforms.time.value = clock;
        bubble.material.uniforms.power.value = s.powers.bubble?.left < 1.5 ? 0.5 + 0.5 * Math.sin(clock * 20) : 1;
        magnet.group.visible = Boolean(s.powers.magnet) && !down;
        magnet.update(clock);
        if (s.powers.fever && !calm) fx.trail(p.x, p.y + 1, 0.4, clock);
        if (s.powers.double && !down) fx.orbit(p.x, p.y + 0.75 * body.scale, 0, clock, body.scale, s.powers.double.left);
        moveCamera(down ? { ...frameSubject({ x: p.x, w: 4.2, h: 3.4, y: -0.5, lift: 0.7, fov: 40 }) } : runCamera(p, s.speed * moving), dt, down ? 5 : 11);
      } else {
        // きせかえ・結果: こちらを向いて立つ
        const shop = current === 'shop';
        poseMiku(dt, { x: damp(body.x, 0, 8, dt), y: damp(body.y, 0, 12, dt), mode: 'run', yaw: shop ? spinDrag : Math.sin(clock * 0.8) * 0.25, running: false, cheer });
        moveCamera(frameSubject({ w: 2.6, h: height > 600 && camera.aspect > 1 ? 3.3 : 2.5, y: -0.1, lift: 0.35, fov: 30 }), dt, 7);
      }
      const owner = current === 'movie' ? take.owner : null;
      kouhou.update(dt, owner, !kouhouIn, miku.body, mouth);
      kouhouIn = Boolean(owner);
      if (current !== 'run') bubble.visible = magnet.group.visible = false;

      if (current !== 'run' && current !== 'movie') {
        coast = damp(coast, 0, 5, dt);
        flow = coast;
        road += flow * dt;
      }
      if (drift) {
        const step = drift * (1 - Math.exp(-5 * dt));
        road += step;
        drift = Math.abs(drift - step) < 0.01 ? 0 : drift - step;
      }
      const fever = (current === 'movie' ? take.run : run)?.state.powers.fever;
      const strength = current === 'run' ? clamp((speed - 19) / 14, 0, 1) * 0.3 + (fever ? 0.25 : 0) : current === 'movie' && speed > 0.5 ? (0.5 + (fever ? 0.2 : 0)) * take.rate : 0;
      flowNow = Math.abs(flow);
      lineStrength = damp(lineStrength, strength, 6, dt);
      updateLeaving(dt, flow);
      fx.update(dt, { speed, lineStrength, flow, eye: cam.y, close: current === 'movie' });
      const shot = current === 'movie' ? take.shot : null;
      world.setSun(shot && (shot.light?.sun ?? FILM[shot.world].sun));
      world.setWake(calm ? 0 : flow);
      const me = current === 'movie' ? take.run.state.player : current === 'run' ? run.state.player : null;
      mark(road, body.x, me && Math.abs(flow) > 0.5 && me.mode !== 'air' ? (me.mode === 'slide' ? 2 : 1) : 0);
      if (me && me.mode !== 'air' && Math.abs(flow) > 0.5) fx.kick(dt, body.x, Math.sign(flow), worldId, me.mode === 'slide');
      world.update(dt, road, clock, (m) => current === 'run' && !run.state.boss && !run.state.obstacles.some((o) => o.state === 'on' && o.home - run.state.travel > m - (OBSTACLES[o.kind].approach ? 40 : 4) && o.home - run.state.travel < m + 4)); // 走ってくる車は、線路を こえて手前まで来る
      if (chief && giant?.lit) renderer.toneMappingExposure *= giant.lit; // 明かりを消すボス
      lightMiku(shot);
      draw();
    },

    /** いまの絵をそのまま写しとる (写真用) */
    snapshot() {
      renderer.render(scene, camera);
      const c = document.createElement('canvas');
      c.width = renderer.domElement.width;
      c.height = renderer.domElement.height;
      c.getContext('2d').drawImage(renderer.domElement, 0, 0);
      return c;
    },
  };

  const TITLE_FRAME = () => ({ w: camera.aspect > 1 ? 4.6 : 3.6, h: 2.9, lift: -0.35, fov: 40 });
  return api;
}
