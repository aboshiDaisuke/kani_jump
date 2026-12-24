// ゆきのくに: 踏み固めた雪の道、合掌造りの家、雪をかぶった針葉樹。
import { facing, smooth, spread, wave } from './common.js';

const XS = spread(-85, 85, 5.2, 0.4);

function base(b) {
  const { rng } = b;
  b.xs = XS;
  b.height = (x, p) => {
    const ax = Math.abs(x);
    const s = Math.sign(x);
    const bank = smooth(3.85, 5.0, ax) * (0.42 + 0.16 * wave(p, 2, s * 1.3) + 0.08 * wave(p, 5, x)); // 道の両わきに寄せた雪
    const dip = smooth(5.2, 7.5, ax) * 0.16;
    const field = smooth(8, 20, ax) * (0.35 + 0.3 * wave(p, 1, x * 0.15));
    const hill = smooth(20, 80, ax) * (13 + 3 * wave(p, 1, s + x * 0.03));
    return bank - dip + field + hill;
  };
  b.mix = (x) => {
    const ax = Math.abs(x);
    const rut = Math.exp(-(((ax - 1.25) / 0.34) ** 2));
    return [smooth(3.3, 4.1, ax), rut * 0.9, 0, 1];
  };
  // そりの跡と足あと
  for (let i = 0; i < 5; i++) b.decal('foot', rng.range(-3.4, 3.4), rng.range(1, 29), 0.62, 1.25, { rot: rng.range(-16, 16) + (rng.chance(0.5) ? 180 : 0), alpha: 0.55, color: [0.75, 0.85, 1] });
  for (let i = 0; i < 3; i++) b.decal('pawprint', rng.range(-3.2, 3.2), rng.range(2, 28), 1.2, 1.6, { rot: rng.range(-40, 40), alpha: 0.55, color: [0.75, 0.85, 1] });
  // 林
  for (const s of [-1, 1]) {
    for (let i = 0; i < 6; i++) b.put(rng.pick(['s_fir1', 's_fir2', 's_fir1']), s * rng.range(20, 33), 2.5 + i * 5 + rng.range(-1.8, 1.8), { rot: rng.range(0, 360), scale: rng.range(0.8, 1.25), shadow: false });
    for (const p of [7.5, 22.5]) b.put('s_forest', s * 38, p, { rot: facing(s), scale: 1.35, shadow: false });
  }
}

/** 木を [x, p, 種類, 大きさ] の並びで植える */
function firs(b, list) {
  for (const [x, p, n, k = 1] of list) b.put(`s_fir${n}`, x, p, { rot: b.rng.range(0, 360), scale: k });
}
function fence(b, side, from, n) {
  for (let i = 0; i < n; i++) b.put('s_fence', side * 5.1, from + 1.5 + i * 3, { rot: 90 });
}

const VARIANTS = [
  (b) => {
    b.put('s_house1', -10.6, 10, { rot: 90 });
    b.put('s_house2', 11, 21, { rot: -90 });
    firs(b, [[7.2, 5, 3], [9.4, 9, 1], [6.6, 12.4, 3, 0.85], [-7.2, 20.5, 1], [-10.5, 24.5, 2], [-6.6, 27, 3, 0.9], [15, 10, 2]]);
    fence(b, 1, 0, 3);
    fence(b, -1, 18, 4);
    b.put('s_lamp', 4.75, 13.8, { rot: -90 });
    b.put('s_lamp', -4.75, 3.2, { rot: 90 });
    b.put('s_toro', -5.6, 15.4);
    b.put('s_man', 6.4, 16.4, { rot: -60 });
    b.put('s_wood', -7.4, 4.2, { rot: 90, scale: 0.9 });
  },
  (b) => {
    b.put('s_kamakura', -7.2, 8.4, { rot: 78, scale: 1.15 });
    b.put('s_house2', -11.5, 21.5, { rot: 90 });
    b.put('s_barn', 9.4, 9.5, { rot: -90 });
    firs(b, [[-9.8, 2.5, 1], [-11, 13, 2, 0.9], [6.8, 18, 1], [9.6, 22.4, 2], [6.4, 25.5, 3], [12, 27.5, 1], [6.6, 2.4, 3]]);
    fence(b, 1, 15, 5);
    b.put('s_lamp', -4.75, 13.8, { rot: 90 });
    b.put('s_lamp', 4.75, 4.2, { rot: -90 });
    b.put('s_nobori', -5.2, 11.4, { rot: 8 });
    b.put('s_sled', 5.7, 12.8, { rot: 70 });
    b.put('s_toro', -5.8, 25.6);
    b.put('s_mound1', -6.4, 28.4, { shadow: false });
  },
  (b) => {
    firs(b, [[-6.8, 3, 1], [-9.8, 6.4, 2], [-6.4, 9.6, 3], [-10.4, 12.6, 1], [-7.0, 15.4, 2, 0.8], [-10, 19.4, 2], [-6.6, 22.4, 1, 0.85], [-9.2, 26.8, 1], [7.0, 27.4, 1], [6.6, 1.6, 3]]);
    b.put('s_house1', 11, 14, { rot: -90 });
    fence(b, -1, 0, 5);
    fence(b, -1, 21, 3);
    b.put('s_sign', -5.2, 18.6, { rot: 14 });
    b.put('s_toro', 5.7, 6.2);
    b.put('s_toro', 5.7, 21.8);
    b.put('s_lamp', 4.75, 24.4, { rot: -90 });
    b.put('s_man', 6.6, 24.6, { rot: -40 });
    b.put('s_man', 7.6, 25.6, { rot: -20, scale: 0.7 });
    b.put('s_mound2', 5.8, 9.6, { shadow: false });
  },
  (b) => {
    b.put('s_house2', -11.2, 7, { rot: 90 });
    b.put('s_house1', 11.2, 23, { rot: -90 });
    b.put('s_barn', -9.4, 22.6, { rot: 90 });
    firs(b, [[6.8, 3.6, 1], [9.6, 7.6, 2], [6.6, 11, 3], [11.6, 13, 1], [-7, 14.4, 1], [-10.4, 16.6, 2], [-6.6, 28, 3]]);
    fence(b, 1, 3, 4);
    b.put('s_lamp', -4.75, 12.4, { rot: 90 });
    b.put('s_lamp', 4.75, 16.4, { rot: -90 });
    b.put('s_wood', -6.8, 26, { rot: 90, scale: 0.8 });
    b.put('s_nobori', 5.2, 18.4, { rot: 6 });
    b.put('s_mound1', 6.2, 28, { shadow: false });
    b.put('s_toro', -5.7, 2.2);
  },
];

export const snow = {
  variants: VARIANTS.length,
  build(b, i, gate) {
    base(b);
    if (!gate) { VARIANTS[i](b); return; }
    b.put('gate_snow', 0, 3, { y: 0, shadow: false });
    b.put('snow_sill', 0, 0.1, { y: 0, shadow: false });
    b.put('s_house1', -11, 16, { rot: 90 });
    b.put('s_house2', 11, 21, { rot: -90 });
    firs(b, [[-7.4, 5.6, 1], [7.2, 6.4, 1], [9.8, 11, 2], [-6.8, 25.6, 3], [-10.4, 27.6, 2], [6.8, 13.2, 3]]);
    fence(b, 1, 6, 3);
    fence(b, -1, 6, 2);
    b.put('s_lamp', -4.75, 13, { rot: 90 });
    b.put('s_toro', 5.7, 16.4);
    b.put('s_man', -6.2, 22.6, { rot: 50 });
  },
};
