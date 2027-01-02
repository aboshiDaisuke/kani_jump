// 空気の中を動く物: カモメ・花火・ホタル・雪・花びら。どれも 1 種類 1 回の命令で描く。
import * as THREE from 'three';
import { uniforms } from './materials.js';
import { random } from './chunks.js';

const NO_CULL = (o) => { o.frustumCulled = false; return o; };

/** カメラのまわりの箱の中をぐるぐる回る粒。走った距離のぶん後ろへ流れる */
function drift({ count, box, size, color, fall, wobble, vertex = '', fragment, blending = THREE.NormalBlending, seed }) {
  const rng = random(seed);
  const pos = new Float32Array(count * 3);
  const rnd = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) {
    pos.set([rng.next() * box[0], rng.next() * box[1], rng.next() * box[2]], i * 3);
    rnd.set([rng.next(), rng.next(), rng.next(), rng.next()], i * 4);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('aRnd', new THREE.BufferAttribute(rnd, 4));
  const m = new THREE.ShaderMaterial({
    uniforms: { ...uniforms, uShow: { value: 0 }, uScale: { value: 1 }, uBox: { value: new THREE.Vector3(...box) }, uColor: { value: new THREE.Color(color) } },
    transparent: true, depthWrite: false, blending,
    vertexShader: /* glsl */ `
      attribute vec4 aRnd; uniform float uTime; uniform float uDist; uniform float uScale; uniform float uShow; uniform vec3 uBox;
      varying vec4 vRnd; varying float vFade;
      void main() {
        vec3 p = position;
        p.y -= uTime * ${fall.toFixed(3)} * (0.6 + 0.8 * aRnd.x);
        p.x += sin(uTime * (0.4 + aRnd.y) + aRnd.z * 6.28) * ${wobble.toFixed(3)};
        p.z += uDist + cos(uTime * (0.3 + aRnd.w * 0.6) + aRnd.x * 6.28) * ${wobble.toFixed(3)};
        p = mod(p, uBox);
        p.x -= uBox.x * 0.5;
        p.z = p.z - uBox.z + 10.0;
        p.y += 0.05;
        vRnd = aRnd;
        ${vertex}
        vec4 mv = viewMatrix * vec4(p, 1.0);
        float d = -mv.z;
        vFade = smoothstep(0.8, 3.0, d) * (1.0 - smoothstep(uBox.z * 0.62, uBox.z * 0.9, d)) * uShow;
        gl_PointSize = min(${size.toFixed(3)} * (0.6 + 0.8 * aRnd.w) * uScale / max(d, 0.5), 64.0);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */ `
      varying vec4 vRnd; varying float vFade; uniform vec3 uColor; uniform float uTime;
      void main() {
        vec2 q = gl_PointCoord * 2.0 - 1.0;
        ${fragment}
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  return NO_CULL(new THREE.Points(g, m));
}

function snowfall(low) {
  return drift({
    count: low ? 450 : 1300, box: [34, 13, 46], size: 0.075, color: '#ffffff', fall: 1.15, wobble: 0.55, seed: 3,
    fragment: 'float a = smoothstep(1.0, 0.15, length(q)); if (a * vFade < 0.01) discard; gl_FragColor = vec4(uColor * 0.98, a * vFade * 0.92);',
  });
}

function fireflies(low, color = '#d8ff6a') {
  return drift({
    count: low ? 40 : 110, box: [36, 3.6, 60], size: 0.30, color, fall: -0.05, wobble: 0.9, seed: 5, blending: THREE.AdditiveBlending,
    vertex: 'if (abs(p.x) < 4.2) p.y += 2.6;',
    fragment: 'float r = length(q); float blink = 0.25 + 0.75 * pow(0.5 + 0.5 * sin(uTime * (1.2 + vRnd.y * 1.8) + vRnd.z * 6.28), 2.0); float a = max(exp(-r * r * 5.0) - 0.007, 0.0) * 0.6 + exp(-r * r * 60.0) * 1.5; gl_FragColor = vec4(uColor * a * blink * vFade * 0.9, 1.0); if (r > 1.0) discard;',
  });
}

function petals(low, { count = [18, 46], color = '#f5b8c8', gold = 0.6 } = {}) {
  return drift({
    count: count[low ? 0 : 1], box: [30, 7, 48], size: 0.15, color, fall: 0.45, wobble: 1.1, seed: 8,
    fragment: `float s = uTime * (1.0 + vRnd.x * 2.0) + vRnd.y * 6.28; mat2 m = mat2(cos(s), -sin(s), sin(s), cos(s)); q = m * q; q.y *= 1.4 + 1.6 * abs(sin(s * 0.7)); if (length(q) > 0.85) discard; gl_FragColor = vec4(mix(uColor, vec3(0.95, 0.75, 0.35), step(${gold.toFixed(2)}, vRnd.z)), 0.95 * vFade);`,
  });
}

/** 花火。1 発ぶんの粒の動きはすべて頂点シェーダーで計算する。粒は少し前の自分を引き連れて、尾を引く */
function fireworks(low) {
  const shells = 5;
  const sparks = low ? 44 : 90;
  const tail = low ? 3 : 6;
  const n = shells * sparks * tail;
  const rng = random(17);
  const dir = new Float32Array(n * 3);
  const meta = new Float32Array(n * 3);
  let o = 0;
  for (let s = 0; s < shells; s++) {
    for (let i = 0; i < sparks; i++) {
      // 球の上にまんべんなく散らす。3 つに 1 つは内側の輪
      const u = 1 - (2 * (i + 0.5)) / sparks, a = i * 2.39996;
      const r = Math.sqrt(1 - u * u);
      const k = (i % 3 === 0 ? 0.52 : 1) * (0.94 + 0.06 * rng.next());
      const seed = rng.next();
      for (let j = 0; j < tail; j++, o++) {
        dir.set([Math.cos(a) * r * k, u * k, Math.sin(a) * r * k], o * 3);
        meta.set([s, seed, j / tail], o * 3);
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(dir, 3));
  g.setAttribute('aMeta', new THREE.BufferAttribute(meta, 3));
  const m = new THREE.ShaderMaterial({
    uniforms: { ...uniforms, uShow: { value: 0 }, uScale: { value: 1 } },
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: /* glsl */ `
      attribute vec3 aMeta; uniform float uTime; uniform float uScale; uniform float uShow; varying vec3 vC;
      float h(float x) { return fract(sin(x * 91.17) * 43758.5453); }
      vec3 hue(float x) { return 0.5 + 0.5 * cos(6.28318 * (x + vec3(0.0, 0.33, 0.67))); }
      void main() {
        const float life = 3.6;
        const float rise = 0.8;
        float t0 = uTime + aMeta.x * life / 5.0 * 1.13;
        float id = floor(t0 / life) * 7.0 + aMeta.x * 3.1;
        float t = fract(t0 / life) * life - aMeta.z * 0.34;
        // 正面の奥の空、木立の上。月 (少し右) は避けて左右に散らす
        float side = mod(aMeta.x + floor(t0 / life), 2.0) * 2.0 - 1.0;
        vec3 at = vec3(side * (10.0 + h(id) * 34.0), 30.0 + h(id + 1.0) * 22.0, -175.0 - h(id + 2.0) * 25.0);
        float R = 12.0 + 8.0 * h(id + 3.0);
        float b = max(t - rise, 0.0);
        vec3 p = at + position * R * (1.0 - exp(-b * 2.4)) - vec3(0.0, b * b * 1.7, 0.0);
        float fade;
        if (t < rise) {
          p = at - vec3(0.0, (1.0 - t / rise) * 24.0, 0.0);
          fade = step(0.0, t) * step(aMeta.y, 0.05) * (1.0 - aMeta.z);
        } else fade = pow(max(1.0 - b / (life - rise), 0.0), 1.3) * (1.0 - aMeta.z) * (1.0 - aMeta.z);
        float twinkle = b > 1.3 ? 0.5 + 0.5 * sin(uTime * 31.0 + aMeta.y * 90.0) : 1.0;
        vec3 col = mix(hue(h(id + 4.0)), hue(h(id + 5.0) + 0.1), step(length(position), 0.7));
        vC = (mix(vec3(1.0, 0.85, 0.6), col, smoothstep(0.0, 0.3, b)) + 0.12) * fade * twinkle * uShow * 2.6;
        vec4 mv = viewMatrix * vec4(p, 1.0);
        gl_PointSize = (1.35 - 0.6 * aMeta.z) * uScale / -mv.z;
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vC;
      void main() {
        float r = length(gl_PointCoord * 2.0 - 1.0);
        if (r > 1.0 || vC.r + vC.g + vC.b < 0.004) discard;
        gl_FragColor = vec4(vC * (exp(-r * r * 6.0) * 0.6 + exp(-r * r * 40.0) * 1.6), 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  return NO_CULL(new THREE.Points(g, m));
}

/** 沖を舞うカモメ */
function gulls() {
  const one = [
    // 胴と尾、左右の羽 (折れ目あり)。w = 羽ばたきの効き
    [-0.06, 0, -0.34, 0], [0.06, 0, -0.34, 0], [0, 0.02, 0.42, 0],
    [0, 0.04, -0.16, 0], [0, 0.04, 0.14, 0], [0.55, 0.04, -0.12, 0.55],
    [0, 0.04, 0.14, 0], [0.52, 0.04, 0.10, 0.55], [0.55, 0.04, -0.12, 0.55],
    [0.55, 0.04, -0.12, 0.55], [0.52, 0.04, 0.10, 0.55], [1.15, 0.04, 0.14, 1.3],
  ];
  for (let i = 3; i < 12; i += 3) one.push(...[2, 1, 0].map((k) => { const v = one[i + k]; return [-v[0], v[1], v[2], v[3]]; }));
  const n = 9;
  const pos = [], wing = [], id = [];
  for (let i = 0; i < n; i++) for (const v of one) { pos.push(v[0], v[1], v[2]); wing.push(v[3], Math.abs(v[0]) > 0.9 ? 1 : 0); id.push(i); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('aWing', new THREE.Float32BufferAttribute(wing, 2));
  g.setAttribute('aId', new THREE.Float32BufferAttribute(id, 1));
  const m = new THREE.ShaderMaterial({
    uniforms: { ...uniforms, uShow: { value: 0 }, uScale: { value: 1 } }, transparent: true, side: THREE.DoubleSide,
    vertexShader: /* glsl */ `
      attribute vec2 aWing; attribute float aId; uniform float uTime; varying float vTip; varying float vY;
      void main() {
        float s = fract(aId * 0.377);
        float a = uTime * (0.16 + 0.1 * s) + aId * 2.1;
        float R = 9.0 + 9.0 * s;
        vec3 c = vec3(17.0 + 7.0 * sin(aId * 3.7), 8.5 + 5.0 * s + sin(uTime * 0.6 + aId) * 0.8, -48.0 - 9.0 * aId);
        vec3 p = position * 1.25;
        p.y += aWing.x * sin(uTime * (5.0 + 2.0 * s) + aId * 4.0) * 0.42 * (0.35 + 0.65 * smoothstep(-0.2, 0.6, sin(uTime * 0.5 + aId * 1.7)));
        float bank = 0.35;
        p.xy = mat2(cos(bank), -sin(bank), sin(bank), cos(bank)) * p.xy;
        float yaw = -a;
        p.xz = mat2(cos(yaw), -sin(yaw), sin(yaw), cos(yaw)) * p.xz;
        vec3 w = c + vec3(cos(a) * R, 0.0, sin(a) * R) + p;
        vTip = aWing.y; vY = p.y;
        gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying float vTip; varying float vY; uniform float uShow;
      void main() {
        gl_FragColor = vec4(mix(vec3(0.92, 0.94, 0.97), vec3(0.12, 0.13, 0.16), smoothstep(0.55, 0.9, vTip)), uShow);
        if (uShow < 0.01) discard;
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  return NO_CULL(new THREE.Mesh(g, m));
}

/** 世界 id → その世界で動く物。weight(id, 0..1) で濃さを変える */
export class Ambient {
  constructor(scene, low) {
    this.scene = scene;
    this.build(low);
  }

  build(low) {
    this.sets = { kyoto: [petals(low, { count: [30, 76], color: '#e8482c', gold: 0.62 })], paris: [petals(low, { count: [14, 36], color: '#ffe2b0', gold: 0.5 })], newyork: [petals(low, { count: [14, 34], color: '#ffd76a', gold: 0.7 })], cyber: [fireflies(low, '#58e8ff')], gotanda: [petals(low, { count: [34, 90], color: '#ffc3d6', gold: 1.01 })], beach: [gulls()], town: [petals(low, { color: '#f0a92e', gold: 0.5 })], festival: [fireworks(low), fireflies(low)], snow: [snowfall(low)] };
    for (const o of Object.values(this.sets).flat()) {
      o.renderOrder = 5;
      o.visible = false;
      this.scene.add(o);
    }
  }

  weight(id, w) {
    for (const o of this.sets[id]) {
      o.visible = w > 0.01;
      o.material.uniforms.uShow.value = w;
    }
  }

  /** 粒の大きさは画面の高さと画角で決まる */
  scale(pixels) {
    for (const o of Object.values(this.sets).flat()) o.material.uniforms.uScale.value = pixels;
  }

  dispose() {
    for (const o of Object.values(this.sets).flat()) {
      o.removeFromParent();
      o.geometry.dispose();
      o.material.dispose();
    }
  }
}
