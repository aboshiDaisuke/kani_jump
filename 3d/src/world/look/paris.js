// パリ: 夕焼けの始まり の光。項目の意味は ../looks.js
import { toward, c, rgb } from './tone.js';

export const day = {
  sun: toward(124, 20), sunColor: c('#ffb27c'), sunPower: 3.9,
  shadow: 0.74, env: 1.05, sky: c('#cdb8ea'), floor: c('#d8a898'), fill: 0.8, bounce: c('#a08078'),
  haze: 0.0058, hazeTint: c('#ffffff'), hazeSun: 1.25, moon: 0, shade: c('#000000'), skyLow: c('#ffffff'), skyTop: c('#ffffff'), skyGain: 1.1, exposure: 1.0, glow: 1.1, local: 1.6, wind: 0.6,
  lamp: c('#ffffff'), lampPower: 0,
  rim: c('#ffae7c'), rimPower: 1.4, back: c('#a9a4ff'), backPower: 0.6, key: c('#ffe8d8'), keyPower: 0.08,
};
/** 2 周目の夕暮れ。昼と違う所だけ */
export const dusk = {
  skyLow: rgb(0.9, 0.8, 0.9),
  hazeTint: rgb(0.9, 0.8, 0.9),
};
export const film = { sun: [92, 44], key: 0.6, rim: 2.6 };
