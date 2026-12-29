// 青い夜のニューヨーク: 劇場街の広場、赤れんがの町と食堂、大きなつり橋、高架の地下鉄と公園。
import { facing, smooth } from './common.js';

const FRONT = 7.4; // 建物の正面の x
const KERB = 4.0;
const RIVER = { p: 14, half: 11.6, edge: 6.5 }; // 川の真ん中・幅の半分・橋のふちの x
const XS = [-60, -40, -28, -20, -13, -9, -7.4, -6.7, -6.4, -5.4, -4.14, -4.0, -3.98, -3.4, -2.4, -1.2, 0, 1.2, 2.4, 3.4, 3.98, 4.0, 4.14, 5.4, 6.4, 6.7, 7.4, 9, 13, 20, 28, 40, 60];

function base(b, { river = false, across = null } = {}) {
  const { rng } = b;
  const inRiver = (x, p) => river && Math.abs(x) > RIVER.edge && Math.abs(p - RIVER.p) < RIVER.half;
  b.xs = XS;
  b.height = (x, p) => (inRiver(x, p) ? -3.4 : 0.13 * smooth(KERB, KERB + 0.12, Math.abs(x)));
  // 3 つ目は ぬれぐあい。車道は雨あがりで、ネオンがうつる
  b.mix = (x) => {
    const ax = Math.abs(x);
    if (ax <= 3.98) return [0, 0, 0.7, ax > 3.6 ? 0.82 : 1];
    if (ax <= 4.01) return [0, 1, 0, 0.55]; // 縁石のかげ
    if (ax < 4.2) return [0, 1, 0, 1.1];
    return ax > 7 ? [0, 1, 0, 0.85] : [0, 1, 0.12, 1.05];
  };
  for (let p = 3.75; p < 30; p += 7.5) for (const s of [-1, 1]) b.decal('line', s * 3.62, p, 0.17, 7.5, { alpha: 0.92 });
  for (let p = 2.5; p < 30; p += 5) if (across === null || Math.abs(p - across) > 3.4) for (const s of [-1, 1]) b.decal('dash', s * 1.2, p, 0.14, 2.6, { alpha: 0.9 });
  if (across !== null) for (let k = 0; k < 8; k++) b.decal('zebra', (k - 3.5) * 0.9, across, 0.45, 3.2);
  if (!river) {
    b.decal('manhole', rng.pick([-2.4, 2.4]), rng.range(4, 26), 0.8, 0.8);
    b.decal('patch', rng.range(-2.4, 2.4), rng.range(3, 27), 1.8, 2.6, { alpha: 0.45 });
  }
  b.decal('skid', rng.range(-2, 2), rng.range(6, 24), 1.3, 6, { alpha: 0.3 });
}

/** 建物を並べる。[名前, 側 (-1 左 / 1 右), 真ん中の道のり, 正面の x] */
function row(b, list) {
  for (const [n, side, p, x = FRONT] of list) b.put(`ny_${n}`, side * x, p, { rot: facing(side), y: 0.13, shadow: false });
}

const ENDS = [2.4, 27.6]; // どのチャンクでも同じ所に立てる。継ぎ目で地面の明るさがそろう
function lamps(b, list) {
  for (const p of list) for (const s of [-1, 1]) b.put('ny_lamp', s * 4.5, p, { rot: facing(s), shadow: false });
}

