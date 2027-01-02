// ゆきのくに: 踏み固めた雪の道と合掌造りの里を出て、水車・温泉宿・きつねの神社・スキー場・山の駅・こおった湖・氷の谷を通り、雪まつりに着く。
// 26 チャンク (780 m) で 1 周する (ORDER)。名所は 1 周に 1 回だけ。
import { facing, smooth, spread, wave } from './common.js';

const XS = spread(-85, 85, 5.2, 0.4);

/** p の from から to までの間だけ 1 になる、なめらかな山。端 (0 と 30) では必ず 0 */
const span = (p, from, to, soft = 3) => smooth(from, from + soft, p) * (1 - smooth(to - soft, to, p));

/**
 * shape: 地面の高さを直す (x, p, もとの高さ)。端の 0 と 30 では、もとの高さのまま返すこと
 * clear: うしろの林を植えない所 (x, p) → true
 */
function base(b, { shape = null, clear = null } = {}) {
  const { rng } = b;
  b.xs = XS;
  const land = (x, p) => {
    const ax = Math.abs(x);
    const s = Math.sign(x);
    const bank = smooth(3.85, 5.0, ax) * (0.42 + 0.16 * wave(p, 2, s * 1.3) + 0.08 * wave(p, 5, x)); // 道の両わきに寄せた雪
    const dip = smooth(5.2, 7.5, ax) * 0.16;
    const field = smooth(8, 20, ax) * (0.35 + 0.3 * wave(p, 1, x * 0.15));
    const hill = smooth(20, 80, ax) * (13 + 3 * wave(p, 1, s + x * 0.03));
    return bank - dip + field + hill;
  };
  b.height = shape ? (x, p) => shape(x, p, land(x, p)) : land;
  b.mix = (x) => {
    const ax = Math.abs(x);
    const rut = Math.exp(-(((ax - 1.25) / 0.34) ** 2));
    return [smooth(3.3, 4.1, ax), rut * 0.9, 0, 1];
  };
  // そりの跡と足あと
  for (let i = 0; i < 5; i++) b.decal('foot', rng.range(-3.4, 3.4), rng.range(1, 29), 0.62, 1.25, { rot: rng.range(-16, 16) + (rng.chance(0.5) ? 180 : 0), alpha: 0.55, color: [0.75, 0.85, 1] });
  for (let i = 0; i < 3; i++) b.decal('pawprint', rng.range(-3.2, 3.2), rng.range(2, 28), 1.2, 1.6, { rot: rng.range(-40, 40), alpha: 0.55, color: [0.75, 0.85, 1] });
  // 林
  for (const s of [-1, 1]) {
    for (let i = 0; i < 6; i++) {
      const n = rng.pick(['s_fir1', 's_fir2', 's_fir1']);
      const [x, p, rot, scale] = [s * rng.range(20, 33), 2.5 + i * 5 + rng.range(-1.8, 1.8), rng.range(0, 360), rng.range(0.8, 1.25)];
      if (!clear?.(x, p)) b.put(n, x, p, { rot, scale, shadow: false });
    }
    for (const p of [7.5, 22.5]) if (!clear?.(s * 38, p)) b.put('s_forest', s * 38, p, { rot: facing(s), scale: 1.35, shadow: false });
  }
}

/** 木を [x, p, 種類, 大きさ] の並びで植える */
function firs(b, list) {
  for (const [x, p, n, k = 1] of list) b.put(`s_fir${n}`, x, p, { rot: b.rng.range(0, 360), scale: k });
}
function fence(b, side, from, n) {
  for (let i = 0; i < n; i++) b.put('s_fence', side * 5.1, from + 1.5 + i * 3, { rot: 90 });
}

/** 家や店を並べる。[名前, 側 (-1 左 / 1 右), 真ん中の道のり, 正面の x, 沈める深さ] */
function row(b, list) {
  for (const [n, side, p, x, y = 0.2] of list) b.put(`s_${n}`, side * x, p, { rot: facing(side), y });
}
/** 氷の灯ろうを、道ぞいに並べる */
function candles(b, side, ps, x = 4.95) {
  for (const p of ps) b.put('s_candle', side * x, p, { rot: facing(side) });
}

