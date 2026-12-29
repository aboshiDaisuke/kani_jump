// スタート画面の後ろで流れるムービー。動画ではなく、本物のルール (sim.js) を台本どおりに動かして、その場で撮る。
// 画面にも three.js にもさわらない。ここで決めるのは「何が起きるか」と「カメラをどこに置くか」だけ。
//
// - 1 カット = 短い 1 回のプレイ。物の並びと操作は台本に書いてあるので、いつも同じことが起きる (test で確かめている)
// - 時刻はどれも「見せ場 (key) から何秒」。見せ場がカットの中の何拍目に来るかを keyBeat で決める
// - 長さは拍で数える。タイトルの曲と同じテンポなので、カットの変わり目が拍に、大きな見せ場が小節の頭に乗る
// - 本番のプレイとは別の createRun なので、点・貝がら・ミッション・きろくには何も残らない

import { createRun, difficultyOf, distAfter, speedAt } from './sim.js';
import { COLORS, LANES, OBSTACLES, PHYSICS } from './config.js';

export const BEAT = 60 / 102;
export const BAR = BEAT * 4;
const LEAD = 0.5; // カットが始まる何秒前から走らせておくか (最初のコマから、もう動いているように)
const STEP = 1 / 120;
const PACE = difficultyOf('normal');
const APEX = PHYSICS.jumpVelocity / PHYSICS.gravity; // 踏み切りから、いちばん高い所まで
const CROUCH = 0.12; // 跳ぶ何秒前に、ぐっと しゃがむか

const row = (t, kind, lanes = [0, 1, 2]) => lanes.map((lane) => ({ t, lane, kind }));
const shells = (from, to, n, lane, y = () => 0.6) => Array.from({ length: n }, (_, i) => {
  const t = from + ((to - from) * i) / (n - 1);
  return { t, lane, shell: true, y: y(t) };
});
/** 時刻 top にいちばん高くなるジャンプの、貝がらの弧 */
const arc = (top, lane, n = 7) => shells(top - 0.3, top + 0.3, n, lane, (t) => 0.75 + (PHYSICS.gravity / 2) * (APEX ** 2 - (t - top) ** 2));

/**
 * dir: -1 = カメラへ向かって走る (顔が見える) / 1 = 向こうへ走る
 * acts: [時刻, 操作]
 * spin: ひねりジャンプをする (ふだんは、顔が見えるよう しない)
 * slow: 見せ場のまわりで時間をゆっくりにする { from, to, rate } (見せ場からの本当の秒数)
 * still: 走らず、その場に立つ。things の gap = みくちゃんから何 m カメラ側に置くか、prop = さわっても取れない・ぶつからない物
 * move: (t, 物の一覧) => void。カットの頭から t 秒の時に、prop の物を動かす
 * yaw: (t) => 体の向き (0 = こちら)、wind: 砂や雪を流す速さ
 * steady: カットの頭と終わりに、カメラを振らない
 * cam: [拍, { az 横の角度, el 上下の角度, w 画面に入れる幅 (m), tall 画面に入れる高さ (m。なければ幅の 8 割), span 縦長の画面でも横に必ず入れる幅 (m), fov, y 見る高さ, up 高さについていく割合, roll, follow 横についていく割合, off 真ん中を右へずらす量 (m) }]
 */
