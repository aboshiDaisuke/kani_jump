// みくちゃん (毛糸のポンポンのカニ) の見た目と動き。ゲームのルールは知らない。
//
// 形は blender/build_mikuchan.py が作る mikuchan.glb に全部入っている。ここでやるのは
//   ・毛糸のふさを約 1 万本 (軽量では 3600 本) 植えて、色・ゆれ・帽子でのつぶれをつける
//   ・黒目を目玉シールのように転がす (黒目は玉の表面にシェーダーで描く)
//   ・手足・口・帽子を動かす
// 形とテクスチャは全員で使い回し、1 匹ごとに持つのは色やゆれの値だけ。
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { COLORS, HATS } from './config.js';
import { liteLight } from './world/lite.js';
import { SKIP_CLEAR } from './world/thrift.js';

const MODEL_URL = new URL('./models/mikuchan.glb', import.meta.url).href;

// 毛の色 (sRGB)。お手本のいちばん暗いすきま・中ほど・毛先・光の当たる毛先から決めた
const YARN = {
  pink: { gap: 0xc4524e, mid: 0xf09298, tip: 0xffd3d9 },
  yellow: { gap: 0xd98a08, mid: 0xf8ca4e, tip: 0xfff0b0 },
  red: { gap: 0x460000, mid: 0x9e0806, tip: 0xe0302a },
};
const WHITE_YARN = { gap: 0x9d98ab, mid: 0xd9d6e0, tip: 0xf6f4f8 };
const FELT_RED = 0xb4060a;
const FELT_WHITE = 0xdad1d7;

const MOODS = {
  normal: { mouth: null, eye: [0, 0, 0], eyeScale: 1 },
  happy: { mouth: 'happy', eye: [1, 0, 0], eyeScale: 1 },
  surprised: { mouth: 'surprised', eye: [0, 1, 0], eyeScale: 1.15 },
  dizzy: { mouth: 'dizzy', eye: [0, 0, 1], eyeScale: 1.04 },
};

const QUALITY = {
  high: { tufts: Infinity, wisps: Infinity, width: 1, tuft: 'Tuft' },
  low: { tufts: 3600, wisps: 450, width: 1.6, tuft: 'TuftLow' },
  lite: { tufts: 2400, wisps: 0, width: 1.95, tuft: 'TuftLow' },
};

const YARN_ORDER = 0.75; // 地面 (0.5) を塗った後に描く。毛先の細い縁に、ページの背景の色が残らない
const BODY_CENTER = 0.63;
const EYE = { x: 0.1984, y: 1.296, z: 0.205, r: 0.192, tilt: 0.087 }; // tilt: 殻の合わせ目の傾き (build_mikuchan.py の EYE_TILT)
const PUPIL_REST = new THREE.Vector2(0.03, -0.16); // 内側へ少し・下へ少し
const PUPIL_RANGE = 0.36;
const HATS_ON_EYES = new Set(['straw']); // 目玉の上にのる帽子。体がつぶれても目玉は丸いままなので、そのぶん持ち上げる

let lite = false; // いちばん軽い段の、光の計算にするか (材質は全員で使い回すので、ここで 1 つ)
let assets = null; // loadMikuchan() が 1 回だけ用意する
let loading = null;

// ---------------------------------------------------------------------------
// 材質
// ---------------------------------------------------------------------------

/**
 * みくちゃんだけに当てる光。背景から浮き上がらせる「ふちの光」2 つと、逆光でも顔が沈まない「顔の光」。
 * 向きはどれもカメラから見た向き。光源は増やさず、毛とフェルトのシェーダーの中で足すだけなので軽い。
 * 値は view.js が、世界とカットに合わせて毎フレーム入れる。
 */
