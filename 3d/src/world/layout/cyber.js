// サイバー空間: サーバーの大通り、基板の町、データの川と光の橋、画面とまどの回廊。
import { facing, smooth } from './common.js';

const FRONT = 7.4; // 建物の正面の x
const KERB = 4.0;
const RIVER = { p: 15, half: 7.4, edge: 6.6 }; // 川の真ん中・幅の半分・橋のふちの x
const XS = [-60, -40, -28, -20, -13, -9, -7.4, -6.8, -6.4, -5.4, -4.14, -4.0, -3.98, -2.4, -1.2, 0, 1.2, 2.4, 3.98, 4.0, 4.14, 5.4, 6.4, 6.8, 7.4, 9, 13, 20, 28, 40, 60];

/** tone: 歩道の線の色 (0 水色 〜 1 桃色)。board: 基板の模様の床 */
function base(b, { river = false, board = false, tone = 0.3 } = {}) {
  const inRiver = (x, p) => river && Math.abs(x) > RIVER.edge && Math.abs(p - RIVER.p) < RIVER.half;
  b.xs = XS;
  b.height = (x, p) => (inRiver(x, p) ? -1.7 : 0.13 * smooth(KERB, KERB + 0.12, Math.abs(x)));
  // [床の明るさ, 線の色, 基板, 1 = ふつうの床 / 0 = 光の流れ]
  b.mix = (x, p) => (Math.abs(x) <= 3.99 ? [0.15, 0, 0, 1] : [0.8, tone, board ? 1 : 0, inRiver(x, p) ? 0 : 1]);
}

/** 建物を並べる。[名前, 側 (-1 左 / 1 右), 真ん中の道のり, 正面の x] */
function row(b, list) {
  for (const [n, side, p, x = FRONT] of list) b.put(`cy_${n}`, side * x, p, { rot: facing(side), y: 0.1, shadow: false });
}

/** どの景色でも同じ所に立つ、輪の街灯と、歩道を流れる光の線 */
function street(b, lamps = [7.5, 22.5]) {
  for (const p of lamps) for (const s of [-1, 1]) b.put('cy_lamp', s * 4.45, p, { rot: facing(s), shadow: false });
  for (const s of [-1, 1]) b.put('cy_trace', s * 5.55, 30, { y: 0.135, shadow: false });
}

