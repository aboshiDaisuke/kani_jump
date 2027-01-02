// 青い夜のニューヨーク: 劇場街、赤れんがの町、大きな塔と地下鉄の入口、中華街、倉庫街、つり橋、消防署、図書館、高架の駅、公園、港の遊園地。
// 27 チャンク (810 m) で 1 周する (ORDER)。橋・塔・図書館・高架・公園・港は、1 周に 1 回だけ。
import { facing, offZebra, smooth } from './common.js';

const FRONT = 7.4; // 建物の正面の x
const KERB = 4.0;
const RIVER = { p: 14, half: 11.6, edge: 6.5 }; // 川の真ん中・幅の半分・橋のふちの x
const POND = { x: 17.9, p: 16.8, w: 10.4, l: 11.2 }; // 公園の池
const DOCK = { x: -8.6, p0: 1.3, p1: 28.7 }; // 港の入り江
const PIT = { x0: -6.72, x1: -5.08, p0: 11, p1: 15.2 }; // 地下鉄へ下りる穴
const XS = [-60, -40, -28, -20, -13, -9, -7.4, -6.7, -6.4, -5.4, -4.14, -4.0, -3.98, -3.4, -2.4, -1.2, 0, 1.2, 2.4, 3.4, 3.98, 4.0, 4.14, 5.4, 6.4, 6.7, 7.4, 9, 13, 20, 28, 40, 60];

/** dig(x, p) = 地面を掘り下げる所の高さ (無ければ null)、green(x, p) = しばふ */
function base(b, { river = false, across = null, dig = null, green = null, xs = [] } = {}) {
  const { rng } = b;
  const inRiver = (x, p) => river && Math.abs(x) > RIVER.edge && Math.abs(p - RIVER.p) < RIVER.half;
  b.xs = xs.length ? [...new Set([...XS, ...xs])].sort((x, y) => x - y) : XS;
  b.height = (x, p) => (inRiver(x, p) ? -3.4 : dig?.(x, p) ?? 0.13 * smooth(KERB, KERB + 0.12, Math.abs(x)));
  // 3 つ目は ぬれぐあい。車道は雨あがりで、ネオンがうつる
  b.mix = (x, p) => {
    const ax = Math.abs(x);
    if (ax <= 3.98) return [0, 0, 0.7, ax > 3.6 ? 0.82 : 1];
    if (ax <= 4.01) return [0, 1, 0, 0.55]; // 縁石のかげ
    if (ax < 4.2) return [0, 1, 0, 1.1];
    if (green?.(x, p)) return [1, 0, 0, 0.9];
    return ax > 7 ? [0, 1, 0, 0.85] : [0, 1, 0.12, 1.05];
  };
  for (let p = 3.75; p < 30; p += 7.5) for (const s of [-1, 1]) b.decal('line', s * 3.62, p, 0.17, 7.5, { alpha: 0.92 });
  for (let p = 2.5; p < 30; p += 5) if (across === null || Math.abs(p - across) > 3.4) for (const s of [-1, 1]) b.decal('dash', s * 1.2, p, 0.14, 2.6, { alpha: 0.9 });
  if (across !== null) for (let k = 0; k < 8; k++) b.decal('zebra', (k - 3.5) * 0.9, across, 0.45, 3.2);
  if (!river) {
    b.decal('manhole', rng.pick([-2.4, 2.4]), rng.range(4, 26), 0.8, 0.8);
    b.decal('patch', rng.range(-2.4, 2.4), offZebra(rng.range(3, 27), across), 1.8, 2.6, { alpha: 0.45 });
  }
  b.decal('skid', rng.range(-2, 2), rng.range(6, 24), 1.3, 6, { alpha: 0.3 });
}

/** 建物を並べる。[名前, 側 (-1 左 / 1 右), 真ん中の道のり, 正面の x] */
function row(b, list, scale = 1) {
  for (const [n, side, p, x = FRONT] of list) b.put(`ny_${n}`, side * x, p, { rot: facing(side), y: 0.13, scale, shadow: false });
}

