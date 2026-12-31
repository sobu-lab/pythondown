# Pythondown VS Code拡張

Markdownファイルを開いて、コマンドパレットから使います。

- `Pythondown: Preview` — 横にプレビュー表示（保存で更新）
- `Pythondown: Export HTML` — HTMLファイルへ書き出し

## 形式

VS Code拡張は、フォルダの中に `package.json`（拡張の定義）と
JavaScriptの本体（`extension.js`）を置く形式です。
配布するときは `.vsix` という1ファイルにまとめます。

## 試し方

1. VS Codeでこのリポジトリのフォルダを開く
2. `vscode` フォルダを開いて F5（拡張開発ホストが起動）
3. 新しいウィンドウで `examples/demo.md` を開き、プレビューコマンドを実行

Pythonが必要です。設定 `pythondown.pythonPath` で実行ファイルを変更できます。
