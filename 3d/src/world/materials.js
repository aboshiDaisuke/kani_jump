// 世界を塗るシェーダー。材質はここで 1 回だけ作り、すべての景色・障害物・道具で使い回す。
//
//   solid   … 小物すべて (テクスチャ配列)
//   sign    … 小物のうち看板の面 (看板アトラス)。絵の抜けた所を捨てるので遅い。使う面だけ分けて、ほかの小物を速く描く
//   leaf    … 葉の板
//   ground  … 地面 (世界ごと)
//   decal   … 地面に置く透過の絵
//   glow    … 明かりのにじみ
//   sky / water
import * as THREE from 'three';
import { textures, layerNormals, groundNormals, layers, foliageCells, paintedAs } from './assets.js';
import { trailTexture, TRAIL_LENGTH } from './trail.js';
import { liteLight } from './lite.js';
import { skipUnlit, SKIP_CLEAR } from './thrift.js';

/** 世界の見た目が切り替わるときに動く値。全部の材質が同じ物を参照する */
export const uniforms = {
  uTime: { value: 0 },
  uDist: { value: 0 },
  uFog: { value: new THREE.Color() },
  uFogSun: { value: new THREE.Color() }, // 太陽の側の、もやの色
  uFogDensity: { value: 0.01 },
  uGlow: { value: 1 }, // 明かりのついた面の強さ
  uLocal: { value: 1 }, // ちょうちんなど、頂点に焼いた明かりの強さ
  uSunDir: { value: new THREE.Vector3(0, 1, 0) },
  uSunColor: { value: new THREE.Color() },
  uWind: { value: 1 },
  uWake: { value: 0 }, // みくちゃんが走る勢い。+ は向こうへ、- はこちらへ
  uSkyA: { value: null },
  uSkyB: { value: null },
  uSkyMix: { value: 0 },
  uSkyGain: { value: 1 },
  uSkyLow: { value: new THREE.Color(1, 1, 1) }, // 空の絵への掛け率。地平線のあたり
  uSkyTop: { value: new THREE.Color(1, 1, 1) }, // 同じく、頭の上
  uMoon: { value: 0 },
  uShade: { value: new THREE.Color() }, // 足もとの陰の色 (雪の上では青い)
};

// 遠くの物を空の色にとかす。トーンマッピングの前に混ぜるので、空との境目が出ない
const FOG_PARS = /* glsl */ `
uniform vec3 uFog;
uniform vec3 uFogSun;
uniform float uFogDensity;
uniform vec3 uSunDir;
varying vec3 vWorld;
vec3 applyHaze(vec3 c) {
  vec3 ray = vWorld - cameraPosition;
  float d = length(ray);
  float f = 1.0 - exp(-pow(d * uFogDensity, 1.7));
  f *= mix(1.0, 0.72, smoothstep(2.0, 26.0, vWorld.y));
  vec3 flatSun = normalize(vec3(uSunDir.x, 0.0, uSunDir.z) + 1e-4);
  float toSun = max(dot(ray / d, flatSun), 0.0);
  return mix(c, mix(uFog, uFogSun, toSun * toSun), f);
}`;

const NORMAL_PARS = /* glsl */ `
vec3 perturb(vec3 n, vec2 uv, vec2 nm, float k, float face) {
  vec3 q0 = dFdx(-vViewPosition), q1 = dFdy(-vViewPosition);
  vec2 s0 = dFdx(uv), s1 = dFdy(uv);
  vec3 q1p = cross(q1, n), q0p = cross(n, q0);
  vec3 t = q1p * s0.x + q0p * s1.x;
  vec3 b = q1p * s0.y + q0p * s1.y;
  float det = max(dot(t, t), dot(b, b));
  float inv = det == 0.0 ? 0.0 : inversesqrt(det);
  return normalize(t * inv * nm.x * k * face + b * inv * nm.y * k * face + n);
}`;

/**
 * 旗・のぼり・のれん・ちょうちんのゆれ。aLight.a に焼いた幅だけ動く (1 = 動かない)。
 * 位相は道のりと混ぜるので、景色が流れても同じ旗は同じゆれ方をし、つながった布は切れない
 */
const SWAY_PARS = /* glsl */ `
uniform float uTime; uniform float uDist; uniform float uWind; uniform float uWake;
vec3 swayBy; vec3 swayTilt; float swayCloth;
void sway(float code, vec3 p) {
  swayBy = vec3(0.0); swayTilt = vec3(0.0); swayCloth = 0.0;
  float k = floor((1.0 - code) * 255.0 + 0.5);
  if (k < 0.5) return;
  swayCloth = step(127.5, k);
  float amp = (k - 127.0 * swayCloth) / 254.0;
  vec4 w = vec4(p, 1.0);
  #ifdef USE_INSTANCING
    w = instanceMatrix * w;
  #endif
  w = modelMatrix * w;
  float along = uDist - w.z;
  float ph = w.x * 0.35 + along * 0.22;
  float gust = 0.55 + 0.45 * sin(uTime * 0.8 + ph * 0.4) * sin(uTime * 0.37 + ph * 0.21);
  // 走りぬけた後ろに巻く風。通った直後がいちばん強く、5m ほどで静まる
  float back = w.z * sign(uWake);
  float wake = abs(uWake) * smoothstep(-1.2, 0.8, back) * exp(-max(back, 0.0) * 0.22) * (1.0 - smoothstep(3.5, 9.0, abs(w.x))) * (1.0 - smoothstep(4.0, 9.0, w.y) * 0.6);
  float air = (0.5 + uWind) * gust * 1.6;
  if (swayCloth > 0.5) {
    float a = w.y * 3.4 + w.x * 2.6 + along * 2.2; // 布の上を走る波
    float s = sin(uTime * 5.2 + a) * 0.62 + sin(uTime * 8.3 + a * 1.7) * 0.26 + 0.35;
    float c = cos(uTime * 5.2 + a) * 0.62 + cos(uTime * 8.3 + a * 1.7) * 0.44;
    float f = sin(uTime * 17.0 + a * 1.3) * 0.5;
    float m = amp * (air * 0.9 + wake * 0.7);
    vec2 to = vec2(0.45, 0.9);
    swayBy.xz = to * (s * m + f * amp * wake * 0.7) + vec2(sign(w.x) * 0.9, -sign(uWake)) * amp * wake * 1.3;
    swayBy.y = length(swayBy.xz) * 0.22;
    swayTilt = vec3(2.6, 3.4, 2.2) * c * m * 1.6;
  } else {
    vec2 s = vec2(sin(uTime * 2.1 + ph * 2.0), 0.7 * sin(uTime * 1.7 + ph * 2.9)) * air;
    s *= 0.62;
    s += vec2(sign(w.x) * 0.7 + 0.6 * sin(uTime * 7.0 + ph), -sign(uWake) * 0.8 + 0.45 * sin(uTime * 6.1 + ph)) * wake;
    swayBy.xz = s * amp;
    swayBy.y = dot(s, s) * amp * 0.12;
  }
}`;

