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

/** chords: 1 小節 = 和音 1 つか 'X,Y'。melody: 1 小節 1 行、'音/拍の長さ' と 'r/長さ' */
function readSong(chords, melody, { lo = 53, hi = 69 } = {}) {
  const half = chords.flatMap((c) => (c.includes(',') ? c.split(',') : [c, c])).map(chordOf);
  let before = null;
  for (const h of half) before = h.voice = voice(h.play, before, lo, hi);
  const at = (n) => half[((Math.floor(n / 2) % half.length) + half.length) % half.length];
  const notes = melody.map((row, bar) => {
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

module.exports = { readSong, touch, below, low };
