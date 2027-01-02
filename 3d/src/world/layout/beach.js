// なみうちビーチ: 左は砂丘とヤシ、右は海。
// 灯台の岬・岩のトンネル・漁港・砂の城・観覧車・桟橋は、1 つのステージ (14 チャンク) の中で 1 回まで (ORDER)。
import { wave, smooth, spread } from './common.js';

const XS = spread(-95, 14);

const shore = (p) => 7.4 + 0.9 * wave(p, 1) + 0.5 * wave(p, 2, 1.7);

/** flat: 建物を置く所だけ、砂丘をならす。[道側の x, 奥の x, 高さ, 手前の道のり, 奥の道のり] (x は左向きの距離) */
function base(b, { flat = null } = {}) {
  b.xs = XS;
  b.height = (x, p) => {
    if (x > 4.4) return -0.07 * (x - 4.4);
    const l = -x;
    const dune = smooth(6.5, 19, l) * (1.9 + 0.75 * wave(p, 1, x * 0.12) + 0.45 * wave(p, 2, 1 + x * 0.2));
    const back = smooth(18, 60, l) * (4.2 + 1.4 * wave(p, 1, 2.2 + x * 0.05));
    const hump = smooth(4.3, 5.4, l) * (0.10 + 0.07 * wave(p, 4, x) + 0.05 * wave(p, 7, x * 2));
    const h = dune + back + hump;
    if (!flat) return h;
    const [near, far, level, p0, p1] = flat;
    const k = smooth(near - 1.5, near, l) * (1 - smooth(far, far + 5, l)) * smooth(Math.max(0, p0 - 3), p0, p) * (1 - smooth(p1, Math.min(30, p1 + 3), p));
    return h + (level - h) * k;
  };
  b.mix = (x, p, y) => {
    const l = -x;
    const inland = shore(p) - x;
    const shells = Math.exp(-(((inland - 3.05) / 0.38) ** 2)) * 0.85;
    const ripple = smooth(5.5, 10, l) * 0.9;
    return [ripple, shells, 0, x < -30 ? 0.86 : 1];
  };
  const { rng } = b;
  // 足あと。道の真ん中は踏みならされている
  for (let i = 0; i < 13; i++) {
    const x = rng.range(-3.9, 3.9);
    b.decal(rng.chance(0.6) ? 'foot' : 'sandal', x, rng.range(0.8, 29.2), 0.62, 1.25, { rot: rng.range(-22, 22) + (rng.chance(0.5) ? 180 : 0), alpha: 0.85 });
  }
  for (let i = 0; i < 3; i++) b.decal('foot', rng.range(4.6, 5.2), 4 + i * 1.25 + rng.range(0, 14), 0.62, 1.25, { rot: 4, alpha: 0.7 });
  // 波が残した貝がらと海藻
  for (let p = 1; p < 30; p += 1.7) b.decal('shellbits', shore(p) - 3.05 + rng.range(-0.25, 0.25), p + rng.range(-0.5, 0.5), 1.5, 1.7, { rot: rng.range(0, 360) });
  for (let i = 0; i < 4; i++) b.decal('shellbits', rng.range(-4.6, 4), rng.range(1, 29), 1.6, 1.6, { rot: rng.range(0, 360), alpha: 0.9 });
  // 道の両わきのロープ
  for (let p = 1.5; p < 30; p += 3) b.put('b_ropes', -4.35, p, { y: 0, detail: true });
  for (const p of [rng.range(3, 8), rng.range(13, 17), rng.range(22, 27)]) b.put('b_shells', shore(p) - rng.range(2.4, 3.4), p, { rot: rng.range(0, 360), scale: 1.25, detail: true, shadow: false });
}

function grass(b, list) {
  const { rng } = b;
  for (const [x, p, n, r] of list) {
    for (let i = 0; i < n; i++) {
      const gx = x + rng.range(-r, r), gp = Math.min(29.5, Math.max(0.5, p + rng.range(-r, r)));
      b.put('b_grass', gx, gp, { rot: rng.range(0, 360), scale: rng.range(0.75, 1.45), detail: r < 1.2, shadow: false });
    }
  }
}

