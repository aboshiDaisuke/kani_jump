// パリ: 夕焼けの始まり。石の街並みとカフェ、凱旋門、セーヌ川の橋、塔の足もとをくぐる公園。
import { facing, smooth } from './common.js';

const FRONT = 7.4; // 建物の正面の x
const KERB = 4.0;
const RIVER = { p: 15, half: 7.4, edge: 6.6 }; // 川の真ん中・幅の半分・橋のふちの x
const XS = [-60, -40, -28, -20, -14, -10, -8.2, -7.4, -6.8, -6.4, -5.4, -4.14, -4.0, -3.98, -3.4, -2.4, -1.2, 0, 1.2, 2.4, 3.4, 3.98, 4.0, 4.14, 5.4, 6.4, 6.8, 7.4, 8.2, 10, 14, 20, 28, 40, 60];
const ROSE = [1.0, 0.93, 0.9], PEARL = [0.95, 0.97, 1.0], HONEY = [1.0, 0.96, 0.84]; // 同じ形の石の色を変える

function base(b, { river = false, across = null, lawn = null } = {}) {
  const { rng } = b;
  const inRiver = (x, p) => river && Math.abs(x) > RIVER.edge && Math.abs(p - RIVER.p) < RIVER.half;
  b.xs = XS;
  b.height = (x, p) => (inRiver(x, p) ? -3.4 : 0.13 * smooth(KERB, KERB + 0.12, Math.abs(x)));
  b.mix = (x, p) => {
    const ax = Math.abs(x);
    if (ax <= 3.98) return [0, 0, 0, ax > 3.6 ? 0.8 : 1];
    if (ax <= 4.01) return [0, 1, 0, 0.55]; // 縁石のかげ
    if (lawn && lawn(ax, p)) return [1, 0, 0, 1]; // しばふ
    return [0, 1, 0, ax < 4.2 ? 1.05 : ax > 7 ? 0.9 : 1.1];
  };
  for (let p = 2.5; p < 30; p += 5) if (across === null || Math.abs(p - across) > 3.4) for (const s of [-1, 1]) b.decal('line', s * 1.2, p, 0.13, 2.4, { alpha: 0.85 });
  if (across !== null) for (let k = 0; k < 8; k++) b.decal('zebra', (k - 3.5) * 0.9, across, 0.45, 3.0);
  b.decal('manhole', rng.pick([-2.4, 2.4]), rng.range(4, 26), 0.8, 0.8);
  for (let i = 0; i < 5; i++) b.decal('leaves', rng.pick([-1, 1]) * rng.range(3.9, 6), rng.range(3, 27), 1.7, 1.7, { rot: rng.range(0, 360), alpha: 0.9, color: [1.5, 1.2, 0.8] });
}

/** 建物を並べる。[名前, 側 (-1 左 / 1 右), 真ん中の道のり, x, 色] */
function row(b, list) {
  for (const [n, side, p, x = FRONT, tint = null] of list) b.put(`pa_${n}`, side * x, p, { rot: facing(side), y: 0.13, shadow: false, tint });
}

/** 街灯。どのチャンクでも同じ列に立つ */
function lamps(b, list) {
  for (const p of list) for (const s of [-1, 1]) b.put('pa_lamp', s * 4.5, p, { shadow: false });
}

/** 角を曲がった先の町なみ。こちらを向いた建物で、奥のすき間をふさぐ */
function beyond(b, p = 29) {
  for (const s of [-1, 1]) {
    b.put('pa_back', s * 29.4, p, { y: 0, shadow: false, tint: s > 0 ? ROSE : null });
    b.put('pa_back', s * 49.4, p, { y: 0, shadow: false });
  }
}

function terrace(b, side, list) {
  list.forEach((p, i) => b.put('pa_table', side * (6.15 + 0.15 * (i % 2)), p, { rot: 90 + i * 25, detail: true }));
}

