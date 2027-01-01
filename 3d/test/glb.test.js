import test from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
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
  assert.ok(after < before * 0.35, `${before} → ${after}`);
});

test('古い端末でも新旧両方のモデルを開ける', async () => {
  const raw = new Uint8Array(readFileSync(new URL('mikuchan.glb', dir)));
  const packed = await packGlb(raw);
  const old = new Uint8Array(gunzipSync(packed));
  const native = globalThis.DecompressionStream;
  try {
    globalThis.DecompressionStream = undefined;
    for (const file of [packed, old]) assert.ok(Buffer.from(await unpackGlb(file.buffer)).equals(raw));
  } finally {
    globalThis.DecompressionStream = native;
  }
});
