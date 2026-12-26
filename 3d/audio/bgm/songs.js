// みくちゃんの旅の 5 曲。作曲・編曲はすべてこのゲームのためのオリジナル。ピアノポップの小さなバンド
// (明るい 8 分のピアノ・動くエレキベース・スティックのドラム・弦をはじく合いの手)。はねない。
// どの曲も「みくちゃん」の 4 つの音 (ソ・ラ・ド・ソ) の節で始まる。
// 48 小節の道すじ: A (0-7) → A' (8-15) → B (16-23) → すこし軽い間 (24-31) → もりあがる A (32-39) → しめ (40-47)
// タイトルだけ A → B → A → 軽い間 → B → A
// play(t, h, song): t = 本体、h = にじスターと高速のときに重なる層。b は小節 (0 始まり)
const { below, ladder, grid } = require('./score.js');

const range = (a, b) => Array.from({ length: b - a }, (_, i) => a + i);
const pick = (rows, i) => rows[i % rows.length];
const sing = (song, from, to, fn) => song.notes.slice(from, to).flat().forEach(fn);
/** 旋律は短く切ってはずませる */
const hop = (len) => (len <= 0.5 ? 0.32 : len * 0.62);
const accent = (n) => (n % 4 === 0 ? 1.06 : n % 1 ? 0.94 : 1);

/** ピアノの旋律。oct = 1 オクターブ上を重ねる強さ、third = 下でハモる強さ */
function lead(t, song, from, to, v, { oct = 0, third = 0 } = {}) {
  sing(song, from, to, (e) => {
    t.pno(e.n, e.m, hop(e.len), v * accent(e.n), { pan: 0.05 });
    if (oct && e.m + 12 <= 88) t.pno(e.n, e.m + 12, hop(e.len), oct * accent(e.n), { pan: 0.05 });
    if (third) t.pno(e.n, below(song, e), hop(e.len), third * accent(e.n), { pan: 0.05 });
  });
}
/** 伴奏の音が、鳴っている旋律と半音でこすれるなら、その音だけ休む */
const rubs = (song, n, m) => song.notes[Math.floor(n / 4)].some((e) => [1, 11, 13].includes(Math.abs(e.m - m)) && e.n < n + 0.4 && e.n + e.len > n);
/** ピアノの和音の刻み。数字 = 強さ */
function pulse(t, song, from, to, rows, g = 1, up = 0, len = 0.3) {
  for (const b of range(from, to)) grid(b, pick(rows, b - from), (n, c) => {
    song.at(n).voice.map((m) => m + up).filter((m) => !rubs(song, n, m)).forEach((m, j) => t.pno(n, m, len, (Number(c) / 10) * g * 0.9, { lag: j * 20, pan: -0.12 }));
  });
}
/** ベース。1 根音 3 三度 5 五度 8 オクターブ上 a つぎの和音へ半音下から / z 半音上から */
function bass(t, song, from, to, rows, g = 1) {
  for (const b of range(from, to)) grid(b, pick(rows, b - from), (n, c, cells, i) => {
    const step = 4 / cells.length, h = song.at(n), low = (q, lo) => lo + ((q - lo) % 12 + 12) % 12;
    const root = low(h.bass, 28), next = low(song.at(b * 4 + 4).bass, 28);
    const m = c === '1' ? root : c === '8' ? root + 12 : c === 'a' ? (next > 28 ? next - 1 : next + 11) : c === 'z' ? next + 1 : low(h.tones[c === '3' ? 1 : 2], root + 1);
    let hold = 1;
    while (i + hold < cells.length && cells[i + hold] === '.' && hold * step < 1.5) hold++;
    t.tone('ebs', n, m, Math.min(hold * step * 0.82, 1.3), g * (n % 4 === 0 ? 0.8 : n % 1 ? 0.64 : 0.72));
  });
}
/** 合いの手。数字 = 和音の音を lo から順に上がった何番目か */
function chime(t, kind, song, from, to, rows, lo, v, len = 0.4) {
  for (const b of range(from, to)) grid(b, pick(rows, b - from), (n, c) => {
    let m = ladder(song, n, lo, Number(c));
    if (kind === 'tranh' && m > 86) m -= 12; // 録音のある高さまで
    if (!rubs(song, n, m)) t.tone(kind, n, m, len, v * (n % 1 ? 0.94 : 1.04));
  });
}
const HIT = { kick: 1, snr: 1, hat: 1, ohat: 1, crash: 1, tomH: 1, tomL: 1 };
/** kit: { 太鼓の名前: 行の配列 }。数字 = 強さ (1〜9)。行の数だけ、小節ごとに形が変わる */
function beat(t, from, to, kit, g = 1) {
  for (const [name, rows] of Object.entries(kit)) for (const b of range(from, to)) grid(b, pick(rows, b - from), (n, c) => {
    const v = (Number(c) / 10) * g;
    if (name === 'sh') t.perc(n % 0.5 === 0 && n % 1 === 0 ? 'shD' : 'shU', n, v);
    else if (name === 'ohat') t.hit('ohat', n, v, { len: 0.42 });
    else if (HIT[name]) t.hit(name, n, v);
    else t.perc(name, n, v, name === 'tb' || name === 'bel' ? { len: 0.5 } : {});
  });
}

