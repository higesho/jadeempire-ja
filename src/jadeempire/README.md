# ジェイド・エンパイア 日本語化 ソース

Jade Empire: Special Edition（GOG 版）用の `dinput8.dll`（ゲームのフォルダに置くと日本語になる）と、訳の文を組み立てる道具です。

- `dll/` … dinput8.dll の本体。`build.bat`（Visual Studio の x86 の cl）で `dinput8.dll` を作ります。`build.bat test` は試験用の仕組み（`JEJP_TEST`）を入れた `test\dinput8.dll` を作ります（配布しません）
  - 本物の `dinput8.dll`（Windows の System フォルダ）の関数をすべてそのまま渡します
  - 訳の `dialog.tlk` と日本語のフォント（`fonts\asian.*` ほか）を DLL の資源に持ち、初回に `%LOCALAPPDATA%\JadeEmpireJP\` へ書き出して、ゲームが開くファイルをそちらへ振り替えます
  - ゲームに入っている行頭・行末の禁則処理を有効にします
  - セーブのフォルダ名など、UTF-8 の日本語を含むファイル名を Unicode 版の関数で扱います
- `tools/extract.py` … `dialog.tlk` と会話・日誌などのデータから英文を抜き出し、話し手ごとの束に分ける
- `tools/make_gloss.py` … 用語集から束ごとの用語の表を作る
- `tools/check_out.py`・`tools/check_all.py` … 訳を検査する
- `tools/unify.py` … 訳の揺れをそろえる（組み立てのときに当てる）
- `tools/build_tlk.py` … 訳から日本語の `dialog.tlk` を作る
- `tools/mkfont.py` … ゲームのフォント形式（`.abc`・`.sbm`）で日本語の字形を作る
- `tools/make_data.py` … DLL に入れるデータ（`dll/data/`）をそろえる
- `tools/make_dist.py` … 配布用の zip を作る
- `tools/win.py` … 試験版を起動し、窓をプロセス番号で特定して画面を撮ったり入力を送ったりする
- `tools/tlk.py`・`gff.py`・`res.py`・`pe.py` … ゲームのファイル形式を読む
- `dist_src/` … 配布物に入れる説明書とフォントのライセンス

必要なもの: Python 3（`Pillow`、`pefile`、`capstone`）、Visual Studio。
ゲーム本体・訳のファイル・フォントは各自で用意してください。
