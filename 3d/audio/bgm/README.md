# BGM（生楽器の録音だけ）

`songs.js` が譜面。5 曲とも、ソ・ラ・ド・ソ の 4 つの音（みくちゃん）の節で始まる。どの曲も 48 小節。

曲調は「ピアノポップ」（2026-12-26 ユーザーの感想「もっと楽しそうなポップな音にして」を受けて、3 つの案から選ばれた物）。
5 曲に共通の芯は、明るい 8 分のピアノ・動くエレキベース・スティックのスネア（2・4 拍）とバスドラム・弦をはじく合いの手。和音は 3 和音だけで、はねない。
道すじは A → A' → B → すこし軽い間 → もりあがる A → しめ（title だけ A → B → A → 軽い間 → B → A）。

| 曲 | その世界の楽器 |
|---|---|
| title | ピチカート・ハープ |
| beach | マリンバ・ピチカート・ボンゴ |
| town | ピチカート（4 つ打ちのバスドラム） |
| festival | ダン・チャイン（箏に近い撥弦）・大小の太鼓 |
| snow | ハープ・グロッケン・鈴 |

| ファイル | 中身 |
|---|---|
| `songs.js` | 5 曲の譜面と編曲。速さ・小節数を変えたら `src/audio.js` の `TRACKS` も同じ値にする |
| `score.js` | 譜面を読む道具（和音の押さえ方・ハモり・8 マスか 16 マスで書く刻み） |
| `engine.js` | 録音を並べて演奏する部分（スキル live-bgm の鳴らし方と響きを使い、ポップの編成に直した物） |
| `tune.py`・`tuning.json` | 録音 1 本ずつの高さのずれを測る道具と、その結果。録音を足したら `python3 tune.py $W/f32` |
| `build.js` | 演奏 → つなぎ目のない輪にする → 音量をそろえる → mp3 |
| `verify.py` | mp3 を戻して、長さ・つなぎ目・重ねたときの大きさを確かめる |
| `samples.txt`・`fetch.sh` | 使う録音の一覧と、取ってくる道具（約 2.3GB。リポジトリには入れない） |

```sh
W=~/kani-bgm; mkdir -p $W/wav
export FFMPEG=ffmpeg                  # 無ければ npm の ffmpeg-static など
bash fetch.sh $W samples.txt          # 録音を取る（Mac の afconvert を使う）
node build.js $W/f32 $W/wav ../../src/sounds          # 全曲。曲名を後ろに付けると、その曲だけ
python3 verify.py ../../src/sounds $W/wav             # numpy がいる
```

title の 102BPM は、ムービー（`src/movie.js` の `BEAT`）と合わせてあるので変えない。
