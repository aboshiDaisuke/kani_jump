// ちょうちん夏まつり: 森の参道をぬけて、屋台、花火の川、神社、盆おどりの広場へ。
// 名所は 1 周に 1 か所だけ (鳥居は、一の鳥居と二の鳥居)。22 チャンク (660 m) の間に同じ通りは 2 回まで (ORDER)。
import { facing, smooth, spread, wave } from './common.js';

const RIVER = { half: 7.4, edge: 5.4, deep: -3.4 }; // 川: 真ん中は p = 15。橋のふちの x
const POND = { half: 11.2, edge: 5.9, deep: -1.6 }; // 池: 参道が土手になって わたる
const XS = [...spread(-62, 62, 5.2, 0.65), -5.95, -5.42, -5.38, 5.38, 5.42, 5.95].sort((a, b) => a - b);
const STALL = 6.6; // 屋台の正面の x
const LAMP = [1.0, 0.42, 0.16];

/**
 * line: 道の両ふちの ちょうちん / cross: 頭の上の ちょうちんの道のり / trees: 森を置く側 / flat: 平らに広げる側 / pit: RIVER か POND
 * line を外した場所も、継ぎ目の近くの明るさは同じにする (明かりだけ置く)
 */
function base(b, { line = true, cross = [6, 16, 26], trees = [-1, 1], flat = [], pit = null } = {}) {
  const { rng } = b;
  b.xs = XS;
  const hill = (ax, p, x, from, to) => smooth(from, to, ax) * (2.6 + 0.8 * wave(p, 1, x * 0.1)) + smooth(24, 60, ax) * 7;
  b.height = (x, p) => {
    const ax = Math.abs(x);
    if (pit && ax > pit.edge && Math.abs(p - 15) < pit.half) return pit.deep;
    const near = smooth(0, 5, p) * smooth(30, 25, p) * (pit || flat.includes(Math.sign(x)) ? 1 : 0); // 継ぎ目では、となりと同じ高さ
    const y = hill(ax, p, x, 10, 26);
    const low = pit ? 0 : hill(ax, p, x, 22, 34) - smooth(24, 60, ax) * 3;
    return y + (low - y) * near + smooth(8.5, 11, ax) * 0.12 * wave(p, 3, x);
  };
  b.mix = (x) => {
    const ax = Math.abs(x);
    if (ax <= 4.2) return [0, 0, 0, ax > 3.9 ? 0.7 : 1];
    return [1 - smooth(8.2, 11, ax), smooth(8.2, 11, ax), 0, ax > 12 ? 0.75 : 1];
  };
  for (const s of [-1, 1]) {
    if (line) for (let p = 0; p < 30; p += 7.5) b.put('f_line', s * 4.62, p, { rot: 90 });
    else {
      b.put('f_post', s * 4.8, 0, { rot: 90 });
      for (const p of [1.5, 28.3]) b.light(s * 4.62, 3.4, p, LAMP, 2.6);
    }
  }
  for (const p of cross) {
    b.put('f_cross', 0, p, { shadow: false });
    for (const s of [-1, 1]) b.put('f_mast', s * 5.02, p);
  }
  for (let i = 0; i < 4; i++) b.decal('leaves', rng.range(-3.8, 3.8), rng.range(2, 28), 1.6, 1.6, { rot: rng.range(0, 360), alpha: 0.8 });
  for (let i = 0; i < 2; i++) b.decal('petals', rng.range(-3.6, 3.6), rng.range(2, 28), 1.5, 1.5, { rot: rng.range(0, 360) });
  if (rng.chance(0.7)) b.decal('puddle', rng.pick([-2.2, 1.8]), rng.range(4, 26), 1.6, 2.4, { alpha: 0.75 });
  for (const s of trees) {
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
/** 屋台を 1 つずつ、好きな道のりに。[名前, 側, 道のり] */
const shops = (b, list) => { for (const [n, side, p] of list) b.put(`f_${n}`, side * STALL, p, { rot: facing(side), shadow: false }); };

/** 大きな物と、その上や まわりの人。list は [名前, 右, 奥, 向き, 高さ, 大きさ] (部品から見た位置) */
function group(b, name, x, p, rot, list, y = 0) {
  b.put(name, x, p, { rot, y, shadow: false });
  const a = (rot * Math.PI) / 180;
  for (const [n, lx, ly, turn = 0, lz = 0, scale = 1.05] of list) {
    b.put(`f_${n}`, x + lx * Math.cos(a) - ly * Math.sin(a), p + lx * Math.sin(a) + ly * Math.cos(a), { rot: rot + turn, y: y + lz, scale, shadow: lz === 0 && y === 0 });
  }
}
/** 森のふち。杉と、奥の木立 */
function woods(b, list) {
  for (const [x, p, k, scale = 1] of list) b.put(`f_cedar${k}`, x, p, { rot: p * 47 + x * 13, scale });
}

const VARIANTS = [
  // 0 屋台の通り
  (b) => {
    base(b);
    stalls(b, ['takoyaki', 'wataame', null, 'ringo'], ['kingyo', 'banana', 'omen', 'yakisoba']);
    b.put('f_barrels', -7.4, 18.6, { rot: 90 });
    b.put('f_n_takoyaki', -5.5, 6.9, { rot: 12 });
    b.put('f_n_kakigori', 5.3, 14.7, { rot: 6 });
    b.put('f_toro', -5.9, 15.0);
    b.put('f_fence', -9, 22, { rot: 90 });
    b.put('f_inn', 21, 14, { rot: -90, y: 0.6, shadow: false });
  },
  // 1 朱の鳥居。11 番目が一の鳥居、15 番目が二の鳥居
  (b) => {
    base(b);
    stalls(b, ['omen', null, null, 'ramune'], ['yakisoba', null, null, 'corn']);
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
  // 2 森の中の屋台
  (b) => {
    base(b, { cross: [6, 26] });
    stalls(b, ['kakigori', 'ramune', 'yoyo', 'corn'], ['wataame', null, 'ringo', 'takoyaki']);
    b.put('f_inn', -20, 16, { rot: 90, y: 0.6, shadow: false });
    b.put('f_barrels', 7.4, 11.2, { rot: -90 });
    b.put('f_toro', 5.9, 7.7);
    b.put('f_toro', 5.9, 14.8);
    b.put('f_n_festival', -5.4, 14.8, { rot: 4 });
    b.put('f_n_takoyaki', 5.4, 22.4, { rot: 10 });
  },
  // 3 盆おどりの広場。大きな やぐらと、おどる輪
  (b) => {
    base(b, { trees: [1], flat: [-1] });
    stalls(b, [null, null, null, 'omen'], ['ringo', 'kingyo', 'kakigori', 'ramune']);
    const ring = Array.from({ length: 13 }, (_, k) => {
      const a = (2 * Math.PI * k) / 13;
      return [`dance${1 + (k % 4)}`, 5.2 * Math.sin(a), -5.2 * Math.cos(a), (a * 180) / Math.PI + 90];
    });
    group(b, 'f_bigyagura', -12, 12, 90, [...ring, ['cheer3', 0, 0.4, 0, 5.2, 1.35], ['dance1', -1.6, -1.6, 15, 2.8, 1.25], ['dance3', 1.6, -1.6, -15, 2.8, 1.25]]);
    b.put('f_strings', -12, 12, { rot: 90, shadow: false });
    for (const p of [7.5, 22.5]) b.put('f_forest', -27, p, { rot: 90, scale: 1.2, shadow: false });
    woods(b, [[-13, 25.4, 1], [-18, 27, 3], [-25, 22, 2], [-26, 2.5, 3]]);
    b.put('f_inn', -24.5, 25, { rot: 60, y: 0.2, shadow: false });
    for (const p of [1.5, 20.4]) b.put('f_toro', -5.9, p);
    b.put('f_n_festival', -5.5, 3.6, { rot: 6 });
    b.put('f_n_festival', -5.5, 18.6, { rot: 6 });
    b.put('f_n_kakigori', 5.4, 22.2, { rot: 6 });
  },
  // 4 花火の川と 木の橋。屋形船が くだる
  (b) => {
    base(b, { line: false, cross: [], trees: [], pit: RIVER });
    b.put('f_river', 0, 15, { y: 0, shadow: false });
    b.put('f_bridge', 0, 15, { y: 0, shadow: false });
    b.put('f_niagara', 18.4, 19.4, { y: 0, rot: 4, shadow: false });
    b.put('f_barge', -15.5, 17.4, { y: -2.5, shadow: false });
    const crowd = [['cheer1', -3.0, 0.4, 0, 0.39], ['sit1', -1.5, -0.6, 0, 0.39], ['sit3', 0.2, -0.7, 0, 0.39], ['cheer2', 1.7, 0.5, 0, 0.39], ['sit2', 3.1, -0.5, 0, 0.39]];
    group(b, 'f_seats', -10.6, 25, 0, crowd);
    group(b, 'f_seats', 10.6, 25, 0, crowd.map(([n, x, y, t, z]) => [n, -x, y, t, z]));
    group(b, 'f_seats', -11.4, 4.6, 180, crowd.slice(1, 4));
    b.put('f_seats', 20, 25.4, { y: 0, shadow: false });
    shops(b, [['corn', 1, 3.6]]);
    b.put('f_n_kakigori', 5.3, 6.4, { rot: 10 });
    for (const s of [-1, 1]) {
      b.put('f_toro', s * 5.9, 27.4);
      b.put('f_inn', s * 29, 28.6, { rot: 0, y: 0, shadow: false });
      woods(b, [[s * 15.5, 29, 1], [s * 22, 28.4, 3], [s * 14, 1.6, 2], [s * 20, 2.6, 3]]);
    }
    b.put('f_willow', -6.8, 2.6);
  },
  // 5 金魚と しゃてきの遊び場
  (b) => {
    base(b, { cross: [15] });
    shops(b, [['shateki', -1, 4.6], ['yoyo', -1, 21.4], ['omen', -1, 26.9], ['wanage', 1, 3.8], ['banana', 1, 10.6], ['kakigori', 1, 24.8]]);
    group(b, 'f_pool', -8.3, 13.2, 90, [['sit1', -1.9, -2.1, 220, 0, 0.95], ['sit2', 0.2, -2.85, 180, 0, 0.95], ['cheer1', 2.0, -2.0, 140, 0, 0.95]]);
    b.put('f_asagao', 7.0, 16.6, { rot: -90 });
    b.put('f_cheer3', 6.2, 19.6, { rot: -120 });
    b.put('f_sit3', 7.2, 20.4, { rot: -60 });
    b.put('f_toro', 5.9, 14.2);
    b.put('f_n_festival', -5.4, 17.8, { rot: 6 });
    b.put('f_inn', 20, 17, { rot: -90, y: 0.6, shadow: false });
  },
  // 6 みこしと、大だいこの舞台
  (b) => {
    base(b, { line: false, cross: [3], flat: [1], trees: [-1] });
    group(b, 'f_miki', -7.4, 6.2, 90, [['cheer1', -2.4, 1.5], ['sit3', 0, 1.5, 0, 0.3], ['dance3', 2.2, 1.5]]);
    group(b, 'f_mikoshi', -7.6, 16.6, 0, [['cheer2', -1.5, -2.9, 20], ['cheer3', 1.6, -2.6, -20], ['cheer2', 1.7, 2.6, -40]]);
    group(b, 'f_stage', 8.6, 13, -90, [['cheer2', -2.95, 2.0, 0, 1.07, 1.1], ['cheer2', 2.95, 2.0, 0, 1.07, 1.1], ['cheer3', 0, 0.75, 180, 1.77, 1.1]]);
    b.put('f_barrels', 7.4, 21.6, { rot: -90 });
    shops(b, [['takoyaki', -1, 24.6], ['ramune', 1, 4.0], ['wataame', 1, 26]]);
    for (const [x, p] of [[-5.9, 11.2], [-5.9, 21.6], [5.9, 19.2]]) b.put('f_toro', x, p);
    b.put('f_n_festival', 5.4, 6.8, { rot: 6 });
    b.put('f_n_festival', -5.4, 1.6, { rot: 6 });
    for (const p of [4, 24]) b.put('f_forest', 25, p, { rot: -90, scale: 1.2, shadow: false });
    woods(b, [[18, 3, 1], [17.4, 23, 3], [20, 14, 2], [22, 8, 3]]);
    b.put('f_inn', 24, 19, { rot: -90, y: 0.4, shadow: false });
  },
  // 7 神社の本殿と 神楽殿
  (b) => {
    base(b, { line: false, cross: [], flat: [-1, 1], trees: [] });
    b.put('f_honden', 10.4, 15, { rot: -90, y: 0, shadow: false });
    group(b, 'f_kagura', -8.6, 17, 90, [['dance3', -0.9, 1.2, 20, 1.36, 1.45], ['dance1', 1.1, 1.8, -25, 1.36, 1.45]]);
    b.put('f_chozu', -8.2, 6.4, { rot: 90 });
    b.put('f_ema', 7.2, 4.4, { rot: -90 });
    b.put('f_chouwall', -7.4, 26, { rot: 90, shadow: false });
    b.put('f_chouwall', 7.4, 26, { rot: -90, shadow: false });
    for (const p of [11.2, 18.8]) b.put('f_koma', 6.4, p, { rot: -90 + (p < 15 ? -25 : 25) });
    for (const p of [8, 21.8]) for (const s of [-1, 1]) b.put('f_toro', s * 5.7, p);
    for (const p of [1.8, 28.2]) b.put('f_toro', 5.7, p);
    b.put('f_cheer1', -6.3, 10.8, { rot: 60 });
    b.put('f_sit1', -6.2, 13.4, { rot: -90 });
    b.put('f_sit3', -6.1, 15.2, { rot: -80 });
    for (const s of [-1, 1]) for (const p of [5, 25]) b.put('f_forest', s * 27, p, { rot: facing(s), scale: 1.35, shadow: false });
    woods(b, [[21, 4, 3, 1.1], [18, 1.6, 1], [14, 27, 3], [21, 28, 2], [-14, 4, 1], [-15.5, 26, 3, 1.1], [-20, 14, 3], [-19, 21, 1], [-20, 8, 2]]);
  },
  // 8 七夕の竹かざり
  (b) => {
    base(b, { line: false, cross: [] });
    for (const [k, s, p] of [[1, -1, 3.6], [2, 1, 9], [2, -1, 14.4], [1, 1, 19.8], [1, -1, 25.4]]) b.put(`f_take${k}`, s * 4.95, p, { rot: s < 0 ? 0 : 180, shadow: false });
    for (const [s, p] of [[-1, 8.4], [1, 4.0], [1, 14.6]]) b.put('f_sasa', s * 6.9, p, { rot: facing(s), shadow: false });
    group(b, 'f_negai', -7.6, 20, 90, [['dance1', -1.2, -1.15, 180], ['cheer3', 0.9, -1.2, 170], ['cheer1', 2.7, -0.4, 100, 0, 0.8]]);
    shops(b, [['ramune', 1, 24.4], ['kakigori', -1, 14.2]]);
    b.put('f_asagao', 7.2, 19.6, { rot: -90 });
    b.put('f_sasa', -6.9, 27, { rot: 90, shadow: false });
    b.put('f_sit2', 6.0, 10.4, { rot: -70 });
    b.put('f_toro', 5.9, 9.0);
    b.put('f_inn', 21, 12, { rot: -90, y: 0.6, shadow: false });
  },
  // 9 風りんの回廊と ガラスの工房
  (b) => {
    base(b, { line: false, cross: [] });
    for (const p of [4.4, 10.4, 16.4, 22.4]) b.put('f_furin', 0, p, { shadow: false });
    group(b, 'f_glass', 7.6, 13.4, -90, [['cheer1', -1.6, 0.5, 0, 0]]);
    for (const [s, p] of [[-1, 7.4], [-1, 13.4], [1, 25.8]]) b.put('f_furinwall', s * 6.5, p, { rot: facing(s), shadow: false });
    b.put('f_asagao', -6.8, 19.4, { rot: 90 });
    b.put('f_asagao', 6.8, 6.8, { rot: -90 });
    b.put('f_asagao', -6.8, 3.0, { rot: 90 });
    shops(b, [['yoyo', -1, 25.8]]);
    b.put('f_sit1', 6.3, 20.0, { rot: -80 });
    b.put('f_cheer3', 6.4, 21.4, { rot: -110 });
    for (const p of [2.4, 22.8]) b.put('f_willow', 9.4, p, { rot: p * 30 });
    b.put('f_inn', -20, 10, { rot: 90, y: 0.6, shadow: false });
  },
  // 10 ちょうちんの山車と、竜の大あかり
  (b) => {
    base(b, { line: false, cross: [28], flat: [-1, 1], trees: [] });
    group(b, 'f_dashi', -8.2, 10, 0, [['cheer2', -1.2, -2.7], ['cheer3', 1.2, -2.7], ['cheer2', 1.0, -4.6, 180]]);
    group(b, 'f_nebuta', 8.4, 19, 0, [['dance1', -2.6, -4.4, 20], ['dance2', -2.7, -1.6, -60], ['dance4', -0.8, -5.2], ['dance3', 1.0, -5.4, -10]]);
    b.put('f_dashi', -17.5, 21, { rot: 30, scale: 1.1, shadow: false });
    shops(b, [['corn', -1, 21.6], ['takoyaki', -1, 26.8], ['wanage', 1, 3.6], ['ringo', 1, 9.4]]);
    for (const [n, p] of [['cheer1', 14.6], ['dance2', 16.0], ['sit1', 17.6]]) b.put(`f_${n}`, -6.3, p, { rot: 60 });
    b.put('f_n_festival', -5.4, 1.8, { rot: 6 });
    for (const p of [6, 24]) { b.put('f_forest', -27, p, { rot: 90, scale: 1.2, shadow: false }); b.put('f_forest', 27, p, { rot: -90, scale: 1.2, shadow: false }); }
    b.put('f_inn', 20, 7, { rot: -90, y: 0.2, shadow: false });
    woods(b, [[15, 27, 1], [20, 22, 3], [-15, 4, 2], [-20, 11, 3], [-13, 28, 1]]);
  },
  // 11 灯ろう流しの池。朱の橋の先に、うかぶ あずまや
  (b) => {
    base(b, { line: false, cross: [], trees: [], pit: POND });
    b.put('f_pond', 0, 15, { y: 0, shadow: false });
    b.put('f_taiko', -11.4, 16.2, { rot: 90, y: 0, shadow: false });
    b.put('f_ukimido', -19.6, 16.2, { rot: 90, y: -0.4, shadow: false });
    [[-9.4, 9.6, 1], [-11.4, 21.4, 2], [-17.6, 9.2, 2], [9.4, 9.4, 2], [10.6, 18.6, 1], [18.4, 13.4, 1], [19.6, 21, 2], [27, 16, 1]].forEach(([x, p, k], i) => b.put(`f_floats${k}`, x, p, { y: -0.76, rot: i * 50, shadow: false }));
    for (const s of [-1, 1]) {
      b.put('f_willow', s * 7.2, 1.9, { rot: 40 * s });
      b.put('f_willow', s * 8.6, 27.9, { rot: 100 * s });
      b.put('f_toro', s * 5.8, 3.0);
      b.put('f_toro', s * 5.8, 27.2);
      b.put('f_inn', s * 25, 28.8, { rot: 0, y: 0, shadow: false });
      woods(b, [[s * 14, 29, 1], [s * 18, 1.4, 3], [s * 33, 12, 3], [s * 34, 21, 1]]);
    }
    b.light(7, 1.0, 14, [1.0, 0.6, 0.3], 5).light(-7, 1.0, 14, [1.0, 0.6, 0.3], 5);
  },
  // 12 まつりの宿場。二階と三階の宿が 道ぎわに ならぶ
  (b) => {
    base(b, { line: false, cross: [15], trees: [], flat: [-1, 1] });
    b.put('f_inn', -8.2, 9, { rot: 90, y: 0, shadow: false });
    b.put('f_inn', 8.2, 21.4, { rot: -90, y: 0, shadow: false });
    for (const [s, p] of [[-1, 4.6], [-1, 9.6], [-1, 14.4], [1, 17], [1, 21.8], [1, 26.4]]) b.light(s * 6.7, 2.4, p, [1.0, 0.62, 0.32], 4.4);
    b.put('f_chouwall', 7.2, 8.4, { rot: -90, shadow: false });
    b.put('f_miki', -8.4, 21.6, { rot: 90, shadow: false });
    shops(b, [['banana', 1, 3.2]]);
    b.put('f_barrels', -6.6, 26.8, { rot: 90 });
    for (const [s, p] of [[-1, 5.2], [1, 25.2]]) b.put('f_toro', s * 5.7, p);
    b.put('f_asagao', 6.3, 12.6, { rot: -90 });
    b.put('f_n_festival', -5.4, 17.2, { rot: 6 });
    for (const [n, x, p, r] of [['cheer1', -5.9, 7.6, 40], ['dance2', -5.8, 9.2, 70], ['sit1', -6.2, 19.6, 60], ['dance4', 5.9, 19.6, -50], ['cheer3', 6.0, 21.2, -80], ['sit3', 6.1, 11.0, -60]]) b.put(`f_${n}`, x, p, { rot: r });
    for (const s of [-1, 1]) { b.put('f_forest', s * 27, 6, { rot: facing(s), scale: 1.3, shadow: false }); b.put('f_forest', s * 27, 24, { rot: facing(s), scale: 1.3, shadow: false }); }
    woods(b, [[-15, 19, 1], [-17, 25, 3], [-13.5, 28.6, 2], [14, 4, 3], [13, 10, 1], [18, 14, 2], [-20, 4, 3], [20, 26, 1]]);
  },
  // 13 夕すずみ。赤い もうせんの座敷と、やなぎ
  (b) => {
    base(b, { line: false, cross: [15], trees: [], flat: [-1, 1] });
    for (const [s, p] of [[-1, 6.4], [1, 14.6], [-1, 24]]) group(b, 'f_seats', s * 7.2, p, facing(s), [['sit1', -2.8, 0.3, 20, 0.39], ['sit2', 0.1, 0.5, -10, 0.39], ['sit3', 2.7, 0.2, -30, 0.39]]);
    shops(b, [['kakigori', 1, 5.4], ['corn', -1, 15.2], ['ramune', 1, 23.6]]);
    for (const [x, p] of [[-10.6, 11.2], [10.4, 9.6], [9.8, 19.6], [-10.4, 18.8], [9.4, 28]]) b.put('f_willow', x, p, { rot: p * 30 });
    b.put('f_asagao', 6.4, 28, { rot: -90 });
    b.put('f_sasa', -6.8, 11, { rot: 90, shadow: false });
    b.put('f_n_kakigori', 5.4, 9.0, { rot: 6 });
    for (const [s, p] of [[-1, 2], [1, 19.6], [-1, 18.6]]) b.put('f_toro', s * 5.7, p);
    b.put('f_dance1', 5.8, 11.2, { rot: -40 });
    b.put('f_cheer2', -5.8, 12.6, { rot: 60 });
    b.put('f_inn', -19, 12, { rot: 90, y: 0.2, shadow: false });
    for (const s of [-1, 1]) for (const p of [5, 25]) b.put('f_forest', s * 27, p, { rot: facing(s), scale: 1.3, shadow: false });
    woods(b, [[14, 4, 1], [15.5, 13, 3], [14, 24, 2], [-15, 2, 3], [-14.6, 26, 1], [20, 18, 1]]);
  },
];

/** 並ぶ順。1〜22 が お祭りの 1 ステージで、終わりは 本殿・夕すずみ・盆おどり。33〜40 は、題字のムービーと お話が使うので動かさない (33→1 34→2 36→0 37→1 39→3 40→0) */
const ORDER = [
  0, 0, 5, 10, 2, 1, 12, 8, 13, 4, 9, 0, 6, 2, 12, 11, 8, 9, 1, 5, 7, 13, 3,
  2, 10, 5, 12, 9, 6, 13, 8, 5, 9, 1, 2, 5, 0, 1, 13, 3, 0, 2,
];
/** 花火の川を くだる屋形船 */
const RAILS = { 4: [0, 23].map((at) => ({ train: 'f_yakata', p: 11.8, y: -1.8, dir: 1, speed: 4, every: 46, at })) };

export const festival = {
  variants: VARIANTS.length,
  order: ORDER,
  rails: RAILS,
  build(b, i, gate) {
    if (!gate) { VARIANTS[i](b); return; }
    base(b);
    b.put('gate_festival', 0, 3, { shadow: false });
    b.put('festival_sill', 0, 0.1, { y: 0, shadow: false });
    stalls(b, [null, 'takoyaki', 'ringo', 'kingyo'], [null, 'wataame', 'yakisoba', 'omen']);
    for (const s of [-1, 1]) {
      b.put('f_toro', s * 6.2, 1.6);
      b.put('f_toro', s * 6.2, 6.4);
    }
  },
};
