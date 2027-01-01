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
    test_vscode_bundle_in_sync()
    print("5 tests passed")
