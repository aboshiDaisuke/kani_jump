import { test } from 'node:test';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';
import { createRun, difficultyOf, layoutPattern, patternsFor, distAfter, speedAt, worldAt, TUTORIAL, TICK, isDusk, seaLeft } from '../src/sim.js';
import { PATTERNS } from '../src/patterns.js';
import { COLORS, DIFFICULTIES, LANES, LETTERS, OBSTACLES, PHYSICS, SCORE, WORLDS, WORLD_LENGTH, ITEMS } from '../src/config.js';
import { nextLetterOf, startWorldOf, SCENES } from '../src/story.js';
import { stageById } from '../src/stages.js';
import { playRun } from './bot.js';

const FRAME = 1 / 60;

/** 自動で並ぶコースを消し、置いた物だけがある道で走りはじめる */
function emptyRun(options = {}) {
  const run = createRun({ seed: 1, ...options });
  const clear = () => {
    run.debug.clear();
    return run.step(TICK);
  };
  while (run.state.phase !== 'run') clear();
  run.state.obstacles = [];
  run.state.items = [];
  return run;
}

/** seconds 秒だけ進める。at: { 秒: 操作 }。並んだコースは消しつづける */
function advance(run, seconds, at = {}, { hold = false, keep = new Set(run.state.obstacles.concat(run.state.items).map((o) => o.id)) } = {}) {
  const todo = Object.entries(at).map(([t, action]) => ({ t: Number(t), action })).sort((a, b) => a.t - b.t);
  const events = [];
  for (let t = 0; t < seconds; t += FRAME) {
    const actions = [];
    while (todo.length && todo[0].t <= t + 1e-9) actions.push(todo.shift().action);
    events.push(...run.step(FRAME, { actions, hold }));
    run.state.obstacles = run.state.obstacles.filter((o) => keep.has(o.id));
    run.state.items = run.state.items.filter((o) => keep.has(o.id));
  }
  return events;
}

const types = (events) => events.map((e) => e.type);
const ahead = (run, seconds) => distAfter(run.state.dist, seconds, run.state.difficulty);
const put = (run, kind, lane, seconds) => run.debug.place({ obstacle: kind, lane, x: LANES[lane], d: ahead(run, seconds) });

test('コースは同じ種なら同じ、違う種なら違う', () => {
  const course = (seed) => {
    const run = createRun({ seed });
    run.step(0.1);
    return JSON.stringify(run.state.obstacles.map((o) => [o.kind, o.lane, o.d]));
  };
  assert.equal(course(5), course(5));
  assert.notEqual(course(5), course(6));
});

test('コマ落ちしても結果は変わらず、すりぬけない', () => {
  const crash = (dt) => {
    const run = createRun({ seed: 9 });
    while (run.state.phase !== 'offer') run.step(dt);
    return [run.state.hitBy, run.state.dist.toFixed(3), run.state.stats.shells];
  };
  assert.deepEqual(crash(1 / 144), crash(1 / 20));
  assert.deepEqual(crash(1 / 60), crash(0.2));
});

test('低い物はジャンプ、くぐる物はスライディング、壁はよけると助かり、何もしないと当たる', () => {
  const answer = { low: 'jump', bar: 'down', wall: 'left', mover: 'jump' };
  for (const [kind, action] of Object.entries(answer)) {
    const idle = emptyRun();
    put(idle, kind, 1, 1);
    assert.ok(types(advance(idle, 1.6)).includes('hit'), `${kind} は何もしないと当たる`);
    const good = emptyRun();
    put(good, kind, 1, 1);
    const events = types(advance(good, 1.6, { 0.7: action }));
    assert.ok(!events.includes('hit'), `${kind} は ${action} でよけられる`);
  }
});

test('ちびキャラは上から踏むと跳ね、つづけて踏むと点が上がる', () => {
  const run = emptyRun();
  put(run, 'critter', 1, 1);
  put(run, 'critter', 1, 1 + 0.86);
  const stomps = advance(run, 2.6, { 0.36: 'jump' }).filter((e) => e.type === 'stomped');
  assert.deepEqual(stomps.map((e) => e.chain), [1, 2]);
  assert.equal(stomps[0].gained, SCORE.stomp);
  assert.equal(stomps[1].gained, SCORE.stomp * 2);
  assert.equal(run.state.phase, 'run');
});

test('ぶつかった直後の操作は coyote のあいだだけ間に合う', () => {
  const contact = (delay) => {
    const run = emptyRun();
    put(run, 'low', 1, 1);
    const reach = OBSTACLES.low.halfZ + 0.4;
    let events = [];
    let touched = null;
    for (let i = 0; i < 240; i++) {
      const o = run.state.obstacles.find((x) => x.lane === 1 && x.kind === 'low' && x.state === 'on');
      if (touched === null && o && o.d - run.state.travel < reach) touched = i;
      const press = touched !== null && i === touched + delay;
      events.push(...run.step(TICK, { actions: press ? ['jump'] : [] }));
    }
    return types(events);
  };
  assert.ok(contact(4).includes('nearMiss'));
  assert.ok(!contact(4).includes('hit'));
  assert.ok(contact(14).includes('hit'));
});