/** clear: 建物のうしろに木が重ならないように、ヤシを奥へ下げる */
function dunes(b, clear = 17) {
  const { rng } = b;
  grass(b, Array.from({ length: 9 }, () => [rng.range(-24, 8 - clear), rng.range(1, 29), 4, 1.8]));
  for (let i = 0; i < 5; i++) b.put(rng.pick(['b_palm1', 'b_palm2', 'b_palm3']), rng.range(-46, -clear), rng.range(1, 29), { rot: rng.range(0, 360), scale: rng.range(0.9, 1.35) });
}

const VARIANTS = [
  // 海の家
  (b) => {
    b.put('b_hut', -9.6, 12, { rot: 90, y: 0.12 });
    b.put('b_palm1', -7.2, 21.5, { rot: 200 });
    b.put('b_palm2', -13, 5, { rot: 40 });
    b.put('b_nobori', -5.6, 7.2, { rot: 12 });
    b.put('b_nobori', -5.6, 16.8, { rot: 8 });
    b.put('b_parasol2', -7.0, 25.6, { rot: 70 });
    grass(b, [[-7.5, 1.5, 4, 1], [-12.5, 21, 5, 2]]);
    b.put('b_rock2', 5.6, 24, { rot: 40, y: -0.1 });
    b.put('b_icestand', -6.4, 2.6, { rot: 80 });
    b.put('b_boards', -7.0, 19.2, { rot: 78 });
    b.put('b_villa', -20, 23, { rot: 76, y: 2.3 });
    b.put('b_lookout', -27, 8, { rot: 80, y: 3.2 });
    b.put('b_raft', 19, 17, { y: -0.3, rot: 24 });
    b.put('b_dinghy', 13.4, 7, { y: -0.12, rot: 60 });
    b.put('b_hotel', -74, 12, { y: 4, rot: 62, shadow: false });
  },
  // パラソルの並ぶ浜
  (b) => {
    b.put('b_parasol1', -6.7, 4.5, { rot: 80 });
    b.put('b_parasol3', -7.2, 11.2, { rot: 100 });
    b.put('b_parasol2', -6.8, 18, { rot: 75 });
    b.put('b_parasol1', -10.6, 8, { rot: 60 });
    b.put('b_parasol3', -10.8, 15, { rot: 110 });
    b.put('b_palm3', -8.2, 25.5, { rot: 150 });
    b.put('b_palm1', -13.5, 21, { rot: 300 });
    b.put('b_drift', 5.4, 9, { rot: 100, y: -0.06 });
    b.put('b_kiosk', -10.4, 22.4, { rot: 82 });
    b.put('b_parasol2', -11.4, 28, { rot: 95 });
    b.put('b_pails', -5.6, 7.8, { rot: 60 });
    b.put('b_villa', -23, 9, { rot: 96, y: 2.7, tint: [1, 0.84, 0.72] });
    b.put('b_floats', 11.2, 16, { y: -0.1, rot: -30 });
    b.put('b_dinghy', 24, 6, { y: -0.12, rot: 130, scale: 1.15 });
    grass(b, [[-8.5, 28, 5, 1.2], [-13, 2, 6, 2]]);
  },
  // 小舟と網、監視台
  (b) => {
    b.put('b_boat', -7.0, 6.5, { rot: 28 });
    b.put('b_tower', -8.0, 18.5, { rot: 90 });
    b.put('b_palm2', -10.2, 26, { rot: 210 });
    b.put('b_palm3', -11.6, 11, { rot: 20 });
    b.put('b_fence', -6.4, 25, { rot: 86 });
    b.put('b_fence', -6.3, 29, { rot: 92 });
    b.put('b_drift', -5.6, 12.2, { rot: 60 });
    grass(b, [[-7.6, 27, 6, 1.4], [-10, 3, 4, 1.4]]);
    b.put('b_rock1', 13, 8, { y: -0.35, rot: 80, scale: 1.3 });
    b.put('b_boat', -10.4, 3.4, { rot: 60, tint: [1, 0.86, 0.6] });
    b.put('b_nets', -6.8, 14.6, { rot: 84 });
    b.put('b_dinghy', 12, 24, { y: -0.12, rot: 40 });
    b.put('b_dinghy', 20, 18, { y: -0.12, rot: 75, scale: 1.15, tint: [1, 0.9, 0.86] });
    b.put('b_lookout', -21, 17, { rot: 84, y: 2.6 });
  },
  // ヤシの木かげと、岩の磯
  (b) => {
    b.put('b_palm1', -5.9, 4, { rot: 170 });
    b.put('b_palm3', -7.4, 10.5, { rot: 250 });
    b.put('b_palm2', -6.6, 17.2, { rot: 90 });
    b.put('b_palm1', -9.5, 23, { rot: 10 });
    b.put('b_rock1', -6.3, 27, { rot: 30 });
    b.put('b_rock2', -5.4, 25.4, { rot: 70 });
    b.put('b_rock3', 14.5, 20, { y: -0.7, rot: 10 });
    b.put('b_rock1', 11.2, 24.5, { y: -0.35, rot: 140 });
    b.put('b_rock2', 9.8, 21.6, { y: -0.3, rot: 0 });
    b.put('b_pool', 7.6, 6.6, { y: -0.2, rot: 20, shadow: false });
    b.put('b_pool', -9.4, 28, { rot: 100, scale: 0.8 });
    b.put('b_hammock', -8.2, 14, { rot: 76 });
    b.put('b_seastack', 26, 10, { y: -0.4, rot: 10, scale: 1.3 });
    b.put('b_rock3', 40, 25, { y: -0.6, rot: 70, scale: 1.8 });
    b.put('b_villa', -24, 6, { rot: 84, y: 3.0 });
    b.put('b_flowers', -7.4, 6.6, { rot: 40 });
    b.put('b_flowers', -10.6, 19, { rot: 120, scale: 1.2 });
    grass(b, [[-6.6, 13.5, 6, 1.4], [-8, 1.5, 5, 1.2], [-7, 21, 5, 1.2]]);
  },
  // 桟橋
  (b) => {
    for (let i = 0; i < 7; i++) b.put('b_pier', 9.2 + i * 6, 15, { rot: 90, y: -0.15 });
    b.put('b_nobori', 5.6, 13.2, { rot: 0, y: -0.05 });
    b.put('b_ship1', 27, 10.9, { rot: 90, y: -0.2, shadow: false });
    b.put('b_dinghy', 16, 12.2, { rot: 100, y: -0.12 });
    b.put('b_dinghy', 17, 19, { rot: 78, y: -0.12, tint: [1, 0.86, 0.72] });
    b.put('b_kiosk', -10.8, 11.6, { rot: 86 });
    b.put('b_boards', -7.4, 3.0, { rot: 74 });
    b.put('b_villa', -21, 25, { rot: 78, y: 2.6, tint: [1, 0.84, 0.72] });
    b.put('b_parasol3', -6.8, 7, { rot: 85 });
    b.put('b_fence', -6.2, 14, { rot: 88 });
    b.put('b_fence', -6.3, 18, { rot: 93 });
    b.put('b_fence', -6.2, 22, { rot: 88 });
    b.put('b_palm1', -8.6, 26.5, { rot: 130 });
    b.put('b_palm2', -10.5, 2, { rot: 260 });
    grass(b, [[-7.6, 18, 9, 2.2], [-8, 12, 4, 1.2]]);
  },
  // 5 灯台の岬
  (b) => {
    b.put('b_cape', 22, 15, { y: -0.3, shadow: false });
    b.put('b_lighthouse', 21, 15, { y: 3.0, rot: -14, shadow: false });
    b.put('b_steps', 10.2, 13.4, { y: -0.6, rot: -90, shadow: false });
    b.put('b_seastack', 42, 24, { y: -0.4, rot: -20, scale: 1.4 });
    b.put('b_gazebo', -10.6, 14, { rot: 90, y: 0.45 });
    b.put('b_villa', -23, 25, { rot: 80, y: 2.9 });
    b.put('b_palm1', -7.0, 5, { rot: 200 });
    b.put('b_palm2', -13.6, 6.4, { rot: 60 });
    b.put('b_palm3', -7.6, 24.4, { rot: 190 });
    for (const [x, p] of [[-6.9, 9.4], [-7.0, 19.2], [-12.6, 21.4]]) b.put('b_bush', x, p, { rot: p * 40 });
    for (const [x, p] of [[-6.4, 11.4], [-6.5, 17], [-9.8, 25.6], [-9.6, 2.6]]) b.put('b_flowers', x, p, { rot: p * 30 });
    grass(b, [[-11, 20, 5, 1.6], [-8.4, 28, 5, 1.2]]);
  },
  // 6 漁港。朝市の小屋と、岸壁につないだ船
  (b) => {
    b.put('b_market', -11.2, 14.6, { rot: 90, y: 0.1 });
    b.put('b_nets', -6.4, 24.6, { rot: 80 });
    b.put('b_dryrack', -6.3, 5.6, { rot: 84 });
    b.put('b_dryrack', -8.0, 2.8, { rot: 84 });
    b.put('b_boat', -9.6, 26.4, { rot: 60 });
    b.put('b_quay', 21.8, 20, { y: -0.1, shadow: false });
    b.put('b_ship1', 16.6, 15.4, { rot: 90, y: -0.2, shadow: false });
    b.put('b_ship1', 27.6, 15.3, { rot: -90, y: -0.2, tint: [1, 0.86, 0.6], shadow: false });
    b.put('b_ship1', 38, 6, { rot: 70, y: -0.2, shadow: false });
    b.put('b_crane', 10.4, 19.6, { rot: -14, y: 0.9, shadow: false });
    b.put('b_nets', 22.6, 19.6, { y: 0.9, rot: 10, shadow: false });
    b.put('b_villa', -26, 26, { rot: 82, y: 3.2 });
    b.put('b_lookout', -24, 4, { rot: 84, y: 2.8 });
    b.put('b_palm2', -7.4, 28.6, { rot: 200 });
  },
  // 7 色とりどりの小屋の並びと、サーフ店
  (b) => {
    b.put('b_cabins', -9.7, 11.2, { rot: 90, y: 0.1 });
    b.put('b_surfshop', -10.8, 23.6, { rot: 90, y: 0.1 });
    for (const p of [3, 9, 15, 21, 27]) b.put('b_walk', -5.75, p, { y: 0.1, shadow: false });
    b.put('b_icestand', -7.8, 2.8, { rot: 90 });
    b.put('b_boards', 5.7, 21, { rot: -82, scale: 0.9 });
    b.put('b_banana', 12.6, 9, { y: -0.12, rot: 40 });
    b.put('b_raft', 20, 22, { y: -0.3, rot: -30 });
    b.put('b_villa', -24, 6, { rot: 84, y: 3.2, tint: [1, 0.84, 0.72] });
    b.put('b_hotel', -70, 24, { y: 4, rot: 66, shadow: false });
    b.put('b_palm1', -15.4, 17.8, { rot: 20 });
    b.put('b_palm3', -7.4, 18.2, { rot: 200 });
  },
  // 8 岩のトンネル
  (b) => {
    b.put('b_arch', 0, 15, { y: -0.2, shadow: false });
    b.put('b_seastack', 27, 20, { y: -0.4, rot: 30, scale: 1.5 });
    b.put('b_rock3', 21, 8, { y: -0.6, rot: 40, scale: 1.4 });
    b.put('b_pool', 7.4, 2.4, { y: -0.2, rot: 120, scale: 0.85, shadow: false });
    b.put('b_rock1', -6.6, 2.6, { rot: 60 });
    b.put('b_palm2', -9.6, 2.8, { rot: 80 });
    b.put('b_palm1', -8.4, 27.4, { rot: 170 });
    b.put('b_rock3', -17, 20, { rot: 100, y: 1.6, scale: 1.7 });
    b.put('b_rock3', -18, 10, { rot: 10, y: 1.2, scale: 1.9 });
    grass(b, [[-7.0, 27, 5, 1.2], [-12.4, 4, 6, 1.6], [-13, 25, 6, 1.6]]);
  },
  // 9 ビーチバレーと、水の遊び
  (b) => {
    b.put('b_court', -11.4, 13.4, { y: 0.08, shadow: false });
    b.put('b_van', -7.0, 26.0, { rot: 28 });
    b.put('b_boards', -9.8, 28.0, { rot: 60 });
    b.put('b_parasol1', -7.0, 2.6, { rot: 84 });
    b.put('b_parasol2', -11.2, 2.8, { rot: 70 });
    b.put('b_floats', 11.8, 9, { y: -0.1, rot: 20 });
    b.put('b_banana', 13.4, 20, { y: -0.12, rot: -30 });
    b.put('b_raft', 23, 14, { y: -0.3, rot: 10 });
    b.put('b_lookout', -26, 22, { rot: 84, y: 3.0 });
    b.put('b_palm3', -19, 5, { rot: 20 });
    b.put('b_palm1', -19.4, 19.4, { rot: 100 });
    grass(b, [[-19, 12, 5, 1.6], [-13, 27, 4, 1.4]]);
  },
  // 10 砂の城コンテスト
  (b) => {
    b.put('b_castle', -11.2, 10, { rot: 90, y: 0.1, shadow: false });
    b.put('b_turtle', -8.0, 19, { rot: 78, y: 0.1, shadow: false });
    b.put('b_contest', -9.6, 25.6, { rot: 90, y: 0.12 });
    for (const p of [9, 21]) b.put('b_flagline', -5.0, p, { shadow: false });
    b.put('b_pails', -6.4, 14.8, { rot: 40 });
    b.put('b_pails', 5.9, 12, { rot: -60 });
    b.put('b_pails', -7.6, 2.8, { rot: 100 });
    b.put('b_parasol3', -11.4, 2.4, { rot: 80 });
    b.put('b_floats', 12.4, 22, { y: -0.1, rot: 0 });
    b.put('b_dinghy', 19, 9, { y: -0.12, rot: 60 });
    b.put('b_villa', -26, 20, { rot: 80, y: 3.2 });
    b.put('b_palm2', -18, 16, { rot: 50 });
    b.put('b_palm1', -17.4, 4, { rot: 330 });
  },
  // 11 観覧車のある浜と、島へ行くロープウェー
  (b) => {
    b.put('b_ferris', -24, 11, { y: 0.7, rot: 12, shadow: false });
    b.put('b_carousel', -11.4, 9.6, { rot: 90, y: 0.1, shadow: false });
    b.put('b_ticket', -7.4, 17.2, { rot: 90 });
    b.put('b_ropes2', 0, 24, { y: 0, shadow: false });
    for (const [x, y] of [[-27, 1.4], [27, 0], [60, 0]]) b.put('b_pylon', x, 24, { y, sy: y ? 0.905 : 1, shadow: false });
    b.put('b_ropeway', -62, 24, { y: 4.8, shadow: false });
    b.put('b_island', 97, 24, { y: -0.3, shadow: false });
    b.put('b_flagline', -5.0, 9, { shadow: false });
    b.put('b_kiosk', -9.6, 25.4, { rot: 80 });
    b.put('b_bush', -6.6, 21.4, { rot: 20 });
    b.put('b_bush', -7.0, 3.2, { rot: 80 });
    b.put('b_flowers', -6.4, 14.6, { rot: 20 });
    b.put('b_banana', 12.4, 14, { y: -0.12, rot: 20 });
    b.put('b_dinghy', 17, 6, { y: -0.12, rot: 60 });
  },
  // 12 花の砂丘と、ハンモックの木かげ
  (b) => {
    const { rng } = b;
    for (const p of [3, 9, 15, 21, 27]) b.put('b_walk', -5.75, p, { y: 0.1, shadow: false });
    b.put('b_gazebo', -11.4, 23, { rot: 90, y: 0.5 });
    b.put('b_hammock', -8.4, 11.6, { rot: 82 });
    b.put('b_palm1', -9.0, 8.4, { rot: 160 });
    b.put('b_palm2', -9.4, 15.2, { rot: 240 });
    b.put('b_palm3', -13.6, 5, { rot: 30 });
    b.put('b_villa', -23, 13, { rot: 88, y: 3.0 });
    for (let i = 0; i < 26; i++) b.put('b_flowers', rng.range(-19, -7.4), rng.range(1, 29), { rot: rng.range(0, 360), scale: rng.range(0.9, 1.5), shadow: false });
    for (const [x, p] of [[-7.6, 3.4], [-7.8, 18.6], [-14.4, 11], [-15, 27.6], [-7.6, 28]]) b.put('b_bush', x, p, { rot: p * 50, scale: 1.15 });
    b.put('b_seastack', 24, 23, { y: -0.4, rot: 60 });
    b.put('b_dinghy', 14, 12, { y: -0.12, rot: 50, tint: [1, 0.88, 0.8] });
    b.put('b_drift', 5.6, 17, { rot: 70, y: -0.08 });
  },
  // 13 潮だまりの岩場。道ぎわまで岩が出て、沖に岩の柱が立つ
  (b) => {
    b.put('b_seastack', 13.6, 19, { y: -0.4, rot: 40, scale: 0.9, shadow: false });
    b.put('b_seastack', 24, 7, { y: -0.4, rot: 150, scale: 1.25, shadow: false });
    b.put('b_seastack', 38, 26, { y: -0.4, rot: 250, scale: 1.7, shadow: false });
    b.put('b_pool', 7.8, 11, { y: -0.2, rot: 60, shadow: false });
    b.put('b_pool', -8.2, 6.4, { rot: 200, shadow: false });
    b.put('b_pool', -9.4, 19.6, { rot: 20, scale: 0.9, shadow: false });
    b.put('b_rock3', -10.6, 12.8, { rot: 80, scale: 1.1 });
    b.put('b_rock3', -13.6, 25, { rot: 200, scale: 1.7 });
    b.put('b_rock1', -7.0, 15.6, { rot: 20 });
    b.put('b_rock1', 9.6, 26, { y: -0.3, rot: 100 });
    b.put('b_rock2', 7.0, 5, { y: -0.2, rot: 200 });
    b.put('b_boat', -7.4, 25.2, { rot: 40, tint: [1, 0.86, 0.6] });
    b.put('b_pails', -6.2, 10.4, { rot: 60 });
    b.put('b_drift', -6.0, 21.4, { rot: 80 });
    b.put('b_palm1', -13, 3, { rot: 60 });
    grass(b, [[-7.4, 2, 5, 1.3], [-12, 18, 7, 2], [-7.2, 28.4, 4, 1]]);
  },
  // 14 道ぎわの貸し別荘と、見晴らし台
  (b) => {
    b.put('b_villa', -13.4, 8.6, { rot: 90, y: 0.3, tint: [0.8, 0.94, 1] });
    b.put('b_lookout', -10.4, 20.4, { rot: -90, y: 0.25 });
    b.put('b_van', -7.0, 26.6, { rot: 74 });
    b.put('b_boards', -7.2, 14.6, { rot: 80 });
    b.put('b_flagline', -5.0, 8, { shadow: false });
    b.put('b_hammock', -8.6, 1.8, { rot: 90 });
    b.put('b_bush', -6.8, 4.6, { rot: 20 });
    b.put('b_bush', -6.8, 12.4, { rot: 120 });
    b.put('b_flowers', -6.4, 17.4, { rot: 60 });
    b.put('b_flowers', -6.4, 22.8, { rot: 10 });
    b.put('b_palm3', -14.4, 15.4, { rot: 100 });
    b.put('b_dinghy', 11.6, 10, { y: -0.12, rot: 30, tint: [1, 0.88, 0.8] });
    b.put('b_dinghy', 15.4, 17, { y: -0.12, rot: 50 });
    b.put('b_raft', 21, 26, { y: -0.3, rot: 40 });
    b.put('b_drift', 5.6, 22, { rot: 60, y: -0.08 });
    grass(b, [[-8, 24, 4, 1.2], [-17, 24, 6, 2]]);
  },
];
/** 並ぶ順。はじめの海のステージは 1〜14 番目、旅の終わりの海は 1〜29 番目。
 *  名所は、灯台 4・砂の城 7・岩のトンネル 10・観覧車 13・漁港 16・桟橋 20 番目に 1 回ずつ。
 *  お話とオープニングが 61・62・65・66・67 番目を使っているので、60〜68 番目は、前からの景色のまま動かさない */
