// タイトルのロゴ。文字の形は art/logo.py が src/logo.json に書き出す。
// プログラムを読みこむ前の 読みこみ画面にも出したいので、vite.config.js が index.html の data-logo の所へ、
// 組み立てのときに書きこむ。写真の額ぶち用 (logo.js) も、同じ絵を使う。

// 文字の色 [上, 下, 横の面]
const RED = ['#ff7a5c', '#e3182b', '#8e0a1e'];
const YELLOW = ['#fff07a', '#ffb300', '#b85e00'];
const PINK = ['#ffc4dc', '#ff5f98', '#b01f5c'];
const BLUE = ['#9df3ff', '#17a9f0', '#0a4fa8'];
/** 大きさ・傾き・上げる量 (弓なりに並べる) */
const SHAPE = [
  { tint: RED, size: 1.22, turn: -8, up: 0 },
  { tint: YELLOW, size: 1.02, turn: -4, up: 70 },
  { tint: PINK, size: 1.08, turn: -2, up: 100 },
  { tint: BLUE, size: 0.98, turn: 3, up: 95 },
  { tint: YELLOW, size: 1.05, turn: 5, up: 65 },
  { tint: RED, size: 1.24, turn: 8, up: 0 },
];
const INK = '#3b1020'; // いちばん外の、濃いふち
const OVERLAP = 20;
const DEEP = 80; // 文字の厚み
const OUTER = 92; // 濃いふちの太さ
const RIM = 52; // 白いふちの太さ
const EYES = 1; // 「ニ」に目玉をのせて、カニの顔にする

const range = (to, step) => Array.from({ length: Math.floor(to / step) + 1 }, (_, i) => to - i * step);

const eye = (x, y, r, look) => `<g transform="translate(${x} ${y})"><circle r="${r + 26}" fill="${INK}"/><circle r="${r}" fill="#fff"/><circle cx="${look * r}" cy="${r * 0.12}" r="${r * 0.58}" fill="#1a0d12"/><circle cx="${-r * 0.12}" cy="${-r * 0.18}" r="${r * 0.2}" fill="#fff"/></g>`;

/** glyphs: src/logo.json, key: ページの中で重ならない名前 */
export function logoSvg(glyphs, key = '') {
  const id = (i, part = '') => `logo${key}-${i}${part}`;
  let x = 0;
  const at = glyphs.map((g, i) => {
    const w = g.w * SHAPE[i].size;
    x += w - OVERLAP;
    return Math.round(x - w / 2 + OVERLAP);
  });
  const width = x + OVERLAP;
  // となりの文字にふちが かぶらないよう、濃いふち → 白いふち → 顔 の順に、全部の文字をまとめて重ねる
  const layer = (draw) => glyphs.map((g, i) => {
    const { size, turn, up } = SHAPE[i];
    const k = 1 / size; // ふちの太さは、文字の大きさによらず同じにする
    const copies = (steps, color, edge) => `<g fill="${color}" stroke="${color}" stroke-width="${Math.round(edge * 2 * k)}" stroke-linejoin="round">${steps.map((dy) => `<use href="#${id(i)}" y="${Math.round(dy * k)}"/>`).join('')}</g>`;
    return `<g transform="translate(${at[i]} ${-up})"><g class="letter" style="--i:${i}"><g transform="rotate(${turn}) scale(${size})">${draw({ g, i, k, copies, tint: SHAPE[i].tint })}</g></g></g>`;
  }).join('');

  const defs = glyphs.map((g, i) => {
    const [top, bottom] = SHAPE[i].tint;
    return `<path id="${id(i)}" d="${g.d}"/><clipPath id="${id(i, 'c')}"><use href="#${id(i)}"/></clipPath><linearGradient id="${id(i, 'g')}" x1="0" y1="0" x2="0" y2="1"><stop offset=".08" stop-color="${top}"/><stop offset=".55" stop-color="${bottom}"/></linearGradient>`;
  }).join('');
  const back = layer(({ copies }) => copies([DEEP + 26, 53, 0], INK, OUTER));
  const rim = layer(({ copies }) => copies([0], '#fff', RIM));
  const face = layer(({ g, i, k, copies, tint: [, , side] }) => {
    const line = (color, opacity, w, dy) => `<use href="#${id(i)}" y="${Math.round(dy * k)}" fill="none" stroke="${color}" stroke-opacity="${opacity}" stroke-width="${Math.round(w * k)}"/>`;
    return `${copies(range(DEEP, 16), side, 10)}<use href="#${id(i)}" fill="url(#${id(i, 'g')})"/>
      <g clip-path="url(#${id(i, 'c')})">${line(side, 0.45, 34, -10)}${line('#fff', 0.85, 26, 13)}
        <ellipse cy="${Math.round(-g.h * 0.93)}" rx="${Math.round(g.w * 0.75)}" ry="${Math.round(g.h * 0.42)}" fill="#fff" fill-opacity=".3"/>
        <rect class="gleam" x="-1000" y="-1200" width="170" height="1600" fill="#fff" fill-opacity=".6"/>
      </g>${i === EYES ? eye(-137, -845, 127, 0.12) + eye(137, -845, 127, -0.12) : ''}`;
  });
  const box = [-200, -1125, Math.round(width + 430), 1350];
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box.join(' ')}" width="${box[2] / 4}" height="${box[3] / 4}" aria-hidden="true"><defs>${defs}</defs>${back}${rim}${face}</svg>`;
  return svg.replace(/\s*\n\s*/g, '');
}
