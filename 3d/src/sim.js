// ゲームのルールのすべて。画面 (DOM) にも three.js にもさわらない。
//
// createRun(...) が 1 回のプレイ。step(dt, input) を呼ぶと時間が進み、起きたことの一覧
// [{ type, ... }] が返る。絵・音・画面はこの一覧に反応するだけで、ルールは決めない。
//
// phase (1 回のプレイの状態) の流れ:
//   tutorial → ready → run → down → offer → over
//                       ↑             |
//                       +-- revive() --+
// 区切り (legs) のある走りでは run → goal (門をくぐって止まるまで) → rest → next() → ready。
// ステージでは run → goal → cleared。ぶつかったら down → offer (続きからは なし)
//
// 距離は 2 つある。travel は背景が流れた距離 (れんしゅうの間も増える)、
// dist = travel - origin がスコアになる距離。物は travel の座標 d に置く。

import {
  LANES, PHYSICS, PLAYER, OBSTACLES, ITEMS, ITEM_RADIUS, LETTERS, SCORE, COMBO, CHARM, BOSS, BOSS_WAYS, TREAT, WORLDS, WORLD_LENGTH, COLORS, DIFFICULTIES,
} from './config.js';
import { PATTERNS, TREATS, BEAT, BOUNCE_BEAT } from './patterns.js';
import { spreadRows } from './spread.js';
import { missionById } from './missions.js';
import { nextLetterOf, startWorldOf } from './story.js';

export const TICK = 1 / 120;
const MAX_FRAME = 0.25; // これより長い空白は切りすてる

const AHEAD = 130; // 何 m 先まで物を並べておくか
const BEHIND = 14;
const FIRST_GAP = 34; // 走りはじめの何もない距離
export const READY_TIME = 1.2;
const READY_SKIP = 0.2; // これだけたてば、操作ですぐ走りだせる
const DOWN_TIME = 1.35;
const GOAL_TIME = 1.7; // 門をくぐってから止まるまで
const GOAL_CLEAR = 14; // 門の手前 何 m からは障害物を置かないか
const MOVER_LEAD = 2.4; // 迫ってくる物は、ぶつかる何秒前から動きだすか
const NEAR_TIME = 0.17; // 当たる何秒前までに避けたら「ギリギリ」か
const WIDE_TIME = 0.6; // これより前から よけていた物は、「ギリギリ」のつながりに関係しない
const HINT_TIME = 2.6; // 出会う何秒前から、ひとことを出すか
const CALL_TIME = 1.5; // 群れが鳴く、出会う何秒前
const STORY_FIRST = 110; // お話の文字は、その世界に入って何 m で出るか
const STORY_AGAIN = 100; // 取るまで、何 m ごとに出すか
const LINE_MIN = 4; // 貝がらの道とみなす枚数
const FEVER_BOOST = 1.22;
const FEVER = { halfX: 1.35, height: 2.4 };
const MAGNET_RANGE = 11;
const HELP = { kind: 'bubble', time: 60 }; // ステージで何回も しっぱいしたときの、おたすけ

export const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const lerp = (a, b, t) => a + (b - a) * t;

