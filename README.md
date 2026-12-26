# カニジャンプ

毛糸のポンポンのカニ「みくちゃん」が走る 3D の Web ゲームです。

## フォルダ構成

```text
kani_jump/
├── index.html          # 入口のページ
├── portal-assets/      # 入口のページの画像
├── 3d/                 # カニジャンプ みくちゃんの だいぼうけん（Three.js の 3D ランゲーム / PWA）
├── dist/               # そのまま公開・配信できるビルド一式（入口のページ＋3D）
└── scripts/
    ├── build-all.mjs   # 3D をビルドして、入口のページと一緒に dist/ へ
    └── serve.mjs       # dist/ をローカル＆同一 Wi-Fi のスマホ向けに配信
```

## 遊び方（ローカル起動）

このフォルダ（`kani_jump`）で次を実行します。

```sh
npm start
```

ブラウザで `http://localhost:8080/` を開くと、入口のページから遊べます。

## 開発・ビルドコマンド

```sh
npm run build   # 3D を再ビルドし、dist/ を最新化
npm test        # ルールのテストを実行
npm run dev:3d  # 開発サーバー（ホットリロード）
```

> `dist/` フォルダをそのまま GitHub Pages・Netlify・Vercel 等にアップロードすれば、入口のページごと公開できます。