const world = (shader) => {
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', '#include <common>\nvarying vec3 vWorld;')
    .replace('#include <project_vertex>', /* glsl */ `#include <project_vertex>
      vec4 hazePos = vec4(transformed, 1.0);
      #ifdef USE_INSTANCING
        hazePos = instanceMatrix * hazePos;
      #endif
      vWorld = (modelMatrix * hazePos).xyz;`);
  shader.fragmentShader = shader.fragmentShader
    .replace('#include <common>', `#include <common>\n${FOG_PARS}`)
    .replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.rgb = applyHaze(gl_FragColor.rgb);');
};

function patch(material, key, edit) {
  material.fog = false;
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    world(shader);
    edit(shader);
    skipUnlit(shader);
    if (tier === 'lite') liteLight(shader);
  };
  material.customProgramCacheKey = () => `kani-${key}-${tier}`;
  return material;
}

let made = null;
let tier = 'high'; // いまの画質の段。'high' | 'low' | 'lite'

export function materials() {
  if (made) return made;
  const tex = textures();
  const signLayer = '254.5';

  const makeSolid = (signs) => patch(new THREE.MeshStandardMaterial({ roughness: 1, metalness: 1 }), signs ? 'sign' : 'solid', (sh) => {
    sh.uniforms.uLayers = { value: tex.layersC };
    if (tier === 'high') sh.uniforms.uLayersN = { value: layerNormals() };
    sh.uniforms.uSigns = { value: tex.signs };
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
        attribute vec2 aUv; attribute vec4 aTint; attribute vec4 aSurf; attribute vec4 aLight;
        varying vec2 vUvM; varying vec4 vTint; varying vec3 vLocal; flat varying vec4 vSurf; varying float vCloth;
        ${SWAY_PARS}`)
      .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>
        sway(aLight.a, position); vCloth = swayCloth;
        objectNormal = normalize(objectNormal - dot(objectNormal, vec3(0.45, 0.0, 0.9)) * swayTilt);`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        transformed += swayBy;
        vUvM = aUv / 1024.0; vTint = vec4(aTint.rgb * aTint.rgb, aTint.a);
        vSurf = vec4(aSurf.x, aSurf.yzw / 255.0); vLocal = aLight.rgb * aLight.rgb;`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform highp sampler2DArray uLayers; uniform highp sampler2DArray uLayersN; uniform sampler2D uSigns;
        uniform float uGlow; uniform float uLocal; uniform vec3 uSunColor;
        varying vec2 vUvM; varying vec4 vTint; varying vec3 vLocal; flat varying vec4 vSurf; varying float vCloth;`)
      .replace('#include <normal_pars_fragment>', `#include <normal_pars_fragment>\n${NORMAL_PARS}`)
      .replace('#include <map_fragment>', /* glsl */ `
        vec2 gx = dFdx(vUvM), gy = dFdy(vUvM);
        bool sign_ = ${signs ? `vSurf.x > ${signLayer}` : 'false'};
        // 枝分かれの外で読めば、かたむきを渡さない速い読み方で同じ色になる (看板の点はわずかなので、むだに読んでよい)
        vec3 cloth_ = texture(uLayers, vec3(vUvM, vSurf.x)).rgb;
        vec3 nr = vec3(0.5, 0.5, 0.5);
        #ifndef LOWQ
        vec3 bump_ = texture(uLayersN, vec3(vUvM, vSurf.x)).rgb;
        #endif
        ${signs ? `if (sign_) {
          vec4 s = textureGrad(uSigns, vUvM / 32.0, gx / 32.0, gy / 32.0);
          if (s.a < 0.4) discard;
          diffuseColor.rgb = s.rgb * vTint.rgb;
        } else` : ''} {
          diffuseColor.rgb = cloth_ * vTint.rgb;
          #ifndef LOWQ
          nr = bump_;
          #endif
        }
        float ao = vTint.a;
        diffuseColor.rgb *= mix(0.72, 1.0, ao);`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp(vSurf.y * mix(1.0, nr.z * 2.0, 0.55), 0.05, 1.0);')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vSurf.z;')
      .replace('#include <normal_fragment_maps>', `
        #ifndef LOWQ
        if (!sign_) normal = perturb(normal, vUvM, nr.xy * 2.0 - 1.0, 0.9, 1.0);
        #endif`)
      .replace('#include <emissivemap_fragment>', `
        totalEmissiveRadiance += diffuseColor.rgb * (vSurf.w * uGlow + vLocal * uLocal * mix(0.5, 1.0, ao));
        // 布は薄いので、裏から日が当たると色が透けて明るくなる
        if (vCloth > 0.5) totalEmissiveRadiance += diffuseColor.rgb * uSunColor * max(-dot(normal, normalize((viewMatrix * vec4(uSunDir, 0.0)).xyz)), 0.0) * 0.16;`)
      .replace('#include <aomap_fragment>', `
        reflectedLight.indirectDiffuse *= ao;
        reflectedLight.indirectSpecular *= ao * ao;
        reflectedLight.directSpecular *= smoothstep(0.1, 0.7, ao);`);
  });

  const solid = makeSolid(false);
  const sign = makeSolid(true);

  const leaf = patch(new THREE.MeshStandardMaterial({
    map: tex.foliage, roughness: 1, metalness: 0, side: THREE.DoubleSide, alphaTest: 0.42, alphaToCoverage: true,
  }), 'leaf', (sh) => {
    sh.vertexShader = leafVertex(sh.vertexShader);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 aLight; varying vec3 vTint; varying vec3 vLocal;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvTint = aTint.rgb * aTint.rgb; vLocal = aLight.rgb * aLight.rgb;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vTint; varying vec3 vLocal; uniform float uLocal; uniform vec3 uSunColor;')
      .replace('#include <map_fragment>', /* glsl */ `#include <map_fragment>
        vec2 px = vMapUv * ${foliageCells.size}.0;
        vec2 px1 = dFdx(px), px2 = dFdy(px);
        float lod = max(0.0, 0.5 * log2(max(dot(px1, px1), dot(px2, px2))));
        diffuseColor.a *= 1.0 + lod * 0.32; // 縮小しても葉がやせて消えないように
        // 真横から見た板は、縦じまに見えるので消す
        vec3 plate_ = normalize(cross(dFdx(vViewPosition), dFdy(vViewPosition)));
        // 立った板 (木) は交差した相手の板が見えているので、早めに消してよい
        float stand_ = step(abs(dot(plate_, viewMatrix[1].xyz)), 0.2);
        diffuseColor.a *= smoothstep(0.10 + stand_ * 0.18, 0.38 + stand_ * 0.24, abs(dot(plate_, normalize(vViewPosition))));
        diffuseColor.rgb *= vTint;`)
      // 葉の板は丸い木の一部なので、裏から見ても法線を裏返さない
      .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;')
      .replace('#include <emissivemap_fragment>', `
        vec3 toSun = normalize((viewMatrix * vec4(uSunDir, 0.0)).xyz);
        float through = pow(max(dot(normalize(vViewPosition), -toSun), 0.0), 3.0) * 0.55 + max(-dot(normal, toSun), 0.0) * 0.16;
        totalEmissiveRadiance += diffuseColor.rgb * (uSunColor * through * 0.32 + vLocal * uLocal);`);
  });
  const leafDepth = new THREE.MeshDepthMaterial({ map: tex.foliage, alphaTest: 0.42, side: THREE.DoubleSide });
  leafDepth.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = leafVertex(sh.vertexShader);
  };

  const solidDepth = new THREE.MeshDepthMaterial();
  solidDepth.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>\nattribute vec4 aLight;\n${SWAY_PARS}`)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nsway(aLight.a, position); transformed += swayBy;');
  };

  const makeDecal = () => patch(new THREE.MeshStandardMaterial({
    map: tex.decals, roughness: 0.92, metalness: 0, transparent: true, depthWrite: false,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4,
  }), 'decal', (sh) => {
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 aTint; attribute vec4 aLight; varying vec4 vTint; varying vec3 vLocal;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvTint = vec4(aTint.rgb * aTint.rgb, aTint.a); vLocal = aLight.rgb * aLight.rgb;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec4 vTint; varying vec3 vLocal; uniform float uLocal; uniform vec3 uShade;')
      .replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor *= vTint;\ndiffuseColor.rgb += uShade * (1.0 - step(0.004, dot(diffuseColor.rgb, vec3(1.0))));\n' + SKIP_CLEAR)
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += diffuseColor.rgb * vLocal * uLocal;');
  });

  const decal = makeDecal();

  const makeGlow = () => new THREE.ShaderMaterial({
    uniforms: { ...uniforms },
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: /* glsl */ `
      attribute vec4 aTint; attribute vec3 aCorner; varying vec2 vC; varying vec3 vCol; uniform float uGlow; uniform float uFogDensity;
      void main() {
        vec4 lp = vec4(position, 1.0);
        #ifdef USE_INSTANCING
          lp = instanceMatrix * lp;
        #endif
        vec4 mv = modelViewMatrix * lp;
        mv.xy += aCorner.xy * aCorner.z;
        mv.z += aCorner.z * 0.35;
        vC = aCorner.xy * 0.5 + 0.5;
        float d = length(mv.xyz);
        vCol = aTint.rgb * aTint.rgb * uGlow * exp(-pow(d * uFogDensity, 1.7)) * smoothstep(0.6, 3.0, d);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vC; varying vec3 vCol;
      void main() {
        float r = length(vC * 2.0 - 1.0);
        if (r > 1.0) discard;
        float a = (1.0 - r) * (1.0 - r);
        gl_FragColor = vec4(vCol * (a * a * 0.72 + a * 0.15), 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });

  const glow = makeGlow();

  // まとめ描き (batch.js) の物は別の材質にする。同じ材質で 1 個ずつとまとめ描きを行き来すると、そのたびに three.js がシェーダーを選び直す
  const many = { solid: makeSolid(false), sign: makeSolid(true), decal: makeDecal(), glow: makeGlow() };

  made = { solid, sign, solidDepth, leaf, leafDepth, decal, glow, many, ground: {}, sky: skyMaterial(), water: waterMaterial(tex) };
  for (const w of ['beach', 'town', 'festival', 'snow']) made.ground[w] = groundMaterial(tex, w);
  made.ground.gotanda = made.ground.town; // 道と歩道の絵は同じ
  for (const w of ['kyoto', 'paris', 'newyork', 'cyber']) made.ground[w] = groundMaterial(tex, w);
  return made;
}

