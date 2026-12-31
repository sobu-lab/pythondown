# 売上レポート

CSVを読み込んで、表とグラフを表示します。

```{python}
data = read_csv("sales.csv")
monthly = data.group_sum("month", "sales")
table(monthly)
```

```{python}
chart(monthly, x="month", y="sales")
```

偶数だけ表示する例です。

```{python}
for n in range(1, 9):
    if n % 2 == 0:
        print(f"**{n}** is even")
```

表示用のコードブロックは実行されません。

```python
print("this is only displayed")
```
