import { test } from 'node:test';
import assert from 'node:assert/strict';
import { LANES } from '../src/config.js';
import { createRun } from '../src/sim.js';
import { STAGES } from '../src/stages.js';
import { createBot } from './bot.js';

const DT = 1 / 60;
const stages = STAGES.filter((stage) => ['festival', 'newyork'].includes(stage.chapter));

test('提灯と宝: どのレーンで待っても 1 個まで。取り逃し続けた後でも、移動を再開すれば勝てる', () => {
  assert.deepEqual(stages.map((s) => s.chapter), ['festival', 'newyork']);
  for (const stage of stages) {
    for (const lane of LANES.keys()) {
      const label = `${stage.label} レーン${lane}`;
      const run = createRun({ stage, seed: stage.seed });
      const s = run.state;
      const bot = createBot({ greedy: true });
      while (!s.boss && s.time < 80 && s.phase !== 'offer') run.step(DT, { actions: bot.actions(s) });
      assert.ok(s.boss, label);

      // 障害物で倒れて検証が終わらないよう、待っている間だけ無敵にする。
      s.safe = 90;
      for (let i = 0; i < 90 * 60; i++) {
        const actions = s.player.lane === lane ? [] : [s.player.lane > lane ? 'left' : 'right'];
        run.step(DT, { actions });
      }
      assert.equal(s.phase, 'run', label);
      assert.equal(s.boss?.hp, stage.boss.hp - 1, label);
      const resume = createBot({ greedy: true });
      const limit = s.time + 60;
      while (s.time < limit && !['cleared', 'offer'].includes(s.phase)) run.step(DT, { actions: resume.actions(s) });
      assert.equal(s.phase, 'cleared', label);
    }
  }
});

test('提灯と宝: 見えてから位置が変わらず、毎回違うレーンで拾えて、勝った後は残らない', () => {
  for (const stage of stages) {
    const run = createRun({ stage, seed: stage.seed });
    const s = run.state;
    const bot = createBot({ greedy: true });
    const seen = new Map();
    const tokens = [];
    while (s.time < 100 && !['cleared', 'offer'].includes(s.phase)) {
      const events = run.step(DT, { actions: bot.actions(s) });
      for (const e of events) if (e.type === 'bossToken') tokens.push(e.x);
      for (const item of s.items) {
        if (item.kind !== 'yarn') continue;
        assert.ok(s.boss?.hp, stage.label);
        assert.equal(item.x, LANES[item.lane], stage.label);
        if (seen.has(item.id)) assert.equal(item.x, seen.get(item.id), stage.label);
        else if (item.d - s.travel <= s.boss.gap) seen.set(item.id, item.x);
      }
    }
    assert.equal(s.phase, 'cleared', stage.label);
    assert.equal(tokens.length, stage.boss.hp, stage.label);
    for (let i = 1; i < tokens.length; i++) assert.notEqual(tokens[i], tokens[i - 1], stage.label);
  }
});