const VARIANTS = [
  // 0 合掌造りの里
  (b) => {
    base(b);
    b.put('s_house1', -10.6, 10, { rot: 90 });
    b.put('s_house2', 11, 21, { rot: -90 });
    firs(b, [[7.2, 5, 3], [9.4, 9, 1], [6.6, 12.4, 3, 0.85], [-7.2, 20.5, 1], [-10.5, 24.5, 2], [-6.6, 27, 3, 0.9], [15, 10, 2]]);
    fence(b, 1, 0, 3);
    fence(b, -1, 18, 4);
    b.put('s_lamp', 4.75, 13.8, { rot: -90 });
    b.put('s_lamp', -4.75, 3.2, { rot: 90 });
    b.put('s_toro', -5.6, 15.4);
    b.put('s_man', 6.4, 16.4, { rot: -60 });
    b.put('s_wood', -7.4, 4.2, { rot: 90, scale: 0.9 });
    b.put('s_jizo', 6.0, 26.6, { rot: -90 });
    b.put('s_house2', -20, 24, { rot: 90 });
    b.put('s_yagura', 23, 7, { rot: 20, shadow: false });
    candles(b, -1, [12.4, 17.6]);
    candles(b, 1, [18.6, 23.2]);
  },
  // 1 かまくらと納屋
  (b) => {
    base(b);
    b.put('s_kamakura', -7.2, 8.4, { rot: 78, scale: 1.15 });
    b.put('s_house2', -11.5, 21.5, { rot: 90 });
    b.put('s_barn', 9.4, 9.5, { rot: -90 });
    firs(b, [[-9.8, 2.5, 1], [-11, 13, 2, 0.9], [6.8, 18, 1], [9.6, 22.4, 2], [6.4, 25.5, 3], [12, 27.5, 1], [6.6, 2.4, 3]]);
    fence(b, 1, 15, 5);
    b.put('s_lamp', -4.75, 13.8, { rot: 90 });
    b.put('s_lamp', 4.75, 4.2, { rot: -90 });
    b.put('s_nobori', -5.2, 11.4, { rot: 8 });
    b.put('s_sled', 5.7, 12.8, { rot: 70 });
    b.put('s_toro', -5.8, 25.6);
    b.put('s_mound1', -6.4, 28.4, { shadow: false });
    b.put('s_kamakura', -8.6, 4.2, { rot: 60, scale: 0.8 });
    b.put('s_kamakura', 13.6, 15.2, { rot: -70, scale: 1.0 });
    b.put('s_car', 6.7, 7.4, { rot: 178 });
    b.put('s_hotel', 30, 12, { rot: -78, y: 1.2, shadow: false });
    candles(b, -1, [3.4, 6.2, 16.6, 19.4]);
  },
  // 2 林の道。雪だるまの家族
  (b) => {
    base(b);
    firs(b, [[-6.8, 3, 1], [-9.8, 6.4, 2], [-6.4, 9.6, 3], [-10.4, 12.6, 1], [-7.0, 15.4, 2, 0.8], [-10, 19.4, 2], [-6.6, 22.4, 1, 0.85], [-9.2, 26.8, 1], [7.0, 27.4, 1], [6.6, 1.6, 3]]);
    b.put('s_house1', 11, 14, { rot: -90 });
    fence(b, -1, 0, 5);
    fence(b, -1, 21, 3);
    b.put('s_sign', -5.2, 18.6, { rot: 14 });
    b.put('s_toro', 5.7, 6.2);
    b.put('s_toro', 5.7, 21.8);
    b.put('s_lamp', 4.75, 24.4, { rot: -90 });
    b.put('s_man', 6.6, 24.6, { rot: -40 });
    b.put('s_man', 7.6, 25.6, { rot: -20, scale: 0.7 });
    b.put('s_mound2', 5.8, 9.6, { shadow: false });
    b.put('s_xmas', 7.4, 4.6);
    b.put('s_jizo', -5.9, 16.2, { rot: 90, scale: 0.9 });
    b.put('s_crag', -34, 16, { rot: 84, y: 1.5, scale: 0.8, shadow: false });
    b.put('s_wood', 7.0, 19.0, { rot: -90, scale: 0.85 });
    candles(b, 1, [8.6, 11.4, 17]);
  },
  // 3 家と納屋の並ぶ道
  (b) => {
    base(b);
    b.put('s_house2', -11.2, 7, { rot: 90 });
    b.put('s_house1', 11.2, 23, { rot: -90 });
    b.put('s_barn', -9.4, 22.6, { rot: 90 });
    firs(b, [[6.8, 3.6, 1], [9.6, 7.6, 2], [6.6, 11, 3], [11.6, 13, 1], [-7, 14.4, 1], [-10.4, 16.6, 2], [-6.6, 28, 3]]);
    fence(b, 1, 3, 4);
    b.put('s_lamp', -4.75, 12.4, { rot: 90 });
    b.put('s_lamp', 4.75, 16.4, { rot: -90 });
    b.put('s_wood', -6.8, 26, { rot: 90, scale: 0.8 });
    b.put('s_nobori', 5.2, 18.4, { rot: 6 });
    b.put('s_mound1', 6.2, 28, { shadow: false });
    b.put('s_toro', -5.7, 2.2);
    b.put('s_stall3', -7.4, 18.2, { rot: 90, y: 0.2 });
    b.put('s_yagura', -24, 27, { rot: 40, shadow: false });
    b.put('s_car', 6.6, 14.6, { rot: -8 });
    b.put('s_house2', 21, 9, { rot: -90 });
    candles(b, -1, [5, 8.6, 15.6]);
  },
  // 4 スキー場。谷を ゴンドラがわたる
  (b) => {
    const slope = (x, p) => (x < -15 ? smooth(15, 60, -x) * 9 * span(p, 11, 29, 6) : 0);
    base(b, { shape: (x, p, h) => h + slope(x, p), clear: (x, p) => x < 0 && p > 12 });
    b.put('s_ropeway', 0, 20, { y: 0, shadow: false });
    row(b, [['lodge', 1, 9.4, 9.0, 0.2]]);
    b.put('s_cat', -8.6, 14.6, { rot: 62 });
    b.put('s_skis', 6.2, 15.8, { rot: -90 });
    b.put('s_skis', -6.0, 9.4, { rot: 90 });
    [[-11, 23, 20], [-15, 20.4, 30], [-19, 24, 18], [-24, 19.8, 30], [-29, 23, 20]].forEach(([x, p, r]) => b.put('s_gate', x, p, { rot: r + 50, shadow: false }));
    for (const x of [-9, -13, -17]) b.decal('sled', x, 21 + x * 0.1, 3, 6, { rot: 80, alpha: 0.7, color: [0.75, 0.85, 1] });
    b.put('s_stall1', -7.6, 4.2, { rot: 90, y: 0.2 });
    b.put('s_xmas', 7.6, 25.4);
    b.put('s_man', -6.4, 26.6, { rot: 60, scale: 1.2 });
    b.put('s_sled', -5.8, 18.4, { rot: 120 });
    b.put('s_sled', -6.2, 19.7, { rot: 100 });
    b.put('s_hotel', 31, 25, { rot: -80, y: 1.0, shadow: false });
    firs(b, [[-11.6, 1.8, 2], [13.6, 18.6, 1], [10.6, 22, 2], [12, 28, 1], [-9.8, 28.6, 1]]);
    b.put('s_lamp', 4.75, 2.2, { rot: -90 });
    b.put('s_lamp', -4.75, 12.2, { rot: 90 });
    b.put('s_lamp', 4.75, 22.4, { rot: -90 });
  },
  // 5 山の駅。石のめがね橋の上を、赤い列車が走る
  (b) => {
    base(b, { clear: (x, p) => Math.abs(p - 19) < 5 || (x < 0 && p < 14) });
    b.put('s_viaduct', 0, 19.5, { y: 0, shadow: false });
    row(b, [['station', -1, 7.4, 8.0, 0.35]]);
    b.put('s_xmas', -6.7, 13.2, { scale: 0.9 });
    b.put('s_hotel', 33, 6, { rot: -80, y: 1.6, shadow: false });
    b.put('s_stall2', 7.4, 6.2, { rot: -90, y: 0.2 });
    b.put('s_car', 6.9, 11.8, { rot: 6 });
    b.put('s_wood', -7.2, 25.2, { rot: 90 });
    b.put('s_man', 6.2, 15.2, { rot: -60 });
    firs(b, [[11, 12.6, 1], [13.4, 2, 2], [-9.6, 26.6, 1], [-13, 28, 2], [7.2, 25.4, 1], [10.8, 27.6, 2], [6.4, 1.4, 3, 0.9]]);
    fence(b, 1, 23.4, 2);
    b.put('s_lamp', -4.75, 1.8, { rot: 90 });
    b.put('s_lamp', 4.75, 9.2, { rot: -90 });
    b.put('s_lamp', -4.75, 26.4, { rot: 90 });
    candles(b, -1, [4.2, 10.8]);
    candles(b, 1, [3.2, 24.6, 27.6]);
  },
  // 6 こおった湖と、わかさぎ つりのテント
  (b) => {
    const lake = (x, p) => Math.hypot((x - 20.5) / 13.6, (p - 15) / 12.2);
    base(b, {
      shape: (x, p, h) => {
        if (x < 5) return h;
        const k = 1 - smooth(0.86, 1.06, lake(x, p));
        return h * (1 - k) + (-0.75) * k - (1 - smooth(1.0, 1.3, lake(x, p))) * Math.max(0, h - 0.5) * 0.7 * (1 - k);
      },
      clear: (x, p) => x > 0 && lake(x, p) < 1.12,
    });
    b.put('s_lake', 20.5, 15, { y: -0.12, shadow: false });
    b.put('s_tent1', 10.6, 9.6, { rot: -40, y: -0.1 });
    b.put('s_tent2', 14.2, 15.4, { rot: -30, y: -0.1 });
    b.put('s_tent3', 10.8, 20.6, { rot: -60, y: -0.1 });
    b.put('s_tent1', 20.6, 10.4, { rot: -30, y: -0.1 });
    b.put('s_tent3', 22, 21, { rot: -50, y: -0.1 });
    for (const [x, p, r] of [[9.2, 12.8, -60], [12.6, 12.2, 20], [9.6, 17.4, -110], [16.6, 19, 40]]) b.put('s_fishing', x, p, { rot: r, y: -0.1 });
    b.put('s_pier', 7.4, 23.6, { rot: 90, y: -0.05 });
    row(b, [['boathouse', -1, 8, 7.6, 0.25]]);
    b.put('s_car', -6.8, 13.6, { rot: 172 });
    b.put('s_xmas', -7.2, 17.4);
    b.put('s_house2', -11.4, 24, { rot: 90 });
    b.put('s_crag', 44, 14, { rot: -86, y: 3, scale: 0.9, shadow: false });
    fence(b, -1, 19, 3);
    firs(b, [[-6.8, 2, 3], [-12.6, 14.6, 2], [-6.8, 28.4, 3], [6.8, 1.6, 1], [10.6, 1.0, 2], [7.4, 28.8, 1]]);
    b.put('s_lamp', 4.75, 5.4, { rot: -90 });
    b.put('s_lamp', -4.75, 15.4, { rot: 90 });
    b.put('s_lamp', 4.75, 25.4, { rot: -90 });
    candles(b, 1, [9, 13, 17, 21]);
  },
  // 7 温泉宿と、おさるの露天ぶろ
  (b) => {
    base(b, { clear: (x, p) => x < 0 && p < 24 });
    row(b, [['ryokan', -1, 12.6, 9.0, 0.35], ['roten', 1, 13.4, 9.0, 0.2], ['ashiyu', 1, 5.6, 6.6, 0.15]]);
    b.put('s_yagura', 24, 24, { rot: 30, shadow: false });
    b.put('s_house2', 19, 7, { rot: -90 });
    for (const p of [5.4, 20.2]) b.put('s_toro', -5.9, p, { scale: 1.1 });
    b.put('s_nobori', 5.2, 9.4, { rot: 6 });
    b.put('s_nobori', 5.2, 17.8, { rot: 6 });
    b.put('s_man', -6.2, 24.4, { rot: 60 });
    b.put('s_stall1', 7.6, 22.4, { rot: -90, y: 0.2 });
    firs(b, [[-7.2, 27.4, 1], [-11, 25.6, 2], [13.4, 10, 2], [13.8, 17, 1], [12.4, 26.6, 2], [7.0, 27.8, 3], [-7, 1.6, 3], [8.6, 1.4, 1]]);
    b.put('s_lamp', -4.75, 2.6, { rot: 90 });
    b.put('s_lamp', 4.75, 19.6, { rot: -90 });
    b.put('s_lamp', -4.75, 22.8, { rot: 90 });
    candles(b, -1, [8.2, 17]);
    candles(b, 1, [11.6, 15.4]);
  },
  // 8 雪まつり
  (b) => {
    base(b, { clear: (x) => Math.abs(x) < 30 });
    row(b, [['castle', -1, 14.6, 9.2, 0.2], ['snowcrab', 1, 9.6, 8.2, 0.2], ['stall2', 1, 25.8, 7.5, 0.2], ['stall1', -1, 26.0, 7.6, 0.2], ['stall3', -1, 3.6, 7.5, 0.2]]);
    b.put('s_bunny', 6.6, 16.0, { rot: -90 });
    b.put('s_bunny', 8.6, 19.8, { rot: -60, scale: 1.3 });
    for (const p of [2, 12, 22]) b.put('s_garland', 0, p, { y: 0, shadow: false });
    b.put('s_xmas', 12.4, 23, { scale: 1.5 });
    b.put('s_xmas', 7.6, 2.4);
    b.put('s_hotel', -32, 20, { rot: 76, y: 1.0, shadow: false });
    b.put('s_hotel', 32, 12, { rot: -80, y: 1.0, shadow: false });
    candles(b, -1, [8.4, 11.2, 18, 20.6]);
    candles(b, 1, [6, 13.4]);
  },
  // 9 水車小屋と小川
  (b) => {
    const P = 17;
    base(b, {
      shape: (x, p, h) => {
        const ax = Math.abs(x);
        const k = smooth(4.9, 5.5, ax) * (1 - smooth(1.7, 3.4, Math.abs(p - P)));
        return h * (1 - k) - 1.5 * k;
      },
      clear: (x, p) => Math.abs(p - P) < 4.5,
    });
    b.put('s_stream', 0, P, { y: -0.95, shadow: false });
    b.put('s_bridge', 0, P, { y: 0.1, shadow: false });
    row(b, [['mill', -1, 11.0, 8.4, 0.3]]);
    b.put('s_house1', 11.6, 7.6, { rot: -90 });
    b.put('s_house2', -13.4, 26, { rot: 90 });
    b.put('s_crag', 34, 20, { rot: -84, y: 1.5, scale: 0.8, shadow: false });
    b.put('s_jizo', 6.0, 24.2, { rot: -90 });
    b.put('s_wood', -7.0, 5.4, { rot: 90 });
    b.put('s_kamakura', 8.6, 27.2, { rot: -70 });
    firs(b, [[-7, 2.2, 1], [-11.4, 3.4, 2], [7.6, 13.0, 1], [10.6, 22.6, 2], [-7, 22.4, 1], [6.8, 1.4, 3], [14.6, 26, 1]]);
    fence(b, 1, 1.4, 3);
    b.put('s_lamp', -4.75, 6.4, { rot: 90 });
    b.put('s_lamp', 4.75, 12.0, { rot: -90 });
    b.put('s_lamp', -4.75, 25, { rot: 90 });
    b.put('s_toro', -5.8, 24.8);
    candles(b, 1, [21.8, 27]);
  },
  // 10 きつねの神社
  (b) => {
    base(b, { clear: (x, p) => x < -6 && p > 8 && p < 24 });
    b.put('s_bigtorii', 0, 4, { y: 0, shadow: false });
    for (let i = 0; i < 5; i++) b.put('s_torii', -6.3 - i * 1.6, 16, { rot: 90, y: 0.3 + i * 0.02 });
    b.put('s_shrine', -15.4, 16, { rot: 90, y: 0.35 });
    b.put('s_fox', -5.9, 13.4, { rot: 74 });
    b.put('s_fox', -5.9, 18.6, { rot: 106 });
    b.put('s_ema', -7.4, 21.8, { rot: 90 });
    b.put('s_stall3', 7.5, 9.6, { rot: -90, y: 0.2 });
    for (const [x, p] of [[-9.4, 13.2], [-9.4, 18.8], [5.8, 14.8], [5.8, 21]]) b.put('s_toro', x, p);
    b.put('s_yagura', 25, 13, { rot: 10, shadow: false });
    b.put('s_house2', 11.4, 25, { rot: -90 });
    b.put('s_jizo', 6.1, 18, { rot: -90 });
    firs(b, [[-9.4, 5.6, 2], [-14.8, 8.4, 2], [-7.4, 25.8, 2], [-12, 24.4, 1], [-16.6, 8.2, 2], [-18, 25, 2], [8.4, 16.6, 1], [10.6, 13, 2], [7, 28.6, 3], [7.2, 3.4, 1], [-7, 1.8, 1]]);
    b.put('s_lamp', 4.75, 6.6, { rot: -90 });
    b.put('s_lamp', -4.75, 10.4, { rot: 90 });
    b.put('s_lamp', 4.75, 24, { rot: -90 });
    candles(b, -1, [21.4, 24.2]);
    candles(b, 1, [12.6, 27.4]);
  },
  // 11 氷の谷。岩のかべに、つららと こおった滝
  (b) => {
    base(b, { clear: () => true });
    for (const [side, p, x, k] of [[-1, 8.6, 9.6, 1], [-1, 22.8, 11.2, 0.8], [1, 7.0, 10.6, 0.82], [1, 21.2, 9.8, 1]]) b.put('s_cliff1', side * x, p, { rot: facing(side) + (k < 1 ? side * 8 : 0), y: 0, scale: k });
    b.put('s_icearch', 0, 14, { y: 0, scale: 1.14, shadow: false });
    for (const [x, p, k, s] of [[-5.9, 5.4, 1, 1.0], [6.0, 3.2, 2, 1.1], [-6.4, 20.4, 2, 1.3], [6.2, 23.8, 1, 1.2], [-7.6, 27, 1, 1.5], [7.8, 10.6, 1, 1.5], [6.4, 18.4, 2, 0.9]]) b.put(`s_crystal${k}`, x, p, { rot: p * 40, scale: s });
    b.put('s_crag', -26, 15, { rot: 86, y: 1, scale: 0.8, shadow: false });
    b.put('s_crag', 26, 15, { rot: -86, y: 1, scale: 0.8, shadow: false });
    firs(b, [[-6.8, 1.4, 3], [6.8, 28.6, 3], [-8.2, 15.8, 1, 0.7]]);
    b.put('s_mound3', -7.6, 10.4, { shadow: false });
    b.put('s_mound3', 7.4, 14.6, { shadow: false, rot: 70 });
    b.put('s_lamp', -4.75, 8.2, { rot: 90 });
    b.put('s_lamp', 4.75, 26.4, { rot: -90 });
    b.put('s_mound1', -6.4, 24, { shadow: false });
  },
  // 12 売店の通り「ゆきんこ市」
  (b) => {
    base(b);
    row(b, [['stall1', -1, 4.6, 7.4], ['stall2', -1, 10.2, 7.5], ['stall3', 1, 13.2, 7.4], ['stall2', 1, 18.8, 7.5], ['stall1', 1, 24.4, 7.4]]);
    b.put('s_house1', -12.4, 21.4, { rot: 90 });
    b.put('s_kamakura', 7.6, 6.4, { rot: -72, scale: 1.1 });
    b.put('s_xmas', -7.4, 15.4);
    b.put('s_xmas', 7.4, 28.4, { scale: 0.85 });
    b.put('s_yagura', 23, 20, { rot: 15, shadow: false });
    b.put('s_wood', -7.4, 27.4, { rot: 90 });
    b.put('s_man', -6.6, 18.4, { rot: 60 });
    b.put('s_man', 6.2, 9.8, { rot: -60, scale: 0.8 });
    b.put('s_sled', -5.7, 24, { rot: 80 });
    firs(b, [[-11.4, 8, 2], [-11, 13.6, 1], [12, 10, 2], [12.6, 15.6, 1], [11.6, 22, 2], [-7.2, 1.2, 3], [7, 2.0, 1], [12, 28, 1]]);
    b.put('s_lamp', 4.75, 3.4, { rot: -90 });
    b.put('s_lamp', -4.75, 13.0, { rot: 90 });
    b.put('s_lamp', 4.75, 21.6, { rot: -90 });
    b.put('s_nobori', -5.0, 7.4, { rot: 6 });
    b.put('s_nobori', 5.0, 16, { rot: 6 });
    candles(b, -1, [17, 20.4, 26]);
  },
  // 13 かまくらの村
  (b) => {
    base(b);
    for (const [x, p, r, k] of [[-7.4, 5, 74, 1.2], [-8.8, 10.4, 84, 1.5], [-7.2, 15.4, 96, 1.05], [7.6, 9.4, -78, 1.35], [7.2, 14.4, -90, 1.0], [9.6, 18.4, -96, 1.6], [13.4, 11.4, -80, 1.3], [-14, 14, 90, 1.4]]) b.put('s_kamakura', x, p, { rot: r, scale: k });
    b.put('s_barn', -9.6, 24, { rot: 90 });
    b.put('s_house1', 14.6, 26.4, { rot: -90 });
    b.put('s_crag', -36, 12, { rot: 86, y: 1.5, scale: 0.75, shadow: false });
    b.put('s_man', -5.9, 12.8, { rot: 70, scale: 1.1 });
    b.put('s_man', 5.9, 11.8, { rot: -70, scale: 0.8 });
    b.put('s_sled', 5.8, 22.2, { rot: 60 });
    b.put('s_car', 6.8, 24.8, { rot: 176 });
    b.put('s_jizo', -5.9, 19.2, { rot: 90 });
    firs(b, [[-11.6, 5.4, 2], [-11.8, 19, 1], [7.4, 3.8, 1], [11, 5.6, 2], [7.2, 28.6, 3], [-7, 28.8, 1], [12.8, 21.6, 1]]);
    b.put('s_lamp', -4.75, 7.8, { rot: 90 });
    b.put('s_lamp', 4.75, 19.4, { rot: -90 });
    candles(b, -1, [2.8, 10.4, 17.4, 21.6]);
    candles(b, 1, [6.6, 9.2, 14.4, 16.8]);
  },
  // 14 電球をまいた もみの木の並木
  (b) => {
    base(b);
    for (const p of [3.6, 11.4, 19.2, 27]) b.put('s_xmas', -6.9, p, { rot: p * 40 });
    for (const p of [7.4, 15.2, 23]) b.put('s_xmas', 6.9, p, { rot: p * 40, scale: 1.08 });
    b.put('s_house1', -14.6, 7.4, { rot: 90 });
    b.put('s_house2', -13.4, 22.8, { rot: 90 });
    b.put('s_house1', 15.0, 18.6, { rot: -90 });
    b.put('s_barn', 12.4, 6, { rot: -90 });
    b.put('s_hotel', -33, 14, { rot: 80, y: 1.4, shadow: false });
    for (const [x, p] of [[-5.7, 7.4], [-5.7, 15.2], [5.7, 11.4], [5.7, 19.2]]) b.put('s_toro', x, p);
    b.put('s_sign', 5.3, 3.4, { rot: -14 });
    b.put('s_wood', 7.0, 27.2, { rot: -90, scale: 0.9 });
    b.put('s_man', -6.2, 23.2, { rot: 64 });
    firs(b, [[-10.4, 14.4, 2], [11.4, 12.2, 1], [11, 27, 2]]);
    b.put('s_lamp', 4.75, 1.4, { rot: -90 });
    b.put('s_lamp', -4.75, 25, { rot: 90 });
    candles(b, -1, [9.4, 13.4, 21.4]);
    candles(b, 1, [5.4, 13.4, 21.2, 25]);
  },
  // 15 雪灯ろうの参道。両わきに石灯ろうと もみの木
  (b) => {
    base(b);
    for (const p of [2.6, 7.2, 11.8, 16.4, 21, 25.6]) for (const s of [-1, 1]) b.put('s_toro', s * 5.5, p + (s > 0 ? 1.4 : 0), { scale: 1.15 });
    candles(b, -1, [4.9, 9.5, 14.1, 18.7, 23.3]);
    candles(b, 1, [6.3, 10.9, 15.5, 20.1, 24.7]);
    b.put('s_jizo', -7.2, 9.2, { rot: 90, scale: 1.2 });
    b.put('s_jizo', 7.2, 19.4, { rot: -90, scale: 1.2 });
    b.put('s_bunny', 8.2, 8.4, { rot: -80, scale: 1.2 });
    b.put('s_house1', -13.4, 19.6, { rot: 90 });
    b.put('s_house2', 14, 13.4, { rot: -90 });
    b.put('s_yagura', -22, 7, { rot: 20, shadow: false });
    b.put('s_crag', 36, 22, { rot: -86, y: 1.5, scale: 0.8, shadow: false });
    firs(b, [[-8.4, 4, 1], [-9.6, 13.6, 2], [-7.6, 26, 1], [8.4, 3.4, 2], [8.8, 14.6, 1, 0.9], [8.4, 24.6, 2], [-10.6, 28, 2]]);
    b.put('s_lamp', 4.75, 1.4, { rot: -90 });
    b.put('s_lamp', -4.75, 28.4, { rot: 90 });
  },
  // 16 宿場。大きな宿と家が、道ぎわに ならぶ
  (b) => {
    base(b, { clear: (x) => Math.abs(x) < 26 });
    b.put('s_hotel', -13.6, 11, { rot: 84, y: 0.2, shadow: false });
    b.put('s_house1', -10.6, 24.4, { rot: 90 });
    b.put('s_house2', 10.4, 6.4, { rot: -90 });
    b.put('s_house1', 10.4, 16.8, { rot: -90 });
    b.put('s_stall2', 7.4, 25.2, { rot: -90, y: 0.2 });
    b.put('s_xmas', -6.7, 3.4);
    b.put('s_xmas', 6.8, 11.4, { scale: 0.9 });
    b.put('s_car', -6.4, 18.0, { rot: 174 });
    b.put('s_man', -6.0, 6.2, { rot: 60 });
    b.put('s_man', 6.0, 21.4, { rot: -60, scale: 1.15 });
    b.put('s_wood', 7.0, 1.6, { rot: -90 });
    b.put('s_skis', -6.0, 14.8, { rot: 90 });
    b.put('s_nobori', 5.2, 22.8, { rot: 6 });
    firs(b, [[-18, 21, 2], [-19, 3, 1], [17, 12, 2], [18, 23, 1], [13, 28.6, 2]]);
    b.put('s_lamp', -4.75, 4.8, { rot: 90 });
    b.put('s_lamp', 4.75, 13.6, { rot: -90 });
    b.put('s_lamp', -4.75, 21, { rot: 90 });
    candles(b, -1, [8.2, 11.6, 26.4]);
    candles(b, 1, [3.6, 17, 28]);
  },
];
/**
 * 並ぶ順。1〜26 番 (30〜780m) がステージで、名所は 2 チャンクおきに 1 回だけ。雪まつりは 終わりの山場。
 * 47・48・50・51・53・54 番は、お話とオープニングが使うので変えない。残りは 終わりなしの面で見える。
 */
