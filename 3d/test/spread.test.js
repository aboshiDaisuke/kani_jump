import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PATTERNS, BEAT, BOUNCE_BEAT } from '../src/patterns.js';
import { spreadRows } from '../src/spread.js';
import { createRun } from '../src/sim.js';
import { PLAYABLE } from '../src/stages.js';

const bare = (rows) => rows.map((row) => row.replace(/[ojPHY]/g, '.').toUpperCase());
const marks = (rows) => rows.map((row) => row.replace(/[^ojPHYlbmcf]/g, '')).join('/');
const TALLIES = [[0, 0, 0], [0, 50, 50], [50, 0, 50], [50, 50, 0], [0, 50, 0], [50, 0, 0], [0, 0, 50]];

test('貝がらを散らしても、障害物は 1 つも動かず、貝がらの数と順番も同じ', () => {
  for (const p of PATTERNS) {
    for (const rows of [p.rows, p.rows.map((r) => [...r].reverse().join(''))]) {
      for (const tally of TALLIES) {
        const out = spreadRows(rows, p.rigid ? BOUNCE_BEAT : BEAT * 0.8, [...tally]);
        assert.deepEqual(bare(out), bare(rows), p.id);
        assert.equal(marks(out), marks(rows), p.id);
      }
    }
  }
});

test('部品ごと移すのは、1 つのレーンにだけ何かある部品。形は変わらず、レーンだけが変わる', () => {
  let moved = 0;
  for (const p of PATTERNS) {
    for (const tally of TALLIES) {
      const out = spreadRows(p.rows, p.rigid ? BOUNCE_BEAT : BEAT, [...tally], true);
      if (bare(out).join() === bare(p.rows).join()) continue;
      moved += 1;
      const column = (rows) => [0, 1, 2].map((lane) => rows.map((row) => row[lane]).join('')).filter((c) => /[^.]/.test(c));
      assert.equal(column(out).length, 1, p.id);
      assert.deepEqual(column(out), column(p.rows), p.id);
    }
  }
  assert.ok(moved > 0);
});

test('どの面の道も、貝がらが 1 つのレーンにかたよらない', () => {
  for (const stage of PLAYABLE) {
    const run = createRun({ stage, seed: stage.seed });
    const s = run.state;
    const seen = new Map();
    while (!s.boss && s.phase !== 'goal' && s.phase !== 'cleared' && s.time < 120) {
      s.safe = 1e9;
      for (const i of s.items) if (i.kind === 'shell' && !s.boss) seen.set(i.id, i.lane);
      run.step(1 / 60);
    }
    const count = [0, 0, 0];
    for (const lane of seen.values()) count[lane] += 1;
    for (const n of count) assert.ok(n >= seen.size * 0.15 && n <= seen.size * 0.6, `${stage.label} ${stage.id} 左・中・右 ${count}`);
  }
});
