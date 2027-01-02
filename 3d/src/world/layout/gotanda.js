// 東京・五反田: ビル街、山手線のガードと、その上をこえる池上線の駅、駅前広場、東口の飲食ビル、西口のオフィス、桜の目黒川、坂の上の住宅。
// 本物と同じように、線路は駅の 1 か所だけ。16 チャンク (480 m) で 1 周する (ORDER)。
import { facing, offZebra, smooth } from './common.js';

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
  b.decal('patch', rng.range(-2.4, 2.4), offZebra(rng.range(3, 27), across), 1.8, 2.6, { alpha: 0.6 });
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
  // 4 駅前広場。バスと タクシーののりば
  (b) => {
    base(b, { across: 27 });
    b.put('go_station', -(FRONT + 6.4), 15, { rot: 90, y: 0.13, shadow: false });
    row(b, [['bldg5', -1, 26.5, 9.4], ['eat2', 1, 2.8], ['office2', 1, 15, 13.6], ['bldg4', 1, 26.5], ['tall1', -1, 4, 26], ['tall2', 1, 27, 26]]);
    b.put('go_bay', -9.6, 12.5, { y: 0.13, shadow: false });
    b.put('go_busstop', -6.0, 8, { rot: 90, y: 0.13 });
    b.put('go_bay', 9.6, 13.5, { y: 0.13, shadow: false });
    b.put('go_taxistop', 6.0, 11, { rot: -90, y: 0.13 });
    b.put('gotanda_wall', -9.6, 12, { y: 0.16 });
    b.put('gotanda_mover', 9.6, 9, { rot: 180, y: 0.16 });
    b.put('gotanda_mover', 9.6, 13.4, { rot: 180, y: 0.16 });
    b.put('go_clock', -5.7, 15.6, { y: 0.13 });
    b.put('go_sakura2', -5.6, 20.4);
    b.put('go_sakura2', 5.7, 18.6, { rot: 100 });
    b.put('go_hedge', 4.9, 15.4, { rot: 90 });
    street(b, [3.4, 23.6]);
  },
  // 5 東口の飲食ビル街
  (b) => {
    base(b);
    row(b, [['eat1', -1, 2.9], ['eat3', -1, 8.7], ['bldg3', -1, 16.6], ['eat2', -1, 24.5], ['slim1', 1, 2.6], ['eat2', 1, 8.1], ['eat1', 1, 13.9], ['slim2', 1, 19.3], ['eat3', 1, 24.8], ['tall2', -1, 10, 24], ['tall1', 1, 21, 24]]);
    street(b, [5.8, 21.7]);
    b.put('t_aboard', -5.2, 3.6, { rot: 60, y: 0.13 });
    b.put('t_aboard', 5.2, 13, { rot: -70, y: 0.13 });
    b.put('t_vend1', -6.6, 21, { rot: 90 });
    b.put('go_cycles', 5.4, 17.4, { rot: -90 });
    b.put('go_hedge', -4.9, 14.6, { rot: 90 });
  },
  // 6 大きな複合ビルと、その前の広場
  (b) => {
    base(b, { across: 3.4 });
    row(b, [['tower', 1, 16, 12.4], ['porch', 1, 16, 12.2], ['bldg2', -1, 5], ['eat3', -1, 13], ['bldg1', -1, 21], ['slim2', -1, 28], ['bldg5', 1, 1.8, 8.4], ['tall2', -1, 14, 24]]);
    for (const [x, p, k] of [[5.6, 9.4, 2], [5.6, 22.6, 2], [7.6, 27.4, 1]]) b.put(`go_sakura${k}`, x, p, { rot: p * 40, y: 0.1 });
    for (const p of [12.6, 19.6]) b.put('go_hedge', 5.0, p, { rot: 90 });
    b.put('t_bench', 6.2, 16, { rot: -90 });
    b.put('go_cycles', -5.4, 16.4, { rot: 90 });
    b.put('go_signal', -4.5, 5.8, { rot: 90, shadow: false });
    b.put('go_signal', 4.5, 1.0, { rot: -90, shadow: false });
    street(b, [7.4, 25.4]);
  },
  // 7 川ぞいの、桜の広場とカフェ
  (b) => {
    base(b);
    b.put('go_terrace', 9.4, 13, { rot: -90, y: 0.13, shadow: false });
    row(b, [['bldg1', -1, 26.5, 22], ['bldg2', 1, 27, 20], ['office2', 1, 3, 26], ['tall1', -1, 9, 27], ['bldg3', -1, -1, 22]]);
    for (const [x, p, k] of [[-5.6, 3, 1], [-9.8, 5.4, 2], [-6.4, 11, 2], [-11.2, 13, 1], [-5.6, 19, 1], [-9.6, 21, 2], [-6.2, 27, 2], [5.6, 2.6, 1], [5.4, 23.6, 1], [9.4, 24.6, 2], [9.6, 3.2, 2]]) b.put(`go_sakura${k}`, x, p, { rot: p * 50, y: 0.1 });
    for (const p of [7, 15]) b.put('t_bench', -6.6, p, { rot: 90 });
    b.put('go_guardrail', 4.4, 18.6, { rot: 90 });
    for (const p of [7.4, 22.6]) b.put('go_hedge', -4.9, p, { rot: 90 });
    street(b, [13.6, 29]);
  },
  // 8 西口のオフィス街。昼ごはんの車が来ている
  (b) => {
    base(b, { across: 25.6 });
    row(b, [['office1', -1, 8, 8.4], ['office2', -1, 22.5, 8.0], ['bldg4', 1, 5], ['office1', 1, 18.6, 9.6], ['slim1', 1, 28.2], ['tall2', -1, 28, 26], ['tall1', 1, 10, 27]]);
    b.put('go_kitchen', 6.3, 18.6, { rot: 180, y: 0.13 });
    b.put('t_aboard', 5.2, 15.4, { rot: -60, y: 0.13 });
    for (const p of [4, 11.6, 19.6]) b.put('t_tree', -5.4, p, { rot: p * 30 });
    b.put('t_tree', 5.4, 10.6, { rot: 70 });
    b.put('t_tree', 5.4, 23, { rot: 160 });
    b.put('go_hedge', -4.9, 7.8, { rot: 90 });
    b.put('go_signal', -4.5, 28, { rot: 90, shadow: false });
    b.put('go_signal', 4.5, 23.2, { rot: -90, shadow: false });
    street(b, [1.6, 15.6]);
  },
  // 9 坂の上の、しずかな住宅
  (b) => {
    base(b);
    row(b, [['home1', -1, 5.4], ['home2', -1, 16], ['home1', -1, 26], ['home2', 1, 4.6], ['home1', 1, 15], ['bldg3', 1, 25.4], ['tall1', -1, 20, 30], ['tall2', 1, 8, 30]]);
    for (const [x, p] of [[-5.5, 10.7], [5.5, 9.8], [5.5, 20.2], [-5.5, 21]]) b.put('go_sakura2', x, p, { rot: p * 60 });
    b.put('t_mirror', -4.7, 1.4, { rot: 20 });
    b.put('t_bike', 6.4, 13.4, { rot: -80 });
    b.put('t_post', -6.4, 24, { rot: 90 });
    b.put('t_vend2', 6.6, 28.6, { rot: -90 });
    b.put('go_guardrail', 4.4, 26, { rot: 90 });
    street(b, [6, 24]);
  },
];
/** 並ぶ順。線路 (1 と 3) は、となりあわせの 1 か所だけ。題字のムービーと お話の場面が、81 番目のガードと 6 番目の川を使っている */
const ORDER = [0, 1, 3, 4, 5, 6, 2, 7, 8, 0, 9, 5, 6, 8, 7, 9];
/** 線路。z = チャンクの中の道のり、dir = 走る向き (x)、wait = 駅で止まる秒数 */
const RAILS = {
  1: [{ train: 'go_train_loop', p: 16.55, y: 7.1, dir: 1, speed: 13, every: 14.5, at: 0 }, { train: 'go_train_loop', p: 13.45, y: 7.1, dir: -1, speed: 13, every: 14.5, at: 4.4 }],
  3: [{ train: 'go_train_ikegami', p: 14.1, y: 12.7, dir: 1, speed: 9, every: 25.5, at: 2, wait: 1.6 }],
};

export const gotanda = {
  variants: VARIANTS.length,
  order: ORDER,
  rails: RAILS,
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
