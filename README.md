# Pythondown

Markdownの本文はそのままに、関数部分だけPython風の構文で書ける文書変換ツールです。

実行環境なしで変換できます。実行用ブロックは許可リスト方式の解釈器で処理し、`eval`/`exec` は使いません。Pythonの標準ライブラリだけで動きます。

> Markdown with safe Python-syntax blocks. Tables and charts from CSV,
> without a Python execution environment.

デモ: https://sobu-lab.github.io/pythondown/

## 考え方

- 本文は普通のMarkdown
- コード表示は普通のコードブロック: ` ```python `
- 実行用は波括弧付き: ` ```{python} `
- CSVを読み込んで、pandas風に表やグラフを表示できる（pandas自体は不要）

## 例

````markdown
# 売上レポート

```{python}
data = read_csv("sales.csv")
monthly = data.group_sum("month", "sales")
table(monthly)
```

```{python}
chart(monthly, x="month", y="sales")
```
````

## 使い方

```sh
python3 pythondown.py examples/demo.md demo.html
```

## VS Code拡張

プレビュー表示（保存で更新）とHTML書き出しができます。
変換はパソコンに入っているPythonを実行します。

`.vsix` は [Releases](https://github.com/sobu-lab/pythondown/releases) から
ダウンロードして、VS Codeの「VSIXからインストール」で入れられます。
ソースは `vscode` フォルダにあります。

## Markdown対応

見出し、段落、リスト（番号付き・入れ子・チェックリスト）、太文字、斜体、
打ち消し線、インラインコード、リンク、画像、引用、水平線、表、脚注、
コードブロック。見た目はGitHub風です。

コードの色付けはPython・Rust・JavaScript・TypeScriptに対応しています。

## 実行用ブロックで使えるもの

変数、計算、比較、`if`、`for`、関数定義、f文字列、リスト、辞書。

組み込み関数: `print`、`read_csv`、`table`、`chart`、`len`、`sum`、`min`、
`max`、`sorted`、`range`、`round`、`str`、`int`、`float`

表のメソッド: `head`、`select`、`sort_by`、`where`、`group_sum`

`import` や、許可リストにない操作は拒否されます。

## デモの自動生成

`examples/demo.md`、`examples/sales.csv`、`pythondown.py` が変わると、
GitHub Actionsが `docs/index.html` を自動生成します。

## ライセンス

MIT

作者: sobu-lab
