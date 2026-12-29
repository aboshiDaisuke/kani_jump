// 京都: 紅葉の秋の午後 の光。項目の意味は ../looks.js
import { toward, c, rgb } from './tone.js';

export const day = {
  sun: toward(142, 34), sunColor: c('#ffd3a0'), sunPower: 4.4,
  shadow: 0.76, env: 1.2, sky: c('#d5e2f7'), floor: c('#d8a884'), fill: 0.8, bounce: c('#a0785c'),
  haze: 0.0058, hazeTint: c('#ffffff'), hazeSun: 1.12, moon: 0, shade: c('#000000'), skyLow: c('#ffffff'), skyTop: c('#ffffff'), skyGain: 1.2, exposure: 1.0, glow: 0.7, local: 0.6, wind: 0.8,
  lamp: c('#ffffff'), lampPower: 0,
  rim: c('#ffcf94'), rimPower: 1.0, back: c('#a4c6ff'), backPower: 0.4, key: c('#fff0de'), keyPower: 0.0,
};
/** 2 周目の夕暮れ。昼と違う所だけ */
export const dusk = {
  skyLow: rgb(0.9, 0.8, 0.9),
  hazeTint: rgb(0.9, 0.8, 0.9),
};
export const film = { sun: [92, 44], key: 0.6, rim: 2.6 };