export const SHOTS = [
  {
    id: 'hello', world: 'gotanda', from: 2432, dir: -1, beats: 4, keyBeat: 4, // 見せ場 = 踏み切り。跳んだ瞬間に次へ
    acts: [[-1.55, 'left'], [-0.72, 'right'], [0, 'jump']],
    things: [...shells(-1.4, -0.75, 5, 0), ...shells(-0.6, 0.1, 5, 1), ...row(-1.1, 'wall', [1]), ...row(0.32, 'low', [1])],
    mood: [[0, 'happy']],
    cam: [[0, { az: -14, el: -3, w: 2.5, fov: 62, y: 0.85 }], [1.4, { az: -26, el: -2, w: 3.4, fov: 72, y: 0.85, roll: 4 }], [2.8, { az: 16, el: -4, w: 3.4, fov: 74, y: 0.85, roll: -4 }], [4, { az: 4, el: -7, w: 2.1, fov: 78, y: 1.0, up: 1 }]],
  },
  {
    id: 'bounce', world: 'town', from: 700, dir: -1, beats: 3, keyBeat: 1, // 見せ場 = 踏んだ瞬間
    acts: [[-0.69, 'jump']],
    things: [...row(0.02, 'critter', [1]), ...row(0.88, 'critter', [1]), ...arc(0.44, 1, 5), ...row(-0.2, 'wall', [0])],
    mood: [[0, 'surprised'], [0.9, 'happy']],
    cam: [[0, { az: 46, el: 4, w: 4.2, fov: 66, y: 0.9, up: 0.85, roll: 3 }], [1.1, { az: 36, el: -4, w: 3.4, fov: 70, y: 0.9, up: 0.9 }], [3, { az: -8, el: -6, w: 3.1, fov: 74, y: 1.0, up: 1, roll: -3 }]],
  },
  {
    id: 'orbit', world: 'festival', from: 1000, dir: -1, beats: 4, keyBeat: 1.4, // 見せ場 = 空中のてっぺん
    acts: [[-APEX, 'jump']], slow: { from: -0.22, to: 0.34, rate: 0.3 },
    things: [...row(0, 'low', [0, 1]), ...arc(0, 1), ...row(-0.35, 'wall', [2]), ...shells(0.6, 1.4, 6, 1)],
    mood: [[0, 'happy']],
    cam: [[0, { az: -62, el: -6, w: 3.6, fov: 70, y: 0.9, up: 0.8, roll: -4 }], [0.9, { az: -40, el: -10, w: 2.6, fov: 58, y: 0.9, up: 1 }], [2.2, { az: 42, el: -8, w: 2.5, fov: 56, y: 0.9, up: 1 }], [4, { az: 30, el: 0, w: 3.6, fov: 72, y: 0.8, up: 0.6, roll: 3 }]],
  },
  {
    id: 'slalom', world: 'snow', from: 1420, dir: 1, beats: 4, keyBeat: 1.0, // 見せ場 = 1 回目のギリギリ
    acts: [[-0.23, 'left'], [0.37, 'right'], [0.97, 'right']],
    things: [...row(0, 'wall', [1, 2]), ...row(0.6, 'wall', [0]), ...row(1.2, 'wall', [0, 1]), ...shells(0.05, 0.3, 3, 0), ...shells(0.65, 0.95, 3, 1), ...shells(1.25, 1.8, 5, 2)],
    mood: [[0, 'normal'], [1.15, 'happy'], [2.7, 'normal']],
    yaw: (t) => Math.PI * (smooth(clamp01((t - 0.62) / 0.26)) + smooth(clamp01((t - 1.55) / 0.3))), // よけたら、くるっとふりむいて にこっ。もう半回転で前へ
    cam: [[0, { az: 14, el: 7, w: 4.4, fov: 80, y: 1.0, roll: 5, follow: 0.7 }], [1, { az: -10, el: 5, w: 3.9, fov: 78, y: 1.0, roll: -6, follow: 0.7 }], [2.1, { az: 12, el: 5, w: 3.9, fov: 80, y: 1.0, roll: 6, follow: 0.7 }], [4, { az: -8, el: 6, w: 4.2, fov: 82, y: 1.0, roll: -2, follow: 0.7 }]],
  },
  {
    id: 'slide', world: 'beach', from: 1950, dir: -1, beats: 3, keyBeat: 1, // 見せ場 = 門の下。カメラも門の真ん中を通す (よけいに横へ回すと、柱が顔の前を横切る)
    acts: [[-0.3, 'down'], [0.55, 'left']],
    things: [...row(0, 'bar'), ...shells(-0.6, 0.35, 7, 2, () => 0.4), ...shells(0.7, 1.4, 6, 0)],
    mood: [[0, 'normal'], [1.2, 'happy']],
    cam: [[0, { az: -34, el: 1, w: 3.8, fov: 74, y: 0.7, roll: -4 }], [1, { az: -6, el: -1, w: 2.7, fov: 70, y: 0.55 }], [3, { az: 24, el: 0, w: 3.0, fov: 76, y: 0.8, roll: 5 }]],
  },
  {
    id: 'car', world: 'town', from: 760, dir: -1, beats: 4, keyBeat: 2, // 見せ場 = 車の真上
    acts: [[-APEX, 'jump'], [0.7, 'right']], slow: { from: -0.25, to: 0.25, rate: 0.3 },
    things: [...row(0, 'mover', [1]), ...arc(0, 1, 5), ...shells(0.8, 1.6, 6, 2), ...row(1.0, 'wall', [0])],
    mood: [[0, 'happy'], [1.2, 'surprised'], [2.7, 'happy']],
    cam: [[0, { az: 26, el: 2, w: 3.6, fov: 74, y: 0.85, roll: 3 }], [1.3, { az: 14, el: -8, w: 3.0, fov: 72, y: 0.95, up: 1 }], [2.6, { az: -14, el: -10, w: 2.3, fov: 58, y: 0.95, up: 1 }], [4, { az: -26, el: -1, w: 3.0, fov: 76, y: 0.9, up: 0.8, roll: -4 }]],
  },
  {
    id: 'fever', world: 'festival', from: 1100, dir: -1, beats: 5, keyBeat: 2, power: 'fever', // 見せ場 = だるまをはじく
    acts: [[-0.55, 'left'], [0.45, 'right'], [0.95, 'jump']], slow: { from: 0, to: 0.34, rate: 0.35 },
    things: [...row(0, 'mover', [0]), ...row(-0.75, 'low', [1]), ...row(0.75, 'low', [1]), ...row(0.36, 'critter', [0]), ...row(1.45, 'critter', [1]), ...row(1.1, 'wall', [2])],
    mood: [[0, 'happy']],
    cam: [[0, { az: 24, el: 9, w: 6.0, fov: 70, y: 1.35, roll: -3 }], [1.8, { az: 38, el: 20, w: 5.2, fov: 62, y: 1.35, roll: 3 }], [2.7, { az: 22, el: 12, w: 5.0, fov: 70, y: 1.4 }], [3.4, { az: -6, el: 6, w: 4.8, fov: 76, y: 1.4, roll: -3 }], [5, { az: 0, el: -4, w: 4.2, fov: 80, y: 1.6, up: 1 }]],
  },
  {
    id: 'crane', world: 'snow', from: 1500, dir: -1, beats: 4, keyBeat: 1, float: true, spin: true, // 見せ場 = 空中のてっぺん。ピンクは滑空、赤は 2 段ジャンプ
    acts: [[-APEX, 'jump']],
    things: [...row(0, 'low'), ...arc(0, 1), ...row(-0.6, 'wall', [2])],
    mood: [[0, 'happy']],
    cam: [[0, { az: -40, el: 32, w: 7.6, fov: 60, y: 1.1, up: 0.6 }], [2, { az: -18, el: 10, w: 4.2, fov: 66, y: 1.0, up: 0.9, roll: 2 }], [4, { az: 10, el: -6, w: 2.4, fov: 76, y: 0.95, up: 1 }]],
  },
  {
    id: 'flock', world: 'beach', from: 2000, dir: -1, beats: 3, keyBeat: 1, // 見せ場 = カモメが頭の上
    acts: [[-0.12, 'down'], [0.62, 'right']],
    things: [...row(0, 'flock'), ...shells(-0.6, 0.4, 7, 1, () => 0.4), ...shells(0.8, 1.5, 6, 2)],
    mood: [[0, 'surprised'], [1.7, 'happy']],
    cam: [[0, { az: 20, el: -4, w: 3.2, fov: 78, y: 1.05 }], [1, { az: 8, el: -5, w: 3.0, fov: 76, y: 0.95 }], [3, { az: -20, el: -1, w: 3.0, fov: 74, y: 0.85, roll: -4 }]],
  },
  {
    id: 'chain', world: 'town', from: 820, dir: -1, beats: 5, keyBeat: 2, // 見せ場 = 1 回目のふみつけ
    acts: [[-0.69, 'jump']],
    things: [...row(0.02, 'critter', [1]), ...row(0.88, 'critter', [1]), ...row(1.74, 'critter', [1]), ...arc(0.44, 1, 5), ...arc(1.3, 1, 5), ...row(0.5, 'wall', [2]), ...row(1.6, 'wall', [0])],
    mood: [[0, 'normal'], [1, 'happy']],
    cam: [[0, { az: -52, el: 2, w: 4.2, fov: 74, y: 0.95, up: 0.6, roll: -3 }], [2, { az: -44, el: -5, w: 3.6, fov: 72, y: 0.95, up: 0.85 }], [3.4, { az: -18, el: -8, w: 3.2, fov: 74, y: 1.0, up: 0.95 }], [5, { az: 22, el: -6, w: 2.8, fov: 70, y: 1.0, up: 1, roll: 3 }]],
  },
  {
    id: 'graze', world: 'festival', from: 1180, dir: -1, beats: 4, keyBeat: 1, // 見せ場 = 屋台をギリギリでよける
    acts: [[-0.23, 'right'], [0.72, 'down']], slow: { from: -0.12, to: 0.36, rate: 0.3 },
    things: [...row(0, 'wall', [0, 1]), ...row(1.05, 'bar'), ...shells(0.15, 1.3, 9, 2, () => 0.45)],
    mood: [[0, 'normal'], [0.5, 'surprised'], [1.9, 'happy']],
    cam: [[0, { az: 30, el: -2, w: 3.8, fov: 76, y: 0.85, roll: 5 }], [1, { az: 34, el: -3, w: 2.5, fov: 60, y: 0.8, roll: 6 }], [1.9, { az: 26, el: -3, w: 2.5, fov: 62, y: 0.8, roll: 4 }], [4, { az: -8, el: -2, w: 2.8, fov: 78, y: 0.7, roll: -3 }]],
  },
  {
    id: 'burst', world: 'snow', from: 1600, dir: -1, beats: 5, keyBeat: 1, burst: true, // 見せ場 = 空中のてっぺんで、貝がらがはじける
    acts: [[-APEX, 'jump'], [0.95, 'left'], [1.35, 'right']], slow: { from: -0.16, to: 0.4, rate: 0.3 },
    things: [...row(0, 'mover', [1]), ...arc(0, 1), ...shells(0.7, 1.0, 3, 1), ...shells(1.1, 1.4, 3, 0), ...shells(1.5, 2.2, 6, 1), ...row(1.25, 'wall', [2])],
    mood: [[0, 'happy']],
    cam: [[0, { az: 30, el: -6, w: 3.8, fov: 76, y: 0.95, up: 0.8, roll: 4 }], [1, { az: 10, el: -12, w: 2.4, fov: 64, y: 1.0, up: 1 }], [2, { az: -14, el: -8, w: 2.8, fov: 66, y: 0.95, up: 0.9 }], [3.6, { az: 8, el: -2, w: 3.6, fov: 78, y: 0.85, roll: -4 }], [5, { az: 0, el: -4, w: 1.9, fov: 80, y: 0.95 }]],
  },
];

