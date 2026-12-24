// ちょうちん夏まつり: 石だたみの参道、両側に屋台、頭の上にちょうちん、後ろは杉の森。
import { facing, smooth, spread, wave } from './common.js';

const XS = spread(-62, 62, 5.2, 0.65);
const STALL = 6.6; // 屋台の正面の x

function base(b) {
  const { rng } = b;
  b.xs = XS;
  b.height = (x, p) => {
    const ax = Math.abs(x);
    return smooth(10, 26, ax) * (2.6 + 0.8 * wave(p, 1, x * 0.1)) + smooth(24, 60, ax) * 7 + smooth(8.5, 11, ax) * 0.12 * wave(p, 3, x);
  };
  b.mix = (x) => {
    const ax = Math.abs(x);
    if (ax <= 4.2) return [0, 0, 0, ax > 3.9 ? 0.7 : 1];
    return [1 - smooth(8.2, 11, ax), smooth(8.2, 11, ax), 0, ax > 12 ? 0.75 : 1];
  };
  // 参道の両ふちのちょうちんは、どのチャンクでも同じ所に立ってつながる
  for (const s of [-1, 1]) for (let p = 0; p < 30; p += 7.5) b.put('f_line', s * 4.62, p, { rot: 90 });
  for (const p of [6, 16, 26]) {
    b.put('f_cross', 0, p, { shadow: false });
    for (const s of [-1, 1]) b.put('f_mast', s * 5.02, p);
  }
  for (let i = 0; i < 4; i++) b.decal('leaves', rng.range(-3.8, 3.8), rng.range(2, 28), 1.6, 1.6, { rot: rng.range(0, 360), alpha: 0.8 });
  for (let i = 0; i < 2; i++) b.decal('petals', rng.range(-3.6, 3.6), rng.range(2, 28), 1.5, 1.5, { rot: rng.range(0, 360) });
  if (rng.chance(0.7)) b.decal('puddle', rng.pick([-2.2, 1.8]), rng.range(4, 26), 1.6, 2.4, { alpha: 0.75 });
  // 森
  for (const s of [-1, 1]) {
    for (let i = 0; i < 6; i++) b.put(rng.pick(['f_cedar1', 'f_cedar2', 'f_cedar3']), s * rng.range(12.5, 21), 2.5 + i * 5 + rng.range(-1.5, 1.5), { rot: rng.range(0, 360), scale: rng.range(0.85, 1.15) });
    for (const p of [7.5, 22.5]) b.put('f_forest', s * 25, p, { rot: facing(s), scale: 1.2, shadow: false });
    for (let i = 0; i < 4; i++) b.put('f_fern', s * rng.range(10.4, 13), rng.range(1, 29), { rot: rng.range(0, 360), scale: rng.range(0.8, 1.4), detail: true, shadow: false });
    for (let i = 0; i < 2; i++) b.put('f_bush', s * rng.range(10.8, 12.6), rng.range(1, 29), { rot: rng.range(0, 360), scale: rng.range(0.9, 1.3), shadow: false });
  }
}

function stalls(b, left, right) {
  for (const [side, list] of [[-1, left], [1, right]]) {
    list.forEach((n, i) => { if (n) b.put(`f_${n}`, side * STALL, 3.9 + i * 7.4, { rot: facing(side), shadow: false }); });
  }
}

const VARIANTS = [
  (b) => {
    stalls(b, ['takoyaki', 'wataame', null, 'ringo'], ['kingyo', 'kakigori', 'omen', 'yakisoba']);
    b.put('f_barrels', -7.4, 18.6, { rot: 90 });
    b.put('f_n_takoyaki', -5.5, 6.9, { rot: 12 });
    b.put('f_n_kakigori', 5.3, 14.7, { rot: 6 });
    b.put('f_toro', -5.9, 15.0);
    b.put('f_fence', -9, 22, { rot: 90 });
  },
  (b) => {
    stalls(b, ['omen', null, null, 'ramune'], ['yakisoba', null, null, 'takoyaki']);
    b.put('f_torii', 0, 15, { shadow: false });
    for (const s of [-1, 1]) {
      b.put('f_toro', s * 5.9, 9.2);
      b.put('f_toro', s * 5.9, 20.6);
      for (const p of [10.8, 13.8, 17, 20]) b.put('f_fence', s * 7.6, p, { rot: 90 });
      b.put('f_bush', s * 8.8, 12, { rot: 40, scale: 1.2, shadow: false });
      b.put('f_bush', s * 8.9, 17.5, { rot: 140, scale: 1.4, shadow: false });
    }
    b.put('f_n_yakisoba', 5.4, 7.2, { rot: 8 });
    b.put('f_n_festival', -5.5, 23, { rot: 4 });
  },
  (b) => {
    stalls(b, ['kakigori', 'ramune', 'kingyo', 'yakisoba'], ['wataame', null, 'ringo', 'takoyaki']);
    b.put('f_barrels', 7.4, 11.2, { rot: -90 });
    b.put('f_toro', 5.9, 7.7);
    b.put('f_toro', 5.9, 14.8);
    b.put('f_n_festival', -5.4, 14.8, { rot: 4 });
    b.put('f_n_takoyaki', 5.4, 22.4, { rot: 10 });
  },
  (b) => {
    stalls(b, [null, null, 'wataame', 'omen'], ['ringo', 'kingyo', 'kakigori', 'ramune']);
    b.put('f_yagura', -9.6, 6.4);
    for (const p of [1.5, 11]) b.put('f_toro', -5.9, p);
    b.put('f_n_festival', -5.5, 3.6, { rot: 6 });
    b.put('f_n_festival', -5.5, 9.0, { rot: 6 });
    b.put('f_n_kakigori', 5.4, 22.2, { rot: 6 });
  },
];

export const festival = {
  variants: VARIANTS.length,
  build(b, i, gate) {
    base(b);
    if (!gate) { VARIANTS[i](b); return; }
    b.put('gate_festival', 0, 3, { shadow: false });
    b.put('festival_sill', 0, 0.1, { y: 0, shadow: false });
    stalls(b, [null, 'takoyaki', 'ringo', 'kingyo'], [null, 'wataame', 'yakisoba', 'omen']);
    for (const s of [-1, 1]) {
      b.put('f_toro', s * 6.2, 1.6);
      b.put('f_toro', s * 6.2, 6.4);
    }
  },
};
