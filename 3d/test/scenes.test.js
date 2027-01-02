import test from 'node:test';
import assert from 'node:assert/strict';
import { createTake } from '../src/movie.js';
import { shotsOf } from '../src/scenes.js';
import { createTheater } from '../src/theater.js';
import { createWipe } from '../src/lobby.js';
import { SCENES } from '../src/story.js';
import { STAGES } from '../src/stages.js';
import { COLORS, LETTERS, WORLDS } from '../src/config.js';

const LAST = SCENES.length - 1;
const shots = (index, look) => shotsOf(SCENES[index], index, LAST, look);
const secondsOf = (index) => shots(index).reduce((sum, shot) => sum + createTake(shot, 'pink').seconds, 0);

test('長さ: はじまり 約 24 秒、思い出 約 10 秒、なまえが そろう場面 約 18 秒、おわり 約 38 秒。1 行は 3 秒から 5 秒', () => {
  assert.ok(Math.abs(secondsOf(0) - 23.5) < 1.5, `${secondsOf(0)}`);
  for (let i = 1; i < LAST; i++) assert.ok(Math.abs(secondsOf(i) - (i === LETTERS.length ? 17.5 : 10.5)) < 1, `${i} ${secondsOf(i)}`);
  assert.ok(Math.abs(secondsOf(LAST) - 37.6) < 2, `${secondsOf(LAST)}`);
  for (let i = 0; i <= LAST; i++) for (const shot of shots(i)) assert.ok(createTake(shot, 'pink').seconds >= 2.9 && createTake(shot, 'pink').seconds < 5);
});

test('どの色でも、ぶつからず、物を取らず、場面の世界のまま流れる。置いた物は最後まで残る', () => {
  for (const { id: color } of COLORS) {
    SCENES.forEach((scene, index) => {
      for (const calm of [false, true]) {
        for (const shot of shots(index, { calm })) {
          const take = createTake(shot, color);
          const { state } = take.run;
          const placed = state.items.length + state.obstacles.length;
          const from = state.travel;
          while (take.time < take.seconds) {
            const events = take.step(1 / 60);
            assert.ok(!events.some((e) => ['crash', 'shell', 'letter', 'stomp', 'powerStarted'].includes(e.type)), `${shot.id} ${events.map((e) => e.type)}`);
          }
          assert.equal(state.world, scene.world, shot.id);
          assert.equal(state.items.length + state.obstacles.length, placed, shot.id);
          if (shot.still) assert.equal(state.travel, from, shot.id);
          if (calm) assert.ok(shot.still && !shot.acts.length && JSON.stringify(shot.cam[0][1]) === JSON.stringify(shot.cam.at(-1)[1]), `${shot.id}: カメラが動く`);
        }
      }
    });
  }
});

test('最後の面を走り終えたあとの再会は、どのカットも夕暮れの海のまま', () => {
  const home = STAGES.at(-1);
  assert.deepEqual([home.world, home.dusk], ['beach', true]);
  for (const calm of [false, true]) {
    for (const shot of shots(LAST, { calm })) assert.deepEqual([shot.world, shot.dusk], [home.world, home.dusk], shot.id);
  }
});

test('飛んでいく文字は、みくちゃんの顔の前を通らず、終わりには遠くへ行く。仲間は 全部の世界から 1 人ずつ', () => {
  const scatter = shots(0).find((shot) => shot.wind);
  const take = createTake(scatter, 'pink');
  const { state } = take.run;
  while (take.time < take.seconds - 1 / 60) {
    take.step(1 / 60);
    for (const o of state.items) assert.ok(o.d < state.travel, `${o.letter} が前に来た`);
  }
  assert.equal(state.items.length, 5);
  for (const o of state.items) assert.ok(o.x > 2 && o.y > 2.5, `${o.letter} ${o.x} ${o.y}`);
  for (const shot of shots(LAST).slice(1)) assert.deepEqual(shot.things.map((t) => t.world).sort(), WORLDS.map((w) => w.id).sort());
});

