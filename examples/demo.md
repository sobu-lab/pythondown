# Pythondown デモ

Markdownの本文はそのままに、関数部分だけPython風の構文で書けます。
このページは `examples/demo.md` からプログラムで生成されています。

## Markdownの表現

段落の中に **太文字**、`インラインコード`、[リンク](https://github.com/sobu-lab/pythondown) を書けます。

- リスト項目1
- リスト項目2
- リスト項目3

### 見出し3

#### 見出し4

*斜体* と ~~打ち消し線~~ も書けます。脚注も使えます[^1]。

[^1]: 脚注の本文です。

> 引用です。
> 複数行もまとまります。

---

| 項目 | 値 |
| --- | --- |
| りんご | 100 |
| みかん | 80 |

1. 番号付き1
2. 番号付き2

- 親項目
  - 入れ子項目
- [x] 完了したタスク
- [ ] 未完了のタスク

![代替テキスト](https://github.githubassets.com/images/modules/logos_page/GitHub-Mark.png)

表示用のコードブロックは実行されません。Python・Rust・JavaScript・TypeScriptは色付けされます。

```python
def greet(name):  # あいさつ
    return f"hello {name}" * 1
```

```rust
fn greet(name: &str) -> String {  // あいさつ
    format!("hello {name}")
}
```

```javascript
function greet(name) {  // あいさつ
  return "hello " + name;
}
```

```typescript
interface User { name: string }  // 型
const greet = (user: User): string => "hello " + user.name;
```

## 計算と関数

```{python}
def greet(name):
    return f"hello {name}"

print(greet("world"))
print(1 + 2 * 3)
```

## 繰り返しと条件分岐

偶数だけ表示します。

```{python}
for n in range(1, 9):
    if n % 2 == 0:
        print(f"**{n}** is even")
```

## リストと辞書

```{python}
x = [3, 1, 2]
d = {"a": 10}
total = 0
for n in sorted(x):
    if n > 1:
        total = total + n
print(f"total={total} len={len(x)} sum={sum(x)} min={min(x)} max={max(x)}")
print(f"round={round(1.234, 2)} str={str(1)} int={int('2')} float={float('1.5')} dict={d['a']}")
```

## CSVから表

CSVを読み込んで、月ごとに集計して表にします。

```{python}
data = read_csv("sales.csv")
monthly = data.group_sum("month", "sales")
table(monthly)
```

## CSVからグラフ（棒）

```{python}
chart(monthly, x="month", y="sales")
```

## CSVからグラフ（折れ線）

```{python}
chart(monthly, x="month", y="sales", kind="line")
```

## 表の操作

先頭2件、列の選択、並び替えです。

```{python}
table(data.head(2).select("month", "sales").sort_by("sales", reverse=True))
```

地域で絞り込んで集計します。

```{python}
table(data.where("region", "east").group_sum("region", "sales"))
```