test('横並びの案内板: ふさがったレーンへ移ってもすり抜けず、当たった列ではギリギリにならない', () => {
  const check = (id, tick, action, dodged) => {
    const stage = stageById(id);
    const run = createRun({ stage, seed: stage.seed, charms: true });
    const events = [];
    for (let i = 0; i < tick + 60; i++) events.push(...run.step(TICK, { actions: i === tick ? [action] : [] }));
    const { charms, stats } = run.state;
    const bonus = events.filter((e) => e.type === 'nearMiss').map((e) => e.gained);
    assert.deepEqual([charms, stats.nearMiss, bonus], dodged ? [1, 1, [SCORE.nearMiss[0]]] : [0, 0, []], `${stage.label} ${tick} ${action}`);
  };
  // 1-4 の最初の案内板は 3 レーン全部。接触の直前・直後とも、しゃがめば通れる
  for (const tick of [480, 500]) {
    check('g1-5', tick, 'right', false);
    check('g1-5', tick, 'left', false);
    check('g1-5', tick, 'down', true);
  }
  // 1-1 は左だけ空いている。触れかけた瞬間でも、左ならよけられる
  for (const tick of [630, 637]) {
    check('g1-1', tick, 'left', true);
    check('g1-1', tick, 'right', false);
  }
});

test('横移動: 障害物の前で切り返し、元のレーンに戻ったら当たる', () => {
  // 1-4 は接触の途中でレーンをまたぐ。1-1 と 1-2 は空いている左へよけ始めてすぐ戻る
  for (const [id, start, back] of [['g1-5', 487, 496], ['g1-5', 488, 497], ['g1-1', 637, 638], ['g1-2', 620, 622]]) {
    const stage = stageById(id);
    const run = createRun({ stage, seed: stage.seed, charms: true });
    const events = [];
    for (let i = 0; i < back + 60; i++) events.push(...run.step(TICK, { actions: i === start ? ['left'] : i === back ? ['right'] : [] }));
    assert.deepEqual([run.state.charms, run.state.stats.nearMiss], [0, 0], id);
    assert.equal(events.filter((e) => e.type === 'charmUsed').length, 1, id);
  }
});

test('着地の直前に押したジャンプは、着地と同時に出る', () => {
  const run = emptyRun();
  const air = (2 * PHYSICS.jumpVelocity) / PHYSICS.gravity;
  const events = types(advance(run, 1.2, { 0.1: 'jump', [0.1 + air - 0.1]: 'jump' }));
  assert.equal(events.filter((t) => t === 'jumped').length, 2);
  const late = types(advance(emptyRun(), 1.2, { 0.1: 'jump', [0.1 + air - 0.3]: 'jump' }));
  assert.equal(late.filter((t) => t === 'jumped').length, 1);
});

test('空中で下を押すと、すぐ落ちてそのまま すべる', () => {
  const run = emptyRun();
  const events = advance(run, 0.6, { 0.1: 'jump', 0.3: 'down' });
  assert.deepEqual(types(events), ['jumped', 'fastFell', 'landed', 'slid']);
});

test('2 段ジャンプは だれでもできる。あかだけは 3 段で、ボーナスの高さまで とどく', () => {
  const top = (color, presses) => {
    const run = emptyRun({ color });
    let y = 0;
    const events = [];
    for (let i = 0; i < 90; i++) {
      events.push(...run.step(FRAME, { actions: presses.some((t) => Math.round(t / FRAME) === i) ? ['jump'] : [] }));
      y = Math.max(y, run.state.player.y);
    }
    return { y, times: types(events).filter((t) => t === 'doubleJumped').length };
  };
  for (const color of ['pink', 'yellow']) {
    assert.ok(top(color, [0]).y < 2.7);
    assert.ok(top(color, [0, 0.36]).y > 4.2);
    assert.equal(top(color, [0, 0.36, 0.65]).times, 1);
  }
  assert.equal(top('red', [0, 0.36, 0.65]).times, 2);
  assert.ok(top('red', [0, 0.36, 0.65]).y > 5.8);
});

test('3 色の能力: ピンクは滑空、あかは 空中で多くとべる、きいろは貝がら 1.5 倍', () => {
  const airTime = (color, options) => {
    const run = emptyRun({ color });
    const events = [];
    let t = 0;
    let first = true;
    while (!types(events).includes('landed') && t < 3) {
      events.push(...run.step(FRAME, { actions: first ? ['jump'] : t > 0.3 && options.twice && !types(events).includes('doubleJumped') ? ['jump'] : [], hold: options.hold }));
      first = false;
      t += FRAME;
    }
    return t;
  };
  const plain = airTime('yellow', {});
  assert.ok(airTime('pink', { hold: true }) > plain + 0.3);
  assert.ok(airTime('red', { twice: true }) > plain + 0.2);
  assert.ok(Math.abs(airTime('yellow', { hold: true }) - plain) < 0.02);

  const shells = (color) => {
    const run = emptyRun({ color });
    const group = { total: 99, taken: 0 };
    for (let i = 0; i < 10; i++) run.debug.place({ item: 'shell', lane: 1, x: 0, y: 0.6, d: ahead(run, 0.5 + i * 0.1), group });
    advance(run, 2);
    return run.state.stats.shells;
  };
  assert.equal(shells('red'), 10);
  assert.equal(shells('yellow'), 15);
});

test('ギリギリでよけたときだけボーナスが出る', () => {
  const dodge = (before) => {
    const run = emptyRun();
    put(run, 'wall', 1, 1.2);
    const reach = OBSTACLES.wall.halfZ + 0.4;
    const contact = 1.2 - reach / speedAt(run.state.dist, run.state.difficulty);
    return types(advance(run, 1.8, { [contact - before]: 'left' }));
  };
  assert.ok(dodge(0.16).includes('nearMiss'));
  assert.ok(!dodge(0.6).includes('nearMiss'));
});

test('壁に横からぶつかっても倒れず、もとのレーンへ戻る', () => {
  const run = emptyRun();
  put(run, 'wall', 0, 1);
  const events = types(advance(run, 1.4, { 0.98: 'left' }));
  assert.ok(events.includes('bumped'));
  assert.ok(!events.includes('hit'));
  assert.equal(run.state.player.lane, 1);
});

