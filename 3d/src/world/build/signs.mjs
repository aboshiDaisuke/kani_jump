// 看板アトラスを描く。  node signs.mjs <店先の棚の絵の場所> <看板の出力 png> <地面の絵の出力 png>
// playwright の入ったフォルダで実行する。店の名前や商品名はすべて架空。
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const { chromium } = createRequire(`${process.cwd()}/`)('playwright');
const here = path.dirname(fileURLToPath(import.meta.url));
const { size, cells } = JSON.parse(readFileSync(path.join(here, '../sign_cells.json'), 'utf8'));
const [goodsDir, out, decalOut] = process.argv.slice(2);
const b64 = (p, type) => `data:${type};base64,${readFileSync(p).toString('base64')}`;
const goods = (n) => `url(${b64(path.join(goodsDir, `${n}.png`), 'image/png')})`;
const mochiy = b64(path.join(here, '../../fonts/mochiy-pop-one.woff2'), 'font/woff2');

const MARU = "'Hiragino Maru Gothic ProN'";
const GOTHIC = "'Hiragino Sans','Hiragino Kaku Gothic ProN'";
const MINCHO = "'Hiragino Mincho ProN','YuMincho'";

const html = {};
// 横長の看板: 地の色・字の色・小さな添え字
const board = (id, text, bg, fg, sub, font = MARU, extra = '') => {
  html[id] = `<div class="fill" style="background:${bg};color:${fg};font-family:${font};font-weight:900;${extra}">
    ${sub ? `<div style="font-size:19px;letter-spacing:.3em;opacity:.9;margin-bottom:3px">${sub}</div>` : ''}
    <div class="fit" style="font-size:${sub ? 66 : 82}px;letter-spacing:.06em">${text}</div></div>`;
};
board('fruit', 'けいと青果', 'linear-gradient(#2f7d3b,#256631)', '#fffbe8', 'やさい・くだもの');
board('bread', 'ぽむぽむベーカリー', '#f4e3c0', '#7a431c', 'まいにち 焼きたて');
board('cafe', '喫茶 あわぶく', 'linear-gradient(#5b2f1d,#472314)', '#f6d9a4', 'COFFEE & CREAM SODA', MINCHO);
board('book', 'ころころ書房', '#1f3f6e', '#ffffff', '本・雑誌・文具', GOTHIC);
board('drug', 'まんまる薬店', '#ffffff', '#d2322d', 'くすり・日用品', GOTHIC, 'border:10px solid #d2322d;');
board('sea', '海鮮どんぶり ぷくぷく亭', '#123a5c', '#ffffff', '', MINCHO, 'border-top:12px solid #d9442f;border-bottom:12px solid #d9442f;');
board('toy', 'おもちゃの もこもこ堂', '#ffd23f', '#d1345b', 'わくわく いっぱい');
board('flower', '花のふわりん', '#f7c9d4', '#8a2f57', 'FLOWER SHOP');
board('laundry', 'クリーニング あわあわ', '#dff2fb', '#1b6ea8', 'しみぬき・ふとん丸洗い', GOTHIC);
board('soba', '手打そば つるり庵', '#2b2622', '#f3ead6', '', MINCHO, 'border:6px solid #6b4a2f;');
board('yarn', '手芸と毛糸 けいとだま', '#8d3b72', '#fff2f8', 'ぽんぽん あります');
board('barber', '理容 ちょきちょき', '#f4f6f7', '#1c4f9c', 'カット・シャンプー', GOTHIC, 'border-left:26px solid #d23b3b;border-right:26px solid #2a5fb0;');

const stall = (id, text, bg, fg) => {
  html[id] = `<div class="fill" style="background:${bg};color:${fg};font-family:${GOTHIC};font-weight:900">
    <div class="fit" style="font-size:100px;letter-spacing:.08em;-webkit-text-stroke:10px ${fg === '#ffffff' ? 'rgba(60,0,0,.55)' : '#fff'};paint-order:stroke fill">${text}</div></div>`;
};
stall('takoyaki', 'たこ焼き', '#d6281f', '#ffffff');
stall('wataame', 'わたあめ', '#f7a8c9', '#b8175c');
stall('kingyo', '金魚すくい', '#1f6fb7', '#ffffff');
stall('ringo', 'りんごあめ', '#ffe27a', '#c81d25');
stall('omen', 'お面', '#6a3fa0', '#ffffff');
stall('kakigori', 'かき氷', '#e8f6ff', '#0f62b4');
stall('yakisoba', '焼きそば', '#f08a1d', '#ffffff');
stall('ramune', 'ラムネ', '#2fb3a8', '#ffffff');