export const stageLight = {
  uRimA: { value: new THREE.Color(0, 0, 0) }, uRimDirA: { value: new THREE.Vector3(1, 0, 0) },
  uRimB: { value: new THREE.Color(0, 0, 0) }, uRimDirB: { value: new THREE.Vector3(-1, 0, 0) },
  uKey: { value: new THREE.Color(0, 0, 0) }, uKeyDir: { value: new THREE.Vector3(0, 0, 1) },
};
const STAGE_PARS = /* glsl */ `
uniform vec3 uRimA, uRimDirA, uRimB, uRimDirB, uKey, uKeyDir;
vec3 stageLight( vec3 n, vec3 v, vec3 albedo ) {
  float edge = 1.0 - saturate( dot( n, v ) );
  float band = edge * edge * ( 0.35 + 0.65 * edge );
  vec3 rim = uRimA * band * smoothstep( -0.15, 0.75, dot( n, uRimDirA ) ) + uRimB * band * smoothstep( -0.15, 0.75, dot( n, uRimDirB ) );
  vec3 key = uKey * saturate( ( dot( n, uKeyDir ) + 0.45 ) / 1.45 );
  return albedo * key + rim * mix( albedo, vec3( 1.0 ), 0.30 );
}`;
/** 材質に、みくちゃんだけの光を足す */
const addStageLight = (shader) => {
  Object.assign(shader.uniforms, stageLight);
  shader.fragmentShader = shader.fragmentShader
    .replace('#include <common>', `#include <common>\n${STAGE_PARS}`)
    .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      totalEmissiveRadiance += stageLight( normalize( normal ), normalize( vViewPosition ), diffuseColor.rgb );`);
};

/** 布や毛のように光がまわりこむ拡散光にする。つやは消す (まわりこんだ縁で鏡面の式があふれ、白い点が出るため) */
const wrapLight = (shader, amount) => {
  shader.fragmentShader = shader.fragmentShader.replace(
    '#include <lights_physical_pars_fragment>',
    THREE.ShaderChunk.lights_physical_pars_fragment.replace(
      'float dotNL = saturate( dot( geometryNormal, directLight.direction ) );',
      `float dotNL = saturate( ( dot( geometryNormal, directLight.direction ) + ${amount.toFixed(2)} ) / ${(1 + amount).toFixed(2)} );`,
    ),
  ).replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n reflectedLight.directSpecular = vec3( 0.0 );');
};

const TUFT_VERTEX_PARS = /* glsl */ `
attribute vec3 iPos, iUp, iFace, iSize, iLook, iHatA, iHatB;
uniform vec3 uHatA, uHatB, uSway;
uniform float uTime, uWidth, uFloor;
varying vec4 vTuft; // x: 根元→先, y: 影, z: 糸くずか, w: ふさごとの明るさのむら
varying vec2 vAtlas;
vec3 tuftPos, tuftNormal, tuftSkin;

void growTuft() {
  float v = position.y;
  vec3 skin = normalize( ( iPos - vec3( 0.0, ${BODY_CENTER}, 0.0 ) ) * vec3( 1.0, 1.15, 1.16 ) );
  float w = iSize.x * uWidth, len = iSize.y;
  // 先へいくほど、おじぎするように曲がる
  float bend = 0.42 + 0.14 * iLook.y;
  vec3 off = ( iUp * ( v - 0.30 * bend * v * v ) - iFace * bend * v * v ) * len;
  vec3 along = iUp * ( 1.0 - 0.60 * bend * v ) - iFace * 2.0 * bend * v;
  // 体の動きに遅れてなびく + そよ風
  vec3 sway = uSway + 0.05 * sin( uTime * vec3( 1.7, 1.3, 1.9 ) + iPos.zxy * 5.0 );
  off += ( sway - skin * dot( sway, skin ) ) * len * v * v;
  // 帽子の下はつぶす
  float room = 1.0 - dot( uHatA, 1.0 - iHatA ) - dot( uHatB, 1.0 - iHatB );
  off -= skin * dot( off, skin ) * ( 1.0 - smoothstep( 0.0, 1.0, room ) );
  off *= mix( 0.35, 1.0, room );
  tuftPos = iPos + off;
  // ふさは丸いので、軸のまわりに回してカメラへ向ける (札の薄い横顔を見せない)
  vec4 eye = modelViewMatrix * vec4( tuftPos, 1.0 );
  vec3 toCamera = normalize( - eye.xyz * mat3( modelViewMatrix ) );
  vec3 own = cross( iUp, iFace );
  vec3 side = cross( along, toCamera );
  side = normalize( side * ( dot( side, own ) < 0.0 ? - 1.0 : 1.0 ) + own * 0.25 );
  tuftPos += side * position.x * w;
  tuftPos.y = max( tuftPos.y, uFloor * ( 0.004 + 0.02 * abs( position.x ) ) );
  tuftSkin = skin;
  tuftNormal = normalize( skin + side * position.x * 0.6 + normalize( along ) * ( v - 0.5 ) * 0.4 + vec3( 0.0, 0.30, 0.0 ) );
  float cell = floor( iSize.z );
  // 左右反転をまぜて、同じ形がならんで見えないようにする
  float seed = fract( iSize.z );
  float u = 0.5 + ( uv.x - 0.5 ) * ( seed > 0.5 ? 0.94 : - 0.94 );
  // となりのマスの絵がにじまないよう、縁は使わない
  vAtlas = vec2( ( mod( cell, 8.0 ) + u ) / 8.0, 1.0 - ( floor( cell / 8.0 ) + 1.0 - uv.y * 0.965 ) / 2.0 );
  vTuft = vec4( v * mix( 0.75, 1.0, room ), iLook.x, iLook.z, fract( seed * 13.7 ) );
}
`;

/** 体の形も色も骨もちがう子 (ボス) の毛。面の向き・色の番号・骨の番号を、1 本ごとに持つ */
const COAT_VERTEX_PARS = TUFT_VERTEX_PARS
  .replaceAll(/\bi(Pos|Up|Face)\b/g, 't$1')
  .replace('attribute vec3 tPos, tUp, tFace, iSize, iLook, iHatA, iHatB;', `attribute vec3 iPos, iUp, iFace, iSize, iLook, iSkin, iCoat;
uniform mat4 uBones[ COAT_BONES ];
uniform vec3 uCoat[ 12 ];
varying vec3 vGap, vMid, vTip;`)
  .replace(/void growTuft\(\) \{/, `$&
  mat4 bone = uBones[ int( iCoat.y + 0.5 ) ];
  vec3 tPos = ( bone * vec4( iPos, 1.0 ) ).xyz, tUp = mat3( bone ) * iUp, tFace = mat3( bone ) * iFace;
  int dye = int( iCoat.x + 0.5 ) * 3;
  vGap = uCoat[ dye ]; vMid = uCoat[ dye + 1 ]; vTip = uCoat[ dye + 2 ];`)
  .replace(/vec3 skin = normalize\(.*\n/, 'vec3 skin = normalize( mat3( bone ) * iSkin );\n')
  .replace(/float room = .*\n/, 'float room = 1.0;\n');

const all = new Set(); // 作った材質ぜんぶ (画質の段が変わったら作り直す)
/** 材質の仕上げ。いちばん軽い段のときだけ、光の計算を軽い物に差しかえる */
function finish(m, key) {
  const edit = m.onBeforeCompile;
  m.onBeforeCompile = (s) => {
    edit(s);
    if (lite) liteLight(s);
  };
  m.customProgramCacheKey = () => `miku-${key}${lite ? '-lite' : ''}`;
  all.add(m);
  return m;
}

/** 毛糸の材質。色とゆれを 1 匹ごとに持つ。fuzz: 輪郭のふわふわした糸くず (半透明で重ねる)。bones: ボスの毛のときの、骨の数 */
function makeYarnMaterial(uniforms, fuzz, bones = 0) {
  const m = new THREE.MeshStandardMaterial({ map: assets.tex.tuft, roughness: 1, side: THREE.DoubleSide });
  if (fuzz) Object.assign(m, { transparent: true, depthWrite: false, forceSinglePass: true });
  else Object.assign(m, {
    alphaTest: 0.42,
    alphaToCoverage: true,
    // キャンバスの不透明度は足していく。前に何も描かれていない所 (地面や空は後から塗られる) でも、
    // ページの背景が透けて白い縁にならないように
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.ZeroFactor,
    blendSrcAlpha: THREE.OneFactor,
    blendDstAlpha: THREE.OneFactor,
  });
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\n${bones ? COAT_VERTEX_PARS.replace('COAT_BONES', bones) : TUFT_VERTEX_PARS}`)
      .replace('#include <uv_vertex>', `#include <uv_vertex>
        growTuft();
        vMapUv = vAtlas;`)
      .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = tuftNormal;')
      .replace('#include <begin_vertex>', 'vec3 transformed = tuftPos;')
      // 自分の体の影は毛の中までは落とさない (まだらな汚れに見える)。帽子や建物の影だけ受ける
      .replace('#include <shadowmap_vertex>', `
        #ifdef USE_SHADOWMAP
          worldPosition.xyz += normalize( mat3( modelMatrix ) * tuftSkin ) * 0.10;
        #endif
        #include <shadowmap_vertex>`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        ${bones ? 'varying vec3 vGap, vMid, vTip;' : 'uniform vec3 uGap, uMid, uTip;'}
        varying vec4 vTuft;`)
      .replace('#include <map_fragment>', `
        vec4 yarn = texture2D( map, vMapUv );
        // 小さく写るときは細かい明暗をならして、ちらつきを防ぐ
        float far = smoothstep( 6.0, 40.0, fwidth( vMapUv.y ) * 1024.0 );
        float fiber = mix( yarn.r, 0.55, far * 0.7 ) - 0.5;
        float soft = 0.75 + 0.25 * ( 1.0 - vTuft.y ); // 光のよく当たる上のほうは、明暗がやわらかい
        float tone = 0.50 + ( ( smoothstep( 0.0, 1.0, vTuft.x ) - 0.5 ) * 0.80 + fiber * 0.65 + ( vTuft.w - 0.5 ) * 0.14 ) * soft;
        float edge = 1.0 - abs( dot( normalize( vNormal ), normalize( vViewPosition ) ) );
        tone += 0.22 * edge * edge; // 輪郭は毛が光をすかして明るい
        tone = mix( tone, 0.6, far * 0.3 );
        tone = clamp( tone * mix( 0.80, 1.0, vTuft.y ), 0.0, 1.0 );
        vec3 wool = tone < 0.5 ? mix( uGap, uMid, tone * 2.0 ) : mix( uMid, uTip, tone * 2.0 - 1.0 );
        wool = mix( wool, mix( uTip, vec3( 1.0 ), 0.22 ), smoothstep( 0.22, 0.45, fiber ) * vTuft.x * 0.6 * vTuft.y ); // 1 本だけ光る細い糸 (遠くでは fiber が平らになって消える)
        wool *= 0.54 + 0.46 * vTuft.y;
        diffuseColor.rgb = wool;
        float peak = max( wool.r, max( wool.g, wool.b ) );
        diffuseColor.a = ${fuzz ? 'yarn.a * smoothstep( 0.25, 0.6, vTuft.x ) * 0.85' : 'yarn.a * ( 1.0 + 0.6 * far )'} * smoothstep( 1.0, 0.95, vTuft.x );
        ${fuzz ? SKIP_CLEAR : ''}
        totalEmissiveRadiance += diffuseColor.rgb * 0.045; // 夜でも何色か分かるように`)
      .replace('#include <normal_fragment_begin>',
        THREE.ShaderChunk.normal_fragment_begin.replace('normal *= faceDirection;', ''))
      // 手足や帽子の影は、毛が光をまわすのでうっすらとだけ落ちる
      .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replaceAll('? getShadow(', '? 0.55 + 0.45 * getShadow('))
      // 影は黒や灰色でなく、毛の中で光が何度もはねた、あざやかで濃い色へ
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        vec3 got = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse;
        float lit = max( got.r, max( got.g, got.b ) ) / peak;
        float dusk = 1.0 - smoothstep( 0.25, 0.95, lit * vTuft.y );
        vec3 deep = pow( diffuseColor.rgb / peak, vec3( 0.30 * dusk ) ) * mix( vec3( 1.0 ), vec3( 1.02, 0.91, 0.93 ), dusk );
        // 空の青い光がそのままのると黄色が緑ににごるので、陰では光の色みを弱める
        vec3 glow = got / max( diffuseColor.rgb, vec3( 0.004 ) );
        deep *= mix( vec3( 1.0 ), dot( glow, vec3( 0.30, 0.59, 0.11 ) ) / max( glow, vec3( 0.0001 ) ), 0.65 * dusk );
        reflectedLight.directDiffuse *= deep;
        reflectedLight.indirectDiffuse *= deep;`);
    if (bones) s.fragmentShader = s.fragmentShader.replaceAll(/\bu(Gap|Mid|Tip)\b/g, 'v$1');
    wrapLight(s, 0.5);
    addStageLight(s);
  };
  return finish(m, `yarn-${fuzz}-${bones}`);
}

/** 毛の下地。影だけは毛の厚みのぶん太らせて落とす */
function makeCoreMaterial(id) {
  const c = new THREE.Color(YARN[id].gap).lerp(new THREE.Color(YARN[id].mid), 0.5);
  const m = new THREE.MeshStandardMaterial({ color: c, roughness: 1 });
  m.onBeforeCompile = addStageLight; // 逆光のとき、毛のすきまから下地が黒い点に見えないように
  return finish(m, 'core');
}

function makeCoreDepth() {
  const m = new THREE.MeshDepthMaterial();
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', 'vec3 transformed = position + normal * 0.045;');
  };
  return m;
}

/** フェルト。縁に細かい毛羽の明るさをのせる */
function makeFelt(params, fuzz = 0.5, grain = 0.8) {
  const m = new THREE.MeshStandardMaterial({ map: assets.tex.felt, normalMap: assets.tex.feltNormal, roughness: 1, ...params });
  m.onBeforeCompile = (s) => {
    s.fragmentShader = s.fragmentShader
      .replace('#include <map_fragment>', `
        float fiber = texture2D( map, vMapUv ).r / 0.55;
        diffuseColor.rgb *= mix( 1.0, fiber, ${grain.toFixed(2)} );`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        float edge = 1.0 - saturate( dot( nonPerturbedNormal, normalize( vViewPosition ) ) );
        diffuseColor.rgb *= 1.0 + ${fuzz.toFixed(2)} * edge * edge * edge * fiber;
        totalEmissiveRadiance += diffuseColor.rgb * 0.045;`);
    wrapLight(s, 0.25);
    addStageLight(s);
  };
  return finish(m, `felt-${fuzz}-${grain}`);
}

