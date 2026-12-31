# Pythondown

Markdown with safe Python-syntax blocks. No Python execution environment is
needed to render a document: executable blocks are interpreted with an
allowlist AST interpreter, never with `eval`/`exec`.

## Idea

- Body text is ordinary Markdown.
- Display code uses an ordinary code block: ` ```python `
- Executable code uses braces: ` ```{python} `
- CSV files can be read and shown as tables and charts, pandas-style,
  without pandas.

## Example

````markdown
# Sales report

```{python}
data = read_csv("sales.csv")
monthly = data.group_sum("month", "sales")
table(monthly)
```

```{python}
chart(monthly, x="month", y="sales")
```
````

## Usage

```sh
python3 pythondown.py examples/demo.md demo.html
```

## Supported in executable blocks

Variables, arithmetic, comparisons, `if`, `for`, function definitions,
f-strings, lists and dicts, plus builtins: `print`, `read_csv`, `table`,
`chart`, `len`, `sum`, `min`, `max`, `sorted`, `range`, `round`, `str`,
`int`, `float`.

Table methods: `head`, `select`, `sort_by`, `where`, `group_sum`.

Imports, attribute access outside table methods, and anything not on the
allowlist are rejected.

## Status

Prototype. Markdown support is a subset (headings, paragraphs, lists,
bold, inline code, links, code blocks).

Author: sobu-lab