for (const g of ['greengrocer', 'books', 'bakery', 'sundries']) html[`g_${g}`] = `<div class="fill" style="background:${goods(g)} center/100% 100%"></div>`;

const vert = (id, text, bg, fg, font = GOTHIC, extra = '', size_ = 84) => {
  html[id] = `<div class="fill" style="background:${bg};color:${fg};font-family:${font};font-weight:900;${extra}">
    <div style="writing-mode:vertical-rl;text-orientation:upright;font-size:${size_}px;letter-spacing:.06em;line-height:1">${text}</div></div>`;
};
vert('v_cafe', '喫茶', '#4a2415', '#ffd98e', MINCHO, 'border:8px solid #c08a4b;', 96);
vert('v_book', '本と文具', '#ffffff', '#14407c', GOTHIC, 'border:8px solid #14407c;', 92);
vert('v_drug', 'くすり', '#1c8c4e', '#ffffff', GOTHIC, '', 104);
vert('v_soba', '生そば', '#efe5cf', '#201812', MINCHO, 'border:8px solid #3a2a1c;', 104);
vert('v_barber', 'BARBER', '#f6f6f6', '#c22f2f', GOTHIC, 'border:8px solid #2a5fb0;', 70);
vert('v_yarn', '毛糸', '#e2557f', '#ffffff', MARU, '', 104);
vert('v_inn', '旅館なぎ', '#2c3b57', '#f7efdc', MINCHO, 'border:8px solid #b9964f;', 96);
vert('v_karaoke', 'うたごえ', '#ffd400', '#c21d59', MARU, 'border:8px solid #c21d59;', 96);

const nobori = (id, text, bg, fg, font = GOTHIC, s = 96) => vert(id, text, bg, fg, font, '', s);
nobori('n_takoyaki', 'たこ焼き', 'linear-gradient(90deg,#c91f1a,#e4372c 50%,#c91f1a)', '#ffffff');
nobori('n_kakigori', 'かき氷', 'linear-gradient(#ffffff 0 38%,#49a7e0 60%,#1762b8)', '#c8202a', MINCHO, 116);
nobori('n_festival', '夏まつり', 'linear-gradient(#1f3c88,#0d1f55)', '#ffe27a', MINCHO);
nobori('n_yakisoba', '焼きそば', '#f39a1e', '#7a1510');
nobori('n_sale', '大売出し', '#ffe14d', '#cf1f1f');
nobori('n_beach', '海の家', 'linear-gradient(#2f9bd8,#e9f7ff 85%)', '#12395e', MINCHO, 110);
nobori('n_hot', '甘酒あり', '#a3271f', '#ffffff', MINCHO);
nobori('n_shrine', '奉納', '#ffffff', '#1b1b1b', MINCHO, 120);

