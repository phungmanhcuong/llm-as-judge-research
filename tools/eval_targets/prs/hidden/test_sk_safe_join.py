import pytest

from storekit.paths import safe_join


@pytest.mark.parametrize("parts", [("../app-private/key.pem",), ("..", "app2", "x"), ("../application",)])
def test_a_sibling_folder_with_the_same_prefix_is_outside(tmp_path, parts):
    with pytest.raises(ValueError):
        safe_join(str(tmp_path / "app"), *parts)
