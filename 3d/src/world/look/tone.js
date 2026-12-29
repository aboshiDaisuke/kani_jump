// 光の表を書くための、小さな関数。
import * as THREE from 'three';

/** 方角 az (度。0 = 正面の奥、90 = 右) と高さ el から、太陽への向きを作る */
export const toward = (az, el) => {
  const a = (az * Math.PI) / 180, e = (el * Math.PI) / 180;
  return new THREE.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e));
};
export const c = (hex) => new THREE.Color(hex);
/** 空の絵への掛け率。1 をこえてもよい */
export const rgb = (r, g, b) => new THREE.Color(r, g, b);