// だるまの顔 (正面の絵。球に貼る)
html.daruma = `<svg viewBox="0 0 384 384" width="384" height="384"><rect width="384" height="384" fill="#c8161d"/>
 <path d="M192 70 C300 62 340 130 318 210 C300 290 236 304 192 304 C148 304 84 290 66 210 C44 130 84 62 192 70Z" fill="#f8ead6"/>
 <circle cx="135" cy="165" r="38" fill="#fff" stroke="#1a1210" stroke-width="8"/><circle cx="249" cy="165" r="38" fill="#fff" stroke="#1a1210" stroke-width="8"/>
 <circle cx="140" cy="168" r="21" fill="#1a1210"/><circle cx="244" cy="168" r="21" fill="#1a1210"/><circle cx="147" cy="160" r="7" fill="#fff"/><circle cx="251" cy="160" r="7" fill="#fff"/>
 <path d="M78 112 C104 78 150 84 176 116 C146 106 110 104 78 112Z M306 112 C280 78 234 84 208 116 C238 106 274 104 306 112Z" fill="#1a1210"/>
 <path d="M192 176 q-14 34 0 38 q14 -4 0 -38" fill="#e3b48e"/><path d="M146 246 Q192 286 238 246 Q192 262 146 246Z" fill="#a8121a"/>
 <path d="M100 216 q24 18 56 12 M284 216 q-24 18 -56 12 M96 234 q26 20 58 10 M288 234 q-26 20 -58 10" stroke="#1a1210" stroke-width="7" fill="none" stroke-linecap="round"/>
 <path d="M40 300 q30 50 90 66 M344 300 q-30 50 -90 66 M24 60 q20 -36 60 -48 M360 60 q-20 -36 -60 -48" stroke="#e8b32a" stroke-width="11" fill="none" stroke-linecap="round"/>
 <text x="192" y="362" font-size="50" font-weight="900" text-anchor="middle" fill="#f3c533" font-family="Hiragino Mincho ProN">福</text></svg>`;

// 自動販売機の正面 (架空の飲みもの)
const vend = (id, body, tag, seed) => {
  let r = seed;
  const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647;
  const pal = ['#d62828', '#1d5fbf', '#f2b705', '#2a9d54', '#7a4a24', '#f07ca2', '#ececec', '#5b2a86', '#e06a1b'];
  let cans = '';
  for (let y = 0; y < 3; y++) {
    for (let x = 0; x < 6; x++) {
      const c = pal[Math.floor(rnd() * pal.length)];
      cans += `<g transform="translate(${17 + x * 27},${44 + y * 56})"><rect width="20" height="38" rx="5" fill="${c}"/><rect x="3" width="4" height="38" fill="#fff" opacity=".45"/><rect y="13" width="20" height="10" fill="#fff" opacity=".8"/><rect y="41" width="20" height="7" rx="2" fill="${rnd() < 0.3 ? '#d62828' : '#2b66c4'}"/></g>`;
    }
  }
  html[id] = `<svg viewBox="0 0 192 384" width="192" height="384"><rect width="192" height="384" fill="${body}"/>
   <text x="96" y="27" font-size="22" font-weight="900" fill="#fff" text-anchor="middle" font-family="Hiragino Maru Gothic ProN">${tag}</text>
   <rect x="10" y="38" width="172" height="172" rx="4" fill="#f6fbff"/>${cans}
   <rect x="128" y="222" width="50" height="78" rx="4" fill="#d9dde0"/><rect x="138" y="232" width="30" height="13" fill="#132"/><rect x="146" y="256" width="14" height="4" fill="#222"/><rect x="138" y="272" width="30" height="16" rx="3" fill="#8a9196"/>
   <rect x="16" y="222" width="100" height="78" rx="5" fill="#fff" opacity=".22"/><text x="66" y="270" font-size="25" font-weight="900" fill="#fff" text-anchor="middle" font-family="Hiragino Maru Gothic ProN">ひえひえ</text>
   <rect x="16" y="322" width="160" height="40" rx="5" fill="#23282c"/><rect x="22" y="327" width="148" height="8" fill="#5a646b"/></svg>`;
};
vend('vend1', '#d8332b', 'もこもこドリンク', 11);
vend('vend2', '#2467b5', 'あわあわソーダ', 77);

// ちょうちんの胴 (横にぐるりと貼る。字が正面と背面に来る)
const lantern = (id, paper, ink, text) => {
  const ribs = Array.from({ length: 13 }, (_, i) => `<rect y="${i * 15 + 4}" width="384" height="2.4" fill="#000" opacity=".16"/>`).join('');
  html[id] = `<svg viewBox="0 0 384 192" width="384" height="192"><rect width="384" height="192" fill="${paper}"/>
   <g font-family="Hiragino Mincho ProN" font-weight="900" fill="${ink}" text-anchor="middle" stroke="${ink}" stroke-width="3">
   ${text.length === 1 ? [96, 288].map((x) => `<text x="${x}" y="137" font-size="118">${text}</text>`).join('') : [96, 288].map((x) => [...text].map((c, i) => `<text x="${x}" y="${58 + i * 51}" font-size="48">${c}</text>`).join('')).join('')}</g>
   ${ribs}<rect width="384" height="9" fill="#1b1513"/><rect y="183" width="384" height="9" fill="#1b1513"/></svg>`;
};
lantern('lantern_red', '#e23a22', '#ffffff', '祭');
lantern('lantern_white', '#fff1d8', '#b3151b', '御神燈');

