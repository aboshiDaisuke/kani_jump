# 音の素材と権利

曲・編曲・効果音は、すべてこのゲームのためのオリジナル (`songs.py`・`effects.py` が譜面)。
演奏には、本物の楽器を 1 音ずつ録音した次の素材集を使っている。どちらも CC0 1.0 (権利放棄) で、商用利用も改変も自由、表記も不要。

| 素材集 | 作者 | 権利 |
|---|---|---|
| [VCSL (Versilian Community Sample Library)](https://github.com/sgossner/VCSL) | Versilian Studios ほか | CC0 1.0 |
| [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) | Versilian Studios ほか | CC0 1.0 |

## 作り直し方

```sh
pip install numpy scipy            # ffmpeg も必要
python3 audio/fetch_samples.py ~/kani-samples      # 使う録音だけを取ってくる (約 1.4GB。リポジトリには入れない)
export KANI_SAMPLES=~/kani-samples
python3 audio/build_music.py beach /tmp   # 曲ごと: title / beach / town / festival / snow
python3 audio/effects.py /tmp             # 効果音
```
