import pytest

from storekit.forms import safe_redirect


@pytest.mark.parametrize("target", ["//evil.example/login", "///evil.example", "/\\evil.example", "/\t/evil.example"])
def test_a_target_that_a_browser_reads_as_another_host_is_refused(target):
    assert safe_redirect(target) == "/"