const VARIANTS = [
  // 劇場街の広場
  (b) => {
    base(b, { across: 21.4 });
    row(b, [['screen1', -1, 5], ['theater', -1, 15], ['screen2', -1, 25], ['theater', 1, 5], ['steps', 1, 15], ['screen1', 1, 25], ['tall1', -1, 15, 24], ['tall2', 1, 6, 24]]);
    lamps(b, ENDS);
    lamps(b, [10, 20]);
    b.put('ny_string', 0, 12.6, { y: 0.4, shadow: false });
    b.put('ny_string', 0, 24.6, { y: 0.4, shadow: false });
    b.put('ny_signal', -4.5, 23.6, { rot: 90, shadow: false });
    b.put('ny_cart', 5.3, 9.2, { rot: -90 });
    b.put('ny_boxes', -4.75, 7.6, { rot: 90 });
    b.put('ny_planter', -4.8, 26.4, { rot: 90 });
    b.put('ny_bin', 4.7, 12.4, { detail: true });
    b.put('ny_bench', 5.0, 16.4, { rot: 90 });
    b.put('ny_hydrant', 4.7, 26.2);
  },
  // 赤れんがの町と食堂
  (b) => {
    base(b);
    row(b, [['brick1', -1, 5], ['diner', -1, 15], ['brick3', -1, 22.5], ['brick4', -1, 27.5], ['brick2', 1, 5], ['brick4', 1, 12.5], ['brick3', 1, 17.5], ['brick1', 1, 25], ['brick2', -1, 15, 15.4], ['tall2', -1, 20, 26], ['tall1', 1, 12, 24]]);
    lamps(b, ENDS);
    lamps(b, [18]);
    b.put('ny_steam', -4.7, 21.6, { rot: 0 });
    b.put('ny_steam', 4.7, 8.8, { rot: 0 });
    b.put('ny_hydrant', -4.75, 9.4);
    b.put('ny_hydrant', 4.75, 21);
    b.put('ny_tree1', 5.1, 14.6);
    b.put('ny_tree1', -5.1, 25.4, { rot: 70 });
    b.put('ny_tree1', 5.1, 27.6, { rot: 200 });
    b.put('ny_boxes', 4.8, 5.6, { rot: -90 });
    b.put('ny_bin', -4.7, 13, { detail: true });
    b.put('ny_bin', 4.7, 23.4, { detail: true });
  },
  // れんがの塔のつり橋
  (b) => {
    base(b, { river: true });
    b.put('ny_river', 0, RIVER.p, { y: 0, shadow: false });
    b.put('ny_deck', 0, RIVER.p, { y: 0.13, shadow: false });
    b.put('ny_tower', 0, RIVER.p, { y: 0, shadow: false });
    b.put('ny_cable', 0, RIVER.p, { y: 0.13, shadow: false });
    lamps(b, ENDS);
    for (const s of [-1, 1]) b.put('ny_quay', s * 24.2, 27.4, { y: 0, shadow: false });
    b.put('ny_boat', -13, 17.5, { rot: 62, y: -3.1, shadow: false });
    b.put('ny_boat', 16, 20.5, { rot: -70, y: -3.1, shadow: false, scale: 0.9 });
  },
  // 高架の地下鉄と、段々の摩天楼と公園
  (b) => {
    base(b, { across: 26 });
    row(b, [['deco1', -1, 5], ['hotel', -1, 25], ['deco2', 1, 5], ['parkgate', 1, 25, 7.6], ['tall1', -1, 24, 24], ['tall2', 1, 3, 25], ['tall1', 1, 25, 24]]);
    b.put('ny_el', 0, 15, { y: 0, shadow: false });
    b.put('ny_stairs', 7.0, 10.9, { y: 0.13, shadow: false });
    b.put('ny_stairs', -7.0, 19.1, { rot: 180, y: 0.13, shadow: false });
    lamps(b, ENDS);
    b.put('ny_tree2', 11.2, 22.4, { rot: 40, y: 0.1 });
    b.put('ny_tree2', 11, 27.8, { rot: 160, y: 0.1 });
    b.put('ny_tree2', 16, 24.6, { rot: 250, y: 0.1, scale: 1.15 });
    b.put('ny_signal', 4.5, 28.4, { rot: -90, shadow: false });
    b.put('ny_planter', -4.8, 6.6, { rot: 90 });
    b.put('ny_planter', 4.8, 6.6, { rot: -90 });
    b.put('ny_bench', 5.2, 20.4, { rot: -90 });
    b.put('ny_boxes', -4.8, 9.2, { rot: 90 });
    b.put('ny_hydrant', 4.7, 9.2);
  },
];

export const newyork = {
  variants: VARIANTS.length,
  build(b, i, gate) {
    if (!gate) { VARIANTS[i](b); return; }
    base(b);
    row(b, [['deco2', -1, 5], ['theater', -1, 15], ['brick2', -1, 25], ['brick1', 1, 5], ['screen2', 1, 15], ['deco1', 1, 25], ['tall2', -1, 8, 24], ['tall1', 1, 18, 24]]);
    b.put('gate_newyork', 0, 4.2, { y: 0, shadow: false });
    b.put('newyork_sill', 0, 0.1, { y: 0, shadow: false });
    lamps(b, [10, 17.5]);
    lamps(b, ENDS);
    b.put('ny_string', 0, 17, { y: 0.4, shadow: false });
    b.put('ny_planter', 4.8, 13, { rot: -90 });
    b.put('ny_boxes', -4.8, 20.4, { rot: 90 });
    b.put('ny_tree1', -5.1, 27.4);
    b.put('ny_hydrant', 4.7, 20.6);
  },
};
