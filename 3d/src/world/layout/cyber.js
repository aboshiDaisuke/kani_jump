// サイバー空間: サーバーの街、基板の町、ゲームの街、メモリの谷、光ファイバーの森、ドローンの港、エラー画面の一角。
// 0101 の門・大きな抵抗・光の橋・データの列車・データの滝・クジラの広場・HELLO のまど・仮想の月面は、28 チャンク (840 m) の中で 1 回ずつ (ORDER)。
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
    b.put('cy_fan', -5.36, 13.4, { rot: 62 });
    b.put('cy_fan', 5.36, 3.6, { rot: -62 });
    b.put('cy_cubes', 5.51, 14.6, { rot: -60 });
    b.put('cy_cubes', -5.41, 3.2, { rot: 60 });
    b.put('cy_sign', -5.27, 18, { rot: 30 });
    b.put('cy_bush', 4.84, 10.6, { rot: 90 });
    b.put('cy_bush', -4.84, 28, { rot: 90 });
  },
  // 基板の町
  (b) => {
    base(b, { board: true, tone: 0.0 });
    row(b, [['chip1', -1, 5], ['caps', -1, 15], ['ram1', -1, 25], ['ram2', 1, 5], ['coil', 1, 15], ['chip2', 1, 25], ['tall3', -1, 12, 20], ['tall1', 1, 20, 20], ['tall2', 1, 2, 24]]);
    b.put('cy_resistor', 0, 20, { y: 0.1, shadow: false });
    street(b, [2, 26]);
    b.put('cy_leds', -5.57, 10.4, { rot: 50 });
    b.put('cy_leds', 5.57, 9.6, { rot: -50 });
    b.put('cy_leds', 5.57, 23.4, { rot: -40 });
    b.put('cy_parts', -4.97, 16.4, { rot: 90 });
    b.put('cy_parts', 4.97, 15.2, { rot: -90 });
    b.put('cy_cubes', -5.56, 23, { rot: 40 });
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
    b.put('cy_tree1', 5.7, 7.4, { scale: 0.85 });
    b.put('cy_tree2', -5.72, 20.6, { rot: 90, scale: 0.85 });
    b.put('cy_tree1', -5.7, 5.4, { rot: 180, scale: 0.75 });
    b.put('cy_tree2', 5.72, 24.6, { rot: 90, scale: 0.8 });
    b.put('cy_heart', 5.3, 12.6, { rot: -30 });
    b.put('cy_cursor', 5.12, 20, { rot: -25 });
    b.put('cy_heart', -5.3, 25, { rot: 30 });
  },
  // 4 ホログラムのクジラが泳ぐ広場
  (b) => {
    base(b, { tone: 0.2 });
    row(b, [['screen4', -1, 3.6], ['stage', -1, 15.4, 7.0], ['core', -1, 26.8, 8.4], ['stack3', 1, 4.8], ['aqua', 1, 15], ['control', 1, 25.2], ['tall1', -1, 15, 30], ['tall3', 1, 9, 22], ['tall2', 1, 24, 24]]);
    street(b, [2, 28]);
    b.put('cy_pix2', 5.25, 9.6, { rot: -70 });
    b.put('cy_tree2', 5.62, 20.4, { rot: 90, scale: 0.8 });
    b.put('cy_bush', 4.9, 5.4, { rot: 90 });
    b.put('cy_shroom', -5.4, 22.4, { rot: 60 });
    b.put('cy_sign', -5.18, 7.4, { rot: 40 });
  },
  // 5 データの滝。光の弧が、道の上をこえる
  (b) => {
    base(b, { tone: 0.05 });
    row(b, [['fall', -1, 15, 8.4], ['fall', 1, 15, 8.4], ['tall1', -1, 8, 24], ['tall3', -1, 23, 26], ['tall2', 1, 12, 24], ['tall1', 1, 27, 26]]);
    b.put('cy_spout', 0, 15, { y: 0, shadow: false });
    street(b, [1.6, 28.4]);
    for (const [s, p] of [[-1, 6], [1, 9.6], [-1, 21], [1, 24]]) b.put('cy_bush', s * 5.2, p, { rot: 90 });
    b.put('cy_cubes', 5.49, 4.6, { rot: -50 });
    b.put('cy_coin', -5.4, 13.6, { rot: 50 });
    b.put('cy_shroom', 5.6, 17.4, { rot: -60 });
    b.decals.length = 0; // 暗い床では見えない影の絵を省いて、描画命令を減らす
  },
  // 6 仮想の月面。発射台のロケットと基地
  (b) => {
    base(b, { tone: 0.6 });
    for (const s of [-1, 1]) b.put('cy_moon', s * 6.2, 15, { rot: facing(s), y: 0.1, shadow: false });
    b.put('cy_rocket', -13.4, 17, { rot: 40, y: 0.7, shadow: false });
    b.put('cy_dome', 13.6, 13, { rot: -70, y: 0.5, shadow: false });
    b.put('cy_dome', -15.6, 5.4, { rot: 60, y: 0.4, scale: 0.7, shadow: false });
    b.put('cy_rover', 8.4, 22.6, { rot: -40, y: 0.75 });
    b.put('cy_flag', 7.6, 4.8, { rot: -30, y: 0.6 });
    b.put('cy_flag', -7.6, 26, { rot: 30, y: 0.6 });
    b.put('cy_globe', 21, 24, { y: 15, rot: -30, scale: 1.7, shadow: false });
    row(b, [['tall2', -1, 6, 34], ['tall1', -1, 26, 32], ['tall3', 1, 4, 34]]);
    street(b, [2, 28]);
    b.put('cy_charge', 5.4, 10.4, { rot: -80 });
    b.put('cy_leds', -5.45, 9.4, { rot: 50 });
    b.decals.length = 0; // 暗い床では見えない影の絵を省いて、描画命令を減らす
  },
  // 7 サーバー街。丸い炉と、大きなテープの機械
  (b) => {
    base(b, { tone: 0.4 });
    row(b, [['tape', -1, 5], ['server3', -1, 15], ['core', -1, 25], ['core', 1, 5.4], ['server2', 1, 15.4], ['tape', 1, 25.4], ['tall2', -1, 9, 22], ['tall1', 1, 20, 22], ['tall3', -1, 26, 26]]);
    street(b, [9.8, 26]);
    b.put('cy_fan', 5.36, 12.6, { rot: -62 });
    b.put('cy_bush', -4.9, 14.6, { rot: 90 });
    b.put('cy_cubes', -5.5, 19.8, { rot: 50 });
    b.put('cy_charge', 5.3, 20.4, { rot: -80 });
    b.put('cy_sign', -5.18, 2.8, { rot: 40 });
    b.put('cy_cubes', 5.6, 1.6, { rot: -40 });
  },
  // 8 レトロゲームの街
  (b) => {
    base(b, { tone: 0.95 });
    row(b, [['arcade', -1, 5], ['claw', -1, 15], ['handheld', -1, 25], ['handheld', 1, 4.6, 8.2], ['arcade', 1, 14.4], ['claw', 1, 24.6, 7.8], ['tall3', -1, 18, 22], ['tall2', 1, 8, 22], ['tall1', 1, 27, 24]]);
    street(b, [9.8, 28.4]);
    b.put('cy_coin', -5.3, 1.8, { rot: 50 });
    b.put('cy_pix1', 5.31, 9.6, { rot: -66 });
    b.put('cy_pix2', -5.31, 20, { rot: 66 });
    b.put('cy_coin', 5.3, 19.6, { rot: -50 });
    b.put('cy_heart', 5.27, 1.4, { rot: -36 });
    b.put('cy_tree2', -5.55, 12.4, { scale: 0.75 });
    b.put('cy_coin', -5.3, 26.4, { rot: 50, scale: 0.8 });
  },
  // 9 メモリの谷。うすい板を重ねた高い塔のあいだを、光の流れがわたる
  (b) => {
    base(b, { board: true, tone: 0.1 });
    row(b, [['stack1', -1, 5], ['stack3', -1, 15.2, 8.4], ['stack2', -1, 25.2], ['stack2', 1, 5], ['stack1', 1, 15], ['stack3', 1, 25, 8.2], ['tall1', -1, 14, 24], ['tall3', 1, 22, 24], ['tall2', 1, 4, 26]]);
    b.put('cy_flow', 0, 21, { y: 0, shadow: false });
    street(b, [1.6, 20]);
    b.put('cy_tree1', -5.7, 10.6, { scale: 0.8 });
    b.put('cy_parts', 5.0, 9.8, { rot: -90 });
    b.put('cy_leds', -5.45, 16.6, { rot: 50 });
    b.put('cy_tree1', 5.7, 25.6, { scale: 0.85, rot: 90 });
    b.put('cy_parts', -5.0, 25.8, { rot: 90 });
    b.put('cy_cubes', 5.59, 15, { rot: -40 });
    b.decals.length = 0; // 暗い床では見えない影の絵を省いて、描画命令を減らす
  },
  // 10 ドローンの港と、充電スタンド
  (b) => {
    base(b, { tone: 0.25 });
    row(b, [['port', -1, 6], ['control', -1, 16.4, 8.0], ['server1', -1, 26], ['control', 1, 4.8, 8.4], ['server3', 1, 14.8], ['port', 1, 25], ['tall3', -1, 10, 24], ['tall1', 1, 18, 22], ['tall2', -1, 28, 24]]);
    street(b, [11.6, 28.6]);
    for (const [s, p] of [[-1, 1.8], [-1, 10.4], [1, 20.4], [1, 29]]) b.put('cy_charge', s * 5.4, p, { rot: facing(s) });
    b.put('cy_drone', 6.8, 9.6, { rot: -30, y: 2.4, shadow: false });
    b.put('cy_drone', -6.2, 13.2, { rot: 40, y: 5.6, shadow: false });
    b.put('cy_drone', 9.0, 15, { rot: -120, y: 13.2, scale: 1.3, shadow: false });
    b.put('cy_cone', -5.1, 20.8, { rot: 80 });
    b.put('cy_bush', 4.9, 15.4, { rot: 90 });
    b.put('cy_fan', -5.36, 24.8, { rot: 62 });
  },
  // 11 光ファイバーの森
  (b) => {
    base(b, { board: true, tone: 0.5 });
    for (const s of [-1, 1]) for (const p of [5, 15, 25]) b.put('cy_bank', s * 7.2, p, { rot: facing(s), y: 0.1, shadow: false });
    [[-9.6, 3.6, 2], [-8.2, 10, 1], [-12.4, 14.4, 3], [-7.8, 20.4, 2], [-10.6, 26.4, 1], [8.2, 4.8, 1], [12.2, 9.6, 3], [7.9, 14.4, 2], [10.4, 20.2, 1], [8.4, 26.4, 2]].forEach(([x, p, k]) => b.put(`cy_fiber${k}`, x, p, { rot: p * 47, y: Math.abs(x) > 12 ? 0.9 : 0.4, shadow: false }));
    row(b, [['tall2', -1, 4, 30], ['tall3', -1, 21, 32], ['tall1', 1, 12, 30], ['tall2', 1, 28, 32]]);
    for (const [x, p] of [[-5.5, 6.6], [5.6, 10], [-5.6, 16.4], [5.7, 21.6], [-5.9, 27.6]]) b.put('cy_shroom', x, p, { rot: p * 60 });
    b.put('cy_sign', 5.18, 1.8, { rot: -40 });
    street(b, [13, 28.6]);
    b.decals.length = 0; // 暗い床では見えない影の絵を省いて、描画命令を減らす
  },
  // 12 エラー画面の一角。直している所
  (b) => {
    base(b, { tone: 0.9 });
    row(b, [['error', -1, 5.4], ['bin', -1, 15.4, 8.0], ['popups', -1, 25], ['popups', 1, 5], ['server2', 1, 15], ['error', 1, 25.2], ['tall2', -1, 14, 22], ['tall3', 1, 9, 22], ['tall1', 1, 28, 24]]);
    street(b, [1.4, 20.4]);
    for (const [s, p] of [[-1, 9.4], [-1, 12], [1, 21.2], [1, 28.4]]) b.put('cy_cone', s * 5.0, p, { rot: facing(s) * 0.8 });
    for (const [x, p] of [[5.75, 10.4], [-5.8, 22.6], [5.9, 17.6]]) b.put('cy_glitch', x, p, { rot: p * 30 });
    b.put('cy_fan', 5.36, 14, { rot: -62 });
    b.put('cy_cursor', -5.41, 17.6, { rot: 25 });
  },
  // 13 データの列車の駅
  (b) => {
    base(b, { tone: 0.35 });
    b.put('cy_track', 0, 15, { y: 0, shadow: false });
    b.put('cy_station', -15.2, 20.2, { y: 0, shadow: false });
    row(b, [['screen2', -1, 4.6], ['chip2', -1, 28.4, 8.6], ['server1', 1, 4.6], ['core', 1, 26], ['tall2', -1, 3, 24], ['tall3', 1, 2, 24], ['tall1', 1, 28, 24], ['tall3', -1, 29, 26]]);
    street(b, [2, 23]);
    b.put('cy_coin', 5.3, 9.8, { rot: -40 });
    b.put('cy_pix1', -5.39, 8.6, { rot: 60 });
    b.put('cy_charge', -5.6, 20.4, { rot: 80 });
    b.put('cy_bush', 5.0, 20.2, { rot: 90 });
    b.put('cy_stairs', -8.4, 11, { rot: 90, scale: 0.8 });
    b.put('cy_tree1', 8.6, 11, { scale: 0.9 });
    b.decals.length = 0; // 暗い床では見えない影の絵を省いて、描画命令を減らす
  },
  // 14 クラウドの荷物おきば。雲の屋根の倉庫へ、ファイルとメールが上がっていく
  (b) => {
    base(b, { tone: 0.1 });
    row(b, [['cloudhub', -1, 6], ['server1', -1, 16.4], ['aqua', -1, 26, 8.0], ['server3', 1, 4.6], ['stack2', 1, 14.6, 8.2], ['cloudhub', 1, 25], ['tall2', -1, 14, 22], ['tall1', 1, 9, 22], ['tall3', 1, 21, 24]]);
    b.put('cy_folder2', -8.8, 11.6, { y: 1.2, rot: 60, shadow: false });
    b.put('cy_mails', 8.4, 20, { y: 5.4, rot: -50, shadow: false });
    b.put('cy_cloud2', -13, 13, { y: 13.4, rot: 40, shadow: false });
    street(b, [1.6, 21]);
    b.put('cy_cursor', 5.5, 10, { rot: -25 });
    b.put('cy_tree1', -5.7, 21.6, { scale: 0.8 });
    b.put('cy_bush', 5.0, 28, { rot: 90 });
    b.put('cy_sign', -5.3, 12.4, { rot: 40 });
  },
  // 15 データの銀行。大きな丸い金庫の扉
  (b) => {
    base(b, { board: true, tone: 0.7 });
    row(b, [['chip2', -1, 4.6], ['vault', -1, 15], ['ram1', -1, 25.6], ['vault', 1, 5.4], ['chip1', 1, 16], ['tape', 1, 26], ['tall3', -1, 9, 22], ['tall2', 1, 12, 22], ['tall1', -1, 27, 24]]);
    street(b, [10, 27.6]);
    b.put('cy_coin', -5.7, 8.6, { rot: 50 });
    b.put('cy_coin', -5.7, 21, { rot: 50 });
    b.put('cy_coin', 5.7, 11.6, { rot: -50, scale: 0.9 });
    b.put('cy_leds', 5.6, 21.4, { rot: -50 });
    b.put('cy_parts', -5.1, 3.4, { rot: 90 });
    b.put('cy_tree2', 5.7, 1.8, { rot: 90, scale: 0.75 });
    b.decals.length = 0;
  },
  // 16 電池の発電所
  (b) => {
    base(b, { board: true, tone: 0.3 });
    row(b, [['battery', -1, 5.2], ['coil', -1, 15.4], ['server2', -1, 25.4], ['caps', 1, 4.8], ['battery', 1, 15.2], ['ram2', 1, 25.4], ['tall1', -1, 9, 22], ['tall2', 1, 20, 22], ['tall3', -1, 21, 24]]);
    street(b, [10.2, 28]);
    for (const [s, p] of [[-1, 12.6], [1, 9.4], [1, 21]]) b.put('cy_charge', s * 5.6, p, { rot: facing(s) });
    b.put('cy_leds', -5.6, 21, { rot: 50 });
    b.put('cy_cone', 5.1, 2.4, { rot: -72 });
    b.put('cy_cubes', -5.7, 1.8, { rot: 40 });
    b.decals.length = 0;
  },
  // 17 アプリの商店街。絵のボタンが並ぶ店
  (b) => {
    base(b, { tone: 0.85 });
    row(b, [['apps', -1, 5], ['screen3', -1, 15], ['handheld', -1, 25], ['popups', 1, 4.8], ['apps', 1, 15], ['screen4', 1, 25], ['tall2', -1, 10, 22], ['tall3', 1, 20, 22], ['tall1', 1, 6, 24]]);
    b.put('cy_windows', 7.4, 26, { y: 9.4, rot: -40, shadow: false });
    street(b, [9.8, 28.4]);
    b.put('cy_heart', 5.6, 11.6, { rot: -40 });
    b.put('cy_tree2', -5.7, 1.8, { rot: 90, scale: 0.8 });
    b.put('cy_pix2', -5.5, 19.6, { rot: 66 });
    b.put('cy_cursor', -5.6, 12.4, { rot: 25 });
    b.put('cy_bush', 5.0, 19.6, { rot: 90 });
  },
];
/** 並ぶ順。名所 (0〜6 と 13) は 1 回ずつ、ほかの街は 2 回まで。1 ステージは 1〜27 番目 */
const ORDER = [16, 0, 9, 8, 1, 7, 14, 11, 2, 15, 12, 13, 17, 16, 9, 5, 10, 8, 4, 14, 7, 12, 3, 17, 11, 6, 10, 15];
/** 動く物。クジラは道の上で少し止まって、また泳いでいく */
const RAILS = {
  4: [{ train: 'cy_whale', p: 15, y: 15.2, dir: 1, speed: 13, every: 22.5, at: 5, wait: 5 }],
  10: [{ train: 'cy_fly', p: 12.4, y: 10.6, dir: 1, speed: 12, every: 15.5, at: 0 }],
  13: [{ train: 'cy_train', p: 13, y: 7.4, dir: 1, speed: 15, every: 12.4, at: 0 }],
};

export const cyber = {
  variants: VARIANTS.length,
  order: ORDER,
  rails: RAILS,
  build(b, i, gate) {
    if (!gate) { VARIANTS[i](b); return; }
    base(b, { tone: 0.5 });
    row(b, [['server2', -1, 5], ['screen3', -1, 15], ['chip1', -1, 25], ['server1', 1, 5], ['screen1', 1, 15], ['ram1', 1, 25], ['tall1', -1, 18, 20], ['tall2', 1, 20, 20]]);
    b.put('gate_cyber', 0, 4.2, { y: 0, shadow: false });
    b.put('cyber_sill', 0, 0.1, { y: 0, shadow: false });
    street(b, [12, 26]);
    b.put('cy_tree1', -5.7, 17, { scale: 0.85 });
    b.put('cy_tree2', 5.7, 20, { scale: 0.85 });
    b.put('cy_cubes', 5.59, 8.6, { rot: -40 });
    b.put('cy_sign', -5.27, 8.6, { rot: 30 });
    b.put('cy_leds', 5.45, 15.4, { rot: -50 });
  },
};
