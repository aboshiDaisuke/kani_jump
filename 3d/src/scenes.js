// お話の場面の「見せ方」。ことばは story.js、カメラと動きの仕組みは movie.js。
// story.js の act (立つ・風が吹く・走る…) を、movie.js の 1 カットの台本に直す。画面にも three.js にもさわらない。

import { LETTERS } from './config.js';
import { FRIENDS } from './story.js';

/** 1 行を見せる長さ (拍)。1 拍 = 約 0.59 秒 */
export const LINE_BEATS = { opening: 5, memory: 6, ending: 8 };
/** index: 場面の番号。ステージの前後の みじかい お話 (openings.js) は null */
const lengthOf = (index, last) => (index === 0 ? LINE_BEATS.opening : index === last ? LINE_BEATS.ending : LINE_BEATS.memory);

const smooth = (k) => k * k * (3 - 2 * k);
const clamp01 = (v) => Math.min(1, Math.max(0, v));
const lerp = (a, b, k) => a + (b - a) * k;

/** 風にさらわれる 5 つの文字。せなかの方から おうぎ形に舞い上がり、うしろの空へ。顔の前は通らない */
const LETTER_THINGS = LETTERS.map((letter, i) => ({ prop: true, item: 'letter', letter, x: 0, y: 0.8, gap: -0.7, at: i * 0.09 }));
function blowAway(t, props) {
  props.forEach((o, i) => {
    const k = Math.max(0, t - LETTER_THINGS[i].at);
    const out = 1 - Math.exp(-k * 3);
    const fan = i - 2; // -2 … 2
    const gust = Math.max(0, k - 1.1) ** 2; // 名前が読めたあと、とつぜん 遠くへ
    o.x = fan * 0.72 * out + Math.sin(k * 3 + i * 2) * 0.1 * out + gust * 1.9;
    o.y = 0.8 + (1.35 - fan ** 2 * 0.17) * out + k * 0.34 + Math.sin(k * 4 + i) * 0.07 * out + gust * 1.1;
    o.d = o.home - k * 0.7 - gust * 2; // 奥へ行くほど小さく見える
  });
}

/** 仲間の立つ所 [x, カメラ側へ何 m] と、かけつけてくる元の所 */
const SPOT = { beach: [-2.35, 0], town: [-1.3, 1.6], festival: [1.3, 1.6], snow: [2.35, 0], gotanda: [1.75, -2.3], kyoto: [-1.75, -2.3], paris: [-3.2, -4.4], newyork: [3.2, -4.4], cyber: [1.75, -2.6] };
/** てんとう虫ロボットは羽があるので、みんなの頭の上を飛ぶ (m) */
const LIFT = FRIENDS.map((world) => (world === 'cyber' ? 1.15 : 0));
const float = (t, i) => LIFT[i] && LIFT[i] + Math.sin(t * 2.4) * 0.07;
const SPOTS = FRIENDS.map((world) => SPOT[world]);
const friends = FRIENDS.map((world, i) => ({ prop: true, obstacle: 'critter', world, x: SPOTS[i][0], gap: SPOTS[i][1] }));
const hop = (t, height) => Math.max(0, Math.sin(t)) * height;
function comeRunning(t, props) {
  props.forEach((o, i) => {
    const k = smooth(clamp01((t - 0.1 - i * 0.28) / 1.1));
    o.x = SPOTS[i][0] + Math.sign(SPOTS[i][0]) * (1 - k) * 4.6;
    o.y = LIFT[i] ? float(t, i) : k < 1 && k > 0 ? hop(t * 13, 0.24) : hop((t - 2.6) * 3.2 + i, 0.05);
  });
}
/** 「みくちゃーん！」 全員がいっしょに、2 回跳ねる */
const wait = (t, props) => props.forEach((o, i) => { o.y = float(t, i) || hop(t * 3.2 + i, 0.05); });
function callOut(t, props) {
  props.forEach((o, i) => { o.y = float(t, i) + (t < 2.5 ? hop((t - 0.25) * 5.2, 0.62) : 0); });
}

/** 広報ちゃんがいるあいだ、仲間は 2 人のうしろで見守る */
const BEHIND = { beach: [-2.75, -1.0], town: [-1.75, -0.8], festival: [2.55, -1.3], snow: [3.5, -1.3], gotanda: [-1.0, -2.2], kyoto: [-2.9, -2.8], paris: [-4.3, -2.4], newyork: [5.0, -2.6], cyber: [3.5, -2.2] };
const watching = FRIENDS.map((world) => ({ prop: true, obstacle: 'critter', world, x: BEHIND[world][0], gap: BEHIND[world][1] }));

