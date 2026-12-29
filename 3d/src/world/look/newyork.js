// ニューヨーク: 青い夜 の光。項目の意味は ../looks.js
import { toward, c, rgb } from './tone.js';

export const day = {
  sun: toward(-150, 52), sunColor: c('#b4c6ff'), sunPower: 2.0,
  shadow: 0.62, env: 1.7, sky: c('#7088e0'), floor: c('#8a6a90'), fill: 1.0, bounce: c('#4a4468'),
  haze: 0.0062, hazeTint: c('#ffffff'), hazeSun: 1.0, moon: 0, shade: c('#000000'), skyLow: c('#ffffff'), skyTop: c('#ffffff'), skyGain: 1.2, exposure: 1.1, glow: 1.5, local: 3.4, wind: 0.5,
  lamp: c('#ffe4cc'), lampPower: 24,
  rim: c('#ff8fc0'), rimPower: 1.4, back: c('#6fb0ff'), backPower: 0.9, key: c('#ffe8d8'), keyPower: 0.12,
};
/** 2 周目。昼と違う所だけ。日がしずんですぐの、むらさきと桃色の空 */
export const dusk = {
  sun: toward(-118, 24), sunColor: c('#ff9ab0'), sunPower: 2.6, sky: c('#a07ae0'), floor: c('#b07888'),
  skyLow: rgb(1.75, 1.05, 0.9), skyTop: rgb(1.9, 0.95, 1.25), hazeTint: rgb(1.75, 1.05, 0.9), hazeSun: 1.15, env: 1.3, glow: 1.4, local: 3.0,
  rim: c('#ffa070'), rimPower: 1.6, back: c('#8f8fff'),
};
export const film = { sun: [92, 44], key: 0.6, rim: 2.6 };
