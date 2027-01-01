// 人間なみの制限をかけた自動プレイヤー。コースが「避けられる」ことの証明に使う。
//
// - 決めてから手が動くまで reaction 秒かかる (その間に見えた物には反応できない)
// - 操作は 1 つずつ。次の操作まで GAP 秒あける
// - 見えるのは SIGHT m 先まで
// 甘い判定 (coyote・横からのはじかれ) には頼らず、前後に余裕 (MARGINS 秒) を足した
// きびしい当たり判定で先を読む。余裕の大きい通り方から探す。
//
// clumsy を渡すと、わざとへたになる。{ late: 手がおくれる秒数のばらつき, miss: 押しそこねる割合,
// wrong: ちがう操作をする割合, random: () => 0〜1 }。難しさの差をくらべるために使う。

import {
  createPlayer, airJumps, pressVertical, movePlayerVertical, movePlayerLane, bounceOff, crosses, moverPosition, speedAt,
} from '../src/sim.js';
import { PLAYER, OBSTACLES, COLORS, LANES } from '../src/config.js';

export const REACTION = 0.25;
export const GAP = 0.25;
const SIGHT = 75;
const HORIZON = 9; // 何手先まで読むか
const FPS = 60;
const DT = 1 / FPS;
const MARGINS = [0.13, 0.09, 0.05];

const clone = (p) => ({ ...p });

/** 1 手ぶん (GAP 秒) 進める。ぶつかったら false */
function advance(sim, action, ability, seconds, hold) {
  const p = sim.p;
  const out = [];
  if (action === 'left' || action === 'right') {
    p.fromLane = p.lane;
    p.lane = Math.min(LANES.length - 1, Math.max(0, p.lane + (action === 'left' ? -1 : 1)));
  } else if (action) {
    pressVertical(p, action, ability, out);
  }
  for (let frame = 0; frame < Math.round(seconds * FPS); frame++) {
    const speed = speedAt(sim.dist, sim.difficulty);
    sim.travel += speed * DT;
    sim.dist += speed * DT;
    movePlayerLane(p, DT);
    movePlayerVertical(p, DT, ability, hold, out);
    sim.safe -= DT;
    if (sim.safe > 0) continue;
    for (const o of sim.obstacles) {
      if (sim.stomped.includes(o.id)) continue;
      const spec = OBSTACLES[o.kind];
      const d = moverPosition(o, sim.travel, speed);
      // 上から踏むつもりのときは、実際に触れるところの高さで判断する (着地直後のおまけには頼らない)
      const stomping = (spec.stomp || o.soft) && p.mode === 'air' && p.vy < 0;
      if (Math.abs(d - sim.travel) >= spec.halfZ + PLAYER.halfZ + (stomping ? 0 : speed * sim.margin)) continue;
      // 2 段ジャンプで壁や鳥の群れを越える大技には頼らない
      const y = o.kind === 'wall' ? 0 : o.kind === 'flock' ? Math.min(p.y, 2) : p.y;
      if (!crosses({ ...p, y }, o)) continue;
      if (stomping && p.y > 0.3) {
        bounceOff(p, o, sim.obstacles, sim.travel, speed);
        sim.stomped = [...sim.stomped, o.id];
        continue;
      }
      return false;
    }
  }
  return true;
}

/** ぶつからずに済む次の 1 手を探す。見つからなければ null */
function plan(start, ability, prefer) {
  const failed = new Set();
  function search(sim, depth) {
    if (depth === HORIZON) return [];
    const p = sim.p;
    const key = `${depth}|${p.lane}|${p.mode}|${p.y.toFixed(1)}|${p.vy.toFixed(0)}|${p.slideLeft.toFixed(1)}|${p.doubled}|${sim.stomped.length}`;
    if (failed.has(key)) return null;
    const options = [null];
    if (p.lane > 0) options.push('left');
    if (p.lane < 2) options.push('right');
    if (p.mode !== 'air' || airJumps(p, ability) > 0) options.push('jump');
    options.push('down');
    if (depth === 0) options.sort((a, b) => prefer(a) - prefer(b));
    for (const action of options) {
      const next = { ...sim, p: clone(p) };
      if (!advance(next, action, ability, GAP, false)) continue;
      const rest = search(next, depth + 1);
      if (rest) return [action, ...rest];
    }
    failed.add(key);
    return null;
  }
  return search(start, 0);
}

/** 余裕の大きい順に探す */
function firstPlan(sim, ability, prefer, hasty = true) {
  for (const margin of MARGINS) {
    const path = plan({ ...sim, margin }, ability, prefer);
    if (!path) continue;
    // 人は最後の瞬間まで待たない。もうすぐ要る操作は、いまして平気なら先にする
    const soon = path[0] ? null : path.slice(1, 3).find(Boolean);
    if (!soon || !hasty) return path;
    const early = plan({ ...sim, margin }, ability, (a) => (a === soon ? 0 : a === null ? 1 : 2));
    return early[0] === soon ? early : path;
  }
  return null;
}

/**
 * 1 コマ (1/60 秒) ごとに actions(state) を呼ぶと、そのコマで押す操作が返る。
 * greedy: 何もしなくてよいときは、貝がらのあるレーンへ寄る。文字が見えたら、そちらが先
 */
