// パリ: 夕焼けの始まり の光。項目の意味は ../looks.js
import { toward, c, rgb } from './tone.js';

export const day = {
  sun: toward(156, 31), sunColor: c('#ffc08a'), sunPower: 4.6,
  shadow: 0.7, env: 1.3, sky: c('#cfd0ff'), floor: c('#dcbcb4'), fill: 1.15, bounce: c('#a88474'),
  haze: 0.0066, hazeTint: c('#ffffff'), hazeSun: 1.2, moon: 0, shade: c('#000000'), skyLow: c('#ffffff'), skyTop: c('#ffffff'), skyGain: 1.12, exposure: 1.0, glow: 0.95, local: 1.2, wind: 0.6,
  lamp: c('#ffffff'), lampPower: 0,
  rim: c('#ffb884'), rimPower: 1.4, back: c('#b4a8ff'), backPower: 0.6, key: c('#ffe8d8'), keyPower: 0.08,
};
/** 2 周目の夕暮れ。昼と違う所だけ。日が沈んで、青むらさきの中に明かりが目立つ */
export const dusk = {
  sun: toward(140, 24), sunColor: c('#c9a6ff'), sunPower: 1.3, env: 0.62, sky: c('#8f86dc'), floor: c('#a07a9a'), fill: 0.8,
  skyLow: rgb(0.74, 0.50, 0.66), skyTop: rgb(0.34, 0.32, 0.62), hazeTint: rgb(0.74, 0.50, 0.66), skyGain: 0.95, hazeSun: 1.1, glow: 2.1, local: 4.0, exposure: 1.06,
  rim: c('#ffb070'), rimPower: 1.6, back: c('#8f9bff'), backPower: 0.8, key: c('#ffe0c8'), keyPower: 0.16, lamp: c('#ffd2a0'), lampPower: 10,
};
export const film = { sun: [92, 40], key: 0.6, rim: 2.6 };
