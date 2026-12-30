// パリ: 夕焼けの始まり。カフェの街並み、屋根つき商店街、花市場、住宅の並木道、画家の広場。
// 凱旋門・地下鉄の入口・川の橋・塔・ガラスのピラミッド・大聖堂・風車の劇場は、26 チャンク (780 m) の 1 周に 1 回だけ (ORDER)。
import { facing, smooth } from './common.js';

const FRONT = 7.4; // 建物の正面の x
const KERB = 4.0;
const RIVER = { p: 15, half: 7.4, edge: 6.6 }; // 川の真ん中・幅の半分・橋のふちの x
const PIT = { x0: 5.03, x1: 6.77, p0: 11, p1: 15.2 }; // 地下鉄へ下りる穴
const XS = [-60, -40, -28, -20, -14, -10, -8.2, -7.4, -6.8, -6.4, -5.4, -4.14, -4.0, -3.98, -3.4, -2.4, -1.2, 0, 1.2, 2.4, 3.4, 3.98, 4.0, 4.14, 5.4, 6.4, 6.8, 7.4, 8.2, 10, 14, 20, 28, 40, 60];
const ROSE = [1.0, 0.93, 0.9], PEARL = [0.95, 0.97, 1.0], HONEY = [1.0, 0.96, 0.84]; // 同じ形の石の色を変える

