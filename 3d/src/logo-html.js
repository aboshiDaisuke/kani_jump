// ロゴの HTML を作る。プログラムを読みこむ前の 読みこみ画面にも出したいので、
// vite.config.js が index.html の data-logo の所へ、組み立てのときに書きこむ。

// 色は、みくちゃんの 3 色 [上, 下, 横の面, ぬい目]
const RED = ['#ee4a43', '#c3161c', '#7d0a10', '#ffd9cf'];
const YELLOW = ['#ffe27a', '#f4b81c', '#a56a05', '#fff8dc'];
const PINK = ['#ffb9c7', '#f07f98', '#a93d58', '#fff0f3'];
/** 大きさ・傾き・ベースラインの上げ下げ (弓なりに並べる)・前の文字へ寄せる量 */
export const SHAPE = [
  { tint: RED, size: 1.2, turn: -7, up: -0.06 },
  { tint: YELLOW, size: 0.96, turn: -4, up: 0.05, pull: 0.03 },
  { tint: PINK, size: 1.02, turn: -1, up: 0.1 },
  { tint: RED, size: 0.98, turn: 2, up: 0.1 },
  { tint: YELLOW, size: 1, turn: 4, up: 0.05 },
  { tint: PINK, size: 1.18, turn: 5, up: -0.03, pull: 0.17 },
];
export const EDGE = 74; // 台紙になる白いフェルトの、文字からはみ出す幅

const letter = (glyph, { tint: [top, bottom, side, seam], size, turn, up, pull = 0 }, i, felt, key) => {
  const id = `logo${key}-${i}`;
  const [x, y, w, h] = glyph.box;
  const shape = `<use href="#${id}p"/>`; // 文字の形は 1 度だけ書いて、使いまわす
  const layers = (from, to, step, body) => {
    let out = '';
    for (let dy = to; dy >= from; dy -= step) out += `<g transform="translate(0 ${dy})">${body}</g>`;
    return out;
  };
  const m = EDGE / 2 + 6;
  const svg = `<svg viewBox="${x - m} ${y - m} ${w + m * 2} ${h + m * 2 + 60}" style="width:${((w + m * 2) / 1000) * size}em" aria-hidden="true">
    <defs>
      <path id="${id}p" d="${glyph.d}"/>
      <linearGradient id="${id}g" x1="0" y1="0" x2="0" y2="1"><stop offset="0.05" stop-color="${top}"/><stop offset="0.95" stop-color="${bottom}"/></linearGradient>
      <pattern id="${id}f" width="260" height="260" patternUnits="userSpaceOnUse"><image href="${felt}" width="260" height="260"/></pattern>
      <clipPath id="${id}c">${shape}</clipPath>
    </defs>
    <g fill="#cbb091" stroke="#cbb091" stroke-width="${EDGE}" stroke-linejoin="round">${layers(10, 54, 11, shape)}</g>
    <g fill="#fff6e6" stroke="#fff6e6" stroke-width="${EDGE}" stroke-linejoin="round">${shape}</g>
    <g fill="${side}">${layers(6, 24, 6, shape)}</g>
    <g fill="url(#${id}g)">${shape}</g>
    <g clip-path="url(#${id}c)">
      <g fill="url(#${id}f)" opacity="0.9">${shape}</g>
      <g fill="none" stroke="#fff" stroke-opacity="0.45" stroke-width="16" transform="translate(0 7)">${shape}</g>
      <rect class="gleam" x="${x - 420}" y="${y - 200}" width="230" height="${h + 400}" fill="#fff" fill-opacity="0.55" transform="rotate(18)"/>
    </g>
    <path d="${glyph.s}" fill="none" stroke="${seam}" stroke-width="11" stroke-linecap="round" stroke-dasharray="26 22" opacity="0.92"/>
  </svg>`;
  return `<span class="letter" style="--i:${i};--turn:${turn}deg;--up:${-up}em;margin-left:${-0.021 - pull}em">${svg}</span>`;
};

/** glyphs: src/logo.json, felt: フェルトの画像の場所, key: ページの中で重ならない名前 */
export const logoHtml = (glyphs, felt, key) => glyphs.map((g, i) => letter(g, SHAPE[i], i, felt, key)).join('').replace(/\s*\n\s*/g, '');
