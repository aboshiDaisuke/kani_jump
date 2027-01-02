// にぎやか商店街: ふみきり・アーケード・銭湯・川・公園・小学校・団地・神社の間を、性格のちがう通り (商店街・市場・駅前のビル・石がきの住宅・いちょう並木) でつなぐ。
// 1〜18 番がステージ。名所は その中で 1 回だけ (ORDER)。
import { facing, smooth } from './common.js';

const FRONT = 6.75; // 店の正面の x
const KERB = 4.0;
const RIVER = { p: 15, half: 7.6, edge: 5.42 }; // 川の真ん中・幅の半分・橋のふちの x
const SHOPS = [3, 9, 15, 21, 27];
const XS = [-60, -34, -20, -13, -9, -6.75, -5.45, -5.4, -4.14, -4.0, -3.98, -3.4, -2.4, -1.2, 0, 1.2, 2.4, 3.4, 3.98, 4.0, 4.14, 5.4, 5.45, 6.75, 9, 13, 20, 34, 60];

/** 横道 (店のかわりに抜けている所) の道のり。null なら無し */
function base(b, alley, river = false) {
  const { rng } = b;
  const inAlley = (x, p) => alley && Math.sign(x) === alley.side && Math.abs(p - alley.p) < 2.6;
  const inRiver = (x, p) => river && Math.abs(x) > RIVER.edge && Math.abs(p - RIVER.p) < RIVER.half;
  b.xs = XS;
  b.height = (x, p) => {
    const ax = Math.abs(x);
    if (inRiver(x, p)) return -3.4;
    if (inAlley(x, p) || ax <= KERB) return 0;
    return 0.13 * smooth(KERB, KERB + 0.12, ax);
  };
  b.mix = (x, p) => {
    const ax = Math.abs(x);
    if (inRiver(x, p)) return [0, 1, 0, ax < 6 ? 0.12 : 0.6];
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

/** left・right: 店の名前 (null は空き)。pole: 左に建物のない所は、引きこみ線のない t_pole2 */
function street(b, { left, right, alley = null, bunting = [], river = false, pole = 't_pole', leftLamp = 13.5 }) {
  const { rng } = b;
  base(b, alley, river);
  for (const [side, names] of [[-1, left], [1, right]]) {
    names.forEach((n, i) => {
      if (n) b.put(`t_${n}`, side * FRONT, SHOPS[i], { rot: facing(side), y: 0.13, shadow: false });
    });
  }
  // 電柱と電線は、どのチャンクでも同じ所に立ってつながる
  b.put(pole, -4.75, 1.4, { rot: 90 });
  for (const p of [6, 21]) b.put('t_lamp', 4.6, p, { rot: -90 });
  b.put('t_lamp', -4.6, leftLamp, { rot: 90 });
  for (const p of bunting) b.put('t_bunting', 0, p, { y: 0, shadow: false });
}

/** 後ろの建物の色。場所ごとに ちがう色と高さになる */
const PAINT = [[1, 0.72, 0.58], [0.68, 0.94, 0.86], [1, 0.90, 0.60], [0.74, 0.86, 1], [1, 0.97, 0.90], [0.98, 0.78, 0.80], [0.84, 0.92, 0.70]];
/** 後ろの建物。x は道から離れるほど大きい */
function behind(b, list) {
  for (const [n, side, p, x = 14.2] of list) {
    const k = Math.round(n * 5 + p * 3 + x + (side > 0 ? 4 : 0));
    b.put(`t_mid${n}`, side * x, p, { rot: facing(side), y: 0, shadow: false, tint: PAINT[k % 7], sy: 0.84 + ((k * 5) % 7) * 0.09 });
  }
}
/** 遠くの高いマンション。[側, 道のり, x, 色, 高さの倍率] */
function towers(b, list) {
  for (const [side, p, x, c, sy = 1] of list) b.put('t_tower', side * x, p, { rot: facing(side), y: 0, shadow: false, tint: PAINT[c], sy });
}
/** 道ぞいに 建物を置く。[名前, 側, 真ん中の道のり, 正面の x, 地面からの高さ, 色] */
function row(b, list, scale = 1) {
  for (const [n, side, p, x = FRONT, y = 0.13, c = null] of list) b.put(`t_${n}`, side * x, p, { rot: facing(side), y, scale, shadow: false, tint: c });
}
const EMPTY = [null, null, null, null, null];

const VARIANTS = [
  (b) => {
    street(b, { left: ['fruit', 'cafe', 'book', 'ie1', 'drug'], right: ['bread', 'soba', 'ie2', 'flower', 'toy'], bunting: [8, 24] });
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
    street(b, { left: ['yarn', 'toy', null, 'bread', 'soba'], right: ['drug', 'ie2', 'fruit', 'barber', 'ie1'], alley: { side: -1, p: 15 }, bunting: [20] });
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
    street(b, { left: ['barber', 'ie1', 'flower', 'fish', 'cafe'], right: ['yarn', 'ie2', 'bread', 'drug', 'soba'], bunting: [4, 15.5, 27] });
    behind(b, [[2, -1, 8], [3, -1, 21], [4, 1, 5], [1, 1, 18], [2, 1, 28]]);
    b.put('t_rail', -4.35, 7.2, { rot: 90 });
    b.put('t_rail', -4.35, 10, { rot: 90 });
    b.put('t_rail', 4.35, 25.6, { rot: 90 });
    b.put('t_bike', 5.0, 12.2, { rot: 95 });
    b.put('t_bike', 5.0, 13.0, { rot: 86 });
    b.put('t_planter', -4.7, 19.6, { rot: 90 });
    b.put('t_tree', -4.75, 25.6);
    b.put('t_aboard', 4.9, 16.6);
    b.put('t_vend2', -6.55, 11.8, { rot: 90 });
    b.put('t_post', 4.7, 3.0, { rot: -90 });
    b.put('t_nobori', 4.55, 19, { rot: 4 });
    b.decal('tomare', 0, 22, 2.4, 5, {});
  },
  (b) => {
    street(b, { left: ['soba', 'drug', 'yarn', 'toy', 'ie1'], right: ['cafe', 'dango', null, 'ie2', 'fruit'], alley: { side: 1, p: 15 }, bunting: [10] });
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
  // 4 ふみきりと、小さな駅。のりばの電車は、みくちゃんが近づくと出発して、まがって道を横切る (下の RAILS)
  (b) => {
    street(b, { left: EMPTY, right: ['cafe', 'fish', null, null, null], pole: 't_pole2', leftLamp: 27.6 });
    b.put('t_track', 0, 0, { y: 0.02, shadow: false });
    b.put('t_platform', -10.75, 6.5, { rot: -90, y: 0.1, scale: 0.8 });
    b.put('t_xgate', 0, 12.0, { y: 0.02, shadow: false });
    b.put('t_signal', 5.5, 12.6, { y: 0.13, scale: 1.35 });
    b.put('t_signal', -5.5, 20.2, { rot: 180, y: 0.13, scale: 1.35 });
    row(b, [['eki', -1, 24.6, 7.8]]);
    // 架線の柱 (18.4 m) から通りの端までに、ひさしもふくめて 2 軒を収める
    row(b, [['bld1', 1, 21.3, 7.0], ['dango', 1, 27]], 0.86);
    behind(b, [[1, -1, 6, 21], [3, -1, 17, 20], [4, 1, 4], [2, 1, 9.5, 24], [2, 1, 27]]);
    towers(b, [[-1, 25, 30, 3], [1, 8, 44, 0, 0.8]]);
    b.put('t_tree', -13.6, 17.6, { scale: 1.3, shadow: false });
    b.put('t_mirror', 4.7, 19.2, { rot: -40 });
    b.put('t_post', -5.0, 22.2, { rot: 90 });
    b.put('t_bike', -5.6, 26.4, { rot: 92 });
    b.put('t_nobori', 4.55, 8.6, { rot: -4 });
  },
  // 5 銭湯。からはふの玄関と 高いえんとつ
  (b) => {
    street(b, { left: EMPTY, right: ['barber', null, 'dango', null, 'fish'], bunting: [], pole: 't_pole2', leftLamp: 23.4 });
    b.put('t_chimney', -9.0, 3.6, { y: 0, shadow: false });
    b.put('t_sento', -7.35, 15, { rot: 90, y: 0.13 });
    b.put('t_yusign', -5.4, 6.2, { y: 0.13 });
    row(b, [['ie1', 1, 9, 6.75, 0.13, [1, 0.86, 0.80]], ['ie3', 1, 21, 6.9], ['bld2', -1, 26.4, 7.0]]);
    behind(b, [[4, -1, 29, 22], [1, 1, 6], [2, 1, 20], [3, -1, 6, 24]]);
    towers(b, [[1, 13, 32, 5], [-1, 15, 36, 1, 0.85]]);
    b.put('t_oke', -6.2, 10.6, { rot: 90, y: 0.13 });
    b.put('t_bike', -5.6, 19.0, { rot: 94 });
    b.put('t_bench', -5.8, 20.6, { rot: 90 });
    b.put('t_vend1', -6.9, 7.6, { rot: 40 });
    b.put('t_tree', 4.75, 12.2);
    b.put('t_planter', 4.7, 24, { rot: 90 });
  },
  // 6 神社。道をまたぐ 大鳥居と、大きなくすのき
  (b) => {
    street(b, { left: ['ie1', null, 'dango', null, 'cafe'], right: EMPTY });
    b.put('t_ootorii', 0, 4.4, { y: 0, shadow: false });
    b.put('t_sando', 6.6, 13.4, { rot: -90, y: 0.13, shadow: false });
    b.put('t_jinja', 11.6, 13.4, { rot: -90, y: 0.13 });
    b.put('t_koma', 7.9, 10.2, { rot: -50, y: 0.13 });
    b.put('t_koma', 7.9, 16.6, { rot: -100, y: 0.13 });
    b.put('t_ookusu', 10.2, 24, { y: 0.1, scale: 1.1 });
    row(b, [['ie3', -1, 9, 6.9, 0.13, [1, 0.9, 0.7]], ['ie2', -1, 21, 6.75, 0.13, [1, 0.94, 0.8]]]);
    behind(b, [[1, -1, 6], [3, -1, 19], [2, 1, 27, 24]]);
    towers(b, [[-1, 25, 32, 2], [1, 8, 40, 4, 0.8]]);
    for (const [x, p, k] of [[8.6, 1.6, 1.25], [14, 4.6, 1.7], [22, 9, 1.9], [23, 18, 2]]) b.put('t_tree', x, p, { rot: p * 40, scale: k, shadow: false });
    b.put('t_bench', 6.0, 20.4, { rot: -90 });
    b.put('t_nobori', -4.6, 13.0, { rot: 4 });
    b.put('t_bike', -5.0, 18, { rot: 90 });
  },
  // 7 公園。大きな タコの すべり台が 道の方を見ている
  (b) => {
    street(b, { left: EMPTY, right: ['toy', null, 'drug', null, 'fish'], pole: 't_pole2', leftLamp: 24.6 });
    b.put('t_lawn', -16.8, 15, { rot: 90, y: 0.13, scale: 1.22, shadow: false });
    b.put('t_tako', -10.8, 12.4, { rot: 12, y: 0.22, scale: 1.36 });
    b.put('t_parkgate', -5.9, 23.2, { rot: 90, y: 0.13, scale: 0.9 });
    b.put('t_swing', -8.4, 3.4, { rot: 20, y: 0.18 });
    b.put('t_gym', -10.4, 26.6, { rot: 12, y: 0.18 });
    b.put('t_sandbox', -13.6, 21.6, { rot: 84, y: 0.18 });
    row(b, [['ie3', 1, 9, 6.9, 0.13, [0.8, 0.95, 1]], ['ie1', 1, 21, 6.75, 0.13, [1, 0.8, 0.72]]]);
    for (const [x, p, k] of [[-15.6, 1.6, 1.5], [-20.5, 8, 1.9], [-20, 18, 2], [-8.4, 28.2, 1.45], [-13.4, 28.6, 1.5]]) b.put('t_tree', x, p, { rot: p * 50, scale: k });
    b.put('t_icho', -15.4, 5.2, { scale: 1.1 });
    behind(b, [[2, 1, 6], [3, 1, 21], [1, -1, 6, 29], [4, -1, 22, 29]]);
    towers(b, [[-1, 14, 42, 0], [1, 14, 34, 1]]);
    b.put('t_bench', -6.4, 18.0, { rot: 90 });
    b.put('t_bike', -5.4, 28.6, { rot: 90 });
    b.put('t_tree', 4.75, 11.8);
    b.put('t_nobori', 4.55, 28.8, { rot: 5 });
  },
  // 8 川と、赤いらんかんの橋。下を屋形船が通る
  (b) => {
    street(b, { left: EMPTY, right: EMPTY, pole: 't_pole2', river: true });
    row(b, [['bld1', 1, 27, 7.0], ['ie3', -1, 27, 6.9]]);
    for (const s of [-1, 1]) {
      b.put('t_bank', s * 32.4, 22.8, { y: 0.05, shadow: false });
      b.put('t_bank', s * 32.4, 7.2, { rot: 180, y: 0.05, shadow: false });
      b.put('t_willow', s * 13.6, 25.0, { rot: 80, scale: 1.1 });
      b.put('t_willow', s * 20.5, 5.0, { rot: 160, scale: 1.05 });
      row(b, [[s > 0 ? 'ie1' : 'ie2', s, 27.4, 26]]);
      b.put('t_icho', s * 17.6, 25.4, { scale: 1.1 });
    }
    b.put('t_ie1', 16.4, 26.4, { y: 0.05, tint: [1, 0.84, 0.76], shadow: false });
    b.put('t_ie3', -20.4, 26.4, { y: 0.05, tint: [0.78, 0.9, 1], shadow: false });
    b.put('t_river', 0, 15, { y: -2.3, shadow: false });
    b.put('t_bridge', 0, 15, { y: 0.15, shadow: false });
    behind(b, [[2, -1, 0.6, 27], [4, 1, 0.6, 25], [2, -1, 30, 30], [3, 1, 30, 30]]);
    towers(b, [[-1, 29, 40, 2], [1, 29, 42, 3, 0.8]]);
    b.put('t_nobori', 5.0, 28.6, { rot: -4 });
    b.put('t_willow', -9.4, 4.4, { rot: 40 });
    b.put('t_willow', 10.4, 4.0, { rot: 220 });
    b.put('t_bench', -6.4, 3.4, { rot: 90 });
    b.put('t_planter', 5.4, 2.6, { rot: 90 });
  },
  // 9 小学校。時計の塔が こちらを向く
  (b) => {
    street(b, { left: ['bread', null, 'fish', null, null], right: EMPTY });
    b.put('t_schoolgate', 6.4, 10.4, { rot: -90, y: 0.13 });
    b.put('t_yard', 19, 10.6, { y: 0.1, shadow: false });
    b.put('t_school', 17.2, 21.4, { y: 0.1 });
    b.put('t_goal', 23, 8.4, { rot: -90, y: 0.13 });
    b.put('t_gym', 10.4, 3.4, { rot: 8, y: 0.13 });
    b.put('t_flags', 14.6, 17.6, { y: 0.13 });
    row(b, [['ie1', -1, 9, 6.75, 0.13, [0.86, 0.94, 1]], ['ie3', -1, 21, 6.9, 0.13, [1, 0.88, 0.9]], ['ie2', -1, 27, 6.75]]);
    for (const [x, p, k] of [[15.4, 1.8, 1.3], [27, 3, 1.6]]) b.put('t_tree', x, p, { rot: p * 40, scale: k });
    behind(b, [[2, -1, 5], [1, -1, 19], [4, 1, 14, 34], [3, 1, 1, 30]]);
    towers(b, [[-1, 27, 30, 5], [1, 26, 42, 1]]);
    for (const p of [3.4, 6.1, 16]) b.put('t_rail', 4.45, p, { rot: 90 });
    for (let k = 0; k < 8; k++) b.decal('zebra', (k - 3.5) * 0.9, 10.4, 0.45, 3.4);
    b.put('t_mirror', 4.7, 12.8, { rot: -40 });
    b.put('t_tree', -4.75, 11.8);
    b.put('t_bike', -5.0, 17.8, { rot: 92 });
    b.put('t_planter', -4.7, 24, { rot: 90 });
  },
  // 10 団地と、給水塔
  (b) => {
    street(b, { left: EMPTY, right: [null, 'cafe', null, 'closed', null], bunting: [], pole: 't_pole2' });
    b.put('t_danchi', -9.4, 15, { rot: 90, y: 0.05 });
    b.put('t_tank', 14.5, 26, { rot: -90, y: 0, shadow: false });
    row(b, [['ie2', 1, 3, 6.75, 0.13, [1, 0.86, 0.7]], ['ie3', 1, 15, 6.9, 0.13, [0.84, 1, 0.86]], ['ie1', 1, 27, 6.75]]);
    behind(b, [[4, 1, 2], [2, 1, 14], [3, -1, 29, 24], [1, -1, 3, 26]]);
    towers(b, [[-1, 14, 34, 3, 0.9]]);
    b.put('t_bikeport', -7.0, 4.0, { rot: 90, y: 0.13, scale: 0.9 });
    for (const p of [3.2, 4.9]) b.put('t_bike', -6.9, p, { rot: 90 + p });
    for (const p of [9, 11.6, 17, 19.6, 22.2]) b.put('t_planter', -6.8, p, { rot: 90 });
    for (const [x, p, k] of [[-6.6, 25.4, 1.2], [-10, 28, 1.5], [-11.4, 1.4, 1.4]]) b.put('t_tree', x, p, { rot: p * 50, scale: k });
    b.put('t_post', -4.8, 8, { rot: 90 });
    b.put('t_vend1', 6.55, 18.4, { rot: -90 });
    b.put('t_tree', 4.75, 12);
  },
  // 11 アーケードと、映画館
  (b) => {
    street(b, { left: ['fish', 'book', 'barber', null, null], right: ['dango', 'toy', 'cafe', null, null] });
    b.put('t_arcname', 0, 3.9, { y: 0, shadow: false });
    for (const p of [4, 11]) b.put('t_arcade', 0, p, { y: 0.1, shadow: false });
    b.put('t_cinema', -7.3, 24, { rot: 90, y: 0.13 });
    row(b, [['bld2', 1, 21.33, 7.0], ['ie2', 1, 27.29, 6.75, 0.13, [1, 0.9, 0.7]]], 0.89);
    behind(b, [[3, -1, 5], [2, 1, 6], [1, 1, 16], [3, -1, 14, 30]]);
    towers(b, [[1, 27, 30, 2], [-1, 27, 32, 5, 0.9]]);
    b.put('t_planter', 4.75, 9.4, { rot: 90 });
    b.put('t_planter', -4.75, 9.4, { rot: 90 });
    b.put('t_bench', 4.9, 16.4, { rot: -90 });
    b.put('t_tree', 4.75, 25.4);
    b.put('t_aboard', -5.2, 19.6, { rot: 0 });
    b.put('t_nobori', 4.6, 19, { rot: 4 });
  },
  // 12 けいと市場。色の布の下に、山づみの台がならぶ
  (b) => {
    street(b, { left: EMPTY, right: EMPTY });
    row(b, [['ichi1', -1, 6.6, 7.2], ['ichi3', -1, 12.4, 7.2], ['ichi2', -1, 18.2, 7.2], ['ichi2', 1, 5.6, 7.2], ['fish', 1, 11.6, 6.9], ['ichi1', 1, 17.8, 7.2]]);
    row(b, [['ie2', -1, 25.6, 6.75, 0.13, [1, 0.8, 0.66]], ['bld1', 1, 25.6, 7.0, 0.13, [1, 0.96, 0.8]]]);
    b.put('t_ichiname', 0, 2.6, { y: 0, shadow: false });
    for (const p of [3.4, 13]) b.put('t_sail', 0, p, { y: 0.1, shadow: false });
    behind(b, [[1, -1, 5], [4, -1, 17], [3, 1, 6], [2, 1, 17]]);
    towers(b, [[1, 23, 28, 3], [-1, 26, 28, 0]]);
    for (const [x, p, r] of [[-5.4, 9.5, 80], [5.5, 8.6, -84], [5.6, 21.2, -96], [-5.6, 21.6, 90]]) b.put('t_crates', x, p, { rot: r });
    b.put('t_bike', 5.2, 23.2, { rot: 92 });
    b.put('t_nobori', 4.6, 14.7, { rot: 4 });
    b.put('t_nobori', -4.6, 15.4, { rot: -4 });
  },
  // 13 石がきの住宅の通り。段の上に 色のちがう家
  (b) => {
    street(b, { left: EMPTY, right: EMPTY });
    for (const p of [3, 9, 18.4, 24.4, 27]) b.put('t_wall', -6.3, p, { rot: 90, y: 0.1, shadow: false });
    for (const p of [3, 5.4, 14.8, 20.8, 26.8]) b.put('t_wall', 6.3, p, { rot: -90, y: 0.1, shadow: false });
    b.put('t_steps', -6.3, 13.7, { rot: 90, y: 0.13 });
    b.put('t_steps', 6.3, 10.1, { rot: -90, y: 0.13 });
    const Y = 1.62;
    row(b, [['ie3', -1, 4.6, 8.6, Y, [0.74, 0.88, 1]], ['ie1', -1, 11.4, 8.4, Y], ['ie3', -1, 19.6, 8.6, Y, [1, 0.78, 0.66]], ['ie2', -1, 26.4, 8.6, Y, [1, 0.92, 0.72]]]);
    row(b, [['ie1', 1, 3.6, 8.4, Y, [1, 0.84, 0.74]], ['ie3', 1, 13.6, 8.6, Y, [1, 0.92, 0.6]], ['ie2', 1, 20.2, 8.6, Y, [0.82, 0.94, 1]], ['ie1', 1, 26.6, 8.4, Y, [0.92, 1, 0.84]]]);
    b.put('t_tree', -8.2, 15.6, { scale: 1.3, y: Y });
    b.put('t_icho', 8.4, 8.4, { scale: 0.95, y: Y });
    behind(b, [[3, -1, 8, 22], [4, 1, 9, 22]]);
    towers(b, [[-1, 22, 32, 4], [1, 25, 34, 5, 0.8]]);
    b.put('t_mirror', -4.7, 12, { rot: 40 });
    b.put('t_mirror', 4.7, 8.4, { rot: -40 });
    b.put('t_vend2', 5.95, 17.4, { rot: -90 });
    b.put('t_post', -5.2, 21.6, { rot: 90 });
    b.put('t_bike', 5.2, 24, { rot: 92 });
    b.decal('tomare', 0, 19, 2.4, 5, {});
  },
  // 14 駅前のビル街。デパートの アドバルーンと、つき出した看板
  (b) => {
    street(b, { left: EMPTY, right: EMPTY });
    row(b, [['bld3', -1, 2.68, 7.0], ['bld4', -1, 10.89, 7.0], ['bld1', -1, 19.6, 7.0], ['bld2', -1, 26.34, 7.0, 0.13, [1, 0.92, 0.84]]], 0.98);
    row(b, [['bld2', 1, 4.0, 7.0], ['bld1', 1, 11.4, 7.0, 0.13, [1, 0.98, 0.7]], ['bld3', 1, 18.6, 7.0, 0.13, [0.96, 0.9, 1]]]);
    row(b, [['bread', 1, 25.4, 6.75]]);
    towers(b, [[-1, 5, 22, 1], [1, 9, 24, 0], [-1, 25, 26, 2, 0.8], [1, 27, 24, 3, 1.1]]);
    for (let k = 0; k < 8; k++) b.decal('zebra', (k - 3.5) * 0.9, 16.4, 0.45, 3.2);
    for (const p of [9.6, 19.4]) b.put('t_icho', 5.65, p, { scale: 0.8, rot: p * 40 });
    b.put('t_icho', -5.65, 18.2, { scale: 0.8 });
    b.put('t_planter', -4.8, 7.4, { rot: 90 });
    b.put('t_planter', 4.8, 14.2, { rot: 90 });
    b.put('t_bike', -5.2, 23.6, { rot: 90 });
    b.put('t_bike', -5.2, 24.4, { rot: 84 });
    b.put('t_bench', 5.2, 23.2, { rot: -90 });
  },
  // 15 いちょう並木。落ち葉の道と、しずかな家なみ
  (b) => {
    street(b, { left: ['closed', null, null, null, null], right: [null, null, null, 'drug', null] });
    for (const p of [4.6, 10.4, 16.4, 22.6, 28]) b.put('t_icho', -6.1, p, { rot: p * 50, scale: 0.94 });
    for (const p of [3.2, 9.4, 14.6, 25.4]) b.put('t_icho', 6.1, p, { rot: p * 70, scale: 0.9 });
    row(b, [['ie3', -1, 9.2, 7.6, 0.13, [1, 0.94, 0.82]], ['ie1', -1, 15.6, 7.4, 0.13, [1, 0.82, 0.72]], ['bld2', -1, 23.4, 7.4, 0.13, [1, 0.86, 0.8]]]);
    row(b, [['bld3', 1, 3.2, 7.4, 0.13, [1, 0.88, 0.8]], ['ie1', 1, 9.2, 7.4, 0.13, [0.84, 0.94, 1]], ['ie3', 1, 15.2, 7.6, 0.13, [0.8, 1, 0.92]], ['ie2', 1, 27, 7.0]]);
    behind(b, [[1, -1, 6, 18], [4, 1, 14, 18], [2, -1, 28, 18]]);
    towers(b, [[1, 24, 30, 1], [-1, 16, 34, 5]]);
    for (let k = 0; k < 14; k++) b.decal('leaves', (k % 2 ? 1 : -1) * (2.6 + (k * 7 % 5) * 0.75), 1.4 + k * 2.08, 2.1, 2.1, { rot: k * 67, color: [1.5, 1.15, 0.3] });
    b.put('t_bench', -5.4, 13.4, { rot: 90 });
    b.put('t_bench', 5.4, 19.6, { rot: -90 });
    b.put('t_post', 4.8, 17.6, { rot: -90 });
  },
];

// ならぶ順。1〜18 番 (30〜540m) がステージで、名所は 1 つおきに散らす。
// 23〜28 番は、お話とオープニングが使うので 今の景色のまま。残りは 終わりなしの面で見える。
const ORDER = [15, 0, 4, 14, 1, 11, 12, 5, 13, 8, 3, 7, 15, 9, 2, 10, 14, 6, 12, 15, 1, 4, 13, 3, 0, 1, 2, 3, 0, 12];

// 川を通る屋形船は、橋の下をくぐる。
// ふみきりの電車は、時計ではなく みくちゃんとの距離で動かす (gap: ふみきりまで何 m で出発するか、pace: みくちゃんの何倍の速さか)。道をわたりきってから みくちゃんが来るので、ぶつからない
const TRACK = [[-8, 0.4], [-8, 10], ...Array.from({ length: 12 }, (_, k) => { const a = (Math.PI / 24) * (k + 1); return [-1.5 - 6.5 * Math.cos(a), 10 + 6.5 * Math.sin(a)]; }), [92, 16.5]]; // 部品 t_track の線路のまん中
const RAILS = {
  4: [{ train: 't_tram', path: TRACK, from: 5.8, gap: 71, pace: 0.75, scale: 0.9, y: 0.3, road: 0.05 }],
  8: [
    { train: 't_boat', p: 18.2, y: -2.6, dir: 1, speed: 2.6, every: 71, at: 26 },
    { train: 't_boat', p: 12.4, y: -2.6, dir: -1, speed: 2.2, every: 84, at: 16 },
  ],
};

/** まわりを照らす光は 1 つの景色に 14 個まで。弱い物から へらす (光って見える玉は残る) */
function dim(b, most = 14) {
  if (b.lights.length <= most) return;
  const order = b.lights.map((l, i) => [l.reach + ((i * 7) % 11) * 0.01, i]).sort((x, y) => y[0] - x[0]).slice(0, most);
  const keep = new Set(order.map(([, i]) => i));
  b.lights = b.lights.filter((_, i) => keep.has(i));
}

export const town = {
  variants: VARIANTS.length,
  order: ORDER,
  rails: RAILS,
  build(b, i, gate) {
    if (!gate) { VARIANTS[i](b); dim(b); return; }
    street(b, { left: ['cafe', 'fruit', 'toy', 'book', 'bread'], right: ['flower', 'barber', 'soba', 'yarn', 'ie1'], bunting: [14, 25] });
    behind(b, [[2, -1, 5], [4, -1, 18], [1, 1, 7], [3, 1, 21]]);
    b.put('gate_town', 0, 4.2, { y: 0, shadow: false });
    b.put('town_sill', 0, 0.1, { y: 0, shadow: false });
    b.put('t_tree', 4.75, 10.5);
    b.put('t_tree', -4.75, 19);
    b.put('t_planter', -4.7, 8.2, { rot: 90 });
    b.put('t_planter', 4.7, 14, { rot: 90 });
    b.put('t_nobori', 4.55, 17.5);
    b.put('t_nobori', -4.55, 24);
    dim(b);
  },
};