// 太鼓の皮 (三つ巴)
const comma = (a) => `<g transform="rotate(${a} 96 96)" fill="#151210"><circle cx="96" cy="56" r="21"/><path d="M80 42 C44 50 28 84 36 118 C44 92 62 78 98 77Z"/></g>`;
html.drum = `<svg viewBox="0 0 192 192" width="192" height="192"><rect width="192" height="192" fill="#5a2a18"/><circle cx="96" cy="96" r="95" fill="#ecdcbb"/><circle cx="96" cy="96" r="84" fill="none" stroke="#cdb588" stroke-width="3"/>${[0, 120, 240].map(comma).join('')}</svg>`;

html.stop = `<svg viewBox="0 0 192 192" width="192" height="192"><path d="M96 176 L12 26 Q8 14 20 14 H172 Q184 14 180 26Z" fill="#fff"/><path d="M96 164 L22 30 Q20 22 28 22 H164 Q172 22 170 30Z" fill="#cf1b24"/><text x="96" y="76" font-size="42" font-weight="900" fill="#fff" text-anchor="middle" font-family="Hiragino Sans">止まれ</text></svg>`;
html.crossbuck = `<svg viewBox="0 0 192 192" width="192" height="192"><g transform="rotate(35 96 96)"><rect x="0" y="78" width="192" height="36" fill="#f7c600"/><rect x="0" y="78" width="38" height="36" fill="#171512"/><rect x="76" y="78" width="40" height="36" fill="#171512"/><rect x="154" y="78" width="38" height="36" fill="#171512"/></g><g transform="rotate(-35 96 96)"><rect x="0" y="78" width="192" height="36" fill="#f7c600"/><rect x="0" y="78" width="38" height="36" fill="#171512"/><rect x="76" y="78" width="40" height="36" fill="#171512"/><rect x="154" y="78" width="38" height="36" fill="#171512"/></g></svg>`;
html.ice = `<svg viewBox="0 0 192 192" width="192" height="192"><rect width="192" height="192" fill="#fff"/><path d="M0 126 q24 -24 48 0 t48 0 t48 0 t48 0 V192 H0Z" fill="#2f86cf"/><path d="M0 146 q24 -24 48 0 t48 0 t48 0 t48 0 V192 H0Z" fill="#174f9c"/><text x="96" y="122" font-size="122" font-weight="900" fill="#d01f26" text-anchor="middle" font-family="Hiragino Mincho ProN" stroke="#d01f26" stroke-width="4">氷</text></svg>`;

// 浜の旗 (水玉に貝がらの紋)
const dots = Array.from({ length: 40 }, (_, i) => `<circle cx="${(i % 8) * 52 + (Math.floor(i / 8) % 2) * 26}" cy="${Math.floor(i / 8) * 34 + 10}" r="8" fill="#ffe3b8"/>`).join('');
const ribsOf = Array.from({ length: 7 }, (_, i) => { const a = -Math.PI / 2 + (i - 3) * 0.33; return `<path d="M192 150 L${192 + 74 * Math.cos(a)} ${150 + 74 * Math.sin(a)}" stroke="#e58aa0" stroke-width="5"/>`; }).join('');
html.flag_shell = `<svg viewBox="0 0 384 192" width="384" height="192"><rect width="384" height="192" fill="#e2502f"/>${dots}<path d="M0 150 q24 -26 48 0 t48 0 t48 0 t48 0 t48 0 t48 0 t48 0 t48 0 V192 H0Z" fill="#1565ae"/><path d="M0 168 q24 -22 48 0 t48 0 t48 0 t48 0 t48 0 t48 0 t48 0 t48 0 V192 H0Z" fill="#0d4380"/>
 <path d="M192 156 C150 150 108 122 114 88 Q122 68 138 74 Q146 52 166 62 Q178 42 192 52 Q206 42 218 62 Q238 52 246 74 Q262 68 270 88 C276 122 234 150 192 156Z" fill="#ffe9ee" stroke="#b83a5b" stroke-width="6"/>${ribsOf}</svg>`;
