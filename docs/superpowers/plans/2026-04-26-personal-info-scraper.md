# Personal Info Scraper Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A CLI Python script that fetches a URL and outputs the page title and a nested heading tree (h1–h6), either pretty-printed to stdout or written as JSON to a file.

**Architecture:** Single-file script `scraper.py` with four pure-ish functions — `fetch`, `parse`, `nest`, `format_tree` — plus a `main()` that wires CLI args to functions and handles errors. Each function has a narrow contract and is unit-tested independently. `fetch` is tested with `unittest.mock.patch` on `requests.get`; the rest take plain inputs and return plain outputs.

**Tech Stack:** Python 3.10+, `requests` (HTTP), `beautifulsoup4` (HTML parsing, with built-in `html.parser`), `pytest` (tests, dev only), `argparse` + `json` + `sys` (stdlib).

---

## File Structure

| File | Responsibility |
|------|----------------|
| `scraper.py` | All runtime code: `fetch`, `parse`, `nest`, `format_tree`, `main`. Single file per spec. |
| `requirements.txt` | Runtime deps: `requests`, `beautifulsoup4`. |
| `requirements-dev.txt` | Dev deps: `-r requirements.txt`, `pytest`. |
| `.gitignore` | Ignore `__pycache__/`, `.pytest_cache/`, `*.pyc`, `.venv/`, `venv/`. |
| `tests/__init__.py` | Empty — makes `tests/` a package. |
| `tests/test_scraper.py` | Unit tests for all `scraper.py` functions plus a CLI smoke test. |
| `README.md` | Install + usage docs. |

---

## Task 1: Project setup

**Files:**
- Create: `requirements.txt`
- Create: `requirements-dev.txt`
- Create: `.gitignore`
- Create: `tests/__init__.py` (empty)

- [ ] **Step 1: Create `requirements.txt`**

```
requests
beautifulsoup4
```

- [ ] **Step 2: Create `requirements-dev.txt`**

```
-r requirements.txt
pytest
```

- [ ] **Step 3: Create `.gitignore`**

```
__pycache__/
*.pyc
.pytest_cache/
.venv/
venv/
*.egg-info/
```

- [ ] **Step 4: Create empty `tests/__init__.py`**

(Empty file — exists so `tests` is importable as a package and pytest discovery is unambiguous.)

- [ ] **Step 5: Install dev dependencies**

Run: `pip install -r requirements-dev.txt`
Expected: `requests`, `beautifulsoup4`, `pytest` installed without errors. (User may want to create a venv first — `python -m venv .venv && source .venv/Scripts/activate` on Windows bash.)

- [ ] **Step 6: Commit**

```bash
git add requirements.txt requirements-dev.txt .gitignore tests/__init__.py
git commit -m "Set up project dependencies and gitignore"
```

---

## Task 2: `nest()` — flatten heading list to tree

This is the easiest function to test (pure, no I/O, no parsing) so we build it first.

**Files:**
- Create: `scraper.py`
- Create: `tests/test_scraper.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_scraper.py` with:

```python
from scraper import nest


def test_nest_empty():
    assert nest([]) == []


def test_nest_single_heading():
    assert nest([(1, "Title")]) == [
        {"level": 1, "text": "Title", "children": []}
    ]


def test_nest_simple_hierarchy():
    flat = [(1, "A"), (2, "A.1"), (2, "A.2")]
    assert nest(flat) == [
        {
            "level": 1,
            "text": "A",
            "children": [
                {"level": 2, "text": "A.1", "children": []},
                {"level": 2, "text": "A.2", "children": []},
            ],
        }
    ]


def test_nest_skipped_levels():
    # h1 -> h3 directly: h3 should still nest under h1
    flat = [(1, "Top"), (3, "Deep")]
    assert nest(flat) == [
        {
            "level": 1,
            "text": "Top",
            "children": [
                {"level": 3, "text": "Deep", "children": []}
            ],
        }
    ]


def test_nest_multiple_roots():
    flat = [(1, "First"), (2, "First.1"), (1, "Second")]
    assert nest(flat) == [
        {
            "level": 1,
            "text": "First",
            "children": [
                {"level": 2, "text": "First.1", "children": []}
            ],
        },
        {"level": 1, "text": "Second", "children": []},
    ]


def test_nest_h1_after_h2_starts_new_root():
    # Out-of-order: h2 first, then h1. The h1 should NOT be a child of h2.
    flat = [(2, "Orphan h2"), (1, "Real top")]
    assert nest(flat) == [
        {"level": 2, "text": "Orphan h2", "children": []},
        {"level": 1, "text": "Real top", "children": []},
    ]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_scraper.py -v`