const ORDER = [14, 0, 1, 7, 5, 2, 9, 10, 12, 13, 8, 14, 1, 11, 7,
  3, 6, 2, 0, 9, 4, 12, 13, 3, 14, 1, 7, 2, 0, 9,
  5, 12, 3, 10, 14, 1, 8, 13, 0, 11, 7, 12, 2, 6, 3,
  9, 4, 14, 1, 5, 0, 12, 10, 13, 7, 8, 2, 3, 12, 9,
  0, 1, 2, 3, 4, 0, 1, 2, 3, 7];
/** 砂丘をならす所 */
const FLAT = {
  5: [7.4, 14, 0.4, 9, 19], 6: [6.4, 15.4, 0.1, 6, 25], 7: [5, 15, 0.1, 4, 27], 9: [5.5, 17.8, 0.06, 5, 26], 10: [5.6, 15.6, 0.1, 4, 27], 11: [6, 34, 0.35, 4, 21], 12: [8, 14.6, 0.5, 18, 27], 13: [5.6, 14, 0.1, 4, 27], 14: [5.6, 19, 0.25, 3, 26],
};
/** ヤシを奥へ下げる所 */
const CLEAR = { 5: 18, 6: 19, 7: 19, 8: 24, 9: 21, 10: 20, 11: 38, 12: 18, 13: 18, 14: 22 };
/** 島へ行くロープウェー。3 台が、行ったり来たりする */
const RAILS = {
  11: [{ train: 'b_gondola', p: 25.7, y: 12, dir: 1, speed: 7, every: 26.5, at: 0 }, { train: 'b_gondola', p: 22.3, y: 12, dir: -1, speed: 7, every: 26.5, at: 7 }, { train: 'b_gondola', p: 25.7, y: 12, dir: 1, speed: 7, every: 26.5, at: 14 }],
};

