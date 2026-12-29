// 京都: 紅葉の秋の午後 の光。項目の意味は ../looks.js
import { toward, c, rgb } from './tone.js';

export const day = { // 低めの、金色の日ざし
  sun: toward(140, 36), sunColor: c('#ffd199'), sunPower: 4.7,
  shadow: 0.74, env: 1.25, sky: c('#dfe6f4'), floor: c('#dcae84'), fill: 0.85, bounce: c('#a5795a'),
  haze: 0.0054, hazeTint: c('#fff4e4'), hazeSun: 1.18, moon: 0, shade: c('#000000'), skyLow: c('#fff4e4'), skyTop: c('#ffffff'), skyGain: 1.22, exposure: 1.0, glow: 0.75, local: 0.7, wind: 0.8,
  lamp: c('#ffffff'), lampPower: 0,
  rim: c('#ffcf94'), rimPower: 1.0, back: c('#a4c6ff'), backPower: 0.4, key: c('#fff0de'), keyPower: 0.0,
};
/** 2 周目の夕暮れ。昼と違う所だけ。ちょうちんと あんどんが ともる */
export const dusk = {
  sun: toward(120, 16), sunColor: c('#ff8f4c'), sunPower: 3.3, env: 0.68, sky: c('#a99ae0'), floor: c('#c0806a'), fill: 0.75,
  skyLow: rgb(1.16, 0.62, 0.52), skyTop: rgb(0.56, 0.44, 0.78), hazeTint: rgb(1.16, 0.62, 0.52), skyGain: 0.95, hazeSun: 1.35, glow: 1.8, local: 3.0,
  rim: c('#ff9650'), rimPower: 1.6, back: c('#8f9bff'), backPower: 0.7, key: c('#ffe0c8'), keyPower: 0.14,
};
export const film = { sun: [92, 44], key: 0.6, rim: 2.6 };