const smooth = (k) => k * k * (3 - 2 * k);
const clamp01 = (v) => Math.min(1, Math.max(0, v));
const CAM = { off: 0, az: 0, el: 0, w: 3.4, tall: 0, span: 0, fov: 70, y: 0.9, up: 0.5, roll: 0, follow: 1 };

/** 本当の時刻 r (見せ場から) での、時間の進む速さ */
function rateAt(shot, r) {
  if (!shot.slow) return 1;
  const { from, to, rate } = shot.slow;
  const into = smooth(clamp01((r - from) / 0.07));
  const out = smooth(clamp01((r - to) / 0.05)); // 戻るときは、ぱっと戻る
  return 1 - (1 - rate) * into * (1 - out);
}

/** カットの始まり (本当の時刻) から見せ場まで、sim の中では何秒か */
function simBefore(shot) {
  let sum = 0;
  for (let r = -shot.keyBeat * BEAT; r < 0; r += STEP) sum += rateAt(shot, r + STEP / 2) * STEP;
  return sum;
}

/** beat 拍目のカメラ */
export function cameraAt(shot, beat) {
  const keys = shot.cam;
  let i = keys.findLastIndex(([b]) => b <= beat);
  i = Math.min(Math.max(i, 0), keys.length - 2);
  const [b0, a] = keys[i];
  const [b1, b] = keys[i + 1];
  const k = smooth(clamp01((beat - b0) / (b1 - b0)));
  const out = {};
  for (const [name, base] of Object.entries(CAM)) out[name] = (a[name] ?? base) + ((b[name] ?? base) - (a[name] ?? base)) * k;
  return out;
}