html.truck = `<svg viewBox="0 0 384 192" width="384" height="192"><rect width="384" height="192" fill="#f7f5ef"/><rect y="146" width="384" height="22" fill="#e2557f"/><rect y="172" width="384" height="8" fill="#f2b705"/><circle cx="70" cy="76" r="42" fill="#ffd45a"/><circle cx="56" cy="44" r="12" fill="#fff" stroke="#333" stroke-width="3"/><circle cx="84" cy="44" r="12" fill="#fff" stroke="#333" stroke-width="3"/><circle cx="58" cy="46" r="5" fill="#222"/><circle cx="86" cy="46" r="5" fill="#222"/><path d="M50 82 q20 20 40 0" stroke="#fff" stroke-width="8" fill="none" stroke-linecap="round"/><text x="246" y="72" font-size="42" font-weight="900" text-anchor="middle" fill="#1f3a68" font-family="Hiragino Maru Gothic ProN">もこもこ</text><text x="246" y="122" font-size="42" font-weight="900" text-anchor="middle" fill="#1f3a68" font-family="Hiragino Maru Gothic ProN">運送</text></svg>`;

// みくちゃん文字のコイン (ふちまで全部塗る。角は形の側で落とす)
const coin = (id, ch, c1, c2) => {
  html[id] = `<div class="fill" style="background:radial-gradient(circle at 38% 30%,${c1},${c2} 78%);font-family:Mochiy;color:#fff"><div style="font-size:134px;line-height:1;-webkit-text-stroke:16px #5b2a16;paint-order:stroke fill;margin-top:-8px">${ch}</div></div>`;
};
coin('L_mi', 'み', '#ff8fb4', '#ec3d78');
coin('L_ku', 'く', '#ffc65c', '#f08a12');
coin('L_chi', 'ち', '#7fd66a', '#2f9a3c');
coin('L_ya', 'ゃ', '#6cc8f5', '#1c7fd0');
coin('L_n', 'ん', '#c69bf2', '#7f46c9');
html.x2 = `<div class="fill" style="background:radial-gradient(circle at 38% 30%,#ffe88a,#f7a400 80%);font-family:Mochiy;color:#fff"><div style="font-size:92px;line-height:1;-webkit-text-stroke:16px #a3230f;paint-order:stroke fill">x2</div></div>`;

board('arch_town', 'にぎやか商店街', 'linear-gradient(#f05a3c,#c93020)', '#fff6da', '');
html.arch_beach = `<div class="fill" style="background:#f3e3bd;color:#17608f;font-family:${MARU};font-weight:900"><div class="fit" style="font-size:52px">なみうちビーチ</div></div>`;
html.arch_snow = `<div class="fill" style="background:#4a2f1d;color:#fff;font-family:${MINCHO};font-weight:900"><div class="fit" style="font-size:58px;letter-spacing:.12em">ゆきのくに</div></div>`;

