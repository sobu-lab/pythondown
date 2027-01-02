#!/usr/bin/env python3
"""Pythondown: Markdown with safe Python-syntax blocks.

Executable blocks are written as ```{python}. They are interpreted with an
allowlist AST interpreter, never with eval/exec. Display blocks ```python
stay ordinary code blocks.
"""
from __future__ import annotations

import ast
import csv
import html
import operator
import re
import sys
from pathlib import Path


class PythondownError(Exception):
    pass


class Table:
    def __init__(self, rows: list[dict]):
        self.rows = rows
        self.columns = list(rows[0].keys()) if rows else []

    def head(self, n: int = 5) -> "Table":
        return Table(self.rows[:n])

    def select(self, *columns: str) -> "Table":
        return Table([{c: row.get(c, "") for c in columns} for row in self.rows])

    def sort_by(self, column: str, reverse: bool = False) -> "Table":
        return Table(sorted(self.rows, key=lambda r: _num(r.get(column, "")), reverse=reverse))

    def where(self, column: str, value) -> "Table":
        return Table([r for r in self.rows if str(r.get(column, "")) == str(value)])

    def group_sum(self, group: str, value: str) -> "Table":
        totals: dict[str, float] = {}
        for row in self.rows:
            totals[str(row.get(group, ""))] = totals.get(str(row.get(group, "")), 0) + _num(row.get(value, 0))
        return Table([{group: k, value: _fmt_num(v)} for k, v in totals.items()])


def _num(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _fmt_num(value):
    return int(value) if float(value).is_integer() else round(float(value), 4)


class Html(str):
    pass


def table_html(data) -> Html:
    rows = data.rows if isinstance(data, Table) else data
    if not rows:
        return Html("<p>(empty table)</p>")
    if isinstance(rows[0], dict):
        columns = list(rows[0].keys())
        body = [[row.get(c, "") for c in columns] for row in rows]
    else:
        columns = [str(i) for i in range(len(rows[0]))]
        body = rows
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in columns)
    trs = "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in row) + "</tr>"
        for row in body
    )
    return Html(f"<table><thead><tr>{head}</tr></thead><tbody>{trs}</tbody></table>")


def chart_html(data, x: str, y: str, kind: str = "bar") -> Html:
    rows = data.rows if isinstance(data, Table) else data
    values = [_num(r[y]) for r in rows]
    labels = [str(r[x]) for r in rows]
    if not values:
        return Html("<p>(empty chart)</p>")
    width, height, pad = 640, 320, 40
    top = max(values) or 1
    step = (width - pad * 2) / max(len(values), 1)
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" style="max-width:100%">']
    parts.append(f'<line x1="{pad}" y1="{height-pad}" x2="{width-pad}" y2="{height-pad}" stroke="#888"/>')
    if kind == "line":
        points = " ".join(
            f"{pad + step * i + step / 2},{height - pad - (v / top) * (height - pad * 2)}"
            for i, v in enumerate(values)
        )
        parts.append(f'<polyline points="{points}" fill="none" stroke="#4a7" stroke-width="2"/>')
    else:
        for i, v in enumerate(values):
            h = (v / top) * (height - pad * 2)
            parts.append(
                f'<rect x="{pad + step * i + 4}" y="{height - pad - h}" '
                f'width="{max(step - 8, 1)}" height="{h}" fill="#4a7"/>'
            )
    for i, label in enumerate(labels):
        parts.append(
            f'<text x="{pad + step * i + step / 2}" y="{height - pad + 16}" '
            f'text-anchor="middle" font-size="11">{html.escape(label)}</text>'
        )
    parts.append("</svg>")
    return Html("".join(parts))


BINOPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
}
CMPOPS = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
    ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
    ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b,
}
TABLE_METHODS = {"head", "select", "sort_by", "where", "group_sum"}


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class Interpreter:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.env: dict = {}
        self.output: list[str] = []
        self.functions: dict[str, ast.FunctionDef] = {}
        self.builtins = {
            "print": self._print,
            "read_csv": self._read_csv,
            "table": table_html,
            "chart": chart_html,
            "len": len, "sum": sum, "min": min, "max": max,
            "sorted": sorted, "range": range, "round": round,
            "str": str, "int": int, "float": float,
        }

    def _print(self, *args):
        self.output.append(" ".join(str(a) for a in args))

    def _read_csv(self, path: str) -> Table:
        target = (self.base_dir / path).resolve()
        if self.base_dir.resolve() not in target.parents and target != self.base_dir.resolve():
            raise PythondownError("read_csv: path outside document directory")
        with target.open(newline="", encoding="utf-8") as f:
            return Table(list(csv.DictReader(f)))

    def run(self, source: str) -> str:
        self.output = []
        try:
            tree = ast.parse(source)
        except SyntaxError as e:
            raise PythondownError(f"syntax error (line {e.lineno}): {e.msg}") from None
        try:
            for node in tree.body:
                self.exec_stmt(node, self.env)
        except PythondownError:
            raise
        except ReturnSignal:
            raise PythondownError("return outside function") from None
        except RecursionError:
            raise PythondownError("recursion too deep (function calling itself?)") from None
        except (ArithmeticError, ValueError, TypeError, KeyError, IndexError, OSError) as e:
            # Show one readable line instead of a Python traceback.
            # The VS Code extension puts stderr into its error popup as-is.
            raise PythondownError(str(e) or type(e).__name__) from None
        return "\n\n".join(self.output)

    def exec_stmt(self, node, env):
        if isinstance(node, ast.Expr):
            value = self.eval_expr(node.value, env)
            if isinstance(value, Html):
                self.output.append(str(value))
            elif value is not None and not isinstance(node.value, ast.Call):
                self.output.append(str(value))
        elif isinstance(node, ast.Assign):
            value = self.eval_expr(node.value, env)
            for target in node.targets:
                self.assign(target, value, env)
        elif isinstance(node, ast.AugAssign):
            current = self.eval_expr(node.target, env)
            value = BINOPS[type(node.op)](current, self.eval_expr(node.value, env))
            self.assign(node.target, value, env)
        elif isinstance(node, ast.For):
            for item in self.eval_expr(node.iter, env):
                self.assign(node.target, item, env)
                for stmt in node.body:
                    self.exec_stmt(stmt, env)
        elif isinstance(node, ast.If):
            branch = node.body if self.eval_expr(node.test, env) else node.orelse
            for stmt in branch:
                self.exec_stmt(stmt, env)
        elif isinstance(node, ast.FunctionDef):
            self.functions[node.name] = node
        elif isinstance(node, ast.Return):
            raise ReturnSignal(self.eval_expr(node.value, env) if node.value else None)
        elif isinstance(node, ast.Pass):
            pass
        else:
            raise PythondownError(f"not allowed: {type(node).__name__}")

    def assign(self, target, value, env):
        if isinstance(target, ast.Name):
            env[target.id] = value
        elif isinstance(target, (ast.Tuple, ast.List)):
            for t, v in zip(target.elts, value):
                self.assign(t, v, env)
        else:
            raise PythondownError(f"not allowed: assign to {type(target).__name__}")

    def eval_expr(self, node, env):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in env:
                return env[node.id]
            if node.id in self.env:
                return self.env[node.id]
            raise PythondownError(f"undefined name: {node.id}")
        if isinstance(node, ast.BinOp):
            return BINOPS[type(node.op)](self.eval_expr(node.left, env), self.eval_expr(node.right, env))
        if isinstance(node, ast.UnaryOp):
            value = self.eval_expr(node.operand, env)
            if isinstance(node.op, ast.USub):
                return -value
            if isinstance(node.op, ast.Not):
                return not value
            raise PythondownError("not allowed: unary operator")
        if isinstance(node, ast.BoolOp):
            values = [self.eval_expr(v, env) for v in node.values]
            return all(values) if isinstance(node.op, ast.And) else any(values)
        if isinstance(node, ast.Compare):
            left = self.eval_expr(node.left, env)
            for op, comp in zip(node.ops, node.comparators):
                right = self.eval_expr(comp, env)
                if not CMPOPS[type(op)](left, right):
                    return False
                left = right
            return True
        if isinstance(node, (ast.List, ast.Tuple)):
            return [self.eval_expr(e, env) for e in node.elts]
        if isinstance(node, ast.Dict):
            return {self.eval_expr(k, env): self.eval_expr(v, env) for k, v in zip(node.keys, node.values)}
        if isinstance(node, ast.Subscript):
            return self.eval_expr(node.value, env)[self.eval_expr(node.slice, env)]
        if isinstance(node, ast.JoinedStr):
            return "".join(
                str(v.value) if isinstance(v, ast.Constant) else str(self.eval_expr(v.value, env))
                for v in node.values
            )
        if isinstance(node, ast.Call):
            return self.call(node, env)
        raise PythondownError(f"not allowed: {type(node).__name__}")

    def call(self, node, env):
        args = [self.eval_expr(a, env) for a in node.args]
        kwargs = {kw.arg: self.eval_expr(kw.value, env) for kw in node.keywords}
        if isinstance(node.func, ast.Name):
            name = node.func.id
            if name in self.functions:
                fn = self.functions[name]
                local = {}
                params = [a.arg for a in fn.args.args]
                for param, value in zip(params, args):
                    local[param] = value
                local.update(kwargs)
                try:
                    for stmt in fn.body:
                        self.exec_stmt(stmt, local)
                except ReturnSignal as r:
                    return r.value
                return None
            if name in self.builtins:
                return self.builtins[name](*args, **kwargs)
            raise PythondownError(f"not allowed: call {name}")
        if isinstance(node.func, ast.Attribute):
            obj = self.eval_expr(node.func.value, env)
            if isinstance(obj, Table) and node.func.attr in TABLE_METHODS:
                return getattr(obj, node.func.attr)(*args, **kwargs)
            raise PythondownError(f"not allowed: method {node.func.attr}")
        raise PythondownError("not allowed: call target")


def inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img alt="\1" src="\2">', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"~~([^~]+)~~", r"<del>\1</del>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\[\^([^\]]+)\]", r'<sup><a href="#fn-\1">[\1]</a></sup>', text)
    return text


KEYWORDS = {
    "python": {"and","as","assert","async","await","break","class","continue","def","del","elif","else","except","finally","for","from","global","if","import","in","is","lambda","nonlocal","not","or","pass","raise","return","try","while","with","yield","True","False","None"},
    "rust": {"as","async","await","break","const","continue","crate","dyn","else","enum","extern","false","fn","for","if","impl","in","let","loop","match","mod","move","mut","pub","ref","return","self","Self","static","struct","super","trait","true","type","unsafe","use","where","while"},
    "javascript": {"async","await","break","case","catch","class","const","continue","default","delete","do","else","export","extends","finally","for","from","function","if","import","in","instanceof","let","new","of","return","switch","this","throw","try","typeof","var","while","true","false","null","undefined"},
}
KEYWORDS["typescript"] = KEYWORDS["javascript"] | {"interface", "type"}
KEYWORDS["py"] = KEYWORDS["python"]
KEYWORDS["rs"] = KEYWORDS["rust"]
KEYWORDS["js"] = KEYWORDS["javascript"]
KEYWORDS["ts"] = KEYWORDS["typescript"]
COMMENT_MARK = {"python": "#", "py": "#", "rust": "//", "rs": "//",
                "javascript": "//", "js": "//", "typescript": "//", "ts": "//"}


