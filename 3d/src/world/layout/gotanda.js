// 東京・五反田: ビル街、山手線のガード、高い所にある池上線の駅、桜の目黒川。
import { facing, smooth } from './common.js';

const FRONT = 7.4; // ビルの正面の x
const KERB = 4.0;
const RIVER = { p: 15, half: 7.4, edge: 6.6 }; // 川の真ん中・幅の半分・橋のふちの x
const XS = [-60, -40, -28, -20, -13, -9, -7.4, -6.8, -6.4, -5.4, -4.14, -4.0, -3.98, -3.4, -2.4, -1.2, 0, 1.2, 2.4, 3.4, 3.98, 4.0, 4.14, 5.4, 6.4, 6.8, 7.4, 9, 13, 20, 28, 40, 60];

function base(b, { river = false, across = null } = {}) {
  const { rng } = b;
  const inRiver = (x, p) => river && Math.abs(x) > RIVER.edge && Math.abs(p - RIVER.p) < RIVER.half;
  b.xs = XS;
  b.height = (x, p) => (inRiver(x, p) ? -3.4 : 0.13 * smooth(KERB, KERB + 0.12, Math.abs(x)));
  b.mix = (x) => {
    const ax = Math.abs(x);
    if (ax <= 3.98) return [0, 0, 0, ax > 3.6 ? 0.82 : 1];
    if (ax <= 4.01) return [0, 1, 0, 0.55]; // 縁石のかげ
    if (ax < 4.2) return [0, 1, 0, 1.0];
    return ax > 7 ? [0, 1, 0, 0.85] : [0, 1, 0, ax > 6.5 ? 0.9 : 1.12];
  };
  for (let p = 3.75; p < 30; p += 7.5) for (const s of [-1, 1]) b.decal('line', s * 3.62, p, 0.17, 7.5, { alpha: 0.92 });
  for (let p = 2.5; p < 30; p += 5) if (across === null || Math.abs(p - across) > 3.4) for (const s of [-1, 1]) b.decal('dash', s * 1.2, p, 0.14, 2.6, { alpha: 0.85 });
  if (across !== null) for (let k = 0; k < 8; k++) b.decal('zebra', (k - 3.5) * 0.9, across, 0.45, 3.2);
  b.decal('manhole', rng.pick([-2.4, 2.4]), rng.range(4, 26), 0.8, 0.8);
  b.decal('patch', rng.range(-2.4, 2.4), rng.range(3, 27), 1.8, 2.6, { alpha: 0.6 });
  b.decal('skid', rng.range(-2, 2), rng.range(6, 24), 1.3, 6, { alpha: 0.35 });
  for (let i = 0; i < 9; i++) b.put('go_petals', rng.pick([-1, 1]) * rng.range(2.6, 5.6), rng.range(3, 27), { rot: rng.range(-20, 20), detail: true, shadow: false });
}

/** ビルを並べる。[名前, 側 (-1 左 / 1 右), 真ん中の道のり] */
function row(b, list) {
  for (const [n, side, p, x = FRONT] of list) b.put(`go_${n}`, side * x, p, { rot: facing(side), y: 0.13, shadow: false });
}

/** どのチャンクでも同じ所に立つ街灯と、歩道の小物 */
function street(b, lamps = [7.5, 22.5]) {
  for (const p of lamps) for (const s of [-1, 1]) b.put('go_lamp', s * 4.45, p, { rot: facing(s), shadow: false });
  for (const s of [-1, 1]) b.put('go_tactile', s * 5.75, 30, { y: 0.13, shadow: false, detail: true });
}