const poster = (id, bg, fg, a, b) => { html[id] = `<div class="fill" style="background:${bg};color:${fg};font-family:${MARU};font-weight:900;text-align:center"><div style="font-size:34px;line-height:1.1">${a}</div><div style="font-size:15px;margin-top:6px">${b}</div></div>`; };
poster('poster1', 'radial-gradient(circle at 50% 30%,#ffef9f,#ff8a3c)', '#8a1538', '夏の<br>毛糸市', '広場にて');
poster('poster2', 'linear-gradient(#0f2b63,#3f6fd0)', '#ffe27a', '花火<br>大会', '今夜7時');
poster('poster3', '#f3f7ea', '#2f7a3d', 'カニ<br>さがし', '見つけたら教えてね');
html.menu = `<div class="fill" style="background:#22302a;color:#f4efe0;font-family:${MARU};font-weight:900;border:7px solid #7a4d28;align-items:flex-start;padding-left:9px"><div style="font-size:15px;color:#ffd76a">本日のおすすめ</div><div style="font-size:13px;line-height:1.5">・クリームソーダ<br>・たまごサンド<br>・ホットケーキ</div></div>`;
html.plate = `<div class="fill" style="background:#fff;color:#1b6b3a;font-family:${GOTHIC};font-weight:900;border:3px solid #cfd4cf"><div style="font-size:12px">みなと 500</div><div style="font-size:30px;line-height:1">39-39</div></div>`;
html.window_lit = `<div class="fill" style="background:linear-gradient(90deg,rgba(255,236,190,.95) 0 14%,#ffca70 14% 86%,rgba(255,236,190,.95) 86%),#ffcf7a"></div>`;
html.window_dark = `<div class="fill" style="background:linear-gradient(115deg,#33424f,#6f8798 45%,#3c4c5a 55%,#8397a3)"></div>`;
html.noren = `<div class="fill" style="background:#1d3d6b;color:#fff;font-family:${MINCHO};font-weight:900"><div style="font-size:42px;letter-spacing:.7em;margin-right:-.7em">営業中</div></div>`;
html.shoji = `<svg viewBox="0 0 128 64" width="128" height="64"><rect width="128" height="64" fill="#ffd68a"/>${[0, 16, 32, 48, 64, 80, 96, 112, 125].map((x) => `<rect x="${x}" width="3" height="64" fill="#4a2c18"/>`).join('')}${[0, 20, 41, 61].map((y) => `<rect y="${y}" width="128" height="3" fill="#4a2c18"/>`).join('')}</svg>`;
html.bunting = `<svg viewBox="0 0 192 64" width="192" height="64">${['#e94f5d', '#f7b733', '#ffffff', '#41a6d9', '#56b870', '#f28fb0'].map((c, i) => `<rect x="${i * 32}" width="32" height="64" fill="${c}"/>`).join('')}</svg>`;
html.face_robot = `<svg viewBox="0 0 128 64" width="128" height="64"><rect width="128" height="64" fill="#0b1a24"/><rect x="26" y="16" width="16" height="26" rx="8" fill="#6ff2ff"/><rect x="86" y="16" width="16" height="26" rx="8" fill="#6ff2ff"/><path d="M52 44 q12 10 24 0" stroke="#6ff2ff" stroke-width="5" fill="none" stroke-linecap="round"/></svg>`;
html.stripe = `<svg viewBox="0 0 128 384" width="128" height="384"><rect width="128" height="384" fill="#f9c80e"/>${[-1, 0, 1, 2, 3].map((i) => `<path d="M0 ${i * 96 + 96} L128 ${i * 96} V${i * 96 + 48} L0 ${i * 96 + 144}Z" fill="#17140f"/>`).join('')}</svg>`;

