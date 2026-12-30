// おばけ ちょうちん (おまつり)。町の明かりを すいとって、くらい道を 1 本足で はねてくる。消えた ちょうちんに 8 回さわると勝ち。
import { AdditiveBlending, Bone, CanvasTexture, Color, CylinderGeometry, DoubleSide, Float32BufferAttribute, Group, InstancedMesh, Matrix4, Mesh, MeshBasicMaterial, OctahedronGeometry, ShaderMaterial, Skeleton, SkinnedMesh, SphereGeometry, Sprite, SpriteMaterial, Uint16BufferAttribute, Vector3 } from 'three';
import { near, mix } from './ease.js';
import { createLimb } from './limb.js';
import { toyKit } from '../mikuchan.js';

const bones = {
  Body: null, Rim: 'Body', Bowl: 'Rim', Fire: 'Rim', Head: 'Rim', Dome: 'Head', Eye: 'Head', LidU: 'Head', LidD: 'Head',
  ...Object.fromEntries(Array.from({ length: 7 }, (_, i) => [`Lash${i}`, 'LidU'])), // まつげの先
  Leg: null, Foot: null,
};
const D = Math.PI / 180;
const LONG = 0.42; // 下の胴の長さ (blender の LONG)
const FOLDS = 6; // 下の胴の骨の数
const SCALE = 3.4; // ゲームでの大きさ

const clamp = (v) => Math.min(1, Math.max(0, v));
const ease = (v, a, b) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const clock = { value: 0 }; // 炎と火の ゆらぎの時間

// ---- くらい道でも光って見える材質。もとの材質 (手ざわりつき) ごとに、1 回だけ作る ----
const NOISE = /* glsl */ `
  float glowHash( vec2 p ) { return fract( sin( dot( p, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ); }
  float glowNoise( vec2 p ) {
    vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f );
    return mix( mix( glowHash( i ), glowHash( i + vec2( 1, 0 ) ), f.x ), mix( glowHash( i + vec2( 0, 1 ) ), glowHash( i + vec2( 1, 1 ) ), f.x ), f.y );
  }`;
// paper: すけた和紙。はり合わせの筋・むら・すす・口のまわりの こげ。中の火に近い まん中ほど明るい。
// 上の胴は y 1.045〜1.865、下の胴は y 0〜0.42 (どちらも blender での高さ)
const PAPER = /* glsl */ `
  float glowTop = step( 0.8, vGlowAt.y );
  float glowMouth = mix( vGlowAt.y / 0.42, 1.0 - ( vGlowAt.y - 1.045 ) / 0.82, glowTop ); // 1 = 口のふち
  float glowAz = atan( vGlowAt.x, vGlowAt.z );
  vec2 glowUv = vec2( glowAz * 0.62, vGlowAt.y );
  float glowBlot = glowNoise( glowUv * 7.0 ) * 0.6 + glowNoise( glowUv * 17.0 + 4.0 ) * 0.4;
  float glowStreak = glowNoise( vec2( glowUv.x * 62.0, glowUv.y * 5.0 ) );
  float glowLap = fract( glowAz * 8.0 / 6.28318 + 0.5 + 0.012 * sin( vGlowAt.y * 40.0 ) );
  float glowSeam = 1.0 - smoothstep( 0.060, 0.068, glowLap ); // 紙が 2 枚 かさなった所
  float glowEdge = 1.0 - smoothstep( 0.0, 0.010, abs( glowLap - 0.064 ) );
  diffuseColor.rgb *= ( 0.80 + 0.34 * glowBlot ) * ( 0.93 + 0.14 * glowStreak ) * ( 1.0 - 0.20 * glowSeam ) * ( 1.0 - 0.32 * glowEdge );
  float glowBurn = smoothstep( 0.78 + 0.20 * glowBlot, 1.02, glowMouth ) * 0.62;
  float glowSoot = glowTop * smoothstep( 0.42 - 0.35 * glowBlot, -0.05, glowMouth ) * 0.34;
  diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.045, 0.012, 0.008 ), max( glowBurn, glowSoot ) );`;
const PAPER_LIGHT = /* glsl */ `
  float glowCore = pow( saturate( dot( normal, normalize( vViewPosition ) ) ), 1.8 ); // すけて見える、中の火
  glowCore *= 0.80 + 0.20 * sin( uGlowTime * 5.0 + vGlowAt.y * 7.0 ) * sin( uGlowTime * 3.1 + vGlowAt.x * 5.0 );
  totalEmissiveRadiance *= diffuseColor.rgb * mix( 0.45, 1.55, glowCore ) + vec3( 0.85, 0.20, 0.02 ) * glowCore * saturate( glowMouth ) * dot( diffuseColor.rgb, vec3( 0.42 ) );`;
// ink: 筆の かすれ。すじの所だけ、下の紙が見える
const INK = /* glsl */ `
  vec2 inkAt = vec2( dot( vGlowAt.xy, vec2( 0.42, 0.90 ) ), dot( vGlowAt.xy, vec2( 0.90, -0.42 ) ) );
  float inkHair = glowNoise( vec2( inkAt.x * 230.0, inkAt.y * 11.0 ) );
  float inkDry = smoothstep( 0.56, 0.86, glowNoise( vGlowAt.xy * 13.0 + 7.0 ) );
  if ( inkHair < 0.36 * inkDry ) discard;
  diffuseColor.rgb *= 0.75 + 0.5 * inkHair;`;