function base(b, { river = false, across = null, lawn = null, dig = null, xs = [] } = {}) {
  const { rng } = b;
  const inRiver = (x, p) => river && Math.abs(x) > RIVER.edge && Math.abs(p - RIVER.p) < RIVER.half;
  b.xs = xs.length ? [...new Set([...XS, ...xs])].sort((x, y) => x - y) : XS;
  b.height = (x, p) => (inRiver(x, p) ? -3.4 : dig?.(x, p) ?? 0.13 * smooth(KERB, KERB + 0.12, Math.abs(x)));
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

/** 明かりを 14 個までに、近い物どうしでまとめる。継ぎ目の近くの物は、となりと そろえるため残す */
function few(b) {
  const L = b.lights, edge = (q) => q.z > -6 || q.z < -24;
  while (L.length > 14) {
    let best = null;
    for (let i = 0; i < L.length; i++) for (let j = 0; j < i; j++) {
      const d = Math.hypot(L[i].x - L[j].x, L[i].y - L[j].y, L[i].z - L[j].z);
      if (!edge(L[i]) && !edge(L[j]) && L[i].x * L[j].x > 0 && (!best || d < best[0])) best = [d, i, j];
    }
    if (!best) break;
    const [d, i, j] = best, p = L[i], q = L[j];
    L.splice(i, 1);
    L[j] = { x: (p.x + q.x) / 2, y: (p.y + q.y) / 2, z: (p.z + q.z) / 2, r: (p.r + q.r) * 0.62, g: (p.g + q.g) * 0.62, b: (p.b + q.b) * 0.62, reach: Math.max(p.reach, q.reach) + d * 0.3 };
  }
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
  // 4 風車の劇場と、丘をのぼる石の階段 (上に白い聖堂)
  (b) => {
    base(b, { lawn: (ax, p) => ax > 24 });
    b.put('pa_hill', -8.4, 15, { rot: 90, y: 0.13, shadow: false });
    b.put('pa_church', -28, 15, { rot: 90, y: 7.1, shadow: false });
    b.put('pa_windmill', 9.5, 21.4, { rot: -8, y: 0.13, scale: 0.86 });
    b.put('pa_mill', 17.6, 22.6, { rot: -32, y: 0.13, shadow: false });
    row(b, [['vill3', -1, 2.6], ['vill2', -1, 27],  ['back', 1, 9, 32, HONEY]]);
    lamps(b, [6, 24]);
    b.put('pa_tree2', -5.7, 7.4, { rot: 30, scale: 0.85 });
    b.put('pa_tree2', -5.7, 22.6, { rot: 200, scale: 0.85 });
    b.put('pa_morris', 6.4, 5.4, { rot: 200 });
    b.put('pa_bench', -5.6, 11.2, { rot: 90 });
    b.put('pa_bike', -5.6, 19.8, { rot: 80 });
    for (const [x, p] of [[11, 3], [15.4, 6.4], [20, 3.4]]) b.put('pa_tree2', x, p, { rot: p * 50 });
    for (const [x, p] of [[6.4, 11.4], [9.2, 8.4], [10.6, 12.6]]) b.put('pa_table', x, p, { rot: p * 30, detail: true });
    b.put('pa_bed', 6.6, 1.8, { rot: 90 });
    b.put('pa_bed', 6.4, 15.4, { rot: 90 });
    b.put('pa_pots', 7.0, 27.4, { rot: -60 });
    b.put('pa_bollard', 4.6, 15.8, { rot: 90, detail: true });
    b.put('pa_bollard', 4.6, 23, { rot: 90, detail: true });
  },
  // 5 ガラスのピラミッドの広場。向かいは宮殿、空に熱気球
  (b) => {
    base(b);
    for (const p of [3.6, 26.4]) b.put('pa_pyramid2', 7.6, p, { y: 0.13, shadow: false });
    b.put('pa_pyramid', 17.2, 15, { rot: -90, y: 0.1, shadow: false });
    b.put('pa_pool', 13, 3.2, { rot: -90, scale: 0.55, y: 0.13, shadow: false });
    b.put('pa_pool', 13, 26.8, { rot: -90, scale: 0.55, y: 0.13, shadow: false });
    row(b, [['palace', -1, 15, 9.2], ['back', 1, 5, 36], ['back', 1, 25, 36, ROSE]]);
    lamps(b, [6, 24]);
    for (const p of [9.4, 20.6]) b.put('pa_bed', 6.6, p, { rot: 90 });
    for (const p of [3.6, 11, 19, 26.4]) b.put('pa_tree2', -6.2, p, { rot: p * 40, scale: 0.8 });
    for (const [x, p, k] of [[18.4, 2.0, 1], [23, 3, 2], [28.6, 5, 1], [29.6, 26, 2], [18.6, 28.6, 2], [23.6, 28.6, 1]]) b.put(`pa_tree${k}`, x, p, { rot: p * 50 });
    b.put('pa_bench', 6.2, 12.4, { rot: -90 });
    b.put('pa_bench', 6.2, 19.4, { rot: -90 });
    b.put('pa_bed', -5.9, 15, { rot: 90 });
    b.put('pa_easel', -5.6, 7.4, { rot: 60 });
    b.put('pa_bollard', 4.6, 9.4, { rot: 90, detail: true });
    b.put('pa_bollard', 4.6, 22, { rot: 90, detail: true });
  },
  // 6 大聖堂の広場
  (b) => {
    base(b);
    b.put('pa_cath', 15.6, 17.4, { rot: -38, y: 0.13, shadow: false });
    row(b, [['back', 1, 5, 27, ROSE], ['haus3', -1, 5, FRONT, PEARL], ['slim2', -1, 12.5], ['haus5', -1, 20, FRONT, HONEY], ['slim1', -1, 27.5]]);
    lamps(b, [6, 24]);
    b.put('pa_tree1', 6.6, 1.4, { rot: 30, scale: 0.85 });
    b.put('pa_tree1', 6.6, 28.6, { rot: 170, scale: 0.85 });
    b.put('pa_bed', 7.4, 5.4, { rot: 90 });
    b.put('pa_bed', 7.4, 13.4, { rot: 90 });
    b.put('pa_wallace', 9.4, 9.4, {});
    b.put('pa_bench', 5.8, 9.4, { rot: -90 });
    b.put('pa_bench', 5.8, 16.8, { rot: -90 });
    b.put('pa_tree1', 13.4, 3.4, { rot: 90 });
    b.put('pa_flowers', -6.3, 5, { rot: 90 });
    b.put('pa_macaron', -5.9, 17.4, { rot: 90 });
    b.put('pa_gallery', -5.9, 10.4, { rot: 90 });
    b.put('pa_menu', -5.1, 26, { rot: 40, detail: true });
    b.put('pa_bollard', 4.6, 15, { rot: 90, detail: true });
  },
  // 7 花市場
  (b) => {
    base(b);
    row(b, [['stall1', -1, 5.6, 6.9], ['stall2', -1, 14.6, 6.9], ['stall1', -1, 24.2, 6.9], ['stall2', 1, 4.8, 6.9], ['stall1', 1, 15.4, 6.9], ['stall2', 1, 25, 6.9],
      ['back', -1, 10, 12.2, PEARL], ['haus3', -1, 25, 12.4], ['haus1', 1, 5, 12.4, HONEY], ['back', 1, 20, 12.2, ROSE]]);
    lamps(b, [10.1, 20]);
    b.put('pa_pots', -5.5, 10.1, { rot: 90 });
    b.put('pa_pots', 5.6, 10.6, { rot: -90 });
    b.put('pa_pots', 5.5, 20.6, { rot: -60 });
    b.put('pa_pots', -5.6, 29.0, { rot: 110 });
    b.put('pa_bike', -5.6, 19.4, { rot: 70 });
    b.put('pa_tree2', -7.2, 19.4, { rot: 60, scale: 0.8 });
    b.put('pa_tree2', 7.2, 10.1, { rot: 10, scale: 0.8 });
    b.put('pa_tree2', 7.2, 20.2, { rot: 130, scale: 0.8 });
    b.put('pa_bench', -7.0, 10.1, { rot: 90 });
  },
  // 8 屋根つきの商店街。石の柱の歩道と、ガラス天井の小道の入口
  (b) => {
    base(b, { across: 15 });
    row(b, [['gal1', -1, 5, 8.2], ['passage', -1, 15], ['gal2', -1, 25, 8.2], ['gal2', 1, 5, 8.2, HONEY], ['haus5', 1, 15], ['slim3', 1, 22.5], ['slim2', 1, 27.5, FRONT, ROSE]]);
    lamps(b, [10.4, 19.6]);
    b.put('pa_macaron', 5.8, 18.0, { rot: -90 });
    b.put('pa_tree2', -5.6, 9.2, { rot: 10, scale: 0.8 });
    b.put('pa_tree2', -5.6, 21, { rot: 120, scale: 0.8 });
    b.put('pa_tree2', 5.6, 11.4, { rot: 70, scale: 0.8 });
    b.put('pa_bench', 5.4, 8.4, { rot: -90 });
    b.put('pa_morris', 5.5, 21.2, { rot: 120 });
    b.put('pa_bed', -5.5, 12, { rot: 90 });
    b.put('pa_table', 6.2, 26.2, { rot: 40, detail: true });
    b.put('pa_table', 6.0, 28.2, { rot: 100, detail: true });
    b.put('pa_bollard', -4.55, 17.6, { rot: 90, detail: true });
    b.put('pa_bollard', 4.55, 13.4, { rot: 90, detail: true });
  },
  // 9 つるのような地下鉄の入口と、水のみ場の広場
  (b) => {
    base(b, {
      across: 25, xs: [PIT.x0, PIT.x1, 5.04, 6.76],
      dig: (x, p) => (x > PIT.x0 && x < PIT.x1 && p > PIT.p0 && p < PIT.p1 ? -3.3 : null),
    });
    b.put('pa_metro', 5.9, 10.1, { y: 0.13, shadow: false });
    row(b, [['slim1', 1, 2.5, FRONT, HONEY], ['haus4', 1, 10, 8.4], ['haus5', 1, 20, 8.4, ROSE], ['slim2', 1, 27.5], ['slim3', -1, 2.5], ['slim1', -1, 27.5, FRONT, PEARL], ['back', -1, 15, 15.5, HONEY]]);
    b.put('pa_wallace', -6.4, 12.4, { scale: 1.15 });
    b.put('pa_kiosk', -6.4, 19.2, { rot: 40 });
    for (const [x, p] of [[-9.6, 7.4], [-12.2, 12.6], [-9.8, 16], [-12, 20.6], [-9.4, 23.4]]) b.put('pa_tree1', x, p, { rot: p * 50, scale: 0.85 });
    b.put('pa_bench', -8.4, 9.8, { rot: 90 });
    b.put('pa_bench', -8.2, 14.4, { rot: 90 });
    b.put('pa_bed', -7.0, 6.4, { rot: 90 });
    b.put('pa_bed', -7.0, 23.6, { rot: 90 });
    b.put('pa_tree2', 5.6, 20.4, { rot: 100, scale: 0.8 });
    b.put('pa_bike', 5.6, 17.6, { rot: 100 });
    lamps(b, [5, 22]);
    b.put('pa_menu', 5.0, 27.6, { rot: -40, detail: true });
  },
  // 10 画家の広場。小さな古い家と、画架と、クレープの屋台
  (b) => {
    base(b);
    row(b, [['vill1', -1, 3.8], ['vill3', -1, 10], ['vill4', -1, 16.2], ['vill2', -1, 26.6], ['vill2', 1, 3.4], ['vill4', 1, 10, 8.0], ['vill1', 1, 19.8], ['vill3', 1, 26], ['back', -1, 20, 24, HONEY], ['back', 1, 10, 24, ROSE]]);
    b.put('pa_tree1', -9.4, 21.6, { rot: 20 });
    b.put('pa_gallery', -7.6, 21.2, { rot: 90 });
    b.put('pa_easel', -5.7, 8.2, { rot: 70 });
    b.put('pa_easel', -5.8, 24.4, { rot: 110 });
    b.put('pa_easel', 5.9, 7.2, { rot: -70 });
    b.put('pa_crepe', 5.9, 14.9, { rot: -90 });
    b.put('pa_gallery', 5.9, 24.0, { rot: -90 });
    b.put('pa_table', -6.1, 3.4, { rot: 20, detail: true });
    b.put('pa_table', -6.0, 5.4, { rot: 70, detail: true });
    b.put('pa_table', 6.1, 19.2, { rot: 40, detail: true });
    b.put('pa_table', 6.0, 21, { rot: 100, detail: true });
    b.put('pa_tree2', -5.6, 13.2, { rot: 50, scale: 0.8 });
    b.put('pa_tree2', 5.6, 10.6, { rot: 150, scale: 0.8 });
    b.put('pa_pots', -6.3, 28.4, { rot: 90 });
    b.put('pa_menu', -5.1, 17.4, { rot: 40, detail: true });
    lamps(b, [6, 24]);
  },
  // 11 静かな住宅の並木道。鉄の門と、つたの屋敷
  (b) => {
    base(b, { lawn: (ax) => ax > 8.2 });
    row(b, [['villa1', -1, 5, 13.2], ['villa2', -1, 15, 14], ['villa1', -1, 25, 13.2, ROSE], ['villa2', 1, 5, 13.6, HONEY], ['villa1', 1, 15, 13.2, PEARL], ['villa2', 1, 25, 14, ROSE]]);
    for (const s of [-1, 1]) for (const p of [5, 15, 25]) b.put('pa_gate', s * 7.6, p, { rot: facing(s), y: 0.13, shadow: false });
    for (const s of [-1, 1]) for (const p of [1.4, 10.2, 19.8]) b.put('pa_tree1', s * 5.7, p + (s > 0 ? 1 : 0), { rot: p * 60 + s * 20, scale: 0.88 });
    b.put('pa_car1', 5.75, 6.6, { rot: 0, y: 0.13 });
    b.put('pa_car2', -5.75, 15.2, { rot: 180, y: 0.13 });
    b.put('pa_bench', -5.6, 6.2, { rot: 90 });
    b.put('pa_bench', 5.6, 16.6, { rot: -90 });
    b.put('pa_bike', -6.4, 24, { rot: 90 });
    b.put('pa_wallace', 6.0, 25.6, {});
    lamps(b, [6, 24].map((p) => p + 1.6));
  },
  // 12 パンとチーズの通り。左に菓子の台、右にクレープの屋台
  (b) => {
    base(b, { across: 26 });
    row(b, [['slim2', -1, 2.5, FRONT, HONEY], ['haus2', -1, 10], ['slim3', -1, 17.5], ['haus5', -1, 25, FRONT, PEARL], ['haus2', 1, 5, FRONT, ROSE], ['slim1', 1, 12.5], ['slim2', 1, 17.5, FRONT, PEARL], ['haus3', 1, 25]]);
    lamps(b, [8, 22]);
    b.put('pa_macaron', -5.9, 23.4, { rot: 90 });
    b.put('pa_macaron', -5.8, 5.4, { rot: 90 });
    b.put('pa_crepe', 5.9, 9.8, { rot: -90 });
    b.put('pa_flowers', 6.3, 24, { rot: -90 });
    b.put('pa_bike', -5.6, 13.4, { rot: 80 });
    b.put('pa_kiosk', -6.0, 19.4, { rot: 20, scale: 0.85 });
    terrace(b, 1, [14.4, 16.2, 18.4]);
    b.put('pa_menu', 5.0, 12.6, { rot: -40, detail: true });
    b.put('pa_bollard', 4.55, 28.4, { rot: 90, detail: true });
    b.put('pa_bollard', -4.55, 28.4, { rot: 90, detail: true });
  },
  // 13 広い歩道の並木の大通り。建物は奥、木は 2 列
  (b) => {
    base(b);
    row(b, [['haus4', -1, 5, 13, HONEY], ['haus3', -1, 15, 13], ['haus1', -1, 25, 13, PEARL], ['haus1', 1, 5, 13], ['haus2', 1, 15, 13, ROSE], ['haus4', 1, 25, 13]]);
    for (const s of [-1, 1]) {
      for (const p of [3, 11, 19, 27]) b.put('pa_tree1', s * 5.9, p, { rot: p * 40 + s * 30, scale: 0.92 });
      for (const p of [7, 23]) b.put('pa_tree2', s * 10.2, p, { rot: p * 60 + s * 30 });
      b.put('pa_bed', s * 7.4, 7, { rot: 90 });
      b.put('pa_bed', s * 7.4, 23, { rot: 90 });
      b.put('pa_bench', s * 7.2, 12.4, { rot: facing(s) });
      b.put('pa_table', s * 11.2, 3.4, { rot: 30, detail: true });
      b.put('pa_table', s * 11.2, 26.4, { rot: 80, detail: true });
    }
    b.put('pa_kiosk', -6.4, 15, { rot: 40 });
    b.put('pa_morris', 6.4, 15.6, { rot: 200 });
    b.put('pa_pots', 10.6, 13.4, { rot: -90 });
    b.put('pa_pots', -10.6, 17, { rot: 90 });
    lamps(b, [7, 23]);
  },
  // 14 公園わきの道。塔が見えてくる
  (b) => {
    base(b, { lawn: (ax, p) => ax > 8 });
    row(b, [['back', -1, 15, 30, HONEY], ['back', 1, 15, 30]]);
    for (const s of [-1, 1]) {
      for (const p of [1.8, 5, 8.2, 21.8, 25, 28.2]) b.put('pa_fence', s * 7.6, p, { rot: 90, shadow: false });
      for (const p of [12.4, 17.6]) b.put('pa_bed', s * 7.2, p, { rot: 90 });
      [[10, 4, 1], [15, 8, 2], [11, 24, 1], [16.4, 19, 2], [21, 3, 1], [21.4, 26, 2], [22, 13.6, 1]].forEach(([x, p, k], i) => b.put(`pa_tree${k}`, s * x, p, { rot: i * 80 + s * 30 }));
      b.put('pa_bench', s * 6.3, 5.2, { rot: facing(s) });
      b.put('pa_bench', s * 6.3, 24.4, { rot: facing(s) });
      b.put('pa_hedge', s * 13, 13.6, { rot: 90 });
    }
    b.put('pa_wallace', -9.6, 15, { scale: 1.2 });
    b.put('pa_gallery', 9.4, 15, { rot: -90 });
    b.put('pa_easel', 6.2, 9.6, { rot: -60 });
    lamps(b, [6, 24]);
  },
  // 15 つたの裏通り。低い家がならぶ
  (b) => {
    base(b);
    row(b, [['vill2', -1, 3, FRONT, PEARL], ['vill4', -1, 9.5], ['vill2', -1, 16, FRONT, ROSE], ['vill3', -1, 21.5], ['vill2', -1, 27], ['vill3', 1, 2.5], ['vill2', 1, 8], ['villa2', 1, 16, 13.4], ['vill1', 1, 25.5], ['back', -1, 15, 25, ROSE]]);
    b.put('pa_gate', 7.6, 16, { rot: -90, y: 0.13, shadow: false });
    b.put('pa_car2', 5.75, 16.2, { rot: 0, y: 0.13 });
    b.put('pa_bike', -5.7, 13, { rot: 80 });
    b.put('pa_bike', 5.8, 21.6, { rot: 100 });
    for (const [s, p] of [[-1, 5.6], [-1, 18.6], [1, 10.6], [1, 28.6]]) b.put('pa_pots', s * 5.9, p, { rot: facing(s) });
    b.put('pa_tree2', -5.6, 24, { rot: 40, scale: 0.85 });
    b.put('pa_tree2', 5.6, 5.6, { rot: 140, scale: 0.85 });
    b.put('pa_table', -6.1, 9.4, { rot: 60, detail: true });
    b.put('pa_table', 6.1, 25.2, { rot: 20, detail: true });
    lamps(b, [7, 21]);
  },
  // 16 石の柱の歩道の通り。両がわに、アーチが続く
  (b) => {
    base(b, { across: 15 });
    row(b, [['gal2', -1, 5, 8.2, PEARL], ['gal1', -1, 15, 8.2, HONEY], ['slim1', -1, 22.5], ['slim3', -1, 27.5, FRONT, ROSE], ['slim2', 1, 2.5], ['gal1', 1, 10, 8.2], ['gal2', 1, 20, 8.2, HONEY], ['slim1', 1, 27.5, FRONT, PEARL]]);
    lamps(b, [8, 22]);
    b.put('pa_bed', -5.4, 5, { rot: 90 });
    b.put('pa_bed', 5.4, 19, { rot: 90 });
    b.put('pa_easel', -5.5, 11.6, { rot: 70 });
    b.put('pa_wallace', 5.6, 5.6, { scale: 0.95 });
    b.put('pa_bench', -5.4, 18.6, { rot: 90 });
    b.put('pa_bench', 5.4, 10.6, { rot: -90 });
    b.put('pa_tree2', -5.6, 20.6, { rot: 90, scale: 0.8 });
    b.put('pa_tree2', 5.6, 24.8, { rot: 20, scale: 0.8 });
    b.put('pa_morris', -5.6, 25, { rot: 240 });
    terrace(b, 1, [26.4, 28.2]);
  },
];

/** 並ぶ順。3 凱旋門・7 地下鉄の入口・11 川の橋・15 塔・19 ピラミッド・22 大聖堂・25 風車。ふつうの通りは 2 回まで */
const ORDER = [8, 0, 7, 1, 11, 12, 10, 9, 16, 13, 8, 2, 15, 0, 14, 3, 7, 12, 16, 5, 11, 13, 6, 10, 15, 4];
/** 横切る乗り物。橋の下の船と、広場の空の熱気球 */
const RAILS = {
  2: [{ train: 'pa_bateau', p: 15.4, y: -2.75, dir: 1, speed: 4, every: 46, at: 16 }],
  5: [{ train: 'pa_balloon', p: 24, y: 13, dir: 1, speed: 2.4, every: 70, at: 32 }],
};

export const paris = {
  variants: VARIANTS.length,
  order: ORDER,
  rails: RAILS,
  build(b, i, gate) {
    if (!gate) { VARIANTS[i](b); if (i > 3) few(b); return; }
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