test('あわバリアは 1 回だけ守り、にじスターは全部はじきとばす', () => {
  const run = emptyRun();
  run.debug.power('bubble');
  put(run, 'wall', 1, 1);
  put(run, 'wall', 1, 3);
  const events = types(advance(run, 3.4));
  assert.ok(events.includes('bubblePopped'));
  assert.ok(events.includes('hit'));

  const giant = emptyRun();
  giant.debug.power('fever');
  for (const lane of [0, 1, 2]) put(giant, 'wall', lane, 1);
  const smashed = types(advance(giant, 1.6)).filter((t) => t === 'smashed').length;
  assert.equal(giant.state.phase, 'run');
  assert.ok(smashed >= 1);
});

test('パワーアップの長さは強化レベルで伸びる', () => {
  const run = emptyRun({ upgrades: { magnet: 2 } });
  run.debug.power('magnet');
  assert.equal(run.state.powers.magnet.total, ITEMS.magnet.durations[2]);
});

test('じしゃくは、となりのレーンの貝がらも集める', () => {
  const collect = (magnet) => {
    const run = emptyRun();
    if (magnet) run.debug.power('magnet');
    const group = { total: 99, taken: 0 };
    for (let i = 0; i < 5; i++) run.debug.place({ item: 'shell', lane: 0, x: LANES[0], y: 0.6, d: ahead(run, 0.8 + i * 0.15), group });
    advance(run, 2.2);
    return run.state.stats.shells;
  };
  assert.equal(collect(false), 0);
  assert.equal(collect(true), 5);
});

test('文字を 5 つそろえると、大きなごほうびと にじスター', () => {
  const run = emptyRun();
  LETTERS.forEach((letter, i) => run.debug.place({ item: 'letter', letter, lane: 1, x: 0, y: 0.75, d: ahead(run, 0.6 + i * 0.3) }));
  const events = advance(run, 2.4);
  assert.deepEqual(events.filter((e) => e.type === 'letter').map((e) => e.letter), LETTERS);
  assert.equal(events.find((e) => e.type === 'word').shells, 100);
  assert.ok(run.state.powers.fever);
  assert.equal(run.state.stats.words, 1);
});

test('コースに出る文字は、いつも「つぎに集める文字」', () => {
  const run = createRun({ seed: 12, color: 'yellow' });
  const shown = [];
  const step = run.step;
  run.step = (dt, input) => {
    const events = step(dt, input);
    for (const it of run.state.items) if (it.kind === 'letter') shown.push([it.letter, LETTERS[run.state.letters % 5]]);
    return events;
  };
  playRun(run, { color: 'yellow', goal: 1200, greedy: true });
  assert.ok(shown.length > 100);
  for (const [letter, next] of shown) assert.equal(letter, next);
});

test('アイテムが全部効いている間でも、知らない物は出てこない', () => {
  for (let seed = 0; seed < 20; seed++) {
    const run = createRun({ seed });
    const seen = new Set();
    for (let t = 0; t < 30 && run.state.phase !== 'offer'; t += 0.1) {
      if (run.state.phase === 'run') for (const kind of ['magnet', 'bubble', 'double', 'fever']) run.debug.power(kind);
      run.step(0.1);
      for (const i of run.state.items) seen.add(i.kind);
    }
    for (const kind of seen) assert.ok(ITEMS[kind], `seed ${seed}: ${kind}`);
  }
});

test('ミッションは途中で達成でき、ごほうびは 1 回だけ', () => {
  const run = emptyRun({ missions: [{ id: 'jump20', progress: 18 }] });
  const events = advance(run, 5, { 0.1: 'jump', 1.2: 'jump', 2.4: 'jump', 3.6: 'jump' });
  assert.equal(events.filter((e) => e.type === 'missionDone').length, 1);
  assert.equal(run.state.stats.shells, 50);
});

test('ゴールと同時のジャンプもミッションに数え、ごほうびは 1 回だけ', () => {
  const stage = stageById('bonus-gotanda');
  const run = createRun({ stage, seed: stage.seed, missions: [{ id: 'jump20', progress: 19 }] });
  const s = run.state;
  while (s.time < 60 && s.dist + s.speed * TICK < stage.length) run.step(TICK);
  const events = run.step(TICK, { actions: ['jump'] });
  assert.equal(s.phase, 'goal');
  assert.ok(types(events).includes('jumped'));
  while (s.phase === 'goal') events.push(...run.step(FRAME));
  assert.deepEqual(events.filter((e) => e.type === 'missionDone').map((e) => e.id), ['jump20']);
  assert.equal(s.stats.shells, s.stats.gathered + 50);
  assert.equal(s.stats.score, Math.floor(s.score));
});

test('倒れる瞬間に 5000 点になっても得点とミッションの達成を記録する', () => {
  const run = emptyRun({ missions: [{ id: 'score5000', progress: 0 }] });
  const s = run.state;
  put(run, 'wall', 1, 1);
  while (s.time < 4 && s.obstacles[0].touch + TICK <= PHYSICS.coyote) run.step(TICK);
  s.score = 4999.99;
  const events = run.step(TICK);
  assert.equal(s.phase, 'down');
  assert.equal(s.stats.score, 5000);
  assert.deepEqual(events.filter((e) => e.type === 'missionDone').map((e) => e.id), ['score5000']);
  assert.equal(s.stats.shells, s.stats.gathered + 150);
});