const ORDER = [
  12, 1, 2, 9, 12, 13, 7, 15, 0, 10, 14, 16, 4, 12, 1, 5, 13, 3, 6, 14, 2, 11, 15, 12, 8, 16, 0,
  13, 3, 14, 12, 1, 9, 15, 16, 7, 12, 13, 10, 14, 0, 4, 1, 15, 5, 16, 12, 3, 0, 6, 2, 3, 11, 1, 2, 14,
];
/** 動く物。ゴンドラは 20 m おきの列で、1 台ぶん (20 m) 進むと はじめに もどる */
const RAILS = {
  4: [{ train: 's_gondola1', p: 17.6, y: 13.2, dir: 1, speed: 3.2, every: 6.25, at: 0 }, { train: 's_gondola2', p: 22.4, y: 13.2, dir: -1, speed: 3.2, every: 6.25, at: 2 }],
  5: [{ train: 's_train', p: 19.5, y: 7.05, dir: 1, speed: 9, every: 25.5, at: 6, wait: 1.5 }],
};

/** まわりを照らす光は 1 つの景色に 14 個まで。弱い物から へらす (光って見える玉は残る) */
function dim(b, most = 14) {
  if (b.lights.length <= most) return;
  const order = b.lights.map((l, i) => [l.reach + ((i * 7) % 11) * 0.01, i]).sort((x, y) => y[0] - x[0]).slice(0, most);
  const keep = new Set(order.map(([, i]) => i));
  b.lights = b.lights.filter((_, i) => keep.has(i));
}