export function createBot({ color = 'pink', greedy = false, reaction = REACTION, clumsy = null } = {}) {
  const ability = COLORS.find((c) => c.id === color).ability;
  const queue = []; // 決めたけれど、まだ手が動いていない操作 { at, action }
  let frame = 0;
  let nextDecision = 0;

  function decide(s, actions) {
    // いま見えている物だけを材料に、reaction 秒後にする操作を決める
    const sim = {
      p: { ...clone(s.player), scale: 1 }, travel: s.travel, dist: s.dist, difficulty: s.difficulty, stomped: [],
      margin: 0, safe: Math.max(s.safe, s.powers.fever ? s.powers.fever.left + 1 : 0),
      obstacles: s.obstacles.filter((o) => o.state === 'on' && !o.passed && o.d - s.travel < Math.min(SIGHT, s.boss && !s.boss.leaving ? s.boss.gap : SIGHT) && o.d > s.travel - 3),
    };
    for (const a of actions) advance(sim, a, ability, 0, false);
    // もう決めてあって、まだ手が動いていない操作も計算に入れる
    let now = frame;
    for (const { at, action } of queue) {
      if (!advance(sim, null, ability, (at - now) / FPS, false)) return null;
      advance(sim, action, ability, 0, false);
      now = at;
    }
    if (!advance(sim, null, ability, reaction - (now - frame) / FPS, false)) return null;
    const near = (from, to) => (i) => i.d - s.travel > from && i.d - s.travel < to;
    // ふんで勝つボスは、足のレーンへ寄って、上に落ちるように とぶ
    const foot = s.boss?.by === 'stomp' && s.boss.hp ? s.obstacles.find((o) => o.kind === 'critter' && !o.decoy && o.state === 'on' && near(3, 40)({ d: o.d })) : s.boss?.hp && s.boss.tricks ? s.obstacles.find((o) => o.soft && o.state === 'on' && near(3, 40)({ d: o.d }) && !s.obstacles.some((x) => x.state === 'on' && !x.soft && x.d > s.travel && x.d < o.d)) : null;
    if (foot && foot.lane === sim.p.lane && sim.p.mode !== 'air') {
      const t = (foot.d - sim.travel) / s.speed;
      return t > 0.35 && t < 0.9 ? 'jump' : firstPlan(sim, ability, (a) => (a === null ? 0 : 1), false)?.[0] ?? null;
    }
    // 高い けいとだまは、下まで来たら 2 回とぶ
    const high = s.boss?.by === 'high' && s.boss.hp ? s.items.find((i) => i.kind === 'yarn' && near(1, 40)(i)) : null;
    if (high && high.lane === sim.p.lane) {
      const t = (high.d - sim.travel) / s.speed;
      if (sim.p.mode === 'air' ? !sim.p.doubled && t > 0.1 && t < 0.6 : t > 0.45 && t < 0.8) return 'jump';
      if (sim.p.mode !== 'air' && t > 0.8 && t < 2) return firstPlan(sim, ability, (a) => (a === null ? 0 : 1), false)?.[0] ?? null;
    }
    const target = foot ? foot.lane : greedy ? (s.items.filter((i) => i.kind === 'letter' || i.kind === 'yarn').find(near(0, 40)) ?? s.items.find(near(6, 22)))?.lane : undefined;
    const prefer = (a) => {
      if (target === undefined || target === sim.p.lane) return a === null ? 0 : 1;
      const want = target < sim.p.lane ? 'left' : 'right';
      return a === want ? 0 : a === null ? 1 : 2;
    };
    return firstPlan(sim, ability, prefer)?.[0] ?? null;
  }

  /** 決めた操作を、手が動く時刻つきで並べる */
  function press(action) {
    let at = frame + reaction * FPS;
    if (clumsy) {
      const { late, miss, wrong, random } = clumsy;
      const spread = Math.sqrt(-2 * Math.log(1 - random())) * Math.abs(Math.cos(2 * Math.PI * random()));
      at += Math.round(spread * late * FPS);
      if (action && random() < miss) return;
      if (action && random() < wrong) action = ['jump', 'down', 'left', 'right'][Math.floor(random() * 4)];
    }
    queue.push({ at, action });
  }

  return {
    actions(s) {
      const actions = [];
      while (queue.length && queue[0].at <= frame) {
        const { action } = queue.shift();
        if (action) actions.push(action);
      }
      if (s.phase === 'run' && s.boss?.last && !s.boss.leaving) { // ふらふらのボスは、近づいたら ふんづける
        if (s.boss.gap < Math.max(7, s.speed * 0.6) && !queue.length && s.player.mode !== 'air') press('jump');
      } else if (s.phase === 'run' && frame >= nextDecision && !(clumsy && queue.length)) {
        press(decide(s, actions));
        nextDecision = frame + GAP * FPS;
      }
      frame += 1;
      return actions;
    },
  };
}

/** run を goal m まで走らせる。{ ok, dist, hitBy, counts, stats } を返す */
export function playRun(run, { goal = 3000, ...hand } = {}) {
  const bot = createBot(hand);
  const s = run.state;
  const counts = {};
  while (s.dist < goal && s.phase !== 'down' && s.phase !== 'offer' && s.time < 600) {
    for (const e of run.step(DT, { actions: bot.actions(s) })) counts[e.type] = (counts[e.type] ?? 0) + 1;
  }
  return { ok: s.dist >= goal, dist: Math.round(s.dist), hitBy: s.hitBy, seconds: s.time, counts, stats: s.stats };
}