/**
 * 広報ちゃん (みくちゃんの飼い主)。owner(t) = そのときの居場所とポーズ (kouhou.js の update に渡す)。
 * みくちゃんは x = 0 にいて、広報ちゃんは画面の右。turn のマイナスで、みくちゃんの方を向く
 */
/** せりふの文字が出はじめる時と、1 文字の間 (秒)。口も、文字が出ているあいだだけ動く */
export const TYPE = { from: 0.25, step: 0.07 };
const speaking = (line, t) => line.speaker === 'owner' && t > TYPE.from && t < TYPE.from + [...line.text].length * TYPE.step;
const FACING = 1.3; // だきしめる時の、みくちゃんの向き。まっすぐ向かい合って 1.27 m だと、どこも刺さらずに両手が届く
const OWNER = {
  ask: (line, n) => (t) => ({ x: n % 2 ? 1.56 : 1.42, z: 0.1, turn: -0.75, pose: n % 2 ? 'offer' : 'ask', look: -0.12, nod: 2, mood: n % 2 && t > 2.1 ? 'tender' : 'normal', talking: speaking(line, t) }),
  sendoff: () => () => ({ x: 1.95, z: -0.7, turn: -0.3, pose: 'wave', look: -0.2, nod: 9, mood: 'gentle' }),
  welcome: (line) => (t) => {
    const k = smooth(clamp01(t / 1.5));
    const there = t > 1.35;
    return { x: 4.4 - 2.78 * k, z: 0.05, turn: lerp(-1.25, -0.85, k), pose: there ? 'open' : 'stand', walk: there ? 0 : 1, look: -0.1, mood: t < 0.7 ? 'surprised' : t < 2.6 ? 'gentle' : 'happy', talking: speaking(line, t) };
  },
  hug: (line, n) => () => ({ x: 1.27 * Math.sin(FACING), z: 1.27 * Math.cos(FACING), turn: FACING - Math.PI, pose: 'hug', look: n % 2 ? 0.45 : 0.25, nod: n % 2 ? 4 : 5, mood: n % 2 ? 'tender' : 'normal' }),
};

const cam = (from, to, beats) => [[0, from], [beats, to]];
/** 立ち姿。ゆっくり寄っていく */
const CLOSE = { el: 2, w: 2.9, fov: 38, y: 0.82, up: 0.3 };
/** 広報ちゃんと 2 人の絵。off = 真ん中を右へ何 m ずらすか */
const TWO = { el: 3, w: 4, fov: 40, y: 1.15, up: 0.1, off: 0.65 };
const still = { still: true, steady: true, dir: -1, keyBeat: 0, acts: [], things: [] };

