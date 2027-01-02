// 粒・輪・流れる線。どれも最初に作った物を使い回し、遊んでいる間は新しく作らない。

import * as THREE from 'three';

const MAX = 420;
const SPRITES = ['dot', 'star', 'square', 'puff', 'heart', 'petal'];
const CELL = 64;
/** 世界ごとの、足もとの砂ぼこりの色 */
export const DUST = { kyoto: '#dccdb4', paris: '#d9d5cd', newyork: '#c9c9d2', cyber: '#7fe8ff', gotanda: '#d9d5cd', beach: '#f3dfb4', town: '#d9d5cd', festival: '#c9b292', snow: '#ffffff' };

/** 粒の絵を 1 枚の画像に並べる */
function drawSprites() {
  const canvas = document.createElement('canvas');
  canvas.width = CELL * SPRITES.length;
  canvas.height = CELL;
  const g = canvas.getContext('2d');
  g.fillStyle = '#fff';
  const at = (i, draw) => {
    g.save();
    g.translate(CELL * i + CELL / 2, CELL / 2);
    draw();
    g.restore();
  };
  const radial = (inner, outer) => {
    const grad = g.createRadialGradient(0, 0, inner, 0, 0, outer);
    grad.addColorStop(0, 'rgba(255,255,255,1)');
    grad.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = grad;
    g.fillRect(-CELL / 2, -CELL / 2, CELL, CELL);
  };
  at(0, () => radial(10, 26));
  at(1, () => {
    g.beginPath();
    for (let i = 0; i < 10; i++) {
      const r = i % 2 ? 11 : 27;
      const a = (i / 10) * Math.PI * 2 - Math.PI / 2;
      g.lineTo(Math.cos(a) * r, Math.sin(a) * r);
    }
    g.closePath();
    g.lineJoin = 'round';
    g.lineWidth = 5;
    g.strokeStyle = '#fff';
    g.fill();
    g.stroke();
  });
  at(2, () => g.fillRect(-14, -20, 28, 40));
  at(3, () => radial(0, 30));
  at(4, () => {
    g.beginPath();
    g.moveTo(0, 22);
    g.bezierCurveTo(-34, -2, -18, -28, 0, -10);
    g.bezierCurveTo(18, -28, 34, -2, 0, 22);
    g.fill();
  });
  at(5, () => {
    g.beginPath();
    g.ellipse(0, 0, 12, 24, 0, 0, Math.PI * 2);
    g.fill();
  });
  const tex = new THREE.CanvasTexture(canvas);
  tex.generateMipmaps = false;
  tex.minFilter = THREE.LinearFilter;
  return tex;
}

/** 足もとからはね上がる、砂や雪の粒。町とまつりは固い地面なので出さない */
const KICK = { beach: ['#e8cd94', '#f6e4ba', '#d8b878'], snow: ['#ffffff', '#e6f0ff', '#cfe2ff'] };

