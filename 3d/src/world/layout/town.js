// にぎやか商店街: 両側に店、電柱と電線、後ろに中層の建物。
import { facing, smooth } from './common.js';

const FRONT = 6.75; // 店の正面の x
const KERB = 4.0;
const SHOPS = [3, 9, 15, 21, 27];
const XS = [-60, -34, -20, -13, -9, -6.75, -5.4, -4.14, -4.0, -3.98, -3.4, -2.4, -1.2, 0, 1.2, 2.4, 3.4, 3.98, 4.0, 4.14, 5.4, 6.75, 9, 13, 20, 34, 60];

/** 横道 (店のかわりに抜けている所) の道のり。null なら無し */
function base(b, alley) {
  const { rng } = b;
  const inAlley = (x, p) => alley && Math.sign(x) === alley.side && Math.abs(p - alley.p) < 2.6;
  b.xs = XS;
  b.height = (x, p) => {
    const ax = Math.abs(x);
    if (inAlley(x, p) || ax <= KERB) return 0;
    return 0.13 * smooth(KERB, KERB + 0.12, ax);
  };
  b.mix = (x, p) => {
    const ax = Math.abs(x);
    if (inAlley(x, p)) return [0, ax > 7 ? 0.4 : 0, 0, 1];
    if (ax <= 3.98) return [0, 0, 0, ax > 3.6 ? 0.82 : 1];
    if (ax <= 4.01) return [0, 1, 0, 0.55]; // 縁石のかげ
    if (ax < 4.2) return [0, 1, 0, 1.0];
    return ax > 7 ? [0, 1, 0, 0.8] : [1, 0, 0, ax > 6.5 ? 0.75 : 1];
  };
  // 道の白線
  for (let p = 3.75; p < 30; p += 7.5) for (const s of [-1, 1]) b.decal('line', s * 3.62, p, 0.17, 7.5, { alpha: 0.92 });
  // 道の傷み
  for (let i = 0; i < 2; i++) b.decal('patch', rng.range(-2.4, 2.4), rng.range(3, 27), rng.range(1.6, 2.6), rng.range(2, 4), { alpha: 0.8 });
  b.decal('manhole', rng.pick([-1.3, 1.2]), rng.range(4, 26), 0.8, 0.8);
  b.decal('manhole', rng.pick([-5.2, 5.3]), rng.range(4, 26), 0.55, 0.55);
  b.decal('skid', rng.range(-2, 2), rng.range(6, 24), 1.3, 6, { alpha: 0.4 });
  if (rng.chance(0.6)) b.decal('puddle', rng.pick([-3.1, 3.0]), rng.range(5, 25), 1.3, 2.2, { alpha: 0.7, rot: rng.range(0, 180) });
  for (let i = 0; i < 5; i++) b.decal('leaves', rng.pick([-1, 1]) * rng.range(3.2, 5.8), rng.range(1, 29), 1.7, 1.7, { rot: rng.range(0, 360), alpha: 0.9 });
}

function street(b, { left, right, alley = null, bunting = [] }) {
  const { rng } = b;
  base(b, alley);
  for (const [side, names] of [[-1, left], [1, right]]) {
    names.forEach((n, i) => {
      if (n) b.put(`t_${n}`, side * FRONT, SHOPS[i], { rot: facing(side), y: 0.13, shadow: false });
    });
  }
  // 電柱と電線は、どのチャンクでも同じ所に立ってつながる
  b.put('t_pole', -4.75, 1.4, { rot: 90 });
  for (const p of [6, 21]) b.put('t_lamp', 4.6, p, { rot: -90 });
  b.put('t_lamp', -4.6, 13.5, { rot: 90 });
  for (const p of bunting) b.put('t_bunting', 0, p, { y: 0, shadow: false });
}

/** 後ろの建物。x は道から離れるほど大きい */
function behind(b, list) {
  for (const [n, side, p, x = 14.2] of list) b.put(`t_mid${n}`, side * x, p, { rot: facing(side), y: 0, shadow: false });
}