function stage(list, look = {}) {
  const lines = [];
  const seen = [];
  const calls = [];
  const wipe = createWipe(() => {});
  const view = { cut() {}, enter() {}, miku: { setMood() {} } };
  const theater = createTheater({ view, react() {}, wipe, onLine: (beat, at) => lines.push([at.index, at.line]), onSeen: (i) => seen.push(i) });
  theater.play(list, { color: 'pink', calm: false, onOpen: () => calls.push('open'), onDone: () => calls.push('done'), ...look });
  const run = (seconds) => { for (let t = 0; t < seconds; t += 1 / 60) { wipe.step(1 / 60); theater.step(1 / 60); } };
  return { theater, lines, seen, calls, run };
}

test('さわらなくても、最後の行まで進んで終わる。場面はつづけて流れる', () => {
  const s = stage([1, 2]);
  s.run(26);
  assert.deepEqual(s.lines, [[1, 0], [1, 1], [1, 2], [2, 0], [2, 1], [2, 2]]);
  assert.deepEqual(s.seen, [1, 2]);
  assert.deepEqual(s.calls, ['open', 'done']);
  assert.equal(s.theater.take, null);
});

test('さわると次の行。出てすぐの連打では進まない', () => {
  const s = stage([0]);
  s.run(0.3);
  for (let i = 0; i < 9; i++) s.theater.next();
  assert.equal(s.lines.length, 1);
  s.run(0.6);
  s.theater.next();
  s.theater.next();
  assert.equal(s.lines.length, 2);
  for (let i = 0; i < SCENES[0].beats.length + 3; i++) { s.run(0.4); s.theater.next(); }
  s.run(0.5);
  assert.deepEqual(s.calls, ['open', 'done']);
  assert.deepEqual(s.seen, [0]);
});

test('とばすと、残りの場面も見たことになり、1 回だけ終わる。いつ押しても止まらない', () => {
  for (const at of [0.2, 0.6, 3, 10.45, 10.6, 10.8]) {
    const s = stage([3, 4]);
    s.run(at);
    s.theater.skip();
    s.theater.skip();
    s.run(1);
    assert.deepEqual(s.seen, [3, 4], `${at} 秒`);
    assert.deepEqual(s.calls, ['open', 'done'], `${at} 秒`);
  }
});

test('広報ちゃんは、おつかいを たのむ所と、おかえりの所にだけ出る。みくちゃんにも仲間にも重ならない', () => {
  SCENES.forEach((scene, index) => {
    for (const calm of [false, true]) {
      shots(index, { calm }).forEach((shot, n) => {
        const take = createTake(shot, 'pink');
        assert.equal(Boolean(take.owner), ['ask', 'sendoff', 'welcome', 'hug'].includes(scene.beats[n].act), shot.id);
        if (!take.owner) return;
        while (take.time < take.seconds - 1 / 30) {
          take.step(1 / 60);
          const { x, z } = take.owner;
          assert.ok(Math.hypot(x, z) > 1.1, `${shot.id}: みくちゃんに めりこむ`);
          for (const o of take.run.state.obstacles) assert.ok(Math.hypot(x - o.x, z - (o.d - take.run.state.travel)) > 1.2, `${shot.id}: 仲間に ぶつかる`);
        }
      });
    }
  });
});

test('だきしめる時は、動きをへらす設定でも、2 人がまっすぐ向かい合う', () => {
  SCENES.forEach((scene, index) => {
    for (const calm of [false, true]) {
      shots(index, { calm }).forEach((shot, n) => {
        if (scene.beats[n].act !== 'hug') return;
        const take = createTake(shot, 'pink');
        const { x, z, turn } = take.owner;
        assert.ok(Math.abs(Math.atan2(x, z) - take.yaw) < 0.01, `${shot.id}: みくちゃんが 広報ちゃんの方を向いていない`);
        assert.ok(Math.abs(Math.atan2(-x, -z) - turn) < 0.01, `${shot.id}: 広報ちゃんが みくちゃんの方を向いていない`);
      });
    }
  });
});