const leafVertex = (v) => v
  .replace('#include <common>', '#include <common>\nattribute vec4 aTint; uniform float uTime; uniform float uDist; uniform float uWind;')
  .replace('#include <begin_vertex>', /* glsl */ `#include <begin_vertex>
    {
      // 道のりを混ぜた位相。景色が流れても、同じ木は同じ揺れ方をする
      vec4 w0 = modelMatrix * vec4(position, 1.0);
      float ph = w0.x * 0.35 + (uDist - w0.z) * 0.22;
      float gust = 0.6 + 0.4 * sin(uTime * 0.7 + ph * 0.3);
      vec2 sway = vec2(sin(uTime * 1.9 + ph), 0.6 * sin(uTime * 1.4 + ph * 1.7)) * gust;
      sway += 0.25 * vec2(sin(uTime * 5.3 + position.x * 3.0), sin(uTime * 4.7 + position.y * 3.0));
      transformed.xz += sway * aTint.a * uWind * 0.13;
      transformed.y += sway.x * aTint.a * uWind * 0.05;
    }`);

// --- 地面 --------------------------------------------------------------------

/** 波打ちぎわ。x = 岸の線、t に合わせて寄せては返す。地面と海の両方が使う */
const SHORE = /* glsl */ `
float shoreLine(float p) { return 7.4 + 0.9 * sin(p * 0.2094395) + 0.5 * sin(p * 0.4188790 + 1.7); }
/** 砂浜の高さ。海へ向かってゆるく下る (chunks の地面と同じ式) */
float sandY(float x) { return -0.07 * max(0.0, x - 4.4); }
float runUp(float p, float t) {
  float a = sin(t * 0.62 + p * 0.2094395 * 0.5) * 0.5 + 0.5;
  float b = sin(t * 0.62 * 1.37 + p * 0.4188790 + 2.0) * 0.5 + 0.5;
  return pow(a, 1.6) * 1.5 + b * 0.55;
}`;

