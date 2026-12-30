import test from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { packGlb } from '../glb-pack.js';
import { unpackGlb } from '../src/glb.js';

const dir = new URL('../src/models/', import.meta.url);
test('公開用に縮めた形は、1 バイトも変わらずもとに戻る', async () => {
  let before = 0;
  let after = 0;
  for (const name of readdirSync(dir).filter((f) => f.endsWith('.glb'))) {
    const raw = new Uint8Array(readFileSync(new URL(name, dir)));
    const packed = await packGlb(raw);
    before += raw.length;
    after += packed.length;
    assert.ok(Buffer.from(await unpackGlb(packed.buffer)).equals(raw), name);
    assert.equal(await unpackGlb(raw.buffer), raw.buffer, `${name} は、縮めていなければそのまま`);
  }
  assert.ok(after < before * 0.6, `${before} → ${after}`);
});