const ENDS = [2.4, 27.6]; // どのチャンクでも同じ所に立てる。継ぎ目で地面の明るさがそろう
function lamps(b, list) {
  for (const p of list) for (const s of [-1, 1]) b.put('ny_lamp', s * 4.5, p, { rot: facing(s), shadow: false });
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

/** 街灯のほかの明かりが、となりのチャンクとの境目まで届かないようにする。歩道の明るさの段差を防ぐ */
function hem(b) {
  for (const q of b.lights) {
    if (Math.abs(q.x) < 4.3 && q.y > 4) continue; // 街灯は、どのチャンクでも同じ所に立つ
    const far = Math.hypot(Math.min(-q.z, 30 + q.z), q.y) / 2;
    if (far >= q.reach) continue;
    const up = Math.min(1.5, q.reach / far);
    q.reach = Math.max(0.8, far);
    q.r *= up; q.g *= up; q.b *= up;
  }
}

const VARIANTS = [
  // 0 劇場街の広場
  (b) => {
    base(b, { across: 21.4 });
    row(b, [['screen1', -1, 5], ['theater', -1, 15], ['screen2', -1, 25], ['theater', 1, 5], ['steps', 1, 15], ['screen1', 1, 25], ['tall1', -1, 15, 24], ['tall2', 1, 6, 24]]);
    lamps(b, ENDS);
    lamps(b, [10, 20]);
    b.put('ny_string', 0, 12.6, { y: 0.4, shadow: false });
    b.put('ny_string', 0, 24.6, { y: 0.4, shadow: false });
    b.put('ny_signal', -4.5, 23.6, { rot: 90, shadow: false });
    b.put('ny_cart', 5.3, 9.2, { rot: -90 });
    b.put('ny_boxes', -4.75, 7.6, { rot: 90 });
    b.put('ny_hydrant', -4.75, 26.4);
    b.put('ny_bin', 4.7, 12.4, { detail: true });
    b.put('ny_bench', 5.0, 16.4, { rot: 90 });
    b.put('ny_hydrant', 4.7, 26.2);
  },
  // 1 赤れんがの町と食堂
  (b) => {
    base(b);
    row(b, [['brick1', -1, 5], ['diner', -1, 15], ['brick3', -1, 22.5], ['brick4', -1, 27.5], ['brick2', 1, 5], ['brick4', 1, 12.5], ['brick3', 1, 17.5], ['brick1', 1, 25], ['brick2', -1, 15, 15.4], ['tall2', -1, 20, 26], ['tall1', 1, 12, 24]]);
    lamps(b, ENDS);
    lamps(b, [18]);
    b.put('ny_steam', -4.7, 21.6, { rot: 0 });
    b.put('ny_steam', 4.7, 8.8, { rot: 0 });
    b.put('ny_hydrant', -4.75, 9.4);
    b.put('ny_hydrant', 4.75, 21);
    b.put('ny_tree1', 5.1, 14.6);
    b.put('ny_tree1', -5.1, 25.4, { rot: 70 });
    b.put('ny_tree1', 5.1, 27.6, { rot: 200 });
    b.put('ny_boxes', 4.8, 5.6, { rot: -90 });
    b.put('ny_bin', -4.7, 13, { detail: true });
    b.put('ny_bin', 4.7, 23.4, { detail: true });
  },
  // 2 れんがの塔のつり橋
  (b) => {
    base(b, { river: true });
    b.put('ny_river', 0, RIVER.p, { y: 0, shadow: false });
    b.put('ny_deck', 0, RIVER.p, { y: 0.13, shadow: false });
    b.put('ny_tower', 0, RIVER.p, { y: 0, shadow: false });
    b.put('ny_cable', 0, RIVER.p, { y: 0.13, shadow: false });
    lamps(b, ENDS);
    for (const s of [-1, 1]) b.put('ny_quay', s * 24.2, 27.4, { y: 0, shadow: false });
    b.put('ny_boat', -13, 19.5, { rot: 62, y: -3.1, shadow: false });
    b.put('ny_boat', 16, 21.5, { rot: -70, y: -3.1, shadow: false, scale: 0.9 });
  },
  // 3 高架の駅。上を電車が走り、道のわきへ階段が下りる
  (b) => {
    base(b, { across: 26 });
    // ホームは左右とも手前側にある。階段と線路の幅を空ける。
    row(b, [['deco1', -1, 4.7], ['deco2', 1, 4.7]], 0.88);
    row(b, [['hotel', -1, 24.7]]);
    row(b, [['florist', 1, 21.8], ['brick4', 1, 27.4]], 0.92);
    row(b, [['tall1', -1, 26.5, 24], ['tall2', 1, 2, 25], ['tall1', 1, 26.5, 24]]);
    b.put('ny_el', 0, 15, { y: 0, shadow: false });
    b.put('ny_stairs', 7.0, 10.9, { y: 0.13, shadow: false });
    b.put('ny_stairs', -7.0, 10.9, { rot: 180, y: 0.13, shadow: false });
    lamps(b, ENDS);
    b.put('ny_signal', 4.5, 28.4, { rot: -90, shadow: false });
    b.put('ny_planter', -4.8, 6.6, { rot: 90 });
    b.put('ny_planter', 4.8, 6.6, { rot: -90 });
    b.put('ny_buckets', 6.1, 22.4, { rot: -90 });
    b.put('ny_bench', 5.0, 19.4, { rot: -90 });
    b.put('ny_boxes', -4.8, 9.2, { rot: 90 });
    b.put('ny_hydrant', 4.7, 9.2);
  },
  // 4 大きな塔の交差点。百貨店の前に、地下鉄へ下りる入口
  (b) => {
    base(b, {
      across: 25.2, xs: [-6.76, PIT.x0, PIT.x1, -5.04],
      dig: (x, p) => (x > PIT.x0 - 0.01 && x < PIT.x1 + 0.01 && p > PIT.p0 && p < PIT.p1 ? -3.3 : null),
    });
    row(b, [['dept', -1, 12, 8.0], ['deco1', -1, 25], ['brick3', -1, 2.4], ['spire', 1, 15, 8.6], ['brick4', 1, 4.6, 8], ['deco2', 1, 28.6, 9], ['tall2', -1, 14, 26], ['tall1', 1, 1, 26], ['tall2', 1, 28, 27]]);
    b.put('ny_subway', -5.9, 10.1, { y: 0.13, shadow: false });
    lamps(b, ENDS);
    b.put('ny_kiosk', 6.1, 8.8, { rot: -90 });
    b.put('ny_planter', 4.9, 12.2, { rot: 90 });
    b.put('ny_planter', 4.9, 17.9, { rot: 90 });
    b.put('ny_tree1', 5.4, 21.6, { rot: 30 });
    b.put('ny_boxes', -4.85, 7.4, { rot: 90 });
    b.put('ny_bench', -5.2, 19.2, { rot: 90 });
    b.put('ny_tree1', -5.2, 21.6, { rot: 120 });
    b.put('ny_signal', -4.5, 27.0, { rot: 90, shadow: false });
    b.put('ny_signal', 4.5, 23.4, { rot: -90, shadow: false });
    b.put('ny_bin', 4.8, 10.9, { detail: true });
  },
  // 5 中華街。ちょうちんの列と、漢字の縦看板
  (b) => {
    base(b);
    row(b, [['china1', -1, 5], ['china2', -1, 12.5], ['china3', -1, 19], ['china4', -1, 26.2], ['china4', 1, 3.2], ['china3', 1, 10.4], ['china1', 1, 19.6], ['china2', 1, 27.3], ['deco1', -1, 14, 17.6], ['tall1', 1, 6, 27], ['tall2', -1, 26, 27]]);
    lamps(b, ENDS);
    for (const p of [7.4, 15.2, 23.6]) b.put('ny_lanterns', 0, p, { y: 0, shadow: false });
    b.put('ny_bao', -5.6, 11.6, { rot: 90 });
    b.put('ny_bao', 5.6, 25, { rot: -90 });
    b.put('ny_crates', 6.3, 6.4, { rot: -90 });
    b.put('ny_crates', -6.3, 23.8, { rot: 90 });
    b.put('ny_hydrant', 4.75, 14.6);
    b.put('ny_boxes', -4.8, 16.2, { rot: 90 });
    b.put('ny_steam', 4.75, 9.2);
    b.put('ny_bin', -4.75, 8.4, { detail: true });
  },
  // 6 消防署と はしご車。向かいは金あみのバスケットコート
  (b) => {
    base(b);
    row(b, [['fire', 1, 14, 10.4], ['brick3', 1, 3.2], ['grocer', 1, 25.4], ['court', -1, 15, 7.6], ['brick2', -1, 2.4], ['brick1', -1, 27.6], ['tall2', -1, 13, 28], ['tall1', 1, 22, 28]]);
    b.put('ny_firetruck', 7.9, 11.2, { rot: 0, y: 0.13 });
    b.put('ny_dog', 5.6, 17.6, { rot: -40, scale: 1.25 });
    lamps(b, ENDS);
    b.put('ny_hydrant', 4.75, 8.2);
    b.put('ny_hydrant', 4.75, 19.6);
    b.put('ny_bench', -5.6, 8.8, { rot: 90 });
    b.put('ny_tree1', -5.2, 21.2, { rot: 60 });
    b.put('ny_tree1', -5.2, 11.6, { rot: 160 });
    b.put('ny_crates', 6.3, 23.4, { rot: -90 });
    b.put('ny_bin', -4.8, 18.4, { detail: true });
  },
  // 7 大きな図書館と、2 頭の石のライオン
  (b) => {
    base(b, { across: 28.4 });
    row(b, [['library', 1, 15, 6.7], ['deco2', -1, 5], ['hotel', -1, 15], ['deco1', -1, 25], ['tall1', 1, 3, 32], ['tall2', 1, 27, 32], ['tall1', -1, 12, 25]]);
    for (const p of [7.65, 22.35]) b.put('ny_lion', 8.2, p, { rot: -90, y: 1.87, scale: 1.12, shadow: false });
    lamps(b, ENDS);
    b.put('ny_tree1', 5.6, 1.4, { rot: 40 });
    b.put('ny_tree1', 5.6, 28.8, { rot: 150 });
    b.put('ny_bench', 5.6, 10.2, { rot: -90 });
    b.put('ny_bench', 5.6, 19.8, { rot: -90 });
    b.put('ny_kiosk', -5.7, 21.4, { rot: 90 });
    b.put('ny_planter', -4.9, 9.8, { rot: 90 });
    b.put('ny_boxes', -4.8, 12.6, { rot: 90 });
    b.put('ny_bin', 4.75, 15, { detail: true });
  },
  // 8 市場の通り。青果・花・魚と、屋上の広告塔
  (b) => {
    base(b, { across: 14.8 });
    row(b, [['grocer', -1, 4.63], ['fish', -1, 12.36], ['brick4', -1, 18.16], ['deli', -1, 25.37, 7.6]], 0.94);
    row(b, [['florist', 1, 3.11], ['deli', 1, 10.58], ['grocer', 1, 19.42], ['fish', 1, 26.89]], 0.91);
    row(b, [['brick1', 1, 14, 17.6], ['tall1', -1, 8, 26], ['tall2', 1, 24, 27]]);
    lamps(b, ENDS);
    b.put('ny_crates', -6.2, 4.6, { rot: 90 });
    b.put('ny_crates', -6.2, 7.6, { rot: 90 });
    b.put('ny_icefish', -6.2, 11.6, { rot: 90 });
    b.put('ny_buckets', 6.2, 4.2, { rot: -90 });
    b.put('ny_crates', 6.2, 19.4, { rot: -90 });
    b.put('ny_crates', 6.2, 22.6, { rot: -90 });
    b.put('ny_buckets', 6.2, 26.0, { rot: -90 });
    b.put('ny_buckets', -6.2, 19.6, { rot: 90 });
    b.put('ny_signal', -4.5, 17.2, { rot: 90, shadow: false });
    b.put('ny_tree1', 5.2, 9.2, { rot: 40 });
    b.put('ny_tree1', -5.2, 22.8, { rot: 140 });
    b.put('ny_hydrant', 4.75, 12.2);
    b.put('ny_bin', 4.75, 17.4, { detail: true });
  },
  // 9 公園。池と石の橋、馬車、あずまや。木の向こうに摩天楼
  (b) => {
    const out = (x, p) => Math.hypot((x - POND.x) / POND.w, (p - POND.p) / POND.l);
    base(b, {
      green: (x) => Math.abs(x) > 8.2, xs: [8.3, 10.5, 15, 17, 23, 25.5, 31, -8.3, -16],
      dig: (x, p) => (x > 9 && out(x, p) < 0.9 ? -1.4 : null),
    });
    b.put('ny_lake', POND.x, POND.p, { y: 0.13, shadow: false });
    b.put('ny_lawn', -20.2, 15, { y: 0.13, shadow: false });
    b.put('ny_gazebo', -11.6, 16.5, { rot: 90, y: 0.13, shadow: false });
    b.put('ny_parkgate', -7.7, 25.4, { rot: 90, y: 0.13, shadow: false });
    b.put('ny_carriage', -6.4, 9.6, { rot: 0, y: 0.13 });
    row(b, [['tall1', -1, 6, 32], ['tall2', -1, 22, 34], ['tall2', 1, 4, 36], ['tall1', 1, 20, 38], ['deco1', -1, 14, 30], ['deco2', 1, 12, 35]]);
    lamps(b, ENDS);
    lamps(b, [15]);
    for (const [x, p, k, z] of [[-9.4, 3.2, 2, 1], [-14.6, 5.2, 2, 1.15], [-9.8, 20.2, 2, 0.95], [-19.6, 9.8, 2, 1.2], [-19.8, 19.6, 2, 1.15], [-16.2, 24.6, 2, 1.1], [-23, 3, 2, 1.1], [8.9, 2.6, 2, 1], [14.6, 2.2, 2, 1.1], [8.6, 27.4, 2, 1.05], [15.6, 27.8, 2, 1.1], [22.4, 28, 2, 1.2], [30.6, 9, 2, 1.2], [30.8, 20.5, 2, 1.1], [23, 1.6, 2, 1], [-5.6, 18.6, 1, 1], [5.6, 6.4, 1, 1], [5.6, 22.6, 1, 1]]) b.put(`ny_tree${k}`, x, p, { rot: p * 40 + x * 9, y: 0.12, scale: z });
    b.put('ny_bench', 6.6, 10.4, { rot: -90 });
    b.put('ny_bench', 6.6, 18.6, { rot: -90 });
    b.put('ny_planter', 7.4, 14.6, { rot: 90 });
    b.put('ny_planter', -7.4, 15.4, { rot: 90 });
    b.put('ny_bin', 4.8, 12.2, { detail: true });
  },
  // 10 れんがの倉庫街と、大きな給水塔
  (b) => {
    base(b);
    row(b, [['ware1', -1, 7.4, 8.2], ['ware3', -1, 19.8, 7.8], ['ware2', -1, 27, 17], ['ware2', 1, 5.8, 7.8], ['ware1', 1, 22.6, 8.2], ['tall2', 1, 2, 30], ['tall1', -1, 27, 30]]);
    b.put('ny_bigtank', 15.6, 13.4, { rot: -36, y: 0.1, shadow: false });
    b.put('ny_van', -6.0, 14.6, { rot: 0, y: 0.13 });
    b.put('ny_freight', 5.9, 13.6, { rot: -80 });
    b.put('ny_freight', -9.4, 26.2, { rot: 60, scale: 1.15 });
    b.put('ny_freight', -12.6, 27.6, { rot: 20, scale: 1.3 });
    b.put('ny_freight', 8.6, 12.4, { rot: 20, scale: 1.2 });
    lamps(b, ENDS);
    b.put('ny_steam', 4.75, 9.8);
    b.put('ny_steam', -4.75, 19.4);
    b.put('ny_hydrant', 4.75, 18.2);
    b.put('ny_bin', -4.75, 6.4, { detail: true });
    b.put('ny_boxes', 4.85, 24.6, { rot: -90 });
  },
  // 11 港の遊園地。右に観覧車、左の入り江に渡し船と、たいまつの像
  (b) => {
    base(b, { xs: [-8.7, -8.5], dig: (x, p) => (x < DOCK.x && p > DOCK.p0 && p < DOCK.p1 ? -3.4 : null) });
    b.put('ny_dock', DOCK.x + 0.2, 15, { y: 0.13, shadow: false });
    b.put('ny_ferry', -21.8, 9.4, { y: -2.9, shadow: false });
    b.put('ny_torch', -13.4, 24, { rot: 14, y: -2.4, shadow: false, scale: 0.46 });
    b.put('ny_boat', -12.4, 17.6, { rot: 110, y: -2.8, shadow: false });
    b.put('ny_boards', 21.2, 15, { y: 0.13, shadow: false });
    b.put('ny_wheel', 16.6, 27, { y: 0.2, shadow: false, scale: 0.84 });
    b.put('ny_pierarch', 8.2, 5.6, { rot: -90, y: 0.13, shadow: false });
    b.put('ny_booth', 9.4, 15.4, { rot: -90, y: 0.19 });
    b.put('ny_booth', 9.4, 21.4, { rot: -90, y: 0.19 });
    b.put('ny_booth', 16.4, 15.8, { rot: -10, y: 0.19 });
    row(b, [['ware2', 1, 6, 34], ['tall1', 1, 22, 40], ['quay', 1, 10, 27]]);
    lamps(b, ENDS);
    b.put('ny_string', 0, 5.6, { y: 0.4, shadow: false });
    b.put('ny_string', 0, 20.6, { y: 0.4, shadow: false });
    b.put('ny_cart', 5.4, 11.8, { rot: -90 });
    b.put('ny_bench', -6.6, 7.4, { rot: -90 });
    b.put('ny_bench', -6.6, 13.4, { rot: -90 });
    b.put('ny_bench', -6.6, 21.6, { rot: -90 });
    b.put('ny_planter', -5.2, 17.4, { rot: 90 });
    b.put('ny_bin', -4.8, 10.4, { detail: true });
    b.put('ny_boxes', 4.85, 22.4, { rot: -90 });
  },
  // 12 ホテル通り。赤いひさしと、石の高い建物
  (b) => {
    base(b);
    row(b, [['deco2', -1, 5], ['hotel', -1, 15], ['theater', -1, 25], ['hotel', 1, 5], ['deco1', 1, 15], ['hotel', 1, 25], ['tall1', -1, 8, 25], ['tall2', 1, 17, 25]]);
    lamps(b, ENDS);
    b.put('ny_kiosk', 5.9, 15, { rot: -90 });
    b.put('ny_cart', -5.4, 6.6, { rot: 90 });
    b.put('ny_boxes', -4.8, 9.4, { rot: 90 });
    b.put('ny_boxes', 4.8, 20, { rot: -90 });
    b.put('ny_bench', -5.2, 20, { rot: 90 });
    b.put('ny_bench', 5.2, 10.4, { rot: -90 });
    b.put('ny_hydrant', -4.75, 12.4);
    b.put('ny_van', -6.0, 25.6, { rot: 0, y: 0.13 });
    b.put('ny_bin', 4.7, 18, { detail: true });
    b.put('ny_string', 0, 18, { y: 0.4, shadow: false });
  },
  // 13 食べもの横丁。食堂が向かい合い、屋台がならぶ
  (b) => {
    base(b, { across: 16 });
    row(b, [['deli', -1, 4.38], ['diner', -1, 13.22], ['fish', -1, 20.71], ['china4', -1, 26.84]], 0.9);
    row(b, [['diner', 1, 4.38], ['deli', 1, 12.94], ['china3', 1, 21.05], ['china2', 1, 27.46]], 0.87);
    row(b, [['brick1', -1, 12, 17.6], ['tall1', 1, 6, 26], ['tall2', -1, 24, 27]]);
    lamps(b, ENDS);
    b.put('ny_string', 0, 9, { y: 0.4, shadow: false });
    b.put('ny_string', 0, 21.4, { y: 0.4, shadow: false });
    b.put('ny_cart', -5.4, 7.4, { rot: 90 });
    b.put('ny_cart', 5.4, 10.6, { rot: -90 });
    b.put('ny_bao', 5.6, 18.6, { rot: -90 });
    b.put('ny_icefish', -6.2, 20.6, { rot: 90 });
    b.put('ny_crates', 6.3, 25, { rot: -90 });
    b.put('ny_freight', -5.8, 24.4, { rot: 60 });
    b.put('ny_signal', -4.5, 18.6, { rot: 90, shadow: false });
    b.put('ny_hydrant', 4.75, 13.4);
    b.put('ny_bin', -4.75, 10, { detail: true });
  },
  // 14 花と本の並木道
  (b) => {
    base(b);
    row(b, [['florist', -1, 2.89], ['brick2', -1, 10.24], ['florist', -1, 17.59], ['brick4', -1, 22.82], ['brick3', -1, 27.58, 7.6]], 0.85);
    row(b, [['brick4', 1, 2.56], ['florist', 1, 8.05], ['brick2', 1, 15.77], ['brick1', 1, 25.22]], 0.89);
    row(b, [['tall2', -1, 12, 25], ['tall1', 1, 24, 25]]);
    lamps(b, ENDS);
    for (const [x, p] of [[-5.2, 7], [-5.2, 14.4], [-5.2, 22.6], [5.2, 5], [5.2, 12.4], [5.2, 20.4]]) b.put('ny_tree1', x, p, { rot: p * 47 });
    b.put('ny_buckets', -6.2, 3.6, { rot: 90 });
    b.put('ny_buckets', -6.2, 18.4, { rot: 90 });
    b.put('ny_buckets', 6.2, 8.4, { rot: -90 });
    b.put('ny_planter', 4.8, 15.8, { rot: 90 });
    b.put('ny_planter', -4.8, 11, { rot: 90 });
    b.put('ny_bench', 5.2, 23.6, { rot: -90 });
    b.put('ny_bench', -5.2, 25.4, { rot: 90 });
    b.put('ny_dog', -5.3, 9, { rot: 60, scale: 1.1 });
    b.put('ny_boxes', 4.85, 9.4, { rot: -90 });
  },
  // 15 工事中の通り。湯気の筒と、積んだ荷物
  (b) => {
    base(b);
    row(b, [['ware2', -1, 5.3, 7.8], ['brick1', -1, 15.45], ['deco2', -1, 25.2, 8.6]], 0.91);
    row(b, [['deco1', 1, 5.2], ['ware3', 1, 14.95, 7.8], ['brick2', 1, 24.7]], 0.97);
    row(b, [['tall1', -1, 10, 26], ['tall2', 1, 14, 26]]);
    lamps(b, ENDS);
    for (const [s, p] of [[-1, 7], [1, 11.2], [-1, 14.2], [1, 20.6]]) b.put('ny_steam', s * 4.8, p);
    b.put('ny_van', 6.0, 6.8, { rot: 180, y: 0.13 });
    b.put('ny_freight', -5.9, 10.8, { rot: 70 });
    b.put('ny_freight', 6.0, 17.6, { rot: -80 });
    b.put('ny_freight', -6.2, 22.4, { rot: 100, scale: 1.15 });
    b.put('ny_hydrant', -4.75, 18.4);
    b.put('ny_boxes', 4.85, 23.6, { rot: -90 });
    b.put('ny_bin', -4.75, 25.2, { detail: true });
  },
  // 16 公園わきの道。左は しばふと木、右は石の建物
  (b) => {
    base(b, { green: (x) => x < -8.2, xs: [-8.3, -16] });
    b.put('ny_lawn', -20.2, 15, { y: 0.13, shadow: false });
    row(b, [['deco1', 1, 5], ['brick2', 1, 15], ['deco2', 1, 25], ['tall1', -1, 6, 34], ['tall2', -1, 22, 35], ['tall1', 1, 16, 25]]);
    lamps(b, ENDS);
    lamps(b, [15]);
    for (const [x, p, k, z] of [[-9.6, 3.4, 2, 1], [-14.8, 7.4, 2, 1.15], [-10, 11, 2, 0.95], [-18.6, 13.6, 2, 1.2], [-9.8, 19, 2, 1.05], [-15.4, 22.8, 2, 1.1], [-10, 27, 2, 1], [-22, 26, 2, 1.1], [-22.6, 3.6, 2, 1.1], [5.2, 9.8, 1, 1], [5.2, 20.2, 1, 1]]) b.put(`ny_tree${k}`, x, p, { rot: p * 40 + x * 9, y: 0.12, scale: z });
    for (const p of [7.2, 15, 23]) b.put('ny_bench', -6.6, p, { rot: 90 });
    for (const p of [11, 19]) b.put('ny_planter', -7.0, p, { rot: 90 });
    b.put('ny_cart', -5.6, 25.4, { rot: 90 });
    b.put('ny_kiosk', 6.0, 6.0, { rot: -90 });
    b.put('ny_boxes', 4.85, 17.6, { rot: -90 });
    b.put('ny_hydrant', 4.75, 23);
    b.put('ny_dog', -5.6, 13, { rot: 30, scale: 1.1 });
  },
];

/** 並ぶ順。3 塔と地下鉄・8 つり橋・12 図書館・17 高架の駅・22 公園・26 港。ふつうの通りは 2 回まで */
const ORDER = [10, 0, 1, 4, 14, 13, 5, 15, 2, 8, 6, 12, 7, 1, 0, 10, 15, 3, 14, 13, 8, 16, 9, 12, 5, 6, 11];
/** 横切る乗り物。高架の電車・橋の下の船・港の空の飛行船 */
const RAILS = {
  2: [{ train: 'ny_watertaxi', p: 13.2, y: -2.75, dir: 1, speed: 5, every: 38, at: 12 }],
  3: [{ train: 'ny_train', p: 16.4, y: 7.12, dir: 1, speed: 13, every: 14.5, at: 1 }, { train: 'ny_train', p: 13.6, y: 7.12, dir: -1, speed: 9, every: 25.5, at: 4, wait: 1.6 }],
  11: [{ train: 'ny_blimp', p: 24, y: 23, dir: 1, speed: 5, every: 40, at: 12 }],
};

export const newyork = {
  variants: VARIANTS.length,
  order: ORDER,
  rails: RAILS,
  build(b, i, gate) {
    if (!gate) { VARIANTS[i](b); if (i > 3) few(b); hem(b); return; }
    base(b);
    row(b, [['deco2', -1, 5], ['theater', -1, 15], ['brick2', -1, 25], ['brick1', 1, 5], ['screen2', 1, 15], ['deco1', 1, 25], ['tall2', -1, 8, 24], ['tall1', 1, 18, 24]]);
    b.put('gate_newyork', 0, 4.2, { y: 0, shadow: false });
    b.put('newyork_sill', 0, 0.1, { y: 0, shadow: false });
    lamps(b, [10, 17.5]);
    lamps(b, ENDS);
    b.put('ny_string', 0, 17, { y: 0.4, shadow: false });
    b.put('ny_planter', 4.8, 13, { rot: -90 });
    b.put('ny_boxes', -4.8, 20.4, { rot: 90 });
    b.put('ny_tree1', -5.1, 27.4);
    b.put('ny_hydrant', 4.7, 20.6);
  },
};