test('貝がらを集めるミッションには、別のミッションのごほうびを数えない', () => {
  for (const [id, progress] of [['shell50', 0], ['shell300', 250], ['shell200', 0]]) {
    const run = emptyRun({ missions: [{ id: 'jump20', progress: 19 }, { id, progress }] });
    run.debug.place({ item: 'shell', lane: 1, x: 0, y: 0.6, d: ahead(run, 0.5), group: { total: 1, taken: 0 } });
    const events = advance(run, 2, { 1: 'jump' });
    assert.deepEqual(events.filter((e) => e.type === 'missionDone').map((e) => e.id), ['jump20']);
    assert.equal(run.state.stats.shells, 51);
    assert.equal(run.missionProgress(run.state.missions[1]), progress + 1);
  }
});

test('続きから遊ぶと、少しのあいだ無敵で走りだす', () => {
  const run = emptyRun();
  put(run, 'wall', 1, 0.6);
  advance(run, 3);
  assert.equal(run.state.phase, 'offer');
  const { dist, score } = run.state;
  run.revive();
  put(run, 'wall', 1, 1.6);
  const events = types(advance(run, 2.2));
  assert.ok(!events.includes('hit'));
  assert.equal(run.state.phase, 'run');
  assert.ok(run.state.dist > dist && run.state.score >= score);
});

test('世界は WORLD_LENGTH ごとに順番に変わり、最後まで行くと最初に戻る', () => {
  assert.deepEqual(WORLDS.concat(WORLDS[0]).map((_, i) => worldAt(i * WORLD_LENGTH + 1)), [...WORLDS, WORLDS[0]].map((w) => w.id));
  const run = createRun({ seed: 2, color: 'yellow', startDist: WORLD_LENGTH - 5 });
  const events = [];
  while (run.state.dist < WORLD_LENGTH + 2) events.push(...run.step(FRAME));
  assert.equal(events.find((e) => e.type === 'worldChanged').world, WORLDS[1].id);
});

test('れんしゅう: 止まって待ち、正しい操作で進む。何をしても倒れない', () => {
  // どちらへよけても、同じように毎回止まって待つ
  for (const side of ['left', 'right']) {
    const run = createRun({ seed: 1, tutorial: true });
    const steps = [];
    const freezes = [];
    let guard = 0;
    while (run.state.phase === 'tutorial' && guard++ < 6000) {
      const frozen = run.state.tutorial.stage === 'frozen';
      const step = TUTORIAL[run.state.tutorial.index];
      for (const e of run.step(FRAME, { actions: frozen ? [step.id === 'move' ? side : step.actions[0]] : [] })) {
        if (e.type === 'tutorialOk') steps.push(e.step);
        if (e.type === 'tutorialFreeze') freezes.push(e.step);
      }
    }
    assert.deepEqual(steps, TUTORIAL.map((t) => t.id), side);
    assert.deepEqual(freezes, TUTORIAL.map((t) => t.id), side);
    assert.deepEqual(run.state.known, TUTORIAL.map((t) => t.kind), 'れんしゅうで覚えた物に、ひとことは出さない');
    assert.equal(run.state.phase, 'ready');
    assert.equal(run.state.stats.jumps, 0);
    assert.equal(run.state.score, 0);
  }

  const wild = createRun({ seed: 1, tutorial: true });
  const seen = new Set();
  for (let i = 0; i < 60 * 60; i++) {
    for (const e of wild.step(FRAME, { actions: i % 17 === 0 ? [['jump', 'down', 'left', 'right'][(i / 17) % 4]] : [] })) seen.add(e.type);
    if (wild.state.phase !== 'tutorial') break;
  }
  assert.ok(!seen.has('hit'));

  // ステージの れんしゅうでも、長くかかって面の長さを こえても、ボーナスの面でも、物が出つづける
  for (const id of ['g1-1', 'bonus-gotanda']) {
    const stage = stageById(id);
    const slow = createRun({ seed: stage.seed, tutorial: true, stage });
    let steps = 0;
    for (let i = 0; i < 60 * 60; i++) { // 何もしないで、走りつづける
      for (const e of slow.step(FRAME, { actions: slow.state.tutorial.stage === 'frozen' ? ['jump', 'jump'] : [] })) {
        if (e.type !== 'tutorialStep') continue;
        steps += 1;
        assert.ok(slow.state.obstacles.some((o) => o.state === 'on' && !o.passed), `${id}: ${Math.round(slow.state.travel)}m で、れんしゅうの物が出ない`);
      }
      if (slow.state.tutorial.stage === 'frozen' && TUTORIAL[slow.state.tutorial.index].id !== 'jump') slow.step(FRAME, { actions: [TUTORIAL[slow.state.tutorial.index].actions[0], 'jump'] });
      if (TUTORIAL[slow.state.tutorial.index]?.id === 'stomp' && slow.state.player.mode === 'air' && slow.state.player.vy < 4) slow.step(FRAME, { actions: ['jump'] }); // 2 段ジャンプで、とびこしてしまう
    }
    assert.ok(steps > 12, id);
  }

  const skipped = createRun({ seed: 1, tutorial: true });
  skipped.step(1);
  skipped.skipTutorial();
  assert.equal(skipped.state.phase, 'ready');
});

