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
