# 音の素材と権利

曲・編曲・効果音は、すべてこのゲームのためのオリジナル (曲は `bgm/songs.py`・`bgm/songs_trip.py`・`bgm/beach.py`、効果音は `effects.py` が譜面。`audio/songs.py` は 2026-12-26 までの前の曲)。
演奏には、本物の楽器を 1 音ずつ録音した次の素材集を使っている。どれも CC0 1.0 (権利放棄) で、商用利用も改変も自由、表記も不要。

| 素材集 | 作者 | 権利 |
|---|---|---|
| [VCSL (Versilian Community Sample Library)](https://github.com/sgossner/VCSL) | Versilian Studios ほか | CC0 1.0 |
| [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) | Versilian Studios ほか | CC0 1.0 |
| [Black And Blue Basses](https://github.com/sfzinstruments/karoryfer.black-and-blue-basses) (曲のベース) | Karoryfer Samples | CC0 1.0 |
| [Sneakybass](https://github.com/sfzinstruments/karoryfer.sneakybass) (パリ・ニューヨークの曲のウッドベース) | Karoryfer Samples | CC0 1.0 |
| [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums) (曲のドラム) | Versilian Studios ほか | CC0 1.0 |
| [Shinyguitar](https://github.com/sfzinstruments/karoryfer.shinyguitar) (曲のギター) | Karoryfer Lecolds | CC0 1.0 |
| [SimonePiervergili-Ukulele](https://github.com/NeoSoundFonts/SimonePiervergili-Ukulele) (曲のウクレレ) | SimonePiervergili | CC0 1.0 |
| [Kajahdus](https://github.com/lehtoroni/kajahdus) (曲の響き。ヘルシンキ音楽院のホール) | lehtoroni | CC0 1.0 |

曲で使った楽器: ピアノ・マリンバ・カリンバ・グロッケン・ハープ・タンバリンは VCSL、弦の伸ばし・ピチカート・シンバルのふくらみは VSCO 2 Community Edition、ギターは Shinyguitar、ウクレレは SimonePiervergili-Ukulele、ベースは Black And Blue Basses、ドラム・シェイカーは Virtuosity Drums、部屋の響きは Kajahdus。town のシロフォン・ウッドブロック・クラベス、festival のダン・チャイン・大太鼓・タム・アゴゴ、snow の鈴・トライアングルは VCSL か Virtuosity Drums。

## 作り直し方

```sh
pip install numpy scipy            # ffmpeg も必要
python3 audio/fetch_samples.py ~/kani-samples      # 使う録音だけを取ってくる (約 1.4GB。リポジトリには入れない)
export KANI_SAMPLES=~/kani-samples
python3 audio/effects.py /tmp             # 効果音
```

曲 (BGM) の作り直し方は `bgm/README.md`。
