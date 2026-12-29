// サイバー空間: ネオンの夜 の光。項目の意味は ../looks.js
import { toward, c, rgb } from './tone.js';

export const day = {
  sun: toward(-150, 56), sunColor: c('#9fc4ff'), sunPower: 1.3,
  shadow: 0.6, env: 1.5, sky: c('#4a5ae0'), floor: c('#5a2a90'), fill: 0.85, bounce: c('#2a2060'),
  haze: 0.0064, hazeTint: c('#ffffff'), hazeSun: 1.0, moon: 0, shade: c('#000000'), skyLow: c('#ffffff'), skyTop: c('#ffffff'), skyGain: 1.3, exposure: 1.1, glow: 1.6, local: 3.4, wind: 0.2,
  lamp: c('#d0e4ff'), lampPower: 26,
  rim: c('#4ce8ff'), rimPower: 1.5, back: c('#ff5ad0'), backPower: 1.0, key: c('#eaf0ff'), keyPower: 0.14,
};
/** 2 周目の夕暮れ。昼と違う所だけ */
export const dusk = {
  skyLow: rgb(0.9, 0.8, 0.9),
  hazeTint: rgb(0.9, 0.8, 0.9),
};
export const film = { sun: [92, 44], key: 0.6, rim: 2.6 };