Expected: All `test_nest_*` tests fail with `ImportError` or `ModuleNotFoundError` for `scraper`.

- [ ] **Step 3: Implement `nest()` in `scraper.py`**

Create `scraper.py` with:

```python
def nest(flat):
    """Convert a flat list of (level, text) headings into a tree.

    Each item becomes {"level": int, "text": str, "children": list}.
    A new heading at level L is attached as a child of the nearest
    preceding heading with level < L. If no such ancestor exists, it
    becomes a new root.
    """
    roots = []
    stack = []  # list of (level, node) pairs, increasing level downward
    for level, text in flat:
        while stack and stack[-1][0] >= level:
            stack.pop()
        node = {"level": level, "text": text, "children": []}
        if stack:
            stack[-1][1]["children"].append(node)
        else:
            roots.append(node)
        stack.append((level, node))
    return roots
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_scraper.py -v`
Expected: All 6 `test_nest_*` tests PASS.

- [ ] **Step 5: Commit**

```bash
git add scraper.py tests/test_scraper.py
git commit -m "Add nest() heading-tree builder"
```

---

## Task 3: `parse()` — extract title and flat headings from HTML

**Files:**
- Modify: `scraper.py`
- Modify: `tests/test_scraper.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_scraper.py`:

```python
from scraper import parse


def test_parse_title_and_headings():
    html = """
    <html><head><title>My Page</title></head>
    <body>
      <h1>Welcome</h1>
      <h2>Section One</h2>
      <h3>Subpoint</h3>
      <h2>Section Two</h2>
    </body></html>
    """
    title, flat = parse(html)
    assert title == "My Page"
    assert flat == [
        (1, "Welcome"),
        (2, "Section One"),
        (3, "Subpoint"),
        (2, "Section Two"),
    ]


def test_parse_missing_title():
    html = "<html><body><h1>Only heading</h1></body></html>"
    title, flat = parse(html)
    assert title is None
    assert flat == [(1, "Only heading")]


def test_parse_empty_title_treated_as_missing():
    html = "<html><head><title>   </title></head><body></body></html>"
    title, flat = parse(html)
    assert title is None
    assert flat == []


def test_parse_nested_inline_tags_in_heading():
    html = "<html><body><h2>Hello <span>world</span></h2></body></html>"
    title, flat = parse(html)
    assert title is None
    assert flat == [(2, "Hello world")]


def test_parse_skips_empty_headings():
    html = "<html><body><h1>Real</h1><h2>   </h2><h2></h2></body></html>"
    title, flat = parse(html)
    assert flat == [(1, "Real")]


def test_parse_all_six_levels():
    html = """
    <html><body>
      <h1>1</h1><h2>2</h2><h3>3</h3>
      <h4>4</h4><h5>5</h5><h6>6</h6>
    </body></html>
    """
    _, flat = parse(html)
    assert flat == [(1, "1"), (2, "2"), (3, "3"), (4, "4"), (5, "5"), (6, "6")]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_scraper.py -v`
Expected: New `test_parse_*` tests fail with `ImportError: cannot import name 'parse'`.

- [ ] **Step 3: Implement `parse()` in `scraper.py`**

Add to the top of `scraper.py` (above `nest`):

```python
from bs4 import BeautifulSoup
```

Add this function (placement: between the import and `nest`):

```python
def parse(html):
    """Parse HTML and return (title, flat_headings).

    title: stripped text of the first <title> tag, or None if missing/empty.
    flat_headings: list of (level, text) for every h1..h6 in document
    order. Headings whose stripped text is empty are skipped.
    """
    soup = BeautifulSoup(html, "html.parser")

    title_tag = soup.title
    if title_tag is not None:
        title_text = title_tag.get_text(strip=True)
        title = title_text if title_text else None
    else:
        title = None

    flat = []
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        level = int(tag.name[1])
        text = tag.get_text(strip=True, separator=" ")
        if text:
            flat.append((level, text))
    return title, flat
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_scraper.py -v`
Expected: All `test_parse_*` tests PASS, plus the earlier `test_nest_*` tests still PASS.

- [ ] **Step 5: Commit**

