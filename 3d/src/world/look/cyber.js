// サイバー空間: ネオンの夜 の光。項目の意味は ../looks.js
import { toward, c, rgb } from './tone.js';

export const day = {
  sun: toward(-150, 56), sunColor: c('#b8ccff'), sunPower: 2.0,
  shadow: 0.6, env: 1.1, sky: c('#7f8cff'), floor: c('#7a3fc0'), fill: 0.95, bounce: c('#2a2060'),
  haze: 0.0058, hazeTint: c('#ffffff'), hazeSun: 1.0, moon: 0, shade: c('#000000'), skyLow: c('#ffffff'), skyTop: c('#ffffff'), skyGain: 1.15, exposure: 1.08, glow: 1.45, local: 2.6, wind: 0.2,
  lamp: c('#d8e6ff'), lampPower: 26,
  rim: c('#4ce8ff'), rimPower: 1.5, back: c('#ff5ad0'), backPower: 1.0, key: c('#eaf0ff'), keyPower: 0.14,
};
/** 2 周目: 空が桃色とオレンジに変わる、あけがたのサイバー */
export const dusk = {
  sun: toward(130, 30), sunColor: c('#ffb0a0'), sunPower: 1.9, sky: c('#ff9ad0'), floor: c('#5a4ad0'),
  skyLow: rgb(1.45, 0.86, 0.72), skyTop: rgb(1.5, 0.8, 0.95),
  hazeTint: rgb(1.45, 0.86, 0.72),
  rim: c('#ffb060'), back: c('#58c8ff'),
};
export const film = { sun: [92, 44], key: 0.6, rim: 2.6 };
