import { readFileSync } from 'node:fs';
import { defineConfig } from 'vite';
import { VitePWA } from 'vite-plugin-pwa';
import { logoSvg } from './src/logo-html.js';
import { glbPack } from './glb-pack.js';

/** index.html の data-logo の所に、ロゴを書きこむ。プログラムが届く前から、読みこみ画面に出る */
const logo = {
  name: 'logo',
  transformIndexHtml: {
    order: 'pre',
    handler(html) {
      const glyphs = JSON.parse(readFileSync(new URL('./src/logo.json', import.meta.url), 'utf8'));
      let key = 0;
      return html.replace(/(<h1 class="logo[^>]*) data-logo([^>]*>)/g, (_, a, b) => a + b + logoSvg(glyphs, key++));
    },
  },
};

// 縮めた glb は、前に公開した縮めていない glb と取りちがえないように、名前を分ける
const output = { assetFileNames: ({ names }) => `assets/[name]-[hash]${names?.[0]?.endsWith('.glb') ? '.k2' : ''}[extname]` };

export default defineConfig({
  // 相対パスにして、どのサブディレクトリに置いても動くようにする
  base: './',
  build: {
    assetsInlineLimit: 0, // glb をインライン化せずファイルのままキャッシュさせる
    chunkSizeWarningLimit: 1000, // three.js を含むため
    rollupOptions: { output },
  },
  worker: { rollupOptions: { output } },
  plugins: [
    logo,
    glbPack(),
    VitePWA({
      registerType: 'autoUpdate',
      injectRegister: false, // main.js が、遊べるようになってから登録する
      includeAssets: ['icons/*.png'],
      manifest: {
        name: 'カニジャンプ',
        short_name: 'カニジャンプ',
        description: '毛糸のカニ「みくちゃん」と、五反田からゴールの海まで走る3Dランゲーム。全10章、50ステージ。',
        lang: 'ja',
        start_url: './',
        scope: './',
        display: 'standalone',
        display_override: ['fullscreen', 'standalone'],
        background_color: '#47a8fd',
        theme_color: '#47a8fd',
        categories: ['games'],
        icons: [
          { src: 'icons/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: 'icons/icon-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        clientsClaim: true, // はじめて開いたときから、読んだ曲を残せるように
        globPatterns: ['**/*.{js,css,html,png,jpg,webp,woff2,glb,json,wasm,ktx2,hdr,exr,mp3}'], // 一度開けば、通信なしで遊べるように入れておく
        // 曲は大きいので、はじめに使う物 (タイトル・五反田・ボス) と効果音だけ。ほかは、その世界に近づいて読んだときに残す
        globIgnores: ['assets/!(title|gotanda|boss|effects|extra|air-)*.mp3'],
        runtimeCaching: [{ urlPattern: /\.mp3$/, handler: 'CacheFirst', options: { cacheName: 'songs', expiration: { maxEntries: 24 } } }],
        maximumFileSizeToCacheInBytes: 5 * 1024 * 1024,
      },
    }),
  ],
});
