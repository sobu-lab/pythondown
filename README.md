# Pythondown

Markdownの本文はそのままに、関数部分だけPython風の構文で書ける文書変換ツールです。

実行環境なしで変換できます。実行用ブロックは許可リスト方式の解釈器で処理し、`eval`/`exec` は使いません。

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

## 実行用ブロックで使えるもの

変数、計算、比較、`if`、`for`、関数定義、f文字列、リスト、辞書。

組み込み関数: `print`、`read_csv`、`table`、`chart`、`len`、`sum`、`min`、
`max`、`sorted`、`range`、`round`、`str`、`int`、`float`

表のメソッド: `head`、`select`、`sort_by`、`where`、`group_sum`

`import` や、許可リストにない操作は拒否されます。

## 状態

試作版です。Markdown対応は一部のみ（見出し、段落、リスト、太文字、
インラインコード、リンク、コードブロック）。

作者: sobu-lab
