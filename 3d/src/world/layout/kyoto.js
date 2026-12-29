// 京都: 町家のならぶ石だたみの通りと五重塔、朱の鳥居の参道、竹林、もみじの川と朱ぬりの橋。
import { facing, smooth, wave } from './common.js';

const FRONT = 7.2; // 町家の正面の x (軒と いぬやらいは 1 m ほど道へ出る)
const KERB = 4.0;
const RIVER = { p: 15, half: 7.4, edge: 5.4 }; // 川の真ん中・幅の半分・橋のふちの x
const XS = [-62, -44, -32, -24, -18, -14, -11, -9, -7.6, -6.4, -5.42, -5.38, -4.14, -4.0, -3.96, -3.66, -3.6, -2.4, -1.25, -1.2, -1.15, 0, 1.15, 1.2, 1.25, 2.4, 3.6, 3.66, 3.96, 4.0, 4.14, 5.38, 5.42, 6.4, 7.6, 9, 11, 14, 18, 24, 32, 44, 62];

/** side: 道の外の地面。town = 石だたみ、moss = こけと砂利の土手 (hill = 外へ のぼる高さ) */
function base(b, { side = 'town', river = false, hill = 0 } = {}) {
  const { rng } = b;
  const inRiver = (x, p) => river && Math.abs(x) > RIVER.edge && Math.abs(p - RIVER.p) < RIVER.half;
  b.xs = XS;
  // 土手はチャンクの継ぎ目で低くして、となりの町とつなぐ
  const rise = (x, p) => hill * smooth(8, 22, Math.abs(x)) * smooth(0, 5, p) * smooth(30, 25, p) * (1 + 0.15 * wave(p, 2, x));
  b.height = (x, p) => (inRiver(x, p) ? -3.2 : 0.13 * smooth(KERB, KERB + 0.12, Math.abs(x)) + rise(x, p));
  b.mix = (x, p) => {
    const ax = Math.abs(x);
    if (ax <= 3.62) return [0, 0, 0, ax > 1.16 && ax < 1.24 ? 0.66 : 1.06]; // 車線の、うすい目地
    if (ax <= 4.02) return [0, 0, 0, 0.55];
    if (side === 'moss') return [ax < 7 ? 1 : 0, ax < 7 ? 0 : 1, 0, ax < 7 ? 1.25 : 0.95];
    return [ax > 9 ? 1 : 0, 0, 0, ax > 9 ? 0.9 : 0.80];
  };
  for (const s of [-1, 1]) b.put('ky_kerb', s * 3.84, 30, { y: 0.03, shadow: false, detail: true });
  for (let i = 0; i < 5; i++) b.decal('petals', rng.pick([-1, 1]) * rng.range(1.5, 5.2), rng.range(2, 28), 1.9, 1.9, { rot: rng.range(0, 360), alpha: 0.9, color: rng.pick([[0.95, 0.16, 0.05], [1, 0.42, 0.06], [0.75, 0.08, 0.04]]) });
  for (let i = 0; i < 12; i++) b.put('ky_fallen', rng.pick([-1, 1]) * rng.range(2.4, 5.4), rng.range(2, 28), { rot: rng.range(-25, 25), detail: true, shadow: false });
}

/** 町家を並べる。[番号, 側 (-1 左 / 1 右), 真ん中の道のり] */
function row(b, list) {
  for (const [n, side, p] of list) b.put(`ky_machi${n}`, side * FRONT, p, { rot: facing(side), y: 0.13, shadow: false });
}
/** 町のうしろの、色づいた森。どのチャンクにも置いて、遠くのすき間をふさぐ */
function backdrop(b, x = 24, ps = [7.5, 22.5], y = 0) {
  for (const s of [-1, 1]) for (const p of ps) b.put('ky_forest', s * x, p, { rot: facing(s), shadow: false, y, scale: 1.05 });
}
const lamps = (b, ps) => { for (const p of ps) for (const s of [-1, 1]) b.put('ky_lamp', s * 4.6, p, { rot: facing(s), shadow: false }); };
const walls = (b, side, x, from, n) => { for (let k = 0; k < n; k++) b.put('ky_wall', side * x, from + k * 5, { rot: facing(side), y: 0.13, shadow: false }); };