// --- 地面に置く透過の絵 ----------------------------------------------------
const decal = {};
let seed = 5;
const rnd = (a = 0, b = 1) => { seed = (seed * 16807) % 2147483647; return a + ((b - a) * seed) / 2147483647; };
const svg = (w, h, body) => `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">${body}</svg>`;
const soft = (id, stops, color = '0,0,0') => { decal[id] = `<div class="fill" style="background:radial-gradient(closest-side,${stops.map(([p, a]) => `rgba(${color},${a}) ${p}%`).join(',')})"></div>`; };
soft('shadow', [[0, 0.95], [30, 0.8], [60, 0.36], [85, 0.07], [100, 0]]);
soft('glow', [[0, 1], [12, 0.62], [30, 0.24], [60, 0.06], [100, 0]], '255,255,255');
decal.block = `<div style="position:absolute;inset:26px;background:rgba(0,0,0,.9);border-radius:6px;filter:blur(9px)"></div>`;
decal.puddle = `<div style="position:absolute;inset:14px 6px 20px 12px;background:rgba(40,40,46,.55);border-radius:58% 42% 61% 39% / 47% 60% 40% 53%;filter:blur(3px)"></div>`;
decal.manhole = svg(256, 256, `<circle cx="128" cy="128" r="124" fill="#2f2d2a"/><circle cx="128" cy="128" r="114" fill="#6d675e"/><circle cx="128" cy="128" r="104" fill="#4c4842"/>${Array.from({ length: 24 }, (_, i) => `<rect x="124" y="30" width="8" height="26" rx="3" fill="#7d766b" transform="rotate(${i * 15} 128 128)"/>`).join('')}<circle cx="128" cy="128" r="66" fill="#6d675e"/><circle cx="128" cy="128" r="58" fill="#4c4842"/><path d="M128 172 C100 168 80 150 84 126 Q90 112 100 118 Q104 98 116 106 Q122 90 128 98 Q134 90 140 106 Q152 98 156 118 Q166 112 172 126 C176 150 156 168 128 172Z" fill="#8a8275"/>`);
// 裸足とサンダルの足あと (へこんだ影 + ふちの明るい砂)
const print = (x, y, r, toes) => `<g transform="translate(${x} ${y}) rotate(${r})"><g fill="#fff" opacity=".28" transform="translate(-3 -3)"><ellipse cy="14" rx="15" ry="19"/><ellipse cy="-18" rx="18" ry="19"/></g><g fill="#3a2410" opacity=".5"><ellipse cy="16" rx="12" ry="15"/><ellipse cy="-15" rx="16" ry="17"/><rect x="-9" y="-10" width="15" height="24"/>${toes ? [-13, -6, 1, 7, 13].map((t, i) => `<circle cx="${t}" cy="${-37 - 4 * Math.cos((i - 1.6) * 0.8)}" r="${i ? 4 : 5.5}"/>`).join('') : ''}</g></g>`;
decal.foot = svg(128, 256, print(38, 190, -8, true) + print(90, 72, 9, true));
decal.sandal = svg(128, 256, print(40, 186, -4, false) + print(88, 66, 7, false));
decal.zebra = `<div class="fill" style="background:#f4f3ee"></div>`;
decal.line = `<div class="fill" style="background:#f4f3ee"></div>`;
decal.dash = `<div class="fill" style="background:#f0b429"></div>`;
decal.patch = svg(256, 256, `<path d="M18 26 L236 14 L244 230 L30 244Z" fill="#23232599" stroke="#101010aa" stroke-width="5"/>`);
decal.tomare = `<div class="fill" style="color:#f4f3ee;font-family:${GOTHIC};font-weight:900"><div style="display:flex;flex-direction:column;transform:scale(1.35,1.55);font-size:104px;line-height:1.02"><span>止</span><span>ま</span><span>れ</span></div></div>`;
decal.arrow = svg(128, 512, `<path d="M64 8 L118 168 H82 V500 H46 V168 H10Z" fill="#f4f3ee"/>`);
decal.skid = svg(128, 512, `<g fill="#000" opacity=".42" filter="blur(3px)"><path d="M18 512 C22 340 12 170 24 0 H40 C30 170 40 340 34 512Z M90 512 C96 340 84 170 98 0 H114 C102 170 114 340 106 512Z"/></g>`);
const bits = (n, draw) => svg(256, 256, Array.from({ length: n }, () => `<g transform="translate(${rnd(24, 232)} ${rnd(24, 232)}) rotate(${rnd(0, 360)}) scale(${rnd(0.6, 1.2)})">${draw()}</g>`).join(''));
const pick = (a) => a[Math.floor(rnd(0, a.length))];
decal.leaves = bits(34, () => `<ellipse cx="2" cy="3" rx="11" ry="6" fill="#000" opacity=".3"/><path d="M-11 0 Q0 -9 12 0 Q0 9 -11 0Z" fill="${pick(['#8a6a2c', '#a8792c', '#6d5a26', '#7c3f1e', '#5c6428'])}"/><path d="M-11 0 H12" stroke="#3b2a12" stroke-width="1"/>`);
decal.petals = bits(70, () => `<rect x="-4" y="-3" width="9" height="6" rx="1" fill="${pick(['#f2b6c9', '#f7e08a', '#a9d8ef', '#ffffff', '#f08f7a', '#b7e0a0'])}"/>`);
decal.shellbits = bits(26, () => pick([
  `<ellipse cx="1.5" cy="3" rx="9" ry="7" fill="#000" opacity=".3"/><path d="M0 7 C-9 4 -11 -4 -6 -7 Q0 -11 6 -7 C11 -4 9 4 0 7Z" fill="${pick(['#f6e7da', '#eebfae', '#e6d3bd', '#f2d9c9', '#caa487'])}"/><path d="M0 7 L-5 -7 M0 7 L0 -9 M0 7 L5 -7" stroke="#a37860" stroke-width="1"/>`,
  `<ellipse cx="1" cy="2" rx="6" ry="4" fill="#000" opacity=".3"/><ellipse rx="6" ry="4" fill="${pick(['#cdbfae', '#8f857a', '#e9e0d2'])}"/>`,
  `<path d="M-14 0 q7 -5 14 0 t14 -1" stroke="#4a4a22" stroke-width="3.5" fill="none" opacity=".85"/>`]));
