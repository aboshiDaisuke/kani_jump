// 譜面を読みやすく書くための道具。和音の名前から、ピアノの押さえ方とベースの音を決める
const NAME = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
const pc = (s) => (NAME[s[0]] + (s[1] === '#' ? 1 : s[1] === 'b' ? 11 : 0)) % 12;
const midi = (s) => pc(s) + 12 * (Number(s.slice(-1)) + 1);

// ポップなので 3 和音だけ。'D' 長調 / 'Dm' 短調 / 'Ddim' / 'D/F#' ベースだけ別の音
const KINDS = { '': [0, 4, 7], m: [0, 3, 7], dim: [0, 3, 6] };
function chordOf(name) {
  const [, root, kind, bass] = name.match(/^([A-G][#b]?)([a-z]*)(?:\/([A-G][#b]?))?$/) ?? [];
  if (!KINDS[kind]) throw Error(`知らない和音 ${name}`);
  return { root: pc(root), bass: pc(bass ?? root), tones: KINDS[kind].map((i) => (i + pc(root)) % 12) };
}
/** 前の和音から、いちばん動きの少ない押さえ方をえらぶ (lo〜hi の中) */
function voice(tones, before, lo, hi) {
  let best = null;
  for (const first of tones) {
    const v = [];
    for (let p = lo + ((first - lo + 12) % 12); v.length < tones.length; p++) if (tones.includes(p % 12)) v.push(p);
    if (v.at(-1) > hi) continue;
    const cost = before ? v.reduce((s, x, i) => s + Math.abs(x - before[i]), 0) : Math.abs(v[0] - lo - 2);
    if (!best || cost < best.cost) best = { v, cost };
  }
  if (!best) throw Error('押さえ方がない');
  return best.v;
}

/** 1 小節 1 行の節を読む。'音' = 8 分音符、'音/拍の長さ'、'r' = 休み。小節の終わりの休みは省ける */
const readNotes = (rows) => rows.map((row, bar) => {
  let x = 0;
  const list = [];
  for (const tok of row.trim().split(/\s+/)) {
    const [name, len = 0.5] = tok.split('/');
    if (name !== 'r') list.push({ n: bar * 4 + x, m: midi(name), len: Number(len) });
    x += Number(len);
  }
  if (x > 4 || x < 2) throw Error(`${bar + 1} 小節目が ${x} 拍: ${row}`);
  return list;
});
/** chords: 1 小節 = 和音 1 つか 'X,Y'。melody: 1 小節 1 行 */
function readSong(chords, melody, { lo = 55, hi = 69 } = {}) {
  const half = chords.flatMap((c) => (c.includes(',') ? c.split(',') : [c, c])).map(chordOf);
  let before = null;
  for (const h of half) before = h.voice = voice(h.tones, before, lo, hi);
  const at = (n) => half[((Math.floor(n / 2) % half.length) + half.length) % half.length];
  const notes = readNotes(melody);
  // のばす音が、和音の音の半音となりに当たっていないか
  for (const { n, m, len } of notes.flat()) if (len >= 1 && !at(n).tones.includes(m % 12)) console.log(`  和音にない長い音: ${Math.floor(n / 4) + 1} 小節 ${n % 4} 拍 (${m})`);
  return { at, notes, bars: chords.length };
}

/** 旋律の下でハモる、和音の音 */
const below = (song, { n, m }) => { let q = m - 3; while (!song.at(n).tones.includes(q % 12)) q -= 1; return q; };
/** 和音の音を lo から順に上がった k 番目 */
function ladder(song, n, lo, k) {
  const { tones } = song.at(n);
  let m = lo;
  for (;; m++) if (tones.includes(m % 12) && k-- === 0) return m;
}
/** 1 小節を 8 マスか 16 マスで読む。点 = 休み */
function grid(b, row, hit) {
  const cells = [...row.replace(/\s/g, '')];
  if (cells.length % 8) throw Error(`マスの数がちがう: ${row}`);
  cells.forEach((c, i) => { if (c !== '.') hit(b * 4 + (i * 4) / cells.length, c, cells, i); });
}

module.exports = { readNotes, readSong, below, ladder, grid };
