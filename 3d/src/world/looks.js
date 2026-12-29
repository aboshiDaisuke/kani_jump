// 世界ごとの光・空気・色の表。数値だけを書く。
import * as THREE from 'three';

import { toward, c } from './look/tone.js';
import * as kyoto from './look/kyoto.js';
import * as paris from './look/paris.js';
import * as newyork from './look/newyork.js';
import * as cyber from './look/cyber.js';

/**
 * sun: 影を落とす光 / shadow: 影の濃さ (影の中でもみくちゃんが沈まない濃さ) / env: 空からの光の強さ / sky・floor・fill: 上下からの補助光
 * haze: 霧の濃さ (1/m) / hazeTint: 地平線の空の色への掛け率 / glow・local: 明かりのついた面、頂点に焼いた明かり
 * moon: 月の濃さ / shade: 足もとの陰の色 / skyGain: 空の絵の明るさ
 * lamp: みくちゃんのそばに置く点光源 (夜に色が沈まないように)
 * rim・back・key: みくちゃんだけに当てる光 (mikuchan.js の stageLight)。太陽の側のふち、反対側のふち、顔
 */
export const LOOKS = {
  kyoto: kyoto.day, paris: paris.day, newyork: newyork.day, cyber: cyber.day, // 追加の世界は look/ に 1 つずつ
  beach: {
    sun: toward(152, 47), sunColor: c('#fff1d6'), sunPower: 3.5,
    shadow: 0.92, env: 0.85, sky: c('#bfe0ff'), floor: c('#e6cfa4'), fill: 0.55, bounce: c('#c9ad7e'),
    haze: 0.0060, hazeTint: c('#ffffff'), hazeSun: 1.05, moon: 0, shade: c('#1d1408'), skyLow: c('#ffffff'), skyTop: c('#ffffff'), skyGain: 1.22, exposure: 1.0, glow: 0.35, local: 0.0, wind: 1.0,
    lamp: c('#ffffff'), lampPower: 0,
    rim: c('#fff0cf'), rimPower: 0.9, back: c('#8fd2ff'), backPower: 0.35, key: c('#fff6ea'), keyPower: 0.0,
  },
  gotanda: { // 晴れた春の朝
    sun: toward(146, 44), sunColor: c('#ffeccb'), sunPower: 4.2,
    shadow: 0.76, env: 1.3, sky: c('#cfe4ff'), floor: c('#cdb9a8'), fill: 0.85, bounce: c('#8d8580'),
    haze: 0.0056, hazeTint: c('#eaf2ff'), hazeSun: 1.12, moon: 0, shade: c('#000000'), skyLow: c('#eaf2ff'), skyTop: new THREE.Color(0.86, 1.02, 1.22), skyGain: 1.24, exposure: 1.0, glow: 0.55, local: 0.3, wind: 0.8,
    lamp: c('#ffffff'), lampPower: 0,
    rim: c('#ffe2b8'), rimPower: 0.95, back: c('#a4d0ff'), backPower: 0.4, key: c('#fff3e8'), keyPower: 0.0,
  },
  town: {
    sun: toward(150, 40), sunColor: c('#ffd29a'), sunPower: 4.6,
    shadow: 0.78, env: 1.25, sky: c('#dbe6f7'), floor: c('#d2b08e'), fill: 0.8, bounce: c('#8d8176'),
    haze: 0.0068, hazeTint: c('#fff2e2'), hazeSun: 1.2, moon: 0, shade: c('#000000'), skyLow: c('#ffffff'), skyTop: c('#ffffff'), skyGain: 1.18, exposure: 1.0, glow: 0.65, local: 0.35, wind: 0.6,
    lamp: c('#ffffff'), lampPower: 0,
    rim: c('#ffc47e'), rimPower: 1.0, back: c('#a4c6ff'), backPower: 0.4, key: c('#fff0de'), keyPower: 0.0,
  },
  festival: {
    sun: toward(-158, 58), sunColor: c('#ffc890'), sunPower: 1.7,
    shadow: 0.7, env: 1.6, sky: c('#5668b8'), floor: c('#7a4a2c'), fill: 0.75, bounce: c('#3a2a20'),
    haze: 0.0072, hazeTint: c('#ffffff'), hazeSun: 1.0, moon: 1, shade: c('#000000'), skyLow: c('#ffffff'), skyTop: c('#ffffff'), skyGain: 1.35, exposure: 1.12, glow: 1.75, local: 4.2, wind: 0.5,
    lamp: c('#ffd2a0'), lampPower: 26,
    rim: c('#ff9d45'), rimPower: 1.5, back: c('#6f8cff'), backPower: 0.9, key: c('#ffe0c0'), keyPower: 0.12,
  },
  snow: {
    sun: toward(136, 25), sunColor: c('#ffc48c'), sunPower: 3.3,
    shadow: 0.72, env: 1.0, sky: c('#a9c6f5'), floor: c('#a9bbe0'), fill: 0.6, bounce: c('#b9c6e2'),
    haze: 0.0074, hazeTint: c('#ffffff'), hazeSun: 1.15, moon: 0, shade: c('#5f7cab'), skyLow: c('#ffffff'), skyTop: c('#ffffff'), skyGain: 1.1, exposure: 0.96, glow: 1.25, local: 1.3, wind: 0.4,
    lamp: c('#ffffff'), lampPower: 0,
    rim: c('#ffcf9e'), rimPower: 1.2, back: c('#93bbff'), backPower: 0.6, key: c('#fff2ea'), keyPower: 0.1,
  },
};

