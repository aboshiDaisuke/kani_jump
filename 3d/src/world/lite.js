// いちばん軽い段 ('lite') の光の計算。みくちゃんの毛も、世界の材質も、これを使う。
//
// ふだんは空の絵から光を何度も読む (1 点につき十数回)。弱いパソコンやスマホではこれが重いので、
// 空からの光を「上・横・下」の 3 色にまとめておき、つやの計算も省く。色と明るさは、ふだんの絵とほぼ同じになる。
import * as THREE from 'three';

/** world.js が、いまの世界に合わせて毎フレーム入れる */
export const ambient = {
  uAmbUp: { value: new THREE.Color() },
  uAmbSide: { value: new THREE.Color() },
  uAmbDown: { value: new THREE.Color() },
};

/** 材質のシェーダーを軽い計算に差しかえる。ほかの差しかえが済んだあとに呼ぶ */
export function liteLight(shader) {
  Object.assign(shader.uniforms, ambient);
  shader.fragmentShader = shader.fragmentShader
    .replace('#include <common>', '#include <common>\nuniform vec3 uAmbUp, uAmbSide, uAmbDown;')
    .replace('#include <lights_physical_pars_fragment>', THREE.ShaderChunk.lights_physical_pars_fragment)
    .replace('vec3 specularBRDF = BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );', 'vec3 specularBRDF = vec3( 0.0 );')
    .replace('vec3 F = F_Schlick( material.specularColor, material.specularF90, dotVH );', 'vec3 F = vec3( 0.04 );')
    .replace('#include <lights_fragment_maps>', `
      float upness = dot( geometryNormal, viewMatrix[ 1 ].xyz );
      iblIrradiance += PI * mix( uAmbSide, upness > 0.0 ? uAmbUp : uAmbDown, upness * upness );`)
    .replace('#include <lights_fragment_end>', `
      reflectedLight.indirectDiffuse += ( irradiance + iblIrradiance ) * RECIPROCAL_PI * 0.96 * material.diffuseContribution;
      reflectedLight.indirectSpecular += iblIrradiance * RECIPROCAL_PI * mix( vec3( 0.03 ), material.diffuseColor, material.metalness );`);
}