const VARIANTS = [
  // ビル街の交差点
  (b) => {
    base(b, { across: 15 });
    row(b, [['bldg1', -1, 5], ['slim1', -1, 12.6], ['bldg3', -1, 25], ['bldg2', 1, 5], ['slim2', 1, 17.4], ['bldg4', 1, 25], ['tall1', -1, 15, 24], ['tall2', 1, 13, 24]]);
    street(b, [4, 26]);
    b.put('go_signal', -4.5, 17.4, { rot: 90, shadow: false });
    b.put('go_signal', 4.5, 12.6, { rot: -90, shadow: false });
    b.put('go_hedge', -4.9, 9.4, { rot: 90 });
    b.put('go_hedge', 4.9, 21.2, { rot: 90 });
    b.put('go_cycles', 5.4, 7.6, { rot: -90 });
    b.put('go_sakura2', -5.4, 21.4);
    b.put('t_vend1', -6.6, 16.6, { rot: 90 });
    b.put('t_vend2', -6.6, 17.8, { rot: 90 });
  },
  // 山手線のガードと駅
  (b) => {
    base(b);
    row(b, [['bldg4', -1, 5], ['bldg2', -1, 25], ['bldg5', 1, 5], ['tall2', -1, 3, 24], ['tall1', 1, 28, 24]]);
    b.put('go_station', FRONT + 0.6, 25, { rot: -90, y: 0.13, scale: 0.83, shadow: false });
    b.put('go_guard', 0, 15, { y: 0, shadow: false });
    street(b, [8, 22]);
    b.put('go_guardrail', -4.4, 4, { rot: 90 });
    b.put('go_guardrail', 4.4, 4, { rot: 90 });
    b.put('go_hedge', -4.9, 25.5, { rot: 90 });
    b.put('t_post', 4.8, 20.4, { rot: -90 });
    b.put('go_cycles', -5.4, 9.2, { rot: 90 });
  },
  // 桜の目黒川
  (b) => {
    base(b, { river: true });
    row(b, [['slim2', -1, 2.5], ['slim1', 1, 2.5], ['slim1', -1, 27.5], ['slim2', 1, 27.5], ['bldg1', -1, 1.8, 26], ['bldg3', 1, 1.8, 26], ['bldg2', -1, 28.4, 26], ['bldg5', 1, 28.4, 26]]);
    b.put('go_river', 0, RIVER.p, { y: 0, shadow: false });
    b.put('go_bridge', 0, RIVER.p, { y: 0.13, shadow: false });
    for (const s of [-1, 1]) {
      [[5.4, 6.0, 1], [9.4, 6.2, 2], [13.6, 5.8, 1], [18.4, 6.2, 2], [24, 5.6, 1]].forEach(([x, d, k], i) => {
        b.put(`go_sakura${k}`, s * x, d, { rot: i * 70 + s * 20, y: 0.1 });
        b.put(`go_sakura${3 - k}`, s * (x + 0.5), 30 - d, { rot: i * 50 + 200 * s, y: 0.1 });
      });
    }
    street(b, [1.6, 28.4]);
  },
  // 池上線の高い駅
  (b) => {
    base(b, { across: 24.6 });
    row(b, [['bldg3', -1, 5], ['bldg5', -1, 25], ['bldg1', 1, 5], ['bldg2', 1, 25], ['tall1', 1, 2, 24], ['tall2', -1, 28, 24]]);
    b.put('go_ikegami', 0, 15, { y: 0, shadow: false });
    street(b, [8, 21]);
    b.put('go_signal', -4.5, 27, { rot: 90, shadow: false });
    b.put('go_sakura2', 5.4, 4.4);
    b.put('go_hedge', -4.9, 3.4, { rot: 90 });
    b.put('go_cycles', 5.4, 18.8, { rot: -90 });
    b.put('t_vend2', -6.7, 11.2, { rot: 90 });
    b.put('t_bench', -5.6, 18.4, { rot: 90 });
  },
];

export const gotanda = {
  variants: VARIANTS.length,
  build(b, i, gate) {
    if (!gate) { VARIANTS[i](b); return; }
    base(b);
    row(b, [['bldg2', -1, 5], ['bldg4', -1, 15], ['bldg1', -1, 25], ['bldg3', 1, 5], ['bldg5', 1, 15], ['slim1', 1, 22.5], ['slim2', 1, 27.5], ['tall2', -1, 10, 24], ['tall1', 1, 20, 24]]);
    b.put('gate_gotanda', 0, 4.2, { y: 0, shadow: false });
    b.put('gotanda_sill', 0, 0.1, { y: 0, shadow: false });
    street(b, [10, 24]);
    b.put('go_sakura2', -5.4, 17);
    b.put('go_sakura2', 5.4, 14, { rot: 120 });
    b.put('go_hedge', 4.9, 20, { rot: 90 });
    b.put('go_hedge', -4.9, 13, { rot: 90 });
  },
};