/**
 * 2 周目の夕暮れ。昼 (LOOKS) と違う所だけを書く。まつりは もともと夜なので、同じまま。
 * skyLow・skyTop: 空の絵への掛け率。hazeTint は skyLow とそろえる (空と もやの境目が出ないように)
 */
const DUSK = {
  kyoto: kyoto.dusk, paris: paris.dusk, newyork: newyork.dusk, cyber: cyber.dusk,
  beach: {
    sun: toward(118, 19), sunColor: c('#ffb066'), sunPower: 4.8, env: 0.72, sky: c('#ffd2b8'), floor: c('#e8b07c'), fill: 0.75,
    skyLow: new THREE.Color(1.75, 1.0, 0.56), skyTop: new THREE.Color(1.15, 0.72, 0.74), hazeTint: new THREE.Color(1.75, 1.0, 0.56), skyGain: 1.12, hazeSun: 1.3, glow: 1.3,
    rim: c('#ff9d5a'), rimPower: 1.6, back: c('#a99bff'), backPower: 0.6, key: c('#ffe0c8'), keyPower: 0.12,
  },
  gotanda: {
    sun: toward(120, 17), sunColor: c('#ff9a5c'), sunPower: 3.4, env: 0.68, sky: c('#b09ce0'), floor: c('#c08a78'), fill: 0.75,
    skyLow: new THREE.Color(1.22, 0.66, 0.6), skyTop: new THREE.Color(0.52, 0.42, 0.78), hazeTint: new THREE.Color(1.22, 0.66, 0.6), skyGain: 0.95, hazeSun: 1.35, glow: 1.8, local: 2.8,
    rim: c('#ff9660'), rimPower: 1.6, back: c('#8f9bff'), backPower: 0.7, key: c('#ffe0c8'), keyPower: 0.14,
  },
  town: {
    sun: toward(122, 16), sunColor: c('#ff9550'), sunPower: 3.4, env: 0.7, sky: c('#a99ae0'), floor: c('#c08468'), fill: 0.75,
    skyLow: new THREE.Color(1.2, 0.66, 0.52), skyTop: new THREE.Color(0.62, 0.46, 0.72), hazeTint: new THREE.Color(1.2, 0.66, 0.52), skyGain: 0.95, hazeSun: 1.35, glow: 1.7, local: 2.6,
    rim: c('#ff9650'), rimPower: 1.6, back: c('#8f9bff'), backPower: 0.7, key: c('#ffe0c8'), keyPower: 0.14,
  },
  snow: {
    sun: toward(150, 42), sunColor: c('#a9c2ff'), sunPower: 1.2, env: 0.4, sky: c('#6f86d8'), floor: c('#5f6fae'), fill: 0.7,
    skyLow: new THREE.Color(0.42, 0.46, 0.78), skyTop: new THREE.Color(0.13, 0.17, 0.4), hazeTint: new THREE.Color(0.42, 0.46, 0.78), skyGain: 0.9, hazeSun: 1.0, exposure: 1.08, glow: 2.0, local: 3.4,
    rim: c('#ffc890'), rimPower: 1.3, back: c('#7f9dff'), backPower: 0.9, key: c('#ffe6d0'), keyPower: 0.16, lamp: c('#ffd2a0'), lampPower: 14,
  },
};
const DUSK_LOOKS = Object.fromEntries(Object.entries(LOOKS).map(([id, look]) => [id, { ...look, ...DUSK[id] }]));
export const lookOf = (id, dusk = false) => (dusk ? DUSK_LOOKS : LOOKS)[id];

/**
 * ムービーの光。カメラがこちら向きのみくちゃんを撮るので、太陽を奥の横へ回して逆光ぎみにし、顔は key で起こす。
 * sun: [方角, 高さ] / key: 顔の光の強さ / rim: ふちの光の強さ。カットの台本 (movie.js) の light で、1 つずつ上書きできる
 */
export const FILM = {
  kyoto: kyoto.film, paris: paris.film, newyork: newyork.film, cyber: cyber.film,
  beach: { sun: [70, 38], key: 0.7, rim: 2.4 },
  gotanda: { sun: [92, 46], key: 0.6, rim: 2.4 },
  town: { sun: [98, 50], key: 0.55, rim: 2.6 },
  festival: { sun: [-104, 46], key: 0.55, rim: 3.2 },
  snow: { sun: [58, 25], key: 0.8, rim: 2.6 },
};
export { toward };

/** 2 つの見た目の間を取る。out は LOOKS と同じ形の入れ物 */
export function blendLook(out, a, b, t) {
  for (const k of Object.keys(a)) {
    const v = a[k];
    if (typeof v === 'number') out[k] = v + (b[k] - v) * t;
    else out[k].copy(v).lerp(b[k], t);
  }
  out.sun.normalize();
  return out;
}

export const emptyLook = () => Object.fromEntries(Object.entries(LOOKS.beach).map(([k, v]) => [k, typeof v === 'number' ? v : v.clone()]));