export const snow = {
  variants: VARIANTS.length,
  order: ORDER,
  rails: RAILS,
  build(b, i, gate) {
    if (!gate) { VARIANTS[i](b); dim(b); return; }
    base(b);
    b.put('gate_snow', 0, 3, { y: 0, shadow: false });
    b.put('snow_sill', 0, 0.1, { y: 0, shadow: false });
    b.put('s_house1', -11, 16, { rot: 90 });
    b.put('s_house2', 11, 21, { rot: -90 });
    firs(b, [[-7.4, 5.6, 1], [7.2, 6.4, 1], [9.8, 11, 2], [-6.8, 25.6, 3], [-10.4, 27.6, 2], [6.8, 13.2, 3]]);
    fence(b, 1, 6, 3);
    fence(b, -1, 6, 2);
    b.put('s_lamp', -4.75, 13, { rot: 90 });
    b.put('s_toro', 5.7, 16.4);
    b.put('s_man', -6.2, 22.6, { rot: 50 });
    b.put('s_xmas', 6.8, 25.8);
    b.put('s_jizo', 6.0, 10.2, { rot: -90 });
    b.put('s_yagura', -23, 26, { rot: 20, shadow: false });
    candles(b, -1, [15.6, 18.6]);
    candles(b, 1, [18.8, 22.6]);
    dim(b);
  },
};