/** 5 曲に共通のバンド。s = その曲の刻み方、extra(t, song, 場面, from, to) = その世界の楽器 */
function band(t, h, song, s, extra) {
  const plan = s.plan ?? ['A', 'A2', 'B', 'Q', 'A3', 'C'];
  plan.forEach((part, i) => {
    const a = i * 8, z = a + 8, wide = part === 'B' || part === 'C';
    // 主役
    if (part === 'A') lead(t, song, a, z, 0.74, { oct: 0.4 });
    if (part === 'A2') lead(t, song, a, z, 0.8, { oct: 0.48 });
    if (part === 'B') lead(t, song, a, z, 0.82, { oct: 0.44, third: 0.44 });
    if (part === 'Q') lead(t, song, a, z, 0.78, { oct: 0.44 });
    if (part === 'A3') lead(t, song, a, z, 0.84, { oct: 0.56, third: 0.42 });
    if (part === 'C') lead(t, song, a, z, 0.86, { oct: 0.54, third: 0.44 });
    // 伴奏のピアノとベース
    if (part === 'Q') { pulse(t, song, a, z - 1, s.pulseQ, 0.94); pulse(t, song, z - 1, z, ['44445566'], 1); } else pulse(t, song, a, z, wide ? s.pulseB : s.pulse, part === 'A3' || part === 'C' ? 1.08 : 1);
    bass(t, song, a, z - 1, part === 'Q' ? s.bassQ : wide ? s.bassB : s.bass, part === 'Q' ? 0.94 : 1);
    bass(t, song, z - 1, z, [part === 'Q' ? '1.1.1135' : i === plan.length - 1 ? '1.5.8.5a' : '1.15835a'], 1);
    // ドラム: 7 小節たたいて、8 小節目はおかず
    if (part === 'Q') {
      beat(t, a, z - 1, s.kitQ);
      beat(t, z - 1, z, { kick: ['7.7.7.7.'], snr: ['4.4.4.4.55556677'], hat: ['5.5.....'] });
    } else {
      beat(t, a, z - 1, wide ? s.kitB : s.kit, part === 'A3' || part === 'C' ? 1.05 : 1);
      beat(t, z - 1, z, s.fills[i % s.fills.length]);
      t.hit('crash', a * 4, part === 'A3' ? 0.8 : 0.62);
    }
    extra(t, song, part, a, z);
    // もう一段の層: タンバリン・上のピアノ・合いの手
    beat(h, a, z - 1, { kick: [part === 'Q' ? '4...4...' : '5.5.5.5.'], tb: part === 'Q' ? ['..7...7.', '..7...75'] : ['5.8.5.8.', '558.5.85', '5.8.558.', '558.5585'], sh: ['5464546454645464'], ...(wide ? { ohat: ['.5.5.5.5'] } : {}) });
    beat(h, z - 1, z, { tb: ['5.8.6.6.55667788'], sh: ['54645464'], tomH: ['........5.5.....'], tomL: ['............5.5.'] });
    sing(song, a, z, (e) => { const m = e.m + 12 <= 88 ? e.m + 12 : e.m; h.pno(e.n, m, hop(e.len), 0.62 * accent(e.n), { pan: 0.2 }); });
    pulse(h, song, a, z, wide ? ['.5.5.5.5', '.5.5.555'] : ['..5..5..', '..5..5.5'], 0.9, 12, 0.22);
    if (part !== 'Q') h.hit('crash', a * 4, 0.6);
    extra(h, song, `hot-${part}`, a, z);
  });
}

const tune = (def) => ({ ...def, play(t, h, song) { band(t, h, song, def.style, def.color); } });
const FILLS = [
  { kick: ['7..7....'], hat: ['5.5.....'], snr: ['....7.......7777'], tomH: ['........7.7.....'] },
  { kick: ['7..7..7.'], hat: ['5.5.....'], snr: ['....7...7.77....'], tomL: ['............7.7.'] },
  { kick: ['7..7.7..'], hat: ['5.5.5...'], snr: ['....7.....7.7.77'] },
];

