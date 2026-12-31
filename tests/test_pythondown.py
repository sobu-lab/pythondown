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
    assert "print(1 + 2)" in html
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


if __name__ == "__main__":
    test_executable_block()
    test_display_block_not_executed()
    test_import_rejected()
    test_csv_table_and_chart()
    print("4 tests passed")
