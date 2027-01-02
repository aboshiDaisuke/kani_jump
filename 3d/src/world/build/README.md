# 世界の素材の作り方

ゲームが読むのは `../tex/` の画像と `../../models/{beach,town,festival,snow,critters,flock,items}.glb` だけ。
ここにあるのは、それを作り直すための道具。`3d/` で実行する。`$W` は作業用のフォルダ（リポジトリの外に置く）。

## 形だけ直すとき

```sh
blender -b --factory-startup -P blender/build_assets.py -- src/models            # 全部 (30 秒ほど)
blender -b --factory-startup -P blender/build_assets.py -- src/models town       # 1 つだけ
```

- `props_<世界>.py` … 小物・障害物の形。名前は `<世界>_<種類>` が障害物、`<頭文字>_…` が背景の小物、`gate_<世界>` が入口の門
- `props_critters.py` … 踏める敵 = お話の仲間 4 人（ヤドカリ・おそうじロボット・ちびおばけ・ミニ雪だるま）
- `props_flock.py` … 鳥のむれ（胴と左右の羽を別々に作り、羽ばたきは JS で回す）
- `props_pals_<世界>.py` … 追加の世界 (kyoto・paris・newyork・cyber) の、踏める仲間と鳥のむれ。どの場面にも出るので、世界とは別の glb にして、はじめに読む。道具は `pals.py`
- `sky_<世界>.py` … 追加の世界の空の絵 (Python 3 と numpy・Pillow だけで描ける。道具は `skykit.py`)
- `props_items.py` … 拾える物
- `shops.py` … 店の中身（そば・理容・毛糸・魚）と、季節のポスター。棚の絵 `g_*`・`poster1`・`poster2`（夏）が合わない所に使う
- `shapes.py` … 箱・筒・布などの部品 ／ `kit.py` … 陰を頂点に焼いて glb に書き出す

部品は 1.3m 以上・0.62m 以上・それ未満の 3 段に自動で分かれ、遠くのチャンクと影の絵では小さい部品を省く。
小さくても遠くまで見せたい部品には `.keep = True` を付ける。

## テクスチャから作り直すとき

Blender 5.2・Python 3（numpy・Pillow）・cwebp・Playwright が要る。

```sh
B=src/world/build
python3 $B/fetch.py $W/dl                                                              # CC0 素材を取ってくる (一覧は manifest.py)
blender -b --factory-startup --disable-autoexec -P $B/foliage.py -- $W/dl $W/foliage   # 葉の絵
blender -b --factory-startup -P $B/goods.py -- $W/goods                                # 店先の棚の絵
node $B/signs.mjs $W/goods $W/signs.png $W/decals.png                                  # 看板と地面の絵 (playwright の入ったフォルダで実行)
python3 $B/pack.py $W/dl src/world/tex $W                                              # 縮めて束ねる
blender -b --factory-startup -P $B/sky.py -- $W/dl $W/sky                              # 空と遠景 (1 世界 2 分ほど)
python3 $B/pack_sky.py $W/sky src/world/tex beach town festival snow
python3 $B/mend_sky.py src/world/tex/sky_beach.webp $W/sky_beach.webp && cp $W/sky_beach.webp src/world/tex/  # 浜の空の、切れた雲をかくす (作り直した物に 1 回だけ)
```

- 看板の位置は `../sign_cells.json`、地面の絵は `../decal_cells.json`、葉は `../foliage_cells.json`。JS と Blender が同じ物を読む
- 配置は `../layout/<世界>.js`、光と空気の色は `../looks.js`（追加の世界は `../look/<世界>.js`）
- `signs.mjs` は同じフォルダの `mochiy-pop-one.woff2`（使う文字だけのサブセット。画面のフォントとは別）を読む。バッジの文字を変えたら、先に Google Fonts から取り直す

## 見た目の確認

`npm run dev` で `/dev/world.html` を開く。`?world=town&showcase=obstacles&quality=low&stats` のように指定する（一覧はページの先頭のコメント）。
