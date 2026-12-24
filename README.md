# カニジャンプ コレクション

毛糸のポンポンのカニが活躍する2つの Web ゲームを 1 つにまとめたフォルダです。

## フォルダ構成

```text
kani_jump/
├── index.html          # 2D DX / 3D を選べるトップポータル
├── portal-assets/      # ポータル用アイコン・サムネイル
├── 2d/                 # カニジャンプ DX（2D 横スクロールジャンプアクション）
├── 3d/                 # カニジャンプ みくちゃんの だいぼうけん（Three.js の 3D ランゲーム / PWA）
├── dist/               # そのまま公開・配信できる統合ビルド一式（ポータル＋2D＋3D）
└── scripts/
    ├── build-all.mjs   # 2D・3D をまとめてビルドして dist/ に統合
    └── serve.mjs       # dist/ をローカル＆同一 Wi-Fi のスマホ向けに配信
```

## 遊び方（ローカル起動）

このフォルダ（`kani_jump`）で次を実行します。

```sh
npm start
```

ブラウザで `http://localhost:8080/` を開くと、**カニジャンプ DX（2D）** と **みくちゃんの だいぼうけん（3D）** の両方を選んで遊べます。

## 開発・ビルドコマンド

```sh
npm run build   # 2D・3D の両方を再ビルドし、dist/ を最新化
npm test        # 2D 版と 3D 版のルールのテストを実行
npm run dev:2d  # 2D 版の開発サーバー（ホットリロード）
npm run dev:3d  # 3D 版の開発サーバー（ホットリロード）
```

> `dist/` フォルダをそのまま GitHub Pages・Netlify・Vercel 等にアップロードすれば、ポータルごと公開できます。