const VARIANTS = [
  // 町家の通りと五重塔
  (b) => {
    base(b);
    backdrop(b);
    row(b, [[1, -1, 3], [2, -1, 9], [5, -1, 27], [3, 1, 3], [4, 1, 9], [1, 1, 15], [2, 1, 21], [3, 1, 27]]);
    b.put('ky_pagoda', -13.2, 18, { y: 0.13, shadow: false });
    walls(b, -1, 7.4, 14.5, 1);
    walls(b, -1, 7.4, 21.5, 1);
    b.put('ky_momiji1', -6.8, 13.0, { rot: 40 });
    b.put('ky_momiji2', -6.6, 22.6, { rot: 200 });
    b.put('ky_toro', -6.4, 16.9);
    b.put('ky_toro', -6.4, 19.1);
    lamps(b, [7.5, 22.5]);
    b.put('ky_bench', 5.5, 18.2, { rot: -90 });
    b.put('ky_kasa', -5.6, 6.4, { rot: 90 });
    b.put('ky_n_soba', 5.3, 0.9, { rot: 10 });
    b.put('ky_oke', 5.7, 12.1, { rot: -90 });
    b.put('ky_bush1', 5.6, 24.2, { rot: 30 });
  },
  // 朱の鳥居がつづく参道
  (b) => {
    base(b, { side: 'moss', hill: 3.2 });
    backdrop(b, 23, [7.5, 22.5], 2.0);
    for (let k = 0; k < 9; k++) b.put('ky_torii', 0, 4.4 + k * 2.65, { y: 0.02, shadow: false });
    b.put('ky_shime', 0, 4.4, { shadow: false });
    for (const s of [-1, 1]) {
      b.put('ky_fox', s * 6.0, 2.2, { rot: s * -24 });
      for (const p of [8.4, 16.3, 24.3]) b.put('ky_toro', s * 6.0, p);
      for (const p of [6.4, 10.4, 14.2, 18.4, 22.2, 26.4]) if (s < 0 || p < 9 || p > 21) b.put('ky_fence', s * 7.2, p, { rot: 90 });
      for (const [x, p, k] of [[9.6, 4.5, 0.9], [12.4, 9, 1.05], [10.6, 25.4, 0.95], [14.5, 20, 1.1]]) b.put('ky_cedar', s * x, p + s, { rot: p * 40, scale: k });
    }
    b.put('ky_shrine', 11.6, 14.6, { rot: -90, y: 0.2, shadow: false });
    b.put('ky_momiji3', -10.6, 14.5, { rot: 20 });
    b.put('ky_momiji1', -8.8, 20.5, { rot: 150 });
    b.put('ky_momiji1', 8.6, 9.3, { rot: 80, scale: 0.9 });
    b.put('ky_momiji2', 8.4, 20.4, { rot: 10 });
    b.put('ky_ichou', -14.2, 5.8, { rot: 60 });
    b.put('ky_bush2', -8.4, 9.4);
    b.put('ky_bush1', -8.5, 11.2, { rot: 50, scale: 1.2 });
    b.put('ky_bush1', 8.4, 24.4, { rot: 50, scale: 1.2 });
  },
  // 竹林の道
  (b) => {
    base(b, { side: 'moss', hill: 1.4 });
    for (const s of [-1, 1]) {
      for (const p of [7.5, 22.5]) b.put('ky_grove', s * 13.8, p, { rot: facing(s), shadow: false, y: 0 });
      for (let k = 0; k < 8; k++) b.put(`ky_bamboo${1 + ((k + (s > 0 ? 1 : 0)) % 2)}`, s * (7.8 + (k % 3) * 0.7), 2.2 + k * 3.65, { rot: facing(s) + (k % 3 - 1) * 9, shadow: false });
      for (let k = 0; k < 10; k++) if (!(s > 0 && (k === 4 || k === 5))) b.put('ky_gaki', s * 5.6, 1.5 + k * 3, { rot: facing(s), shadow: false });
      b.put('ky_lamp', s * 4.75, 7.5, { rot: facing(s), shadow: false });
      b.put('ky_lamp', s * 4.75, 22.5, { rot: facing(s), shadow: false });
    }
    b.put('ky_niwa', 6.5, 15.8, { rot: -80 });
    b.put('ky_toro', 6.6, 13.6);
    b.put('ky_momiji2', 7.6, 14.6, { rot: 90, scale: 0.8 });
    b.put('ky_bench', -4.95, 14.8, { rot: 90, scale: 0.8 });
  },
  // もみじの川と朱ぬりの橋
  (b) => {
    base(b, { river: true });
    row(b, [[4, -1, 3], [5, 1, 3], [2, -1, 27], [1, 1, 27]]);
    b.put('ky_river', 0, RIVER.p, { y: 0, shadow: false });
    b.put('ky_bridge', 0, RIVER.p, { y: 0.10, shadow: false });
    for (const s of [-1, 1]) {
      [[3, 18.4], [5, 24.6], [1, 30.8]].forEach(([n, x]) => b.put(`ky_machi${s > 0 ? n : 6 - n}`, s * x, 26.4, { y: 0.1, shadow: false })); // 向こう岸の家
      b.put('ky_yuka', s * 12.6, 20.4, { y: 0, shadow: false });
      b.put('ky_yuka', s * 20.4, 20.4, { y: 0, shadow: false });
      b.put('ky_taiko', s * 27, RIVER.p, { y: 0, shadow: false });
      b.put('ky_momiji1', s * 7.0, 6.3, { rot: 40 + s * 30, y: 0.1 });
      b.put('ky_momiji3', s * 10.6, 5.6, { rot: 100 * s, y: 0.1 });
      b.put('ky_momiji2', s * 6.9, 23.2, { rot: 160 + s * 20, y: 0.1 });
      b.put('ky_pine', s * 16.0, 5.4, { rot: 90 + s * 90, y: 0.1 });
      b.put('ky_ichou', s * 21.0, 4.6, { rot: 30, y: 0.1 });
      b.put('ky_momiji1', s * 33, 24, { rot: 30, y: 0.1, scale: 1.3 });
      b.put('ky_toro', s * 4.95, 5.6, { y: 0.13 });
    }
    backdrop(b, 42, [2, 29]);
    lamps(b, [1.8, 28.2]);
  },
];

