// 公開用に書き出すときだけ、glb を縮める。数値は 1 つも丸めない。戻すのは src/glb.js
import { gzipSync } from 'node:zlib';
import { MeshoptEncoder } from 'meshoptimizer';
import { PACKED } from './src/glb.js';

const BYTES = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 };
const WIDTH = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT2: 4, MAT3: 9, MAT4: 16 };

export async function packGlb(raw) {
  await MeshoptEncoder.ready;
  const view = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
  const jsonLength = view.getUint32(12, true);
  const json = JSON.parse(new TextDecoder().decode(raw.subarray(20, 20 + jsonLength)));
  const bin = 20 + jsonLength + 8;
  const strides = new Map();
  for (const a of json.accessors ?? []) {
    if (a.bufferView === undefined) continue;
    strides.set(a.bufferView, json.bufferViews[a.bufferView].byteStride ?? BYTES[a.componentType] * WIDTH[a.type]);
  }
  const indexed = new Set((json.meshes ?? []).flatMap((m) => m.primitives).filter((p) => p.indices !== undefined).map((p) => json.accessors[p.indices].bufferView));
  const parts = [];
  const bodies = [];
  let done = 0;
  const plain = (end) => {
    if (end <= done) return;
    parts.push([done, end - done, 1, '', end - done]);
    bodies.push(raw.subarray(done, end));
  };
  const views = (json.bufferViews ?? []).map((v, i) => ({ from: bin + (v.byteOffset ?? 0), length: v.byteLength, stride: strides.get(i), index: indexed.has(i) }))
    .filter((v) => v.stride && v.from >= bin).sort((a, b) => a.from - b.from);
  for (const { from, length, stride, index } of views) {
    const count = Math.floor(length / stride);
    const fits = index ? stride === 2 || stride === 4 : stride % 4 === 0 && stride <= 256;
    if (!count || !fits || from < done) continue;
    const mode = index ? 'INDICES' : 'ATTRIBUTES';
    const source = raw.slice(from, from + count * stride);
    const body = MeshoptEncoder.encodeGltfBuffer(source, count, stride, mode);
    if (body.length >= source.length) continue;
    plain(from);
    parts.push([from, count, stride, mode, body.length]);
    bodies.push(body);
    done = from + count * stride;
  }
  plain(raw.length);
  const head = new TextEncoder().encode(JSON.stringify({ size: raw.length, parts }));
  const start = (8 + head.length + 3) & ~3;
  const out = new Uint8Array(start + bodies.reduce((s, b) => s + b.length, 0));
  new DataView(out.buffer).setUint32(0, PACKED, true);
  new DataView(out.buffer).setUint32(4, head.length, true);
  out.set(head, 8);
  let at = start;
  for (const b of bodies) { out.set(b, at); at += b.length; }
  // 見出しや、形の圧縮で残った繰り返しも縮める。Buffer の余った領域は含めない
  return new Uint8Array(gzipSync(out, { level: 9 }));
}

export const glbPack = () => ({
  name: 'glb-pack',
  async generateBundle(_, bundle) {
    for (const file of Object.values(bundle)) {
      if (file.type === 'asset' && file.fileName.endsWith('.glb')) file.source = await packGlb(new Uint8Array(file.source));
    }
  },
});