/** 手足の縁にうっすら浮く毛羽。フェルトの絵の明るい繊維だけを、少しふくらませた面に重ねる */
function makeFeltFuzz(params = { color: FELT_RED }, glow = 'vec3( 0.95, 0.22, 0.20 )') {
  const m = new THREE.MeshStandardMaterial({ ...params, map: assets.tex.felt, roughness: 1, transparent: true, depthWrite: false });
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', 'vec3 transformed = position + normal * 0.007;');
    s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', `
      float fiber = texture2D( map, vMapUv * 0.9 ).r;
      float edge = 1.0 - abs( dot( normalize( vNormal ), normalize( vViewPosition ) ) );
      diffuseColor.rgb = mix( diffuseColor.rgb, ${glow}, 0.35 );
      float thin = mix( 0.42, 0.72, smoothstep( 0.35, 0.95, edge ) ); // 外へいくほど、まばらに
      diffuseColor.a = smoothstep( thin, thin + 0.22, fiber ) * ( 0.12 + 0.60 * edge );
      ${SKIP_CLEAR}`);
    wrapLight(s, 0.5);
  };
  return finish(m, `felt-fuzz-${glow}`);
}

const EYE_FRAGMENT = /* glsl */ `
  vec3 V = normalize( vEyeCam );
  vec3 P = normalize( vEyePos );
  vec3 N = normalize( vNormal );
  float outer = vEyeId < 0.5 ? - 1.0 : 1.0; // 顔の外がわの向き
  // 透明な殻をすかして、内がわの白い玉 (半径 0.93) を見る
  vec3 rd = refract( -V, P, 0.80 );
  float bq = dot( P, rd ), disc = bq * bq - 1.0 + 0.8649;
  float shell = smoothstep( 0.0, 0.05, disc ); // 0: 殻だけの透けた縁
  vec3 Q = normalize( P + rd * ( -bq - sqrt( max( disc, 0.0 ) ) ) );

  vec3 F = normalize( vec3( vLook, 1.0 ) );
  vec3 X = normalize( cross( vec3( 0.0, 1.0, 0.0 ), F ) );
  vec3 Y = cross( F, X );
  vec2 q = vec2( dot( Q, X ), dot( Q, Y ) );
  float front = dot( Q, F );
  float r = length( q );

  float sd = r - mix( 0.60, 0.34, uEyeMood.y ); // まる目 (びっくりで小さく)
  if ( uEyeMood.x > 0.01 ) { // にっこり: ∩ の形
    vec2 h = q - vec2( 0.0, -0.20 );
    float a = clamp( atan( h.x, h.y ), -1.25, 1.25 );
    float arc = length( h - 0.42 * vec2( sin( a ), cos( a ) ) ) - 0.115;
    sd = mix( sd, arc, uEyeMood.x );
  }
  if ( uEyeMood.z > 0.01 ) { // ぐるぐる
    float turn = atan( q.y, q.x ) / 6.2832 - outer * uSpin;
    float swirl = abs( fract( r / 0.24 + turn * outer ) - 0.5 ) * 0.24 - 0.060;
    sd = mix( sd, max( swirl, r - 0.70 ), uEyeMood.z );
  }
  if ( front < 0.0 ) sd = 1.0;
  float aa = fwidth( sd ) * 0.75 + 0.002;
  float pupil = ( 1.0 - smoothstep( -aa, aa, sd ) ) * shell;

  // 乳白色のプラスチック。下には毛の色、外がわには手足の赤がうつる
  vec3 pearl = mix( vec3( 0.62, 0.58, 0.69 ), vec3( 0.58, 0.56, 0.69 ), smoothstep( -0.6, 0.7, P.y ) );
  pearl = mix( pearl, uBounce, 0.55 * smoothstep( 0.05, -0.95, P.y ) );
  pearl = mix( pearl, vec3( 0.80, 0.22, 0.26 ), 0.40 * smoothstep( 0.70, 1.0, P.x * outer ) * smoothstep( 0.50, -0.30, P.y ) );
  // 前後の殻の合わせ目: 細い影と、ふちの光
  float seam = dot( P, SEAM_AXIS );
  pearl *= 1.0 - 0.16 * smoothstep( 0.035, 0.0, abs( seam + 0.015 ) ) - 0.12 * smoothstep( 0.03, 0.0, abs( seam + 0.175 ) );
  pearl = mix( pearl, vec3( 1.0 ), 0.55 * smoothstep( 0.05, 0.0, abs( seam + 0.09 ) ) );
  // 黒目をふちどる白い線
  pearl = mix( pearl, vec3( 1.0 ), 0.65 * ( 1.0 - smoothstep( 0.02, 0.05, sd ) ) );
  // 縁: 殻だけの明るい帯と、いちばん外の細い線
  float graze = 1.0 - abs( N.z );
  pearl = mix( vec3( 0.93, 0.91, 0.97 ), pearl, 0.35 + 0.65 * shell );
  pearl *= 1.0 - 0.30 * smoothstep( 0.72, 0.95, graze );
  diffuseColor.rgb = mix( pearl, vec3( 0.006 ), pupil );
  diffuseColor.a = 1.0 - 0.42 * ( 1.0 - shell ) * smoothstep( 0.45, 0.65, graze );
`;

/** 目玉。つやのある玉に黒目と、くっきりした映りこみを描く */
function makeEyeMaterial(uniforms, eye = EYE) {
  const m = new THREE.MeshStandardMaterial({ roughness: 0.10, metalness: 0, transparent: true }); // 縁の殻だけ少し透ける
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>
        uniform vec3 uEyeScale;
        uniform vec4 uPupil;
        varying vec3 vEyePos, vEyeCam;
        varying vec2 vLook;
        varying float vEyeId;`)
      .replace('#include <begin_vertex>', `
        vec3 eyeC = vec3( uv.x < 0.5 ? -${eye.x} : ${eye.x}, ${eye.y}, ${eye.z} );
        vec3 eyeP = position - eyeC;
        vEyeId = uv.x;
        vEyePos = eyeP / ${eye.r};
        // 真横から見たときは、手前の目の黒目が外がわへ転がって丸く見え、奥の目は手前の目のうしろに隠れる
        vec3 cam = ( inverse( modelMatrix ) * vec4( cameraPosition, 1.0 ) ).xyz;
        float sideways = cam.x / length( vec2( cam.x, cam.z - ${eye.z} ) );
        float outward = uv.x < 0.5 ? - 1.0 : 1.0;
        float profile = smoothstep( 0.62, 0.97, abs( sideways ) );
        bool nearEye = sideways * outward > 0.0;
        vLook = uv.x < 0.5 ? uPupil.xy : uPupil.zw;
        vLook.x += outward * profile * ( nearEye ? 0.42 : 0.95 );
        if ( ! nearEye ) eyeC.z -= profile * 0.066;
        vec3 transformed = eyeC * vec3( uEyeScale.x, 1.0, 1.0 ) + eyeP * uEyeScale; // 大きさが変わっても 2 つはくっついたまま
        vEyeCam = cam - transformed;`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        #define SEAM_AXIS vec3( 0.0, ${Math.sin(eye.tilt).toFixed(4)}, ${Math.cos(eye.tilt).toFixed(4)} )
        uniform vec3 uEyeMood, uBounce;
        uniform float uSpin;
        uniform mat3 normalMatrix;
        varying vec3 vEyePos, vEyeCam;
        varying vec2 vLook;
        varying float vEyeId;
        float pane( vec2 p, vec2 c, vec2 h, float soft ) {
          vec2 d = abs( p - c ) - h;
          return 1.0 - smoothstep( -soft, soft, max( d.x, d.y ) );
        }`)
      .replace('#include <map_fragment>', eye === EYE ? EYE_FRAGMENT : EYE_FRAGMENT.replace('vec3( 0.80, 0.22, 0.26 )', 'uBounce')) // 手足の赤がうつるのは、みくちゃんだけ
      .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
        radiance *= 0.05 + 0.5 * graze * graze; // 世界の映りこみは縁だけ強く (下で描く窓の光が主役)`)
      .replace('#include <emissivemap_fragment>', `
        // 窓の映りこみ。どの世界の光でも、黒目の上にくっきり出す
        vec3 Fv = normalize( normalMatrix * F );
        vec2 home = mix( vec2( 0.0, -0.10 ), Fv.xy * 0.88, smoothstep( -0.2, 0.3, Fv.z ) );
        vec2 nv = N.xy - home;
        nv.x += nv.y * 0.12;
        vec2 small = vec2( nv.x, nv.y + 0.12 * nv.x );
        float glint = pane( small, vec2( -0.15, 0.40 ), vec2( 0.115, 0.075 ), 0.020 );
        glint = max( glint, pane( small, vec2( 0.17, 0.41 ), vec2( 0.075, 0.065 ), 0.020 ) );
        glint *= 1.0 - 0.8 * uEyeMood.x;
        float arch = length( N.xy - vec2( home.x * 0.45, 0.0 ) );
        float glow = pane( vec2( N.x - home.x * 0.45, arch ), vec2( 0.0, 0.60 ), vec2( 0.46, 0.19 ), 0.07 ) * smoothstep( 0.20, 0.36, N.y ) * 0.85;
        float horizon = smoothstep( 0.03, -0.03, nv.y + 0.02 + 0.10 * nv.x * nv.x );
        totalEmissiveRadiance += vec3( 1.0, 0.99, 0.98 ) * max( glint * 1.15, glow * ( 1.0 - pupil ) );
        totalEmissiveRadiance += pupil * horizon * ( vec3( 0.030 ) + uBounce * 0.10 * smoothstep( - 0.15, - 0.65, nv.y ) );
        totalEmissiveRadiance += pearl * ( 1.0 - pupil ) * 0.12; // 乳白色の透けた明るさ
      `)
      // 光が玉の中をまわるので、手足の影はうっすらとだけ落ち、下がわも暗く沈まない
      .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replaceAll('? getShadow(', '? 0.6 + 0.4 * getShadow('))
      .replace('#include <normal_fragment_maps>', 'normal = normalize( normal + 0.8 * ( viewMatrix * vec4( 0.0, 1.0, 0.0, 0.0 ) ).xyz );');
    wrapLight(s, 0.6);
  };
  return finish(m, eye === EYE ? 'eye' : `eye-${eye.x}-${eye.y}`);
}

