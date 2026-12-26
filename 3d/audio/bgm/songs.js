// みくちゃんの旅の 5 曲。作曲・編曲はすべてこのゲームのためのオリジナル。
// どの曲も「みくちゃん」の 4 つの音 (ソ・ラ・ド・ソ) の節で始まる。調・速さ・弾き方だけが変わる。
// play(t, h, song): t = 本体、h = にじスターと高速のときに重なる層。b は小節 (0 始まり)
const { touch, below, low } = require('./score.js');

const range = (a, b) => Array.from({ length: b - a }, (_, i) => a + i);
const sing = (song, from, to, fn) => song.notes.slice(from, to).flat().forEach(fn);

/** 旋律の 1 オクターブ上を、そっと重ねる。録音のある高さ (88) をこえる音は重ねない */
const high = (t, n, e, v) => { if (e.m + 12 <= 88) t.pno(n, e.m + 12, Math.min(e.len, 1.2) * 0.8, v); };

/** ピアノの合いの手。cells: 小節ごとの [拍, 長さ, 強さ] を順にくり返す */
function comp(t, song, from, to, cells, g = 1, top = 4) {
  for (const b of range(from, to)) {
    for (const [x, len, v] of cells[(b - from) % cells.length]) {
      const n = b * 4 + x;
      song.at(x % 1 >= 0.5 ? n + 0.5 : n).voice.slice(0, top).forEach((m, j) => t.pno(t.sw(n), m, len, v * g, { lag: j * 28 }));
    }
  }
}
/** 和音をばらして、8 分音符でころころ弾く */
function ripple(play, t, song, from, to, order, v, up = 12, len = 0.9) {
  for (const b of range(from, to)) for (let i = 0; i < 8; i++) {
    const k = order[(i + (b % 2) * 3) % order.length];
    if (k === null) continue;
    const n = b * 4 + i / 2;
    play(t.sw(n), song.at(n).voice[k] + up, len, v * (i % 4 ? 0.88 : 1.05));
  }
}
/** 盛り上げの層: ライドの刻み・タンバリン・シェイカー・ビブラフォンの飾り */
function lift(h, song, { up = 12, bells = false } = {}) {
  for (const b of range(0, song.bars)) {
    const o = b * 4;
    for (let i = 0; i < 8; i++) {
      h.ride(h.sw(o + i / 2), i % 2 ? 0.42 : 0.66);
      h.perc(i % 2 ? 'shU' : 'shD', h.sw(o + i / 2), i % 4 === 2 ? 0.75 : 0.5);
    }
    for (const x of [1, 3]) h.perc(bells ? 'bel' : 'tbH', o + x, 0.8, { len: 0.8 });
    if (b % 2) h.perc(bells ? 'bel' : 'tbS', h.sw(o + 3.5), 0.45, { len: 0.4 });
    for (const x of [0, 2]) h.kick(o + x, 0.5);
    const v = song.at(o + 2).voice;
    if (b % 2) [0, 1, 2, 3].forEach((k) => h.vib(h.sw(o + 2 + k / 2), v[k] + up, 1, 0.5 + k * 0.04));
    else h.vib(h.sw(o + 2.5), v[3] + up, 1.4, 0.45);
    if (b % 8 === 0) h.crash(o, 0.6);
    if (b % 8 === 7) for (let i = 0; i < 6; i++) h.tap(o + 2 + i / 3, 0.35 + i * 0.06);
  }
}