/** 種つきの乱数 (同じ種なら同じコースになる) */
export function createRandom(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** 難しさの表の 1 行。知らない名前なら ふつう */
export const difficultyOf = (id) => DIFFICULTIES.find((d) => d.id === id) ?? DIFFICULTIES.find((d) => d.id === 'normal');
/** いまの速さが、ふつう の走りはじめ (0) から最高速 (1) までのどこか。カメラや曲の勢いに使う */
export const paceOf = (speed) => {
  const { startSpeed, maxSpeed } = difficultyOf('normal');
  return clamp((speed - startSpeed) / (maxSpeed - startSpeed), 0, 1);
};
export const speedAt = (dist, { startSpeed, maxSpeed, speedPerMeter }) => Math.min(maxSpeed, startSpeed + Math.max(0, dist) * speedPerMeter);
export const worldIndexAt = (dist) => Math.floor(Math.max(0, dist) / WORLD_LENGTH);
/** お話のゴールの海まで、あと何 m か (もう海にいれば 0) */
export const seaLeft = (s) => Math.max(0, (WORLDS.length - 1 - WORLDS.findIndex((w) => w.id === s.world)) * WORLD_LENGTH - (s.dist % WORLD_LENGTH));
/** first: 走りはじめの世界が WORLDS の何番目か (お話のとちゅうは、つぎの文字のある世界から始まる) */
export const worldAt = (dist, first = 0) => WORLDS[(worldIndexAt(dist) + first) % WORLDS.length].id;

/** 全部の世界をひとまわりするごとに、昼と夕暮れが入れかわる */
export const isDusk = (dist) => Math.floor(worldIndexAt(dist) / WORLDS.length) % 2 === 1;

/** dist から t 秒走ったあとの距離 (だんだん速くなるぶんも正確に入れる) */
export function distAfter(dist, t, difficulty) {
  const { maxSpeed, speedPerMeter: k } = difficulty;
  const v = speedAt(dist, difficulty);
  if (v >= maxSpeed || t <= 0) return dist + v * t;
  const toMax = Math.log(maxSpeed / v) / k;
  if (t <= toMax) return dist + (v / k) * (Math.exp(k * t) - 1);
  return dist + (maxSpeed - v) / k + maxSpeed * (t - toMax);
}

// ---------------------------------------------------------------------------
// みくちゃんの体の動き (本番・れんしゅう・タイトルの遊び場で共通)
// ---------------------------------------------------------------------------

/** mode: 'run' 地面 | 'air' 空中 | 'slide' すべっている */
export function createPlayer() {
  return {
    mode: 'run', lane: 1, fromLane: 1, x: LANES[1], y: 0, vy: 0,
    slideLeft: 0, buffer: 0, rollOnLand: false, doubled: 0, gliding: false, airTime: 0, sinceLand: 9, scale: 1, aimed: false,
  };
}

export const playerHeight = (p) => (p.mode === 'slide' ? PLAYER.slideHeight : PLAYER.height) * (p.scale > 1 ? FEVER.height / PLAYER.height : 1);

function leaveGround(p, velocity) {
  p.mode = 'air';
  p.vy = velocity;
  p.slideLeft = 0;
  p.buffer = 0;
  p.rollOnLand = false;
  p.doubled = 0;
  p.airTime = 0;
  p.aimed = false;
}

/**
 * 踏んで跳ねる。すぐ先に次のちびキャラがいれば、ちょうどその上に来る強さで跳ねる
 * (踏む位置が少し前後しても、連続ふみつけが途切れないように)
 */
export function bounceOff(p, target, obstacles, travel, speed) {
  if (target.soft) return leaveGround(p, PHYSICS.bagVelocity);
  let velocity = PHYSICS.bounceVelocity;
  for (const o of obstacles) {
    if (!OBSTACLES[o.kind].stomp || o === target || o.state === 'stomped' || Math.abs(o.lane - p.lane) > 1) continue;
    const t = (o.home - travel) / speed;
    if (t < 0.62 || t > 1.05) continue;
    velocity = (PHYSICS.gravity * t) / 2 + (OBSTACLES[o.kind].top * 0.6 - p.y) / t;
    if (o.lane === p.lane) break;
  }
  return leaveGround(p, velocity);
}

/** 上から踏んだことになるか。着地した直後 (coyote 秒) も、おまけで踏めたことにする */
const canStomp = (p) => (p.mode === 'air' && p.vy < 0 && p.y > 0.12) || (p.mode === 'run' && p.sinceLand < PHYSICS.coyote);

/** 空中で、あと何回とべるか */
export const airJumps = (p, ability) => (ability === 'tripleJump' ? 2 : 1) - p.doubled;

const landsWithin = (p, t) => p.vy < 0 && p.y + p.vy * t - (PHYSICS.gravity / 2) * t * t <= 0;

/** 上下の動きの操作。起きたことを out に足す */
export function pressVertical(p, action, ability, out) {
  if (action === 'jump') {
    if (p.mode !== 'air') {
      leaveGround(p, PHYSICS.jumpVelocity);
      out.push({ type: 'jumped' });
    } else if (airJumps(p, ability) > 0 && !landsWithin(p, PHYSICS.landSoon)) {
      p.vy = PHYSICS.doubleJumpVelocity;
      p.doubled += 1;
      p.rollOnLand = false;
      out.push({ type: 'doubleJumped' });
    } else {
      p.buffer = PHYSICS.inputBuffer; // 着地したらすぐ跳ぶ
    }
  } else if (action === 'down') {
    if (p.mode === 'air') {
      if (!p.rollOnLand) out.push({ type: 'fastFell' });
      p.vy = Math.min(p.vy, PHYSICS.fastFallVelocity);
      p.rollOnLand = true;
      p.buffer = 0;
    } else {
      if (p.mode !== 'slide') out.push({ type: 'slid' });
      p.mode = 'slide';
      p.slideLeft = PHYSICS.slideTime;
    }
  }
}

export function movePlayerVertical(p, dt, ability, hold, out) {
  p.buffer = Math.max(0, p.buffer - dt);
  p.sinceLand += dt;
  p.gliding = false;
  if (p.mode === 'air') {
    p.airTime += dt;
    p.vy -= PHYSICS.gravity * dt;
    if (ability === 'glide' && hold && !p.rollOnLand && p.vy < -PHYSICS.glideFallSpeed) {
      p.vy = -PHYSICS.glideFallSpeed;
      p.gliding = true;
    }
    p.y += p.vy * dt;
    if (p.y <= 0) {
      const impact = -p.vy;
      p.y = 0;
      p.vy = 0;
      p.mode = 'run';
      p.sinceLand = 0;
      out.push({ type: 'landed', impact });
      if (p.buffer > 0) pressVertical(p, 'jump', ability, out);
      else if (p.rollOnLand) pressVertical(p, 'down', ability, out);
    }
  } else if (p.mode === 'slide') {
    p.slideLeft -= dt;
    if (p.slideLeft <= 0) p.mode = 'run';
  }
}

export function movePlayerLane(p, dt) {
  const target = LANES[p.lane];
  const step = PHYSICS.laneSpeed * dt;
  p.x = Math.abs(target - p.x) <= step ? target : p.x + Math.sign(target - p.x) * step;
}

/** 正面から見て重なっているか (奥行きは見ない) */
export function crosses(p, o) {
  const spec = OBSTACLES[o.kind];
  const halfX = p.scale > 1 ? FEVER.halfX : PLAYER.halfX;
  return Math.abs(o.x - p.x) < spec.halfX + halfX && p.y < spec.top && p.y + playerHeight(p) > spec.bottom;
}

/** 迫ってくる物のいまの位置。speed で走ると、ちょうど home のところで出会う */
export function moverPosition(o, travel, speed) {
  if (!o.approach || speed <= 0) return o.home;
  return o.home + o.approach * Math.min((o.home - travel) / speed, MOVER_LEAD);
}

// ---------------------------------------------------------------------------
// コース作り
// ---------------------------------------------------------------------------

const KIND_OF = { L: 'low', B: 'bar', W: 'wall', M: 'mover', C: 'critter', D: 'critter', F: 'flock' };
const JUMP_ARC = [-0.28, -0.14, 0, 0.14, 0.28];
const BOUNCE_ARC = [0.15, 0.29, 0.43, 0.57, 0.71];
const APEX = PHYSICS.jumpVelocity / PHYSICS.gravity;
const arcHeight = (t) => PHYSICS.jumpVelocity * t - (PHYSICS.gravity / 2) * t * t;
const bounceHeight = (t) => OBSTACLES.critter.top + PHYSICS.bounceVelocity * t - (PHYSICS.gravity / 2) * t * t;

const mirrorRow = (row) => [...row].reverse().join('');

/** 部品を、時刻つきの物の一覧に直す。{ things: [{ t, lane, kind | shell | slot, y }], time } */
export function layoutPattern(pattern, { mirror = false, tempo = 1 } = {}) {
  const beat = pattern.rigid ? BOUNCE_BEAT : BEAT * tempo;
  const things = [];
  pattern.rows.forEach((source, row) => {
    const t = row * beat;
    [...(mirror ? mirrorRow(source) : source)].forEach((c, lane) => {
      if (c === '.') return;
      const kind = KIND_OF[c.toUpperCase()];
      if (kind) things.push(c === 'D' ? { t, lane, kind, decoy: true } : { t, lane, kind });
      const shell = (at, y) => things.push({ t: at, lane, shell: true, y });
      if (c === 'o') for (const f of [0, 0.5]) shell(t + f * beat, 0.6);
      if (c === 'j' || c === 'l' || c === 'm') for (const a of JUMP_ARC) shell(t + a, arcHeight(APEX + a) + 0.65);
      if (c === 'b') for (const a of [-0.13, 0, 0.13]) shell(t + a, 0.4);
      if (c === 'f') for (const a of [-0.13, 0, 0.13]) shell(t + a, 0.6);
      if (c === 'c') for (const a of BOUNCE_ARC) shell(t + a, bounceHeight(a) + 0.65);
      if (c === 'P') things.push({ t, lane, slot: true, y: 0.75 });
      if (c === 'Y') {
        for (const k of [0.35, 0.7]) shell(t - beat * (1 - k), lerp(OBSTACLES.low.top, BOSS.high, 1 - (1 - k) ** 2)); // はねていく道
        things.push({ t, lane, slot: true, spring: true, y: 0.75 });
      }
      if (c === 'H') things.push({ t, lane, slot: true, y: arcHeight(APEX) + 0.5 });
    });
  });
  return { things, time: pattern.rows.length * beat };
}

const tierAt = (dist, { tierStart }) => tierStart.findLastIndex((from) => dist >= from);
/** その難しさで使う部品と、その段。[{ pattern, tier }] */
export const patternsFor = ({ tiers }) => PATTERNS
  .map((pattern) => ({ pattern, tier: tiers.map((key) => pattern[key]).find((t) => t !== undefined) }))
  .filter(({ tier }) => tier !== undefined);

const POWER_WEIGHTS = { magnet: 3, bubble: 2.6, double: 2.4, fever: 1.7 };

/**
 * ボーナスの文字: 1 つ取るごとに、しばらくしてから次が出る。
 * next(): いま出してよい文字 (出していて、まだ取られていなければ null)
 */
function bonusLetters(random, startDist, next) {
  let readyAt = startDist + 110;
  return {
    late: (dist) => next() !== null && dist > readyAt + 90,
    at(d) {
      const letter = d >= readyAt ? next() : null;
      if (letter !== null) readyAt = d + 95 + random() * 45;
      return letter;
    },
  };
}

/**
 * お話の文字: その文字の世界の中でだけ、取るまで何度でも出る。
 * かならず取れるように、障害物のない部品の、地面の高さに置く。
 * found(): いままでに見つけた数、first(): 走りはじめの世界
 */
function storyLetters(startDist, first, found) {
  let last = -Infinity;
  const due = (d) => {
    const next = nextLetterOf(found());
    if (!next || worldAt(d, first()) !== next.world) return null;
    const entered = Math.max(startDist, worldIndexAt(d) * WORLD_LENGTH);
    return d >= Math.max(entered + STORY_FIRST, last + STORY_AGAIN) ? next.letter : null;
  };
  return {
    low: true,
    late: (dist) => due(dist) !== null,
    at(d) {
      const letter = due(d);
      if (letter !== null) last = d;
      return letter;
    },
  };
}

const NO_LETTERS = { late: () => false, at: () => null };

/**
 * コースの続きを少しずつ並べていく係。letters(): 文字の出し方 (bonusLetters か storyLetters)
 * ends(): { goal: 門のある距離, treat: ここから先は貝がらだけ }
 * extra(d): いつものアイテムより先に置く物 (おまもり・けいとだま)。なければ null
 * tally: これまでに左・中・右へ置いた貝がらの数。渡すと、列をかたよらないように散らす (ステージだけ)
 */
/** ボスの技の段 (0〜2)。勝つまでを 3 つに分けて、1 つずつ増える */
export const trickOf = (b) => Math.floor(((b.max - Math.max(1, b.hp)) * 3) / b.max);

function createTrack(random, startDist, difficulty, letters, ends, extra, tally = null) {
  const { tempo, gap, ramp, streak, tierWeight, focus = '' } = difficulty;
  const loved = (p) => (focus && p.pattern.rows.some((r) => [...r].some((c) => focus.includes(c))) ? 6 : 1); // その面の主役の障害物
  const deck = patternsFor(difficulty);
  const resting = deck.filter((p) => p.pattern.rest);
  const action = deck.filter((p) => !p.pattern.rest);
  const s = {
    cursor: startDist + FIRST_GAP, sinceRest: 0, untilRest: streak, recent: [],
    nextPowerAt: startDist + 150, lastPower: null,
    laneClearUntil: [0, 0, 0], // 迫ってくる物が通るので空けておく所
  };
  const pick = (list, weightOf) => {
    let r = random() * list.reduce((sum, p) => sum + weightOf(p), 0);
    for (const p of list) if ((r -= weightOf(p)) <= 0) return p;
    return list[list.length - 1];
  };

  function choose(dist) {
    const letter = letters().late(dist);
    const low = letter && letters().low;
    const { goal, boss } = ends();
    const tier = boss?.tricks ? trickOf(boss) : tierAt(dist, difficulty);
    const fits = (p) => (boss?.ways > 1 ? p.tier === tier : p.tier <= tier); // 段ごとに勝ち方の変わるボスは、いまの段の技だけ
    // ボスの登場直後は案内の時間を確保済み。世界の境目の休みを重ねない。
    const boundary = goal < Infinity || (boss && !s.recent.length) ? goal : (worldIndexAt(dist) + 1) * WORLD_LENGTH;
    const starving = letter || dist > s.nextPowerAt + 90;
    // ヤドカリの最初の段は、けいとだまの列から始めてトゲと交互に出す。
    const highThrow = boss?.ways > 1 && boss.by === 'high' && (!s.recent.length || s.sinceRest > 0);
    // 世界の変わり目と、障害物が続いたあとは、ひとやすみ
    if (highThrow || s.sinceRest >= s.untilRest || starving || distAfter(dist, 3.6, difficulty) > boundary) {
      s.sinceRest = 0;
      s.untilRest = streak + Math.floor(random() * 2) + (tier >= 3 ? 1 : 0);
      return pick(resting.filter((p) => p.tier <= tier && !s.recent.slice(-2).includes(p.pattern.id) && (!low || p.pattern.rows.some((r) => r.includes('P')))), () => 1).pattern;
    }
    s.sinceRest += 1;
    let open = action.filter((p) => fits(p) && !s.recent.includes(p.pattern.id));
    if (!open.length) open = action.filter((p) => fits(p) && p.pattern.id !== s.recent.at(-1)); // 技の少ないボス
    return pick(open, (p) => tierWeight[tier - p.tier] * loved(p)).pattern;
  }

  /** つぎに出すアイテム。出せる物がなければ (みんな効いている最中など) null */
  function pickPower(dist, active) {
    const kinds = Object.keys(POWER_WEIGHTS).filter((k) => k !== s.lastPower && !(active[k]?.left > 3) && !(k === 'fever' && dist < 260));
    if (!kinds.length) return null;
    s.lastPower = pick(kinds, (k) => POWER_WEIGHTS[k]);
    return s.lastPower;
  }

  /** dist の先に 1 部品ぶん並べる。place(物) を呼ぶ */
  return {
    get cursor() { return s.cursor; },
    skipTo(dist) {
      s.cursor = Math.max(s.cursor, dist);
    },
    /** dist から先を並べ直す (先に並べた物は、呼ぶ側で片づける) */
    rewind(dist) {
      s.cursor = Math.min(s.cursor, dist);
      s.laneClearUntil = [0, 0, 0];
    },
    extend({ place, powers }) {
      const used = clamp(s.cursor / ramp, 0, 1);
      const pattern = s.cursor >= ends().treat ? pick(TREATS.filter((p) => !s.recent.slice(-3).includes(p.id)), () => 1) : choose(s.cursor);
      s.recent = [...s.recent, pattern.id].slice(-4);
      const mirror = random() < 0.5;
      const pace = lerp(...tempo, used);
      const rows = mirror ? pattern.rows.map(mirrorRow) : pattern.rows;
      const layout = layoutPattern({ ...pattern, rows: tally && !TREATS.includes(pattern) ? spreadRows(rows, pattern.rigid ? BOUNCE_BEAT : BEAT * pace, tally, !ends().boss) : rows }, { tempo: pace });
      // 前の部品の「迫ってくる物」の通り道に、障害物を重ねない
      let start = s.cursor;
      for (const th of layout.things) {
        if (th.kind) start = Math.max(start, s.cursor + s.laneClearUntil[th.lane] - distAfter(s.cursor, th.t, difficulty));
      }
      const group = { id: s.cursor, total: 0, taken: 0, missed: 0 };
      for (const th of layout.things) {
        const d = th.t < 0 ? start + th.t * speedAt(start, difficulty) : distAfter(start, th.t, difficulty);
        const base = { lane: th.lane, x: LANES[th.lane], d };
        if (th.kind) {
          place({ ...base, obstacle: th.kind, decoy: th.decoy });
          if (OBSTACLES[th.kind].approach) s.laneClearUntil[th.lane] = d + OBSTACLES[th.kind].approach * difficulty.approach * MOVER_LEAD + 3;
          continue;
        }
        const letter = th.slot && !(letters().low && th.y > 1) ? letters().at(d) : null;
        // おまもりは貝がらとだけ入れかわる。パワーを先に決めて、乱数を引く回数 (= その先の並び) を変えない
        const power = th.slot && !th.spring && letter === null && d >= s.nextPowerAt ? pickPower(d, powers) : null;
        const special = th.slot && letter === null ? extra(d, th.y, power, th.spring) : null;
        if (letter !== null) {
          place({ ...base, y: th.y, item: 'letter', letter });
        } else if (special) {
          place({ ...base, y: th.y, item: special });
        } else if (power) {
          place({ ...base, y: th.y, item: power });
          s.nextPowerAt = d + 210 + random() * 110 + d * 0.03;
        } else {
          // 面の終わりで切れた列は、実際に並べられた分だけで数える
          if (place({ ...base, y: th.y, item: 'shell', group })) group.total += 1;
        }
      }
      s.cursor = distAfter(start, layout.time + lerp(...gap, used), difficulty);
      return pattern;
    },
  };
}

// ---------------------------------------------------------------------------
// れんしゅう (最初の 1 回だけ。だれも倒れない)
// ---------------------------------------------------------------------------

const TUTORIAL_SPEED = difficultyOf('easy').startSpeed;
/** freeze: ぶつかる何秒前に時間を止めて待つか。row: 並べ方 (me = いるレーンだけ) */
export const TUTORIAL = [
  { id: 'move', kind: 'wall', row: 'me', actions: ['left', 'right'], freeze: 0.62 },
  { id: 'jump', kind: 'low', row: 'all', actions: ['jump'], freeze: 0.36 },
  { id: 'slide', kind: 'bar', row: 'all', actions: ['down'], freeze: 0.2 },
  { id: 'stomp', kind: 'critter', row: 'all', actions: ['jump'], freeze: 0.63 },
];

// ---------------------------------------------------------------------------
// 1 回のプレイ
// ---------------------------------------------------------------------------

export const newStats = () => ({
  dist: 0, score: 0, shells: 0, gathered: 0, jumps: 0, slides: 0, throws: 0, moves: 0, stomps: 0, bestChain: 0, nearMiss: 0, smashes: 0, lines: 0,
  letters: 0, words: 0, powers: 0, magnet: 0, bubble: 0, double: 0, fever: 0, bestMultiplier: 1, worlds: 0, revives: 0,
  gotanda: 0, kyoto: 0, paris: 0, newyork: 0, cyber: 0, beach: 0, town: 0, festival: 0, snow: 0, // その世界に行ったか
});

/**
 * mode: 難しさ (config.js の DIFFICULTIES の id)
 * at: お話で、着いたことのある世界の番号
 * found: お話で見つけた文字の数。5 つそろうまでは、お話の文字だけが出る。渡さなければ お話なし
 * course: 並べる物をぜんぶ決めておくとき (タイトルのムービー)。合図を待たず、もう走っている所から始まる
 * world: ずっと この世界にいる (ムービーとお話の場面)
 * still: その場に立ったまま (お話の場面)
 * charms: おまもりを使うか。はじめの数は難しさの表 (charms) で決まり、道でも拾える
 * legs: 世界を 1 つ走りきるごとに、門で区切る。next() で つぎの世界へ
 * stage: ステージの 1 面 (stages.js)。世界は 1 つだけで、length m 走るとボスが出て、勝つと門が立つ (ボーナスは、length m 先に門)。文字は出ない。help: あわバリアを もって始まる
 */
export function createRun({ seed = 1, color = 'pink', mode = 'normal', upgrades = {}, missions = [], bestDist = 0, known = [], tutorial = false, startDist = 0, found = null, at = 0, course = null, world = null, still = false, stage = null, help = false, charms = false, legs = false } = {}) {
  const random = createRandom(seed);
  const ability = COLORS.find((c) => c.id === color).ability;
  const difficulty = stage?.difficulty ?? difficultyOf(mode);
  const player = createPlayer();
  const telling = !stage && found !== null && nextLetterOf(found) !== null;
  let first = telling ? startWorldOf(found, at) : 0;
  const worldOf = (dist) => stage?.world ?? world ?? worldAt(dist, first);
  /** gap: 何 m 先に立つか。wait: 戦い方の ひとことまでの秒数 */
  function newBoss(gap, wait) {
    const { hp, tricks, ways } = stage.boss;
    return { hp, max: hp, x: 0, gap, wait, dizzy: 0, flying: [], leaving: false, tricks: Boolean(tricks), by: ways[0], ways: ways.length, row: -Infinity, last: false, leap: 0, misses: 0 };
  }
  const s = {
    phase: tutorial ? 'tutorial' : course ? 'run' : 'ready',
    phaseTime: 0,
    time: 0,
    travel: 0,
    origin: -startDist,
    dist: startDist,
    difficulty,
    stage,
    speed: course && !still ? speedAt(startDist, difficulty) : 0,
    ability,
    player,
    obstacles: [],
    items: [],
    powers: {}, // { magnet: { left, total } }
    charms: charms ? difficulty.charms : null, // おまもりの数。使わない走りでは null
    goal: Infinity, // 門のある距離
    arrive: stage?.boss && stage.length ? stage.length : Infinity, // ボスが出てくる距離
    treat: Infinity, // ここから門までは、貝がらだけ
    leg: 0, // いくつ区切りを こえたか
    boss: stage?.boss && !stage.length ? newBoss(BOSS.lead * difficulty.startSpeed, BOSS.call) : null,
    safe: 0, // 無敵の残り秒数
    combo: { count: 0, left: 0, multiplier: 1 },
    chain: 0, // 地面におりずに踏んだ数
    nearChain: 0, // つづけて決めた「ギリギリ」の数
    known: [...known], // 切りぬけたことのある障害物の種類
    hint: null, // はじめての障害物 { id, kind } (上に ひとことを出す)
    tier: tierAt(startDist, difficulty),
    telling, // お話のとちゅうか
    letters: telling ? found : 0, // いま何文字目まで集めたか
    score: startDist,
    stats: newStats(),
    bestDist,
    passedBest: false,
    firstWorld: first,
    world: worldOf(startDist),
    tutorial: { index: 0, stage: 'walk', wait: 0 },
    missions: missions.map((m) => ({ id: m.id, base: m.progress, done: false })),
    hitBy: null,
  };
  let pending = [];
  let leftover = 0;
  let nextId = 1;
  let shellPart = 0;
  let ev = [];
  const bonus = bonusLetters(random, startDist, () => (
    // もう出ていて、まだ取っていない文字があるあいだは次を出さない
    s.items.some((i) => i.kind === 'letter' && i.state === 'on') ? null : LETTERS[s.letters]
  ));
  const storied = storyLetters(startDist, () => first, () => s.letters);
  let charmAt = stage ? stage.length / 2 : startDist + CHARM.first; // つぎの おまもりを置く距離
  let yarnAt = BOSS.first;
  function extra(d, y, power, spring = false) {
    if (s.boss?.hp && spring === Boolean(stage.boss.soft) && BOSS_WAYS[s.boss.by].item && d >= yarnAt && y < 1) {
      yarnAt = d + stage.boss.every;
      return 'yarn';
    }
    if (s.charms === null || power || spring || d < charmAt || d > s.treat) return null;
    charmAt = d + (stage ? Infinity : CHARM.every);
    return 'charm';
  }
  const layTrack = (from, rules) => createTrack(random, from, rules, () => (stage ? NO_LETTERS : s.telling ? storied : bonus), () => ({ goal: courseEnd(), treat: s.treat, boss: s.boss }), extra, stage && [0, 0, 0]);
  /** いま並べている道の終わり。ボスか、門のある所 */
  const courseEnd = () => Math.min(s.goal, s.arrive);
  /** ボスが落とす物の並べ方 */
  const bossRules = stage?.boss && { ...difficulty, tiers: [stage.boss.tricks], focus: '', tempo: difficulty.tempo.map(() => (difficulty.tempo[0] + difficulty.tempo[1]) / 2), gap: difficulty.gap.map(() => (difficulty.gap[0] + difficulty.gap[1]) / 2) };
  /** ボスの技を並べはじめる。終盤は速度が上がるので、案内を読む時間を秒数で確保する */
  const layTricks = (from) => {
    const t = layTrack(from, bossRules);
    if (stage.boss.soft) t.skipTo(from + FIRST_GAP + speedAt(from, difficulty) * BOSS.read);
    if (['snow', 'paris', 'newyork', 'cyber', 'home'].includes(stage.chapter)) t.skipTo(distAfter(from, s.boss.wait + BOSS.read, difficulty));
    return t;
  };
  let track = s.boss ? layTricks(startDist) : layTrack(startDist, difficulty);
  /** 門を goal m に立て、その手前を貝がらだけにする */
  function setGoal(goal, treat = goal - clamp(speedAt(goal, difficulty) * TREAT.seconds, TREAT.min, TREAT.max)) {
    s.goal = goal;
    s.treat = treat;
  }
  const nextBorder = () => (worldIndexAt(s.dist) + 1) * WORLD_LENGTH;
  if (stage?.bonus) setGoal(stage.length, stage.bonus === 'shells' ? 0 : Infinity);
  else if (legs && !stage) setGoal(nextBorder());
  s.stats[s.world] = 1;
  const emit = (type, data) => ev.push({ type, ...data });
  const toTravel = (dist) => dist + s.origin;

  // ---- 物を置く ----

  /** 提灯と宝は、取り逃しても最後に拾ったレーンに戻さない。先に並べる分も続けて同じレーンには置かない。 */
  function arrangeTokens(b) {
    let previous = b.lastTokenLane;
    const side = (b.hp + stage.seed) % 2 ? 0 : 2;
    for (const item of s.items) {
      if (item.kind !== 'yarn' || item.state !== 'on' || item.d <= s.travel) continue;
      if (item.d - s.travel > b.gap) { // ボスがまだ落としていない分だけ、もとの貝がらの道を優先して並べる
        item.slotLane ??= item.lane;
        item.lane = [item.slotLane, 1, side, 2 - side].find((lane) => lane !== b.lastTokenLane && lane !== previous);
        item.x = LANES[item.lane];
      }
      previous = item.lane;
    }
  }

  function place(t) {
    // れんしゅうは、道の長さに数えない
    if (s.phase !== 'tutorial' && (t.d > courseEnd() - (t.obstacle ? GOAL_CLEAR : 3) || (t.obstacle && t.d > s.treat))) return false;
    const base = { id: nextId++, lane: t.lane, x: t.x, d: toTravel(t.d), state: 'on', prop: Boolean(t.prop) };
    if (t.obstacle) {
      s.obstacles.push({
        ...base, kind: t.obstacle, home: base.d, approach: OBSTACLES[t.obstacle].approach * difficulty.approach, world: t.world ?? worldOf(t.d), y: t.y ?? 0, decoy: Boolean(t.decoy), soft: Boolean(s.boss?.tricks) && stage.boss.soft === t.obstacle, over: false, under: false, threatAt: -1, enterAt: -1, touch: 0, touching: false, sidestep: false, spared: false, passed: false, called: false,
      });
    } else {
      s.items.push({ ...base, kind: t.item, letter: t.letter ?? null, y: (t.item === 'yarn' && BOSS_WAYS[s.boss?.by]?.y) || t.y, group: t.group ?? null, pulled: false });
      if (t.item === 'yarn' && s.boss?.hp && !BOSS_WAYS[s.boss.by].throws) arrangeTokens(s.boss);
    }
    return true;
  }

  /** ボスの技やゴールが決まって先の道を切り詰めるときは、消える貝がらを列の枚数からも引く */
  function trimItems(from) {
    s.items = s.items.filter((i) => {
      if (i.d < from) return true;
      if (i.group) i.group.total -= 1;
      return false;
    });
  }

  // ---- 点とコンボ ----

  const scoreRate = () => s.combo.multiplier * (s.powers.double ? 2 : 1);

  function addScore(points) {
    const gained = Math.round(points * scoreRate());
    s.score += gained;
    return gained;
  }

  function addCombo() {
    const c = s.combo;
    c.count += 1;
    c.left = COMBO.window;
    const m = Math.min(COMBO.maxMultiplier, 1 + Math.floor(c.count / COMBO.step));
    if (m > c.multiplier) {
      c.multiplier = m;
      s.stats.bestMultiplier = Math.max(s.stats.bestMultiplier, m);
      emit('comboUp', { multiplier: m });
    }
  }

  function dropCombo() {
    if (s.combo.multiplier > 1) emit('comboLost');
    s.combo = { count: 0, left: 0, multiplier: 1 };
  }

  function addShells(n) {
    const exact = n * (ability === 'rich' ? 1.5 : 1) + shellPart;
    const whole = Math.floor(exact + 1e-9);
    shellPart = exact - whole;
    s.stats.shells += whole;
    s.stats.gathered += whole; // ミッションの ごほうびは入れない
    return whole;
  }

  // ---- 障害物 ----

  function removeObstacle(o, state) {
    o.state = state;
  }

  function smash(o, counted) {
    removeObstacle(o, 'smashed');
    let gained = 0;
    if (counted) {
      s.stats.smashes += 1;
      addCombo();
      gained = addScore(SCORE.smash);
    }
    emit('smashed', { id: o.id, kind: o.kind, x: o.x, d: o.d, gained });
  }

  function stomp(o) {
    removeObstacle(o, 'stomped');
    s.chain += 1;
    s.stats.stomps += 1;
    s.stats.bestChain = Math.max(s.stats.bestChain, s.chain);
    addCombo();
    const gained = addScore(SCORE.stomp * Math.min(s.chain, 5));
    bounceOff(player, o, s.obstacles, s.travel, s.speed);
    emit('stomped', { id: o.id, x: o.x, d: o.d, chain: s.chain, gained });
    learn(o.kind);
    trample(o);
  }

  /** ゴミぶくろを ふんだ。すぐ先に高い けいとだまがあれば、ちょうど そこへ はねる */
  function springOff(o) {
    removeObstacle(o, 'stomped');
    addCombo();
    const gained = addScore(SCORE.stomp);
    bounceOff(player, o, s.obstacles, s.travel, s.speed);
    const yarn = s.items.find((i) => i.kind === 'yarn' && i.d > s.travel && i.d - s.travel < s.speed * 0.8);
    if (yarn) player.lane = yarn.lane;
    aimAtYarn();
    emit('stomped', { id: o.id, x: o.x, d: o.d, chain: 1, gained });
  }

  /**
   * ふんで勝つボスや、ゴミぶくろのとき。少し早く・おそく とんでも、すぐ先の物の ちょうど上に落ちる高さで とぶ。
   * ふんで勝つボスでは、2 段目や 空中で となりへ移ったときも、飛びこえずに上へ落ちる
   */
  function aimAtFoot(again = false) {
    if (!s.boss?.hp) return;
    const stomping = s.boss.by === 'stomp';
    if (again && (!stomping || player.rollOnLand)) return;
    const foot = s.obstacles.find((o) => (o.soft || (stomping && o.kind === 'critter' && !(again && o.decoy))) && o.state === 'on' && o.lane === player.lane && o.home > s.travel);
    const t = foot ? (foot.home - s.travel) / s.speed : 0;
    if (t <= (again ? 0 : stomping ? BOSS.aimLate : BOSS.aim[0]) || t >= BOSS.aim[1]) return;
    player.vy = Math.max((PHYSICS.gravity * t) / 2 + (OBSTACLES.critter.top * 0.6 - player.y) / t, PHYSICS.fastFallVelocity);
    player.aimed = stomping; // 長押しの ふわふわで、上を通りすぎないように
  }

  /** 高い けいとだまが前にあれば、2 段目は ちょうど とどく強さで とぶ */
  function aimAtYarn() {
    if (s.boss?.by !== 'high') return;
    const yarn = s.items.find((i) => i.kind === 'yarn' && i.lane === player.lane && i.d > s.travel);
    const t = yarn ? (yarn.d - s.travel) / s.speed : 0;
    if (t > 0.08 && t < 0.8) player.vy = clamp((yarn.y - 0.5 - player.y) / t + (PHYSICS.gravity * t) / 2, PHYSICS.doubleJumpVelocity, 17);
  }

  /** 障害物を how のやり方で切りぬけた。ボスの当て方と合っていれば 1 回。横に並んだ物は、まとめて 1 回 */
  function counter(o, how) {
    const b = s.boss;
    const way = b && BOSS_WAYS[b.by];
    if (!b?.hp || way.item || way.on !== how || (way.kind && way.kind !== o.kind) || Math.abs(o.home - b.row) < 1) return;
    b.row = o.home;
    hurtBoss(b, way.daze);
  }

  /** 道に出ている ボスの体の一部を ふんだ */
  function trample(o) {
    if (o.decoy) emit('decoy', { x: o.x, d: o.d });
    else counter(o, 'stomp');
  }

  function nearMiss(o) {
    s.stats.nearMiss += 1;
    s.nearChain += 1;
    addCombo();
    const points = SCORE.nearMiss[Math.min(s.nearChain, SCORE.nearMiss.length) - 1];
    emit('nearMiss', { id: o.id, x: o.x, d: o.d, chain: s.nearChain, gained: addScore(points) });
  }

  /** その種類を切りぬけた。もう ひとことは要らない */
  function learn(kind) {
    if (s.known.includes(kind)) return;
    s.known.push(kind);
    emit('learned', { kind });
  }

  /** ぶつからずに通りすぎた */
  function gotPast(o) {
    const spec = OBSTACLES[o.kind];
    const inLane = Math.abs(o.x - player.x) < spec.halfX + PLAYER.halfX;
    if (s.phase === 'run' && (inLane || o.threatAt >= 0)) learn(o.kind);
    if (o.over) counter(o, 'jump');
    if (o.under) counter(o, 'slide');
    // 横並びのパンは、同じ列の当たり判定がすべて済んでから回避を数える
    if (s.boss?.by === 'dodge' && !s.obstacles.some((other) => other.state === 'on' && !other.passed && Math.abs(other.home - o.home) < 1)) counter(o, 'dodge');
    if (o.kind === 'flock' && inLane && player.mode === 'air' && player.y > spec.top - 0.1) {
      addCombo();
      emit('overFlock', { id: o.id, x: o.x, d: o.d, gained: addScore(SCORE.overFlock) });
      return;
    }
    // 触れる直前から横移動していたときも、よけきれたら数える。rescue で加点済みの物は除く
    if (o.threatAt < 0) return;
    // 速い面では、となりの物への衝突がこのコマのあとで確定することがある
    if (s.obstacles.some((other) => other.home === o.home && !other.passed && other.touching && !other.spared)) return;
    const late = o.enterAt - o.threatAt;
    if (late < NEAR_TIME) nearMiss(o);
    else if (late < WIDE_TIME && o.kind !== 'flock') s.nearChain = 0; // 余裕でよけたら、つながりは切れる
  }

  function hit(o) {
    if (s.boss) s.boss.row = o.home; // ぶつかった列は、よけた数に入れない
    for (const other of s.obstacles) if (other.home === o.home) other.threatAt = -1; // 同じ列でギリギリを出さない
    if (s.phase === 'tutorial') {
      // れんしゅうでは倒れない。はねかえって、もう 1 回
      smash(o, false);
      for (const other of s.obstacles) if (other.state === 'on') removeObstacle(other, 'gone');
      leaveGround(player, 7);
      Object.assign(s.tutorial, { stage: 'walk', wait: 0 });
      emit('bonked', { id: o.id });
      return;
    }
    if (s.powers.bubble) {
      delete s.powers.bubble;
      s.safe = Math.max(s.safe, 1);
      s.nearChain = 0;
      smash(o, false);
      emit('bubblePopped', { id: o.id });
      return;
    }
    if (s.charms) {
      s.charms -= 1;
      s.safe = Math.max(s.safe, 1.6);
      s.nearChain = 0;
      smash(o, false);
      emit('charmUsed', { id: o.id, left: s.charms });
      return;
    }
    s.phase = 'down';
    s.phaseTime = 0;
    s.hitBy = o.kind;
    s.nearChain = 0;
    dropCombo();
    // 見た目がめりこまないよう、物の手前へ戻す
    s.travel = Math.min(s.travel, o.d - OBSTACLES[o.kind].halfZ - PLAYER.halfZ);
    s.dist = s.travel - s.origin;
    leaveGround(player, 8.5);
    emit('hit', { id: o.id, kind: o.kind });
  }

  function touch(o, dt) {
    if (o.soft && !s.powers.fever && canStomp(player)) return springOff(o);
    if (s.powers.fever || s.safe > 0) {
      smash(o, Boolean(s.powers.fever));
      if (s.powers.fever && o.kind === 'critter') trample(o);
      else if (s.powers.fever) for (const how of ['jump', 'slide', 'dodge']) counter(o, how); // 大きいときは、ふみつぶしても数える
      return undefined;
    }
    if (OBSTACLES[o.kind].stomp && canStomp(player)) return stomp(o);
    // 横から壁にぶつかったときは、元のレーンへはじかれるだけ
    if (o.enterAt < s.time - 2 * TICK && o.touch === 0 && player.x !== LANES[player.lane] && player.fromLane !== o.lane) {
      player.lane = player.fromLane;
      s.nearChain = 0;
      dropCombo();
      emit('bumped', { x: o.x });
      return undefined;
    }
    // ぶつかった瞬間から coyote 秒のあいだは、まだ間に合う
    o.touch += dt;
    o.touching = true;
    if (o.touch > PHYSICS.coyote) hit(o);
    return undefined;
  }

  /** 触れかけている物を、いまの操作でよけたことにする */
  function rescue(action, nextLane) {
    for (const o of s.obstacles) {
      if (o.state !== 'on' || !o.touching || o.spared) continue;
      if (nextLane !== undefined) {
        // よけた先も同じ列の物でふさがっていたら、元のレーンに戻される
        const target = s.obstacles.find((other) => other.home === o.home && other.lane === nextLane && other.state === 'on' && !other.prop && !other.passed);
        if (target && crosses({ ...player, x: LANES[nextLane] }, target)) continue;
        // 横移動は切り返せるので、通りすぎたときに加点する
        o.sidestep = true;
        o.threatAt = o.enterAt;
        continue;
      }
      if (!OBSTACLES[o.kind].avoid.includes(action === 'down' ? 'slide' : 'jump')) continue;
      o.spared = true;
      o.threatAt = -1; // 通り過ぎたときにもう一度加点しない
      nearMiss(o);
    }
  }

  function updateObstacles(dt) {
    for (const o of s.obstacles) {
      if (o.state !== 'on' || o.prop) continue;
      const spec = OBSTACLES[o.kind];
      o.d = moverPosition(o, s.travel, s.speed);
      const gap = o.d - s.travel;
      const reach = spec.halfZ + PLAYER.halfZ;
      if (o.passed || gap > reach + 45) continue;
      if (o.kind === 'flock' && !o.called && gap > 0 && gap < (s.speed + o.approach) * CALL_TIME) {
        // 横に並んだ群れは、まとめて 1 回だけ
        for (const other of s.obstacles) if (other.kind === 'flock' && Math.abs(other.home - o.home) < 1) other.called = true;
        emit('flockComing', { id: o.id, x: o.x, d: o.d });
      }
      // 飛びこえて真ん中を過ぎたら、着地がかすっても当たりにしない
      const clearing = gap < 0 && player.mode === 'air' && !spec.stomp && !(o.soft && player.vy < 0) && spec.avoid.includes('jump');
      const cross = !clearing && crosses(player, o);
      if (Math.abs(gap) < reach) {
        if (o.enterAt < 0) o.enterAt = s.time;
        const inLane = Math.abs(o.x - player.x) < spec.halfX + PLAYER.halfX;
        if (inLane) {
          if (player.mode === 'air') o.over = true;
          if (player.mode === 'slide') o.under = true;
        }
        o.touching = false;
        // 横に離れたあと、同じ物の前に戻ったら当たり判定を再開する
        if (!inLane || player.lane === o.lane) o.sidestep = false;
        if (cross && !o.spared && !o.sidestep) touch(o, dt);
        else if (inLane && !cross && o.touch > 0) o.spared = true;
        if (s.phase === 'down') return;
      } else if (gap > 0) {
        if (cross) o.threatAt = s.time;
      } else {
        o.passed = true;
        if (o.touching && !o.spared) {
          hit(o); // 速すぎて coyote の前に通りぬけた
          if (s.phase === 'down') return;
        } else {
          gotPast(o);
        }
      }
    }
    s.obstacles = s.obstacles.filter((o) => o.state === 'on' && o.d > s.travel - BEHIND);
  }

  /** まだ切りぬけたことのない種類のうち、いちばん手前の 1 つ。並んでいたら、いるレーンの物 */
  function updateHint() {
    s.hint = null;
    if (s.phase !== 'run' || s.powers.fever) return;
    let best = null;
    for (const o of s.obstacles) {
      if (o.passed || o.decoy || (!o.soft && s.known.includes(o.kind))) continue;
      const gap = o.d - s.travel;
      if (gap < 0 || gap > s.speed * HINT_TIME) continue;
      const off = Math.abs(o.x - player.x);
      if (!best || gap < best.gap - 2 || (gap < best.gap + 2 && off < best.off)) best = { gap, off, o };
    }
    if (best) s.hint = { id: best.o.id, kind: best.o.soft ? 'bag' : best.o.kind };
  }

  // ---- 拾えるもの ----

  function collect(item) {
    item.state = 'taken';
    if (item.kind === 'shell') {
      const count = addShells(1);
      const gained = addScore(SCORE.shell);
      if (s.combo.count) s.combo.left = Math.max(s.combo.left, 1.4);
      item.group.taken += 1;
      emit('shell', { x: item.x, y: item.y, d: item.d, count, gained, streak: item.group.taken });
      if (item.group.taken === item.group.total && item.group.total >= LINE_MIN) {
        s.stats.lines += 1;
        addCombo();
        emit('line', { bonus: addShells(3) });
      }
      return;
    }
    if (item.kind === 'letter') {
      const index = s.letters;
      s.letters += 1;
      s.stats.letters += 1;
      addCombo();
      emit('letter', { index, letter: item.letter, story: s.telling, gained: addScore(SCORE.letter), x: item.x, y: item.y, d: item.d });
      if (s.telling) for (const i of s.items) if (i.kind === 'letter') i.state = 'gone'; // 先に並べてあった、同じ文字
      if (s.letters === LETTERS.length) {
        s.letters = 0;
        s.telling = false; // ここから先は、ボーナスの文字
        s.stats.words += 1;
        emit('word', { gained: addScore(SCORE.allLetters), shells: addShells(100) });
        startPower('fever');
      }
      return;
    }
    addCombo();
    if (item.kind === 'charm') {
      const full = s.charms >= CHARM.max;
      if (full) addShells(CHARM.shells);
      else s.charms += 1;
      emit('charm', { count: s.charms, full });
      return;
    }
    if (item.kind === 'yarn') {
      if (!s.boss?.hp) return;
      s.stats.throws += 1;
      const { throws, daze } = BOSS_WAYS[s.boss.by];
      if (!throws) {
        emit('bossToken', { x: item.x, y: item.y, d: item.d });
        s.boss.lastTokenLane = item.lane;
        hurtBoss(s.boss, daze);
        if (s.boss.hp) arrangeTokens(s.boss);
        else if (s.boss.leaving) s.items = s.items.filter((i) => i.kind !== 'yarn');
        return;
      }
      s.boss.flying.push(BOSS.fly);
      emit('yarnThrown', { x: item.x, y: item.y });
      return;
    }
    startPower(item.kind);
  }

  // ---- ボス ----

  /** 面を走りきった。ボスが前から出てきて、ここからはボスの落とす物をよける。おまもりは 2 つにもどる */
  function meetBoss() {
    s.arrive = Infinity;
    s.boss = newBoss(BOSS.enter, BOSS.greet);
    if (s.charms !== null) s.charms = Math.max(s.charms, BOSS.charms);
    if (help) giveGift(HELP);
    yarnAt = s.dist + BOSS.first;
    track = layTricks(s.dist);
    emit('bossCame', { name: stage.boss.name });
  }

  /** 何秒か先を走り、つぎに落とす物のあるレーンへ寄る。けいとだまが hp 回あたると、道をあけてくれる */
  function updateBoss(dt) {
    const b = s.boss;
    if (!b) return undefined;
    b.dizzy = Math.max(0, b.dizzy - dt);
    if (b.wait > 0 && (b.wait -= dt) <= 0 && b.hp) {
      if (stage.boss.calls[0]) emit('bossCall', { text: stage.boss.calls[0] });
    }
    if (b.leaving) {
      if (b.tricks) b.gap += (b.dizzy ? 26 : -s.speed) * dt; // 前へ ぽーんと とばされて、そこで見送る
      else b.gap += (b.dizzy ? 0 : 34) * dt;
      if (b.gap > AHEAD || b.gap < -BEHIND) s.boss = null;
      return undefined;
    }
    if (b.last) return stagger(b, dt);
    b.gap += (BOSS.lead * s.speed - b.gap) * (1 - Math.exp(-3 * dt));
    const next = s.obstacles.find((o) => o.state === 'on' && o.home - s.travel > b.gap);
    if (!b.dizzy) b.x += ((next?.x ?? 0) - b.x) * (1 - Math.exp(-6 * dt));
    b.flying = b.flying.map((left) => left - dt);
    if (b.flying[0] > 0 || !b.flying.length) return undefined;
    b.flying.shift();
    return hurtBoss(b, BOSS.dizzy);
  }

  function hurtBoss(b, dizzy) {
    const trick = trickOf(b);
    b.hp -= 1;
    b.dizzy = dizzy;
    addScore(SCORE.boss);
    emit('bossHit', { hp: b.hp, x: b.x, gap: b.gap });
    if (b.hp) {
      if (b.tricks && trickOf(b) > trick) nextTrick(b);
      return undefined;
    }
    b.flying = [];
    if (b.tricks && stage.boss.finish) {
      b.last = true;
      s.treat = s.dist; // ここからは貝がらだけ
      for (const o of s.obstacles) if (o.state === 'on') smash(o, false);
      s.obstacles = [];
      s.items = s.items.filter((i) => i.kind !== 'yarn');
      emit('bossLast', {});
    } else beatBoss(b);
    return undefined;
  }

  /** つぎの技へ。まだ落としていない物を片づけて、その先を並べ直す */
  function nextTrick(b) {
    const from = s.travel + b.gap + s.speed * 0.5;
    s.obstacles = s.obstacles.filter((o) => o.home < from);
    trimItems(from);
    const kept = Math.max(0, ...s.obstacles.map((o) => o.home)); // のこした物のすぐ うしろには、並べない
    track.rewind(Math.max(from, kept + s.speed) - s.origin);
    yarnAt = s.dist + stage.boss.every * 0.9;
    if (b.ways > 1) {
      b.by = stage.boss.ways[trickOf(b)];
      emit('bossCall', { text: stage.boss.calls[trickOf(b)] });
    }
    emit('bossTrick', { level: trickOf(b) });
  }

  /** さいごの 1 回。目を回して立ちどまるので、走りついて とべば、頭に とびのって ふんづける。のがしても、いたくない */
  function stagger(b, dt) {
    b.x += (0 - b.x) * (1 - Math.exp(-6 * dt));
    if (b.leap) { // とびのっているあいだ
      const step = Math.min(dt, b.leap);
      b.gap += ((0.4 - b.gap) * step) / b.leap;
      b.leap -= step;
      if (b.leap > 1e-6) return undefined;
      b.leap = 0;
      leaveGround(player, PHYSICS.jumpVelocity * 1.25);
      addScore(SCORE.boss);
      return beatBoss(b);
    }
    if (b.dizzy) { // うしろへ よろけて、間をあける
      b.gap += (BOSS.stagger * s.speed - b.gap) * (1 - Math.exp(-5 * dt));
      return undefined;
    }
    b.gap -= s.speed * dt;
    if (b.gap < Math.max(BOSS.stomp, s.speed * BOSS.window) && player.mode === 'air' && player.y > 0.3) {
      const y = Math.max(0, 4.4 - player.y);
      leaveGround(player, y / BOSS.leap + (PHYSICS.gravity * BOSS.leap) / 2);
      player.lane = 1;
      b.leap = BOSS.leap;
    } else if (b.gap < 0.3) {
      b.dizzy = 0.9;
      b.misses += 1;
      emit('bossMissed', {});
    }
    return undefined;
  }

  function beatBoss(b) {
    b.leaving = true;
    if (b.tricks) b.dizzy = 1;
    setGoal(Math.ceil((s.dist + 75) / 30) * 30, s.dist);
    for (const o of s.obstacles) if (o.state === 'on') smash(o, false);
    s.obstacles = [];
    trimItems(toTravel(s.goal - 3));
    s.safe = Math.max(s.safe, 1);
    emit('bossDown', {});
  }

  function startPower(kind) {
    const total = ITEMS[kind].durations[upgrades[kind] ?? 0];
    s.powers[kind] = { left: total, total };
    s.stats[kind] += 1;
    s.stats.powers += 1;
    if (kind === 'fever') player.scale = 2;
    emit('powerStarted', { kind, total });
  }

  /** 難しさによって、走りはじめと世界の変わり目にもらえる物。「とった」数には入れない */
  function giveGift(gift = difficulty.gift) {
    if (!gift || course) return;
    s.powers[gift.kind] = { left: gift.time, total: gift.time };
    emit('powerStarted', { kind: gift.kind, total: gift.time, gift: true });
  }

  function endPower(kind) {
    delete s.powers[kind];
    if (kind === 'fever') {
      player.scale = 1;
      s.safe = Math.max(s.safe, 1.1);
    }
    emit('powerEnded', { kind });
  }

  function updateItems(dt) {
    const height = playerHeight(player);
    const wide = s.powers.fever ? 1.5 : PLAYER.halfX + ITEM_RADIUS * 0.75;
    const pull = s.powers.magnet || s.powers.fever;
    for (const it of s.items) {
      const gap = it.d - s.travel;
      if (gap > MAGNET_RANGE || it.prop) continue;
      if (it.kind === 'shell' && (it.pulled || (pull && gap > -1))) {
        it.pulled = true;
        const dx = player.x - it.x;
        const dy = player.y + 0.6 - it.y;
        const step = (s.speed * 0.55 + 14) * dt;
        const len = Math.hypot(dx, dy, gap) || 1;
        it.x += (dx / len) * step;
        it.y += (dy / len) * step;
        it.d -= (gap / len) * step;
      }
      if (
        Math.abs(it.d - s.travel) < PLAYER.halfZ + ITEM_RADIUS
        && Math.abs(it.x - player.x) < wide
        && it.y > player.y - ITEM_RADIUS * 0.8
        && it.y < player.y + height + ITEM_RADIUS * 0.8
      ) collect(it);
      else if (gap < -BEHIND) it.state = 'gone';
    }
    s.items = s.items.filter((i) => i.state === 'on');
  }

  // ---- 操作 ----

  function act(action) {
    if (action === 'left' || action === 'right') {
      const next = clamp(player.lane + (action === 'left' ? -1 : 1), 0, LANES.length - 1);
      if (next === player.lane) {
        emit('edge', { dir: action === 'left' ? -1 : 1 });
        return;
      }
      rescue(action, next);
      player.fromLane = player.lane;
      player.lane = next;
      s.stats.moves += 1;
      emit('moved', { dir: action === 'left' ? -1 : 1 });
      player.aimed = false;
      if (player.mode === 'air') aimAtFoot(true);
      return;
    }
    rescue(action);
    pressVertical(player, action, ability, ev);
    if (ev.at(-1)?.type === 'jumped') aimAtFoot();
    if (ev.at(-1)?.type === 'doubleJumped') {
      aimAtYarn();
      aimAtFoot(true);
    }
  }

  // ---- れんしゅう ----

  function tutorialTick(dt) {
    const t = s.tutorial;
    const step = TUTORIAL[t.index];
    if (t.stage === 'walk') {
      t.wait += dt;
      if (t.wait > (t.index === 0 ? 1.4 : 0.9) && player.mode === 'run') {
        const lanes = step.row === 'me' ? [player.lane] : [0, 1, 2];
        for (const lane of lanes) place({ lane, x: LANES[lane], d: s.travel - s.origin + TUTORIAL_SPEED * 2.1, obstacle: step.kind });
        Object.assign(t, { stage: 'come', acted: false });
        emit('tutorialStep', { step: step.id });
      }
      return true;
    }
    const ahead = s.obstacles.filter((o) => !o.passed);
    if (t.stage === 'come' || t.stage === 'frozen') {
      if (!ahead.length) {
        // 通りすぎた。踏む回は、踏めていなければもう 1 回
        const ok = step.id !== 'stomp' || t.stomped;
        if (ok) {
          t.index += 1;
          emit('tutorialOk', { step: step.id });
          learn(step.kind);
        } else {
          emit('tutorialRetry', { step: step.id });
        }
        Object.assign(t, { stage: 'walk', wait: 0 });
        if (t.index >= TUTORIAL.length) startCourse();
        return true;
      }
      // 横いっぱいに並ぶ回は、いまいるレーンの物を見る
      const target = ahead.find((o) => crosses(player, o));
      if (t.stage === 'come' && !t.acted && target && (target.d - s.travel) / TUTORIAL_SPEED <= step.freeze && player.mode === 'run') {
        t.stage = 'frozen';
        emit('tutorialFreeze', { step: step.id });
      }
    }
    return t.stage !== 'frozen';
  }

  // ---- 進行 ----

  let gifted = -1; // どの区切りまで、おくりものを わたしたか
  function enter(phase) {
    s.phase = phase;
    s.phaseTime = 0;
    emit('phase', { phase });
    if (phase !== 'run' || gifted === s.leg) return;
    gifted = s.leg;
    giveGift(help ? HELP : difficulty.gift);
    if (stage?.bonus === 'fever') { // ゴールまで ずっと大きいまま
      startPower('fever');
      s.powers.fever = { left: 1e6, total: 1e6 };
    }
  }

  /** ゴールの門をくぐった。のこりの物を片づけて、ゆっくり止まる */
  function reachGoal() {
    s.dist = s.goal;
    for (const o of s.obstacles) o.state = 'gone';
    s.obstacles = [];
    s.items = [];
    if (s.powers.fever) endPower('fever');
    enter('goal');
  }

  /** れんしゅうを終えて、いまいる所を 0 m として走りはじめる */
  function startCourse() {
    s.stats = { ...newStats(), [s.world]: 1 };
    s.score = 0;
    s.combo = { count: 0, left: 0, multiplier: 1 };
    s.origin = s.travel - s.dist;
    enter('ready');
    emit('tutorialDone');
  }

  function targetSpeed() {
    if (s.phase === 'tutorial') return TUTORIAL_SPEED;
    if (s.phase === 'ready') return speedAt(s.dist, difficulty) * clamp(s.phaseTime / READY_TIME, s.travel > 0 ? 0.55 : 0, 1);
    if (still) return 0;
    if (s.phase === 'goal') return speedAt(s.goal, difficulty) * Math.min(1, Math.max(0, (GOAL_TIME * 0.85 - s.phaseTime) / 0.8)); // 門の看板をくぐりぬけてから、ゆるめる
    if (s.phase === 'run') return speedAt(s.dist, difficulty) * (s.powers.fever ? FEVER_BOOST : 1);
    return 0;
  }

  function tick(dt) {
    s.time += dt;
    s.phaseTime += dt;

    if (s.phase === 'tutorial') {
      const t = s.tutorial;
      const allowed = TUTORIAL[t.index].actions;
      const actions = pending;
      pending = [];
      for (const a of actions) {
        if (t.stage === 'frozen') {
          if (!allowed.includes(a)) continue;
          if (a !== 'jump' && a !== 'down' && clamp(player.lane + (a === 'left' ? -1 : 1), 0, 2) === player.lane) continue;
          Object.assign(t, { stage: 'come', acted: true });
        }
        act(a);
      }
      if (!tutorialTick(dt) || s.phase !== 'tutorial') return;
    } else if (s.phase === 'ready' || s.phase === 'run') {
      const actions = pending;
      pending = [];
      if (s.phase === 'ready' && actions.length && s.phaseTime > READY_SKIP) enter('run');
      if (!s.boss?.leap) actions.forEach(act); // 頭に飛び乗る間だけ、横移動や急降下で軌道を変えない
    } else {
      pending = [];
    }

    const target = targetSpeed();
    const ease = s.phase === 'down' ? 14 : s.phase === 'run' ? 5 : 40;
    s.speed += (target - s.speed) * (1 - Math.exp(-ease * dt));
    s.travel += s.speed * dt;
    movePlayerLane(player, dt);
    movePlayerVertical(player, dt, ability, hold && !s.boss?.leap && !player.aimed, ev);
    if (player.mode !== 'air' && player.sinceLand > PHYSICS.coyote) s.chain = 0;

    if (s.phase === 'down') {
      if (s.phaseTime >= DOWN_TIME) enter('offer');
      return;
    }
    if (s.phase === 'offer' || s.phase === 'over' || s.phase === 'cleared' || s.phase === 'rest') return;
    if (s.phase === 'goal') {
      if (s.phaseTime >= GOAL_TIME) enter(stage ? 'cleared' : 'rest');
      return;
    }

    if (s.phase === 'ready' && s.phaseTime >= READY_TIME) enter('run');
    const from = s.dist;
    if (s.phase !== 'tutorial') {
      s.dist = s.travel - s.origin;
      s.score += (s.dist - from) * SCORE.perMeter * scoreRate();
    }
    const w = worldOf(Math.min(s.dist, s.goal - 0.01)); // 区切りの門では、次へ進むまで いまの世界のまま
    if (w !== s.world) {
      s.world = w;
      s.stats.worlds = worldIndexAt(s.dist);
      s.stats[w] = 1;
      emit('worldChanged', { world: w, lap: Math.floor(s.stats.worlds / WORLDS.length) });
      giveGift();
    }
    if (s.phase === 'run') {
      s.stats.dist = Math.floor(s.dist);
      if (!s.passedBest && s.bestDist > 80 && s.dist > s.bestDist) {
        s.passedBest = true;
        emit('passedBest');
      }
      if (tierAt(s.dist, difficulty) > s.tier) {
        s.tier = tierAt(s.dist, difficulty);
        emit('faster', { tier: s.tier });
      }
      if (s.combo.count && (s.combo.left -= dt) <= 0) dropCombo();
      s.safe = Math.max(0, s.safe - dt);
      for (const kind of Object.keys(s.powers)) {
        const p = s.powers[kind];
        const was = p.left;
        p.left -= dt;
        if (was > 1.5 && p.left <= 1.5) emit('powerEnding', { kind });
        if (p.left <= 0) endPower(kind);
      }
    }
    if (s.phase !== 'tutorial' && !course) {
      while (track.cursor < Math.min(s.dist + AHEAD, courseEnd() - GOAL_CLEAR)) track.extend({ place, powers: s.powers });
    }
    if (s.phase === 'run' && legs && from < s.treat && s.dist >= s.treat) emit('treat');
    updateObstacles(dt);
    if (s.phase !== 'down') updateItems(dt);
    if (s.phase === 'run' && s.dist >= s.arrive) meetBoss();
    if (s.phase === 'run') updateBoss(dt);
    if (s.phase === 'run' && s.dist >= s.goal) reachGoal();
  }

  // 出来事から記録を数え、ミッションの達成を見る
  function tally(from, before) {
    if (before !== 'run' && before !== 'ready' && before !== 'tutorial') return;
    for (let i = from; i < ev.length; i++) {
      const e = ev[i];
      if (e.type === 'jumped' || e.type === 'doubleJumped') s.stats.jumps += 1;
      if (e.type === 'slid') s.stats.slides += 1;
      if (e.type === 'stomped' && s.phase === 'tutorial') s.tutorial.stomped = true;
    }
    // ゴールや衝突で走り終えた最後の 1 コマも、得点とミッションに含める
    if (s.phase !== 'run' && before !== 'run') return;
    s.stats.score = Math.floor(s.score);
    for (const m of s.missions) {
      const def = missionById(m.id);
      if (m.done || missionProgress(m) < def.goal) continue;
      m.done = true;
      s.stats.shells += def.reward;
      emit('missionDone', { id: m.id, reward: def.reward });
    }
  }

  function missionProgress(m) {
    const def = missionById(m.id);
    return Math.min(def.goal, (def.once ? 0 : m.base) + s.stats[def.stat]);
  }

  let hold = false;
  course?.forEach(place);

  return {
    state: s,

    /** input: { actions: ['left' | 'right' | 'jump' | 'down'], hold: ジャンプを押しつづけているか } */
    step(dt, input = {}) {
      ev = [];
      pending.push(...(input.actions ?? []));
      hold = Boolean(input.hold);
      leftover += Math.min(Math.max(dt, 0), MAX_FRAME);
      while (leftover >= TICK) {
        const from = ev.length;
        const before = s.phase;
        tick(TICK);
        tally(from, before);
        leftover -= TICK;
      }
      updateHint();
      return ev;
    },

    /** 半端に残った時間のぶんだけ先を見せるための値 (絵をなめらかにする) */
    get lead() {
      return s.phase === 'tutorial' && s.tutorial.stage === 'frozen' ? 0 : leftover;
    },

    missionProgress,

    /** 続きから走る */
    revive() {
      if (s.phase !== 'offer') return;
      const clearTo = s.travel + speedAt(s.dist, difficulty) * 2.4;
      for (const o of s.obstacles) if (o.home < clearTo) o.state = 'gone';
      s.obstacles = s.obstacles.filter((o) => o.state === 'on');
      Object.assign(player, createPlayer());
      delete s.powers.fever;
      s.safe = 3;
      s.nearChain = 0;
      s.stats.revives += 1;
      s.hitBy = null;
      enter('ready');
      s.phaseTime = READY_TIME * 0.45;
    },

    finish() {
      if (s.phase === 'offer' || s.phase === 'rest') enter('over');
    },

    /** この世界の、お話の文字を まだ見つけていないか (つぎも、同じ世界をもう一度走る) */
    get missed() {
      return s.telling && nextLetterOf(s.letters)?.world === s.world;
    },

    /** 区切りの門から、つぎの世界へ */
    next() {
      if (s.phase !== 'rest') return;
      if (this.missed) first = (first + WORLDS.length - 1) % WORLDS.length;
      s.firstWorld = first;
      s.leg += 1;
      s.origin = s.travel - s.dist;
      s.speed = 0;
      Object.assign(player, createPlayer());
      setGoal(nextBorder());
      track.skipTo(s.dist + FIRST_GAP);
      s.world = worldOf(s.dist);
      s.stats[s.world] = 1;
      s.stats.worlds = worldIndexAt(s.dist);
      dropCombo();
      enter('ready');
    },

    skipTutorial() {
      if (s.phase !== 'tutorial') return;
      s.obstacles = [];
      startCourse();
    },

    /** 開発・テスト・ムービー用 */
    debug: {
      power: (kind) => startPower(kind),
      place: (t) => place(t),
      clear: () => {
        s.obstacles = [];
        s.items = [];
      },
    },
  };
}