// ---------------------------------------------------------------------------
// 読みこみ
// ---------------------------------------------------------------------------

/** 点の表 (Roots / Hat_*_Fluff) と ふさの形 から、まとめて描ける 1 つの形を作る */
const TABLE = { iPos: 'position', iUp: '_up', iFace: '_face', iSize: '_size', iLook: '_look', iHatA: '_hata', iHatB: '_hatb' };
function plant(tuft, table, from = 0, count = Infinity, src = TABLE) {
  const geo = new THREE.InstancedBufferGeometry();
  geo.index = tuft.index;
  for (const k of ['position', 'normal', 'uv']) geo.setAttribute(k, tuft.attributes[k]);
  const to = Math.min(from + count, table.attributes.position.count);
  for (const [name, key] of Object.entries(src)) {
    const { array, itemSize } = table.attributes[key];
    geo.setAttribute(name, new THREE.InstancedBufferAttribute(array.subarray(from * itemSize, to * itemSize), itemSize));
  }
  geo.instanceCount = to - from;
  geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.8, 0), 1.2);
  return geo;
}

function prepare(gltf) {
  const node = {};
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse((o) => { node[o.name] = o; });
  const geo = (n) => node[n].geometry;
  const tex = {};
  const take = (name, map, normal) => {
    for (const [key, t] of [[name, map], [`${name}Normal`, normal]]) {
      if (!t) continue;
      t.colorSpace = THREE.NoColorSpace; // 中身は色ではなく明るさの表
      t.anisotropy = 4;
      tex[key] = t;
    }
  };
  take('tuft', node.Tuft.material.map, node.Tuft.material.normalMap);
  take('felt', node.Mouth.material.map, node.Mouth.material.normalMap);
  take('straw', node.Hat_straw_Weave.material.map, node.Hat_straw_Weave.material.normalMap);
  assets = { tex, hats: {}, core: {}, lib: {}, tufts: { high: geo('Tuft'), low: geo('TuftLow') } };

  assets.bodyGeo = geo('Body');
  assets.eyeGeo = geo('Eyes');
  assets.mouthGeo = geo('Mouth');
  assets.mouthIndex = node.Mouth.morphTargetDictionary;
  const roots = geo('Roots');
  const wispFrom = roots.attributes._look.array.findIndex((v, i) => i % 3 === 2 && v > 0.5) / 3 | 0; // 表は毛束が先、糸くずが後
  assets.fur = {}, assets.fuzz = {};
  for (const [q, o] of Object.entries(QUALITY)) {
    assets.fur[q] = plant(geo(o.tuft), roots, 0, Math.min(o.tufts, wispFrom));
    assets.fuzz[q] = plant(geo(o.tuft), roots, wispFrom, o.wisps);
  }

  // 骨は「回転なし・場所だけ」に作り直す (動かす式を左右・親子で同じにするため)
  assets.limbGeo = geo('Limbs');
  assets.bones = node.Limbs.skeleton.bones.map((bone) => ({
    name: bone.name,
    parent: bone.parent.isBone ? bone.parent.name : null,
    pos: bone.getWorldPosition(new THREE.Vector3()),
  }));

  for (const { id } of COLORS) assets.core[id] = makeCoreMaterial(id);
  const solid = { vertexColors: true };
  assets.lib = {
    coreDepth: makeCoreDepth(),
    limb: { high: makeFelt({ color: FELT_RED }, 0.8, 1), low: makeFelt({ color: FELT_RED, normalMap: null }, 0.8, 1) },
    limbFuzz: makeFeltFuzz(),
    mouth: makeFelt({ color: FELT_WHITE, emissive: 0xffffff, emissiveIntensity: 0.07, normalScale: new THREE.Vector2(0.6, 0.6) }, 0.2, 0.5),
    Soft: makeFelt(solid, 0.6),
    Shiny: finish(new THREE.MeshStandardMaterial({ ...solid, roughness: 0.26, metalness: 0.12 }), 'plain'),
    Weave: finish(new THREE.MeshStandardMaterial({ ...solid, map: tex.straw, normalMap: tex.strawNormal, roughness: 0.75, side: THREE.DoubleSide }), 'plain'),
  };
  for (const { id } of HATS) {
    const parts = Object.values(node).filter((o) => o.name.startsWith(`Hat_${id}_`));
    assets.hats[id] = parts.map((o) => {
      const kind = o.name.split('_').pop();
      return kind === 'Fluff'
        ? { kind, high: plant(geo('Tuft'), o.geometry), low: plant(geo('TuftLow'), o.geometry) }
        : { kind, geo: o.geometry };
    });
  }
}