module.exports = {
  // -------------------------------------------------------------------------
  // タイトルとお話: ひだまりの棚の上。ピアノがそっと歌い、ビブラフォンが こたえる
  // -------------------------------------------------------------------------
  title: {
    bpm: 102, swing: 0.56, seed: 12, mix: {},
    chords: `EbM7 Cm7 AbM7 Bb7 Gm7n Cm7 Fm7,Bb7 Eb6
      AbM7 Bb7 Gm7n Cm7 AbM7 Gm7n,C7 Fm7 Bbsus,Bb7
      EbM7 Cm7 AbM7 Bb7 Gm7n Cm7 Fm7,Bb7 Eb6,Bbsus`,
    melody: `Bb4/1 C5/1 Eb5/1.5 Bb4/.5
      G4/1.5 Bb4/.5 C5/2
      C5/1 Eb5/1 G5/1.5 Eb5/.5
      D5/1 C5/1 Bb4/2
      Bb4/1 C5/1 F5/1 D5/1
      Eb5/1.5 D5/.5 C5/1 G4/1
      Ab4/1 C5/1 D5/1 F5/1
      Eb5/3 r/1
      C5/1.5 Eb5/.5 G5/2
      F5/1 D5/1 Bb4/2
      D5/1.5 F5/.5 Bb5/2
      G5/1 Eb5/1 C5/2
      C5/1 Eb5/1 Ab5/1 G5/1
      F5/2 E5/2
      Ab5/1 G5/.5 F5/.5 C5/2
      F5/1 Eb5/1 D5/1 Bb4/1
      Bb4/1 C5/1 Eb5/1.5 Bb4/.5
      G5/1.5 F5/.5 Eb5/2
      C5/1 Eb5/1 G5/1.5 C6/.5
      Bb5/1 Ab5/1 F5/2
      Bb4/1 C5/1 F5/1 D5/1
      Eb5/1.5 D5/.5 C5/1 G4/1
      Ab4/1 C5/1 D5/1 F5/1
      Eb5/2 r/2`,
    play(t, h, song) {
      sing(song, 0, 8, (e) => t.pno(t.sw(e.n), e.m, e.len, touch(e, 0.62)));
      sing(song, 8, 16, (e) => { t.vib(t.sw(e.n), e.m, e.len, touch(e, 0.6)); if (e.len >= 1) t.pno(t.sw(e.n), below(song, e), e.len, 0.36); });
      sing(song, 16, 24, (e) => { t.pno(t.sw(e.n), e.m, e.len, touch(e, 0.64)); if (e.len >= 1) t.vib(t.sw(e.n), below(song, e), e.len, 0.36); });
      ripple(t.pno, t, song, 0, 24, [0, 2, 1, 3, 2, 1], 0.33, 0, 1.2);
      for (const [n, k] of [[14, 2], [14.5, 3], [30, 1], [30.5, 2], [31, 3], [94, 1], [94.5, 2], [95, 3]]) t.vib(t.sw(n), song.at(n).voice[k] + 12, 1.6, 0.42);
      for (const b of range(0, 24)) {
        const o = b * 4;
        t.ub(o, low(song.at(o), 0), 1.9, 0.72);
        t.ub(o + 2, song.at(o) === song.at(o + 2) || song.at(o).root === song.at(o + 2).root ? low(song.at(o + 2), 2, 31) : low(song.at(o + 2), 0), 1.5, 0.62);
        if (b % 2) t.ub(t.sw(o + 3.5), low(song.at(o + 4), 0) + (b % 4 === 1 ? 2 : -1), 0.4, 0.45);
        t.kick(o, 0.42);
        t.pedal(o + 1, 0.55);
        t.pedal(o + 3, 0.6);
        for (const x of [0.5, 1.5, 2.5, 3.5]) t.perc('shU', t.sw(o + x), 0.3);
        t.tap(o + 1, 0.3);
        t.tap(o + 3, 0.34);
        if (b % 8 === 7) t.fill(o + 2, 0.45);
        if (b % 8 === 0) t.perc('tri', o, 0.3);
      }
      t.stir(0, 96, 0.55);
      lift(h, song);
    },
  },

  // -------------------------------------------------------------------------
  // なみうちビーチ: 波うちぎわの、軽いボサノバ。はねずに、さらさら進む
  // -------------------------------------------------------------------------
  beach: {
    bpm: 128, swing: 0.5, seed: 22, mix: {},
    chords: `DM7 D6 Em7 A7 F#m7n Bm7 Em7,A7 D6
      DM7 D6 Em7 A7 F#m7n Bm7 Em7,A7 D6
      GM7 A7 F#m7n Bm7 GM7 F#7 Bm7,E7 Asus,A7
      DM7 D6 Em7 A7 F#m7n Bm7 Em7,A7 D6,A7`,
    melody: `A4/.5 B4/.5 D5/1 r/.5 A4/1 F#4/.5
      A4/1.5 F#4/.5 E4/1 F#4/1
      G4/.5 B4/.5 D5/1 r/.5 E5/1 D5/.5
      C#5/1.5 B4/.5 A4/2
      A4/.5 C#5/.5 E5/1 r/.5 C#5/1 A4/.5
      B4/.5 D5/.5 F#5/1.5 E5/.5 D5/1
      E5/1 D5/.5 B4/.5 C#5/.5 E5/1 G4/.5
      F#4/1 A4/.5 D5/1.5 r/1
      A4/.5 B4/.5 D5/1 r/.5 A4/1 F#4/.5
      D5/1.5 F#5/.5 E5/1 D5/1
      G4/.5 B4/.5 D5/1 r/.5 E5/1 D5/.5
      C#5/1.5 E5/.5 A5/2
      A4/.5 C#5/.5 E5/1 r/.5 C#5/1 A4/.5
      B4/.5 D5/.5 F#5/1.5 E5/.5 D5/1
      E5/1 D5/.5 B4/.5 C#5/.5 E5/1 G5/.5
      F#5/.5 D5/2 r/1.5
      D5/1.5 B4/.5 F#5/2
      E5/1 C#5/.5 E5/.5 G5/2
      F#5/1 E5/.5 C#5/.5 A4/2
      B4/.5 C#5/.5 D5/1 F#5/2
      G5/1.5 F#5/.5 D5/2
      F#5/1 E5/.5 C#5/.5 A#4/2
      B4/1 D5/1 E5/1 G#5/1
      A5/1.5 G5/.5 E5/1 C#5/1
      A4/.5 B4/.5 D5/1 r/.5 A4/1 F#4/.5
      D5/1.5 F#5/.5 E5/1 D5/1
      G4/.5 B4/.5 D5/1 r/.5 E5/1 D5/.5
      C#5/1.5 E5/.5 A5/2
      A4/.5 C#5/.5 E5/1 r/.5 C#5/1 A4/.5
      B4/.5 D5/.5 F#5/1.5 E5/.5 D5/1
      E5/1 D5/.5 B4/.5 C#5/.5 E5/1 G5/.5
      F#5/.5 D5/1.5 r/2`,
    play(t, h, song) {
      sing(song, 0, 16, (e) => { t.pno(e.n, e.m, Math.min(e.len, 1.2), touch(e, 0.66)); high(t, e.n, e, 0.44); if (e.n >= 32) t.vib(e.n, below(song, e), e.len, 0.42); });
      sing(song, 16, 24, (e) => { t.vib(e.n, e.m, e.len, touch(e, 0.68)); if (e.len >= 1) t.vib(e.n, below(song, e), e.len, 0.42); });
      sing(song, 24, 32, (e) => { t.pno(e.n, e.m, Math.min(e.len, 1.2), touch(e, 0.7)); high(t, e.n, e, 0.48); t.vib(e.n, e.m, e.len, 0.46); });
      comp(t, song, 0, 16, [[[0, 0.4, 0.46], [1.5, 0.4, 0.5], [3, 0.6, 0.48]], [[0.5, 0.4, 0.44], [2, 0.4, 0.5], [3.5, 0.8, 0.46]]], 0.95);
      comp(t, song, 16, 24, [[[0, 1.2, 0.48], [1.5, 0.4, 0.5], [2.5, 0.4, 0.46], [3.5, 0.6, 0.48]]], 1);
      ripple(t.pno, t, song, 16, 24, [null, 0, 2, 3, null, 1, 3, 2], 0.34, 12, 0.5);
      comp(t, song, 24, 32, [[[0, 0.4, 0.48], [1.5, 0.4, 0.52], [3, 0.6, 0.5]], [[0.5, 0.4, 0.46], [2, 0.4, 0.52], [3.5, 0.8, 0.48]]], 1);
      for (const b of range(0, 32)) {
        const o = b * 4, same = song.at(o).root === song.at(o + 2).root;
        t.ub(o, low(song.at(o), 0), 1.35, 0.82);
        t.ub(o + 1.5, low(song.at(o), 2, 31), 0.42, 0.6);
        t.ub(o + 2, same ? low(song.at(o), 2, 31) : low(song.at(o + 2), 0), 1.35, 0.76);
        t.ub(o + 3.5, same ? low(song.at(o), 0) : low(song.at(o + 2), 2, 31), 0.42, 0.6);
        for (let i = 0; i < 8; i++) { t.hat(o + i / 2, i % 2 ? 0.26 : 0.4); t.perc(i % 2 ? 'shU' : 'shD', o + i / 2, i % 4 === 2 ? 0.55 : 0.36); }
        for (const x of b % 2 ? [1, 2.5] : [0, 1.5, 3]) t.rim(o + x, 0.42);
        t.kick(o, 0.55); t.kick(o + 1.5, 0.3); t.kick(o + 2, 0.5); t.kick(o + 3.5, 0.3);
        for (const [k, x, v] of [['cgM', 1, 0.35], ['cgO', 3, 0.42], ['cgO', 3.5, 0.5]]) t.perc(k, o + x, v);
        if (b % 8 === 7) for (const [k, x] of [['cgO', 2], ['cgO', 2.5], ['cgL', 3], ['cgL', 3.5]]) t.perc(k, o + x, 0.6);
        if (b % 8 === 0) t.perc('tri', o, 0.35);
      }
      lift(h, song);
    },
  },

  // -------------------------------------------------------------------------
  // にぎやかタウン: 商店街をおさんぽ。小さなピアノトリオ (はねは ひかえめ)
  // -------------------------------------------------------------------------
  town: {
    bpm: 138, swing: 0.57, seed: 31, mix: {},
    chords: `F6 Dm7 Gm7 C7 Am7n D7 Gm7,C7 F6
      F6 Dm7 Gm7 C7 Am7n D7 Gm7,C7 F6
      BbM7 Bdim F6 D7 Gm7 C7 Am7n,D7 Gm7,C7
      F6 Dm7 Gm7 C7 Am7n D7 Gm7,C7 F6,C7`,
    melody: `C5/.5 D5/.5 F5/1 C5/1 A4/1
      D5/1 F5/.5 D5/.5 A4/2
      Bb4/.5 D5/.5 F5/1 D5/1 Bb4/1
      G4/1 Bb4/.5 D5/.5 E5/1.5 r/.5
      E5/.5 G5/.5 E5/1 C5/1 A4/1
      F#5/1.5 D5/.5 A4/1 C5/1
      Bb4/1 D5/1 E5/.5 D5/.5 C5/1
      F5/1 C5/.5 F4/.5 r/2
      C5/.5 D5/.5 F5/1 C5/1 A4/1
      A5/1 F5/.5 D5/.5 C5/2
      Bb4/.5 D5/.5 F5/1 D5/1 Bb4/1
      G4/1 Bb4/.5 D5/.5 G5/1.5 r/.5
      E5/.5 G5/.5 E5/1 C5/1 A4/1
      F#5/1.5 D5/.5 A4/1 C5/1
      Bb4/1 D5/1 E5/.5 G5/.5 Bb5/1
      A5/.5 F5/1 r/2.5
      D5/1 F5/1 A5/1.5 F5/.5
      G#5/1 F5/1 D5/2
      C5/.5 D5/.5 F5/1 A5/2
      F#5/1 A5/.5 F#5/.5 D5/2
      G5/1 F5/.5 D5/.5 Bb4/2
      E5/1 G5/1 Bb5/1.5 G5/.5
      A5/1 E5/1 F#5/1 C5/1
      D5/.5 F5/.5 Bb5/1 G5/.5 E5/.5 C5/1
      C5/.5 D5/.5 F5/1 C5/1 A4/1
      A5/1 F5/.5 D5/.5 C5/2
      Bb4/.5 D5/.5 F5/1 D5/1 Bb4/1
      G4/1 Bb4/.5 D5/.5 G5/1.5 r/.5
      E5/.5 G5/.5 E5/1 C5/1 A4/1
      F#5/1.5 D5/.5 A4/1 C5/1
      Bb4/1 D5/1 E5/.5 G5/.5 Bb5/1
      A5/.5 F5/1 r/2.5`,
    play(t, h, song) {
      const short = (e) => (e.len <= 0.5 ? 0.3 : e.len * 0.8);
      sing(song, 0, 32, (e) => {
        const b = Math.floor(e.n / 4);
        t.pno(t.sw(e.n), e.m, short(e), touch(e, b < 8 ? 0.68 : 0.72));
        if (b >= 16 && b < 24 && e.len >= 1) t.pno(t.sw(e.n), below(song, e), short(e), 0.5);
        if (b >= 24) high(t, t.sw(e.n), e, 0.46);
      });
      const cells = [[[1, 0.3, 0.46], [2.5, 0.9, 0.48]], [[0.5, 0.3, 0.42], [2, 0.4, 0.48], [3.5, 0.5, 0.46]]];
      comp(t, song, 0, 16, cells, 0.95);
      comp(t, song, 16, 24, [[[0.5, 0.4, 0.48], [1.5, 0.4, 0.46], [3, 0.7, 0.48]]], 1);
      comp(t, song, 24, 32, cells, 1.05);
      // 弾き終わりのすきまに、ひとこと
      for (const [n, ks] of [[30, [0, 1, 2]], [62, [1, 2, 3]], [126, [0, 2, 3]]]) ks.forEach((k, i) => t.pno(t.sw(n + i / 2), song.at(n).voice[k] + 12, 0.35, 0.55 + i * 0.05));
      for (const b of range(0, 32)) {
        const o = b * 4;
        for (let i = 0; i < 4; i++) { // 歩くベース。4 拍目は、つぎの和音の半音となりから入る
          const c = song.at(o + i), next = low(song.at(o + 4), 0);
          const halves = song.at(o).root !== song.at(o + 2).root;
          const m = i === 3 ? (next + (b % 2 ? 1 : -1)) : halves ? low(c, i % 2 ? 2 : 0) : low(c, [0, 1, 2][i], i ? 31 : 29);
          t.ub(o + i, Math.max(28, m), 0.88, i % 2 ? 0.78 : 0.86);
        }
        if (b % 4 === 2) t.ub(t.sw(o + 2.5), low(song.at(o + 2), 2, 31), 0.25, 0.45);
        for (let i = 0; i < 4; i++) { t.hat(o + i, i % 2 ? 0.5 : 0.34); if (i % 2) t.hat(t.sw(o + i + 0.5), 0.26); }
        t.pedal(o + 1, 0.6); t.pedal(o + 3, 0.6);
        t.tap(o + 1, 0.42); t.tap(o + 3, 0.46); if (b % 2) t.tap(t.sw(o + 2.5), 0.26);
        t.kick(o, 0.5); t.kick(o + 2, 0.44); if (b % 4 === 3) t.kick(t.sw(o + 3.5), 0.34);
        if (b >= 16 && b < 24) { t.ride(o, 0.4); t.ride(o + 2, 0.4); }
        if (b % 8 === 7) t.fill(o + 2, 0.75);
        if (b % 8 === 0) t.crash(o, 0.3);
      }
      t.stir(0, 128, 0.6);
      lift(h, song);
    },
  },

  // -------------------------------------------------------------------------
  // よるの おまつり: ちょうちんの下を小走り。ヨナ抜きの節に、太鼓と鉦の合いの手
  // -------------------------------------------------------------------------
  festival: {
    bpm: 126, swing: 0.5, seed: 41, mix: {},
    chords: `Am7n FM7 G6 Em7n Am7n FM7 Dm7,Gsus Am7n
      Am7n FM7 G6 Em7n Am7n FM7 Dm7,Gsus Am7n
      FM7 G6 Em7n Am7n FM7 G6 C6 E7
      Am7n FM7 G6 Em7n Am7n FM7 Dm7,Gsus Am7n`,
    melody: `G4/.5 A4/.5 C5/1 G4/.5 A4/1.5
      C5/.5 D5/.5 E5/1 C5/1 A4/1
      D5/1 E5/.5 D5/.5 G4/2
      E5/1 D5/.5 E5/.5 G5/2
      A5/1 G5/.5 E5/.5 C5/1 A4/1
      C5/1 D5/.5 C5/.5 A4/1 G4/1
      A4/.5 C5/.5 D5/1 D5/.5 E5/.5 G4/1
      A4/2 r/2
      G4/.5 A4/.5 C5/1 G4/.5 A4/1.5
      E5/1 G5/.5 E5/.5 D5/.5 C5/1.5
      D5/1 E5/.5 D5/.5 G4/2
      E5/1 D5/.5 E5/.5 G5/2
      A5/1 G5/.5 E5/.5 C5/1 A4/1
      C5/1 D5/.5 C5/.5 A4/1 G4/1
      A4/.5 C5/.5 D5/1 E5/.5 D5/.5 C5/1
      A4/1 C5/.5 A4/1 r/1.5
      A5/1.5 G5/.5 E5/1 C5/1
      D5/.5 E5/.5 G5/1 D5/2
      G5/1.5 E5/.5 D5/1 E5/1
      C5/.5 D5/.5 E5/1 A4/2
      A4/.5 C5/.5 E5/1 A5/2
      G5/1 A5/.5 G5/.5 D5/2
      G5/.5 A5/.5 C6/1 G5/2
      E5/1 G#5/1 B5/1 r/1
      G4/.5 A4/.5 C5/1 G4/.5 A4/1.5
      E5/1 G5/.5 E5/.5 D5/.5 C5/1.5
      D5/1 E5/.5 D5/.5 G4/2
      E5/1 D5/.5 E5/.5 G5/2
      A5/1 G5/.5 E5/.5 C5/1 A4/1
      C5/1 D5/.5 C5/.5 A4/1 G4/1
      A4/.5 C5/.5 D5/1 E5/.5 D5/.5 C5/1
      A4/1 C5/.5 A4/1 r/1.5`,
    play(t, h, song) {
      const len = (e) => Math.min(e.len, 1.4) * 0.85;
      sing(song, 0, 32, (e) => {
        const b = Math.floor(e.n / 4);
        if (b < 16 || b >= 24) {
          t.pno(e.n, e.m, len(e), touch(e, 0.7));
          high(t, e.n, e, 0.5);
          if (e.len >= 1 && b >= 8) t.pno(e.n - 0.09, e.m + 14, 0.08, 0.3); // 前打音
          if (b >= 24) t.vib(e.n, e.m, e.len, 0.44);
        } else {
          t.vib(e.n, e.m, e.len, touch(e, 0.7));
          if (e.len >= 1) t.pno(e.n, below(song, e), e.len, 0.42);
        }
      });
      const cells = [[[0.5, 0.3, 0.48], [1.5, 0.3, 0.48], [3, 0.5, 0.5]], [[0.5, 0.3, 0.46], [2, 0.3, 0.5], [3.5, 0.4, 0.5]]];
      comp(t, song, 0, 16, cells, 1);
      comp(t, song, 16, 24, [[[0, 0.9, 0.5], [1.5, 0.4, 0.5], [3, 0.7, 0.5]]], 1);
      comp(t, song, 24, 32, cells, 1.05);
      for (const [n, ks] of [[30, [3, 2, 0]], [62.5, [1, 2, 3]], [94.5, [1, 2, 3]], [126.5, [3, 2, 1]]]) ks.forEach((k, i) => t.vib(n + i / 2, song.at(n).voice[k] + 12, 1, 0.5));
      for (const b of range(0, 32)) {
        const o = b * 4, two = song.at(o).root !== song.at(o + 2).root;
        for (const [x, s, l, v] of [[0, 0, 1.3, 0.86], [1.5, 0, 0.42, 0.6], [2, two ? 0 : 2, 0.9, 0.8], [3, two ? 2 : 0, 0.45, 0.66], [3.5, two ? 0 : 2, 0.42, 0.6]]) t.ub(o + x, low(song.at(o + x), s, s ? 31 : 28), l, v);
        t.kick(o, 0.7); t.kick(o + 1.5, 0.4); t.kick(o + 2, 0.58);
        for (const [k, x, v] of [['cgL', 0, 0.75], ['cgO', 1, 0.45], ['cgO', 1.5, 0.55], ['cgL', 2, 0.65], ['cgO', 3, 0.6], ['cgO', 3.5, 0.45]]) t.perc(k, o + x, v);
        for (const [x, k, v] of [[0, 'tri', 0.2], [1, 'trM', 0.34], [1.5, 'trM', 0.26], [2, 'trM', 0.34], [3, 'trM', 0.34], [3.5, 'trM', 0.26]]) t.perc(k, o + x, v, { len: 0.7 });
        for (let i = 0; i < 8; i++) t.hat(o + i / 2, i % 4 === 2 ? 0.46 : 0.28);
        t.rim(o + 1, 0.36); t.rim(o + 3, 0.4);
        if (b % 4 === 3) for (const x of [2.5, 3.25]) t.perc('wod', o + x, 0.4);
        if (b % 8 === 7) for (const [x, k] of [[2, 'cgO'], [2.25, 'cgO'], [2.5, 'cgO'], [3, 'cgL'], [3.25, 'cgL'], [3.5, 'cgL']]) t.perc(k, o + x, 0.7);
        if (b % 8 === 0) t.crash(o, 0.32);
      }
      lift(h, song);
    },
  },

  // -------------------------------------------------------------------------
  // ゆきの くに: ビブラフォンの粉雪から始まり、だんだん ぎゅっと あたたかくなる
  // -------------------------------------------------------------------------
  snow: {
    bpm: 122, swing: 0.5, seed: 51, mix: {},
    chords: `GM7 Bm7n Em7 CM7 Bm7n Em7 Am7,D7 G6
      GM7 Bm7n Em7 CM7 Bm7n Em7 Am7,D7 G6
      CM7 D7 Bm7n Em7 CM7 Cm6 G6,E7 Am7,D7
      GM7 Bm7n Em7 CM7 Bm7n Em7 Am7,D7 G6,D7`,
    melody: `D5/1 E5/1 G5/1 D5/1
      B4/1.5 D5/.5 F#5/2
      G5/1 F#5/.5 E5/.5 B4/2
      C5/1 E5/1 G5/2
      D5/1 E5/1 A5/1 F#5/1
      G5/1.5 E5/.5 B4/2
      C5/1 E5/1 F#5/1 C5/1
      B4/3 r/1
      D5/1 E5/1 G5/1 D5/1
      F#5/1.5 A5/.5 D5/2
      G5/1 F#5/.5 E5/.5 B4/2
      C5/1 E5/1 G5/2
      D5/1 E5/1 A5/1 F#5/1
      G5/1.5 E5/.5 B4/2
      C5/1 E5/1 F#5/1 A5/1
      G5/3 r/1
      E5/1.5 G5/.5 B5/2
      A5/1 F#5/1 D5/2
      D5/1 F#5/1 A5/1.5 F#5/.5
      G5/1 E5/1 B4/2
      C5/1 E5/1 G5/1 B5/1
      A5/1.5 G5/.5 Eb5/2
      D5/1 G5/1 G#5/1 B5/1
      A5/1 E5/1 F#5/1 A5/1
      D5/1 E5/1 G5/1 D5/1
      F#5/1.5 A5/.5 D5/2
      G5/1 F#5/.5 E5/.5 B4/2
      C5/1 E5/1 G5/2
      D5/1 E5/1 A5/1 F#5/1
      G5/1.5 E5/.5 B4/2
      C5/1 E5/1 F#5/1 A5/1
      G5/2 r/2`,
    play(t, h, song) {
      sing(song, 0, 32, (e) => {
        const b = Math.floor(e.n / 4);
        if (b < 16) t.vib(e.n, e.m, e.len + 0.3, touch(e, 0.66));
        else t.pno(e.n, e.m, e.len, touch(e, 0.68));
        if (b >= 8 && b < 16 && e.len >= 1) t.pno(e.n, below(song, e), e.len, 0.42);
        if (b >= 16 && b < 24 && e.len >= 1) t.pno(e.n, below(song, e), e.len, 0.5);
        if (b >= 24) { t.vib(e.n, e.m, e.len, 0.52); high(t, e.n, e, 0.42); }
      });
      ripple(t.pno, t, song, 0, 32, [0, 2, 3, 1, 2, 3, 1, 3], 0.4, 12, 0.7);
      comp(t, song, 0, 16, [[[0, 1.8, 0.42], [2, 1.6, 0.38]]], 1);
      comp(t, song, 16, 32, [[[0, 1.4, 0.48], [1.5, 0.4, 0.44], [2.5, 1.2, 0.46]]], 1);
      ripple(t.vib, t, song, 16, 24, [3, null, null, 1, null, null, 2, null], 0.36, 12, 1.4);
      for (const b of range(0, 32)) {
        const o = b * 4, two = song.at(o).root !== song.at(o + 2).root;
        t.ub(o, low(song.at(o), 0), 1.4, 0.8);
        t.ub(o + 1.5, low(song.at(o), two ? 0 : 2, 31), 0.45, 0.56);
        t.ub(o + 2, two ? low(song.at(o + 2), 0) : low(song.at(o), 0), 1.4, 0.74);
        t.ub(o + 3.5, low(song.at(o + 2), 2, 31), 0.42, 0.52);
        t.kick(o, 0.5); t.kick(o + 2, 0.42);
        for (let i = 0; i < 8; i++) t.perc(i % 2 ? 'shU' : 'shD', o + i / 2, i % 4 === 2 ? 0.5 : 0.32);
        t.perc('bel', o + 1, 0.3, { len: 0.7 }); t.perc('bel', o + 3, 0.34, { len: 0.7 });
        t.tap(o + 1, 0.34); t.tap(o + 3, 0.4); if (b % 2) t.tap(o + 2.5, 0.24);
        if (b >= 16) for (let i = 0; i < 4; i++) t.hat(o + i, i % 2 ? 0.4 : 0.26);
        if (b % 4 === 0) t.perc('tri', o, 0.32);
        if (b % 8 === 7) t.fill(o + 2, 0.55);
      }
      t.stir(0, 128, 0.6);
      lift(h, song, { bells: true });
    },
  },
};
