from scraper import nest, parse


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
