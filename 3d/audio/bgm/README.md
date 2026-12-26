# BGM（生楽器の録音だけ）

`songs.js` が譜面。5 曲とも、ソ・ラ・ド・ソ の 4 つの音（みくちゃん）の節で始まる。

| ファイル | 中身 |
|---|---|
| `songs.js` | 5 曲の譜面と編曲。速さ・小節数を変えたら `src/audio.js` の `TRACKS` も同じ値にする |
| `score.js` | 譜面を読む道具（和音の押さえ方・ベースの音） |
| `engine.js`・`basstune.json` | 録音を並べて演奏する部分（スキル live-bgm の写しを、くり返し用に直した物） |
| `build.js` | 演奏 → つなぎ目のない輪にする → 音量をそろえる → mp3 |
| `verify.py` | mp3 を戻して、長さ・つなぎ目・重ねたときの大きさを確かめる |
| `samples.txt`・`fetch.sh` | 使う録音の一覧と、取ってくる道具（約 1.6GB。リポジトリには入れない） |

```sh
W=~/kani-bgm; mkdir -p $W/wav
export FFMPEG=ffmpeg                  # 無ければ npm の ffmpeg-static など
bash fetch.sh $W samples.txt          # 録音を取る（Mac の afconvert を使う）
node build.js $W/f32 $W/wav ../../src/sounds          # 全曲。曲名を後ろに付けると、その曲だけ
python3 verify.py ../../src/sounds $W/wav             # numpy がいる
```

title の 102BPM は、ムービー（`src/movie.js` の `BEAT`）と合わせてあるので変えない。
