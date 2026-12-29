import { test } from 'node:test';
import assert from 'node:assert/strict';
import { STAGES, CHAPTERS, STAGES_PER_WORLD, STAR_REWARD, stageById, currentStage, earned, isOpen, nextStage, parseStages, starsOf, totalStars } from '../src/stages.js';
import { WORLDS } from '../src/config.js';
import { createRun, newStats } from '../src/sim.js';
import { openSave } from '../src/save.js';
import { createBot } from './bot.js';

const DT = 1 / 60;
/** 人なみの自動プレイヤーで、1 面を走る */
function play(stage, color, options = {}) {
  const run = createRun({ seed: stage.seed, color, stage, ...options });
  const bot = createBot({ color, greedy: true });
  const s = run.state;
  const kinds = new Map();
  const events = [];
  const shells = new Set();
  while (!['cleared', 'offer'].includes(s.phase) && s.time < 120) {
    events.push(...run.step(DT, { actions: bot.actions(s) }));
    for (const o of s.obstacles) kinds.set(o.id, o.kind);
    for (const i of s.items) if (i.kind === 'shell') shells.add(i.id);
  }
  return { s, events, shells: shells.size, count: (kind) => [...kinds.values()].filter((k) => k === kind).length };
}

test('ステージ: 全部の世界に 5 面ずつ、だんだん長く速くなり、門は景色の区切りに立つ', () => {
  assert.equal(STAGES.length, CHAPTERS.length * STAGES_PER_WORLD);
  assert.equal(new Set(STAGES.map((s) => s.id)).size, STAGES.length);
  assert.deepEqual(new Set(STAGES.map((s) => s.world)), new Set(WORLDS.map((w) => w.id)));
  assert.equal(STAGES.at(-1).world, 'beach', '旅の終わりは海');
  STAGES.forEach((s, i) => {
    assert.equal(s.length % 30, 0, s.id);
    assert.equal(s.stars.length, 3);
    for (const { stat } of s.stars.slice(1)) assert.ok(stat in newStats(), `${s.id} ${stat}`);
    if (!i) return;
    assert.ok(s.length >= STAGES[i - 1].length, s.id);
    assert.ok(s.difficulty.startSpeed > STAGES[i - 1].difficulty.startSpeed, s.id);
  });
});

for (const color of ['pink', 'yellow', 'red']) {
  test(`ステージ: ぜんぶの面が、人の反応の速さで ゴールできる (${color})`, () => {
    for (const stage of STAGES) {
      const { s, events } = play(stage, color);
      assert.equal(s.phase, 'cleared', `${stage.id} は ${Math.round(s.dist)}m で ${s.hitBy}`);
      assert.equal(s.world, stage.world);
      assert.ok(s.time > 25 && s.time < 60, `${stage.id} ${s.time.toFixed(0)}秒`);
      assert.deepEqual(events.filter((e) => e.type === 'phase').map((e) => e.phase), ['run', 'goal', 'cleared'], stage.id);
      assert.ok(!events.some((e) => e.type === 'worldChanged' || e.type === 'letter'), stage.id);
    }
  });
}

test('ステージ: 星の めあてに足りるだけの物が、コースに出る', () => {
  for (const stage of STAGES) {
    const { shells, count } = play(stage, 'pink');
    for (const { stat, goal } of stage.stars) {
      if (stat === 'gathered') assert.ok(shells >= goal * 1.4, `${stage.id} 貝がら ${shells}/${goal}`);
      if (stat === 'stomps') assert.ok(count('critter') >= goal * 1.4, `${stage.id} ちびキャラ ${count('critter')}/${goal}`);
      if (stat === 'nearMiss') assert.ok(count('low') + count('bar') + count('wall') + count('mover') + count('flock') >= goal * 3, stage.id);
    }
  }
});

test('ステージ: ぶつかると星は なし。続けて しっぱいすると、あわバリアを もって始まる', () => {
  const run = createRun({ seed: 1, stage: STAGES[0] });
  while (run.state.phase !== 'offer') run.step(DT);
  assert.equal(earned(STAGES[0], run.state.stats, false), 0);
  const helped = createRun({ seed: 1, stage: STAGES[0], help: true });
  while (helped.state.phase !== 'run') helped.step(DT);
  assert.ok(helped.state.powers.bubble);
  assert.equal(helped.state.stats.bubble, 0);
});

test('ステージ: 前の面をクリアすると次が開き、星は別々の回で取ってもたまる', () => {
  const [a, b] = STAGES;
  const save = openSave();
  assert.ok(isOpen(save.data.stages, a) && !isOpen(save.data.stages, b));
  const missions = [];
  assert.deepEqual(save.recordStage({ id: a.id, stars: 0, missions }), { fresh: 0, reward: 0 });
  assert.ok(!isOpen(save.data.stages, b));
  assert.deepEqual(save.recordStage({ id: a.id, stars: 0b011, missions }), { fresh: 2, reward: STAR_REWARD * 2 });
  assert.deepEqual(save.recordStage({ id: a.id, stars: 0b101, missions }), { fresh: 1, reward: STAR_REWARD });
  assert.deepEqual(save.recordStage({ id: a.id, stars: 0b001, missions }), { fresh: 0, reward: 0 });
  assert.equal(starsOf(save.data.stages, a), 3);
  assert.equal(save.data.shells, STAR_REWARD * 3);
  assert.ok(isOpen(save.data.stages, b));
  assert.equal(currentStage(save.data.stages), b);
  assert.equal(nextStage(STAGES.at(-1)), null);
  save.update((d) => { d.color = 'red'; });
  assert.equal(totalStars(save.data.stages), 3);
});

test('ステージ: あとから間に入った世界を まだ遊んでいなくても、前に開いていた面は開いたまま', () => {
  const old = { '2-5': 1 };
  assert.ok(isOpen(old, stageById('k1-1')) && isOpen(old, stageById('3-1')));
  assert.ok(!isOpen(old, stageById('k1-2')) && !isOpen(old, stageById('3-2')));
});

test('ステージ: こわれた記録は捨て、エンドレスの記録には まざらない', () => {
  assert.deepEqual(parseStages({ '1-1': 7, '1-2': 6, '9-9': 7, '1-3': 'x', '1-4': 99 }), { '1-1': 7, '1-4': 3 });
  for (const v of [null, 3, 'a', []]) assert.deepEqual(parseStages(v), {});
  const save = openSave();
  save.recordStage({ id: '1-1', stars: 7, missions: [] });
  assert.equal(save.best, 0);
  assert.equal(save.data.records.normal.top.length, 0);
});
