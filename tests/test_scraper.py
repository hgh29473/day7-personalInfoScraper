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
