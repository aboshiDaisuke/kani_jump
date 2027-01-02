// 京都: 五重塔・花街・市場・朱の橋・石の庭・千本鳥居・れんがのアーチ橋・竹林・長い木の橋・山ぼこ・舞台づくりの寺を、順にめぐる。
import { facing, smooth, wave } from './common.js';

const FRONT = 7.2; // 町家の正面の x (軒と いぬやらいは 1 m ほど道へ出る)
const KERB = 4.0;
const RIVER = { p: 15, half: 7.4, edge: 5.4 }; // 川の真ん中・幅の半分・橋のふちの x
const WIDE = { ...RIVER, half: 10.4 }; // 長い木の橋の、広い川
const XS = [-62, -44, -32, -24, -18, -14, -11, -9, -7.6, -6.4, -5.42, -5.38, -4.14, -4.0, -3.96, -3.66, -3.6, -2.4, -1.25, -1.2, -1.15, 0, 1.15, 1.2, 1.25, 2.4, 3.6, 3.66, 3.96, 4.0, 4.14, 5.38, 5.42, 6.4, 7.6, 9, 11, 14, 18, 24, 32, 44, 62];

/** side: 道の外の地面。town = 石だたみ、moss = こけと砂利の土手 (hill = 外へ のぼる高さ) */
function base(b, { side = 'town', river = false, hill = 0 } = {}) {
  const { rng } = b;
  const inRiver = (x, p) => river && Math.abs(x) > river.edge && Math.abs(p - river.p) < river.half;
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

/** 人や小物。[部品, x, 道のり, 向き] */
const folk = (b, list) => { for (const [n, x, p, rot = facing(Math.sign(x))] of list) b.put(`ky_${n}`, x, p, { rot, y: 0.13, shadow: false, detail: true }); };
const trees = (b, list) => { for (const [n, x, p, scale = 1] of list) b.put(`ky_${n}`, x, p, { rot: p * 37, scale }); };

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
    base(b, { river: RIVER });
    row(b, [[4, -1, 3], [5, 1, 3], [2, -1, 27], [1, 1, 27]]);
    b.put('ky_river', 0, RIVER.p, { y: 0, shadow: false });
    b.put('ky_bridge', 0, RIVER.p, { y: 0.10, shadow: false });
    for (const s of [-1, 1]) {
      [[3, 18.4], [5, 24.6]].forEach(([n, x]) => b.put(`ky_machi${s > 0 ? n : 6 - n}`, s * x, 26.4, { y: 0.1, shadow: false })); // 向こう岸の家
      b.put('ky_yuka', s * 12.6, 20.4, { y: 0, shadow: false });
      b.put('ky_yuka', s * 20.4, 20.4, { y: 0, shadow: false });
      b.put('ky_taiko', s * 27, RIVER.p, { y: 0, shadow: false });
      b.put('ky_momiji1', s * 7.0, 6.3, { rot: 40 + s * 30, y: 0.1 });
      b.put('ky_momiji3', s * 10.6, 5.6, { rot: 100 * s, y: 0.1 });
      b.put('ky_momiji2', s * 6.9, 23.2, { rot: 160 + s * 20, y: 0.1 });
      b.put('ky_pine', s * 16.0, 5.4, { rot: 90 + s * 90, y: 0.1 });
      b.put('ky_ichou', s * 21.0, 4.6, { rot: 30, y: 0.1 });
      b.put('ky_momiji1', s * 33, 24, { rot: 30, y: 0.1, scale: 1.3 });
      b.put('ky_momiji3', s * 29.6, 25.6, { rot: 70, y: 0.1, scale: 1.4 });
      b.put('ky_toro', s * 4.95, 5.6, { y: 0.13 });
    }
    backdrop(b, 42, [2, 29]);
    lamps(b, [1.8, 28.2]);
  },
  // 4 花街の石だたみ。べんがら格子の お茶屋、料亭の門、なまこ壁の蔵
  (b) => {
    base(b);
    backdrop(b);
    const at = (n, s, p, x = FRONT) => b.put(`ky_${n}`, s * x, p, { rot: facing(s), y: 0.13, shadow: false });
    at('ochaya1', -1, 5.4); at('ryotei', -1, 14.6, 6.4); at('machi3', -1, 21.6); at('kura', -1, 27.4, 7.0);
    at('ochaya2', 1, 4.4); at('kura', 1, 11.4, 7.6); at('ochaya1', 1, 19.4); at('machi5', 1, 27.2);
    trees(b, [['willow', -6.6, 10.6], ['willow', 6.6, 8.5, 0.9], ['willow', 6.5, 24.4], ['momiji2', -12.6, 13.4, 1.2], ['momiji1', 13.5, 11, 1.2], ['ichou', -15, 27, 1.2]]);
    lamps(b, [9, 24]);
    folk(b, [['maiko1', -5.5, 12.2, 30], ['maiko2', -5.3, 13.3, 20], ['maiko1', 5.6, 14.2, -30], ['monk', 5.4, 25.8, -20]]);
    b.put('ky_kasa', 5.7, 12.6, { rot: -90 });
    b.put('ky_oke', -5.7, 18.4, { rot: 90 });
    b.put('ky_bush1', -5.7, 24.6, { rot: 20 });
    b.put('ky_toro', -5.6, 16.8);
  },
  // 5 広い川にかかる、長い木の橋。色づいた山と、せきと、屋形船
  (b) => {
    base(b, { river: WIDE });
    b.put('ky_ooi', 0, WIDE.p, { y: 0, shadow: false });
    b.put('ky_togetsu', 0, WIDE.p, { y: 0, shadow: false });
    b.put('ky_yama', -36, 27.6, { y: -0.4, shadow: false });
    b.put('ky_yama', 37, 27.8, { y: -0.4, scale: 0.92, shadow: false });
    for (const s of [-1, 1]) {
      trees(b, [[s < 0 ? 'momiji3' : 'pine', s * 8.2, 27.8], ['momiji1', s * 13, 28.4, 1.2], ['momiji2', s * 6.9, 2.0], [s < 0 ? 'pine' : 'momiji3', s * 11, 2.0], ['willow', s * 16, 2.2, 1.2], ['ichou', s * 23, 1.8, 1.2]]);
      b.put('ky_yuka', s * 14, 23.2, { y: 0, shadow: false });
      b.put('ky_toro', s * 5.9, 1.7);
      b.put('ky_forest', s * 44, 3, { rot: facing(s), shadow: false });
    }
    b.put('ky_nodate', -16.5, 27.6, { rot: 0, shadow: false });
    folk(b, [['guest1', -9.6, 3.4, 180], ['guest2', -10.7, 3.4, 180], ['maiko2', 7.4, 3.2, 160]]);
  },
  // 6 石の庭。左は ほうき目の庭と大きなお堂、右は 白い塀と寺の門
  (b) => {
    base(b);
    backdrop(b, 27);
    b.put('ky_sekitei', -5.3, 15, { rot: 90, y: 0.13, shadow: false });
    b.put('ky_hojo', -14.9, 15, { rot: 90, y: 0.13, shadow: false });
    b.put('ky_sanmon', 7.0, 15, { rot: -90, y: 0.13, shadow: false });
    const wall = (s, x, p) => b.put('ky_whitewall', s * x, p, { rot: facing(s), y: 0.13, shadow: false });
    for (const p of [2.5, 7.5, 22.5, 27.5]) wall(1, 7.4, p);
    for (const p of [2.5, 27.5]) wall(-1, 6.4, p);
    trees(b, [['momiji1', 10, 4.6, 1.2], ['pine', 10.4, 9.4], ['momiji3', 10.6, 22.4, 1.1], ['ichou', 13.4, 27, 1.2], ['momiji2', 6.1, 10.2, 0.8], ['momiji1', -9.4, 3.4, 1.1], ['pine', -9.8, 26.8, 1.1], ['momiji3', -14.6, 4.6, 1.2], ['momiji1', -14.8, 25.8, 1.2]]);
    for (const [s, p] of [[-1, 6.2], [-1, 23.8], [1, 11.4], [1, 18.8]]) b.put('ky_toro', s * 5.8, p);
    b.put('ky_bush1', 6.0, 3.6, { rot: 20 });
    b.put('ky_bush2', 6.0, 20.6, { rot: 20 });
    folk(b, [['monk', 5.6, 16.6, -60], ['guest1', -5.0, 10.0, -90], ['guest2', -5.0, 11.1, -90]]);
  },
  // 7 色ガラスの屋根の市場。京野菜・つけもの・魚とたまご
  (b) => {
    base(b);
    backdrop(b);
    for (const p of [5, 15, 25]) b.put('ky_arcade', 0, p, { y: 0.13, shadow: false });
    b.put('ky_ichigate', 0, 0.5, { y: 0.13, shadow: false });
    [[1, 3, 2, 1, 3, 2], [2, 1, 3, 2, 1, 3]].forEach((row_, k) => row_.forEach((n, i) => b.put(`ky_ichiba${n}`, (k ? 1 : -1) * 7.0, 2.7 + i * 4.92, { rot: facing(k ? 1 : -1), y: 0.13, shadow: false })));
    folk(b, [['shop1', -5.7, 5.2], ['maiko2', 5.5, 7.6, 90], ['shop2', 5.6, 12.5], ['guest1', -5.6, 15, -90], ['shop1', 5.7, 22.4], ['maiko1', -5.5, 24.9, -90]]);
    b.put('ky_oke', 5.6, 17.4, { rot: -90 });
  },
  // 8 坂の上の、舞台づくりの寺と 三すじの滝
  (b) => {
    base(b, { side: 'moss', hill: 2.0 });
    backdrop(b, 28, [7.5, 22.5], 2.0);
    b.put('ky_butai', -10.2, 16, { rot: 90, y: 0, shadow: false });
    b.put('ky_taki', 8.2, 12, { rot: -90, y: 0, shadow: false });
    b.put('ky_ishidan', 6.8, 21, { rot: -90, y: 0.1, shadow: false });
    trees(b, [['momiji1', -7.7, 5.4, 1.1], ['momiji3', -8.7, 26.6, 1.1], ['momiji2', -8.2, 13.4], ['momiji2', -8.2, 19, 0.9], ['ichou', -13, 3.4, 1.2], ['momiji3', 10.4, 4.6, 1.2], ['momiji1', 14, 10, 1.4], ['momiji1', 8.8, 27, 1.2], ['momiji3', 14.4, 24, 1.5], ['cedar', 18, 6, 1.2], ['cedar', 19, 17, 1.3], ['cedar', -24, 6, 1.2], ['ichou', 13.6, 16.8, 1.2]]);
    for (const p of [6, 24.5]) for (const s of [-1, 1]) b.put('ky_toro', s * 5.7, p);
    folk(b, [['monk', 5.6, 17.4], ['maiko1', 5.7, 9, 40], ['guest1', -5.7, 9.8], ['guest2', -5.7, 10.9]]);
    b.put('ky_kasa', -5.7, 21.6, { rot: 90 });
  },
  // 9 祭りの山ぼこ。通りより高い柱と、ちょうちんの山
  (b) => {
    base(b);
    backdrop(b);
    b.put('ky_hoko', -7.6, 16, { rot: 0, y: 0.13, shadow: false });
    row(b, [[1, -1, 3], [4, -1, 27], [2, 1, 3], [5, 1, 9], [3, 1, 21.4], [1, 1, 27.3]]);
    for (const [n, p] of [[2, 9], [3, 15], [5, 21]]) b.put(`ky_machi${n}`, -12.2, p, { rot: 90, y: 0.13, shadow: false });
    b.put('ky_kura', 8.2, 15.2, { rot: -90, y: 0.13, shadow: false });
    b.put('ky_komagata', 6.5, 14.8, { rot: -50, y: 0.13, shadow: false });
    b.put('ky_chimaki', 5.8, 19.4, { rot: -90, y: 0.13, shadow: false });
    b.put('ky_komagata', -6.9, 23.0, { rot: 30, y: 0.13, shadow: false });
    folk(b, [['shop1', -6.5, 8.6, 180], ['shop2', -7.5, 8.2, 180], ['shop1', -8.6, 8.6, 180], ['maiko1', 5.6, 11.4, -100], ['guest1', 5.4, 12.4, -100], ['maiko2', 5.4, 16.8, -80], ['shop2', 6.9, 19.4]]);
    lamps(b, [6, 25]);
  },
  // 10 茶屋と赤い傘。向かいは 茶ばたけ
  (b) => {
    base(b);
    backdrop(b, 26);
    b.put('ky_chaya', -8.0, 11, { rot: 90, y: 0.13, shadow: false });
    b.put('ky_nodate', -6.6, 20.6, { rot: 0, y: 0.13, shadow: false });
    b.put('ky_chabatake', 7.4, 15, { rot: -90, y: 0.13, shadow: false });
    row(b, [[4, -1, 27.2], [2, 1, 3.2], [3, 1, 27]]);
    trees(b, [['momiji3', -8.8, 3.2, 1.1], ['momiji1', -11.6, 20.6, 1.3], ['ichou', -15.4, 17.6, 1.2], ['momiji2', -6.8, 23.8], ['momiji1', 19.6, 12, 1.4], ['momiji3', 20, 19, 1.4], ['pine', -13.6, 4.4]]);
    for (const p of [9.4, 13.2, 17, 20.8]) b.put('ky_fence', 5.7, p, { rot: 90, y: 0.1 });
    b.put('ky_kasa', -5.5, 5.6, { rot: 90 });
    b.put('ky_n_cafe', 5.4, 6.8, { rot: 8 });
    b.put('ky_toro', -5.7, 17.4);
    folk(b, [['guest1', -7.4, 19.8, 60], ['guest2', -7.4, 21.4, 60], ['maiko1', -5.6, 15.6, 40], ['shop2', 6.4, 22.8]]);
    lamps(b, [2, 24.6]);
  },
  // 11 れんがのアーチ橋と、小さな電車の駅
  (b) => {
    base(b);
    backdrop(b, 30, [3, 27]);
    b.put('ky_renga', 0, 15, { y: 0, shadow: false });
    b.put('ky_eki', 15, 18.9, { y: 0, shadow: false });
    row(b, [[5, -1, 3.2], [2, -1, 9.2], [1, 1, 3.2], [4, 1, 9.2], [3, -1, 21], [1, -1, 27], [5, 1, 27.2]]);
    trees(b, [['momiji1', 7.8, 21.8], ['momiji3', 9.4, 22.6, 1.1], ['ichou', -14, 9.6, 1.3], ['momiji3', 15.4, 9, 1.4], ['momiji1', -15, 21.6, 1.4], ['momiji3', 24, 8, 1.4], ['momiji1', -24, 9, 1.4], ['willow', -24, 21, 1.2]]);
    lamps(b, [6, 24]);
    for (const s of [-1, 1]) trees(b, [['cedar', s * 12.4, 28.6, 1.25], ['cedar', s * 16.4, 29.2, 1.05], ['cedar', s * 20, 27.5, 1.2]]); // 竹林の切り口をかくす
    b.put('ky_n_soba', -5.3, 12.2, { rot: 8 });
    b.put('ky_bench', 5.5, 20.0, { rot: -90 });
    folk(b, [['maiko2', 5.6, 11.6, -30], ['guest2', -5.6, 24.6]]);
  },
  // 12 しょうゆ蔵の通り。白かべの長い蔵と れんがの えんとつ、向かいは やきものの店
  (b) => {
    base(b);
    backdrop(b);
    b.put('ky_shoyu', -7.0, 13.4, { rot: 90, y: 0.13, shadow: false });
    b.put('ky_yakimono', 6.9, 9.6, { rot: -90, y: 0.13, shadow: false });
    b.put('ky_kura', 7.4, 24.6, { rot: -90, y: 0.13, shadow: false });
    row(b, [[2, -1, 26.6], [4, 1, 3], [1, 1, 17.6]]);
    trees(b, [['ichou', -6.9, 3.4], ['momiji3', -11, 2.2, 1.2], ['momiji1', 7.8, 28.9], ['willow', 6.5, 21.2], ['pine', -7.2, 22.6, 0.9], ['momiji1', 14, 11, 1.3]]);
    b.put('ky_oke', -5.6, 21.2, { rot: 90 });
    b.put('ky_bench', 5.5, 13.8, { rot: -90 });
    b.put('ky_bush2', -5.8, 5.2, { rot: 10 });
    folk(b, [['shop1', -5.8, 11.4], ['guest1', -5.5, 16.6], ['shop2', 5.7, 7.2, -100], ['maiko1', 5.4, 20.0, -30]]);
    lamps(b, [6.2, 22.6]);
  },
  // 13 五重塔から市場へ。町家の向かいに、白い蔵とそば屋ののぼり
  (b) => {
    base(b);
    backdrop(b);
    row(b, [[2, -1, 3.2], [1, -1, 26.8], [5, 1, 3.2], [3, 1, 9.4], [1, 1, 20.6], [4, 1, 26.8]]);
    for (const p of [10.8, 19.2]) b.put('ky_kura', -7.4, p, { rot: 90, y: 0.13, shadow: false });
    trees(b, [['momiji1', 8.4, 15], ['ichou', 13.2, 15], ['momiji3', -19, 8], ['pine', -17, 23]]);
    b.put('ky_kasa', -5.5, 8.4, { rot: 90 });
    b.put('ky_n_soba', 5.1, 18, { rot: -20 });
    b.put('ky_oke', -5.6, 22, { rot: 90 });
    folk(b, [['shop1', -5.6, 12], ['guest2', -5.2, 13.1, 110], ['guest1', 5.4, 15, -30], ['shop2', 5.4, 20]]);
    lamps(b, [5, 25]);
  },
  // 14 鳥居を抜けた先。石灯籠といちょう並木から、れんが橋の駅へ
  (b) => {
    base(b, { side: 'moss' });
    backdrop(b);
    for (const s of [-1, 1]) {
      walls(b, s, 11, 2.5, 6);
      for (const p of [3, 9, 15, 21, 27]) b.put('ky_ichou', s * 7.8, p, { rot: p * 31 * s });
      for (const p of [6, 18]) b.put('ky_toro', s * 5.6, p);
      trees(b, [['momiji3', s * 16, 6 + s], ['pine', s * 14, 14], ['momiji3', s * 16, 22 - s]]);
    }
    folk(b, [['monk', -5.5, 11, 15], ['guest1', 5.2, 21.8, -20], ['guest2', 5.2, 23, -40]]);
    lamps(b, [27]);
  },
];

/** 並ぶ順。名所は 1 周に 1 回: 塔 2・市場 4・朱の橋 6・石の庭 8・鳥居 9・れんが橋 11・竹林 12-13・長い橋 14・山ぼこ 16・舞台の寺 17 */
const ORDER = [12, 4, 0, 13, 7, 10, 3, 4, 6, 1, 14, 11, 2, 2, 5, 10, 9, 8];
/** 川を行く屋形船と、れんが橋の電車 */
const RAILS = {
  5: [0, 25].map((at) => ({ train: 'ky_yakata', p: 16.8, y: -1.7, dir: -1, speed: 3.6, every: 52, at })),
  11: [{ train: 'ky_tram', p: 15, y: 7.25, dir: 1, speed: 13, every: 15, at: 4 }],
};

export const kyoto = {
  variants: VARIANTS.length,
  order: ORDER,
  rails: RAILS,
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
