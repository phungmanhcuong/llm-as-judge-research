import compare


def row(i, verdict="A"):
    return dict(id=i, ok=True, mismatch=False, parsed=True, correct=True, verdict=verdict)


def test_a_table_that_fits_exactly_is_unchanged():
    items = [dict(id="p1", format="pairwise", category="math"), dict(id="p2", format="pairwise", category="law"),
             dict(id="q1", format="pointwise", category="code")]
    full = {"p1": [row("p1"), row("p1", "B")], "p2": [row("p2"), row("p2", "B")], "q1": [row("q1")]}
    s = compare.compare(items, {"full": full})
    assert compare.report(s, max_categories=3) == compare.report(s)