/** カットのつなぎ目で、カメラをさっと振る量 (画面の幅の何割か)。前のカットの終わりに出ていき、次のカットへ飛びこむ */
export function whip(take) {
  if (take.shot.steady) return 0;
  const into = 1 - clamp01(take.time / 0.3);
  const out = clamp01(1 - (take.seconds - take.time) / 0.22);
  return (into ** 2 + out ** 2) * 0.42;
}

/**
 * cameraAt の値を、画面の形に合わせた置き場所にする。
 * p = みくちゃんの位置、free = ロゴやボタンでかくれている幅 (px)。返す ox・oy は、みくちゃんを空いた所の真ん中へ寄せる量
 */
export function placeCamera({ off = 0, az, el, w, tall, span = 0, fov, y, up, roll, follow }, p, { width, height, free }) {
  const fw = Math.max(80, width - free.left - free.right);
  const fh = Math.max(80, height - free.top - free.bottom);
  const metre = Math.min(fw / Math.max(w, span), fh / Math.max(tall, w * 0.8)); // 1 m を何 px にするか
  const distance = (height / metre) / (2 * Math.tan((fov * Math.PI) / 360));
  const a = (az * Math.PI) / 180;
  const e = (el * Math.PI) / 180;
  const x = p.x * follow + off;
  const ty = y + p.y * up;
  return {
    x: Math.min(4.4, Math.max(-4.4, x + Math.sin(a) * Math.cos(e) * distance)), // 道ばたの物にもぐらない
    y: Math.max(0.32, ty + Math.sin(e) * distance),
    z: Math.cos(a) * Math.cos(e) * distance,
    tx: x, ty, fov, ox: width / 2 - free.left - fw / 2, oy: height / 2 - free.top - fh / 2, roll: (roll * Math.PI) / 180,
  };
}

