// フェルトを切りぬいて、ぬいつけたロゴ。文字の形は art/felt.py が src/logo.json に書き出す。
// 画面のロゴは logo-html.js。ここは、写真の額ぶちに描くキャンバス用。

import GLYPHS from './logo.json';
import { SHAPE, EDGE } from './logo-html.js';

/** 写真の額ぶちなどのために、同じロゴをキャンバスへ描く。(x, y) は真ん中・文字の足もと */
export function paintLogo(g, x, y, width) {
  const advance = GLYPHS.map((_, i) => SHAPE[i].size * 0.94 - (SHAPE[i + 1]?.pull ?? 0));
  const unit = width / advance.reduce((a, b) => a + b, 0) / 1000;
  let left = x - width / 2;
  GLYPHS.forEach((glyph, i) => {
    const { tint: [top, bottom, side, seam], size, turn, up } = SHAPE[i];
    const [bx, by, bw, bh] = glyph.box;
    const shape = new Path2D(glyph.d);
    const s = unit * size;
    g.save();
    g.translate(left + (advance[i] * 1000 * unit) / 2, y - up * 1000 * unit);
    g.rotate((turn * Math.PI) / 180);
    g.scale(s, s);
    g.translate(-(bx + bw / 2), -(by + bh));
    g.lineJoin = 'round';
    const layer = (dy, color, edge) => {
      g.save();
      g.translate(0, dy);
      g.fillStyle = g.strokeStyle = color;
      g.lineWidth = EDGE;
      if (edge) g.stroke(shape);
      g.fill(shape);
      g.restore();
    };
    for (let dy = 54; dy >= 10; dy -= 11) layer(dy, '#cbb091', true);
    layer(0, '#fff6e6', true);
    for (let dy = 24; dy >= 6; dy -= 6) layer(dy, side);
    const face = g.createLinearGradient(0, by, 0, by + bh);
    face.addColorStop(0.05, top);
    face.addColorStop(0.95, bottom);
    layer(0, face);
    g.strokeStyle = seam;
    g.lineWidth = 11;
    g.lineCap = 'round';
    g.setLineDash([26, 22]);
    g.stroke(new Path2D(glyph.s));
    g.restore();
    left += advance[i] * 1000 * unit;
  });
}