/** 足あと。両わきに並ぶ小さなくぼみ (すべった所は浅い みぞ)。押されて低くなった深さを返す */
const PRINTS = /* glsl */ `
uniform sampler2D uTrail;
float prints(vec2 q, float slide) {
  float side = sign(q.x);
  q.x = abs(q.x);
  float h = 0.0;
  for (int i = 0; i < 2; i++) {
    float f = float(i);
    float row = (q.y / 0.56 + side * 0.25 + f * 0.36);
    float id = floor(row);
    float off = (fract(sin(id * 12.99 + side * 4.1 + f * 7.7) * 43758.5) - 0.5) * 0.07;
    vec2 c = vec2(q.x - 0.34 - 0.25 * f - off, (fract(row) - 0.5) * 0.56);
    h = max(h, 1.0 - smoothstep(0.035, 0.135, length(c * vec2(1.0, 0.72))));
  }
  float groove = (1.0 - smoothstep(0.42, 0.80, q.x)) * (0.55 + 0.12 * sin(q.x * 38.0));
  return mix(h, groove, slide);
}
/** xy = 地面のかたむき、z = 深さ */
vec3 tracks(vec3 at, float p, float far) {
  if (far > 30.0) return vec3(0.0);
  vec2 t = texture(uTrail, vec2(p / ${TRAIL_LENGTH.toFixed(1)}, 0.5)).rg;
  vec2 q = vec2(at.x - t.x, p);
  if (t.y < 0.02 || abs(q.x) > 0.95) return vec3(0.0);
  float slide = clamp(t.y - 1.0, 0.0, 1.0);
  float k = min(t.y, 1.0) * (1.0 - smoothstep(16.0, 30.0, far));
  float h = prints(q, slide);
  float e = 0.035;
  return vec3(prints(q + vec2(e, 0.0), slide) - h, prints(q + vec2(0.0, e), slide) - h, h) * k;
}`;

/**
 * 打ち水をした石だたみに、両わきのちょうちんの列が映る。
 * ちょうちんは x = ±4.62、高さ約 3.4m に 1.5m おきに並んでいる (layout/festival.js) ので、反射した線がその面のどこを通るかで明るさが決まる
 */
const LANTERNS = /* glsl */ `
vec3 lanternRow(vec3 at, float p, vec3 r, float side) {
  float t = (side * 4.62 - at.x) / r.x;
  if (t <= 0.0) return vec3(0.0);
  vec2 hit = vec2(at.y + r.y * t, p - r.z * t);
  float n = floor(hit.y / 1.5);
  float along = (fract(hit.y / 1.5) - 0.5) * 1.5;
  float blur = 0.20 + t * 0.045;
  float a = (hit.x - 3.32) / (0.34 + t * 0.16);
  float b = along / blur;
  vec3 tint = mix(vec3(1.0, 0.30, 0.09), vec3(1.0, 0.68, 0.34), mod(n, 2.0));
  return tint * exp(-a * a - b * b) * (0.24 / blur) / (1.0 + t * 0.06);
}`;

/**
 * 光る格子の床。vMix = (床の明るさ, 線の色 0 水色 〜 1 桃色, 基板の模様, 1 = 床 / 0 = データの川)。
 * 道には車線の線、線の上には奥へ走る光の粒。模様はどれも 30m でつながる
 */
const CYBER_FLOOR = /* glsl */ `{
  float gone = length(vWorld - cameraPosition);
  float ax = abs(vP.x);
  float road = 1.0 - step(3.99, ax);
  float calm = 1.0 - smoothstep(14.0, 70.0, gone);
  vec3 tone = mix(vec3(0.05, 0.66, 1.0), vec3(1.0, 0.16, 0.74), vMix.y);
  vec2 px_ = fwidth(vP);
  vec3 shine = vec3(0.0);
  if (vMix.w > 0.5) {
    vec2 cell = vP / mix(0.6, 1.2, road);
    vec2 wide = fwidth(cell);
    vec2 line = 1.0 - smoothstep(vec2(0.0), wide * 1.3 + 0.012, abs(fract(cell - 0.5) - 0.5));
    line *= 1.0 - smoothstep(0.12, 0.5, wide); // 遠くで細かくなりすぎた線は消す
    float grid = max(line.x, line.y) * (0.25 + 0.75 * calm) * (1.0 - vMix.z);
    float lane = floor(vP.x / 1.2 + 0.5);
    float dice = fract(sin(lane * 78.233) * 43758.5453);
    float beam = fract(vP.y / 30.0 - uTime * 0.42 + fract(sin(lane * 12.9898) * 43758.5453));
    float pulse = line.x * pow(1.0 - beam, 16.0) * step(0.35, dice) * road;
    shine += tone * (grid * mix(0.10, 0.20, road) + pulse * 1.3);
    // 車線の区切りと、道のふち
    float dash = (1.0 - smoothstep(0.045, 0.045 + px_.x * 1.2, abs(ax - 1.2))) * (1.0 - smoothstep(1.2, 1.2 + px_.y, abs(mod(vP.y, 5.0) - 2.5)));
    float rim = 1.0 - smoothstep(0.075, 0.075 + px_.x * 1.2, abs(ax - 3.68));
    shine += vec3(0.75, 0.88, 1.0) * dash * 0.62 + vec3(0.10, 0.80, 1.0) * rim * 1.1;
    // 基板の金色の線。所々でななめに折れて、丸い点がつく
    if (vMix.z > 0.5) {
      float bend = clamp(abs(mod(vP.y, 15.0) - 7.5) - 3.4, 0.0, 0.8);
      float q = (ax + bend) / 0.4;
      float id = floor(q);
      float keep = step(0.42, fract(sin(id * 41.3) * 9181.7));
      float w_ = fwidth(q);
      float trace = (1.0 - smoothstep(0.13, 0.13 + w_ * 1.4, abs(fract(q) - 0.5))) * keep;
      float along = mod(vP.y + id * 1.7, 5.0) - 2.5;
      float r_ = length(vec2((fract(q) - 0.5) * 0.4, along));
      float via = (1.0 - smoothstep(0.13, 0.13 + px_.y, r_)) * smoothstep(0.05, 0.06, r_);
      float run = pow(1.0 - fract(vP.y / 15.0 - uTime * 0.5 + id * 0.37), 14.0);
      shine += (vec3(1.0, 0.50, 0.07) * (trace * 0.50 + via * 0.9 * keep) + vec3(0.6, 1.0, 0.7) * trace * run) * (0.3 + 0.7 * calm);
    }
  } else { // データの川: 光の帯と 0・1 の粒が、横へ流れる
    float row = floor(vP.y / 0.5);
    vec3 h = fract(sin(vec3(row, row + 7.3, row + 3.1) * vec3(12.9898, 78.233, 39.425)) * 43758.5453);
    float s = vP.x / (3.0 + 5.0 * h.x) - uTime * (0.28 + 0.5 * h.y) + h.z * 9.0;
    float bar = smoothstep(0.25, 0.9, fract(s)) * (1.0 - smoothstep(0.94, 0.98, fract(s)));
    float thin = 1.0 - smoothstep(0.24, 0.40, abs(fract(vP.y / 0.5) - 0.5));
    float swell = 0.5 + 0.5 * sin(vP.y * 1.3 + vP.x * 0.35 - uTime * 1.6);
    vec3 hue = mix(vec3(0.04, 0.62, 1.0), h.y > 0.7 ? vec3(1.0, 0.24, 0.80) : vec3(0.42, 0.30, 1.0), step(0.5, h.x));
    shine += vec3(0.015, 0.10, 0.34) * (0.8 + 0.7 * swell) + hue * bar * thin * 0.85;
  }
  totalEmissiveRadiance += shine * uGlow * 0.62;
}`;