export const kyoto = {
  variants: VARIANTS.length,
  build(b, i, gate) {
    if (!gate) { VARIANTS[i](b); return; }
    base(b);
    backdrop(b);
    b.put('gate_kyoto', 0, 4.2, { y: 0, shadow: false });
    b.put('kyoto_sill', 0, 0.1, { y: 0, shadow: false });
    for (const s of [-1, 1]) {
      b.put('ky_wall', s * 11.2, 4.2, { y: 0.13, shadow: false });
      b.put('ky_wall', s * 16.2, 4.2, { y: 0.13, shadow: false });
      b.put('ky_momiji3', s * 12, 8.4, { rot: 70 * s });
      b.put('ky_momiji1', s * 7.0, 9.4, { rot: 120 * s });
      b.put('ky_pine', s * 9.6, 1.4, { rot: 90 + s * 90 });
      b.put('ky_toro', s * 5.6, 9.2);
    }
    walls(b, -1, 8.6, 10.5, 1);
    walls(b, 1, 8.6, 10.5, 1);
    row(b, [[3, -1, 15.5], [2, -1, 21.5], [4, -1, 27.2], [5, 1, 15.5], [1, 1, 21.5], [3, 1, 27.2]]);
    lamps(b, [12, 24]);
    b.put('ky_kasa', 5.7, 18.5, { rot: -90 });
    b.put('ky_n_cafe', -5.3, 18.5, { rot: 8 });
  },
};