/**
 * みくちゃんと同じ毛糸・フェルトで、ほかの子 (ボス) を作るための材料。loadMikuchan() のあとで使う
 * coat(uniforms, 糸くずか, 骨の数): 毛の材質。plant(表, 'high' | 'low', 何本目から, 本数): 毛の形
 * eye(uniforms, 場所と大きさ): 目玉の材質。eyeGeo・eyeAt は、みくちゃんの目玉の形と場所
 */
export const yarnKit = () => ({
  felt: assets.lib.Soft,
  feltFuzz: () => makeFeltFuzz({ vertexColors: true }, 'diffuseColor.rgb * 1.6 + 0.06'),
  cloth: (map, normalMap) => makeFelt({ vertexColors: true, map, normalMap, normalScale: new THREE.Vector2(1.1, 1.1) }, 0.7, 1),
  finish,
  coat: makeYarnMaterial,
  eye: makeEyeMaterial,
  eyeGeo: assets.eyeGeo,
  eyeAt: EYE,
  plant: (table, tuft, from, count) => plant(assets.tufts[tuft], table, from, count, { iPos: 'position', iUp: '_up', iFace: '_face', iSize: '_size', iLook: '_look', iSkin: '_skin', iCoat: '_coat' }),
  drop: (m) => { all.delete(m); m.dispose(); },
  order: YARN_ORDER,
});

