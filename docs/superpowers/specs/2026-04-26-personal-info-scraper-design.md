# Personal Info Scraper — Design

A small command-line Python tool that fetches a web page and extracts its title and heading structure (h1–h6), preserving the nesting implied by heading levels. Output is either pretty-printed to the terminal or written as JSON to a file.

## Goals

- Given a URL, produce a structured representation of the page's title and headings.
- Be invocable from a single command with no extra setup beyond `pip install -r requirements.txt`.
- Fail with friendly, actionable error messages — never a raw traceback for expected failure modes (network errors, non-HTML responses, file write failures).

## Non-Goals (YAGNI)

- No JavaScript rendering (no headless browser).
- No `robots.txt` enforcement, rate limiting, or polite-crawler behavior.
- No recursive crawling or link following.
- No caching of fetched pages.
- No extraction of anything other than `<title>` and `h1`–`h6`.

## CLI

```
python scraper.py <url> [-o PATH | --output PATH]
```

- Positional `url`: the URL to fetch. Required.
- `-o / --output PATH`: optional. If given, write JSON to that path. If omitted, pretty-print to stdout.

Exit codes:
- `0` — success.
- `1` — handled error (network failure, HTTP error, non-HTML response, file write error). A `Error: <message>` line is written to stderr.
- Non-zero with traceback — unexpected bug. Not caught.

### Stdout format (no `-o`)

```
Title: <page title or "(none)">

Headings:
  h1: Welcome
    h2: Section One
      h3: Subpoint
    h2: Section Two
```

Indentation is 2 spaces per nesting level (not per heading level — see Nesting below).

### JSON format (with `-o`)

```json
{
  "url": "https://example.com/",
  "title": "Example Domain",
  "headings": [
    {
      "level": 1,
      "text": "Welcome",
      "children": [
        {
          "level": 2,
          "text": "Section One",
          "children": [
            {"level": 3, "text": "Subpoint", "children": []}
          ]
        },
        {"level": 2, "text": "Section Two", "children": []}
      ]
    }
  ]
}
```

Written with `indent=2`, UTF-8, trailing newline. After writing, print `Wrote <path>` to stdout.

## Architecture

Single file `scraper.py` with three pure functions plus a `main()`. Each function has a narrow, testable contract.

### `fetch(url: str) -> str`

Fetches the URL and returns the decoded HTML body.

- Uses `requests.get(url, headers={"User-Agent": <browser-like UA>}, timeout=10)`. The custom UA matters because many sites reject the default `python-requests/...` UA.
- Calls `response.raise_for_status()` to convert HTTP 4xx/5xx into `requests.exceptions.HTTPError`.
- Verifies `response.headers.get("Content-Type", "")` starts with `text/html`. If not, raises `ValueError("expected HTML content, got <type>")`.
- Returns `response.text` (`requests` handles charset decoding from headers and `<meta>`).

### `parse(html: str) -> tuple[str | None, list[tuple[int, str]]]`

Parses HTML and returns `(title, flat_headings)`.

- Uses `BeautifulSoup(html, "html.parser")` — the built-in parser, so `beautifulsoup4` is the only parsing dependency.
- `title`: `soup.title.get_text(strip=True)` if a `<title>` tag is present and has non-empty text, otherwise `None`.
- `flat_headings`: `soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])` in document order. For each tag, level is `int(tag.name[1])` and text is `tag.get_text(strip=True, separator=" ")` — this handles nested inline tags like `<h2>Hello <span>world</span></h2>` → `"Hello world"`. Headings whose extracted text is empty are skipped.

### `nest(flat: list[tuple[int, str]]) -> list[dict]`

Converts the flat heading list into a tree using a stack of `(level, node)` pairs.

For each `(level, text)`:
1. Pop the stack while the top entry's level is `>= level`.
2. Build `node = {"level": level, "text": text, "children": []}`.
3. If the stack is now empty, append `node` to the roots list. Otherwise, append it to the top entry's `children`.
4. Push `(level, node)` onto the stack.

This correctly handles skipped levels (an `h3` immediately after an `h1` becomes a child of the `h1`) and out-of-order pages (an `h1` after several `h2`s starts a new root).

### `main()`

1. Parse args with `argparse`.
2. `try`:
   - `html = fetch(url)`
   - `title, flat = parse(html)`
   - `tree = nest(flat)`
   - If `--output`: write JSON `{"url": url, "title": title, "headings": tree}` to the path. Print `Wrote <path>`.
   - Else: pretty-print to stdout (recursive walk over `tree`).
3. `except (requests.exceptions.RequestException, ValueError, OSError) as e`: print `Error: <str(e)>` to `sys.stderr`, `sys.exit(1)`.

## Edge Cases

| Case | Behavior |
|------|----------|
| Empty or missing `<title>` | `title` is `None`; stdout shows `(none)`; JSON has `"title": null` |
| Heading with nested inline tags | Text concatenated with single-space separator |
| Heading with only whitespace/empty text | Skipped (not included in output) |
| Skipped heading levels (h1 → h3) | h3 nested under h1 |
| Multiple h1s | Each becomes a top-level root |
| HTTP redirect | Followed by `requests` automatically |
| Non-HTML response (PDF, image, JSON) | `Error: expected HTML content, got <type>` |
| HTTP 4xx/5xx | `Error: <status> <reason> for url: <url>` (from `HTTPError`) |
| Connection refused / DNS failure / timeout | `Error: <message>` from `requests.exceptions.RequestException` |
| Output path unwritable | `Error: <message>` from `OSError` |

## Dependencies

`requirements.txt`:
```
requests
beautifulsoup4
```

Python 3.10+ (for union type syntax `str | None`).

## Project Layout

```
day7-PIS/
├── scraper.py
├── requirements.txt
├── README.md
└── docs/superpowers/specs/2026-04-26-personal-info-scraper-design.md
```

`README.md` documents install (`pip install -r requirements.txt`) and the two usage forms.

## Testing

Manual verification against:
1. A simple, well-formed page (e.g. `https://example.com/`) — confirms the happy path.
2. A page with deeply nested headings (e.g. a Wikipedia article) — confirms nesting and skipped-level handling.
3. A 404 URL — confirms friendly HTTP error.
4. An invalid hostname — confirms friendly DNS/connection error.
5. A non-HTML URL (e.g. a PDF link) — confirms content-type rejection.
6. JSON output to a writable file and to an unwritable path — confirms file write success and friendly OS error.