```bash
git add scraper.py tests/test_scraper.py
git commit -m "Add parse() to extract title and flat heading list"
```

---

## Task 4: `format_tree()` — pretty-print the heading tree

Splitting this out as a pure function makes it easy to test and keeps `main()` thin.

**Files:**
- Modify: `scraper.py`
- Modify: `tests/test_scraper.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_scraper.py`:

```python
from scraper import format_tree


def test_format_tree_with_title_and_headings():
    tree = [
        {
            "level": 1,
            "text": "Welcome",
            "children": [
                {
                    "level": 2,
                    "text": "Section One",
                    "children": [
                        {"level": 3, "text": "Subpoint", "children": []}
                    ],
                },
                {"level": 2, "text": "Section Two", "children": []},
            ],
        }
    ]
    output = format_tree("Example Domain", tree)
    expected = (
        "Title: Example Domain\n"
        "\n"
        "Headings:\n"
        "  h1: Welcome\n"
        "    h2: Section One\n"
        "      h3: Subpoint\n"
        "    h2: Section Two\n"
    )
    assert output == expected


def test_format_tree_no_title():
    tree = [{"level": 1, "text": "Hi", "children": []}]
    output = format_tree(None, tree)
    assert output == "Title: (none)\n\nHeadings:\n  h1: Hi\n"


def test_format_tree_no_headings():
    output = format_tree("Just a title", [])
    assert output == "Title: Just a title\n\nHeadings:\n  (none)\n"


def test_format_tree_indent_is_two_spaces_per_nesting_level():
    # h1 at depth 0 -> 2 spaces; child at depth 1 -> 4 spaces, etc.
    tree = [
        {
            "level": 1,
            "text": "A",
            "children": [
                {
                    "level": 3,  # skipped level — depth still increments by 1
                    "text": "B",
                    "children": [
                        {"level": 4, "text": "C", "children": []}
                    ],
                }
            ],
        }
    ]
    output = format_tree("T", tree)
    expected = (
        "Title: T\n"
        "\n"
        "Headings:\n"
        "  h1: A\n"
        "    h3: B\n"
        "      h4: C\n"
    )
    assert output == expected
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_scraper.py -v`
Expected: New `test_format_tree_*` tests fail with `ImportError: cannot import name 'format_tree'`.

- [ ] **Step 3: Implement `format_tree()` in `scraper.py`**

Add this function below `nest()`:

```python
def format_tree(title, tree):
    """Render the title and heading tree as a multi-line string for stdout."""
    lines = [f"Title: {title if title is not None else '(none)'}", "", "Headings:"]
    if not tree:
        lines.append("  (none)")
    else:
        def walk(nodes, depth):
            for node in nodes:
                indent = "  " * (depth + 1)
                lines.append(f"{indent}h{node['level']}: {node['text']}")
                walk(node["children"], depth + 1)
        walk(tree, 0)
    return "\n".join(lines) + "\n"
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_scraper.py -v`
Expected: All `test_format_tree_*` tests PASS, plus all earlier tests still PASS.

- [ ] **Step 5: Commit**

```bash
git add scraper.py tests/test_scraper.py
git commit -m "Add format_tree() pretty-printer"
```

---

## Task 5: `fetch()` — HTTP GET with content-type validation

Tested with `unittest.mock.patch` on `requests.get` — no real network calls.

**Files:**
- Modify: `scraper.py`
- Modify: `tests/test_scraper.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_scraper.py`:

```python
from unittest.mock import patch, MagicMock
import pytest
import requests
from scraper import fetch


def _mock_response(text="<html></html>", content_type="text/html; charset=utf-8", status=200):
    resp = MagicMock()
    resp.text = text
    resp.headers = {"Content-Type": content_type}
    resp.status_code = status
    if status >= 400:
        resp.raise_for_status.side_effect = requests.exceptions.HTTPError(
            f"{status} Error"
        )
    else:
        resp.raise_for_status.return_value = None
    return resp


def test_fetch_returns_response_text_for_html():
    with patch("scraper.requests.get") as mock_get:
        mock_get.return_value = _mock_response(text="<html>hi</html>")
        result = fetch("https://example.com/")
        assert result == "<html>hi</html>"


def test_fetch_sends_browser_user_agent():
    with patch("scraper.requests.get") as mock_get:
        mock_get.return_value = _mock_response()
        fetch("https://example.com/")
        kwargs = mock_get.call_args.kwargs
        assert "User-Agent" in kwargs["headers"]
        # Should not be the default python-requests UA
        assert "python-requests" not in kwargs["headers"]["User-Agent"].lower()
        assert kwargs["timeout"] == 10


def test_fetch_raises_value_error_for_non_html_content_type():
    with patch("scraper.requests.get") as mock_get:
        mock_get.return_value = _mock_response(content_type="application/pdf")
        with pytest.raises(ValueError, match="expected HTML"):
            fetch("https://example.com/file.pdf")


def test_fetch_propagates_http_error():
    with patch("scraper.requests.get") as mock_get:
        mock_get.return_value = _mock_response(status=404)
        with pytest.raises(requests.exceptions.HTTPError):
            fetch("https://example.com/missing")


def test_fetch_accepts_text_html_with_charset():
    # Content-Type often has parameters: "text/html; charset=utf-8"
    with patch("scraper.requests.get") as mock_get:
        mock_get.return_value = _mock_response(content_type="text/html; charset=ISO-8859-1")
        assert fetch("https://example.com/") == "<html></html>"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_scraper.py -v`
Expected: New `test_fetch_*` tests fail with `ImportError: cannot import name 'fetch'`.

- [ ] **Step 3: Implement `fetch()` in `scraper.py`**

Add at the top of `scraper.py` (alongside the existing `from bs4 import BeautifulSoup`):

```python
import requests
```

Add this function above `parse()`:

```python
_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


def fetch(url):
    """GET the URL and return decoded HTML body.

    Raises:
      requests.exceptions.RequestException: network error or HTTP 4xx/5xx.
      ValueError: response Content-Type is not text/html.
    """
    response = requests.get(url, headers={"User-Agent": _USER_AGENT}, timeout=10)
    response.raise_for_status()
    content_type = response.headers.get("Content-Type", "")
    if not content_type.lower().startswith("text/html"):
        raise ValueError(f"expected HTML content, got {content_type or '(no Content-Type)'}")
    return response.text
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_scraper.py -v`
Expected: All `test_fetch_*` tests PASS, plus all earlier tests still PASS.

- [ ] **Step 5: Commit**

```bash
git add scraper.py tests/test_scraper.py
git commit -m "Add fetch() with browser UA and content-type check"
```

---

## Task 6: `main()` and CLI wiring

Argparse, JSON output, error handling, exit codes.

**Files:**
- Modify: `scraper.py`
- Modify: `tests/test_scraper.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_scraper.py`:

```python
import json
import sys
from scraper import main


def test_main_pretty_prints_to_stdout(capsys, tmp_path):
    fake_html = "<html><head><title>T</title></head><body><h1>H</h1></body></html>"
    with patch("scraper.fetch", return_value=fake_html):
        exit_code = main(["https://example.com/"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Title: T" in captured.out
    assert "h1: H" in captured.out
    assert captured.err == ""


def test_main_writes_json_when_output_given(capsys, tmp_path):
    fake_html = "<html><head><title>T</title></head><body><h1>H</h1></body></html>"
    out_path = tmp_path / "out.json"
    with patch("scraper.fetch", return_value=fake_html):
        exit_code = main(["https://example.com/", "-o", str(out_path)])
    assert exit_code == 0
    data = json.loads(out_path.read_text(encoding="utf-8"))
    assert data == {
        "url": "https://example.com/",
        "title": "T",
        "headings": [{"level": 1, "text": "H", "children": []}],
    }
    captured = capsys.readouterr()
    assert f"Wrote {out_path}" in captured.out


def test_main_handles_request_exception(capsys):
    with patch("scraper.fetch", side_effect=requests.exceptions.ConnectionError("nope")):
        exit_code = main(["https://example.com/"])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.out == ""
    assert captured.err.startswith("Error: ")
    assert "nope" in captured.err


def test_main_handles_value_error_for_non_html(capsys):
    with patch("scraper.fetch", side_effect=ValueError("expected HTML content, got application/pdf")):
        exit_code = main(["https://example.com/file.pdf"])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Error: expected HTML content" in captured.err


def test_main_handles_oserror_on_write(capsys, tmp_path):
    fake_html = "<html><head><title>T</title></head><body></body></html>"
    bad_path = tmp_path / "nonexistent_dir" / "out.json"  # parent dir doesn't exist
    with patch("scraper.fetch", return_value=fake_html):
        exit_code = main(["https://example.com/", "-o", str(bad_path)])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.err.startswith("Error: ")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_scraper.py -v`
