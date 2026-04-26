import requests
from bs4 import BeautifulSoup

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