module.exports = {
  // -------------------------------------------------------------------------
  // タイトルとお話: 旅に出る朝。ピチカートとハープが、ピアノのまわりをころころ回る
  // -------------------------------------------------------------------------
  title: tune({
    bpm: 102, seed: 4, hotSeed: 1, mix: {},
    chords: `Eb Cm Ab Bb Eb/G Cm Fm,Bb Eb
      Ab Bb Gm Cm Ab Gm,C Fm Bb
      Eb Cm Ab Bb Eb/G Cm Fm,Bb Eb
      Cm Gm Ab Eb Fm Eb/G Ab Bb
      Ab Bb Gm Cm Ab Adim Eb/Bb,C Fm,Bb
      Eb Cm Ab Bb Eb/G Cm Fm,Bb Eb`,
    melody: `Bb4 C5 Eb5 Eb5 r Bb4 G4/1
      G4 r G4 Bb4 r C5 C5/1
      C5 Eb5 r Eb5 Ab5 r Eb5/1
      D5 D5 r C5 Bb4 r D5/1
      Bb4 Eb5 r Eb5 G5 r Eb5/1
      Eb5 Eb5 r D5 C5 r G4/1
      Ab4 C5 F5 r D5 F5 Bb4 r
      Eb5 Eb5 r G5 Eb5 r r/1
      C5 r C5 Eb5 r Ab5 Eb5/1
      F5 F5 r D5 r Bb4 D5/1
      D5 r D5 G5 r Bb5 Bb5/1
      G5 G5 r Eb5 r C5 Eb5/1
      C5 Eb5 r Ab5 r Ab5 C6/1
      Bb5 r G5 r E5 r G5 r
      Ab5 Ab5 r G5 F5 r C5/1
      F5 r D5 r Bb4 D5 F5 r
      Bb4 C5 Eb5 Eb5 r Bb4 G4/1
      G5 r G5 F5 r Eb5 Eb5/1
      C5 Eb5 r Eb5 Ab5 r C6/1
      D5 D5 r F5 Bb5 r F5/1
      Bb4 Eb5 r Eb5 G5 r Eb5/1
      Eb5 Eb5 r D5 C5 r G4/1
      Ab4 C5 F5 r D5 F5 Bb5 r
      Eb5 r Eb5 r Eb5 r r/1
      C5 Eb5/1 C5 r r G4/1
      Bb4 D5/1 Bb4 r r G4/1
      C5 Eb5 Ab5/1 r Ab5 Eb5/1
      Bb4 r G4 r Bb4 r r/1
      Ab4 C5/1 F5 r r C5/1
      Bb4 Eb5/1 G5 r r Eb5/1
      C5 C5 r Eb5 r Eb5 Ab5/1
      F5 F5 r F5 D5 r r/1
      C5 r C5 Eb5 r Ab5 Eb5/1
      F5 F5 r D5 r Bb4 D5/1
      D5 r D5 G5 r Bb5 Bb5/1
      G5 G5 r Eb5 r C5 Eb5/1
      C5 Eb5 r Ab5 r Ab5 C6/1
      C5 Eb5 r A5 r A5 C6/1
      Bb5 r G5 r E5 r G5 r
      Ab5 r C6 r Bb5 r D5 r
      Bb4 C5 Eb5 Eb5 r Bb4 G4/1
      G5 r G5 F5 r Eb5 Eb5/1
      C5 Eb5 r Eb5 Ab5 r C6/1
      D5 D5 r F5 Bb5 r F5/1
      Bb4 Eb5 r Eb5 G5 r Eb5/1
      Eb5 Eb5 r D5 C5 r G4/1
      Ab4 C5 F5 r D5 F5 Bb5 r
      Eb5 Eb5 r G5 Eb5 r r/1`,
    style: {
      plan: ['A', 'B', 'A2', 'Q', 'C', 'A3'],
      pulse: ['44443444', '44434443', '44443444', '44434454'], pulseB: ['5.44.45.', '5.45.44.', '5.44.45.', '54.54.54'], pulseQ: ['4.4.4.4.', '4.4.4.44'],
      bass: ['1..1..5.', '1..1.35a', '1..1..8.', '1..15.8a'], bassB: ['1.8.1.8.', '1.8.1.5a', '1.8.1.8.', '118.1.5z'], bassQ: ['1...5...', '1..1..5.'],
      kit: { kick: ['7..7..7.', '7..7.7..', '7..7..7.', '7..7.7.6'], snr: ['..7...7.', '..7...7.', '..7...7.', '....7......37...'], hat: ['6354635463546354', '6354635463546354', '6354635463546354', '63546354635463.5'] },
      kitB: { kick: ['7.6.7.6.', '7.6.7.67'], snr: ['..7...7.', '..7...7.', '..7...7.', '....7..3....7..3'], hat: ['6.6.6.6.'], ohat: ['.5.5.5.5'] },
      kitQ: { kick: ['7...6...', '7..56...'], snr: ['..5...5.'], hat: ['5.4.5.4.', '5.4.5.44'], sh: ['4353435343534353'] },
      fills: FILLS,
    },
    color(t, s, part, a, z) {
      if (part === 'A' || part === 'A2' || part === 'A3') chime(t, 'vpz', s, a, z, ['.1.2.1.2', '.1.2.1.3', '.1.2.1.2', '...1..2.0.1.2.3.'], 67, part === 'A' ? 0.6 : 0.68);
      if (part === 'A2' || part === 'A3') chime(t, 'harp', s, a, z, ['........', '......0.1.2.3.4.', '........', '........01234321'], 63, 0.62, 0.8);
      if (part === 'B' || part === 'C') { chime(t, 'harp', s, a, z, ['0.1.2.3.2.1.2.3.', '0.2.1.3.2.4.3.2.'], 60, 0.54, 0.7); chime(t, 'vpz', s, a, z, ['..2...2.', '..2...23'], 65, 0.62); }
      if (part === 'Q') chime(t, 'vpz', s, a, z, ['01213121', '02132132', '01213121', '0213....'], 60, 0.72);
      if (part.startsWith('hot')) chime(t, 'harp', s, a, z, ['............0123', '........4.3.2.3.', '............0123', '........01234543'], 70, 0.7, 0.6);
    },
  }),

  // -------------------------------------------------------------------------
  // なみうちビーチ: 日ざしの下をかけだす。マリンバが、ピアノのすきまで波みたいにころがる
  // -------------------------------------------------------------------------
  beach: tune({
    bpm: 128, seed: 4, hotSeed: 1, mix: {},
    chords: `D D/F# G A A/C# Bm G,A D
      D D/F# G A A/C# Bm G,A D
      G A F#m Bm G F# Bm,E A
      Bm F#m G D Em D/F# G A
      D D/F# G A A/C# Bm G,A D
      G A F#m B Em,Gm D/F#,Bm G,A D`,
    melody: `A4 B4 D5 D5 r A4 F#4 A4
      A4 r A4 F#4 r D5 A4/1
      G4 B4 D5 D5 r E5 D5 B4
      C#5 r C#5 B4 r A4 A4/1
      A4 C#5 E5 E5 r C#5 A4 C#5
      B4 D5 F#5 F#5 r E5 D5/1
      G5 D5 B4 D5 C#5 E5 r G4
      F#4 A4 D5 r D5 r r/1
      A4 B4 D5 D5 r A4 F#4 A4
      D5 r D5 F#5 r E5 D5/1
      G4 B4 D5 D5 r E5 D5 B4
      C#5 r C#5 E5 r A5 A5/1
      A4 C#5 E5 E5 r C#5 A4 C#5
      B4 D5 F#5 F#5 r E5 D5/1
      G5 D5 B4 D5 C#5 E5 r G5
      F#5 r D5 r D5 r r/1
      D5 r D5 B4 r D5 G5/1
      E5 r E5 C#5 r E5 A5/1
      F#5 F#5 r E5 C#5 r A4/1
      B4 C#5 D5 r F#5 r F#5/1
      G5 r G5 F#5 r D5 B4/1
      F#5 r F#5 E5 r C#5 A#4/1
      B4 D5 F#5 r E5 r G#5/1
      A5 A5 r G5 E5 r C#5/1
      B4 D5/1 B4 r r D5/1
      C#5 r C#5 A4 r r F#4/1
      G4 B4 D5/1 r D5 G5/1
      F#5 r D5 r A4 r r/1
      B4 D5 r D5 G5/1 E5/1
      F#5 r D5 r A4/1 D5/1
      B4 D5 r D5 G5 r B5 r
      A5 A5 r A5 E5 r r/1
      A4 B4 D5 D5 r A4 F#4 A4
      D5 r D5 F#5 r E5 D5/1
      G4 B4 D5 D5 r E5 D5 B4
      C#5 r C#5 E5 r A5 A5/1
      A4 C#5 E5 E5 r C#5 A4 C#5
      B4 D5 F#5 F#5 r E5 D5/1
      G5 D5 B4 D5 C#5 E5 r G5
      F#5 r D5 r D5 r r/1
      D5 G5 B5 B5 r A5 G5 D5
      E5 A5 r A5 r E5 C#5/1
      F#5 A5 C#6 C#6 r A5 F#5/1
      D#5 F#5 r B5 r B5 A5 F#5
      G5 r E5 r D5 r Bb4/1
      A4 D5 F#5 r D5 r F#5/1
      G5 F#5 D5 B4 C#5 E5 r G5
      F#5 r D5 r D5 r r/1`,
    style: {
      pulse: ['54445444', '54454454', '54445444', '54454455'], pulseB: ['5..5..5.', '5..5.55.', '5..5..5.', '5.55.55.'], pulseQ: ['4.4.4.4.', '4.44.44.'],
      bass: ['1..1.158', '1..1.35a', '1..1.158', '1.15835a'], bassB: ['18181818', '1818185a', '18181818', '1818153a'], bassQ: ['1..1..5.', '1..1..8.'],
      kit: { kick: ['7..7.7..', '7..7..7.', '7..7.7..', '7..77.7.'], snr: ['..8...8.', '..8...8.', '..8...8.', '....8..3.3..8...'], hat: ['64646464', '64646464', '64646464', '6464646.'], ohat: ['........', '........', '........', '.......5'] },
      kitB: { kick: ['7.7.7.7.', '7.7.7.77'], snr: ['..8...8.', '..8...8.', '..8...8.', '....8..3....8.33'], hat: ['5.5.5.5.'], ohat: ['.5.5.5.5'] },
      kitQ: { kick: ['7...7...', '7..67...'], snr: ['..6...6.'], hat: ['5.5.5.5.', '5.5.5.54'], bgH: ['.4..4..4', '.4.44..4'], bgL: ['...4..4.'] },
      fills: FILLS,
    },
    color(t, s, part, a, z) {
      if (part === 'A') chime(t, 'mar', s, a, z, ['.1.2.1.2', '.1.2....0.1.2.3.', '.1.2.1.2', '......2.3.2.1.0.'], 62, 0.66);
      if (part === 'A2' || part === 'A3') { chime(t, 'mar', s, a, z, ['..1.2.1...1.2.1.', '..1.2...0.1.2.3.', '..1.2.1...1.2.1.', '......2.01234321'], 64, 0.74); chime(t, 'vpz', s, a, z, ['..1...1.', '..1...12'], 67, 0.6); }
      if (part === 'B' || part === 'C') { chime(t, 'mar', s, a, z, ['0.2.1.3.2.1.3.2.', '0.1.2.3.2.3.4.3.'], 62, 0.62); chime(t, 'vpz', s, a, z, ['.1.1.1.1', '.1.1.123'], 67, 0.6); }
      if (part === 'Q') { chime(t, 'mar', s, a, z, ['0.2.1.2.3.2.1.2.', '0.1.2.3.4.3.2.1.'], 60, 0.76); chime(t, 'vpz', s, a, z, ['..1...1.', '......12'], 67, 0.6); }
      if (part.startsWith('hot')) chime(t, 'mar', s, a, z, ['............0123', '........4.3.4.5.', '............3210', '........01234345'], 74, 0.72);
    },
  }),

  // -------------------------------------------------------------------------
  // にぎやかタウン: 商店街をスキップ。4 つ打ちのバスドラムと、ピチカートのかけあい
  // -------------------------------------------------------------------------
  town: tune({
    bpm: 138, seed: 1, hotSeed: 131, mix: { plk: 1.5 },
    chords: `F Dm Bb C Am D Gm,C F
      F Dm Bb C Am D Gm,C F
      Bb Bdim F/C D Gm C F/A,D Gm,C
      Dm Am Bb F Gm F/A Bb C
      F Dm Bb C Am D Gm,C F
      Bb Bdim F/C D Gm,C Am,D Gm,C F`,
    melody: `C5 D5 F5 F5 r C5 A4/1
      D5 r F5 D5 r A4 A4/1
      Bb4 D5 F5 F5 r D5 Bb4/1
      G4 G4 r C5 r E5 E5/1
      E5 r E5 C5 r A4 C5/1
      F#5 F#5 r D5 r A4 D5/1
      Bb4 D5 G5 r E5 D5 C5 r
      F5 r C5 r F4 r r/1
      C5 D5 F5 F5 r C5 A4/1
      A5 r A5 F5 r D5 D5/1
      Bb4 D5 F5 F5 r D5 Bb4/1
      G4 C5 r E5 r G5 G5/1
      E5 r E5 C5 r A4 C5/1
      F#5 F#5 r D5 r A4 D5/1
      Bb4 D5 G5 r E5 G5 Bb5 r
      A5 r F5 r F5 r r/1
      D5 F5 r F5 Bb5 r F5/1
      D5 F5 r F5 B5 r F5/1
      C5 F5 r A5 C6 r A5/1
      F#5 r F#5 A5 r F#5 D5/1
      G5 G5 r F5 D5 r Bb4/1
      E5 E5 r G5 Bb5 r G5/1
      A5 r F5 r F#5 r A5 r
      Bb5 r G5 r E5 r C5 r
      D5 F5/1 D5 r r A4/1
      C5 E5/1 C5 r r A4/1
      Bb4 D5 F5/1 r F5 D5/1
      C5 r A4 r C5 r r/1
      D5 G5/1 D5 r r Bb4/1
      C5 F5/1 C5 r r A4/1
      D5 D5 r F5 r F5 Bb5/1
      G5 G5 r G5 E5 r r/1
      C5 D5 F5 F5 r C5 A4/1
      A5 r A5 F5 r D5 D5/1
      Bb4 D5 F5 F5 r D5 Bb4/1
      G4 C5 r E5 r G5 G5/1
      E5 r E5 C5 r A4 C5/1
      F#5 F#5 r D5 r A4 D5/1
      Bb4 D5 G5 r E5 G5 Bb5 r
      A5 r F5 r F5 r r/1
      F5 Bb5 r Bb5 A5 r F5/1
      F5 B5 r B5 F5 r D5/1
      A5 C6 r C6 A5 r F5/1
      F#5 A5 r C6 A5 r F#5/1
      G5 r Bb5 r G5 r E5 r
      A5 r E5 r F#5 r D5 r
      Bb4 D5 G5 r E5 D5 C5 r
      F5 r C5 r F5 r r/1`,
    style: {
      pulse: ['5.545.54', '5.545.55', '5.545.54', '5.54.545'], pulseB: ['54445444', '54445455'], pulseQ: ['4.4.4.4.', '4.4.4.44'],
      bass: ['1.8.5.8.', '1.8.135a', '1.8.5.8.', '1.8.535a'], bassB: ['18181818', '1818585a', '18181818', '1818135a'], bassQ: ['1.5.1.5.', '1.5.1.5a'],
      kit: { kick: ['7.7.7.7.', '7.7.7.76', '7.7.7.7.', '7.7.7.67'], snr: ['..8...8.', '..8...8.', '..8...8.', '....8.....3.8...'], hat: ['5.5.5.5.'], ohat: ['.4.4.4.4', '.4.4.4.4', '.4.4.4.4', '.4.4.455'] },
      kitB: { kick: ['7..7.7..', '7..7.7.6'], snr: ['..8...8.', '..8...83', '..8...8.', '....8..3.3..8.33'], hat: ['64646464'] },
      kitQ: { kick: ['7...7...', '7...7..6'], snr: ['..6...6.'], hat: ['5454545.', '54545454'] },
      fills: [FILLS[1], FILLS[0], FILLS[2]],
    },
    color(t, s, part, a, z) {
      if (part === 'A') chime(t, 'vpz', s, a, z, ['.1.1.1.1', '.1.1.123', '.1.1.1.1', '...1..3.3.2.1.0.'], 65, 0.72);
      if (part === 'A2' || part === 'A3') chime(t, 'vpz', s, a, z, ['.2.2.2.2', '...2..1.0.1.2.3.', '.2.2.2.2', '...2..2.01234321'], 65, 0.78);
      if (part === 'B' || part === 'C') chime(t, 'vpz', s, a, z, ['0.1.2.3.2.1.2.3.', '4.3.2.1.2.3.2.1.', '0.1.2.3.2.1.2.3.', '4.3.2.3.4.3.4.5.'], 60, 0.7);
      if (part === 'Q') chime(t, 'vpz', s, a, z, ['01213121', '02132132', '01213121', '0.2.1.3.4.3.2.1.'], 58, 0.8);
      if (part.startsWith('hot')) chime(t, 'vpz', s, a, z, ['............0123', '........3.2.3.4.', '............3210', '........01233210'], 72, 0.76);
    },
  }),

  // -------------------------------------------------------------------------
  // よるの おまつり: ちょうちんの下で、みんなで踊る。短調でも、明るい和音をたっぷり。太鼓と、箏に近い弦
  // -------------------------------------------------------------------------
  festival: tune({
    bpm: 126, seed: 1, hotSeed: 141, mix: { plk: 1.5 },
    chords: `Am F G C Am F Dm,G Am
      Am F G C Am F Dm,G Am
      F G C Am F G C E
      F C/E Dm G F C/E F,G E
      Am F G C Am F Dm,G Am
      F G Am C Dm C/E F,G Am`,
    melody: `G4 A4 C5 C5 r A4 G4 A4
      C5 D5 C5 r A4 r C5/1
      D5 D5 r E5 D5 r G4/1
      E5 D5 E5 G5 r E5 G5/1
      A5 A5 r G5 E5 r C5/1
      C5 D5 C5 A4 r C5 A4/1
      A4 C5 D5 r D5 E5 G4 r
      A4 A4 r C5 A4 r r/1
      G4 A4 C5 C5 r A4 G4 A4
      A4 C5 D5 C5 r A5 A5/1
      D5 D5 r E5 D5 r G4/1
      E5 D5 E5 G5 r A5 C6/1
      A5 A5 r G5 E5 r C5/1
      C5 D5 C5 A4 r C5 A4/1
      A4 C5 D5 r D5 E5 G5 r
      A5 A5 r C6 A5 r r/1
      A5 r A5 G5 r E5 C5/1
      D5 E5 G5 r G5 r D5/1
      G5 r G5 E5 r D5 E5/1
      C5 D5 E5 r E5 r A4/1
      A4 C5 r C5 A5 r A5/1
      G5 G5 r A5 G5 r D5/1
      G5 A5 C6 r C6 r G5/1
      E5 r G#5 r B5 r r/1
      A4 C5/1 A4 r r C5/1
      G4 C5/1 E5 r r C5/1
      A4 D5/1 D5 r r A4/1
      D5 r G4 r D5 r r/1
      C5 A5/1 A5 r r C5/1
      C5 G5/1 G5 r r E5/1
      A5 r C5 r D5 r G5 r
      E5 E5 r G#5 B5 r r/1
      G4 A4 C5 C5 r A4 G4 A4
      A4 C5 D5 C5 r A5 A5/1
      D5 D5 r E5 D5 r G4/1
      E5 D5 E5 G5 r A5 C6/1
      A5 A5 r G5 E5 r C5/1
      C5 D5 C5 A4 r C5 A4/1
      A4 C5 D5 r D5 E5 G5 r
      A5 A5 r C6 A5 r r/1
      A5 C6 r C6 A5 r A5/1
      D5 G5 r G5 D5 r G5/1
      A5 A5 r G5 E5 r C5/1
      E5 G5 r C6 r G5 E5/1
      D5 D5 r C5 D5 r A4/1
      G4 C5 E5 r G5 r E5/1
      C5 A4 C5 r D5 E5 D5 r
      A4 A4 r C5 A4 r r/1`,
    style: {
      pulse: ['5.54.54.', '5.54.545', '5.54.54.', '5.545.55'], pulseB: ['54445444', '54454454'], pulseQ: ['4.4.4.4.', '4.44.44.'],
      bass: ['1..1.18.', '1..1.35a', '1..1.18.', '1.1.583a'], bassB: ['1.8.1.8.', '118.1.5a', '1.8.1.8.', '118.535a'], bassQ: ['1..1..5.', '1..1..8.'],
      kit: { kick: ['7..7.7..', '7..77...', '7..7.7..', '7..77.7.'], snr: ['..8...8.', '..8...8.', '..8...8.', '....8..3....8...'], hat: ['64646464'], don: ['6.......', '6.......', '6.......', '6...5...'], tkH: ['........', '..........4.4.4.', '........', '......4.....4.44'], tkL: ['...4....', '...4....', '...4..4.', '........4.......'] },
      kitB: { kick: ['7.7.7.7.', '7.7.7.76'], snr: ['..8...8.', '..8...83'], hat: ['5.5.5.5.'], ohat: ['.5.5.5.5'], don: ['6...5...'], tkH: ['........', '..........4.4.44'] },
      kitQ: { kick: ['7...7...', '7..67...'], snr: ['..6...6.'], hat: ['5.5.5.5.', '5.5.5.54'], tkH: ['...4..4.', '......4.4.4.....'], tkL: ['.4..4..4', '..4.4..4'] },
      fills: [
        { kick: ['7..7....'], hat: ['5.5.....'], snr: ['....8...........'], tkH: ['......6.6.66....'], tkL: ['............6.66'], don: ['6.......'] },
        { kick: ['7..7..7.'], hat: ['5.5.....'], snr: ['....8.......7.77'], tkH: ['........6.6.....'], tkL: ['..........6.....'], don: ['6...6...'] },
        { kick: ['7..7.7..'], hat: ['5.5.5...'], snr: ['....8.....7.7...'], tkL: ['..............66'], don: ['6.......'] },
      ],
    },
    color(t, s, part, a, z) {
      if (part === 'A') chime(t, 'tranh', s, a, z, ['.1.2.1.2', '........2.1.2.3.', '.1.2.1.2', '...2..3.4.3.2.1.'], 62, 0.72, 0.6);
      if (part === 'A2' || part === 'A3') chime(t, 'tranh', s, a, z, ['..1.2.1...1.2.1.', '..1.2...0.1.2.3.', '..1.2.1...1.2.1.', '....2...01234321'], 62, 0.78, 0.6);
      if (part === 'B' || part === 'C') { chime(t, 'tranh', s, a, z, ['0.1.2.3.2.1.2.3.', '4.3.2.1.2.3.2.1.'], 60, 0.68, 0.6); chime(t, 'vpz', s, a, z, ['.1.1.1.1', '.1.1.123'], 67, 0.58); }
      if (part === 'Q') chime(t, 'tranh', s, a, z, ['0.2.1.2.3.2.1.2.', '0.1.2.3.4.3.2.1.'], 57, 0.82, 0.7);
      if (part.startsWith('hot')) chime(t, 'tranh', s, a, z, ['............0123', '........3.2.3.4.', '............3210', '........01233210'], 71, 0.76, 0.5);
    },
  }),

  // -------------------------------------------------------------------------
  // ゆきの くに: 晴れた雪の日の、そりすべり。グロッケンがきらきら、ハープがころころ
  // -------------------------------------------------------------------------
  snow: tune({
    bpm: 122, seed: 4, hotSeed: 1, mix: { plk: 1.2, mal: 1.4 },
    chords: `G D/F# Em C D Em C,D G
      G D/F# Em C D Em C,D G
      C D Bm Em C Cm G/D,E Am,D
      Em Bm C G Am G/B C D
      G D/F# Em C D Em C,D G
      C D Bm Em C,Cm G/D,E Am,D G`,
    melody: `D5 E5 G5 G5 r D5 B4/1
      A4 D5 r D5 F#5 r D5/1
      G5 G5 r F#5 E5 r B4/1
      C5 E5 r E5 G5 r E5/1
      D5 E5 A5 A5 r F#5 D5/1
      G5 G5 r E5 B4 r E5/1
      C5 E5 G5 r F#5 r A4 r
      B4 D5 G5 r G5 r r/1
      D5 E5 G5 G5 r D5 B4/1
      F#5 r F#5 A5 r F#5 D5/1
      G5 G5 r F#5 E5 r B4/1
      C5 E5 r G5 C6 r G5/1
      D5 E5 A5 A5 r F#5 D5/1
      G5 G5 r E5 B4 r E5/1
      C5 E5 G5 r F#5 r A5 r
      G5 G5 r B5 G5 r r/1
      E5 r E5 G5 r C6 G5/1
      F#5 r F#5 A5 r A5 D5/1
      D5 F#5 r F#5 B5 r F#5/1
      G5 G5 r E5 B4 r E5/1
      E5 G5 r G5 C6 r G5/1
      Eb5 G5 r G5 C6 r G5/1
      D5 r G5 r G#5 r B5 r
      C6 r A5 r F#5 r A5 r
      E5 G5/1 E5 r r B4/1
      D5 F#5/1 D5 r r B4/1
      C5 E5 G5/1 r G5 E5/1
      D5 r B4 r D5 r r/1
      C5 E5/1 C5 r r A4/1
      D5 G5/1 D5 r r B4/1
      E5 E5 r G5 r G5 C6/1
      A5 A5 r A5 F#5 r r/1
      D5 E5 G5 G5 r D5 B4/1
      F#5 r F#5 A5 r F#5 D5/1
      G5 G5 r F#5 E5 r B4/1
      C5 E5 r G5 C6 r G5/1
      D5 E5 A5 A5 r F#5 D5/1
      G5 G5 r E5 B4 r E5/1
      C5 E5 G5 r F#5 r A5 r
      G5 G5 r B5 G5 r r/1
      E5 G5 C6 C6 r G5 E5/1
      F#5 A5 r A5 F#5 r D5/1
      D5 F#5 B5 B5 r F#5 D5/1
      G5 G5 r B5 G5 r E5/1
      G5 r E5 r Eb5 r C5 r
      D5 r G5 r G#5 r B5 r
      A5 r E5 r F#5 D5 A4 r
      G5 r G5 r G5 r r/1`,
    style: {
      pulse: ['54445444', '54445445', '54445444', '54454454'], pulseB: ['5.45.45.', '5.45.455', '5.45.45.', '5.45.545'], pulseQ: ['4.4.4.4.', '4.4.4.44'],
      bass: ['1..1.158', '1..1..5a', '1..1.158', '1.1.535a'], bassB: ['1.8.1.8.', '1.8.185a', '1.8.1.8.', '118.535a'], bassQ: ['1..1..5.', '1..1..8.'],
      kit: { kick: ['7..7.7..', '7..7..7.', '7..7.7..', '7..77.7.'], snr: ['..8...8.', '..8...8.', '..8...8.', '....8..3....8...'], hat: ['64646464'], bel: ['4.6.4.6.', '4.6.4.6.', '4.6.4.6.', '4.6.4.65'] },
      kitB: { kick: ['7.7.7.7.', '7.7.7.76'], snr: ['..8...8.', '..8...8.', '..8...8.', '....8..3....8.33'], hat: ['5.5.5.5.'], ohat: ['.5.5.5.5'], bel: ['4.6.4.6.'] },
      kitQ: { kick: ['7...7...', '7..67...'], snr: ['..6...6.'], hat: ['5.5.5.5.', '5.5.5.54'], bel: ['56565656'] },
      fills: [FILLS[2], FILLS[0], FILLS[1]],
    },
    color(t, s, part, a, z) {
      if (part === 'A') chime(t, 'harp', s, a, z, ['.1.2.1.2', '.1.2....0.1.2.3.', '.1.2.1.2', '......2.3.2.1.0.'], 62, 0.68, 0.7);
      if (part === 'A2' || part === 'A3') { chime(t, 'harp', s, a, z, ['..1.2.1...1.2.1.', '..1.2...0.1.2.3.', '..1.2.1...1.2.1.', '......2.01234321'], 64, 0.74, 0.7); chime(t, 'glk', s, a, z, ['0.......', '......1.', '0.......', '....2.1.'], 84, 0.52, 1); }
      if (part === 'B' || part === 'C') { chime(t, 'harp', s, a, z, ['0.1.2.3.2.1.2.3.', '0.2.1.3.2.4.3.2.'], 60, 0.62, 0.7); chime(t, 'glk', s, a, z, ['..1...2.', '..2...1.'], 84, 0.5, 0.8); }
      if (part === 'Q') { chime(t, 'harp', s, a, z, ['0.2.1.2.3.2.1.2.', '0.1.2.3.4.3.2.1.'], 59, 0.76, 0.8); chime(t, 'glk', s, a, z, ['....1...', '......2.'], 84, 0.5, 1); }
      if (part.startsWith('hot')) chime(t, 'glk', s, a, z, ['............0123', '........3.2.3.4.', '............3210', '........01233210'], 84, 0.56, 0.6);
    },
  }),
};
