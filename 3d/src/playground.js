// タイトル画面の遊び場のルール。スタートを押す前から、みくちゃんを動かして遊べる。
// 画面にも three.js にもさわらない。step() が起きたことの一覧を返すのは sim.js と同じ。
//
// みくちゃんは z = 0 の線の上を左右に動き、ボールはその前後の浅い箱の中を転がる。

import { COLORS } from './config.js';
import { createPlayer, createRandom, movePlayerVertical, pressVertical, clamp, TICK } from './sim.js';

const WALK_SPEED = 5.2;
const DASH_SPEED = 10;
const DASH_STEP = 1.3;
const BODY = { y: 0.64, r: 0.74 };
const BALL_GRAVITY = 15;
const DEPTH = { back: -2.6, front: 0.7 };
const SHELL_LIFE = 7;
const SHELL_MAX = 3;
const POKE_WINDOW = 3.2; // この間に何度もつつくと目がまわる
const POKES_TO_DIZZY = 6;

/** at: みくちゃんの、はじめの場所 (ムービーから続けて遊べるように) */
export function createPlayground({ seed = 1, color = 'pink', width = 1.4, at = { x: 0, y: 0 } } = {}) {
  const random = createRandom(seed);
  const player = { ...createPlayer(), x: clamp(at.x, -width, width), y: at.y, mode: at.y > 0.02 ? 'air' : 'run', vx: 0 };
  const s = {
    color,
    width, // 左右に動ける幅の半分 (画面の大きさで変わる)
    player,
    targetX: player.x,
    balls: [
      { id: 'beach', r: 0.42, bounce: 0.76, drag: 0.35, kick: 1, x: -1.1, y: 2.4, z: -0.5, vx: 0.6, vy: 0, vz: 0, juggle: 0, cooldown: 0, resting: 0 },
      { id: 'yarn', r: 0.27, bounce: 0.55, drag: 0.6, kick: 1.15, x: 1.2, y: 1.6, z: -0.9, vx: -0.4, vy: 0, vz: 0, juggle: 0, cooldown: 0, resting: 0 },
    ],
    shells: [],
    pokes: [],
    dizzyLeft: 0,
    time: 0,
  };
  let nextShell = 1.2;
  let nextId = 1;
  let shellPart = 0;
  let pending = [];
  let held = { dir: 0, jump: false };
  let leftover = 0;
  let ev = [];
  const emit = (type, data) => ev.push({ type, ...data });
  const ability = () => COLORS.find((c) => c.id === s.color).ability;

  function goTo(x) {
    s.targetX = clamp(x, -s.width, s.width);
  }

  function act(action) {
    if (s.dizzyLeft > 0) return;
    if (action === 'left' || action === 'right') {
      const dir = action === 'left' ? -1 : 1;
      goTo(Math.sign(s.targetX - player.x) === dir ? s.targetX + dir * DASH_STEP : player.x + dir * DASH_STEP);
      emit('moved', { dir });
    } else {
      pressVertical(player, action, ability(), ev);
    }
  }

  function movePlayer(dt) {
    const wasX = player.x;
    if (held.dir && s.dizzyLeft <= 0) {
      player.x = clamp(player.x + held.dir * WALK_SPEED * dt, -s.width, s.width);
      s.targetX = player.x;
    } else {
      const d = clamp(s.targetX, -s.width, s.width) - player.x;
      const step = Math.min(DASH_SPEED, 1.5 + Math.abs(d) * 14) * dt;
      player.x = Math.abs(d) <= step ? player.x + d : player.x + Math.sign(d) * step;
    }
    player.vx = (player.x - wasX) / dt;
    movePlayerVertical(player, dt, ability(), held.jump, ev);
  }

  function moveBall(b, dt) {
    b.cooldown = Math.max(0, b.cooldown - dt);
    b.vy -= BALL_GRAVITY * dt;
    const air = Math.exp(-b.drag * dt * (b.y <= b.r + 0.01 ? 2.6 : 1));
    b.vx *= air;
    b.vz *= air;
    // 遠くで止まってしまったら、みくちゃんの線の上へゆっくり戻ってくる
    b.resting = Math.hypot(b.vx, b.vz) < 0.6 && b.y < b.r + 0.05 ? b.resting + dt : 0;
    if (b.resting > 0.6) {
      b.vz += Math.sign(-0.05 - b.z) * Math.min(1, Math.abs(b.z)) * 3 * dt;
      if (Math.abs(b.x) > s.width * 0.8) b.vx -= Math.sign(b.x) * 2 * dt;
    }
    b.x += b.vx * dt;
    b.y += b.vy * dt;
    b.z += b.vz * dt;
    if (b.y < b.r) {
      b.y = b.r;
      if (b.vy < -1.2) {
        if (b.vy < -2.5) emit('ballBounced', { id: b.id, speed: -b.vy });
        b.vy *= -b.bounce;
      } else {
        b.vy = 0;
      }
      if (b.juggle > 1) emit('juggleEnd', { count: b.juggle });
      b.juggle = 0;
    }
    const wall = s.width + 0.55;
    if (Math.abs(b.x) > wall) {
      b.x = Math.sign(b.x) * wall;
      b.vx *= -0.8;
    }
    if (b.z < DEPTH.back || b.z > DEPTH.front) {
      b.z = clamp(b.z, DEPTH.back, DEPTH.front);
      b.vz *= -0.7;
    }
  }

  /** みくちゃんの体 (球とみなす) に当たったボールをけり出す */
  function kick(b) {
    const flat = player.mode === 'slide' ? 0.5 : 1;
    const cy = player.y + BODY.y * flat;
    let nx = b.x - player.x;
    let ny = b.y - cy;
    let nz = b.z;
    const reach = BODY.r * (flat < 1 ? 1.1 : 1) + b.r;
    const d = Math.hypot(nx, ny, nz);
    if (d >= reach) return;
    if (d < 1e-4) { nx = 0; ny = 1; nz = 0; } else { nx /= d; ny /= d; nz /= d; }
    b.x = player.x + nx * reach;
    b.y = Math.max(b.r, cy + ny * reach);
    b.z = nz * reach;
    const into = (b.vx - player.vx) * nx + (b.vy - player.vy) * ny + b.vz * nz;
    if (into >= 0 || b.cooldown > 0) return;
    const power = (-into * 1.35 + (player.mode === 'air' ? 1.8 : 1.1)) * b.kick;
    b.vx = clamp(b.vx + nx * power, -8, 8);
    b.vy = clamp(b.vy + Math.max(ny, 0.25) * power, -8, 10.5);
    b.vz = clamp((b.vz + nz * power) * 0.45, -3.5, 3.5);
    if (ny > 0.4) b.vx = b.vx * 0.5 + (random() - 0.5) * 0.9; // 頭で受けると、だいたい真上へ
    b.cooldown = 0.12;
    if (b.y > b.r + 0.5) b.juggle += 1;
    emit('kicked', { id: b.id, power, x: b.x, y: b.y, z: b.z, juggle: b.juggle });
  }

  function moveShells(dt) {
    nextShell -= dt;
    if (nextShell <= 0 && s.shells.length < SHELL_MAX) {
      nextShell = 1.8 + random() * 2.2;
      const x = (random() * 2 - 1) * s.width;
      s.shells.push({ id: nextId++, x, y: 0.1, vy: 6.5 + random() * 4.5, floor: random() < 0.35 ? 2.1 + random() * 0.5 : 0.45, life: SHELL_LIFE });
      emit('shellPopped', { x });
    }
    for (const it of s.shells) {
      it.life -= dt;
      it.vy -= 12 * dt;
      it.y += it.vy * dt;
      if (it.vy < 0 && it.y < it.floor) {
        it.y = it.floor;
        it.vy = Math.abs(it.vy) > 2 && it.floor < 1 ? -it.vy * 0.4 : 0;
      }
      if (Math.abs(it.x - player.x) < 0.95 && Math.abs(it.y - (player.y + 0.65)) < 0.95 && it.life < SHELL_LIFE - 0.25) {
        it.life = 0;
        const exact = (ability() === 'rich' ? 1.5 : 1) + shellPart;
        const count = Math.floor(exact);
        shellPart = exact - count;
        emit('shell', { count, x: it.x, y: it.y });
      }
    }
    s.shells = s.shells.filter((it) => it.life > 0);
  }

  function tick(dt) {
    s.time += dt;
    const actions = pending;
    pending = [];
    actions.forEach(act);
    if (s.dizzyLeft > 0 && (s.dizzyLeft -= dt) <= 0) emit('recovered');
    movePlayer(dt);
    for (const b of s.balls) {
      moveBall(b, dt);
      kick(b);
    }
    moveShells(dt);
  }

  return {
    state: s,

    /** input: { actions, hold: ジャンプ長押し, dir: 押しつづけている左右 (-1 | 0 | 1) } */
    step(dt, input = {}) {
      ev = [];
      pending.push(...(input.actions ?? []));
      held = { dir: input.dir ?? 0, jump: Boolean(input.hold) };
      leftover += Math.min(Math.max(dt, 0), 0.1);
      while (leftover >= TICK) {
        tick(TICK);
        leftover -= TICK;
      }
      return ev;
    },

    /** 半端に残った時間。絵は、このぶんだけ先を見せる (動きをなめらかにする) */
    get lead() { return leftover; },

    /** 地面や空をタップ: そこへ向かって跳ねる */
    tap(x) {
      goTo(x);
      pending.push('jump');
    },

    /** みくちゃんをつつく。何度もつつくと目をまわす。part: 'eyes' | 'body' */
    poke(part) {
      if (s.dizzyLeft > 0) return { reaction: 'dizzy', count: 0 };
      s.pokes = [...s.pokes.filter((t) => s.time - t < POKE_WINDOW), s.time];
      const count = s.pokes.length;
      if (count >= POKES_TO_DIZZY) {
        s.pokes = [];
        s.dizzyLeft = 2.6;
        return { reaction: 'dizzy', count };
      }
      return { reaction: part === 'eyes' ? 'surprised' : 'giggle', count };
    },

    setColor(id) {
      s.color = id;
    },
    setWidth(w) {
      s.width = w;
      goTo(s.targetX);
    },
  };
}
