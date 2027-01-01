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

## 追加の効果音と街の環境音

配布元で CC0 1.0 を確認した録音を使用。Freesound は各ページの公開プレイヤー用高音質 MP3 を使う。登録・ログインは不要。街名はゲーム内の使用場所を表す。録音地は素材ごとに異なる。

| 音の名前 | 素材名 | 作者 | 配布ページ | 権利 |
|---|---|---|---|---|
| ボス登場（bossCame） | VCSL / Timpani 1・Tom 2・Marimba | Versilian Studios ほか | https://github.com/sgossner/VCSL | CC0 1.0 |
| ボス登場・命中・撃破・あれっ（bossCame・bossHit・bossDown・oops） | VSCO 2 CE / Cello Section pizzT | Sam Gossner・Simon Dalzell | https://github.com/sgossner/VSCO-2-CE | CC0 1.0 |
| ネコ部長の声（neko） | SND_CatHighMeows.wav | megrez7274 | https://freesound.org/people/megrez7274/sounds/508686/ | CC0 1.0 |
| ネコ部長の書類（neko） | Paper flipping (3.16).wav | sechavez3499 | https://freesound.org/people/sechavez3499/sounds/586519/ | CC0 1.0 |
| タコ船長の砂（tako） | Thick Sand Movements（米粒を使った砂の効果音） | IENBA | https://freesound.org/people/IENBA/sounds/851733/ | CC0 1.0 |
| タコの足・おばけの太鼓・雪玉の転がり（tako・chochin・yuki） | VCSL / Frame Drum | Versilian Studios ほか | https://github.com/sgossner/VCSL | CC0 1.0 |
| お掃除ロボ（robo） | vacuum cleaner 2.wav | 5ro4 | https://freesound.org/people/5ro4/sounds/701272/ | CC0 1.0 |
| キツネの声（kitsune） | Dogs respond to barking fox（キツネの声の部分） | SoundsLikeYukon | https://freesound.org/people/SoundsLikeYukon/sounds/865258/ | CC0 1.0 |
| キツネの葉（kitsune） | Rustling leaves.wav | Elandre01 | https://freesound.org/people/Elandre01/sounds/594400/ | CC0 1.0 |
| おばけちょうちん（chochin） | VCSL / Ocarina, Typical | Versilian Studios ほか | https://github.com/sgossner/VCSL | CC0 1.0 |
| 雪玉（yuki） | Walking in hard snow (crunching).WAV | DigPro120 | https://freesound.org/people/DigPro120/sounds/639269/ | CC0 1.0 |
| パンの皮（pan） | bread crunch.wav | mealwyrm | https://freesound.org/people/mealwyrm/sounds/495813/ | CC0 1.0 |
| パンを投げる風（pan） | Foley_Clothes_Jacket_Whoosh_Sequence_Stereo.wav | Nox_Sound | https://freesound.org/people/Nox_Sound/sounds/495390/ | CC0 1.0 |
| 怪盗の逃げ足（kaitou） | Running footsteps on wood.WAV | thomasanthony321 | https://freesound.org/people/thomasanthony321/sounds/682772/ | CC0 1.0 |
| 怪盗の宝の袋（kaitou） | Coin Bag Jangling Shake.wav | ralph.whitehead | https://freesound.org/people/ralph.whitehead/sounds/565700/ | CC0 1.0 |
| バグのノイズ（bagu） | radio static LW.wav | swiftoid | https://freesound.org/people/swiftoid/sounds/84915/ | CC0 1.0 |
| ヤドカリの貝殻（yado） | Sea shells.WAV | Lian3 | https://freesound.org/people/Lian3/sounds/595630/ | CC0 1.0 |
| ヤドカリの石（yado） | Rocks - hits | JoseDu | https://freesound.org/people/JoseDu/sounds/328926/ | CC0 1.0 |
| ボス命中（bossHit） | VCSL / Tom 1・Woodblock・Marimba | Versilian Studios ほか | https://github.com/sgossner/VCSL | CC0 1.0 |
| ボス撃破（bossDown） | VCSL / Timpani 1・Tom 2・Tom 1 | Versilian Studios ほか | https://github.com/sgossner/VCSL | CC0 1.0 |
| いまだ（bossLast） | VCSL / Marimba・Glockenspiel | Versilian Studios ほか | https://github.com/sgossner/VCSL | CC0 1.0 |
| おっとっと・あれっ（bossMissed・oops） | VSCO 2 CE / Clarinet stac | Sam Gossner・Simon Dalzell | https://github.com/sgossner/VSCO-2-CE | CC0 1.0 |
| 回想の小窓を開く・閉じる・こうほうちゃんの声（memoryOpen・memoryClose・owner） | VSCO 2 CE / Harp | Sam Gossner・Simon Dalzell | https://github.com/sgossner/VSCO-2-CE | CC0 1.0 |
| 回想の小窓を開く（memoryOpen） | VCSL / Ocarina, Typical | Versilian Studios ほか | https://github.com/sgossner/VCSL | CC0 1.0 |
| みくちゃんの声（miku） | VCSL / Kalimba, Tanzania・Marimba | Versilian Studios ほか | https://github.com/sgossner/VCSL | CC0 1.0 |
| 品物をもらう（gift） | VCSL / Kalimba, Tanzania・Glockenspiel | Versilian Studios ほか | https://github.com/sgossner/VCSL | CC0 1.0 |
| 場面の布（wipe） | Foley_Clothes_Jacket_Whoosh_Sequence_Stereo.wav | Nox_Sound | https://freesound.org/people/Nox_Sound/sounds/495390/ | CC0 1.0 |
| 星（star） | VCSL / Marimba・Kalimba, Tanzania | Versilian Studios ほか | https://github.com/sgossner/VCSL | CC0 1.0 |
| 貝がらの集計（tally） | VCSL / Kalimba, Tanzania | Versilian Studios ほか | https://github.com/sgossner/VCSL | CC0 1.0 |
| 海（air-beach）波と遠くのカモメ | Felixstowe_beach_waves_close_stones_seagulls_stereo.wav | nickmaysoundmusic | https://freesound.org/people/nickmaysoundmusic/sounds/585622/ | CC0 1.0 |
| 町（air-town）自転車のベル | bicycle-bell_19.wav | newagesoup | https://freesound.org/people/newagesoup/sounds/383631/ | CC0 1.0 |
| 町（air-town）遠くの道路・ニューヨーク（air-newyork）行き交う車 | street light distant traffic and couple of cars pass Verdun, Montreal, Canada.flac | kyles | https://freesound.org/people/kyles/sounds/637857/ | CC0 1.0 |
| おまつり（air-festival）太鼓と鳴り物 | VCSL（Bass Drum 1、Frame Drum、Claves、Agogo Bells） | Versilian Studios ほか | https://github.com/sgossner/VCSL | CC0 1.0 |
| おまつり（air-festival）人波・五反田（air-gotanda）駅前のざわめき | nakano_station_kitaguchi_mae_90stereo.wav | markystar | https://freesound.org/people/markystar/sounds/75248/ | CC0 1.0 |
| 雪（air-snow）冬のそよ風 | air tone cold constant light wind +distant winter village sounds Quaqtaq, Nunavik1.flac | kyles | https://freesound.org/people/kyles/sounds/450141/ | CC0 1.0 |
| 京都（air-kyoto）竹林の鳥とせせらぎ | Birds, wind through bamboo and a little waterstream - Japan - Binaural | tomasloos | https://freesound.org/people/tomasloos/sounds/843520/ | CC0 1.0 |
| 京都（air-kyoto）風鈴風の響き | VCSL（Finger Cymbals） | Versilian Studios ほか | https://github.com/sgossner/VCSL | CC0 1.0 |
| パリ（air-paris）カフェのおしゃべり | QUIET CAFE, CHATTER, MILK FROTHING MACHINE, atmos atmosphere wildtrack ambience.mp3 | Anya_Media | https://freesound.org/people/Anya_Media/sounds/437461/ | CC0 1.0 |
| サイバー（air-cyber）サーバーの送風機 | 070916 Machine room server rack fans 3.wav | thaighaudio | https://freesound.org/people/thaighaudio/sounds/349689/ | CC0 1.0 |

