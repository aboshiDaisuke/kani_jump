# 音の素材と権利

曲・編曲・効果音は、すべてこのゲームのためのオリジナル (曲は `bgm/songs.js`、効果音は `effects.py` が譜面。`songs.py` は 2026-12-26 までの前の曲)。
演奏には、本物の楽器を 1 音ずつ録音した次の素材集を使っている。どれも CC0 1.0 (権利放棄) で、商用利用も改変も自由、表記も不要。

| 素材集 | 作者 | 権利 |
|---|---|---|
| [VCSL (Versilian Community Sample Library)](https://github.com/sgossner/VCSL) | Versilian Studios ほか | CC0 1.0 |
| [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) | Versilian Studios ほか | CC0 1.0 |
| [Sneakybass](https://github.com/sfzinstruments/karoryfer.sneakybass) (曲のベース) | Karoryfer Samples | CC0 1.0 |
| [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums) (曲のドラム) | Versilian Studios ほか | CC0 1.0 |
| [Swirly Drums](https://github.com/sfzinstruments/karoryfer.swirly-drums) (曲のブラシ) | Karoryfer Samples | CC0 1.0 |

曲で使った世界ごとの楽器: マリンバ・ダン・チャイン・ハープ・グロッケン・太鼓 (大太鼓とタム) は VCSL、弦の伸ばしとつまびきは VSCO 2 Community Edition。

## 作り直し方

```sh
pip install numpy scipy            # ffmpeg も必要
python3 audio/fetch_samples.py ~/kani-samples      # 使う録音だけを取ってくる (約 1.4GB。リポジトリには入れない)
export KANI_SAMPLES=~/kani-samples
python3 audio/effects.py /tmp             # 効果音
```

曲 (BGM) の作り直し方は `bgm/README.md`。