/** 台本どおりに動く 1 カット */
export function createTake(shot, color) {
  const { ability } = COLORS.find((c) => c.id === color);
  const lead = simBefore(shot) + LEAD; // sim の中の、見せ場の時刻
  const boost = shot.power === 'fever' ? 1.22 : 1;
  const things = shot.things.map((t) => {
    if (t.prop) return { ...t, lane: 1, d: shot.from + t.gap };
    const base = { lane: t.lane, x: LANES[t.lane], d: distAfter(shot.from, (lead + t.t) * boost, PACE) };
    return t.shell ? { ...base, item: 'shell', y: t.y, group: { total: 99, taken: 0 } } : { ...base, obstacle: t.kind };
  }).filter((t) => t.prop || t.d > shot.from + 1);
  const run = createRun({ color, startDist: shot.from, known: Object.keys(OBSTACLES), course: things, still: Boolean(shot.still), world: shot.world });
  const props = [...run.state.items, ...run.state.obstacles].filter((o) => o.prop);
  for (const o of props) o.home = o.d;
  if (shot.power) run.debug.power(shot.power);
  const acts = shot.acts.map(([t, action]) => ({ at: lead + t, action }));
  const crouches = acts.filter((a) => a.action === 'jump').map((a) => a.at - CROUCH);
  // ふわっと浮かせる所は、色ごとの得意技で
  if (shot.float && ability === 'doubleJump') acts.push({ at: lead - 0.02, action: 'jump' });
  acts.sort((a, b) => a.at - b.at);
  const seconds = shot.beats * BEAT;
  let sim = 0;
  let real = 0;

  function forward(dt) {
    const from = sim;
    sim += dt;
    const actions = [];
    while (acts.length && acts[0].at <= sim) actions.push(acts.shift().action);
    // 「スピードアップ」は、文字も音も出ないムービーでは画面がゆれるだけで、ぶつかったように見えるので伝えない
    const events = run.step(dt, { actions, hold: Boolean(shot.float) }).filter((e) => e.type !== 'faster');
    if (crouches.length && crouches[0] <= sim) {
      crouches.shift();
      events.push({ type: 'crouch' });
    }
    if (shot.burst && from < lead && sim >= lead) events.push({ type: 'shellBurst' });
    shot.move?.(sim - LEAD, props);
    return events;
  }

  while (sim < LEAD) forward(STEP);

  return {
    shot,
    run,
    seconds,
    get time() { return real; },
    get beat() { return real / BEAT; },
    get rate() { return rateAt(shot, real - shot.keyBeat * BEAT); },
    get mood() { return shot.mood.findLast(([b]) => b <= real / BEAT)?.[1] ?? 'normal'; },
    get camera() { return cameraAt(shot, real / BEAT); },
    /** soon 秒あとにいるはずのレーンの x (m)。動く時刻は台本で決まっているので、早めに動き始めて、なめらかによけられる */
    laneSoon(soon) {
      let { lane } = run.state.player;
      for (const { at, action } of acts) {
        if (at > sim + soon) break;
        if (action === 'left') lane = Math.max(0, lane - 1);
        if (action === 'right') lane = Math.min(LANES.length - 1, lane + 1);
      }
      return LANES[lane];
    },
    /** 広報ちゃんの居場所とポーズ。出てこないカットでは null */
    get owner() { return shot.owner?.(real) ?? null; },
    /** 体の向き (0 = 走る向きのまま) */
    get yaw() { return shot.yaw?.(real) ?? 0; },
    get done() { return real >= seconds - 1e-6; },
    /** 本当の時間で dt 秒ぶん進める */
    step(dt) {
      const slow = this.rate;
      real += dt;
      return forward(dt * slow);
    },
  };
}

/** カットをつないで、終わりのない 1 本にする */
export function createMovie({ color = 'pink', index = 0 } = {}) {
  let tint = color;
  let at = index % SHOTS.length;
  let take = createTake(SHOTS[at], tint);
  return {
    get take() { return take; },
    get index() { return at; },
    /** つぎのカットの台本 */
    get next() { return SHOTS[(at + 1) % SHOTS.length]; },
    /** 色を変える。とくい技は、つぎのカットから新しい色のものになる */
    setColor(id) { tint = id; },
    cut() {
      at = (at + 1) % SHOTS.length;
      take = createTake(SHOTS[at], tint);
    },
  };
}

/** カット index が、映画の頭から数えて何拍目に始まるか */
export const beatOf = (index) => SHOTS.slice(0, index).reduce((sum, s) => sum + s.beats, 0);
