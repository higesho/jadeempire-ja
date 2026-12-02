#!/bin/sh
# 組み立てたデータを開発用の JadeJP フォルダへ写す
cd "$(dirname "$0")/.."
python tools/make_data.py || exit 1
mkdir -p ../JadeJP/fonts
cp dll/data/dialog.tlk ../JadeJP/
cp dll/data/fonts/* ../JadeJP/fonts/