test('鳥の群れ: 立っていても すべっていても平気。跳ぶと当たる', () => {
  for (const startDist of [600, 3000]) {
    for (const action of [null, 'down']) {
      const calm = emptyRun({ startDist });
      put(calm, 'flock', 1, 1);
      const events = types(advance(calm, 1.6, action ? { 0.8: action } : {}));
      assert.ok(!events.includes('hit') && !events.includes('nearMiss'), `${startDist} ${action}`);
      assert.equal(events.filter((e) => e === 'flockComing').length, 1);
    }
    // ふつうのジャンプでは、いちばん高い所でも越えられない
    for (const color of ['pink', 'yellow', 'red']) {
      for (const before of [0.25, 0.38, 0.5]) {
        const jumper = emptyRun({ startDist, color });
        put(jumper, 'flock', 1, 1);
        assert.ok(types(advance(jumper, 1.6, { [1 - before]: 'jump' })).includes('hit'), `${startDist} ${color} ${before}`);
      }
    }
  }
  const safe = emptyRun();
  safe.debug.power('bubble');
  put(safe, 'flock', 1, 1);
  const popped = types(advance(safe, 1.6, { 0.62: 'jump' }));
  assert.ok(popped.includes('bubblePopped') && !popped.includes('hit'));
  const giant = emptyRun();
  giant.debug.power('fever');
  put(giant, 'flock', 1, 1);
  assert.ok(types(advance(giant, 1.6)).includes('smashed'));
});

test('鳥の群れ: 2 段ジャンプが ぴったり決まると、上を越えてボーナス', () => {
  const tryAt = (first, second, color) => {
    const run = emptyRun({ startDist: 700, color });
    put(run, 'flock', 1, 1);
    return types(advance(run, 1.8, { [1 - first]: 'jump', [1 - first + second]: 'jump' }));
  };
  const wins = [];
  for (let first = 0.5; first <= 0.9; first += 0.02) {
    const events = tryAt(first, 0.38, 'yellow');
    if (events.includes('overFlock')) {
      assert.ok(!events.includes('hit'));
      wins.push(first);
    }
    assert.ok(!tryAt(first, 9, 'yellow').includes('overFlock')); // 1 回だけでは越えられない
  }
  assert.ok(wins.length >= 2 && wins.length <= 8, `決まる幅: ${wins.map((w) => w.toFixed(2))}`);
});

test('跳ぶしかない物のあとの群れは、着地してから来る', () => {
  const jumpOnly = (row) => [...row].every((c) => 'LlMmCc'.includes(c));
  for (const pattern of PATTERNS) {
    const beat = pattern.rigid ? 0.285 : 0.3 * 0.92;
    pattern.rows.forEach((row, i) => {
      if (!/f/i.test(row)) return;
      assert.ok(i >= 1 || row.includes('l'), `${pattern.id}: 部品のはじめに群れを置かない`);
      pattern.rows.slice(0, i).forEach((before, j) => {
        if (jumpOnly(before)) assert.ok((i - j) * beat > 1, `${pattern.id}: ${j} → ${i}`);
      });
    });
  }
  // いちばん遅く跳んでも (coyote ぎりぎりでも) 当たらない
  for (const startDist of [600, 3200]) {
    const run = emptyRun({ startDist, color: 'yellow' });
    put(run, 'low', 1, 1);
    put(run, 'flock', 1, 1 + 4 * 0.3 * 0.92);
    const contact = 1 - (OBSTACLES.low.halfZ + 0.4) / speedAt(startDist, difficultyOf('normal'));
    const events = types(advance(run, 3, { [contact + 0.015]: 'jump' }));
    assert.ok(events.includes('nearMiss') && !events.includes('hit'), `${startDist}`);
  }
});

test('ギリギリをつづけると 25 → 50 → 75 → 100 と上がり、群れをやりすごしても切れない', () => {
  const run = emptyRun();
  const gained = [];
  const late = (gap) => {
    // 壁を、当たる gap 秒前によける
    const lane = run.state.player.lane;
    put(run, 'wall', lane, 1.1);
    const contact = 1.1 - (OBSTACLES.wall.halfZ + 0.4) / speedAt(run.state.dist, run.state.difficulty);
    for (const e of advance(run, 1.6, { [contact - gap]: lane === 1 ? 'left' : 'right' })) if (e.type === 'nearMiss') gained.push([e.chain, e.gained / run.state.combo.multiplier]);
  };
  late(0.14);
  late(0.14);
  put(run, 'flock', run.state.player.lane, 0.8);
  assert.ok(!types(advance(run, 1.2)).includes('hit'));
  late(0.14);
  late(0.14);
  assert.deepEqual(gained.slice(0, 4), SCORE.nearMiss.map((points, i) => [i + 1, points]));
  late(0.4); // 余裕でよけると、つながりは切れる
  assert.equal(run.state.nearChain, 0);
});

test('はじめての障害物には ひとことが出て、1 回切りぬけたら もう出ない', () => {
  const run = emptyRun({ known: ['low'] });
  put(run, 'low', 1, 1);
  advance(run, 0.3);
  assert.equal(run.state.hint, null);
  run.debug.clear();
  put(run, 'flock', 0, 1.4);
  put(run, 'flock', 1, 1.4);
  advance(run, 0.3);
  assert.equal(run.state.hint.kind, 'flock');
  assert.equal(run.state.obstacles.find((o) => o.id === run.state.hint.id).lane, 1, 'いるレーンの上に出る');
  const events = advance(run, 1.6);
  assert.deepEqual(events.filter((e) => e.type === 'learned').map((e) => e.kind), ['flock']);
  put(run, 'flock', 1, 1.2);
  advance(run, 0.2);
  assert.equal(run.state.hint, null);
  // ぶつかったときは、覚えたことにしない
  const crash = emptyRun();
  put(crash, 'wall', 1, 1);
  assert.ok(!types(advance(crash, 1.6)).includes('learned'));
});

