// なみうちビーチ: 左は砂丘とヤシ、右は海。
import { wave, smooth, spread } from './common.js';

const XS = spread(-95, 14);

const shore = (p) => 7.4 + 0.9 * wave(p, 1) + 0.5 * wave(p, 2, 1.7);

function base(b) {
  b.xs = XS;
  b.height = (x, p) => {
    if (x > 4.4) return -0.07 * (x - 4.4);
    const l = -x;
    const dune = smooth(6.5, 19, l) * (1.9 + 0.75 * wave(p, 1, x * 0.12) + 0.45 * wave(p, 2, 1 + x * 0.2));
    const back = smooth(18, 60, l) * (4.2 + 1.4 * wave(p, 1, 2.2 + x * 0.05));
    const hump = smooth(4.3, 5.4, l) * (0.10 + 0.07 * wave(p, 4, x) + 0.05 * wave(p, 7, x * 2));
    return dune + back + hump;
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

function dunes(b) {
  const { rng } = b;
  grass(b, Array.from({ length: 9 }, () => [rng.range(-24, -9), rng.range(1, 29), 4, 1.8]));
  for (let i = 0; i < 5; i++) b.put(rng.pick(['b_palm1', 'b_palm2', 'b_palm3']), rng.range(-46, -17), rng.range(1, 29), { rot: rng.range(0, 360), scale: rng.range(0.9, 1.35) });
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
    grass(b, [[-6.6, 13.5, 6, 1.4], [-8, 1.5, 5, 1.2], [-7, 21, 5, 1.2]]);
  },
  // 桟橋
  (b) => {
    for (let i = 0; i < 7; i++) b.put('b_pier', 9.2 + i * 6, 15, { rot: 90, y: -0.15 });
    b.put('b_nobori', 5.6, 13.2, { rot: 0, y: -0.05 });
    b.put('b_parasol3', -6.8, 7, { rot: 85 });
    b.put('b_fence', -6.2, 14, { rot: 88 });
    b.put('b_fence', -6.3, 18, { rot: 93 });
    b.put('b_fence', -6.2, 22, { rot: 88 });
    b.put('b_palm1', -8.6, 26.5, { rot: 130 });
    b.put('b_palm2', -10.5, 2, { rot: 260 });
    grass(b, [[-7.6, 18, 9, 2.2], [-8, 12, 4, 1.2]]);
  },
];

export const beach = {
  variants: VARIANTS.length,
  build(b, i, gate) {
    base(b);
    dunes(b);
    if (gate) {
      b.put('gate_beach', 0, 1.2, { y: 0 });
      b.put('beach_sill', 0, 0.1, { y: 0, shadow: false });
      b.put('b_palm2', -7.6, 3.5, { rot: 160 });
      b.put('b_parasol1', -7, 12, { rot: 85 });
      b.put('b_boat', -7.4, 20, { rot: 30 });
      b.put('b_palm1', -9, 26, { rot: 30 });
    } else VARIANTS[i](b);
    const { rng } = b;
    // 沖の景色
    if (i % 2 === 0) b.put('b_yacht', rng.range(42, 95), rng.range(3, 27), { y: -0.2, rot: rng.range(20, 160), scale: 1.25, shadow: false });
    for (let k = 0; k < 4; k++) b.put('b_buoy', 21, 3.75 + k * 7.5, { y: -0.2, shadow: false, detail: true });
  },
};
