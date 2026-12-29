// ニューヨーク: 青い夜 の光。項目の意味は ../looks.js
import { toward, c, rgb } from './tone.js';

export const day = {
  sun: toward(-150, 52), sunColor: c('#b4c2ff'), sunPower: 1.5,
  shadow: 0.7, env: 1.5, sky: c('#5a70c8'), floor: c('#6a5470'), fill: 0.8, bounce: c('#3a3448'),
  haze: 0.0066, hazeTint: c('#ffffff'), hazeSun: 1.0, moon: 0, shade: c('#000000'), skyLow: c('#ffffff'), skyTop: c('#ffffff'), skyGain: 1.25, exposure: 1.1, glow: 1.75, local: 3.6, wind: 0.5,
  lamp: c('#ffe0c0'), lampPower: 24,
  rim: c('#ff8fb8'), rimPower: 1.4, back: c('#6fb0ff'), backPower: 0.9, key: c('#ffe8d8'), keyPower: 0.12,
};
/** 2 周目の夕暮れ。昼と違う所だけ */
export const dusk = {
  skyLow: rgb(0.9, 0.8, 0.9),
  hazeTint: rgb(0.9, 0.8, 0.9),
};
export const film = { sun: [92, 44], key: 0.6, rim: 2.6 };
