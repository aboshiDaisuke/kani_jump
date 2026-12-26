// 譜面を読みやすく書くための道具。和音の名前から、ピアノの押さえ方とベースの音を決める
const NAME = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
const pc = (s) => (NAME[s[0]] + (s[1] === '#' ? 1 : s[1] === 'b' ? 11 : 0)) % 12;
const midi = (s) => pc(s) + 12 * (Number(s.slice(-1)) + 1) + (/^Cb/.test(s) ? -12 : 0);

// [和音の音 (根音から), ピアノが弾く音 (根音はベースに任せる)]
const KINDS = {
  M7: [[0, 4, 7, 11], [4, 7, 11, 14]], 6: [[0, 4, 7, 9], [4, 7, 9, 14]], m7: [[0, 3, 7, 10], [3, 7, 10, 14]], m7n: [[0, 3, 7, 10], [3, 7, 10, 12]],
  7: [[0, 4, 7, 10], [4, 10, 14, 7]], sus: [[0, 5, 7, 10], [5, 10, 14, 7]], dim: [[0, 3, 6, 9], [3, 6, 9, 12]], m6: [[0, 3, 7, 9], [3, 7, 9, 14]],
};
function chordOf(name) {
  const [, root, kind] = name.match(/^([A-G][#b]?)(.*)$/);
  if (!KINDS[kind]) throw Error(`知らない和音 ${name}`);
  return { root: pc(root), tones: KINDS[kind][0].map((i) => (i + pc(root)) % 12), play: KINDS[kind][1].map((i) => (i + pc(root)) % 12) };
}
/** 前の和音から、いちばん動きの少ない押さえ方をえらぶ (lo〜hi の中) */
function voice(play, before, lo, hi) {
  let best = null;
  for (let k = 0; k < play.length; k++) {
    const v = [];
    let p = lo + ((play[k] - lo) % 12 + 12) % 12;
    const rest = new Set(play);
    while (v.length < play.length) { if (rest.delete(p % 12)) v.push(p); p += 1; }
    if (v.at(-1) > hi) continue;
    const cost = before ? v.reduce((s, x, i) => s + Math.abs(x - before[i]), 0) : Math.abs(v[0] - lo - 2);
    if (!best || cost < best.cost) best = { v, cost };
  }
  if (!best) throw Error('押さえ方がない');
  return best.v;
}

/** 1 小節 1 行の節を読む。'音/拍の長さ' と 'r/長さ' */
const readNotes = (rows) => rows.map((row, bar) => {
  let x = 0;
  const list = [];
  for (const tok of row.trim().split(/\s+/)) {
    const [name, len] = tok.split('/');
    if (name !== 'r') list.push({ n: bar * 4 + x, m: midi(name), len: Number(len) });
    x += Number(len);
  }
  if (Math.abs(x - 4) > 1e-6) throw Error(`${bar + 1} 小節目が ${x} 拍: ${row}`);
  return list;
});

/** chords: 1 小節 = 和音 1 つか 'X,Y'。melody: 1 小節 1 行、'音/拍の長さ' と 'r/長さ' */
function readSong(chords, melody, { lo = 53, hi = 69 } = {}) {
  const half = chords.flatMap((c) => (c.includes(',') ? c.split(',') : [c, c])).map(chordOf);
  let before = null;
  for (const h of half) before = h.voice = voice(h.play, before, lo, hi);
  const at = (n) => half[((Math.floor(n / 2) % half.length) + half.length) % half.length];
  const notes = readNotes(melody);
  // 長くのばす音が、和音の音の半音上に当たっていないか
  for (const { n, m, len } of notes.flat()) {
    const { tones } = at(n);
    if (len >= 1 && !tones.includes(m % 12) && tones.includes((m + 11) % 12)) console.log(`  にごる音: ${Math.floor(n / 4) + 1} 小節 ${n % 4} 拍 (${m})`);
  }
  return { at, notes, bars: chords.length };
}

/** 旋律の強さ。拍の頭を強く、4 小節のまん中へ向かって ふくらむ */
const touch = ({ n }, v) => v + (n % 4 === 0 ? 0.07 : n % 1 ? -0.05 : 0) + 0.05 * Math.sin((Math.PI * (n % 16)) / 16);
/** 旋律の下でハモる、和音の音 */
const below = (song, { n, m }) => { let q = m - 3; while (!song.at(n).tones.includes(q % 12)) q -= 1; return q; };
/** ベースの音。step: 0 根音 1 三度 2 五度 3 七度 */
const low = (h, step, from = 29) => { const p = h.tones[step]; return from + (((p - from) % 12) + 12) % 12; };

/** 強さの並びを 1 小節に置く。'9.4. 6...' のように 8 個か 16 個。数字 = 強さ (1〜9)、点 = 休み */
function grid(t, b, row, hit) {
  const cells = [...row.replace(/\s/g, '')];
  cells.forEach((c, i) => { if (c !== '.') hit(t.sw(b * 4 + (i * 4) / cells.length), Number(c) / 10); });
}
/** 内声: 和音の三度と七度をたどって、いちばん近い音へ動く線。旋律と同じ音・半音でぶつかる音は避ける */
function inner(song, from, to, lo, hi) {
  const out = [];
  let p = (lo + hi) / 2;
  const tune = song.notes.flat();
  for (let n = from * 4; n < to * 4; n += 2) {
    const { tones } = song.at(n);
    const with_ = tune.filter((e) => e.n < n + 2 && e.n + e.len > n).map((e) => e.m);
    let best = null;
    for (let m = lo; m <= hi; m++) {
      const k = tones.indexOf(m % 12);
      if (k < 0) continue;
      const rub = with_.some((x) => [0, 1, 11, 13].includes(Math.abs(x - m)));
      const cost = Math.abs(m - p) + (k === 1 || k === 3 ? 0 : 2.5) + (rub ? 6 : 0) + (m === p ? 1.2 : 0);
      if (!best || cost < best.cost) best = { m, cost };
    }
    p = best.m;
    const last = out.at(-1);
    if (last && last.m === p && last.len < 4) last.len += 2; else out.push({ n, m: p, len: 2 });
  }
  return out;
}
/** かけあい: 旋律が休むか長くのびるすきまへ入れる、短い返事。形は順にかわる */
const REPLY = [[0, 1, 2], [2, 1, 0], [0, 2, 1], [1, 2, 3], [3, 2, 1], [2, 3, 1]];
function replies(song, from, to, lo) {
  const out = [];
  const tune = song.notes.flat();
  let turn = 0;
  tune.forEach((e, i) => {
    const next = tune[i + 1]?.n ?? song.bars * 4;
    if (e.n < from * 4 || e.n >= to * 4 || next - e.n < 2) return;
    const start = Math.max(e.n + 1, next - 1.5 - (next - e.n >= 3 ? 0.5 : 0));
    const shape = REPLY[turn++ % REPLY.length];
    for (let j = 0; j < 3 && start + j / 2 < next - 0.2; j++) {
      const n = start + j / 2;
      const { tones } = song.at(n);
      const up = [...tones].map((q) => lo + (((q - lo) % 12) + 12) % 12).sort((a, b) => a - b);
      let m = up[shape[j]];
      if ([1, 11, 13].includes(Math.abs(m - e.m)) && n < e.n + e.len) m = up[(shape[j] + 1) % 4];
      out.push({ n, m, len: j === 2 ? 1 : 0.5, last: j === 2 });
    }
  });
  return out;
}
/** 旋律の上でハモる、和音の音 */
const above = (song, { n, m }) => { let q = m + 3; while (!song.at(n).tones.includes(q % 12)) q += 1; return q; };
/** ベース。rows: 小節ごとの [拍, 度, 長さ, 強さ]。度 = 0 根音 1 三度 2 五度 3 七度 'f' 和音が変わったら根音、同じなら五度 'o' 1 オクターブ上の根音 'a'・'z' つぎの小節の根音へ半音下・上から入る */
function bassline(t, song, from, to, rows, g = 1) {
  for (let b = from; b < to; b++) for (const [x, step, len, v] of rows[(b - from) % rows.length]) {
    const n = b * 4 + x;
    const deg = step === 'f' ? (song.at(b * 4).root === song.at(n).root ? 2 : 0) : step;
    const next = low(song.at(b * 4 + 4), 0);
    const h = song.at(n);
    let m = step === 'a' ? next - 1 : step === 'z' ? next + 1 : step === 'o' ? low(h, 0) + 12 : low(h, deg, deg ? 31 : 29);
    if (m > 46) m -= 12;
    if (m < 26) m += 12;
    t.ub(t.sw(n), m, len, v * g);
  }
}

module.exports = { readNotes, grid, inner, replies, above, bassline, readSong, touch, below, low };
