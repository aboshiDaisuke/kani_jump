import { test } from 'node:test';
import assert from 'node:assert/strict';
import { SHOTS, BEAT, beatOf, cameraAt, createMovie, createTake, placeCamera } from '../src/movie.js';
import { createLobby, createWipe } from '../src/lobby.js';
import { createRun } from '../src/sim.js';
import { openSave } from '../src/save.js';
import { COLORS, LANES, OBSTACLES, CORE_WORLDS } from '../src/config.js';

const FRAME = 1 / 60;
const VIEWS = {
  縦: { width: 390, height: 844, free: { left: 0, right: 0, top: 185, bottom: 318 } },
  横: { width: 1280, height: 800, free: { left: 0, right: 0, top: 200, bottom: 170 } },
};

test('ムービー: 10〜12 カット、1 カット 1.5〜3 秒、はじめに読む世界が全部出て、小節の頭で 1 周が終わる', () => {
  assert.ok(SHOTS.length >= 10 && SHOTS.length <= 12);
  for (const s of SHOTS) assert.ok(s.beats * BEAT >= 1.5 && s.beats * BEAT <= 3, `${s.id} ${s.beats * BEAT}`);
  assert.deepEqual(new Set(SHOTS.map((s) => s.world)), new Set(CORE_WORLDS.map((w) => w.id)));
  assert.equal(beatOf(SHOTS.length) % 4, 0);
  SHOTS.forEach((s, i) => assert.notEqual(s.world, SHOTS[(i + 1) % SHOTS.length].world, `${s.id} の次も同じ世界`));
});

for (const { id: color, name } of COLORS) {
  test(`ムービー: ${name}のみくちゃんは、どのカットでも ぶつからず、つまずかない`, () => {
    for (const shot of SHOTS) for (const dt of [FRAME, 1 / 30, 0.1]) {
      const take = createTake(shot, color);
      while (!take.done) {
        for (const e of take.step(dt)) assert.ok(!['hit', 'bumped', 'bubblePopped', 'phase'].includes(e.type), `${shot.id} で ${e.type}`);
        assert.equal(take.run.state.phase, 'run');
      }
    }
  });
}

test('ムービー: カメラは かたむきすぎず (8 度まで)、壁や屋台が みくちゃんを 0.1 秒より長くかくさない', () => {
  const half = { wall: 1.05, low: 1.05, bar: 1.2, mover: 1, critter: 0.7, flock: 1.2 };
  for (const [name, frame] of Object.entries(VIEWS)) for (const shot of SHOTS) {
    const take = createTake(shot, 'pink');
    let hidden = 0;
    while (!take.done) {
      take.step(FRAME);
      const { player: p, obstacles, travel } = take.run.state;
      const c = placeCamera(cameraAt(shot, take.beat), p, frame);
      assert.ok(Math.abs(c.roll) <= (8 * Math.PI) / 180, `${shot.id} の かたむき`);
      const covered = obstacles.some((o) => {
        const z = shot.dir * (travel - o.d);
        if (z < 0.6 || z > c.z) return false;
        const k = z / c.z;
        const y = 0.9 + p.y + (c.y - 0.9 - p.y) * k;
        const { bottom, top } = OBSTACLES[o.kind];
        return Math.abs(p.x + (c.x - p.x) * k - o.x) < half[o.kind] + 0.45 * (1 - k) && y > bottom && y < top;
      });
      hidden += covered ? 1 : 0;
    }
    assert.ok(hidden * FRAME <= 0.1, `${name} ${shot.id}: ${hidden} コマかくれる`);
  }
});

/** 絵を描かない、にせものの画面でタイトルを動かす */
function lobbyFor(save) {
  const noop = () => {};
  const view = { cut: noop, enter: noop, miku: { setMood: noop } };
  const wipe = createWipe(noop);
  const calls = [];
  const lobby = createLobby({ view, react: noop, wipe, musicBeat: () => null, onPlay: (at) => calls.push(at), onMovie: noop });
  const run = (seconds) => {
    for (let t = 0; t < seconds; t += FRAME) {
      lobby.step(FRAME);
      wipe.step(FRAME);
    }
  };
  lobby.open({ color: save.data.color, calm: false, from: 0, covered: true });
  return { lobby, run, calls };
}

test('スタート: ムービーがどこまで進んでいても、まっさらな状態で始まる', () => {
  const box = new Map();
  const storage = { getItem: (k) => box.get(k) ?? null, setItem: (k, v) => box.set(k, v), removeItem: (k) => box.delete(k) };
  const save = openSave(storage);
  const before = JSON.stringify(save.data);
  const fresh = (seed) => {
    const { color, upgrades, missions, bestDist, known } = save.data;
    return createRun({ seed, color, upgrades, missions: missions.slots, bestDist, known });
  };
  const clean = JSON.stringify(fresh(7).state);
  for (const seconds of [0.5, 3, 11, 25, 60]) {
    const { lobby, run } = lobbyFor(save);
    run(seconds);
    assert.equal(lobby.mode, 'movie');
    assert.ok(lobby.take.run.state.dist > 0);
    lobby.close();
    assert.equal(lobby.take, null);
    const state = fresh(7).state;
    assert.equal(JSON.stringify(state), clean, `${seconds} 秒後`);
    assert.deepEqual([state.score, state.dist, state.stats.shells, state.letters, Object.keys(state.powers).length], [0, 0, 0, 0, 0]);
  }
  assert.equal(JSON.stringify(save.data), before, 'ミッション・きろく・おぼえた障害物は変わらない');
});

test('タイトル: さわると遊び場へ、12 秒 なにもしないとムービーへ戻る。動きをへらす設定ではムービーを流さない', () => {
  const save = openSave(undefined);
  const { lobby, run, calls } = lobbyFor(save);
  run(2);
  lobby.touch();
  assert.equal(lobby.mode, 'play');
  assert.equal(calls.length, 1);
  run(11);
  assert.equal(lobby.mode, 'play');
  run(2);
  assert.equal(lobby.mode, 'movie');
  lobby.close();
  lobby.open({ color: 'pink', calm: true });
  run(30);
  assert.equal(lobby.mode, 'play');
});

test('カットの切りかえの途中で開きなおしても、最初のカットから始まる', () => {
  const { lobby, run } = lobbyFor(openSave(undefined));
  run(SHOTS[0].beats * BEAT - 0.08); // 布が閉まりかけている
  lobby.close();
  lobby.open({ color: 'pink', calm: false, from: 0, covered: true });
  run(0.2);
  assert.equal(lobby.take.shot.id, SHOTS[0].id);
});

test('ムービーは終わらず、1 周すると最初のカットに戻る', () => {
  const movie = createMovie();
  for (let i = 0; i < SHOTS.length; i++) movie.cut();
  assert.equal(movie.index, 0);
});

test('ムービーのよけ: 動く少し前から行き先のレーンが分かり、動いたあとも同じ所を指す', () => {
  const take = createTake(SHOTS.find((s) => s.id === 'slalom'), 'pink');
  let early = 0;
  let last = take.run.state.player.lane;
  for (let i = 0; i < take.seconds * 60; i++) {
    const soon = take.laneSoon(0.13);
    if (soon !== LANES[take.run.state.player.lane]) early += 1;
    assert.ok(LANES.includes(soon));
    take.step(1 / 60);
    const { lane } = take.run.state.player;
    if (lane !== last) assert.equal(soon, LANES[lane], '行き先が当たっている');
    last = lane;
  }
  assert.ok(early >= 15, `早めに分かったコマ ${early}`); // 3 回よけるので、1 回あたり 5 コマ以上
});
