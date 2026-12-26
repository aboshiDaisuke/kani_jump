#!/bin/bash
# 録音を落として 48kHz float WAV にする。 bash fetch.sh <作業フォルダ> [一覧ファイル]
# 結果は <作業フォルダ>/f32。途中で切れても、もう一度動かせば足りない分だけ取る。
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; w="$1"; list="${2:-$here/samples.txt}"
mkdir -p "$w/raw" "$w/f32"; export w
tr '\t' '\n' < "$list" | xargs -P 16 -n 2 sh -c '[ -s "$w/raw/$1" ] || { curl -sfL --retry 3 -o "$w/raw/$1.part" "$0" && mv "$w/raw/$1.part" "$w/raw/$1"; } || echo "取れない: $1"'
cut -f2 "$list" | xargs -P 8 -I{} sh -c 'f="{}"; o="$w/f32/${f%.*}.wav"; [ -s "$o" ] || { afconvert -f WAVE -d LEF32@48000 "$w/raw/$f" "$o.part" && mv "$o.part" "$o"; } || echo "変換できない: $f"'
want=$(cut -f2 "$list" | sed 's/\.[^.]*$//' | sort -u | wc -l | tr -d ' ')
have=$(cut -f2 "$list" | sed 's/\.[^.]*$//' | sort -u | while read -r n; do [ -s "$w/f32/$n.wav" ] && echo; done | wc -l | tr -d ' ')
echo "録音 $have / $want"; [ "$have" = "$want" ]
