// みくちゃんが通った道すじ。砂と雪の地面に、足あとを描くために使う。
// 道のり 64m ぶんを 256 個に区切った細い帯の画像に「横の位置」と「あとの強さ」を書き、地面のシェーダーが読む。
import * as THREE from 'three';

const CELLS = 256;
export const TRAIL_LENGTH = 64; // m。これより古いあとは上書きされる
const STEP = TRAIL_LENGTH / CELLS;
const AHEAD = 120; // これから走る側は、いつもこれだけ消しておく (前の周のあとが先に見えないように)

const half = THREE.DataUtils.toHalfFloat;
const data = new Uint16Array(CELLS * 2);
export const trailTexture = new THREE.DataTexture(data, CELLS, 1, THREE.RGFormat, THREE.HalfFloatType);
trailTexture.wrapS = THREE.RepeatWrapping;
trailTexture.magFilter = trailTexture.minFilter = THREE.LinearFilter;
trailTexture.needsUpdate = true;

let last = null;
const put = (cell, x, amount) => {
  const i = (((cell % CELLS) + CELLS) % CELLS) * 2;
  data[i] = half(x);
  data[i + 1] = half(amount);
};

/** 道のり dist で横 x にいる。amount: 0 = 空中、1 = 走っている、2 = すべっている */
export function mark(dist, x, amount) {
  const cell = Math.round(dist / STEP);
  if (cell === last) return;
  const from = last ?? cell - 1;
  const way = Math.sign(cell - from);
  if (Math.abs(cell - from) > CELLS / 4) return void restart(dist, x, 0);
  for (let c = from + way; ; c += way) {
    put(c, x, amount);
    put(c + way * AHEAD, x, 0);
    if (c === cell) break;
  }
  last = cell;
  trailTexture.needsUpdate = true;
}

/** 新しい場面。way (進む向き) の後ろに、いままで走ってきたぶんのあとをつけておく。way = 0 なら何もない地面 */
export function restart(dist, x, way = 0) {
  data.fill(0);
  last = Math.round(dist / STEP);
  if (way) for (let k = 0; k < CELLS - AHEAD; k++) put(last - way * k, x, 1);
  trailTexture.needsUpdate = true;
}
