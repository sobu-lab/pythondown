import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from pythondown import PythondownError, render


def test_executable_block(tmp_path=None):
    html = render("# T\n\n```{python}\nprint(1 + 2)\n```\n", Path("."))
    assert "<h1>T</h1>" in html
    assert "<p>3</p>" in html


def test_display_block_not_executed():
    html = render("```python\nprint(1 + 2)\n```\n", Path("."))
    assert "print" in html and "hl-number" in html
    assert "<p>3</p>" not in html


def test_import_rejected():
    try:
        render("```{python}\nimport os\n```\n", Path("."))
    except PythondownError:
        return
    raise AssertionError("import must be rejected")


def test_csv_table_and_chart():
    base = Path(__file__).parent.parent / "examples"
    html = render((base / "demo.md").read_text(encoding="utf-8"), base)
    assert "<table>" in html
    assert "<svg" in html
    assert "2026-12" in html


def test_errors_are_clean():
    # Mistakes in a block must surface as one readable PythondownError,
    # not as a raw Python traceback (the VS Code extension shows stderr
    # in its error popup as-is).
    bad_blocks = [
        "print(1 / 0)",                                  # ZeroDivisionError
        "def broken(:",                                  # SyntaxError
        "return 1",                                      # return outside function
        "def f(n):\n    return f(n + 1)\nprint(f(0))",   # RecursionError
        'data = read_csv("no-such-file.csv")',           # FileNotFoundError
    ]
    for code in bad_blocks:
        try:
            render(f"```{{python}}\n{code}\n```\n", Path("."))
        except PythondownError:
            continue
        raise AssertionError(f"expected PythondownError for: {code!r}")


def test_vscode_bundle_in_sync():
    # The VS Code extension ships its own copy of the converter.
    # Fail loudly if it drifts from the main one, so a stale .vsix
    # cannot be packaged by accident.
    root = Path(__file__).parent.parent
    main = (root / "pythondown.py").read_bytes()
    bundled = (root / "vscode" / "pythondown.py").read_bytes()
    assert main == bundled, (
        "vscode/pythondown.py is out of sync with pythondown.py; "
        "copy the main file over it before packaging the extension"
    )


if __name__ == "__main__":
    test_executable_block()
    test_display_block_not_executed()
    test_import_rejected()
    test_csv_table_and_chart()
    test_errors_are_clean()
    test_vscode_bundle_in_sync()
    print("6 tests passed")
