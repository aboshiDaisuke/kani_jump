import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createPlayground } from '../src/playground.js';

const FRAME = 1 / 60;
function play(pg, seconds, input = () => ({})) {
  const events = [];
  for (let t = 0; t < seconds; t += FRAME) events.push(...pg.step(FRAME, input(t)));
  return events;
}
const once = (action, hold = false) => (t) => ({ actions: t === 0 ? [action] : [], hold });

test('遊び場: 左右・ジャンプ・スライディングで動き、画面の外へは出ない', () => {
  const pg = createPlayground({ width: 1.4 });
  play(pg, 0.5, once('right'));
  assert.ok(pg.state.player.x > 1);
  play(pg, 3, () => ({ dir: 1 }));
  assert.ok(Math.abs(pg.state.player.x - 1.4) < 1e-6);
  play(pg, 0.2, once('jump'));
  assert.equal(pg.state.player.mode, 'air');
  play(pg, 1);
  play(pg, 0.1, once('down'));
  assert.equal(pg.state.player.mode, 'slide');
});

test('遊び場でも 3 色の能力が使える', () => {
  const air = (color, input) => {
    const pg = createPlayground({ color });
    let t = 0;
    do {
      pg.step(FRAME, input(t));
      t += FRAME;
    } while (pg.state.player.mode === 'air' && t < 4);
    return t;
  };
  const plain = air('yellow', once('jump'));
  assert.ok(air('pink', once('jump', true)) > plain + 0.3);
  assert.ok(air('red', (t) => ({ actions: t === 0 || Math.abs(t - 0.4) < FRAME / 2 ? ['jump'] : [] })) > plain + 0.2);
});

test('ボールはけると飛び、箱の外へ出ず、落とさず続けると数が増える', () => {
  const pg = createPlayground({ seed: 4 });
  let best = 0;
  let kicks = 0;
  for (let t = 0; t < 60; t += FRAME) {
    const ball = pg.state.balls[0];
    const p = pg.state.player;
    const under = Math.abs(ball.x - p.x) < 0.15 ? 0 : Math.sign(ball.x - p.x);
    for (const e of pg.step(FRAME, { dir: under, actions: ball.y < 2.4 && ball.vy < 0 && p.mode === 'run' ? ['jump'] : [] })) {
      if (e.type === 'kicked') { kicks += 1; best = Math.max(best, e.juggle); }
    }
    for (const b of pg.state.balls) {
      assert.ok(b.y >= b.r - 1e-6 && b.y < 9, `y ${b.y}`);
      assert.ok(Math.abs(b.x) <= pg.state.width + 1.4 && b.z > -4 && b.z < 1.6, `x ${b.x} z ${b.z}`);
    }
  }
  assert.ok(kicks > 10);
  assert.ok(best >= 3, `best ${best}`);
});

test('貝がらが飛びだし、触ると取れる', () => {
  const pg = createPlayground({ seed: 2, color: 'yellow' });
  let shells = 0;
  for (let t = 0; t < 40; t += FRAME) {
    const target = pg.state.shells[0];
    const dir = target ? Math.sign(Math.round((target.x - pg.state.player.x) * 5)) : 0;
    for (const e of pg.step(FRAME, { dir, actions: target && !dir && pg.state.player.mode === 'run' ? ['jump'] : [] })) if (e.type === 'shell') shells += e.count;
  }
  assert.ok(shells >= 6, `shells ${shells}`);
});

test('つつくと反応し、つつきすぎると目がまわって、しばらくすると治る', () => {
  const pg = createPlayground();
  const seen = [];
  for (let i = 0; i < 6; i++) {
    seen.push(pg.poke(i === 1 ? 'eyes' : 'body').reaction);
    play(pg, 0.2);
  }
  assert.deepEqual(seen, ['giggle', 'surprised', 'giggle', 'giggle', 'giggle', 'dizzy']);
  assert.ok(play(pg, 3).some((e) => e.type === 'recovered'));
  assert.equal(pg.poke('body').reaction, 'giggle');
});
