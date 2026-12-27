// 光の計算を、答えを変えずに軽くする。見た目は変わらない (丸めの差で、色が 1/255 ちがう点がまれに出るだけ)。
//
// 重さのほとんどは「1 点ごとの光の計算」で、描く点の数だけくり返される。three.js の式には、
// 結果が 0 と決まっている計算や、同じ値の求め直しがあるので、そこだけを差しかえる。three.js を新しくしたときに
// 式の形が変わっていたら、だまって元の重さに戻らないよう、読みこみで止める。
import * as THREE from 'three';

const { ShaderChunk } = THREE;
const CALL = 'RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );';

/** source の from より後ろで、最初に出てくる a を b にする */
function swap(source, from, a, b) {
  const start = source.indexOf(from);
  const at = start < 0 ? -1 : source.indexOf(a, start);
  if (at < 0) throw new Error(`three.js の光の計算の形が変わった: ${from}`);
  return source.slice(0, at) + b + source.slice(at + a.length);
}

// 点光源の光が届かない点では、つやの計算をしない (昼の世界では、点光源はいつも消えている)
ShaderChunk.lights_fragment_begin = swap(ShaderChunk.lights_fragment_begin, 'getPointLightInfo(', CALL, `if ( directLight.visible ) ${CALL}`);

// 影のふちのぼかし。5 か所の向きは、1 つの角度から決まった角度だけ回した物なので、sin と cos は 1 回ずつで足りる
{
  const name = 'shadowmap_pars_fragment';
  let s = swap(ShaderChunk[name], 'float phi = interleavedGradientNoise', '* PI2;', '* PI2;\n vec2 turn = vec2( cos( phi ), sin( phi ) );');
  for (let i = 0; i < 5; i++) {
    const r = Math.sqrt((i + 0.5) / 5);
    const [c, n] = [Math.cos(i * 2.399963229728653) * r, Math.sin(i * 2.399963229728653) * r].map((v) => v.toFixed(9));
    s = swap(s, 'vec2 turn = vec2(', `vogelDiskSample( ${i}, 5, phi )`, `vec2( turn.x * (${c}) - turn.y * (${n}), turn.y * (${c}) + turn.x * (${n}) )`);
  }
  ShaderChunk[name] = s;
}

// 空の映りこみ。ぼけ具合のちがう 2 枚を混ぜるとき、「立方体のどの面のどこか」は同じなので 1 度だけ求める。
// この絵には縮小版がないので、かたむきを渡す読み方 (遅い) ではなく、段を決めた読み方 (速い) で同じ色になる
ShaderChunk.cube_uv_reflection_fragment = swap(ShaderChunk.cube_uv_reflection_fragment, 'vec4 textureCubeUV(', 'vec4 textureCubeUV(', /* glsl */ `
	vec3 cubeUVAt( sampler2D envMap, vec2 base, vec2 tile, float mipInt ) {
		float size = exp2( max( mipInt, cubeUV_minMipLevel ) );
		highp vec2 uv = base * ( size - 2.0 ) + 1.0 + tile * size;
		uv.x += max( cubeUV_minMipLevel - mipInt, 0.0 ) * 3.0 * cubeUV_minTileSize;
		uv.y += 4.0 * ( exp2( CUBEUV_MAX_MIP ) - size );
		return textureLod( envMap, uv * vec2( CUBEUV_TEXEL_WIDTH, CUBEUV_TEXEL_HEIGHT ), 0.0 ).rgb;
	}
	vec4 textureCubeUV( sampler2D envMap, vec3 sampleDir, float roughness ) {
		float mip = clamp( roughnessToMip( roughness ), cubeUV_m0, CUBEUV_MAX_MIP );
		float mipF = fract( mip );
		float mipInt = floor( mip );
		float face = getFace( sampleDir );
		vec2 base = getUV( sampleDir, face );
		vec2 tile = face > 2.0 ? vec2( face - 3.0, 1.0 ) : vec2( face, 0.0 );
		vec3 color = cubeUVAt( envMap, base, tile, mipInt );
		if ( mipF > 0.0 ) color = mix( color, cubeUVAt( envMap, base, tile, mipInt + 1.0 ), mipF );
		return vec4( color, 1.0 );
	}
	vec4 textureCubeUVOriginal(`);

/** 透けて何も見えない点は、光を計算する前にやめる。半透明で重ねる材質の、不透明度が決まった直後に入れる */
export const SKIP_CLEAR = 'if ( diffuseColor.a < 0.0008 ) discard;';

/** 太陽に背を向けた面では、影の絵も読まない。光がまわりこむ材質 (毛やフェルト) には使えない */
export function skipUnlit(shader) {
  let s = ShaderChunk.lights_fragment_begin;
  s = swap(s, 'getDirectionalLightInfo(', '( directLight.visible && receiveShadow )', '( receiveShadow && dot( geometryNormal, directLight.direction ) > 0.0 )');
  s = swap(s, 'getDirectionalLightInfo(', CALL, `if ( dot( geometryNormal, directLight.direction ) > 0.0 ) ${CALL}`);
  shader.fragmentShader = shader.fragmentShader.replace('#include <lights_fragment_begin>', s);
}