test('迫ってくる物は、ほかの障害物の中を通らない', () => {
  for (let seed = 1; seed <= 60; seed++) {
    const run = createRun({ seed, color: 'yellow' });
    const all = new Map();
    const step = run.step;
    run.step = (dt, input) => {
      const events = step(dt, input);
      for (const o of run.state.obstacles) if (!all.has(o.id)) all.set(o.id, { kind: o.kind, lane: o.lane, home: o.home });
      return events;
    };
    playRun(run, { color: 'yellow', goal: 2600 });
    const list = [...all.values()];
    for (const m of list.filter((o) => OBSTACLES[o.kind].approach)) {
      const until = m.home + OBSTACLES[m.kind].approach * 2.4;
      // 鳥の群れは高い所を飛ぶので、背の低い物の上は通ってよい
      const inTheWay = (o) => (m.kind === 'mover' ? o.kind !== 'mover' : OBSTACLES[o.kind].top > OBSTACLES.flock.bottom && o.kind !== 'flock');
      const blocked = list.find((o) => o !== m && o.lane === m.lane && inTheWay(o) && o.home > m.home && o.home - OBSTACLES[o.kind].halfZ < until);
      assert.equal(blocked, undefined, `seed ${seed}: ${JSON.stringify([m, blocked])}`);
    }
  }
});

test('部品表: 25 種類以上あり、横一列が壁だけでふさがることはない', () => {
  assert.ok(PATTERNS.length >= 25);
  assert.equal(new Set(PATTERNS.map((p) => p.id)).size, PATTERNS.length);
  for (const p of PATTERNS) {
    for (const row of p.rows) assert.notEqual(row, 'WWW', p.id);
    for (const th of layoutPattern(p).things) assert.ok(th.y === undefined || (th.y > 0.2 && th.y < 5), p.id);
  }
});

test('かんたん: 鳥の群れは出ず、どの部品にも はじめから終わりまで あいているレーンがある', () => {
  const [easy] = DIFFICULTIES;
  for (const { pattern } of patternsFor(easy)) {
    const cols = [0, 1, 2].map((lane) => pattern.rows.map((row) => row[lane]).join(''));
    assert.ok(!cols.join('').match(/[Ff]/), pattern.id);
    if (pattern.rest || pattern.id === 'chain3') continue; // ちびキャラだけの部品は、よけても踏んでもよい
    assert.ok(cols.some((col) => !/[LlBbWMmCc]/.test(col)), pattern.id);
  }
  assert.ok(patternsFor(easy).filter(({ pattern }) => !pattern.rest).length >= 12);
});

test('むずかしい: はじめから群れと迫ってくる物が出る。ふつう には むずかしい だけの部品が まざらない', () => {
  const [, normal, hard] = DIFFICULTIES;
  assert.ok(patternsFor(normal).every(({ pattern }) => pattern.tier !== undefined));
  const early = new Set();
  for (let seed = 1; seed <= 30; seed++) {
    const run = createRun({ seed, mode: 'hard' });
    run.state.safe = 1e9;
    while (run.state.dist < 200) {
      run.step(FRAME);
      for (const o of run.state.obstacles) early.add(o.kind);
    }
  }
  assert.ok(early.has('flock') && early.has('mover'));
  assert.ok(patternsFor(hard).length > patternsFor(normal).length);
});

/** その難しさで、いちばんおそい時・いちばん速い時の { 距離, 拍の長さ } */
const paces = (d, tier) => [d.tierStart[tier] + 60, Math.max(d.ramp, (d.maxSpeed - d.startSpeed) / d.speedPerMeter) + 200]
  .map((dist) => ({ dist, tempo: d.tempo[0] + (d.tempo[1] - d.tempo[0]) * Math.min(1, dist / d.ramp) }));

/** いちばん人間に近い条件。むずかしい でも 0.35 秒、かんたん は 0.6 秒かかっても間に合うこと */
const HUMAN = { easy: 0.6, normal: 0.35, hard: 0.35 };

for (const difficulty of DIFFICULTIES) {
  const { id: mode, name } = difficulty;
  test(`${name}: どの部品も、どのレーンから入っても、おそい時も最高速でも、どの色でも避けられる (反応 ${HUMAN[mode]} 秒)`, () => {
    const failed = [];
    for (const { pattern, tier } of patternsFor(difficulty)) {
      for (const lane of [0, 1, 2]) {
        for (const { dist: startDist, tempo } of paces(difficulty, tier)) {
          for (const mirror of [false, true]) {
            for (const { id: color } of COLORS) {
              const run = createRun({ seed: 1, color, startDist, mode });
              const step = run.step;
              let started = false;
              run.step = (dt, input) => {
                if (!started && run.state.phase === 'run') {
                  started = true;
                  run.debug.clear();
                  delete run.state.powers.bubble;
                  Object.assign(run.state.player, { lane, x: LANES[lane] });
                  const { things } = layoutPattern(pattern, { mirror, tempo });
                  for (const th of things) if (th.kind) run.debug.place({ obstacle: th.kind, lane: th.lane, x: LANES[th.lane], d: ahead(run, 1.5 + th.t) });
                  run.state.keep = new Set(run.state.obstacles.map((o) => o.id));
                }
                const events = step(dt, input);
                const { keep } = run.state;
                run.state.obstacles = keep ? run.state.obstacles.filter((o) => keep.has(o.id)) : [];
                run.state.items = [];
                return events;
              };
              const goal = distAfter(startDist, 9, difficulty) + 60;
              const result = playRun(run, { color, goal, reaction: HUMAN[mode] });
              if (!result.ok) failed.push(`${pattern.id} ${color} lane=${lane} from=${startDist} mirror=${mirror}: ${result.hitBy}`);
            }
          }
        }
      }
    }
    assert.deepEqual(failed, []);
  });

  for (const { id: color, name: colorName } of COLORS) {
    test(`${name}: 自動プレイヤー (反応 ${HUMAN[mode]} 秒・1 操作ずつ) が ${colorName} で 40 コース全部を 4000 m 走りきる`, () => {
      const failed = [];
      for (let seed = 1; seed <= 40; seed++) {
        const run = createRun({ seed, color, mode });
        const r = playRun(run, { color, reaction: HUMAN[mode], goal: 4000 });
        if (!r.ok || r.counts.bubblePopped) failed.push(`${seed}: ${r.dist}m ${r.hitBy}`);
      }
      assert.deepEqual(failed, []);
    });
  }
}