/** ニューヨークの、雨あがりの道。両わきのネオンが、ぬれた所に縦の光のすじで映る */
const NEON = /* glsl */ `
vec3 neonRow(vec3 at, float p, vec3 r, float side) {
  float t = (side * 7.0 - at.x) / r.x;
  if (t <= 0.0) return vec3(0.0);
  float y = at.y + r.y * t;
  float q = (p - r.z * t) / 3.0;
  float n = mod(floor(q) + side, 5.0);
  float along = (fract(q) - 0.5) * 3.0;
  float a = (y - 4.0) / (3.2 + t * 0.12);
  vec3 tint = n < 1.0 ? vec3(1.0, 0.16, 0.50) : n < 2.0 ? vec3(1.0, 0.66, 0.22) : n < 3.0 ? vec3(0.12, 0.62, 1.0) : n < 4.0 ? vec3(1.0, 0.42, 0.24) : vec3(0.20, 0.90, 0.82);
  return tint * exp(-a * a - along * along / (0.5 + t * 0.02)) / (1.0 + t * 0.03);
}`;

function groundMaterial(tex, id) {
  const soft = id === 'beach' || id === 'snow'; // 足あとがつく地面
  const snow = id === 'snow';
  const wetStone = id === 'festival';
  const m = layers.ground[paintedAs(id)].map((k) => 30 / Math.round(30 / k)); // チャンク (30m) の継ぎ目で模様がつながるように丸める
  const beach = id === 'beach';
  const gain = { beach: 1.06, town: 1.7, festival: 1.25, snow: 1, kyoto: 1.42, paris: 1.7, newyork: 1.5, cyber: 1 }[id]; // 写真の明るさをゲームの見た目に合わせる
  return patch(new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 }), `ground-${id}`, (sh) => {
    sh.uniforms.uMapC = { value: tex.groundC[id] };
    if (tier === 'high') sh.uniforms.uMapN = { value: groundNormals(id) };
    sh.uniforms.uTrail = { value: trailTexture };
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 aMix; attribute vec4 aLight; varying vec4 vMix; varying vec3 vLocal; varying vec2 vP;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvMix = aMix; vLocal = aLight.rgb * aLight.rgb; vP = vec2(position.x, -position.z);');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform highp sampler2DArray uMapC; uniform highp sampler2DArray uMapN; uniform float uLocal; uniform float uTime; uniform float uDist;
        varying vec4 vMix; varying vec3 vLocal; varying vec2 vP;
        vec3 colr; vec3 nrmr;
        void lay(float i, float k, float w, vec2 dx, vec2 dy) {
          if (w < 0.004) return;
          vec2 uv = vP / k;
          colr += textureGrad(uMapC, vec3(uv, i), dx / k, dy / k).rgb * w;
          #ifndef LOWQ
          nrmr += textureGrad(uMapN, vec3(uv, i), dx / k, dy / k).rgb * w;
          #endif
        }
        uniform vec3 uSunColor;
        ${beach ? SHORE : ''}
        ${soft ? PRINTS : ''}
        ${wetStone ? LANTERNS : ''}
        ${id === 'newyork' ? NEON : ''}
        ${id === 'cyber' ? 'uniform float uGlow;' : ''}`)
      .replace('#include <normal_pars_fragment>', `#include <normal_pars_fragment>\n${NORMAL_PARS}`)
      .replace('#include <map_fragment>', /* glsl */ `
        colr = vec3(0.0); nrmr = vec3(0.0);
        vec2 dx = dFdx(vP), dy = dFdy(vP);
        // 層の濃淡で境目をほぐす
        float n0 = texture(uMapC, vec3(vP / 15.0, 0.0)).g;
        float n1 = texture(uMapC, vec3(vP.yx / 6.0 + 0.37, 1.0)).g;
        vec2 w = clamp((vMix.xy - 0.5) * 2.4 + 0.5 + (n1 - 0.55) * 1.6 * step(0.02, vMix.xy) * step(vMix.xy, vec2(0.98)), 0.0, 1.0);
        float w0 = max(0.0, 1.0 - w.x - w.y);
        float sum = w0 + w.x + w.y;
        lay(0.0, ${m[0].toFixed(4)}, w0 / sum, dx, dy);
        ${paintedAs(id) === 'town' ? /* glsl */ `{ // ひび割れが 4m ごとに同じ並びで見えないよう、所々ぼかして消す
          vec3 plain_ = textureGrad(uMapC, vec3(vP / 4.0, 0.0), dx * 0.25 + vec2(0.05, 0.0), dy * 0.25 + vec2(0.0, 0.05)).rgb;
          float keep = smoothstep(0.42, 0.62, n1 * 0.6 + texture(uMapC, vec3(vP / 37.0 + 0.2, 1.0)).g * 0.4);
          colr = mix(plain_ * w0 / sum, colr, 0.25 + 0.6 * keep);
        }` : ''}
        lay(1.0, ${m[1].toFixed(4)}, w.x / sum, dx, dy);
        lay(2.0, ${m[2].toFixed(4)}, w.y / sum, dx, dy);
        #ifdef LOWQ
        nrmr = vec3(0.5, 0.5, 0.8);
        #endif
        colr *= ${gain.toFixed(2)} * (0.82 + 0.36 * smoothstep(0.3, 0.9, n0));
        float wet = vMix.z;
        ${beach ? /* glsl */ `
        float p = vP.y;
        float inland = shoreLine(p) - vP.x;
        float reach = 0.4 + runUp(p, uTime);
        float film = 1.0 - smoothstep(reach - 0.15, reach + 0.1, inland);
        float damp = 1.0 - smoothstep(2.0, 3.3 + n1, inland);
        wet = max(wet, max(damp * 0.82, film));` : ''}
        ${beach ? 'colr = mix(colr, vec3(dot(colr, vec3(0.3, 0.5, 0.2))) * vec3(1.10, 1.06, 1.0), 0.35);' : ''}
        float far_ = length(vWorld - cameraPosition);
        ${id === 'newyork' ? 'float pool = smoothstep(0.34, 0.56, n0 * 0.5 + n1 * 0.5); wet *= 0.35 + 1.1 * pool;' : ''}
        ${snow ? `// 写真の細かい影を弱めて、砂利ではなく ふわっと積もった雪に見せる
        colr = mix(colr, vec3(0.80, 0.85, 0.94) * (0.86 + 0.20 * n0), (0.55 * (w0 + w.x) + 0.42 * w.y) / sum);` : ''}
        ${soft ? `vec3 track = tracks(vWorld, uDist - vWorld.z, far_);
        colr *= mix(vec3(1.0), ${snow ? 'vec3(0.56, 0.68, 0.90)' : 'vec3(0.62, 0.56, 0.50)'}, track.z);` : ''}
        ${wetStone ? `// 打ち水のあと。所々だけ濃く濡れている
        float splash = smoothstep(0.30, 0.52, n0 * 0.55 + n1 * 0.45) * (1.0 - smoothstep(4.0, 5.2, abs(vP.x)));
        wet = max(wet, 0.10 + splash * 0.55);` : ''}
        ${id === 'cyber' ? 'colr = mix(mix(vec3(0.050, 0.060, 0.190), vec3(0.10, 0.12, 0.30), vMix.x), vec3(0.02, 0.17, 0.17), vMix.z) * (0.9 + 0.2 * n0); wet = 0.5;' : ''}
        ${id === 'paris' ? /* glsl */ `{ // 道は四角い石だたみ、歩道は大きな敷石、公園はしばふ
          float near_ = 1.0 - smoothstep(16.0, 52.0, far_), ax_ = abs(vP.x), grain = dot(textureGrad(uMapC, vec3(vP / 1.5, 0.0), dx / 1.5, dy / 1.5).rgb, vec3(1.0));
          vec2 size_ = ax_ < 4.0 ? vec2(0.32, 0.1875) : vec2(1.1, 0.75);
          vec2 q_ = vP / size_; q_.x += 0.5 * mod(floor(q_.y), 2.0);
          vec2 e_ = (0.5 - abs(fract(q_) - 0.5)) * size_;
          float seam_ = (1.0 - smoothstep(0.006, ax_ < 4.0 ? 0.034 : 0.02, min(e_.x, e_.y))) * near_;
          float tone_ = fract(sin(dot(mod(floor(q_), 160.0), vec2(12.98, 78.23))) * 43758.5);
          vec3 stone_ = ax_ < 4.0 ? mix(vec3(0.225, 0.215, 0.235), vec3(0.33, 0.30, 0.30), tone_) : vec3(0.56, 0.50, 0.43) * (0.92 + 0.16 * tone_);
          stone_ *= (0.72 + 0.62 * grain) * (0.85 + 0.3 * n0) * (1.0 - seam_ * (ax_ < 4.0 ? 0.55 : 0.4));
          vec3 lawn_ = mix(vec3(0.10, 0.20, 0.035), vec3(0.24, 0.34, 0.08), n1 * 0.6 + tone_ * 0.1) * (0.55 + grain);
          colr = mix(stone_, lawn_, smoothstep(0.35, 0.6, w.x / sum)); }` : ''}
        diffuseColor.rgb = colr * mix(vec3(1.0), ${beach ? 'vec3(0.62, 0.55, 0.47)' : wetStone ? 'vec3(0.74, 0.72, 0.74)' : 'vec3(0.5)'}, wet) * vMix.w;`)
      .replace('#include <roughnessmap_fragment>', `float roughnessFactor = mix(clamp(nrmr.z * 1.05, 0.25, 1.0), ${beach ? '0.22' : '0.16'}, wet * 0.85);`)
      .replace('#include <normal_fragment_maps>', `
        #ifndef LOWQ
        normal = perturb(normal, vP, nrmr.xy * 2.0 - 1.0, (1.0 - wet * 0.8) * ${snow ? '0.5' : '1.0'}, 1.0);
        #endif
        ${soft ? 'normal = normalize(normal + (viewMatrix * vec4(track.x * 1.1, 0.0, -track.y * 1.1, 0.0)).xyz);' : ''}`)
      .replace('#include <emissivemap_fragment>', `totalEmissiveRadiance += diffuseColor.rgb * vLocal * uLocal;
        ${id === 'cyber' ? CYBER_FLOOR : ''}
        ${snow ? /* glsl */ `
        #ifndef LOWQ
        if (far_ < 15.0) { // 雪の結晶のきらめき。見る向きが変わると、別の粒が光る
          vec2 g = vP * 17.0;
          vec2 cell = floor(g);
          vec3 h = fract(sin(vec3(dot(cell, vec2(127.1, 311.7)), dot(cell, vec2(269.5, 183.3)), dot(cell, vec2(419.2, 371.9)))) * 43758.5453);
          vec3 ray = normalize(vWorld - cameraPosition);
          float turn = fract(h.z * 7.0 + dot(ray, h * 5.0 + 2.0));
          float on = smoothstep(0.93, 1.0, 1.0 - abs(turn - 0.5) * 2.0) * step(0.62, h.x);
          float px = max(fwidth(g.x), fwidth(g.y));
          float dotR = 0.16 + px * 0.5;
          float spark = (1.0 - smoothstep(dotR * 0.4, dotR, length(fract(g) - 0.3 - h.xy * 0.4))) * on / (1.0 + px * px * 3.0);
          totalEmissiveRadiance += uSunColor * spark * 0.9 * (1.0 - smoothstep(8.0, 15.0, far_));
        }
        #endif` : ''}
        ${id === 'newyork' ? /* glsl */ `if (wet > 0.01) {
          vec3 up = normalize((vec4(normal, 0.0) * viewMatrix).xyz);
          up = normalize(vec3(up.x * 0.25, 1.0, up.z * 0.25));
          vec3 ray = normalize(vWorld - cameraPosition);
          vec3 r = reflect(ray, up);
          float fres = 0.16 + 0.84 * pow(1.0 - max(dot(-ray, up), 0.0), 3.0);
          totalEmissiveRadiance += (neonRow(vWorld, vP.y, r, -1.0) + neonRow(vWorld, vP.y, r, 1.0)) * fres * wet * uLocal * 0.55 * vMix.w;
        }` : ''}
        ${wetStone ? /* glsl */ `
        {
          vec3 up = normalize((vec4(normal, 0.0) * viewMatrix).xyz);
          up = normalize(vec3(up.x * 0.22, 1.0, up.z * 0.22));
          vec3 ray = normalize(vWorld - cameraPosition);
          vec3 r = reflect(ray, up);
          float p_ = uDist - vWorld.z;
          float fres = 0.10 + 0.90 * pow(1.0 - max(dot(-ray, up), 0.0), 3.0);
          vec3 lit = lanternRow(vWorld, p_, r, -1.0) + lanternRow(vWorld, p_, r, 1.0);
          totalEmissiveRadiance += lit * fres * (0.22 + 0.78 * splash) * uLocal * 1.5 * vMix.w;
        }` : ''}`)
      .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= vMix.w; reflectedLight.indirectSpecular *= 0.4 + 0.6 * wet;');
  });
}

// --- 空 ----------------------------------------------------------------------

// build/pack_sky.py と同じ、正面と地平線を大きく取ったパノラマの引き方
const SKY_UV = /* glsl */ `
float skyWarp(float x, float k) { return x * (1.0 + k) / (1.0 + k * x); }
vec2 skyUV(vec3 d) {
  float az = atan(d.x, -d.z) / 3.14159265;
  float el = asin(clamp(d.y, 0.0, 1.0)) / 1.57079633;
  return vec2(0.5 + 0.5 * sign(az) * skyWarp(abs(az), 3.0), skyWarp(el, 1.5));
}`;

// 月は絵の中だと粗いので、同じ位置に円を描き直す
const MOON = /* glsl */ `
float moonHash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float moonNoise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(moonHash(i), moonHash(i + vec2(1.0, 0.0)), f.x), mix(moonHash(i + vec2(0.0, 1.0)), moonHash(i + 1.0), f.x), f.y);
}
vec3 moon(vec3 c, vec3 d) {
  if (uMoon < 0.001) return c;
  const vec3 m = vec3(0.12738, 0.21814, -0.96757);
  float a = acos(clamp(dot(d, m), -1.0, 1.0));
  if (a > 0.5) return c;
  vec3 r = normalize(cross(m, vec3(0.0, 1.0, 0.0)));
  vec2 q = vec2(dot(d, r), dot(d, cross(r, m))) / 0.036;
  float mare = moonNoise(q * 1.5 + 4.0) * 0.6 + moonNoise(q * 3.3 + 9.0) * 0.4;
  vec3 face = mix(vec3(1.0, 0.93, 0.76), vec3(0.72, 0.62, 0.48), smoothstep(0.48, 0.72, mare)) * 1.25;
  c = mix(c, face, (1.0 - smoothstep(0.0350, 0.0372, a)) * uMoon);
  c += vec3(0.30, 0.27, 0.24) * exp(-max(a - 0.036, 0.0) * 16.0) * step(0.036, a) * 0.55 * uMoon;
  return c;
}`;

export function skyMaterial(env = false) {
  const own = env ? { uSkyA: { value: null }, uSkyB: { value: null }, uSkyMix: { value: 0 }, uFog: { value: new THREE.Color() }, uSkyGain: { value: 1 }, uSkyLow: { value: new THREE.Color(1, 1, 1) }, uSkyTop: { value: new THREE.Color(1, 1, 1) }, uMoon: { value: 0 } } : uniforms;
  return new THREE.ShaderMaterial({
    uniforms: { ...own, uGround: { value: new THREE.Color() } },
    side: THREE.BackSide, depthWrite: false, depthTest: !env,
    vertexShader: /* glsl */ `
      varying vec3 vDir;
      void main() {
        vDir = position;
        vec4 p = projectionMatrix * vec4(mat3(modelViewMatrix) * position, 1.0);
        gl_Position = ${env ? 'p' : 'p.xyww'};
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vDir; uniform sampler2D uSkyA; uniform sampler2D uSkyB; uniform float uSkyMix; uniform vec3 uFog; uniform float uSkyGain; uniform vec3 uSkyLow; uniform vec3 uSkyTop; uniform vec3 uGround; uniform float uMoon;
      ${SKY_UV}
      ${MOON}
      void main() {
        vec3 d = normalize(vDir);
        vec2 uv = skyUV(d);
        vec3 c = texture2D(uSkyA, uv).rgb;
        if (uSkyMix > 0.001) c = mix(c, texture2D(uSkyB, uv).rgb, uSkyMix);
        c *= mix(uSkyLow, uSkyTop, smoothstep(0.02, 0.5, d.y));
        ${env
    ? 'c = mix(uGround, c, smoothstep(-0.08, 0.04, d.y)) * uSkyGain;'
    : 'c = moon(c, d); c = mix(uFog, c * uSkyGain, smoothstep(-0.004, 0.034, d.y) * 0.9 + 0.1 * step(0.0, d.y));'}
        gl_FragColor = vec4(c, 1.0);
        ${env ? '' : '#include <tonemapping_fragment>\n#include <colorspace_fragment>'}
      }`,
  });
}

// --- 海 ----------------------------------------------------------------------

function waterMaterial(tex) {
  return new THREE.ShaderMaterial({
    uniforms: { ...uniforms, uMap: { value: tex.water }, uShow: { value: 1 }, uFrom: { value: -1e6 }, uTo: { value: 1e6 } },
    transparent: true, depthWrite: false,
    vertexShader: /* glsl */ `
      uniform float uTime; uniform float uDist; varying vec3 vWorld; varying vec2 vS; varying float vCrest;
      ${SHORE}
      void main() {
        vec4 w = modelMatrix * vec4(position, 1.0);
        float p = uDist - w.z;
        float s = w.x - shoreLine(p);
        // 沖から来て、岸の手前で立ち上がって崩れる波
        float ph = s * 0.62 + uTime * 0.95 + 0.6 * sin(p * 0.1047198) + 0.35 * sin(p * 0.2094395 + 1.0);
        float crest = pow(0.5 + 0.5 * sin(ph), 5.0);
        float amp = 0.46 * smoothstep(1.2, 5.0, s) * (1.0 - smoothstep(9.0, 26.0, s) * 0.75);
        float swell = 0.10 * sin(p * 0.31 + uTime * 0.8 + s * 0.1) * smoothstep(3.0, 14.0, s);
        w.y = max(-0.21 + crest * amp + swell, sandY(w.x) + 0.018);
        vWorld = w.xyz; vS = vec2(s, p); vCrest = crest * smoothstep(1.2, 4.0, s) * (1.0 - smoothstep(8.0, 20.0, s));
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */ `
      uniform float uTime; uniform float uDist; uniform sampler2D uMap; uniform sampler2D uSkyA; uniform sampler2D uSkyB; uniform float uSkyMix; uniform vec3 uSkyLow; uniform vec3 uSkyTop; uniform vec3 uSunColor; uniform float uShow; uniform float uFrom; uniform float uTo;
      varying vec2 vS; varying float vCrest;
      ${FOG_PARS}
      ${SKY_UV}
      ${SHORE}
      void main() {
        float s = vS.x, p = vS.y;
        if (p < uFrom || p > uTo) discard;
        float reach = -(0.4 + runUp(p, uTime));
        float edge = s - reach; // 水の先端からの距離
        if (edge < 0.0) discard;
        vec2 q = vec2(s, mod(p, 300.0));
        vec3 a = texture2D(uMap, q * 0.21 + vec2(uTime * 0.045, uTime * 0.012)).rgb;
        vec3 b = texture2D(uMap, q * 0.067 + vec2(uTime * 0.021, -uTime * 0.014)).rgb;
        vec3 c = texture2D(uMap, q * 0.013 + vec2(uTime * 0.006, uTime * 0.003)).rgb;
        float d = length(vWorld - cameraPosition);
        float calm = 1.0 / (1.0 + d * 0.016);
        vec2 nm = ((a.xy - 0.5) * 0.42 * calm + (b.xy - 0.5) * 0.5 * calm + (c.xy - 0.5) * 0.3) * smoothstep(-0.2, 3.0, s + 1.0);
        float slope = cos(s * 0.62 + uTime * 0.95 + 0.6 * sin(p * 0.1047198) + 0.35 * sin(p * 0.2094395 + 1.0)) * vCrest;
        vec3 n = normalize(vec3(nm.x - slope * 0.35, 1.0, nm.y));
        vec3 v = normalize(cameraPosition - vWorld);
        float ndv = max(dot(n, v), 0.02);
        float fres = 0.02 + 0.98 * pow(1.0 - ndv, 5.0);
        vec3 r = reflect(-v, n);
        r.y = abs(r.y) + 0.02;
        vec2 suv = skyUV(normalize(r));
        vec3 sky = mix(texture2D(uSkyA, suv).rgb, texture2D(uSkyB, suv).rgb, uSkyMix) * mix(uSkyLow, uSkyTop, smoothstep(0.02, 0.5, r.y));
        // 深さで色が変わる (浅瀬は砂が透けた青緑、沖は濃い青)
        float depth = max(s, 0.0);
        vec3 shallow = vec3(0.24, 0.62, 0.60), mid = vec3(0.045, 0.36, 0.44), deep = vec3(0.012, 0.105, 0.21);
        vec3 body = mix(mix(shallow, mid, 1.0 - exp(-depth * 0.28)), deep, 1.0 - exp(-depth * 0.045));
        body *= 0.72 + 0.28 * c.b;
        body += vec3(0.02, 0.20, 0.17) * vCrest * 0.9; // 波の背に光が透ける
        vec3 col = mix(body * (0.32 + 0.68 * dot(uSunColor, vec3(0.3333)) * 0.30), sky, fres);
        vec3 h = normalize(v + uSunDir);
        float spec = pow(max(dot(n, h), 0.0), 260.0) * 3.0 + pow(max(dot(n, h), 0.0), 40.0) * 0.05;
        col += uSunColor * spec;
        // 泡: 波打ちぎわの縁、崩れる波の前、引いた後のレース模様
        float web = texture2D(uMap, q * 0.33 + vec2(uTime * 0.03, 0.0) + nm * 0.08).b;
        float web2 = texture2D(uMap, q.yx * 0.17 - vec2(0.0, uTime * 0.02)).b;
        float lip = exp(-edge * 7.0) + 0.55 * exp(-pow((edge - 0.55) * 3.2, 2.0));
        float lace = (1.0 - smoothstep(0.3, 5.5, edge)) * smoothstep(0.28, 0.75, web * 0.7 + web2 * 0.6);
        float brk = smoothstep(0.35, 0.95, vCrest) * smoothstep(0.15, 0.6, web * 0.55 + web2 * 0.7 + vCrest * 0.35);
        float caps = smoothstep(0.80, 0.95, b.b * 0.6 + c.b * 0.6) * smoothstep(14.0, 40.0, s) * 0.35;
        float foam = clamp(lip * (0.55 + 0.6 * web2) + lace * 0.75 + brk * 1.1 + caps, 0.0, 1.0);
        col = mix(col, vec3(0.93, 0.96, 0.97) * (0.55 + 0.45 * uSunColor * 0.36), foam);
        float alpha = clamp(smoothstep(-0.6, 3.4, s) * 0.96 + 0.10, 0.0, 1.0);
        alpha = max(alpha, foam) * uShow;
        gl_FragColor = vec4(applyHaze(col), alpha);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
}

/** 画質 low では法線マップと細かい反射を省く。lite では、さらに光の計算を軽くする (lite.js) */
export function setMaterialQuality(name) {
  if (tier === name) return;
  tier = name;
  const m = materials();
  for (const x of [m.solid, m.sign, m.leaf, m.decal, m.many.solid, m.many.sign, m.many.decal, ...Object.values(m.ground)]) {
    x.defines = { ...x.defines };
    if (tier === 'high') delete x.defines.LOWQ;
    else x.defines.LOWQ = '';
    x.needsUpdate = true;
  }
}
