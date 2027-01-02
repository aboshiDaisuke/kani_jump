// 配置レシピで使い回す小さな関数。
import { LENGTH } from '../chunks.js';

/** チャンクの継ぎ目でつながる波。k = 30m に入る山の数 */
export const wave = (p, k, ph = 0) => Math.sin((Math.PI * 2 * k * p) / LENGTH + ph);

export const smooth = (a, b, x) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/** 道の近くは細かく、遠くは粗い、地面の格子の x */
export function spread(left, right, near = 5, fine = 0.62) {
  const xs = [];
  for (let x = -near; x <= near + 1e-6; x += fine) xs.push(x);
  for (let x = near, d = fine; x < right; d *= 1.32) xs.push((x = Math.min(right, x + d)));
  for (let x = -near, d = fine; x > left; d *= 1.32) xs.unshift((x = Math.max(left, x - d)));
  return xs;
}

/** 道の右側なら -90 度、左側なら 90 度回すと、正面が道を向く */
export const facing = (side) => side * -90;

/** 道の補修あとの真ん中 p。横断歩道 (真ん中 across) の白線に重なるなら、すぐ手前か先へ よける */
export function offZebra(p, across, gap = 3.1) {
  if (across === null || Math.abs(p - across) >= gap) return p;
  const near = across - gap, far = across + gap;
  return near < 3 || (p > across && far <= 27) ? far : near;
}