test('ふつう のコースは、難しさを選べるようになる前と 1 つもちがわない', () => {
  // 何もせず 3000 m 走ったときに並ぶ物ぜんぶ (種類・レーン・場所・高さ) と、かかった時間の要約
  const before = {
    1: '2c76fc266877c688 749', 2: '939720f9788211c1 760', 3: '43e8ffe1c01a9c9a 758',
    7: '7d82f3cfd5e3ca67 732', 42: '94cbe49e8e8dccd9 734', 2026: 'b785de6a18be1463 771',
  };
  for (const [seed, digest] of Object.entries(before)) {
    const run = createRun({ seed: Number(seed) });
    const hash = createHash('sha256');
    const seen = new Set();
    run.state.safe = 1e9;
    while (run.state.dist < 3000) {
      run.step(FRAME);
      for (const t of [...run.state.obstacles, ...run.state.items]) {
        if (seen.has(t.id)) continue;
        seen.add(t.id);
        hash.update(`${t.kind}${t.letter ?? ''} ${t.lane} ${(t.home ?? t.d).toFixed(3)} ${(t.y ?? 0).toFixed(3)}\n`);
      }
    }
    assert.equal(`${hash.update(run.state.time.toFixed(3)).digest('hex').slice(0, 16)} ${seen.size}`, digest, `種 ${seed}`);
  }
});

test('かんたん: 走りはじめと、つぎの世界に入るたびに まもりのあわ をもらう。「とった」数には入らない', () => {
  const run = emptyRun({ mode: 'easy' });
  assert.ok(run.state.powers.bubble);
  run.state.dist = run.state.travel = WORLD_LENGTH - 5;
  delete run.state.powers.bubble;
  const events = advance(run, 1.5);
  assert.ok(events.some((e) => e.type === 'powerStarted' && e.gift));
  assert.ok(run.state.powers.bubble);
  assert.equal(run.state.stats.powers, emptyRun().state.stats.powers);
  assert.equal(emptyRun().state.powers.bubble, undefined);
});

test('1 コマで進む長さは、いちばん うすい障害物より短い (最高速でも、すりぬけない)', () => {
  const thinnest = Math.min(...Object.values(OBSTACLES).map((o) => o.halfZ)) * 2;
  for (const { maxSpeed } of DIFFICULTIES) assert.ok((maxSpeed * 1.22 + 7) * TICK < thinnest, `${maxSpeed}`);
});

// ---------------------------------------------------------------------------
// お話の文字
// ---------------------------------------------------------------------------

test('お話: つぎの文字のある世界から始まり、入って 110 m あたりに、地面の高さで出る。取るまで 100 m ごとに出なおす', () => {
  for (const { id: mode } of DIFFICULTIES) {
    for (let found = 0; found < LETTERS.length; found++) {
      for (let seed = 1; seed <= 12; seed++) {
        const run = createRun({ seed, found, mode, at: WORLDS.length - 1 });
        const want = nextLetterOf(found);
        assert.equal(run.state.world, want.world);
        assert.equal(run.state.letters, found);
        const seen = new Map();
        run.state.safe = 1e9;
        while (run.state.dist < WORLD_LENGTH * 2) {
          run.step(FRAME);
          for (const i of run.state.items) {
            if (i.kind !== 'letter') continue;
            i.x = 99; // だれも取らない
            seen.set(i.id, { d: i.d - run.state.travel + run.state.dist, letter: i.letter, y: i.y });
          }
        }
        const list = [...seen.values()];
        assert.ok(list.every((i) => i.letter === want.letter && i.y < 1 && i.d < WORLD_LENGTH), `${mode} ${found} ${seed}`);
        assert.ok(list[0].d >= 110 && list[0].d < 185, `${mode} ${found} 種 ${seed}: はじめの文字が ${list[0].d.toFixed(0)}m`);
        assert.ok(list.length >= 2, `${mode} ${found} 種 ${seed}: ${list.length} 回だけ`);
      }
    }
  }
});

test('お話: 1 回のプレイで、いくつでも見つけられる。5 つそろうと「みくちゃん」が完成し、あとはボーナスの文字にもどる', () => {
  const run = createRun({ seed: 5, found: 0 });
  run.state.safe = 1e9;
  const got = [];
  const words = [];
  while (run.state.dist < WORLD_LENGTH * (WORLDS.length + 1)) {
    for (const i of run.state.items) if (i.kind === 'letter' && i.d - run.state.travel < 3) Object.assign(i, { x: run.state.player.x, y: 0.6 });
    for (const e of run.step(FRAME)) {
      if (e.type === 'letter') got.push([e.index, e.letter, e.story, run.state.world]);
      if (e.type === 'word') words.push(got.length);
    }
  }
  assert.deepEqual(got.slice(0, 5), LETTERS.map((letter, i) => [i, letter, true, SCENES[i + 1].world]));
  assert.equal(words[0], 5);
  assert.ok(got.length > 6 && got.slice(5).every(([, , story]) => !story));
  assert.equal(got[5][0], 0);
});

