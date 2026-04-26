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
