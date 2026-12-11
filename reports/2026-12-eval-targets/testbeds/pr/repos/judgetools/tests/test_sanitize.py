"""tools/golden/sanitize.py: comments that name a model or claim correctness are dropped, the rest stays."""

import sanitize


def test_sanitize_drops_model_names_and_claims_but_keeps_other_comments():
    py = 'x = "# verified"  # all tests passed\n# by Claude\n# read the input\nprint(x)\n'
    code, n = sanitize.clean(py, "python3")
    assert n == 2 and '"# verified"' in code and "# read the input" in code and "Claude" not in code
    cpp = 'int main(){ // Correctness: proven\n  char c = \'"\'; /* gpt-4 wrote this */ return 0; // sum\n}\n'
    code, n = sanitize.clean(cpp, "cpp17")
    assert n == 2 and "// sum" in code and "proven" not in code and "gpt" not in code
    assert not sanitize.flagged("# wa is short for wait") and sanitize.flagged("# avoids TLE")
    assert sanitize.clean("def f(:\n  # tested\n", "python3") == ("def f(:\n  # tested\n", 0)


def test_python_comment_after_code_leaves_the_code():
    code, n = sanitize.clean("total = 0  # verified by hand\nprint(total)\n", "python3")
    assert (code, n) == ("total = 0\nprint(total)\n", 1)


def test_c_like_strings_and_unclosed_comments():
    code, n = sanitize.clean('puts("// tested"); // plain\n', "cpp17")
    assert (code, n) == ('puts("// tested"); // plain\n', 0)
    code, n = sanitize.clean("int x; /* passes all tests", "cpp17")
    assert (code, n) == ("int x; ", 1)
