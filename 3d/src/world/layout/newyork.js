// ニューヨーク: 青い夜
import { smooth } from './common.js';

function base(b) {
  b.xs = [-60, -30, -14, -8, -5, -4.14, -4, -3, -2, -1, 0, 1, 2, 3, 4, 4.14, 5, 8, 14, 30, 60];
  b.height = (x) => 0.13 * smooth(4, 4.12, Math.abs(x));
  b.mix = (x) => (Math.abs(x) < 4 ? [0, 0, 0, 1] : [0, 1, 0, 1]);
}

export const newyork = {
  variants: 4,
  build(b, i, gate) {
    base(b);
    if (gate) {
      b.put('gate_newyork', 0, 4.2, { shadow: false });
      b.put('newyork_sill', 0, 0.1, { shadow: false });
    }
  },
};
