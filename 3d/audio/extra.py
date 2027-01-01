"""追加の音。KANI_SAMPLES は fetch_extra.py の保存先。出力は extra の 2 ファイルだけ。"""
import json
from pathlib import Path
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

from effects import Fx, OUT, hop, run, up
from engine import SR, write

BOSSES = 'neko tako robo kitsune chochin yuki pan kaitou bagu yado'.split()


def cloth(work):
    # ジャケットをひと振り。布が画面を覆う瞬間に音の山が来るように。
    x, rate = sf.read(work / 'attack' / 'jacket.mp3', always_2d=True)
    y = x[round(1.51 * rate):round(1.84 * rate)]
    y = resample_poly(y, SR, rate, axis=0)
    return np.tanh(y / (4 * np.sqrt(np.mean(y ** 2))))


def sounds(work):
    # 各行は 名前・平均の目安 (dBFS)・ピーク上限・録り分け。高い音は控えめにする。
    yield 'bossCame', -18.5, .78, [
        Fx(.96).h('timp', 'lo', semis=3).h('tomlow', 'l', g=.8)
        .n('vcpizz', 'C4', .012, g=1.2, bend=hop(7, .28))
        .n('marimba', 'G4', .028, g=1.2).n('marimba', 'C5', .115, g=1.25)]
    for key in BOSSES:
        takes = []
        for n in (1, 2):
            x, rate = sf.read(work / 'attack' / f'{key}{n}.wav', always_2d=True)
            assert rate == SR and len(x) > .1 * SR
            takes.append(x)
        yield key, -24 if key != 'bagu' else -26, .49, takes
    yield 'bossHit', -21.5, .66, [
        Fx(.36).h('tom', 'h').h('wood', 'x', g=.7, semis=-3)
        .n('vcpizz', 'D4', .004, g=1.4, bend=hop(5, .12)).n('marimba', 'G4', .018)]
    # 勝利の既存のファンファーレの下に、弾んで遠ざかる低い音を置く
    yield 'bossDown', -22, .62, [
        Fx(.69).h('timp', 'hi', semis=-3).h('tomlow', 'l', .065)
        .n('vcpizz', 'C4', .01, g=1.3, bend=up(10, .24)).h('tom', 'h', .17, v=.55)]
    yield 'bossLast', -22, .54, [
        run(Fx(.58), 'marimba', ['G4', 'C5', 'E5', 'G5'], .075)
        .n('glock', 'G5', .225, g=.48)]
    yield 'bossMissed', -26, .39, [
        run(Fx(.44), 'clarstac', ['E5', 'D5', 'G4'], .091, bend=up(-2, .145))]
    yield 'memoryOpen', -25, .4, [
        run(Fx(.55), 'harp', ['G4', 'C5', 'E5', 'G5'], .043)
        .n('ocarina', 'C5', .01, .21, .55, .44, bend=hop(7, .25))]
    yield 'memoryClose', -27, .36, [
        run(Fx(.32), 'harp', ['E5', 'C5', 'G4'], .045, v=.56)]
    # お話の声。1 行に 1 回だけ、短い一節で話しかける (1 文字ごとには鳴らさない)。順に ふつう・ふつう・「？」・「！」・「！」
    # こうほうちゃんは やわらかいハープ、みくちゃんは ころんとした カリンバとマリンバ。お話の曲と同じハ長調の音だけ
    yield 'owner', -28, .3, [
        run(Fx(sec, seed=i, wet=.5), 'harp', notes, gap, v=.55, dur=.5)
        for i, (sec, gap, notes) in enumerate([
            (.8, .13, ['E4', 'G4']), (.8, .13, ['G4', 'E4']), (.85, .14, ['E4', 'G4', 'C5']), (.85, .075, ['C4', 'G4', 'E5']), (.85, .075, ['G4', 'C5', 'E5'])])]
    yield 'miku', -29, .3, [
        run(run(Fx(sec, seed=i, wet=.5), 'kalimba', notes, gap, v=.6), 'marimba', notes, gap, v=.5, g=.5, bend=hop(1, .06))
        for i, (sec, gap, notes) in enumerate([
            (.55, .11, ['C5', 'E5']), (.55, .11, ['E5', 'D5']), (.6, .12, ['C5', 'D5', 'G5']), (.6, .07, ['G4', 'C5', 'G5']), (.6, .07, ['E5', 'C5', 'A5'])])]
    yield 'gift', -24, .45, [
        run(Fx(.53), 'kalimba', ['C5', 'E5', 'G5'], .066)
        .n('glock', 'C6', .16, g=.45)]
    yield 'wipe', -27, .37, [cloth(work)]
    yield 'star', -25, .39, [
        Fx(.24).n('marimba', p, bend=hop(1, .07)).n('kalimba', p, .01, g=.45)
        for p in ('C5', 'E5', 'G5')]
    yield 'tally', -29, .3, [
        run(Fx(.18), 'kalimba', ['G5', 'C6', 'E6'], .036, v=.5)]
    yield 'oops', -27, .35, [
        Fx(.32).n('vcpizz', 'E4', bend=hop(4, .085))
        .n('clarstac', 'G4', .082, .115, .6, .6, bend=up(-4, .15))]


def finish(source, rms, peak):
    x = source.out() if isinstance(source, Fx) else source
    x = sosfilt(butter(2, [55, 8100], 'band', fs=SR, output='sos'), x, axis=0)
    # 頭の空白を詰め、両端をゼロへ。mp3 の隣の音がはみ出ないよう間隔も空ける。
    env = np.abs(x).max(axis=1)
    start = np.flatnonzero(env > .045 * env.max())[0]
    x = x[max(0, start - round(SR * .004)):]
    for edge, seconds in [(x, .003), (x[::-1], .028)]:
        n = round(SR * seconds)
        edge[:n] *= np.sin(np.linspace(0, np.pi / 2, n))[:, None] ** 2
    x *= min(10 ** (rms / 20) / np.sqrt(np.mean(x ** 2)), peak / np.abs(x).max())
    x = np.pad(x, ((round(.002 * SR), round(.002 * SR)), (0, 0)))
    return np.broadcast_to(x, (len(x), 2))


def main(work):
    # effects.py と同じ目印。再生時にそれぞれの mp3 の頭を探す。
    mark = np.zeros((int(.25 * SR), 2), np.float32)
    k = int(.1 * SR)
    mark[k:k + 220] = (np.sin(np.arange(220) / 220 * np.pi * 8) * .9)[:, None]
    gap = np.zeros((int(.06 * SR), 2), np.float32)
    parts, at, regions = [mark], len(mark), {}
    for name, rms, peak, takes in sounds(work):
        regions[name] = []
        for sound in takes:
            y = finish(sound, rms, peak)
            # MP3 の圧縮で立ち上がりの直前にも微小な波が出る。前の空白から再生する。
            lead = round(.007 * SR) if at > len(mark) else 0
            regions[name].append([round((at - lead) / SR, 4), round((len(y) + lead) / SR, 4)])
            parts.extend((y, gap))
            at += len(y) + len(gap)
    wav = work / 'extra.wav'
    write(wav, np.concatenate(parts))
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', str(wav),
                    '-c:a', 'libmp3lame', '-b:a', '128k', '-map_metadata', '-1', str(OUT / 'extra.mp3')], check=True)
    (OUT / 'extra.json').write_text(json.dumps(regions, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
