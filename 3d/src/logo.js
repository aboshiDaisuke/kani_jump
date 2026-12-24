// 写真の額ぶちなどのために、画面と同じロゴ (logo-html.js) をキャンバスへ描く。
import GLYPHS from './logo.json';
import { logoSvg } from './logo-html.js';

const picture = new Image(); // 描くときに待たなくてよいように、先に絵にしておく
picture.src = `data:image/svg+xml,${encodeURIComponent(logoSvg(GLYPHS))}`;

/** (x, y) は下の真ん中 */
export function paintLogo(g, x, y, width) {
  const height = (width * picture.height) / picture.width;
  if (picture.complete) g.drawImage(picture, x - width / 2, y - height, width, height);
}