/** act → 台本。hold = 動きをへらす設定のとき、何秒目の絵で止めておくか。n = その場面の何行目か (同じ動きがつづいても、カメラが変わるように) */
const ACTS = {
  stand: (beats, n) => ({
    ...still, cam: cam({ ...CLOSE, az: n % 2 ? -16 : 12, w: 3.2 }, { ...CLOSE, az: n % 2 ? -6 : 3, w: 2.6 }, beats),
  }),
  scatter: (beats) => ({
    ...still, things: LETTER_THINGS, move: blowAway, hold: 1, wind: 9,
    yaw: (t) => Math.sin(t * 2.2) * 0.35,
    cam: cam({ az: -8, el: -2, w: 3.9, fov: 52, y: 1.25 }, { az: 6, el: -6, w: 4.4, tall: 3.9, fov: 56, y: 1.55 }, beats),
  }),
  look: (beats) => ({
    ...still, yaw: (t) => Math.sin(t * 2.4) * 0.62,
    cam: cam({ ...CLOSE, az: 10, el: 5, w: 3.3 }, { ...CLOSE, az: -4, el: 3, w: 2.8 }, beats),
  }),
  listen: (beats) => ({ // 顔の右上を、回想の小窓のために空けておく
    ...still, yaw: (t) => lerp(0, 0.35, smooth(clamp01((t - 0.3) / 0.7))),
    cam: cam({ az: -14, el: 1, w: 4.6, fov: 50, y: 1.25 }, { az: -4, el: 0, w: 4.1, fov: 50, y: 1.2 }, beats),
  }),
  recall: (beats) => ({
    ...still, yaw: (t) => lerp(0.25, -0.2, smooth(clamp01(t / 3))),
    cam: cam({ az: -38, el: 3, w: 5.0, fov: 52, y: 1.15 }, { az: 24, el: -2, w: 3.7, fov: 52, y: 1.0 }, beats),
  }),
  jump: (beats) => ({
    ...still, acts: [[0.35, 'jump'], [1.35, 'jump'], ...(beats > 6 ? [[2.35, 'jump']] : [])], cheer: true,
    cam: cam({ az: 16, el: -4, w: 3.6, tall: 3.3, fov: 52, y: 1.15, up: 0.55 }, { az: -8, el: -5, w: 3.2, tall: 3.3, fov: 52, y: 1.15, up: 0.55 }, beats),
  }),
  run: (beats) => ({
    dir: -1, keyBeat: 0, steady: true, acts: [[1.1, 'jump']], things: [],
    cam: cam({ az: -20, el: 0, w: 3.6, fov: 70, y: 0.9, up: 0.7, roll: 2 }, { az: 12, el: -4, w: 2.9, fov: 74, y: 0.95, up: 0.8, roll: -2 }, beats),
  }),
  gather: (beats) => ({
    ...still, things: friends, move: comeRunning, hold: 9,
    yaw: (t) => Math.sin(t * 1.8) * 0.3 * clamp01(3 - t),
    cam: cam({ az: 8, el: 15, w: 6.4, fov: 42, y: 0.65 }, { az: -4, el: 13, w: 6.1, fov: 42, y: 0.65 }, beats),
  }),
  call: (beats) => ({
    ...still, things: friends, move: callOut, cheer: true,
    cam: cam({ az: -6, el: 12, w: 6.1, fov: 42, y: 0.7 }, { az: 5, el: 10, w: 6, fov: 42, y: 0.7 }, beats),
  }),
  ask: (beats, n) => ({
    ...still, yaw: () => 0.5, hold: 1,
    cam: cam({ ...TWO, az: n % 2 ? 14 : -8, w: 4.3 }, { ...TWO, az: n % 2 ? 6 : 2, w: 3.7 }, beats),
  }),
  sendoff: (beats) => ({
    ...still, acts: [[0.45, 'jump'], [1.35, 'jump']], cheer: true, hold: 1,
    cam: cam({ ...TWO, az: -10, w: 5, tall: 5.3, y: 1.75, up: 0.28 }, { ...TWO, az: 4, w: 4.8, tall: 5.1, y: 1.7, up: 0.28 }, beats),
  }),
  welcome: (beats) => ({
    ...still, things: watching, move: wait, hold: 3,
    yaw: (t) => 0.75 * smooth(clamp01((t - 0.35) / 0.5)),
    cam: cam({ ...TWO, az: -10, el: 5, w: 5.4, tall: 3.8, span: 7.6, off: 0.5, y: 1.35 }, { ...TWO, az: 0, w: 4.2, tall: 3.2, span: 7.6, off: 0.5 }, beats),
  }),
  hug: (beats, n) => ({
    ...still, things: watching, move: wait, hold: 1,
    yaw: () => FACING,
    cam: cam({ ...TWO, off: 0.4, az: n % 2 ? -18 : -10, w: 4.4, span: 7.5 }, { ...TWO, off: 0.4, az: n % 2 ? -10 : -2, w: 4, span: 7.4 }, beats),
  }),
};

/** その世界の、見ばえのする所 (m) */
const PLACE = { gotanda: 182, beach: 1850, town: 700, festival: 1000, snow: 1420, kyoto: 700, paris: 700, newyork: 700, cyber: 700 };

/**
 * 1 つの場面を、1 行 = 1 カットの一覧にする。
 * calm: 動きをへらす設定。カメラは、行の終わりの絵のまま動かさない
 */
export function shotsOf(scene, index, last, { calm = false } = {}) {
  const beats = lengthOf(index, last);
  let friendly = false; // 仲間が来たあとは、おわりまで いっしょにいる
  return scene.beats.map((line, n) => {
    const shot = { id: `${scene.id}-${n}`, world: scene.world, dusk: Boolean(scene.dusk), from: PLACE[scene.world], beats, mood: [[0, line.mood]], ...ACTS[line.act](beats, n), owner: OWNER[line.act]?.(line, n) };
    if (line.act === 'gather') friendly = true;
    else if (friendly && !shot.things.length) Object.assign(shot, { things: friends, move: wait, cam: shot.cam.map(([b, c]) => [b, { ...c, ...(line.act === 'jump' ? { w: 5.6, tall: 5.6, el: 8, y: 1.35, up: 0.15 } : { w: 5.8, el: 11, y: 0.75, up: 0 }), fov: 42 }]) });
    if (calm) {
      const { move, owner, yaw, hold = 0, cam: keys } = shot;
      Object.assign(shot, { still: true, acts: [], yaw: owner && yaw && (() => yaw(hold)), wind: 0, cheer: false, cam: keys.map(([b]) => [b, keys.at(-1)[1]]), move: move && ((t, props) => move(hold, props)), owner: owner && (() => ({ ...owner(hold), talking: false })) });
    }
    return shot;
  });
}