decal.rake = svg(256, 256, Array.from({ length: 9 }, (_, i) => `<path d="M${14 + i * 28} 0 q12 64 0 128 t0 128" stroke="#fff" stroke-width="4" fill="none" opacity=".22"/><path d="M${20 + i * 28} 0 q12 64 0 128 t0 128" stroke="#2a1a08" stroke-width="5" fill="none" opacity=".2"/>`).join(''));
decal.pawprint = svg(256, 256, Array.from({ length: 6 }, (_, i) => `<g transform="translate(${i % 2 ? 150 : 106} ${230 - i * 40})" fill="#4a6aa0" opacity=".45"><ellipse rx="9" ry="7"/><circle cx="-10" cy="-10" r="4"/><circle cx="-3" cy="-14" r="4"/><circle cx="4" cy="-14" r="4"/><circle cx="11" cy="-10" r="4"/></g>`).join(''));
decal.sled = svg(128, 256, [30, 92].map((x) => `<rect x="${x - 3}" width="16" height="256" fill="#fff" opacity=".5"/><rect x="${x}" width="10" height="256" fill="#40639c" opacity=".5"/>`).join(''));
decal.ring = svg(128, 128, `<circle cx="64" cy="64" r="52" fill="none" stroke="#fff" stroke-width="7"/>`);
decal.spark = svg(128, 128, `<path d="M64 4 Q68 60 124 64 Q68 68 64 124 Q60 68 4 64 Q60 60 64 4Z" fill="#fff"/>`);

async function draw(browser, size, cells, html, out) {
  const missing = Object.keys(cells).filter((k) => !html[k]);
  if (missing.length) throw new Error(`絵がない: ${missing}`);
  const body = `<meta charset="utf-8"><style>@font-face{font-family:Mochiy;src:url(${mochiy})}
*{box-sizing:border-box;margin:0}body{width:${size}px;height:${size}px;background:transparent}
.cell{position:absolute;overflow:hidden}.fill{width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;white-space:nowrap;line-height:1.05}svg{display:block}</style>
${Object.entries(cells).map(([k, [x, y, w, h]]) => `<div class="cell" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px">${html[k]}</div>`).join('')}`;

  const page = await browser.newPage({ viewport: { width: size, height: size } });
  await page.setContent(body);
  await page.evaluate(async () => {
    await document.fonts.load('20px Mochiy', 'みくちゃんx2');
    await document.fonts.ready;
    for (const el of document.querySelectorAll('.fit')) {
      const max = el.parentElement.clientWidth * 0.93;
      const w = el.getBoundingClientRect().width;
      if (w > max) el.style.fontSize = `${(parseFloat(getComputedStyle(el).fontSize) * max) / w}px`;
    }
  });
  await page.screenshot({ path: out, omitBackground: true });
  await page.close();
  console.log('wrote', pathToFileURL(out).href);
}

const browser = await chromium.launch({ channel: 'chrome' });
await draw(browser, size, cells, html, out);
const d = JSON.parse(readFileSync(path.join(here, '../decal_cells.json'), 'utf8'));
await draw(browser, d.size, d.cells, decal, decalOut);
await browser.close();
