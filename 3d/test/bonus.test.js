import { test } from 'node:test';
import assert from 'node:assert/strict';
import { COLORS } from '../src/config.js';
import { createRun } from '../src/sim.js';
import { PLAYABLE, earned } from '../src/stages.js';

const bonuses = PLAYABLE.filter((s) => s.bonus);

// lane がなければ手前の列を追い、浮かんだ貝にはジャンプ。横移動は 0.25 秒以上あける。
function play(stage, color, lane) {
  const run = createRun({ stage, seed: stage.seed, color });
  const s = run.state;
  let nextMove = 0;
  while (s.phase !== 'cleared' && s.time < 60) {
    const actions = [];
    const things = stage.bonus === 'fever' ? s.obstacles : s.items;
    const ahead = (o) => (o.d - s.travel) / s.speed;
    const goal = lane ?? things.find((o) => ahead(o) > 0.18 && ahead(o) < 1.3)?.lane ?? s.player.lane;
    if (goal !== s.player.lane && s.time >= nextMove) {
      actions.push(goal < s.player.lane ? 'left' : 'right');
      nextMove = s.time + 0.25;
    }
    if (lane === undefined && stage.bonus === 'shells' && s.player.y === 0
      && s.items.some((o) => o.lane === goal && o.y > 1.5 && Math.abs(ahead(o) - 0.2) < 0.025)) actions.push('jump');
    run.step(1 / 60, { actions });
  }
  assert.equal(s.phase, 'cleared', stage.id);
  return earned(stage, s.stats, true);
}

test('ボーナス: どの色でも同じレーンにいるだけでは星 3 にならず、列を追えば星 3 を取れる', () => {
  assert.deepEqual(bonuses.map((s) => s.bonus), ['shells', 'fever']);
  for (const stage of bonuses) {
    for (const { id } of COLORS) {
      for (const lane of [0, 1, 2]) assert.notEqual(play(stage, id, lane), 7, `${stage.id} ${id} レーン ${lane}`);
      assert.equal(play(stage, id), 7, `${stage.id} ${id}`);
    }
  }
});