const glows = {};
/** もとの材質に、自分の色の光を足す。style: 'paper' | 'ink' | '' */
function glow(base, power, style = '') {
  return (glows[`${base.uuid}${power}${style}`] ??= (() => {
    const m = base.clone();
    m.emissive = new Color(0xffffff);
    m.emissiveIntensity = power;
    m.onBeforeCompile = (s, r) => {
      base.onBeforeCompile(s, r);
      const rich = style === 'ink' || (style === 'paper' && !toyKit().isLite()); // いちばん軽い画質では、紙の もようを はぶく
      if (!rich) {
        s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n  totalEmissiveRadiance *= diffuseColor.rgb;');
        return;
      }
      s.uniforms.uGlowTime = clock;
      s.vertexShader = s.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vGlowAt;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\n  vGlowAt = position;');
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', `#include <common>\nvarying vec3 vGlowAt; uniform float uGlowTime;${NOISE}`)
        .replace('#include <color_fragment>', `#include <color_fragment>\n${style === 'ink' ? INK : PAPER}`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n${style === 'ink' ? 'totalEmissiveRadiance *= diffuseColor.rgb;' : PAPER_LIGHT}`);
    };
    m.customProgramCacheKey = () => `${base.customProgramCacheKey()}-glow${style}`;
    return m;
  })());
}
let wasLite = null;
/** 画質が変わったら、光る材質も作りなおす */
function syncLite() {
  const lite = toyKit().isLite();
  if (wasLite !== null && wasLite !== lite) for (const m of Object.values(glows)) m.needsUpdate = true;
  wasLite = lite;
}

/** 口の中の炎。3 色に ぬりわけた、めらめら動く 1 枚の面を、まるめて立てる */
function blaze(radius, height, spread, seed) {
  const geo = new CylinderGeometry(radius * 1.05, radius * 0.86, height, 28, 1, true, -spread, spread * 2);
  geo.translate(0, height / 2 - 0.04, 0);
  const m = new ShaderMaterial({
    side: DoubleSide,
    uniforms: { uTime: clock, uPower: { value: 1 }, uSeed: { value: seed }, uWide: { value: radius * spread * 2 } },
    vertexShader: 'varying vec2 vAt; void main() { vAt = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); }',
    fragmentShader: /* glsl */ `
      varying vec2 vAt; uniform float uTime, uPower, uSeed, uWide;
      ${NOISE}
      void main() {
        float x = vAt.x * uWide * 7.5 + uSeed, y = vAt.y;
        float t = uTime * 1.25 + uSeed;
        x += 0.35 * y * sin( y * 6.0 - uTime * 5.0 + uSeed ); // 上へいくほど なびく
        float n = glowNoise( vec2( x, y * 2.6 - t * 2.6 ) ) * 0.62 + glowNoise( vec2( x * 2.3 + 9.0, y * 5.0 - t * 4.4 ) ) * 0.38;
        float lick = pow( abs( sin( x * 1.35 + 0.7 * sin( t * 1.7 + x * 0.4 ) ) ), 0.8 ); // とがった舌
        float side = smoothstep( 0.0, 0.26, vAt.x ) * smoothstep( 1.0, 0.74, vAt.x );
        float top = ( 0.36 + 0.62 * lick ) * side * uPower;
        float f = top - y + ( n - 0.5 ) * 0.62 * ( 0.35 + y );
        if ( f < 0.0 ) discard;
        vec3 c = vec3( 0.93, 0.10, 0.01 );
        c = mix( c, vec3( 1.0, 0.33, 0.02 ), smoothstep( 0.05, 0.08, f ) );
        c = mix( c, vec3( 1.0, 0.62, 0.06 ), smoothstep( 0.20, 0.24, f ) );
        c = mix( c, vec3( 1.0, 0.90, 0.42 ), smoothstep( 0.42, 0.47, f ) );
        gl_FragColor = vec4( c, 1.0 );
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  return new Mesh(geo, m);
}

/**
 * もえる目。こげた玉の中で、火の輪が ゆらめく。まん中の黒い ひとみは、たての炎の形。負けたあとは ハートになる。
 * uSize: 火の輪の大きさ (rad)、uPupil: ひとみの大きさ、uHeat: 火の強さ、uWheel: 花火の輪に なるぐあい、uTurn: その回り、uCalm: おだやかな明かり
 */
function fireEye(r) {
  const uniforms = { uTime: clock, uSize: { value: 0.8 }, uPupil: { value: 1 }, uHeat: { value: 1 }, uWheel: { value: 0 }, uTurn: { value: 0 }, uCalm: { value: 0 } };
  const m = new ShaderMaterial({
    uniforms,
    vertexShader: 'varying vec3 vBall, vN, vV; void main() { vBall = position; vec4 p = modelViewMatrix * vec4( position, 1.0 ); vN = normalMatrix * normal; vV = -p.xyz; gl_Position = projectionMatrix * p; }',
    fragmentShader: /* glsl */ `
      varying vec3 vBall, vN, vV; uniform float uTime, uSize, uPupil, uHeat, uWheel, uTurn, uCalm;
      ${NOISE}
      void main() {
        vec3 ball = normalize( vBall );
        float far = acos( clamp( ball.z, -1.0, 1.0 ) );
        vec2 at = ball.xy / max( 1e-4, length( ball.xy ) ) * far; // 目の まん中からの角度
        float a = atan( at.y, at.x );
        float edge = dot( normalize( vN ), normalize( vV ) );
        // 火の輪。外へ むかって めらめら のびる (向きのつなぎ目が出ないよう、まるく ひろう)
        vec2 dir = vec2( cos( a ), sin( a ) );
        float n = glowNoise( dir * 3.2 + vec2( 7.0, far * 3.0 - uTime * 2.4 ) ) * 0.60 + glowNoise( dir * 7.5 + vec2( far * 5.0 - uTime * 3.6, 3.0 ) ) * 0.40;
        float f = 1.0 - far / ( uSize * ( 1.0 + ( 0.95 - 0.75 * uCalm ) * ( n - 0.42 ) ) ); // 1 = まん中、0 = 炎の先
        vec3 c = mix( vec3( 0.16, 0.012, 0.018 ), vec3( 0.045, 0.004, 0.012 ), smoothstep( 0.5, 1.4, far ) );
        c = mix( c, vec3( 0.85, 0.05, 0.01 ), smoothstep( 0.0, 0.03, f ) );
        c = mix( c, vec3( 1.0, 0.30, 0.01 ), smoothstep( 0.16, 0.20, f ) );
        c = mix( c, vec3( 1.0, 0.62, 0.05 ), smoothstep( 0.33, 0.37, f ) );
        c = mix( c, vec3( 1.0, 0.92, 0.45 ), smoothstep( 0.50, 0.55, f ) );
        c = mix( c, c * 0.35, ( 1.0 - uHeat ) * 0.8 );
        // 目を回すと、打ち上げ花火の輪が 1 つおきに 反対へ回る
        float band = far / 0.30, ring = floor( band ), way = mod( ring, 2.0 ) * 2.0 - 1.0, many = 5.0 + ring * 4.0;
        float slot = ( a + way * uTurn ) / 6.28318 * many;
        vec2 spark = vec2( ( fract( slot ) - 0.5 ) / many * 6.28318 * ( ring + 0.5 ) * 0.30, ( fract( band ) - 0.5 ) * 0.30 );
        vec3 tint = ring < 1.0 ? vec3( 1.0, 0.92, 0.5 ) : ring < 2.0 ? vec3( 1.0, 0.22, 0.12 ) : ring < 3.0 ? vec3( 1.0, 0.75, 0.08 ) : ring < 4.0 ? vec3( 0.15, 0.75, 1.0 ) : vec3( 1.0, 0.25, 0.60 );
        vec3 wheel = mix( vec3( 0.03, 0.01, 0.06 ), tint, 1.0 - smoothstep( 0.085, 0.098, length( spark * vec2( 1.25, 0.72 ) ) ) );
        c = mix( c, wheel, uWheel );
        // ひとみ
        vec2 q = at / ( 0.30 * max( 0.05, uPupil ) );
        float tip = clamp( q.y * 0.5 + 0.5, 0.0, 1.2 );
        q.x -= ( 1.0 - uCalm ) * 0.18 * tip * sin( uTime * 6.0 - q.y * 2.0 );
        vec2 love = vec2( q.x * 0.92, q.y + 0.12 - 0.62 * sqrt( abs( q.x ) + 0.004 ) ); // 見送るときは ハートになる
        q.x /= mix( 0.92, 0.10, smoothstep( 0.25, 1.15, tip ) );
        q.y *= 0.70;
        float hole = mix( length( q ), length( love ), uCalm ) - 1.0, aa = fwidth( hole );
        c = mix( c, mix( vec3( 0.02, 0.003, 0.01 ), vec3( 0.90, 0.035, 0.09 ), uCalm ), ( 1.0 - smoothstep( -aa, aa, hole ) ) * ( 1.0 - uWheel ) );
        c = mix( c, vec3( 1.0, 0.95, 0.80 ), ( 1.0 - smoothstep( 0.075, 0.095, length( at - vec2( -0.20, 0.16 ) ) ) ) * uCalm );
        // ガラスの ほやのような、ふちの てり
        c *= 0.45 + 0.55 * smoothstep( 0.0, 0.55, edge );
        vec3 v = normalize( vN );
        float arc = smoothstep( 0.030, 0.012, abs( length( v.xy ) - 0.80 ) ) * smoothstep( 0.80, 0.95, dot( normalize( v.xy + 1e-4 ), vec2( -0.64, 0.77 ) ) );
        c += vec3( 1.0, 0.82, 0.66 ) * 0.55 * arc;
        gl_FragColor = vec4( c, 1.0 );
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  return { mesh: new Mesh(new SphereGeometry(r, 48, 32), m), uniforms, dispose() { this.mesh.geometry.dispose(); m.dispose(); } };
}

/** 口と 頭の上から まいあがる 火の粉 */
function embers(count) {
  const m = new InstancedMesh(new OctahedronGeometry(0.012), new MeshBasicMaterial({ color: 0xffffff, toneMapped: false }), count);
  m.frustumCulled = false;
  const list = Array.from({ length: count }, (_, i) => ({ p: new Vector3(), v: new Vector3(), age: 9, life: 1, i }));
  const mat = new Matrix4();
  const c = new Color();
  let wait = 0;
  return {
    mesh: m,
    update(dt, rate, wind, from) {
      wait = Math.min(1.5, wait + dt * rate);
      for (const e of list) {
        e.age += dt;
        if (e.age > e.life && wait >= 1) {
          wait -= 1;
          from(e.p);
          e.v.set((Math.random() - 0.5) * 0.5, 0.45 + Math.random() * 0.6, 0.10 + Math.random() * 0.25);
          e.age = 0;
          e.life = 0.7 + Math.random() * 0.8;
        }
        e.p.addScaledVector(e.v, dt);
        e.p.x += 0.5 * Math.sin(e.age * 6 + e.i * 1.7) * dt;
        e.p.z -= wind * e.age * dt;
        const q = clamp(1 - e.age / e.life);
        const k = Math.min(1, q * 1.6);
        m.setMatrixAt(e.i, mat.makeScale(k, k * 1.5, k).setPosition(e.p));
        m.setColorAt(e.i, c.setRGB(1, 0.12 + 0.75 * q * q, 0.02 + 0.3 * q ** 4));
      }
      m.instanceMatrix.needsUpdate = m.instanceColor.needsUpdate = true;
    },
    dispose() { m.geometry.dispose(); m.material.dispose(); m.dispose(); },
  };
}
const halos = {};
let haloMap;
/** 明かりの まわりの、ぼんやりした光 */
function halo(color, size, opacity) {
  if (!haloMap) {
    const c = Object.assign(document.createElement('canvas'), { width: 64, height: 64 });
    const g = c.getContext('2d');
    const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    r.addColorStop(0, 'rgba(255,255,255,1)');
    r.addColorStop(0.45, 'rgba(255,255,255,0.5)');
    r.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = r;
    g.fillRect(0, 0, 64, 64);
    haloMap = new CanvasTexture(c);
  }
  const m = (halos[`${color}${opacity}`] ??= new SpriteMaterial({ map: haloMap, color, opacity, transparent: true, blending: AdditiveBlending, depthWrite: false, toneMapped: false }));
  const s = new Sprite(m);
  s.scale.setScalar(size);
  s.renderOrder = 5; // 地面や空を塗ったあとで重ねる
  return s;
}
const solid = (geo, mat) => Object.assign(new Mesh(geo, mat), { castShadow: true, receiveShadow: true });

/** じゃばらの胴。紙と はっぴを、同じ骨で のびちぢみさせる */
function bellows(meshes) {
  const step = LONG / FOLDS;
  const chain = Array.from({ length: FOLDS + 1 }, () => new Bone());
  chain.forEach((c, i) => i && chain[i - 1].add(c));
  const root = new Group().add(chain[0]);
  const skeleton = new Skeleton(chain, chain.map((_, i) => new Matrix4().makeTranslation(0, -i * step, 0)));
  for (const { geometry: geo, material } of meshes) {
    if (!geo.attributes.skinIndex) {
      const index = [];
      const weight = [];
      const { position } = geo.attributes;
      for (let i = 0; i < position.count; i++) {
        const at = Math.min(FOLDS, Math.max(0, position.getY(i) / step));
        const k = Math.min(FOLDS - 1, Math.floor(at));
        index.push(k, k + 1, 0, 0);
        weight.push(1 - (at - k), at - k, 0, 0);
      }
      geo.setAttribute('skinIndex', new Uint16BufferAttribute(index, 4));
      geo.setAttribute('skinWeight', new Float32BufferAttribute(weight, 4));
    }
    const m = new SkinnedMesh(geo, material);
    m.bind(skeleton, new Matrix4());
    m.castShadow = m.receiveShadow = true;
    m.frustumCulled = false;
    root.add(m);
  }
  return {
    root, chain, dispose: () => skeleton.dispose(),
    /** size: のび (1 = もとの長さ)、lean・side: 全体の曲がり (rad) */
    set(size, lean, side) {
      chain.forEach((c, i) => {
        c.position.y = i ? step * size : 0;
        c.rotation.set(lean / FOLDS, 0, side / FOLDS);
      });
    },
  };
}

function rig({ bones, geoOf, material, piece }) {
  const paper = glow(material('Leather', 'Head'), 0.42, 'paper');
  const patch = glow(material('Leather2', 'Head'), 0.421);
  const throat = glow(material('Throat', 'Dome'), 1);
  const lashes = (glows.lashes ??= new MeshBasicMaterial({ vertexColors: true }));
  const ink = glow(material('Ink', 'Low'), 0.3, 'ink');
  const special = new Map([[material('Leather', 'Head'), paper], [material('Leather2', 'Head'), patch], [material('Throat', 'Dome'), throat], [material('Flame', 'Wick'), lashes], [material('Ink', 'Low'), ink]]);
  const soft = new Set([ink]); // くらい中でも、手足・はっぴ・うちわが しずまないように
  const lit = (m) => {
    if (special.has(m)) return special.get(m);
    if (!m.vertexColors || m.metalness > 0.3) return m; // 目玉と金は そのまま
    const g = glow(m, 0.31);
    soft.add(g);
    return g;
  };
  for (const name of ['Dome', 'Bowl']) bones[name].traverse((m) => { if (m.isMesh) m.castShadow = false; });

  const low = bellows(piece('Low').children.map((m) => ({ geometry: m.geometry, material: m.material })));
  low.root.position.y = 0.10; // 下の枠の上
  bones.Body.add(low.root);
  low.chain[FOLDS].add(bones.Rim);
  bones.Rim.position.set(0, 0, 0);

  const tongue = createLimb(geoOf('Tongue'), material('Skin', 'Tongue'), 9);
  tongue.root.rotation.order = 'YXZ';
  tongue.root.position.set(0.16, 0.035, 0.16);
  bones.Rim.add(tongue.root);

  // side -1 = 画面の左。うちわを持つ
  const arms = [[-1, 'Grip'], [1, 'Hand']].map(([side, hold]) => {
    const limb = createLimb(geoOf('Arm'), material('Skin', 'Arm'), 6);
    limb.root.rotation.order = 'ZXY';
    limb.root.position.set(side * 0.60, 0.02, 0.02);
    limb.root.add(piece('Sleeve'));
    low.chain[FOLDS - 1].add(limb.root);
    const p = piece(hold);
    p.position.y = 0.075;
    limb.bones[5].add(p);
    return { ...limb, side, hand: p };
  });

  bones.Body.parent.traverse((m) => { if (m.isMesh) m.material = lit(m.material); });
  const wicks = Array.from({ length: 7 }, (_, i) => piece('Wick').children.map((m) => {
    m.castShadow = false;
    m.material = lashes;
    bones[`Lash${i}`].add(m);
    return m;
  })[0]);
  const eye = fireEye(0.272);
  bones.Eye.add(eye.mesh);
  // 炎は、おくの大きい火と、手前の小さい火の 2 枚
  const fires = [blaze(0.40, 0.46, 1.45, 0.0), blaze(0.20, 0.36, 1.5, 5.3)];
  fires[1].position.z = 0.06;
  bones.Fire.add(...fires);
  const dust = embers(20);
  bones.Body.add(dust.mesh);

  const st = { time: 0, hop: 0, run: 0, roar: 0, up: 0, slam: 0, dizzy: 0, kind: 0, stuck: 0, size: 1, speed: 0, jaw: 0.2, wind: 0, last: '', level: 0, light: 1, lag: 0, look: [0, 0], lids: [0, 0], ring: 0.8, pupil: 1, turn: 0, heat: 1 };

  function act(dt, { walk = 0, roar = 0, raise = 0, slam = false, throwing = false, hurt = 0, dizzy = false, kind = false, stuck = 0, enter = 1, windup = 0, next = '', level = 0 }) {
    st.time += dt;
    const t = st.time;
    clock.value = t;
    syncLite();
    st.run = near(st.run, dizzy ? 0 : Math.min(1, Math.abs(walk) / 3), 7, dt);
    st.roar = near(st.roar, roar, 8, dt);
    st.up = near(st.up, raise, 12, dt);
    st.slam = slam || throwing ? 1 : Math.max(0, st.slam - dt * 2.4);
    st.dizzy = near(st.dizzy, dizzy ? 1 : 0, 10, dt);
    st.kind = near(st.kind, kind ? 1 : 0, 6, dt);
    st.stuck = near(st.stuck, kind ? 1 : stuck, 5, dt);
    if (windup > 0) st.last = next;
    st.wind = near(st.wind, windup, windup > st.wind ? 9 : 16, dt);
    st.level = near(st.level, kind ? 0 : level, 4, dt);
    const { dizzy: d, kind: k, run } = st;
    const toss = Math.sin(st.slam * Math.PI);
    const wind = st.wind * (1 - d) * (1 - k);
    const spit = st.last === 'mover'; // 火の玉は、口から はく
    const sling = st.last === 'low'; // 火の列は、手で なげる
    const puff = spit ? wind : 0; // 息をすいこむ
    const blow = spit ? toss : 0;
    const back = sling ? wind : 0; // 手を うしろへ引く
    const cast = sling ? toss : 0;
    const panic = st.level * 0.5 * (1 - d); // 明かりを とりもどされて、あせる
    // 登場: たたまれた ちょうちんが、火がともって びよーんと のびる
    const kindle = ease(enter, 0.15, 0.35);
    const spring = ease(enter, 0.38, 0.46);
    const show = Math.sin(clamp((enter - 0.42) / 0.58) * Math.PI);

    // ---- 1 本足で はねる。地面にいるあいだ、足は道といっしょに うしろへ流れる ----
    const rate = 1.7 + Math.min(1.5, Math.abs(walk) * 0.17); // 1 秒に はねる回数
    st.hop = (st.hop + dt * rate) % 1;
    const ON = 0.40; // 地面にいる割合
    const high = mix(0.035, 0.17, run) * (1 - d) * (1 - 0.6 * st.up);
    const reach = Math.min(0.17, (Math.abs(walk) / SCALE) * (ON / rate) / 2);
    const land = st.hop < ON;
    const u = land ? st.hop / ON : (st.hop - ON) / (1 - ON);
    const press = land ? Math.sin(u * Math.PI) : 0;
    const air = land ? 0 : 4 * u * (1 - u);
    const dip = high * 0.55 * press; // つぶれの速さを、はねる速さに そろえる
    const footZ = land ? mix(reach, -reach, u) : mix(-reach, reach, u * u * (3 - 2 * u));
    const footY = high * air + 0.05 * run * air;
    const sway = 0.10 * d * (1 - k) * Math.sin(t * 3.4);
    bones.Foot.position.set(0, 0.20 + footY, footZ);
    bones.Foot.rotation.x = land ? 0 : 0.50 * run * Math.sin(u * Math.PI * 2) * (1 - u * 0.5);
    bones.Body.position.set(sway, 0.50 + high * air - dip, 0);
    bones.Body.rotation.set(0.05 * run, 0.05 * Math.sin(t * 1.7), -sway * 0.8);
    // 足は、枠の底と足首を つなぐ
    const top = bones.Body.position.y + 0.02;
    const dy = top - bones.Foot.position.y;
    bones.Leg.position.set(sway, top, 0);
    bones.Leg.scale.set(1, Math.hypot(dy, footZ, sway) / 0.32, 1);
    bones.Leg.rotation.set(-Math.atan2(footZ, dy), 0, -Math.atan2(sway, dy));

    // ---- じゃばら。ばねで おくれて のびちぢみする ----
    const want = 1.14 + 0.30 * air * run - 0.42 * press * run + 0.05 * Math.sin(t * 3) + 0.85 * st.up - (spit ? 0.10 : 0.45) * toss * (1 - st.up) + 0.22 * st.roar - 0.35 * hurt - 0.62 * (1 - spring) + 0.22 * show + 0.02 * puff * Math.sin(t * 40) + 0.38 * puff + 0.10 * back - 0.05 * panic + d * (0.10 + 0.22 * Math.sin(t * 5)) + 0.10 * k * Math.sin(t * 6);
    const h = Math.min(dt, 0.033);
    st.speed += ((want - st.size) * 260 - st.speed * 15) * h;
    st.size = Math.min(2.1, Math.max(0.42, st.size + st.speed * h));
    low.set(st.size, 0.38 * st.jaw * spring + 0.06 + 0.08 * run + 0.10 * st.roar - 0.14 * st.up + (spit ? 0.10 : 0.25) * toss - 0.30 * hurt - 0.30 * puff + 0.12 * blow - 0.12 * back + 0.20 * k * Math.max(0, Math.sin(t * 2.2)), 0.05 * Math.sin(t * 1.9) + 0.34 * d * (1 - k) * Math.sin(t * 3.1) + 0.12 * k * Math.sin(t * 4) + 0.10 * back - 0.16 * cast + 0.012 * panic * Math.sin(t * 33));
    st.lag = near(st.lag, 0.38 * back - 0.55 * cast, cast > 0.1 ? 20 : 9, dt); // 体を ひねって ためる
    bones.Body.rotation.y += st.lag;

    // ---- 口と舌 ----
    const chew = 0.03 * Math.sin(t * 6.3);
    st.jaw = near(st.jaw, (1 - 0.72 * puff) * spring * mix(0.27 + 0.34 * blow + 0.16 * show + 0.20 * st.roar + 0.20 * st.up + 0.18 * toss + 0.10 * air * run + chew, 0.24 + 0.03 * Math.sin(t * 5), Math.max(d, k)), 16, dt);
    bones.Head.rotation.set(-st.jaw, 0, 0.05 * Math.sin(t * 2.3) + 0.10 * d * Math.sin(t * 4.1));
    const sputter = panic > 0.4 && Math.sin(t * 7.3) * Math.sin(t * 3.1) > 0.55 ? 0.45 : 1; // 火が きえかかる
    st.light = near(st.light, kindle * sputter, 22, dt);
    const roarFire = (0.80 + 0.10 * Math.sin(t * 9) * Math.sin(t * 5.7) + 0.55 * st.jaw + 0.45 * puff + 0.85 * blow + 0.25 * show) * mix(1, 0.62, st.stuck) * st.light;
    fires[0].material.uniforms.uPower.value = 0.86 * roarFire;
    fires[1].material.uniforms.uPower.value = 1.05 * roarFire;
    bones.Fire.scale.set(1, 1 + 0.5 * blow, 1 + 0.35 * blow);
    const wag = Math.sin(t * 4.2);
    tongue.root.rotation.set((80 - 14 * st.roar - 8 * st.up + 6 * puff - 16 * blow) * D, (13 + 7 * wag * (1 - d)) * D, 0);
    const droop = [0, 0, 0, 10, 22, 22, 6, -14, -22]; // 口のふちを こえて たれ、先が くるんと上がる
    tongue.root.scale.setScalar(Math.max(0.01, spring * (1 - 0.55 * puff) * (1 + 0.12 * blow)));
    tongue.bones.forEach((b, j) => b.rotation.set(
      j ? (mix(droop[j], j > 3 ? 15 : droop[j], d) - (st.roar + st.up) * 9 * (j > 2) + (5 + 4 * st.roar) * Math.sin(t * 5.2 - j * 0.8)) * D : 0, 0,
      j ? (3.5 * wag + 4 * Math.sin(t * 4.2 - j * 0.6)) * D * (1 - 0.6 * d) : 0,
    ));

    // ---- うで ----
    for (const a of arms) {
      const fan = a.side < 0;
      const wave = Math.sin(t * 3.1 + a.side);
      const lift = Math.max(st.up, 0.75 * st.roar, k, 0.9 * show, fan ? 0 : 0.8 * back);
      const pull = fan ? -0.4 : 1; // 投げるのは 画面の右の手
      const fear = panic * Math.sin(t * 17 + a.side);
      const out = mix(fan ? 72 : 88, fan ? 44 : 40, lift) + 5 * wave - 9 * air * run + 7 * press * run + 24 * d + 20 * toss * (1 - cast) + 46 * (1 - spring) + 2.5 * fear; // 0 = 真上、90 = 真横
      a.root.rotation.set((14 + 16 * st.roar - 10 * st.up + 46 * toss * (sling ? 0 : 1) - 46 * back * pull + 74 * cast * pull - 16 * puff + 30 * blow) * D, 0, -a.side * out * D);
      a.bones.forEach((b, j) => b.rotation.set((j > 2 ? 7 - 16 * back * pull + 10 * cast * pull : 0) * D, 0, j > 1 ? a.side * (mix(fan ? 13 : 17, 5, lift) + 2 * Math.sin(t * 3.4 - j * 0.7) + (fan ? 0 : 8 * k * Math.sin(t * 9)) - 12 * d) * D : 0));
      a.hand.rotation.set(fan ? -0.62 + (0.10 + 0.34 * k + 0.16 * panic) * Math.sin(t * (4 + 5 * k + 5 * panic)) - 0.4 * back : -0.25, fan ? 0.22 * Math.sin(t * 4 + 1) : 0, 0);
    }

    // ---- 顔 ----
    // 目は 1 つ。ねめまわすように ゆっくり動き、ためると火が 大きくなって まぶたが せまる
    const wide = Math.max(d, hurt * (1 - k));
    const calm = (1 - wide) * (1 - k);
    st.look[0] = near(st.look[0], (0.34 * Math.sin(t * 1.15) * (1 - wind) + 0.10 * panic * Math.sin(t * 29)) * calm, 14, dt);
    st.look[1] = near(st.look[1], (0.12 * Math.sin(t * 0.83 + 1) * (1 - wind) + 0.12 * toss - 0.05) * calm, 14, dt);
    eye.mesh.rotation.set(-st.look[1], st.look[0], 0);
    const wink = calm > 0.9 && wind < 0.1 ? Math.max(0, 1 - Math.abs(((t + 1) % 3.7) - 0.10) / 0.10) : 0; // まばたき
    let lids = [0.52 - 0.32 * wind + 0.45 * toss + 0.10 * show + 0.22 * panic, 0.66 - 0.30 * wind + 0.25 * toss + 0.10 * panic]; // [上, 下] の開き (rad)
    lids = lids.map((v, i) => mix(mix(v, [1.12, 0.98][i], wide), [1.02, 0.80][i], k));
    const shut = Math.max(wink, 1 - ease(enter, 0.34, 0.44));
    lids.forEach((v, i) => { st.lids[i] = near(st.lids[i], mix(v, [-0.10, 0][i], shut), shut ? 60 : 22, dt); });
    bones.LidU.rotation.x = -st.lids[0];
    bones.LidD.rotation.x = st.lids[1];
    // 火の輪と ひとみ。当たると 火が きえかけて、ひとみが 点になる
    st.heat = near(st.heat, mix(1, 0.45, st.stuck * (1 - k)) * st.light * (1 - 0.75 * hurt), 18, dt);
    st.ring = near(st.ring, mix(0.86 + 0.30 * wind + 0.34 * toss + 0.10 * st.roar - 0.10 * panic - 0.42 * hurt * (1 - d) + 0.05 * Math.sin(t * 7), 0.98, k), 18, dt);
    st.pupil = near(st.pupil, mix(1 - 0.35 * wind + 0.15 * toss - 0.25 * panic - 0.55 * hurt, 1.35, k), 20, dt);
    st.turn += dt * 5.5 * d;
    eye.uniforms.uSize.value = st.ring;
    eye.uniforms.uPupil.value = st.pupil;
    eye.uniforms.uHeat.value = clamp(0.35 + 0.65 * st.heat + 0.4 * wind);
    eye.uniforms.uWheel.value = d * (1 - k);
    eye.uniforms.uTurn.value = st.turn;
    eye.uniforms.uCalm.value = k;
    const hot = (0.80 + 0.55 * wind + 0.35 * st.roar + 0.30 * show + 0.10 * Math.sin(t * 15) + 0.07 * Math.sin(t * 27)) * mix(1, 0.35, st.stuck) * st.light * (1 - 0.5 * d) * (1 - 0.8 * hurt) * (1 - k); // まつげの火。負けが近いほど、くすぶる
    lashes.color.setScalar(mix(0.55, 1.15, Math.max(clamp(hot), wind)));
    wicks.forEach((w, i) => { // まぶたが動いても、火は いつも上へ のびる
      const thin = Math.min(1, 0.25 + hot * 1.2);
      w.scale.set(thin, Math.max(0.01, hot * (1 + 0.22 * Math.sin(t * 17 + i * 2.3))), thin);
      w.rotation.set(st.lids[0] - 0.25 * run, 0, 0.14 * Math.sin(t * 8 + i * 1.3) - 0.10 * (i - 3) / 3);
      w.visible = hot > 0.08;
    });

    // すいとった明かり。町に もどるほど、体の光が よわくなる。負けたあとは、おだやかな明かりが ともる
    const flick = 1 + 0.10 * Math.sin(t * 11) * Math.sin(t * 7) + 0.05 * Math.sin(t * 23);
    const power = mix(mix(1, 0.30, st.stuck), 0.55, k) * st.light;
    paper.emissiveIntensity = (1.65 * power + 0.35 * blow + 0.25 * puff) * flick;
    patch.emissiveIntensity = 0.70 * power * flick;
    throat.emissiveIntensity = (1.15 * power + 0.4 * blow) * flick + 0.10;
    for (const m of soft) m.emissiveIntensity = mix(0.62, 0.20, st.stuck) * mix(0.5, 1, st.light);
    dust.update(Math.min(dt, 0.033), (8 + 22 * puff + 60 * blow + 10 * show) * st.light * mix(1, 0.4, st.stuck), 1.2 * run, (p) => {
      if (Math.random() < 0.7) p.set((Math.random() - 0.5) * 0.7, 0.10 + LONG * st.size, 0.42);
      else p.set((Math.random() - 0.5) * 0.3, 0.10 + LONG * st.size + 0.98, 0.05);
    });
  }
  act.dispose = () => { low.dispose(); tongue.dispose(); arms.forEach((a) => a.dispose()); dust.dispose(); eye.dispose(); fires.forEach((f) => { f.geometry.dispose(); f.material.dispose(); }); };
  return act;
}

// ---- 道に出す物 ----

/** 部品をまとめる。肌 (Skin) は power の強さで光る。ほかの材質の部品は「名前 + 材質」で入っている */
function gather({ geoOf, material }, name, power, kinds = ['Shiny']) {
  return new Group().add(solid(geoOf(name), glow(material('Skin', name), power)), ...kinds.map((k) => solid(geoOf(name + k), material(k, name + k))));
}

/** さわる ちょうちん。あたたかい黄色に光って、ゆっくりまわる */
function lamp(kit) {
  const spin = gather(kit, 'Lamp', 2.0, ['Shiny', 'Gold']);
  spin.scale.setScalar(1.2);
  const light = halo(0xffb43a, 3.4, 1);
  light.scale.y = 1.9; // 地面で まっすぐ切れて見えない高さ
  const root = new Group().add(spin, light);
  return { root, update(dt) { spin.rotation.y += dt * 2.2; } };
}

/** 地面を走る、青白い火の列 */
function wisps(kit) {
  const list = [[-0.78, 0.93, 0.06], [-0.41, 0.74, -0.06], [-0.03, 1, 0.08], [0.36, 0.76, -0.06], [0.70, 0.90, 0.06]].map(([x, size, z], i) => {
    const f = gather(kit, 'Wisp', 1.0);
    f.position.set(x, 0, z);
    f.userData = { size, i };
    return f;
  });
  const light = halo(0x3a7bff, 2.8, 0.6);
  light.position.y = 0.4;
  const root = new Group().add(...list, light);
  return {
    root,
    update(dt, clock) {
      for (const f of list) {
        const { size, i } = f.userData;
        const w = Math.sin(clock * 11 + i * 2.1);
        f.scale.set(size * (1 - 0.05 * w), size * (0.94 + 0.06 * w), size);
        f.rotation.z = 0.08 * Math.sin(clock * 6 + i * 1.7);
      }
    },
  };
}

/** ぬりかべ。のっそり 左右に ゆれる */
function wall(kit) {
  const body = gather(kit, 'Wall', 0.6);
  const root = new Group().add(body);
  const phase = Math.random() * 6;
  return { root, update(dt, clock) { body.rotation.z = 0.035 * Math.sin(clock * 5 + phase); } };
}

/** とんでくる火の玉。まわりの炎が ゆらめく */
function orb(kit) {
  const body = new Group().add(gather(kit, 'Orb', 1.0));
  const mat = glow(kit.material('Skin', 'Lick'), 1.0);
  // [横への かたむき, うしろへの かたむき, 大きさ]
  const licks = [[0, -0.25, 1.0], [-0.55, -0.35, 0.86], [0.55, -0.35, 0.86], [-1.15, -0.5, 0.66], [1.15, -0.5, 0.66], [-0.3, -0.95, 0.95], [0.3, -0.95, 0.95], [0, -1.5, 0.9]].map(([side, back, size], i) => {
    const m = solid(kit.geoOf('Lick'), mat);
    m.rotation.order = 'XZY';
    m.rotation.set(back, 0, -side);
    m.position.set(0, 0.26, 0).applyEuler(m.rotation);
    m.userData = { size, i };
    body.add(m);
    return m;
  });
  body.scale.setScalar(1.15);
  const light = halo(0x7a4dff, 2.6, 0.6);
  light.position.z = -0.2;
  body.add(light);
  const root = new Group().add(body);
  return {
    root,
    update(dt, clock) {
      body.position.y = 0.56 + 0.03 * Math.sin(clock * 7);
      body.rotation.z = 0.10 * Math.sin(clock * 5);
      for (const m of licks) {
        const { size, i } = m.userData;
        m.scale.set(size, size * (0.70 + 0.14 * Math.sin(clock * 13 + i * 1.9)), size);
      }
    },
  };
}

export default {
  url: new URL('../models/boss_festival.glb', import.meta.url).href,
  surface: {
    Leather: ['paper', { size: 0.8, depth: 1.3 }], Leather2: ['paper', { size: 0.5, depth: 1.2 }], Paper: ['paper', { size: 0.7 }], Lamp_Skin: ['paper', { size: 1.6 }],
    Cotton: ['cotton', { size: 0.8, depth: 0.9 }], Wood: ['wood', { size: 0.6 }], Lacq: ['enamel', { size: 0.6, depth: 0.6 }], Tongue_Skin: ['wet', { size: 0.5, depth: 0.5 }],
    Arm_Skin: 'skin', Hand_Skin: 'skin', Grip_Skin: 'skin', Leg_Skin: 'skin', Foot_Skin: 'skin', Wall_Skin: ['stone', { size: 3 }], Gold: ['metal', { size: 0.7, depth: 0.7 }],
  },
  sway: 0.8,
  dim: 0.42,
  bones,
  drops: {
    token: { make: lamp },
    low: { make: wisps, from: [2.4, 2.6] },
    wall: { make: wall, rise: 3.8 },
    mover: { make: orb, from: [0.3, 3.6] },
  },
  rig,
};