export const beach = {
  variants: VARIANTS.length,
  order: ORDER,
  rails: RAILS,
  build(b, i, gate) {
    base(b, { flat: gate ? null : FLAT[i] });
    dunes(b, gate ? 17 : CLEAR[i]);
    if (gate) {
      b.put('gate_beach', 0, 1.2, { y: 0 });
      b.put('beach_sill', 0, 0.1, { y: 0, shadow: false });
      b.put('b_palm2', -7.6, 3.5, { rot: 160 });
      b.put('b_parasol1', -7, 12, { rot: 85 });
      b.put('b_boat', -7.4, 20, { rot: 30 });
      b.put('b_palm1', -9, 26, { rot: 30 });
      b.put('b_icestand', -6.8, 16, { rot: 84 });
      b.put('b_kiosk', -11, 8, { rot: 80 });
      b.put('b_boards', -7.4, 24, { rot: 78 });
      b.put('b_villa', -22, 22, { rot: 80, y: 2.8 });
      b.put('b_raft', 18, 20, { y: -0.3, rot: 20 });
      b.put('b_dinghy', 13, 9, { y: -0.12, rot: 60 });
    } else VARIANTS[i](b);
    const { rng } = b;
    // 沖の景色
    if (i % 2 === 0) b.put('b_yacht', rng.range(42, 95), rng.range(3, 27), { y: -0.2, rot: rng.range(20, 160), scale: 1.25, shadow: false });
    for (let k = 0; k < 4; k++) b.put('b_buoy', 21, 3.75 + k * 7.5, { y: -0.2, shadow: false, detail: true });
  },
};