export function loadMikuchan(onProgress = () => {}) {
  loading ??= new GLTFLoader()
    .loadAsync(MODEL_URL, (e) => e.total && onProgress(Math.min(0.95, e.loaded / e.total)))
    .then(prepare)
    .catch((err) => { loading = null; throw err; });
  return loading.then(() => onProgress(1));
}

// ---------------------------------------------------------------------------
// 1 匹
// ---------------------------------------------------------------------------

const approach = (from, to, rate, dt) => from + (to - from) * (1 - Math.exp(-rate * dt));
const TAU = Math.PI * 2;

export function createMikuchan({ color = 'pink', hat = 'none', quality = 'high' } = {}) {
  const root = new THREE.Group();
  root.name = 'Mikuchan';
  const rig = new THREE.Group();
  root.add(rig);

  const yarnUniforms = {
    uHatA: { value: new THREE.Vector3() }, uHatB: { value: new THREE.Vector3() },
    uSway: { value: new THREE.Vector3() }, uTime: { value: Math.random() * 10 },
    uWidth: { value: 1 }, uFloor: { value: 1 },
    uGap: { value: new THREE.Color() }, uMid: { value: new THREE.Color() }, uTip: { value: new THREE.Color() },
  };
  // 帽子のふわふわは、色だけ白くした同じ毛糸
  const fluffUniforms = {
    ...yarnUniforms,
    uHatA: { value: new THREE.Vector3() }, uHatB: { value: new THREE.Vector3() }, uFloor: { value: 0 }, uWidth: { value: 1 },
    uGap: { value: new THREE.Color(WHITE_YARN.gap) }, uMid: { value: new THREE.Color(WHITE_YARN.mid) }, uTip: { value: new THREE.Color(WHITE_YARN.tip) },
  };
  const eyeUniforms = {
    uPupil: { value: new THREE.Vector4(PUPIL_REST.x, PUPIL_REST.y, -PUPIL_REST.x, PUPIL_REST.y) },
    uEyeMood: { value: new THREE.Vector3() }, uSpin: { value: 0 },
    uEyeScale: { value: new THREE.Vector3(1, 1, 1) }, uBounce: { value: new THREE.Color() },
  };
  const own = []; // この 1 匹だけが持つ材質
  const makeOwn = (make, ...args) => {
    const m = make(...args);
    own.push(m);
    return m;
  };
  let fluffMat = null; // 帽子のふわふわ。使うまで作らない

  const mesh = (geo, mat, { cast = true, parent = rig } = {}) => {
    const m = new THREE.Mesh(geo, mat);
    m.castShadow = cast;
    m.receiveShadow = true;
    parent.add(m);
    return m;
  };

  const body = mesh(assets.bodyGeo, assets.core.pink);
  body.customDepthMaterial = assets.lib.coreDepth;
  const fur = mesh(assets.fur.high, makeOwn(makeYarnMaterial, yarnUniforms, false), { cast: false });
  const mouth = mesh(assets.mouthGeo, assets.lib.mouth);
  fur.renderOrder = YARN_ORDER;
  const eyes = mesh(assets.eyeGeo, makeOwn(makeEyeMaterial, eyeUniforms));
  const fuzz = mesh(assets.fuzz.high, makeOwn(makeYarnMaterial, yarnUniforms, true), { cast: false }); // 半透明どうしは作った順に描かれるので、目玉より後

  const limbs = new THREE.SkinnedMesh(assets.limbGeo, assets.lib.limb.high);
  limbs.castShadow = limbs.receiveShadow = true;
  limbs.frustumCulled = false;
  const bones = {};
  const list = assets.bones.map(({ name, pos }) => {
    const b = new THREE.Bone();
    b.name = name;
    b.position.copy(pos);
    bones[name] = b;
    return b;
  });
  const skeleton = new THREE.Skeleton(list, assets.bones.map(({ pos }) => new THREE.Matrix4().makeTranslation(-pos.x, -pos.y, -pos.z)));
  for (const { name, parent, pos } of assets.bones) {
    bones[name].userData.rest = bones[name].position.clone();
    if (!parent) { limbs.add(bones[name]); continue; }
    bones[parent].add(bones[name]);
    bones[name].position.copy(pos).sub(assets.bones.find((o) => o.name === parent).pos);
  }
  limbs.bind(skeleton, new THREE.Matrix4());
  rig.add(limbs);
  const limbFuzz = new THREE.SkinnedMesh(assets.limbGeo, assets.lib.limbFuzz);
  limbFuzz.receiveShadow = true;
  limbFuzz.frustumCulled = false;
  limbFuzz.bind(skeleton, new THREE.Matrix4());
  limbs.add(limbFuzz);

  // 帽子は頭のてっぺんを軸に、少し遅れて揺れる
  const HAT_PIVOT = new THREE.Vector3(0, 1.1, -0.12);
  const hatPivot = new THREE.Group();
  hatPivot.position.copy(HAT_PIVOT);
  const hatRoot = new THREE.Group();
  hatRoot.position.copy(HAT_PIVOT).negate();
  hatPivot.add(hatRoot);
  rig.add(hatPivot);

  const state = {
    color, hat, quality, mood: MOODS.normal,
    phase: Math.random() * TAU, time: Math.random() * 20,
    run: 0, air: 0, cheer: 0, squash: 0,
    vel: new THREE.Vector2(), acc: new THREE.Vector2(), hatTilt: new THREE.Vector2(), hatVel: new THREE.Vector2(),
    sway: new THREE.Vector2(), swayVel: new THREE.Vector2(),
    pupils: [0, 1].map(() => ({ p: PUPIL_REST.clone(), v: new THREE.Vector2() })),
    moods: { happy: 0, surprised: 0, dizzy: 0 },
    eyeScale: 1,
  };

  function buildHat() {
    hatRoot.clear();
    for (const part of assets.hats[state.hat] ?? []) {
      if (part.kind === 'Fluff') {
        fluffUniforms.uWidth.value = state.quality === 'high' ? 1 : 1.25;
        fluffMat ??= makeOwn(makeYarnMaterial, fluffUniforms, false);
        mesh(part[state.quality === 'high' ? 'high' : 'low'], fluffMat, { cast: false, parent: hatRoot }).renderOrder = YARN_ORDER;
      } else {
        mesh(part.geo, assets.lib[part.kind], { parent: hatRoot });
      }
    }
    // HATS の並び (none を除く 6 つ) = 毛に書きこんだ「つぶれる量」の並び
    const k = HATS.findIndex((h) => h.id === state.hat) - 1;
    yarnUniforms.uHatA.value.set(+(k === 0), +(k === 1), +(k === 2));
    yarnUniforms.uHatB.value.set(+(k === 3), +(k === 4), +(k === 5));
  }

  const api = {
    root,
    body, // 毛の下の体。広報ちゃんが手でさわるときに使う
    setColor(id) {
      const c = YARN[id];
      if (!c) return;
      state.color = id;
      body.material = assets.core[id];
      yarnUniforms.uGap.value.set(c.gap);
      yarnUniforms.uMid.value.set(c.mid);
      yarnUniforms.uTip.value.set(c.tip);
      eyeUniforms.uBounce.value.set(c.tip);
    },
    setHat(id) {
      state.hat = assets.hats[id] ? id : 'none';
      buildHat();
    },
    setMood(id) {
      state.mood = MOODS[id] ?? MOODS.normal;
    },
    setQuality(q) {
      state.quality = QUALITY[q] ? q : 'high';
      fur.geometry = assets.fur[state.quality];
      fuzz.geometry = assets.fuzz[state.quality];
      yarnUniforms.uWidth.value = QUALITY[state.quality].width;
      limbs.material = assets.lib.limb[state.quality === 'high' ? 'high' : 'low'];
      limbFuzz.visible = state.quality === 'high';
      fuzz.visible = QUALITY[state.quality].wisps > 0;
      if (lite !== (state.quality === 'lite')) {
        lite = !lite;
        for (const m of all) m.needsUpdate = true;
      }
      buildHat();
    },
    update(dt, pose = {}) {
      dt = Math.min(dt, 0.05);
      if (dt > 0) step(state, dt, pose);
      applyPose();
    },
    dispose() {
      root.removeFromParent();
      skeleton.dispose();
      for (const m of own) {
        all.delete(m);
        m.dispose();
      }
    },
  };

  /** 状態を進める */
  function step(s, dt, { vx = 0, vy = 0, airborne = false, running = false, squash = 0, gait = 1, cheer = 0 }) {
    s.time += dt;
    s.phase += dt * TAU * 2.6 * gait * (running ? 1 : 0);
    s.run = approach(s.run, running && !airborne ? 1 : 0, 14, dt);
    s.air = approach(s.air, airborne ? 1 : 0, 16, dt);
    s.cheer = approach(s.cheer, cheer, 14, dt);
    s.squash = approach(s.squash, squash, 40, dt);
    for (const k of Object.keys(s.moods)) s.moods[k] = approach(s.moods[k], s.mood.mouth === k ? 1 : 0, 16, dt);
    s.eyeScale = approach(s.eyeScale, s.mood.eyeScale, 14, dt);

    // 加速度 (急な変化はほどほどに丸める)
    const ax = THREE.MathUtils.clamp((vx - s.vel.x) / dt, -160, 160);
    const ay = THREE.MathUtils.clamp((vy - s.vel.y) / dt, -160, 160);
    s.vel.set(vx, vy);
    s.acc.set(approach(s.acc.x, ax, 30, dt), approach(s.acc.y, ay, 30, dt));
    const stepBob = s.run * Math.sin(s.phase * 2) * 26; // 走る上下動も目と毛をゆらす

    // 毛: 動いた向きと反対へなびく
    spring(s.sway, s.swayVel, -vx * 0.035 - s.acc.x * 0.006, -vy * 0.03 - (s.acc.y + stepBob) * 0.004, 260, 15, dt);
    s.sway.clampLength(0, 1.1);
    // 帽子
    spring(s.hatTilt, s.hatVel, -s.acc.x * 0.0022 - vx * 0.008, -(s.acc.y + stepBob) * 0.0016, 320, 13, dt);
    s.hatTilt.clampScalar(-0.3, 0.3);
    // 黒目: 殻の中で転がるおはじき。壁に当たると跳ね返る
    s.pupils.forEach(({ p, v }, i) => {
      const inward = i === 0 ? 1 : -1;
      const wob = i === 0 ? 1 : 0.86; // 左右がぴったりそろわないように
      v.x += ((PUPIL_REST.x * inward - p.x) * 70 * wob - v.x * 5.5 - s.acc.x * 0.42) * dt;
      v.y += ((PUPIL_REST.y - p.y) * 70 * wob - v.y * 5.5 - (s.acc.y + stepBob * 0.5) * 0.34) * dt;
      p.addScaledVector(v, dt);
      const d = p.length();
      if (d > PUPIL_RANGE) {
        p.multiplyScalar(PUPIL_RANGE / d);
        const out = v.dot(p) / PUPIL_RANGE;
        if (out > 0) v.addScaledVector(p, (-1.5 * out) / PUPIL_RANGE);
      }
    });
  }

  /** 状態 → 見た目 */
  function applyPose() {
    const s = state;
    const { happy, surprised, dizzy } = s.moods;
    const t = s.time;
    const wave = Math.sin(s.phase);
    const idle = 1 - s.run;
    const flat = Math.max(0, s.squash);

    // 体: つぶれ・のび・上下動・よろめき
    const breath = idle * (1 - s.air) * (Math.sin(t * 2.4) * 0.012 + happy * Math.abs(Math.sin(t * 6.5)) * 0.03);
    const sy = s.squash >= 0 ? 1 - 0.56 * s.squash : 1 - 0.7 * s.squash;
    const sxz = s.squash >= 0 ? 1 + 0.24 * s.squash : 1 + 0.42 * s.squash;
    const hop = s.run * Math.abs(wave) * 0.065;
    rig.scale.set(sxz - breath * 0.6, sy + breath + surprised * 0.045, sxz - breath * 0.6);
    rig.position.set(0, hop + happy * idle * (1 - s.air) * Math.abs(Math.sin(t * 6.5)) * 0.05, 0);
    rig.rotation.set(
      s.run * 0.07 + s.air * -0.05 + dizzy * 0.07 * Math.sin(t * 3.1),
      s.run * 0.05 * wave,
      s.run * 0.045 * wave - THREE.MathUtils.clamp(s.vel.x * 0.012, -0.2, 0.2) + dizzy * 0.10 * Math.cos(t * 3.1),
    );

    // 目玉は体がつぶれても丸いまま
    eyeUniforms.uEyeScale.value.set(1 / rig.scale.x, 1 / rig.scale.y, 1 / rig.scale.z)
      .multiplyScalar(s.eyeScale);
    const [l, r] = s.pupils;
    eyeUniforms.uPupil.value.set(l.p.x, l.p.y, r.p.x, r.p.y).multiplyScalar(1 - 0.8 * Math.max(happy, dizzy));
    eyeUniforms.uEyeMood.value.set(happy, surprised, dizzy);
    eyeUniforms.uSpin.value = (t * 0.9) % 1;

    // つぶれたとき、手足と口まで紙のように薄くならないようにする
    const thick = 1 + flat * 0.75;
    limbs.scale.set(1 - flat * 0.17, thick, 1);
    limbs.position.y = BODY_CENTER * (1 - thick);
    mouth.scale.y = thick;
    mouth.position.y = 0.6 * (1 - thick);

    for (const [k, i] of Object.entries(assets.mouthIndex)) mouth.morphTargetInfluences[i] = s.moods[k];

    yarnUniforms.uTime.value = t;
    yarnUniforms.uSway.value.set(s.sway.x, s.sway.y, -s.run * 0.16);
    hatPivot.rotation.set(s.hatTilt.y, 0, -s.hatTilt.x);
    hatPivot.position.y = HAT_PIVOT.y + Math.max(0, -s.hatTilt.y) * 0.25
      + (HATS_ON_EYES.has(s.hat) ? EYE.r * Math.max(0, s.eyeScale / rig.scale.y - 1) : 0);

    // 手足。side = +1 が x プラス側。up は先を上へ、fore は先を前へ
    for (const [tag, side] of [['R', 1], ['L', -1]]) {
      const turn = (name, up, fore = 0) => bones[name].rotation.set(0, -side * fore, side * up);
      const beat = wave * side;
      const flap = Math.sin(t * 15 + side) * s.cheer;
      turn(`Claw${tag}`,
        s.cheer * 0.26 + flap * 0.20 + s.air * (0.20 + 0.10 * Math.sin(t * 20)) + happy * 0.08 + surprised * 0.16 - dizzy * 0.55
          + s.run * 0.10 * beat - flat * 0.75 + idle * 0.03 * Math.sin(t * 2.4 + side),
        s.run * 0.24 * beat + s.cheer * 0.18 + dizzy * 0.12 * Math.sin(t * 4 + side));
      const claw = bones[`Claw${tag}`];
      claw.position.copy(claw.userData.rest);
      claw.position.x += side * (0.075 * s.cheer + 0.04 * Math.max(s.air, surprised)); // 上げた手が目玉にぶつからないように外へ
      claw.position.y += 0.05 * s.cheer;
      // はさみをちょきちょき。もとの形が開いた姿なので、マイナスで閉じる (-0.17 で先がふれる)
      const snip = s.cheer * (-0.04 + 0.13 * Math.sin(t * 15)) - idle * (1 - s.cheer) * 0.17 * Math.max(0, Math.sin(t * 1.9 + side * 0.8)) ** 6 * Math.abs(Math.sin(t * 9)) + s.air * 0.1;
      turn(`Claw${tag}_A`, snip - 0.06 * dizzy);
      turn(`Claw${tag}_B`, -snip);
      turn(`Leg${tag}`, s.air * -0.16 + flat * 0.30 + surprised * 0.08, s.run * 0.10 * beat);
      for (let i = 0; i < 3; i++) {
        const p = s.phase + (i * TAU) / 3 + (side > 0 ? 0 : Math.PI);
        turn(`Leg${tag}_${i + 1}`,
          s.run * 0.40 * Math.max(0, Math.sin(p)) + s.air * ((1 - i) * 0.16 + 0.10 * Math.sin(t * 22 + i * 2)) + idle * 0.02 * Math.sin(t * 2.4 + i),
          s.run * 0.42 * Math.cos(p) - s.air * 0.15);
      }
    }
  }

  api.setColor(color);
  state.hat = assets.hats[hat] ? hat : 'none';
  api.setQuality(quality);
  applyPose();
  return api;
}

function spring(p, v, tx, ty, k, c, dt) {
  v.x += ((tx - p.x) * k - v.x * c) * dt;
  v.y += ((ty - p.y) * k - v.y * c) * dt;
  p.addScaledVector(v, dt);
}