const VARIANTS = [
  (b) => {
    street(b, { left: ['fruit', 'cafe', 'book', 'house', 'drug'], right: ['bread', 'soba', 'closed', 'flower', 'toy'], bunting: [8, 24] });
    behind(b, [[1, -1, 6], [2, -1, 20], [3, 1, 9], [4, 1, 23]]);
    b.put('t_vend1', 6.55, 12.05, { rot: -90 });
    b.put('t_vend2', 6.55, 13.15, { rot: -90 });
    b.put('t_bike', -5.0, 10.4, { rot: 96 });
    b.put('t_bike', -5.0, 11.2, { rot: 88 });
    b.put('t_post', -4.7, 18.2, { rot: 90 });
    b.put('t_tree', 4.75, 16.5);
    b.put('t_planter', 4.7, 24.6, { rot: 90 });
    b.put('t_planter', -4.7, 23.6, { rot: 90 });
    b.put('t_aboard', -4.9, 7.6, { rot: 0 });
    b.put('t_nobori', 4.55, 2.2, { rot: 10 });
    b.put('t_nobori', 4.55, 28.6, { rot: 5 });
  },
  (b) => {
    street(b, { left: ['yarn', 'toy', null, 'bread', 'soba'], right: ['drug', 'house', 'fruit', 'barber', 'book'], alley: { side: -1, p: 15 }, bunting: [20] });
    behind(b, [[4, -1, 5], [2, -1, 26], [1, 1, 7], [2, 1, 21], [3, -1, 15, 34]]);
    b.put('t_mirror', -4.5, 11.9, { rot: 40 });
    b.decal('tomare', -9, 15, 2.2, 4.4, { rot: 90 });
    for (let k = 0; k < 6; k++) b.decal('zebra', -5.4, 12.75 + k * 0.9, 2.4, 0.45);
    b.put('t_cone', -6.9, 17.2, { shadow: false });
    b.put('t_bike', 4.95, 10.6, { rot: 84 });
    b.put('t_tree', -4.75, 7.2);
    b.put('t_tree', 4.75, 25.4);
    b.put('t_bench', 4.8, 17.6, { rot: -90 });
    b.put('t_planter', 4.7, 14, { rot: 90 });
    b.put('t_crates', 5.9, 20, { rot: -80 });
    b.put('t_nobori', -4.55, 5.0, { rot: -5 });
    b.put('t_nobori', -4.55, 22.6, { rot: 8 });
    b.put('t_vend1', -6.55, 19.0, { rot: 90 });
  },
  (b) => {
    street(b, { left: ['barber', 'closed', 'flower', 'fruit', 'cafe'], right: ['yarn', 'book', 'bread', 'drug', 'soba'], bunting: [4, 15.5, 27] });
    behind(b, [[2, -1, 8], [3, -1, 21], [4, 1, 5], [1, 1, 18], [2, 1, 28]]);
    b.put('t_rail', -4.35, 7.2, { rot: 90 });
    b.put('t_rail', -4.35, 10, { rot: 90 });
    b.put('t_rail', 4.35, 25.6, { rot: 90 });
    b.put('t_bike', 5.0, 12.2, { rot: 95 });
    b.put('t_bike', 5.0, 13.0, { rot: 86 });
    b.put('t_bike', 5.0, 13.9, { rot: 92 });
    b.put('t_planter', -4.7, 19.6, { rot: 90 });
    b.put('t_tree', -4.75, 25.6);
    b.put('t_aboard', 4.9, 16.6);
    b.put('t_vend2', -6.55, 11.8, { rot: 90 });
    b.put('t_post', 4.7, 3.0, { rot: -90 });
    b.put('t_nobori', 4.55, 19, { rot: 4 });
    b.decal('tomare', 0, 22, 2.4, 5, {});
  },
  (b) => {
    street(b, { left: ['soba', 'drug', 'yarn', 'toy', 'house'], right: ['cafe', 'flower', null, 'closed', 'fruit'], alley: { side: 1, p: 15 }, bunting: [10] });
    behind(b, [[3, -1, 4], [1, -1, 17], [4, -1, 27], [2, 1, 5], [1, 1, 26], [2, 1, 15, 32]]);
    for (let k = 0; k < 8; k++) b.decal('zebra', (k - 3.5) * 0.9, 15, 0.45, 3.4);
    b.put('t_mirror', 4.5, 11.8, { rot: -40 });
    b.put('t_cone', 6.7, 12.8, { shadow: false });
    b.put('t_cone', 6.8, 17.4, { shadow: false });
    b.put('t_vend1', 6.55, 18.7, { rot: -90 });
    b.put('t_vend2', 6.55, 19.8, { rot: -90 });
    b.put('t_tree', -4.75, 9.4);
    b.put('t_tree', 4.75, 8.6);
    b.put('t_bench', -4.8, 18, { rot: 90 });
    b.put('t_planter', -4.7, 22.4, { rot: 90 });
    b.put('t_bike', -5.0, 5.4, { rot: 92 });
    b.put('t_nobori', 4.55, 23.8, { rot: 4 });
    b.put('t_crates', -5.8, 28.5, { rot: 90 });
  },
];

export const town = {
  variants: VARIANTS.length,
  build(b, i, gate) {
    if (!gate) { VARIANTS[i](b); return; }
    street(b, { left: ['cafe', 'fruit', 'toy', 'book', 'bread'], right: ['flower', 'barber', 'soba', 'yarn', 'drug'], bunting: [14, 25] });
    behind(b, [[2, -1, 5], [4, -1, 18], [1, 1, 7], [3, 1, 21]]);
    b.put('gate_town', 0, 4.2, { y: 0, shadow: false });
    b.put('town_sill', 0, 0.1, { y: 0, shadow: false });
    b.put('t_tree', 4.75, 10.5);
    b.put('t_tree', -4.75, 19);
    b.put('t_planter', -4.7, 8.2, { rot: 90 });
    b.put('t_planter', 4.7, 14, { rot: 90 });
    b.put('t_nobori', 4.55, 17.5);
    b.put('t_nobori', -4.55, 24);
  },
};
