import { test } from 'node:test';
import assert from 'node:assert/strict';
import { LOOKS, lookOf, blendLook, emptyLook } from '../src/world/looks.js';
import { WORLDS } from '../src/config.js';

test('光の表: 昼も夕暮れも、どの世界も同じ項目がそろい、まざっても こわれない', () => {
  const keys = Object.keys(LOOKS.beach).sort();
  for (const { id } of WORLDS) for (const dusk of [false, true]) {
    const look = lookOf(id, dusk);
    assert.deepEqual(Object.keys(look).sort(), keys, `${id} ${dusk}`);
    const mixed = blendLook(emptyLook(), LOOKS.beach, look, 0.5);
    for (const k of keys) assert.ok(typeof look[k] === 'number' ? Number.isFinite(mixed[k]) : mixed[k].toArray().every(Number.isFinite), `${id} ${k}`);
  }
});