const VARIANTS = [
  // 石の街並みと、カフェのテラス
  (b) => {
    base(b, { across: 15 });
    row(b, [['haus1', -1, 5], ['slim1', -1, 12.5], ['slim2', -1, 17.5], ['haus3', -1, 25, FRONT, HONEY], ['haus4', 1, 5], ['haus2', 1, 15], ['haus1', 1, 25, FRONT, ROSE]]);
    lamps(b, [11, 25]);
    terrace(b, -1, [1.8, 3.6, 6.4, 8.2]);
    terrace(b, 1, [21.8, 23.6, 26.4, 28.2]);
    b.put('pa_menu', -5.1, 5, { rot: 50, detail: true });
    b.put('pa_menu', 5.1, 20.6, { rot: -20, detail: true });
    b.put('pa_flowers', -6.3, 25, { rot: 90 });
    b.put('pa_morris', 5.5, 8.2);
    b.put('pa_tree2', -5.7, 16.2, { rot: 40, scale: 0.85 });
    b.put('pa_tree2', 5.7, 16.6, { rot: 160, scale: 0.85 });
    b.put('pa_bollard', -4.55, 14, { rot: 90, detail: true });
    b.put('pa_bollard', 4.55, 13.4, { rot: 90, detail: true });
    b.put('pa_bench', 5.4, 3, { rot: -90 });
  },
  // 凱旋門と並木
  (b) => {
    base(b);
    row(b, [['slim2', -1, 2.5, FRONT, PEARL], ['slim1', 1, 2.5], ['slim1', -1, 27.5, FRONT, ROSE], ['slim2', 1, 27.5], ['back', -1, 15, 25], ['back', 1, 15, 25, HONEY]]);
    beyond(b);
    b.put('pa_arc', 0, 15, { y: 0.02, shadow: false });
    lamps(b, [8, 22]);
    for (const s of [-1, 1]) {
      [[8.6, 7.2, 1], [13.6, 7.6, 2], [14.4, 13.4, 1], [14.2, 19.4, 1], [8.6, 23.2, 2], [18.6, 9.8, 2], [18.8, 17, 1], [12.8, 24, 1], [18.4, 23.6, 1]].forEach(([x, p, k], i) => b.put(`pa_tree${k}`, s * x, p, { rot: i * 70 + s * 25 }));
      b.put('pa_bollard', s * 4.6, 5, { rot: 90, detail: true });
      b.put('pa_bollard', s * 4.6, 25, { rot: 90, detail: true });
      b.put('pa_bench', s * 7.6, 25.2, { rot: 0 });
      b.put('pa_hedge', s * 9.6, 8.6);
      b.put('pa_hedge', s * 12.8, 8.6);
    }
  },
  // セーヌ川の橋
  (b) => {
    base(b, { river: true, lawn: (ax, p) => ax > 8 && p > 23 });
    row(b, [['slim1', -1, 2.5, FRONT, HONEY], ['slim2', 1, 2.5]]);
    b.put('pa_river', 0, RIVER.p, { y: 0, shadow: false });
    b.put('pa_bridge', 0, RIVER.p, { y: 0.13, shadow: false });
    for (const s of [-1, 1]) {
      b.put('pa_back', s * 44, 25.4, { y: 0.1, shadow: false, tint: s > 0 ? HONEY : ROSE }); // 向こう岸。塔の公園が見えるように、道の近くは空けておく
      [[9.4, 24.4, 2], [14.8, 26.4, 2], [20.8, 24.2, 1], [26, 24.4, 2], [31, 23.6, 1]].forEach(([x, p, k], i) => b.put(`pa_tree${k}`, s * x, p, { rot: i * 70 + s * 20, y: 0.1 }));
      b.put('pa_tree2', s * 10.4, 5.8, { rot: 90 * s, y: 0.1 });
      for (const x of [11, 15.6, 20.2]) b.put('pa_books', s * x, 21.85, { y: 0, shadow: false });
      b.put('pa_books', s * 9.9, 8.15, { y: 0, rot: 180, shadow: false });
    }
    b.put('pa_boat', -15.5, 16.6, { y: -2.75, shadow: false });
    b.put('pa_boat', 19, 13.4, { y: -2.75, rot: 180, shadow: false });
    for (const s of [-1, 1]) { b.put('pa_fence', s * 7.5, 25.2, { rot: 90, shadow: false }); b.put('pa_bed', s * 6.3, 27.6, { rot: 90 }); }
    lamps(b, [2, 26]);
  },
  // 塔の足もとの公園
  (b) => {
    base(b, { lawn: (ax, p) => ax > 8 && ax < 34 });
    b.put('pa_tower', 0, 17, { y: 0, shadow: false });
    row(b, [['back', -1, 15, 36], ['back', 1, 15, 36, ROSE]]);
    beyond(b);
    b.put('pa_carousel', -12.2, 3.6);
    b.put('pa_fountain', 11.8, 3.4, { y: 0.08 });
    lamps(b, [6, 27]);
    for (const s of [-1, 1]) {
      for (const p of [1.7, 7.9, 11, 23.3, 27.6]) b.put('pa_fence', s * 7.5, p, { rot: 90, shadow: false });
      b.put('pa_bed', s * 6.4, 26, { rot: 90 });
      b.put('pa_bed', s * 9.4, 10.6, { rot: 0 });
      b.put('pa_hedge', s * 9.2, 28.6);
      b.put('pa_hedge', s * 12.4, 28.6);
      b.put('pa_bench', s * 6.7, 4.6 + (s > 0 ? 0 : 5), { rot: facing(s) });
      [[17, 3, 1], [16.6, 10.6, 2], [19.4, 15.4, 1], [17.4, 21, 1], [12.6, 25.2, 2], [22.6, 8, 1], [23.4, 20, 2], [8.9, 24.6, 1], [20.4, 26.2, 1]].forEach(([x, p, k], i) => b.put(`pa_tree${k}`, s * x, p, { rot: i * 80 + s * 30 }));
    }
  },
];

export const paris = {
  variants: VARIANTS.length,
  build(b, i, gate) {
    if (!gate) { VARIANTS[i](b); return; }
    base(b);
    row(b, [['haus2', -1, 5, FRONT, ROSE], ['haus4', -1, 15], ['haus1', -1, 25], ['haus3', 1, 5], ['slim1', 1, 12.5], ['slim2', 1, 17.5], ['haus2', 1, 25]]);
    b.put('gate_paris', 0, 4.2, { y: 0, shadow: false });
    b.put('paris_sill', 0, 0.1, { y: 0, shadow: false });
    lamps(b, [10, 24]);
    terrace(b, -1, [21.8, 23.6, 26.4, 28.2]);
    b.put('pa_morris', -5.5, 12.4, { rot: 120 });
    b.put('pa_flowers', 6.3, 5, { rot: -90 });
    b.put('pa_tree2', 5.7, 14.6, { scale: 0.85 });
    b.put('pa_tree2', -5.7, 17, { rot: 120, scale: 0.85 });
  },
};
