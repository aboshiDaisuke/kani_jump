// 毛糸のポンポン。みくちゃんの体と同じ 3 色を、起動したときに 1 回だけ描いて、CSS の変数 (--pom-pink など) に入れる。

const TINTS = {
  pink: ['#ffd7df', '#f79db1', '#d9607d'],
  yellow: ['#fff3b8', '#f8cf4a', '#cf9010'],
  red: ['#ff7d70', '#d8232a', '#8a0d14'],
  cream: ['#ffffff', '#f6ead7', '#cdb08c'],
};
const SIZE = 128;

function draw([light, mid, dark], random) {
  const c = document.createElement('canvas');
  c.width = c.height = SIZE;
  const g = c.getContext('2d');
  g.translate(SIZE / 2, SIZE / 2);
  g.lineCap = 'round';
  // 奥 (暗い) から手前 (明るい) へ、毛を放射状に植える
  for (const [color, count, from, to, width, dx, dy] of [[dark, 420, 0, 60, 3.4, 0, 2], [mid, 620, 0, 56, 3, 0, 0], [light, 330, 0, 36, 2.4, -9, -12]]) {
    g.strokeStyle = color;
    g.lineWidth = width;
    for (let i = 0; i < count; i++) {
      const a = random() * Math.PI * 2;
      const r = from + Math.sqrt(random()) * (to - from - 9);
      const len = 6 + random() * 6;
      const bend = (random() - 0.5) * 0.9;
      const x = Math.cos(a) * r + dx;
      const y = Math.sin(a) * r + dy;
      g.globalAlpha = 0.45 + random() * 0.5;
      g.beginPath();
      g.moveTo(x, y);
      g.lineTo(x + Math.cos(a + bend) * len, y + Math.sin(a + bend) * len);
      g.stroke();
    }
  }
  return c.toDataURL();
}

export function makePoms(random) {
  for (const [name, tint] of Object.entries(TINTS)) document.documentElement.style.setProperty(`--pom-${name}`, `url(${draw(tint, random)})`);
}
