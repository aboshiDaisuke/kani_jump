# カニジャンプ みくちゃんの だいぼうけん（three.js / PWA 版）

毛糸のポンポンのカニ「みくちゃん」が、海・まち・おまつり・雪の国をどこまでも走る 3D ゲーム。
風で飛んだ なふだの文字を 5 つ見つけると、自分の名前を思い出す。

## 遊び方

| 操作 | スマホ | キーボード | コントローラー |
|---|---|---|---|
| よける | 左右スワイプ | ← → / A D | スティック・十字ボタンの左右 |
| ジャンプ | 上スワイプ・タップ | ↑ / W / スペース | 右がわの 4 つの丸ボタンの どれでも・上 |
| スライディング（空中では急降下） | 下スワイプ | ↓ / S | 下・L / R |
| 一時停止 | 右上のボタン | P / Esc | ＋ / −・START |

- 低い物は跳ぶ、高いバーはくぐる、大きい物はよける、小さい生き物は踏める。鳥の群れは跳ばなければ当たらない
- ギリギリでよけつづけると、点が増えていく
- みくちゃんは 3 色。ピンクは長押しでふわふわ、きいろは貝がら 1.5 倍、あかは 2 段ジャンプ
- 「ステージ」は 4 つの世界に 5 面ずつ、ぜんぶで 20 面。1 面 30〜45 秒でゴールがあり、めあてに合わせて星を 3 つまで取れる。クリアすると次の面が開く
- 「スタート！」は、どこまでも走るエンドレス。難しさは「かんたん・ふつう・むずかしい」。記録は難しさごと、貝がら・着せかえ・ミッション・お話は共通
- スタート画面でも、みくちゃんを動かして遊べる
- 4 つの世界をひとまわりすると夕暮れになり、もうひとまわりすると昼にもどる

## 開発

```sh
npm install
npm run dev       # 開発サーバー（同じ Wi-Fi のスマホからも開ける）
npm test          # ルールのテスト（自動プレイヤーが全部の並びを避けられることも確かめる。約 2 分）
npm run build     # dist/ に本番用ファイルを出力
npm run preview   # ビルド結果の確認（Service Worker も動く）
```

ホーム画面に追加して通信なしで遊ぶには、HTTPS で公開する必要がある（localhost は例外）。相対パスでビルドしているので、`dist/` はどのサブディレクトリに置いてもよい。

確認用のページ（開発サーバーだけ）

| ページ | 使い道 |
|---|---|
| `dev/mikuchan.html` | みくちゃんだけを、色・帽子・表情・動き・向きを変えて見る |
| `dev/world.html` | 世界だけを見る |
| `dev/fit.html` | 画面の大きさを変えながら、文字の見切れと重なりを全部の画面で調べる |
| `dev/icon.html` | アイコン用の、背景が透明なみくちゃんを作る |

カクつくときは、アドレスの後ろに `?check` を付けて開くと、コマ数・絵にかかる時間・画質の段・グラフィックの名前が左下に出る（公開ページでも使える）。

コンソールの `window.__kani` で状態を見たり、`__kani.step(秒)` で早送りしたりできる。

## ファイル構成

| 場所 | 中身 |
|---|---|
| `src/config.js` | 速さ・難しさ・値段・大きさなど、決めごとの表 |
| `src/sim.js`・`patterns.js`・`missions.js` | ルールとコース。画面にも three.js にもさわらない |
| `src/stages.js` | ステージ 20 面の表（長さ・速さ・コースの種・星のめあて）と、星の数え方 |
| `src/story.js`・`scenes.js`・`theater.js` | お話のことば・見せ方・進行 |
| `src/lobby.js`・`movie.js`・`playground.js` | スタート画面のムービーと遊び場 |
| `src/view.js`・`quality.js`・`fx.js`・`reactions.js` | カメラ・粒・反応。画質の段と自動調整の判断は `quality.js` |
| `src/pace.js`・`power.js` | コマの間隔をモニターにそろえる・始める前にグラフィックの力を見立てる |
| `src/world/lite.js` | いちばん軽い画質の光（空からの光を 3 色で近似、つやと影なし） |
| `src/mikuchan.js` | みくちゃんの毛並みと動き |
| `src/kouhou.js` | 飼い主の広報ちゃんの表情・ポーズ（お話の場面にだけ出る） |
| `src/world.js`・`src/world/` | 4 つの世界 |
| `src/ui.js`・`input.js`・`gamepad.js`・`save.js`・`style.css` | 画面・操作・記録・見た目 |
| `src/audio.js`・`src/sounds/` | 音 |
| `src/main.js` | 全部をつなぐ |

## 素材の作り方

```sh
npm run models        # みくちゃん（Blender。約 3〜5 分）
npm run models:world  # 世界の小物・障害物（Blender）
npm run art           # アイコン・共有画像・入口ページの絵（Pillow）
npm run fonts         # 画面で使う文字だけのフォント。画面のことばを変えたら必ず作り直す
```

- 広報ちゃんは Tripo のモデルが元。`blender -b --factory-startup -P blender/rig_kouhou.py -- <TripoのGLB> src/models/kouhou.glb` で骨を入れ、`python3 art/kouhou_face.py <TripoのGLB> <表情の絵のフォルダ>` で表情の絵を並べる。表情は、`--base` で書き出した顔を Nano Banana に渡し、目・まゆ・口だけを変えてもらった物（元の GLB と絵は `_原本/広報ちゃん_2026-12-29/`。git には入れない）
- お話の場面は、開発サーバーで `?story=0,5` のように番号を付けて開くと、すぐ見られる（0 = はじまり、5 = おわり）
- みくちゃんのお手本は `art/reference_pompom_3colors.png`
- 世界のテクスチャは `src/world/build/README.md`、権利は `src/world/CREDITS.md`
- 音の作り方と権利は `audio/CREDITS.md`
- フォントは M PLUS Rounded 1c と Zen Maru Gothic。ロゴは Cherry Bomb One の形を `art/logo.py` で書き出したもの（どれも Google Fonts・OFL）
