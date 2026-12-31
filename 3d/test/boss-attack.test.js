import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CHAPTERS, stageById } from '../src/stages.js';
import { createRun } from '../src/sim.js';
import { poseChief } from '../src/reactions.js';

test('ボス10体の攻撃音は、手を振るコマにだけ出る。横並びでも1回', () => {
  const keys = [];
  const dt = 1 / 60;
  for (const chapter of CHAPTERS) {
    const stage = stageById(`boss-${chapter}`);
    const run = createRun({ stage, seed: stage.seed });
    const s = run.state;
    const sounds = [];
    let pose;
    const chief = { dropped: null, boss: { update(_, p) { pose = p; } } };
    const frame = () => poseChief(chief, s, dt, {}, (key) => sounds.push({ key, pose }));
    for (let i = 0; i < 600 && !sounds.length; i++) {
      run.step(dt);
      // view.js と同様に、最初の列が手もとに来るまで待つ
      const row = s.obstacles.filter((o) => o.d - s.travel - s.speed * run.lead <= s.boss.gap);
      for (const o of row) chief.dropped = o.kind;
      frame();
      if (row.length) {
        const low = row.at(-1).kind === 'low';
        assert.deepEqual(sounds, [{ key: stage.boss.tricks, pose: { throwing: low, slam: !low } }], chapter);
      } else assert.equal(sounds.length, 0);
    }
    frame();
    assert.deepEqual(pose, { throwing: false, slam: false });
    assert.equal(sounds.length, 1, chapter);
    keys.push(sounds[0].key);
  }
  assert.equal(new Set(keys).size, 10);
});

test('倒れたとき、勝ったあとは攻撃音が出ない', () => {
  const chief = { boss: { update() {} } };
  for (const [phase, hp] of [['ready', 1], ['down', 1], ['offer', 1], ['run', 0]]) {
    chief.dropped = 'low';
    poseChief(chief, { phase, boss: { hp }, stage: stageById('boss-gotanda') }, 1 / 60, {}, assert.fail);
    assert.equal(chief.dropped, null);
  }
});