### 追加分だけを作り直す

3d 直下から実行する。作業先はリポジトリの外の専用フォルダにする。初回は curl とインターネット接続が必要。ffmpeg は仮想環境の imageio-ffmpeg を使う。元の effects と曲は書き換えない。

```sh
W="$(mktemp -d /tmp/kani-sfx.XXXXXX)"
python3 -m venv "$W/venv"
. "$W/venv/bin/activate"
python -m pip install numpy scipy soundfile requests imageio-ffmpeg
export PYTHONDONTWRITEBYTECODE=1 KANI_SAMPLES="$W/samples"
python audio/fetch_extra.py "$KANI_SAMPLES"
python audio/attacks.py "$W/attack"
python audio/extra.py "$W"
python audio/ambience.py "$W/air"
```

楽器は `extra-samples.txt` に記した録音を指定版から取得する。攻撃音と街の録音の取得先は各プログラム内にある。布の音にも攻撃音と同じ録音の別の部分を使うため、先に `attacks.py` を実行する。

`src/sounds/extra.json` の各組は `extra.mp3` の開始秒と長さ。頭の目印と間隔は `effects.py` に合わせる。`air-*.mp3` は各街のモノラル録音で、0.25 秒から 16.25 秒までをくり返す。前後の余白にも同じ音をつないである。