export function createFx(scene) {
  let calm = false; // 動きをへらす設定
  const color = new THREE.Color();

  // ---- 粒 (全部まとめて 1 回で描く) ----
  const geo = new THREE.BufferGeometry();
  const pos = new THREE.BufferAttribute(new Float32Array(MAX * 3), 3).setUsage(THREE.DynamicDrawUsage);
  const col = new THREE.BufferAttribute(new Float32Array(MAX * 4), 4).setUsage(THREE.DynamicDrawUsage);
  const look = new THREE.BufferAttribute(new Float32Array(MAX * 4), 4).setUsage(THREE.DynamicDrawUsage); // 大きさ, 角度, 絵, 光らせる量
  geo.setAttribute('position', pos);
  geo.setAttribute('tint', col);
  geo.setAttribute('look', look);
  const material = new THREE.ShaderMaterial({
    uniforms: { map: { value: drawSprites() }, scale: { value: 1 } },
    transparent: true,
    depthWrite: false,
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneMinusSrcAlphaFactor,
    vertexShader: `
      attribute vec4 tint; attribute vec4 look; uniform float scale;
      varying vec4 vTint; varying vec3 vLook;
      void main() {
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        gl_Position = projectionMatrix * mv;
        // 地面のところで すぱっと切れないよう、粒の大きさぶん手前にあることにする
        vec4 near = projectionMatrix * vec4(mv.xy, min(mv.z + look.x * 0.5, -0.2), 1.0);
        gl_Position.z = near.z / near.w * gl_Position.w;
        gl_PointSize = min(look.x * scale / max(0.2, -mv.z), 260.0);
        vTint = tint; vLook = look.yzw;
        vTint.a *= smoothstep(1.0, 3.5, -mv.z); // カメラの目の前では消す
      }`,
    fragmentShader: `
      uniform sampler2D map; varying vec4 vTint; varying vec3 vLook;
      void main() {
        vec2 p = gl_PointCoord - 0.5;
        float c = cos(vLook.x), s = sin(vLook.x);
        p = vec2(p.x * c - p.y * s, p.x * s + p.y * c);
        if (abs(p.x) > 0.5 || abs(p.y) > 0.5) discard;
        float a = texture2D(map, vec2((vLook.y + p.x + 0.5) / ${SPRITES.length}.0, 0.5 - p.y)).a * vTint.a;
        if (a < 0.01) discard;
        gl_FragColor = vec4(vTint.rgb, 1.0);
        #include <colorspace_fragment>
        gl_FragColor = vec4(gl_FragColor.rgb * a, a * (1.0 - vLook.z)); // 透明度は色の変換のあとに掛ける
      }`,
  });
  const points = new THREE.Points(geo, material);
  points.frustumCulled = false;
  points.renderOrder = 5;
  scene.add(points);
  const parts = Array.from({ length: MAX }, () => ({ life: 0 }));
  let cursor = 0;
  let airDebt = 0;
  let kickDebt = 0;
  const AIR = {
    beach: { colors: ['#f7e6bd', '#fff6dd', '#e9cf97'], sprite: 'dot', size: [0.06, 0.18], glow: 0, rise: [0.2, 1.6], top: 1.9, rate: 100 },
    gotanda: { colors: ['#ffffff', '#ffc3d6', '#ffe0ea'], sprite: 'petal', size: [0.08, 0.2], glow: 0, rise: [-0.6, 0.8], top: 3, rate: 70 },
    kyoto: { colors: ['#e8482c', '#ff9a3c', '#ffcf5a'], sprite: 'petal', size: [0.08, 0.22], glow: 0, rise: [-0.6, 0.8], top: 3, rate: 70 },
    paris: { colors: ['#ffffff', '#ffd9a0', '#ffc0cf'], sprite: 'petal', size: [0.08, 0.2], glow: 0, rise: [-0.6, 0.8], top: 3, rate: 60 },
    newyork: { colors: ['#ffd84a', '#ff6fb0', '#5ad8ff'], sprite: 'square', size: [0.07, 0.18], glow: 0.4, rise: [-0.6, 0.8], top: 3, rate: 70 },
    cyber: { colors: ['#4ce8ff', '#ff4fc8', '#a48bff'], sprite: 'square', size: [0.07, 0.18], glow: 0.8, rise: [0.3, 1.4], top: 3.2, rate: 90 },
    town: { colors: ['#ffffff', '#ffe9a8', '#ffc46a'], sprite: 'petal', size: [0.08, 0.2], glow: 0, rise: [-0.6, 0.8], top: 3, rate: 60 },
    festival: { colors: ['#ffb347', '#ffd27a', '#ff8a3d'], sprite: 'dot', size: [0.07, 0.2], glow: 0.8, rise: [0.3, 1.2], top: 3, rate: 75 },
    snow: { colors: ['#ffffff', '#eaf4ff'], sprite: 'dot', size: [0.08, 0.22], glow: 0, rise: [-1.6, -0.4], top: 3.6, rate: 130 },
  };

  function emit(x, y, z, o) {
    const p = parts[cursor];
    cursor = (cursor + 1) % MAX;
    color.set(o.color);
    Object.assign(p, {
      x, y, z, vx: o.vx ?? 0, vy: o.vy ?? 0, vz: o.vz ?? 0, gravity: o.gravity ?? 0, drag: o.drag ?? 0,
      life: 1, rate: 1 / (o.time ?? 0.6), size: o.size ?? 0.2, grow: o.grow ?? 0, angle: o.angle ?? 0, spin: o.spin ?? 0,
      sprite: SPRITES.indexOf(o.sprite ?? 'dot'), glow: o.glow ?? 0, alpha: o.alpha ?? 1, r: color.r, g: color.g, b: color.b,
    });
  }

  const rnd = (a, b) => a + Math.random() * (b - a);
  const RAINBOW = ['#ff5a46', '#ff8a3d', '#ffd23f', '#6fd38f', '#4fb8ff', '#b07cff', '#ff8fc0'];
  const pick = (list) => list[Math.floor(Math.random() * list.length)];

  // ---- 広がる輪 ----
  const ringGeo = new THREE.RingGeometry(0.78, 1, 40);
  const rings = Array.from({ length: 5 }, () => {
    const mesh = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false }));
    mesh.visible = false;
    mesh.renderOrder = 4;
    scene.add(mesh);
    return { mesh, life: 0, size: 1, rate: 1 };
  });
  let ringCursor = 0;
  function ring(x, y, z, { color: c = '#ffffff', size = 1.6, time = 0.35, flat = true } = {}) {
    if (calm) return;
    const r = rings[ringCursor];
    ringCursor = (ringCursor + 1) % rings.length;
    r.mesh.position.set(x, y, z);
    r.mesh.rotation.x = flat ? -Math.PI / 2 : 0;
    r.mesh.material.color.set(c);
    Object.assign(r, { life: 1, size, rate: 1 / time });
  }

  // ---- 流れる線 (スピード感) ----
  const LINES = 44;
  const fade = document.createElement('canvas'); // 両はしが細く消える線
  fade.width = 8;
  fade.height = 64;
  const fg = fade.getContext('2d');
  for (let y = 0; y < 64; y++) for (let x = 0; x < 8; x++) {
    fg.fillStyle = `rgba(255,255,255,${Math.sin((y / 63) * Math.PI) ** 1.4 * Math.sin(((x + 0.5) / 8) * Math.PI)})`;
    fg.fillRect(x, y, 1, 1);
  }
  const lineMat = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(fade), transparent: true, opacity: 0, depthWrite: false, fog: false });
  const lines = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.05, 1), lineMat, LINES);
  lines.frustumCulled = false;
  lines.renderOrder = 4;
  scene.add(lines);
  const lineData = Array.from({ length: LINES }, () => ({ x: 0, y: 0, z: 0, len: 1 }));
  const resetLine = (l, z, close = false) => {
    const side = Math.random() < 0.5 ? -1 : 1;
    Object.assign(l, { x: side * (close ? rnd(1.9, 5) : rnd(3.6, 7.5)), y: close ? rnd(0.2, 4) : rnd(0.5, 5.5), z, len: rnd(1.6, 4) });
  };
  lineData.forEach((l) => resetLine(l, rnd(-60, 4)));
  const m = new THREE.Matrix4();
  const lying = new THREE.Quaternion().setFromEuler(new THREE.Euler(-Math.PI / 2, 0, 0));
  const q = new THREE.Quaternion();
  const axis = new THREE.Vector3(0, 0, 1);
  const v = new THREE.Vector3();
  const sc = new THREE.Vector3();

  function updateLines(dt, speed, strength, eye, close) {
    lineMat.opacity = calm ? 0 : strength;
    lines.visible = lineMat.opacity > 0.01;
    if (!lines.visible) return;
    lineData.forEach((l, i) => {
      l.z += speed * 1.5 * dt;
      if (l.z > 6) resetLine(l, rnd(-62, -48), close);
      else if (l.z < -62) resetLine(l, rnd(-4, 6), close); // ムービーでは逆に流れる
      q.setFromAxisAngle(axis, Math.atan2(l.x, eye - l.y)).multiply(lying); // 線の面を、道の真ん中のカメラへ向ける
      m.compose(v.set(l.x, l.y, l.z), q, sc.set(1, l.len, 1));
      lines.setMatrixAt(i, m);
    });
    lines.instanceMatrix.needsUpdate = true;
  }

  return {
    emit,
    ring,
    setCalm(value) {
      calm = value;
    },
    setHeight(pixels, fov) {
      material.uniforms.scale.value = pixels / (2 * Math.tan((fov * Math.PI) / 360));
    },

    // ---- 出来事ごとの演出 ----

    dust(x, n = 6, dir = 0, tint = '#efe4cf') {
      if (calm) return;
      for (let i = 0; i < n; i++) {
        const a = Math.random() * Math.PI * 2;
        emit(x + Math.cos(a) * 0.45, rnd(0.05, 0.2), Math.sin(a) * 0.35, {
          color: tint, sprite: 'puff', size: rnd(0.4, 0.75), grow: 1.1, alpha: 0.8, time: rnd(0.35, 0.6), drag: 4,
          vx: Math.cos(a) * rnd(1, 2.4) - dir * 2.2, vy: rnd(0.4, 1.3), vz: Math.sin(a) * 1.2 + 1.5,
        });
      }
    },
    /** 走った後ろへ、砂や雪をけり上げる。way: 景色が流れる向き (+1 = 手前へ) */
    kick(dt, x, way, world, slide) {
      const colors = KICK[world];
      if (calm || !colors) return;
      kickDebt += dt * (slide ? 90 : 42);
      while (kickDebt > 0) {
        kickDebt -= 1;
        const side = Math.random() < 0.5 ? -1 : 1;
        const puff = Math.random() < (world === 'snow' ? 0.22 : 0.12);
        emit(x + side * rnd(0.3, 0.7), rnd(0.03, 0.12), rnd(-0.2, 0.3), puff
          ? { color: colors[0], sprite: 'puff', size: rnd(0.35, 0.6), grow: 1.3, alpha: 0.55, time: rnd(0.45, 0.75), drag: 2.5, vx: side * rnd(0.4, 1.4), vy: rnd(0.5, 1.2), vz: way * rnd(5, 9) }
          : { color: pick(colors), sprite: 'dot', size: rnd(0.05, 0.13), time: rnd(0.35, 0.6), gravity: 11, vx: side * rnd(0.6, slide ? 3.4 : 2), vy: rnd(1.6, slide ? 3.4 : 2.8), vz: way * rnd(4, 9) });
      }
    },
    sparkle(x, y, z, tint = '#ffe27a', n = 5) {
      for (let i = 0; i < (calm ? 2 : n); i++) {
        const a = Math.random() * Math.PI * 2;
        emit(x, y, z, {
          color: tint, sprite: 'star', size: rnd(0.14, 0.3), glow: 0.35, time: rnd(0.3, 0.55), drag: 3, spin: rnd(-6, 6), angle: a,
          vx: Math.cos(a) * rnd(1.4, 3), vy: Math.sin(a) * rnd(1.4, 3) + 1, vz: rnd(0, 2),
        });
      }
    },
    burst(x, y, z, tints, n = 18, power = 6) {
      for (let i = 0; i < (calm ? 5 : n); i++) {
        const a = Math.random() * Math.PI * 2;
        const e = Math.random();
        emit(x, y, z, {
          color: pick(tints), sprite: pick(['star', 'dot', 'square']), size: rnd(0.16, 0.36), time: rnd(0.45, 0.9), gravity: 12, drag: 1.4,
          spin: rnd(-10, 10), vx: Math.cos(a) * power * e, vy: rnd(1.5, power), vz: Math.sin(a) * power * e * 0.7 + 2,
        });
      }
    },
    confetti(x, y, z, n = 60) {
      if (calm) return;
      for (let i = 0; i < n; i++) {
        emit(x + rnd(-2.4, 2.4), y + rnd(0, 1.6), z + rnd(-1.2, 1), {
          color: pick(RAINBOW), sprite: 'square', size: rnd(0.12, 0.24), time: rnd(1.4, 2.6), gravity: 3.2, drag: 1.1,
          spin: rnd(-9, 9), angle: rnd(0, 6), vx: rnd(-1.6, 1.6), vy: rnd(0.5, 4), vz: rnd(-1, 1),
        });
      }
    },
    hearts(x, y, z, n = 3) {
      for (let i = 0; i < n; i++) {
        emit(x + rnd(-0.5, 0.5), y, z, { color: pick(['#ff8fb0', '#ff5a7a']), sprite: 'heart', size: rnd(0.2, 0.34), time: rnd(0.7, 1.1), vx: rnd(-0.6, 0.6), vy: rnd(1, 1.8), drag: 0.8, spin: rnd(-1, 1) });
      }
    },
    dizzyStars(x, y, z, t) {
      for (let i = 0; i < 3; i++) {
        const a = t * 4.5 + (i * Math.PI * 2) / 3;
        emit(x + Math.cos(a) * 0.72, y + Math.sin(a) * 0.09, z + Math.sin(a) * 0.45, { color: '#ffd23f', sprite: 'star', size: 0.26, time: 0.05, angle: a });
      }
    },
    /** スコア2倍のあいだ、金の星が まわりを回る。left: 残りの秒数 (終わりぎわは またたく) */
    orbit(x, y, z, t, scale, left) {
      if (left < 1.5 && Math.sin(t * 20) < 0) return;
      for (let i = 0; i < (calm ? 2 : 5); i++) {
        const a = t * 3.2 + (i * Math.PI * 2) / (calm ? 2 : 5);
        emit(x + Math.cos(a) * 1.15 * scale, y + Math.sin(a * 2) * 0.16, z + Math.sin(a) * 0.8 * scale, { color: i % 2 ? '#fff3b0' : '#ffc928', sprite: 'star', size: 0.3 * scale, glow: 0.35, time: 0.05, angle: a });
      }
    },
    bubbles(x, y, z, n = 12) {
      for (let i = 0; i < (calm ? 4 : n); i++) {
        const a = Math.random() * Math.PI * 2;
        emit(x + Math.cos(a) * 0.8, y + Math.sin(a) * 0.8, z, { color: '#bfeaff', sprite: 'dot', size: rnd(0.1, 0.26), alpha: 0.8, time: rnd(0.4, 0.9), vx: Math.cos(a) * 2.4, vy: Math.sin(a) * 2.4 + 1, drag: 2 });
      }
    },
    /** 毛糸の くずが、ふわっと広がる */
    puff(x, y, z, tints) {
      for (let i = 0; i < (calm ? 6 : 34); i++) {
        const a = Math.random() * Math.PI * 2;
        const out = rnd(1.5, 5);
        emit(x + Math.cos(a) * 0.5, y + Math.sin(a) * 0.5, z, {
          color: pick(tints), sprite: i % 3 ? 'petal' : 'puff', size: i % 3 ? rnd(0.12, 0.28) : rnd(0.5, 0.9), alpha: i % 3 ? 1 : 0.75, time: rnd(0.5, 1), gravity: 3, drag: 4,
          vx: Math.cos(a) * out, vy: Math.sin(a) * out + 1, vz: rnd(0, 3), spin: rnd(-8, 8), angle: a,
        });
      }
    },
    /**
     * ムービーとお話だけ: 砂・ちり・ちょうちんの光・雪が、カメラのすぐそばから奥まで流れる。
     * gust: 立っている場面の風。横へ吹く速さ (m/s)。0 なら ただよう
     */
    wind(dt, { world, near, flow, gust = 0 }) {
      const look = AIR[world];
      airDebt += dt * look.rate * (flow ? 1 : 0.35 + gust * 0.22);
      while (airDebt > 0) {
        airDebt -= 1;
        const side = Math.random() < 0.5 ? -1 : 1;
        if (!flow) { // みくちゃんのまわりを、横へ吹きぬける
          const strong = gust * rnd(0.6, 1.4);
          emit(gust ? rnd(-7, 1) : rnd(-4.5, 4.5), rnd(0.1, look.top + gust * 0.12), rnd(-4, Math.min(3, near - 1.2)), { color: pick(look.colors), sprite: look.sprite, size: rnd(...look.size), glow: look.glow, alpha: 0.9, time: rnd(0.8, 1.6), vx: strong + rnd(-0.4, 0.4), vy: rnd(...look.rise) * 0.6 + gust * 0.12, spin: rnd(-4, 4) });
          continue;
        }
        const z = flow < 0 ? near - rnd(0.6, 3) : rnd(-26, -8);
        emit(side * rnd(0.7, 4.5), rnd(0.1, look.top), z, { color: pick(look.colors), sprite: look.sprite, size: rnd(...look.size), glow: look.glow, alpha: 0.9, time: rnd(0.7, 1.3), vx: rnd(-1, 1), vy: rnd(...look.rise), spin: rnd(-4, 4) });
      }
    },
    /** 出ている粒を全部消す (カットの変わり目) */
    clear() {
      for (const p of parts) p.life = 0;
      for (const r of rings) r.life = 0;
    },
    trail(x, y, z, t) {
      emit(x + rnd(-0.7, 0.7), y + rnd(-0.4, 0.8), z, {
        color: RAINBOW[Math.floor(t * 14) % RAINBOW.length], sprite: 'star', size: rnd(0.25, 0.5), glow: 0.3, time: 0.5, vz: 9, spin: rnd(-5, 5),
      });
    },

    update(dt, { speed = 0, lineStrength = 0, flow = 0, eye = 4, close = false } = {}) {
      let any = false;
      for (let i = 0; i < MAX; i++) {
        const p = parts[i];
        if (p.life <= 0) {
          col.array[i * 4 + 3] = 0;
          look.array[i * 4] = 0;
          continue;
        }
        any = true;
        p.life -= dt * p.rate;
        const k = Math.exp(-p.drag * dt);
        p.vx *= k;
        p.vz *= k;
        p.vy = p.vy * k - p.gravity * dt;
        p.x += p.vx * dt;
        p.y += p.vy * dt;
        p.z += (p.vz + flow) * dt;
        p.angle += p.spin * dt;
        const life = Math.max(0, p.life);
        pos.array.set([p.x, p.y, p.z], i * 3);
        col.array.set([p.r, p.g, p.b, p.alpha * Math.min(1, life * 2.4)], i * 4);
        look.array.set([p.size * (1 + p.grow * (1 - life)), p.angle, p.sprite, p.glow], i * 4);
      }
      points.visible = any;
      if (any) pos.needsUpdate = col.needsUpdate = look.needsUpdate = true;
      for (const r of rings) {
        r.mesh.visible = r.life > 0;
        if (!r.mesh.visible) continue;
        r.life -= dt * r.rate;
        r.mesh.position.z += flow * dt;
        r.mesh.scale.setScalar(r.size * (0.35 + 0.65 * (1 - Math.max(0, r.life) ** 2)));
        r.mesh.material.opacity = Math.max(0, r.life) * 0.75;
      }
      updateLines(dt, flow || speed, lineStrength, eye, close);
    },
  };
}