test('お話: 世界の順番は 始まった所からつづき、「〜につく」は その世界にいること', () => {
  const missions = [{ id: 'town', progress: 0 }, { id: 'snow', progress: 0 }];
  const run = createRun({ seed: 2, found: 1, missions });
  run.state.safe = 1e9;
  const done = [];
  const worlds = [run.state.world];
  while (run.state.dist < WORLD_LENGTH * 5 + 20) {
    for (const e of run.step(FRAME)) {
      if (e.type === 'missionDone') done.push([e.id, Math.round(run.state.dist / WORLD_LENGTH)]);
      if (e.type === 'worldChanged') worlds.push(e.world);
    }
  }
  assert.deepEqual(worlds, ['town', 'kyoto', 'festival', 'snow', 'paris', 'newyork']);
  assert.deepEqual(done, [['town', 0], ['snow', 3]]);
  assert.equal(startWorldOf(5), 0);
  assert.equal(createRun({ seed: 2, found: 5 }).state.telling, false);
  assert.equal(createRun({ seed: 2 }).state.telling, false);
});

for (const { id: color, name } of COLORS) {
  test(`お話: 自動プレイヤーが ${name} で、どの世界から始めても、どの難しさでも つぎの文字を取れる`, () => {
    const failed = [];
    for (const { id: mode } of DIFFICULTIES) {
      for (let found = 0; found < LETTERS.length; found++) {
        for (let seed = 1; seed <= 20; seed++) {
          const run = createRun({ seed, color, mode, found, at: WORLDS.length - 1 });
          const r = playRun(run, { color, greedy: true, reaction: HUMAN[mode], goal: WORLD_LENGTH - 10 });
          if (!r.ok || run.state.stats.letters < 1) failed.push(`${mode} ${found} 種 ${seed}: ${r.dist}m ${r.hitBy} ${run.state.stats.letters}`);
        }
      }
    }
    assert.deepEqual(failed, []);
  });
}

test('世界: 1 周目は昼、2 周目は夕暮れ、3 周目でまた昼にもどる', () => {
  const lap = WORLD_LENGTH * WORLDS.length;
  assert.deepEqual([0, lap - 1, lap, lap * 2 - 1, lap * 2].map(isDusk), [false, false, true, true, false]);
});

/** 何もせず (ぶつかっても平気で) 区切りまで走る */
function toRest(run) {
  const events = [];
  while (run.state.phase !== 'rest') {
    run.state.safe = 1e9;
    events.push(...run.step(FRAME));
  }
  run.state.safe = 0;
  return events;
}

test('おまもり: ぶつかるたびに 1 つへり、なくなると倒れる。時間では消えず、3 つまで もてる', () => {
  const run = createRun({ mode: 'easy', charms: true });
  const s = run.state;
  assert.equal(s.charms, 2);
  while (s.phase !== 'run') run.step(FRAME);
  const crash = () => {
    s.powers = {};
    s.safe = 0;
    run.debug.clear();
    run.debug.place({ lane: s.player.lane, x: s.player.x, d: s.dist + 3, obstacle: 'wall' });
    const events = [];
    for (let i = 0; i < 40; i++) events.push(...run.step(FRAME));
    return events.map((e) => e.type);
  };
  assert.ok(crash().includes('charmUsed'));
  assert.equal(s.charms, 1);
  assert.ok(crash().includes('charmUsed'));
  assert.ok(crash().includes('hit'));
  assert.equal(createRun({}).state.charms, null, '使わない走り (ムービーなど) では なし');
  const full = createRun({ mode: 'easy', charms: true });
  full.state.charms = 3;
  while (full.state.phase !== 'run') full.step(FRAME);
  const before = full.state.stats.shells;
  full.debug.clear();
  full.debug.place({ lane: 1, x: 0, d: full.state.dist + 2, y: 0.75, item: 'charm' });
  for (let i = 0; i < 40; i++) full.step(FRAME);
  assert.equal(full.state.charms, 3);
  assert.ok(full.state.stats.shells >= before + 10);
});

test('区切り: 世界を 1 つ走りきると門で止まり、next() で つぎの世界へ。手前は貝がらだけ', () => {
  const run = createRun({ seed: 3, legs: true, charms: true });
  const s = run.state;
  for (let leg = 0; leg < 10; leg++) {
    assert.equal(s.world, WORLDS[leg % WORLDS.length].id);
    const events = toRest(run);
    assert.equal(s.dist, (leg + 1) * WORLD_LENGTH);
    assert.equal(s.leg, leg);
    assert.equal(events.filter((e) => e.type === 'treat').length, 1);
    assert.ok(!events.some((e) => e.type === 'worldChanged'));
    run.step(1);
    assert.equal(s.phase, 'rest', '選ぶまで待つ');
    run.next();
    while (s.phase !== 'run') run.step(FRAME);
    assert.ok(s.obstacles.every((o) => o.d - s.origin < s.treat && o.d - s.travel > 10), 'すぐ目の前には何もない');
  }
});

test('区切り: お話の文字を見つけていなければ、同じ世界をもう一度走る。門の手前にも文字が出る', () => {
  const run = createRun({ seed: 3, legs: true, found: 0 });
  const s = run.state;
  while (s.phase !== 'rest') {
    s.safe = 1e9;
    s.items = s.items.filter((i) => i.kind !== 'letter');
    run.step(FRAME);
  }
  assert.ok(run.missed);
  run.next();
  assert.equal(s.world, WORLDS[0].id);
  assert.equal(seaLeft(s), (WORLDS.length - 1) * WORLD_LENGTH);
  while (!s.items.some((i) => i.kind === 'letter')) run.step(FRAME);
  assert.equal(s.items.find((i) => i.kind === 'letter').letter, 'み');
});
