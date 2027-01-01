import test from 'node:test';
import assert from 'node:assert/strict';
import { packMovingProps } from '../src/world/pack.js';

test('街を組み立てたら、障害物と乗り物だけを切り出して元の大きな配列は渡さない', () => {
  const city = new ArrayBuffer(1024 * 1024);
  const props = new Map();
  for (const name of ['ny_train', 'ny_tower', 'newyork_low', 'newyork_wall', 'newyork_wall_lite']) {
    const index = new Uint16Array(city, props.size * 6, 3);
    index.set([0, 1, 2]);
    const solid = { index, pos: new Float32Array([1, 2, 3]), sway: null, count: 1 };
    props.set(name, { name, solid, glows: [[1, 2, 3]] });
  }
  const rails = { 3: [{ train: 'ny_train' }, { train: 'ny_train' }] };
  const buffers = [];
  const parts = packMovingProps('newyork', rails, props, buffers);
  const names = ['ny_train', 'newyork_low', 'newyork_wall', 'newyork_wall_lite'];
  const expected = structuredClone(names.map((name) => props.get(name)));
  const received = structuredClone(parts, { transfer: buffers });
  assert.deepEqual(received, expected);
  assert.equal(city.byteLength, 1024 * 1024);
  for (const p of received) assert.equal(p.solid.index.buffer.byteLength, 6);
});
