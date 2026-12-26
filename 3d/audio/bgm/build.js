// 曲を演奏して mp3 に書き出す。 node build.js <録音のf32フォルダ> <wavの出力先> <mp3の出力先> [曲名…]
// ffmpeg は PATH か環境変数 FFMPEG
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const createEngine = require('./engine.js');
const { readSong } = require('./score.js');
const SONGS = require('./songs.js');

const [, , DIR, WAV, OUT, ...names] = process.argv;
if (!OUT) throw Error('使い方: node build.js <f32> <wavの出力先> <mp3の出力先> [曲名…]');
const PAD = 0.5; // src/audio.js の PAD と同じ
const LOUD = { main: -15.5, hot: -24 }; // LUFS
const CEIL = { main: 0.8, sum: 0.94 };
const db = (p) => 10 * Math.log10(p + 1e-12);

/** くり返しとして数えた音量 (LUFS) */
function loudness(x, SR) {
  const M = x[0].length;
  const filt = (c, s) => { let x1 = 0, x2 = 0, y1 = 0, y2 = 0; return s.map((v) => { const y = c[0] * v + c[1] * x1 + c[2] * x2 - c[3] * y1 - c[4] * y2; x2 = x1; x1 = v; y2 = y1; y1 = y; return y; }); };
  const K = x.map((c) => filt([1, -2, 1, -1.99004745483398, 0.99007225036621], filt([1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, 0.73248077421585], Float64Array.from(c))));
  const bl = [];
  for (let i = 0; i + 0.4 * SR <= M; i += 0.1 * SR) { let s = 0; for (const k of K) for (let j = i; j < i + 0.4 * SR; j++) s += k[j] ** 2; bl.push(s / (0.4 * SR)); }
  const avg = (v) => v.reduce((a, c) => a + c, 0) / v.length;
  let g = bl.filter((p) => db(p) - 0.691 > -70);
  const gate = db(avg(g)) - 10;
  g = g.filter((p) => db(p) > gate);
  return db(avg(g)) - 0.691;
}
/** 大きい所だけ、やわらかくおさえる。くり返しの頭と終わりがつながるよう、2 周目を使う */
function squeeze(x, over) {
  const M = x[0].length;
  let env = 0;
  for (let i = 0; i < 2 * M; i++) {
    const j = i % M, p = Math.max(Math.abs(x[0][j]), Math.abs(x[1][j]));
    env += (p - env) * (p > env ? 0.002 : 0.00008);
    if (i >= M) { const g = env > over ? (over / env) ** 0.35 : 1; x[0][j] *= g; x[1][j] *= g; }
    // 1 周目は音を変えず、おさえ具合だけを落ち着かせる
  }
}
/** need(i) = その瞬間に掛けてよい、いちばん大きい倍率。先を見て、折れ目なく下げる */
function limit(x, need) {
  const M = x[0].length, A = 240, R = 0.0004;
  const n = Float32Array.from({ length: M }, (_, i) => Math.min(1, need(i)));
  const low = new Float32Array(M);
  const dq = [];
  for (let i = -A; i < M + A; i++) { // 前後 A の中の最小
    const j = i + A, v = n[((j % M) + M) % M];
    while (dq.length && dq.at(-1).v >= v) dq.pop();
    dq.push({ j, v });
    while (dq[0].j < i - A) dq.shift();
    if (i >= 0 && i < M) low[i] = dq[0].v;
  }
  const slow = new Float32Array(M);
  let g = 1;
  for (let i = 0; i < 2 * M; i++) { const v = low[i % M]; g = v < g ? v : g + (v - g) * R; slow[i % M] = g; }
  let sum = 0, cut = 0; // 前後 A の平均でならす。最小の幅の中なので、need をこえない
  const at = (i) => slow[((i % M) + M) % M];
  for (let i = -A; i <= A; i++) sum += at(i);
  const out = new Float32Array(M);
  for (let i = 0; i < M; i++) { out[i] = sum / (2 * A + 1); sum += at(i + A + 1) - at(i - A); }
  for (let i = 0; i < M; i++) { if (out[i] < 0.7) cut += 1; x[0][i] *= out[i]; x[1][i] *= out[i]; }
  return (cut / M) * 100;
}
const scale = (x, g) => x.forEach((c) => { for (let i = 0; i < c.length; i++) c[i] *= g; });

function wav(file, x, SR, pad) {
  const M = x[0].length, p = Math.round(pad * SR), N = M + 2 * p, b = Buffer.alloc(44 + N * 8);
  b.write('RIFF', 0); b.writeUInt32LE(36 + N * 8, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(3, 20); b.writeUInt16LE(2, 22);
  b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * 8, 28); b.writeUInt16LE(8, 32); b.writeUInt16LE(32, 34); b.write('data', 36); b.writeUInt32LE(N * 8, 40);
  for (let i = 0; i < N; i++) { const j = (((i - p) % M) + M) % M; b.writeFloatLE(x[0][j], 44 + i * 8); b.writeFloatLE(x[1][j], 48 + i * 8); }
  fs.writeFileSync(file, b);
}

for (const name of names.length ? names : Object.keys(SONGS)) {
  const def = SONGS[name];
  const song = readSong(def.chords.trim().split(/\s+/), def.melody.trim().split('\n'));
  if (song.notes.length !== song.bars) throw Error(`${name}: 和音 ${song.bars} 小節、旋律 ${song.notes.length} 小節`);
  const make = (seed, mix) => createEngine({ bpm: def.bpm, bars: song.bars, swing: def.swing, seed, mix, dir: DIR });
  const t = make(def.seed, def.mix), h = make(def.hotSeed ?? def.seed + 100, def.hot ?? {});
  def.play(t, h, song);
  const main = t.finish(), hot = h.finish(), { SR, LOOP } = main;
  scale(main.x, 0.35 / 10 ** ((loudness(main.x, SR) + 15.5) / 20)); // まず同じ大きさにしてから、同じだけおさえる
  squeeze(main.x, 0.12);
  let cut = 0;
  for (let k = 0; k < 3; k++) { scale(main.x, 10 ** ((LOUD.main - loudness(main.x, SR)) / 20)); cut = Math.max(cut, limit(main.x, (i) => CEIL.main / Math.max(1e-9, Math.abs(main.x[0][i]), Math.abs(main.x[1][i])))); }
  scale(hot.x, 10 ** ((LOUD.hot - loudness(hot.x, SR)) / 20));
  const cutHot = limit(hot.x, (i) => Math.min(...[0, 1].map((c) => (CEIL.sum - Math.abs(main.x[c][i])) / Math.max(1e-9, Math.abs(hot.x[c][i])))));
  for (const [tag, y, rate] of [[name, main, '112k'], [`${name}-hot`, hot, '80k']]) {
    const file = path.join(WAV, `${tag}.wav`);
    wav(file, y.x, SR, PAD);
    execFileSync(process.env.FFMPEG || 'ffmpeg', ['-y', '-loglevel', 'error', '-i', file, '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', rate, '-map_metadata', '-1', path.join(OUT, `${tag}.mp3`)]);
  }
  console.log(`${name}: ${def.bpm}BPM ${song.bars}小節 ${LOOP.toFixed(4)}秒 本体 ${loudness(main.x, SR).toFixed(1)} 盛り上げ ${loudness(hot.x, SR).toFixed(1)} LUFS 強くおさえた割合 ${cut.toFixed(2)}% / ${cutHot.toFixed(2)}%`);
  console.log('  楽器(dB) 本体', JSON.stringify(main.level), '盛り上げ', JSON.stringify(hot.level));
}
