#!/bin/sh
# サンプル PDF に埋め込む日本語フォント(BIZ UD ゴシック・明朝 / SIL Open Font License)を取得する
set -e
cd "$(dirname "$0")" && mkdir -p fonts
base=https://github.com/google/fonts/raw/main/ofl
curl -sSfL -o fonts/BIZUDGothic-Regular.ttf "$base/bizudgothic/BIZUDGothic-Regular.ttf"
curl -sSfL -o fonts/BIZUDMincho-Regular.ttf "$base/bizudmincho/BIZUDMincho-Regular.ttf"
curl -sSfL -o fonts/OFL.txt "$base/bizudgothic/OFL.txt"
echo "fonts/ に取得しました"