Expected: New `test_main_*` tests fail with `ImportError: cannot import name 'main'`.

- [ ] **Step 3: Implement `main()` in `scraper.py`**

Add at the top of `scraper.py` (alongside other imports):

```python
import argparse
import json
import sys
```

Add this function at the bottom of `scraper.py`, then the `if __name__ == "__main__":` guard:

```python
def main(argv=None):
    """CLI entry point. Returns the exit code."""
    parser = argparse.ArgumentParser(
        description="Fetch a URL and extract its title and heading structure."
    )
    parser.add_argument("url", help="The URL to fetch.")
    parser.add_argument(
        "-o", "--output",
        help="Write JSON output to this path instead of pretty-printing to stdout.",
    )
    args = parser.parse_args(argv)

    try:
        html = fetch(args.url)
        title, flat = parse(html)
        tree = nest(flat)

        if args.output:
            payload = {"url": args.url, "title": title, "headings": tree}
            with open(args.output, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
                f.write("\n")
            print(f"Wrote {args.output}")
        else:
            sys.stdout.write(format_tree(title, tree))
        return 0
    except (requests.exceptions.RequestException, ValueError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_scraper.py -v`
Expected: All tests in the file PASS (nest, parse, format_tree, fetch, main — about 22 tests).

- [ ] **Step 5: Manual smoke test against a real site**

Run: `python scraper.py https://example.com/`
Expected: Output looks like:
```
Title: Example Domain

Headings:
  h1: Example Domain
```

Run: `python scraper.py https://example.com/ -o out.json && cat out.json`
Expected: `Wrote out.json` then valid JSON with the same content. Then delete the file: `rm out.json`.

Run: `python scraper.py https://this-domain-definitely-does-not-exist-xyz123.invalid/`
Expected: `Error: ...` to stderr, non-zero exit. Verify with `echo $?` (should be `1`).

- [ ] **Step 6: Commit**

```bash
git add scraper.py tests/test_scraper.py
git commit -m "Add main() CLI with stdout and JSON output modes"
```

---

## Task 7: README

**Files:**
- Create: `README.md`

- [ ] **Step 1: Create `README.md`**

```markdown
# Personal Info Scraper

A tiny CLI that fetches a web page and extracts its title and heading structure (h1–h6), preserving the nesting implied by heading levels.

## Install

```bash
python -m venv .venv
source .venv/Scripts/activate   # Windows bash; use .venv/bin/activate on Unix
pip install -r requirements.txt
```

## Usage

Pretty-print to terminal:

```bash
python scraper.py https://example.com/
```

Write structured JSON to a file:

```bash
python scraper.py https://example.com/ -o out.json
```

## Development

```bash
pip install -r requirements-dev.txt
pytest -v
```
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "Add README with install and usage instructions"
```

---

## Self-review notes

**Spec coverage check (against `2026-04-26-personal-info-scraper-design.md`):**

- CLI form `python scraper.py <url> [-o PATH]` — Task 6
- Exit codes (0 / 1, error to stderr) — Task 6 (tests verify)
- Stdout format with `Title:`, blank line, `Headings:`, 2-space-per-depth indent — Task 4
- JSON format with `url`/`title`/`headings`, `indent=2`, trailing newline, `Wrote <path>` — Task 6 (tests verify shape and message)
- `fetch` with browser UA, 10s timeout, `raise_for_status`, content-type check, `response.text` — Task 5
- `parse` with `BeautifulSoup(html, "html.parser")`, title (None when missing/empty), `find_all(["h1"..."h6"])`, level from `tag.name[1]`, text via `get_text(strip=True, separator=" ")`, skip empty — Task 3
- `nest` stack algorithm — Task 2
- Error handling catches `RequestException`, `ValueError`, `OSError` — Task 6 (tests verify all three)
- Edge cases: empty title, nested inline tags, empty/whitespace headings, skipped levels, multiple h1s, h1-after-h2 — covered across Tasks 2/3
- Dependencies `requests` + `beautifulsoup4` only at runtime — Task 1
- `requirements.txt`, `README.md`, `scraper.py` layout — Tasks 1, 6, 7
- Manual verification cases (example.com happy path, 404, invalid host, non-HTML, JSON write success, unwritable path) — covered by automated tests in Tasks 5/6 plus the manual smoke test in Task 6 Step 5