const VARIANTS = [
  // サーバーの塔の大通り
  (b) => {
    base(b, { tone: 0.15 });
    row(b, [['server1', -1, 5], ['server2', -1, 15], ['server3', -1, 25], ['server2', 1, 5], ['server3', 1, 15], ['server1', 1, 25], ['tall1', -1, 20, 20], ['tall2', 1, 14, 20], ['tall3', 1, 28, 26]]);
    b.put('cy_cables', 0, 20, { y: 0, shadow: false });
    street(b, [8, 25]);
    b.put('cy_fan', -5.0, 13.4, { rot: 62 });
    b.put('cy_fan', 5.0, 3.6, { rot: -62 });
    b.put('cy_cubes', 5.1, 14.6, { rot: -60 });
    b.put('cy_cubes', -5.0, 3.2, { rot: 60 });
    b.put('cy_sign', -4.9, 18, { rot: 30 });
    b.put('cy_bush', 4.8, 10.6, { rot: 90 });
    b.put('cy_bush', -4.8, 28, { rot: 90 });
  },
  // 基板の町
  (b) => {
    base(b, { board: true, tone: 0.0 });
    row(b, [['chip1', -1, 5], ['caps', -1, 15], ['ram1', -1, 25], ['ram2', 1, 5], ['coil', 1, 15], ['chip2', 1, 25], ['tall3', -1, 12, 20], ['tall1', 1, 20, 20], ['tall2', 1, 2, 24]]);
    b.put('cy_resistor', 0, 20, { y: 0.1, shadow: false });
    street(b, [2, 26]);
    b.put('cy_leds', -5.0, 10.4, { rot: 50 });
    b.put('cy_leds', 5.0, 9.6, { rot: -50 });
    b.put('cy_leds', 5.0, 23.4, { rot: -40 });
    b.put('cy_parts', -4.9, 16.4, { rot: 90 });
    b.put('cy_parts', 4.9, 15.2, { rot: -90 });
    b.put('cy_cubes', -5.0, 23, { rot: 40 });
  },
  // データの川と光の橋
  (b) => {
    base(b, { river: true, tone: 0.5 });
    row(b, [['server3', -1, 2.4, 9], ['server1', 1, 2.4, 9], ['chip2', -1, 27.6, 9], ['server2', 1, 27.6, 9], ['tall2', -1, 3, 24], ['tall1', 1, 1, 24], ['tall1', -1, 28, 24], ['tall3', 1, 28, 24]]);
    b.put('cy_river', 0, RIVER.p, { y: 0, shadow: false });
    b.put('cy_bridge', 0, RIVER.p, { y: 0.13, shadow: false });
    b.put('cy_globe', 14.0, 17.5, { y: 5.4, rot: -30, shadow: false });
    b.put('cy_folders', -9.6, 13.0, { y: 1.6, rot: 38, shadow: false });
    b.put('cy_mails', -11.4, 18.6, { y: 3.6, rot: 42, shadow: false });
    b.put('cy_cloud1', -15.5, 20, { y: 7.8, rot: 34, shadow: false });
    b.put('cy_cloud2', 9.8, 21, { y: 8.6, rot: -30, shadow: false });
    b.put('cy_folder2', 9.4, 11.6, { y: 1.0, rot: -40, shadow: false });
    b.put('cy_mails', 18, 11, { y: 2.6, rot: -48, scale: 0.9, shadow: false });
    b.put('cy_folder2', -18, 11, { y: 3.4, rot: 48, scale: 1.2, shadow: false });
    street(b, [2.4, 27.6]);
  },
  // 画面とまどの回廊
  (b) => {
    base(b, { tone: 0.95 });
    row(b, [['screen1', -1, 5], ['screen3', -1, 15], ['screen2', -1, 25], ['screen2', 1, 5], ['screen4', 1, 15], ['screen1', 1, 25], ['tall3', -1, 6, 20], ['tall2', -1, 24, 20], ['tall1', 1, 10, 20], ['tall3', 1, 26, 22]]);
    b.put('cy_frame', 0, 16, { y: 0.1, shadow: false });
    b.put('cy_windows', -7.2, 21, { y: 8.6, rot: 40, shadow: false });
    b.put('cy_windows', 7.4, 11, { y: 8.6, rot: -40, shadow: false });
    street(b, [2, 28]);
    b.put('cy_stairs', -5.0, 11.4, { rot: 90, scale: 0.8 });
    b.put('cy_tree1', 5.4, 7.4, { scale: 0.85 });
    b.put('cy_tree2', -5.4, 20.6, { rot: 90, scale: 0.85 });
    b.put('cy_tree1', -5.4, 5.4, { rot: 180, scale: 0.75 });
    b.put('cy_tree2', 5.4, 24.6, { rot: 90, scale: 0.8 });
    b.put('cy_heart', 5.0, 12.6, { rot: -30 });
    b.put('cy_cursor', 5.0, 20, { rot: -25 });
    b.put('cy_heart', -5.0, 25, { rot: 30 });
  },
];

export const cyber = {
  variants: VARIANTS.length,
  build(b, i, gate) {
    if (!gate) { VARIANTS[i](b); return; }
    base(b, { tone: 0.5 });
    row(b, [['server2', -1, 5], ['screen3', -1, 15], ['chip1', -1, 25], ['server1', 1, 5], ['screen1', 1, 15], ['ram1', 1, 25], ['tall1', -1, 18, 20], ['tall2', 1, 20, 20]]);
    b.put('gate_cyber', 0, 4.2, { y: 0, shadow: false });
    b.put('cyber_sill', 0, 0.1, { y: 0, shadow: false });
    street(b, [12, 26]);
    b.put('cy_tree1', -5.4, 17, { scale: 0.85 });
    b.put('cy_tree2', 5.4, 20, { scale: 0.85 });
    b.put('cy_cubes', 5.0, 8.6, { rot: -40 });
    b.put('cy_sign', -5.0, 8.6, { rot: 30 });
    b.put('cy_leds', 5.0, 15.4, { rot: -50 });
  },
};