def highlight(code: str, lang: str) -> str:
    keywords = KEYWORDS.get(lang)
    if not keywords:
        return html.escape(code)
    mark = re.escape(COMMENT_MARK[lang])
    pattern = re.compile(
        r"(?P<comment>" + mark + r".*)"
        r"|(?P<string>[fFrRbBuU]{0,2}(?:\"\"\"[\s\S]*?\"\"\"|'''[\s\S]*?'''|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'))"
        r"|(?P<number>\b\d[\d_]*(?:\.\d+)?\b)"
        r"|(?P<word>[A-Za-z_]\w*)"
    )
    out, pos = [], 0
    for m in pattern.finditer(code):
        out.append(html.escape(code[pos:m.start()]))
        text, kind = m.group(), m.lastgroup
        if kind == "word" and text not in keywords:
            kind = "func" if code[m.end():m.end() + 1] == "(" else None
        if kind:
            out.append(f'<span class="hl-{kind}">{html.escape(text)}</span>')
        else:
            out.append(html.escape(text))
        pos = m.end()
    out.append(html.escape(code[pos:]))
    return "".join(out)


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def markdown_to_html(source: str, base_dir: Path) -> str:
    lines = source.splitlines()
    out: list[str] = []
    i = 0
    interp = Interpreter(base_dir)
    while i < len(lines):
        line = lines[i]
        fence = re.match(r"^```(\{python\}|[a-zA-Z0-9_-]*)\s*$", line)
        if fence:
            kind = fence.group(1)
            body = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            code = "\n".join(body)
            if kind == "{python}":
                result = interp.run(code)
                if result:
                    out.append(markdown_to_html_fragment(result))
            else:
                out.append(f'<pre><code class="language-{kind}">{highlight(code, kind)}</code></pre>')
            continue
        if not line.strip():
            i += 1
            continue
        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            level = len(heading.group(1))
            out.append(f"<h{level}>{inline(heading.group(2))}</h{level}>")
            i += 1
            continue
        if re.match(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$", line):
            out.append("<hr>")
            i += 1
            continue
        if line.lstrip().startswith("> "):
            quoted = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                quoted.append(lines[i].lstrip()[1:].strip())
                i += 1
            out.append(f"<blockquote><p>{inline(' '.join(quoted))}</p></blockquote>")
            continue
        footnote = re.match(r"^\[\^([^\]]+)\]:\s*(.*)$", line)
        if footnote:
            out.append(f'<p id="fn-{footnote.group(1)}" class="footnote">[{footnote.group(1)}] {inline(footnote.group(2))}</p>')
            i += 1
            continue
        if "|" in line and i + 1 < len(lines) and re.match(r"^\s*\|?[\s:|-]+\|?\s*$", lines[i + 1]) and "-" in lines[i + 1]:
            header = _cells(line)
            i += 2
            rows = []
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append(_cells(lines[i]))
                i += 1
            head = "".join(f"<th>{inline(c)}</th>" for c in header)
            body_rows = "".join(
                "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>" for row in rows
            )
            out.append(f"<table><thead><tr>{head}</tr></thead><tbody>{body_rows}</tbody></table>")
            continue
        if re.match(r"^\s*\d+\.\s+", line):
            items = []
            while i < len(lines) and re.match(r"^\s*\d+\.\s+", lines[i]):
                items.append(f"<li>{inline(re.sub(r'^\\s*\\d+\\.\\s+', '', lines[i]))}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue
        if line.lstrip().startswith(("- ", "* ")):
            items = []
            while i < len(lines) and lines[i].lstrip().startswith(("- ", "* ")):
                indent = len(lines[i]) - len(lines[i].lstrip())
                text = lines[i].lstrip()[2:]
                task = re.match(r"^\[( |x|X)\]\s+(.*)$", text)
                if task:
                    checked = " checked" if task.group(1).lower() == "x" else ""
                    items.append(f'<li class="task"><input type="checkbox" disabled{checked}> {inline(task.group(2))}</li>')
                elif indent >= 2:
                    items.append(f'<li class="nested">{inline(text)}</li>')
                else:
                    items.append(f"<li>{inline(text)}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        if line.startswith("<"):
            out.append(line)
            i += 1
            continue
        para = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "```", "- ")):
            para.append(lines[i])
            i += 1
        out.append(f"<p>{inline(' '.join(para))}</p>")
    return "\n".join(out)


def markdown_to_html_fragment(text: str) -> str:
    parts = []
    for p in text.split("\n\n"):
        if not p.strip():
            continue
        parts.append(p if p.lstrip().startswith("<") else f"<p>{inline(p)}</p>")
    return "\n".join(parts)


def render(source: str, base_dir: Path) -> str:
    body = markdown_to_html(source, base_dir)
    return (
        "<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<title>Pythondown</title><style>"
        "body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif;"
        "max-width:860px;margin:2em auto;padding:0 1em;line-height:1.6;color:#1f2328;font-size:16px}"
        "h1,h2{border-bottom:1px solid #d1d9e0;padding-bottom:.3em}"
        "a{color:#0969da;text-decoration:none}a:hover{text-decoration:underline}"
        "code{background:rgba(129,139,152,.12);padding:.2em .4em;border-radius:6px;font-size:85%}"
        "pre{background:#f6f8fa;padding:16px;overflow:auto;border-radius:6px}"
        "pre code{background:none;padding:0}"
        "blockquote{border-left:.25em solid #d1d9e0;color:#59636e;margin:0;padding:0 1em}"
        "hr{border:none;border-top:1px solid #d1d9e0;margin:24px 0}"
        "table{border-collapse:collapse;display:block;overflow:auto}"
        "th,td{border:1px solid #d1d9e0;padding:6px 13px}"
        "tr:nth-child(even){background:#f6f8fa}"
        "img{max-width:100%}.nested{margin-left:2em}.task{list-style:none;margin-left:-1.2em}"
        ".footnote{font-size:85%;color:#59636e}"
        ".hl-word{color:#cf222e}.hl-string{color:#0a3069}.hl-number{color:#0550ae}"
        ".hl-comment{color:#59636e;font-style:italic}.hl-func{color:#8250df}</style></head>"
        f"<body>\n{body}\n</body></html>\n"
    )


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: pythondown.py input.md output.html", file=sys.stderr)
        return 2
    src = Path(argv[1])
    try:
        Path(argv[2]).write_text(render(src.read_text(encoding="utf-8"), src.parent), encoding="utf-8")
    except (PythondownError, OSError) as e:
        print(f"pythondown: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
