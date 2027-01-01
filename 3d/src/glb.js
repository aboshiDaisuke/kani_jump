// 形のファイル (glb) を読む。公開用は glb-pack.js が縮めてあるので、もとの glb に戻してから渡す。開発中は、そのままの glb が届く
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { gunzipSync } from 'three/addons/libs/fflate.module.js';

export const PACKED = 0x494e414b; // 'KANI'
const pad = (n) => (n + 3) & ~3;

/** 縮めた形: 印, 見出しの長さ, 見出し (JSON: もとの長さと、切れ目ごとの [置き場所, 個数, 幅, 縮め方, 縮めた長さ]), 中身 */
export async function unpackGlb(buf) {
  // 新しい公開版だけ外側が gzip。旧版のキャッシュと開発用の glb もそのまま読める
  if (new DataView(buf).getUint16(0) === 0x1f8b) {
    if (typeof DecompressionStream === 'function') {
      const stream = new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'));
      buf = await new Response(stream).arrayBuffer();
    } else {
      buf = gunzipSync(new Uint8Array(buf)).buffer;
    }
  }
  const view = new DataView(buf);
  if (view.getUint32(0, true) !== PACKED) return buf;
  await MeshoptDecoder.ready;
  const n = view.getUint32(4, true);
  const { size, parts } = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, n)));
  const out = new Uint8Array(size);
  let at = pad(8 + n);
  for (const [to, count, stride, mode, length] of parts) {
    const from = new Uint8Array(buf, at, length);
    if (mode) MeshoptDecoder.decodeGltfBuffer(out.subarray(to, to + count * stride), count, stride, from, mode);
    else out.set(from, to);
    at += length;
  }
  return out.buffer;
}

export async function fetchGlb(href, onProgress) {
  const res = await fetch(href);
  if (!res.ok) throw new Error(`モデルを読めません: ${href} (${res.status})`);
  if (!onProgress || !res.body) return unpackGlb(await res.arrayBuffer());
  // 途中経過は、縮めて送られてくると全体の長さがわからない。わかるときだけ知らせる
  const total = res.headers.get('content-encoding') ? 0 : Number(res.headers.get('content-length'));
  const reader = res.body.getReader();
  const chunks = [];
  let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    got += value.length;
    if (total) onProgress(got / total);
  }
  return unpackGlb(await new Blob(chunks).arrayBuffer());
}
